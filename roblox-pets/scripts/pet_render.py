"""Headless Cycles CPU studio renderer for 600 pet thumbnails, renders, and GIF frames."""

import os
import bpy
from mathutils import Vector


def _aim_camera_at(cam_obj, location, target):
    cam_obj.location = Vector(location)
    direction = Vector(target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _setup_studio_stage(pet_spec):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.04
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    if scene.world is None:
        scene.world = bpy.data.worlds.new("PetStudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        p = pet_spec["colors_linear"]["primary"]
        bg.inputs["Color"].default_value = (0.04 + 0.14 * p[0], 0.04 + 0.14 * p[1], 0.07 + 0.14 * p[2], 1.0)
        bg.inputs["Strength"].default_value = 0.95

    s = float(pet_spec["proportions"]["scale"])
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.15 * s, depth=0.05, location=(0, 0, -0.03))
    pedestal = bpy.context.active_object
    pedestal.name = "_PetPedestal"
    ped_mat = bpy.data.materials.new("_PetPedestalMat")
    ped_mat.use_nodes = True
    bsdf = ped_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        sc = pet_spec["colors_linear"]["secondary"]
        bsdf.inputs["Base Color"].default_value = (0.08 + 0.22 * sc[0], 0.08 + 0.22 * sc[1], 0.10 + 0.22 * sc[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.42
        bsdf.inputs["Metallic"].default_value = 0.25
    pedestal.data.materials.append(ped_mat)

    def add_area(name, loc, target, energy, size, color):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name, ldata)
        scene.collection.objects.link(lobj)
        _aim_camera_at(lobj, loc, target)
        return lobj

    tgt = (0.0, 0.0, 0.75 * s)
    acc = pet_spec["colors_linear"]["accent"]
    add_area("_KeyLight", (-2.4 * s, -2.8 * s, 3.0 * s), tgt, 340.0 * s * s, 2.0 * s, (1.0, 0.96, 0.92))
    add_area("_FillLight", (2.5 * s, -2.0 * s, 1.8 * s), tgt, 150.0 * s * s, 2.4 * s, (0.80, 0.90, 1.0))
    add_area("_RimLight", (0.2 * s, 2.9 * s, 2.5 * s), tgt, 260.0 * s * s, 1.6 * s, (0.4 + 0.6 * acc[0], 0.4 + 0.6 * acc[1], 0.4 + 0.6 * acc[2]))

    cam_data = bpy.data.cameras.new("_PetStudioCam")
    cam_data.lens = 42.0
    cam_obj = bpy.data.objects.new("_PetStudioCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj, pedestal


def render_pet_presentation(arm_obj, mesh_obj, actions, pet_spec, out_root):
    """Render transparent 320x320 thumbnail, 3/4 + front studio renders, and 4 anim frames."""
    slug = pet_spec["slug"]
    renders_dir = os.path.join(out_root, "renders", slug)
    anim_frames_dir = os.path.join(renders_dir, "_anim_frames")
    thumb_path = os.path.join(out_root, "thumbnails", f"{slug}.png")
    os.makedirs(anim_frames_dir, exist_ok=True)
    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)

    scene = bpy.context.scene
    cam_obj, pedestal = _setup_studio_stage(pet_spec)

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
    extent = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 0.9)
    dist = extent * 1.90

    def do_render(path, res_x, res_y, samples, cam_pos, target, transparent=False):
        scene.render.film_transparent = transparent
        pedestal.hide_render = transparent
        scene.render.resolution_x = res_x
        scene.render.resolution_y = res_y
        scene.cycles.samples = samples
        _aim_camera_at(cam_obj, cam_pos, target)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return path

    tq_cam = center + Vector((-0.68 * dist, -0.78 * dist, 0.24 * extent))
    front_cam = center + Vector((0.0, -dist, 0.16 * extent))

    thumb_out = do_render(thumb_path, 320, 320, 6, tq_cam, center, transparent=True)
    tq_out = do_render(os.path.join(renders_dir, "three_quarter.png"), 384, 384, 8, tq_cam, center, transparent=False)
    front_out = do_render(os.path.join(renders_dir, "front.png"), 320, 320, 6, front_cam, center, transparent=False)

    # 4 expressive action frames for animated preview GIF
    move5 = pet_spec["move5_name"]
    frame_specs = [
        ("Idle", 0.25),
        ("Walk", 0.25),
        ("Jump", 0.45),
        (move5, 0.35),
    ]
    anim_frames = []
    for fi, (aname, frac) in enumerate(frame_specs):
        act = actions.get(aname) or actions["Idle"]
        arm_obj.animation_data.action = act
        f0, f1 = act.frame_range
        scene.frame_set(int(round(f0 + frac * (f1 - f0))))
        bpy.context.view_layer.update()
        fp = os.path.join(anim_frames_dir, f"frame_{fi:02d}.png")
        do_render(fp, 200, 200, 4, tq_cam, center, transparent=False)
        anim_frames.append(fp)

    arm_obj.animation_data.action = None
    for pb in arm_obj.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()

    return {
        "thumbnail": thumb_out,
        "three_quarter": tq_out,
        "front": front_out,
        "anim_frames": anim_frames,
    }
