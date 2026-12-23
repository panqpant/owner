-- Oddities (shared Oddities.luau): something daft on your road, now and then. The server says which one with the job;
-- it waits for a straight bit of the way ahead (Directions), plays out on this screen only, then reports how it went.
-- Nothing in here is solid.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Rules = require(Shared:WaitForChild("Oddities"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local Directions = require(script.Parent:WaitForChild("Directions"))
local Monsters = require(script.Parent:WaitForChild("Monsters"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour

local player = Players.LocalPlayer
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local FLAT = Vector3.new(1, 0, 1)

local folder = Instance.new("Folder")
folder.Name = "Oddities"
folder.Parent = workspace

---------------------------------------------------------------------------- the words

local gui = Instance.new("ScreenGui")
gui.Name = "Oddities"
gui.ResetOnSpawn = false
gui.DisplayOrder = 2
gui.Parent = player:WaitForChild("PlayerGui")
local root = Ui.root(gui)
local title = Ui.text({
	Size = UDim2.fromOffset(700, 48),
	Position = UDim2.new(0.5, -350, 0, 160),
	Text = "",
	Stroke = 5,
	Visible = false,
	Parent = root,
})
local tip = Ui.text({
	Size = UDim2.fromOffset(700, 30),
	Position = UDim2.new(0.5, -350, 0, 210),
	Text = "",
	Stroke = 3,
	Visible = false,
	Parent = root,
})
local said = 0
local function say(big: string, small: string, colour: Color3, seconds: number)
	said += 1
	local mine = said
	title.Text, title.TextColor3, title.Visible = big, colour, true
	tip.Text, tip.Visible = small, true
	Ui.pop(title, 0.3)
	task.delay(seconds, function()
		if said == mine then
			title.Visible, tip.Visible = false, false
		end
	end)
end

---------------------------------------------------------------------------- things on the road

type Thing = { model: Model, size: Vector3, at: Vector3, gone: boolean? }

local SIDEWAYS = { Parcel_RubberDuck = true, Parcel_Lobster = true } -- modelled facing right, not forwards
local function thing(name: string, scale: number): Thing?
	local kit = ReplicatedStorage:FindFirstChild("OddityAssets")
	local template = kit and kit:FindFirstChild(name)
	if not template then
		return nil
	end
	local model = template:Clone() :: Model
	model:ScaleTo(scale)
	local box, size = model:GetBoundingBox()
	model.WorldPivot = box
		* CFrame.new(0, -size.Y / 2, 0) -- the middle of its underside
		* (if SIDEWAYS[name] then CFrame.Angles(0, math.rad(-90), 0) else CFrame.identity)
	model.Parent = folder
	return { model = model, size = size, at = Vector3.zero }
end

-- a line of points in the world, walked by distance
type Path = { points: { Vector3 }, cum: { number }, length: number }
local function pathNow(): Path?
	local world = workspace:FindFirstChild("World")
	local origin = world and world:GetAttribute("Origin") :: Vector3?
	if not origin or #Directions.points < 2 then
		return nil
	end
	local points, cum = {}, { 0 }
	for k, p in Directions.points do
		points[k] = origin + p
		if k > 1 then
			cum[k] = cum[k - 1] + (points[k] - points[k - 1]).Magnitude
		end
	end
	return { points = points, cum = cum, length = cum[#cum] }
end
local function along(path: Path, s: number): (Vector3, Vector3)
	for k = 2, #path.points do
		if s <= path.cum[k] or k == #path.points then
			local a, b = path.points[k - 1], path.points[k]
			local step = b - a
			local t = math.clamp((s - path.cum[k - 1]) / math.max(step.Magnitude, 1e-3), 0, 1)
			local dir = step * FLAT
			return a:Lerp(b, t), if dir.Magnitude > 1e-3 then dir.Unit else Vector3.zAxis
		end
	end
	return path.points[1], Vector3.zAxis
end

type Show = {
	odd: Rules.Oddity,
	body: BasePart,
	path: Path,
	spot: number, -- how far along the path it stands
	at: Vector3, -- that place on the ground, and the way the road runs there
	dir: Vector3,
	right: Vector3,
	born: number,
	things: { Thing },
	extra: { [string]: any },
}
local show: Show? = nil

local function finish(share: number, words: string)
	local s = show
	if not s then
		return
	end
	show = nil
	for _, t in s.things do
		t.model:Destroy()
	end
	if s.extra.rig then
		s.extra.rig:destroy()
	end
	if s.extra.beam then
		s.extra.beam:Destroy()
	end
	remote:FireServer("Oddity", share)
	if share <= 0 then
		say(words, "", C.muted, 1.4) -- (a good one is announced by the server's answer, with what it paid)
	end
end

local function burst(s: Show, at: Vector3, big: number)
	local colour = Color3.fromHex(s.odd.colour)
	Monsters.puff(at, "sparkles", colour, big * 0.35, 26, big * 5)
	Monsters.puff(at, "smoke", colour, big * 0.8, 9, big * 2.5)
	-- bits of it, bouncing away
	for _ = 1, 22 do
		local p = Monsters.part({
			Size = Vector3.new(0.3 + math.random(), 0.3 + math.random() * 0.6, 0.3 + math.random()),
			Color = if math.random() < 0.3 then C.gold else colour,
			CFrame = CFrame.new(at) * CFrame.Angles(math.random() * 6, math.random() * 6, 0),
		})
		p.Anchored = false
		p.AssemblyLinearVelocity = s.body.AssemblyLinearVelocity * 0.7
			+ Vector3.new(math.random(-30, 30), math.random(20, 50), math.random(-30, 30))
		p.AssemblyAngularVelocity = Vector3.new(math.random(-20, 20), math.random(-20, 20), 0)
		task.delay(1.6, p.Destroy, p)
	end
	Monsters.sound(s.odd.sound or "hit", at, 0.9, 1)
end

local function reach(s: Show, t: Thing, extra: number?): boolean
	local off = s.body.Position - t.at
	local wide = math.max(t.size.X, t.size.Z) / 2 + math.max(s.body.Size.X, s.body.Size.Z) * 0.35 + (extra or 0)
	return (off * FLAT).Magnitude < wide and math.abs(off.Y) < t.size.Y + 6
end
local function passed(s: Show, at: Vector3, by: number): boolean
	return (s.body.Position - at):Dot(s.dir) > by
end

local begin: { [string]: (Show) -> () } = {}
local step: { [string]: (Show, number, number) -> () } = {}

---------------------------------------------------------------------------- smash: it stands in the road, wobbling

function begin.smash(s: Show)
	s.things[1] = thing(s.odd.model, s.odd.size)
end
function step.smash(s: Show, t: number)
	local one = s.things[1]
	one.at = s.at
	local grow = math.min(1, t / 0.35)
	one.model:PivotTo(
		CFrame.lookAt(
			s.at - Vector3.yAxis * one.size.Y * (1 - grow),
			s.at - Vector3.yAxis * one.size.Y * (1 - grow) - s.dir
		) * CFrame.Angles(math.sin(t * 5) * 0.06, 0, math.cos(t * 4) * 0.08)
	)
	if reach(s, one) then
		burst(s, s.at + Vector3.yAxis * one.size.Y / 2, one.size.Y)
		finish(1, "")
	elseif passed(s, s.at, 30) then
		finish(0, "MISSED IT!")
	end
end

---------------------------------------------------------------------------- catch: it's running, a bit slower than you

function begin.catch(s: Show)
	s.things[1] = thing(s.odd.model, s.odd.size)
	s.extra.s = 95 -- close enough to see what it is
	Monsters.puff(Monsters.ground((along(s.path, 95))), "smoke", Color3.fromRGB(225, 215, 195), 9, 12, 20)
end
function step.catch(s: Show, t: number, dt: number)
	local one, X = s.things[1], s.extra
	-- never faster than you've lately been going, so every vehicle can catch it
	X.top = math.max(X.top or 0, s.body.AssemblyLinearVelocity.Magnitude)
	X.s += math.clamp(X.top * 0.68, 22, 70) * dt
	local at, dir = along(s.path, X.s)
	local side = dir:Cross(Vector3.yAxis) * math.sin(t * 1.9) * 7
	one.at = Monsters.ground(at + side)
	local hop = math.abs(math.sin(t * 11))
	one.model:PivotTo(
		CFrame.lookAt(one.at, one.at + dir + dir:Cross(Vector3.yAxis) * math.cos(t * 1.9) * 0.35)
			* CFrame.new(0, hop * one.size.Y * 0.35, 0)
			* CFrame.Angles(-0.12, 0, math.sin(t * 11) * 0.16)
	)
	if (X.puff or 0) < t then
		X.puff = t + 0.25
		Monsters.puff(one.at + Vector3.yAxis, "smoke", Color3.fromRGB(225, 215, 195), 3, 2, 5)
	end
	if reach(s, one, 1.5) then
		burst(s, one.at + Vector3.yAxis * one.size.Y / 2, one.size.Y * 1.4)
		finish(1, "")
	elseif t > 28 or X.s > s.path.length - 15 then
		finish(0, "IT GOT AWAY!")
	end
end

---------------------------------------------------------------------------- dodge: it's rolling at you down the road

function begin.dodge(s: Show)
	s.things[1] = thing(s.odd.model, s.odd.size)
	s.extra.s = s.spot
end
function step.dodge(s: Show, t: number, dt: number)
	local one, X = s.things[1], s.extra
	X.s -= 26 * dt
	local at, dir = along(s.path, math.max(0, X.s))
	local right = dir:Cross(Vector3.yAxis)
	one.at = Monsters.ground(at + right * math.sin(t * 1.3) * 8)
	local round = one.size.Y / 2
	local flat = s.odd.model == "Parcel_CheeseWheel" -- on its edge
	if flat then
		round = one.size.X / 2
	end
	local roll = CFrame.Angles(t * 26 / round, 0, 0)
	one.model:PivotTo(
		CFrame.lookAt(one.at, one.at - dir)
			* CFrame.new(0, round + math.abs(math.sin(t * 3.1)) * 1.5, 0)
			* roll:Inverse()
			* (if flat then CFrame.Angles(0, 0, math.rad(90)) else CFrame.identity)
			* CFrame.new(0, -one.size.Y / 2, 0)
	)
	if (X.thud or 0) < t then
		X.thud = t + 0.5
		Monsters.sound("thud", one.at, 0.7, 0.35)
	end
	local off = (s.body.Position - one.at) * FLAT
	if off.Magnitude < round * 0.75 + 2 then
		Monsters.knock(s.body, one.at, 9)
		burst(s, one.at + Vector3.yAxis * round, round)
		finish(0, "SPLAT!")
	elseif (s.body.Position - one.at):Dot(dir) > round + 6 or X.s <= 0 then
		finish(1, "")
	end
end

---------------------------------------------------------------------------- parade: a line of them crossing; weave through

local MARCH, APART = 5, 8.5 -- studs/s, studs from one to the next
function begin.parade(s: Show)
	for k = 1, 9 do
		s.things[k] = thing(s.odd.model, s.odd.size * (if k == 1 then 1.5 else 1)) :: Thing
	end
	s.extra.hit = 0
end
function step.parade(s: Show, t: number, dt: number)
	local X = s.extra
	for k, one in s.things do
		if one.gone then
			local fly = one :: any
			fly.v -= Vector3.yAxis * 90 * dt
			one.at += fly.v * dt
			one.model:PivotTo(CFrame.new(one.at) * CFrame.Angles(t * 9, t * 7, 0))
			continue
		end
		local u = (k - 5) * -APART + (t - 4) * MARCH + (if k == 1 then 3 else 0)
		one.at = Monsters.ground(s.at + s.right * u + s.dir * math.sin(k * 2.4) * 2)
		local hop = math.abs(math.sin(t * 7 + k * 0.9))
		one.model:PivotTo(
			CFrame.lookAt(one.at, one.at + s.right)
				* CFrame.new(0, hop * 0.7, 0)
				* CFrame.Angles(0, 0, math.sin(t * 7 + k * 0.9) * 0.12)
		)
		if reach(s, one, -0.5) then
			one.gone = true
			(one :: any).v = s.body.AssemblyLinearVelocity * 1.1
				+ Vector3.new(math.random(-12, 12), 42, math.random(-12, 12))
			X.hit += 1
			Monsters.sound(s.odd.sound or "hit", one.at, 1.3, 0.8)
		end
	end
	if passed(s, s.at, 22) then
		if X.hit == 0 then
			finish(1, "")
		else
			finish(math.max(0, 1 - X.hit * 0.4), if X.hit == 1 then "YOU HIT ONE!" else `YOU HIT {X.hit} OF THEM!`)
		end
	end
end

---------------------------------------------------------------------------- rain: falling round you; ride into them

local FULL = 8 -- caught for full pay
function begin.rain(s: Show)
	s.extra.got = 0
	s.extra.next = 0
end
function step.rain(s: Show, t: number, dt: number)
	local X = s.extra
	if t > X.next and t < 13 then
		X.next = t + 0.16
		local v = s.body.AssemblyLinearVelocity * FLAT
		local way = if v.Magnitude > 5 then v.Unit else s.body.CFrame.LookVector * FLAT
		local side = way:Cross(Vector3.yAxis)
		local one = thing(s.odd.model, s.odd.size)
		if one then
			local fall = 1.5
			local floor = Monsters.ground(
				s.body.Position + v * (fall + 0.5) + way * math.random(0, 45) + side * (math.random() * 26 - 13)
			);
			(one :: any).floor, (one :: any).born = floor, t
			one.at = floor + Vector3.yAxis * 80
			table.insert(s.things, one)
		end
	end
	for k = #s.things, 1, -1 do
		local one = s.things[k] :: any
		local age = t - one.born
		-- down in 1.5 s, then two bounces
		local high = if age < 1.5
			then 80 * (1 - (age / 1.5) ^ 2)
			else math.abs(math.sin((age - 1.5) * 5)) * 9 * math.exp(-(age - 1.5) * 1.4)
		one.at = one.floor + Vector3.yAxis * high
		one.model:PivotTo(CFrame.new(one.at) * CFrame.Angles(0, age * 3 + k, 0))
		if reach(s, one, 2) and high < 12 then
			X.got += 1
			Audio.play("coin", 1 + math.min(X.got, 10) * 0.05, 0.5)
			Monsters.puff(one.at + Vector3.yAxis * 2, "sparkles", Color3.fromHex(s.odd.colour), 1.6, 10, 18)
			tip.Text = `{X.got}!`
			one.model:Destroy()
			table.remove(s.things, k)
		elseif age > 5 then
			one.model:Destroy()
			table.remove(s.things, k)
		end
	end
	if t > 17 then
		finish(math.min(1, X.got / FULL), "YOU MISSED THEM ALL!")
	end
end

---------------------------------------------------------------------------- float: hanging over the road; ride under it

function begin.float(s: Show)
	s.things[1] = thing(s.odd.model, s.odd.size)
	if s.odd.id == "Cownapped" then
		s.extra.rig = Monsters.new("Ufo", 0.55)
	else
		for k = 1, 5 do
			s.things[k + 1] = thing("Parcel_Balloons", 4) :: Thing
		end
	end
end
function step.float(s: Show, t: number)
	local X = s.extra
	local one = s.things[1]
	local high = (if X.rig then 8 else 12) + math.sin(t * 1.6) * 1.2
	local drift = s.right * math.sin(t * 0.8) * 9
	one.at = s.at + drift
	local spin = CFrame.Angles(math.sin(t * 1.3) * 0.12, t * 0.35, math.cos(t * 1.1) * 0.12)
	one.model:PivotTo(CFrame.new(one.at + Vector3.yAxis * high) * spin)
	for k = 2, #s.things do
		local a = k * math.pi * 2 / 5
		s.things[k].model:PivotTo(
			CFrame.new(
				one.at + Vector3.new(math.cos(a) * 3.5, high + one.size.Y * 0.8 + (k % 2) * 2.5, math.sin(a) * 3.5)
			) * CFrame.Angles(math.sin(t * 2 + k) * 0.12, k, math.cos(t * 1.7 + k) * 0.12)
		)
	end
	if X.rig then
		X.rig:place(CFrame.new(one.at + Vector3.yAxis * 23), { Ring = CFrame.Angles(0, t * 2.5, 0) })
		X.beam = X.beam
			or Monsters.part({
				Shape = Enum.PartType.Cylinder,
				Color = Color3.fromHex(s.odd.colour),
				Material = Enum.Material.Neon,
				Transparency = 0.82,
				Size = Vector3.new(24, 13, 13),
			})
		X.beam.CFrame = CFrame.new(one.at + Vector3.yAxis * 12) * CFrame.Angles(0, 0, math.rad(90))
	end
	if ((s.body.Position - one.at) * FLAT).Magnitude < 9 + s.body.Size.X / 2 then
		burst(s, one.at + Vector3.yAxis * high, 8)
		finish(1, "")
	elseif passed(s, s.at, 30) then
		finish(0, "MISSED IT!")
	end
end

---------------------------------------------------------------------------- when

local waiting: { odd: Rules.Oddity, from: number }? = nil
local function drop()
	waiting = nil
	if show then -- the job ended first: it just goes
		for _, t in show.things do
			t.model:Destroy()
		end
		if show.extra.rig then
			show.extra.rig:destroy()
		end
		if show.extra.beam then
			show.extra.beam:Destroy()
		end
		show = nil
	end
end

-- a straight piece of the way, far enough ahead to see it coming
local function place(path: Path, from: number): number?
	for s = from, math.min(300, path.length - 130), 10 do
		local _, a = along(path, s - 45)
		local _, b = along(path, s)
		local _, c = along(path, s + 20)
		if a:Dot(b) > 0.94 and b:Dot(c) > 0.94 then
			return s
		end
	end
	return nil
end

local function start(odd: Rules.Oddity, body: BasePart): boolean
	local path = pathNow()
	local spot = path and place(path, if odd.play == "dodge" then 210 else 150)
	if not path or not spot then
		return false
	end
	local at, dir = along(path, spot)
	local s: Show = {
		odd = odd,
		body = body,
		path = path,
		spot = spot,
		at = Monsters.ground(at),
		dir = dir,
		right = dir:Cross(Vector3.yAxis),
		born = os.clock(),
		things = {},
		extra = {},
	}
	begin[odd.play](s)
	if odd.play ~= "rain" and #s.things == 0 then
		return true -- its model never arrived: no show, and nothing said
	end
	show = s
	say(odd.name, Rules.tips[odd.play], C.gold, 3)
	Audio.play(odd.sound or "tada", 1, 0.6)
	return true
end

remote.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Job" then
		drop()
		local odd = data.oddity and Rules.byId[data.oddity]
		if odd then
			waiting = { odd = odd, from = os.clock() + 5 } -- the reveal card first
		end
	elseif kind == "Delivered" or kind == "Offers" or kind == "Ragdoll" and data then
		drop()
	elseif kind == "Oddity" then
		local colour = if data.new then C.gold else C.green
		say(
			`+{data.coins} COINS!`,
			if data.new then `NEW SURPRISE  ·  {data.seen} of {data.total} found` else "NICE ONE!",
			colour,
			2.6
		)
		Audio.play("star", 1, 0.8)
	end
end)

RunService.Heartbeat:Connect(function(dt)
	local s = show
	if s then
		if not s.body:IsDescendantOf(workspace) then
			drop()
			return
		end
		step[s.odd.play](s, os.clock() - s.born, math.min(dt, 0.1))
		if show == s and os.clock() - s.born > 40 then -- stopped short of it, or went another way
			finish(0, "IT WANDERED OFF!")
		end
	elseif waiting and os.clock() > waiting.from then
		local body = Monsters.myBody()
		waiting.from = os.clock() + 0.5
		if body and body.AssemblyLinearVelocity.Magnitude > 15 and not Ui.isOpen() then
			if start(waiting.odd, body) then
				waiting = nil
			end
		end
	end
end)
