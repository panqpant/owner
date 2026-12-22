-- Global leaderboards: lifetime coins earned and items collected, top 10 of each, shown on the Hub's
-- leaderboard board. Scores go up every two minutes and when a player leaves; the board refreshes
-- every minute. In Studio without API access it just says the boards appear in the published game.
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local Data = require(script.Parent.Data)
local Company = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("Company"))

-- (`key` may be a function: the weekly board uses a fresh store every week, so it starts empty each Monday.)
local function thisWeek(): number
	return math.floor(os.time() / 604800)
end
local BOARDS = {
	{
		key = function()
			return "WeeklyCoins_" .. thisWeek()
		end,
		title = "THIS WEEK",
		value = function(p: any): number
			return if p.weekCoins.week == thisWeek() then p.weekCoins.coins else 0
		end,
	},
	{
		key = "CompanyValue_v1",
		title = "BIGGEST COMPANIES",
		value = function(p: any): number
			return if p.tier >= Company.FROM_TIER then Company.value(p) else 0
		end,
	},
	{
		key = "Collected_v1",
		title = "TOP COLLECTORS",
		value = function(p: any): number
			local n = 0
			for _ in p.collection do
				n += 1
			end
			return n
		end,
	},
	{
		key = "Overtime_v1",
		title = "HARDEST OVERTIME",
		value = function(p: any): number
			return p.overtime.best
		end,
	},
	{
		key = "BestWipeout_v1",
		title = "BIGGEST WIPEOUTS",
		unit = " m",
		value = function(p: any): number
			return p.stats.bestWipeout or 0
		end,
	},
}

local Leaderboard = {}
local stores = {}
local function storeOf(b: any): OrderedDataStore?
	local key = if type(b.key) == "function" then b.key() else b.key
	if stores[key] == nil then
		local ok, store = pcall(DataStoreService.GetOrderedDataStore, DataStoreService, key)
		stores[key] = if ok then store else false
	end
	return stores[key] or nil
end
Leaderboard.latest = {} :: { { title: string, rows: { string } } } -- what the menu's TOP screen shows

local names: { [number]: string } = {}
local function nameOf(userId: number): string
	if not names[userId] then
		local ok, name = pcall(Players.GetNameFromUserIdAsync, Players, userId)
		names[userId] = if ok then name else "Courier"
	end
	return names[userId]
end

function Leaderboard.submit(player: Player)
	local profile = Data.get(player)
	if not profile or not Data.canSave(player) then
		return -- a stand-in profile (their save didn't load) would post zeros over their real scores
	end
	for _, b in BOARDS do
		local store = storeOf(b)
		if store then
			pcall(store.SetAsync, store, tostring(player.UserId), math.floor(b.value(profile)))
		end
	end
end

-- The surface the scores are drawn on: an invisible panel on the front of the Hub's leaderboard.
local function boardSurface(): SurfaceGui?
	local city = workspace:FindFirstChild("City")
	local model = city and city:FindFirstChild("Hub_Leaderboard", true)
	if not model or not model:IsA("Model") then
		return nil
	end
	local existing = model:FindFirstChild("ScoresPanel")
	if existing then
		return existing:FindFirstChildOfClass("SurfaceGui")
	end
	local box, size = model:GetBoundingBox()
	local panel = Instance.new("Part")
	panel.Name = "ScoresPanel"
	panel.Anchored, panel.CanCollide, panel.CanQuery, panel.CanTouch = true, false, false, false
	panel.Transparency = 1
	panel.Size = Vector3.new(size.X * 0.85, size.Y * 0.6, 0.1)
	panel.CFrame = box * CFrame.new(0, -size.Y * 0.08, -size.Z / 2 - 0.1) -- in front of the board (front is -Z)
	panel.Parent = model
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.PixelsPerStud = 40
	gui.Parent = panel
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Parent = gui
	return gui
end

local function column(gui: SurfaceGui, title: string, rows: { string })
	local frame = Instance.new("Frame")
	frame.Size = UDim2.fromScale(1 / #BOARDS, 1)
	frame.BackgroundTransparency = 1
	frame.Parent = gui
	local list = Instance.new("UIListLayout")
	list.Parent = frame
	for k, line in { title, table.unpack(rows) } do
		local label = Instance.new("TextLabel")
		label.Size = UDim2.fromScale(1, 1 / 11)
		label.BackgroundTransparency = 1
		label.Font = Enum.Font.FredokaOne
		label.TextScaled = true
		label.TextColor3 = if k == 1 then Color3.fromRGB(255, 210, 63) else Color3.new(1, 1, 1)
		label.TextStrokeTransparency = 0
		label.Text = line
		label.Parent = frame
	end
end

function Leaderboard.refresh()
	local gui = boardSurface() -- the Hub's sign (if the city is built); the menu gets the rows either way
	for _, child in if gui then gui:GetChildren() else {} do
		if child:IsA("Frame") then
			child:Destroy()
		end
	end
	local latest = {}
	for _, b in BOARDS do
		local rows = {}
		local store = storeOf(b)
		local ok, pages = false, nil
		if store then
			ok, pages = pcall(store.GetSortedAsync, store, false, 10)
		end
		if ok and pages then
			for rank, entry in pages:GetCurrentPage() do
				table.insert(rows, `{rank}. {nameOf(tonumber(entry.key) or 0)}  {entry.value}{b.unit or ""}`)
			end
		else
			table.insert(rows, "Appears in the published game")
		end
		if gui then
			column(gui, b.title, rows)
		end
		table.insert(latest, { title = b.title, rows = rows })
	end
	Leaderboard.latest = latest
end

Players.PlayerRemoving:Connect(Leaderboard.submit)
task.spawn(function()
	local tick = 0
	while true do
		Leaderboard.refresh()
		task.wait(60)
		tick += 1
		if tick % 2 == 0 then
			for _, player in Players:GetPlayers() do
				task.spawn(Leaderboard.submit, player)
			end
		end
	end
end)

return Leaderboard
