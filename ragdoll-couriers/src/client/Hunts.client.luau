-- Special Deliveries (shared Hunts.luau): what's after you, and what it throws at you. Everyone sees the creature after
-- everyone's vehicle (body attribute Hunt); the attacks run only for your own, and the server is told when one lands.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Hunts = require(Shared:WaitForChild("Hunts"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local Monsters = require(script.Parent:WaitForChild("Monsters"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour

local player = Players.LocalPlayer
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local FLAT = Vector3.new(1, 0, 1)

---------------------------------------------------------------------------- the words and the stars

local gui = Instance.new("ScreenGui")
gui.Name = "Hunts"
gui.ResetOnSpawn = false
gui.DisplayOrder = 2
gui.Parent = player:WaitForChild("PlayerGui")
local root = Ui.root(gui)
local title = Ui.text({
	Size = UDim2.fromOffset(700, 58),
	Position = UDim2.new(0.5, -350, 0, 166),
	Text = "",
	Stroke = 5,
	Visible = false,
	Parent = root,
})
local tip = Ui.text({
	Size = UDim2.fromOffset(700, 26),
	Position = UDim2.new(0.5, -350, 0, 226),
	Text = "",
	Visible = false,
	Parent = root,
})
local said = 0
local function say(big: string, small: string, colour: Color3, seconds: number)
	said += 1
	local mine = said
	title.Text, title.TextColor3, title.Visible = big, colour, true
	tip.Text, tip.Visible = small, true
	Ui.pop(title, 0.35)
	task.delay(seconds, function()
		if said == mine then
			title.Visible, tip.Visible = false, false
		end
	end)
end
-- three stars: how the job stands so far
local bar = Ui.make("Frame", {
	Size = UDim2.fromOffset(150, 44),
	Position = UDim2.new(0.5, -75, 0, 114), -- under the job card
	BackgroundColor3 = C.ink,
	BackgroundTransparency = 0.15,
	Visible = false,
	Parent = root,
}, { Ui.corner(6) })
local stars = {}
for k = 1, 3 do
	stars[k] = Ui.text({
		Size = UDim2.fromOffset(38, 38),
		Position = UDim2.fromOffset(10 + (k - 1) * 46, 3),
		Text = "★",
		Font = Enum.Font.GothamBlack,
		TextColor3 = C.gold,
		Parent = bar,
	})
end

---------------------------------------------------------------------------- the attacks (your own vehicle)

type Chase = {
	body: BasePart,
	hunt: Hunts.Hunt,
	mine: boolean,
	rig: Monsters.Rig?,
	at: Vector3, -- where the creature is
	face: Vector3,
	born: number,
	nextAttack: number,
	hits: number,
	lastHit: number,
	extra: { [string]: any },
}
local chases: { [BasePart]: Chase } = {}

