-- The handbrake: Space, R1 on a gamepad, or the SLIDE thumb button (which sets `touch`).

local UserInputService = game:GetService("UserInputService")
local studio = game:GetService("RunService"):IsStudio()

local Handbrake = { touch = false }

function Handbrake.held(): boolean
	return Handbrake.touch
		or UserInputService:IsKeyDown(Enum.KeyCode.Space) and not UserInputService:GetFocusedTextBox()
		or UserInputService:IsGamepadButtonDown(Enum.UserInputType.Gamepad1, Enum.KeyCode.ButtonR1)
		or studio and workspace:GetAttribute("TestSlide") == true -- (the test driver)
end

return Handbrake
