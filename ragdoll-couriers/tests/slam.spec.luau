-- Run with: lune run tests/slam.spec.luau
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local env = setmetatable({ Vector3 = roblox.Vector3, Color3 = roblox.Color3, Enum = roblox.Enum }, { __index = _G })
local S = luau.load(fs.readFile("src/shared/Config.luau"), { environment = env })().Slam
local Slam = luau.load(fs.readFile("src/shared/Slam.luau"), { environment = env })()
Slam.config = S
local V = roblox.Vector3.new

local v = Slam.velocity(V(0, 0, -45))
local at, t = Slam.land(V(0, 5, 0), v, 0)
assert(t > 1 and t < 2.5, "long enough to steer, short enough to stay punchy: " .. t)
assert(at.Z < -60 and at.Z > -160, "a scooter's launch covers a street: " .. at.Z)
assert(Slam.possible(V(0, 5, 0), at, v, t), "its own landing is believable")
assert(not Slam.possible(V(0, 5, 0), V(0, 0, -900), v, t), "a teleport isn't")
assert(not Slam.possible(V(0, 5, 0), at, v, 0.05), "nor an instant one")

local dead = Slam.score(0, 0) :: number
assert(dead > (Slam.score(S.rings[2].radius, 0) :: number), "the centre pays most")
assert((Slam.score(0, 1000) :: number) > dead, "further pays more")
assert(Slam.score(S.rings[#S.rings].radius + 1, 0) == nil, "outside the rings is a miss")
print("slam ok")
