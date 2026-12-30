"""Generates all production Luau modules and Roblox VFX implementation guides."""

import json
import os

from vfx_catalog import TEXTURE_SPRITES, VFX_ALIASES, VFX_CATALOG, VFX_MESHES


def _hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def generate_luau_suite(roblox_dir: str):
    os.makedirs(roblox_dir, exist_ok=True)

    # 1. VFXCatalog.luau
    cat_lines = [
        "--!strict",
        "-- Ultimate 185+ Roblox VFX Collection Catalog",
        "-- Place inside ReplicatedStorage.VFX.VFXCatalog",
        "",
        "local VFXCatalog = {}",
        "",
        "-- Placeholder asset maps: populate with real rbxassetid:// values after uploading textures/ & meshes/ in Studio",
        "VFXCatalog.TextureAssets = {",
    ]
    for sp in TEXTURE_SPRITES:
        cat_lines.append(f"    [{json.dumps(sp)}] = \"rbxassetid://0\", -- textures/{sp}.png")
    cat_lines.extend(["}", "", "VFXCatalog.MeshAssets = {"])
    for mh in VFX_MESHES:
        cat_lines.append(f"    [{json.dumps(mh)}] = \"rbxassetid://0\", -- meshes/{mh}.glb")
    cat_lines.extend(["}", "", "VFXCatalog.Aliases = {"])
    for k, v in sorted(VFX_ALIASES.items()):
        cat_lines.append(f"    [{json.dumps(k)}] = {json.dumps(v)},")
    cat_lines.extend(["}", "", "VFXCatalog.Effects = {"])

    for fx in VFX_CATALOG:
        c1 = _hex_rgb(fx["colors"]["primary"])
        c2 = _hex_rgb(fx["colors"]["secondary"])
        c3 = _hex_rgb(fx["colors"]["accent"])
        cat_lines.extend([
            f"    [{json.dumps(fx['id'])}] = {{",
            f"        Index = {fx['index']},",
            f"        Id = {json.dumps(fx['id'])},",
            f"        Name = {json.dumps(fx['name'])},",
            f"        Category = {json.dumps(fx['category'])},",
            f"        Duration = {fx['duration']},",
            f"        Looped = {str(fx['looped']).lower()},",
            f"        PerformanceClass = {json.dumps(fx['performance_class'])},",
            f"        MaxDistanceStuds = {fx['max_distance_studs']},",
            f"        PrimaryColor = Color3.fromRGB({c1[0]}, {c1[1]}, {c1[2]}),",
            f"        SecondaryColor = Color3.fromRGB({c2[0]}, {c2[1]}, {c2[2]}),",
            f"        AccentColor = Color3.fromRGB({c3[0]}, {c3[1]}, {c3[2]}),",
            f"        MeshRef = {json.dumps(fx['mesh_vfx']) if fx['mesh_vfx'] else 'nil'},",
            f"        AttachmentName = {json.dumps(fx['attachment_requirements']['primary_attachment'])},",
            f"        SecondaryAttachmentName = {json.dumps(fx['attachment_requirements']['secondary_attachment']) if fx['attachment_requirements']['secondary_attachment'] else 'nil'},",
            f"        SpawnInstructions = {json.dumps(fx['spawn_instructions'])},",
            f"        CleanupInstructions = {json.dumps(fx['cleanup_instructions'])},",
            f"        Light = {{ Range = {fx['light']['range']}, Brightness = {fx['light']['brightness']} }},",
            "        Layers = {",
        ])
        for ly in fx["layers"]:
            lc0 = _hex_rgb(ly["color_start"])
            lc1 = _hex_rgb(ly["color_end"])
            cat_lines.extend([
                "            {",
                f"                Name = {json.dumps(ly['name'])},",
                f"                TextureRef = {json.dumps(ly['texture'])},",
                f"                Rate = {ly['rate']},",
                f"                Burst = {ly['burst']},",
                f"                Lifetime = NumberRange.new({ly['lifetime'][0]}, {ly['lifetime'][1]}),",
                f"                SizeStart = {ly['size'][0]},",
                f"                SizeEnd = {ly['size'][1]},",
                f"                Speed = NumberRange.new({ly['speed'][0]}, {ly['speed'][1]}),",
                f"                ColorStart = Color3.fromRGB({lc0[0]}, {lc0[1]}, {lc0[2]}),",
                f"                ColorEnd = Color3.fromRGB({lc1[0]}, {lc1[1]}, {lc1[2]}),",
                f"                LightEmission = {ly['light_emission']},",
                f"                Drag = {ly['drag']},",
                f"                GravityY = {ly['gravity_y']},",
                f"                RotSpeed = {ly['rot_speed']},",
                "            },",
            ])
        cat_lines.append("        },")
        if fx["beam"]:
            cat_lines.append(f"        Beam = {{ TextureRef = {json.dumps(fx['beam']['texture'])}, Width0 = {fx['beam']['width0']}, Width1 = {fx['beam']['width1']}, TextureSpeed = {fx['beam']['speed']} }},")
        else:
            cat_lines.append("        Beam = nil,")
        if fx["trail"]:
            cat_lines.append(f"        Trail = {{ TextureRef = {json.dumps(fx['trail']['texture'])}, Lifetime = {fx['trail']['lifetime']}, Width = {fx['trail']['width']} }},")
        else:
            cat_lines.append("        Trail = nil,")
        cat_lines.append("    },")

    cat_lines.extend([
        "}",
        "",
        "function VFXCatalog.Resolve(effectId: string)",
        "    local resolvedId = VFXCatalog.Aliases[effectId] or effectId",
        "    return VFXCatalog.Effects[resolvedId]",
        "end",
        "",
        "return VFXCatalog",
        "",
    ])

    with open(os.path.join(roblox_dir, "VFXCatalog.luau"), "w", encoding="utf-8") as f:
        f.write("\n".join(cat_lines))

    # 2. VFXManager.luau (Client-side pooled & distance-scaled manager)
    vfx_manager = """--!strict
-- Client-Side Pooled & Distance-Aware Roblox VFXManager
-- IMPORTANT: Run VFX playback strictly on the client (LocalScript). Never trust client VFX requests for gameplay rewards or damage.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local VFXCatalog = require(script.Parent.VFXCatalog)

export type QualityLevel = "Low" | "Medium" | "High" | "Ultra"

export type PlayOptions = {
    Scale: number?,
    Duration: number?,
    ColorOverride: Color3?,
    AutoCleanup: boolean?,
}

export type VFXHandle = {
    Id: string,
    AnchorPart: BasePart?,
    Attachments: { Attachment },
    Emitters: { ParticleEmitter },
    Lights: { PointLight },
    Beams: { Beam },
    Trails: { Trail },
    Stopped: boolean,
}

local QUALITY_MULTIPLIERS: { [QualityLevel]: number } = {
    Low = 0.35,
    Medium = 0.65,
    High = 1.0,
    Ultra = 1.45,
}

local VFXManager = {}
VFXManager._quality = "High" :: QualityLevel
VFXManager._emitterPool = {} :: { ParticleEmitter }
VFXManager._attachmentPool = {} :: { Attachment }
VFXManager._partPool = {} :: { BasePart }
VFXManager._activeHandles = {} :: { VFXHandle }

local function getPoolFolder(): Folder
    local folder = workspace:FindFirstChild("_VFXPoolFolder") :: Folder?
    if not folder then
        folder = Instance.new("Folder")
        folder.Name = "_VFXPoolFolder"
        folder.Parent = workspace
    end
    return folder
end

function VFXManager:SetQuality(level: QualityLevel)
    if QUALITY_MULTIPLIERS[level] then
        self._quality = level
    end
end

function VFXManager:GetQuality(): QualityLevel
    return self._quality
end

function VFXManager:RegisterTextureAssets(map: { [string]: string })
    for k, assetId in pairs(map) do
        VFXCatalog.TextureAssets[k] = assetId
    end
end

function VFXManager:RegisterMeshAssets(map: { [string]: string })
    for k, assetId in pairs(map) do
        VFXCatalog.MeshAssets[k] = assetId
    end
end

local function borrowEmitter(): ParticleEmitter
    local em = table.remove(VFXManager._emitterPool)
    if em then
        return em
    end
    return Instance.new("ParticleEmitter")
end

local function returnEmitter(em: ParticleEmitter)
    em.Enabled = false
    em.Parent = nil
    if #VFXManager._emitterPool < 250 then
        table.insert(VFXManager._emitterPool, em)
    else
        em:Destroy()
    end
end

local function borrowAttachment(): Attachment
    local att = table.remove(VFXManager._attachmentPool)
    if att then
        return att
    end
    return Instance.new("Attachment")
end

local function returnAttachment(att: Attachment)
    att.Parent = nil
    att.Position = Vector3.zero
    if #VFXManager._attachmentPool < 200 then
        table.insert(VFXManager._attachmentPool, att)
    else
        att:Destroy()
    end
end

local function borrowAnchorPart(cf: CFrame): BasePart
    local part = table.remove(VFXManager._partPool)
    if not part then
        part = Instance.new("Part")
        part.Anchored = true
        part.CanCollide = false
        part.CanQuery = false
        part.CanTouch = false
        part.Transparency = 1
        part.Size = Vector3.one
    end
    part.CFrame = cf
    part.Parent = getPoolFolder()
    return part
end

local function returnAnchorPart(part: BasePart)
    part.Parent = nil
    if #VFXManager._partPool < 100 then
        table.insert(VFXManager._partPool, part)
    else
        part:Destroy()
    end
end

local function resolveTargetAndCFrame(target: any): (Instance?, CFrame)
    if typeof(target) == "CFrame" then
        return nil, target
    elseif typeof(target) == "Vector3" then
        return nil, CFrame.new(target)
    elseif typeof(target) == "Instance" then
        if target:IsA("Attachment") then
            return target, target.WorldCFrame
        elseif target:IsA("BasePart") then
            return target, target.CFrame
        elseif target:IsA("Model") then
            local primary = target.PrimaryPart or target:FindFirstChildWhichIsA("BasePart")
            if primary then
                return primary, primary.CFrame
            end
        end
    end
    return nil, CFrame.identity
end

function VFXManager:Play(effectId: string, target: any, options: PlayOptions?): VFXHandle?
    if RunService:IsServer() then
        warn("[VFXManager] Play called on server; broadcast via RemoteEvent to clients instead.")
        return nil
    end

    local def = VFXCatalog.Resolve(effectId)
    if not def then
        warn("[VFXManager] Unknown effect ID:", effectId)
        return nil
    end

    local opts = options or {}
    local parentInst, targetCF = resolveTargetAndCFrame(target)

    -- Distance-based LOD & culling
    local cam = workspace.CurrentCamera
    local distMult = 1.0
    if cam then
        local dist = (cam.CFrame.Position - targetCF.Position).Magnitude
        if dist > def.MaxDistanceStuds then
            return nil
        elseif dist > def.MaxDistanceStuds * 0.6 then
            distMult = 0.5
        end
    end

    local qMult = (QUALITY_MULTIPLIERS[self._quality] or 1.0) * distMult
    local scale = opts.Scale or 1.0

    local anchorPart: BasePart? = nil
    local hostParent: Instance
    if parentInst and parentInst:IsA("Attachment") then
        hostParent = parentInst
    elseif parentInst and parentInst:IsA("BasePart") then
        hostParent = parentInst
    else
        anchorPart = borrowAnchorPart(targetCF)
        hostParent = anchorPart
    end

    local primaryAtt = borrowAttachment()
    primaryAtt.Name = def.AttachmentName
    primaryAtt.Parent = if hostParent:IsA("Attachment") then hostParent.Parent else hostParent

    local handle: VFXHandle = {
        Id = def.Id,
        AnchorPart = anchorPart,
        Attachments = { primaryAtt },
        Emitters = {},
        Lights = {},
        Beams = {},
        Trails = {},
        Stopped = false,
    }

    local maxLife = 0.5
    for _, layer in ipairs(def.Layers) do
        local em = borrowEmitter()
        em.Name = layer.Name
        local texAsset = VFXCatalog.TextureAssets[layer.TextureRef]
        if texAsset and texAsset ~= "rbxassetid://0" then
            em.Texture = texAsset
        end
        local c0 = opts.ColorOverride or layer.ColorStart
        local c1 = opts.ColorOverride or layer.ColorEnd
        em.Color = ColorSequence.new(c0, c1)
        em.Size = NumberSequence.new({
            NumberSequenceKeypoint.new(0, layer.SizeStart * scale),
            NumberSequenceKeypoint.new(1, layer.SizeEnd * scale),
        })
        em.Transparency = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0.05),
            NumberSequenceKeypoint.new(0.75, 0.35),
            NumberSequenceKeypoint.new(1, 1.0),
        })
        em.Lifetime = layer.Lifetime
        em.Speed = NumberRange.new(layer.Speed.Min * scale, layer.Speed.Max * scale)
        em.LightEmission = layer.LightEmission
        em.Drag = layer.Drag
        em.Acceleration = Vector3.new(0, layer.GravityY, 0)
        em.RotSpeed = NumberRange.new(-layer.RotSpeed, layer.RotSpeed)
        em.SpreadAngle = Vector2.new(180, 180)
        em.Rate = if layer.Rate > 0 then math.max(1, math.round(layer.Rate * qMult)) else 0
        em.Parent = primaryAtt
        em.Enabled = layer.Rate > 0

        if layer.Burst > 0 then
            em:Emit(math.max(1, math.round(layer.Burst * qMult)))
        end
        if layer.Lifetime.Max > maxLife then
            maxLife = layer.Lifetime.Max
        end
        table.insert(handle.Emitters, em)
    end

    -- Optional PointLight
    if def.Light and self._quality ~= "Low" then
        local light = Instance.new("PointLight")
        light.Color = opts.ColorOverride or def.PrimaryColor
        light.Range = def.Light.Range * scale
        light.Brightness = def.Light.Brightness
        light.Parent = primaryAtt
        table.insert(handle.Lights, light)
        if not def.Looped then
            TweenService:Create(light, TweenInfo.new(math.max(0.25, def.Duration)), { Brightness = 0 }):Play()
        end
    end

    -- Optional Beam or Trail between Primary & Top attachments
    if (def.Beam or def.Trail) and def.SecondaryAttachmentName then
        local topAtt = borrowAttachment()
        topAtt.Name = def.SecondaryAttachmentName
        topAtt.Position = Vector3.new(0, 4 * scale, 0)
        topAtt.Parent = primaryAtt.Parent
        table.insert(handle.Attachments, topAtt)

        if def.Beam then
            local beam = Instance.new("Beam")
            beam.Attachment0 = primaryAtt
            beam.Attachment1 = topAtt
            beam.Width0 = def.Beam.Width0 * scale
            beam.Width1 = def.Beam.Width1 * scale
            beam.Color = ColorSequence.new(opts.ColorOverride or def.PrimaryColor, def.AccentColor)
            beam.LightEmission = 1
            beam.TextureSpeed = def.Beam.TextureSpeed
            local bTex = VFXCatalog.TextureAssets[def.Beam.TextureRef]
            if bTex and bTex ~= "rbxassetid://0" then
                beam.Texture = bTex
            end
            beam.Parent = primaryAtt
            table.insert(handle.Beams, beam)
        end

        if def.Trail then
            local trail = Instance.new("Trail")
            trail.Attachment0 = primaryAtt
            trail.Attachment1 = topAtt
            trail.Lifetime = def.Trail.Lifetime
            trail.Color = ColorSequence.new(opts.ColorOverride or def.AccentColor, def.PrimaryColor)
            trail.LightEmission = 1
            local tTex = VFXCatalog.TextureAssets[def.Trail.TextureRef]
            if tTex and tTex ~= "rbxassetid://0" then
                trail.Texture = tTex
            end
            trail.Parent = primaryAtt
            table.insert(handle.Trails, trail)
        end
    end

    table.insert(self._activeHandles, handle)

    local autoCleanup = if opts.AutoCleanup ~= nil then opts.AutoCleanup else (not def.Looped)
    if autoCleanup then
        local dur = opts.Duration or math.max(0.2, def.Duration)
        task.delay(dur, function()
            if not handle.Stopped then
                for _, em in ipairs(handle.Emitters) do
                    em.Enabled = false
                end
                task.delay(maxLife + 0.1, function()
                    self:Stop(handle)
                end)
            end
        end)
    end

    return handle
end

function VFXManager:Stop(handle: VFXHandle?)
    if not handle or handle.Stopped then
        return
    end
    handle.Stopped = true

    for _, em in ipairs(handle.Emitters) do
        returnEmitter(em)
    end
    for _, l in ipairs(handle.Lights) do
        l:Destroy()
    end
    for _, b in ipairs(handle.Beams) do
        b:Destroy()
    end
    for _, t in ipairs(handle.Trails) do
        t:Destroy()
    end
    for _, att in ipairs(handle.Attachments) do
        returnAttachment(att)
    end
    if handle.AnchorPart then
        returnAnchorPart(handle.AnchorPart)
    end

    local idx = table.find(self._activeHandles, handle)
    if idx then
        table.remove(self._activeHandles, idx)
    end
end

function VFXManager:CleanupAll()
    local copy = table.clone(self._activeHandles)
    for _, h in ipairs(copy) do
        self:Stop(h)
    end
end

return VFXManager
"""
    with open(os.path.join(roblox_dir, "VFXManager.luau"), "w", encoding="utf-8") as f:
        f.write(vfx_manager)

    # 3. Category helper modules
    category_modules = {
        "EggHatchVFX.luau": """--!strict
local VFXManager = require(script.Parent.VFXManager)
local EggHatchVFX = {}

function EggHatchVFX.PlayIdleAura(eggTarget: any, tierId: string?)
    return VFXManager:Play(tierId or "Egg_Floating_Aura", eggTarget)
end

function EggHatchVFX.PlayCrack(eggTarget: any, elementType: string?)
    local map = {
        Lightning = "Egg_Lightning_Cracks",
        Fire = "Egg_Fire_Cracks",
        Ice = "Egg_Ice_Cracks",
        Cosmic = "Egg_Cosmic_Cracks",
        Glowing = "Egg_Glowing_Cracks",
        Progressive = "Egg_Progressive_Cracks",
    }
    return VFXManager:Play(map[elementType or ""] or "Egg_First_Crack", eggTarget)
end

function EggHatchVFX.PlayHatchSequence(eggTarget: any, rarityName: string?)
    VFXManager:Play("Egg_Shell_Explosion", eggTarget)
    local rarityMap = {
        Rare = "Rarity_Rare_Reveal",
        Epic = "Rarity_Epic_Reveal",
        Legendary = "Rarity_Legendary_Reveal",
        Mythic = "Rarity_Mythic_Reveal",
        Divine = "Rarity_Divine_Reveal",
        Celestial = "Rarity_Celestial_Reveal",
        Ancient = "Rarity_Ancient_Reveal",
        Secret = "Rarity_Secret_Reveal",
    }
    return VFXManager:Play(rarityMap[rarityName or ""] or "Egg_Golden_Hatch_Flash", eggTarget)
end

return EggHatchVFX
""",
        "MonsterMovementVFX.luau": """--!strict
local VFXManager = require(script.Parent.VFXManager)
local MonsterMovementVFX = {}

function MonsterMovementVFX.PlaySpawn(monsterModel: Model)
    return VFXManager:Play("Monster_Spawn", monsterModel)
end

function MonsterMovementVFX.PlayWalkStep(footPart: BasePart, heavy: boolean?)
    return VFXManager:Play(if heavy then "Monster_Heavy_Walking_Impact" else "Monster_Walking_Dust", footPart)
end

function MonsterMovementVFX.AttachRunTrail(monsterModel: Model)
    return VFXManager:Play("Monster_Running_Energy_Trail", monsterModel)
end

function MonsterMovementVFX.PlayDash(monsterModel: Model)
    return VFXManager:Play("Monster_Dash", monsterModel)
end

function MonsterMovementVFX.PlayRoar(monsterModel: Model)
    return VFXManager:Play("Monster_Roar_Energy_Wave", monsterModel)
end

return MonsterMovementVFX
""",
        "RarityVFX.luau": """--!strict
local VFXManager = require(script.Parent.VFXManager)
local RarityVFX = {}

RarityVFX.TierMap = {
    Common = "Rarity_Common",
    Uncommon = "Rarity_Uncommon",
    Rare = "Rarity_Rare",
    Epic = "Rarity_Epic",
    Legendary = "Rarity_Legendary",
    Mythic = "Rarity_Mythic",
    Divine = "Rarity_Divine",
    Celestial = "Rarity_Celestial",
    Ancient = "Rarity_Ancient",
    Secret = "Rarity_Secret",
}

RarityVFX.RevealMap = {
    Rare = "Rarity_Rare_Reveal",
    Epic = "Rarity_Epic_Reveal",
    Legendary = "Rarity_Legendary_Reveal",
    Mythic = "Rarity_Mythic_Reveal",
    Divine = "Rarity_Divine_Reveal",
    Celestial = "Rarity_Celestial_Reveal",
    Ancient = "Rarity_Ancient_Reveal",
    Secret = "Rarity_Secret_Reveal",
    UltraRare = "Rarity_Ultra_Rare_Discovery",
    FirstEver = "Rarity_First_Ever_Discovery",
}

function RarityVFX.AttachTierAura(target: any, rarity: string)
    return VFXManager:Play(RarityVFX.TierMap[rarity] or "Rarity_Common", target)
end

function RarityVFX.PlayReveal(target: any, rarity: string)
    return VFXManager:Play(RarityVFX.RevealMap[rarity] or "Rarity_Rare_Reveal", target)
end

return RarityVFX
""",
        "CombatVFX.luau": """--!strict
local VFXManager = require(script.Parent.VFXManager)
local CombatVFX = {}

function CombatVFX.PlayImpact(target: any, impactType: string?)
    local map = {
        Punch = "Combat_Punch_Impact",
        Claw = "Combat_Claw_Impact",
        Heavy = "Combat_Heavy_Impact",
        Energy = "Combat_Energy_Punch",
        Critical = "Combat_Critical_Hit",
        Block = "Combat_Block_Impact",
        Stun = "Combat_Stun_Impact",
        Knockback = "Combat_Knockback_Impact",
    }
    return VFXManager:Play(map[impactType or ""] or "Combat_Punch_Impact", target)
end

function CombatVFX.PlaySlash(target: any, circular: boolean?)
    return VFXManager:Play(if circular then "Combat_Circular_Slash" else "Combat_Sword_Slash", target)
end

function CombatVFX.PlayBeam(target: any, lightning: boolean?)
    return VFXManager:Play(if lightning then "Combat_Lightning_Beam" else "Combat_Energy_Beam", target)
end

function CombatVFX.PlayUltimate(target: any)
    return VFXManager:Play("Combat_Ultimate_Ability", target)
end

return CombatVFX
""",
        "RewardVFX.luau": """--!strict
local VFXManager = require(script.Parent.VFXManager)
local RewardVFX = {}

function RewardVFX.PlayPickup(target: any, currency: string?)
    if currency == "Gems" then
        return VFXManager:Play("Reward_Gem_Collection", target)
    end
    return VFXManager:Play("Reward_Coin_Collection", target)
end

function RewardVFX.PlayLevelUp(target: any)
    return VFXManager:Play("Reward_Level_Up", target)
end

function RewardVFX.PlayRebirth(target: any)
    VFXManager:Play("Reward_Rebirth_Activation", target)
    return VFXManager:Play("Reward_Rebirth_Celebration", target)
end

function RewardVFX.PlayUnlock(target: any, isMonster: boolean?)
    return VFXManager:Play(if isMonster then "Reward_New_Monster_Unlocked" else "Reward_Item_Unlock", target)
end

return RewardVFX
""",
        "ElementalAndWorldVFX.luau": """--!strict
local VFXManager = require(script.Parent.VFXManager)
local ElementalAndWorldVFX = {}

function ElementalAndWorldVFX.PlayElement(effectId: string, target: any)
    return VFXManager:Play(effectId, target)
end

function ElementalAndWorldVFX.AttachEnvironment(effectId: string, zoneAnchor: BasePart)
    return VFXManager:Play(effectId, zoneAnchor)
end

function ElementalAndWorldVFX.PlaySpecialEvent(effectId: string, target: any)
    return VFXManager:Play(effectId, target)
end

return ElementalAndWorldVFX
""",
    }
    for fname, content in category_modules.items():
        with open(os.path.join(roblox_dir, fname), "w", encoding="utf-8") as f:
            f.write(content)

    guide = """# Roblox VFX Integration, Performance & Multiplayer Security Guide

## 1. Installing in Roblox Studio
1. Upload the `24` particle sprites from `roblox-vfx/textures/` via **Asset Manager → Images** and populate `VFXCatalog.TextureAssets` (or call `VFXManager:RegisterTextureAssets(map)`).
2. Optionally import the `24` custom 3D VFX meshes from `roblox-vfx/meshes/*.glb` via **Asset Manager → Meshes** and populate `VFXCatalog.MeshAssets`.
3. Place all `.luau` modules from `roblox-vfx/roblox/` into `ReplicatedStorage.VFX`.

## 2. Calling Effects From Client Scripts
```lua
local VFXManager = require(game.ReplicatedStorage.VFX.VFXManager)

VFXManager:SetQuality("High") -- "Low" | "Medium" | "High" | "Ultra"
VFXManager:Play("Egg_Legendary_Hatch", workspace.ActiveEgg)
VFXManager:Play("Monster_Run_Dust", monster.PrimaryPart)
VFXManager:Play("Element_Fire_Explosion", hitCFrame)
```

## 3. Multiplayer Architecture & Security
- **Server Authority:** Gameplay rewards, egg rolls, and combat damage MUST be validated on the server.
- **Client Rendering:** Server broadcasts lightweight string IDs (`RemoteEvent:FireAllClients("PlayVFX", "Rarity_Mythic_Reveal", target)`); clients execute `VFXManager:Play(...)` locally.
- **Never** trust a client `RemoteEvent` requesting VFX to grant coins, eggs, or damage.

## 4. Compatibility Notice
These Luau modules and asset definitions were validated in Python/Blender (`vfx_validation.py`). Live execution in Roblox Studio has not been tested automatically and should be verified in Studio after uploading texture/mesh asset IDs.
"""
    with open(os.path.join(roblox_dir, "RobloxVFXGuide.md"), "w", encoding="utf-8") as f:
        f.write(guide)
