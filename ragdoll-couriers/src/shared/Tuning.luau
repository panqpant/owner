-- The tuning garage's rules (Config.Tuning): what each vehicle wears and what a player may put on it.
-- The server enforces these; the garage screen uses them to lock and price options. Pure logic.

local Tuning = {}

-- Lune tests set this themselves (there's no `script` outside Roblox).
Tuning.config = if script then require(script.Parent.Config) else nil :: any

export type Look = {
	primary: string,
	trim: string,
	box: string,
	finish: string,
	glow: string,
	glowMode: string,
	trail: string,
	smoke: string,
	tint: string,
	lights: string,
	skin: string,
	horn: string,
	plate: string, -- "" is the owner's username (filtered text otherwise; see Tuning.cleanPlate)
}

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
	local look: any = {
		primary = t.primary or profile.paint or "",
		trim = t.trim or "",
		box = t.box or "",
		finish = t.finish or "Gloss",
		plate = t.plate or "",
	}
	for _, e in Tuning.config.Tuning.extras do
		look[e.key] = t[e.key] or ""
	end
	return look
end

-- A plate's text in house form (capitals, single spaces), or nil when it can't be one: up to
-- Config.Tuning.plateLength of A-Z, 0-9 and spaces. The server also filters it (TextService) before saving it.
function Tuning.cleanPlate(text: string): string?
	if type(text) ~= "string" then
		return nil
	end
	local s = string.match(string.gsub(string.upper(text), "%s+", " "), "^%s*(.-)%s*$") :: string
	if s == "" or #s > Tuning.config.Tuning.plateLength or string.find(s, "[^A-Z0-9 ]") then
		return nil
	end
	return s
end

-- The plate a vehicle shows when its owner hasn't bought one: their username, as far as it fits.
function Tuning.defaultPlate(name: string): string
	return string.sub(string.gsub(string.upper(name), "[^A-Z0-9]", ""), 1, Tuning.config.Tuning.plateLength)
end

-- A shared extra (Config.Tuning.extras) and one of its options, by key.
function Tuning.extra(key: string): any?
	for _, e in Tuning.config.Tuning.extras do
		if e.key == key then
			return e
		end
	end
	return nil
end
function Tuning.option(extra: string, key: string): any?
	local e = Tuning.extra(extra)
	if e then
		for _, o in e.options do
			if o.key == key then
				return o
			end
		end
	end
	return nil
end

-- ok, the coins it takes (0 when owned or free), and why not. Owned once, for every vehicle.
function Tuning.canExtra(profile: any, extra: string, key: string): (boolean, number?, string?)
	local o = Tuning.option(extra, key)
	if not o then
		return false, nil, "Not in the catalogue"
	elseif o.cost == 0 or (profile.owned or {})["x:" .. extra .. ":" .. key] then
		return true, 0, nil
	elseif profile.coins < o.cost then
		return false, o.cost, "Need " .. o.cost
	end
	return true, o.cost, nil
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
	elseif type(change.extra) == "string" and type(change.option) == "string" then
		local ok, cost, why = Tuning.canExtra(profile, change.extra, change.option)
		if not ok then
			return false, 0, why
		end
		if (cost :: number) > 0 then
			profile.owned["x:" .. change.extra .. ":" .. change.option] = true
		end
		local t = profile.tuning[vehicle] or {}
		t[change.extra] = if change.option == "" then nil else change.option
		profile.tuning[vehicle] = t
		return true, cost :: number, nil
	elseif type(change.plate) == "string" then
		-- "" goes back to the username, free; new text costs plateCost (the server has filtered it already)
		local text = if change.plate == "" then "" else Tuning.cleanPlate(change.plate)
		if not text then
			return false, 0, "Letters, numbers and spaces, up to " .. Tuning.config.Tuning.plateLength
		end
		local t = profile.tuning[vehicle] or {}
		if (t.plate or "") == text then
			return true, 0, nil
		end
		local cost = if text == "" then 0 else Tuning.config.Tuning.plateCost
		if profile.coins < cost then
			return false, 0, "Need " .. cost
		end
		t.plate = if text == "" then nil else text
		profile.tuning[vehicle] = t
		return true, cost, nil
	end
	return false, 0, "Nothing to change"
end

-- Takes a part's palette texture off or puts it back (a SurfaceAppearance only works as the part's own child, so
-- it waits in a "PaletteOff" folder). Returns the texture when it's on.
local function palette(p: BasePart, on: boolean): SurfaceAppearance?
	local sa = p:FindFirstChildOfClass("SurfaceAppearance")
	local kept = p:FindFirstChild("PaletteOff")
	if on and not sa and kept then
		sa = kept:FindFirstChildOfClass("SurfaceAppearance")
		if sa then
			sa.Parent = p
		end
	elseif not on and sa then
		if not kept then
			kept = Instance.new("Folder")
			kept.Name = "PaletteOff"
			kept.Parent = p
		end
		sa.Parent = kept
		sa = nil
	end
	return sa
