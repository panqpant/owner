-- Run with: lune run tests/profile.spec.luau
local Profile = require("../src/server/Services/Profile")

local function eq(a, b, what)
	assert(a == b, `{what}: expected {b}, got {a}`)
end

-- a brand-new player gets the full default
local fresh = Profile.reconcile({}, Profile.default())
eq(fresh.coins, 0, "fresh coins")
eq(fresh.vehicles.Moped, true, "starts with the moped")
eq(next(fresh.upgrades), nil, "nothing upgraded")

-- an old save keeps its values and gains new fields
local old = { coins = 1234, vehicles = { Scooter = true, Van = true }, upgrades = { Van = { engine = 3 } } }
Profile.reconcile(old, Profile.default())
eq(old.coins, 1234, "coins kept")
eq(old.vehicles.Van, true, "owned van kept")
eq(old.upgrades.Van.engine, 3, "engine level kept")
eq(old.settings.feel, 2, "settings added")
eq(old.daily.streak, 0, "daily added")

-- defaults are copies: changing one player's save never changes another's
local a = Profile.reconcile({}, Profile.default())
local b = Profile.reconcile({}, Profile.default())
a.vehicles.Van = true
eq(b.vehicles.Van, nil, "no shared tables")

-- save locks: free, ours, someone else's (fresh: hands off; stale: their server died, take over)
assert(Profile.lockOk(nil, "us", 1000, 600), "free")
assert(Profile.lockOk({ server = "us", time = 990 }, "us", 1000, 600), "ours")
assert(not Profile.lockOk({ server = "them", time = 990 }, "us", 1000, 600), "someone else's, fresh")
assert(Profile.lockOk({ server = "them", time = 300 }, "us", 1000, 600), "someone else's, stale")

-- receipts: remembered, capped, oldest dropped
local r = Profile.reconcile({}, Profile.default())
for k = 1, 60 do
	Profile.addReceipt(r, "r" .. k)
end
eq(#r.receipts, 50, "capped at 50")
eq(Profile.hasReceipt(r, "r60"), true, "newest kept")
eq(Profile.hasReceipt(r, "r5"), false, "oldest dropped")

-- v1 -> v2 migration, on the v1 save fixtures (round-tripped through JSON as the DataStore does)
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local Career = require("../src/shared/Career")
local tierOf = {}
for t, tier in Career.Tiers do
	for _, v in tier.vehicles do
		tierOf[v.id] = t
	end
end
local saves = serde.decode("json", fs.readFile("tests/fixtures/saves_v1.json"))
local function load(save)
	assert(Profile.migrate(save, tierOf), "v1 migrates")
	return Profile.reconcile(save, Profile.default())
end
local rookie, biker, vet = load(saves.rookie), load(saves.biker), load(saves.veteran)
eq(rookie.version, 4, "now v4")
eq(rookie.tier, 1, "scooter only: tier 1")
eq(next(rookie.licences), nil, "tier 1 needs no licence")
eq(biker.tier, 2, "cargo bike: tier 2")
eq(biker.licences["2"], true, "tier 2 licence granted")
eq(vet.tier, 3, "van and rocket scooter: tier 3")
eq(vet.licences["2"] and vet.licences["3"], true, "both licences granted")
eq(vet.coins, 98000, "coins kept")
eq(vet.rank, 0, "promotion stars...")
eq(vet.prestige.stars, 3, "...became Global Stars")
eq(vet.peak, vet.level, "their level so far is remembered")
eq(vet.upgrades.Van.engine, 5, "upgrades kept, on each vehicle they own")
eq(vet.upgrades.engine, nil, "no shared upgrades left")
vet.upgrades.Van.engine = 1
eq(vet.upgrades.Scooter.engine, 5, "each its own copy")
eq(vet.passes.VIP, true, "passes kept")
eq(#vet.receipts, 12, "receipts kept")
eq(biker.stats.bestPay, 412, "stats kept")
eq(biker.stats.nearMisses, 0, "missing stats filled")
eq(vet.prestige.market, "Hubtown", "career fields added")
eq(vet.place, "Hubtown", "place added")
-- running it again changes nothing (a save loads many times)
local again = serde.decode("json", serde.encode("json", vet))
assert(Profile.migrate(again, tierOf), "v2 loads")
eq(again.tier, 3, "migration runs once")
-- new players and newer saves
assert(Profile.migrate({}, tierOf), "brand new")
eq(Profile.reconcile({}, Profile.default()).version, 4, "new saves are v4")
eq(Profile.migrate({ version = Profile.VERSION + 1 }, tierOf), false, "a newer save is refused")

-- save size: trimmed past the budget, refused past the limit
local function encode(t)
	return serde.encode("json", t)
end
local big = Profile.reconcile({}, Profile.default())
for k = 1, 40 do
	big.history[k] = { note = string.rep("x", 100000) }
end
local size, fits = Profile.fit(big, encode)
eq(#big.history, 3, "history trimmed")
assert(fits and size < Profile.BUDGET, "fits after trimming")
local huge = Profile.reconcile({}, Profile.default())
huge.depot.decor = { string.rep("y", Profile.LIMIT + 10) }
local _, ok = Profile.fit(huge, encode)
eq(ok, false, "over the limit is refused")
local small = Profile.reconcile({}, Profile.default())
local smallSize = Profile.fit(small, encode)
assert(smallSize < 5000, "a fresh save is small: " .. smallSize)

-- capped lists
local decor = {}
for k = 1, Profile.Caps.decor - 1 do
	decor[k] = k
end
eq(Profile.canAdd(decor, "decor"), true, "room for one more")
decor[#decor + 1] = 0
eq(Profile.canAdd(decor, "decor"), false, "full")

print("profile ok")
