"""Master 600-Pet Catalog & Egg-to-Pet Design Mapper for Roblox Pets Collection.

Reads the existing 50 egg varieties / 560 egg instances from scripts/egg_catalog.py
(read-only) and assigns 560 egg-matched pets + 40 exclusive bonus pets = 600 unique pets,
strictly satisfying the exact 9-tier personality quota:
  Cute and adorable            :  90
  Cool and fierce              :  90
  Dangerous predator creatures : 100
  Dragons and mythical beasts  :  90
  Magical and mystical         :  70
  Elemental creatures          :  60
  Dark and terrifying          :  50
  Divine and celestial         :  30
  Secret and exclusive         :  20
  TOTAL                        : 600
"""

import colorsys
import json
import os
import sys

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(THIS_DIR, "..", ".."))
ROOT_SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if ROOT_SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, ROOT_SCRIPTS_DIR)

from egg_catalog import EGG_CATALOG, build_full_instance_list  # noqa: E402


PERSONALITY_QUOTAS = {
    "Cute and adorable": 90,
    "Cool and fierce": 90,
    "Dangerous predator creatures": 100,
    "Dragons and mythical beasts": 90,
    "Magical and mystical creatures": 70,
    "Elemental creatures": 60,
    "Dark and terrifying creatures": 50,
    "Divine and celestial creatures": 30,
    "Secret and exclusive creatures": 20,
}

PERSONALITY_ORDER = list(PERSONALITY_QUOTAS.keys())

RARITY_TIERS = [
    "Common",
    "Uncommon",
    "Rare",
    "Epic",
    "Legendary",
    "Mythic",
    "Divine",
    "Celestial",
    "Secret",
    "Exclusive",
]

SPECIAL_VARIANTS = ["Normal", "Shiny", "Golden", "Rainbow", "Dark", "Radiant", "Ancient"]

