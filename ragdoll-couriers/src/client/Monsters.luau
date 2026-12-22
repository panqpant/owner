-- The dragon, the UFO, the goose and the meteors: building one from its Blender parts and posing it, and the bits every
-- attack shares (the warning ring, the bang, the knock). Drawn on this client only. Used by Hunts.client and Goose.client.

local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local Specs = require(ReplicatedStorage.Shared:WaitForChild("MonsterSpecs")) :: any
local player = game:GetService("Players").LocalPlayer

local Monsters = {}

local folder = Instance.new("Folder")
folder.Name = "Monsters"
folder.Parent = workspace

export type Rig = {
	kind: string,
	scale: number,
	parts: { [string]: BasePart },
	place: (Rig, CFrame, { [string]: CFrame }?) -> (), -- at the feet; turns are about each part's joint
	destroy: (Rig) -> (),
}

-- Studio turns every imported FBX 180 degrees: without this each part sits in its place but faces the tail.
local TURN = CFrame.Angles(0, math.pi, 0)

local function place(rig: Rig, at: CFrame, turns: { [string]: CFrame }?)
	local spec = Specs[rig.kind]
	for name, p in rig.parts do
		local joint, centre = spec[name].joint * rig.scale, spec[name].centre * rig.scale
		p.CFrame = at
			* CFrame.new(joint)
			* (turns and turns[name] or CFrame.identity)
			* CFrame.new(centre - joint)
			* TURN
	end
end

function Monsters.new(kind: string, scale: number): Rig?
	local models = ReplicatedStorage:FindFirstChild("Monsters")
	if not models then
		return nil
	end
	local parts = {}
	for name in Specs[kind] do
		local p = (models :: any)[kind .. "_" .. name]:Clone()
		p.Size *= scale
		p.Parent = folder
		parts[name] = p
	end
	return {
		kind = kind,
		scale = scale,
		parts = parts,
		place = place,
		destroy = function(rig)
			for _, p in rig.parts do
				p:Destroy()
			end
		end,
	}
end

