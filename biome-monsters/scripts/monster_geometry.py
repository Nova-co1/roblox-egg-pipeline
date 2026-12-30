"""Procedural multi-anatomy 3D creature geometry & anatomical vertex-weight builder (Blender 4.2)."""

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from monster_rigging import get_skeleton_spec


ROBLOX_MAX_TRIS = 20000


def _bones_dict(monster_spec):
    return {name: (Vector(head), Vector(tail)) for name, _, head, tail, _ in get_skeleton_spec(monster_spec)}


def _add_weighted_verts(bm, vw_map, verts, bone_weights):
    for v in verts:
        vw_map[v] = dict(bone_weights)


def _tag_faces(faces, mask_layer, mask_rgba, smooth=True):
    for f in faces:
        f.smooth = smooth
        for loop in f.loops:
            loop[mask_layer] = mask_rgba


def _add_box(bm, mask_layer, vw_map, center, size, rot_euler=(0.0, 0.0, 0.0), mask=(0.0, 0.0, 0.0, 1.0), bone="Chest", smooth=False):
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    local_pts = [
        Vector((-hx, -hy, -hz)), Vector((hx, -hy, -hz)),
        Vector((hx, hy, -hz)), Vector((-hx, hy, -hz)),
        Vector((-hx, -hy, hz)), Vector((hx, -hy, hz)),
        Vector((hx, hy, hz)), Vector((-hx, hy, hz)),
    ]
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    verts = [bm.verts.new(mat @ p) for p in local_pts]
    _add_weighted_verts(bm, vw_map, verts, {bone: 1.0})
    face_idxs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    faces = [bm.faces.new([verts[i] for i in idx]) for idx in face_idxs]
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_icosphere(bm, mask_layer, vw_map, center, radius, subdivisions=1, scale=(1.0, 1.0, 1.0), rot_euler=(0.0, 0.0, 0.0), mask=(0.0, 0.0, 0.0, 1.0), bone="Chest", smooth=True):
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
            ab = get_mid(a, b)
            bc = get_mid(b, c)
            ca = get_mid(c, a)
            new_tris.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
        tris = new_tris

    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((scale[0] * radius, scale[1] * radius, scale[2] * radius, 1.0))
    new_verts = [bm.verts.new(mat @ p) for p in pts]
    new_faces = [bm.faces.new((new_verts[a], new_verts[b], new_verts[c])) for a, b, c in tris]
    _add_weighted_verts(bm, vw_map, new_verts, {bone: 1.0})
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    _tag_faces(new_faces, mask_layer, mask, smooth=smooth)


