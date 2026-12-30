"""Blender 4.2 generator for the 24 custom 3D VFX meshes (.glb) validated for Roblox."""

import math
import os
import sys
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_SCRIPTS = os.path.abspath(os.path.join(THIS_DIR, "..", "..", "scripts"))
for p in (THIS_DIR, ROOT_SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

from vfx_catalog import VFX_MESHES
from validate_glb import validate_glb


def _add_torus(bm, major_r, minor_r, seg_u=28, seg_v=8, scale=(1, 1, 1), rot=(0, 0, 0)):
    mat = Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    rings = []
    for iu in range(seg_u):
        phi = 2 * math.pi * iu / seg_u
        cp, sp = math.cos(phi), math.sin(phi)
        rings.append([
            bm.verts.new(mat @ Vector(((major_r + minor_r * math.cos(2 * math.pi * iv / seg_v)) * cp,
                                       (major_r + minor_r * math.cos(2 * math.pi * iv / seg_v)) * sp,
                                       minor_r * math.sin(2 * math.pi * iv / seg_v))))
            for iv in range(seg_v)
        ])
    for iu in range(seg_u):
        iun = (iu + 1) % seg_u
        for iv in range(seg_v):
            ivn = (iv + 1) % seg_v
            bm.faces.new((rings[iu][iv], rings[iun][iv], rings[iun][ivn], rings[iu][ivn]))


def _add_frustum(bm, p0, p1, r0, r1, segs=12):
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    x = up.cross(d).normalized()
    y = d.cross(x).normalized()
    ring0 = [bm.verts.new(p0 + r0 * (math.cos(2 * math.pi * k / segs) * x + math.sin(2 * math.pi * k / segs) * y)) for k in range(segs)]
    c0 = bm.verts.new(p0)
    if r1 <= 1e-5:
        tip = bm.verts.new(p1)
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((c0, ring0[kn], ring0[k]))
            bm.faces.new((ring0[k], ring0[kn], tip))
    else:
        ring1 = [bm.verts.new(p1 + r1 * (math.cos(2 * math.pi * k / segs) * x + math.sin(2 * math.pi * k / segs) * y)) for k in range(segs)]
        c1 = bm.verts.new(p1)
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((c0, ring0[kn], ring0[k]))
            bm.faces.new((ring0[k], ring0[kn], ring1[kn], ring1[k]))
            bm.faces.new((ring1[k], ring1[kn], c1))


def _add_tube(bm, pts, radii, segs=8):
    pts = [Vector(p) for p in pts]
    rings = []
    prev_n = None
    for idx, p in enumerate(pts):
        tan = (pts[1] - pts[0]).normalized() if idx == 0 else ((pts[-1] - pts[-2]).normalized() if idx == len(pts) - 1 else (pts[idx + 1] - pts[idx - 1]).normalized())
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(tan.z) < 0.9 else Vector((1, 0, 0))
            n = ref.cross(tan).normalized()
        else:
            n = prev_n - tan * prev_n.dot(tan)
            n = n.normalized() if n.length > 1e-5 else Vector((1, 0, 0))
        prev_n = n
        b = tan.cross(n).normalized()
        r = max(0.004, radii[idx])
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / segs) * n + math.sin(2 * math.pi * k / segs) * b)) for k in range(segs)])
    c0, c1 = bm.verts.new(pts[0]), bm.verts.new(pts[-1])
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((c0, rings[0][kn], rings[0][k]))
        bm.faces.new((rings[-1][k], rings[-1][kn], c1))
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))


def _add_icosphere(bm, center, radius, subdivisions=1, scale=(1, 1, 1)):
    mat = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, matrix=mat)


