-- Ragdoll Couriers (server): jobs, crashes, parcel damage, payouts, pedestrians' effects on all of it.
-- The client only steers and reports pedestrian contact; everything worth money is decided here.
-- Note: the scooter is simulated on the rider's device, so a cheater can fake a smooth ride. The server
-- checks what it can see (speeds, times, distances).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Formula = require(Shared.Formula)
local Handling = require(Shared.Handling)
local Offers = require(Shared.Offers)
local Progress = require(Shared.Progress)
local Shop = require(Shared.Shop)
local WalkMath = require(Shared.WalkMath)
local VehicleSpecs = require(Shared.VehicleSpecs)
local ParcelSpecs = require(Shared.ParcelSpecs)
local Items = require(Shared.Items)
local Bonuses = require(Shared.Bonuses)
local Daily = require(Shared.Daily)
local Services = script.Parent:WaitForChild("Services")
local remote = require(Services.Net)
local Data = require(Services.Data)
local Store = require(Services.Store)
require(Services.Leaderboard) -- keeps the Hub's leaderboard board up to date
local World = require(Services.World)
local Actors = require(Services.Actors)
local Vehicles = require(Services.Vehicles)
local Ragdoll = require(Services.Ragdoll)
local parcelsFolder, part, DEPOT_Z, zoneCFrame, dropZoneAt, zones, citySpawn, walks, cityMode, flatDistance, friendly, pickAddress, pickWalk =
	World.parcelsFolder,
	World.part,
	World.DEPOT_Z,
	World.zoneCFrame,
	World.dropZoneAt,
	World.zones,
	World.citySpawn,
	World.walks,
	World.cityMode,
	World.flatDistance,
	World.friendly,
	World.pickAddress,
	World.pickWalk
local actors, actorData, addActor, removeActor, actorPos, getawayRoute =
	Actors.actors, Actors.actorData, Actors.addActor, Actors.removeActor, Actors.actorPos, Actors.getawayRoute
local rigRagdoll, setRagdoll = Ragdoll.rigRagdoll, Ragdoll.setRagdoll
type Actor = Actors.Actor

---------------------------------------------------------------------------- state

type Job = {
	itemId: number,
	district: string?,
	from: string,
	to: string,
	startedAt: number,
	crashed: boolean,
	distance: number,
	zone: BasePart,
	label: string,
	kind: string, -- "address" or "customer"
	customer: Actor?,
	ownZone: boolean, -- a city zone made for this job (destroyed with it)
	nearMisses: number,
	pay: number,
	tainted: boolean?, -- the vehicle moved faster than it can: the job pays nothing
}
type Offer = {
	itemId: number,
	needs: string?, -- a vehicle other than the one they're on, if this job needs one
	district: string?,
	kind: string, -- "address" or "customer"
	address: BasePart?,
	walk: any?, -- WalkMath.Walk for a customer
	to: string, -- test road: "depot" or "house"
	label: string,
	distance: number,
	pay: number,
}
type State = {
	vehicle: Model?,
	parcel: BasePart?,
	condition: number,
	job: Job?,
	offers: { Offer }?,
	lastStop: string, -- test road: where the last job ended ("depot" or "house")
	lastV: Vector3,
	lastParcelV: Vector3,
	tiltSince: number?,
	ragdolled: boolean,
	detachedAt: number?,
	lastPos: Vector3?,
	lastPosAt: number,
	thief: Actor?,
	lastPedHit: number,
	lastNearMiss: number,
	lastReroll: number?,
	airSince: number?, -- stunts: when the vehicle left the ground
	lastStunt: number?,
}
local states: { [Player]: State } = {}

local function seatOf(state: State): Seat?
	return state.vehicle and state.vehicle:FindFirstChild("Seat") :: Seat?
end

local function parcelAttached(state: State): boolean
	local parcel = state.parcel
	return parcel ~= nil and (parcel:FindFirstChild("AlignPosition") :: AlignPosition).Enabled
end

local function attachParcel(state: State)
	local parcel, vehicle = state.parcel, state.vehicle
	if not parcel or not vehicle or not vehicle.PrimaryPart then
		return
	end
	local anchor = vehicle.PrimaryPart:FindFirstChild("ParcelAnchor") :: Attachment
	parcel.CFrame = anchor.WorldCFrame
	parcel.AssemblyLinearVelocity = vehicle.PrimaryPart.AssemblyLinearVelocity
	local ap = parcel:FindFirstChild("AlignPosition") :: AlignPosition
	local ao = parcel:FindFirstChild("AlignOrientation") :: AlignOrientation
	ap.Attachment1, ao.Attachment1 = anchor, anchor
	ap.Enabled, ao.Enabled = true, true
	state.detachedAt = nil
	state.lastParcelV = parcel.AssemblyLinearVelocity
end

local function detachParcel(state: State)
	local parcel = state.parcel
	if parcel and parcelAttached(state) then
		(parcel:FindFirstChild("AlignPosition") :: AlignPosition).Enabled = false
		(parcel:FindFirstChild("AlignOrientation") :: AlignOrientation).Enabled = false
		state.detachedAt = os.clock()
	end
end

