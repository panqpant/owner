-- Saving and loading players' progress (DataStore), with session locking so two servers never
-- overwrite each other when a player hops, retries on errors, autosave, and a save on shutdown.
-- In Studio without "Enable Studio Access to API Services", progress lasts for the session only.

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Profile = require(script.Parent.Profile)
local Career = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("Career"))
local HttpService = game:GetService("HttpService")

-- vehicle id -> career tier, for the v1 -> v2 migration
local tierOf: { [string]: number } = {}
for t, tier in Career.Tiers do
	for _, v in tier.vehicles do
		tierOf[v.id] = t
	end
end

local function encode(t: any): string
	return HttpService:JSONEncode(t)
end

local LIVE_STORE = "Couriers_v1"
-- Studio testing: workspace attribute TestSave = true plays on a save of its own, for real (loading, saving, time away).
-- It starts as a copy of the player's live save, or with FreshPlayer = true as well, as a new player's.
local TEST = RunService:IsStudio() and workspace:GetAttribute("TestSave") == true
local STORE_NAME = if TEST then "Couriers_test" else LIVE_STORE
local LOCK_SECONDS = 600 -- a lock older than this is from a server that died: take it over
local AUTOSAVE_SECONDS = 120
local RETRIES = 4

local Data = {}

local profiles: { [Player]: { [string]: any } } = {}
local loading: { [Player]: boolean } = {}
-- Players whose save couldn't be loaded: they play on a fresh profile that must never be written
-- over their real one.
local noSave: { [Player]: boolean } = {}
local store: DataStore? = nil
local offline = false

do
	local ok, result = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	if ok then
		store = result
	else
		offline = true
		warn("DataStore unavailable, progress won't save this session:", result)
	end
end

local function key(player: Player): string
	return "player_" .. player.UserId
end

-- Studio without "Enable Studio Access to API Services": no save will ever work, so don't keep trying.
local function noApiAccess(err: string): boolean
	return string.find(err, "API Services") ~= nil or string.find(err, "StudioAccessToApisNotAllowed") ~= nil
end

-- Calls fn up to RETRIES times with a growing wait. Returns ok, result.
local function retry<T>(fn: () -> T): (boolean, T | string)
	local lastErr = ""
	for attempt = 1, RETRIES do
		local ok, result = pcall(fn)
		if ok then
			return true, result
		end
		lastErr = tostring(result)
		if noApiAccess(lastErr) then
			return false, lastErr -- Studio without API access: retrying won't help
		end
		task.wait(attempt * 1.5)
	end
	return false, lastErr
end

-- Loads (or creates) a player's save and locks it to this server. Yields. Returns the live profile.
function Data.load(player: Player): { [string]: any }
	if profiles[player] then
		return profiles[player]
	end
	loading[player] = true
	local profile: { [string]: any }? = nil
	-- Studio testing: workspace attribute FreshPlayer = true plays as a brand-new player and never touches the save.
	-- FreshTier = their career tier, with everything below it owned and plenty of coins.
	-- FreshXp = lifetime XP to start that player on, for trying the late game (about 160 jobs, everything open to them).
	local fresh = RunService:IsStudio() and workspace:GetAttribute("FreshPlayer") == true
	local copied: any = nil
	if TEST and not fresh then
		pcall(function()
			copied = DataStoreService:GetDataStore(LIVE_STORE):GetAsync(key(player)) -- read only
		end)
	end
	if store and not offline and (TEST or not fresh) then
		for _ = 1, 6 do -- if another server still holds the lock (the player just hopped), give it time to save
			local lockedElsewhere = false
			local ok, result = retry(function()
				return (store :: DataStore):UpdateAsync(key(player), function(saved)
					lockedElsewhere = false -- UpdateAsync may run this more than once
					local data = saved or copied or {}
					if data == copied then
						data.lock = nil
					end
					if not Profile.lockOk(data.lock, game.JobId, os.time(), LOCK_SECONDS) then
						lockedElsewhere = true
						return nil -- leave it alone
					end
					data.lock = { server = game.JobId, time = os.time() }
					return data
				end)
			end)
			if not ok then
				warn("Couldn't load", player.Name, "- playing without saving:", result)
				-- only Studio without API access turns saving off for everyone; any other error is just this player
				offline = noApiAccess(tostring(result))
				break
			end
			if not lockedElsewhere then
				profile = result :: any
				break
			end
			task.wait(5)
		end
		if not profile and player.Parent then
			-- still locked after ~30 s: the other server is stuck. Take over rather than lock them out.
			local ok, result = retry(function()
				return (store :: DataStore):UpdateAsync(key(player), function(saved)
					local data = saved or {}
					data.lock = { server = game.JobId, time = os.time() }
					return data
				end)
			end)
			if ok then
				profile = result :: any
			end
		end
	end
	if not profile and store and not offline then
		noSave[player] = true -- loading failed: a blank profile must not overwrite their real save
	end
	if profile and not Profile.migrate(profile, tierOf) then
		-- saved by a newer version of the game (a place updated before this one): playing it here and
		-- writing it back would lose whatever the new version added
		noSave[player] = true
		loading[player] = nil
		player:Kick("This server is running an older version of Mailed It! Please rejoin.")
		return Profile.reconcile({}, Profile.default())
	end
	local live = Profile.reconcile(profile or {}, Profile.default())
	local new = fresh and live.deliveries == 0
	local freshXp = if new then workspace:GetAttribute("FreshXp") else nil
	if freshXp then
		live.xp, live.deliveries, live.coins = freshXp, 160, 50000
	end
	local freshTier = if new then workspace:GetAttribute("FreshTier") else nil
	if freshTier then
		live.tier, live.coins = freshTier, 60000000
		for _, id in Career.order do
			live.vehicles[id] = Career.of[id].tier <= freshTier or nil
		end
	end
	live.lock = nil -- the lock lives in the store, not in the game's copy
	loading[player] = nil
	if player.Parent then
		profiles[player] = live
	end
	return live
