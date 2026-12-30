"""Custom anatomy-aware Blender Armature builder for all 8 pet body plans."""

import bpy
from mathutils import Vector


def get_skeleton_spec(pet_spec):
    """Return ordered list of bone specs: (name, parent_name, head_xyz, tail_xyz, roll).

    Coordinates use Blender space (+Z up, -Y front -> Roblox +Y up, -Z forward).
    """
    anat = pet_spec["anatomy"]
    s = float(pet_spec["proportions"]["scale"])
    feats = pet_spec["features"]

    has_wings = feats.get("wing", "none") != "none" and anat not in ("aquatic_swim",)
    has_tail = feats.get("tail", "none") != "none"

    bones = [("Root", None, (0.0, 0.0, 0.0), (0.0, 0.0, 0.22 * s), 0.0)]

    if anat == "quadruped_pet":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.34 * s, 0.56 * s), (0.0, 0.12 * s, 0.58 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.12 * s, 0.58 * s), (0.0, -0.14 * s, 0.62 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.14 * s, 0.62 * s), (0.0, -0.38 * s, 0.68 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.38 * s, 0.68 * s), (0.0, -0.52 * s, 0.86 * s), 0.0),
            ("Head", "Neck", (0.0, -0.52 * s, 0.86 * s), (0.0, -0.80 * s, 0.92 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.58 * s, 0.78 * s), (0.0, -0.80 * s, 0.74 * s), 0.0),
            ("Eye_L", "Head", (-0.12 * s, -0.68 * s, 0.92 * s), (-0.15 * s, -0.76 * s, 0.92 * s), 0.0),
            ("Eye_R", "Head", (0.12 * s, -0.68 * s, 0.92 * s), (0.15 * s, -0.76 * s, 0.92 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.22 * s, -0.30 * s, 0.56 * s), (sign * 0.24 * s, -0.30 * s, 0.30 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.24 * s, -0.30 * s, 0.30 * s), (sign * 0.23 * s, -0.34 * s, 0.08 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.23 * s, -0.34 * s, 0.08 * s), (sign * 0.23 * s, -0.44 * s, 0.02 * s), 0.0),
                (f"Thigh_{side}", "Pelvis", (sign * 0.22 * s, 0.32 * s, 0.54 * s), (sign * 0.24 * s, 0.36 * s, 0.28 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.24 * s, 0.36 * s, 0.28 * s), (sign * 0.23 * s, 0.32 * s, 0.08 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.23 * s, 0.32 * s, 0.08 * s), (sign * 0.23 * s, 0.20 * s, 0.02 * s), 0.0),
            ])
        if has_tail:
            bones.extend([
                ("Tail_01", "Pelvis", (0.0, 0.42 * s, 0.58 * s), (0.0, 0.68 * s, 0.64 * s), 0.0),
                ("Tail_02", "Tail_01", (0.0, 0.68 * s, 0.64 * s), (0.0, 0.94 * s, 0.72 * s), 0.0),
                ("Tail_03", "Tail_02", (0.0, 0.94 * s, 0.72 * s), (0.0, 1.16 * s, 0.80 * s), 0.0),
            ])

    elif anat == "biped_pet":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.0, 0.52 * s), (0.0, 0.0, 0.72 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.0, 0.72 * s), (0.0, 0.0, 0.96 * s), 0.0),
            ("Chest", "Spine", (0.0, 0.0, 0.96 * s), (0.0, 0.0, 1.22 * s), 0.0),
            ("Neck", "Chest", (0.0, 0.0, 1.22 * s), (0.0, -0.02 * s, 1.36 * s), 0.0),
            ("Head", "Neck", (0.0, -0.02 * s, 1.36 * s), (0.0, -0.06 * s, 1.72 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.10 * s, 1.42 * s), (0.0, -0.28 * s, 1.38 * s), 0.0),
            ("Eye_L", "Head", (-0.12 * s, -0.22 * s, 1.54 * s), (-0.14 * s, -0.28 * s, 1.54 * s), 0.0),
            ("Eye_R", "Head", (0.12 * s, -0.22 * s, 1.54 * s), (0.14 * s, -0.28 * s, 1.54 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.28 * s, 0.0, 1.14 * s), (sign * 0.44 * s, 0.0, 0.90 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.44 * s, 0.0, 0.90 * s), (sign * 0.50 * s, -0.08 * s, 0.68 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.50 * s, -0.08 * s, 0.68 * s), (sign * 0.52 * s, -0.16 * s, 0.56 * s), 0.0),
                (f"Thigh_{side}", "Pelvis", (sign * 0.16 * s, 0.0, 0.52 * s), (sign * 0.18 * s, 0.0, 0.28 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.18 * s, 0.0, 0.28 * s), (sign * 0.18 * s, 0.02 * s, 0.08 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.18 * s, 0.02 * s, 0.08 * s), (sign * 0.18 * s, -0.12 * s, 0.02 * s), 0.0),
            ])
        if has_tail:
            bones.extend([
                ("Tail_01", "Pelvis", (0.0, 0.18 * s, 0.54 * s), (0.0, 0.44 * s, 0.50 * s), 0.0),
                ("Tail_02", "Tail_01", (0.0, 0.44 * s, 0.50 * s), (0.0, 0.70 * s, 0.56 * s), 0.0),
            ])

    elif anat == "dragon_pet":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.16 * s, 0.66 * s), (0.0, 0.04 * s, 0.84 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.04 * s, 0.84 * s), (0.0, -0.10 * s, 1.06 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.10 * s, 1.06 * s), (0.0, -0.22 * s, 1.32 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.22 * s, 1.32 * s), (0.0, -0.38 * s, 1.62 * s), 0.0),
            ("Head", "Neck", (0.0, -0.38 * s, 1.62 * s), (0.0, -0.68 * s, 1.66 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.44 * s, 1.54 * s), (0.0, -0.70 * s, 1.48 * s), 0.0),
            ("Eye_L", "Head", (-0.12 * s, -0.54 * s, 1.66 * s), (-0.15 * s, -0.60 * s, 1.66 * s), 0.0),
            ("Eye_R", "Head", (0.12 * s, -0.54 * s, 1.66 * s), (0.15 * s, -0.60 * s, 1.66 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.24 * s, 0.62 * s), (0.0, 0.56 * s, 0.50 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.56 * s, 0.50 * s), (0.0, 0.90 * s, 0.44 * s), 0.0),
            ("Tail_03", "Tail_02", (0.0, 0.90 * s, 0.44 * s), (0.0, 1.24 * s, 0.54 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.24 * s, -0.18 * s, 1.20 * s), (sign * 0.38 * s, -0.24 * s, 0.94 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.38 * s, -0.24 * s, 0.94 * s), (sign * 0.44 * s, -0.34 * s, 0.72 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.44 * s, -0.34 * s, 0.72 * s), (sign * 0.46 * s, -0.44 * s, 0.60 * s), 0.0),
                (f"Thigh_{side}", "Pelvis", (sign * 0.20 * s, 0.14 * s, 0.64 * s), (sign * 0.24 * s, 0.10 * s, 0.36 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.24 * s, 0.10 * s, 0.36 * s), (sign * 0.22 * s, 0.16 * s, 0.10 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.22 * s, 0.16 * s, 0.10 * s), (sign * 0.22 * s, -0.02 * s, 0.02 * s), 0.0),
            ])

    elif anat == "avian_winged":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.04 * s, 0.66 * s), (0.0, 0.0, 0.86 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.0, 0.86 * s), (0.0, -0.04 * s, 1.08 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.04 * s, 1.08 * s), (0.0, -0.08 * s, 1.30 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.08 * s, 1.30 * s), (0.0, -0.12 * s, 1.44 * s), 0.0),
            ("Head", "Neck", (0.0, -0.12 * s, 1.44 * s), (0.0, -0.22 * s, 1.74 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.24 * s, 1.50 * s), (0.0, -0.44 * s, 1.46 * s), 0.0),
            ("Eye_L", "Head", (-0.11 * s, -0.28 * s, 1.60 * s), (-0.14 * s, -0.34 * s, 1.60 * s), 0.0),
            ("Eye_R", "Head", (0.11 * s, -0.28 * s, 1.60 * s), (0.14 * s, -0.34 * s, 1.60 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.14 * s, 0.66 * s), (0.0, 0.44 * s, 0.56 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.44 * s, 0.56 * s), (0.0, 0.74 * s, 0.50 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"Thigh_{side}", "Pelvis", (sign * 0.14 * s, 0.02 * s, 0.62 * s), (sign * 0.16 * s, 0.02 * s, 0.34 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.16 * s, 0.02 * s, 0.34 * s), (sign * 0.15 * s, 0.0, 0.10 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.15 * s, 0.0, 0.10 * s), (sign * 0.15 * s, -0.14 * s, 0.02 * s), 0.0),
            ])

    elif anat == "serpent_coil":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.06 * s, 0.46 * s), (0.0, -0.08 * s, 0.72 * s), 0.0),
            ("Spine", "Pelvis", (0.0, -0.08 * s, 0.72 * s), (0.0, -0.18 * s, 1.00 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.18 * s, 1.00 * s), (0.0, -0.24 * s, 1.28 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.24 * s, 1.28 * s), (0.0, -0.32 * s, 1.52 * s), 0.0),
            ("Head", "Neck", (0.0, -0.32 * s, 1.52 * s), (0.0, -0.60 * s, 1.56 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.36 * s, 1.44 * s), (0.0, -0.62 * s, 1.38 * s), 0.0),
            ("Eye_L", "Head", (-0.11 * s, -0.46 * s, 1.56 * s), (-0.14 * s, -0.54 * s, 1.56 * s), 0.0),
            ("Eye_R", "Head", (0.11 * s, -0.46 * s, 1.56 * s), (0.14 * s, -0.54 * s, 1.56 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.06 * s, 0.46 * s), (0.20 * s, 0.34 * s, 0.24 * s), 0.0),
            ("Tail_02", "Tail_01", (0.20 * s, 0.34 * s, 0.24 * s), (-0.06 * s, 0.68 * s, 0.16 * s), 0.0),
            ("Tail_03", "Tail_02", (-0.06 * s, 0.68 * s, 0.16 * s), (0.12 * s, 1.00 * s, 0.22 * s), 0.0),
        ])

    elif anat == "aquatic_swim":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.18 * s, 0.72 * s), (0.0, 0.02 * s, 0.74 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.02 * s, 0.74 * s), (0.0, -0.16 * s, 0.76 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.16 * s, 0.76 * s), (0.0, -0.36 * s, 0.78 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.36 * s, 0.78 * s), (0.0, -0.50 * s, 0.80 * s), 0.0),
            ("Head", "Neck", (0.0, -0.50 * s, 0.80 * s), (0.0, -0.82 * s, 0.80 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.54 * s, 0.70 * s), (0.0, -0.80 * s, 0.66 * s), 0.0),
            ("Eye_L", "Head", (-0.14 * s, -0.64 * s, 0.84 * s), (-0.18 * s, -0.70 * s, 0.84 * s), 0.0),
            ("Eye_R", "Head", (0.14 * s, -0.64 * s, 0.84 * s), (0.18 * s, -0.70 * s, 0.84 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.18 * s, 0.72 * s), (0.0, 0.50 * s, 0.72 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.50 * s, 0.72 * s), (0.0, 0.82 * s, 0.74 * s), 0.0),
            ("Tail_03", "Tail_02", (0.0, 0.82 * s, 0.74 * s), (0.0, 1.10 * s, 0.80 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"Fin_{side}", "Chest", (sign * 0.24 * s, -0.22 * s, 0.70 * s), (sign * 0.62 * s, -0.02 * s, 0.58 * s), 0.0),
            ])

    elif anat == "arachnid_multi":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.22 * s, 0.44 * s), (0.0, 0.04 * s, 0.46 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.04 * s, 0.46 * s), (0.0, -0.14 * s, 0.48 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.14 * s, 0.48 * s), (0.0, -0.32 * s, 0.50 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.32 * s, 0.50 * s), (0.0, -0.44 * s, 0.54 * s), 0.0),
            ("Head", "Neck", (0.0, -0.44 * s, 0.54 * s), (0.0, -0.66 * s, 0.56 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.52 * s, 0.46 * s), (0.0, -0.70 * s, 0.42 * s), 0.0),
            ("Eye_L", "Head", (-0.11 * s, -0.58 * s, 0.58 * s), (-0.14 * s, -0.64 * s, 0.58 * s), 0.0),
            ("Eye_R", "Head", (0.11 * s, -0.58 * s, 0.58 * s), (0.14 * s, -0.64 * s, 0.58 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.30 * s, 0.48 * s), (0.0, 0.62 * s, 0.62 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.62 * s, 0.62 * s), (0.0, 0.72 * s, 0.94 * s), 0.0),
            ("Tail_03", "Tail_02", (0.0, 0.72 * s, 0.94 * s), (0.0, 0.46 * s, 1.14 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            for idx, y_off in enumerate((-0.24, 0.0, 0.22), start=1):
                parent_b = "Chest" if idx == 1 else ("Spine" if idx == 2 else "Pelvis")
                bones.extend([
                    (f"Leg_{side}_{idx:02d}_Upper", parent_b, (sign * 0.22 * s, y_off * s, 0.46 * s), (sign * 0.54 * s, y_off * s, 0.62 * s), 0.0),
                    (f"Leg_{side}_{idx:02d}_Lower", f"Leg_{side}_{idx:02d}_Upper", (sign * 0.54 * s, y_off * s, 0.62 * s), (sign * 0.68 * s, (y_off - 0.04) * s, 0.04 * s), 0.0),
                ])

    else:  # floating_mystic
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.0, 0.74 * s), (0.0, 0.0, 0.96 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.0, 0.96 * s), (0.0, 0.0, 1.18 * s), 0.0),
            ("Chest", "Spine", (0.0, 0.0, 1.18 * s), (0.0, 0.0, 1.40 * s), 0.0),
            ("Neck", "Chest", (0.0, 0.0, 1.40 * s), (0.0, -0.02 * s, 1.54 * s), 0.0),
            ("Head", "Neck", (0.0, -0.02 * s, 1.54 * s), (0.0, -0.06 * s, 1.86 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.08 * s, 1.58 * s), (0.0, -0.24 * s, 1.54 * s), 0.0),
            ("Eye_L", "Head", (-0.11 * s, -0.20 * s, 1.68 * s), (-0.14 * s, -0.26 * s, 1.68 * s), 0.0),
            ("Eye_R", "Head", (0.11 * s, -0.20 * s, 1.68 * s), (0.14 * s, -0.26 * s, 1.68 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.0, 0.74 * s), (0.0, 0.08 * s, 0.48 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.08 * s, 0.48 * s), (0.0, 0.16 * s, 0.24 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"Orbit_{side}", "Chest", (sign * 0.42 * s, 0.0, 1.24 * s), (sign * 0.64 * s, -0.06 * s, 1.36 * s), 0.0),
            ])

    if has_wings:
        chest_z = 0.68 * s if anat == "quadruped_pet" else (1.28 * s if anat in ("dragon_pet", "avian_winged", "floating_mystic") else 1.18 * s)
        chest_y = -0.24 * s if anat == "quadruped_pet" else (-0.12 * s if anat == "dragon_pet" else 0.04 * s)
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"Wing_{side}_01", "Chest", (sign * 0.14 * s, chest_y, chest_z), (sign * 0.56 * s, chest_y + 0.16 * s, chest_z + 0.24 * s), 0.0),
                (f"Wing_{side}_02", f"Wing_{side}_01", (sign * 0.56 * s, chest_y + 0.16 * s, chest_z + 0.24 * s), (sign * 1.02 * s, chest_y + 0.24 * s, chest_z + 0.16 * s), 0.0),
            ])

    return bones


