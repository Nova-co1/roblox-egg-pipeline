"""Roblox GLB, rigged FBX, and per-animation FBX exporter for the 59 monsters."""

import os
import bpy


def _select_rig_and_mesh(arm_obj, mesh_obj):
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj


def _reset_pose_bones(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def export_monster_glb(arm_obj, mesh_obj, actions, glb_path):
    """Export rigged + textured + 5-animation preview GLB via NLA tracks."""
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = None
    _reset_pose_bones(arm_obj)

    for tr in list(arm_obj.animation_data.nla_tracks):
        arm_obj.animation_data.nla_tracks.remove(tr)

    for anim_name, action in actions.items():
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = anim_name
        strip = track.strips.new(anim_name, int(action.frame_range[0]), action)
        strip.name = anim_name

    _select_rig_and_mesh(arm_obj, mesh_obj)
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_yup=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_skins=True,
        export_extras=True,
    )

    # Clean NLA tracks after GLB export so FBX exports remain isolated
    for tr in list(arm_obj.animation_data.nla_tracks):
        arm_obj.animation_data.nla_tracks.remove(tr)


def export_rigged_fbx(arm_obj, mesh_obj, fbx_path):
    """Export clean bind-pose rigged FBX for Roblox Studio 3D Importer."""
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
    if arm_obj.animation_data is not None:
        arm_obj.animation_data.action = None
        for tr in list(arm_obj.animation_data.nla_tracks):
            arm_obj.animation_data.nla_tracks.remove(tr)
    _reset_pose_bones(arm_obj)

    _select_rig_and_mesh(arm_obj, mesh_obj)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        object_types={"ARMATURE", "MESH"},
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        use_armature_deform_only=False,
        bake_anim=False,
        path_mode="COPY",
        embed_textures=True,
    )


def export_animation_fbxs(arm_obj, mesh_obj, actions, anim_dir, slug):
    """Export 5 separate baked animation FBXs (Idle, Walk, Run, Attack, HitReact)."""
    os.makedirs(anim_dir, exist_ok=True)
    scene = bpy.context.scene
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()

    exported = {}
    for anim_name, action in actions.items():
        _reset_pose_bones(arm_obj)
        arm_obj.animation_data.action = action
        scene.frame_start = int(action.frame_range[0])
        scene.frame_end = int(action.frame_range[1])

        fbx_path = os.path.join(anim_dir, f"{slug}_{anim_name}.fbx")
        _select_rig_and_mesh(arm_obj, mesh_obj)
        bpy.ops.export_scene.fbx(
            filepath=fbx_path,
            use_selection=True,
            global_scale=1.0,
            apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_ALL",
            axis_forward="-Z",
            axis_up="Y",
            object_types={"ARMATURE", "MESH"},
            use_mesh_modifiers=True,
            mesh_smooth_type="FACE",
            add_leaf_bones=False,
            primary_bone_axis="Y",
            secondary_bone_axis="X",
            use_armature_deform_only=False,
            bake_anim=True,
            bake_anim_use_all_bones=True,
            bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False,
            bake_anim_force_startend_keying=True,
            bake_anim_step=1.0,
            bake_anim_simplify_factor=0.5,
            path_mode="AUTO",
            embed_textures=False,
        )
        exported[anim_name] = fbx_path

    arm_obj.animation_data.action = None
    _reset_pose_bones(arm_obj)
    return exported
