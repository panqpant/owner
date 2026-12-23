-- The way to the drop-off along the roads: painted on the road ahead of you as you drive, and drawn on the maps
-- (Minimap.client reads `points`). Courier.client calls `update` every frame; the maths is in Route.luau.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Route = require(Shared:WaitForChild("Route"))

local Directions = {
	points = {} :: { Vector3 }, -- in the world's own studs, from you to the drop-off (empty: no directions)
	length = 0,
	version = 0, -- goes up whenever `points` changes
}

local GAP, DASH, AHEAD = 13, 7.5, 230 -- studs: from one dash to the next, a dash's length, how far ahead they go
local EVERY = 0.3
local OFF_ROAD = 14 -- further than this from a road, the line starts at you

local net: Route.Net? = nil
local nextAt = 0
local dashes: { Part } = {}
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include

local function dash(k: number): Part
	local p = dashes[k]
	if not p then
		p = Instance.new("Part")
		p.Name = "RouteDash"
		p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
		p.Color = Color3.fromRGB(40, 225, 105)
		p.Material = Enum.Material.Neon
		dashes[k] = p
	end
	return p
end

local function hide(from: number)
	for k = from, #dashes do
		dashes[k].Parent = nil
	end
end

function Directions.clear()
	if #Directions.points > 0 then
		Directions.points, Directions.length = {}, 0
		Directions.version += 1
		hide(1)
	end
	nextAt = 0
end

local function paint(points: { Vector3 }, length: number, origin: Vector3)
	local world = workspace:FindFirstChild("World")
	local ground: { Instance } = { workspace.Terrain }
	for _, name in { "Roads", "Plazas", "Landmarks", "Drawbridge" } do
		table.insert(ground, world and world:FindFirstChild(name) :: any)
	end
	params.FilterDescendantsInstances = ground
	-- counted back from the drop-off, so the dashes stay put on the road while you drive over them
	local at, n = GAP - (length % GAP) + 1, 0
	local walked = 0
	for i = 2, #points do
		local a, b = points[i - 1], points[i]
		local seg = (b - a).Magnitude
		while at <= walked + seg and at < AHEAD do
			local spot = origin + a:Lerp(b, (at - walked) / math.max(seg, 1e-3))
			local dir = (b - a).Unit
			local hit = workspace:Raycast(spot + Vector3.yAxis * 5, -Vector3.yAxis * 14, params)
			local up = if hit then hit.Normal else Vector3.yAxis
			local base = if hit then hit.Position else spot
			n += 1
			local p = dash(n)
			local near = math.clamp(1 - at / AHEAD, 0, 1)
			p.Size = Vector3.new(2.6, 0.12, DASH)
			p.Transparency = 0.75 - 0.5 * near
			if math.abs(dir:Dot(up)) < 0.95 then
				p.CFrame = CFrame.lookAt(base + up * 0.14, base + up * 0.14 + (dir - up * dir:Dot(up)), up)
			end
			p.Parent = workspace
			at += GAP
		end
		walked += seg
		if at >= AHEAD then
			break
		end
	end
	hide(n + 1)
end

-- `to`: where the job goes, or nil for no job. True when there's a line to follow.
function Directions.update(from: Vector3, look: Vector3, to: Vector3?): boolean
	local world = workspace:FindFirstChild("World")
	local origin = world and world:GetAttribute("Origin") :: Vector3?
	if not to or not origin then
		Directions.clear()
		return false
	end
	if os.clock() < nextAt then
		return #Directions.points > 0
	end
	nextAt = os.clock() + EVERY
	local graph = net or Route.load(require(Shared:WaitForChild("WorldGraph")))
	net = graph
	local here = from - origin
	local points, length = Route.find(graph, here, to - origin, look)
	local first = points[1]
	local off = ((first - here) * Vector3.new(1, 0, 1)).Magnitude
	if off > OFF_ROAD then
		table.insert(points, 1, here)
		length += off
	end
	Directions.points, Directions.length = points, length
	Directions.version += 1
	paint(points, length, origin)
	return true
end

return Directions
