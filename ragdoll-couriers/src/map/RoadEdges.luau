-- Brings the ground up to every road's edge. The builder clears the terrain wide of each road for the road art's own
-- grass verge, but the art leaves the verge out near junctions: that left a trench 2-5 studs deep along one road edge in
-- five. Run after the roads are placed; safe to run again.

local RoadEdges = {}

local FALL = 0.35 -- studs down per stud out, where the land beyond is lower
local DEEPEST = 8 -- a bigger drop is a bridge or a flyover, not a gap
local UNDER = 0.5 -- how far under a road's surface the ground stays

-- Rays from above: roads, squares, set pieces and the ground, whichever is on top.
local function caster(world: Instance): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.RespectCanCollide = true
	local list: { Instance } = { workspace.Terrain }
	for _, name in { "Roads", "Plazas", "Landmarks", "Sites" } do
		local folder = world:FindFirstChild(name)
		if folder then
			table.insert(list, folder)
		end
	end
	params.FilterDescendantsInstances = list
	return params
end

export type Spot = { edge: Vector3, out: Vector3, from: number, back: number?, backY: number, material: Enum.Material }

-- Every road edge where the ground is lower than the road, `step` studs apart. `back`: how far out it comes up again.
function RoadEdges.find(world: Instance, graph: any, step: number): ({ Spot }, number)
	local origin = world:GetAttribute("Origin") :: Vector3
	local params = caster(world)
	local spots: { Spot }, checked = {}, 0
	local started = os.clock()
	for _, e in graph.edges do
		local road = graph.roads[e[3]]
		if not road then
			continue
		end
		local points = { graph.nodes[e[1]] }
		for i = 1, #e[4], 3 do
			table.insert(points, { e[4][i], e[4][i + 1], e[4][i + 2] })
		end
		table.insert(points, graph.nodes[e[2]])
		for i = 2, #points do
			local a = origin + Vector3.new(points[i - 1][1], points[i - 1][2], points[i - 1][3])
			local b = origin + Vector3.new(points[i][1], points[i][2], points[i][3])
			local flat = (b - a) * Vector3.new(1, 0, 1)
			if flat.Magnitude < 0.5 then
				continue
			end
			local right = Vector3.new(-flat.Z, 0, flat.X).Unit
			for s = 0, flat.Magnitude, step do
				local mid = a:Lerp(b, s / flat.Magnitude)
				for _, side in { -1, 1 } do
					checked += 1
					local out = right * side
					local lastY, edge, spot: Spot?, deepest = nil :: number?, 0, nil :: Spot?, 0
					for off = road[3] / 2 - 4, road[3] / 2 + 24 do
						local hit =
							workspace:Raycast(mid + out * off + Vector3.new(0, 9, 0), Vector3.new(0, -30, 0), params)
						if not hit or hit.Material == Enum.Material.Water then
							if not spot or not spot.back then
								spot = nil -- a bridge or a quay
							end
							break
						end
						local y = hit.Position.Y
						if not lastY or (not spot and hit.Instance ~= workspace.Terrain) then
							lastY, edge = y, off
						elseif not spot then
							local at = mid + out * edge
							spot = {
								edge = Vector3.new(at.X, lastY, at.Z),
								out = out,
								from = edge,
								back = nil,
								backY = y,
								material = hit.Material,
							}
							deepest = lastY - y
						elseif hit.Instance ~= workspace.Terrain then
							break -- another road, or a building's plinth
						end
						if spot then
							deepest = math.max(deepest, spot.edge.Y - y)
							if off - spot.from > 2 and spot.edge.Y - y < 0.8 then
								spot.back, spot.backY, spot.material = off - spot.from, y, hit.Material
								break
							end
						end
					end
					if spot and deepest > 0.8 and deepest < DEEPEST then
						table.insert(spots, spot)
					end
				end
				if os.clock() - started > 0.05 then
					task.wait()
					started = os.clock()
				end
			end
		end
	end
	return spots, checked
end

-- Fills them in. Returns how many 4-stud columns of ground it raised.
function RoadEdges.fill(world: Instance, graph: any): number
	local spots = RoadEdges.find(world, graph, 3)
	-- the height each column wants: straight across to where the ground comes back up, or a gentle bank down to it
	local want: { [number]: { [number]: { y: number, material: Enum.Material } } } = {}
	for _, spot in spots do
		for d = -4, spot.back or 24, 2 do
			local at = spot.edge + spot.out * d
			local y = spot.edge.Y - 0.2
			if d > 0 then
				y = if spot.back then y + (spot.backY - y) * d / spot.back else y - d * FALL
			end
			local cx, cz = math.floor(at.X / 4), math.floor(at.Z / 4)
			local row = want[cx] or {}
			want[cx] = row
			local was = row[cz]
			if not was or y > was.y then
				row[cz] = { y = y, material = spot.material }
			end
		end
	end
	-- never up through a road, a square or a set piece: under the lowest one touching the column
	local solid = RaycastParams.new()
	solid.FilterType = Enum.RaycastFilterType.Include
	local folders: { Instance } = {}
	for _, name in { "Roads", "Plazas", "Landmarks", "Sites" } do
		local folder = world:FindFirstChild(name)
		if folder then
			table.insert(folders, folder)
		end
	end
	solid.FilterDescendantsInstances = folders
	local raised, started = 0, os.clock()
	local terrain = workspace.Terrain
	for cx, row in want do
		for cz, w in row do
			local y = w.y
			for dx = 0, 4, 2 do
				for dz = 0, 4, 2 do
					local from = Vector3.new(cx * 4 + dx, w.y + 5, cz * 4 + dz)
					local hit = workspace:Raycast(from, Vector3.new(0, -12, 0), solid)
					if hit then
						y = math.min(y, hit.Position.Y - UNDER)
					end
				end
			end
			local bottom = math.floor(y / 4) * 4 - 12
			local lo = Vector3.new(cx * 4, bottom, cz * 4)
			local region = Region3.new(lo, lo + Vector3.new(4, 16, 4))
			local materials, occupancy = terrain:ReadVoxels(region, 4)
			local changed, wet = false, false
			for i = 1, 4 do
				local fill = math.clamp((y - (bottom + (i - 1) * 4)) / 4, 0, 1)
				local is = materials[1][i][1]
				wet = wet or is == Enum.Material.Water
				if fill > 0.05 and (is == Enum.Material.Air or occupancy[1][i][1] < fill - 0.02) then
					materials[1][i][1] = if is == Enum.Material.Air then w.material else is
					occupancy[1][i][1] = fill
					changed = true
				end
			end
			if changed and not wet then
				terrain:WriteVoxels(region, 4, materials, occupancy)
				raised += 1
			end
			if os.clock() - started > 0.05 then
				task.wait()
				started = os.clock()
			end
		end
	end
	return raised
