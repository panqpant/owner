-- Secrets in the big world (vault: Road Events and Secrets): 100 garden gnomes to find and time trials along the
-- best roads. Spots come from WorldSecrets (art/map/world_secrets.py), rules from Secrets. Golden parcels' big-world
-- spots are Main.server's; road events run on the clients (RoadEvents.client), this only hands them the models.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Secrets = require(Shared.Secrets)
Secrets.config = Config
local Session = require(Shared.Session)
local WorldSecrets = require(Shared.WorldSecrets)
local Services = script.Parent:WaitForChild("Services")
local remote = require(Services.Net)
local Data = require(Services.Data)

local world = workspace:FindFirstChild("World")
local origin = world and world:GetAttribute("Origin") :: Vector3?
if not world or not origin then
	return -- the old city: no secrets yet
end

-- the road events' kit models, where the clients can reach them
local kit = ServerStorage:FindFirstChild("CityAssets")
local eventAssets = Instance.new("Folder")
eventAssets.Name = "EventAssets"
for _, name in { "Site_Cone", "Site_Hoarding", "Site_DirtPile", "Docks_Crate" } do
	local m = kit and kit:FindFirstChild(name)
	if m then
		m:Clone().Parent = eventAssets
	end
end
eventAssets.Parent = ReplicatedStorage
-- and the Oddities' (Oddities.client)
local oddityAssets = Instance.new("Folder")
oddityAssets.Name = "OddityAssets"
local oddityModels = { Parcel_Balloons = true }
for _, odd in require(Shared.Oddities).list do
	oddityModels[odd.model] = true
end
for name in oddityModels do
	local m = kit and kit:FindFirstChild(name)
	if m then
		m = m:Clone()
		for _, p in m:GetDescendants() do
			if p:IsA("BasePart") then
				p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
			end
		end
		m.Parent = oddityAssets
	end
end
oddityAssets.Parent = ReplicatedStorage

local ground = RaycastParams.new()
ground.FilterType = Enum.RaycastFilterType.Include
ground.FilterDescendantsInstances = { workspace.Terrain }
for _, name in { "Roads", "Sites", "Plazas", "Landmarks" } do
	local f = world:FindFirstChild(name)
	if f then
		ground:AddToFilter(f)
	end
end
local function groundAt(at: Vector3): Vector3
	local hit = workspace:Raycast(at + Vector3.new(0, 60, 0), Vector3.new(0, -160, 0), ground)
	return if hit then hit.Position else at
end

local function block(model: Instance, size: Vector3, cf: CFrame, colour: string): Part
	local p = Instance.new("Part")
	p.Size, p.CFrame, p.Color, p.Anchored, p.CanTouch = size, cf, Color3.fromHex(colour), true, false
	p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.Parent = model
	return p
end

---------------------------------------------------------------------------- gnomes

-- the nearest spot to `at` a gnome can be found at: nothing built or growing over it, dry, off the road
local over = RaycastParams.new()
over.FilterType = Enum.RaycastFilterType.Include
for _, f in world:GetChildren() do
	if f.Name ~= "Addresses" and f.Name ~= "Roads" then
		over:AddToFilter(f)
	end
end
local roads = world:FindFirstChild("Roads")
local function clearSpot(at: Vector3): Vector3
	for ring = 0, 12 do
		for k = 1, if ring == 0 then 1 else 8 do
			local a = k * math.pi / 4
			local spot = at + Vector3.new(math.cos(a), 0, math.sin(a)) * ring * 6
			local hit = workspace:Raycast(spot + Vector3.new(0, 60, 0), Vector3.new(0, -160, 0), ground)
			if hit and hit.Material ~= Enum.Material.Water and not (roads and hit.Instance:IsDescendantOf(roads)) then
				local top = workspace:Raycast(hit.Position + Vector3.new(0, 250, 0), Vector3.new(0, -249, 0), over)
				if not top or top.Position.Y < hit.Position.Y + 1.5 then
					return hit.Position
				end
			end
		end
	end
	warn("No clear spot for a gnome near", at)
	return groundAt(at)
end

local gnomeFolder = Instance.new("Folder")
gnomeFolder.Name = "Gnomes"
local gnomeAt: { Vector3 } = {}
for id, g in WorldSecrets.gnomes do
	local at = clearSpot(origin + Vector3.new(g[1], g[2], g[3]))
	local template = kit and kit:FindFirstChild("Traffic_Gnome")
	local model: Model
	if template and template:IsA("Model") then
		model = template:Clone()
	else -- not imported (art/assets/sheep_gnome.py): a red block stands in
		model = Instance.new("Model")
		block(model, Vector3.new(2, 4, 2), CFrame.new(0, 2, 0), "d63031")
		model.WorldPivot = CFrame.identity
	end
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored, p.CanCollide, p.CanTouch = true, false, false
		end
	end
	model.Name = "Gnome" .. id
	model:SetAttribute("Gnome", id)
	model:PivotTo(CFrame.new(at) * CFrame.Angles(0, math.rad(g[4]), 0))
	model.Parent = gnomeFolder
	gnomeAt[id] = at
end
gnomeFolder.Parent = workspace

-- found gnomes travel to the client as "1,5,17" (Secrets.client hides them)
local function foundList(profile: any): string
	local ids = {}
	for id in profile.gnomes do
		table.insert(ids, id)
	end
	return table.concat(ids, ",")
