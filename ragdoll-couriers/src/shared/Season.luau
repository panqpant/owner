-- The monthly Courier Season: a free 10-tier track everyone is in automatically (Roblox's season-pass
-- guidance; Jailbreak's season is the model). Points come from the core loop: deliveries and finished
-- challenges. Each tier pays coins; the last one also gives that month's paint, which can only be
-- earned that month. Pure logic, tested with Lune: lune run tests/season.spec.luau

local Season = {}

Season.TIERS = 10
Season.POINTS = 25 -- per tier: 250 for the whole track, about 5 good sessions
Season.DELIVERY, Season.DAILY, Season.WEEKLY = 1, 3, 10 -- points per delivery / challenge / weekly quest
Season.FINAL_COINS = 5000

function Season.id(year: number, month: number): number
	return year * 100 + month
end

function Season.tier(points: number): number
	return math.min(Season.TIERS, math.floor(points / Season.POINTS))
end

-- Coins for reaching `tier`; the final tier also gives the month's paint (the caller adds it).
function Season.coins(tier: number): number
	return if tier >= Season.TIERS then Season.FINAL_COINS else 250 * tier
end

function Season.daysLeft(year: number, month: number, day: number): number
	local days = ({ 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 })[month]
	if month == 2 and (year % 4 == 0 and (year % 100 ~= 0 or year % 400 == 0)) then
		days = 29
	end
	return days - day + 1 -- today counts
end

-- Adds points to a save's season ({ id, points, tier }), starting fresh when the month changed.
-- Returns the tiers this just reached (usually none, sometimes one).
function Season.add(state: { id: number, points: number, tier: number }, id: number, amount: number): { number }
	if state.id ~= id then
		state.id, state.points, state.tier = id, 0, 0
	end
	state.points += amount
	local reached = {}
	while state.tier < Season.tier(state.points) do
		state.tier += 1
		table.insert(reached, state.tier)
	end
	return reached
end

return Season
