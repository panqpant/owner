-- The CAREER screen: everything you're growing (src/shared/Growth.luau, Twists.overtime). Three pages: SKILLS (a point a
-- level), MASTERY (a rank for every vehicle and district, for ever) and OVERTIME (difficulty you turn up yourself).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Growth = require(Shared:WaitForChild("Growth"))
local Twists = require(Shared:WaitForChild("Twists"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local make = Ui.make

local CareerMenu = {}

local BRANCH = { Rider = C.red, Handler = C.teal, Hustler = C.gold, Boss = C.purple }
local ORDER = { "Rider", "Handler", "Hustler", "Boss" }
local page = "SKILLS"

local function left(props: { [string]: any }, plain: boolean?): TextLabel
	props.TextXAlignment = Enum.TextXAlignment.Left
	return Ui.text(props, plain)
end

-- "+6%", "+12s", "-18s": what `rank` of a skill gives
local function amount(s: any, rank: number): string
	local v = s.each * rank
	if s.id == "Chain" then
		return `+{v}s`
	elseif s.id == "Reroll" then
		return `-{v * 6}s`
	elseif s.id == "Night" then
		return `+{v}h`
	end
	return `+{math.floor(v * 100 + 0.5)}%`
end

local function skills(s: Instance, data: any, remote: RemoteEvent)
	local points = Growth.pointsLeft(data.level, data.skills)
	left({
		Size = UDim2.fromOffset(700, 26),
		Position = UDim2.new(0.5, -600, 0, 148),
		Text = if points > 0
			then `{points} SKILL POINT{if points == 1 then "" else "S"} TO SPEND`
			else "LEVEL UP FOR ANOTHER POINT",
		TextColor3 = if points > 0 then C.orange else C.muted,
		Parent = s,
	})
	for b, branch in ORDER do
		local colour = BRANCH[branch]
		local col = Ui.card(s, UDim2.fromOffset(291, 510), UDim2.new(0.5, -600 + (b - 1) * 303, 0, 186))
		make("Frame", { Size = UDim2.new(1, 0, 0, 4), BackgroundColor3 = colour, BorderSizePixel = 0, Parent = col })
		local spent = 0
		for _, k in Growth.skills do
			spent += if k.branch == branch then data.skills[k.id] or 0 else 0
		end
		left({
			Size = UDim2.new(1, -90, 0, 26),
			Position = UDim2.fromOffset(14, 14),
			Text = string.upper(branch),
			Parent = col,
		})
		Ui.text({
			Size = UDim2.fromOffset(60, 22),
			Position = UDim2.new(1, -74, 0, 16),
			Text = tostring(spent),
			TextXAlignment = Enum.TextXAlignment.Right,
			TextColor3 = colour,
			Parent = col,
		})
		local y = 50
		for _, k in Growth.skills do
			if k.branch ~= branch then
				continue
			end
			local rank = data.skills[k.id] or 0
			local can, why = Growth.canLearn(k.id, data.level, data.skills)
			local shut = spent < k.needs
			local row = make("TextButton", {
				Size = UDim2.new(1, -20, 0, 108),
				Position = UDim2.fromOffset(10, y),
				BackgroundColor3 = C.raised,
				BackgroundTransparency = if shut then 0.5 else 0,
				AutoButtonColor = can,
				Text = "",
				Parent = col,
			}, { Ui.corner(4) })
			if can then
				make(
					"UIStroke",
					{ Color = colour, Thickness = 1.5, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Parent = row }
				)
			end
			local icon = Ui.icon(
				row,
				"skill_" .. string.lower(k.id),
				UDim2.fromOffset(54, 54),
				UDim2.fromOffset(8, 8),
				string.sub(k.name, 1, 1),
				colour
			)
			if shut and icon and icon:IsA("ImageLabel") then
				icon.ImageTransparency = 0.6
			end
			left({
				Size = UDim2.new(1, -78, 0, 20),
				Position = UDim2.fromOffset(70, 10),
				Text = string.upper(k.name),
				TextColor3 = if shut then C.muted else C.text,
				Stroke = 0,
				Parent = row,
			})
			left({
				Size = UDim2.new(1, -78, 0, 30),
				Position = UDim2.fromOffset(70, 33),
				Text = k.text,
				TextScaled = false,
				TextSize = 13,
				TextWrapped = true,
				TextYAlignment = Enum.TextYAlignment.Top,
				TextColor3 = C.muted,
				Parent = row,
			}, true)
			for p = 1, k.max do -- a pip a rank
				make("Frame", {
					Size = UDim2.new(0.62 / k.max, -3, 0, 7),
					Position = UDim2.new((p - 1) * 0.62 / k.max, 10, 1, -28),
					BackgroundColor3 = if p <= rank then colour else C.dark,
					BorderSizePixel = 0,
					Parent = row,
				})
			end
			Ui.text({
				Size = UDim2.new(0.38, -16, 0, 15),
				Position = UDim2.new(0.62, 6, 1, -32),
				Text = if rank > 0
					then amount(k, rank)
					elseif can then "LEARN"
					else if shut then `{k.needs - spent} TO GO` else string.upper(why or ""),
				TextXAlignment = Enum.TextXAlignment.Right,
				TextColor3 = if rank > 0 then colour elseif can then C.text else C.muted,
				Stroke = 0,
				Parent = row,
			})
			if can then
				row.Activated:Connect(function()
					if Ui.onClick then
						Ui.onClick()
					end
					remote:FireServer("Learn", k.id)
				end)
			end
			y += 113
		end
	end
end

local function mastery(s: Instance, data: any)
	local lists = {
		{ title = "VEHICLES", kind = "vehicle", colour = C.orange, rows = {} },
		{ title = "DISTRICTS", kind = "district", colour = C.teal, rows = {} },
	}
	for id, v in Config.Vehicles do
		local place = table.find(Config.VehicleOrder, id)
		if place or data.vehicles[id] then -- the garage's, and any boat or aircraft they've done a job in
			table.insert(lists[1].rows, {
				name = v.name,
				jobs = data.vehicles[id] or 0,
				place = place or 99,
				locked = if place and not data.owned[id] then "Not yours yet" else nil,
			})
		end
	end
	for k, d in Config.Districts do
		table.insert(lists[2].rows, {
			place = k,
			name = d.label or d.name,
			jobs = data.districts[d.name] or 0,
			locked = if data.level < d.level then `Opens at level {d.level}` else nil,
		})
	end
	for x, l in lists do
		table.sort(l.rows, function(a, b)
			if a.jobs ~= b.jobs then
				return a.jobs > b.jobs
			end
			return a.place < b.place
		end)
		local card = Ui.card(s, UDim2.fromOffset(594, 546), UDim2.new(0.5, -600 + (x - 1) * 606, 0, 150))
		left({ Size = UDim2.new(1, -28, 0, 26), Position = UDim2.fromOffset(14, 12), Text = l.title, Parent = card })
		left({
			Size = UDim2.new(1, -28, 0, 16),
			Position = UDim2.fromOffset(14, 42),
			Text = if l.kind == "vehicle"
				then "Every job you ride builds the vehicle's rank. +1% pay a rank."
				else "Every delivery builds your name there. +0.6% pay a rank.",
			TextColor3 = C.muted,
			Parent = card,
		}, true)
		local scroll = make("ScrollingFrame", {
			Size = UDim2.new(1, -20, 1, -76),
			Position = UDim2.fromOffset(10, 66),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			CanvasSize = UDim2.new(),
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = l.colour,
			Parent = card,
		}, { make("UIListLayout", { Padding = UDim.new(0, 6), SortOrder = Enum.SortOrder.LayoutOrder }) })
		for k, r in l.rows do
			local rank, into, need = Growth.rank(l.kind, r.jobs)
			local row = make("Frame", {
				Size = UDim2.new(1, -10, 0, 60),
				BackgroundColor3 = C.raised,
				BackgroundTransparency = if r.locked then 0.5 else 0,
				LayoutOrder = k,
				Parent = scroll,
			}, { Ui.corner(4) })
			Ui.text({
				Size = UDim2.fromOffset(50, 34),
				Position = UDim2.fromOffset(8, 13),
				Text = if r.locked then "-" else tostring(rank),
				TextColor3 = l.colour,
				Parent = row,
			})
			left({
				Size = UDim2.new(0.5, -60, 0, 20),
				Position = UDim2.fromOffset(68, 9),
				Text = string.upper(r.name),
				Stroke = 0,
				Parent = row,
			})
			local nextPrize, at = nil, rank
			for ahead = rank + 1, rank + 30 do
				local prize = Growth.prize(l.kind, ahead)
				if prize then
					nextPrize, at = prize, ahead
					break
				end
			end
			Ui.text({
				Size = UDim2.new(0.5, -14, 0, 16),
				Position = UDim2.new(0.5, 0, 0, 11),
				Text = if r.locked then r.locked elseif nextPrize then `Rank {at}: +{nextPrize} coins` else "",
				TextXAlignment = Enum.TextXAlignment.Right,
				TextColor3 = C.muted,
				Parent = row,
			}, true)
			local fill, label = Ui.bar(row, UDim2.new(1, -82, 0, 16), UDim2.fromOffset(68, 35), l.colour)
			fill.Size = UDim2.fromScale(into / need, 1)
			label.Text = if r.locked then "" else `{into} / {need} JOBS`
		end
	end
end

local function overtime(s: Instance, data: any, remote: RemoteEvent)
	local O = Twists.Overtime
	local card = Ui.card(s, UDim2.fromOffset(760, 500), UDim2.new(0.5, -380, 0, 160))
	Ui.icon(card, "overtime", UDim2.fromOffset(150, 150), UDim2.fromOffset(26, 20), "!", C.red)
	local open = data.level >= O.fromLevel
	left({
		Size = UDim2.fromOffset(520, 40),
		Position = UDim2.fromOffset(200, 28),
		Text = "OVERTIME",
		TextColor3 = C.red,
		Parent = card,
	})
	left({
		Size = UDim2.fromOffset(530, 66),
		Position = UDim2.fromOffset(200, 76),
		Text = "Turn the heat up: parcels break easier and the clock gets tighter, and every job pays more. Clear a level to open the next. There's no top.",
		TextScaled = false,
		TextSize = 16,
		TextWrapped = true,
		TextYAlignment = Enum.TextYAlignment.Top,
		TextColor3 = C.muted,
		Parent = card,
	}, true)
	if not open then
		Ui.text({
			Size = UDim2.new(1, -40, 0, 34),
			Position = UDim2.fromOffset(20, 260),
			Text = `OPENS AT LEVEL {O.fromLevel}`,
			TextColor3 = C.muted,
			Parent = card,
		})
		return
	end
	local on, best = data.overtime.on, data.overtime.best
	local o = Twists.overtime(on)
	Ui.text({
		Size = UDim2.fromOffset(240, 110),
		Position = UDim2.new(0.5, -120, 0, 190),
		Text = if on == 0 then "OFF" else tostring(on),
		TextColor3 = if on == 0 then C.muted elseif on > best then C.red else C.text,
		Parent = card,
	})
	for _, b in { { "<", -1, -220 }, { ">", 1, 150 } } do
		local want = on + (b[2] :: number)
		local face =
			Ui.button(card, b[1] :: string, C.raised, UDim2.fromOffset(70, 70), UDim2.new(0.5, b[3] :: number, 0, 212))
		if want >= 0 and want <= best + 1 then
			face.Activated:Connect(function()
				remote:FireServer("Overtime", want)
			end)
		else
			Ui.disable(face)
		end
	end
	local facts = {
		{ `+{math.floor((o.pay - 1) * 100 + 0.5)}%`, "PAY", C.gold },
		{ `x{math.floor(o.damage * 100 + 0.5) / 100}`, "DAMAGE", C.red },
		{ `{math.floor(o.par * 100 + 0.5)}%`, "TIME", C.blue },
		{ tostring(best), "BEST", C.green },
	}
	for k, f in facts do
		local box = make("Frame", {
			Size = UDim2.fromOffset(168, 84),
			Position = UDim2.fromOffset(26 + (k - 1) * 180, 330),
			BackgroundColor3 = C.raised,
			Parent = card,
		}, { Ui.corner(4) })
		Ui.text({
			Size = UDim2.new(1, -16, 0, 36),
			Position = UDim2.fromOffset(8, 10),
			Text = f[1] :: string,
			TextColor3 = f[3] :: Color3,
			Parent = box,
		})
		Ui.text({
			Size = UDim2.new(1, -16, 0, 16),
			Position = UDim2.fromOffset(8, 54),
			Text = f[2] :: string,
			TextColor3 = C.muted,
			Parent = box,
		}, true)
	end
	Ui.text({
		Size = UDim2.new(1, -40, 0, 18),
		Position = UDim2.fromOffset(20, 446),
		Text = if on > best and on > 0
			then "Beat the overtime clock with the parcel at 50% or better to open the next level"
			else "Jobs you do on foot, by boat or by air aren't overtime",
		TextColor3 = C.muted,
		Parent = card,
	}, true)
end

function CareerMenu.show(root: Frame, data: any, remote: RemoteEvent, closed: () -> ())
	local s = Ui.screen(root, "CAREER", C.orange, closed)
	for k, name in { "SKILLS", "MASTERY", "OVERTIME" } do
		local on = name == page
		local b = Ui.button(
			s,
			name,
			if on then C.orange else C.raised,
			UDim2.fromOffset(170, 42),
			UDim2.new(0.5, -600 + (k - 1) * 180, 0, 92)
		)
		b.Activated:Connect(function()
			page = name
			CareerMenu.show(root, data, remote, closed)
		end)
	end
	if page == "SKILLS" then
		skills(s, data, remote)
	elseif page == "MASTERY" then
		mastery(s, data)
	else
		overtime(s, data, remote)
	end
end

return CareerMenu
