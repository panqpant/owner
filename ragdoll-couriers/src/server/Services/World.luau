-- The world the game runs in: the kill-test road (always built, near the origin) and, when
-- workspace.City exists (art/README.md), the city's addresses, spawn and pedestrian walks.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local WalkMath = require(Shared.WalkMath)

---------------------------------------------------------------------------- map

local map = Instance.new("Folder")
map.Name = "Map"
map.Parent = workspace
local vehiclesFolder = Instance.new("Folder")
vehiclesFolder.Name = "Vehicles"
vehiclesFolder.Parent = workspace
local parcelsFolder = Instance.new("Folder")
parcelsFolder.Name = "Parcels"
parcelsFolder.Parent = workspace

local function part(props: { [string]: any }, class: string?): BasePart
	local p = Instance.new(class or "Part") :: BasePart
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	for key, value in props do
		if key ~= "Parent" then
			(p :: any)[key] = value
		end
	end
	p.Parent = props.Parent or map
	return p
end

local function sign(parent: BasePart, text: string, offsetY: number)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(260, 70)
	gui.StudsOffset = Vector3.new(0, offsetY, 0)
	gui.MaxDistance = 400
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextScaled = true
	label.Font = Enum.Font.FredokaOne
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextStrokeTransparency = 0
	label.Parent = gui
	gui.Parent = parent
end

local ROAD_W = 30
local DEPOT_Z, HOUSE_Z = -20, 590

part({
	Name = "Ground",
	Size = Vector3.new(1000, 2, 1400),
	Position = Vector3.new(0, -1, 300),
	Material = Enum.Material.Grass,
	Color = Color3.fromRGB(90, 170, 80),
})
part({
	Name = "Road",
	Size = Vector3.new(ROAD_W, 1, 680),
	Position = Vector3.new(0, -0.4, 290),
	Color = Color3.fromRGB(55, 55, 60),
	Material = Enum.Material.Asphalt,
})

-- Depot (start) and house (address)
local depot = part({
	Name = "Depot",
	Size = Vector3.new(50, 14, 14),
	Position = Vector3.new(0, 7, DEPOT_Z - 28),
	Color = Color3.fromRGB(255, 170, 60),
})
sign(depot, "DEPOT", 10)
local spawn = Instance.new("SpawnLocation")
spawn.Anchored = true
spawn.Size = Vector3.new(10, 1, 10)
spawn.Position = Vector3.new(-25, 0, DEPOT_Z)
spawn.Transparency = 1
spawn.CanCollide = false
spawn.Duration = 0
spawn.Parent = map
local house = part({
	Name = "House",
	Size = Vector3.new(30, 18, 20),
	Position = Vector3.new(0, 9, HOUSE_Z + 26),
	Color = Color3.fromRGB(230, 120, 120),
})
part({
	Name = "Roof",
	Size = Vector3.new(32, 8, 22),
	CFrame = house.CFrame * CFrame.new(0, 13, 0),
	Color = Color3.fromRGB(120, 60, 50),
}, "WedgePart")
sign(house, "42 FRAGILE LANE", 16)

-- Destinations live in a persistent model: with streaming on, the client always has them for its guide beam.
local zonesModel = Instance.new("Model")
zonesModel.Name = "Zones"
zonesModel.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
zonesModel.Parent = workspace

local function zoneCFrame(at: Vector3): CFrame
	return CFrame.new(at + Vector3.new(0, 0.15, 0)) * CFrame.Angles(0, 0, math.rad(90))
end

local function dropZoneAt(name: string, at: Vector3): BasePart
	return part({
		Name = name,
		Parent = zonesModel,
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.4, 24, 24),
		CFrame = zoneCFrame(at),
		Color = Color3.fromRGB(80, 255, 120),
		Material = Enum.Material.Neon,
		Transparency = 0.4,
		CanCollide = false,
		CanQuery = false,
	})
end
local zones = {
	depot = dropZoneAt("DepotZone", Vector3.new(0, 0, DEPOT_Z + 6)),
	house = dropZoneAt("HouseZone", Vector3.new(0, 0, HOUSE_Z)),
}

-- Speed bumps: half-buried cylinders, smooth to ride over, rough on a TV at speed.
for z = 70, 130, 20 do
	part({
		Name = "SpeedBump",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(ROAD_W, 2.6, 2.6),
		Position = Vector3.new(0, -0.5, z),
		Color = Color3.fromRGB(240, 200, 40),
	})
