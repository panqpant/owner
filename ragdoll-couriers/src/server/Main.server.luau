-- Mailed It! (server): jobs, crashes, parcel damage, payouts, pedestrians' effects on all of it.
-- The client only steers and reports pedestrian contact; everything worth money is decided here.
-- Note: the scooter is simulated on the rider's device, so a cheater can fake a smooth ride. The server
-- checks what it can see (speeds, times, distances).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Formula = require(Shared.Formula)
local Handling = require(Shared.Handling)
local Offers = require(Shared.Offers)
local Progress = require(Shared.Progress)
local Shop = require(Shared.Shop)
local Tuning = require(Shared.Tuning)
local WalkMath = require(Shared.WalkMath)
local VehicleSpecs = require(Shared.VehicleSpecs)
local ParcelSpecs = require(Shared.ParcelSpecs)
local Items = require(Shared.Items)
local Bonuses = require(Shared.Bonuses)
local Daily = require(Shared.Daily)
local Season = require(Shared.Season)
local Shelf = require(Shared.Shelf)
local Session = require(Shared.Session)
local Twists = require(Shared.Twists)
local Growth = require(Shared.Growth)
local Slam = require(Shared.Slam)
local Hunts = require(Shared.Hunts)
local Oddities = require(Shared.Oddities)
local Route = require(Shared.Route)
local Company = require(Shared.Company)
local Career = require(Shared.Career)

-- vehicle id -> ground, water or air (Career): the anti-cheat's ceiling for vehicles with no handling yet
local classOf: { [string]: string } = {}
for _, tier in Career.Tiers do
	for _, v in tier.vehicles do
		classOf[v.id] = v.class or "ground"
	end
end
local Services = script.Parent:WaitForChild("Services")
local CompanyServer = require(script.Parent.Services.CompanyServer)
local remote = require(Services.Net)
local Data = require(Services.Data)
local Store = require(Services.Store)
local Track = require(Services.Track)
local Social = require(Services.Social) -- name tags, friends, convoy
local Leaderboard = require(Services.Leaderboard) -- keeps the Hub's leaderboard board up to date (and the TOP menu)
local World = require(Services.World)
local Actors = require(Services.Actors)
require(Services.Avatars) -- real Roblox avatars for the pedestrians
local Vehicles = require(Services.Vehicles)
local Ragdoll = require(Services.Ragdoll)
local Travel = require(Services.Travel) -- between places (one shared save)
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
	road: number, -- the way there by road (byRoad)
	zone: BasePart,
	label: string,
	kind: string, -- "address", "customer", "rope" (helicopter: a rooftop) or "airdrop" (plane)
	customer: Actor?,
	dropped: number?, -- airdrop: when the parcel left the plane
	accuracy: number?, -- airdrop: 1 at the ring's centre, 0 at its edge
	ownZone: boolean, -- a city zone made for this job (destroyed with it)
	nearMisses: number,
	pay: number,
	tainted: boolean?, -- the vehicle moved faster than it can: the job pays nothing
	wipeoutPaid: boolean?, -- one paid wipeout per job
	stunts: number?, -- paid jumps so far (Config.Stunt.perJob)
	express: boolean?, -- an EXPRESS job (Config.Express)
	stops: { BasePart }, -- addresses still to come after the one the light is on (two drops, ON YOUR ROUNDS)
	twists: { string }, -- Twists ids on this job
	rules: { [string]: any }, -- their rules together
	broken: { [string]: boolean }, -- the ones they've failed: no extra for those
	air: number, -- seconds of jumps so far (SHOW-OFF)
	slow: number, -- seconds in a row under the speed DON'T SLOW DOWN wants
	spilt: number, -- seconds spent leaning too far (DON'T SPILL)
	payScale: number, -- what the vehicle multiplied the pay by (XP comes from the pay before it)
	overtime: number, -- the Overtime level it's played at (0: off)
	rescue: string?, -- the courier waiting at the first stop
	saved: boolean?, -- Second Chance has been used
	slam: { extra: number, name: string }?, -- landed as a launch delivery (Slam.score)
	hunt: string?, -- a Special Delivery: what's chasing them (Hunts)
	oddity: string?, -- something daft on the way (Oddities), until it's paid
	hits: number, -- how often it's caught them
	lastHit: number,
	smashed: number, -- things ploughed through on the way (Config.Smash)
}
type Offer = {
	itemId: number,
	needs: string?, -- a vehicle other than the one they're on, if this job needs one
	district: string?,
	kind: string, -- "address", "customer", "rope" or "airdrop"
	address: BasePart?,
	walk: any?, -- WalkMath.Walk for a customer
	to: string, -- test road: "depot" or "house"
	label: string,
	distance: number,
	road: number?, -- the way there by road (byRoad)
	pay: number,
	express: boolean?, -- tighter deadline, bonus if beaten (Config.Express)
	rescue: string?, -- the courier this job rescues: they're the first stop
	stops: { BasePart }?, -- further addresses after the first (Config.TwoDrop, ON YOUR ROUNDS)
	hunt: string?, -- a Special Delivery (Hunts)
	twists: { string },
}
type State = {
	oddityDue: boolean?, -- the next job that suits one gets an oddity (Oddities)
	vehicle: Model?,
	parcel: BasePart?,
	condition: number,
	job: Job?,
	offers: { Offer }?,
	lastStop: string, -- test road: where the last job ended ("depot" or "house")
	lastV: Vector3,
	lastParcelV: Vector3,
	tiltSince: number?,
	slam: { at: number, from: Vector3, velocity: Vector3, job: Job, hug: WeldConstraint }?, -- in the air (Config.Slam)
	lastSlam: number?,
	softUntil: number?, -- just landed: the tumble after it doesn't hurt the parcel (a miss has its own price)
	settleUntil: number?, -- no crash checks until then: just placed or seated, settling onto the ground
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
	inGarage: boolean?, -- in the tuning garage: the vehicle waits parked (anchored) at the bay
	garageBay: CFrame?, -- the bay they drove in at (facing the door): drive-out goes back there
}
local states: { [Player]: State } = {}
-- This visit's hooks (Session.luau): when they joined, gifts claimed, the delivery chain, a "rare job" gift.
type Visit = {
	joinedAt: number,
	claimed: { [number]: boolean },
	chain: number,
	lastAt: number?,
	rare: string?,
	lastGrab: number,
	twists: { string }, -- on the last couple of jobs, so the next board rolls others
}
local visits: { [Player]: Visit } = {}
local activeEvent: any = nil -- the server event running now (Config.ServerEvents), or nil
local eventDistrict: string? = nil -- BOOM TOWN's district

-- The vehicle they're on, and an owned vehicle's upgrade levels.
local function vehicleOf(state: State): string
	local body = state.vehicle and state.vehicle.PrimaryPart
	return body and body:GetAttribute("Vehicle") or "Moped"
end
local function upgradesOf(player: Player, vehicle: string): { [string]: number }
	local profile = Data.get(player)
	return if profile then Shop.upgradesOf(profile, vehicle) else {}
end
-- What their career tier multiplies gifts, quests and finds by, so those keep up with what jobs pay.
-- Never under 15 s: a new player's first drop is 100 studs away, and a par of 0:03 looks like a mistake.
local function parFor(distance: number): number
	return math.max(15, distance / Config.ParSpeed)
end
-- How far a job is the way it's ridden: along the roads (Route), or straight there by boat, by air or after somebody on
-- foot. The clocks go by this. Pay and the anti-cheat keep the straight line (`distance`).
local roads: any = nil
local function byRoad(offer: any, from: Vector3, riding: string?): number
	local world = workspace:FindFirstChild("World")
	local medium = (VehicleSpecs[riding or ""] or {}).medium
	if not offer.address or not world or medium == "water" or medium == "air" then
		return offer.distance
	end
	local origin = world:GetAttribute("Origin") :: Vector3
	roads = roads or Route.load(require(Shared.WorldGraph))
	local at, total = from - origin, 0
	for _, stop in { offer.address, table.unpack(offer.stops or {}) } do
		local to = stop.Position - origin
		local _, length = Route.find(roads, at, to)
		at, total = to, total + length
	end
	return math.max(total, offer.distance)
end

local function tierPay(player: Player): number
	local profile = Data.get(player)
	return if profile then Career.Tiers[profile.tier].payMult else 1
end

-- What riding `vehicle` multiplies their jobs by.
local function payOf(player: Player, vehicle: string): number
	local profile = Data.get(player)
	return if profile
		then Career.payFor(vehicle, profile.vehicles[vehicle] == true, profile.tier) * Company.jobPay(profile, vehicle)
		else 1
end

-- What a Growth skill adds for this player, with any landmark that adds to the same thing (0 with none).
local function skill(player: Player, id: string): number
	local profile = Data.get(player)
	return if profile then Growth.skill(id, profile.skills) + Company.perk(profile, id) else 0
end

-- The skills the client drives with (attributes), and unspent points.
local function shareSkills(player: Player, profile: { [string]: any })
	for _, id in { "Launch", "TopEnd" } do
		player:SetAttribute("Skill_" .. id, Growth.skill(id, profile.skills))
	end
	player:SetAttribute("Points", Growth.pointsLeft(profile.peak, profile.skills))
end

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
	local anchor = vehicle:FindFirstChild("ParcelAnchor", true) :: Attachment -- on the body, or on a trailer
	local spec = VehicleSpecs[vehicle.PrimaryPart:GetAttribute("Vehicle") or "Scooter"]
	local floor = vehicle:FindFirstChild("BoxFloor") :: BasePart
	anchor.WorldCFrame = floor.CFrame
		* CFrame.new(0, (floor.Size.Y + spec.boxInner.Y) / 2, 0)
		* Offers.stow(parcel.Size, spec.boxInner, spec.anchors[1] - spec.boxCentre)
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
	ap.MaxForce = p:GetMass()
		* workspace.Gravity
		* 8
		* Handling.hold(upgradesOf(player, vehicleOf(state)))
		* (1 + skill(player, "Grip"))
	ap.Responsiveness = 25
	ap.ReactionForceEnabled = true -- it pulls back on the vehicle: without this a wedged parcel pushed it round forever
	ap.Enabled = false
	ap.Parent = p
	local ao = Instance.new("AlignOrientation")
	ao.Attachment0 = a0
	ao.MaxTorque = p:GetMass() * 400
	ao.Responsiveness = 20
	ao.ReactionTorqueEnabled = true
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
	local body = state.vehicle and state.vehicle.PrimaryPart
	if body then
		body:SetAttribute("Hunt", nil)
	end
end

-- What the kept twists and Overtime multiply a job's pay by. Haggle raises the twists' share.
local function twistPay(player: Player, ids: { string }, broken: { [string]: boolean }?, overtime: number): number
	local profile = Data.get(player)
	local marketTwist = if profile then Company.market(profile).twist else 1
	return (1 + (Twists.pay(ids, broken) - 1) * (1 + skill(player, "Haggle")) * marketTwist)
		* Twists.overtime(overtime).pay
end
-- The seconds a time twist allows (nil: none), for the board and the job card.
local function twistSeconds(ids: { string }, distance: number): number?
	local rules = Twists.rules(ids)
	local par = rules.par or rules.limit
	return if par then math.floor(distance / Config.ParSpeed * par + 0.5) else nil
end

