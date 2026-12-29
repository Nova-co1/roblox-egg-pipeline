"""Fault-tolerant batch generator for the 50 biome egg varieties & 560 instances.

Usage (inside headless Blender):
    blender --background -noaudio --python scripts/generate_batch.py -- \
        --output-dir output/collection --shard 0 --num-shards 5
"""

import argparse
import json
import os
import sys
import traceback

import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from egg_catalog import EGG_CATALOG, get_instance_count
from egg_geometry import build_egg_object, verify_blender_mesh
from egg_materials import DEFAULT_TEX_SIZE, bake_and_apply_pbr_textures
from validate_glb import validate_glb


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Batch-generate biome eggs and instances in Blender.")
    parser.add_argument("--output-dir", default="output/collection", help="Root output directory.")
    parser.add_argument("--shard", type=int, default=0, help="0-based shard index.")
    parser.add_argument("--num-shards", type=int, default=1, help="Total number of shards.")
    parser.add_argument("--tex-size", type=int, default=DEFAULT_TEX_SIZE, help="Baked texture resolution.")
    parser.add_argument("--ids", default="", help="Optional comma-separated egg IDs to generate (e.g. '1,2,49').")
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


def generate_variety(egg_spec, out_root, tex_size):
    slug = egg_spec["slug"]
    egg_id = egg_spec["id"]
    instance_count = get_instance_count(egg_id)

    varieties_dir = os.path.join(out_root, "models", "varieties")
    instances_dir = os.path.join(out_root, "models", "instances")
    tex_dir = os.path.join(out_root, "textures", slug)
    os.makedirs(varieties_dir, exist_ok=True)
    os.makedirs(instances_dir, exist_ok=True)
    os.makedirs(tex_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = build_egg_object(egg_spec)

    mat = bpy.data.materials.new(name=f"{slug}_mat")
    obj.data.materials.append(mat)
    tex_paths = bake_and_apply_pbr_textures(obj, mat, egg_spec, tex_dir, tex_size=tex_size)

    # Remove temporary procedural mask attribute before GLB export
    temp_attr = obj.data.color_attributes.get("EggMasks")
    if temp_attr is not None:
        obj.data.color_attributes.remove(temp_attr)

    mesh_stats = verify_blender_mesh(obj)

    # Export master variety GLB
    obj["variety_id"] = egg_id
    obj["variety_slug"] = slug
    obj["variety_name"] = egg_spec["name"]
    obj["rarity"] = egg_spec["rarity"]
    obj["archetype"] = egg_spec["archetype"]

    variety_glb = os.path.join(varieties_dir, f"{slug}.glb")
    export_glb(obj, variety_glb)
    variety_val = validate_glb(variety_glb, max_tris=20000)

    # Export individual instances (12 for 01..10, 11 for 11..50)
    instance_records = []
    for local_idx in range(1, instance_count + 1):
        inst_id = f"{slug}_{local_idx:02d}"
        scale_factor = 1.0 if local_idx == 1 else round(0.96 + 0.012 * ((local_idx - 1) % 7), 4)
        obj.name = inst_id
        obj.data.name = f"{inst_id}_mesh"
        obj.scale = (scale_factor, scale_factor, scale_factor)
        obj["instance_id"] = inst_id
        obj["variant_number"] = local_idx
        obj["scale_factor"] = scale_factor

        inst_glb = os.path.join(instances_dir, f"{inst_id}.glb")
        export_glb(obj, inst_glb)
        inst_val = validate_glb(inst_glb, max_tris=20000)

        instance_records.append(
            {
                "instance_id": inst_id,
                "variety_id": egg_id,
                "variety_slug": slug,
                "variety_name": egg_spec["name"],
                "rarity": egg_spec["rarity"],
                "variant_number": local_idx,
                "scale_factor": scale_factor,
                "glb_relpath": f"models/instances/{inst_id}.glb",
                "file_size_bytes": inst_val["file_size_bytes"],
                "triangles": inst_val["triangles"],
                "validation_status": inst_val["status"],
            }
        )

    obj.scale = (1.0, 1.0, 1.0)

    return {
        "variety": {
            "id": egg_id,
            "slug": slug,
            "name": egg_spec["name"],
            "rarity": egg_spec["rarity"],
            "archetype": egg_spec["archetype"],
            "pattern": egg_spec["pattern"],
            "decorations": egg_spec["decorations"],
            "colors": egg_spec["colors"],
            "instance_count": instance_count,
            "glb_relpath": f"models/varieties/{slug}.glb",
            "file_size_bytes": variety_val["file_size_bytes"],
            "textures": {k: f"textures/{slug}/{os.path.basename(v)}" for k, v in tex_paths.items()},
            "mesh_stats": mesh_stats,
            "validation_status": variety_val["status"],
        },
        "instances": instance_records,
    }


def main():
    args = parse_args()
    out_root = os.path.abspath(args.output_dir)
    manifests_dir = os.path.join(out_root, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    if args.ids.strip():
        wanted = {int(x.strip()) for x in args.ids.split(",") if x.strip()}
        selected = [e for e in EGG_CATALOG if e["id"] in wanted]
    else:
        selected = [e for idx, e in enumerate(EGG_CATALOG) if idx % args.num_shards == args.shard]

    varieties_out = []
    instances_out = []
    failures_out = []

    print(f"[Shard {args.shard}/{args.num_shards}] Generating {len(selected)} varieties...")
    for egg_spec in selected:
        try:
            print(f" -> Building #{egg_spec['id']:02d} {egg_spec['name']} ({egg_spec['rarity']})...")
            result = generate_variety(egg_spec, out_root, args.tex_size)
            varieties_out.append(result["variety"])
            instances_out.extend(result["instances"])
            print(
                f"    OK: {result['variety']['mesh_stats']['triangle_count']} tris, "
                f"{len(result['instances'])} instances validated."
            )
        except Exception as exc:
            err_info = {
                "variety_id": egg_spec["id"],
                "slug": egg_spec["slug"],
                "name": egg_spec["name"],
                "error": str(exc),
                "traceback": traceback.format_exc(),
            }
            failures_out.append(err_info)
            print(f"    FAILED #{egg_spec['id']:02d} {egg_spec['name']}: {exc}", file=sys.stderr)

    shard_report = {
        "shard": args.shard,
        "num_shards": args.num_shards,
        "blender_version": bpy.app.version_string,
        "varieties_succeeded": len(varieties_out),
        "instances_succeeded": len(instances_out),
        "failures": failures_out,
        "varieties": varieties_out,
        "instances": instances_out,
    }
    shard_file = os.path.join(manifests_dir, f"shard_{args.shard}.json")
    with open(shard_file, "w", encoding="utf-8") as f:
        json.dump(shard_report, f, indent=2)

    print(
        f"[Shard {args.shard}] Done: {len(varieties_out)} varieties, "
        f"{len(instances_out)} instances, {len(failures_out)} failures."
    )


if __name__ == "__main__":
    main()
