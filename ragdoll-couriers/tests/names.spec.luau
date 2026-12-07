-- Run with: lune run tests/names.spec.luau
local Names = require("../src/shared/Names")

local function eq(a, b, what)
	assert(a == b, `{what}: expected {b}, got {a}`)
end

eq(Names.prepare("  Speedy   Parcels  ", 24), "Speedy Parcels", "trimmed and single-spaced")
eq(Names.prepare("Line\nbreak\tco", 24), "Line break co", "control codes become spaces")
eq(Names.prepare("ab", 24), nil, "too short")
eq(Names.prepare("   a   ", 24), nil, "too short after trimming")
eq(Names.prepare(string.rep("a", 25), 24), nil, "too long")
eq(Names.prepare(string.rep("a", 24), 24), string.rep("a", 24), "exactly the limit")
eq(Names.prepare("Café Crème", 24), "Café Crème", "accents count as one character")
eq(Names.prepare("\255\254bad", 24), nil, "invalid UTF-8")
eq(Names.prepare(42, 24), nil, "not text")
eq(Names.prepare(string.rep("x", 1000), 24), nil, "huge")

print("names ok")
