"""Headless Blender 4.2.3 LTS sharded generator for the 600 Premium Roblox Pets.

Usage:
    blender --background -noaudio --python roblox-pets/scripts/generate_pets_batch.py -- \
        --output-dir output/roblox-pets --shard 0 --num-shards 20
"""

import argparse
import json
import os
import sys
import traceback
import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from pet_catalog import PET_CATALOG  # noqa: E402
from pet_geometry import build_pet_geometry  # noqa: E402
from pet_rigging import create_rig_for_pet, verify_rig_and_weights  # noqa: E402
from pet_materials import generate_pet_textures, assign_pet_pbr_material  # noqa: E402
from pet_animations import generate_pet_animations  # noqa: E402
from pet_exporters import export_pet_glb, export_rigged_fbx, export_pet_animation_fbxs  # noqa: E402
from pet_render import render_pet_presentation  # noqa: E402
from pet_validation import validate_pet_exports  # noqa: E402


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Generate a shard of the 600 Roblox Pets.")
    parser.add_argument("--output-dir", default="output/roblox-pets")
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--num-shards", type=int, default=1)
    parser.add_argument("--pet-id", type=int, default=None, help="Optional single pet numeric ID for testing.")
    parser.add_argument("--allow-partial", action="store_true")
    return parser.parse_args(argv)


def process_single_pet(pet_spec, out_root):
    slug = pet_spec["slug"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 30

    # 1. Geometry + Semantic UVs + Anatomical Weights
    mesh_obj, index_weights, mesh_stats = build_pet_geometry(pet_spec)

    # 2. Custom Skeleton + Normalized Skin Weights
    arm_obj = create_rig_for_pet(pet_spec, mesh_obj, index_weights)
    rig_stats = verify_rig_and_weights(arm_obj, mesh_obj)

    # 3. 6-Map Procedural PBR Textures + Principled Material
    tex_paths = generate_pet_textures(pet_spec, out_root)
    assign_pet_pbr_material(mesh_obj, pet_spec, tex_paths)

    # 4. 5 Keyframed Animation Clips
    actions = generate_pet_animations(arm_obj, pet_spec)

    # 5. Export GLB + Rigged FBX + 5 Animated FBXs
    glb_path = os.path.join(out_root, "models", f"{slug}.glb")
    rigged_fbx_path = os.path.join(out_root, "rigged_fbx", f"{slug}.fbx")
    anim_dir = os.path.join(out_root, "animations", slug)

    export_pet_glb(arm_obj, mesh_obj, actions, glb_path)
    export_rigged_fbx(arm_obj, mesh_obj, rigged_fbx_path)
    anim_fbxs = export_pet_animation_fbxs(arm_obj, mesh_obj, actions, anim_dir, slug)

    # 6. Studio Thumbnail + 2 Multi-Angle Renders + 4 Action GIF Frames
    render_paths = render_pet_presentation(arm_obj, mesh_obj, actions, pet_spec, out_root)

    # 7. Round-trip GLB + Rigged FBX + Animated FBX Playback Validation
    val_report = validate_pet_exports(pet_spec, glb_path, rigged_fbx_path, anim_fbxs, tex_paths, render_paths)

    rec = dict(pet_spec)
    rec["mesh_stats"] = mesh_stats
    rec["rig_stats"] = rig_stats
    rec["glb_relpath"] = f"models/{slug}.glb"
    rec["rigged_fbx_relpath"] = f"rigged_fbx/{slug}.fbx"
    rec["thumbnail_relpath"] = f"thumbnails/{slug}.png"
    rec["render_relpaths"] = {
        "three_quarter": f"renders/{slug}/three_quarter.png",
        "front": f"renders/{slug}/front.png",
    }
    rec["animation_fbx_relpaths"] = {
        aname: f"animations/{slug}/{slug}_{aname}.fbx" for aname in anim_fbxs
    }
    rec["texture_relpaths"] = {
        k: f"textures/{slug}/{os.path.basename(v)}" for k, v in tex_paths.items()
    }
    rec["validation"] = val_report
    return rec


def main():
    args = parse_args()
    out_root = os.path.abspath(args.output_dir)
    manifests_dir = os.path.join(out_root, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    if args.pet_id is not None:
        subset = [p for p in PET_CATALOG if p["id"] == args.pet_id]
    else:
        subset = [p for idx, p in enumerate(PET_CATALOG) if idx % args.num_shards == args.shard]

    print(f"[Shard {args.shard}/{args.num_shards}] Generating {len(subset)} pets into {out_root}")
    records = []
    failures = []

    for pet_spec in subset:
        try:
            rec = process_single_pet(pet_spec, out_root)
            records.append(rec)
            print(
                f"  OK #{pet_spec['id']:03d} {pet_spec['name']} "
                f"({pet_spec['anatomy']}, {rec['mesh_stats']['triangle_count']} tris, "
                f"{rec['rig_stats']['bone_count']} bones, 5 anims)"
            )
        except Exception as exc:
            err = {"id": pet_spec["id"], "slug": pet_spec["slug"], "error": str(exc), "trace": traceback.format_exc()}
            failures.append(err)
            print(f"  FAIL #{pet_spec['id']:03d} {pet_spec['name']}: {exc}", file=sys.stderr)

    shard_manifest = {
        "shard": args.shard,
        "num_shards": args.num_shards,
        "blender_version": bpy.app.version_string,
        "expected_count": len(subset),
        "generated_count": len(records),
        "failed_count": len(failures),
        "pets": records,
        "failures": failures,
    }
    shard_path = os.path.join(manifests_dir, f"shard_{args.shard}.json")
    with open(shard_path, "w", encoding="utf-8") as f:
        json.dump(shard_manifest, f, indent=2)

    print(f"[Shard {args.shard}] Done: {len(records)}/{len(subset)} succeeded, {len(failures)} failed.")
    if failures and not args.allow_partial:
        sys.exit(1)


if __name__ == "__main__":
    main()
