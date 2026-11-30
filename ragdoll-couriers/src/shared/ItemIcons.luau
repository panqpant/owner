-- Image ids for the item icon sheets (art/export/items/sheet_NN.png, 256 icons of 128 px each, in item
-- id order). Upload them (Asset Manager, bulk import) and paste each as "rbxassetid://123..." in order.
-- Until then the Dex and job board show coloured rarity tiles instead of icons.
local ItemIcons = {}

ItemIcons.sheets = {} :: { string }
ItemIcons.CELL, ItemIcons.PER_ROW, ItemIcons.PER_SHEET = 128, 16, 256

-- Bases whose pictures Roblox moderation could read as weapons, explosives or alcohol: their cells are left
-- empty in the sheets (art/items/render_icons.py NO_ICON) and the UI shows the rarity tile instead.
local NO_ICON = { Cannon = true, Firework = true, ShipInBottle = true }
local spec = require(script.Parent.ItemSpec)
local perBase = #spec.finishes * #spec.colourways

-- The sheet image and the 128 px square of it that holds this item's icon, or nil if not uploaded.
function ItemIcons.get(itemId: number): (string?, Vector2?)
	local base = spec.bases[(itemId - 1) // perBase + 1]
	if base and NO_ICON[base.id] then
		return nil, nil
	end
	local k = itemId - 1
	local sheet = ItemIcons.sheets[k // ItemIcons.PER_SHEET + 1]
	if not sheet or sheet == "" then
		return nil, nil
	end
	local cell = k % ItemIcons.PER_SHEET
	return sheet, Vector2.new(cell % ItemIcons.PER_ROW, cell // ItemIcons.PER_ROW) * ItemIcons.CELL
end

return ItemIcons