def _add_limb_segment(bm, mask_layer, vw_map, p0, p1, r0, r1, bone0, bone1=None, segs=10, rings_count=4, mask=(0.0, 0.3, 0.0, 1.0), smooth=True):
    """Build closed tapered limb/body tube with smooth multi-bone joint weight interpolation."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    axis = p1 - p0
    if axis.length < 1e-5:
        return
    z_dir = axis.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    rings = []
    for i in range(rings_count):
        t = i / (rings_count - 1)
        center = p0.lerp(p1, t)
        rad = r0 * (1.0 - t) + r1 * t
        # Gentle organic bulge in middle of segment
        rad *= (1.0 + 0.12 * math.sin(math.pi * t))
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
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_tube_chain(bm, mask_layer, vw_map, pts, radii, bone_names, segs=8, mask=(0.0, 0.2, 0.0, 1.0), smooth=True):
    """Build closed curved chain (tail/neck/spine/horn) weighted sequentially across bone_names."""
    pts = [Vector(p) for p in pts]
    n_pts = len(pts)
    rings = []
    prev_n = None
    for idx, p in enumerate(pts):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == n_pts - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()
            if tan.length < 1e-6:
                tan = (pts[idx + 1] - pts[idx]).normalized()
        if prev_n is None:
            ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            n = ref.cross(tan).normalized()
        else:
            n = prev_n - tan * prev_n.dot(tan)
            if n.length < 1e-6:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = ref.cross(tan).normalized()
            else:
                n.normalize()
        prev_n = n
        b = tan.cross(n).normalized()
        r = max(0.004, radii[idx])
        bname = bone_names[min(idx, len(bone_names) - 1)]
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            v = bm.verts.new(p + r * (math.cos(ang) * n + math.sin(ang) * b))
            vw_map[v] = {bname: 1.0}
            ring.append(v)
        rings.append(ring)

    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    vw_map[c0] = {bone_names[0]: 1.0}
    vw_map[c1] = {bone_names[-1]: 1.0}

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
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_crystal_shard(bm, mask_layer, vw_map, base_pos, direction, length, radius, sides=6, mask=(1.0, 0.0, 0.75, 1.0), bone="Chest"):
    base = Vector(base_pos)
    d = Vector(direction).normalized()
    mid = base + d * (length * 0.72)
    tip = base + d * length
    up = Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(d).normalized()
    y_dir = d.cross(x_dir).normalized()

    r0 = [bm.verts.new(base + radius * (math.cos(2 * math.pi * k / sides) * x_dir + math.sin(2 * math.pi * k / sides) * y_dir)) for k in range(sides)]
    r1 = [bm.verts.new(mid + (radius * 0.78) * (math.cos(2 * math.pi * k / sides) * x_dir + math.sin(2 * math.pi * k / sides) * y_dir)) for k in range(sides)]
    c_base = bm.verts.new(base)
    v_tip = bm.verts.new(tip)
    _add_weighted_verts(bm, vw_map, r0 + r1 + [c_base, v_tip], {bone: 1.0})

    faces = []
    for k in range(sides):
        kn = (k + 1) % sides
        faces.append(bm.faces.new((c_base, r0[kn], r0[k])))
        faces.append(bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])))
        faces.append(bm.faces.new((r1[k], r1[kn], v_tip)))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=False)


def _add_torus(bm, mask_layer, vw_map, center, major_r, minor_r, seg_u=24, seg_v=7, rot_euler=(0.0, 0.0, 0.0), mask=(1.0, 0.0, 0.85, 1.0), bone="Chest", smooth=True):
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    rings = []
    for iu in range(seg_u):
        phi = 2.0 * math.pi * iu / seg_u
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for iv in range(seg_v):
            psi = 2.0 * math.pi * iv / seg_v
            rc = major_r + minor_r * math.cos(psi)
            v = bm.verts.new(mat @ Vector((rc * cp, rc * sp, minor_r * math.sin(psi))))
            vw_map[v] = {bone: 1.0}
            ring.append(v)
        rings.append(ring)

    faces = []
    for iu in range(seg_u):
        iun = (iu + 1) % seg_u
        for iv in range(seg_v):
            ivn = (iv + 1) % seg_v
            faces.append(bm.faces.new((rings[iu][iv], rings[iun][iv], rings[iun][ivn], rings[iu][ivn])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_blade(bm, mask_layer, vw_map, origin, rot_euler, length, width, thickness, mask=(1.0, 0.0, 0.2, 1.0), bone="Wing_L_01", smooth=True):
    mat = Matrix.Translation(Vector(origin)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    profile = [
        (0.0, width * 0.28, thickness * 0.6),
        (length * 0.35, width * 0.56, thickness * 0.5),
        (length * 0.76, width * 0.40, thickness * 0.35),
    ]
    rings = []
    for x_off, hw, ht in profile:
        pts = [Vector((x_off, -hw, 0.0)), Vector((x_off, 0.0, ht)), Vector((x_off, hw, 0.0)), Vector((x_off, 0.0, -ht))]
        ring = []
        for p in pts:
            v = bm.verts.new(mat @ p)
            vw_map[v] = {bone: 1.0}
            ring.append(v)
        rings.append(ring)
    v_root = bm.verts.new(mat @ Vector((-0.01, 0.0, 0.0)))
    v_tip = bm.verts.new(mat @ Vector((length, 0.0, 0.0)))
    _add_weighted_verts(bm, vw_map, [v_root, v_tip], {bone: 1.0})

    faces = []
    for k in range(4):
        kn = (k + 1) % 4
        faces.append(bm.faces.new((v_root, rings[0][kn], rings[0][k])))
        faces.append(bm.faces.new((rings[-1][k], rings[-1][kn], v_tip)))
    for i in range(len(rings) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            faces.append(bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_gear(bm, mask_layer, vw_map, center, radius, thickness, teeth=10, rot_euler=(math.pi * 0.5, 0.0, 0.0), mask=(1.0, 0.0, 0.2, 1.0), bone="Chest"):
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    axis_off = rot_m @ Vector((0, 0, thickness * 0.5))
    _add_limb_segment(bm, mask_layer, vw_map, Vector(center) - axis_off, Vector(center) + axis_off, radius * 0.80, radius * 0.80, bone, segs=teeth * 2, rings_count=2, mask=mask, smooth=False)
    mat = Matrix.Translation(Vector(center)) @ rot_m.to_4x4()
    tw = (2.0 * math.pi * radius / teeth) * 0.36
    th = radius * 0.24
    for i in range(teeth):
        ang = 2.0 * math.pi * i / teeth
        world_pos = mat @ Vector((math.cos(ang) * radius * 0.90, math.sin(ang) * radius * 0.90, 0.0))
        t_rot = (rot_m @ Euler((0.0, 0.0, ang), "XYZ").to_matrix()).to_euler()
        _add_box(bm, mask_layer, vw_map, world_pos, (th, tw, thickness * 0.84), rot_euler=tuple(t_rot), mask=mask, bone=bone)


# ---------------------------------------------------------------------------
# Head, Eyes, Jaw, Mouth & Anatomy Builders
# ---------------------------------------------------------------------------

def _build_head_and_face(bm, mask_layer, vw_map, bones, monster_spec):
    s = float(monster_spec.get("scale", 1.0))
    head_style = monster_spec["head_style"]
    h_head, h_tail = bones["Head"]
    j_head, j_tail = bones["Jaw"]
    el_head, _ = bones["Eye_L"]
    er_head, _ = bones["Eye_R"]

    head_center = h_head.lerp(h_tail, 0.45)
    forward = (h_tail - h_head).normalized()
    if abs(forward.y) < 0.2:
        forward = Vector((0.0, -1.0, 0.0))

    # Main skull shape tailored to head_style
    if head_style in ("horned_drake", "horned_dino", "armored_jackal", "fanged_panther"):
        skull_scale = (0.18 * s, 0.25 * s, 0.16 * s)
        snout_pos = head_center + Vector((0.0, -0.18 * s, -0.02 * s))
        _add_icosphere(bm, mask_layer, vw_map, head_center, 1.0, subdivisions=2, scale=skull_scale, mask=(0.0, 0.15, 0.0, 1.0), bone="Head")
        _add_box(bm, mask_layer, vw_map, snout_pos, (0.20 * s, 0.24 * s, 0.14 * s), mask=(0.0, 0.25, 0.0, 1.0), bone="Head", smooth=True)
    elif head_style in ("crystal_golem", "stone_golem", "cyber_visor", "clockwork_optic", "toy_bot"):
        _add_box(bm, mask_layer, vw_map, head_center, (0.34 * s, 0.30 * s, 0.30 * s), mask=(0.0, 0.1, 0.0, 1.0), bone="Head", smooth=False)
        _add_box(bm, mask_layer, vw_map, head_center + Vector((0.0, -0.14 * s, 0.04 * s)), (0.30 * s, 0.08 * s, 0.10 * s), mask=(1.0, 0.0, 0.65, 1.0), bone="Head")
    elif head_style == "mushroom_cap_head":
        _add_icosphere(bm, mask_layer, vw_map, head_center, 1.0, subdivisions=2, scale=(0.18 * s, 0.18 * s, 0.17 * s), mask=(0.0, 0.4, 0.0, 1.0), bone="Head")
    elif head_style == "crested_avian":
        _add_icosphere(bm, mask_layer, vw_map, head_center, 1.0, subdivisions=2, scale=(0.17 * s, 0.19 * s, 0.17 * s), mask=(0.0, 0.15, 0.0, 1.0), bone="Head")
        # Upper curved beak
        _add_crystal_shard(bm, mask_layer, vw_map, head_center + Vector((0, -0.14 * s, 0.01 * s)), (0.0, -1.0, -0.20), 0.18 * s, 0.065 * s, sides=4, mask=(1.0, 0.0, 0.1, 1.0), bone="Head")
    else:
        _add_icosphere(bm, mask_layer, vw_map, head_center, 1.0, subdivisions=2, scale=(0.19 * s, 0.20 * s, 0.19 * s), mask=(0.0, 0.15, 0.0, 1.0), bone="Head")

    # Expressive Brow Ridge
    _add_box(bm, mask_layer, vw_map, head_center + Vector((0.0, -0.16 * s, 0.08 * s)), (0.28 * s, 0.08 * s, 0.05 * s), mask=(1.0, 0.2, 0.0, 1.0), bone="Head", smooth=True)

    # 3D Eyes (Eye_L, Eye_R) using Alpha=0.0 so shader applies exact eye_color + glowing iris!
    for eye_bone, e_pos in (("Eye_L", el_head), ("Eye_R", er_head)):
        # Dark eye socket rim
        _add_icosphere(bm, mask_layer, vw_map, e_pos + Vector((0, 0.01 * s, 0)), 0.052 * s, subdivisions=1, scale=(1.0, 0.7, 1.0), mask=(0.0, 0.9, 0.0, 1.0), bone="Head")
        # Glowing expressive eyeball/iris (Alpha = 0.0 triggers eye color in material!)
        _add_icosphere(bm, mask_layer, vw_map, e_pos + Vector((0, -0.02 * s, 0)), 0.042 * s, subdivisions=1, scale=(0.95, 0.75, 0.95), mask=(1.0, 0.0, 1.0, 0.0), bone=eye_bone)

    if head_style == "tri_eye_alien":
        _add_icosphere(bm, mask_layer, vw_map, head_center + Vector((0.0, -0.19 * s, 0.11 * s)), 0.036 * s, subdivisions=1, mask=(1.0, 0.0, 1.0, 0.0), bone="Head")

    # Articulated Lower Jaw + Mouth/Fangs (Jaw bone)
    jaw_mid = j_head.lerp(j_tail, 0.55)
    _add_box(bm, mask_layer, vw_map, jaw_mid, (0.19 * s, 0.20 * s, 0.075 * s), mask=(0.0, 0.5, 0.0, 1.0), bone="Jaw", smooth=True)
    # 2 Lower fangs / teeth
    for sx in (-0.06 * s, 0.06 * s):
        _add_crystal_shard(bm, mask_layer, vw_map, j_tail + Vector((sx, 0.04 * s, 0.02 * s)), (0.0, -0.1, 1.0), 0.065 * s, 0.018 * s, sides=4, mask=(1.0, 0.0, 0.1, 1.0), bone="Jaw")

    # Head-style crowns/helms/crests
    if head_style in ("samurai_helm", "knight_helm", "spartan_helm", "seraph_crown", "crowned_monarch"):
        _add_torus(bm, mask_layer, vw_map, head_center + Vector((0, 0, 0.14 * s)), 0.17 * s, 0.028 * s, seg_u=20, seg_v=6, mask=(1.0, 0.0, 0.4, 1.0), bone="Head")
        if head_style == "spartan_helm":
            for k in range(5):
                _add_box(bm, mask_layer, vw_map, head_center + Vector((0, -0.08 * s + k * 0.06 * s, 0.24 * s)), (0.045 * s, 0.07 * s, 0.14 * s), mask=(1.0, 0.0, 0.3, 1.0), bone="Head")
        elif head_style in ("samurai_helm", "seraph_crown", "crowned_monarch"):
            for side in (-1.0, 1.0):
                _add_blade(bm, mask_layer, vw_map, head_center + Vector((side * 0.04 * s, -0.14 * s, 0.16 * s)), (0.2, 0.5, (0.4 if side > 0 else math.pi - 0.4)), 0.24 * s, 0.06 * s, 0.016 * s, mask=(1.0, 0.0, 0.7, 1.0), bone="Head")
    elif head_style in ("horned_guardian", "horned_drake", "horned_shadow", "horned_dino"):
        for side in (-1.0, 1.0):
            pts = [
                head_center + Vector((side * 0.12 * s, 0.0, 0.10 * s)),
                head_center + Vector((side * 0.26 * s, 0.04 * s, 0.22 * s)),
                head_center + Vector((side * 0.22 * s, 0.08 * s, 0.36 * s)),
            ]
            _add_tube_chain(bm, mask_layer, vw_map, pts, [0.055 * s, 0.036 * s, 0.010 * s], ["Head", "Head", "Head"], segs=7, mask=(1.0, 0.1, 0.3, 1.0))


def _build_core_anatomy(bm, mask_layer, vw_map, bones, monster_spec):
    anat = monster_spec["anatomy"]
    s = float(monster_spec.get("scale", 1.0))

    p_h, p_t = bones["Pelvis"]
    s_h, s_t = bones["Spine"]
    c_h, c_t = bones["Chest"]
    n_h, n_t = bones["Neck"]

    # Torso segments
    if anat == "quadruped_beast":
        _add_icosphere(bm, mask_layer, vw_map, p_h.lerp(p_t, 0.5), 1.0, subdivisions=2, scale=(0.28 * s, 0.26 * s, 0.26 * s), mask=(0.0, 0.25, 0.0, 1.0), bone="Pelvis")
        _add_limb_segment(bm, mask_layer, vw_map, s_h, s_t, 0.25 * s, 0.28 * s, "Spine", "Chest", segs=12, rings_count=4, mask=(0.0, 0.0, 0.0, 1.0))
        _add_icosphere(bm, mask_layer, vw_map, c_h.lerp(c_t, 0.55), 1.0, subdivisions=2, scale=(0.32 * s, 0.28 * s, 0.30 * s), mask=(0.0, 0.1, 0.0, 1.0), bone="Chest")
        _add_limb_segment(bm, mask_layer, vw_map, n_h, n_t, 0.18 * s, 0.14 * s, "Neck", "Head", segs=10, rings_count=3, mask=(0.0, 0.2, 0.0, 1.0))
    else:
        _add_icosphere(bm, mask_layer, vw_map, p_h.lerp(p_t, 0.5), 1.0, subdivisions=2, scale=(0.26 * s, 0.20 * s, 0.18 * s), mask=(0.0, 0.35, 0.0, 1.0), bone="Pelvis")
        _add_limb_segment(bm, mask_layer, vw_map, s_h, s_t, 0.20 * s, 0.25 * s, "Spine", "Chest", segs=12, rings_count=4, mask=(0.0, 0.0, 0.0, 1.0))
        _add_icosphere(bm, mask_layer, vw_map, c_h.lerp(c_t, 0.55), 1.0, subdivisions=2, scale=(0.32 * s, 0.24 * s, 0.24 * s), mask=(0.0, 0.0, 0.0, 1.0), bone="Chest")
        _add_limb_segment(bm, mask_layer, vw_map, n_h, n_t, 0.14 * s, 0.11 * s, "Neck", "Head", segs=10, rings_count=3, mask=(0.0, 0.2, 0.0, 1.0))

    # Arms / Front legs
    for side in ("L", "R"):
        ua_h, ua_t = bones[f"UpperArm_{side}"]
        fa_h, fa_t = bones[f"Forearm_{side}"]
        ha_h, ha_t = bones[f"Hand_{side}"]
        if anat != "floating_arcane":
            _add_limb_segment(bm, mask_layer, vw_map, ua_h, ua_t, 0.11 * s, 0.09 * s, f"UpperArm_{side}", f"Forearm_{side}", segs=9, rings_count=4, mask=(0.0, 0.3, 0.0, 1.0))
        _add_limb_segment(bm, mask_layer, vw_map, fa_h, fa_t, 0.09 * s, 0.075 * s, f"Forearm_{side}", f"Hand_{side}", segs=9, rings_count=4, mask=(0.0, 0.25, 0.0, 1.0))
        # Hand / Paw + 3 claws
        _add_icosphere(bm, mask_layer, vw_map, ha_h.lerp(ha_t, 0.5), 1.0, subdivisions=1, scale=(0.08 * s, 0.10 * s, 0.06 * s), mask=(1.0, 0.2, 0.1, 1.0), bone=f"Hand_{side}")
        for ci in (-1, 0, 1):
            c_dir = (ha_t - ha_h).normalized()
            _add_crystal_shard(bm, mask_layer, vw_map, ha_t + Vector((ci * 0.03 * s, 0, 0)), c_dir, 0.09 * s, 0.018 * s, sides=4, mask=(1.0, 0.0, 0.2, 1.0), bone=f"Hand_{side}")

    # Extra arms for multi_limbed
    if anat == "multi_limbed":
        for side in ("L", "R"):
            ea_h, ea_t = bones[f"ExtraArm_{side}"]
            eh_h, eh_t = bones[f"ExtraHand_{side}"]
            _add_limb_segment(bm, mask_layer, vw_map, ea_h, ea_t, 0.08 * s, 0.065 * s, f"ExtraArm_{side}", f"ExtraHand_{side}", segs=8, rings_count=3, mask=(0.0, 0.4, 0.2, 1.0))
            _add_limb_segment(bm, mask_layer, vw_map, eh_h, eh_t, 0.065 * s, 0.045 * s, f"ExtraHand_{side}", segs=8, rings_count=3, mask=(1.0, 0.1, 0.4, 1.0))

    # Hind legs (when present)
    if "Thigh_L" in bones:
        for side in ("L", "R"):
            th_h, th_t = bones[f"Thigh_{side}"]
            sh_h, sh_t = bones[f"Shin_{side}"]
            ft_h, ft_t = bones[f"Foot_{side}"]
            _add_limb_segment(bm, mask_layer, vw_map, th_h, th_t, 0.13 * s, 0.10 * s, f"Thigh_{side}", f"Shin_{side}", segs=10, rings_count=4, mask=(0.0, 0.3, 0.0, 1.0))
            _add_limb_segment(bm, mask_layer, vw_map, sh_h, sh_t, 0.10 * s, 0.075 * s, f"Shin_{side}", f"Foot_{side}", segs=9, rings_count=4, mask=(0.0, 0.25, 0.0, 1.0))
            _add_box(bm, mask_layer, vw_map, ft_h.lerp(ft_t, 0.5), (0.14 * s, 0.24 * s, 0.08 * s), mask=(1.0, 0.3, 0.0, 1.0), bone=f"Foot_{side}", smooth=True)

    # Tail / Serpentine Aquatic Tail / Floating Mantle
    if "Tail_01" in bones:
        t1_h, t1_t = bones["Tail_01"]
        t2_h, t2_t = bones["Tail_02"]
        pts = [t1_h, t1_t, t2_t]
        bnames = ["Tail_01", "Tail_02", "Tail_02"]
        radii = [0.22 * s, 0.15 * s, 0.08 * s] if anat in ("aquatic_leviathan", "floating_arcane") else [0.13 * s, 0.09 * s, 0.055 * s]
        if "Tail_03" in bones:
            _, t3_t = bones["Tail_03"]
            pts.append(t3_t)
            bnames.append("Tail_03")
            radii.append(0.03 * s)
        _add_tube_chain(bm, mask_layer, vw_map, pts, radii, bnames, segs=10, mask=(0.0, 0.35, 0.1, 1.0))

        # Flared caudal fin for aquatic_leviathan or feathered fan for avian
        if anat == "aquatic_leviathan":
            end_p = pts[-1]
            for sgn in (-1.0, 1.0):
                _add_blade(bm, mask_layer, vw_map, end_p, (0.0, sgn * 0.45, math.pi * 0.5), 0.34 * s, 0.16 * s, 0.025 * s, mask=(1.0, 0.0, 0.65, 1.0), bone="Tail_03")
        elif anat == "avian_flying":
            end_p = pts[-1]
            for k in (-1, 0, 1):
                _add_blade(bm, mask_layer, vw_map, end_p, (0.2, 0.0, math.pi * 0.5 + k * 0.35), 0.32 * s, 0.12 * s, 0.02 * s, mask=(1.0, 0.1, 0.4, 1.0), bone="Tail_03")

    # Wings (when rigged)
    if "Wing_L_01" in bones:
        feats = set(monster_spec.get("features", []))
        is_quad = "quad_seraph_wings" in feats
        is_dragon = anat == "dragon_winged" or "dragon_wings" in feats
        tiers = (0.0, -0.26 * s) if is_quad else (0.0,)
        for side_sign, side in ((-1.0, "L"), (1.0, "R")):
            w1_h, w1_t = bones[f"Wing_{side}_01"]
            w2_h, w2_t = bones[f"Wing_{side}_02"]
            for tz in tiers:
                _add_limb_segment(bm, mask_layer, vw_map, w1_h + Vector((0, 0, tz)), w1_t + Vector((0, 0, tz)), 0.055 * s, 0.04 * s, f"Wing_{side}_01", f"Wing_{side}_02", segs=8, rings_count=3, mask=(1.0, 0.2, 0.2, 1.0))
                _add_limb_segment(bm, mask_layer, vw_map, w2_h + Vector((0, 0, tz)), w2_t + Vector((0, 0, tz)), 0.04 * s, 0.02 * s, f"Wing_{side}_02", segs=7, rings_count=3, mask=(1.0, 0.2, 0.2, 1.0))
                # Wing feathers / membrane blades attached along Wing_01 & Wing_02
                n_feathers = 4 if is_dragon else 5
                for fi in range(n_feathers):
                    frac = fi / (n_feathers - 1)
                    bname = f"Wing_{side}_01" if frac < 0.5 else f"Wing_{side}_02"
                    origin = w1_h.lerp(w2_t, frac) + Vector((0, 0, tz))
                    ang_z = (-math.pi * 0.5) + side_sign * (0.25 + 0.12 * fi)
                    _add_blade(bm, mask_layer, vw_map, origin, (0.0, 0.25, ang_z), (0.48 - 0.05 * fi) * s, 0.14 * s, 0.02 * s, mask=(1.0, 0.0, 0.55 if not is_dragon else 0.35, 1.0), bone=bname)


def _build_biome_features(bm, mask_layer, vw_map, bones, monster_spec):
    s = float(monster_spec.get("scale", 1.0))
    feats = set(monster_spec.get("features", []))
    c_h, c_t = bones["Chest"]
    chest_mid = c_h.lerp(c_t, 0.5)
    h_h, h_t = bones["Head"]
    head_top = h_h.lerp(h_t, 0.5) + Vector((0, 0, 0.18 * s))

    for feat in feats:
        if feat in ("leaf_pauldrons", "rock_pauldrons", "shell_pauldrons", "rivet_pauldrons", "sode_pauldrons", "turret_pauldrons", "pyramid_pauldrons", "island_pauldrons", "rebar_pauldrons", "toy_shoulder_blocks", "bamboo_armor", "basalt_plates", "bark_plates"):
            for side in (-1.0, 1.0):
                ua_h, _ = bones[f"UpperArm_{side < 0 and 'L' or 'R'}"]
                _add_box(bm, mask_layer, vw_map, ua_h + Vector((side * 0.06 * s, 0, 0.08 * s)), (0.22 * s, 0.22 * s, 0.16 * s), rot_euler=(0, side * 0.25, 0), mask=(1.0, 0.1, 0.2, 1.0), bone=f"UpperArm_{side < 0 and 'L' or 'R'}")

        elif feat in ("gold_collar", "cloud_ruff", "scroll_collar", "fur_mane", "leaf_mane", "rune_chest", "ankh_chest", "clock_chest", "tech_core"):
            mask = (1.0, 0.0, 0.9, 1.0) if feat in ("tech_core", "ankh_chest", "clock_chest", "rune_chest") else (1.0, 0.1, 0.2, 1.0)
            _add_torus(bm, mask_layer, vw_map, chest_mid + Vector((0, 0, 0.12 * s)), 0.28 * s, 0.055 * s, seg_u=20, seg_v=6, mask=mask, bone="Chest")
            if feat in ("ankh_chest", "clock_chest", "tech_core", "rune_chest"):
                _add_icosphere(bm, mask_layer, vw_map, chest_mid + Vector((0, -0.24 * s, 0.0)), 0.10 * s, subdivisions=1, scale=(1.0, 0.5, 1.0), mask=(1.0, 0.0, 1.0, 1.0), bone="Chest")

        elif feat in ("stag_antlers", "alien_antennae", "crescent_horns", "crystal_horns"):
            for side in (-1.0, 1.0):
                b_p = head_top + Vector((side * 0.08 * s, 0, 0))
                _add_crystal_shard(bm, mask_layer, vw_map, b_p, (side * 0.45, -0.1, 1.0), 0.34 * s, 0.036 * s, sides=5, mask=(1.0, 0.0, 0.65, 1.0), bone="Head")
                if feat == "stag_antlers":
                    _add_crystal_shard(bm, mask_layer, vw_map, b_p + Vector((side * 0.08 * s, 0, 0.14 * s)), (side * 0.8, 0.1, 0.6), 0.18 * s, 0.022 * s, sides=5, mask=(1.0, 0.1, 0.2, 1.0), bone="Head")

        elif feat in ("ice_crown", "imperial_crown", "coral_crown", "bamboo_hat_crest"):
            for k in range(6):
                ang = 2 * math.pi * k / 6.0
                _add_crystal_shard(bm, mask_layer, vw_map, head_top + Vector((0.12 * s * math.cos(ang), 0.12 * s * math.sin(ang), 0)), (0.2 * math.cos(ang), 0.2 * math.sin(ang), 1.0), 0.18 * s, 0.032 * s, sides=5, mask=(1.0, 0.0, 0.75, 1.0), bone="Head")

        elif feat == "giant_toadstool_cap":
            _add_limb_segment(bm, mask_layer, vw_map, head_top - Vector((0, 0, 0.05 * s)), head_top + Vector((0, 0, 0.20 * s)), 0.44 * s, 0.04 * s, "Head", segs=14, rings_count=3, mask=(1.0, 0.0, 0.3, 1.0))

        elif feat in ("orbital_rings", "double_orbital_rings", "sky_halo", "sun_halo", "eclipse_halo"):
            is_halo = feat in ("sky_halo", "sun_halo", "eclipse_halo")
            c_pt = head_top + Vector((0, 0, 0.18 * s)) if is_halo else chest_mid
            b_ref = "Head" if is_halo else "Chest"
            rad = 0.26 * s if is_halo else 0.74 * s
            _add_torus(bm, mask_layer, vw_map, c_pt, rad, 0.032 * s, seg_u=28, seg_v=6, rot_euler=(0.35 if not is_halo else 0.1, 0.2, 0.0), mask=(1.0, 0.0, 1.0, 1.0), bone=b_ref)
            if feat == "double_orbital_rings":
                _add_torus(bm, mask_layer, vw_map, c_pt, rad * 1.15, 0.024 * s, seg_u=28, seg_v=6, rot_euler=(-0.45, -0.3, 0.4), mask=(1.0, 0.0, 1.0, 1.0), bone=b_ref)

        elif feat in ("ice_shoulder_shards", "crystal_spikes", "lava_spikes", "shadow_spikes", "obsidian_shards", "root_spines", "dorsal_plates", "dorsal_fins", "frost_spikes", "neon_blades", "shoulder_pylons"):
            for k in range(4):
                z_off = (-0.12 + k * 0.11) * s
                _add_crystal_shard(bm, mask_layer, vw_map, chest_mid + Vector((0, 0.22 * s, z_off)), (0, 0.8, 0.5), 0.26 * s, 0.055 * s, sides=5, mask=(1.0, 0.0, 0.85, 1.0), bone="Chest")

        elif feat in ("back_gears", "windup_key"):
            _add_gear(bm, mask_layer, vw_map, chest_mid + Vector((0, 0.26 * s, 0.05 * s)), 0.24 * s, 0.06 * s, teeth=9, mask=(1.0, 0.0, 0.3, 1.0), bone="Chest")
            if feat == "back_gears":
                _add_gear(bm, mask_layer, vw_map, chest_mid + Vector((0.18 * s, 0.26 * s, -0.10 * s)), 0.16 * s, 0.05 * s, teeth=7, mask=(1.0, 0.0, 0.3, 1.0), bone="Chest")

        elif feat == "floating_books":
            for side in (-1.0, 1.0):
                _add_box(bm, mask_layer, vw_map, chest_mid + Vector((side * 0.52 * s, 0.08 * s, 0.12 * s)), (0.20 * s, 0.16 * s, 0.05 * s), rot_euler=(0.3, side * 0.4, 0.2), mask=(1.0, 0.1, 0.75, 1.0), bone="Chest")

        elif feat in ("flower_buds", "enchanted_blossoms", "sakura_blossoms", "mini_mushrooms", "spore_bulbs", "biolum_pods", "pearl_studs", "sprinkle_studs", "spooky_wisps", "lollipop_shoulders"):
            for k in (-1, 1):
                _add_icosphere(bm, mask_layer, vw_map, chest_mid + Vector((k * 0.30 * s, -0.10 * s, 0.18 * s)), 0.085 * s, subdivisions=1, mask=(1.0, 0.0, 0.85, 1.0), bone="Chest")

        elif feat in ("brass_pipes", "containment_pods", "swamp_reeds"):
            for side in (-1.0, 1.0):
                _add_limb_segment(bm, mask_layer, vw_map, chest_mid + Vector((side * 0.18 * s, 0.22 * s, -0.1 * s)), chest_mid + Vector((side * 0.22 * s, 0.28 * s, 0.36 * s)), 0.045 * s, 0.04 * s, "Chest", segs=8, rings_count=2, mask=(1.0, 0.1, 0.55, 1.0))

        elif feat in ("trident_crest", "star_crest", "desert_crest", "knight_crest", "spartan_crest", "samurai_crest"):
            _add_crystal_shard(bm, mask_layer, vw_map, chest_mid + Vector((0, -0.26 * s, 0.04 * s)), (0, -0.3, 1.0), 0.20 * s, 0.04 * s, sides=4, mask=(1.0, 0.0, 0.9, 1.0), bone="Chest")

        elif feat in ("bone_frill", "nemes_crown"):
            for k in range(7):
                ang = -1.2 + k * 0.4
                _add_blade(bm, mask_layer, vw_map, head_top + Vector((0.18 * s * math.sin(ang), 0.08 * s, 0)), (0.2, 0.1, ang + math.pi * 0.5), 0.28 * s, 0.09 * s, 0.02 * s, mask=(1.0, 0.1, 0.2, 1.0), bone="Head")

        elif feat in ("leaf_clusters", "palm_fronds", "tropical_plumes"):
            for k in range(5):
                ang = -0.8 + k * 0.4
                _add_blade(bm, mask_layer, vw_map, head_top + Vector((0, 0.04 * s, 0.02 * s)), (0.35, 0.0, ang + math.pi * 0.5), 0.30 * s, 0.09 * s, 0.015 * s, mask=(1.0, 0.0, 0.3, 1.0), bone="Head")

        elif feat == "autumn_cape":
            _add_blade(bm, mask_layer, vw_map, chest_mid + Vector((0, 0.22 * s, 0.15 * s)), (1.35, 0.0, math.pi * 0.5), 0.85 * s, 0.38 * s, 0.025 * s, mask=(1.0, 0.2, 0.1, 1.0), bone="Spine")

        elif feat == "nordic_shields":
            for side in (-1.0, 1.0):
                ua_h, _ = bones[f"UpperArm_{side < 0 and 'L' or 'R'}"]
                _add_limb_segment(bm, mask_layer, vw_map, ua_h + Vector((side * 0.12 * s, 0, 0)), ua_h + Vector((side * 0.18 * s, 0, 0)), 0.18 * s, 0.18 * s, f"UpperArm_{side < 0 and 'L' or 'R'}", segs=12, rings_count=2, mask=(1.0, 0.1, 0.2, 1.0), smooth=False)

        elif feat == "long_claws":
            for side in ("L", "R"):
                ha_h, ha_t = bones[f"Hand_{side}"]
                c_dir = (ha_t - ha_h).normalized()
                for ci in (-1, 0, 1):
                    _add_crystal_shard(bm, mask_layer, vw_map, ha_t + Vector((ci * 0.03 * s, 0, 0)), c_dir, 0.16 * s, 0.018 * s, sides=4, mask=(1.0, 0.0, 0.3, 1.0), bone=f"Hand_{side}")

        elif feat in ("vine_wrap", "kraken_arms"):
            for side in (-1.0, 1.0):
                pts = [
                    chest_mid + Vector((side * 0.24 * s, 0.16 * s, -0.22 * s)),
                    chest_mid + Vector((side * 0.36 * s, 0.0, 0.0)),
                    chest_mid + Vector((side * 0.30 * s, -0.18 * s, 0.18 * s)),
                ]
                _add_tube_chain(bm, mask_layer, vw_map, pts, [0.045 * s, 0.035 * s, 0.018 * s], ["Spine", "Chest", "Chest"], segs=7, mask=(1.0, 0.1, 0.55 if feat == "kraken_arms" else 0.15, 1.0))

        elif feat == "curved_horns" and monster_spec["head_style"] not in ("horned_guardian", "horned_drake", "horned_shadow", "horned_dino"):
            for side in (-1.0, 1.0):
                pts = [head_top + Vector((side * 0.10 * s, 0, -0.06 * s)), head_top + Vector((side * 0.24 * s, 0.04 * s, 0.08 * s)), head_top + Vector((side * 0.20 * s, 0.08 * s, 0.20 * s))]
                _add_tube_chain(bm, mask_layer, vw_map, pts, [0.048 * s, 0.030 * s, 0.008 * s], ["Head", "Head", "Head"], segs=7, mask=(1.0, 0.1, 0.3, 1.0))


def build_monster_mesh(monster_spec):
    """Build skinned-ready 3D monster mesh, unwrap UVs, and return (mesh_obj, vert_weights)."""
    slug = monster_spec["slug"]
    bones = _bones_dict(monster_spec)

    mesh = bpy.data.meshes.new(f"{slug}_mesh")
    obj = bpy.data.objects.new(slug, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    mask_layer = bm.loops.layers.float_color.new("MonsterMasks")
    vw_map = {}

    _build_core_anatomy(bm, mask_layer, vw_map, bones, monster_spec)
    _build_head_and_face(bm, mask_layer, vw_map, bones, monster_spec)
    _build_biome_features(bm, mask_layer, vw_map, bones, monster_spec)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    vert_weights = {v.index: vw_map.get(v, {"Pelvis": 1.0}) for v in bm.verts}
    bm.to_mesh(mesh)
    bm.free()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66.0),
        island_margin=0.015,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=True,
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.update()

    return obj, vert_weights


def verify_monster_mesh(obj):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)

    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    uvs = len(mesh.uv_layers)
    bm.free()

    if non_manifold or boundary or ngons or tris == 0 or tris > ROBLOX_MAX_TRIS or uvs == 0:
        raise RuntimeError(
            f"Mesh {obj.name} check failed: tris={tris}, non_manifold={non_manifold}, boundary={boundary}, ngons={ngons}, uvs={uvs}"
        )

    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs, ys, zs = [p.x for p in bbox], [p.y for p in bbox], [p.z for p in bbox]
    return {
        "vertex_count": len(mesh.vertices),
        "polygon_count": len(mesh.polygons),
        "triangle_count": tris,
        "uv_layers": uvs,
        "dimensions_meters": {
            "x": round(max(xs) - min(xs), 4),
            "y": round(max(ys) - min(ys), 4),
            "z": round(max(zs) - min(zs), 4),
        },
    }
