# Roblox 3D Biome Egg Pipeline (50 Varieties / 560 Instances)

Free cloud-based 3D asset generation pipeline using **GitHub Actions (`ubuntu-latest`)** and **headless Blender 4.2.3** to generate 50 unique biome egg varieties and 560 total Roblox-ready `.glb` instances with baked PBR textures (`BaseColor`, `ORM`, `Normal`, `Emissive`).

---

## Collection Targets

- **50 Unique Egg Varieties** (`01` Enchanted Forest through `50` The Origin), matching the 50-biome reference chart across Uncommon, Rare, Epic, Legendary, and Mythical tiers.
- **560 Total Instances**:
  - Varieties `01`–`10`: **12 instances each** (`120`)
  - Varieties `11`–`50`: **11 instances each** (`440`)

---

## Project Structure

- `scripts/egg_catalog.py` — Definitions for all 50 egg varieties, color schemes, PBR profiles, custom 3D decoration sets, and 560 instances.
- `scripts/egg_geometry.py` — Watertight manifold egg archetypes + 82 custom 3D biome attachment builders (`bmesh`), Smart UV Project, and Blender topology verification (`<= 20,000` tris).
- `scripts/egg_materials.py` — Procedural Blender 4.2 PBR shader generator and Cycles CPU texture baker (`BaseColor`, `ORM`, `Normal`, `Emissive`).
- `scripts/generate_batch.py` — Fault-tolerant sharded Blender batch exporter (`models/varieties/`, `models/instances/`, `textures/`).
- `scripts/package_collection.py` — Validates all 610 exported GLBs, builds `manifests/` (`collection_manifest.json`, `varieties_summary.csv`, `validation_report.json`), generates `roblox/EggCatalog.luau`, and creates `roblox_eggs_560_collection.zip`.
- `scripts/validate_glb.py` — Zero-dependency binary GLB 2.0 & Roblox readiness validator.
- `.github/workflows/generate-all-eggs.yml` — 5-shard parallel matrix + packaging/validation workflow on free `ubuntu-latest` runners.
- `scripts/generate_test_egg.py` & `.github/workflows/generate-test-egg.yml` — Single test egg (`celestial_royal_egg.glb`) pipeline.

---

## Output Layout (Artifacts & Combined ZIP)

- `/models/varieties/` — 50 master `.glb` models
- `/models/instances/` — 560 individual `.glb` instance models
- `/textures/<egg_slug>/` — Baked `512x512` PNG PBR maps
- `/manifests/` — `collection_manifest.json`, `varieties_summary.csv`, `validation_report.json`
- `/roblox/` — `EggCatalog.luau` and `BatchImportGuide.md`