# 36+ Species Blueprints covering 8 anatomies & 5th species-specific locomotion clips
SPECIES_CATALOG = {
    # Cute & Expressive Companions
    "bunny": {
        "label": "Bunny", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "floppy_long", "horn": "none", "tail": "pom", "wing": "none",
        "mouth": "cute_smile", "eye": "cute_sparkle", "torso": (0.85, 0.95, 0.90), "head": 1.15, "scale": 0.92,
    },
    "fox": {
        "label": "Fox", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "pointed_fox", "horn": "none", "tail": "bushy_twin", "wing": "none",
        "mouth": "snout_grin", "eye": "cute_sparkle", "torso": (0.88, 1.08, 0.86), "head": 1.05, "scale": 0.96,
    },
    "cat": {
        "label": "Kitten", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "pointed_cat", "horn": "none", "tail": "curled_plume", "wing": "none",
        "mouth": "cute_smile", "eye": "cute_sparkle", "torso": (0.82, 0.96, 0.85), "head": 1.12, "scale": 0.90,
    },
    "puppy": {
        "label": "Pup", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "floppy_short", "horn": "none", "tail": "wag_plume", "wing": "none",
        "mouth": "snout_grin", "eye": "cute_sparkle", "torso": (0.90, 1.02, 0.90), "head": 1.10, "scale": 0.95,
    },
    "bear_cub": {
        "label": "Cub", "anatomy": "biped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "round_bear", "horn": "none", "tail": "pom", "wing": "none",
        "mouth": "cute_smile", "eye": "cute_sparkle", "torso": (1.08, 0.98, 1.04), "head": 1.12, "scale": 1.02,
    },
    "penguin": {
        "label": "Penguin", "anatomy": "biped_pet", "locomotion": "Ground", "move5": "Hover",
        "surface": "feathers", "ear": "tufts", "horn": "none", "tail": "stub_fan", "wing": "flipper",
        "mouth": "beak_short", "eye": "cute_sparkle", "torso": (1.02, 0.95, 1.08), "head": 1.04, "scale": 0.95,
    },
    "axolotl": {
        "label": "Axolotl", "anatomy": "aquatic_swim", "locomotion": "Swim", "move5": "Swim",
        "surface": "slime", "ear": "frill_gills", "horn": "none", "tail": "fin_paddle", "wing": "none",
        "mouth": "cute_smile", "eye": "cute_sparkle", "torso": (0.94, 1.16, 0.84), "head": 1.14, "scale": 0.94,
    },
    "slime": {
        "label": "Slime", "anatomy": "floating_mystic", "locomotion": "Hover", "move5": "Hover",
        "surface": "slime", "ear": "none", "horn": "gem_crest", "tail": "none", "wing": "none",
        "mouth": "cute_smile", "eye": "cute_sparkle", "torso": (1.16, 1.12, 0.92), "head": 0.95, "scale": 0.88,
    },
    # Cool & Fierce Warriors
    "wolf": {
        "label": "Wolf", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "pointed_tall", "horn": "brow_spikes", "tail": "bushy_long", "wing": "none",
        "mouth": "fanged_snarl", "eye": "fierce_slit", "torso": (0.96, 1.20, 0.94), "head": 1.00, "scale": 1.08,
    },
    "lion": {
        "label": "Lion", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "round_mane", "horn": "mane_crown", "tail": "tufted_whip", "wing": "none",
        "mouth": "fanged_snarl", "eye": "fierce_slit", "torso": (1.06, 1.20, 1.00), "head": 1.08, "scale": 1.12,
    },
    "tiger": {
        "label": "Tiger", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "pointed_cat", "horn": "cheek_blades", "tail": "whip_long", "wing": "none",
        "mouth": "fanged_snarl", "eye": "fierce_slit", "torso": (1.00, 1.22, 0.94), "head": 1.02, "scale": 1.10,
    },
    "panther": {
        "label": "Panther", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "fur", "ear": "pointed_cat", "horn": "sweep_horns", "tail": "whip_long", "wing": "none",
        "mouth": "fanged_snarl", "eye": "glowing_slit", "torso": (0.92, 1.24, 0.88), "head": 0.98, "scale": 1.08,
    },
    "eagle": {
        "label": "Eagle", "anatomy": "avian_winged", "locomotion": "Fly", "move5": "Fly",
        "surface": "feathers", "ear": "crest_plume", "horn": "none", "tail": "fan_feathers", "wing": "feathered_wide",
        "mouth": "beak_hooked", "eye": "fierce_slit", "torso": (0.94, 0.96, 1.04), "head": 0.98, "scale": 1.06,
    },
    "owl": {
        "label": "Owl", "anatomy": "avian_winged", "locomotion": "Fly", "move5": "Fly",
        "surface": "feathers", "ear": "tufts", "horn": "brow_feathers", "tail": "fan_feathers", "wing": "feathered_wide",
        "mouth": "beak_short", "eye": "big_mystic", "torso": (1.04, 0.96, 1.02), "head": 1.14, "scale": 1.00,
    },
    "raven": {
        "label": "Raven", "anatomy": "avian_winged", "locomotion": "Fly", "move5": "Fly",
        "surface": "feathers", "ear": "none", "horn": "obsidian_crest", "tail": "bladed_feathers", "wing": "feathered_sharp",
        "mouth": "beak_long", "eye": "glowing_slit", "torso": (0.88, 0.98, 1.00), "head": 0.98, "scale": 1.02,
    },
    # Dangerous Predators
    "shark": {
        "label": "Shark", "anatomy": "aquatic_swim", "locomotion": "Swim", "move5": "Swim",
        "surface": "scales", "ear": "fin_crest", "horn": "dorsal_blade", "tail": "shark_fluke", "wing": "pectoral_fins",
        "mouth": "jaws_teeth", "eye": "fierce_slit", "torso": (1.02, 1.32, 0.96), "head": 1.12, "scale": 1.14,
    },
    "dolphin": {
        "label": "Dolphin", "anatomy": "aquatic_swim", "locomotion": "Swim", "move5": "Swim",
        "surface": "organic_skin", "ear": "none", "horn": "dorsal_fin", "tail": "dolphin_fluke", "wing": "pectoral_fins",
        "mouth": "snout_grin", "eye": "cute_sparkle", "torso": (0.94, 1.28, 0.92), "head": 1.04, "scale": 1.04,
    },
    "turtle": {
        "label": "Tortoise", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "scales", "ear": "none", "horn": "shell_spikes", "tail": "stub_armored", "wing": "none",
        "mouth": "beak_hooked", "eye": "fierce_slit", "torso": (1.30, 1.24, 1.08), "head": 0.92, "scale": 1.08,
    },
    "crocodile": {
        "label": "Croc", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Swim",
        "surface": "scales", "ear": "ridge_plates", "horn": "scute_ridge", "tail": "armored_whip", "wing": "none",
        "mouth": "jaws_teeth", "eye": "fierce_slit", "torso": (1.02, 1.36, 0.80), "head": 1.18, "scale": 1.16,
    },
    "serpent": {
        "label": "Serpent", "anatomy": "serpent_coil", "locomotion": "Ground", "move5": "Slither",
        "surface": "scales", "ear": "cobra_hood", "horn": "twin_fang_horns", "tail": "rattle_blade", "wing": "none",
        "mouth": "jaws_teeth", "eye": "fierce_slit", "torso": (0.86, 1.12, 0.86), "head": 1.08, "scale": 1.10,
    },
    "spider": {
        "label": "Arachnid", "anatomy": "arachnid_multi", "locomotion": "Ground", "move5": "Pounce",
        "surface": "chitin", "ear": "palps", "horn": "mandibles", "tail": "abdomen_bulb", "wing": "none",
        "mouth": "jaws_teeth", "eye": "multi_spider", "torso": (1.08, 1.12, 0.88), "head": 0.96, "scale": 1.08,
    },
    "scorpion": {
        "label": "Scorpion", "anatomy": "arachnid_multi", "locomotion": "Ground", "move5": "Pounce",
        "surface": "chitin", "ear": "pincer_horns", "horn": "crest_plates", "tail": "stinger_tail", "wing": "none",
        "mouth": "jaws_teeth", "eye": "multi_spider", "torso": (1.06, 1.18, 0.86), "head": 0.98, "scale": 1.14,
    },
    # Dragons & Mythical
    "dragon": {
        "label": "Dragon", "anatomy": "dragon_pet", "locomotion": "Fly", "move5": "Fly",
        "surface": "scales", "ear": "frill_fins", "horn": "dragon_swept", "tail": "spade_tail", "wing": "dragon_bat",
        "mouth": "jaws_teeth", "eye": "fierce_slit", "torso": (1.04, 1.18, 1.02), "head": 1.08, "scale": 1.18,
    },
    "wyvern": {
        "label": "Wyvern", "anatomy": "dragon_pet", "locomotion": "Fly", "move5": "Fly",
        "surface": "scales", "ear": "barb_fins", "horn": "curved_ram", "tail": "barbed_whip", "wing": "dragon_razor",
        "mouth": "jaws_teeth", "eye": "glowing_slit", "torso": (0.96, 1.14, 0.98), "head": 1.06, "scale": 1.16,
    },
    "griffin": {
        "label": "Griffin", "anatomy": "dragon_pet", "locomotion": "Fly", "move5": "Fly",
        "surface": "feathers", "ear": "tufts", "horn": "crest_plume", "tail": "tufted_whip", "wing": "feathered_wide",
        "mouth": "beak_hooked", "eye": "fierce_slit", "torso": (1.04, 1.18, 1.02), "head": 1.04, "scale": 1.15,
    },
    "phoenix": {
        "label": "Phoenix", "anatomy": "avian_winged", "locomotion": "Fly", "move5": "Fly",
        "surface": "feathers", "ear": "flame_plumes", "horn": "solar_crown", "tail": "ribbon_plumes", "wing": "flame_wings",
        "mouth": "beak_hooked", "eye": "glowing_divine", "torso": (0.94, 0.98, 1.06), "head": 1.02, "scale": 1.14,
    },
    "unicorn": {
        "label": "Unicorn", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Fly",
        "surface": "fur", "ear": "pointed_tall", "horn": "unicorn_spiral", "tail": "flowing_mane", "wing": "celestial_mini",
        "mouth": "snout_grin", "eye": "big_mystic", "torso": (0.94, 1.18, 1.02), "head": 1.02, "scale": 1.10,
    },
    # Magical, Elemental, Mechanical, Dark, Divine & Original Species
    "golem": {
        "label": "Golem", "anatomy": "biped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "stone", "ear": "shoulder_boulders", "horn": "crystal_crown", "tail": "none", "wing": "none",
        "mouth": "rune_grille", "eye": "glowing_rune", "torso": (1.30, 1.06, 1.18), "head": 0.94, "scale": 1.20,
    },
    "elemental": {
        "label": "Elemental", "anatomy": "floating_mystic", "locomotion": "Hover", "move5": "Hover",
        "surface": "crystal", "ear": "orbit_shards", "horn": "elemental_crown", "tail": "vortex_wisp", "wing": "energy_blades",
        "mouth": "rune_grille", "eye": "glowing_divine", "torso": (1.06, 1.04, 1.14), "head": 1.02, "scale": 1.12,
    },
    "crystal_beast": {
        "label": "Crystallid", "anatomy": "quadruped_pet", "locomotion": "Ground", "move5": "Pounce",
        "surface": "crystal", "ear": "crystal_ears", "horn": "crystal_cluster", "tail": "prism_tail", "wing": "crystal_fins",
        "mouth": "jaws_teeth", "eye": "glowing_rune", "torso": (1.02, 1.16, 1.02), "head": 1.04, "scale": 1.10,
    },
    "demon": {
        "label": "Fiend", "anatomy": "biped_pet", "locomotion": "Ground", "move5": "Fly",
        "surface": "scales", "ear": "pointed_demon", "horn": "demon_spiral", "tail": "spade_tail", "wing": "dragon_bat",
        "mouth": "jaws_teeth", "eye": "glowing_void", "torso": (1.06, 1.02, 1.12), "head": 1.05, "scale": 1.14,
    },
    "wraith": {
        "label": "Phantom", "anatomy": "floating_mystic", "locomotion": "Hover", "move5": "Hover",
        "surface": "cosmic", "ear": "hood_wisps", "horn": "cursed_crown", "tail": "tattered_wisp", "wing": "shadow_ribbons",
        "mouth": "jaws_teeth", "eye": "glowing_void", "torso": (0.98, 0.96, 1.16), "head": 1.06, "scale": 1.10,
    },
    "cosmic_alien": {
        "label": "Starling", "anatomy": "floating_mystic", "locomotion": "Hover", "move5": "Hover",
        "surface": "cosmic", "ear": "antennae_orbs", "horn": "halo_ring", "tail": "orbit_ring", "wing": "galaxy_fins",
        "mouth": "cute_smile", "eye": "multi_cosmic", "torso": (0.96, 0.96, 1.06), "head": 1.18, "scale": 1.04,
    },
    "mecha": {
        "label": "Mecha-Bot", "anatomy": "biped_pet", "locomotion": "Ground", "move5": "Hover",
        "surface": "metal_armor", "ear": "comms_fins", "horn": "sensor_crest", "tail": "power_cable", "wing": "jet_thrusters",
        "mouth": "visor_grille", "eye": "cyber_visor", "torso": (1.12, 1.04, 1.10), "head": 1.04, "scale": 1.10,
    },
    "flora_sprite": {
        "label": "Bloomling", "anatomy": "biped_pet", "locomotion": "Ground", "move5": "Hover",
        "surface": "organic_skin", "ear": "leaf_ears", "horn": "flower_crown", "tail": "vine_sprout", "wing": "leaf_wings",
        "mouth": "cute_smile", "eye": "cute_sparkle", "torso": (0.92, 0.94, 0.98), "head": 1.14, "scale": 0.94,
    },
    "seraph_guardian": {
        "label": "Seraph", "anatomy": "dragon_pet", "locomotion": "Fly", "move5": "Fly",
        "surface": "metal_armor", "ear": "angel_fins", "horn": "divine_halo", "tail": "radiant_ribbon", "wing": "seraph_quad",
        "mouth": "noble_calm", "eye": "glowing_divine", "torso": (1.02, 1.10, 1.14), "head": 1.04, "scale": 1.24,
    },
}

