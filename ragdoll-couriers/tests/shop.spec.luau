-- Run with: lune run tests/shop.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local Handling = require("../src/shared/Handling")
Handling.config = Config
local Shop = require("../src/shared/Shop")
Shop.config, Shop.handling = Config, Handling
local Profile = require("../src/server/Services/Profile")

local p = Profile.reconcile({}, Profile.default())
local ok, why = Shop.canBuyVehicle(p, "Scooter")
assert(not ok and why == "Level 2", "level gate first: " .. tostring(why))
p.level = 2
ok, why = Shop.canBuyVehicle(p, "Scooter")
assert(not ok and why == "Need 600", "then coins: " .. tostring(why))
p.coins = 600
assert(Shop.canBuyVehicle(p, "Scooter"), "affordable")
assert(not Shop.canBuyVehicle(p, "Moped"), "already owned")
assert(not Shop.canBuyVehicle(p, "Hoverboard"), "unknown vehicle")

-- licences open tiers, one at a time
p.level, p.coins = 99, 1e9
ok, why = Shop.canBuyVehicle(p, "CargoBike")
assert(not ok and why == "Bike Courier licence first", "tier gate: " .. tostring(why))
local tier
ok, tier = Shop.canBuyLicence(p)
assert(ok and tier == 2, "the next licence is tier 2's")
p.level = 4
ok, tier, why = Shop.canBuyLicence(p)
assert(not ok and why == "Level 5", "licence level gate")
p.level, p.tier = 99, 2
assert(Shop.canBuyVehicle(p, "CargoBike"), "tier open")
p.tier = 6
assert(select(2, Shop.canBuyLicence(p)) == nil, "no licence past the top")
p.tier, p.coins = 1, 1200

assert(not Shop.canEquip(p, "EBike", false), "can't ride what you don't own")
p.vehicles.EBike = true
assert(Shop.canEquip(p, "EBike", false), "owned, between jobs")
assert(not Shop.canEquip(p, "EBike", true), "not mid-job")
assert(not Shop.canEquip(p, "Moped", false), "already riding it")

-- upgrades: each vehicle its own, dearer up the career, and only what that kind of vehicle has
local cost
ok, cost = Shop.canBuyUpgrade(p, "Moped", "engine")
assert(ok and cost == 300, "first engine level")
p.upgrades.Moped = { engine = Config.UpgradeMaxLevel }
ok, cost, why = Shop.canBuyUpgrade(p, "Moped", "engine")
assert(not ok and cost == nil and why == "Maxed", "maxed")
ok, cost = Shop.canBuyUpgrade(p, "EBike", "engine")
assert(ok and cost == 390, "the E-Bike's is its own, x1.3")
ok, cost, why = Shop.canBuyUpgrade(p, "Van", "engine")
assert(not ok and cost == 600 and why == "Not yours yet", "must own it")
assert(not Shop.canBuyUpgrade(p, "CargoBoat", "tyres"), "boats have no tyres")
assert(not Shop.canBuyUpgrade(p, "Nonsense", "engine"), "unknown vehicle")
p.coins = 0
ok, cost, why = Shop.canBuyUpgrade(p, "Moped", "brakes")
assert(not ok and cost == 200 and why == "Need 200", "broke")
-- the loaner of the day: free to ride that day, never your own, and it pays like your own tier
local Career = require("../src/shared/Career")
local seen, n = {}, 0
for day = 20000, 20011 do
	local id = Career.loaner(day)
	assert(Career.of[id].tier >= 3 and Shop.canEquip(p, id, false, day), "today's loaner can be ridden")
	assert(p.vehicles[id] or not Shop.canEquip(p, id, false, day + 1), "but not tomorrow")
	n += if seen[id] then 0 else 1
	seen[id] = true
end
assert(n == 12, "twelve days, twelve different loaners: " .. n)
assert(Career.payFor("CargoPlane", false, 1) == 1.4 and Career.payFor("CargoPlane", true, 1) == 28, "loaner pay")
print("shop ok")
