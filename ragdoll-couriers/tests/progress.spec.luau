-- Run with: lune run tests/progress.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Progress = require("../src/shared/Progress")
Progress.config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()

local function eq(a, b, what)
	assert(a == b, `{what}: expected {b}, got {a}`)
end

eq(Progress.xpFor(0), 20, "a botched delivery still teaches you something")
eq(Progress.xpFor(300), 80, "300 coins")
eq(Progress.needed(1), 75, "level 1 -> 2")
eq(Progress.level(Progress.xpFor(60) * 3), 2, "three Pillow deliveries reach level 2")

local level, into, need = Progress.level(0)
eq(level, 1, "start at 1")
eq(into, 0, "no xp yet")
eq(need, 75, "need 75")
level, into = Progress.level(150)
eq(level, 2, "150 xp is level 2")
eq(into, 75, "75 into level 2")

-- each level needs more than the last
for l = 1, 30 do
	assert(Progress.needed(l + 1) > Progress.needed(l), "curve rises at " .. l)
end

local open = Progress.districts(1)
assert(open.Suburbs and open.Hub and not open.OldTown, "start in the Suburbs")
assert(Progress.districts(6).Docks, "docks at 6")
assert(Progress.districts(99).Mountain, "everything eventually")

-- every district with addresses is in the unlock list
local names = {}
for _, d in Progress.config.Districts do
	names[d.name] = true
end
for _, d in { "Suburbs", "OldTown", "Docks", "Downtown", "Mountain" } do
	assert(names[d], d .. " missing from Config.Districts")
end
print("progress ok")

-- deliveries to a target level
local n1 = Progress.needed(1)
assert(Progress.deliveriesTo(2, 1, 0, n1) == 1, "one delivery worth the whole level")
assert(Progress.deliveriesTo(2, 1, n1 - 1, 10) == 1, "nearly there")
assert(Progress.deliveriesTo(3, 1, 0, 1) == n1 + Progress.needed(2), "sums the levels between")
assert(Progress.deliveriesTo(2, 1, 0, 0) > 0, "no XP yet: no division by zero")
print("deliveriesTo: passed")
