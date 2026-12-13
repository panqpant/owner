-- The loading screen (ReplicatedFirst runs before anything else replicates): the logo-over-the-city art from
-- art/export/marketing/loading_screen.png, a pulsing "LOADING THE CITY..." and a bar, until the game, the city
-- and your character are in. Replaces Roblox's default loading screen.

local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local TweenService = game:GetService("TweenService")

local IMAGE = "rbxassetid://72737252429107" -- RC_ui_loading_screen (also in src/shared/UiIcons.luau as loading_screen)
local MIN_SECONDS, MAX_SECONDS = 2, 20

local player = Players.LocalPlayer
local gui = Instance.new("ScreenGui")
gui.Name = "Loading"
gui.IgnoreGuiInset = true
gui.DisplayOrder = 1000
gui.ResetOnSpawn = false
local back = Instance.new("Frame")
back.Size = UDim2.fromScale(1, 1)
back.BackgroundColor3 = Color3.fromRGB(28, 40, 72)
back.Parent = gui
if IMAGE ~= "" then
	local art = Instance.new("ImageLabel")
	art.Size = UDim2.fromScale(1, 1)
	art.BackgroundTransparency = 1
	art.Image = IMAGE
	art.ScaleType = Enum.ScaleType.Crop
	art.Parent = back
else
	local title = Instance.new("TextLabel") -- until the art is uploaded
	title.Size = UDim2.fromScale(0.6, 0.18)
	title.Position = UDim2.fromScale(0.2, 0.3)
	title.BackgroundTransparency = 1
	title.Font = Enum.Font.FredokaOne
	title.TextScaled = true
	title.Text = "RAGDOLL COURIERS"
	title.TextColor3 = Color3.fromRGB(255, 210, 63)
	title.Parent = back
end
local pill = Instance.new("TextLabel")
pill.Size = UDim2.fromScale(0.3, 0.07)
pill.Position = UDim2.fromScale(0.35, 0.82)
pill.BackgroundColor3 = Color3.fromRGB(255, 154, 46)
pill.Font = Enum.Font.FredokaOne
pill.TextScaled = true
pill.TextColor3 = Color3.new(1, 1, 1)
pill.Text = "LOADING THE CITY..."
pill.Parent = back
pill.Visible = IMAGE == "" -- the art has "LOADING THE CITY..." painted in: only the fallback needs it
Instance.new("UICorner", pill).CornerRadius = UDim.new(0.5, 0)
local stroke = Instance.new("UIStroke", pill)
stroke.Thickness = 4
stroke.Color = Color3.fromRGB(26, 26, 32)
stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
local pad = Instance.new("UIPadding", pill)
pad.PaddingTop, pad.PaddingBottom = UDim.new(0.15, 0), UDim.new(0.15, 0)
local barBack = Instance.new("Frame")
barBack.Size = UDim2.fromScale(0.3, 0.012)
barBack.Position = UDim2.fromScale(0.35, 0.91)
barBack.BackgroundColor3 = Color3.fromRGB(26, 26, 32)
barBack.Parent = back
Instance.new("UICorner", barBack).CornerRadius = UDim.new(1, 0)
local bar = Instance.new("Frame")
bar.Size = UDim2.fromScale(0, 1)
bar.BackgroundColor3 = Color3.fromRGB(255, 210, 63)
bar.Parent = barBack
Instance.new("UICorner", bar).CornerRadius = UDim.new(1, 0)
gui.Parent = player:WaitForChild("PlayerGui")
ReplicatedFirst:RemoveDefaultLoadingScreen()

local pulse = TweenService:Create(
	pill,
	TweenInfo.new(0.6, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
	{ Size = UDim2.fromScale(0.32, 0.075), Position = UDim2.fromScale(0.34, 0.8175) }
)
pulse:Play()

-- the three things that make the game ready, each a third of the bar
local started = os.clock()
local function progress(): number
	local done = 0
	done += if game:IsLoaded() then 1 else 0
	done += if workspace:FindFirstChild("City") or workspace:FindFirstChild("World") then 1 else 0
	done += if player.Character and player.Character:FindFirstChild("HumanoidRootPart") then 1 else 0
	return done / 3
end
while os.clock() - started < MAX_SECONDS and (progress() < 1 or os.clock() - started < MIN_SECONDS) do
	TweenService:Create(bar, TweenInfo.new(0.25), { Size = UDim2.fromScale(math.max(progress(), 0.05), 1) }):Play()
	task.wait(0.25)
end
bar.Size = UDim2.fromScale(1, 1)
pulse:Cancel()
task.wait(0.2)
for _, d in back:GetDescendants() do
	if d:IsA("GuiObject") then
		TweenService:Create(d, TweenInfo.new(0.5), { BackgroundTransparency = 1 }):Play()
	end
	if d:IsA("TextLabel") then
		TweenService:Create(d, TweenInfo.new(0.5), { TextTransparency = 1 }):Play()
	elseif d:IsA("ImageLabel") then
		TweenService:Create(d, TweenInfo.new(0.5), { ImageTransparency = 1 }):Play()
	elseif d:IsA("UIStroke") then
		TweenService:Create(d, TweenInfo.new(0.5), { Transparency = 1 }):Play()
	end
end
TweenService:Create(back, TweenInfo.new(0.5), { BackgroundTransparency = 1 }):Play()
task.wait(0.6)
gui:Destroy()
