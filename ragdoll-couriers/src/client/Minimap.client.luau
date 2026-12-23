-- The map: a real picture of the world from above (MapImages, drawn by art/map/world_map_image.py), north up. In the
-- corner it follows you and names where you are. Press it, or M, for the whole world: drag to look round, scroll or
-- pinch to zoom. It shows your delivery, the garages, the towns (and the level that opens each), time trials, the
-- sights and everyone else on the server. The corner map can be hidden; the MAP button brings it back.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Ui = require(script.Parent:WaitForChild("Ui"))
local Directions = require(script.Parent:WaitForChild("Directions"))
local C = Ui.colour
local make = Ui.make
local player = Players.LocalPlayer

local world = workspace:WaitForChild("World")
local origin = world:GetAttribute("Origin") :: Vector3
local Shared = ReplicatedStorage:WaitForChild("Shared")
local map = require(Shared:WaitForChild("WorldMap"))
local images = require(Shared:WaitForChild("MapImages"))
local trials = require(Shared:WaitForChild("WorldSecrets")).trials
local Config = require(Shared:WaitForChild("Config"))
local extent = map.extent :: number

local SMALL, SMALL_ZOOM = 200, 0.42 -- the corner map's size (virtual px) and its pixels per stud
local LEFT_Y = 285 -- its top on PC: under the HUD's last line (CHAIN), above the chat
local MAX_ZOOM = 1.6 -- pixels per stud, full map
local INK, ACCENT = Color3.fromRGB(12, 14, 20), Color3.fromRGB(255, 154, 46) -- as GarageMenu
local WHITE = Color3.new(1, 1, 1)
local function font(weight: Enum.FontWeight, italic: boolean?): Font
	local style = if italic then Enum.FontStyle.Italic else Enum.FontStyle.Normal
	return Font.new("rbxasset://fonts/families/GothamSSm.json", weight, style)
end
local function label(props: { [string]: any }): TextLabel
	props.BackgroundTransparency = props.BackgroundTransparency or 1
	props.FontFace = props.FontFace or font(Enum.FontWeight.Bold)
	props.TextColor3 = props.TextColor3 or WHITE
	return make("TextLabel", props)
end

local gui = make("ScreenGui", {
	Name = "Minimap",
	ResetOnSpawn = false,
	ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
	Parent = player:WaitForChild("PlayerGui"),
})
local root = Ui.root(gui)
local screenW, screenH = 1280, 720

---------------------------------------------------------------------------- a view of the map

-- A window on the map: the picture in tiles, and pins over it that keep their size at any zoom.
type Pin = { gui: GuiObject, x: number, z: number, min: number, max: number, clamp: boolean? }
type View = {
	frame: Frame,
	canvas: Frame,
	pins: { Pin },
	tiles: { { img: ImageLabel, id: string, col: number, row: number } },
	x: number, -- the world-local spot in the middle
	z: number,
	zoom: number, -- virtual px per stud
	w: number,
	h: number,
	line: { Frame }, -- the way to the drop-off
}
local GRID = #images.tiles
local function newView(parent: Instance): View
	local frame = make("Frame", {
		BackgroundColor3 = INK, -- the picture lies on a dark table: the land goes right to its edges
		BorderSizePixel = 0,
		ClipsDescendants = true,
		Parent = parent,
	})
	local canvas = make("Frame", { BackgroundTransparency = 1, Parent = frame })
	make("ImageLabel", {
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Image = images.all,
		Parent = canvas,
	})
	local tiles = {}
	for col, rows in images.tiles do
		for row, id in rows do
			local img = make("ImageLabel", {
				Position = UDim2.fromScale((col - 1) / GRID, (row - 1) / GRID),
				Size = UDim2.new(1 / GRID, 1, 1 / GRID, 1), -- a pixel over, so no seam shows
				BackgroundTransparency = 1,
				Image = "", -- set when it first comes into view
				ZIndex = 2,
				Parent = canvas,
			})
			table.insert(tiles, { img = img, id = id, col = col, row = row })
		end
	end
	return { frame = frame, canvas = canvas, pins = {}, tiles = tiles, x = 0, z = 0, zoom = 1, w = 1, h = 1, line = {} }