-- In game a finish is a Roblox material, and a colour (the colourway, or the finish's own colour).
-- Plain Classic keeps the model's painted look. The icons show the full rendered finish.
local FINISH_COLOUR = {
	Neon = "39ff88",
	Frosted = "cfeaff",
	Candy = "ff7fb6",
	Camo = "5b6b3a",
	Chrome = "d8dce4",
	Golden = "ffb22e",
	Galaxy = "3b2a6b",
	Rainbow = "ff5fd2",
}
local function styleParcel(parts: { BasePart }, item: Items.Item)
	if item.finish.id == "Plain" and item.colour.id == "Classic" then
		return
	end
	local hex = item.colour.hex or FINISH_COLOUR[item.finish.id]
	for _, d in parts do
		local sa = d:FindFirstChildOfClass("SurfaceAppearance")
		if sa then
			sa:Destroy() -- the painted texture would hide the finish
		end
		d.Material = (Enum.Material :: any)[Items.MATERIALS[item.finish.id]]
		if hex then
			d.Color = Color3.fromHex(hex)
		end
	end
end

local function makeParcel(player: Player, state: State, itemId: number)
	if state.parcel then
		state.parcel:Destroy()
	end
	local item = Items.get(itemId) :: Items.Item
	local parcelId = item.base.id
	local p = part({
		Name = player.Name,
		Size = ParcelSpecs[parcelId],
		Color = Color3.fromHex("c69c6d"), -- cardboard, until the model is imported
		Parent = parcelsFolder,
	})
	p.Anchored = false
	p.CustomPhysicalProperties = PhysicalProperties.new(0.4, 0.5, 0.1)
	-- the imported model rides on the physics box (same size: both come from the Blender parcel)
	local assets = ServerStorage:FindFirstChild("CityAssets")
	local template = assets and assets:FindFirstChild("Parcel_" .. parcelId)
	local shown: { BasePart } = { p }
	if template and template:IsA("Model") then
		shown = {}
		local look = template:Clone()
		local box = look:GetBoundingBox()
		for _, d in look:GetDescendants() do
			if d:IsA("BasePart") then
				d.CFrame = p.CFrame * box:ToObjectSpace(d.CFrame)
				d.Anchored, d.CanCollide, d.CanQuery, d.CanTouch, d.Massless = false, false, false, false, true
				d.Parent = p
				local w = Instance.new("WeldConstraint")
				w.Part0, w.Part1 = p, d
				w.Parent = d
				table.insert(shown, d)
			end
		end
		look:Destroy()
		p.Transparency = 1
	end
	styleParcel(shown, item)
	p:SetAttribute("ItemId", itemId)
	p:SetAttribute("Condition", 100)
	local a0 = Instance.new("Attachment")
	a0.Parent = p
	-- Soft hold: the parcel lags and shifts in the box instead of being glued in.
	local ap = Instance.new("AlignPosition")
	ap.Attachment0 = a0
	local profile = Data.get(player)
	ap.MaxForce = p:GetMass() * workspace.Gravity * 8 * Handling.hold(profile and profile.upgrades)
	ap.Responsiveness = 25
	ap.Enabled = false
	ap.Parent = p
	local ao = Instance.new("AlignOrientation")
	ao.Attachment0 = a0
	ao.MaxTorque = p:GetMass() * 400
	ao.Responsiveness = 20
	ao.Enabled = false
	ao.Parent = p
	state.parcel = p
	state.condition = 100
	attachParcel(state)
	p:SetNetworkOwner(player)
end

local function endJobExtras(state: State)
	local job = state.job
	if job and job.customer then
		removeActor(job.customer)
	end
	if job and job.ownZone then
		job.zone:Destroy()
	end
	if state.thief then
		removeActor(state.thief)
		state.thief = nil
	end
end

-- Three jobs to choose from: parcels this player can carry, to addresses (or a customer on foot).
local function makeOffers(player: Player, state: State)
	endJobExtras(state)
	state.job = nil
	if state.parcel then
		state.parcel:Destroy()
		state.parcel = nil
	end
	local profile = Data.get(player)
	local body = state.vehicle and state.vehicle.PrimaryPart
	if not profile or not body then
		return
	end
	local riding = body:GetAttribute("Vehicle") or "Scooter"
	local month = (os.date("!*t") :: any).month
	local fromPos = body.Position
	local open = Progress.districts(profile.level)
	local offers: { Offer } = {}
	local count = Config.OffersPerBoard + (if Store.hasPass(player, "ExtraOffer") then 1 else 0)
	local items = Offers.board(profile.level, month, riding, count, math.random)
	if profile.deliveries == 0 then
		items[1] = Items.find(Config.FirstParcel, "Plain", "Classic") -- everyone's first job is a plain pillow
	end
	for k, item in items do
		local offer: Offer = { itemId = item.id, kind = "address", to = "", label = "", distance = 0, pay = 0 }
		if not Offers.canCarry(item, riding) then
			offer.needs = Offers.needs(item)
		end
		if cityMode then
			if k == count and #walks > 0 and math.random() < Config.CustomerOfferChance then
				local walk = pickWalk(fromPos, open)
				offer.kind, offer.walk, offer.district = "customer", walk, walk.district
				offer.label = "Customer on foot, " .. walk.district
				offer.distance = flatDistance(WalkMath.at(walk, walk.length / 2), fromPos)
			else
				local address = pickAddress(fromPos, open)
				offer.address = address
				offer.district = address:GetAttribute("District") :: string?
				offer.label = friendly(address:GetAttribute("Building") :: string?)
					.. ", "
					.. tostring(address:GetAttribute("District") or "City")
				offer.distance = flatDistance(address.Position, fromPos)
			end
		else
			offer.to = if state.lastStop == "depot" then "house" else "depot"
			offer.label = if offer.to == "house" then "House" else "Depot"
			offer.distance = (zones[offer.to].Position - zones[state.lastStop].Position).Magnitude
		end
		offer.pay = Offers.pay(item, offer.distance)
		table.insert(offers, offer)
	end
	state.offers = offers
	local board = {}
	for k, o in offers do
		local item = Items.get(o.itemId) :: Items.Item
		board[k] = {
			itemId = o.itemId,
			name = item.name,
			rarity = item.rarity,
			label = o.label,
			pay = o.pay,
			kind = o.kind,
			fragile = item.base.fragility >= 1,
			tags = Items.tags(item),
			distance = math.floor(o.distance / 3.6),
			needs = o.needs, -- nil: your vehicle can take it
			needsName = o.needs and Config.Vehicles[o.needs].name,
			owned = o.needs ~= nil and profile.vehicles[o.needs] == true, -- tap switches you into it
			featured = item.base.id == Bonuses.featured(math.floor(os.time() / 86400), Items.spec.bases),
			new = profile.collection[tostring(o.itemId)] == nil,
			event = (Bonuses.event((os.date("!*t") :: any).month, item.base.id) or {}).name,
		}
	end
	remote:FireClient(player, "Offers", board)
end

local function startJob(player: Player, state: State, offer: Offer)
	endJobExtras(state)
	local body = state.vehicle and state.vehicle.PrimaryPart
	local fromPos = if body then body.Position else Vector3.zero
	local job: Job = {
		itemId = offer.itemId,
		district = offer.district,
		from = state.lastStop,
		to = offer.to,
		startedAt = os.clock(),
		crashed = false,
		distance = offer.distance,
		zone = zones.depot,
		label = offer.label,
		kind = offer.kind,
		ownZone = false,
		nearMisses = 0,
		pay = offer.pay,
	}
	if cityMode then
		local zone = dropZoneAt("Zone_" .. player.Name, fromPos)
		job.zone, job.ownZone = zone, true
		if offer.kind == "customer" then
			local walk = offer.walk
			job.customer = addActor(
				"customer",
				walk,
				Config.CustomerSpeed,
				math.random() * walk.length,
				if math.random() < 0.5 then 1 else -1,
				false
			)
			zone.Size = Vector3.new(0.4, 16, 16)
			zone.CFrame = zoneCFrame(actorPos(job.customer :: Actor))
		else
			zone.CFrame = zoneCFrame((offer.address :: BasePart).Position)
		end
		job.to = offer.kind
	else
		job.zone = zones[offer.to]
	end
	state.job = job
	state.offers = nil
	makeParcel(player, state, offer.itemId)
	local item = Items.get(offer.itemId) :: Items.Item
	remote:FireClient(player, "Job", {
		itemId = offer.itemId,
		name = item.name,
		rarity = item.rarity,
		fragile = item.base.fragility >= 1,
		to = job.to,
		label = job.label,
		kind = job.kind,
		zone = job.zone,
		pay = job.pay,
		par = job.distance / Config.ParSpeed,
	})
end

local function placeVehicle(state: State, at: CFrame)
	local vehicle = state.vehicle
	if vehicle and vehicle.PrimaryPart then
		vehicle:PivotTo(at)
		vehicle.PrimaryPart.AssemblyLinearVelocity = Vector3.zero
		vehicle.PrimaryPart.AssemblyAngularVelocity = Vector3.zero
		state.lastV = Vector3.zero
		state.lastPos = nil
	end
end

local function sitDown(player: Player, state: State)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local seat = seatOf(state)
	if humanoid and seat and humanoid.Health > 0 then
		seat.Disabled = false
		seat:Sit(humanoid)
	end
end

local function crash(player: Player, state: State, velocity: Vector3)
	if state.ragdolled then
		return
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local seat = seatOf(state)
	if not character or not humanoid or not seat then
		return
	end
	state.ragdolled = true
	Data.bump(player, "crashes")
	state.tiltSince = nil
	if state.job then
		state.job.crashed = true
	end
	local weldToSeat = seat:FindFirstChild("SeatWeld")
	if weldToSeat then
		weldToSeat:Destroy()
	end
	seat.Disabled = true
	humanoid.Sit = false
	setRagdoll(character, true)
	local fling = velocity * 0.9 + Vector3.new(0, Config.LaunchUp, 0)
	remote:FireClient(player, "Ragdoll", fling)
	-- Wipeout: follow the flying rider and score how far and how high they went.
	local flight = { from = nil :: Vector3?, far = 0, high = 0 }
	local onJob = state.job ~= nil
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < Config.RagdollSeconds and states[player] == state and state.ragdolled do
			local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root then
				flight.from = flight.from or root.Position
				local d = root.Position - (flight.from :: Vector3)
				flight.far = math.max(flight.far, (d * Vector3.new(1, 0, 1)).Magnitude)
				flight.high = math.max(flight.high, d.Y)
			end
			task.wait(0.1)
		end
	end)
	if state.parcel and parcelAttached(state) then
		detachParcel(state)
		state.parcel.AssemblyLinearVelocity = fling + Vector3.new(math.random(-8, 8), 6, math.random(-8, 8))
		if cityMode and #walks > 0 and not state.thief and math.random() < Config.ThiefChance then
			task.delay(1.2, function() -- once the parcel has landed
				local parcel, body = state.parcel, state.vehicle and state.vehicle.PrimaryPart
				if
					states[player] ~= state
					or state.thief
					or not state.job
					or not parcel
					or not body
					or parcelAttached(state)
				then
					return
				end
				local route = getawayRoute(parcel.Position, body.Position)
				if not route then
					return
				end
				state.thief = addActor("thief", route, Config.ThiefSpeed, 0, 1, true)
				parcel.Anchored = true -- carried over the thief's head from here (see the Heartbeat)
				remote:FireClient(player, "Lost", "THIEF! Catch them!")
			end)
		end
	end

	task.delay(Config.RagdollSeconds, function()
		if states[player] ~= state or player.Character ~= character then
			return
		end
		setRagdoll(character, false)
		remote:FireClient(player, "Recover")
		local metres, coins = Bonuses.wipeout(flight.far, flight.high, onJob)
		local profile = Data.get(player)
		if profile and metres >= Config.Wipeout.minMetres then
			local best = metres > profile.stats.bestWipeout
			profile.stats.bestWipeout = math.max(profile.stats.bestWipeout, metres)
			if coins > 0 then
				Data.addCoins(player, coins)
			end
			remote:FireClient(player, "Wipeout", {
				metres = metres,
				high = math.max(0, math.floor(flight.high / 3.6)),
				coins = coins,
				best = best,
			})
		end
		local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root and state.vehicle and state.vehicle.PrimaryPart then
			-- Stand the scooter back up where the rider landed, facing the way it was going.
			local look = state.vehicle.PrimaryPart.CFrame.LookVector * Vector3.new(1, 0, 1)
			if look.Magnitude < 0.1 then
				look = Vector3.new(0, 0, 1)
			end
			local at = root.Position + Vector3.new(0, 2, 0)
			placeVehicle(state, CFrame.lookAt(at, at + look.Unit))
		end
		task.wait(0.15)
		state.ragdolled = false
		sitDown(player, state)
	end)
