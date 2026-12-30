"""Fast vectorized NumPy PBR texture synthesizer + Blender Principled BSDF material builder.

Generates 6 dedicated PBR maps per pet (base_color.png, normal.png, roughness.png,
metallic.png, ao.png, emissive.png) mapped cleanly across 6 semantic UV zones:
  Zone Primary   : u in [0.02, 0.48], v in [0.52, 0.98] (fur / scales / feathers / chitin / stone / crystal)
  Zone Secondary : u in [0.52, 0.98], v in [0.52, 0.98] (belly / spots / mane / soft undercoat)
  Zone Accent    : u in [0.02, 0.48], v in [0.27, 0.48] (armor / horns / blades / shell / trim)
  Zone Emissive  : u in [0.52, 0.98], v in [0.27, 0.48] (magic core / runes / glowing gems / plasma)
  Zone Eye       : u in [0.02, 0.48], v in [0.02, 0.23] (iris + pupil + highlight catchlights)
  Zone Mouth     : u in [0.52, 0.98], v in [0.02, 0.23] (oral dark + ivory fangs / claws)

Note: PNG (u, v) convention has v=0 at bottom in Blender UVs and row=0 at top in image arrays.
"""

import os
import struct
import zlib
import numpy as np
import bpy


UV_ZONES = {
    "primary": (0.04, 0.46, 0.54, 0.96),
    "secondary": (0.54, 0.96, 0.54, 0.96),
    "accent": (0.04, 0.46, 0.28, 0.47),
    "emissive": (0.54, 0.96, 0.28, 0.47),
    "eye": (0.04, 0.46, 0.03, 0.22),
    "mouth": (0.54, 0.96, 0.03, 0.22),
}


def _write_png_rgb(path, arr_uint8):
    """Write an (H, W, 3) uint8 numpy array to a compressed PNG without external deps."""
    h, w, c = arr_uint8.shape
    assert c == 3
    raw_rows = b"".join(b"\x00" + arr_uint8[y].tobytes() for y in range(h))
    compressed = zlib.compress(raw_rows, level=6)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def _linear_to_srgb_u8(arr):
    arr = np.clip(arr, 0.0, 1.0)
    srgb = np.where(arr <= 0.0031308, arr * 12.92, 1.055 * np.power(arr, 1.0 / 2.4) - 0.055)
    return np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)


def _to_u8(arr):
    return np.clip(np.round(arr * 255.0), 0, 255).astype(np.uint8)


def _surface_pattern(uu, vv, surface_type, seed):
    rng = (seed % 97) * 0.13
    if surface_type == "fur":
        h = 0.5 + 0.30 * np.sin(uu * 90.0 + np.sin(vv * 22.0 + rng) * 2.5) + 0.20 * np.cos(vv * 48.0 + uu * 12.0)
        return np.clip(h, 0.0, 1.0)
    if surface_type == "scales":
        gx = np.abs(np.sin((uu + 0.05 * np.floor(vv * 16.0)) * 50.0 + rng))
        gy = np.abs(np.sin(vv * 50.0))
        return np.clip(gx * gy * 1.15, 0.0, 1.0)
    if surface_type == "feathers":
        vane = np.abs(np.sin((uu * 42.0) + np.abs(vv - 0.75) * 18.0 + rng))
        barb = 0.5 + 0.5 * np.sin(vv * 75.0)
        return np.clip(0.65 * vane + 0.35 * barb, 0.0, 1.0)
    if surface_type == "crystal":
        facet = np.abs(np.sin(uu * 18.0 + vv * 14.0 + rng) * np.cos(uu * 11.0 - vv * 19.0))
        return np.clip(facet * 1.25, 0.0, 1.0)
    if surface_type in ("metal_armor", "chitin"):
        panel = ((np.sin(uu * 24.0 + rng) > 0.78) | (np.sin(vv * 24.0) > 0.80)).astype(np.float32)
        brushed = 0.5 + 0.15 * np.sin(uu * 140.0)
        return np.clip(brushed - 0.40 * panel, 0.0, 1.0)
    if surface_type == "stone":
        cracks = np.abs(np.sin(uu * 20.0 + np.sin(vv * 16.0 + rng) * 2.0) * np.cos(vv * 22.0 + rng))
        return np.clip(0.35 + 0.65 * cracks, 0.0, 1.0)
    if surface_type == "cosmic":
        swirl = 0.5 + 0.5 * np.sin(uu * 16.0 + vv * 18.0 + 2.0 * np.sin(uu * 9.0 - vv * 7.0 + rng))
        stars = (np.sin(uu * 197.0 + rng) * np.cos(vv * 211.0) > 0.94).astype(np.float32)
        return np.clip(swirl * 0.75 + stars * 0.65, 0.0, 1.0)
    # slime / organic_skin
    soft = 0.5 + 0.25 * np.sin(uu * 14.0 + rng) * np.cos(vv * 14.0)
    return np.clip(soft, 0.0, 1.0)


