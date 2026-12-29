"""Blender 4.2 procedural PBR shader builder & Cycles CPU texture baker for the 50 biome eggs."""

import os
import bpy


DEFAULT_TEX_SIZE = 512


def _find_socket(sockets, name, socket_type):
    for sock in sockets:
        if sock.name == name and sock.type == socket_type:
            return sock
    raise KeyError(f"Socket {name!r} ({socket_type}) not found")


def mix_color(nodes, links, fac_socket, color_a, color_b):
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


def mix_float(nodes, links, fac_socket, val_a, val_b):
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


def _rgba(rgb):
    return (rgb[0], rgb[1], rgb[2], 1.0)


def _build_pattern_factor(nodes, links, tex_coord, pattern):
    """Build procedural pattern factor socket driven by 3D Object coordinates."""
    if pattern in ("magma_cracks", "obsidian_fissures", "shadow_veins", "frost_veins"):
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 6.5 if pattern == "magma_cracks" else 8.5
        links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.14
        ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        return ramp.outputs["Color"], 6.0

    if pattern in ("polka_toadstool", "pastel_confetti", "lunar_craters", "bioluminescent"):
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 11.0 if pattern != "lunar_craters" else 6.0
        links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.30 if pattern != "bioluminescent" else 0.22
        ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        return ramp.outputs["Color"], 8.0

    if pattern in ("pharaoh_stripes", "peppermint_swirl", "canyon_strata", "rainbow_prism", "spiral_galaxy"):
        wave = nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL" if pattern in ("peppermint_swirl", "spiral_galaxy", "rainbow_prism") else "Z"
        wave.inputs["Scale"].default_value = 4.5 if pattern == "canyon_strata" else 3.2
        wave.inputs["Distortion"].default_value = 3.5 if pattern in ("spiral_galaxy", "canyon_strata") else 0.4
        wave.inputs["Detail"].default_value = 3.0
        links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
        return wave.outputs["Fac"], 5.0

    if pattern in ("cyber_circuit", "tech_panels", "steampunk_plates", "stone_bricks"):
        brick = nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 6.0
        brick.inputs["Mortar Size"].default_value = 0.04
        brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
        brick.inputs["Color2"].default_value = (0.65, 0.65, 0.65, 1.0)
        brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
        links.new(tex_coord.outputs["Object"], brick.inputs["Vector"])
        return brick.outputs["Fac"], 6.0

    if pattern == "dragon_scales":
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 14.0
        links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])
        return vor.outputs["Distance"], 14.0

    # Default organic/marble/nebula swirl noise
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55
    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    return noise.outputs["Fac"], 4.2


