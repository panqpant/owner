-- Game passes and developer products. Every purchase is granted exactly once: receipt ids are kept in
-- the save, and Roblox is only told a purchase went through once the save that records it has
-- succeeded (otherwise Roblox retries later, and the stored receipt stops a double grant).
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Crate = require(Shared.Crate)
local Data = require(script.Parent.Data)
local Profile = require(script.Parent.Profile)
local remote = require(script.Parent.Net)

local Store = {}

-- Main fills these in for products that touch the game world (boost, banana). Each returns true if granted.
Store.handlers = {} :: { [string]: (player: Player) -> boolean }

function Store.hasPass(player: Player, key: string): boolean
	local profile = Data.get(player)
	return profile ~= nil and profile.passes[key] == true
end

-- Checks Roblox for passes bought outside the game (or on another server) and remembers them.
function Store.refreshPasses(player: Player)
	local profile = Data.get(player)
	if not profile then
		return
	end
	for key, pass in Config.Passes do
		if pass.id ~= 0 and not profile.passes[key] then
			local ok, owns = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, pass.id)
			if ok and owns then
				profile.passes[key] = true
			end
		end
		player:SetAttribute("Pass_" .. key, profile.passes[key] == true) -- for the client (e.g. Foam Packing)
	end
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, passId, purchased)
	if not purchased then
		return
	end
	local profile = Data.get(player)
	for key, pass in Config.Passes do
		if pass.id == passId and profile then
			profile.passes[key] = true
			player:SetAttribute("Pass_" .. key, true)
			remote:FireClient(player, "Bonus", pass.name .. " unlocked!")
		end
	end
end)

local function grant(player: Player, key: string, profile: { [string]: any }): boolean
	local product = Config.Products[key]
	if product.coins and key ~= "StarterPack" and key ~= "Crate" then
		Data.addCoins(player, product.coins, true)
		remote:FireClient(player, "Bonus", "+" .. product.coins .. " coins!")
		return true
	elseif key == "StarterPack" then
		Data.addCoins(player, product.coins, true)
		if not profile.starterClaimed then
			profile.starterClaimed = true
			profile.vehicles.EBike = true
		end
		remote:FireClient(player, "Bonus", "Starter Pack opened!")
		return true
	elseif key == "Crate" then
		local prize = Crate.roll(math.random())
		if prize.vehicle and not profile.vehicles[prize.vehicle] then
			profile.vehicles[prize.vehicle] = true
			remote:FireClient(player, "Bonus", "JACKPOT! " .. Config.Vehicles[prize.vehicle].name .. "!")
		else
			Data.addCoins(player, prize.coins, true)
			remote:FireClient(player, "Bonus", "Crate: +" .. prize.coins .. " coins!")
		end
		return true
	elseif key == "Insurance" then
		profile.insured = true
		remote:FireClient(player, "Bonus", "Insured for your next delivery")
		return true
	elseif key == "LuckyHour" then
		profile.luckyUntil = math.max(profile.luckyUntil, os.time()) + product.seconds
		remote:FireClient(player, "Bonus", "Lucky! Double coins for 15 minutes")
		return true
	end
	local handler = Store.handlers[key]
	return handler ~= nil and handler(player)
end

MarketplaceService.ProcessReceipt = function(receipt)
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	local profile = player and Data.get(player)
	if not player or not profile then
		return Enum.ProductPurchaseDecision.NotProcessedYet -- Roblox retries when they're next in a game
	end
	local id = tostring(receipt.PurchaseId)
	if not Profile.hasReceipt(profile, id) then
		local key
		for k, product in Config.Products do
			if product.id == receipt.ProductId then
				key = k
			end
		end
		if not key or Config.Products[key].disabled or not grant(player, key, profile) then
			return Enum.ProductPurchaseDecision.NotProcessedYet
		end
		Profile.addReceipt(profile, id)
	end
	if not Data.save(player) then
		return Enum.ProductPurchaseDecision.NotProcessedYet -- the receipt is in memory, so a retry won't double it
	end
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

-- What the store screen needs: ids and names (the client prompts the purchase), and owned passes.
function Store.catalogue(player: Player)
	local profile = Data.get(player)
	local passes, products = {}, {}
	-- everything is listed; one not on sale yet (id 0: not created on the Creator Dashboard) shows as SOON
	for key, p in Config.Passes do
		table.insert(passes, {
			key = key,
			id = p.id,
			name = p.name,
			blurb = p.blurb,
			owned = profile and profile.passes[key] == true,
			soon = p.id == 0,
		})
	end
	for key, p in Config.Products do
		if not p.disabled then
			table.insert(products, { key = key, id = p.id, name = p.name, blurb = p.blurb or "", soon = p.id == 0 })
		end
	end
	-- the coin packs (Cash*) first, smallest to largest (by name "10,000" came before "4,000"), then the rest by name
	local function rank(p): number
		local product = Config.Products[p.key]
		return if product and string.sub(p.key, 1, 4) == "Cash" then product.coins else math.huge
	end
	local byName = function(a, b)
		local ra, rb = rank(a), rank(b)
		if ra ~= rb then
			return ra < rb
		end
		return a.name < b.name
	end
	table.sort(passes, byName)
	table.sort(products, byName)
	return { passes = passes, products = products, odds = Config.CrateOdds }
end

return Store