def _populate_vfx_mesh(bm, mesh_name):
    if mesh_name == "vfx_mesh_shockwave_ring":
        _add_torus(bm, 1.0, 0.08, seg_u=32, seg_v=8, scale=(1.0, 1.0, 0.45))
    elif mesh_name == "vfx_mesh_portal_torus":
        _add_torus(bm, 1.0, 0.12, seg_u=32, seg_v=10, rot=(math.pi * 0.5, 0, 0))
    elif mesh_name in ("vfx_mesh_slash_arc", "vfx_mesh_circular_slash"):
        span = math.pi * 1.1 if mesh_name == "vfx_mesh_slash_arc" else math.pi * 1.85
        steps = 16
        pts = [(math.cos(span * i / (steps - 1)), math.sin(span * i / (steps - 1)), 0.0) for i in range(steps)]
        radii = [0.02 + 0.10 * math.sin(math.pi * i / (steps - 1)) for i in range(steps)]
        _add_tube(bm, pts, radii, segs=6)
    elif mesh_name in ("vfx_mesh_crack_shell", "vfx_mesh_shell_shard"):
        for k in range(5):
            ang = 2 * math.pi * k / 5.0
            _add_frustum(bm, (0.35 * math.cos(ang), 0.35 * math.sin(ang), 0.0), (0.65 * math.cos(ang), 0.65 * math.sin(ang), 0.32), 0.14, 0.0, segs=4)
    elif mesh_name in ("vfx_mesh_ice_spike", "vfx_mesh_crystal_cluster"):
        count = 1 if mesh_name == "vfx_mesh_ice_spike" else 5
        for k in range(count):
            ang = 2 * math.pi * k / max(1, count)
            off = (0, 0, 0) if count == 1 else (0.28 * math.cos(ang), 0.28 * math.sin(ang), 0.0)
            _add_frustum(bm, off, (off[0] * 1.4, off[1] * 1.4, 1.2 - k * 0.1), 0.20, 0.0, segs=6)
    elif mesh_name == "vfx_mesh_lightning_bolt":
        pts = [(0, 0, 0), (0.25, 0, 0.55), (-0.22, 0, 1.05), (0.20, 0, 1.60), (0.0, 0, 2.15)]
        _add_tube(bm, pts, [0.08, 0.07, 0.06, 0.05, 0.01], segs=6)
    elif mesh_name == "vfx_mesh_energy_beam":
        _add_frustum(bm, (0, 0, 0), (0, 0, 2.4), 0.22, 0.22, segs=12)
    elif mesh_name in ("vfx_mesh_vortex_spiral", "vfx_mesh_tornado_funnel"):
        steps = 24
        pts = []
        radii = []
        for i in range(steps):
            t = i / (steps - 1)
            r = 0.20 + 0.75 * t
            ang = t * 4.5 * math.pi
            pts.append((r * math.cos(ang), r * math.sin(ang), t * 1.8))
            radii.append(0.06 * (1.0 - 0.35 * t))
        _add_tube(bm, pts, radii, segs=6)
    elif mesh_name == "vfx_mesh_shield_dome":
        _add_icosphere(bm, (0, 0, 0), 1.0, subdivisions=2)
    elif mesh_name == "vfx_mesh_meteor_rock":
        _add_icosphere(bm, (0, 0, 0), 0.65, subdivisions=1, scale=(1.1, 0.9, 1.25))
    elif mesh_name == "vfx_mesh_star_burst":
        for d in ((1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)):
            _add_frustum(bm, (0, 0, 0), Vector(d) * 1.0, 0.18, 0.0, segs=4)
    elif mesh_name in ("vfx_mesh_crown_halo", "vfx_mesh_rune_disc"):
        _add_torus(bm, 0.9, 0.06, seg_u=28, seg_v=6)
        if mesh_name == "vfx_mesh_crown_halo":
            for k in range(6):
                ang = 2 * math.pi * k / 6.0
                _add_frustum(bm, (0.9 * math.cos(ang), 0.9 * math.sin(ang), 0.0), (0.95 * math.cos(ang), 0.95 * math.sin(ang), 0.42), 0.09, 0.0, segs=4)
    elif mesh_name in ("vfx_mesh_vine_tendril", "vfx_mesh_aurora_ribbon"):
        pts = [(0.5 * math.sin(i * 0.6), i * 0.14, 0.25 * math.cos(i * 0.5)) for i in range(12)]
        _add_tube(bm, pts, [0.08 * (1.0 - i / 13.0) for i in range(12)], segs=6)
    elif mesh_name == "vfx_mesh_wing_feather":
        _add_frustum(bm, (0, 0, 0), (0, 0, 0.95), 0.14, 0.01, segs=4)
    elif mesh_name == "vfx_mesh_black_hole_core":
        _add_icosphere(bm, (0, 0, 0), 0.55, subdivisions=2)
        _add_torus(bm, 0.95, 0.07, seg_u=28, seg_v=6, scale=(1.0, 1.0, 0.3))
    elif mesh_name == "vfx_mesh_mushroom_cap":
        _add_frustum(bm, (0, 0, 0), (0, 0, 0.45), 0.14, 0.10, segs=10)
        _add_frustum(bm, (0, 0, 0.42), (0, 0, 0.72), 0.45, 0.01, segs=12)
    elif mesh_name == "vfx_mesh_coin_emblem":
        _add_frustum(bm, (0, -0.08, 0), (0, 0.08, 0), 0.55, 0.55, segs=20)
    elif mesh_name == "vfx_mesh_gem_prism":
        _add_frustum(bm, (0, 0, 0), (0, 0, 0.55), 0.38, 0.0, segs=6)
        _add_frustum(bm, (0, 0, 0), (0, 0, -0.55), 0.38, 0.0, segs=6)


def generate_all_vfx_meshes(meshes_dir: str):
    os.makedirs(meshes_dir, exist_ok=True)
    results = {}
    for mesh_name in VFX_MESHES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mesh = bpy.data.meshes.new(f"{mesh_name}_mesh")
        obj = bpy.data.objects.new(mesh_name, mesh)
        bpy.context.scene.collection.objects.link(obj)

        bm = bmesh.new()
        _populate_vfx_mesh(bm, mesh_name)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(mesh)
        bm.free()

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
        bpy.ops.object.mode_set(mode="OBJECT")

        mat = bpy.data.materials.new(name=f"{mesh_name}_mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.2
            bsdf.inputs["Emission Color"].default_value = (1.0, 1.0, 1.0, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.2
        obj.data.materials.append(mat)

        glb_path = os.path.join(meshes_dir, f"{mesh_name}.glb")
        bpy.ops.export_scene.gltf(
            filepath=glb_path,
            export_format="GLB",
            use_selection=True,
            export_texcoords=True,
            export_normals=True,
            export_materials="EXPORT",
            export_yup=True,
        )
        val = validate_glb(glb_path, max_tris=20000, require_textures=False)
        results[mesh_name] = {"path": glb_path, "triangles": val["triangles"], "bytes": val["file_size_bytes"]}
    return results