end

local function draw(v: View)
	local size = extent * v.zoom
	local left, top = v.w / 2 - v.x * v.zoom, v.h / 2 - v.z * v.zoom
	v.canvas.Size = UDim2.fromOffset(size, size)
	v.canvas.Position = UDim2.fromOffset(left, top)
	local cell = size / GRID
	for _, t in v.tiles do
		local x, y = left + (t.col - 1) * cell, top + (t.row - 1) * cell
		-- the detail only where it can be seen, and only once it beats the whole-world picture
		local seen = v.zoom > 0.16 and x < v.w and y < v.h and x + cell > 0 and y + cell > 0
		t.img.Visible = seen
		if seen and t.img.Image == "" then
			t.img.Image = t.id
		end
	end
	local used = 0
	local route = Directions.points
	for i = 2, #route do
		local a, b = route[i - 1], route[i]
		local ax, ay = left + a.X * v.zoom, top + a.Z * v.zoom
		local bx, by = left + b.X * v.zoom, top + b.Z * v.zoom
		if math.max(ax, bx) > 0 and math.max(ay, by) > 0 and math.min(ax, bx) < v.w and math.min(ay, by) < v.h then
			used += 1
			local s = v.line[used]
			if not s then
				s = make("Frame", {
					AnchorPoint = Vector2.new(0.5, 0.5),
					BackgroundColor3 = Color3.fromRGB(30, 200, 95),
					BorderSizePixel = 0,
					ZIndex = 4,
					Parent = v.frame,
				}, { make("UICorner", { CornerRadius = UDim.new(1, 0) }) })
				v.line[used] = s
			end
			local dx, dy = bx - ax, by - ay
			s.Size = UDim2.fromOffset(math.sqrt(dx * dx + dy * dy) + 6, 6)
			s.Position = UDim2.fromOffset((ax + bx) / 2, (ay + by) / 2)
			s.Rotation = math.deg(math.atan2(dy, dx))
			s.Visible = true
		end
	end
	for i = used + 1, #v.line do
		v.line[i].Visible = false
	end
	for _, p in v.pins do
		local x, y = left + p.x * v.zoom, top + p.z * v.zoom
		if p.clamp then -- your delivery: kept at the edge, pointing the way, when it's off the map
			local m = 12
			local dx, dy = x - v.w / 2, y - v.h / 2
			local k =
				math.min(1, (v.w / 2 - m) / math.max(math.abs(dx), 1e-3), (v.h / 2 - m) / math.max(math.abs(dy), 1e-3))
			x, y = v.w / 2 + dx * k, v.h / 2 + dy * k
		end
		p.gui.Position = UDim2.fromOffset(x, y)
		p.gui.Visible = v.zoom >= p.min and v.zoom < p.max and x > -80 and y > -40 and x < v.w + 80 and y < v.h + 40
	end
end

---------------------------------------------------------------------------- pins

local function dot(v: View, colour: Color3, size: number, z: number): Frame
	return make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Size = UDim2.fromOffset(size, size),
		BackgroundColor3 = colour,
		ZIndex = z,
		Parent = v.frame,
	}, { make("UICorner", { CornerRadius = UDim.new(1, 0) }), Ui.outline(2, WHITE) })
end
-- white text on a dark band (the Style Bible: never straight on the picture)
local function tag(v: View, text: string, size: number, z: number, back: Color3?): TextLabel
	return label({
		AnchorPoint = Vector2.new(0.5, 0.5),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = back or INK,
		BackgroundTransparency = 0.18,
		Text = text,
		TextSize = size,
		FontFace = font(Enum.FontWeight.Heavy, true),
		ZIndex = z,
		Parent = v.frame,
	}) :: TextLabel
