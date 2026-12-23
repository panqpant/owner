-- The game's look, in one place (the tuning garage's: vault, Style Bible): dark flat panels, heavy italic headings, an orange
-- accent, rarity colours. Every screen but the tuning garage is built from these.
--
-- Everything is laid out on a virtual 1280 x 720 screen and scaled to fit the real one (phones included).

local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ItemIcons = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("ItemIcons"))
local UiIcons = require(ReplicatedStorage.Shared:WaitForChild("UiIcons"))

local Ui = {}
Ui.onClick = nil :: (() -> ())? -- set by the client: the click sound
-- Phones and tablets (no keyboard): bigger UI and thumb buttons.
Ui.touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
local resized: { (number, number) -> () } = {}
local size: Vector2? = nil
-- The virtual screen's height now (720 on a PC, about 550 to 600 on a phone).
function Ui.height(): number
	return if size then size.Y else 720
end
-- Calls `fn(width, height)` with the virtual screen size now and whenever it changes.
function Ui.onResize(fn: (number, number) -> ())
	table.insert(resized, fn)
	if size then
		fn(size.X, size.Y)
	end
end

Ui.colour = {
	panel = Color3.fromRGB(24, 28, 39), -- cards
	raised = Color3.fromRGB(37, 43, 58), -- rows and tiles on a card
	line = Color3.fromRGB(58, 66, 86), -- hairlines round them
	ink = Color3.fromRGB(12, 14, 20), -- the darkest: headers, outlines on the 3D world
	text = Color3.fromRGB(244, 246, 250),
	muted = Color3.fromRGB(150, 160, 182),
	gold = Color3.fromRGB(255, 210, 63),
	green = Color3.fromRGB(67, 190, 92),
	blue = Color3.fromRGB(58, 123, 240),
	red = Color3.fromRGB(232, 68, 58),
	orange = Color3.fromRGB(255, 154, 46),
	pink = Color3.fromRGB(232, 68, 140),
	purple = Color3.fromRGB(139, 92, 246),
	teal = Color3.fromRGB(45, 180, 160),
	grey = Color3.fromRGB(150, 150, 160),
	dark = Color3.fromRGB(16, 19, 27),
}
local C = Ui.colour

Ui.rarity = {
	Common = Color3.fromRGB(120, 130, 145),
	Uncommon = Color3.fromRGB(67, 184, 92),
	Rare = Color3.fromRGB(58, 123, 240),
	Epic = Color3.fromRGB(139, 92, 246),
	Legendary = Color3.fromRGB(255, 154, 46),
	Mythic = Color3.fromRGB(232, 68, 140),
}

function Ui.make(class: string, props: { [string]: any }, children: { Instance }?): any
	local inst = Instance.new(class)
	for k, v in props do
		if k ~= "Parent" then
			(inst :: any)[k] = v
		end
	end
	for _, child in children or {} do
		child.Parent = inst
	end
	inst.Parent = props.Parent
	return inst
end
local make = Ui.make
local WHITE = Color3.new(1, 1, 1)

-- The type: heavy italic caps for headings, bold for the rest (as the tuning garage).
function Ui.font(weight: Enum.FontWeight, italic: boolean?): Font
	local style = if italic then Enum.FontStyle.Italic else Enum.FontStyle.Normal
	return Font.new("rbxasset://fonts/families/GothamSSm.json", weight, style)
end

-- Square-ish corners throughout; only true circles (r at least 18: badges, dots) stay round.
function Ui.corner(r: number): UICorner
	return make("UICorner", { CornerRadius = UDim.new(0, if r >= 18 then r else math.min(r, 6)) })
end

function Ui.outline(t: number?, colour: Color3?): UIStroke
	return make("UIStroke", {
		Thickness = math.max(1, (t or 3) * 0.5),
		Color = colour or C.line,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		LineJoinMode = Enum.LineJoinMode.Round,
	})
end