# Personality -> Candidate species pools & adjective flavor pools (guarantees visual alignment)
PERSONALITY_SPECIES = {
    "Cute and adorable": ["bunny", "fox", "cat", "puppy", "bear_cub", "penguin", "axolotl", "slime", "flora_sprite", "dolphin"],
    "Cool and fierce": ["wolf", "lion", "tiger", "panther", "eagle", "owl", "raven", "mecha", "unicorn"],
    "Dangerous predator creatures": ["shark", "crocodile", "serpent", "spider", "scorpion", "tiger", "panther", "wolf", "turtle"],
    "Dragons and mythical beasts": ["dragon", "wyvern", "griffin", "phoenix", "unicorn", "serpent"],
    "Magical and mystical creatures": ["owl", "axolotl", "fox", "unicorn", "flora_sprite", "crystal_beast", "cosmic_alien", "slime"],
    "Elemental creatures": ["elemental", "golem", "crystal_beast", "phoenix", "shark", "wolf", "serpent"],
    "Dark and terrifying creatures": ["demon", "wraith", "spider", "scorpion", "raven", "serpent", "panther", "dragon"],
    "Divine and celestial creatures": ["seraph_guardian", "phoenix", "unicorn", "eagle", "dragon", "elemental"],
    "Secret and exclusive creatures": ["seraph_guardian", "dragon", "wyvern", "wraith", "cosmic_alien", "elemental", "griffin"],
}

