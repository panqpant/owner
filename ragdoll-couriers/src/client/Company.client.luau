-- Your company out in the world: couriers' texts, the one who's broken down, the flags on landmarks and the moment you go
-- global. (The screen is CompanyScreen; the vans are painted in Traffic.client.)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Company = require(Shared:WaitForChild("Company"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local CompanyScreen = require(script.Parent:WaitForChild("CompanyScreen"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make

local player = Players.LocalPlayer
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent

local gui = make("ScreenGui", {
	Name = "Company",
	ResetOnSpawn = false,
	DisplayOrder = 3,
	ClipToDeviceSafeArea = false,
	Parent = player:WaitForChild("PlayerGui"),
})
local root = Ui.root(gui)

local function companyColour(): Color3
	local hex = player:GetAttribute("CompanyColour")
	return if type(hex) == "string" then Color3.fromHex(hex) else C.orange
end
local function commas(n: number): string
	local s, k = tostring(math.floor(n)), 1
	while k > 0 do
		s, k = string.gsub(s, "^(%d+)(%d%d%d)", "%1,%2")
	end
	return s
end

---------------------------------------------------------------------------- texts

local phone: Frame? = nil
local function text(id: string, words: string, urgent: boolean?)
	local person = Company.byId[id]
	if not person then
		return
	end
	if phone then
		phone:Destroy()
	end
	local tone = if urgent then C.red else companyColour()
	local at, off = UDim2.fromOffset(16, 122), UDim2.fromOffset(-380, 122)
	if Ui.isOpen() then -- over a menu: down from the top, in the gap in its header
		at, off = UDim2.new(0.5, -240, 0, -6), UDim2.new(0.5, -240, 0, -200)
	end
	local card = make("Frame", {
		Size = UDim2.fromOffset(330, 84),
		Position = off,
		BackgroundColor3 = C.panel,
		BackgroundTransparency = 0.04,
		Parent = root,
	}, { Ui.corner(6), make("UIStroke", { Color = tone, Thickness = 2 }) })
	phone = card
	CompanyScreen.portrait(card, id, 68, UDim2.fromOffset(8, 8), companyColour())
	Ui.text({
		Size = UDim2.fromOffset(236, 17),
		Position = UDim2.fromOffset(86, 9),
		Text = string.upper(person.name) .. (if urgent then "  HAS BROKEN DOWN" else ""),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = tone,
		Stroke = 0,
		Parent = card,
	})
	Ui.text({
		Size = UDim2.fromOffset(236, 46),
		Position = UDim2.fromOffset(86, 30),
		Text = words,
		TextScaled = false,
		TextSize = 16,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		Parent = card,
	}, true)
	Audio.play("phone")
	TweenService:Create(card, TweenInfo.new(0.35, Enum.EasingStyle.Quint), { Position = at }):Play()
	task.delay(if urgent then 7 else 5, function()
		if phone == card then
			phone = nil
		end
		TweenService:Create(card, TweenInfo.new(0.3), { Position = off }):Play()
		task.wait(0.4)
		card:Destroy()
	end)
end

local function crew(): { string }
	local list = player:GetAttribute("Crew")
	return if type(list) == "string" and list ~= "" then string.split(list, ",") else {}
end
-- Someone says something every couple of minutes: never the same line twice running, never over a menu.
task.spawn(function()
	local last = ""
	while true do
		task.wait(math.random(90, 160))
		local ids = crew()
		if #ids > 0 and not phone and not Ui.isOpen() then
			local id = ids[math.random(#ids)]
			local own = Company.Chatter[Company.byId[id].trait]
			local list = if own and math.random() < 0.35 then own else Company.Chatter.any
			local line = list[math.random(#list)]
			if line ~= last then
				last = line
				text(id, line)
			end
		end
	end
end)

---------------------------------------------------------------------------- the one at the roadside

local scene: Model? = nil
local function clearScene()
	if scene then
		scene:Destroy()
		scene = nil
	end
end

-- A copy of one of our models, standing on `cf`, its Paint parts in the company's colour.
local function place(template: Instance?, cf: CFrame, parent: Instance): Model?
	if not template or not template:IsA("Model") then
		return nil
	end
	local copy = template:Clone()
	copy.PrimaryPart = nil
	local box, size = copy:GetBoundingBox()
	copy.WorldPivot = box * CFrame.new(0, -size.Y / 2, 0)
	for _, p in copy:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
			if string.sub(p.Name, 1, 5) == "Paint" then
				local sa = p:FindFirstChildOfClass("SurfaceAppearance")
				if sa then
					sa:Destroy() -- the paint swatch would override the colour
				end
				p.Color = companyColour()
			end
		end
	end
	copy:PivotTo(cf)
	copy.Parent = parent
	return copy
end

-- The way from the drop circle with the most open ground: addresses are right by a door.
local function openSide(at: Vector3): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances =
		{ player.Character, workspace:FindFirstChild("Vehicles"), workspace:FindFirstChild("Traffic") } :: any
	local best, most = 0, -1
	for k = 0, 11 do
		local a = k * math.pi / 6
		local hit = workspace:Raycast(at + Vector3.new(0, 3, 0), Vector3.new(math.cos(a), 0, math.sin(a)) * 40, params)
		local free = if hit then hit.Distance else 40
		if free > most then
			best, most = a, free
		end
	end
	return best
end

-- Their van, tipped and smoking beside the drop circle, with them next to it.
local function breakdown(id: string, at: Vector3)
	clearScene()
	local person = Company.byId[id]
	local model = Instance.new("Model")
	model.Name = "Breakdown"
	model.Parent = workspace
	scene = model
	local cars, peds = ReplicatedStorage:FindFirstChild("TrafficAssets"), ReplicatedStorage:FindFirstChild("PedAssets")
	-- (the van at +X, clear of the circle, on whatever the ground does out there)
	local ground = CFrame.new(at.X, at.Y - 0.5, at.Z) * CFrame.Angles(0, -openSide(at), 0)
	local spot = (ground * CFrame.new(14, 0, 0)).Position
	local below = workspace:Raycast(spot + Vector3.new(0, 12, 0), Vector3.new(0, -40, 0))
	if below then
		ground += Vector3.new(0, below.Position.Y - ground.Position.Y, 0)
	end
	local van = place(
		cars and cars:FindFirstChild("Traffic_Van"),
		ground * CFrame.new(16, 0.6, 0) * CFrame.Angles(0, 0, math.rad(9)),
		model
	)
	if van then
		local smoke = make("Part", {
			Anchored = true,
			CanCollide = false,
			CanQuery = false,
			CanTouch = false,
			Transparency = 1,
			Size = Vector3.new(2, 1, 2),
			CFrame = van:GetPivot() * CFrame.new(0, 5, -5),
			Parent = model,
		})
		make("ParticleEmitter", {
			Rate = 14,
			Lifetime = NumberRange.new(2, 3.5),
			Speed = NumberRange.new(4, 7),
			SpreadAngle = Vector2.new(18, 18),
			Color = ColorSequence.new(Color3.fromRGB(70, 72, 80), Color3.fromRGB(150, 152, 160)),
			Size = NumberSequence.new(1.6, 5),
			Transparency = NumberSequence.new(0.25, 1),
			Parent = smoke,
		})
	end
	local list = if peds then peds:GetChildren() else {}
	table.sort(list, function(a, b)
		return a.Name < b.Name
	end)
	local look = list[(table.find(Company.People, person) or 1) % math.max(#list, 1) + 1]
	local them = place(look, ground * CFrame.new(9, 0, 3) * CFrame.Angles(0, math.rad(90), 0), model)
	if them then
		local tag = make("BillboardGui", {
			Size = UDim2.fromOffset(220, 60),
			StudsOffsetWorldSpace = Vector3.new(0, 5, 0),
			MaxDistance = 260,
			Adornee = them:FindFirstChildWhichIsA("BasePart", true),
			Parent = them,
		})
		Ui.text({
			Size = UDim2.fromScale(1, 0.55),
			Text = string.upper(person.name),
			TextColor3 = companyColour(),
			Parent = tag,
		})
		Ui.text({
			Size = UDim2.fromScale(1, 0.4),
			Position = UDim2.fromScale(0, 0.56),
			Text = "OVER HERE BOSS!",
			Parent = tag,
		})
	end
end

-- They appear once you're near enough for the streets round them to have loaded.
local waiting: { id: string, at: Vector3 }? = nil
task.spawn(function()
	while true do
		task.wait(0.5)
		local w = waiting
		local body = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if w and body and (body.Position - w.at).Magnitude < 260 then
			waiting = nil
			breakdown(w.id, w.at)
		end
	end
end)

---------------------------------------------------------------------------- flags on landmarks

-- A tall pole by the door and a waving flag in the owner's colour, their name across it (server: CompanyServer.flags).
-- Six strips, moved each frame while it's near enough to see.
local STRIPS, FLAG_W, FLAG_H, POLE = 6, 20, 11, 46
local STRIP_W = FLAG_W / STRIPS
type Flag = { model: Model, strips: { BasePart }, base: CFrame, value: string }
local flags: { [string]: Flag } = {}
local function raise(id: string, value: string, at: Vector3)
	local name, hex = string.match(value, "^(.-)|(%x+)$")
	if not name or not hex then
		return
	end
	local model = Instance.new("Model")
	model.Name = "Flag_" .. id
	local function part(size: Vector3, cf: CFrame, colour: Color3): Part
		return make("Part", {
			Size = size,
			CFrame = cf,
			Color = colour,
			Material = Enum.Material.SmoothPlastic,
			Anchored = true,
			CanCollide = false,
			CanQuery = false,
			CanTouch = false,
			Parent = model,
		})
	end
	local foot = CFrame.new(at + Vector3.new(10, 0, 0))
	part(Vector3.new(1, POLE, 1), foot * CFrame.new(0, POLE / 2, 0), Color3.fromRGB(236, 238, 244))
	part(Vector3.new(3.4, 1.4, 3.4), foot * CFrame.new(0, 0.7, 0), Color3.fromRGB(58, 61, 70))
	part(Vector3.new(2, 2, 2), foot * CFrame.new(0, POLE + 0.8, 0), Color3.fromRGB(255, 200, 60)).Shape =
		Enum.PartType.Ball
	local strips = {}
	for k = 1, STRIPS do
		local strip = part(Vector3.new(STRIP_W + 0.1, FLAG_H, 0.3), foot, Color3.fromHex(hex))
		for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
			local sg = make("SurfaceGui", {
				Face = face,
				SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud,
				PixelsPerStud = 24,
				ClipsDescendants = true,
				Parent = strip,
			})
			-- the whole name, slid along so each strip shows its own part of it (the front face reads right to left)
			local along = if face == Enum.NormalId.Back then k - 1 else STRIPS - k
			make("TextLabel", {
				Size = UDim2.fromScale(STRIPS * 0.92, 0.5),
				Position = UDim2.fromScale(STRIPS * 0.04 - along, 0.25),
				BackgroundTransparency = 1,
				Text = string.upper(name),
				TextScaled = true,
				TextColor3 = Color3.new(1, 1, 1),
				FontFace = Ui.font(Enum.FontWeight.Heavy, true),
				Parent = sg,
			})
		end
		strips[k] = strip
	end
	model.Parent = workspace
	flags[id] = { model = model, strips = strips, base = foot * CFrame.new(0, POLE - FLAG_H / 2 - 1, 0), value = value }
end
local function checkFlag(id: string)
	local value, at = workspace:GetAttribute("Flag_" .. id), workspace:GetAttribute("FlagAt_" .. id)
	local up = flags[id]
	if up and up.value == value then
		return
	end
	if up then
		up.model:Destroy()
		flags[id] = nil
	end
	if type(value) == "string" and typeof(at) == "Vector3" then
		raise(id, value, at)
	end
end
for _, site in Company.Sites do
	for _, a in { "Flag_", "FlagAt_" } do
		workspace:GetAttributeChangedSignal(a .. site.id):Connect(function()
			checkFlag(site.id)
		end)
	end
	checkFlag(site.id)
end
RunService.Heartbeat:Connect(function()
	local eye, t = workspace.CurrentCamera.CFrame.Position, os.clock()
	for _, f in flags do
		if (f.base.Position - eye).Magnitude > 700 then
			continue
		end
		local at = Vector3.new(0.5, 0, 0)
		for k, strip in f.strips do
			local bend = math.sin(t * 3.2 - k * 0.9) * 0.1 * k
			local dir = Vector3.new(math.cos(bend), 0, math.sin(bend))
			strip.CFrame = f.base * CFrame.new(at + dir * STRIP_W / 2) * CFrame.Angles(0, -bend, 0)
			at += dir * STRIP_W
		end
	end
end)

---------------------------------------------------------------------------- going global

local function ceremony(data: any)
	local market = Company.marketById[data.market]
	local cover = make("Frame", {
		Size = UDim2.new(1, 800, 1, 800), -- past every edge, the notch side of a phone too
		Position = UDim2.fromOffset(-400, -400),
		BackgroundColor3 = C.ink,
		BackgroundTransparency = 1,
		Active = true,
		Parent = root,
	})
	local stage = make("Frame", {
		Size = UDim2.new(1, -800, 1, -800),
		Position = UDim2.fromOffset(400, 400),
		BackgroundTransparency = 1,
		Parent = cover,
	}, { make("UIScale", { Scale = math.min(1, Ui.height() / 700) }) })
	TweenService:Create(cover, TweenInfo.new(0.6), { BackgroundTransparency = 0.02 }):Play()
	local function line(size: number, y: number, words: string, colour: Color3): TextLabel
		return Ui.text({
			Size = UDim2.new(1, -80, 0, size),
			Position = UDim2.new(0, 40, 0.5, y),
			Text = words,
			TextColor3 = colour,
			Parent = stage,
		})
	end
	task.wait(0.7)
	line(26, -250, "SOLD! YOUR COMPANY WENT FOR", C.muted)
	local worth = line(92, -216, "0", C.gold)
	local t0, ticks = os.clock(), 0
	while os.clock() - t0 < 2.2 do
		local f = (os.clock() - t0) / 2.2
		worth.Text = commas(data.worth * (1 - (1 - f) ^ 3))
		if f * 20 > ticks then
			ticks += 1
			Audio.play("coin", 0.9 + f * 0.7, 0.3)
		end
		task.wait()
	end
	worth.Text = commas(data.worth)
	Ui.pop(worth, 0.3)
	Audio.play("levelup", 1, 0.9)
	task.wait(0.8)
	local stars = line(60, -96, "", C.gold)
	for k = 1, data.stars do
		stars.Text = if data.stars <= 12 then string.rep("★ ", k) else `★ {k}`
		Ui.pop(stars, 0.15)
		Audio.play("star", math.min(2, 0.9 + k * 0.05), 0.7)
		task.wait(math.min(0.25, 2.5 / data.stars))
	end
	line(24, -24, `{data.stars} GLOBAL STARS TO SPEND`, C.text)
	task.wait(1)
	line(24, 34, "NEXT STOP", C.muted)
	Ui.pop(line(70, 62, string.upper(market.id), C.orange), 0.4)
	line(24, 142, market.text, C.text)
	Audio.play("deliver", 0.8, 0.9)
	task.wait(0.6)
	local go = Ui.button(stage, "LET'S GO", C.green, UDim2.fromOffset(300, 64), UDim2.new(0.5, -150, 0.5, 200))
	go.Activated:Once(function()
		stage:Destroy()
		TweenService:Create(cover, TweenInfo.new(0.4), { BackgroundTransparency = 1 }):Play()
		task.wait(0.4)
		cover:Destroy()
	end)
end

-- What the couriers made while you were out.
local function whileAway(coins: number)
	local ids = crew()
	local n = math.min(#ids, 4)
	-- a slim bar along the bottom: the job board has just opened above it
	local card = Ui.card(root, UDim2.fromOffset(640, 76), UDim2.new(0.5, -320, 1, -90))
	for k = 1, n do
		CompanyScreen.portrait(card, ids[k], 56, UDim2.fromOffset(10 + (k - 1) * 62, 10), companyColour())
	end
	local x = 18 + n * 62
	Ui.text({
		Size = UDim2.new(1, -x - 16, 0, 16),
		Position = UDim2.fromOffset(x, 12),
		Text = "While you were away, your crew made",
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = C.muted,
		Parent = card,
	}, true)
	Ui.text({
		Size = UDim2.new(1, -x - 16, 0, 34),
		Position = UDim2.fromOffset(x, 32),
		Text = "+" .. commas(coins),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = C.gold,
		Parent = card,
	})
	Ui.pop(card, 0.4)
	Audio.play("coin", 1, 0.8)
	task.delay(5, function()
		card:Destroy()
	end)
end

remote.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Phone" then
		text(data.id, data.text, data.trouble)
	elseif kind == "Job" then
		clearScene()
		waiting = if data.rescue then { id = data.rescue, at = data.zonePos } else nil
	elseif kind == "Stop" then
		waiting = nil
		task.delay(6, clearScene) -- they wave you off
	elseif kind == "Offers" then
		waiting = nil
		clearScene()
	elseif kind == "Global" then
		Ui.close()
		task.spawn(ceremony, data)
	elseif kind == "WhileAway" then
		whileAway(data.coins)
	end
end)
