"""Procedural modular 3D biome wall builder (4.0m x 4.0m x 0.60m) for Blender 4.2.

Every wall shares standardized flush side connector pilasters (X = -2.0m .. +2.0m),
plinth (Z = 0.0m .. 0.34m), and cornice (Z = 3.66m .. 4.0m) so all 59 walls snap
seamlessly together in Roblox corridors while featuring distinct 3D architecture.
"""

import math
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


ROBLOX_MAX_TRIS = 20000
WALL_WIDTH = 4.0
WALL_HEIGHT = 4.0
WALL_DEPTH = 0.56


def _tag_faces(faces, mask_layer, mask_rgba, smooth=True):
    for f in faces:
        f.smooth = smooth
        for loop in f.loops:
            loop[mask_layer] = mask_rgba


def _add_box(bm, mask_layer, center, size, rot_euler=(0.0, 0.0, 0.0), mask=(0.0, 0.0, 0.0, 1.0), smooth=False):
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
    if axis.length < 1e-6:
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
            n = prev_n - tan * prev_n.dot(tan)
            if n.length < 1e-6:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                n = ref.cross(tan).normalized()
            else:
                n.normalize()
        prev_n = n
        b = tan.cross(n).normalized()
        r = max(0.004, radii[idx])
        rings.append([
            bm.verts.new(p + r * (math.cos(2 * math.pi * k / segs) * n + math.sin(2 * math.pi * k / segs) * b))
            for k in range(segs)
        ])

    faces = []
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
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


