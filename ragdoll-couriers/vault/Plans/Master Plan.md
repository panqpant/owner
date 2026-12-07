---
tags: [plans]
---
# Master Plan: Deliver Anything, Anywhere

Decided with the owner on 7 Dec 2026. This is the target for the launch game. Every feature note links back here.

## Owner's decisions
- **Everything at launch:** career tiers 1-6, every place except the Moon, the company layer and prestige.
- **The Moon is the first big post-launch update** (tier 7), not in the launch game.
- **Start on a beat-up moped** (not on foot): sputtering, smoking, barely holding together. The rags in rags to riches.
- **Physical depot plots** in a Business Park that anyone can visit, if it makes the game better (it does: social and show-off).
- **Tone: EXTREME.** Over-the-top everything. Spectacle is what spreads. The Moon comes after launch as the big update.

## The arc
From a wrecked moped in Hubtown to a sky-freight empire (and, in the first big update, rockets full of parcels to the Moon). Every tier is a new way to play
around the same core: ragdoll physics comedy and "will it survive?".

| Tier | You are | You ride | New verb | Place |
|---|---|---|---|---|
| 1 | Moped Rookie | a smoking moped | first deliveries, crash comedy | Hubtown |
| 2 | Bike Courier | bikes, e-bikes, scooters | weaving traffic, stunt shortcuts, rooftop drops | Hubtown |
| 3 | Van Driver | vans | multi-drop routes, huge fragile loads | Hubtown |
| 4 | Depot Boss | your fleet | your depot plot, hiring couriers, contracts, crews | Business Park |
| 5 | Logistics Tycoon | trucks with trailers, ships, boats | heavy hauls, island runs | Port City, Island Chain |
| 6 | Sky Freight Mogul | helicopters (parcel on a rope), cargo planes, snowmobiles, monster trucks | airdrops, mountain and canyon runs | Skyport, Snowpeak, Canyon |
| Prestige | Go Global | - | after tier 6: sell the company, climb again with permanent perks | all |
| 7 (update) | Space Courier | rockets | launches, low-gravity deliveries | The Moon |

## Places (one Roblox experience, several connected places sharing one save)
Hubtown 2.0 (start), Business Park (inside Hubtown), Port City, Island Chain, Snowpeak, Canyon, Skyport (travel hub:
your own plane flies you between cities). After launch: The Moon.

## Systems
- **Career and company:** depot plots you build and decorate, hired couriers whose vans visibly drive the streets
  in your colours and earn while you're away, buildings you buy and brand, company value leaderboard, crews.
- **Spectacle:** set pieces in every place (mega-ramp, loop, drawbridge, launch pad, ski jump), the Big Delivery
  every 30 min (the whole server hauls one absurd object), live mega-events (meteor strike, city flood, rocket
  launch, a teaser for the Moon update), weather (ice day, storms), auto ragdoll replay for sharing.
- **Together:** Courier Wars (companies fight for districts weekly), city-building projects the server funds that
  change the map, co-op mega parcels, rival races.
- **Identity:** the 14,000-item Dex shown in your depot, outfits, vehicle skins/trails/horns, depot decor, logos.
- **Getting around:** GPS along real roads (free), minimap that expands to a full map, fast travel between your depots.
- **Money (fair):** cosmetics, premium season track, extra courier slots, VIP, time skips. Never pay-to-navigate.

## Release approach
Everything except the Moon is built and in the launch game. What players *see* is scheduled: places open on a
live-event calendar in the first weeks after launch, so the game still gets the "new update" rhythm the Roblox
algorithm rewards. The calendar is config, not new code.

## The 10 development steps (each ends with a verification gate: measured in-game, nothing called done untested)
1. **Design and economy bible.** Every tier, price, reward, unlock and prestige perk as numbers; extend
   `tests/economy.sim.luau` to all tiers and prestige. *Gate:* sim hits the target pacing (tier 2 ~15 min, tier 3 ~1 h,
   tier 4 ~3 h, tier 5 ~8 h, tier 6 ~20 h, first prestige ~40 h). The Moon's numbers come with its update.
2. **Foundations for scale.** Multi-place experience with teleports and one shared save; save format v2 with a tested
   migration for existing players; map split into streamed chunks; a performance budget per place measured on
   phone settings. *Gate:* save survives a round trip between places; every place within budget.
3. **Vehicle framework.** One physics framework for every class: moped, bike, car, van, truck + trailer, boat,
   helicopter with a rope load, plane, snowmobile, monster truck (rocket and low gravity wait for the Moon update). *Gate:* each class prototyped
   in a test place, measured and played.
4. **Navigation and UI v2.** Road graph generated from the map plan, GPS route, minimap and full map, fast travel,
   the menu style (in progress), phone controls for every vehicle class. *Gate:* routes reach every address; phone test.
5. **Hubtown 2.0.** Generator upgrades: highway ring with ramps, bridges, a tunnel, rooftops, alleys, set pieces,
   big landmarks, waterfront, Business Park plots. New Blender kits. *Gate:* `test_plan.py` extended; perf budget.
6. **Career, tiers 1-3.** The moped start, career screen, tier-up ceremonies, the new job types, new vehicles,
   the Big Delivery, rewritten first 5 minutes. *Gate:* fresh-player playtest of the first 30 minutes.
7. **Company layer, tier 4.** Depot plots, building and decor, hiring couriers (visible vans + idle income),
   contracts, crews, the Dex showroom. *Gate:* multiplayer test with real players.
8. **The new places, tiers 5-6.** Port City, Island Chain, Snowpeak, Canyon, Skyport: each a generated place with
   its own kit and job types. The biggest art step. *Gate:* each place playtested and within budget.
9. **Endgame and live layer.** Prestige, Courier Wars, city projects, mega-events, cosmetics,
   passes, products, premium season, analytics funnels, the reveal calendar. *Gate:* full-length economy sim plus
   a long playtest.
10. **Launch.** Balance pass, phone pass on real devices, moderation-safe assets, store page and thumbnails from
    real gameplay, closed beta with friends, fixes, public launch. *Gate:* beta numbers (day-1 return, session length).

## After launch
- **The Moon update:** tier 7 Space Courier, rockets, low-gravity deliveries, a launch pad mega-event.

Linked: [[Improvement List]], [[Launch Checklist]], [[Economy]], [[City Map]]