end

-- Writes the plate text on a Plate part's outward face (a SurfaceGui, so it replicates from the server).
local function plate(p: BasePart, text: string, body: BasePart?)
	local gui = p:FindFirstChild("PlateText") :: SurfaceGui?
	if not gui then
		local g = Instance.new("SurfaceGui")
		g.Name = "PlateText"
		g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		g.PixelsPerStud = 120
		g.LightInfluence = 1
		g.MaxDistance = 120
		local label = Instance.new("TextLabel")
		label.Name = "Text"
		label.Size = UDim2.fromScale(1, 1)
		label.BackgroundTransparency = 1
		label.TextScaled = true
		label.FontFace = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Heavy)
		label.TextColor3 = Color3.fromRGB(27, 35, 64)
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft, pad.PaddingRight = UDim.new(0.08, 0), UDim.new(0.08, 0)
		pad.PaddingTop, pad.PaddingBottom = UDim.new(0.12, 0), UDim.new(0.12, 0)
		pad.Parent = label
		label.Parent = g
		g.Parent = p
		gui = g
	end
	local g = gui :: SurfaceGui
	-- the face pointing out of the vehicle (imported meshes can be turned round, so not by name)
	local look = if body then body.CFrame.LookVector else Vector3.new(0, 0, -1)
	local out = if body and (p.Position - body.Position):Dot(look) > 0 then look else -look
	g.Face = if p.CFrame:VectorToObjectSpace(out).Z < 0 then Enum.NormalId.Front else Enum.NormalId.Back
	local label = g:FindFirstChild("Text") :: TextLabel
	label.Text = text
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
			-- a box skin is a Roblox material in the box colour, in place of the palette texture
			local skin = p.Name ~= "Trim" and Tuning.option("skin", look.skin or "")
			local material = skin and skin.material
			local sa = palette(p, material == nil)
			if sa then
				(sa :: any).Color = tint
			else
				p.Color = if skin and skin.hex then Color3.fromHex(skin.hex) else tint
				p.Material = (Enum.Material :: any)[material or "SmoothPlastic"]
			end
		elseif p.Name == "Glass" then
			-- tinted glass is its own colour with a little shine: tinting the palette's glossy glass barely showed
			-- (measured in Play: Limo set the multiply to 0.18 and it still read pale from the reflections)
			local o = Tuning.option("tint", look.tint or "")
			local hex = o and o.hex
			palette(p, hex == nil)
			if hex then
				p.Color = Color3.fromHex(hex)
				p.Material = Enum.Material.SmoothPlastic
				p.Reflectance = 0.12
			else
				p.Reflectance = 0
			end
		elseif p.Name == "Lights" then
			local o = Tuning.option("lights", look.lights or "")
			local hex = o and o.hex
			palette(p, hex == nil)
			if hex then
				p.Color = Color3.fromHex(hex)
				p.Material = Enum.Material.Neon
			else
				p.Material = Enum.Material.SmoothPlastic
			end
		elseif p.Name == "Plate" or p.Name == "PlateFront" or p.Name == "TrailerPlate" then
			plate(p, if (look.plate or "") ~= "" then look.plate else Tuning.defaultPlate(model.Name), body)
		end
	end
	if body then
		body:SetAttribute("Finish", finish.key) -- Chameleon's colour shift runs on each client (Garage.luau)
		-- the shared extras, as colours ("rainbow" for the rainbow ones); src/client/Extras.luau draws them
		for _, e in Tuning.config.Tuning.extras do
			local key = (look :: any)[e.key] or ""
			local o = key ~= "" and Tuning.option(e.key, key)
			local attr = "X_" .. e.key
			body:SetAttribute(attr, if o then (o.hex or o.key) else nil)
		end
	end
end

return Tuning
