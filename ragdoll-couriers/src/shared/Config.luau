-- Mailed It!: every tuning number in one place. Change these, press Play, feel the difference.

local Config = {}

-- Driving feel. The client simulates the scooter, so these are read on the client.
-- Three presets so a phone tester can compare feels without opening Studio.
Config.Presets = {
	{
		name = "Twitchy",
		maxSpeed = 72, -- studs/s
		accel = 56, -- studs/s^2
		brake = 95,
		reverseSpeed = 15,
		turnRate = 3.0, -- rad/s at speed
		grip = 7, -- how fast sideways sliding is killed (per second)
		upright = 5, -- how hard it self-rights; low = tips over easily
		uprightLimit = 55, -- degrees; past this tilt it stops helping and you fall
		stiffness = 1.0,
		damping = 0.45,
	},
	{
		name = "Balanced",
		maxSpeed = 66,
		accel = 48,
		brake = 84,
		reverseSpeed = 15,
		turnRate = 2.5,
		grip = 9,
		upright = 9,
		uprightLimit = 65,
		stiffness = 1.0,
		damping = 0.6,
	},
	{
		name = "Heavy",
		maxSpeed = 58,
		accel = 36,
		brake = 72,
		reverseSpeed = 12,
		turnRate = 1.9,
		grip = 12,
		upright = 16,
		uprightLimit = 75,
		stiffness = 1.3,
		damping = 0.8,
	},
}
Config.DefaultPreset = 2

-- The handbrake (Space, R1, SLIDE): above `from` studs/s the tyres keep this share of their grip and it turns this much
-- harder. `keep`: how much of a sideways slide turns back into forward speed as the tyres bite, on any corner.
Config.Slide = { from = 14, grip = 0.3, turn = 1.3, keep = 0.85 }

Config.RideHeight = 2.2 -- studs from the ray points to the ground at rest

-- Air time (client). Leaving a Ramp adds speed x rampKick of upward speed; gravity x gravity while airborne;
-- a level landing falls no faster than landSpeed (studs/s) so it doesn't trip the crash check.
Config.Air = { rampKick = 0.6, gravity = 0.3, landSpeed = 12 }
Config.AutoResetSeconds = 1.5 -- flipped and stuck this long: stood back up automatically

-- Crashing. Read on the server, which watches the scooter's velocity.
Config.CrashDeltaV = 34 -- sudden speed change (studs/s) in one step that throws you off
Config.TiltCrashDegrees = 70 -- lying past this...
Config.TiltCrashSeconds = 0.5 -- ...for this long also counts as a crash
Config.RagdollSeconds = 1.8 -- plan: recover in under 2 seconds
Config.LaunchUp = 25 -- extra upward fling on a crash

-- Parcel damage: damage% = max(0, impact - tolerance) * fragility * DamageScale
Config.DamageScale = 0.6
Config.ParcelLostY = -30
Config.ParcelRetrieveSeconds = 20 -- dropped parcel comes back by itself after this...
Config.ParcelRetrievePenalty = 15 -- ...losing this many condition points
Config.ReloadDistance = 10 -- ride near a dropped parcel to scoop it back up

-- Deliverables are items (src/shared/Items.luau, from art/items/spec.py): 200 objects x 10 finishes x
-- 7 colourways. How often each rarity comes up on a job board, and the level it starts appearing at:
Config.RarityWeights = { Common = 50, Uncommon = 28, Rare = 14, Epic = 6, Legendary = 1.7, Mythic = 0.3 }
Config.RarityLevel = { Common = 1, Uncommon = 1, Rare = 3, Epic = 6, Legendary = 10, Mythic = 15 }
Config.MaxLockedOffers = 1 -- at most this many offers per board need a vehicle other than the one you're on
Config.FirstParcel = "Pillow" -- base id: a brand-new player's first job is always a plain one, and it survives anything
Config.OffersPerBoard = 3
Config.TypicalJobDistance = 500 -- pay is for this distance; longer runs pay more (x0.6 to x2)
-- Boat jobs pay x this: the quay's 8 docks are 300-450 studs from the slipway and often closer to each other, so on
-- distance alone a 2.5M boat paid less than a scooter (48-366 coins a run in Play). x2 = a long land run's top factor.
Config.BoatPay = 2

-- Payout bonuses
Config.SpeedBonus = 0.2 -- +20% if delivered within par time
Config.CleanBonus = 0.25 -- +25% if you never crashed on the run
Config.ParSpeed = 42 -- par time = the way there by road / this (studs/s)

-- Anti-cheat ceilings (studs/s, before a boost) for vehicles without a Config.Vehicles entry yet, by their
-- Career class. Steps 5-6 give each one real handling; these only stop it being judged at scooter speed.
Config.ClassTopSpeed = { ground = 110, water = 90, air = 170 }

-- The game's places. Every city is in the one big world (the owner's call, 7 Dec 2026: no loading between
-- cities), so there's one place. Travel.luau is kept for a later place that needs its own (The Moon).
-- 0 = not created: travel there isn't offered.
Config.Places = {
	Hubtown = 128095984505228,
}

