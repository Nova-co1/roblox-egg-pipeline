"""Procedural 3D Pet Character Geometry + Semantic UV Zone Mapper + Anatomical Skinning (Blender 4.2)."""

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from pet_rigging import get_skeleton_spec
from pet_materials import UV_ZONES


ROBLOX_MAX_TRIS = 15000


def _bones_dict(pet_spec):
    return {name: (Vector(head), Vector(tail)) for name, _, head, tail, _ in get_skeleton_spec(pet_spec)}


def _assign_uvs(faces, uv_layer, zone_name, polar=False):
    u0, u1, v0, v1 = UV_ZONES[zone_name]
    du = u1 - u0
    dv = v1 - v0
    for f in faces:
        for loop in f.loops:
            co = loop.vert.co
            if polar:
                # Front-projected normalized local eye/mouth coordinates into zone center
                nu = 0.5 + 0.35 * math.sin(co.x * 9.0 + co.y * 5.0)
                nv = 0.5 + 0.35 * math.sin(co.z * 9.0)
            else:
                nu = (math.sin(co.x * 4.5 + co.y * 3.1) * 0.5 + 0.5)
                nv = (math.cos(co.z * 4.2 + co.y * 2.7) * 0.5 + 0.5)
            loop[uv_layer].uv = (u0 + max(0.02, min(0.98, nu)) * du, v0 + max(0.02, min(0.98, nv)) * dv)