end
local function padded(l: TextLabel): TextLabel
	make("UIPadding", {
		PaddingLeft = UDim.new(0, 8),
		PaddingRight = UDim.new(0, 8),
		PaddingTop = UDim.new(0, 3),
		PaddingBottom = UDim.new(0, 3),
		Parent = l,
	})
	Ui.corner(4).Parent = l
	return l
end
local function pin(v: View, g: GuiObject, x: number, z: number, min: number?, max: number?, clamp: boolean?): Pin
	local p: Pin = { gui = g, x = x, z = z, min = min or 0, max = max or math.huge, clamp = clamp }
	table.insert(v.pins, p)
	return p
end

local levelFor: { [string]: number } = {}
for _, d in Config.Districts do
	levelFor[d.name] = d.level
end

local areaTags: { { tag: TextLabel, name: string, level: number } } = {}
local function furnish(v: View, full: boolean): (Pin, Pin)
	for _, h in map.hubs do
		local badge = dot(v, ACCENT, if full then 26 else 18, 6)
		make("ImageLabel", {
			Size = UDim2.fromScale(0.8, 0.8),
			Position = UDim2.fromScale(0.1, 0.1),
			BackgroundTransparency = 1,
			Image = require(Shared.UiIcons).images.menu_garage,
			ZIndex = 7,
			Parent = badge,
		})
		pin(v, badge, h[2], h[3])
	end
	if full then
		for _, a in map.areas do
			local t = padded(tag(v, string.upper(a[1]), 15, 8))
			table.insert(areaTags, { tag = t, name = string.upper(a[1]), level = levelFor[a[4]] or 1 })
			pin(v, t, a[2], a[3], 0, 0.75)
		end
		for _, p in map.places do
			pin(v, dot(v, C.purple, 12, 5), p[2], p[3], 0.13)
			local t = padded(tag(v, p[1], 12, 7, C.purple))
			t.AnchorPoint = Vector2.new(0.5, 1.6)
			pin(v, t, p[2], p[3], 0.3)
		end
		for _, t in trials do
			pin(v, dot(v, C.green, 12, 5), t.a[1], t.a[3], 0.13)
			local l = padded(tag(v, `{t.n} time trial`, 12, 7, Ui.darker(C.green)))
			l.AnchorPoint = Vector2.new(0.5, 1.6)
			pin(v, l, t.a[1], t.a[3], 0.3)
		end
	end
	local drop = dot(v, C.red, if full then 24 else 18, 9)
	make("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(0.34, 0.34),
		BackgroundColor3 = WHITE,
		ZIndex = 10,
		Parent = drop,
	}, { make("UICorner", { CornerRadius = UDim.new(1, 0) }) })
	local you = label({
		AnchorPoint = Vector2.new(0.5, 0.5),
		Size = UDim2.fromOffset(if full then 30 else 24, if full then 30 else 24),
		Text = "▲",
		TextScaled = true,
		FontFace = font(Enum.FontWeight.Heavy),
		TextColor3 = ACCENT,
		ZIndex = 11,
		Parent = v.frame,
	})
	make("UIStroke", { Thickness = 2.5, Color = INK, Parent = you })
	return pin(v, drop, 0, 0, math.huge, nil, true), pin(v, you, 0, 0)
end

---------------------------------------------------------------------------- the corner map

