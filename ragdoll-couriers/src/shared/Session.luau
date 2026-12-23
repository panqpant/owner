-- Session hooks: playtime gifts, the delivery chain and server events. Pure logic (tests/session.spec.luau).

local Session = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Session.config = if script then require(script.Parent.Config) else nil :: any

-- A gift's coins for a player of `level`: bigger as you level, so late gifts still matter.
function Session.giftCoins(base: number, level: number): number
	return math.floor(base * (1 + level / 20) + 0.5)
end

-- Whether gift `index` can be claimed `elapsed` seconds into a session, given the ones already claimed.
function Session.canClaim(index: number, elapsed: number, claimed: { [number]: boolean }): boolean
	local gift = Session.config.PlaytimeGifts[index]
	return gift ~= nil and not claimed[index] and elapsed >= gift.minutes * 60
end

-- The chain after a delivery: grows if this one came within the window of the last, else starts over at 1.
-- `extra`: more seconds than the usual window (the Momentum skill).
function Session.chainNext(chain: number, lastAt: number?, now: number, extra: number?): number
	local C = Session.config.Chain
	if lastAt and now - lastAt <= C.window + (extra or 0) then
		return math.min(chain + 1, C.max + 1)
	end
	return 1
end

-- Pay multiplier for a chain of `chain` deliveries in a row (the first link pays nothing extra).
function Session.chainMult(chain: number): number
	local C = Session.config.Chain
	return 1 + math.clamp(chain - 1, 0, C.max) * C.step
end

-- The event for round `round`: cycles through the kinds in a shuffled order that's the same for everyone
-- (seeded by the round), never the same kind twice in a row.
function Session.eventFor(round: number): any
	local E = Session.config.ServerEvents
	if round % 2 == 0 then
		return E.contract
	elseif round % 8 == 5 then
		return E.goose
	end
	round = (round + 1) // 2
	local kinds = E.kinds
	local function pick(r: number): number
		return (r * 2654435761 // 65536) % #kinds + 1 -- a cheap integer hash: scrambled but repeatable
	end
	local prev = if round > 1 then pick(round - 1) else 0
	local k = pick(round)
	if k == prev then
		k = k % #kinds + 1
	end
	return kinds[k]
end

-- Pay multiplier from an active event for a delivery (`fragile`, to `district`).
function Session.eventMult(event: any?, eventDistrict: string?, fragile: boolean, district: string?): number
	if not event or not event.mult then
		return 1
	end
	if event.fragileOnly and not fragile then
		return 1
	end
	if event.district and district ~= eventDistrict then
		return 1
	end
	return event.mult
end

return Session
