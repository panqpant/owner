-- The career design (Master Plan step 2): every tier, vehicle, fleet, building and prestige number.
-- Not read by the live game yet: steps 12-18 build on it. tests/career.sim.luau proves the pacing targets:
-- re-run it after changing anything here. The prose version is vault/Plans/Design Bible.md.

local Career = {}

-- Playtime targets in minutes (the sim fails if a run misses one by more than `tolerance`).
Career.Pacing = {
	targets = { [2] = 15, [3] = 60, [4] = 180, [5] = 480, [6] = 1200, prestige = 2400 },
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
			{ id = "Scooter", name = "Scooter", price = 1200, level = 2, pay = 1.1, carriesAs = "Scooter" },
		},
	},
	{
		name = "Bike Courier",
		level = 8,
		licence = 5000,
		payMult = 1.3,
		jobSeconds = 45,
		place = "Hubtown",
		vehicles = {
			{ id = "EBike", name = "E-Bike", price = 0, pay = 1, carriesAs = "EBike" },
			{ id = "CargoBike", name = "Cargo Bike", price = 6000, level = 11, pay = 1.15, carriesAs = "CargoBike" },
			{ id = "StuntBike", name = "Stunt BMX", price = 12000, level = 14, pay = 1.25, carriesAs = "EBike" },
		},
	},
	{
		name = "Van Driver",
		level = 15,
		licence = 80000,
		payMult = 2,
		jobSeconds = 60,
		place = "Hubtown",
		vehicles = {
			{ id = "Van", name = "Van", price = 0, pay = 1, carriesAs = "Van" },
			{ id = "BoxVan", name = "Box Van", price = 120000, level = 19, pay = 1.2, carriesAs = "Van" },
			{
				id = "RocketScooter",
				name = "Rocket Scooter",
				price = 220000,
				level = 23,
				pay = 1.35,
				carriesAs = "RocketScooter",
			},
		},
	},
	{
		name = "Depot Boss",
		level = 26,
		licence = 500000,
		payMult = 4,
		jobSeconds = 70,
		place = "Business Park",
		vehicles = {
			{ id = "PickupTruck", name = "Pickup Truck", price = 0, pay = 1, carriesAs = "Van" },
			{
				id = "DeliveryTruck",
				name = "Delivery Truck",
				price = 800000,
				level = 30,
				pay = 1.25,
				carriesAs = "Van",
			},
		},
	},
	{
		name = "Logistics Tycoon",
		level = 45,
		licence = 2500000,
		payMult = 9,
		jobSeconds = 90,
		place = "Port City and Island Chain",
		vehicles = {
			{ id = "Semi", name = "Semi with Trailer", price = 0, pay = 1, carriesAs = "Van" },
			{
				id = "CargoBoat",
				class = "water",
				name = "Cargo Boat",
				price = 2500000,
				level = 48,
				pay = 1.2,
				carriesAs = "Van",
			},
			{
				id = "Hovercraft",
				class = "water",
				name = "Hovercraft",
				price = 3500000,
				level = 52,
				pay = 1.35,
				carriesAs = "Van",
			},
		},
	},
	{
		name = "Sky Freight Mogul",
		level = 62,
		licence = 12000000,
		payMult = 20,
		jobSeconds = 100,
		place = "Skyport, Snowpeak and Canyon",
		vehicles = {
			{ id = "CargoHeli", class = "air", name = "Cargo Helicopter", price = 0, pay = 1, carriesAs = "Van" },
			{ id = "Snowmobile", name = "Snowmobile", price = 12000000, level = 66, pay = 1.15, carriesAs = "Van" },
			{
				id = "MonsterTruck",
				name = "Monster Truck",
				price = 17000000,
				level = 70,
				pay = 1.25,
				carriesAs = "Van",
			},
			{
				id = "CargoPlane",
				class = "air",
				name = "Cargo Plane",
				price = 26000000,
				level = 75,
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
	level = 80,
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

return Career