local panel = make("Frame", {
	Name = "Corner",
	Size = UDim2.fromOffset(SMALL, SMALL + 28),
	BackgroundColor3 = INK,
	BorderSizePixel = 0,
	Parent = root,
}, { Ui.corner(6) })
local small = newView(panel)
small.frame.Position, small.frame.Size = UDim2.fromOffset(4, 4), UDim2.fromOffset(SMALL - 8, SMALL - 8)
small.w, small.h, small.zoom = SMALL - 8, SMALL - 8, SMALL_ZOOM
local smallDrop, smallYou = furnish(small, false)
make("Frame", { -- the orange line under it, as the garage menu's header
	Size = UDim2.new(1, 0, 0, 3),
	Position = UDim2.fromOffset(0, SMALL - 3),
	BackgroundColor3 = ACCENT,
	BorderSizePixel = 0,
	Parent = panel,
})
local where = label({
	Size = UDim2.new(1, -52, 0, 26),
	Position = UDim2.fromOffset(10, SMALL + 1),
	FontFace = font(Enum.FontWeight.Heavy, true),
	TextSize = 14,
	TextTruncate = Enum.TextTruncate.AtEnd,
	TextXAlignment = Enum.TextXAlignment.Left,
	Text = "",
	Parent = panel,
})
label({
	Size = UDim2.fromOffset(40, 26),
	Position = UDim2.new(1, -48, 0, SMALL + 1),
	TextSize = 13,
	TextColor3 = ACCENT,
	TextXAlignment = Enum.TextXAlignment.Right,
	Text = if Ui.touch then "MAP" else "[M]",
	Parent = panel,
})
local openBig = make("TextButton", {
	Size = UDim2.fromScale(1, 1),
	BackgroundTransparency = 1,
	Text = "",
	ZIndex = 20,
	Parent = panel,
})
local hide = make("TextButton", {
	Size = UDim2.fromOffset(34, 34),
	Position = UDim2.new(1, -38, 0, 4),
	BackgroundColor3 = INK,
	BackgroundTransparency = 0.25,
	Text = "–",
	FontFace = font(Enum.FontWeight.Heavy),
	TextSize = 20,
	TextColor3 = WHITE,
	ZIndex = 21,
	Parent = panel,
}, { Ui.corner(6) })
local show = make("TextButton", {
	Size = UDim2.fromOffset(76, 40),
	BackgroundColor3 = INK,
	Text = "MAP",
	FontFace = font(Enum.FontWeight.Heavy, true),
	TextSize = 16,
	TextColor3 = ACCENT,
	Visible = false,
	Parent = root,
}, { Ui.corner(6) })

---------------------------------------------------------------------------- the whole map

local big = make("Frame", {
	Name = "Full",
	Size = UDim2.new(1, 0, 1, 80), -- up behind Roblox's top bar too
	Position = UDim2.fromOffset(0, -80),
	BackgroundColor3 = INK,
	BorderSizePixel = 0,
	Active = true, -- swallows clicks, so nothing behind it reacts
	Visible = false,
	ZIndex = 30,
	Parent = root,
})
local full = newView(big)
full.frame.Position = UDim2.fromOffset(0, 80)
local fullDrop, fullYou = furnish(full, true)

local head = make("Frame", {
	Size = UDim2.fromOffset(330, 84),
	Position = UDim2.fromOffset(20, 96),
	BackgroundColor3 = INK,
	BorderSizePixel = 0,
	ZIndex = 40,
	Parent = big,
})
make("Frame", {
	Size = UDim2.new(1, 0, 0, 4),
	Position = UDim2.new(0, 0, 1, -4),
	BackgroundColor3 = ACCENT,
	BorderSizePixel = 0,
	ZIndex = 41,
	Parent = head,
})
label({
	Size = UDim2.new(1, -36, 0, 44),
	Position = UDim2.fromOffset(18, 8),
	Text = "MAP",
	FontFace = font(Enum.FontWeight.Heavy, true),
	TextSize = 38,
	TextXAlignment = Enum.TextXAlignment.Left,
	ZIndex = 41,
	Parent = head,
})
local subtitle = label({
	Size = UDim2.new(1, -36, 0, 18),
	Position = UDim2.fromOffset(19, 54),
	Text = "",
	TextSize = 13,
	TextColor3 = ACCENT,
	TextXAlignment = Enum.TextXAlignment.Left,
	ZIndex = 41,
	Parent = head,
})
local legend = make("Frame", {
	Size = UDim2.fromOffset(330, 0),
	Position = UDim2.fromOffset(20, 184),
	AutomaticSize = Enum.AutomaticSize.Y,
	BackgroundTransparency = 1,
	ZIndex = 40,
	Parent = big,
}, { make("UIListLayout", { Padding = UDim.new(0, 2), SortOrder = Enum.SortOrder.LayoutOrder }) })
local dropRow: Frame? = nil
for k, row in
	{
		{ ACCENT, "You", "▲" },
		{ C.red, "Your delivery" },
		{ ACCENT, "Wobble Works garage" },
		{ C.green, "Time trial" },
		{ C.purple, "Sight" },
		{ C.blue, "Other couriers" },
	}
