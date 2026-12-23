-- Run with: lune run tests/hunts.spec.luau
local luau = require("@lune/luau")
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3 }, { __index = getfenv() })
local Hunts = luau.load(luau.compile(fs.readFile("src/shared/Hunts.luau")), { environment = env })()

assert(not Hunts.due(0) and not Hunts.due(2) and not Hunts.due(9), "the first ten deliveries are quiet")
assert(Hunts.due(10) and not Hunts.due(11) and not Hunts.due(13) and Hunts.due(14), "then one board in four")

local rng = function()
	return 0.999
end
local stars, order = {}, {}
for _ = 1, #Hunts.list do
	local h = Hunts.pick(stars, rng)
	assert(not stars[h.id], "every one is met before any comes round again")
	stars[h.id] = 1
	table.insert(order, h.id)
end
assert(order[1] == "Dragon", "the dragon's first")
for _, h in Hunts.list do
	stars[h.id] = 3
end
stars.Ufo = 2
assert(Hunts.pick(stars, rng).id == "Ufo", "then whichever has stars left to win")

assert(Hunts.stars(0) == 3 and Hunts.stars(1) == 2 and Hunts.stars(2) == 2 and Hunts.stars(3) == 1, "stars")
for _, h in Hunts.list do
	assert(h.warn >= 0.8, h.id .. ": there's time to react")
	assert(Hunts.get(h.id) == h)
end

assert(Hunts.hurt(100, 12) == 88 and Hunts.hurt(45, 12) == 40, "hits stop at the floor")
assert(Hunts.hurt(20, 12) == 20, "and never mend it")

local V = roblox.Vector3.new
local path = { V(0, 0, 0), V(100, 0, 0), V(100, 0, 50) }
local p, dir = Hunts.walk(path, 10, 5)
assert(p == V(50, 0, 0) and dir == V(1, 0, 0), "along the first leg")
p, dir = Hunts.walk(path, 10, 12)
assert(p == V(100, 0, 20) and dir == V(0, 0, 1), "round the corner")
p, dir = Hunts.walk(path, 10, 17)
assert(p == V(100, 0, 30) and dir == V(0, 0, -1), "and back again")
p = Hunts.walk(path, 10, 30)
assert(p == V(0, 0, 0), "to where it started")
print("hunts ok")