function Ui.pad(px: number): UIPadding
	local u = UDim.new(0, px)
	return make("UIPadding", { PaddingTop = u, PaddingBottom = u, PaddingLeft = u, PaddingRight = u })
end

function Ui.darker(c: Color3, f: number?): Color3
	local h, s, v = c:ToHSV()
	return Color3.fromHSV(h, math.min(1, s * 1.05), v * (f or 0.72))
end

-- Text. `plain`: body text on a panel; otherwise a heading, or words over the 3D world (a thin dark edge keeps it
-- readable there).
function Ui.text(props: { [string]: any }, plain: boolean?): TextLabel
	props.BackgroundTransparency = props.BackgroundTransparency or 1
	if not props.Font then
		props.FontFace = props.FontFace
			or Ui.font(if plain then Enum.FontWeight.Bold else Enum.FontWeight.Heavy, not plain)
	end
	props.TextColor3 = props.TextColor3 or C.text
	props.TextScaled = if props.TextScaled == nil then true else props.TextScaled
	local thickness = props.Stroke or 2
	props.Stroke = nil -- ours, not a TextLabel property
	local label = make("TextLabel", props)
	if not plain then
		make("UIStroke", {
			Thickness = thickness * 0.6,
			Color = C.ink,
			Transparency = 0.15,
			LineJoinMode = Enum.LineJoinMode.Round,
			Parent = label,
		})
	end
	return label
end

-- A flat button: brighter under the pointer, darker when pressed. Returns the TextButton (connect .Activated) and its
-- holder frame (position/size that).
function Ui.button(parent: Instance, label: string, colour: Color3, size: UDim2, pos: UDim2?): (TextButton, Frame)
	local holder = make("Frame", {
		Size = size,
		Position = pos or UDim2.new(),
		BackgroundColor3 = Ui.darker(colour, 0.6),
		Parent = parent,
	}, { Ui.corner(6) })
	local face = make("TextButton", {
		Size = UDim2.new(1, 0, 1, -3), -- a sliver of the darker holder shows: the edge you press
		BackgroundColor3 = colour,
		AutoButtonColor = false,
		Text = "",
		Parent = holder,
	}, {
		Ui.corner(6),
		make("UIGradient", { Rotation = 90, Color = ColorSequence.new(WHITE, Color3.fromRGB(214, 214, 224)) }),
	})
	Ui.text({
		Size = UDim2.new(1, -20, 0.52, 0),
		Position = UDim2.new(0, 10, 0.24, 0),
		Text = label,
		Stroke = 1,
		Parent = face,
	})
	local shade = make("Frame", { -- light on hover, dark on press
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = WHITE,
		BackgroundTransparency = 1,
		ZIndex = 2,
		Parent = face,
	}, { Ui.corner(6) })
	local function tint(colour3: Color3, transparency: number)
		shade.BackgroundColor3 = colour3
		TweenService:Create(shade, TweenInfo.new(0.12), { BackgroundTransparency = transparency }):Play()
	end
	face.MouseEnter:Connect(function()
		if face.Interactable then
			tint(WHITE, 0.85)
		end
	end)
	face.MouseLeave:Connect(function()
		tint(WHITE, 1)
	end)
	face.MouseButton1Down:Connect(function()
		tint(C.ink, 0.75)
		if Ui.onClick and face.Interactable then
			Ui.onClick()
		end
	end)
	face.MouseButton1Up:Connect(function()
		tint(WHITE, 1)
	end)
	return face, holder
end

-- Greys a button out (and stops it reacting) without removing it.
function Ui.disable(face: TextButton, label: string?)
	face.Active = false
	face.Interactable = false
	face.BackgroundColor3 = C.raised;
	(face.Parent :: Frame).BackgroundColor3 = C.panel;
	(face:FindFirstChildOfClass("TextLabel") :: TextLabel).TextColor3 = C.muted
	if label then
		(face:FindFirstChildOfClass("TextLabel") :: TextLabel).Text = label
	end
end