do
	local r = make("Frame", {
		Size = UDim2.new(1, 0, 0, 30),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.22,
		BorderSizePixel = 0,
		LayoutOrder = k,
		ZIndex = 40,
		Parent = legend,
	})
	label({
		Size = UDim2.fromOffset(18, 18),
		Position = UDim2.fromOffset(18, 6),
		Text = row[3] or "●",
		TextScaled = true,
		TextColor3 = row[1],
		ZIndex = 41,
		Parent = r,
	})
	label({
		Name = "Text",
		Size = UDim2.new(1, -60, 1, 0),
		Position = UDim2.fromOffset(48, 0),
		Text = row[2],
		TextSize = 15,
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 41,
		Parent = r,
	})
	if k == 2 then
		dropRow = r
	end
end
local hint = label({
	AnchorPoint = Vector2.new(0.5, 1),
	Position = UDim2.new(0.5, 0, 1, -16),
	Size = UDim2.fromOffset(if Ui.touch then 320 else 460, 34),
	BackgroundColor3 = INK,
	BackgroundTransparency = 0.18,
	Text = if Ui.touch then "Drag to move    Pinch to zoom" else "Drag to move    Scroll to zoom    M to close",
	TextSize = 14,
	ZIndex = 40,
	Parent = big,
})
Ui.corner(4).Parent = hint

local function key(text: string, order: number): TextButton
	return make("TextButton", {
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -20, 0, 96 + order * 60),
		Size = UDim2.fromOffset(54, 54),
		BackgroundColor3 = INK,
		Text = text,
		FontFace = font(Enum.FontWeight.Heavy),
		TextSize = 28,
		TextColor3 = WHITE,
		ZIndex = 40,
		Parent = big,
	}, { Ui.corner(6) })
end
local closeKey, inKey, outKey, meKey = key("X", 0), key("+", 1), key("–", 2), key("◎", 3)
meKey.TextColor3 = ACCENT

---------------------------------------------------------------------------- moving about

local target = { x = 0, z = 0, zoom = 1 } -- the full map glides to this
local function fitZoom(): number
	return math.min(full.w, full.h) / extent
end
local function limit()
	target.zoom = math.clamp(target.zoom, fitZoom(), MAX_ZOOM)
	local halfW, halfH = full.w / 2 / target.zoom, full.h / 2 / target.zoom
	target.x = if halfW * 2 >= extent then extent / 2 else math.clamp(target.x, halfW, extent - halfW)
	target.z = if halfH * 2 >= extent then extent / 2 else math.clamp(target.z, halfH, extent - halfH)
end
-- zoom by `factor`, keeping what's under (px, py: virtual px from the view's middle) where it is
local function zoomBy(factor: number, px: number, py: number)
	local before = target.zoom
	target.zoom = math.clamp(before * factor, fitZoom(), MAX_ZOOM)
	target.x += px / before - px / target.zoom
	target.z += py / before - py / target.zoom
	limit()
end

local function here(): (number?, number?)
	local character = player.Character
	local rootPart = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not rootPart then
		return nil, nil
	end
	local p = rootPart.Position - origin
	return p.X, p.Z
