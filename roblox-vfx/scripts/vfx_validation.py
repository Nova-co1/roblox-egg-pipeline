"""Automated validator for the 185+ Roblox VFX collection, Luau suite, assets, and ZIPs."""

import glob
import json
import os
import sys
import zipfile

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_SCRIPTS = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "scripts"))
for p in (THIS_DIR, ROOT_SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

from vfx_catalog import TEXTURE_SPRITES, VFX_CATALOG, VFX_MESHES
from validate_glb import validate_glb


REQUIRED_LUAU_FILES = (
    "VFXCatalog.luau",
    "VFXManager.luau",
    "EggHatchVFX.luau",
    "MonsterMovementVFX.luau",
    "RarityVFX.luau",
    "CombatVFX.luau",
    "RewardVFX.luau",
    "ElementalAndWorldVFX.luau",
    "RobloxVFXGuide.md",
)


def validate_vfx_collection(vfx_dir: str, collection_zip: str = None, preview_zip: str = None):
    errors = []
    warnings = []

    # 1. Check catalog count & uniqueness
    if len(VFX_CATALOG) < 180:
        errors.append(f"Expected >= 180 unique VFX, found {len(VFX_CATALOG)}")

    seen_ids = set()
    seen_names = set()
    for fx in VFX_CATALOG:
        if fx["id"] in seen_ids:
            errors.append(f"Duplicate effect ID: {fx['id']}")
        seen_ids.add(fx["id"])
        if fx["name"] in seen_names:
            errors.append(f"Duplicate effect name: {fx['name']}")
        seen_names.add(fx["name"])
        if not fx["layers"] or len(fx["layers"]) < 2:
            errors.append(f"Effect {fx['id']} has < 2 layers")
        if not fx["spawn_instructions"] or not fx["cleanup_instructions"]:
            errors.append(f"Effect {fx['id']} missing spawn/cleanup instructions")

    # 2. Check all textures exist
    for sp in TEXTURE_SPRITES:
        tp = os.path.join(vfx_dir, "textures", f"{sp}.png")
        if not os.path.isfile(tp) or os.path.getsize(tp) < 100:
            errors.append(f"Missing/empty texture sprite: {tp}")

    # 3. Check all custom 3D VFX meshes exist & pass GLB 2.0 validation
    validated_meshes = 0
    for mh in VFX_MESHES:
        mp = os.path.join(vfx_dir, "meshes", f"{mh}.glb")
        if not os.path.isfile(mp):
            errors.append(f"Missing 3D VFX mesh: {mp}")
        else:
            try:
                validate_glb(mp, max_tris=20000, require_textures=False)
                validated_meshes += 1
            except Exception as exc:
                errors.append(f"Invalid VFX GLB {mh}: {exc}")

    # 4. Verify all effect references resolve
    for fx in VFX_CATALOG:
        for ly in fx["layers"]:
            if ly["texture"] not in TEXTURE_SPRITES:
                errors.append(f"{fx['id']} references unknown texture {ly['texture']}")
        if fx["mesh_vfx"] and fx["mesh_vfx"] not in VFX_MESHES:
            errors.append(f"{fx['id']} references unknown mesh {fx['mesh_vfx']}")

    # 5. Check all Luau modules exist and are non-empty
    roblox_dir = os.path.join(vfx_dir, "roblox")
    luau_ok = 0
    for fname in REQUIRED_LUAU_FILES:
        fp = os.path.join(roblox_dir, fname)
        if not os.path.isfile(fp) or os.path.getsize(fp) < 100:
            errors.append(f"Missing or empty Roblox file: {fp}")
        else:
            luau_ok += 1

    # 6. Check thumbnails & animated GIFs
    thumbs_ok = 0
    gifs_ok = 0
    for fx in VFX_CATALOG:
        tp = os.path.join(vfx_dir, "thumbnails", f"{fx['id']}.png")
        gp = os.path.join(vfx_dir, "previews", "animations", f"{fx['id']}.gif")
        if os.path.isfile(tp) and os.path.getsize(tp) > 200:
            thumbs_ok += 1
        else:
            errors.append(f"Missing thumbnail for {fx['id']}")
        if os.path.isfile(gp) and os.path.getsize(gp) > 200:
            gifs_ok += 1
        else:
            errors.append(f"Missing animation GIF for {fx['id']}")

    # 7. Check JSON manifests parse cleanly
    for jf in ("manifests/vfx_manifest.json", "manifests/category_index.json"):
        jp = os.path.join(vfx_dir, jf)
        if not os.path.isfile(jp):
            errors.append(f"Missing JSON manifest: {jp}")
        else:
            try:
                with open(jp, "r", encoding="utf-8") as f:
                    json.load(f)
            except Exception as exc:
                errors.append(f"Broken JSON {jf}: {exc}")

    # 8. Check ZIP integrity
    zip_info = {}
    for label, zp in (("collection_zip", collection_zip), ("preview_zip", preview_zip)):
        if zp:
            if not os.path.isfile(zp):
                errors.append(f"Missing ZIP archive: {zp}")
            else:
                with zipfile.ZipFile(zp) as zf:
                    bad = zf.testzip()
                    if bad is not None:
                        errors.append(f"Corrupted ZIP entry {bad} in {zp}")
                    zip_info[label] = {
                        "path": zp,
                        "bytes": os.path.getsize(zp),
                        "entries": len(zf.namelist()),
                        "crc_ok": bad is None,
                    }

    return {
        "expected_vfx_count": len(VFX_CATALOG),
        "unique_vfx_ids": len(seen_ids),
        "unique_vfx_names": len(seen_names),
        "textures_verified": len(TEXTURE_SPRITES),
        "meshes_verified": validated_meshes,
        "luau_files_verified": luau_ok,
        "thumbnails_verified": thumbs_ok,
        "gifs_verified": gifs_ok,
        "zips": zip_info,
        "errors": errors,
        "warnings": warnings,
        "status": "COMPLETE_VERIFIED" if not errors else "FAILED",
    }
