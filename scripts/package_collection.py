"""Assemble shard outputs, validate all GLBs, build manifests + Roblox Luau catalog + ZIP archive.

Usage:
    python3 scripts/package_collection.py --collection-dir output/collection --zip-path output/roblox_eggs_560_collection.zip
"""

import argparse
import csv
import glob
import json
import os
import sys
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from egg_catalog import EGG_CATALOG, get_instance_count
from validate_glb import validate_glb


def parse_args():
    parser = argparse.ArgumentParser(description="Validate, package, and manifest the 50-variety / 560-egg collection.")
    parser.add_argument("--collection-dir", default="output/collection", help="Root folder containing models/textures/manifests.")
    parser.add_argument("--zip-path", default="output/roblox_eggs_560_collection.zip", help="Output combined ZIP path.")
    parser.add_argument("--allow-partial", action="store_true", help="Exit 0 even if some models failed.")
    return parser.parse_args()


def generate_roblox_files(collection_dir, varieties, instances):
    roblox_dir = os.path.join(collection_dir, "roblox")
    os.makedirs(roblox_dir, exist_ok=True)

    luau_lines = [
        "--!strict",
        "-- Auto-generated Roblox Egg Realms Catalog (50 Varieties / 560 Instances)",
        "-- Place inside ReplicatedStorage.Modules.EggCatalog",
        "",
        "local EggCatalog = {}",
        "",
        "EggCatalog.Varieties = {",
    ]

    for v in sorted(varieties, key=lambda x: x["id"]):
        c = v["colors"]["primary"]
        r8, g8, b8 = [int(round(max(0.0, min(1.0, ch)) * 255)) for ch in c]
        luau_lines.extend([
            f"    [{v['id']}] = {{",
            f"        Id = {v['id']},",
            f"        Slug = {json.dumps(v['slug'])},",
            f"        Name = {json.dumps(v['name'])},",
            f"        Rarity = {json.dumps(v['rarity'])},",
            f"        Archetype = {json.dumps(v['archetype'])},",
            f"        InstanceCount = {v['instance_count']},",
            f"        TriangleCount = {v['mesh_stats']['triangle_count']},",
            f"        PrimaryColor = Color3.fromRGB({r8}, {g8}, {b8}),",
            f"        ModelFile = {json.dumps(v['glb_relpath'])},",
            "    },",
        ])

    luau_lines.extend([
        "}",
        "",
        "EggCatalog.InstanceToVariety = {",
    ])
    for inst in sorted(instances, key=lambda x: x["instance_id"]):
        luau_lines.append(f"    [{json.dumps(inst['instance_id'])}] = {inst['variety_id']},")
    luau_lines.extend([
        "}",
        "",
        "function EggCatalog.GetById(varietyId: number)",
        "    return EggCatalog.Varieties[varietyId]",
        "end",
        "",
        "return EggCatalog",
        "",
    ])

    luau_path = os.path.join(roblox_dir, "EggCatalog.luau")
    with open(luau_path, "w", encoding="utf-8") as f:
        f.write("\n".join(luau_lines))

    guide = """# Roblox Studio Import Guide (50 Varieties / 560 Instances)

## Folder Layout
- `models/varieties/` — 50 master `.glb` variety models (all PBR textures embedded).
- `models/instances/` — 560 individual `.glb` instance models (`12` each for varieties `01..10`, `11` each for `11..50`).
- `textures/<slug>/` — Standalone `512x512` PNG maps (`base_color.png`, `orm.png`, `normal.png`, and `emissive.png` for glowing biomes).
- `manifests/` — Full `collection_manifest.json`, `varieties_summary.csv`, and `validation_report.json`.
- `roblox/EggCatalog.luau` — Typed Luau module mapping all 50 varieties and 560 instance IDs.

## Importing into Roblox Studio
1. Open Roblox Studio → **Home / Avatar → Import 3D** (or **Asset Manager → Bulk Import**).
2. Select `.glb` files from `models/varieties/` (or `models/instances/`).
3. Keep scale unit set to **Meters** (or adjust stud scale to match your egg pedestals).
4. Each `.glb` already embeds its `BaseColor`, `Roughness/Metallic`, `Normal`, and `Emissive` maps for automatic `SurfaceAppearance` creation.
5. Copy `roblox/EggCatalog.luau` into `ReplicatedStorage` to look up egg rarities, display names, and instance mappings in your hatching scripts.
"""
    with open(os.path.join(roblox_dir, "BatchImportGuide.md"), "w", encoding="utf-8") as f:
        f.write(guide)


