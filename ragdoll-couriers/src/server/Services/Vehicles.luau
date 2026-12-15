-- Builds a player's vehicle from its spec (src/shared/VehicleSpecs, measured from the Blender model).
-- Physics is one low slab (Body) the client drives with raycast suspension; the imported model is welded
-- on for looks, wheels on Motor6Ds so the client can spin them. Without the imported model, blocks stand in.
-- The client reads the vehicle's name, ride height and upgrade levels from Body's attributes.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Specs = require(Shared.VehicleSpecs)
local Tuning = require(Shared.Tuning)
local World = require(script.Parent.World)
local part, vehiclesFolder = World.part, World.vehiclesFolder

local function weld(a: BasePart, b: BasePart)
	local w = Instance.new("WeldConstraint")
	w.Part0, w.Part1 = a, b
	w.Parent = a
end

-- Paint colour per vehicle for the stand-in blocks and the imported Paint parts.
local PAINT = {
	Moped = "ff7b5c",
	StuntBike = "a6e34a",
	BoxVan = "3a7bf0",
	PickupTruck = "1fb5a8",
	DeliveryTruck = "e8443a",
	Semi = "8b5cf6",
	Snowmobile = "e83e8c",
	MonsterTruck = "a6e34a",
	Scooter = "e8443a",
	EBike = "3a7bf0",
	CargoBike = "43b85c",
	Van = "ff9a2e",
	RocketScooter = "8b5cf6",
	-- (these four fell back to the Scooter's red until the tuning garage: the Blender factory colours)
	CargoBoat = "23306b",
	Hovercraft = "f4f4f8", -- the white hull is its paint; the orange bow and stripe are trim
	CargoHeli = "ffd23f",
	CargoPlane = "6ec6ff",
}
-- The trim and box zones' factory tints: the Blender colours of those faces, which are exported white so a
-- tint shows true (it multiplies). From art/assets/vehicles.py (cream fff1d6, white f4f4f8).
local ZONES: { [string]: { trim: string?, box: string? } } = {
	StuntBike = { box = "1fb5a8" },
	Scooter = { trim = "fff1d6", box = "ffd23f" },
	EBike = { box = "ff9a2e" },
	CargoBike = { trim = "fff1d6" },
	Van = { trim = "fff1d6" },
	BoxVan = { trim = "fff1d6" },
	DeliveryTruck = { trim = "fff1d6", box = "f4f4f8" },
	Semi = { box = "f4f4f8" },
	RocketScooter = { trim = "fff1d6", box = "3a3d46" },
	CargoBoat = { trim = "fff1d6" },
	Hovercraft = { trim = "ff9a2e", box = "ffd23f" },
}

-- Exhaust smoke, server-side so everyone sees it: where each pipe ends (vehicle root space, from the Blender
-- models in art/assets/vehicles.py and art/style/heroes.py) and which way it blows. The beat-up moped never stops
-- smoking (Design Bible); the big rigs puff from their stacks.
local EXHAUST: { [string]: { { at: Vector3, dir: Enum.NormalId, rate: number } } } = {
	Moped = { { at = Vector3.new(0.55, -0.95, 2.45), dir = Enum.NormalId.Back, rate = 7 } },
	Semi = {
		{ at = Vector3.new(-3.55, 8.6, 2.3), dir = Enum.NormalId.Top, rate = 4 },
		{ at = Vector3.new(3.55, 8.6, 2.3), dir = Enum.NormalId.Top, rate = 4 },
	},
	MonsterTruck = {
		{ at = Vector3.new(-3.6, 9.85, -4.6), dir = Enum.NormalId.Top, rate = 5 },
		{ at = Vector3.new(3.6, 9.85, -4.6), dir = Enum.NormalId.Top, rate = 5 },
	},
}

local function smoke(body: BasePart, at: CFrame, dir: Enum.NormalId, rate: number)
	local a = Instance.new("Attachment")
	a.Name = "Exhaust"
	a.CFrame = body.CFrame:ToObjectSpace(at)
	a.Parent = body
	local e = Instance.new("ParticleEmitter")
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Color = ColorSequence.new(Color3.fromRGB(70, 70, 75), Color3.fromRGB(150, 150, 155))
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.4), NumberSequenceKeypoint.new(1, 2.2) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1) })
	e.Lifetime = NumberRange.new(1, 1.6)
	e.Speed = NumberRange.new(1.5, 3)
	e.Acceleration = Vector3.new(0, 2, 0)
	e.RotSpeed = NumberRange.new(-40, 40)
	e.Rotation = NumberRange.new(0, 360)
	e.EmissionDirection = dir
	e.Rate = rate
	e.Parent = a
