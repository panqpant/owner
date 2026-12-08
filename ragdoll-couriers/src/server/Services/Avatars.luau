-- Pedestrian avatars: real Roblox avatars for the people walking the pavements (owner: "actual roblox avatars").
-- The server builds R15 rigs (only the server may call CreateHumanoidModelFromDescription) into
-- ReplicatedStorage.PedAvatars as Avatar_01, Avatar_02, ...; every client clones and animates its own copies
-- (Pedestrians.client). The avatars are the players in this server plus random Roblox users. If none load (no
-- web access), the folder stays empty and clients fall back to the Blender people.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)

local folder = Instance.new("Folder")
folder.Name = "PedAvatars"
folder.Parent = ReplicatedStorage

local count = 0
local usedIds: { [number]: boolean } = {}

local function add(description: HumanoidDescription): boolean
	if count >= Config.PedAvatars.max then
		return false
	end
	local ok, rig = pcall(function()
		return Players:CreateHumanoidModelFromDescription(description, Enum.HumanoidRigType.R15)
	end)
	if not ok or not rig then
		return false
	end
	count += 1
	rig.Name = string.format("Avatar_%02d", count)
	local humanoid = rig:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	local animate = rig:FindFirstChild("Animate")
	if animate then
		animate:Destroy() -- clients drive the walk and idle themselves
	end
	for _, d in rig:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide, d.CanQuery, d.CanTouch = false, false, false
		end
	end
	rig.Parent = folder
	return true
end

-- Random ids are often old or empty accounts wearing the default avatar: a bare body with no clothes, which
-- walked the streets as blank white people (owner, Dec 2026). Only dressed avatars get in.
local function dressed(d: HumanoidDescription): boolean
	local clothes = d.Shirt ~= 0 or d.Pants ~= 0 or d.GraphicTShirt ~= 0 or #d:GetAccessories(false) > 0
	local styled = d.HairAccessory ~= "" or d.HatAccessory ~= "" or d.Face ~= 0
	return clothes and styled
end

local function addUser(userId: number, any: boolean?): boolean
	if usedIds[userId] or userId <= 0 then
		return false
	end
	usedIds[userId] = true
	local ok, description = pcall(Players.GetHumanoidDescriptionFromUserId, Players, userId)
	if not ok or description == nil or not (any or dressed(description)) then
		return false
	end
	return add(description)
end

-- players in this server walk the streets too (you might pass yourself)
Players.PlayerAdded:Connect(function(player)
	addUser(player.UserId, true) -- players as they are, whatever they wear
end)
for _, player in Players:GetPlayers() do
	task.spawn(addUser, player.UserId, true)
end

-- and random Roblox users: ids that don't exist (or are banned) just fail and we try another
task.spawn(function()
	local tries = 0
	while count < Config.PedAvatars.random and tries < Config.PedAvatars.random * 12 do -- many fail dressed()
		tries += 1
		addUser(math.floor(math.random() * Config.PedAvatars.maxUserId) + 1) -- math.random(1, n) errors past 2^31
		task.wait(0.2) -- gentle on the avatar web API
	end
end)

return {}
