-- Job twists: what makes one delivery play differently from the last. A job board rolls up to three on an offer, each
-- with its own rule and extra pay; the player sees them before picking. On top sits Overtime: a difficulty the player
-- turns up themselves, with no top. Pure rules (tests/twists.spec.luau); the server and client read `rules` and act on it.

local Twists = {}

-- `rule` keys, applied by whoever owns that part of a job:
--   damage: x parcel damage   par: x par time   pay is separate   lose: failing it loses the parcel, not just the extra
--   limit: x par time, a hard deadline   minSpeed: studs/s to stay above   maxTilt: degrees   air: seconds of jumps wanted
--   minCondition: %   noCrash: a crash fails it   grip, accel, upright, gravity: x the vehicle's handling
--   kick: studs/s the cargo shoves you sideways, every few seconds   cool: % lost a second   blind: no guide line
--   stops: extra addresses on the way   nearMiss: this many wanted
-- group: two of the same group never meet on one job. level: when it starts turning up.
Twists.list = {
	{
		id = "Rush",
		name = "RUSH",
		text = "Beat the clock for the extra",
		pay = 0.35,
		level = 2,
		group = "time",
		rule = { par = 1.2 },
	},
	{
		id = "Glass",
		name = "HANDLE WITH CARE",
		text = "Bumps hurt it twice as much",
		pay = 0.4,
		level = 2,
		group = "care",
		rule = { damage = 2 },
	},
	{
		id = "Showoff",
		name = "SHOW-OFF",
		text = "They want 2 seconds of air on the way",
		pay = 0.4,
		level = 3,
		group = "style",
		rule = { air = 2 },
	},
	{
		id = "Heavy",
		name = "HEAVY LOAD",
		text = "Slow to get going",
		pay = 0.3,
		level = 4,
		group = "weight",
		rule = { accel = 0.6 },
	},
	{
		id = "Alive",
		name = "IT'S ALIVE",
		text = "Something in the box keeps lurching",
		pay = 0.45,
		level = 5,
		group = "weight",
		rule = { kick = 14 },
	},
	{
		id = "Blind",
		name = "NO DIRECTIONS",
		text = "No guide line: use the map",
		pay = 0.35,
		level = 6,
		group = "route",
		rule = { blind = true },
	},
	{
		id = "Slick",
		name = "GREASY BOX",
		text = "Your tyres have half their grip",
		pay = 0.45,
		level = 7,
		group = "grip",
		rule = { grip = 0.5 },
	},
	{
		id = "Soup",
		name = "DON'T SPILL",
		text = "Leaning past 25 degrees spills it",
		pay = 0.5,
		level = 8,
		group = "care",
		rule = { maxTilt = 25 },
	},
	{
		id = "Hot",
		name = "PIPING HOT",
		text = "It goes cold: lose a little every second",
		pay = 0.4,
		level = 9,
		group = "care",
		rule = { cool = 0.35, minCondition = 60 },
	},
	{
		id = "Rounds",
		name = "ON YOUR ROUNDS",
		text = "Two extra stops first",
		pay = 0.8,
		level = 10,
		group = "route",
		rule = { stops = 2 },
	},
	{
		id = "Daredevil",
		name = "DAREDEVIL",
		text = "Brush past 5 people without touching",
		pay = 0.45,
		level = 12,
		group = "style",
		rule = { nearMiss = 5 },
	},
	{
		id = "Moon",
		name = "FLOATY",
		text = "It's full of helium",
		pay = 0.35,
		level = 14,
		group = "weight",
		rule = { gravity = 0.45 },
	},
	{
		id = "Wobbly",
		name = "TOP HEAVY",
		text = "Everything wants to tip over",
		pay = 0.5,
		level = 16,
		group = "grip",
		rule = { upright = 0.45 },
	},
	{
		id = "Fuse",
		name = "LIT FUSE",
		text = "Deliver in time or it goes off",
		pay = 0.9,
		level = 18,
		group = "time",
		rule = { limit = 2, lose = true },
	},
	{
		id = "Mint",
		name = "MINT CONDITION",
		text = "Must arrive at 90% or better",
		pay = 0.6,
		level = 20,
		group = "care",
		rule = { minCondition = 90 },
	},
	{
		id = "Sprint",
		name = "DON'T SLOW DOWN",
		text = "Stay fast: no crawling for 3 seconds",
		pay = 0.6,
		level = 24,
		group = "time",
		rule = { minSpeed = 25 },
	},
	{
		id = "OneShot",
		name = "ONE SHOT",
		text = "Crash once and it's gone",
		pay = 1,
		level = 28,
		group = "style",
		rule = { noCrash = true, lose = true },
	},
}
local byId: { [string]: any } = {}
for _, t in Twists.list do
	byId[t.id] = t
