---
tags: [retention]
---
# Playtime Gifts

Eight gifts through the first hour of every visit (2, 5, 10, 15, 20, 30, 45, 60 minutes): coins that grow
with level, short Lucky x2 boosts (8 minutes an hour, kept small so the paid Lucky 15 still matters), and
"Rare job" / "Epic job" gifts that put a parcel of that rarity on the next [[Job Board]]. The GIFTS button
counts down to the next one and says CLAIM! when one is ready. The main lever for 1-hour sessions.

Code: `Config.PlaytimeGifts`, `Session.giftCoins`/`canClaim` (`src/shared/Session.luau`, tested),
GetGifts/ClaimGift in `Main.server.luau`, `showGifts` in `Courier.client.luau`
Linked: [[Coins]], [[Economy]], [[Server Events]]
