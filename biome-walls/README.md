# Roblox 59 Biome 3D Wall Factory

Automated cloud Blender 4.2.3 pipeline producing **59 unique modular 3D biome walls** (**9 original corridor biomes** + **50 expansion biomes**) with exact base HEX colors preserved from the wall reference chart.

---

## Modular Specification

- **Dimensions:** `4.00 m` wide × `4.00 m` tall × `0.56 m` core depth (`0.66–0.72 m` connector frame)
- **Seamless Snapping:** Every wall shares identical flush left/right connector pilasters (`X = ±2.00 m`), base plinth, and top cornice so all 59 walls snap cleanly side-by-side in Roblox corridors.
- **Architectural Variety:** 10 structural wall silhouettes combined with biome-specific 3D reliefs (crystals, vines, roots, runes, ankhs, tridents, gears, columns, battlements, icicles, coral, shrines, neon strips, eclipse discs, wings, and more).
- **Roblox Optimized:** Watertight manifold meshes (`<= 20,000` tris), baked `512×512` PBR maps (`BaseColor`, `ORM`, `Normal`, `Emissive`) embedded in `.glb` and saved under `textures/`.

---

## Folder Structure (Generated Artifact & ZIP)

- `biome-walls/models/` — 59 individual `.glb` wall files (`wall_01_meadow.glb` .. `wall_59_the_origin.glb`)
- `biome-walls/textures/` — Baked `512×512` PBR PNG sets per biome
- `biome-walls/manifests/` — `wall_catalog.json`, `wall_summary.csv`, `validation_report.json`
- `biome-walls/roblox/` — `WallCatalog.luau` and `BatchImportGuide.md`
- `biome-walls/README.md` — This overview
