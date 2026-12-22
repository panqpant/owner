-- One place that turns (Feel preset, vehicle, upgrade levels) into the numbers the game uses. The client
-- drives with `tune`; the server uses `protect`, `crashResist` and `hold` for damage and crashes.

local Handling = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Handling.config = if script then require(script.Parent.Config) else nil :: any

export type Upgrades = {
	engine: number?,
	tyres: number?,
	suspension: number?,
	brakes: number?,
	padding: number?,
	cargo: number?,
}

local function level(upgrades: Upgrades?, key: string): number
	local Config = Handling.config
	local l = upgrades and (upgrades :: any)[key] or 0
	return math.clamp(l, 0, Config.UpgradeMaxLevel)
end

-- The driving numbers for the client's raycast scooter code.
function Handling.tune(presetIndex: number, vehicle: string, upgrades: Upgrades?)
	local Config = Handling.config
	local base = Config.Presets[presetIndex] or Config.Presets[Config.DefaultPreset]
	local v = Config.Vehicles[vehicle] or Config.Vehicles.Scooter
	local U = Config.Upgrades
	local engine, susp, brakes = level(upgrades, "engine"), level(upgrades, "suspension"), level(upgrades, "brakes")
	return {
		name = base.name,
		maxSpeed = base.maxSpeed * v.speed * (1 + U.engine.speed * engine),
		accel = base.accel * v.accel * (1 + U.engine.accel * engine),
		brake = base.brake * v.brake * (1 + U.brakes.brake * brakes),
		reverseSpeed = base.reverseSpeed,
		turnRate = base.turnRate * v.turn,
		grip = base.grip * v.grip * (1 + U.tyres.grip * level(upgrades, "tyres")),
		upright = base.upright * v.upright * (1 + U.suspension.upright * susp),
		uprightLimit = base.uprightLimit,
		stiffness = base.stiffness,
		damping = base.damping * (1 + U.suspension.damping * susp),
	}
end

-- An aircraft's flying numbers (Config.Flight) with its engine levels; nil for anything that doesn't fly.
function Handling.flight(vehicle: string, upgrades: Upgrades?): any?
	local f = Handling.config.Flight[vehicle]
	if not f then
		return nil
	end
	local U, engine, out = Handling.config.Upgrades.engine, level(upgrades, "engine"), table.clone(f)
	for _, key in { "speed", "max", "cruise" } do
		out[key] = f[key] and f[key] * (1 + U.speed * engine)
	end
	out.accel = f.accel * (1 + U.accel * engine)
	return out
end

-- The fastest this vehicle can ever go (fastest Feel, its upgrades and a boost), for the anti-cheat.
-- A vehicle with no handling yet, or an aircraft, uses its class ceiling (`class` from Career: ground, water or air).
function Handling.topSpeed(vehicle: string, upgrades: Upgrades?, class: string?): number
	local Config = Handling.config
	local boost = Config.Products.RocketBoost.speed
	if Config.Vehicles[vehicle] and class ~= "air" then -- aircraft fly faster than their taxi numbers (Config.Flight)
		return Handling.tune(1, vehicle, upgrades).maxSpeed * boost
	end
	return (Config.ClassTopSpeed[class or "ground"] or Config.ClassTopSpeed.ground) * boost
end

-- Share of parcel damage that gets through (vehicle protection and padding stack, never below 20%).
function Handling.damageTaken(vehicle: string, upgrades: Upgrades?): number
	local Config = Handling.config
	local v = Config.Vehicles[vehicle] or Config.Vehicles.Scooter
	return math.max(0.2, (1 - v.protect) * (1 - Config.Upgrades.padding.protect * level(upgrades, "padding")))
end

function Handling.crashThreshold(vehicle: string): number
	local Config = Handling.config
	local v = Config.Vehicles[vehicle] or Config.Vehicles.Scooter
	return Config.CrashDeltaV * v.crashResist
end

-- Multiplier on how firmly the cargo box holds the parcel.
function Handling.hold(upgrades: Upgrades?): number
	local Config = Handling.config
	return 1 + Config.Upgrades.cargo.hold * level(upgrades, "cargo")
end

-- `scale`: dearer vehicles cost more to upgrade (Shop: their tier's pay).
function Handling.upgradeCost(key: string, currentLevel: number, scale: number?): number?
	local Config = Handling.config
	if currentLevel >= Config.UpgradeMaxLevel then
		return nil
	end
	return math.floor(Config.Upgrades[key].cost * (currentLevel + 1) ^ 2 * (scale or 1) + 0.5)
end

return Handling
