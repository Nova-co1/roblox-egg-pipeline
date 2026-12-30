"""Headless Cycles CPU studio renderer for multi-angle sheets, thumbnails, and anim frames."""

import math
import os
import bpy
from mathutils import Vector


def _aim_camera_at(cam_obj, location, target):
    cam_obj.location = Vector(location)
    direction = Vector(target) - cam_obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()


def _setup_studio_stage(monster_spec):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    # Subtle biome-tinted studio background
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        p = monster_spec["colors_linear"]["primary"]
        bg.inputs["Color"].default_value = (0.04 + 0.14 * p[0], 0.04 + 0.14 * p[1], 0.06 + 0.14 * p[2], 1.0)
        bg.inputs["Strength"].default_value = 0.9

    # Studio pedestal disc below Z=0
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.35 * monster_spec["scale"], depth=0.06, location=(0, 0, -0.035))
    pedestal = bpy.context.active_object
    pedestal.name = "_StudioPedestal"
    ped_mat = bpy.data.materials.new("_PedestalMat")
    ped_mat.use_nodes = True
    bsdf = ped_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        s_col = monster_spec["colors_linear"]["secondary"]
        bsdf.inputs["Base Color"].default_value = (0.08 + 0.25 * s_col[0], 0.08 + 0.25 * s_col[1], 0.10 + 0.25 * s_col[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.45
        bsdf.inputs["Metallic"].default_value = 0.2
    pedestal.data.materials.append(ped_mat)

    # 3-Point studio lighting
    def add_area(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        _aim_camera_at(lobj, loc, target)
        return lobj

    s = float(monster_spec.get("scale", 1.0))
    tgt = (0.0, 0.0, 1.0 * s)
    acc = monster_spec["colors_linear"]["accent"]
    add_area("_KeyLight", (-2.6 * s, -3.0 * s, 3.4 * s), tgt, 380.0 * s * s, 2.2 * s, (1.0, 0.96, 0.90))
    add_area("_FillLight", (2.8 * s, -2.2 * s, 2.0 * s), tgt, 160.0 * s * s, 2.6 * s, (0.78, 0.88, 1.0))
    add_area("_RimLight", (0.2 * s, 3.2 * s, 2.8 * s), tgt, 300.0 * s * s, 1.8 * s, (0.4 + 0.6 * acc[0], 0.4 + 0.6 * acc[1], 0.4 + 0.6 * acc[2]))

    cam_data = bpy.data.cameras.new("_StudioCam")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("_StudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def render_monster_presentation(arm_obj, mesh_obj, actions, monster_spec, out_root):
    """Render 4 multi-angle sheets, 512x512 thumbnail, and 8 animation preview frames."""
    slug = monster_spec["slug"]
    renders_dir = os.path.join(out_root, "renders", slug)
    anim_frames_dir = os.path.join(renders_dir, "_anim_frames")
    thumb_path = os.path.join(out_root, "thumbnails", f"{slug}.png")
    os.makedirs(anim_frames_dir, exist_ok=True)
    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)

    scene = bpy.context.scene
    cam_obj = _setup_studio_stage(monster_spec)

    # Neutral pose for static turntable angles
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = None
    for pb in arm_obj.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    bbox = [mesh_obj.matrix_world @ Vector(c) for c in mesh_obj.bound_box]
    xs, ys, zs = [p.x for p in bbox], [p.y for p in bbox], [p.z for p in bbox]
    center = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))
    extent = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1.0)
    dist = extent * 1.85

    head_bone = arm_obj.data.bones.get("Head")
    head_center = (arm_obj.matrix_world @ head_bone.head_local.lerp(head_bone.tail_local, 0.5)) if head_bone else (center + Vector((0, 0, extent * 0.3)))

    def do_render(path, res_x, res_y, samples, cam_pos, target):
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.cycles.samples = samples
        _aim_camera_at(cam_obj, cam_pos, target)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return path

    # Note: Creature faces -Y in Blender space
    front_path = do_render(os.path.join(renders_dir, "front.png"), 384, 384, 8, center + Vector((0.0, -dist, 0.15 * extent)), center)
    tq_path = do_render(os.path.join(renders_dir, "three_quarter.png"), 384, 384, 8, center + Vector((-0.68 * dist, -0.76 * dist, 0.22 * extent)), center)
    back_path = do_render(os.path.join(renders_dir, "back.png"), 384, 384, 8, center + Vector((0.0, dist, 0.18 * extent)), center)
    face_path = do_render(os.path.join(renders_dir, "face_closeup.png"), 384, 384, 8, head_center + Vector((-0.18 * extent, -0.62 * extent, 0.08 * extent)), head_center)
    thumb_out = do_render(thumb_path, 512, 512, 8, center + Vector((-0.65 * dist, -0.78 * dist, 0.20 * extent)), center)

    # Render 8 key pose frames across Idle, Walk, Run, Attack, HitReact for animated GIF preview
    sample_plan = [
        ("Idle", 0.25),
        ("Walk", 0.25),
        ("Walk", 0.75),
        ("Run", 0.25),
        ("Attack", 0.28),
        ("Attack", 0.52),
        ("HitReact", 0.45),
        ("Idle", 0.0),
    ]
    anim_frame_paths = []
    for idx, (aname, frac) in enumerate(sample_plan):
        act = actions[aname]
        arm_obj.animation_data.action = act
        f0, f1 = act.frame_range
        scene.frame_set(int(round(f0 + frac * (f1 - f0))))
        fp = do_render(
            os.path.join(anim_frames_dir, f"frame_{idx:02d}.png"),
            256,
            256,
            4,
            center + Vector((-0.65 * dist, -0.78 * dist, 0.20 * extent)),
            center,
        )
        anim_frame_paths.append(fp)

    return {
        "front": front_path,
        "three_quarter": tq_path,
        "back": back_path,
        "face_closeup": face_path,
        "thumbnail": thumb_out,
        "anim_frames": anim_frame_paths,
    }