end

-- Loose crates to smash through (unanchored, so they scatter).
for i = 0, 9 do
	local p = part({
		Name = "Crate",
		Size = Vector3.new(3, 3, 3),
		Position = Vector3.new(8 + (i % 2) * 3.2, 1.5 + math.floor(i / 2) * 3.1, 160),
		Color = Color3.fromRGB(170, 120, 70),
		Material = Enum.Material.WoodPlanks,
	})
	p.Anchored = false
end

-- Ramp: the first run almost guarantees a funny crash (the pillow survives it).
part({
	Name = "Ramp",
	Size = Vector3.new(18, 1, 26),
	CFrame = CFrame.new(-4, 3, 210) * CFrame.Angles(math.rad(-15), 0, 0),
	Color = Color3.fromRGB(255, 120, 40),
})

-- Cobbles: lots of small uneven stones.
local rng = Random.new(7)
for z = 270, 340, 3.2 do
	for x = -13.5, 13.5, 3 do
		part({
			Name = "Cobble",
			Size = Vector3.new(2.8, 1, 3),
			Position = Vector3.new(x, -0.3 + rng:NextNumber(0, 0.55), z),
			Color = Color3.fromRGB(130 + rng:NextInteger(-15, 15), 125, 115),
			Material = Enum.Material.Cobblestone,
		})
	end
end

-- Narrow alley: walls pinch the road to 10 studs. Hit a wall, fly off.
for _, s in { -1, 1 } do
	part({
		Name = "AlleyWall",
		Size = Vector3.new(10, 12, 50),
		Position = Vector3.new(s * 10, 6, 405),
		Color = Color3.fromRGB(180, 170, 150),
		Material = Enum.Material.Brick,
	})
end

-- Hill with a crest you can get air off.
part({
	Name = "HillUp",
	Size = Vector3.new(ROAD_W, 1, 34),
	CFrame = CFrame.new(0, 3.6, 470) * CFrame.Angles(math.rad(-12), 0, 0),
	Color = Color3.fromRGB(70, 70, 75),
})
part({
	Name = "HillDown",
	Size = Vector3.new(ROAD_W, 1, 34),
	CFrame = CFrame.new(0, 3.6, 502) * CFrame.Angles(math.rad(12), 0, 0),
	Color = Color3.fromRGB(70, 70, 75),
})