-- Three jobs to choose from: parcels this player can carry, to addresses (or a customer on foot).
local function makeOffers(player: Player, state: State, from: Vector3?)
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
	-- a boat only gets addresses by the water, a helicopter rooftops (World.docks, World.rooftops), a plane airdrops:
	-- one drop at a time, never a customer
	local spec = VehicleSpecs[riding] or {}
	local afloat = spec.medium == "water" and next(World.docks) ~= nil
	local roped = spec.sling ~= nil and next(World.rooftops) ~= nil
	local airdrop = (Config.Flight[riding] or {}).kind == "plane"
	local special = afloat or roped or airdrop
	local month = (os.date("!*t") :: any).month
	-- at spawn the client owns the fresh vehicle before its position settles: measure from the spawn instead
	local fromPos = from or body.Position
	local open = Progress.districts(profile.level)
	local offers: { Offer } = {}
	local count = Config.OffersPerBoard + (if Store.hasPass(player, "ExtraOffer") then 1 else 0)
	local items = Offers.board(profile.level, month, riding, count, math.random, skill(player, "Nose"))
	if profile.deliveries == 0 then
		items[1] = Items.find(Config.FirstParcel, "Plain", "Classic") -- everyone's first job is a plain pillow
	end
	local visit = visits[player]
	if visit and visit.rare and profile.deliveries > 0 then
		-- a playtime gift: one parcel at least this rare, one their vehicle can carry
		local floor = table.find(Items.spec.rarities, visit.rare) or 1
		local pool = {}
		for _, item in Items.all() do
			if
				(table.find(Items.spec.rarities, item.rarity) or 1) >= floor
				and item.base.ready
				and Offers.canCarry(item, riding)
			then
				table.insert(pool, item)
			end
		end
		if #pool > 0 then
			items[1] = pool[math.random(#pool)]
			visit.rare = nil
		end
	end
	for k, item in items do
		local offer: Offer =
			{ itemId = item.id, kind = "address", to = "", label = "", distance = 0, pay = 0, twists = {} }
		if not Offers.canCarry(item, riding) then
			offer.needs = Offers.needs(item)
		end
		-- a locked offer switches them into a street vehicle when picked: it's a street job
		local afloat, roped, airdrop =
			afloat and not offer.needs, roped and not offer.needs, airdrop and not offer.needs
		local special = afloat or roped or airdrop
		if cityMode then
			if k == count and #walks > 0 and not special and math.random() < Config.CustomerOfferChance then
				local walk = pickWalk(fromPos, open)
				offer.kind, offer.walk, offer.district = "customer", walk, walk.district
				offer.label = "Customer on foot, " .. walk.district
				offer.distance = flatDistance(WalkMath.at(walk, walk.length / 2), fromPos)
			else
				-- a new player's first job (the Pillow) lies beyond the Hub ramp: their first minute has a wipeout
				local first = profile.deliveries == 0 and k == 1 and not special
				local address = first and World.firstAddress
					or pickAddress(
						fromPos,
						open,
						if first then World.firstRamp else nil,
						if afloat then World.docksFor(fromPos) elseif roped then World.rooftops else nil
					)
				offer.address = address
				offer.district = address:GetAttribute("District") :: string?
				offer.label = friendly(address:GetAttribute("Building") :: string?)
					.. ", "
					.. friendly((address:GetAttribute("District") or "City") :: string)
				offer.distance = flatDistance(address.Position, fromPos)
				if roped then
					offer.kind, offer.label = "rope", "Rooftop: " .. offer.label
				elseif airdrop then
					offer.kind, offer.label = "airdrop", "Airdrop: " .. offer.label
				end
				-- now and then a two-drop run: on to a second address from the first (never a first job)
				local anyTwo = false
				for _, o in offers do
					anyTwo = anyTwo or o.stops ~= nil
				end
				if profile.deliveries > 0 and not anyTwo and not special and math.random() < Config.TwoDrop.chance then
					local second = pickAddress(address.Position, open)
					if second ~= address then
						offer.stops = { second }
						offer.label = "2 drops: "
							.. offer.label
							.. ", then "
							.. friendly(second:GetAttribute("Building") :: string?)
						offer.distance += flatDistance(second.Position, address.Position)
					end
				end
			end
		else
			offer.to = if state.lastStop == "depot" then "house" else "depot"
			offer.label = if offer.to == "house" then "House" else "Depot"
			offer.distance = (zones[offer.to].Position - zones[state.lastStop].Position).Magnitude
		end
		-- what makes this one different (Twists): boats and aircraft have rules of their own already
		if cityMode and not special and profile.deliveries > 0 then
			offer.twists = Twists.roll(
				if Company.market(profile).moreTwists then math.max(40, profile.level) else profile.level,
				if visit then visit.twists else {},
				math.random
			)
			local rounds = table.find(offer.twists, "Rounds")
			if rounds and (offer.kind ~= "address" or offer.stops) then
				table.remove(offer.twists, rounds)
			elseif rounds then
				local a = pickAddress(fromPos, open)
				local b = pickAddress(a.Position, open)
				offer.stops = { b, offer.address :: BasePart }
				offer.distance = flatDistance(a.Position, fromPos)
					+ flatDistance(b.Position, a.Position)
					+ flatDistance((offer.address :: BasePart).Position, b.Position)
				offer.address = a
			end
		end
		offer.pay = math.floor(
			Offers.pay(item, offer.distance)
					* (if offer.stops then Config.TwoDrop.bonus else 1)
					* (if afloat then Config.BoatPay elseif roped then Config.RopeDrop.pay else 1)
					* payOf(player, offer.needs or riding)
				+ 0.5
		)
		-- one EXPRESS job now and then (never a new player's first)
		local anyExpress = false
		for _, o in offers do
			anyExpress = anyExpress or o.express == true
		end
		offer.express = cityMode
			and profile.deliveries > 0
			and not anyExpress
			and not twistSeconds(offer.twists or {}, offer.distance) -- RUSH already has a clock
			and math.random() < Config.Express.chance
		table.insert(offers, offer)
	end
	-- a courier's stuck: the first job they can do becomes the rescue. Reach them, take their parcel, finish the drop.
	local stuck = if special then nil else CompanyServer.rescueOf(player)
	for _, o in offers do
		if stuck and o.address and not o.needs and not o.stops and o.kind == "address" then
			o.rescue, o.stops, o.address = stuck.id, { o.address }, stuck.at
			o.distance = flatDistance(stuck.at.Position, fromPos)
				+ flatDistance((o.stops :: { BasePart })[1].Position, stuck.at.Position)
			o.label = `Rescue {Company.byId[stuck.id].name}`
			o.twists = {}
			o.pay = math.floor(
				Offers.pay(Items.get(o.itemId) :: Items.Item, o.distance)
					* Config.RescuePay
					* (1 + Company.perk(profile, "rescue"))
					* payOf(player, riding)
			)
			break
		end
	end
	-- a Special Delivery: one of the street jobs becomes a long run with something after you
	-- (Studio: workspace attribute TestHunt = "Dragon", "Goose", "Meteor" or "Ufo" puts that one on every board)
	local test = if RunService:IsStudio() then workspace:GetAttribute("TestHunt") else nil
	if cityMode and not special and not stuck and (test or Hunts.due(profile.deliveries)) then
		for _, o in offers do
			if o.kind ~= "address" or o.needs or o.stops then
				continue
			end
			local hunt = if test then Hunts.get(test) else Hunts.pick(profile.hunts, math.random)
			local far = o.address :: BasePart
			for _ = 1, 40 do -- the address nearest the length a chase wants
				local a = pickAddress(fromPos, open)
				if
					math.abs(flatDistance(a.Position, fromPos) - Hunts.distance)
					< math.abs(flatDistance(far.Position, fromPos) - Hunts.distance)
				then
					far = a
				end
			end
			local item = Items.get(o.itemId) :: Items.Item
			local theirs = Items.find(hunt.item, "Plain", "Classic") :: Items.Item
			o.address, o.distance = far, flatDistance(far.Position, fromPos)
			o.district = far:GetAttribute("District") :: string?
			o.label = `{friendly(far:GetAttribute("Building") :: string?)}, {friendly(
				(far:GetAttribute("District") or "City") :: string
			)}`
			o.hunt, o.twists, o.express = hunt.id, {}, false
			-- paid as the parcel it replaced, or a first Dragon Egg would be worth ten jobs
			o.pay = math.floor(Offers.pay(item, o.distance) * Hunts.pay * payOf(player, riding) + 0.5)
			for _, other in offers do -- and always the best on the board they can take
				if other ~= o and not other.needs then
					o.pay = math.max(
						o.pay,
						math.floor(other.pay * twistPay(player, other.twists, nil, profile.overtime.on) * 1.2)
					)
				end
			end
			o.itemId = theirs.id
			break
		end
	end
	for _, o in offers do
		o.road = byRoad(o, fromPos, o.needs or riding)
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
			pay = math.floor(o.pay * twistPay(player, o.twists, nil, profile.overtime.on) + 0.5), -- if they keep to every twist
			twists = o.twists,
			seconds = twistSeconds(o.twists, o.road),
			kind = o.kind,
			fragile = item.base.fragility >= 1,
			tags = Items.tags(item),
			distance = math.floor(o.road / 3.6),
			needs = o.needs, -- nil: your vehicle can take it
			needsName = o.needs and Config.Vehicles[o.needs].name,
			owned = o.needs ~= nil and profile.vehicles[o.needs] == true, -- tap switches you into it
			featured = item.base.id == Bonuses.featured(math.floor(os.time() / 86400), Items.spec.bases),
			new = profile.collection[tostring(o.itemId)] == nil,
			event = (Bonuses.event((os.date("!*t") :: any).month, item.base.id) or {}).name,
			express = o.express,
			rescue = o.rescue,
			hunt = o.hunt,
			stars = o.hunt and profile.hunts[o.hunt] or 0,
			drops = if o.stops then #o.stops + 1 else 1,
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
		road = offer.road or offer.distance,
		zone = zones.depot,
		label = offer.label,
		kind = offer.kind,
		ownZone = false,
		nearMisses = 0,
		pay = offer.pay,
		payScale = payOf(player, vehicleOf(state)),
		express = offer.express,
		stops = if offer.stops then table.clone(offer.stops) else {},
		rescue = offer.rescue,
		twists = offer.twists,
		rules = Twists.rules(offer.twists),
		broken = {},
		air = 0,
		slow = 0,
		spilt = 0,
		overtime = 0,
		hunt = offer.hunt,
		hits = 0,
		lastHit = 0,
		smashed = 0,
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
			-- on a boat the circle is on the water by the address
			local riding = state.vehicle
				and state.vehicle.PrimaryPart
				and state.vehicle.PrimaryPart:GetAttribute("Vehicle")
			local afloat = (VehicleSpecs[riding or ""] or {}).medium == "water"
			local address = offer.address :: BasePart
			local at = if afloat
				then World.docks[address]
				elseif offer.kind == "rope" then World.rooftops[address]
				else nil
			zone.CFrame = zoneCFrame(at or address.Position)
			if offer.kind == "airdrop" then
				zone.Size = Vector3.new(0.4, Config.Airdrop.radius * 2, Config.Airdrop.radius * 2)
				zone.Transparency = 0.6
			end
		end
		job.to = offer.kind
	else
		job.zone = zones[offer.to]
	end
	state.job = job
	state.offers = nil
	makeParcel(player, state, offer.itemId)
	local item = Items.get(offer.itemId) :: Items.Item
	local profile = Data.get(player)
	if profile and profile.peak >= Twists.Overtime.fromLevel and offer.kind == "address" and not offer.hunt then
		job.overtime = profile.overtime.on
	end
	local visit = visits[player]
	if visit then
		visit.twists = table.move(offer.twists, 1, #offer.twists, 1, {}) -- the last job's come up less on the next board
	end
	if body and job.hunt then -- everyone sees it after them (Hunts.client)
		body:SetAttribute("HuntAt", workspace:GetServerTimeNow())
		body:SetAttribute("Hunt", job.hunt)
	end
	local over = Twists.overtime(job.overtime)
	-- something daft on the way, now and then: never on a job with a clock, a chase or a rescue
	-- (Studio: workspace attribute TestOddity = an id puts that one on every job)
	local testOddity = if RunService:IsStudio() then workspace:GetAttribute("TestOddity") else nil
	if profile and profile.deliveries >= Oddities.from and math.random() < Oddities.chance then
		state.oddityDue = true
	end
	if
		profile
		and body
		and offer.address
		and (body:GetAttribute("Medium") or "land") ~= "water"
		and body:GetAttribute("Medium") ~= "air"
		and (testOddity or not (job.hunt or job.express or job.rescue or job.rules.par or job.rules.limit or job.rules.blind))
		and (testOddity or job.road >= Oddities.room and job.overtime == 0)
		and (testOddity or state.oddityDue)
	then
		state.oddityDue = nil
		job.oddity = testOddity or Oddities.pick(profile.oddities, math.random).id
	end
	remote:FireClient(player, "Job", {
		oddity = job.oddity,
		hunt = job.hunt,
		rescue = job.rescue,
		twists = job.twists,
		rules = job.rules,
		seconds = twistSeconds(job.twists, job.road),
		stops = #job.stops,
		overtime = job.overtime,
		overtimeSeconds = if job.overtime > 0
			then math.floor(job.road / Config.ParSpeed * Twists.Overtime.deadline * over.par + 0.5)
			else nil,
		new = profile ~= nil and profile.collection[tostring(offer.itemId)] == nil, -- the reveal card's NEW stamp
		itemId = offer.itemId,
		name = item.name,
		rarity = item.rarity,
		fragile = item.base.fragility >= 1,
		to = job.to,
		label = job.label,
		kind = job.kind,
		zone = job.zone,
		zonePos = job.zone.Position, -- the zone part itself may not have streamed in on the client yet
		pay = job.pay,
		par = parFor(job.road) * (if job.express then Config.Express.parFactor else 1),
		express = job.express,
	})
end

-- Where a vehicle can start: a boat needs water under it (else the slipway); anything that can't float needs
-- land (else the depot). The hovercraft goes anywhere.
local function launchSpot(name: string, at: CFrame): CFrame
	local medium = (VehicleSpecs[name] or {}).medium
	if not cityMode or medium == "both" then
		return at
	end
	local wet = World.overWater(at.Position)
	if medium == "water" and not wet and (World.slipway or World.nearestDock(at.Position)) then
		return (World.slipway or World.nearestDock(at.Position)) :: CFrame
	elseif medium ~= "water" and wet then
		return (citySpawn :: BasePart).CFrame * CFrame.new(0, 3, 0)
	end
	return at
end

local function placeVehicle(state: State, at: CFrame)
	local vehicle = state.vehicle
	if vehicle and vehicle.PrimaryPart then
		vehicle:PivotTo(at)
		vehicle.PrimaryPart.AssemblyLinearVelocity = Vector3.zero
		vehicle.PrimaryPart.AssemblyAngularVelocity = Vector3.zero
		state.lastV = Vector3.zero
		state.settleUntil = os.clock() + 2
		-- (the speed check's sample is left alone: a Reset right after a teleport must not hide it)
	end
end

local function sitDown(player: Player, state: State)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local seat = seatOf(state)
	if humanoid and seat and humanoid.Health > 0 then
		seat.Disabled = false
		if humanoid.SeatPart ~= seat then
			-- Rider onto the seat first: welded from wherever they stood (e.g. dropped off a truck's high seat on a
			-- switch), the client pulled the new vehicle 2 studs into the ground to meet them (found in play: E-Bike).
			character:PivotTo(seat.CFrame * CFrame.new(0, seat.Size.Y / 2 + 1.5, 0)) -- where the SeatWeld puts the root
		end
		seat:Sit(humanoid)
		state.settleUntil = os.clock() + 2 -- seating and streaming in the ground jolt the velocity
	end
end

local failJob: (player: Player, state: State, reason: string) -> () -- defined below; twists and deliver can end a job

-- A twist they didn't keep to: its extra pay is gone. A `lose` twist takes the parcel with it, unless Second Chance
-- (a skill, once a job) hands it back.
local function breakTwist(player: Player, state: State, id: string, why: string)
	local job = state.job
	if not job or job.broken[id] then
		return
	end
	job.broken[id] = true
	remote:FireClient(player, "Twist", { id = id, broken = true, why = why })
	if Twists.get(id).rule.lose then
		if not job.saved and math.random() < skill(player, "Lucky") then
			job.saved = true
			remote:FireClient(player, "Bonus", "SECOND CHANCE! The parcel's still good")
		else
			failJob(player, state, why)
		end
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
	local down = Config.RagdollSeconds * (1 - skill(player, "Bounce"))
	-- Wipeout: follow the flying rider and score how far and how high they went.
	local flight = { from = nil :: Vector3?, far = 0, high = 0 }
	local crashJob = state.job
	local crashAt = (state.vehicle and state.vehicle.PrimaryPart or seat).Position -- the server's own record
	task.spawn(function()
		local t0 = os.clock()
		while os.clock() - t0 < down and states[player] == state and state.ragdolled do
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
		local veteran = (Data.get(player) or { deliveries = 0 }).deliveries >= 3 -- no thieves in someone's first runs
		if cityMode and #walks > 0 and not state.thief and veteran and math.random() < Config.ThiefChance then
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

	task.delay(down, function()
		if states[player] ~= state or player.Character ~= character then
			return
		end
		setRagdoll(character, false)
		remote:FireClient(player, "Recover")
		-- The rider's position comes from their own game: a "landing" further than any real wipeout is a
		-- glitch or a teleport cheat. No record, and the vehicle goes back where it crashed.
		local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local believable = root ~= nil
			and ((root.Position - crashAt) * Vector3.new(1, 0, 1)).Magnitude <= Config.Wipeout.maxMetres * 3.6
		local payable = crashJob ~= nil and state.job == crashJob and not crashJob.wipeoutPaid
		local metres, coins = Bonuses.wipeout(flight.far, flight.high, if payable then (crashJob :: Job).pay else nil)
		local profile = Data.get(player)
		if profile and believable and metres >= Config.Wipeout.minMetres then
			if coins > 0 then
				(crashJob :: Job).wipeoutPaid = true
			end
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
		if state.vehicle and state.vehicle.PrimaryPart then
			-- Stand the scooter back up where the rider landed, facing the way it was going.
			local look = state.vehicle.PrimaryPart.CFrame.LookVector * Vector3.new(1, 0, 1)
			if look.Magnitude < 0.1 then
				look = Vector3.new(0, 0, 1)
			end
			local at = (if believable then (root :: BasePart).Position else crashAt) + Vector3.new(0, 2, 0)
			placeVehicle(state, CFrame.lookAt(at, at + look.Unit))
			state.lastPos = nil -- moved to where the rider landed (checked above): not a teleport
		end
		task.wait(0.15)
		state.ragdolled = false
		sitDown(player, state)
		if crashJob and state.job == crashJob and crashJob.rules.noCrash then
			breakTwist(player, state, "OneShot", "You crashed!")
		end
	end)
end

-- Daily challenges: today's list (rolled fresh each day), progress, and the reward when one completes.
-- The Shelf right now: what's on show, its rate, and the coins waiting to be collected.
local function rarityOf(id: number): string?
	local item = Items.get(id)
	return item and item.rarity
end
local function shelfNow(profile: { [string]: any })
	local ids = Shelf.best(profile.collection, profile.level, rarityOf)
	local rate = math.floor(Shelf.rate(ids, rarityOf) * (1 + Growth.skill("Manager", profile.skills)) + 0.5)
	local night = Growth.skill("Night", profile.skills)
	return {
		ids = ids,
		rate = rate,
		earned = Shelf.earned(rate, profile.shelf.at, os.time(), night),
		slots = Shelf.slots(profile.level),
		capHours = Config.Shelf.capHours + night,
	}
end
local function collectShelf(player: Player, profile: { [string]: any }): number
	local earned = shelfNow(profile).earned
	profile.shelf.at = os.time()
	if earned > 0 then
		Data.addCoins(player, earned)
	end
	return earned
end

local function today(): number
	return math.floor(os.time() / 86400)
end

-- Level and XP progress as player attributes, for the HUD's level badge and XP bar.
-- Also pays the level-up reward and shows the LEVEL UP popup for every level gained (from deliveries,
-- challenges, anything), unless `quiet` (joining: their level was already earned).
local function syncLevel(player: Player, profile: { [string]: any }, quiet: boolean?)
	local level, into, need = Progress.level(profile.xp)
	local before = profile.level
	if not quiet and level > before then
		local coins, unlocked = 0, {}
		for l = before + 1, level do
			coins += Config.LevelReward * l
		end
		for _, d in Config.Districts do
			if d.level > before and d.level <= level then
				table.insert(unlocked, d.label or d.name)
			end
		end
		Data.addCoins(player, coins)
		task.delay(2.5, function() -- after any delivery popup
			remote:FireClient(player, "LevelUp", { level = level, districts = unlocked, coins = coins })
		end)
	end
	profile.level = level
	profile.peak = math.max(profile.peak, level) -- skills stay learned after going global
	player:SetAttribute("Level", level)
	player:SetAttribute("Points", Growth.pointsLeft(profile.peak, profile.skills)) -- the CAREER button's badge
	player:SetAttribute("XpInto", into)
	player:SetAttribute("XpNeed", need)
	local stat = player:FindFirstChild("leaderstats") and (player :: any).leaderstats:FindFirstChild("Level")
	if stat then
		stat.Value = level
	end
end

local function thisWeek(): number
	return math.floor(os.time() / 604800)
end

local function scaled(player: Player, list: { any }): { any }
	for _, c in list do
		c.reward = math.floor(c.reward * tierPay(player) + 0.5)
	end
	return list
end
local function freshChallenges(player: Player, profile: { [string]: any })
	if profile.challenges.day ~= today() then
		profile.challenges = { day = today(), list = scaled(player, Daily.challenges(today(), player.UserId)) }
	end
	if profile.weekly.week ~= thisWeek() then
		profile.weekly = { week = thisWeek(), list = scaled(player, Daily.weekly(thisWeek(), player.UserId)) }
	end
end

-- The Courier Season (src/shared/Season.luau): points from the core loop; each tier pays as it's reached.
local function seasonNow(): (number, { [string]: any })
	local d = os.date("!*t") :: any
	return Season.id(d.year, d.month), d
end
local function seasonPoints(player: Player, profile: { [string]: any }, amount: number)
	local id, d = seasonNow()
	for _, tier in Season.add(profile.season, id, amount) do
		local coins = Season.coins(tier)
		Data.addCoins(player, coins)
		local paint = Config.SeasonPaints[d.month]
		if tier == Season.TIERS and not table.find(profile.seasonPaints, paint.hex) then
			table.insert(profile.seasonPaints, paint.hex)
			remote:FireClient(player, "Bonus", `SEASON COMPLETE! +{coins} and the {paint.name} paint (Garage)`)
		else
			remote:FireClient(player, "Bonus", `Season tier {tier}! +{coins} coins`)
		end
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
		seasonPoints(player, profile, Season.DAILY)
	end
	for _, c in Daily.bump(profile.weekly.list, kind, amount, absolute) do
		Data.addCoins(player, c.reward)
		profile.xp += Daily.WEEKLY_XP
		syncLevel(player, profile)
		remote:FireClient(player, "Bonus", `WEEKLY QUEST DONE: {c.text}! +{c.reward}`)
		seasonPoints(player, profile, Season.WEEKLY)
	end
end

-- Server goal (co-op, Config.Coop): one delivery count for everyone; reach it before time runs out and
-- everyone here is paid. Published as workspace attributes for the HUD.
local function newCoopRound()
	workspace:SetAttribute("CoopDone", false)
	workspace:SetAttribute("CoopCount", 0)
	workspace:SetAttribute("CoopTarget", math.max(Config.Coop.min, Config.Coop.perPlayer * #Players:GetPlayers()))
	workspace:SetAttribute("CoopEnds", workspace:GetServerTimeNow() + Config.Coop.minutes * 60)
end
local function coopDelivered()
	if workspace:GetAttribute("CoopDone") then
		return -- reached this round: the next goal starts when the timer runs out
	end
	local count = (workspace:GetAttribute("CoopCount") or 0) + 1
	workspace:SetAttribute("CoopCount", count)
	if count >= (workspace:GetAttribute("CoopTarget") or math.huge) then
		workspace:SetAttribute("CoopDone", true)
		for _, p in Players:GetPlayers() do
			Data.addCoins(p, Config.Coop.reward)
		end
		remote:FireAllClients("Announce", {
			text = `SERVER GOAL REACHED! Everyone gets +{Config.Coop.reward}`,
			rarity = "Epic",
		})
	end
end
newCoopRound()
task.spawn(function()
	while true do
		task.wait(5)
		if workspace:GetServerTimeNow() > (workspace:GetAttribute("CoopEnds") or 0) then
			newCoopRound() -- a fresh goal, sized for whoever's here now
		end
	end
end)

-- Golden parcels (Config.GoldenParcels): hidden on the pavements; ride into one to grab it. Parcel Rain drops
-- extra ones on the Hub that vanish after a minute. The client spins and sparkles them (Golden.client).
local goldenFolder = Instance.new("Folder")
goldenFolder.Name = "GoldenParcels"
goldenFolder.Parent = workspace
-- the big world has no pavement walks: its golden parcels hide on the verges (WorldSecrets.golden)
local worldModel = workspace:FindFirstChild("World")
local worldOrigin = worldModel and worldModel:GetAttribute("Origin") :: Vector3?
local goldenSpots = if worldOrigin then require(Shared.WorldSecrets).golden else {}
local function spawnGolden(rain: boolean, there: Vector3?)
	local at: Vector3
	if there then
		at = there
	elseif cityMode and #walks == 0 and #goldenSpots > 0 then
		local hub = citySpawn and citySpawn.Position
		local pool = {}
		for _, g in goldenSpots do
			local spot = (worldOrigin :: Vector3) + Vector3.new(g[1], g[2], g[3])
			if not rain or not hub or (spot - hub).Magnitude < 700 then -- Parcel Rain: round the Hub
				table.insert(pool, spot)
			end
		end
		if #pool == 0 then
			return
		end
		for _ = 1, 10 do -- a free spot: not where one already is
			at = pool[math.random(#pool)]
			local taken = false
			for _, other in goldenFolder:GetChildren() do
				taken = taken or ((other :: BasePart).Position - at).Magnitude < 5
			end
			if not taken then
				break
			end
		end
	elseif cityMode and #walks > 0 then
		local pool = walks
		if rain then
			pool = {}
			for _, w in walks do
				if w.district == "Hub" then
					table.insert(pool, w)
				end
			end
			pool = if #pool > 0 then pool else walks
		end
		local walk = pool[math.random(#pool)]
		at = WalkMath.at(walk, math.random() * walk.length) + Vector3.new(0, 2.4, 0)
	else
		return
	end
	local p = part({
		Name = "Golden",
		Size = Vector3.new(2, 2, 2),
		CFrame = CFrame.new(at),
		Color = Color3.fromRGB(255, 200, 40),
		Material = Enum.Material.Foil,
		CanCollide = false,
		CanQuery = false,
		CanTouch = false,
		Parent = goldenFolder,
	})
	p:SetAttribute("Rain", rain)
	local light = Instance.new("PointLight")
	light.Color, light.Range, light.Brightness = Color3.fromRGB(255, 210, 80), 12, 2
	light.Parent = p
	if rain then
		task.delay(60, function()
			if p.Parent then
				p:Destroy()
			end
		end)
	end
end
for _ = 1, Config.GoldenParcels.count do
	spawnGolden(false)
end
local function grabGolden(player: Player, p: BasePart)
	local visit, profile = visits[player], Data.get(player)
	if not visit or not profile or os.clock() - visit.lastGrab < 1 or not p.Parent then
		return
	end
	visit.lastGrab = os.clock()
	local rain = p:GetAttribute("Rain") == true
	p:Destroy()
	local coins = Session.giftCoins(Config.GoldenParcels.coins, profile.level) * tierPay(player)
	Data.addCoins(player, coins)
	profile.stats.goldenFound += 1
	remote:FireClient(player, "Golden", { coins = coins, found = profile.stats.goldenFound })
	if not rain then
		task.delay(Config.GoldenParcels.respawn, spawnGolden, false)
	end
end
task.spawn(function()
	local range = Config.GoldenParcels.grabRange
	while true do
		task.wait(0.2)
		for player in visits do
			local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if root then
				for _, p in goldenFolder:GetChildren() do
					if ((p :: BasePart).Position - root.Position).Magnitude <= range then
						grabGolden(player, p :: BasePart)
						break
					end
				end
			end
		end
	end
end)

local endContract: () -> () -- defined with deliver
local gooseIn: (length: number) -> () -- and with the goose
-- Server events (Config.ServerEvents): every few minutes, two minutes of something for everyone.
task.spawn(function()
	local E = Config.ServerEvents
	local round = 0
	workspace:SetAttribute("EventNext", workspace:GetServerTimeNow() + E.every / 2)
	task.wait(E.every / 2) -- the first one comes four minutes in
	while true do
		round += 1
		local event = Session.eventFor(round)
		local text = event.text
		eventDistrict = nil
		if event.district then
			local names = {}
			for _, d in Config.Districts do
				if d.level <= 10 then -- somewhere most players can reach
					table.insert(names, d)
				end
			end
			local d = names[math.random(#names)]
			eventDistrict = d.name
			text = string.format(text, d.label or d.name)
		end
		activeEvent = event
		workspace:SetAttribute("EventName", event.name)
		workspace:SetAttribute("EventText", text)
		workspace:SetAttribute("EventUntil", workspace:GetServerTimeNow() + E.length)
		remote:FireAllClients("Announce", { text = `{event.name}! {text}`, rarity = "Legendary" })
		if event.goose then
			gooseIn(E.length)
		end
		if event.rain then
			for k = 1, event.rain do
				task.delay(k * 0.4, spawnGolden, true)
			end
		end
		task.wait(E.length)
		activeEvent, eventDistrict = nil, nil
		if event.contract then
			endContract()
		end
		workspace:SetAttribute("EventName", nil)
		workspace:SetAttribute("EventNext", workspace:GetServerTimeNow() + E.every - E.length)
		task.wait(E.every - E.length)
	end
end)

-- Playtime gifts: what each is worth to this player, and whether it's claimed.
local function sendGifts(player: Player)
	local visit, profile = visits[player], Data.get(player)
	if not visit or not profile then
		return
	end
	local list = {}
	for k, g in Config.PlaytimeGifts do
		list[k] = {
			minutes = g.minutes,
			coins = g.coins and Session.giftCoins(g.coins, profile.level) * tierPay(player),
			lucky = g.lucky,
			rare = g.rare,
			claimed = visit.claimed[k] == true,
		}
	end
	remote:FireClient(player, "Gifts", { elapsed = os.clock() - visit.joinedAt, list = list })
end

-- Hot Contracts: everyone's best pace (seconds over par, so a long job is as good as a short one) while one is on.
local racers: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	racers[player] = nil
end)
local function racePace(player: Player, pace: number)
	if pace < (racers[player] or math.huge) then
		racers[player] = pace
		local place = 1
		for other, theirs in racers do
			place += if other ~= player and theirs < pace then 1 else 0
		end
		task.delay(3, function()
			remote:FireClient(player, "Bonus", `HOT CONTRACT: you're #{place} right now!`)
		end)
	end
end
endContract = function()
	local list = {}
	for player in racers do
		if player.Parent then
			table.insert(list, player)
		end
	end
	table.sort(list, function(a, b)
		return racers[a] < racers[b]
	end)
	local names = {}
	for place, prize in Config.Contract.prizes do
		local player = list[place]
		if player then
			local coins = math.floor(prize * (1 + Config.Contract.perRacer * (#list - 1)) * tierPay(player) + 0.5)
			Data.addCoins(player, coins)
			if place == 1 then
				Data.bump(player, "contracts")
			end
			remote:FireClient(player, "Bonus", `HOT CONTRACT #{place}! +{coins}`)
			table.insert(names, `{place}. {player.DisplayName}`)
		end
	end
	if #names > 0 then
		remote:FireAllClients(
			"Announce",
			{ text = "HOT CONTRACT  " .. table.concat(names, "   "), rarity = "Legendary" }
		)
	end
	table.clear(racers)
end

local function deliver(player: Player, state: State)
	local job = state.job :: Job
	local item = Items.get(job.itemId) :: Items.Item
	local seconds = os.clock() - job.startedAt
	local par = parFor(job.road)
	local profileNow = Data.get(player)
	-- Anti-cheat, first: faster than the fastest possible ride, or tainted by the speed sampling. A
	-- rejected delivery counts for nothing (no coins, XP, challenges, collection or history).
	local body = state.vehicle and state.vehicle.PrimaryPart
	local ridden = body and body:GetAttribute("Vehicle") or "Scooter"
	local top = Handling.topSpeed(ridden, upgradesOf(player, ridden), classOf[ridden])
	local fastest = job.distance / (top * 1.5)
	if seconds < fastest or job.tainted then
		warn(player.Name, "impossible delivery (too fast, or the vehicle teleported); rejected")
		failJob(player, state, "Delivery rejected")
		return
	end
	local condition = state.condition
	if profileNow and profileNow.insured then
		condition = math.max(condition, Config.Products.Insurance.floor)
		profileNow.insured = false
	end
	-- the pay: Formula.delivery (tested), from the delivery bonuses (Bonuses.luau) and the passes
	local key = tostring(job.itemId)
	local collection = if profileNow then profileNow.collection else {}
	local isNew = collection[key] == nil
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
		friends = Social.friendsHere(player),
		convoy = Social.convoy(player),
		event = Bonuses.event((os.date("!*t") :: any).month, item.base.id),
		tip = math.random() < Config.TipChance * (1 + skill(player, "Tips")),
		express = job.express == true and seconds <= par * Config.Express.parFactor,
	})
	Social.delivered(player)
	-- session hooks: the delivery chain and any server event running now
	local visit = visits[player]
	if visit then
		visit.chain = Session.chainNext(visit.chain, visit.lastAt, os.clock(), skill(player, "Chain"))
		visit.lastAt = os.clock()
		player:SetAttribute("Chain", visit.chain)
		player:SetAttribute("ChainUntil", workspace:GetServerTimeNow() + Config.Chain.window + skill(player, "Chain"))
		local chainMult = Session.chainMult(visit.chain)
		if chainMult > 1 then
			bonus *= chainMult
			table.insert(bonusLines, `Chain x{visit.chain} +{math.floor((chainMult - 1) * 100 + 0.5)}%`)
		end
	end
	local eventMult = Session.eventMult(activeEvent, eventDistrict, item.base.fragility >= 1, job.district)
	if eventMult > 1 then
		bonus *= eventMult
		table.insert(bonusLines, `{activeEvent.name} x{eventMult}`)
	end
	if job.accuracy then -- airdrop: the closer to the centre, the more
		local extra = Config.Airdrop.bullseye * job.accuracy
		bonus *= 1 + extra
		table.insert(
			bonusLines,
			`{if job.accuracy >= 0.85 then "Bullseye" else "On target"} +{math.floor(extra * 100 + 0.5)}%`
		)
	end
	if job.slam then
		local extra = job.slam.extra
		if profileNow then
			extra *= (1 + Company.perk(profileNow, "slam")) * Company.market(profileNow).slam
		end
		bonus *= 1 + extra
		table.insert(bonusLines, 1, `{job.slam.name}! +{math.floor(extra * 100 + 0.5)}%`)
	end
	if activeEvent and activeEvent.contract then
		bonus *= Config.Contract.pay
		table.insert(bonusLines, `Hot Contract x{Config.Contract.pay}`)
		racePace(player, seconds / math.max(par, 1))
	end
	if job.smashed >= 5 then
		local extra = math.min(Config.Smash.most, job.smashed * Config.Smash.each)
		bonus *= 1 + extra
		table.insert(bonusLines, `{job.smashed} things smashed +{math.floor(extra * 100 + 0.5)}%`)
	end
	local stars = if job.hunt then Hunts.stars(job.hits) else nil
	if stars and profileNow then
		local extra = Hunts.starPay[stars]
		bonus *= 1 + extra
		table.insert(
			bonusLines,
			1,
			`{Hunts.get(job.hunt :: string).name}: {stars} star{if stars > 1 then "s" else ""}`
				.. (if extra > 0 then ` +{math.floor(extra * 100 + 0.5)}%` else "")
		)
		profileNow.hunts[job.hunt :: string] = math.max(profileNow.hunts[job.hunt :: string] or 0, stars)
	end
	-- twists: the ones only the finish can settle, then the pay for those kept
	local rules = job.rules
	for _, id in job.twists do
		local rule = Twists.get(id).rule
		if
			(rule.par and seconds > par * rule.par)
			or (rule.minCondition and condition < rule.minCondition)
			or (rule.air and job.air < rule.air)
			or (rule.nearMiss and job.nearMisses < rule.nearMiss)
		then
			job.broken[id] = true
		end
	end
	local over = Twists.overtime(job.overtime)
	local overKept = job.overtime > 0
		and seconds <= par * Twists.Overtime.deadline * over.par
		and condition >= Twists.Overtime.minCondition
	bonus *= twistPay(player, job.twists, job.broken, if overKept then job.overtime else 0)
	-- mastery: a job more on this vehicle and in this district, and what those ranks pay
	local grown, ranksUp, rankCoins = {}, 0, 0
	if profileNow then
		local V, D = profileNow.vehicleJobs, profileNow.districtCounts
		for _, m in { { "vehicle", V, ridden }, { "district", D, job.district } } do
			local kind, counts, key2 = m[1] :: string, m[2] :: any, m[3] :: string?
			if key2 then
				local rank = Growth.rank(kind, counts[key2] or 0)
				local after, into, need = Growth.rank(kind, (counts[key2] or 0) + 1)
				bonus *= Growth.masteryPay(kind, rank)
				table.insert(grown, {
					kind = kind,
					id = key2,
					rank = after,
					into = into,
					need = need,
					up = after > rank,
					prize = if after > rank then Growth.prize(kind, after) else nil,
				})
				if after > rank then
					ranksUp += 1
					rankCoins += Growth.prize(kind, after) or 0
				end
			end
		end
		V[ridden] = (V[ridden] or 0) + 1
	end
	local multiplier = Formula.multiplier(
		Store.hasPass(player, "DoublePay"),
		Store.hasPass(player, "VIP"),
		profileNow ~= nil and os.time() < profileNow.luckyUntil,
		if profileNow then profileNow.rank else 0,
		Config.Promotion.payStep
	)
	local result = Formula.delivery(
		job.pay,
		condition + (100 - condition) * skill(player, "Salvage"),
		seconds,
		par,
		job.crashed,
		Config.SpeedBonus,
		Config.CleanBonus,
		if job.kind == "customer" then Config.HandoffBonus else 0,
		bonus,
		multiplier
	)
	local handoffBonus = result.handoff
	local records: { string } = {}
	coopDelivered()
	Data.addCoins(player, result.total + rankCoins)
	local crewCoins = CompanyServer.payday(player) -- the couriers pay in with every delivery
	local profile = Data.get(player)
	local xp = Progress.xpFor(result.total / job.payScale) * (if Bonuses.weekend(os.time()) then 2 else 1) -- Weekend Double XP
	xp = math.floor(
		xp
				* (1 + skill(player, "Study"))
				* (1 + (if profile
					then (profile.prestige.perks.FastLearner or 0) * Career.Prestige.perks.FastLearner.xp
					else 0))
			+ 0.5
	)
	if profile and overKept and job.overtime > profile.overtime.best then
		profile.overtime.best = job.overtime -- the next one opens, and that's what they're on unless they turn it down
		profile.overtime.on = job.overtime + 1
		task.delay(4, function()
			remote:FireClient(player, "Bonus", `OVERTIME {job.overtime} CLEARED! {job.overtime + 1} is open`)
		end)
	end
	if profile then
		if profile.deliveries == 0 then
			xp = math.max(xp, Progress.needed(1)) -- the first delivery is always a level-up
		end
		profile.xp += xp
		syncLevel(player, profile)
		profile.deliveries += 1
		player:SetAttribute("Deliveries", profile.deliveries) -- the HUD reveals the menus after the first
		Track.delivered(player, profile.deliveries, job.hunt, stars)
		local entry = profile.collection[key] or { n = 0, best = 0 }
		entry.n += 1
		entry.best = math.max(entry.best, math.floor(state.condition + 0.5))
		profile.collection[key] = entry
		if entry.n == 1 then -- a new item for the Dex: a milestone?
			local count = 0
			for _ in profile.collection do
				count += 1
			end
			local reward = Bonuses.dexMilestone(count)
			if reward then
				Data.addCoins(player, reward)
				task.delay(4, function()
					remote:FireClient(player, "Bonus", `Dex milestone: {count} items! +{reward} coins`)
				end)
			end
			if have >= variants then -- this one finished the set: every variant of the object delivered
				Data.addCoins(player, Config.SetReward)
				remote:FireAllClients("Announce", {
					text = `{player.DisplayName} completed the {item.base.name} set! +{Config.SetReward}`,
					rarity = "Legendary",
				})
			end
		end
		profile.streak = if job.crashed then 0 else profile.streak + 1
		player:SetAttribute("Streak", profile.streak) -- the HUD's clean-streak counter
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
		seasonPoints(player, profile, Season.DELIVERY)
		challenge(player, "coins", result.total)
		if job.slam then
			Data.bump(player, "slams")
			challenge(player, "slam", 1)
		end
		local kept = 0
		for _, id in job.twists do
			kept += if job.broken[id] then 0 else 1
		end
		if kept > 0 then
			challenge(player, "twist", kept)
		end
		if ranksUp > 0 then
			challenge(player, "mastery", ranksUp)
		end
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
		-- personal bests (the Delivered screen shows NEW RECORD)
		if result.total > profile.stats.bestPay and profile.deliveries > 1 then
			table.insert(records, `Biggest payout: {result.total}`)
		end
		if profile.streak > profile.stats.bestStreak and profile.streak >= 3 then
			table.insert(records, `Longest clean streak: {profile.streak}`)
		end
		profile.stats.bestPay = math.max(profile.stats.bestPay, result.total)
		profile.stats.bestStreak = math.max(profile.stats.bestStreak, profile.streak)
		if job.kind == "customer" then
			profile.stats.customersServed += 1
		end
	end
	if Config.AnnounceRarities[item.rarity] and not job.hunt then
		remote:FireAllClients(
			"Announce",
			{ text = `{player.DisplayName} delivered a {string.upper(item.rarity)} {item.name}!`, rarity = item.rarity }
		)
	end
	remote:FireClient(player, "Delivered", {
		new = isNew, -- first time in their Dex: the result screen stamps it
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
		records = records,
		twists = job.twists,
		broken = job.broken,
		overtime = job.overtime,
		overtimeKept = overKept,
		grown = grown,
		crew = crewCoins,
		stars = stars,
	})
	state.lastStop = if job.to == "house" then "house" else "depot"
	makeOffers(player, state)
end

failJob = function(player: Player, state: State, reason: string)
	remote:FireClient(player, "Lost", reason)
	local profile = Data.get(player)
	if profile then
		profile.streak = 0 -- a lost parcel ends the clean streak
		player:SetAttribute("Streak", 0)
	end
	makeOffers(player, state) -- pick again
end

---------------------------------------------------------------------------- the launch delivery (Config.Slam)

-- One of several drops done: the light moves on to the next. False when that was the last.
local function onToNextStop(player: Player, state: State): boolean
	local job = state.job :: Job
	local nextStop = table.remove(job.stops, 1)
	if not nextStop then
		return false
	end
	job.zone.CFrame = zoneCFrame(nextStop.Position)
	remote:FireClient(player, "Stop", { zonePos = job.zone.Position, left = #job.stops })
	if job.rescue then
		job.rescue = nil
		CompanyServer.rescued(player)
	else
		remote:FireClient(player, "Bonus", `Drop done! {#job.stops + 1} to go`)
	end
	return true
end

-- Puts the rider and vehicle back together where they came down.
local function getUp(player: Player, state: State, at: Vector3, seconds: number)
	local character = player.Character :: Model
	task.delay(seconds, function()
		if states[player] ~= state or player.Character ~= character then
			return
		end
		setRagdoll(character, false)
		remote:FireClient(player, "Recover")
		local body = state.vehicle and state.vehicle.PrimaryPart
		if body then
			local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
			look = if look.Magnitude < 0.1 then Vector3.zAxis else look.Unit
			placeVehicle(state, CFrame.lookAt(at + Vector3.new(0, 2, 0), at + Vector3.new(0, 2, 0) + look))
			state.lastPos = nil -- brought to the rider: not a teleport
		end
		task.wait(0.15)
		state.ragdolled = false
		sitDown(player, state)
		if state.job and state.parcel and not parcelAttached(state) then
			attachParcel(state)
			state.parcel:SetNetworkOwner(player)
		end
	end)
end

-- They're down at `at` (nil: never landed). On the rings it's delivered; anywhere else it's a crash.
local function landSlam(player: Player, state: State, at: Vector3?)
	local slam, character, parcel = state.slam, player.Character, state.parcel
	if not slam or not character then
		return
	end
	state.slam = nil
	slam.hug:Destroy()
	setRagdoll(character, true)
	local job = state.job
	if not job or job ~= slam.job or not parcel then
		getUp(player, state, at or slam.from, 1)
		return
	end
	parcel.Massless, parcel.CanCollide = false, true
	state.softUntil = os.clock() + 2.5
	local spot = at or slam.from
	local off, flown = flatDistance(spot, job.zone.Position), flatDistance(spot, slam.from)
	local extra, name = nil :: number?, nil :: string?
	if at and math.abs(at.Y - job.zone.Position.Y) < Config.DropHeight then
		extra, name = Slam.score(off, flown)
	end
	remote:FireClient(
		player,
		"SlamDown",
		{ name = name, off = math.floor(off / 3.6 + 0.5), flown = math.floor(flown / 3.6) }
	)
	job.air += os.clock() - slam.at -- it's airtime (SHOW-OFF)
	if extra and name then
		getUp(player, state, spot, 1.2)
		job.slam = { extra = extra, name = name }
		if not onToNextStop(player, state) then
			deliver(player, state)
		end
		return
	end
	job.crashed = true
	Data.bump(player, "crashes")
	state.condition = math.max(
		0,
		state.condition
			- Config.Slam.missDamage * Handling.damageTaken(vehicleOf(state), upgradesOf(player, vehicleOf(state)))
	)
	parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
	state.detachedAt = os.clock()
	if job.rules.noCrash then
		breakTwist(player, state, "OneShot", "You missed!")
	end
	getUp(player, state, spot, Config.RagdollSeconds * (1 - skill(player, "Bounce")))
end

local function launchSlam(player: Player, state: State)
	local S, job, parcel, seat = Config.Slam, state.job, state.parcel, seatOf(state)
	local body = state.vehicle and state.vehicle.PrimaryPart
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if
		not (job and parcel and seat and body and humanoid and root)
		or job.kind ~= "address"
		or classOf[vehicleOf(state)] == "air"
		or state.ragdolled
		or state.slam
		or seat.Occupant ~= humanoid
		or not parcelAttached(state)
		or os.clock() - (state.lastSlam or -math.huge) < S.cooldown
	then
		return
	end
	local v = body.AssemblyLinearVelocity
	if (v * Vector3.new(1, 0, 1)).Magnitude < S.minSpeed * 0.8 then -- (a little slack: their speed reaches us late)
		return
	end
	state.ragdolled, state.lastSlam, state.tiltSince = true, os.clock(), nil
	local weldToSeat = seat:FindFirstChild("SeatWeld")
	if weldToSeat then
		weldToSeat:Destroy()
	end
	seat.Disabled = true
	humanoid.Sit = false
	detachParcel(state)
	-- the parcel in their arms, out in front (it leads: they fly head first)
	parcel.Massless, parcel.CanCollide = true, false
	parcel.CFrame = root.CFrame * CFrame.new(0, 1.2 + parcel.Size.Y / 2, -0.6)
	local hug = Instance.new("WeldConstraint")
	hug.Part0, hug.Part1 = root, parcel
	hug.Parent = parcel
	local velocity = Slam.velocity(v)
	local slam = { at = os.clock(), from = root.Position, velocity = velocity, job = job, hug = hug }
	state.slam = slam
	remote:FireClient(player, "Slam", velocity)
	task.delay(S.maxTime + 1, function()
		if states[player] == state and state.slam == slam then
			landSlam(player, state, nil) -- never heard from them
		end
	end)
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

local ready: { [Player]: boolean } = {} -- their loading screen has lifted (the message Ready)
Players.PlayerRemoving:Connect(function(player)
	ready[player] = nil
end)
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
	local profile = Data.get(player) :: { [string]: any }
	local firstRide = profile.deliveries == 0 and World.firstStart ~= nil
	if cityMode then
		at = if firstRide then World.firstStart :: CFrame else (citySpawn :: BasePart).CFrame * CFrame.new(0, 3, 0)
		pcall(function()
			player:RequestStreamAroundAsync(at.Position) -- load the depot before dropping them into it
		end)
	end
	at = launchSpot(profile.equipped, at)
	state.vehicle = Vehicles.build(
		player,
		profile.equipped,
		at,
		Shop.upgradesOf(profile, profile.equipped),
		Tuning.look(profile, profile.equipped)
	)
	state.lastPos = nil -- respawned somewhere else: not a teleport hack
	root.CFrame = at + Vector3.new(0, 3, 0)
	task.wait(0.2)
	sitDown(player, state)
	-- Joining: held still until their loading screen says the ground is in (Loading.client). Their machine runs the
	-- vehicle's physics, and it fell through ground that hadn't arrived yet, then crashed into it.
	local body = state.vehicle.PrimaryPart
	if not ready[player] and body then
		body.Anchored = true
		local since = os.clock()
		while not ready[player] and os.clock() - since < 25 and states[player] == state and player.Parent do
			task.wait(0.1)
		end
		if states[player] ~= state or not body.Parent then
			return -- left, or respawned meanwhile
		end
		ready[player] = true
		body.Anchored = false
		body:SetNetworkOwner(player)
		state.settleUntil = os.clock() + 2
	end
	makeOffers(player, state, at.Position)
	if firstRide and state.offers then
		startJob(player, state, state.offers[1]) -- no menu first: the pillow is on board and the ramp's ahead
		-- Tutorial.client starts on this. An attribute, not a message: one sent this early can go to another listener.
		player:SetAttribute("FirstDrop", (state.job :: Job).zone.Position)
		Track.step(player, 2)
	end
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
		profile.place = Travel.here()
		coins.Value = profile.coins
		syncLevel(player, profile, true)
		shareSkills(player, profile)
		player:SetAttribute("Deliveries", profile.deliveries)
		if profile.deliveries == 0 then
			Track.step(player, 1)
		end
		player:SetAttribute("Streak", profile.streak)
		player:SetAttribute("Music", profile.settings.music ~= false)
		player:SetAttribute("Sfx", profile.settings.sfx ~= false)
		player:SetAttribute("Motion", profile.settings.motion ~= false)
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
		if Bonuses.weekend(os.time()) and profile.deliveries > 0 then
			task.delay(10, function()
				remote:FireClient(player, "Bonus", "WEEKEND: Double XP on every delivery!")
			end)
		end
		local crewCoins = CompanyServer.joined(player, profile)
		if crewCoins > 0 then
			task.delay(6, function()
				remote:FireClient(player, "WhileAway", { coins = crewCoins })
			end)
		end
		if profile.shelf.at == 0 then
			profile.shelf.at = os.time() -- the shelf starts earning from their first visit
		else
			local shelf = collectShelf(player, profile)
			if shelf > 0 then
				task.delay(9, function()
					remote:FireClient(player, "Bonus", `Your shelf earned +{shelf} coins while you were away!`)
				end)
			end
		end
		local streak, reward = Daily.login(profile.daily.day, profile.daily.streak, today())
		if streak and reward then
			profile.daily = { day = today(), streak = streak }
			Data.addCoins(player, reward)
			if profile.deliveries > 0 then -- paid quietly on a first visit: nothing talks over the first ride
				task.delay(4, function() -- once they're on the scooter
					remote:FireClient(player, "Bonus", `Day {streak} login streak! +{reward} coins`)
				end)
			end
		end
		freshChallenges(player, profile)
		visits[player] =
			{ joinedAt = os.clock(), claimed = {}, chain = 0, lastAt = nil, rare = nil, lastGrab = 0, twists = {} }
		player:SetAttribute("SessionStart", workspace:GetServerTimeNow()) -- the GIFTS button counts from here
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
	Track.quit(
		player,
		if not state
			then "loading"
			elseif state.ragdolled then "crashed"
			elseif state.inGarage then "garage"
			elseif not state.job then "no job"
			elseif state.job.hunt then "special delivery"
			else "riding"
	)
	if state then
		cleanup(state)
		states[player] = nil
	end
	visits[player] = nil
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
	if job.rules.nearMiss then
		local n = job.nearMisses
		remote:FireClient(player, "Twist", { id = "Daredevil", done = n >= job.rules.nearMiss, count = n })
	end
	remote:FireClient(player, "Bonus", "Near miss! +" .. Config.NearMissCoins)
end

-- What's chasing them caught them. Each client runs its own chase, so it's the rider's own machine that says so.
-- shortcut: a cheat can stay quiet and keep three stars (+50% on one job in three). Move the attacks here if it matters.
local function onHuntHit(player: Player, state: State)
	local job, parcel, body = state.job, state.parcel, state.vehicle and state.vehicle.PrimaryPart
	local now = os.clock()
	if not job or not job.hunt or not parcel or not body or now - job.lastHit < 0.8 then
		return
	end
	job.lastHit = now
	job.hits += 1
	local ridden = body:GetAttribute("Vehicle") or "Scooter"
	local damage = Hunts.get(job.hunt).damage * Handling.damageTaken(ridden, upgradesOf(player, ridden))
	state.condition = Hunts.hurt(state.condition, damage)
	parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
	remote:FireClient(player, "Hit", damage)
end

-- Hedges, benches and lamp posts they've gone through (Smash.client sends a count twice a second at most).
local function onSmash(player: Player, state: State, count: any)
	local job, body = state.job, state.vehicle and state.vehicle.PrimaryPart
	if job and body and type(count) == "number" and count == count and body.AssemblyLinearVelocity.Magnitude > 5 then
		local n = math.clamp(math.floor(count), 0, 12)
		job.smashed += n
		Data.bump(player, "smashed", n)
	end
end

---------------------------------------------------------------------------- the giant goose (Hunts.Goose)

local goose: { path: { Vector3 }, at: number, hp: number, max: number, by: { [Player]: number }, last: { [Player]: number } }? =
	nil

gooseIn = function(length: number)
	local world = workspace:FindFirstChild("World")
	local road = world and world:FindFirstChild("Roads") and world.Roads:FindFirstChild(Hunts.Goose.road)
	if not road then
		return
	end
	local tops = {}
	for _, p in road:GetChildren() do
		if p.Name == "Road" and p:IsA("Part") then
			table.insert(tops, p.Position + p.CFrame.UpVector * p.Size.Y / 2)
		end
	end
	table.sort(tops, function(a, b)
		return a.X < b.X
	end)
	local path, text = {}, {}
	for _, at in tops do
		if #path == 0 or (at - path[#path]).Magnitude > 45 then
			table.insert(path, at)
			table.insert(text, string.format("%.1f,%.1f,%.1f", at.X, at.Y, at.Z))
		end
	end
	if #path < 2 then
		return
	end
	local max = Hunts.Goose.hp + Hunts.Goose.perPlayer * math.max(0, #Players:GetPlayers() - 1)
	local g = { path = path, at = workspace:GetServerTimeNow(), hp = max, max = max, by = {}, last = {} }
	goose = g
	workspace:SetAttribute("GoosePath", table.concat(text, ";"))
	workspace:SetAttribute("GooseHp", 1)
	workspace:SetAttribute("GooseAt", g.at) -- last: Goose.client starts on this
	task.delay(length, function()
		if goose == g then -- nobody got it down: off it goes
			goose = nil
			workspace:SetAttribute("GooseAt", nil)
		end
	end)
end

local function onRam(player: Player, state: State)
	local g, body = goose, state.vehicle and state.vehicle.PrimaryPart
	if not g or not body or state.ragdolled then
		return
	end
	local G = Hunts.Goose
	local now = workspace:GetServerTimeNow()
	local at = Hunts.walk(g.path, G.speed, now - g.at)
	-- the client says it hit a foot; it has to be about there, moving, and not again straight away
	local speed = math.max(body.AssemblyLinearVelocity.Magnitude, state.lastV.Magnitude)
	if flatDistance(body.Position, at) > 60 or speed < G.ram * 0.6 or now - (g.last[player] or 0) < G.cooldown then
		return
	end
	g.last[player] = now
	local hurt = math.min(speed, 120)
	g.hp -= hurt
	g.by[player] = (g.by[player] or 0) + hurt
	workspace:SetAttribute("GooseHp", math.max(0, g.hp / g.max))
	if g.hp > 0 then
		return
	end
	goose = nil
	workspace:SetAttribute("GooseDown", at)
	workspace:SetAttribute("GooseAt", nil)
	if workspace:GetAttribute("EventName") == Config.ServerEvents.goose.name then
		workspace:SetAttribute("EventName", nil) -- or the HUD goes on asking for it to be rammed
	end
	for who, done in g.by do
		if who.Parent then
			local coins = math.floor((G.reward + G.share * done / g.max) * tierPay(who) + 0.5)
			Data.addCoins(who, coins)
			Data.bump(who, "geese")
			remote:FireClient(who, "Bonus", `GOOSE DOWN! +{coins}`)
		end
	end
	for k = 1, G.parcels do -- it bursts into golden parcels, all round where it fell
		local a = k / G.parcels * math.pi * 2
		local r = 14 + (k % 3) * 9
		task.delay(1.4 + k * 0.05, spawnGolden, true, at + Vector3.new(math.cos(a) * r, 2.4, math.sin(a) * r))
	end
	remote:FireAllClients(
		"Announce",
		{ text = "THE GIANT GOOSE IS DOWN! Grab the golden parcels!", rarity = "Legendary" }
	)
end

-- The CAREER screen.
local function sendCareer(player: Player)
	local profile = Data.get(player)
	if profile then
		remote:FireClient(player, "Career", {
			level = profile.level,
			peak = profile.peak,
			skills = profile.skills,
			vehicles = profile.vehicleJobs,
			owned = profile.vehicles,
			districts = profile.districtCounts,
			overtime = profile.overtime,
		})
	end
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
		seasonPaints = profile.seasonPaints,
		tuning = profile.tuning,
		owned = profile.owned,
		tier = profile.tier,
		upgrades = profile.upgrades,
		buildings = profile.buildings,
		prestige = profile.prestige,
		company = profile.company,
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
-- `test` (the loaner of the day, or the Studio test panel): ride it without owning it, and leave the save's equipped vehicle alone.
local function switchVehicle(player: Player, state: State, name: string, test: boolean?): boolean
	local profile = Data.get(player)
	local body = state.vehicle and state.vehicle.PrimaryPart
	if not profile or not body or not (test or profile.vehicles[name]) then
		return false
	end
	if not test then
		profile.equipped = name
		Company.release(profile, name) -- a courier who had it moves to another
	end
	local at = body.CFrame + Vector3.new(0, 2, 0)
	local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
	if look.Magnitude > 0.1 then
		at = CFrame.lookAt(at.Position, at.Position + look.Unit)
	end
	-- Off the old seat first: sat on a seat that gets destroyed, Roblox ignored the new seat's Sit and the rider
	-- was left standing in the new vehicle (found in play: switching to the Van from the garage).
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.Sit = false
	end
	(state.vehicle :: Model):Destroy()
	at = launchSpot(name, at)
	state.vehicle = Vehicles.build(player, name, at, Shop.upgradesOf(profile, name), Tuning.look(profile, name))
	state.lastV = Vector3.zero
	state.lastPos = nil -- the new vehicle starts a fresh speed check
	local vehicle = state.vehicle
	task.spawn(function() -- seat them, and keep trying for a second until they really are seated
		for _ = 1, 10 do
			task.wait(0.1)
			local seat = seatOf(state)
			if states[player] ~= state or state.vehicle ~= vehicle or not seat then
				return
			end
			if humanoid and humanoid.SeatPart == seat then
				return
			end
			sitDown(player, state)
		end
	end)
	return true
end

-- One more level of an upgrade on one vehicle; felt straight away if they're on it. Returns ok, and why not.
local function buyUpgrade(player: Player, state: State, profile: any, vehicle: string, key: string): (boolean, string?)
	local ok, cost, why = Shop.canBuyUpgrade(profile, vehicle, key)
	if not ok then
		return false, why
	end
	Data.addCoins(player, -(cost :: number))
	local levels = profile.upgrades[vehicle] or {}
	profile.upgrades[vehicle] = levels
	levels[key] = (levels[key] or 0) + 1
	local body = state.vehicle and state.vehicle.PrimaryPart
	if body and body:GetAttribute("Vehicle") == vehicle then
		body:SetAttribute("Upgrade_" .. key, levels[key])
	end
	return true, nil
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
			Data.addCoins(player, -Career.of[arg].price)
			profile.vehicles[arg] = true
			Track.bought(player, "Vehicle", arg)
			remote:FireClient(player, "Bonus", Config.Vehicles[arg].name .. " bought!")
		end
	elseif kind == "BuyLicence" then
		local ok, tier = Shop.canBuyLicence(profile)
		if ok and tier then
			local T = Career.Tiers[tier]
			Data.addCoins(player, -Company.licencePrice(profile, tier))
			profile.tier = tier
			profile.licences[tostring(tier)] = true
			profile.vehicles[T.vehicles[1].id] = true
			CompanyServer.share(player, profile) -- (tier 4 opens the company)
			Track.bought(player, "Licence", tostring(tier))
			remote:FireClient(player, "Bonus", `{string.upper(T.name)}! The {T.vehicles[1].name} is yours`)
			remote:FireAllClients("Announce", {
				text = `{player.DisplayName} is now a {T.name}!`,
				rarity = "Legendary",
			})
		end
	elseif kind == "Equip" and type(arg) == "string" then
		if
			not state.ragdolled
			and Shop.canEquip(profile, arg, state.job ~= nil, today())
			and switchVehicle(player, state, arg, not profile.vehicles[arg]) -- a loaner: for today, not the save
		then
			makeOffers(player, state) -- what fits has changed
		end
	elseif kind == "BuyUpgrade" and type(arg) == "table" and type(arg[1]) == "string" and type(arg[2]) == "string" then
		if buyUpgrade(player, state, profile, arg[1], arg[2]) then
			Track.bought(player, "Upgrade", arg[2])
		end
	end
	sendProfile(player)
end

-- What the garage screen needs (not sendProfile: a Profile message opens the Garage menu).
local function garageData(profile: any, name: string): any
	return {
		vehicle = name,
		look = Tuning.look(profile, name),
		owned = profile.owned,
		level = profile.level,
		coins = profile.coins,
		seasonPaints = profile.seasonPaints,
		upgrades = profile.upgrades,
		vehicles = profile.vehicles,
	}
end

-- The tuning garage (vault: Tuning Garage). In through the bay's prompt between jobs; the vehicle waits there,
-- anchored, while the client shows its private showroom; out when the client says so (or they respawn or leave).
local function enterGarage(player: Player, bayPart: BasePart)
	local state, profile = states[player], Data.get(player)
	local body = state and state.vehicle and state.vehicle.PrimaryPart
	local bay = bayPart.CFrame
	if not state or not profile or not body or not bay or state.inGarage or state.job or state.ragdolled then
		return
	end
	if World.flatDistance(body.Position, bay.Position) > 40 then
		return
	end
	local name = body:GetAttribute("Vehicle") :: string
	if not profile.vehicles[name] then
		remote:FireClient(player, "Lost", "Ride one of your own vehicles in to tune it")
		return
	end
	state.inGarage = true
	state.garageBay = bay
	body.AssemblyLinearVelocity, body.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
	body.Anchored = true
	remote:FireClient(player, "Garage", garageData(profile, name))
end

local function exitGarage(player: Player)
	local state = states[player]
	if not state or not state.inGarage then
		return
	end
	state.inGarage = false
	local body = state.vehicle and state.vehicle.PrimaryPart
	if body then
		local bay = state.garageBay
		if bay and World.flatDistance(body.Position, bay.Position) < 40 then
			-- driven out: facing away from the garage door
			placeVehicle(state, bay * CFrame.Angles(0, math.pi, 0) + Vector3.new(0, 3, 0))
		end
		body.Anchored = false
		body:SetNetworkOwner(player)
		state.lastV = Vector3.zero
		state.lastPos = nil -- a fresh speed check
		state.settleUntil = os.clock() + 2
	end
end

-- Every bay is a part tagged GarageBaySpot, facing the garage door: the old Hub garage's (below) and one per
-- Wobble Works in the big world (WorldBuilder makes those when it builds, so tagged parts are picked up as they come).
local function addBayPrompt(bay: Instance)
	if not bay:IsA("BasePart") or bay:FindFirstChild("AtDoor") then
		return
	end
	-- on the door ahead of the bay: on the bay itself it went behind the camera once you pulled right up
	local atDoor = Instance.new("Attachment")
	atDoor.Name = "AtDoor"
	atDoor.Position = Vector3.new(0, 7, -18)
	atDoor.Parent = bay
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Tune up"
	prompt.ObjectText = Config.Tuning.name
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.GamepadKeyCode = Enum.KeyCode.ButtonY
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 30
	prompt.RequiresLineOfSight = false
	prompt.Parent = atDoor
	prompt.Triggered:Connect(function(player: Player)
		enterGarage(player, bay)
	end)
end
if World.garageBay then
	local bay = Instance.new("Part")
	bay.Name = "GarageBay"
	bay.Anchored, bay.CanCollide, bay.CanQuery, bay.CanTouch = true, false, false, false
	bay.Transparency = 1
	bay.Size = Vector3.new(14, 1, 14)
	bay.CFrame = World.garageBay
	CollectionService:AddTag(bay, "GarageBaySpot")
	bay.Parent = workspace
end
for _, bay in CollectionService:GetTagged("GarageBaySpot") do
	addBayPrompt(bay)
end
CollectionService:GetInstanceAddedSignal("GarageBaySpot"):Connect(addBayPrompt)
-- shortcut: bays tagged while WorldBuilder was building in Studio Play never fired the signal above (a re-tag did);
-- a slow sweep catches those. Drop it once the cause is found.
task.spawn(function()
	while true do
		task.wait(5)
		for _, bay in CollectionService:GetTagged("GarageBaySpot") do
			addBayPrompt(bay)
		end
	end
end)

local function onTune(player: Player, state: State, arg: any)
	local profile = Data.get(player)
	local body = state.vehicle and state.vehicle.PrimaryPart
	if not profile or not body or not state.inGarage then
		return
	end
	local name = body:GetAttribute("Vehicle") :: string
	if type(arg) == "table" and type(arg.upgrade) == "string" then
		-- Performance: the same upgrades as the Garage menu
		local ok, why = buyUpgrade(player, state, profile, name, arg.upgrade)
		if not ok then
			remote:FireClient(player, "Lost", why or "Can't do that")
			return
		end
		local data = garageData(profile, name)
		data.upgraded = arg.upgrade
		remote:FireClient(player, "Tuned", data)
		return
	end
	if type(arg) == "table" and type(arg.plate) == "string" and arg.plate ~= "" then
		-- plate text is seen by everyone: Roblox's filter first, and anything it hashes out is refused
		local clean = Tuning.cleanPlate(arg.plate)
		if not clean then
			remote:FireClient(player, "Lost", "Letters, numbers and spaces, up to " .. Config.Tuning.plateLength)
			return
		end
		local done, shown = pcall(function()
			return TextService:FilterStringAsync(clean, player.UserId):GetNonChatStringForBroadcastAsync()
		end)
		if not done or shown ~= clean then
			remote:FireClient(
				player,
				"Lost",
				if done then "That plate isn't allowed" else "Couldn't check that, try again"
			)
			return
		end
		if not state.inGarage or states[player] ~= state then
			return -- left while it was being checked
		end
		arg = { plate = shown }
	end
	local ok, cost, why = Tuning.apply(profile, name, arg)
	if not ok then
		remote:FireClient(player, "Lost", why or "Can't do that")
		return
	end
	if cost > 0 then
		Data.addCoins(player, -cost)
	end
	Vehicles.restyle(state.vehicle :: Model, Tuning.look(profile, name))
	local data = garageData(profile, name)
	data.bought = cost > 0
	remote:FireClient(player, "Tuned", data)
end

-- The horn (Config.Tuning.extras "horn"): played on the vehicle by the server, so everyone nearby hears it.
local lastHonk: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	lastHonk[player] = nil
end)
local function honk(player: Player, state: State)
	local profile = Data.get(player)
	local body = state.vehicle and state.vehicle.PrimaryPart
	local now = os.clock()
	if not profile or not body or state.inGarage or now - (lastHonk[player] or 0) < 1.2 then
		return
	end
	lastHonk[player] = now
	local o = Tuning.option("horn", Tuning.look(profile, body:GetAttribute("Vehicle") :: string).horn)
		or Tuning.option("horn", "")
	local sound = body:FindFirstChild("Horn") :: Sound?
	if not sound then
		local s = Instance.new("Sound")
		s.Name = "Horn"
		s.Volume = 0.7
		s.RollOffMode = Enum.RollOffMode.InverseTapered
		s.RollOffMinDistance = 12
		s.RollOffMaxDistance = 160
		s.Parent = body
		sound = s
	end
	local horn = sound :: Sound
	horn.SoundId = "rbxassetid://" .. tostring((o :: any).sound)
	horn.TimePosition = 0
	horn:Play()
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
	if kind == "Ready" then
		ready[player] = true -- their loading screen lifted: onCharacter lets the vehicle go
		return
	end
	local state = states[player]
	if not state or type(kind) ~= "string" or not allowed(player) then
		return
	end
	if state.inGarage and (kind == "Pick" or kind == "Equip" or kind == "Reset" or kind == "Admin") then
		return -- parked in the tuning garage: leave it first
	end
	if kind == "GetProfile" then
		sendProfile(player)
		return
	elseif kind == "Tune" then
		onTune(player, state, arg)
		return
	elseif kind == "GarageExit" then
		exitGarage(player)
		return
	elseif kind == "Horn" then
		honk(player, state)
		return
	elseif kind == "Oddity" then
		-- shortcut: how well it went is the client's word; it's once a job, capped and small, and never on the next job
		local job, profile = state.job, Data.get(player)
		if job and job.oddity and profile and os.clock() - job.startedAt > 5 then
			local id = job.oddity :: string
			job.oddity = nil
			local coins = Oddities.pay(arg, not profile.oddities[id], tierPay(player))
			if coins > 0 then
				local new = not profile.oddities[id]
				profile.oddities[id] = true
				Data.addCoins(player, coins)
				remote:FireClient(player, "Oddity", {
					coins = coins,
					new = new,
					seen = Oddities.count(profile.oddities),
					total = #Oddities.list,
				})
			end
		end
		return
	elseif kind == "HuntHit" then
		onHuntHit(player, state)
		return
	elseif kind == "Smash" then
		onSmash(player, state, arg)
		return
	elseif kind == "Ram" then
		onRam(player, state)
		return
	elseif kind == "GetDex" then
		local profile = Data.get(player)
		if profile then
			remote:FireClient(player, "Dex", {
				collection = profile.collection,
				history = profile.history,
				featured = Bonuses.featured(math.floor(os.time() / 86400), Items.spec.bases),
				streak = profile.streak,
				shelf = shelfNow(profile),
			})
		end
		return
	elseif kind == "Setting" then
		-- music / sound effects on or off, saved with the player
		local profile = Data.get(player)
		local attributes = { music = "Music", sfx = "Sfx", motion = "Motion" }
		if profile and attributes[arg] then
			profile.settings[arg] = not profile.settings[arg]
			player:SetAttribute(attributes[arg], profile.settings[arg])
		elseif profile and type(arg) == "number" and Config.Presets[arg] then
			profile.settings.feel = arg -- the handling preset
			player:SetAttribute("Feel", arg)
		end
		return
	elseif kind == "Reroll" then
		-- "New jobs": a fresh board, at most every Config.RerollSeconds
		if
			not state.job
			and state.offers
			and os.clock() - (state.lastReroll or -math.huge) >= Config.RerollSeconds - 6 * skill(player, "Reroll")
		then
			state.lastReroll = os.clock()
			makeOffers(player, state)
		end
		return
	elseif CompanyServer.handle(player, kind, arg) then
		return
	elseif kind == "GetCareer" then
		sendCareer(player)
		return
	elseif kind == "Learn" then
		local profile = Data.get(player)
		if profile and type(arg) == "string" and Growth.canLearn(arg, profile.peak, profile.skills) then
			profile.skills[arg] = (profile.skills[arg] or 0) + 1
			shareSkills(player, profile)
			sendCareer(player)
		end
		return
	elseif kind == "Overtime" then
		local profile, n = Data.get(player), tonumber(arg)
		if
			profile
			and n
			and profile.peak >= Twists.Overtime.fromLevel
			and n % 1 == 0
			and n >= 0
			and n <= profile.overtime.best + 1
		then
			profile.overtime.on = n
			sendCareer(player)
			if state.offers and not state.job then
				makeOffers(player, state) -- the board's prices are for the old one
			end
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
			Data.addCoins(player, reward.coins, true)
			remote:FireClient(player, "Bonus", `Code {code}: +{reward.coins} coins!`)
		end
		return
	elseif kind == "GetDaily" then
		local profile = Data.get(player)
		if profile then
			freshChallenges(player, profile)
			local id, d = seasonNow()
			remote:FireClient(player, "Daily", {
				streak = profile.daily.streak,
				challenges = profile.challenges.list,
				weekly = profile.weekly.list,
				season = {
					points = if profile.season.id == id then profile.season.points else 0,
					paint = Config.SeasonPaints[d.month],
					daysLeft = Season.daysLeft(d.year, d.month, d.day),
				},
			})
		end
		return
	elseif kind == "GetBoards" then
		remote:FireClient(player, "Boards", Leaderboard.latest)
		return
	elseif kind == "GetStore" then
		remote:FireClient(player, "Store", Store.catalogue(player))
		return
	elseif kind == "BuyVehicle" or kind == "Equip" or kind == "BuyUpgrade" or kind == "BuyLicence" then
		onShop(player, state, kind, arg)
		return
	elseif kind == "GetGifts" then
		sendGifts(player)
		return
	elseif kind == "ClaimGift" then
		local visit, profile = visits[player], Data.get(player)
		local k = tonumber(arg)
		if not visit or not profile or not k or not Session.canClaim(k, os.clock() - visit.joinedAt, visit.claimed) then
			return
		end
		visit.claimed[k] = true
		local g = Config.PlaytimeGifts[k]
		local parts = {}
		if g.coins then
			local coins = Session.giftCoins(g.coins, profile.level) * tierPay(player)
			Data.addCoins(player, coins)
			table.insert(parts, `+{coins} coins`)
		end
		if g.lucky then
			profile.luckyUntil = math.max(profile.luckyUntil, os.time()) + g.lucky * 60
			table.insert(parts, `{g.lucky} min of DOUBLE COINS`)
		end
		if g.rare then
			visit.rare = g.rare
			table.insert(parts, `a {string.upper(g.rare)} parcel on your next board`)
		end
		remote:FireClient(player, "Bonus", "GIFT: " .. table.concat(parts, " + ") .. "!")
		sendGifts(player)
		return
	elseif kind == "ShelfCollect" then
		local profile = Data.get(player)
		if profile then
			local earned = collectShelf(player, profile)
			if earned > 0 then
				remote:FireClient(player, "Bonus", `Shelf: +{earned} coins`)
			end
			remote:FireClient(player, "Shelf", shelfNow(profile))
		end
		return
	elseif kind == "Admin" then
		-- the F2 test panel (Admin.client): Studio only, never in a live server
		local profile = Data.get(player)
		if not RunService:IsStudio() or not profile then
			return
		end
		if arg == "coins" then
			Data.addCoins(player, 10000, true)
		elseif arg == "level" then
			profile.xp += Progress.needed(profile.level) - (player:GetAttribute("XpInto") or 0)
			syncLevel(player, profile)
		elseif arg == "vehicles" then
			for id in Config.Vehicles do
				profile.vehicles[id] = true
			end
			sendProfile(player) -- opens the garage on them
		elseif arg == "finish" and state.job and not state.ragdolled then
			-- deliver now, as if ridden at par (anti-cheat still runs)
			state.job.startedAt = os.clock() - state.job.road / Config.ParSpeed
			deliver(player, state)
		elseif arg == "ride" then
			-- every vehicle with a model, in turn, even ones not on sale yet (Studio Play saves to the real save)
			local ids = {}
			for id in VehicleSpecs do
				table.insert(ids, id)
			end
			table.sort(ids)
			local riding = state.vehicle
				and state.vehicle.PrimaryPart
				and state.vehicle.PrimaryPart:GetAttribute("Vehicle")
			local id = ids[(table.find(ids, riding) or 0) % #ids + 1]
			if switchVehicle(player, state, id, true) then
				remote:FireClient(player, "Bonus", "Test ride: " .. id)
				if not state.job then
					makeOffers(player, state) -- its own jobs (a craft's rooftops, airdrops, docks)
				end
			end
		elseif arg == "goose" then
			gooseIn(120)
		elseif arg == "shelf" then
			profile.shelf.at -= 8 * 3600 -- pretend you were away for 8 hours
		elseif arg == "wipe" then
			Data.wipe(player)
			player:Kick("Save wiped. Press Play again for a brand-new player.")
		end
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
			if player:GetAttribute("Deliveries") == 1 then
				Track.step(player, 4)
			end
		end
		return
	elseif kind == "Drop" then
		-- airdrop: let go of the parcel over the ring (Config.Airdrop); it parachutes down
		local job, parcel = state.job, state.parcel
		local body = state.vehicle and state.vehicle.PrimaryPart
		if job and job.kind == "airdrop" and not job.dropped and parcel and body and parcelAttached(state) then
			if body.Position.Y - job.zone.Position.Y < Config.Airdrop.minHeight then
				remote:FireClient(player, "Lost", "Too low to drop: climb!")
				return
			end
			detachParcel(state)
			-- out through the belly: let go inside the hold, it would just sit on the cargo floor
			local box, size = (state.vehicle :: Model):GetBoundingBox()
			parcel.CFrame = CFrame.new(box.Position - Vector3.new(0, size.Y / 2 + parcel.Size.Y / 2 + 1, 0))
			parcel:SetNetworkOwner(nil) -- the server flies the parachute
			job.dropped = os.clock()
			remote:FireClient(player, "Dropped", parcel)
		end
		return
	elseif kind == "Launch" then
		launchSlam(player, state)
		return
	elseif kind == "Landed" then
		local slam = state.slam
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if slam and root and typeof(arg) == "Vector3" and arg == arg then -- (NaN isn't equal to itself)
			local near = (root.Position - arg).Magnitude < 60 -- our copy of them runs a little behind
			local fair = near and Slam.possible(slam.from, arg, slam.velocity, os.clock() - slam.at + 0.3)
			landSlam(player, state, if fair then arg else nil)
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
	local body = state.vehicle and state.vehicle.PrimaryPart
	if body then
		-- stand it up where it already is (never where the character is: the client controls that)
		local look = body.CFrame.LookVector * Vector3.new(1, 0, 1)
		local at = body.Position + Vector3.new(0, 2, 0)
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
			-- and was already nearby at the last speed sample (a quarter second ago), not teleported in
			and os_.lastPos ~= nil
			and (parcel.Position - os_.lastPos).Magnitude < Config.ReloadDistance + 40
		then
			return other
		end
	end
	return nil
end

local cosTilt = math.cos(math.rad(Config.TiltCrashDegrees))
local stuntRay = RaycastParams.new()
stuntRay.FilterType = Enum.RaycastFilterType.Exclude

RunService.Heartbeat:Connect(function(dt: number)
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
		if seat.Occupant and not state.ragdolled and now >= (state.settleUntil or 0) then
			if
				(v - state.lastV).Magnitude
				> Handling.crashThreshold(body:GetAttribute("Vehicle") or "Scooter")
					* (1 + skill(player, "Balance"))
			then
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
				local ridden = body:GetAttribute("Vehicle") or "Scooter"
				local top = Handling.topSpeed(ridden, upgradesOf(player, ridden), classOf[ridden])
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
		if state.slam or now < (state.softUntil or 0) then -- in the air with the parcel in their arms: the landing settles it (landSlam)
			state.lastParcelV = parcel.AssemblyLinearVelocity
			continue
		end

		-- Twists that run the whole ride (Twists.list): the clock, the cold, the lean and the speed.
		local rules, riding = job.rules, seat.Occupant ~= nil and not state.ragdolled
		if rules.limit and now - job.startedAt > job.road / Config.ParSpeed * rules.limit then
			breakTwist(player, state, "Fuse", "BOOM! Out of time")
			if state.job ~= job then
				continue
			end
		end
		if riding and rules.maxTilt and body.CFrame.UpVector.Y < math.cos(math.rad(rules.maxTilt)) then
			job.spilt += dt
			state.condition = math.max(0, state.condition - 25 * dt)
			parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
			if job.spilt > 1.2 then
				breakTwist(player, state, "Soup", "Spilt!")
			end
		end
		if rules.cool then
			state.condition = math.max(0, state.condition - rules.cool * dt)
			parcel:SetAttribute("Condition", math.floor(state.condition + 0.5))
		end
		if rules.minSpeed and now - job.startedAt > 8 then
			job.slow = if v.Magnitude < rules.minSpeed then job.slow + dt else 0
			if job.slow > 3 then
				breakTwist(player, state, "Sprint", "Too slow!")
			end
		end

		-- Stunts: clean airtime with a parcel aboard (Config.Stunt). Off the ground = nothing under the
		-- body within its ride height; paid only if they're still upright a moment after landing.
		local aircraft = classOf[body:GetAttribute("Vehicle") or ""] == "air" -- flying isn't a stunt
		if seat.Occupant and not state.ragdolled and parcelAttached(state) and not aircraft then
			stuntRay.FilterDescendantsInstances = { vehicle :: Model, player.Character :: Model, parcelsFolder }
			local rh = (body:GetAttribute("RideHeight") or Config.RideHeight) :: number
			local grounded = workspace:Raycast(body.Position, Vector3.new(0, -(rh + body.Size.Y / 2 + 2), 0), stuntRay)
				~= nil
			if not grounded then
				state.airSince = state.airSince or now
			elseif state.airSince then
				local air = now - state.airSince
				state.airSince = nil
				if rules.air and air > 0.25 and job.air < rules.air then
					job.air += air
					remote:FireClient(player, "Twist", { id = "Showoff", done = job.air >= rules.air, count = job.air })
				end
				local coins = Bonuses.stunt(air)
				if
					coins > 0
					and now - (state.lastStunt or -math.huge) >= Config.Stunt.cooldown
					and (job.stunts or 0) < Config.Stunt.perJob
				then
					state.lastStunt = now
					job.stunts = (job.stunts or 0) + 1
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
		) * Handling.damageTaken(vehicleOf(state), upgradesOf(player, vehicleOf(state))) * (if Store.hasPass(
				player,
				"FoamPacking"
			)
			then 0.5
			else 1) * (rules.damage or 1) * (if profile then Company.market(profile).damage else 1) * Twists.overtime(
			job.overtime
		).damage * (1 - skill(player, "Padding"))
		state.lastParcelV = pv
		if hit > 0 and os.clock() - job.lastHit > 1 then -- a chaser's knock is already paid for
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

		-- Airdrop: the parcel under its parachute, until it settles; then how close it came to the ring's centre.
		if job.dropped then
			local A = Config.Airdrop
			local fall = parcel.AssemblyLinearVelocity
			local drift = fall * Vector3.new(1, 0, 1) * math.max(0, 1 - A.drag * dt)
			parcel.AssemblyLinearVelocity = Vector3.new(drift.X, math.max(fall.Y, -A.fall), drift.Z)
			if now - job.dropped > 1 and fall.Magnitude < 1.5 or now - job.dropped > 30 then
				local off = flatDistance(parcel.Position, job.zone.Position)
				if off <= A.radius and math.abs(parcel.Position.Y - job.zone.Position.Y) < Config.DropHeight then
					job.accuracy = 1 - off / A.radius
					deliver(player, state)
				else
					failJob(player, state, "Missed the drop zone!")
				end
			end
			continue
		end
		-- held, but nowhere near the vehicle: snagged on something on the way. Back in its box, or it could never be delivered
		if parcelAttached(state) and (parcel.Position - body.Position).Magnitude > 60 then
			attachParcel(state)
			parcel:SetNetworkOwner(player)
		end
		if not parcelAttached(state) and state.detachedAt then
			local near = (parcel.Position - body.Position).Magnitude < Config.ReloadDistance
			local swiper = if state.thief then nil else swiperOf(player, parcel)
			if not state.ragdolled and seat.Occupant and near and pv.Magnitude < 10 then
				attachParcel(state)
			elseif swiper then
				-- a rival rode over it: they pocket a share, it bounces back to you a bit worse for wear
				lastSwipe[swiper] = now
				local share = math.clamp(math.floor(job.pay * Config.SwipeShare + 0.5), 1, Config.SwipeMax)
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
				and math.abs(parcel.Position.Y - at.Y) < Config.DropHeight
			if parcelAttached(state) and handOver and not state.ragdolled then
				deliver(player, state)
			end
		elseif job.kind == "rope" then
			-- the crate lowered onto the roof while the helicopter hovers (Config.RopeDrop)
			if
				parcelAttached(state)
				and flatDistance(parcel.Position, job.zone.Position) < 12
				and math.abs(parcel.Position.Y - job.zone.Position.Y) < 6
				and body.Position.Y - job.zone.Position.Y > Config.RopeDrop.hover
				and not state.ragdolled
			then
				deliver(player, state)
			end
		elseif
			job.kind ~= "airdrop"
			and parcelAttached(state)
			and flatDistance(body.Position, job.zone.Position) < 12
			and math.abs(parcel.Position.Y - job.zone.Position.Y) < Config.DropHeight -- aircraft: come down to it
			and not state.ragdolled
		then
			if not onToNextStop(player, state) then
				deliver(player, state)
			end
		end
	end
end)

CompanyServer.start({
	board = function(player: Player)
		local state = states[player]
		if state and state.offers and not state.job and not state.ragdolled then
			makeOffers(player, state)
		end
	end,
	address = function(player: Player): BasePart?
		local state, profile = states[player], Data.get(player)
		local body = state and state.vehicle and state.vehicle.PrimaryPart
		if not body or not profile or not cityMode then
			return nil
		end
		return pickAddress(body.Position, Progress.districts(profile.level))
	end,
	travel = function(player: Player, door: BasePart): boolean
		local state = states[player]
		if not state or state.job or state.ragdolled or state.inGarage or not state.vehicle then
			return false
		end
		pcall(function()
			player:RequestStreamAroundAsync(door.Position, 5)
		end)
		if states[player] ~= state or state.job or state.ragdolled then
			return false
		end
		placeVehicle(state, launchSpot(vehicleOf(state), CFrame.new(door.Position + Vector3.new(0, 5, 0))))
		state.lastPos = nil -- a trip, not a teleport
		sitDown(player, state)
		makeOffers(player, state, door.Position)
		return true
	end,
	restart = function(player: Player)
		local state, profile = states[player], Data.get(player)
		if not state or not profile then
			return
		end
		Data.addCoins(player, 0) -- the coin counter
		syncLevel(player, profile, true)
		shareSkills(player, profile)
		switchVehicle(player, state, "Moped")
		makeOffers(player, state)
	end,
})
