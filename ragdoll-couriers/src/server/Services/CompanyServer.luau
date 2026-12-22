-- The company, live (rules in shared/Company.luau): pays the couriers, breaks them down, sells landmarks and flies their
-- flags, fast travel, and going global. Main.server hands it what it needs (start) and passes on the players' messages.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Career = require(Shared:WaitForChild("Career"))
local Company = require(Shared:WaitForChild("Company"))
local Data = require(script.Parent.Data)
local TextFilter = require(script.Parent.TextFilter)
local remote = require(script.Parent.Net)

local CompanyServer = {}

CompanyServer.COLOURS = { "ff9a2e", "e8443a", "ec4899", "8b5cf6", "3a7bf0", "1fb5a8", "43b85c", "ffd23f" }
local NAME_MAX = 24
local HONK_WAIT = 600 -- seconds between bonuses from honking at the same courier
local HONK_MINUTES = 6 -- what one is worth, in that courier's pay

type Api = {
	board: (player: Player) -> (), -- a fresh job board, if they're between jobs
	address: (player: Player) -> BasePart?, -- somewhere a courier could have broken down
	travel: (player: Player, door: BasePart) -> boolean, -- puts them and their vehicle there
	restart: (player: Player) -> (), -- after going global: level, vehicle and HUD from the new save
}
local api: Api

-- who's stuck at the roadside, and where; and when each player's next breakdown is due
type Trouble = { id: string, at: BasePart, till: number }
local trouble: { [Player]: Trouble } = {}
local nextTrouble: { [Player]: number } = {}
local honked: { [Player]: { [string]: number } } = {}
Players.PlayerRemoving:Connect(function(player)
	trouble[player], nextTrouble[player], honked[player] = nil, nil, nil
end)

local function active(profile: any): boolean
	return profile.tier >= Company.FROM_TIER
end

-- Pays the couriers up to now.
local function settle(player: Player, profile: any)
	local t = trouble[player]
	Company.settle(profile, os.time(), false, t and t.id)
end

-- The till into their pocket. Every delivery does this, so it's part of the rhythm and never a chore.
function CompanyServer.payday(player: Player): number
	local profile = Data.get(player)
	if not profile or not active(profile) then
		return 0
	end
	settle(player, profile)
	local coins = math.floor(profile.company.till)
	profile.company.till -= coins
	Data.addCoins(player, coins)
	return coins
end

---------------------------------------------------------------------------- what everyone can see

local doors: { [string]: BasePart } = {}
local function doorOf(site: any): BasePart?
	if doors[site.id] then
		return doors[site.id]
	end
	local world = workspace:FindFirstChild("World")
	for _, d in if world then world:GetDescendants() else {} do
		if d:IsA("BasePart") and d:GetAttribute("Building") == site.door then
			doors[site.id] = d
			return d
		end
	end
	return nil
end

-- Each landmark flies the flag of the biggest company on the server that owns it (Company.client draws it).
local function flags()
	for _, site in Company.Sites do
		local best, most = nil :: Player?, -1
		for _, player in Players:GetPlayers() do
			local profile = Data.get(player)
			if profile and profile.buildings[site.id] then
				local worth = Company.value(profile)
				if worth > most then
					best, most = player, worth
				end
			end
		end
		local door = best and doorOf(site)
		workspace:SetAttribute(
			"Flag_" .. site.id,
			if best and door then `{best:GetAttribute("Company")}|{best:GetAttribute("CompanyColour")}` else nil
		)
		if door then
			workspace:SetAttribute("FlagAt_" .. site.id, door.Position)
		end
	end
end
Players.PlayerRemoving:Connect(function()
	task.defer(flags)
end)

local function nameOf(player: Player, profile: any): string
	return if profile.company.name ~= "" then profile.company.name else player.DisplayName .. "'s Couriers"
end

-- Their name, colour and crew, as attributes: every client paints the vans from these (Traffic.client).
local function share(player: Player, profile: any)
	if not active(profile) then
		for _, a in { "Company", "CompanyColour", "Crew" } do
			player:SetAttribute(a, nil)
		end
	else
		local ids = {}
		for _, m in profile.company.crew do
			table.insert(ids, m.id)
		end
		player:SetAttribute("Company", nameOf(player, profile))
		player:SetAttribute(
			"CompanyColour",
			if profile.company.colour ~= "" then profile.company.colour else CompanyServer.COLOURS[1]
		)
		player:SetAttribute("Crew", table.concat(ids, ","))
	end
	player:SetAttribute("CompanyOpen", active(profile) or profile.prestige.runs > 0 or profile.prestige.stars > 0)
	player:SetAttribute("Rank", profile.prestige.runs) -- the stars on their name tag
	flags()
