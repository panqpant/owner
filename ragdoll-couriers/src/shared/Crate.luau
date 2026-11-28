-- The Mystery Crate roll, kept separate so the odds can be tested and shown to players exactly as used.
local Crate = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Crate.config = if script then require(script.Parent.Config) else nil :: any

-- r is a number in [0, 1). Returns the prize row.
function Crate.roll(r: number)
	local odds = Crate.config.CrateOdds
	local acc = 0
	for _, prize in odds do
		acc += prize.chance
		if r < acc then
			return prize
		end
	end
	return odds[#odds]
end

return Crate
