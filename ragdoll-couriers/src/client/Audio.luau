-- Sound: one-shot effects, the music playlist, and an engine on every vehicle (3D, pitched with its speed).
-- Effect ids come from Config.Sounds (Kenney CC0 recordings, art/audio/kenney) or Config.SoundFallbacks.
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
	s.Volume = (volume or 0.7) * Config.SfxVolume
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

-- music: the Config.Music playlist, shuffled, one track after another
local playlist = table.clone(Config.Music)
for k = #playlist, 2, -1 do
	local j = math.random(k)
	playlist[k], playlist[j] = playlist[j], playlist[k]
end
local trackIndex = 1
local music = Instance.new("Sound")
music.Name = "Music"
music.Volume = Config.MusicVolume
music.Parent = SoundService
local function updateMusic()
	if #playlist == 0 then
		return
	end
	if on("Music") then
		if not music.IsPlaying then
			music.SoundId = playlist[trackIndex]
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

-- engines: a looping Sound in each vehicle's body, silent at a standstill (no idling drone), louder and higher the
-- faster it goes. Recorded loops bend pitch less than the old synth loop, so they don't turn into chipmunks.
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
			local own = Config.EngineSounds[body:GetAttribute("Vehicle") or ""]
			local s = Instance.new("Sound")
			s.Name = "Engine"
			s.SoundId = if own then own.id else soundId
			s.Looped = true
			s.Volume = 0
			s.RollOffMinDistance = 12
			s.RollOffMaxDistance = 140
			if own and own.loop then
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
		local pitch = if own
			then 0.9 + 0.35 * speed
			else (Config.EnginePitch[vehicle] or 1) * (0.75 + Config.EngineRev * speed)
		local gain = if own then own.gain else 1
		local moving = math.clamp((speed - 0.03) / 0.15, 0, 1) -- fades in over the first few studs/s
		local seat = body.Parent and body.Parent:FindFirstChild("Seat") :: Seat?
		local floor = if own and own.idle and seat and seat.Occupant then own.idle else 0 -- rotors turn while seated
		local volume = if sfx
			then 0.1 * math.max(moving, floor) * math.max(math.min(speed + 0.3, 1), floor) * gain
			else 0
		s.PlaybackSpeed += (pitch - s.PlaybackSpeed) * math.min(1, dt * 8)
		s.Volume += (volume - s.Volume) * math.min(1, dt * 8)
	end
end)

return Audio
