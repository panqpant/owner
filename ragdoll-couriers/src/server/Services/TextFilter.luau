-- Every name a player types that others can see (company, depot signs) goes through here before it's
-- stored or shown. Roblox requires this filter. It fails closed: no filter answer, no name.

local TextService = game:GetService("TextService")

local Names = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("Names"))

local TextFilter = {}

-- The text as everyone may see it (blocked words come back as ####), or nil (invalid, or the filter is down:
-- ask them to try again). Yields.
function TextFilter.name(player: Player, text: any, max: number): string?
	local clean = Names.prepare(text, max)
	if not clean then
		return nil
	end
	local ok, result = pcall(function()
		local filtered = TextService:FilterStringAsync(clean, player.UserId, Enum.TextFilterContext.PublicChat)
		return filtered:GetNonChatStringForBroadcastAsync()
	end)
	if not ok then
		warn("Text filter failed for", player.Name, result)
		return nil
	end
	return result
end

return TextFilter
