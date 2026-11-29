-- The first two minutes for a brand-new player: one short tip at a time, each moved on by what they
-- actually do (ride, pick a job, follow the beam, get jolted, crash, reach the drop, deliver).
-- The server sends "Tutorial" on join only to players with no deliveries yet.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local player = Players.LocalPlayer
local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled

local TIPS = {
	ride = if touch then "Hold GO to ride, steer with the stick" else "Hold W to ride, steer with A and D",
	pick = "Pick a job! Fragile ones pay more",
	follow = "Head for the green light, and hit that ramp on the way!",
	jolt = "Ouch! Bumps damage the parcel. Slow down for them",
	crash = "Crashed! You're back on in a second. Ride next to a dropped parcel to grab it",
	arrive = "Ride into the green circle to deliver",
	done = "Delivered! Spend your coins in the Garage, and check the Dex",
}

local gui = Instance.new("ScreenGui")
gui.Name = "Tutorial"
gui.ResetOnSpawn = false
gui.DisplayOrder = 10 -- above the HUD and its menus (the job board covers the whole screen)
gui.Parent = player:WaitForChild("PlayerGui")
local banner = Instance.new("TextLabel")
banner.Size = UDim2.new(0.5, 0, 0, 56)
banner.Position = UDim2.new(0.25, 0, 0.2, 0) -- set per tip (see tip): clear of whatever's on screen
banner.BackgroundColor3 = Color3.fromRGB(255, 248, 236) -- the cream card look of every other screen (Ui.luau)
banner.BackgroundTransparency = 0
banner.Font = Enum.Font.FredokaOne
banner.TextScaled = true
banner.TextColor3 = Color3.fromRGB(26, 26, 32)
banner.Visible = false
banner.Parent = gui
Instance.new("UICorner", banner).CornerRadius = UDim.new(0, 16)
local stroke = Instance.new("UIStroke", banner)
stroke.Thickness = 4
stroke.Color = Color3.fromRGB(26, 26, 32)
stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
local pad = Instance.new("UIPadding", banner)
pad.PaddingTop, pad.PaddingBottom = UDim.new(0, 8), UDim.new(0, 8)
pad.PaddingLeft, pad.PaddingRight = UDim.new(0, 14), UDim.new(0, 14)

local active = false
local seen: { [string]: boolean } = {}
local zone: BasePart? = nil

local function tip(key: string)
	if not active or seen[key] then
		return
	end
	seen[key] = true
	banner.Text = TIPS[key]
	banner.Visible = true
	banner.Size = UDim2.new(0.42, 0, 0, 40)
	TweenService:Create(banner, TweenInfo.new(0.3, Enum.EasingStyle.Back), { Size = UDim2.new(0.5, 0, 0, 56) }):Play()
	-- on the job board, below its cards and NEW JOBS button; while riding, up top under the job card
	banner.Position = if key == "pick" then UDim2.new(0.25, 0, 0.88, -28) else UDim2.new(0.25, 0, 0.2, 0)
	if key == "done" then
		task.delay(6, function()
			banner.Visible = false
			active = false
		end)
	end
end

remote.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Tutorial" then
		active = true
	elseif kind == "Offers" then
		tip("pick") -- the board is what they see first
	elseif kind == "Job" then
		zone = data.zone
		tip("ride") -- now they're on the road: how to ride, then where to go
		task.delay(4, function()
			tip("follow")
		end)
	elseif kind == "Hit" then
		tip("jolt")
	elseif kind == "Ragdoll" then
		tip("crash")
	elseif kind == "Delivered" then
		tip("done")
	end
end)

-- "you're nearly there" needs distance, so it's watched each frame while the tutorial runs
RunService.Heartbeat:Connect(function()
	if not active or seen.arrive or not zone or not zone.Parent then
		return
	end
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root and (root.Position - zone.Position).Magnitude < 60 then
		tip("arrive")
	end
end)