-- A dark card with a hairline round it.
function Ui.card(parent: Instance, size: UDim2, pos: UDim2?, colour: Color3?): Frame
	return make("Frame", {
		Size = size,
		Position = pos or UDim2.new(),
		BackgroundColor3 = colour or C.panel,
		Parent = parent,
	}, { Ui.corner(6), Ui.outline(2) })
end

-- A small coloured tag ("FRAGILE", "RIDING"...). Grows to fit its text.
function Ui.pill(parent: Instance, label: string, colour: Color3, height: number?): Frame
	local h = height or 22
	local f = make("Frame", {
		Size = UDim2.fromOffset(0, h),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = colour,
		Parent = parent,
	}, { Ui.corner(4) })
	make("UIPadding", { PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8), Parent = f })
	local t = Ui.text({
		Size = UDim2.fromOffset(0, h - 4),
		Position = UDim2.fromOffset(0, 2),
		AutomaticSize = Enum.AutomaticSize.X,
		TextScaled = false,
		TextSize = h - 9,
		Text = label,
		Parent = f,
		Stroke = 1.5,
	})
	t.LayoutOrder = 1
	return f
end

-- A row that lays its children out left to right (for pills).
function Ui.row(parent: Instance, size: UDim2, pos: UDim2, centred: boolean?): Frame
	local f = make("Frame", { Size = size, Position = pos, BackgroundTransparency = 1, Parent = parent })
	make("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = if centred then Enum.HorizontalAlignment.Center else Enum.HorizontalAlignment.Left,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		Padding = UDim.new(0, 6),
		SortOrder = Enum.SortOrder.LayoutOrder,
		Parent = f,
	})
	return f
end

-- A coin: gold disc with a darker rim.
function Ui.coin(parent: Instance, size: number, pos: UDim2): Frame
	local c = make("Frame", {
		Size = UDim2.fromOffset(size, size),
		Position = pos,
		BackgroundColor3 = C.gold,
		Parent = parent,
	}, { Ui.corner(size), Ui.outline(2) })
	make("Frame", {
		Size = UDim2.fromScale(0.56, 0.56),
		Position = UDim2.fromScale(0.22, 0.22),
		BackgroundColor3 = Color3.fromRGB(255, 232, 140),
		Parent = c,
	}, { Ui.corner(size) })
	return c
end

-- A progress bar. Returns the fill (set its Size X scale) and the label on top.
function Ui.bar(parent: Instance, size: UDim2, pos: UDim2, colour: Color3): (Frame, TextLabel)
	local back = make("Frame", { Size = size, Position = pos, BackgroundColor3 = C.dark, Parent = parent }, {
		Ui.corner(10),
		Ui.outline(2),
	})
	local fill = make("Frame", { Size = UDim2.fromScale(0, 1), BackgroundColor3 = colour, Parent = back }, {
		Ui.corner(10),
	})
	local label = Ui.text({
		Size = UDim2.fromScale(1, 0.9),
		Position = UDim2.fromScale(0, 0.05),
		Text = "",
		ZIndex = 2,
		Parent = back,
	})
	return fill, label
end