def generate_pet_textures(pet_spec, out_root):
    """Synthesize and save 6 PBR PNG maps for pet_spec into textures/<pet_id>/."""
    slug = pet_spec["slug"]
    tex_dir = os.path.join(out_root, "textures", slug)
    os.makedirs(tex_dir, exist_ok=True)

    N = int(pet_spec.get("tex_size", 512))
    seed = int(pet_spec.get("seed", 1))
    surface = pet_spec.get("surface_type", "fur")
    eye_style = pet_spec["features"].get("eye", "cute_sparkle")
    variant = pet_spec.get("special_variant", "Normal")

    cols = pet_spec["colors_linear"]
    p_col = np.array(cols["primary"], dtype=np.float32)
    s_col = np.array(cols["secondary"], dtype=np.float32)
    a_col = np.array(cols["accent"], dtype=np.float32)
    e_col = np.array(cols["emissive"], dtype=np.float32)

    # Variant material enrichment (Golden/Rainbow/Dark/Radiant/Ancient)
    if variant == "Golden":
        a_col = np.array([0.96, 0.76, 0.20], dtype=np.float32)
    elif variant == "Dark":
        p_col = p_col * 0.35 + np.array([0.04, 0.02, 0.08], dtype=np.float32)
    elif variant == "Radiant":
        e_col = np.clip(e_col * 1.25 + 0.15, 0.0, 1.0)

    # Build image grid matching Blender UVs (row 0 = v=1.0, row N-1 = v=0.0)
    u_1d = (np.arange(N, dtype=np.float32) + 0.5) / N
    v_1d = 1.0 - (np.arange(N, dtype=np.float32) + 0.5) / N
    uu, vv = np.meshgrid(u_1d, v_1d)

    base = np.zeros((N, N, 3), dtype=np.float32)
    height = np.full((N, N), 0.5, dtype=np.float32)
    rough = np.full((N, N), float(pet_spec["pbr"]["roughness"]), dtype=np.float32)
    metal = np.full((N, N), float(pet_spec["pbr"]["metallic"]), dtype=np.float32)
    ao = np.ones((N, N), dtype=np.float32)
    emis = np.zeros((N, N, 3), dtype=np.float32)

    pat = _surface_pattern(uu, vv, surface, seed)

    # Default roughness per organic/hard surface
    surf_rough_map = {
        "fur": 0.84, "feathers": 0.72, "organic_skin": 0.58,
        "scales": 0.40, "chitin": 0.34, "stone": 0.88,
        "crystal": 0.18, "slime": 0.16, "metal_armor": 0.26, "cosmic": 0.32,
    }
    base_rough = surf_rough_map.get(surface, 0.52)

    # Top-left quadrant: Primary body
    m_pri = (uu < 0.5) & (vv >= 0.5)
    for ch in range(3):
        base[:, :, ch] = np.where(m_pri, p_col[ch] * (0.72 + 0.42 * pat) + s_col[ch] * (0.14 * (1.0 - pat)), base[:, :, ch])
    height = np.where(m_pri, pat, height)
    rough = np.where(m_pri, np.clip(base_rough + 0.14 * (1.0 - pat), 0.08, 0.96), rough)
    ao = np.where(m_pri, 0.65 + 0.35 * pat, ao)
    if variant == "Rainbow":
        rb_r = 0.5 + 0.5 * np.sin(uu * 14.0 + vv * 10.0)
        rb_g = 0.5 + 0.5 * np.sin(uu * 14.0 + vv * 10.0 + 2.1)
        rb_b = 0.5 + 0.5 * np.sin(uu * 14.0 + vv * 10.0 + 4.2)
        base[:, :, 0] = np.where(m_pri, 0.65 * base[:, :, 0] + 0.35 * rb_r, base[:, :, 0])
        base[:, :, 1] = np.where(m_pri, 0.65 * base[:, :, 1] + 0.35 * rb_g, base[:, :, 1])
        base[:, :, 2] = np.where(m_pri, 0.65 * base[:, :, 2] + 0.35 * rb_b, base[:, :, 2])
    if surface == "cosmic":
        stars = (pat > 0.92) & m_pri
        for ch in range(3):
            emis[:, :, ch] = np.where(stars, e_col[ch] * 0.9, emis[:, :, ch])

    # Top-right quadrant: Secondary / belly / soft trim
    m_sec = (uu >= 0.5) & (vv >= 0.5)
    soft_pat = 0.5 + 0.25 * np.sin(uu * 24.0 + vv * 20.0)
    for ch in range(3):
        base[:, :, ch] = np.where(m_sec, s_col[ch] * (0.78 + 0.30 * soft_pat), base[:, :, ch])
    height = np.where(m_sec, 0.4 + 0.4 * soft_pat, height)
    rough = np.where(m_sec, np.clip(base_rough + 0.08, 0.10, 0.95), rough)
    ao = np.where(m_sec, 0.78 + 0.22 * soft_pat, ao)

    # Middle-left strip: Accent / Armor / Horns / Claws
    m_acc = (uu < 0.5) & (vv >= 0.25) & (vv < 0.5)
    acc_pat = np.clip(0.55 + 0.35 * np.sin(uu * 36.0 + vv * 18.0), 0.0, 1.0)
    for ch in range(3):
        base[:, :, ch] = np.where(m_acc, a_col[ch] * (0.75 + 0.35 * acc_pat), base[:, :, ch])
    height = np.where(m_acc, acc_pat, height)
    metal_val = 0.85 if (surface == "metal_armor" or variant == "Golden") else (0.35 if surface in ("crystal", "chitin") else 0.12)
    metal = np.where(m_acc, metal_val, metal)
    rough = np.where(m_acc, 0.24 if metal_val > 0.5 else 0.36, rough)
    ao = np.where(m_acc, 0.70 + 0.30 * acc_pat, ao)

    # Middle-right strip: Emissive Runes / Core / Halos
    m_emi = (uu >= 0.5) & (vv >= 0.25) & (vv < 0.5)
    rune_pulse = 0.75 + 0.25 * np.sin(uu * 30.0) * np.cos(vv * 30.0)
    for ch in range(3):
        base[:, :, ch] = np.where(m_emi, np.clip(e_col[ch] * 0.8 + 0.2, 0.0, 1.0), base[:, :, ch])
        emis[:, :, ch] = np.where(m_emi, e_col[ch] * rune_pulse, emis[:, :, ch])
    rough = np.where(m_emi, 0.18, rough)

    # Bottom-left strip: Expressive Eye Atlas (u in [0..0.5], v in [0..0.25])
    m_eye = (uu < 0.5) & (vv < 0.25)
    eu = (uu - 0.25) / 0.22
    ev = (vv - 0.125) / 0.105
    er = np.sqrt(eu * eu + ev * ev)
    # Dark sclera for terrifying/void eyes, crisp white sclera for cute/fierce
    if eye_style in ("glowing_void", "multi_spider", "cyber_visor"):
        sclera = np.array([0.04, 0.04, 0.08], dtype=np.float32)
        iris = e_col
        pupil = np.array([0.01, 0.01, 0.02], dtype=np.float32)
    else:
        sclera = np.array([0.94, 0.96, 0.99], dtype=np.float32)
        iris = np.clip(e_col * 0.9 + a_col * 0.25, 0.05, 1.0)
        pupil = np.array([0.02, 0.02, 0.04], dtype=np.float32)

    is_iris = er < 0.62
    if "slit" in eye_style:
        is_pupil = (np.abs(eu) < 0.13) & (np.abs(ev) < 0.44)
    elif eye_style == "cyber_visor":
        is_pupil = (np.abs(ev) < 0.22) & (np.abs(eu) < 0.72)
    else:
        is_pupil = er < 0.34

    catch1 = ((eu + 0.18) ** 2 + (ev - 0.20) ** 2) < (0.14 ** 2)
    catch2 = ((eu - 0.22) ** 2 + (ev + 0.18) ** 2) < (0.07 ** 2)
    catch = catch1 | catch2

    for ch in range(3):
        ec = np.where(is_iris, iris[ch] * (0.75 + 0.35 * (0.62 - er)), sclera[ch])
        ec = np.where(is_pupil, pupil[ch], ec)
        ec = np.where(catch, 1.0, ec)
        base[:, :, ch] = np.where(m_eye, ec, base[:, :, ch])
        if eye_style in ("glowing_slit", "glowing_void", "glowing_divine", "glowing_rune", "cyber_visor", "multi_cosmic"):
            emis[:, :, ch] = np.where(m_eye & is_iris & (~is_pupil), e_col[ch] * 0.95, emis[:, :, ch])
    rough = np.where(m_eye, 0.08, rough)
    metal = np.where(m_eye, 0.0, metal)
    ao = np.where(m_eye, 1.0, ao)

    # Bottom-right strip: Mouth / Fangs / Claws
    m_mouth = (uu >= 0.5) & (vv < 0.25)
    is_fang = vv < 0.12
    mouth_col = np.where(is_fang, 0.92, 0.12)
    for ch in range(3):
        base[:, :, ch] = np.where(m_mouth, mouth_col, base[:, :, ch])
    rough = np.where(m_mouth, np.where(is_fang, 0.25, 0.65), rough)

    # Compute tangent-space normal map from heightfield Sobel gradients
    gx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    gy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    strength = 2.4 if surface in ("scales", "stone", "chitin", "fur") else 1.4
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    norm_rgb = np.stack([
        (nx * inv_len) * 0.5 + 0.5,
        (ny * inv_len) * 0.5 + 0.5,
        (nz * inv_len) * 0.5 + 0.5,
    ], axis=-1)

    paths = {
        "base_color": os.path.join(tex_dir, "base_color.png"),
        "normal": os.path.join(tex_dir, "normal.png"),
        "roughness": os.path.join(tex_dir, "roughness.png"),
        "metallic": os.path.join(tex_dir, "metallic.png"),
        "ao": os.path.join(tex_dir, "ao.png"),
        "emissive": os.path.join(tex_dir, "emissive.png"),
    }

    _write_png_rgb(paths["base_color"], _linear_to_srgb_u8(base))
    _write_png_rgb(paths["normal"], _to_u8(norm_rgb))
    _write_png_rgb(paths["roughness"], _to_u8(np.repeat(rough[:, :, None], 3, axis=2)))
    _write_png_rgb(paths["metallic"], _to_u8(np.repeat(metal[:, :, None], 3, axis=2)))
    _write_png_rgb(paths["ao"], _to_u8(np.repeat(ao[:, :, None], 3, axis=2)))
    _write_png_rgb(paths["emissive"], _linear_to_srgb_u8(emis))

    return paths


