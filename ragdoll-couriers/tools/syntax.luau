local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local bad = 0
for _, path in process.args do
	local ok, err = pcall(luau.compile, fs.readFile(path))
	if not ok then
		bad += 1
		print(path, err)
	end
end
print(#process.args, "files,", bad, "bad")
