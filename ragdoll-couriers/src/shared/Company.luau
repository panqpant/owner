-- Your company (tier 4 on): couriers you hire, landmarks you buy, and going global (selling up to start again in a new
-- market, with Global Stars to spend). Pure logic: the server runs it, the client shows it, tests/company.spec.luau and
-- tests/career.sim.luau check it. `profile` is the save: company, buildings, prestige, vehicles, upgrades, tier, level.

local Career = if script then require(script.Parent.Career) else require("./Career")
local Growth = if script then require(script.Parent.Growth) else require("./Growth")

local Company = {}

Company.FROM_TIER = 4

---------------------------------------------------------------------------- couriers

-- What a courier is like. rate: x earnings; kind: what they're good with (and `bonus` for it); away: share earned while
-- the player's offline (others: AWAY); trouble: x how often they break down; team: added to everyone else's rate.
Company.Traits = {
	speedy = { name = "SPEED FREAK", text = "Earns more, crashes twice as much", rate = 1.25, trouble = 2.5 },
	careful = { name = "CAREFUL", text = "Never breaks down", rate = 1, trouble = 0 },
	owl = { name = "NIGHT OWL", text = "Earns in full while you're away", rate = 1, away = 1 },
	pedals = { name = "TWO WHEELS", text = "+60% on mopeds and bikes", rate = 1, kind = "bike", bonus = 0.6 },
	rig = { name = "BIG RIG", text = "+40% in vans and trucks", rate = 1, kind = "truck", bonus = 0.4 },
	sea = { name = "SEA LEGS", text = "+50% on the water", rate = 1, kind = "water", bonus = 0.5 },
	sky = { name = "HIGH FLYER", text = "+50% in the air", rate = 1, kind = "air", bonus = 0.5 },
	mate = { name = "GOOD MATE", text = "Everyone else earns 4% more", rate = 0.9, team = 0.04 },
	keen = { name = "KEEN", text = "Levels up twice as fast", rate = 0.95, learn = 2 },
}

