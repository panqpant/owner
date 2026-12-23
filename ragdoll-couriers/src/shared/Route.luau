-- Directions along the roads: the quickest way over the road network (WorldGraph) from where you are to the drop-off.
-- All in the world's own studs (0 to 6,000), as WorldGraph is.

local Route = {}

export type Edge = {
	a: number,
	b: number,
	points: { Vector3 },
	cum: { number },
	length: number,
	speed: number,
	name: string,
}
export type Net = { nodes: { Vector3 }, edges: { Edge }, out: { { number } } } -- out: node -> the edges at it

local TURN_BACK = 90 -- studs: going back the way you came has to save at least this much
local JOIN_SPEED = 0.7

function Route.load(graph: any): Net
	local nodes, edges, out = {}, {}, {}
	for k, n in graph.nodes do
		nodes[k] = Vector3.new(n[1], n[2], n[3])
		out[k] = {}
	end
	for k, e in graph.edges do
		local points, cum = { nodes[e[1]] }, { 0 }
		for i = 1, #e[4], 3 do
			table.insert(points, Vector3.new(e[4][i], e[4][i + 1], e[4][i + 2]))
		end
		table.insert(points, nodes[e[2]])
		for i = 2, #points do
			cum[i] = cum[i - 1] + (points[i] - points[i - 1]).Magnitude
		end
		local road = graph.roads[e[3]] -- none: a join over a kerb or across a square
		edges[k] = {
			a = e[1],
			b = e[2],
			points = points,
			cum = cum,
			length = cum[#cum],
			speed = if road then road[4] else JOIN_SPEED,
			name = if road then road[1] else "",
		}
		table.insert(out[e[1]], k)
		table.insert(out[e[2]], k)
	end
	return { nodes = nodes, edges = edges, out = out }
end

-- The nearest place on a road: the edge, how far along it, the spot, and how far away it is.
-- A height difference counts three times over, so a bridge above you isn't the road you're on.
function Route.snap(net: Net, p: Vector3): (number, number, Vector3, number)
	local bestEdge, bestAt, bestSpot, best = 1, 0, net.nodes[1], math.huge
	for k, e in net.edges do
		for i = 2, #e.points do
			local a, b = e.points[i - 1], e.points[i]
			local ab = (b - a) * Vector3.new(1, 0, 1)
			local t = math.clamp((p - a):Dot(ab) / math.max(ab:Dot(ab), 1e-6), 0, 1)
			local spot = a:Lerp(b, t)
			local d = ((spot - p) * Vector3.new(1, 3, 1)).Magnitude
			if d < best then
				bestEdge, bestAt, bestSpot, best = k, e.cum[i - 1] + (e.cum[i] - e.cum[i - 1]) * t, spot, d
			end
		end
	end
	return bestEdge, bestAt, bestSpot, best
end

-- The points of an edge between two distances along it, in the order travelled (both ends included).
local function stretch(e: Edge, from: number, to: number): { Vector3 }
	local function at(s: number): Vector3
		for i = 2, #e.points do
			if s <= e.cum[i] or i == #e.points then
				local seg = math.max(e.cum[i] - e.cum[i - 1], 1e-6)
				return e.points[i - 1]:Lerp(e.points[i], math.clamp((s - e.cum[i - 1]) / seg, 0, 1))
			end
		end
		return e.points[1]
	end
	local out = { at(from) }
	local lo, hi = math.min(from, to), math.max(from, to)
	local first, last, step = 1, #e.points, 1
	if to < from then
		first, last, step = last, first, -1
	end
	for i = first, last, step do
		if e.cum[i] > lo + 0.1 and e.cum[i] < hi - 0.1 then
			table.insert(out, e.points[i])
		end
	end
	table.insert(out, at(to))
	return out
end

-- The way from `from` to `to` as a line of points (starting on the road beside you and ending at the drop-off), its
-- length in studs, and the road each point is on. `heading`: which way you're facing.
function Route.find(net: Net, from: Vector3, to: Vector3, heading: Vector3?): ({ Vector3 }, number)
	local e1, s1 = Route.snap(net, from)
	local e2, s2 = Route.snap(net, to)
	local start, goal = net.edges[e1], net.edges[e2]

	local function back(target: number): number -- the extra cost of setting off against the way you face
		if not heading or start.length < 1 then
			return 0
		end
		local pts = stretch(start, s1, math.clamp(s1 + math.sign(target - s1) * 20, 0, start.length))
		local dir = (pts[#pts] - pts[1]) * Vector3.new(1, 0, 1)
		return if dir.Magnitude > 1 and dir:Dot(heading) < 0 then TURN_BACK else 0
	end

	local cost: { number }, via: { number }, done: { boolean } = {}, {}, {}
	local open: { [number]: boolean } = {}
	cost[start.a] = s1 / start.speed + back(0)
	open[start.a] = true
	local viaB = (start.length - s1) / start.speed + back(start.length)
	if viaB < (cost[start.b] or math.huge) then
		cost[start.b] = viaB
		open[start.b] = true
	end
	local direct = if e1 == e2 then math.abs(s2 - s1) / start.speed + back(s2) else math.huge
	local best, bestNode = direct, nil :: number?
	while true do
		local node, least = nil, best
		for n in open do -- a few dozen at most: a plain scan beats keeping a heap
			local guess = cost[n] + ((net.nodes[n] - to) * Vector3.new(1, 0, 1)).Magnitude
			if guess < least then
				node, least = n, guess
			end
		end
		if not node then
			break -- nothing left that could beat the best way found
		end
		open[node], done[node] = nil, true
		for _, last in { { goal.a, s2 }, { goal.b, goal.length - s2 } } do
			if last[1] == node and cost[node] + last[2] / goal.speed < best then
				best, bestNode = cost[node] + last[2] / goal.speed, node
			end
		end
		for _, k in net.out[node] do
			local e = net.edges[k]
			local other = if e.a == node then e.b else e.a
			local c = cost[node] + e.length / e.speed
			if not done[other] and c < (cost[other] or math.huge) then
				cost[other], via[other], open[other] = c, k, true
			end
		end
	end

	local legs: { { Vector3 } } = {}
	if bestNode then
		local n = bestNode :: number
		table.insert(
			legs,
			stretch(goal, if goal.a == n and (goal.b ~= n or s2 <= goal.length / 2) then 0 else goal.length, s2)
		)
		while via[n] do
			local e = net.edges[via[n]]
			table.insert(legs, 1, if e.b == n then stretch(e, 0, e.length) else stretch(e, e.length, 0))
			n = if e.b == n then e.a else e.b
		end
		local toA, toB = s1 / start.speed + back(0), (start.length - s1) / start.speed + back(start.length)
		local useA = if start.a == start.b then toA <= toB else n == start.a
		table.insert(legs, 1, stretch(start, s1, if useA then 0 else start.length))
	elseif direct < math.huge then
		legs[1] = stretch(start, s1, s2)
	end
	table.insert(legs, { to })

	local points: { Vector3 }, length = {}, 0
	for _, leg in legs do
		for _, p in leg do
			local prev = points[#points]
			local gap = if prev then (p - prev).Magnitude else 1
			if gap > 0.5 then
				table.insert(points, p)
				length += if prev then gap else 0
			end
		end
	end
	return points, length
end

return Route