end

-- Terrain is drawn from 4-stud blocks, so it bulges up beside a column that was filled. Shaves it back wherever it shows
-- through a road or pavement. Returns how many spots still show after the last round.
function RoadEdges.trim(world: Instance, graph: any): number
	local origin = world:GetAttribute("Origin") :: Vector3
	local paved = RaycastParams.new()
	paved.FilterType = Enum.RaycastFilterType.Include
	local folders: { Instance } = {}
	for _, name in { "Roads", "Plazas" } do
		local folder = world:FindFirstChild(name)
		if folder then
			table.insert(folders, folder)
		end
	end
	paved.FilterDescendantsInstances = folders
	local ground = RaycastParams.new()
	ground.FilterType = Enum.RaycastFilterType.Include
	ground.FilterDescendantsInstances = { workspace.Terrain }
	local terrain, started, showing = workspace.Terrain, os.clock(), 0
	for _ = 1, 6 do
		showing = 0
		local lower: { [number]: { [number]: { by: number, y: number } } } = {}
		for _, e in graph.edges do
			local road = graph.roads[e[3]]
			local points = { graph.nodes[e[1]] }
			for i = 1, #e[4], 3 do
				table.insert(points, { e[4][i], e[4][i + 1], e[4][i + 2] })
			end
			table.insert(points, graph.nodes[e[2]])
			local half = if road then road[3] / 2 + 8 else 12
			for i = 2, #points do
				local a = origin + Vector3.new(points[i - 1][1], points[i - 1][2], points[i - 1][3])
				local b = origin + Vector3.new(points[i][1], points[i][2], points[i][3])
				local flat = (b - a) * Vector3.new(1, 0, 1)
				if flat.Magnitude < 0.5 then
					continue
				end
				local right = Vector3.new(-flat.Z, 0, flat.X).Unit
				for s = 0, flat.Magnitude, 3 do
					for off = -half, half, 2 do
						local from = a:Lerp(b, s / flat.Magnitude) + right * off + Vector3.new(0, 5, 0)
						local top = workspace:Raycast(from, Vector3.new(0, -9, 0), paved)
						if not top or top.Normal.Y < 0.97 then
							continue -- the sloped verge is meant to run into the ground
						end
						local dirt = workspace:Raycast(from, Vector3.new(0, -9, 0), ground)
						local over = if dirt and dirt.Material ~= Enum.Material.Water
							then dirt.Position.Y - top.Position.Y
							else 0
						if over > 0.05 then
							showing += 1
							-- the four columns whose middles surround this spot
							local cx, cz = math.floor(from.X / 4 - 0.5), math.floor(from.Z / 4 - 0.5)
							for x = cx, cx + 1 do
								local row = lower[x] or {}
								lower[x] = row
								for z = cz, cz + 1 do
									if not row[z] or over > row[z].by then
										row[z] = { by = over, y = top.Position.Y }
									end
								end
							end
						end
					end
					if os.clock() - started > 0.05 then
						task.wait()
						started = os.clock()
					end
				end
			end
		end
		if showing == 0 then
			break
		end
		for cx, row in lower do
			for cz, cut in row do
				local lo = Vector3.new(cx * 4, math.floor(cut.y / 4) * 4 - 8, cz * 4)
				local region = Region3.new(lo, lo + Vector3.new(4, 16, 4))
				local materials, occupancy = terrain:ReadVoxels(region, 4)
				local left = (cut.by + 0.2) / 4
				for i = 4, 2, -1 do
					local is = materials[1][i][1]
					if left <= 0 or is == Enum.Material.Water then
						break
					elseif is ~= Enum.Material.Air then
						local take = math.min(left, occupancy[1][i][1])
						left -= take
						occupancy[1][i][1] -= take
						if occupancy[1][i][1] < 0.02 then
							materials[1][i][1], occupancy[1][i][1] = Enum.Material.Air, 0
						end
					end
				end
				terrain:WriteVoxels(region, 4, materials, occupancy)
				if os.clock() - started > 0.05 then
					task.wait()
					started = os.clock()
				end
			end
		end
	end
	return showing
end

return RoadEdges
