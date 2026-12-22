-- The COMPANY screen (rules in shared/Company.luau): COURIERS you've hired and who's looking for work, LANDMARKS to buy
-- and travel to, and GO GLOBAL. The server sends it all in one message and checks everything asked for.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Career = require(Shared:WaitForChild("Career"))
local Company = require(Shared:WaitForChild("Company"))
local Growth = require(Shared:WaitForChild("Growth"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make

local CompanyScreen = {}

local COLOURS = { "ff9a2e", "e8443a", "ec4899", "8b5cf6", "3a7bf0", "1fb5a8", "43b85c", "ffd23f" } -- (as CompanyServer)
local LEFT = -600
local page = "COURIERS"
local picking: string? = nil -- the courier whose vehicle is being changed
local sure: string? = nil -- the market waiting on "are you sure"

export type Context = {
	root: Frame,
	remote: RemoteEvent,
	commas: (number) -> string,
	backToBoard: () -> (),
	onJob: () -> boolean,
}

-- 1,234 / 45.6K / 7.8M: big numbers short enough for a card
local function short(n: number): string
	if n >= 1e6 then
		return string.format(if n >= 1e8 then "%.0fM" else "%.1fM", n / 1e6)
	elseif n >= 1e4 then
		return string.format(if n >= 1e5 then "%.0fK" else "%.1fK", n / 1e3)
	end
	return (string.gsub(tostring(math.floor(n + 0.5)), "^(%d)(%d%d%d)$", "%1,%2"))
end

local function left(props: { [string]: any }, plain: boolean?): TextLabel
	props.TextXAlignment = Enum.TextXAlignment.Left
	return Ui.text(props, plain)
end

-- A courier's portrait on their company's colour.
local function portrait(parent: Instance, id: string, size: number, pos: UDim2, colour: Color3): Frame
	local f = make("Frame", {
		Size = UDim2.fromOffset(size, size),
		Position = pos,
		BackgroundColor3 = colour,
		ClipsDescendants = true,
		Parent = parent,
	}, {
		Ui.corner(6),
		make("UIGradient", {
			Rotation = 90,
			Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(130, 130, 150)),
		}),
	})
	Ui.icon(f, "crew_" .. id, UDim2.fromScale(1, 1), UDim2.new(), string.upper(string.sub(id, 1, 1)), colour)
	return f
end
CompanyScreen.portrait = portrait

local function click(b: TextButton, fn: () -> ())
	b.Activated:Connect(function()
		if Ui.onClick then
			Ui.onClick()
		end
		fn()
	end)
end

local function outline(colour: Color3, thickness: number): UIStroke
	return make("UIStroke", {
		Color = colour,
		Thickness = thickness,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
	})
end

---------------------------------------------------------------------------- couriers

local function couriers(s: Frame, ctx: Context, data: any, redraw: () -> ())
	local profile, colour = data.profile, Color3.fromHex(data.colour)
	local crew = profile.company.crew
	local slots = Company.slots(profile)
	local price = Company.hirePrice(profile)
	local W, H, PER = 232, 150, 5
	local grid = make("ScrollingFrame", {
		Size = UDim2.fromOffset(PER * (W + 8) + 8, 2 * (H + 8)),
		Position = UDim2.new(0.5, LEFT, 0, 204),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.fromOffset(0, math.ceil(slots / PER) * (H + 8)),
		ScrollBarThickness = if slots > 10 then 5 else 0,
		ScrollBarImageColor3 = colour,
		Parent = s,
	})
	for k = 1, slots do
		local at = UDim2.fromOffset((k - 1) % PER * (W + 8) + 2, (k - 1) // PER * (H + 8) + 2)
		local m = crew[k]
		if not m then
			local empty = make("Frame", {
				Size = UDim2.fromOffset(W, H),
				Position = at,
				BackgroundColor3 = C.panel,
				BackgroundTransparency = 0.5,
				Parent = grid,
			}, { Ui.corner(6), outline(C.line, 1) })
			if k == #crew + 1 then
				Ui.text({
					Size = UDim2.new(1, -30, 0, 18),
					Position = UDim2.new(0, 15, 0.5, -9),
					Text = "Hire someone below",
					TextColor3 = C.muted,
					Parent = empty,
				}, true)
			end
			continue
		end
		local person = Company.byId[m.id]
		local stuck = data.stuck == m.id
		local driving = m.v ~= "" and profile.vehicles[m.v] == true
		local card = make("TextButton", {
			Size = UDim2.fromOffset(W, H),
			Position = at,
			BackgroundColor3 = C.panel,
			AutoButtonColor = true,
			Text = "",
			Parent = grid,
		}, { Ui.corner(6), outline(if stuck then C.red else C.line, if stuck then 2 else 1) })
		portrait(card, m.id, 74, UDim2.fromOffset(8, 8), colour)
		left({
			Size = UDim2.fromOffset(W - 98, 20),
			Position = UDim2.fromOffset(90, 10),
			Text = string.upper(person.name),
			Stroke = 0,
			Parent = card,
		})
		left({
			Size = UDim2.fromOffset(W - 98, 13),
			Position = UDim2.fromOffset(90, 33),
			Text = Company.Traits[person.trait].name,
			TextColor3 = C.orange,
			Parent = card,
		}, true)
		local lvl, into = Company.level(m.xp)
		left({
			Size = UDim2.fromOffset(W - 98, 13),
			Position = UDim2.fromOffset(90, 50),
			Text = `Level {lvl}`,
			TextColor3 = C.muted,
			Parent = card,
		}, true)
		local bar = make("Frame", {
			Size = UDim2.fromOffset(W - 98, 6),
			Position = UDim2.fromOffset(90, 68),
			BackgroundColor3 = C.dark,
			BorderSizePixel = 0,
			Parent = card,
		})
		make("Frame", {
			Size = UDim2.fromScale(math.max(into, 0.03), 1),
			BackgroundColor3 = colour,
			BorderSizePixel = 0,
			Parent = bar,
		})
		if driving then
			Ui.icon(card, "vehicle_" .. string.lower(m.v), UDim2.fromOffset(66, 52), UDim2.fromOffset(8, 90))
		end
		left({
			Size = UDim2.fromOffset(W - 90, 14),
			Position = UDim2.fromOffset(80, 94),
			Text = if driving then Career.of[m.v].name else "On foot",
			TextColor3 = C.muted,
			Parent = card,
		}, true)
		left({
			Size = UDim2.fromOffset(W - 90, 20),
			Position = UDim2.fromOffset(80, 114),
			Text = if stuck then "BROKEN DOWN!" else `{short(Company.rate(profile, m))} / min`,
			TextColor3 = if stuck then C.red else C.gold,
			Stroke = 0,
			Parent = card,
		})
		click(card, function()
			picking = m.id
			redraw()
		end)
	end

	-- who's looking for work: you see exactly who you're getting, and for how much
	left({
		Size = UDim2.fromOffset(700, 20),
		Position = UDim2.new(0.5, LEFT + 2, 0, 528),
		Text = if price then "LOOKING FOR WORK TODAY" else "EVERY DESK IS TAKEN",
		TextColor3 = if price then C.text else C.muted,
		Parent = s,
	})
	if #crew > 0 then
		Ui.button(s, "BEST VEHICLES FOR EVERYONE", C.blue, UDim2.fromOffset(300, 34), UDim2.new(0.5, 300, 0, 150)).Activated
			:Connect(function()
				ctx.remote:FireServer("BestFit")
			end)
	end
	for k, id in data.looking do
		local person = Company.byId[id]
		local trait = Company.Traits[person.trait]
		local card = make("Frame", {
			Size = UDim2.fromOffset(394, 146),
			Position = UDim2.new(0.5, LEFT + 2 + (k - 1) * 402, 0, 556),
			BackgroundColor3 = C.panel,
			Parent = s,
		}, { Ui.corner(6), outline(C.line, 1) })
		portrait(card, id, 126, UDim2.fromOffset(10, 10), C.raised)
		left({
			Size = UDim2.fromOffset(236, 24),
			Position = UDim2.fromOffset(148, 10),
			Text = string.upper(person.name),
			Parent = card,
		})
		left({
			Size = UDim2.fromOffset(236, 15),
			Position = UDim2.fromOffset(148, 37),
			Text = person.bio,
			TextColor3 = C.muted,
			Parent = card,
		}, true)
		left({
			Size = UDim2.fromOffset(236, 14),
			Position = UDim2.fromOffset(148, 60),
			Text = `{trait.name}:  {trait.text}`,
			TextColor3 = C.orange,
			Parent = card,
		}, true)
		local b = Ui.button(
			card,
			if price then `HIRE  {short(price)}` else "NO DESKS LEFT",
			C.green,
			UDim2.fromOffset(236, 46),
			UDim2.fromOffset(148, 90)
		)
		if price and profile.coins >= price then
			b.Activated:Connect(function()
				ctx.remote:FireServer("Hire", id)
			end)
		else
			Ui.disable(b)
		end
	end
end

-- Who drives what: every vehicle they own, over the screen.
local function picker(s: Frame, ctx: Context, data: any, redraw: () -> ())
	local profile, colour = data.profile, Color3.fromHex(data.colour)
	local id = picking :: string
	local person = Company.byId[id]
	if not Company.member(profile, id) then
		picking = nil
		return
	end
	local shade = make("TextButton", {
		Size = UDim2.new(1, 0, 0, 720),
		BackgroundColor3 = C.ink,
		BackgroundTransparency = 0.25,
		AutoButtonColor = false,
		Text = "",
		ZIndex = 20,
		Parent = s,
	})
	local function done()
		picking = nil
		redraw()
	end
	shade.Activated:Connect(done)
	local card = Ui.card(shade, UDim2.fromOffset(880, 470), UDim2.new(0.5, -440, 0, 100))
	card.Active = true
	portrait(card, id, 96, UDim2.fromOffset(18, 18), colour)
	left({
		Size = UDim2.fromOffset(480, 34),
		Position = UDim2.fromOffset(130, 20),
		Text = string.upper(person.name),
		Parent = card,
	})
	left({
		Size = UDim2.fromOffset(480, 18),
		Position = UDim2.fromOffset(130, 58),
		Text = person.bio,
		TextColor3 = C.muted,
		Parent = card,
	}, true)
	left({
		Size = UDim2.fromOffset(480, 18),
		Position = UDim2.fromOffset(130, 84),
		Text = `{Company.Traits[person.trait].name}:  {Company.Traits[person.trait].text}`,
		TextColor3 = C.orange,
		Parent = card,
	}, true)
	Ui.button(card, "X", C.red, UDim2.fromOffset(44, 44), UDim2.new(1, -60, 0, 16)).Activated:Connect(done)
	Ui.button(card, "LET GO", C.raised, UDim2.fromOffset(150, 44), UDim2.new(1, -224, 0, 16)).Activated
		:Connect(function()
			picking = nil
			ctx.remote:FireServer("LetGo", id)
		end)
	local users = {}
	for _, other in profile.company.crew do
		users[other.v] = other.id
	end
	local n = 0
	for k = #Career.order, 1, -1 do
		local v = Career.order[k]
		if not profile.vehicles[v] then
			continue
		end
		local yours, theirs = v == profile.equipped, users[v] == id
		local tile = make("TextButton", {
			Size = UDim2.fromOffset(134, 100),
			Position = UDim2.fromOffset(18 + n % 6 * 142, 134 + n // 6 * 108),
			BackgroundColor3 = if theirs then C.raised else C.dark,
			AutoButtonColor = not yours,
			Text = "",
			Parent = card,
		}, { Ui.corner(6), outline(if theirs then C.orange else C.line, if theirs then 2 else 1) })
		local icon = Ui.icon(
			tile,
			"vehicle_" .. string.lower(v),
			UDim2.fromOffset(92, 70),
			UDim2.fromOffset(21, 2),
			string.sub(v, 1, 1),
			C.grey
		)
		if yours and icon and icon:IsA("ImageLabel") then
			icon.ImageTransparency = 0.6
		end
		Ui.text({
			Size = UDim2.new(1, -8, 0, 14),
			Position = UDim2.fromOffset(4, 80),
			Text = if yours then "You're riding it" else Career.of[v].name,
			TextColor3 = if yours then C.muted else C.text,
			Parent = tile,
		}, true)
		if users[v] and not theirs then
			portrait(tile, users[v], 28, UDim2.new(1, -32, 0, 4), colour)
		end
		if not yours then
			click(tile, function()
				picking = nil
				ctx.remote:FireServer("Assign", { id, v })
			end)
		end
		n += 1
	end
end

---------------------------------------------------------------------------- landmarks

local function landmarks(s: Frame, ctx: Context, data: any)
	local profile = data.profile
	for k, site in Company.Sites do
		local owned = profile.buildings[site.id] == true
		local can, why = Company.canBuySite(profile, site.id)
		local card = make("Frame", {
			Size = UDim2.fromOffset(293, 164),
			Position = UDim2.new(0.5, LEFT + 2 + (k - 1) % 4 * 301, 0, 204 + (k - 1) // 4 * 170),
			BackgroundColor3 = C.panel,
			ClipsDescendants = true,
			Parent = s,
		}, { Ui.corner(6), outline(if owned then Color3.fromHex(data.colour) else C.line, if owned then 2 else 1) })
		local photo = Ui.icon(card, "site_" .. site.id, UDim2.new(1, 0, 0, 104), UDim2.new(), "?", C.raised)
		if photo and photo:IsA("ImageLabel") then
			photo.ScaleType = Enum.ScaleType.Crop
			photo.ImageColor3 = if owned then Color3.new(1, 1, 1) else Color3.fromRGB(165, 170, 185)
			make("UIGradient", {
				Rotation = 90,
				Transparency = NumberSequence.new({
					NumberSequenceKeypoint.new(0, 0),
					NumberSequenceKeypoint.new(0.55, 0),
					NumberSequenceKeypoint.new(1, 1),
				}),
				Parent = photo,
			})
		end
		left({
			Size = UDim2.new(1, -20, 0, 20),
			Position = UDim2.fromOffset(10, 80),
			Text = string.upper(site.name),
			Parent = card,
		})
		left({
			Size = UDim2.new(1, -20, 0, 14),
			Position = UDim2.fromOffset(10, 104),
			Text = site.text,
			TextColor3 = if owned then C.green else C.muted,
			Parent = card,
		}, true)
		local busy = ctx.onJob()
		local label = if owned
			then (if busy then "FINISH YOUR JOB FIRST" else "TRAVEL THERE")
			elseif can then `BUY  {short(site.price)}`
			elseif string.find(why or "", "^Need") then `NEED {short(site.price)}`
			else string.upper(why or "")
		local b = Ui.button(
			card,
			label,
			if owned then C.blue else C.orange,
			UDim2.new(1, -20, 0, 34),
			UDim2.fromOffset(10, 123)
		)
		if owned and not busy then
			b.Activated:Connect(function()
				Ui.close()
				ctx.remote:FireServer("Travel", site.id)
			end)
		elseif can then
			b.Activated:Connect(function()
				ctx.remote:FireServer("BuySite", site.id)
			end)
		else
			Ui.disable(b)
		end
	end
end

---------------------------------------------------------------------------- going global

local function global(s: Frame, ctx: Context, data: any, redraw: () -> ())
	local profile = data.profile
	local prestige = profile.prestige
	local can, why = Company.canGoGlobal(profile)
	local market = Company.market(profile)
	-- where you are, and what selling up would bring
	local card = Ui.card(s, UDim2.fromOffset(594, 220), UDim2.new(0.5, LEFT + 2, 0, 204))
	Ui.icon(card, market.icon, UDim2.fromOffset(120, 120), UDim2.fromOffset(18, 14))
	left({
		Size = UDim2.fromOffset(430, 14),
		Position = UDim2.fromOffset(154, 18),
		Text = if prestige.runs > 0 then `RUN {prestige.runs + 1}  ·  NOW IN` else "NOW IN",
		TextColor3 = C.muted,
		Parent = card,
	}, true)
	left({
		Size = UDim2.fromOffset(430, 36),
		Position = UDim2.fromOffset(154, 34),
		Text = string.upper(market.id),
		Parent = card,
	})
	left({
		Size = UDim2.fromOffset(430, 17),
		Position = UDim2.fromOffset(154, 74),
		Text = market.text,
		TextColor3 = C.orange,
		Parent = card,
	}, true)
	left({
		Size = UDim2.fromOffset(430, 17),
		Position = UDim2.fromOffset(154, 102),
		Text = `Sell up now: {short(Company.value(profile))}, for {Company.stars(profile)} Global Stars`,
		Parent = card,
	}, true)
	left({
		Size = UDim2.fromOffset(558, 14),
		Position = UDim2.fromOffset(18, 138),
		Text = "YOU KEEP  skills, mastery, the Dex, Overtime, paint",
		TextColor3 = C.green,
		Parent = card,
	}, true)
	left({
		Size = UDim2.fromOffset(558, 14),
		Position = UDim2.fromOffset(18, 157),
		Text = "YOU SELL  coins, level, vehicles, couriers, landmarks",
		TextColor3 = C.red,
		Parent = card,
	}, true)
	left({
		Size = UDim2.fromOffset(558, 26),
		Position = UDim2.fromOffset(18, 182),
		Text = if can then "READY! PICK WHERE TO GO NEXT" else `FIRST: {string.upper(why or "")}`,
		TextColor3 = if can then C.green else C.muted,
		Parent = card,
	})

	-- the three places on offer
	for k, id in Company.offers(profile) do
		local m = Company.marketById[id]
		local post = make("Frame", {
			Size = UDim2.fromOffset(192, 272),
			Position = UDim2.new(0.5, LEFT + 2 + (k - 1) * 201, 0, 432),
			BackgroundColor3 = C.panel,
			Parent = s,
		}, { Ui.corner(6), outline(if can then C.orange else C.line, if can then 1.5 else 1) })
		Ui.icon(post, m.icon, UDim2.fromOffset(100, 100), UDim2.fromOffset(46, 8))
		Ui.text({
			Size = UDim2.new(1, -16, 0, 24),
			Position = UDim2.fromOffset(8, 112),
			Text = string.upper(m.id),
			Parent = post,
		})
		Ui.text({
			Size = UDim2.new(1, -20, 0, 66),
			Position = UDim2.fromOffset(10, 142),
			Text = m.text,
			TextScaled = false,
			TextSize = 15,
			TextWrapped = true,
			TextYAlignment = Enum.TextYAlignment.Top,
			TextColor3 = C.muted,
			Parent = post,
		}, true)
		local stamps = prestige.stamps[id]
		if stamps then
			Ui.pill(
				Ui.row(post, UDim2.fromOffset(100, 20), UDim2.fromOffset(8, 8)),
				if stamps > 1 then `BEEN x{stamps}` else "BEEN",
				C.green,
				20
			)
		end
		local b = Ui.button(
			post,
			if sure == id then "SELL EVERYTHING?" else "GO",
			if sure == id then C.red else C.orange,
			UDim2.new(1, -20, 0, 46),
			UDim2.new(0, 10, 1, -56)
		)
		if not can then
			Ui.disable(b)
		else
			b.Activated:Connect(function()
				if sure == id then
					sure = nil
					ctx.remote:FireServer("GoGlobal", id)
				else
					sure = id
					redraw()
				end
			end)
		end
	end

	-- the stars, and what they buy for good
	local shop = Ui.card(s, UDim2.fromOffset(594, 500), UDim2.new(0.5, 6, 0, 204))
	left({
		Size = UDim2.fromOffset(300, 28),
		Position = UDim2.fromOffset(18, 16),
		Text = "GLOBAL STARS",
		Parent = shop,
	})
	Ui.text({
		Size = UDim2.fromOffset(150, 34),
		Position = UDim2.new(1, -168, 0, 13),
		Text = `★ {prestige.stars}`,
		TextXAlignment = Enum.TextXAlignment.Right,
		TextColor3 = C.gold,
		Parent = shop,
	})
	left({
		Size = UDim2.fromOffset(558, 15),
		Position = UDim2.fromOffset(18, 50),
		Text = "What you buy here stays with you on every run",
		TextColor3 = C.muted,
		Parent = shop,
	}, true)
	local rows = table.clone(Career.Prestige.order)
	table.insert(rows, "Fame")
	for k, id in rows do
		local perk = Career.Prestige.perks[id]
		local have = prestige.perks[id] or 0
		local ok, price = Company.canBuyPerk(profile, id)
		local row = make("Frame", {
			Size = UDim2.new(1, -28, 0, 62),
			Position = UDim2.fromOffset(14, 78 + (k - 1) * 69),
			BackgroundColor3 = C.raised,
			Parent = shop,
		}, { Ui.corner(4) })
		left({
			Size = UDim2.fromOffset(330, 20),
			Position = UDim2.fromOffset(12, 9),
			Text = if perk then string.upper(perk.name) else "FAME",
			Stroke = 0,
			Parent = row,
		})
		left({
			Size = UDim2.fromOffset(330, 14),
			Position = UDim2.fromOffset(12, 35),
			Text = if perk
				then perk.text
				else string.format(
					"All pay x%.2f, up from x%.2f. Never runs out",
					Growth.famePay(have + 1),
					Growth.famePay(have)
				),
			TextColor3 = C.muted,
			Parent = row,
		}, true)
		Ui.text({
			Size = UDim2.fromOffset(60, 20),
			Position = UDim2.new(1, -206, 0, 21),
			Text = if perk then `{have}/{perk.max}` else tostring(have),
			TextColor3 = if have > 0 then C.gold else C.muted,
			Stroke = 0,
			Parent = row,
		})
		local b = Ui.button(
			row,
			if price then `★ {price}` else "MAXED",
			C.orange,
			UDim2.fromOffset(124, 42),
			UDim2.new(1, -134, 0, 10)
		)
		if ok then
			b.Activated:Connect(function()
				ctx.remote:FireServer("BuyPerk", id)
			end)
		else
			Ui.disable(b)
		end
	end
end

---------------------------------------------------------------------------- the screen

function CompanyScreen.show(ctx: Context, data: any)
	data.colour = data.colour or COLOURS[1]
	local colour = Color3.fromHex(data.colour)
	local s = Ui.screen(ctx.root, "COMPANY", colour, function()
		picking, sure = nil, nil
		ctx.backToBoard()
	end)
	local function redraw()
		CompanyScreen.show(ctx, data)
	end
	local profile = data.profile
	Ui.coin(s, 30, UDim2.new(0.5, 90, 0, 22))
	left({
		Size = UDim2.fromOffset(230, 32),
		Position = UDim2.new(0.5, 128, 0, 21),
		Text = ctx.commas(profile.coins),
		TextColor3 = C.gold,
		Parent = s,
	})
	if profile.tier >= Company.FROM_TIER then
		-- the name on the vans, and their colour
		local box = make("TextBox", {
			Size = UDim2.fromOffset(430, 40),
			Position = UDim2.new(0.5, LEFT + 2, 0, 90),
			BackgroundColor3 = C.panel,
			FontFace = Ui.font(Enum.FontWeight.Heavy, true),
			TextSize = 22,
			TextColor3 = colour,
			Text = data.name,
			TextXAlignment = Enum.TextXAlignment.Left,
			ClearTextOnFocus = false,
			Parent = s,
		}, { Ui.corner(6), outline(C.line, 1), make("UIPadding", { PaddingLeft = UDim.new(0, 14) }) })
		box.FocusLost:Connect(function()
			if box.Text ~= data.name then
				ctx.remote:FireServer("CompanyName", box.Text)
			end
		end)
		for k, hex in COLOURS do
			local on = hex == data.colour
			local dot = make("TextButton", {
				Size = UDim2.fromOffset(32, 32),
				Position = UDim2.new(0.5, LEFT + 446 + (k - 1) * 38, 0, 94),
				BackgroundColor3 = Color3.fromHex(hex),
				AutoButtonColor = true,
				Text = "",
				Parent = s,
			}, { Ui.corner(6), outline(if on then Color3.new(1, 1, 1) else C.line, if on then 2.5 else 1) })
			click(dot, function()
				ctx.remote:FireServer("CompanyColour", hex)
			end)
		end
		Ui.text({
			Size = UDim2.fromOffset(420, 24),
			Position = UDim2.new(0.5, 180, 0, 92),
			Text = `CREW EARNS {short(Company.total(profile))} / MIN`,
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = C.gold,
			Parent = s,
		})
		Ui.text({
			Size = UDim2.fromOffset(420, 14),
			Position = UDim2.new(0.5, 180, 0, 120),
			Text = "They pay in every time you deliver, and while you're away",
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = C.muted,
			Parent = s,
		}, true)
		for k, name in { "COURIERS", "LANDMARKS", "GO GLOBAL" } do
			local b = Ui.button(
				s,
				name,
				if name == page then colour else C.raised,
				UDim2.fromOffset(190, 42),
				UDim2.new(0.5, LEFT + 2 + (k - 1) * 200, 0, 146)
			)
			b.Activated:Connect(function()
				page, picking, sure = name, nil, nil
				redraw()
			end)
		end
	else -- between companies: only the stars to spend
		page = "GO GLOBAL"
		left({
			Size = UDim2.fromOffset(900, 26),
			Position = UDim2.new(0.5, LEFT + 2, 0, 150),
			Text = "YOUR NEXT COMPANY OPENS AT DEPOT BOSS",
			TextColor3 = C.muted,
			Parent = s,
		})
	end
	if page == "COURIERS" then
		couriers(s, ctx, data, redraw)
		if picking then
			picker(s, ctx, data, redraw)
		end
	elseif page == "LANDMARKS" then
		landmarks(s, ctx, data)
	else
		global(s, ctx, data, redraw)
	end
end

return CompanyScreen
