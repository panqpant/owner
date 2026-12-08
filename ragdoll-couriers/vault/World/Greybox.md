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
