-- What a player's save looks like, and how an old or partial save is brought up to date.
-- Pure Luau (no Roblox services) so it can be tested with Lune: lune run tests/profile.spec.luau

local Profile = {}

Profile.VERSION = 1

-- Every field a save has. New fields added here appear in old saves automatically (see reconcile).
function Profile.default(): { [string]: any }
	return {
		version = Profile.VERSION,
		coins = 0,
		xp = 0,
		level = 1,
		deliveries = 0,
		vehicles = { Scooter = true }, -- owned
		equipped = "Scooter",
		paint = "", -- vehicle colour (Config.Paints hex); "" = each vehicle's factory colour
		seasonPaints = {}, -- hexes of Config.SeasonPaints earned (they stay once earned)
		season = { id = 0, points = 0, tier = 0 }, -- this month's Courier Season (Season.add)
		rank = 0, -- promotions bought (Config.Promotion): +10% pay each
		codes = {}, -- code -> true once redeemed
		lastSeen = 0, -- os.time() of the last save, for tips while away (0: never played)
		shelf = { at = 0 }, -- os.time() the Shelf was last collected (Shelf.luau); 0: never
		upgrades = { suspension = 0, padding = 0, engine = 0, cargo = 0, brakes = 0 },
		districts = { Hub = true, Suburbs = true }, -- unlocked
		settings = { feel = 2, music = true, sfx = true, motion = true },
		stats = {
			crashes = 0,
			thievesCaught = 0,
			customersServed = 0,
			nearMisses = 0,
			bestCondition = 0,
			bestPay = 0, -- personal bests, shown as NEW RECORD on the Delivered screen
			bestStreak = 0,
			coinsEarned = 0,
			bestWipeout = 0, -- metres
			bestAir = 0, -- tenths of a second
			goldenFound = 0, -- golden parcels grabbed around the city
		},
		daily = { day = 0, streak = 0 }, -- last claimed day number (os.time() // 86400) and the streak
		passes = {}, -- game pass name -> true (cached; MarketplaceService is checked on join too)
		luckyUntil = 0, -- os.time() when Lucky 15 runs out
		insured = false, -- next delivery pays at least Config.Products.Insurance.floor condition
		starterClaimed = false,
		collection = {}, -- tostring(itemId) -> { n = times delivered, best = best condition }
		history = {}, -- the last Config.HistoryLength runs, newest first
		streak = 0, -- clean deliveries in a row
		districtCounts = {}, -- district -> deliveries
		challenges = { day = 0, list = {} }, -- today's three (src/shared/Daily.luau)
		weekly = { week = 0, list = {} }, -- this week's two quests (Daily.weekly)
		weekCoins = { week = 0, coins = 0 }, -- coins earned this week (the weekly leaderboard)
		receipts = {}, -- developer product receipt ids already granted, newest last (capped)
	}
end

-- Fills in anything missing from `data` using `template`, recursing into tables. Values the player
-- already has are never touched, and keys the template doesn't know about are kept as they are.
function Profile.reconcile(data: { [string]: any }, template: { [string]: any }): { [string]: any }
	for key, value in template do
		if data[key] == nil then
			data[key] = if type(value) == "table" then Profile.reconcile({}, value) else value
		elseif type(value) == "table" and type(data[key]) == "table" and not Profile.isList(value) then
			Profile.reconcile(data[key], value)
		end
	end
	return data
end

function Profile.isList(t: { [any]: any }): boolean
	return #t > 0 -- lists (like receipts) are copied whole, never merged item by item
end

-- Whether this server (jobId) may write a save that holds `lock` ({ server, time } or nil) at time
-- `now`: it's free, it's ours, or the server holding it hasn't touched it for `staleAfter` seconds (died).
function Profile.lockOk(
	lock: { server: string, time: number }?,
	jobId: string,
	now: number,
	staleAfter: number
): boolean
	return lock == nil or lock.server == jobId or now - (lock.time or 0) >= staleAfter
end

-- Remembers a processed purchase receipt; keeps the newest `cap` so the save stays small.
function Profile.addReceipt(data: { [string]: any }, receiptId: string, cap: number?)
	local list = data.receipts
	table.insert(list, receiptId)
	local limit = cap or 50
	while #list > limit do
		table.remove(list, 1)
	end
end

function Profile.hasReceipt(data: { [string]: any }, receiptId: string): boolean
	return table.find(data.receipts, receiptId) ~= nil
end

return Profile
