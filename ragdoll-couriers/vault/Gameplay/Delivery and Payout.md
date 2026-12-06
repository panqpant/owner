---
tags: [gameplay, economy]
---
# Delivery and Payout

Reaching the drop pays: base pay x condition, plus speed, clean-ride and hand-off bonuses, plus the
[[Bonuses]] pile, times your multiplier (passes, rank, Lucky 15).

- Anti-cheat runs first ([[Anti-cheat]]).
- Updates the [[Delivery Dex]], XP ([[Levels and XP]]), challenges ([[Daily and Weekly]]),
  the [[Server Goal]], records, and announces rare deliveries to the server.
- Then a fresh [[Job Board]].

Code: `src/server/Main.server.luau` (deliver), `src/shared/Formula.luau`, result screen in `Courier.client.luau` (showResult)
