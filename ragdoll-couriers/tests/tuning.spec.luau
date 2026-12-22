-- Run with: lune run tests/tuning.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local Config = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })()
local Tuning = require("../src/shared/Tuning")
Tuning.config = Config
local Profile = require("../src/server/Services/Profile")

local p = Profile.reconcile({ vehicles = { Scooter = true } }, Profile.default())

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

-- shared extras: bought once, free on every vehicle after, chosen per vehicle; "" takes it off for free
p.coins = 0
ok, cost, why = Tuning.apply(p, "Scooter", { extra = "glow", option = "Pink" })
assert(not ok and why == "Need 2500", "broke glow: " .. tostring(why))
p.coins = 2500
ok, cost = Tuning.apply(p, "Scooter", { extra = "glow", option = "Pink" })
assert(ok and cost == 2500 and p.owned["x:glow:Pink"], "glow bought")
assert(Tuning.look(p, "Scooter").glow == "Pink", "scooter glows")
assert(Tuning.look(p, "EBike").glow == "", "only on the vehicle it was put on")
p.coins = 0
ok, cost = Tuning.apply(p, "EBike", { extra = "glow", option = "Pink" })
assert(ok and cost == 0 and Tuning.look(p, "EBike").glow == "Pink", "owned glow is free on another vehicle")
ok, cost = Tuning.apply(p, "EBike", { extra = "glow", option = "" })
assert(ok and cost == 0 and Tuning.look(p, "EBike").glow == "", "taking it off is free")
assert(not Tuning.apply(p, "EBike", { extra = "glow", option = "Plaid" }), "no such option")
assert(not Tuning.apply(p, "EBike", { extra = "bubbles", option = "" }), "no such extra")
assert(not Tuning.apply(p, "EBike", { extra = "glow", option = 5 }), "option must be a string")
-- every extra has a free "" option first, unique keys, and its colours are hex (or rainbow)
for _, e in Config.Tuning.extras do
	assert(e.options[1].key == "" and e.options[1].cost == 0, e.key .. " starts with a free none")
	local keys = {}
	for _, o in e.options do
		assert(not keys[o.key], e.key .. " duplicate " .. o.key)
		keys[o.key] = true
		assert(o.hex == nil or o.hex == "rainbow" or (#o.hex == 6 and tonumber(o.hex, 16)), e.key .. " hex " .. o.key)
		if e.key == "skin" and o.key ~= "" then
			assert(type(o.material) == "string", "skin " .. o.key .. " has a material")
		elseif e.key == "horn" then
			assert(type(o.sound) == "number" and o.sound > 0, "horn " .. o.key .. " has a sound")
		elseif e.key == "tint" or e.key == "lights" then
			assert(o.key == "" or o.hex, e.key .. " " .. o.key .. " has a colour")
		end
	end
end
-- the new extras are in every look, "" until chosen
local fresh = Tuning.look(p, "Van")
for _, k in { "tint", "lights", "skin", "horn", "plate" } do
	assert(fresh[k] == "", k .. " starts empty")
end

-- plates: tidied to capitals, letters, numbers and single spaces, up to plateLength
assert(Tuning.cleanPlate("  ab  12 ") == "AB 12", "tidied")
assert(Tuning.cleanPlate("RAGDOLL1") == "RAGDOLL1", "8 is fine")
assert(Tuning.cleanPlate("RAGDOLL12") == nil, "9 is too long")
assert(Tuning.cleanPlate("HI!") == nil, "no symbols")
assert(Tuning.cleanPlate("   ") == nil, "not blank")
assert(Tuning.cleanPlate(5 :: any) == nil, "only text")
assert(Tuning.defaultPlate("Pan_Q-Pant99") == "PANQPANT", "default is the username, tidied")
p.coins = 0
ok, cost, why = Tuning.apply(p, "Scooter", { plate = "COURIER" })
assert(not ok and why == "Need 1000", "plate costs: " .. tostring(why))
p.coins = 1000
ok, cost = Tuning.apply(p, "Scooter", { plate = "courier" })
assert(ok and cost == 1000 and Tuning.look(p, "Scooter").plate == "COURIER", "plate bought")
ok, cost = Tuning.apply(p, "Scooter", { plate = "COURIER" })
assert(ok and cost == 0, "the same text again is free")
assert(not Tuning.apply(p, "Scooter", { plate = "NO WAY JOSE" }), "too long refused")
ok, cost = Tuning.apply(p, "Scooter", { plate = "" })
assert(ok and cost == 0 and Tuning.look(p, "Scooter").plate == "", "back to the username, free")

print("tuning: all passed")