PERSONALITY_PREFIXES = {
    "Cute and adorable": ["Pebble", "Mochi", "Pip", "Clover", "Dew", "Snuggle", "Sprout", "Bubble", "Bramble", "Nibble", "Cuddle", "Breeze"],
    "Cool and fierce": ["Raze", "Blitz", "Talon", "Fang", "Valor", "Striker", "Vanguard", "Apex", "Zephyr", "Gale", "Fury", "Storm"],
    "Dangerous predator creatures": ["Dread", "Ripjaw", "Venom", "Ravage", "Razor", "Gorgon", "Cinder", "Maul", "Viper", "Serrated", "Crusher", "Grim"],
    "Dragons and mythical beasts": ["Pyre", "Aether", "Myth", "Draco", "Wyrm", "Ignis", "Tempest", "Sovereign", "Elder", "Cinderwing", "Scale", "Legend"],
    "Magical and mystical creatures": ["Arcana", "Runic", "Wisp", "Lumen", "Myst", "Fae", "Enigma", "Hex", "Chant", "Glimmer", "Mirage", "Oracle"],
    "Elemental creatures": ["Magma", "Glacier", "Volt", "Terra", "Tidal", "Gale", "Ember", "Frost", "Quake", "Plasma", "Torrent", "Crystal"],
    "Dark and terrifying creatures": ["Nightmare", "Abyss", "Nether", "Blight", "Umbra", "Hollow", "Grimfang", "Nocturne", "Malice", "Hexclaw", "Dusk", "Vex"],
    "Divine and celestial creatures": ["Solarius", "Seraphic", "Astral", "Aurelia", "Radiant", "Hallowed", "Empyrean", "Zenith", "Celeste", "Dawn"],
    "Secret and exclusive creatures": ["Omega", "Chrono", "Genesis", "Singularity", "Paradox", "Eclipse", "Eternity", "Origin", "Null", "Transcendent"],
}

