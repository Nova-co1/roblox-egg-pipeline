"""Complete catalogue of 185 unique Roblox VFX across 8 game categories.

Categories:
- Egg (25): #1..25
- Monster (30): #26..55
- Rarity (20): #56..75
- Elemental (30): #76..105
- Combat (25): #106..130
- Environment (20): #131..150
- RewardUI (20): #151..170
- Special (15): #171..185
Total: 185 unique VFX definitions.
"""

TEXTURE_SPRITES = [
    "tex_soft_glow",
    "tex_magic_spark",
    "tex_star_flare",
    "tex_flame_wisp",
    "tex_smoke_puff",
    "tex_snowflake",
    "tex_lightning_arc",
    "tex_water_drop",
    "tex_bubble_ring",
    "tex_leaf",
    "tex_sakura_petal",
    "tex_coin_glint",
    "tex_rune_circle",
    "tex_void_crack",
    "tex_shockwave_ring",
    "tex_prism_shard",
    "tex_ghost_wisp",
    "tex_feather",
    "tex_candy_swirl",
    "tex_beam_core",
    "tex_trail_ribbon",
    "tex_toxic_cloud",
    "tex_cosmic_nebula",
    "tex_rainbow_streak",
]

VFX_MESHES = [
    "vfx_mesh_shockwave_ring",
    "vfx_mesh_slash_arc",
    "vfx_mesh_circular_slash",
    "vfx_mesh_crack_shell",
    "vfx_mesh_shell_shard",
    "vfx_mesh_ice_spike",
    "vfx_mesh_crystal_cluster",
    "vfx_mesh_lightning_bolt",
    "vfx_mesh_energy_beam",
    "vfx_mesh_portal_torus",
    "vfx_mesh_vortex_spiral",
    "vfx_mesh_tornado_funnel",
    "vfx_mesh_shield_dome",
    "vfx_mesh_meteor_rock",
    "vfx_mesh_star_burst",
    "vfx_mesh_crown_halo",
    "vfx_mesh_rune_disc",
    "vfx_mesh_vine_tendril",
    "vfx_mesh_wing_feather",
    "vfx_mesh_black_hole_core",
    "vfx_mesh_aurora_ribbon",
    "vfx_mesh_mushroom_cap",
    "vfx_mesh_coin_emblem",
    "vfx_mesh_gem_prism",
]


def _layer(name, tex, rate, burst, life_min, life_max, size_start, size_end, speed_min, speed_max, c0, c1, light_em=0.8, drag=1.5, grav=0.0, rot_spd=60.0, shape="Sphere"):
    return {
        "name": name,
        "texture": tex,
        "rate": rate,
        "burst": burst,
        "lifetime": [life_min, life_max],
        "size": [size_start, size_end],
        "speed": [speed_min, speed_max],
        "color_start": c0,
        "color_end": c1,
        "light_emission": light_em,
        "drag": drag,
        "gravity_y": grav,
        "rot_speed": rot_spd,
        "emitter_shape": shape,
    }


def _fx(
    idx,
    eid,
    name,
    cat,
    dur,
    looped,
    perf,
    max_dist,
    c_main,
    c_sec,
    c_acc,
    layers,
    mesh=None,
    beam=False,
    trail=False,
    light_range=10.0,
    light_bright=1.8,
    attach="Root",
    preview_style="aura",
):
    return {
        "index": idx,
        "id": eid,
        "name": name,
        "category": cat,
        "duration": dur,
        "looped": looped,
        "performance_class": perf,
        "max_distance_studs": max_dist,
        "colors": {"primary": c_main, "secondary": c_sec, "accent": c_acc},
        "layers": layers,
        "mesh_vfx": mesh,
        "beam": (
            {"texture": "tex_beam_core", "width0": 0.6, "width1": 1.2, "color": c_main, "speed": 2.4}
            if beam
            else None
        ),
        "trail": (
            {"texture": "tex_trail_ribbon", "lifetime": 0.45, "width": 0.9, "color": c_acc}
            if trail
            else None
        ),
        "light": {"type": "PointLight", "color": c_main, "range": light_range, "brightness": light_bright},
        "attachment_requirements": {
            "primary_attachment": f"VFX_{attach}_Center",
            "secondary_attachment": f"VFX_{attach}_Top" if beam or trail else None,
            "offset": [0.0, 0.0, 0.0],
        },
        "spawn_instructions": f"Call VFXManager:Play({eid!r}, target) on client; attaches to {attach} ({'looped' if looped else f'{dur}s burst'}).",
        "cleanup_instructions": (
            "Call VFXManager:Stop(handle) when target despawns or state ends."
            if looped
            else f"Auto-disables emitters after {dur}s and returns pooled instances after max particle lifetime."
        ),
        "preview_style": preview_style,
    }


