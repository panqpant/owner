-- Road events (vault: Road Events and Secrets): sheep crossing, a broken-down van, roadworks and a spilled load
-- on the quiet country roads. Secrets.events picks them from the server clock, so every player sees the same
-- thing in the same place and the server sends nothing. Only events near the camera are built.
--
-- Models: ReplicatedStorage.TrafficAssets (Traffic_Van, Traffic_Sheep, Traffic_Dog) and ReplicatedStorage.EventAssets
-- (copied from CityAssets by Main.server: Site_Cone, Site_Hoarding, Site_DirtPile, Docks_Crate). Until those are
-- imported, blocks of about the right size stand in.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Secrets = require(Shared:WaitForChild("Secrets"))
Secrets.config = require(Shared:WaitForChild("Config"))
local spots = require(Shared:WaitForChild("WorldSecrets")).events
local camera = workspace.CurrentCamera

local DRAW_RADIUS = 600
local DODGE = 9 -- studs a sheep keeps between itself and you
local world = workspace:WaitForChild("World", 60)
local origin = world and world:GetAttribute("Origin") :: Vector3?
if not origin then
	return -- the old city has no country roads
end

local folder = Instance.new("Folder")
folder.Name = "RoadEvents"
folder.Parent = workspace
local ground = RaycastParams.new()
ground.FilterType = Enum.RaycastFilterType.Include
ground.FilterDescendantsInstances = { workspace.Terrain, world:FindFirstChild("Roads") or world }

local function groundAt(at: Vector3): Vector3
	local hit = workspace:Raycast(at + Vector3.new(0, 25, 0), Vector3.new(0, -60, 0), ground)
	return if hit then hit.Position else at
end

-- a kit model, or a block standing in for it; anchored, no touch events
local function asset(name: string, size: Vector3, colour: string, parent: Instance): Model
	local template = ReplicatedStorage:FindFirstChild("TrafficAssets")
			and ReplicatedStorage.TrafficAssets:FindFirstChild(name)
		or ReplicatedStorage:FindFirstChild("EventAssets") and ReplicatedStorage.EventAssets:FindFirstChild(name)
	local model: Model
	if template and template:IsA("Model") then
		model = template:Clone()
	else
		model = Instance.new("Model")
		local p = Instance.new("Part")
		p.Size, p.Color, p.TopSurface, p.BottomSurface =
			size, Color3.fromHex(colour), Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Parent = model
	end
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored, p.CanTouch = true, false
		end
	end
	model.Name = name
	local box, size = model:GetBoundingBox()
	model.WorldPivot = box * CFrame.new(0, -size.Y / 2, 0) -- the middle of its underside
	model.Parent = parent
	return model
end

-- stands a model (pivot: the middle of its underside) on `at`, its front (-Z) towards `look`
local function stand(model: Model, at: Vector3, look: Vector3, tilt: CFrame?)
	model:PivotTo(CFrame.lookAt(at, at + look) * (tilt or CFrame.identity))
end

-- a warning board on two posts at the verge, facing oncoming riders
local function board(parent: Instance, at: Vector3, look: Vector3, text: string, colour: string)
	local m = Instance.new("Model")
	local face = Instance.new("Part")
	face.Size, face.Color, face.Anchored, face.CanTouch = Vector3.new(9, 4, 0.4), Color3.fromHex(colour), true, false
	face.CFrame = CFrame.lookAt(at + Vector3.new(0, 6, 0), at + Vector3.new(0, 6, 0) + look)
	face.Parent = m
	for _, x in { -3.5, 3.5 } do
		local post = Instance.new("Part")
		post.Size, post.Color, post.Anchored, post.CanTouch =
			Vector3.new(0.4, 6, 0.4), Color3.fromHex("3a3d46"), true, false
		post.CFrame = face.CFrame * CFrame.new(x, -3, 0.3)
		post.Parent = m
	end
	local gui = Instance.new("SurfaceGui")
	gui.Face, gui.CanvasSize = Enum.NormalId.Front, Vector2.new(360, 160)
	local label = Instance.new("TextLabel")
	label.Size, label.BackgroundTransparency, label.Text = UDim2.fromScale(1, 1), 1, text
	label.Font, label.TextScaled, label.TextColor3 = Enum.Font.FredokaOne, true, Color3.new(0.1, 0.1, 0.1)
	label.Parent = gui
	gui.Parent = face
	m.Parent = parent
