-- Pedestrians (client): locals stroll the pavement walks from art/map/walks.py around the player,
-- limbs swinging. Clip one at speed and they ragdoll and fly (and the server docks your parcel);
-- brush past fast without touching and it's a near miss (coins). These locals are each player's own:
-- no Humanoids, no network.
--
-- Customers on foot and parcel thieves are different: the server announces them ("Actor") with a path,
-- speed and server-clock start time, and every client draws them in the same place from that.
--
-- Models: real Roblox avatars from ReplicatedStorage.PedAvatars (built by server/Services/Avatars), walking with
-- Roblox's own R15 walk and idle animations. Until those load (or with no web access): the Blender people in
-- ReplicatedStorage.PedAssets.Ped_* (six MeshParts each, named Torso, Head, LArm, RArm, LLeg, RLeg, front
-- facing -Z), or block people.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local WalkMath = require(Shared:WaitForChild("WalkMath"))
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local player = Players.LocalPlayer
local camera = workspace.CurrentCamera

local MAX_PEDS = 36
local SPAWN_RADIUS = 240 -- spawn somewhere on a walk within this of the camera...
local SPAWN_MIN = 70 -- ...but not right under the player's nose
local DESPAWN_RADIUS = 320
local CELL = 120 -- spatial buckets for finding walks near the camera
local HIT_RADIUS = 4.5
local RAGDOLL_TIME = 6
local LIMBS = { "Torso", "Head", "LArm", "RArm", "LLeg", "RLeg" }

local city = workspace:FindFirstChild("City") -- the old city, if the place still has it (the big world replaced it)
local origin = (city and city:GetAttribute("Origin") :: Vector3?) or Vector3.zero

---------------------------------------------------------------------------- walks, bucketed

local walks = if city then WalkMath.load(origin) else {}
local buckets: { [number]: { WalkMath.Walk } } = {}

local function bucketKey(i: number, j: number): number
	return (i + 1000) * 10000 + (j + 1000) -- numbers, not Vector2: userdata keys compare by identity
end

local function addWalks(list: { WalkMath.Walk })
	for _, walk in list do
		local seen = {}
		for _, p in walk.points do
			local key = bucketKey(math.floor(p.X / CELL), math.floor(p.Z / CELL))
			if not seen[key] then
				seen[key] = true
				buckets[key] = buckets[key] or {}
				table.insert(buckets[key], walk)
			end
		end
	end
end
addWalks(walks)

-- the big world's pavements (art/map/world_streets.py), once WorldBuilder has built it
local function worldWalks(world: Instance)
	local at = world:GetAttribute("Origin")
	if typeof(at) ~= "Vector3" then
		return
	end
	local list = {}
	for _, w in require(Shared:WaitForChild("WorldStreets")).walks do
		local pts = {}
		for k, p in w.p do
			pts[k] = at + Vector3.new(p[1], p[2], p[3])
		end
		local walk = WalkMath.path(pts) :: WalkMath.Walk
		walk.district = w.d
		walk.weight = 3 * walk.length -- busy town pavements (Walks.density)
		table.insert(list, walk)
	end
	addWalks(list)
end
local existingWorld = workspace:FindFirstChild("World")
if existingWorld then
	worldWalks(existingWorld)
else
	local conn
	conn = workspace.ChildAdded:Connect(function(child)
		if child.Name == "World" then
			conn:Disconnect()
			worldWalks(child)
		end
	end)
end

---------------------------------------------------------------------------- people

type Ped = {
	model: Model,
	parts: { BasePart },
	rest: { CFrame }, -- each part relative to the feet, standing still
	joints: { Vector3 }, -- each part's joint in the same frame (limbs hang from it)
	walk: WalkMath.Path,
	s: number,
	dir: number,
	speed: number,
	pause: number,
	phase: number,
	yaw: number,
	missed: boolean, -- a near miss already counted for this one
	hit: boolean,
	-- avatars only: the anchored root is moved, the animations move the limbs
	root: BasePart?,
	lift: number, -- root height above the feet
	walkTrack: AnimationTrack?,
	idleTrack: AnimationTrack?,
}

