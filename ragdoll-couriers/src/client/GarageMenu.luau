--!strict
-- The tuning garage's menu: a list menu in the style of big-budget console games (our own design). It has a
-- branded header, a page title with a position counter, rows you move through (the focused row is inverted to
-- white), colour chips, coin prices or an EQUIPPED tick on the right, a details box for the focused row, and
-- button hints. Pages stack: selecting a row can open another page, and Back returns.
-- Keyboard (arrows or W/S, Enter, Backspace), gamepad (D-pad or stick, A, B), mouse (hover, click, wheel) and
-- touch (tap; the header's back arrow) all work. Garage.luau builds the pages; this only draws and navigates.

local ContextActionService = game:GetService("ContextActionService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Ui = require(script.Parent:WaitForChild("Ui"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local make = Ui.make

export type Item = {
	label: string,
	right: string?, -- price or state text on the right
	coin: boolean?, -- draw a coin before `right` (a price)
	equipped: boolean?, -- the tick: what you're wearing
	locked: boolean?, -- dimmed; selecting it only buzzes
	chip: Color3?, -- a colour swatch before the label
	rainbow: boolean?, -- the chip is a rainbow
	pips: { number }?, -- { filled, total }: level pips on the right
	detail: string?, -- the details box while focused
	focus: (() -> ())?, -- on focus (try it on, move the camera)
	select: (() -> ())?,
}
export type Page = {
	title: string,
	items: () -> { Item },
	enter: (() -> ())?, -- when shown (pushed, or returned to)
	index: number?,
}

local WIDTH, ROW, ROWS = 420, 40, 9
local INK = Color3.fromRGB(12, 14, 20)
local ACCENT = Color3.fromRGB(255, 154, 46) -- the workshop's orange
local GLASS = 0.22 -- row background transparency
local function font(weight: Enum.FontWeight, italic: boolean?): Font
	return Font.new(
		"rbxasset://fonts/families/GothamSSm.json",
		weight,
		if italic then Enum.FontStyle.Italic else Enum.FontStyle.Normal
	)
end

local Menu = {}
Menu.__index = Menu

function Menu.new(parent: Instance, brand: string, tagline: string, onRootBack: () -> ())
	local self = setmetatable({}, Menu) :: any
	self.stack = {} :: { Page }
	self.items = {} :: { Item }
	self.top = 1 -- first visible row
	self.onRootBack = onRootBack
	self.visible = false

	local holder = make("Frame", {
		Name = "GarageMenu",
		Size = UDim2.fromOffset(WIDTH, 600),
		Position = UDim2.fromOffset(-WIDTH - 40, 92),
		BackgroundTransparency = 1,
		Visible = false,
		Parent = parent,
	})
	self.holder = holder

	-- header: the brand on a dark banner with an orange edge and diagonal light
	local head = make("Frame", {
		Size = UDim2.fromOffset(WIDTH, 92),
		BackgroundColor3 = INK,
		BorderSizePixel = 0,
		ClipsDescendants = true,
		Parent = holder,
	}, {
		make("UIGradient", {
			Color = ColorSequence.new(Color3.fromRGB(38, 42, 56), Color3.fromRGB(10, 11, 16)),
			Rotation = 90,
		}),
	})
	for k = 0, 5 do -- a sheen of thin diagonal bars
		make("Frame", {
			Size = UDim2.fromOffset(18, 200),
			Position = UDim2.fromOffset(250 + k * 30, -50),
			Rotation = 28,
			BackgroundColor3 = Color3.new(1, 1, 1),
			BackgroundTransparency = 0.94 + k * 0.008,
			BorderSizePixel = 0,
			Parent = head,
		})
	end
	make("Frame", {
		Size = UDim2.fromOffset(WIDTH, 4),
		Position = UDim2.fromOffset(0, 88),
		BackgroundColor3 = ACCENT,
		BorderSizePixel = 0,
		Parent = head,
	})
	make("TextLabel", {
		Size = UDim2.fromOffset(WIDTH - 40, 52),
		Position = UDim2.fromOffset(20, 10),
		BackgroundTransparency = 1,
		Text = string.upper(brand),
		FontFace = font(Enum.FontWeight.Heavy, true),
		TextSize = 44,
		TextColor3 = Color3.new(1, 1, 1),
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = head,
	})
	make("TextLabel", {
		Size = UDim2.fromOffset(WIDTH - 40, 20),
		Position = UDim2.fromOffset(22, 60),
		BackgroundTransparency = 1,
		Text = string.upper(tagline),
		FontFace = font(Enum.FontWeight.Bold),
		TextSize = 14,
		TextColor3 = ACCENT,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = head,
	}, { make("UITextSizeConstraint", { MaxTextSize = 14 }) })
	-- the back arrow (touch and mouse; keys and pads use Back)
	local back = make("TextButton", {
		Size = UDim2.fromOffset(44, 44),
		Position = UDim2.fromOffset(WIDTH - 54, 24),
		BackgroundColor3 = Color3.new(1, 1, 1),
		BackgroundTransparency = 0.88,
		Text = "<",
		FontFace = font(Enum.FontWeight.Heavy),
		TextSize = 26,
		TextColor3 = Color3.new(1, 1, 1),
		AutoButtonColor = true,
		Parent = head,
	}, { Ui.corner(22) })
	back.Activated:Connect(function()
		self:back()
	end)

	-- the page bar: title left, "3 / 12" right
	local bar = make("Frame", {
		Size = UDim2.fromOffset(WIDTH, 34),
		Position = UDim2.fromOffset(0, 92),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.1,
		BorderSizePixel = 0,
		Parent = holder,
	})
	self.title = make("TextLabel", {
		Size = UDim2.fromOffset(300, 34),
		Position = UDim2.fromOffset(16, 0),
		BackgroundTransparency = 1,
		Text = "",
		FontFace = font(Enum.FontWeight.Bold),
		TextSize = 15,
		TextColor3 = Color3.fromRGB(225, 228, 236),
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
	})
	self.counter = make("TextLabel", {
		Size = UDim2.fromOffset(90, 34),
		Position = UDim2.fromOffset(WIDTH - 106, 0),
		BackgroundTransparency = 1,
		Text = "",
		FontFace = font(Enum.FontWeight.Medium),
		TextSize = 15,
		TextColor3 = Color3.fromRGB(160, 166, 180),
		TextXAlignment = Enum.TextXAlignment.Right,
		Parent = bar,
	})

	self.list = make("Frame", {
		Size = UDim2.fromOffset(WIDTH, ROW * ROWS),
		Position = UDim2.fromOffset(0, 126),
		BackgroundTransparency = 1,
		Parent = holder,
	})
	-- more-rows arrows under the list
	self.more = make("TextLabel", {
		Size = UDim2.fromOffset(WIDTH, 22),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
		Text = "▲  ▼",
		FontFace = font(Enum.FontWeight.Bold),
		TextSize = 12,
		TextColor3 = Color3.fromRGB(200, 204, 214),
		Visible = false,
		Parent = holder,
	})
	self.detail = make("TextLabel", {
		Size = UDim2.fromOffset(WIDTH, 64),
		BackgroundColor3 = Color3.new(0, 0, 0),
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
		Text = "",
		TextWrapped = true,
		FontFace = font(Enum.FontWeight.Medium),
		TextSize = 15,
		TextColor3 = Color3.fromRGB(225, 228, 236),
		TextXAlignment = Enum.TextXAlignment.Left,
		TextYAlignment = Enum.TextYAlignment.Top,
		Visible = false,
		Parent = holder,
	}, {
		Ui.pad(12),
		make("Frame", { -- an orange edge on the left
			Size = UDim2.new(0, 3, 1, 24),
			Position = UDim2.fromOffset(-12, -12),
			BackgroundColor3 = ACCENT,
			BorderSizePixel = 0,
		}),
	})

	-- coins, top right, and the button hints, bottom right
	self.coins = make("Frame", {
		Size = UDim2.fromOffset(220, 46),
		Position = UDim2.new(1, -244, 0, 92),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.15,
		Visible = false,
		Parent = parent,
	}, { Ui.corner(8) })
	Ui.coin(self.coins, 28, UDim2.fromOffset(14, 9))
	self.coinText = make("TextLabel", {
		Size = UDim2.fromOffset(160, 46),
		Position = UDim2.fromOffset(50, 0),
		BackgroundTransparency = 1,
		Text = "",
		FontFace = font(Enum.FontWeight.Bold),
		TextSize = 24,
		TextColor3 = Color3.new(1, 1, 1),
		TextXAlignment = Enum.TextXAlignment.Right,
		Parent = self.coins,
	})
	self.hints = make("TextLabel", {
		Size = UDim2.fromOffset(520, 34),
		Position = UDim2.new(1, -544, 1, -58),
		BackgroundColor3 = INK,
		BackgroundTransparency = 0.25,
		Text = "",
		FontFace = font(Enum.FontWeight.Bold),
		TextSize = 14,
		TextColor3 = Color3.fromRGB(225, 228, 236),
		TextXAlignment = Enum.TextXAlignment.Right,
		Visible = false,
		Parent = parent,
	}, { Ui.corner(6), Ui.pad(12) })
	self:hintsFor(UserInputService:GetLastInputType())
	self.inputConn = UserInputService.LastInputTypeChanged:Connect(function(t)
		self:hintsFor(t)
	end)
	return self
end

function Menu:hintsFor(t: Enum.UserInputType)
	local pad = string.find(t.Name, "Gamepad") ~= nil
	self.hints.Text = if pad
		then "Ⓐ SELECT     Ⓑ BACK     ◀▶ CHANGE"
		elseif Ui.touch then "TAP TO SELECT     < BACK"
		else "ENTER  SELECT      BACKSPACE  BACK      ▲▼  MOVE"
end

function Menu:setCoins(text: string)
	self.coinText.Text = text
end

local function rowFrame(self: any, k: number, item: Item, focused: boolean): GuiObject
	local fg = if focused then INK else Color3.new(1, 1, 1)
	local dim = item.locked and not focused
	local row = make("TextButton", {
		Size = UDim2.fromOffset(WIDTH, ROW),
		Position = UDim2.fromOffset(0, (k - self.top) * ROW),
		BackgroundColor3 = if focused then Color3.new(1, 1, 1) else Color3.new(0, 0, 0),
		BackgroundTransparency = if focused then 0 else GLASS,
		BorderSizePixel = 0,
		AutoButtonColor = false,
		Text = "",
		Parent = self.list,
	})
	local x = 16
	if item.chip or item.rainbow then
		local chip = make("Frame", {
			Size = UDim2.fromOffset(22, 22),
			Position = UDim2.fromOffset(14, 9),
			BackgroundColor3 = if item.rainbow then Color3.new(1, 1, 1) else item.chip,
			Parent = row,
		}, { Ui.corner(4), make("UIStroke", { Thickness = 1, Color = Color3.fromRGB(90, 94, 104) }) })
		if item.rainbow then
			make("UIGradient", {
				Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 59, 59)),
					ColorSequenceKeypoint.new(0.5, Color3.fromRGB(157, 255, 62)),
					ColorSequenceKeypoint.new(1, Color3.fromRGB(163, 92, 255)),
				}),
				Parent = chip,
			})
		end
		x = 46
	end
	make("TextLabel", {
		Size = UDim2.fromOffset(250, ROW),
		Position = UDim2.fromOffset(x, 0),
		BackgroundTransparency = 1,
		Text = item.label,
		FontFace = font(if focused then Enum.FontWeight.Bold else Enum.FontWeight.Medium),
		TextSize = 17,
		TextColor3 = fg,
		TextTransparency = if dim then 0.5 else 0,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
		Parent = row,
	})
	local right = WIDTH - 16
	if item.equipped then
		make("TextLabel", { -- the tick
			Size = UDim2.fromOffset(24, ROW),
			Position = UDim2.fromOffset(right - 24, 0),
			BackgroundTransparency = 1,
			Text = "✓",
			Font = Enum.Font.SourceSansBold,
			TextSize = 26,
			TextColor3 = if focused then INK else ACCENT,
			Parent = row,
		})
		right -= 30
	end
	if item.pips then
		local filled, total = item.pips[1], item.pips[2]
		for p = total, 1, -1 do
			make("Frame", {
				Size = UDim2.fromOffset(16, 8),
				Position = UDim2.fromOffset(right - 16, 16),
				BackgroundColor3 = if p <= filled
					then ACCENT
					elseif focused then Color3.fromRGB(200, 202, 210)
					else Color3.fromRGB(70, 74, 86),
				BorderSizePixel = 0,
				Parent = row,
			})
			right -= 20
		end
		right -= 6
	end
	if item.right then
		local t = make("TextLabel", {
			Size = UDim2.fromOffset(150, ROW),
			Position = UDim2.fromOffset(right - 150, 0),
			BackgroundTransparency = 1,
			Text = item.right,
			FontFace = font(Enum.FontWeight.Bold),
			TextSize = 16,
			TextColor3 = if item.locked
				then (if focused then Color3.fromRGB(150, 60, 50) else Color3.fromRGB(255, 120, 100))
				else fg,
			TextTransparency = if dim then 0.3 else 0,
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = row,
		})
		if item.coin then
			local w = t.TextBounds.X
			Ui.coin(row, 18, UDim2.fromOffset(right - w - 24, 11))
		end
	end
	row.MouseEnter:Connect(function()
		if self.index ~= k then
			self:focus(k)
		end
	end)
	row.Activated:Connect(function()
		if self.index ~= k then
			self:focus(k)
		end
		self:select()
	end)
	return row
