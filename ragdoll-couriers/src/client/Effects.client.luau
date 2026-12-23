-- Particles: a puff of smoke and stars when you crash, confetti when you deliver, flames while a
-- Rocket Boost runs, and dust off the back wheels at speed. Textures are Roblox's built-in particle
-- textures (part of the engine, nothing to upload). Shown for your own vehicle; others see theirs.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local player = Players.LocalPlayer
local Extras = require(script.Parent:WaitForChild("Extras"))
local Audio = require(script.Parent:WaitForChild("Audio"))

-- the tuning garage's shared extras (underglow, trails, tyre smoke) on every vehicle, everyone's
task.spawn(function()
	local folder = workspace:WaitForChild("Vehicles")
	local function add(model: Instance)
		if model:IsA("Model") then
			if not model.PrimaryPart then
				model:GetPropertyChangedSignal("PrimaryPart"):Wait()
			end
			Extras.attach(model)
		end
	end
	folder.ChildAdded:Connect(add)
	for _, m in folder:GetChildren() do
		task.spawn(add, m)
	end
end)
player:GetAttributeChangedSignal("LowQuality"):Connect(Extras.refresh)

local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local FIRE = "rbxasset://textures/particles/fire_main.dds"

local function emitter(props: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	for k, v in props do
		(e :: any)[k] = v
	end
	return e
end

-- A one-off burst at a point: an invisible anchor part that cleans itself up.
local function burst(at: Vector3, emitters: { { emitter: ParticleEmitter, count: number } })
	local anchor = Instance.new("Part")
	anchor.Anchored, anchor.CanCollide, anchor.CanQuery, anchor.CanTouch = true, false, false, false
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = at
	anchor.Parent = workspace
	local longest = 0
	for _, e in emitters do
		e.emitter.Parent = anchor
		e.emitter:Emit(e.count)
		longest = math.max(longest, e.emitter.Lifetime.Max)
	end
	task.delay(longest + 0.5, function()
		anchor:Destroy()
	end)
end

local function myBody(): BasePart?
	local folder = workspace:FindFirstChild("Vehicles")
	local model = folder and folder:FindFirstChild(player.Name)
	return model and model:FindFirstChild("Body") :: BasePart?
end

local function crash(at: Vector3)
	burst(at, {
		{
			emitter = emitter({
				Texture = SMOKE,
				Color = ColorSequence.new(Color3.fromRGB(235, 230, 220)),
				Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 2), NumberSequenceKeypoint.new(1, 6) }),
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.3),
					NumberSequenceKeypoint.new(1, 1),
				}),
				Lifetime = NumberRange.new(0.6, 1.1),
				Speed = NumberRange.new(8, 16),
				SpreadAngle = Vector2.new(180, 180),
				Drag = 4,
				Rotation = NumberRange.new(0, 360),
				RotSpeed = NumberRange.new(-90, 90),
			}),
			count = 14,
		},
		{
			emitter = emitter({
				Texture = SPARKLE,
				Color = ColorSequence.new(Color3.fromRGB(255, 220, 80)),
				LightEmission = 0.8,
				Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.6), NumberSequenceKeypoint.new(1, 0) }),
				Lifetime = NumberRange.new(0.5, 0.9),
				Speed = NumberRange.new(18, 30),
				SpreadAngle = Vector2.new(180, 180),
				Acceleration = Vector3.new(0, -40, 0),
			}),
			count = 22,
		},
	})
end

local CONFETTI = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Color3.fromRGB(232, 68, 58)),
	ColorSequenceKeypoint.new(0.25, Color3.fromRGB(255, 210, 63)),
	ColorSequenceKeypoint.new(0.5, Color3.fromRGB(67, 190, 92)),
	ColorSequenceKeypoint.new(0.75, Color3.fromRGB(58, 123, 240)),
	ColorSequenceKeypoint.new(1, Color3.fromRGB(232, 68, 140)),
})
local function confetti(at: Vector3)
	burst(at + Vector3.new(0, 3, 0), {
		{
			emitter = emitter({
				Texture = SPARKLE,
				Color = CONFETTI,
				LightEmission = 0.4,
				Size = NumberSequence.new(0.9),
				Lifetime = NumberRange.new(1.2, 2),
				Speed = NumberRange.new(25, 40),
				SpreadAngle = Vector2.new(35, 35),
				EmissionDirection = Enum.NormalId.Top,
				Acceleration = Vector3.new(0, -45, 0),
				Drag = 1.5,
				Rotation = NumberRange.new(0, 360),
				RotSpeed = NumberRange.new(-300, 300),
			}),
			count = 60,
		},
	})
