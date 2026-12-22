-- Run with: lune run tests/twists.spec.luau
local Twists = require("../src/shared/Twists")
local rng = math.random
math.randomseed(7)

local seen = {}
for _, t in Twists.list do
	assert(not seen[t.id], "duplicate " .. t.id)
	seen[t.id] = 0
	assert(t.pay > 0 and #t.text <= 45, t.id .. ": pays extra, and the text fits a card")
end

-- a new player's first jobs are plain; nobody gets one above their level, two of a group, or more than three
local most, plain = 0, 0
for _ = 1, 4000 do
	assert(#Twists.roll(1, {}, rng) == 0, "level 1 is plain")
	for _, level in { 2, 9, 25, 60 } do
		local ids, groups = Twists.roll(level, {}, rng), {}
		most = math.max(most, #ids)
		for _, id in ids do
			local t = Twists.get(id)
			assert(t.level <= level, "too early: " .. id)
			assert(not groups[t.group], "two of one group")
			groups[t.group] = true
			if level == 60 then
				seen[id] += 1
			end
		end
		plain += if level == 60 and #ids == 0 then 1 else 0
	end
end
assert(most == 3, "up to three")
assert(plain < 4000 * 0.08, "a veteran's jobs are nearly all twisted")
for id, n in seen do
	assert(n > 150, `{id} hardly ever comes up ({n})`)
end

-- recent ones come up less
local again, fresh = 0, 0
for _ = 1, 4000 do
	again += if table.find(Twists.roll(30, { "Rush" }, rng), "Rush") then 1 else 0
	fresh += if table.find(Twists.roll(30, {}, rng), "Rush") then 1 else 0
end
assert(again < fresh * 0.5, "recent twists are rarer")

-- how many different jobs there are at level 60
local combos = 1 + #Twists.list
for a = 1, #Twists.list do
	for b = a + 1, #Twists.list do
		if Twists.list[a].group ~= Twists.list[b].group then
			combos += 1
			for c = b + 1, #Twists.list do
				if Twists.list[c].group ~= Twists.list[a].group and Twists.list[c].group ~= Twists.list[b].group then
					combos += 1
				end
			end
		end
	end
end
assert(combos > 400, "variety")

-- pay: plain is 1, more twists pay more, a broken one only loses its own share
assert(Twists.pay({}) == 1, "plain")
assert(Twists.pay({ "Rush", "Glass" }) > Twists.pay({ "Glass" }), "more is more")
assert(Twists.pay({ "Rush", "Glass" }, { Rush = true }) == Twists.pay({ "Glass" }), "the kept one still pays")
assert(Twists.pay({ "Rush" }, { Rush = true }) == 1, "all broken: plain pay")
local r = Twists.rules({ "Rush", "OneShot" })
assert(r.par == 1.2 and r.noCrash and r.lose, "rules merge")

-- overtime: always pays more, always harder, never impossible
local last = Twists.overtime(0)
assert(last.pay == 1 and last.damage == 1 and last.par == 1, "off")
for l = 1, 500 do
	local o = Twists.overtime(l)
	assert(o.pay > last.pay and o.damage >= last.damage and o.par <= last.par, "climbs")
	assert(o.damage <= 4 and o.par >= 0.6, "still possible")
	last = o
end
assert(last.pay < 8, "doesn't run away")
print(`twists: all passed ({combos} different combinations)`)