local HIT = { "OOF!", "RIGHT IN THE PARCEL!", "THAT'S GOING TO LEAVE A MARK!", "DODGE, THEN!" }
local function caught(c: Chase, from: Vector3, up: number)
	if os.clock() - c.lastHit < 1 or chases[c.body] ~= c then
		return
	end
	c.lastHit = os.clock()
	c.hits += 1
	Monsters.knock(c.body, from, up)
	remote:FireServer("HuntHit")
	local left = Hunts.stars(c.hits)
	for k, s in stars do
		s.TextColor3 = if k <= left then C.gold else C.dark
	end
	Ui.pop(bar, 0.3)
	say(HIT[math.random(#HIT)], "", C.red, 1)
end
local function near(c: Chase, at: Vector3, radius: number): boolean
	local off = c.body.Position - at
	return (off * FLAT).Magnitude < radius and off.Y < 14
end
-- where you'll be in `t` seconds if you do nothing about it
local function ahead(c: Chase, t: number): Vector3
	return Monsters.ground(c.body.Position + c.body.AssemblyLinearVelocity * FLAT * t)
end
local function lob(from: Vector3, to: Vector3, seconds: number, make: () -> (CFrame) -> (), high: number)
	local move = make()
	local t0 = os.clock()
	local link: RBXScriptConnection
	link = RunService.RenderStepped:Connect(function()
		local s = math.min(1, (os.clock() - t0) / seconds)
		local at = from:Lerp(to, s) + Vector3.yAxis * math.sin(s * math.pi) * high
		move(CFrame.new(at) * CFrame.Angles(s * 7, s * 5, 0))
		if s >= 1 then
			link:Disconnect()
		end
	end)
end
local function fireball(size: number, seconds: number): (CFrame) -> ()
	local ball = Monsters.part({
		Shape = Enum.PartType.Ball,
		Size = Vector3.one * size,
		Color = Color3.fromRGB(255, 190, 70),
		Material = Enum.Material.Neon,
	})
	local fire = Instance.new("Fire")
	fire.Size, fire.Heat = size * 3, 0
	fire.Parent = ball
	task.delay(seconds, ball.Destroy, ball)
	return function(cf)
		ball.CFrame = cf
	end
end

local attack: { [string]: (Chase) -> () } = {}

function attack.Dragon(c: Chase)
	local h = c.hunt
	c.extra.roar = os.clock()
	Monsters.sound("roar", c.at, 1.05, 0.5)
	-- one at you, and past the first few seconds one either side of the road as well
	local shots = { ahead(c, h.warn) }
	if os.clock() - c.born > 14 then
		local side = c.body.CFrame.RightVector * FLAT * (if math.random() < 0.5 then 22 else -22)
		table.insert(shots, Monsters.ground(shots[1] + side))
	end
	for _, spot in shots do
		lob(c.extra.mouth or c.at, spot, h.warn, function()
			return fireball(5, h.warn)
		end, 6)
		Monsters.warn(spot, h.radius, h.warn, Color3.fromHex(h.colour), function()
			Monsters.bang(spot + Vector3.yAxis * 2, h.radius)
			if near(c, spot, h.radius) then
				caught(c, spot, 14)
			end
		end)
	end
end

function attack.Meteor(c: Chase)
	local h = c.hunt
	local direct = math.random() < 0.4
	local side = c.body.CFrame.RightVector * FLAT * (if direct then 0 else math.random(-26, 26))
	local spot = Monsters.ground(ahead(c, h.warn + (if direct then 0 else math.random() * 0.8)) + side)
	local size = 0.8 + math.random() * 0.9
	lob(spot + Vector3.new(math.random(-60, 60), 210, math.random(-60, 60)), spot, h.warn, function()
		local rock = Monsters.new("Meteor", size)
		local tail = Monsters.part({ Size = Vector3.one * 2, Transparency = 1 })
		local fire = Instance.new("Fire")
		fire.Size, fire.Heat = 14, 0
		fire.Parent = tail
		task.delay(h.warn + 0.02, function()
			tail:Destroy()
			if rock then
				rock:destroy()
			end
		end)
		return function(cf)
			tail.CFrame = cf
			if rock then
				rock:place(cf)
			end
		end
	end, 0)
	Monsters.warn(spot, h.radius, h.warn, Color3.fromHex(h.colour), function()
		Monsters.bang(spot + Vector3.yAxis * 2, h.radius)
		if near(c, spot, h.radius) then
			caught(c, spot, 14)
		end
	end)
end

-- Airborne, it comes down on a spot ahead of you; as you go by, it pecks.
function attack.Goose(c: Chase)
	local h, X = c.hunt, c.extra
	local off = (c.body.Position - c.at) * FLAT
	if off.Magnitude < 34 then
		local spot = ahead(c, h.warn)
		X.peck = os.clock()
		Monsters.warn(spot, h.radius * 0.75, h.warn, Color3.fromHex(h.colour), function()
			Monsters.shockwave(spot, h.radius)
			Monsters.sound("honk", c.at, 0.5, 0.6)
			if near(c, spot, h.radius * 0.75) then
				caught(c, spot, 12)
			end
		end)
	else
		local fly = 1.5
		local spot = ahead(c, fly + 0.25)
		X.leap = { from = c.at, to = spot, t0 = os.clock(), seconds = fly }
		Monsters.sound("honk", c.at, 0.42, 0.9)
		Monsters.warn(spot, h.radius, fly, Color3.fromHex(h.colour), function()
			Monsters.shockwave(spot, 26)
			if near(c, spot, h.radius) then
				caught(c, spot, 16)
			end
		end)
	end
end

function attack.Ufo(c: Chase)
	c.extra.beamUntil = os.clock() + 3.4
	c.extra.inside = 0
	Monsters.sound("warble", c.at, 1, 0.9)
end

---------------------------------------------------------------------------- how each one moves

local function towards(c: Chase, goal: Vector3, rate: number, dt: number)
	c.at = c.at:Lerp(goal, 1 - math.exp(-rate * dt))
end

local move: { [string]: (Chase, number, number) -> () } = {}

-- Out in front where you can see it, sweeping from side to side, its head turned back at you.
function move.Dragon(c: Chase, t: number, dt: number)
	local v = c.body.AssemblyLinearVelocity * FLAT
	local look = if v.Magnitude > 8 then v.Unit else c.body.CFrame.LookVector * FLAT
	c.face = (c.face:Lerp(look, 1 - math.exp(-2 * dt)) * FLAT).Unit
	local side = c.face:Cross(Vector3.yAxis)
	local arrive = math.clamp(t / 2, 0, 1) -- it comes over your head from behind
	towards(
		c,
		c.body.Position
			+ c.face * (-90 + 185 * arrive)
			+ side * math.clamp(math.sin(t * 0.7) * 1.8, -1, 1) * 44
			+ Vector3.yAxis * (26 - 19 * arrive + math.sin(t * 2.2) * 3), -- low enough to stay on the screen
		5,
		dt
	)
	local rig = c.rig :: Monsters.Rig
	local bank = math.cos(t * 0.7) * -0.35
	local at = CFrame.lookAt(c.at, c.at + c.face) * CFrame.Angles(0, 0, bank)
	local flap = math.sin(t * 7)
	local roaring = math.clamp(1 - (os.clock() - (c.extra.roar or 0)), 0, 1)
	-- the neck swings round towards you
	local you = at:PointToObjectSpace(c.body.Position)
	local yaw = math.clamp(math.atan2(-you.X, -you.Z), -2.2, 2.2)
	local neck = CFrame.Angles(0, yaw * 0.85, 0) * CFrame.Angles(-0.25 - roaring * 0.2, 0, 0)
	rig:place(at, {
		WingL = CFrame.Angles(0, 0, -flap * 0.65),
		WingR = CFrame.Angles(0, 0, flap * 0.65),
		Tail = CFrame.Angles(math.sin(t * 2) * 0.12, math.sin(t * 1.6) * 0.35, 0),
		Head = neck,
	})
	c.extra.mouth = (rig.parts.Head.CFrame * CFrame.new(0, rig.parts.Head.Size.Y * 0.2, -rig.parts.Head.Size.Z * 0.5)).Position
	if flap > 0.95 and os.clock() - (c.extra.flap or 0) > 0.6 then
		c.extra.flap = os.clock()
		Monsters.sound("flap", c.at, 0.8, 0.6)
	end
end

-- On foot behind you at its own pace, whatever yours is; from there it leaps ahead (attack.Goose).
function move.Goose(c: Chase, t: number, dt: number)
	local X, rig = c.extra, c.rig :: Monsters.Rig
	local leap = X.leap
	local legs, wings, nod, lift = 0, 0.1, 0, 0
	if leap then
		local s = (os.clock() - leap.t0) / leap.seconds
		if s >= 1 then
			c.at, X.leap = leap.to, nil
		else
			c.at = leap.from:Lerp(leap.to, s)
			lift = math.sin(s * math.pi) * 38
			wings = 1.1 + math.sin(t * 22) * 0.5
			legs = 0.5
			local way = (leap.to - leap.from) * FLAT
			c.face = if way.Magnitude > 1 then way.Unit else c.face
		end
	else
		local off = (c.body.Position - c.at) * FLAT
		if off.Magnitude > 14 then
			c.face = (c.face:Lerp(off.Unit, 1 - math.exp(-6 * dt)) * FLAT).Unit
			c.at += c.face * math.min(42 * dt, off.Magnitude - 14)
		end
		c.at = Vector3.new(c.at.X, Monsters.ground(Vector3.new(c.at.X, c.body.Position.Y, c.at.Z)).Y, c.at.Z)
		legs = math.sin(t * 11) * 0.65
		wings = 0.35 + math.sin(t * 11) * 0.15
		local peck = os.clock() - (X.peck or 0)
		nod = if peck < c.hunt.warn + 0.25
			then math.sin(math.clamp(peck / c.hunt.warn, 0, 1) ^ 3 * math.pi * 0.5) * 1.2
			else 0
	end
	rig:place(CFrame.lookAt(c.at, c.at + c.face) + Vector3.yAxis * (lift + math.abs(math.sin(t * 11)) * 1.2), {
		LegL = CFrame.Angles(legs, 0, 0),
		LegR = CFrame.Angles(if leap then legs else -legs, 0, 0),
		WingL = CFrame.Angles(0, 0, -wings) * CFrame.Angles(0, -wings * 0.5, 0),
		WingR = CFrame.Angles(0, 0, wings) * CFrame.Angles(0, wings * 0.5, 0),
		Head = CFrame.Angles(-nod + math.sin(t * 11) * 0.06, 0, 0),
	})
end

-- Overhead and a little ahead. The beam's spot slides after you slower than you can ride: stay in it and up you go.
function move.Ufo(c: Chase, t: number, dt: number)
	local X, rig = c.extra, c.rig :: Monsters.Rig
	local beam = os.clock() < (X.beamUntil or 0)
	local v = c.body.AssemblyLinearVelocity * FLAT
	-- waits out in front, low enough to see, then the beam slides back at you
	local look = if v.Magnitude > 8 then v.Unit else c.body.CFrame.LookVector * FLAT
	local goal = c.body.Position
		+ (if beam then v * 0.15 else look * 80)
		+ Vector3.new(math.sin(t * 1.3) * 14, if beam then 26 else 16, math.cos(t) * 14)
	if beam then
		local step = goal - c.at
		c.at += step.Unit * math.min(step.Magnitude, 36 * dt)
	else
		towards(c, goal, 3, dt)
	end
	rig:place(CFrame.new(c.at) * CFrame.Angles(math.sin(t * 2) * 0.08, 0, math.cos(t * 1.7) * 0.08), {
		Ring = CFrame.Angles(0, t * 2.5, 0),
	})
	local cone = X.cone
	if not cone then
		cone = Monsters.part({
			Shape = Enum.PartType.Cylinder,
			Color = Color3.fromHex(c.hunt.colour),
			Material = Enum.Material.Neon,
			Transparency = 0.7,
		})
		X.cone = cone
	end
	cone.Transparency = if beam then 0.68 + math.sin(t * 20) * 0.05 else 1
	if beam then
		local floor = Monsters.ground(Vector3.new(c.at.X, c.body.Position.Y, c.at.Z))
		local tall = c.at.Y - floor.Y
		cone.Size = Vector3.new(tall, c.hunt.radius * 2, c.hunt.radius * 2)
		cone.CFrame = CFrame.new(floor + Vector3.yAxis * tall / 2) * CFrame.Angles(0, 0, math.rad(90))
		if c.mine and ((c.body.Position - c.at) * FLAT).Magnitude < c.hunt.radius then
			X.inside = (X.inside or 0) + dt
			if X.inside > c.hunt.warn then
				X.inside, X.beamUntil = 0, 0
				Monsters.sound("warble", c.at, 1.5, 1)
				caught(c, c.body.Position - c.body.CFrame.RightVector, 28)
			end
		else
			X.inside = 0
		end
	end
end

function move.Meteor() end

---------------------------------------------------------------------------- starting and stopping

local SCALE = { Dragon = 1.15, Goose = 0.36, Ufo = 0.75 }
local function stop(body: BasePart)
	local c = chases[body]
	if c then
		chases[body] = nil
		if c.rig then
			c.rig:destroy()
		end
		if c.extra.cone then
			c.extra.cone:Destroy()
		end
		if c.mine then
			bar.Visible = false
		end
	end
end
local function start(body: BasePart)
	stop(body)
	local id = body:GetAttribute("Hunt")
	if not id then
		return
	end
	local hunt = Hunts.get(id)
	local back = body.CFrame.LookVector * FLAT * -80
	local mine = body.Parent ~= nil and body.Parent.Name == player.Name
	local wait = if mine then 3.2 else 0 -- the reveal card first, and a moment to pull away
	chases[body] = {
		body = body,
		hunt = hunt,
		mine = mine,
		rig = if SCALE[id] then Monsters.new(id, SCALE[id]) else nil,
		at = body.Position + back + Vector3.yAxis * (if id == "Goose" then 0 else 40),
		face = -back.Unit,
		born = os.clock() + wait,
		nextAttack = os.clock() + wait + 2.6,
		hits = 0,
		lastHit = 0,
		extra = {},
	}
	if mine then
		for _, s in stars do
			s.TextColor3 = C.gold
		end
		local c = chases[body]
		task.delay(wait, function()
			if chases[body] == c then
				bar.Visible = true
				say(hunt.intro, hunt.tip, Color3.fromHex(hunt.colour), 3)
				Audio.play(
					({ Dragon = "roar", Goose = "honk", Meteor = "boom", Ufo = "warble" })[id],
					if id == "Goose" then 0.45 else 0.95,
					1
				)
			end
		end)
	end
end

local vehicles = workspace:WaitForChild("Vehicles")
local function watch(model: Instance)
	local body = model:WaitForChild("Body", 20) :: BasePart?
	if body then
		body:GetAttributeChangedSignal("Hunt"):Connect(function()
			start(body)
		end)
		start(body)
		body.Destroying:Connect(function()
			stop(body)
		end)
	end
end
vehicles.ChildAdded:Connect(watch)
for _, m in vehicles:GetChildren() do
	task.spawn(watch, m)
end

RunService.RenderStepped:Connect(function(dt)
	local now = os.clock()
	for body, c in chases do
		if not body:IsDescendantOf(workspace) then
			stop(body)
			continue
		end
		if now < c.born then
			c.at = body.Position + c.face * -80 + Vector3.yAxis * (if c.hunt.id == "Goose" then 0 else 40)
		end
		if c.rig then
			move[c.hunt.id](c, math.max(0, now - c.born), math.min(dt, 0.1))
		end
		if c.mine and now > c.nextAttack then
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			c.nextAttack = now + c.hunt.every
			if humanoid and humanoid.SeatPart then -- not while you're lying in the road
				attack[c.hunt.id](c)
			end
		end
	end
end)
