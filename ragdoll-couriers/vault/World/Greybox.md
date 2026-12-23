# World greybox (step 8, build order item 2)

The 6,000 x 6,000 world from the street plans, as plain parts and voxel terrain, for checking layout before art.

- `art/map/world_export.py` reads `world_draft.py` (terrain fields) and `street_plan.py` (all 12 sheets) and writes
  `src/map/World/` (Plan + Terrain1-6, generated: don't hand-edit) and `art/map/world_report.json`.
- `src/map/WorldBuilder.luau` builds it. **Only inside a Play test** (server view, command bar), so it never saves
  into the live place: `require(game.ServerStorage.Map.WorldBuilder).build()`. Centre x 10000, clear of the old
  city. About 8 s, 7,285 parts.
- Road heights: the whole network is solved together. Grade 16% max, every point lying on another road is held
  level with it, crossings are either level or 22+ studs apart (headroom). The export prints anything that breaks this.
- Terrain is cleared 64 studs over every road, plaza and door pad (4-stud voxels otherwise poke through).
- World edge: the World folder carries `Centre` and `Edge` attributes; `Courier.client` uses whichever centre
  (old city or world) is nearer.

## Found in Studio and fixed
- Roads, plazas and door pads buried under voxel terrain.
- Flat discs at bends stood 2.5 studs proud on slopes: nothing could climb. Bends are now flat triangles on the
  outside of the curve only.
- Crossings 8-22 studs apart hung a slab across the road below (a Semi hit one).

## Open
- The Semi stalls on a 15% climb from rest: its trailer is a separate assembly that the uphill assist didn't
  cover. A fix is in `Courier.client` (assist on Trailer and Axle_ parts) but **not tested yet**: vehicles get
  tested after the map is done (owner's call).
- Deep cuttings (switchbacks 56 studs) have vertical walls: shape them in the art pass.
- Owner: the roads still look sunk in places. Leave the greybox roads; the road art pass rebuilds them properly
  (real road meshes with kerbs and verges blended into the terrain, not slabs on voxels).

## Road art (first pass, 8 Dec)
- `art/map/world_roads.py` (Blender: `blender -b -P art/map/world_roads.py`) meshes every road: asphalt / cobble /
  dirt / concrete, markings by kind, kerbed pavements in towns, shoulders (+ barriers on motorways), verges that
  slope into the ground, bridge decks and pillars. 243 meshes in 500-stud chunks, about 1.03M triangles.
- Imported once with File > Import 3D (Anchored ticked), moved to `ServerStorage.WorldRoads`. WorldBuilder places
  each by `World/RoadMeshes.luau`, copies the palette SurfaceAppearance from CityAssets, and hides the slabs
  (they stay as collision). Re-run the script and re-import after any road change.
- Terrain is cleared from 4 studs under every road: at 2, voxels poked through the meshes.
- Cuttings and embankments (8 Dec): the exporter shapes the ground to every road: level 1 stud under it to 10
  studs past the edge, then banks at 0.6 rise per stud. Steep faces (> 0.55) show rock, not snow or grass, and
  streams on slopes over 15% are dry rocky gullies (voxel water stood up as walls there). About 45% of the
  river cells are mountain torrents and dry now; lowland rivers keep their water.
- Grass blades grew through roads and pavements from the voxels just under them: WorldBuilder now lays a 4-stud
  band of Ground (no decoration) under every road, as wide as the air clear.

## Building art: Downtown (8 Dec)
- `art/map/world_buildings.py` (`blender -b -P art/map/world_buildings.py -- downtown [--preview]`) builds each
  plan building to its footprint, front on the door side: glass towers (lobby, setback, canopy, roof plant, a mast
  only over 320 studs) for 7+ floors, else framed-window blocks with shopfronts, awnings, signs and roof tanks.
  170 buildings, 22 meshes, about 217k triangles. Previews `art/previews/world_downtown_a/_b.png`.
- Imported to `ServerStorage.WorldDowntown`; WorldBuilder places it from `World/DowntownMeshes.luau` and hides that
  district's greybox blocks (kept as collision). Add the other districts to the `{ "downtown" }` list in
  WorldBuilder as their art lands (pack `World<District>`, module `<District>Meshes`).
- Next: the other districts' buildings, then hubs and set pieces.

## Downtown polish (8 Dec, owner: "perfect Downtown first, then take what you learned to the rest")
- **Street life** `art/map/world_streets.py <sheets>` writes `src/shared/WorldStreets.luau`:
  - props from the approved city kit (lamps, trees, traffic lights at every junction mouth, bus stops, benches,
    bins, hydrants, postboxes, flower beds, park planting), placed by WorldBuilder from `CityAssets`;
  - traffic loops on the junction graph, in the right-hand lane, corners smoothed (Traffic.client adds them when
    the World appears);
  - pavement walks (Pedestrians.client);
  - a paving mask: Pavement terrain near buildings and roads, park grass in the open lots.
- **Roads:** zebra crossings at every town junction mouth (layer d). Quay roads get a stone deck out to the
  riverbed, a railing and a wall down below the water (layer e).
- **Buildings:** towers in three façade styles (curtain, ribbon, piers) on shop podiums, crowns (helipad, stepped,
  plant deck), lit bands, varied glass (dark, silver, blue, rare gold). Blocks with plinths, cornices, balconies,
  AC units, shopfronts and stair huts.
- **Set pieces** `art/map/world_landmarks.py -- downtown` writes `World/DowntownLandmarks.luau` (mesh centres,
  collision boxes, the plan landmarks it replaces). Imported as `ServerStorage.WorldDowntownLandmarks`:
  - Parcel Tower, 500 studs: the tallest in the skyline, a taped parcel on top with a helipad on the lid;
  - the spiral car park: 3 turns at about 8%, drivable, with a roof deck;
  - the monorail loop: 2,362 studs along avenue centrelines, 30 up, a ridable beam, 3 stations;
  - 3 subway entrances.
- Debug labels are gone (landmarks unlabelled, hub labels no longer show through walls).

## Lessons for the other districts
- Read the kit (`art/assets/world.py`, `Street_*` in Layout.luau) before modelling props: Downtown needed no new
  prop models at all.
- Put generated geometry that needs collision in a `boxes` list (centre, size, facing). Visual meshes stay
  CanCollide false.
- Check every Blender export for meshes over the triangle limit. Give new detail its own layer, not the surface layer.
- A plan landmark belongs to the sheet of its nearest building, not to a bounding box (the Clock tower got pulled
  into Downtown).

## Open (Downtown)
- **River banks:** where no quay road runs along the river, the bank is still a muddy slope.
- **Hubtown Hub / Wobble Works:** still greybox (the hub design is its own task).
- **Monorail train:** none yet (Traffic.client could run one along the beam).
- **Subway tunnels:** none yet (the entrances are decorative).

## Road joins: in progress (12 Dec 2026)
- **Done:** quays are asphalt with a centre line; river verges are sand, not brown; the Ground band under roads is
  gone (grass blades are off); the air cleared over roads is r.w + 22 wide, so voxels no longer poke through the verges;
  terrain is in cartoon colours (Rock darker, Pavement concrete, Ground sand).
- **Owner's complaint:** roads at junctions overlap and look jagged. The cause is in `art/map/world_roads.py`
  `build()`: a lower road is tucked 0.08 under a greater one and cut per 4-stud sample (`deep`/`keep`), so the
  joins are visible overlaps with sawtooth ends.
- **Next:** replace that with real junctions.
  1. Cut every sample whose centre is within another road's surface + 1 at the same level (|dy| < 3, so overpasses
     stay).
  2. Leave runs longer than 25 samples to the old tuck, for long parallel overlaps.
  3. Group the cut runs (run A was cut by road B and B by A, centres within hwA + hwB + 10).
  4. Fill each group with one surface: the convex hull of the edge points (±hw) of every cut sample plus the kept
     sample on each side, with per-vertex heights.
  5. Add `Mesh.cap(points, colour, thickness)` to `art/lib.py`, like `prism` but in 3D.
  6. Then re-export, re-import, and check the junctions from the player's view.

## Junctions, 12 Dec 2026 (state at wrap-up)
- **Built:** junctions are shapely unions of arm strips and curved fillets (`junctions()` in `world_roads.py`), each road's
  share emitted greatest-rank first, heights exact at seams; lesser roads tucked 0.15 under greater ones.
- **Owner found in Studio (export of the morning):** no pavement where junction corners meet the river, quays with no
  pavement, centre lines turning into triangles on sloping bends, crossings running into kerbs.
- **Fixed in code, NOT yet exported or seen in Studio:**
  - every junction gets a kerb + pavement ring round its whole edge (`shape.buffer`), minus the road surfaces;
  - quays have town pavements, with the stone deck starting past them;
  - `band()` judges "same level" locally (it laid pavement over a ramp above a quay junction);
  - markings and zebra stripes are lifted by however far the twisted asphalt quad folds above them.
- **Checker:** `tools/roadcheck/ocheck.py` (run with Blender: `blender -b -P tools/roadcheck/ocheck.py` from
  `art/map`; `VIEWS="x,z;..."` writes top-down plots). It now reports bare junction edges and buried markings too.
  Last run: holes 0, pavement on road 0, notches 0, buried markings 110 (12 places, was 231), bare junction edges 661
  (44 places, unchanged: Old Town (9465,-458) and the Snowpeak switchbacks (11071,-1889) are the worst; cause not
  found yet), flicker 29, steps 31.
- **Haiku tour:** 84 of 177 junctions screenshot in Studio before it was stopped: 42 OK, 22 defects, 20 unclear. List in
  [[Junction Tour 2026-12-12]]. Most defects are the bare-edge kind above; one (9713,66) is a kit prop with a traffic
  light standing in a junction.
- **Next:** find the bare-edge cause, get every check to 0, export, import, re-run the Haiku tour on all 177.

## Roads, 13 Dec 2026
- **Full check:** holes 0, pavement on road 0, notches 0, bare junction edges 0, buried markings 0; steps 9 (was 33)
  after tighter grading between nearby roads (`STEP + 0.005 * d` in `world_export.py`); flicker 8, folds 619.
- **Owner found in Studio:** props, a railing and pedestrians on the road; traffic floating or sinking on slopes.
  - **Traffic:** `Traffic.client` raycasts onto the road meshes at both axles and pitches the car to match. The meshes now
    live in `World.Roads.Art` with CanQuery on, so the rays ignore the invisible collision slabs.
  - **Props and walks:** `world_streets.py` rejects spots on any junction surface (`junctions()[4]`, the `under_junction`
    test), not just other roads. Result: 96 lamps, 68 trees, 6 flowerbeds and 18 walks fewer; 0 of 947 props left on a
    road or junction.
  - **Quay walls and railings:** these stop where another road or a junction meets the quay (`wall_ok` in
    `world_roads.py`); before, they ran straight across the joining road.
- **Studio raycast checks:** road meshes need CanQuery on (they have it now) or rays hit the collision slabs. Pavement
  sits 0.4 above the asphalt, so a "step" scan must ignore jumps of about 0.4.
- **Junction tour (181 screenshots), then fixes:**
  - **Subway entrances:** each one moves to the nearest spot clear of roads, junctions and buildings (`clear_spot` in
    `world_landmarks.py`).
  - **Monorail:** it now stands on pavement pillars either side of the road, joined by a crossbeam. 36 pillars, 0 on a
    road or junction.
  - **Junction terrain:** junctions clear terrain from 4 studs below, the same as roads. A full 4-stud voxel renders
    about 2 studs above its cell, so grass came over the junction edges. Now 0 of 6,680 asphalt samples are under grass.
  - **Plazas, parks and yards:** these are cut clear of every road plus 5.5 studs of pavement (`clear_of_roads` in
    `world_export.py`). 25 of 26 overlapped; Ridge Hub's ran 15 studs onto High Street. A cut one is sent as triangles,
    because WorldBuilder fans each polygon.
  - **Markings:** dash scraps under 3 samples are dropped. Clear stretches under 6 samples that have a junction on both
    sides get no markings.
  - **Bridge railings:** these stop where another road runs alongside (North Quay beside the Market Avenue bridge).
  - **Still open, ledges:** about 125 junctions have 0.3-0.55 stud ledges where roads overlap (TUCK 0.25 + grading
    0.3), and about 15 reach 0.6-1.15. The `ocheck` step test only counts more than 1.0, so it missed them. Use the
    Studio `_a`/`_f` raycast scan instead.
  - **Correction:** that scan was wrong. The road meshes had the Default CollisionFidelity, whose hulls fill a
    pavement ring's hole, so rays hit 0.5 over the junction inside it. Even PreciseConvexDecomposition leaves a few
    4x4 patches where rays fall through to the slab's underside (1.0 lower). The road looks smooth by eye in both
    cases. WorldBuilder now sets precise fidelity on the copies (command bar only, it errors in Play); also set it on
    `ServerStorage.WorldRoads` after each import, and give Studio a few minutes to compute it before Play.
  - **Raycasts on road meshes are approximate.** Traffic raycasts onto them, so a car can dip 1 stud on such a patch.
- **TODO when the real landmark buildings go in:** these greybox stand-ins (lilac blocks, from `plan.landmarks`) were
  placed before the roads were re-curved and stand on a road or its pavement. Place each real building clear of the
  road and check it from the street:
  - Wobble Works (no clear spot within 160 studs)
  - three Cranes at the docks (about 9085,601 / 9166,583 / 9253,558)
  - Harbour helipad, Helipad, HQ helipad
  - Snowmobile shed, Pinecrest station, Sawmill
  - Chapel, Clock tower, Market hall, Church, School
  - Corner shop, Chimney, Recycling plant, Watermill
  - Pub, Fish shed, Diner, Water tower, Observatory, Cable car

  Meant to be on the road, so leave them: the Drawbridge, the Hub slipway, and the downtown set pieces (WorldBuilder
  hides their stand-ins). A nearest-clear-spot nudge was tried in `world_export.py` and reverted: it moved some
  stand-ins 150+ studs.

## District buildings, 13 Dec 2026 (step 8.2)
All 11 non-Downtown districts have building art. 453 buildings, 70 meshes, about 655k triangles, in `art/export/world_districts.fbx`.
- **Styles:** each family of districts has a module in `art/map/styles/`. Each exports `building(B, b, w, d, top, ground, rng, door)`, and `world_buildings.STYLES` maps sheets to modules. A sheet with no module falls back to the Downtown look.
  - `old_town`: terraces, mansards (each one convex hull), gables, clock gables, shopfronts.
  - `houses`: suburbs, millbrook, gullhaven, beach.
  - `industry`: port_city, industrial.
  - `business_park`.
  - `alpine`: pinecrest, snowpeak (with snow caps).
  - `western`: dust_creek.
- **Builder helpers:** `wedge` (one-sided ramp; two make a gable) and `cyl(r2=)`. `styles/houses.hull` takes a convex hull of local points, for hipped roofs and frustums.
- **Export:**
  - `blender -b -P art/map/world_buildings.py -- all` writes one FBX plus `<Title>Meshes.luau` for each sheet.
  - `-- <sheet> --preview` renders a preview of one sheet.
- **Studio:**
  - Import the FBX.
  - Move the meshes into `ServerStorage.World<Title>` by their `World_<sheet>_` prefix.
  - Anchor them and clone Downtown's palette SurfaceAppearance onto each.
  - WorldBuilder's `DISTRICTS` loop places them and hides those districts' greybox blocks.
- **Screenshots in Play:** streaming follows the player, not the camera. Set `player.ReplicationFocus` to a part on the server, and bind a render step on the client that sets the camera CFrame.
- **Open from previews:**
  - Business Park still has some tall towers (the plan allows up to 17 floors).
  - Port City reads more like offices than a harbour.
  - Pinecrest roof overhangs are shallow.
  - No log cabins have been confirmed built.
- **13 Dec, later:**
  - Windows switched from `glass` (white in Roblox, because the palette atlas has no transparency) to `tint`. Checked in Play.
  - Road markings: streets, quays and lanes now get solid edge lines plus centre dashes (`world_roads.py`, `line()` calls). Alleys, cobbles and trails stay unmarked.
  - Junction approaches now have a straight-ahead arrow in the inbound lane before every stop line (428 in total). Streets, lanes and quays get double dashed give-way lines; avenues keep the solid stop line.
  - The arrows and give-way dashes are on the `_d` layer. They overflowed the 19k-triangle limit on Downtown's `_a` chunk.
  - Checked in Play.

## Landmark set pieces, 13 Dec 2026 (step 8.2)
- 33 Blender set pieces replace the lilac stand-in blocks outside Downtown. Only the 3 Wobble Works garages are still stand-ins (they're the step 7 drive-in tuning garage and need their own design).
- `art/map/landmarks/<group>.py` (towns, harbour, industry, mountains) each export `PIECES = {plan name: fn(kit, l, ctx)}`; `world_landmarks.py` loads them all. A landmark belongs to the district of its nearest building.
- `ctx.clear_spot(..., half_w, half_l, reach)` moves a footprint off roads, junctions and buildings (several plan spots sat on the asphalt). `ctx.ground` gives the terrain height and `ctx.water` the water surface (sea 0, rivers and lakes 8 over their bed).
- `blender -b -P world_landmarks.py -- all` builds `world_landmarks_districts.fbx` (one mesh per district) and a `<Title>Landmarks.luau` per district. `-- <sheet> --preview --only="Name"` previews one landmark.
- In Studio: Import 3D, then move each `World_<sheet>_lm_<i>` into `ServerStorage.World<Title>Landmarks`, anchor it and give it the palette SurfaceAppearance. WorldBuilder places every district's set and hides the stand-ins in `replaces`.
- Reused approved designs: church, clock tower, school, shop, lighthouse, fish market, gantry crane and tower crane.

### Hub sites ×3 (13 Dec 2026)
- `art/map/landmarks/hubs.py` builds each hub's whole block as one set piece (WorldBuilder skips the hub's old plaza fans and hides the neon disc):
  - a level deck out to the pavement's edge at kerb height; on a slope (Ridge) terraces with stone retaining walls, railings and steps; terrain above it cleared via the module's `carve` list
  - Wobble Works (approved garage at 1.5×) on the flattest straight street frontage, doors to the street, a car park in front (aisle + flank bays), low hedges along its front
  - the way in: a dropped kerb in strips that follow the street's height, flares either side, a zebra where the pavement crosses; single-lane (14) on steep streets, 32 on the flat
  - the rest a paved plaza: fountain, trees in planters, benches
- Each garage writes a bay to `<District>Landmarks.luau` `bays`; WorldBuilder places a tagged `GarageBaySpot`, the server gives it a ProximityPrompt and drives you back out at the bay you came in by.
- WorldBuilder clears street props whose part footprints stand inside any set-piece collision box.

## Owner's punch list, first drive in the new world (13 Dec 2026)

Not fixed yet:
- **Roads:** some are broken, and some are dead ends that don't work. Worklist below.
- **Empty and green space:** needs a huge overhaul. The map is far too boring.
- **River:** looks awful.

Also still to do:
- **Minimap:** redone 21 Dec, see "The map screen" below.
  It sits at the left edge, between the HUD and Roblox's chat window: that window swallows clicks even when empty,
  so over it half the map's buttons were dead. It hides with the HUD in the tuning garage.
- **Stopped cars twitching: fixed.** Each car keeps its own distance and speed (`WalkMath.drive`); before, a stopped
  one subtracted frame time from the shared clock and the two never agreed.
- **Tested in Play (14 Dec):** a full delivery, Hubtown to a Downtown office (851 studs, paid, parcel at 100%; W held
  and the steering scripted), and the Hubtown garage bay in and out. The bay's prompt now sits on the door: on the
  bay it was behind the camera once you pulled up. Harbour's and Ridge's bays share the code but weren't driven.
- Studio's `screen_capture` leaves out always-on-top BillboardGuis (prompts, markers): check those by script.

### Fixed, 14 Dec 2026
- **Traffic:** 152 vehicles down to 66 (`SPACING` in `world_streets.py`). Each car looks ahead from its own nose, waits
  for riders at any speed for as long as it takes, and doesn't drag what it touches. Measured: parked in a live lane for
  45 s, the bike moved 0.05 studs.
- **Station stairs:** the steps had no collision and ran down the middle of the road. Each station now has a bridge to
  the pavement and a railed, solid flight. A walker went up and down all three.
- **Pavements weren't solid:** only the asphalt was, so people sank 2-4 studs and fell through bridge pavements. Road
  meshes are now solid except `a` (asphalt, which has slabs) and `d` (paint).

### The world is baked into the place
`workspace.World` is saved in the place; Play never builds it. After a map change, in Edit mode: clear the terrain, clone
the whole `ServerStorage.Map` (`require` caches each module until Studio restarts, so a clone of WorldBuilder alone bakes
stale data), require the clone's WorldBuilder, call `build()`, destroy the clone, save. Studio doesn't answer for a minute
or two while it builds. After importing meshes, wait until their PreciseConvexDecomposition is worked out before baking:
baked too soon, the world's copies keep solid box shapes over the roads. Client and shared script changes only need a Rojo sync and a save.

### Road ends and squares (14 Dec 2026; imported, baked and driven in Play)
Was 35 loose road ends, now 0 of 284 (`tools/roadcheck/ends.py`). The tables are at the top of `world_export.py`:
- **Squares** (`SQUARES`): Clock Square and Market Place ring their landmarks; Church Close and Well Square. Cobbled.
- **Turning circles** (`CLOSES`): 15 ends, from Wharf Street to Sandy Lane.
- **Joined up** (`JOINS`): South Street to North Quay, Pine Row to Sawmill Lane, Net Lane and Chandler Street to Harbour Quay.
- **Trimmed or dropped** (`TRIMS`, `DROPS`): Market Avenue, a scrap of Dock Quay, and Net Lane east (it ran along the quay's edge).

Squares are mesh layer `s`, solid in itself, with kerbs on `h`. The church, the hub decks and the Harbour hub's garage moved to fit.

`tools/roadcheck/lanes.py` (Blender) looks straight down at every lane. The old "68 covered lane points" was wrong: rays
slipped through seams between triangles. No asphalt is covered, before or after. The real fault was Upper Lane: the collision
Roblox made for its verge bulged 4.7 studs over the road. That mesh is now cut in four (`QUARTERED`) and the bump is gone. After the
bake, 45 of 77,865 lane points are under a verge or pavement, worst 0.96 studs (was 92, worst 4.7).

**Still there:** about 1.3% of lane points have the junction surface 0.8-1.7 studs off the invisible driving slabs (worst:
South Quay, Chalet Lane), so tyres can sink or float a little. It was the same before this change.

**Trenches beside roads (fixed 23 Dec 2026):** the builder digs the ground away for each road's grass verge, but the road art leaves the
verge out near junctions, so 4,118 of 15,604 road-edge spots had a gap 0.8-8 studs deep. `src/map/RoadEdges.luau` now fills the ground up to
the road (`fill`), then shaves it back where it shows through tarmac or pavement (`trim`). WorldBuilder runs it last, and it was run on the
saved place (version 72 on). Left: about 710 spots, most under 2 studs, 90 of them 2 or deeper. None show through a road.

**Directions round squares:** `world_graph.py` goes round the island in Clock Square and Market Place; it used to go through the Market Hall.

**Importing:** `DELTA=1` with `world_roads.py` exports only the meshes that changed. Studio's Import Queue showed a green
tick for a 101-mesh file but put nothing in the place; split into three files it worked. **Not checked:** whether the new
meshes load on a live server (the import warned it couldn't grant the experience access).

**Streets:** run `world_streets.py downtown`. Without the argument it fills all 12 districts and triples the traffic.

### Landscape, base pass (21 Dec 2026; baked, saved as place version 47)
Plan: `vault/Plans/Landscape Plan.md` (the owner's Dolomites photo: open land should be beautiful, not filled).
- **Terrain encoding is now 4 material bits:** value = round((H+100)*2)*16 + mat. Decoders: WorldBuilder,
  `world_roads.load_terrain`, `tools/survey/empty_land.py`. New codes 8 (meadow, Limestone, 86d05a) and 9 (deeper
  green, Mud, 58a83c).
- `world_export.landscape()`: rolling relief (600-stud waves of 24, 200-stud of 7) and the meadow patches, only where
  the land is more than 70 studs from roads, buildings, plazas, set pieces and water (full by about 160), so nothing
  built moves. Measured against the last bake: within 20 studs of anything made, 20 cells moved, all at the lake.
- The lake is flat water again (it had turned to rock): it fills to its contour on the slope, the dam end is held.
- `art/map/world_scenery.py` writes `World/Scenery.luau`: 3,457 pines (scaled 1.6-3x) in belts with glades,
  1,889 broadleaf copse trees, rocks on slopes, boulders and 30 lone huts. WorldBuilder places them under
  `workspace.World.Scenery` with the street props' loop (now scaled per prop).

### River banks (21 Dec 2026; baked, saved as place version 47)
- Terrain codes 10 (pebble shore, Salt a89c86: Pebble is not a terrain material) and 11 (quay stone, Slate a8a29a).
- Out of town, the first cell from the water is a pebble shore and the bank rises gently over 3 cells (never
  within 60 studs of a road, so road verges keep their ground). Lowland stretches clear of roads widen and narrow
  with noise. Mountain streams and the lake are left as they were.
- In town, the first cell is quay stone level with the street, wherever a quay road doesn't already line the bank.
- Scenery: stones on the shore, the odd tree on the bank, lamps and benches on free quay stone.
- Checked: Plan.luau (every road and bridge) is byte-identical, nothing under a building, plaza or set piece moved,
  and the largest change near anything built is a 3-stud lower riverbank at Port City.

### Diverse landscape (21 Dec 2026; baked, saved as place version 49)
- Terrain codes 12 (Basalt, wheat gold dcb446: wheat fields and wildflower flecks) and 13 (CrackedLava, ploughed
  earth 8b5e3c). Only Basalt and CrackedLava were free: every other spare material is used by parts, and the
  cartoon override would flatten them.
- `world_export.landscape()`: about 155 farm fields (Voronoi, ~150 studs) in big swathes of flat lowland, 26+ studs
  clear of roads and anything built: wheat, ploughed earth with green shoots, green rows, pasture, orchards and
  flower strips, each with a hedgerow strip on its edges. Stripes are 16 studs (2 cells): at 8 the voxel colour
  blending smudged them. Green rows sit on brown soil: two greens read as one in Studio's light. Fields roll gently (relief at 35%). Golden dry grass
  (sandstone) on high sun-facing slopes, buttercup flecks in some meadows, 8 ponds on near-level open ground
  (the ground eases down to the water over 40 studs: dug into a slope, the first try left a cut wall).
  Writes `art/export/world_fields.npz` (field ids, crops, angles, ponds) for the scenery.
- `world_scenery.py`: 22 farmsteads (a house facing the nearest lane, a barn beside it), orchards on a grid, field
  edges as hedges scaled 1.4 on every border cell (1.0 left gaps: dashes) with the odd hedgerow tree, or open; reeds
  and trees round ponds, 45 rock tors on crests, scrub along forest edges. White fences were tried and dropped: they
  read as litter. About 11,000 props, about 3.3M triangles across the whole map, streamed.
- Plan.luau (roads, bridges) unchanged.

### Countryside: rural businesses and farms (21 Dec 2026)
Owner: "I don't like that roads randomly end, add loads of unique buildings and businesses u can deliver to in rural
areas to make the map feel bigger".
- **Roads that seemed to end** weren't broken. Distant terrain is drawn coarser and rounds up through a road laid
  1 stud over its cells, so the road vanished into grass 50–100 studs ahead. Lifting the mesh or clearing the voxels
  brought it back. `WorldBuilder` now also clears 16 studs under the tarmac (road width only; not over water or
  where the road is 6+ studs above the ground, i.e. bridges). Note for screenshots: `screen_capture` renders from its
  own camera while Studio refines terrain only round its real camera, so far from `workspace.CurrentCamera` the
  coarse terrain swallows roads and drives in captures. Move `CurrentCamera` there and wait ~8 s first.
- **29 businesses** (`world_scenery.SITES` / `rural_sites`) beside the country streets, lanes and avenues, 240+ studs
  from any town building, on flat non-field ground, 230+ apart. Each one is a kit building facing the road, with
  dressing, a gravel drive and a yard (6-stud-deep slabs with the ground cleared under them, so coarse terrain
  can't swallow them), a two-sided lettered sign at the drive's mouth and an orange door pad.
  Kinds: farm shop, inn, garage, garden centre, school, chapel, stables, dairy, sawmill, feed mill, post office,
  cafe, B&B, campsite, vets, haulage yard, pottery, honey farm. Every one has its own name ("The Wobbly Goose",
  "Muddy Boots Motors", ...).
- **22 farms**: each farmstead house has its own named sign ("Oakridge Farm"), a drive from the nearest road's edge
  (never the motorway) to its front door, kept clear of hedges, and a door.
- All 51 doors are addresses in the new **Countryside** district (`Config.Districts`, opens at level 4). The job
  board reads "The Wobbly Goose, Countryside".
- Kit assets only (no Blender on this PC): new barns, windmills or petrol pumps would need it.

## Stage 1 finish: flyover, drawbridge, rooftop run (21 Dec 2026)
- **Hubtown Flyover** (`world_draft.ROADS["hubtown flyover"]`, an avenue): leaves the ring between Wharf Street south
  and Oak Drive, climbs to 41 (31.5 over the south motorway, 300 studs out from its junction), and rejoins the ring
  between East Avenue and South Street. `world_export.LIFTS` gives it a height target; it is left out of
  `base_terrain`, the first carve and `landscape()` and carved in afterwards, because those draw from one random
  sequence and a new road reshuffled every field and pond on the map. No embankment where it stands 6+ clear: a viaduct.
  Plan marks it `lift = 1`; WorldBuilder drops scenery props within 30 and sites within 45 of it (Briar Patch Farm went).
  Not in traffic yet (regenerating `WorldStreets` reshuffles Downtown's cars and props).
- **Bridge decks** (`world_roads.py`): any stretch 8+ over the ground now gets a deck, railings and pillars, not just water.
- **Drawbridge opens:** `world_roads.DRAWBRIDGE` leaves a 46-stud gap in the coast road (written to
  `World/Drawbridge.luau`); `landmarks/harbour.py` keeps the towers, portals and pivot blocks; WorldBuilder builds the
  leaves, balance arms, counterweights, chains (RopeConstraints), barrier booms and lamps as parts in
  `World.Drawbridge`, and `client/Drawbridge.client.luau` swings them on the server clock: a 150 s cycle, lamps at 110 s,
  booms down, leaves to 62 degrees at 115-125 s, open till 137 s, down by 147 s. Client-side so a rider's own physics
  meets the leaves where they are drawn.
- **Rooftop run** (`world_landmarks.ROOF_RUN`): steel skybridges from the spiral car park's top deck to roof 121, along
  roofs 121-120-59 (one height, 3-6 apart), a loop over to 62 and back to 120, a hop to 61 and a climb to 7 (68 up).
  Only low blocks (under 7 floors: towers carry crowns). Each roof in it gets an invisible pad at the slab's top (the plan
  block stops 0.9 under it).
- **Delta exports:** DELTA=1 only exports meshes changed since the *last run*. After several runs, mark the touched
  chunks stale in `art/export/world_roads.hashes.json` and run once more, or Studio misses the earlier changes.

## Boat docks in the big world (21 Dec 2026)
- Boats had **no work in the new world**: Services/World looked for old-city water parts west of the quay, and the
  slipway was old-city only. Now WorldBuilder bakes the docks: water bodies are 4-connected sea (6) and river/lake
  (7) cells; bodies of 1,500+ cells are sailable (2 of 12). Every address within 110 studs of sailable water gets a
  dock, open water with 12 studs clear all round; addresses within 45 of a dock share it. Each dock gets a wooden
  jetty (planks, posts, bollards) from the bank out towards it, in `World.Jetties`.
- First bake: **85 addresses at 50 jetties** (Hub 31, Suburbs 26, Downtown 25, Countryside 2, Docks 1).
- The address carries `Dock` (where the boat's drop circle goes) and `Body`; `World.WaterBodies` (a StringValue,
  one character per 32 studs) says which water a spot is on, so a boat's jobs are on its own water
  (`World.docksFor`). A boat chosen on land is put in at the nearest dock (`World.nearestDock`): 385 studs from the
  Hub spawn.
- Not ridden yet. "Docks 1" isn't a harbour gap: only 4 addresses are in the Docks district at all, because Port
  City's harbour doors are within 400 studs of a hub and count as Hub (31 docks).
- **Boats float on terrain water** (21 Dec): the hover rays only knew old-city `Water` parts, so in the big world a
  boat rode ~6 studs low on Roblox buoyancy. Boats now cast at the terrain and keep only water hits; cars' rays ignore
  terrain water (they sink in rivers, as on the old quay); the hovercraft still rides on it. A Haiku Play test did a
  whole boat job: docks-only board, drop circle on the dock, +2,772 coins.

## Mountain stops (21 Dec 2026)
- `world_scenery.MOUNTAIN_SITES`: 16 alpine businesses on the mountain roads' empty stretches (huts, ski and sledge
  hire, rangers, a mine and quarry, logging camps, a lookout cafe, weather stations, a hostel, a goat dairy). Same
  placer as the country sites, but only where nothing is within 160 studs, on slopes up to 0.4 with 10 studs of fall:
  the yard becomes a shelf under the whole building, cut half and banked half (WorldBuilder fills 20 deep under it
  and cuts a cutting 6 wider each side above it). Their doors are **Mountain** district addresses (15 → 31).
- Own random seed (23), so the rest of the scenery didn't move. 659 addresses in all.
- Boring road 19% → 7% (ridge road's 46 s gap → 10 s; forest road, snow trails, pine trail off the list).
  Empty land barely moved (Snowpeak 51%, Pinecrest 36%): stops line the roads; the open slopes need the set pieces.

## Mountain set pieces (21 Dec 2026)
- `art/map/landmarks/peaks.py` builds 4 Blender set pieces as the **peaks** pack (`World_peaks_lm_*` meshes,
  `World/PeaksLandmarks.luau`; 2 meshes, 8,660 tris, 55 collision boxes):
  - **Stillwater Dam**: a 200-stud concrete wall closing the lake, crest road, gated spillway with a water chute,
    plunge pool, valve tower and footbridge. Its control house by the dam road is the delivery door.
  - **Deepdelve Mine**: steel headframe with sheave wheels over the shaft, a brick winding house with a stack,
    a track and ore carts, on a pad inside the switchbacks.
  - **Tarn Falls**: a stream out of the snow tarn that drops over the rock band into a pool, plus a ranger hut.
  - **Highpoint Lookout**: a fire lookout tower on the summit, plus a hut.
- New pack field `doors = {{x, y, z, "name"}}`: WorldBuilder turns each into a Neon pad and a Mountain address
  (`Piece1..4`); 663 addresses in all. The boring-road survey counts them too.
- Gotchas: a carve has to start about 5 studs behind a mesh face, because a part-filled 4-stud voxel straddling
  the face pokes through (green grass showed over the east half of the dam). A pad cut into a hillside needs its own
  carve box (snow buried the mine's door). WorldBuilder now also clears scenery (pines) inside the peaks pieces'
  boxes, because a pine grew on the dam's crest.
- Boring road 7% → 5% (switchbacks 23 s → 8 s, dam road 16 s → 7 s). Island road (31 s) and Gullhaven (14 s) are
  next, for roadside stops. Empty land is still Snowpeak 51% / Pinecrest 36%: the pieces are point features, so the
  fill is a later job.

## Dust Creek Airfield (21 Dec 2026)
- `art/map/landmarks/airfield.py`, its own **airfield** pack (`World_airfield_lm_0`, `World/AirfieldLandmarks.luau`).
  Site: a scan of the empty-land survey for the flattest 720 x 70 strip in Dust Creek, which gave centre (4610, 4250),
  heading 150°, 5 studs of fall. The runway's west end points at the south motorway (planes come in over it). The
  quarry road runs parallel 265 studs north, and the apron sits between them.
- What it has:
  - **Runway:** 680 x 40, with threshold bars, aiming points, centreline, edge and threshold lights, and approach
    lights out toward the motorway.
  - **Taxiway** with a hold line, and a concrete **apron** with lead-in lines and a drive down to the quarry road
    (entrance board "DUST CREEK AIRFIELD").
  - **Buildings:** two Quonset hangars, Dust Creek Air Cargo, and Dust Creek Tower (glass cab, gallery, beacon).
  - **Dressing:** fuel tanks, a windsock, two parked planes.
  - **Dust Creek Drop Zone:** a painted target on its own pad.
- **5 Countryside addresses:** Hangar 1, Hangar 2, Air Cargo, Tower, Drop Zone (668 in all). Pack doors now carry
  their district (5th field; Mountain when left out).
- **New pack field `fill`:** ground banked up under paving in the ground's own material (WorldBuilder runs it before
  `carve`). Paving copies `gravel()`:
  - a 6-deep slab;
  - ground banked to just under its edges (8 wider);
  - cleared 5 under the footprint;
  - cut back 6 wider from just over the top.

  The first try (1.2-thick slabs on ground levelled just under them) vanished: terrain is drawn ~2 studs proud of
  its voxels.
- **Capture gotcha:** after a rebake, `screen_capture` far from Studio's own camera shows the old terrain mesh (the
  runway looked buried by sand that wasn't there). Set `workspace.CurrentCamera.CFrame` near the spot, wait about 15 s,
  then capture.
- Surveys: `empty_land.py` now counts every pack's collision boxes. Dust Creek empty 50% → 36%; boring road stays 5%.
- Not done: the plane doesn't start at the runway (it still starts where you are), and there are no airdrop targets
  away from the airfield yet.

## Coast and canyon stops (21 Dec 2026)
- `world_scenery.COAST_SITES` and `CANYON_SITES`, placed by the same `rural_sites` placer with their own random seeds
  (29 and 31). Every new stop is a **Countryside** address, 690 in all.
  - **14 coast stops** on the island road, Gullhaven, the causeway and the coast road: two lighthouses (the kit's
    `Docks_Lighthouse`), a smokery, crab shacks, cafes, the coastguard, a surf shop, holiday cottages and bird hides.
  - **8 canyon stops** on the quarry road, canyon road and canyon trail: a truck stop, diners, rock shops, a haulage
    yard and campsites.
- `rural_sites` has new arguments: `loose` (shelf mode without a district) and `steep=(max slope, max fall)`. The
  island is a slope of about 0.6 everywhere, so the coast stops use (0.75, 20): small buildings on cut-and-banked
  shelves. Some yard slabs show a few studs of edge on the downhill side, which reads as a plinth.
- Boring road 5% → **2%**. The longest gap is now 11 s (east motorway). The island road's 31 s and Gullhaven's 14 s
  are gone.
- **Ripple:** farm props share the main random sequence, so a few trees and hedges moved. Empty land moved by about
  1% in places (Snowpeak 51%, Pinecrest 37%).
- The motorways' 10–11 s gaps are left for road events, since motorways have no driveways.

## Attractions (21 Dec 2026)
- `art/map/landmarks/attractions.py`, sheet **attractions** (15 meshes, 31,304 tris, 200 boxes), 8 addresses (698 in all):
  Parcel Park Stadium (deliver to the centre spot), Pier Lane Fair, Dust Creek Balloons, Dust Creek Wind Farm, Snowpeak
  Big Air and its chairlift, Frostfall Ice Palace, Pinecone Scout Camp, and The Maze Heart (a hedge maze you ride into).
- Each piece has meshes of its own (`own_mesh`): grouped, they spanned the map, and Roblox caps a MeshPart at 2,048 studs.
- New pack fields: `drives` (gravel drives, like a rural site's) and `spins` (parts tagged Spinner that
  `Spinners.client` turns from the server clock: the big wheel and the wind turbines).
- Scenery is now cleared 8 studs round these pieces and their drives, by each prop's bounding box: imported pivots can
  sit well away from the model.
- **Jumps:** the big world had no ramps at all. `WorldSecrets.ramps` puts 13 on straight, quiet roads.
- Empty land: Dust Creek 35% -> 31%, business park 20% -> 14%, Snowpeak 51% -> 48%, Pinecrest 37% -> 36%.

## Mountain and desert fill (21 Dec 2026)
- `art/assets/alps.py` -> `alps.fbx`: 14 kit models (`Alp_*`) filed in ServerStorage.CityAssets with pivots at the feet, turned
  180. The spires and the arch use precise collision; gates, flowers and snowmen don't collide.
- `world_scenery.alps` sets little scenes wherever nothing stands within 48 studs on snow, rock and desert: snowy groves,
  rock spires (giant ones far from the roads make the skyline), slaloms down the slope, igloos, hay huts with cows, cacti,
  boulders, ride-through arches. Own random seed and placed last, so nothing older moved.
- Empty land 22% -> **5%**: Snowpeak 48% -> 3%, Pinecrest 36% -> 1%, Dust Creek 31% -> 1%.

## The map screen (21 Dec 2026)
- `art/map/world_map_image.py` draws the whole world from the game's own data (4,096 px: hill shading, water, fields, roads,
  every building, trees, set pieces). It's uploaded as one overview and 16 tiles: ids in `src/shared/MapImages.luau`. **Re-run it
  and re-upload after changing the world**, and `world_minimap.py` for the labels.
- `Minimap.client.luau`: the corner map follows you; press it or M (Y on a pad) for the whole map: drag, scroll or pinch.
  Pins: delivery (kept at the edge when off the map), garages, towns with their unlock level, time trials, sights, other
  couriers. No route line along the roads yet (Master Plan step 9).

## The remaster (22 Dec 2026)
Audit: 53 photos (`tools/survey/photo_spots.py` gives the camera spots) and data tests. Worst first: washed-out blue light,
plain Downtown, bare streets, loud Business Park.
- **Light** (`default.project.json`): lower, warmer sun, far less haze, less blue sky bounce, darker exposure.
- **World palette** (`art/map/world_palette.py` -> palette_world.png, rbxassetid://118731093762716): lib's swatches calmed, on every
  World* mesh and CityAssets piece except Traffic_*. Vehicles, parcels and people keep the bright palette so they stand out.
  A **newly imported** world mesh needs this ColorMap and AlphaMode Overlay: copy the SurfaceAppearance from WorldDowntown.
- **Downtown** (`art/map/styles/downtown.py`): seven tower shapes, five block kinds, shopfronts, roof gardens; footprints and
  heights unchanged, since collision and rooftop drops come from the plan. The rooftop run's roofs stay flat and open.
- **Street life:** `python art/map/world_streets.py extras` adds planting, benches and parked cars to WorldStreets (marked x = 1,
  re-runnable). Run it after `world_streets.py` and `world_secrets.py`.
- Business Park has one accent colour a building; no lawns above 230 studs; deeper water.
- Thin white rectangles in Edit-mode captures are Studio's cursor, not the map.
