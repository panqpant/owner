-- Sound: one-shot effects, the music loop, and an engine on every vehicle (3D, pitched with its speed).
-- Ids come from Config.Sounds (our own synthesised sounds, once uploaded) or Config.SoundFallbacks.
-- Music and effects can each be switched off; the choice is saved with the player (attributes Music/Sfx).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local player = Players.LocalPlayer

local Audio = {}

local function id(name: string): string?
	local s = Config.Sounds[name]
	if s and s ~= "" then
		return s
	end
	return Config.SoundFallbacks[name]
end

local function on(attribute: string): boolean
	return player:GetAttribute(attribute) ~= false
end

function Audio.play(name: string, speed: number?, volume: number?)
	local soundId = id(name)
	if not soundId or not on("Sfx") then
		return
	end
	local s = Instance.new("Sound")
	s.SoundId = soundId
	s.Volume = volume or 0.7
	s.PlaybackSpeed = speed or 1
	s.Parent = SoundService
	s:Play()
	s.Ended:Once(function()
		s:Destroy()
	end)
	task.delay(6, function()
		if s.Parent then
			s:Destroy()
		end
	end)
end

-- music (each session picks one of the tracks that are uploaded) and the city ambience under it
local track = if math.random() < 0.5 and id("music2") then "music2" else "music"
local music: Sound? = nil
local ambience: Sound? = nil
local function updateAmbience()
	local soundId = id("ambience")
	if not soundId then
		return
	end
	if not ambience then
		local a = Instance.new("Sound")
		a.Name = "Ambience"
		a.SoundId = soundId
		a.Looped = true
		a.Volume = 0.2
		a.Parent = SoundService
		ambience = a
	end
	local a = ambience :: Sound
	if on("Sfx") then
		if not a.IsPlaying then
			a:Play()
		end
	else
		a:Stop()
	end
end
player:GetAttributeChangedSignal("Sfx"):Connect(updateAmbience)
task.defer(updateAmbience)
local function updateMusic()
	local soundId = id(track)
	if not soundId then
		return
	end
	if not music then
		local m = Instance.new("Sound")
		m.Name = "Music"
		m.SoundId = soundId
		m.Looped = true
		m.Volume = Config.MusicVolume
		m.Parent = SoundService
		music = m
	end
	local m = music :: Sound
	if on("Music") then
		if not m.IsPlaying then
			m:Play()
		end
	else
		m:Stop()
	end
end
player:GetAttributeChangedSignal("Music"):Connect(updateMusic)
task.defer(updateMusic)

-- engines: a looping Sound in each vehicle's body; louder and higher the faster it goes
local engines: { [BasePart]: Sound } = {}
RunService.Heartbeat:Connect(function(dt)
	local soundId = id("engine")
	local folder = workspace:FindFirstChild("Vehicles")
	if not soundId or not folder then
		return
	end
	local sfx = on("Sfx")
	for _, model in folder:GetChildren() do
		local body = model:FindFirstChild("Body") :: BasePart?
		if body and not engines[body] then
			local s = Instance.new("Sound")
			s.Name = "Engine"
			s.SoundId = soundId
			s.Looped = true
			s.Volume = 0
			s.RollOffMinDistance = 12
			s.RollOffMaxDistance = 140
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
		local top = Config.Presets[Config.DefaultPreset].maxSpeed * (if v then v.speed else 1)
		local speed = math.clamp(body.AssemblyLinearVelocity.Magnitude / top, 0, 1.4)
		local pitch = (Config.EnginePitch[vehicle] or 1) * (0.75 + Config.EngineRev * speed)
		local volume = if sfx then 0.18 + 0.32 * math.min(speed, 1) else 0
		s.PlaybackSpeed += (pitch - s.PlaybackSpeed) * math.min(1, dt * 8)
		s.Volume += (volume - s.Volume) * math.min(1, dt * 8)
	end
end)

return Audio
