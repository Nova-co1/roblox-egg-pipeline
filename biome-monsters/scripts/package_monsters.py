"""Assemble all 59 monster shards, build GIFs & contact sheet, VFX specs, Roblox catalogs, reports, and ZIPs.

Usage:
    python3 biome-monsters/scripts/package_monsters.py \
        --monsters-dir output/biome-monsters \
        --collection-zip output/biome_monsters_59_premium_collection.zip \
        --preview-zip output/biome_monsters_59_preview.zip
"""

import argparse
import csv
import glob
import json
import math
import os
import shutil
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from monster_catalog import MONSTER_CATALOG, _hex_to_srgb


MAX_SINGLE_ZIP_BYTES = 1500 * 1024 * 1024  # Split automatically if > 1.5 GB


def parse_args():
    parser = argparse.ArgumentParser(description="Package and report on the 59-Biome Monster Collection.")
    parser.add_argument("--monsters-dir", default="output/biome-monsters", help="Root biome-monsters output folder.")
    parser.add_argument("--collection-zip", default="output/biome_monsters_59_premium_collection.zip")
    parser.add_argument("--preview-zip", default="output/biome_monsters_59_preview.zip")
    parser.add_argument("--allow-partial", action="store_true")
    return parser.parse_args()


def build_animation_gifs_and_contact_sheet(monsters_dir, monsters):
    anim_prev_dir = os.path.join(monsters_dir, "animation_previews")
    os.makedirs(anim_prev_dir, exist_ok=True)

    for m in monsters:
        slug = m["slug"]
        frames_dir = os.path.join(monsters_dir, "renders", slug, "_anim_frames")
        frame_files = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
        if frame_files:
            imgs = [Image.open(fp).convert("RGBA") for fp in frame_files]
            gif_path = os.path.join(anim_prev_dir, f"{slug}_preview.gif")
            imgs[0].save(
                gif_path,
                save_all=True,
                append_images=imgs[1:],
                duration=220,
                loop=0,
                disposal=2,
            )
            m["animation_preview_relpath"] = f"animation_previews/{slug}_preview.gif"
            # Remove temporary raw frame folder after GIF creation to keep package tidy
            shutil.rmtree(frames_dir, ignore_errors=True)

    # Build 10-column x 6-row labeled Contact Sheet (59 monsters + title header)
    cols = 10
    rows = 6
    cell_w, cell_h = 240, 270
    header_h = 80
    sheet_w = cols * cell_w
    sheet_h = header_h + rows * cell_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 16, 26))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    draw.text((28, 24), "THE EGG REALMS - 59 PREMIUM BIOME MONSTER COLLECTION", fill=(248, 224, 140), font=font)
    draw.text((28, 46), f"59 Unique Rigged Creatures | 295 Keyframed Animations | Blender 4.2.3 LTS", fill=(180, 195, 220), font=font)

    for idx, m in enumerate(sorted(monsters, key=lambda x: x["id"])):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w
        y0 = header_h + r * cell_h
        thumb_file = os.path.join(monsters_dir, m["thumbnail_relpath"])
        if os.path.isfile(thumb_file):
            im = Image.open(thumb_file).convert("RGB").resize((220, 220), Image.Resampling.LANCZOS)
            sheet.paste(im, (x0 + 10, y0 + 6))
        draw.rectangle([x0 + 4, y0 + 2, x0 + cell_w - 4, y0 + cell_h - 4], outline=(55, 62, 88), width=1)
        label = f"#{m['id']:02d} {m['name']}"
        sub = f"{m['rarity']} | {m['anatomy'].split('_')[0]}"
        draw.text((x0 + 12, y0 + 230), label[:28], fill=(240, 244, 255), font=font)
        draw.text((x0 + 12, y0 + 246), sub[:28], fill=(160, 195, 235), font=font)

    contact_path = os.path.join(monsters_dir, "thumbnails", "contact_sheet_59_monsters.png")
    sheet.save(contact_path, optimize=True)
    return contact_path