end

type Built = { model: Model, flock: { Model }?, dog: Model?, lights: { BasePart }?, frame: CFrame, hw: number }
local built: { [string]: Built } = {} -- key: spot .. "@" .. start

local function frameOf(spot: { number }): (CFrame, number)
	local at = groundAt(origin + Vector3.new(spot[1], spot[2], spot[3]))
	local t = Vector3.new(spot[4], 0, spot[5])
	return CFrame.lookAt(at, at + t), spot[6]
end

-- world point s studs along the road and u across it (+u: the right as you ride along it), on the ground
local function on(f: CFrame, s: number, u: number): Vector3
	return groundAt(f.Position + f.LookVector * s + f.RightVector * u)
end

local function build(e: Secrets.Event): Built
	local f, hw = frameOf(spots[e.spot])
	local model = Instance.new("Model")
	model.Name = e.kind
	local b: Built = { model = model, frame = f, hw = hw }
	local rng = Random.new(e.spot * 7 + e.start) -- the same scatter for everyone

	if e.kind == "Roadworks" then -- the right-hand half coned off for 70 studs, hoardings at each end
		for s = -45, 45, 5 do
			local u = if math.abs(s) > 30 then 1 + (math.abs(s) - 30) / 15 * (hw - 2) else 1
			stand(asset("Site_Cone", Vector3.new(1.2, 2.4, 1.2), "ff7a1a", model), on(f, s, u), f.LookVector)
		end
		for _, s in { -30, 30 } do
			stand(asset("Site_Hoarding", Vector3.new(hw - 3, 4, 1), "f4f4f8", model), on(f, s, hw / 2), f.LookVector)
		end
		stand(asset("Site_DirtPile", Vector3.new(8, 3, 8), "8b5a2b", model), on(f, 0, hw / 2), f.LookVector)
		board(model, on(f, -75, hw + 3), -f.LookVector, "ROADWORKS\nAHEAD", "ffb22e")
		board(model, on(f, 75, -hw - 3), f.LookVector, "ROADWORKS\nAHEAD", "ffb22e")
	elseif e.kind == "Breakdown" or e.kind == "Spill" then -- a van on the verge, hazards flashing
		local van = asset("Traffic_Van", Vector3.new(7, 8, 18), "f4f4f8", model)
		local spill = e.kind == "Spill"
		local _, vanSize = van:GetBoundingBox()
		-- on its side for a spill (lifted so the roof edge, not the middle, meets the road), nosed in for a breakdown
		stand(
			van,
			on(f, 0, hw - 3.5),
			f.LookVector,
			if spill
				then CFrame.new(0, vanSize.X / 2, 0) * CFrame.Angles(0, 0, math.rad(90)) * CFrame.new(
					0,
					-vanSize.Y / 2,
					0
				)
				else CFrame.Angles(0, math.rad(8), 0)
		)
		local box, size = van:GetBoundingBox()
		b.lights = {}
		for _, c in { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } } do
			local l = Instance.new("Part")
			l.Size, l.Material, l.Anchored, l.CanCollide, l.CanTouch =
				Vector3.new(0.6, 0.6, 0.3), Enum.Material.Neon, true, false, false
			l.CFrame = box * CFrame.new(c[1] * size.X / 2.2, -size.Y / 4, c[2] * size.Z / 2)
			l.Parent = model
			table.insert(b.lights :: { BasePart }, l)
		end
		local smoke = Instance.new("Smoke")
		smoke.Color, smoke.Opacity, smoke.RiseVelocity, smoke.Size = Color3.new(0.85, 0.85, 0.85), 0.3, 6, 2
		smoke.Parent = (b.lights :: { BasePart })[1]
		local triangle = Instance.new("WedgePart")
		triangle.Size, triangle.Color, triangle.Anchored, triangle.CanTouch =
			Vector3.new(0.3, 2, 2), Color3.fromHex("e8443a"), true, false
		triangle.CFrame = CFrame.lookAt(on(f, -30, hw - 4), on(f, -30, hw - 4) - f.LookVector) * CFrame.new(0, 1, 0)
		triangle.Parent = model
		board(model, on(f, -70, hw + 3), -f.LookVector, if spill then "SPILLED\nLOAD" else "BROKEN\nDOWN", "f4f4f8")
		if spill then -- parcels all over the road, loose: knock them flying
			for _ = 1, 16 do
				local crate = asset("Docks_Crate", Vector3.new(2.4, 2.4, 2.4), "c8955a", model)
				stand(
					crate,
					on(f, rng:NextNumber(-6, 34), rng:NextNumber(-hw + 2, hw - 2)),
					f.LookVector,
					CFrame.Angles(0, rng:NextNumber(0, 6.28), 0)
				)
				for _, p in crate:GetDescendants() do
					if p:IsA("BasePart") then
						p.Anchored = false
						p.CustomPhysicalProperties = PhysicalProperties.new(0.25, 0.4, 0.3)
					end
				end
			end
		end
	else -- Sheep: a flock streaming across the road and back, a dog behind them
		b.flock = {}
		for k = 1, 9 do
			local s = asset("Traffic_Sheep", Vector3.new(3, 3.6, 4.7), "f2efe6", model)
			for _, p in s:GetDescendants() do
				if p:IsA("BasePart") then
					p.CanCollide = false -- they hop out of your way instead of shoving you
				end
			end
			table.insert(b.flock :: { Model }, s)
		end
		b.dog = asset("Traffic_Dog", Vector3.new(1.2, 1.8, 3), "7a4a2a", model)
		board(model, on(f, -70, hw + 3), -f.LookVector, "SHEEP\nCROSSING", "f4f4f8")
		board(model, on(f, 70, -hw - 3), f.LookVector, "SHEEP\nCROSSING", "f4f4f8")
	end
	model.Parent = folder
	return b
