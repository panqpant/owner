-- Run with: lune run tests/offers.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local function load(path)
	return luau.load(fs.readFile(path), { environment = env })()
end
local Config = load("src/shared/Config.luau")
local Items = require("../src/shared/Items")
Items.spec = require("../src/shared/ItemSpec")
env.CFrame = roblox.CFrame
local Offers = load("src/shared/Offers.luau")
Offers.config, Offers.items = Config, Items
Offers.sizes = load("src/shared/ParcelSpecs.luau")
Offers.vehicles = load("src/shared/VehicleSpecs.luau")
local V = roblox.Vector3.new

-- every modelled object has a size, and something can carry every one of them
for _, base in Items.spec.bases do
	if base.ready then
		assert(Offers.sizes[base.id], base.id .. " has no size (run art/parcel_specs.py)")
		local plain = Items.find(base.id, "Plain", "Classic")
		assert(Offers.needs(plain), base.id .. " fits no vehicle at all")
	end
end

assert(Offers.fits(V(2, 1, 1), V(1, 1, 2)), "rotated fit")
assert(not Offers.fits(V(3, 1, 1), V(2, 2, 2)), "too long")

-- every parcel a vehicle can carry is stowed clear of the walls and floor
for name, spec in Offers.vehicles do
	for id, size in Offers.sizes do
		if Offers.fits(size, spec.boxInner) then
			local at = Offers.stow(size, spec.boxInner, spec.anchors[1] - spec.boxCentre)
			local t, p, b = at:VectorToWorldSpace(size), at.Position, spec.boxInner
			for _, a in { "X", "Y", "Z" } do
				assert(math.abs(p[a]) + math.abs(t[a]) / 2 <= b[a] / 2 + 0.01, `{id} pokes out of the {name}'s box ({a})`)
			end
		end
	end
end

-- who carries what
local function needs(base, finish)
	return Offers.needs(Items.find(base, finish or "Plain", "Classic"))
end
assert(needs("Teddy") == "Moped", "teddy on the moped everyone starts with")
assert(needs("Piano") == "Van", "piano needs the van")
assert(needs("FishTank") == "CargoBike", "fish tank: live, fits the cargo bike")
assert(needs("DragonEgg", "Golden") == "Van", "a golden dragon egg is precious and won't fit the rocket")
assert(needs("Crown", "Golden") == "Van", "the cheapest carrier for a golden crown is the van...")
assert(
	Offers.canCarry(Items.find("Crown", "Golden", "Classic"), "RocketScooter"),
	"...but the rocket scooter takes it too"
)
assert(not Offers.canCarry(Items.find("Crown", "Golden", "Classic"), "Scooter"), "not a plain scooter")

-- level gates
local starter = Offers.eligible(1, 6)
assert(starter.Common and #starter.Common > 0, "commons at level 1")
assert(starter.Rare == nil and starter.Legendary == nil, "no rares before level 3, no legendaries before 10")
for _, list in starter do
	for _, item in list do
		assert(item.base.level <= 1 and item.base.ready, item.name .. " offered too early")
	end
end
assert(Offers.eligible(99, 12).Mythic, "everything eventually")

-- boards: never more than one offer that needs another vehicle, never a repeat
local seed = 1
local function random()
	seed = (seed * 1103515245 + 12345) % 2147483648
	return seed / 2147483648
end
for _ = 1, 2000 do
	for _, vehicle in Config.VehicleOrder do
		local board = Offers.board(20, 6, vehicle, 3, random)
		assert(#board == 3, "a full board")
		local locked, ids = 0, {}
		for _, item in board do
			if not Offers.canCarry(item, vehicle) then
				locked += 1
			end
			assert(not ids[item.id], "repeat on a board")
			ids[item.id] = true
		end
		assert(locked <= Config.MaxLockedOffers, `{locked} locked offers on one board for {vehicle}`)
	end
end
assert(#Offers.board(1, 6, "Scooter", 3, random) == 3, "a new player always gets 3 offers")

-- pay scales with distance, clamped
local tv = Items.find("TV", "Plain", "Classic")
assert(Offers.pay(tv, 500) == 300, "typical distance pays face value")
assert(Offers.pay(tv, 100) == 180, "short runs pay at least 60%")
assert(Offers.pay(tv, 5000) == 600, "long runs pay at most double")
print("offers ok")
