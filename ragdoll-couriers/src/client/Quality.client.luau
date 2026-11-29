-- Adaptive quality: if this device can't hold ~30 FPS, draw less (traffic over a shorter distance, fewer
-- pedestrians), and give it back once it's comfortable again. Sets the LocalPlayer attribute LowQuality,
-- which Traffic.client and Pedestrians.client read.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local fps, low, since = 60, false, os.clock()

RunService.RenderStepped:Connect(function(dt)
	fps += (1 / math.max(dt, 1 / 240) - fps) * math.min(1, dt * 2) -- smoothed over ~half a second
	local want = if low then fps < 45 else fps < 28 -- different thresholds both ways: no flickering
	if want ~= low then
		if os.clock() - since > (if low then 10 else 3) then -- slow to give back, quick to help
			low = want
			player:SetAttribute("LowQuality", low)
			since = os.clock()
		end
	else
		since = os.clock()
	end
end)