-- An item's icon from the uploaded sheets, or (until they're uploaded) a rarity tile with its initial.
-- `hidden` draws a black silhouette (an item you haven't delivered yet).
function Ui.itemIcon(
	parent: Instance,
	itemId: number,
	name: string,
	colour: Color3,
	size: UDim2,
	pos: UDim2,
	hidden: boolean?
)
	local sheet, offset = ItemIcons.get(itemId)
	if sheet and offset then
		return make("ImageLabel", {
			Size = size,
			Position = pos,
			BackgroundTransparency = 1,
			Image = sheet,
			ImageRectOffset = offset,
			ImageRectSize = Vector2.new(ItemIcons.CELL, ItemIcons.CELL),
			ImageColor3 = if hidden then Color3.new(0, 0, 0) else Color3.new(1, 1, 1),
			ScaleType = Enum.ScaleType.Fit,
			Parent = parent,
		})
	end
	local tile = make("Frame", {
		Size = size,
		Position = pos,
		BackgroundColor3 = if hidden then C.dark else colour,
		Parent = parent,
	}, { Ui.corner(12), Ui.outline(2), make("UIAspectRatioConstraint", {}) })
	Ui.text({
		Size = UDim2.fromScale(0.7, 0.7),
		Position = UDim2.fromScale(0.15, 0.15),
		Text = if hidden then "?" else string.upper(string.sub(name, 1, 1)),
		Parent = tile,
	})
	return tile
end

-- A UI picture (src/shared/UiIcons.luau), or until it's uploaded a coloured tile with `letter`
-- (or nothing, if no letter is given).
function Ui.icon(parent: Instance, name: string?, size: UDim2, pos: UDim2, letter: string?, colour: Color3?): GuiObject?
	local id = UiIcons.get(name)
	if id then
		return make("ImageLabel", {
			Size = size,
			Position = pos,
			BackgroundTransparency = 1,
			Image = id,
			ScaleType = Enum.ScaleType.Fit,
			Parent = parent,
		})
	end
	if not letter then
		return nil
	end
	local tile = make("Frame", { Size = size, Position = pos, BackgroundColor3 = colour or C.grey, Parent = parent }, {
		Ui.corner(12),
		Ui.outline(2),
		make("UIAspectRatioConstraint", {}),
	})
	Ui.text({ Size = UDim2.fromScale(0.7, 0.7), Position = UDim2.fromScale(0.15, 0.15), Text = letter, Parent = tile })
	return tile
end

-- Pops something in with a little overshoot.
function Ui.pop(obj: GuiObject, seconds: number?)
	local scale = obj:FindFirstChildOfClass("UIScale") or make("UIScale", { Parent = obj })
	scale.Scale = 0.6
	TweenService:Create(scale, TweenInfo.new(seconds or 0.25, Enum.EasingStyle.Back), { Scale = 1 }):Play()
end

-- The root everything sits in: a virtual 1280 x 720 screen scaled to fit the real one.
function Ui.root(gui: ScreenGui): Frame
	local root = make("Frame", { Name = "Root", BackgroundTransparency = 1, Parent = gui })
	local scale = make("UIScale", { Parent = root })
	local camera = workspace.CurrentCamera
	local function fit()
		-- the gui's own size: below Roblox's top bar unless IgnoreGuiInset (the camera's viewport includes the bar)
		local vp = if gui.AbsoluteSize.Y > 0 then gui.AbsoluteSize else camera.ViewportSize
		-- On touch screens fit the width, not the height: on a landscape phone that's ~25% bigger, so
		-- buttons stay thumb-sized; menus taller than the screen scroll (see Ui.screen).
		local s = math.clamp(if Ui.touch then vp.X / 1280 else math.min(vp.X / 1280, vp.Y / 720), 0.45, 1.4)
		scale.Scale = s
		root.Size = UDim2.fromScale(1 / s, 1 / s)
		size = Vector2.new(vp.X / s, vp.Y / s)
		for _, fn in resized do
			fn(vp.X / s, vp.Y / s)
		end
	end
	fit()
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	return root
end

-- A full-screen menu with a dimmed backdrop, a big title and a close button. Only one is open at a time.
local current: Frame? = nil
local lid: Frame? = nil -- carries the backdrop on behind Roblox's top bar and a phone's notch, which the HUD stops short of
local onClosed: (() -> ())? = nil
-- the world behind an open menu is blurred, so the menu reads clearly (removed once no menu is open)
local Lighting = game:GetService("Lighting")
local function blur(on: boolean)
	local b = Lighting:FindFirstChild("MenuBlur") :: BlurEffect?
	if on and not b then
		b = make("BlurEffect", { Name = "MenuBlur", Size = 0, Parent = Lighting })
	end
	if b then
		TweenService:Create(b, TweenInfo.new(0.2), { Size = if on then 14 else 0 }):Play()
	end
end
function Ui.close()
	if current then
		current:Destroy()
		current = nil
		task.defer(function()
			if not current then -- not just swapped for another menu
				if lid then
					lid.Visible = false
				end
				blur(false)
			end
		end)
	end
	local f = onClosed
	onClosed = nil
	if f then
		f()
	end
end
function Ui.isOpen(): boolean
	return current ~= nil
end
function Ui.screen(root: Instance, title: string, titleColour: Color3?, closed: (() -> ())?, noClose: boolean?): Frame
	onClosed = nil -- swapping one screen for another isn't "closing" it
	Ui.close()
	lid = lid
		or make("Frame", {
			Size = UDim2.new(1, 800, 1, 800), -- past every edge: the notch side of a phone too
			Position = UDim2.fromOffset(-400, -400),
			BackgroundColor3 = Color3.fromRGB(12, 14, 22),
			BorderSizePixel = 0,
			ZIndex = 5,
			Parent = root,
		}, {
			-- the city behind every menu, turned down so the cards stand out (it was a black screen)
			make("ImageLabel", {
				Size = UDim2.new(1, -800, 1, -700),
				Position = UDim2.fromOffset(400, 300),
				BackgroundTransparency = 1,
				Image = "rbxassetid://83608612329234", -- the loading screen's picture
				ImageColor3 = Color3.fromRGB(105, 112, 140),
				ScaleType = Enum.ScaleType.Crop,
				ZIndex = 5,
			}),
		});
	(lid :: Frame).Visible = true
	local s = make("ScrollingFrame", {
		Name = "Screen",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(1, 0, 0, 720), -- every menu is laid out on 720 high: shorter screens scroll
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 8,
		BorderSizePixel = 0,
		BackgroundTransparency = 1,
		Active = true, -- swallows clicks, so nothing behind the menu reacts
		ZIndex = 5,
		Parent = root,
	})
	current, onClosed = s, closed
	blur(true)
	local accent = titleColour or C.gold
	-- the header: a dark band right across, the title in heavy italics over an accent line (as the tuning garage)
	local band = make("Frame", {
		Size = UDim2.new(1, 0, 0, 74),
		BackgroundColor3 = C.ink,
		BorderSizePixel = 0,
		Visible = title ~= "", -- the result card has its own heading
		Parent = s,
	}, {
		make("UIGradient", {
			Color = ColorSequence.new(Color3.fromRGB(235, 240, 255), Color3.fromRGB(140, 146, 165)),
			Rotation = 90,
		}),
	})
	make("Frame", {
		Size = UDim2.new(1, 0, 0, 3),
		Position = UDim2.new(0, 0, 0, 74),
		BackgroundColor3 = accent,
		BorderSizePixel = 0,
		Visible = title ~= "",
		Parent = s,
	})
	local titleLabel = Ui.text({
		Size = UDim2.fromOffset(700, 44),
		Position = UDim2.new(0.5, -460, 0, 15),
		Text = title,
		TextXAlignment = Enum.TextXAlignment.Left,
		Stroke = 1,
		Visible = title ~= "",
		Parent = s,
	})
	-- the game's logo at the left end, inside the header, so it never covers the HUD or a menu's content
	Ui.icon(band, "logo", UDim2.fromOffset(120, 56), UDim2.new(0.5, -600, 0, 9))
	-- it slides in, no bounce
	titleLabel.Position -= UDim2.fromOffset(40, 0)
	TweenService
		:Create(titleLabel, TweenInfo.new(0.35, Enum.EasingStyle.Quint), { Position = UDim2.new(0.5, -460, 0, 15) })
		:Play()
	if not noClose then
		-- short of the right end: Roblox's player list sits over that corner and grows with the server
		local x = Ui.button(s, "X", C.red, UDim2.fromOffset(50, 50), UDim2.new(0.5, 370, 0, 12))
		x.Activated:Connect(Ui.close)
	end
	return s
end

return Ui
