-- Traffic and moving hazards (client). Cars, taxis, vans and buses drive the loops from
-- art/map/traffic.py; the wrecking balls swing and the site hoists lift. All of it runs on the server
-- clock, so every player sees the same thing in the same place without the server sending it, and
-- crashing into it is a real crash (the server sees your vehicle stop dead).
--
-- Models: ReplicatedStorage.TrafficAssets.Traffic_Car / _Taxi / _Van / _Bus (import art/export there,
-- front facing -Z). Until then, blocks of the right size stand in.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Company = require(Shared:WaitForChild("Company"))
local Traffic = require(Shared:WaitForChild("Traffic"))
local WalkMath = require(Shared:WaitForChild("WalkMath"))
local camera = workspace.CurrentCamera

local DRAW_RADIUS = 450 -- vehicles further than this from the camera aren't drawn
local city = workspace:FindFirstChild("City") -- the old city, if the place still has it (the big world replaced it)
local origin = (city and city:GetAttribute("Origin") :: Vector3?) or Vector3.zero

---------------------------------------------------------------------------- vehicles

type Car = {
	path: WalkMath.Path,
	offset: number,
	speed: number,
	asset: string,
	paint: Color3, -- fixed per car, so every player sees the same colour
	index: number,
	lag: number, -- studs this car has fallen behind its shared position by stopping (see the loop)
	at: number?, -- its own distance along the loop and speed (nil: on schedule)
	v: number,
	pos: Vector3?,
	look: Vector3?,
	model: Model?,
	parts: { BasePart },
	rest: { CFrame },
	crushedUntil: number?, -- flattened by your Monster Truck (only on your screen) until then
	axleY: { number }?, -- last road height under the front and back axle, and frames held (see axleHit)
	fullSize: { Vector3 }?,
	own: { asset: string, paint: Color3 }, -- what it is when it isn't a company van
	courier: { player: Player, id: string }?, -- whose company van it is now, and who's driving
}
local PAINT = { "e8443a", "3a7bf0", "43b85c", "ffd23f", "f4f4f8", "3a3d46", "8b5cf6" }
local cars: { Car } = {}
local function addLoops(loops: { any }, base: Vector3)
	for _, loop in loops do
		local pts = {}
		for k, p in loop.p do
			pts[k] = base + Vector3.new(p[1], p[2], p[3])
		end
		table.insert(pts, pts[1]) -- loops are closed
		local path = WalkMath.path(pts)
		for _, c in loop.cars do
			local n = #cars + 1
			local paint = Color3.fromHex(if c.a == "Traffic_Taxi" then "ffd23f" else PAINT[(n * 3) % #PAINT + 1])
			table.insert(cars, {
				path = path,
				offset = c.o,
				speed = c.v,
				asset = c.a,
				own = { asset = c.a, paint = paint },
				paint = paint,
				index = n,
				lag = 0,
				v = c.v,
				parts = {},
				rest = {},
			})
		end
	end
end
if city then
	addLoops(Traffic.loops, origin)
end
-- the big world's streets (art/map/world_streets.py), once WorldBuilder has built it
local function worldReady(world: Instance)
	local at = world:GetAttribute("Origin")
	if world.Name == "World" and typeof(at) == "Vector3" then
		addLoops(require(Shared:WaitForChild("WorldStreets")).loops, at)
	end
end
local worldAdded = false
for _, child in workspace:GetChildren() do
	if child.Name == "World" then
		worldAdded = true
		worldReady(child)
	end
end
if not worldAdded then
	local conn
	conn = workspace.ChildAdded:Connect(function(child)
		if child.Name == "World" then
			conn:Disconnect()
			task.wait(1) -- attributes are set as it's built
			worldReady(child)
		end
	end)
end

local folder = Instance.new("Folder")
folder.Name = "Traffic"
folder.Parent = workspace
local assets = ReplicatedStorage:FindFirstChild("TrafficAssets")

-- Hired couriers (Company.luau) drive the real streets: each one takes over a car of the traffic, on every screen the same
-- one, as a van in their company's colour with their name over it. From the players' attributes Crew and CompanyColour.
local function sign(car: Car, model: Model)
	local c = car.courier
	if not c then
		return
	end
	local g = Instance.new("BillboardGui")
	g.Size = UDim2.fromOffset(170, 40)
	g.StudsOffsetWorldSpace = Vector3.new(0, 7, 0)
	g.MaxDistance = 130
	g.Adornee = model:FindFirstChildWhichIsA("BasePart")
	for k, words in { Company.byId[c.id].name, c.player:GetAttribute("Company") or "" } do
		local l = Instance.new("TextLabel")
		l.Size = UDim2.fromScale(1, if k == 1 then 0.55 else 0.4)
		l.Position = UDim2.fromScale(0, if k == 1 then 0 else 0.57)
		l.BackgroundTransparency = 1
		l.Text = words
		l.TextScaled = true
		l.TextColor3 = if k == 1 then Color3.new(1, 1, 1) else car.paint
		l.TextStrokeTransparency = 0.2
		l.FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Heavy, Enum.FontStyle.Italic)
		l.Parent = g
	end
	g.Parent = model
end
local function dress()
	if #cars == 0 then
		return
	end
	local list = Players:GetPlayers()
	table.sort(list, function(a, b)
		return a.UserId < b.UserId
	end)
	local taken: { [number]: any } = {}
	for _, p in list do
		local crew = p:GetAttribute("Crew")
		for k, id in if type(crew) == "string" and crew ~= "" then string.split(crew, ",") else {} do
			local n = (p.UserId * 31 + k * 97) % #cars + 1
			for _ = 1, #cars do -- the next free car on from there
				if not taken[n] then
					break
				end
				n = n % #cars + 1
			end
			if not taken[n] and Company.byId[id] then
				taken[n] = { player = p, id = id }
			end
		end
	end
	for n, car in cars do
		local c = taken[n]
		local hex = c and c.player:GetAttribute("CompanyColour")
		local asset = if c then "Traffic_Van" else car.own.asset
		local paint = if type(hex) == "string" then Color3.fromHex(hex) else car.own.paint
		local before = car.courier
		car.courier = c
		if car.asset ~= asset or car.paint ~= paint or c or before then
			car.asset, car.paint = asset, paint
			if car.model then -- it comes back dressed next frame
				car.model:Destroy()
				car.model = nil
			end
		end
	end
end
local dressing = false
local function dressSoon() -- several attributes change together
	if not dressing then
		dressing = true
		task.delay(0.5, function()
			dressing = false
			dress()
		end)
	end
end
local function watch(p: Player)
	for _, a in { "Crew", "Company", "CompanyColour" } do
		p:GetAttributeChangedSignal(a):Connect(dressSoon)
	end
	dressSoon()
end
Players.PlayerAdded:Connect(watch)
Players.PlayerRemoving:Connect(dressSoon)
for _, p in Players:GetPlayers() do
	watch(p)
end
task.delay(8, dress) -- the big world's roads are added a little after joining

-- Honk (H) near one of your own vans: they love it (CompanyServer pays a bonus now and then).
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
Players.LocalPlayer
	:GetAttributeChangedSignal("Honked")
	:Connect(function() -- (Courier.client, from the key or the button)
		local me = Players.LocalPlayer
		local root = me.Character and me.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		for _, car in cars do
			local c = car.courier
			if root and c and c.player == me and car.pos and (car.pos - root.Position).Magnitude < 70 then
				remote:FireServer("HonkAt", c.id)
				return
			end
		end
	end)
local function spawnCar(car: Car)
	local template = assets and assets:FindFirstChild(car.asset)
	local model: Model
	if template and template:IsA("Model") then
		model = template:Clone()
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") and string.sub(p.Name, 1, 5) == "Paint" then
				p.Color = car.paint
				local sa = p:FindFirstChildOfClass("SurfaceAppearance")
				if sa then
					sa:Destroy() -- the paint swatch would override the colour
				end
			end
		end
	else
		model = Instance.new("Model")
		local block = Instance.new("Part")
		block.Size = Traffic.sizes[car.asset]
		block.Color = car.paint
		block.Parent = model
	end
	local box, size = model:GetBoundingBox()
	local base = box * CFrame.new(0, -size.Y / 2, 0) -- the middle of its underside
	table.clear(car.parts)
	table.clear(car.rest)
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored = true
			p.CanCollide = true -- you can crash into it (and land on it)
			p.CanTouch = false
			table.insert(car.parts, p)
			table.insert(car.rest, base:ToObjectSpace(p.CFrame))
		end
	end
	model.Parent = folder
	car.model = model
	sign(car, model)
	car.crushedUntil, car.fullSize = nil, nil
end

-- The Monster Truck drives over traffic: a car it reaches is squashed flat and lets you through, then pops back
-- up a few seconds later. Checked against the truck's footprint (plus a car's length) so it flattens before you hit.
local CRUSH_SECONDS, CRUSH_HEIGHT = 5, 0.25
local function crush(car: Car, now: number)
	car.crushedUntil = now + CRUSH_SECONDS
	car.fullSize = {}
	for k, p in car.parts do
		(car.fullSize :: { Vector3 })[k] = p.Size
		p.Size *= Vector3.new(1, CRUSH_HEIGHT, 1)
		p.CanCollide = false
	end
