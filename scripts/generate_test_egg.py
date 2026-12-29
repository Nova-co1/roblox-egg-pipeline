"""Generate one premium Roblox-ready test egg (.glb) using headless Blender Python.

Run with:
    blender --background -noaudio --python scripts/generate_test_egg.py -- --output-dir output/test_egg
"""

import argparse
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector


ROBLOX_MAX_TRIS = 20000
TEX_SIZE = 1024


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Generate one test egg GLB for Roblox.")
    parser.add_argument(
        "--output-dir",
        default="output/test_egg",
        help="Directory to write the exported GLB and manifest.",
    )
    parser.add_argument(
        "--name",
        default="celestial_royal_egg",
        help="Base filename (without extension) for the exported asset.",
    )
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def evaluate_egg_surface(t, theta, height=1.0, max_radius=0.36):
    """Evaluate ovoid radius and procedural relief masks at normalized height t in [0, 1]."""
    u = 2.0 * t - 1.0
    base_r = max_radius * math.sqrt(max(0.0, 1.0 - u * u)) * (1.0 - 0.24 * u)

    # Smooth envelope so poles remain cleanly closed and manifold
    pole_fade = math.sin(math.pi * t) ** 1.6

    # Equatorial royal crown band with 12 scalloped arches
    crown_wave = 0.025 * math.cos(12.0 * theta)
    crown_dist = abs(t - 0.47 - crown_wave)
    crown_mask = 1.0 - smoothstep(0.032, 0.068, crown_dist)

    # Secondary inner bevel ridge inside the crown band
    crown_rim_mask = math.exp(-((crown_dist - 0.036) / 0.011) ** 2)

    # 12 helical flutes in upper and lower shell regions
    flute_zone = smoothstep(0.10, 0.24, t) * (1.0 - smoothstep(0.76, 0.90, t))
    flute_raw = 0.5 + 0.5 * math.cos(12.0 * (theta + 2.1 * t))
    flute_displacement = 0.0085 * flute_zone * (1.0 - 0.85 * crown_mask) * (flute_raw ** 1.5)
    flute_mask = flute_zone * (1.0 - crown_mask) * (flute_raw ** 4.0)

    # Upper royal collar / finial ring near top taper
    collar_mask = math.exp(-((t - 0.84) / 0.024) ** 2)
    collar_disp = 0.014 * collar_mask

    # Lower pedestal ring near base
    base_ring_mask = math.exp(-((t - 0.14) / 0.022) ** 2)
    base_ring_disp = 0.010 * base_ring_mask

    crown_disp = 0.018 * crown_mask + 0.007 * crown_rim_mask
    r = base_r + pole_fade * (crown_disp + flute_displacement + collar_disp + base_ring_disp)

    gold_mask = max(
        smoothstep(0.35, 0.72, crown_mask),
        smoothstep(0.45, 0.82, collar_mask),
        smoothstep(0.45, 0.82, base_ring_mask),
        0.75 * smoothstep(0.65, 0.95, flute_mask),
    )
    rib_mask = max(crown_rim_mask, flute_mask)
    return r, t * height, (gold_mask, rib_mask, crown_mask)