end

local function layout()
	full.w, full.h = screenW, screenH
	full.frame.Size = UDim2.fromOffset(screenW, screenH)
	-- left, between the HUD and Roblox's chat window, which swallows clicks even when empty; on touch the thumbstick
	-- has the left, so top-right
	local at = if Ui.touch then UDim2.fromOffset(screenW - SMALL - 16, 56) else UDim2.fromOffset(16, LEFT_Y)
	panel.Position = at
	show.Position = if Ui.touch then UDim2.fromOffset(screenW - 92, 56) else at
	legend.Visible = screenH > 560 -- a small phone has no room for it
	limit()
end
Ui.onResize(function(w, h)
	screenW, screenH = w, h
	layout()
end)

local cornerShown = true
local function setBig(open: boolean)
	big.Visible = open
	panel.Visible = cornerShown and not open
	show.Visible = not cornerShown and not open
	gui.DisplayOrder = if open then 20 else 0 -- the whole map over the HUD and the tips
	if open then
		-- open on you, close enough to read, then glide out: you never lose where you were
		local x, z = here()
		full.x, full.z, full.zoom = x or extent / 2, z or extent / 2, SMALL_ZOOM
		target.x, target.z, target.zoom = full.x, full.z, math.max(fitZoom() * 1.5, 0.17)
		limit()
		local level = player:GetAttribute("Level") or 1
		for _, a in areaTags do
			local locked = level < a.level
			a.tag.Text = if locked then `{a.name}  ·  LEVEL {a.level}` else a.name
			a.tag.TextTransparency = if locked then 0.25 else 0
		end
	end
end
openBig.Activated:Connect(function()
	setBig(true)
end)
closeKey.Activated:Connect(function()
	setBig(false)
end)
hide.Activated:Connect(function()
	cornerShown = false
	setBig(false)
end)
show.Activated:Connect(function()
	cornerShown = true
	setBig(false)
end)
inKey.Activated:Connect(function()
	zoomBy(1.6, 0, 0)
end)
outKey.Activated:Connect(function()
	zoomBy(1 / 1.6, 0, 0)
end)
meKey.Activated:Connect(function()
	local x, z = here()
	if x and z then
		target.x, target.z, target.zoom = x, z, math.max(target.zoom, 0.45)
		limit()
	end
end)
UserInputService.InputBegan:Connect(function(input, typing)
	if not typing and (input.KeyCode == Enum.KeyCode.M or input.KeyCode == Enum.KeyCode.ButtonY) then
		setBig(not big.Visible)
	elseif big.Visible and (input.KeyCode == Enum.KeyCode.ButtonB or input.KeyCode == Enum.KeyCode.Backspace) then
		setBig(false)
	end
end)

local dragging: Vector3? = nil
full.frame.Active = true
full.frame.InputBegan:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
		dragging = input.Position
	end
end)
UserInputService.InputEnded:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
		dragging = nil
	end
end)
local function scaleNow(): number -- real px per virtual px
	return if screenW > 0 then gui.AbsoluteSize.X / screenW else 1
end
local pinching = false
UserInputService.InputChanged:Connect(function(input)
	if not big.Visible then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseWheel then
		local middle = full.frame.AbsolutePosition + full.frame.AbsoluteSize / 2
		local s = scaleNow()
		zoomBy(1.25 ^ input.Position.Z, (input.Position.X - middle.X) / s, (input.Position.Y - middle.Y) / s)
	elseif
		dragging
		and not pinching
		and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch)
	then
		local d = (input.Position - dragging :: Vector3) / scaleNow() / full.zoom
		dragging = input.Position
		target.x -= d.X
		target.z -= d.Y
		limit()
		full.x, full.z = target.x, target.z -- under the finger, no lag
	end
