-- Sends players between the game's places (Config.Places). Unused while every city is in the one big world.
-- Every place shares one DataStore, so the save travels with them: it's written here first, and PlayerRemoving (Data.luau) writes it again and releases
-- the lock as they leave. The next place's Data.load waits for that lock.
-- Teleports don't run in Studio: test in a private live server.
-- From the live server console: require(game.ServerScriptService.Server.Services.Travel).go(player, "Moon")

local Players = game:GetService("Players")
local TeleportService = game:GetService("TeleportService")

local Config = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("Config"))
local Data = require(script.Parent.Data)

local Travel = {}

-- The place this server is (its Config.Places name), or "Hubtown" while place ids aren't filled in.
function Travel.here(): string
	for name, id in Config.Places do
		if id ~= 0 and id == game.PlaceId then -- 0 is "not created yet" (and an unpublished place's id)
			return name
		end
	end
	return "Hubtown"
end

-- Teleports `player` to the place called `place`. Yields. Returns whether the teleport started.
function Travel.go(player: Player, place: string): (boolean, string?)
	local id = Config.Places[place]
	if not id or id == 0 then
		return false, "no such place yet"
	end
	if id == game.PlaceId then
		return false, "already here"
	end
	local profile = Data.get(player)
	if not profile or not Data.canSave(player) then
		return false, "save not loaded" -- travelling would leave their progress behind
	end
	profile.place = place
	if not Data.save(player) then
		return false, "couldn't save first"
	end
	for attempt = 1, 3 do
		local ok, err = pcall(function()
			TeleportService:TeleportAsync(id, { player })
		end)
		if ok then
			return true
		end
		warn("Teleport to", place, "failed (attempt", attempt, "):", err)
		task.wait(attempt * 2)
	end
	profile.place = Travel.here() -- still here
	return false, "teleport failed"
end

-- A teleport that fails after it started (the place is full or down) leaves them here.
TeleportService.TeleportInitFailed:Connect(function(player, result, message)
	warn("Teleport failed for", player.Name, result, message)
	local profile = Data.get(player)
	if profile and player.Parent == Players then
		profile.place = Travel.here()
	end
end)

return Travel
