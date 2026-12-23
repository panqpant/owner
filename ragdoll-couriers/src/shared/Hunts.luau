-- Special Deliveries (vault: Special Deliveries): something wants the parcel back, and it chases you the whole way.
-- Pure rules (tests/hunts.spec.luau): which one comes next, what it pays, and where the giant goose is.
-- The chase itself is Hunts.client; the creatures are Monsters.luau.

local Hunts = {}

export type Hunt = {
	id: string,
	item: string, -- the parcel's base id
	name: string,
	intro: string,
	tip: string,
	colour: string,
	damage: number, -- condition lost per hit
	every: number, -- seconds between attacks
	warn: number, -- seconds from the red ring to the hit
	radius: number,
}

-- in the order a new player meets them
Hunts.list = {
	{
		id = "Dragon",
		item = "DragonEgg",
		name = "MAMA'S EGG",
		intro = "MAMA WANTS HER EGG BACK!",
		tip = "Swerve out of the red rings",
		colour = "ff5a2e",
		damage = 12,
		every = 2.6,
		warn = 1.3,
		radius = 13,
	},
	{
		id = "Goose",
		item = "GoldenGoose",
		name = "GOOSE ON THE LOOSE",
		intro = "THAT GOOSE HAS A BIG BROTHER!",
		tip = "Don't slow down",
		colour = "ffd23f",
		damage = 12,
		every = 2.4,
		warn = 0.95,
		radius = 12,
	},
	{
		id = "Meteor",
		item = "Meteorite",
		name = "FALLING STAR",
		intro = "IT BROUGHT FRIENDS! LOOK UP!",
		tip = "Dodge the red rings",
		colour = "ff9a2e",
		damage = 10,
		every = 0.85,
		warn = 1.35,
		radius = 11,
	},
	{
		id = "Ufo",
		item = "UFO",
		name = "ALIEN PROPERTY",
		intro = "THEY WANT THEIR SHIP BACK!",
		tip = "Outrun the green beam",
		colour = "5cff8f",
		damage = 14,
		every = 5,
		warn = 0.8,
		radius = 11,
	},
} :: { Hunt }

local byId: { [string]: Hunt } = {}
for _, h in Hunts.list do
	byId[h.id] = h
end
function Hunts.get(id: string): Hunt
	return byId[id]
end

Hunts.from = 10 -- deliveries before the first one: an ordinary job has to be fun first
Hunts.every = 4 -- then one board in this many
Hunts.pay = 1.6
Hunts.distance = 1300 -- studs: long enough for a proper chase
Hunts.starPay = { 0, 0.2, 0.5 }
Hunts.floor = 40 -- hits alone never take the parcel below this: a rough first chase still pays

-- The parcel's condition after a hit.
function Hunts.hurt(condition: number, damage: number): number
	return math.max(math.min(condition, Hunts.floor), condition - damage)
end

-- Whether the board after `deliveries` deliveries has one.
function Hunts.due(deliveries: number): boolean
	return deliveries >= Hunts.from and (deliveries - Hunts.from) % Hunts.every == 0
end

-- The next one: any not met yet, in order, then whichever has the fewest stars (`stars`: id -> best).
function Hunts.pick(stars: { [string]: number }, random: () -> number): Hunt
	local fewest, pool = math.huge, {}
	for _, h in Hunts.list do
		local n = stars[h.id]
		if not n then
			return h
		end
		if n < fewest then
			fewest, pool = n, {}
		end
		if n == fewest then
			table.insert(pool, h)
		end
	end
	return pool[math.min(#pool, math.floor(random() * #pool) + 1)]
end

-- 3 stars untouched, 2 for a hit or two, else 1.
function Hunts.stars(hits: number): number
	return if hits == 0 then 3 elseif hits <= 2 then 2 else 1
end

---------------------------------------------------------------------------- the giant goose (a server event)

Hunts.Goose = {
	road = "downtown: Hub Boulevard",
	speed = 13, -- studs/s
	hp = 330, -- a ram takes off its speed (studs/s): about seven on a moped
	perPlayer = 260, -- more for each other courier in the server
	ram = 18, -- slower than this is a nudge
	reach = 17, -- studs from a foot
	cooldown = 0.9,
	reward = 150, -- coins x tier pay for everyone who rammed it, at least
	share = 300, -- and this split by damage done
	parcels = 14, -- golden parcels it bursts into
}

-- Where something walking up and down `path` at `speed` is after `t` seconds, and the way it faces.
function Hunts.walk(path: { Vector3 }, speed: number, t: number): (Vector3, Vector3)
	local total = 0
	for k = 1, #path - 1 do
		total += (path[k + 1] - path[k]).Magnitude
	end
	local d = (t * speed) % (2 * total)
	local back = d > total
	if back then
		d = 2 * total - d
	end
	for k = 1, #path - 1 do
		local step = path[k + 1] - path[k]
		if d <= step.Magnitude or k == #path - 1 then
			return path[k] + step.Unit * math.min(d, step.Magnitude), if back then -step.Unit else step.Unit
		end
		d -= step.Magnitude
	end
	return path[1], Vector3.zero
end

return Hunts
