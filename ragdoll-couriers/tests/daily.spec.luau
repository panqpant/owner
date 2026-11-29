-- Run with: lune run tests/daily.spec.luau
local Daily = require("../src/shared/Daily")

local function eq(a, b, what)
	assert(a == b, `{what}: expected {b}, got {a}`)
end

-- login streaks
local s, c = Daily.login(0, 0, 100)
eq(s, 1, "first ever login starts a streak")
eq(c, 100, "day 1 pays 100")
s, c = Daily.login(100, 1, 101)
eq(s, 2, "next day continues")
eq(c, 200, "day 2 pays 200")
s, c = Daily.login(101, 9, 102)
eq(c, 700, "capped at 700")
s, c = Daily.login(101, 6, 102)
eq(c, 2100, "day 7 is a jackpot")
eq(Daily.reward(14), 2100, "and every 7th day after")
s, c = Daily.login(101, 5, 104)
eq(s, 1, "a missed day resets")
s, c = Daily.login(104, 1, 104)
eq(s, nil, "already claimed today")

-- challenges: same all day, different kinds, change tomorrow
local a, b = Daily.challenges(500, 12345), Daily.challenges(500, 12345)
eq(#a, Daily.PER_DAY, "three a day")
for k = 1, #a do
	eq(a[k].kind, b[k].kind, "same challenges all day")
end
local kinds = {}
for _, ch in a do
	assert(not kinds[ch.kind], "no repeats")
	kinds[ch.kind] = true
end
local differs = false
for day = 501, 520 do
	if Daily.challenges(day, 12345)[1].kind ~= a[1].kind then
		differs = true
	end
end
assert(differs, "they change from day to day")

-- progress
local list = {
	{ kind = "deliver", target = 3, progress = 0, done = false },
	{ kind = "streak", target = 3, progress = 0, done = false },
}
eq(#Daily.bump(list, "deliver", 2), 0, "not yet")
local done = Daily.bump(list, "deliver", 5)
eq(#done, 1, "completes")
eq(list[1].progress, 3, "progress caps at the target")
eq(#Daily.bump(list, "deliver", 1), 0, "completes once")
Daily.bump(list, "streak", 2, true)
Daily.bump(list, "streak", 1, true)
eq(list[2].progress, 2, "absolute progress keeps the best")
print("daily ok")
