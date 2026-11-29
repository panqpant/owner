-- Run with: lune run tests/formula.spec.luau
local Formula = require("../src/shared/Formula")

local function eq(a, b, what)
	assert(a == b, `{what}: expected {b}, got {a}`)
end

-- damage
eq(Formula.impactDamage(10, 1.2, 22, 0.6), 0, "below tolerance is free")
eq(Formula.impactDamage(32, 1, 22, 0.5), 5, "linear above tolerance")

-- payout
local p = Formula.payout(300, 50, 10, 20, false, 0.2, 0.25)
eq(p.base, 150, "half condition, half pay")
eq(p.speedBonus, 30, "speed bonus")
eq(p.cleanBonus, 38, "clean bonus rounds")
eq(p.total, 218, "total")

local slow = Formula.payout(300, 100, 30, 20, true, 0.2, 0.25)
eq(slow.total, 300, "no bonuses when slow and crashed")

local ruined = Formula.payout(300, -5, 1, 20, false, 0.2, 0.25)
eq(ruined.total, 0, "ruined parcel pays nothing, no bonuses")

-- the whole delivery: base 300 at 100%, on time (+60), clean (+75), handed over (+30% of base = 90)
local d = Formula.delivery(300, 100, 10, 20, false, 0.2, 0.25, 0.3, 1.5, 1)
eq(d.handoff, 90, "in-person bonus is a share of the base")
eq(d.total, 788, "(300 + 60 + 75 + 90) x 1.5 bonuses, rounded")
eq(Formula.delivery(300, 100, 10, 20, false, 0.2, 0.25, 0, 1, 2.2).total, 957, "435 x 2.2 (2x Pay and VIP)")
eq(Formula.multiplier(true, true, false, 0, 0.1), 2.2, "2x Pay and VIP")
eq(Formula.multiplier(false, false, true, 3, 0.1), 2.6, "Lucky and three promotion stars")
eq(Formula.multiplier(false, false, false, 0, 0.1), 1, "nothing")

print("formula: all tests passed")