end
function Twists.get(id: string): any
	return byId[id]
end

-- How many twists an offer carries: chances of 0, 1, 2 and 3 by level. A new player's jobs are nearly all plain.
Twists.counts = {
	{ level = 1, chances = { 1, 0, 0, 0 } },
	{ level = 2, chances = { 0.5, 0.5, 0, 0 } },
	{ level = 8, chances = { 0.25, 0.55, 0.2, 0 } },
	{ level = 20, chances = { 0.1, 0.45, 0.35, 0.1 } },
	{ level = 40, chances = { 0.05, 0.3, 0.4, 0.25 } },
}

-- Rolls an offer's twists: ids, all from different groups. `recent` (ids from the last jobs) come up a quarter as often,
-- so the same one doesn't keep turning up. random() is 0..1.
function Twists.roll(level: number, recent: { string }, random: () -> number): { string }
	local chances = Twists.counts[1].chances
	for _, c in Twists.counts do
		if level >= c.level then
			chances = c.chances
		end
	end
	local want, r = 0, random()
	for k, c in chances do
		if r < c then
			want = k - 1
			break
		end
		r -= c
	end
	local out, used = {}, {}
	for _ = 1, want do
		local total, pool = 0, {}
		for _, t in Twists.list do
			if level >= t.level and not used[t.group] then
				local weight = if table.find(recent, t.id) then 0.25 else 1
				total += weight
				table.insert(pool, { t = t, weight = weight })
			end
		end
		local pick = random() * total
		for k, p in pool do
			pick -= p.weight
			if pick < 0 or k == #pool then
				used[p.t.group] = true
				table.insert(out, p.t.id)
				break
			end
		end
	end
	return out
end

-- Every rule of these twists in one table (groups keep them from clashing).
function Twists.rules(ids: { string }): { [string]: any }
	local out = {}
	for _, id in ids do
		for key, value in byId[id].rule do
			out[key] = value
		end
	end
	return out
end

-- Extra pay for the twists the player kept to: 1 + each one's share, and 10% more on top for each past the first.
-- `failed`: ids they broke. Those pay nothing extra, but don't touch the rest.
function Twists.pay(ids: { string }, failed: { [string]: boolean }?): number
	local extra, kept = 0, 0
	for _, id in ids do
		if not (failed and failed[id]) then
			extra += byId[id].pay
			kept += 1
		end
	end
	return (1 + extra) * (1 + 0.1 * math.max(0, kept - 1))
end

-- Overtime: endless difficulty from `fromLevel`. Clearing a job at your highest opens the next. Pay climbs steadily;
-- the squeeze levels off, so it gets very hard but never impossible. Kept by beating `deadline` x par (squeezed) at `minCondition` % or better.
Twists.Overtime = {
	fromLevel = 25,
	payStep = 0.06,
	payFull = 25,
	payTail = 0.01,
	damageStep = 0.05,
	damageMax = 4,
	deadline = 2.4,
	minCondition = 50,
	parFloor = 0.6,
}
function Twists.overtime(level: number): { pay: number, damage: number, par: number }
	local O = Twists.Overtime
	return {
		pay = 1 + math.min(level, O.payFull) * O.payStep + math.max(0, level - O.payFull) * O.payTail,
		damage = math.min(O.damageMax, 1 + level * O.damageStep),
		par = O.parFloor + (1 - O.parFloor) * 0.96 ^ level,
	}
end

return Twists