end
CompanyServer.share = share

-- What the COMPANY screen shows.
local function send(player: Player, profile: any)
	settle(player, profile)
	local t = trouble[player]
	remote:FireClient(player, "Company", {
		profile = {
			coins = profile.coins,
			level = profile.level,
			tier = profile.tier,
			vehicles = profile.vehicles,
			equipped = profile.equipped,
			upgrades = profile.upgrades,
			company = profile.company,
			buildings = profile.buildings,
			prestige = profile.prestige,
		},
		name = nameOf(player, profile),
		colour = player:GetAttribute("CompanyColour"),
		looking = Company.candidates(profile, os.time() // 86400, player.UserId),
		stuck = t and t.id,
	})
end
CompanyServer.send = send

---------------------------------------------------------------------------- breakdowns and rescues

function CompanyServer.rescueOf(player: Player): Trouble?
	return trouble[player]
end
local function backToWork(player: Player, words: string?)
	local t, profile = trouble[player], Data.get(player)
	if t and profile then
		settle(player, profile) -- (still stuck up to now)
		trouble[player] = nil
		if words then
			remote:FireClient(player, "Phone", { id = t.id, text = words })
		end
	end
	trouble[player] = nil
end
-- They got there and took the parcel on.
function CompanyServer.rescued(player: Player)
	local t, profile = trouble[player], Data.get(player)
	local m = t and profile and Company.member(profile, t.id)
	if m then
		m.xp += 30 * (Company.Traits[Company.byId[m.id].trait].learn or 1) -- they learned something
		backToWork(player, "LEGEND. the parcel's in your box. i owe you one")
	end
end

task.spawn(function()
	while true do
		task.wait(10)
		for _, player in Players:GetPlayers() do
			local profile = Data.get(player)
			if not api or not profile or not active(profile) or #profile.company.crew == 0 then
				continue
			end
			local t, now = trouble[player], os.clock()
			if t and now > t.till then
				backToWork(player, "never mind boss. a nice farmer sorted it")
			elseif not t and now > (nextTrouble[player] or 0) then
				if nextTrouble[player] then
					local id = Company.breakdown(profile, math.random)
					local at = api.address(player)
					if id and at then
						settle(player, profile) -- paid up to the moment it went wrong
						trouble[player] = { id = id, at = at, till = now + 480 }
						remote:FireClient(player, "Phone", { id = id, text = Company.byId[id].help, trouble = true })
						api.board(player)
					end
				end
				nextTrouble[player] = now
					+ (if nextTrouble[player] then math.random(420, 660) else math.random(120, 200))
			end
		end
	end
end)

---------------------------------------------------------------------------- joining, and what the player asks for

-- On joining: what the couriers earned while they were out. Returns it (already paid).
function CompanyServer.joined(player: Player, profile: any): number
	-- anything the save has that the game no longer does would break every sum
	local crew = {}
	for _, m in profile.company.crew do
		if Company.byId[m.id] then
			table.insert(crew, m)
		end
	end
	profile.company.crew = crew
	share(player, profile)
	if not active(profile) then
		return 0
	end
	Company.settle(profile, os.time(), true)
	return CompanyServer.payday(player)
end

local busy: { [Player]: boolean } = {} -- one thing at a time: naming waits on Roblox's filter
Players.PlayerRemoving:Connect(function(player)
	busy[player] = nil
end)

local ACTIONS: { [string]: (Player, any, any) -> boolean? } = {
	Hire = function(player, profile, id)
		local price = Company.hirePrice(profile)
		local looking = Company.candidates(profile, os.time() // 86400, player.UserId)
		if not active(profile) or not price or profile.coins < price or not table.find(looking, id) then
			return false
		end
		settle(player, profile)
		Data.addCoins(player, -price)
		table.insert(profile.company.crew, { id = id, xp = 0, v = Company.freeVehicle(profile) or "" })
		profile.company.seed += 1
		remote:FireClient(player, "Phone", { id = id, text = "FIRST DAY!! where do i sit" })
		return true
	end,
	LetGo = function(player, profile, id)
		for k, m in profile.company.crew do
			if m.id == id then
				settle(player, profile)
				table.remove(profile.company.crew, k)
				if trouble[player] and trouble[player].id == id then
					trouble[player] = nil
				end
				return true
			end
		end
		return false
	end,
	Assign = function(player, profile, arg) -- { courier, vehicle }: whoever has it swaps
		if type(arg) ~= "table" then
			return false
		end
		local m = Company.member(profile, arg[1])
		if not m or not profile.vehicles[arg[2]] or arg[2] == profile.equipped then
			return false
		end
		settle(player, profile)
		for _, other in profile.company.crew do
			if other.v == arg[2] then
				other.v = m.v
			end
		end
		m.v = arg[2]
		return true
	end,
	BestFit = function(player, profile)
		settle(player, profile)
		Company.bestFit(profile)
		return true
	end,
	CompanyColour = function(_, profile, hex)
		if not table.find(CompanyServer.COLOURS, hex) then
			return false
		end
		profile.company.colour = hex
		return true
	end,
	CompanyName = function(player, profile, text)
		local name = TextFilter.name(player, text, NAME_MAX)
		if not name or string.find(name, "#", 1, true) then
			remote:FireClient(player, "Lost", "That name can't be used. Try another")
			return false
		end
		profile.company.name = string.gsub(name, "|", "")
		return true
	end,
	BuySite = function(player, profile, id)
		local ok = Company.canBuySite(profile, id)
		if not ok then
			return false
		end
		settle(player, profile)
		local site = Company.siteById[id]
		Data.addCoins(player, -site.price)
		profile.buildings[id] = true
		for _, other in Players:GetPlayers() do
			if other ~= player then -- (they're looking at it)
				remote:FireClient(
					other,
					"Announce",
					{ text = `{nameOf(player, profile)} bought {site.name}!`, rarity = "Legendary" }
				)
			end
		end
		return true
	end,
	BuyPerk = function(player, profile, id)
		local ok, price = Company.canBuyPerk(profile, id)
		if not ok then
			return false
		end
		settle(player, profile)
		profile.prestige.stars -= price :: number
		profile.prestige.perks[id] = (profile.prestige.perks[id] or 0) + 1
		return true
	end,
	GoGlobal = function(player, profile, market)
		if not Company.canGoGlobal(profile) or not table.find(Company.offers(profile), market) then
			return false
		end
		CompanyServer.payday(player)
		local worth, name = Company.value(profile), nameOf(player, profile)
		local stars = Company.goGlobal(profile, market)
		trouble[player] = nil
		share(player, profile)
		api.restart(player)
		remote:FireClient(
			player,
			"Global",
			{ worth = worth, stars = stars, market = market, run = profile.prestige.runs }
		)
		remote:FireAllClients("Announce", { text = `{name} sold up and moved to {market}!`, rarity = "Mythic" })
		return nil -- the ceremony is the reply, not the COMPANY screen
	end,
	Travel = function(player, profile, id)
		local site = Company.siteById[id]
		local door = site and profile.buildings[id] and doorOf(site)
		if door then
			api.travel(player, door)
		end
		return nil
	end,
}

-- One of the players' messages. Returns whether it was one of ours.
function CompanyServer.handle(player: Player, kind: string, arg: any): boolean
	local profile = Data.get(player)
	if kind == "GetCompany" then
		if profile then
			send(player, profile)
		end
		return true
	elseif kind == "HonkAt" then
		local m = profile and type(arg) == "string" and Company.member(profile, arg)
		local waits = honked[player] or {}
		honked[player] = waits
		if
			m
			and (not trouble[player] or trouble[player].id ~= arg)
			and os.clock() - (waits[arg] or -math.huge) >= HONK_WAIT
		then
			waits[arg] = os.clock()
			profile.company.till += Company.rate(profile, m) * HONK_MINUTES
			remote:FireClient(
				player,
				"Phone",
				{ id = arg, text = "BEEP BEEP BOSS!! waving with both hands", honk = true }
			)
		end
		return true
	elseif not ACTIONS[kind] then
		return false
	end
	if profile and not busy[player] then
		busy[player] = true
		local ok, changed = pcall(ACTIONS[kind], player, profile, arg)
		busy[player] = nil
		if not ok then
			warn("Company:", kind, changed)
		elseif changed ~= nil and player.Parent then
			share(player, profile)
			send(player, profile)
		end
	end
	return true
end

function CompanyServer.start(given: Api)
	api = given
end

return CompanyServer
