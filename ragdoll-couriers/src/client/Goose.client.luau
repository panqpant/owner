-- The giant goose (Hunts.Goose): ninety studs of it, strolling down the boulevard. Where it is comes from the server's
-- clock, so everyone sees it in the same place. Ram a foot at speed and the server takes it off its health.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Hunts = require(Shared:WaitForChild("Hunts"))
local Audio = require(script.Parent:WaitForChild("Audio"))
local Monsters = require(script.Parent:WaitForChild("Monsters"))
local Ui = require(script.Parent:WaitForChild("Ui"))
local C = Ui.colour
local G = Hunts.Goose

local player = Players.LocalPlayer
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local FLAT = Vector3.new(1, 0, 1)
local STOMP, WARN = 6, 1.6 -- seconds between stomps, and the warning before one
local FEET = { L = -8.5, R = 8.5 }

local gui = Instance.new("ScreenGui")
gui.Name = "Goose"
gui.ResetOnSpawn = false
gui.DisplayOrder = 2
gui.Parent = player:WaitForChild("PlayerGui")
local root = Ui.root(gui)
local panel = Ui.make("Frame", {
	Size = UDim2.fromOffset(460, 62),
	Position = UDim2.new(0.5, -230, 0, 10),
	BackgroundTransparency = 1,
	Visible = false,
	Parent = root,
})
Ui.text({ Size = UDim2.new(1, 0, 0, 28), Text = "GIANT GOOSE", TextColor3 = C.gold, Stroke = 4, Parent = panel })
local fill = Ui.bar(panel, UDim2.new(1, 0, 0, 20), UDim2.fromOffset(0, 32), C.red)

-- over its head, seen through buildings: which way to go
local mark = Ui.make("BillboardGui", {
	Size = UDim2.fromOffset(200, 54),
	AlwaysOnTop = true,
	MaxDistance = 4000,
	Enabled = false,
	Parent = player:WaitForChild("PlayerGui"),
})
local markText = Ui.text({ Size = UDim2.fromScale(1, 1), Text = "", TextColor3 = C.gold, Stroke = 4, Parent = mark })

local goose: any = nil
local function clear()
	if goose then
		goose.rig:destroy()
		goose = nil
	end
	panel.Visible, mark.Enabled = false, false
end

local function update()
	local at = workspace:GetAttribute("GooseAt")
	if at then
		clear()
		local path = {}
		for _, s in string.split(workspace:GetAttribute("GoosePath") or "", ";") do
			local n = string.split(s, ",")
			table.insert(path, Vector3.new(tonumber(n[1]), tonumber(n[2]), tonumber(n[3])))
		end
		local rig = Monsters.new("Goose", 1)
		if rig and #path > 1 then
			goose = { rig = rig, path = path, at = at, face = nil, ram = 0, flinch = 0, step = 0 }
			mark.Adornee, mark.Enabled = rig.parts.Head, true
			fill.Size = UDim2.fromScale(workspace:GetAttribute("GooseHp") or 1, 1)
			Audio.play("honk", 0.3, 0.8)
		end
	elseif goose and not goose.falling then
		if (workspace:GetAttribute("GooseHp") or 1) <= 0 then
			goose.falling = os.clock()
			panel.Visible, mark.Enabled = false, false
			Monsters.sound("honk", goose.pos or Vector3.zero, 0.28, 1.4)
		else
			clear() -- time's up: it wandered off
		end
	end
end
workspace:GetAttributeChangedSignal("GooseAt"):Connect(update)
workspace:GetAttributeChangedSignal("GooseHp"):Connect(function()
	fill.Size = UDim2.fromScale(workspace:GetAttribute("GooseHp") or 1, 1)
	if goose then
		goose.flinch = os.clock()
	end
end)
update()