# 40 Exclusive Bonus Pets (100% distinct apex designs)
EXCLUSIVE_BONUS_SPECS = [
    ("Astral Seraph Griffin", "Divine and celestial creatures", "seraph_guardian", "Celestial", "#F7E199", "#FFF8D6", "#64E3FF", "halos_and_runes"),
    ("Voidreaver Leviathan", "Secret and exclusive creatures", "shark", "Secret", "#1D0E33", "#6B21A8", "#C084FC", "void_rifts"),
    ("Chronos Sun Sphinx", "Divine and celestial creatures", "lion", "Divine", "#D9A441", "#FFF1A8", "#38BDF8", "clockwork_halos"),
    ("Prismatic Crystal Hydra", "Dragons and mythical beasts", "dragon", "Mythic", "#5EEAD4", "#E879F9", "#FDE047", "prism_facets"),
    ("Obsidian Shadow King", "Dark and terrifying creatures", "demon", "Exclusive", "#12101A", "#3B0764", "#FB7185", "shadow_crown"),
    ("Solaris Phoenix Empress", "Divine and celestial creatures", "phoenix", "Celestial", "#FF6B1A", "#FACC15", "#FFF7ED", "solar_flares"),
    ("Aetherial Nine-Tail Kitsune", "Magical and mystical creatures", "fox", "Mythic", "#93C5FD", "#F5D0FE", "#FDE047", "spirit_orbs"),
    ("Omega Singularity Wyrm", "Secret and exclusive creatures", "wyvern", "Secret", "#090D16", "#6366F1", "#22D3EE", "singularity_rings"),
    ("Tempest Thunder Roc", "Elemental creatures", "eagle", "Legendary", "#1E3A8A", "#93C5FD", "#FDE047", "lightning_arcs"),
    ("Frozen Monarch Direwolf", "Cool and fierce", "wolf", "Mythic", "#0EA5E9", "#E0F2FE", "#67E8F9", "frost_spikes"),
    ("Abyssal Kraken Sovereign", "Dangerous predator creatures", "axolotl", "Mythic", "#0F172A", "#0284C7", "#2DD4BF", "biolum_trench"),
    ("Emerald Worldtree Stag", "Magical and mystical creatures", "unicorn", "Divine", "#065F46", "#A7F3D0", "#FDE047", "living_antlers"),
    ("Inferno Overlord Behemoth", "Dangerous predator creatures", "golem", "Legendary", "#450A0A", "#F97316", "#FACC15", "magma_core"),
    ("Cybernetic Valkyrie Falcon", "Cool and fierce", "mecha", "Exclusive", "#1E293B", "#06B6D4", "#F43F5E", "neon_circuits"),
    ("Galactic Nebula Owl", "Magical and mystical creatures", "owl", "Celestial", "#311042", "#A855F7", "#38BDF8", "starfield_plumes"),
    ("Bloodmoon Sabretooth", "Dark and terrifying creatures", "tiger", "Mythic", "#3B0A18", "#DC2626", "#FDA4AF", "crimson_eclipse"),
    ("Golden Emperor Dragon", "Dragons and mythical beasts", "dragon", "Divine", "#B45309", "#FCD34D", "#FEF08A", "imperial_scales"),
    ("Quantum Void Scorpion", "Dangerous predator creatures", "scorpion", "Exclusive", "#0F172A", "#14B8A6", "#A855F7", "quantum_lattice"),
    ("Sakura Spirit Bunny", "Cute and adorable", "bunny", "Mythic", "#F472B6", "#FCE7F3", "#FDE68A", "blossom_petals"),
    ("Crystalline Glacial Drake", "Elemental creatures", "wyvern", "Celestial", "#0284C7", "#BAE6FD", "#FFFFFF", "diamond_shards"),
    ("Pharaoh Anubis Guardian", "Divine and celestial creatures", "wolf", "Divine", "#111827", "#F59E0B", "#38BDF8", "hieroglyph_gold"),
    ("Blightweaver Dread Spider", "Dark and terrifying creatures", "spider", "Secret", "#1A0B2E", "#4ADE80", "#A855F7", "toxic_ichor"),
    ("Rainbow Prism Unicorn", "Cute and adorable", "unicorn", "Celestial", "#EC4899", "#38BDF8", "#FDE047", "spectrum_aura"),
    ("Clockwork Chrono Golem", "Elemental creatures", "golem", "Legendary", "#78350F", "#F59E0B", "#67E8F9", "brass_gears"),
    ("Celestial Starlight Dolphin", "Divine and celestial creatures", "dolphin", "Celestial", "#1D4ED8", "#93C5FD", "#FEF08A", "constellation"),
    ("Netherworld Cerberus Hound", "Dark and terrifying creatures", "wolf", "Secret", "#18181B", "#EF4444", "#FB923C", "hellfire_runes"),
    ("Mecha Titan Rex", "Dangerous predator creatures", "crocodile", "Exclusive", "#334155", "#94A3B8", "#38BDF8", "plasma_vents"),
    ("Mystic Moonbeam Kitten", "Cute and adorable", "cat", "Legendary", "#312E81", "#C4B5FD", "#FEF08A", "lunar_crescent"),
    ("Volcanic ObsidianWyrm", "Dragons and mythical beasts", "serpent", "Mythic", "#1C1917", "#EA580C", "#FACC15", "lava_fissures"),
    ("Arcane Runebear Sovereign", "Magical and mystical creatures", "bear_cub", "Exclusive", "#4C1D95", "#DDD6FE", "#38BDF8", "floating_runes"),
    ("Divine Aether Pegasus", "Divine and celestial creatures", "unicorn", "Divine", "#F8FAFC", "#FDE047", "#7DD3FC", "radiant_wings"),
    ("Hyperion Plasma Phoenix", "Elemental creatures", "phoenix", "Exclusive", "#7C2D12", "#FB7185", "#38BDF8", "ion_corona"),
    ("Deep Trench Abyssal Viper", "Dangerous predator creatures", "serpent", "Mythic", "#042F2E", "#0D9488", "#2DD4BF", "abyss_lights"),
    ("Candy Starlight Axolotl", "Cute and adorable", "axolotl", "Exclusive", "#F43F5E", "#FBCFE8", "#67E8F9", "sugar_sparkles"),
    ("Shadowflare Dread Dragon", "Dark and terrifying creatures", "dragon", "Secret", "#09090B", "#7E22CE", "#F43F5E", "eclipse_flames"),
    ("Cosmic Singularity Alien", "Secret and exclusive creatures", "cosmic_alien", "Secret", "#020617", "#6366F1", "#34D399", "orbit_moons"),
    ("Titanoboa Jungle Monarch", "Dangerous predator creatures", "serpent", "Legendary", "#14532D", "#84CC16", "#FDE047", "jade_scales"),
    ("Luminous Borealis Fox", "Magical and mystical creatures", "fox", "Celestial", "#0F766E", "#67E8F9", "#E879F9", "aurora_tails"),
    ("Origin Primordial Avatar", "Secret and exclusive creatures", "seraph_guardian", "Secret", "#0B1020", "#FDE047", "#38BDF8", "origin_sigil"),
    ("Eternity Genesis Dragon", "Secret and exclusive creatures", "dragon", "Exclusive", "#1E1B4B", "#FACC15", "#E879F9", "genesis_crown"),
]


def _rgb_to_hex(rgb):
    r, g, b = [max(0, min(255, int(round(c * 255)))) for c in rgb]
    return f"#{r:02X}{g:02X}{b:02X}"


def _hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return [int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0]


def _shift_color(rgb, hue_shift=0.0, sat_mul=1.0, val_mul=1.0):
    h, s, v = colorsys.rgb_to_hsv(rgb[0], rgb[1], rgb[2])
    h = (h + hue_shift) % 1.0
    s = max(0.0, min(1.0, s * sat_mul))
    v = max(0.06, min(1.0, v * val_mul))
    return list(colorsys.hsv_to_rgb(h, s, v))


