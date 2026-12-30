"""Procedural keyframed character animation generator (5 clips per monster = 295 total).

Creates anatomy-aware, weight-driven animations with anticipation, follow-through,
seamless cyclic looping (Idle, Walk, Run), and creature-specific Attack & HitReact poses.
"""

import math
import bpy


FPS = 30
ANIM_ORDER = ("Idle", "Walk", "Run", "Attack", "HitReact")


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

    # Sample keyframes smoothly across the clip
    step = max(2, num_frames // 10)
    frames = list(range(0, num_frames, step))
    if frames[-1] != num_frames:
        frames.append(num_frames)

    for f in frames:
        phase = f / num_frames  # 0.0 -> 1.0
        sample_fn(f, phase)

    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"

    return action


def generate_monster_animations(arm_obj, monster_spec):
    """Generate all 5 named Actions (Idle, Walk, Run, Attack, HitReact) for arm_obj."""
    anat = monster_spec["anatomy"]
    atk_style = monster_spec["attack_style"]
    timings = monster_spec["timings_sec"]
    mid = monster_spec["id"]
    # Slight per-creature personality factor
    personality = 0.88 + 0.025 * (mid % 9)
    is_quad = anat == "quadruped_beast"
    is_float = anat == "floating_arcane"
    is_aqua = anat == "aquatic_leviathan"

    actions = {}

    # ---------------- A. IDLE (3-5s seamless loop) ----------------
    idle_frames = max(90, min(150, int(round(timings["Idle"] * FPS))))

    def sample_idle(f, p):
        ang = 2.0 * math.pi * p
        breath = math.sin(ang)
        slow_sway = math.sin(ang * 0.5 + 0.3) if p < 1.0 else math.sin(0.3)
        head_scan = math.sin(ang) * 0.14 * personality
        bob_z = (0.06 * math.sin(ang) if is_float else 0.014 * breath)

        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, bob_z), rot=(0.0, 0.0, 0.03 * math.sin(ang)))
        _key_bone(arm_obj, "Spine", f, rot=(0.04 * breath, 0.0, 0.03 * math.cos(ang)))
        _key_bone(arm_obj, "Chest", f, rot=(0.06 * breath, 0.0, -0.02 * math.sin(ang)))
        _key_bone(arm_obj, "Neck", f, rot=(-0.03 * breath, 0.0, 0.04 * head_scan))
        _key_bone(arm_obj, "Head", f, rot=(0.05 * breath, 0.03 * math.sin(ang), head_scan))
        _key_bone(arm_obj, "Jaw", f, rot=(max(0.0, 0.12 * math.sin(ang)), 0.0, 0.0))

        # Blink once near p=0.45..0.52 (reset cleanly at 0 and 1)
        blink_scale = 0.15 if 0.45 <= p <= 0.53 else 1.0
        _key_bone(arm_obj, "Eye_L", f, scale=(1.0, 1.0, blink_scale))
        _key_bone(arm_obj, "Eye_R", f, scale=(1.0, 1.0, blink_scale))

        if not is_quad:
            _key_bone(arm_obj, "UpperArm_L", f, rot=(0.05 * breath, 0.0, 0.08 + 0.05 * breath))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(0.05 * breath, 0.0, -0.08 - 0.05 * breath))
            _key_bone(arm_obj, "Forearm_L", f, rot=(-0.14 - 0.05 * breath, 0.0, 0.0))
            _key_bone(arm_obj, "Forearm_R", f, rot=(-0.14 - 0.05 * breath, 0.0, 0.0))
            _key_bone(arm_obj, "ExtraArm_L", f, rot=(0.08 * breath, 0.0, 0.12))
            _key_bone(arm_obj, "ExtraArm_R", f, rot=(0.08 * breath, 0.0, -0.12))
        else:
            _key_bone(arm_obj, "UpperArm_L", f, rot=(0.0, 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(0.0, 0.0, 0.0))

        # Tail & Wing subtle idle rhythm with follow-through phase lag
        _key_bone(arm_obj, "Tail_01", f, rot=(0.04 * breath, 0.0, 0.16 * math.sin(ang)))
        _key_bone(arm_obj, "Tail_02", f, rot=(0.05 * math.sin(ang - 0.5), 0.0, 0.22 * math.sin(ang - 0.6)))
        _key_bone(arm_obj, "Tail_03", f, rot=(0.06 * math.sin(ang - 1.0), 0.0, 0.26 * math.sin(ang - 1.2)))

        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.16 * math.sin(ang), 0.0))
        _key_bone(arm_obj, "Wing_L_02", f, rot=(0.0, 0.20 * math.sin(ang - 0.6), 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.16 * math.sin(ang), 0.0))
        _key_bone(arm_obj, "Wing_R_02", f, rot=(0.0, -0.20 * math.sin(ang - 0.6), 0.0))

    actions["Idle"] = _make_action(arm_obj, f"{monster_spec['slug']}_Idle", idle_frames, sample_idle)

    # ---------------- B. WALK (1.5-2.5s seamless loop) ----------------
    walk_frames = max(45, min(75, int(round(timings["Walk"] * FPS))))

    def sample_walk(f, p):
        ang = 2.0 * math.pi * p
        s_ang = math.sin(ang)
        c_ang = math.cos(ang)
        bounce = abs(s_ang) * (0.07 if is_float else 0.04)

        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, bounce), rot=(0.05, 0.04 * s_ang, 0.07 * s_ang))
        _key_bone(arm_obj, "Spine", f, rot=(0.06, 0.0, -0.06 * s_ang))
        _key_bone(arm_obj, "Chest", f, rot=(0.05, 0.0, -0.08 * s_ang))
        _key_bone(arm_obj, "Head", f, rot=(-0.06, 0.0, 0.05 * s_ang))

        if is_quad:
            # Diagonal quadruped gait
            _key_bone(arm_obj, "UpperArm_L", f, rot=(0.42 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Forearm_L", f, rot=(max(0.0, -0.45 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.42 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Forearm_R", f, rot=(max(0.0, 0.45 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_L", f, rot=(-0.42 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Shin_L", f, rot=(max(0.0, 0.45 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_R", f, rot=(0.42 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Shin_R", f, rot=(max(0.0, -0.45 * c_ang), 0.0, 0.0))
        elif is_aqua:
            # Serpentine swim undulation
            _key_bone(arm_obj, "UpperArm_L", f, rot=(0.25 * s_ang, 0.15 * c_ang, 0.15))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.25 * s_ang, -0.15 * c_ang, -0.15))
            _key_bone(arm_obj, "Tail_01", f, rot=(0.0, 0.0, 0.28 * s_ang))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.0, 0.0, 0.36 * math.sin(ang - 0.7)))
            _key_bone(arm_obj, "Tail_03", f, rot=(0.0, 0.0, 0.44 * math.sin(ang - 1.4)))
        else:
            # Bipedal / floating / multi-limbed stride
            _key_bone(arm_obj, "Thigh_L", f, rot=(0.46 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Shin_L", f, rot=(max(0.0, -0.52 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "Foot_L", f, rot=(0.20 * c_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_R", f, rot=(-0.46 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Shin_R", f, rot=(max(0.0, 0.52 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "Foot_R", f, rot=(-0.20 * c_ang, 0.0, 0.0))

            _key_bone(arm_obj, "UpperArm_L", f, rot=(-0.36 * s_ang, 0.0, 0.08))
            _key_bone(arm_obj, "Forearm_L", f, rot=(-0.22 - 0.14 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(0.36 * s_ang, 0.0, -0.08))
            _key_bone(arm_obj, "Forearm_R", f, rot=(-0.22 + 0.14 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "ExtraArm_L", f, rot=(0.30 * s_ang, 0.0, 0.12))
            _key_bone(arm_obj, "ExtraArm_R", f, rot=(-0.30 * s_ang, 0.0, -0.12))

        if not is_aqua:
            _key_bone(arm_obj, "Tail_01", f, rot=(0.05, 0.0, 0.20 * s_ang))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.05, 0.0, 0.26 * math.sin(ang - 0.6)))
            _key_bone(arm_obj, "Tail_03", f, rot=(0.05, 0.0, 0.30 * math.sin(ang - 1.2)))

        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.25 * s_ang, 0.0))
        _key_bone(arm_obj, "Wing_L_02", f, rot=(0.0, 0.30 * math.sin(ang - 0.6), 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.25 * s_ang, 0.0))
        _key_bone(arm_obj, "Wing_R_02", f, rot=(0.0, -0.30 * math.sin(ang - 0.6), 0.0))

    actions["Walk"] = _make_action(arm_obj, f"{monster_spec['slug']}_Walk", walk_frames, sample_walk)

    # ---------------- C. RUN (0.8-1.5s seamless loop) ----------------
    run_frames = max(24, min(45, int(round(timings["Run"] * FPS))))

    def sample_run(f, p):
        ang = 2.0 * math.pi * p
        s_ang = math.sin(ang)
        c_ang = math.cos(ang)
        bounce = abs(s_ang) * 0.09

        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, bounce), rot=(0.18, 0.05 * s_ang, 0.10 * s_ang))
        _key_bone(arm_obj, "Spine", f, rot=(0.16, 0.0, -0.10 * s_ang))
        _key_bone(arm_obj, "Chest", f, rot=(0.14, 0.0, -0.12 * s_ang))
        _key_bone(arm_obj, "Head", f, rot=(-0.22, 0.0, 0.06 * s_ang))
        _key_bone(arm_obj, "Jaw", f, rot=(0.10 + 0.08 * abs(s_ang), 0.0, 0.0))

        if is_quad:
            # Bounding gallop
            _key_bone(arm_obj, "UpperArm_L", f, rot=(0.68 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(0.68 * math.sin(ang + 0.5), 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_L", f, rot=(-0.68 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_R", f, rot=(-0.68 * math.sin(ang + 0.5), 0.0, 0.0))
        elif is_aqua:
            _key_bone(arm_obj, "UpperArm_L", f, rot=(0.45 * s_ang, 0.25 * c_ang, 0.20))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.45 * s_ang, -0.25 * c_ang, -0.20))
            _key_bone(arm_obj, "Tail_01", f, rot=(0.0, 0.0, 0.42 * s_ang))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.0, 0.0, 0.52 * math.sin(ang - 0.7)))
            _key_bone(arm_obj, "Tail_03", f, rot=(0.0, 0.0, 0.62 * math.sin(ang - 1.4)))
        else:
            _key_bone(arm_obj, "Thigh_L", f, rot=(0.76 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Shin_L", f, rot=(max(0.0, -0.82 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "Thigh_R", f, rot=(-0.76 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "Shin_R", f, rot=(max(0.0, 0.82 * c_ang), 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_L", f, rot=(-0.65 * s_ang, 0.0, 0.14))
            _key_bone(arm_obj, "Forearm_L", f, rot=(-0.45 - 0.25 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(0.65 * s_ang, 0.0, -0.14))
            _key_bone(arm_obj, "Forearm_R", f, rot=(-0.45 + 0.25 * s_ang, 0.0, 0.0))
            _key_bone(arm_obj, "ExtraArm_L", f, rot=(0.55 * s_ang, 0.0, 0.18))
            _key_bone(arm_obj, "ExtraArm_R", f, rot=(-0.55 * s_ang, 0.0, -0.18))

        if not is_aqua:
            _key_bone(arm_obj, "Tail_01", f, rot=(0.12, 0.0, 0.26 * s_ang))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.10, 0.0, 0.34 * math.sin(ang - 0.6)))
            _key_bone(arm_obj, "Tail_03", f, rot=(0.10, 0.0, 0.42 * math.sin(ang - 1.2)))

        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.52 * s_ang, 0.0))
        _key_bone(arm_obj, "Wing_L_02", f, rot=(0.0, 0.58 * math.sin(ang - 0.6), 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.52 * s_ang, 0.0))
        _key_bone(arm_obj, "Wing_R_02", f, rot=(0.0, -0.58 * math.sin(ang - 0.6), 0.0))

    actions["Run"] = _make_action(arm_obj, f"{monster_spec['slug']}_Run", run_frames, sample_run)

    # ---------------- D. ATTACK (1-2s Anticipation -> Strike -> Recovery) ----------------
    atk_frames = max(30, min(60, int(round(timings["Attack"] * FPS))))

    def sample_attack(f, p):
        # Smooth envelope: 0 -> -1 (anticipation at p=0.28) -> +1 (strike at p=0.52) -> 0 (recovery at 1.0)
        if p <= 0.28:
            env = -math.sin((p / 0.28) * math.pi * 0.5)
        elif p <= 0.55:
            t = (p - 0.28) / 0.27
            env = -math.cos(t * math.pi)
        else:
            t = (p - 0.55) / 0.45
            env = math.cos(t * math.pi * 0.5)

        jaw_open = max(0.0, 0.45 * math.sin(p * math.pi))
        _key_bone(arm_obj, "Jaw", f, rot=(jaw_open, 0.0, 0.0))

        if atk_style == "claw_swipe":
            _key_bone(arm_obj, "Pelvis", f, rot=(0.12 * env, 0.0, -0.28 * env))
            _key_bone(arm_obj, "Spine", f, rot=(0.18 * env, 0.0, -0.32 * env))
            _key_bone(arm_obj, "Chest", f, rot=(0.22 * env, 0.0, -0.36 * env))
            _key_bone(arm_obj, "Head", f, rot=(-0.10 * env, 0.0, 0.24 * env))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.95 * env, 0.0, -0.45))
            _key_bone(arm_obj, "Forearm_R", f, rot=(-0.55 + 0.35 * env, 0.0, 0.0))
            _key_bone(arm_obj, "ExtraArm_R", f, rot=(-0.80 * env, 0.0, -0.30))
        elif atk_style == "tail_strike":
            _key_bone(arm_obj, "Pelvis", f, rot=(0.0, 0.0, 0.55 * env))
            _key_bone(arm_obj, "Spine", f, rot=(0.10 * env, 0.0, 0.45 * env))
            _key_bone(arm_obj, "Tail_01", f, rot=(0.20, 0.0, 0.72 * env))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.25, 0.0, 0.80 * env))
            _key_bone(arm_obj, "Tail_03", f, rot=(0.25, 0.0, 0.85 * env))
        elif atk_style == "wing_gust_strike":
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, max(0.0, 0.16 * -env)), rot=(0.20 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Chest", f, rot=(0.24 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, -0.85 * env, 0.35 * env))
            _key_bone(arm_obj, "Wing_L_02", f, rot=(0.0, -0.65 * env, 0.0))
            _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, 0.85 * env, -0.35 * env))
            _key_bone(arm_obj, "Wing_R_02", f, rot=(0.0, 0.65 * env, 0.0))
        elif atk_style == "head_gore_thrust":
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, -0.14 * env, 0.0), rot=(0.18 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Spine", f, rot=(0.26 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Neck", f, rot=(0.32 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Head", f, rot=(0.38 * env, 0.0, 0.0))
        elif atk_style in ("mechanical_punch", "heavy_arm_slam"):
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, -0.10 * env, 0.0), rot=(0.22 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Chest", f, rot=(0.30 * env, 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_L", f, rot=(-1.15 * env, 0.0, 0.15))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-1.15 * env, 0.0, -0.15))
            _key_bone(arm_obj, "Forearm_L", f, rot=(-0.35, 0.0, 0.0))
            _key_bone(arm_obj, "Forearm_R", f, rot=(-0.35, 0.0, 0.0))
        elif atk_style == "magical_cast":
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.0, max(0.0, 0.14 * math.sin(p * math.pi))), rot=(-0.15 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Chest", f, rot=(0.18 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Head", f, rot=(-0.22 * -env, 0.0, 0.0))
            _key_bone(arm_obj, "UpperArm_L", f, rot=(-0.95 * abs(env), 0.0, 0.45))
            _key_bone(arm_obj, "UpperArm_R", f, rot=(-0.95 * abs(env), 0.0, -0.45))
        else:  # aquatic_lunge
            _key_bone(arm_obj, "Pelvis", f, loc=(0.0, -0.18 * env, 0.0), rot=(0.24 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Spine", f, rot=(0.22 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Head", f, rot=(0.20 * env, 0.0, 0.0))
            _key_bone(arm_obj, "Tail_01", f, rot=(0.0, 0.0, -0.42 * env))
            _key_bone(arm_obj, "Tail_02", f, rot=(0.0, 0.0, 0.48 * env))

    actions["Attack"] = _make_action(arm_obj, f"{monster_spec['slug']}_Attack", atk_frames, sample_attack)

    # ---------------- E. HIT_REACT (0.5-1.0s recoil & recovery) ----------------
    hit_frames = max(15, min(30, int(round(timings["HitReact"] * FPS))))

    def sample_hit(f, p):
        recoil = math.sin(p * math.pi)
        _key_bone(arm_obj, "Pelvis", f, loc=(0.0, 0.12 * recoil, -0.05 * recoil), rot=(-0.24 * recoil, 0.0, 0.18 * recoil))
        _key_bone(arm_obj, "Spine", f, rot=(-0.32 * recoil, 0.0, 0.14 * recoil))
        _key_bone(arm_obj, "Chest", f, rot=(-0.26 * recoil, 0.0, 0.12 * recoil))
        _key_bone(arm_obj, "Head", f, rot=(-0.36 * recoil, 0.12 * recoil, -0.18 * recoil))
        _key_bone(arm_obj, "Jaw", f, rot=(0.28 * recoil, 0.0, 0.0))
        _key_bone(arm_obj, "UpperArm_L", f, rot=(0.45 * recoil, 0.0, 0.35 * recoil))
        _key_bone(arm_obj, "UpperArm_R", f, rot=(0.45 * recoil, 0.0, -0.35 * recoil))
        _key_bone(arm_obj, "Tail_01", f, rot=(-0.25 * recoil, 0.0, 0.25 * recoil))
        _key_bone(arm_obj, "Wing_L_01", f, rot=(0.0, 0.35 * recoil, 0.0))
        _key_bone(arm_obj, "Wing_R_01", f, rot=(0.0, -0.35 * recoil, 0.0))

    actions["HitReact"] = _make_action(arm_obj, f"{monster_spec['slug']}_HitReact", hit_frames, sample_hit)

    _reset_pose(arm_obj)
    arm_obj.animation_data.action = None
    return actions