end

-- Daily challenges: today's list (rolled fresh each day), progress, and the reward when one completes.
local function today(): number
	return math.floor(os.time() / 86400)
end

-- The tag over each courier's head: name, level and title (Config.Titles), and VIP for pass owners.
local function nameTag(player: Player)
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not head or not humanoid then
		return
	end
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None -- ours replaces Roblox's
	local gui = head:FindFirstChild("CourierTag") :: BillboardGui?
	if not gui then
		local g = Instance.new("BillboardGui")
		g.Name = "CourierTag"
		g.Size = UDim2.fromOffset(220, 58)
		g.StudsOffset = Vector3.new(0, 2.6, 0)
		g.MaxDistance = 90
		g.Parent = head
		for k, name in { "Name", "Title" } do
			local label = Instance.new("TextLabel")
			label.Name = name
			label.BackgroundTransparency = 1
			label.Size = UDim2.new(1, 0, 0, if k == 1 then 30 else 24)
			label.Position = UDim2.fromOffset(0, if k == 1 then 0 else 32)
			label.Font = Enum.Font.FredokaOne
			label.TextScaled = true
			label.TextColor3 = if k == 1 then Color3.new(1, 1, 1) else Color3.fromRGB(255, 210, 63)
			label.TextStrokeTransparency = 0
			label.Parent = g
		end
		gui = g
	end
	local level = player:GetAttribute("Level") or 1
	local title = Config.Titles[1].title
	for _, t in Config.Titles do
		if level >= t.level then
			title = t.title
		end
	end
	local tag = gui :: BillboardGui
	local vip = player:GetAttribute("Pass_VIP") == true
	(tag:FindFirstChild("Name") :: TextLabel).Text = (if vip then "[VIP] " else "") .. player.DisplayName;
	(tag:FindFirstChild("Name") :: TextLabel).TextColor3 = if vip
		then Color3.fromRGB(200, 170, 255)
		else Color3.new(1, 1, 1);
	(tag:FindFirstChild("Title") :: TextLabel).Text = `Lv {level} · {title}`
