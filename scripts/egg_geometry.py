"""Procedural 3D egg archetypes and custom watertight decoration builders for Blender 4.2."""

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


ROBLOX_MAX_TRIS = 20000


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _tag_faces(faces, mask_layer, mask_rgba, smooth=True):
    for f in faces:
        f.smooth = smooth
        for loop in f.loops:
            loop[mask_layer] = mask_rgba


def _eval_archetype_surface(archetype, t, theta, height=1.0, max_radius=0.35):
    u = 2.0 * t - 1.0
    base_r = max_radius * math.sqrt(max(0.0, 1.0 - u * u)) * (1.0 - 0.24 * u)
    pole_fade = math.sin(math.pi * t) ** 1.5
    disp = 0.0
    accent_w = 0.0
    sec_w = 0.0
    glow_w = 0.0

    if archetype == "classic_ovoid":
        band = math.exp(-((t - 0.48) / 0.045) ** 2)
        disp = 0.008 * band
        accent_w = 0.45 * band
    elif archetype == "faceted_crystal":
        # 8-sided crystal facet modulation along longitude
        facet_wave = abs(math.cos(4.0 * theta + 0.5 * t))
        disp = 0.018 * (facet_wave - 0.45)
        sec_w = 0.65 * facet_wave
        glow_w = 0.35 * (1.0 - facet_wave)
    elif archetype == "cracked_volcanic":
        # Deep jagged crack channels where glowing magma shows
        crack1 = abs(math.sin(5.0 * theta + 6.5 * t + 0.8 * math.sin(8.0 * t)))
        crack2 = abs(math.cos(7.0 * theta - 5.2 * t))
        crack_mask = 1.0 - _smoothstep(0.05, 0.22, min(crack1, crack2))
        plate_bump = 0.012 * math.sin(9.0 * theta) * math.cos(7.0 * math.pi * t)
        disp = -0.020 * crack_mask + 0.5 * plate_bump
        accent_w = crack_mask
        glow_w = crack_mask
    elif archetype == "layered_temple":
        # Architectural stone bands & carved ribs
        ring1 = math.exp(-((t - 0.22) / 0.025) ** 2)
        ring2 = math.exp(-((t - 0.52) / 0.035) ** 2)
        ring3 = math.exp(-((t - 0.80) / 0.022) ** 2)
        flute = 0.5 + 0.5 * math.cos(12.0 * theta)
        disp = 0.013 * (ring1 + ring2 + ring3) + 0.005 * flute * (1.0 - ring2)
        accent_w = max(ring1, ring2, ring3)
        sec_w = 0.5 * flute
    elif archetype == "cyber_mech":
        # Segmented armor plates & panel seams
        seam_v = 1.0 - _smoothstep(0.04, 0.10, abs(math.sin(4.0 * theta)))
        seam_h = 1.0 - _smoothstep(0.04, 0.10, abs(math.sin(4.0 * math.pi * t)))
        seam = max(seam_v, seam_h)
        disp = -0.010 * seam + 0.006 * math.exp(-((t - 0.50) / 0.04) ** 2)
        accent_w = seam
        glow_w = seam * 0.85
    elif archetype == "organic_botanical":
        # Swirling bark / vine ridges
        swirl = 0.5 + 0.5 * math.cos(8.0 * (theta + 2.2 * t))
        disp = 0.011 * (swirl ** 1.4)
        sec_w = swirl
    elif archetype == "cosmic_orb":
        # Subtle planetary equatorial band & craters
        band = math.exp(-((t - 0.50) / 0.05) ** 2)
        crater = math.exp(-(((t - 0.62) / 0.08) ** 2 + ((math.sin(theta - 0.4)) / 0.28) ** 2))
        disp = 0.005 * band - 0.010 * crater
        sec_w = band
        glow_w = 0.4 * band

    r = max(0.002, base_r + pole_fade * disp)
    return r, t * height, (min(1.0, accent_w), min(1.0, sec_w), min(1.0, glow_w), 1.0)


def _add_egg_body(bm, mask_layer, archetype, n_lon=40, n_lat=28, height=1.0, max_radius=0.35):
    smooth = archetype != "faceted_crystal"
    bottom_pole = bm.verts.new((0.0, 0.0, 0.0))
    rings = []
    vert_masks = [(0.0, 0.0, 0.0, 1.0)]

    for i in range(1, n_lat):
        t = i / n_lat
        ring = []
        for j in range(n_lon):
            theta = (2.0 * math.pi * j) / n_lon
            r, z, m = _eval_archetype_surface(archetype, t, theta, height=height, max_radius=max_radius)
            v = bm.verts.new((r * math.cos(theta), r * math.sin(theta), z))
            ring.append(v)
            vert_masks.append(m)
        rings.append(ring)

    top_pole = bm.verts.new((0.0, 0.0, height))
    vert_masks.append((0.0, 0.0, 0.0, 1.0))

    created_faces = []
    first_ring = rings[0]
    for j in range(n_lon):
        j_next = (j + 1) % n_lon
        f = bm.faces.new((bottom_pole, first_ring[j_next], first_ring[j]))
        f.smooth = smooth
        created_faces.append(f)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_lon):
            j_next = (j + 1) % n_lon
            f = bm.faces.new((r0[j], r0[j_next], r1[j_next], r1[j]))
            f.smooth = smooth
            created_faces.append(f)

    last_ring = rings[-1]
    for j in range(n_lon):
        j_next = (j + 1) % n_lon
        f = bm.faces.new((last_ring[j], last_ring[j_next], top_pole))
        f.smooth = smooth
        created_faces.append(f)

    bmesh.ops.recalc_face_normals(bm, faces=created_faces)
    bm.verts.ensure_lookup_table()
    for f in created_faces:
        for loop in f.loops:
            loop[mask_layer] = vert_masks[loop.vert.index]


