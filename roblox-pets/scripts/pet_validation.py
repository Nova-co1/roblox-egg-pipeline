"""Round-trip Blender FBX/GLB + animation playback + skin-weight validation for 600 pets."""

import os
import sys
import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_SCRIPTS_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "scripts"))
if ROOT_SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, ROOT_SCRIPTS_DIR)

from validate_glb import validate_glb  # noqa: E402


EXPECTED_ANIM_BOUNDS = {
    "Idle": (2.5, 3.5),
    "Walk": (1.2, 2.0),
    "Run": (0.7, 1.4),
    "Jump": (0.9, 1.6),
    "Fly": (1.1, 2.0),
    "Hover": (1.1, 2.0),
    "Swim": (1.1, 2.0),
    "Slither": (1.1, 2.0),
    "Pounce": (1.1, 2.0),
}


def validate_pet_exports(pet_spec, glb_path, rigged_fbx_path, anim_fbx_map, tex_paths, render_paths):
    """Verify binary GLB, 6 PBR textures, renders, rigged FBX round-trip, and 5 animated FBX playback checks."""
    slug = pet_spec["slug"]

    # 1. Binary GLB 2.0 + embedded textures + triangle cap
    glb_report = validate_glb(glb_path, max_tris=15000, require_textures=True)

    # 2. Verify all 6 textures + renders
    for key in ("base_color", "normal", "roughness", "metallic", "ao", "emissive"):
        tp = tex_paths.get(key)
        if not tp or not os.path.isfile(tp) or os.path.getsize(tp) < 100:
            raise RuntimeError(f"Missing or empty texture '{key}' for {slug}: {tp}")

    for rkey in ("thumbnail", "three_quarter", "front"):
        rp = render_paths.get(rkey)
        if not rp or not os.path.isfile(rp) or os.path.getsize(rp) < 500:
            raise RuntimeError(f"Missing or empty render '{rkey}' for {slug}: {rp}")

    # 3. GLB round-trip import in fresh scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    glb_arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    glb_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not glb_arms or not glb_meshes:
        raise RuntimeError(f"GLB round-trip missing armature or mesh for {slug}")
    if len(bpy.data.actions) < 5:
        raise RuntimeError(f"GLB round-trip expected >=5 actions, found {len(bpy.data.actions)} for {slug}")

    # 4. Rigged FBX round-trip import in fresh scene
    if not os.path.isfile(rigged_fbx_path) or os.path.getsize(rigged_fbx_path) < 1000:
        raise RuntimeError(f"Missing or empty rigged FBX: {rigged_fbx_path}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=rigged_fbx_path)
    fbx_arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    fbx_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not fbx_arms or not fbx_meshes:
        raise RuntimeError(f"Rigged FBX round-trip missing armature or mesh for {slug}")
    arm = fbx_arms[0]
    mesh_obj = fbx_meshes[0]
    rigged_bones = len(arm.data.bones)
    if rigged_bones < 8 or arm.data.bones.get("Root") is None:
        raise RuntimeError(f"Rigged FBX invalid skeleton for {slug}: bones={rigged_bones}")
    min_vgs = max(8, int(rigged_bones * 0.55))
    if len(mesh_obj.vertex_groups) < min_vgs:
        raise RuntimeError(
            f"Rigged FBX missing skinning vertex groups for {slug}: got {len(mesh_obj.vertex_groups)}, expected >={min_vgs}"
        )

    # 5. Round-trip import & 5-frame playback check for all 5 animation FBXs
    anim_reports = {}
    if len(anim_fbx_map) != 5:
        raise RuntimeError(f"Expected 5 animation FBXs for {slug}, got {len(anim_fbx_map)}")

    for anim_name, fbx_path in anim_fbx_map.items():
        if not os.path.isfile(fbx_path) or os.path.getsize(fbx_path) < 500:
            raise RuntimeError(f"Missing or empty animated FBX ({anim_name}): {fbx_path}")

        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps = 30
        bpy.ops.import_scene.fbx(filepath=fbx_path)

        a_arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
        if not a_arms:
            raise RuntimeError(f"Animated FBX {anim_name} missing Armature for {slug}")
        a_arm = a_arms[0]
        if a_arm.animation_data is None or a_arm.animation_data.action is None:
            raise RuntimeError(f"Animated FBX {anim_name} missing Action for {slug}")

        act = a_arm.animation_data.action
        if len(act.fcurves) == 0:
            raise RuntimeError(f"Animated FBX {anim_name} has 0 fcurves/keyframes for {slug}")

        f0, f1 = act.frame_range
        actual_fps = float(bpy.context.scene.render.fps or 30)
        dur_sec = (f1 - f0) / actual_fps
        min_d, max_d = EXPECTED_ANIM_BOUNDS[anim_name]
        if not (min_d <= dur_sec <= max_d):
            raise RuntimeError(
                f"Animated FBX {anim_name} duration {dur_sec:.2f}s outside [{min_d}, {max_d}] for {slug}"
            )

        sample_frames = [int(round(f0 + k * (f1 - f0) / 4.0)) for k in range(5)]
        bpy.context.scene.frame_set(sample_frames[0])
        base_mats = {pb.name: pb.matrix.copy() for pb in a_arm.pose.bones}
        max_delta = 0.0
        for sf in sample_frames[1:]:
            bpy.context.scene.frame_set(sf)
            for pb in a_arm.pose.bones:
                diff = sum(abs(pb.matrix[r][c] - base_mats[pb.name][r][c]) for r in range(4) for c in range(4))
                if diff > max_delta:
                    max_delta = diff

        if max_delta <= 1e-3:
            raise RuntimeError(f"Animated FBX {anim_name} shows no bone motion during playback for {slug}")

        anim_reports[anim_name] = {
            "fbx_bytes": os.path.getsize(fbx_path),
            "fcurves": len(act.fcurves),
            "frame_start": int(round(f0)),
            "frame_end": int(round(f1)),
            "duration_sec": round(dur_sec, 3),
            "playback_max_delta": round(max_delta, 4),
            "status": "VALID",
        }

    return {
        "glb": glb_report,
        "rigged_fbx_bytes": os.path.getsize(rigged_fbx_path),
        "rigged_fbx_bones": rigged_bones,
        "animations": anim_reports,
        "status": "VALID",
    }
