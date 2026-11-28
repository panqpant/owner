-- Ragdoll Couriers: every tuning number in one place. Change these, press Play, feel the difference.

local Config = {}

-- Driving feel. The client simulates the scooter, so these are read on the client.
-- Three presets so a phone tester can compare feels without opening Studio.
Config.Presets = {
	{
		name = "Twitchy",
		maxSpeed = 60, -- studs/s
		accel = 45, -- studs/s^2
		brake = 80,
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
		maxSpeed = 55,
		accel = 38,
		brake = 70,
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
		maxSpeed = 48,
		accel = 28,
		brake = 60,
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

Config.RideHeight = 2.2 -- studs from the ray points to the ground at rest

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

-- Parcels, keyed like the models (art/export/Parcel_*). Sizes come from src/shared/ParcelSpecs.
-- pay: coins at 100% over a typical run (scaled by distance); fragility/tolerance: see Formula.impactDamage;
-- level: needed before it's offered; rare: offered this often (0-1) once unlocked; month: only offered then.
-- colour: for the stand-in block until the model is imported.
Config.Parcels = {
	Pillow = { name = "Pillow", pay = 60, fragility = 0.3, tolerance = 30, level = 1, colour = "f0f0ff" },
	Post = { name = "Post", pay = 50, fragility = 0.4, tolerance = 28, level = 1, colour = "c69c6d" },
	Teddy = { name = "Teddy", pay = 70, fragility = 0.35, tolerance = 28, level = 1, colour = "8b5a3c" },
	Pizza = { name = "Pizza", pay = 90, fragility = 0.8, tolerance = 22, level = 2, colour = "f4f4f8" },
	Laptop = { name = "Laptop", pay = 220, fragility = 1.1, tolerance = 22, level = 3, colour = "c9ccd4" },
	TV = { name = "TV", pay = 300, fragility = 1.2, tolerance = 22, level = 4, colour = "1e1e23" },
	Vase = { name = "Vase", pay = 240, fragility = 1.6, tolerance = 20, level = 5, colour = "508cdc" },
	Cake = { name = "Cake", pay = 280, fragility = 1.5, tolerance = 18, level = 5, colour = "f6a5c0" },
	FishTank = { name = "Fish Tank", pay = 700, fragility = 1.7, tolerance = 18, level = 7, colour = "78c8ff" },
	Sofa = { name = "Sofa", pay = 650, fragility = 0.6, tolerance = 26, level = 8, colour = "e98b7d" },
	Fridge = { name = "Fridge", pay = 900, fragility = 0.9, tolerance = 24, level = 9, colour = "f4f4f8" },
	Piano = { name = "Piano", pay = 1400, fragility = 1.3, tolerance = 20, level = 10, colour = "1e1e23" },
	HotTub = { name = "Hot Tub", pay = 1600, fragility = 0.7, tolerance = 24, level = 12, colour = "8b5a3c" },
	Chicken = {
		name = "Chicken",
		pay = 500,
		fragility = 0.6,
		tolerance = 24,
		level = 8,
		rare = 0.15,
		colour = "f4f4f8",
	},
	GoldStatue = {
		name = "Gold Statue",
		pay = 2000,
		fragility = 1.2,
		tolerance = 20,
		level = 12,
		rare = 0.1,
		colour = "ffd23f",
	},
	AlienEgg = {
		name = "Alien Egg",
		pay = 3000,
		fragility = 1.8,
		tolerance = 16,
		level = 15,
		rare = 0.08,
		colour = "8be08b",
	},
	Present = { name = "Present", pay = 150, fragility = 0.9, tolerance = 22, level = 2, month = 12, colour = "e8443a" },
	Pumpkin = { name = "Pumpkin", pay = 140, fragility = 0.9, tolerance = 24, level = 2, month = 10, colour = "ff9a2e" },
}
Config.FirstParcel = "Pillow" -- a brand-new player's first job is always this, and it survives anything
Config.OffersPerBoard = 3
Config.TypicalJobDistance = 500 -- pay is for this distance; longer runs pay more (x0.6 to x2)

-- Payout bonuses
Config.SpeedBonus = 0.2 -- +20% if delivered within par time
Config.CleanBonus = 0.25 -- +25% if you never crashed on the run
Config.ParSpeed = 35 -- par time = distance / this (studs/s)

-- Vehicles: each multiplies the chosen Feel preset. price in coins, level needed to buy.
-- protect: share of parcel damage the vehicle soaks up; crashResist: multiplies CrashDeltaV (harder to fall off).
Config.Vehicles = {
	Scooter = {
		name = "Scooter",
		price = 0,
		level = 1,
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
		price = 1500,
		level = 3,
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
		level = 6,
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
		price = 12000,
		level = 10,
		speed = 1.05,
		accel = 0.75,
		turn = 0.7,
		grip = 1.4,
		upright = 2.2,
		brake = 0.9,
		protect = 0.25,
		crashResist = 1.5,
	},
	RocketScooter = {
		name = "Rocket Scooter",
		price = 30000,
		level = 15,
		speed = 1.35,
		accel = 1.55,
		turn = 1.0,
		grip = 0.85,
		upright = 0.8,
		brake = 1.1,
		protect = 0,
		crashResist = 0.9,
	},
}
Config.VehicleOrder = { "Scooter", "EBike", "CargoBike", "Van", "RocketScooter" }

-- Upgrades: levels 0..MaxLevel, each level costs Upgrade.cost * (level + 1)^2.
-- engine: +speed/+accel, suspension: +upright/+damping, brakes: +brake, padding: -parcel damage,
-- cargo: holds the parcel more firmly (less rattling).
Config.UpgradeMaxLevel = 5
Config.Upgrades = {
	engine = { name = "Engine", cost = 300, speed = 0.05, accel = 0.08 },
	suspension = { name = "Suspension", cost = 250, upright = 0.1, damping = 0.08 },
	brakes = { name = "Brakes", cost = 200, brake = 0.12 },
	padding = { name = "Padding", cost = 350, protect = 0.08 },
	cargo = { name = "Cargo Hold", cost = 300, hold = 0.15 },
}

-- Progression: XP per delivery = XPBase + coins paid x XPPerCoin. Level L needs LevelXP x L^1.4 more XP.
Config.XPBase = 10
Config.XPPerCoin = 0.2
Config.LevelXP = 100
-- Districts open as you level up; jobs (and customers) only come from open ones.
Config.Districts = {
	{ name = "Hub", level = 1 },
	{ name = "Suburbs", level = 1 },
	{ name = "OldTown", label = "Old Town", level = 3 },
	{ name = "Docks", level = 6 },
	{ name = "Downtown", level = 9 },
	{ name = "Mountain", level = 12 },
}

-- Monetisation. Put the IDs from the Creator Dashboard here; anything left at 0 isn't offered.
-- Icons for all of these are in art/export/icons/ (pass_*, product_*).
Config.Passes = {
	DoublePay = { id = 0, name = "2x Pay", blurb = "Double coins from every delivery." },
	BubbleWrapPro = { id = 0, name = "Bubble Wrap Pro", blurb = "Parcels take half the damage." },
	VIP = { id = 0, name = "VIP", blurb = "+10% pay and a VIP tag." },
	AutoRoute = { id = 0, name = "Auto-Route", blurb = "A route line to every drop-off." },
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
	TrafficJam = { id = 0, name = "Traffic Jam", blurb = "Coming with moving traffic.", disabled = true },
}
-- Mystery Crate prizes and their odds (Roblox requires the odds of paid random items to be shown).
Config.CrateOdds = {
	{ chance = 0.60, coins = 300 },
	{ chance = 0.25, coins = 800 },
	{ chance = 0.10, coins = 2000 },
	{ chance = 0.04, coins = 5000 },
	{ chance = 0.01, vehicle = "RocketScooter", coins = 10000 }, -- the coins if they already own it
}

-- Pedestrians (city only)
Config.PedHitSpeed = 10 -- studs/s: slower than this and you just nudge past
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

-- Sounds. Built-in Studio sounds so nothing needs uploading; swap for better ones later.
Config.Sounds = {
	crash = "rbxasset://sounds/uuhhh.mp3",
	deliver = "rbxasset://sounds/electronicpingshort.wav",
	hit = "rbxasset://sounds/action_jump_land.mp3",
}

return Config