end
Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function(character)
		character:WaitForChild("Head", 10)
		nameTag(player)
	end)
	for _, a in { "Level", "Pass_VIP" } do
		player:GetAttributeChangedSignal(a):Connect(function()
			nameTag(player)
		end)
	end
end)

-- Level and XP progress as player attributes, for the HUD's level badge and XP bar.
local function syncLevel(player: Player, profile: { [string]: any })
	local level, into, need = Progress.level(profile.xp)
	profile.level = level
	player:SetAttribute("Level", level)
	player:SetAttribute("XpInto", into)
	player:SetAttribute("XpNeed", need)
	local stat = player:FindFirstChild("leaderstats") and (player :: any).leaderstats:FindFirstChild("Level")
	if stat then
		stat.Value = level
	end
end

local function freshChallenges(player: Player, profile: { [string]: any })
	if profile.challenges.day ~= today() then
		profile.challenges = { day = today(), list = Daily.challenges(today(), player.UserId) }
	end
end

local function challenge(player: Player, kind: string, amount: number, absolute: boolean?)
	local profile = Data.get(player)
	if not profile then
		return
	end
	freshChallenges(player, profile)
	for _, c in Daily.bump(profile.challenges.list, kind, amount, absolute) do
		Data.addCoins(player, c.reward)
		profile.xp += Daily.XP
		syncLevel(player, profile)
		remote:FireClient(player, "Bonus", `Challenge done: {c.text}! +{c.reward}`)
	end
end

-- Friends in the same server pay more (Config.Bonus.friendStep): checked once when someone joins.
local friendsOf: { [Player]: { [Player]: boolean } } = {}
Players.PlayerAdded:Connect(function(player)
	friendsOf[player] = {}
	for _, other in Players:GetPlayers() do
		if other ~= player then
			local ok, yes = pcall(player.IsFriendsWith, player, other.UserId)
			if ok and yes and friendsOf[other] then
				friendsOf[player][other] = true
				friendsOf[other][player] = true
			end
		end
	end
end)
Players.PlayerRemoving:Connect(function(player)
	friendsOf[player] = nil
	for _, set in friendsOf do
		set[player] = nil
	end
end)
local function friendsHere(player: Player): number
	local n = 0
	for _ in friendsOf[player] or {} do
		n += 1
	end
	return n
end
-- Convoy: a friend delivered recently.
local lastDelivered: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	lastDelivered[player] = nil
end)
local function convoy(player: Player): boolean
	for friend in friendsOf[player] or {} do
		if os.clock() - (lastDelivered[friend] or -math.huge) <= Config.ConvoySeconds then
			return true
		end
	end
	return false
end

