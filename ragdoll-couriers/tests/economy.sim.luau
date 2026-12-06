-- Full-economy simulation (run: lune run tests/economy.sim.luau [month]); not a test. A player who takes the best job,
-- take longer), and earns from every source in the game. Prints the purchase timeline.
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local function load(path) return luau.load(fs.readFile(path), { environment = env })() end
local Config = load("src/shared/Config.luau")
local Items = require("../src/shared/Items"); Items.spec = require("../src/shared/ItemSpec")
local Offers = require("../src/shared/Offers"); Offers.config, Offers.items = Config, Items
Offers.sizes = load("src/shared/ParcelSpecs.luau"); Offers.vehicles = load("src/shared/VehicleSpecs.luau")
local Progress = require("../src/shared/Progress"); Progress.config = Config
local Shop = require("../src/shared/Shop"); Shop.config = Config
local Formula = require("../src/shared/Formula")
local Bonuses = require("../src/shared/Bonuses"); Bonuses.config = Config
local Session = require("../src/shared/Session"); Session.config = Config
math.randomseed(1)
local r = math.random
local MONTH = tonumber((...)) or 9 -- 9: no event running
local xp, coins, t, rank, streak, deliveries = 0, 0, 0, 0, 0, 0
local owned, riding, collection, nItems = { Scooter = true }, "Scooter", {}, 0
local upgrades = { engine = 0, suspension = 0, brakes = 0, padding = 0, cargo = 0 }
local log, sources = {}, {}
local function earn(src, n) coins += n; sources[src] = (sources[src] or 0) + n end
local nextVehicle = { "EBike", "CargoBike", "Van", "RocketScooter" }
local lastCoop, lastDay = 0, -1
-- session hooks: one-hour sessions, gifts claimed as they come due, a delivery chain, server events
local chain, lastAt, luckyUntil, giftsDone, sessionNo = 0, nil, -1, {}, -1
while t < 6 * 3600 do
	local level = Progress.level(xp)
	local board = Offers.board(level, MONTH, riding, 3, r)
	local best, bestPay = nil, -1
	for _, item in board do
		if Offers.canCarry(item, riding) then
			local pay = Offers.pay(item, 250 + r() * 650)
			if pay > bestPay then best, bestPay = item, pay end
		end
	end
	local two = r() < Config.TwoDrop.chance
	if two then bestPay = math.floor(bestPay * 1.6 * Config.TwoDrop.bonus) end
	local crashed = r() < 0.3
	local condition = if crashed then 60 + r() * 30 else 85 + r() * 15
	local first = best and not collection[best.id]
	local bonus = Bonuses.compute({ firstTime = first, condition = condition, streak = streak, setComplete = false,
		featured = r() < 0.05, district = "Suburbs", minute = 15, districtCount = 0, friends = 0,
		tip = r() < Config.TipChance, express = r() < 0.25 * 0.5,
		event = best and Bonuses.event(MONTH, best.base.id) })
	local session = math.floor(t / 3600)
	if session ~= sessionNo then sessionNo, giftsDone, chain, lastAt = session, {}, 0, nil end
	for k, g in Config.PlaytimeGifts do
		if not giftsDone[k] and t - session * 3600 >= g.minutes * 60 then
			giftsDone[k] = true
			if g.coins then earn("playtime gifts", Session.giftCoins(g.coins, Progress.level(xp))) end
			if g.lucky then luckyUntil = math.max(luckyUntil, t) + g.lucky * 60 end
		end
	end
	chain = Session.chainNext(chain, lastAt, t); lastAt = t
	local E = Config.ServerEvents
	local event = if t % E.every < E.length then Session.eventFor(math.floor(t / E.every) + 1) else nil
	local eventMult = Session.eventMult(event, "Suburbs", r() < 0.3, if r() < 0.2 then "Suburbs" else "Hub")
	if event and event.rain then earn("golden parcels", event.rain // 3 * Session.giftCoins(Config.GoldenParcels.coins, Progress.level(xp))) end
	if r() < 6 / 70 then earn("golden parcels", Session.giftCoins(Config.GoldenParcels.coins, Progress.level(xp))) end -- ~6 found an hour
	bonus *= Session.chainMult(chain) * eventMult
	local mult = Formula.multiplier(false, false, t < luckyUntil, rank, Config.Promotion.payStep)
	local p = Formula.delivery(bestPay, condition, 30, 40, crashed, Config.SpeedBonus, Config.CleanBonus, 0, bonus, mult)
	local before = Progress.level(xp)
	earn("deliveries", p.total)
	xp += Progress.xpFor(p.total); deliveries += 1
	t += if two then 70 else 45
	streak = if crashed then 0 else streak + 1
	if crashed then earn("wipeouts", math.min(Config.Wipeout.maxCoins, math.floor(bestPay * Config.Wipeout.jobShare), 20)) end
	earn("near misses", 2 * Config.NearMissCoins)
	if r() < 0.4 then earn("stunts", 7) end
	for l = before + 1, Progress.level(xp) do earn("level rewards", Config.LevelReward * l) end
	if first then
		collection[best.id] = true; nItems += 1
		local m = Bonuses.dexMilestone(nItems); if m then earn("dex milestones", m) end
	end
	if math.floor(t / 1200) > lastCoop then lastCoop = math.floor(t / 1200); earn("server goal", Config.Coop.reward) end
	if math.floor(t / 86400) > lastDay then lastDay = math.floor(t / 86400); earn("daily login+challenges", 100 + 1100) end
	-- spend: vehicles as soon as possible, then upgrades, then promotions
	for _, name in nextVehicle do
		local v = Config.Vehicles[name]
		if not owned[name] and Progress.level(xp) >= v.level and coins >= v.price then
			owned[name] = true; riding = name; coins -= v.price
			table.insert(log, string.format("%5.0f min  L%-2d  %s", t / 60, Progress.level(xp), v.name))
		end
	end
	for key, lvl in upgrades do
		local cost = Config.Upgrades[key].cost * (lvl + 1) ^ 2
		if lvl < Config.UpgradeMaxLevel and coins >= cost + 2000 then upgrades[key] = lvl + 1; coins -= cost end
	end
	if owned.RocketScooter then
		local ok, cost = Shop.canPromote({ rank = rank, level = Progress.level(xp), coins = coins })
		if ok then coins -= cost; rank += 1; table.insert(log, string.format("%5.0f min  L%-2d  promotion star %d (%d)", t / 60, Progress.level(xp), rank, cost)) end
	end
end
for _, l in log do print(l) end
local maxed = 0
for _, lvl in upgrades do if lvl == Config.UpgradeMaxLevel then maxed += 1 end end
print(string.format("after 6 h: level %d, %d coins unspent, %d/5 upgrades maxed, %d deliveries", Progress.level(xp), coins, maxed, deliveries))
local total = 0
for _, n in sources do total += n end
for src, n in sources do print(string.format("  %-24s %3d%%", src, math.floor(n / total * 100 + 0.5))) end
