-- The first two minutes for a brand-new player: one short tip at a time, each moved on by what they
-- actually do (ride, follow the beam, get jolted, crash, reach the drop, deliver).
-- The server sets the attribute FirstDrop on players with no deliveries yet (where their first job goes).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local player = Players.LocalPlayer
local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled

local TIPS = {
	-- a few big words each: many players are young, and nobody reads mid-ride
	ride = if touch then "HOLD GO! HIT THE RAMP!" else "HOLD W! HIT THE RAMP!",
	follow = "FOLLOW THE GREEN LINE!",
	slide = if touch then "HOLD SLIDE IN THE CORNERS!" else "HOLD SPACE TO SLIDE ROUND CORNERS!",
	jolt = "BUMPS HURT THE PARCEL!",
	crash = "OOF! GRAB YOUR PARCEL!",
	arrive = if touch then "GO FAST, THEN HIT LAUNCH!" else "GO FAST, THEN PRESS F TO LAUNCH!",
}

local gui = Instance.new("ScreenGui")
gui.Name = "Tutorial"
gui.ResetOnSpawn = false
gui.DisplayOrder = 10 -- above the HUD and its menus (the job board covers the whole screen)
gui.Parent = player:WaitForChild("PlayerGui")
local banner = Instance.new("TextLabel")
banner.Size = UDim2.new(0.5, 0, 0, 56)
banner.Position = UDim2.new(0.25, 0, 0.2, 0) -- under the job card
banner.BackgroundColor3 = Color3.fromRGB(12, 14, 20) -- as every other screen (Ui.luau)
banner.BackgroundTransparency = 0
banner.FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Heavy, Enum.FontStyle.Italic)
banner.TextScaled = true
banner.TextColor3 = Color3.new(1, 1, 1)
banner.Visible = false
banner.Parent = gui
Instance.new("UICorner", banner).CornerRadius = UDim.new(0, 6)
local stroke = Instance.new("UIStroke", banner)
stroke.Thickness = 2
stroke.Color = Color3.fromRGB(255, 154, 46)
stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
local pad = Instance.new("UIPadding", banner)
pad.PaddingTop, pad.PaddingBottom = UDim.new(0, 8), UDim.new(0, 8)
pad.PaddingLeft, pad.PaddingRight = UDim.new(0, 14), UDim.new(0, 14)

local active = false
local seen: { [string]: boolean } = {}
local drop: Vector3? = nil -- where the job goes (the circle itself may not have streamed in yet)

local function tip(key: string)
	if not active or seen[key] then
		return
	end
	seen[key] = true
	banner.Text = TIPS[key]
	task.delay(8, function()
		if banner.Text == TIPS[key] then -- no newer tip has taken over
			banner.Visible = false
		end
	end)
	banner.Visible = true
	banner.Size = UDim2.new(0.42, 0, 0, 40)
	TweenService:Create(banner, TweenInfo.new(0.3, Enum.EasingStyle.Back), { Size = UDim2.new(0.5, 0, 0, 56) }):Play()
end

-- the server hands a brand-new player their first job already rolling: how to ride, then where to go
local function start()
	drop = player:GetAttribute("FirstDrop") :: Vector3?
	if drop then
		active = true
		tip("ride")
		task.delay(4, function()
			tip("follow")
		end)
	end
end
start()
remote.OnClientEvent:Connect(function(kind: string)
	if kind == "Job" and player:GetAttribute("Deliveries") == 1 and not seen.slide then
		task.delay(3, function()
			active = true
			tip("slide")
			active = false
		end)
	end
end)
player:GetAttributeChangedSignal("FirstDrop"):Connect(start)

remote.OnClientEvent:Connect(function(kind: string)
	if kind == "Hit" then
		tip("jolt")
	elseif kind == "Ragdoll" then
		tip("crash")
	elseif kind == "Delivered" then
		active = false -- the result card's own button says what's next
		banner.Visible = false
	end
end)

-- "you're nearly there" needs distance, so it's watched each frame while the tutorial runs
RunService.Heartbeat:Connect(function()
	if not active or seen.arrive or not drop then
		return
	end
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root and (root.Position - drop).Magnitude < 170 then
		tip("arrive")
	end
end)
