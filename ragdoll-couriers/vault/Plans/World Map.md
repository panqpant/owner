---
tags: [plan, world]
status: draft 3 for the owner's sign-off (8 Dec 2026)
---
# World Map (step 8)

![[world_draft.png]]
Draft layout: `vault/World/world_draft.png`, drawn by `art/map/world_draft.py`. Every coastline, river, road, hub
and spot in that file is placed by hand; it is the first version of the world plan the generator will build from.

The owner asked (8 Dec 2026): an extensive map that looks handmade, not "vibecoded"; every vehicle fully usable with
lots of options, so it doesn't get stale; maybe more players if the map is big; 2 or 3 hubs, each with a copy of
the garage.

## The big call: one 6,000 x 6,000 world, every region in it

The [[Master Plan]] had Hubtown 2.0 at 6,000 studs in step 8, with Port City, the islands, Snowpeak, the Canyon and
Skyport built later (steps 16-17). But all 17 vehicles already exist, including boats, the heli, the plane, the
snowmobile and the monster truck. A map without sea, snow, canyon and an airfield leaves a third of them with
nowhere to go. So this plan puts **every region in the step 8 world** at 6,000 x 6,000 studs (9x today's city),
with sea on the west and south.

- Steps 16-17 change from "build those places" to "deepen them": more set pieces, secrets and detail on regions
  that already exist and already work.
- **Size (8 Dec 2026):** draft 2 was 8,000 studs; the owner found it too spread out, so draft 3 is the same
  hand-placed layout at 75% (one plan unit = 0.75 studs in `art/map/world_draft.py`).
- **Drive times** along the draft's roads (`python art/map/world_times.py`; today's speeds at 80% for corners):

| Trip | Road (studs) | Moped | Average | Fast |
|---|---|---|---|---|
| Hubtown Hub to Suburbs | 533 | 14 s | 11 s | 9 s |
| Hubtown Hub to Business Park | 724 | 19 s | 15 s | 12 s |
| Hubtown Hub to Countryside | 979 | 26 s | 20 s | 17 s |
| Hubtown Hub to Harbour Hub | 1,690 | 45 s | 35 s | 29 s |
| Hubtown Hub to Ridge Hub | 2,161 | 57 s | 45 s | 37 s |
| Ridge Hub to Canyon | 1,707 | 45 s | 36 s | 29 s |
| Hubtown Hub to Skyport | 2,583 | 1:08 | 54 s | 44 s |
| Hubtown Hub to Beach | 2,735 | 1:12 | 57 s | 46 s |
| Harbour Hub to Gullhaven | 2,667 | 1:10 | 56 s | 45 s |
| Ridge Hub to Summit | 2,813 | 1:14 | 59 s | 48 s |
| Harbour Hub to Ridge Hub | 3,542 | 1:34 | 1:13 | 60 s |
| Hubtown Hub to Summit | 3,849 | 1:42 | 1:20 | 1:05 |
| Gullhaven to Skyport | 6,260 | 2:46 | 2:10 | 1:45 |

  Hub to hub is about 40 s; the far corners are the rare long hauls and pay more. Most jobs stay inside or next to
  your district (10-30 s), and fast travel between hubs comes in step 9.
- Roblox copes: Smooth Terrain is cheap at this size; buildings and props stream in by chunk (see Performance).

## Three hubs, one garage design

| Hub | Where | Why there | Extra at this hub |
|---|---|---|---|
| **Hubtown Hub** | south edge of Downtown, by the river | centre of the map; every new player starts here | stunt plaza, main job board |
| **Harbour Hub** | Port City, at the river mouth | sea access for boats and hovercraft; the islands | boat slipway, ferry pier |
| **Ridge Hub** | Pinecrest, the mountain town | snow, the canyon, the dam; heli and off-road jobs | helipad, snowmobile shed |

- Each hub has the same **Wobble Works** garage (one model, placed three times), a job board, spawn pads and the
  vehicle spawner. A hub's spawner also launches water craft (Harbour) or puts a heli on the pad (Ridge).
- You spawn at the hub you last used. New players always start at Hubtown. Fast travel between hubs comes with
  the maps in step 9.
- Each hub's job board favours its own region (Harbour: boat and island jobs; Ridge: snow, canyon and heli jobs),
  so picking a hub changes your session.
- Street-level layouts of the three hub towns and the shared plaza: [[Street Plans]].
- **Boat drops (8 Dec 2026):** about 24,500 studs of shoreline, so about 160 drops at one per 150 studs. The lake
  is cut off from the river by the dam, so it needs its own slipway (or a lock); the east half has no water.
- The hubs are 1,700-3,500 studs apart by road, so the server spreads out instead of piling up in one plaza.

