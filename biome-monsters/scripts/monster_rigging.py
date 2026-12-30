"""Procedural Armature & anatomical skeleton builder for all 8 monster body plans (Blender 4.2)."""

import bpy
from mathutils import Vector


def get_skeleton_spec(monster_spec):
    """Return ordered list of bone specs: (name, parent_name, head_xyz, tail_xyz, roll).

    Coordinates use Blender space (+Z up, -Y front -> Roblox +Y up, -Z forward).
    """
    anat = monster_spec["anatomy"]
    s = float(monster_spec.get("scale", 1.0))
    feats = set(monster_spec.get("features", []))

    has_wings = (
        anat in ("dragon_winged", "avian_flying")
        or bool(feats & {"dragon_wings", "feathered_wings", "petal_wings", "rainbow_wings", "falcon_wings", "butterfly_wings", "quad_seraph_wings"})
    )
    has_tail = (
        anat in ("quadruped_beast", "dragon_winged", "avian_flying", "aquatic_leviathan", "multi_limbed")
        or bool(feats & {"heavy_tail", "beast_tail", "bushy_tail", "spined_tail", "caudal_tail", "feathered_tail"})
    )

    bones = [("Root", None, (0.0, 0.0, 0.0), (0.0, 0.0, 0.25 * s), 0.0)]

    if anat == "quadruped_beast":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.36 * s, 0.78 * s), (0.0, 0.14 * s, 0.80 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.14 * s, 0.80 * s), (0.0, -0.14 * s, 0.84 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.14 * s, 0.84 * s), (0.0, -0.44 * s, 0.90 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.44 * s, 0.90 * s), (0.0, -0.64 * s, 1.12 * s), 0.0),
            ("Head", "Neck", (0.0, -0.64 * s, 1.12 * s), (0.0, -0.92 * s, 1.18 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.68 * s, 1.04 * s), (0.0, -0.92 * s, 1.00 * s), 0.0),
            ("Eye_L", "Head", (-0.11 * s, -0.78 * s, 1.18 * s), (-0.14 * s, -0.86 * s, 1.18 * s), 0.0),
            ("Eye_R", "Head", (0.11 * s, -0.78 * s, 1.18 * s), (0.14 * s, -0.86 * s, 1.18 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.24 * s, -0.34 * s, 0.78 * s), (sign * 0.26 * s, -0.32 * s, 0.44 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.26 * s, -0.32 * s, 0.44 * s), (sign * 0.25 * s, -0.36 * s, 0.12 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.25 * s, -0.36 * s, 0.12 * s), (sign * 0.25 * s, -0.48 * s, 0.02 * s), 0.0),
                (f"Thigh_{side}", "Pelvis", (sign * 0.24 * s, 0.36 * s, 0.76 * s), (sign * 0.26 * s, 0.42 * s, 0.42 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.26 * s, 0.42 * s, 0.42 * s), (sign * 0.25 * s, 0.36 * s, 0.12 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.25 * s, 0.36 * s, 0.12 * s), (sign * 0.25 * s, 0.22 * s, 0.02 * s), 0.0),
            ])
        if has_tail:
            bones.extend([
                ("Tail_01", "Pelvis", (0.0, 0.44 * s, 0.80 * s), (0.0, 0.72 * s, 0.84 * s), 0.0),
                ("Tail_02", "Tail_01", (0.0, 0.72 * s, 0.84 * s), (0.0, 1.00 * s, 0.90 * s), 0.0),
                ("Tail_03", "Tail_02", (0.0, 1.00 * s, 0.90 * s), (0.0, 1.24 * s, 0.98 * s), 0.0),
            ])

    elif anat == "aquatic_leviathan":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.0, 0.78 * s), (0.0, 0.0, 1.02 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.0, 1.02 * s), (0.0, -0.02 * s, 1.26 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.02 * s, 1.26 * s), (0.0, -0.04 * s, 1.54 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.04 * s, 1.54 * s), (0.0, -0.08 * s, 1.72 * s), 0.0),
            ("Head", "Neck", (0.0, -0.08 * s, 1.72 * s), (0.0, -0.14 * s, 2.02 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.14 * s, 1.76 * s), (0.0, -0.34 * s, 1.72 * s), 0.0),
            ("Eye_L", "Head", (-0.12 * s, -0.22 * s, 1.88 * s), (-0.15 * s, -0.28 * s, 1.88 * s), 0.0),
            ("Eye_R", "Head", (0.12 * s, -0.22 * s, 1.88 * s), (0.15 * s, -0.28 * s, 1.88 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.0, 0.78 * s), (0.0, 0.16 * s, 0.44 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.16 * s, 0.44 * s), (0.0, 0.48 * s, 0.18 * s), 0.0),
            ("Tail_03", "Tail_02", (0.0, 0.48 * s, 0.18 * s), (0.0, 0.86 * s, 0.12 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.24 * s, -0.02 * s, 1.46 * s), (sign * 0.48 * s, -0.04 * s, 1.24 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.48 * s, -0.04 * s, 1.24 * s), (sign * 0.62 * s, -0.14 * s, 1.00 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.62 * s, -0.14 * s, 1.00 * s), (sign * 0.68 * s, -0.24 * s, 0.84 * s), 0.0),
            ])

    elif anat == "floating_arcane":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.0, 0.86 * s), (0.0, 0.0, 1.10 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.0, 1.10 * s), (0.0, 0.0, 1.36 * s), 0.0),
            ("Chest", "Spine", (0.0, 0.0, 1.36 * s), (0.0, 0.0, 1.66 * s), 0.0),
            ("Neck", "Chest", (0.0, 0.0, 1.66 * s), (0.0, -0.02 * s, 1.82 * s), 0.0),
            ("Head", "Neck", (0.0, -0.02 * s, 1.82 * s), (0.0, -0.04 * s, 2.16 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.08 * s, 1.86 * s), (0.0, -0.24 * s, 1.82 * s), 0.0),
            ("Eye_L", "Head", (-0.10 * s, -0.18 * s, 1.98 * s), (-0.12 * s, -0.24 * s, 1.98 * s), 0.0),
            ("Eye_R", "Head", (0.10 * s, -0.18 * s, 1.98 * s), (0.12 * s, -0.24 * s, 1.98 * s), 0.0),
            ("Tail_01", "Pelvis", (0.0, 0.0, 0.86 * s), (0.0, 0.06 * s, 0.56 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.06 * s, 0.56 * s), (0.0, 0.14 * s, 0.30 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.28 * s, 0.0, 1.56 * s), (sign * 0.52 * s, -0.04 * s, 1.36 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.52 * s, -0.04 * s, 1.36 * s), (sign * 0.64 * s, -0.18 * s, 1.16 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.64 * s, -0.18 * s, 1.16 * s), (sign * 0.68 * s, -0.30 * s, 1.04 * s), 0.0),
            ])

    elif anat == "dragon_winged":
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.08 * s, 0.82 * s), (0.0, 0.02 * s, 1.06 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.02 * s, 1.06 * s), (0.0, -0.06 * s, 1.32 * s), 0.0),
            ("Chest", "Spine", (0.0, -0.06 * s, 1.32 * s), (0.0, -0.14 * s, 1.62 * s), 0.0),
            ("Neck", "Chest", (0.0, -0.14 * s, 1.62 * s), (0.0, -0.28 * s, 1.96 * s), 0.0),
            ("Head", "Neck", (0.0, -0.28 * s, 1.96 * s), (0.0, -0.58 * s, 2.02 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.34 * s, 1.88 * s), (0.0, -0.60 * s, 1.82 * s), 0.0),
            ("Eye_L", "Head", (-0.11 * s, -0.44 * s, 2.02 * s), (-0.14 * s, -0.50 * s, 2.02 * s), 0.0),
            ("Eye_R", "Head", (0.11 * s, -0.44 * s, 2.02 * s), (0.14 * s, -0.50 * s, 2.02 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.25 * s, -0.12 * s, 1.50 * s), (sign * 0.44 * s, -0.18 * s, 1.24 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.44 * s, -0.18 * s, 1.24 * s), (sign * 0.52 * s, -0.32 * s, 1.02 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.52 * s, -0.32 * s, 1.02 * s), (sign * 0.54 * s, -0.44 * s, 0.90 * s), 0.0),
                (f"Thigh_{side}", "Pelvis", (sign * 0.20 * s, 0.08 * s, 0.80 * s), (sign * 0.24 * s, 0.02 * s, 0.46 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.24 * s, 0.02 * s, 0.46 * s), (sign * 0.22 * s, 0.12 * s, 0.14 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.22 * s, 0.12 * s, 0.14 * s), (sign * 0.22 * s, -0.06 * s, 0.02 * s), 0.0),
            ])
        bones.extend([
            ("Tail_01", "Pelvis", (0.0, 0.18 * s, 0.78 * s), (0.0, 0.48 * s, 0.64 * s), 0.0),
            ("Tail_02", "Tail_01", (0.0, 0.48 * s, 0.64 * s), (0.0, 0.82 * s, 0.56 * s), 0.0),
            ("Tail_03", "Tail_02", (0.0, 0.82 * s, 0.56 * s), (0.0, 1.16 * s, 0.64 * s), 0.0),
        ])

    else:
        bones.extend([
            ("Pelvis", "Root", (0.0, 0.0, 0.82 * s), (0.0, 0.0, 1.04 * s), 0.0),
            ("Spine", "Pelvis", (0.0, 0.0, 1.04 * s), (0.0, 0.0, 1.30 * s), 0.0),
            ("Chest", "Spine", (0.0, 0.0, 1.30 * s), (0.0, 0.0, 1.60 * s), 0.0),
            ("Neck", "Chest", (0.0, 0.0, 1.60 * s), (0.0, -0.02 * s, 1.76 * s), 0.0),
            ("Head", "Neck", (0.0, -0.02 * s, 1.76 * s), (0.0, -0.05 * s, 2.08 * s), 0.0),
            ("Jaw", "Head", (0.0, -0.10 * s, 1.80 * s), (0.0, -0.28 * s, 1.76 * s), 0.0),
            ("Eye_L", "Head", (-0.10 * s, -0.19 * s, 1.92 * s), (-0.12 * s, -0.25 * s, 1.92 * s), 0.0),
            ("Eye_R", "Head", (0.10 * s, -0.19 * s, 1.92 * s), (0.12 * s, -0.25 * s, 1.92 * s), 0.0),
        ])
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"UpperArm_{side}", "Chest", (sign * 0.28 * s, 0.0, 1.52 * s), (sign * 0.48 * s, 0.0, 1.24 * s), 0.0),
                (f"Forearm_{side}", f"UpperArm_{side}", (sign * 0.48 * s, 0.0, 1.24 * s), (sign * 0.56 * s, -0.10 * s, 0.96 * s), 0.0),
                (f"Hand_{side}", f"Forearm_{side}", (sign * 0.56 * s, -0.10 * s, 0.96 * s), (sign * 0.58 * s, -0.18 * s, 0.80 * s), 0.0),
                (f"Thigh_{side}", "Pelvis", (sign * 0.16 * s, 0.0, 0.82 * s), (sign * 0.18 * s, 0.0, 0.46 * s), 0.0),
                (f"Shin_{side}", f"Thigh_{side}", (sign * 0.18 * s, 0.0, 0.46 * s), (sign * 0.18 * s, 0.04 * s, 0.12 * s), 0.0),
                (f"Foot_{side}", f"Shin_{side}", (sign * 0.18 * s, 0.04 * s, 0.12 * s), (sign * 0.18 * s, -0.12 * s, 0.02 * s), 0.0),
            ])
        if anat == "multi_limbed":
            for sign, side in ((-1.0, "L"), (1.0, "R")):
                bones.extend([
                    (f"ExtraArm_{side}", "Spine", (sign * 0.22 * s, 0.0, 1.22 * s), (sign * 0.46 * s, -0.08 * s, 1.06 * s), 0.0),
                    (f"ExtraHand_{side}", f"ExtraArm_{side}", (sign * 0.46 * s, -0.08 * s, 1.06 * s), (sign * 0.58 * s, -0.22 * s, 0.88 * s), 0.0),
                ])
        if has_tail:
            bones.extend([
                ("Tail_01", "Pelvis", (0.0, 0.14 * s, 0.82 * s), (0.0, 0.42 * s, 0.72 * s), 0.0),
                ("Tail_02", "Tail_01", (0.0, 0.42 * s, 0.72 * s), (0.0, 0.72 * s, 0.68 * s), 0.0),
                ("Tail_03", "Tail_02", (0.0, 0.72 * s, 0.68 * s), (0.0, 0.98 * s, 0.74 * s), 0.0),
            ])

    if has_wings:
        chest_z = 1.54 * s if anat != "floating_arcane" else 1.60 * s
        chest_y = 0.08 * s if anat != "dragon_winged" else 0.02 * s
        for sign, side in ((-1.0, "L"), (1.0, "R")):
            bones.extend([
                (f"Wing_{side}_01", "Chest", (sign * 0.14 * s, chest_y, chest_z), (sign * 0.68 * s, chest_y + 0.18 * s, chest_z + 0.26 * s), 0.0),
                (f"Wing_{side}_02", f"Wing_{side}_01", (sign * 0.68 * s, chest_y + 0.18 * s, chest_z + 0.26 * s), (sign * 1.24 * s, chest_y + 0.26 * s, chest_z + 0.16 * s), 0.0),
            ])

    return bones


def create_rig_for_monster(monster_spec, mesh_obj, vert_weights):
    """Create Armature, assign normalized skin weights from vert_weights, and bind Armature modifier."""
    slug = monster_spec["slug"]
    bones_spec = get_skeleton_spec(monster_spec)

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
    vg_map = {}
    for b_name in bone_names:
        vg_map[b_name] = mesh_obj.vertex_groups.new(name=b_name)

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
