-- Every deliverable: ItemSpec's bases x finishes x colourways, in the same order art/items/spec.py
-- uses, so item ids match the renders and icon sheets. Built once when first required.

local Items = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Items.spec = if script then require(script.Parent.ItemSpec) else nil :: any

export type Item = {
	id: number,
	base: any, -- the ItemSpec base row (pay, fragility, tags, model...)
	finish: any,
	colour: any,
	name: string,
	rarity: string,
	pay: number, -- coins at the typical distance, before bonuses
}

-- Roblox look for each finish on the in-game parcel (the icons show the full rendered finish).
Items.MATERIALS = {
	Plain = "SmoothPlastic",
	Glossy = "Plastic",
	Neon = "Neon",
	Frosted = "Ice",
	Candy = "SmoothPlastic",
	Camo = "Fabric",
	Chrome = "Metal",
	Golden = "Foil",
	Galaxy = "Glass",
	Rainbow = "Neon",
}

local list: { Item } = {}
local byKey: { [string]: Item } = {}

function Items.build()
	table.clear(list)
	table.clear(byKey)
	local spec = Items.spec
	for _, base in spec.bases do
		for _, finish in spec.finishes do
			for _, colour in spec.colourways do
				local words = {}
				if finish.id ~= "Plain" then
					table.insert(words, finish.id)
				end
				if colour.id ~= "Classic" then
					table.insert(words, colour.id)
				end
				table.insert(words, base.name)
				local item: Item = {
					id = #list + 1,
					base = base,
					finish = finish,
					colour = colour,
					name = table.concat(words, " "),
					rarity = spec.rarities[math.min(
						(table.find(spec.rarities, finish.rarity) :: number) + spec.tierBump[base.tier],
						#spec.rarities
					)],
					pay = math.floor(base.pay * finish.pay + 0.5),
				}
				table.insert(list, item)
				byKey[base.id .. "/" .. finish.id .. "/" .. colour.id] = item
			end
		end
	end
	return list
end

function Items.all(): { Item }
	if #list == 0 then
		Items.build()
	end
	return list
end

function Items.get(id: number): Item?
	return Items.all()[id]
end

function Items.find(base: string, finish: string, colour: string): Item?
	Items.all()
	return byKey[base .. "/" .. finish .. "/" .. colour]
end

local function has(t: { string }, v: string): boolean
	return table.find(t, v) ~= nil
end

-- What a vehicle is allowed to carry, beyond fitting in its box: Bulky and Cold need the Van, Heavy
-- and Live need the Cargo Bike or Van, Precious (Legendary and Mythic) the Van or Rocket Scooter. Everything after the
-- Van in the career takes anything.
local ALL = { Bulky = true, Heavy = true, Cold = true, Live = true, Precious = true }
local CARRIES = {
	Moped = {},
	StuntBike = {},
	BoxVan = ALL,
	PickupTruck = ALL,
	DeliveryTruck = ALL,
	Semi = ALL,
	Snowmobile = ALL,
	MonsterTruck = ALL,
	CargoBoat = ALL,
	Hovercraft = ALL,
	CargoHeli = ALL,
	CargoPlane = ALL,
	Scooter = {},
	EBike = {},
	CargoBike = { Heavy = true, Live = true },
	Van = ALL,
	RocketScooter = { Precious = true },
}
Items.CARRIES = CARRIES

function Items.tags(item: Item): { string }
	local tags = table.clone(item.base.tags)
	if item.rarity == "Legendary" or item.rarity == "Mythic" then
		table.insert(tags, "Precious")
	end
	return tags
end

-- nil if it can, else the first tag it can't handle
function Items.blockedBy(item: Item, vehicle: string): string?
	local carries = CARRIES[vehicle] or {}
	for _, tag in Items.tags(item) do
		if not carries[tag] then
			return tag
		end
	end
	return nil
end

Items.has = has
return Items
