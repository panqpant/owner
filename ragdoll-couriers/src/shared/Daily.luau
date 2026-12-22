-- The daily login reward and the three daily challenges. Pure logic: the same player gets the same
-- challenges all day on every server (seeded by day and user id), and new ones tomorrow.

local Daily = {}

Daily.KINDS = {
	{ kind = "deliver", target = 5, reward = 300, text = "Deliver %d parcels" },
	{ kind = "rare", target = 2, reward = 500, text = "Deliver %d Rare or better" },
	{ kind = "perfect", target = 2, reward = 400, text = "Deliver %d at 95%%+ condition" },
	{ kind = "nearmiss", target = 5, reward = 250, text = "Get %d near misses" },
	{ kind = "twist", target = 3, reward = 350, text = "Keep to %d job twists" },
	{ kind = "mastery", target = 2, reward = 400, text = "Go up %d mastery ranks" },
	{ kind = "slam", target = 3, reward = 400, text = "Land %d launch deliveries" },
	{ kind = "coins", target = 1500, reward = 300, text = "Earn %d coins from deliveries" },
	{ kind = "streak", target = 3, reward = 450, text = "Make %d clean deliveries in a row" },
}
Daily.PER_DAY = 3
Daily.XP = 50 -- per challenge completed

-- The login reward for day `streak` of a streak: 100 coins a day, +100 per day, up to 700, and every
-- 7th day a jackpot (x3): something worth not breaking the streak for.
function Daily.reward(streak: number): number
	return 100 * math.min(streak, 7) * (if streak % 7 == 0 then 3 else 1)
end

-- Returns the new streak and the coins, or nil if today's is already claimed.
function Daily.login(lastDay: number, streak: number, today: number): (number?, number?)
	if today <= lastDay then
		return nil, nil
	end
	local newStreak = if today == lastDay + 1 then streak + 1 else 1
	return newStreak, Daily.reward(newStreak)
end

-- A small deterministic generator (Roblox's Random isn't available to the Lune tests).
local function rng(seed: number): () -> number
	local state = seed % 2147483647
	if state <= 0 then
		state += 2147483646
	end
	return function()
		state = (state * 48271) % 2147483647
		return state / 2147483647
	end
end

-- Today's challenges for this player: Daily.PER_DAY different kinds.
function Daily.challenges(day: number, userId: number): { any }
	local random = rng(day * 1000003 + userId)
	local pool = table.clone(Daily.KINDS)
	local out = {}
	for _ = 1, Daily.PER_DAY do
		local k = math.floor(random() * #pool) + 1
		local c = table.remove(pool, k)
		table.insert(out, {
			kind = c.kind,
			target = c.target,
			reward = c.reward,
			text = string.format(c.text, c.target),
			progress = 0,
			done = false,
		})
	end
	return out
end

-- This week's two quests for this player: the same kinds as the daily challenges, 8x the target and
-- 6x the reward. A goal for the whole week. `week` = os.time() // 604800.
Daily.WEEKLY_TARGET, Daily.WEEKLY_REWARD, Daily.WEEKLY_XP = 8, 6, 300
function Daily.weekly(week: number, userId: number): { any }
	local text = {}
	for _, kind in Daily.KINDS do
		text[kind.kind] = kind.text
	end
	local out = {}
	for k, c in Daily.challenges(week * 7919 + 13, userId) do -- (a different seed from any day's)
		if k > 2 then
			break
		end
		local target = c.target * Daily.WEEKLY_TARGET
		table.insert(out, {
			kind = c.kind,
			target = target,
			reward = c.reward * Daily.WEEKLY_REWARD,
			text = string.format(text[c.kind], target) .. " this week",
			progress = 0,
			done = false,
		})
	end
	return out
end

-- Adds progress to today's challenges of this kind; returns the ones this just completed.
function Daily.bump(list: { any }, kind: string, amount: number, absolute: boolean?): { any }
	local finished = {}
	for _, c in list do
		if c.kind == kind and not c.done then
			c.progress = if absolute then math.max(c.progress, amount) else c.progress + amount
			if c.progress >= c.target then
				c.progress, c.done = c.target, true
				table.insert(finished, c)
			end
		end
	end
	return finished
end

return Daily
