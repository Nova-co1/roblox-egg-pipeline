"""Assemble shard outputs, validate all 59 wall GLBs, build manifests + Roblox Luau catalog + ZIP.

Usage:
    python3 biome-walls/scripts/package_walls.py --walls-dir output/biome-walls --zip-path output/biome_walls_59_collection.zip
"""

import argparse
import csv
import glob
import json
import os
import shutil
import sys
import zipfile

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_SCRIPTS_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "scripts"))
for p in (THIS_DIR, ROOT_SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from wall_catalog import WALL_CATALOG, hex_to_srgb_tuple
from validate_glb import validate_glb


def parse_args():
    parser = argparse.ArgumentParser(description="Validate, package, and generate Roblox assets for the 59 biome walls.")
    parser.add_argument("--walls-dir", default="output/biome-walls", help="Directory containing models/textures/manifests.")
    parser.add_argument("--zip-path", default="output/biome_walls_59_collection.zip", help="Output combined ZIP path.")
    parser.add_argument("--allow-partial", action="store_true", help="Exit 0 even if some walls failed.")
    return parser.parse_args()


def generate_roblox_wall_files(walls_dir, walls):
    roblox_dir = os.path.join(walls_dir, "roblox")
    os.makedirs(roblox_dir, exist_ok=True)

    lines = [
        "--!strict",
        "-- Auto-generated Roblox 59 Biome 3D Wall Catalog",
        "-- Place inside ReplicatedStorage.Modules.WallCatalog",
        "",
        "local WallCatalog = {}",
        "",
        "WallCatalog.ModularSpec = {",
        "    WidthMeters = 4.0,",
        "    HeightMeters = 4.0,",
        "    CoreDepthMeters = 0.56,",
        "    ConnectorPilasterDepthMeters = 0.66,",
        "    SnapStepX = 4.0,",
        "}",
        "",
        "WallCatalog.Walls = {",
    ]

    for w in sorted(walls, key=lambda x: x["id"]):
        r8, g8, b8 = [int(round(ch * 255)) for ch in hex_to_srgb_tuple(w["hex_color"])]
        lines.extend([
            f"    [{w['id']}] = {{",
            f"        Id = {w['id']},",
            f"        Slug = {json.dumps(w['slug'])},",
            f"        Name = {json.dumps(w['name'])},",
            f"        Group = {json.dumps(w['group'])},",
            f"        HexColor = {json.dumps(w['hex_color'])},",
            f"        BaseColor = Color3.fromRGB({r8}, {g8}, {b8}),",
            f"        Rarity = {json.dumps(w['rarity'])},",
            f"        Theme = {json.dumps(w['theme'])},",
            f"        Style = {json.dumps(w['style'])},",
            f"        ModelFile = {json.dumps(w['glb_relpath'])},",
            f"        TriangleCount = {w['mesh_stats']['triangle_count']},",
            "    },",
        ])

    lines.extend([
        "}",
        "",
        "WallCatalog.BySlug = {",
    ])
    for w in sorted(walls, key=lambda x: x["id"]):
        lines.append(f"    [{json.dumps(w['slug'])}] = {w['id']},")
    lines.extend([
        "}",
        "",
        "function WallCatalog.GetById(wallId: number)",
        "    return WallCatalog.Walls[wallId]",
        "end",
        "",
        "function WallCatalog.GetBySlug(slug: string)",
        "    local id = WallCatalog.BySlug[slug]",
        "    return if id then WallCatalog.Walls[id] else nil",
        "end",
        "",
        "return WallCatalog",
        "",
    ])

    with open(os.path.join(roblox_dir, "WallCatalog.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    guide = """# Roblox Studio Batch Import & Modular Snapping Guide (59 Biome Walls)

## Modular Corridor Dimensions
Every one of the 59 wall `.glb` assets uses identical connector dimensions so any biome snaps cleanly beside any other biome:
- **Width (X):** `4.0 m` (`-2.0 m` to `+2.0 m`)
- **Height (Z/Up):** `4.0 m` (`0.0 m` to `+4.0 m`)
- **Connector Pilasters & Plinth/Cornice:** Flush `4.0 m` modular seams with `0.66 m`–`0.72 m` frame depth.

## Folder Structure Inside Archive
- `biome-walls/models/` — `59` individual `.glb` wall meshes with embedded PBR textures.
- `biome-walls/textures/<slug>/` — Standalone `512x512` PNG maps (`base_color.png`, `orm.png`, `normal.png`, `emissive.png`).
- `biome-walls/manifests/` — `wall_catalog.json`, `wall_summary.csv`, `validation_report.json`.
- `biome-walls/roblox/WallCatalog.luau` — Typed Luau catalog mapping Wall ID, Biome name, HEX/Color3 color, Model filename, Rarity, and Theme.

## Steps in Roblox Studio
1. Open **Home → Import 3D** (or **Asset Manager → Bulk Import**).
2. Select all `.glb` files in `biome-walls/models/`.
3. Ensure import scale is set to **Meters** (or apply your studio's consistent meter-to-stud scale factor across all 59 walls).
4. Place walls along a corridor with X step = `4.0 m` (converted to studs: `4.0 * 3.5714 ≈ 14.286 studs` at 1:1 meter import, or `16 studs` if uniformly scaled `1.12x`).
5. Drop `WallCatalog.luau` into `ReplicatedStorage` to query biome colors, rarities, themes, and model names in Luau scripts.
"""
    with open(os.path.join(roblox_dir, "BatchImportGuide.md"), "w", encoding="utf-8") as f:
        f.write(guide)


def main():
    args = parse_args()
    walls_dir = os.path.abspath(args.walls_dir)
    manifests_dir = os.path.join(walls_dir, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    shard_files = sorted(glob.glob(os.path.join(manifests_dir, "shard_*.json")))
    if not shard_files:
        print(f"ERROR: No shard_*.json manifests found in {manifests_dir}", file=sys.stderr)
        sys.exit(1)

    walls = []
    generation_failures = []
    blender_versions = set()

    for sf in shard_files:
        with open(sf, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("blender_version"):
            blender_versions.add(data["blender_version"])
        walls.extend(data.get("walls", []))
        generation_failures.extend(data.get("failures", []))

    walls.sort(key=lambda x: x["id"])

    all_glb_paths = sorted(glob.glob(os.path.join(walls_dir, "models", "*.glb")))
    validated_ok = 0
    validation_failures = []
    for glb_path in all_glb_paths:
        rel = os.path.relpath(glb_path, walls_dir).replace("\\", "/")
        try:
            validate_glb(glb_path, max_tris=20000, require_textures=True)
            validated_ok += 1
        except Exception as exc:
            validation_failures.append({"file": rel, "error": str(exc)})

    validation_report = {
        "expected_walls": len(WALL_CATALOG),
        "generated_walls": len(walls),
        "total_glb_files_checked": len(all_glb_paths),
        "glb_files_passed": validated_ok,
        "glb_files_failed": len(validation_failures),
        "generation_failures": generation_failures,
        "validation_failures": validation_failures,
        "status": (
            "COMPLETE_VERIFIED"
            if (len(walls) == 59 and not generation_failures and not validation_failures and validated_ok == 59)
            else "PARTIAL_OR_FAILED"
        ),
    }

    with open(os.path.join(manifests_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(validation_report, f, indent=2)

    catalog_manifest = {
        "collection_name": "Roblox 59 Biome 3D Wall Collection",
        "original_corridor_count": 9,
        "expansion_biome_count": 50,
        "total_walls": len(walls),
        "blender_versions": sorted(blender_versions),
        "modular_dimensions_meters": {"width": 4.0, "height": 4.0, "core_depth": 0.56},
        "walls": walls,
    }
    with open(os.path.join(manifests_dir, "wall_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog_manifest, f, indent=2)

    with open(os.path.join(manifests_dir, "wall_summary.csv"), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "slug", "name", "group", "hex_color", "rarity", "theme", "style", "triangles", "glb_bytes", "status"])
        for w in walls:
            writer.writerow([
                w["id"],
                w["slug"],
                w["name"],
                w["group"],
                w["hex_color"],
                w["rarity"],
                w["theme"],
                w["style"],
                w["mesh_stats"]["triangle_count"],
                w["file_size_bytes"],
                w["validation_status"],
            ])

    generate_roblox_wall_files(walls_dir, walls)

    # Copy biome-walls/README.md into the packaged output directory
    src_readme = os.path.abspath(os.path.join(THIS_DIR, "..", "README.md"))
    if os.path.isfile(src_readme):
        shutil.copy2(src_readme, os.path.join(walls_dir, "README.md"))

    # Create combined ZIP with top-level biome-walls/ folder
    zip_abs = os.path.abspath(args.zip_path)
    os.makedirs(os.path.dirname(zip_abs), exist_ok=True)
    allowed_entries = ("models", "textures", "manifests", "roblox", "README.md")
    with zipfile.ZipFile(zip_abs, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for entry in allowed_entries:
            full_entry = os.path.join(walls_dir, entry)
            if os.path.isfile(full_entry):
                zf.write(full_entry, f"biome-walls/{entry}")
            elif os.path.isdir(full_entry):
                for dirpath, _, filenames in os.walk(full_entry):
                    for fname in sorted(filenames):
                        full = os.path.join(dirpath, fname)
                        rel = os.path.relpath(full, walls_dir).replace("\\", "/")
                        zf.write(full, f"biome-walls/{rel}")

    print(f"Combined wall ZIP written: {zip_abs} ({os.path.getsize(zip_abs)} bytes)")
    print(json.dumps(validation_report, indent=2))

    if validation_report["status"] != "COMPLETE_VERIFIED" and not args.allow_partial:
        sys.exit(1)


if __name__ == "__main__":
    main()
