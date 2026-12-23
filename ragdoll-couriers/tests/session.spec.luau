-- Run with: lune run tests/session.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Session = require("../src/shared/Session")
Session.config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local C = Session.config

-- gifts
assert(Session.giftCoins(100, 0) == 100, "level 0: base coins")
assert(Session.giftCoins(100, 20) == 200, "level 20: double")
assert(not Session.canClaim(1, 60, {}), "too early")
assert(Session.canClaim(1, C.PlaytimeGifts[1].minutes * 60, {}), "on time")
assert(not Session.canClaim(1, 99999, { [1] = true }), "only once")
assert(not Session.canClaim(#C.PlaytimeGifts + 1, 99999, {}), "no such gift")
for k = 2, #C.PlaytimeGifts do
	assert(C.PlaytimeGifts[k].minutes > C.PlaytimeGifts[k - 1].minutes, "gifts in time order")
end

-- chain
assert(Session.chainNext(0, nil, 100) == 1, "first delivery starts a chain")
assert(Session.chainNext(1, 100, 100 + C.Chain.window) == 2, "inside the window grows")
assert(Session.chainNext(3, 100, 101 + C.Chain.window) == 1, "too late starts over")
assert(Session.chainNext(C.Chain.max + 1, 0, 1) == C.Chain.max + 1, "capped")
assert(Session.chainMult(1) == 1, "one delivery: no bonus")
assert(math.abs(Session.chainMult(99) - (1 + C.Chain.max * C.Chain.step)) < 1e-9, "bonus capped")

-- events
local seen, last = {}, nil
assert(Session.eventFor(1).id ~= "goose" and Session.eventFor(3).id ~= "goose", "no goose early on")
for round = 1, 200 do
	local e = Session.eventFor(round)
	assert(e and e.id, "an event every round")
	assert(e ~= last, "never the same kind twice in a row")
	seen[e.id] = true
	assert((e.id == "contract") == (round % 2 == 0), "a Hot Contract every other event")
	last = e
end
for _, k in C.ServerEvents.kinds do
	assert(seen[k.id], "every kind turns up: " .. k.id)
end
local golden = { mult = 1.5 }
local fragile = { mult = 2, fragileOnly = true }
local boom = { mult = 2, district = true }
assert(Session.eventMult(nil, nil, false, nil) == 1, "no event")
assert(Session.eventMult(golden, nil, false, "Hub") == 1.5, "golden: everything")
assert(Session.eventMult(fragile, nil, false, "Hub") == 1 and Session.eventMult(fragile, nil, true, "Hub") == 2, "fragile only")
assert(Session.eventMult(boom, "Docks", true, "Hub") == 1 and Session.eventMult(boom, "Docks", false, "Docks") == 2, "district only")
assert(Session.eventMult({ rain = 12 }, nil, true, "Hub") == 1, "rain pays nothing extra")
print("session: ok")