def _biome_bias_personalities(variety_name, rarity, egg_archetype):
    """Return ordered preference of personalities matching a biome & rarity."""
    vn = variety_name.lower()
    if any(k in vn for k in ("shadow", "haunted", "obsidian", "abyssal", "murky")):
        return [
            "Dark and terrifying creatures", "Dangerous predator creatures",
            "Cool and fierce", "Magical and mystical creatures", "Dragons and mythical beasts",
            "Elemental creatures", "Cute and adorable", "Divine and celestial creatures",
            "Secret and exclusive creatures",
        ]
    if any(k in vn for k in ("celestial", "heaven", "olympus", "golden empire", "eclipse", "origin", "pearl")):
        return [
            "Divine and celestial creatures", "Dragons and mythical beasts",
            "Magical and mystical creatures", "Cool and fierce", "Secret and exclusive creatures",
            "Elemental creatures", "Cute and adorable", "Dangerous predator creatures",
            "Dark and terrifying creatures",
        ]
    if any(k in vn for k in ("candy", "toyland", "sakura", "bamboo", "coral", "rainbow", "mushroom")):
        return [
            "Cute and adorable", "Magical and mystical creatures",
            "Cool and fierce", "Elemental creatures", "Dragons and mythical beasts",
            "Dangerous predator creatures", "Divine and celestial creatures",
            "Dark and terrifying creatures", "Secret and exclusive creatures",
        ]
    if any(k in vn for k in ("inferno", "volcano", "dragon", "canyon", "prehistoric", "sahara", "wild jungle")):
        return [
            "Dangerous predator creatures", "Dragons and mythical beasts",
            "Elemental creatures", "Cool and fierce", "Dark and terrifying creatures",
            "Magical and mystical creatures", "Cute and adorable", "Divine and celestial creatures",
            "Secret and exclusive creatures",
        ]
    if any(k in vn for k in ("cyber", "mechanical", "clockwork", "quantum", "alien", "galactic", "temporal")):
        return [
            "Cool and fierce", "Elemental creatures", "Magical and mystical creatures",
            "Dangerous predator creatures", "Dragons and mythical beasts",
            "Dark and terrifying creatures", "Cute and adorable",
            "Secret and exclusive creatures", "Divine and celestial creatures",
        ]
    return list(PERSONALITY_ORDER)


def _rarity_for_variant(base_rarity, variant_num):
    idx = RARITY_TIERS.index(base_rarity) if base_rarity in RARITY_TIERS else 1
    if variant_num <= 4:
        return RARITY_TIERS[max(0, idx - 1)]
    if variant_num <= 8:
        return RARITY_TIERS[idx]
    if variant_num <= 10:
        return RARITY_TIERS[min(len(RARITY_TIERS) - 3, idx + 1)]
    return RARITY_TIERS[min(len(RARITY_TIERS) - 2, idx + 2)]


def _accessory_for_egg(variety_name, variant_idx):
    vn = variety_name.lower()
    if "mushroom" in vn:
        return "mushroom_cap" if variant_idx % 2 == 0 else "glowing_spores"
    if any(k in vn for k in ("forest", "jungle", "bamboo", "giantwood", "enchanted", "sakura", "autumn")):
        return ("leaf_collar", "flower_crown", "vine_wrap", "moss_crest")[variant_idx % 4]
    if any(k in vn for k in ("frozen", "glacier", "arctic")):
        return ("ice_crown", "frost_spikes", "crystal_aura")[variant_idx % 3]
    if any(k in vn for k in ("inferno", "volcano", "obsidian", "dragon")):
        return ("flame_mane", "lava_horns", "obsidian_plates")[variant_idx % 3]
    if any(k in vn for k in ("cyber", "mechanical", "clockwork", "quantum", "metropolis")):
        return ("cyber_halo", "gear_pauldron", "neon_visor")[variant_idx % 3]
    if any(k in vn for k in ("celestial", "heaven", "olympus", "golden", "eclipse", "origin")):
        return ("golden_halo", "crown_crest", "floating_runes")[variant_idx % 3]
    if any(k in vn for k in ("coral", "atlantis", "abyssal", "pearl", "tropical")):
        return ("shell_armor", "pearl_crest", "coral_spikes")[variant_idx % 3]
    if any(k in vn for k in ("shadow", "haunted", "void")):
        return ("shadow_wisps", "bone_collar", "void_orbs")[variant_idx % 3]
    return ("crystal_aura", "crown_crest", "floating_orbs", "armor_plates")[variant_idx % 4]


def _pick_distinct_species(personality, used_in_egg, seed_idx):
    pool = PERSONALITY_SPECIES[personality]
    for offset in range(len(pool)):
        sp = pool[(seed_idx + offset) % len(pool)]
        if sp not in used_in_egg:
            return sp
    # Fall back across entire species list if an egg exhausted one personality pool
    all_sp = list(SPECIES_CATALOG.keys())
    for offset in range(len(all_sp)):
        sp = all_sp[(seed_idx * 3 + offset) % len(all_sp)]
        if sp not in used_in_egg:
            return sp
    return pool[seed_idx % len(pool)]


