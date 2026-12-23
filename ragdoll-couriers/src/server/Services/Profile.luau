-- What a player's save looks like, and how an old or partial save is brought up to date.
-- Pure Luau (no Roblox services) so it can be tested with Lune: lune run tests/profile.spec.luau

local Profile = {}

Profile.VERSION = 4

-- Roblox refuses a save over 4 MB. Past BUDGET the save is trimmed (history, receipts) before writing.
Profile.LIMIT = 4194304
Profile.BUDGET = 3500000

-- Caps on lists players grow themselves, so no save can run into the limit (checked where items are added).
Profile.Caps = {
	decor = 300, -- depot decorations
	buildings = 12,
	companyName = 24, -- characters
}

-- Every field a save has. New fields added here appear in old saves automatically (see reconcile).
function Profile.default(): { [string]: any }
	return {
		version = Profile.VERSION,
		coins = 0,
		xp = 0,
		level = 1,
		deliveries = 0,
		vehicles = { Moped = true }, -- owned
		equipped = "Moped",
		paint = "", -- vehicle colour (Config.Paints hex); "" = each vehicle's factory colour
		seasonPaints = {}, -- hexes of Config.SeasonPaints earned (they stay once earned)
		tuning = {}, -- vehicle -> { primary, trim, box, finish } from the tuning garage (src/shared/Tuning.luau)
		owned = {}, -- tuning garage unlocks bought once, e.g. ["finish:Chrome"] = true
		season = { id = 0, points = 0, tier = 0 }, -- this month's Courier Season (Season.add)
		rank = 0, -- the old promotion stars: turned into Global Stars in v4
		peak = 1, -- the highest level ever reached: skill points come from it, whatever going global resets
		codes = {}, -- code -> true once redeemed
		gnomes = {}, -- tostring(gnome id) -> true once found (Secrets.server)
		trials = {}, -- time trial name -> best seconds
		skills = {}, -- Growth skill id -> rank
		vehicleJobs = {}, -- vehicle id -> jobs ridden on it (Growth mastery; districtCounts is the districts')
		overtime = { best = 0, on = 0 }, -- the hardest cleared, and the one they've picked (Twists.overtime)
		lastSeen = 0, -- os.time() of the last save, for tips while away (0: never played)
		shelf = { at = 0 }, -- os.time() the Shelf was last collected (Shelf.luau); 0: never
		upgrades = {}, -- vehicle -> { engine = level, ... } (Config.Upgrades)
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
			slams = 0, -- launch deliveries landed
			smashed = 0, -- things ploughed through on jobs
			geese = 0, -- giant geese helped down
			contracts = 0, -- Hot Contracts won
			bestAir = 0, -- tenths of a second
			goldenFound = 0, -- golden parcels grabbed around the city
		},
		daily = { day = 0, streak = 0 }, -- last claimed day number (os.time() // 86400) and the streak
		passes = {}, -- game pass name -> true (cached; MarketplaceService is checked on join too)
		luckyUntil = 0, -- os.time() when Lucky 15 runs out
		insured = false, -- next delivery pays at least Config.Products.Insurance.floor condition
		starterClaimed = false,
		hunts = {}, -- Special Delivery id -> best stars (Hunts.luau)
		oddities = {}, -- id -> true, the ones they have met (Oddities.luau)
		collection = {}, -- tostring(itemId) -> { n = times delivered, best = best condition }
		history = {}, -- the last Config.HistoryLength runs, newest first
		streak = 0, -- clean deliveries in a row
		districtCounts = {}, -- district -> deliveries
		challenges = { day = 0, list = {} }, -- today's three (src/shared/Daily.luau)
		weekly = { week = 0, list = {} }, -- this week's two quests (Daily.weekly)
		weekCoins = { week = 0, coins = 0 }, -- coins earned this week (the weekly leaderboard)
		receipts = {}, -- developer product receipt ids already granted, newest last (capped)
		-- v2: the career (src/shared/Career.luau). Read by steps 12-18; saved from now so the format is settled.
		tier = 1,
		licences = {}, -- tostring(tier) -> true once bought
		-- the company (Company.luau). name passes TextFilter before it's stored. crew: { id, xp = minutes worked, v = vehicle }.
		-- till: coins they've made since the last payday; at: os.time() they were last paid up to; seed: moves on with each hire
		company = { name = "", colour = "", crew = {}, till = 0, at = 0, seed = 0 },
		buildings = {}, -- landmark id -> true
		depot = { decor = {} }, -- placed decorations (Caps.decor)
		prestige = { runs = 0, stars = 0, perks = {}, market = "Hubtown", stamps = {} }, -- going global
		place = "Hubtown", -- where they were last (one save across every place)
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

-- Brings a stored save up to VERSION, one step at a time. `tierOf` maps a vehicle id to its career tier.
-- A save with no version is brand new (every v1 save stored one): reconcile fills it in.
-- Returns false for a save from a newer version than this server knows: it must not be played or written.
function Profile.migrate(data: { [string]: any }, tierOf: { [string]: number }): boolean
	local v = data.version
	if v == nil then
		return true
	end
	if v > Profile.VERSION then
		return false
	end
	if v < 2 then
		-- v1 -> v2: start the career at the highest tier their vehicles already reach, licences included,
		-- so nobody loses a vehicle they bought. (Promotion stars become Global Stars in step 18, not here.)
		local tier = 1
		for id, owned in data.vehicles or {} do
			if owned then
				tier = math.max(tier, tierOf[id] or 1)
			end
		end
		data.tier = tier
		data.licences = {}
		for t = 2, tier do
			data.licences[tostring(t)] = true
		end
		data.version = 2
	end
	if v < 3 then
		-- v2 -> v3: upgrades used to work on every vehicle; now each has its own. They keep what they paid for on
		-- every vehicle they own.
		local shared, each = data.upgrades or {}, {}
		for id, owned in data.vehicles or {} do
			if owned then
				each[id] = table.clone(shared)
			end
		end
		data.upgrades = each
		data.version = 3
	end
	if v < 4 then
		-- v3 -> v4: promotion stars become Global Stars, one for one; the highest level so far is kept
		data.prestige = data.prestige or {}
		data.prestige.stars = (data.prestige.stars or 0) + (data.rank or 0)
		data.rank, data.peak, data.buildings = 0, data.level or 1, {}
		data.version = 4
	end
	return true
end

-- Makes a save fit under BUDGET: drops old history, then old receipts. `encode` turns it into the stored
-- JSON. Returns the final size and whether it fits under LIMIT.
function Profile.fit(data: { [string]: any }, encode: (any) -> string): (number, boolean)
	local size = #encode(data)
	if size > Profile.BUDGET and data.history then
		while #data.history > 3 do
			table.remove(data.history)
		end
		size = #encode(data)
	end
	if size > Profile.BUDGET and data.receipts then
		while #data.receipts > 10 do
			table.remove(data.receipts, 1)
		end
		size = #encode(data)
	end
	return size, size <= Profile.LIMIT
end

-- Whether a capped list (Caps key) has room for one more.
function Profile.canAdd(list: { any }, cap: string): boolean
	local n = 0
	for _ in list do
		n += 1
	end
	return n < Profile.Caps[cap]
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
