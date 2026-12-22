-- The career design (Master Plan step 2): every tier, vehicle, fleet, building and prestige number.
-- Live: tiers, licences, vehicles and their pay (Shop, Main.server, GarageScreen). Not yet: Fleet, Buildings, Prestige.
-- tests/career.sim.luau proves the pacing targets:
-- re-run it after changing anything here. The prose version is vault/Plans/Design Bible.md.

local Career = {}

-- Playtime targets in minutes (the sim fails if a run misses one by more than `tolerance`).
Career.Pacing = {
	targets = { [2] = 8, [3] = 28, [4] = 70, [5] = 165, [6] = 300, prestige = 620 },
	tolerance = 0.2,
	sessionMinutes = 60, -- the sim plays one session a day
}

-- A tier opens when you reach its level and buy its licence; the licence includes the tier's first vehicle.
-- payMult scales delivery pay (bigger loads, longer hauls); XP comes from the pay before it, so levels don't
-- run away at the top. jobSeconds is a typical job, ride plus pick-up. carriesAs: today's vehicle whose
-- parcel sizes it takes (until steps 5-6 make the new ones). class: ground (unset), water or air; the anti-cheat's
-- speed ceiling until the vehicle has real handling (Config.ClassTopSpeed).
Career.Tiers = {
	{
		name = "Moped Rookie",
		level = 1,
		licence = 0,
		payMult = 1,
		jobSeconds = 45,
		place = "Hubtown",
		vehicles = {
			{ id = "Moped", name = "Beat-up Moped", price = 0, pay = 1, carriesAs = "Scooter" },
			{ id = "Scooter", name = "Scooter", price = 600, level = 2, pay = 1.1, carriesAs = "Scooter" },
		},
	},
	{
		name = "Bike Courier",
		level = 5,
		licence = 2500,
		payMult = 1.3,
		jobSeconds = 45,
		place = "Hubtown",
		vehicles = {
			{ id = "EBike", name = "E-Bike", price = 0, pay = 1, carriesAs = "EBike" },
			{ id = "CargoBike", name = "Cargo Bike", price = 4000, level = 7, pay = 1.15, carriesAs = "CargoBike" },
			{ id = "StuntBike", name = "Stunt BMX", price = 8000, level = 9, pay = 1.25, carriesAs = "EBike" },
		},
	},
	{
		name = "Van Driver",
		level = 11,
		licence = 17000,
		payMult = 2,
		jobSeconds = 60,
		place = "Hubtown",
		vehicles = {
			{ id = "Van", name = "Van", price = 0, pay = 1, carriesAs = "Van" },
			{ id = "BoxVan", name = "Box Van", price = 30000, level = 14, pay = 1.2, carriesAs = "Van" },
			{
				id = "RocketScooter",
				name = "Rocket Scooter",
				price = 60000,
				level = 16,
				pay = 1.35,
				carriesAs = "RocketScooter",
			},
		},
	},
	{
		name = "Depot Boss",
		level = 19,
		licence = 160000,
		payMult = 4,
		jobSeconds = 70,
		place = "Business Park",
		vehicles = {
			{ id = "PickupTruck", name = "Pickup Truck", price = 0, pay = 1, carriesAs = "Van" },
			{
				id = "DeliveryTruck",
				name = "Delivery Truck",
				price = 300000,
				level = 24,
				pay = 1.25,
				carriesAs = "Van",
			},
		},
	},
	{
		name = "Logistics Tycoon",
		level = 32,
		licence = 1300000,
		payMult = 9,
		jobSeconds = 90,
		place = "Port City and Island Chain",
		vehicles = {
			{ id = "Semi", name = "Semi with Trailer", price = 0, pay = 1, carriesAs = "Van" },
			{
				id = "CargoBoat",
				class = "water",
				name = "Cargo Boat",
				price = 1200000,
				level = 35,
				pay = 1.2,
				carriesAs = "Van",
			},
			{
				id = "Hovercraft",
				class = "water",
				name = "Hovercraft",
				price = 2000000,
				level = 38,
				pay = 1.35,
				carriesAs = "Van",
			},
		},
	},
	{
		name = "Sky Freight Mogul",
		level = 45,
		licence = 6500000,
		payMult = 20,
		jobSeconds = 100,
		place = "Skyport, Snowpeak and Canyon",
		vehicles = {
			{ id = "CargoHeli", class = "air", name = "Cargo Helicopter", price = 0, pay = 1, carriesAs = "Van" },
			{ id = "Snowmobile", name = "Snowmobile", price = 5000000, level = 48, pay = 1.15, carriesAs = "Van" },
			{
				id = "MonsterTruck",
				name = "Monster Truck",
				price = 8000000,
				level = 52,
				pay = 1.25,
				carriesAs = "Van",
			},
			{
				id = "CargoPlane",
				class = "air",
				name = "Cargo Plane",
				price = 14000000,
				level = 56,
				pay = 1.4,
				carriesAs = "Van",
			},
		},
	},
}