local avatarFolder = ReplicatedStorage:WaitForChild("PedAvatars", 10)
local WALK_ANIM, IDLE_ANIM = "rbxassetid://913402848", "rbxassetid://507766666" -- Roblox's default R15 walk and idle
local WALK_ANIM_SPEED = 8 -- studs/s the walk cycle is made for: played faster or slower to match, so feet don't slide

local function avatars(): { Model }
	local list = if avatarFolder then avatarFolder:GetChildren() else {}
	table.sort(list, function(a, b)
		return a.Name < b.Name
	end) -- the same order on every client, so a customer looks the same to everyone
	return list :: { Model }
end

local templates: { [string]: Model } = {}
local templateList: { Model } = {}
local folder = ReplicatedStorage:FindFirstChild("PedAssets")
if folder then
	for _, m in folder:GetChildren() do
		if m:IsA("Model") and m:FindFirstChild("Torso") then
			templates[m.Name] = m
			table.insert(templateList, m)
		end
	end
end

-- Block people for before the models are imported: same six parts, same proportions.
local SHIRTS = { "e8443a", "3a7bf0", "43b85c", "ffd23f", "f6a5c0", "8b5cf6", "f4f4f8", "ff9a2e" }
local SKINS = { "f2c9a0", "d9a066", "8d5a3b", "5c3a24" }
local function blockPerson(): Model
	local m = Instance.new("Model")
	m.Name = "Ped_Block"
	local shirt = Color3.fromHex(SHIRTS[math.random(#SHIRTS)])
	local skin = Color3.fromHex(SKINS[math.random(#SKINS)])
	local legs = Color3.fromHex(({ "23306b", "3a3d46", "8b5a3c" })[math.random(3)])
	local spec = {
		Torso = { Vector3.new(2, 2, 1), Vector3.new(0, 3, 0), shirt },
		Head = { Vector3.new(1.2, 1.2, 1.2), Vector3.new(0, 4.6, 0), skin },
		LArm = { Vector3.new(1, 2, 1), Vector3.new(-1.5, 3, 0), shirt },
		RArm = { Vector3.new(1, 2, 1), Vector3.new(1.5, 3, 0), shirt },
		LLeg = { Vector3.new(1, 2, 1), Vector3.new(-0.5, 1, 0), legs },
		RLeg = { Vector3.new(1, 2, 1), Vector3.new(0.5, 1, 0), legs },
	}
	for name, s in spec do
		local p = Instance.new("Part")
		p.Name = name
		p.Size = s[1]
		p.CFrame = CFrame.new(s[2])
		p.Color = s[3]
		p.TopSurface, p.BottomSurface = Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
		p.Parent = m
	end
	return m
end

local live: { Ped } = {}
local pedFolder = Instance.new("Folder")
pedFolder.Name = "Pedestrians"
pedFolder.Parent = workspace

local function loadTrack(animator: Animator, id: string): AnimationTrack
	local animation = Instance.new("Animation")
	animation.AnimationId = id
	return animator:LoadAnimation(animation)
end

local function newAvatarPed(template: Model, walk: WalkMath.Path, s: number): Ped?
	local model = template:Clone()
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not humanoid or not root then
		model:Destroy()
		return nil
	end
	humanoid.EvaluateStateMachine = false -- no physics states: we place it, the animations pose it
	root.Anchored = true
	local animator = humanoid:FindFirstChildOfClass("Animator") or Instance.new("Animator", humanoid)
	model.Parent = pedFolder
	local walkTrack, idleTrack = loadTrack(animator, WALK_ANIM), loadTrack(animator, IDLE_ANIM)
	idleTrack:Play()
	return {
		model = model,
		parts = {},
		rest = {},
		joints = {},
		walk = walk,
		s = s,
		dir = if math.random() < 0.5 then 1 else -1,
		speed = 3.5 + math.random() * 2.5,
		pause = 0,
		phase = 0,
		yaw = 0,
		missed = false,
		hit = false,
		root = root,
		lift = humanoid.HipHeight + root.Size.Y / 2,
		walkTrack = walkTrack,
		idleTrack = idleTrack,
	}
end

local function newPed(walk: WalkMath.Path, s: number, modelName: string?, pick: number?): Ped
	local list = avatars()
	if #list > 0 then
		local index = if pick then pick % #list + 1 else math.random(#list)
		local ped = newAvatarPed(list[index], walk, s)
		if ped then
			return ped
		end
	end
	local template = if modelName then templates[modelName] else nil
	template = template or (if #templateList > 0 then templateList[math.random(#templateList)] else nil)
	local model = if template then template:Clone() else blockPerson()
	local box, size = model:GetBoundingBox()
	local feet = box * CFrame.new(0, -size.Y / 2, 0)
	local parts, rest, joints = {}, {}, {}
	for k, name in LIMBS do
		local p = model:FindFirstChild(name) :: BasePart
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false -- suspension rays and cameras ignore walkers
		p.CanTouch = false
		p.CastShadow = true
		parts[k] = p
		rest[k] = feet:ToObjectSpace(p.CFrame)
		-- limbs hang from the top of their bounds, the head sits on the bottom of its bounds
		local up = if name == "Head" then -p.Size.Y / 2 else p.Size.Y / 2
		joints[k] = (rest[k] * CFrame.new(0, up, 0)).Position
	end
	model.Parent = pedFolder
	return {
		model = model,
		parts = parts,
		rest = rest,
		joints = joints,
		walk = walk,
		s = s,
		dir = if math.random() < 0.5 then 1 else -1,
		speed = 3.5 + math.random() * 2.5,
		pause = 0,
		phase = math.random() * math.pi * 2,
		yaw = 0,
		missed = false,
		hit = false,
	}
end

-- Feet at `here`, turning toward `face`, limbs swinging (legs and arms in opposition) while moving.
local moveParts: { BasePart } = {}
local moveCFrames: { CFrame } = {}
local function pose(ped: Ped, here: Vector3, face: Vector3, moving: boolean, dt: number)
	local targetYaw = math.atan2(-face.X, -face.Z)
	local turn = (targetYaw - ped.yaw + math.pi) % (2 * math.pi) - math.pi
	ped.yaw += turn * math.min(1, dt * 8)
	local root = ped.root
	if root then
		local walkTrack, idleTrack = ped.walkTrack :: AnimationTrack, ped.idleTrack :: AnimationTrack
		if moving and not walkTrack.IsPlaying then
			walkTrack:Play(0.2)
			idleTrack:Stop(0.2)
		elseif not moving and walkTrack.IsPlaying then
			walkTrack:Stop(0.2)
			idleTrack:Play(0.2)
		end
		if moving then
			walkTrack:AdjustSpeed(ped.speed / WALK_ANIM_SPEED)
		end
		table.insert(moveParts, root)
		table.insert(moveCFrames, CFrame.new(here + Vector3.new(0, ped.lift, 0)) * CFrame.Angles(0, ped.yaw, 0))
		return
	end
	ped.phase += dt * (if moving then ped.speed * 1.7 else 0)
	local swing = math.sin(ped.phase) * (if moving then math.min(0.6, ped.speed * 0.09) else 0)
	local bob = if moving then math.abs(math.cos(ped.phase)) * 0.12 else 0
	local base = CFrame.new(here + Vector3.new(0, bob, 0)) * CFrame.Angles(0, ped.yaw, 0)
	local angles = { 0, 0, swing * 0.8, -swing * 0.8, -swing, swing }
	for k, p in ped.parts do
		local j = ped.joints[k]
		table.insert(moveParts, p)
		table.insert(moveCFrames, base * CFrame.new(j) * CFrame.Angles(angles[k], 0, 0) * CFrame.new(-j) * ped.rest[k])
	end
end

---------------------------------------------------------------------------- spawning locals

local function nearbyWalks(at: Vector3): { WalkMath.Walk }
	local out, seen = {}, {}
	local r = math.ceil(SPAWN_RADIUS / CELL)
	local cx, cz = math.floor(at.X / CELL), math.floor(at.Z / CELL)
	for i = cx - r, cx + r do
		for j = cz - r, cz + r do
			for _, w in buckets[bucketKey(i, j)] or {} do
				if not seen[w] then
					seen[w] = true
					table.insert(out, w)
				end
			end
		end
	end
	return out
end

local function trySpawn(at: Vector3)
	local options = nearbyWalks(at)
	if #options == 0 then
		return
	end
	local total = 0
	for _, w in options do
		total += w.weight
	end
	for _ = 1, 6 do -- a few tries to land in the ring between SPAWN_MIN and SPAWN_RADIUS
		local pick = math.random() * total
		local walk = options[#options]
		for _, w in options do
			pick -= w.weight
			if pick <= 0 then
				walk = w
				break
			end
		end
		local s = math.random() * walk.length
		local d = (WalkMath.at(walk, s) - at).Magnitude
		if d >= SPAWN_MIN and d <= SPAWN_RADIUS then
			table.insert(live, newPed(walk, s))
			return
		end
	end
end

---------------------------------------------------------------------------- ragdolls

local function fadeAndRemove(model: Model)
	task.delay(RAGDOLL_TIME, function()
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") and p.Transparency < 1 then
				TweenService:Create(p, TweenInfo.new(0.6), { Transparency = 1 }):Play()
			end
		end
		task.wait(0.7)
		model:Destroy()
	end)
end

local function ragdollAvatar(ped: Ped, root: BasePart, fling: Vector3, spin: Vector3)
	for _, track in { ped.walkTrack, ped.idleTrack } do
		(track :: AnimationTrack):Stop(0)
	end
	for _, motor in ped.model:GetDescendants() do
		if motor:IsA("Motor6D") and motor.Name ~= "Root" and motor.Part0 and motor.Part1 then
			local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
			a0.CFrame, a1.CFrame = motor.C0, motor.C1
			a0.Parent, a1.Parent = motor.Part0, motor.Part1
			local socket = Instance.new("BallSocketConstraint")
			socket.Attachment0, socket.Attachment1 = a0, a1
			socket.LimitsEnabled = true
			socket.UpperAngle = 60
			socket.Parent = motor.Parent
			motor.Enabled = false
		end
	end
	for _, p in ped.model:GetDescendants() do
		if p:IsA("BasePart") then
			p.CanCollide = p.Parent == ped.model and p ~= root -- body parts bounce off the road; accessories don't
		end
	end
	root.Anchored = false
	root.AssemblyLinearVelocity = fling
	root.AssemblyAngularVelocity = spin
end

local function ragdoll(ped: Ped, hitVelocity: Vector3)
	ped.hit = true
	local fling = hitVelocity * 0.85 + Vector3.new(0, 22 + math.random() * 10, 0)
	local spin = Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * 14
	if ped.root then
		ragdollAvatar(ped, ped.root, fling, spin)
		fadeAndRemove(ped.model)
		return
	end
	local torso = ped.parts[1]
	for k, p in ped.parts do
		if k > 1 then
			-- a ball joint at each limb's joint, so they flop instead of scattering
			local world = torso.CFrame * (ped.rest[1]:Inverse() * CFrame.new(ped.joints[k]))
			local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
			a0.CFrame = torso.CFrame:ToObjectSpace(world)
			a1.CFrame = p.CFrame:ToObjectSpace(world)
			a0.Parent, a1.Parent = torso, p
			local joint = Instance.new("BallSocketConstraint")
			joint.Attachment0, joint.Attachment1 = a0, a1
			joint.LimitsEnabled = true
			joint.UpperAngle = 70
			joint.Parent = p
		end
	end
	for _, p in ped.parts do
		p.Anchored = false
		p.CanCollide = true
		p.AssemblyLinearVelocity = fling
		p.AssemblyAngularVelocity = spin
	end
	fadeAndRemove(ped.model)
end

---------------------------------------------------------------------------- customers and thieves (from the server)

type Actor = { ped: Ped, path: WalkMath.Path, speed: number, t0: number, s0: number, dir: number, once: boolean }
local actors: { [number]: Actor } = {}

local function tag(model: Model, text: string, colour: Color3)
	local highlight = Instance.new("Highlight") -- an outline that shows through walls
	highlight.FillTransparency = 1
	highlight.OutlineColor = colour
	highlight.Parent = model
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(180, 44)
	gui.StudsOffset = Vector3.new(0, 4, 0)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 600
	local label = Instance.new("TextLabel")
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextScaled = true
	label.Font = Enum.Font.FredokaOne
	label.TextColor3 = colour
	label.TextStrokeTransparency = 0
	label.Parent = gui
	gui.Adornee = model:FindFirstChild("Head") :: BasePart
	gui.Parent = model
end

remote.OnClientEvent:Connect(function(kind: string, data: any)
	if kind == "Actor" then
		local path = WalkMath.path(data.points)
		local ped = newPed(path, data.s0, data.model, data.id)
		ped.speed = data.speed
		if data.kind == "thief" then
			tag(ped.model, "THIEF!", Color3.fromRGB(255, 70, 70))
		else
			tag(ped.model, "CUSTOMER", Color3.fromRGB(120, 255, 160))
		end
		actors[data.id] =
			{ ped = ped, path = path, speed = data.speed, t0 = data.t0, s0 = data.s0, dir = data.dir, once = data.once }
	elseif kind == "ActorGone" then
		local a = actors[data]
		if a then
			actors[data] = nil
			a.ped.model:Destroy()
		end
	end
end)

---------------------------------------------------------------------------- the loop

local spawnTimer = 0
local startedAt = os.clock()

RunService.Heartbeat:Connect(function(dt)
	local focus = camera.Focus.Position
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local riderPos = root and root.Position
	local riderVel = root and root.AssemblyLinearVelocity or Vector3.zero
	local speed = riderVel.Magnitude

	spawnTimer -= dt
	-- hold off until a few avatars have loaded (up to 15 s), or the first crowd is all one look
	local waiting = os.clock() - startedAt < 15 and avatarFolder ~= nil and #avatarFolder:GetChildren() < 6
	if spawnTimer <= 0 and not waiting then
		spawnTimer = 0.25
		if #live < (if player:GetAttribute("LowQuality") then MAX_PEDS // 2 else MAX_PEDS) then -- Quality.client
			trySpawn(focus)
		end
	end

	table.clear(moveParts)
	table.clear(moveCFrames)
	for i = #live, 1, -1 do
		local ped = live[i]
		local pos = WalkMath.at(ped.walk, ped.s)
		if (pos - focus).Magnitude > DESPAWN_RADIUS then
			ped.model:Destroy()
			table.remove(live, i)
			continue
		end
		if riderPos and math.abs(pos.Y - riderPos.Y) < 6 then
			local gap = (Vector3.new(pos.X, 0, pos.Z) - Vector3.new(riderPos.X, 0, riderPos.Z)).Magnitude
			if gap < HIT_RADIUS and speed >= Config.PedHitSpeed then
				table.remove(live, i)
				ragdoll(ped, riderVel)
				remote:FireServer("PedHit")
				continue
			elseif gap < Config.NearMissRange and speed >= Config.NearMissSpeed and not ped.missed then
				ped.missed = true -- counted when you pass, once per person (the server caps and checks it)
				task.delay(0.15, function()
					if not ped.hit then -- still standing: it really was a miss
						remote:FireServer("NearMiss")
					end
				end)
			end
		end

		-- walk, pause at the ends (and now and then), turn round
		local moving = ped.pause <= 0
		if moving then
			ped.s += ped.dir * ped.speed * dt
			if ped.s <= 0 or ped.s >= ped.walk.length then
				ped.s = math.clamp(ped.s, 0, ped.walk.length)
				ped.dir = -ped.dir
				ped.pause = 0.8 + math.random() * 2.5
			elseif math.random() < dt * 0.02 then
				ped.pause = 1.5 + math.random() * 3 -- stop to look at something
			end
		else
			ped.pause -= dt
		end
		local here, along = WalkMath.at(ped.walk, ped.s)
		pose(ped, here, along * ped.dir, moving, dt)
	end

	-- customers and thieves: where the server says they are now
	local now = workspace:GetServerTimeNow()
	for _, a in actors do
		local elapsed = math.max(0, now - a.t0)
		local s, dir = a.s0 + a.speed * elapsed, 1
		if a.once then
			s = math.min(s, a.path.length)
		else
			s, dir = WalkMath.pingPong(a.path.length, a.s0, a.dir, a.speed, elapsed)
		end
		local here, along = WalkMath.at(a.path, s)
		pose(a.ped, here, along * dir, not a.once or s < a.path.length, dt)
	end

	if #moveParts > 0 then
		workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end)
