-- Everything that grows besides coins and the career (Career.luau): a skill point every level, a rank for every vehicle and
-- every district, and Fame for going global again and again. Ranks and Fame have no top, so there's always a next one.
-- Pure rules (tests/growth.spec.luau proves something is always within reach, from the first minute to hour 1,000).

local Growth = {}

-- One point a level. Levels start over when you go global, and so do the points: build a different courier each run.
-- `each`: what one rank adds. `needs`: points already in that branch.
Growth.skills = {
	{
		branch = "Rider",
		id = "Balance",
		name = "Balance",
		text = "Harder to knock off",
		each = 0.03,
		max = 10,
		needs = 0,
	},
	{
		branch = "Rider",
		id = "Launch",
		name = "Launch",
		text = "Quicker off the line",
		each = 0.02,
		max = 10,
		needs = 0,
	},
	{ branch = "Rider", id = "TopEnd", name = "Top End", text = "Higher top speed", each = 0.01, max = 10, needs = 8 },
	{
		branch = "Rider",
		id = "Bounce",
		name = "Bounce Back",
		text = "Up again sooner after a crash",
		each = 0.05,
		max = 8,
		needs = 16,
	},
	{
		branch = "Handler",
		id = "Padding",
		name = "Soft Hands",
		text = "Parcels take less damage",
		each = 0.02,
		max = 10,
		needs = 0,
	},
	{
		branch = "Handler",
		id = "Grip",
		name = "Tight Straps",
		text = "Parcels stay in the box longer",
		each = 0.04,
		max = 10,
		needs = 0,
	},
	{
		branch = "Handler",
		id = "Salvage",
		name = "Salvage",
		text = "Damaged parcels still pay more",
		each = 0.02,
		max = 10,
		needs = 8,
	},
	{
		branch = "Handler",
		id = "Lucky",
		name = "Second Chance",
		text = "A lost parcel sometimes comes back",
		each = 0.03,
		max = 8,
		needs = 16,
	},
	{
		branch = "Hustler",
		id = "Haggle",
		name = "Haggle",
		text = "More pay for twists",
		each = 0.03,
		max = 10,
		needs = 0,
	},
	{
		branch = "Hustler",
		id = "Tips",
		name = "Charm",
		text = "Big tips come more often",
		each = 0.05,
		max = 10,
		needs = 0,
	},
	{
		branch = "Hustler",
		id = "Nose",
		name = "Nose for Rares",
		text = "Rare parcels turn up more",
		each = 0.03,
		max = 10,
		needs = 8,
	},
	{
		branch = "Hustler",
		id = "Reroll",
		name = "Picky",
		text = "NEW JOBS recharges 6 seconds sooner",
		each = 1,
		max = 5,
		needs = 16,
	},
	{ branch = "Boss", id = "Study", name = "Quick Study", text = "More XP", each = 0.02, max = 10, needs = 0 },
	{
		branch = "Boss",
		id = "Chain",
		name = "Momentum",
		text = "More time to keep a chain going",
		each = 6,
		max = 10,
		needs = 0,
	},
	{
		branch = "Boss",
		id = "Manager",
		name = "Manager",
		text = "Your shelf earns more",
		each = 0.03,
		max = 10,
		needs = 8,
	},
	{
		branch = "Boss",
		id = "Night",
		name = "Night Shift",
		text = "Longer earning while you're away (hours)",
		each = 0.5,
		max = 8,
		needs = 16,
	},
}
local skillById: { [string]: any } = {}
for _, s in Growth.skills do
	skillById[s.id] = s
end

function Growth.pointsLeft(level: number, ranks: { [string]: number }): number
	local spent = 0
	for id, r in ranks do
		spent += if skillById[id] then r else 0
	end
	return math.max(0, level - 1 - spent)
end

-- Whether the next rank of a skill can be bought now, and why not.
function Growth.canLearn(id: string, level: number, ranks: { [string]: number }): (boolean, string?)
	local s = skillById[id]
	if not s then
		return false, "No such skill"
	elseif (ranks[id] or 0) >= s.max then
		return false, "Maxed"
	elseif Growth.pointsLeft(level, ranks) < 1 then
		return false, "Level up for a point"
	end
	local inBranch = 0
	for _, other in Growth.skills do
		if other.branch == s.branch then
			inBranch += ranks[other.id] or 0
		end
	end
	if inBranch < s.needs then
		return false, `{s.needs - inBranch} more in {s.branch}`
	end
	return true, nil
end

function Growth.skill(id: string, ranks: { [string]: number }): number
	return (ranks[id] or 0) * skillById[id].each
end

-- Mastery: a rank for each vehicle (jobs ridden on it) and each district (jobs delivered there). Kept when you go global.
-- Rank r to r + 1 takes `first` + r x `grow` jobs, never more than `most`. Pay rises `pay` a rank up to `payRanks`; the ranks go on for ever.
Growth.Mastery = {
	vehicle = { first = 2, grow = 0.6, most = 12, pay = 0.01, payRanks = 25 },
	district = { first = 2, grow = 0.5, most = 12, pay = 0.006, payRanks = 25 },
	-- coins on ranks 3 and 5, then every 5th for ever: this many x the rank
	prizes = { vehicle = 100, district = 60 },
}
function Growth.jobsFor(kind: string, rank: number): number
	local m = Growth.Mastery[kind]
	return math.min(m.most, math.floor(m.first + rank * m.grow))
end
-- Rank reached after `jobs`, the jobs into it, and what the next needs.
function Growth.rank(kind: string, jobs: number): (number, number, number)
	local rank, rest = 0, jobs
	while rest >= Growth.jobsFor(kind, rank) do
		rest -= Growth.jobsFor(kind, rank)
		rank += 1
	end
	return rank, rest, Growth.jobsFor(kind, rank)
end
function Growth.masteryPay(kind: string, rank: number): number
	local m = Growth.Mastery[kind]
	return 1 + math.min(rank, m.payRanks) * m.pay
end
function Growth.prize(kind: string, rank: number): number?
	return if rank == 3 or rank % 5 == 0 then Growth.Mastery.prizes[kind] * rank else nil
end

-- Fame: what Global Stars buy once every perk (Career.Prestige) is maxed. Each costs one star more than the last and adds
-- `pay`, less and less (a square root), so run 30 is still worth it and can't run away.
Growth.Fame = { pay = 0.05 }
function Growth.fameCost(fame: number): number
	return 1 + fame
end
function Growth.famePay(fame: number): number
	return 1 + Growth.Fame.pay * math.sqrt(fame)
end

return Growth
