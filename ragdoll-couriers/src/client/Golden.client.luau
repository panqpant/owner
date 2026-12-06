-- Golden parcels (the server's workspace.GoldenParcels): spin, bob and sparkle them on this screen only, so
-- they catch the eye from down the street. Grabbing is the server's job (Main.server, grabGolden).

local RunService = game:GetService("RunService")

local folder = workspace:WaitForChild("GoldenParcels")
local home: { [BasePart]: CFrame } = {}

local function add(p: Instance)
	if not p:IsA("BasePart") or home[p] then
		return
	end
	home[p] = p.CFrame
	local sparkles = Instance.new("Sparkles")
	sparkles.SparkleColor = Color3.fromRGB(255, 220, 90)
	sparkles.Parent = p
end
for _, p in folder:GetChildren() do
	add(p)
end
folder.ChildAdded:Connect(add)
folder.ChildRemoved:Connect(function(p)
	home[p :: BasePart] = nil
end)

RunService.RenderStepped:Connect(function()
	local t = os.clock()
	for p, cf in home do
		if p.Parent then
			p.CFrame = cf * CFrame.new(0, math.sin(t * 2 + cf.X) * 0.4, 0) * CFrame.Angles(0, t * 1.8, math.rad(15))
		end
	end
end)