end)
local pinchFrom = 1
UserInputService.TouchPinch:Connect(function(_, scale, _, state)
	if not big.Visible then
		return
	end
	if state == Enum.UserInputState.Begin then
		pinchFrom, pinching = target.zoom, true
	elseif state == Enum.UserInputState.Change then
		target.zoom = pinchFrom * scale
		limit()
	else
		pinching, dragging = false, nil
	end
end)

---------------------------------------------------------------------------- what's going on

local drop: Vector3? = nil
local dropLabel = ""
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
remote.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Job" then
		drop, dropLabel = data.zonePos, data.label
	elseif kind == "Stop" then
		drop = data.zonePos
	elseif kind == "Delivered" or kind == "Lost" or kind == "Offers" then
		drop = nil
	end
end)

-- the other couriers: a blue dot each, on both maps
local others: { [Player]: { Pin } } = {}
local function forget(p: Player)
	for _, q in others[p] or {} do
		q.gui:Destroy()
		for _, v in { small, full } do
			local at = table.find(v.pins, q)
			if at then
				table.remove(v.pins, at)
			end
		end
	end
	others[p] = nil
end
Players.PlayerRemoving:Connect(forget)

local function areaAt(x: number, z: number): string
	local best, name = math.huge, "Countryside"
	for _, a in map.areas do
		local d = math.sqrt((a[2] - x) ^ 2 + (a[3] - z) ^ 2) - a[5]
		if d < 160 and d < best then
			best, name = d, a[1]
		end
	end
	return name
end

-- the tuning garage switches the HUD off while you're inside: the map goes with it
local hud = player.PlayerGui:WaitForChild("CourierHud") :: ScreenGui
hud:GetPropertyChangedSignal("Enabled"):Connect(function()
	gui.Enabled = hud.Enabled
end)

layout()
local slowAt = 0
RunService.RenderStepped:Connect(function(dt)
	if not (panel.Visible or big.Visible) then
		return
	end
	local x, z = here()
	if not x or not z then
		return
	end
	local look = workspace.CurrentCamera.CFrame.LookVector
	local facing = math.deg(math.atan2(look.X, -look.Z)) -- ▲ points up (north, -Z) at 0
	for _, y in { smallYou, fullYou } do
		y.x, y.z, y.gui.Rotation = x, z, facing
	end
	for _, d in { smallDrop, fullDrop } do
		d.min = if drop then 0 else math.huge
		if drop then
			d.x, d.z = drop.X - origin.X, drop.Z - origin.Z
		end
	end
	if os.clock() > slowAt then
		slowAt = os.clock() + 0.5
		local area = areaAt(x, z)
		player:SetAttribute("Area", area) -- Audio: what it sounds like here
		where.Text = string.upper(area)
		subtitle.Text = `NOW IN {where.Text}`
		if dropRow then
			local far = if drop
				then ` · {math.floor((Vector3.new(drop.X - origin.X - x, 0, drop.Z - origin.Z - z)).Magnitude / 3.6)} m`
				else ""
			(dropRow:FindFirstChild("Text") :: TextLabel).Text = if drop then dropLabel .. far else "No delivery yet"
		end
		for _, p in Players:GetPlayers() do
			local at = p.Character and p.Character:GetPivot().Position
			if p ~= player and at then
				if not others[p] then
					others[p] =
						{ pin(small, dot(small, C.blue, 12, 8), 0, 0), pin(full, dot(full, C.blue, 14, 8), 0, 0) }
				end
				for _, q in others[p] do
					q.x, q.z = at.X - origin.X, at.Z - origin.Z
				end
			end
		end
	end
	if panel.Visible then
		small.x, small.z = x, z
		draw(small)
	end
	if big.Visible then
		local k = 1 - math.exp(-dt * 9)
		full.x += (target.x - full.x) * k
		full.z += (target.z - full.z) * k
		full.zoom += (target.zoom - full.zoom) * k
		draw(full)
	end
end)
