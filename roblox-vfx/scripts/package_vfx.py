"""Package 185+ Roblox VFX collection: GIFs, category sheets, contact sheet, Luau suite, manifests, ZIPs & validation."""

import argparse
import glob
import json
import os
import shutil
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from vfx_catalog import VFX_ALIASES, VFX_CATALOG
from vfx_luau_generator import generate_luau_suite
from vfx_validation import validate_vfx_collection


def parse_args():
    parser = argparse.ArgumentParser(description="Package & validate 185+ Roblox VFX collection.")
    parser.add_argument("--vfx-dir", default="output/roblox-vfx")
    parser.add_argument("--collection-zip", default="output/ultimate_roblox_vfx_collection.zip")
    parser.add_argument("--preview-zip", default="output/ultimate_roblox_vfx_preview.zip")
    return parser.parse_args()


def build_gifs_and_sheets(vfx_dir):
    anim_dir = os.path.join(vfx_dir, "previews", "animations")
    os.makedirs(anim_dir, exist_ok=True)
    font = ImageFont.load_default()

    # 1. Animated GIF per VFX
    for fx in VFX_CATALOG:
        frames_dir = os.path.join(vfx_dir, "previews", "_frames", fx["id"])
        files = sorted(glob.glob(os.path.join(frames_dir, "f*.png")))
        if files:
            imgs = [Image.open(fp).convert("RGBA") for fp in files]
            imgs[0].save(
                os.path.join(anim_dir, f"{fx['id']}.gif"),
                save_all=True,
                append_images=imgs[1:],
                duration=200,
                loop=0,
                disposal=2,
            )
            shutil.rmtree(frames_dir, ignore_errors=True)

    # 2. Category Preview Sheets (8 sheets)
    cats = {}
    for fx in VFX_CATALOG:
        cats.setdefault(fx["category"], []).append(fx)

    category_index = {}
    for cat, items in cats.items():
        cols = 5
        rows = (len(items) + cols - 1) // cols
        cw, ch = 220, 240
        hh = 54
        sheet = Image.new("RGB", (cols * cw, hh + rows * ch), (12, 14, 24))
        draw = ImageDraw.Draw(sheet)
        draw.text((18, 16), f"ROBLOX VFX CATEGORY: {cat.upper()} ({len(items)} EFFECTS)", fill=(255, 224, 130), font=font)
        for i, fx in enumerate(items):
            r, c = i // cols, i % cols
            x0, y0 = c * cw, hh + r * ch
            tp = os.path.join(vfx_dir, "thumbnails", f"{fx['id']}.png")
            if os.path.isfile(tp):
                im = Image.open(tp).convert("RGB").resize((200, 200), Image.Resampling.LANCZOS)
                sheet.paste(im, (x0 + 10, y0 + 4))
            draw.rectangle([x0 + 4, y0 + 2, x0 + cw - 4, y0 + ch - 4], outline=(48, 56, 82), width=1)
            draw.text((x0 + 10, y0 + 208), f"#{fx['index']} {fx['name']}"[:26], fill=(240, 244, 255), font=font)
            draw.text((x0 + 10, y0 + 222), f"{fx['performance_class']} | {fx['duration']}s"[:26], fill=(150, 200, 240), font=font)

        sheet_rel = f"previews/category_{cat.lower()}.png"
        sheet.save(os.path.join(vfx_dir, sheet_rel), optimize=True)
        category_index[cat] = {
            "count": len(items),
            "preview_sheet": sheet_rel,
            "effect_ids": [x["id"] for x in items],
        }

    # 3. Master Contact Sheet (15 columns x 13 rows = 195 cells for 185 VFX)
    cols, rows = 15, 13
    cw, ch, hh = 150, 166, 68
    master = Image.new("RGB", (cols * cw, hh + rows * ch), (10, 12, 20))
    mdraw = ImageDraw.Draw(master)
    mdraw.text((24, 18), f"ULTIMATE ROBLOX VFX COLLECTION — {len(VFX_CATALOG)} UNIQUE EFFECTS", fill=(255, 224, 120), font=font)
    mdraw.text((24, 38), "Egg (25) | Monster (30) | Rarity (20) | Elemental (30) | Combat (25) | Environment (20) | Reward/UI (20) | Special (15)", fill=(170, 195, 230), font=font)
    for idx, fx in enumerate(VFX_CATALOG):
        r, c = idx // cols, idx % cols
        x0, y0 = c * cw, hh + r * ch
        tp = os.path.join(vfx_dir, "thumbnails", f"{fx['id']}.png")
        if os.path.isfile(tp):
            im = Image.open(tp).convert("RGB").resize((136, 136), Image.Resampling.LANCZOS)
            master.paste(im, (x0 + 7, y0 + 4))
        mdraw.text((x0 + 6, y0 + 144), f"{fx['index']}.{fx['name']}"[:20], fill=(235, 240, 252), font=font)
    master.save(os.path.join(vfx_dir, "previews", "contact_sheet_185_vfx.png"), optimize=True)

    # 4. HTML Preview Index
    html_cards = []
    for fx in VFX_CATALOG:
        html_cards.append(
            f"<div class='card'><img src='../thumbnails/{fx['id']}.png' alt='{fx['name']}'/>"
            f"<div><b>#{fx['index']} {fx['name']}</b><br/><span>{fx['category']} · {fx['performance_class']}</span></div></div>"
        )
    html_doc = (
        "<!doctype html><html><head><meta charset='utf-8'><title>Roblox VFX Collection (185)</title>"
        "<style>body{background:#0b0e18;color:#eef2ff;font-family:sans-serif;padding:20px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px}"
        ".card{background:#151a2e;border:1px solid #293254;border-radius:8px;padding:8px;font-size:12px}"
        ".card img{width:100%;border-radius:6px}span{color:#93c5fd}</style></head><body>"
        f"<h1>Ultimate Roblox VFX Collection ({len(VFX_CATALOG)} Effects)</h1><div class='grid'>{''.join(html_cards)}</div></body></html>"
    )
    with open(os.path.join(vfx_dir, "previews", "index.html"), "w", encoding="utf-8") as f:
        f.write(html_doc)

    return category_index


