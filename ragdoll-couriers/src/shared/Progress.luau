-- XP, levels and which districts are open. Pure logic.

local Progress = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Progress.config = if script then require(script.Parent.Config) else nil :: any

function Progress.xpFor(coinsPaid: number): number
	local Config = Progress.config
	return math.floor(Config.XPBase + math.max(0, coinsPaid) * Config.XPPerCoin + 0.5)
end

-- XP needed to go from level L to L + 1.
function Progress.needed(level: number): number
	return math.floor(Progress.config.LevelXP * level ^ 1.4 + 0.5)
end

-- Level for a lifetime XP total, plus XP into that level and XP the level needs.
function Progress.level(xp: number): (number, number, number)
	local level, rest = 1, xp
	while rest >= Progress.needed(level) do
		rest -= Progress.needed(level)
		level += 1
	end
	return level, rest, Progress.needed(level)
end

-- District name -> true for every district open at this level.
function Progress.districts(level: number): { [string]: boolean }
	local open = {}
	for _, d in Progress.config.Districts do
		if level >= d.level then
			open[d.name] = true
		end
	end
	return open
end

return Progress
