-- The launch delivery on the player's side (Config.Slam): rings round the drop-off, a marker showing where you'd land if you
-- let go now, the flight itself (steered, head first, parcel in your arms) and the landing. The server checks and pays.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local SlamMath = require(Shared:WaitForChild("Slam"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local S = Config.Slam

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local getMoveVector: () -> Vector3 = require(script.Parent:WaitForChild("MoveVector"))

local gui = Instance.new("ScreenGui")
gui.Name = "Slam"
gui.ResetOnSpawn = false
gui.DisplayOrder = 2
gui.Parent = player:WaitForChild("PlayerGui")
local root = Ui.root(gui)

local job: any = nil
local flight: { v: Vector3, t0: number, at: Vector3 }? = nil
local lastLaunch = -math.huge
local savedCollide: { [BasePart]: boolean } = {}

---------------------------------------------------------------------------- the prompt and the callout

local touch = UserInputService.TouchEnabled
local prompt = Ui.make("Frame", {
	Size = UDim2.fromOffset(250, 48),
	Position = UDim2.new(0.5, -125, 1, -150),
	BackgroundColor3 = C.ink,
	BackgroundTransparency = 0.1,
	Visible = false,
	Parent = root,
}, { Ui.corner(6), Ui.make("UIStroke", { Color = C.orange, Thickness = 2 }) })
local promptStroke = prompt:FindFirstChildOfClass("UIStroke") :: UIStroke
local promptText = Ui.text({
	Size = UDim2.new(1, -20, 0, 24),
	Position = UDim2.fromOffset(10, 12),
	Text = "",
	Parent = prompt,
})
local callout = Ui.text({
	Size = UDim2.fromOffset(900, 90),
	Position = UDim2.new(0.5, -450, 0.26, 0),
	Text = "",
	Stroke = 5,
	Visible = false,
	Parent = root,
})
local calloutSub = Ui.text({
	Size = UDim2.fromOffset(700, 30),
	Position = UDim2.new(0.5, -350, 0.26, 92),
	Text = "",
	Visible = false,
	Parent = root,
})
local calls = 0
local function call(text: string, sub: string, colour: Color3)
	calls += 1
	local mine = calls
	callout.Text, callout.TextColor3, callout.Visible = text, colour, true
	calloutSub.Text, calloutSub.Visible = sub, true
	Ui.pop(callout, 0.3)
	task.delay(1.6, function()
		if calls == mine then
			callout.Visible, calloutSub.Visible = false, false
		end
	end)
end

---------------------------------------------------------------------------- the rings, the marker and the arc

local function glow(shape: Enum.PartType, size: Vector3, colour: Color3, transparency: number): Part
	return Ui.make("Part", {
		Name = "SlamAim",
		Shape = shape,
		Size = size,
		Color = colour,
		Material = Enum.Material.Neon,
		Transparency = transparency,
		Anchored = true,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
		CastShadow = false,
	})
end
local GREEN, AMBER = Color3.fromRGB(80, 255, 140), Color3.fromRGB(255, 170, 60)
local rings = {}
for k, ring in S.rings do
	local tone = ({ Color3.fromRGB(255, 220, 70), Color3.fromRGB(255, 120, 60), Color3.fromRGB(235, 70, 80) })[k]
	rings[k] = glow(Enum.PartType.Cylinder, Vector3.new(0.2, ring.radius * 2, ring.radius * 2), tone, 0.35 + k * 0.12)
end
local marker = glow(Enum.PartType.Cylinder, Vector3.new(0.4, 5, 5), AMBER, 0.15)
local arc = {}
for k = 1, 12 do
	arc[k] = glow(Enum.PartType.Ball, Vector3.one * 0.7, Color3.new(1, 1, 1), 0.35)
end
local FLAT = CFrame.Angles(0, 0, math.rad(90))
local function show(parts: { Part }, on: boolean)
	for _, p in parts do
		p.Parent = if on then workspace else nil
	end
end

---------------------------------------------------------------------------- launching

local function mine(): (Model?, BasePart?)
	local folder = workspace:FindFirstChild("Vehicles")
	local model = folder and folder:FindFirstChild(player.Name) :: Model?
	return model, model and model.PrimaryPart
end
local function me(): (Model?, Humanoid?, BasePart?)
	local character = player.Character
	if not character then
		return nil, nil, nil
	end
	return character,
		character:FindFirstChildOfClass("Humanoid"),
		character:FindFirstChild("HumanoidRootPart") :: BasePart?
end
-- Ready to go: on a job a rider can throw themselves at, seated, fast enough, not just done it.
local function ready(): (BasePart?, BasePart?)
	local _, humanoid, rootPart = me()
	local _, body = mine()
	if not job or job.kind ~= "address" or flight or not humanoid or not rootPart or not body then
		return nil, nil
	end
	if not humanoid.SeatPart or body:GetAttribute("Medium") == "air" or os.clock() - lastLaunch < S.cooldown then
		return nil, nil
	end
	local v = body.AssemblyLinearVelocity * Vector3.new(1, 0, 1)
	return if v.Magnitude >= S.minSpeed then body else nil, rootPart
end
local function launch()
	if ready() then
		remote:FireServer("Launch")
	end
end
UserInputService.InputBegan:Connect(function(input, processed)
	if not processed and (input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.ButtonX) then
		launch()
	end
end)
local button: Frame? = nil
if touch then
	local face, holder = Ui.button(root, "LAUNCH", C.orange, UDim2.fromOffset(110, 110), UDim2.new(1, -290, 1, -260))
	for _, h in { face, holder } do
		(h:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(0.5, 0)
	end
	face.Activated:Connect(launch)
	button = holder
end

-- The aim: where you'd come down if you launched right now.
RunService.Heartbeat:Connect(function()
	local body, rootPart = ready()
	local zone = job and job.zonePos
	local near = zone ~= nil
		and rootPart ~= nil
		and ((rootPart.Position - zone) * Vector3.new(1, 0, 1)).Magnitude < S.range
	show(rings, near or (flight ~= nil and zone ~= nil))
	if zone and (near or flight) then
		for k, ring in rings do
			ring.CFrame = CFrame.new(zone + Vector3.new(0, 0.5 - k * 0.1, 0)) * FLAT
		end
	end
	local on = near and body ~= nil and rootPart ~= nil
	if button then
		button.Visible = on
	end
	show(arc, on)
	marker.Parent = if on then workspace else nil
	if not on then
		prompt.Visible = false
		return
	end
	local from, v = (rootPart :: BasePart).Position, SlamMath.velocity((body :: BasePart).AssemblyLinearVelocity)
	local at, t = SlamMath.land(from, v, zone.Y)
	local off = ((at - zone) * Vector3.new(1, 0, 1)).Magnitude
	-- (steering makes up a fair bit, so it's worth going a little outside the rings)
	local good = off < S.rings[#S.rings].radius
	prompt.Visible = not touch and off < S.rings[#S.rings].radius * 2.5 -- not while you'd miss by a street
	local tone = if good then GREEN else AMBER
	marker.CFrame, marker.Color = CFrame.new(at + Vector3.new(0, 0.8, 0)) * FLAT, tone
	for k, dot in arc do
		local s = t * k / (#arc + 1)
		dot.CFrame = CFrame.new(from + v * s - Vector3.yAxis * 0.5 * S.gravity * s * s)
		dot.Color = tone
	end
	promptText.Text = if good then "F   LAUNCH NOW!" else "F   LAUNCH"
	promptText.TextColor3 = if good then GREEN else C.text
	promptStroke.Color = if good then GREEN else C.orange
end)

---------------------------------------------------------------------------- the flight

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude

local function touchDown(at: Vector3)
	local f = flight
	local character, _, rootPart = me()
	flight = nil
	if not f or not character or not rootPart then
		return
	end
	remote:FireServer("Landed", at)
	-- limp from here: skid and tumble on what speed is left
	for _, p in character:GetDescendants() do
		if p:IsA("BasePart") and p ~= rootPart then
			savedCollide[p] = p.CanCollide
			p.CanCollide = true
		end
	end
	rootPart.AssemblyLinearVelocity = Vector3.new(f.v.X * 0.35, 14, f.v.Z * 0.35)
	rootPart.AssemblyAngularVelocity = rootPart.CFrame.RightVector * -9
	Audio.play("thud")
end

RunService.PreSimulation:Connect(function(dt: number)
	local f = flight
	local character, _, rootPart = me()
	if not f or not character or not rootPart then
		flight = nil
		return
	end
	local flat = f.v * Vector3.new(1, 0, 1)
	local ahead = if flat.Magnitude > 1 then flat.Unit else rootPart.CFrame.UpVector * Vector3.new(1, 0, 1)
	local move = getMoveVector()
	local push = ahead:Cross(Vector3.yAxis) * move.X - ahead * move.Z
	if push.Magnitude > 1 then
		push = push.Unit
	end
	f.v += (push * S.steer - Vector3.yAxis * S.gravity) * dt
	-- what's in the way in the next step or so: the ground, a wall, a roof
	local parcels, vehicle = workspace:FindFirstChild("Parcels"), mine()
	params.FilterDescendantsInstances = { character, parcels :: Instance, vehicle :: Instance }
	local reach = f.v * dt * 2
	local hit = workspace:Raycast(rootPart.Position, reach + reach.Unit * 2.5, params)
	local stopped = os.clock() - f.t0 > 0.25 and (rootPart.Position - f.at).Magnitude < f.v.Magnitude * dt * 0.2
	f.at = rootPart.Position
	if hit or stopped or os.clock() - f.t0 > S.maxTime then
		touchDown(if hit then hit.Position else rootPart.Position)
		return
	end
	rootPart.AssemblyLinearVelocity = f.v
	rootPart.AssemblyAngularVelocity = Vector3.zero
	-- head first along the path, rolling into a turn
	local nose = f.v.Unit
	local side = nose:Cross(Vector3.yAxis).Unit
	rootPart.CFrame = CFrame.fromMatrix(rootPart.Position, side, nose) * CFrame.Angles(0, -move.X * 0.5, 0)
	if player:GetAttribute("Motion") ~= false then
		camera.FieldOfView += (88 - camera.FieldOfView) * math.min(1, dt * 6)
	end
end)

local function onMessage(kind: string, data: any)
	if kind == "Job" then
		job = data
	elseif kind == "Stop" then
		if job then
			job = table.clone(job) -- (Courier.client keeps its own copy of the message)
			job.zonePos = data.zonePos
		end
	elseif kind == "Delivered" or kind == "Offers" then
		job = nil
	elseif kind == "Slam" then
		local _, humanoid, rootPart = me()
		if not humanoid or not rootPart then
			return
		end
		lastLaunch = os.clock()
		humanoid:ChangeState(Enum.HumanoidStateType.Physics)
		rootPart.CFrame += Vector3.new(0, 2, 0) -- clear of the handlebars
		flight = { v = data, t0 = os.clock(), at = rootPart.Position }
		camera.CameraSubject = humanoid
		Audio.play("launch")
		Audio.play("whistleUp")
		call("GERONIMO!", if touch then "Steer with the stick" else "Steer with WASD", C.orange)
	elseif kind == "SlamDown" then
		if data.name then
			call(
				data.name .. "!",
				`{data.flown} m flight  ·  {data.off} m from the middle`,
				if data.off <= 1 then C.gold else C.green
			)
			Audio.play("cheer")
			if data.off <= 1 then
				Audio.play("tada")
			end
		else
			Audio.play("splat")
			Audio.play("lost")
			call("MISSED!", `{data.off} m off. The parcel took that badly`, C.red)
		end
	elseif kind == "Recover" then
		flight = nil
		for p, was in savedCollide do
			if p.Parent then
				p.CanCollide = was
			end
		end
		table.clear(savedCollide)
	end
end
remote.OnClientEvent:Connect(onMessage)
