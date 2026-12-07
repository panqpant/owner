---
tags: [tech]
---
# Anti-cheat

Deliveries faster than physically possible, or after a teleport, are rejected and pay nothing.
Wipeout landings too far away don't count. Near misses are trusted within limits.

The speed limit comes from `Handling.topSpeed`: the vehicle's real top speed (fastest Feel, upgrades, a boost).
A vehicle that has no handling yet (the career's new ones) uses its class ceiling instead, from
`Config.ClassTopSpeed`: ground 110, water 90, air 170 studs/s before a boost. Its class is set in `Career.luau`.
Without this, a helicopter would be judged at scooter speed.

Code: `deliver` and the speed sampling in `Main.server.luau`, `Handling.topSpeed` · Guards: [[Delivery and Payout]]