local function deliver(player: Player, state: State)
	local job = state.job :: Job
	local item = Items.get(job.itemId) :: Items.Item
	local seconds = os.clock() - job.startedAt
	local par = job.distance / Config.ParSpeed
	local profileNow = Data.get(player)
	local condition = state.condition
	if profileNow and profileNow.insured then
		condition = math.max(condition, Config.Products.Insurance.floor)
		profileNow.insured = false
	end
	local result = Formula.payout(job.pay, condition, seconds, par, job.crashed, Config.SpeedBonus, Config.CleanBonus)
	local handoffBonus = if job.kind == "customer" then math.floor(result.base * Config.HandoffBonus + 0.5) else 0
	result.total += handoffBonus
	-- the delivery bonuses (Bonuses.luau), then the passes
	local key = tostring(job.itemId)
	local collection = if profileNow then profileNow.collection else {}
	local firstOfBase = (Items.find(item.base.id, "Plain", "Classic") :: Items.Item).id
	local variants = #Items.spec.finishes * #Items.spec.colourways
	local have = 0
	for id = firstOfBase, firstOfBase + variants - 1 do
		have += if collection[tostring(id)] or id == job.itemId then 1 else 0
	end
	local bonus, bonusLines = Bonuses.compute({
		firstTime = collection[key] == nil,
		condition = condition,
		streak = if profileNow then profileNow.streak else 0,
		setComplete = have >= variants,
		featured = item.base.id == Bonuses.featured(math.floor(os.time() / 86400), Items.spec.bases),
		district = job.district,
		minute = math.floor(os.time() / 60), -- (math.floor, not //: StyLua 2.6 crashes on // in a table field)
		districtCount = if profileNow and job.district then profileNow.districtCounts[job.district] or 0 else 0,
		friends = friendsHere(player),
		convoy = convoy(player),
		event = Bonuses.event((os.date("!*t") :: any).month, item.base.id),
	})
	lastDelivered[player] = os.clock()
	result.total = math.floor(result.total * bonus + 0.5)
	local multiplier = (if Store.hasPass(player, "DoublePay") then 2 else 1)
		* (if Store.hasPass(player, "VIP") then 1.1 else 1)
		* (if profileNow and os.time() < profileNow.luckyUntil then 2 else 1)
	result.total = math.floor(result.total * multiplier + 0.5)
	-- shortcut: crude speed sanity check; real anti-cheat (position sampling, flags) comes with the full game.
	local body = state.vehicle and state.vehicle.PrimaryPart
	local top = Handling.tune(1, body and body:GetAttribute("Vehicle") or "Scooter", profileNow and profileNow.upgrades).maxSpeed
		* Config.Products.RocketBoost.speed -- allow for a boost
	local fastest = job.distance / (top * 1.5) -- preset 1 is the fastest Feel
	if seconds < fastest or job.tainted then
		warn(player.Name, "impossible delivery (too fast, or the vehicle teleported); no pay")
		result.total = 0
	end
	Data.addCoins(player, result.total)
	local profile = Data.get(player)
	local xp = Progress.xpFor(result.total)
	if profile then
		profile.xp += xp
		local before = profile.level
		syncLevel(player, profile)
		if profile.level > before then
			local unlocked = {}
			for _, d in Config.Districts do
				if d.level > before and d.level <= profile.level then
					table.insert(unlocked, d.label or d.name)
				end
			end
			task.delay(2.5, function() -- after the delivery popup
				remote:FireClient(player, "LevelUp", { level = profile.level, districts = unlocked })
			end)
		end
		profile.deliveries += 1
		player:SetAttribute("Deliveries", profile.deliveries) -- the HUD reveals the menus after the first
		local entry = profile.collection[key] or { n = 0, best = 0 }
		entry.n += 1
		entry.best = math.max(entry.best, math.floor(state.condition + 0.5))
		profile.collection[key] = entry
		profile.streak = if job.crashed then 0 else profile.streak + 1
		if job.district then
			profile.districtCounts[job.district] = (profile.districtCounts[job.district] or 0) + 1
		end
		table.insert(
			profile.history,
			1,
			{ i = job.itemId, l = job.label, p = result.total, c = math.floor(state.condition + 0.5), t = os.time() }
		)
		while #profile.history > Config.HistoryLength do
			table.remove(profile.history)
		end
		challenge(player, "deliver", 1)
		challenge(player, "coins", result.total)
		challenge(player, "streak", profile.streak, true)
		if
			(table.find(Items.spec.rarities, item.rarity) :: number)
			>= table.find(Items.spec.rarities, "Rare") :: number
		then
			challenge(player, "rare", 1)
		end
		if state.condition >= 95 then
			challenge(player, "perfect", 1)
		end
		if job.kind == "customer" then
			challenge(player, "customer", 1)
		end
		profile.stats.bestCondition = math.max(profile.stats.bestCondition, math.floor(state.condition + 0.5))
		if job.kind == "customer" then
			profile.stats.customersServed += 1
		end
	end
	if Config.AnnounceRarities[item.rarity] then
		remote:FireAllClients(
			"Announce",
			{ text = `{player.DisplayName} delivered a {string.upper(item.rarity)} {item.name}!`, rarity = item.rarity }
		)
	end
	remote:FireClient(player, "Delivered", {
		itemId = job.itemId,
		name = item.name,
		rarity = item.rarity,
		condition = math.floor(state.condition + 0.5),
		seconds = seconds,
		par = par,
		base = result.base,
		speedBonus = result.speedBonus,
		cleanBonus = result.cleanBonus,
		handoffBonus = handoffBonus,
		total = result.total,
		xp = xp,
		multiplier = multiplier,
		bonuses = bonusLines,
	})
	state.lastStop = if job.to == "house" then "house" else "depot"
	makeOffers(player, state)
end

local function failJob(player: Player, state: State, reason: string)
	local job = state.job :: Job
	remote:FireClient(player, "Lost", reason)
	local profile = Data.get(player)
	if profile then
		profile.streak = 0 -- a lost parcel ends the clean streak
	end
	makeOffers(player, state) -- pick again
end

---------------------------------------------------------------------------- players

local function cleanup(state: State)
	endJobExtras(state)
	if state.vehicle then
		state.vehicle:Destroy()
	end
	if state.parcel then
		state.parcel:Destroy()
	end
end

local function onCharacter(player: Player, character: Model)
	if not Data.wait(player) then
		return -- left before their save loaded
	end
	local old = states[player]
	if old then
		cleanup(old)
	end
	local root = character:WaitForChild("HumanoidRootPart") :: BasePart
	character:WaitForChild("Humanoid")
	rigRagdoll(character)
	local state: State = {
		condition = 100,
		lastStop = "depot",
		lastV = Vector3.zero,
		lastParcelV = Vector3.zero,
		ragdolled = false,
		lastPosAt = os.clock(),
		lastPedHit = 0,
		lastNearMiss = 0,
	}
	states[player] = state
	local at = CFrame.lookAt(Vector3.new(0, 3, DEPOT_Z + 6), Vector3.new(0, 3, DEPOT_Z + 100))
	if cityMode then
		at = (citySpawn :: BasePart).CFrame * CFrame.new(0, 3, 0)
		pcall(function()
			player:RequestStreamAroundAsync(at.Position) -- load the depot before dropping them into it
		end)
	end
	local profile = Data.get(player) :: { [string]: any }
	state.vehicle = Vehicles.build(player, profile.equipped, at, profile.upgrades, profile.paint)
	state.lastPos = nil -- respawned somewhere else: not a teleport hack
	root.CFrame = at + Vector3.new(0, 3, 0)
	task.wait(0.2)
	sitDown(player, state)
	makeOffers(player, state)
end

local function onPlayerAdded(player: Player)
	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	local coins = Instance.new("IntValue")
	coins.Name = "Coins"
	coins.Parent = stats
	stats.Parent = player
	local levelStat = Instance.new("IntValue")
	levelStat.Name = "Level"
	levelStat.Value = 1
	levelStat.Parent = stats
	task.spawn(function()
		local profile = Data.load(player)
		coins.Value = profile.coins
		syncLevel(player, profile)
		player:SetAttribute("Deliveries", profile.deliveries)
		player:SetAttribute("Music", profile.settings.music ~= false)
		player:SetAttribute("Sfx", profile.settings.sfx ~= false)
		player:SetAttribute(
			"Feel",
			if Config.Presets[profile.settings.feel] then profile.settings.feel else Config.DefaultPreset
		)
		Store.refreshPasses(player)
		-- tips that built up while they were away (not for a first visit)
		local tips = if profile.lastSeen > 0 then Bonuses.awayTips(os.time() - profile.lastSeen, profile.level) else 0
		if tips > 0 then
			Data.addCoins(player, tips)
			task.delay(7, function() -- after the login-streak message
				remote:FireClient(player, "Bonus", `While you were away, customers left tips: +{tips} coins!`)
			end)
		end
		local streak, reward = Daily.login(profile.daily.day, profile.daily.streak, today())
		if streak and reward then
			profile.daily = { day = today(), streak = streak }
			Data.addCoins(player, reward)
			task.delay(4, function() -- once they're on the scooter
				remote:FireClient(player, "Bonus", `Day {streak} login streak! +{reward} coins`)
			end)
		end
		freshChallenges(player, profile)
		if profile.deliveries == 0 then
			remote:FireClient(player, "Tutorial", true) -- Tutorial.client walks them through the first job
		end
	end)
	for _, a in actors do
		remote:FireClient(player, "Actor", actorData(a))
	end
	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end
Players.PlayerAdded:Connect(onPlayerAdded)
for _, player in Players:GetPlayers() do -- anyone who joined while the modules were loading
	task.spawn(onPlayerAdded, player)
end

Players.PlayerRemoving:Connect(function(player)
	local state = states[player]
	if state then
		cleanup(state)
		states[player] = nil
	end
end)

local lastReset: { [Player]: number } = {}

-- Pedestrians live on each client, so hits and near misses are reported by the client.
-- A hit only costs the reporter. shortcut: near misses are trusted within limits (rider speed checked
-- here, rate and per-job cap); at 4 coins x 6 a job a faker gains little. Revisit if coins get real value.
local function onPedHit(player: Player, state: State)
	local job, parcel, body = state.job, state.parcel, state.vehicle and state.vehicle.PrimaryPart
	local now = os.clock()
	if not cityMode or not job or not parcel or not body or state.ragdolled or now - state.lastPedHit < 0.5 then
		return
	end
	state.lastPedHit = now
	job.crashed = true -- no clean bonus
	state.condition = math.max(0, state.condition - Config.PedHitDamage)
	parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
	remote:FireClient(player, "Hit", Config.PedHitDamage)
	remote:FireClient(player, "Lost", "Watch it! -" .. Config.PedHitDamage .. "%")
end

local function onNearMiss(player: Player, state: State)
	local job, body = state.job, state.vehicle and state.vehicle.PrimaryPart
	local now = os.clock()
	if
		not cityMode
		or not job
		or not body
		or state.ragdolled
		or now - state.lastNearMiss < 0.8
		or job.nearMisses >= Config.NearMissMaxPerJob
	then
		return
	end
	if body.AssemblyLinearVelocity.Magnitude < Config.NearMissSpeed * 0.8 then
		return -- the server doesn't see them going fast enough
	end
	state.lastNearMiss = now
	job.nearMisses += 1
	Data.addCoins(player, Config.NearMissCoins)
	Data.bump(player, "nearMisses")
	challenge(player, "nearmiss", 1)
	remote:FireClient(player, "Bonus", "Near miss! +" .. Config.NearMissCoins)
end

-- What the garage screen shows.
local function sendProfile(player: Player)
	local profile = Data.get(player)
	if not profile then
		return
	end
	local level, into, need = Progress.level(profile.xp)
	remote:FireClient(player, "Profile", {
		coins = profile.coins,
		level = level,
		xpInto = into,
		xpNeed = need,
		vehicles = profile.vehicles,
		equipped = profile.equipped,
		paint = profile.paint,
		upgrades = profile.upgrades,
		passes = profile.passes,
	})
end

-- Products that act in the world. Returning false makes Roblox retry the purchase later.
Store.handlers.RocketBoost = function(player: Player): boolean
	local state = states[player]
	local body = state and state.vehicle and state.vehicle.PrimaryPart
	if not body then
		return false
	end
	body:SetAttribute("BoostUntil", workspace:GetServerTimeNow() + Config.Products.RocketBoost.seconds)
	remote:FireClient(player, "Bonus", "ROCKET BOOST!")
	return true
end

-- Traffic Jam: every car stops for a while. Clients run traffic on the server clock minus the time
-- it has spent jammed (WalkMath.jamTime), so they all stop and restart together.
Store.handlers.TrafficJam = function(player: Player): boolean
	local now = workspace:GetServerTimeNow()
	local start = workspace:GetAttribute("JamStart") or 0
	local stop = workspace:GetAttribute("JamUntil") or 0
	if now < stop then
		workspace:SetAttribute("JamUntil", stop + Config.Products.TrafficJam.seconds) -- buying during a jam extends it
	else
		workspace:SetAttribute("JamLost", (workspace:GetAttribute("JamLost") or 0) + (stop - start)) -- bank the last jam
		workspace:SetAttribute("JamStart", now)
		workspace:SetAttribute("JamUntil", now + Config.Products.TrafficJam.seconds)
	end
	remote:FireAllClients("Bonus", player.DisplayName .. " caused a TRAFFIC JAM!")
	return true
end

Store.handlers.Banana = function(player: Player): boolean
	local state = states[player]
	local body = state and state.vehicle and state.vehicle.PrimaryPart
	if not body then
		return false
	end
	local behind = body.Position - body.CFrame.LookVector * 7
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { World.vehiclesFolder, World.parcelsFolder }
	params.FilterType = Enum.RaycastFilterType.Exclude
	local hit = workspace:Raycast(behind + Vector3.new(0, 4, 0), Vector3.new(0, -20, 0), params)
	local peel = part({
		Name = "BananaPeel",
		Size = Vector3.new(2.6, 0.3, 2.6),
		CFrame = CFrame.new(if hit then hit.Position + Vector3.new(0, 0.15, 0) else behind),
		Color = Color3.fromRGB(255, 220, 60),
		CanCollide = false,
		CanQuery = false,
	})
	peel.Touched:Connect(function(other)
		local model = other:FindFirstAncestorOfClass("Model")
		if not model or model.Parent ~= World.vehiclesFolder or model.Name == player.Name then
			return
		end
		local victim = Players:FindFirstChild(model.Name) :: Player?
		local victimState = victim and states[victim]
		if victim and victimState and not victimState.ragdolled and peel.Parent then
			peel:Destroy()
			crash(victim, victimState, other.AssemblyLinearVelocity + Vector3.new(0, 20, 0))
			remote:FireClient(victim, "Lost", player.DisplayName .. "'s banana peel!")
			remote:FireClient(player, "Bonus", "Your banana got " .. victim.DisplayName .. "!")
		end
	end)
	task.delay(Config.Products.Banana.seconds, function()
		if peel.Parent then
			peel:Destroy()
		end
	end)
	return true
end

-- Rebuilds the player's vehicle as `name` where they are, facing the same way, and sits them on it.
local function switchVehicle(player: Player, state: State, name: string): boolean
	local profile = Data.get(player)
	local body = state.vehicle and state.vehicle.PrimaryPart
	if not profile or not body or not profile.vehicles[name] then
		return false
	end
	profile.equipped = name
	local at = body.CFrame + Vector3.new(0, 2, 0)
	local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude > 0.1 then
		at = CFrame.lookAt(at.Position, at.Position + look.Unit)
	end
	(state.vehicle :: Model):Destroy()
	state.vehicle = Vehicles.build(player, name, at, profile.upgrades, profile.paint)
	state.lastV = Vector3.zero
	state.lastPos = nil -- the new vehicle starts a fresh speed check
	sitDown(player, state)
	return true
end

local lastShop: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	lastShop[player] = nil
	lastReset[player] = nil
end)
local function onShop(player: Player, state: State, kind: string, arg: any)
	local profile = Data.get(player)
	if not profile or os.clock() - (lastShop[player] or 0) < 0.3 then
		return
	end
	lastShop[player] = os.clock()
	if kind == "BuyVehicle" and type(arg) == "string" then
		if Shop.canBuyVehicle(profile, arg) then
			Data.addCoins(player, -Config.Vehicles[arg].price)
			profile.vehicles[arg] = true
			remote:FireClient(player, "Bonus", Config.Vehicles[arg].name .. " bought!")
		end
	elseif kind == "Equip" and type(arg) == "string" then
		if
			not state.ragdolled
			and Shop.canEquip(profile, arg, state.job ~= nil)
			and switchVehicle(player, state, arg)
		then
			makeOffers(player, state) -- what fits has changed
		end
	elseif kind == "BuyUpgrade" and type(arg) == "string" then
		local ok, cost = Shop.canBuyUpgrade(profile, arg)
		if ok then
			Data.addCoins(player, -(cost :: number))
			profile.upgrades[arg] += 1
			local body = state.vehicle and state.vehicle.PrimaryPart
			if body then
				body:SetAttribute("Upgrade_" .. arg, profile.upgrades[arg]) -- handling changes straight away
			end
		end
	end
	sendProfile(player)
