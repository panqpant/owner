-- A basic minimap of the big world: its roads (WorldMap, from art/map/world_minimap.py) drawn as lines, north up,
-- with the hubs and an arrow for you. Small at the left edge following you; EXPAND shows every road; X
-- hides it (MAP or the M key brings it back).

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make
local player = Players.LocalPlayer

local world = workspace:WaitForChild("World")
local origin = world:GetAttribute("Origin") :: Vector3
local centre = world:GetAttribute("Centre") :: Vector3
local extent = (centre.X - origin.X) * 2 -- the world is square, origin at its corner
local map = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("WorldMap"))
local SMALL, SMALL_ZOOM = 200, 0.6 -- the corner map's size (virtual px) and pixels per stud
local LEFT_Y = 285 -- its top on PC: under the HUD's last line (CHAIN), above the chat
local WIDTH = { motorway = 6, avenue = 4, street = 3, quay = 3, cobble = 3, lane = 2, alley = 2, trail = 2 }

local gui = make("ScreenGui", {
	Name = "Minimap",
	ResetOnSpawn = false,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = player:WaitForChild("PlayerGui"),
})
local root = Ui.root(gui)

local panel = Ui.card(root, UDim2.fromOffset(SMALL, SMALL), nil, C.dark)
local view = make("Frame", { -- clips the canvas to the card's rounded inside
	Size = UDim2.new(1, -8, 1, -8),
	Position = UDim2.fromOffset(4, 4),
	BackgroundColor3 = Color3.fromRGB(96, 160, 88),
	ClipsDescendants = true,
	Parent = panel,
}, { Ui.corner(12) })
local canvas = make("Frame", { BackgroundTransparency = 1, Parent = view })

-- roads: positions and lengths in canvas scale, so resizing the canvas rescales the whole map
local function uv(x: number, z: number): (number, number)
	return x / extent, z / extent
end
local x0, z0, x1, z1 = math.huge, math.huge, -math.huge, -math.huge -- the roads' bounds: what EXPAND fits
local drawn = 0
for _, road in map.roads do
	local p = road.p
	for k = 1, #p - 3, 2 do
		local ax, az = uv(p[k], p[k + 1])
		local bx, bz = uv(p[k + 2], p[k + 3])
		local dx, dz = bx - ax, bz - az
		make("Frame", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale((ax + bx) / 2, (az + bz) / 2),
			Size = UDim2.new(math.sqrt(dx * dx + dz * dz) + 2 / extent, 0, 0, WIDTH[road.k] or 2),
			Rotation = math.deg(math.atan2(dz, dx)),
			BackgroundColor3 = if road.k == "motorway"
				then C.gold
				elseif road.k == "trail" then C.creamDark
				else C.cream,
			BorderSizePixel = 0,
			ZIndex = if road.k == "motorway" then 2 else 1,
			Parent = canvas,
		})
		drawn += 1
		x0, z0 = math.min(x0, ax, bx), math.min(z0, az, bz)
		x1, z1 = math.max(x1, ax, bx), math.max(z1, az, bz)
	end
end
for _, h in map.hubs do -- hubs: the Wobble Works garages and plazas
	local u, v = uv(h.p[1], h.p[2])
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(u, v),
		Size = UDim2.fromOffset(12, 12),
		BackgroundColor3 = C.orange,
		ZIndex = 3,
		Parent = canvas,
	}, { Ui.corner(6), Ui.outline(2) })
end
local margin = 0.02
x0, z0, x1, z1 = x0 - margin, z0 - margin, x1 + margin, z1 + margin
local span = math.max(x1 - x0, z1 - z0)

local arrow = make("TextLabel", {
	AnchorPoint = Vector2.new(0.5, 0.5),
	Size = UDim2.fromOffset(22, 22),
	BackgroundTransparency = 1,
	Text = "▲",
	TextScaled = true,
	Font = Enum.Font.GothamBlack,
	TextColor3 = C.orange,
	ZIndex = 5,
	Parent = canvas,
}, { make("UIStroke", { Thickness = 2, Color = C.ink }) })

