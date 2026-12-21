-- Garden gnomes (Secrets.server builds them in workspace.Gnomes): the ones you've found vanish from your screen,
-- so the ones left are the ones to hunt. Found ids arrive as the player attribute Gnomes ("1,5,17").

local Players = game:GetService("Players")
local player = Players.LocalPlayer

local folder = workspace:WaitForChild("Gnomes", 60)
if not folder then
	return -- the old city has none
end

local function refresh()
	local found = {}
	for id in string.gmatch(player:GetAttribute("Gnomes") or "", "%d+") do
		found[tonumber(id)] = true
	end
	for _, gnome in folder:GetChildren() do
		local hide = if found[gnome:GetAttribute("Gnome")] then 1 else 0
		for _, p in gnome:GetDescendants() do
			if p:IsA("BasePart") then
				p.LocalTransparencyModifier = hide
			end
		end
	end
end
refresh()
player:GetAttributeChangedSignal("Gnomes"):Connect(refresh)
folder.ChildAdded:Connect(refresh) -- streamed in
