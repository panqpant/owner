-- The Shelf: your rarest deliveries on display, earning coins while you're away. No management: it
-- always shows the best items in your Delivery Dex, and more slots open as you level up. Pure logic.

local Shelf = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Shelf.config = if script then require(script.Parent.Config) else nil :: any

function Shelf.slots(level: number): number
	local S = Shelf.config.Shelf
	return math.min(S.maxSlots, S.baseSlots + math.floor(level / S.slotEvery))
end

-- The item ids on show: the rarest in `collection` (tostring(itemId) -> entry), ties to the newest id.
-- `rarityOf(id)` gives the item's rarity name.
function Shelf.best(collection: { [string]: any }, level: number, rarityOf: (number) -> string?): { number }
	local rates = Shelf.config.Shelf.perHour
	local ids = {}
	for key in collection do
		local id = tonumber(key)
		if id and rates[rarityOf(id) or ""] then
			table.insert(ids, id)
		end
	end
	table.sort(ids, function(a, b)
		local ra, rb = rates[rarityOf(a) :: string], rates[rarityOf(b) :: string]
		return if ra ~= rb then ra > rb else a > b
	end)
	local out = {}
	for k = 1, math.min(#ids, Shelf.slots(level)) do
		out[k] = ids[k]
	end
	return out
end

-- Coins an hour from the items on show.
function Shelf.rate(ids: { number }, rarityOf: (number) -> string?): number
	local rates, total = Shelf.config.Shelf.perHour, 0
	for _, id in ids do
		total += rates[rarityOf(id) or ""] or 0
	end
	return total
end

-- Coins earned since `since` at `rate`, capped at capHours (so a long break isn't worth more than a day).
-- shortcut: paid at today's rate, even for hours before a new item went up; fine while rates are small.
function Shelf.earned(rate: number, since: number, now: number, extraHours: number?): number
	local hours = math.clamp((now - since) / 3600, 0, Shelf.config.Shelf.capHours + (extraHours or 0))
	return math.floor(rate * hours)
end

return Shelf
