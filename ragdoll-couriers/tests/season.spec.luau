-- Run with: lune run tests/season.spec.luau
local Season = require("../src/shared/Season")

local function eq(a, b, what)
	assert(a == b, `{what}: expected {b}, got {a}`)
end

local s = { id = 0, points = 0, tier = 0 }
local id = Season.id(2026, 12)
eq(#Season.add(s, id, 24), 0, "24 points: no tier yet")
local r = Season.add(s, id, 1)
eq(#r, 1, "25 points: tier 1")
eq(r[1], 1, "it is tier 1")
r = Season.add(s, id, 60)
eq(#r, 2, "a big jump reaches two tiers at once")
eq(s.tier, 3, "now tier 3")
Season.add(s, id, 10000)
eq(s.tier, Season.TIERS, "capped at the last tier")
eq(#Season.add(s, id, 100), 0, "nothing more after the last tier")
Season.add(s, Season.id(2027, 1), 1)
eq(s.points, 1, "a new month starts again")
eq(s.tier, 0, "from tier 0")

eq(Season.coins(1), 250, "tier 1 coins")
eq(Season.coins(Season.TIERS), Season.FINAL_COINS, "final tier coins")
eq(Season.daysLeft(2026, 12, 1), 31, "all of December")
eq(Season.daysLeft(2026, 12, 31), 1, "the last day")
eq(Season.daysLeft(2028, 2, 1), 29, "leap year")
eq(Season.daysLeft(2100, 2, 1), 28, "not a leap year")
print("season: ok")
