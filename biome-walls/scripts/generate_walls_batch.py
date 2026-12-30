"""Fault-tolerant sharded Blender generator for the 59 modular 3D biome walls.

Usage (headless Blender):
    blender --background -noaudio --python biome-walls/scripts/generate_walls_batch.py -- \
        --output-dir output/biome-walls --shard 0 --num-shards 5 --tex-size 512
"""

import argparse
import json
import os
import sys
import traceback

import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_SCRIPTS_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "scripts"))
for p in (THIS_DIR, ROOT_SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from wall_catalog import WALL_CATALOG
from wall_geometry import build_wall_object, verify_blender_wall_mesh
from wall_materials import DEFAULT_TEX_SIZE, bake_and_apply_wall_textures
from validate_glb import validate_glb


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Batch-generate 59 biome wall GLBs in headless Blender.")
    parser.add_argument("--output-dir", default="output/biome-walls", help="Output root for biome-walls artifacts.")
    parser.add_argument("--shard", type=int, default=0, help="0-based shard index.")
    parser.add_argument("--num-shards", type=int, default=1, help="Total number of shards.")
    parser.add_argument("--tex-size", type=int, default=DEFAULT_TEX_SIZE, help="Baked PBR texture size.")
    parser.add_argument("--ids", default="", help="Optional comma-separated wall IDs.")
    return parser.parse_args(argv)


def export_glb(obj, glb_path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
        export_extras=True,
    )


def generate_wall(wall_spec, out_root, tex_size):
    slug = wall_spec["slug"]
    wid = wall_spec["id"]

    models_dir = os.path.join(out_root, "models")
    tex_dir = os.path.join(out_root, "textures", slug)
    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(tex_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build_wall_object(wall_spec)

    mat = bpy.data.materials.new(name=f"{slug}_mat")
    obj.data.materials.append(mat)
    tex_paths = bake_and_apply_wall_textures(obj, mat, wall_spec, tex_dir, tex_size=tex_size)

    temp_attr = obj.data.color_attributes.get("WallMasks")
    if temp_attr is not None:
        obj.data.color_attributes.remove(temp_attr)

    mesh_stats = verify_blender_wall_mesh(obj)

    obj["wall_id"] = wid
    obj["wall_slug"] = slug
    obj["biome_name"] = wall_spec["name"]
    obj["group"] = wall_spec["group"]
    obj["hex_color"] = wall_spec["hex_color"]
    obj["rarity"] = wall_spec["rarity"]
    obj["theme"] = wall_spec["theme"]
    obj["style"] = wall_spec["style"]

    glb_path = os.path.join(models_dir, f"{slug}.glb")
    export_glb(obj, glb_path)
    val_report = validate_glb(glb_path, max_tris=20000, require_textures=True)

    return {
        "id": wid,
        "slug": slug,
        "name": wall_spec["name"],
        "group": wall_spec["group"],
        "source_index": wall_spec["source_index"],
        "rarity": wall_spec["rarity"],
        "theme": wall_spec["theme"],
        "hex_color": wall_spec["hex_color"],
        "secondary_hex": wall_spec["secondary_hex"],
        "accent_hex": wall_spec["accent_hex"],
        "style": wall_spec["style"],
        "pattern": wall_spec["pattern"],
        "decorations": wall_spec["decorations"],
        "glb_relpath": f"models/{slug}.glb",
        "file_size_bytes": val_report["file_size_bytes"],
        "textures": {k: f"textures/{slug}/{os.path.basename(v)}" for k, v in tex_paths.items()},
        "mesh_stats": mesh_stats,
        "validation_status": val_report["status"],
    }


def main():
    args = parse_args()
    out_root = os.path.abspath(args.output_dir)
    manifests_dir = os.path.join(out_root, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    if args.ids.strip():
        wanted = {int(x.strip()) for x in args.ids.split(",") if x.strip()}
        selected = [w for w in WALL_CATALOG if w["id"] in wanted]
    else:
        selected = [w for idx, w in enumerate(WALL_CATALOG) if idx % args.num_shards == args.shard]

    walls_out = []
    failures_out = []

    print(f"[Wall Shard {args.shard}/{args.num_shards}] Generating {len(selected)} walls...")
    for wall_spec in selected:
        try:
            print(f" -> Building #{wall_spec['id']:02d} {wall_spec['name']} ({wall_spec['hex_color']}, {wall_spec['style']})...")
            record = generate_wall(wall_spec, out_root, args.tex_size)
            walls_out.append(record)
            print(f"    OK: {record['mesh_stats']['triangle_count']} tris, {record['file_size_bytes']} bytes")
        except Exception as exc:
            err = {
                "wall_id": wall_spec["id"],
                "slug": wall_spec["slug"],
                "name": wall_spec["name"],
                "error": str(exc),
                "traceback": traceback.format_exc(),
            }
            failures_out.append(err)
            print(f"    FAILED #{wall_spec['id']:02d} {wall_spec['name']}: {exc}", file=sys.stderr)

    shard_report = {
        "shard": args.shard,
        "num_shards": args.num_shards,
        "blender_version": bpy.app.version_string,
        "walls_succeeded": len(walls_out),
        "failures": failures_out,
        "walls": walls_out,
    }
    shard_path = os.path.join(manifests_dir, f"shard_{args.shard}.json")
    with open(shard_path, "w", encoding="utf-8") as f:
        json.dump(shard_report, f, indent=2)

    print(f"[Wall Shard {args.shard}] Complete: {len(walls_out)} succeeded, {len(failures_out)} failed.")


if __name__ == "__main__":
    main()
