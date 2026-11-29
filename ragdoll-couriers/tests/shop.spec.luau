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
local ok, why = Shop.canBuyVehicle(p, "EBike")
assert(not ok and why == "Level 3", "level gate first: " .. tostring(why))
p.level = 3
ok, why = Shop.canBuyVehicle(p, "EBike")
assert(not ok and why == "Need 3000", "then coins: " .. tostring(why))
p.coins = 3000
assert(Shop.canBuyVehicle(p, "EBike"), "affordable")
assert(not Shop.canBuyVehicle(p, "Scooter"), "already owned")
assert(not Shop.canBuyVehicle(p, "Hoverboard"), "unknown vehicle")

assert(not Shop.canEquip(p, "EBike", false), "can't ride what you don't own")
p.vehicles.EBike = true
assert(Shop.canEquip(p, "EBike", false), "owned, between jobs")
assert(not Shop.canEquip(p, "EBike", true), "not mid-job")
assert(not Shop.canEquip(p, "Scooter", false), "already riding it")

local cost
ok, cost = Shop.canBuyUpgrade(p, "engine")
assert(ok and cost == 300, "first engine level")
p.upgrades.engine = Config.UpgradeMaxLevel
ok, cost, why = Shop.canBuyUpgrade(p, "engine")
assert(not ok and cost == nil and why == "Maxed", "maxed")
p.coins = 0
ok, cost, why = Shop.canBuyUpgrade(p, "brakes")
assert(not ok and cost == 200 and why == "Need 200", "broke")
-- promotions: growing costs, level gate, top rank
assert(
	Shop.promotionCost(0) == 40000 and Shop.promotionCost(1) == 64000 and Shop.promotionCost(20) == nil,
	"promotion costs"
)
assert(Shop.promotionCost(5) > Shop.promotionCost(4), "each star costs more")
assert(not Shop.canPromote({ rank = 0, level = 14, coins = 1e9 }), "level 15 first")
assert(not Shop.canPromote({ rank = 0, level = 20, coins = 39999 }), "not enough coins")
assert(Shop.canPromote({ rank = 0, level = 20, coins = 40000 }), "can promote")
print("shop ok")