end

-- Every client message counts against a budget of 30 a second; anything beyond is dropped.
local budget: { [Player]: { tokens: number, at: number } } = {}
Players.PlayerRemoving:Connect(function(player)
	budget[player] = nil
end)
local function allowed(player: Player): boolean
	local now = os.clock()
	local b = budget[player] or { tokens = 30, at = now }
	b.tokens = math.min(30, b.tokens + (now - b.at) * 30)
	b.at = now
	budget[player] = b
	if b.tokens < 1 then
		return false
	end
	b.tokens -= 1
	return true
end

remote.OnServerEvent:Connect(function(player, kind, arg)
	local state = states[player]
	if not state or type(kind) ~= "string" or not allowed(player) then
		return
	end
	if kind == "GetProfile" then
		sendProfile(player)
		return
	elseif kind == "GetDex" then
		local profile = Data.get(player)
		if profile then
			remote:FireClient(player, "Dex", {
				collection = profile.collection,
				history = profile.history,
				featured = Bonuses.featured(math.floor(os.time() / 86400), Items.spec.bases),
				streak = profile.streak,
			})
		end
		return
	elseif kind == "Setting" then
		-- music / sound effects on or off, saved with the player
		local profile = Data.get(player)
		if profile and (arg == "music" or arg == "sfx") then
			profile.settings[arg] = not profile.settings[arg]
			player:SetAttribute(if arg == "music" then "Music" else "Sfx", profile.settings[arg])
		elseif profile and type(arg) == "number" and Config.Presets[arg] then
			profile.settings.feel = arg -- the handling preset
			player:SetAttribute("Feel", arg)
		end
		return
	elseif kind == "Reroll" then
		-- "New jobs": a fresh board, at most every Config.RerollSeconds
		if not state.job and state.offers and os.clock() - (state.lastReroll or -math.huge) >= Config.RerollSeconds then
			state.lastReroll = os.clock()
			makeOffers(player, state)
		end
		return
	elseif kind == "Code" then
		local profile = Data.get(player)
		if not profile or type(arg) ~= "string" or #arg > 30 then
			return
		end
		local code = string.upper((string.gsub(arg, "%s", "")))
		local reward = Config.Codes[code]
		if not reward then
			remote:FireClient(player, "Lost", "That code doesn't exist")
		elseif profile.codes[code] then
			remote:FireClient(player, "Lost", "You've already used that code")
		else
			profile.codes[code] = true
			Data.addCoins(player, reward.coins)
			remote:FireClient(player, "Bonus", `Code {code}: +{reward.coins} coins!`)
		end
		return
	elseif kind == "Paint" then
		-- a colour from Config.Paints, if their level has unlocked it
		local profile = Data.get(player)
		local paint = Config.Paints[tonumber(arg) or 0]
		if profile and paint and profile.level >= paint.level then
			profile.paint = paint.hex
			if state.vehicle then
				Vehicles.repaint(state.vehicle, profile.equipped, paint.hex)
			end
			sendProfile(player)
		end
		return
	elseif kind == "GetDaily" then
		local profile = Data.get(player)
		if profile then
			freshChallenges(player, profile)
			remote:FireClient(player, "Daily", { streak = profile.daily.streak, challenges = profile.challenges.list })
		end
		return
	elseif kind == "GetStore" then
		remote:FireClient(player, "Store", Store.catalogue(player))
		return
	elseif kind == "BuyVehicle" or kind == "Equip" or kind == "BuyUpgrade" then
		onShop(player, state, kind, arg)
		return
	elseif kind == "Pick" then
		local offer = state.offers and state.offers[tonumber(arg) or 0]
		if offer and not state.job and not state.ragdolled then
			if offer.needs and not switchVehicle(player, state, offer.needs) then
				return -- they don't own a vehicle that can take it (the board shows it locked)
			end
			if offer.needs then
				remote:FireClient(player, "Bonus", "Switched to the " .. Config.Vehicles[offer.needs].name)
			end
			startJob(player, state, offer)
		end
		return
	elseif kind == "PedHit" then
		onPedHit(player, state)
		return
	elseif kind == "NearMiss" then
		onNearMiss(player, state)
		return
	end
	if kind ~= "Reset" or state.ragdolled then
		return
	end
	if os.clock() - (lastReset[player] or 0) < 1 then
		return
	end
	lastReset[player] = os.clock()
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root and state.vehicle and state.vehicle.PrimaryPart then
		local look = root.CFrame.LookVector * Vector3.new(1, 0, 1)
		local at = root.Position + Vector3.new(0, 2, 0)
		placeVehicle(state, CFrame.lookAt(at, at + (if look.Magnitude > 0.1 then look.Unit else Vector3.new(0, 0, 1))))
		sitDown(player, state)
	end
end)

