-- The tuning garage (vault: Plans/Tuning Garage). The server parks your vehicle at the Hub garage's bay and sends
-- "Garage"; this builds a private showroom off the map that only you see: a copy of your vehicle rolls onto the
-- turntable, the door slams, your rider (a ragdoll copy) is flung into the beanbag, and the camera cuts between
-- shots while you pick colours, finishes and performance. Each purchase gets its own beat. Every sequence skips on
-- a tap. Nothing here touches your real vehicle: the server restyles that ("Tune" -> "Tuned").
-- The room is stand-in blocks, dressed with the Blender interior when ReplicatedStorage.GarageAssets has it.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Debris = game:GetService("Debris")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Tuning = require(Shared:WaitForChild("Tuning"))
local Shop = require(Shared:WaitForChild("Shop"))
local Handling = require(Shared:WaitForChild("Handling"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local C = Ui.colour
local make = Ui.make

type Ctx = {
	remote: RemoteEvent,
	player: Player,
	commas: (number) -> string,
	hud: ScreenGui, -- the main HUD, hidden while inside
	getJob: () -> any?,
}

local Garage = {}

-- Roblox's player list and chat sit over the garage's menu and buttons: hidden while inside
local StarterGui = game:GetService("StarterGui")
local function coreGui(on: boolean)
	for _, t in { Enum.CoreGuiType.PlayerList, Enum.CoreGuiType.Chat } do
		pcall(StarterGui.SetCoreGuiEnabled, StarterGui, t, on)
	end
end

local SHOW = CFrame.new(6000, 600, 6000) -- the showroom's floor centre: far off the map, built by this client only
local TABLE_Z = 6 -- turntable centre (showroom space; the door is at -Z)
local DOOR_Z = -35
local SPIN = math.rad(8) -- turntable, per second
local UPGRADES = { "engine", "suspension", "brakes", "padding", "cargo" }
local SHOTS = { paint = "overview", trim = "side", box = "rear", finish = "side", tune = "front" }

local function part(props: { [string]: any }): Part
	props.Anchored = true
	props.TopSurface = Enum.SurfaceType.Smooth
	props.BottomSurface = Enum.SurfaceType.Smooth
	return make("Part", props)
end

-- The room: floor, walls, a roller door, the turntable, the beanbag, lights and the sign.
local function buildRoom(): (Model, BasePart, BasePart, BasePart)
	local room = make("Model", { Name = "TuningGarage" })
	local at = function(x, y, z)
		return SHOW * CFrame.new(x, y, z)
	end
	local dark, wall = Color3.fromRGB(52, 56, 66), Color3.fromRGB(196, 186, 168)
	part({
		Name = "Floor",
		Size = Vector3.new(74, 1, 74),
		CFrame = at(0, -0.5, 0),
		Color = dark,
		Material = Enum.Material.Concrete,
		Parent = room,
	})
	part({ Name = "Ceiling", Size = Vector3.new(74, 1, 74), CFrame = at(0, 26.5, 0), Color = dark, Parent = room })
	part({ Name = "Back", Size = Vector3.new(74, 26, 1), CFrame = at(0, 13, 37), Color = wall, Parent = room })
	for sx = -1, 1, 2 do
		part({ Name = "Side", Size = Vector3.new(1, 26, 74), CFrame = at(sx * 37, 13, 0), Color = wall, Parent = room })
		part({
			Name = "Front",
			Size = Vector3.new(24, 26, 1),
			CFrame = at(sx * 25, 13, DOOR_Z),
			Color = wall,
			Parent = room,
		})
		-- hazard posts either side of the door
		part({
			Name = "Post",
			Size = Vector3.new(1.4, 18, 1.4),
			CFrame = at(sx * 13.6, 9, DOOR_Z - 0.4),
			Color = C.gold,
			Parent = room,
		})
	end
	part({ Name = "Lintel", Size = Vector3.new(26, 8, 1), CFrame = at(0, 22, DOOR_Z), Color = wall, Parent = room })
	local door = part({
		Name = "Door",
		Size = Vector3.new(26, 18, 0.6),
		CFrame = at(0, 9 + 18, DOOR_Z), -- rolled up (open)
		Color = Color3.fromRGB(255, 154, 46),
		Material = Enum.Material.CorrodedMetal,
		Parent = room,
	})
	-- the turntable: a hazard ring round a metal disc that turns with the vehicle
	part({
		Name = "Ring",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.5, 30, 30),
		CFrame = at(0, 0.25, TABLE_Z) * CFrame.Angles(0, 0, math.pi / 2),
		Color = C.gold,
		Parent = room,
	})
	local turntable = part({
		Name = "Turntable",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.8, 27, 27),
		CFrame = at(0, 0.4, TABLE_Z) * CFrame.Angles(0, 0, math.pi / 2),
		Color = Color3.fromRGB(120, 126, 140),
		Material = Enum.Material.DiamondPlate,
		Parent = room,
	})
	local beanbag = part({
		Name = "Beanbag",
		Shape = Enum.PartType.Ball,
		Size = Vector3.new(8, 8, 8),
		CFrame = at(-27, 2.2, 26),
		Color = Color3.fromRGB(139, 92, 246),
		Material = Enum.Material.Fabric,
		Parent = room,
	})
	-- the tool wall and a sign, so it reads as a workshop
	part({
		Name = "Pegboard",
		Size = Vector3.new(0.4, 10, 30),
		CFrame = at(36.4, 9, 6),
		Color = C.orange,
		Parent = room,
	})
	for k = 0, 5 do
		part({
			Name = "Tool",
			Size = Vector3.new(0.6, 0.6 + (k % 3) * 0.8, 2.4),
			CFrame = at(36, 7 + (k % 2) * 4, -6 + k * 4.8) * CFrame.Angles(math.rad(-20 + k * 9), 0, 0),
			Color = dark,
			Material = Enum.Material.Metal,
			Parent = room,
		})
	end
	local sign =
		part({ Name = "Sign", Size = Vector3.new(34, 6, 0.6), CFrame = at(0, 19, 36.4), Color = C.ink, Parent = room })
	make("SurfaceGui", { Face = Enum.NormalId.Front, PixelsPerStud = 30, Parent = sign }, {
		Ui.text({
			Size = UDim2.fromScale(1, 1),
			Text = string.upper(Config.Tuning.name),
			TextColor3 = C.gold,
			Stroke = 6,
		}),
	})
	-- lights: a big warm one over the table, cooler fill from the strips
	for x = -20, 20, 20 do
		local strip = part({
			Name = "Strip",
			Size = Vector3.new(2, 0.4, 40),
			CFrame = at(x, 25.8, 4),
			Color = Color3.fromRGB(255, 250, 235),
			Material = Enum.Material.Neon,
			Parent = room,
		})
		make("SurfaceLight", { Face = Enum.NormalId.Bottom, Range = 28, Brightness = 0.8, Angle = 110, Parent = strip })
	end
	local key = part({
		Name = "Key",
		Size = Vector3.new(1, 1, 1),
		CFrame = at(8, 20, TABLE_Z - 8),
		Transparency = 1,
		Parent = room,
	})
	make(
		"PointLight",
		{ Range = 40, Brightness = 0.9, Color = Color3.fromRGB(255, 236, 205), Shadows = true, Parent = key }
	)
	for _, p in room:GetDescendants() do
		if p:IsA("BasePart") then
			p.CanTouch = false
		end
	end
	-- the Blender interior (art/assets/workshop.py, filed into ReplicatedStorage.GarageAssets by AssetImporter):
	-- the blocks above stay as invisible colliders, and the door, table and beanbag carry their art on welds
	local assets = ReplicatedStorage:FindFirstChild("GarageAssets")
	if assets and assets:FindFirstChild("Garage_Room") then
		-- by bounding box: centred over (x, z), its bottom at y (showroom space)
		local function place(name: string, x: number, y: number, z: number, carrier: BasePart?)
			local src = assets:FindFirstChild(name)
			if not src then
				return
			end
			local m = src:Clone() :: Model
			local box, size = m:GetBoundingBox()
			m:PivotTo(at(x, y + size.Y / 2, z) * box:ToObjectSpace(m:GetPivot()))
			for _, p in m:GetDescendants() do
				if p:IsA("BasePart") then
					p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
					p.Anchored = carrier == nil
					if carrier then
						p.Massless = true
						make("WeldConstraint", { Part0 = carrier, Part1 = p, Parent = p })
					end
				end
			end
			m.Parent = room
		end
		place("Garage_Room", 0, -1, 1)
		place("Garage_Door", 0, door.Position.Y - SHOW.Position.Y - 9, DOOR_Z, door)
		place("Garage_Turntable", 0, 0, TABLE_Z, turntable)
		place("Garage_Beanbag", -27, 0, 26, beanbag)
		local hide =
			{ Floor = true, Ceiling = true, Back = true, Side = true, Front = true, Post = true, Lintel = true }
		hide.Ring, hide.Pegboard, hide.Tool = true, true, true
		for _, p in room:GetChildren() do
			if p:IsA("BasePart") and (hide[p.Name] or p == door or p == turntable or p == beanbag) then
				p.Transparency = 1
			end
		end
	end
	room.Parent = workspace
	return room, door, turntable, beanbag