def create_egg_mesh(name="CelestialRoyalEgg", n_lon=64, n_lat=48, height=1.0, max_radius=0.36):
    """Build a watertight manifold egg mesh with clean non-overlapping UVs and relief masks."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    bottom_pole = bm.verts.new((0.0, 0.0, 0.0))
    rings = []
    vert_masks = [(0.0, 0.0, 0.0)]  # index 0 = bottom_pole

    for i in range(1, n_lat):
        t = i / n_lat
        ring = []
        for j in range(n_lon):
            theta = (2.0 * math.pi * j) / n_lon
            r, z, masks = evaluate_egg_surface(t, theta, height=height, max_radius=max_radius)
            x = r * math.cos(theta)
            y = r * math.sin(theta)
            ring.append(bm.verts.new((x, y, z)))
            vert_masks.append(masks)
        rings.append(ring)

    top_pole = bm.verts.new((0.0, 0.0, height))
    vert_masks.append((0.0, 0.0, 0.0))

    # Map UVs inside [0.02, 0.98] to preserve clean padding for bake margins
    def map_uv(u_norm, v_norm):
        return (0.02 + 0.96 * u_norm, 0.02 + 0.96 * v_norm)

    # Bottom cap triangle fan
    first_ring = rings[0]
    v_ring1 = 1.0 / n_lat
    for j in range(n_lon):
        j_next = (j + 1) % n_lon
        face = bm.faces.new((bottom_pole, first_ring[j_next], first_ring[j]))
        face.smooth = True
        u0 = j / n_lon
        u1 = (j + 1) / n_lon
        uvs = [map_uv(0.5 * (u0 + u1), 0.0), map_uv(u1, v_ring1), map_uv(u0, v_ring1)]
        for loop, uv in zip(face.loops, uvs):
            loop[uv_layer].uv = uv

    # Middle quad strips
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        v0 = (i + 1) / n_lat
        v1 = (i + 2) / n_lat
        for j in range(n_lon):
            j_next = (j + 1) % n_lon
            face = bm.faces.new((r0[j], r0[j_next], r1[j_next], r1[j]))
            face.smooth = True
            u0 = j / n_lon
            u1 = (j + 1) / n_lon
            uvs = [map_uv(u0, v0), map_uv(u1, v0), map_uv(u1, v1), map_uv(u0, v1)]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    # Top cap triangle fan
    last_ring = rings[-1]
    v_last = (n_lat - 1) / n_lat
    for j in range(n_lon):
        j_next = (j + 1) % n_lon
        face = bm.faces.new((last_ring[j], last_ring[j_next], top_pole))
        face.smooth = True
        u0 = j / n_lon
        u1 = (j + 1) / n_lon
        uvs = [map_uv(u0, v_last), map_uv(u1, v_last), map_uv(0.5 * (u0 + u1), 1.0)]
        for loop, uv in zip(face.loops, uvs):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Store procedural relief masks as a temporary corner color attribute for shading
    mask_attr = mesh.color_attributes.new(name="EggMasks", type="FLOAT_COLOR", domain="CORNER")
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            vert_idx = mesh.loops[loop_idx].vertex_index
            g_mask, r_mask, c_mask = vert_masks[vert_idx]
            mask_attr.data[loop_idx].color = (g_mask, r_mask, c_mask, 1.0)

    mesh.update()
    return obj


def _find_socket(sockets, name, socket_type):
    for sock in sockets:
        if sock.name == name and sock.type == socket_type:
            return sock
    raise KeyError(f"Socket {name!r} ({socket_type}) not found")


def new_mix_color(nodes, links, fac_socket, color_a, color_b):
    node = nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    node.clamp_factor = True
    fac_in = _find_socket(node.inputs, "Factor", "VALUE")
    a_in = _find_socket(node.inputs, "A", "RGBA")
    b_in = _find_socket(node.inputs, "B", "RGBA")
    res_out = _find_socket(node.outputs, "Result", "RGBA")

    if fac_socket is not None:
        links.new(fac_socket, fac_in)
    if isinstance(color_a, tuple):
        a_in.default_value = color_a
    else:
        links.new(color_a, a_in)
    if isinstance(color_b, tuple):
        b_in.default_value = color_b
    else:
        links.new(color_b, b_in)
    return res_out


def new_mix_float(nodes, links, fac_socket, val_a, val_b):
    node = nodes.new("ShaderNodeMix")
    node.data_type = "FLOAT"
    node.clamp_factor = True
    fac_in = _find_socket(node.inputs, "Factor", "VALUE")
    a_in = _find_socket(node.inputs, "A", "VALUE")
    b_in = _find_socket(node.inputs, "B", "VALUE")
    res_out = _find_socket(node.outputs, "Result", "VALUE")

    if fac_socket is not None:
        links.new(fac_socket, fac_in)
    if isinstance(val_a, (int, float)):
        a_in.default_value = float(val_a)
    else:
        links.new(val_a, a_in)
    if isinstance(val_b, (int, float)):
        b_in.default_value = float(val_b)
    else:
        links.new(val_b, b_in)
    return res_out


def build_procedural_shader(mat):
    """Build procedural Royal Celestial Egg PBR graph and return bake-ready output sockets."""
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    tex_coord = nodes.new("ShaderNodeTexCoord")
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "EggMasks"

    sep_masks = nodes.new("ShaderNodeSeparateColor")
    sep_masks.mode = "RGB"
    links.new(attr.outputs["Color"], sep_masks.inputs["Color"])
    gold_mask = sep_masks.outputs["Red"]
    rib_mask = sep_masks.outputs["Green"]

    # Enamel swirl noise (3D Object coordinates -> 100% seamless across UV borders)
    swirl_noise = nodes.new("ShaderNodeTexNoise")
    swirl_noise.inputs["Scale"].default_value = 3.2
    swirl_noise.inputs["Detail"].default_value = 5.0
    swirl_noise.inputs["Roughness"].default_value = 0.55
    links.new(tex_coord.outputs["Object"], swirl_noise.inputs["Vector"])

    enamel_ramp = nodes.new("ShaderNodeValToRGB")
    enamel_ramp.color_ramp.elements[0].position = 0.30
    enamel_ramp.color_ramp.elements[0].color = (0.024, 0.055, 0.24, 1.0)  # Deep royal sapphire
    enamel_ramp.color_ramp.elements[1].position = 0.72
    enamel_ramp.color_ramp.elements[1].color = (0.065, 0.19, 0.52, 1.0)   # Luminous cobalt
    links.new(swirl_noise.outputs["Fac"], enamel_ramp.inputs["Fac"])

    # Celestial star-fleck sparkles via Voronoi F1
    star_voronoi = nodes.new("ShaderNodeTexVoronoi")
    star_voronoi.feature = "F1"
    star_voronoi.inputs["Scale"].default_value = 28.0
    links.new(tex_coord.outputs["Object"], star_voronoi.inputs["Vector"])

    star_ramp = nodes.new("ShaderNodeValToRGB")
    star_ramp.color_ramp.elements[0].position = 0.0
    star_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    star_ramp.color_ramp.elements[1].position = 0.13
    star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(star_voronoi.outputs["Distance"], star_ramp.inputs["Fac"])

    # Blend star flecks onto enamel base
    enamel_with_stars = new_mix_color(
        nodes,
        links,
        star_ramp.outputs["Color"],
        enamel_ramp.outputs["Color"],
        (1.0, 0.86, 0.45, 1.0),
    )

    # Brushed 24k gold variation
    gold_noise = nodes.new("ShaderNodeTexNoise")
    gold_noise.inputs["Scale"].default_value = 18.0
    gold_noise.inputs["Detail"].default_value = 4.0
    links.new(tex_coord.outputs["Object"], gold_noise.inputs["Vector"])

    gold_ramp = nodes.new("ShaderNodeValToRGB")
    gold_ramp.color_ramp.elements[0].position = 0.25
    gold_ramp.color_ramp.elements[0].color = (0.78, 0.53, 0.12, 1.0)
    gold_ramp.color_ramp.elements[1].position = 0.78
    gold_ramp.color_ramp.elements[1].color = (1.0, 0.79, 0.30, 1.0)
    links.new(gold_noise.outputs["Fac"], gold_ramp.inputs["Fac"])

    # Combine enamel + gold crown/ribs
    base_color_socket = new_mix_color(
        nodes,
        links,
        gold_mask,
        enamel_with_stars,
        gold_ramp.outputs["Color"],
    )

    # Metallic: 0.04 on enamel (1.0 on star flecks), 0.94 on gold trim
    enamel_metallic = new_mix_float(nodes, links, star_ramp.outputs["Color"], 0.04, 0.88)
    metallic_socket = new_mix_float(nodes, links, gold_mask, enamel_metallic, 0.94)

    # Roughness: glossy 0.16 enamel, 0.26 brushed gold modulated slightly by noise
    gold_rough = new_mix_float(nodes, links, gold_noise.outputs["Fac"], 0.20, 0.33)
    roughness_socket = new_mix_float(nodes, links, gold_mask, 0.16, gold_rough)

    # Ambient Occlusion for crevice depth (R channel of ORM)
    ao_node = nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 8
    ao_node.only_local = True
    ao_node.inputs["Distance"].default_value = 0.12

    # Micro-engraved normal detail
    micro_wave = nodes.new("ShaderNodeTexWave")
    micro_wave.wave_type = "BANDS"
    micro_wave.bands_direction = "Z"
    micro_wave.inputs["Scale"].default_value = 22.0
    micro_wave.inputs["Distortion"].default_value = 1.4
    micro_wave.inputs["Detail"].default_value = 3.0
    links.new(tex_coord.outputs["Object"], micro_wave.inputs["Vector"])

    bump_height = new_mix_float(nodes, links, gold_mask, 0.0, micro_wave.outputs["Fac"])
    bump_rib = new_mix_float(nodes, links, rib_mask, bump_height, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.015
    links.new(bump_rib, bump.inputs["Height"])

    # Combine ORM (R = AO, G = Roughness, B = Metallic)
    comb_orm = nodes.new("ShaderNodeCombineColor")
    comb_orm.mode = "RGB"
    links.new(ao_node.outputs["AO"], comb_orm.inputs["Red"])
    links.new(roughness_socket, comb_orm.inputs["Green"])
    links.new(metallic_socket, comb_orm.inputs["Blue"])

    principled = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(base_color_socket, principled.inputs["Base Color"])
    links.new(metallic_socket, principled.inputs["Metallic"])
    links.new(roughness_socket, principled.inputs["Roughness"])
    links.new(bump.outputs["Normal"], principled.inputs["Normal"])

    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    out = nodes.new("ShaderNodeOutputMaterial")
    links.new(principled.outputs["BSDF"], out.inputs["Surface"])

    return {
        "nodes": nodes,
        "links": links,
        "output": out,
        "principled": principled,
        "emit": emit,
        "base_color": base_color_socket,
        "orm": comb_orm.outputs["Color"],
    }


def bake_pbr_textures(obj, mat, bake_dir):
    """Bake BaseColor, ORM (AO/Roughness/Metallic), and Tangent Normal maps via Cycles CPU."""
    os.makedirs(bake_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 16
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = True

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    graph = build_procedural_shader(mat)
    nodes = graph["nodes"]
    links = graph["links"]
    out = graph["output"]
    emit = graph["emit"]
    principled = graph["principled"]

    bake_tex = nodes.new("ShaderNodeTexImage")
    bake_tex.select = True
    nodes.active = bake_tex

    def create_image(img_name, colorspace):
        img = bpy.data.images.new(img_name, width=TEX_SIZE, height=TEX_SIZE, alpha=False)
        img.colorspace_settings.name = colorspace
        return img

    def save_and_pack(img, filename):
        path = os.path.join(bake_dir, filename)
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        img.pack()
        return img

    # 1. Bake Base Color via Emission (exact PBR albedo, works for metallic & non-metallic)
    base_img = create_image("egg_base_color", "sRGB")
    bake_tex.image = base_img
    links.new(graph["base_color"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    scene.cycles.samples = 1
    bpy.ops.object.bake(type="EMIT")
    save_and_pack(base_img, "egg_base_color.png")

    # 2. Bake ORM (R=AO, G=Roughness, B=Metallic) via Emission
    orm_img = create_image("egg_orm", "Non-Color")
    bake_tex.image = orm_img
    links.new(graph["orm"], emit.inputs["Color"])
    links.new(emit.outputs["Emission"], out.inputs["Surface"])
    scene.cycles.samples = 8
    bpy.ops.object.bake(type="EMIT")
    save_and_pack(orm_img, "egg_orm.png")

    # 3. Bake Tangent Space Normal Map
    normal_img = create_image("egg_normal", "Non-Color")
    bake_tex.image = normal_img
    links.new(principled.outputs["BSDF"], out.inputs["Surface"])
    scene.cycles.samples = 4
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.normal_r = "POS_X"
    scene.render.bake.normal_g = "POS_Y"
    scene.render.bake.normal_b = "POS_Z"
    bpy.ops.object.bake(type="NORMAL")
    save_and_pack(normal_img, "egg_normal.png")

    # Replace shader with clean baked glTF/Roblox PBR graph
    nodes.clear()
    out_node = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    tex_base = nodes.new("ShaderNodeTexImage")
    tex_base.image = base_img
    links.new(tex_base.outputs["Color"], bsdf.inputs["Base Color"])

    tex_orm = nodes.new("ShaderNodeTexImage")
    tex_orm.image = orm_img
    sep_orm = nodes.new("ShaderNodeSeparateColor")
    sep_orm.mode = "RGB"
    links.new(tex_orm.outputs["Color"], sep_orm.inputs["Color"])
    links.new(sep_orm.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(sep_orm.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_norm = nodes.new("ShaderNodeTexImage")
    tex_norm.image = normal_img
    norm_map = nodes.new("ShaderNodeNormalMap")
    norm_map.space = "TANGENT"
    norm_map.inputs["Strength"].default_value = 1.0
    links.new(tex_norm.outputs["Color"], norm_map.inputs["Color"])
    links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])


def verify_blender_mesh(obj):
    """Verify Roblox-compatible topology, transforms, UVs, and triangle budget inside Blender."""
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
        errors.append(f"Found {non_manifold_edges} non-manifold edges")
    if boundary_edges > 0:
        errors.append(f"Found {boundary_edges} boundary edges (mesh not watertight)")
    if loose_verts > 0:
        errors.append(f"Found {loose_verts} loose vertices")
    if ngons > 0:
        errors.append(f"Found {ngons} N-gons (>4 verts)")
    if zero_area_faces > 0:
        errors.append(f"Found {zero_area_faces} zero-area faces")
    if tri_count == 0 or tri_count > ROBLOX_MAX_TRIS:
        errors.append(f"Triangle count {tri_count} outside valid range 1..{ROBLOX_MAX_TRIS}")
    if uv_count == 0:
        errors.append("Missing UV layer")
    if tuple(round(v, 5) for v in obj.location) != (0.0, 0.0, 0.0):
        errors.append(f"Object location not zeroed: {tuple(obj.location)}")
    if tuple(round(v, 5) for v in obj.scale) != (1.0, 1.0, 1.0):
        errors.append(f"Object scale not unit (1,1,1): {tuple(obj.scale)}")

    if errors:
        raise RuntimeError("Blender mesh verification failed:\n  - " + "\n  - ".join(errors))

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


def export_glb(obj, glb_path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
    )


def main():
    args = parse_args()
    out_dir = os.path.abspath(args.output_dir)
    bake_dir = os.path.join(out_dir, "_baked_textures")
    os.makedirs(out_dir, exist_ok=True)

    clear_scene()
    obj = create_egg_mesh()

    mat = bpy.data.materials.new(name="CelestialRoyalEggMat")
    obj.data.materials.append(mat)

    bake_pbr_textures(obj, mat, bake_dir)

    # Remove temporary procedural mask attribute before GLB export
    temp_attr = obj.data.color_attributes.get("EggMasks")
    if temp_attr is not None:
        obj.data.color_attributes.remove(temp_attr)

    mesh_stats = verify_blender_mesh(obj)

    glb_path = os.path.join(out_dir, f"{args.name}.glb")
    export_glb(obj, glb_path)

    manifest = {
        "asset_name": args.name,
        "blender_version": bpy.app.version_string,
        "glb_file": os.path.basename(glb_path),
        "glb_size_bytes": os.path.getsize(glb_path),
        "texture_resolution": TEX_SIZE,
        "roblox_compatible": True,
        "mesh_stats": mesh_stats,
    }
    manifest_path = os.path.join(out_dir, f"{args.name}.manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print("Generated test egg successfully:")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