def _add_icosphere(bm, uv_layer, vw_map, center, radius, subdivisions=1, scale=(1.0, 1.0, 1.0), rot_euler=(0.0, 0.0, 0.0), zone="primary", bone="Chest", smooth=True, polar_uv=False):
    phi = (1.0 + math.sqrt(5.0)) * 0.5
    raw_pts = [
        (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
        (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
        (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
    ]
    pts = [Vector(p).normalized() for p in raw_pts]
    tris = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]
    for _ in range(subdivisions):
        mid_cache = {}
        def get_mid(a, b):
            key = (a, b) if a < b else (b, a)
            if key not in mid_cache:
                mid_cache[key] = len(pts)
                pts.append(((pts[a] + pts[b]) * 0.5).normalized())
            return mid_cache[key]
        new_tris = []
        for a, b, c in tris:
            ab, bc, ca = get_mid(a, b), get_mid(b, c), get_mid(c, a)
            new_tris.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
        tris = new_tris

    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((scale[0] * radius, scale[1] * radius, scale[2] * radius, 1.0))
    new_verts = [bm.verts.new(mat @ p) for p in pts]
    for v in new_verts:
        vw_map[v] = {bone: 1.0}
    new_faces = [bm.faces.new((new_verts[a], new_verts[b], new_verts[c])) for a, b, c in tris]
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    for f in new_faces:
        f.smooth = smooth
    if polar_uv:
        u0, u1, v0, v1 = UV_ZONES[zone]
        du, dv = u1 - u0, v1 - v0
        for f in new_faces:
            for l in f.loops:
                # Local normalized coordinates look forward toward -Y
                local = mat.inverted_safe() @ l.vert.co
                nu = 0.5 + 0.45 * max(-1.0, min(1.0, local.x))
                nv = 0.5 + 0.45 * max(-1.0, min(1.0, local.z))
                l[uv_layer].uv = (u0 + nu * du, v0 + nv * dv)
    else:
        _assign_uvs(new_faces, uv_layer, zone)


def _add_cone_spike(bm, uv_layer, vw_map, base, tip, rad, segs=7, zone="accent", bone="Head", smooth=False):
    base, tip = Vector(base), Vector(tip)
    axis = tip - base
    if axis.length < 1e-5:
        return
    z_dir = axis.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    ring = []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        v = bm.verts.new(base + rad * (math.cos(ang) * x_dir + math.sin(ang) * y_dir))
        vw_map[v] = {bone: 1.0}
        ring.append(v)
    vt = bm.verts.new(tip)
    vc = bm.verts.new(base)
    vw_map[vt] = {bone: 1.0}
    vw_map[vc] = {bone: 1.0}

    faces = []
    for k in range(segs):
        kn = (k + 1) % segs
        faces.append(bm.faces.new((ring[k], ring[kn], vt)))
        faces.append(bm.faces.new((vc, ring[kn], ring[k])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.smooth = smooth
    _assign_uvs(faces, uv_layer, zone)


def _add_limb(bm, uv_layer, vw_map, p0, p1, r0, r1, bone0, bone1=None, segs=8, rings_n=4, zone="primary", smooth=True):
    p0, p1 = Vector(p0), Vector(p1)
    axis = p1 - p0
    if axis.length < 1e-5:
        return
    z_dir = axis.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    rings = []
    for i in range(rings_n):
        t = i / (rings_n - 1)
        center = p0.lerp(p1, t)
        rad = (r0 * (1.0 - t) + r1 * t) * (1.0 + 0.12 * math.sin(math.pi * t))
        if bone1 and bone1 != bone0:
            w1 = max(0.0, min(1.0, (t - 0.15) / 0.70))
            bw = {bone0: 1.0 - w1, bone1: w1} if 0.0 < w1 < 1.0 else ({bone1: 1.0} if w1 >= 1.0 else {bone0: 1.0})
        else:
            bw = {bone0: 1.0}
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            v = bm.verts.new(center + rad * (math.cos(ang) * x_dir + math.sin(ang) * y_dir))
            vw_map[v] = dict(bw)
            ring.append(v)
        rings.append(ring)

    c0 = bm.verts.new(p0)
    c1 = bm.verts.new(p1)
    vw_map[c0] = {bone0: 1.0}
    vw_map[c1] = {bone1 if bone1 else bone0: 1.0}
    faces = []
    for k in range(segs):
        kn = (k + 1) % segs
        faces.append(bm.faces.new((c0, rings[0][kn], rings[0][k])))
        faces.append(bm.faces.new((rings[-1][k], rings[-1][kn], c1)))
    for i in range(len(rings) - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            faces.append(bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.smooth = smooth
    _assign_uvs(faces, uv_layer, zone)


def _add_tube_chain(bm, uv_layer, vw_map, pts, radii, bones, segs=8, zone="primary", smooth=True):
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        tang = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.94 else Vector((1.0, 0.0, 0.0))
        x_dir = up.cross(tang).normalized()
        y_dir = tang.cross(x_dir).normalized()
        bname = bones[min(i, len(bones) - 1)]
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            v = bm.verts.new(p + radii[i] * (math.cos(ang) * x_dir + math.sin(ang) * y_dir))
            vw_map[v] = {bname: 1.0}
            ring.append(v)
        rings.append(ring)
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    vw_map[c0] = {bones[0]: 1.0}
    vw_map[c1] = {bones[-1]: 1.0}
    faces = []
    for k in range(segs):
        kn = (k + 1) % segs
        faces.append(bm.faces.new((c0, rings[0][kn], rings[0][k])))
        faces.append(bm.faces.new((rings[-1][k], rings[-1][kn], c1)))
    for i in range(n - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            faces.append(bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    for f in faces:
        f.smooth = smooth
    _assign_uvs(faces, uv_layer, zone)


def _add_wing_panel(bm, uv_layer, vw_map, origin, sign, s, style, zone_pri, zone_sec):
    root_pt = Vector(origin)
    b1 = f"Wing_{'L' if sign < 0 else 'R'}_01"
    b2 = f"Wing_{'L' if sign < 0 else 'R'}_02"
    mid_pt = root_pt + Vector((sign * 0.42 * s, 0.14 * s, 0.22 * s))
    tip_pt = root_pt + Vector((sign * 0.88 * s, 0.22 * s, 0.14 * s))

    if style in ("dragon_bat", "dragon_razor"):
        _add_limb(bm, uv_layer, vw_map, root_pt, mid_pt, 0.042 * s, 0.028 * s, b1, b2, segs=6, rings_n=3, zone="accent")
        _add_limb(bm, uv_layer, vw_map, mid_pt, tip_pt, 0.028 * s, 0.014 * s, b2, segs=6, rings_n=3, zone="accent")
        # Wing membrane ribs
        for rib_i, frac in enumerate((0.45, 0.72, 1.0)):
            r_start = mid_pt.lerp(tip_pt, frac * 0.7)
            r_end = r_start + Vector((sign * 0.08 * s, 0.26 * s, -0.34 * s * (1.0 - 0.15 * rib_i)))
            _add_limb(bm, uv_layer, vw_map, r_start, r_end, 0.018 * s, 0.008 * s, b1 if rib_i == 0 else b2, segs=5, rings_n=3, zone=zone_sec)
            # Flat blade quad strip between ribs
            prev_p = root_pt.lerp(mid_pt, 0.5) if rib_i == 0 else mid_pt.lerp(tip_pt, (frac - 0.25) * 0.7)
            _add_icosphere(bm, uv_layer, vw_map, r_start.lerp(r_end, 0.45), 0.13 * s, subdivisions=1, scale=(1.1, 0.22, 1.4), rot_euler=(0.2, sign * 0.3, 0.0), zone=zone_sec, bone=b2, smooth=True)
    elif style == "jet_thrusters":
        _add_icosphere(bm, uv_layer, vw_map, mid_pt, 0.16 * s, subdivisions=1, scale=(1.3, 0.9, 0.65), rot_euler=(0.0, sign * 0.25, 0.0), zone="accent", bone=b1, smooth=False)
        _add_cone_spike(bm, uv_layer, vw_map, mid_pt + Vector((0, 0.10 * s, -0.02 * s)), mid_pt + Vector((sign * 0.08 * s, 0.36 * s, -0.18 * s)), 0.08 * s, segs=8, zone="emissive", bone=b2, smooth=True)
    else:  # feathered, butterfly, flame, crystal, seraph
        feather_n = 5 if style != "celestial_mini" else 3
        for fi in range(feather_n):
            t = fi / max(1, feather_n - 1)
            f_pos = mid_pt.lerp(tip_pt, t) + Vector((0.0, 0.08 * s * (1.0 - t), -0.05 * s * fi))
            f_zone = "emissive" if (style in ("flame_wings", "energy_blades", "seraph_quad") and fi % 2 == 1) else zone_pri
            _add_icosphere(
                bm, uv_layer, vw_map, f_pos, 0.14 * s * (1.15 - 0.25 * t), subdivisions=1,
                scale=(1.55, 0.22, 0.55), rot_euler=(0.15, sign * (0.28 - 0.1 * t), sign * 0.18),
                zone=f_zone, bone=b1 if fi < 2 else b2, smooth=True,
            )


def build_pet_geometry(pet_spec):
    """Build complete sculpted, UV-mapped, vertex-weighted 3D pet mesh."""
    slug = pet_spec["slug"]
    anat = pet_spec["anatomy"]
    pers = pet_spec["personality"]
    sp_key = pet_spec["species_key"]
    feats = pet_spec["features"]
    acc = pet_spec["accessory"]
    s = float(pet_spec["proportions"]["scale"])
    tx, ty, tz = pet_spec["proportions"]["torso"]
    hs = float(pet_spec["proportions"]["head"])
    bdict = _bones_dict(pet_spec)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    vw_map = {}

    is_cute = pers == "Cute and adorable"
    is_fierce = pers in ("Cool and fierce", "Dangerous predator creatures", "Dark and terrifying creatures")
    is_divine = pers in ("Divine and celestial creatures", "Secret and exclusive creatures") or pet_spec["is_exclusive_bonus"]

    pelvis_p = bdict["Pelvis"][0]
    chest_p = bdict["Chest"][1] if "Chest" in bdict else pelvis_p
    spine_p = bdict["Spine"][0].lerp(bdict["Spine"][1], 0.5)
    head_p = bdict["Head"][0].lerp(bdict["Head"][1], 0.52)
    jaw_p = bdict["Jaw"][0].lerp(bdict["Jaw"][1], 0.5)

    # 1. Core Torso & Belly Plate (Anatomy-aware)
    if anat == "serpent_coil":
        pts = [
            bdict["Tail_03"][1], bdict["Tail_02"][1], bdict["Tail_01"][1],
            bdict["Pelvis"][0], bdict["Spine"][0], bdict["Chest"][0], bdict["Neck"][0], bdict["Head"][0],
        ]
        radii = [0.04 * s, 0.09 * s, 0.14 * s, 0.19 * s * tx, 0.18 * s * tx, 0.17 * s * tx, 0.14 * s, 0.13 * s]
        bones = ["Tail_03", "Tail_02", "Tail_01", "Pelvis", "Spine", "Chest", "Neck", "Head"]
        _add_tube_chain(bm, uv_layer, vw_map, pts, radii, bones, segs=10, zone="primary", smooth=True)
        # Cobra hood if cobra_hood
        if feats["ear"] == "cobra_hood":
            _add_icosphere(bm, uv_layer, vw_map, bdict["Neck"][0] + Vector((0, 0.04 * s, 0.06 * s)), 0.24 * s, subdivisions=1, scale=(1.55, 0.35, 1.35), zone="secondary", bone="Neck", smooth=True)
    elif anat == "aquatic_swim":
        _add_icosphere(bm, uv_layer, vw_map, spine_p, 0.26 * s, subdivisions=2, scale=(0.95 * tx, 1.75 * ty, 0.92 * tz), zone="primary", bone="Spine", smooth=True)
        _add_icosphere(bm, uv_layer, vw_map, spine_p + Vector((0, -0.02 * s, -0.10 * s)), 0.20 * s, subdivisions=1, scale=(0.82 * tx, 1.45 * ty, 0.55 * tz), zone="secondary", bone="Spine", smooth=True)
        # Dorsal fin
        _add_cone_spike(bm, uv_layer, vw_map, spine_p + Vector((0, 0.05 * s, 0.18 * s)), spine_p + Vector((0, 0.22 * s, 0.50 * s)), 0.11 * s, segs=5, zone="accent", bone="Chest", smooth=True)
        # Pectoral fins
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            f_head, f_tail = bdict[f"Fin_{side}"]
            _add_icosphere(bm, uv_layer, vw_map, f_head.lerp(f_tail, 0.55), 0.16 * s, subdivisions=1, scale=(1.45, 0.72, 0.22), rot_euler=(0.0, sign * 0.25, -sign * 0.35), zone="secondary", bone=f"Fin_{side}", smooth=True)
    elif anat == "arachnid_multi":
        # Cephalothorax + bulbous abdomen
        _add_icosphere(bm, uv_layer, vw_map, bdict["Chest"][0], 0.24 * s, subdivisions=2, scale=(1.05 * tx, 1.15 * ty, 0.85 * tz), zone="primary", bone="Chest", smooth=True)
        ab_pos = bdict["Pelvis"][0] + Vector((0, 0.24 * s, 0.08 * s))
        _add_icosphere(bm, uv_layer, vw_map, ab_pos, 0.30 * s, subdivisions=2, scale=(1.15, 1.30, 0.96), zone="secondary", bone="Pelvis", smooth=True)
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            for idx in (1, 2, 3):
                bu = f"Leg_{side}_{idx:02d}_Upper"
                bl = f"Leg_{side}_{idx:02d}_Lower"
                _add_limb(bm, uv_layer, vw_map, bdict[bu][0], bdict[bu][1], 0.055 * s, 0.042 * s, bu, bl, segs=7, rings_n=3, zone="primary")
                _add_limb(bm, uv_layer, vw_map, bdict[bl][0], bdict[bl][1], 0.042 * s, 0.022 * s, bl, segs=6, rings_n=3, zone="accent")
    else:
        # Quadruped / Biped / Dragon / Avian / Floating torso + belly
        _add_icosphere(bm, uv_layer, vw_map, spine_p, 0.28 * s, subdivisions=2, scale=(1.05 * tx, 1.25 * ty if anat == "quadruped_pet" else 0.98 * ty, 0.98 * tz), zone="primary", bone="Spine", smooth=True)
        _add_icosphere(bm, uv_layer, vw_map, chest_p, 0.24 * s, subdivisions=2, scale=(1.06 * tx, 1.04 * ty, 0.96 * tz), zone="primary", bone="Chest", smooth=True)
        _add_icosphere(bm, uv_layer, vw_map, spine_p + Vector((0, -0.08 * s, -0.08 * s)), 0.20 * s, subdivisions=1, scale=(0.82 * tx, 1.02 * ty, 0.72 * tz), zone="secondary", bone="Spine", smooth=True)

        # Tortoise carapace shell
        if sp_key == "turtle":
            _add_icosphere(bm, uv_layer, vw_map, spine_p + Vector((0, 0.02 * s, 0.14 * s)), 0.36 * s, subdivisions=2, scale=(1.18, 1.32, 0.78), zone="accent", bone="Chest", smooth=False)

        # Limbs (Arms / Legs)
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            if f"UpperArm_{side}" in bdict:
                ua, fa, ha = f"UpperArm_{side}", f"Forearm_{side}", f"Hand_{side}"
                _add_limb(bm, uv_layer, vw_map, bdict[ua][0], bdict[ua][1], 0.085 * s, 0.068 * s, ua, fa, segs=8, rings_n=3, zone="primary")
                _add_limb(bm, uv_layer, vw_map, bdict[fa][0], bdict[fa][1], 0.068 * s, 0.058 * s, fa, ha, segs=8, rings_n=3, zone="primary")
                _add_icosphere(bm, uv_layer, vw_map, bdict[ha][1], 0.082 * s, subdivisions=1, scale=(1.15, 1.35, 0.72), zone="secondary", bone=ha, smooth=True)
                if is_fierce:
                    for c_off in (-0.03 * s, 0.0, 0.03 * s):
                        _add_cone_spike(bm, uv_layer, vw_map, bdict[ha][1] + Vector((c_off, -0.06 * s, 0.0)), bdict[ha][1] + Vector((c_off, -0.16 * s, -0.02 * s)), 0.018 * s, segs=5, zone="mouth", bone=ha)
            if f"Thigh_{side}" in bdict:
                th, sh, ft = f"Thigh_{side}", f"Shin_{side}", f"Foot_{side}"
                _add_limb(bm, uv_layer, vw_map, bdict[th][0], bdict[th][1], 0.095 * s, 0.070 * s, th, sh, segs=8, rings_n=3, zone="primary")
                _add_limb(bm, uv_layer, vw_map, bdict[sh][0], bdict[sh][1], 0.070 * s, 0.056 * s, sh, ft, segs=8, rings_n=3, zone="primary")
                _add_icosphere(bm, uv_layer, vw_map, bdict[ft][1], 0.086 * s, subdivisions=1, scale=(1.15, 1.40, 0.70), zone="secondary", bone=ft, smooth=True)
            if f"Orbit_{side}" in bdict:
                oh, ot = bdict[f"Orbit_{side}"]
                _add_icosphere(bm, uv_layer, vw_map, oh.lerp(ot, 0.6), 0.10 * s, subdivisions=1, scale=(0.85, 0.85, 1.45), zone="emissive", bone=f"Orbit_{side}", smooth=False)

    # 2. Neck + Sculpted Head + Expressive Eyes + Snout/Beak/Jaw + Teeth/Smile
    _add_limb(bm, uv_layer, vw_map, bdict["Neck"][0], bdict["Neck"][1], 0.13 * s, 0.11 * s, "Neck", "Head", segs=8, rings_n=3, zone="primary")
    _add_icosphere(bm, uv_layer, vw_map, head_p, 0.24 * s * hs, subdivisions=2, scale=(1.08, 1.05, 0.96), zone="primary", bone="Head", smooth=True)

    # Cheeks for cute & furry pets
    if is_cute or feats["ear"] in ("floppy_long", "pointed_fox", "pointed_cat", "round_bear"):
        for sign in (-1.0, 1.0):
            _add_icosphere(bm, uv_layer, vw_map, head_p + Vector((sign * 0.14 * s * hs, -0.10 * s * hs, -0.04 * s * hs)), 0.11 * s * hs, subdivisions=1, scale=(1.1, 0.9, 0.85), zone="secondary", bone="Head", smooth=True)

    # Muzzle / Beak / Jaws
    mouth_style = feats["mouth"]
    if "beak" in mouth_style:
        b_len = 0.24 * s if mouth_style == "beak_long" else 0.15 * s
        _add_cone_spike(bm, uv_layer, vw_map, head_p + Vector((0, -0.18 * s * hs, 0.0)), head_p + Vector((0, -0.18 * s * hs - b_len, -0.05 * s)), 0.075 * s * hs, segs=6, zone="accent", bone="Head", smooth=True)
        _add_cone_spike(bm, uv_layer, vw_map, jaw_p + Vector((0, -0.08 * s, 0.02 * s)), jaw_p + Vector((0, -0.16 * s - b_len * 0.7, -0.02 * s)), 0.05 * s * hs, segs=6, zone="accent", bone="Jaw", smooth=True)
    else:
        snout_len = 1.45 if mouth_style == "jaws_teeth" else (1.15 if mouth_style == "fanged_snarl" else 0.88)
        _add_icosphere(bm, uv_layer, vw_map, head_p + Vector((0, -0.16 * s * hs, -0.03 * s)), 0.12 * s * hs, subdivisions=1, scale=(1.02, snout_len, 0.82), zone="secondary", bone="Head", smooth=True)
        _add_icosphere(bm, uv_layer, vw_map, jaw_p + Vector((0, -0.06 * s, -0.01 * s)), 0.095 * s * hs, subdivisions=1, scale=(0.94, snout_len * 0.92, 0.56), zone="secondary", bone="Jaw", smooth=True)
        if mouth_style in ("jaws_teeth", "fanged_snarl"):
            for sign in (-1.0, 1.0):
                _add_cone_spike(bm, uv_layer, vw_map, head_p + Vector((sign * 0.06 * s, -0.22 * s * hs, -0.05 * s)), head_p + Vector((sign * 0.06 * s, -0.24 * s * hs, -0.13 * s)), 0.022 * s, segs=5, zone="mouth", bone="Head")
                _add_cone_spike(bm, uv_layer, vw_map, jaw_p + Vector((sign * 0.05 * s, -0.12 * s, 0.02 * s)), jaw_p + Vector((sign * 0.05 * s, -0.13 * s, 0.08 * s)), 0.018 * s, segs=5, zone="mouth", bone="Jaw")

    # Expressive Eyes (mapped cleanly to Eye UV Atlas!)
    eye_r = (0.072 if (is_cute or feats["eye"] == "big_mystic") else 0.056) * s * hs
    for side in ("L", "R"):
        e_head, _ = bdict[f"Eye_{side}"]
        _add_icosphere(bm, uv_layer, vw_map, e_head, eye_r, subdivisions=2, scale=(0.95, 0.72, 1.08), zone="eye", bone=f"Eye_{side}", smooth=True, polar_uv=True)
    if feats["eye"] == "multi_spider":
        for sign in (-1.0, 1.0):
            _add_icosphere(bm, uv_layer, vw_map, head_p + Vector((sign * 0.16 * s, -0.20 * s, 0.08 * s)), eye_r * 0.58, subdivisions=1, zone="eye", bone="Head", smooth=True, polar_uv=True)
            _add_icosphere(bm, uv_layer, vw_map, head_p + Vector((sign * 0.07 * s, -0.23 * s, 0.10 * s)), eye_r * 0.45, subdivisions=1, zone="eye", bone="Head", smooth=True, polar_uv=True)

    # 3. Ears, Horns, Crests & Halos
    ear = feats["ear"]
    if ear != "none":
        for sign in (-1.0, 1.0):
            e_base = head_p + Vector((sign * 0.17 * s * hs, 0.02 * s, 0.14 * s * hs))
            if ear == "floppy_long":
                _add_icosphere(bm, uv_layer, vw_map, e_base + Vector((sign * 0.08 * s, 0.04 * s, 0.16 * s)), 0.13 * s, subdivisions=1, scale=(0.45, 0.35, 1.85), rot_euler=(0.15, sign * 0.25, 0.0), zone="primary", bone="Head", smooth=True)
            elif ear == "frill_gills":
                for gi in (-0.05, 0.0, 0.05):
                    _add_cone_spike(bm, uv_layer, vw_map, e_base + Vector((0, 0, gi * s)), e_base + Vector((sign * 0.20 * s, 0.04 * s, gi * 1.6 * s)), 0.032 * s, segs=5, zone="emissive", bone="Head", smooth=True)
            elif ear == "round_bear":
                _add_icosphere(bm, uv_layer, vw_map, e_base + Vector((sign * 0.02 * s, 0.0, 0.05 * s)), 0.095 * s, subdivisions=1, scale=(1.0, 0.48, 1.0), zone="primary", bone="Head", smooth=True)
            else:
                _add_cone_spike(bm, uv_layer, vw_map, e_base, e_base + Vector((sign * 0.10 * s, 0.06 * s, 0.22 * s)), 0.068 * s, segs=6, zone="secondary" if is_cute else "accent", bone="Head", smooth=True)

    horn = feats["horn"]
    if horn != "none":
        if horn == "unicorn_spiral":
            _add_cone_spike(bm, uv_layer, vw_map, head_p + Vector((0, -0.14 * s * hs, 0.18 * s * hs)), head_p + Vector((0, -0.26 * s * hs, 0.56 * s * hs)), 0.052 * s, segs=8, zone="emissive", bone="Head", smooth=True)
        elif horn in ("divine_halo", "halo_ring"):
            for k in range(12):
                ang = 2.0 * math.pi * k / 12
                hp = head_p + Vector((math.cos(ang) * 0.24 * s, math.sin(ang) * 0.24 * s, 0.34 * s))
                _add_icosphere(bm, uv_layer, vw_map, hp, 0.042 * s, subdivisions=1, zone="emissive", bone="Head", smooth=True)
        else:
            for sign in (-1.0, 1.0):
                h_base = head_p + Vector((sign * 0.11 * s * hs, 0.0, 0.18 * s * hs))
                h_tip = h_base + Vector((sign * 0.16 * s, 0.18 * s, 0.28 * s))
                _add_cone_spike(bm, uv_layer, vw_map, h_base, h_tip, 0.055 * s, segs=7, zone="accent", bone="Head", smooth=False if "crystal" in horn else True)

    # 4. Tail Geometry
    tail_style = feats["tail"]
    if tail_style != "none" and "Tail_01" in bdict and anat != "serpent_coil":
        t1, t2 = bdict["Tail_01"], bdict.get("Tail_02")
        t3 = bdict.get("Tail_03")
        pts = [t1[0], t1[1]]
        bones = ["Tail_01", "Tail_01"]
        if t2:
            pts.append(t2[1])
            bones.append("Tail_02")
        if t3:
            pts.append(t3[1])
            bones.append("Tail_03")

        if tail_style == "pom":
            _add_icosphere(bm, uv_layer, vw_map, t1[0], 0.12 * s, subdivisions=1, zone="secondary", bone="Tail_01", smooth=True)
        elif tail_style in ("shark_fluke", "dolphin_fluke", "fin_paddle"):
            radii = [0.16 * s * (1.0 - 0.18 * i) for i in range(len(pts))]
            _add_tube_chain(bm, uv_layer, vw_map, pts, radii, bones, segs=8, zone="primary", smooth=True)
            fluke_p = pts[-1]
            _add_icosphere(bm, uv_layer, vw_map, fluke_p + Vector((0, 0.06 * s, 0.0)), 0.18 * s, subdivisions=1, scale=(1.55 if tail_style == "dolphin_fluke" else 0.30, 0.85, 0.30 if tail_style == "dolphin_fluke" else 1.55), zone="accent", bone=bones[-1], smooth=True)
        elif tail_style == "stinger_tail":
            radii = [0.09 * s, 0.07 * s, 0.055 * s, 0.04 * s][:len(pts)]
            _add_tube_chain(bm, uv_layer, vw_map, pts, radii, bones, segs=7, zone="accent", smooth=False)
            _add_cone_spike(bm, uv_layer, vw_map, pts[-1], pts[-1] + Vector((0, -0.22 * s, 0.12 * s)), 0.05 * s, segs=6, zone="emissive", bone=bones[-1], smooth=True)
        else:
            r_base = 0.14 * s if "bushy" in tail_style else 0.08 * s
            radii = [max(0.03 * s, r_base * (1.0 - 0.18 * i)) for i in range(len(pts))]
            _add_tube_chain(bm, uv_layer, vw_map, pts, radii, bones, segs=8, zone="secondary" if "bushy" in tail_style else "primary", smooth=True)
            if tail_style in ("spade_tail", "prism_tail", "barbed_whip", "tufted_whip"):
                _add_icosphere(bm, uv_layer, vw_map, pts[-1], 0.11 * s, subdivisions=1, scale=(0.8, 1.35, 0.5), zone="emissive" if "prism" in tail_style else "accent", bone=bones[-1], smooth=False)

    # 5. Wings
    wing_style = feats["wing"]
    if wing_style != "none" and "Wing_L_01" in bdict:
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            _add_wing_panel(bm, uv_layer, vw_map, bdict[f"Wing_{side}_01"][0], sign, s, wing_style, "primary", "secondary")
            if wing_style == "seraph_quad":
                _add_wing_panel(bm, uv_layer, vw_map, bdict[f"Wing_{side}_01"][0] + Vector((0, 0.04 * s, -0.24 * s)), sign * 0.85, s * 0.8, wing_style, "emissive", "accent")

    # 6. Signature Biome / Exclusive Accessory Ornaments (always anchored cleanly to skeleton!)
    if acc == "mushroom_cap":
        _add_icosphere(bm, uv_layer, vw_map, head_p + Vector((0, 0, 0.20 * s * hs)), 0.34 * s, subdivisions=2, scale=(1.25, 1.25, 0.48), zone="accent", bone="Head", smooth=True)
    elif acc in ("golden_halo", "crown_crest", "ice_crown", "flower_crown", "shadow_crown", "genesis_crown", "halos_and_runes"):
        c_pts = 6
        for ki in range(c_pts):
            ang = 2.0 * math.pi * ki / c_pts
            b_pt = head_p + Vector((math.cos(ang) * 0.14 * s, math.sin(ang) * 0.14 * s, 0.22 * s * hs))
            t_pt = head_p + Vector((math.cos(ang) * 0.17 * s, math.sin(ang) * 0.17 * s, 0.38 * s * hs))
            _add_cone_spike(bm, uv_layer, vw_map, b_pt, t_pt, 0.036 * s, segs=5, zone="emissive" if is_divine else "accent", bone="Head", smooth=False)
    elif acc in ("crystal_aura", "prism_facets", "diamond_shards", "crystal_spikes"):
        for sign in (-1.0, 1.0):
            sp_b = chest_p + Vector((sign * 0.22 * s, 0.04 * s, 0.12 * s))
            _add_cone_spike(bm, uv_layer, vw_map, sp_b, sp_b + Vector((sign * 0.14 * s, 0.10 * s, 0.24 * s)), 0.055 * s, segs=5, zone="emissive", bone="Chest", smooth=False)
    elif acc in ("leaf_collar", "flame_mane", "mane_crown", "bone_collar"):
        for ki in range(8):
            ang = 2.0 * math.pi * ki / 8
            p_m = bdict["Neck"][0] + Vector((math.cos(ang) * 0.22 * s, math.sin(ang) * 0.20 * s, 0.04 * s))
            _add_icosphere(bm, uv_layer, vw_map, p_m, 0.075 * s, subdivisions=1, scale=(1.1, 1.1, 0.7), zone="emissive" if "flame" in acc else "accent", bone="Chest", smooth=True)
    else:
        # Dorsal back crest / armor plates / spirit spines
        for di, dz in enumerate((0.0, 0.12 * s)):
            bp = spine_p.lerp(chest_p, 0.3 + 0.45 * di) + Vector((0, 0.02 * s, 0.16 * s))
            _add_cone_spike(bm, uv_layer, vw_map, bp, bp + Vector((0, 0.10 * s, 0.18 * s)), 0.045 * s, segs=5, zone="accent", bone="Chest" if di else "Spine", smooth=False)

    # Convert BMesh to Blender Mesh Object
    mesh_data = bpy.data.meshes.new(f"{slug}_MeshData")
    bm.to_mesh(mesh_data)

    index_weights = {}
    bm.verts.ensure_lookup_table()
    for idx, v in enumerate(bm.verts):
        w = vw_map.get(v)
        if w:
            index_weights[idx] = w
    bm.free()

    mesh_obj = bpy.data.objects.new(f"{slug}_Mesh", mesh_data)
    bpy.context.scene.collection.objects.link(mesh_obj)

    tri_count = sum(max(1, len(p.vertices) - 2) for p in mesh_data.polygons)
    if tri_count > ROBLOX_MAX_TRIS:
        raise RuntimeError(f"Mesh {slug} exceeded {ROBLOX_MAX_TRIS} tris ({tri_count})")

    return mesh_obj, index_weights, {
        "vertex_count": len(mesh_data.vertices),
        "triangle_count": tri_count,
        "uv_layers": len(mesh_data.uv_layers),
    }
