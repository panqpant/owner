-- Run with: lune run tests/offers.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local function load(path)
	return luau.load(fs.readFile(path), { environment = env })()
end
local Config = load("src/shared/Config.luau")
local Offers = require("../src/shared/Offers")
Offers.config = Config
Offers.sizes = load("src/shared/ParcelSpecs.luau")
local V = roblox.Vector3.new

-- every configured parcel has a size and vice versa
for id in Config.Parcels do
	assert(Offers.sizes[id], id .. " has no size (run art/parcel_specs.py)")
end
for id in Offers.sizes do
	assert(Config.Parcels[id], id .. " has no stats in Config.Parcels")
end

-- fitting turns parcels round
assert(Offers.fits(V(2, 1, 1), V(1, 1, 2)), "rotated fit")
assert(not Offers.fits(V(3, 1, 1), V(2, 2, 2)), "too long")

-- the boxes from VehicleSpecs: what each vehicle can carry
local scooter, cargo, van = V(2.24, 1.62, 2.04), V(2.48, 1.4, 2.28), V(5.7, 2.5, 7.2)
local function has(list, id)
	return table.find(list, id) ~= nil
end
local starter = Offers.eligible(1, scooter, 6)
assert(has(starter, "Pillow") and has(starter, "Post") and has(starter, "Teddy"), "level 1 basics fit a scooter")
assert(not has(starter, "TV"), "TV is locked at level 1")
local maxScooter = Offers.eligible(99, scooter, 6)
assert(not has(maxScooter, "Piano") and not has(maxScooter, "Sofa"), "furniture needs a van")
assert(has(Offers.eligible(99, van, 6), "Piano"), "the van takes the piano")
assert(has(Offers.eligible(99, van, 6), "Fridge"), "the fridge goes in lying down")
assert(has(Offers.eligible(99, cargo, 6), "FishTank"), "the cargo bike takes the fish tank")
assert(not has(Offers.eligible(99, van, 6), "Present"), "presents only in December")
assert(has(Offers.eligible(99, van, 12), "Present"), "presents in December")
assert(#Offers.eligible(1, scooter, 6) >= 3, "a new player always has at least 3 to choose from")

-- rolls: common ones only when the rare dice miss
local always = function()
	return 0
end
assert(Offers.roll({ "AlienEgg", "Pillow" }, always) == "AlienEgg", "rare hits on a low roll")
local never = function()
	return 0.99
end
assert(Offers.roll({ "AlienEgg", "Pillow" }, never) == "Pillow", "rare misses on a high roll")

-- pay scales with distance, clamped
assert(Offers.pay("TV", 500) == 300, "typical distance pays face value")
assert(Offers.pay("TV", 100) == 180, "short runs pay at least 60%")
assert(Offers.pay("TV", 5000) == 600, "long runs pay at most double")
print("offers ok")
