-- The garage and upgrade rules: what a player may buy or switch to. The server enforces these;
-- the client uses them to grey out buttons. Pure logic.

local Shop = {}

-- Lune tests set these themselves (there's no `script` outside Roblox).
Shop.config = if script then require(script.Parent.Config) else nil :: any
Shop.handling = if script then require(script.Parent.Handling) else nil :: any
local Career = if script then require(script.Parent.Career) else require("./Career")
local Company = if script then require(script.Parent.Company) else require("./Company")

-- ok, and why not
function Shop.canBuyVehicle(profile: any, name: string): (boolean, string?)
	local v = Career.of[name]
	if not v then
		return false, "No such vehicle"
	elseif profile.vehicles[name] then
		return false, "Owned"
	elseif profile.tier < v.tier then
		return false, Career.Tiers[v.tier].name .. " licence first"
	elseif profile.level < v.level then
		return false, "Level " .. v.level
	elseif profile.coins < v.price then
		return false, "Need " .. v.price
	end
	return true, nil
end

-- The next career licence: ok, its tier (nil at the top), and why not. It opens the tier and comes with its first vehicle.
function Shop.canBuyLicence(profile: any): (boolean, number?, string?)
	local t = profile.tier + 1
	local tier = Career.Tiers[t]
	if not tier then
		return false, nil, "Top of the career"
	elseif profile.level < tier.level then
		return false, t, "Level " .. tier.level
	elseif profile.coins < Company.licencePrice(profile, t) then
		return false, t, "Need " .. Company.licencePrice(profile, t)
	end
	return true, t, nil
end

-- `day`: os.time() // 86400, for the loaner of the day (Career.loaner)
function Shop.canEquip(profile: any, name: string, onJob: boolean, day: number?): (boolean, string?)
	if not profile.vehicles[name] and not (day and Career.loaner(day) == name) then
		return false, "Not owned"
	elseif profile.equipped == name then
		return false, "Riding it"
	elseif onJob then
		return false, "Finish your job first"
	end
	return true, nil
end

-- This vehicle's upgrade levels, and which upgrades it has.
function Shop.upgradesOf(profile: any, vehicle: string): { [string]: number }
	return profile.upgrades[vehicle] or {}
end
function Shop.upgradesFor(vehicle: string): { string }
	return Shop.config.UpgradesFor[Career.of[vehicle].class]
end

-- ok, the cost of the next level (nil when maxed), and why not
function Shop.canBuyUpgrade(profile: any, vehicle: string, key: string): (boolean, number?, string?)
	if not Career.of[vehicle] or not table.find(Shop.upgradesFor(vehicle), key) then
		return false, nil, "No such upgrade"
	end
	local scale = Career.Tiers[Career.of[vehicle].tier].payMult
	local cost = Shop.handling.upgradeCost(key, Shop.upgradesOf(profile, vehicle)[key] or 0, scale)
	if not cost then
		return false, nil, "Maxed"
	elseif not profile.vehicles[vehicle] then
		return false, cost, "Not yours yet"
	elseif profile.coins < cost then
		return false, cost, "Need " .. cost
	end
	return true, cost, nil
end

return Shop
