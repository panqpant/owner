---
tags: [tech]
---
# Saving

DataStore with session locks, retries, autosave every 2 minutes, save on leave and shutdown. Studio saves only
when the place is published and API access is on.

## Save format (v2, step 4)
- `Profile.migrate` brings a stored save up to `Profile.VERSION` one step at a time, then `Profile.reconcile`
  fills in any missing fields.
- **v1 to v2** adds the career: tier, licences, company, fleet, buildings, depot decor, prestige and place. A v1
  player starts at the highest tier their vehicles reach, with those licences, so nobody loses a vehicle.
  Promotion stars stay as `rank` for now; step 18 converts them to Global Stars.
- **A save from a newer version** (one place updated before another) is never played or written: the player is
  kicked with "please rejoin".
- Tested on three v1 saves in `tests/fixtures/saves_v1.json`. The owner's real v1 save (the live DataStore,
  read from Studio) migrated cleanly on 7 Dec 2026: version 2, tier 3, coins and level kept, lock released.

## Size
Roblox refuses a save over 4 MB. Past 3.5 MB, `Profile.fit` trims old history and receipts; a save still too big
isn't written. Lists that players grow have caps in `Profile.Caps`: decor 300, buildings 12, company name 24
characters. A fresh save is about 2 KB.

## One world, one place
Every city is in one big streamed world, so there's one place (`Config.Places.Hubtown`) and no teleports. The
owner chose this on 7 Dec 2026: no loading between cities. `Travel.go(player, place)` is kept, unused, for a later
place that needs its own (The Moon): it saves first, then teleports; the leave save releases the lock and the next
place's load waits for it. A Port City place was made for a teleport test and removed the same day.

## Names
Player-typed names (company, depot signs) go through `TextFilter.name`: `Names.prepare` tidies and length-checks
them, then Roblox's filter runs. If the filter is down, the name is refused.

Code: `src/server/Services/Data.luau`, `Profile.luau`, `Travel.luau`, `TextFilter.luau`, `src/shared/Names.luau`
