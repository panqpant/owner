-- Image ids for the UI's pictures: art/export/icons/<name>.png (made in Blender by
-- art/marketing/build_icons.py). Upload them and paste each "rbxassetid://..." next to its name.
-- Until then the UI shows a coloured tile with a letter in their place.
local UiIcons = {}

UiIcons.images = {
	menu_jobs = "",
	menu_garage = "",
	menu_store = "",
	menu_dex = "",
	menu_daily = "",
	menu_settings = "",
	menu_reset = "",
	menu_top = "",
	menu_invite = "",
	vehicle_scooter = "",
	vehicle_ebike = "",
	vehicle_cargobike = "",
	vehicle_van = "",
	vehicle_rocketscooter = "",
	upgrade_engine = "",
	upgrade_suspension = "",
	upgrade_brakes = "",
	upgrade_padding = "",
	upgrade_cargo = "",
	pass_2xpay = "",
	pass_bubblewrap_pro = "",
	pass_vip = "",
	pass_autoroute = "",
	pass_extra_offer = "",
	product_cash_small = "",
	product_cash_medium = "",
	product_cash_large = "",
	product_cash_huge = "",
	product_rocket_boost = "",
	product_insurance = "",
	product_lucky_hour = "",
	product_banana = "",
	product_starter_pack = "",
	product_crate = "",
	product_traffic_jam = "",
}

-- Store keys (Config.Passes / Config.Products) -> icon names.
UiIcons.store = {
	DoublePay = "pass_2xpay",
	BubbleWrapPro = "pass_bubblewrap_pro",
	VIP = "pass_vip",
	AutoRoute = "pass_autoroute",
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
