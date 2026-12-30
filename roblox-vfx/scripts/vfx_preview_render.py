"""Blender 4.2 Cycles CPU renderer for 185 VFX thumbnails, 4-frame anim previews, and 8-category showcase."""

import math
import os
import random
import bpy
from mathutils import Euler, Vector

from vfx_catalog import VFX_CATALOG
from vfx_meshes import _populate_vfx_mesh


def _hex_lin(h: str):
    h = h.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals)


def _make_emissive_mat(name, rgb, strength=3.2, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.2
        bsdf.inputs["Emission Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def _build_vfx_scene_objects(fx, rng):
    c1 = _hex_lin(fx["colors"]["primary"])
    c2 = _hex_lin(fx["colors"]["secondary"])
    c3 = _hex_lin(fx["colors"]["accent"])

    mat1 = _make_emissive_mat("MatPrimary", c1, strength=3.4)
    mat2 = _make_emissive_mat("MatSecondary", c2, strength=2.6)
    mat3 = _make_emissive_mat("MatAccent", c3, strength=4.2)

    group = bpy.data.objects.new("VFXRoot", None)
    bpy.context.scene.collection.objects.link(group)

    # Central silhouette pedestal / anchor context
    pstyle = fx["preview_style"]
    mesh_name = fx.get("mesh_vfx")

    if mesh_name:
        import bmesh
        m_data = bpy.data.meshes.new(f"{mesh_name}_prev")
        m_obj = bpy.data.objects.new(f"{mesh_name}_prev", m_data)
        bpy.context.scene.collection.objects.link(m_obj)
        bm = bmesh.new()
        _populate_vfx_mesh(bm, mesh_name)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(m_data)
        bm.free()
        m_obj.location = (0, 0, 0.85)
        m_obj.scale = (0.85, 0.85, 0.85)
        m_obj.data.materials.append(mat1)
        m_obj.parent = group

    # Ring / beam / vortex elements matching effect style
    if fx["beam"] or pstyle in ("beam", "lightning"):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.18, depth=2.6, location=(0, 0, 1.3))
        bm_obj = bpy.context.active_object
        bm_obj.data.materials.append(mat3)
        bm_obj.parent = group

    if pstyle in ("ring", "portal", "rune_aura", "vortex", "orbit", "celebration"):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.05, minor_radius=0.05, location=(0, 0, 0.85), rotation=(0.35, 0.2, 0))
        tor = bpy.context.active_object
        tor.data.materials.append(mat2)
        tor.parent = group

    # Multi-layer 3D particle cloud (unique deterministic positions per effect index)
    n_particles = 28 if fx["performance_class"] in ("Heavy", "Cinematic") else 20
    for i in range(n_particles):
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0.25, 1.25)
        z = rng.uniform(0.15, 2.0)
        sz = rng.uniform(0.04, 0.14) if i % 3 != 0 else rng.uniform(0.12, 0.22)
        if pstyle in ("spikes", "crystal", "crack", "shards", "meteor"):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=sz, location=(rad * math.cos(ang), rad * math.sin(ang), z))
            p_obj = bpy.context.active_object
            p_obj.scale = (0.7, 0.7, 2.1)
            p_obj.rotation_euler = (rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), ang)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=sz, location=(rad * math.cos(ang), rad * math.sin(ang), z))
            p_obj = bpy.context.active_object
        p_obj.data.materials.append(mat3 if i % 4 == 0 else (mat2 if i % 2 == 0 else mat1))
        p_obj.parent = group

    # Colored point light illuminating ground pedestal
    ldata = bpy.data.lights.new("VFXLight", type="POINT")
    ldata.color = c1
    ldata.energy = 160.0
    lobj = bpy.data.objects.new("VFXLight", ldata)
    lobj.location = (0, -0.4, 1.1)
    bpy.context.scene.collection.objects.link(lobj)

    return group


