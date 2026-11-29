-- Run with: lune run tests/items.spec.luau
-- Checks the game's item list matches the renderer's (art/items/spec.py wrote the fixture).
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local Items = require("../src/shared/Items")
Items.spec = require("../src/shared/ItemSpec")

local sample = serde.decode("json", fs.readFile("tests/fixtures/items_sample.json"))
local all = Items.all()
assert(#all == sample.count, `item count: game {#all}, renderer {sample.count}`)
for _, want in sample.items do
	local got = all[want.id]
	assert(got.name == want.name, `item {want.id}: game "{got.name}", renderer "{want.name}"`)
	assert(
		got.base.id == want.base and got.finish.id == want.finish and got.colour.id == want.colour,
		`item {want.id} parts`
	)
	assert(got.rarity == want.rarity, `item {want.id} rarity: game {got.rarity}, renderer {want.rarity}`)
end

-- names are unique, so the Dex never shows two identical entries
local seen = {}
for _, it in all do
	assert(not seen[it.name], "duplicate name " .. it.name)
	seen[it.name] = true
end

-- lookups and pay
local gold = Items.find("TV", "Golden", "Classic")
assert(gold and gold.name == "Golden TV" and gold.rarity == "Legendary" and gold.pay == 300 * 12, "golden TV")
assert(Items.find("DragonEgg", "Plain", "Classic").rarity == "Rare", "a plain dragon egg is already rare")
assert(Items.find("DragonEgg", "Golden", "Classic").rarity == "Mythic", "legendary objects push golden to mythic")
assert(Items.blockedBy(Items.find("Penguin", "Plain", "Classic"), "CargoBike") == "Cold", "penguins need the van")
assert(Items.find("Teddy", "Plain", "Pink").name == "Pink Teddy", "pink teddy")

-- vehicle gating
assert(Items.blockedBy(Items.find("Teddy", "Plain", "Classic"), "Scooter") == nil, "scooter takes a teddy")
assert(Items.blockedBy(gold, "Scooter") == "Precious", "precious needs a van or rocket")
assert(Items.blockedBy(gold, "RocketScooter") == nil, "rocket takes precious")
assert(Items.blockedBy(Items.find("Piano", "Plain", "Classic"), "CargoBike") == "Bulky", "piano needs the van")
assert(Items.blockedBy(Items.find("Chicken", "Plain", "Classic"), "CargoBike") == nil, "cargo bike takes live animals")
assert(Items.blockedBy(Items.find("Chicken", "Golden", "Classic"), "CargoBike") == "Precious", "but not golden ones")
assert(Items.blockedBy(Items.find("Chicken", "Golden", "Classic"), "Van") == nil, "the van takes anything")
print(`items ok: {#all}`)