---------------------------------------------------------------------------- the city (when it's built)

-- With workspace.City built (art/README.md), riders start at the Hub depot and deliver to the city's
-- addresses, to customers on foot, and chase parcel thieves. Without it, the test road above is used.
-- The big world (WorldBuilder, baked into the place) stands in for the old city: same Addresses and CitySpawn.
local city = workspace:FindFirstChild("City") or workspace:FindFirstChild("World")
local oldCity = city ~= nil and city.Name == "City" -- the Layout garage, slipway, docks and walks are the old city's
local cityOrigin = city and city:GetAttribute("Origin") :: Vector3?
local cityAddresses: { BasePart } = {}
local citySpawn = city and city:FindFirstChild("CitySpawn") :: BasePart?
local walks: { WalkMath.Walk } = {}
if city and cityOrigin then
	local folder = city:FindFirstChild("Addresses")
	for _, a in if folder then folder:GetChildren() else {} do
		if a:IsA("BasePart") then
			table.insert(cityAddresses, a)
		end
	end
	if oldCity then
		walks = WalkMath.load(cityOrigin)
	end
end
local cityMode = #cityAddresses > 0 and citySpawn ~= nil
if citySpawn and citySpawn:IsA("SpawnLocation") then
	citySpawn.Duration = 0 -- no force-field bubble round the rider
end

-- Water craft (vault: Riding). Something under this spot is water before it's anything else.
local wetRay = RaycastParams.new()
wetRay.FilterType = Enum.RaycastFilterType.Exclude
wetRay.FilterDescendantsInstances = { vehiclesFolder, parcelsFolder, zonesModel }
local function overWater(at: Vector3): boolean
	local hit = workspace:Raycast(at + Vector3.new(0, 30, 0), Vector3.new(0, -90, 0), wetRay)
	-- the old city's water is parts named Water; the big world's is terrain
	return hit ~= nil and (hit.Instance.Name == "Water" or hit.Material == Enum.Material.Water)
end

-- The tuning garage's bay (vault: Tuning Garage): a spot in front of the Hub garage's door, facing it, from where
-- the map layout placed the garage (asset front is -Z; its front wall sits 18 studs ahead of its middle).
local garageBay: CFrame? = nil
do
	local map = game:GetService("ServerStorage"):FindFirstChild("Map")
	local layout = map and map:FindFirstChild("Layout")
	if oldCity and cityOrigin and layout and layout:IsA("ModuleScript") then
		local raw = require(layout) :: any
		local num = "(%-?[%d%.]+)"
		local x, y, z, r = string.match(raw, `"a":"Hub_Garage","p":%[{num},{num},{num}%],"r":{num}`)
		if x then
			local target = CFrame.new(cityOrigin + Vector3.new(tonumber(x), tonumber(y), tonumber(z)))
				* CFrame.Angles(0, math.rad(tonumber(r) :: number), 0)
			garageBay = target * CFrame.new(0, 0, -26) * CFrame.Angles(0, math.pi, 0)
		end
	end
end

-- The slipway: open water off the Docks quay, south of the moored ship, where boats are launched.
-- shortcut: the quay edge (x = -900) and sea level (-3) are copied from art/map (plan.py SEA_I, terrain.WATER),
-- from the city origin; read them from Layout if the coast ever moves.
local slipway: CFrame? = if oldCity and cityOrigin
	then CFrame.lookAt(cityOrigin + Vector3.new(-935, -2, 150), cityOrigin + Vector3.new(-1035, -2, 150))
	else nil

-- Addresses a boat can serve: open sea within 100 studs (the Docks buildings sit across the 40-stud quay road).
-- Only the sea west of the quay edge counts: a boat launched there can't reach the lake or inland ponds.
-- A boat's drop circle goes on that water. Measured in Studio: 8 addresses, all along the quay.
local docks: { [BasePart]: Vector3 } = {}
local rooftops: { [BasePart]: Vector3 } = {}
-- The big world bakes its docks (WorldBuilder: the Dock and Body attributes, one jetty per dock) and a map of which
-- sailable water each spot is on, so a boat only gets jobs on the water it's floating on.
local docksOn: { [number]: { [BasePart]: Vector3 } } = {}
local bodyMap = city and city:FindFirstChild("WaterBodies") :: StringValue?
local bodyRows = if bodyMap then string.split(bodyMap.Value, "\n") else {}
local ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local function bodyAt(at: Vector3): number?
	if not (bodyMap and cityOrigin) then
		return nil
	end
	local step = bodyMap:GetAttribute("Step") :: number
	local gi, gj = math.round((at.X - cityOrigin.X) / step), math.round((at.Z - cityOrigin.Z) / step)
	for _, o in { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 1 }, { -1, -1 }, { 1, -1 }, { -1, 1 } } do
		local row = bodyRows[gj + o[2] + 1]
		local ch = row and string.sub(row, gi + o[1] + 1, gi + o[1] + 1)
		local b = ch and ch ~= "" and string.find(ALPHA, ch, 1, true)
		if b then
			return b
		end
	end
	return nil