def _load_image_packed(path, colorspace):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def _find_socket(sockets, name, socket_type):
    for sock in sockets:
        if sock.name == name and sock.type == socket_type:
            return sock
    raise KeyError(f"Socket {name!r} ({socket_type}) not found")


def assign_pet_pbr_material(mesh_obj, pet_spec, tex_paths):
    """Build Principled BSDF wired to all 6 saved PBR textures and assign to mesh_obj."""
    slug = pet_spec["slug"]
    mat = bpy.data.materials.new(name=f"Mat_{slug}")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Base Color * AO
    tex_bc = nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-360, 260)
    tex_bc.image = _load_image_packed(tex_paths["base_color"], "sRGB")

    tex_ao = nodes.new("ShaderNodeTexImage")
    tex_ao.location = (-360, 20)
    tex_ao.image = _load_image_packed(tex_paths["ao"], "Non-Color")

    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.clamp_result = True
    mix_ao.location = (-40, 180)
    _find_socket(mix_ao.inputs, "Factor", "VALUE").default_value = 0.55
    links.new(tex_bc.outputs["Color"], _find_socket(mix_ao.inputs, "A", "RGBA"))
    links.new(tex_ao.outputs["Color"], _find_socket(mix_ao.inputs, "B", "RGBA"))
    links.new(_find_socket(mix_ao.outputs, "Result", "RGBA"), bsdf.inputs["Base Color"])

    # Roughness
    tex_r = nodes.new("ShaderNodeTexImage")
    tex_r.location = (-360, -220)
    tex_r.image = _load_image_packed(tex_paths["roughness"], "Non-Color")
    links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    # Metallic
    tex_m = nodes.new("ShaderNodeTexImage")
    tex_m.location = (-360, -460)
    tex_m.image = _load_image_packed(tex_paths["metallic"], "Non-Color")
    links.new(tex_m.outputs["Color"], bsdf.inputs["Metallic"])

    # Normal Map
    tex_n = nodes.new("ShaderNodeTexImage")
    tex_n.location = (-360, -700)
    tex_n.image = _load_image_packed(tex_paths["normal"], "Non-Color")
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.location = (-40, -640)
    nmap.inputs["Strength"].default_value = 0.85
    links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Emission
    tex_e = nodes.new("ShaderNodeTexImage")
    tex_e.location = (-360, -940)
    tex_e.image = _load_image_packed(tex_paths["emissive"], "sRGB")
    links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = float(pet_spec["pbr"]["emissive_strength"])

    mesh_obj.data.materials.clear()
    mesh_obj.data.materials.append(mat)
    return mat