def write_zip(entries, zip_path):
    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for full, arc in entries:
            zf.write(full, arc)


def main():
    args = parse_args()
    vfx_dir = os.path.abspath(args.vfx_dir)
    manifests_dir = os.path.join(vfx_dir, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    # Generate all Luau modules
    generate_luau_suite(os.path.join(vfx_dir, "roblox"))

    # Copy README.md into output root
    src_readme = os.path.abspath(os.path.join(THIS_DIR, "..", "README.md"))
    if os.path.isfile(src_readme):
        shutil.copy2(src_readme, os.path.join(vfx_dir, "README.md"))

    # Build GIFs, category sheets, contact sheet & HTML index
    category_index = build_gifs_and_sheets(vfx_dir)

    with open(os.path.join(manifests_dir, "category_index.json"), "w", encoding="utf-8") as f:
        json.dump(category_index, f, indent=2)

    manifest = {
        "collection_name": "Ultimate Roblox 185+ VFX Collection",
        "total_vfx": len(VFX_CATALOG),
        "aliases": VFX_ALIASES,
        "effects": VFX_CATALOG,
    }
    with open(os.path.join(manifests_dir, "vfx_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    # Build Preview ZIP
    prev_roots = ("thumbnails", "previews", "showcase")
    prev_entries = []
    for r in prev_roots:
        p = os.path.join(vfx_dir, r)
        if os.path.isdir(p):
            for dp, _, fns in os.walk(p):
                for fn in sorted(fns):
                    full = os.path.join(dp, fn)
                    rel = os.path.relpath(full, vfx_dir).replace("\\", "/")
                    prev_entries.append((full, f"roblox-vfx/{rel}"))
    prev_zip_abs = os.path.abspath(args.preview_zip)
    write_zip(prev_entries, prev_zip_abs)

    # Build Full Collection ZIP
    full_roots = ("roblox", "textures", "meshes", "manifests", "thumbnails", "previews", "showcase", "README.md")
    full_entries = []
    for r in full_roots:
        p = os.path.join(vfx_dir, r)
        if os.path.isfile(p):
            full_entries.append((p, f"roblox-vfx/{r}"))
        elif os.path.isdir(p):
            for dp, _, fns in os.walk(p):
                for fn in sorted(fns):
                    full = os.path.join(dp, fn)
                    rel = os.path.relpath(full, vfx_dir).replace("\\", "/")
                    full_entries.append((full, f"roblox-vfx/{rel}"))
    col_zip_abs = os.path.abspath(args.collection_zip)
    write_zip(full_entries, col_zip_abs)

    # Run validation report
    report = validate_vfx_collection(vfx_dir, col_zip_abs, prev_zip_abs)
    with open(os.path.join(manifests_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # Re-write collection ZIP so validation_report.json inside manifests/ is included cleanly!
    full_entries_with_report = [e for e in full_entries if not e[1].endswith("validation_report.json")]
    full_entries_with_report.append((os.path.join(manifests_dir, "validation_report.json"), "roblox-vfx/manifests/validation_report.json"))
    write_zip(full_entries_with_report, col_zip_abs)

    print(json.dumps(report, indent=2))
    if report["status"] != "COMPLETE_VERIFIED":
        sys.exit(1)


if __name__ == "__main__":
    main()
