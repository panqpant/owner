-- Run with: lune run tests/route.spec.luau
local luau = require("@lune/luau")
local fs = require("@lune/fs")
local serde = require("@lune/serde")
local roblox = require("@lune/roblox")
local V = roblox.Vector3
local env = setmetatable({ Vector3 = V }, { __index = getfenv() })
local Route = luau.load(luau.compile(fs.readFile("src/shared/Route.luau")), { environment = env })()

-- a square block with a slow alley across it, and a bridge high over one corner
local net = Route.load({
	roads = { { "Main", "street", 30, 1 }, { "Alley", "alley", 12, 0.4 } },
	nodes = { { 0, 0, 0 }, { 200, 0, 0 }, { 200, 0, 200 }, { 0, 0, 200 }, { 0, 40, 100 }, { 200, 40, 100 } },
	edges = { { 1, 2, 1, {} }, { 2, 3, 1, {} }, { 3, 4, 1, {} }, { 4, 1, 1, {} }, { 1, 3, 2, {} }, { 5, 6, 1, {} } },
})
local pts, length = Route.find(net, V.new(10, 0, 3), V.new(200, 0, 190))
assert(math.abs(length - 380) < 15, "round the block, not down the slow alley: " .. length)
assert((pts[#pts] - V.new(200, 0, 190)).Magnitude < 1, "it ends at the drop-off")
local _, there = Route.find(net, V.new(100, 0, 0), V.new(150, 0, 0))
assert(math.abs(there - 50) < 1, "the same road: straight along it")
local _, east = Route.find(net, V.new(90, 0, 0), V.new(0, 0, 200), V.new(1, 0, 0))
assert(math.abs(east - 290) < 1, "turning round is worth it when it saves enough: " .. east)
local e = Route.snap(net, V.new(100, 0, 95))
assert(e ~= 6, "a bridge overhead isn't the road you're on")

-- the real roads: every pair of towns is joined, by a way that isn't silly
local text = fs.readFile("src/shared/WorldGraph.luau")
local real = Route.load(serde.decode("json", text:match("%[==%[(.*)%]==%]")))
local places = { V.new(3206, 10, 3209), V.new(1999, 13, 3392), V.new(4709, 90, 2368), V.new(4170, 337, 943), V.new(3226, 8, 5418), V.new(1680, 5, 1023), V.new(4382, 18, 3497), V.new(2167, 12, 2150) }
local worst, slowest = 0, 0
for i, a in places do
	for j, b in places do
		if i ~= j then
			local t = os.clock()
			local way, l = Route.find(real, a, b)
			slowest = math.max(slowest, os.clock() - t)
			assert(#way > 2, "no way between " .. i .. " and " .. j)
			worst = math.max(worst, l / (a - b).Magnitude)
			for k = 2, #way - 1 do
				assert((way[k] - way[k - 1]).Magnitude < 700, "a jump in the line")
			end
		end
	end
end
assert(worst < 3.5, "a silly detour: x" .. worst)
print(string.format("route ok: worst detour x%.2f, slowest search %.1f ms", worst, slowest * 1000))
