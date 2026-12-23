-- Oddities (vault: Oddities): something daft on the road ahead, on about one job in ten. Pure rules and the list
-- (tests/oddities.spec.luau); Oddities.client plays them. Never in the way of the job: nothing here blocks you or hurts
-- the parcel, and jobs with a tight clock don't get one.

local Oddities = {}

export type Oddity = {
	id: string,
	play: string, -- "smash", "catch", "dodge", "parade", "rain" or "float"
	model: string, -- in CityAssets
	size: number, -- how many times life size
	name: string,
	colour: string, -- its bits
	sound: string?, -- Config.Sounds
}

local function o(
	id: string,
	play: string,
	model: string,
	size: number,
	name: string,
	colour: string,
	sound: string?
): Oddity
	return { id = id, play = play, model = model, size = size, name = name, colour = colour, sound = sound }
end

Oddities.tips = {
	smash = "RAM IT!",
	catch = "CATCH IT!",
	dodge = "DODGE IT!",
	parade = "DON'T HIT THEM!",
	rain = "GRAB THEM!",
	float = "RIDE UNDER IT!",
}

Oddities.list = {
	o("Pinata", "smash", "Parcel_Pinata", 7, "PIÑATA!", "e8448c"),
	o("Piggy", "smash", "Parcel_PiggyBank", 8, "SOMEBODY'S SAVINGS!", "ff9fb8", "glass"),
	o("Cake", "smash", "Parcel_WeddingCake", 6, "THE WEDDING'S OFF!", "f4f4f8", "splat"),
	o("Gumballs", "smash", "Parcel_GumballMachine", 6, "GUMBALLS!", "e8443a", "glass"),
	o("Watermelon", "smash", "Parcel_Watermelon", 8, "ONE OF YOUR FIVE A DAY!", "e8443a", "splat"),
	o("Snowman", "smash", "Parcel_Snowman", 5, "SNOW MAN'S LAND!", "f4f8ff", "splat"),
	o("Pumpkin", "smash", "Parcel_Pumpkin", 8, "GIANT PUMPKIN!", "ff8a2e", "splat"),
	o("Present", "smash", "Parcel_Present", 6, "SPECIAL PRESENT!", "e8443a"),

	o("Treasure", "catch", "Parcel_TreasureChest", 3.4, "RUNAWAY TREASURE!", "ffd23f"),
	o("GoldGoose", "catch", "Parcel_GoldenGoose", 3, "GOLDEN GOOSE CHASE!", "ffd23f", "honk"),
	o("Butler", "catch", "Parcel_RobotButler", 2.6, "THE BUTLER DID IT!", "9aa4b8", "clang"),
	o("Turkey", "catch", "Parcel_FrozenTurkey", 4.5, "DINNER'S GETTING AWAY!", "e8c8a0", "splat"),
	o("RoboVac", "catch", "Parcel_RoboVac", 4, "IT WANTS TO BE FREE!", "3a3d46", "clang"),
	o("Lobster", "catch", "Parcel_Lobster", 3.6, "LOBSTER ON THE RUN!", "e8443a"),
	o("HotDog", "catch", "Parcel_HotDog", 5, "VERY FAST FOOD!", "ffb22e", "splat"),

	o("Basketball", "dodge", "Parcel_Basketball", 13, "LOOK OUT, BALL!", "ff8a2e"),
	o("BeachBall", "dodge", "Parcel_BeachBall", 14, "BEACH BALL!", "3a7bf0"),
	o("Cheese", "dodge", "Parcel_CheeseWheel", 9, "CHEESE ROLLING!", "ffd23f"),
	o("Disco", "dodge", "Parcel_DiscoBall", 8, "DISCO INFERNO!", "c8d0ff"),
	o("Globe", "dodge", "Parcel_Globe", 10, "IT'S THE END OF THE WORLD!", "3a9bf0"),
	o("Football", "dodge", "Parcel_Football", 15, "MIND THE BALL!", "f4f4f8"),

	o("Ducks", "parade", "Parcel_RubberDuck", 3, "DUCK CROSSING!", "ffd23f", "honk"),
	o("Penguins", "parade", "Parcel_Penguin", 2.2, "PENGUIN CROSSING!", "3a3d46"),
	o("Gnomes", "parade", "Parcel_Gnome", 2.6, "THE GNOMES ARE MARCHING!", "e8443a"),
	o("Tortoises", "parade", "Parcel_Tortoise", 2.8, "RUSH HOUR!", "43b85c"),
	o("Cows", "parade", "Alp_Cow", 1, "COWS!", "f4f4f8"),
	o("RobotDogs", "parade", "Parcel_RobotDog", 2.2, "WALKIES!", "9aa4b8", "clang"),

	o("DonutRain", "rain", "Parcel_Donuts", 3, "RAINING DONUTS!", "ff9fc8"),
	o("TeddyRain", "rain", "Parcel_Teddy", 2.4, "TEDDIES FROM ABOVE!", "b8804a"),
	o("TacoRain", "rain", "Parcel_Taco", 4, "TACO TUESDAY!", "ffb22e"),
	o("BurgerRain", "rain", "Parcel_Burger", 3.2, "HEAVY LUNCH!", "c8803a"),
	o("DinoRain", "rain", "Parcel_DinoPlush", 2.6, "DINOS, INCOMING!", "43b85c"),

	o("Sofa", "float", "Parcel_Sofa", 2.6, "SOFA, SO GOOD!", "e8443a"),
	o("Piano", "float", "Parcel_Piano", 2.8, "GRAND ENTRANCE!", "3a3d46"),
	o("HotTub", "float", "Parcel_HotTub", 2.4, "BATH TIME!", "3a9bf0"),
	o("Cownapped", "float", "Alp_Cow", 1.2, "THEY'RE TAKING THE COW!", "8affb0", "warble"),
} :: { Oddity }

Oddities.byId = {} :: { [string]: Oddity }
for _, odd in Oddities.list do
	Oddities.byId[odd.id] = odd
end

Oddities.chance = 0.1 -- a job (the owner's number); if this one can't have it, it waits for the next that can
Oddities.from = 4 -- deliveries first: learn the job before the road goes strange
Oddities.room = 700 -- studs of road: a shorter job has nowhere to put one
Oddities.coins = 60 -- x tier pay, for doing it properly
Oddities.first = 3 -- x that the first time you meet each one

-- Which one: mostly something they haven't met, so it stays new for hundreds of jobs.
function Oddities.pick(seen: { [string]: any }, random: () -> number): Oddity
	local fresh = {}
	for _, odd in Oddities.list do
		if not seen[odd.id] then
			table.insert(fresh, odd)
		end
	end
	local pool = if #fresh > 0 and random() < 0.75 then fresh else Oddities.list
	return pool[math.min(#pool, math.floor(random() * #pool) + 1)]
end

function Oddities.count(seen: { [string]: any }): number
	local n = 0
	for _, odd in Oddities.list do
		if seen[odd.id] then
			n += 1
		end
	end
	return n
end

-- What it pays: `share` is how well they did (0 to 1, the client's word, so never trusted past that).
function Oddities.pay(share: any, new: boolean, tierPay: number): number
	if type(share) ~= "number" or share ~= share then
		return 0
	end
	return math.floor(Oddities.coins * math.clamp(share, 0, 1) * (if new then Oddities.first else 1) * tierPay + 0.5)
end

return Oddities