end

remote.OnClientEvent:Connect(function(kind: string)
	if kind == "Ragdoll" then
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			crash(root.Position)
		end
	elseif kind == "Delivered" then
		local body = myBody()
		if body then
			confetti(body.Position)
		end
	end
end)

-- A hard landing (Courier.client sets Landed): a puff of dust round the wheels.
player:GetAttributeChangedSignal("Landed"):Connect(function()
	local body = myBody()
	if not body then
		return
	end
	burst(body.Position - Vector3.new(0, body.Size.Y / 2 + 1, 0), {
		{
			emitter = emitter({
				Texture = SMOKE,
				Color = ColorSequence.new(Color3.fromRGB(215, 205, 190)),
				Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.2), NumberSequenceKeypoint.new(1, 4) }),
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.35),
					NumberSequenceKeypoint.new(1, 1),
				}),
				Lifetime = NumberRange.new(0.5, 0.8),
				Speed = NumberRange.new(6, 10),
				SpreadAngle = Vector2.new(80, 10),
				EmissionDirection = Enum.NormalId.Top,
				Drag = 5,
			}),
			count = 12,
		},
	})
end)

local squeal: Sound? = nil
-- Continuous effects on your own vehicle: boost flames and speed dust.
local flames: ParticleEmitter? = nil
local dust: ParticleEmitter? = nil
local smoke: ParticleEmitter? = nil -- off the back tyres in a handbrake slide
local attachedTo: BasePart? = nil
player:GetAttributeChangedSignal("Sliding"):Connect(function()
	local on = player:GetAttribute("Sliding") == true
	if smoke then
		smoke.Enabled = on
	end
	if squeal then
		TweenService:Create(squeal, TweenInfo.new(0.25), { Volume = 0 }):Play()
		squeal = nil
	end
	if on then
		squeal = Audio.play("skid")
	end
end)
RunService.Heartbeat:Connect(function()
	local body = myBody()
	if body ~= attachedTo then
		attachedTo = body
		flames, dust, smoke = nil, nil, nil
		if body then
			local size = body.Size
			local back = Instance.new("Attachment")
			back.Name = "EffectsBack"
			back.Position = Vector3.new(0, -size.Y / 2 + 0.3, size.Z / 2) -- behind (front is -Z), near the ground
			back.Parent = body
			flames = emitter({
				Texture = FIRE,
				Color = ColorSequence.new(Color3.fromRGB(255, 170, 60), Color3.fromRGB(255, 80, 40)),
				LightEmission = 1,
				Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.4), NumberSequenceKeypoint.new(1, 0.2) }),
				Lifetime = NumberRange.new(0.2, 0.35),
				Speed = NumberRange.new(10, 16),
				EmissionDirection = Enum.NormalId.Back,
				Rate = 70,
				Parent = back,
			})
			dust = emitter({
				Texture = SMOKE,
				Color = ColorSequence.new(Color3.fromRGB(200, 190, 175)),
				Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.8), NumberSequenceKeypoint.new(1, 3) }),
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.6),
					NumberSequenceKeypoint.new(1, 1),
				}),
				Lifetime = NumberRange.new(0.5, 0.8),
				Speed = NumberRange.new(2, 4),
				EmissionDirection = Enum.NormalId.Back,
				Rate = 18,
				Parent = back,
			})
			smoke = emitter({
				Texture = SMOKE,
				Color = ColorSequence.new(Color3.fromRGB(240, 240, 245)),
				Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.2), NumberSequenceKeypoint.new(1, 6) }),
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0.25),
					NumberSequenceKeypoint.new(1, 1),
				}),
				Lifetime = NumberRange.new(0.6, 1),
				Speed = NumberRange.new(1, 4),
				SpreadAngle = Vector2.new(40, 40),
				EmissionDirection = Enum.NormalId.Back,
				RotSpeed = NumberRange.new(-60, 60),
				Rate = 55,
				Parent = back,
			})
		end
	end
	if not body or not flames or not dust then
		return
	end
	local boostUntil = body:GetAttribute("BoostUntil") :: number?
	flames.Enabled = boostUntil ~= nil and workspace:GetServerTimeNow() < boostUntil
	dust.Enabled = body.AssemblyLinearVelocity.Magnitude > 35 and not Extras.hasSmoke(body) -- else it is coloured
end)
