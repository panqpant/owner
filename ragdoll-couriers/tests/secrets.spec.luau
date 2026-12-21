-- Run with: lune run tests/secrets.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Secrets = require("../src/shared/Secrets")
Secrets.config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local E = Secrets.config.RoadEvents

-- road events: the same answer every time, a full set running, each one live at `now`
local now = 1766300000.5
local a, b = Secrets.events(now, 85), Secrets.events(now, 85)
assert(#a == #b and #a > E.slots * 0.6, "most slots run")
local spots, kinds = {}, {}
for k, e in a do
	assert(e.spot == b[k].spot and e.kind == b[k].kind and e.start == b[k].start, "deterministic")
	assert(e.start <= now and now < e.stop, "running now")
	assert(e.spot >= 1 and e.spot <= 85, "a real spot")
	assert(not spots[e.spot], "one event per spot")
	spots[e.spot] = true
	kinds[e.kind] = true
end
-- over a day every kind turns up and events move about
local seen, places = {}, {}
local total = 0
for t = 0, 86400, 600 do
	for _, e in Secrets.events(now + t, 85) do
		total += 1
		seen[e.kind] = (seen[e.kind] or 0) + 1
		places[e.spot] = true
	end
end
for _, k in E.kinds do
	local share = (seen[k] or 0) / total * #E.kinds -- 1: exactly its fair share
	assert(share > 0.85 and share < 1.15, `{k} runs {share} of its fair share`)
end
local n = 0
for _ in places do
	n += 1
end
assert(n > 70, "events reach most spots")
-- an event lasts its full length: still there just before stop, a different one just after
local e = a[1]
local function has(t, spot, start)
	for _, x in Secrets.events(t, 85) do
		if x.spot == spot and x.start == start then
			return true
		end
	end
	return false
end
assert(has(e.stop - 0.01, e.spot, e.start), "lasts until stop")
assert(not has(e.stop + 0.01, e.spot, e.start), "gone after stop")
assert(#Secrets.events(now, 0) == 0, "no spots, no events")

-- gnomes
local G = Secrets.config.Gnomes
local c, bonus = Secrets.gnomeCoins(1)
assert(c == G.coins and bonus == 0, "a plain find")
c, bonus = Secrets.gnomeCoins(10)
assert(bonus == G.milestones[10], "milestone")
assert(select(2, Secrets.gnomeCoins(100)) > select(2, Secrets.gnomeCoins(50)), "the last is the biggest")

-- trials
local T = Secrets.config.Trials
assert(not Secrets.trialValid(1400, 1400 / T.fastest - 0.1), "too fast: teleported")
assert(Secrets.trialValid(1400, 30), "a fast real run")
assert(not Secrets.trialValid(1400, 1400 / T.slowest + 1), "abandoned")
assert(Secrets.trialCoins(nil, 40) == T.firstCoins, "first run")
assert(Secrets.trialCoins(40, 39) == T.bestCoins, "new best")
assert(Secrets.trialCoins(40, 41) == 0, "slower: nothing")
print("secrets: all passed")
