-- Getting over the lip between a road and the ground beside it. Measured along every road: about one spot in four
-- drops or rises 2-6 studs as a sheer face, and a vehicle's body only clears about 2, so it drove into a wall.
-- Roads, terrain and set pieces only: buildings, cars and scenery still stop you.

local Climb = {}

Climb.maxStep = 6.5 -- studs; anything taller is a wall
local MIN_STEP = 0.8 -- the suspension deals with less
local SHEER = 0.6 -- a lip rises this much within 1.2 studs; the steepest road rises 0.2

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.RespectCanCollide = true

local lastHop, stillSince = 0, nil :: number?
local listedAt = -math.huge

local function groundList()
	local list: { Instance } = { workspace.Terrain }
	local world = workspace:FindFirstChild("World")
	for _, name in { "Roads", "Plazas", "Landmarks", "Sites", "Jetties" } do
		local folder = world and world:FindFirstChild(name)
		if folder then
			table.insert(list, folder)
		end
	end
	params.FilterDescendantsInstances = list
end

-- The velocity that takes the vehicle over a lip in the way of `push` (1 forward, -1 back), or nil to drive as usual.
function Climb.step(body: BasePart, push: number, rideHeight: number): Vector3?
	if math.abs(push) < 0.05 or body.CFrame.UpVector.Y < 0.5 then
		stillSince = nil
		return nil
	end
	local now = os.clock()
	if now - listedAt > 5 then -- the folders arrive with streaming
		listedAt = now
		groundList()
	end
	local dir = body.CFrame.LookVector * Vector3.new(1, 0, 1) * math.sign(push)
	dir = dir.Unit
	local v = body.AssemblyLinearVelocity
	local speed = math.max(0, v:Dot(dir))
	local feet = body.Position.Y - rideHeight
	local reach = math.min(body.Size.Z / 2 + 1 + speed * 0.12, body.Size.Z / 2 + 7)

	local function groundAt(d: number): number?
		local at = body.Position + dir * d
		local hit = workspace:Raycast(
			Vector3.new(at.X, feet + Climb.maxStep + 0.5, at.Z),
			-Vector3.yAxis * (Climb.maxStep + 6),
			params
		)
		return hit and hit.Position.Y
	end

	-- the first place ahead that's higher than a slope would be, and what's just past it
	-- (coming down into one, a long truck's nose is well below its middle: measure from the lower of the two)
	local nose = body.Position + body.CFrame.LookVector * math.sign(push) * body.Size.Z / 2
	local base = math.min(feet, groundAt(body.Size.Z / 2 - 0.5) or feet)
	local top: number?, at = nil, 0
	-- only from a sudden rise on: without that a long vehicle took every hill for a kerb and hopped its way up
	local sheer, behind = false, table.create(3, groundAt(0))
	for d = 0.4, reach, 0.4 do -- a guard rail is half a stud thick
		local y = groundAt(d)
		sheer = sheer or (y ~= nil and behind[1] ~= nil and y - behind[1] > SHEER)
		behind[1], behind[2], behind[3] = behind[2], behind[3], y
		if sheer and y and y - base > MIN_STEP + math.max(0, d - body.Size.Z / 2) * 0.5 and (not top or y > top) then
			top, at = y, if top then at else d
		end
	end
	if top then
		local tall = workspace:Raycast(
			Vector3.new(body.Position.X, feet + Climb.maxStep + 0.3, body.Position.Z),
			dir * (reach + 1),
			params
		)
		local beyond = groundAt(at + 3.5)
		local rise = top + rideHeight * 0.8 - math.min(body.Position.Y, nose.Y)
		-- not a wall, not a hillside that just keeps going up, and not a bridge's rail (a drop behind it)
		if not tall and beyond and beyond > feet - 4 and beyond < top + 2 and rise > 0 then
			local gap = math.max(0, at - body.Size.Z / 2)
			local up = math.clamp(rise / math.max(gap / math.max(speed, 10), 0.08), 10, 32)
			local forward = if gap < 0.8 and rise > 0.6 then math.min(speed, 6) else math.max(speed, 14)
			return dir * forward + Vector3.yAxis * up
		end
	end

	-- Hung up on its belly with the wheels in the air, going nowhere: a hop clears it.
	if v.Magnitude > 2.5 then
		stillSince = nil
		return nil
	end
	stillSince = stillSince or now
	if now - (stillSince :: number) > 0.5 and now - lastHop > 1 then
		lastHop, stillSince = now, nil
		if not workspace:Raycast(body.Position + Vector3.yAxis * 3, dir * (body.Size.Z / 2 + 3), params) then
			return dir * 14 + Vector3.yAxis * 22
		end
	end
	return nil
end

return Climb
