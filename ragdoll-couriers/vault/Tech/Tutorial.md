---
tags: [tech, retention]
---
# Tutorial

The first 3 minutes, for players with no deliveries ([[Retention Plan]]). There's no menu first:
1. **Loading screen** (`src/first/Loading.client.luau`): the logo over a screenshot of the real map. It lifts only when you're
   on your vehicle and the ground round you has been in for 2 seconds. The server holds the vehicle still until then (the
   message Ready): it used to fall through ground that hadn't loaded and crash.
2. **The start:** a quiet farm lane facing the skyline, a ramp 95 studs ahead (`WorldSecrets.first`). The pillow job
   starts by itself and the scooter is already rolling (`rollUntil` in Courier.client).
3. **The first door** is in plain view down the same road, so the green light never leads into a wall.
4. **The first delivery is always a level-up.** The result says about how many more deliveries to the next unlock.

Tips are a few big words, moved on by what they do. They start on the player attribute FirstDrop, not a message: one sent
that early can go to another script.

**Testing it:** set the workspace attribute `FreshPlayer` to true in Studio, then Play. You're a brand-new player and
nothing is saved. Remove it afterwards.

Code: `src/client/Tutorial.client.luau`, `Config.FirstParcel`, `art/map/world_secrets.py`
Linked: [[Job Board]], [[Crashes and Ragdoll]]
