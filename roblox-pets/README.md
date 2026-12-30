# Ultimate 600 Premium Roblox Pet Collection

Independent Blender 4.2.3 LTS + GitHub Actions procedural 3D pet generation, rigging, animation, validation, and Roblox Luau follow-system pipeline.

## Collection Breakdown
- **Total Unique Pets:** `600` (`560` mapped 1:1 to every existing egg instance in `scripts/egg_catalog.py` + `40` Exclusive Bonus apex creatures).
- **Personality Distribution:** `90` Cute & Adorable, `90` Cool & Fierce, `100` Dangerous Predators, `90` Dragons & Mythical Beasts, `70` Magical & Mystical, `60` Elemental, `50` Dark & Terrifying, `30` Divine & Celestial, `20` Secret & Exclusive.
- **8 Custom Anatomies (`36` Species):** `quadruped_pet`, `biped_pet`, `dragon_pet`, `avian_winged`, `serpent_coil`, `aquatic_swim`, `floating_mystic`, `arachnid_multi`.
- **3,000 Keyframed Animations (`600 x 5`):** `Idle`, `Walk`, `Run`, `Jump`, plus species locomotion (`Fly`, `Hover`, `Swim`, `Slither`, or `Pounce`).
- **3,600 PBR Textures (`600 x 6`):** `base_color.png`, `normal.png`, `roughness.png`, `metallic.png`, `ao.png`, `emissive.png`.
- **7 Roblox Luau Modules:** `PetCatalog.luau`, `PetAnimationCatalog.luau`, `PetCollectionConfig.luau`, `PetRarityConfig.luau`, `PetFormationController.luau`, `PetFollowController.luau`, `PetEquipController.luau`.

## Directory Layout
```text
roblox-pets/
  scripts/      # Procedural catalog, geometry, rigging, PBR maps, animations, exporters, validation
  models/       # 600 preview GLB models
  rigged_fbx/   # 600 bind-pose rigged FBX models for Roblox Import 3D
  animations/   # 3,000 baked animation FBX clips organized by pet_id
  textures/     # 600 x 6 PBR PNG maps (512x512 & 1024x1024)
  thumbnails/   # 600 transparent studio PNG icons
  renders/      # 1,200 multi-angle studio renders
  previews/     # 600 animated GIFs, contact sheet, rarity/personality sheets, HTML gallery, 3D showcase arena
  manifests/    # pets_600_manifest.json, egg_to_pet_mapping.json, pets_summary.csv, validation_report.json
  roblox/       # 7 Luau modules + RobloxPetsGuide.md
  reports/      # validation_report.json, validation_summary.md
```
