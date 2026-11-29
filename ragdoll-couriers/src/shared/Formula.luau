-- Pure game maths: no Roblox APIs, so tests/formula.spec.luau runs it in Lune.

local Formula = {}

-- Condition points (0-100) lost from one impact.
function Formula.impactDamage(impact: number, fragility: number, tolerance: number, scale: number): number
	return math.max(0, impact - tolerance) * fragility * scale
end

export type Payout = { total: number, base: number, speedBonus: number, cleanBonus: number }

-- condition is 0-100.
function Formula.payout(
	pay: number,
	condition: number,
	seconds: number,
	parSeconds: number,
	crashed: boolean,
	speedBonus: number,
	cleanBonus: number
): Payout
	local base = math.floor(pay * math.clamp(condition, 0, 100) / 100 + 0.5)
	local speed = if seconds <= parSeconds and base > 0 then math.floor(base * speedBonus + 0.5) else 0
	local clean = if not crashed and base > 0 then math.floor(base * cleanBonus + 0.5) else 0
	return { total = base + speed + clean, base = base, speedBonus = speed, cleanBonus = clean }
end

-- The whole delivery pay, in the order the server applies it: base (+speed, +clean), +in person (customer
-- handoffs: `handoffShare` of the base), x the delivery bonuses (Bonuses.compute), x the pass/lucky/rank
-- multiplier, rounding at each step. Returns the Payout with `handoff` and the final `total`.
function Formula.delivery(
	pay: number,
	condition: number,
	seconds: number,
	parSeconds: number,
	crashed: boolean,
	speedBonus: number,
	cleanBonus: number,
	handoffShare: number,
	bonus: number,
	multiplier: number
): Payout & { handoff: number }
	local p = Formula.payout(pay, condition, seconds, parSeconds, crashed, speedBonus, cleanBonus) :: any
	p.handoff = math.floor(p.base * handoffShare + 0.5)
	p.total = math.floor((p.total + p.handoff) * bonus + 0.5)
	p.total = math.floor(p.total * multiplier + 0.5)
	return p
end

-- Pass, Lucky 15 and promotion multipliers together.
function Formula.multiplier(doublePay: boolean, vip: boolean, lucky: boolean, rank: number, rankStep: number): number
	return (if doublePay then 2 else 1) * (if vip then 1.1 else 1) * (if lucky then 2 else 1) * (1 + rank * rankStep)
end

return Formula
