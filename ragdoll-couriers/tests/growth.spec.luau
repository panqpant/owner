-- Run with: lune run tests/growth.spec.luau
local Growth = require("../src/shared/Growth")

-- skills
local ranks = {}
assert(Growth.pointsLeft(1, ranks) == 0 and Growth.pointsLeft(5, ranks) == 4, "a point a level")
assert(not Growth.canLearn("Balance", 1, ranks), "no point yet")
assert(Growth.canLearn("Balance", 2, ranks), "first point")
assert(not Growth.canLearn("TopEnd", 50, ranks), "needs points in the branch")
assert(Growth.canLearn("TopEnd", 50, { Balance = 8 }), "branch opened")
assert(not Growth.canLearn("Balance", 50, { Balance = 10 }), "maxed")
assert(not Growth.canLearn("Nope", 50, ranks), "unknown")
assert(Growth.pointsLeft(3, { Balance = 9 }) == 0, "never negative")
local total, branches = 0, {}
for _, s in Growth.skills do
	total += s.max
	branches[s.branch] = (branches[s.branch] or 0) + s.max
	assert(s.each * s.max <= 0.5 or s.each >= 0.5, s.id .. " is too strong at max")
end
for b, n in branches do
	assert(n >= 30, b .. " is thin")
end
assert(total >= 120, "points stay worth having past a whole run")

-- mastery
for _, kind in { "vehicle", "district" } do
	local before = -1
	for jobs = 0, 3000, 7 do
		local r, into, need = Growth.rank(kind, jobs)
		assert(r >= before and into < need, "ranks climb")
		before = r
	end
	assert(Growth.masteryPay(kind, 500) == Growth.masteryPay(kind, 25), "pay levels off")
	assert(Growth.prize(kind, 50) and Growth.prize(kind, 150) and not Growth.prize(kind, 7), "prizes")
end

-- fame
assert(Growth.famePay(0) == 1 and Growth.famePay(100) < 2, "worth having, never wild")

-- From minute 1 to hour 1,000: how long until the next thing goes up? Plays jobs of ~75 s, moving between vehicles and
-- districts as they open, and counts vehicle ranks and district ranks alone (levels, tiers, the Dex and overtime come on top).
math.randomseed(3)
local vehicles, districts, minutes, lastUp = {}, {}, 0, 0
local worst = { [1] = 0, [10] = 0, [100] = 0, [1000] = 0 }
while minutes < 60000 do
	minutes += 75 / 60
	local v = math.random(math.min(17, 1 + math.floor(math.sqrt(minutes / 8))))
	local d = math.random(math.min(7, 2 + math.floor(minutes / 60)))
	local up = false
	for list, kind in { [vehicles] = "vehicle", [districts] = "district" } do
		local k = if kind == "vehicle" then v else d
		local a = Growth.rank(kind, list[k] or 0)
		list[k] = (list[k] or 0) + 1
		up = up or Growth.rank(kind, list[k]) > a
	end
	if up then
		for hours in worst do
			if minutes <= hours * 60 then
				worst[hours] = math.max(worst[hours], minutes - lastUp)
			end
		end
		lastUp = minutes
	end
end
print(string.format("longest wait for a rank: hour 1 %.0f min, hour 10 %.0f, hour 100 %.0f, hour 1,000 %.0f", worst[1], worst[10], worst[100], worst[1000]))
assert(worst[1] <= 10, "the first hour drags")
assert(worst[10] <= 20 and worst[100] <= 60 and worst[1000] <= 60, "a dry spell")
print("growth: all passed")