end
-- the docks a boat here can sail to (all of them when it's on no mapped water)
local function docksFor(at: Vector3): { [BasePart]: Vector3 }
	local b = bodyAt(at)
	return if b and docksOn[b] then docksOn[b] else docks
end
-- where a boat is put in: on the nearest dock's water, facing away from its jetty
local function nearestDock(at: Vector3): CFrame?
	local best, bestD = nil, math.huge
	for a, p in docks do
		local d = ((p - at) * Vector3.new(1, 0, 1)).Magnitude
		if d < bestD then
			best, bestD = a, d
		end
	end
	if not best then
		return nil
	end
	local p = docks[best] + Vector3.new(0, 2, 0)
	local out = (docks[best] - best.Position) * Vector3.new(1, 0, 1)
	return CFrame.lookAt(p, p + (if out.Magnitude > 1 then out.Unit else Vector3.xAxis))
end
-- The top surface under a spot, if it's level and dry with room for the crate: rays 4 studs around it agree.
local function flatTop(p: Vector3): Vector3?
	local down = Vector3.new(0, -800, 0)
	local hit = workspace:Raycast(p + Vector3.new(0, 400, 0), down, wetRay)
	if not hit or hit.Normal.Y < 0.95 or hit.Instance.Name == "Water" then
		return nil
	end
	for _, o in { Vector3.new(4, 0, 0), Vector3.new(-4, 0, 0), Vector3.new(0, 0, 4), Vector3.new(0, 0, -4) } do
		local near = workspace:Raycast(hit.Position + o + Vector3.new(0, 400, 0), down, wetRay)
		if not near or math.abs(near.Position.Y - hit.Position.Y) > 1.5 then
			return nil
		end
	end
	return hit.Position
end
if cityMode then
	local addressFolder = (city :: Instance):FindFirstChild("Addresses")
	wetRay.FilterDescendantsInstances = { vehiclesFolder, parcelsFolder, zonesModel, addressFolder :: Instance }
	for _, a in if oldCity then cityAddresses else {} do
		for _, r in { 16, 28, 40, 55, 70, 85, 100 } do
			for k = 0, 15 do
				local t = k * math.pi / 8
				local p = a.Position + Vector3.new(math.cos(t) * r, 0, math.sin(t) * r)
				local hit = workspace:Raycast(p + Vector3.new(0, 60, 0), Vector3.new(0, -120, 0), wetRay)
				if hit and hit.Instance.Name == "Water" and hit.Position.X - (cityOrigin :: Vector3).X < -900 then
					docks[a] = hit.Position
					break
				end
			end
			if docks[a] then
				break
			end
		end
	end
	for _, a in cityAddresses do
		local dock, b = a:GetAttribute("Dock"), a:GetAttribute("Body")
		if typeof(dock) == "Vector3" and typeof(b) == "number" then
			docks[a] = dock
			docksOn[b] = docksOn[b] or {}
			docksOn[b][a] = dock
		end
	end
	-- Helicopter addresses (Config.RopeDrop): the middle of a flat roof near the address, well above its street.
	-- (Spots found around the address sit on roof edges: measured in Studio, 2 of 1,020 passed.)
	local down = Vector3.new(0, -800, 0)
	for _, a in cityAddresses do
		for _, r in { 8, 16, 24, Config.RopeDrop.reach } do
			for k = 0, 7 do
				local t = k * math.pi / 4
				local p = a.Position + Vector3.new(math.cos(t) * r, 0, math.sin(t) * r)
				local hit = workspace:Raycast(p + Vector3.new(0, 400, 0), down, wetRay)
				if hit and hit.Position.Y - a.Position.Y >= Config.RopeDrop.rise and hit.Instance:IsA("BasePart") then
					local middle = hit.Instance.Position
					local top = flatTop(Vector3.new(middle.X, a.Position.Y, middle.Z)) or flatTop(p)
					if top and top.Y - a.Position.Y >= Config.RopeDrop.rise then
						rooftops[a] = top
						break
					end
				end
			end
			if rooftops[a] then
				break
			end
		end
	end
	wetRay.FilterDescendantsInstances = { vehiclesFolder, parcelsFolder, zonesModel }
	if RunService:IsStudio() then
		local nDocks, nRoofs = 0, 0
		for _ in docks do
			nDocks += 1
		end
		for _ in rooftops do
			nRoofs += 1
		end
		print(`World: {#cityAddresses} addresses, {nDocks} docks, {nRoofs} rooftops`)
	end
end

local function flatDistance(a: Vector3, b: Vector3): number
	return ((a - b) * Vector3.new(1, 0, 1)).Magnitude
end

-- "Docks_FishMarket" -> "Fish Market", "OldTown_TownhouseLow" -> "Townhouse", "House_C" -> "House"
local function friendly(building: string?): string
	if not building then
		return "Address"
	end
	if string.sub(building, 1, 5) == "House" then
		return "House"
	end
	local rest = string.match(building, "^[^_]+_(.+)$") or building
	for _, suffix in { "Low", "Short", "Tall" } do
		rest = string.gsub(rest, suffix .. "$", "")
	end
	return (string.gsub(rest, "(%l)(%u)", "%1 %2"))
end

-- An address in an open district, ideally a sensible distance away.
-- The Hub's practice ramp (the one nearest the spawn): a new player's first job lies beyond it, so the
-- green light leads them over it and their first minute ends in a big, harmless wipeout.
local firstRamp: Vector3? = nil
-- In the big world they start out on a quiet lane instead (WorldSecrets.first), already lined up with its first ramp.
local firstStart: CFrame? = nil
local firstAddress: BasePart? = nil -- and the door their first job goes to
if cityOrigin and not oldCity then
	local secrets = require(Shared.WorldSecrets)
	local r, f = secrets.ramps[1], secrets.first
	firstRamp = cityOrigin + Vector3.new(r[1], r[2], r[3])
	local at = cityOrigin + Vector3.new(f[1], f[2] + 3, f[3])
	firstStart = CFrame.lookAt(at, at + Vector3.new(f[4], 0, f[5]))
	local door, best = cityOrigin + Vector3.new(f[6], 0, f[7]), 40
	for _, a in cityAddresses do
		local gap = flatDistance(a.Position, door)
		if gap < best then
			best, firstAddress = gap, a
		end
	end
elseif citySpawn then
	local best = math.huge
	for _, d in (city :: Instance):GetDescendants() do
		if d.Name == "Ramp" and (d:IsA("Model") or d:IsA("BasePart")) then
			local at = if d:IsA("Model") then d:GetPivot().Position else (d :: BasePart).Position
			local gap = flatDistance(at, citySpawn.Position)
			if gap < best and gap < 200 then
				best, firstRamp = gap, at
			end
		end
	end
end

-- An address 250-900 studs away in an open district, at random.
-- `beyond` (a point, for a new player's first job): instead the nearest address of any district lying
-- straight on past that point (within ~18 degrees), if there is one; it's also a peek at a later district.
local function pickAddress(
	from: Vector3,
	open: { [string]: boolean },
	beyond: Vector3?,
	only: { [BasePart]: any }?
): BasePart
	local heading = beyond and ((beyond - from) * Vector3.new(1, 0, 1))
	if heading and heading.Magnitude > 1 then
		local best, bestDistance = nil, math.huge
		for _, a in cityAddresses do
			local to = (a.Position - from) * Vector3.new(1, 0, 1)
			local d = to.Magnitude
			if
				(not only or only[a] ~= nil)
				and d >= Config.JobMinDistance
				and d <= Config.JobMaxDistance
				and d < bestDistance
				and to.Unit:Dot(heading.Unit) > 0.95
			then
				best, bestDistance = a, d
			end
		end
		if best then
			return best
		end
	end
	local near, anywhere, allowed = {}, {}, {}
	for _, a in cityAddresses do
		if only and only[a] == nil then
			continue
		end
		table.insert(allowed, a)
		if open[a:GetAttribute("District") :: string] then
			table.insert(anywhere, a)
			local d = flatDistance(a.Position, from)
			if d >= Config.JobMinDistance and d <= Config.JobMaxDistance then
				table.insert(near, a)
			end
		end
	end
	local list = if #near > 0
		then near
		elseif #anywhere > 0 then anywhere
		elseif #allowed > 0 then allowed
		else cityAddresses
	return list[math.random(#list)]
end

local function pickWalk(from: Vector3, open: { [string]: boolean }): WalkMath.Walk
	local options, total = {}, 0
	for _, w in walks do
		local d = flatDistance(WalkMath.at(w, w.length / 2), from)
		if open[w.district] and d >= Config.JobMinDistance and d <= Config.JobMaxDistance then
			table.insert(options, w)
			total += w.weight
		end
	end
	if #options == 0 then
		return walks[math.random(#walks)]
	end
	local pick = math.random() * total
	for _, w in options do
		pick -= w.weight
		if pick <= 0 then
			return w
		end
	end
	return options[#options]
end

return {
	vehiclesFolder = vehiclesFolder,
	parcelsFolder = parcelsFolder,
	part = part,
	sign = sign,
	ROAD_W = ROAD_W,
	DEPOT_Z = DEPOT_Z,
	zonesModel = zonesModel,
	zoneCFrame = zoneCFrame,
	dropZoneAt = dropZoneAt,
	zones = zones,
	citySpawn = citySpawn,
	walks = walks,
	cityMode = cityMode,
	flatDistance = flatDistance,
	friendly = friendly,
	pickAddress = pickAddress,
	firstRamp = firstRamp,
	firstStart = firstStart,
	firstAddress = firstAddress,
	pickWalk = pickWalk,
	overWater = overWater,
	slipway = slipway,
	docks = docks,
	docksFor = docksFor,
	nearestDock = nearestDock,
	rooftops = rooftops,
	garageBay = garageBay,
}
