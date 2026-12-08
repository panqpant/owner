-- The tuning garage's rules (Config.Tuning): what each vehicle wears and what a player may put on it.
-- The server enforces these; the garage screen uses them to lock and price options. Pure logic.

local Tuning = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Tuning.config = if script then require(script.Parent.Config) else nil :: any

export type Look = { primary: string, trim: string, box: string, finish: string }

function Tuning.finish(key: string): any?
	for _, f in Tuning.config.Tuning.finishes do
		if f.key == key then
			return f
		end
	end
	return nil
end

function Tuning.isZone(key: string): boolean
	for _, z in Tuning.config.Tuning.zones do
		if z.key == key then
			return true
		end
	end
	return false
end

-- What a vehicle is wearing: its saved tuning, else the old one-colour paint (profile.paint) on the body.
function Tuning.look(profile: any, vehicle: string): Look
	local t = (profile.tuning or {})[vehicle] or {}
	return {
		primary = t.primary or profile.paint or "",
		trim = t.trim or "",
		box = t.box or "",
		finish = t.finish or "Gloss",
	}
end

-- ok, and why not. "" (the vehicle's own colour) is always open; level opens Config.Paints; season paints
-- once earned.
function Tuning.colourOpen(profile: any, hex: string): (boolean, string?)
	if hex == "" then
		return true, nil
	end
	for _, p in Tuning.config.Paints do
		if p.hex == hex then
			if profile.level >= p.level then
				return true, nil
			end
			return false, "Level " .. p.level
		end
	end
	if table.find(profile.seasonPaints or {}, hex) then
		return true, nil
	end
	return false, "Locked"
end

-- ok, the coins it takes (0 when already owned or free), and why not
function Tuning.canFinish(profile: any, key: string): (boolean, number?, string?)
	local f = Tuning.finish(key)
	if not f then
		return false, nil, "No such finish"
	elseif f.cost == 0 or (profile.owned or {})["finish:" .. key] then
		return true, 0, nil
	elseif profile.coins < f.cost then
		return false, f.cost, "Need " .. f.cost
	end
	return true, f.cost, nil
end

-- Applies one change from the client to the save. `change` is { zone = key, hex = "rrggbb" } or { finish = key }.
-- Returns ok, the coins to take, and why not. The caller takes the coins (Data.addCoins) when ok.
function Tuning.apply(profile: any, vehicle: string, change: any): (boolean, number, string?)
	if type(change) ~= "table" or not profile.vehicles[vehicle] then
		return false, 0, "Not your vehicle"
	end
	profile.tuning = profile.tuning or {}
	profile.owned = profile.owned or {}
	if type(change.zone) == "string" and type(change.hex) == "string" then
		if not Tuning.isZone(change.zone) then
			return false, 0, "No such zone"
		end
		local ok, why = Tuning.colourOpen(profile, change.hex)
		if not ok then
			return false, 0, why
		end
		local t = profile.tuning[vehicle] or {}
		t[change.zone] = change.hex
		profile.tuning[vehicle] = t
		return true, 0, nil
	elseif type(change.finish) == "string" then
		local ok, cost, why = Tuning.canFinish(profile, change.finish)
		if not ok then
			return false, 0, why
		end
		profile.owned["finish:" .. change.finish] = true
		local t = profile.tuning[vehicle] or {}
		t.finish = change.finish
		profile.tuning[vehicle] = t
		return true, cost :: number, nil
	end
	return false, 0, "Nothing to change"
end

-- Puts a look on a built vehicle (Roblox only; the server's vehicles and the garage's preview copy): the body
-- colour and finish on its Paint parts (or the stand-in Shell), and the trim and box colours on its Trim and Box
-- parts where it has them. Those keep their palette texture, tinted ("" untints). A body colour of "" is the
-- vehicle's own (Body's Factory attribute). Looks only: nothing here touches physics.
function Tuning.restyle(model: Model, look: Look)
	local body = model.PrimaryPart or model:FindFirstChild("Body") :: BasePart?
	local factory = body and body:GetAttribute("Factory") or "e8443a"
	local colour = Color3.fromHex(if look.primary ~= "" then look.primary else factory)
	local finish = Tuning.finish(look.finish) or Tuning.finish("Gloss")
	local material = (Enum.Material :: any)[finish.material]
	for _, p in model:GetDescendants() do
		if not p:IsA("BasePart") then
			continue
		end
		if string.sub(p.Name, 1, 5) == "Paint" or p.Name == "Shell" then
			p.Color = colour
			p.Material = material
			p.Reflectance = finish.reflectance
		elseif p.Name == "Trim" or p.Name == "Box" or p.Name == "TrailerBox" then
			local hex = if p.Name == "Trim" then look.trim else look.box
			if hex == "" then -- the zone's factory tint (its faces are white in the mesh)
				hex = body and body:GetAttribute(if p.Name == "Trim" then "FactoryTrim" else "FactoryBox") or "ffffff"
			end
			local tint = Color3.fromHex(hex)
			local sa = p:FindFirstChildOfClass("SurfaceAppearance")
			if sa then
				(sa :: any).Color = tint
			else
				p.Color = tint
			end
		end
	end
	if body then
		body:SetAttribute("Finish", finish.key) -- Chameleon's colour shift runs on each client (Garage.luau)
	end
end

return Tuning
