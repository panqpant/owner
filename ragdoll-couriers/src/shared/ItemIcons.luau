-- Image ids for the item icon sheets (art/export/items/sheet_NN.png, 256 icons of 128 px each, in item
-- id order). Upload them (Asset Manager, bulk import) and paste each as "rbxassetid://123..." in order.
-- Until then the Dex and job board show coloured rarity tiles instead of icons.
local ItemIcons = {}

ItemIcons.sheets = {
	"rbxassetid://129846425196148", -- 01
	"rbxassetid://101449890911998", -- 02
	"rbxassetid://93650723350939", -- 03
	"rbxassetid://107969244726351", -- 04
	"rbxassetid://97358300483784", -- 05
	"rbxassetid://78782246144493", -- 06
	"rbxassetid://82151345750307", -- 07
	"rbxassetid://124378200244665", -- 08
	"rbxassetid://86930285238880", -- 09
	"rbxassetid://90000809787241", -- 10
	"rbxassetid://123123508910762", -- 11
	"rbxassetid://139972657346911", -- 12
	"rbxassetid://73419983105432", -- 13
	"rbxassetid://121299545150046", -- 14
	"rbxassetid://92782985385808", -- 15
	"rbxassetid://97831666382641", -- 16
	"rbxassetid://74781796799419", -- 17
	"rbxassetid://123074516581106", -- 18
	"rbxassetid://101108812104422", -- 19
	"rbxassetid://128894737030445", -- 20
	"rbxassetid://126391623458200", -- 21
	"rbxassetid://139351637594316", -- 22
	"rbxassetid://107055124550757", -- 23
	"rbxassetid://92237250607545", -- 24
	"rbxassetid://105130382832822", -- 25
	"rbxassetid://116932370820478", -- 26
	"rbxassetid://121726240638425", -- 27
	"rbxassetid://122714938576275", -- 28
	"rbxassetid://135881412778033", -- 29
	"rbxassetid://118376096355605", -- 30
	"rbxassetid://95460968689491", -- 31
	"rbxassetid://72279948714719", -- 32
	"rbxassetid://130890681444474", -- 33
	"rbxassetid://106205616077966", -- 34
	"rbxassetid://122019649531961", -- 35
	"rbxassetid://115357447339651", -- 36
	"rbxassetid://123027489626495", -- 37
	"rbxassetid://93730620132720", -- 38
	"rbxassetid://138114038915764", -- 39
	"rbxassetid://94367868402106", -- 40
	"rbxassetid://78968492587865", -- 41
	"rbxassetid://129415092542388", -- 42
	"rbxassetid://124116088481171", -- 43
	"rbxassetid://127894951273414", -- 44
	"rbxassetid://96556888970222", -- 45
	"rbxassetid://82329703941516", -- 46
	"rbxassetid://81410940113615", -- 47
	"rbxassetid://93438838005183", -- 48
	"rbxassetid://137901009677275", -- 49
	"rbxassetid://124904936250440", -- 50
	"rbxassetid://108832339670188", -- 51
	"rbxassetid://75267646021071", -- 52
	"rbxassetid://111140223766686", -- 53
	"rbxassetid://103338888817254", -- 54
	"rbxassetid://117000082021579", -- 55
} :: { string }
-- The sheets are 2048 px with 128 px icons, but Roblox stores uploads at 1024 px at most: 64 px per icon there.
ItemIcons.CELL, ItemIcons.PER_ROW, ItemIcons.PER_SHEET = 64, 16, 256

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