## Regions

| Region | Character | Best for | Set pieces and landmarks |
|---|---|---|---|
| Downtown | skyscraper core on the river, slightly skewed grid | everything on wheels, heli roof drops | Parcel Tower, monorail loop, rooftop network, spiral car park, subway |
| Old Town | crooked streets, market squares, steep alleys | mopeds, scooters, bikes | clock tower, stair shortcuts, market |
| Port City | cranes, containers, warehouses on the river mouth | boats, vans, trucks, semis | drawbridge, container stacks, crane lift |
| Business Park | glass offices, the depot plots | vans, step 13 depots | depot plots |
| Suburbs | curving streets and cul-de-sacs | every road vehicle, lots of doorsteps | hedge mazes, gardens to cut through |
| Industrial | yards and loading bays | trucks and semis | factory, rail sidings |
| Countryside | farms, fields, lanes, a farm strip | pickups, monster truck, plane drops | windmills, barns, level crossings |
| Beach and theme park | boardwalk, pier, rides | boats, scooters, stunt bike | rideable rollercoaster track, pier jump |
| Snowpeak | snowfields, ski resort, the summit | snowmobile, heli | observatory, ski jump, cable car, snow trails |
| Pine Forest and dam | forest roads, the lake, the dam | e-bike, stunt bike, boats on the lake | spillway ride, fire tower, campsite |
| The Canyon | desert, a winding canyon, mesas | monster truck, stunt bike, plane | mega-ramp, canyon jumps, desert strip |
| Quarry | pit, conveyor, haul road | trucks, monster truck | giant conveyor |
| Skyport | airport, two runways, cargo sheds | plane, freight | control tower, cargo terminal |
| Gullhaven | fishing village on the north coast | boats, mopeds | harbour wall, lighthouse view |
| Millbrook | hamlet on the lane between the coast and the forest | mopeds, vans, e-bikes | mill and stream, village green |
| Dust Creek | desert stop on the mesa road | pickups, monster truck | diner, motel, ranch, mesas |
| The islands | Gull Isle (causeway), Cinder Island (volcano), Palm Key | boats, hovercraft, plane, heli | volcano rim, island airstrip, lighthouse rock |

## Every vehicle, used fully