end

-- Writes the save. `release` drops this server's lock (the player is leaving). Returns whether it saved.
function Data.save(player: Player, release: boolean?): boolean
	local profile = profiles[player]
	if noSave[player] then
		return false -- their real save never loaded: writing this one would wipe it
	end
	if not profile or not store or offline then
		return offline -- nothing to save to in offline Studio, which counts as done
	end
	local wrote = false
	local ok, err = retry(function()
		wrote = false -- UpdateAsync may run the function more than once
		return (store :: DataStore):UpdateAsync(key(player), function(saved)
			if not Profile.lockOk(saved and saved.lock, game.JobId, os.time(), LOCK_SECONDS) then
				return nil -- another server took over (we were stuck): don't overwrite its newer data
			end
			wrote = true
			profile.lastSeen = os.time()
			local out = table.clone(profile)
			out.lock = if release then nil else { server = game.JobId, time = os.time() }
			local size, fits = Profile.fit(out, encode)
			if not fits then
				wrote = false
				warn("Save for", player.Name, "is", size, "bytes, over the limit; not written")
				return nil
			end
			return out
		end)
	end)
	if not ok then
		warn("Couldn't save", player.Name, err)
	end
	return ok and wrote -- "saved" only if something was actually written (purchases rely on it)
end

-- False if this player's real save never loaded (they're on a stand-in profile): don't publish its numbers.
function Data.canSave(player: Player): boolean
	return profiles[player] ~= nil and not noSave[player] and not TEST
end

function Data.get(player: Player): { [string]: any }?
	return profiles[player]
end

-- Yields until the player's save is loaded (or they leave).
function Data.wait(player: Player): { [string]: any }?
	while not profiles[player] and player.Parent do
		task.wait(0.1)
	end
	return profiles[player]
end

-- Coins go through here so the leaderboard number, the save and the lifetime stat all agree.
-- `bought` (Robux packs, codes): into the balance, but not "earned", so money can't top the leaderboards.
function Data.addCoins(player: Player, amount: number, bought: boolean?)
	local profile = profiles[player]
	if not profile then
		return
	end
	profile.coins = math.max(0, profile.coins + amount)
	if amount > 0 and not bought then
		profile.stats.coinsEarned += amount
		local week = math.floor(os.time() / 604800)
		if profile.weekCoins.week ~= week then
			profile.weekCoins = { week = week, coins = 0 } -- a fresh week on the weekly board
		end
		profile.weekCoins.coins += amount
	end
	local stats = player:FindFirstChild("leaderstats")
	local coins = stats and stats:FindFirstChild("Coins") :: IntValue?
	if coins then
		coins.Value = profile.coins
	end
end

-- Studio test panel only: back to a brand-new player's save (written on leave, like any change).
function Data.wipe(player: Player)
	local profile = profiles[player]
	if profile then
		table.clear(profile)
		Profile.reconcile(profile, Profile.default())
	end
end

function Data.bump(player: Player, stat: string, by: number?)
	local profile = profiles[player]
	if profile then
		profile.stats[stat] = (profile.stats[stat] or 0) + (by or 1)
	end
end

Players.PlayerRemoving:Connect(function(player)
	while loading[player] do
		task.wait(0.1) -- don't save over a load that's still in flight
	end
	if profiles[player] then
		Data.save(player, true)
		profiles[player] = nil
		noSave[player] = nil
	elseif store and not offline then
		noSave[player] = nil
		-- left while loading (or kicked for a newer save): the save was never used here, just let go of the lock
		retry(function()
			return (store :: DataStore):UpdateAsync(key(player), function(saved)
				if saved and saved.lock and saved.lock.server == game.JobId then
					saved.lock = nil
					return saved
				end
				return nil
			end)
		end)
	end
end)

game:BindToClose(function()
	if RunService:IsStudio() and offline then
		return
	end
	local pending = 0
	for player in profiles do
		pending += 1
		task.spawn(function()
			Data.save(player, true)
			pending -= 1
		end)
	end
	local started = os.clock()
	while pending > 0 and os.clock() - started < 25 do
		task.wait(0.1)
	end
end)

task.spawn(function()
	while true do
		task.wait(AUTOSAVE_SECONDS)
		for player in profiles do
			task.spawn(Data.save, player)
		end
	end
end)

return Data
