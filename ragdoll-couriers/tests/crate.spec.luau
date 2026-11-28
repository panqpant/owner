-- Run with: lune run tests/crate.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local Crate = require("../src/shared/Crate")
Crate.config = Config

local total = 0
for _, p in Config.CrateOdds do
	total += p.chance
	assert(p.coins and p.coins > 0, "every prize pays something")
end
assert(math.abs(total - 1) < 1e-9, "odds add up to 100%, got " .. total)
assert(Crate.roll(0).coins == 300, "most common first")
assert(Crate.roll(0.5999).coins == 300, "60% band")
assert(Crate.roll(0.6).coins == 800, "next band")
assert(Crate.roll(0.995).vehicle == "RocketScooter", "the 1% top prize")
assert(Crate.roll(0.99999).vehicle == "RocketScooter", "never falls off the end")

-- every pass/product has an id slot and a name
for key, p in Config.Passes do
	assert(type(p.id) == "number" and p.name, "pass " .. key)
end
for key, p in Config.Products do
	assert(type(p.id) == "number" and p.name, "product " .. key)
end
print("crate ok")