def create_rig_for_pet(pet_spec, mesh_obj, vert_weights):
    """Create Armature, assign normalized skin weights, and bind Armature modifier."""
    slug = pet_spec["slug"]
    bones_spec = get_skeleton_spec(pet_spec)

    arm_data = bpy.data.armatures.new(f"{slug}_Armature")
    arm_obj = bpy.data.objects.new(f"{slug}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for b_name, parent_name, head_xyz, tail_xyz, roll in bones_spec:
        eb = arm_data.edit_bones.new(b_name)
        eb.head = Vector(head_xyz)
        eb.tail = Vector(tail_xyz)
        if (eb.tail - eb.head).length < 1e-4:
            eb.tail = eb.head + Vector((0.0, 0.0, 0.05))
        eb.roll = roll
        if parent_name and parent_name in edit_bones:
            eb.parent = edit_bones[parent_name]
            eb.use_connect = False
        edit_bones[b_name] = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    bone_names = {b[0] for b in bones_spec}
    vg_map = {b_name: mesh_obj.vertex_groups.new(name=b_name) for b_name in bone_names}

    num_verts = len(mesh_obj.data.vertices)
    for vi in range(num_verts):
        w_dict = vert_weights.get(vi)
        if not w_dict:
            vg_map["Pelvis"].add([vi], 1.0, "REPLACE")
            continue
        filtered = {k: v for k, v in w_dict.items() if k in bone_names and v > 0.0}
        if not filtered:
            vg_map["Pelvis"].add([vi], 1.0, "REPLACE")
            continue
        total = sum(filtered.values())
        for b_name, w in filtered.items():
            vg_map[b_name].add([vi], w / total, "REPLACE")

    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True
    return arm_obj


def verify_rig_and_weights(arm_obj, mesh_obj):
    """Verify armature bones exist and every mesh vertex has valid normalized skin weights."""
    bones = list(arm_obj.data.bones)
    if len(bones) < 8:
        raise RuntimeError(f"Armature {arm_obj.name} has too few bones ({len(bones)})")
    if arm_obj.data.bones.get("Root") is None:
        raise RuntimeError(f"Armature {arm_obj.name} missing 'Root' bone")

    bone_names = {b.name for b in bones}
    vg_names = {vg.index: vg.name for vg in mesh_obj.vertex_groups}
    unweighted = 0
    for v in mesh_obj.data.vertices:
        w_sum = sum(g.weight for g in v.groups if vg_names.get(g.group) in bone_names)
        if w_sum <= 1e-4:
            unweighted += 1

    if unweighted > 0:
        raise RuntimeError(f"Mesh {mesh_obj.name} has {unweighted} unweighted vertices")

    return {
        "bone_count": len(bones),
        "bone_names": [b.name for b in bones],
        "vertex_group_count": len(mesh_obj.vertex_groups),
        "unweighted_vertices": unweighted,
    }
