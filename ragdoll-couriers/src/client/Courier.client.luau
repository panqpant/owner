-- Mailed It! (client): drives the vehicle, plays the ragdoll, and runs the HUD and menus (built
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
local Progress = require(ReplicatedStorage.Shared:WaitForChild("Progress"))
Progress.config = Config
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
-- Roblox hands messages queued before anyone listens to the FIRST listener only (Effects, Tutorial...), and the
-- handler below connects after the whole UI is built: hold everything until then (the spawn job board was lost live).
local early: { any } = {}
local earlyListener = remote.OnClientEvent:Connect(function(...)
	table.insert(early, table.pack(...))
end)
local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local getMoveVector: () -> Vector3 = require(script.Parent:WaitForChild("MoveVector"))

local presetIndex = Config.DefaultPreset
local tune = Config.Presets[presetIndex]
local ragdolled = false
local gasHeld, brakeHeld = false, false
local touchLift = 0 -- the UP / DOWN buttons (aircraft, phones)
local job: any? = nil -- the Job message from the server (plus startedAt)
local cleanCombo = 0

---------------------------------------------------------------------------- HUD

local Ui = require(script.Parent:WaitForChild("Ui"))
local JobBoard = require(script.Parent:WaitForChild("JobBoard"))
local GarageScreen = require(script.Parent:WaitForChild("GarageScreen"))
local CompanyScreen = require(script.Parent:WaitForChild("CompanyScreen"))
local CareerMenu = require(script.Parent:WaitForChild("CareerMenu"))
local Twists = require(ReplicatedStorage.Shared:WaitForChild("Twists"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local Climb = require(script.Parent:WaitForChild("Climb"))
local Directions = require(script.Parent:WaitForChild("Directions"))
local Handbrake = require(script.Parent:WaitForChild("Handbrake"))
Ui.onClick = function()
	Audio.play("click", 1, 0.5)
end
local C = Ui.colour
local make = Ui.make

local gui = make("ScreenGui", {
	Name = "CourierHud",
	ResetOnSpawn = false,
	ClipToDeviceSafeArea = false, -- a menu's backdrop runs under the notch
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
local function withCommas(text: string): string -- (the server's lines come with plain numbers)
	return (string.gsub(text, "%d%d%d%d+", function(n)
		return commas(tonumber(n) :: number)
	end))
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
-- the server goal (co-op): everyone's deliveries count toward it
local coopFill, coopLabel = Ui.bar(root, UDim2.fromOffset(224, 22), UDim2.fromOffset(16, 150), C.pink)
-- the clean streak, legible: a counter that changes colour as it climbs and pops with each step
local streakChip = Ui.text({
	Size = UDim2.fromOffset(300, 26),
	Position = UDim2.fromOffset(16, 178),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	Parent = root,
})
-- server events (Config.ServerEvents): what's on now, or how long until the next one
local eventChip = Ui.text({
	Size = UDim2.fromOffset(330, 26),
	Position = UDim2.fromOffset(16, 206),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	TextColor3 = C.gold,
	Parent = root,
})
local eventSub = Ui.text({ -- what the event does, on its own line so it stays readable
	Size = UDim2.fromOffset(420, 20),
	Position = UDim2.fromOffset(16, 232),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	Visible = false,
	Parent = root,
})
-- the delivery chain (Config.Chain): deliver again before the time runs out and the bonus grows
local chainChip = Ui.text({
	Size = UDim2.fromOffset(330, 26),
	Position = UDim2.fromOffset(16, 256),
	Text = "",
	TextXAlignment = Enum.TextXAlignment.Left,
	TextColor3 = C.orange,
	Visible = false,
	Parent = root,
})
local shownChain = 0
local shownStreak = 0
local function showStreak()
	local n = player:GetAttribute("Streak") or 0
	streakChip.Visible = n >= 2
	streakChip.Text = `CLEAN STREAK x{n}  +{math.min(n * 5, 50)}%`
	streakChip.TextColor3 = if n >= 10
		then C.pink
		elseif n >= 6 then C.orange
		elseif n >= 3 then C.gold
		else Color3.new(1, 1, 1)
	if n > shownStreak and n >= 2 then
		Ui.pop(streakChip, 0.25)
		Audio.play("star", 1 + math.min(n, 12) * 0.04, 0.4)
	end
	shownStreak = n
end
showStreak()
player:GetAttributeChangedSignal("Streak"):Connect(showStreak)
task.spawn(function()
	while true do
		local count, target = workspace:GetAttribute("CoopCount") or 0, workspace:GetAttribute("CoopTarget") or 1
		local left = math.max(0, math.floor((workspace:GetAttribute("CoopEnds") or 0) - workspace:GetServerTimeNow()))
		-- riding: only what matters to the ride
		local calm = job == nil
		nextChip.Visible = calm
		local coopBar = coopFill.Parent :: Frame
		coopBar.Visible = calm
		coopFill.Size = UDim2.fromScale(math.clamp(count / target, 0, 1), 1)
		coopLabel.Text = if workspace:GetAttribute("CoopDone")
			then `SERVER GOAL DONE!  Next in {left // 60}:{string.format("%02d", left % 60)}`
			else `SERVER GOAL {count}/{target}  ·  {left // 60}:{string.format("%02d", left % 60)}`
		local now = workspace:GetServerTimeNow()
		local function clock(sec: number): string
			sec = math.max(0, math.floor(sec))
			return `{sec // 60}:{string.format("%02d", sec % 60)}`
		end
		local eventName = workspace:GetAttribute("EventName")
		if eventName then
			eventChip.Visible = true
			eventChip.Text = `{eventName}  {clock((workspace:GetAttribute("EventUntil") or now) - now)}`
			eventSub.Text = workspace:GetAttribute("EventText") or ""
			eventChip.TextColor3 = if math.floor(now * 2) % 2 == 0 then C.gold else C.orange -- it flashes: it's on now
		else
			local soon = (workspace:GetAttribute("EventNext") or now) - now
			eventChip.Visible = calm and soon < 60
			eventChip.Text = `NEXT EVENT IN {clock((workspace:GetAttribute("EventNext") or now) - now)}`
			eventSub.Text = ""
			eventChip.TextColor3 = Color3.fromRGB(200, 205, 220)
		end
		eventSub.Visible = eventSub.Text ~= ""
		local chain, chainLeft = player:GetAttribute("Chain") or 0, (player:GetAttribute("ChainUntil") or 0) - now
		chainChip.Visible = chain >= 1 and chainLeft > 0
		local step = math.floor(Config.Chain.step * 100 + 0.5)
		chainChip.Text = if chain == 1 -- nothing earned yet: say what it's for
			then `Deliver again within {clock(chainLeft)} for +{step}%`
			else `CHAIN x{chain}  +{math.min(chain - 1, Config.Chain.max) * step}%  - next delivery within {clock(
				chainLeft
			)}`
		chainChip.TextColor3 = if chainLeft < 20 then C.red else C.orange
		if chain > shownChain and chain >= 2 then
			Ui.pop(chainChip, 0.25)
		end
		shownChain = chain
		task.wait(0.5)
	end
end)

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
	TextColor3 = C.muted,
	Parent = card,
}, true)

-- the twists you're riding with, under the job card: a chip each, green when done, red when broken, clocks ticking
local twistRow = Ui.row(root, UDim2.fromOffset(700, 34), UDim2.new(0.5, -350, 0, 116), true)
local twistChips: { [string]: { box: Frame, text: TextLabel, label: string, till: number?, over: boolean? } } = {}
local function showTwists(data: any?)
	for _, c in twistChips do
		c.box:Destroy()
	end
	table.clear(twistChips)
	if not data then
		return
	end
	local function chip(id: string, icon: string, label: string, till: number?)
		local box = make("Frame", {
			Size = UDim2.fromOffset(0, 34),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundColor3 = C.ink,
			BackgroundTransparency = 0.15,
			Parent = twistRow,
		}, { Ui.corner(4), make("UIStroke", { Color = C.orange, Thickness = 1.5 }) })
		Ui.icon(box, icon, UDim2.fromOffset(28, 28), UDim2.fromOffset(4, 3))
		local text = Ui.text({
			Size = UDim2.fromOffset(0, 34),
			Position = UDim2.fromOffset(38, 0),
			AutomaticSize = Enum.AutomaticSize.X,
			TextScaled = false,
			TextSize = 14,
			Text = label,
			Stroke = 0,
			Parent = box,
		})
		make("UIPadding", { PaddingRight = UDim.new(0, 10), Parent = box })
		twistChips[id] = { box = box, text = text, label = label, till = till }
	end
	for _, id in data.twists or {} do
		local t = Twists.get(id)
		chip(
			id,
			"twist_" .. string.lower(id),
			t.name,
			if t.group == "time" and data.seconds then os.clock() + data.seconds else nil
		)
	end
	if data.overtime and data.overtime > 0 then
		chip("Overtime", "overtime", `OVERTIME {data.overtime}`, os.clock() + data.overtimeSeconds)
	end
end
local function markTwist(id: string, colour: Color3, label: string)
	local c = twistChips[id]
	if c then
		c.over = true
		c.text.Text, c.text.TextColor3 = label, colour;
		(c.box:FindFirstChildOfClass("UIStroke") :: UIStroke).Color = colour
	end
end
task.spawn(function()
	while true do
		for id, c in twistChips do
			if c.till and not c.over then
				local left = c.till - os.clock()
				if left <= 0 then
					markTwist(id, C.red, c.label .. "  TOO LATE")
				else
					c.text.Text = string.format("%s  %d:%02d", c.label, left // 60, left % 60)
					c.text.TextColor3 = if left < 10 then C.red else C.text
				end
			end
		end
		task.wait(0.2)
	end
end)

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
		showTwists(nil)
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
	if data.express then
		Ui.pill(cardTags, "EXPRESS", C.gold, 20)
	end
	Ui.pop(card)
	showTwists(data)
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
-- the time trial clock (Secrets.server: TrialStart / TrialEnd), top middle while a trial runs
local trialClock = Ui.text({
	Size = UDim2.new(0, 520, 0, 46),
	Position = UDim2.new(0.5, -260, 0, 64),
	Text = "",
	Visible = false,
	Stroke = 3,
	ZIndex = 15,
	Parent = root,
})
local trialRun: { name: string, t0: number, best: number? }? = nil
RunService.RenderStepped:Connect(function()
	local run = trialRun
	trialClock.Visible = run ~= nil and not Ui.isOpen()
	if run then
		local best = if run.best then string.format("   best %.2f", run.best) else ""
		trialClock.Text =
			string.format("%s  %.2f s%s", string.upper(run.name), workspace:GetServerTimeNow() - run.t0, best)
	end
end)

-- menu buttons (right side)
local menu = make("Frame", {
	Size = UDim2.fromOffset(80, 470),
	Position = UDim2.new(1, -96, 0, 90),
	BackgroundTransparency = 1,
	Parent = root,
})
-- What you use all the time is a labelled tile; the rest are small icons underneath. On a job it all folds into one
-- MENU tile, so the road is clear.
local tiles = make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Parent = menu }, {
	make("UIListLayout", {
		Padding = UDim.new(0, 6),
		SortOrder = Enum.SortOrder.LayoutOrder,
		FillDirection = if Ui.touch then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical,
		HorizontalAlignment = Enum.HorizontalAlignment.Right,
		Wraps = Ui.touch,
	}),
})
local smalls = make("Frame", {
	Size = UDim2.new(1, 0, 0, 100),
	BackgroundTransparency = 1,
	LayoutOrder = 100,
	Parent = tiles,
}, {
	make("UIGridLayout", {
		CellSize = UDim2.fromOffset(48, 48),
		CellPadding = UDim2.fromOffset(6, 6),
		SortOrder = Enum.SortOrder.LayoutOrder,
	}),
})
Ui.onResize(function(_, height)
	-- on PC, a column below Roblox's player list (top right, a row per player). Phones: a block two wide beside the
	-- minimap, clear of the thumb buttons
	menu.Size = UDim2.fromOffset(if Ui.touch then 318 else 156, 420)
	menu.Position = if Ui.touch
		then UDim2.new(1, -500, 0, 56)
		else UDim2.new(1, -172, 0, math.max(84, math.floor(height * 0.36)))
end)

-- Roblox's chat window opens top left, over the coins and level. On PC it goes bottom left, which is free;
-- phones keep it collapsed behind the chat button until it's tapped.
if not Ui.touch then
	local chatWindow = game:GetService("TextChatService"):FindFirstChildOfClass("ChatWindowConfiguration")
	if chatWindow then
		chatWindow.VerticalAlignment = Enum.VerticalAlignment.Bottom
	end
end
local menuCount = 0
-- A menu tile. `small`: just its picture.
local function menuButton(
	label: string,
	colour: Color3,
	icon: string,
	letter: string,
	small: boolean?
): (TextButton, Frame)
	menuCount += 1
	local slot = make("Frame", {
		Size = UDim2.fromOffset(156, 48),
		BackgroundTransparency = 1,
		LayoutOrder = menuCount,
		Parent = if small then smalls else tiles,
	})
	local face = make("TextButton", {
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.panel,
		BackgroundTransparency = 0.08,
		AutoButtonColor = false,
		Text = "",
		Parent = slot,
	}, { Ui.corner(6) })
	local edge = make("UIStroke", {
		Color = C.line,
		Thickness = 1,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		Parent = face,
	})
	if small then
		Ui.icon(face, "menu_" .. icon, UDim2.fromOffset(38, 38), UDim2.fromOffset(5, 5), letter, colour)
	else
		make("Frame", {
			Size = UDim2.new(0, 4, 1, 0),
			BackgroundColor3 = colour,
			BorderSizePixel = 0,
			Parent = face,
		})
		Ui.icon(face, "menu_" .. icon, UDim2.fromOffset(40, 40), UDim2.fromOffset(10, 4), letter, colour)
		Ui.text({
			Size = UDim2.new(1, -66, 0, 20),
			Position = UDim2.fromOffset(58, 14),
			Text = label,
			TextXAlignment = Enum.TextXAlignment.Left,
			Stroke = 0,
			Parent = face,
		})
	end
	local function lit(on: boolean)
		face.BackgroundColor3 = if on then C.raised else C.panel
		edge.Color = if on then colour else C.line
	end
	face.MouseEnter:Connect(function()
		lit(true)
	end)
	face.MouseLeave:Connect(function()
		lit(false)
	end)
	face.MouseButton1Down:Connect(function()
		if Ui.onClick then
			Ui.onClick()
		end
	end)
	return face, slot
end
local foldButton, foldSlot = menuButton("MENU", C.orange, "jobs", "=")
local resetButton, resetSlot = menuButton("RESET", C.red, "reset", "R") -- on a job: that's when you get stuck
local jobsButton, jobsSlot = menuButton("JOBS", C.green, "jobs", "!")
local garageButton, garageSlot = menuButton("GARAGE", C.orange, "garage", "G")
local careerButton, careerSlot = menuButton("CAREER", C.blue, "career", "^")
local pointsBadge = make("Frame", { -- skill points waiting
	Size = UDim2.fromOffset(26, 26),
	Position = UDim2.new(1, -18, 0, -8),
	BackgroundColor3 = C.red,
	Visible = false,
	ZIndex = 5,
	Parent = careerSlot,
}, { Ui.corner(18), Ui.outline(3, Color3.new(1, 1, 1)) })
local pointsLabel = Ui.text({
	Size = UDim2.fromScale(0.8, 0.7),
	Position = UDim2.fromScale(0.1, 0.15),
	Text = "",
	Stroke = 0,
	ZIndex = 6,
	Parent = pointsBadge,
})
local function showPoints()
	local n = player:GetAttribute("Points") or 0
	pointsBadge.Visible = n > 0
	pointsLabel.Text = tostring(n)
end
showPoints()
player:GetAttributeChangedSignal("Points"):Connect(showPoints)
careerButton.Activated:Connect(function()
	remote:FireServer("GetCareer") -- the screen opens when the numbers arrive
end)
local companyButton, companySlot = menuButton("COMPANY", C.purple, "company", "C") -- from tier 4
local dailyButton, dailySlot = menuButton("DAILY", C.gold, "daily", "*")
local storeButton, storeSlot = menuButton("STORE", C.pink, "store", "$")
local dexButton, dexSlot = menuButton("DEX", C.teal, "dex", "D", true)
local topButton, topSlot = menuButton("TOP", C.blue, "top", "#", true)
local settingsButton, settingsSlot = menuButton("SETTINGS", C.purple, "settings", "S", true)
local resetSmall, resetSmallSlot = menuButton("RESET", C.red, "reset", "R", true) -- between jobs
local inviteButton, inviteSlot = menuButton("INVITE", C.teal, "invite", "+", true)
local giftsButton, giftsSlot = menuButton("GIFTS", C.pink, "gifts", "!", true) -- only when there's one to claim
local canInvite, giftWaiting = false, false
local unfolded = false -- the menu opened by hand while on a job
jobsSlot.Visible = false
-- What shows when: a new player only gets SETTINGS until their first delivery; on a job it's all behind MENU.
local function showMenu()
	local open = (player:GetAttribute("Deliveries") or 0) >= 1
	local folded = job ~= nil and not unfolded
	foldSlot.Visible = open and job ~= nil
	for _, slot in { careerSlot, garageSlot, storeSlot, dexSlot, dailySlot, topSlot } do
		slot.Visible = open and not folded
	end
	companySlot.Visible = open and not folded and player:GetAttribute("CompanyOpen") == true
	settingsSlot.Visible = not (open and folded)
	if Ui.touch then -- beside the minimap: two wide between jobs, one under the other (clear of the job card) on one
		menu.Size = UDim2.fromOffset(if folded then 156 else 318, 420)
		menu.Position = UDim2.new(1, if folded then -338 else -500, 0, 56)
	end
	resetSlot.Visible = open and folded
	resetSmallSlot.Visible = not resetSlot.Visible
	inviteSlot.Visible = canInvite and not folded
	giftsSlot.Visible = open and giftWaiting and not folded
end
for _, b in { resetButton, resetSmall } do
	b.Activated:Connect(function()
		remote:FireServer("Reset")
	end)
end
foldButton.Activated:Connect(function()
	unfolded = not unfolded
	showMenu()
end)
showMenu()
player:GetAttributeChangedSignal("CompanyOpen"):Connect(showMenu)
player:GetAttributeChangedSignal("Deliveries"):Connect(function()
	if player:GetAttribute("Deliveries") == 1 then -- a little reveal, after the Delivered screen has had its moment
		task.delay(3, function()
			for _, slot in { garageSlot, careerSlot, dailySlot, storeSlot } do
				Ui.pop(slot, 0.4)
			end
		end)
	end
	showMenu()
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
UserInputService.InputBegan:Connect(function(input, processed)
	if not processed and input.KeyCode == Enum.KeyCode.R then
		remote:FireServer("Reset")
	elseif not processed and (input.KeyCode == Enum.KeyCode.H or input.KeyCode == Enum.KeyCode.ButtonL3) then
		remote:FireServer("Horn") -- the server plays it (and limits how often)
		player:SetAttribute("Honked", os.clock()) -- Traffic.client: is one of your vans near?
	elseif
		not processed
		and (input.KeyCode == Enum.KeyCode.F or input.KeyCode == Enum.KeyCode.ButtonX)
		and job
		and job.kind == "airdrop"
	then
		remote:FireServer("Drop") -- Config.Airdrop
	end
end)

-- Big thumb buttons on phones (plan: mobile first). Keyboard and gamepad use the normal move input.
if UserInputService.TouchEnabled then
	local function thumb(label: string, colour: Color3, size: number, pos: UDim2, set: (boolean) -> ()): GuiObject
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
		return holder
	end
	thumb("GO", C.green, 140, UDim2.new(1, -170, 1, -180), function(on)
		gasHeld = on
	end)
	thumb("STOP", C.red, 100, UDim2.new(1, -290, 1, -130), function(on)
		brakeHeld = on
	end)
	local slideButton = thumb("SLIDE", C.orange, 90, UDim2.new(1, -145, 1, -285), function(on)
		Handbrake.touch = on
	end)
	-- aircraft only: climb and descend, stacked above GO
	local upButton = thumb("UP", C.blue, 90, UDim2.new(1, -145, 1, -300), function(on)
		touchLift = if on then 1 elseif touchLift > 0 then 0 else touchLift
	end)
	local downButton = thumb("DOWN", C.blue, 90, UDim2.new(1, -255, 1, -250), function(on)
		touchLift = if on then -1 elseif touchLift < 0 then 0 else touchLift
	end)
	thumb("HONK", C.gold, 70, UDim2.new(1, -390, 1, -120), function(on)
		if on then
			remote:FireServer("Horn")
			player:SetAttribute("Honked", os.clock())
		end
	end)
	local dropButton = thumb("DROP", C.orange, 90, UDim2.new(1, -365, 1, -300), function(on)
		if on then
			remote:FireServer("Drop")
		end
	end)
	RunService.Heartbeat:Connect(function()
		local folder = workspace:FindFirstChild("Vehicles")
		local mine = folder and folder:FindFirstChild(player.Name)
		local body = mine and mine:FindFirstChild("Body")
		local air = body ~= nil and body:GetAttribute("Medium") == "air"
		upButton.Visible, downButton.Visible, slideButton.Visible = air, air, not air
		dropButton.Visible = air and job ~= nil and job.kind == "airdrop"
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
		elseif to < from then
			Audio.play("buy") -- (every purchase, whichever menu it's from)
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
	if shake > 0.01 and player:GetAttribute("Motion") ~= false then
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

local RARITIES = { "Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic" }
local function rarityRank(rarity: string): number
	return table.find(RARITIES, rarity) or 1
end

-- Confetti: paper bits fall from the top of the screen, tumbling. `count` scales the party.
local CONFETTI = { C.gold, C.pink, C.teal, C.blue, C.orange, C.green, C.purple }
local function confetti(count: number, colour: Color3?)
	for _ = 1, count do
		local w = math.random(8, 16)
		local bit = make("Frame", {
			Size = UDim2.fromOffset(w, w * 0.6),
			Position = UDim2.new(math.random(), 0, 0, -20),
			Rotation = math.random(0, 360),
			BackgroundColor3 = if colour and math.random() < 0.5 then colour else CONFETTI[math.random(#CONFETTI)],
			BorderSizePixel = 0,
			ZIndex = 45,
			Parent = root,
		})
		local fall = 1.6 + math.random() * 1.4
		local tween = TweenService:Create(bit, TweenInfo.new(fall, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			Position = bit.Position + UDim2.new((math.random() - 0.5) * 0.25, 0, 1.1, 40),
			Rotation = bit.Rotation + math.random(-540, 540),
		})
		task.delay(math.random() * 0.5, function()
			tween:Play()
		end)
		task.delay(fall + 0.6, function()
			bit:Destroy()
		end)
	end
end

-- A NEW! stamp slapped onto an icon (a first for your Delivery Dex).
local function stampNew(parent: GuiObject, size: number)
	local stamp = Ui.text({
		Size = UDim2.fromOffset(size * 1.6, size * 0.6),
		Position = UDim2.new(1, -size * 1.1, 0, -size * 0.2),
		Rotation = -14,
		Text = "NEW!",
		TextColor3 = C.gold,
		Stroke = 3,
		ZIndex = (parent.ZIndex or 1) + 2,
		Parent = parent,
	})
	Ui.pop(stamp, 0.35)
	return stamp
end

-- The parcel reveal: taking a job shows what you've got, big, in its rarity colour, before you ride.
-- Rarer parcels get a longer moment, spinning rays and confetti. Tap anywhere to skip.
local revealToken = 0
local function reveal(data: any, done: () -> ())
	revealToken += 1
	local token = revealToken
	local rank = rarityRank(data.rarity)
	local colour = Ui.rarity[data.rarity] or Ui.rarity.Common
	local hold = 0.9 + rank * 0.25 + (if data.new then 0.3 else 0)
	local cover = make("TextButton", {
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Color3.fromRGB(14, 16, 26),
		-- you're already rolling: only an Epic or better stops the show
		BackgroundTransparency = if rank >= 4 then 0.3 else 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = 40,
		Parent = root,
	})
	make("Frame", { -- on up behind Roblox's top bar, which the HUD stops short of
		Size = UDim2.new(1, 0, 0, 160),
		Position = UDim2.fromOffset(0, -160),
		BackgroundColor3 = cover.BackgroundColor3,
		BackgroundTransparency = cover.BackgroundTransparency,
		BorderSizePixel = 0,
		Parent = cover,
	})
	local centre = make("Frame", {
		Size = UDim2.fromOffset(300, 300),
		Position = UDim2.new(0.5, -150, 0.45, -150),
		BackgroundTransparency = 1,
		ZIndex = 41,
		Parent = cover,
	})
	if rank < 4 then -- and the rest stay up out of the road's way
		cover.Active = false
		cover.Size = UDim2.new(1, 0, 0.62, 0)
		cover.Position = UDim2.fromScale(0, -0.12)
		make("UIScale", { Scale = 0.62, Parent = centre })
		centre.Position = UDim2.new(0.5, -93, 0.45, -93)
	end
	-- rays: thin bars in the rarity colour, spinning slowly behind the icon (Rare and up)
	if rank >= 3 then
		local rays =
			make("Frame", { Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ZIndex = 41, Parent = centre })
		for k = 1, 6 do
			make("Frame", {
				Size = UDim2.new(0, 34, 1.6, 0),
				Position = UDim2.new(0.5, -17, -0.3, 0),
				Rotation = k * 30,
				BackgroundColor3 = colour,
				BackgroundTransparency = 0.55,
				BorderSizePixel = 0,
				ZIndex = 41,
				Parent = rays,
			})
		end
		TweenService:Create(rays, TweenInfo.new(hold + 1, Enum.EasingStyle.Linear), { Rotation = 60 }):Play()
	end
	local disc = make("Frame", {
		Size = UDim2.fromOffset(190, 190),
		Position = UDim2.new(0.5, -95, 0.5, -95),
		BackgroundColor3 = C.panel,
		ZIndex = 42,
		Parent = centre,
	}, { Ui.corner(95), Ui.outline(6, colour) })
	local icon =
		Ui.itemIcon(disc, data.itemId, data.name, colour, UDim2.fromScale(0.7, 0.7), UDim2.fromScale(0.15, 0.15))
	icon.ZIndex = 43
	Ui.pop(disc, 0.4)
	Ui.text({
		Size = UDim2.fromOffset(600, 40),
		Position = UDim2.new(0.5, -300, 0.45, 160),
		Text = string.upper(data.rarity),
		TextColor3 = colour,
		Stroke = 4,
		ZIndex = 42,
		Parent = cover,
	})
	local name = Ui.text({
		Size = UDim2.fromOffset(700, 56),
		Position = UDim2.new(0.5, -350, 0.45, 200),
		Text = string.upper(data.name),
		Stroke = 4,
		ZIndex = 42,
		Parent = cover,
	})
	Ui.pop(name, 0.3)
	if data.new then
		task.delay(0.35, function()
			if disc.Parent then
				stampNew(disc, 70)
				Audio.play("star", 1.3, 0.6)
			end
		end)
	end
	Audio.play("reveal", 0.8 + rank * 0.08, 0.35 + rank * 0.06)
	if rank >= 4 then
		confetti(20 + rank * 10, colour)
	end
	local finished = false
	local function finish()
		if finished or token ~= revealToken then
			return
		end
		finished = true
		cover:Destroy()
		done()
	end
	cover.Activated:Connect(finish)
	task.delay(hold, finish)
end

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

-- While seated the rider weighs nothing, so their weight can't tip the vehicle: measured, a rider at the van's
-- front seat pitched it 5.1 degrees nose-down (back wheels lifted). Out of the seat (crash, ragdoll) the weight
-- comes back, so ragdolls still fly properly. This client simulates both the character and the vehicle.
local function weighRider(character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	local function apply()
		local riding = humanoid.SeatPart ~= nil
		for _, p in character:GetDescendants() do
			if p:IsA("BasePart") then
				p.Massless = riding
			end
		end
	end
	humanoid:GetPropertyChangedSignal("SeatPart"):Connect(apply)
	apply()
end
player.CharacterAdded:Connect(weighRider)
if player.Character then
	task.spawn(weighRider, player.Character)
end

-- Auto-reset: tipped past 60 degrees and nearly stopped for a moment = stuck on its side or roof, so stand
-- it back up (the same request as the Reset button). Owner: "an auto reset when flipped would be good".
local flippedSince: number? = nil
RunService.Heartbeat:Connect(function()
	local _, body = myVehicle()
	if
		body
		and seated()
		and not ragdolled
		and body.CFrame.UpVector.Y < 0.5
		and body.AssemblyLinearVelocity.Magnitude < 10
	then
		flippedSince = flippedSince or os.clock()
		if os.clock() - (flippedSince :: number) > Config.AutoResetSeconds then
			flippedSince = nil
			remote:FireServer("Reset")
		end
	else
		flippedSince = nil
	end
end)

-- Big vehicles push the camera out: Roblox's default zoom (12.5) put it inside the Monster Truck's cab and the
-- Semi's trailer. Bikes stay at the player's own zoom (their minimum works out below 12.5).
local zoomFor: BasePart? = nil
RunService.Heartbeat:Connect(function()
	local model, body = myVehicle()
	local target = if model and seated() then body else nil
	if target == zoomFor then
		return
	end
	zoomFor = target
	player.CameraMinZoomDistance = if model and target
		then math.max(0.5, model:GetExtentsSize().Magnitude * 0.8)
		else 0.5
end)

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
-- ...and it never ends up inside a building: Roblox's camera looks straight through our buildings' invisible colliders
RunService:BindToRenderStep("CourierWalls", Enum.RenderPriority.Camera.Value + 3, function()
	local world = workspace:FindFirstChild("World")
	if not world or not seated() then
		return
	end
	local walls = RaycastParams.new()
	walls.FilterType = Enum.RaycastFilterType.Include
	walls.FilterDescendantsInstances = {
		workspace.Terrain,
		world:FindFirstChild("Buildings") :: Instance,
		world:FindFirstChild("Sites") :: Instance,
		world:FindFirstChild("Landmarks") :: Instance,
	}
	local focus = camera.Focus.Position
	local back = camera.CFrame.Position - focus
	local hit = back.Magnitude > 1 and workspace:Spherecast(focus, 0.8, back, walls)
	if hit then
		-- in front of the wall, and higher the closer it is, so you look down over the rider and not at their back
		local room = math.max(hit.Distance - 0.5, 0)
		local at = focus + back.Unit * room + Vector3.yAxis * math.max(0, 9 - room) * 0.8
		camera.CFrame = CFrame.lookAt(at, focus + camera.CFrame.LookVector * Vector3.new(1, 0, 1) * 8)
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

-- A fresh vehicle (spawn, respawn, vehicle swap): start the camera behind it, not wherever it was.
local lastVehicle: Model? = nil
RunService.RenderStepped:Connect(function()
	local model, body = myVehicle()
	if not model or not body or model == lastVehicle or not seated() then
		return
	end
	lastVehicle = model
	local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude > 0.1 then
		look = look.Unit
		-- further back and higher for big craft: level with the hovercraft's tall rear ducts, they hid the rider
		local size = model:GetExtentsSize()
		local back, high = math.max(16, size.Z * 1.1), math.max(7, size.Y * 1.4)
		camera.CFrame = CFrame.lookAt(body.Position - look * back + Vector3.new(0, high, 0), body.Position + look * 6)
	end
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

local rollUntil: number? = nil -- a brand-new player's scooter is already rolling: until they steer, or this time
local nextKick = 0 -- IT'S ALIVE: when the cargo next lurches
local airSince: number? = nil -- when all four suspension rays lost the ground
local wasOnRamp = false -- a suspension ray touched the top of a Ramp last step (leaving it launches you)
-- A ray hit near the top end of a Ramp. Only there: a bounce at the ramp's foot used to get the full kick too.
local function atRampTop(hit: RaycastResult): boolean
	local ramp = hit.Instance
	if ramp.Name ~= "Ramp" or not ramp:IsA("BasePart") then
		return false
	end
	local r, size = ramp.CFrame, ramp.Size
	local top = r.Y
		+ 0.5 * (math.abs(r.XVector.Y) * size.X + math.abs(r.YVector.Y) * size.Y + math.abs(r.ZVector.Y) * size.Z)
	return hit.Position.Y > top - 1.2
end
local parkAt: Vector3? = nil -- where the vehicle came to rest with no input (parking holds it there)
local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude

-- What the suspension rays stand on (Body's Medium attribute): ground vehicles and aircraft ignore the water
-- (ride off the quay and you sink), a boat sees only the water (beached, it can't drive), the hovercraft both.
local waterParams = RaycastParams.new()
waterParams.FilterType = Enum.RaycastFilterType.Include
local waterParts: { Instance } = {}
local waterCheckedAt = -math.huge
local function findWater()
	if #waterParts >= 4 or os.clock() - waterCheckedAt < 2 then
		return
	end
	waterCheckedAt = os.clock()
	local city = workspace:FindFirstChild("City")
	local ground = city and city:FindFirstChild("Ground")
	waterParts = {}
	for _, p in if ground then ground:GetChildren() else {} do
		if p.Name == "Water" then
			table.insert(waterParts, p)
		end
	end
	-- the big world's water is terrain: boats cast at the terrain too and keep only water hits (isWater)
	waterParams.FilterDescendantsInstances = { workspace.Terrain, table.unpack(waterParts) }
end
local function isWater(hit: RaycastResult): boolean
	return hit.Instance.Name == "Water" or hit.Material == Enum.Material.Water
end

-- Flying (Config.Flight). Up and down from the keyboard, a gamepad's shoulder buttons or the UP/DOWN buttons.
local function liftInput(): number
	if touchLift ~= 0 then
		return touchLift
	end
	if UserInputService:GetFocusedTextBox() then
		return 0
	end
	local function down(...: Enum.KeyCode): boolean
		for _, key in { ... } do
			if UserInputService:IsKeyDown(key) then
				return true
			end
		end
		return false
	end
	local pad = Enum.UserInputType.Gamepad1
	local up = down(Enum.KeyCode.Space, Enum.KeyCode.E)
		or UserInputService:IsGamepadButtonDown(pad, Enum.KeyCode.ButtonR1)
	local sink = down(Enum.KeyCode.Q, Enum.KeyCode.LeftControl)
		or UserInputService:IsGamepadButtonDown(pad, Enum.KeyCode.ButtonL1)
	return (if up then 1 else 0) - (if sink then 1 else 0)
end

local function yawOf(cf: CFrame): number
	local look = cf.LookVector
	return math.atan2(-look.X, -look.Z)
end

-- Turn the body toward an attitude (critically damped enough at rate 4: no wobble, no overshoot).
local function steerTo(body: BasePart, target: CFrame, rate: number)
	local axis, angle = (target.Rotation * body.CFrame.Rotation:Inverse()):ToAxisAngle()
	if angle > math.pi then
		angle -= 2 * math.pi
	end
	body.AssemblyAngularVelocity = axis * angle * rate
end

type Flying = {
	on: boolean,
	since: number,
	yaw: number,
	pitch: number,
	speed: number,
	base: number,
	vy: number,
	hinted: string?,
}
local fly: Flying = { on = false, since = 0, yaw = 0, pitch = 0, speed = 0, base = 0, vy = 0, hinted = nil }

-- One step of flight. Returns true while it's flying (then it has set the velocity and attitude itself).
local function flyStep(body: BasePart, f: any, grounded: number, dt: number): boolean
	local lift = liftInput()
	local move = getMoveVector()
	local throttle = if gasHeld then 1 elseif brakeHeld then -1 else -move.Z
	local steer = move.X
	local v = body.AssemblyLinearVelocity
	local cf = body.CFrame
	local mass, g = body.AssemblyMass, workspace.Gravity
	if not fly.on then
		local vf = v:Dot(cf.LookVector)
		local takeOff = if f.kind == "heli" then lift > 0.05 else lift > 0.05 and vf > f.takeoff
		if not takeOff then
			return false
		end
		fly.on, fly.since, fly.yaw, fly.speed, fly.base = true, os.clock(), yawOf(cf), math.max(vf, 0), body.Position.Y
		fly.vy = v.Y
		fly.pitch = if f.kind == "plane" then math.rad(8) else 0
	end
	local high = body.Position.Y - fly.base > f.ceiling
	if f.kind == "heli" then
		-- lands when the skids are down (two rays: on a hillside all four never touched) and nobody's climbing
		if grounded >= 2 and lift <= 0 then
			fly.on = false
			return false
		end
		fly.yaw -= steer * f.turn * dt
		local heading = CFrame.Angles(0, fly.yaw, 0)
		local flat = Vector3.new(v.X, 0, v.Z)
		local want = heading.LookVector * throttle * f.speed
		local change = want - flat
		flat += if change.Magnitude > f.accel * dt then change.Unit * f.accel * dt else change
		local climb = lift * f.climb
		if high then
			climb = math.min(climb, 0)
		end
		-- eased from the last commanded climb, not the measured one: the crate on its rope pulled it into a steady
		-- sink (found in play: it settled onto the street with nothing pressed)
		fly.vy += (climb - fly.vy) * math.min(1, dt * 3)
		body.AssemblyLinearVelocity = flat + Vector3.yAxis * fly.vy
		body:ApplyImpulse(Vector3.yAxis * mass * g * dt) -- the rotor holds it up
		local ahead = flat:Dot(heading.LookVector) / f.speed
		local pitch = -math.rad(f.pitch) * math.clamp(ahead, -1, 1) -- nose down to fly forward
		steerTo(body, heading * CFrame.Angles(pitch, 0, -math.rad(f.roll) * steer), 4)
		return true
	end
	-- plane: wheels touching down = landed (the ground code takes over and the brakes slow it); not in the first
	-- second, while the wheels are still leaving the runway
	if grounded > 0 and os.clock() - fly.since > 1 then
		fly.on = false
		return false
	end
	fly.speed = math.clamp(fly.speed + throttle * f.accel * dt - math.sin(fly.pitch) * g * 0.12 * dt, 0, f.max)
	local stalled = fly.speed < f.min
	if stalled then
		fly.pitch += (math.rad(-20) - fly.pitch) * math.min(1, dt * 1.5) -- the nose drops
	elseif lift ~= 0 then
		fly.pitch += lift * f.pitchRate * dt
	else
		fly.pitch -= fly.pitch * math.min(1, dt * 0.8) -- eases back to level
	end
	local maxPitch = math.rad(f.maxPitch)
	fly.pitch = math.clamp(fly.pitch, -maxPitch, if high then 0 else maxPitch)
	fly.yaw -= steer * f.turn * dt * math.clamp(fly.speed / f.cruise, 0.4, 1)
	local heading = CFrame.Angles(0, fly.yaw, 0) * CFrame.Angles(fly.pitch, 0, 0)
	local sink = if stalled then (f.min - fly.speed) * 0.6 else 0
	body.AssemblyLinearVelocity = heading.LookVector * fly.speed - Vector3.yAxis * sink
	body:ApplyImpulse(Vector3.yAxis * mass * g * dt) -- the wings hold it up
	steerTo(body, heading * CFrame.Angles(0, 0, -math.rad(f.bank) * steer), 4)
	return true
end

RunService.PreSimulation:Connect(function(dt)
	local model, body = myVehicle()
	if not model or not body or ragdolled or not seated() then
		fly.on = false -- a crash or a new vehicle starts on the ground
		return
	end
	local medium = body:GetAttribute("Medium") :: string?
	local flight = Handling.flight(body:GetAttribute("Vehicle") or "", { engine = body:GetAttribute("Upgrade_engine") })
	local ignore = { model, player.Character :: Instance, workspace:FindFirstChild("Parcels") :: Instance }
	if medium ~= "water" and medium ~= "both" then
		findWater()
		table.move(waterParts, 1, #waterParts, #ignore + 1, ignore)
	elseif medium == "water" then
		findWater()
	end
	rayParams.FilterDescendantsInstances = ignore
	rayParams.IgnoreWater = medium ~= "both" -- cars sink in terrain rivers; the hovercraft rides on them
	local params = if medium == "water" then waterParams else rayParams
	if flight and fly.hinted ~= flight.kind then -- once per session for each kind of aircraft
		fly.hinted = flight.kind
		showPopup(
			if flight.kind == "heli" then "HOLD UP TO LIFT OFF" else "FULL SPEED, THEN UP TO TAKE OFF",
			if UserInputService.TouchEnabled then "UP and DOWN buttons" else "Space or E: up    Q or Ctrl: down",
			nil,
			5
		)
	end
	if not flight then
		fly.on = false
	end

	-- this vehicle's handling: the Feel preset x the vehicle x its upgrades (set by the server on Body)
	local upgrades = {}
	for key in Config.Upgrades do
		upgrades[key] = body:GetAttribute("Upgrade_" .. key)
	end
	tune = Handling.tune(presetIndex, body:GetAttribute("Vehicle") or "Scooter", upgrades)
	if flight and flight.takeoff then
		tune.maxSpeed = math.max(tune.maxSpeed, flight.takeoff + 15) -- a runway can always get it airborne
	end
	local boostUntil = body:GetAttribute("BoostUntil") :: number?
	if boostUntil and workspace:GetServerTimeNow() < boostUntil then
		tune.maxSpeed *= Config.Products.RocketBoost.speed
		tune.accel *= Config.Products.RocketBoost.speed
	end

	tune.accel *= 1 + (player:GetAttribute("Skill_Launch") or 0)
	tune.maxSpeed *= 1 + (player:GetAttribute("Skill_TopEnd") or 0)
	-- what's aboard changes how it rides (Twists: HEAVY LOAD, GREASY BOX, TOP HEAVY, FLOATY, IT'S ALIVE)
	local load = if job then job.rules or {} else {}
	tune.accel *= load.accel or 1
	tune.grip *= load.grip or 1
	tune.upright *= load.upright or 1
	if load.kick and os.clock() > nextKick then
		if nextKick > 0 and body.AssemblyLinearVelocity.Magnitude > 12 then
			local side = if math.random() < 0.5 then -1 else 1
			body.AssemblyLinearVelocity += body.CFrame.RightVector * load.kick * side
			shake = math.min(1, shake + 0.3)
			Audio.play("hit", 0.7, 0.3)
		end
		nextKick = os.clock() + 2.5 + math.random() * 2.5
	end

	-- (wheels spin and steer in Rider.client, for every vehicle on screen)

	local mass = body.AssemblyMass
	local g = workspace.Gravity
	local rh = (body:GetAttribute("RideHeight") or Config.RideHeight) :: number
	local k = (mass * g / 4) / (0.4 * rh) * tune.stiffness -- per ray; rests at ~40% compression
	local c = tune.damping * 2 * math.sqrt(k * mass / 4)
	local cf = body.CFrame
	local up = cf.UpVector

	local grounded = 0
	local normal = Vector3.zero
	local onRamp = false
	local hits: { { origin: Vector3, hit: RaycastResult } } = {}
	-- afloat, cast from above the hull: a ray that starts under the water's top face never hits it and the boat sinks
	local lift = if medium == "water" or medium == "both" then 6 else 0
	for i = 1, 4 do
		local a = body:FindFirstChild("Ray" .. i) :: Attachment
		local origin = a.WorldPosition
		local hit = workspace:Raycast(origin + up * lift, -up * (rh + 0.6 + lift), params)
		if hit and medium == "water" and not isWater(hit) then
			hit = nil -- beached on terrain: a boat only stands on water
		end
		if hit and lift > 0 then
			hit = {
				Instance = hit.Instance,
				Position = hit.Position,
				Normal = hit.Normal,
				Distance = hit.Distance - lift,
			} :: any
		end
		if hit then
			onRamp = onRamp or atRampTop(hit)
			table.insert(hits, { origin = origin, hit = hit })
			grounded += 1
			normal += hit.Normal
		end
	end
	-- Half on the ground (front wheels past a ramp's lip, a kerb edge): the springs push through the centre of
	-- mass, so only the self-righting sets the angle. Pushing at the rear wheels alone flipped the nose down at
	-- the lip and the bike nose-dived off the Hub ramp.
	local push = if gasHeld then 1 elseif brakeHeld then -1 else -getMoveVector().Z
	local over = if medium ~= "water" and not rollUntil then Climb.step(body, push, rh) else nil
	local partial = grounded < 4 or over ~= nil
	for n, h in hits do
		local origin, hit = h.origin, h.hit
		-- on water the rest height swings with the waves, a little out of step at each corner: it rocks
		local rest = if isWater(hit)
			then rh * (1 + Config.Waves.amp * math.sin(os.clock() * Config.Waves.rate + n * 1.9))
			else rh
		local compression = rest - hit.Distance
		if compression > 0 then
			local vUp = body:GetVelocityAtPosition(origin):Dot(up)
			local force = math.max(0, k * compression - c * vUp)
			body:ApplyImpulseAtPosition(up * force * dt, if partial then body.AssemblyCenterOfMass else origin)
		end
	end

	local flying = flight ~= nil and flyStep(body, flight, grounded, dt)
	if not flying then
		-- Air: leaving a ramp kicks you up, and gravity is lighter while airborne, so a ramp at full speed gives about
		-- a second of hang time (real gravity gave ~0.13 s and half a stud of height). A level landing is cushioned
		-- so the suspension can catch it; a nose-dive still crashes on the tilt check.
		if grounded == 0 and medium ~= "water" then -- (a beached boat just sits)
			if wasOnRamp and not airSince then
				local vel = body.AssemblyLinearVelocity
				local speed = Vector3.new(vel.X, 0, vel.Z).Magnitude
				body.AssemblyLinearVelocity = vel + Vector3.yAxis * speed * Config.Air.rampKick
			end
			body:ApplyImpulse(Vector3.yAxis * mass * g * (1 - Config.Air.gravity * (load.gravity or 1)) * dt)
		elseif airSince and up.Y > 0.85 then
			local vel = body.AssemblyLinearVelocity
			body.AssemblyLinearVelocity = Vector3.new(vel.X, math.max(vel.Y, -Config.Air.landSpeed), vel.Z)
		end
		wasOnRamp = onRamp

		-- a hard landing thumps (sound, a little shake, a dust puff)
		if grounded == 0 then
			airSince = airSince or os.clock()
		elseif airSince then
			if os.clock() - airSince > 0.35 then
				Audio.play("hit", 0.6, 0.35)
				shake = math.min(1, shake + 0.25)
				player:SetAttribute("Landed", os.clock()) -- Effects.client: a dust puff
			end
			airSince = nil
		end

		local move = getMoveVector()
		local throttle = if gasHeld then 1 elseif brakeHeld then -1 else -move.Z
		local steer = move.X
		if rollUntil then
			if math.abs(throttle) > 0.05 or math.abs(steer) > 0.05 or os.clock() > rollUntil then
				rollUntil = nil -- their hands are on it now
			else
				throttle = 0.5
			end
		end
		local v = body.AssemblyLinearVelocity
		local av = body.AssemblyAngularVelocity
		local look, right = cf.LookVector, cf.RightVector
		-- the handbrake: the back lets go and it swings round the corner (a rig with a trailer would fold up)
		local sliding = Handbrake.held()
			and grounded > 0
			and v:Dot(look) > Config.Slide.from
			and not model:FindFirstChild("Trailer")
		player:SetAttribute("Sliding", sliding and math.abs(v:Dot(right)) > 5) -- Effects.client: tyre smoke, the squeal

		if grounded > 0 then
			local frac = grounded / 4
			local vf = v:Dot(look)
			local vl = v:Dot(right)
			local dvF
			if throttle > 0.05 then
				dvF = if vf
						< -1 -- same 1 stud/s deadband as reverse: a tiny backward creep must not block throttle
					then math.min(tune.brake * dt, -vf)
					else math.clamp(tune.maxSpeed * throttle - vf, -tune.brake * dt, tune.accel * dt)
			elseif throttle < -0.05 then
				dvF = if vf > 1
					then -math.min(tune.brake * dt, vf)
					else math.max(-tune.accel * dt, -tune.reverseSpeed * -throttle - vf)
			else
				dvF = -math.sign(vf) * math.min(math.abs(vf), 8 * dt) -- coasting drag
			end
			local dvL = -vl * math.min(1, tune.grip * (if sliding then Config.Slide.grip else 1) * dt)
			if throttle > 0.05 and vf > 10 and math.abs(vl) > 3 then
				-- what the tyres take off the sideways slide mostly goes into driving forwards: a corner taken well keeps
				-- its speed (never more than you came in with)
				local kept = math.sqrt(math.max(0, vf * vf + vl * vl - (vl + dvL) ^ 2)) - vf
				dvF += kept * Config.Slide.keep
			end
			-- on the gas uphill, cancel gravity's pull back down the slope: a 15-degree ramp pulled ~50 studs/s^2,
			-- more than any engine, so you crawled up ramps and hills
			local climb = if throttle > 0.05 and look.Y > 0 then g * look.Y * dt else 0
			body.AssemblyLinearVelocity = v + look * (dvF + climb) * frac + right * dvL * frac
			if climb > 0 then
				-- the Semi's trailer and its wheels are their own assemblies on joints: cancel their pull down the slope
				-- too, or it drags the rig to a stop on a 15% grade (measured: stalled after 55 studs from rest)
				for _, p in model:GetChildren() do
					if p:IsA("BasePart") and (p.Name == "Trailer" or string.sub(p.Name, 1, 5) == "Axle_") then
						p.AssemblyLinearVelocity += look * climb
					end
				end
			end
			-- Parking: no input and barely moving. Measured without it: ~3 studs a minute of creep at rest. Slow sliding is
			-- eased out, then the vehicle is held where it stopped, gently and in flat world directions only: an earlier
			-- hold pulled hard along the body's tilted plane, fought the suspension bounce and made the vehicle shake.
			local idle = math.abs(throttle) < 0.05 and math.abs(steer) < 0.05
			local now = body.AssemblyLinearVelocity
			local flatNow = Vector3.new(now.X, 0, now.Z)
			if idle and flatNow.Magnitude < 1 then
				parkAt = parkAt or body.Position
				local off = (body.Position - (parkAt :: Vector3)) * Vector3.new(1, 0, 1)
				if off.Magnitude > 3 then -- moved by something else (a reset, a hit): hold here instead
					parkAt, off = body.Position, Vector3.zero
				end
				local pull = if off.Magnitude > 0.05 then -off * 2 else Vector3.zero
				body.AssemblyLinearVelocity = Vector3.new(pull.X, now.Y, pull.Z)
			else
				parkAt = nil
				if idle and flatNow.Magnitude < 6 then
					body.AssemblyLinearVelocity = now - flatNow * math.min(1, 10 * dt)
				end
			end

			-- Steering: blend the yaw rate toward the target; no steering when stopped.
			local yaw = av:Dot(up)
			-- (on the gas it still turns at a standstill: nose against a wall, you could never point away from it)
			local bite = math.clamp(math.abs(vf) / 12, 0, 1)
			local way = math.sign(vf)
			if math.abs(throttle) > 0.05 and bite < 0.6 then
				bite, way = 0.6, math.sign(throttle)
			end
			local target = -steer * tune.turnRate * bite * way * (if sliding then Config.Slide.turn else 1)
			av += up * ((target - yaw) * math.min(1, 10 * dt))
		else -- in the air you keep pointing where you jumped, and can nudge it round
			av += up * ((-steer * 1.2 - av:Dot(up)) * math.min(1, 8 * dt))
		end
		if over then
			body.AssemblyLinearVelocity = over
		end

		-- Self-righting toward the ground (or straight up in the air). Past the limit it gives up: you fall.
		local targetUp = if grounded > 0 and not over then normal.Unit else Vector3.yAxis
		local axis = up:Cross(targetUp)
		local angle = math.asin(math.clamp(axis.Magnitude, 0, 1))
		if math.deg(angle) < tune.uprightLimit then
			local nonYaw = av - up * av:Dot(up)
			-- In the air: critically damped (rate 14 = 4 x gain 3.5). Any looser (6 and 1.5) and the parcel, falling at
			-- full gravity behind a floating bike, dragged the tail down until it back-flipped off every ramp.
			local gain = if grounded > 0 then tune.upright else 3.5
			local correct = if axis.Magnitude > 1e-4 then axis.Unit * angle * gain else Vector3.zero
			av = av - nonYaw + nonYaw:Lerp(correct, math.min(1, dt * (if grounded > 0 then 6 else 14)))
		end
		body.AssemblyAngularVelocity = av
	end

	-- The world's edge turns you round (Config.Edge): no going further out, and the nose swings back toward the city.
	-- Last, after flying and driving have set the velocity. Only stopping it left a boat parked facing the edge: with
	-- no forward speed, steering does nothing.
	local city = workspace:FindFirstChild("City")
	local flat = (body.Position - ((city and city:GetAttribute("Origin") :: Vector3?) or Vector3.zero))
		* Vector3.new(1, 0, 1)
	local edge = Config.Edge
	-- the 6,000-stud world (WorldBuilder) has its own centre and edge: whichever centre is nearer applies
	local world = workspace:FindFirstChild("World")
	local worldCentre = world and world:GetAttribute("Centre") :: Vector3?
	if worldCentre then
		local fromWorld = (body.Position - worldCentre) * Vector3.new(1, 0, 1)
		if fromWorld.Magnitude < flat.Magnitude then
			flat, edge = fromWorld, (world :: Instance):GetAttribute("Edge") :: number
		end
	end
	if flat.Magnitude > edge then
		local outward = flat.Unit
		local vel = body.AssemblyLinearVelocity
		local out = vel:Dot(outward)
		if out > -5 then
			body.AssemblyLinearVelocity = vel - outward * (out + 5)
		end
		local turn = yawOf(CFrame.lookAt(Vector3.zero, -outward)) - yawOf(cf)
		turn = (turn + math.pi) % (2 * math.pi) - math.pi -- the short way round
		if fly.on then
			fly.yaw += math.clamp(turn, -1.5 * dt, 1.5 * dt)
		else
			local av = body.AssemblyAngularVelocity
			body.AssemblyAngularVelocity = Vector3.new(av.X, math.clamp(turn * 2, -1.5, 1.5), av.Z)
		end
	end

	-- Speed FOV: feels faster without being faster.
	local speedNow = body.AssemblyLinearVelocity.Magnitude
	local fovTarget = if player:GetAttribute("Motion") == false then 70 else 70 + math.min(speedNow, 80) * 0.18
	camera.FieldOfView += (fovTarget - camera.FieldOfView) * math.min(1, dt * 4)
end)

---------------------------------------------------------------------------- guide + parcel label

local guideBeam: Beam? = nil
local guideRoot: Attachment? = nil -- the route pointer's ends (Terrain-parented, moved every frame)
local guideTip: Attachment? = nil
local parcelGui: BillboardGui? = nil

local beacon: Beam? = nil
-- the guide hangs on a local marker at the drop-off: the zone part may not have streamed in yet
local guideMarker = make("Part", {
	Name = "GuideMarker",
	Size = Vector3.new(1, 1, 1),
	Transparency = 1,
	Anchored = true,
	CanCollide = false,
	CanQuery = false,
	CanTouch = false,
})
local approachStep = math.huge -- 20-stud steps to the drop-off, for the rising ticks
-- an airdrop's ring and its bullseye (Config.Airdrop), drawn here: the server's zone part hadn't streamed in that
-- far up, and only the pillar showed (seen in play)
local function disc(size: number, transparency: number): BasePart
	return make("Part", {
		Name = "AirdropRing",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.3, size, size),
		Color = Color3.fromRGB(90, 255, 140),
		Material = Enum.Material.Neon,
		Transparency = transparency,
		Anchored = true,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
	})
end
local watchingDrop = false -- the camera is on an airdropped parcel until it lands
local function endDropWatch()
	local humanoid = myHumanoid()
	if watchingDrop and humanoid then
		camera.CameraSubject = humanoid
	end
	watchingDrop = false
end
local dropRing = disc(Config.Airdrop.radius * 2, 0.65)
local bullseye = disc(Config.Airdrop.radius * 0.3, 0.1)
local function updateGuide()
	local _, body = myVehicle()
	local airdrop = job ~= nil and job.kind == "airdrop"
	for k, d in { dropRing, bullseye } do
		d.Parent = if airdrop then workspace else nil
		if airdrop then
			d.CFrame = CFrame.new(job.zonePos + Vector3.new(0, 0.3 + k * 0.1, 0)) * CFrame.Angles(0, 0, math.rad(90))
		end
	end
	if not job or not body or (job.rules and job.rules.blind) then -- NO DIRECTIONS: no line, no light
		Directions.clear()
		if job then
			distLabel.Text = "Find it on the map (M)"
		end
		if guideBeam then
			guideBeam.Enabled = false
		end
		if beacon then
			beacon.Enabled = false
		end
		return
	end
	local zone = guideMarker
	zone.Position = job.zonePos
	-- along the roads for anything on wheels; boats and aircraft get the plain pointer below
	local medium = body:GetAttribute("Medium")
	local byRoad = Directions.update(
		body.Position,
		body.CFrame.LookVector,
		if medium == "water" or medium == "air" then nil else job.zonePos
	)
	zone.Parent = workspace
	local a1 = zone:FindFirstChild("GuideTarget") :: Attachment?
		or make("Attachment", { Name = "GuideTarget", Parent = zone })
	local top = zone:FindFirstChild("GuideTop") :: Attachment?
		or make("Attachment", { Name = "GuideTop", Parent = zone })
	top.WorldPosition = zone.Position + Vector3.new(0, 300, 0)
	if not guideBeam then
		-- the route pointer: a short soft trail from your vehicle toward the drop-off that fades at its tip:
		-- always there and always pointing the right way, never a line cutting across the whole city
		guideBeam = make("Beam", {
			Color = ColorSequence.new(Color3.fromRGB(40, 210, 100)), -- no glow: on the pale road a glow washed it white
			LightEmission = 0,
			Width0 = 1.2,
			Width1 = 0.3,
			FaceCamera = true,
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.15),
				NumberSequenceKeypoint.new(0.7, 0.4),
				NumberSequenceKeypoint.new(1, 1),
			}),
			Parent = workspace,
		})
		-- everyone gets a pillar of light over the drop-off and the line from you to it (navigation is never paid for)
		beacon = make("Beam", {
			Color = ColorSequence.new(Color3.fromRGB(90, 255, 140)),
			LightEmission = 1,
			Brightness = 3,
			Width0 = 10,
			Width1 = 6,
			FaceCamera = true,
			Transparency = NumberSequence.new(0.05, 0.55), -- solid at the base, still clear from across the city
			Parent = workspace,
		})
	end
	local beam = guideBeam :: Beam
	guideTip = guideTip or make("Attachment", { Name = "GuideTip", Parent = workspace.Terrain })
	guideRoot = guideRoot or make("Attachment", { Name = "GuideRoot", Parent = workspace.Terrain })
	-- along the road, from just outside the vehicle: drawn from inside it, the line cut through the cargo bed and
	-- the parcel toward the camera whenever the drop-off was behind you (seen in play)
	local function onGround(p: Vector3): Vector3
		local hit = workspace:Raycast(p + Vector3.new(0, 6, 0), Vector3.new(0, -20, 0), rayParams)
		return if hit then hit.Position + Vector3.new(0, 0.4, 0) else p
	end
	-- it always starts at your front bumper, where you're looking: a drop-off behind you shows as the line
	-- pointing back ("turn around") instead of a line drawn off-screen behind the camera;
	-- pointing back, it starts at the front corner on the side to turn to, so it runs beside the vehicle (under
	-- it, the vehicle hid it: seen in play)
	local cf = body.CFrame
	local front = body.Position + cf.LookVector * (body.Size.Z / 2 + 1.5)
	local ahead = (zone.Position - front) * Vector3.new(1, 0, 1)
	if ahead.Magnitude > 0.1 and ahead.Unit:Dot(cf.LookVector) < 0 then
		local side = if ahead:Dot(cf.RightVector) >= 0 then 1 else -1
		front += cf.RightVector * side * (body.Size.X / 2 + 1.5) * -ahead.Unit:Dot(cf.LookVector)
	end
	local toward = (zone.Position - front) * Vector3.new(1, 0, 1)
	if toward.Magnitude > 2 then -- 30 studs out at most; close to the drop-off it reaches the circle
		guideRoot.WorldPosition = onGround(front)
		guideTip.WorldPosition = onGround(front + toward.Unit * math.min(toward.Magnitude, 30))
	end
	beam.Attachment0, beam.Attachment1 = guideRoot, guideTip
	beam.Enabled = toward.Magnitude > 2 and not byRoad
	local pillar = beacon :: Beam
	pillar.Attachment0, pillar.Attachment1, pillar.Enabled = a1, top, true
	-- anticipation: close to the drop the pillar pulses (faster the closer) and a tick rises every 20 studs
	local dist = ((body.Position - zone.Position) * Vector3.new(1, 0, 1)).Magnitude
	if dist < 80 then
		local rate = 3 + (80 - dist) / 8
		pillar.Width0 = 10 + 4 * math.sin(os.clock() * rate)
		local step = math.floor(dist / 20)
		if step < approachStep then
			Audio.play("click", 1 + (4 - step) * 0.18, 0.45)
		end
		approachStep = step
	else
		pillar.Width0 = 10
		approachStep = math.huge
	end
	local left = math.max(0, math.floor((job.par or 0) - (os.clock() - (job.startedAt or os.clock()))))
	distLabel.Text = math.floor((if byRoad then Directions.length else (body.Position - zone.Position).Magnitude) / 3.6)
		.. " m"
	if left > 0 and not job.seconds then -- one clock at a time: a RUSH job has its own
		distLabel.Text ..= (if job.express then " · EXPRESS " else " · bonus ") .. string.format(
			"%d:%02d",
			left // 60,
			left % 60
		)
	end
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
	-- damage in readable stages: each one crossed gets its own crack, a shake and a word
	local STAGES = { { 75, "Dented!" }, { 50, "Cracked!" }, { 25, "Hanging by a thread!" } }
	local stage = 0
	local function show()
		local cond = parcel:GetAttribute("Condition") or 100
		local now = 0
		for k, st in STAGES do
			if cond <= st[1] then
				now = k
			end
		end
		if now > stage and job then
			Audio.play("hit", 0.85 - now * 0.12, 0.8) -- deeper each stage
			showPopup(STAGES[now][2], nil, if now == 3 then C.red else C.orange, 1.1)
			Ui.pop(card, 0.2)
		end
		stage = math.max(stage, now)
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
local spawnedAt = os.clock() -- the first board after a (re)spawn waits a moment
player.CharacterAdded:Connect(function()
	spawnedAt = os.clock()
	ragdolled = false
	table.clear(savedCollide)
end)

local pendingOffers: { any }? = nil -- the board waiting for you (reopened from the JOBS button)
local resultOpen = false

local function refreshJobsButton()
	jobsSlot.Visible = pendingOffers ~= nil and job == nil
	unfolded = false
	showMenu()
end

-- The job board: three cards, rarity-coloured. A vehicle-locked offer says which vehicle it needs:
-- if you own it, taking the job switches you into it; if not, the card is greyed out.
local showBoard: (offers: { any }) -> ()
local function backToBoard()
	if pendingOffers and not job and not resultOpen then
		showBoard(pendingOffers)
	end
end

local rerollSkill = 0 -- ranks of Picky (the server sends them with the CAREER screen)
local lastReroll = -math.huge -- the server enforces Config.RerollSeconds; this just keeps the button honest
local openGarageOn: (vehicle: string) -> () = function() end -- set once the menus exist (below)
local askedNotify = false -- Roblox notification opt-in: asked once a visit, on a level-up from level 5
showBoard = function(offers: { any })
	JobBoard.show({
		root = root,
		commas = commas,
		pick = function(k: number)
			remote:FireServer("Pick", k)
		end,
		reroll = function()
			lastReroll = os.clock()
			remote:FireServer("Reroll")
		end,
		rerollIn = function(): number
			return math.max(0, Config.RerollSeconds - 6 * rerollSkill - (os.clock() - lastReroll))
		end,
		seeVehicle = function(vehicle: string)
			openGarageOn(vehicle)
		end,
	}, offers)
end

jobsButton.Activated:Connect(backToBoard)

local menus = require(script.Parent:WaitForChild("Menus")).new({
	root = root,
	remote = remote,
	player = player,
	commas = commas,
	backToBoard = backToBoard,
	getJob = function()
		return job
	end,
	getPreset = function()
		return presetIndex
	end,
	setPreset = function(k: number)
		presetIndex, tune = k, Config.Presets[k]
	end,
})
-- the tuning garage at the Hub (src/client/Garage.luau): its own screen and showroom
local tuningGarage = require(script.Parent:WaitForChild("Garage")).new({
	remote = remote,
	player = player,
	commas = commas,
	hud = gui,
	getJob = function()
		return job
	end,
})
local showStore, showDex, showDaily, showSettings = menus.showStore, menus.showDex, menus.showDaily, menus.showSettings
local companyContext = {
	root = root,
	remote = remote,
	commas = commas,
	backToBoard = backToBoard,
	onJob = function(): boolean
		return job ~= nil
	end,
}
local garageContext = {
	root = root,
	remote = remote,
	commas = commas,
	backToBoard = backToBoard,
	getJob = function(): any?
		return job
	end,
}
settingsButton.Activated:Connect(showSettings)
openGarageOn = function(vehicle: string)
	GarageScreen.select(vehicle)
	remote:FireServer("GetProfile") -- the garage opens when the profile arrives
end

-- Growth: invite friends (Roblox's own invite prompt; friends in the server pay +10% each) and share
-- a screenshot of your best wipeouts (Roblox's capture sharing). Both are pcall-wrapped: where the
-- platform doesn't offer them, the buttons just don't appear.
local SocialService = game:GetService("SocialService")
local CaptureService = game:GetService("CaptureService")
task.spawn(function()
	local ok, yes = pcall(SocialService.CanSendGameInviteAsync, SocialService, player)
	canInvite = ok and yes == true
	showMenu()
end)
local function invite()
	pcall(SocialService.PromptGameInvite, SocialService, player)
end
inviteButton.Activated:Connect(invite)
local crashShot: string? = nil -- a screenshot from mid-flight in the latest crash
local function shareButton(contentId: string)
	local b, holder = Ui.button(root, "SHARE IT", C.pink, UDim2.fromOffset(200, 52), UDim2.new(0.5, -100, 0.3, 130))
	holder.ZIndex = 20
	Ui.pop(holder)
	b.Activated:Connect(function()
		holder:Destroy()
		pcall(CaptureService.PromptShareCapture, CaptureService, contentId, "", function() end, function() end)
	end)
	task.delay(6, function()
		if holder.Parent then
			holder:Destroy()
		end
	end)
end

-- The result screen: stars for condition, the pay breakdown, the coins and XP, NEXT JOB.
local function showResult(data: any)
	resultOpen = true
	local s = Ui.screen(root, "", nil, function()
		resultOpen = false
		backToBoard()
	end, true)
	-- tall enough for ten pay lines; on a phone the lines go on a card of their own beside it, where they're readable
	local wide = Ui.height() < 706
	local width, tall = if wide then 900 else 440, if wide then 494 else 650
	local fit = math.min(1, (Ui.height() - 16) / (tall + 40))
	local holder = make("Frame", {
		Size = UDim2.fromOffset(width, tall + 40),
		Position = UDim2.new(0.5, -width / 2 * fit, 0, 0),
		BackgroundTransparency = 1,
		Parent = s,
	}, { make("UIScale", { Scale = fit }) })
	local c = Ui.card(holder, UDim2.fromOffset(440, tall), UDim2.fromOffset(0, 40))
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
	local resultIcon = Ui.itemIcon(
		c,
		data.itemId,
		data.name,
		Ui.rarity[data.rarity] or Ui.rarity.Common,
		UDim2.fromOffset(96, 96),
		UDim2.fromOffset(if wide then 172 else 24, 168)
	)
	if data.new then
		task.delay(0.5, function()
			if resultIcon.Parent then
				stampNew(resultIcon, 44).Position = UDim2.new(1, -82, 0, -22) -- clear of the pay lines
			end
		end)
	end
	-- the party scales with the moment: a new item, a rare one, a perfect ride
	confetti(
		(if data.new then 25 else 0) + (rarityRank(data.rarity) - 1) * 12 + (if data.condition >= 90 then 15 else 0),
		Ui.rarity[data.rarity]
	)
	local lines = { { `{data.name} at {data.condition}%`, commas(data.base) } }
	if data.speedBonus > 0 then
		table.insert(lines, { "Speedy", "+" .. commas(data.speedBonus) })
	end
	if data.cleanBonus > 0 then
		table.insert(lines, { "No crash", "+" .. commas(data.cleanBonus) })
	end
	if (data.handoffBonus or 0) > 0 then
		table.insert(lines, { "In person", "+" .. commas(data.handoffBonus) })
	end
	for _, line in data.bonuses or {} do
		local what, much = string.match(line, "^(.-) ([%+x][%d%.]+%%?)$")
		table.insert(lines, { what or line, much or "", if what then C.gold else nil })
	end
	for _, record in data.records or {} do
		table.insert(lines, 1, { "NEW RECORD! " .. record, "", C.gold }) -- at the top: it's the news
	end
	for _, id in data.twists or {} do
		local t = Twists.get(id)
		local missed = data.broken[id]
		table.insert(lines, {
			t.name,
			if missed then "MISSED" else `+{math.floor(t.pay * 100 + 0.5)}%`,
			if missed then C.red else C.green,
		})
	end
	if (data.overtime or 0) > 0 then
		table.insert(lines, {
			`Overtime {data.overtime}`,
			if data.overtimeKept then "CLEARED" else "MISSED",
			if data.overtimeKept then C.green else C.red,
		})
	end
	for _, g in data.grown or {} do
		local name = if g.kind == "vehicle" then Config.Vehicles[g.id].name else g.id
		table.insert(lines, {
			if g.up
				then `{name}: RANK {g.rank}!{if g.prize then `  +{commas(g.prize)} coins` else ""}`
				else `{name}: next rank`,
			`{g.into}/{g.need}`,
			if g.up then C.gold else C.muted,
		})
	end
	if (data.crew or 0) > 0 then
		table.insert(lines, { "Your couriers paid in", "+" .. commas(data.crew), C.gold })
	end
	if (data.multiplier or 1) > 1 then
		table.insert(lines, { "Bonus", "x" .. (math.floor(data.multiplier * 10 + 0.5) / 10) })
	end
	local listY = 168
	local list = if wide then Ui.card(holder, UDim2.fromOffset(450, tall), UDim2.fromOffset(450, 40)) else c
	local left, top, step = 132, listY, 23
	if wide then
		left, top, step = 20, 18, 32
	end
	for k, line in lines do
		if k > 12 then
			break
		end
		local y = top + (k - 1) * step -- ten lines fit: records, the bonuses, chain and event
		Ui.text({
			Size = UDim2.new(1, -left - (if line[2] == "" then 20 else 118), 0, step - 4),
			Position = UDim2.fromOffset(left, y),
			Text = withCommas(line[1]),
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = list,
		}, true)
		Ui.text({
			Size = UDim2.fromOffset(90, step - 4),
			Position = UDim2.new(1, -110, 0, y),
			Text = withCommas(line[2]),
			TextColor3 = line[3],
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = list,
		}, true)
	end
	local y = math.max(listY + 100, listY + (if wide then 0 else math.min(#lines, 12) * 23)) + 8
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
	local level = player:GetAttribute("Level") or 1
	local at, what = nextUnlock(level)
	if at then
		local more = Progress.deliveriesTo(at, level, player:GetAttribute("XpInto") or 0, Progress.xpFor(data.total)) -- not data.xp: the first delivery's is boosted
		Ui.text({
			Size = UDim2.new(1, -60, 0, 24),
			Position = UDim2.new(0, 30, 0, y + 108),
			Text = if more <= 10
				then `{what}: about {more} more {if more == 1 then "delivery" else "deliveries"}!`
				else `Next: {what} at level {at}`,
			Parent = c,
		}, true)
	end
	local nextJob = if canInvite
		then Ui.button(c, "NEXT JOB", C.green, UDim2.fromOffset(230, 60), UDim2.new(0, 20, 1, -80))
		else Ui.button(c, "NEXT JOB", C.green, UDim2.fromOffset(260, 60), UDim2.new(0.5, -130, 1, -80))
	if canInvite then
		Ui.button(c, "INVITE +10%", C.blue, UDim2.fromOffset(160, 60), UDim2.new(1, -180, 1, -80)).Activated
			:Connect(invite)
	end
	nextJob.Activated:Connect(Ui.close)
	Ui.pop(c)
	if wide then
		Ui.pop(list)
	end
	task.delay(9, function()
		if c.Parent then
			Ui.close()
		end
	end)
end

-- Playtime gifts (Config.PlaytimeGifts): eight through the first hour of every visit. The button counts down
-- to the next and says CLAIM! when one is ready; the screen shows them all.
local giftClaimed: { [number]: boolean } = {}
local function giftElapsed(): number
	return workspace:GetServerTimeNow() - (player:GetAttribute("SessionStart") or workspace:GetServerTimeNow())
end
local function giftText(g: any): string
	local parts = {}
	if g.coins then
		table.insert(parts, `{commas(g.coins)} COINS`)
	end
	if g.lucky then
		table.insert(parts, `{g.lucky} MIN x2 COINS`)
	end
	if g.rare then
		table.insert(parts, `{string.upper(g.rare)} JOB`)
	end
	return table.concat(parts, " + ")
end
local giftsOpen = 0 -- bumps each time the screen is built, so an old screen's timer loop stops
local giftsScreen: Instance? = nil
local giftsWanted = false -- the GIFTS button was pressed: open the screen when the list arrives
local function showGifts(data: any)
	for k, g in data.list do
		giftClaimed[k] = g.claimed
	end
	giftsOpen += 1
	local token = giftsOpen
	local s = Ui.screen(root, "PLAYTIME GIFTS", C.pink, backToBoard)
	giftsScreen = s
	Ui.text({
		Size = UDim2.fromOffset(800, 30),
		Position = UDim2.new(0.5, -400, 0, 84),
		Text = "Keep playing: a new gift unlocks every few minutes!",
		Parent = s,
	})
	local timers = {}
	for k, g in data.list do
		local col, row = (k - 1) % 4, (k - 1) // 4
		local c = Ui.card(s, UDim2.fromOffset(250, 230), UDim2.new(0.5, -530 + col * 270, 0, 130 + row * 250))
		Ui.text({
			Size = UDim2.new(1, -20, 0, 44),
			Position = UDim2.fromOffset(10, 10),
			Text = `{g.minutes} MIN`,
			TextColor3 = C.pink,
			Stroke = 3,
			Parent = c,
		})
		Ui.text(
			{ Size = UDim2.new(1, -20, 0, 60), Position = UDim2.fromOffset(10, 62), Text = giftText(g), Parent = c },
			true
		)
		local button = Ui.button(c, "", C.green, UDim2.new(1, -30, 0, 56), UDim2.new(0, 15, 1, -72))
		local label = button:FindFirstChildOfClass("TextLabel") :: TextLabel
		timers[k] = function()
			local left = g.minutes * 60 - giftElapsed()
			if giftClaimed[k] then
				Ui.disable(button, "CLAIMED")
			elseif left > 0 then
				Ui.disable(button, string.format("%d:%02d", left // 60, math.floor(left) % 60))
			else
				label.Text = "CLAIM!"
				button.Active, button.Interactable = true, true
				button.BackgroundColor3 = C.green;
				(button.Parent :: Frame).BackgroundColor3 = Ui.darker(C.green)
			end
		end
		button.Activated:Connect(function()
			if not giftClaimed[k] and g.minutes * 60 - giftElapsed() <= 0 then
				giftClaimed[k] = true
				confetti(40)
				Audio.play("reveal", 1.2, 0.5)
				remote:FireServer("ClaimGift", k)
			end
		end)
		Ui.pop(c, 0.2 + k * 0.03)
	end
	task.spawn(function()
		while token == giftsOpen and s.Parent do
			for _, tick in timers do
				tick()
			end
			task.wait(0.5)
		end
	end)
end
giftsButton.Activated:Connect(function()
	giftsWanted = true
	remote:FireServer("GetGifts")
end)
task.spawn(function()
	while true do
		task.wait(1)
		local ready = false
		for k, g in Config.PlaytimeGifts do
			ready = ready or (not giftClaimed[k] and g.minutes * 60 <= giftElapsed())
		end
		if ready ~= giftWaiting then
			giftWaiting = ready
			showMenu()
		end
		if ready then
			Ui.pop(giftsSlot, 0.3) -- a little bounce every second until they look
		end
	end
end)

for b, ask in
	{
		[garageButton] = "GetProfile",
		[storeButton] = "GetStore",
		[dexButton] = "GetDex",
		[dailyButton] = "GetDaily",
		[companyButton] = "GetCompany",
		[topButton] = "GetBoards",
	}
do
	b.Activated:Connect(function()
		remote:FireServer(ask)
	end)
end

local lastDex: any = nil -- the last Dex sent, so the shelf can refresh in place
local function onMessage(kind: string, data: any)
	if kind == "Boards" then
		menus.showBoards(data)
	elseif kind == "Profile" then
		GarageScreen.show(garageContext, data)
	elseif kind == "Garage" then
		Ui.close() -- any open menu
		tuningGarage.open(data)
	elseif kind == "Tuned" then
		tuningGarage.tuned(data)
	elseif kind == "Daily" then
		showDaily(data)
	elseif kind == "Gifts" then
		if giftsWanted or (giftsScreen and giftsScreen.Parent) then
			giftsWanted = false
			showGifts(data) -- opened from the button, or refreshed after a claim
		else
			for k, g in data.list do
				giftClaimed[k] = g.claimed
			end
		end
	elseif kind == "Golden" then
		Audio.play("star", 1.25, 0.7)
		confetti(25, C.gold)
		showPopup(`GOLDEN PARCEL! +{commas(data.coins)}`, `{data.found} found so far`, C.gold, 1.6)
	elseif kind == "Gnome" then
		Audio.play("star", 1.5, 0.7)
		local milestone = if data.bonus > 0 then `   Milestone +{commas(data.bonus)}!` else ""
		if data.bonus > 0 then
			confetti(40, C.green)
		end
		showPopup(
			`GNOME FOUND! +{commas(data.coins + data.bonus)}`,
			`{data.found} of {data.total} gnomes{milestone}`,
			C.green,
			2
		)
	elseif kind == "TrialStart" then
		Audio.play("star", 0.8, 0.5)
		trialRun = { name = data.name, t0 = data.t0, best = data.best }
		showPopup(`TIME TRIAL: {string.upper(data.name)}`, "Ride to the finish gate!", C.teal, 1.5)
	elseif kind == "TrialEnd" then
		trialRun = nil
		if data.timedOut then
			showPopup("TRIAL ABANDONED", data.name, C.orange, 1.5)
		else
			Audio.play("star", 1.25, 0.8)
			if data.newBest then
				confetti(30, C.teal)
			end
			local paid = if data.coins > 0 then `  +{commas(data.coins)}` else ""
			showPopup(
				string.format("%.2f s%s", data.seconds, if data.newBest then "  NEW BEST!" else ""),
				string.format("%s · best %.2f s%s", data.name, data.best, paid),
				C.teal,
				2.5
			)
		end
	elseif kind == "Dex" then
		lastDex = data
		showDex(data, nil, "objects")
	elseif kind == "Shelf" then
		if lastDex then
			lastDex.shelf = data
			showDex(lastDex, nil, "shelf")
		end
	elseif kind == "Store" then
		showStore(data)
	elseif kind == "Offers" then
		job = nil
		refreshJobsButton()
		showJobCard(nil)
		pendingOffers = data
		refreshJobsButton()
		if not resultOpen then
			if os.clock() - spawnedAt < 4 then
				-- just spawned: let them see the city first, then the board
				task.delay(2.5, function()
					if pendingOffers == data and not job and not resultOpen then
						showBoard(data)
					end
				end)
			else
				showBoard(data)
			end
		end
	elseif kind == "Job" then
		job = data
		data.startedAt = os.clock()
		pendingOffers = nil -- before closing: a menu that closes goes back to the board if there is one
		Ui.close()
		refreshJobsButton()
		reveal(data, function()
			if job ~= data then
				return -- the job ended during the reveal
			end
			showJobCard(data)
			if player:GetAttribute("Deliveries") == 0 then
				rollUntil = os.clock() + 4
			end
			if data.kind == "customer" then
				showPopup("CUSTOMER ON FOOT!", "Find them at the green light!", C.green, 2.5)
			elseif data.kind == "rope" then
				showPopup("ROOFTOP DROP!", "Hover over the roof and lower the crate onto the light", C.green, 3)
			elseif data.kind == "airdrop" then
				showPopup(
					"AIRDROP!",
					if UserInputService.TouchEnabled
						then "Fly over the ring and hit DROP. Dead centre pays double!"
						else "Fly over the ring and press F. Dead centre pays double!",
					C.green,
					3
				)
			elseif data.fragile and not data.hunt then
				showPopup("FRAGILE!", "Go easy on bumps!", C.orange, 2)
			end
		end)
	elseif kind == "Stop" then
		if job then
			job.zonePos = data.zonePos
		end
	elseif kind == "Twist" then
		if data.broken then
			markTwist(data.id, C.red, Twists.get(data.id).name .. "  MISSED")
			Audio.play("lost", 1, 0.5)
			showPopup(string.upper(data.why), "The rest of the job still pays", C.red, 1.6)
		elseif data.done then
			markTwist(data.id, C.green, Twists.get(data.id).name .. "  DONE")
			Audio.play("star", 1.3, 0.6)
		else
			local c = twistChips[data.id]
			if c then
				c.text.Text = `{c.label}  {math.floor(data.count * 10) / 10}`
			end
		end
	elseif kind == "Company" then
		CompanyScreen.show(companyContext, data)
	elseif kind == "Career" then
		rerollSkill = data.skills.Reroll or 0
		CareerMenu.show(root, data, remote, backToBoard)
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
		if player:GetAttribute("Motion") ~= false then
			camera.FieldOfView = 90 -- the crash punch (off with Screen shake off)
		end
		-- crash camera: follow the flying rider, not the vehicle left behind
		camera.CameraSubject = (character:FindFirstChild("Head") :: BasePart?) or humanoid
		crashShot = nil
		task.delay(0.5, function() -- mid-flight: the shot worth sharing if this turns out to be a record
			pcall(CaptureService.CaptureScreenshot, CaptureService, function(contentId: string)
				crashShot = contentId
			end)
		end)
		Audio.play("crash", 1, 0.9)
		Audio.play("thud")
		local streak = player:GetAttribute("Streak") or 0
		showPopup(
			CRASH_WORDS[math.random(#CRASH_WORDS)],
			if streak >= 3 and job then `x{streak} clean streak lost!` else nil,
			Color3.fromRGB(255, 120, 80),
			1.4
		)
		if streak >= 3 and job then -- the loss, felt (the server resets it when this job is delivered)
			streakChip.Text = `STREAK x{streak} LOST`
			streakChip.TextColor3 = C.red
			Ui.pop(streakChip, 0.25)
		end
	elseif kind == "Dropped" then
		-- airdrop: watch it come down (back to the plane when it lands: Delivered or Lost)
		showPopup("PARCEL AWAY!", "Come on, land in the middle...", C.green, 1.5)
		if typeof(data) == "Instance" and data:IsA("BasePart") then
			watchingDrop = true
			camera.CameraSubject = data
		end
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
		endDropWatch()
		-- coins fly from the middle of the screen into the coin counter
		for k = 1, math.clamp(math.floor(data.total / 40) + 4, 4, 14) do
			local start = UDim2.new(0.5, math.random(-140, 140), 0.45, math.random(-60, 60))
			local coin = Ui.coin(root, 30, start)
			coin.ZIndex = 30
			local tween = TweenService:Create(
				coin,
				TweenInfo.new(0.55 + k * 0.05, Enum.EasingStyle.Quad, Enum.EasingDirection.In),
				{ Position = UDim2.fromOffset(25, 24), Size = UDim2.fromOffset(22, 22) }
			)
			task.delay(0.35 + k * 0.04, function()
				tween:Play()
			end)
			tween.Completed:Once(function()
				coin:Destroy()
				Ui.pop(coinPill, 0.12)
				Audio.play("coin", 1 + k * 0.05, 0.25) -- each coin a little higher: a rising chime
			end)
		end
		cleanCombo = if data.cleanBonus > 0 then cleanCombo + 1 else 0
		Audio.play("deliver", 1 + math.min(cleanCombo, 8) * 0.06) -- rising pitch on a clean streak
		job = nil
		refreshJobsButton()
		showJobCard(nil)
		showResult(data)
	elseif kind == "Lost" then
		endDropWatch()
		if string.find(data, "THIEF", 1, true) then
			Audio.play("thief")
		else
			Audio.play("lost", 1, 0.4)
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
		if data.best and crashShot then
			shareButton(crashShot)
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
		Audio.play("news", 1, 0.5)
		task.delay(4.5, function()
			banner:Destroy()
		end)
	elseif kind == "LevelUp" then
		task.spawn(function()
			while resultOpen or Ui.isOpen() do -- its own moment, back on the road (it covered the card and the job board)
				task.wait(0.2)
			end
			Audio.play("levelup")
			confetti(70)
			local sub = (if (data.coins or 0) > 0 then `+{commas(data.coins)} coins` else "")
				.. (
					if #data.districts > 0
						then "  ·  New district: " .. table.concat(data.districts, ", ") .. "!"
						else ""
				)
			showPopup("LEVEL " .. data.level .. "!", sub, Color3.fromRGB(140, 220, 255), 3)
		end)
		-- After a win is when players say yes, but not the first one: Roblox's prompt covers everything and takes every
		-- click (and screenshots in Studio don't show it), so it sat on top of a new player's first job board.
		if not askedNotify and data.level >= 5 then
			askedNotify = true
			task.delay(4, function()
				local service = game:GetService("ExperienceNotificationService")
				local ok, can = pcall(service.CanPromptOptInAsync, service)
				if ok and can then
					pcall(service.PromptOptIn, service)
				end
			end)
		end
	elseif kind == "Bonus" then
		if string.find(data, "Near miss", 1, true) then
			Audio.play("whoosh")
			if math.random() < 0.5 then
				Audio.play("horn", 1, 0.5)
			end
		else
			Audio.play(if string.find(data, "BOOST", 1, true) then "boost" else "coin")
		end
		showPopup(withCommas(data), nil, C.gold, 1.2)
	end
end
remote.OnClientEvent:Connect(onMessage)
earlyListener:Disconnect()
for _, m in early do
	task.spawn(onMessage, table.unpack(m, 1, m.n))
end
table.clear(early)