def _build_catalog():
    items = []

    # =========================================================================
    # A. EGG VFX (25) — #1..25
    # =========================================================================
    egg_specs = [
        (1, "Egg_Floating_Aura", "Floating egg aura", 0.0, True, "Lightweight", 90, "#6CE8FF", "#B8F6FF", "#FFFFFF", "tex_soft_glow", "tex_magic_spark", None, False, False, "aura"),
        (2, "Egg_Magical_Idle_Glow", "Magical idle glow", 0.0, True, "Lightweight", 95, "#C77DFF", "#F3B8FF", "#FFE680", "tex_soft_glow", "tex_star_flare", "vfx_mesh_rune_disc", False, False, "rune_aura"),
        (3, "Egg_Slow_Rotation_Particles", "Slow rotation particles", 0.0, True, "Lightweight", 90, "#7AE6FF", "#4B8DFF", "#E2FAFF", "tex_magic_spark", "tex_bubble_ring", "vfx_mesh_portal_torus", False, True, "orbit"),
        (4, "Egg_Fast_Spinning_Energy", "Fast spinning energy", 2.2, False, "Standard", 120, "#38F2FF", "#9B5DE5", "#FFFFFF", "tex_lightning_arc", "tex_trail_ribbon", "vfx_mesh_vortex_spiral", False, True, "vortex"),
        (5, "Egg_Charging", "Egg charging", 2.5, False, "Standard", 130, "#FFD166", "#FF8C42", "#FFF8D6", "tex_magic_spark", "tex_shockwave_ring", "vfx_mesh_rune_disc", True, False, "charge"),
        (6, "Egg_Shaking", "Egg shaking", 1.8, False, "Standard", 110, "#FFE082", "#FFAB40", "#FFFFFF", "tex_smoke_puff", "tex_magic_spark", "vfx_mesh_shockwave_ring", False, False, "burst"),
        (7, "Egg_First_Crack", "First crack", 1.1, False, "Lightweight", 110, "#FFF4CC", "#FFD54F", "#FFFFFF", "tex_void_crack", "tex_magic_spark", "vfx_mesh_crack_shell", False, False, "crack"),
        (8, "Egg_Progressive_Cracks", "Progressive cracks", 1.6, False, "Standard", 120, "#FFE066", "#FF9F1C", "#FFFFFF", "tex_void_crack", "tex_star_flare", "vfx_mesh_crack_shell", False, False, "crack"),
        (9, "Egg_Glowing_Cracks", "Glowing cracks", 1.8, False, "Standard", 130, "#72EFDD", "#4CC9F0", "#FFFFFF", "tex_void_crack", "tex_soft_glow", "vfx_mesh_crack_shell", True, False, "crack"),
        (10, "Egg_Lightning_Cracks", "Lightning cracks", 1.6, False, "Heavy", 150, "#48CAE4", "#90E0EF", "#FFFFFF", "tex_lightning_arc", "tex_star_flare", "vfx_mesh_lightning_bolt", True, True, "lightning"),
        (11, "Egg_Fire_Cracks", "Fire cracks", 1.8, False, "Heavy", 150, "#FF5400", "#FFBD00", "#FFF3B0", "tex_flame_wisp", "tex_void_crack", "vfx_mesh_crack_shell", False, False, "fire"),
        (12, "Egg_Ice_Cracks", "Ice cracks", 1.8, False, "Standard", 140, "#80FFDB", "#90E0EF", "#FFFFFF", "tex_snowflake", "tex_prism_shard", "vfx_mesh_ice_spike", False, False, "ice"),
        (13, "Egg_Cosmic_Cracks", "Cosmic cracks", 2.0, False, "Heavy", 160, "#7B2CBF", "#4CC9F0", "#FFE6FF", "tex_cosmic_nebula", "tex_star_flare", "vfx_mesh_star_burst", True, False, "cosmic"),
        (14, "Egg_Shell_Fragments", "Shell fragments", 1.4, False, "Standard", 120, "#F5EBE0", "#E3D5CA", "#FFD166", "tex_prism_shard", "tex_smoke_puff", "vfx_mesh_shell_shard", False, False, "shards"),
        (15, "Egg_Shell_Explosion", "Shell explosion", 1.8, False, "Heavy", 160, "#FFE5B4", "#FF9E00", "#FFFFFF", "tex_shockwave_ring", "tex_prism_shard", "vfx_mesh_shell_shard", False, True, "explosion"),
        (16, "Egg_Magical_Smoke", "Magical smoke", 2.4, False, "Standard", 120, "#C77DFF", "#E0AAFF", "#B8F2E6", "tex_smoke_puff", "tex_soft_glow", None, False, False, "smoke"),
        (17, "Egg_Golden_Hatch_Flash", "Golden hatching flash", 2.2, False, "Heavy", 180, "#FFD700", "#FFF3B0", "#FFFFFF", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_star_burst", True, False, "flash"),
        (18, "Egg_Rainbow_Hatch_Flash", "Rainbow hatching flash", 2.4, False, "Heavy", 180, "#FF6B9E", "#4CC9F0", "#FFE66D", "tex_rainbow_streak", "tex_star_flare", "vfx_mesh_aurora_ribbon", True, True, "rainbow"),
        (19, "Egg_Portal_Hatching", "Portal hatching", 3.0, False, "Heavy", 180, "#5E60CE", "#64DFDF", "#FFFFFF", "tex_rune_circle", "tex_cosmic_nebula", "vfx_mesh_portal_torus", True, True, "portal"),
        (20, "Egg_Monster_Reveal_Spotlight", "Monster reveal spotlight", 2.8, False, "Standard", 180, "#FFF1A8", "#FFD166", "#FFFFFF", "tex_beam_core", "tex_star_flare", "vfx_mesh_crown_halo", True, False, "beam"),
        (21, "Egg_Legendary_Aura", "Legendary egg aura", 0.0, True, "Standard", 150, "#FFB703", "#FB8500", "#FFF3B0", "tex_star_flare", "tex_flame_wisp", "vfx_mesh_crown_halo", False, True, "aura"),
        (22, "Egg_Mythic_Aura", "Mythic egg aura", 0.0, True, "Heavy", 170, "#FF006E", "#8338EC", "#FFBE0B", "tex_cosmic_nebula", "tex_lightning_arc", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (23, "Egg_Secret_Aura", "Secret egg aura", 0.0, True, "Heavy", 190, "#00F5D4", "#9B5DE5", "#10002B", "tex_void_crack", "tex_star_flare", "vfx_mesh_black_hole_core", True, True, "void"),
        (24, "Egg_Multi_Egg_Hatch", "Multi-egg hatch", 2.8, False, "Cinematic", 220, "#FFD166", "#06D6A0", "#EF476F", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_shockwave_ring", True, True, "explosion"),
        (25, "Egg_Lucky_Hatch_Celebration", "Lucky hatch celebration", 3.2, False, "Heavy", 200, "#52B788", "#FFD166", "#FFFFFF", "tex_coin_glint", "tex_rainbow_streak", "vfx_mesh_star_burst", False, True, "burst"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in egg_specs:
        layers = [
            _layer("CoreGlow", t1, 14 if lp else 0, 0 if lp else 22, 0.7, 1.4, 1.1, 2.2, 0.6, 2.8, c1, c2, 1.0, 2.0, 0.8),
            _layer("AccentSparks", t2, 18 if lp else 0, 0 if lp else 32, 0.5, 1.1, 0.35, 0.08, 2.0, 7.5, c3, c1, 1.0, 1.2, 2.0),
            _layer("RingPulse", "tex_shockwave_ring", 2 if lp else 0, 0 if lp else 3, 0.4, 0.8, 0.5, 4.2, 0.1, 0.4, c2, c3, 0.9, 0.5, 0.0),
        ]
        items.append(_fx(idx, eid, name, "Egg", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 12.0, 2.2, "Egg", pstyle))

    # =========================================================================
    # B. MONSTER VFX (30) — #26..55
    # =========================================================================
    monster_specs = [
        (26, "Monster_Spawn", "Monster spawn", 1.8, False, "Standard", 140, "#4CC9F0", "#7209B7", "#FFFFFF", "tex_rune_circle", "tex_star_flare", "vfx_mesh_portal_torus", True, False, "portal"),
        (27, "Monster_Despawn", "Monster despawn", 1.4, False, "Standard", 130, "#9D4EDD", "#5A189A", "#E0AAFF", "tex_smoke_puff", "tex_magic_spark", "vfx_mesh_vortex_spiral", False, False, "smoke"),
        (28, "Monster_Walking_Dust", "Walking dust", 0.7, False, "Lightweight", 80, "#D4C5A9", "#A8997A", "#FFFFFF", "tex_smoke_puff", "tex_soft_glow", None, False, False, "dust"),
        (29, "Monster_Heavy_Walking_Impact", "Heavy walking impact", 0.9, False, "Standard", 110, "#B08968", "#7F5539", "#FFD166", "tex_shockwave_ring", "tex_smoke_puff", "vfx_mesh_shockwave_ring", False, False, "ring"),
        (30, "Monster_Running_Dust", "Running dust", 0.8, False, "Lightweight", 95, "#E6CCB2", "#DDB892", "#FFFFFF", "tex_smoke_puff", "tex_trail_ribbon", None, False, True, "dust"),
        (31, "Monster_Running_Energy_Trail", "Running energy trail", 0.0, True, "Standard", 120, "#00F5D4", "#00BBF9", "#FFFFFF", "tex_trail_ribbon", "tex_magic_spark", None, False, True, "trail"),
        (32, "Monster_Jump_Takeoff", "Jump takeoff", 0.7, False, "Lightweight", 100, "#BDE0FE", "#A2D2FF", "#FFFFFF", "tex_shockwave_ring", "tex_smoke_puff", "vfx_mesh_shockwave_ring", False, False, "ring"),
        (33, "Monster_Jump_Landing", "Jump landing", 0.9, False, "Standard", 110, "#CDB4DB", "#BDE0FE", "#FFFFFF", "tex_shockwave_ring", "tex_prism_shard", "vfx_mesh_shockwave_ring", False, False, "explosion"),
        (34, "Monster_Double_Jump", "Double jump", 0.8, False, "Lightweight", 105, "#72EFDD", "#56CFE1", "#FFFFFF", "tex_bubble_ring", "tex_star_flare", "vfx_mesh_portal_torus", False, False, "ring"),
        (35, "Monster_Roar_Energy_Wave", "Roar energy wave", 1.6, False, "Heavy", 160, "#FF5400", "#FFBD00", "#FFFFFF", "tex_shockwave_ring", "tex_flame_wisp", "vfx_mesh_shockwave_ring", True, False, "wave"),
        (36, "Monster_Idle_Aura", "Monster idle aura", 0.0, True, "Lightweight", 90, "#70E000", "#9EF01A", "#FFFFFF", "tex_soft_glow", "tex_magic_spark", None, False, False, "aura"),
        (37, "Monster_Breathing_Aura", "Monster breathing aura", 0.0, True, "Lightweight", 90, "#8ECAE6", "#219EBC", "#FFFFFF", "tex_smoke_puff", "tex_soft_glow", None, False, False, "smoke"),
        (38, "Monster_Charging", "Monster charging", 2.0, False, "Standard", 140, "#FF9E00", "#FF0054", "#FFF3B0", "tex_lightning_arc", "tex_magic_spark", "vfx_mesh_vortex_spiral", True, True, "charge"),
        (39, "Monster_Evolution", "Monster evolution", 3.5, False, "Cinematic", 220, "#FFD166", "#4CC9F0", "#FFFFFF", "tex_star_flare", "tex_rune_circle", "vfx_mesh_crown_halo", True, True, "beam"),
        (40, "Monster_Transformation", "Monster transformation", 3.0, False, "Cinematic", 200, "#9B5DE5", "#F15BB5", "#00F5D4", "tex_cosmic_nebula", "tex_shockwave_ring", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (41, "Monster_Teleport", "Monster teleport", 1.1, False, "Standard", 150, "#00F5D4", "#7B2CBF", "#FFFFFF", "tex_lightning_arc", "tex_rune_circle", "vfx_mesh_portal_torus", True, True, "portal"),
        (42, "Monster_Shadow", "Monster shadow", 0.0, True, "Lightweight", 100, "#240046", "#5A189A", "#C77DFF", "tex_smoke_puff", "tex_ghost_wisp", None, False, True, "void"),
        (43, "Monster_Levitation", "Monster levitation", 0.0, True, "Standard", 110, "#48CAE4", "#90E0EF", "#FFFFFF", "tex_rune_circle", "tex_magic_spark", "vfx_mesh_rune_disc", False, False, "rune_aura"),
        (44, "Monster_Wing_Particles", "Monster wing particles", 0.0, True, "Lightweight", 110, "#FFF1A8", "#90E0EF", "#FFFFFF", "tex_feather", "tex_magic_spark", "vfx_mesh_wing_feather", False, True, "feathers"),
        (45, "Monster_Footsteps", "Monster footsteps", 0.5, False, "Lightweight", 75, "#95D5B2", "#74C69D", "#FFFFFF", "tex_rune_circle", "tex_smoke_puff", None, False, False, "dust"),
        (46, "Monster_Dash", "Monster dash", 0.8, False, "Standard", 130, "#00BBF9", "#00F5D4", "#FFFFFF", "tex_trail_ribbon", "tex_shockwave_ring", "vfx_mesh_slash_arc", False, True, "trail"),
        (47, "Monster_Sprint_Burst", "Monster sprint burst", 1.0, False, "Standard", 130, "#FFBE0B", "#FB5607", "#FFFFFF", "tex_flame_wisp", "tex_trail_ribbon", "vfx_mesh_shockwave_ring", False, True, "fire"),
        (48, "Monster_Shield", "Monster shield", 0.0, True, "Standard", 130, "#3A86FF", "#8ECAE6", "#FFFFFF", "tex_rune_circle", "tex_soft_glow", "vfx_mesh_shield_dome", False, False, "dome"),
        (49, "Monster_Healing", "Monster healing", 2.0, False, "Standard", 120, "#38B000", "#9EF01A", "#FFFFFF", "tex_star_flare", "tex_soft_glow", "vfx_mesh_rune_disc", False, False, "aura"),
        (50, "Monster_Rage_Mode", "Monster rage mode", 0.0, True, "Heavy", 160, "#D90429", "#FF5400", "#FFD166", "tex_flame_wisp", "tex_lightning_arc", "vfx_mesh_crown_halo", False, True, "fire"),
        (51, "Monster_Stun", "Monster stun", 2.2, False, "Lightweight", 110, "#FFD60A", "#FFF3B0", "#FFFFFF", "tex_star_flare", "tex_lightning_arc", "vfx_mesh_star_burst", False, True, "orbit"),
        (52, "Monster_Defeat", "Monster defeat", 1.8, False, "Standard", 140, "#6C757D", "#ADB5BD", "#9D4EDD", "tex_smoke_puff", "tex_ghost_wisp", None, False, False, "smoke"),
        (53, "Monster_Resurrection", "Monster resurrection", 2.6, False, "Heavy", 180, "#FFF3B0", "#FFD166", "#72EFDD", "tex_beam_core", "tex_feather", "vfx_mesh_crown_halo", True, False, "beam"),
        (54, "Monster_Level_Up", "Monster level-up", 2.2, False, "Standard", 160, "#FFD166", "#06D6A0", "#FFFFFF", "tex_star_flare", "tex_beam_core", "vfx_mesh_star_burst", True, False, "beam"),
        (55, "Monster_Victory", "Monster victory", 3.0, False, "Heavy", 180, "#FFBE0B", "#FF006E", "#3A86FF", "tex_coin_glint", "tex_rainbow_streak", "vfx_mesh_crown_halo", True, True, "rainbow"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in monster_specs:
        layers = [
            _layer("PrimaryAura", t1, 12 if lp else 0, 0 if lp else 20, 0.5, 1.2, 0.9, 1.9, 0.8, 3.4, c1, c2, 0.9, 1.8, 0.5),
            _layer("DynamicTrail", t2, 14 if lp else 0, 0 if lp else 26, 0.4, 0.9, 0.3, 0.06, 1.8, 6.2, c3, c1, 1.0, 1.0, 1.2),
        ]
        items.append(_fx(idx, eid, name, "Monster", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 10.0, 1.9, "Monster", pstyle))

    # =========================================================================
    # C. RARITY VFX (20) — #56..75 (Distinct architecture per rarity tier!)
    # =========================================================================
    rarity_specs = [
        (56, "Rarity_Common", "Common", 0.0, True, "Lightweight", 70, "#ADB5BD", "#DEE2E6", "#FFFFFF", "tex_soft_glow", "tex_magic_spark", None, False, False, "dust"),
        (57, "Rarity_Uncommon", "Uncommon", 0.0, True, "Lightweight", 85, "#52B788", "#95D5B2", "#D8F3DC", "tex_leaf", "tex_magic_spark", "vfx_mesh_rune_disc", False, False, "aura"),
        (58, "Rarity_Rare", "Rare", 0.0, True, "Lightweight", 100, "#3A86FF", "#90E0EF", "#FFFFFF", "tex_bubble_ring", "tex_star_flare", "vfx_mesh_crystal_cluster", False, True, "crystal"),
        (59, "Rarity_Epic", "Epic", 0.0, True, "Standard", 130, "#9B5DE5", "#F15BB5", "#FFFFFF", "tex_rune_circle", "tex_lightning_arc", "vfx_mesh_portal_torus", False, True, "rune_aura"),
        (60, "Rarity_Legendary", "Legendary", 0.0, True, "Standard", 160, "#FFB703", "#FB8500", "#FFF3B0", "tex_star_flare", "tex_flame_wisp", "vfx_mesh_crown_halo", True, True, "orbit"),
        (61, "Rarity_Mythic", "Mythic", 0.0, True, "Heavy", 190, "#FF006E", "#8338EC", "#FFBE0B", "tex_cosmic_nebula", "tex_lightning_arc", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (62, "Rarity_Divine", "Divine", 0.0, True, "Heavy", 210, "#FFF3B0", "#FFD166", "#FFFFFF", "tex_feather", "tex_beam_core", "vfx_mesh_crown_halo", True, True, "beam"),
        (63, "Rarity_Celestial", "Celestial", 0.0, True, "Heavy", 220, "#4CC9F0", "#7209B7", "#FFF1A8", "tex_cosmic_nebula", "tex_star_flare", "vfx_mesh_aurora_ribbon", True, True, "cosmic"),
        (64, "Rarity_Ancient", "Ancient", 0.0, True, "Heavy", 200, "#D4A373", "#BC6C25", "#FFE699", "tex_rune_circle", "tex_prism_shard", "vfx_mesh_rune_disc", True, False, "rune_aura"),
        (65, "Rarity_Secret", "Secret", 0.0, True, "Cinematic", 250, "#00F5D4", "#7B2CBF", "#10002B", "tex_void_crack", "tex_lightning_arc", "vfx_mesh_black_hole_core", True, True, "void"),
        (66, "Rarity_Rare_Reveal", "Rare reveal", 2.0, False, "Standard", 140, "#3A86FF", "#4CC9F0", "#FFFFFF", "tex_shockwave_ring", "tex_prism_shard", "vfx_mesh_crystal_cluster", True, False, "crystal"),
        (67, "Rarity_Epic_Reveal", "Epic reveal", 2.4, False, "Standard", 160, "#8338EC", "#FF006E", "#FFFFFF", "tex_rune_circle", "tex_lightning_arc", "vfx_mesh_portal_torus", True, True, "portal"),
        (68, "Rarity_Legendary_Reveal", "Legendary reveal", 3.0, False, "Heavy", 200, "#FFD700", "#FF8500", "#FFFFFF", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_crown_halo", True, True, "flash"),
        (69, "Rarity_Mythic_Reveal", "Mythic reveal", 3.4, False, "Cinematic", 240, "#FF006E", "#8338EC", "#FFBE0B", "tex_cosmic_nebula", "tex_lightning_arc", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (70, "Rarity_Divine_Reveal", "Divine reveal", 3.6, False, "Cinematic", 260, "#FFF6CC", "#FFD166", "#FFFFFF", "tex_feather", "tex_beam_core", "vfx_mesh_crown_halo", True, True, "beam"),
        (71, "Rarity_Celestial_Reveal", "Celestial reveal", 3.8, False, "Cinematic", 270, "#4CC9F0", "#B5179E", "#FFF3B0", "tex_cosmic_nebula", "tex_star_flare", "vfx_mesh_star_burst", True, True, "cosmic"),
        (72, "Rarity_Ancient_Reveal", "Ancient reveal", 3.4, False, "Heavy", 240, "#E9C46A", "#E76F51", "#FFF3B0", "tex_rune_circle", "tex_smoke_puff", "vfx_mesh_rune_disc", True, False, "rune_aura"),
        (73, "Rarity_Secret_Reveal", "Secret reveal", 4.2, False, "Cinematic", 300, "#00F5D4", "#9B5DE5", "#000000", "tex_void_crack", "tex_lightning_arc", "vfx_mesh_black_hole_core", True, True, "void"),
        (74, "Rarity_Ultra_Rare_Discovery", "Ultra-rare discovery", 4.5, False, "Cinematic", 320, "#FF007F", "#00F5D4", "#FFE600", "tex_rainbow_streak", "tex_star_flare", "vfx_mesh_star_burst", True, True, "rainbow"),
        (75, "Rarity_First_Ever_Discovery", "First-ever discovery", 5.0, False, "Cinematic", 350, "#FFE600", "#FF006E", "#00F5D4", "tex_star_flare", "tex_rainbow_streak", "vfx_mesh_crown_halo", True, True, "celebration"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in rarity_specs:
        layers = [
            _layer("TierCore", t1, 16 if lp else 0, 0 if lp else 30, 0.8, 1.8, 1.2, 2.8, 0.8, 4.0, c1, c2, 1.0, 1.6, 0.6),
            _layer("TierBurst", t2, 20 if lp else 0, 0 if lp else 45, 0.6, 1.3, 0.4, 0.1, 3.0, 10.0, c3, c1, 1.0, 1.0, 1.5),
            _layer("ShockRing", "tex_shockwave_ring", 2 if lp else 0, 0 if lp else 4, 0.5, 1.0, 0.8, 6.0, 0.1, 0.5, c2, c3, 0.9, 0.4, 0.0),
        ]
        items.append(_fx(idx, eid, name, "Rarity", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 16.0, 2.8, "Rarity", pstyle))

    # =========================================================================
    # D. ELEMENTAL VFX (30) — #76..105
    # =========================================================================
    elemental_specs = [
        (76, "Element_Fire_Aura", "Fire aura", 0.0, True, "Standard", 130, "#FF4800", "#FFB703", "#FFF3B0", "tex_flame_wisp", "tex_smoke_puff", None, False, False, "fire"),
        (77, "Element_Fireball", "Fireball", 1.5, False, "Standard", 150, "#FF5400", "#FF9E00", "#FFFFFF", "tex_flame_wisp", "tex_trail_ribbon", "vfx_mesh_meteor_rock", False, True, "projectile"),
        (78, "Element_Fire_Explosion", "Fire explosion", 1.8, False, "Heavy", 180, "#FF4800", "#FFD166", "#2B2D42", "tex_flame_wisp", "tex_shockwave_ring", "vfx_mesh_shockwave_ring", False, True, "explosion"),
        (79, "Element_Flame_Trail", "Flame trail", 0.0, True, "Lightweight", 120, "#FF6D00", "#FF9E00", "#FFF3B0", "tex_trail_ribbon", "tex_flame_wisp", None, False, True, "trail"),
        (80, "Element_Ice_Aura", "Ice aura", 0.0, True, "Standard", 130, "#90E0EF", "#48CAE4", "#FFFFFF", "tex_snowflake", "tex_soft_glow", "vfx_mesh_ice_spike", False, False, "ice"),
        (81, "Element_Ice_Spikes", "Ice spikes", 1.6, False, "Standard", 150, "#48CAE4", "#CAF0F8", "#FFFFFF", "tex_prism_shard", "tex_snowflake", "vfx_mesh_ice_spike", False, False, "spikes"),
        (82, "Element_Ice_Explosion", "Ice explosion", 1.8, False, "Heavy", 180, "#00B4D8", "#CAF0F8", "#FFFFFF", "tex_prism_shard", "tex_shockwave_ring", "vfx_mesh_ice_spike", False, False, "explosion"),
        (83, "Element_Snowstorm", "Snowstorm", 0.0, True, "Heavy", 180, "#CAF0F8", "#ADE8F4", "#FFFFFF", "tex_snowflake", "tex_smoke_puff", "vfx_mesh_tornado_funnel", False, True, "vortex"),
        (84, "Element_Lightning_Aura", "Lightning aura", 0.0, True, "Standard", 140, "#00F5D4", "#3A86FF", "#FFFFFF", "tex_lightning_arc", "tex_star_flare", "vfx_mesh_lightning_bolt", True, False, "lightning"),
        (85, "Element_Lightning_Strike", "Lightning strike", 1.2, False, "Heavy", 200, "#4CC9F0", "#FFFFFF", "#3A86FF", "tex_lightning_arc", "tex_shockwave_ring", "vfx_mesh_lightning_bolt", True, False, "lightning"),
        (86, "Element_Electric_Projectile", "Electric projectile", 1.3, False, "Standard", 150, "#00BBF9", "#00F5D4", "#FFFFFF", "tex_lightning_arc", "tex_trail_ribbon", "vfx_mesh_lightning_bolt", True, True, "projectile"),
        (87, "Element_Water_Aura", "Water aura", 0.0, True, "Standard", 120, "#0077B6", "#00B4D8", "#CAF0F8", "tex_water_drop", "tex_bubble_ring", None, False, False, "water"),
        (88, "Element_Water_Splash", "Water splash", 1.1, False, "Standard", 130, "#00B4D8", "#90E0EF", "#FFFFFF", "tex_water_drop", "tex_bubble_ring", "vfx_mesh_shockwave_ring", False, False, "water"),
        (89, "Element_Water_Vortex", "Water vortex", 2.4, False, "Heavy", 160, "#0077B6", "#48CAE4", "#CAF0F8", "tex_water_drop", "tex_trail_ribbon", "vfx_mesh_tornado_funnel", False, True, "vortex"),
        (90, "Element_Poison_Cloud", "Poison cloud", 2.8, False, "Standard", 140, "#70E000", "#38B000", "#9D4EDD", "tex_toxic_cloud", "tex_bubble_ring", None, False, False, "smoke"),
        (91, "Element_Toxic_Bubbles", "Toxic bubbles", 0.0, True, "Lightweight", 110, "#9EF01A", "#38B000", "#E0FF99", "tex_bubble_ring", "tex_toxic_cloud", None, False, False, "bubbles"),
        (92, "Element_Nature_Aura", "Nature aura", 0.0, True, "Lightweight", 110, "#52B788", "#95D5B2", "#FFD166", "tex_leaf", "tex_magic_spark", "vfx_mesh_vine_tendril", False, False, "aura"),
        (93, "Element_Leaf_Tornado", "Leaf tornado", 2.5, False, "Heavy", 160, "#40916C", "#95D5B2", "#F4A261", "tex_leaf", "tex_trail_ribbon", "vfx_mesh_tornado_funnel", False, True, "vortex"),
        (94, "Element_Vine_Eruption", "Vine eruption", 2.0, False, "Standard", 140, "#2D6A4F", "#74C69D", "#B7E4C7", "tex_leaf", "tex_magic_spark", "vfx_mesh_vine_tendril", False, False, "spikes"),
        (95, "Element_Earthquake", "Earthquake", 2.2, False, "Heavy", 180, "#8D6E63", "#5D4037", "#FFAB40", "tex_smoke_puff", "tex_shockwave_ring", "vfx_mesh_shockwave_ring", False, False, "ring"),
        (96, "Element_Rock_Explosion", "Rock explosion", 1.6, False, "Heavy", 160, "#795548", "#A1887F", "#FF7043", "tex_prism_shard", "tex_smoke_puff", "vfx_mesh_meteor_rock", False, False, "explosion"),
        (97, "Element_Crystal_Aura", "Crystal aura", 0.0, True, "Standard", 130, "#4CC9F0", "#B5179E", "#FFFFFF", "tex_prism_shard", "tex_star_flare", "vfx_mesh_crystal_cluster", False, False, "crystal"),
        (98, "Element_Crystal_Eruption", "Crystal eruption", 2.0, False, "Heavy", 170, "#7209B7", "#4CC9F0", "#FFFFFF", "tex_prism_shard", "tex_shockwave_ring", "vfx_mesh_crystal_cluster", False, False, "spikes"),
        (99, "Element_Shadow_Aura", "Shadow aura", 0.0, True, "Standard", 130, "#240046", "#7B2CBF", "#E0AAFF", "tex_ghost_wisp", "tex_void_crack", None, False, True, "void"),
        (100, "Element_Dark_Energy_Projectile", "Dark energy projectile", 1.4, False, "Standard", 150, "#3C096C", "#9D4EDD", "#FF006E", "tex_void_crack", "tex_trail_ribbon", "vfx_mesh_black_hole_core", True, True, "projectile"),
        (101, "Element_Cosmic_Aura", "Cosmic aura", 0.0, True, "Standard", 150, "#10002B", "#4CC9F0", "#FFD166", "tex_cosmic_nebula", "tex_star_flare", "vfx_mesh_portal_torus", False, True, "cosmic"),
        (102, "Element_Galaxy_Portal", "Galaxy portal", 3.2, False, "Heavy", 190, "#5A189A", "#4CC9F0", "#FFFFFF", "tex_cosmic_nebula", "tex_rune_circle", "vfx_mesh_portal_torus", True, True, "portal"),
        (103, "Element_Star_Explosion", "Star explosion", 2.0, False, "Heavy", 190, "#FFD166", "#4CC9F0", "#FFFFFF", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_star_burst", True, False, "explosion"),
        (104, "Element_Holy_Light", "Holy light", 2.4, False, "Heavy", 180, "#FFF3B0", "#FFD166", "#FFFFFF", "tex_beam_core", "tex_feather", "vfx_mesh_crown_halo", True, False, "beam"),
        (105, "Element_Rainbow_Energy", "Rainbow energy", 2.5, False, "Heavy", 180, "#FF006E", "#00F5D4", "#FFBE0B", "tex_rainbow_streak", "tex_star_flare", "vfx_mesh_aurora_ribbon", True, True, "rainbow"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in elemental_specs:
        layers = [
            _layer("ElementPrimary", t1, 18 if lp else 0, 0 if lp else 32, 0.5, 1.3, 1.0, 2.5, 1.2, 5.2, c1, c2, 0.95, 1.4, 0.5),
            _layer("ElementDetail", t2, 14 if lp else 0, 0 if lp else 28, 0.4, 1.0, 0.4, 0.12, 2.0, 7.0, c3, c1, 0.9, 1.2, 1.0),
        ]
        items.append(_fx(idx, eid, name, "Elemental", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 14.0, 2.4, "Elemental", pstyle))

    # =========================================================================
    # E. COMBAT VFX (25) — #106..130
    # =========================================================================
    combat_specs = [
        (106, "Combat_Punch_Impact", "Punch impact", 0.6, False, "Lightweight", 100, "#FFE066", "#FF9F1C", "#FFFFFF", "tex_shockwave_ring", "tex_magic_spark", "vfx_mesh_shockwave_ring", False, False, "impact"),
        (107, "Combat_Claw_Impact", "Claw impact", 0.7, False, "Lightweight", 110, "#FF2A54", "#FF8FA3", "#FFFFFF", "tex_trail_ribbon", "tex_magic_spark", "vfx_mesh_slash_arc", False, True, "slash"),
        (108, "Combat_Heavy_Impact", "Heavy impact", 1.0, False, "Standard", 140, "#FF6B35", "#FFD166", "#FFFFFF", "tex_shockwave_ring", "tex_smoke_puff", "vfx_mesh_shockwave_ring", False, False, "explosion"),
        (109, "Combat_Energy_Punch", "Energy punch", 0.9, False, "Standard", 130, "#00BBF9", "#00F5D4", "#FFFFFF", "tex_shockwave_ring", "tex_lightning_arc", "vfx_mesh_star_burst", False, True, "impact"),
        (110, "Combat_Sword_Slash", "Sword slash", 0.7, False, "Lightweight", 120, "#90E0EF", "#48CAE4", "#FFFFFF", "tex_trail_ribbon", "tex_star_flare", "vfx_mesh_slash_arc", False, True, "slash"),
        (111, "Combat_Circular_Slash", "Circular slash", 0.9, False, "Standard", 140, "#F72585", "#7209B7", "#FFFFFF", "tex_trail_ribbon", "tex_shockwave_ring", "vfx_mesh_circular_slash", False, True, "slash"),
        (112, "Combat_Ground_Slam", "Ground slam", 1.4, False, "Heavy", 160, "#E07A5F", "#F2CC8F", "#FFFFFF", "tex_shockwave_ring", "tex_prism_shard", "vfx_mesh_shockwave_ring", False, False, "explosion"),
        (113, "Combat_Shockwave", "Shockwave", 1.2, False, "Standard", 160, "#4CC9F0", "#B8F2E6", "#FFFFFF", "tex_shockwave_ring", "tex_bubble_ring", "vfx_mesh_shockwave_ring", False, False, "ring"),
        (114, "Combat_Projectile_Launch", "Projectile launch", 0.7, False, "Lightweight", 120, "#FFD166", "#FF9E00", "#FFFFFF", "tex_shockwave_ring", "tex_magic_spark", "vfx_mesh_portal_torus", False, True, "ring"),
        (115, "Combat_Projectile_Impact", "Projectile impact", 0.9, False, "Standard", 130, "#FF5400", "#FFD166", "#FFFFFF", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_star_burst", False, False, "impact"),
        (116, "Combat_Magic_Explosion", "Magic explosion", 1.8, False, "Heavy", 170, "#9B5DE5", "#F15BB5", "#00F5D4", "tex_rune_circle", "tex_star_flare", "vfx_mesh_star_burst", True, False, "explosion"),
        (117, "Combat_Critical_Hit", "Critical hit", 1.0, False, "Standard", 150, "#FF0054", "#FFD166", "#FFFFFF", "tex_star_flare", "tex_lightning_arc", "vfx_mesh_star_burst", False, True, "flash"),
        (118, "Combat_Block_Impact", "Block impact", 0.7, False, "Lightweight", 110, "#4EA8DE", "#ADE8F4", "#FFFFFF", "tex_rune_circle", "tex_magic_spark", "vfx_mesh_shield_dome", False, False, "dome"),
        (119, "Combat_Shield_Activation", "Shield activation", 1.2, False, "Standard", 130, "#3A86FF", "#8ECAE6", "#FFFFFF", "tex_rune_circle", "tex_shockwave_ring", "vfx_mesh_shield_dome", False, False, "dome"),
        (120, "Combat_Shield_Break", "Shield break", 1.3, False, "Heavy", 150, "#FF4D6D", "#4CC9F0", "#FFFFFF", "tex_prism_shard", "tex_shockwave_ring", "vfx_mesh_shell_shard", False, False, "shards"),
        (121, "Combat_Energy_Beam", "Energy beam", 1.6, False, "Heavy", 200, "#00F5D4", "#00BBF9", "#FFFFFF", "tex_beam_core", "tex_star_flare", "vfx_mesh_energy_beam", True, True, "beam"),
        (122, "Combat_Lightning_Beam", "Lightning beam", 1.5, False, "Heavy", 200, "#48CAE4", "#FFFFFF", "#3A86FF", "tex_lightning_arc", "tex_beam_core", "vfx_mesh_lightning_bolt", True, True, "lightning"),
        (123, "Combat_Fire_Breath", "Fire breath", 2.0, False, "Heavy", 170, "#FF4800", "#FFB703", "#FFF3B0", "tex_flame_wisp", "tex_smoke_puff", "vfx_mesh_tornado_funnel", False, True, "fire"),
        (124, "Combat_Ice_Breath", "Ice breath", 2.0, False, "Heavy", 170, "#90E0EF", "#48CAE4", "#FFFFFF", "tex_snowflake", "tex_smoke_puff", "vfx_mesh_ice_spike", False, True, "ice"),
        (125, "Combat_Poison_Breath", "Poison breath", 2.0, False, "Standard", 160, "#70E000", "#38B000", "#9D4EDD", "tex_toxic_cloud", "tex_bubble_ring", None, False, True, "smoke"),
        (126, "Combat_Dash_Attack", "Dash attack", 0.9, False, "Standard", 140, "#FFBE0B", "#FF006E", "#FFFFFF", "tex_trail_ribbon", "tex_shockwave_ring", "vfx_mesh_slash_arc", False, True, "slash"),
        (127, "Combat_Stun_Impact", "Stun impact", 1.2, False, "Standard", 130, "#FFD60A", "#FFF3B0", "#FFFFFF", "tex_lightning_arc", "tex_star_flare", "vfx_mesh_star_burst", False, False, "impact"),
        (128, "Combat_Knockback_Impact", "Knockback impact", 1.1, False, "Standard", 150, "#FB5607", "#FFBE0B", "#FFFFFF", "tex_shockwave_ring", "tex_smoke_puff", "vfx_mesh_shockwave_ring", False, True, "wave"),
        (129, "Combat_Ultimate_Ability", "Ultimate ability", 3.2, False, "Cinematic", 250, "#9B5DE5", "#00F5D4", "#FFE600", "tex_rune_circle", "tex_star_flare", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (130, "Combat_Final_Attack_Burst", "Final attack burst", 2.8, False, "Cinematic", 260, "#FF0054", "#FFD166", "#FFFFFF", "tex_shockwave_ring", "tex_beam_core", "vfx_mesh_star_burst", True, True, "explosion"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in combat_specs:
        layers = [
            _layer("CombatStrike", t1, 0, 28, 0.25, 0.75, 1.2, 3.6, 2.5, 9.5, c1, c2, 1.0, 2.5, 0.0),
            _layer("CombatSparks", t2, 0, 36, 0.25, 0.65, 0.35, 0.05, 4.0, 12.0, c3, c1, 1.0, 1.5, 1.2),
        ]
        items.append(_fx(idx, eid, name, "Combat", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 12.0, 2.5, "Combat", pstyle))

    # =========================================================================
    # F. ENVIRONMENT VFX (20) — #131..150
    # =========================================================================
    env_specs = [
        (131, "Env_Magical_Floating_Particles", "Magical floating particles", 0.0, True, "Lightweight", 110, "#9EF01A", "#72EFDD", "#FFFFFF", "tex_magic_spark", "tex_soft_glow", None, False, False, "aura"),
        (132, "Env_Glowing_Mushrooms", "Glowing mushrooms", 0.0, True, "Lightweight", 100, "#38EEFF", "#C77DFF", "#FFFFFF", "tex_magic_spark", "tex_bubble_ring", "vfx_mesh_mushroom_cap", False, False, "mushrooms"),
        (133, "Env_Fireflies", "Fireflies", 0.0, True, "Lightweight", 100, "#B5FF3B", "#FFE66D", "#FFFFFF", "tex_soft_glow", "tex_magic_spark", None, False, True, "fireflies"),
        (134, "Env_Falling_Leaves", "Falling leaves", 0.0, True, "Lightweight", 110, "#F77F00", "#FCBF49", "#D62828", "tex_leaf", "tex_sakura_petal", None, False, False, "leaves"),
        (135, "Env_Snowfall", "Snowfall", 0.0, True, "Lightweight", 130, "#E0FBFC", "#FFFFFF", "#98C1D9", "tex_snowflake", "tex_soft_glow", None, False, False, "snow"),
        (136, "Env_Ashfall", "Ashfall", 0.0, True, "Lightweight", 120, "#495057", "#FF6D00", "#ADB5BD", "tex_smoke_puff", "tex_flame_wisp", None, False, False, "ash"),
        (137, "Env_Falling_Stars", "Falling stars", 0.0, True, "Standard", 180, "#FFF3B0", "#4CC9F0", "#FFFFFF", "tex_star_flare", "tex_trail_ribbon", "vfx_mesh_star_burst", False, True, "stars"),
        (138, "Env_Aurora", "Aurora", 0.0, True, "Standard", 240, "#00F5D4", "#7209B7", "#4CC9F0", "tex_rainbow_streak", "tex_soft_glow", "vfx_mesh_aurora_ribbon", True, False, "rainbow"),
        (139, "Env_Magical_Waterfall", "Magical waterfall", 0.0, True, "Standard", 160, "#4CC9F0", "#90E0EF", "#FFFFFF", "tex_water_drop", "tex_bubble_ring", "vfx_mesh_aurora_ribbon", False, True, "water"),
        (140, "Env_Lava_Bubbles", "Lava bubbles", 0.0, True, "Lightweight", 110, "#FF4800", "#FFB703", "#FFFFFF", "tex_bubble_ring", "tex_flame_wisp", None, False, False, "bubbles"),
        (141, "Env_Lava_Eruption", "Lava eruption", 2.8, False, "Heavy", 190, "#FF4800", "#FF9E00", "#2B2D42", "tex_flame_wisp", "tex_smoke_puff", "vfx_mesh_meteor_rock", False, True, "explosion"),
        (142, "Env_Floating_Crystals", "Floating crystals", 0.0, True, "Standard", 140, "#4CC9F0", "#9B5DE5", "#FFFFFF", "tex_prism_shard", "tex_star_flare", "vfx_mesh_crystal_cluster", False, False, "crystal"),
        (143, "Env_Crystal_Sparkle", "Crystal sparkle", 0.0, True, "Lightweight", 110, "#A8F5FF", "#E0AAFF", "#FFFFFF", "tex_star_flare", "tex_prism_shard", "vfx_mesh_gem_prism", False, False, "crystal"),
        (144, "Env_Ancient_Temple_Energy", "Ancient temple energy", 0.0, True, "Standard", 150, "#E9C46A", "#F4A261", "#FFF3B0", "tex_rune_circle", "tex_beam_core", "vfx_mesh_rune_disc", True, False, "rune_aura"),
        (145, "Env_Haunted_Fog", "Haunted fog", 0.0, True, "Standard", 140, "#5A189A", "#9D4EDD", "#240046", "tex_smoke_puff", "tex_ghost_wisp", None, False, False, "smoke"),
        (146, "Env_Purple_Magical_Mist", "Purple magical mist", 0.0, True, "Lightweight", 130, "#9D4EDD", "#E0AAFF", "#FFFFFF", "tex_smoke_puff", "tex_soft_glow", None, False, False, "smoke"),
        (147, "Env_Portal_Ambience", "Portal ambience", 0.0, True, "Standard", 160, "#48CAE4", "#7209B7", "#FFFFFF", "tex_rune_circle", "tex_magic_spark", "vfx_mesh_portal_torus", False, True, "portal"),
        (148, "Env_Cosmic_Space_Dust", "Cosmic space dust", 0.0, True, "Lightweight", 160, "#7209B7", "#4CC9F0", "#FFF1A8", "tex_cosmic_nebula", "tex_star_flare", None, False, False, "cosmic"),
        (149, "Env_Wind_Particles", "Wind particles", 0.0, True, "Lightweight", 130, "#E0FBFC", "#BDE0FE", "#FFFFFF", "tex_trail_ribbon", "tex_leaf", None, False, True, "trail"),
        (150, "Env_Golden_Atmosphere", "Golden atmosphere", 0.0, True, "Lightweight", 150, "#FFD166", "#FFF3B0", "#FFFFFF", "tex_soft_glow", "tex_coin_glint", None, False, False, "aura"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in env_specs:
        layers = [
            _layer("AmbientPrimary", t1, 10 if lp else 0, 0 if lp else 30, 1.2, 2.8, 0.8, 1.6, 0.4, 2.0, c1, c2, 0.85, 0.8, -0.3 if "Fall" in name or "Snow" in name or "Ash" in name else 0.4),
            _layer("AmbientAccent", t2, 8 if lp else 0, 0 if lp else 20, 0.8, 2.0, 0.3, 0.1, 0.6, 2.6, c3, c1, 0.9, 1.0, 0.2),
        ]
        items.append(_fx(idx, eid, name, "Environment", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 14.0, 1.5, "Environment", pstyle))

    # =========================================================================
    # G. REWARD AND UI VFX (20) — #151..170
    # =========================================================================
    reward_specs = [
        (151, "Reward_Coin_Collection", "Coin collection", 0.9, False, "Lightweight", 80, "#FFD700", "#FFB703", "#FFFFFF", "tex_coin_glint", "tex_star_flare", "vfx_mesh_coin_emblem", False, True, "coins"),
        (152, "Reward_Gem_Collection", "Gem collection", 1.0, False, "Lightweight", 80, "#4CC9F0", "#F72585", "#FFFFFF", "tex_prism_shard", "tex_star_flare", "vfx_mesh_gem_prism", False, True, "crystal"),
        (153, "Reward_Explosion", "Reward explosion", 2.0, False, "Heavy", 140, "#FFD166", "#06D6A0", "#EF476F", "tex_coin_glint", "tex_rainbow_streak", "vfx_mesh_star_burst", False, True, "celebration"),
        (154, "Reward_Daily_Reward", "Daily reward", 2.2, False, "Standard", 120, "#FFD166", "#4CC9F0", "#FFFFFF", "tex_star_flare", "tex_coin_glint", "vfx_mesh_crown_halo", True, False, "flash"),
        (155, "Reward_Quest_Completion", "Quest completion", 2.0, False, "Standard", 120, "#06D6A0", "#FFD166", "#FFFFFF", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_star_burst", False, False, "flash"),
        (156, "Reward_Achievement_Unlock", "Achievement unlock", 2.4, False, "Standard", 130, "#FFB703", "#8338EC", "#FFFFFF", "tex_star_flare", "tex_rainbow_streak", "vfx_mesh_crown_halo", True, False, "celebration"),
        (157, "Reward_Level_Up", "Level-up", 2.2, False, "Standard", 140, "#00F5D4", "#FFD166", "#FFFFFF", "tex_beam_core", "tex_star_flare", "vfx_mesh_rune_disc", True, False, "beam"),
        (158, "Reward_XP_Gain", "XP gain", 0.8, False, "Lightweight", 80, "#38B000", "#9EF01A", "#FFFFFF", "tex_magic_spark", "tex_soft_glow", None, False, True, "aura"),
        (159, "Reward_Rebirth_Activation", "Rebirth activation", 3.0, False, "Heavy", 180, "#9B5DE5", "#00F5D4", "#FFFFFF", "tex_rune_circle", "tex_cosmic_nebula", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (160, "Reward_Rebirth_Celebration", "Rebirth celebration", 3.6, False, "Cinematic", 220, "#FF006E", "#FFD166", "#00F5D4", "tex_rainbow_streak", "tex_star_flare", "vfx_mesh_crown_halo", True, True, "celebration"),
        (161, "Reward_Lucky_Boost", "Lucky boost", 0.0, True, "Lightweight", 100, "#38B000", "#FFD166", "#FFFFFF", "tex_star_flare", "tex_leaf", "vfx_mesh_rune_disc", False, False, "aura"),
        (162, "Reward_Luck_Activation", "Luck activation", 1.8, False, "Standard", 120, "#52B788", "#FFE66D", "#FFFFFF", "tex_shockwave_ring", "tex_star_flare", "vfx_mesh_star_burst", False, False, "flash"),
        (163, "Reward_Speed_Boost", "Speed boost", 0.0, True, "Lightweight", 100, "#00BBF9", "#00F5D4", "#FFFFFF", "tex_trail_ribbon", "tex_lightning_arc", None, False, True, "trail"),
        (164, "Reward_Power_Boost", "Power boost", 0.0, True, "Standard", 110, "#FF4800", "#FFD166", "#FFFFFF", "tex_flame_wisp", "tex_star_flare", "vfx_mesh_shockwave_ring", False, True, "fire"),
        (165, "Reward_Purchase_Success", "Purchase success", 1.4, False, "Lightweight", 90, "#06D6A0", "#FFD166", "#FFFFFF", "tex_coin_glint", "tex_star_flare", "vfx_mesh_coin_emblem", False, False, "coins"),
        (166, "Reward_Item_Unlock", "Item unlock", 1.8, False, "Standard", 100, "#4CC9F0", "#FFD166", "#FFFFFF", "tex_star_flare", "tex_prism_shard", "vfx_mesh_gem_prism", False, False, "crystal"),
        (167, "Reward_New_Monster_Unlocked", "New monster unlocked", 2.8, False, "Heavy", 150, "#FFBE0B", "#FF006E", "#4CC9F0", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_crown_halo", True, True, "celebration"),
        (168, "Reward_Collection_Completion", "Collection completion", 4.0, False, "Cinematic", 220, "#FFD700", "#FF006E", "#00F5D4", "tex_rainbow_streak", "tex_coin_glint", "vfx_mesh_crown_halo", True, True, "celebration"),
        (169, "UI_Button_Hover", "Button hover", 0.0, True, "Lightweight", 40, "#72EFDD", "#4CC9F0", "#FFFFFF", "tex_soft_glow", "tex_magic_spark", None, False, False, "aura"),
        (170, "UI_Button_Click", "Button click", 0.45, False, "Lightweight", 40, "#FFD166", "#FFFFFF", "#4CC9F0", "tex_shockwave_ring", "tex_star_flare", "vfx_mesh_shockwave_ring", False, False, "ring"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in reward_specs:
        layers = [
            _layer("RewardBurst", t1, 10 if lp else 0, 0 if lp else 24, 0.4, 1.0, 0.7, 1.6, 1.5, 5.5, c1, c2, 1.0, 1.8, 1.5),
            _layer("GlintSparkles", t2, 12 if lp else 0, 0 if lp else 30, 0.3, 0.9, 0.3, 0.05, 2.0, 7.5, c3, c1, 1.0, 1.2, 2.0),
        ]
        items.append(_fx(idx, eid, name, "RewardUI", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 9.0, 2.0, "Reward", pstyle))

    # =========================================================================
    # H. SPECIAL VFX (15) — #171..185
    # =========================================================================
    special_specs = [
        (171, "Special_Secret_Portal", "Secret portal", 0.0, True, "Heavy", 220, "#00F5D4", "#7B2CBF", "#10002B", "tex_rune_circle", "tex_void_crack", "vfx_mesh_portal_torus", True, True, "portal"),
        (172, "Special_Divine_Portal", "Divine portal", 0.0, True, "Heavy", 240, "#FFF3B0", "#FFD166", "#FFFFFF", "tex_beam_core", "tex_feather", "vfx_mesh_portal_torus", True, True, "beam"),
        (173, "Special_Celestial_Portal", "Celestial portal", 0.0, True, "Heavy", 250, "#4CC9F0", "#9B5DE5", "#FFF1A8", "tex_cosmic_nebula", "tex_star_flare", "vfx_mesh_portal_torus", True, True, "cosmic"),
        (174, "Special_Ancient_Awakening", "Ancient awakening", 3.8, False, "Cinematic", 260, "#E9C46A", "#FF9F1C", "#FFFFFF", "tex_rune_circle", "tex_beam_core", "vfx_mesh_rune_disc", True, True, "rune_aura"),
        (175, "Special_Time_Distortion", "Time distortion", 3.2, False, "Heavy", 220, "#F5C54C", "#4CC9F0", "#FFFFFF", "tex_rune_circle", "tex_shockwave_ring", "vfx_mesh_vortex_spiral", True, True, "vortex"),
        (176, "Special_Dimensional_Rift", "Dimensional rift", 3.5, False, "Cinematic", 250, "#B5179E", "#4CC9F0", "#000000", "tex_void_crack", "tex_lightning_arc", "vfx_mesh_black_hole_core", True, True, "void"),
        (177, "Special_Black_Hole", "Black hole", 4.0, False, "Cinematic", 280, "#240046", "#9D4EDD", "#FF6D00", "tex_cosmic_nebula", "tex_void_crack", "vfx_mesh_black_hole_core", True, True, "void"),
        (178, "Special_Meteor_Shower", "Meteor shower", 4.0, False, "Cinematic", 300, "#FF5400", "#FFD166", "#2B2D42", "tex_flame_wisp", "tex_trail_ribbon", "vfx_mesh_meteor_rock", False, True, "meteor"),
        (179, "Special_Rainbow_Vortex", "Rainbow vortex", 3.6, False, "Cinematic", 260, "#FF006E", "#00F5D4", "#FFE600", "tex_rainbow_streak", "tex_star_flare", "vfx_mesh_vortex_spiral", True, True, "rainbow"),
        (180, "Special_World_Transformation", "World transformation", 5.0, False, "Cinematic", 350, "#4CC9F0", "#FFD166", "#FF006E", "tex_shockwave_ring", "tex_rainbow_streak", "vfx_mesh_aurora_ribbon", True, True, "celebration"),
        (181, "Special_Boss_Entrance", "Boss entrance", 3.8, False, "Cinematic", 300, "#D90429", "#FF5400", "#FFD166", "tex_shockwave_ring", "tex_lightning_arc", "vfx_mesh_crown_halo", True, True, "explosion"),
        (182, "Special_Boss_Defeat", "Boss defeat", 4.2, False, "Cinematic", 300, "#FF006E", "#FFD166", "#FFFFFF", "tex_star_flare", "tex_shockwave_ring", "vfx_mesh_star_burst", True, True, "explosion"),
        (183, "Special_Rare_Event_Announcement", "Rare event announcement", 3.4, False, "Heavy", 260, "#7209B7", "#4CC9F0", "#FFD166", "tex_beam_core", "tex_star_flare", "vfx_mesh_crown_halo", True, False, "beam"),
        (184, "Special_Global_Discovery", "Global discovery", 4.5, False, "Cinematic", 350, "#00F5D4", "#FFD166", "#FF006E", "tex_star_flare", "tex_rainbow_streak", "vfx_mesh_star_burst", True, True, "celebration"),
        (185, "Special_Ultimate_Legendary_Celebration", "Ultimate legendary celebration", 5.5, False, "Cinematic", 380, "#FFD700", "#FF006E", "#00F5D4", "tex_rainbow_streak", "tex_star_flare", "vfx_mesh_crown_halo", True, True, "celebration"),
    ]
    for idx, eid, name, dur, lp, perf, dist, c1, c2, c3, t1, t2, mesh, bm, tr, pstyle in special_specs:
        layers = [
            _layer("SpecialCore", t1, 20 if lp else 0, 0 if lp else 40, 0.9, 2.2, 1.5, 3.8, 1.2, 6.0, c1, c2, 1.0, 1.4, 0.6),
            _layer("SpecialAccents", t2, 22 if lp else 0, 0 if lp else 55, 0.6, 1.6, 0.5, 0.12, 3.0, 11.0, c3, c1, 1.0, 1.0, 1.4),
            _layer("SpecialWave", "tex_shockwave_ring", 2 if lp else 0, 0 if lp else 5, 0.6, 1.2, 1.0, 8.0, 0.2, 0.6, c2, c3, 0.95, 0.4, 0.0),
        ]
        items.append(_fx(idx, eid, name, "Special", dur, lp, perf, dist, c1, c2, c3, layers, mesh, bm, tr, 20.0, 3.2, "Special", pstyle))

    return items


VFX_CATALOG = _build_catalog()

# Friendly aliases matching prompt call examples & common shorthand
VFX_ALIASES = {
    "Egg_Legendary_Hatch": "Rarity_Legendary_Reveal",
    "Egg_Mythic_Hatch": "Rarity_Mythic_Reveal",
    "Egg_Secret_Hatch": "Rarity_Secret_Reveal",
    "Monster_Run_Dust": "Monster_Running_Dust",
    "Monster_Walk_Dust": "Monster_Walking_Dust",
    "Element_Fire_Explosion": "Element_Fire_Explosion",
}