-- buttons: expand/shrink on the card, close on the card, MAP to reopen
local expandFace, expandHolder = Ui.button(panel, "EXPAND", C.blue, UDim2.fromOffset(84, 30))
local closeFace, closeHolder = Ui.button(panel, "X", C.red, UDim2.fromOffset(34, 30))
local openFace, openHolder = Ui.button(root, "MAP", C.blue, UDim2.fromOffset(70, 36))
openHolder.Visible = false

local big = false
local screenW, screenH = 1280, 720
local function layout()
	if big then
		local s = math.min(screenW - 120, screenH - 140)
		panel.Size = UDim2.fromOffset(s, s)
		panel.Position = UDim2.fromOffset((screenW - s) / 2, (screenH - s) / 2 + 20)
		local full = (s - 8) / span -- the canvas size that fits the roads' bounds in the view
		canvas.Size = UDim2.fromOffset(full, full)
		canvas.Position = UDim2.fromOffset(
			-x0 * full + ((s - 8) - (x1 - x0) * full) / 2,
			-z0 * full + ((s - 8) - (z1 - z0) * full) / 2
		)
	else
		panel.Size = UDim2.fromOffset(SMALL, SMALL)
		-- left, between the HUD and Roblox's chat window, which swallows clicks even when empty (over the map it left
		-- half the buttons dead); on touch the thumbstick has the left, so top-right
		panel.Position = if Ui.touch then UDim2.fromOffset(screenW - SMALL - 16, 56) else UDim2.fromOffset(16, LEFT_Y)
		canvas.Size = UDim2.fromOffset(extent * SMALL_ZOOM, extent * SMALL_ZOOM)
	end
	expandHolder.Position = UDim2.new(1, -128, 1, -40)
	closeHolder.Position = UDim2.new(1, -42, 1, -40)
	openHolder.Position = if Ui.touch then UDim2.fromOffset(screenW - 86, 56) else UDim2.fromOffset(16, LEFT_Y);
	(expandFace:FindFirstChildOfClass("TextLabel") :: TextLabel).Text = if big then "SMALL" else "EXPAND"
	gui.DisplayOrder = if big then 5 else 0 -- the big map over the HUD
end
Ui.onResize(function(w, h)
	screenW, screenH = w, h
	layout()
end)

local function setOpen(open: boolean)
	panel.Visible = open
	openHolder.Visible = not open
	if not open then
		big = false
		layout()
	end
end
expandFace.Activated:Connect(function()
	big = not big
	layout()
end)
closeFace.Activated:Connect(function()
	setOpen(false)
end)
openFace.Activated:Connect(function()
	setOpen(true)
end)
UserInputService.InputBegan:Connect(function(input, typing)
	if not typing and input.KeyCode == Enum.KeyCode.M then
		setOpen(not panel.Visible)
	end
end)

-- the tuning garage switches the HUD off while you're inside: the map goes with it
local hud = player.PlayerGui:WaitForChild("CourierHud") :: ScreenGui
hud:GetPropertyChangedSignal("Enabled"):Connect(function()
	gui.Enabled = hud.Enabled
end)

RunService.RenderStepped:Connect(function()
	if not panel.Visible then
		return
	end
	local character = player.Character
	local rootPart = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not rootPart then
		return
	end
	local p = rootPart.Position - origin
	local u, v = uv(p.X, p.Z)
	arrow.Position = UDim2.fromScale(u, v)
	local look = workspace.CurrentCamera.CFrame.LookVector
	arrow.Rotation = math.deg(math.atan2(look.X, -look.Z)) -- ▲ points up (north, -Z) at 0
	if not big then -- keep you in the middle of the corner map
		local s = extent * SMALL_ZOOM -- virtual px, like the offsets (AbsoluteSize is after the UI scale)
		canvas.Position = UDim2.new(0.5, -u * s, 0.5, -v * s)
	end
end)
print(`Minimap: {drawn} street segments`)
