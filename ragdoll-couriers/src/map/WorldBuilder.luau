--!strict
-- Greybox of the 6,000-stud world from art/map/world_export.py (World/Plan + World/Terrain1-6).
-- Baked into the place once, in Studio's Edit mode, then saved (Play and live servers never build it):
--     local c = game.ServerStorage.Map.WorldBuilder:Clone() c.Parent = game.ServerStorage.Map require(c).build() c:Destroy()
-- Terrain is written as voxels; roads, buildings, plazas and landmarks are plain anchored parts under workspace.World.

local HttpService = game:GetService("HttpService")
local CollectionService = game:GetService("CollectionService")

local WorldBuilder = {}

local ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local MATERIALS = {
	[0] = Enum.Material.Grass,
	[1] = Enum.Material.LeafyGrass,
	[2] = Enum.Material.Sand,
	[3] = Enum.Material.Sandstone,
	[4] = Enum.Material.Rock,
	[5] = Enum.Material.Snow,
	[6] = Enum.Material.Sand, -- seabed, water to 0
	[7] = Enum.Material.Ground, -- riverbed, water 8 above it
	[8] = Enum.Material.Limestone, -- meadow: the open land's lighter green
	[9] = Enum.Material.Mud, -- meadow: the deeper green
	[10] = Enum.Material.Salt, -- river shore out of town (Pebble is not a terrain material)
	[11] = Enum.Material.Slate, -- quay stone along the river in town
	[12] = Enum.Material.Basalt, -- wheat fields, wildflowers
	[13] = Enum.Material.CrackedLava, -- ploughed earth
}
local CARTOON = { -- art/lib.py palette swatches the old map's terrain used
	[Enum.Material.Grass] = "74b04f", -- grass
	[Enum.Material.LeafyGrass] = "5e9a45",
	[Enum.Material.Sand] = "e8d39a", -- sand
	[Enum.Material.Sandstone] = "d2a679", -- tan
	[Enum.Material.Rock] = "8a857e", -- darker than stone: pale rock read as white lumps
	[Enum.Material.Snow] = "e9edf3", -- white
	[Enum.Material.Ground] = "e8d39a", -- riverbed shows on open banks: sand, as the old map's shores
	[Enum.Material.Pavement] = "b8b6b0", -- concrete, as the pavement meshes
	[Enum.Material.Limestone] = "8cbd5f", -- meadow, lighter
	[Enum.Material.Mud] = "629d49", -- meadow, deeper
	[Enum.Material.Salt] = "a89c86", -- river shore: pebble grey-brown (paler read as white)
	[Enum.Material.Basalt] = "e3ac2e", -- wheat gold (paler washed out in Studio's light)
	[Enum.Material.CrackedLava] = "9a5c38", -- ploughed earth
	[Enum.Material.Slate] = "a8a29a", -- quay stone, as the quay roads' walls
}
local ROAD_LOOK = {
	motorway = { "3a3d42", Enum.Material.Asphalt },
	avenue = { "45484d", Enum.Material.Asphalt },
	street = { "50535a", Enum.Material.Asphalt },
	lane = { "5a5d63", Enum.Material.Asphalt },
	alley = { "6a6660", Enum.Material.Concrete },
	quay = { "8a8478", Enum.Material.Concrete },
	trail = { "a08a64", Enum.Material.Ground },
	cobble = { "7a6e62", Enum.Material.Cobblestone },
}
local LANDMARK = { -- height, collides
	tower = { 220, true },
	spiral = { 36, true },
	station = { 20, true },
	garage = { 24, true },
	shed = { 24, true },
	crane = { 90, true },
	helipad = { 1, true },
	slipway = { 1, false },
	pier = { 2, false },
	bridge = { 2, false },
	subway = { 6, false },
}
local PARK_PAINT = { "e8443a", "3a7bf0", "ffd23f", "43b85c", "ff9a2e", "8b5cf6", "f4f4f8" } -- parked cars (lib palette)
-- a parked car: anchored, in one of the park's colours (a taxi keeps its yellow)
local function paintCar(model: Model, i: number)
	local paint = if model.Name == "Traffic_Taxi" then "ffd23f" else PARK_PAINT[(i - 1) % #PARK_PAINT + 1]
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Anchored = true
			if string.sub(d.Name, 1, 5) == "Paint" then
				d.Color = Color3.fromHex(paint)
				local sa = d:FindFirstChildOfClass("SurfaceAppearance")
				if sa then
					sa:Destroy()
				end
			end
		end
	end
end
local DISTRICTS = { -- plan sheets with building art (art/map/street_plan.py all_sheets)
	"downtown",
	"port_city",
	"pinecrest",
	"old_town",
	"suburbs",
	"business_park",
	"industrial",
	"millbrook",
	"gullhaven",
	"dust_creek",
	"beach",
	"snowpeak",
	"peaks", -- the mountain set pieces (landmarks/peaks.py): dam, mine head, falls, lookout
	"attractions", -- the stadium, fairground, balloons, wind farm, ski area... (landmarks/attractions.py)
	"airfield", -- Dust Creek Airfield (landmarks/airfield.py): runway, apron, hangars, tower, drop zone
}
local SHEET_DISTRICT = { -- plan sheets onto Config.Districts (level unlocks) until the districts are redone
	downtown = "Downtown",
	port_city = "Docks",
	old_town = "OldTown",
	suburbs = "Suburbs",
	pinecrest = "Mountain",
	snowpeak = "Mountain",
}
local SHEET_BUILDING = { -- the job board's "Office, Downtown" word
	downtown = "Office",
	port_city = "Warehouse",
	old_town = "Townhouse",
	suburbs = "House",
	pinecrest = "Chalet",
	snowpeak = "Chalet",
	business_park = "Office",
	industrial = "Factory",
	millbrook = "Cottage",
	gullhaven = "Cottage",
	dust_creek = "Ranch",
	beach = "Beach Hut",
}
local CHUNK = 128 -- studs of terrain per WriteVoxels call
local THICK = 4 -- road slab, deep enough to hide the gap left by clearing the voxel at its top
local CLEAR = 64 -- studs of air kept over every road (the deepest cut is 56)

local function part(name: string, size: Vector3, cf: CFrame, hex: string, parent: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = Color3.fromHex(hex)
	p.Material = Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function label(text: string, adornee: BasePart, height: number)
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(240, 40)
	gui.StudsOffsetWorldSpace = Vector3.new(0, height, 0)
	gui.MaxDistance = 400
	gui.AlwaysOnTop = false -- labels showing through every wall looked like debug text
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.Text = text
	t.TextScaled = true
	t.Font = Enum.Font.GothamBold
	t.TextColor3 = Color3.new(1, 1, 1)
	t.TextStrokeTransparency = 0.3
	t.Parent = gui
	gui.Parent = adornee
end

-- Two wedges make a triangle (a, b, c in world space, flat or not), `thick` studs through.
local function triangle(
	a: Vector3,
	b: Vector3,
	c: Vector3,
	thick: number,
	hex: string,
	parent: Instance,
	material: Enum.Material?
)
	local ab, ac, bc = b - a, c - a, c - b
	local abd, acd, bcd = ab:Dot(ab), ac:Dot(ac), bc:Dot(bc)
	if abd > acd and abd > bcd then
		c, a = a, c
	elseif acd > bcd and acd > abd then
		a, b = b, a
	end
	ab, ac, bc = b - a, c - a, c - b
	if ac:Cross(ab).Magnitude < 1e-3 then
		return -- degenerate
	end
	local right = ac:Cross(ab).Unit
	local up = bc:Cross(right).Unit
	local back = bc.Unit
	local height = math.abs(ab:Dot(up))
	for _, w in
		{ { (a + b) / 2, right, back, math.abs(ab:Dot(back)) }, { (a + c) / 2, -right, -back, math.abs(ac:Dot(back)) } }
	do
		local wedge = Instance.new("WedgePart")
		wedge.Anchored = true
		wedge.Size = Vector3.new(thick, height, w[4])
		wedge.CFrame = CFrame.fromMatrix(w[1], w[2], up, w[3])
		wedge.Color = Color3.fromHex(hex)
		wedge.Material = material or Enum.Material.SmoothPlastic
		wedge.Parent = parent
		-- flat triangles only: clear the terrain above so 4-stud voxels don't poke through
		workspace.Terrain:FillWedge(
			wedge.CFrame + Vector3.new(0, CLEAR / 2 - 1.5, 0),
			Vector3.new(CLEAR, height, w[4]),
			Enum.Material.Air
		)
	end
end

function WorldBuilder.build(offset: Vector3?)
	local folder = script.Parent:FindFirstChild("World") :: Folder
	assert(folder, "ServerStorage.Map.World is missing: run art/map/world_export.py and sync")
	local plan = HttpService:JSONDecode(require(folder:FindFirstChild("Plan") :: ModuleScript) :: any)
	local n, cell, extent = plan.n, plan.cell, plan.extent
	-- the world's middle sits at `offset`; the default keeps it clear of the old city round the origin
	local centre = offset or Vector3.new(10000, 0, 0)
	local origin = Vector3.new(centre.X - extent / 2, 0, centre.Z - extent / 2)
	assert(origin.X % 4 == 0 and origin.Z % 4 == 0, "offset must leave the corner on the 4-stud voxel grid")

	local old = workspace:FindFirstChild("World")
	if old then
		old:Destroy()
	end
	local world = Instance.new("Folder")
	world.Name = "World"
	world:SetAttribute("Origin", origin)
	world:SetAttribute("Centre", Vector3.new(centre.X, 0, centre.Z))
	world:SetAttribute("Edge", extent / 2 - 50) -- Courier.client turns vehicles back past this
	world.Parent = workspace

	-- terrain grid: 3 characters per cell, value = round((height + 100) * 2) * 16 + material
	local lookup = {}
	for i = 1, 64 do
		lookup[string.byte(ALPHA, i)] = i - 1
	end
	local H, M = table.create(n * n, 0), table.create(n * n, 0)
	local k = 0
	for chunk = 1, 6 do
		local rows = require(folder:FindFirstChild("Terrain" .. chunk) :: ModuleScript) :: { string }
		for _, row in rows do
			for i = 0, n - 1 do
				local a, b, c = string.byte(row, i * 3 + 1, i * 3 + 3)
				local v = lookup[a] * 4096 + lookup[b] * 64 + lookup[c]
				k += 1
				M[k] = v % 16
				if H[k] > 230 and (M[k] <= 1 or M[k] == 8 or M[k] == 9) then
					M[k] = 5 -- no green lawns up in the snow
				end
				H[k] = (v // 16) / 2 - 100
			end
		end
	end
	assert(k == n * n, `terrain has {k} cells, expected {n * n}`)
	-- street life (art/map/world_streets.py): paved cells, kit props; the clients drive and walk the rest
	-- a clone: in Edit mode require() keeps the first copy it read until Studio restarts, so a re-bake used old streets
	local streets = require(
		(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("WorldStreets") :: ModuleScript):Clone()
	)
	local paved = {}
	for _, run in streets.paved do
		for c = run[1], run[1] + run[2] - 1 do
			paved[c] = true
		end
	end

	local function cellAt(x: number, z: number): number
		local i = math.clamp(math.round(x / cell), 0, n - 1)
		local j = math.clamp(math.round(z / cell), 0, n - 1)
		return j * n + i + 1
	end
	local function height(x: number, z: number): number
		local gx, gz = math.clamp(x / cell, 0, n - 1.001), math.clamp(z / cell, 0, n - 1.001)
		local i, j = math.floor(gx), math.floor(gz)
		local fx, fz = gx - i, gz - j
		local r = j * n + i + 1
		local top = H[r] + (H[r + 1] - H[r]) * fx
		local bottom = H[r + n] + (H[r + n + 1] - H[r + n]) * fx
		return top + (bottom - top) * fz
	end

	local terrain = workspace.Terrain
	-- cartoon ground like the old map's palette meshes: flat colours, no grass blades, no material textures
	terrain.Decoration = false
	terrain.WaterColor = Color3.fromHex("2a7ba6")
	terrain.WaterTransparency, terrain.WaterReflectance = 0.25, 0.35
	terrain.WaterWaveSize, terrain.WaterWaveSpeed = 0.12, 9
	local materialService = game:GetService("MaterialService")
	for material, hex in CARTOON do
		local name = "Cartoon" .. material.Name
		if not materialService:FindFirstChild(name) then
			local variant = Instance.new("MaterialVariant")
			variant.Name = name
			variant.BaseMaterial = material
			variant.Parent = materialService
		end
		materialService:SetBaseMaterialOverride(material, name)
		terrain:SetMaterialColor(material, Color3.fromHex(hex))
	end
	local started = os.clock()
	for cz = 0, extent - 1, CHUNK do
		for cx = 0, extent - 1, CHUNK do
			local nx = math.min(CHUNK, extent - cx) // 4
			local nz = math.min(CHUNK, extent - cz) // 4
			local hs, lows, tops, mats = {}, {}, {}, {}
			local ylo, yhi = math.huge, -math.huge
			for ix = 1, nx do
				hs[ix], lows[ix], tops[ix], mats[ix] = {}, {}, {}, {}
				for iz = 1, nz do
					local x, z = cx + ix * 4 - 2, cz + iz * 4 - 2
					local h = height(x, z)
					-- solid down to the lowest neighbour so cliffs have sides
					local low = math.min(h, height(x - 4, z), height(x + 4, z), height(x, z - 4), height(x, z + 4)) - 8
					local c = cellAt(x, z)
					local m = M[c]
					local top = if m == 6 then 0 elseif m == 7 then H[c] + 8 else -math.huge
					local mat = if paved[c] and (m <= 1 or m == 8 or m == 9)
						then Enum.Material.Pavement
						else MATERIALS[m]
					hs[ix][iz], lows[ix][iz], tops[ix][iz], mats[ix][iz] = h, low, top, mat
					ylo = math.min(ylo, low)
					yhi = math.max(yhi, h, top)
				end
			end
			ylo, yhi = math.floor(ylo / 4) * 4, math.ceil(yhi / 4) * 4
			local ny = (yhi - ylo) // 4
			local vm, vo = table.create(nx), table.create(nx)
			for ix = 1, nx do
				local mx, ox = table.create(ny), table.create(ny)
				for iy = 1, ny do
					local yb = ylo + (iy - 1) * 4
					local my, oy = table.create(nz, Enum.Material.Air), table.create(nz, 0)
					for iz = 1, nz do
						local h = hs[ix][iz]
						if yb + 4 > lows[ix][iz] and yb < h then
							my[iz] = mats[ix][iz]
							oy[iz] = math.clamp((h - yb) / 4, 0.05, 1)
						elseif yb < tops[ix][iz] then
							my[iz] = Enum.Material.Water
							oy[iz] = math.clamp((tops[ix][iz] - yb) / 4, 0.05, 1)
						end
					end
					mx[iy], ox[iy] = my, oy
				end
				vm[ix], vo[ix] = mx, ox
			end
			local lo = origin + Vector3.new(cx, ylo, cz)
			terrain:WriteVoxels(Region3.new(lo, lo + Vector3.new(nx * 4, ny * 4, nz * 4)), 4, vm, vo)
		end
		task.wait()
		print(
			`World terrain: row {cz // CHUNK + 1} of {math.ceil(extent / CHUNK)} ({math.round(os.clock() - started)} s)`
		)
	end

	-- roads: a slab per segment and a disc at each bend, top at the graded height
	local roads = Instance.new("Folder")
	roads.Name = "Roads"
	roads.Parent = world
	-- the drawbridge's gap in the coast road (art/map/world_roads.py DRAWBRIDGE): no slab or pier there, the
	-- leaves built below are the road
	local gap = require(folder:FindFirstChild("Drawbridge") :: ModuleScript) :: { a: Vector3, b: Vector3, w: number }
	local gapMid, gapHalf =
		(gap.a + gap.b) / 2 * Vector3.new(1, 0, 1), ((gap.b - gap.a) * Vector3.new(1, 0, 1)).Magnitude / 2
	local function inGap(name: string, at: Vector3): boolean
		return name == "coast road" and ((at - origin) * Vector3.new(1, 0, 1) - gapMid).Magnitude < gapHalf - 0.1
	end
	for _, r in plan.roads do
		local look = ROAD_LOOK[r.k] or ROAD_LOOK.street
		local model = Instance.new("Model")
		model.Name = r.n
		model:SetAttribute("Kind", r.k)
		local p = r.p
		local count = #p // 3
		for i = 1, count do
			local a = origin + Vector3.new(p[i * 3 - 2], p[i * 3 - 1], p[i * 3])
			if i < count then
				local b = origin + Vector3.new(p[i * 3 + 1], p[i * 3 + 2], p[i * 3 + 3])
				local len = (b - a).Magnitude
				if len > 0.1 and not inGap(r.n, (a + b) / 2) then
					local slab = part(
						"Road",
						Vector3.new(r.w, THICK, len),
						CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, -THICK / 2, 0),
						look[1],
						model
					)
					slab.Material = look[2]
					-- 4-stud voxels round the carved ground up through the slab: clear the air over every road
					terrain:FillBlock(
						CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, CLEAR / 2 - 4, 0),
						-- as wide as the road art (pavement 5 + verge 6 a side), or voxels poke through the verge
						Vector3.new(r.w + 22, CLEAR, len + 2),
						Enum.Material.Air
					)
					-- distant terrain is drawn coarser and rounds up through a road laid 1 stud over it, so roads
					-- seemed to end in the grass ahead: clear deep under the tarmac (not under bridges or water)
					local mid = (a + b) / 2 - origin
					local m = M[cellAt(mid.X, mid.Z)]
					if m ~= 6 and m ~= 7 and mid.Y - height(mid.X, mid.Z) < 6 then
						terrain:FillBlock(
							CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, CLEAR / 2 - 16, 0),
							Vector3.new(r.w, CLEAR, len + 2),
							Enum.Material.Air
						)
					end
				end
			end
			if i > 1 and i < count then
				-- the gap on the outside of a bend: a flat triangle between the two slab ends, whose corners sit
				-- at exactly the joint height (a disc here stood proud of sloping slabs and stopped climbs)
				local d1 = (a - (origin + Vector3.new(p[i * 3 - 5], 0, p[i * 3 - 3]))) * Vector3.new(1, 0, 1)
				local d2 = ((origin + Vector3.new(p[i * 3 + 1], 0, p[i * 3 + 3])) - a) * Vector3.new(1, 0, 1)
				if d1.Magnitude > 0.1 and d2.Magnitude > 0.1 then
					local r1 = Vector3.new(-d1.Z, 0, d1.X).Unit
					local r2 = Vector3.new(-d2.Z, 0, d2.X).Unit
					local side = if r1:Dot(d2) < 0 then 1 else -1
					local low = a - Vector3.new(0, THICK / 2, 0)
					triangle(low, low + r1 * side * r.w / 2, low + r2 * side * r.w / 2, THICK, look[1], model, look[2])
				end
			end
			-- piers under bridges, every few points where the ground drops away
			local ground = height(p[i * 3 - 2], p[i * 3])
			if i % 3 == 0 and p[i * 3 - 1] - ground > 8 and r.w >= 24 and not inGap(r.n, a) then
				local drop = p[i * 3 - 1] - THICK - ground + 4
				part("Pier", Vector3.new(6, drop, 6), CFrame.new(a.X, a.Y - THICK - drop / 2, a.Z), "8c8c8c", model).Material =
					Enum.Material.Concrete
			end
		end
		model.Parent = roads
	end
	task.wait()

	-- the drawbridge's moving parts, closed. Drawbridge.client swings every child Model with a Hinge attribute about
	-- its hinge's X axis on the server clock: Leaf and Arm by the bridge's angle, Boom by the barrier's
	local bridge = Instance.new("Model")
	bridge.Name = "Drawbridge"
	bridge.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local mid = origin + (gap.a + gap.b) / 2
	for i, endAt in { gap.a, gap.b } do
		local hinge = origin + endAt
		local toMid = ((mid - hinge) * Vector3.new(1, 0, 1)).Unit
		local across = Vector3.new(-toMid.Z, 0, toMid.X)
		local cf = CFrame.lookAt(hinge, mid)
		local len = (mid - hinge).Magnitude
		local leaf = Instance.new("Model")
		leaf.Name = "Leaf" .. i
		leaf:SetAttribute("Hinge", cf)
		local deck = part("Deck", Vector3.new(gap.w, 2.5, len), cf * CFrame.new(0, -1.65, -len / 2), "b4b0a8", leaf)
		deck.Material = Enum.Material.Concrete
		part("Asphalt", Vector3.new(gap.w - 4, 0.4, len), cf * CFrame.new(0, -0.2, -len / 2), "45484d", leaf).Material =
			Enum.Material.Asphalt
		for d = 4, len - 4, 9 do -- the centre line's dashes
			part("Dash", Vector3.new(0.6, 0.05, 4.5), cf * CFrame.new(0, 0.02, -d - 2.25), "f2f2f2", leaf).CanCollide =
				false
		end
		part("Stripe", Vector3.new(gap.w - 4, 0.06, 1.2), cf * CFrame.new(0, 0.03, -len + 0.7), "f2c40f", leaf).CanCollide =
			false
		for _, side in { 1, -1 } do
			local x = side * (gap.w / 2 + 0.4)
			part("Girder", Vector3.new(0.6, 6, len), cf * CFrame.new(x, -1, -len / 2), "c8322d", leaf)
			part("Cap", Vector3.new(1.2, 0.6, len), cf * CFrame.new(x, 2.2, -len / 2), "f2f2f2", leaf).CanCollide =
				false
			local foot = Instance.new("Attachment")
			foot.Name = "Foot" .. side
			foot.Position = deck.CFrame:PointToObjectSpace((cf * CFrame.new(x, 1, -15)).Position)
			foot.Parent = deck
		end
		leaf.PrimaryPart = deck
		leaf.Parent = bridge
		-- balance arms on the towers' pivot blocks (art/map/landmarks/harbour.py): 34.8 over the deck, beside it
		for _, side in { 1, -1 } do
			local pivot = hinge + across * side * (gap.w / 2 + 4.5) + Vector3.new(0, 34.8, 0)
			local acf = CFrame.lookAt(pivot, pivot + toMid)
			local arm = Instance.new("Model")
			arm.Name = "Arm" .. i .. (if side > 0 then "R" else "L")
			arm:SetAttribute("Hinge", acf)
			local beam = part("Beam", Vector3.new(2.2, 2.6, 30), acf * CFrame.new(0, 1.8, -1), "c8322d", arm)
			beam.CanCollide = false
			part("Weight", Vector3.new(7, 7, 6), acf * CFrame.new(0, -3.2, 12), "3a3a40", arm).CanCollide = false
			for _, y in { -5.2, -1.2 } do
				part("Band", Vector3.new(7.3, 1, 6.3), acf * CFrame.new(0, y, 12), "f2c40f", arm).CanCollide = false
			end
			local top = Instance.new("Attachment")
			top.Name = "Top"
			top.Position = beam.CFrame:PointToObjectSpace((acf * CFrame.new(0, 0.6, -15)).Position)
			top.Parent = beam
			local chain = Instance.new("RopeConstraint") -- drawn between the moving parts; anchored, so no pull
			chain.Attachment0, chain.Attachment1 = top, deck:FindFirstChild("Foot" .. side) :: Attachment
			chain.Length = (top.WorldPosition - chain.Attachment1.WorldPosition).Magnitude
			chain.Visible, chain.Thickness, chain.Color = true, 0.5, BrickColor.new("Black")
			chain.Parent = beam
			arm.PrimaryPart = beam
			arm.Parent = bridge
		end
		-- a barrier 12 back from the gap on the approach side, and a flashing lamp on its post
		local postAt = hinge - toMid * 12 - across * (gap.w / 2 - 1)
		part("Post", Vector3.new(1.2, 5, 1.2), CFrame.new(postAt + Vector3.new(0, 2.5, 0)), "f2f2f2", bridge)
		local lamp =
			part("Lamp", Vector3.new(1.6, 1.6, 1.6), CFrame.new(postAt + Vector3.new(0, 5.8, 0)), "5a1010", bridge)
		lamp.CanCollide = false
		CollectionService:AddTag(lamp, "DrawbridgeLamp")
		local bcf = CFrame.lookAt(postAt + Vector3.new(0, 4.2, 0), postAt + Vector3.new(0, 4.2, 0) + across)
		local boom = Instance.new("Model")
		boom.Name = "Boom" .. i
		boom:SetAttribute("Hinge", bcf)
		local bl = gap.w - 6
		local pole = part("Pole", Vector3.new(0.8, 0.8, bl), bcf * CFrame.new(0, 0, -bl / 2), "f2f2f2", boom)
		pole.CanCollide = false
		for d = 2, bl - 2, 6 do
			part("Band", Vector3.new(0.9, 0.9, 3), bcf * CFrame.new(0, 0, -d - 1.5), "d42a2a", boom).CanCollide = false
		end
		boom.PrimaryPart = pole
		boom:PivotTo(bcf * CFrame.Angles(math.pi / 2, 0, 0) * bcf:ToObjectSpace(pole.CFrame)) -- up: the road is open
		boom:SetAttribute("Rest", math.pi / 2)
		boom.Parent = bridge
	end
	bridge.Parent = world

	-- road art (art/map/world_roads.py, File > Import 3D of art/export/world_roads.fbx): the meshes are the look,
	-- the slabs above stay as invisible collision
	local cityAssets = game:GetService("ServerStorage"):FindFirstChild("CityAssets")
	local palette = cityAssets and cityAssets:FindFirstChildWhichIsA("SurfaceAppearance", true)
	-- places an imported art pack (meshes named as in its centres module); returns how many were placed
	local function placeMeshes(source: Instance?, centres: { [string]: Vector3 }, parent: Instance): number
		if not source then
			return 0
		end
		local placed = 0
		for _, m in source:GetDescendants() do
			local at = centres[m.Name]
			if m:IsA("MeshPart") and at then
				local copy = m:Clone()
				-- Studio turns every imported FBX 180 degrees about Y (see AssetImporter)
				copy.CFrame = CFrame.new(origin + at) * CFrame.Angles(0, math.pi, 0)
				-- queryable so Traffic.client can sit cars on the visible surface (not the collision slabs)
				copy.Anchored, copy.CanCollide, copy.CanQuery, copy.CanTouch = true, false, true, false
				-- the default hull fills a pavement ring's hole: rays hit 0.5 over the junction inside it. Only the
				-- command bar may set this (it errors in Play); set it on ServerStorage.WorldRoads after each import
				pcall(function()
					copy.CollisionFidelity = Enum.CollisionFidelity.PreciseConvexDecomposition
				end)
				if palette and not copy:FindFirstChildOfClass("SurfaceAppearance") then
					palette:Clone().Parent = copy
				end
				copy.Parent = parent
				placed += 1
			end
		end
		return placed
	end
	local roadArt = Instance.new("Folder")
	roadArt.Name = "Art"
	roadArt.Parent = roads
	local roadCount = placeMeshes(
		game:GetService("ServerStorage"):FindFirstChild("WorldRoads") or workspace:FindFirstChild("world_roads"),
		require(folder:FindFirstChild("RoadMeshes") :: ModuleScript) :: { [string]: Vector3 },
		roadArt
	)
	-- the slabs only cover the asphalt ("a" meshes; "d" is paint): the pavements, verges and barriers are solid
	-- themselves, or people sink 2-4 studs to the ground below and fall through bridge pavements
	for _, m in roadArt:GetChildren() do
		(m :: BasePart).CanCollide = m.Name:match("_([ad])$") == nil
	end
	if roadCount > 0 then
		for _, d in roads:GetDescendants() do
			if d:IsA("BasePart") and not d:IsA("MeshPart") then
				d.Transparency = 1
			end
		end
	end
	print(`World roads: {roadCount} road meshes placed, palette {palette ~= nil}`)
	-- the corridors above only clear each road's centreline strip: clear the junction corners and pavement rings
	-- too, down to a stud under the junction surface, so the ground can't show through the junction mesh
	local junctionClear = folder:FindFirstChild("JunctionClear")
	if junctionClear then
		local rows = require(junctionClear :: ModuleScript) :: { number }
		for i = 1, #rows, 4 do
			local x0, x1, z, y = rows[i], rows[i + 1], rows[i + 2], rows[i + 3]
			terrain:FillBlock(
				-- from 4 below like the roads: a full voxel renders ~2 studs above its cell and poked grass over the edges
				CFrame.new(origin + Vector3.new((x0 + x1) / 2, y - 4 + CLEAR / 2, z)),
				Vector3.new(x1 - x0, CLEAR, 4),
				Enum.Material.Air
			)
		end
	end

	-- buildings: oriented blocks from the four plan corners, door pads for delivery spots
	local blocks = Instance.new("Folder")
	blocks.Name = "Buildings"
	blocks.Parent = world
	for idx, b in plan.buildings do
		local c = b.c
		local p0 = Vector3.new(c[1], 0, c[2])
		local ax, bz = Vector3.new(c[3], 0, c[4]) - p0, Vector3.new(c[7], 0, c[8]) - p0
		local mid = (p0 + Vector3.new(c[5], 0, c[6])) / 2
		local pos = origin + Vector3.new(mid.X, b.y + b.h / 2, mid.Z)
		local block = part(
			b.s,
			Vector3.new(ax.Magnitude, b.h, bz.Magnitude),
			CFrame.fromMatrix(pos, ax.Unit, Vector3.yAxis),
			b.col,
			blocks
		)
		block:SetAttribute("Floors", b.f)
		if b.door then
			local d = b.door
			local pad = part(
				"Door",
				Vector3.new(5, 0.4, 5),
				CFrame.new(origin + Vector3.new(d[1], d[2] + 0.2, d[3])),
				"ff8a1f",
				blocks
			)
			pad.Material = Enum.Material.Neon
			terrain:FillBlock(pad.CFrame + Vector3.new(0, 3, 0), Vector3.new(7, 8, 7), Enum.Material.Air)
			pad.CanCollide = false
			pad:SetAttribute("Sheet", b.s)
		end
		if idx % 200 == 0 then
			task.wait()
		end
	end

	-- district building art (art/map/world_buildings.py): the greybox blocks of a district with art stay as collision
	-- district building art (art/map/world_buildings.py): <Title>Meshes here, the imported meshes in ServerStorage as
	-- World<Title> (old_town -> OldTown, as the Python names them); a district not imported yet stays greybox
	for _, district in DISTRICTS do
		local title = string.gsub(district, "(%a)(%w*)_?", function(a: string, rest: string)
			return a:upper() .. rest
		end)
		local mod = folder:FindFirstChild(title .. "Meshes")
		local src = game:GetService("ServerStorage"):FindFirstChild("World" .. title)
		local n = if mod and src
			then placeMeshes(src, require(mod :: ModuleScript) :: { [string]: Vector3 }, blocks)
			else 0
		if n > 0 then
			for _, d in blocks:GetChildren() do
				if d.Name == district and d:IsA("BasePart") and not d:IsA("MeshPart") then
					d.Transparency = 1
				end
			end
		end
		print(`World {district}: {n} building meshes placed`)
	end

	-- street furniture from the city kit (ServerStorage.CityAssets), placed like MapBuilder places the old city's
	local street = Instance.new("Folder")
	street.Name = "Street"
	street.Parent = world
	local kit = cityAssets
	local function placeProps(set, parent: Instance, label: string)
		local placedProps, missingProps = 0, {}
		for i, pr in set.props do
			local template = kit and kit:FindFirstChild(pr.a)
			if not (template and template:IsA("Model")) then
				missingProps[pr.a] = true
				continue
			end
			local model = template:Clone()
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") then
					d.Anchored = true
				end
			end
			local s = pr.s or 1
			if s ~= 1 then
				model:ScaleTo(model:GetScale() * s)
			end
			local c = set.centres[pr.a]
			local target = CFrame.new(origin + Vector3.new(pr.p[1], pr.p[2], pr.p[3]))
				* CFrame.Angles(0, math.rad(pr.r), 0)
			-- the model's bounding box lands where the kit puts the asset, whatever pivot the importer gave it
			if string.sub(pr.a, 1, 8) == "Traffic_" then
				paintCar(model, i)
			end
			model:PivotTo(
				(target * CFrame.new(c[1] * s, c[2] * s, c[3] * s))
					* model:GetBoundingBox():Inverse()
					* model:GetPivot()
			)
			model.Parent = parent
			placedProps += 1
			if i % 300 == 0 then
				task.wait()
			end
		end
		local missingNames = {}
		for name in missingProps do
			table.insert(missingNames, name)
		end
		print(`World {label}: {placedProps} props placed; missing from CityAssets: {table.concat(missingNames, ", ")}`)
	end
	placeProps(streets, street, "street")
	-- the open land's pines, copses, rocks and huts (art/map/world_scenery.py)
	local scenery = Instance.new("Folder")
	scenery.Name = "Scenery"
	scenery.Parent = world
	local sceneryData = require((folder:FindFirstChild("Scenery") :: ModuleScript):Clone())
	-- a raised road (world_export.LIFTS) is carved in after the scenery was placed: nothing in its corridor
	local function nearLift(x: number, z: number, pad: number): boolean
		for _, r in plan.roads do
			if r.lift then
				local p = r.p
				for i = 1, #p // 3 - 1 do
					local ax, az, bx, bz = p[i * 3 - 2], p[i * 3], p[i * 3 + 1], p[i * 3 + 3]
					local dx, dz = bx - ax, bz - az
					local t = math.clamp(((x - ax) * dx + (z - az) * dz) / math.max(dx * dx + dz * dz, 1e-6), 0, 1)
					local ex, ez = x - (ax + dx * t), z - (az + dz * t)
					if ex * ex + ez * ez < (r.w / 2 + pad) ^ 2 then
						return true
					end
				end
			end
		end
		return false
	end
	local keptProps, keptSites = {}, {}
	for _, pr in sceneryData.props do
		if not nearLift(pr.p[1], pr.p[3], 30) then
			table.insert(keptProps, pr)
		end
	end
	for _, st in sceneryData.sites or {} do
		if not (nearLift(st.at[1], st.at[2], 45) or nearLift(st.door[1], st.door[3], 45)) then
			table.insert(keptSites, st)
		end
	end
	print(
		`World scenery: {#sceneryData.props - #keptProps} props and {#(sceneryData.sites or {}) - #keptSites} sites cleared off the raised roads`
	)
	sceneryData.props, sceneryData.sites = keptProps, keptSites
	placeProps(sceneryData, scenery, "scenery")
	-- jumps on the quiet roads (art/map/world_secrets.py): the first is the new player's first ramp
	local rampProps = {}
	for _, r in require(game:GetService("ReplicatedStorage").Shared.WorldSecrets:Clone()).ramps do
		table.insert(
			rampProps,
			{ a = "Ramp", p = { r[1], r[2], r[3] }, r = math.deg(math.atan2(-r[4], -r[5])), s = r[6] }
		)
	end
	placeProps({ props = rampProps, centres = { Ramp = { 0, 3.593, 0 } } }, street, "jumps")
	-- rural businesses and farms (world_scenery.rural_sites): a gravel drive, a yard and a lettered sign at the road;
	-- their doors become Countryside addresses below
	local sites = Instance.new("Folder")
	sites.Name = "Sites"
	sites.Parent = world
	local function gravel(name: string, cf: CFrame, width: number, length: number, model: Model)
		-- top at cf; deep, and the ground cleared 5 under it: distant terrain is drawn up to ~2 studs proud of its
		-- cells and swallowed thin slabs like it swallowed the roads
		part(name, Vector3.new(width, 6, length), cf * CFrame.new(0, -3, 0), "b9a98a", model)
		-- bank the ground up to just under the edges, so on uneven land the slab isn't a ramp with bare sides
		local at = cf.Position - origin
		local ground = MATERIALS[M[cellAt(at.X, at.Z)]] or Enum.Material.Grass
		-- 3 short of each end: none spills onto the road; 20 deep, so a mountain stop's shelf is banked, not floating
		terrain:FillBlock(cf * CFrame.new(0, -10.8, 0), Vector3.new(width + 8, 20, math.max(length - 6, 1)), ground)
		terrain:FillBlock(cf * CFrame.new(0, 1.5, 0), Vector3.new(width, 13, length), Enum.Material.Air)
		-- and a cutting 6 wider each side from just over the top: on a hillside the 4-stud voxels round the bank back up
		-- into whatever stands at the edge (a mountain stop's warehouse had the hill over its doors)
		if name == "Yard" then
			terrain:FillBlock(cf * CFrame.new(0, 16, 0), Vector3.new(width + 12, 30, length), Enum.Material.Air)
		end
	end
	for _, st in sceneryData.sites or {} do
		local model = Instance.new("Model")
		model.Name = st.n
		local d = st.drive
		for k = 2, #d - 5, 3 do
			local a = origin + Vector3.new(d[k], d[k + 1], d[k + 2])
			local b = origin + Vector3.new(d[k + 3], d[k + 4], d[k + 5])
			gravel("Drive", CFrame.lookAt((a + b) / 2, b), d[1], (b - a).Magnitude + 1, model)
		end
		if st.yard then
			local y = st.yard
			local cf = CFrame.new(origin + Vector3.new(y[1], y[2], y[3])) * CFrame.Angles(0, math.rad(y[4]), 0)
			gravel("Yard", cf, y[5], y[6], model)
		end
		local sg = st.sign
		local base = origin + Vector3.new(sg[1], sg[2], sg[3])
		local cf = CFrame.lookAt(base, base + Vector3.new(sg[4], 0, sg[5])) -- the lettered face looks at the road
		for _, x in { -5.6, 5.6 } do
			part("Post", Vector3.new(0.6, 8, 0.6), cf * CFrame.new(x, 3.5, 0.6), "6b4a2b", model) -- behind the lettering
		end
		local board = part("Sign", Vector3.new(13, 3.6, 0.5), cf * CFrame.new(0, 6, 0), sg[6], model)
		board.CanCollide = false
		for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
			local gui = Instance.new("SurfaceGui")
			gui.Face = face
			gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			gui.PixelsPerStud = 30
			gui.LightInfluence = 0.4
			gui.MaxDistance = 400
			local text = Instance.new("TextLabel")
			text.Size = UDim2.fromScale(0.94, 0.9)
			text.Position = UDim2.fromScale(0.03, 0.05)
			text.BackgroundTransparency = 1
			text.Font = Enum.Font.FredokaOne
			text.TextScaled = true
			text.Text = st.n
			text.TextColor3 = Color3.new(1, 1, 1)
			text.Parent = gui
			gui.Parent = board
		end
		model.Parent = sites
	end

	-- plazas, parks and yards: flat polygons as wedge fans
	local plazas = Instance.new("Folder")
	plazas.Name = "Plazas"
	plazas.Parent = world
	local hubNames = {}
	for _, h in plan.hubs do
		hubNames[h.n] = true
	end
	for _, q in plan.plazas do
		if hubNames[q.n] then
			continue -- the hub's set piece (landmarks/hubs.py) builds its whole block
		end
		local model = Instance.new("Model")
		model.Name = q.n
		local pts = {}
		for i = 1, #q.p // 2 do
			pts[i] = origin + Vector3.new(q.p[i * 2 - 1], q.y - 2, q.p[i * 2])
		end
		for i = 2, #pts - 1 do
			triangle(pts[1], pts[i], pts[i + 1], 4, q.col, model)
		end
		model.Parent = plazas
	end

	local marks = Instance.new("Folder")
	marks.Name = "Landmarks"
	marks.Parent = world
	for _, l in plan.landmarks do
		local spec = LANDMARK[l.k] or { 10, true }
		local tall, size = spec[1], math.max(l.r * 2, 8)
		local at = origin + Vector3.new(l.p[1], l.p[2] + tall / 2, l.p[3])
		local m = part(l.n, Vector3.new(size, tall, size), CFrame.new(at), "c8a0dc", marks)
		m.CanCollide = spec[2]
		m.Transparency = if spec[2] then 0 else 0.5
		if l.k == "spiral" or l.k == "helipad" then
			m.Shape = Enum.PartType.Cylinder
			m.Size = Vector3.new(tall, size, size)
			m.CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.pi / 2)
		end
		m:SetAttribute("Kind", l.k)
	end
	-- set pieces (art/map/world_landmarks.py): meshes, invisible collision boxes, and the blocks they replace hidden
	local blockers: { BasePart } = {} -- every set piece's collision boxes
	local peakBlockers: { BasePart } = {} -- the mountain and airfield pieces' (they stand among the scenery)
	local pieceDoors = {} -- set pieces' doors (landmarks/peaks.py): Mountain addresses, made with the others below
	for _, district in DISTRICTS do
		local title = string.gsub(district, "(%a)(%w*)_?", function(a: string, rest: string)
			return a:upper() .. rest
		end)
		local mod = folder:FindFirstChild(title .. "Landmarks")
		local src = game:GetService("ServerStorage"):FindFirstChild("World" .. title .. "Landmarks")
		if not (mod and src) then
			continue
		end
		local set = require(mod :: ModuleScript) :: any
		local pieces = Instance.new("Folder")
		pieces.Name = title .. "SetPieces"
		pieces.Parent = marks
		local n = placeMeshes(src, set.meshes, pieces)
		for _, b in set.boxes do
			local at = origin + Vector3.new(b[1], b[2], b[3])
			local hit = part(
				"Collision",
				Vector3.new(b[4], b[5], b[6]),
				CFrame.lookAt(at, at + Vector3.new(b[7], b[8], b[9])),
				"ffffff",
				pieces
			)
			hit.Transparency = 1
			table.insert(blockers, hit)
			if district == "peaks" or district == "airfield" or district == "attractions" then
				table.insert(peakBlockers, hit)
			end
		end
		local hidden = {}
		for _, name in set.replaces do
			hidden[name] = true
		end
		for _, m in marks:GetChildren() do
			if m:IsA("BasePart") and hidden[m.Name] then
				m.Transparency, m.CanCollide = 1, false
			end
		end
		-- tuning-garage bays (Wobble Works, art/map/landmarks/hubs.py): Main.server gives each tagged spot a prompt
		for _, s in set.signs or {} do -- lettering on set pieces' sign faces (landmarks/hubs.py)
			local at = origin + Vector3.new(s[1], s[2], s[3])
			local face = part(
				"Sign",
				Vector3.new(s[6], s[7], 0.2),
				CFrame.lookAt(at, at + Vector3.new(s[4], 0, s[5])),
				"ffffff",
				pieces
			)
			face.Transparency, face.CanCollide, face.CanQuery, face.CanTouch = 1, false, false, false
			local gui = Instance.new("SurfaceGui")
			gui.Face = Enum.NormalId.Front
			gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			gui.PixelsPerStud = 30
			gui.LightInfluence = 0.4
			gui.MaxDistance = 600
			local text = Instance.new("TextLabel")
			text.Size = UDim2.fromScale(0.96, 1) -- Fredoka's capitals are ~70% of the line: fill the board
			text.Position = UDim2.fromScale(0.02, 0)
			local cap = Instance.new("UITextSizeConstraint")
			cap.MaxTextSize = 400 -- TextScaled stops at 100 px otherwise
			cap.Parent = text
			text.BackgroundTransparency = 1
			text.Font = Enum.Font.FredokaOne
			text.TextScaled = true
			text.Text = s[8]
			text.TextColor3 = Color3.fromHex(s[9])
			text.Parent = gui
			gui.Parent = face
		end
		local traffic = game:GetService("ReplicatedStorage"):FindFirstChild("TrafficAssets")
		for i, v in set.parked or {} do -- parked cars in set pieces' car parks, sat like Traffic.client sits them
			local template = traffic and traffic:FindFirstChild(v[6])
			if not (template and template:IsA("Model")) then
				continue
			end
			local model = template:Clone()
			paintCar(model, i)
			local box, size = model:GetBoundingBox()
			local base = box * CFrame.new(0, -size.Y / 2, 0)
			local at = origin + Vector3.new(v[1], v[2], v[3])
			model:PivotTo(CFrame.lookAt(at, at + Vector3.new(v[4], 0, v[5])) * base:ToObjectSpace(model:GetPivot()))
			model.Parent = pieces
		end
		for _, d in set.doors or {} do
			table.insert(pieceDoors, d)
		end
		for _, s in set.spins or {} do -- parts Spinners.client turns: {mesh, hub x, y, z, axis x, z, degrees a second}
			local p = pieces:FindFirstChild(s[1], true)
			if p then
				p:SetAttribute("Hub", origin + Vector3.new(s[2], s[3], s[4]))
				p:SetAttribute("Axis", Vector3.new(s[5], 0, s[6]))
				p:SetAttribute("Speed", s[7])
				CollectionService:AddTag(p, "Spinner")
			end
		end
		for _, c in set.fill or {} do -- ground banked up under paving (the airfield), in the ground's own material
			local at = origin + Vector3.new(c[1], c[2], c[3])
			workspace.Terrain:FillBlock(
				CFrame.lookAt(at, at + Vector3.new(c[7], c[8], c[9])),
				Vector3.new(c[4], c[5], c[6]),
				MATERIALS[M[cellAt(c[1], c[3])]] or Enum.Material.Grass
			)
		end
		for _, c in set.carve or {} do -- terrain above hub decks
			local at = origin + Vector3.new(c[1], c[2], c[3])
			workspace.Terrain:FillBlock(
				CFrame.lookAt(at, at + Vector3.new(c[7], c[8], c[9])),
				Vector3.new(c[4], c[5], c[6]),
				Enum.Material.Air
			)
		end
		for _, d in set.drives or {} do -- after the carving: gravel() banks its own ground
			for k = 2, #d - 5, 3 do
				local a = origin + Vector3.new(d[k], d[k + 1], d[k + 2])
				local b = origin + Vector3.new(d[k + 3], d[k + 4], d[k + 5])
				gravel("Drive", CFrame.lookAt((a + b) / 2, b), d[1], (b - a).Magnitude + 1, pieces)
			end
		end
		for _, b in set.bays or {} do
			local at = origin + Vector3.new(b[1], b[2], b[3])
			local spot = part(
				"GarageBaySpot",
				Vector3.new(14, 1, 14),
				CFrame.lookAt(at, at + Vector3.new(b[4], 0, b[5])),
				"ffffff",
				pieces
			)
			spot.Transparency, spot.CanCollide, spot.CanQuery, spot.CanTouch = 1, false, false, false
			CollectionService:AddTag(spot, "GarageBaySpot")
		end
		print(`World {district} set pieces: {n} meshes, {#set.boxes} collision boxes, {#(set.bays or {})} garage bays`)
	end
	-- street props (trees, lamps, benches) standing inside a set piece: the plan's props don't know where set
	-- pieces end up (Wobble Works' forecourt landed on park trees)
	local cleared = 0
	local function inside(at: Vector3, list: { BasePart }?, pad: number?): boolean
		local m = pad or 0
		for _, b in list or blockers do
			local p = b.CFrame:PointToObjectSpace(at)
			local s = b.Size / 2
			local look = b.CFrame.LookVector
			if math.abs(look.Y) > 0.3 then -- stairs: nothing under, over or right beside them (trees grew up through)
				local flat = Vector3.new(look.X, 0, look.Z)
				local d = (at - b.Position) * Vector3.new(1, 0, 1)
				local along = d:Dot(flat.Unit)
				if math.abs(along) < s.Z * flat.Magnitude + 2 and (d - flat.Unit * along).Magnitude < s.X + 2.5 then
					return true
				end
			elseif math.abs(p.X) < s.X + m and math.abs(p.Z) < s.Z + m and p.Y > -s.Y - 2 and p.Y < s.Y + 25 then
				return true
			end
		end
		return false
	end
	for _, model in street:GetChildren() do
		-- any part's footprint inside: a lamp's arm pulls its middle out over the road, so test its base's corners
		local hit = false
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				local h = d.Size / 2
				for _, c in { { 0, 0 }, { 0.8, 0.8 }, { -0.8, 0.8 }, { 0.8, -0.8 }, { -0.8, -0.8 } } do
					if inside((d.CFrame * CFrame.new(h.X * c[1], -h.Y, h.Z * c[2])).Position) then
						hit = true
						break
					end
				end
			end
			if hit then
				break
			end
		end
		if hit then
			model:Destroy()
			cleared += 1
		end
	end
	for _, d in marks:GetDescendants() do -- nor hedges across a set piece's drive
		if d.Name == "Drive" and d:IsA("BasePart") then
			table.insert(peakBlockers, d)
		end
	end
	print(`World set pieces: {cleared} street props cleared from inside them`)
	local trees = 0
	for _, model in scenery:GetChildren() do -- scenery inside the mountain set pieces (a pine grew on the dam's crest)
		if inside((model:GetBoundingBox()).Position, peakBlockers, 8) then
			model:Destroy()
			trees += 1
		end
	end
	print(`World set pieces: {trees} scenery props cleared from the mountain and airfield set pieces`)
	for _, h in plan.hubs do
		local m = part(
			h.n,
			Vector3.new(1, 60, 60),
			CFrame.new(origin + Vector3.new(h.p[1], h.p[2] - 2.5, h.p[3])) * CFrame.Angles(0, 0, math.pi / 2),
			"35d07f",
			marks
		)
		m.Shape = Enum.PartType.Cylinder
		m.Material = Enum.Material.Neon
		m.CanCollide = false
		m.Transparency = 1 -- a marker only: the hub's plaza is a set piece now
		m:SetAttribute("Hub", true)
		label(h.n, m, 30)
	end

	-- delivery addresses at the door pads and a spawn at the Hubtown garage, read by Services/World like the old
	-- city's (Config.Districts names: doors near a hub count as the Hub district, open from level 1)
	local addresses = Instance.new("Folder")
	addresses.Name = "Addresses"
	addresses.Parent = world
	local hubAt = {}
	for _, h in plan.hubs do
		table.insert(hubAt, origin + Vector3.new(h.p[1], 0, h.p[3]))
	end
	for k, pad in blocks:GetChildren() do
		if pad.Name ~= "Door" or not pad:IsA("BasePart") then
			continue
		end
		local sheet = pad:GetAttribute("Sheet") :: string
		local district = SHEET_DISTRICT[sheet] or "Suburbs"
		for _, h in hubAt do
			if (Vector3.new(pad.Position.X, 0, pad.Position.Z) - h).Magnitude < 400 then
				district = "Hub"
			end
		end
		local a = part("Address" .. k, Vector3.new(4, 1, 4), pad.CFrame + Vector3.new(0, 0.5, 0), "00ff00", addresses)
		a.Transparency, a.CanCollide, a.CanQuery, a.CanTouch = 1, false, false, false
		a:SetAttribute("District", district)
		a:SetAttribute("Building", SHEET_BUILDING[sheet] or "House")
	end
	for k, st in sceneryData.sites or {} do -- the rural businesses and farms: one district, opened by level
		local d = st.door
		local pad = part(
			"Door",
			Vector3.new(5, 0.4, 5),
			CFrame.new(origin + Vector3.new(d[1], d[2] + 0.2, d[3])),
			"ff8a1f",
			sites
		)
		pad.Material = Enum.Material.Neon
		pad.CanCollide = false
		local a = part("Site" .. k, Vector3.new(4, 1, 4), pad.CFrame + Vector3.new(0, 0.5, 0), "00ff00", addresses)
		a.Transparency, a.CanCollide, a.CanQuery, a.CanTouch = 1, false, false, false
		a:SetAttribute("District", st.d or "Countryside") -- mountain stops: "Mountain"
		a:SetAttribute("Building", st.n)
	end
	for k, d in pieceDoors do -- the mountain set pieces' doors
		local pad = part(
			"Door",
			Vector3.new(5, 0.4, 5),
			CFrame.new(origin + Vector3.new(d[1], d[2] + 0.2, d[3])),
			"ff8a1f",
			marks
		)
		pad.Material = Enum.Material.Neon
		pad.CanCollide = false
		local a = part("Piece" .. k, Vector3.new(4, 1, 4), pad.CFrame + Vector3.new(0, 0.5, 0), "00ff00", addresses)
		a.Transparency, a.CanCollide, a.CanQuery, a.CanTouch = 1, false, false, false
		a:SetAttribute("District", d[5] or "Mountain") -- the airfield's: "Countryside"
		a:SetAttribute("Building", d[4])
	end
	-- boat docks (vault: Riding): a water body is 4-connected water cells (sea 6, river and lake 7). An address within
	-- DOCK_REACH of a body big enough to sail gets a dock, open water DOCK_CLEAR from any shore, and a wooden jetty
	-- out towards it; addresses near one dock share it. Services/World reads Dock and Body, and the WaterBodies map.
	local DOCK_REACH, DOCK_CLEAR, SAIL_CELLS = 110, 12, 1500
	local body, sizes, nBodies = table.create(n * n, 0), {}, 0
	for start = 1, n * n do
		if body[start] == 0 and (M[start] == 6 or M[start] == 7) then
			nBodies += 1
			local stack, count = { start }, 0
			body[start] = nBodies
			while #stack > 0 do
				local c = table.remove(stack)
				count += 1
				local i = (c - 1) % n
				for _, d in { if i > 0 then -1 else 0, if i < n - 1 then 1 else 0, -n, n } do
					local e = c + d
					if d ~= 0 and e >= 1 and e <= n * n and body[e] == 0 and (M[e] == 6 or M[e] == 7) then
						body[e] = nBodies
						table.insert(stack, e)
					end
				end
			end
			sizes[nBodies] = count
		end
	end
	local sail, bodyOf = {}, {} -- the bodies big enough to sail, numbered 1.. in the map below
	for b, count in sizes do
		if count >= SAIL_CELLS and #sail < #ALPHA then
			table.insert(sail, b)
			bodyOf[b] = #sail
		end
	end
	local r = math.ceil(DOCK_CLEAR / cell)
	local function clear(i: number, j: number, b: number): boolean
		for dj = -r, r do
			for di = -r, r do
				local ii, jj = i + di, j + dj
				if ii < 0 or jj < 0 or ii >= n or jj >= n or body[jj * n + ii + 1] ~= b then
					return false
				end
			end
		end
		return true
	end
	local function surface(c: number): number
		return if M[c] == 6 then 0 else H[c] + 8
	end
	local jetties = Instance.new("Folder")
	jetties.Name = "Jetties"
	jetties.Parent = world
	local docksMade, nDocks = {}, 0
	for _, a in addresses:GetChildren() do
		local at = a.Position - origin
		local ai, aj = math.round(at.X / cell), math.round(at.Z / cell)
		local reach = math.ceil(DOCK_REACH / cell)
		local best, bestD = nil, math.huge
		for dj = -reach, reach do
			for di = -reach, reach do
				local i, j = ai + di, aj + dj
				local d = math.sqrt(di * di + dj * dj) * cell
				if d < bestD and i >= 0 and j >= 0 and i < n and j < n then
					local b = body[j * n + i + 1]
					if b ~= 0 and bodyOf[b] and clear(i, j, b) then
						best, bestD = j * n + i + 1, d
					end
				end
			end
		end
		if not best then
			continue
		end
		local bi, bj = (best - 1) % n, (best - 1) // n
		local water = Vector3.new(bi * cell, surface(best), bj * cell)
		local shared
		for _, dk in docksMade do
			if dk.body == body[best] and (dk.at - water).Magnitude < 45 then
				shared = dk
				break
			end
		end
		if not shared then
			-- the jetty: from the last dry cell on the line to the address, out to 8 studs short of the dock
			local toShore = Vector3.new(at.X - water.X, 0, at.Z - water.Z).Unit
			local shore = water
			for s = 0, DOCK_REACH, 4 do
				local p = water + toShore * s
				local c = cellAt(p.X, p.Z)
				if body[c] ~= body[best] then
					shore = p
					break
				end
			end
			local y = water.Y + 1.6
			local from = Vector3.new(shore.X, y, shore.Z) + toShore * 3 -- onto the bank a little
			local to = Vector3.new(water.X, y, water.Z) + toShore * 8
			local length = (to - from).Magnitude
			if length > 4 then
				local jetty = Instance.new("Model")
				jetty.Name = "Jetty"
				local frame = CFrame.lookAt(origin + (from + to) / 2, origin + to)
				local deck = part("Deck", Vector3.new(8, 0.8, length), frame, "9a6a3f", jetty)
				deck.Material = Enum.Material.WoodPlanks
				for z = -length / 2 + 1, length / 2 - 1, 6 do
					for _, x in { -3.6, 3.6 } do
						local post =
							part("Post", Vector3.new(0.9, 7, 0.9), frame * CFrame.new(x, -3, z), "6b4426", jetty)
						post.Material = Enum.Material.Wood
					end
				end
				local tip = frame * CFrame.new(0, 0, -length / 2)
				for _, x in { -3.6, 3.6 } do -- bollards at the boat end
					part("Bollard", Vector3.new(0.8, 1.4, 0.8), tip * CFrame.new(x, 1.1, 0.8), "2b2b33", jetty)
				end
				jetty.PrimaryPart = deck
				jetty.Parent = jetties
			end
			shared = { at = water, body = body[best] }
			table.insert(docksMade, shared)
		end
		a:SetAttribute("Dock", origin + shared.at)
		a:SetAttribute("Body", bodyOf[shared.body])
		nDocks += 1
	end
	-- the sailable bodies on a 4-cell grid, one character each (ALPHA's b-th for body b, "." for none), for
	-- Services/World.bodyAt
	local rows = {}
	for j = 0, n - 1, 4 do
		local row = table.create(math.ceil(n / 4))
		for i = 0, n - 1, 4 do
			local b = bodyOf[body[j * n + i + 1]]
			table.insert(row, if b then string.sub(ALPHA, b, b) else ".")
		end
		table.insert(rows, table.concat(row))
	end
	local map = Instance.new("StringValue")
	map.Name = "WaterBodies"
	map.Value = table.concat(rows, "\n")
	map:SetAttribute("Step", cell * 4)
	map.Parent = world
	print(`World docks: {nDocks} addresses at {#docksMade} jetties, on {#sail} sailable waters of {nBodies}`)

	local hubtown = hubAt[1]
	for _, h in plan.hubs do
		if h.n == "Hubtown Hub" then
			hubtown = origin + Vector3.new(h.p[1], 0, h.p[3])
		end
	end
	local bay, best = nil, math.huge
	for _, b in CollectionService:GetTagged("GarageBaySpot") do
		local d = (Vector3.new(b.Position.X, 0, b.Position.Z) - hubtown).Magnitude
		if b:IsDescendantOf(world) and d < best then
			bay, best = b, d
		end
	end
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "CitySpawn"
	spawn.Anchored, spawn.CanCollide, spawn.CanQuery, spawn.CanTouch = true, false, false, false
	spawn.Transparency = 1
	spawn.Size = Vector3.new(8, 1, 8)
	if bay then -- on the forecourt facing the street, the garage behind you
		local look = bay.CFrame.LookVector * Vector3.new(1, 0, 1)
		local at = bay.Position - look.Unit * 22
		spawn.CFrame = CFrame.lookAt(at, at - look)
	else
		spawn.CFrame = CFrame.new(hubtown + Vector3.new(0, 10, 0))
	end
	spawn.Parent = world
	print(`World addresses: {#addresses:GetChildren()}, spawn {spawn.Position}`)

	local edges = folder.Parent:FindFirstChild("RoadEdges")
	if edges then
		local graph = require(game:GetService("ReplicatedStorage").Shared.WorldGraph) :: any
		local roadEdges = require(edges :: ModuleScript) :: any
		print(
			`World road edges: {roadEdges.fill(world, graph)} columns raised, {roadEdges.trim(world, graph)} spots showing`
		)
	end

	local parts = 0
	for _, d in world:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
		end
	end
	print(`World greybox built: {parts} parts in {math.round(os.clock() - started)} s, origin {origin}`)
	return world
end

return WorldBuilder
