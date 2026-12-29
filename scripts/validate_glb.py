"""Validate an exported GLB 2.0 file for binary integrity and Roblox 3D Importer readiness.

Uses only the Python standard library so it runs anywhere with zero pip dependencies.

Usage:
    python3 scripts/validate_glb.py output/test_egg/celestial_royal_egg.glb --max-tris 20000
"""

import argparse
import json
import math
import os
import struct
import sys


GLB_MAGIC = 0x46546C67  # b"glTF"
CHUNK_JSON = 0x4E4F534A  # b"JSON"
CHUNK_BIN = 0x004E4942  # b"BIN\x00"

COMPONENT_TYPE_INFO = {
    5120: ("b", 1),  # BYTE
    5121: ("B", 1),  # UNSIGNED_BYTE
    5122: ("h", 2),  # SHORT
    5123: ("H", 2),  # UNSIGNED_SHORT
    5125: ("I", 4),  # UNSIGNED_INT
    5126: ("f", 4),  # FLOAT
}

ACCESSOR_COMPONENTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT2": 4,
    "MAT3": 9,
    "MAT4": 16,
}

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def read_accessor(gltf, bin_data, accessor_index):
    acc = gltf["accessors"][accessor_index]
    bv = gltf["bufferViews"][acc["bufferView"]]
    comp_fmt, comp_size = COMPONENT_TYPE_INFO[acc["componentType"]]
    num_comps = ACCESSOR_COMPONENTS[acc["type"]]
    count = acc["count"]

    base_offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    elem_size = comp_size * num_comps
    stride = bv.get("byteStride", elem_size)

    if base_offset + (count - 1) * stride + elem_size > len(bin_data):
        raise ValueError(f"Accessor {accessor_index} exceeds BIN chunk bounds")

    values = []
    unpack_fmt = "<" + (comp_fmt * num_comps)
    for i in range(count):
        offset = base_offset + i * stride
        tup = struct.unpack_from(unpack_fmt, bin_data, offset)
        values.append(tup[0] if num_comps == 1 else tup)
    return values


