-- Run with: lune run tests/company.spec.luau
local Career = require("../src/shared/Career")
local Company = require("../src/shared/Company")
local Profile = require("../src/server/Services/Profile")

local function boss(): any
	local p = Profile.reconcile({}, Profile.default())
	p.tier, p.level, p.coins, p.equipped = 4, 25, 1e9, "PickupTruck"
	for _, id in { "Scooter", "EBike", "Van", "PickupTruck" } do
		p.vehicles[id] = true
	end
	return p
end
local function hire(p, id)
	table.insert(p.company.crew, { id = id, xp = 0, v = Company.freeVehicle(p) or "" })
end

-- the cast: everyone has a real trait and words that fit their card
local ids = {}
for _, person in Company.People do
	assert(not ids[person.id], "two people called " .. person.id)
	ids[person.id] = true
	assert(Company.Traits[person.trait], person.id .. " has no such trait")
	assert(#person.help > 0 and #person.bio > 0 and #person.bio <= 48, person.id .. ": bio too long")
end
assert(#Company.People == 24, "24 to collect")

-- hiring: three different people, none already on the crew, the same three until someone's hired
local p = boss()
local looking = Company.candidates(p, 20000, 42)
assert(#looking == 3 and looking[1] ~= looking[2] and looking[2] ~= looking[3] and looking[1] ~= looking[3], "three")
assert(table.concat(Company.candidates(p, 20000, 42)) == table.concat(looking), "steady")
hire(p, looking[1])
p.company.seed += 1
assert(not table.find(Company.candidates(p, 20000, 42), looking[1]), "not on the crew already")
assert(Company.hirePrice(p) > Company.HIRE.price, "the next one costs more")
for _, person in Company.People do
	if #p.company.crew < 10 and not Company.member(p, person.id) then
		hire(p, person.id)
	end
end
assert(Company.hirePrice(p) == nil, "ten desks")
p.prestige.perks.ExtraSlot = 1
assert(Company.hirePrice(p), "an eleventh with the perk")

-- vehicles: one each, never the player's own, and it moves on when they want it
p = boss()
hire(p, "nana")
hire(p, "dave")
assert(p.company.crew[1].v == "Van" and p.company.crew[2].v == "EBike", "best free vehicle, never the one you ride")
p.equipped = "Van"
Company.release(p, "Van")
assert(p.company.crew[1].v == "PickupTruck", "moved to the best going spare: " .. p.company.crew[1].v)

-- the best-fit button: sailors get boats, one vehicle each, and nobody earns less for it
p = boss()
p.vehicles.CargoBoat = true
hire(p, "tank")
hire(p, "captain")
local before = Company.total(p)
Company.bestFit(p)
assert(Company.member(p, "captain").v == "CargoBoat" and Company.member(p, "tank").v == "Van", "where they shine")
assert(Company.total(p) >= before, "never worse")

-- pay: by the minute, at half pay for a few hours while away, and not from someone at the roadside
p = boss()
hire(p, "nana")
p.company.at = 1000
local rate = Company.rate(p, p.company.crew[1])
assert(math.abs(Company.settle(p, 1060, false) - rate) < 0.01, "a minute's pay")
assert(p.company.crew[1].xp == 1, "a minute's experience")
p.company.at = 1000
assert(Company.settle(p, 1060, false, "nana") == 0, "nothing while broken down")
p.company.crew[1].xp, p.company.at = 0, 1000
assert(math.abs(Company.settle(p, 1000 + 86400, true) - rate * 60 * 4 * 0.5) < 1, "a day away: four hours at half pay")
p.company.at = 0
assert(Company.settle(p, 5000, true) == 0, "never paid from the year dot")
assert(Company.breakdown(p, math.random) == nil, "Nana Jean never breaks down")
hire(p, "turbo")
assert(Company.breakdown(p, function() return 0.5 end) == "turbo", "Turbo does")

-- landmarks
assert(Company.perk(p, "Study") == 0, "none yet")
p.buildings.camp = true
assert(Company.perk(p, "Study") == 0.15 and not Company.canBuySite(p, "camp"), "owned: its perk counts, once")
p.tier = 3
assert(not Company.canBuySite(p, "maze"), "Depot Boss first")

-- going global: sells what it says, keeps what it says
p = boss()
assert(not Company.canGoGlobal(p), "level first")
p.level, p.tier, p.vehicles.CargoPlane, p.buildings.stadium = 60, 6, true, true
p.skills.Grip, p.vehicleJobs.Van, p.peak = 3, 40, 60
hire(p, "dave")
assert(Company.canGoGlobal(p), "ready")
local offers, worth = Company.offers(p), Company.value(p)
assert(#offers == 3 and not table.find(offers, "Hubtown"), "three new places")
local stars = Company.goGlobal(p, offers[1])
local P = Career.Prestige
assert(stars == P.minStars + math.max(0, worth - P.freeValue) // P.starsPerValue, "stars")
assert(p.prestige.stars == stars and p.coins == 0 and p.level == 1 and p.tier == 1, "sold")
assert(p.equipped == "Moped" and not p.vehicles.Van and #p.company.crew == 0, "all of it")
assert(next(p.buildings) == nil and next(p.upgrades) == nil, "landmarks and upgrades too")
assert(p.skills.Grip == 3 and p.vehicleJobs.Van == 40 and p.peak == 60, "kept")
assert(p.prestige.runs == 1 and p.prestige.stamps.Hubtown == 1 and Company.market(p).id == offers[1], "stamped, moved")
for _ = 1, 7 do
	Company.goGlobal(p, Company.offers(p)[1])
end
for _, m in Company.Markets do
	assert(p.prestige.stamps[m.id], "every place turns up before any repeats: " .. m.id)
end

-- star perks: capped, except Fame
p.prestige.stars = 1000
for _ = 1, Career.Prestige.perks.GlobalPay.max do
	assert(Company.canBuyPerk(p, "GlobalPay"), "room left")
	p.prestige.perks.GlobalPay = (p.prestige.perks.GlobalPay or 0) + 1
end
assert(not Company.canBuyPerk(p, "GlobalPay") and Company.canBuyPerk(p, "Fame"), "maxed; Fame never is")
assert(not Company.canBuyPerk(p, "Nonsense"), "made up")
assert(Company.jobPay(p, "Van") > 2, "global pay counts")
print("company ok")
