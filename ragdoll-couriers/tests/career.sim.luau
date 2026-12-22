-- Career simulation (run: lune run tests/career.sim.luau): the launch game's whole climb from the moped to a
-- second prestige, using the real delivery pay chain (Offers, Formula, Bonuses, Session) and the numbers in
-- src/shared/Career.luau. One 60-minute session a day; fleet income also comes in while away. Errors (non-zero
-- exit) when a pacing target in Career.Pacing is missed, so it's a gate, not just a printout.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local function load(path) return luau.load(fs.readFile(path), { environment = env })() end
local Config = load("src/shared/Config.luau")
local Career = require("../src/shared/Career")
local Items = require("../src/shared/Items"); Items.spec = require("../src/shared/ItemSpec")
local Offers = require("../src/shared/Offers"); Offers.config, Offers.items = Config, Items
Offers.sizes = load("src/shared/ParcelSpecs.luau"); Offers.vehicles = load("src/shared/VehicleSpecs.luau")
local Progress = require("../src/shared/Progress"); Progress.config = Config
local Formula = require("../src/shared/Formula")
local Bonuses = require("../src/shared/Bonuses"); Bonuses.config = Config
local Session = require("../src/shared/Session"); Session.config = Config
local Twists = require("../src/shared/Twists")
local Growth = require("../src/shared/Growth")
local Company = require("../src/shared/Company")
local r = math.random
local P = Career.Prestige
local SESSION = Career.Pacing.sessionMinutes * 60
-- Each craft's own jobs (Main makeOffers): dock runs pay Config.BoatPay, rooftop drops Config.RopeDrop.pay, and an
-- airdrop pays up to +Config.Airdrop.bullseye at the ring's centre (taken as 85% landed, half way out on average).
local function jobPay(v)
	local spec = Offers.vehicles[v.id] or {}
	return v.pay
		* (if spec.medium == "water" then Config.BoatPay
			elseif spec.sling then Config.RopeDrop.pay
			elseif (Config.Flight[v.id] or {}).kind == "plane" then 0.85 * (1 + Config.Airdrop.bullseye / 2)
			else 1)
end
local PLAYERS = 7 -- one random player is too noisy to gate on (seed 1 alone was 40% faster than the median)

-- one player: `me` is the save as Company sees it (the company, landmarks and prestige live in it), reset per player
local t, collection, nItems, me, rides
local function newPlayer(seed)
	math.randomseed(seed)
	t = 0 -- playtime, seconds
	collection, nItems, rides = {}, 0, {} -- the Dex and mastery are kept through prestige
	me = { tier = 1, level = 1, coins = 0, xp = 0, licences = {}, vehicles = { Moped = true }, equipped = "Moped", upgrades = {}, buildings = {},
		overtime = { on = 0 }, company = { crew = {}, till = 0, at = 0, seed = 0 },
		prestige = { runs = 0, stars = 0, perks = {}, market = "Hubtown", stamps = {} } }
end

local function play(runNo)
	local start = t
	local perks = me.prestige.perks
	local xp, coins = 0, me.coins
	local tier, vehicle, owned = 1, Career.Tiers[1].vehicles[1], { Moped = true }
	local upgrades, recent = me.upgrades, {} -- by vehicle; the twists on the last job
	local run = { tierAt = {}, log = {}, sources = {}, seen = {} }
	local function earn(src, n) coins += n; run.sources[src] = (run.sources[src] or 0) + n end
	local function note(s) table.insert(run.log, string.format("%6.0f min  L%-2d  %s", (t - start) / 60, Progress.level(xp), s)) end
	local chain, lastAt, luckyUntil, giftsDone, sessionNo, streak = 0, nil, -1, {}, -1, 0
	while t - start < 200 * 3600 do
		local level = Progress.level(xp)
		local T = Career.Tiers[tier]