end

-- A looks-only copy of the real vehicle: no joints, no seat, everything anchored and ghosted for physics.
local function copyVehicle(real: Model): (Model, CFrame)
	local realBody = real.PrimaryPart :: BasePart
	local seat = real:FindFirstChild("Seat") :: BasePart?
	local seatOffset = if seat then realBody.CFrame:ToObjectSpace(seat.CFrame) else CFrame.new(0, 2, 0)
	local m = real:Clone()
	for _, d in m:GetDescendants() do
		if d:IsA("Seat") or d:IsA("Constraint") or d:IsA("JointInstance") or d:IsA("WeldConstraint") then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored, d.CanCollide, d.CanQuery, d.CanTouch = true, false, false, false
		end
	end
	return m, seatOffset
end

function Garage.new(ctx: Ctx)
	local remote, player, commas = ctx.remote, ctx.player, ctx.commas
	local camera = workspace.CurrentCamera

	local open = false
	local data: any = nil -- the server's latest garageData
	local tab, zone = "paint", "primary"
	local preview: any = nil -- the look shown on the copy (a finish you're trying on isn't saved)
	local room: Model?, door: BasePart?, turntable: BasePart?, beanbag: BasePart?
	local copy: Model?
	local seatOffset = CFrame.new()
	local rider: Model?
	local gui: ScreenGui?, panel: Frame?, coinsLabel: TextLabel?
	local skip = false
	local spinning = false
	local camBase = Instance.new("CFrameValue")
	local shakeLeft, shakePower = 0, 0
	local fadeFrame: Frame?

	-- the camera: we tween camBase; the render step adds shake on top, so tweens and shakes don't fight
	local function shake(seconds: number, power: number)
		shakeLeft, shakePower = seconds, power
	end
	RunService:BindToRenderStep("TuningGarage", Enum.RenderPriority.Camera.Value + 10, function(dt)
		if not open then
			return
		end
		local cf = camBase.Value
		if shakeLeft > 0 and player:GetAttribute("Motion") ~= false then
			shakeLeft -= dt
			local r = Random.new()
			cf *= CFrame.new(r:NextNumber(-1, 1) * shakePower * 0.3, r:NextNumber(-1, 1) * shakePower * 0.3, 0) * CFrame.Angles(
				r:NextNumber(-1, 1) * shakePower * 0.02,
				r:NextNumber(-1, 1) * shakePower * 0.02,
				0
			)
		end
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = cf
		if spinning and copy and turntable then
			local axis = (SHOW * CFrame.new(0, 0, TABLE_Z)).Position
			local turn = CFrame.new(axis) * CFrame.Angles(0, SPIN * dt, 0) * CFrame.new(-axis)
			copy:PivotTo(turn * copy:GetPivot())
			turntable.CFrame = turn * turntable.CFrame
		end
	end)

	local function centre(): Vector3
		local h = if copy then copy:GetExtentsSize().Y / 2 else 3
		return (SHOW * CFrame.new(0, 0.8 + h, TABLE_Z)).Position
	end
	local function reach(): number
		local size = if copy then copy:GetExtentsSize() else Vector3.new(6, 6, 6)
		return math.max(size.X, size.Z, size.Y) * 0.9 + 9
	end
	local function shotCFrame(name: string): CFrame
		local c, d = centre(), reach()
		local function from(x: number, y: number, z: number, look: Vector3?): CFrame
			return CFrame.lookAt((SHOW * CFrame.new(0, 0, TABLE_Z)).Position + Vector3.new(x, y, z), look or c)
		end
		if name == "inside" then -- low, by the table, looking out at the door
			return CFrame.lookAt(
				(SHOW * CFrame.new(14, 3, TABLE_Z + 6)).Position,
				(SHOW * CFrame.new(0, 6, DOOR_Z)).Position
			)
		elseif name == "beanbag" and beanbag then
			return CFrame.lookAt((SHOW * CFrame.new(-10, 9, 10)).Position, beanbag.Position)
		elseif name == "side" then
			return from(d * 1.05, d * 0.25, -d * 0.1)
		elseif name == "rear" then
			return from(-d * 0.55, d * 0.65, d * 0.9)
		elseif name == "front" then
			return from(d * 0.35, 2, -d * 0.95)
		end
		return from(d * 0.75, d * 0.5, -d * 0.85) -- overview: three-quarter front, high
	end
	local function cut(name: string)
		camBase.Value = shotCFrame(name)
	end
	local function move(name: string, seconds: number?)
		TweenService:Create(
			camBase,
			TweenInfo.new(seconds or 0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
			{ Value = shotCFrame(name) }
		):Play()
	end

	-- waits, but returns at once if the player tapped to skip
	local function pause(seconds: number)
		local untilAt = os.clock() + seconds
		while os.clock() < untilAt and not skip do
			task.wait()
		end
	end
	local function fade(to: number, seconds: number)
		if fadeFrame then
			TweenService:Create(fadeFrame, TweenInfo.new(seconds), { BackgroundTransparency = 1 - to }):Play()
			task.wait(seconds)
		end
	end

	local function tablePivot(): CFrame
		-- the copy's body upright on the table, facing the door; lowered so its lowest point sits on the disc
		local m = copy :: Model
		local body = m.PrimaryPart :: BasePart
		local rel = body.CFrame:ToObjectSpace(m:GetPivot())
		local target = SHOW * CFrame.new(0, 30, TABLE_Z) * rel
		m:PivotTo(target)
		local box, size = m:GetBoundingBox()
		local bottom = box.Position.Y - size.Y / 2
		return target + Vector3.new(0, (SHOW.Position.Y + 0.8) - bottom, 0)
	end

	-- the rider: a ragdoll copy of your character, sat on the copy until it's flung into the beanbag
	local function makeRider(): Model?
		local character = player.Character
		if not character or not copy then
			return nil
		end
		local was = character.Archivable
		character.Archivable = true
		local r = character:Clone()
		character.Archivable = was
		if not r then
			return nil
		end
		for _, d in r:GetDescendants() do
			if d:IsA("LuaSourceContainer") or d:IsA("ForceField") or d:IsA("BillboardGui") then
				d:Destroy()
			elseif d:IsA("BasePart") then
				d.Anchored = true
				d.CanCollide, d.CanTouch, d.CanQuery = false, false, false
			end
		end
		local humanoid = r:FindFirstChildOfClass("Humanoid")
		if humanoid then
			humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
			humanoid.BreakJointsOnDeath, humanoid.RequiresNeck = false, false
			humanoid.EvaluateStateMachine = false
		end
		r:PivotTo((copy.PrimaryPart :: BasePart).CFrame * seatOffset * CFrame.new(0, 2.5, 0))
		r.Parent = room
		return r
	end
	local function flingRider()
		local r, bag = rider, beanbag
		if not r or not bag then
			return
		end
		-- motors to ball joints: a proper floppy ragdoll
		for _, m in r:GetDescendants() do
			if m:IsA("Motor6D") and m.Part0 and m.Part1 then
				local a0 = make("Attachment", { CFrame = m.C0, Parent = m.Part0 })
				local a1 = make("Attachment", { CFrame = m.C1, Parent = m.Part1 })
				make("BallSocketConstraint", {
					Attachment0 = a0,
					Attachment1 = a1,
					LimitsEnabled = true,
					UpperAngle = 55,
					TwistLimitsEnabled = true,
					TwistLowerAngle = -40,
					TwistUpperAngle = 40,
					Parent = m.Part1,
				})
				m.Enabled = false
			end
		end
		-- the root flies a scripted arc into the bag (velocities on a fresh local clone didn't take: tested in
		-- Play), the limbs flop on their ball joints behind it, and it drops into the bag at the end
		local root = r:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not root then
			return
		end
		for _, p in r:GetDescendants() do
			if p:IsA("BasePart") and p ~= root then
				p.Anchored = false
				p.CanCollide = p.Parent == r -- limbs land; accessories don't
			end
		end
		local from = root.CFrame
		local to = bag.Position + Vector3.new(0, 4.5, 0)
		local t = Instance.new("NumberValue")
		t.Changed:Connect(function(k)
			local pos = from.Position:Lerp(to, k) + Vector3.new(0, 14 * 4 * k * (1 - k), 0)
			root.CFrame = CFrame.new(pos) * from.Rotation * CFrame.Angles(k * math.pi * 3, 0, k * math.pi)
		end)
		local fly = TweenService:Create(t, TweenInfo.new(0.95, Enum.EasingStyle.Linear), { Value = 1 })
		fly.Completed:Connect(function()
			if root.Parent then
				root.Anchored = false
			end
		end)
		fly:Play()
		Audio.play("crash", 1.3, 0.5)
	end

	-- paint splats on the floor round the table, in the new colour
	local function splats(colour: Color3)
		local r = Random.new()
		for _ = 1, 5 do
			local a, d = r:NextNumber(0, math.pi * 2), r:NextNumber(14, 20)
			local s = r:NextNumber(1.2, 3)
			local p = part({
				Name = "Splat",
				Shape = Enum.PartType.Cylinder,
				Size = Vector3.new(0.06, s, s * r:NextNumber(0.6, 1)),
				CFrame = SHOW
					* CFrame.new(math.cos(a) * d, 0.03, TABLE_Z + math.sin(a) * d)
					* CFrame.Angles(0, 0, math.pi / 2),
				Color = colour,
				CanCollide = false,
				CanQuery = false,
				CanTouch = false,
				Parent = room,
			})
			Debris:AddItem(p, 25)
		end
	end

	-- Beat: the spray arm drops in and blasts the vehicle; the cloud clears to the new look.
	local function sprayBeat(colour: Color3, sparkle: boolean?)
		if not room then
			return
		end
		local c = centre()
		local arm = part({
			Name = "SprayArm",
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(14, 1.4, 1.4),
			CFrame = CFrame.new(c + Vector3.new(0, 24, 0)) * CFrame.Angles(0, 0, math.pi / 2),
			Color = Color3.fromRGB(70, 74, 84),
			Material = Enum.Material.Metal,
			CanCollide = false,
			Parent = room,
		})
		local nozzle = make("Attachment", { CFrame = CFrame.new(-7, 0, 0), Parent = arm })
		local cloud = make("ParticleEmitter", {
			Texture = "rbxasset://textures/particles/smoke_main.dds",
			Color = ColorSequence.new(colour),
			Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 2), NumberSequenceKeypoint.new(1, 9) }),
			Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) }),
			Lifetime = NumberRange.new(0.6, 1.1),
			Speed = NumberRange.new(16, 26),
			SpreadAngle = Vector2.new(70, 70),
			EmissionDirection = Enum.NormalId.Left,
			Rate = 0,
			Parent = nozzle,
		})
		TweenService
			:Create(arm, TweenInfo.new(0.2, Enum.EasingStyle.Back), { CFrame = arm.CFrame - Vector3.new(0, 12, 0) })
			:Play()
		task.delay(0.2, function()
			cloud:Emit(70)
			if sparkle then
				local glint = make("ParticleEmitter", {
					Texture = "rbxasset://textures/particles/sparkles_main.dds",
					Lifetime = NumberRange.new(0.8, 1.2),
					Speed = NumberRange.new(4, 10),
					SpreadAngle = Vector2.new(180, 180),
					Rate = 0,
					Parent = nozzle,
				})
				glint:Emit(40)
			end
			Audio.play("hit", 0.6, 0.6)
			shake(0.25, 0.6)
			splats(colour)
		end)
		task.delay(0.9, function()
			TweenService:Create(arm, TweenInfo.new(0.3), { CFrame = arm.CFrame + Vector3.new(0, 14, 0) }):Play()
			Debris:AddItem(arm, 1.5)
		end)
	end

	-- Beat: the engine revs and the whole garage shakes.
	local function revBeat()
		shake(0.9, 1.4)
		Audio.play("boost", 0.8, 0.8)
		local engine = Config.EngineSounds and Config.EngineSounds[data and data.vehicle or ""]
		if engine and player:GetAttribute("Sfx") ~= false then
			local s = make("Sound", {
				SoundId = engine.id,
				Volume = math.min(1, 0.35 * (engine.gain or 1)),
				PlaybackSpeed = 1.7,
				Parent = SoundService,
			})
			s:Play()
			Debris:AddItem(s, 1.2)
		end
		if copy then
			local body = copy.PrimaryPart :: BasePart
			local puff = make("Attachment", { Parent = body, Position = Vector3.new(0, 0, body.Size.Z / 2 + 1) })
			local smoke = make("ParticleEmitter", {
				Texture = "rbxasset://textures/particles/smoke_main.dds",
				Color = ColorSequence.new(Color3.fromRGB(60, 60, 66)),
				Size = NumberSequence.new(1, 6),
				Transparency = NumberSequence.new(0.2, 1),
				Lifetime = NumberRange.new(0.8, 1.4),
				Speed = NumberRange.new(6, 12),
				EmissionDirection = Enum.NormalId.Back,
				Rate = 0,
				Parent = puff,
			})
			smoke:Emit(30)
			Debris:AddItem(puff, 2)
		end
	end

	local function showLook(look: any)
		preview = table.clone(look)
		if copy then
			Tuning.restyle(copy, preview)
		end
	end

	-- the menu ------------------------------------------------------------------------------------------
	local render: () -> ()
	local function hasZone(key: string): boolean
		if key == "primary" then
			return true
		end
		if key == "trim" then
			return copy ~= nil and copy:FindFirstChild("Trim", true) ~= nil
		end
		return copy ~= nil and (copy:FindFirstChild("Box", true) or copy:FindFirstChild("TrailerBox", true)) ~= nil
	end
	local function colours(): { { name: string, hex: string, level: number } }
		local list = table.clone(Config.Paints)
		for _, hex in data.seasonPaints or {} do
			table.insert(list, { name = "Season", hex = hex, level = 1 })
		end
		return list
	end
	local function profileLike(): any
		return {
			level = data.level,
			coins = data.coins,
			owned = data.owned,
			seasonPaints = data.seasonPaints,
			upgrades = data.upgrades,
		}
	end

	render = function()
		if not panel then
			return
		end
		for _, child in panel:GetChildren() do
			if child:IsA("GuiObject") then
				child:Destroy()
			end
		end
		if coinsLabel then
			coinsLabel.Text = commas(data.coins)
		end
		local tabs = Ui.row(panel, UDim2.fromOffset(392, 50), UDim2.fromOffset(14, 12), true)
		for _, t in { { "paint", "PAINT" }, { "finish", "FINISH" }, { "tune", "TUNE" } } do
			local b = Ui.button(tabs, t[2], if tab == t[1] then C.pink else C.grey, UDim2.fromOffset(124, 48))
			b.Activated:Connect(function()
				if tab ~= t[1] then
					tab = t[1]
					showLook(data.look) -- leaving a finish you were only trying on
					move(if tab == "paint" then SHOTS[zone == "primary" and "paint" or zone] else SHOTS[tab])
					render()
				end
			end)
		end
		local me = profileLike()
		if tab == "paint" then
			local zones = Ui.row(panel, UDim2.fromOffset(392, 46), UDim2.fromOffset(14, 72), true)
			for _, z in Config.Tuning.zones do
				local b = Ui.button(zones, z.label, if zone == z.key then C.blue else C.grey, UDim2.fromOffset(124, 44))
				if not hasZone(z.key) then
					Ui.disable(b, z.label .. " -")
				else
					b.Activated:Connect(function()
						zone = z.key
						move(SHOTS[if zone == "primary" then "paint" else zone])
						render()
					end)
				end
			end
			local list = colours()
			for k, c in list do
				local col, row = (k - 1) % 6, math.floor((k - 1) / 6)
				local ok, why = Tuning.colourOpen(me, c.hex)
				local on = (data.look[zone] or "") == c.hex
				local sw = make("TextButton", {
					Size = UDim2.fromOffset(56, 56),
					Position = UDim2.fromOffset(22 + col * 64, 130 + row * 64),
					BackgroundColor3 = if c.hex == "" then C.cream else Color3.fromHex(c.hex),
					Text = if c.hex == "" then "F" elseif ok then "" else (string.gsub(why or "", "Level ", "")),
					Font = Enum.Font.FredokaOne,
					TextScaled = true,
					TextColor3 = if c.hex == "" then C.ink else Color3.new(1, 1, 1),
					AutoButtonColor = ok,
					Parent = panel,
				}, { Ui.corner(10), Ui.outline(if on then 5 else 2, if on then C.gold else C.ink) })
				if not ok then
					sw.BackgroundTransparency = 0.55
				else
					sw.Activated:Connect(function()
						if on then
							return
						end
						remote:FireServer("Tune", { zone = zone, hex = c.hex })
					end)
				end
			end
		elseif tab == "finish" then
			for k, f in Config.Tuning.finishes do
				local y = 76 + (k - 1) * 74
				local owned = f.cost == 0 or (data.owned or {})["finish:" .. f.key]
				local wearing = data.look.finish == f.key
				local trying = preview and preview.finish == f.key
				local card =
					Ui.card(panel, UDim2.fromOffset(392, 66), UDim2.fromOffset(14, y), if trying then C.gold else nil)
				local name = make("TextButton", {
					Size = UDim2.fromOffset(170, 50),
					Position = UDim2.fromOffset(10, 8),
					BackgroundTransparency = 1,
					Text = "",
					Parent = card,
				})
				Ui.text({
					Size = UDim2.fromScale(1, 1),
					Text = string.upper(f.key),
					TextXAlignment = Enum.TextXAlignment.Left,
					Parent = name,
				}, true)
				name.Activated:Connect(function() -- try it on (not saved)
					local look = table.clone(data.look)
					look.finish = f.key
					showLook(look)
					render()
				end)
				local label = if wearing then "ON" elseif owned then "USE" else "  " .. commas(f.cost)
				local b = Ui.button(
					card,
					label,
					if owned then C.blue else C.green,
					UDim2.fromOffset(170, 50),
					UDim2.fromOffset(212, 7)
				)
				if not owned then
					Ui.coin(b, 26, UDim2.fromOffset(14, 8))
				end
				local can = Tuning.canFinish(me, f.key)
				if wearing or not can then
					Ui.disable(b)
				else
					b.Activated:Connect(function()
						remote:FireServer("Tune", { finish = f.key })
					end)
				end
			end
		else -- tune: the upgrades (every vehicle)
			for k, key in UPGRADES do
				local u = Config.Upgrades[key]
				local y = 76 + (k - 1) * 82
				local lvl = data.upgrades[key] or 0
				local card = Ui.card(panel, UDim2.fromOffset(392, 74), UDim2.fromOffset(14, y))
				Ui.text({
					Size = UDim2.fromOffset(180, 30),
					Position = UDim2.fromOffset(12, 6),
					Text = string.upper(u.name),
					TextXAlignment = Enum.TextXAlignment.Left,
					Parent = card,
				}, true)
				for pip = 1, Config.UpgradeMaxLevel do
					make("Frame", {
						Size = UDim2.fromOffset(28, 16),
						Position = UDim2.fromOffset(12 + (pip - 1) * 34, 44),
						BackgroundColor3 = if pip <= lvl then C.green else Color3.fromRGB(200, 196, 186),
						Parent = card,
					}, { Ui.corner(6), Ui.outline(2) })
				end
				local can, cost = Shop.canBuyUpgrade(me, key)
				if not cost then
					Ui.pill(
						Ui.row(card, UDim2.fromOffset(170, 50), UDim2.fromOffset(212, 12), true),
						"MAXED",
						C.grey,
						34
					)
				else
					local b = Ui.button(
						card,
						"  " .. commas(cost),
						C.green,
						UDim2.fromOffset(170, 54),
						UDim2.fromOffset(212, 9)
					)
					Ui.coin(b, 26, UDim2.fromOffset(14, 10))
					if not can then
						Ui.disable(b)
					else
						b.Activated:Connect(function()
							remote:FireServer("Tune", { upgrade = key })
						end)
					end
				end
			end
		end
	end

	local function buildGui()
		local g = make("ScreenGui", {
			Name = "TuningGarage",
			ResetOnSpawn = false,
			IgnoreGuiInset = true,
			DisplayOrder = 20,
			Parent = player:WaitForChild("PlayerGui"),
		})
		fadeFrame = make("Frame", {
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Color3.new(0, 0, 0),
			BackgroundTransparency = 1,
			ZIndex = 50,
			Parent = g,
		})
		local root = Ui.root(g)
		-- header: the name and your coins
		local head = make("Frame", {
			Size = UDim2.fromOffset(430, 60),
			Position = UDim2.new(0.5, -215, 0, 14), -- top centre: Roblox's own buttons hold the corners
			BackgroundColor3 = C.ink,
			Visible = false,
			Parent = root,
		}, { Ui.corner(30), Ui.outline(4, C.gold) })
		Ui.text({
			Size = UDim2.fromOffset(250, 44),
			Position = UDim2.fromOffset(20, 8),
			Text = string.upper(Config.Tuning.name),
			TextColor3 = C.gold,
			TextXAlignment = Enum.TextXAlignment.Left,
			Stroke = 3,
			Parent = head,
		})
		Ui.coin(head, 32, UDim2.fromOffset(272, 14))
		coinsLabel = Ui.text({
			Size = UDim2.fromOffset(120, 36),
			Position = UDim2.fromOffset(310, 12),
			Text = "",
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = head,
		})
		local p = Ui.card(root, UDim2.fromOffset(420, 520), UDim2.new(1, -440, 0, 100))
		p.Visible = false
		local exit = Ui.button(root, "DRIVE OUT", C.red, UDim2.fromOffset(240, 66), UDim2.new(0.5, -120, 1, -96))
		exit.Parent.Visible = false
		gui, panel = g, p
		return head, p, exit.Parent :: Frame, exit
	end

	local head: Frame?, exitHolder: Frame?
	local leave: () -> ()

	local function reveal(on: boolean)
		for _, f in { head, panel, exitHolder } do
			if f then
				(f :: GuiObject).Visible = on
				if on then
					Ui.pop(f :: GuiObject)
				end
			end
		end
	end

	-- any tap or key skips the arrival and exit sequences
	UserInputService.InputBegan:Connect(function(input, processed)
		if
			open
			and not processed
			and (
				input.UserInputType == Enum.UserInputType.MouseButton1
				or input.UserInputType == Enum.UserInputType.Touch
				or input.UserInputType == Enum.UserInputType.Keyboard
				or input.UserInputType == Enum.UserInputType.Gamepad1
			)
		then
			skip = true
		end
		if open and input.KeyCode == Enum.KeyCode.ButtonB and leave then
			leave()
		end
	end)

	local function teardown(outro: boolean?)
		open = false
		spinning = false
		if room then
			room:Destroy()
		end
		if gui then
			gui:Destroy()
		end
		room, door, turntable, beanbag, copy, rider, gui, panel, head, exitHolder, fadeFrame =
			nil, nil, nil, nil, nil, nil, nil, nil, nil, nil, nil
		ctx.hud.Enabled = true
		coreGui(true)
		-- back behind the real vehicle before handing the camera back (Custom keeps the last offset)
		local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		local seat = humanoid and humanoid.SeatPart
		local body = seat and seat.Parent and (seat.Parent :: Model).PrimaryPart
		local function behind()
			if body then
				local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
				look = if look.Magnitude > 0.1 then look.Unit else Vector3.new(0, 0, -1)
				camera.CFrame =
					CFrame.lookAt(body.Position - look * 16 + Vector3.new(0, 7, 0), body.Position + look * 6)
			end
			camera.CameraType = Enum.CameraType.Custom
			if humanoid then
				camera.CameraSubject = humanoid
			end
		end
		if outro and body then
			-- out into daylight: a moment's front shot of you outside the real garage (the server turned you round)
			camera.CameraType = Enum.CameraType.Scriptable
			task.wait(0.15) -- the server's turn-round arrives
			local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
			look = if look.Magnitude > 0.1 then look.Unit else Vector3.new(0, 0, -1)
			camera.CFrame = CFrame.lookAt(body.Position + look * 18 + Vector3.new(0, 4, 0), body.Position)
			task.wait(1)
		end
		behind()
	end

	local leaving = false
	leave = function()
		if not open or leaving then
			return
		end
		leaving = true
		reveal(false)
		task.spawn(function()
			skip = false
			spinning = false
			showLook(data.look)
			-- the door rolls up and it drives out at the camera
			if door then
				TweenService:Create(
					door,
					TweenInfo.new(0.5, Enum.EasingStyle.Quad),
					{ CFrame = (SHOW * CFrame.new(0, 27, DOOR_Z)) }
				):Play()
				Audio.play("click", 0.6, 0.6)
			end
			if rider then
				rider:Destroy() -- (back on the real seat)
				rider = nil
			end
			cut("inside") -- it drives away from us, out through the door into the light
			pause(0.5)
			if copy and not skip then
				-- square to the door, then floor it out past the camera
				local m = copy
				local from = tablePivot()
				m:PivotTo(from)
				local value = Instance.new("CFrameValue")
				value.Value = from
				value.Changed:Connect(function(v)
					m:PivotTo(v)
				end)
				TweenService:Create(value, TweenInfo.new(1.1, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
					Value = from - Vector3.new(0, 0, TABLE_Z - DOOR_Z + 30),
				}):Play()
				Audio.play("boost", 1, 0.6)
				pause(1.0)
			end
			fade(1, 0.2)
			remote:FireServer("GarageExit")
			teardown(not skip)
			leaving = false
		end)
	end

	local function openGarage(d: any)
		if open then
			return
		end
		local model = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
		local seat = model and model.SeatPart
		local real = seat and seat.Parent :: Model?
		if not real or not real:IsA("Model") or not real.PrimaryPart then
			remote:FireServer("GarageExit")
			return
		end
		open, data, tab, zone, skip = true, d, "paint", "primary", false
		ctx.hud.Enabled = false
		coreGui(false)
		local exitButton
		head, panel, exitHolder, exitButton = buildGui()
		exitButton.Activated:Connect(leave)
		fade(1, 0.2)
		room, door, turntable, beanbag = buildRoom()
		local m
		m, seatOffset = copyVehicle(real)
		copy = m
		m.Parent = room
		showLook(d.look)
		local onTable = tablePivot()
		-- start outside the open door and roll in
		local outside = onTable
			+ (SHOW * CFrame.new(0, 0, DOOR_Z - 22)).Position
			- (SHOW * CFrame.new(0, 0, TABLE_Z)).Position
		m:PivotTo(outside)
		rider = makeRider()
		local riderRel = if rider then m:GetPivot():ToObjectSpace(rider:GetPivot()) else CFrame.new()
		local value = Instance.new("CFrameValue")
		value.Value = outside
		value.Changed:Connect(function(v)
			if copy == m and not spinning then
				m:PivotTo(v)
				if
					rider
					and rider:FindFirstChild("HumanoidRootPart")
					and (rider.HumanoidRootPart :: BasePart).Anchored
				then
					rider:PivotTo(v * riderRel)
				end
			end
		end)
		cut("inside")
		task.spawn(fade, 0, 0.25)
		task.spawn(function()
			local roll = TweenService:Create(
				value,
				TweenInfo.new(1.4, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
				{ Value = onTable }
			)
			roll:Play()
			Audio.play("boost", 0.7, 0.5)
			pause(1.4)
			roll:Cancel()
			if copy ~= m then
				return
			end
			value.Value = onTable
			-- the door slams down behind you
			if door then
				TweenService:Create(
					door,
					TweenInfo.new(if skip then 0 else 0.25, Enum.EasingStyle.Bounce),
					{ CFrame = SHOW * CFrame.new(0, 9, DOOR_Z) }
				):Play()
			end
			if not skip then
				pause(0.25)
				shake(0.45, 1.2)
				Audio.play("crash", 0.8, 0.7)
				move("beanbag", 0.5)
			end
			flingRider()
			pause(1.3)
			spinning = true
			move("overview", if skip then 0.01 else 0.7)
			reveal(true)
			render()
			skip = false
		end)
	end

	local function tuned(d: any)
		if not open then
			return
		end
		local before = data and data.look
		data = d
		if d.upgraded then
			revBeat()
		elseif before then
			local changedColour, changedZone = nil, "primary"
			for _, z in Config.Tuning.zones do
				if before[z.key] ~= d.look[z.key] then
					changedColour, changedZone = d.look[z.key], z.key
				end
			end
			if changedColour or before.finish ~= d.look.finish then
				local hex = changedColour or d.look.primary
				if hex == "" then -- back to the vehicle's own colour
					local attr = if changedZone == "trim"
						then "FactoryTrim"
						elseif changedZone == "box" then "FactoryBox"
						else "Factory"
					hex = copy and (copy.PrimaryPart :: BasePart):GetAttribute(attr) or "f0f0f0"
				end
				local colour = Color3.fromHex(hex)
				sprayBeat(colour, d.bought)
				if d.bought then
					Audio.play("coin", 1, 0.8)
				end
				task.delay(0.35, function()
					if open then
						showLook(d.look)
					end
				end)
			end
		end
		render()
	end

	-- Chameleon: the body paint drifts round the colour wheel, on everyone's vehicles (and the showroom copy)
	local hue = 0
	task.spawn(function()
		while true do
			task.wait(0.1)
			hue = (hue + 0.006) % 1
			local models = {}
			local folder = workspace:FindFirstChild("Vehicles")
			for _, m in if folder then folder:GetChildren() else {} do
				table.insert(models, m)
			end
			if copy then
				table.insert(models, copy)
			end
			for _, m in models do
				local body = m:IsA("Model") and m.PrimaryPart
				if body and body:GetAttribute("Finish") == "Chameleon" then
					local colour = Color3.fromHSV(hue, 0.75, 0.95)
					for _, p in m:GetDescendants() do
						if p:IsA("BasePart") and string.sub(p.Name, 1, 5) == "Paint" then
							p.Color = colour
						end
					end
				end
			end
		end
	end)

	-- prompts: hidden while on a job (the server refuses then anyway)
	task.spawn(function()
		while true do
			task.wait(0.5)
			local bay = workspace:FindFirstChild("GarageBay")
			local prompt = bay and bay:FindFirstChildOfClass("ProximityPrompt")
			if prompt then
				prompt.Enabled = not open and ctx.getJob() == nil
			end
		end
	end)
	-- respawning inside: straight out (the server makes a fresh vehicle)
	player.CharacterAdded:Connect(function()
		if open then
			teardown()
		end
	end)

	return {
		open = openGarage,
		tuned = tuned,
		isOpen = function()
			return open
		end,
	}
end

return Garage
