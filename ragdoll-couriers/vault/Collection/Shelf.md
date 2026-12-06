---
tags: [collection, retention]
---
# Shelf

Your rarest deliveries on show, earning coins while you're away. No management: it always shows the
best items in your [[Delivery Dex]], so delivering rarer items ([[Items and Rarity]]) raises the rate.

- Slots: 3, +1 every 5 levels, up to 12 ([[Levels and XP]]).
- Per hour: Common 8, Uncommon 16, Rare 35, Epic 75, Legendary 160, Mythic 350. Caps at 12 hours.
- Paid automatically on joining ("Your shelf earned..."), or with COLLECT in the Dex's SHELF tab.
- Adds to [[Coins]] alongside away tips. Not in the [[Economy]] sim yet.

Code: `src/shared/Shelf.luau` (tested by `tests/shelf.spec.luau`), `Config.Shelf`, `shelfNow`/`collectShelf`
in `Main.server.luau`, the SHELF tab in `src/client/Menus.luau` (showDex)
