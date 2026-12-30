"""Assemble 600 pet shards, build 600 GIFs, contact/rarity/personality sheets, 3D showcase,
Luau modules, manifests, validation report, and verified ZIP archives.

Usage:
    python3 roblox-pets/scripts/package_pets.py \
        --pets-dir output/roblox-pets \
        --collection-zip output/premium_600_roblox_pets_collection.zip \
        --preview-zip output/premium_600_roblox_pets_preview.zip
"""

import argparse
import csv
import glob
import json
import math
import os
import shutil
import struct
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_SCRIPTS_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "scripts"))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
if ROOT_SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, ROOT_SCRIPTS_DIR)

from pet_catalog import PET_CATALOG, PERSONALITY_ORDER, RARITY_TIERS  # noqa: E402
from pet_luau_generator import generate_all_luau_modules  # noqa: E402
from validate_glb import validate_glb  # noqa: E402


MAX_SINGLE_ZIP_BYTES = 1750 * 1024 * 1024  # Split automatically only if > 1.75 GB


def parse_args():
    parser = argparse.ArgumentParser(description="Package & validate the 600 Roblox Pets Collection.")
    parser.add_argument("--pets-dir", default="output/roblox-pets")
    parser.add_argument("--collection-zip", default="output/premium_600_roblox_pets_collection.zip")
    parser.add_argument("--preview-zip", default="output/premium_600_roblox_pets_preview.zip")
    parser.add_argument("--allow-partial", action="store_true")
    return parser.parse_args()


def _make_grid_sheet(pets_dir, pets_subset, title, subtitle, out_path, cols=25, cell_w=136, cell_h=156):
    if not pets_subset:
        return None
    rows = max(1, math.ceil(len(pets_subset) / cols))
    header_h = 68
    sheet = Image.new("RGB", (cols * cell_w, header_h + rows * cell_h), (12, 14, 24))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text((22, 18), title, fill=(250, 224, 136), font=font)
    draw.text((22, 38), subtitle, fill=(176, 194, 224), font=font)

    thumb_box = min(cell_w - 14, cell_h - 38)
    for idx, p in enumerate(pets_subset):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, header_h + r * cell_h
        tpath = os.path.join(pets_dir, p["thumbnail_relpath"])
        if os.path.isfile(tpath):
            im = Image.open(tpath).convert("RGBA")
            bg = Image.new("RGBA", im.size, (22, 26, 42, 255))
            comp = Image.alpha_composite(bg, im).convert("RGB").resize((thumb_box, thumb_box), Image.Resampling.LANCZOS)
            sheet.paste(comp, (x0 + (cell_w - thumb_box) // 2, y0 + 5))
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(46, 54, 78), width=1)
        draw.text((x0 + 6, y0 + thumb_box + 8), f"#{p['id']:03d} {p['name']}"[:20], fill=(240, 244, 255), font=font)
        draw.text((x0 + 6, y0 + thumb_box + 22), f"{p['rarity']} | {p['species_label']}"[:20], fill=(150, 190, 232), font=font)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path, optimize=True)
    return out_path