local WHITE = Color3.fromRGB(250, 250, 252)
RunService.RenderStepped:Connect(function(dt)
	local g = goose
	if not g then
		return
	end
	local t = workspace:GetServerTimeNow() - g.at
	local rig = g.rig
	if g.falling then
		local s = (os.clock() - g.falling) / 1.3
		if s >= 1 then
			for k = 1, 6 do
				Monsters.puff(g.pos + g.face * (k * 14 - 40) + Vector3.yAxis * 12, "smoke", WHITE, 26, 12, 60)
				Monsters.puff(g.pos + g.face * (k * 14 - 40) + Vector3.yAxis * 14, "sparkles", C.gold, 5, 20, 70)
			end
			Monsters.shockwave(g.pos, 90)
			clear()
			return
		end
		-- over it goes, sideways, about its feet
		rig:place(CFrame.lookAt(g.pos, g.pos + g.face) * CFrame.Angles(0, 0, s ^ 2.4 * math.rad(84)), {
			WingL = CFrame.Angles(0, 0, -1.2),
			WingR = CFrame.Angles(0, 0, 1.2),
			Head = CFrame.Angles(0.5, 0, 0),
		})
		return
	end
	local pos, face = Hunts.walk(g.path, G.speed, math.max(0, t))
	g.face = if g.face
		then (g.face:Lerp(face * FLAT + Vector3.new(0.001, 0, 0), 1 - math.exp(-2 * dt)) * FLAT).Unit
		else (face * FLAT).Unit
	g.pos = pos

	-- walking: a foot down every second; on the stomp, one goes right up and comes down hard
	local beat = t * math.pi
	local since = t % STOMP
	local up = if since > STOMP - WARN then math.sin((since - STOMP + WARN) / WARN * math.pi) else 0
	local foot = if math.floor(t / STOMP) % 2 == 0 then "L" else "R"
	local at = CFrame.lookAt(pos, pos + g.face)
	local flinch = math.clamp(1 - (os.clock() - g.flinch) / 0.35, 0, 1)
	local legs = { L = math.sin(beat) * 0.35, R = -math.sin(beat) * 0.35 }
	legs[foot] += up * 0.9
	rig:place(
		at
			* CFrame.new(0, math.abs(math.sin(beat)) * 1.5, 0)
			* CFrame.Angles(0, 0, math.sin(beat) * 0.04 + flinch * 0.12),
		{
			LegL = CFrame.Angles(legs.L, 0, 0),
			LegR = CFrame.Angles(legs.R, 0, 0),
			WingL = CFrame.Angles(0, 0, -flinch * 0.9 - up * 0.5),
			WingR = CFrame.Angles(0, 0, flinch * 0.9 + up * 0.5),
			Head = CFrame.Angles(math.sin(beat * 2) * 0.05 - flinch * 0.4, math.sin(t * 0.7) * 0.4, 0),
		}
	)
	local body = Monsters.myBody()
	local off = if body then (body.Position - pos) * FLAT else Vector3.one * 1e4
	local far = off.Magnitude
	panel.Visible = far < 320
	-- under the job card, and under a chase's stars
	local parcels = workspace:FindFirstChild("Parcels")
	local low = if body and body:GetAttribute("Hunt")
		then 166
		elseif parcels and parcels:FindFirstChild(player.Name) then 114
		else 10
	panel.Position = UDim2.new(0.5, -230, 0, low)
	mark.Enabled = far > 160
	markText.Text = `GIANT GOOSE\n{math.floor(far / 3.6)} m`

	-- the stomp: a ring where the foot will land, then the ground jumps
	local n = math.floor((t + WARN) / STOMP)
	if n > g.step and far < 500 then
		g.step = n
		local lands = Hunts.walk(g.path, G.speed, n * STOMP)
		local spot = lands + CFrame.lookAt(Vector3.zero, g.face):VectorToWorldSpace(Vector3.new(FEET[foot], 0, -6))
		Monsters.warn(spot, 30, WARN, Color3.fromRGB(255, 80, 60), function()
			Monsters.shockwave(spot, 46)
			local mine = Monsters.myBody()
			if mine and os.clock() - g.ram > 1 and ((mine.Position - spot) * FLAT).Magnitude < 30 then
				Monsters.knock(mine, spot, 20)
			end
		end)
	end

	-- the ram
	if body and far < 45 and os.clock() - g.ram > G.cooldown then
		local v = body.AssemblyLinearVelocity
		for _, x in FEET do
			local at2 = at:PointToWorldSpace(Vector3.new(x, 0, -4))
			if ((body.Position - at2) * FLAT).Magnitude < G.reach * 0.65 and (v * FLAT).Magnitude >= G.ram then
				g.ram = os.clock()
				remote:FireServer("Ram")
				Monsters.puff(body.Position + Vector3.yAxis * 3, "smoke", WHITE, 7, 18, 40)
				Monsters.puff(body.Position + Vector3.yAxis * 3, "sparkles", C.gold, 3, 14, 40)
				Monsters.sound("honk", pos + Vector3.yAxis * 40, 0.38 + math.random() * 0.1, 1)
				Audio.play("hit", 0.6, 1)
				body.AssemblyLinearVelocity = v * 0.75 + Vector3.yAxis * 12
				break
			end
		end
	end
end)