# ---------------------------------------------------------------------------
# Closed Watertight 3D Attachment Builders (zero N-gons, zero boundary edges)
# ---------------------------------------------------------------------------

def _add_box(bm, mask_layer, center, size, rot_euler=(0.0, 0.0, 0.0), mask=(1.0, 0.0, 0.0, 1.0), smooth=False):
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    local_pts = [
        Vector((-hx, -hy, -hz)),
        Vector((hx, -hy, -hz)),
        Vector((hx, hy, -hz)),
        Vector((-hx, hy, -hz)),
        Vector((-hx, -hy, hz)),
        Vector((hx, -hy, hz)),
        Vector((hx, hy, hz)),
        Vector((-hx, hy, hz)),
    ]
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    verts = [bm.verts.new(mat @ p) for p in local_pts]
    face_idxs = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    faces = [bm.faces.new([verts[i] for i in idx]) for idx in face_idxs]
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_frustum(bm, mask_layer, p0, p1, r0, r1, segs=12, mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    p0 = Vector(p0)
    p1 = Vector(p1)
    axis = p1 - p0
    length = axis.length
    if length < 1e-6:
        return
    z_dir = axis.normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(z_dir.z) < 0.95 else Vector((1.0, 0.0, 0.0))
    x_dir = up.cross(z_dir).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    faces = []
    ring0 = [
        bm.verts.new(p0 + r0 * (math.cos(2 * math.pi * k / segs) * x_dir + math.sin(2 * math.pi * k / segs) * y_dir))
        for k in range(segs)
    ]
    c0 = bm.verts.new(p0)

    if r1 <= 1e-5:
        tip = bm.verts.new(p1)
        for k in range(segs):
            kn = (k + 1) % segs
            faces.append(bm.faces.new((c0, ring0[kn], ring0[k])))
            faces.append(bm.faces.new((ring0[k], ring0[kn], tip)))
    else:
        ring1 = [
            bm.verts.new(p1 + r1 * (math.cos(2 * math.pi * k / segs) * x_dir + math.sin(2 * math.pi * k / segs) * y_dir))
            for k in range(segs)
        ]
        c1 = bm.verts.new(p1)
        for k in range(segs):
            kn = (k + 1) % segs
            faces.append(bm.faces.new((c0, ring0[kn], ring0[k])))
            faces.append(bm.faces.new((ring0[k], ring0[kn], ring1[kn], ring1[k])))
            faces.append(bm.faces.new((ring1[k], ring1[kn], c1)))

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_tube_path(bm, mask_layer, pts, radii, segs=8, mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    if len(pts) < 2:
        return
    pts = [Vector(p) for p in pts]
    rings = []
    prev_n = None
    for idx, p in enumerate(pts):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()
            if tan.length < 1e-6:
                tan = (pts[idx + 1] - pts[idx]).normalized()
        if prev_n is None:
            ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            n = ref.cross(tan).normalized()
        else:
            n = (prev_n - tan * prev_n.dot(tan))
            if n.length < 1e-6:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = ref.cross(tan).normalized()
            else:
                n.normalize()
        prev_n = n
        b = tan.cross(n).normalized()
        r = max(0.002, radii[idx])
        ring = [
            bm.verts.new(p + r * (math.cos(2 * math.pi * k / segs) * n + math.sin(2 * math.pi * k / segs) * b))
            for k in range(segs)
        ]
        rings.append(ring)

    faces = []
    c_start = bm.verts.new(pts[0])
    c_end = bm.verts.new(pts[-1])
    for k in range(segs):
        kn = (k + 1) % segs
        faces.append(bm.faces.new((c_start, rings[0][kn], rings[0][k])))
        faces.append(bm.faces.new((rings[-1][k], rings[-1][kn], c_end)))

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            faces.append(bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])))

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_torus(bm, mask_layer, center, major_r, minor_r, seg_u=32, seg_v=8, rot_euler=(0.0, 0.0, 0.0), mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    rings = []
    for iu in range(seg_u):
        phi = 2.0 * math.pi * iu / seg_u
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for iv in range(seg_v):
            psi = 2.0 * math.pi * iv / seg_v
            rc = major_r + minor_r * math.cos(psi)
            p = Vector((rc * cp, rc * sp, minor_r * math.sin(psi)))
            ring.append(bm.verts.new(mat @ p))
        rings.append(ring)

    faces = []
    for iu in range(seg_u):
        iun = (iu + 1) % seg_u
        for iv in range(seg_v):
            ivn = (iv + 1) % seg_v
            faces.append(bm.faces.new((rings[iu][iv], rings[iun][iv], rings[iun][ivn], rings[iu][ivn])))

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=smooth)


def _add_icosphere(bm, mask_layer, center, radius, subdivisions=1, scale=(1.0, 1.0, 1.0), mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    before = set(bm.faces)
    mat = Matrix.Translation(Vector(center)) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius, matrix=mat)
    new_faces = [f for f in bm.faces if f not in before]
    bmesh.ops.recalc_face_normals(bm, faces=new_faces)
    _tag_faces(new_faces, mask_layer, mask, smooth=smooth)


def _add_crystal_shard(bm, mask_layer, base_pos, direction, length, radius, sides=6, mask=(1.0, 0.0, 0.0, 1.0)):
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

    faces = []
    for k in range(sides):
        kn = (k + 1) % sides
        faces.append(bm.faces.new((c_base, r0[kn], r0[k])))
        faces.append(bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])))
        faces.append(bm.faces.new((r1[k], r1[kn], v_tip)))

    bmesh.ops.recalc_face_normals(bm, faces=faces)
    _tag_faces(faces, mask_layer, mask, smooth=False)


