-- The GARAGE menu: every vehicle in the career on the left, tier by tier; the one you've picked on the right, big, with
-- what it pays, how it rides and its own upgrades. Licences (Career.Tiers) open the tiers. The server checks every buy.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Career = require(Shared:WaitForChild("Career"))
local Company = require(Shared:WaitForChild("Company"))
local Config = require(Shared:WaitForChild("Config"))
local Handling = require(Shared:WaitForChild("Handling"))
local Shop = require(Shared:WaitForChild("Shop"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make

local GarageScreen = {}

local TIER = { C.muted, C.green, C.blue, C.orange, C.teal, C.purple } -- a colour a tier
local LEFT = -606 -- the screen's left edge, from the middle
local COLUMN = 392

-- What the bars show, 0 to 1 against the best in the game fully upgraded. Aircraft use their flying numbers.
local STATS = { "SPEED", "ACCELERATION", "GRIP", "BALANCE", "PROTECTION" }
local function numbers(id: string, levels: any): { number }
	local tune = Handling.tune(Config.DefaultPreset, id, levels)
	local flight = Handling.flight(id, levels)
	return {
		if flight then flight.max or flight.speed else tune.maxSpeed,
		if flight then flight.accel else tune.accel,
		tune.grip,
		tune.upright * Config.Vehicles[id].crashResist,
		1 - Handling.damageTaken(id, levels),
	}
end
local best = { 0, 0, 0, 0, 0 }
do
	local full = {}
	for key in Config.Upgrades do
		full[key] = Config.UpgradeMaxLevel
	end
	for _, id in Career.order do
		for k, n in numbers(id, full) do
			best[k] = math.max(best[k], n)
		end
	end
end
-- (square root: the plane is so much faster that the bikes' bars would all look empty)
local function share(k: number, n: number): number
	return math.sqrt(math.clamp(n / best[k], 0, 1))
end

local EFFECT = { -- what one level of each upgrade does, in the player's words
	engine = "Faster, quicker away",
	tyres = "Grips harder in turns",
	suspension = "Harder to tip over",
	brakes = "Stops shorter",
	padding = "Parcels take less damage",
	cargo = "Parcels stay put",
}

local selected: string? = nil
local scrolled: Vector2? = nil -- the list stays where it was when the screen redraws after a buy

function GarageScreen.select(vehicle: string)
	selected = vehicle
end

local function left(props: { [string]: any }, plain: boolean?): TextLabel
	props.TextXAlignment = Enum.TextXAlignment.Left
	return Ui.text(props, plain)
end

export type Context = {
	root: Frame,
	remote: RemoteEvent,
	commas: (number) -> string,
	backToBoard: () -> (),
	getJob: () -> any?,
}

function GarageScreen.show(ctx: Context, profile: any)
	local id: string = selected or profile.equipped
	local day = os.time() // 86400
	local loaner = Career.loaner(day)
	selected = id
	local commas, remote = ctx.commas, ctx.remote
	local s = Ui.screen(ctx.root, "GARAGE", C.orange, function()
		selected, scrolled = nil, nil -- opens on what you're riding next time
		ctx.backToBoard()
	end)
	local function redraw()
		GarageScreen.show(ctx, profile)
	end
	Ui.coin(s, 30, UDim2.new(0.5, 120, 0, 22))
	left({
		Size = UDim2.fromOffset(200, 32),
		Position = UDim2.new(0.5, 158, 0, 21),
		Text = commas(profile.coins),
		TextColor3 = C.gold,
		Parent = s,
	})

	-- the vehicles, tier by tier
	local list = make("ScrollingFrame", {
		Size = UDim2.fromOffset(COLUMN, 612),
		Position = UDim2.new(0.5, LEFT, 0, 92),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = C.orange,
		Parent = s,
	})
	local y, shownAt = 0, 0
	if not profile.vehicles[loaner] then -- today's free ride, first thing you see
		local tile = make("TextButton", {
			Size = UDim2.fromOffset(372, 72),
			Position = UDim2.fromOffset(4, 2),
			BackgroundColor3 = if id == loaner then C.raised else C.panel,
			AutoButtonColor = true,
			Text = "",
			Parent = list,
		}, {
			Ui.corner(6),
			make("UIStroke", { Color = C.pink, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }),
		})
		Ui.icon(tile, "vehicle_" .. string.lower(loaner), UDim2.fromOffset(84, 64), UDim2.fromOffset(6, 4))
		left({
			Size = UDim2.fromOffset(265, 22),
			Position = UDim2.fromOffset(98, 14),
			Text = string.upper(Career.of[loaner].name),
			Stroke = 0,
			Parent = tile,
		})
		left({
			Size = UDim2.fromOffset(265, 16),
			Position = UDim2.fromOffset(98, 40),
			Text = "Loaner of the day: ride it free",
			TextColor3 = C.pink,
			Parent = tile,
		}, true)
		tile.Activated:Connect(function()
			if Ui.onClick then
				Ui.onClick()
			end
			selected, scrolled = loaner, list.CanvasPosition
			redraw()
		end)
		y = 84
	end
	for t, tier in Career.Tiers do
		local open = profile.tier >= t
		left({
			Size = UDim2.fromOffset(250, 20),
			Position = UDim2.fromOffset(4, y + 4),
			Text = string.upper(tier.name),
			TextColor3 = if open then TIER[t] else C.muted,
			Stroke = 0,
			Parent = list,
		})
		Ui.text({
			Size = UDim2.fromOffset(120, 16),
			Position = UDim2.fromOffset(COLUMN - 136, y + 7),
			Text = if open then `x{tier.payMult} pay` else `Level {tier.level}`,
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = C.muted,
			Parent = list,
		}, true)
		y += 32
		for k, v in tier.vehicles do
			local vehicle: string = (v :: any).id
			local on, owned = vehicle == id, profile.vehicles[vehicle] == true
			local at = UDim2.fromOffset(4 + (k - 1) % 3 * 126, y + (k - 1) // 3 * 106)
			if on then
				shownAt = y + (k - 1) // 3 * 106
			end
			local tile = make("TextButton", {
				Size = UDim2.fromOffset(120, 100),
				Position = at,
				BackgroundColor3 = if on then C.raised else C.panel,
				AutoButtonColor = true,
				Text = "",
				Parent = list,
			}, {
				Ui.corner(6),
				make("UIStroke", {
					Color = if on then C.orange else C.line,
					Thickness = if on then 2.5 else 1,
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				}),
			})
			local icon = Ui.icon(
				tile,
				"vehicle_" .. string.lower(vehicle),
				UDim2.fromOffset(92, 72),
				UDim2.fromOffset(14, 2),
				string.sub((v :: any).name, 1, 1),
				TIER[t]
			)
			if icon and icon:IsA("ImageLabel") and not owned then
				icon.ImageColor3 = if open then Color3.fromRGB(150, 156, 172) else Color3.fromRGB(70, 76, 92)
			end
			Ui.text({
				Size = UDim2.new(1, -10, 0, 14),
				Position = UDim2.fromOffset(5, 80),
				Text = (v :: any).name,
				TextColor3 = if owned then C.text else C.muted,
				Parent = tile,
			}, true)
			if vehicle == profile.equipped then
				make("Frame", { -- the one you're on
					Size = UDim2.fromOffset(12, 12),
					Position = UDim2.new(1, -18, 0, 6),
					BackgroundColor3 = C.green,
					Parent = tile,
				}, { make("UICorner", { CornerRadius = UDim.new(1, 0) }) })
			end
			for _, m in profile.company.crew do -- one of your couriers has it
				if m.v == vehicle then
					Ui.icon(tile, "crew_" .. m.id, UDim2.fromOffset(30, 30), UDim2.fromOffset(4, 4))
				end
			end
			if vehicle == loaner and not owned then
				Ui.pill(Ui.row(tile, UDim2.new(1, -8, 0, 18), UDim2.fromOffset(4, 4)), "FREE TODAY", C.pink, 18)
			end
			tile.Activated:Connect(function()
				if Ui.onClick then
					Ui.onClick()
				end
				selected, scrolled = vehicle, list.CanvasPosition
				redraw()
			end)
		end
		y += math.ceil(#tier.vehicles / 3) * 106 + 8
	end
	list.CanvasSize = UDim2.fromOffset(0, y)
	list.CanvasPosition = if scrolled then scrolled else Vector2.new(0, math.max(0, shownAt - 260))

	-- the picked one
	local of = Career.of[id]
	local T = Career.Tiers[of.tier]
	local owned, colour = profile.vehicles[id] == true, TIER[of.tier]
	local hero = Ui.card(s, UDim2.fromOffset(808, 306), UDim2.new(0.5, LEFT + COLUMN + 12, 0, 92))
	hero.ClipsDescendants = true
	make("Frame", {
		Size = UDim2.fromOffset(400, 306),
		BackgroundColor3 = colour,
		BorderSizePixel = 0,
		Parent = hero,
	}, {
		make("UIGradient", {
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 0.45),
				NumberSequenceKeypoint.new(1, 1),
			}),
		}),
	})
	local picture = Ui.icon(
		hero,
		"vehicle_" .. string.lower(id),
		UDim2.fromOffset(330, 250),
		UDim2.fromOffset(10, 50),
		string.sub(of.name, 1, 1),
		colour
	)
	if picture then
		picture.Position += UDim2.fromOffset(-50, 0) -- it rolls in
		TweenService
			:Create(picture, TweenInfo.new(0.35, Enum.EasingStyle.Quint), { Position = UDim2.fromOffset(10, 50) })
			:Play()
	end
	left({
		Size = UDim2.fromOffset(420, 38),
		Position = UDim2.fromOffset(18, 12),
		Text = string.upper(of.name),
		Parent = hero,
	})
	left({
		Size = UDim2.fromOffset(330, 20),
		Position = UDim2.fromOffset(456, 20),
		Text = `Jobs pay x{math.floor(
			Career.payFor(id, owned or id ~= loaner, profile.tier) * Company.jobPay(profile, id) * 100 + 0.5
		) / 100} on this`,
		TextColor3 = C.gold,
		Parent = hero,
	}, true)
	local levels = Shop.upgradesOf(profile, id)
	local now, stock = numbers(id, levels), numbers(id, nil)
	for k, name in STATS do
		local row = 54 + (k - 1) * 30
		left({
			Size = UDim2.fromOffset(110, 14),
			Position = UDim2.fromOffset(360, row + 3),
			Text = name,
			TextColor3 = C.muted,
			Parent = hero,
		}, true)
		local bar = make("Frame", {
			Size = UDim2.fromOffset(306, 12),
			Position = UDim2.fromOffset(482, row + 4),
			BackgroundColor3 = C.dark,
			BorderSizePixel = 0,
			Parent = hero,
		})
		make("Frame", { -- what the upgrades added, past the stock part
			Size = UDim2.fromScale(share(k, now[k]), 1),
			BackgroundColor3 = C.green,
			BorderSizePixel = 0,
			Parent = bar,
		})
		make("Frame", {
			Size = UDim2.fromScale(share(k, stock[k]), 1),
			BackgroundColor3 = C.text,
			BorderSizePixel = 0,
			ZIndex = 2,
			Parent = bar,
		})
	end
	-- one button: ride it, buy it, or get the licence that opens it
	local label, tone, note, go = "", C.green, "", nil :: (() -> ())?
	if owned or id == loaner then
		local can, why = Shop.canEquip(profile, id, ctx.getJob() ~= nil, day)
		if not owned then
			tone, note = C.pink, "Loaner of the day: free for everyone until midnight UTC"
		end
		label = if can then (if owned then "RIDE IT" else "RIDE IT FREE TODAY") else string.upper(tostring(why))
		go = if can
			then function()
				remote:FireServer("Equip", id)
			end
			else nil
	elseif of.tier > profile.tier then
		local can, nextTier, why = Shop.canBuyLicence(profile)
		tone = C.orange
		if of.tier == nextTier then
			label = if can
				then `GET THE LICENCE  {commas(Company.licencePrice(profile, of.tier))}`
				else string.upper(tostring(why))
			note = `{T.name} licence: opens this tier, {(T.vehicles[1] :: any).name} included`
			go = if can
				then function()
					remote:FireServer("BuyLicence")
				end
				else nil
		else
			label = `LEVEL {T.level}`
			note = `Needs the {T.name} licence`
		end
	else
		local can, why = Shop.canBuyVehicle(profile, id)
		tone = C.orange
		label = if can then `BUY  {commas(of.price)}` else string.upper(tostring(why))
		go = if can
			then function()
				remote:FireServer("BuyVehicle", id)
			end
			else nil
	end
	-- a price they can't reach yet, with its commas and how far along they are
	local price = if owned or id == loaner
		then nil
		elseif of.tier == profile.tier + 1 then Company.licencePrice(profile, of.tier)
		else of.price
	if not go and price and string.find(label, "^NEED %d") then
		label = `{commas(profile.coins)} / {commas(price)}`
	end
	left({
		Size = UDim2.fromOffset(430, 16),
		Position = UDim2.fromOffset(360, 212),
		Text = note,
		TextColor3 = C.muted,
		Parent = hero,
	}, true)
	local action = Ui.button(hero, label, tone, UDim2.fromOffset(428, 58), UDim2.fromOffset(360, 234))
	if go then
		action.Activated:Connect(go)
	else
		Ui.disable(action)
	end

	-- its own upgrades
	left({
		Size = UDim2.fromOffset(500, 22),
		Position = UDim2.new(0.5, LEFT + COLUMN + 14, 0, 410),
		Text = string.upper(of.name) .. " UPGRADES",
		Parent = s,
	})
	for k, key in Shop.upgradesFor(id) do
		local u, lvl = Config.Upgrades[key], levels[key] or 0
		local can, cost, why = Shop.canBuyUpgrade(profile, id, key)
		local tile = make("TextButton", {
			Size = UDim2.fromOffset(262, 128),
			Position = UDim2.new(0.5, LEFT + COLUMN + 12 + (k - 1) % 3 * 273, 0, 440 + (k - 1) // 3 * 136),
			BackgroundColor3 = C.panel,
			AutoButtonColor = can,
			Text = "",
			Parent = s,
		}, {
			Ui.corner(6),
			make("UIStroke", {
				Color = if can then C.green else C.line,
				Thickness = if can then 1.5 else 1,
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
			}),
		})
		Ui.icon(tile, "upgrade_" .. key, UDim2.fromOffset(60, 60), UDim2.fromOffset(8, 8))
		left({
			Size = UDim2.new(1, -86, 0, 20),
			Position = UDim2.fromOffset(76, 14),
			Text = string.upper(u.name),
			Stroke = 0,
			Parent = tile,
		})
		left({
			Size = UDim2.new(1, -86, 0, 14),
			Position = UDim2.fromOffset(76, 40),
			Text = EFFECT[key],
			TextColor3 = C.muted,
			Parent = tile,
		}, true)
		for pip = 1, Config.UpgradeMaxLevel do
			make("Frame", {
				Size = UDim2.fromOffset(45, 8),
				Position = UDim2.fromOffset(10 + (pip - 1) * 49, 78),
				BackgroundColor3 = if pip <= lvl then C.green else C.dark,
				BorderSizePixel = 0,
				Parent = tile,
			})
		end
		if cost then
			Ui.coin(tile, 20, UDim2.fromOffset(10, 98))
		end
		left({
			Size = UDim2.fromOffset(120, 20),
			Position = UDim2.fromOffset(if cost then 36 else 10, 98),
			Text = if cost then commas(cost) else "MAXED",
			TextColor3 = if can then C.gold else C.muted,
			Stroke = 0,
			Parent = tile,
		})
		Ui.text({
			Size = UDim2.fromOffset(100, 18),
			Position = UDim2.new(1, -110, 0, 99),
			Text = if can then "UPGRADE" elseif owned or not cost then "" else tostring(why),
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = if can then C.green else C.muted,
			Stroke = 0,
			Parent = tile,
		})
		if can then
			tile.Activated:Connect(function()
				if Ui.onClick then
					Ui.onClick()
				end
				scrolled = list.CanvasPosition
				remote:FireServer("BuyUpgrade", { id, key }) -- the screen redraws when the new profile arrives
			end)
		end
	end
end

return GarageScreen
