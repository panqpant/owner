-- What we watch after launch, on the Creator Dashboard (Analytics > Funnels and Custom). Studio records nothing.
-- vault: Analytics. Never renumber a step: the dashboard keeps its history by number.

local AnalyticsService = game:GetService("AnalyticsService")

local Track = {}

Track.steps = {
	"Joined",
	"First ride",
	"First delivery",
	"Second job",
	"2 deliveries",
	"3 deliveries",
	"5 deliveries",
	"10 deliveries",
}
local AT = { [1] = 3, [2] = 5, [3] = 6, [5] = 7, [10] = 8 } -- deliveries -> step

local function log(method: string, player: Player, ...: any)
	local ok, why = pcall((AnalyticsService :: any)[method], AnalyticsService, player, ...)
	if not ok then
		warn("Analytics:", why)
	end
end

local function fields(...: string): { [string]: string }
	local out = {}
	for i, value in { ... } do
		out[`CustomField0{i}`] = value
	end
	return out
end

-- A new player's first session, step by step: where the line drops is where they quit.
function Track.step(player: Player, step: number)
	log("LogOnboardingFunnelStepEvent", player, step, Track.steps[step])
end

function Track.delivered(player: Player, deliveries: number, hunt: string?, stars: number?)
	if AT[deliveries] then
		Track.step(player, AT[deliveries])
	end
	if hunt then
		log("LogCustomEvent", player, "SpecialDelivery", stars, fields("Chaser - " .. hunt))
	end
end

function Track.bought(player: Player, kind: string, id: string)
	log("LogCustomEvent", player, "Bought", 1, fields("Kind - " .. kind, "Item - " .. id))
end

-- How far they'd got and what they were in the middle of (value: minutes played this visit).
-- shortcut: travelling to another place counts as a quit too, split it out when a second place opens.
function Track.quit(player: Player, doing: string)
	local n = player:GetAttribute("Deliveries") or 0
	local done = if n < 3 then tostring(n) elseif n < 10 then "3-9" elseif n < 50 then "10-49" else "50+"
	local since = player:GetAttribute("SessionStart")
	local minutes = if since then (workspace:GetServerTimeNow() - since) / 60 else 0
	log("LogCustomEvent", player, "Quit", minutes, fields("Doing - " .. doing, "Deliveries - " .. done))
end

return Track
