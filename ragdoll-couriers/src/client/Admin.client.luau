-- F2 in Studio: a test panel (coins, a level, every vehicle, finish the job, fast-forward the shelf, wipe
-- the save). The server only obeys it in Studio (Main.server.luau, kind "Admin"). Never in the live game.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

if not RunService:IsStudio() then
	return
end

local Ui = require(script.Parent:WaitForChild("Ui"))
local remote = ReplicatedStorage:WaitForChild("Couriers") :: RemoteEvent
local player = Players.LocalPlayer

local gui = Ui.make("ScreenGui", {
	Name = "AdminPanel",
	ResetOnSpawn = false,
	DisplayOrder = 50,
	Enabled = false,
	Parent = player:WaitForChild("PlayerGui"),
})
local root = Ui.root(gui)
local card = Ui.card(root, UDim2.fromOffset(220, 578), UDim2.new(0, 16, 0.5, -289), Ui.colour.dark)
Ui.text({ Size = UDim2.new(1, -20, 0, 30), Position = UDim2.fromOffset(10, 8), Text = "TEST PANEL (F2)", Parent = card })
local BUTTONS = {
	{ "+10,000 COINS", "coins", Ui.colour.gold },
	{ "+1 LEVEL", "level", Ui.colour.blue },
	{ "ALL VEHICLES", "vehicles", Ui.colour.orange },
	{ "RIDE NEXT", "ride", Ui.colour.purple },
	{ "FINISH JOB", "finish", Ui.colour.green },
	{ "GIANT GOOSE", "goose", Ui.colour.gold },
	{ "SHELF +8 HOURS", "shelf", Ui.colour.teal },
	{ "WIPE SAVE", "wipe", Ui.colour.red },
}
for k, b in BUTTONS do
	local face = Ui.button(card, b[1], b[3], UDim2.new(1, -24, 0, 54), UDim2.fromOffset(12, 46 + (k - 1) * 66))
	face.Activated:Connect(function()
		remote:FireServer("Admin", b[2])
	end)
end

UserInputService.InputBegan:Connect(function(input, processed)
	if not processed and input.KeyCode == Enum.KeyCode.F2 then
		gui.Enabled = not gui.Enabled
	end
end)