def _setup_render_env(c_bg=(0.03, 0.035, 0.06)):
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
        scene.world = bpy.data.worlds.new("VFXWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (c_bg[0], c_bg[1], c_bg[2], 1.0)
        bg.inputs["Strength"].default_value = 0.6

    # Dark reflective stage disc
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.55, depth=0.06, location=(0, 0, -0.03))
    disc = bpy.context.active_object
    pmat = bpy.data.materials.new("StageMat")
    pmat.use_nodes = True
    bsdf = pmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.04, 0.045, 0.07, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.25
        bsdf.inputs["Metallic"].default_value = 0.4
    disc.data.materials.append(pmat)

    cam_data = bpy.data.cameras.new("VFXCam")
    cam_data.lens = 38.0
    cam_obj = bpy.data.objects.new("VFXCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector((0.0, -3.4, 1.65))
    direction = Vector((0.0, 0.0, 0.85)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    return scene


def render_vfx_preview(fx, out_root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c1 = _hex_lin(fx["colors"]["primary"])
    scene = _setup_render_env((0.02 + 0.05 * c1[0], 0.02 + 0.05 * c1[1], 0.04 + 0.05 * c1[2]))
    rng = random.Random(fx["index"] * 7919)
    group = _build_vfx_scene_objects(fx, rng)

    thumb_path = os.path.join(out_root, "thumbnails", f"{fx['id']}.png")
    os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
    scene.render.resolution_x = 256
    scene.render.resolution_y = 256
    scene.cycles.samples = 5
    scene.render.filepath = thumb_path
    bpy.ops.render.render(write_still=True)

    frames_dir = os.path.join(out_root, "previews", "_frames", fx["id"])
    os.makedirs(frames_dir, exist_ok=True)
    scene.render.resolution_x = 192
    scene.render.resolution_y = 192
    scene.cycles.samples = 3
    frame_paths = []
    for k in range(4):
        group.rotation_euler = (0.0, 0.0, k * math.pi * 0.5)
        sc = 0.90 + 0.22 * math.sin(k * math.pi * 0.5)
        group.scale = (sc, sc, sc)
        fp = os.path.join(frames_dir, f"f{k}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        frame_paths.append(fp)

    return thumb_path, frame_paths


def render_vfx_showcase_arena(out_root):
    """Build 8-pedestal VFX Showcase Arena GLB + 1280x720 high-res overview render."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = _setup_render_env((0.02, 0.025, 0.05))
    cats = ["Egg", "Monster", "Rarity", "Elemental", "Combat", "Environment", "RewardUI", "Special"]

    showcase_dir = os.path.join(out_root, "showcase")
    os.makedirs(showcase_dir, exist_ok=True)

    for i, cat in enumerate(cats):
        fx = next(x for x in VFX_CATALOG if x["category"] == cat)
        ang = 2 * math.pi * i / len(cats)
        px, py = 4.2 * math.cos(ang), 4.2 * math.sin(ang)
        c1 = _hex_lin(fx["colors"]["primary"])
        mat = _make_emissive_mat(f"Showcase_{cat}", c1, strength=3.0)

        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.75, depth=0.35, location=(px, py, 0.175))
        ped = bpy.context.active_object
        ped.data.materials.append(mat)

        bpy.ops.mesh.primitive_torus_add(major_radius=0.65, minor_radius=0.06, location=(px, py, 1.15), rotation=(0.4, ang, 0))
        ring = bpy.context.active_object
        ring.data.materials.append(mat)

    # Export showcase GLB
    glb_path = os.path.join(showcase_dir, "vfx_showcase_arena.glb")
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", export_yup=True)

    # Render 1280x720 overview
    cam = scene.camera
    cam.location = Vector((0.0, -9.8, 4.6))
    cam.rotation_euler = (Vector((0, 0, 0.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    img_path = os.path.join(showcase_dir, "vfx_showcase_overview.png")
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.cycles.samples = 12
    scene.render.filepath = img_path
    bpy.ops.render.render(write_still=True)
    return glb_path, img_path
