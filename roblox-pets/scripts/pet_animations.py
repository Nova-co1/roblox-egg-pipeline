"""Procedural 5-clip keyframed animation builder for 600 pets (3,000 total clips).

Every pet receives 5 distinct keyframed Actions:
  1. Idle     (3.0s loop) — breathing, head scan, blinking, tail/wing/orbit sway
  2. Walk     (1.6s loop) — anatomy-specific trot, hop, slither, swim, tripod gait, hover drift
  3. Run      (1.0s loop) — rapid bound, gallop, wingbeat sprint, or vortex dash
  4. Jump     (1.2s arc)  — crouch anticipation -> launch -> apex tuck -> land squash & recovery
  5. <Move5>  (1.4s-2.0s) — species-specific signature clip: Fly, Hover, Swim, Slither, or Pounce
"""

import math
import bpy


FPS = 30


def _reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def _key_bone(arm_obj, bname, frame, rot=None, loc=None, scale=None):
    pb = arm_obj.pose.bones.get(bname)
    if pb is None:
        return
    pb.rotation_mode = "XYZ"
    if rot is not None:
        pb.rotation_euler = rot
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert(data_path="location", frame=frame)
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert(data_path="scale", frame=frame)


def _make_action(arm_obj, action_name, num_frames, sample_fn):
    action = bpy.data.actions.new(name=action_name)
    action.use_fake_user = True
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    _reset_pose(arm_obj)

    step = max(2, num_frames // 9)
    frames = list(range(0, num_frames, step))
    if frames[-1] != num_frames:
        frames.append(num_frames)

    for f in frames:
        sample_fn(f, f / num_frames)

    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"

    return action


def generate_pet_animations(arm_obj, pet_spec):
    """Create 5 distinct keyframed Actions (Idle, Walk, Run, Jump, Move5) for arm_obj."""
    anat = pet_spec["anatomy"]
    move5 = pet_spec["move5_name"]
    pid = pet_spec["id"]
    pers = 0.88 + 0.025 * (pid % 9)
    is_quad = anat == "quadruped_pet"
    is_float = anat in ("floating_mystic", "aquatic_swim")
    is_serp = anat == "serpent_coil"
    is_arach = anat == "arachnid_multi"

    actions = {}

    # ---------------- 1. IDLE (90 frames / 3.0s seamless loop) ----------------
    def sample_idle(f, p):
        ang = 2.0 * math.pi * p
        breath = math.sin(ang)
        head_yaw = 0.14 * math.sin(ang) * pers
        bob = 0.055 * breath if is_float else 0.014 * breath
        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, bob), rot=(0.0, 0.0, 0.03 * math.sin(ang)))
        _key_bone(arm_obj, "Spine", f, rot=(0.04 * breath, 0.0, 0.03 * math.cos(ang)))
        _key_bone(arm_obj, "Chest", f, rot=(0.06 * breath, 0.0, -0.02 * math.sin(ang)))
        _key_bone(arm_obj, "Neck", f, rot=(-0.03 * breath, 0.0, 0.05 * head_yaw))
        _key_bone(arm_obj, "Head", f, rot=(0.05 * breath, 0.03 * math.sin(ang), head_yaw))
        _key_bone(arm_obj, "Jaw", f, rot=(max(0.0, 0.08 * math.sin(ang)), 0.0, 0.0))

        blink = 0.14 if 0.44 <= p <= 0.54 else 1.0
        _key_bone(arm_obj, "Eye_L", f, scale=(1.0, 1.0, blink))
        _key_bone(arm_obj, "Eye_R", f, scale=(1.0, 1.0, blink))

        _key_bone(arm_obj, "Tail_01", f, rot=(0.04 * breath, 0.0, 0.18 * math.sin(ang)))
        _key_bone(arm_obj, "Tail_02", f, rot=(0.05 * math.sin(ang - 0.5), 0.0, 0.24 * math.sin(ang - 0.6)))
        _key_bone(arm_obj, "Tail_03", f, rot=(0.06 * math.sin(ang - 1.0), 0.0, 0.28 * math.sin(ang - 1.2)))
        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.16 * math.sin(ang), 0.0))
        _key_bone(arm_obj, "Wing_L_02", f, rot=(0.0, 0.20 * math.sin(ang - 0.5), 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.16 * math.sin(ang), 0.0))
        _key_bone(arm_obj, "Wing_R_02", f, rot=(0.0, -0.20 * math.sin(ang - 0.5), 0.0))
        _key_bone(arm_obj, "Orbit_L", f, loc=(0.0, 0.0, 0.05 * math.sin(ang)), rot=(0.0, 0.0, 0.25 * math.sin(ang)))
        _key_bone(arm_obj, "Orbit_R", f, loc=(0.0, 0.0, -0.05 * math.sin(ang)), rot=(0.0, 0.0, -0.25 * math.sin(ang)))
        _key_bone(arm_obj, "Fin_L", f, rot=(0.0, 0.12 * math.sin(ang), 0.0))
        _key_bone(arm_obj, "Fin_R", f, rot=(0.0, -0.12 * math.sin(ang), 0.0))

    actions["Idle"] = _make_action(arm_obj, f"{pet_spec['slug']}_Idle", 90, sample_idle)

    # ---------------- 2. WALK (48 frames / 1.6s seamless loop) ----------------
    def sample_walk(f, p):
        ang = 2.0 * math.pi * p
        s1 = math.sin(ang)
        s2 = math.sin(ang + math.pi)
        bob = 0.04 * abs(math.sin(ang)) if not is_float else 0.07 * math.sin(ang)
        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, bob), rot=(0.04 * math.cos(ang), 0.04 * s1, 0.08 * s1 if is_serp else 0.04 * s1))
        _key_bone(arm_obj, "Spine", f, rot=(0.04 * s1, 0.0, 0.18 * math.sin(ang - 0.4) if is_serp else -0.04 * s1))
        _key_bone(arm_obj, "Chest", f, rot=(0.05 * math.cos(ang), 0.0, 0.16 * math.sin(ang - 0.8) if is_serp else 0.04 * s1))
        _key_bone(arm_obj, "Head", f, rot=(-0.03 * math.cos(ang), 0.0, -0.06 * s1))

        # Diagonal/alternating leg swing
        arm_swing = 0.36 * s1
        _key_bone(arm_obj, "Thigh_L", f, rot=(0.40 * s1, 0.0, 0.0))
        _key_bone(arm_obj, "Shin_L", f, rot=(max(0.0, -0.45 * math.cos(ang)), 0.0, 0.0))
        _key_bone(arm_obj, "Thigh_R", f, rot=(0.40 * s2, 0.0, 0.0))
        _key_bone(arm_obj, "Shin_R", f, rot=(max(0.0, -0.45 * math.cos(ang + math.pi)), 0.0, 0.0))
        _key_bone(arm_obj, "UpperArm_L", f, rot=(arm_swing if not is_quad else -0.38 * s1, 0.0, 0.0))
        _key_bone(arm_obj, "UpperArm_R", f, rot=(-arm_swing if not is_quad else -0.38 * s2, 0.0, 0.0))
        _key_bone(arm_obj, "Forearm_L", f, rot=(-0.20 + 0.18 * s1, 0.0, 0.0))
        _key_bone(arm_obj, "Forearm_R", f, rot=(-0.20 + 0.18 * s2, 0.0, 0.0))

        if is_arach:
            for idx in (1, 2, 3):
                ph = ang + (idx % 2) * math.pi
                _key_bone(arm_obj, f"Leg_L_{idx:02d}_Upper", f, rot=(0.0, 0.18 * math.sin(ph), 0.24 * math.cos(ph)))
                _key_bone(arm_obj, f"Leg_R_{idx:02d}_Upper", f, rot=(0.0, -0.18 * math.sin(ph + math.pi), -0.24 * math.cos(ph + math.pi)))

        _key_bone(arm_obj, "Tail_01", f, rot=(0.0, 0.0, 0.22 * math.sin(ang - 0.5)))
        _key_bone(arm_obj, "Tail_02", f, rot=(0.0, 0.0, 0.30 * math.sin(ang - 1.0)))
        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.28 * s1, 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.28 * s1, 0.0))
        _key_bone(arm_obj, "Fin_L", f, rot=(0.0, 0.22 * s1, 0.0))
        _key_bone(arm_obj, "Fin_R", f, rot=(0.0, -0.22 * s1, 0.0))

    actions["Walk"] = _make_action(arm_obj, f"{pet_spec['slug']}_Walk", 48, sample_walk)

    # ---------------- 3. RUN (30 frames / 1.0s seamless loop) ----------------
    def sample_run(f, p):
        ang = 2.0 * math.pi * p
        s1 = math.sin(ang)
        s2 = math.sin(ang + math.pi)
        bob = 0.09 * abs(s1) if not is_float else 0.11 * s1
        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, -0.02 * s1, bob), rot=(0.14 + 0.10 * s1, 0.0, 0.14 * s1 if is_serp else 0.04 * math.cos(ang)))
        _key_bone(arm_obj, "Spine", f, rot=(0.12 * math.cos(ang), 0.0, 0.28 * math.sin(ang - 0.3) if is_serp else 0.0))
        _key_bone(arm_obj, "Chest", f, rot=(0.10 * s1, 0.0, 0.24 * math.sin(ang - 0.7) if is_serp else 0.0))
        _key_bone(arm_obj, "Head", f, rot=(-0.10, 0.0, 0.0))
        _key_bone(arm_obj, "Jaw", f, rot=(0.14 * max(0.0, s1), 0.0, 0.0))

        _key_bone(arm_obj, "Thigh_L", f, rot=(0.68 * s1, 0.0, 0.0))
        _key_bone(arm_obj, "Shin_L", f, rot=(max(0.0, -0.75 * math.cos(ang)), 0.0, 0.0))
        _key_bone(arm_obj, "Thigh_R", f, rot=(0.68 * (s1 if is_quad else s2), 0.0, 0.0))
        _key_bone(arm_obj, "Shin_R", f, rot=(max(0.0, -0.75 * math.cos(ang + (0.0 if is_quad else math.pi))), 0.0, 0.0))
        _key_bone(arm_obj, "UpperArm_L", f, rot=(-0.62 * s1, 0.0, 0.0))
        _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.62 * (s1 if is_quad else s2), 0.0, 0.0))

        if is_arach:
            for idx in (1, 2, 3):
                ph = ang + (idx % 2) * math.pi
                _key_bone(arm_obj, f"Leg_L_{idx:02d}_Upper", f, rot=(0.0, 0.30 * math.sin(ph), 0.38 * math.cos(ph)))
                _key_bone(arm_obj, f"Leg_R_{idx:02d}_Upper", f, rot=(0.0, -0.30 * math.sin(ph + math.pi), -0.38 * math.cos(ph + math.pi)))

        _key_bone(arm_obj, "Tail_01", f, rot=(-0.12, 0.0, 0.30 * math.sin(ang - 0.5)))
        _key_bone(arm_obj, "Tail_02", f, rot=(0.0, 0.0, 0.42 * math.sin(ang - 1.0)))
        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.48 * s1, 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.48 * s1, 0.0))
        _key_bone(arm_obj, "Fin_L", f, rot=(0.0, 0.36 * s1, 0.0))
        _key_bone(arm_obj, "Fin_R", f, rot=(0.0, -0.36 * s1, 0.0))

    actions["Run"] = _make_action(arm_obj, f"{pet_spec['slug']}_Run", 30, sample_run)

    # ---------------- 4. JUMP (36 frames / 1.2s anticipation -> apex -> land) ----------------
    def sample_jump(f, p):
        if p < 0.22:
            t = p / 0.22
            z_off = -0.10 * math.sin(math.pi * t * 0.5)
            pitch = 0.22 * t
            wing = -0.30 * t
            leg_bend = -0.45 * t
        elif p < 0.72:
            t = (p - 0.22) / 0.50
            arc = math.sin(math.pi * t)
            z_off = -0.05 + 0.48 * arc
            pitch = -0.24 * math.cos(math.pi * t)
            wing = 0.55 * math.sin(math.pi * t * 2.0)
            leg_bend = 0.35 * arc
        else:
            t = (p - 0.72) / 0.28
            squash = math.sin(math.pi * t)
            z_off = -0.08 * squash
            pitch = 0.16 * squash
            wing = -0.15 * squash
            leg_bend = -0.25 * squash

        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, z_off), rot=(pitch, 0.0, 0.0))
        _key_bone(arm_obj, "Spine", f, rot=(-pitch * 0.5, 0.0, 0.0))
        _key_bone(arm_obj, "Head", f, rot=(-pitch * 0.4, 0.0, 0.0))
        _key_bone(arm_obj, "Thigh_L", f, rot=(leg_bend, 0.0, 0.0))
        _key_bone(arm_obj, "Thigh_R", f, rot=(leg_bend, 0.0, 0.0))
        _key_bone(arm_obj, "UpperArm_L", f, rot=(leg_bend * 0.7, 0.0, -0.25))
        _key_bone(arm_obj, "UpperArm_R", f, rot=(leg_bend * 0.7, 0.0, 0.25))
        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, wing, 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -wing, 0.0))
        _key_bone(arm_obj, "Tail_01", f, rot=(-pitch * 0.8, 0.0, 0.0))

    actions["Jump"] = _make_action(arm_obj, f"{pet_spec['slug']}_Jump", 36, sample_jump)

    # ---------------- 5. SPECIES MOVE5 (Fly / Hover / Swim / Slither / Pounce) ----------------
    m5_frames = 45
    def sample_move5(f, p):
        ang = 2.0 * math.pi * p
        s1 = math.sin(ang)
        if move5 in ("Fly", "Hover"):
            hover_z = 0.24 + 0.10 * s1
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, hover_z), rot=(0.14 + 0.06 * math.cos(ang), 0.0, 0.04 * s1))
            _key_bone(arm_obj, "Chest", f, rot=(0.10, 0.0, 0.0))
            _key_bone(arm_obj, "Head", f, rot=(-0.18, 0.0, 0.08 * math.cos(ang)))
            _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.62 * s1, 0.0))
            _key_bone(arm_obj, "Wing_L_02", f, rot=(0.0, 0.48 * math.sin(ang - 0.5), 0.0))
            _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.62 * s1, 0.0))
            _key_bone(arm_obj, "Wing_R_02", f, rot=(0.0, -0.48 * math.sin(ang - 0.5), 0.0))
            _key_bone(arm_obj, "Orbit_L", f, loc=(0.0, 0.0, 0.10 * s1), rot=(0.0, 0.0, 0.5 * s1))
            _key_bone(arm_obj, "Orbit_R", f, loc=(0.0, 0.0, -0.10 * s1), rot=(0.0, 0.0, -0.5 * s1))
            _key_bone(arm_obj, "Thigh_L", f, rot=(-0.35 + 0.08 * s1, 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_R", f, rot=(-0.35 + 0.08 * s1, 0.0, 0.0))
            _key_bone(arm_obj, "Tail_01", f, rot=(0.16, 0.0, 0.20 * s1))
        elif move5 in ("Swim", "Slither"):
            _key_bone(arm_obj, "Pelvis", f, loc=(0.06 * s1, 0.0, 0.10 * math.cos(ang)), rot=(0.0, 0.0, 0.24 * s1))
            _key_bone(arm_obj, "Spine", f, rot=(0.0, 0.0, 0.34 * math.sin(ang - 0.5)))
            _key_bone(arm_obj, "Chest", f, rot=(0.0, 0.0, 0.28 * math.sin(ang - 1.0)))
            _key_bone(arm_obj, "Head", f, rot=(0.0, 0.0, -0.18 * math.sin(ang - 0.8)))
            _key_bone(arm_obj, "Tail_01", f, rot=(0.0, 0.0, 0.38 * math.sin(ang - 1.3)))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.0, 0.0, 0.45 * math.sin(ang - 1.8)))
            _key_bone(arm_obj, "Tail_03", f, rot=(0.0, 0.0, 0.52 * math.sin(ang - 2.3)))
            _key_bone(arm_obj, "Fin_L", f, rot=(0.0, 0.45 * s1, 0.22 * math.cos(ang)))
            _key_bone(arm_obj, "Fin_R", f, rot=(0.0, -0.45 * s1, -0.22 * math.cos(ang)))
        else:  # Pounce
            if p < 0.30:
                t = p / 0.30
                z_p = -0.12 * t
                pitch = 0.28 * t
                lunge_y = 0.08 * t
            elif p < 0.70:
                t = (p - 0.30) / 0.40
                z_p = 0.36 * math.sin(math.pi * t)
                pitch = -0.32 * math.cos(math.pi * t)
                lunge_y = -0.26 * math.sin(math.pi * t)
            else:
                t = (p - 0.70) / 0.30
                z_p = -0.06 * math.sin(math.pi * t)
                pitch = 0.14 * math.sin(math.pi * t)
                lunge_y = 0.0
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, lunge_y, z_p), rot=(pitch, 0.0, 0.0))
            _key_bone(arm_obj, "Jaw", f, rot=(0.24 * math.sin(math.pi * p), 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_L", f, rot=(-0.65 * math.sin(math.pi * p), 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.65 * math.sin(math.pi * p), 0.0, 0.0))
            _key_bone(arm_obj, "Tail_01", f, rot=(-pitch, 0.0, 0.22 * s1))

    actions[move5] = _make_action(arm_obj, f"{pet_spec['slug']}_{move5}", m5_frames, sample_move5)

    arm_obj.animation_data.action = None
    _reset_pose(arm_obj)
    return actions