-- Vehicles: each multiplies the chosen Feel preset. price and level are Career.luau's (handling.spec checks they agree).
-- protect: share of parcel damage the vehicle soaks up; crashResist: multiplies CrashDeltaV (harder to fall off).
Config.Vehicles = {
	-- What everyone starts on (Career, Design Bible): slow, twitchy, tips easily.
	Moped = {
		name = "Beat-up Moped",
		price = 0,
		level = 1,
		speed = 0.85,
		accel = 0.8,
		turn = 1.05,
		grip = 0.9,
		upright = 0.7,
		brake = 0.8,
		protect = 0,
		crashResist = 0.85,
	},
	Scooter = {
		name = "Scooter",
		price = 600,
		level = 2,
		speed = 1.0,
		accel = 1.0,
		turn = 1.0,
		grip = 1.0,
		upright = 1.0,
		brake = 1.0,
		protect = 0,
		crashResist = 1.0,
	},
	EBike = {
		name = "E-Bike",
		price = 0,
		level = 5,
		speed = 1.1,
		accel = 1.25,
		turn = 1.1,
		grip = 0.9,
		upright = 0.85,
		brake = 1.0,
		protect = 0,
		crashResist = 0.95,
	},
	CargoBike = {
		name = "Cargo Bike",
		price = 4000,
		level = 7,
		speed = 0.85,
		accel = 0.8,
		turn = 0.85,
		grip = 1.15,
		upright = 1.35,
		brake = 1.1,
		protect = 0.1,
		crashResist = 1.15,
	},
	Van = {
		name = "Van",
		price = 0,
		level = 11,
		speed = 1.05,
		accel = 0.75,
		turn = 0.7,
		grip = 1.4,
		upright = 2.2,
		brake = 0.9,
		protect = 0.25,
		crashResist = 1.5,
	},
	-- Tier 2's stunt bike (Design Bible): sharp, quick off the line, lands hard drops; carries E-Bike parcels.
	-- Ridden from RIDE NEXT until step 12 puts the career vehicles in the Garage.
	StuntBike = {
		name = "Stunt BMX",
		price = 8000,
		level = 9,
		speed = 1.15,
		accel = 1.35,
		turn = 1.25,
		grip = 1.0,
		upright = 0.9,
		brake = 1.15,
		protect = 0,
		crashResist = 1.2,
	},
	-- Step 5 career vehicles, ridden from RIDE NEXT until step 12 puts them in the Garage.
	-- Tier 3: the Van's cab with a tall box for huge loads; slower and heavier than the Van.
	BoxVan = {
		name = "Box Van",
		price = 30000,
		level = 14,
		speed = 1.0,
		accel = 0.7,
		turn = 0.65,
		grip = 1.4,
		upright = 2.4,
		brake = 0.85,
		protect = 0.3,
		crashResist = 1.6,
	},
	-- Tier 4's starter (with the licence): quick for a truck, an open bed with tie-downs.
	PickupTruck = {
		name = "Pickup Truck",
		price = 0,
		level = 19,
		speed = 1.15,
		accel = 0.9,
		turn = 0.8,
		grip = 1.35,
		upright = 2.0,
		brake = 1.0,
		protect = 0.2,
		crashResist = 1.6,
	},
	-- Tier 4: the big box truck, slow to turn, hard to tip.
	DeliveryTruck = {
		name = "Delivery Truck",
		price = 300000,
		level = 24,
		speed = 1.05,
		accel = 0.65,
		turn = 0.6,
		grip = 1.4,
		upright = 2.6,
		brake = 0.85,
		protect = 0.35,
		crashResist = 1.8,
	},
	-- Tier 5's starter: the tractor's numbers; the trailer is real physics (Vehicles.luau) and sways.
	Semi = {
		name = "Semi with Trailer",
		price = 0,
		level = 32,
		speed = 1.1,
		accel = 0.55,
		turn = 0.5,
		grip = 1.45,
		upright = 3.0,
		brake = 0.75,
		protect = 0.3,
		crashResist = 2.0,
	},
	-- Tier 6: fast and slidey (low grip), tows a cargo sled.
	Snowmobile = {
		name = "Snowmobile",
		price = 5000000,
		level = 48,
		speed = 1.25,
		accel = 1.2,
		turn = 1.1,
		grip = 0.7,
		upright = 1.4,
		brake = 0.7,
		protect = 0.1,
		crashResist = 1.2,
	},
	-- Tier 6: shrugs off hits (the highest crash resist) and flattens traffic (Traffic.client).
	MonsterTruck = {
		name = "Monster Truck",
		price = 8000000,
		level = 52,
		speed = 1.2,
		accel = 1.0,
		turn = 0.75,
		grip = 1.5,
		upright = 2.6,
		brake = 0.9,
		protect = 0.4,
		crashResist = 3.0,
	},
	RocketScooter = {
		name = "Rocket Scooter",
		price = 60000,
		level = 16,
		speed = 1.35,
		accel = 1.55,
		turn = 1.0,
		grip = 0.85,
		upright = 0.8,
		brake = 1.1,
		protect = 0,
		crashResist = 0.9,
	},
	-- Step 6 water and air craft (vault: Riding), ridden from RIDE NEXT until step 12 puts them in the Garage.
	-- Boats slide (low grip) and only the water holds them up; the hovercraft slides most, on land and water.
	CargoBoat = {
		name = "Cargo Boat",
		price = 1200000,
		level = 35,
		speed = 1.2,
		accel = 0.7,
		turn = 0.7,
		grip = 0.35,
		upright = 2.0,
		brake = 0.5,
		protect = 0.3,
		crashResist = 2.0,
	},
	Hovercraft = {
		name = "Hovercraft",
		price = 2000000,
		level = 38,
		speed = 1.35,
		accel = 0.8,
		turn = 0.85,
		grip = 0.15,
		upright = 2.2,
		brake = 0.4,
		protect = 0.3,
		crashResist = 2.0,
	},
	-- The aircraft's ground numbers are for taxiing; in the air Config.Flight drives them.
	CargoHeli = {
		name = "Cargo Helicopter",
		price = 0,
		level = 45,
		speed = 0.5,
		accel = 0.6,
		turn = 0.8,
		grip = 1.5,
		upright = 2.5,
		brake = 1.0,
		protect = 0.35,
		crashResist = 2.5,
	},
	CargoPlane = {
		name = "Cargo Plane",
		price = 14000000,
		level = 56,
		speed = 1.2,
		accel = 1.0,
		turn = 0.5,
		grip = 1.5,
		upright = 2.5,
		brake = 0.8,
		protect = 0.4,
		crashResist = 2.5,
	},
}
-- Career order. Offers.needs takes the first that can carry an item, so street vehicles come before boats and aircraft.
Config.VehicleOrder = {
	"Moped",
	"Scooter",
	"EBike",
	"CargoBike",
	"StuntBike",
	"Van",
	"BoxVan",
	"RocketScooter",
	"PickupTruck",
	"DeliveryTruck",
	"Semi",
	"CargoBoat",
	"Hovercraft",
	"CargoHeli",
	"Snowmobile",
	"MonsterTruck",
	"CargoPlane",
}

-- Flying (Courier.client). Up: Space or E (UP on phones, R1 on a gamepad); down: Q or Ctrl (DOWN, L1). Speeds in
-- studs/s.
-- heli: hovers, climbs and sinks on up/down, W/S fly forward/back with the nose tipped, A/D turn.
-- plane: needs `takeoff` speed on the ground, then up/down pitch, A/D bank and turn, W/S throttle between `min` and
-- `max`; below `min` it stalls and sinks. Both stop climbing at `ceiling` studs above the start.
Config.Flight = {
	CargoHeli = { kind = "heli", speed = 75, accel = 28, climb = 26, turn = 1.3, pitch = 14, roll = 12, ceiling = 450 },
	CargoPlane = {
		kind = "plane",
		takeoff = 50,
		min = 45,
		cruise = 100,
		max = 140,
		accel = 22,
		pitchRate = 0.9,
		maxPitch = 30,
		turn = 0.75,
		bank = 35,
		ceiling = 600,
	},
}
-- Water rocks what floats on it: each suspension ray's rest height swings by `amp` (share of ride height).
Config.Waves = { amp = 0.12, rate = 1.7 }
-- The edge of the world: past this many studs from the city centre a vehicle is pushed back in. The sea ends at 1,500
-- (a boat sailed straight off it from the slipway) and nothing else stops aircraft.
Config.Edge = 1350
-- A delivery counts only with the parcel within this many studs of the circle's height: a helicopter has to lower
-- its crate to it, a plane has to come down low.
Config.DropHeight = 25
-- Helicopter jobs (vault: Riding): the address is a flat roof or summit within `reach` studs of it and at least `rise`
-- above its street (World.rooftops). Hover and lower the crate onto the circle: the body must stay `hover` studs up,
-- so landing on the roof doesn't count. Pays `pay` times a street job.
Config.RopeDrop = { pay = 1.5, rise = 15, reach = 32, hover = 5 }
-- Plane jobs: fly over the ring and drop the parcel (F, the DROP button on phones, X on a gamepad), at least
-- `minHeight` studs above it. It parachutes down at `fall` studs/s, drifting on and losing that speed at `drag` a
-- second. Landing within `radius` delivers, up to +`bullseye` x the pay at the centre; outside it the parcel is lost.
Config.Airdrop = { radius = 60, bullseye = 1, fall = 18, drag = 0.6, minHeight = 30 }

