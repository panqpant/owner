-- Image ids for the UI's pictures: art/export/icons/<name>.png (made in Blender by
-- art/marketing/build_icons.py). Upload them and paste each "rbxassetid://..." next to its name.
-- Until then the UI shows a coloured tile with a letter in their place.
local UiIcons = {}

UiIcons.images = {
	menu_jobs = "rbxassetid://82321430259871",
	menu_garage = "rbxassetid://75577799367306",
	menu_store = "rbxassetid://88608253536284",
	menu_dex = "rbxassetid://118396561645275",
	menu_daily = "rbxassetid://137760216072812",
	menu_settings = "rbxassetid://128636427960213",
	menu_reset = "rbxassetid://122555463621443",
	menu_top = "rbxassetid://93263458100936",
	menu_invite = "rbxassetid://133957987639759",
	menu_gifts = "rbxassetid://90252118166232",
	logo = "rbxassetid://84074564552789", -- art/export/marketing/logo.png (every menu's corner)
	loading_screen = "rbxassetid://101937925855236", -- also hard-coded in src/first/Loading.client.luau
	vehicle_scooter = "rbxassetid://96271047894609",
	vehicle_ebike = "rbxassetid://120505182528888",
	vehicle_cargobike = "rbxassetid://100100518999261",
	vehicle_van = "rbxassetid://103701771939176",
	vehicle_rocketscooter = "rbxassetid://139411284267858",
	upgrade_engine = "rbxassetid://81611692653529",
	upgrade_suspension = "rbxassetid://95180296814254",
	upgrade_brakes = "rbxassetid://116332094329061",
	upgrade_padding = "rbxassetid://135344656684768",
	upgrade_cargo = "rbxassetid://125768854457081",
	pass_2xpay = "rbxassetid://102440279724255",
	pass_foam_packing = "rbxassetid://138405325295314",
	pass_vip = "rbxassetid://96221805414178",
	pass_extra_offer = "rbxassetid://88515178082133",
	product_cash_small = "rbxassetid://103579450418799",
	product_cash_medium = "rbxassetid://107386909295583",
	product_cash_large = "rbxassetid://118307336879609",
	product_cash_huge = "rbxassetid://92368095828147",
	product_rocket_boost = "rbxassetid://92611677872925",
	product_insurance = "rbxassetid://95211485816282",
	product_lucky_hour = "rbxassetid://72365989284722",
	product_banana = "rbxassetid://93202134765327",
	product_starter_pack = "rbxassetid://93387616148345",
	product_crate = "rbxassetid://118139134891262",
	product_traffic_jam = "rbxassetid://94779299515387",
}

-- Store keys (Config.Passes / Config.Products) -> icon names.
UiIcons.store = {
	DoublePay = "pass_2xpay",
	FoamPacking = "pass_foam_packing",
	VIP = "pass_vip",
	ExtraOffer = "pass_extra_offer",
	CashSmall = "product_cash_small",
	CashMedium = "product_cash_medium",
	CashLarge = "product_cash_large",
	CashHuge = "product_cash_huge",
	RocketBoost = "product_rocket_boost",
	Insurance = "product_insurance",
	LuckyHour = "product_lucky_hour",
	Banana = "product_banana",
	StarterPack = "product_starter_pack",
	Crate = "product_crate",
	TrafficJam = "product_traffic_jam",
}

function UiIcons.get(name: string?): string?
	local id = name and UiIcons.images[name]
	return if id and id ~= "" then id else nil
end

return UiIcons
