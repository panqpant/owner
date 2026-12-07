-- Brings every rider and vehicle to life, for every player on this screen (so everyone sees everyone):
--   * the rider leans into turns, crouches forward with speed and bobs over bumps (head stays level)
--   * wheels spin with the ground speed, and the front wheel steers with the turn
-- All visual, client-side: joint C0 offsets and wheel Transforms, worked out from each vehicle's own
-- motion, so nothing extra goes over the network.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local LEAN_MAX = math.rad(22) -- into a turn
local CROUCH_MAX = math.rad(14) -- forward, at top speed
local STEER_MAX = math.rad(28) -- front wheel
local TOP_SPEED = 60 -- studs/s: roughly the Scooter's top speed, for the crouch

type Rider = { lean: number, crouch: number, bob: number, lastVY: number, joints: { [Motor6D]: CFrame } }
local riders: { [Model]: Rider } = {}
local spins: { [Motor6D]: number } = {}
local rates: { [Motor6D]: number } = {} -- Turn_ motors: current speed (rad/s)

local function joint(character: Model, partName: string, jointName: string): Motor6D?
	local part = character:FindFirstChild(partName)
	local j = part and part:FindFirstChild(jointName)
	return if j and j:IsA("Motor6D") then j else nil
end

-- The rider's lean joint (whole body), waist (crouch) and neck (keeps the head level). R15 or R6.
local function rig(character: Model): (Motor6D?, Motor6D?, Motor6D?)
	local root = joint(character, "LowerTorso", "Root") or joint(character, "HumanoidRootPart", "RootJoint")
	local waist = joint(character, "UpperTorso", "Waist")
	local neck = joint(character, "Head", "Neck") or joint(character, "Torso", "Neck")
	return root, waist, neck
end

local function setOffset(r: Rider, motor: Motor6D?, offset: CFrame)
	if not motor then
		return
	end
	if not r.joints[motor] then
		r.joints[motor] = motor.C0 -- its own pose, put back when they get off
	end
	-- the offset is in the parent part's own axes (x right, y up, z back), turning about the joint:
	-- the same on R6 and R15, whose joint frames point different ways
	local original = r.joints[motor]
	local at = CFrame.new(original.Position)
	motor.C0 = at * offset * at:Inverse() * original
end

local function release(character: Model)
	local r = riders[character]
	if r then
		for motor, c0 in r.joints do
			if motor.Parent then
				motor.C0 = c0
			end
		end
		riders[character] = nil
	end
end

local function ease(current: number, target: number, rate: number, dt: number): number
	return current + (target - current) * math.min(1, dt * rate)
end

RunService.RenderStepped:Connect(function(dt)
	local folder = workspace:FindFirstChild("Vehicles")
	local active: { [Model]: boolean } = {}
	for _, vehicle in if folder then folder:GetChildren() else {} do
		local body = vehicle:FindFirstChild("Body") :: BasePart?
		if not body then
			continue
		end
		local cf = body.CFrame
		local v = body.AssemblyLinearVelocity
		local forward = v:Dot(cf.LookVector)
		local yawRate = body.AssemblyAngularVelocity:Dot(cf.UpVector)
		local steer = math.clamp(yawRate * 0.35 * math.sign(forward), -1, 1) -- positive: turning left

		-- wheels: spin with the ground speed; the front one also turns with the steering
		-- rotors, fans and props (Turn_ motors, spun about their X axis): wind up while someone's aboard, then run down
		local aboard = (vehicle:FindFirstChild("Seat") :: Seat?)
			and (vehicle:FindFirstChild("Seat") :: Seat).Occupant ~= nil
		for _, motor in body:GetChildren() do
			if motor:IsA("Motor6D") and string.sub(motor.Name, 1, 5) == "Turn_" then
				local rate = (rates[motor] or 0)
				rate += ((if aboard then motor:GetAttribute("Rate") or 20 else 0) - rate) * math.min(1, dt * 0.8)
				rates[motor] = rate
				local angle = ((spins[motor] or 0) + rate * dt) % (2 * math.pi)
				spins[motor] = angle
				motor.Transform = CFrame.Angles(angle, 0, 0)
			end
		end

		for _, motor in body:GetChildren() do
			if motor:IsA("Motor6D") and motor.Part1 and string.sub(motor.Name, 1, 5) == "Spin_" then
				local radius = math.max(0.3, (motor.Part1 :: BasePart).Size.Y / 2)
				local angle = ((spins[motor] or 0) - forward * dt / radius) % (2 * math.pi)
				spins[motor] = angle
				local yaw = if string.find(motor.Name, "Front") then steer * STEER_MAX else 0
				motor.Transform = CFrame.Angles(0, yaw, 0) * CFrame.Angles(angle, 0, 0) -- axles are their X axis
			end
		end

		-- the rider
		local seat = vehicle:FindFirstChild("Seat") :: Seat?
		local humanoid = seat and seat.Occupant
		local character = humanoid and humanoid.Parent :: Model?
		if not character or humanoid.Health <= 0 then
			continue
		end
		active[character] = true
		local r = riders[character]
		if not r then
			r = { lean = 0, crouch = 0, bob = 0, lastVY = v.Y, joints = {} }
			riders[character] = r
		end
		local speedFrac = math.clamp(math.abs(forward) / TOP_SPEED, 0, 1)
		r.lean = ease(r.lean, steer * LEAN_MAX * (0.35 + 0.65 * speedFrac), 8, dt)
		r.crouch = ease(r.crouch, CROUCH_MAX * speedFrac, 4, dt)
		-- a bump (the vehicle's vertical speed changes fast) pushes the rider down, then they spring back
		local jolt = math.clamp((v.Y - r.lastVY) / math.max(dt, 1 / 240) / 400, -1, 1)
		r.lastVY = v.Y
		r.bob = ease(r.bob - jolt * 0.25, 0, 10, dt)
		local root, waist, neck = rig(character)
		setOffset(r, root, CFrame.new(0, r.bob, 0) * CFrame.Angles(0, 0, r.lean))
		setOffset(r, waist, CFrame.Angles(-r.crouch, 0, 0))
		setOffset(r, neck, CFrame.Angles(r.crouch * 0.8, 0, -r.lean * 0.5)) -- eyes on the road
	end
	for character in riders do
		if not active[character] then
			release(character) -- got off, crashed (ragdoll) or left
		end
	end
	for motor in spins do
		if not motor.Parent then
			spins[motor] = nil
		end
	end
end)

Players.PlayerRemoving:Connect(function(player)
	if player.Character then
		release(player.Character)
	end
end)