-- Everyone there is to hire. id: also their portrait (art/marketing/build_crew.py: crew_<id>). bio: on the hire card.
-- help: what they text when they break down.
Company.People = {
	{
		id = "dave",
		name = "Dave",
		trait = "keen",
		bio = "Has a licence. Won't say what for.",
		help = "boss. goose. BIG goose",
	},
	{
		id = "nana",
		name = "Nana Jean",
		trait = "careful",
		bio = "40 years, zero crashes, many opinions.",
		help = "stopped for a wee sit down dear",
	},
	{
		id = "turbo",
		name = "Turbo",
		trait = "speedy",
		bio = "Thinks amber means faster.",
		help = "ok so the van is upside down BUT it was sick",
	},
	{
		id = "mo",
		name = "Mo",
		trait = "mate",
		bio = "Brings biscuits for the whole team.",
		help = "gave my spare wheel to a stranger. and my wheel",
	},
	{
		id = "bricks",
		name = "Bricks",
		trait = "rig",
		bio = "Lifts sofas for fun. Yours, once.",
		help = "bridge was lower than the van. is now same height",
	},
	{
		id = "pip",
		name = "Pip",
		trait = "pedals",
		bio = "Can wheelie further than most people drive.",
		help = "wheelied. forgot to stop. in a pond",
	},
	{
		id = "colin",
		name = "Colin",
		trait = "careful",
		bio = "Reads the manual. Then reads it to you.",
		help = "I have filled in form 7B. Please also come here",
	},
	{
		id = "wendy",
		name = "Wendy",
		trait = "owl",
		bio = "Has never seen a morning.",
		help = "sat nav says im in the sea. sat nav is right",
	},
	{
		id = "gary",
		name = "Gary",
		trait = "keen",
		bio = "On holiday since 2009. Took the job anyway.",
		help = "stopped for a photo. handbrake didnt",
	},
	{
		id = "captain",
		name = "The Captain",
		trait = "sea",
		bio = "One eye, two boats, no map.",
		help = "run aground. on a roundabout",
	},
	{
		id = "zoom",
		name = "Zoom",
		trait = "speedy",
		bio = "Late for everything, somehow early.",
		help = "i was going so fast i overtook my own wheel",
	},
	{
		id = "beatrix",
		name = "Beatrix",
		trait = "mate",
		bio = "Knows every dog on every street.",
		help = "met a dog. following the dog. lost",
	},
	{
		id = "midnight",
		name = "Midnight",
		trait = "owl",
		bio = "Nobody has seen them arrive. Or leave.",
		help = "the shadows have a flat tyre",
	},
	{
		id = "tank",
		name = "Tank",
		trait = "rig",
		bio = "Parks wherever Tank wants.",
		help = "tree got in way. tree sorry now. van also sorry",
	},
	{
		id = "mrs_p",
		name = "Mrs Pemberton",
		trait = "careful",
		bio = "Will tell your mother.",
		help = "the engine is making a noise and I do not care for it",
	},
	{
		id = "steve",
		name = "Steve",
		trait = "mate",
		bio = "Everyone knows a Steve.",
		help = "its steve. you know. steve. send help",
	},
	{
		id = "ivy",
		name = "Ivy",
		trait = "pedals",
		bio = "Only takes the scenic route.",
		help = "a hedge has my bike and wont give it back",
	},
	{
		id = "sunny",
		name = "Sunny",
		trait = "sky",
		bio = "Learned to fly from a cereal box.",
		help = "found out what the red button does",
	},
	{
		id = "olga",
		name = "Olga",
		trait = "rig",
		bio = "Once pulled a truck. With another truck.",
		help = "truck is stuck. I am not worried. Truck is worried",
	},
	{
		id = "lucky",
		name = "Lucky",
		trait = "keen",
		bio = "Struck by lightning. Twice. Still here.",
		help = "lightning again",
	},
	{
		id = "kevin",
		name = "Kevin",
		trait = "owl",
		bio = "Very sorry in advance.",
		help = "sorry. sorry. its on fire but only a bit. sorry",
	},
	{
		id = "rex",
		name = "Rex",
		trait = "sea",
		bio = "Smells of fish. It isn't fish.",
		help = "seagulls took the keys",
	},
	{
		id = "duchess",
		name = "The Duchess",
		trait = "sky",
		bio = "Does not do ground level.",
		help = "one's helicopter has been clamped",
	},
	{
		id = "baz",
		name = "Baz",
		trait = "speedy",
		bio = "Banned from three car parks.",
		help = "good news: found a shortcut. bad news: it was a shop",
	},
}
Company.byId = {} :: { [string]: any }
for _, p in Company.People do
	Company.byId[p.id] = p
end

-- Little texts they send while you ride. {trait} lists are only for that trait.
Company.Chatter = {
	any = {
		"just delivered a piano. up stairs. ask me how my back is",
		"customer said keep the change. it was a button",
		"do we have a dental plan. asking for my teeth",
		"parcel is ticking. is that good",
		"a pigeon signed for it",
		"what does fragile mean",
		"found a gnome. he's the manager now",
		"traffic. been behind the same sheep for ten minutes",
		"someone tipped me a cake. there is no more cake",
		"five stars!! out of a hundred",
		"boss the box said this way up. which way is this",
		"nearly there. been nearly there for an hour",
	},
	speedy = { "new record!! also new bumper needed", "is there a speed limit. follow up: since when" },
	careful = { "arrived safely. as one should", "I let everyone out at the junction. all of them" },
	owl = { "its so quiet out here. except for the owls. hi owls", "why is the sun" },
	pedals = { "legs like tree trunks. face like tomato", "overtook a taxi on the hill. he cried" },
	rig = { "small car asked me to move. I moved the small car", "horn go BWAAAARP" },
	sea = { "waves today. rude ones", "fish stole my sandwich" },
	sky = { "you look tiny from up here boss", "cloud was not a cloud. was a sheep. dont ask" },
	mate = { "group hug at the depot later. attendance is mandatory", "made everyone jumpers" },
	keen = { "I LOVE THIS JOB", "can i do a double shift. a triple. what comes after triple" },
}