end

local function sweep()
	local now = workspace:GetServerTimeNow()
	local focus = camera.Focus.Position
	local live = {}
	for _, e in Secrets.events(now, #spots) do
		local s = spots[e.spot]
		if (origin + Vector3.new(s[1], s[2], s[3]) - focus).Magnitude < DRAW_RADIUS then
			local key = e.spot .. "@" .. e.start
			live[key] = true
			if not built[key] then
				built[key] = build(e)
			end
		end
	end
	for key, b in built do
		if not live[key] then
			b.model:Destroy()
			built[key] = nil
		end
	end
end

local nextSweep = 0
RunService.Heartbeat:Connect(function()
	local clock = os.clock()
	if clock >= nextSweep then
		nextSweep = clock + 0.5
		sweep()
	end
	local now = workspace:GetServerTimeNow()
	local character = Players.LocalPlayer.Character
	local rider = if character then character:GetPivot().Position else Vector3.zero
	local blink = math.floor(clock * 2) % 2 == 0
	for _, b in built do
		for _, l in b.lights or {} do
			l.Color = if blink then Color3.fromHex("ff9a1a") else Color3.fromHex("5a3a10")
		end
		if b.flock then
			-- across and back every 24 s: 10 s crossing, 2 s grazing, each sheep a little behind the last
			local reach = b.hw + 10
			local lead, leadDir = 0, 1
			for k, s in b.flock do
				local t = (now / 24 - k * 0.035) % 1
				local go = if t < 0.42
					then t / 0.42
					elseif t < 0.5 then 1
					elseif t < 0.92 then 1 - (t - 0.5) / 0.42
					else 0
				local dir = if t < 0.5 then 1 else -1
				local u = -reach + go * 2 * reach
				local along = (k % 3 - 1) * 3.5 + math.floor((k - 1) / 3) * 0.8
				local at = b.frame.Position + b.frame.LookVector * along + b.frame.RightVector * u
				local hop = 0.3
				local away = (at - rider) * Vector3.new(1, 0, 1)
				if away.Magnitude < DODGE and away.Magnitude > 0.01 then -- only on this screen
					at += away.Unit * (DODGE - away.Magnitude)
					hop = 2.5
				end
				at = Vector3.new(at.X, b.frame.Position.Y + math.abs(math.sin(now * 9 + k)) * hop, at.Z)
				s:PivotTo(CFrame.lookAt(at, at + b.frame.RightVector * dir))
				if k == #b.flock then
					lead, leadDir = u - dir * 5, dir
				end
			end
			if b.dog then
				local at = b.frame.Position + b.frame.RightVector * lead
				stand(b.dog, at, b.frame.RightVector * leadDir)
			end
		end
	end
end)