-- Hired couriers (tier 4 on). Each earns `perMinute` x the tier's fleet multiplier while you play, and
-- `offlineShare` of that while you're away, for up to `offlineHours` a day.
Career.Fleet = {
	fromTier = 4,
	slots = 10,
	slotPrice = 150000,
	slotGrowth = 2.1, -- slot n costs slotPrice * slotGrowth^(n-1)
	perMinute = 150,
	tierMult = { [4] = 1, [5] = 3, [6] = 8 },
	offlineShare = 0.5,
	offlineHours = 4,
}

-- Buildings you buy and brand (tier 4 on): each pays `price / paybackMinutes` a minute while you play.
Career.Buildings = {
	fromTier = 4,
	count = 12,
	price = 600000,
	growth = 1.9, -- building n costs price * growth^(n-1)
	paybackMinutes = 2400,
}

-- Prestige ("Go Global"): sell the company and start again from the moped with permanent perks.
-- Kept: the Dex, cosmetics, badges, Global Stars and perks. Reset: coins, level, tier, vehicles, upgrades,
-- fleet and buildings. You go global by owning the Cargo Plane, the last prize. Company value (everything spent
-- on licences, vehicles, slots and buildings) sets how many Global Stars you get. First-delivery bonuses count
-- again every run (without this the second climb started slower than the first: measured in the sim).
Career.Prestige = {
	tier = 6,
	level = 60,
	vehicle = "CargoPlane",
	starsPerValue = 15000000, -- Global Stars earned: companyValue / this, at least `minStars`
	minStars = 3,
	perks = {
		FastLearner = { name = "Fast Learner", cost = 1, max = 5, xp = 0.15 }, -- +15% XP per point
		GlobalPay = { name = "Global Pay", cost = 1, max = 10, pay = 0.15 }, -- +15% all pay per point
		HeadStart = { name = "Head Start", cost = 1, max = 5, coins = 50000 }, -- coins at the start of a run
		FastTrack = { name = "Fast Track", cost = 1, max = 5, licence = 0.1 }, -- licences 10% cheaper per point
		ExtraSlot = { name = "Extra Courier Slot", cost = 2, max = 3 },
	},
	order = { "FastLearner", "GlobalPay", "FastTrack", "HeadStart", "ExtraSlot" }, -- the sim spends stars in this order
}

-- Every vehicle by id: its tier, what it costs and needs, and `pay`: what riding it multiplies a job by.
Career.of = {} :: { [string]: { tier: number, name: string, price: number, level: number, pay: number, class: string } }
Career.order = {} :: { string } -- every vehicle id, first to last
for t, tier in Career.Tiers do
	for _, v in tier.vehicles do
		local vehicle: any = v
		Career.of[vehicle.id] = {
			tier = t,
			name = vehicle.name,
			price = vehicle.price,
			level = vehicle.level or tier.level,
			pay = tier.payMult * vehicle.pay,
			class = vehicle.class or "ground",
		}
		table.insert(Career.order, vehicle.id)
	end
end

-- The loaner of the day: one vehicle from tier 3 up that everyone may ride free that day, a different one each day.
local LOANERS = {}
for _, id in Career.order do
	if Career.of[id].tier >= 3 then
		table.insert(LOANERS, id)
	end
end
function Career.loaner(day: number): string
	return LOANERS[day * 5 % #LOANERS + 1] -- 5 steps at a time (12 of them): kinds mix, and all come round
end

-- What riding `vehicle` multiplies a job by for someone in `tier` who may not own it: a loaner pays like a good vehicle
-- of their own tier, or one day on the plane would buy the whole career.
function Career.payFor(vehicle: string, owned: boolean, tier: number): number
	local pay = Career.of[vehicle].pay
	return if owned then pay else math.min(pay, Career.Tiers[tier].payMult * 1.4)
end

return Career
