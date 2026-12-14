-- Run with: lune run tests/walkmath.spec.luau
local WalkMath = require("../src/shared/WalkMath")

local function near(a, b, what)
	assert(math.abs(a - b) < 1e-9, `{what}: expected {b}, got {a}`)
end

-- forwards along a 10-stud walk at 2 studs/s from s = 3
local s, d = WalkMath.pingPong(10, 3, 1, 2, 2)
near(s, 7, "still going out")
near(d, 1, "heading out")
s, d = WalkMath.pingPong(10, 3, 1, 2, 5) -- 13 travelled -> bounced off the end at 10, back to 7
near(s, 7, "bounced back")
near(d, -1, "heading back")
s, d = WalkMath.pingPong(10, 3, 1, 2, 10) -- 23 -> past 20, out again from 0 to 3
near(s, 3, "second lap")
near(d, 1, "out again")

-- backwards from s = 3: hits 0 after 1.5 s, then walks out
s, d = WalkMath.pingPong(10, 3, -1, 2, 1)
near(s, 1, "going back")
near(d, -1, "heading back")
s, d = WalkMath.pingPong(10, 3, -1, 2, 2.5)
near(s, 2, "bounced off the start")
near(d, 1, "heading out")

-- traffic jam clock: frozen during a jam, then runs on from where it stopped
near(WalkMath.jamTime(100, 0, 0, 0), 100, "never jammed")
near(WalkMath.jamTime(105, 0, 100, 130), 100, "mid-jam: stopped at the start")
near(WalkMath.jamTime(140, 0, 100, 130), 110, "after: minus the 30 s jam")
near(WalkMath.jamTime(200, 30, 150, 180), 140, "second jam: earlier jam banked in lost")

-- a zero-length walk stays put
s = WalkMath.pingPong(0, 0, 1, 5, 9)
near(s, 0, "zero length")

-- a bus (nose 15.5 from its middle) sees a rider ahead of it and beside it, not behind, a lane over or on a bridge
local function seen(x: number, y: number, z: number): boolean
	local pos, look, p = { X = 0, Y = 0, Z = 0 }, { X = 0, Y = 0, Z = 1 }, { X = x, Y = y, Z = z }
	return WalkMath.inPath(pos :: any, look :: any, p :: any, -15.5, 25.5, 7.5)
end
assert(seen(0, 2, 20), "ahead of the nose")
assert(seen(6, 2, 0), "alongside")
assert(not seen(0, 2, -17), "behind")
assert(not seen(16, 2, 10), "next lane")
assert(not seen(0, 30, 10), "on the bridge above")

print("walkmath ok")
