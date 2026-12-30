"""Fault-tolerant sharded Blender runner for the 59-Biome Monster Collection.

Usage (headless Blender):
    blender --background -noaudio --python biome-monsters/scripts/generate_monsters_batch.py -- \
        --output-dir output/biome-monsters --shard 0 --num-shards 10 --tex-size 1024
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

from monster_catalog import MONSTER_CATALOG
from monster_geometry import build_monster_mesh, verify_monster_mesh
from monster_rigging import create_rig_for_monster, verify_rig_and_weights
from monster_materials import DEFAULT_TEX_SIZE, bake_monster_textures
from monster_animations import FPS, generate_monster_animations
from monster_exporters import export_animation_fbxs, export_monster_glb, export_rigged_fbx
from monster_render import render_monster_presentation
from monster_validation import validate_monster_exports


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Generate, rig, animate, render, and validate biome monsters.")
    parser.add_argument("--output-dir", default="output/biome-monsters", help="Root output folder.")
    parser.add_argument("--shard", type=int, default=0, help="0-based shard index.")
    parser.add_argument("--num-shards", type=int, default=1, help="Total number of shards.")
    parser.add_argument("--tex-size", type=int, default=DEFAULT_TEX_SIZE, help="Texture size (1024 default).")
    parser.add_argument("--ids", default="", help="Optional comma-separated monster IDs.")
    return parser.parse_args(argv)


def process_one_monster(monster_spec, out_root, tex_size):
    slug = monster_spec["slug"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS

    # 1. Build custom 3D mesh + vertex weights
    mesh_obj, vert_weights = build_monster_mesh(monster_spec)

    # 2. Bake 1024x1024 PBR textures
    mat = bpy.data.materials.new(name=f"{slug}_mat")
    mesh_obj.data.materials.append(mat)
    tex_dir = os.path.join(out_root, "textures", slug)
    tex_paths = bake_monster_textures(mesh_obj, mat, monster_spec, tex_dir, tex_size=tex_size)

    # Remove temporary shader attribute before export
    temp_attr = mesh_obj.data.color_attributes.get("MonsterMasks")
    if temp_attr is not None:
        mesh_obj.data.color_attributes.remove(temp_attr)

    mesh_stats = verify_monster_mesh(mesh_obj)

    # 3. Create anatomical Armature & bind skin weights
    arm_obj = create_rig_for_monster(monster_spec, mesh_obj, vert_weights)
    rig_stats = verify_rig_and_weights(arm_obj, mesh_obj)

    # 4. Generate 5 genuine keyframed animations (Idle, Walk, Run, Attack, HitReact)
    actions = generate_monster_animations(arm_obj, monster_spec)

    # 5. Export GLB preview, Rigged FBX, and 5 Animated FBXs
    glb_path = os.path.join(out_root, "models", f"{slug}.glb")
    rigged_fbx_path = os.path.join(out_root, "rigged_fbx", f"{slug}_rigged.fbx")
    anim_dir = os.path.join(out_root, "animations", slug)

    export_monster_glb(arm_obj, mesh_obj, actions, glb_path)
    export_rigged_fbx(arm_obj, mesh_obj, rigged_fbx_path)
    anim_fbx_map = export_animation_fbxs(arm_obj, mesh_obj, actions, anim_dir, slug)

    # 6. Render multi-angle studio presentation, hero thumbnail, and 8 animation frames
    render_paths = render_monster_presentation(arm_obj, mesh_obj, actions, monster_spec, out_root)

    # 7. Deep round-trip Blender + GLB + playback validation (in clean empty scenes)
    val_report = validate_monster_exports(
        monster_spec, glb_path, rigged_fbx_path, anim_fbx_map, tex_paths, render_paths
    )

    return {
        "id": monster_spec["id"],
        "slug": slug,
        "name": monster_spec["name"],
        "group": monster_spec["group"],
        "rarity": monster_spec["rarity"],
        "anatomy": monster_spec["anatomy"],
        "attack_style": monster_spec["attack_style"],
        "head_style": monster_spec["head_style"],
        "features": monster_spec["features"],
        "colors_hex": monster_spec["colors_hex"],
        "vfx": monster_spec["vfx"],
        "glb_relpath": f"models/{slug}.glb",
        "rigged_fbx_relpath": f"rigged_fbx/{slug}_rigged.fbx",
        "animations_relpaths": {k: f"animations/{slug}/{slug}_{k}.fbx" for k in anim_fbx_map},
        "textures_relpaths": {k: f"textures/{slug}/{os.path.basename(v)}" for k, v in tex_paths.items()},
        "thumbnail_relpath": f"thumbnails/{slug}.png",
        "renders_relpaths": {
            k: f"renders/{slug}/{os.path.basename(v)}"
            for k, v in render_paths.items()
            if k in ("front", "three_quarter", "back", "face_closeup")
        },
        "mesh_stats": mesh_stats,
        "rig_stats": rig_stats,
        "validation": val_report,
    }


def main():
    args = parse_args()
    out_root = os.path.abspath(args.output_dir)
    manifests_dir = os.path.join(out_root, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    if args.ids.strip():
        wanted = {int(x.strip()) for x in args.ids.split(",") if x.strip()}
        selected = [m for m in MONSTER_CATALOG if m["id"] in wanted]
    else:
        selected = [m for idx, m in enumerate(MONSTER_CATALOG) if idx % args.num_shards == args.shard]

    monsters_out = []
    failures_out = []

    print(f"[Monster Shard {args.shard}/{args.num_shards}] Processing {len(selected)} monsters...")
    for m_spec in selected:
        try:
            print(f" -> #{m_spec['id']:02d} {m_spec['name']} ({m_spec['anatomy']}, {m_spec['attack_style']})...")
            rec = process_one_monster(m_spec, out_root, args.tex_size)
            monsters_out.append(rec)
            print(
                f"    OK: {rec['mesh_stats']['triangle_count']} tris, "
                f"{rec['rig_stats']['bone_count']} bones, 5/5 animations verified."
            )
        except Exception as exc:
            err = {
                "monster_id": m_spec["id"],
                "slug": m_spec["slug"],
                "name": m_spec["name"],
                "error": str(exc),
                "traceback": traceback.format_exc(),
            }
            failures_out.append(err)
            print(f"    FAILED #{m_spec['id']:02d} {m_spec['name']}: {exc}", file=sys.stderr)

    shard_report = {
        "shard": args.shard,
        "num_shards": args.num_shards,
        "blender_version": bpy.app.version_string,
        "monsters_succeeded": len(monsters_out),
        "failures": failures_out,
        "monsters": monsters_out,
    }
    shard_file = os.path.join(manifests_dir, f"shard_{args.shard}.json")
    with open(shard_file, "w", encoding="utf-8") as f:
        json.dump(shard_report, f, indent=2)

    print(f"[Monster Shard {args.shard}] Done: {len(monsters_out)} succeeded, {len(failures_out)} failed.")


if __name__ == "__main__":
    main()
