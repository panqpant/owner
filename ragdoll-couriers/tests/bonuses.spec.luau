-- Run with: lune run tests/bonuses.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Bonuses = require("../src/shared/Bonuses")
Bonuses.config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()

local function near(a, b, what)
	assert(math.abs(a - b) < 1e-9, `{what}: expected {b}, got {a}`)
end
local base = {
	firstTime = false,
	condition = 80,
	streak = 0,
	setComplete = false,
	featured = false,
	district = "Suburbs",
	minute = 15,
	districtCount = 0,
}
local function with(t)
	local c = table.clone(base)
	for k, v in t do
		c[k] = v
	end
	return c
end

local m, lines = Bonuses.compute(base)
near(m, 1, "nothing special")
assert(#lines == 0, "no lines")

near((Bonuses.compute(with({ firstTime = true }))), 1.5, "new item")
near((Bonuses.compute(with({ condition = 100 }))), 1.25, "perfect")
near((Bonuses.compute(with({ condition = 99 }))), 1, "99% isn't perfect")
near((Bonuses.compute(with({ streak = 4 }))), 1.2, "streak 4")
near((Bonuses.compute(with({ streak = 40 }))), 1.5, "streak capped at +50%")
near((Bonuses.compute(with({ district = "Downtown", minute = 33 }))), 1.5, "rush hour in downtown")
near((Bonuses.compute(with({ district = "Downtown", minute = 45 }))), 1, "not rush hour")
near((Bonuses.compute(with({ district = "Suburbs", minute = 33 }))), 1, "rush hour is downtown only")
near((Bonuses.compute(with({ districtCount = 25 }))), 1.1, "regular")
near((Bonuses.compute(with({ friends = 2 }))), 1.2, "two friends in the server")
near((Bonuses.compute(with({ friends = 9 }))), 1.3, "friend bonus capped at +30%")
assert(select(2, Bonuses.compute(with({ friends = 1 })))[1] == "1 friend here x1.1", "friend line")
near((Bonuses.compute(with({ convoy = true }))), 1.25, "convoy")
near((Bonuses.compute(with({ tip = true }))), 2, "big tip")
near((Bonuses.compute(with({ express = true }))), 1.5, "express inside the deadline")
assert(Bonuses.weekend(1764374400) and Bonuses.weekend(1764460800), "Sat 29 and Sun 30 Nov 2025 are the weekend")
assert(not Bonuses.weekend(1764547200), "Mon 1 Dec 2025 isn't")
assert(Bonuses.dexMilestone(10) == 500 and Bonuses.dexMilestone(11) == nil, "dex milestones")
near((Bonuses.compute(with({ event = { name = "Holiday Rush", mult = 2 } }))), 2, "event")
assert(Bonuses.event(12, "Present") and Bonuses.event(12, "Present").name == "Holiday Rush", "presents in December")
assert(Bonuses.event(12, "Teddy") == nil and Bonuses.event(9) == nil, "no event for teddies, or in September")
assert(Bonuses.event(7, "Surfboard").name == "Summer Splash" and Bonuses.event(4, "Eggs").name == "Easter Hunt", "summer and Easter")
assert(Bonuses.awayTips(1800, 5) == 0, "half an hour isn't away")
local metres, coins = Bonuses.wipeout(3.6 * 20, 3.6 * 5, 1000)
assert(metres == 20 and coins == 30, `20 m flung, 5 m high: {metres} m, {coins} coins`)
assert(select(2, Bonuses.wipeout(3.6 * 20, 3.6 * 5, nil)) == 0, "no parcel, no coins")
assert(select(2, Bonuses.wipeout(3.6 * 3, 0, 1000)) == 0, "a tumble doesn't count")
assert(select(2, Bonuses.wipeout(3.6 * 500, 3.6 * 100, 1000)) == 40, "capped")
assert(select(2, Bonuses.wipeout(3.6 * 500, 3.6 * 100, 60)) == 15, "a Pillow job: at most a quarter of its pay")
assert(Bonuses.wipeout(3.6 * 9999, 0, 1000) == 150, "absurd distances aren't records")
assert(Bonuses.stunt(0.6) == 0 and Bonuses.stunt(1.5) == 7 and Bonuses.stunt(9) == 12, "stunt coins")
assert(Bonuses.awayTips(2 * 3600, 5) == 2 * 90, "two hours at level 5")
assert(Bonuses.awayTips(100 * 3600, 5) == 8 * 90, "capped at 8 hours")
m, lines = Bonuses.compute(with({ firstTime = true, condition = 100, featured = true }))
near(m, 1.5 * 1.25 * 3, "they stack")
assert(#lines == 3 and lines[1] == "New item x1.5" and lines[3] == "Featured x3", table.concat(lines, ", "))

local bases = { { id = "A", ready = true }, { id = "B", ready = false }, { id = "C", ready = true } }
assert(Bonuses.featured(0, bases) ~= "B", "never an unmodelled object")
assert(Bonuses.featured(1, bases) == Bonuses.featured(1, bases), "same all day")
assert(Bonuses.featured(5, { { id = "B", ready = false } }) == nil, "nothing to feature")
print("bonuses ok")