end
local function uncrush(car: Car)
	for k, p in car.parts do
		p.Size = (car.fullSize :: { Vector3 })[k]
		p.CanCollide = true
	end
	car.crushedUntil, car.fullSize = nil, nil
end
local function myMonster(): BasePart?
	local vehicles = workspace:FindFirstChild("Vehicles")
	local model = vehicles and vehicles:FindFirstChild(Players.LocalPlayer.Name)
	local body = model and model:FindFirstChild("Body") :: BasePart?
	return if body and body:GetAttribute("Vehicle") == "MonsterTruck" then body else nil
end

---------------------------------------------------------------------------- hazards

type Hazard = { model: Model, base: { [BasePart]: CFrame }, pivot: Vector3, phase: number }
local hazards: { [Model]: Hazard } = {}

local function addHazard(model: Instance)
	if not model:IsA("Model") or hazards[model] then
		return
	end
	local base = {}
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			base[p] = p.CFrame -- as built, before we move anything
		end
	end
	local box, size = model:GetBoundingBox()
	hazards[model] = {
		model = model,
		base = base,
		pivot = (box * CFrame.new(0, size.Y / 2, 0)).Position, -- wrecking ball: the top of the chain
		phase = (box.Position.X + box.Position.Z) % 7, -- so neighbours don't move in step
	}