def build_egg_shader(mat, egg_spec):
    """Build procedural PBR material for an egg variety and return bake sockets."""
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    colors = egg_spec["colors"]
    pbr = egg_spec["pbr"]
    pattern = egg_spec["pattern"]

    tex_coord = nodes.new("ShaderNodeTexCoord")
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "EggMasks"

    sep_masks = nodes.new("ShaderNodeSeparateColor")
    sep_masks.mode = "RGB"
    links.new(attr.outputs["Color"], sep_masks.inputs["Color"])
    accent_mask = sep_masks.outputs["Red"]
    sec_mask = sep_masks.outputs["Green"]
    glow_mask = sep_masks.outputs["Blue"]

    pat_fac, bump_scale = _build_pattern_factor(nodes, links, tex_coord, pattern)

    # Primary <-> Secondary base pattern
    base_pattern = mix_color(nodes, links, pat_fac, _rgba(colors["primary"]), _rgba(colors["secondary"]))
    # Overlay secondary sculpture zone
    base_with_sec = mix_color(nodes, links, sec_mask, base_pattern, _rgba(colors["secondary"]))

    # Optional rainbow iridescent blend for prism/rainbow eggs
    if pattern == "rainbow_prism":
        rainbow = nodes.new("ShaderNodeValToRGB")
        rainbow.color_ramp.elements[0].position = 0.15
        rainbow.color_ramp.elements[0].color = (0.18, 0.85, 1.0, 1.0)
        e_mid = rainbow.color_ramp.elements.new(0.50)
        e_mid.color = (0.98, 0.36, 0.85, 1.0)
        rainbow.color_ramp.elements[2].position = 0.85
        rainbow.color_ramp.elements[2].color = (1.0, 0.88, 0.28, 1.0)
        links.new(pat_fac, rainbow.inputs["Fac"])
        base_with_sec = mix_color(nodes, links, pat_fac, base_with_sec, rainbow.outputs["Color"])

    # Overlay accent / attachment color
    base_color_socket = mix_color(nodes, links, accent_mask, base_with_sec, _rgba(colors["accent"]))

    # Metallic & Roughness
    metallic_socket = mix_float(nodes, links, accent_mask, pbr["metallic"], pbr["accent_metallic"])
    rough_noise = nodes.new("ShaderNodeTexNoise")
    rough_noise.inputs["Scale"].default_value = 16.0
    rough_noise.inputs["Detail"].default_value = 3.0
    links.new(tex_coord.outputs["Object"], rough_noise.inputs["Vector"])

    base_rough = mix_float(nodes, links, rough_noise.outputs["Fac"], max(0.04, pbr["roughness"] - 0.06), min(0.96, pbr["roughness"] + 0.06))
    roughness_socket = mix_float(nodes, links, accent_mask, base_rough, pbr["accent_roughness"])

    # Emissive color masked by procedural glow + attachment glow
    emissive_mask = glow_mask
    if pattern in ("magma_cracks", "obsidian_fissures", "shadow_veins", "cyber_circuit", "bioluminescent", "spiral_galaxy", "origin_radiance"):
        emissive_mask = mix_float(nodes, links, pat_fac, glow_mask, 1.0)

    emissive_socket = mix_color(nodes, links, emissive_mask, (0.0, 0.0, 0.0, 1.0), _rgba(colors["emissive"]))

    # Ambient Occlusion (R channel of ORM)
    ao_node = nodes.new("ShaderNodeAmbientOcclusion")
    ao_node.samples = 4
    ao_node.only_local = True
    ao_node.inputs["Distance"].default_value = 0.12

    comb_orm = nodes.new("ShaderNodeCombineColor")
    comb_orm.mode = "RGB"
    links.new(ao_node.outputs["AO"], comb_orm.inputs["Red"])
    links.new(roughness_socket, comb_orm.inputs["Green"])
    links.new(metallic_socket, comb_orm.inputs["Blue"])

    # Micro-detail normal bump
    bump_noise = nodes.new("ShaderNodeTexNoise")
    bump_noise.inputs["Scale"].default_value = bump_scale * 2.5
    bump_noise.inputs["Detail"].default_value = 4.0
    links.new(tex_coord.outputs["Object"], bump_noise.inputs["Vector"])

    bump_h = mix_float(nodes, links, accent_mask, pat_fac, bump_noise.outputs["Fac"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.015
    links.new(bump_h, bump.inputs["Height"])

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
        "emissive": emissive_socket,
    }


def bake_and_apply_pbr_textures(obj, mat, egg_spec, tex_dir, tex_size=DEFAULT_TEX_SIZE):
    """Bake BaseColor, ORM, Normal, and Emissive PNGs and rewire a clean glTF/Roblox PBR shader."""
    os.makedirs(tex_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 10
    scene.render.bake.margin_type = "EXTEND"
    scene.render.bake.use_clear = True

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    graph = build_egg_shader(mat, egg_spec)
    nodes = graph["nodes"]
    links = graph["links"]
    out = graph["output"]
    emit = graph["emit"]
    principled = graph["principled"]

    bake_tex = nodes.new("ShaderNodeTexImage")
    bake_tex.select = True
    nodes.active = bake_tex

    def bake_pass(img_name, filename, colorspace, source_socket, bake_type, samples):
        img = bpy.data.images.new(img_name, width=tex_size, height=tex_size, alpha=False)
        img.colorspace_settings.name = colorspace
        bake_tex.image = img
        if source_socket is not None:
            links.new(source_socket, emit.inputs["Color"])
            links.new(emit.outputs["Emission"], out.inputs["Surface"])
        else:
            links.new(principled.outputs["BSDF"], out.inputs["Surface"])
        scene.cycles.samples = samples
        bpy.ops.object.bake(type=bake_type)
        out_path = os.path.join(tex_dir, filename)
        img.filepath_raw = out_path
        img.file_format = "PNG"
        img.save()
        img.pack()
        return img, out_path

    base_img, base_path = bake_pass("base_color", "base_color.png", "sRGB", graph["base_color"], "EMIT", 1)
    orm_img, orm_path = bake_pass("orm", "orm.png", "Non-Color", graph["orm"], "EMIT", 4)

    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.normal_r = "POS_X"
    scene.render.bake.normal_g = "POS_Y"
    scene.render.bake.normal_b = "POS_Z"
    norm_img, norm_path = bake_pass("normal", "normal.png", "Non-Color", None, "NORMAL", 2)

    emissive_strength = float(egg_spec["pbr"].get("emissive_strength", 0.0))
    emissive_img = None
    emissive_path = None
    if emissive_strength > 0.05:
        emissive_img, emissive_path = bake_pass("emissive", "emissive.png", "sRGB", graph["emissive"], "EMIT", 1)

    # Clean baked glTF/Roblox shader
    nodes.clear()
    out_node = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    t_base = nodes.new("ShaderNodeTexImage")
    t_base.image = base_img
    links.new(t_base.outputs["Color"], bsdf.inputs["Base Color"])

    t_orm = nodes.new("ShaderNodeTexImage")
    t_orm.image = orm_img
    sep = nodes.new("ShaderNodeSeparateColor")
    sep.mode = "RGB"
    links.new(t_orm.outputs["Color"], sep.inputs["Color"])
    links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    t_norm = nodes.new("ShaderNodeTexImage")
    t_norm.image = norm_img
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.space = "TANGENT"
    nmap.inputs["Strength"].default_value = 1.0
    links.new(t_norm.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_img is not None:
        t_emit = nodes.new("ShaderNodeTexImage")
        t_emit.image = emissive_img
        links.new(t_emit.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

    saved = {
        "base_color": base_path,
        "orm": orm_path,
        "normal": norm_path,
    }
    if emissive_path:
        saved["emissive"] = emissive_path
    return saved
