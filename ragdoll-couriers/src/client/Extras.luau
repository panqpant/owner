--!strict
-- The tuning garage's shared extras, drawn on this client (vault: Tuning Garage, 7b). The server only sets
-- attributes on a vehicle's Body (Tuning.restyle: X_glow, X_glowMode, X_trail, X_smoke, each a hex colour or
-- "rainbow"); this builds the looks: an underglow plate and light, a speed trail and coloured tyre smoke.
-- Effects.client attaches it to every vehicle in workspace.Vehicles; the garage attaches it to its preview copy.
-- Looks only: every part is massless, can't collide, query or touch. Everyone sees everyone's.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Extras = {}

local ATTRS = { "X_glow", "X_glowMode", "X_trail", "X_smoke" }
local RAINBOW = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 59, 59)),
	ColorSequenceKeypoint.new(0.2, Color3.fromRGB(255, 154, 46)),
	ColorSequenceKeypoint.new(0.4, Color3.fromRGB(255, 226, 63)),
	ColorSequenceKeypoint.new(0.6, Color3.fromRGB(157, 255, 62)),
	ColorSequenceKeypoint.new(0.8, Color3.fromRGB(58, 123, 255)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(163, 92, 255)),
})

local function sequence(v: string): ColorSequence
	return if v == "rainbow" then RAINBOW else ColorSequence.new(Color3.fromHex(v))
end

type Live = {
	body: BasePart,
	preview: boolean,
	mode: string?,
	light: PointLight?,
	plate: BasePart?,
	colour: Color3?,
	trail: Trail?,
	smoke: ParticleEmitter?,
}
local live: { [Model]: Live } = {}

local function clear(model: Model)
	local f = model:FindFirstChild("Extras")
	if f then
		f:Destroy()
	end
	local body = model.PrimaryPart
	for _, a in if body then body:GetChildren() else {} do
		if a.Name == "ExtrasAt" then
			a:Destroy() -- (also what a garage copy cloned from the real vehicle)
		end
	end
	local l = live[model]
	if l then
		l.light, l.plate, l.trail, l.smoke, l.mode = nil, nil, nil, nil, nil
	end
end

local function attachment(body: BasePart, at: Vector3): Attachment
	local a = Instance.new("Attachment")
	a.Name = "ExtrasAt" -- clear() removes these
	a.Position = at
	a.Parent = body
	return a
end

