-- Road events and secrets (vault: Road Events and Secrets). Pure rules, shared by server and client, tested by
-- tests/secrets.spec.luau. The spots come from WorldSecrets (art/map/world_secrets.py).

local Secrets = {}
Secrets.config = nil :: any -- Config, set by whoever requires this (tests inject their own)

-- A whole number from two, the same on every machine (no Random: it isn't in Lune, and every client must agree).
-- Every product stays under 2^53, so no low digits are lost: those are the ones % reads.
local function mix(a: number, b: number): number
	local x = (a % 1048576 * 7919 + b * 104729 + 12345) % 2147483647
	for _ = 1, 3 do
		x = x * 48271 % 2147483647
		x = bit32.bxor(x, bit32.rshift(x, 15)) % 2147483647
	end
	return x
end

export type Event = { spot: number, kind: string, start: number, stop: number }

-- The road events running at server time `now`, over `spots` spots: Config.RoadEvents.slots of them at once, each
-- lasting `length` seconds, the slots staggered so one changes every length/slots seconds. Every client works
-- this out from the server clock, so all players see the same sheep on the same road.
function Secrets.events(now: number, spots: number): { Event }
	local E = Secrets.config.RoadEvents
	local out, used = {}, {}
	if spots < 1 then
		return out
	end
	for slot = 1, E.slots do
		local phase = slot * E.length / E.slots
		local window = math.floor((now + phase) / E.length)
		local h = mix(window, slot)
		local spot = h % spots + 1
		if not used[spot] then -- two slots on one spot: the first wins
			used[spot] = true
			local start = window * E.length - phase
			table.insert(out, {
				spot = spot,
				kind = E.kinds[mix(h, 7) % #E.kinds + 1],
				start = start,
				stop = start + E.length,
			})
		end
	end
	return out
end

-- Coins for finding gnome number `found` (counting this one): the find plus any milestone it reaches.
function Secrets.gnomeCoins(found: number): (number, number)
	local G = Secrets.config.Gnomes
	return G.coins, G.milestones[found] or 0
end

-- Whether a time trial over `len` studs in `seconds` is believable (no faster than Config.Trials.fastest studs/s,
-- quicker than any vehicle) and not abandoned (slower than Config.Trials.slowest).
function Secrets.trialValid(len: number, seconds: number): boolean
	local T = Secrets.config.Trials
	return seconds >= len / T.fastest and seconds <= len / T.slowest
end

-- Coins for a finished trial: the first run pays firstCoins, a new best pays bestCoins, otherwise nothing.
function Secrets.trialCoins(best: number?, seconds: number): number
	local T = Secrets.config.Trials
	if best == nil then
		return T.firstCoins
	end
	return if seconds < best then T.bestCoins else 0
end

return Secrets