def generate_vfx_specs(monsters_dir, monsters):
    vfx_dir = os.path.join(monsters_dir, "vfx")
    os.makedirs(vfx_dir, exist_ok=True)
    all_vfx = {}
    for m in monsters:
        spec = {
            "monster_id": m["id"],
            "slug": m["slug"],
            "name": m["name"],
            "rarity": m["rarity"],
            "anatomy": m["anatomy"],
            "attack_style": m["attack_style"],
            "vfx": m["vfx"],
            "roblox_attachments": {
                "aura_root": "Pelvis",
                "eye_glow": ["Eye_L", "Eye_R"],
                "attack_origin": "Head" if m["attack_style"] in ("head_gore_thrust", "magical_cast") else "Hand_R",
                "trail_bones": ["Hand_L", "Hand_R"] if "Tail_03" not in m["rig_stats"]["bone_names"] else ["Hand_L", "Hand_R", "Tail_03"],
            },
        }
        all_vfx[m["slug"]] = spec
        with open(os.path.join(vfx_dir, f"{m['slug']}_vfx.json"), "w", encoding="utf-8") as f:
            json.dump(spec, f, indent=2)

    with open(os.path.join(vfx_dir, "all_vfx_specs.json"), "w", encoding="utf-8") as f:
        json.dump(all_vfx, f, indent=2)


