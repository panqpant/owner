-- Sound: one-shot effects, the music playlist, and an engine on every vehicle (3D, pitched with its speed).
-- Every id and level is in Config: Sounds, Wind, Ambience, Music and EngineSounds.
-- Music and effects can each be switched off; the choice is saved with the player (attributes Music/Sfx).

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local player = Players.LocalPlayer

local Audio = {}

local function on(attribute: string): boolean
	return player:GetAttribute(attribute) ~= false
end
local function asset(id: number): string
	return "rbxassetid://" .. id
end

-- every take, fetched while the player is loading in and then kept: one that isn't held loads again each time it's
-- played, and the crash is heard 0.3 s after you see it
local takes = Instance.new("Folder")
takes.Name = "Takes"
for _, def in Config.Sounds do
	for _, id in def.ids do
		local s = Instance.new("Sound")
		s.SoundId = asset(id)
		s.Parent = takes
	end
end
takes.Parent = SoundService
task.spawn(ContentProvider.PreloadAsync, ContentProvider, { takes })

local duckUntil = 0
function Audio.play(name: string, speed: number?, volume: number?): Sound?
	local def = Config.Sounds[name]
	if not on("Sfx") then
		return nil
	end
	local s = Instance.new("Sound")
	s.SoundId = asset(def.ids[math.random(#def.ids)])
	s.Volume = (volume or 0.7) * def.gain * Config.SfxVolume
	s.PlaybackSpeed = (speed or 1) * (1 + (math.random() * 2 - 1) * (def.spread or 0))
	s.Parent = SoundService
	s:Play()
	if def.duck then
		duckUntil = os.clock() + 4
	end
	task.delay(8, s.Destroy, s) -- (every effect is shorter)
	return s
end

-- music: the Config.Music playlist, shuffled, one track after another
local playlist = table.clone(Config.Music)
for k = #playlist, 2, -1 do
	local j = math.random(k)
	playlist[k], playlist[j] = playlist[j], playlist[k]
end
local trackIndex = 1
local music = Instance.new("Sound")
music.Name = "Music"
music.Volume = 0
music.Parent = SoundService
local function updateMusic()
	if on("Music") then
		if not music.IsPlaying then
			music.SoundId = asset(playlist[trackIndex][1])
			music:Play()
		end
	else
		music:Stop()
	end
end
music.Ended:Connect(function()
	trackIndex = trackIndex % #playlist + 1
	updateMusic()
end)
player:GetAttributeChangedSignal("Music"):Connect(updateMusic)
task.defer(updateMusic)

-- loops that fade in and out: the wind, and the area you're in (attribute Area, from Minimap.client)
local function loop(name: string, id: number): Sound
	local s = Instance.new("Sound")
	s.Name, s.SoundId, s.Looped, s.Volume = name, asset(id), true, 0
	s.Parent = SoundService
	s:Play()
	return s
end
local wind = loop("Wind", Config.Wind.id)
local beds: { [string]: Sound } = {}
for name, bed in Config.Ambience do
	beds[name] = loop("Ambience_" .. name, bed.id)
end
local function ease(s: Sound, volume: number, rate: number)
	s.Volume += (volume - s.Volume) * math.min(1, rate)
end
RunService.Heartbeat:Connect(function(dt)
	local sfx = on("Sfx")
	ease(music, Config.MusicVolume * playlist[trackIndex][2] * (if os.clock() < duckUntil then 0.3 else 1), dt * 5)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local W = Config.Wind
	local rush = if root and sfx
		then math.clamp((root.AssemblyLinearVelocity.Magnitude - W.from) / (W.full - W.from), 0, 1)
		else 0
	ease(wind, W.volume * rush, dt * 6)
	wind.PlaybackSpeed = 0.8 + 0.4 * rush
	local here = Config.AmbienceAreas[player:GetAttribute("Area") or ""] or "country"
	for name, s in beds do
		ease(s, if sfx and name == here then Config.Ambience[name].volume * Config.SfxVolume else 0, dt * 0.7)
	end
end)

-- engines: a looping Sound in each vehicle's body, silent at a standstill (no idling drone), louder and higher the
-- faster it goes. They're recordings, so the pitch only bends a little.
local engines: { [BasePart]: Sound } = {}
RunService.Heartbeat:Connect(function(dt)
	local folder = workspace:FindFirstChild("Vehicles")
	if not folder then
		return
	end
	local sfx = on("Sfx")
	for _, model in folder:GetChildren() do
		local body = model:FindFirstChild("Body") :: BasePart?
		local own = body and Config.EngineSounds[body:GetAttribute("Vehicle") or ""]
		if body and own and not engines[body] then
			local s = Instance.new("Sound")
			s.Name = "Engine"
			s.SoundId = own.id
			s.Looped = true
			s.Volume = 0
			s.RollOffMinDistance = 12
			s.RollOffMaxDistance = 140
			if own.loop then
				s.PlaybackRegionsEnabled = true
				s.LoopRegion = NumberRange.new(own.loop[1], own.loop[2])
				s.TimePosition = own.loop[1]
			end
			s.Parent = body
			s:Play()
			engines[body] = s
		end
	end
	for body, s in engines do
		if not body.Parent then
			engines[body] = nil
			continue
		end
		local vehicle = body:GetAttribute("Vehicle") or "Scooter"
		local v = Config.Vehicles[vehicle]
		local flight = Config.Flight[vehicle] -- aircraft rev with their flying speed, not their taxi speed
		local top = if flight
			then flight.speed or flight.cruise
			else Config.Presets[Config.DefaultPreset].maxSpeed * (if v then v.speed else 1)
		local speed = math.clamp(body.AssemblyLinearVelocity.Magnitude / top, 0, 1.4)
		local own = Config.EngineSounds[vehicle]
		local pitch = 0.9 + 0.35 * speed
		local moving = math.clamp((speed - 0.03) / 0.15, 0, 1) -- fades in over the first few studs/s
		local seat = body.Parent and body.Parent:FindFirstChild("Seat") :: Seat?
		local floor = if own.idle and seat and seat.Occupant then own.idle else 0 -- rotors turn while seated
		local volume = if sfx
			then 0.1 * math.max(moving, floor) * math.max(math.min(speed + 0.3, 1), floor) * own.gain
			else 0
		s.PlaybackSpeed += (pitch - s.PlaybackSpeed) * math.min(1, dt * 8)
		s.Volume += (volume - s.Volume) * math.min(1, dt * 8)
	end
end)

return Audio
