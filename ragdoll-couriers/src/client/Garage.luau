-- The tuning garage (vault: Plans/Tuning Garage). The server parks your vehicle at the Hub garage's bay and sends
-- "Garage"; this builds a private showroom off the map that only you see. A copy of your vehicle rolls in out of
-- the dark, the door slams, the lights clunk on one by one and the camera sweeps round it. Then the menu
-- (GarageMenu.luau) slides in: respray, finish, extras and performance, each previewed live as you move through
-- it. Every purchase gets its own beat, and every sequence skips on a tap. Nothing here touches your real vehicle:
-- the server restyles that ("Tune" -> "Tuned").
-- The room is stand-in blocks, dressed with the Blender interior when ReplicatedStorage.GarageAssets has it.
local CollectionService = game:GetService("CollectionService")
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
local Extras = require(script.Parent:WaitForChild("Extras"))
local GarageMenu = require(script.Parent:WaitForChild("GarageMenu"))
local Lighting = game:GetService("Lighting")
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
local SHOTS = { paint = "overview", trim = "side", box = "rear", finish = "side", extras = "rear", tune = "front" }

local function part(props: { [string]: any }): Part
	props.Anchored = true
	props.TopSurface = Enum.SurfaceType.Smooth
	props.BottomSurface = Enum.SurfaceType.Smooth
	return make("Part", props)
end