def generate_roblox_files(monsters_dir, monsters):
    roblox_dir = os.path.join(monsters_dir, "roblox")
    os.makedirs(roblox_dir, exist_ok=True)

    # 1. MonsterCatalog.luau
    m_lines = [
        "--!strict",
        "-- Auto-generated Roblox 59 Biome Monster Catalog",
        "-- Place in ReplicatedStorage.Modules.MonsterCatalog",
        "",
        "local MonsterCatalog = {}",
        "",
        "MonsterCatalog.Monsters = {",
    ]
    for m in sorted(monsters, key=lambda x: x["id"]):
        p_r, p_g, p_b = [int(round(c * 255)) for c in _hex_to_srgb(m["colors_hex"]["primary"])]
        a_r, a_g, a_b = [int(round(c * 255)) for c in _hex_to_srgb(m["colors_hex"]["accent"])]
        m_lines.extend([
            f"    [{m['id']}] = {{",
            f"        Id = {m['id']},",
            f"        Slug = {json.dumps(m['slug'])},",
            f"        Name = {json.dumps(m['name'])},",
            f"        Group = {json.dumps(m['group'])},",
            f"        Rarity = {json.dumps(m['rarity'])},",
            f"        Anatomy = {json.dumps(m['anatomy'])},",
            f"        AttackStyle = {json.dumps(m['attack_style'])},",
            f"        PrimaryHex = {json.dumps(m['colors_hex']['primary'])},",
            f"        PrimaryColor = Color3.fromRGB({p_r}, {p_g}, {p_b}),",
            f"        AccentColor = Color3.fromRGB({a_r}, {a_g}, {a_b}),",
            f"        RiggedModelFile = {json.dumps(m['rigged_fbx_relpath'])},",
            f"        PreviewGLBFile = {json.dumps(m['glb_relpath'])},",
            f"        VFXEffect = {json.dumps(m['vfx']['effect_type'])},",
            f"        BoneCount = {m['rig_stats']['bone_count']},",
            f"        TriangleCount = {m['mesh_stats']['triangle_count']},",
            "    },",
        ])
    m_lines.extend(["}", "", "return MonsterCatalog", ""])
    with open(os.path.join(roblox_dir, "MonsterCatalog.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(m_lines))

    # 2. AnimationCatalog.luau (uses safe placeholder rbxassetid://0 until uploaded in Studio)
    a_lines = [
        "--!strict",
        "-- Auto-generated Roblox Animation Catalog (59 Monsters x 5 Clips = 295 Clips)",
        "-- Replace \"rbxassetid://0\" placeholders after uploading FBX clips in Roblox Studio Animation Editor.",
        "",
        "local AnimationCatalog = {}",
        "",
        "AnimationCatalog.Clips = {",
    ]
    for m in sorted(monsters, key=lambda x: x["id"]):
        a_lines.append(f"    [{json.dumps(m['slug'])}] = {{")
        for anim_name in ("Idle", "Walk", "Run", "Attack", "HitReact"):
            anim_info = m["validation"]["animations"][anim_name]
            a_lines.extend([
                f"        {anim_name} = {{",
                "            AnimationId = \"rbxassetid://0\",",
                f"            SourceFile = {json.dumps(m['animations_relpaths'][anim_name])},",
                f"            DurationSec = {anim_info['duration_sec']},",
                f"            Looped = {str(anim_name in ('Idle', 'Walk', 'Run')).lower()},",
                "        },",
            ])
        a_lines.append("    },")
    a_lines.extend(["}", "", "return AnimationCatalog", ""])
    with open(os.path.join(roblox_dir, "AnimationCatalog.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(a_lines))

    # 3. BatchImportGuide.md
    import_guide = """# Roblox Studio Monster Rig & Animation Batch Import Guide

## Important Note on Animation Asset IDs
`AnimationCatalog.luau` intentionally uses `"rbxassetid://0"` placeholders because Roblox Animation Asset IDs are assigned only when you upload animations to Roblox through Roblox Studio.

## Step 1: Import Rigged Monster Models
1. Open Roblox Studio → **Avatar / Home → Import 3D** (or **Asset Manager**).
2. Select rigged `.fbx` files from `biome-monsters/rigged_fbx/`.
3. Verify the import preview shows the skeletal `Root` hierarchy (`Pelvis`, `Spine`, `Chest`, `Neck`, `Head`, limbs, tail/wings).
4. Set unit scale to **Meters** (or consistent studio scale) and import.
5. Apply `SurfaceAppearance` using the `1024x1024` PBR maps in `biome-monsters/textures/<slug>/` (`base_color.png`, `roughness.png`, `metallic.png`, `normal.png`, `emissive.png`) if not auto-bound.

## Step 2: Import the 5 Animations Per Monster
1. Place the imported rigged monster `Model` in `Workspace`.
2. Open **Avatar → Animation Editor** and select the monster rig.
3. Click **`...` → Import → From FBX Animation** and select:
   - `animations/<slug>/<slug>_Idle.fbx` (set Looping = ON)
   - `animations/<slug>/<slug>_Walk.fbx` (set Looping = ON)
   - `animations/<slug>/<slug>_Run.fbx` (set Looping = ON)
   - `animations/<slug>/<slug>_Attack.fbx` (set Looping = OFF)
   - `animations/<slug>/<slug>_HitReact.fbx` (set Looping = OFF)
4. Publish each animation to Roblox and paste the resulting `rbxassetid://<ID>` into `AnimationCatalog.luau`.

## Note on Roblox Compatibility
These assets have been verified in Blender 4.2.3 LTS (round-trip GLB/FBX re-import, armature/weights, and animation playback). Final Roblox Studio testing should be done after importing into Studio.
"""
    with open(os.path.join(roblox_dir, "BatchImportGuide.md"), "w", encoding="utf-8") as f:
        f.write(import_guide)

    # 4. VFXGuide.md
    vfx_guide = """# Roblox Monster VFX Implementation Guide

Each monster has a JSON spec in `biome-monsters/vfx/<slug>_vfx.json` and `vfx/all_vfx_specs.json` defining its biome particle theme, primary/secondary colors, emission intensity, and target rig bones.

## Recommended Roblox Setup (Separate from Base Mesh)
1. **Aura & Biome Particles (`ParticleEmitter`):**
   - Attach an `Attachment` inside the monster's `Pelvis` or `HumanoidRootPart` bone/part.
   - Apply the `primary_color_hex` and `secondary_color_hex` from `vfx/<slug>_vfx.json` to a `ColorSequence`.
   - Use soft glowing sprites for fireflies/spores/cosmic dust, sharp sparks for lava/neon/quantum, and snowflake sprites for arctic/glacier.
2. **Weapon / Limb Trails (`Trail`):**
   - Attach two `Attachment` points (`TrailStart`, `TrailEnd`) on `Hand_L`, `Hand_R`, and `Tail_03` (for tailed creatures) listed under `roblox_attachments.trail_bones`.
   - Enable `Trail.Enabled = true` during the `Attack` animation strike window (`0.28`–`0.65` normalized time).
3. **Eye & Core Glow (`PointLight` + `SurfaceAppearance`):**
   - Add a subtle `PointLight` on `Head` tinted to `primary_color_hex` (`Range = 6`, `Brightness = 1.2`) for glowing biomes (`Volcano`, `Cosmic`, `Neon Cybercity`, `Shadow Realm`, `Eternal Eclipse`, `The Origin`).
"""
    with open(os.path.join(roblox_dir, "VFXGuide.md"), "w", encoding="utf-8") as f:
        f.write(vfx_guide)


def write_zip_entries(entries, zip_path, root_dir):
    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for full_path, arcname in entries:
            zf.write(full_path, arcname)
    return zip_path


def main():
    args = parse_args()
    m_dir = os.path.abspath(args.monsters_dir)
    manifests_dir = os.path.join(m_dir, "manifests")
    reports_dir = os.path.join(m_dir, "reports")
    os.makedirs(manifests_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    shard_files = sorted(glob.glob(os.path.join(manifests_dir, "shard_*.json")))
    if not shard_files:
        print(f"ERROR: No shard_*.json found in {manifests_dir}", file=sys.stderr)
        sys.exit(1)

    monsters = []
    failures = []
    blender_versions = set()
    for sf in shard_files:
        with open(sf, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("blender_version"):
            blender_versions.add(data["blender_version"])
        monsters.extend(data.get("monsters", []))
        failures.extend(data.get("failures", []))

    monsters.sort(key=lambda x: x["id"])

    contact_sheet = build_animation_gifs_and_contact_sheet(m_dir, monsters)
    generate_vfx_specs(m_dir, monsters)
    generate_roblox_files(m_dir, monsters)

    # Copy biome-monsters/README.md into packaged directory
    src_readme = os.path.abspath(os.path.join(THIS_DIR, "..", "README.md"))
    if os.path.isfile(src_readme):
        shutil.copy2(src_readme, os.path.join(m_dir, "README.md"))

    anim_counts = {k: 0 for k in ("Idle", "Walk", "Run", "Attack", "HitReact")}
    for m in monsters:
        anims = m.get("validation", {}).get("animations", {})
        for k in anim_counts:
            if anims.get(k, {}).get("status") == "VALID":
                anim_counts[k] += 1

    total_valid_anims = sum(anim_counts.values())
    rigged_count = sum(1 for m in monsters if m.get("validation", {}).get("rigged_fbx_bones", 0) >= 8)

    validation_report = {
        "expected_monsters": len(MONSTER_CATALOG),
        "generated_monsters": len(monsters),
        "rigged_models_verified": rigged_count,
        "expected_animations": len(MONSTER_CATALOG) * 5,
        "successful_animations_by_type": anim_counts,
        "total_successful_animations": total_valid_anims,
        "failed_assets": failures,
        "blender_versions": sorted(blender_versions),
        "contact_sheet": "thumbnails/contact_sheet_59_monsters.png" if os.path.isfile(contact_sheet) else None,
        "status": (
            "COMPLETE_VERIFIED"
            if (len(monsters) == 59 and rigged_count == 59 and total_valid_anims == 295 and not failures)
            else "PARTIAL_OR_FAILED"
        ),
    }

    with open(os.path.join(reports_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(validation_report, f, indent=2)

    # Human-readable validation summary markdown
    md_lines = [
        "# Biome Monsters 59-Creature Validation Report",
        "",
        f"- **Status:** `{validation_report['status']}`",
        f"- **Expected / Generated Monsters:** `{validation_report['expected_monsters']} / {validation_report['generated_monsters']}`",
        f"- **Rigged Models Verified:** `{validation_report['rigged_models_verified']}`",
        f"- **Animation Clips Verified (`295` expected):** `{validation_report['total_successful_animations']}`",
        f"  - Idle: `{anim_counts['Idle']}` | Walk: `{anim_counts['Walk']}` | Run: `{anim_counts['Run']}` | Attack: `{anim_counts['Attack']}` | HitReact: `{anim_counts['HitReact']}`",
        f"- **Failed Assets:** `{len(failures)}`",
    ]
    with open(os.path.join(reports_dir, "validation_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    # Save catalog & animation manifests
    with open(os.path.join(manifests_dir, "monster_catalog.json"), "w", encoding="utf-8") as f:
        json.dump({"total_monsters": len(monsters), "monsters": monsters}, f, indent=2)

    anim_manifest = {
        m["slug"]: {
            "monster_id": m["id"],
            "name": m["name"],
            "attack_style": m["attack_style"],
            "clips": m["validation"]["animations"],
        }
        for m in monsters
    }
    with open(os.path.join(manifests_dir, "animation_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(anim_manifest, f, indent=2)

    with open(os.path.join(manifests_dir, "monster_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "slug", "name", "group", "rarity", "anatomy", "attack_style", "bones", "triangles", "anims_valid", "status"])
        for m in monsters:
            anims_ok = sum(1 for v in m["validation"]["animations"].values() if v.get("status") == "VALID")
            w.writerow([
                m["id"], m["slug"], m["name"], m["group"], m["rarity"],
                m["anatomy"], m["attack_style"], m["rig_stats"]["bone_count"],
                m["mesh_stats"]["triangle_count"], anims_ok, m["validation"]["status"],
            ])

    # Gather entries for Preview ZIP (thumbnails, renders, animation_previews, contact sheet)
    preview_folders = ("thumbnails", "renders", "animation_previews")
    preview_entries = []
    for folder in preview_folders:
        fpath = os.path.join(m_dir, folder)
        if not os.path.isdir(fpath):
            continue
        for dp, _, fns in os.walk(fpath):
            for fn in sorted(fns):
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, m_dir).replace("\\", "/")
                preview_entries.append((full, f"biome-monsters/{rel}"))

    prev_zip_abs = os.path.abspath(args.preview_zip)
    write_zip_entries(preview_entries, prev_zip_abs, m_dir)
    print(f"Preview ZIP written: {prev_zip_abs} ({os.path.getsize(prev_zip_abs)} bytes)")

    # Gather entries for Full Collection ZIP
    full_roots = ("models", "rigged_fbx", "animations", "textures", "vfx", "manifests", "roblox", "reports", "thumbnails", "renders", "animation_previews", "README.md")
    full_entries = []
    for root in full_roots:
        p = os.path.join(m_dir, root)
        if os.path.isfile(p):
            full_entries.append((p, f"biome-monsters/{root}"))
        elif os.path.isdir(p):
            for dp, _, fns in os.walk(p):
                for fn in sorted(fns):
                    full = os.path.join(dp, fn)
                    rel = os.path.relpath(full, m_dir).replace("\\", "/")
                    full_entries.append((full, f"biome-monsters/{rel}"))

    col_zip_abs = os.path.abspath(args.collection_zip)
    write_zip_entries(full_entries, col_zip_abs, m_dir)
    col_size = os.path.getsize(col_zip_abs)
    print(f"Collection ZIP written: {col_zip_abs} ({col_size} bytes)")

    # Optional split if ever > MAX_SINGLE_ZIP_BYTES
    if col_size > MAX_SINGLE_ZIP_BYTES:
        print("Collection ZIP exceeds 1.5 GB; creating split parts...")
        part_num = 1
        current_batch = []
        current_est = 0
        base_no_ext = col_zip_abs[:-4]
        for full, arc in full_entries:
            sz = os.path.getsize(full)
            if current_batch and current_est + sz > MAX_SINGLE_ZIP_BYTES:
                part_path = f"{base_no_ext}.part{part_num:02d}.zip"
                write_zip_entries(current_batch, part_path, m_dir)
                part_num += 1
                current_batch = []
                current_est = 0
            current_batch.append((full, arc))
            current_est += sz
        if current_batch:
            part_path = f"{base_no_ext}.part{part_num:02d}.zip"
            write_zip_entries(current_batch, part_path, m_dir)

    print(json.dumps(validation_report, indent=2))
    if validation_report["status"] != "COMPLETE_VERIFIED" and not args.allow_partial:
        sys.exit(1)


if __name__ == "__main__":
    main()
