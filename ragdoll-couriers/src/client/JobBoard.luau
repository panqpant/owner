-- The job board: one tall card a job. Rarity art on top, where it goes, the twists that make it different and what each is
-- worth, and the pay if you pull it all off. Courier.client opens it and handles the picks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Hunts = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Hunts"))
local Company = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Company"))
local Twists = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Twists"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make

local JobBoard = {}

-- A twist as a row: picture, name, what it asks, what it pays. `state`: nil (offered), "kept" or "broken" (the result).
function JobBoard.twist(parent: Instance, id: string, order: number, state: string?): Frame
	local t = Twists.get(id)
	local tone = if state == "broken" then C.red elseif state == "kept" then C.green else C.orange
	local row = make("Frame", {
		Size = UDim2.new(1, 0, 0, 50),
		BackgroundColor3 = C.raised,
		LayoutOrder = order,
		Parent = parent,
	}, { Ui.corner(4) })
	make("Frame", { Size = UDim2.new(0, 3, 1, 0), BackgroundColor3 = tone, BorderSizePixel = 0, Parent = row })
	Ui.icon(row, "twist_" .. string.lower(id), UDim2.fromOffset(42, 42), UDim2.fromOffset(8, 4), "!", tone)
	Ui.text({
		Size = UDim2.new(1, -122, 0, 17),
		Position = UDim2.fromOffset(56, 7),
		Text = t.name,
		TextXAlignment = Enum.TextXAlignment.Left,
		Stroke = 0,
		Parent = row,
	})
	Ui.text({
		Size = UDim2.new(1, -66, 0, 14),
		Position = UDim2.fromOffset(56, 28),
		Text = t.text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextColor3 = C.muted,
		Parent = row,
	}, true)
	Ui.text({
		Size = UDim2.fromOffset(60, 18),
		Position = UDim2.new(1, -68, 0, 6),
		Text = if state == "broken" then "MISSED" else `+{math.floor(t.pay * 100 + 0.5)}%`,
		TextXAlignment = Enum.TextXAlignment.Right,
		TextColor3 = tone,
		Stroke = 0,
		Parent = row,
	})
	return row
end

export type Context = {
	root: Frame,
	commas: (number) -> string,
	pick: (number) -> (),
	reroll: () -> (),
	rerollIn: () -> number, -- seconds until NEW JOBS works again (0: now)
	seeVehicle: (string) -> (), -- an offer needs a vehicle they don't own: show it in the garage
}

