-- Tidies a name a player typed (company, depot sign) before it goes to Roblox's text filter
-- (server/Services/TextFilter.luau). Pure, so tests/names.spec.luau can check it.

local Names = {}

Names.MIN = 3

-- Trimmed, single-spaced and printable only. nil if it's too short or too long (`max` characters).
function Names.prepare(text: any, max: number): string?
	if type(text) ~= "string" or #text > max * 4 then
		return nil -- not text, or far too long to bother with
	end
	local clean = string.gsub(text, "[%c]", " ") -- tabs, newlines, control codes
	clean = string.gsub(clean, "%s+", " ")
	clean = string.match(clean, "^%s*(.-)%s*$") :: string
	local ok, length = pcall(utf8.len, clean)
	if not ok or not length or length < Names.MIN or length > max then
		return nil -- invalid UTF-8, or the wrong length
	end
	return clean
end

return Names
