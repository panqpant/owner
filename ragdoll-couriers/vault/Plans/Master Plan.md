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
- **Story:** a rival company, SpeedyBox, and its smug boss try to run you out of town; each tier has a short
  mission chain that ends in a showdown delivery. Gives every tier a goal, not just a number.
- **Vehicle workshop:** build wild delivery machines from parts (wheels, boosters, cranes, cargo pods, balloons),
  plus skins, trails and horns. The most clipped thing players will make.
- **Mascots:** collectible ride-along companions (a cat in the basket, a parrot on the mirror) with small perks.
- **Destructible streets:** mailboxes, fences, fruit stands and hydrants burst apart when you hit them. Chaos you can see.
- **Delivery Grand Prix:** a weekly ranked race series with trophies and cosmetics.
- **Stunt park:** build ramps and loops on your own depot plot and dare friends to run them.
- **Living city:** district demand changes through the day; day/night cycle; NPC citizens place the orders.
- **Badges, photo mode and replays:** Roblox badges for big moments; a photo mode; auto-replays of your best crashes.
- **Money (fair):** cosmetics, premium season track, extra courier slots, VIP, time skips. Never pay-to-navigate.

## Release approach
Everything except the Moon is built and in the launch game. What players *see* is scheduled: places open on a
live-event calendar in the first weeks after launch, so the game still gets the "new update" rhythm the Roblox
algorithm rewards. The calendar is config, not new code.

## The 20 development steps (each ends with a verification gate: measured in-game, nothing called done untested)
**Plan the game**
1. **Economy bible.** Every tier, price, reward, unlock and prestige perk as numbers; extend `tests/economy.sim.luau`
   to all tiers and prestige. *Gate:* sim hits the pacing targets (tier 2 ~15 min, tier 3 ~1 h, tier 4 ~3 h,
   tier 5 ~8 h, tier 6 ~20 h, first prestige ~40 h).
2. **Story and style bible.** Characters (the SpeedyBox rival), each tier's mission chain, the extreme art and sound
   direction, briefs for every place. *Gate:* owner signs it off.

**Build the foundations**
3. **Multi-place experience.** Teleports between places, one shared save, save format v2 with a tested migration
   for existing players. *Gate:* a save survives round trips between every place.
4. **Performance and streaming.** The map in streamed chunks, a budget per place, automated checks on phone
   settings. *Gate:* every place within budget.
5. **Ground vehicles.** One framework: moped, bikes, cars, vans, trucks with trailers, monster trucks,
   snowmobiles. *Gate:* each prototyped, measured and played.
6. **Water and air vehicles.** Boats, seaplanes, helicopters with a parcel on a rope, cargo planes. *Gate:* same.
7. **Vehicle workshop and identity.** Build-from-parts, upgrades, skins, trails, horns, mascots. *Gate:* builds
   survive saving, can't break physics, can't be exploited.
8. **Navigation.** Road graph from the map plan, GPS along roads, minimap and full map, fast travel.
   *Gate:* a route reaches every address in every place.
9. **UI v2 and phone controls.** Every screen in the new style, the career and company screens, touch controls
   for every vehicle class. *Gate:* tested on phone-sized screens.

**Build Hubtown 2.0 and the career**
10. **Hubtown 2.0 map.** Generator upgrades and new Blender kits: highway ring, bridges, a tunnel, rooftops, alleys,
    landmarks, waterfront, destructible props. *Gate:* `test_plan.py` extended; within budget.
11. **Spectacle.** Mega-ramps, a loop, a drawbridge, launch pads, weather, day/night, replays and photo mode.
    *Gate:* each set piece run and filmed.
12. **Career tiers 1-3.** The moped start, story missions, tier-up ceremonies, new job types, a new first 5 minutes.
    *Gate:* fresh-player test of the first 30 minutes.

**Build the company**
13. **Business Park and depot plots.** Building, decor, Dex showroom, stunt park, visiting friends. *Gate:* 20 plots
    in one server, within budget.
14. **Company sim.** Hired couriers (visible vans plus idle income), contracts, buildings you buy and brand, company
    value board. *Gate:* idle income matches the economy bible.
15. **Together.** Crews, co-op mega parcels, races and the Grand Prix, Courier Wars, city-building projects.
    *Gate:* multiplayer test with real players.

**Build the new places**
16. **Port City and Island Chain** (tier 5): trucks, ships, boats, their kits and jobs. *Gate:* playtested, within budget.
17. **Snowpeak, Canyon and Skyport** (tier 6): helicopters, planes, snowmobiles, monster trucks, flying between
    cities. *Gate:* same.

**Live game and launch**
18. **Live layer.** The Big Delivery, mega-events, the reveal calendar, living-city demand, daily/weekly/season,
    badges, prestige. *Gate:* full-length economy sim plus a long playtest.
19. **Shop and analytics.** Cosmetics, passes, products, premium season (set up on the Creator Dashboard with the
    owner), funnel analytics, moderation-safe assets. *Gate:* every purchase tested end to end.
20. **Launch.** Balance pass, real phones, store page and thumbnails from real gameplay, closed beta with friends,
    fixes, public launch, then start the Moon update. *Gate:* beta numbers (day-1 return, session length).

## After launch
- **The Moon update:** tier 7 Space Courier, rockets, low-gravity deliveries, a launch pad mega-event.

Linked: [[Improvement List]], [[Launch Checklist]], [[Economy]], [[City Map]]