def validate_glb(glb_path, max_tris=20000, require_textures=True):
    if not os.path.isfile(glb_path):
        raise FileNotFoundError(f"GLB file does not exist: {glb_path}")

    file_size = os.path.getsize(glb_path)
    if file_size < 20:
        raise ValueError(f"GLB file too small ({file_size} bytes)")

    with open(glb_path, "rb") as f:
        raw = f.read()

    magic, version, declared_length = struct.unpack_from("<III", raw, 0)
    if magic != GLB_MAGIC:
        raise ValueError(f"Invalid GLB magic header: 0x{magic:08x}")
    if version != 2:
        raise ValueError(f"Unsupported glTF version: {version} (expected 2)")
    if declared_length != file_size:
        raise ValueError(f"GLB length mismatch: header={declared_length}, actual={file_size}")

    offset = 12
    json_chunk = None
    bin_chunk = b""

    while offset < file_size:
        if offset + 8 > file_size:
            raise ValueError("Truncated GLB chunk header")
        chunk_len, chunk_type = struct.unpack_from("<II", raw, offset)
        offset += 8
        if offset + chunk_len > file_size:
            raise ValueError("Truncated GLB chunk payload")
        payload = raw[offset : offset + chunk_len]
        offset += chunk_len

        if chunk_type == CHUNK_JSON:
            json_chunk = payload
        elif chunk_type == CHUNK_BIN:
            bin_chunk = payload

    if json_chunk is None:
        raise ValueError("Missing JSON chunk in GLB")

    gltf = json.loads(json_chunk.decode("utf-8").rstrip("\x00 "))
    asset_version = gltf.get("asset", {}).get("version", "")
    if not asset_version.startswith("2."):
        raise ValueError(f"Unexpected glTF asset.version: {asset_version!r}")

    meshes = gltf.get("meshes", [])
    if not meshes:
        raise ValueError("GLB contains no meshes")

    materials = gltf.get("materials", [])
    if not materials:
        raise ValueError("GLB contains no materials")

    for idx, mat in enumerate(materials):
        if "pbrMetallicRoughness" not in mat:
            raise ValueError(f"Material {idx} missing pbrMetallicRoughness")

    total_tris = 0
    total_verts = 0
    min_pt = [float("inf"), float("inf"), float("inf")]
    max_pt = [float("-inf"), float("-inf"), float("-inf")]

    for m_idx, mesh in enumerate(meshes):
        for p_idx, prim in enumerate(mesh.get("primitives", [])):
            mode = prim.get("mode", 4)
            if mode != 4:
                raise ValueError(f"Mesh {m_idx} prim {p_idx} uses non-triangle mode={mode}")

            attrs = prim.get("attributes", {})
            for required_attr in ("POSITION", "NORMAL", "TEXCOORD_0"):
                if required_attr not in attrs:
                    raise ValueError(f"Mesh {m_idx} prim {p_idx} missing {required_attr}")

            positions = read_accessor(gltf, bin_chunk, attrs["POSITION"])
            normals = read_accessor(gltf, bin_chunk, attrs["NORMAL"])
            uvs = read_accessor(gltf, bin_chunk, attrs["TEXCOORD_0"])

            if not (len(positions) == len(normals) == len(uvs)):
                raise ValueError("Attribute array lengths do not match")

            for x, y, z in positions:
                if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
                    raise ValueError("Mesh contains NaN or Inf vertex position")
                min_pt[0] = min(min_pt[0], x)
                min_pt[1] = min(min_pt[1], y)
                min_pt[2] = min(min_pt[2], z)
                max_pt[0] = max(max_pt[0], x)
                max_pt[1] = max(max_pt[1], y)
                max_pt[2] = max(max_pt[2], z)

            total_verts += len(positions)

            if "indices" in prim:
                indices = read_accessor(gltf, bin_chunk, prim["indices"])
                if len(indices) % 3 != 0:
                    raise ValueError(f"Index count {len(indices)} is not divisible by 3")
                for idx_val in indices:
                    if idx_val < 0 or idx_val >= len(positions):
                        raise ValueError(f"Out-of-range vertex index {idx_val}")
                total_tris += len(indices) // 3
            else:
                if len(positions) % 3 != 0:
                    raise ValueError("Unindexed vertex count not divisible by 3")
                total_tris += len(positions) // 3

    if total_tris == 0:
        raise ValueError("Mesh has 0 triangles")
    if total_tris > max_tris:
        raise ValueError(f"Triangle count {total_tris} exceeds Roblox limit {max_tris}")

    dims = [round(max_pt[i] - min_pt[i], 4) for i in range(3)]
    if any(d <= 0.0 for d in dims):
        raise ValueError(f"Degenerate zero-volume bounding box: {dims}")

    images = gltf.get("images", [])
    if require_textures and not images:
        raise ValueError("Expected embedded PBR textures, found 0 images")

    embedded_images = []
    buffer_views = gltf.get("bufferViews", [])
    for idx, img in enumerate(images):
        if "bufferView" not in img:
            raise ValueError(f"Image {idx} is not embedded in GLB bufferView (uri={img.get('uri')!r})")
        bv = buffer_views[img["bufferView"]]
        start = bv.get("byteOffset", 0)
        end = start + bv["byteLength"]
        if end > len(bin_chunk):
            raise ValueError(f"Image {idx} bufferView exceeds BIN chunk bounds")
        img_bytes = bin_chunk[start:end]
        if not (img_bytes.startswith(PNG_MAGIC) or img_bytes.startswith(JPEG_MAGIC)):
            raise ValueError(f"Image {idx} does not have valid PNG or JPEG header")
        embedded_images.append(
            {
                "name": img.get("name", f"image_{idx}"),
                "mimeType": img.get("mimeType"),
                "bytes": len(img_bytes),
            }
        )

    return {
        "file": glb_path,
        "file_size_bytes": file_size,
        "gltf_version": asset_version,
        "meshes": len(meshes),
        "materials": len(materials),
        "vertices": total_verts,
        "triangles": total_tris,
        "bounding_box_meters_xyz": dims,
        "embedded_images": embedded_images,
        "status": "VALID",
    }


def main():
    parser = argparse.ArgumentParser(description="Validate GLB 2.0 integrity and Roblox limits.")
    parser.add_argument("glb_path", help="Path to the .glb file to validate.")
    parser.add_argument("--max-tris", type=int, default=20000, help="Max allowed triangle count.")
    parser.add_argument(
        "--allow-no-textures",
        action="store_true",
        help="Allow GLB files without embedded images.",
    )
    args = parser.parse_args()

    try:
        report = validate_glb(
            args.glb_path,
            max_tris=args.max_tris,
            require_textures=not args.allow_no_textures,
        )
    except Exception as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