function JobBoard.show(ctx: Context, offers: { any })
	local s = Ui.screen(ctx.root, "PICK A JOB", C.orange)
	local n = #offers -- 3, or 4 with the +1 Job Offer pass
	local width, gap = if n > 3 then 292 else 340, 16
	local left = -(n * width + (n - 1) * gap) / 2
	-- a phone is shorter: the picture gives up the room, so TAKE JOB is always on screen
	local cut = math.clamp(632 - Ui.height(), 0, 96)
	for k, o in offers do
		local colour = Ui.rarity[o.rarity] or Ui.rarity.Common
		local locked = o.needs ~= nil and not o.owned
		local at = UDim2.new(0.5, left + (k - 1) * (width + gap), 0, math.max(96, (Ui.height() + 74 - 524) / 2))
		local c = Ui.card(s, UDim2.fromOffset(width, 524 - cut), at)
		c.ClipsDescendants = true
		-- the art: the item on its rarity's colour, fading into the card
		local art = make("Frame", {
			Size = UDim2.new(1, 0, 0, 168 - cut),
			BackgroundColor3 = colour,
			BorderSizePixel = 0,
			Parent = c,
		}, {
			make("UIGradient", { Rotation = 90, Transparency = NumberSequence.new(0.15, 1) }),
		})
		make("Frame", { Size = UDim2.new(1, 0, 0, 4), BackgroundColor3 = colour, BorderSizePixel = 0, Parent = c })
		Ui.itemIcon(
			c,
			o.itemId,
			o.name,
			colour,
			UDim2.fromOffset(132 - cut, 132 - cut),
			UDim2.new(0.5, (cut - 132) / 2, 0, 14),
			false
		)
		art.ZIndex = 0
		local tags = Ui.row(c, UDim2.new(1, -20, 0, 24), UDim2.fromOffset(10, 10))
		local shown = 0
		local function tag(on: any, text: string, colour3: Color3)
			if on and shown < 3 then
				shown += 1
				Ui.pill(tags, text, colour3, 22)
			end
		end
		tag(o.hunt, "SPECIAL DELIVERY", C.red)
		tag(true, string.upper(o.rarity), Ui.darker(colour, 0.7))
		tag(o.rescue, "RESCUE", C.red)
		tag(o.new, "NEW", C.teal)
		tag(o.featured, "x3 TODAY", C.pink)
		tag(o.event, "EVENT x2", C.red)
		tag(o.express, "EXPRESS", C.blue)
		tag(o.fragile, "FRAGILE", C.orange)
		Ui.text({
			Size = UDim2.new(1, -28, 0, 28),
			Position = UDim2.fromOffset(14, 150 - cut),
			Text = string.upper(o.name),
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = c,
		})
		Ui.text({
			Size = UDim2.new(1, -28, 0, 18),
			Position = UDim2.fromOffset(14, 183 - cut),
			Text = `{if (o.drops or 1) > 1 and not o.rescue then `{o.drops} stops` else o.label}  ·  {o.distance} m`
				.. (if o.seconds then `  ·  {o.seconds // 60}:{string.format("%02d", o.seconds % 60)}` else ""),
			TextXAlignment = Enum.TextXAlignment.Left,
			TextColor3 = C.muted,
			Parent = c,
		}, true)
		local list = make("Frame", {
			Size = UDim2.new(1, -28, 0, 162),
			Position = UDim2.fromOffset(14, 212 - cut),
			BackgroundTransparency = 1,
			Parent = c,
		}, { make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }) })
		for i, id in o.twists or {} do
			JobBoard.twist(list, id, i)
		end
		if o.hunt then
			local hunt = Hunts.get(o.hunt)
			local tone = Color3.fromHex(hunt.colour)
			local row = make("Frame", {
				Size = UDim2.new(1, 0, 0, 118),
				BackgroundColor3 = C.raised,
				Parent = list,
			}, { Ui.corner(4), make("UIStroke", { Color = tone, Thickness = 2 }) })
			Ui.text({
				Size = UDim2.new(1, -24, 0, 22),
				Position = UDim2.fromOffset(12, 10),
				Text = hunt.name,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = tone,
				Stroke = 0,
				Parent = row,
			})
			Ui.text({
				Size = UDim2.new(1, -24, 0, 36),
				Position = UDim2.fromOffset(12, 36),
				Text = hunt.tip .. ". Something's coming after this one, and it hits hard.",
				TextScaled = false,
				TextSize = 14,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
				TextColor3 = C.muted,
				Parent = row,
			}, true)
			for i = 1, 3 do -- the most stars they've had on it
				Ui.text({
					Size = UDim2.fromOffset(30, 30),
					Position = UDim2.fromOffset(12 + (i - 1) * 34, 80),
					Text = "★",
					Font = Enum.Font.GothamBlack,
					TextColor3 = if i <= (o.stars or 0) then C.gold else C.dark,
					Parent = row,
				})
			end
			Ui.text({
				Size = UDim2.new(1, -136, 0, 16),
				Position = UDim2.fromOffset(124, 87),
				Text = `Untouched pays +{math.floor(Hunts.starPay[3] * 100)}%`,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = C.gold,
				Parent = row,
			}, true)
		elseif o.rescue then
			local person = Company.byId[o.rescue]
			local row = make("Frame", {
				Size = UDim2.new(1, 0, 0, 78),
				BackgroundColor3 = C.raised,
				Parent = list,
			}, { Ui.corner(4) })
			Ui.icon(row, "crew_" .. o.rescue, UDim2.fromOffset(66, 66), UDim2.fromOffset(6, 6))
			Ui.text({
				Size = UDim2.new(1, -90, 0, 18),
				Position = UDim2.fromOffset(80, 10),
				Text = string.upper(person.name),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = C.red,
				Stroke = 0,
				Parent = row,
			})
			Ui.text({
				Size = UDim2.new(1, -90, 0, 40),
				Position = UDim2.fromOffset(80, 32),
				Text = person.help,
				TextScaled = false,
				TextSize = 14,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
				TextColor3 = C.muted,
				Parent = row,
			}, true)
		elseif #(o.twists or {}) == 0 then
			Ui.text({
				Size = UDim2.new(1, 0, 0, 18),
				Text = "No catches. Just get it there.",
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = C.muted,
				Parent = list,
			}, true)
		end
		make("Frame", {
			Size = UDim2.new(1, -28, 0, 1),
			Position = UDim2.fromOffset(14, 386 - cut),
			BackgroundColor3 = C.line,
			BorderSizePixel = 0,
			Parent = c,
		})
		Ui.coin(c, 34, UDim2.fromOffset(14, 399 - cut))
		Ui.text({
			Size = UDim2.new(1, -70, 0, 36),
			Position = UDim2.fromOffset(56, 398 - cut),
			Text = ctx.commas(o.pay),
			TextColor3 = C.gold,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = c,
		})
		if o.needs then
			Ui.text({
				Size = UDim2.new(1, -28, 0, 15),
				Position = UDim2.fromOffset(14, 440 - cut),
				Text = if locked then `Needs the {o.needsName}` else `Switches you to the {o.needsName}`,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = if locked then C.red else C.blue,
				Parent = c,
			}, true)
		end
		local take = Ui.button(
			c,
			if locked then "SEE THE " .. string.upper(o.needsName) else "TAKE JOB",
			if locked then C.raised else C.green,
			UDim2.new(1, -28, 0, 50),
			UDim2.new(0, 14, 1, -62)
		)
		take.Activated:Connect(function()
			if locked then
				ctx.seeVehicle(o.needs)
			else
				Ui.close()
				ctx.pick(k)
			end
		end)
		-- the cards slide up one after another
		c.Position = at + UDim2.fromOffset(0, 60)
		TweenService:Create(
			c,
			TweenInfo.new(0.4, Enum.EasingStyle.Quint, Enum.EasingDirection.Out, 0, false, (k - 1) * 0.06),
			{ Position = at }
		):Play()
	end
	local wait = math.ceil(ctx.rerollIn())
	local again = Ui.button(
		s,
		if wait > 0 then `NEW JOBS IN {wait}s` else "NEW JOBS",
		C.blue,
		UDim2.fromOffset(240, 50),
		UDim2.new(0.5, 114, 0, 12)
	)
	if wait > 0 then
		Ui.disable(again)
	else
		again.Activated:Connect(ctx.reroll)
	end
end

return JobBoard
