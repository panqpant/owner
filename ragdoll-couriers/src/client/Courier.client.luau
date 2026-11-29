-- Ragdoll Couriers (client): drives the vehicle, plays the ragdoll, and runs the HUD and menus (built
-- from Ui.luau's pieces).
-- The scooter is a raycast "hover" vehicle: four suspension rays, arcade grip and steering.
-- That keeps the feel fully tunable from Config instead of fighting wheel constraints.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ContextActionService = game:GetService("ContextActionService")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local Handling = require(ReplicatedStorage.Shared:WaitForChild("Handling"))
local Shop = require(ReplicatedStorage.Shared:WaitForChild("Shop"))
local Items = require(ReplicatedStorage.Shared:WaitForChild("Items"))
local ItemIcons = require(ReplicatedStorage.Shared:WaitForChild("ItemIcons"))
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local player = Players.LocalPlayer
local controls = require(player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule")):GetControls()
local camera = workspace.CurrentCamera

local presetIndex = Config.DefaultPreset
local tune = Config.Presets[presetIndex]
local ragdolled = false
local gasHeld, brakeHeld = false, false
local job: any? = nil -- the Job message from the server (plus startedAt)
local cleanCombo = 0

---------------------------------------------------------------------------- HUD

local Ui = require(script.Parent:WaitForChild("Ui"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local UiIcons = require(ReplicatedStorage.Shared:WaitForChild("UiIcons"))
Ui.onClick = function()
	Audio.play("click", 1, 0.5)
end
local C = Ui.colour
local make = Ui.make

local gui = make("ScreenGui", {
	Name = "CourierHud",
	ResetOnSpawn = false,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = player:WaitForChild("PlayerGui"),
})
local root = Ui.root(gui)

-- coins (top left)
local coinPill = make("Frame", {
	Size = UDim2.fromOffset(230, 50),
	Position = UDim2.fromOffset(16, 14),
	BackgroundColor3 = C.dark,
	BackgroundTransparency = 0.1,
	Parent = root,
}, { Ui.corner(25), Ui.outline(3) })
Ui.coin(coinPill, 34, UDim2.fromOffset(9, 8))
local coinsLabel = Ui.text({
	Size = UDim2.new(1, -60, 0, 36),
	Position = UDim2.fromOffset(52, 7),
	Text = "0",
	TextXAlignment = Enum.TextXAlignment.Left,
	Parent = coinPill,
})

-- level badge and XP bar
local levelBadge = make("Frame", {
	Size = UDim2.fromOffset(46, 46),
	Position = UDim2.fromOffset(16, 72),
	BackgroundColor3 = C.blue,
	Parent = root,
}, { Ui.corner(23), Ui.outline(3, Color3.new(1, 1, 1)) })
local levelLabel =
	Ui.text({ Size = UDim2.fromScale(0.8, 0.8), Position = UDim2.fromScale(0.1, 0.1), Text = "1", Parent = levelBadge })
local xpFill, xpLabel = Ui.bar(root, UDim2.fromOffset(170, 24), UDim2.fromOffset(70, 83), C.blue)

local function commas(n: number): string
	local s = tostring(math.floor(n))
	while true do
		local k
		s, k = string.gsub(s, "^(-?%d+)(%d%d%d)", "%1,%2")
		if k == 0 then
			return s
		end
	end
end

-- The next thing you're working towards (a vehicle or a district), always on screen.
local function nextUnlock(level: number): (number?, string?)
	local at, names = math.huge, {}
	local function consider(l: number, name: string)
		if l > level and l <= at then
			if l < at then
				at, names = l, {}
			end
			table.insert(names, name)
		end
	end
	for _, id in Config.VehicleOrder do
		consider(Config.Vehicles[id].level, Config.Vehicles[id].name)
	end
	for _, d in Config.Districts do
		consider(d.level, d.label or d.name)
	end
	if at == math.huge then
		return nil, nil
	end
	return at, table.concat(names, " + ")
end
local nextChip = Ui.text({
	Size = UDim2.fromOffset(300, 22),
	Position = UDim2.fromOffset(18, 122),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	TextColor3 = C.gold,
	Parent = root,
})

local function showLevel()
	local at, what = nextUnlock(player:GetAttribute("Level") or 1)
	nextChip.Text = if at then `NEXT: {string.upper(what :: string)} AT LEVEL {at}` else "EVERYTHING UNLOCKED!"
	local into = player:GetAttribute("XpInto") or 0
	local need = player:GetAttribute("XpNeed") or 1
	levelLabel.Text = tostring(player:GetAttribute("Level") or 1)
	xpLabel.Text = `{commas(into)} / {commas(need)} XP`
	TweenService:Create(xpFill, TweenInfo.new(0.5), { Size = UDim2.fromScale(math.clamp(into / need, 0, 1), 1) }):Play()
end
showLevel()
for _, a in { "Level", "XpInto", "XpNeed" } do
	player:GetAttributeChangedSignal(a):Connect(showLevel)
end

-- the job card (top centre): what you're carrying, where to, its condition, distance and par
local card = Ui.card(root, UDim2.fromOffset(420, 96), UDim2.new(0.5, -210, 0, 12))
card.Visible = false
local cardIcon: Instance? = nil
local jobLabel = Ui.text({
	Size = UDim2.new(1, -110, 0, 28),
	Position = UDim2.fromOffset(98, 8),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	Parent = card,
}, true)
local barFill, condLabel = Ui.bar(card, UDim2.new(1, -110, 0, 22), UDim2.fromOffset(98, 40), C.green)
local cardTags = Ui.row(card, UDim2.fromOffset(200, 20), UDim2.new(1, -206, 0, 70))
local distLabel = Ui.text({
	Size = UDim2.new(1, -310, 0, 20),
	Position = UDim2.fromOffset(98, 69),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	TextColor3 = Color3.fromRGB(90, 90, 100),
	Parent = card,
}, true)

local function showJobCard(data: any?)
	if cardIcon then
		cardIcon:Destroy()
		cardIcon = nil
	end
	for _, t in cardTags:GetChildren() do
		if t:IsA("Frame") then
			t:Destroy()
		end
	end
	card.Visible = data ~= nil
	if not data then
		return
	end
	local colour = Ui.rarity[data.rarity] or Ui.rarity.Common
	cardIcon = Ui.itemIcon(card, data.itemId, data.name, colour, UDim2.fromOffset(76, 76), UDim2.fromOffset(10, 10))
	jobLabel.Text = `{data.name}  >  {data.label or data.to}`
	if data.fragile then
		Ui.pill(cardTags, "FRAGILE", C.orange, 20)
	end
	if data.kind == "customer" then
		Ui.pill(cardTags, "ON FOOT", C.green, 20)
	end
	Ui.pop(card)
end

-- popups: big words in the middle of the screen (crashes, bonuses, level ups)
local popup = Ui.text({
	Size = UDim2.new(0, 900, 0, 80),
	Position = UDim2.new(0.5, -450, 0.3, 0),
	Text = "",
	Visible = false,
	Stroke = 4,
	ZIndex = 20,
	Parent = root,
})
local subPopup = Ui.text({
	Size = UDim2.new(0, 700, 0, 34),
	Position = UDim2.new(0.5, -350, 0.3, 84),
	Text = "",
	Visible = false,
	ZIndex = 20,
	Parent = root,
})

-- menu buttons (right side): round, colour-coded, labelled
local menu = make("Frame", {
	Size = UDim2.fromOffset(80, 470),
	Position = UDim2.new(1, -96, 0, 90),
	BackgroundTransparency = 1,
	Parent = root,
})
-- a column of buttons; on short screens it wraps into more columns, clear of the thumb buttons
local menuGrid = make("UIGridLayout", {
	CellSize = UDim2.fromOffset(80, 78),
	CellPadding = UDim2.fromOffset(4, 8),
	FillDirection = Enum.FillDirection.Vertical,
	SortOrder = Enum.SortOrder.LayoutOrder,
	Parent = menu,
})
Ui.onResize(function(_, height)
	local rows = math.max(2, math.floor((height - 90 - (if Ui.touch then 220 else 20)) / 86))
	local cols = math.ceil(7 / rows)
	menuGrid.FillDirectionMaxCells = rows
	menu.Size = UDim2.fromOffset(cols * 84, rows * 86)
	menu.Position = UDim2.new(1, -16 - cols * 84, 0, 90)
end)
local menuCount = 0
local function menuButton(label: string, colour: Color3, icon: string, letter: string): (TextButton, Frame)
	menuCount += 1
	local slot = make(
		"Frame",
		{ Size = UDim2.fromOffset(80, 78), BackgroundTransparency = 1, LayoutOrder = menuCount, Parent = menu }
	)
	local face, holder = Ui.button(slot, letter, colour, UDim2.fromOffset(58, 58), UDim2.fromOffset(11, 0)) -- ~42 px on a phone
	holder:FindFirstChildOfClass("UICorner").CornerRadius = UDim.new(0, 29);
	(face:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(0, 29)
	if Ui.icon(face, "menu_" .. icon, UDim2.fromScale(0.8, 0.8), UDim2.fromScale(0.1, 0.06)) then
		(face:FindFirstChildOfClass("TextLabel") :: TextLabel).Visible = false -- the picture replaces the letter
	end
	Ui.text({ Size = UDim2.new(1, 0, 0, 20), Position = UDim2.fromOffset(0, 58), Text = label, Parent = slot })
	return face, slot
end
local jobsButton, jobsSlot = menuButton("JOBS", C.green, "jobs", "!")
local garageButton, garageSlot = menuButton("GARAGE", C.orange, "garage", "G")
local storeButton, storeSlot = menuButton("STORE", C.pink, "store", "$")
local dexButton, dexSlot = menuButton("DEX", C.teal, "dex", "D")
local dailyButton, dailySlot = menuButton("DAILY", C.gold, "daily", "*")
local settingsButton = menuButton("SETTINGS", C.purple, "settings", "S")
local resetButton = menuButton("RESET", C.grey, "reset", "R")
jobsSlot.Visible = false
-- New players see only what they need: the menus appear after the first delivery (a little reveal).
local function revealMenus(animate: boolean)
	local open = (player:GetAttribute("Deliveries") or 0) >= 1
	for _, slot in { garageSlot, storeSlot, dexSlot, dailySlot } do
		if open and animate and not slot.Visible then
			task.delay(3, function() -- after the Delivered screen has had its moment
				Ui.pop(slot, 0.4)
			end)
		end
		slot.Visible = open
	end
end
revealMenus(false)
player:GetAttributeChangedSignal("Deliveries"):Connect(function()
	revealMenus(true)
end)
-- the handling feel is saved with the player (attribute Feel, set by the server)
local function applyFeel()
	local f = player:GetAttribute("Feel")
	if type(f) == "number" and Config.Presets[f] then
		presetIndex = f
		tune = Config.Presets[f]
	end
end
applyFeel()
player:GetAttributeChangedSignal("Feel"):Connect(applyFeel)
resetButton.Activated:Connect(function()
	remote:FireServer("Reset")
end)
UserInputService.InputBegan:Connect(function(input, processed)
	if not processed and input.KeyCode == Enum.KeyCode.R then
		remote:FireServer("Reset")
	end
end)

-- Big thumb buttons on phones (plan: mobile first). Keyboard and gamepad use the normal move input.
if UserInputService.TouchEnabled then
	local function thumb(label: string, colour: Color3, size: number, pos: UDim2, set: (boolean) -> ())
		local face, holder = Ui.button(root, label, colour, UDim2.fromOffset(size, size), pos)
		holder:FindFirstChildOfClass("UICorner").CornerRadius = UDim.new(0, size // 2);
		(face:FindFirstChildOfClass("UICorner") :: UICorner).CornerRadius = UDim.new(0, size // 2)
		face.InputBegan:Connect(function(i)
			if i.UserInputType == Enum.UserInputType.Touch then
				set(true)
			end
		end)
		face.InputEnded:Connect(function(i)
			if i.UserInputType == Enum.UserInputType.Touch then
				set(false)
			end
		end)
	end
	thumb("GO", C.green, 140, UDim2.new(1, -170, 1, -180), function(on)
		gasHeld = on
	end)
	thumb("STOP", C.red, 100, UDim2.new(1, -290, 1, -130), function(on)
		brakeHeld = on
	end)
end

task.spawn(function()
	local coins = player:WaitForChild("leaderstats"):WaitForChild("Coins") :: IntValue
	local shown = coins.Value
	coinsLabel.Text = commas(shown)
	coins.Changed:Connect(function()
		-- count up to the new total
		local from, to = shown, coins.Value
		shown = to
		if to > from then
			Audio.play("coin", 1, 0.45)
		end
		local t0 = os.clock()
		while os.clock() - t0 < 0.6 and shown == to do
			coinsLabel.Text = commas(from + (to - from) * (os.clock() - t0) / 0.6)
			task.wait()
		end
		if shown == to then
			coinsLabel.Text = commas(to)
		end
	end)
end)

---------------------------------------------------------------------------- juice

local shake = 0
RunService:BindToRenderStep("CourierShake", Enum.RenderPriority.Camera.Value + 1, function(dt)
	if shake > 0.01 then
		local r = Random.new()
		camera.CFrame *= CFrame.Angles(r:NextNumber(-1, 1) * shake * 0.03, r:NextNumber(-1, 1) * shake * 0.03, 0)
		shake = math.max(0, shake - dt * 4)
	end
end)

local popupToken = 0
local function showPopup(main: string, sub: string?, color: Color3?, seconds: number?)
	popupToken += 1
	local token = popupToken
	popup.Text = main
	popup.TextColor3 = color or Color3.new(1, 1, 1)
	popup.Visible = true
	Ui.pop(popup)
	subPopup.Text = sub or ""
	subPopup.Visible = sub ~= nil
	task.delay(seconds or 2, function()
		if token == popupToken then
			popup.Visible = false
			subPopup.Visible = false
		end
	end)
end

local CRASH_WORDS = { "OOF!", "BONK!", "YEET!", "SPLAT!", "WHOOPS!" }

---------------------------------------------------------------------------- vehicle lookup

local function myVehicle(): (Model?, BasePart?, Seat?)
	local folder = workspace:FindFirstChild("Vehicles")
	local model = folder and folder:FindFirstChild(player.Name)
	if not model then
		return nil
	end
	return model, model:FindFirstChild("Body") :: BasePart?, model:FindFirstChild("Seat") :: Seat?
end

local function myHumanoid(): Humanoid?
	return player.Character and player.Character:FindFirstChildOfClass("Humanoid")
end

local function seated(): boolean
	local humanoid = myHumanoid()
	local _, _, seat = myVehicle()
	return humanoid ~= nil and seat ~= nil and humanoid.SeatPart == seat
end

-- Chase camera, the gentle way: Roblox's own camera stays in charge, but while you drive forwards and
-- haven't touched the camera for a moment, it swings round behind the vehicle. Drag to look around as usual.
local lastManual = 0
UserInputService.InputChanged:Connect(function(input, processed)
	local dragging = input.UserInputType == Enum.UserInputType.MouseMovement
		and UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2)
	if dragging or (input.UserInputType == Enum.UserInputType.Touch and not processed) then
		lastManual = os.clock()
	end
end)
RunService:BindToRenderStep("CourierChase", Enum.RenderPriority.Camera.Value + 2, function(dt)
	local _, body = myVehicle()
	if not body or ragdolled or not seated() or os.clock() - lastManual < 1.5 then
		return
	end
	local forward = body.AssemblyLinearVelocity:Dot(body.CFrame.LookVector)
	local focus = camera.Focus.Position
	local offset = (camera.CFrame.Position - focus) * Vector3.new(1, 0, 1)
	local behind = -body.CFrame.LookVector * Vector3.new(1, 0, 1)
	if forward < 8 or offset.Magnitude < 1 or behind.Magnitude < 0.1 then
		return -- slow, reversing, first person, or pointing straight up
	end
	local from, to = offset.Unit, behind.Unit
	local angle = math.atan2(from:Cross(to).Y, from:Dot(to)) -- signed turn about world up
	local step = angle * math.min(1, dt * 2.5 * math.clamp(forward / 40, 0.3, 1))
	camera.CFrame = CFrame.new(focus) * CFrame.Angles(0, step, 0) * CFrame.new(-focus) * camera.CFrame
end)

-- Jumping out of the seat by accident ruins a run on a phone, so block it while riding.
ContextActionService:BindActionAtPriority("CourierNoJump", function()
	return if seated() and not ragdolled then Enum.ContextActionResult.Sink else Enum.ContextActionResult.Pass
end, false, Enum.ContextActionPriority.High.Value, Enum.PlayerActions.CharacterJump)
RunService.RenderStepped:Connect(function()
	local touchGui = player.PlayerGui:FindFirstChild("TouchGui")
	local jump = touchGui and touchGui:FindFirstChild("JumpButton", true)
	if jump then
		(jump :: GuiObject).Visible = not seated()
	end
end)

---------------------------------------------------------------------------- driving physics

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude

RunService.PreSimulation:Connect(function(dt)
	local model, body = myVehicle()
	if not model or not body or ragdolled or not seated() then
		return
	end
	rayParams.FilterDescendantsInstances =
		{ model, player.Character :: Instance, workspace:FindFirstChild("Parcels") :: Instance }

	-- this vehicle's handling: the Feel preset x the vehicle x its upgrades (set by the server on Body)
	local upgrades = {}
	for key in Config.Upgrades do
		upgrades[key] = body:GetAttribute("Upgrade_" .. key)
	end
	tune = Handling.tune(presetIndex, body:GetAttribute("Vehicle") or "Scooter", upgrades)
	local boostUntil = body:GetAttribute("BoostUntil") :: number?
	if boostUntil and workspace:GetServerTimeNow() < boostUntil then
		tune.maxSpeed *= Config.Products.RocketBoost.speed
		tune.accel *= Config.Products.RocketBoost.speed
	end

	-- spin the wheels with the forward speed
	local forward = body.AssemblyLinearVelocity:Dot(body.CFrame.LookVector)
	for _, motor in body:GetChildren() do
		if motor:IsA("Motor6D") and motor.Part1 then
			local radius = math.max(0.3, (motor.Part1 :: BasePart).Size.Y / 2)
			local angle = ((motor:GetAttribute("Angle") or 0) :: number) - forward * dt / radius
			motor:SetAttribute("Angle", angle % (2 * math.pi))
			motor.Transform = CFrame.Angles(angle, 0, 0) -- wheels' axles are their X axis
		end
	end

	local mass = body.AssemblyMass
	local g = workspace.Gravity
	local rh = (body:GetAttribute("RideHeight") or Config.RideHeight) :: number
	local k = (mass * g / 4) / (0.4 * rh) * tune.stiffness -- per ray; rests at ~40% compression
	local c = tune.damping * 2 * math.sqrt(k * mass / 4)
	local cf = body.CFrame
	local up = cf.UpVector

	local grounded = 0
	local normal = Vector3.zero
	for i = 1, 4 do
		local a = body:FindFirstChild("Ray" .. i) :: Attachment
		local origin = a.WorldPosition
		local hit = workspace:Raycast(origin, -up * (rh + 0.6), rayParams)
		if hit then
			local compression = rh - hit.Distance
			if compression > 0 then
				local vUp = body:GetVelocityAtPosition(origin):Dot(up)
				local force = math.max(0, k * compression - c * vUp)
				body:ApplyImpulseAtPosition(up * force * dt, origin)
			end
			grounded += 1
			normal += hit.Normal
		end
	end

	local move = controls:GetMoveVector()
	local throttle = if gasHeld then 1 elseif brakeHeld then -1 else -move.Z
	local steer = move.X
	local v = body.AssemblyLinearVelocity
	local av = body.AssemblyAngularVelocity
	local look, right = cf.LookVector, cf.RightVector

	if grounded > 0 then
		local frac = grounded / 4
		local vf = v:Dot(look)
		local vl = v:Dot(right)
		local dvF
		if throttle > 0.05 then
			dvF = if vf < 0
				then math.min(tune.brake * dt, -vf)
				else math.clamp(tune.maxSpeed * throttle - vf, -tune.brake * dt, tune.accel * dt)
		elseif throttle < -0.05 then
			dvF = if vf > 1
				then -math.min(tune.brake * dt, vf)
				else math.max(-tune.accel * dt, -tune.reverseSpeed * -throttle - vf)
		else
			dvF = -math.sign(vf) * math.min(math.abs(vf), 8 * dt) -- coasting drag
		end
		local dvL = -vl * math.min(1, tune.grip * dt)
		body.AssemblyLinearVelocity = v + look * dvF * frac + right * dvL * frac

		-- Steering: blend the yaw rate toward the target; no steering when stopped.
		local yaw = av:Dot(up)
		local target = -steer * tune.turnRate * math.clamp(math.abs(vf) / 12, 0, 1) * math.sign(vf)
		av += up * ((target - yaw) * math.min(1, 10 * dt))
	end

	-- Self-righting toward the ground (or straight up in the air). Past the limit it gives up: you fall.
	local targetUp = if grounded > 0 then normal.Unit else Vector3.yAxis
	local axis = up:Cross(targetUp)
	local angle = math.asin(math.clamp(axis.Magnitude, 0, 1))
	if math.deg(angle) < tune.uprightLimit then
		local nonYaw = av - up * av:Dot(up)
		local correct = if axis.Magnitude > 1e-4 then axis.Unit * angle * tune.upright else Vector3.zero
		av = av - nonYaw + nonYaw:Lerp(correct, math.min(1, dt * (if grounded > 0 then 6 else 2)))
	end
	body.AssemblyAngularVelocity = av

	-- Speed FOV: feels faster without being faster.
	camera.FieldOfView += ((70 + math.min(v.Magnitude, 80) * 0.18) - camera.FieldOfView) * math.min(1, dt * 4)
end)

---------------------------------------------------------------------------- guide + parcel label

local guideBeam: Beam? = nil
local guideA0: Attachment? = nil
local parcelGui: BillboardGui? = nil

local beacon: Beam? = nil
local function updateGuide()
	local _, body = myVehicle()
	if not job or not body then
		if guideBeam then
			guideBeam.Enabled = false
		end
		if beacon then
			beacon.Enabled = false
		end
		return
	end
	if not guideA0 or guideA0.Parent ~= body then
		if guideA0 then
			guideA0:Destroy()
		end
		guideA0 = make("Attachment", { Position = Vector3.new(0, 3, 0), Parent = body })
	end
	local zone = job.zone
	local a1 = zone:FindFirstChild("GuideTarget") :: Attachment?
		or make("Attachment", { Name = "GuideTarget", Parent = zone })
	local top = zone:FindFirstChild("GuideTop") :: Attachment?
		or make("Attachment", { Name = "GuideTop", Parent = zone })
	top.WorldPosition = zone.Position + Vector3.new(0, 160, 0) -- straight up, whichever way the zone part is turned
	if not guideBeam then
		guideBeam = make("Beam", {
			Color = ColorSequence.new(Color3.fromRGB(90, 255, 140)),
			LightEmission = 1,
			Width0 = 0.6,
			Width1 = 0.6,
			FaceCamera = true,
			Transparency = NumberSequence.new(0.3),
			Parent = workspace,
		})
		-- everyone gets a pillar of light over the drop-off; the Auto-Route pass adds the line from you to it
		beacon = make("Beam", {
			Color = ColorSequence.new(Color3.fromRGB(90, 255, 140)),
			LightEmission = 1,
			Width0 = 5,
			Width1 = 1,
			FaceCamera = true,
			Transparency = NumberSequence.new(0.15, 1),
			Parent = workspace,
		})
	end
	local beam = guideBeam :: Beam
	beam.Attachment0, beam.Attachment1 = guideA0, a1
	beam.Enabled = player:GetAttribute("Pass_AutoRoute") == true
	local pillar = beacon :: Beam
	pillar.Attachment0, pillar.Attachment1, pillar.Enabled = a1, top, true
	local left = math.max(0, math.floor((job.par or 0) - (os.clock() - (job.startedAt or os.clock()))))
	distLabel.Text = math.floor((body.Position - zone.Position).Magnitude / 3.6)
		.. " m to go  ·  par "
		.. string.format("%d:%02d", left // 60, left % 60)
end

local function attachParcelGui()
	local parcels = workspace:FindFirstChild("Parcels")
	local parcel = parcels and parcels:FindFirstChild(player.Name) :: BasePart?
	if not parcel then
		return
	end
	if parcelGui and parcelGui.Parent == parcel then
		return
	end
	if parcelGui then
		parcelGui:Destroy()
	end
	local bb = make(
		"BillboardGui",
		{ Size = UDim2.fromOffset(90, 40), StudsOffset = Vector3.new(0, 2.5, 0), AlwaysOnTop = true, Parent = parcel }
	)
	local label = Ui.text({ Size = UDim2.fromScale(1, 1), Text = "100%", Stroke = 3, Parent = bb })
	local function show()
		local cond = parcel:GetAttribute("Condition") or 100
		label.Text = cond .. "%"
		label.TextColor3 = if cond > 60
			then Color3.fromRGB(120, 255, 140)
			elseif cond > 25 then Color3.fromRGB(255, 210, 80)
			else Color3.fromRGB(255, 80, 80)
		barFill.Size = UDim2.fromScale(math.clamp(cond / 100, 0, 1), 1)
		barFill.BackgroundColor3 = label.TextColor3
		condLabel.Text = cond .. "%"
	end
	show()
	parcel:GetAttributeChangedSignal("Condition"):Connect(show)
	parcelGui = bb
end

RunService.Heartbeat:Connect(function()
	updateGuide()
	attachParcelGui()
end)

---------------------------------------------------------------------------- screens

local savedCollide: { [BasePart]: boolean } = {}
player.CharacterAdded:Connect(function()
	ragdolled = false
	table.clear(savedCollide)
end)

local pendingOffers: { any }? = nil -- the board waiting for you (reopened from the JOBS button)
local resultOpen = false

local function refreshJobsButton()
	jobsSlot.Visible = pendingOffers ~= nil and job == nil
end

-- The job board: three cards, rarity-coloured. A vehicle-locked offer says which vehicle it needs:
-- if you own it, taking the job switches you into it; if not, the card is greyed out.
local showBoard: (offers: { any }) -> ()
local function backToBoard()
	if pendingOffers and not job and not resultOpen then
		showBoard(pendingOffers)
	end
end

local lastReroll = -math.huge -- the server enforces Config.RerollSeconds; this just keeps the button honest
showBoard = function(offers: { any })
	local s = Ui.screen(root, "PICK A JOB")
	local n = #offers -- 3, or 4 with the +1 Job Offer pass
	local width, gap = if n > 3 then 280 else 300, if n > 3 then 18 else 30
	local left = 640 - (n * width + (n - 1) * gap) / 2
	for k, o in offers do
		local colour = Ui.rarity[o.rarity] or Ui.rarity.Common
		local locked = o.needs ~= nil and not o.owned
		local c = Ui.card(s, UDim2.fromOffset(width, 400), UDim2.fromOffset(left + (k - 1) * (width + gap), 100))
		-- header: rarity colour, item name
		local head = make(
			"Frame",
			{ Size = UDim2.new(1, 0, 0, 52), BackgroundColor3 = colour, Parent = c },
			{ Ui.corner(14) }
		)
		make("Frame", {
			Size = UDim2.new(1, 0, 0, 16),
			Position = UDim2.new(0, 0, 1, -16),
			BackgroundColor3 = colour,
			BorderSizePixel = 0,
			Parent = head,
		})
		Ui.text({
			Size = UDim2.new(1, -20, 0, 38),
			Position = UDim2.fromOffset(10, 7),
			Text = string.upper(o.name),
			Parent = head,
		})
		Ui.itemIcon(c, o.itemId, o.name, colour, UDim2.fromOffset(120, 120), UDim2.new(0.5, -60, 0, 62), false)
		Ui.text(
			{ Size = UDim2.new(1, -20, 0, 24), Position = UDim2.fromOffset(10, 188), Text = o.label, Parent = c },
			true
		)
		Ui.text({
			Size = UDim2.new(1, -20, 0, 18),
			Position = UDim2.fromOffset(10, 212),
			Text = `{o.distance} m`,
			TextColor3 = Color3.fromRGB(110, 110, 120),
			Parent = c,
		}, true)
		Ui.coin(c, 34, UDim2.new(0.5, -70, 0, 236))
		Ui.text({
			Size = UDim2.fromOffset(110, 40),
			Position = UDim2.new(0.5, -32, 0, 233),
			Text = commas(o.pay),
			TextColor3 = C.gold,
			TextXAlignment = Enum.TextXAlignment.Left,
			Stroke = 3,
			Parent = c,
		})
		local tags = Ui.row(c, UDim2.new(1, -16, 0, 24), UDim2.fromOffset(8, 280), true)
		Ui.pill(tags, string.upper(o.rarity), colour)
		if o.kind == "customer" then
			Ui.pill(tags, "ON FOOT", C.green)
		elseif o.fragile then
			Ui.pill(tags, "FRAGILE", C.orange)
		end
		if o.featured then
			Ui.pill(tags, "x3 TODAY", C.pink)
		end
		if o.new then
			Ui.pill(tags, "NEW", C.teal)
		end
		if o.event then
			Ui.pill(tags, string.upper(string.match(o.event, "^%S+") or o.event) .. " x2", C.red) -- "HOLIDAY x2": short, the row is narrow
		end
		local label, btnColour = "TAKE JOB", C.green
		if o.needs and o.owned then
			label, btnColour = "TAKE: " .. string.upper(o.needsName), C.blue
		end
		local take, takeHolder = Ui.button(c, label, btnColour, UDim2.new(1, -40, 0, 54), UDim2.new(0, 20, 1, -66))
		takeHolder.ZIndex = 3 -- above the locked shade
		if o.needs then
			-- the reason it's special, right above the button
			local why = Ui.row(c, UDim2.new(1, -16, 0, 22), UDim2.fromOffset(8, 308), true)
			why.ZIndex = 3
			Ui.pill(
				why,
				if locked
					then "LOCKED: NEEDS " .. string.upper(o.needsName)
					else "SWITCHES TO " .. string.upper(o.needsName),
				if locked then C.red else C.blue
			)
		end
		if locked then
			Ui.disable(take, "BUY IN GARAGE")
			make("Frame", {
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = C.ink,
				BackgroundTransparency = 0.55,
				ZIndex = 2,
				Parent = c,
			}, { Ui.corner(14) })
		else
			take.Activated:Connect(function()
				Ui.close()
				remote:FireServer("Pick", k)
			end)
		end
		Ui.pop(c, 0.2 + k * 0.05)
	end
	local cooldown = math.ceil(Config.RerollSeconds - (os.clock() - lastReroll))
	local reroll = Ui.button(
		s,
		if cooldown > 0 then `NEW JOBS IN {cooldown}s` else "NEW JOBS",
		C.blue,
		UDim2.fromOffset(260, 54),
		UDim2.new(0.5, -130, 0, 520)
	)
	if cooldown > 0 then
		Ui.disable(reroll)
	else
		reroll.Activated:Connect(function()
			lastReroll = os.clock()
			remote:FireServer("Reroll")
		end)
	end
end

jobsButton.Activated:Connect(backToBoard)

-- The garage: vehicles down the left; the selected one's stats, its button, and the upgrades on the right.
local garageSelected: string? = nil
local UPGRADE_ORDER = { "engine", "suspension", "brakes", "padding", "cargo" }
local STATS = {
	{
		"Speed",
		C.red,
		function(v)
			return v.speed
		end,
	},
	{
		"Acceleration",
		C.orange,
		function(v)
			return v.accel
		end,
	},
	{
		"Handling",
		C.blue,
		function(v)
			return (v.turn + v.grip) / 2
		end,
	},
	{
		"Toughness",
		C.green,
		function(v)
			return (v.upright + v.crashResist) / 2
		end,
	},
	{
		"Protection",
		C.purple,
		function(v)
			return v.protect
		end,
	},
}
local statMax = {}
for k, stat in STATS do
	statMax[k] = 0
	for _, v in Config.Vehicles do
		statMax[k] = math.max(statMax[k], stat[3](v))
	end
end

local function showGarage(profile: any)
	local s = Ui.screen(root, "GARAGE", nil, backToBoard)
	garageSelected = garageSelected or profile.equipped
	for k, id in Config.VehicleOrder do
		local v = Config.Vehicles[id]
		local on = id == garageSelected
		local row = make("TextButton", {
			Size = UDim2.fromOffset(300, 80),
			Position = UDim2.fromOffset(50, 100 + (k - 1) * 92),
			BackgroundColor3 = if on then Color3.fromRGB(255, 236, 190) else C.cream,
			Text = "",
			AutoButtonColor = true,
			Parent = s,
		}, { Ui.corner(14), Ui.outline(if on then 5 else 3, if on then C.gold else C.ink) })
		Ui.icon(
			row,
			"vehicle_" .. string.lower(id),
			UDim2.fromOffset(64, 64),
			UDim2.fromOffset(8, 8),
			string.sub(v.name, 1, 1),
			C.orange
		)
		Ui.text({
			Size = UDim2.new(1, -96, 0, 32),
			Position = UDim2.fromOffset(84, 8),
			Text = v.name,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = row,
		}, true)
		local tags = Ui.row(row, UDim2.new(1, -96, 0, 26), UDim2.fromOffset(82, 44))
		if id == profile.equipped then
			Ui.pill(tags, "RIDING", C.green, 24)
		elseif profile.vehicles[id] then
			Ui.pill(tags, "OWNED", C.blue, 24)
		elseif profile.level < v.level then
			Ui.pill(tags, "LEVEL " .. v.level, C.grey, 24)
		else
			Ui.pill(tags, commas(v.price), C.orange, 24)
		end
		row.Activated:Connect(function()
			garageSelected = id
			showGarage(profile)
		end)
	end

	local id = garageSelected :: string
	local v = Config.Vehicles[id]
	local panel = Ui.card(s, UDim2.fromOffset(820, 540), UDim2.fromOffset(380, 100))
	Ui.text({
		Size = UDim2.fromOffset(400, 44),
		Position = UDim2.fromOffset(24, 14),
		Text = v.name,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = panel,
	}, true)
	Ui.coin(panel, 28, UDim2.new(1, -230, 0, 22))
	Ui.text({
		Size = UDim2.fromOffset(190, 30),
		Position = UDim2.new(1, -196, 0, 21),
		Text = commas(profile.coins),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = C.gold,
		Parent = panel,
	})
	for k, stat in STATS do
		local y = 66 + (k - 1) * 30
		Ui.text({
			Size = UDim2.fromOffset(150, 22),
			Position = UDim2.fromOffset(24, y),
			Text = stat[1],
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = panel,
		}, true)
		local fill = Ui.bar(panel, UDim2.fromOffset(300, 20), UDim2.fromOffset(180, y + 1), stat[2])
		fill.Size = UDim2.fromScale(math.max(0.06, stat[3](v) / math.max(statMax[k], 1e-6)), 1)
	end
	-- the selected vehicle's button
	local label, colour, go = "", C.grey, nil
	if id == profile.equipped then
		label = "RIDING"
	elseif profile.vehicles[id] then
		local can, why = Shop.canEquip(profile, id, job ~= nil)
		label, colour = if can then "RIDE IT" else string.upper(tostring(why)), C.green
		go = if can
			then function()
				remote:FireServer("Equip", id)
			end
			else nil
	else
		local can, why = Shop.canBuyVehicle(profile, id)
		label, colour = if can then "BUY " .. commas(v.price) else string.upper(tostring(why)), C.orange
		go = if can
			then function()
				remote:FireServer("BuyVehicle", id)
			end
			else nil
	end
	local action = Ui.button(panel, label, colour, UDim2.fromOffset(280, 64), UDim2.new(1, -310, 0, 90))
	if go then
		action.Activated:Connect(go)
	else
		Ui.disable(action)
	end
	Ui.text({
		Size = UDim2.fromOffset(280, 20),
		Position = UDim2.new(1, -310, 0, 160),
		Text = "Upgrades work on every vehicle",
		TextColor3 = Color3.fromRGB(110, 110, 120),
		Parent = panel,
	}, true)
	-- paint: one swatch per Config.Paints colour; locked ones show the level they open at
	for k, paint in Config.Paints do
		local on = (profile.paint or "") == paint.hex
		local open = profile.level >= paint.level
		local sw = make("TextButton", {
			Size = UDim2.fromOffset(25, 25),
			Position = UDim2.new(1, -310 + (k - 1) * 28.5, 0, 194),
			BackgroundColor3 = if paint.hex == "" then C.cream else Color3.fromHex(paint.hex),
			Text = if paint.hex == "" then "F" elseif open then "" else tostring(paint.level),
			Font = Enum.Font.FredokaOne,
			TextScaled = true,
			TextColor3 = if paint.hex == "" then C.ink else Color3.new(1, 1, 1),
			AutoButtonColor = open,
			Parent = panel,
		}, { Ui.corner(7), Ui.outline(if on then 4 else 2, if on then C.gold else C.ink) })
		if not open then
			sw.BackgroundTransparency = 0.55 -- faded until unlocked
		else
			sw.Activated:Connect(function()
				remote:FireServer("Paint", k)
			end)
		end
	end
	-- upgrades
	for k, key in UPGRADE_ORDER do
		local u = Config.Upgrades[key]
		local y = 236 + (k - 1) * 58
		local lvl = profile.upgrades[key] or 0
		Ui.icon(panel, "upgrade_" .. key, UDim2.fromOffset(42, 42), UDim2.fromOffset(20, y + 2)) -- no tile: the name says it
		Ui.text({
			Size = UDim2.fromOffset(160, 30),
			Position = UDim2.fromOffset(68, y + 8),
			Text = u.name,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = panel,
		}, true)
		for pip = 1, Config.UpgradeMaxLevel do
			make("Frame", {
				Size = UDim2.fromOffset(28, 28),
				Position = UDim2.fromOffset(230 + (pip - 1) * 36, y + 9),
				BackgroundColor3 = if pip <= lvl then C.blue else C.creamDark,
				Parent = panel,
			}, { Ui.corner(7), Ui.outline(2) })
		end
		local can, cost, why = Shop.canBuyUpgrade(profile, key)
		if not cost then
			Ui.pill(Ui.row(panel, UDim2.fromOffset(220, 46), UDim2.fromOffset(470, y), true), "MAXED", C.grey, 30)
		else
			local b =
				Ui.button(panel, "  " .. commas(cost), C.green, UDim2.fromOffset(220, 46), UDim2.fromOffset(470, y))
			Ui.coin(b, 26, UDim2.fromOffset(16, 8))
			if can then
				b.Activated:Connect(function()
					remote:FireServer("BuyUpgrade", key)
				end)
			else
				Ui.disable(b)
				Ui.text({
					Size = UDim2.fromOffset(110, 20),
					Position = UDim2.fromOffset(700, y + 13),
					Text = tostring(why),
					TextColor3 = Color3.fromRGB(160, 60, 60),
					Parent = panel,
				}, true)
			end
		end
	end
end

-- The store: game passes and products with their real Robux prices (looked up from Roblox).
local MarketplaceService = game:GetService("MarketplaceService")
local prices: { [number]: number } = {}
local storeTab = "passes"
local function showStore(cat: any)
	local s = Ui.screen(root, "STORE", C.gold, backToBoard)
	local tabs = Ui.row(s, UDim2.fromOffset(600, 44), UDim2.new(0.5, -300, 0, 88), true)
	for _, t in { { "passes", "PASSES" }, { "products", "ITEMS" } } do
		local b, holder = Ui.button(tabs, t[2], if storeTab == t[1] then C.pink else C.grey, UDim2.fromOffset(160, 44))
		holder.LayoutOrder = if t[1] == "passes" then 1 else 2
		b.Activated:Connect(function()
			storeTab = t[1]
			showStore(cat)
		end)
	end
	local list = cat[storeTab]
	if #list == 0 then
		Ui.text({
			Size = UDim2.fromOffset(600, 40),
			Position = UDim2.new(0.5, -300, 0, 300),
			Text = "Coming soon!",
			Parent = s,
		})
	end
	-- cards in a scrolling grid: there can be more than fit on one screen
	local grid = make("ScrollingFrame", {
		Size = UDim2.fromOffset(1200, 520),
		Position = UDim2.new(0.5, -600, 0, 142),
		BackgroundTransparency = 1,
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		CanvasSize = UDim2.new(),
		ScrollBarThickness = 10,
		ScrollBarImageColor3 = C.gold,
		Parent = s,
	})
	make("UIGridLayout", {
		CellSize = UDim2.fromOffset(270, 250),
		CellPadding = UDim2.fromOffset(20, 18),
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
		Parent = grid,
	})
	make("UIPadding", { PaddingTop = UDim.new(0, 6), Parent = grid })
	for k, p in list do
		local c = Ui.card(grid, UDim2.fromOffset(270, 250))
		c.LayoutOrder = k
		Ui.icon(
			c,
			UiIcons.store[p.key],
			UDim2.fromOffset(90, 90),
			UDim2.new(0.5, -45, 0, 8),
			string.upper(string.sub(p.name, 1, 1)),
			if storeTab == "passes" then C.purple else C.pink
		)
		Ui.text(
			{ Size = UDim2.new(1, -20, 0, 32), Position = UDim2.fromOffset(10, 102), Text = p.name, Parent = c },
			true
		)
		Ui.text({
			Size = UDim2.new(1, -24, 0, 40),
			Position = UDim2.fromOffset(12, 136),
			Text = p.blurb,
			TextColor3 = Color3.fromRGB(100, 100, 110),
			Parent = c,
		}, true)
		local buy = Ui.button(
			c,
			if p.owned then "OWNED" else "R$ ...",
			C.green,
			UDim2.new(1, -60, 0, 52),
			UDim2.new(0, 30, 1, -70)
		)
		if p.owned then
			Ui.disable(buy)
			continue
		end
		local function label(price: number)
			if buy.Parent then
				(buy:FindFirstChildOfClass("TextLabel") :: TextLabel).Text = "R$ " .. commas(price)
			end
		end
		if prices[p.id] then
			label(prices[p.id])
		else
			task.spawn(function()
				local ok, info = pcall(
					MarketplaceService.GetProductInfo,
					MarketplaceService,
					p.id,
					if storeTab == "passes" then Enum.InfoType.GamePass else Enum.InfoType.Product
				)
				if ok and info and info.PriceInRobux then
					prices[p.id] = info.PriceInRobux
					label(info.PriceInRobux)
				end
			end)
		end
		buy.Activated:Connect(function()
			if storeTab == "passes" then
				MarketplaceService:PromptGamePassPurchase(player, p.id)
			else
				MarketplaceService:PromptProductPurchase(player, p.id)
			end
		end)
	end
	if storeTab == "products" then
		local odds = {}
		for _, o in cat.odds do
			table.insert(
				odds,
				`{o.chance * 100}% {if o.vehicle then Config.Vehicles[o.vehicle].name else commas(o.coins) .. " coins"}`
			)
		end
		Ui.text({
			Size = UDim2.fromOffset(1000, 26),
			Position = UDim2.new(0.5, -500, 1, -50),
			Text = "Mystery Crate odds: " .. table.concat(odds, "  ·  "),
			Parent = s,
		})
	end
end

-- The Delivery Dex: every object and how much of it you've collected; tap one for its 70 variants
-- (a silhouette until you've delivered it); and the log of your last runs.
local TIER_COLOUR = { E = Ui.rarity.Common, S = Ui.rarity.Rare, X = Ui.rarity.Epic, L = Ui.rarity.Legendary }
local function tile(
	parent: Instance,
	itemId: number,
	name: string,
	label: string,
	colour: Color3,
	dark: boolean
): TextButton
	local t = make("TextButton", { BackgroundColor3 = C.cream, Text = "", AutoButtonColor = true, Parent = parent }, {
		Ui.corner(12),
		Ui.outline(4, colour),
	})
	Ui.itemIcon(t, itemId, name, colour, UDim2.fromScale(0.62, 0.55), UDim2.fromScale(0.19, 0.05), dark)
	Ui.text({ Size = UDim2.new(1, -8, 0.36, 0), Position = UDim2.new(0, 4, 0.61, 0), Text = label, Parent = t }, true)
	return t
end
local function showDex(dex: any, baseId: string?, tab: string?)
	local s = Ui.screen(root, "DELIVERY DEX", C.teal, backToBoard)
	local panel = Ui.card(s, UDim2.fromOffset(1120, 560), UDim2.fromOffset(80, 100))
	local variants = #Items.spec.finishes * #Items.spec.colourways
	local total, have = 0, 0
	for _, b in Items.spec.bases do
		if b.ready then
			total += variants
		end
	end
	for _ in dex.collection do
		have += 1
	end
	local featured = dex.featured and (Items.find(dex.featured, "Plain", "Classic") :: any).base.name or "-"
	Ui.text({
		Size = UDim2.fromOffset(640, 30),
		Position = UDim2.fromOffset(460, 18),
		Text = `{commas(have)} / {commas(total)} collected  ·  streak {dex.streak}  ·  today: {featured} x3`,
		TextXAlignment = Enum.TextXAlignment.Right,
		Parent = panel,
	}, true)
	local tabs = Ui.row(panel, UDim2.fromOffset(440, 44), UDim2.fromOffset(16, 12))
	local function tabButton(label: string, on: boolean, order: number, go: () -> ())
		local b, holder = Ui.button(tabs, label, if on then C.teal else C.grey, UDim2.fromOffset(130, 42))
		holder.LayoutOrder = order
		b.Activated:Connect(go)
	end
	tabButton("OBJECTS", tab ~= "history", 1, function()
		showDex(dex, nil, "objects")
	end)
	tabButton("HISTORY", tab == "history", 2, function()
		showDex(dex, nil, "history")
	end)
	if baseId then
		tabButton("BACK", false, 3, function()
			showDex(dex, nil, "objects")
		end)
	end
	local scroll = make("ScrollingFrame", {
		Size = UDim2.new(1, -32, 1, -84),
		Position = UDim2.fromOffset(16, 70),
		BackgroundTransparency = 1,
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		CanvasSize = UDim2.new(),
		ScrollBarThickness = 10,
		ScrollBarImageColor3 = C.ink,
		Parent = panel,
	})
	if tab == "history" then
		make("UIListLayout", { Padding = UDim.new(0, 6), Parent = scroll })
		if #dex.history == 0 then
			Ui.text({
				Size = UDim2.new(1, -10, 0, 34),
				Text = "No deliveries yet. Go and break something!",
				Parent = scroll,
			}, true)
		end
		for _, h in dex.history do
			local item = Items.get(h.i) :: any
			local r = make(
				"Frame",
				{ Size = UDim2.new(1, -16, 0, 52), BackgroundColor3 = C.creamDark, Parent = scroll },
				{ Ui.corner(10) }
			)
			if item then
				Ui.itemIcon(r, h.i, item.name, Ui.rarity[item.rarity], UDim2.fromOffset(44, 44), UDim2.fromOffset(4, 4))
			end
			Ui.text({
				Size = UDim2.new(0.5, 0, 0, 28),
				Position = UDim2.fromOffset(58, 12),
				Text = `{item and item.name or "?"}  >  {h.l}`,
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = r,
			}, true)
			Ui.text({
				Size = UDim2.new(0.38, 0, 0, 26),
				Position = UDim2.new(0.6, 0, 0, 13),
				Text = `{h.c}%   +{commas(h.p)}   {os.date("%d %b %H:%M", h.t)}`,
				TextXAlignment = Enum.TextXAlignment.Right,
				Parent = r,
			}, true)
		end
		return
	end
	make(
		"UIGridLayout",
		{ CellSize = UDim2.fromOffset(124, 124), CellPadding = UDim2.fromOffset(10, 10), Parent = scroll }
	)
	if baseId then
		local first = (Items.find(baseId, "Plain", "Classic") :: any).id
		for id = first, first + variants - 1 do
			local item = Items.get(id) :: any
			local got = dex.collection[tostring(id)]
			local label = if got then `{item.name}\nx{got.n} · best {got.best}%` else `???\n{item.rarity}`
			tile(scroll, id, item.name, label, Ui.rarity[item.rarity], got == nil)
		end
		return
	end
	for _, b in Items.spec.bases do
		if b.ready then
			local first = (Items.find(b.id, "Plain", "Classic") :: any).id
			local count = 0
			for id = first, first + variants - 1 do
				count += if dex.collection[tostring(id)] then 1 else 0
			end
			local t = tile(scroll, first, b.name, `{b.name}\n{count}/{variants}`, TIER_COLOUR[b.tier], count == 0)
			t.Activated:Connect(function()
				showDex(dex, b.id, "objects")
			end)
		end
	end
end

-- Daily: the login streak and today's three challenges, with progress bars.
local function showDaily(data: any)
	local s = Ui.screen(root, "DAILY", C.gold, backToBoard)
	local top = Ui.card(s, UDim2.fromOffset(600, 92), UDim2.new(0.5, -300, 0, 96), C.gold)
	Ui.text({
		Size = UDim2.new(1, -30, 0, 44),
		Position = UDim2.fromOffset(15, 8),
		Text = `DAY {data.streak} LOGIN STREAK`,
		Stroke = 3,
		Parent = top,
	})
	Ui.text({ -- a reason to come back tomorrow
		Size = UDim2.new(1, -30, 0, 22),
		Position = UDim2.fromOffset(15, 56),
		Text = `Come back tomorrow: +{commas(100 * math.min(data.streak + 1, 7))} coins`,
		Parent = top,
	})
	for k, c in data.challenges do
		local card = Ui.card(s, UDim2.fromOffset(600, 110), UDim2.new(0.5, -300, 0, 200 + (k - 1) * 126))
		Ui.text({
			Size = UDim2.new(1, -170, 0, 32),
			Position = UDim2.fromOffset(20, 14),
			Text = c.text,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = card,
		}, true)
		Ui.coin(card, 30, UDim2.new(1, -140, 0, 15))
		Ui.text({
			Size = UDim2.fromOffset(96, 32),
			Position = UDim2.new(1, -104, 0, 14),
			Text = "+" .. commas(c.reward),
			TextXAlignment = Enum.TextXAlignment.Left,
			TextColor3 = C.gold,
			Parent = card,
		})
		local fill, label =
			Ui.bar(card, UDim2.new(1, -40, 0, 30), UDim2.fromOffset(20, 62), if c.done then C.green else C.blue)
		fill.Size = UDim2.fromScale(math.clamp(c.progress / c.target, 0, 1), 1)
		label.Text = if c.done then "DONE!" else `{commas(c.progress)} / {commas(c.target)}`
	end
end

-- Settings: handling feel, music, sound effects, and a reset for when you're stuck.
local function showSettings()
	local s = Ui.screen(root, "SETTINGS", C.purple, backToBoard)
	local c = Ui.card(s, UDim2.fromOffset(620, 470), UDim2.new(0.5, -310, 0, 100))
	local function rowLabel(y: number, label: string)
		Ui.text({
			Size = UDim2.fromOffset(220, 34),
			Position = UDim2.fromOffset(28, y + 10),
			Text = label,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = c,
		}, true)
	end
	rowLabel(24, "Handling")
	for k, preset in Config.Presets do
		local b = Ui.button(
			c,
			string.upper(preset.name),
			if k == presetIndex then C.purple else C.grey,
			UDim2.fromOffset(110, 50),
			UDim2.fromOffset(250 + (k - 1) * 120, 24)
		)
		b.Activated:Connect(function()
			presetIndex, tune = k, Config.Presets[k] -- straight away; the server saves it
			remote:FireServer("Setting", k)
			showSettings()
		end)
	end
	local function toggleRow(y: number, label: string, attribute: string, key: string)
		rowLabel(y, label)
		local isOn = player:GetAttribute(attribute) ~= false
		local b = Ui.button(
			c,
			if isOn then "ON" else "OFF",
			if isOn then C.green else C.grey,
			UDim2.fromOffset(150, 50),
			UDim2.fromOffset(250, y)
		)
		b.Activated:Connect(function()
			remote:FireServer("Setting", key)
			player:GetAttributeChangedSignal(attribute):Wait()
			showSettings()
		end)
	end
	toggleRow(104, "Music", "Music", "music")
	toggleRow(184, "Sound effects", "Sfx", "sfx")
	rowLabel(264, "Stuck?")
	local reset = Ui.button(c, "RESET VEHICLE (R)", C.orange, UDim2.fromOffset(300, 50), UDim2.fromOffset(250, 264))
	reset.Activated:Connect(function()
		Ui.close()
		remote:FireServer("Reset")
	end)
	rowLabel(340, "Codes")
	local box = make("TextBox", {
		Size = UDim2.fromOffset(190, 46),
		Position = UDim2.fromOffset(250, 342),
		BackgroundColor3 = Color3.new(1, 1, 1),
		PlaceholderText = "Enter a code",
		Text = "",
		Font = Enum.Font.FredokaOne,
		TextSize = 22,
		TextColor3 = C.ink,
		ClearTextOnFocus = false,
		Parent = c,
	}, { Ui.corner(12), Ui.outline(3) })
	local redeem = Ui.button(c, "REDEEM", C.green, UDim2.fromOffset(140, 50), UDim2.fromOffset(450, 340))
	redeem.Activated:Connect(function()
		if box.Text ~= "" then
			remote:FireServer("Code", box.Text)
			box.Text = ""
		end
	end)
	Ui.text({
		Size = UDim2.new(1, -40, 0, 22),
		Position = UDim2.new(0, 20, 1, -40),
		Text = "Everything here is saved with your courier.",
		TextColor3 = Color3.fromRGB(110, 110, 120),
		Parent = c,
	}, true)
end
settingsButton.Activated:Connect(showSettings)

-- The result screen: stars for condition, the pay breakdown, the coins and XP, NEXT JOB.
local function showResult(data: any)
	resultOpen = true
	local s = Ui.screen(root, "", nil, function()
		resultOpen = false
		backToBoard()
	end, true)
	local c = Ui.card(s, UDim2.fromOffset(440, 590), UDim2.new(0.5, -220, 0, 70))
	Ui.text({
		Size = UDim2.new(1, -40, 0, 64),
		Position = UDim2.fromOffset(20, 10),
		Text = "DELIVERED!",
		TextColor3 = C.green,
		Stroke = 4,
		Parent = c,
	})
	local stars = if data.condition >= 90 then 3 elseif data.condition >= 60 then 2 else 1
	for k = 1, 3 do
		local star = Ui.text({
			Size = UDim2.fromOffset(64, 64),
			Position = UDim2.new(0.5, -32 + (k - 2) * 74, 0, 80),
			Text = "★",
			Font = Enum.Font.GothamBlack,
			TextColor3 = if k <= stars then C.gold else C.dark,
			Stroke = 3,
			Parent = c,
		})
		if k <= stars then
			task.delay(0.15 * k, function()
				if star.Parent then
					Ui.pop(star)
					Audio.play("star", 1 + k * 0.12)
				end
			end)
		end
	end
	Ui.itemIcon(
		c,
		data.itemId,
		data.name,
		Ui.rarity[data.rarity] or Ui.rarity.Common,
		UDim2.fromOffset(96, 96),
		UDim2.fromOffset(24, 168)
	)
	local lines = { { `{data.name} at {data.condition}%`, tostring(data.base) } }
	if data.speedBonus > 0 then
		table.insert(lines, { "Speedy", "+" .. data.speedBonus })
	end
	if data.cleanBonus > 0 then
		table.insert(lines, { "No crash", "+" .. data.cleanBonus })
	end
	if (data.handoffBonus or 0) > 0 then
		table.insert(lines, { "In person", "+" .. data.handoffBonus })
	end
	for _, line in data.bonuses or {} do
		table.insert(lines, { line, "" })
	end
	if (data.multiplier or 1) > 1 then
		table.insert(lines, { "Bonus", "x" .. (math.floor(data.multiplier * 10 + 0.5) / 10) })
	end
	local listY = 168
	for k, line in lines do
		if k > 8 then
			break
		end
		local y = listY + (k - 1) * 30
		Ui.text({
			Size = UDim2.fromOffset(220, 26),
			Position = UDim2.fromOffset(132, y),
			Text = line[1],
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = c,
		}, true)
		Ui.text({
			Size = UDim2.fromOffset(70, 26),
			Position = UDim2.new(1, -94, 0, y),
			Text = line[2],
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = c,
		}, true)
	end
	local y = math.max(listY + 100, listY + math.min(#lines, 8) * 30) + 10
	make("Frame", {
		Size = UDim2.new(1, -60, 0, 3),
		Position = UDim2.fromOffset(30, y),
		BackgroundColor3 = C.ink,
		BorderSizePixel = 0,
		Parent = c,
	})
	Ui.coin(c, 44, UDim2.new(0.5, -150, 0, y + 14))
	local total = Ui.text({
		Size = UDim2.fromOffset(250, 56),
		Position = UDim2.new(0.5, -96, 0, y + 8),
		Text = "+0 COINS",
		TextColor3 = C.gold,
		TextXAlignment = Enum.TextXAlignment.Left,
		Stroke = 4,
		Parent = c,
	})
	task.spawn(function()
		local t0 = os.clock()
		while total.Parent and os.clock() - t0 < 0.8 do
			total.Text = "+" .. commas(data.total * (os.clock() - t0) / 0.8) .. " COINS"
			task.wait()
		end
		total.Text = "+" .. commas(data.total) .. " COINS"
	end)
	local fill, label = Ui.bar(c, UDim2.new(1, -80, 0, 28), UDim2.new(0, 40, 0, y + 74), C.blue)
	local need = player:GetAttribute("XpNeed") or 1
	fill.Size = UDim2.fromScale(math.clamp((player:GetAttribute("XpInto") or 0) / need, 0, 1), 1)
	label.Text = "+" .. (data.xp or 0) .. " XP"
	local at, what = nextUnlock(player:GetAttribute("Level") or 1)
	if at then
		Ui.text({
			Size = UDim2.new(1, -60, 0, 24),
			Position = UDim2.new(0, 30, 0, y + 108),
			Text = `Next: {what} at level {at}`,
			Parent = c,
		}, true)
	end
	local nextJob = Ui.button(c, "NEXT JOB", C.green, UDim2.fromOffset(260, 60), UDim2.new(0.5, -130, 1, -80))
	nextJob.Activated:Connect(Ui.close)
	Ui.pop(c)
	task.delay(9, function()
		if c.Parent then
			Ui.close()
		end
	end)
end

for b, ask in
	{ [garageButton] = "GetProfile", [storeButton] = "GetStore", [dexButton] = "GetDex", [dailyButton] = "GetDaily" }
do
	b.Activated:Connect(function()
		remote:FireServer(ask)
	end)
end

remote.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Profile" then
		showGarage(data)
	elseif kind == "Daily" then
		showDaily(data)
	elseif kind == "Dex" then
		showDex(data, nil, "objects")
	elseif kind == "Store" then
		showStore(data)
	elseif kind == "Offers" then
		job = nil
		showJobCard(nil)
		pendingOffers = data
		refreshJobsButton()
		if not resultOpen then
			showBoard(data)
		end
	elseif kind == "Job" then
		Ui.close()
		job = data
		data.startedAt = os.clock()
		pendingOffers = nil
		refreshJobsButton()
		showJobCard(data)
		if data.kind == "customer" then
			showPopup(
				"CUSTOMER ON FOOT!",
				"Head for the green light: they're walking. Hand it over up close.",
				C.green,
				3
			)
		elseif data.fragile then
			showPopup("FRAGILE!", "Slow down on bumps.", C.orange, 2.5)
		end
	elseif kind == "Hit" then
		shake = math.min(1, shake + data / 15)
		Audio.play("hit", 1 + math.random() * 0.3)
		if parcelGui then
			local label = parcelGui:FindFirstChildOfClass("TextLabel") :: TextLabel
			label.TextColor3 = Color3.fromRGB(255, 40, 40)
			label.Size = UDim2.fromScale(1.4, 1.4)
			TweenService:Create(label, TweenInfo.new(0.2), { Size = UDim2.fromScale(1, 1) }):Play()
		end
		Ui.pop(card, 0.15)
	elseif kind == "Ragdoll" then
		local character = player.Character
		local humanoid = myHumanoid()
		local rootPart = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not character or not humanoid or not rootPart then
			return
		end
		ragdolled = true
		cleanCombo = 0
		humanoid:ChangeState(Enum.HumanoidStateType.Physics)
		for _, p in character:GetDescendants() do
			if p:IsA("BasePart") and p ~= rootPart then
				savedCollide[p] = p.CanCollide
				p.CanCollide = true
			end
		end
		rootPart.AssemblyLinearVelocity = data
		rootPart:ApplyAngularImpulse(
			Vector3.new(math.random(-1, 1), math.random(-1, 1), math.random(-1, 1)) * rootPart.AssemblyMass * 20
		)
		shake = 1
		camera.FieldOfView = 90
		-- crash camera: follow the flying rider, not the vehicle left behind
		camera.CameraSubject = (character:FindFirstChild("Head") :: BasePart?) or humanoid
		Audio.play("crash", 0.9 + math.random() * 0.3, 0.9)
		showPopup(CRASH_WORDS[math.random(#CRASH_WORDS)], nil, Color3.fromRGB(255, 120, 80), 1.2)
	elseif kind == "Recover" then
		for p, was in savedCollide do
			if p.Parent then
				p.CanCollide = was
			end
		end
		table.clear(savedCollide)
		local humanoid = myHumanoid()
		if humanoid then
			humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
			camera.CameraSubject = humanoid
		end
		ragdolled = false
	elseif kind == "Delivered" then
		cleanCombo = if data.cleanBonus > 0 then cleanCombo + 1 else 0
		Audio.play("deliver", 1 + math.min(cleanCombo, 8) * 0.06) -- rising pitch on a clean streak
		job = nil
		showJobCard(nil)
		showResult(data)
	elseif kind == "Lost" then
		if string.find(data, "THIEF", 1, true) then
			Audio.play("thief")
		end
		showPopup(data, nil, Color3.fromRGB(255, 90, 90), 2)
	elseif kind == "Wipeout" then
		-- crashing is the show: how far and how high you flew
		showPopup(
			if data.best then "NEW BEST WIPEOUT!" else "WIPEOUT!",
			`{data.metres} m flung · {data.high} m high` .. (if data.coins > 0 then `  +{data.coins}` else ""),
			C.orange,
			2.5
		)
		if data.coins > 0 then
			Audio.play("coin", 0.9)
		end
	elseif kind == "Announce" then
		-- someone in the server delivered something rare: everyone hears about it
		local banner =
			Ui.card(root, UDim2.fromOffset(640, 56), UDim2.new(0.5, -320, 0, 118), Ui.rarity[data.rarity] or C.gold)
		banner.ZIndex = 15
		Ui.text({
			Size = UDim2.new(1, -24, 1, -14),
			Position = UDim2.fromOffset(12, 7),
			Text = data.text,
			Stroke = 3,
			Parent = banner,
		})
		Ui.pop(banner, 0.35)
		Audio.play("levelup", 1.1, 0.6)
		task.delay(4.5, function()
			banner:Destroy()
		end)
	elseif kind == "LevelUp" then
		Audio.play("levelup")
		local sub = if #data.districts > 0 then "New district: " .. table.concat(data.districts, ", ") .. "!" else nil
		showPopup("LEVEL " .. data.level .. "!", sub, Color3.fromRGB(140, 220, 255), 3)
	elseif kind == "Bonus" then
		Audio.play(
			if string.find(data, "Near miss", 1, true)
				then "nearmiss"
				elseif string.find(data, "BOOST", 1, true) then "boost"
				else "coin"
		)
		showPopup(data, nil, C.gold, 1.2)
	end
end)