end
for _, m in CollectionService:GetTagged("Moving") do
	addHazard(m)
end
CollectionService:GetInstanceAddedSignal("Moving"):Connect(addHazard) -- streamed in
CollectionService:GetInstanceRemovedSignal("Moving"):Connect(function(m)
	hazards[m :: Model] = nil
end)

-- Hoist: 10 s up, 3 s at the top, 10 s down, 3 s at the bottom. Returns height and vertical speed.
local function hoist(t: number): (number, number)
	local u = t % 26
	if u < 10 then
		return u * 5, 5
	elseif u < 13 then
		return 50, 0
	elseif u < 23 then
		return 50 - (u - 13) * 5, -5
	end
	return 0, 0
end

---------------------------------------------------------------------------- the loop

local moveParts: { BasePart } = {}
local moveCFrames: { CFrame } = {}
local roadParams = RaycastParams.new()
roadParams.FilterType = Enum.RaycastFilterType.Include
local AXLE = 3 -- shortcut: one half-wheelbase for every car; per-asset if buses visibly clip

-- The road height under one axle. Even with precise collision a road mesh has a few patches where the ray falls
-- through to the slab's underside (1 stud lower); a downhill drops ~0.1 a frame at traffic speed, so a sudden drop
-- of more than 0.6 holds the last height, for at most 15 frames (a car put back on its route may really be lower).
local function axleHit(car: Car, i: number, at: Vector3): Vector3?
	local hit = workspace:Raycast(at + Vector3.yAxis * 6, Vector3.yAxis * -14, roadParams)
	local mem = car.axleY or { 0, 0, 0, 0 }
	car.axleY = mem
	local last, held = mem[i], mem[i + 2]
	if hit and (last == 0 or hit.Position.Y > last - 0.6 or held >= 15) then
		mem[i], mem[i + 2] = hit.Position.Y, 0
		return hit.Position
	elseif last ~= 0 then
		mem[i + 2] = held + 1
		return Vector3.new(at.X, last, at.Z)
	end
	return nil
end

-- Traffic gives way: a car stops for a rider or another car close ahead in its lane, then drives up
-- to 30% faster (WalkMath.drive) until it's back on its shared position, so players stay nearly in sync.
-- At crossings a car only waits for a lower-numbered car (or one straight ahead, same way), and for MAX_LAG studs
-- at most: no deadlocks. It waits for a rider as long as it takes (giving up meant ploughing through them).
local CAR_GAP, RIDER_GAP, RIDER_SIDE, MAX_LAG = 8, 12, 3, 240
local drawn: { Car } = {}

local function blocked(car: Car, riders: { Vector3 }): boolean
	local pos, look = car.pos :: Vector3, car.look :: Vector3
	local size = Traffic.sizes[car.asset]
	local nose, side = size.Z / 2, size.X / 2
	for _, r in riders do -- in front of it or alongside
		if WalkMath.inPath(pos, look, r, -nose, nose + RIDER_GAP, side + RIDER_SIDE) then
			return true
		end
	end
	for _, other in drawn do
		local reach = nose + Traffic.sizes[other.asset].Z / 2 + CAR_GAP
		if other ~= car and WalkMath.inPath(pos, look, other.pos :: Vector3, 1, reach, side) then
			local sameWay = (other.look :: Vector3):Dot(look) > 0.9
			if sameWay or other.index < car.index and car.lag < MAX_LAG then
				return true
			end
		end
	end
	return false
end

