-- The garage and upgrade rules: what a player may buy or switch to. The server enforces these;
-- the client uses them to grey out buttons. Pure logic.

local Shop = {}

-- Lune tests set these themselves (there's no `script` outside Roblox).
Shop.config = if script then require(script.Parent.Config) else nil :: any
Shop.handling = if script then require(script.Parent.Handling) else nil :: any

-- ok, and why not
function Shop.canBuyVehicle(profile: any, name: string): (boolean, string?)
	local v = Shop.config.Vehicles[name]
	if not v then
		return false, "No such vehicle"
	elseif profile.vehicles[name] then
		return false, "Owned"
	elseif profile.level < v.level then
		return false, "Level " .. v.level
	elseif profile.coins < v.price then
		return false, "Need " .. v.price
	end
	return true, nil
end

function Shop.canEquip(profile: any, name: string, onJob: boolean): (boolean, string?)
	if not profile.vehicles[name] then
		return false, "Not owned"
	elseif profile.equipped == name then
		return false, "Riding it"
	elseif onJob then
		return false, "Finish your job first"
	end
	return true, nil
end

-- ok, the cost of the next level (nil when maxed), and why not
function Shop.canBuyUpgrade(profile: any, key: string): (boolean, number?, string?)
	if not Shop.config.Upgrades[key] then
		return false, nil, "No such upgrade"
	end
	local cost = Shop.handling.upgradeCost(key, profile.upgrades[key] or 0)
	if not cost then
		return false, nil, "Maxed"
	elseif profile.coins < cost then
		return false, cost, "Need " .. cost
	end
	return true, cost, nil
end

-- Promotions (Config.Promotion): ok, the cost of the next star (nil at max), and why not.
function Shop.promotionCost(rank: number): number?
	local P = Shop.config.Promotion
	if rank >= P.max then
		return nil
	end
	return math.floor(P.base * P.growth ^ rank / 1000 + 0.5) * 1000
end

function Shop.canPromote(profile: any): (boolean, number?, string?)
	local P = Shop.config.Promotion
	local cost = Shop.promotionCost(profile.rank or 0)
	if not cost then
		return false, nil, "Top rank"
	elseif profile.level < P.minLevel then
		return false, cost, "Level " .. P.minLevel
	elseif profile.coins < cost then
		return false, cost, "Need " .. cost
	end
	return true, cost, nil
end

return Shop
