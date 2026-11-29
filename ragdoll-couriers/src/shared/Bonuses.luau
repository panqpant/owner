-- The delivery bonuses: one place computes them, so the popup always shows exactly what was paid.

local Bonuses = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Bonuses.config = if script then require(script.Parent.Config) else nil :: any

export type Context = {
	firstTime: boolean,
	condition: number,
	streak: number, -- clean deliveries in a row before this one
	setComplete: boolean,
	featured: boolean,
	district: string?,
	minute: number, -- os.time() // 60, for rush hour
	districtCount: number, -- deliveries already made to this district
	friends: number?, -- Roblox friends in the same server
	convoy: boolean?, -- a friend delivered within Config.ConvoySeconds
	event: { name: string, mult: number }?, -- a seasonal event this object belongs to
	tip: boolean?, -- a surprise generous customer (Config.TipChance)
	express: boolean?, -- an EXPRESS job delivered inside its deadline
}

-- Returns the total multiplier and the lines for the popup, e.g. { "New item x1.5" }.
function Bonuses.compute(c: Context): (number, { string })
	local B = Bonuses.config.Bonus
	local mult, lines = 1, {}
	local function add(label: string, m: number)
		if m ~= 1 then
			mult *= m
			table.insert(lines, `{label} x{math.floor(m * 100 + 0.5) / 100}`)
		end
	end
	add("New item", if c.firstTime then B.firstTime else 1)
	add("Perfect", if c.condition >= 99.5 then B.perfect else 1)
	add(`Clean streak {c.streak}`, 1 + math.min(c.streak * B.streakStep, B.streakMax))
	add("Set complete", if c.setComplete then B.setComplete else 1)
	add("Featured", if c.featured then B.featured else 1)
	add("Rush hour", if c.district == B.rushDistrict and Bonuses.isRushHour(c.minute) then B.rushHour else 1)
	add("Regular", if c.districtCount >= B.regularAfter then B.regular else 1)
	local friends = c.friends or 0
	add(`{friends} friend{if friends == 1 then "" else "s"} here`, 1 + math.min(friends * B.friendStep, B.friendMax))
	add("Convoy", if c.convoy then B.convoy else 1)
	if c.event then
		add(c.event.name, c.event.mult)
	end
	add("BIG TIP!", if c.tip then Bonuses.config.TipMultiplier else 1)
	add("EXPRESS", if c.express then Bonuses.config.Express.bonus else 1)
	return mult, lines
end

-- The seasonal event running in this month, if any, and whether an object belongs to it.
function Bonuses.event(month: number, baseId: string?): any?
	for _, e in Bonuses.config.Events or {} do
		if e.month == month and (baseId == nil or table.find(e.items, baseId)) then
			return e
		end
	end
	return nil
end

-- A wipeout from how far (flat) and how high a rider flew, in studs: its size in metres, and its coins.
-- `jobPay` is the pay of the job they were on (nil: no job, no coins); coins are capped at a share of it.
function Bonuses.wipeout(distance: number, height: number, jobPay: number?): (number, number)
	local W = Bonuses.config.Wipeout
	local metres = math.min(math.floor(distance / 3.6), W.maxMetres)
	local up = math.min(math.max(0, math.floor(height / 3.6)), W.maxMetres)
	if metres < W.minMetres then
		return metres, 0
	end
	if not jobPay then
		return metres, 0
	end
	return metres, math.min(W.maxCoins, math.floor(jobPay * W.jobShare), metres * W.perMetre + up * W.perHeightMetre)
end

-- Coins for a clean jump of `air` seconds (0 under the minimum).
function Bonuses.stunt(air: number): number
	local S = Bonuses.config.Stunt
	if air < S.minAir then
		return 0
	end
	return math.min(S.maxCoins, math.floor(air * S.perSecond))
end

-- The Dex milestone reached when the collection grows to `count` different items, if any: its coins.
function Bonuses.dexMilestone(count: number): number?
	return Bonuses.config.DexMilestones[count]
end

-- Weekend Double XP: Saturday and Sunday (UTC). A reason to come back at the weekend, every weekend,
-- with nothing to set up. XP only: coins stay as they are, so the economy doesn't inflate.
function Bonuses.weekend(time: number): boolean
	local day = (os.date("!*t", time) :: any).wday -- 1 = Sunday, 7 = Saturday
	return day == 1 or day == 7
end

-- Coins for the time someone was away (tips), or 0 under Config.AwayMinHours.
function Bonuses.awayTips(secondsAway: number, level: number): number
	local C = Bonuses.config
	local hours = secondsAway / 3600
	if hours < C.AwayMinHours then
		return 0
	end
	return math.floor(math.min(hours, C.AwayHoursMax) * (C.AwayPerHour + C.AwayPerLevel * level))
end

function Bonuses.isRushHour(minute: number): boolean
	local B = Bonuses.config.Bonus
	return minute % B.rushEvery < B.rushMinutes
end

-- Today's featured object: the same for everyone, a different modelled one each day.
function Bonuses.featured(day: number, bases: { any }): string?
	local ready = {}
	for _, b in bases do
		if b.ready then
			table.insert(ready, b.id)
		end
	end
	if #ready == 0 then
		return nil
	end
	return ready[(day * 7919) % #ready + 1] -- a big prime stride, so neighbours in the list aren't back to back
end

return Bonuses
