--!strict
-- Files every imported model where the game looks for it, in one go. Run in Studio's command bar
-- (edit mode) after importing the FBX files from art/export/import/ and the 8 map files:
--
--     require(game.ServerStorage.Map.AssetImporter).run({
--         color = "rbxassetid://...", metal = "rbxassetid://...", rough = "rbxassetid://...",
--     })
--
-- (the ids of art/export/palette_color.png, palette_metal.png and palette_rough.png, uploaded once).
-- It finds the imported models anywhere in Workspace, tidies part names (Blender's ".001" suffixes),
-- gives every part the palette SurfaceAppearance (except Paint parts, which take a colour), and moves:
--   pedestrians            -> ReplicatedStorage.PedAssets
--   Traffic_*              -> ReplicatedStorage.TrafficAssets (and a copy in CityAssets for parked cars)
--   Garage_*               -> ReplicatedStorage.GarageAssets (the tuning garage interior)
--   everything else        -> ServerStorage.CityAssets
-- Then it lists anything still missing. Safe to run again: a newer import replaces the old copy.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local AssetList = require(script.Parent.AssetList)

local MAP_FILES = {
	"Terrain_NW",
	"Terrain_NE",
	"Terrain_SW",
	"Terrain_SE",
	"Road_Mountain",
	"Road_Causeway",
	"Road_Roundabout",
	"PowerLines",
}

local Importer = {}

local function folder(parent: Instance, name: string): Instance
	local f = parent:FindFirstChild(name)
	if not f then
		f = Instance.new("Folder")
		f.Name = name
		f.Parent = parent
	end
	return f :: Instance
end

-- Blender gives repeated names a ".001" suffix in one file; the game looks parts up by name.
local function tidyName(name: string): string
	return (string.gsub(name, "%.%d+$", ""))
end

local function dress(model: Model, ids: { color: string, metal: string, rough: string }, seeThrough: boolean)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.Name = tidyName(d.Name)
			d.Anchored = true
			local old = d:FindFirstChildOfClass("SurfaceAppearance")
			if old then
				old:Destroy()
			end
			if d:IsA("MeshPart") and string.sub(d.Name, 1, 5) ~= "Paint" then
				local sa = Instance.new("SurfaceAppearance")
				sa.ColorMap = ids.color
				sa.MetalnessMap = ids.metal
				sa.RoughnessMap = ids.rough
				if seeThrough then
					sa.AlphaMode = Enum.AlphaMode.Transparency -- glass and water in the palette are see-through
				end
				sa.Parent = d
			end
		end
	end
end

function Importer.run(ids: { color: string, metal: string, rough: string })
	assert(
		ids and ids.color and ids.metal and ids.rough,
		"pass the three palette texture ids: { color = ..., metal = ..., rough = ... }"
	)
	local cityAssets = folder(ServerStorage, "CityAssets")
	local pedAssets = folder(ReplicatedStorage, "PedAssets")
	local trafficAssets = folder(ReplicatedStorage, "TrafficAssets")
	local garageAssets = folder(ReplicatedStorage, "GarageAssets")

	local wanted: { [string]: boolean } = {}
	for _, names in AssetList do
		for _, n in names do
			wanted[n] = true
		end
	end
	for _, n in MAP_FILES do
		wanted[n] = true
	end

	-- the 3D importer drops a Model per file into Workspace; the assets are Models inside it (or it, for single files)
	local found: { Model } = {}
	local city = workspace:FindFirstChild("City") -- a built city is full of placed copies: never file those
	for _, d in workspace:GetDescendants() do
		if
			d:IsA("Model")
			and wanted[tidyName(d.Name)]
			and d.Parent ~= nil
			and not (city and d:IsDescendantOf(city))
		then
			table.insert(found, d)
		end
	end

	local moved, placed = 0, {}
	for _, model in found do
		local name = tidyName(model.Name)
		if placed[name] then
			continue -- a model nested inside another match was already handled with its parent
		end
		placed[name] = true
		model.Name = name
		local seeThrough = string.sub(name, 1, 7) == "Parcel_" or name == "Hub_Fountain" or name == "Docks_CargoShip"
		dress(model, ids, seeThrough)
		do
			-- Studio's importer turns every FBX 180° about Y (fronts end up at +Z): turn the geometry back,
			-- keeping the pivot, which MapBuilder and Vehicles align by
			local pivot = model:GetPivot()
			model:PivotTo(pivot * CFrame.Angles(0, math.pi, 0))
			model.WorldPivot = pivot
		end
		local function put(target: Instance, copy: boolean)
			local existing = target:FindFirstChild(name)
			if existing then
				existing:Destroy()
			end
			local m = if copy then model:Clone() else model
			m:PivotTo(CFrame.new())
			m.Parent = target
		end
		if string.sub(name, 1, 4) == "Ped_" then
			put(pedAssets, false)
		elseif string.sub(name, 1, 7) == "Garage_" then
			put(garageAssets, false) -- the tuning garage's interior, built on each client
		elseif string.sub(name, 1, 8) == "Traffic_" then
			put(cityAssets, true) -- parked cars in the city
			put(trafficAssets, false) -- moving traffic on every client
		else
			put(cityAssets, false)
		end
		moved += 1
	end

	-- empty import shells left in Workspace
	for _, child in workspace:GetChildren() do
		if child:IsA("Model") and #child:GetChildren() == 0 then
			child:Destroy()
		end
	end

	local missing = {}
	for n in wanted do
		local home = if string.sub(n, 1, 4) == "Ped_"
			then pedAssets
			elseif string.sub(n, 1, 8) == "Traffic_" then trafficAssets
			elseif string.sub(n, 1, 7) == "Garage_" then garageAssets
			else cityAssets
		if not home:FindFirstChild(n) then
			table.insert(missing, n)
		end
	end
	table.sort(missing)
	print(`AssetImporter: filed {moved} models.`)
	if #missing > 0 then
		warn(`Still missing {#missing}: {table.concat(missing, ", ")}`)
	else
		print(
			"Everything is in. Build the city: require(game.ServerStorage.Map.MapBuilder).build(Vector3.new(3000, 0, 0))"
		)
	end
end

return Importer
