---
tags: [tech]
---
# Test Panel

F2 in Studio playtests: +10,000 coins, +1 level, every vehicle, finish the current job (ridden at
par, anti-cheat still runs), shelf +8 hours, wipe the save (kicks you; Play again as a new player).
The server ignores it outside Studio.

**RIDE NEXT** cycles through every vehicle that has a model (`VehicleSpecs`), in name order, including ones not on
sale yet. It neither grants the vehicle nor changes the equipped one, because Studio Play saves to the real save.

## F3: performance budget
F3 in Studio shows FPS, ping, memory, streamed-in parts, instances, moving physics parts, traffic, pedestrians and
the quality level. Each budgeted number is marked OK or OVER: PC needs 55 FPS, 2.5 GB and 40k parts; a phone needs
30 FPS, 1.2 GB and 15k parts. Turn on Studio's Device emulator (Test tab) and it switches to the phone budget.
Studio's memory figure includes Studio itself; the real one shows in the live game's F9 console.

Code: `src/client/Diagnostics.client.luau`, `src/client/Admin.client.luau`, kind "Admin" in `Main.server.luau`, `Data.wipe`
Linked: [[Server Loop]], [[Shelf]], [[Saving]]