end

-- Redraws the rows (after a purchase, or a page change); keeps the focus where it was.
function Menu:draw()
	local page = self.stack[#self.stack]
	if not page then
		return
	end
	self.items = page.items()
	local n = #self.items
	self.index = math.clamp(self.index or 1, 1, math.max(n, 1))
	if self.index < self.top then
		self.top = self.index
	elseif self.index >= self.top + ROWS then
		self.top = self.index - ROWS + 1
	end
	self.top = math.clamp(self.top, 1, math.max(1, n - ROWS + 1))
	for _, c in self.list:GetChildren() do
		c:Destroy()
	end
	for k = self.top, math.min(n, self.top + ROWS - 1) do
		rowFrame(self, k, self.items[k], k == self.index)
	end
	local shown = math.min(n, ROWS)
	self.title.Text = string.upper(page.title)
	self.counter.Text = if n > 0 then self.index .. " / " .. n else ""
	local y = 126 + shown * ROW
	self.more.Visible = n > ROWS
	self.more.Position = UDim2.fromOffset(0, y)
	if n > ROWS then
		y += 22
	end
	local item = self.items[self.index]
	local detail = item and item.detail
	self.detail.Visible = detail ~= nil
	self.detail.Text = detail or ""
	self.detail.Position = UDim2.fromOffset(0, y + 6)
end

function Menu:focus(k: number)
	local n = #self.items
	if n == 0 then
		return
	end
	self.index = ((k - 1) % n) + 1 -- wraps round
	local page = self.stack[#self.stack]
	page.index = self.index
	Audio.play("click", 0.35, 1.4)
	self:draw()
	local item = self.items[self.index]
	if item and item.focus then
		item.focus()
	end
end

function Menu:select()
	local item = self.items[self.index]
	if not item then
		return
	end
	if item.locked or not item.select then
		Audio.play("lost", 0.4, 1.2)
		return
	end
	Audio.play("click", 0.6, 1)
	item.select()
end

function Menu:push(page: Page)
	table.insert(self.stack, page)
	self.index, self.top = page.index or 1, 1
	if page.enter then
		page.enter()
	end
	self:draw()
	local item = self.items[self.index]
	if item and item.focus then
		item.focus()
	end
	-- a quick slide so the page change reads
	self.list.Position = UDim2.fromOffset(24, 126)
	TweenService:Create(self.list, TweenInfo.new(0.16, Enum.EasingStyle.Quad), { Position = UDim2.fromOffset(0, 126) })
		:Play()
end

function Menu:back()
	if #self.stack <= 1 then
		self.onRootBack()
		return
	end
	Audio.play("click", 0.4, 0.8)
	table.remove(self.stack)
	local page = self.stack[#self.stack]
	self.index, self.top = page.index or 1, 1
	if page.enter then
		page.enter()
	end
	self:draw()
end

function Menu:show(on: boolean)
	self.visible = on
	local holder, coins, hints = self.holder, self.coins, self.hints
	if on then
		holder.Visible, coins.Visible, hints.Visible = true, true, true
		holder.Position = UDim2.fromOffset(-WIDTH - 40, 92)
		TweenService
			:Create(holder, TweenInfo.new(0.35, Enum.EasingStyle.Quint), { Position = UDim2.fromOffset(56, 92) })
			:Play()
		local function act(_, state, input: InputObject)
			if state ~= Enum.UserInputState.Begin then
				return Enum.ContextActionResult.Pass
			end
			local k = input.KeyCode
			if k == Enum.KeyCode.Up or k == Enum.KeyCode.W or k == Enum.KeyCode.DPadUp then
				self:focus(self.index - 1)
			elseif k == Enum.KeyCode.Down or k == Enum.KeyCode.S or k == Enum.KeyCode.DPadDown then
				self:focus(self.index + 1)
			elseif k == Enum.KeyCode.Return or k == Enum.KeyCode.KeypadEnter or k == Enum.KeyCode.ButtonA then
				self:select()
			elseif k == Enum.KeyCode.Backspace or k == Enum.KeyCode.ButtonB then
				self:back()
			end
			return Enum.ContextActionResult.Sink
		end
		ContextActionService:BindActionAtPriority(
			"GarageMenu",
			act,
			false,
			3000,
			Enum.KeyCode.Up,
			Enum.KeyCode.Down,
			Enum.KeyCode.W,
			Enum.KeyCode.S,
			Enum.KeyCode.DPadUp,
			Enum.KeyCode.DPadDown,
			Enum.KeyCode.Return,
			Enum.KeyCode.KeypadEnter,
			Enum.KeyCode.ButtonA,
			Enum.KeyCode.Backspace,
			Enum.KeyCode.ButtonB
		)
		-- the stick: one step per push
		local held = 0
		self.stick = UserInputService.InputChanged:Connect(function(input)
			if input.KeyCode == Enum.KeyCode.Thumbstick1 then
				local y = input.Position.Y
				local dir = if y > 0.6 then -1 elseif y < -0.6 then 1 else 0
				if dir ~= 0 and held == 0 then
					self:focus(self.index + dir)
				end
				held = dir
			elseif input.UserInputType == Enum.UserInputType.MouseWheel then
				local p = UserInputService:GetMouseLocation()
				local a, s = self.holder.AbsolutePosition, self.holder.AbsoluteSize
				if p.X >= a.X and p.X <= a.X + s.X then
					self:focus(self.index - math.sign(input.Position.Z))
				end
			end
		end)
	else
		ContextActionService:UnbindAction("GarageMenu")
		if self.stick then
			self.stick:Disconnect()
			self.stick = nil
		end
		coins.Visible, hints.Visible = false, false
		TweenService:Create(holder, TweenInfo.new(0.25, Enum.EasingStyle.Quint), {
			Position = UDim2.fromOffset(-WIDTH - 40, 92),
		}):Play()
	end
end

function Menu:destroy()
	ContextActionService:UnbindAction("GarageMenu")
	if self.stick then
		self.stick:Disconnect()
	end
	self.inputConn:Disconnect()
	self.holder:Destroy()
	self.coins:Destroy()
	self.hints:Destroy()
end

return Menu
