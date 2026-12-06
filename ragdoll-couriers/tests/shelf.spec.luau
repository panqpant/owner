-- Run with: lune run tests/shelf.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Shelf = require("../src/shared/Shelf")
Shelf.config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local S = Shelf.config.Shelf

assert(Shelf.slots(1) == S.baseSlots, "level 1 gets the base slots")
assert(Shelf.slots(1000) == S.maxSlots, "slots are capped")

local rarity = { [1] = "Common", [2] = "Mythic", [3] = "Rare", [4] = "Common", [5] = "Epic", [6] = "Rare" }
local function rarityOf(id)
	return rarity[id]
end
local collection = {}
for id in rarity do
	collection[tostring(id)] = { n = 1, best = 90 }
end
local shown = Shelf.best(collection, 1, rarityOf)
assert(#shown == S.baseSlots, "fills only the open slots")
assert(shown[1] == 2 and shown[2] == 5, "rarest first")
assert(shown[3] == 6, "ties go to the newest id")
assert(#Shelf.best({}, 50, rarityOf) == 0, "empty dex, empty shelf")

local rate = Shelf.rate(shown, rarityOf)
assert(rate == S.perHour.Mythic + S.perHour.Epic + S.perHour.Rare, "rate adds up")
assert(Shelf.earned(rate, 0, 3600) == rate, "one hour")
assert(Shelf.earned(rate, 0, 3600 * 1000) == math.floor(rate * S.capHours), "capped")
assert(Shelf.earned(rate, 100, 50) == 0, "clock went backwards: nothing")
print("shelf: ok")