Company.SLOTS = 10
Company.HIRE = { price = 60000, growth = 1.6 } -- the nth courier costs price x growth^(n-1)
Company.RATE = 130 -- coins a minute at level 1 on a x1 vehicle
Company.AWAY = 0.5
Company.AWAY_HOURS = 4
Company.LEVEL_STEP = 0.06 -- more earnings a level

-- A courier's level from the minutes they've worked: quick at first, never stops. Also how far into it (0 to 1).
function Company.level(minutes: number): (number, number)
	local l = math.sqrt(minutes / 8)
	return math.floor(l) + 1, l % 1
end

local function kindOf(vehicle: string): string
	local of = Career.of[vehicle]
	if of.class ~= "ground" then
		return of.class
	end
	return if of.tier <= 2 then "bike" else "truck"
end

function Company.slots(profile: any): number
	return Company.SLOTS + (profile.prestige.perks.ExtraSlot or 0)
end

-- What hiring one more costs (nil: every desk is taken).
function Company.hirePrice(profile: any): number?
	local n = #profile.company.crew
	if n >= Company.slots(profile) then
		return nil
	end
	local H = Company.HIRE
	return math.floor(H.price * H.growth ^ n / 1000 + 0.5) * 1000
end

-- The three people looking for work today: never anyone already on the crew. Everyone sees who they are and what they
-- cost before hiring: nothing here is a lucky dip. `seed` moves on with each hire.
function Company.candidates(profile: any, day: number, userId: number): { string }
	local taken = {}
	for _, m in profile.company.crew do
		taken[m.id] = true
	end
	local state = (day * 7919 + userId % 100003 * 31 + profile.company.seed * 104729) % 2147483647
	local pool, out = {}, {}
	for _, p in Company.People do
		if not taken[p.id] then
			table.insert(pool, p.id)
		end
	end
	for _ = 1, math.min(3, #pool) do
		state = (state * 48271 + 11) % 2147483647
		table.insert(out, table.remove(pool, state % #pool + 1) :: string)
	end
	return out
end

-- The best vehicle they own that nobody's using, themselves included (nil: none).
function Company.freeVehicle(profile: any): string?
	local used = { [profile.equipped] = true }
	for _, m in profile.company.crew do
		used[m.v] = true
	end
	for k = #Career.order, 1, -1 do
		local id = Career.order[k]
		if profile.vehicles[id] and not used[id] then
			return id
		end
	end
	return nil
end

-- The player wants `vehicle` for themselves: whoever has it moves to the best one going spare.
function Company.release(profile: any, vehicle: string)
	for _, m in profile.company.crew do
		if m.v == vehicle then
			m.v = ""
			m.v = Company.freeVehicle(profile) or ""
		end
	end
end

-- Everyone in the vehicle they're best with: the pairing that adds most goes first.
function Company.bestFit(profile: any)
	local crew, free = table.clone(profile.company.crew), {}
	for id in profile.vehicles do
		if id ~= profile.equipped and Career.of[id] then
			free[id] = true
		end
	end
	while #crew > 0 and next(free) do
		local who, what, most = 1, "", -1
		for k, m in crew do
			for _, id in Career.order do -- (in order: a tie always goes the same way)
				if free[id] then
					m.v = id
					local rate = Company.rate(profile, m)
					if rate > most then
						who, what, most = k, id, rate
					end
				end
			end
		end
		crew[who].v = what
		free[what] = nil
		table.remove(crew, who)
	end
	for _, m in crew do -- more people than vehicles
		m.v = ""
	end
end

-- Coins a minute one courier brings in. A better vehicle, its upgrades, their level and what they're good at all count.
-- With no vehicle they're on foot.
function Company.rate(profile: any, m: any): number
	local person = Company.byId[m.id]
	local trait = Company.Traits[person.trait]
	local rate = Company.RATE * trait.rate * (1 + Company.LEVEL_STEP * (Company.level(m.xp) - 1))
	if m.v ~= "" and Career.of[m.v] and profile.vehicles[m.v] then
		local levels = 0
		for _, l in profile.upgrades[m.v] or {} do
			levels += l
		end
		rate *= Career.of[m.v].pay * (1 + 0.02 * levels)
		if trait.kind == kindOf(m.v) then
			rate *= 1 + trait.bonus
		end
	else
		rate *= 0.6
	end
	local team = 0
	for _, other in profile.company.crew do
		if other ~= m then
			team += Company.Traits[Company.byId[other.id].trait].team or 0
		end
	end
	return rate * (1 + team) * (1 + Company.perk(profile, "crew")) * Company.market(profile).crew
end

function Company.total(profile: any): number
	local sum = 0
	for _, m in profile.company.crew do
		sum += Company.rate(profile, m)
	end
	return sum
end

-- Brings the till up to `now` (os.time()): everyone's pay since it was last done, and their experience. `away`: the player
-- was offline (half pay for most, up to a few hours). `broken`: the id of someone stuck at the roadside. Returns what came in.
function Company.settle(profile: any, now: number, away: boolean, broken: string?): number
	local company = profile.company
	local seconds = if company.at == 0 then 0 else math.max(0, now - company.at)
	company.at = now
	if away then
		seconds = math.min(seconds, (Company.AWAY_HOURS + Company.perk(profile, "hours")) * 3600)
	end
	local sum = 0
	for _, m in company.crew do
		if m.id ~= broken then
			local trait = Company.Traits[Company.byId[m.id].trait]
			local share = if away then trait.away or Company.AWAY else 1
			sum += Company.rate(profile, m) * seconds / 60 * share
		end
	end
	for _, m in company.crew do -- after everyone's pay: a level gained now counts from now
		if m.id ~= broken then
			local trait = Company.Traits[Company.byId[m.id].trait]
			m.xp += seconds / 60 * (trait.learn or 1) * (if away then 0.5 else 1)
		end
	end
	company.till += sum
	return sum
end

-- Who breaks down next: the troublesome ones more, the careful never. nil: nobody can.
function Company.breakdown(profile: any, random: () -> number): string?
	local total = 0
	for _, m in profile.company.crew do
		total += Company.Traits[Company.byId[m.id].trait].trouble or 1
	end
	local roll = random() * total
	for _, m in profile.company.crew do
		roll -= Company.Traits[Company.byId[m.id].trait].trouble or 1
		if roll < 0 then
			return m.id
		end
	end
	return nil
end

function Company.member(profile: any, id: string): any?
	for _, m in profile.company.crew do
		if m.id == id then
			return m
		end
	end
	return nil
end

---------------------------------------------------------------------------- landmarks

-- Real places in the world, cheapest first. door: the address (its Building attribute) you travel to and the flag stands
-- by. perk: what it adds, by name (Company.perk); the ones named like a Growth skill add to that skill.
Company.Sites = {
	{ id = "camp", name = "Pinecone Scout Camp", price = 250000, perk = "Study", amount = 0.15, text = "+15% XP" },
	{
		id = "maze",
		name = "The Maze",
		door = "The Maze Heart",
		price = 400000,
		perk = "Haggle",
		amount = 0.2,
		text = "Twists pay 20% more",
	},
	{
		id = "balloons",
		name = "Dust Creek Balloons",
		price = 600000,
		perk = "slam",
		amount = 0.2,
		text = "Launches pay 20% more",
	},
	{
		id = "lookout",
		name = "Highpoint Lookout",
		price = 900000,
		perk = "Padding",
		amount = 0.12,
		text = "Parcels take 12% less damage",
	},
	{
		id = "fair",
		name = "Pier Lane Fair",
		price = 1400000,
		perk = "Tips",
		amount = 0.4,
		text = "Big tips 40% more often",
	},
	{
		id = "dam",
		name = "Stillwater Dam",
		price = 2000000,
		perk = "hours",
		amount = 4,
		text = "Couriers earn 4 hours longer while you're away",
	},
	{
		id = "wind",
		name = "Dust Creek Wind Farm",
		price = 3000000,
		perk = "crew",
		amount = 0.2,
		text = "Couriers earn 20% more",
	},
	{
		id = "mine",
		name = "Deepdelve Mine",
		price = 4500000,
		perk = "Nose",
		amount = 0.12,
		text = "Rare parcels turn up more",
	},
	{
		id = "bigair",
		name = "Snowpeak Big Air",
		price = 7000000,
		perk = "Bounce",
		amount = 0.2,
		text = "Back on your feet 20% sooner",
	},
	{
		id = "airfield",
		name = "Dust Creek Airfield",
		door = "Dust Creek Drop Zone",
		price = 10000000,
		perk = "craft",
		amount = 0.25,
		text = "Boats and aircraft pay 25% more",
	},
	{
		id = "palace",
		name = "Frostfall Ice Palace",
		price = 16000000,
		perk = "rescue",
		amount = 1,
		text = "Rescues pay double",
	},
	{
		id = "stadium",
		name = "Parcel Park Stadium",
		price = 25000000,
		perk = "pay",
		amount = 0.15,
		text = "Every job pays 15% more",
	},
}
Company.siteById = {} :: { [string]: any }
for _, s in Company.Sites do
	s.door = s.door or s.name
	Company.siteById[s.id] = s
end

-- What the landmarks they own add up to for this perk.
function Company.perk(profile: any, name: string): number
	local sum = 0
	for _, s in Company.Sites do
		if s.perk == name and profile.buildings[s.id] then
			sum += s.amount
		end
	end
	return sum
end

function Company.canBuySite(profile: any, id: any): (boolean, string?)
	local s = Company.siteById[id]
	if not s then
		return false, "No such place"
	elseif profile.buildings[id] then
		return false, "Owned"
	elseif profile.tier < Company.FROM_TIER then
		return false, "Depot Boss first"
	elseif profile.coins < s.price then
		return false, "Need " .. s.price
	end
	return true, nil
end

---------------------------------------------------------------------------- what the company is worth

-- Everything they've built, in coins: licences, vehicles, landmarks and the crew.
function Company.value(profile: any): number
	local sum = 0
	for t = 2, profile.tier do
		sum += Career.Tiers[t].licence
	end
	for id in profile.vehicles do
		sum += if Career.of[id] then Career.of[id].price else 0
	end
	for id in profile.buildings do
		sum += if Company.siteById[id] then Company.siteById[id].price else 0
	end
	local H = Company.HIRE
	for k = 1, #profile.company.crew do
		sum += H.price * H.growth ^ (k - 1)
	end
	return math.floor(sum)
end

---------------------------------------------------------------------------- going global

-- Where a new run can be. Each changes the rules for that whole run. pay: every job; bike/water/air: that kind; twist:
-- what twists pay (and `moreTwists`); damage: parcels; slam: launches; crew: couriers; licence: what licences cost.
Company.Markets = {
	{ id = "Hubtown", text = "Home. No surprises.", icon = "menu_jobs" },
	{ id = "Pedalgrad", text = "No room for vans: mopeds and bikes pay x3", bike = 3, icon = "vehicle_ebike" },
	{
		id = "Twistville",
		text = "Nothing's simple: more twists, and they pay x1.5",
		twist = 1.5,
		moreTwists = true,
		icon = "skill_reroll",
	},
	{
		id = "Porcelain City",
		text = "Everything breaks: double damage, x1.6 pay",
		damage = 2,
		pay = 1.6,
		icon = "twist_glass",
	},
	{
		id = "Boomburg",
		text = "They like an entrance: launches pay x2.5, all else x0.9",
		slam = 2.5,
		pay = 0.9,
		icon = "twist_fuse",
	},
	{
		id = "Saltmarsh",
		text = "Water everywhere: boats pay x2, licences cost 20% less",
		water = 2,
		licence = 0.8,
		icon = "vehicle_cargoboat",
	},
	{
		id = "Skyhaven",
		text = "Built on clouds: aircraft pay x2, licences cost 15% more",
		air = 2,
		licence = 1.15,
		icon = "vehicle_cargoplane",
	},
	{
		id = "Nightfall",
		text = "The city that never sleeps: couriers earn x2, you earn x0.85",
		crew = 2,
		pay = 0.85,
		icon = "skill_night",
	},
}
Company.marketById = {} :: { [string]: any }
for _, m in Company.Markets do
	for _, key in { "pay", "bike", "water", "air", "twist", "damage", "slam", "crew", "licence" } do
		m[key] = m[key] or 1
	end
	Company.marketById[m.id] = m
end
function Company.market(profile: any): any
	return Company.marketById[profile.prestige.market] or Company.Markets[1]
end
-- The three places on offer after this run: ones they haven't stamped first.
function Company.offers(profile: any): { string }
	local fresh, seen = {}, {}
	for k, m in Company.Markets do
		if m.id ~= profile.prestige.market then
			table.insert(
				if profile.prestige.stamps[m.id] then seen else fresh,
				{ id = m.id, k = (k * 5 + profile.prestige.runs * 3) % 11 }
			)
		end
	end
	for _, list in { fresh, seen } do
		table.sort(list, function(a, b)
			return if a.k ~= b.k then a.k < b.k else a.id < b.id
		end)
	end
	table.move(seen, 1, #seen, #fresh + 1, fresh)
	return { fresh[1].id, fresh[2].id, fresh[3].id }
end

-- ok, and what's missing
function Company.canGoGlobal(profile: any): (boolean, string?)
	local P = Career.Prestige
	if profile.level < P.level then
		return false, `Reach level {P.level}`
	elseif not profile.vehicles[P.vehicle] then
		return false, `Own the {Career.of[P.vehicle].name}`
	end
	return true, nil
end
-- The stars selling up now would bring.
function Company.stars(profile: any): number
	local P = Career.Prestige
	return P.minStars + math.max(0, Company.value(profile) - P.freeValue) // P.starsPerValue
end

-- Sells the company: coins, level, vehicles, crew and landmarks go; stars come. Kept: skills, mastery, the Dex, Overtime,
-- paint and tuning. Returns the stars earned. (The server checks canGoGlobal and that `market` was on offer.)
function Company.goGlobal(profile: any, market: string): number
	local stars, prestige = Company.stars(profile), profile.prestige
	prestige.stamps[prestige.market] = (prestige.stamps[prestige.market] or 0) + 1
	prestige.runs += 1
	prestige.stars += stars
	prestige.market = market
	profile.coins = (prestige.perks.HeadStart or 0) * Career.Prestige.perks.HeadStart.coins
	profile.xp, profile.level, profile.tier, profile.licences = 0, 1, 1, {}
	profile.vehicles, profile.equipped, profile.upgrades = { Moped = true }, "Moped", {}
	profile.buildings = {}
	profile.overtime.on = 0
	local company = profile.company
	company.crew, company.till, company.at = {}, 0, 0
	return stars
end

-- Global Stars: ok, the price of the next point (nil: maxed), and why not. "Fame" never runs out (Growth.fameCost).
function Company.canBuyPerk(profile: any, id: any): (boolean, number?, string?)
	local prestige = profile.prestige
	local price
	if id == "Fame" then
		price = Growth.fameCost(prestige.perks.Fame or 0)
	else
		local perk = Career.Prestige.perks[id]
		if not perk then
			return false, nil, "No such perk"
		elseif (prestige.perks[id] or 0) >= perk.max then
			return false, nil, "Maxed"
		end
		price = perk.cost
	end
	if prestige.stars < price then
		return false, price, `Need {price}`
	end
	return true, price, nil
end

-- What everything the company has does to a job's pay on `vehicle` (on top of the vehicle's own pay): the market, the
-- landmarks, Global Pay and Fame.
function Company.jobPay(profile: any, vehicle: string): number
	local market, kind = Company.market(profile), kindOf(vehicle)
	local pay = market.pay * (1 + Company.perk(profile, "pay"))
	if kind == "bike" or kind == "water" or kind == "air" then
		pay *= market[kind]
	end
	if kind == "water" or kind == "air" then
		pay *= 1 + Company.perk(profile, "craft")
	end
	local perks = profile.prestige.perks
	pay *= 1 + (perks.GlobalPay or 0) * Career.Prestige.perks.GlobalPay.pay
	return pay * Growth.famePay(perks.Fame or 0)
end

-- What the next licence costs them.
function Company.licencePrice(profile: any, tier: number): number
	local track = (profile.prestige.perks.FastTrack or 0) * Career.Prestige.perks.FastTrack.licence
	return math.floor(Career.Tiers[tier].licence * (1 - track) * Company.market(profile).licence + 0.5)
end

return Company
