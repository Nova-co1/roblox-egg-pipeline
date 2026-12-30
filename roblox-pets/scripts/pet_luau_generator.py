"""Generate all 7 Roblox Luau modules + Studio Import & Architecture Guide for 600 Pets."""

import json
import os


def _rgb255(rgb_lin):
    # Convert approximate linear to 0..255 sRGB for Color3.fromRGB
    out = []
    for c in rgb_lin:
        c = max(0.0, min(1.0, float(c)))
        s = c * 12.92 if c <= 0.0031308 else (1.055 * (c ** (1.0 / 2.4)) - 0.055)
        out.append(int(round(max(0.0, min(1.0, s)) * 255)))
    return tuple(out)


def generate_all_luau_modules(pets_dir, pets):
    roblox_dir = os.path.join(pets_dir, "roblox")
    os.makedirs(roblox_dir, exist_ok=True)
    sorted_pets = sorted(pets, key=lambda x: x["id"])

    # ------------------------------------------------------------------
    # 1. PetCatalog.luau
    # ------------------------------------------------------------------
    cat_lines = [
        "--!strict",
        "-- Auto-generated Roblox 600 Premium Pet Catalog (560 Egg-Matched + 40 Exclusive Bonus)",
        "-- Place inside ReplicatedStorage.Modules.Pets.PetCatalog",
        "",
        "export type PetEntry = {",
        "    Id: number,",
        "    PetId: string,",
        "    Name: string,",
        "    IsExclusiveBonus: boolean,",
        "    SourceEggInstanceId: string?,",
        "    SourceEggVarietyId: number?,",
        "    SourceEggVarietyName: string,",
        "    Biome: string,",
        "    Personality: string,",
        "    Species: string,",
        "    Anatomy: string,",
        "    Rarity: string,",
        "    SpecialVariant: string,",
        "    LocomotionType: string,",
        "    Move5Name: string,",
        "    Scale: number,",
        "    PrimaryColor: Color3,",
        "    AccentColor: Color3,",
        "    RiggedFBXFile: string,",
        "    GLBFile: string,",
        "    ThumbnailFile: string,",
        "    BoneCount: number,",
        "    TriangleCount: number,",
        "}",
        "",
        "local PetCatalog = {}",
        "PetCatalog.Pets = {} :: { [number]: PetEntry }",
        "PetCatalog.ByPetId = {} :: { [string]: PetEntry }",
        "PetCatalog.ByEggInstanceId = {} :: { [string]: PetEntry }",
        "",
        "local RAW_DATA: { [number]: PetEntry } = {",
    ]

    for p in sorted_pets:
        pr, pg, pb = _rgb255(p["colors_linear"]["primary"])
        ar, ag, ab = _rgb255(p["colors_linear"]["accent"])
        egg_inst = json.dumps(p["source_egg_instance_id"]) if p["source_egg_instance_id"] else "nil"
        egg_vid = str(p["source_egg_variety_id"]) if p["source_egg_variety_id"] else "nil"
        cat_lines.extend([
            f"    [{p['id']}] = {{",
            f"        Id = {p['id']},",
            f"        PetId = {json.dumps(p['pet_id'])},",
            f"        Name = {json.dumps(p['name'])},",
            f"        IsExclusiveBonus = {'true' if p['is_exclusive_bonus'] else 'false'},",
            f"        SourceEggInstanceId = {egg_inst},",
            f"        SourceEggVarietyId = {egg_vid},",
            f"        SourceEggVarietyName = {json.dumps(p['source_egg_variety_name'])},",
            f"        Biome = {json.dumps(p['biome'])},",
            f"        Personality = {json.dumps(p['personality'])},",
            f"        Species = {json.dumps(p['species_label'])},",
            f"        Anatomy = {json.dumps(p['anatomy'])},",
            f"        Rarity = {json.dumps(p['rarity'])},",
            f"        SpecialVariant = {json.dumps(p['special_variant'])},",
            f"        LocomotionType = {json.dumps(p['locomotion'])},",
            f"        Move5Name = {json.dumps(p['move5_name'])},",
            f"        Scale = {round(float(p['proportions']['scale']), 3)},",
            f"        PrimaryColor = Color3.fromRGB({pr}, {pg}, {pb}),",
            f"        AccentColor = Color3.fromRGB({ar}, {ag}, {ab}),",
            f"        RiggedFBXFile = {json.dumps(p['rigged_fbx_relpath'])},",
            f"        GLBFile = {json.dumps(p['glb_relpath'])},",
            f"        ThumbnailFile = {json.dumps(p['thumbnail_relpath'])},",
            f"        BoneCount = {p['rig_stats']['bone_count']},",
            f"        TriangleCount = {p['mesh_stats']['triangle_count']},",
            "    },",
        ])

    cat_lines.extend([
        "}",
        "",
        "PetCatalog.Pets = RAW_DATA",
        "for _, entry in pairs(RAW_DATA) do",
        "    PetCatalog.ByPetId[entry.PetId] = entry",
        "    if entry.SourceEggInstanceId ~= nil then",
        "        PetCatalog.ByEggInstanceId[entry.SourceEggInstanceId] = entry",
        "    end",
        "end",
        "",
        "function PetCatalog.GetById(id: number): PetEntry?",
        "    return PetCatalog.Pets[id]",
        "end",
        "",
        "function PetCatalog.GetByPetId(petId: string): PetEntry?",
        "    return PetCatalog.ByPetId[petId]",
        "end",
        "",
        "function PetCatalog.GetByEggInstanceId(eggInstanceId: string): PetEntry?",
        "    return PetCatalog.ByEggInstanceId[eggInstanceId]",
        "end",
        "",
        "function PetCatalog.GetByEggVarietyId(varietyId: number): { PetEntry }",
        "    local list: { PetEntry } = {}",
        "    for _, entry in pairs(PetCatalog.Pets) do",
        "        if entry.SourceEggVarietyId == varietyId then",
        "            table.insert(list, entry)",
        "        end",
        "    end",
        "    table.sort(list, function(a, b) return a.Id < b.Id end)",
        "    return list",
        "end",
        "",
        "return PetCatalog",
        "",
    ])
    with open(os.path.join(roblox_dir, "PetCatalog.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(cat_lines))

    # ------------------------------------------------------------------
    # 2. PetAnimationCatalog.luau
    # ------------------------------------------------------------------
    anim_lines = [
        "--!strict",
        "-- Auto-generated Roblox Pet Animation Catalog (600 Pets x 5 Clips = 3,000 Clips)",
        "-- Replace 'rbxassetid://0' placeholders with uploaded KeyframeSequence Animation IDs from Roblox Studio.",
        "",
        "export type ClipMeta = {",
        "    ClipName: string,",
        "    File: string,",
        "    Looped: boolean,",
        "    Priority: string,",
        "    DurationSec: number,",
        "    AssetId: string,",
        "}",
        "",
        "local PetAnimationCatalog = {}",
        "",
        "PetAnimationCatalog.Clips = {",
    ]
    for p in sorted_pets:
        m5 = p["move5_name"]
        anim_fbxs = p["animation_fbx_relpaths"]
        anims_val = p.get("validation", {}).get("animations", {})
        anim_lines.append(f"    [{json.dumps(p['pet_id'])}] = {{")
        for cname in ("Idle", "Walk", "Run", "Jump", m5):
            looped = "true" if cname in ("Idle", "Walk", "Run", "Fly", "Hover", "Swim", "Slither") else "false"
            prio = "Idle" if cname == "Idle" else ("Movement" if cname in ("Walk", "Run", m5) else "Action")
            dur = anims_val.get(cname, {}).get("duration_sec", 1.5)
            fbx_file = anim_fbxs.get(cname, f"animations/{p['slug']}/{p['slug']}_{cname}.fbx")
            anim_lines.append(
                f"        [{json.dumps(cname)}] = {{ ClipName = {json.dumps(cname)}, File = {json.dumps(fbx_file)}, "
                f"Looped = {looped}, Priority = {json.dumps(prio)}, DurationSec = {dur}, AssetId = \"rbxassetid://0\" }},"
            )
        anim_lines.append("    },")

    anim_lines.extend([
        "}",
        "",
        "function PetAnimationCatalog.GetClips(petId: string)",
        "    return PetAnimationCatalog.Clips[petId]",
        "end",
        "",
        "function PetAnimationCatalog.GetClipAssetId(petId: string, clipName: string): string?",
        "    local set = PetAnimationCatalog.Clips[petId]",
        "    if not set then return nil end",
        "    local meta = set[clipName]",
        "    if not meta or meta.AssetId == \"rbxassetid://0\" then",
        "        return nil",
        "    end",
        "    return meta.AssetId",
        "end",
        "",
        "return PetAnimationCatalog",
        "",
    ])
    with open(os.path.join(roblox_dir, "PetAnimationCatalog.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(anim_lines))

    # ------------------------------------------------------------------
    # 3. PetCollectionConfig.luau
    # ------------------------------------------------------------------
    egg_pools = {}
    pers_counts = {}
    for p in sorted_pets:
        pers_counts[p["personality"]] = pers_counts.get(p["personality"], 0) + 1
        vid = p["source_egg_variety_id"]
        if vid is not None:
            egg_pools.setdefault(vid, []).append(p["pet_id"])

    cfg_lines = [
        "--!strict",
        "-- Collection-wide Metadata & Egg-to-Pet Hatch Pools",
        "",
        "local PetCollectionConfig = {",
        f"    TotalPets = {len(sorted_pets)},",
        f"    EggMatchedPets = {sum(1 for p in sorted_pets if not p['is_exclusive_bonus'])},",
        f"    ExclusiveBonusPets = {sum(1 for p in sorted_pets if p['is_exclusive_bonus'])},",
        f"    TotalAnimationClips = {len(sorted_pets) * 5},",
        "    DefaultMaxEquipped = 3,",
        "    TeleportCatchUpStuds = 48,",
        "    PersonalityQuotas = {",
    ]
    for k, v in pers_counts.items():
        cfg_lines.append(f"        [{json.dumps(k)}] = {v},")
    cfg_lines.extend(["    },", "    EggPools = {"])
    for vid in sorted(egg_pools.keys()):
        ids_str = ", ".join(json.dumps(pid) for pid in egg_pools[vid])
        cfg_lines.append(f"        [{vid}] = {{ {ids_str} }},")
    cfg_lines.extend([
        "    },",
        "}",
        "",
        "return PetCollectionConfig",
        "",
    ])
    with open(os.path.join(roblox_dir, "PetCollectionConfig.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(cfg_lines))

    # ------------------------------------------------------------------
    # 4. PetRarityConfig.luau
    # ------------------------------------------------------------------
    rarity_luau = """--!strict
-- Rarity Tiers (10) and Special Visual Variants (Shiny, Golden, Rainbow, Dark, Radiant, Ancient)
-- Variants alter material properties, metallic reflectance, outline highlights, and particle emission.

local PetRarityConfig = {}

PetRarityConfig.Rarities = {
    Common    = { Order = 1,  Multiplier = 1.0,  Color = Color3.fromRGB(190, 200, 212), SparkleRate = 0 },
    Uncommon  = { Order = 2,  Multiplier = 1.5,  Color = Color3.fromRGB(94, 214, 120),  SparkleRate = 2 },
    Rare      = { Order = 3,  Multiplier = 2.4,  Color = Color3.fromRGB(64, 165, 255),  SparkleRate = 4 },
    Epic      = { Order = 4,  Multiplier = 4.0,  Color = Color3.fromRGB(182, 88, 255),  SparkleRate = 7 },
    Legendary = { Order = 5,  Multiplier = 7.5,  Color = Color3.fromRGB(255, 195, 48),  SparkleRate = 12 },
    Mythic    = { Order = 6,  Multiplier = 14.0, Color = Color3.fromRGB(255, 76, 130),  SparkleRate = 18 },
    Divine    = { Order = 7,  Multiplier = 28.0, Color = Color3.fromRGB(255, 240, 150), SparkleRate = 24 },
    Celestial = { Order = 8,  Multiplier = 50.0, Color = Color3.fromRGB(115, 232, 255), SparkleRate = 30 },
    Secret    = { Order = 9,  Multiplier = 95.0, Color = Color3.fromRGB(156, 72, 255),  SparkleRate = 36 },
    Exclusive = { Order = 10, Multiplier = 150.0,Color = Color3.fromRGB(255, 215, 80),  SparkleRate = 42 },
}

PetRarityConfig.Variants = {
    Normal  = { StatMultiplier = 1.0, OutlineTransparency = 1.0, ParticleRate = 0, CycleRainbow = false },
    Shiny   = { StatMultiplier = 1.5, OutlineTransparency = 0.35, OutlineColor = Color3.fromRGB(255, 255, 255), ParticleRate = 8, CycleRainbow = false },
    Golden  = { StatMultiplier = 2.5, Material = Enum.Material.Metal, Tint = Color3.fromRGB(255, 204, 64), Reflectance = 0.38, OutlineTransparency = 0.25, OutlineColor = Color3.fromRGB(255, 224, 110), ParticleRate = 12, CycleRainbow = false },
    Rainbow = { StatMultiplier = 4.0, Reflectance = 0.25, OutlineTransparency = 0.15, OutlineColor = Color3.fromRGB(255, 140, 255), ParticleRate = 16, CycleRainbow = true },
    Dark    = { StatMultiplier = 6.0, Material = Enum.Material.ForceField, Tint = Color3.fromRGB(48, 20, 74), OutlineTransparency = 0.1, OutlineColor = Color3.fromRGB(190, 60, 255), ParticleRate = 18, CycleRainbow = false },
    Radiant = { StatMultiplier = 8.0, Material = Enum.Material.Neon, Tint = Color3.fromRGB(255, 246, 190), OutlineTransparency = 0.05, OutlineColor = Color3.fromRGB(255, 250, 210), ParticleRate = 24, CycleRainbow = false },
    Ancient = { StatMultiplier = 10.0, Material = Enum.Material.Granite, Tint = Color3.fromRGB(110, 224, 196), OutlineTransparency = 0.15, OutlineColor = Color3.fromRGB(90, 255, 210), ParticleRate = 20, CycleRainbow = false },
}

function PetRarityConfig.ApplyVariantVisuals(petModel: Model, rarityName: string, variantName: string)
    local vCfg = PetRarityConfig.Variants[variantName] or PetRarityConfig.Variants.Normal
    local rCfg = PetRarityConfig.Rarities[rarityName] or PetRarityConfig.Rarities.Common

    if vCfg.OutlineTransparency < 1.0 then
        local hl = Instance.new("Highlight")
        hl.Name = "PetVariantHighlight"
        hl.FillTransparency = 1.0
        hl.OutlineTransparency = vCfg.OutlineTransparency
        hl.OutlineColor = vCfg.OutlineColor or rCfg.Color
        hl.Adornee = petModel
        hl.Parent = petModel
    end

    for _, desc in ipairs(petModel:GetDescendants()) do
        if desc:IsA("BasePart") then
            if vCfg.Reflectance then
                desc.Reflectance = vCfg.Reflectance
            end
            if vCfg.Material and variantName ~= "Normal" then
                desc.Material = vCfg.Material
            end
            if vCfg.Tint then
                desc.Color = desc.Color:Lerp(vCfg.Tint, 0.45)
            end
        end
    end

    local root = petModel.PrimaryPart
    if root and (vCfg.ParticleRate > 0 or rCfg.SparkleRate > 0) then
        local emitter = Instance.new("ParticleEmitter")
        emitter.Name = "RarityAuraParticles"
        emitter.Rate = math.max(vCfg.ParticleRate, rCfg.SparkleRate)
        emitter.Lifetime = NumberRange.new(0.6, 1.1)
        emitter.Speed = NumberRange.new(0.8, 2.2)
        emitter.Size = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.18),
            NumberSequenceKeypoint.new(1, 0.0),
        })
        emitter.Color = ColorSequence.new(vCfg.OutlineColor or rCfg.Color)
        emitter.LightEmission = 0.85
        emitter.Parent = root
    end
end

return PetRarityConfig
"""
    with open(os.path.join(roblox_dir, "PetRarityConfig.luau"), "w", encoding="utf-8") as f:
        f.write(rarity_luau)

    # ------------------------------------------------------------------
    # 5. PetFormationController.luau
    # ------------------------------------------------------------------
    formation_luau = """--!strict
-- Dynamic Pet Formation Layout Calculator (Supports 1, 2, 3, 4, and 5+ equipped pets)

local PetFormationController = {}

function PetFormationController.GetTargetOffset(slotIndex: number, totalEquipped: number, locomotionType: string): CFrame
    local hoverY = if locomotionType == "Fly" then 3.2 elseif locomotionType == "Hover" then 2.2 elseif locomotionType == "Swim" then 1.4 else 0.0
    if totalEquipped <= 1 then
        return CFrame.new(3.2, hoverY, 2.6)
    elseif totalEquipped == 2 then
        local side = if slotIndex == 1 then -3.2 else 3.2
        return CFrame.new(side, hoverY, 3.0)
    elseif totalEquipped == 3 then
        local offsets = {
            Vector3.new(0.0, hoverY, 4.2),
            Vector3.new(-3.6, hoverY, 2.6),
            Vector3.new(3.6, hoverY, 2.6),
        }
        return CFrame.new(offsets[math.clamp(slotIndex, 1, 3)])
    elseif totalEquipped == 4 then
        local offsets = {
            Vector3.new(-2.4, hoverY, 3.2),
            Vector3.new(2.4, hoverY, 3.2),
            Vector3.new(-4.8, hoverY, 5.4),
            Vector3.new(4.8, hoverY, 5.4),
        }
        return CFrame.new(offsets[math.clamp(slotIndex, 1, 4)])
    else
        -- Semicircular layered arc behind player for 5+ equipped formations
        local perRow = 5
        local row = math.floor((slotIndex - 1) / perRow)
        local col = (slotIndex - 1) % perRow
        local rowCount = math.min(perRow, totalEquipped - row * perRow)
        local t = if rowCount > 1 then (col / (rowCount - 1) - 0.5) else 0.0
        local angle = t * math.rad(130)
        local radius = 4.5 + row * 3.0
        return CFrame.new(math.sin(angle) * radius, hoverY, math.cos(angle) * radius + 1.5)
    end
end

return PetFormationController
"""
    with open(os.path.join(roblox_dir, "PetFormationController.luau"), "w", encoding="utf-8") as f:
        f.write(formation_luau)

    # ------------------------------------------------------------------
    # 6. PetFollowController.luau
    # ------------------------------------------------------------------
    follow_luau = """--!strict
-- Client-Side Smooth Cosmetic Pet Follow Controller
-- Place in StarterPlayerScripts / ReplicatedStorage.Modules.Pets.PetFollowController

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local PetFormationController = require(script.Parent.PetFormationController)
local PetAnimationCatalog = require(script.Parent.PetAnimationCatalog)
local PetCollectionConfig = require(script.Parent.PetCollectionConfig)

export type ActivePetState = {
    PetId: string,
    Model: Model,
    LocomotionType: string,
    Move5Name: string,
    SlotIndex: number,
    Animator: Animator?,
    Tracks: { [string]: AnimationTrack },
    CurrentAnim: string,
    PhaseOffset: number,
}

local PetFollowController = {}
local _activeByPlayer: { [Player]: { ActivePetState } } = {}
local _renderConn: RBXScriptConnection? = nil

local function playClip(state: ActivePetState, clipName: string)
    if state.CurrentAnim == clipName then return end
    local prev = state.Tracks[state.CurrentAnim]
    if prev then prev:Stop(0.18) end
    local nxt = state.Tracks[clipName]
    if nxt then
        nxt:Play(0.18)
        state.CurrentAnim = clipName
    end
end

local function loadTracks(model: Model, petId: string, move5Name: string): (Animator?, { [string]: AnimationTrack })
    local animCtrl = model:FindFirstChildOfClass("AnimationController") or model:FindFirstChildOfClass("Humanoid")
    if not animCtrl then return nil, {} end
    local animator = animCtrl:FindFirstChildOfClass("Animator")
    if not animator then
        animator = Instance.new("Animator")
        animator.Parent = animCtrl
    end
    local tracks: { [string]: AnimationTrack } = {}
    for _, cname in ipairs({ "Idle", "Walk", "Run", "Jump", move5Name }) do
        local assetId = PetAnimationCatalog.GetClipAssetId(petId, cname)
        if assetId then
            local anim = Instance.new("Animation")
            anim.AnimationId = assetId
            local ok, track = pcall(function() return animator:LoadAnimation(anim) end)
            if ok and track then
                track.Looped = (cname ~= "Jump" and cname ~= "Pounce")
                tracks[cname] = track
            end
        end
    end
    return animator, tracks
end

function PetFollowController.AttachPets(owner: Player, equippedModels: { { PetId: string, Model: Model, LocomotionType: string, Move5Name: string } })
    PetFollowController.ClearPlayer(owner)
    local list: { ActivePetState } = {}
    for i, item in ipairs(equippedModels) do
        local animator, tracks = loadTracks(item.Model, item.PetId, item.Move5Name)
        local state: ActivePetState = {
            PetId = item.PetId,
            Model = item.Model,
            LocomotionType = item.LocomotionType,
            Move5Name = item.Move5Name,
            SlotIndex = i,
            Animator = animator,
            Tracks = tracks,
            CurrentAnim = "",
            PhaseOffset = i * 1.37,
        }
        playClip(state, "Idle")
        table.insert(list, state)
    end
    _activeByPlayer[owner] = list
end

function PetFollowController.ClearPlayer(owner: Player)
    local list = _activeByPlayer[owner]
    if not list then return end
    for _, st in ipairs(list) do
        for _, tr in pairs(st.Tracks) do
            pcall(function() tr:Stop(0) end)
        end
        if st.Model and st.Model.Parent then
            st.Model:Destroy()
        end
    end
    _activeByPlayer[owner] = nil
end

function PetFollowController.Start()
    if _renderConn then return end
    local rayParams = RaycastParams.new()
    rayParams.FilterType = Enum.RaycastFilterType.Exclude

    _renderConn = RunService.RenderStepped:Connect(function(dt: number)
        local t = os.clock()
        local alpha = math.clamp(dt * 8.5, 0.04, 0.5)
        for owner, list in pairs(_activeByPlayer) do
            local char = owner.Character
            local hrp = char and char:FindFirstChild("HumanoidRootPart") :: BasePart?
            local hum = char and char:FindFirstChildOfClass("Humanoid")
            if not (hrp and hum) then continue end

            rayParams.FilterDescendantsInstances = { char }
            local speed = hrp.AssemblyLinearVelocity.Magnitude
            local total = #list

            for _, st in ipairs(list) do
                if not st.Model.PrimaryPart then continue end
                local offset = PetFormationController.GetTargetOffset(st.SlotIndex, total, st.LocomotionType)
                local targetCF = hrp.CFrame * offset

                if st.LocomotionType == "Ground" then
                    local res = workspace:Raycast(targetCF.Position + Vector3.new(0, 6, 0), Vector3.new(0, -14, 0), rayParams)
                    if res then
                        local y = res.Position.Y + (st.Model:GetExtentsSize().Y * 0.5)
                        targetCF = CFrame.new(targetCF.Position.X, y, targetCF.Position.Z) * targetCF.Rotation
                    end
                else
                    local bob = math.sin(t * 3.1 + st.PhaseOffset) * 0.35
                    targetCF = targetCF + Vector3.new(0, bob, 0)
                end

                local curCF = st.Model:GetPivot()
                local dist = (targetCF.Position - curCF.Position).Magnitude
                if dist > PetCollectionConfig.TeleportCatchUpStuds then
                    st.Model:PivotTo(targetCF)
                else
                    st.Model:PivotTo(curCF:Lerp(targetCF, alpha))
                end

                if hum:GetState() == Enum.HumanoidStateType.Jumping or hum:GetState() == Enum.HumanoidStateType.Freefall then
                    playClip(st, "Jump")
                elseif speed > 18 then
                    playClip(st, if st.LocomotionType ~= "Ground" then st.Move5Name else "Run")
                elseif speed > 1.5 then
                    playClip(st, "Walk")
                else
                    playClip(st, "Idle")
                end
            end
        end
    end)
    Players.PlayerRemoving:Connect(PetFollowController.ClearPlayer)
end

return PetFollowController
"""
    with open(os.path.join(roblox_dir, "PetFollowController.luau"), "w", encoding="utf-8") as f:
        f.write(follow_luau)

    # ------------------------------------------------------------------
    # 7. PetEquipController.luau
    # ------------------------------------------------------------------
    equip_luau = """--!strict
-- Server-Authoritative Pet Inventory & Equip Controller
-- NEVER trust client requests to grant pets, rarities, or stat multipliers.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local PetCatalog = require(script.Parent.PetCatalog)
local PetCollectionConfig = require(script.Parent.PetCollectionConfig)

export type OwnedPetRecord = {
    Uid: string,
    PetId: string,
    Variant: string,
    Level: number,
}

local PetEquipController = {}
local _playerInventories: { [number]: { [string]: OwnedPetRecord } } = {}
local _playerEquipped: { [number]: { string } } = {}
local _playerMaxSlots: { [number]: number } = {}

local function assertServer()
    assert(RunService:IsServer(), "PetEquipController mutations may only run on the Server")
end

function PetEquipController.InitPlayer(player: Player, initialOwned: { OwnedPetRecord }?, maxSlots: number?)
    assertServer()
    local inv: { [string]: OwnedPetRecord } = {}
    if initialOwned then
        for _, rec in ipairs(initialOwned) do
            if PetCatalog.GetByPetId(rec.PetId) then
                inv[rec.Uid] = rec
            end
        end
    end
    _playerInventories[player.UserId] = inv
    _playerEquipped[player.UserId] = {}
    _playerMaxSlots[player.UserId] = maxSlots or PetCollectionConfig.DefaultMaxEquipped
end

function PetEquipController.ServerGrantPet(player: Player, uid: string, petId: string, variant: string?): boolean
    assertServer()
    if not PetCatalog.GetByPetId(petId) then
        return false
    end
    local inv = _playerInventories[player.UserId]
    if not inv then return false end
    inv[uid] = {
        Uid = uid,
        PetId = petId,
        Variant = variant or "Normal",
        Level = 1,
    }
    return true
end

function PetEquipController.RequestEquip(player: Player, petUid: string): (boolean, string)
    assertServer()
    local inv = _playerInventories[player.UserId]
    local eq = _playerEquipped[player.UserId]
    local maxSlots = _playerMaxSlots[player.UserId] or PetCollectionConfig.DefaultMaxEquipped
    if not (inv and eq) then
        return false, "InventoryNotInitialized"
    end
    if not inv[petUid] then
        return false, "NotOwned"
    end
    for _, existingUid in ipairs(eq) do
        if existingUid == petUid then
            return false, "AlreadyEquipped"
        end
    end
    if #eq >= maxSlots then
        return false, "MaxSlotsReached"
    end
    table.insert(eq, petUid)
    return true, "Equipped"
end

function PetEquipController.RequestUnequip(player: Player, petUid: string): boolean
    assertServer()
    local eq = _playerEquipped[player.UserId]
    if not eq then return false end
    for idx, existingUid in ipairs(eq) do
        if existingUid == petUid then
            table.remove(eq, idx)
            return true
        end
    end
    return false
end

function PetEquipController.GetEquippedSnapshot(player: Player): { OwnedPetRecord }
    local inv = _playerInventories[player.UserId]
    local eq = _playerEquipped[player.UserId]
    local out: { OwnedPetRecord } = {}
    if not (inv and eq) then return out end
    for _, uid in ipairs(eq) do
        local rec = inv[uid]
        if rec then
            table.insert(out, rec)
        end
    end
    return out
end

Players.PlayerRemoving:Connect(function(player: Player)
    _playerInventories[player.UserId] = nil
    _playerEquipped[player.UserId] = nil
    _playerMaxSlots[player.UserId] = nil
end)

return PetEquipController
"""
    with open(os.path.join(roblox_dir, "PetEquipController.luau"), "w", encoding="utf-8") as f:
        f.write(equip_luau)

    # ------------------------------------------------------------------
    # 8. RobloxPetsGuide.md
    # ------------------------------------------------------------------
    guide = """# Ultimate 600 Premium Roblox Pets — Studio Integration Guide

## Contents
- `PetCatalog.luau` — Typed Luau catalog of all **600 pets** (`560` mapped 1:1 to your 560 egg instances + `40` exclusive bonus pets).
- `PetAnimationCatalog.luau` — Metadata & asset ID lookup for **3,000 keyframed animations** (`600 x 5`: `Idle`, `Walk`, `Run`, `Jump`, plus `Fly`/`Hover`/`Swim`/`Slither`/`Pounce`).
- `PetCollectionConfig.luau` — Egg variety hatch pools, personality quotas, and follow thresholds.
- `PetRarityConfig.luau` — 10 rarity tiers (`Common` .. `Exclusive`) + 6 variant visual overrides (`Shiny`, `Golden`, `Rainbow`, `Dark`, `Radiant`, `Ancient`).
- `PetFormationController.luau` — Formation offsets for `1`, `2`, `3`, `4`, and `5+` equipped pets.
- `PetFollowController.luau` — Client-side smooth spring/lerp following, ground raycast vs flight/hover bobbing, and state-driven animations.
- `PetEquipController.luau` — Server-authoritative inventory, equip validation, and anti-exploit guards.

## Roblox Studio Setup Steps
1. Import rigged `.fbx` models from `rigged_fbx/` using **Roblox Studio → Avatar / Home → Import 3D**.
2. Upload each pet's 5 `.fbx` animation files from `animations/<pet_id>/` inside Roblox **Animation Editor** bound to that pet's rig, publish to Roblox, and paste the resulting `rbxassetid://...` IDs into `PetAnimationCatalog.luau`.
3. Place all `.luau` modules under `ReplicatedStorage.Modules.Pets`.
4. Keep `PetEquipController` strictly server-side (`ServerScriptService` wrapper calling `InitPlayer`, `ServerGrantPet`, `RequestEquip`, `RequestUnequip`) and run `PetFollowController.Start()` only in a `LocalScript` for smooth cosmetic rendering.

> **Important:** Automated checks verify GLB/FBX geometry, skeletons, skin weights, keyframed motion, textures, and JSON/Luau structure in Blender 4.2.3 LTS, but live **Roblox Studio runtime compatibility requires Play Solo testing inside Roblox Studio** after uploading models and animations.
"""
    with open(os.path.join(roblox_dir, "RobloxPetsGuide.md"), "w", encoding="utf-8") as f:
        f.write(guide)