function Monsters.part(props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	for k, v in props do
		(p :: any)[k] = v
	end
	p.Parent = folder
	return p
end

-- A sound from a place in the world (Config.Sounds).
function Monsters.sound(name: string, at: Vector3, speed: number?, volume: number?)
	if player:GetAttribute("Sfx") == false then
		return
	end
	local def = Config.Sounds[name]
	local p = Monsters.part({ Size = Vector3.one, Transparency = 1, Position = at })
	local s = Instance.new("Sound")
	s.SoundId = "rbxassetid://" .. def.ids[math.random(#def.ids)]
	s.Volume = (volume or 0.7) * def.gain * Config.SfxVolume
	s.PlaybackSpeed = (speed or 1) * (1 + (math.random() * 2 - 1) * (def.spread or 0))
	s.RollOffMinDistance, s.RollOffMaxDistance = 45, 700
	s.Parent = p
	s:Play()
	Debris:AddItem(p, 7)
end

-- The ground under a point: the road or the grass, not the roof of a car.
local down = RaycastParams.new()
down.FilterType = Enum.RaycastFilterType.Include
function Monsters.ground(at: Vector3): Vector3
	local world = workspace:FindFirstChild("World")
	local list: { Instance } = { workspace.Terrain }
	for _, name in { "Roads", "Plazas" } do
		local f = world and world:FindFirstChild(name)
		if f then
			table.insert(list, f)
		end
	end
	down.FilterDescendantsInstances = list
	local hit = workspace:Raycast(at + Vector3.yAxis * 25, -Vector3.yAxis * 90, down)
	return if hit then hit.Position else at - Vector3.yAxis * 2.5
end

local FLAT = CFrame.Angles(0, 0, math.rad(90))

-- The red ring: fills up over `seconds`, then `land` runs. Get out of it.
function Monsters.warn(at: Vector3, radius: number, seconds: number, colour: Color3, land: () -> ())
	local rim = Monsters.part({
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.3, radius * 2, radius * 2),
		CFrame = CFrame.new(at + Vector3.yAxis * 0.35) * FLAT,
		Color = colour,
		Material = Enum.Material.Neon,
		Transparency = 0.6,
	})
	local fill = Monsters.part({
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.3, 1, 1),
		CFrame = CFrame.new(at + Vector3.yAxis * 0.5) * FLAT,
		Color = colour,
		Material = Enum.Material.Neon,
		Transparency = 0.15,
	})
	TweenService:Create(fill, TweenInfo.new(seconds, Enum.EasingStyle.Linear), {
		Size = Vector3.new(0.3, radius * 2, radius * 2),
	}):Play()
	task.delay(seconds, function()
		rim:Destroy()
		fill:Destroy()
		land()
	end)
end

local function sequence(a: number, b: number): NumberSequence
	return NumberSequence.new({ NumberSequenceKeypoint.new(0, a), NumberSequenceKeypoint.new(1, b) })
end

-- A puff of `texture` ("smoke", "fire" or "sparkles") flying out from a point.
function Monsters.puff(at: Vector3, texture: string, colour: Color3, size: number, count: number, speed: number)
	local p = Monsters.part({ Size = Vector3.one * math.max(1, size * 0.3), Transparency = 1, Position = at })
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	e.Texture = `rbxasset://textures/particles/{texture}_main.dds`
	e.Color = ColorSequence.new(colour)
	e.LightEmission = if texture == "smoke" then 0 else 0.7
	e.Size = if texture == "smoke" then sequence(size * 0.5, size) else sequence(size, 0)
	e.Transparency = sequence(0.1, 1)
	e.Lifetime = NumberRange.new(0.5, 1.1)
	e.Speed = NumberRange.new(speed * 0.5, speed)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Drag = 3
	e.Rotation = NumberRange.new(0, 360)
	e.Parent = p
	e:Emit(count)
	Debris:AddItem(p, 1.8)
end

function Monsters.bang(at: Vector3, radius: number)
	Monsters.puff(at, "fire", Color3.fromRGB(255, 150, 50), radius * 0.8, 16, radius * 2.4)
	Monsters.puff(at, "smoke", Color3.fromRGB(70, 66, 70), radius, 10, radius * 1.6)
	local flash = Monsters.part({
		Shape = Enum.PartType.Ball,
		Size = Vector3.one * radius * 0.6,
		Position = at,
		Color = Color3.fromRGB(255, 220, 120),
		Material = Enum.Material.Neon,
		Transparency = 0.1,
	})
	TweenService:Create(flash, TweenInfo.new(0.22), { Size = Vector3.one * radius * 1.9, Transparency = 1 }):Play()
	Debris:AddItem(flash, 0.3)
	Monsters.sound("boom", at)
end

-- A ring rolling out along the ground from a stomp.
function Monsters.shockwave(at: Vector3, radius: number)
	local ring = Monsters.part({
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(1.6, 6, 6),
		CFrame = CFrame.new(at + Vector3.yAxis * 0.6) * FLAT,
		Color = Color3.fromRGB(255, 236, 200),
		Material = Enum.Material.Neon,
		Transparency = 0.35,
	})
	TweenService:Create(ring, TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = Vector3.new(0.2, radius * 2, radius * 2),
		Transparency = 1,
	}):Play()
	Debris:AddItem(ring, 0.5)
	Monsters.puff(at + Vector3.yAxis, "smoke", Color3.fromRGB(225, 215, 195), radius * 0.35, 14, radius * 1.6)
	Monsters.sound("stomp", at)
end

-- Shoved away from `from`. Kept under Config.CrashDeltaV: it's a scare, and the crash is yours if you hit something.
function Monsters.knock(body: BasePart, from: Vector3, up: number)
	local away = (body.Position - from) * Vector3.new(1, 0, 1)
	away = if away.Magnitude > 0.5 then away.Unit else body.CFrame.RightVector
	body.AssemblyLinearVelocity += away * 12 + Vector3.yAxis * up
end

function Monsters.myBody(): BasePart?
	local vehicles = workspace:FindFirstChild("Vehicles")
	local model = vehicles and vehicles:FindFirstChild(player.Name)
	return model and model:FindFirstChild("Body") :: BasePart?
end

return Monsters