Each class gets its own routes, shortcuts and spots, not just the same addresses. The targets are what
`test_plan.py` must count as reachable before the build passes (today's figures in brackets).

| Class | Vehicles | Where it shines | Delivery spots (target) |
|---|---|---|---|
| Light | Moped, Scooter, E-Bike, Cargo Bike, Rocket Scooter | alleys, stairs, Old Town, the beach boardwalk, trails | 1,500+ doorsteps (1,020) |
| Stunt | Stunt Bike | the canyon, rooftops, the stunt plaza, the mega-ramp | the doorsteps, plus 40 stunt-route drops |
| Road | Van, Box Van, Pickup | the ring road, suburbs, countryside | the doorsteps, plus 60 shop fronts |
| Freight | Delivery Truck, Semi | the motorways, port, industrial, quarry, Skyport | 60+ loading bays (about 10) |
| Off-road | Monster Truck | canyon, quarry, farms, dune trail | 80+ off-road drops (none) |
| Snow | Snowmobile | Snowpeak trails, the ski resort, the frozen lake edge | 80+ snow addresses (none) |
| Water | Cargo Boat, Hovercraft | sea, river, lake, the islands; the hovercraft also crosses beaches and fields | 150+ waterside drops (8) |
| Heli | Cargo Heli | rooftops, summits, the volcano, ships, the lighthouse | 250+ rope-drop spots (119) |
| Plane | Cargo Plane | 5 airstrips (Skyport, Gull Isle, mountain, desert, farm) | 5 strips plus 100+ airdrop targets (none) |

Plane jobs fly strip to strip, or drop by parachute onto a target. The heli picks parcels up from rooftops, not
just drops them, so heli jobs work both ways.

## So it doesn't get stale

- **Route choice on every job:** at least two good ways between any two hubs (motorway, city streets, a trail, a
  water shortcut). The generator checks for it; the minimap (step 9) shows them.
- **Jobs that differ by region:** Snowpeak sends you up a mountain on the clock, the Canyon has jumps with fragile
  parcels, the islands mean a boat or a plane, the Port has heavy loads on cranes.
- **Mixed jobs:** a boat to the island, a hand-over at the pier, then a moped to the door. These come with the
  career tiers (step 12), but the map has to allow them, so the pier hand-over points go in now.
- **The world changes:** the drawbridge opens on a timer, roadworks close a street each day, the ferry runs a
  timetable, the dam spills now and then, and weather and night come in step 11.
- **A district of the day:** a rotating bonus region, so the server moves around the map.
- **Things to find:** the 100 gnomes, the secret shortcuts, time trials on every big road, scenic spots and easter
  eggs (in [[Master Plan]] step 8.4), spread over every region, not just Downtown.

## How it looks handmade, not "vibecoded"

The tell of a generated map is sameness: perfect grids, even spacing, noise hills, repeated buildings, roads that
ignore the land. Rules for this build:

1. **The skeleton is drawn by hand.** Coast, rivers, every road and every hub are hand-placed points (this draft is
   the first version), reviewed with the owner before anything is built. The generator never invents a road.
2. **Terrain is sculpted, then detailed.** Mountains, valleys and the canyon are placed by hand; noise only adds
   small detail. Roads cut into the slopes with real banks and retaining walls.
3. **Each district has a reason and a grain.** Downtown is a slightly skewed grid, Old Town is crooked, the Suburbs
   curve, the Port is set out in container rows. Block sizes, setbacks and building heights vary on purpose: no
   two neighbours the same, and taller buildings near junctions and the river.
4. **Hero spots placed by hand:** every landmark, set piece, viewpoint and secret is placed and framed by eye, then
   checked from the chase camera.
5. **A dressing pass on every street** (clutter kit: bins, cables, awnings, puddles and so on) and per-district
   atmosphere, as in the [[Master Plan]] look pass.
6. **Reviewed like a real map:** a top-down render and chase-cam screenshots of every district, which the owner signs
   off district by district.

## Between the districts: no gaps, no hard edges

The old map's worst look was districts that stopped dead at a block corner, with nothing after. Rules for this one:

1. **Edges fade.** Every district thins out over 150-300 studs: Downtown towers, then mid-rise, then terraces,
   then houses with gardens, then farmsteads. Countryside, the port and the canyon fade the same way.
2. **Every road between districts has roadside life:** a farmstead, cottage, petrol station, bus stop, lay-by,
   billboard, barn or viewpoint at least every 150-300 studs, so a drive is never empty for long.
3. **Open land is something:** woods and copses with clearings, hedgerows, fields, streams, hills and rock
   outcrops, never flat bare grass. Trees cluster; they are not sprinkled evenly.
4. **Every big gap gets a reason to go there:** a hamlet (Millbrook, Dust Creek), a viewpoint, a secret, a
   trail. Drawn on draft 3; the street plans add more.
5. **The terrain carries the blend:** grass to sand at the coast, grass to scrub to desert towards the canyon,
   forest to rock to snow up the mountain, all graded, never a hard colour line.
6. **The checker enforces it:** `test_plan.py` flags any stretch of road over 300 studs with nothing beside it,
   and any district edge that ends in a straight line.

## Player count

Today the place is set to 50. **Recommendation: 30 at launch.**
- A bigger map doesn't need a bigger server: 30 players across three hubs still meet often, and the co-op goal
  and convoys fill faster than in a sparse 50-player server.
- Every player has a physics vehicle and a ragdoll on the server; 50 of those plus traffic is the main server-load
  risk. 30 leaves headroom.
- After launch, watch server heartbeat in live servers. If it holds steady at 30, try 40.

## Performance

- StreamingEnabled with the map in chunks of about 512 studs; distant regions show as low-detail stand-ins
  (Model LevelOfDetail), so landmarks are seen from far away.
- Traffic and pedestrians only exist near the player (as now), and per district.
- Phones: the same budgets as `art/BUDGET.md`, checked per district on phone settings.

## Build order (each part has a gate)

Order set by the owner (8 Dec 2026): plan every town's streets, greybox, art, and the owner's drive test **last**.

1. **Street plans** for every town ([[Street Plans]]): every street, plaza and landmark placed by hand.
2. **Greybox (about the first third of the work):** terrain, water, every road, every hub and every building as
   plain blocks, generated from the plans. *Gate:* `test_plan.py` passes on the whole world (connected roads, spot
   targets met, no overlaps, flat at roads), and Claude drives it with every vehicle class in Studio.
3. **Districts:** Blender kits and dressing, district by district, Downtown and the hubs first. *Gate:* screenshots
   of each district at the Style Bible bar.
4. **Set pieces**, then **secrets** (Master Plan 8.3 and 8.4).
5. **The owner's drive test:** the owner rides the finished map with every vehicle and signs off the layout and the
   feel. Layout changes after this cost art, so the greybox checks in step 2 must be thorough.

## Questions for the owner

- The 6,000 x 6,000 size with every region in step 8 (instead of building Port City, Snowpeak and so on later)?
- The three hubs where they are on the draft?
- 30 players at launch?

Linked: [[Master Plan]], [[Tuning Garage]], [[City Map]], [[Style Bible]]