-- The room: floor, walls, a roller door, the turntable, lights (off: the intro switches them on) and the sign.
type Lamp = { part: BasePart?, light: Light }
local function buildRoom(): (Model, BasePart, BasePart, { Lamp })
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
	-- lights: cool fill from the strips, then a big warm one over the table (all off until the intro)
	local lamps: { Lamp } = {}
	for x = -20, 20, 20 do
		local strip = part({
			Name = "Strip",
			Size = Vector3.new(2, 0.4, 40),
			CFrame = at(x, 25.8, 4),
			Color = Color3.fromRGB(40, 42, 48),
			Material = Enum.Material.SmoothPlastic,
			Parent = room,
		})
		local light = make(
			"SurfaceLight",
			{ Face = Enum.NormalId.Bottom, Range = 28, Brightness = 0.8, Angle = 110, Enabled = false, Parent = strip }
		)
		table.insert(lamps, { part = strip, light = light })
	end
	local key = part({
		Name = "Key",
		Size = Vector3.new(1, 1, 1),
		CFrame = at(8, 20, TABLE_Z - 8),
		Transparency = 1,
		Parent = room,
	})
	table.insert(lamps, {
		light = make("PointLight", {
			Range = 40,
			Brightness = 0.9,
			Color = Color3.fromRGB(255, 236, 205),
			Shadows = true,
			Enabled = false,
			Parent = key,
		}),
	})
	for _, p in room:GetDescendants() do
		if p:IsA("BasePart") then
			p.CanTouch = false
		end
	end
	-- the Blender interior (art/assets/workshop.py, filed into ReplicatedStorage.GarageAssets by AssetImporter):
	-- the blocks above stay as invisible colliders, and the door and table carry their art on welds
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
		local hide =
			{ Floor = true, Ceiling = true, Back = true, Side = true, Front = true, Post = true, Lintel = true }
		hide.Ring, hide.Pegboard, hide.Tool = true, true, true
		for _, p in room:GetChildren() do
			if p:IsA("BasePart") and (hide[p.Name] or p == door or p == turntable) then
				p.Transparency = 1
			end
		end
	end
	room.Parent = workspace
	return room, door, turntable, lamps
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
	local preview: any = nil -- the look shown on the copy (a finish you're trying on isn't saved)
	local room: Model?, door: BasePart?, turntable: BasePart?
	local lamps: { Lamp } = {}
	local copy: Model?
	local seatOffset = CFrame.new()
	local gui: ScreenGui?
	local menu: any = nil
	local letterbox: { Frame } = {}
	local titleCard: Frame?
	local uiRoot: GuiObject? = nil
	local plateEditor: Frame? = nil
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
		local dof = Lighting:FindFirstChild("GarageFocus") :: DepthOfFieldEffect?
		if dof and copy then
			dof.FocusDistance = (copy:GetPivot().Position - cf.Position).Magnitude
		end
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
			vehicles = data.vehicles,
		}
	end
	local function tryOn(field: string, value: string)
		local look = table.clone(data.look)
		look[field] = value
		showLook(look)
	end
	local function factory(zoneKey: string): Color3
		local attr = if zoneKey == "trim" then "FactoryTrim" elseif zoneKey == "box" then "FactoryBox" else "Factory"
		local hex = copy and (copy.PrimaryPart :: BasePart):GetAttribute(attr)
		return Color3.fromHex(if type(hex) == "string" then hex else "f0f0f0")
	end

	local FINISH_NOTES = {
		Gloss = "A clean factory shine. Free.",
		Matte = "Flat and moody. No shine at all.",
		Metallic = "Metal flake that catches the light.",
		Pearl = "A soft pearly sheen.",
		Chrome = "Mirror bright. Everyone will look.",
		Chameleon = "Drifts slowly round the colour wheel, on every screen.",
	}
	local EXTRA_NOTES = {
		glow = "A neon glow under your vehicle. Everyone on the server sees it.",
		glowMode = "How your underglow behaves: steady, pulsing or strobing.",
		trail = "A light trail behind you at speed. Everyone sees it.",
		smoke = "The colour of the dust and smoke you kick up at speed.",
		tint = "Tinted glass on the windows and windscreen.",
		lights = "Glowing coloured headlights.",
		skin = "What your courier box is made of.",
		horn = "Press H (or HONK) to use it. Everyone near you hears it.",
	}
	-- whether the preview vehicle has any of these parts (Window tint needs glass, and so on)
	local function hasPart(names: { string }?): boolean
		if not names then
			return true
		end
		for _, n in names do
			if copy and copy:FindFirstChild(n, true) then
				return true
			end
		end
		return false
	end
	local PLATES = { "Plate", "PlateFront", "TrailerPlate" }
	local hornSound: Sound? = nil
	local function previewHorn(id: number?)
		if not id then
			return
		end
		if not hornSound then
			local s = Instance.new("Sound")
			s.Volume = 0.6
			s.Parent = workspace.CurrentCamera
			hornSound = s
		end
		local h = hornSound :: Sound
		h.SoundId = "rbxassetid://" .. tostring(id)
		h.TimePosition = 0
		h:Play()
	end
	-- the plate text box: types straight onto the preview's plate, Enter saves (the server filters it)
	local function editPlate()
		if not uiRoot or (plateEditor and plateEditor.Parent) then
			return
		end
		local current = data.look.plate or ""
		local panel = make("Frame", {
			Size = UDim2.fromOffset(460, 176),
			Position = UDim2.new(1, -516, 1, -296), -- right of the menu, above the button hints
			BackgroundColor3 = Color3.fromRGB(14, 16, 24),
			BackgroundTransparency = 0.06,
			BorderSizePixel = 0,
			Parent = uiRoot,
		})
		make("Frame", {
			Size = UDim2.new(1, 0, 0, 4),
			BackgroundColor3 = Color3.fromRGB(255, 154, 46),
			BorderSizePixel = 0,
			Parent = panel,
		})
		make("TextLabel", {
			Size = UDim2.fromOffset(420, 30),
			Position = UDim2.fromOffset(20, 16),
			BackgroundTransparency = 1,
			Text = "NUMBER PLATE",
			FontFace = Font.new(
				"rbxasset://fonts/families/GothamSSm.json",
				Enum.FontWeight.Heavy,
				Enum.FontStyle.Italic
			),
			TextSize = 26,
			TextColor3 = Color3.new(1, 1, 1),
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = panel,
		})
		local box = make("TextBox", {
			Size = UDim2.fromOffset(300, 64),
			Position = UDim2.fromOffset(80, 56),
			BackgroundColor3 = Color3.new(1, 1, 1),
			BorderSizePixel = 0,
			Text = current,
			PlaceholderText = Tuning.defaultPlate(player.Name),
			PlaceholderColor3 = Color3.fromRGB(160, 165, 180),
			ClearTextOnFocus = false,
			TextColor3 = Color3.fromRGB(27, 35, 64),
			FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Heavy),
			TextSize = 40,
			Parent = panel,
		}) :: TextBox
		make("UICorner", { CornerRadius = UDim.new(0, 6), Parent = box })
		make("TextLabel", {
			Size = UDim2.fromOffset(420, 24),
			Position = UDim2.fromOffset(20, 136),
			BackgroundTransparency = 1,
			Text = "ENTER  SAVE  (" .. commas(Config.Tuning.plateCost) .. ")      EMPTY  YOUR NAME      ESC  CANCEL",
			FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold),
			TextSize = 14,
			TextColor3 = Color3.fromRGB(190, 195, 210),
			Parent = panel,
		})
		plateEditor = panel
		box:GetPropertyChangedSignal("Text"):Connect(function()
			local up = string.sub(string.upper(box.Text), 1, Config.Tuning.plateLength)
			if up ~= box.Text then
				box.Text = up -- fires this again with the capitals
				return
			end
			local look = table.clone(data.look)
			look.plate = Tuning.cleanPlate(up) or ""
			showLook(look)
		end)
		box.FocusLost:Connect(function(enter)
			if enter and box.Text ~= current then
				remote:FireServer("Tune", { plate = box.Text })
			end
			panel:Destroy()
			plateEditor = nil
			showLook(data.look)
		end)
		box:CaptureFocus()
	end
	local function upgradeNote(key: string): string
		local u = Config.Upgrades[key]
		local bits = {}
		local function add(v: number?, what: string)
			if v then
				table.insert(bits, "+" .. math.floor(v * 100 + 0.5) .. "% " .. what)
			end
		end
		add(u.speed, "top speed")
		add(u.accel, "acceleration")
		add(u.grip, "grip")
		add(u.upright, "stability")
		add(u.brake, "braking")
		add(u.protect, "parcel protection")
		add(u.hold, "cargo grip")
		return table.concat(bits, ", ") .. " per level. On this vehicle."
	end

	local function colourPage(z: any): any
		return {
			title = "Respray  /  " .. z.label,
			enter = function()
				showLook(data.look)
				move(SHOTS[if z.key == "primary" then "paint" else z.key])
			end,
			items = function()
				local list = {}
				local me = profileLike()
				for _, c in colours() do
					local hex = c.hex
					local ok, why = Tuning.colourOpen(me, hex)
					local wearing = (data.look[z.key] or "") == hex
					table.insert(list, {
						label = if hex == "" then "Factory" else c.name,
						chip = if hex == "" then factory(z.key) else Color3.fromHex(hex),
						equipped = wearing,
						locked = not ok,
						right = if ok then nil else string.upper(why or "Locked"),
						detail = if ok then nil else "Unlocks at " .. (why or "a higher level") .. ".",
						focus = function()
							tryOn(z.key, hex)
						end,
						select = function()
							if not wearing then
								remote:FireServer("Tune", { zone = z.key, hex = hex })
							end
						end,
					})
				end
				return list
			end,
		}
	end

	local finishPage = {
		title = "Finish",
		enter = function()
			showLook(data.look)
			move(SHOTS.finish)
		end,
		items = function()
			local list = {}
			local me = profileLike()
			for _, f in Config.Tuning.finishes do
				local owned = f.cost == 0 or (data.owned or {})["finish:" .. f.key]
				local wearing = data.look.finish == f.key
				local can = Tuning.canFinish(me, f.key)
				table.insert(list, {
					label = f.key,
					equipped = wearing,
					right = if owned then (if wearing then nil else "OWNED") else commas(f.cost),
					coin = not owned,
					locked = not owned and not can,
					detail = FINISH_NOTES[f.key],
					focus = function()
						tryOn("finish", f.key)
					end,
					select = function()
						if not wearing then
							remote:FireServer("Tune", { finish = f.key })
						end
					end,
				})
			end
			return list
		end,
	}

	local function extraPage(e: any): any
		return {
			title = "Extras  /  " .. e.name,
			enter = function()
				showLook(data.look)
				move(SHOTS.extras)
			end,
			items = function()
				local list = {}
				local me = profileLike()
				for _, o in e.options do
					local owned = o.cost == 0 or (data.owned or {})["x:" .. e.key .. ":" .. o.key]
					local wearing = (data.look[e.key] or "") == o.key
					local can = Tuning.canExtra(me, e.key, o.key)
					table.insert(list, {
						label = o.name or o.key,
						chip = if o.hex and o.hex ~= "rainbow" then Color3.fromHex(o.hex) else nil,
						rainbow = o.hex == "rainbow",
						equipped = wearing,
						right = if owned then (if wearing or o.cost == 0 then nil else "OWNED") else commas(o.cost),
						coin = not owned,
						locked = not owned and not can,
						detail = EXTRA_NOTES[e.key],
						focus = function()
							tryOn(e.key, o.key)
							if e.key == "horn" then
								previewHorn(o.sound)
							end
						end,
						select = function()
							if not wearing then
								remote:FireServer("Tune", { extra = e.key, option = o.key })
							end
						end,
					})
				end
				return list
			end,
		}
	end

	local performancePage = {
		title = "Performance",
		enter = function()
			showLook(data.look)
			move(SHOTS.tune)
		end,
		items = function()
			local list = {}
			local me = profileLike()
			for _, key in Shop.upgradesFor(data.vehicle) do
				local u = Config.Upgrades[key]
				local lvl = Shop.upgradesOf(data, data.vehicle)[key] or 0
				local can, cost = Shop.canBuyUpgrade(me, data.vehicle, key)
				table.insert(list, {
					label = u.name,
					pips = { lvl, Config.UpgradeMaxLevel },
					right = if cost then commas(cost) else "MAX",
					coin = cost ~= nil,
					locked = cost ~= nil and not can,
					detail = upgradeNote(key),
					select = if cost
						then function()
							remote:FireServer("Tune", { upgrade = key })
						end
						else nil,
				})
			end
			return list
		end,
	}

	local respraySubtitle = { primary = "Body", trim = "Trim", box = "Box" }
	local respray = {
		title = "Respray",
		enter = function()
			showLook(data.look)
			move("overview")
		end,
		items = function()
			local list = {}
			for _, z in Config.Tuning.zones do
				local ok = hasZone(z.key)
				local hex = data.look[z.key] or ""
				table.insert(list, {
					label = respraySubtitle[z.key] or z.label,
					chip = if hex ~= "" then Color3.fromHex(hex) else factory(z.key),
					locked = not ok,
					right = if ok then ">" else "N/A",
					detail = if ok then nil else "This vehicle has no " .. string.lower(z.label) .. " to paint.",
					focus = function()
						move(SHOTS[if z.key == "primary" then "paint" else z.key])
					end,
					select = function()
						menu:push(colourPage(z))
					end,
				})
			end
			return list
		end,
	}
	local extrasPage = {
		title = "Extras",
		enter = function()
			showLook(data.look)
			move(SHOTS.extras)
		end,
		items = function()
			local list = {}
			for _, e in Config.Tuning.extras do
				if not hasPart(e.parts) then
					continue
				end
				local o = Tuning.option(e.key, data.look[e.key] or "")
				table.insert(list, {
					label = e.name,
					right = string.upper(o and (o.name or o.key) or "None"),
					detail = EXTRA_NOTES[e.key],
					select = function()
						menu:push(extraPage(e))
					end,
				})
			end
			if hasPart(PLATES) then
				local text = data.look.plate or ""
				table.insert(list, {
					label = "Number plate",
					right = if text ~= "" then text else Tuning.defaultPlate(player.Name),
					detail = "Your own text on the plate, up to "
						.. Config.Tuning.plateLength
						.. " letters and numbers. Checked by Roblox's filter.",
					select = editPlate,
				})
			end
			return list
		end,
	}

	local leave: () -> ()
	local rootPage = {
		title = "Workshop",
		enter = function()
			showLook(data.look)
			move("overview")
		end,
		items = function()
			return {
				{
					label = "Respray",
					right = ">",
					detail = "Body, trim and box colours. More colours unlock as you level up.",
					select = function()
						menu:push(respray)
					end,
				},
				{
					label = "Finish",
					right = string.upper(data.look.finish),
					detail = "Gloss, matte, metallic and more. Buy once, wear it on any vehicle.",
					select = function()
						menu:push(finishPage)
					end,
				},
				{
					label = "Extras",
					right = ">",
					detail = "Underglow, trails and tyre smoke. Everyone on the server sees them.",
					select = function()
						menu:push(extrasPage)
					end,
				},
				{
					label = "Performance",
					right = ">",
					detail = "Engine, suspension, brakes, padding and cargo hold.",
					select = function()
						menu:push(performancePage)
					end,
				},
				{
					label = "Drive Out",
					detail = "Back to the streets.",
					select = function()
						leave()
					end,
				},
			}
		end,
	}

	local function redraw()
		if menu then
			menu:setCoins(commas(data.coins))
			menu:draw()
		end
	end

	-- the screen: a fade, letterbox bars, the title card and the menu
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
		letterbox = {}
		for _, top in { true, false } do
			table.insert(
				letterbox,
				make("Frame", {
					Size = UDim2.fromScale(1, 0),
					Position = UDim2.fromScale(0, if top then 0 else 1),
					AnchorPoint = Vector2.new(0, if top then 0 else 1),
					BackgroundColor3 = Color3.new(0, 0, 0),
					BorderSizePixel = 0,
					ZIndex = 40,
					Parent = g,
				})
			)
		end
		local root = Ui.root(g)
		uiRoot = root
		local card = make("Frame", {
			Size = UDim2.fromOffset(820, 150),
			Position = UDim2.new(0, 90, 0.5, -20),
			BackgroundColor3 = Color3.fromRGB(14, 16, 24), -- a dark band so the white title reads on the lit garage
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			Visible = false,
			Parent = root,
		})
		make("UIGradient", {
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0),
				NumberSequenceKeypoint.new(0.6, 0),
				NumberSequenceKeypoint.new(1, 1),
			}),
			Parent = card,
		})
		make("TextLabel", {
			Name = "Title",
			Size = UDim2.fromOffset(700, 90),
			Position = UDim2.fromOffset(28, 6),
			BackgroundTransparency = 1,
			Text = string.upper(Config.Tuning.name),
			FontFace = Font.new(
				"rbxasset://fonts/families/GothamSSm.json",
				Enum.FontWeight.Heavy,
				Enum.FontStyle.Italic
			),
			TextSize = 84,
			TextColor3 = Color3.new(1, 1, 1),
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = card,
		})
		make("Frame", {
			Name = "Line",
			Size = UDim2.fromOffset(420, 5),
			Position = UDim2.fromOffset(34, 100),
			BackgroundColor3 = Color3.fromRGB(255, 154, 46),
			BorderSizePixel = 0,
			Parent = card,
		})
		make("TextLabel", {
			Name = "Tag",
			Size = UDim2.fromOffset(600, 30),
			Position = UDim2.fromOffset(36, 110),
			BackgroundTransparency = 1,
			Text = "CUSTOMS  &  TUNING",
			FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold),
			TextSize = 22,
			TextColor3 = Color3.fromRGB(255, 154, 46),
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = card,
		})
		titleCard = card
		menu = GarageMenu.new(root, Config.Tuning.name, "Customs  &  Tuning", function()
			leave()
		end)
		gui = g
	end

	local function bars(on: boolean, seconds: number?)
		for _, b in letterbox do
			TweenService:Create(b, TweenInfo.new(seconds or 0.4, Enum.EasingStyle.Quad), {
				Size = UDim2.fromScale(1, if on then 0.1 else 0),
			}):Play()
		end
	end

	-- the colour grade and focus while inside: dark until the lights come on, the background softly blurred
	local function grade(brightness: number, seconds: number)
		local cc = Lighting:FindFirstChild("GarageGrade") :: ColorCorrectionEffect?
		if cc then
			TweenService:Create(cc, TweenInfo.new(seconds, Enum.EasingStyle.Quad), { Brightness = brightness }):Play()
		end
	end
	local function effects(on: boolean)
		for _, n in { "GarageGrade", "GarageFocus" } do
			local e = Lighting:FindFirstChild(n)
			if e then
				e:Destroy()
			end
		end
		if on then
			make("ColorCorrectionEffect", {
				Name = "GarageGrade",
				Brightness = -0.45,
				Contrast = 0.12,
				Saturation = 0.12,
				Parent = Lighting,
			})
			make("DepthOfFieldEffect", {
				Name = "GarageFocus",
				FarIntensity = 0.35,
				NearIntensity = 0,
				InFocusRadius = 18,
				FocusDistance = 30,
				Parent = Lighting,
			})
		end
	end

	local function lampOn(lamp: Lamp)
		lamp.light.Enabled = true
		if lamp.part then
			lamp.part.Material = Enum.Material.Neon
			lamp.part.Color = Color3.fromRGB(255, 250, 235)
		end
	end

	-- the camera swings round the car on the turntable: alpha 0 low and close at the front, 1 high three-quarter
	local function orbit(alpha: number): CFrame
		local c, d = centre(), reach()
		local e = alpha * alpha * (3 - 2 * alpha)
		local a = math.rad(-75 + 110 * e)
		local r = d * (0.62 + 0.45 * e)
		local h = 1.2 + d * 0.45 * e
		local base = (SHOW * CFrame.new(0, 0, TABLE_Z)).Position
		return CFrame.lookAt(base + Vector3.new(math.sin(a) * r, h, -math.cos(a) * r), c)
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
	end)

	local function teardown(outro: boolean?)
		open = false
		spinning = false
		if menu then
			menu:destroy()
			menu = nil
		end
		effects(false)
		if room then
			room:Destroy()
		end
		if gui then
			gui:Destroy()
		end
		room, door, turntable, copy, gui, fadeFrame, titleCard = nil, nil, nil, nil, nil, nil, nil
		lamps, letterbox = {}, {}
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
		if menu then
			menu:show(false)
		end
		task.spawn(function()
			skip = false
			spinning = false
			showLook(data.look)
			bars(true, 0.3)
			-- the door rolls up, daylight floods in, and it launches out past the camera
			if door then
				TweenService:Create(
					door,
					TweenInfo.new(0.6, Enum.EasingStyle.Quad),
					{ CFrame = (SHOW * CFrame.new(0, 27, DOOR_Z)) }
				):Play()
				Audio.play("click", 0.6, 0.6)
			end
			grade(0.12, 0.6)
			cut("inside")
			pause(0.55)
			if copy and not skip then
				local m = copy
				local from = tablePivot()
				m:PivotTo(from)
				local value = Instance.new("CFrameValue")
				value.Value = from
				value.Changed:Connect(function(v)
					m:PivotTo(v)
				end)
				TweenService:Create(value, TweenInfo.new(1.0, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
					Value = from - Vector3.new(0, 0, TABLE_Z - DOOR_Z + 30),
				}):Play()
				Audio.play("boost", 1, 0.6)
				shake(0.5, 0.8)
				pause(0.9)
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
		open, data, skip = true, d, false
		ctx.hud.Enabled = false
		coreGui(false)
		buildGui()
		fade(1, 0.2)
		effects(true)
		room, door, turntable, lamps = buildRoom()
		local m
		m, seatOffset = copyVehicle(real)
		copy = m
		m.Parent = room
		showLook(d.look)
		Extras.attach(m, true) -- underglow, trail and smoke on the preview, whatever the speed
		local onTable = tablePivot()
		-- start outside the open door, in the dark, and roll in
		local outside = onTable
			+ (SHOW * CFrame.new(0, 0, DOOR_Z - 22)).Position
			- (SHOW * CFrame.new(0, 0, TABLE_Z)).Position
		m:PivotTo(outside)
		local value = Instance.new("CFrameValue")
		value.Value = outside
		value.Changed:Connect(function(v)
			if copy == m and not spinning then
				m:PivotTo(v)
			end
		end)
		cut("inside")
		bars(true, 0.01)
		task.spawn(fade, 0, 0.4)
		task.spawn(function()
			local roll = TweenService:Create(
				value,
				TweenInfo.new(1.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
				{ Value = onTable }
			)
			roll:Play()
			Audio.play("boost", 0.7, 0.5)
			pause(1.6)
			roll:Cancel()
			if copy ~= m then
				return
			end
			value.Value = onTable
			-- the door slams down behind you, in the dark
			if door then
				TweenService:Create(
					door,
					TweenInfo.new(if skip then 0 else 0.25, Enum.EasingStyle.Bounce),
					{ CFrame = SHOW * CFrame.new(0, 9, DOOR_Z) }
				):Play()
			end
			if not skip then
				pause(0.25)
				shake(0.4, 1.1)
				Audio.play("crash", 0.7, 0.7)
				pause(0.45)
			end
			-- the lights clunk on one by one while the camera sweeps up and round
			local sweep = Instance.new("NumberValue")
			sweep.Changed:Connect(function(a)
				if open and copy == m then
					camBase.Value = orbit(a)
				end
			end)
			camBase.Value = orbit(0)
			spinning = true
			TweenService:Create(sweep, TweenInfo.new(if skip then 0.01 else 2.4, Enum.EasingStyle.Sine), { Value = 1 })
				:Play()
			for k, lamp in lamps do
				if not open or copy ~= m then
					return
				end
				lampOn(lamp)
				Audio.play("click", 0.9, if k == #lamps then 0.7 else 1)
				if not skip then
					shake(0.12, 0.3)
				end
				grade(-0.45 + 0.47 * k / #lamps, if skip then 0.01 else 0.25)
				pause(0.32)
			end
			-- the title card
			local card = titleCard
			if card and not skip then
				card.Visible = true
				card.Position = UDim2.new(0, 40, 0.5, -20)
				card.BackgroundTransparency = 1
				TweenService:Create(card, TweenInfo.new(0.35), { BackgroundTransparency = 0.12 }):Play()
				for _, t in card:GetChildren() do
					if t:IsA("TextLabel") then
						t.TextTransparency = 1
						TweenService:Create(t, TweenInfo.new(0.35), { TextTransparency = 0 }):Play()
					end
				end
				TweenService:Create(card, TweenInfo.new(0.5, Enum.EasingStyle.Quint), {
					Position = UDim2.new(0, 90, 0.5, -20),
				}):Play()
				pause(1.1)
				for _, t in card:GetChildren() do
					if t:IsA("TextLabel") then
						TweenService:Create(t, TweenInfo.new(0.25), { TextTransparency = 1 }):Play()
					end
				end
				TweenService:Create(card, TweenInfo.new(0.25), { BackgroundTransparency = 1 }):Play()
				pause(0.25)
			end
			if card then
				card.Visible = false
			end
			if not open or copy ~= m then
				return
			end
			sweep:Destroy()
			grade(0.02, 0.2)
			bars(false, 0.35)
			move("overview", if skip then 0.01 else 0.6)
			menu:setCoins(commas(data.coins))
			menu:show(true)
			menu:push(rootPage)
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
			else -- an extra: no spray, just wear it
				if d.bought then
					Audio.play("coin", 1, 0.8)
				end
				showLook(d.look)
			end
		end
		redraw()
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
			for _, bay in CollectionService:GetTagged("GarageBaySpot") do -- every Wobble Works bay
				local prompt = bay:FindFirstChildWhichIsA("ProximityPrompt", true)
				if prompt then
					prompt.Enabled = not open and ctx.getJob() == nil
				end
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