def _add_torus(bm, mask_layer, center, major_r, minor_r, seg_u=28, seg_v=8, rot_euler=(0.0, 0.0, 0.0), mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    rings = []
    for iu in range(seg_u):
        phi = 2.0 * math.pi * iu / seg_u
        cp, sp = math.cos(phi), math.sin(phi)
        ring = []
        for iv in range(seg_v):
            psi = 2.0 * math.pi * iv / seg_v
            rc = major_r + minor_r * math.cos(psi)
            ring.append(bm.verts.new(mat @ Vector((rc * cp, rc * sp, minor_r * math.sin(psi)))))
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


def _add_crystal_shard(bm, mask_layer, base_pos, direction, length, radius, sides=6, mask=(1.0, 0.0, 0.6, 1.0)):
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


def _add_blade(bm, mask_layer, origin, rot_euler, length, width, thickness, mask=(1.0, 0.0, 0.0, 1.0), smooth=True):
    mat = Matrix.Translation(Vector(origin)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    profile = [
        (0.0, width * 0.28, thickness * 0.6),
        (length * 0.35, width * 0.55, thickness * 0.5),
        (length * 0.76, width * 0.40, thickness * 0.35),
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


def _add_gear(bm, mask_layer, center, radius, thickness, teeth=10, rot_euler=(math.pi * 0.5, 0.0, 0.0), mask=(1.0, 0.0, 0.0, 1.0)):
    rot_m = Euler(rot_euler, "XYZ").to_matrix()
    axis_off = rot_m @ Vector((0, 0, thickness * 0.5))
    _add_frustum(bm, mask_layer, Vector(center) - axis_off, Vector(center) + axis_off, radius * 0.85, radius * 0.85, segs=teeth * 2, mask=mask, smooth=False)
    mat = Matrix.Translation(Vector(center)) @ rot_m.to_4x4()
    tw = (2.0 * math.pi * radius / teeth) * 0.36
    th = radius * 0.24
    for i in range(teeth):
        ang = 2.0 * math.pi * i / teeth
        world_pos = mat @ Vector((math.cos(ang) * radius * 0.92, math.sin(ang) * radius * 0.92, 0.0))
        t_rot = (rot_m @ Euler((0.0, 0.0, ang), "XYZ").to_matrix()).to_euler()
        _add_box(bm, mask_layer, world_pos, (th, tw, thickness * 0.86), rot_euler=tuple(t_rot), mask=mask)


# ---------------------------------------------------------------------------
# Modular Base Structure (Consistent 4.0m x 4.0m Frame + 10 Architectural Styles)
# ---------------------------------------------------------------------------

def _build_modular_wall_frame(bm, mask_layer, style):
    # Standardized left & right modular connector pilasters (X = -2.00 .. -1.74, +1.74 .. +2.00)
    for sx in (-1.87, 1.87):
        _add_box(bm, mask_layer, (sx, 0.0, 2.00), (0.26, 0.66, 4.00), mask=(0.0, 0.85, 0.0, 1.0))

    # Standardized modular plinth & top cornice across full 4.0m width for seamless snapping
    _add_box(bm, mask_layer, (0.0, 0.0, 0.17), (4.00, 0.72, 0.34), mask=(0.0, 0.90, 0.0, 1.0))
    _add_box(bm, mask_layer, (0.0, 0.0, 3.83), (4.00, 0.72, 0.34), mask=(0.0, 0.90, 0.0, 1.0))

    # Core wall slab (primary exact-HEX surface)
    _add_box(bm, mask_layer, (0.0, 0.0, 2.00), (3.48, WALL_DEPTH, 3.32), mask=(0.0, 0.0, 0.0, 1.0))

    # Architectural silhouette modifiers inside X in [-1.70, +1.70]
    if style == "botanical_trellis":
        for sx in (-1.05, 0.0, 1.05):
            _add_box(bm, mask_layer, (sx, 0.30, 2.00), (0.14, 0.10, 3.30), mask=(0.0, 0.75, 0.0, 1.0))
        _add_box(bm, mask_layer, (0.0, 0.31, 1.25), (3.44, 0.10, 0.14), mask=(0.0, 0.75, 0.0, 1.0))

    elif style == "stepped_temple":
        _add_box(bm, mask_layer, (0.0, 0.04, 0.56), (3.44, 0.66, 0.44), mask=(0.0, 0.60, 0.0, 1.0))
        _add_box(bm, mask_layer, (0.0, 0.04, 3.44), (3.44, 0.66, 0.44), mask=(0.0, 0.60, 0.0, 1.0))
        for sx in (-1.10, 1.10):
            _add_box(bm, mask_layer, (sx, 0.30, 2.00), (0.34, 0.14, 2.50), mask=(0.0, 0.45, 0.0, 1.0))

    elif style == "archway_niche":
        for sx in (-1.20, 1.20):
            _add_box(bm, mask_layer, (sx, 0.30, 1.85), (0.38, 0.14, 3.00), mask=(0.0, 0.70, 0.0, 1.0))
        for k in range(7):
            ang = math.pi * k / 6.0
            _add_box(bm, mask_layer, (1.10 * math.cos(ang), 0.31, 2.45 + 0.85 * math.sin(ang)), (0.34, 0.15, 0.22), rot_euler=(0, ang - math.pi * 0.5, 0), mask=(0.8, 0.4, 0.0, 1.0))

    elif style == "crystal_buttress":
        for sx in (-1.40, 1.40):
            _add_box(bm, mask_layer, (sx, 0.26, 1.50), (0.36, 0.28, 2.40), rot_euler=(0.10, 0, 0), mask=(0.2, 0.7, 0.2, 1.0))

    elif style == "industrial_bulkhead":
        for sx in (-1.15, 1.15):
            _add_box(bm, mask_layer, (sx, 0.30, 2.00), (0.28, 0.16, 3.32), mask=(0.3, 0.8, 0.0, 1.0))
        _add_box(bm, mask_layer, (0.0, 0.30, 2.00), (2.20, 0.08, 0.22), mask=(0.5, 0.5, 0.3, 1.0))

    elif style == "gothic_pointed":
        for sx in (-1.15, 0.0, 1.15):
            _add_box(bm, mask_layer, (sx, 0.30, 1.80), (0.18, 0.14, 2.90), mask=(0.0, 0.75, 0.0, 1.0))
        for side in (-1.0, 1.0):
            _add_box(bm, mask_layer, (side * 0.60, 0.31, 3.05), (1.35, 0.14, 0.18), rot_euler=(0, -side * 0.55, 0), mask=(0.8, 0.5, 0.1, 1.0))

    elif style == "torii_pavilion":
        _add_box(bm, mask_layer, (0.0, 0.32, 3.25), (3.50, 0.18, 0.20), mask=(1.0, 0.1, 0.0, 1.0))
        for sx in (-1.18, 1.18):
            _add_frustum(bm, mask_layer, (sx, 0.34, 0.34), (sx, 0.34, 3.66), 0.11, 0.09, segs=10, mask=(1.0, 0.1, 0.0, 1.0))

    elif style == "corridor_ribbed":
        for sx in (-1.20, -0.60, 0.0, 0.60, 1.20):
            _add_box(bm, mask_layer, (sx, 0.30, 2.00), (0.16, 0.14, 3.28), mask=(0.1, 0.75, 0.0, 1.0))

    elif style == "monolith_faceted":
        blocks = [
            (-0.95, 0.31, 1.05, 1.15, 0.14, 0.75),
            (0.65, 0.31, 1.15, 1.35, 0.16, 0.85),
            (-0.45, 0.31, 2.05, 1.40, 0.14, 0.82),
            (0.95, 0.31, 2.20, 1.05, 0.16, 0.90),
            (-0.85, 0.31, 3.00, 1.25, 0.15, 0.72),
            (0.55, 0.31, 3.08, 1.40, 0.14, 0.68),
        ]
        for bx, by, bz, bw, bd, bh in blocks:
            _add_box(bm, mask_layer, (bx, by, bz), (bw, bd, bh), mask=(0.0, 0.35, 0.0, 1.0))

    elif style == "battlement_crenelated":
        for sx in (-1.20, -0.40, 0.40, 1.20):
            _add_box(bm, mask_layer, (sx, 0.33, 3.45), (0.36, 0.18, 0.36), mask=(0.0, 0.75, 0.0, 1.0))
        _add_box(bm, mask_layer, (0.0, 0.29, 1.90), (0.28, 0.12, 1.20), mask=(0.2, 0.9, 0.0, 1.0))


# ---------------------------------------------------------------------------
# 3D Biome Decorations Dispatcher
# ---------------------------------------------------------------------------

def _apply_wall_decorations(bm, mask_layer, wall_spec):
    for deco in wall_spec.get("decorations", []):
        if deco in ("wooden_rail_trim", "rivet_trim_bars"):
            _add_box(bm, mask_layer, (0, 0.34, 1.10), (3.44, 0.09, 0.12), mask=(1.0, 0.1, 0.0, 1.0))
            _add_box(bm, mask_layer, (0, 0.34, 2.90), (3.44, 0.09, 0.12), mask=(1.0, 0.1, 0.0, 1.0))

        elif deco in ("flower_tufts", "firefly_orbs", "sprinkle_studs", "constellation_nodes", "moonlet_orbs"):
            glow = 1.0 if deco in ("firefly_orbs", "constellation_nodes") else 0.25
            pts = [(-1.3, 0.38, 0.8), (-0.6, 0.40, 2.5), (0.0, 0.42, 1.8), (0.7, 0.40, 2.7), (1.3, 0.38, 1.1), (-0.2, 0.38, 3.2)]
            for px, py, pz in pts:
                _add_icosphere(bm, mask_layer, (px, py, pz), 0.08 if deco != "moonlet_orbs" else 0.11, subdivisions=1, mask=(1.0, 0.0, glow, 1.0))

        elif deco in ("butterfly_relief", "leaf_clusters", "tropical_ferns", "sakura_blossoms", "maple_leaf_garland", "palm_frond_arch"):
            mask = (1.0, 0.0, 0.35, 1.0) if deco in ("butterfly_relief", "sakura_blossoms", "maple_leaf_garland") else (0.2, 0.9, 0.1, 1.0)
            for k in range(8):
                lx = -1.4 + k * 0.40
                lz = 2.8 + 0.4 * math.sin(k * 1.1) if deco != "tropical_ferns" else 0.55 + (k % 2) * 0.15
                _add_blade(bm, mask_layer, (lx, 0.38, lz), (0.35, 0.25, 0.3 * k), 0.38, 0.16, 0.025, mask=mask)

        elif deco in ("timber_buttresses", "bamboo_lattice", "hourglass_pillars", "toy_block_pilasters", "rebar_girders"):
            mask = (1.0, 0.2, 0.0, 1.0) if deco != "rebar_girders" else (0.85, 0.4, 0.0, 1.0)
            for sx in (-1.35, -0.45, 0.45, 1.35):
                _add_frustum(bm, mask_layer, (sx, 0.35, 0.34), (sx, 0.35, 3.66), 0.08, 0.07, segs=8, mask=mask)

        elif deco in ("gnarled_roots", "liana_vines", "sakura_branch_arch", "kraken_tentacles"):
            mask = (0.8, 0.4, 0.2, 1.0) if deco != "kraken_tentacles" else (0.9, 0.2, 0.6, 1.0)
            for side in (-1.0, 1.0):
                pts = [
                    (side * 1.55, 0.36, 0.38),
                    (side * 1.15, 0.46, 1.35),
                    (side * 0.65, 0.42, 2.55),
                    (side * 0.12, 0.38, 3.25),
                ]
                _add_tube_path(bm, mask_layer, pts, [0.09, 0.07, 0.05, 0.02], segs=8, mask=mask)

        elif deco in ("stepped_frieze", "rune_carvings", "tribal_totem_trim", "shoji_lattice"):
            for k in range(5):
                rx = -1.2 + k * 0.60
                _add_box(bm, mask_layer, (rx, 0.34, 3.35), (0.34, 0.08, 0.18), mask=(1.0, 0.1, 0.45, 1.0))
                _add_box(bm, mask_layer, (rx, 0.34, 0.72), (0.34, 0.08, 0.18), mask=(1.0, 0.1, 0.45, 1.0))

        elif deco in ("sun_disc_medallion", "shell_medallion", "clock_face_medallion", "eclipse_disc_crest"):
            z_c = 2.15 if deco != "eclipse_disc_crest" else 3.15
            _add_torus(bm, mask_layer, (0, 0.36, z_c), 0.44, 0.045, seg_u=28, seg_v=8, rot_euler=(math.pi * 0.5, 0, 0), mask=(1.0, 0.0, 0.9, 1.0))
            _add_frustum(bm, mask_layer, (0, 0.31, z_c), (0, 0.38, z_c), 0.38, 0.38, segs=20, mask=(0.2, 0.8, 0.4, 1.0))
            if deco == "clock_face_medallion":
                _add_box(bm, mask_layer, (0.05, 0.40, z_c + 0.10), (0.04, 0.03, 0.24), rot_euler=(0, 0.4, 0), mask=(1.0, 0.0, 0.9, 1.0))

        elif deco in ("sand_drift_plinth", "cloud_plinth", "floating_island_shelf"):
            mask = (0.3, 0.9, 0.1, 1.0) if deco != "cloud_plinth" else (0.9, 0.2, 0.3, 1.0)
            for k in range(7):
                px = -1.35 + k * 0.45
                _add_icosphere(bm, mask_layer, (px, 0.42, 0.36 + (k % 2) * 0.10), 0.24, subdivisions=1, scale=(1.3, 0.9, 0.65), mask=mask)

        elif deco in ("icicle_cornice", "iron_fence_spikes"):
            for k in range(9):
                sx = -1.40 + k * 0.35
                if deco == "icicle_cornice":
                    _add_crystal_shard(bm, mask_layer, (sx, 0.36, 3.66), (0.0, 0.05, -1.0), 0.42 + (k % 3) * 0.14, 0.065, sides=6, mask=(1.0, 0.1, 0.7, 1.0))
                else:
                    _add_crystal_shard(bm, mask_layer, (sx, 0.38, 0.34), (0.0, 0.0, 1.0), 0.62, 0.045, sides=4, mask=(1.0, 0.1, 0.2, 1.0))

        elif deco in ("ice_crystal_buttress", "obsidian_spires"):
            for side in (-1.0, 1.0):
                for idx in range(3):
                    _add_crystal_shard(
                        bm, mask_layer,
                        (side * (1.28 - idx * 0.16), 0.36, 0.36 + idx * 0.24),
                        (side * 0.22, 0.28, 0.92),
                        0.72 - idx * 0.12,
                        0.12 - idx * 0.02,
                        sides=6,
                        mask=(1.0, 0.1, 0.85, 1.0),
                    )

        elif deco in ("crystal_spires_top", "crown_crest_top", "gothic_spires", "flame_crests"):
            for k in range(5):
                sx = -1.10 + k * 0.55
                h = 0.62 if k == 2 else 0.42
                _add_crystal_shard(bm, mask_layer, (sx, 0.0, 3.98), (0.0, 0.05, 1.0), h, 0.11, sides=6, mask=(1.0, 0.0, 0.85, 1.0))

        elif deco in ("snowflake_crest", "star_prism", "arcane_diamond_crest"):
            _add_crystal_shard(bm, mask_layer, (0, 0.38, 2.20), (0, 0.15, 1.0), 0.42, 0.16, sides=4, mask=(1.0, 0.0, 1.0, 1.0))
            _add_crystal_shard(bm, mask_layer, (0, 0.38, 2.20), (0, 0.15, -1.0), 0.42, 0.16, sides=4, mask=(1.0, 0.0, 1.0, 1.0))

        elif deco in ("carved_mask_relief", "ammonite_spiral", "ankh_relief", "trident_relief", "nordic_shields"):
            if deco == "ankh_relief":
                _add_torus(bm, mask_layer, (0, 0.38, 2.45), 0.20, 0.045, seg_u=24, seg_v=8, rot_euler=(math.pi * 0.5, 0, 0), mask=(1.0, 0.0, 0.75, 1.0))
                _add_box(bm, mask_layer, (0, 0.38, 1.95), (0.10, 0.08, 0.62), mask=(1.0, 0.0, 0.75, 1.0))
                _add_box(bm, mask_layer, (0, 0.38, 2.12), (0.48, 0.08, 0.10), mask=(1.0, 0.0, 0.75, 1.0))
            elif deco == "trident_relief":
                _add_frustum(bm, mask_layer, (0, 0.38, 1.30), (0, 0.38, 2.95), 0.045, 0.04, segs=8, mask=(1.0, 0.0, 0.9, 1.0))
                _add_box(bm, mask_layer, (0, 0.38, 2.55), (0.60, 0.07, 0.08), mask=(1.0, 0.0, 0.9, 1.0))
                for sx in (-0.26, 0.0, 0.26):
                    _add_frustum(bm, mask_layer, (sx, 0.38, 2.55), (sx, 0.38, 3.15), 0.04, 0.005, segs=6, mask=(1.0, 0.0, 1.0, 1.0))
            else:
                for sx in (-0.80, 0.0, 0.80) if deco == "nordic_shields" else (0.0,):
                    _add_frustum(bm, mask_layer, (sx, 0.31, 2.05), (sx, 0.42, 2.05), 0.34, 0.32, segs=16, mask=(1.0, 0.1, 0.4, 1.0), smooth=False)

        elif deco in ("wing_relief_pair", "dragon_wing_relief"):
            for side in (-1.0, 1.0):
                for idx in range(5):
                    ang_z = (0.15 if side > 0 else math.pi - 0.15) - side * (0.12 * idx)
                    _add_blade(bm, mask_layer, (side * 0.45, 0.36, 2.45 - idx * 0.16), (0.15, -0.35 + idx * 0.12, ang_z), 0.92 - idx * 0.08, 0.22, 0.04, mask=(1.0, 0.0, 0.5, 1.0))

        elif deco in ("sky_halo_ring", "cosmic_orbital_rings"):
            _add_torus(bm, mask_layer, (0, 0.40, 2.15), 0.72, 0.036, seg_u=32, seg_v=8, rot_euler=(1.15, 0.25, 0.0), mask=(1.0, 0.0, 0.95, 1.0))
            if deco == "cosmic_orbital_rings":
                _add_torus(bm, mask_layer, (0, 0.40, 2.15), 0.58, 0.026, seg_u=32, seg_v=8, rot_euler=(1.85, -0.30, 0.2), mask=(1.0, 0.0, 0.95, 1.0))

        elif deco in ("magma_channel", "waterfall_ribs"):
            mask = (1.0, 0.0, 1.0, 1.0) if deco == "magma_channel" else (0.9, 0.2, 0.75, 1.0)
            for sx in (-0.55, 0.0, 0.55):
                pts = [(sx, 0.34, 3.55), (sx + 0.08, 0.38, 2.40), (sx - 0.08, 0.38, 1.25), (sx, 0.35, 0.36)]
                _add_tube_path(bm, mask_layer, pts, [0.06, 0.075, 0.075, 0.09], segs=8, mask=mask)

        elif deco in ("basalt_ledges", "megalith_slabs", "cottage_window_balcony"):
            for idx, (lx, lz, lw) in enumerate([(-0.85, 1.25, 1.05), (0.75, 2.05, 1.15), (0.0, 2.85, 1.25)]):
                _add_box(bm, mask_layer, (lx, 0.38, lz), (lw, 0.22, 0.16), mask=(0.8, 0.4, 0.3 if deco == "cottage_window_balcony" else 0.0, 1.0))

        elif deco in ("rune_arch_frame", "rainbow_arch_relief", "seashell_arch", "candy_cane_arch", "alien_rib_arches"):
            bands = 3 if deco == "rainbow_arch_relief" else 1
            for b in range(bands):
                rad = 1.12 + b * 0.12
                pts = [(rad * math.cos(math.pi * s / 14.0), 0.36, 1.60 + rad * math.sin(math.pi * s / 14.0)) for s in range(15)]
                _add_tube_path(bm, mask_layer, pts, [0.055] * 15, segs=8, mask=(1.0, 0.1, 0.8, 1.0))

        elif deco in ("toadstool_canopy", "mini_mushroom_clusters"):
            items = [(0.0, 0.42, 2.75, 0.42)] if deco == "toadstool_canopy" else [(-1.0, 0.42, 0.65, 0.22), (1.05, 0.42, 0.72, 0.24), (-0.75, 0.40, 1.65, 0.18)]
            for mx, my, mz, mr in items:
                _add_frustum(bm, mask_layer, (mx, my, mz - 0.32), (mx, my, mz), mr * 0.25, mr * 0.20, segs=10, mask=(0.2, 0.9, 0.2, 1.0))
                _add_frustum(bm, mask_layer, (mx, my, mz - 0.04), (mx, my, mz + mr * 0.45), mr, 0.02, segs=14, mask=(1.0, 0.0, 0.8, 1.0))

        elif deco in ("coral_branches", "swamp_reeds"):
            for k in range(6):
                sx = -1.25 + k * 0.50
                _add_tube_path(bm, mask_layer, [(sx, 0.36, 0.34), (sx + 0.08, 0.44, 0.95), (sx - 0.04, 0.42, 1.45)], [0.045, 0.032, 0.016], segs=7, mask=(1.0, 0.0, 0.65, 1.0))

        elif deco in ("pearl_clusters", "alien_pods"):
            for k in range(6):
                ang = k * 0.95
                _add_icosphere(bm, mask_layer, (-1.1 + k * 0.44, 0.38, 0.58 + 0.18 * math.sin(ang)), 0.10, subdivisions=1, mask=(1.0, 0.0, 0.8, 1.0))

        elif deco in ("fluted_columns", "obelisk_pilasters", "castle_turret_pilasters"):
            for sx in (-1.28, 1.28):
                r_top = 0.06 if deco == "obelisk_pilasters" else 0.14
                _add_frustum(bm, mask_layer, (sx, 0.36, 0.34), (sx, 0.36, 3.66), 0.16, r_top, segs=12, mask=(0.8, 0.4, 0.1, 1.0))

        elif deco in ("lantern_sconces", "holo_screen_panel"):
            for sx in (-1.12, 1.12):
                _add_box(bm, mask_layer, (sx, 0.40, 2.30), (0.24, 0.18, 0.36), mask=(1.0, 0.0, 1.0, 1.0))

        elif deco in ("neon_strip_bars", "energy_conduits", "containment_tubes", "brass_pipes"):
            glow = 1.0 if deco != "brass_pipes" else 0.15
            for sx in (-1.35, -0.70, 0.70, 1.35):
                _add_frustum(bm, mask_layer, (sx, 0.36, 0.40), (sx, 0.36, 3.60), 0.045, 0.045, segs=8, mask=(1.0, 0.0, glow, 1.0))

        elif deco in ("cyber_skyline_relief", "bookshelf_niches"):
            for k in range(6):
                sx = -1.25 + k * 0.50
                h = 0.90 + (k % 3) * 0.45
                _add_box(bm, mask_layer, (sx, 0.36, 0.34 + h * 0.5), (0.32, 0.18, h), mask=(1.0, 0.1, 0.75, 1.0))

        elif deco == "gear_cluster":
            _add_gear(bm, mask_layer, (-0.75, 0.38, 2.25), 0.42, 0.08, teeth=10, mask=(1.0, 0.0, 0.2, 1.0))
            _add_gear(bm, mask_layer, (0.65, 0.38, 1.75), 0.36, 0.08, teeth=8, mask=(1.0, 0.0, 0.2, 1.0))
            _add_gear(bm, mask_layer, (0.0, 0.40, 2.75), 0.28, 0.08, teeth=8, mask=(1.0, 0.0, 0.2, 1.0))

        elif deco in ("temple_pediment", "pagoda_eaves", "torii_crossbeams"):
            _add_box(bm, mask_layer, (0.0, 0.38, 3.55), (3.55, 0.26, 0.20), mask=(1.0, 0.1, 0.1, 1.0))
            _add_box(bm, mask_layer, (0.0, 0.36, 3.15), (3.20, 0.20, 0.14), mask=(1.0, 0.1, 0.1, 1.0))

        elif deco == "crenelations":
            for sx in (-1.35, -0.45, 0.45, 1.35):
                _add_box(bm, mask_layer, (sx, 0.0, 4.18), (0.52, 0.64, 0.36), mask=(0.0, 0.8, 0.0, 1.0))

        elif deco == "viking_horn_crest":
            for side in (-1.0, 1.0):
                pts = [(side * 0.35, 0.38, 3.15), (side * 0.72, 0.44, 3.35), (side * 0.85, 0.42, 3.72), (side * 0.65, 0.38, 3.95)]
                _add_tube_path(bm, mask_layer, pts, [0.09, 0.075, 0.045, 0.012], segs=8, mask=(1.0, 0.2, 0.1, 1.0))

        elif deco == "lollipop_posts":
            for sx in (-1.20, 1.20):
                _add_frustum(bm, mask_layer, (sx, 0.38, 0.36), (sx, 0.38, 2.15), 0.035, 0.035, segs=8, mask=(0.1, 0.9, 0.0, 1.0))
                _add_frustum(bm, mask_layer, (sx, 0.34, 2.35), (sx, 0.44, 2.35), 0.24, 0.24, segs=16, mask=(1.0, 0.0, 0.5, 1.0))

        elif deco == "crescent_moon_crest":
            pts = [(0.15, 0.42, 2.75), (0.38, 0.42, 3.00), (0.38, 0.42, 3.30), (0.12, 0.42, 3.55)]
            _add_tube_path(bm, mask_layer, pts, [0.02, 0.08, 0.08, 0.02], segs=8, mask=(1.0, 0.0, 1.0, 1.0))

        elif deco == "floating_books":
            for k in range(4):
                bx = -1.05 + k * 0.70
                _add_box(bm, mask_layer, (bx, 0.44, 1.85 + (k % 2) * 0.55), (0.30, 0.22, 0.07), rot_euler=(0.3, 0.2, k * 0.4), mask=(1.0, 0.1, 0.65, 1.0))


def build_wall_object(wall_spec):
    """Build one modular 4m x 4m watertight biome wall and Smart-UV unwrap it."""
    slug = wall_spec["slug"]
    mesh = bpy.data.meshes.new(f"{slug}_mesh")
    obj = bpy.data.objects.new(slug, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    mask_layer = bm.loops.layers.float_color.new("WallMasks")

    _build_modular_wall_frame(bm, mask_layer, wall_spec["style"])
    _apply_wall_decorations(bm, mask_layer, wall_spec)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
    return obj


def verify_blender_wall_mesh(obj):
    """Verify watertight manifold geometry, zero N-gons, UVs, and Roblox triangle budget."""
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
        raise RuntimeError(f"Wall mesh validation failed for {obj.name}: " + ", ".join(errors))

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