def _add_feather_blade(bm, mask_layer, origin, rot_euler, length, width, thickness, mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    mat = Matrix.Translation(Vector(origin)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    profile = [
        (0.0, width * 0.30, thickness * 0.6),
        (length * 0.35, width * 0.55, thickness * 0.5),
        (length * 0.75, width * 0.42, thickness * 0.35),
    ]
    rings = []
    for x_off, hw, ht in profile:
        pts = [
            Vector((x_off, -hw, 0.0)),
            Vector((x_off, 0.0, ht)),
            Vector((x_off, hw, 0.0)),
            Vector((x_off, 0.0, -ht)),
        ]
        rings.append([bm.verts.new(mat @ p) for p in pts])

    v_root = bm.verts.new(mat @ Vector((-0.01, 0.0, 0.0)))
    v_tip = bm.verts.new(mat @ Vector((length, 0.0, 0.0)))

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


def _add_gear_wheel(bm, mask_layer, center, radius, thickness, teeth=10, rot_euler=(0.0, 0.0, 0.0), mask=(1.0, 0.0, 0.0, 1.0)):
    _add_frustum(
        bm,
        mask_layer,
        Vector(center) - Euler(rot_euler, "XYZ").to_matrix() @ Vector((0, 0, thickness * 0.5)),
        Vector(center) + Euler(rot_euler, "XYZ").to_matrix() @ Vector((0, 0, thickness * 0.5)),
        radius * 0.85,
        radius * 0.85,
        segs=teeth * 2,
        mask=mask,
        smooth=False,
    )
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    tooth_w = (2.0 * math.pi * radius / teeth) * 0.38
    tooth_h = radius * 0.24
    for i in range(teeth):
        ang = 2.0 * math.pi * i / teeth
        local_pos = Vector((math.cos(ang) * (radius * 0.92), math.sin(ang) * (radius * 0.92), 0.0))
        world_pos = mat @ local_pos
        tooth_rot = (Euler(rot_euler, "XYZ").to_matrix() @ Euler((0.0, 0.0, ang), "XYZ").to_matrix()).to_euler()
        _add_box(bm, mask_layer, world_pos, (tooth_h, tooth_w, thickness * 0.88), rot_euler=tuple(tooth_rot), mask=mask, smooth=False)


def _add_leaf_blade(bm, mask_layer, center, rot_euler, length, width, thickness=0.014, mask=(0.0, 1.0, 0.0, 1.0)):
    _add_feather_blade(bm, mask_layer, center, rot_euler, length, width, thickness, mask=mask, smooth=True)


# ---------------------------------------------------------------------------
# High-Level Biome Decoration Dispatcher
# ---------------------------------------------------------------------------

def apply_decorations(bm, mask_layer, egg_spec):
    decos = egg_spec.get("decorations", [])
    for deco in decos:
        if deco in ("orbital_ring_gold", "orbital_ring_aqua", "orbital_ring_pink", "orbital_ring_neon"):
            glow = 1.0 if deco == "orbital_ring_neon" else (0.55 if deco == "orbital_ring_aqua" else 0.15)
            accent = 1.0 if deco in ("orbital_ring_gold", "orbital_ring_neon") else 0.6
            _add_torus(bm, mask_layer, (0, 0, 0.48), 0.49, 0.018, seg_u=36, seg_v=8, rot_euler=(0.30, -0.18, 0.0), mask=(accent, 0.2, glow, 1.0))

        elif deco in ("double_orbital_aqua", "double_orbital_violet", "double_orbital_rock", "double_orbital_gold"):
            glow = 0.85 if deco in ("double_orbital_aqua", "double_orbital_violet", "double_orbital_gold") else 0.25
            acc = 0.9 if deco != "double_orbital_rock" else 0.3
            sec = 0.7 if deco == "double_orbital_rock" else 0.2
            _add_torus(bm, mask_layer, (0, 0, 0.48), 0.49, 0.015, seg_u=36, seg_v=8, rot_euler=(0.35, 0.22, 0.0), mask=(acc, sec, glow, 1.0))
            _add_torus(bm, mask_layer, (0, 0, 0.50), 0.46, 0.012, seg_u=36, seg_v=8, rot_euler=(-0.38, -0.25, 0.4), mask=(acc, sec, glow, 1.0))

        elif deco in ("moss_ring_base", "sand_dune_ring", "lava_rock_ring"):
            mask = (0.0, 1.0, 0.0, 1.0) if deco == "moss_ring_base" else ((0.2, 0.9, 0.0, 1.0) if deco == "sand_dune_ring" else (0.9, 0.2, 0.85, 1.0))
            _add_torus(bm, mask_layer, (0, 0, 0.05), 0.31, 0.036, seg_u=28, seg_v=8, mask=mask)
            for k in range(8):
                ang = 2 * math.pi * k / 8.0
                _add_icosphere(bm, mask_layer, (0.31 * math.cos(ang), 0.31 * math.sin(ang), 0.06), 0.045, subdivisions=1, scale=(1.2, 1.0, 0.7), mask=mask)

        elif deco == "halo_crown":
            _add_torus(bm, mask_layer, (0, 0, 1.13), 0.19, 0.016, seg_u=32, seg_v=8, rot_euler=(0.08, 0.0, 0.0), mask=(1.0, 0.0, 0.85, 1.0))

        elif deco == "crown_collar":
            _add_torus(bm, mask_layer, (0, 0, 0.82), 0.24, 0.016, seg_u=28, seg_v=8, mask=(1.0, 0.0, 0.2, 1.0))

        elif deco in ("wing_pair_gold", "wing_pair_marble"):
            mask = (1.0, 0.0, 0.35, 1.0) if deco == "wing_pair_gold" else (0.85, 0.25, 0.2, 1.0)
            for side in (-1.0, 1.0):
                for idx in range(5):
                    ang_z = (0.15 if side > 0 else math.pi - 0.15) - side * (0.12 * idx)
                    ang_y = -0.35 + idx * 0.14
                    _add_feather_blade(
                        bm, mask_layer,
                        (side * 0.24, -0.05, 0.56 - idx * 0.04),
                        (0.0, ang_y, ang_z),
                        length=0.42 - idx * 0.04,
                        width=0.11,
                        thickness=0.022,
                        mask=mask,
                    )

        elif deco == "dragon_wings":
            for side in (-1.0, 1.0):
                pts = [
                    (side * 0.22, -0.06, 0.54),
                    (side * 0.42, -0.14, 0.78),
                    (side * 0.62, -0.18, 0.68),
                ]
                _add_tube_path(bm, mask_layer, pts, [0.025, 0.022, 0.012], segs=8, mask=(0.2, 0.8, 0.1, 1.0))
                for idx in range(4):
                    ang_z = (0.20 if side > 0 else math.pi - 0.20) - side * (0.16 * idx)
                    _add_feather_blade(
                        bm, mask_layer,
                        (side * 0.25, -0.08, 0.62 - idx * 0.05),
                        (0.1, -0.45 + idx * 0.16, ang_z),
                        length=0.44 - idx * 0.04,
                        width=0.12,
                        thickness=0.018,
                        mask=(0.85, 0.4, 0.55, 1.0),
                    )

        elif deco == "butterfly_wings":
            for k in range(3):
                ang = 2 * math.pi * k / 3.0 + 0.4
                bx, by, bz = 0.40 * math.cos(ang), 0.40 * math.sin(ang), 0.68 + 0.08 * math.sin(k)
                for s in (-1.0, 1.0):
                    _add_leaf_blade(bm, mask_layer, (bx, by, bz), (0.3, s * 0.4, ang + s * 0.6), 0.10, 0.07, 0.008, mask=(1.0, 0.0, 0.95, 1.0))

        elif deco == "viking_horns":
            for side in (-1.0, 1.0):
                pts = [
                    (side * 0.20, 0.0, 0.74),
                    (side * 0.34, 0.04, 0.82),
                    (side * 0.39, 0.06, 0.98),
                    (side * 0.31, 0.04, 1.12),
                ]
                _add_tube_path(bm, mask_layer, pts, [0.052, 0.042, 0.026, 0.006], segs=10, mask=(1.0, 0.3, 0.0, 1.0))

        elif deco in ("ice_crystal_ring", "shadow_crystal_spikes", "obsidian_spikes", "flame_spikes"):
            count = 10
            mask = (1.0, 0.2, 0.85, 1.0) if deco != "ice_crystal_ring" else (0.7, 0.6, 0.7, 1.0)
            for k in range(count):
                ang = 2 * math.pi * k / count
                tilt = 0.65 if deco == "ice_crystal_ring" else 0.45
                dir_v = (math.cos(ang) * tilt, math.sin(ang) * tilt, 0.85)
                base = (0.30 * math.cos(ang), 0.30 * math.sin(ang), 0.14 + (k % 2) * 0.05)
                _add_crystal_shard(bm, mask_layer, base, dir_v, 0.24 + (k % 3) * 0.06, 0.045, sides=6, mask=mask)

        elif deco in ("crystal_crown", "imperial_crown"):
            count = 8
            mask = (1.0, 0.1, 0.75, 1.0)
            for k in range(count):
                ang = 2 * math.pi * k / count
                base = (0.14 * math.cos(ang), 0.14 * math.sin(ang), 0.88)
                dir_v = (0.28 * math.cos(ang), 0.28 * math.sin(ang), 1.0)
                h = 0.24 if k % 2 == 0 else 0.16
                _add_crystal_shard(bm, mask_layer, base, dir_v, h, 0.032, sides=6, mask=mask)

        elif deco == "crystal_cluster_body":
            for k in range(7):
                ang = 2 * math.pi * k / 7.0
                base = (0.24 * math.cos(ang), 0.24 * math.sin(ang), 0.25 + (k % 2) * 0.08)
                dir_v = (0.22 * math.cos(ang), 0.22 * math.sin(ang), 0.96)
                _add_crystal_shard(bm, mask_layer, base, dir_v, 0.56 + (k % 3) * 0.08, 0.075, sides=6, mask=(0.8, 0.7, 0.75, 1.0))

        elif deco in ("vine_spiral", "sakura_branches", "spooky_branches"):
            mask = (0.1, 0.9, 0.15, 1.0) if deco == "vine_spiral" else ((0.9, 0.2, 0.1, 1.0) if deco == "sakura_branches" else (0.15, 0.6, 0.4, 1.0))
            for strand in range(2):
                pts = []
                radii = []
                steps = 18
                for s in range(steps):
                    frac = s / (steps - 1)
                    t = 0.08 + 0.82 * frac
                    theta = strand * math.pi + frac * 3.2 * math.pi
                    r_surf, z_surf, _ = _eval_archetype_surface("classic_ovoid", t, theta)
                    r = r_surf + 0.014
                    pts.append((r * math.cos(theta), r * math.sin(theta), z_surf))
                    radii.append(0.022 * (1.0 - 0.55 * frac))
                _add_tube_path(bm, mask_layer, pts, radii, segs=7, mask=mask)

        elif deco in ("leaf_crown", "tropical_leaves", "leaf_swirl_band", "snowflake_collar", "lily_pads_base"):
            count = 8
            z_h = 0.92 if deco == "leaf_crown" else (0.06 if deco == "lily_pads_base" else 0.45)
            rad = 0.16 if deco == "leaf_crown" else 0.36
            mask = (0.0, 1.0, 0.25, 1.0) if deco != "snowflake_collar" else (1.0, 0.3, 0.8, 1.0)
            for k in range(count):
                ang = 2 * math.pi * k / count
                _add_leaf_blade(bm, mask_layer, (rad * math.cos(ang), rad * math.sin(ang), z_h), (0.35, 0.25, ang), 0.16, 0.075, 0.012, mask=mask)

        elif deco == "sakura_flowers":
            for k in range(9):
                ang = 2 * math.pi * k / 9.0
                r = 0.37 if k % 2 == 0 else 0.31
                z = 0.28 + (k % 3) * 0.22
                cx, cy = r * math.cos(ang), r * math.sin(ang)
                for p in range(5):
                    pa = 2 * math.pi * p / 5.0
                    _add_leaf_blade(bm, mask_layer, (cx, cy, z), (0.3, 0.2, ang + pa), 0.06, 0.035, 0.008, mask=(0.2, 0.9, 0.55, 1.0))

        elif deco in ("giant_mushroom_cap", "mini_mushrooms_ring"):
            if deco == "giant_mushroom_cap":
                _add_frustum(bm, mask_layer, (0, 0, 0.86), (0, 0, 1.02), 0.38, 0.22, segs=18, mask=(1.0, 0.0, 0.0, 1.0))
                _add_frustum(bm, mask_layer, (0, 0, 1.02), (0, 0, 1.12), 0.22, 0.01, segs=18, mask=(1.0, 0.0, 0.0, 1.0))
            else:
                for k in range(6):
                    ang = 2 * math.pi * k / 6.0
                    bx, by = 0.33 * math.cos(ang), 0.33 * math.sin(ang)
                    _add_frustum(bm, mask_layer, (bx, by, 0.02), (bx, by, 0.14), 0.022, 0.016, segs=8, mask=(0.2, 0.8, 0.2, 1.0))
                    _add_frustum(bm, mask_layer, (bx, by, 0.13), (bx, by, 0.20), 0.075, 0.01, segs=10, mask=(1.0, 0.1, 0.85, 1.0))

        elif deco == "coral_clusters":
            for k in range(7):
                ang = 2 * math.pi * k / 7.0
                base = Vector((0.30 * math.cos(ang), 0.30 * math.sin(ang), 0.08))
                mid = base + Vector((0.06 * math.cos(ang), 0.06 * math.sin(ang), 0.15))
                tip1 = mid + Vector((0.05 * math.cos(ang + 0.4), 0.05 * math.sin(ang + 0.4), 0.12))
                tip2 = mid + Vector((0.05 * math.cos(ang - 0.4), 0.05 * math.sin(ang - 0.4), 0.10))
                _add_tube_path(bm, mask_layer, [base, mid, tip1], [0.028, 0.020, 0.010], segs=7, mask=(1.0, 0.1, 0.45, 1.0))
                _add_tube_path(bm, mask_layer, [mid, tip2], [0.018, 0.009], segs=6, mask=(1.0, 0.2, 0.55, 1.0))

        elif deco in ("firefly_orbs", "pearl_bubbles", "ember_orbs", "ghost_wisps", "moonlet_orbs", "candy_sprinkles", "star_gems"):
            mask = (1.0, 0.0, 1.0, 1.0) if deco != "pearl_bubbles" else (0.2, 0.9, 0.25, 1.0)
            subdiv = 0 if deco == "star_gems" else 1
            for k in range(8):
                ang = 2 * math.pi * k / 8.0 + 0.2
                r = 0.38 + (k % 2) * 0.07
                z = 0.18 + (k % 4) * 0.20
                rad = 0.032 if deco != "moonlet_orbs" else 0.055
                _add_icosphere(bm, mask_layer, (r * math.cos(ang), r * math.sin(ang), z), rad, subdivisions=subdiv, mask=mask)

        elif deco in ("bamboo_gate", "torii_gate_red"):
            mask = (1.0, 0.0, 0.0, 1.0) if deco == "bamboo_gate" else (0.2, 0.95, 0.1, 1.0)
            for sx in (-0.34, 0.34):
                _add_frustum(bm, mask_layer, (sx, 0.0, 0.0), (sx, 0.0, 1.06), 0.034, 0.028, segs=10, mask=mask)
            _add_box(bm, mask_layer, (0.0, 0.0, 0.88), (0.86, 0.05, 0.045), mask=mask)
            _add_box(bm, mask_layer, (0.0, 0.0, 1.04), (0.98, 0.07, 0.055), mask=mask)

        elif deco in ("island_platform", "floating_sky_island", "temple_pedestal", "battlements_ring"):
            _add_frustum(bm, mask_layer, (0, 0, -0.06), (0, 0, 0.04), 0.44, 0.48, segs=16, mask=(0.2, 0.9, 0.0, 1.0), smooth=False)
            if deco == "floating_sky_island":
                _add_frustum(bm, mask_layer, (0, 0, -0.06), (0, 0, -0.22), 0.42, 0.06, segs=12, mask=(0.4, 0.6, 0.0, 1.0), smooth=False)
            elif deco == "battlements_ring":
                for k in range(10):
                    ang = 2 * math.pi * k / 10.0
                    _add_box(bm, mask_layer, (0.36 * math.cos(ang), 0.36 * math.sin(ang), 0.12), (0.08, 0.06, 0.09), rot_euler=(0, 0, ang), mask=(0.1, 0.8, 0.0, 1.0))

        elif deco == "palm_tree":
            pts = [(0.32, 0.05, 0.04), (0.38, 0.06, 0.25), (0.36, 0.05, 0.48), (0.28, 0.04, 0.66)]
            _add_tube_path(bm, mask_layer, pts, [0.032, 0.026, 0.020, 0.014], segs=8, mask=(0.3, 0.8, 0.0, 1.0))
            for k in range(5):
                ang = 2 * math.pi * k / 5.0
                _add_leaf_blade(bm, mask_layer, (0.28, 0.04, 0.67), (0.45, 0.2, ang), 0.22, 0.06, 0.01, mask=(1.0, 0.0, 0.1, 1.0))

        elif deco == "trident_crest":
            _add_frustum(bm, mask_layer, (0, 0, 0.82), (0, 0, 1.18), 0.020, 0.015, segs=8, mask=(1.0, 0.0, 0.8, 1.0))
            _add_box(bm, mask_layer, (0, 0, 1.05), (0.24, 0.024, 0.028), mask=(1.0, 0.0, 0.8, 1.0))
            for sx in (-0.11, 0.11):
                _add_frustum(bm, mask_layer, (sx, 0, 1.05), (sx, 0, 1.24), 0.016, 0.002, segs=6, mask=(1.0, 0.0, 0.9, 1.0))
            _add_frustum(bm, mask_layer, (0, 0, 1.05), (0, 0, 1.28), 0.018, 0.002, segs=6, mask=(1.0, 0.0, 0.9, 1.0))

        elif deco == "pyramid_cluster":
            for ox, oy, s in [(-0.28, 0.18, 0.14), (0.26, 0.22, 0.12), (0.0, 0.34, 0.16)]:
                _add_frustum(bm, mask_layer, (ox, oy, 0.0), (ox, oy, s * 1.3), s, 0.0, segs=4, mask=(1.0, 0.2, 0.2, 1.0), smooth=False)

        elif deco == "canyon_ledges":
            for k in range(6):
                ang = 2 * math.pi * k / 6.0
                _add_box(bm, mask_layer, (0.31 * math.cos(ang), 0.31 * math.sin(ang), 0.15 + k * 0.10), (0.12, 0.18, 0.05), rot_euler=(0.05, 0.05, ang), mask=(0.2, 0.9, 0.2, 1.0))

        elif deco == "ankh_emblem":
            _add_torus(bm, mask_layer, (0, 0.36, 0.56), 0.065, 0.016, seg_u=20, seg_v=6, rot_euler=(math.pi * 0.5, 0, 0), mask=(1.0, 0.0, 0.75, 1.0))
            _add_box(bm, mask_layer, (0, 0.36, 0.44), (0.032, 0.026, 0.16), mask=(1.0, 0.0, 0.75, 1.0))
            _add_box(bm, mask_layer, (0, 0.36, 0.48), (0.15, 0.026, 0.030), mask=(1.0, 0.0, 0.75, 1.0))

        elif deco == "arcane_diamond":
            _add_crystal_shard(bm, mask_layer, (0, 0.36, 0.48), (0, 0.2, 1.0), 0.13, 0.055, sides=4, mask=(1.0, 0.0, 1.0, 1.0))
            _add_crystal_shard(bm, mask_layer, (0, 0.36, 0.48), (0, 0.2, -1.0), 0.13, 0.055, sides=4, mask=(1.0, 0.0, 1.0, 1.0))

        elif deco in ("haunted_manor", "castle_turrets", "temple_arch"):
            for sx in (-0.28, 0.28):
                _add_frustum(bm, mask_layer, (sx, 0.12, 0.04), (sx, 0.12, 0.56), 0.07, 0.065, segs=10, mask=(0.2, 0.8, 0.0, 1.0), smooth=False)
                _add_frustum(bm, mask_layer, (sx, 0.12, 0.56), (sx, 0.12, 0.76), 0.085, 0.0, segs=10, mask=(1.0, 0.0, 0.35, 1.0), smooth=False)
            _add_box(bm, mask_layer, (0, 0.26, 0.24), (0.26, 0.16, 0.26), mask=(0.3, 0.7, 0.25, 1.0))

        elif deco == "cyber_skyscrapers":
            for k in range(8):
                ang = 2 * math.pi * k / 8.0
                h = 0.24 + (k % 3) * 0.14
                _add_box(bm, mask_layer, (0.31 * math.cos(ang), 0.31 * math.sin(ang), h * 0.5), (0.09, 0.09, h), rot_euler=(0, 0, ang), mask=(1.0, 0.1, 0.85, 1.0))

        elif deco == "orbital_ring_neon":
            _add_torus(bm, mask_layer, (0, 0, 0.06), 0.44, 0.018, seg_u=36, seg_v=8, mask=(1.0, 0.0, 1.0, 1.0))

        elif deco == "alien_antennae":
            for sx in (-0.12, 0.12):
                _add_crystal_shard(bm, mask_layer, (sx, 0, 0.88), (sx * 1.5, 0, 1.0), 0.20, 0.016, sides=6, mask=(1.0, 0.0, 0.9, 1.0))
                _add_icosphere(bm, mask_layer, (sx * 1.8, 0, 1.06), 0.028, subdivisions=1, mask=(1.0, 0.0, 1.0, 1.0))

        elif deco == "holo_screens":
            for k in range(3):
                ang = (k - 1) * 0.65
                _add_box(bm, mask_layer, (0.40 * math.sin(ang), 0.40 * math.cos(ang), 0.52), (0.16, 0.015, 0.12), rot_euler=(0, 0, -ang), mask=(1.0, 0.0, 1.0, 1.0))

        elif deco in ("tech_conduits", "steampunk_pipes"):
            for sx in (-1.0, 1.0):
                pts = [(sx * 0.32, 0.0, 0.15), (sx * 0.39, 0.0, 0.45), (sx * 0.30, 0.0, 0.72)]
                _add_tube_path(bm, mask_layer, pts, [0.024, 0.024, 0.020], segs=8, mask=(0.9, 0.3, 0.2, 1.0))

        elif deco == "steampunk_gears":
            _add_gear_wheel(bm, mask_layer, (0.31, 0.14, 0.46), 0.13, 0.032, teeth=10, rot_euler=(0.2, 1.3, 0.4), mask=(1.0, 0.1, 0.1, 1.0))
            _add_gear_wheel(bm, mask_layer, (-0.30, 0.16, 0.36), 0.11, 0.030, teeth=8, rot_euler=(0.2, -1.2, -0.3), mask=(0.8, 0.4, 0.1, 1.0))
            _add_gear_wheel(bm, mask_layer, (0.0, 0.34, 0.32), 0.10, 0.026, teeth=9, rot_euler=(1.4, 0.0, 0.0), mask=(1.0, 0.2, 0.1, 1.0))

        elif deco == "temple_columns":
            for sx in (-0.28, -0.14, 0.14, 0.28):
                _add_frustum(bm, mask_layer, (sx, 0.24, 0.04), (sx, 0.24, 0.56), 0.032, 0.028, segs=10, mask=(0.2, 0.8, 0.0, 1.0))
            _add_box(bm, mask_layer, (0.0, 0.24, 0.58), (0.64, 0.10, 0.05), mask=(1.0, 0.2, 0.1, 1.0))

        elif deco == "nordic_shield":
            _add_frustum(bm, mask_layer, (0, 0.31, 0.46), (0, 0.37, 0.46), 0.14, 0.14, segs=16, mask=(1.0, 0.2, 0.3, 1.0), smooth=False)

        elif deco == "lollipops":
            for k in range(5):
                ang = 2 * math.pi * k / 5.0
                bx, by = 0.35 * math.cos(ang), 0.35 * math.sin(ang)
                _add_frustum(bm, mask_layer, (bx, by, 0.02), (bx * 1.1, by * 1.1, 0.28), 0.012, 0.012, segs=6, mask=(0.1, 0.8, 0.0, 1.0))
                _add_frustum(bm, mask_layer, (bx * 1.1, by * 1.1 - 0.02, 0.32), (bx * 1.1, by * 1.1 + 0.02, 0.32), 0.068, 0.068, segs=14, mask=(1.0, 0.1, 0.3, 1.0))

        elif deco == "clock_face":
            _add_torus(bm, mask_layer, (0, 0.34, 0.50), 0.16, 0.024, seg_u=28, seg_v=8, rot_euler=(math.pi * 0.5, 0, 0), mask=(1.0, 0.0, 0.5, 1.0))
            _add_frustum(bm, mask_layer, (0, 0.33, 0.50), (0, 0.36, 0.50), 0.14, 0.14, segs=20, mask=(0.1, 0.9, 0.4, 1.0))
            _add_box(bm, mask_layer, (0.02, 0.37, 0.53), (0.018, 0.014, 0.10), rot_euler=(0, 0.4, 0), mask=(1.0, 0.0, 0.8, 1.0))

        elif deco == "cloud_ring_base":
            for k in range(10):
                ang = 2 * math.pi * k / 10.0
                _add_icosphere(bm, mask_layer, (0.34 * math.cos(ang), 0.34 * math.sin(ang), 0.08 + (k % 2) * 0.04), 0.10, subdivisions=1, scale=(1.2, 1.2, 0.75), mask=(0.1, 0.9, 0.2, 1.0))

        elif deco == "crescent_moon":
            pts = [
                (0.18, 0.25, 0.92),
                (0.28, 0.25, 1.02),
                (0.28, 0.25, 1.14),
                (0.16, 0.25, 1.22),
            ]
            _add_tube_path(bm, mask_layer, pts, [0.015, 0.042, 0.042, 0.015], segs=8, mask=(1.0, 0.0, 1.0, 1.0))

        elif deco == "floating_books":
            for k in range(6):
                ang = 2 * math.pi * k / 6.0
                cx, cy, cz = 0.44 * math.cos(ang), 0.44 * math.sin(ang), 0.36 + (k % 2) * 0.18
                _add_box(bm, mask_layer, (cx, cy, cz), (0.11, 0.08, 0.022), rot_euler=(0.3, 0.2, ang), mask=(1.0, 0.2, 0.65, 1.0))

        elif deco == "treehouse_balcony":
            _add_frustum(bm, mask_layer, (0, 0, 0.40), (0, 0, 0.46), 0.40, 0.42, segs=16, mask=(0.3, 0.8, 0.0, 1.0), smooth=False)
            _add_box(bm, mask_layer, (0, 0.33, 0.56), (0.10, 0.06, 0.12), mask=(1.0, 0.0, 1.0, 1.0))

        elif deco == "tree_canopy_crown":
            for k in range(6):
                ang = 2 * math.pi * k / 6.0
                _add_icosphere(bm, mask_layer, (0.20 * math.cos(ang), 0.20 * math.sin(ang), 0.90), 0.14, subdivisions=1, mask=(0.0, 1.0, 0.0, 1.0))
            _add_icosphere(bm, mask_layer, (0, 0, 1.02), 0.18, subdivisions=1, mask=(0.0, 1.0, 0.0, 1.0))

        elif deco == "swamp_reeds":
            for k in range(6):
                ang = 2 * math.pi * k / 6.0
                bx, by = 0.35 * math.cos(ang), 0.35 * math.sin(ang)
                _add_frustum(bm, mask_layer, (bx, by, 0.02), (bx * 1.05, by * 1.05, 0.38), 0.012, 0.008, segs=6, mask=(0.2, 0.9, 0.0, 1.0))
                _add_frustum(bm, mask_layer, (bx * 1.05, by * 1.05, 0.26), (bx * 1.05, by * 1.05, 0.36), 0.024, 0.022, segs=8, mask=(1.0, 0.0, 0.4, 1.0))

        elif deco == "rainbow_arch":
            for b_idx in range(3):
                rad = 0.46 + b_idx * 0.042
                pts = []
                radii = []
                for s in range(15):
                    ang = math.pi * s / 14.0
                    pts.append((rad * math.cos(ang), -0.06, 0.32 + rad * math.sin(ang)))
                    radii.append(0.020)
                _add_tube_path(bm, mask_layer, pts, radii, segs=8, mask=(1.0 - b_idx * 0.3, b_idx * 0.4, 0.7, 1.0))

        elif deco == "hourglass_frame":
            _add_frustum(bm, mask_layer, (0, 0, 0.0), (0, 0, 0.06), 0.40, 0.38, segs=12, mask=(1.0, 0.0, 0.2, 1.0), smooth=False)
            _add_frustum(bm, mask_layer, (0, 0, 1.04), (0, 0, 1.10), 0.38, 0.40, segs=12, mask=(1.0, 0.0, 0.2, 1.0), smooth=False)
            for k in range(4):
                ang = math.pi * 0.25 + k * math.pi * 0.5
                px, py = 0.34 * math.cos(ang), 0.34 * math.sin(ang)
                _add_frustum(bm, mask_layer, (px, py, 0.05), (px, py, 1.05), 0.024, 0.024, segs=8, mask=(1.0, 0.0, 0.2, 1.0))

        elif deco == "kraken_tentacles":
            for k in range(5):
                ang = 2 * math.pi * k / 5.0
                pts = [
                    (0.32 * math.cos(ang), 0.32 * math.sin(ang), 0.05),
                    (0.42 * math.cos(ang + 0.3), 0.42 * math.sin(ang + 0.3), 0.22),
                    (0.38 * math.cos(ang + 0.6), 0.38 * math.sin(ang + 0.6), 0.44),
                    (0.33 * math.cos(ang + 0.9), 0.33 * math.sin(ang + 0.9), 0.58),
                ]
                _add_tube_path(bm, mask_layer, pts, [0.052, 0.040, 0.026, 0.008], segs=8, mask=(0.2, 0.9, 0.35, 1.0))

        elif deco in ("toy_blocks", "plush_bear_head"):
            if deco == "toy_blocks":
                for bx, by, bz, sz in [(-0.34, 0.14, 0.08, 0.14), (0.32, 0.18, 0.07, 0.12), (-0.30, 0.16, 0.20, 0.10)]:
                    _add_box(bm, mask_layer, (bx, by, bz), (sz, sz, sz), rot_euler=(0, 0, bx), mask=(1.0, 0.3, 0.2, 1.0))
            else:
                _add_icosphere(bm, mask_layer, (0.30, 0.22, 0.14), 0.11, subdivisions=1, mask=(0.9, 0.5, 0.1, 1.0))
                _add_icosphere(bm, mask_layer, (0.24, 0.28, 0.24), 0.045, subdivisions=1, mask=(1.0, 0.2, 0.1, 1.0))
                _add_icosphere(bm, mask_layer, (0.38, 0.16, 0.24), 0.045, subdivisions=1, mask=(1.0, 0.2, 0.1, 1.0))

        elif deco == "seashell_cradle":
            for k in range(9):
                ang = -0.9 + k * (1.8 / 8.0)
                pts = [
                    (0.0, -0.05, 0.04),
                    (0.32 * math.sin(ang), -0.26, 0.36 + 0.16 * math.cos(ang)),
                    (0.46 * math.sin(ang), -0.34, 0.72 + 0.22 * math.cos(ang)),
                ]
                _add_tube_path(bm, mask_layer, pts, [0.05, 0.055, 0.032], segs=7, mask=(0.2, 0.9, 0.2, 1.0))

        elif deco == "eclipse_halo_disc":
            _add_torus(bm, mask_layer, (0, 0, 1.18), 0.19, 0.022, seg_u=32, seg_v=8, rot_euler=(math.pi * 0.5, 0, 0), mask=(1.0, 0.0, 1.0, 1.0))
            _add_frustum(bm, mask_layer, (0, -0.02, 1.18), (0, 0.02, 1.18), 0.16, 0.16, segs=24, mask=(0.0, 0.0, 0.0, 1.0))


def build_egg_object(egg_spec):
    """Build complete procedural egg + custom 3D attachments, unwrap UVs, and return object."""
    slug = egg_spec["slug"]
    mesh = bpy.data.meshes.new(f"{slug}_mesh")
    obj = bpy.data.objects.new(slug, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    mask_layer = bm.loops.layers.float_color.new("EggMasks")

    _add_egg_body(bm, mask_layer, egg_spec["archetype"])
    apply_decorations(bm, mask_layer, egg_spec)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Clean non-overlapping UV atlas across body + all 3D decorations via Smart UV Project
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

    return obj


def verify_blender_mesh(obj):
    """Verify watertight manifold geometry, zero N-gons, UVs, transforms, and triangle cap."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)

    non_manifold_edges = sum(1 for e in bm.edges if not e.is_manifold)
    boundary_edges = sum(1 for e in bm.edges if e.is_boundary)
    loose_verts = sum(1 for v in bm.verts if len(v.link_edges) == 0)
    ngons = sum(1 for f in bm.faces if len(f.verts) > 4)
    zero_area_faces = sum(1 for f in bm.faces if f.calc_area() <= 1e-10)
    tri_count = sum(len(f.verts) - 2 for f in bm.faces)
    uv_count = len(mesh.uv_layers)
    bm.free()

    errors = []
    if non_manifold_edges > 0:
        errors.append(f"non_manifold_edges={non_manifold_edges}")
    if boundary_edges > 0:
        errors.append(f"boundary_edges={boundary_edges}")
    if loose_verts > 0:
        errors.append(f"loose_verts={loose_verts}")
    if ngons > 0:
        errors.append(f"ngons={ngons}")
    if zero_area_faces > 0:
        errors.append(f"zero_area_faces={zero_area_faces}")
    if tri_count == 0 or tri_count > ROBLOX_MAX_TRIS:
        errors.append(f"triangle_count={tri_count} (limit {ROBLOX_MAX_TRIS})")
    if uv_count == 0:
        errors.append("missing UV layer")

    if errors:
        raise RuntimeError(f"Mesh validation failed for {obj.name}: " + ", ".join(errors))

    bbox = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [p.x for p in bbox]
    ys = [p.y for p in bbox]
    zs = [p.z for p in bbox]
    return {
        "vertex_count": len(mesh.vertices),
        "polygon_count": len(mesh.polygons),
        "triangle_count": tri_count,
        "non_manifold_edges": non_manifold_edges,
        "boundary_edges": boundary_edges,
        "ngons": ngons,
        "uv_layers": uv_count,
        "dimensions_meters": {
            "x": round(max(xs) - min(xs), 4),
            "y": round(max(ys) - min(ys), 4),
            "z": round(max(zs) - min(zs), 4),
        },
    }
