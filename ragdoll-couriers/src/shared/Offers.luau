-- What goes on a job board: items the player has unlocked, rolled by rarity, with no more than
-- Config.MaxLockedOffers needing a vehicle other than the one they're riding. Pure logic.

local Offers = {}

-- Lune tests set these themselves (there's no `script` outside Roblox).
Offers.config = if script then require(script.Parent.Config) else nil :: any
Offers.sizes = if script then require(script.Parent.ParcelSpecs) else nil :: any
Offers.items = if script then require(script.Parent.Items) else nil :: any
Offers.vehicles = if script then require(script.Parent.VehicleSpecs) else nil :: any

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

-- Where a parcel rides, from the middle of the cargo box: at its slot, turned (upright if it can be) so it fits, and
-- moved in from the walls. Loaded through a wall, it pushed the vehicle round for the whole trip.
function Offers.stow(size: Vector3, box: Vector3, slot: Vector3): CFrame
	local quarter = math.pi / 2
	for _, turn in
		{
			CFrame.identity,
			CFrame.Angles(0, quarter, 0),
			CFrame.Angles(quarter, 0, 0),
			CFrame.Angles(0, 0, quarter),
			CFrame.Angles(0, quarter, 0) * CFrame.Angles(quarter, 0, 0),
			CFrame.Angles(0, quarter, 0) * CFrame.Angles(0, 0, quarter),
		}
	do
		local t = turn:VectorToWorldSpace(size)
		local x, y, z = box.X - math.abs(t.X), box.Y - math.abs(t.Y), box.Z - math.abs(t.Z)
		if math.min(x, y, z) > -1e-3 then
			x, y, z = math.max(x, 0) / 2, math.max(y, 0) / 2, math.max(z, 0) / 2
			return CFrame.new(math.clamp(slot.X, -x, x), math.clamp(slot.Y, -y, y), math.clamp(slot.Z, -z, z)) * turn
		end
	end
	return CFrame.new(slot)
end

-- Can this vehicle carry this item: does it fit the box, and does the vehicle handle its tags?
function Offers.canCarry(item: any, vehicle: string): boolean
	local spec = Offers.vehicles[vehicle]
	return spec ~= nil
		and Offers.fits(Offers.sizes[item.base.id], spec.boxInner)
		and Offers.items.blockedBy(item, vehicle) == nil
end

-- The first vehicle (cheapest first) that can carry it.
function Offers.needs(item: any): string?
	for _, vehicle in Offers.config.VehicleOrder do
		if Offers.canCarry(item, vehicle) then
			return vehicle
		end
	end
	return nil
end

-- Items open to this player now: modelled, unlocked by level (object and rarity), in season.
local cache: { [string]: { [string]: { any } } } = {}
function Offers.eligible(level: number, month: number): { [string]: { any } }
	local key = level .. "/" .. month
	if cache[key] then
		return cache[key]
	end
	local Config = Offers.config
	local byRarity = {}
	local event
	for _, e in Config.Events or {} do
		if e.month == month then
			event = e
		end
	end
	for _, item in Offers.items.all() do
		local base = item.base
		local inSeason = base.month == nil or base.month == month
		if
			base.ready
			and inSeason
			and level >= base.level
			and level >= Config.RarityLevel[item.rarity]
			and Offers.needs(item)
		then
			byRarity[item.rarity] = byRarity[item.rarity] or {}
			-- this month's event objects go in several times: they turn up more often
			local copies = if event and table.find(event.items, base.id) then Config.EventWeight else 1
			for _ = 1, copies do
				table.insert(byRarity[item.rarity], item)
			end
		end
	end
	cache[key] = byRarity
	return byRarity
end

-- One item: a rarity by weight (among those with anything in them), then any item of that rarity.
function Offers.roll(eligible: { [string]: { any } }, random: () -> number): any?
	local Config = Offers.config
	local total = 0
	for rarity, list in eligible do
		if #list > 0 then
			total += Config.RarityWeights[rarity]
		end
	end
	if total == 0 then
		return nil
	end
	local pick = random() * total
	for _, rarity in Offers.items.spec.rarities do -- fixed order, so a seeded roll repeats
		local list = eligible[rarity]
		if list and #list > 0 then
			pick -= Config.RarityWeights[rarity]
			if pick <= 0 then
				return list[math.floor(random() * #list) + 1]
			end
		end
	end
	return nil
end

-- A board of `count` items for someone on `vehicle`: at most MaxLockedOffers need another vehicle. `luck` (0-1): the
-- chance each roll gets a second go and keeps the rarer (the Nose for Rares skill).
function Offers.board(
	level: number,
	month: number,
	vehicle: string,
	count: number,
	random: () -> number,
	luck: number?
): { any }
	local eligible = Offers.eligible(level, month)
	local out, locked, seen = {}, 0, {}
	for _ = 1, count * 40 do
		if #out >= count then
			break
		end
		local item = Offers.roll(eligible, random)
		if item and luck and random() < luck then
			local again = Offers.roll(eligible, random)
			local rarities = Offers.items.spec.rarities
			if table.find(rarities, again.rarity) > table.find(rarities, item.rarity) then
				item = again
			end
		end
		if item and not seen[item.id] then
			local needsOther = not Offers.canCarry(item, vehicle)
			if not needsOther or locked < Offers.config.MaxLockedOffers then
				seen[item.id] = true
				locked += if needsOther then 1 else 0
				table.insert(out, item)
			end
		end
	end
	return out
end

-- Pay for a job of this length: the item's pay at the typical distance, x0.6 to x2.
function Offers.pay(item: any, distance: number): number
	local factor = math.clamp(distance / Offers.config.TypicalJobDistance, 0.6, 2)
	return math.floor(item.pay * factor + 0.5)
end

return Offers