---------------------------------------------------------------------------- simulation watch

-- Swiping: the first rival (other than the owner) riding close to a dropped parcel, if off cooldown.
local lastSwipe: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	lastSwipe[player] = nil
end)
local function swiperOf(owner: Player, parcel: BasePart): Player?
	for other, os_ in states do
		local body = os_.vehicle and os_.vehicle.PrimaryPart
		if
			other ~= owner
			and body
			and not os_.ragdolled
			and os.clock() - (lastSwipe[other] or -math.huge) >= Config.SwipeCooldown
			and (parcel.Position - body.Position).Magnitude < Config.ReloadDistance
		then
			return other
		end
	end
	return nil
end

local cosTilt = math.cos(math.rad(Config.TiltCrashDegrees))
local stuntRay = RaycastParams.new()
stuntRay.FilterType = Enum.RaycastFilterType.Exclude

RunService.Heartbeat:Connect(function()
	local now = os.clock()
	for player, state in states do
		local vehicle, parcel, job = state.vehicle, state.parcel, state.job
		local body = vehicle and vehicle.PrimaryPart
		local seat = seatOf(state)
		if not body or not seat then
			continue
		end

		-- Crash: a sudden change of velocity (hit a wall, landed badly) or lying on its side.
		local v = body.AssemblyLinearVelocity
		if seat.Occupant and not state.ragdolled then
			if (v - state.lastV).Magnitude > Handling.crashThreshold(body:GetAttribute("Vehicle") or "Scooter") then
				crash(player, state, state.lastV)
			elseif body.CFrame.UpVector.Y < cosTilt then
				state.tiltSince = state.tiltSince or now
				if now - (state.tiltSince :: number) > Config.TiltCrashSeconds then
					crash(player, state, v)
				end
			else
				state.tiltSince = nil
			end
		end
		state.lastV = v

		-- Teleport / speed-hack check: sample the vehicle's position four times a second. Moving faster
		-- than it possibly can (its real top speed with a boost, plus a margin) taints the job.
		if now - state.lastPosAt >= 0.25 then
			if state.lastPos and job and not state.ragdolled then
				local profile = Data.get(player)
				local top = Handling.tune(1, body:GetAttribute("Vehicle") or "Scooter", profile and profile.upgrades).maxSpeed
					* Config.Products.RocketBoost.speed
				local speed = flatDistance(body.Position, state.lastPos) / (now - state.lastPosAt)
				if speed > top * 1.6 + 15 and not job.tainted then
					job.tainted = true
					warn(
						player.Name,
						`moved at {math.floor(speed)} studs/s (limit {math.floor(top * 1.6 + 15)}); this job pays nothing`
					)
				end
			end
			state.lastPos, state.lastPosAt = body.Position, now
		end
		if not parcel or not job then
			continue -- riding between jobs: nothing to damage or deliver
		end

		-- Stunts: clean airtime with a parcel aboard (Config.Stunt). Off the ground = nothing under the
		-- body within its ride height; paid only if they're still upright a moment after landing.
		if seat.Occupant and not state.ragdolled and parcelAttached(state) then
			stuntRay.FilterDescendantsInstances = { vehicle :: Model, player.Character :: Model, parcelsFolder }
			local rh = (body:GetAttribute("RideHeight") or Config.RideHeight) :: number
			local grounded = workspace:Raycast(body.Position, Vector3.new(0, -(rh + body.Size.Y / 2 + 2), 0), stuntRay)
				~= nil
			if not grounded then
				state.airSince = state.airSince or now
			elseif state.airSince then
				local air = now - state.airSince
				state.airSince = nil
				local coins = Bonuses.stunt(air)
				if coins > 0 and now - (state.lastStunt or -math.huge) >= Config.Stunt.cooldown then
					state.lastStunt = now
					task.delay(Config.Stunt.landClean, function()
						if states[player] == state and not state.ragdolled then
							Data.addCoins(player, coins)
							local profile = Data.get(player)
							if profile then
								profile.stats.bestAir = math.max(profile.stats.bestAir, math.floor(air * 10))
							end
							remote:FireClient(player, "Bonus", `Big air {math.floor(air * 10) / 10}s! +{coins}`)
						end
					end)
				end
			end
		else
			state.airSince = nil
		end

		-- A thief has the parcel: it rides over their head until you catch them or they get away.
		local thief = state.thief
		if thief then
			local at = actorPos(thief)
			parcel.CFrame = CFrame.new(at + Vector3.new(0, 6.5, 0))
			if
				not state.ragdolled
				and flatDistance(body.Position, at) < Config.ThiefCatchRange
				and math.abs(body.Position.Y - at.Y) < 8
			then
				removeActor(thief)
				state.thief = nil
				parcel.Anchored = false
				attachParcel(state)
				parcel:SetNetworkOwner(player)
				Data.addCoins(player, Config.ThiefCatchCoins)
				Data.bump(player, "thievesCaught")
				challenge(player, "thief", 1)
				remote:FireClient(player, "Bonus", "Caught the thief! +" .. Config.ThiefCatchCoins)
			elseif workspace:GetServerTimeNow() - thief.t0 > thief.path.length / thief.speed + 0.5 then
				failJob(player, state, "The thief got away!")
			end
			continue
		end

		-- Parcel damage from every jolt it takes, in or out of the box.
		local pv = parcel.AssemblyLinearVelocity
		local def = (Items.get(job.itemId) :: Items.Item).base
		local profile = Data.get(player)
		local hit = Formula.impactDamage(
			(pv - state.lastParcelV).Magnitude,
			def.fragility,
			def.tolerance,
			Config.DamageScale
		) * Handling.damageTaken(body:GetAttribute("Vehicle") or "Scooter", profile and profile.upgrades) * (if Store.hasPass(
				player,
				"BubbleWrapPro"
			)
			then 0.5
			else 1)
		state.lastParcelV = pv
		if hit > 0 then
			state.condition = math.max(0, state.condition - hit)
			parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
			if hit >= 1 then
				remote:FireClient(player, "Hit", hit)
			end
		end

		-- Dropped parcel: lost off the map, scooped up when you ride close, or comes back after a while.
		if parcel.Position.Y < Config.ParcelLostY then
			failJob(player, state, "Parcel lost!")
			continue
		end
		if not parcelAttached(state) and state.detachedAt then
			local near = (parcel.Position - body.Position).Magnitude < Config.ReloadDistance
			local swiper = if state.thief then nil else swiperOf(player, parcel)
			if not state.ragdolled and seat.Occupant and near and pv.Magnitude < 10 then
				attachParcel(state)
			elseif swiper then
				-- a rival rode over it: they pocket a share, it bounces back to you a bit worse for wear
				lastSwipe[swiper] = now
				local share = math.max(1, math.floor(job.pay * Config.SwipeShare + 0.5))
				Data.addCoins(swiper, share)
				remote:FireClient(swiper, "Bonus", `Swiped {player.DisplayName}'s parcel! +{share}`)
				state.condition = math.max(0, state.condition - Config.SwipeDamage)
				parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
				remote:FireClient(player, "Lost", `{swiper.DisplayName} swiped your parcel! -{Config.SwipeDamage}%`)
				if not state.ragdolled then
					attachParcel(state)
				else
					state.detachedAt = now -- they're still flying; it waits for them
				end
			elseif now - state.detachedAt > Config.ParcelRetrieveSeconds and not state.ragdolled then
				state.condition = math.max(0, state.condition - Config.ParcelRetrievePenalty)
				parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
				attachParcel(state)
				remote:FireClient(player, "Lost", "Parcel retrieved (-" .. Config.ParcelRetrievePenalty .. "%)")
			end
		end

		-- Delivery: ride into the green circle with the parcel in the box. A customer's circle walks with them.
		local customer = job.customer
		if customer then
			local at = actorPos(customer)
			job.zone.CFrame = zoneCFrame(at)
			local handOver = flatDistance(body.Position, at) < Config.HandoffRange
				and body.AssemblyLinearVelocity.Magnitude < Config.HandoffMaxSpeed
			if parcelAttached(state) and handOver and not state.ragdolled then
				deliver(player, state)
			end
		elseif
			parcelAttached(state)
			and flatDistance(body.Position, job.zone.Position) < 12
			and not state.ragdolled
		then
			deliver(player, state)
		end
	end
end)
