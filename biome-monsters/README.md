# Roblox 59 Premium Biome Monster Collection

Automated cloud Blender 4.2.3 LTS pipeline producing **59 unique, rigged, animated, PBR-textured 3D monsters** (9 original biomes + 50 expansion biomes) and **295 individual animation clips** (`Idle`, `Walk`, `Run`, `Attack`, `HitReact`).

---

## Anatomy & Rigging Highlights

- **8 Distinct Creature Body Plans:** `biped_guardian`, `quadruped_beast`, `dragon_winged`, `avian_flying`, `aquatic_leviathan`, `mech_automaton`, `floating_arcane`, and `multi_limbed`.
- **Full Custom 3D Modelling:** Custom torso, neck, expressive head & brow, 3D eyes (`Eye_L`, `Eye_R`), hinged `Jaw` with fangs/beak, articulated limbs, tails, wings, and biome-themed armor/ornaments.
- **5 Animations Per Monster (295 Total):**
  - `Idle` (3–5s seamless loop with breathing & blinking)
  - `Walk` (1.5–2.5s seamless gait cycle)
  - `Run` (0.8–1.5s energetic cycle)
  - `Attack` (1–2s creature-specific strike with anticipation & recovery)
  - `HitReact` (0.5–1s recoil & recovery)
- **1024×1024 PBR Maps:** `base_color.png`, `normal.png`, `roughness.png`, `metallic.png`, `ao.png`, `orm.png`, `emissive.png`.

---

## Directory Layout

- `biome-monsters/models/` — 59 rigged + animated GLB preview models
- `biome-monsters/rigged_fbx/` — 59 bind-pose rigged FBX models for Roblox Studio
- `biome-monsters/animations/` — 295 individual baked animation FBX clips (`59 × 5`)
- `biome-monsters/textures/` — 1024×1024 PBR maps per monster
- `biome-monsters/thumbnails/` — 512×512 hero thumbnails + `contact_sheet_59_monsters.png`
- `biome-monsters/renders/` — Multi-angle studio renders (`front`, `three_quarter`, `back`, `face_closeup`)
- `biome-monsters/animation_previews/` — Animated GIF pose previews (`<slug>_preview.gif`)
- `biome-monsters/vfx/` — Per-monster Roblox VFX particle/trail JSON specs
- `biome-monsters/manifests/` — `monster_catalog.json`, `animation_manifest.json`, `monster_summary.csv`
- `biome-monsters/roblox/` — `MonsterCatalog.luau`, `AnimationCatalog.luau`, `BatchImportGuide.md`, `VFXGuide.md`
- `biome-monsters/reports/` — `validation_report.json` & `validation_summary.md`
