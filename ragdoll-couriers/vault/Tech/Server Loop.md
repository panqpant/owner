---
tags: [tech]
---
# Server Loop

One server script runs offers, jobs, delivery, crashes, thieves, wipeouts, the co-op goal,
challenges and the season. One RemoteEvent (`Couriers`) carries every message, rate-limited.

Client → server: Pick, Reroll, Get*, Buy*, Equip, Paint, Setting, Code, Promote, PedHit, NearMiss, Admin (Studio).
Server → client: Offers, Job, Hit, Ragdoll, Recover, Delivered, Lost, Wipeout, Bonus, LevelUp, Announce, Profile, Dex, Store, Daily, Boards, Tutorial, Actor.

Linked: [[Saving]], [[Anti-cheat]], [[Client and HUD]]
Code: `src/server/Main.server.luau`, `src/server/Services/`
