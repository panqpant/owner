-- Builds a player's vehicle from its spec (src/shared/VehicleSpecs, measured from the Blender model).
-- Physics is one low slab (Body) the client drives with raycast suspension; the imported model is welded
-- on for looks, wheels on Motor6Ds so the client can spin them. Without the imported model, blocks stand in.
-- The client reads the vehicle's name, ride height and upgrade levels from Body's attributes.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Specs = require(Shared.VehicleSpecs)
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
	Scooter = "e8443a",
	EBike = "3a7bf0",
	CargoBike = "43b85c",
	Van = "ff9a2e",
	RocketScooter = "8b5cf6",
}

local function colourOf(name: string, hex: string?): Color3
	return Color3.fromHex(if hex and hex ~= "" then hex else PAINT[name] or PAINT.Scooter)
end

-- Recolours a built vehicle (its Paint parts, or the stand-in shell).
local function repaint(model: Model, name: string, hex: string?)
	local colour = colourOf(name, hex)
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") and (string.sub(p.Name, 1, 5) == "Paint" or p.Name == "Shell") then
			p.Color = colour
		end
	end
end

local function build(owner: Player, name: string, at: CFrame, upgrades: { [string]: number }?, paintHex: string?): Model
	local spec = Specs[name] or Specs.Scooter
	name = if Specs[name] then name else "Scooter"
	local paint = colourOf(name, paintHex)
	local model = Instance.new("Model")
	model.Name = owner.Name
	local root = at * CFrame.new(spec.bodyCentre)
	local body = part({ Name = "Body", Size = spec.body, CFrame = root, Transparency = 1, Parent = model })
	body.Anchored = false
	body.CustomPhysicalProperties = PhysicalProperties.new(if name == "Van" then 3 else 1.5, 0.3, 0.2)
	model.PrimaryPart = body
	at = root * CFrame.new(-spec.bodyCentre) -- `at` is the vehicle root from here on

	local function attach(p: BasePart)
		p.Anchored = false
		p.CanCollide = false
		p.CanQuery = false -- suspension rays see the road, not the vehicle's own parts
		p.Massless = true
		p.Parent = model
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
				if spec.wheels[p.Name] then
					wheels[p.Name] = p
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

	-- Cargo box around the parcel anchors. Walls collide so the parcel rattles around inside.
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
		weld(body, p)
	end
	local anchor = Instance.new("Attachment")
	anchor.Name = "ParcelAnchor"
	anchor.CFrame = body.CFrame:ToObjectSpace(at * CFrame.new(spec.anchors[1]))
	anchor.Parent = body

	local seat = Instance.new("Seat")
	seat.Name = "Seat"
	seat.Size = Vector3.new(2, 0.4, 1.6)
	seat.CFrame = at * CFrame.new(spec.seat)
	seat.Transparency = 1
	seat.Massless = true
	seat.CanQuery = false
	seat.Parent = model
	weld(body, seat)

	-- Suspension ray origins; the client raycasts down from these.
	for i, offset in spec.rays do
		local a = Instance.new("Attachment")
		a.Name = "Ray" .. i
		a.CFrame = body.CFrame:ToObjectSpace(at * CFrame.new(offset))
		a.Parent = body
	end

	body:SetAttribute("Vehicle", name)
	body:SetAttribute("RideHeight", spec.rideHeight)
	for key in Config.Upgrades do
		body:SetAttribute("Upgrade_" .. key, upgrades and upgrades[key] or 0)
	end
	model.Parent = vehiclesFolder
	body:SetNetworkOwner(owner)
	return model
end

return {
	build = build,
	repaint = repaint,
}
