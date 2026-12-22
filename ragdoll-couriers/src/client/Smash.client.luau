-- Ploughing straight through hedges, benches, lamp posts and trees (Config.Smash) instead of being stopped dead by them.
-- On this client only: the prop goes see-through and a loose copy flies off. It grows back once you've gone.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local Monsters = require(script.Parent:WaitForChild("Monsters"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local S = Config.Smash

local player = Players.LocalPlayer
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local world = workspace:WaitForChild("World", 30)
if not world then
	return
end

local gui = Instance.new("ScreenGui")
gui.Name = "Smash"
gui.ResetOnSpawn = false
gui.DisplayOrder = 1
gui.Parent = player:WaitForChild("PlayerGui")
local root = Ui.root(gui)
local label = Ui.text({
	Size = UDim2.fromOffset(300, 46),
	Position = UDim2.new(0.5, 150, 0.52, 0),
	Text = "",
	TextColor3 = C.orange,
	TextXAlignment = Enum.TextXAlignment.Left,
	Stroke = 4,
	Visible = false,
	Parent = root,
})

local getMoveVector: () -> Vector3 = require(script.Parent:WaitForChild("MoveVector"))
local stuckSince: number? = nil
local gone: { [BasePart]: number } = {} -- when it grows back
local combo, comboAt, unsent, lastSound = 0, 0, 0, 0
local params = OverlapParams.new()
params.FilterType = Enum.RaycastFilterType.Include

local function smash(p: BasePart, thing: { any }, v: Vector3)
	gone[p] = os.clock() + S.regrow
	local bit = p:Clone()
	bit.Anchored, bit.CanCollide, bit.CanQuery, bit.CanTouch = false, false, false, false
	bit.Parent = workspace.CurrentCamera
	bit.AssemblyLinearVelocity = v * 1.15
		+ Vector3.new(math.random(-14, 14), 34 + math.random() * 22, math.random(-14, 14))
	bit.AssemblyAngularVelocity = Vector3.new(math.random(-9, 9), math.random(-9, 9), math.random(-9, 9))
	task.delay(1.6, bit.Destroy, bit)
	p.LocalTransparencyModifier = 1
	p.CanCollide = false
	Monsters.puff(p.Position, "smoke", Color3.fromHex(thing[2]), math.clamp(p.Size.Magnitude * 0.3, 1.5, 4), 12, 26)
	if os.clock() - lastSound > 0.06 then
		lastSound = os.clock()
		Audio.play(thing[1], 1, 0.8)
	end
end

RunService.PreSimulation:Connect(function()
	local body = Monsters.myBody()
	if not body then
		return
	end
	local v = body.AssemblyLinearVelocity
	local flat = v * Vector3.new(1, 0, 1)
	if flat.Magnitude < S.speed then
		-- up against a tree with the throttle on: after a moment it gives way, rather than having to back out
		local push = -getMoveVector().Z
		if math.abs(push) < 0.3 or flat.Magnitude > 4 then
			stuckSince = nil
			return
		end
		stuckSince = stuckSince or os.clock()
		if os.clock() - (stuckSince :: number) < 0.45 then
			return
		end
		flat = body.CFrame.LookVector * Vector3.new(1, 0, 1) * math.sign(push) * S.speed
	else
		stuckSince = nil
	end
	local list = {}
	for _, name in { "Street", "Scenery" } do
		local f = world:FindFirstChild(name)
		if f then
			table.insert(list, f)
		end
	end
	params.FilterDescendantsInstances = list
	-- the space it's about to be in: far enough ahead that nothing's touched before it lets go
	local reach = 1.5 + flat.Magnitude * 0.07
	local size = Vector3.new(body.Size.X + 0.6, body.Size.Y + 3, body.Size.Z + reach)
	local at = CFrame.lookAt(body.Position, body.Position + flat) * CFrame.new(0, 0.5, -reach / 2)
	local slow, hits = 0, 0
	for _, p in workspace:GetPartBoundsInBox(at, size, params) do
		local thing = p.Parent and S.things[p.Parent.Name]
		if thing and not gone[p] then
			smash(p, thing, flat)
			slow += thing[3]
			hits += 1
		end
	end
	if hits > 0 then
		body.AssemblyLinearVelocity = v - v * Vector3.new(1, 0, 1) * math.min(slow, 0.3)
		local now = os.clock()
		combo = if now - comboAt < 2.5 then combo + hits else hits
		comboAt = now
		unsent += hits
		if combo >= 3 then
			label.Text = `SMASH x{combo}`
			label.TextColor3 = if combo >= 20 then C.pink elseif combo >= 10 then C.red else C.orange
			label.Visible = true
			Ui.pop(label, 0.15)
		end
	end
end)

while true do
	task.wait(0.5)
	local now = os.clock()
	if unsent > 0 then
		remote:FireServer("Smash", unsent)
		unsent = 0
	end
	if now - comboAt > 2 then
		label.Visible = false
	end
	local body = Monsters.myBody()
	for p, back in gone do
		if not p.Parent then
			gone[p] = nil
		elseif now > back and (not body or (p.Position - body.Position).Magnitude > 60) then
			gone[p] = nil
			p.LocalTransparencyModifier = 0
			p.CanCollide = true
		end
	end
end
