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

## Places (one big world: no loading between cities)
Hubtown 2.0 (start), Business Park (inside Hubtown), Port City, Island Chain, Snowpeak, Canyon, Skyport (travel hub:
your own plane flies you between cities). All of them are built into **one Roblox place**, far apart, and streamed in
as you travel: you drive or fly there and see the next city on the horizon, with no teleport and no loading screen
(the owner's call, 7 Dec 2026). The cost: one server holds everyone (20-24 players spread over every city), and the
streamed world must stay within the phone budget. After launch: The Moon, which may be its own place (a rocket launch
can hide the teleport).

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
- **Tuning garage (step 7):** deep drive-in garage with a cinematic camera and live previews: body kits, paint
  and liveries, wheels, lights, horns, plates and performance tiers for every vehicle.
  **After launch:** the build-from-parts workshop (wheels, boosters, cranes, cargo pods, balloons), as a big update.
- **Stunt park:** build ramps and loops on your own depot plot and dare friends to run them.
- **Living city:** district demand changes through the day; day/night cycle; NPC citizens place the orders.
- **Badges, photo mode and replays:** Roblox badges for big moments; a photo mode; auto-replays of your best crashes.
- **Money (fair):** cosmetics, premium season track, extra courier slots, VIP, time skips. Never pay-to-navigate.

## The world: Hubtown 2.0 (the launch map, about 8x today's city)
Today's city becomes the downtown of a whole region: about 6,000 x 6,000 studs (today: 2,000 x 2,000), streamed in
around the player so phones cope. Mountains are built with Roblox Smooth Terrain from a generated heightmap (cheap
at huge sizes); buildings, roads and props keep coming from our Blender kits and the plan generator.

**Downtown** (today's city, rebuilt bigger)
- Skyscraper core with a rooftop network you can ride across, a spiral car park, rooftop helipads.
- An elevated monorail line you can ride along the top of, and subway tunnels underneath the streets.
- A spaghetti-junction highway interchange, the highway ring, on- and off-ramps.
- A river through the middle with bridges and a drawbridge that opens under you.

**The mountains** (the big one)
- A real mountain range behind the city: a switchback road to the summit, hairpins with no barriers.
- A dam with a spillway you can ride down, waterfalls with caves behind them.
- An abandoned mine with rail-cart tracks running through the mountain.
- A cable car to a summit observatory (deliveries to the top), cliff jumps, a ridge road above the clouds.
- Forest trails, a lake, a campsite, a fire lookout tower.

**Around the city**
- Beach and boardwalk with a pier and a theme park (a rollercoaster track you can ride a vehicle along).
- Countryside: farms, windmills, long country roads, a quarry with a giant conveyor, a train line with crossings.
- Industrial zone with a factory, the stadium (a city-building project players unlock), the Business Park.
- The airfield at the edge: the link to Skyport and the other places.

**Built for replaying**
- Exploration: the map starts fogged; discovering districts and spots fills it in (with badges).
- 100 hidden gnomes across the world (find them all for a badge and a cosmetic).
- Secret shortcuts that open once found, time trials on every big road, photo-mode scenic spots.
- **Easter eggs:** a crashed UFO in the forest, a secret lab under the dam, a giant parcel statue, a golden moped
  hidden somewhere absurd, a locked door at the summit observatory that opens in the Moon update.
- Big landmarks in every area, so you find your way by sight as well as by GPS.

**The other places get the same treatment:** each is big, has its own set pieces, hidden gnomes and easter eggs:
Port City, Island Chain (with a volcano island), Snowpeak, Canyon, Skyport.

## Release approach
Everything except the Moon is built and in the launch game. What players *see* is scheduled: places open on a
live-event calendar in the first weeks after launch, so the game still gets the "new update" rhythm the Roblox
algorithm rewards. The calendar is config, not new code.

## Standard for every step (definition of done)
Nothing is "done" until all of these are true:
- **Tested in the running game:** fits and positions measured in a Play test; visuals checked from the player's camera
  on a phone-sized screen and a PC screen; the Output window free of errors.
- **Automated checks pass:** compile check, every unit test, the economy sim, `rojo build`, the map tests.
- **New logic has a test** that fails when it breaks (money, saving, unlocks, anything a player can exploit).
- **Within budget:** the place's part, memory and frame-time budget on phone settings.
- **Looks approved:** anything new to look at (models, maps, UI) gets renders or a flythrough the owner signs off.
- **Recorded:** the vault note for the system is written or updated; committed and pushed.
- The economy sim is re-run whenever a step adds or changes a reward or a price.

## The 20 development steps
**Lock in what we have**
1. **Bank the current game** ([[Keep Merge Cut]]). Finish and verify the in-progress work (menu restyle, loading screen, new icon ids);
   make the route line free and retire the Auto-Route pass. Decide for every current system whether it is kept,
   merged or cut: today's 5 vehicles become the tier 1-3 line-up with the moped added in front; the Shelf becomes
   the depot showroom; golden parcels stay as the money hunt and the 100 gnomes are the collector's hunt; playtime
   gifts, chains and server events fold into the live layer. *Gate:* a written keep/merge/cut list the owner approves.

**Design it on paper**
2. **Design bible** ([[Design Bible]], gate passed 7 Dec 2026). Every tier, vehicle, job type, price, reward, unlock and prestige perk as numbers and short specs;
   extend `tests/economy.sim.luau` to every tier and prestige. *Gate:* sim hits the pacing targets (tier 2 ~15 min,
   tier 3 ~1 h, tier 4 ~3 h, tier 5 ~8 h, tier 6 ~20 h, first prestige ~40 h). Re-run at every later step.
3. **Style bible** ([[Style Bible]], signed off 7 Dec 2026). The extreme look (models, colours, UI, effects) and sound (engines, music per place), with reference
   renders of a few hero models and one district at the quality bar. *Gate:* owner signs off the look before
   anything is mass-produced.

**Build the foundations**
4. **Foundations** (done 7 Dec 2026: gate passed in the live game, coins carried across two leave-and-rejoins; see [[Saving]], [[Anti-cheat]], [[Test Panel]]). One big world (one place); save format v2 with a tested migration
   so existing players keep their progress; save-size caps (Roblox's per-save limit) for decor and builds; Roblox
   text filtering for every player-typed name (company, depot signs); an anti-cheat that knows every vehicle class's
   top speed; the performance-budget tools and phone-settings checks. *Gate:* a save round trip in the live game
   (join, play, leave, rejoin); migration tested on real old saves (the owner's v1 save migrated in Studio, 7 Dec 2026).

**Build the vehicles**
5. **Ground vehicles** (nearly done, 7 Dec 2026: all eight are built, imported, rider-fitted and ridden in Play: Moped, Stunt BMX, Box Van, Pickup, Delivery Truck, Semi with trailer, Snowmobile with sled and Monster Truck. Each has the owner's recorded engine in [[Audio]]; see [[Riding]] for the measurements. Big avatars fit (measured); Rthro-style tall bodies not tested). One physics framework for the moped, bikes, cars, vans, trucks with swaying trailers, monster
   trucks and snowmobiles, each with its own recorded engine sound. *Gate:* each one measured and played; the
   rider fits every vehicle (heads, arms, big avatars).
6. **Water and air vehicles** (physics done 7 Dec 2026: Cargo Boat, Hovercraft, Cargo Helicopter and Cargo Plane
   built, imported and ridden in Play, published as version 28; big avatars fit, version 30; see [[Riding]]. Rooftop drops for the helicopter
   and airdrops for the plane were played and delivered on 8 Dec 2026, version 31. Engine sounds picked by the owner
   and in, 8 Dec 2026, version 32 (see [[Audio]]). Still open: a runway, which comes with the airfield in step 8; the seaplane was dropped on 8 Dec 2026, owner: redundant next to the boat and plane). Boats, helicopters carrying a parcel on a rope, cargo planes. *Gate:* same.
7. **The tuning garage** (owner's decisions, 8 Dec 2026: the build-from-parts workshop is cut from launch and
   becomes a post-launch big update; the garage itself goes deep, "full Los Santos level" of customisation).
   Drive into a garage at the Hub: the door comes down, the camera goes cinematic and cuts to each part as you browse,
   live preview on your own vehicle, buy, and drive out through the opening door. Every vehicle gets the full menu
   (all 17: road, water and air):
   - **Body kit, per vehicle:** front, rear, sides, roof or rack, exhaust, mirrors or fairings; 3-5 options a slot.
     About 17 vehicles x 6 slots x 4 = ~400 Blender parts, so this is the big art job of the step.
   - **Paint:** primary, secondary and trim colours, each with a finish (gloss, matte, metallic, pearl, chrome,
     chameleon), plus liveries and decals (courier-company wraps, stripes, flames, our own logos).
   - **Wheels:** rim styles by family (street, off-road, retro, cartoon), rim colour, tyre type, coloured tyre smoke.
     Boats get hull colours and wake colours; aircraft get tail art and contrail colours.
   - **Lights:** headlight tint, underglow, light patterns.
   - **Extras:** horns (funny sound set), window tint, custom plate text (filtered with TextService), parcel box
     skins, trails, a dashboard bobblehead.
   - **Performance:** engine, brakes, suspension, grip and parcel padding as tiered upgrades that merge with the
     current upgrade system and its caps; armour becomes parcel protection.
   Our own garage (Blender), menus (`Ui` kit), camera shots and comedy (ragdoll mechanics, a cartoon paint splat).
   The owner asked to copy GTA V's Los Santos Customs; Claude declined to recreate its look, names or layout, and
   this original version matches its depth and flow. *Gate:* every part fits its vehicle without clipping the
   rider or the parcel box; looks never change physics; performance tiers stay inside the caps and the sims still
   pass; the loadout saves and replicates to other players cheaply; it works with touch; the owner signs off the
   cutscene feel. Design note: [[Tuning Garage]].

**Build the world (one step: the whole Hubtown 2.0 region)**
8. **The world.** Everything in "The world" section above, as one piece of work built in this order:
   **How it keeps players (21 Dec 2026): [[Retention Plan]]**, with its two measured targets (boring road under 3%,
   empty land under 8%).
   **Layout draft 3 (8 Dec 2026): [[World Map]]**, which puts every region in this step at 6,000 studs.
   1. **Generator v2:** the 6,000-stud region layout, Smooth Terrain mountains from a heightmap, rivers and the lake,
      the road network on terrain (switchbacks, highway ring and interchange, bridges, tunnels, alleys, trails), and
      the map split into streamed chunks.
   2. **Kits and districts:** new Blender kits at the style-bible bar; Downtown rebuilt (skyscrapers, rooftops,
      monorail, subway, spiral car park), the mountains (dam, mine, cable car, observatory, waterfalls, caves), beach
      and theme park, countryside, industrial zone, Business Park plots, the airfield.
   3. **Set pieces:** mega-ramp, loop, drawbridge, launch pads, spillway, ski jump.
   4. **Secrets:** 100 gnomes, golden-parcel spots, secret shortcuts, time-trial roads, scenic spots, the easter eggs,
      big landmarks.

   **Owner's requirement (8 Dec 2026):** the map must be amazing for every vehicle type, with loads of possible
   delivery spots for each. Today boats have only 8 quay docks, the plane has no runway and airdrops only onto
   street addresses, and the helicopter's rooftop drops reach 119 roofs, mostly Downtown. So plan each class on its own:
   - a long coastline, the lake and rivers, with waterside drops everywhere for boats;
   - the airfield, plus airdrop targets across the map, for planes;
   - rooftops and summits for helicopter rope drops;
   - land-and-water shortcuts for the hovercraft.

   **Look pass for every district** (from a dev tip the owner sent, 8 Dec 2026: references, density, atmosphere):
   - **References first:** a reference board (real streets, docks, mountain roads) for each district before modelling.
   - **Density:** a clutter kit and a dressing pass so no street is bare: bins, crates, planters, bollards, cones,
     overhead cables, awnings, puddles, parked bikes, posters. Checked from the chase cam at riding speed.
   - **Atmosphere:** today there is one global set (Atmosphere, ColorCorrection, Bloom, SunRays in
     `default.project.json`). Make it per district: haze and fog colour matched to each district's sky, blended as
     you ride between them; day/night (step 11) moves them together.
   - **Ambient particles, natural not confetti:** drifting leaves in the Suburbs, sea spray and gulls at the Docks,
     steam from Downtown vents, dust on the mountain road, pollen and petals in the Hub. Slow, sparse, light, and
     halved by phone quality mode.
   *Gate:* `test_plan.py` extended to the whole region (every road connected, every address and secret reachable,
   plenty of reachable delivery spots for every vehicle class,
   no overlaps, flat where roads are); every area driven end to end with every vehicle class; within budget on phone
   settings; a full flythrough the owner signs off; the secrets list in the vault.
9. **Navigation and maps.** The road graph generated from the new map, GPS along roads, the minimap, the full map
   with fog and discovery, fast travel. *Gate:* a route reaches every address and secret; tested on a phone screen.
10. **UI v2 and phone controls.** Every screen in the new style, held to the bar of the garage menu
    (owner, 8 Dec 2026; the checklist is under UI in [[Style Bible]]), the career and company screens, touch controls for
    every vehicle class. *Gate:* every screen checked on phone and PC sizes.
11. **Spectacle systems.** Weather, day/night, the Big Delivery, mega-events, replays and photo mode.
    *Gate:* each one run in a live server with several players and filmed.

**Build the career and company**
12. **Career tiers 1-3.** The moped start, tier-up ceremonies, the new job types, a new first 5 minutes.
    *Gate:* a fresh-player test of the first 30 minutes (someone who hasn't played it).
13. **Business Park and depots.** Plots, building, decor, the Dex showroom, the stunt park, visiting.
    *Gate:* 20 full plots in one server within budget.
14. **Company sim.** Hired couriers (visible vans plus income while away), contracts, buildings you buy and brand,
    company value board. *Gate:* idle income matches the design bible; a full server with every player's fleet out
    stays within the server budget.
15. **Together.** Crews, co-op mega parcels, rival races, Courier Wars, city-building projects.
    *Gate:* tested with real players in a live server.

**Build the other places**
16. **Port City and Island Chain** (tier 5): trucks, ships, boats; their own regions of the one world, kits, set pieces and secrets made
    with the step-8 generator and the same gate.
17. **Snowpeak, Canyon and Skyport** (tier 6): helicopters, planes, snowmobiles, monster trucks, flying between
    cities across the one world. *Gate:* same as step 8, per place.

**Finish and launch**
18. **Live layer and prestige.** The living city, daily/weekly/season, badges, prestige, the reveal calendar.
    *Gate:* the full-length economy sim plus a long playtest through to a prestige (with the test panel to skip time).
19. **Shop, analytics and safety.** Cosmetics, passes, products, premium season (set up on the Creator Dashboard with
    the owner), funnel analytics, moderation-safe art and text. *Gate:* every purchase tested end to end.
20. **Beta and launch.** Balance pass, real phones, store page and thumbnails from real gameplay, closed beta with
    friends, fixes, public launch, then start the Moon update. *Gate:* beta numbers (day-1 return, session length).

## What the owner provides
- Sign-offs: the keep/merge/cut list (step 1), the style bible (3), the world flythrough (8), and each new place.
- Testers: a few friends for multiplayer gates (steps 11, 14, 15) and the closed beta (20).
- Creator Dashboard work only the owner can do: passes, products, prices, places, store page.

## Known risks
- **Size:** this is many months of work; the art for the world and five places is the biggest part.
- **Phones:** a big world must stay smooth on phones; every map step has a budget gate for this reason.
- **One-player tests miss problems:** multiplayer gates need real testers, not just Studio.

## After launch
- **The Moon update:** tier 7 Space Courier, rockets, low-gravity deliveries, a launch pad mega-event.

Linked: [[Improvement List]], [[Launch Checklist]], [[Economy]], [[City Map]]
