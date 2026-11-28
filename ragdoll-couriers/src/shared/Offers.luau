-- Which parcels a player can be offered, and what a job pays. Pure logic (the server rolls the dice).

local Offers = {}

-- Lune tests set these themselves (there's no `script` outside Roblox).
Offers.config = if script then require(script.Parent.Config) else nil :: any
Offers.sizes = if script then require(script.Parent.ParcelSpecs) else nil :: any

local function sorted(v: Vector3): { number }
	local t = { v.X, v.Y, v.Z }
	table.sort(t)
	return t
end

-- Fits in the cargo box in some orientation (smallest side in the smallest gap, and so on).
function Offers.fits(size: Vector3, box: Vector3): boolean
	local a, b = sorted(size), sorted(box)
	return a[1] <= b[1] and a[2] <= b[2] and a[3] <= b[3]
end

-- Parcels this player could be offered right now: unlocked by level, in season, and fitting the box.
function Offers.eligible(level: number, box: Vector3, month: number): { string }
	local out = {}
	for id, def in Offers.config.Parcels do
		local inSeason = def.month == nil or def.month == month
		if level >= def.level and inSeason and Offers.fits(Offers.sizes[id], box) then
			table.insert(out, id)
		end
	end
	table.sort(out) -- stable order so a seeded roll is repeatable
	return out
end

-- One parcel from the eligible list; rare ones only come up that often.
function Offers.roll(eligible: { string }, random: () -> number): string?
	local common, rare = {}, {}
	for _, id in eligible do
		table.insert(if Offers.config.Parcels[id].rare then rare else common, id)
	end
	for _, id in rare do
		if random() < Offers.config.Parcels[id].rare then
			return id
		end
	end
	if #common == 0 then
		return nil
	end
	return common[math.floor(random() * #common) + 1]
end

-- Pay for a job of this length: the parcel's pay at the typical distance, x0.6 to x2.
function Offers.pay(parcelId: string, distance: number): number
	local Config = Offers.config
	local factor = math.clamp(distance / Config.TypicalJobDistance, 0.6, 2)
	return math.floor(Config.Parcels[parcelId].pay * factor + 0.5)
end

return Offers
