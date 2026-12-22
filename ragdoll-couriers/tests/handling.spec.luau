-- Run with: lune run tests/handling.spec.luau
-- Config uses Roblox types: load the real file with Lune's versions of them.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local Handling = require("../src/shared/Handling")
Handling.config = Config

local function near(a, b, what)
	assert(math.abs(a - b) < 1e-6, `{what}: expected {b}, got {a}`)
end

local base = Config.Presets[Config.DefaultPreset]
local t = Handling.tune(Config.DefaultPreset, "Scooter", nil)
near(t.maxSpeed, base.maxSpeed, "stock scooter = preset")
near(t.upright, base.upright, "stock upright")

local fast = Handling.tune(Config.DefaultPreset, "Scooter", { engine = 2 })
near(fast.maxSpeed, base.maxSpeed * 1.1, "engine 2 = +10% speed")
near(fast.accel, base.accel * 1.16, "engine 2 = +16% accel")

local capped = Handling.tune(Config.DefaultPreset, "Scooter", { engine = 99 })
near(capped.maxSpeed, base.maxSpeed * (1 + 0.05 * Config.UpgradeMaxLevel), "levels are capped")

near(Handling.damageTaken("Scooter", nil), 1, "scooter takes it all")
near(Handling.damageTaken("Van", { padding = 2 }), 0.75 * 0.84, "van + padding stack")
near(Handling.damageTaken("Van", { padding = 5 }), 0.75 * 0.6, "max padding")
near(Handling.crashThreshold("Van"), Config.CrashDeltaV * 1.5, "van is harder to fall off")

near(Handling.upgradeCost("engine", 0) :: number, 300, "first engine level")
near(Handling.upgradeCost("engine", 2) :: number, 2700, "third level is 9x")
assert(Handling.upgradeCost("engine", Config.UpgradeMaxLevel) == nil, "maxed out")

for _, name in Config.VehicleOrder do
	assert(Config.Vehicles[name], name .. " missing from Config.Vehicles")
end
-- anti-cheat ceilings: real handling where it exists, the class ceiling otherwise, never below the scooter
local boost = Config.Products.RocketBoost.speed
near(Handling.topSpeed("Scooter", nil), Config.Presets[1].maxSpeed * boost, "scooter: fastest Feel with a boost")
near(Handling.topSpeed("CargoPlane", nil, "air"), Config.ClassTopSpeed.air * boost, "plane: air ceiling")
near(Handling.topSpeed("Mystery", nil), Config.ClassTopSpeed.ground * boost, "unknown: ground ceiling")
local Career = require("../src/shared/Career")
assert(#Career.order == #Config.VehicleOrder, "every career vehicle is in the garage")
for id, v in Career.of do
	assert(table.find(Config.VehicleOrder, id), id .. " missing from VehicleOrder")
	assert(Config.Vehicles[id].price == v.price and Config.Vehicles[id].level == v.level, id .. ": Config and Career disagree")
end
near(Handling.flight("CargoPlane", { engine = 2 }).max, Config.Flight.CargoPlane.max * 1.1, "engine levels speed up a plane")
assert(Handling.flight("Van", nil) == nil, "vans don't fly")
for _, tier in Career.Tiers do
	for _, v in tier.vehicles do
		local top = Handling.topSpeed(v.id, { engine = 5 }, v.class)
		assert(top >= Handling.topSpeed("Scooter", nil), v.id .. " judged slower than a stock scooter")
		assert(v.class == nil or Config.ClassTopSpeed[v.class], v.id .. " has an unknown class")
	end
end
-- the beat-up moped (tier 1 start): slower and easier to tip than the scooter it leads to
local moped, scooter = Handling.tune(Config.DefaultPreset, "Moped"), Handling.tune(Config.DefaultPreset, "Scooter")
assert(moped.maxSpeed < scooter.maxSpeed, "moped must be slower than the scooter")
assert(moped.upright < scooter.upright, "moped must tip more easily than the scooter")
assert(Handling.crashThreshold("Moped") < Handling.crashThreshold("Scooter"), "moped throws you off sooner")
-- the stunt BMX: sharper and quicker than the E-Bike, and survives harder landings
local bmx, ebike = Handling.tune(Config.DefaultPreset, "StuntBike"), Handling.tune(Config.DefaultPreset, "EBike")
assert(bmx.maxSpeed > ebike.maxSpeed, "BMX must be faster than the E-Bike")
assert(Handling.crashThreshold("StuntBike") > Handling.crashThreshold("EBike"), "BMX takes harder landings")
-- the step 5 trucks: heavier and harder to tip than the Van; the Monster Truck takes the hardest hits
local van = Handling.tune(Config.DefaultPreset, "Van")
for _, id in { "BoxVan", "DeliveryTruck", "Semi", "MonsterTruck" } do
	local t = Handling.tune(Config.DefaultPreset, id)
	assert(t.upright > van.upright, id .. " must be harder to tip than the Van")
end
assert(Handling.tune(Config.DefaultPreset, "Semi").maxSpeed > 0, "semi drives")
for _, id in { "Van", "BoxVan", "PickupTruck", "DeliveryTruck", "Semi", "Snowmobile" } do
	assert(Handling.crashThreshold("MonsterTruck") > Handling.crashThreshold(id), "Monster Truck shrugs off more than the " .. id)
end
assert(Handling.tune(Config.DefaultPreset, "Snowmobile").grip < Handling.tune(Config.DefaultPreset, "Scooter").grip, "snowmobile slides")
print("handling ok")