RunService.Heartbeat:Connect(function(dt)
	local now = workspace:GetServerTimeNow()
	local lowQuality = Players.LocalPlayer:GetAttribute("LowQuality") == true -- Quality.client: a struggling device
	local jamStop = workspace:GetAttribute("JamUntil") or 0
	local jammed = now < jamStop
	local trafficNow =
		WalkMath.jamTime(now, workspace:GetAttribute("JamLost") or 0, workspace:GetAttribute("JamStart") or 0, jamStop)
	local focus = camera.Focus.Position
	table.clear(moveParts)
	table.clear(moveCFrames)
	table.clear(drawn)

	-- where every nearby car is
	for _, car in cars do
		local target = car.offset + car.speed * trafficNow
		local at = car.at or target
		car.at, car.lag = at, target - at
		local s = at % car.path.length
		local pos = WalkMath.at(car.path, s)
		if (pos - focus).Magnitude > (if lowQuality then DRAW_RADIUS * 0.6 else DRAW_RADIUS) then
			if car.model then
				car.model:Destroy()
				car.model = nil
			end
			car.pos, car.at, car.v, car.axleY = nil, nil, car.speed, nil -- out of sight it's simply back on schedule
			continue
		end
		-- face a couple of studs ahead so corners turn smoothly instead of in steps
		local ahead = WalkMath.at(car.path, (s + 3) % car.path.length)
		local look = (ahead - pos) * Vector3.new(1, 0, 1)
		car.pos, car.look = pos, if look.Magnitude > 0.01 then look.Unit else Vector3.zAxis
		table.insert(drawn, car)
	end

	local riders = {}
	for _, p in Players:GetPlayers() do
		local root = p.Character and p.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			table.insert(riders, root.Position)
		end
	end

	local monster = myMonster()
	local roadArt = workspace:FindFirstChild("World") and workspace.World:FindFirstChild("Roads")
	roadArt = roadArt and roadArt:FindFirstChild("Art")
	if roadArt then
		roadParams.FilterDescendantsInstances = { roadArt }
	end
	for _, car in drawn do
		if car.crushedUntil and now >= car.crushedUntil then
			uncrush(car)
		end
		if monster and not car.crushedUntil and car.model then
			local d = ((car.pos :: Vector3) - monster.Position) * Vector3.new(1, 0, 1)
			local fwd = monster.CFrame.LookVector * Vector3.new(1, 0, 1)
			local along = d:Dot(fwd.Unit)
			if math.abs(along) < 13 and (d - fwd.Unit * along).Magnitude < 7 then
				crush(car, now)
			end
		end
		local crushed = car.crushedUntil ~= nil
		if crushed then
			car.v = 0
		end
		local at = car.at :: number
		local hold = crushed or jammed or blocked(car, riders)
		car.at, car.v = WalkMath.drive(at, car.v, at + car.lag, car.speed, hold, dt)
		if not car.model then
			spawnCar(car)
		end
		local pos, look = car.pos :: Vector3, car.look :: Vector3
		-- the loop points are sparse plan heights: sit the car on the road mesh under its axles, pitched to match
		if roadArt then
			local front = axleHit(car, 1, pos + look * AXLE)
			local back = axleHit(car, 2, pos - look * AXLE)
			if front and back then
				pos, look = (front + back) / 2, (front - back).Unit
			elseif front or back then
				pos = Vector3.new(pos.X, ((front or back) :: Vector3).Y, pos.Z)
			end
		end
		for k, p in car.parts do
			table.insert(moveParts, p)
			local rest = car.rest[k]
			if crushed then -- flattened onto its underside
				rest = CFrame.new(rest.Position * Vector3.new(1, CRUSH_HEIGHT, 1)) * rest.Rotation
			end
			table.insert(moveCFrames, CFrame.lookAt(pos, pos + look) * rest)
		end
	end

	for model, h in hazards do
		if not model.Parent then
			hazards[model] = nil
			continue
		end
		if model.Name == "Site_WreckingBall" then
			local angle = math.rad(35) * math.sin((now + h.phase) * 2 * math.pi / 4.5)
			local swing = CFrame.new(h.pivot) * CFrame.Angles(angle, 0, 0) * CFrame.new(-h.pivot)
			for p, cf in h.base do
				table.insert(moveParts, p)
				table.insert(moveCFrames, swing * cf)
			end
		elseif model.Name == "Site_Hoist" then
			local height, speed = hoist(now + h.phase)
			for p, cf in h.base do
				if p.Name == "Cage" then
					table.insert(moveParts, p)
					table.insert(moveCFrames, cf + Vector3.new(0, height, 0))
					p.AssemblyLinearVelocity = Vector3.new(0, speed, 0) -- carries what's standing in it
				end
			end
		end
	end

	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end)
