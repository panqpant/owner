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
assert(not ok and why == "Need 1500", "then coins: " .. tostring(why))
p.coins = 1500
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
print("shop ok")
