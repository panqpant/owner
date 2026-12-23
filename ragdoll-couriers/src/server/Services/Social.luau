-- Social bits: the name tag over each courier (level, title, VIP), the Roblox friends in the same
-- server (for the friends bonus) and convoy timing (a friend delivered recently).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local remote = require(script.Parent.Net)

local Social = {}

-- The tag over each courier's head: name, level and title (Config.Titles), and VIP for pass owners.
function Social.nameTag(player: Player)
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not head or not humanoid then
		return
	end
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None -- ours replaces Roblox's
	local gui = head:FindFirstChild("CourierTag") :: BillboardGui?
	if not gui then
		local g = Instance.new("BillboardGui")
		g.Name = "CourierTag"
		g.Size = UDim2.fromOffset(220, 58)
		g.StudsOffset = Vector3.new(0, 2.6, 0)
		g.MaxDistance = 90
		g.PlayerToHideFrom = player -- for the others: on your own screen it covers the road ahead
		g.Parent = head
		for k, name in { "Name", "Title" } do
			local label = Instance.new("TextLabel")
			label.Name = name
			label.BackgroundTransparency = 1
			label.Size = UDim2.new(1, 0, 0, if k == 1 then 30 else 24)
			label.Position = UDim2.fromOffset(0, if k == 1 then 0 else 32)
			label.Font = Enum.Font.FredokaOne
			label.TextScaled = true
			label.TextColor3 = if k == 1 then Color3.new(1, 1, 1) else Color3.fromRGB(255, 210, 63)
			label.TextStrokeTransparency = 0
			label.Parent = g
		end
		gui = g
	end
	local level = player:GetAttribute("Level") or 1
	local title = Config.Titles[1].title
	for _, t in Config.Titles do
		if level >= t.level then
			title = t.title
		end
	end
	local tag = gui :: BillboardGui
	local vip = player:GetAttribute("Pass_VIP") == true
	(tag:FindFirstChild("Name") :: TextLabel).Text = (if vip then "[VIP] " else "") .. player.DisplayName;
	(tag:FindFirstChild("Name") :: TextLabel).TextColor3 = if vip
		then Color3.fromRGB(200, 170, 255)
		else Color3.new(1, 1, 1)
	local rank = player:GetAttribute("Rank") or 0
	(tag:FindFirstChild("Title") :: TextLabel).Text = `Lv {level} · {title}`
		.. (if rank > 0 then `  ★{rank}` else "")
end
Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function(character)
		character:WaitForChild("Head", 10)
		Social.nameTag(player)
	end)
	for _, a in { "Level", "Pass_VIP", "Rank" } do
		player:GetAttributeChangedSignal(a):Connect(function()
			Social.nameTag(player)
		end)
	end
end)

-- Friends in the same server pay more (Config.Bonus.friendStep): checked once when someone joins.
local friendsOf: { [Player]: { [Player]: boolean } } = {}
Players.PlayerAdded:Connect(function(player)
	friendsOf[player] = {}
	for _, other in Players:GetPlayers() do
		if other ~= player then
			local ok, yes = pcall(player.IsFriendsWith, player, other.UserId)
			if ok and yes and friendsOf[other] then
				friendsOf[player][other] = true
				friendsOf[other][player] = true
			end
		end
	end
end)
Players.PlayerRemoving:Connect(function(player)
	friendsOf[player] = nil
	for _, set in friendsOf do
		set[player] = nil
	end
end)
function Social.friendsHere(player: Player): number
	local n = 0
	for _ in friendsOf[player] or {} do
		n += 1
	end
	return n
end
-- Convoy: a friend delivered recently.
local lastDelivered: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	lastDelivered[player] = nil
end)
function Social.convoy(player: Player): boolean
	for friend in friendsOf[player] or {} do
		if os.clock() - (lastDelivered[friend] or -math.huge) <= Config.ConvoySeconds then
			return true
		end
	end
	return false
end

-- Call after a delivery, for friends' convoy bonus.
local lastAlert: { [Player]: number } = {}
Players.PlayerRemoving:Connect(function(player)
	lastAlert[player] = nil
end)

function Social.delivered(player: Player)
	lastDelivered[player] = os.clock()
	-- tell their friends here: deliver in the next minute and ride in convoy (+25%); at most once per
	-- friend every 3 minutes, so it's a reminder rather than a popup every delivery
	for friend in friendsOf[player] or {} do
		if os.clock() - (lastAlert[friend] or -math.huge) > 180 then
			lastAlert[friend] = os.clock()
			remote:FireClient(
				friend,
				"Bonus",
				`{player.DisplayName} delivered! Deliver within {Config.ConvoySeconds}s for CONVOY +25%`
			)
		end
	end
end

return Social