end

local function colourOf(name: string, hex: string?): Color3
	return Color3.fromHex(if hex and hex ~= "" then hex else PAINT[name] or PAINT.Scooter)
end

local function build(
	owner: Player,
	name: string,
	at: CFrame,
	upgrades: { [string]: number }?,
	look: Tuning.Look?
): Model
	local spec = Specs[name] or Specs.Scooter
	name = if Specs[name] then name else "Scooter"
	local paint = colourOf(name, look and look.primary)
	local model = Instance.new("Model")
	model.Name = owner.Name
	local root = at * CFrame.new(spec.bodyCentre)
	local body = part({ Name = "Body", Size = spec.body, CFrame = root, Transparency = 1, Parent = model })
	body.Anchored = false
	body.CustomPhysicalProperties = PhysicalProperties.new(if spec.capacity >= 4 then 3 else 1.5, 0.3, 0.2) -- vans and trucks are heavy
	model.PrimaryPart = body
	-- the body leads the assembly, not the rider: the client makes a seated rider massless, the server doesn't, so on
	-- a light vehicle (the Moped) each picked a different root and the server never saw it move
	body.RootPriority = 1
	at = root * CFrame.new(-spec.bodyCentre) -- `at` is the vehicle root from here on

	local function attach(p: BasePart)
		p.Anchored = false
		p.CanCollide = false
		p.CanQuery = false -- suspension rays see the road, not the vehicle's own parts
		p.Massless = true
		p.Parent = model
	end

	-- A trailer (the Semi): its own body on a ball joint at the kingpin, rolling on free wheels that grip sideways,
	-- so it follows the tractor, sways through turns and jack-knifes when you brake hard into one.
	local trailer: BasePart? = nil
	local axles: { [string]: BasePart } = {}
	if spec.trailer then
		local t = spec.trailer
		local tb = part({
			Name = "Trailer",
			Size = t.body,
			CFrame = at * CFrame.new(t.bodyCentre),
			Transparency = 1,
			Parent = model,
		})
		tb.Anchored = false
		tb.CanQuery = false -- the tractor's suspension rays see the road, not its own trailer
		tb.CustomPhysicalProperties = PhysicalProperties.new(0.6, 0.3, 0.2)
		local apart = Instance.new("NoCollisionConstraint")
		apart.Part0, apart.Part1 = body, tb
		apart.Parent = tb
		-- the joint's X axis points up: its twist is the trailer's swing, its cone is pitch and roll over bumps
		local pin = at * CFrame.new(t.kingpin) * CFrame.fromMatrix(Vector3.zero, Vector3.yAxis, Vector3.zAxis)
		local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
		a0.Name, a1.Name = "Kingpin", "Kingpin"
		a0.CFrame, a1.CFrame = body.CFrame:ToObjectSpace(pin), tb.CFrame:ToObjectSpace(pin)
		a0.Parent, a1.Parent = body, tb
		local joint = Instance.new("BallSocketConstraint")
		joint.Attachment0, joint.Attachment1 = a0, a1
		joint.LimitsEnabled, joint.UpperAngle = true, 25
		joint.TwistLimitsEnabled, joint.TwistLowerAngle, joint.TwistUpperAngle = true, -75, 75
		joint.Parent = tb
		for wheelName, w in t.wheels do
			local axle = part({
				Name = "Axle_" .. wheelName,
				Shape = Enum.PartType.Cylinder,
				Size = Vector3.new(w.width, w.radius * 2, w.radius * 2),
				CFrame = at * CFrame.new(w.centre),
				Transparency = 1,
				Parent = model,
			})
			axle.Anchored, axle.CanCollide, axle.CanQuery = false, true, false
			axle.CustomPhysicalProperties = PhysicalProperties.new(0.7, 1, 0.1)
			local h0, h1 = Instance.new("Attachment"), Instance.new("Attachment")
			h0.CFrame = tb.CFrame:ToObjectSpace(axle.CFrame)
			h0.Parent, h1.Parent = tb, axle
			local hinge = Instance.new("HingeConstraint") -- unpowered: the wheel just rolls
			hinge.Attachment0, hinge.Attachment1 = h0, h1
			hinge.Parent = axle
			local free = Instance.new("NoCollisionConstraint")
			free.Part0, free.Part1 = tb, axle
			free.Parent = axle
			axles[wheelName] = axle
		end
		trailer = tb
	end

	-- The helicopter's crate: its own body on a rope from the winch hook, so it hangs and swings in flight and
	-- sits on the ground behind the skids when parked. Physics is just its floor; the walls below sit on it.
	local sling: BasePart? = nil
	if spec.sling then
		local s = spec.sling
		local floor = part({
			Name = "SlingBox",
			Size = Vector3.new(s.crateSize.X, 0.3, s.crateSize.Z),
			CFrame = at * CFrame.new(s.crate - Vector3.new(0, s.crateSize.Y / 2 - 0.15, 0)),
			Transparency = 1,
			Parent = model,
		})
		floor.Anchored = false
		floor.CanQuery = false
		floor.CustomPhysicalProperties = PhysicalProperties.new(1, 0.5, 0.2)
		local apart = Instance.new("NoCollisionConstraint")
		apart.Part0, apart.Part1 = body, floor
		apart.Parent = floor
		local hook, ring = Instance.new("Attachment"), Instance.new("Attachment")
		hook.Name, ring.Name = "Hook", "Ring"
		hook.CFrame = body.CFrame:ToObjectSpace(at * CFrame.new(s.hook))
		ring.CFrame = floor.CFrame:ToObjectSpace(at * CFrame.new(s.ring))
		hook.Parent, ring.Parent = body, floor
		local rope = Instance.new("RopeConstraint")
		rope.Attachment0, rope.Attachment1 = hook, ring
		rope.Length = math.max(s.rope, (s.ring - s.hook).Magnitude + 0.5) -- slack when parked
		rope.Visible, rope.Thickness, rope.Color = true, 0.18, BrickColor.new("Brick yellow")
		rope.Parent = floor
		sling = floor
	end

	-- looks: the imported model if there is one, else blocks
	local assets = ServerStorage:FindFirstChild("CityAssets")
	local template = assets and assets:FindFirstChild(spec.model)
	local wheels: { [string]: BasePart } = {}
	if template and template:IsA("Model") then
		local look = template:Clone()
		local box = look:GetBoundingBox()
		local move = (at * CFrame.new(spec.centre)) * box:Inverse() -- its bounding box centre onto the spec's
		-- then a wheel onto the spec's wheel: the suspension is built around those, and the imported box can
		-- differ from the spec (the Van's wheels floated 0.3 studs, measured)
		for _, p in look:GetDescendants() do
			local w = p:IsA("BasePart") and spec.wheels[p.Name]
			if w then
				move = CFrame.new((at * w.centre) - (move * p.CFrame).Position) * move
				break
			end
		end
		for _, p in look:GetDescendants() do
			if p:IsA("BasePart") then
				if p.Name == "Body" then
					p.Name = "Frame" -- the Blender mesh is called Body too; FindFirstChild("Body") must find the physics part
				end
				p.CFrame = move * p.CFrame
				if string.sub(p.Name, 1, 5) == "Paint" then
					p.Color = paint
					local sa = p:FindFirstChildOfClass("SurfaceAppearance")
					if sa then
						sa:Destroy()
					end
				end
				attach(p)
				local spin = spec.spinners and spec.spinners[p.Name]
				if spin then
					-- a rotor, fan or prop: on a motor about its own axis (Rider.client turns it while someone's aboard)
					local axis = at
						* CFrame.fromMatrix(spin.at, spin.axis, spin.axis:Cross(Vector3.new(0.3, 0.5, 0.8)).Unit)
					local motor = Instance.new("Motor6D")
					motor.Name = "Turn_" .. p.Name
					motor.Part0, motor.Part1 = body, p
					motor.C0 = body.CFrame:ToObjectSpace(axis)
					motor.C1 = p.CFrame:ToObjectSpace(axis)
					motor:SetAttribute("Rate", spin.rate)
					motor.Parent = body
				elseif spec.wheels[p.Name] then
					wheels[p.Name] = p
				elseif sling and p.Name == "Sling" then
					weld(sling, p)
				elseif trailer and string.sub(p.Name, 1, 7) == "Trailer" then
					weld(axles[p.Name] or trailer, p) -- trailer wheels turn with their axles
				else
					weld(body, p)
				end
			end
		end
		look:Destroy()
	else
		local shell = part({
			Name = "Shell",
			Size = spec.size * Vector3.new(0.8, 0.5, 0.85),
			CFrame = at * CFrame.new(spec.centre),
			Color = paint,
			Parent = model,
		})
		attach(shell)
		weld(body, shell)
		for wheelName, w in spec.wheels do
			local p = part({
				Name = wheelName,
				Shape = Enum.PartType.Cylinder,
				Size = Vector3.new(0.6, w.radius * 2, w.radius * 2),
				CFrame = at * CFrame.new(w.centre),
				Color = Color3.fromRGB(30, 30, 30),
				Parent = model,
			})
			attach(p)
			wheels[wheelName] = p
		end
	end
	for wheelName, p in wheels do
		local motor = Instance.new("Motor6D") -- the client sets Transform to spin it
		motor.Name = "Spin_" .. wheelName
		motor.Part0, motor.Part1 = body, p
		motor.C0 = body.CFrame:ToObjectSpace(p.CFrame)
		motor.Parent = body
	end

	-- Cargo box around the parcel anchors (on the trailer, if there is one). Walls collide so the parcel rattles
	-- around inside.
	local cargo = trailer or sling or body
	local inner, centre = spec.boxInner, at * CFrame.new(spec.boxCentre)
	local t = 0.3
	for _, wall in
		{
			{ "BoxFloor", Vector3.new(inner.X + 2 * t, t, inner.Z + 2 * t), Vector3.new(0, -inner.Y / 2 - t / 2, 0) },
			{ "BoxBack", Vector3.new(inner.X + 2 * t, inner.Y, t), Vector3.new(0, 0, inner.Z / 2 + t / 2) },
			{ "BoxFront", Vector3.new(inner.X + 2 * t, inner.Y, t), Vector3.new(0, 0, -inner.Z / 2 - t / 2) },
			{ "BoxLeft", Vector3.new(t, inner.Y, inner.Z), Vector3.new(-inner.X / 2 - t / 2, 0, 0) },
			{ "BoxRight", Vector3.new(t, inner.Y, inner.Z), Vector3.new(inner.X / 2 + t / 2, 0, 0) },
		}
	do
		local p = part({
			Name = wall[1],
			Size = wall[2],
			CFrame = centre * CFrame.new(wall[3]),
			Transparency = 1,
			Parent = model,
		})
		attach(p)
		p.CanCollide = true
		weld(cargo, p)
	end
	local anchor = Instance.new("Attachment")
	anchor.Name = "ParcelAnchor"
	anchor.CFrame = cargo.CFrame:ToObjectSpace(at * CFrame.new(spec.anchors[1]))
	anchor.Parent = cargo

	local seat = Instance.new("Seat")
	seat.Name = "Seat"
	seat.Size = Vector3.new(2, 0.4, 1.6)
	seat.CFrame = at * CFrame.new(spec.seat)
	seat.Transparency = 1
	seat.Massless = true
	seat.CanQuery = false
	seat.Parent = model
	weld(body, seat)

	for _, x in EXHAUST[name] or {} do
		smoke(body, at * CFrame.new(x.at), x.dir, x.rate)
	end

	-- Suspension ray origins; the client raycasts down from these.
	for i, offset in spec.rays do
		local a = Instance.new("Attachment")
		a.Name = "Ray" .. i
		a.CFrame = body.CFrame:ToObjectSpace(at * CFrame.new(offset))
		a.Parent = body
	end

	body:SetAttribute("Vehicle", name)
	body:SetAttribute("RideHeight", spec.rideHeight)
	body:SetAttribute("Medium", spec.medium) -- nil: ground; "water", "both" (the hovercraft) or "air"
	for key in Config.Upgrades do
		body:SetAttribute("Upgrade_" .. key, upgrades and upgrades[key] or 0)
	end
	body:SetAttribute("Factory", PAINT[name] or PAINT.Scooter) -- the body colour a look of "" goes back to
	local zones = ZONES[name] or {}
	body:SetAttribute("FactoryTrim", zones.trim)
	body:SetAttribute("FactoryBox", zones.box)
	if look then
		Tuning.restyle(model, look)
	end
	model.Parent = vehiclesFolder
	body:SetNetworkOwner(owner)
	if trailer then
		trailer:SetNetworkOwner(owner)
		for _, axle in axles do
			axle:SetNetworkOwner(owner)
		end
	end
	if sling then
		sling:SetNetworkOwner(owner)
	end
	return model
end

return {
	build = build,
	restyle = Tuning.restyle,
}
