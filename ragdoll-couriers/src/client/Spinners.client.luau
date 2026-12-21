-- Turning set pieces (WorldBuilder tags them Spinner): the fairground's big wheel and the wind farm's rotors. Turned
-- on this screen only, from the server clock, so everyone sees the same angle. No collision: their boxes stand still.

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local camera = workspace.CurrentCamera
local FAR = 2500 -- studs: past this a turning rotor can't be made out
local home: { [BasePart]: CFrame } = {}

local function add(p: Instance)
	if p:IsA("BasePart") and p:GetAttribute("Hub") and not home[p] then
		home[p] = p.CFrame
	end
end
for _, p in CollectionService:GetTagged("Spinner") do
	add(p)
end
CollectionService:GetInstanceAddedSignal("Spinner"):Connect(add) -- streamed in
CollectionService:GetInstanceRemovedSignal("Spinner"):Connect(function(p)
	home[p :: BasePart] = nil
end)

RunService.RenderStepped:Connect(function()
	local now = workspace:GetServerTimeNow()
	local eye = camera.CFrame.Position
	for p, cf in home do
		local hub = CFrame.new(p:GetAttribute("Hub") :: Vector3)
		if (hub.Position - eye).Magnitude < FAR then
			local turn = math.rad((now * (p:GetAttribute("Speed") :: number)) % 360)
			p.CFrame = hub * CFrame.fromAxisAngle(p:GetAttribute("Axis") :: Vector3, turn) * hub:Inverse() * cf
		end
	end
end)