def build_pet_catalog():
    """Return the exact 600-pet catalog list with strict quota & egg-to-pet checks."""
    variety_by_id = {v["id"]: v for v in EGG_CATALOG}
    egg_instances = build_full_instance_list()
    assert len(egg_instances) == 560, f"Expected 560 egg instances, got {len(egg_instances)}"

    # Check if an existing output egg manifest exists on disk for metadata cross-verification
    existing_manifest_path = os.path.join(
        ROOT_DIR, "output", "verified_batch", "collection", "manifests", "collection_manifest.json"
    )
    if os.path.isfile(existing_manifest_path):
        with open(existing_manifest_path, "r", encoding="utf-8") as f:
            existing_data = json.load(f)
        disk_ids = [x["instance_id"] for x in existing_data.get("instances", [])]
        cat_ids = [x["instance_id"] for x in egg_instances]
        assert disk_ids == cat_ids, "Egg instance ID mismatch with on-disk collection_manifest.json!"

    # Count personalities consumed by the 40 exclusive bonus pets first, then allocate exact remaining quotas across the 560 egg pets
    remaining_quotas = dict(PERSONALITY_QUOTAS)
    for _, pers, _, _, _, _, _, _ in EXCLUSIVE_BONUS_SPECS:
        remaining_quotas[pers] -= 1
        assert remaining_quotas[pers] >= 0, f"Exclusive pets exceeded quota for {pers}"

    # Assign a personality to each of the 560 egg instances deterministically, respecting biome preference & exact quota
    assigned_personalities = [None] * 560
    # Pass 1: score slots by preference rank so biome-aligned slots claim matching quotas first
    slot_prefs = []
    for idx, inst in enumerate(egg_instances):
        var = variety_by_id[inst["variety_id"]]
        prefs = _biome_bias_personalities(var["name"], var["rarity"], var["archetype"])
        slot_prefs.append((idx, prefs))

    # Spread variant diversity inside each egg by giving variant_number % len(prefs) mild rotation after top 2 biome fits
    for rank in range(len(PERSONALITY_ORDER)):
        for idx, prefs in slot_prefs:
            if assigned_personalities[idx] is not None:
                continue
            cand = prefs[(rank + (egg_instances[idx]["variant_number"] % 2)) % len(prefs)] if rank >= 2 else prefs[rank]
            if remaining_quotas[cand] > 0:
                assigned_personalities[idx] = cand
                remaining_quotas[cand] -= 1

    # Pass 2: fill any unassigned slots from whatever quota remains
    for idx in range(560):
        if assigned_personalities[idx] is None:
            for pers, rem in remaining_quotas.items():
                if rem > 0:
                    assigned_personalities[idx] = pers
                    remaining_quotas[pers] -= 1
                    break

    assert all(p is not None for p in assigned_personalities)
    assert all(v == 0 for v in remaining_quotas.values()), f"Unspent quotas: {remaining_quotas}"

    pets = []
    used_species_per_variety = {v["id"]: set() for v in EGG_CATALOG}

    for idx, inst in enumerate(egg_instances):
        var = variety_by_id[inst["variety_id"]]
        pers = assigned_personalities[idx]
        vnum = inst["variant_number"]
        used_set = used_species_per_variety[var["id"]]
        sp_key = _pick_distinct_species(pers, used_set, idx + vnum * 7)
        used_set.add(sp_key)
        sp = SPECIES_CATALOG[sp_key]

        pet_num = idx + 1
        pet_id = f"pet_{pet_num:03d}_{inst['variety_slug'].replace('egg_', '')}_{vnum:02d}"
        pref_list = PERSONALITY_PREFIXES[pers]
        prefix = pref_list[(idx + vnum * 3) % len(pref_list)]
        biome_short = var["name"].split()[0]
        pet_name = f"{prefix} {biome_short} {sp['label']}"

        # Distinct per-variant palette shift derived from the egg's real biome palette
        hue_shift = ((vnum - 1) * 0.032 - 0.14) if vnum > 1 else 0.0
        p_lin = _shift_color(var["colors"]["primary"], hue_shift=hue_shift, sat_mul=0.95 + 0.03 * (vnum % 4), val_mul=0.92 + 0.04 * (vnum % 3))
        s_lin = _shift_color(var["colors"]["secondary"], hue_shift=-hue_shift * 0.5, sat_mul=1.0, val_mul=0.95)
        a_lin = _shift_color(var["colors"]["accent"], hue_shift=hue_shift * 0.8, sat_mul=1.05, val_mul=1.0)
        e_lin = list(var["colors"]["emissive"])

        rarity = _rarity_for_variant(var["rarity"], vnum)
        tex_size = 1024 if rarity in ("Legendary", "Mythic", "Divine", "Celestial", "Secret", "Exclusive") else 512
        variant_style = SPECIAL_VARIANTS[(vnum + var["id"]) % len(SPECIAL_VARIANTS)] if vnum >= 10 else "Normal"

        pets.append({
            "id": pet_num,
            "pet_id": pet_id,
            "slug": pet_id,
            "name": pet_name,
            "is_exclusive_bonus": False,
            "source_egg_instance_id": inst["instance_id"],
            "source_egg_variety_id": var["id"],
            "source_egg_variety_slug": var["slug"],
            "source_egg_variety_name": var["name"],
            "source_egg_rarity": var["rarity"],
            "variant_number": vnum,
            "biome": var["name"],
            "personality": pers,
            "species_key": sp_key,
            "species_label": sp["label"],
            "anatomy": sp["anatomy"],
            "locomotion": sp["locomotion"],
            "move5_name": sp["move5"],
            "surface_type": sp["surface"],
            "rarity": rarity,
            "special_variant": variant_style,
            "accessory": _accessory_for_egg(var["name"], vnum),
            "tex_size": tex_size,
            "seed": pet_num * 977 + var["id"] * 31,
            "colors_linear": {
                "primary": p_lin,
                "secondary": s_lin,
                "accent": a_lin,
                "emissive": e_lin,
            },
            "colors_hex": {
                "primary": _rgb_to_hex(p_lin),
                "secondary": _rgb_to_hex(s_lin),
                "accent": _rgb_to_hex(a_lin),
                "emissive": _rgb_to_hex(e_lin),
            },
            "pbr": {
                "metallic": var["pbr"]["metallic"],
                "roughness": var["pbr"]["roughness"],
                "emissive_strength": var["pbr"]["emissive_strength"] * (1.2 if rarity in ("Mythic", "Divine", "Celestial") else 1.0),
            },
            "proportions": {
                "torso": sp["torso"],
                "head": sp["head"],
                "scale": sp["scale"] * (1.12 if vnum >= 11 else 1.0),
            },
            "features": {
                "ear": sp["ear"],
                "horn": sp["horn"],
                "tail": sp["tail"],
                "wing": sp["wing"],
                "mouth": sp["mouth"],
                "eye": sp["eye"],
            },
        })

    # Add 40 Exclusive Bonus Pets (561..600)
    for b_idx, (b_name, pers, sp_key, rarity, hx_p, hx_s, hx_e, accessory) in enumerate(EXCLUSIVE_BONUS_SPECS, start=1):
        pet_num = 560 + b_idx
        pet_id = f"pet_{pet_num:03d}_exclusive_{b_idx:02d}"
        sp = SPECIES_CATALOG[sp_key]
        p_lin = _hex_to_rgb(hx_p)
        s_lin = _hex_to_rgb(hx_s)
        e_lin = _hex_to_rgb(hx_e)
        a_lin = _shift_color(e_lin, hue_shift=0.05, sat_mul=0.95, val_mul=1.0)

        pets.append({
            "id": pet_num,
            "pet_id": pet_id,
            "slug": pet_id,
            "name": b_name,
            "is_exclusive_bonus": True,
            "source_egg_instance_id": None,
            "source_egg_variety_id": None,
            "source_egg_variety_slug": None,
            "source_egg_variety_name": "Exclusive Bonus Vault",
            "source_egg_rarity": rarity,
            "variant_number": b_idx,
            "biome": "Exclusive Apex Realm",
            "personality": pers,
            "species_key": sp_key,
            "species_label": sp["label"],
            "anatomy": sp["anatomy"],
            "locomotion": sp["locomotion"],
            "move5_name": sp["move5"],
            "surface_type": sp["surface"],
            "rarity": rarity,
            "special_variant": SPECIAL_VARIANTS[(b_idx % (len(SPECIAL_VARIANTS) - 1)) + 1],
            "accessory": accessory,
            "tex_size": 1024,
            "seed": pet_num * 1301,
            "colors_linear": {
                "primary": p_lin,
                "secondary": s_lin,
                "accent": a_lin,
                "emissive": e_lin,
            },
            "colors_hex": {
                "primary": hx_p,
                "secondary": hx_s,
                "accent": _rgb_to_hex(a_lin),
                "emissive": hx_e,
            },
            "pbr": {
                "metallic": 0.45 if sp["surface"] in ("metal_armor", "crystal") else 0.15,
                "roughness": 0.28,
                "emissive_strength": 2.4,
            },
            "proportions": {
                "torso": (sp["torso"][0] * 1.08, sp["torso"][1] * 1.08, sp["torso"][2] * 1.08),
                "head": sp["head"] * 1.06,
                "scale": sp["scale"] * 1.24,
            },
            "features": {
                "ear": sp["ear"],
                "horn": sp["horn"],
                "tail": sp["tail"],
                "wing": sp["wing"],
                "mouth": sp["mouth"],
                "eye": sp["eye"],
            },
        })

    # Enforce uniqueness & exact counts
    assert len(pets) == 600, f"Expected 600 pets, got {len(pets)}"
    assert len({p["pet_id"] for p in pets}) == 600, "Duplicate pet_id!"
    assert len({p["name"] for p in pets}) == 600, "Duplicate pet name!"
    egg_mapped = {p["source_egg_instance_id"] for p in pets if not p["is_exclusive_bonus"]}
    assert len(egg_mapped) == 560, f"Expected 560 mapped eggs, got {len(egg_mapped)}"
    bonus_count = sum(1 for p in pets if p["is_exclusive_bonus"])
    assert bonus_count == 40, f"Expected 40 bonus pets, got {bonus_count}"

    pers_counts = {}
    for p in pets:
        pers_counts[p["personality"]] = pers_counts.get(p["personality"], 0) + 1
    assert pers_counts == PERSONALITY_QUOTAS, f"Personality mismatch: {pers_counts} != {PERSONALITY_QUOTAS}"

    return pets


PET_CATALOG = build_pet_catalog()


if __name__ == "__main__":
    from collections import Counter
    print(f"Verified PET_CATALOG total: {len(PET_CATALOG)}")
    print("Personalities:", dict(Counter(p["personality"] for p in PET_CATALOG)))
    print("Anatomies:", dict(Counter(p["anatomy"] for p in PET_CATALOG)))
    print("Species count:", len({p["species_key"] for p in PET_CATALOG}))
    print("Rarities:", dict(Counter(p["rarity"] for p in PET_CATALOG)))
    print("Tex sizes:", dict(Counter(p["tex_size"] for p in PET_CATALOG)))