def build_gifs_sheets_and_gallery(pets_dir, pets):
    prev_dir = os.path.join(pets_dir, "previews")
    anim_prev_dir = os.path.join(prev_dir, "animations")
    os.makedirs(anim_prev_dir, exist_ok=True)

    sorted_pets = sorted(pets, key=lambda x: x["id"])
    gif_count = 0
    for p in sorted_pets:
        slug = p["slug"]
        frames_dir = os.path.join(pets_dir, "renders", slug, "_anim_frames")
        frames = sorted(glob.glob(os.path.join(frames_dir, "frame_*.png")))
        if frames:
            imgs = [Image.open(fp).convert("RGBA") for fp in frames]
            gif_path = os.path.join(anim_prev_dir, f"{slug}_preview.gif")
            imgs[0].save(gif_path, save_all=True, append_images=imgs[1:], duration=240, loop=0, disposal=2)
            p["animation_preview_relpath"] = f"previews/animations/{slug}_preview.gif"
            gif_count += 1
            shutil.rmtree(frames_dir, ignore_errors=True)

    # Master 25x24 Contact Sheet (600 pets)
    master_sheet = _make_grid_sheet(
        pets_dir, sorted_pets,
        "ULTIMATE 600 PREMIUM ROBLOX PET COLLECTION - MASTER CATALOG",
        "560 Egg-Matched Companions + 40 Exclusive Bonus Beasts | 3,000 Keyframed Animations | Blender 4.2.3 LTS",
        os.path.join(prev_dir, "contact_sheet_600_pets.png"),
        cols=25, cell_w=136, cell_h=156,
    )

    # 9 Personality Showcase Sheets
    pers_sheets = {}
    for pers in PERSONALITY_ORDER:
        sub = [p for p in sorted_pets if p["personality"] == pers]
        slug_p = pers.lower().replace(" and ", "_").replace(" ", "_")
        out = os.path.join(prev_dir, f"personality_showcase_{slug_p}.png")
        _make_grid_sheet(pets_dir, sub, f"PERSONALITY SHOWCASE: {pers.upper()} ({len(sub)} PETS)", "Unique Silhouettes, Custom Anatomies & PBR Maps", out, cols=10, cell_w=160, cell_h=180)
        pers_sheets[pers] = out

    # 10 Rarity Showcase Sheets
    rarity_sheets = {}
    for rar in RARITY_TIERS:
        sub = [p for p in sorted_pets if p["rarity"] == rar]
        if sub:
            out = os.path.join(prev_dir, f"rarity_showcase_{rar.lower()}.png")
            _make_grid_sheet(pets_dir, sub, f"RARITY SHOWCASE: {rar.upper()} ({len(sub)} PETS)", "PBR Material Tiers & Variant Previews", out, cols=10, cell_w=160, cell_h=180)
            rarity_sheets[rar] = out

    # Showcase Overview Diorama Image (Hero tier centerpiece composite)
    heroes = [p for p in sorted_pets if p["is_exclusive_bonus"]][:20]
    hero_sheet = _make_grid_sheet(
        pets_dir, heroes,
        "EXCLUSIVE APEX PET SHOWCASE ARENA - HERO LINEUP",
        "Divine, Celestial, Secret & Exclusive Endgame Beasts (Blender 4.2.3 LTS)",
        os.path.join(prev_dir, "pet_showcase_overview.png"),
        cols=5, cell_w=256, cell_h=276,
    )

    # Valid Binary GLB 2.0 3D Podium Showcase Arena (10 rarity pedestals)
    arena_glb = os.path.join(prev_dir, "pet_showcase_arena.glb")
    _build_showcase_arena_glb(arena_glb)

    # Offline HTML Gallery Index
    cards = []
    for p in sorted_pets:
        cards.append(
            f"<div class='card'><img src='../{p['thumbnail_relpath']}' loading='lazy'/>"
            f"<div class='t'>#{p['id']:03d} {p['name']}</div>"
            f"<div class='s'>{p['rarity']} | {p['personality']} | {p['anatomy']}</div></div>"
        )
    html = (
        "<!doctype html><html><head><meta charset='utf-8'><title>600 Roblox Pets Gallery</title>"
        "<style>body{background:#0b0e18;color:#e8eefc;font-family:sans-serif;margin:20px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px}"
        ".card{background:#141a2b;border:1px solid #293352;border-radius:8px;padding:8px;text-align:center}"
        ".card img{width:140px;height:140px;object-fit:contain}.t{font-weight:700;font-size:12px;margin-top:4px}"
        ".s{font-size:10px;color:#8fa6d4}</style></head><body>"
        "<h1>Ultimate 600 Premium Roblox Pet Collection</h1>"
        f"<div class='grid'>{''.join(cards)}</div></body></html>"
    )
    with open(os.path.join(prev_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)

    return gif_count, master_sheet, pers_sheets, rarity_sheets, hero_sheet, arena_glb


def _build_showcase_arena_glb(glb_path):
    """Build a lightweight valid binary GLB 2.0 10-pedestal rarity showcase arena."""
    positions = []
    normals = []
    uvs = []
    indices = []
    v_offset = 0

    # Central stage disc + 10 rarity ring pedestals
    discs = [(0.0, 0.0, 0.0, 3.6, 0.25)]
    for i in range(10):
        ang = 2.0 * math.pi * i / 10.0
        discs.append((math.cos(ang) * 5.2, 0.15, math.sin(ang) * 5.2, 1.15, 0.30))

    segs = 16
    for cx, cy, cz, rad, h in discs:
        top_y = cy + h * 0.5
        bot_y = cy - h * 0.5
        tc = v_offset
        positions.extend([cx, top_y, cz])
        normals.extend([0.0, 1.0, 0.0])
        uvs.extend([0.5, 0.5])
        bc = v_offset + 1
        positions.extend([cx, bot_y, cz])
        normals.extend([0.0, -1.0, 0.0])
        uvs.extend([0.5, 0.5])
        v_offset += 2

        top_ring = []
        bot_ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            x = cx + math.cos(a) * rad
            z = cz + math.sin(a) * rad
            top_ring.append(v_offset)
            positions.extend([x, top_y, z])
            normals.extend([0.0, 1.0, 0.0])
            uvs.extend([0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)])
            bot_ring.append(v_offset + 1)
            positions.extend([x, bot_y, z])
            normals.extend([math.cos(a), 0.0, math.sin(a)])
            uvs.extend([s / segs, 0.0])
            v_offset += 2

        for s in range(segs):
            sn = (s + 1) % segs
            indices.extend([tc, top_ring[sn], top_ring[s]])
            indices.extend([bc, bot_ring[s], bot_ring[sn]])
            indices.extend([top_ring[s], top_ring[sn], bot_ring[sn]])
            indices.extend([top_ring[s], bot_ring[sn], bot_ring[s]])

    pos_bytes = struct.pack(f"<{len(positions)}f", *positions)
    norm_bytes = struct.pack(f"<{len(normals)}f", *normals)
    uv_bytes = struct.pack(f"<{len(uvs)}f", *uvs)
    idx_bytes = struct.pack(f"<{len(indices)}I", *indices)

    xs = positions[0::3]
    ys = positions[1::3]
    zs = positions[2::3]
    bin_blob = pos_bytes + norm_bytes + uv_bytes + idx_bytes
    while len(bin_blob) % 4 != 0:
        bin_blob += b"\x00"

    gltf = {
        "asset": {"version": "2.0", "generator": "roblox-pets-showcase-arena"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "PetShowcaseArena"}],
        "materials": [{"name": "ShowcaseStone", "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.19, 0.30, 1.0], "metallicFactor": 0.25, "roughnessFactor": 0.45}}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(pos_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos_bytes), "byteLength": len(norm_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos_bytes) + len(norm_bytes), "byteLength": len(uv_bytes), "target": 34962},
            {"buffer": 0, "byteOffset": len(pos_bytes) + len(norm_bytes) + len(uv_bytes), "byteLength": len(idx_bytes), "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions) // 3, "type": "VEC3", "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]},
            {"bufferView": 1, "componentType": 5126, "count": len(normals) // 3, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(uvs) // 2, "type": "VEC2"},
            {"bufferView": 3, "componentType": 5125, "count": len(indices), "type": "SCALAR"},
        ],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    header = struct.pack("<3I", 0x46546C67, 2, total_len)
    chunk0 = struct.pack("<2I", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk1 = struct.pack("<2I", len(bin_blob), 0x004E4942) + bin_blob
    with open(glb_path, "wb") as f:
        f.write(header + chunk0 + chunk1)


def write_zip_from_files(zip_path, root_parent, rel_files):
    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rf in rel_files:
            zf.write(os.path.join(root_parent, rf), arcname=rf)
    size = os.path.getsize(zip_path)
    if size <= MAX_SINGLE_ZIP_BYTES:
        with zipfile.ZipFile(zip_path, "r") as zf:
            bad = zf.testzip()
            assert bad is None, f"CRC error in {zip_path}: {bad}"
        return [{"path": zip_path, "bytes": size, "entries": len(rel_files), "crc_ok": True}]

    # Auto-split if ever > 1.75 GB
    os.remove(zip_path)
    base, ext = os.path.splitext(zip_path)
    parts = []
    part_idx = 1
    idx = 0
    while idx < len(rel_files):
        p_path = f"{base}_part{part_idx}{ext}"
        count = 0
        with zipfile.ZipFile(p_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            while idx < len(rel_files):
                rf = rel_files[idx]
                zf.write(os.path.join(root_parent, rf), arcname=rf)
                idx += 1
                count += 1
                if zf.fp.tell() >= MAX_SINGLE_ZIP_BYTES:
                    break
        with zipfile.ZipFile(p_path, "r") as zf:
            assert zf.testzip() is None
        parts.append({"path": p_path, "bytes": os.path.getsize(p_path), "entries": count, "crc_ok": True})
        part_idx += 1
    return parts


def main():
    args = parse_args()
    pets_dir = os.path.abspath(args.pets_dir)
    manifests_dir = os.path.join(pets_dir, "manifests")
    reports_dir = os.path.join(pets_dir, "reports")
    os.makedirs(manifests_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    shard_files = sorted(glob.glob(os.path.join(manifests_dir, "shard_*.json")))
    if not shard_files:
        raise RuntimeError(f"No shard_*.json manifests found in {manifests_dir}")

    pets = []
    gen_failures = []
    blender_versions = set()
    for sf in shard_files:
        with open(sf, "r", encoding="utf-8") as f:
            sd = json.load(f)
        if sd.get("blender_version"):
            blender_versions.add(sd["blender_version"])
        pets.extend(sd.get("pets", []))
        gen_failures.extend(sd.get("failures", []))

    pets.sort(key=lambda x: x["id"])

    # Copy static README into packaged output folder if present
    repo_readme = os.path.abspath(os.path.join(THIS_DIR, "..", "README.md"))
    if os.path.isfile(repo_readme):
        shutil.copy2(repo_readme, os.path.join(pets_dir, "README.md"))

    # 1. Build GIFs, Master Contact Sheet, Personality & Rarity Sheets, HTML Gallery, Showcase Arena
    gif_count, master_sheet, pers_sheets, rarity_sheets, hero_sheet, arena_glb = build_gifs_sheets_and_gallery(pets_dir, pets)
    arena_glb_res = validate_glb(arena_glb, max_tris=20000, require_textures=False)
    assert arena_glb_res["status"] == "VALID", f"Showcase arena GLB invalid: {arena_glb_res}"

    # 2. Generate all 7 Luau modules + Studio Guide
    generate_all_luau_modules(pets_dir, pets)

    # 3. Write Master Manifests + CSV + Egg-to-Pet Mapping
    master_manifest = {
        "collection_name": "Ultimate 600 Premium Roblox Pet Collection",
        "blender_versions": sorted(blender_versions),
        "total_pets": len(pets),
        "egg_matched_pets": sum(1 for p in pets if not p["is_exclusive_bonus"]),
        "exclusive_bonus_pets": sum(1 for p in pets if p["is_exclusive_bonus"]),
        "total_animation_clips": sum(len(p.get("animation_fbx_relpaths", {})) for p in pets),
        "pets": pets,
    }
    with open(os.path.join(manifests_dir, "pets_600_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(master_manifest, f, indent=2)

    egg_map = [
        {
            "source_egg_instance_id": p["source_egg_instance_id"],
            "source_egg_variety_id": p["source_egg_variety_id"],
            "source_egg_variety_name": p["source_egg_variety_name"],
            "pet_id": p["pet_id"],
            "pet_name": p["name"],
            "personality": p["personality"],
            "species": p["species_label"],
            "anatomy": p["anatomy"],
            "rarity": p["rarity"],
        }
        for p in pets if not p["is_exclusive_bonus"]
    ]
    with open(os.path.join(manifests_dir, "egg_to_pet_mapping.json"), "w", encoding="utf-8") as f:
        json.dump(egg_map, f, indent=2)

    csv_path = os.path.join(manifests_dir, "pets_summary.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "pet_id", "name", "source_egg_instance_id", "biome", "personality", "species", "anatomy", "rarity", "variant", "locomotion", "move5", "tris", "bones", "glb", "rigged_fbx"])
        for p in pets:
            w.writerow([
                p["id"], p["pet_id"], p["name"], p["source_egg_instance_id"] or "BONUS",
                p["biome"], p["personality"], p["species_label"], p["anatomy"], p["rarity"],
                p["special_variant"], p["locomotion"], p["move5_name"],
                p["mesh_stats"]["triangle_count"], p["rig_stats"]["bone_count"],
                p["glb_relpath"], p["rigged_fbx_relpath"],
            ])

    # 4. Automated Full Verification Audit
    unique_ids = {p["pet_id"] for p in pets}
    unique_names = {p["name"] for p in pets}
    egg_mapped_ids = {p["source_egg_instance_id"] for p in pets if not p["is_exclusive_bonus"]}
    bonus_count = sum(1 for p in pets if p["is_exclusive_bonus"])

    glbs_ok = sum(1 for p in pets if os.path.isfile(os.path.join(pets_dir, p["glb_relpath"])))
    fbxs_ok = sum(1 for p in pets if os.path.isfile(os.path.join(pets_dir, p["rigged_fbx_relpath"])))
    anim_clips_ok = sum(
        sum(1 for rel in p["animation_fbx_relpaths"].values() if os.path.isfile(os.path.join(pets_dir, rel)))
        for p in pets
    )
    tex_files_ok = sum(
        sum(1 for rel in p["texture_relpaths"].values() if os.path.isfile(os.path.join(pets_dir, rel)))
        for p in pets
    )
    thumbs_ok = sum(1 for p in pets if os.path.isfile(os.path.join(pets_dir, p["thumbnail_relpath"])))

    required_luau = [
        "PetCatalog.luau", "PetAnimationCatalog.luau", "PetFollowController.luau",
        "PetEquipController.luau", "PetFormationController.luau", "PetCollectionConfig.luau",
        "PetRarityConfig.luau", "RobloxPetsGuide.md",
    ]
    luau_ok = sum(1 for fn in required_luau if os.path.isfile(os.path.join(pets_dir, "roblox", fn)))

    errors = []
    if len(pets) != len(PET_CATALOG):
        errors.append(f"Expected {len(PET_CATALOG)} pets, got {len(pets)}")
    if len(unique_ids) != len(PET_CATALOG):
        errors.append(f"Unique IDs mismatch: {len(unique_ids)}")
    if len(unique_names) != len(PET_CATALOG):
        errors.append(f"Unique names mismatch: {len(unique_names)}")
    if len(egg_mapped_ids) != 560:
        errors.append(f"Expected 560 mapped eggs, got {len(egg_mapped_ids)}")
    if bonus_count != 40:
        errors.append(f"Expected 40 bonus pets, got {bonus_count}")
    if glbs_ok != 600 or fbxs_ok != 600:
        errors.append(f"Model export mismatch: glbs={glbs_ok}, rigged_fbx={fbxs_ok}")
    if anim_clips_ok != 3000:
        errors.append(f"Expected 3000 animation clips, got {anim_clips_ok}")
    if tex_files_ok != 3600:
        errors.append(f"Expected 3600 textures, got {tex_files_ok}")
    if thumbs_ok != 600 or gif_count != 600:
        errors.append(f"Preview mismatch: thumbs={thumbs_ok}, gifs={gif_count}")
    if luau_ok != len(required_luau):
        errors.append(f"Luau files mismatch: {luau_ok}/{len(required_luau)}")
    if gen_failures:
        errors.append(f"Generation failures reported: {len(gen_failures)}")

    val_report = {
        "expected_pets": len(PET_CATALOG),
        "actual_unique_pets": len(unique_ids),
        "egg_matched_pets": len(egg_mapped_ids),
        "exclusive_bonus_pets": bonus_count,
        "glb_models_verified": glbs_ok,
        "rigged_fbx_verified": fbxs_ok,
        "animation_clips_verified": anim_clips_ok,
        "textures_verified": tex_files_ok,
        "thumbnails_verified": thumbs_ok,
        "animation_gifs_verified": gif_count,
        "luau_files_verified": luau_ok,
        "generation_failures": gen_failures,
        "errors": errors,
        "status": "COMPLETE_VERIFIED" if not errors else "FAILED",
    }

    with open(os.path.join(manifests_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(val_report, f, indent=2)
    with open(os.path.join(reports_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(val_report, f, indent=2)

    # 5. Build Collection ZIP and Preview ZIP, then write final ZIP sizes back into reports
    root_parent = os.path.dirname(pets_dir)
    top_name = os.path.basename(pets_dir)
    all_rel = []
    for root, _, files in os.walk(pets_dir):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            all_rel.append(os.path.relpath(full, root_parent).replace("\\", "/"))
    all_rel.sort()

    # Main Collection ZIP: models, rigged_fbx, animations, textures, thumbnails, contact sheet, manifests, roblox, reports, README
    col_files = [
        r for r in all_rel
        if not r.startswith(f"{top_name}/renders/") and not r.startswith(f"{top_name}/previews/animations/")
    ]
    prev_files = [
        r for r in all_rel
        if r.startswith(f"{top_name}/thumbnails/")
        or r.startswith(f"{top_name}/renders/")
        or r.startswith(f"{top_name}/previews/")
        or r.startswith(f"{top_name}/manifests/")
        or r.startswith(f"{top_name}/reports/")
    ]

    col_zips = write_zip_from_files(os.path.abspath(args.collection_zip), root_parent, col_files)
    prev_zips = write_zip_from_files(os.path.abspath(args.preview_zip), root_parent, prev_files)

    val_report["zips"] = {"collection_zip": col_zips, "preview_zip": prev_zips}
    with open(os.path.join(manifests_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(val_report, f, indent=2)
    with open(os.path.join(reports_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(val_report, f, indent=2)

    summary_md = f"""# 600 Premium Roblox Pets — Validation Summary

- **Status:** `{val_report['status']}`
- **Unique Pets:** `{val_report['actual_unique_pets']} / {val_report['expected_pets']}` (`560` egg-matched + `40` exclusive bonus)
- **Rigged FBX Models:** `{val_report['rigged_fbx_verified']} / 600`
- **GLB Preview Models:** `{val_report['glb_models_verified']} / 600`
- **Keyframed Animation Clips:** `{val_report['animation_clips_verified']} / 3000`
- **PBR Texture Maps:** `{val_report['textures_verified']} / 3600`
- **Thumbnails / Preview GIFs:** `{val_report['thumbnails_verified']}` / `{val_report['animation_gifs_verified']}`
- **Luau Modules + Guide:** `{val_report['luau_files_verified']} / {len(required_luau)}`
- **Collection ZIP:** `{sum(z['bytes'] for z in col_zips):,} bytes` ({len(col_zips)} archive(s), CRC OK)
- **Preview ZIP:** `{sum(z['bytes'] for z in prev_zips):,} bytes` ({len(prev_zips)} archive(s), CRC OK)
"""
    with open(os.path.join(reports_dir, "validation_summary.md"), "w", encoding="utf-8") as f:
        f.write(summary_md)

    print(json.dumps(val_report, indent=2))
    if errors and not args.allow_partial:
        sys.exit(1)


if __name__ == "__main__":
    main()
