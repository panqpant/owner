--!strict
-- The coast road's drawbridge (built by WorldBuilder: workspace.World.Drawbridge). Every client swings it on the
-- server clock, so it is in the same place for everyone and a rider's own physics meets the leaves where they are.
-- Every child Model with a Hinge attribute turns about its hinge's X axis: Leaf and Arm by the bridge's angle, Boom by
-- the barrier's (Rest = the angle it was baked at).

local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")

local PERIOD = 150 -- seconds per cycle
local OPEN = math.rad(62)

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

-- the bridge's angle, the barrier's angle (pi/2 = up) and whether the lamps flash, t seconds into the cycle
local function state(t: number): (number, number, boolean)
	if t < 110 then
		return 0, math.pi / 2, false
	elseif t < 115 then -- warning: lamps, then the barriers come down
		return 0, math.pi / 2 * (1 - smooth((t - 111) / 3)), true
	elseif t < 125 then
		return OPEN * smooth((t - 115) / 10), 0, true
	elseif t < 137 then
		return OPEN, 0, true
	elseif t < 147 then
		return OPEN * (1 - smooth((t - 137) / 10)), 0, true
	end
	return 0, math.pi / 2 * smooth((t - 147) / 3), false
end

-- strong keys: a weak table can lose an instance's entry while the instance lives, and the offset taken again from
-- a raised leaf then counts that pose as closed (the leaves stuck open and the barriers swung out over the water)
local rel: { [Model]: CFrame } = {}
local shown: { [Model]: number } = {}

RunService.RenderStepped:Connect(function()
	local world = workspace:FindFirstChild("World")
	local bridge = world and world:FindFirstChild("Drawbridge")
	if not bridge then
		return
	end
	local t = workspace:GetServerTimeNow() % PERIOD
	local lift, barrier, flashing = state(t)
	for _, m in bridge:GetChildren() do
		local hinge = m:GetAttribute("Hinge")
		if not (m:IsA("Model") and typeof(hinge) == "CFrame" and m.PrimaryPart) then
			continue
		end
		local model = m :: Model
		if not rel[model] then -- as streamed in: at its Rest angle
			rel[model] = (hinge * CFrame.Angles((model:GetAttribute("Rest") or 0) :: number, 0, 0)):ToObjectSpace(
				model:GetPivot()
			)
		end
		local angle = if model.Name:sub(1, 4) == "Boom" then barrier else lift
		if shown[model] ~= angle then
			shown[model] = angle
			model:PivotTo(hinge * CFrame.Angles(angle, 0, 0) * rel[model])
		end
	end
	local on = flashing and (t % 1) < 0.5
	for _, lamp in CollectionService:GetTagged("DrawbridgeLamp") do
		(lamp :: BasePart).Color = if on then Color3.fromHex("ff3020") else Color3.fromHex("5a1010");
		(lamp :: BasePart).Material = if on then Enum.Material.Neon else Enum.Material.SmoothPlastic
	end
end)