-- The launch delivery (Slam.luau): F (LAUNCH on phones, X on a gamepad) throws the rider off with the parcel; they steer
-- in the air and aim for the rings. A miss costs the parcel `missDamage` %. Speeds in studs/s, distances in studs.
Config.Slam = {
	minSpeed = 22,
	push = 1.35, -- x the vehicle's speed
	up = 42,
	gravity = 58, -- gentler than the world's: time to aim
	steer = 42,
	maxTime = 5,
	range = 260, -- the aim marker shows within this of the drop-off
	cooldown = 5,
	missDamage = 15,
	rings = {
		{ radius = 5, pay = 0.8, name = "BULLSEYE" },
		{ radius = 12, pay = 0.5, name = "MAILED IT" },
		{ radius = 22, pay = 0.3, name = "SPLAT" },
	},
	farAt = 150, -- this far through the air adds all of farPay
	farPay = 0.3,
}
-- Rescuing a courier (Company.luau): what the job pays against an ordinary one of that length.
Config.RescuePay = 2
-- Hot Contracts (every other server event): everyone races their own parcel, best pace against the distance wins. Coins
-- for the podium (x the tier's pay) go up with the number of couriers who finish.
Config.Contract = { pay = 1.5, prizes = { 400, 250, 150 }, perRacer = 0.15 }

-- Upgrades belong to one vehicle: levels 0..MaxLevel, each costs Upgrade.cost * (level + 1)^2 x its tier's pay.
-- engine: +speed/+accel, suspension: +upright/+damping, brakes: +brake, padding: -parcel damage,
-- cargo: holds the parcel more firmly (less rattling).
Config.UpgradeMaxLevel = 5
Config.Upgrades = {
	engine = { name = "Engine", cost = 300, speed = 0.05, accel = 0.08 },
	tyres = { name = "Tyres", cost = 250, grip = 0.08 },
	suspension = { name = "Suspension", cost = 250, upright = 0.1, damping = 0.08 },
	brakes = { name = "Brakes", cost = 200, brake = 0.12 },
	padding = { name = "Padding", cost = 350, protect = 0.08 },
	cargo = { name = "Cargo Hold", cost = 300, hold = 0.15 },
}
-- What each kind of vehicle has to upgrade (boats have no tyres, aircraft fly on their engine alone).
Config.UpgradesFor = {
	ground = { "engine", "tyres", "suspension", "brakes", "padding", "cargo" },
	water = { "engine", "suspension", "brakes", "padding", "cargo" },
	air = { "engine", "padding", "cargo" },
}

-- Wipeouts: a crash scores how far (and how high) you flew. Coins only while carrying a parcel (it's
-- the risk you took), capped so crashing on purpose never beats delivering; the best one is a stat.
Config.Wipeout = {
	perMetre = 1, -- coins per metre flung...
	perHeightMetre = 2, -- ...and per metre of height reached
	minMetres = 4, -- smaller tumbles don't count
	maxCoins = 40,
	jobShare = 0.25, -- and never more than this share of the job's pay; one paid wipeout per job
	maxMetres = 150, -- anything further is a glitch (or a cheat), not a record
}
-- Stunts: clean airtime while carrying a parcel. Deliberately small: a bit of style, not a stunt game.
Config.Stunt = {
	minAir = 1.0, -- seconds off the ground before it counts
	perSecond = 5,
	maxCoins = 12,
	cooldown = 10, -- seconds between paid jumps
	landClean = 0.6, -- still upright this long after landing
	perJob = 3, -- paid jumps per job: a bonus on a delivery, never a way to earn on its own
}

-- Titles shown over each courier's head (with their level), by level reached.
Config.Titles = {
	{ level = 1, title = "New Courier" },
	{ level = 3, title = "Rookie Rider" },
	{ level = 6, title = "Street Pro" },
	{ level = 10, title = "Road Veteran" },
	{ level = 15, title = "Crash Legend" },
	{ level = 20, title = "Parcel Pilot" },
	{ level = 25, title = "Mythic Courier" },
	{ level = 30, title = "City Icon" },
	{ level = 40, title = "Delivery Deity" },
	{ level = 50, title = "The Courier" },
}
-- Every level-up pays this x the new level (a reward every level, long after the unlocks run out).
Config.LevelReward = 100
-- Promotions: a coin sink that never runs out. Each star costs more than the last and adds pay for good;
-- it shows on your name tag. (The simulation in the README: everything else is bought within ~2 hours.)
Config.Promotion = { minLevel = 15, base = 40000, growth = 1.6, payStep = 0.1, max = 20 }
-- Dex milestones: different items delivered -> coins.
Config.DexMilestones = {
	[10] = 500,
	[25] = 1500,
	[50] = 3000,
	[100] = 6000,
	[250] = 15000,
	[500] = 30000,
	[1000] = 60000,
	[2500] = 120000,
	[5000] = 250000,
	[14000] = 1000000,
}
-- Surprise tips: now and then a customer is generous (a small random reward on top of the predictable ones).
Config.TipChance = 0.08
Config.TipMultiplier = 2
Config.RerollSeconds = 45 -- "New jobs" on the board, at most this often
-- Swiping: ride over a rival's dropped parcel to grab a share of its pay; it bounces back to them, a bit damaged.
Config.SwipeShare = 0.2
Config.SwipeDamage = 10
Config.SwipeCooldown = 60 -- per swiper
Config.SwipeMax = 100 -- coins: 20% of a 3,600-coin Sarcophagus would be 720
Config.AnnounceRarities = { Legendary = true, Mythic = true } -- told to the whole server when delivered

-- Codes players type into Settings (post them on your socials / group). Each works once per player.
-- Keys are upper case; add or remove any time.
Config.Codes = {
	LAUNCH = { coins = 500 },
	MAILEDIT = { coins = 250 },
}

-- Vehicle paint (the garage's colour swatches). "" is each vehicle's own factory colour.
-- Some unlock with level: something to show off, and something to work towards.
Config.Paints = {
	{ name = "Factory", hex = "", level = 1 },
	{ name = "Cherry", hex = "e8443a", level = 1 },
	{ name = "Sky", hex = "3a7bf0", level = 1 },
	{ name = "Lime", hex = "43b85c", level = 1 },
	{ name = "Sunshine", hex = "ffd23f", level = 1 },
	{ name = "Bubblegum", hex = "e8448c", level = 2 },
	{ name = "Grape", hex = "8b5cf6", level = 4 },
	{ name = "Snow", hex = "f4f4f8", level = 6 },
	{ name = "Midnight", hex = "23252e", level = 8 },
	{ name = "Gold", hex = "d4a017", level = 12 },
	{ name = "Coral", hex = "ff7b5c", level = 1 },
	{ name = "Tangerine", hex = "ff9a2e", level = 2 },
	{ name = "Teal", hex = "1fb5a8", level = 3 },
	{ name = "Cream", hex = "f3e6c8", level = 3 },
	{ name = "Mint", hex = "7fe0b0", level = 5 },
	{ name = "Magenta", hex = "e83e8c", level = 7 },
	{ name = "Charcoal", hex = "3a3d46", level = 9 },
	{ name = "Navy", hex = "23306b", level = 10 },
	{ name = "Lavender", hex = "b9a3f5", level = 14 },
	{ name = "Chilli", hex = "b8202a", level = 16 },
}
-- The Courier Season's final reward (src/shared/Season.luau): one paint per month, only earnable that month.
Config.SeasonPaints = {
	{ name = "Frost", hex = "9fd8f0" }, -- January
	{ name = "Sweetheart", hex = "ff6f91" },
	{ name = "Shamrock", hex = "1e9e5a" },
	{ name = "Blossom", hex = "f7b6d2" },
	{ name = "Meadow", hex = "a6d95b" },
	{ name = "Sunset", hex = "ff8a3d" },
	{ name = "Lagoon", hex = "19b5b0" },
	{ name = "Mango", hex = "ffb020" },
	{ name = "Conker", hex = "8a4b2a" },
	{ name = "Pumpkin", hex = "f06a12" },
	{ name = "Ember", hex = "c2362b" },
	{ name = "Holly", hex = "0f6b3a" }, -- December
}

-- The tuning garage (vault/Plans/Tuning Garage.md). Colours are Config.Paints (free once your level opens
-- them) and earned season paints. Zones are the parts each colour goes on: Paint* (the body), Trim and Box,
-- where a vehicle has them. "" keeps the vehicle's own colour. Finishes are bought once and work on every
-- vehicle; `material` is an Enum.Material name, applied to the body paint only. Looks never touch physics.
Config.Tuning = {
	name = "Wobble Works",
	zones = {
		{ key = "primary", label = "BODY" },
		{ key = "trim", label = "TRIM" },
		{ key = "box", label = "BOX" },
	},
	finishes = {
		{ key = "Gloss", cost = 0, material = "SmoothPlastic", reflectance = 0 },
		{ key = "Matte", cost = 1000, material = "Plastic", reflectance = 0 },
		{ key = "Metallic", cost = 4000, material = "Metal", reflectance = 0.1 },
		{ key = "Pearl", cost = 8000, material = "SmoothPlastic", reflectance = 0.3 },
		{ key = "Chrome", cost = 15000, material = "Foil", reflectance = 0.5 },
		{ key = "Chameleon", cost = 25000, material = "SmoothPlastic", reflectance = 0.15, shifts = true },
	},
	-- Shared extras (vault: Tuning Garage, 7b): bought once, worn on any vehicle, chosen per vehicle. "" is none.
	-- Looks only, drawn by each client for every vehicle (src/client/Extras.luau), so everyone sees them.
	extras = {
		{
			key = "glow",
			label = "GLOW",
			name = "Underglow",
			options = {
				{ key = "", name = "None", cost = 0 },
				{ key = "Pink", hex = "ff4fd8", cost = 2500 },
				{ key = "Cyan", hex = "3ee8ff", cost = 2500 },
				{ key = "Lime", hex = "9dff3e", cost = 2500 },
				{ key = "Purple", hex = "a35cff", cost = 2500 },
				{ key = "Red", hex = "ff3b3b", cost = 2500 },
				{ key = "Orange", hex = "ff9a2e", cost = 2500 },
				{ key = "Yellow", hex = "ffe23f", cost = 2500 },
				{ key = "Blue", hex = "3a7bff", cost = 2500 },
				{ key = "White", hex = "ffffff", cost = 2500 },
				{ key = "Teal", hex = "1fe0c0", cost = 2500 },
				{ key = "Magenta", hex = "ff2fa0", cost = 2500 },
				{ key = "Gold", hex = "ffc83a", cost = 2500 },
			},
		},
		{
			key = "glowMode",
			label = "STYLE",
			name = "Glow style",
			options = {
				{ key = "", name = "Steady", cost = 0 },
				{ key = "Pulse", name = "Pulse", cost = 5000 },
				{ key = "Strobe", name = "Strobe", cost = 8000 },
			},
		},
		{
			key = "trail",
			label = "TRAIL",
			name = "Speed trail",
			options = {
				{ key = "", name = "None", cost = 0 },
				{ key = "Pink", hex = "ff4fd8", cost = 3000 },
				{ key = "Cyan", hex = "3ee8ff", cost = 3000 },
				{ key = "Lime", hex = "9dff3e", cost = 3000 },
				{ key = "Purple", hex = "a35cff", cost = 3000 },
				{ key = "Red", hex = "ff3b3b", cost = 3000 },
				{ key = "Orange", hex = "ff9a2e", cost = 3000 },
				{ key = "Yellow", hex = "ffe23f", cost = 3000 },
				{ key = "Blue", hex = "3a7bff", cost = 3000 },
				{ key = "White", hex = "ffffff", cost = 3000 },
				{ key = "Teal", hex = "1fe0c0", cost = 3000 },
				{ key = "Rainbow", hex = "rainbow", cost = 15000 },
			},
		},
		{
			key = "smoke",
			label = "SMOKE",
			name = "Tyre smoke",
			options = {
				{ key = "", name = "Dust", cost = 0 },
				{ key = "White", hex = "f4f4f8", cost = 1000 },
				{ key = "Black", hex = "2a2c33", cost = 1000 },
				{ key = "Red", hex = "ff3b3b", cost = 1000 },
				{ key = "Orange", hex = "ff9a2e", cost = 1000 },
				{ key = "Yellow", hex = "ffe23f", cost = 1000 },
				{ key = "Lime", hex = "9dff3e", cost = 1000 },
				{ key = "Cyan", hex = "3ee8ff", cost = 1000 },
				{ key = "Blue", hex = "3a7bff", cost = 1000 },
				{ key = "Purple", hex = "a35cff", cost = 1000 },
				{ key = "Pink", hex = "ff4fd8", cost = 1000 },
				{ key = "Teal", hex = "1fe0c0", cost = 1000 },
				{ key = "Rainbow", hex = "rainbow", cost = 8000 },
			},
		},
		-- The rest change the vehicle's own parts (Tuning.restyle, on the server, so they replicate). `parts`: the
		-- parts it needs (Blender's Glass, Lights and Box zones); the garage hides it on vehicles without them.
		{
			key = "tint",
			label = "TINT",
			name = "Window tint",
			parts = { "Glass" },
			options = { -- the glass colour, in place of the factory glass
				{ key = "", name = "Factory", cost = 0 },
				{ key = "Light smoke", hex = "a8adb5", cost = 1500 },
				{ key = "Dark smoke", hex = "6b7078", cost = 1500 },
				{ key = "Limo", hex = "2e3034", cost = 3000 },
				{ key = "Blue", hex = "6fa8ff", cost = 1500 },
				{ key = "Amber", hex = "ffb347", cost = 1500 },
				{ key = "Green", hex = "5fe08a", cost = 1500 },
				{ key = "Rose", hex = "ff7aa8", cost = 1500 },
				{ key = "Purple", hex = "a77bff", cost = 1500 },
			},
		},
		{
			key = "lights",
			label = "LIGHTS",
			name = "Headlights",
			parts = { "Lights" },
			options = { -- a glowing (Neon) lamp in this colour
				{ key = "", name = "Standard", cost = 0 },
				{ key = "Xenon", hex = "d6ecff", cost = 2000 },
				{ key = "Ice blue", hex = "5fd0ff", cost = 2000 },
				{ key = "Amber", hex = "ffb02e", cost = 2000 },
				{ key = "Green", hex = "4dff88", cost = 2000 },
				{ key = "Pink", hex = "ff5fd0", cost = 2000 },
				{ key = "Purple", hex = "a46bff", cost = 2000 },
			},
		},
		{
			key = "skin",
			label = "SKIN",
			name = "Box skin",
			parts = { "Box", "TrailerBox" },
			options = { -- a Roblox material on the box, in its box colour (hex: a fixed colour where the material only reads in it)
				{ key = "", name = "Painted", cost = 0 },
				{ key = "Cardboard", material = "Cardboard", hex = "dcb47e", cost = 2000 },
				{ key = "Wood crate", material = "WoodPlanks", hex = "a8794a", cost = 2000 },
				{ key = "Diamond plate", material = "DiamondPlate", hex = "aeb3ba", cost = 3000 },
				{ key = "Rusty", material = "CorrodedMetal", cost = 3000 },
				{ key = "Leather", material = "Leather", cost = 3000 },
				{ key = "Ice", material = "Glacier", cost = 4000 },
				{ key = "Neon", material = "Neon", cost = 6000 },
			},
		},
		{
			key = "horn",
			label = "HORN",
			name = "Horn",
			-- H (or the touch button) honks; the server plays it, so everyone nearby hears it. Roblox licensed
			-- library sounds (ProSoundEffects); the owner listens and swaps any that don't fit.
			options = {
				{ key = "", name = "Standard", sound = 9113019119, cost = 0 },
				{ key = "Beep beep", sound = 9116499963, cost = 1500 },
				{ key = "Clown", sound = 9113438365, cost = 2000 },
				{ key = "Old timer", sound = 9116942696, cost = 3000 },
				{ key = "Bus", sound = 9114660891, cost = 3000 },
				{ key = "Truck", sound = 9114075665, cost = 4000 },
				{ key = "Ship", sound = 9113467357, cost = 4000 },
				{ key = "Party", sound = 9117241038, cost = 2500 },
				{ key = "Toy train", sound = 9120224341, cost = 2500 },
			},
		},
	},
	-- Number plates (Plate and PlateFront parts): the owner's username until they buy their own text, which the
	-- server filters (TextService) before anyone sees it. Up to 8 of A-Z, 0-9 and spaces.
	plateCost = 1000,
	plateLength = 8,
}

-- Progression: XP per delivery = XPBase + coins paid x XPPerCoin. Level L needs LevelXP x L^1.4 more XP.
Config.XPBase = 20 -- quick early levels: level 2 after about two deliveries (a small win early on)
Config.XPPerCoin = 0.2
Config.LevelXP = 75 -- re-simulated with every income source: E-Bike ~10 min, Rocket ~80 min
-- Districts open as you level up; jobs (and customers) only come from open ones.
Config.Districts = {
	{ name = "Hub", level = 1 },
	{ name = "Suburbs", level = 1 },
	{ name = "OldTown", label = "Old Town", level = 3 },
	{ name = "Countryside", level = 4 }, -- the rural businesses and farms (world_scenery.rural_sites)
	{ name = "Docks", level = 6 },
	{ name = "Downtown", level = 9 },
	{ name = "Mountain", level = 12 },
}

-- Monetisation. Put the IDs from the Creator Dashboard here; anything left at 0 isn't offered.
-- Icons for all of these are in art/export/icons/ (pass_*, product_*).
Config.Passes = {
	DoublePay = { id = 0, name = "2x Pay", blurb = "Double coins from every delivery." },
	FoamPacking = { id = 0, name = "Foam Packing", blurb = "Every parcel packed in foam: half the damage." },
	VIP = { id = 0, name = "VIP", blurb = "+10% pay and a VIP tag." },
	ExtraOffer = { id = 0, name = "+1 Job Offer", blurb = "Four jobs on every board." },
}
Config.Products = {
	CashSmall = { id = 0, name = "500 Coins", coins = 500 },
	CashMedium = { id = 0, name = "1,500 Coins", coins = 1500 },
	CashLarge = { id = 0, name = "4,000 Coins", coins = 4000 },
	CashHuge = { id = 0, name = "10,000 Coins", coins = 10000 },
	RocketBoost = { id = 0, name = "Rocket Boost", blurb = "+50% speed for 30 seconds.", seconds = 30, speed = 1.5 },
	Insurance = { id = 0, name = "Insurance", blurb = "Your next delivery pays at least 75% condition.", floor = 75 },
	LuckyHour = { id = 0, name = "Lucky 15", blurb = "Double coins for 15 minutes.", seconds = 900 },
	Banana = {
		id = 0,
		name = "Banana Peel",
		blurb = "Drop it behind you. The next rival to ride over it wipes out.",
		seconds = 60,
	},
	StarterPack = {
		id = 0,
		name = "Starter Pack",
		blurb = "2,000 coins, plus the E-Bike the first time.",
		coins = 2000,
	},
	Crate = { id = 0, name = "Mystery Crate", blurb = "A random prize: odds below." },
	TrafficJam = {
		id = 0,
		name = "Traffic Jam",
		blurb = "Every car in town stops dead for 30 seconds. Weave through the gridlock!",
		seconds = 30,
	},
}
-- Mystery Crate prizes and their odds (Roblox requires the odds of paid random items to be shown).
Config.CrateOdds = {
	{ chance = 0.60, coins = 300 },
	{ chance = 0.25, coins = 800 },
	{ chance = 0.10, coins = 2000 },
	{ chance = 0.04, coins = 5000 },
	{ chance = 0.01, vehicle = "RocketScooter", coins = 10000 }, -- the coins if they already own it
}

-- Delivery bonuses (src/shared/Bonuses.luau); they multiply together with the passes.
Config.Bonus = {
	firstTime = 1.5, -- the first time you deliver this exact item
	perfect = 1.25, -- arrives at 100%
	streakStep = 0.05, -- per clean delivery in a row before this one...
	streakMax = 0.5, -- ...up to +50%
	setComplete = 1.1, -- every variant of this object delivered
	featured = 3, -- today's featured object (any variant)
	rushHour = 1.5, -- Downtown, for RushMinutes out of every RushEvery minutes
	rushEvery = 30,
	rushMinutes = 10,
	rushDistrict = "Downtown",
	regularAfter = 25, -- deliveries to one district...
	regular = 1.1, -- ...make you a regular there
	friendStep = 0.1, -- per Roblox friend in the same server...
	friendMax = 0.3, -- ...up to +30%: bring your friends
	convoy = 1.25, -- delivering within ConvoySeconds of a friend's delivery: ride together
}
Config.ConvoySeconds = 60
-- Completing every variant of an object (a full Dex set) pays this once, and the server hears about it.
Config.SetReward = 20000
-- Server goal (co-op): everyone here works toward one delivery count; reach it in time and everyone
-- present gets the reward. The target grows with the number of players.
-- One reward per round at most (a busy server restarting the goal on success paid ~6,000/h each).
Config.Coop = { minutes = 20, perPlayer = 10, min = 15, reward = 500 }
-- EXPRESS jobs (skill): sometimes one job on the board must beat a tighter deadline (par x parFactor);
-- beat it and the bonus applies. Miss it and it pays as normal.
Config.Express = { chance = 0.25, parFactor = 0.7, bonus = 1.5 }
-- Two-drop jobs: two addresses on one run (the light moves on after the first). Pay for the whole route, +20%.
Config.TwoDrop = { chance = 0.15, bonus = 1.2 }
-- Seasonal events (UTC month): their objects turn up EventWeight times as often and pay `mult`.
Config.EventWeight = 4
Config.Events = {
	{
		name = "Valentine's Rush",
		month = 2,
		mult = 2,
		items = { "Flowers", "Perfume", "Teacups", "Candle", "Cupcakes" },
	},
	{ name = "Easter Hunt", month = 4, mult = 2, items = { "Eggs", "Chicken", "Flowers", "Cupcakes", "RubberDuck" } },
	{
		name = "Summer Splash",
		month = 7,
		mult = 2,
		items = { "BeachBall", "SandBucket", "Surfboard", "IceCreamTub", "Watermelon", "Milkshake" },
	},
	{
		name = "Summer Splash",
		month = 8,
		mult = 2,
		items = { "BeachBall", "SandBucket", "Kite", "IceCreamTub", "Watermelon", "Balloons" },
	},
	{
		name = "Spooky Season",
		month = 10,
		mult = 2,
		items = { "Pumpkin", "Gargoyle", "CrystalBall", "Candle", "TRexSkull", "Sarcophagus" },
	},
	{
		name = "Holiday Rush",
		month = 12,
		mult = 2,
		items = {
			"Present",
			"Snowman",
			"IceSculpture",
			"SnowGlobe",
			"FrozenTurkey",
			"Penguin",
			"Snowboard",
			"Firework",
		},
	},
}
-- Tips that build up while you're away (paid when you come back): per hour, up to AwayHoursMax.
Config.AwayPerHour = 40 -- plus AwayPerLevel x your level
Config.AwayPerLevel = 10
Config.AwayHoursMax = 8
Config.AwayMinHours = 1
-- Session hooks (Session.luau): reasons to keep going for an hour.
-- Playtime gifts: claimable once this many minutes into a session. Coins scale with level (Session.giftCoins);
-- "lucky" adds that many minutes of Lucky pay (the Lucky 15 boost, x2: keep it small); "rare" puts a parcel of
-- at least that rarity on the next board.
Config.PlaytimeGifts = {
	{ minutes = 2, coins = 100 },
	{ minutes = 5, rare = "Rare" }, -- the next job board has a Rare (or better) parcel on it
	{ minutes = 10, coins = 250 },
	{ minutes = 15, lucky = 3 },
	{ minutes = 20, coins = 400 },
	{ minutes = 30, rare = "Epic" },
	{ minutes = 45, coins = 700 },
	{ minutes = 60, coins = 1200, lucky = 5 },
}
-- Delivery chain: deliver again within `window` seconds of your last delivery and the chain grows; each link
-- adds `step` to the pay, up to `max` links. A long break (or leaving) ends it.
Config.Chain = { window = 120, step = 0.05, max = 3 }
-- Server events: one every `every` seconds, lasting `length`, the same for everyone in the server.
Config.ServerEvents = {
	every = 8 * 60,
	length = 120,
	kinds = {
		{ id = "golden", name = "GOLDEN HOUR", text = "Every delivery pays x1.5!", mult = 1.5 },
		{ id = "fragile", name = "FRAGILE FRENZY", text = "Fragile parcels pay x2!", mult = 2, fragileOnly = true },
		{ id = "district", name = "BOOM TOWN", text = "Deliveries to %s pay x2!", mult = 2, district = true },
		{ id = "rain", name = "PARCEL RAIN", text = "Golden parcels are falling on the Hub. Grab them!", rain = 12 },
	},
	goose = { -- now and then, never early on (Hunts.Goose)
		id = "goose",
		name = "GIANT GOOSE",
		text = "It's full of golden parcels. Ram its feet!",
		goose = true,
	},
	contract = { -- every other event
		id = "contract",
		name = "HOT CONTRACT",
		text = "Everyone races! Best pace on your next delivery wins the pot",
		contract = true,
	},
}
-- Golden parcels: hidden around the city on the pavements; ride into one to grab it. A new one turns up
-- somewhere else `respawn` seconds after each is taken.
Config.GoldenParcels = { count = 25, coins = 40, respawn = 180, grabRange = 7 }

-- Road events (Secrets.events, RoadEvents.client): sheep crossing, a broken-down van, roadworks or a spilled load
-- on the quiet country roads. `slots` run at once, each for `length` seconds; one changes every length/slots s.
Config.RoadEvents = { slots = 24, length = 240, kinds = { "Sheep", "Breakdown", "Roadworks", "Spill" } }
-- Things you plough straight through (Smash.client), by model name in World.Street and World.Scenery: sound, the colour
-- of the bits, and how much of your speed it takes. Anything not here is solid. A job pays `each` more per thing
-- smashed on the way, up to `most`.
Config.Smash = {
	speed = 13, -- studs/s: slower and it just stops you
	regrow = 25, -- seconds
	each = 0.005,
	most = 0.25,
	things = {
		Street_Hedge = { "leaves", "43b85c", 0.03 },
		Street_Bush = { "leaves", "43b85c", 0.02 },
		Street_FlowerBed = { "leaves", "ff8fc7", 0.02 },
		Alp_Flowers = { "leaves", "ff8fc7", 0 },
		Street_Tree = { "snap", "43b85c", 0.14 },
		Alp_SnowPine = { "snap", "f4f4f8", 0.14 },
		Alp_Cactus = { "snap", "43b85c", 0.12 },
		Alp_Snowman = { "leaves", "f4f4f8", 0.03 },
		Alp_GateBlue = { "snap", "3a7bf0", 0 },
		Alp_GateRed = { "snap", "e8443a", 0 },
		Alp_HayHut = { "snap", "ffd23f", 0.12 },
		Street_Fence = { "snap", "b07a4a", 0.04 },
		Street_Bench = { "snap", "b07a4a", 0.05 },
		Docks_Crate = { "snap", "b07a4a", 0.05 },
		OldTown_MarketStall = { "snap", "e8443a", 0.1 },
		Street_Bin = { "clang", "3a3d46", 0.03 },
		Street_BikeRack = { "clang", "9aa3b0", 0.05 },
		Street_Lamp = { "clang", "3a3d46", 0.07 },
		Street_TrafficLight = { "clang", "3a3d46", 0.07 },
		Street_Postbox = { "clang", "e8443a", 0.05 },
		Street_Hydrant = { "clang", "e8443a", 0.04 },
		Docks_Barrel = { "clang", "3a7bf0", 0.04 },
		Street_PhoneBox = { "glass", "e8443a", 0.1 },
		Street_BusStop = { "glass", "bfe6ff", 0.1 },
	} :: { [string]: { any } },
}

-- Garden gnomes (WorldSecrets.gnomes): 100 hidden round the world, each found once per player. Coins per find
-- (before the level bonus) and a lump at each milestone.
Config.Gnomes = { coins = 30, range = 9, milestones = { [10] = 300, [25] = 1000, [50] = 2500, [100] = 8000 } }
-- Time trials (WorldSecrets.trials): ride from the start gate to the finish. Any time quicker than `fastest`
-- studs/s (faster than every vehicle) is thrown out; slower than `slowest` and the run has been abandoned.
Config.Trials = { firstCoins = 200, bestCoins = 75, fastest = 140, slowest = 6 }

-- The Shelf (Shelf.luau): your rarest deliveries on show, earning while you're away, up to capHours.
Config.Shelf = {
	baseSlots = 3,
	slotEvery = 5, -- one more slot every 5 levels
	maxSlots = 12,
	capHours = 12,
	perHour = { Common = 8, Uncommon = 16, Rare = 35, Epic = 75, Legendary = 160, Mythic = 350 },
}
Config.HistoryLength = 50

-- Pedestrians (city only)
Config.PedHitSpeed = 10 -- studs/s: slower than this and you just nudge past
-- Pedestrians are real Roblox avatars (server/Services/Avatars): this server's players plus `random` random
-- users (ids 1..maxUserId; missing ids are skipped), at most `max` distinct looks.
Config.PedAvatars = { random = 16, max = 24, maxUserId = 4000000000 }
Config.PedHitDamage = 10 -- condition lost when you clip someone (and the no-crash bonus goes)
Config.NearMissSpeed = 25 -- studs/s: brush past someone at least this fast...
Config.NearMissRange = 8 -- ...within this many studs, without touching...
Config.NearMissCoins = 4 -- ...for this many coins
Config.NearMissMaxPerJob = 6
Config.CustomerOfferChance = 0.35 -- chance a job board includes a customer on foot
Config.HandoffBonus = 0.3 -- +30% for handing it over in person
Config.HandoffRange = 9 -- studs from the customer to hand it over
Config.HandoffMaxSpeed = 40 -- studs/s: you can hand it over on the move, not at full tilt
Config.CustomerSpeed = 4.5
Config.ThiefChance = 0.35 -- chance a thief grabs a parcel you drop in a crash
Config.ThiefSpeed = 13 -- studs/s: faster than walking, slower than a scooter
Config.ThiefSeconds = 30 -- catch them before they get this far
Config.ThiefCatchRange = 7
Config.ThiefCatchCoins = 15
Config.JobMinDistance = 250 -- city jobs go somewhere between these (studs, straight line)
Config.JobMaxDistance = 900

-- Sounds. The UI pops and jingles are Kenney CC0 recordings (art/audio/kenney/SOURCES.md); the rest are real
-- recordings from Roblox's licensed ProSoundEffects and APM libraries. Each has one or more takes (a random one plays,
-- so nothing repeats exactly) and a gain that evens out how loud they were recorded (vault: Audio). `duck` dips the
-- music while it plays; `spread` is how far the pitch wanders each time.
Config.Sounds = {
	click = { ids = { 77335806114757 }, gain = 1 },
	coin = { ids = { 96424646144063 }, gain = 1 },
	star = { ids = { 129953719200106 }, gain = 1 },
	deliver = { ids = { 79479882030346 }, gain = 1 },
	reveal = { ids = { 118402778526468 }, gain = 1 },
	levelup = { ids = { 1844584698 }, gain = 0.8, duck = true }, -- "Winner", a brass fanfare
	tada = { ids = { 1845399641 }, gain = 0.9, duck = true }, -- "Ta Dah": straight in the box
	cheer = { ids = { 9120974507, 9120974515, 9120974402 }, gain = 1.1, spread = 0.05 }, -- a crowd going up
	crash = { ids = { 9116546593, 9116546326, 9116546968, 9120256647 }, gain = 0.9, spread = 0.12 }, -- metal and debris
	thud = { ids = { 9113480915, 9113469292, 9113470969 }, gain = 0.9, spread = 0.1 }, -- a body hitting the ground
	hit = { ids = { 9113578867, 9113720294, 9113480915 }, gain = 1.3, spread = 0.12 }, -- cardboard
	splat = { ids = { 9113663566, 9113663393, 9113663579 }, gain = 1, spread = 0.1 }, -- a dropped cake
	skid = { ids = { 9113661499, 9113661510 }, gain = 0.6, spread = 0.08 },
	whoosh = { ids = { 9126229255, 9120718279 }, gain = 0.7, spread = 0.1 },
	launch = { ids = { 9125648149 }, gain = 1.2, spread = 0.05 },
	whistleUp = { ids = { 9119197896 }, gain = 2.5 }, -- slide whistle (recorded very quietly)
	lost = { ids = { 9119198140 }, gain = 4 }, -- slide whistle, falling
	horn = { ids = { 9113438543, 9116500104 }, gain = 1.6, spread = 0.12 }, -- a cross driver
	boost = { ids = { 9120718279 }, gain = 0.9 },
	thief = { ids = { 9117263265 }, gain = 0.6 }, -- a police whistle
	buy = { ids = { 9113728639, 9113728625, 9113728756 }, gain = 0.8 }, -- a till
	phone = { ids = { 9126072698 }, gain = 2 },
	news = { ids = { 9125390528 }, gain = 0.9 }, -- a bicycle bell: the post's here
	leaves = { ids = { 9114515381, 9114518070, 9114515384 }, gain = 1.1, spread = 0.15 }, -- through a hedge
	snap = { ids = { 9120801590, 9120801707, 9120804807 }, gain = 1.1, spread = 0.15 }, -- wood
	clang = { ids = { 9116773271, 9120888161, 9120888261 }, gain = 1.3, spread = 0.15 }, -- street furniture
	glass = { ids = { 9113850745, 9114173350 }, gain = 0.9, spread = 0.1 },
	roar = { ids = { 9113987603, 9113980512 }, gain = 1.5, spread = 0.06 }, -- the dragon
	flap = { ids = { 9120772394, 9120770357 }, gain = 1.2, spread = 0.1 }, -- its wings
	honk = { ids = { 9117241038, 9117241704, 9117240429 }, gain = 1.6, spread = 0.08 }, -- a party horn, slowed down
	boom = { ids = { 9114360994, 9114360785 }, gain = 1.6, spread = 0.12 },
	stomp = { ids = { 9114036511 }, gain = 1.8, spread = 0.1 },
	warble = { ids = { 9120972942 }, gain = 0.5 }, -- the UFO
}
-- Wind in your ears: a loop that comes up with speed (studs/s from..full), on a vehicle or in the air.
Config.Wind = { id = 9120610116, from = 45, full = 130, volume = 0.16 }
-- The world around you, very quietly, by area (WorldMap area names; anywhere else is the countryside).
Config.Ambience = {
	city = { id = 9112784381, volume = 1.1 }, -- distant traffic
	country = { id = 9112748023, volume = 2 }, -- morning birds
	coast = { id = 9112829678, volume = 1.5 }, -- gulls and rigging
	wild = { id = 9114057104, volume = 1.9 }, -- a whistling wind: snow and desert
}
Config.AmbienceAreas = {
	["Downtown"] = "city",
	["Old Town"] = "city",
	["Business Park"] = "city",
	["Industrial"] = "city",
	["Port City"] = "coast",
	["Gullhaven"] = "coast",
	["Palm Beach"] = "coast",
	["Snowpeak"] = "wild",
	["Dust Creek"] = "wild",
}
-- Music: full-length tracks from Roblox's licensed library (APMOfficial), shuffled and played one after another, about
-- half an hour before a repeat. {id, gain}: gain brings each to about -16 dB, so no track jumps out.
Config.Music = {
	{ 1839802242, 0.9 }, -- Bouncy Funk
	{ 9045368101, 1.15 }, -- Party Skank (ska)
	{ 1842172845, 0.7 }, -- Showtime! (funk)
	{ 1840082311, 0.75 }, -- Feel The Energy (funky disco)
	{ 1841004684, 0.8 }, -- Sunny Groove
	{ 1839559911, 0.55 }, -- Playful Ska
	{ 1843608490, 0.7 }, -- Catching Waves (surf)
	{ 1841266468, 1 }, -- Hot Weather
	{ 1840252607, 1.4 }, -- Dancing Sharp
	{ 9045295647, 1.15 }, -- Right On Time
	{ 9044563898, 0.85 }, -- Sunday Chilling
	{ 1842754293, 1.25 }, -- Summer Days
}
Config.MusicVolume = 0.14
Config.SfxVolume = 0.6 -- every effect's volume is scaled by this (the old mix was far too loud)
-- Recorded engine loops per vehicle (Roblox's licensed ProSoundEffects library), each picked by the owner by ear
-- on 7 Dec 2026 after measuring (vault: Audio). gain evens out the recordings' loudness (to about -26 dB; the
-- moped sits lower: the owner wants it quieter). The first five vehicles' were added on 22 Dec 2026.
Config.EngineSounds = {
	Scooter = { id = "rbxassetid://9112787844", gain = 0.4 }, -- go kart exhaust, -18.1 dB
	EBike = { id = "rbxassetid://9114265506", gain = 2.8 }, -- a small electric motor (wheelchair), -35.8 dB
	CargoBike = { id = "rbxassetid://9112909168", gain = 4 }, -- the bicycle again
	Van = { id = "rbxassetid://9112919555", gain = 0.85 }, -- an old car's idle from behind, -24.3 dB
	RocketScooter = { id = "rbxassetid://9119414082", gain = 0.7 }, -- rocket roar, -22.9 dB
	Moped = { id = "rbxassetid://9120434251", gain = 0.5 }, -- Virage go kart, -24.9 dB
	StuntBike = { id = "rbxassetid://9112909168", gain = 4 }, -- 10-speed bicycle, -47 dB (a bike is near-silent)
	BoxVan = { id = "rbxassetid://9112945424", gain = 1.46 }, -- Cadillac, -29.3 dB
	PickupTruck = { id = "rbxassetid://9112988132", gain = 0.8 }, -- Chevy pickup idle, -24.1 dB
	DeliveryTruck = { id = "rbxassetid://9112735322", gain = 0.35 }, -- dump truck, -16.9 dB
	Semi = { id = "rbxassetid://9112971190", gain = 1.0 }, -- 1979 Mack, -26.1 dB
	Snowmobile = { id = "rbxassetid://9112787430", gain = 1.0 }, -- go kart, -26.1 dB
	MonsterTruck = { id = "rbxassetid://9114833653", gain = 2.5 }, -- hot rod idle, -35.4 dB
	-- step 6 craft (owner's picks, 8 Dec 2026). `loop`: seconds of the take that loop (the helicopter takes are all
	-- fly-bys; 4-14 s is the steady stretch, measured). `idle`: the level held while someone is seated, so a hovering
	-- helicopter isn't silent.
	CargoBoat = { id = "rbxassetid://9112750624", gain = 0.66 }, -- bow wash slow trolling 2, -22.4 dB
	Hovercraft = { id = "rbxassetid://9112798559", gain = 1.4 }, -- jet skis some chop 1, -28.9 dB
	CargoHeli = { id = "rbxassetid://9113417561", gain = 0.9, loop = { 4, 14 }, idle = 0.8 }, -- Huey hovering, -25 dB
	CargoPlane = { id = "rbxassetid://9112773830", gain = 0.9, idle = 0.4 }, -- DC-8 jet 1, -25.1 dB
}

return Config