end
local function foundCount(profile: any): number
	local n = 0
	for _ in profile.gnomes do
		n += 1
	end
	return n
end

local function findGnome(player: Player, profile: any, id: number)
	profile.gnomes[tostring(id)] = true
	local found = foundCount(profile)
	local coins, bonus = Secrets.gnomeCoins(found)
	coins = Session.giftCoins(coins, profile.level)
	Data.addCoins(player, coins + bonus)
	player:SetAttribute("Gnomes", foundList(profile))
	remote:FireClient(player, "Gnome", { coins = coins, bonus = bonus, found = found, total = #WorldSecrets.gnomes })
end

---------------------------------------------------------------------------- time trials

-- a gate: two posts at the road's edges and a banner over the road
local gates = Instance.new("Folder")
gates.Name = "TrialGates"
local function gate(g: { number }, text: string, colour: string)
	local at = groundAt(origin + Vector3.new(g[1], g[2], g[3]))
	local f = CFrame.lookAt(at, at + Vector3.new(g[4], 0, g[5]))
	local hw = g[6] + 2
	local m = Instance.new("Model")
	for _, side in { -1, 1 } do
		local foot = groundAt((f * CFrame.new(side * hw, 0, 0)).Position)
		block(m, Vector3.new(1, 16, 1), CFrame.new(foot + Vector3.new(0, 8, 0)), "3a3d46")
	end
	local banner = block(m, Vector3.new(hw * 2 + 1, 3, 0.4), f * CFrame.new(0, 15, 0), colour)
	banner.CanCollide = false
	for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
		local gui = Instance.new("SurfaceGui")
		gui.Face, gui.CanvasSize = face, Vector2.new((hw * 2 + 1) * 40, 120) -- the banner's own shape
		local label = Instance.new("TextLabel")
		label.AnchorPoint, label.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
		label.Size, label.BackgroundTransparency, label.Text = UDim2.fromScale(0.86, 0.8), 1, text -- clear of the posts
		label.Font, label.TextScaled, label.TextColor3 = Enum.Font.FredokaOne, true, Color3.new(1, 1, 1)
		label.Parent = gui
		gui.Parent = banner
	end
	m.Parent = gates
	return at, g[6]
end
type Trial = { name: string, len: number, a: Vector3, b: Vector3, hwA: number, hwB: number }
local trials: { Trial } = {}
for _, t in WorldSecrets.trials do
	local a, hwA = gate(t.a, `TIME TRIAL: {string.upper(t.n)} · START`, "27ae60")
	local b, hwB = gate(t.b, `{string.upper(t.n)} · FINISH`, "d63031")
	table.insert(trials, { name = t.n, len = t.len, a = a, b = b, hwA = hwA, hwB = hwB })
end
gates.Parent = workspace

local function inGate(root: Vector3, at: Vector3, hw: number): boolean
	return Vector3.new(root.X - at.X, 0, root.Z - at.Z).Magnitude < hw + 4 and math.abs(root.Y - at.Y) < 15
end

local running: { [Player]: { trial: number, t0: number } } = {}
local function finishTrial(player: Player, profile: any, k: number, seconds: number)
	local t = trials[k]
	running[player] = nil
	if not Secrets.trialValid(t.len, seconds) then
		return -- through the finish backwards from the start, or not believable: no result
	end
	local best = profile.trials[t.name]
	local coins = Secrets.trialCoins(best, seconds)
	if coins > 0 then
		coins = Session.giftCoins(coins, profile.level)
		Data.addCoins(player, coins)
	end
	if best == nil or seconds < best then
		profile.trials[t.name] = math.floor(seconds * 100 + 0.5) / 100
	end
	remote:FireClient(player, "TrialEnd", {
		name = t.name,
		seconds = seconds,
		best = profile.trials[t.name],
		newBest = best == nil or seconds < best,
		coins = coins,
	})
end

---------------------------------------------------------------------------- the loop

Players.PlayerAdded:Connect(function(player)
	for _ = 1, 60 do -- Data.load runs in Main.server; wait for it
		local profile = Data.get(player)
		if profile then
			player:SetAttribute("Gnomes", foundList(profile))
			return
		end
		task.wait(1)
	end
end)
Players.PlayerRemoving:Connect(function(player)
	running[player] = nil
end)

local range = Config.Gnomes.range
while true do
	task.wait(0.2)
	local now = workspace:GetServerTimeNow()
	for _, player in Players:GetPlayers() do
		local profile = Data.get(player)
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not profile or not root then
			continue
		end
		local pos = root.Position
		for id, at in gnomeAt do
			if not profile.gnomes[tostring(id)] and (at - pos).Magnitude < range then
				findGnome(player, profile, id)
			end
		end
		local run = running[player]
		if run and now - run.t0 > trials[run.trial].len / Config.Trials.slowest then
			running[player] = nil
			remote:FireClient(player, "TrialEnd", { name = trials[run.trial].name, timedOut = true })
			run = nil
		end
		for k, t in trials do
			if run and run.trial == k and inGate(pos, t.b, t.hwB) then
				finishTrial(player, profile, k, now - run.t0)
				run = nil
			elseif inGate(pos, t.a, t.hwA) and not (run and run.trial == k and now - run.t0 < 3) then
				running[player] = { trial = k, t0 = now }
				run = running[player]
				remote:FireClient(player, "TrialStart", { name = t.name, t0 = now, best = profile.trials[t.name] })
			end
		end
	end
end
