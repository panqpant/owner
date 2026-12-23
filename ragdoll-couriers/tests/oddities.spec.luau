-- Run with: lune run tests/oddities.spec.luau
local luau = require("@lune/luau")
local fs = require("@lune/fs")
local Oddities = luau.load(luau.compile(fs.readFile("src/shared/Oddities.luau")))()

local plays, ids = {}, {}
for _, o in Oddities.list do
	assert(not ids[o.id], "two called " .. o.id)
	ids[o.id] = true
	assert(Oddities.tips[o.play], o.id .. ": no way to play it")
	assert(utf8.len(o.name) <= 32, o.id .. ": too long to read at speed")
	plays[o.play] = (plays[o.play] or 0) + 1
	local kit = fs.isFile("art/export/" .. o.model .. ".fbx")
	assert(kit or o.model == "Alp_Cow", o.model .. " isn't one of ours")
end
for play in Oddities.tips do
	assert((plays[play] or 0) >= 4, "too few to " .. play)
end

local all = {}
for _, o in Oddities.list do
	all[o.id] = true
end
all.Cake = nil
assert(Oddities.pick(all, function()
	return 0.5
end).id == "Cake", "the one they haven't met")
assert(Oddities.pick({}, function()
	return 0.9999
end), "never past the end")
assert(Oddities.count(all) == #Oddities.list - 1 and Oddities.count({ Gone = true }) == 0, "count")

assert(Oddities.pay(1, false, 1) == 60 and Oddities.pay(1, true, 2) == 360, "pay")
assert(Oddities.pay(99, false, 1) == 60 and Oddities.pay(-5, false, 1) == 0, "a cheat gets no more")
assert(Oddities.pay(0 / 0, true, 1) == 0 and Oddities.pay("lots", true, 1) == 0, "nonsense pays nothing")
print("oddities ok: " .. #Oddities.list)
