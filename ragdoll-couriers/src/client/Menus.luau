-- The menus: Garage, Store, Delivery Dex, Daily and Settings. Moved out of Courier.client so each
-- file stays readable; Courier.client creates them with what they need from it (see Menus.new).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Items = require(Shared:WaitForChild("Items"))
local Shop = require(Shared:WaitForChild("Shop"))
local UiIcons = require(Shared:WaitForChild("UiIcons"))
local Daily = require(Shared:WaitForChild("Daily"))
local Season = require(Shared:WaitForChild("Season"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make

local Menus = {}

export type Context = {
	root: Frame, -- the HUD's root (Ui.root)
	remote: RemoteEvent,
	player: Player,
	commas: (number) -> string,
	backToBoard: () -> (), -- reopen the job board when a menu closes
	getJob: () -> any?,
	getPreset: () -> number,
	setPreset: (number) -> (),
}

function Menus.new(ctx: Context)
	local root, remote, player, commas, backToBoard = ctx.root, ctx.remote, ctx.player, ctx.commas, ctx.backToBoard

	-- The garage: vehicles down the left; the selected one's stats, its button, and the upgrades on the right.
	local garageSelected: string? = nil
	local UPGRADE_ORDER = { "engine", "suspension", "brakes", "padding", "cargo" }
	local STATS = {
		{
			"Speed",
			C.red,
			function(v)
				return v.speed
			end,
		},
		{
			"Acceleration",
			C.orange,
			function(v)
				return v.accel
			end,
		},
		{
			"Handling",
			C.blue,
			function(v)
				return (v.turn + v.grip) / 2
			end,
		},
		{
			"Toughness",
			C.green,
			function(v)
				return (v.upright + v.crashResist) / 2
			end,
		},
		{
			"Protection",
			C.purple,
			function(v)
				return v.protect
			end,
		},
	}
	local statMax = {}
	for k, stat in STATS do
		statMax[k] = 0
		for _, v in Config.Vehicles do
			statMax[k] = math.max(statMax[k], stat[3](v))
		end
	end

	local function showGarage(profile: any)
		local s = Ui.screen(root, "GARAGE", nil, backToBoard)
		garageSelected = garageSelected or profile.equipped
		for k, id in Config.VehicleOrder do
			local v = Config.Vehicles[id]
			local on = id == garageSelected
			local row = make("TextButton", {
				Size = UDim2.fromOffset(300, 80),
				Position = UDim2.new(0.5, -575, 0, 100 + (k - 1) * 92),
				BackgroundColor3 = if on then Color3.fromRGB(255, 236, 190) else C.cream,
				Text = "",
				AutoButtonColor = true,
				Parent = s,
			}, { Ui.corner(14), Ui.outline(if on then 5 else 3, if on then C.gold else C.ink) })
			Ui.icon(
				row,
				"vehicle_" .. string.lower(id),
				UDim2.fromOffset(64, 64),
				UDim2.fromOffset(8, 8),
				string.sub(v.name, 1, 1),
				C.orange
			)
			Ui.text({
				Size = UDim2.new(1, -96, 0, 32),
				Position = UDim2.fromOffset(84, 8),
				Text = v.name,
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = row,
			}, true)
			local tags = Ui.row(row, UDim2.new(1, -96, 0, 26), UDim2.fromOffset(82, 44))
			if id == profile.equipped then
				Ui.pill(tags, "RIDING", C.green, 24)
			elseif profile.vehicles[id] then
				Ui.pill(tags, "OWNED", C.blue, 24)
			elseif profile.level < v.level then
				Ui.pill(tags, "LEVEL " .. v.level, C.grey, 24)
			else
				Ui.pill(tags, commas(v.price), C.orange, 24)
			end
			row.Activated:Connect(function()
				garageSelected = id
				showGarage(profile)
			end)
		end
		-- promotions: the coin sink that never runs out (a star on your name tag, +10% pay each, for good)
		local canPromote, promoteCost, promoteWhy = Shop.canPromote(profile)
		local rank = profile.rank or 0
		local promoteLabel = if not promoteCost
			then `★{rank}: TOP RANK`
			elseif canPromote then `PROMOTE TO ★{rank + 1}: {commas(promoteCost)}`
			else `★{rank + 1}: {string.upper(tostring(promoteWhy))}`
		local promote = Ui.button(s, promoteLabel, C.gold, UDim2.fromOffset(300, 60), UDim2.new(0.5, -575, 0, 568))
		if canPromote then
			promote.Activated:Connect(function()
				remote:FireServer("Promote")
			end)
		else
			Ui.disable(promote)
		end
		Ui.text({
			Size = UDim2.fromOffset(300, 22),
			Position = UDim2.new(0.5, -575, 0, 634),
			Text = "Each star: +10% pay, for good",
			Parent = s,
		})

		local id = garageSelected :: string
		local v = Config.Vehicles[id]
		local panel = Ui.card(s, UDim2.fromOffset(820, 540), UDim2.new(0.5, -245, 0, 100))
		Ui.text({
			Size = UDim2.fromOffset(400, 44),
			Position = UDim2.fromOffset(24, 14),
			Text = v.name,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = panel,
		}, true)
		Ui.coin(panel, 28, UDim2.new(1, -230, 0, 22))
		Ui.text({
			Size = UDim2.fromOffset(190, 30),
			Position = UDim2.new(1, -196, 0, 21),
			Text = commas(profile.coins),
			TextXAlignment = Enum.TextXAlignment.Left,
			TextColor3 = C.gold,
			Parent = panel,
		})
		for k, stat in STATS do
			local y = 66 + (k - 1) * 30
			Ui.text({
				Size = UDim2.fromOffset(150, 22),
				Position = UDim2.fromOffset(24, y),
				Text = stat[1],
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = panel,
			}, true)
			local fill = Ui.bar(panel, UDim2.fromOffset(300, 20), UDim2.fromOffset(180, y + 1), stat[2])
			fill.Size = UDim2.fromScale(math.max(0.06, stat[3](v) / math.max(statMax[k], 1e-6)), 1)
		end
		-- the selected vehicle's button
		local label, colour, go = "", C.grey, nil
		if id == profile.equipped then
			label = "RIDING"
		elseif profile.vehicles[id] then
			local can, why = Shop.canEquip(profile, id, ctx.getJob() ~= nil)
			label, colour = if can then "RIDE IT" else string.upper(tostring(why)), C.green
			go = if can
				then function()
					remote:FireServer("Equip", id)
				end
				else nil
		else
			local can, why = Shop.canBuyVehicle(profile, id)
			label, colour = if can then "BUY " .. commas(v.price) else string.upper(tostring(why)), C.orange
			go = if can
				then function()
					remote:FireServer("BuyVehicle", id)
				end
				else nil
		end
		local action = Ui.button(panel, label, colour, UDim2.fromOffset(280, 64), UDim2.new(1, -310, 0, 90))
		if go then
			action.Activated:Connect(go)
		else
			Ui.disable(action)
		end
		Ui.text({
			Size = UDim2.fromOffset(280, 20),
			Position = UDim2.new(1, -310, 0, 160),
			Text = "Upgrades work on every vehicle",
			TextColor3 = Color3.fromRGB(110, 110, 120),
			Parent = panel,
		}, true)
		-- paint: one swatch per Config.Paints colour (locked ones show the level they open at), then any
		-- Courier Season paints they've earned
		local swatches = {}
		for k, paint in Config.Paints do
			table.insert(swatches, { hex = paint.hex, level = paint.level, send = { "Paint", k } })
		end
		for _, hex in profile.seasonPaints or {} do
			table.insert(swatches, { hex = hex, level = 1, send = { "SeasonPaint", hex } })
		end
		local step = math.min(28.5, 283.5 / #swatches)
		for k, paint in swatches do
			local on = (profile.paint or "") == paint.hex
			local open = profile.level >= paint.level
			local sw = make("TextButton", {
				Size = UDim2.fromOffset(step - 3.5, step - 3.5),
				Position = UDim2.new(1, -310 + (k - 1) * step, 0, 194),
				BackgroundColor3 = if paint.hex == "" then C.cream else Color3.fromHex(paint.hex),
				Text = if paint.hex == "" then "F" elseif open then "" else tostring(paint.level),
				Font = Enum.Font.FredokaOne,
				TextScaled = true,
				TextColor3 = if paint.hex == "" then C.ink else Color3.new(1, 1, 1),
				AutoButtonColor = open,
				Parent = panel,
			}, { Ui.corner(7), Ui.outline(if on then 4 else 2, if on then C.gold else C.ink) })
			if not open then
				sw.BackgroundTransparency = 0.55 -- faded until unlocked
			else
				sw.Activated:Connect(function()
					remote:FireServer(table.unpack(paint.send))
				end)
			end
		end
		-- upgrades
		for k, key in UPGRADE_ORDER do
			local u = Config.Upgrades[key]
			local y = 236 + (k - 1) * 58
			local lvl = profile.upgrades[key] or 0
			Ui.icon(panel, "upgrade_" .. key, UDim2.fromOffset(42, 42), UDim2.fromOffset(20, y + 2)) -- no tile: the name says it
			Ui.text({
				Size = UDim2.fromOffset(160, 30),
				Position = UDim2.fromOffset(68, y + 8),
				Text = u.name,
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = panel,
			}, true)
			for pip = 1, Config.UpgradeMaxLevel do
				make("Frame", {
					Size = UDim2.fromOffset(28, 28),
					Position = UDim2.fromOffset(230 + (pip - 1) * 36, y + 9),
					BackgroundColor3 = if pip <= lvl then C.blue else C.creamDark,
					Parent = panel,
				}, { Ui.corner(7), Ui.outline(2) })
			end
			local can, cost, why = Shop.canBuyUpgrade(profile, key)
			if not cost then
				Ui.pill(Ui.row(panel, UDim2.fromOffset(220, 46), UDim2.fromOffset(470, y), true), "MAXED", C.grey, 30)
			else
				local b =
					Ui.button(panel, "  " .. commas(cost), C.green, UDim2.fromOffset(220, 46), UDim2.fromOffset(470, y))
				Ui.coin(b, 26, UDim2.fromOffset(16, 8))
				if can then
					b.Activated:Connect(function()
						remote:FireServer("BuyUpgrade", key)
					end)
				else
					Ui.disable(b)
					Ui.text({
						Size = UDim2.fromOffset(110, 20),
						Position = UDim2.fromOffset(700, y + 13),
						Text = tostring(why),
						TextColor3 = Color3.fromRGB(160, 60, 60),
						Parent = panel,
					}, true)
				end
			end
		end
	end

	-- The store: game passes and products with their real Robux prices (looked up from Roblox).
	local MarketplaceService = game:GetService("MarketplaceService")
	local prices: { [number]: number } = {}
	local storeTab = "passes"
	local function showStore(cat: any)
		local s = Ui.screen(root, "STORE", C.gold, backToBoard)
		local tabs = Ui.row(s, UDim2.fromOffset(600, 44), UDim2.new(0.5, -300, 0, 88), true)
		for _, t in { { "passes", "PASSES" }, { "products", "ITEMS" } } do
			local b, holder =
				Ui.button(tabs, t[2], if storeTab == t[1] then C.pink else C.grey, UDim2.fromOffset(160, 44))
			holder.LayoutOrder = if t[1] == "passes" then 1 else 2
			b.Activated:Connect(function()
				storeTab = t[1]
				showStore(cat)
			end)
		end
		local list = cat[storeTab]
		if #list == 0 then
			Ui.text({
				Size = UDim2.fromOffset(600, 40),
				Position = UDim2.new(0.5, -300, 0, 300),
				Text = "Coming soon!",
				Parent = s,
			})
		end
		-- cards in a scrolling grid: there can be more than fit on one screen
		local grid = make("ScrollingFrame", {
			Size = UDim2.fromOffset(1200, 520),
			Position = UDim2.new(0.5, -600, 0, 142),
			BackgroundTransparency = 1,
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			CanvasSize = UDim2.new(),
			ScrollBarThickness = 10,
			ScrollBarImageColor3 = C.gold,
			Parent = s,
		})
		make("UIGridLayout", {
			CellSize = UDim2.fromOffset(270, 250),
			CellPadding = UDim2.fromOffset(20, 18),
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Parent = grid,
		})
		make("UIPadding", { PaddingTop = UDim.new(0, 6), Parent = grid })
		for k, p in list do
			local c = Ui.card(grid, UDim2.fromOffset(270, 250))
			c.LayoutOrder = k
			Ui.icon(
				c,
				UiIcons.store[p.key],
				UDim2.fromOffset(90, 90),
				UDim2.new(0.5, -45, 0, 8),
				string.upper(string.sub(p.name, 1, 1)),
				if storeTab == "passes" then C.purple else C.pink
			)
			Ui.text(
				{ Size = UDim2.new(1, -20, 0, 32), Position = UDim2.fromOffset(10, 102), Text = p.name, Parent = c },
				true
			)
			Ui.text({
				Size = UDim2.new(1, -24, 0, 40),
				Position = UDim2.fromOffset(12, 136),
				Text = p.blurb,
				TextColor3 = Color3.fromRGB(100, 100, 110),
				Parent = c,
			}, true)
			local buy = Ui.button(
				c,
				if p.owned then "OWNED" elseif p.soon then "SOON" else "R$ ...",
				C.green,
				UDim2.new(1, -60, 0, 52),
				UDim2.new(0, 30, 1, -70)
			)
			if p.owned or p.soon then
				Ui.disable(buy)
				continue
			end
			local function label(price: number)
				if buy.Parent then
					(buy:FindFirstChildOfClass("TextLabel") :: TextLabel).Text = "R$ " .. commas(price)
				end
			end
			if prices[p.id] then
				label(prices[p.id])
			else
				task.spawn(function()
					local ok, info = pcall(
						MarketplaceService.GetProductInfo,
						MarketplaceService,
						p.id,
						if storeTab == "passes" then Enum.InfoType.GamePass else Enum.InfoType.Product
					)
					if ok and info and info.PriceInRobux then
						prices[p.id] = info.PriceInRobux
						label(info.PriceInRobux)
					end
				end)
			end
			buy.Activated:Connect(function()
				if storeTab == "passes" then
					MarketplaceService:PromptGamePassPurchase(player, p.id)
				else
					MarketplaceService:PromptProductPurchase(player, p.id)
				end
			end)
		end
		if storeTab == "products" then
			local odds = {}
			for _, o in cat.odds do
				table.insert(
					odds,
					`{o.chance * 100}% {if o.vehicle
						then Config.Vehicles[o.vehicle].name
						else commas(o.coins) .. " coins"}`
				)
			end
			Ui.text({
				Size = UDim2.fromOffset(1000, 26),
				Position = UDim2.new(0.5, -500, 1, -50),
				Text = "Mystery Crate odds: " .. table.concat(odds, "  ·  "),
				Parent = s,
			})
		end
	end

	-- The Delivery Dex: every object and how much of it you've collected; tap one for its 70 variants
	-- (a silhouette until you've delivered it); and the log of your last runs.
	local TIER_COLOUR = { E = Ui.rarity.Common, S = Ui.rarity.Rare, X = Ui.rarity.Epic, L = Ui.rarity.Legendary }
	local function tile(
		parent: Instance,
		itemId: number,
		name: string,
		label: string,
		colour: Color3,
		dark: boolean
	): TextButton
		local t = make(
			"TextButton",
			{ BackgroundColor3 = C.cream, Text = "", AutoButtonColor = true, Parent = parent },
			{
				Ui.corner(12),
				Ui.outline(4, colour),
			}
		)
		Ui.itemIcon(t, itemId, name, colour, UDim2.fromScale(0.62, 0.55), UDim2.fromScale(0.19, 0.05), dark)
		Ui.text(
			{ Size = UDim2.new(1, -8, 0.36, 0), Position = UDim2.new(0, 4, 0.61, 0), Text = label, Parent = t },
			true
		)
		return t
	end
	local function showDex(dex: any, baseId: string?, tab: string?)
		local s = Ui.screen(root, "DELIVERY DEX", C.teal, backToBoard)
		local panel = Ui.card(s, UDim2.fromOffset(1120, 560), UDim2.new(0.5, -560, 0, 100))
		local variants = #Items.spec.finishes * #Items.spec.colourways
		local total, have = 0, 0
		for _, b in Items.spec.bases do
			if b.ready then
				total += variants
			end
		end
		for _ in dex.collection do
			have += 1
		end
		local featured = dex.featured and (Items.find(dex.featured, "Plain", "Classic") :: any).base.name or "-"
		Ui.text({
			Size = UDim2.fromOffset(600, 30),
			Position = UDim2.fromOffset(500, 18),
			Text = `{commas(have)} / {commas(total)} collected  ·  streak {dex.streak}  ·  today: {featured} x3`,
			TextXAlignment = Enum.TextXAlignment.Right,
			Parent = panel,
		}, true)
		local tabs = Ui.row(panel, UDim2.fromOffset(480, 44), UDim2.fromOffset(16, 12))
		local function tabButton(label: string, on: boolean, order: number, go: () -> ())
			local b, holder = Ui.button(tabs, label, if on then C.teal else C.grey, UDim2.fromOffset(112, 42))
			holder.LayoutOrder = order
			b.Activated:Connect(go)
		end
		tabButton("OBJECTS", tab ~= "history" and tab ~= "shelf", 1, function()
			showDex(dex, nil, "objects")
		end)
		tabButton("HISTORY", tab == "history", 2, function()
			showDex(dex, nil, "history")
		end)
		tabButton("SHELF", tab == "shelf", 3, function()
			showDex(dex, nil, "shelf")
		end)
		if baseId then
			tabButton("BACK", false, 4, function()
				showDex(dex, nil, "objects")
			end)
		end
		local scroll = make("ScrollingFrame", {
			Size = UDim2.new(1, -32, 1, -84),
			Position = UDim2.fromOffset(16, 70),
			BackgroundTransparency = 1,
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			CanvasSize = UDim2.new(),
			ScrollBarThickness = 10,
			ScrollBarImageColor3 = C.ink,
			Parent = panel,
		})
		if tab == "shelf" and dex.shelf then
			-- your rarest deliveries on show, earning while you're away (src/shared/Shelf.luau)
			local shelf = dex.shelf
			scroll.Size = UDim2.new(1, -32, 1, -200)
			scroll.Position = UDim2.fromOffset(16, 186)
			Ui.text({
				Size = UDim2.new(1, -300, 0, 34),
				Position = UDim2.fromOffset(20, 70),
				Text = `YOUR SHELF EARNS {commas(shelf.rate)} COINS AN HOUR`,
				TextColor3 = C.gold,
				TextXAlignment = Enum.TextXAlignment.Left,
				Stroke = 3,
				Parent = panel,
			})
			Ui.text({
				Size = UDim2.new(1, -300, 0, 24),
				Position = UDim2.fromOffset(20, 108),
				Text = `Your {shelf.slots} rarest deliveries go on show. Deliver rarer items to earn more!`,
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = panel,
			}, true)
			Ui.text({
				Size = UDim2.new(1, -300, 0, 22),
				Position = UDim2.fromOffset(20, 136),
				Text = `Earns while you're away, up to {shelf.capHours} hours. More slots every 5 levels.`,
				TextColor3 = Color3.fromRGB(110, 110, 120),
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = panel,
			}, true)
			local collect = Ui.button(
				panel,
				if shelf.earned > 0 then `COLLECT +{commas(shelf.earned)}` else "NOTHING YET",
				C.green,
				UDim2.fromOffset(250, 70),
				UDim2.new(1, -276, 0, 80)
			)
			if shelf.earned > 0 then
				collect.Activated:Connect(function()
					Ui.disable(collect, "COLLECTING...")
					remote:FireServer("ShelfCollect")
				end)
			else
				Ui.disable(collect)
			end
			make(
				"UIGridLayout",
				{ CellSize = UDim2.fromOffset(124, 124), CellPadding = UDim2.fromOffset(10, 10), Parent = scroll }
			)
			for k = 1, shelf.slots do
				local id = shelf.ids[k]
				local item = id and Items.get(id) :: any
				if item then
					tile(scroll, id, item.name, `{item.name}\n{item.rarity}`, Ui.rarity[item.rarity], false)
				else
					tile(scroll, 1, "?", "EMPTY\nDeliver more!", C.grey, true)
				end
			end
			return
		end
		if tab == "history" then
			make("UIListLayout", { Padding = UDim.new(0, 6), Parent = scroll })
			if #dex.history == 0 then
				Ui.text({
					Size = UDim2.new(1, -10, 0, 34),
					Text = "No deliveries yet. Go and break something!",
					Parent = scroll,
				}, true)
			end
			for _, h in dex.history do
				local item = Items.get(h.i) :: any
				local r = make(
					"Frame",
					{ Size = UDim2.new(1, -16, 0, 52), BackgroundColor3 = C.creamDark, Parent = scroll },
					{ Ui.corner(10) }
				)
				if item then
					Ui.itemIcon(
						r,
						h.i,
						item.name,
						Ui.rarity[item.rarity],
						UDim2.fromOffset(44, 44),
						UDim2.fromOffset(4, 4)
					)
				end
				Ui.text({
					Size = UDim2.new(0.5, 0, 0, 28),
					Position = UDim2.fromOffset(58, 12),
					Text = `{item and item.name or "?"}  >  {h.l}`,
					TextXAlignment = Enum.TextXAlignment.Left,
					Parent = r,
				}, true)
				Ui.text({
					Size = UDim2.new(0.38, 0, 0, 26),
					Position = UDim2.new(0.6, 0, 0, 13),
					Text = `{h.c}%   +{commas(h.p)}   {os.date("%d %b %H:%M", h.t)}`,
					TextXAlignment = Enum.TextXAlignment.Right,
					Parent = r,
				}, true)
			end
			return
		end
		make("UIGridLayout", {
			CellSize = UDim2.fromOffset(124, 124),
			CellPadding = UDim2.fromOffset(10, 10),
			SortOrder = Enum.SortOrder.LayoutOrder,
			Parent = scroll,
		})
		-- what you've delivered comes first (less scrolling to find it), each group in its usual order
		local NOT_YET = 1000000
		if baseId then
			local first = (Items.find(baseId, "Plain", "Classic") :: any).id
			for id = first, first + variants - 1 do
				local item = Items.get(id) :: any
				local got = dex.collection[tostring(id)]
				local label = if got then `{item.name}\nx{got.n} · best {got.best}%` else `???\n{item.rarity}`
				tile(scroll, id, item.name, label, Ui.rarity[item.rarity], got == nil).LayoutOrder = id
					+ (if got then 0 else NOT_YET)
			end
			return
		end
		for _, b in Items.spec.bases do
			if b.ready then
				local first = (Items.find(b.id, "Plain", "Classic") :: any).id
				local count = 0
				for id = first, first + variants - 1 do
					count += if dex.collection[tostring(id)] then 1 else 0
				end
				local t = tile(scroll, first, b.name, `{b.name}\n{count}/{variants}`, TIER_COLOUR[b.tier], count == 0)
				t.LayoutOrder = first + (if count > 0 then 0 else NOT_YET)
				t.Activated:Connect(function()
					showDex(dex, b.id, "objects")
				end)
			end
		end
	end

	-- Daily: the login streak and today's three challenges, with progress bars.
	local function showDaily(data: any)
		local s = Ui.screen(root, "DAILY", C.gold, backToBoard)
		local top = Ui.card(s, UDim2.fromOffset(600, 92), UDim2.new(0.5, -300, 0, 96), C.gold)
		Ui.text({
			Size = UDim2.new(1, -30, 0, 44),
			Position = UDim2.fromOffset(15, 8),
			Text = `DAY {data.streak} LOGIN STREAK`,
			Stroke = 3,
			Parent = top,
		})
		Ui.text({ -- a reason to come back tomorrow
			Size = UDim2.new(1, -30, 0, 22),
			Position = UDim2.fromOffset(15, 56),
			Text = `Come back tomorrow: +{commas(Daily.reward(data.streak + 1))} coins`
				.. (if (data.streak + 1) % 7 == 0 then " (JACKPOT!)" else ""),
			Parent = top,
		})
		-- two columns: today's three challenges, and this week's two bigger quests
		local quests = {}
		for k, c in data.challenges do
			table.insert(quests, { c = c, x = -605, y = 236 + (k - 1) * 126 })
		end
		for k, c in data.weekly or {} do
			table.insert(quests, { c = c, x = 15, y = 236 + (k - 1) * 126 })
		end
		for _, x in { -605, 15 } do
			Ui.text({
				Size = UDim2.fromOffset(590, 30),
				Position = UDim2.new(0.5, x, 0, 200),
				Text = if x < 0 then "TODAY" else "THIS WEEK",
				Parent = s,
			})
		end
		for _, q in quests do
			local c = q.c
			local card = Ui.card(s, UDim2.fromOffset(590, 110), UDim2.new(0.5, q.x, 0, q.y))
			Ui.text({
				Size = UDim2.new(1, -170, 0, 32),
				Position = UDim2.fromOffset(20, 14),
				Text = c.text,
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = card,
			}, true)
			Ui.coin(card, 30, UDim2.new(1, -140, 0, 15))
			Ui.text({
				Size = UDim2.fromOffset(96, 32),
				Position = UDim2.new(1, -104, 0, 14),
				Text = "+" .. commas(c.reward),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextColor3 = C.gold,
				Parent = card,
			})
			local fill, label =
				Ui.bar(card, UDim2.new(1, -40, 0, 30), UDim2.fromOffset(20, 62), if c.done then C.green else C.blue)
			fill.Size = UDim2.fromScale(math.clamp(c.progress / c.target, 0, 1), 1)
			label.Text = if c.done then "DONE!" else `{commas(c.progress)} / {commas(c.target)}`
		end
		-- the Courier Season, under the weekly quests: tier, progress to the next, the final paint
		local season = data.season
		if season then
			local tier = Season.tier(season.points)
			local card = Ui.card(s, UDim2.fromOffset(590, 110), UDim2.new(0.5, 15, 0, 488))
			Ui.text({
				Size = UDim2.new(1, -40, 0, 32),
				Position = UDim2.fromOffset(20, 14),
				Text = `SEASON TIER {tier}/{Season.TIERS} · {season.daysLeft} `
					.. (if season.daysLeft == 1 then "DAY LEFT" else "DAYS LEFT"),
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = card,
			}, true)
			local fill, label = Ui.bar(card, UDim2.new(1, -40, 0, 30), UDim2.fromOffset(20, 62), C.blue)
			if tier >= Season.TIERS then
				fill.Size = UDim2.fromScale(1, 1)
				label.Text = `COMPLETE! {season.paint.name} paint is yours`
			else
				local into = season.points - tier * Season.POINTS
				fill.Size = UDim2.fromScale(into / Season.POINTS, 1)
				label.Text = `{into} / {Season.POINTS} · final prize: {season.paint.name} paint`
			end
		end
	end

	-- Settings: handling feel, music, sound effects, and a reset for when you're stuck.
	local function showSettings()
		local s = Ui.screen(root, "SETTINGS", C.purple, backToBoard)
		local c = Ui.card(s, UDim2.fromOffset(620, 550), UDim2.new(0.5, -310, 0, 90))
		local function rowLabel(y: number, label: string)
			Ui.text({
				Size = UDim2.fromOffset(220, 34),
				Position = UDim2.fromOffset(28, y + 10),
				Text = label,
				TextXAlignment = Enum.TextXAlignment.Left,
				Parent = c,
			}, true)
		end
		rowLabel(24, "Handling")
		for k, preset in Config.Presets do
			local b = Ui.button(
				c,
				string.upper(preset.name),
				if k == ctx.getPreset() then C.purple else C.grey,
				UDim2.fromOffset(110, 50),
				UDim2.fromOffset(250 + (k - 1) * 120, 24)
			)
			b.Activated:Connect(function()
				ctx.setPreset(k) -- straight away; the server saves it
				remote:FireServer("Setting", k)
				showSettings()
			end)
		end
		local function toggleRow(y: number, label: string, attribute: string, key: string)
			rowLabel(y, label)
			local isOn = player:GetAttribute(attribute) ~= false
			local b = Ui.button(
				c,
				if isOn then "ON" else "OFF",
				if isOn then C.green else C.grey,
				UDim2.fromOffset(150, 50),
				UDim2.fromOffset(250, y)
			)
			b.Activated:Connect(function()
				remote:FireServer("Setting", key)
				player:GetAttributeChangedSignal(attribute):Wait()
				showSettings()
			end)
		end
		toggleRow(104, "Music", "Music", "music")
		toggleRow(184, "Sound effects", "Sfx", "sfx")
		toggleRow(264, "Screen shake", "Motion", "motion") -- off: no shake or speed zoom (motion sickness)
		rowLabel(344, "Stuck?")
		local reset = Ui.button(c, "RESET VEHICLE (R)", C.orange, UDim2.fromOffset(300, 50), UDim2.fromOffset(250, 344))
		reset.Activated:Connect(function()
			Ui.close()
			remote:FireServer("Reset")
		end)
		rowLabel(420, "Codes")
		local box = make("TextBox", {
			Size = UDim2.fromOffset(190, 46),
			Position = UDim2.fromOffset(250, 422),
			BackgroundColor3 = Color3.new(1, 1, 1),
			PlaceholderText = "Enter a code",
			Text = "",
			Font = Enum.Font.FredokaOne,
			TextSize = 22,
			TextColor3 = C.ink,
			ClearTextOnFocus = false,
			Parent = c,
		}, { Ui.corner(12), Ui.outline(3) })
		local redeem = Ui.button(c, "REDEEM", C.green, UDim2.fromOffset(140, 50), UDim2.fromOffset(450, 420))
		redeem.Activated:Connect(function()
			if box.Text ~= "" then
				remote:FireServer("Code", box.Text)
				box.Text = ""
			end
		end)
		Ui.text({
			Size = UDim2.new(1, -40, 0, 22),
			Position = UDim2.new(0, 20, 1, -40),
			Text = "Everything here is saved with your courier.",
			TextColor3 = Color3.fromRGB(110, 110, 120),
			Parent = c,
		}, true)
	end

	-- TOP: the leaderboards (this week, all-time earners, collectors, wipeouts), top 10 each.
	local function showBoards(boards: { any })
		local s = Ui.screen(root, "TOP COURIERS", C.gold, backToBoard)
		if #boards == 0 then
			Ui.text({
				Size = UDim2.fromOffset(600, 40),
				Position = UDim2.new(0.5, -300, 0, 300),
				Text = "Loading the scores... try again in a minute",
				Parent = s,
			})
		end
		local width = math.min(290, math.floor(1220 / math.max(1, #boards)) - 10)
		for k, b in boards do
			local card = Ui.card(
				s,
				UDim2.fromOffset(width, 520),
				UDim2.new(0.5, -(#boards * (width + 10)) / 2 + (k - 1) * (width + 10), 0, 100)
			)
			Ui.text({
				Size = UDim2.new(1, -20, 0, 36),
				Position = UDim2.fromOffset(10, 10),
				Text = b.title,
				TextColor3 = if k == 1 then C.pink else C.ink,
				Parent = card,
			}, true)
			local MEDAL = { C.gold, Color3.fromRGB(200, 205, 215), Color3.fromRGB(215, 140, 80) }
			for r = 1, 10 do
				local line = b.rows[r]
				local _, name, score = string.match(line or "", "^(%d+)%.%s(.-)%s%s(.+)$")
				local y = 54 + (r - 1) * 45
				local row = make("Frame", {
					Size = UDim2.new(1, -20, 0, 40),
					Position = UDim2.fromOffset(10, y),
					BackgroundColor3 = if r % 2 == 1 then C.creamDark else C.cream,
					BackgroundTransparency = if name then 0 else 0.5,
					Parent = card,
				}, { Ui.corner(10) })
				local medal = make("Frame", {
					Size = UDim2.fromOffset(30, 30),
					Position = UDim2.fromOffset(6, 5),
					BackgroundColor3 = MEDAL[r] or C.grey,
					Parent = row,
				}, { Ui.corner(15), Ui.outline(2) })
				Ui.text({
					Size = UDim2.fromScale(0.8, 0.8),
					Position = UDim2.fromScale(0.1, 0.1),
					Text = tostring(r),
					Parent = medal,
				})
				Ui.text({
					Size = UDim2.new(0.62, -44, 0, 26),
					Position = UDim2.fromOffset(44, 7),
					Text = name or (if line and not name then line else "-"),
					TextXAlignment = Enum.TextXAlignment.Left,
					TextColor3 = if name then C.ink else C.grey,
					Parent = row,
				}, true)
				Ui.text({
					Size = UDim2.new(0.38, -8, 0, 26),
					Position = UDim2.new(0.62, 0, 0, 7),
					Text = score or "",
					TextXAlignment = Enum.TextXAlignment.Right,
					TextColor3 = if r <= 3 then C.orange else C.ink,
					Parent = row,
				}, true)
			end
		end
		Ui.text({
			Size = UDim2.fromOffset(700, 26),
			Position = UDim2.new(0.5, -350, 0, 636),
			Text = "THIS WEEK resets every Monday: anyone can top it",
			Parent = s,
		})
	end

	return {
		showBoards = showBoards,
		select = function(vehicle: string) -- the next time the garage opens, it shows this vehicle
			garageSelected = vehicle
		end,
		showGarage = showGarage,
		showStore = showStore,
		showDex = showDex,
		showDaily = showDaily,
		showSettings = showSettings,
	}
end

return Menus
