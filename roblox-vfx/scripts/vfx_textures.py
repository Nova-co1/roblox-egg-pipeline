"""Procedural 256x256 RGBA PNG particle sprite generator (pure Python stdlib).

Generates white-base alpha-masked textures ideal for Roblox ParticleEmitter,
Beam, and Trail ColorSequence tinting.
"""

import math
import os
import struct
import zlib

from vfx_catalog import TEXTURE_SPRITES


SIZE = 128


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def write_rgba_png(path: str, width: int, height: int, rgba_rows: list):
    raw = b"".join(b"\x00" + row for row in rgba_rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(raw, level=6))
        + _png_chunk(b"IEND", b"")
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _eval_sprite(name: str, nx: float, ny: float):
    """Return (r, g, b, a) in [0, 1] for normalized coordinates nx, ny in [-1, 1]."""
    r = math.hypot(nx, ny)
    ang = math.atan2(ny, nx)
    col = (1.0, 1.0, 1.0)
    alpha = 0.0

    if name == "tex_soft_glow":
        alpha = max(0.0, 1.0 - r) ** 2.2
    elif name == "tex_magic_spark":
        cross = max(0.0, 1.0 - min(abs(nx) * 7.0, 1.0)) * max(0.0, 1.0 - r)
        cross2 = max(0.0, 1.0 - min(abs(ny) * 7.0, 1.0)) * max(0.0, 1.0 - r)
        core = max(0.0, 1.0 - r * 1.4) ** 2.0
        alpha = min(1.0, core + 0.85 * max(cross, cross2))
    elif name == "tex_star_flare":
        rays = 0.5 + 0.5 * math.cos(4.0 * ang)
        d_rays = 0.5 + 0.5 * math.cos(4.0 * (ang + math.pi * 0.25))
        flare = max(rays ** 6.0, 0.65 * (d_rays ** 8.0)) * max(0.0, 1.0 - r)
        core = max(0.0, 1.0 - r * 2.2) ** 2.0
        alpha = min(1.0, core + flare)
    elif name == "tex_flame_wisp":
        taper = max(0.15, 0.65 * (1.0 - (ny + 1.0) * 0.35))
        w = math.hypot(nx / taper, (ny + 0.15) * 0.95)
        wobble = 0.12 * math.sin(6.0 * ny + 3.0 * nx)
        alpha = max(0.0, 1.0 - (w + wobble)) ** 1.6
    elif name in ("tex_smoke_puff", "tex_toxic_cloud"):
        blobs = (
            math.exp(-((nx + 0.2) ** 2 + (ny + 0.1) ** 2) * 3.8)
            + math.exp(-((nx - 0.22) ** 2 + (ny - 0.15) ** 2) * 4.2)
            + math.exp(-(nx ** 2 + (ny - 0.22) ** 2) * 3.6)
        ) / 2.2
        edge = max(0.0, 1.0 - r)
        alpha = _clamp01(blobs * edge * 1.35)
    elif name == "tex_snowflake":
        hex_arm = (0.5 + 0.5 * math.cos(6.0 * ang)) ** 8.0
        ring = math.exp(-((r - 0.45) / 0.08) ** 2)
        alpha = _clamp01((hex_arm * max(0.0, 1.0 - r) + 0.45 * ring) * (1.0 if r < 0.98 else 0.0))
    elif name == "tex_lightning_arc":
        zig = 0.18 * math.sin(14.0 * ny) + 0.08 * math.cos(27.0 * ny)
        dist = abs(nx - zig)
        alpha = _clamp01(math.exp(-dist * 18.0) * max(0.0, 1.0 - abs(ny) * 0.9))
    elif name == "tex_water_drop":
        taper = max(0.12, 0.55 * (1.0 - ny))
        d = math.hypot(nx / taper, (ny + 0.18) * 1.05)
        alpha = _clamp01((1.0 - d) * 1.6)
    elif name in ("tex_bubble_ring", "tex_shockwave_ring"):
        ring_r = 0.72 if name == "tex_shockwave_ring" else 0.68
        w = 0.11 if name == "tex_shockwave_ring" else 0.09
        ring = math.exp(-((r - ring_r) / w) ** 2)
        inner = 0.22 * max(0.0, 1.0 - r) if name == "tex_bubble_ring" else 0.0
        alpha = _clamp01(ring + inner)
    elif name in ("tex_leaf", "tex_sakura_petal", "tex_feather"):
        d = math.hypot(nx * 1.6, ny * 0.95)
        vein = math.exp(-abs(nx) * 14.0) * 0.35 if name != "tex_sakura_petal" else 0.0
        alpha = _clamp01((1.0 - d) * 1.5 + vein) if d < 0.95 else 0.0
    elif name == "tex_coin_glint":
        disc = 1.0 if r < 0.72 else 0.0
        rim = math.exp(-((r - 0.62) / 0.08) ** 2)
        star = (0.5 + 0.5 * math.cos(4.0 * ang)) ** 8.0 * max(0.0, 1.0 - r)
        alpha = _clamp01(max(disc * 0.85 + rim * 0.15, star))
    elif name == "tex_rune_circle":
        outer = math.exp(-((r - 0.82) / 0.05) ** 2)
        inner = math.exp(-((r - 0.54) / 0.04) ** 2)
        spokes = ((0.5 + 0.5 * math.cos(8.0 * ang)) ** 10.0) * (1.0 if 0.54 <= r <= 0.82 else 0.0)
        alpha = _clamp01(outer + inner + spokes)
    elif name == "tex_void_crack":
        fork = abs(nx - 0.22 * math.sin(6.0 * ny))
        fork2 = abs(ny - 0.3 * math.sin(5.0 * nx))
        alpha = _clamp01((math.exp(-fork * 16.0) + 0.6 * math.exp(-fork2 * 16.0)) * max(0.0, 1.0 - r * 0.85))
    elif name == "tex_prism_shard":
        diamond = abs(nx) * 1.3 + abs(ny) * 0.85
        alpha = _clamp01((1.0 - diamond) * 2.2) if diamond < 0.95 else 0.0
    elif name == "tex_ghost_wisp":
        head = math.exp(-(nx ** 2 + (ny - 0.25) ** 2) * 5.0)
        tail = math.exp(-((nx - 0.15 * math.sin(4 * ny)) ** 2 * 12.0 + max(0.0, -ny) * 2.2))
        alpha = _clamp01((head + 0.7 * tail) * max(0.0, 1.0 - r * 0.85))
    elif name == "tex_candy_swirl":
        swirl = 0.5 + 0.5 * math.sin(4.0 * ang + 8.0 * r)
        alpha = _clamp01(swirl * max(0.0, 1.0 - r) * 1.5)
    elif name in ("tex_beam_core", "tex_trail_ribbon"):
        core = math.exp(-(nx ** 2) * 8.0)
        fade_y = 1.0 - (abs(ny) ** 2.2)
        alpha = _clamp01(core * max(0.0, fade_y))
    elif name == "tex_cosmic_nebula":
        swirl = 0.5 + 0.5 * math.sin(3.0 * ang + 5.0 * r)
        glow = max(0.0, 1.0 - r) ** 1.4
        alpha = _clamp01(glow * (0.45 + 0.55 * swirl))
    elif name == "tex_rainbow_streak":
        band = max(0.0, 1.0 - abs(ny) * 1.3) * max(0.0, 1.0 - abs(nx) * 0.95)
        col = (
            _clamp01(0.5 + 0.5 * math.sin(ny * 3.14 + 0.0)),
            _clamp01(0.5 + 0.5 * math.sin(ny * 3.14 + 2.09)),
            _clamp01(0.5 + 0.5 * math.sin(ny * 3.14 + 4.18)),
        )
        alpha = _clamp01(band * 1.3)

    return col[0], col[1], col[2], _clamp01(alpha)


def generate_all_vfx_textures(tex_dir: str):
    os.makedirs(tex_dir, exist_ok=True)
    generated = {}
    for sprite_name in TEXTURE_SPRITES:
        rows = []
        for py in range(SIZE):
            ny = 2.0 * (py / (SIZE - 1)) - 1.0
            row = bytearray()
            for px in range(SIZE):
                nx = 2.0 * (px / (SIZE - 1)) - 1.0
                r, g, b, a = _eval_sprite(sprite_name, nx, ny)
                row.extend((int(r * 255), int(g * 255), int(b * 255), int(a * 255)))
            rows.append(bytes(row))
        out_path = os.path.join(tex_dir, f"{sprite_name}.png")
        write_rgba_png(out_path, SIZE, SIZE, rows)
        generated[sprite_name] = out_path
    return generated


if __name__ == "__main__":
    out = os.path.abspath("output/roblox-vfx/textures")
    res = generate_all_vfx_textures(out)
    print(f"Generated {len(res)} RGBA VFX sprite textures in {out}")
