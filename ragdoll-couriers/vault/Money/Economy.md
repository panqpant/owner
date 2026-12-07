---
tags: [economy]
---
# Economy

Simulated by `tests/economy.sim.luau` (one-hour sessions, with gifts, chains, events and golden parcels):
E-Bike ~6 min, Cargo ~17, Van ~44, Rocket ~59 (the best vehicle lands at the end of a first hour);
promotion stars at ~1.3, 1.5, 2.2 and 3.4 hours. Re-run after any price or reward change.

The launch game's career (tiers 1-6 and prestige) is simulated by `tests/career.sim.luau` from the numbers in
`src/shared/Career.luau`. It gates on 7 players' median and errors when a pacing target is missed: see
[[Design Bible]]. When step 12 moves the live game onto the career, the two sims merge.

Linked: [[Coins]], [[Promotions]], [[Garage and Upgrades]], [[Shelf]], [[Design Bible]]