def main():
    args = parse_args()
    col_dir = os.path.abspath(args.collection_dir)
    manifests_dir = os.path.join(col_dir, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    shard_files = sorted(glob.glob(os.path.join(manifests_dir, "shard_*.json")))
    if not shard_files:
        print(f"ERROR: No shard_*.json manifests found in {manifests_dir}", file=sys.stderr)
        sys.exit(1)

    varieties = []
    instances = []
    generation_failures = []
    blender_versions = set()

    for sf in shard_files:
        with open(sf, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("blender_version"):
            blender_versions.add(data["blender_version"])
        varieties.extend(data.get("varieties", []))
        instances.extend(data.get("instances", []))
        generation_failures.extend(data.get("failures", []))

    varieties.sort(key=lambda x: x["id"])
    instances.sort(key=lambda x: x["instance_id"])

    for idx, inst in enumerate(instances, start=1):
        inst["global_index"] = idx

    all_glb_paths = sorted(
        glob.glob(os.path.join(col_dir, "models", "varieties", "*.glb"))
        + glob.glob(os.path.join(col_dir, "models", "instances", "*.glb"))
    )

    validated_ok = 0
    validation_failures = []
    for glb_path in all_glb_paths:
        rel = os.path.relpath(glb_path, col_dir).replace("\\", "/")
        try:
            validate_glb(glb_path, max_tris=20000, require_textures=True)
            validated_ok += 1
        except Exception as exc:
            validation_failures.append({"file": rel, "error": str(exc)})

    validation_report = {
        "expected_varieties": len(EGG_CATALOG),
        "generated_varieties": len(varieties),
        "expected_instances": sum(get_instance_count(e["id"]) for e in EGG_CATALOG),
        "generated_instances": len(instances),
        "total_glb_files_checked": len(all_glb_paths),
        "glb_files_passed": validated_ok,
        "glb_files_failed": len(validation_failures),
        "generation_failures": generation_failures,
        "validation_failures": validation_failures,
        "status": (
            "COMPLETE_VERIFIED"
            if (
                len(varieties) == 50
                and len(instances) == 560
                and not generation_failures
                and not validation_failures
                and validated_ok == 610
            )
            else "PARTIAL_OR_FAILED"
        ),
    }

    with open(os.path.join(manifests_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(validation_report, f, indent=2)

    collection_manifest = {
        "collection_name": "The Egg Realms - Biome Egg Collection",
        "blender_versions": sorted(blender_versions),
        "total_varieties": len(varieties),
        "total_instances": len(instances),
        "varieties": varieties,
        "instances": instances,
    }
    with open(os.path.join(manifests_dir, "collection_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(collection_manifest, f, indent=2)

    csv_path = os.path.join(manifests_dir, "varieties_summary.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "slug", "name", "rarity", "archetype", "instance_count", "triangles", "glb_bytes", "status"])
        for v in varieties:
            writer.writerow([
                v["id"],
                v["slug"],
                v["name"],
                v["rarity"],
                v["archetype"],
                v["instance_count"],
                v["mesh_stats"]["triangle_count"],
                v["file_size_bytes"],
                v["validation_status"],
            ])

    generate_roblox_files(col_dir, varieties, instances)

    zip_abs = os.path.abspath(args.zip_path)
    os.makedirs(os.path.dirname(zip_abs), exist_ok=True)
    allowed_roots = ("models", "textures", "manifests", "roblox")
    with zipfile.ZipFile(zip_abs, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root_folder in allowed_roots:
            folder_path = os.path.join(col_dir, root_folder)
            if not os.path.isdir(folder_path):
                continue
            for dirpath, _, filenames in os.walk(folder_path):
                for fname in sorted(filenames):
                    full = os.path.join(dirpath, fname)
                    arcname = os.path.relpath(full, col_dir).replace("\\", "/")
                    zf.write(full, arcname)

    zip_bytes = os.path.getsize(zip_abs)
    print(f"Combined ZIP written: {zip_abs} ({zip_bytes} bytes)")
    print(json.dumps(validation_report, indent=2))

    if validation_report["status"] != "COMPLETE_VERIFIED" and not args.allow_partial:
        sys.exit(1)


if __name__ == "__main__":
    main()
