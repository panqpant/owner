-- F3 in Studio: frame rate, ping, memory and what's live (traffic cars, pedestrians, parts), so the
-- first playtest shows at once whether anything is too heavy. Never shows in the published game.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local UserInputService = game:GetService("UserInputService")

if not RunService:IsStudio() then
	return
end

local player = Players.LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name = "Diagnostics"
gui.ResetOnSpawn = false
gui.DisplayOrder = 100
gui.Enabled = false
gui.Parent = player:WaitForChild("PlayerGui")
local label = Instance.new("TextLabel")
label.Size = UDim2.fromOffset(260, 150)
label.Position = UDim2.new(0, 8, 1, -158)
label.BackgroundTransparency = 0.35
label.BackgroundColor3 = Color3.new(0, 0, 0)
label.TextColor3 = Color3.new(1, 1, 1)
label.Font = Enum.Font.Code
label.TextSize = 14
label.TextXAlignment = Enum.TextXAlignment.Left
label.TextYAlignment = Enum.TextYAlignment.Top
label.Parent = gui

UserInputService.InputBegan:Connect(function(input, processed)
	if not processed and input.KeyCode == Enum.KeyCode.F3 then
		gui.Enabled = not gui.Enabled
	end
end)

local frames, worst, since = 0, 0, os.clock()
RunService.RenderStepped:Connect(function(dt)
	frames += 1
	worst = math.max(worst, dt)
end)

task.spawn(function()
	while true do
		task.wait(1)
		local now = os.clock()
		local fps = frames / (now - since)
		local slowest = worst
		frames, worst, since = 0, 0, now
		if gui.Enabled then
			local parts = 0
			for _, d in workspace:GetDescendants() do -- once a second, only while showing
				if d:IsA("BasePart") then
					parts += 1
				end
			end
			local traffic = workspace:FindFirstChild("Traffic")
			local peds = workspace:FindFirstChild("Pedestrians")
			label.Text = table.concat({
				string.format(" FPS      %d (slowest frame %d ms)", fps, slowest * 1000),
				string.format(" Ping     %d ms", player:GetNetworkPing() * 1000),
				string.format(" Memory   %d MB", Stats:GetTotalMemoryUsageMb()),
				string.format(" Parts    %d (streamed in)", parts),
				string.format(" Traffic  %d cars drawn", if traffic then #traffic:GetChildren() else 0),
				string.format(" Peds     %d", if peds then #peds:GetChildren() else 0),
				" Aim: 60 FPS on PC, 30+ on a phone",
			}, "\n")
		end
	end
end)