me.level, me.tier, me.vehicles, me.equipped = level, tier, owned, vehicle.id
		local session = t // SESSION
		if session ~= sessionNo then
			if sessionNo >= 0 then -- a day away
				me.company.at = 1; me.company.till = 0; Company.settle(me, 86401, true)
				earn("couriers (away)", me.company.till)
			end
			sessionNo, giftsDone, chain, lastAt = session, {}, 0, nil
		end
		for k, g in Config.PlaytimeGifts do
			if not giftsDone[k] and t - session * SESSION >= g.minutes * 60 then
				giftsDone[k] = true
				if g.coins then earn("playtime gifts", Session.giftCoins(g.coins, level) * T.payMult) end
				if g.lucky then luckyUntil = math.max(luckyUntil, t) + g.lucky * 60 end
			end
		end
		-- one delivery: the best job on a board of 3 that the vehicle can carry
		local board = Offers.board(level, 9, vehicle.carriesAs, 3, r)
		local best, bestPay = nil, -1
		for _, item in board do
			if Offers.canCarry(item, vehicle.carriesAs) then
				local pay = Offers.pay(item, 250 + r() * 650)
				if pay > bestPay then best, bestPay = item, pay end
			end
		end
		local two = r() < Config.TwoDrop.chance
		if two then bestPay = math.floor(bestPay * 1.6 * Config.TwoDrop.bonus) end
		local crashed = r() < 0.3
		local condition = if crashed then 60 + r() * 30 else 85 + r() * 15
		local first = best and not run.seen[best.id] -- first-delivery bonuses count again every run (the Dex itself is kept)
		local bonus = Bonuses.compute({ firstTime = first, condition = condition, streak = streak, setComplete = false,
			featured = r() < 0.05, district = "Suburbs", minute = 15, districtCount = 0, friends = 0,
			tip = r() < Config.TipChance, express = r() < 0.125, event = nil })
		chain = Session.chainNext(chain, lastAt, t); lastAt = t
		local E = Config.ServerEvents
		local event = if t % E.every < E.length then Session.eventFor(t // E.every + 1) else nil
		bonus *= Session.chainMult(chain) * Session.eventMult(event, "Suburbs", r() < 0.3, if r() < 0.2 then "Suburbs" else "Hub")
		-- twists: a middling player keeps 6 in 10; mastery of the vehicle they're on
		local twists, broken = Twists.roll(level, recent, r), {}
		for _, id in twists do broken[id] = r() < 0.4 end
		recent = twists
		bonus *= Twists.pay(twists, broken) * Growth.masteryPay("vehicle", (Growth.rank("vehicle", rides[vehicle.id] or 0)))
		rides[vehicle.id] = (rides[vehicle.id] or 0) + 1
		if vehicle.class ~= "air" and r() < 0.35 then bonus *= 1.5 end -- a landed launch delivery (Slam)
		local mult = Formula.multiplier(false, false, t < luckyUntil, 0, 0)
		local p = Formula.delivery(bestPay, condition, 30, 40, crashed, Config.SpeedBonus, Config.CleanBonus, 0, bonus, mult)
		local scale = T.payMult * jobPay(vehicle) * Company.jobPay(me, vehicle.id)
		earn("deliveries", p.total * scale)
		xp += Progress.xpFor(p.total) * (1 + (perks.FastLearner or 0) * P.perks.FastLearner.xp) * (1 + Company.perk(me, "Study")) -- from the pay before the tier scale: levels don't run away at the top
		if r() < 6 / 70 then earn("golden parcels", Session.giftCoins(Config.GoldenParcels.coins, level) * T.payMult) end
		local dt = T.jobSeconds * (if two then 1.55 else 1)
		t += dt
		me.company.at = 1; me.company.till = 0; Company.settle(me, 1 + dt, false)
		earn("couriers", me.company.till)
		streak = if crashed then 0 else streak + 1
		local after = Progress.level(xp)
		for l = level + 1, after do earn("level rewards", Config.LevelReward * l) end
		if first then run.seen[best.id] = true end
		if best and not collection[best.id] then
			collection[best.id] = true; nItems += 1
			local m = Bonuses.dexMilestone(nItems); if m then earn("dex milestones", m) end
		end
		if t // 86400 ~= (t - dt) // 86400 then earn("daily", 1200 * T.payMult) end
		level = after

		-- spending: the next licence first; once its level is reached, save for it (buy other things only from
		-- what's left over), then vehicles, upgrades, courier slots, buildings
		local nextT = Career.Tiers[tier + 1]
		local reserve = 0
		if nextT and level >= nextT.level then
			local price = Company.licencePrice(me, tier + 1)
			if coins >= price then
				coins -= price; tier += 1; vehicle = nextT.vehicles[1]; owned[vehicle.id] = true
				run.tierAt[tier] = (t - start) / 60
				note(string.format("tier %d: %s (%s), %d coins left", tier, nextT.name, vehicle.name, coins))
				nextT = Career.Tiers[tier + 1]
			else
				reserve = price
			end
		end
		local function afford(price) return coins - price >= reserve end
		for _, v in Career.Tiers[tier].vehicles do
			if not owned[v.id] and level >= (v.level or 1) and afford(v.price) then
				owned[v.id] = true; coins -= v.price
				if jobPay(v) > jobPay(vehicle) then vehicle = v end
				note(v.name)
			end
		end
		local mine = upgrades[vehicle.id] or {}
		upgrades[vehicle.id] = mine
		for _, key in Config.UpgradesFor[vehicle.class or "ground"] do
			local lvl = mine[key] or 0
			local cost = Config.Upgrades[key].cost * (lvl + 1) ^ 2 * Career.Tiers[tier].payMult
			if lvl < Config.UpgradeMaxLevel and afford(cost + 2000) then mine[key] = lvl + 1; coins -= cost end
		end
		me.level, me.tier, me.vehicles, me.equipped, me.coins = level, tier, owned, vehicle.id, coins
		if tier >= Company.FROM_TIER then
			local price = Company.hirePrice(me)
			if price and afford(price) then
				coins -= price
				local id = Company.candidates(me, 1, 1)[r(1, 3)]
				table.insert(me.company.crew, { id = id, xp = 0, v = Company.freeVehicle(me) or "" }); me.company.seed += 1
				note("hired " .. id)
			end
			for _, m in me.company.crew do -- the best vehicles go to work
				local free = Company.freeVehicle(me)
				if free and (m.v == "" or Career.of[free].pay > Career.of[m.v].pay) then m.v = free end
			end
			for _, site in Company.Sites do
				if not me.buildings[site.id] and afford(site.price) then
					me.buildings[site.id] = true; coins -= site.price; note(site.name)
				end
			end
		end
		if tier >= P.tier and level >= P.level and owned[P.vehicle] then
			run.prestigeAt = (t - start) / 60
			me.coins, me.level, me.tier = coins, level, tier
			local worth = Company.value(me)
			run.couriers = Company.total(me)
			local got = Company.goGlobal(me, "Hubtown")
			note(string.format("GO GLOBAL %d (company value %.0fM, +%d Global Stars)", runNo, worth / 1e6, got))
			break
		end
	end
	-- spend Global Stars on perks
	local spent = true
	while spent do
		spent = false
		for _, id in P.order do
			local ok, price = Company.canBuyPerk(me, id)
			if ok then
				me.prestige.perks[id] = (me.prestige.perks[id] or 0) + 1; me.prestige.stars -= price; spent = true
			end
		end
	end
	return run
end

-- every player climbs to a second prestige; the first player's timeline is printed
local results = {} -- milestone -> list of minutes, one per player
local function record(key, minutes) results[key] = results[key] or {}; table.insert(results[key], minutes or math.huge) end
for player = 1, PLAYERS do
	newPlayer(player)
	local runs = { play(1), play(2) }
	for key in Career.Pacing.targets do
		record(key, if key == "prestige" then runs[1].prestigeAt else runs[1].tierAt[key])
	end
	record("second", runs[2].prestigeAt)
	if player == 1 then
		for runNo, run in runs do
			print(string.format("== player 1, run %d", runNo))
			for _, l in run.log do print(l) end
			local total = 0
			for _, n in run.sources do total += n end
			for src, n in run.sources do
				local share = math.floor(n / total * 100 + 0.5)
				if share > 0 then print(string.format("    %-16s %3d%%", src, share)) end
			end
		end
	end
end

-- the gate: the median player against each target, and a second prestige faster than the first
local function median(list) table.sort(list); return list[(#list + 1) // 2] end
local function range(list) return string.format("%5.0f-%-5.0f", list[1], list[#list]) end
local targets, tol, bad = Career.Pacing.targets, Career.Pacing.tolerance, {}
print(string.format("median of %d players (fastest-slowest):", PLAYERS))
for _, key in { 2, 3, 4, 5, 6, "prestige" } do
	local want, got = targets[key], median(results[key])
	local ok = math.abs(got - want) <= want * tol
	print(string.format("  %-9s target %5d min  got %5.0f  (%s)  %s", tostring(key), want, got, range(results[key]), if ok then "ok" else "MISSED"))
	if not ok then table.insert(bad, tostring(key)) end
end
local second = median(results.second)
print(string.format("  second prestige %5.0f min  (%s)", second, range(results.second)))
if second >= median(results.prestige) then table.insert(bad, "second prestige not faster") end
if #bad > 0 then error("pacing missed: " .. table.concat(bad, ", ")) end
print("pacing ok")