local function build(model: Model, l: Live)
	clear(model)
	local body = l.body
	local me = Players.LocalPlayer
	-- everyone sees everyone's extras (showing off is the point); low-quality mode only skips the glow's light
	local cheap = not l.preview and me:GetAttribute("LowQuality") == true and model.Name ~= me.Name
	local glow = body:GetAttribute("X_glow") :: string?
	local trail = body:GetAttribute("X_trail") :: string?
	local smoke = body:GetAttribute("X_smoke") :: string?
	if not glow and not trail and not smoke then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "Extras"
	-- the model's real bounds in body space (the body part can sit well inside the art, e.g. a hovercraft skirt);
	-- everything sits ~1 stud up because vehicles can sink a little into the ground (the garage turntable, soft wheels)
	local box, ext = model:GetBoundingBox()
	local mid = body.CFrame:PointToObjectSpace(box.Position)
	local bottom, top, back = mid.Y - ext.Y / 2, mid.Y + ext.Y / 2, mid.Z + ext.Z / 2
	if glow then
		local colour = Color3.fromHex(glow)
		local plate = Instance.new("Part")
		plate.Name = "Underglow"
		plate.Size = Vector3.new(ext.X * 0.75, 0.08, ext.Z * 0.75)
		plate.CFrame = body.CFrame * CFrame.new(mid.X, bottom + 0.7, mid.Z)
		plate.Material = Enum.Material.Neon
		plate.Color = colour
		plate.Transparency = 0.45
		plate.CanCollide, plate.CanQuery, plate.CanTouch, plate.Massless = false, false, false, true
		plate.CastShadow = false
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = body, plate
		weld.Parent = plate
		plate.Anchored = false
		local light: PointLight? = nil
		if not cheap then
			-- low under the vehicle so it lights the ground around it; at body centre it washed the whole vehicle out
			light = Instance.new("PointLight")
			light.Color = colour
			light.Range = math.max(ext.X, ext.Z) / 2 + 4
			light.Brightness = 2.2
			light.Shadows = false
			light.Parent = plate
		end
		plate.Parent = folder
		l.plate, l.light, l.colour = plate, light, colour
		l.mode = body:GetAttribute("X_glowMode") :: string?
	end
	if trail then
		local t = Instance.new("Trail")
		t.Attachment0 = attachment(body, Vector3.new(mid.X, bottom + 0.9, back))
		t.Attachment1 = attachment(body, Vector3.new(mid.X, math.min(top, bottom + 4), back))
		t.Color = sequence(trail)
		t.Transparency = NumberSequence.new(0.15, 1)
		t.LightEmission = 0.5
		t.Lifetime = 0.55
		t.MinLength = 0.2
		t.FaceCamera = true
		t.Enabled = l.preview
		t.Parent = folder
		l.trail = t
	end
	if smoke then
		local e = Instance.new("ParticleEmitter")
		e.Texture = "rbxasset://textures/particles/smoke_main.dds"
		e.Color = sequence(smoke)
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.6), NumberSequenceKeypoint.new(1, 6) })
		e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) })
		e.Lifetime = NumberRange.new(1.1, 1.8)
		e.Speed = NumberRange.new(4, 7)
		e.EmissionDirection = Enum.NormalId.Back
		e.Rate = 30
		e.SpreadAngle = Vector2.new(25, 25)
		e.Acceleration = Vector3.new(0, 5, 0) -- rises clear of the vehicle so it's seen
		e.Enabled = l.preview
		e.Parent = attachment(body, Vector3.new(mid.X, bottom + 0.9, back)) -- goes with its attachment
		l.smoke = e
	end
	folder.Parent = model
end

-- Draws a vehicle's extras and keeps them current. preview: the garage copy (anchored, so trail and smoke run
-- regardless of speed, and low-quality mode doesn't hide them).
function Extras.attach(model: Model, preview: boolean?)
	local body = model.PrimaryPart
	if not body or live[model] then
		return
	end
	local l: Live = { body = body, preview = preview == true }
	live[model] = l
	for _, a in ATTRS do
		body:GetAttributeChangedSignal(a):Connect(function()
			build(model, l)
		end)
	end
	build(model, l)
end

-- Rebuilds every vehicle's extras (the low-quality setting changed).
function Extras.refresh()
	for model, l in live do
		build(model, l)
	end
end

-- Whether a vehicle has coloured tyre smoke (Effects.client then leaves out its plain speed dust).
function Extras.hasSmoke(body: BasePart): boolean
	return body:GetAttribute("X_smoke") ~= nil
end

RunService.Heartbeat:Connect(function()
	local t = os.clock()
	for model, l in live do
		if not model.Parent then
			live[model] = nil
			continue
		end
		local fast = l.preview or l.body.AssemblyLinearVelocity.Magnitude > 30
		if l.trail then
			l.trail.Enabled = fast
		end
		if l.smoke then
			l.smoke.Enabled = l.preview or l.body.AssemblyLinearVelocity.Magnitude > 35
		end
		local light, plate = l.light, l.plate
		if plate then
			local k = 1
			if l.mode == "Pulse" then
				k = 0.55 + 0.45 * math.sin(t * 4)
			elseif l.mode == "Strobe" then
				k = if math.floor(t * 7) % 2 == 0 then 1 else 0.08
			end
			if light then
				light.Brightness = 2.2 * k
			end
			plate.Transparency = 1 - 0.55 * k
		end
	end
end)

return Extras
