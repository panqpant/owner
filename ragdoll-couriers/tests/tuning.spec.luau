-- Run with: lune run tests/tuning.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local Tuning = require("../src/shared/Tuning")
Tuning.config = Config
local Profile = require("../src/server/Services/Profile")

local p = Profile.reconcile({}, Profile.default())

-- an old save's one paint shows on the body until the vehicle is tuned
p.paint = "e8443a"
local look = Tuning.look(p, "Scooter")
assert(look.primary == "e8443a" and look.trim == "" and look.box == "" and look.finish == "Gloss", "old paint carries over")

-- colours: level gate, season paints once earned, factory always
assert(Tuning.colourOpen(p, ""), "factory colour always open")
assert(Tuning.colourOpen(p, "3a7bf0"), "level 1 colour")
local ok, why = Tuning.colourOpen(p, "d4a017")
assert(not ok and why == "Level 12", "Gold needs level 12: " .. tostring(why))
assert(not Tuning.colourOpen(p, "123456"), "made-up colour")
assert(not Tuning.colourOpen(p, "9fd8f0"), "season paint not earned")
table.insert(p.seasonPaints, "9fd8f0")
assert(Tuning.colourOpen(p, "9fd8f0"), "season paint earned")

-- colour changes: per vehicle, owned vehicles only, real zones only
local cost
ok, cost = Tuning.apply(p, "Scooter", { zone = "trim", hex = "3a7bf0" })
assert(ok and cost == 0 and Tuning.look(p, "Scooter").trim == "3a7bf0", "trim set, free")
assert(Tuning.look(p, "EBike").trim == "", "other vehicles untouched")
assert(not Tuning.apply(p, "EBike", { zone = "trim", hex = "3a7bf0" }), "not owned")
assert(not Tuning.apply(p, "Scooter", { zone = "wheels", hex = "3a7bf0" }), "no such zone")
assert(not Tuning.apply(p, "Scooter", { zone = "primary", hex = "d4a017" }), "locked colour")
assert(not Tuning.apply(p, "Scooter", "primary"), "junk from the client")

-- finishes: Gloss free, others bought once (then free on every vehicle)
ok, cost = Tuning.apply(p, "Scooter", { finish = "Gloss" })
assert(ok and cost == 0, "gloss is free")
ok, cost, why = Tuning.apply(p, "Scooter", { finish = "Matte" })
assert(not ok and why == "Need 1000", "broke: " .. tostring(why))
assert(Tuning.look(p, "Scooter").finish == "Gloss", "refused change leaves the look alone")
p.coins = 1000
ok, cost = Tuning.apply(p, "Scooter", { finish = "Matte" })
assert(ok and cost == 1000 and p.owned["finish:Matte"], "matte bought")
p.coins = 0 -- the caller takes the coins
p.vehicles.EBike = true
ok, cost = Tuning.apply(p, "EBike", { finish = "Matte" })
assert(ok and cost == 0 and Tuning.look(p, "EBike").finish == "Matte", "owned finish is free on another vehicle")
assert(not Tuning.apply(p, "EBike", { finish = "Glitter" }), "no such finish")

-- every finish names a real material, and costs climb
local last = -1
for _, f in Config.Tuning.finishes do
	assert(roblox.Enum.Material[f.material], "material " .. f.material)
	assert(f.cost > last, "finish costs climb: " .. f.key)
	last = f.cost
end
-- every paint colour is a valid, unique hex
local seen = {}
for _, c in Config.Paints do
	assert(c.hex == "" or #c.hex == 6, "hex " .. c.name)
	assert(not seen[c.hex], "duplicate colour " .. c.name)
	seen[c.hex] = true
end

print("tuning: all passed")
