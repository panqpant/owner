---
tags: [gameplay]
---
# Smashing

Hedges, trees, benches, lamp posts, phone boxes, bus stops and about 10,000 other things burst instead of stopping you dead
(24 kinds, `Config.Smash.things`). Each has its own sound, bits and cost in speed. Buildings, rocks, big pines, cabins and cars
are still solid.

- Above 13 studs/s it just goes. Slower, pushing against it for half a second does it, so a tree can't trap you.
- It's back after 25 seconds, once you're 60 studs away. Each player sees their own damage.
- Three in a row starts a SMASH combo. On a job, five or more pay +0.5% each, up to +25%.

## Road edges
About one spot in four beside a road has a sheer step of 2 to 6 studs, which the vehicle drove into like a wall. `Climb.luau`
looks at the ground ahead every 0.4 studs and lifts the vehicle over anything up to 6.5. Walls, hillsides and bridge rails
with a drop behind them still stop you.

Code: `src/client/Smash.client.luau`, `src/client/Climb.luau` (called from Courier.client), `onSmash` in Main.server
Linked: [[Riding]], [[Crashes and Ragdoll]], [[Special Deliveries]]
