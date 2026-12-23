-- The move input (keyboard, gamepad or thumbstick), for driving and for steering a launch.

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local studio = game:GetService("RunService"):IsStudio()
local player = Players.LocalPlayer

-- Old Roblox copies PlayerModule into PlayerScripts (with GetControls). Newer Roblox runs it from StarterPlayer
-- with no GetControls; don't require that one ourselves (getMoveVector reads input directly instead).
local legacyModule = player:WaitForChild("PlayerScripts"):WaitForChild("PlayerModule", 2)
local legacyApi = if legacyModule then require(legacyModule) :: any else nil
local controls = if type(legacyApi) == "table" and legacyApi.GetControls then legacyApi:GetControls() else nil
local camera = workspace.CurrentCamera

-- Move input in camera space (-Z forward, +X right), from keyboard, gamepad or the touch thumbstick.
local function getMoveVector(): Vector3
	local test = if studio then workspace:GetAttribute("TestMove") else nil -- a test driver's hands (Studio only)
	if test then
		return test
	end
	if controls then
		return controls:GetMoveVector()
	end
	-- new PlayerModule has no GetControls: read WASD/arrows ourselves (not while typing in chat)...
	if not UserInputService:GetFocusedTextBox() then
		local function held(a: Enum.KeyCode, b: Enum.KeyCode): number
			return if UserInputService:IsKeyDown(a) or UserInputService:IsKeyDown(b) then 1 else 0
		end
		local keys = Vector3.new(
			held(Enum.KeyCode.D, Enum.KeyCode.Right) - held(Enum.KeyCode.A, Enum.KeyCode.Left),
			0,
			held(Enum.KeyCode.S, Enum.KeyCode.Down) - held(Enum.KeyCode.W, Enum.KeyCode.Up)
		)
		if keys.Magnitude > 0 then
			return keys
		end
	end
	-- ...and for touch/gamepad, undo the camera-relative world direction the controls give the humanoid
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	local flat = camera.CFrame.LookVector * Vector3.new(1, 0, 1)
	if not humanoid or flat.Magnitude < 1e-3 then
		return Vector3.zero
	end
	return CFrame.lookAt(Vector3.zero, flat):VectorToObjectSpace(humanoid.MoveDirection)
end

return getMoveVector
