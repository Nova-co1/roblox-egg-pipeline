"""Fault-tolerant sharded Blender runner for the 185+ Roblox VFX collection."""

import argparse
import json
import os
import sys
import traceback

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from vfx_catalog import VFX_CATALOG
from vfx_textures import generate_all_vfx_textures
from vfx_meshes import generate_all_vfx_meshes
from vfx_preview_render import render_vfx_preview, render_vfx_showcase_arena


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser(description="Generate Roblox VFX assets & Blender previews.")
    parser.add_argument("--output-dir", default="output/roblox-vfx")
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--num-shards", type=int, default=1)
    return parser.parse_args(argv)


def main():
    args = parse_args()
    out_root = os.path.abspath(args.output_dir)
    manifests_dir = os.path.join(out_root, "manifests")
    os.makedirs(manifests_dir, exist_ok=True)

    shared_meta = {}
    if args.shard == 0:
        print("[Shard 0] Generating 24 RGBA particle sprite textures...")
        tex_map = generate_all_vfx_textures(os.path.join(out_root, "textures"))
        print("[Shard 0] Generating & validating 24 custom 3D VFX meshes...")
        mesh_map = generate_all_vfx_meshes(os.path.join(out_root, "meshes"))
        print("[Shard 0] Rendering 8-category VFX Showcase Arena...")
        sc_glb, sc_img = render_vfx_showcase_arena(out_root)
        shared_meta = {
            "textures_generated": len(tex_map),
            "meshes_generated": mesh_map,
            "showcase_glb": "showcase/vfx_showcase_arena.glb",
            "showcase_overview": "showcase/vfx_showcase_overview.png",
        }

    selected = [fx for idx, fx in enumerate(VFX_CATALOG) if idx % args.num_shards == args.shard]
    completed = []
    failures = []

    print(f"[VFX Shard {args.shard}/{args.num_shards}] Rendering {len(selected)} VFX previews...")
    for fx in selected:
        try:
            thumb_p, frames = render_vfx_preview(fx, out_root)
            completed.append({
                "index": fx["index"],
                "id": fx["id"],
                "name": fx["name"],
                "category": fx["category"],
                "thumbnail": f"thumbnails/{fx['id']}.png",
                "frames": [os.path.relpath(fp, out_root).replace("\\", "/") for fp in frames],
            })
        except Exception as exc:
            failures.append({
                "index": fx["index"],
                "id": fx["id"],
                "error": str(exc),
                "traceback": traceback.format_exc(),
            })
            print(f"  FAILED {fx['id']}: {exc}", file=sys.stderr)

    shard_out = {
        "shard": args.shard,
        "num_shards": args.num_shards,
        "completed_count": len(completed),
        "failures": failures,
        "completed": completed,
        "shared": shared_meta,
    }
    with open(os.path.join(manifests_dir, f"shard_{args.shard}.json"), "w", encoding="utf-8") as f:
        json.dump(shard_out, f, indent=2)

    print(f"[VFX Shard {args.shard}] Done: {len(completed)} ok, {len(failures)} failed.")


if __name__ == "__main__":
    main()
