-- The launch delivery: throw yourself off the vehicle, hugging the parcel, and land on the drop-off (Config.Slam). The
-- flight is worked out here so the client's aim marker, the client's flight and the server's check all agree. Pure logic.

local Slam = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Slam.config = if script then require(script.Parent.Config).Slam else nil :: any

-- The rider's velocity as they leave a vehicle moving at `v`.
function Slam.velocity(v: Vector3): Vector3
	local S = Slam.config
	return Vector3.new(v.X * S.push, S.up + math.clamp(v.Y, 0, 30), v.Z * S.push)
end

-- Where that flight comes down to height `floorY`, and after how long.
function Slam.land(from: Vector3, velocity: Vector3, floorY: number): (Vector3, number)
	local g = Slam.config.gravity
	local drop = math.max(0, from.Y - floorY)
	local t = (velocity.Y + math.sqrt(velocity.Y ^ 2 + 2 * g * drop)) / g
	return Vector3.new(from.X + velocity.X * t, floorY, from.Z + velocity.Z * t), t
end

-- Could they have got from `from` to `to` in `t` seconds, steering all the way? (The landing is the client's word.)
function Slam.possible(from: Vector3, to: Vector3, velocity: Vector3, t: number): boolean
	local S = Slam.config
	local flat = Vector3.new(velocity.X, 0, velocity.Z).Magnitude
	local moved = Vector3.new(to.X - from.X, 0, to.Z - from.Z).Magnitude
	return t > 0.1 and t < S.maxTime + 1 and moved <= flat * t + 0.5 * S.steer * t * t + 15
end

-- What a landing `off` studs from the centre earns: the extra share of the pay and its name; nil outside the rings.
-- `flown` studs through the air add a little: a long brave one beats a hop.
function Slam.score(off: number, flown: number): (number?, string?)
	local S = Slam.config
	for _, ring in S.rings do
		if off <= ring.radius then
			return ring.pay + math.min(flown / S.farAt, 1) * S.farPay, ring.name
		end
	end
	return nil, nil
end

return Slam
