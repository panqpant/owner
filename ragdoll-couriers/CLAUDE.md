# Mailed It! (was Ragdoll Couriers until 22 Dec 2026): handoff for the next Claude session

The folder, the repo and the save store keep the old name: renaming those breaks paths and saves.

You're picking up a project that one long cloud session built from nothing: about 147 commits over several days.
The owner has moved to a session on their own Windows PC so Claude can drive Roblox Studio. Act as if
it's the same conversation: everything that was learned is below, and the full text of the conversation is in
`CONVERSATION.md`, a file the owner keeps outside the repo (522 messages, with tool calls left out). Ask them to put it
in this folder if you need it; don't commit it. Read this file in full and skim the conversation
before doing anything big.

## Where things stand (30 Nov 2026)

- **Code and art are done, but have never run in Roblox Studio.** Everything was built and tested headless in a
  Linux container: Lune unit tests, `rojo build`, Python map tests, and Blender renders. No Studio playtest has
  happened yet. Expect a round of runtime errors on the first Play. That's normal: fix them quickly.
- **The cloud session sent the owner `RagdollCouriers.rbxl`,** a `rojo build` of the code. It opens straight in
  Studio with the code only: no imported art (stand-in blocks).
- **The immediate job:** do `LAUNCH_CHECKLIST.md` with the owner, in its order: set up Rojo, import the art and
  build the city, playtest, uploads, then the Creator Dashboard, then launch. Use Computer use (Settings → Computer
  use in the Claude desktop app) to click through Studio. The steps that need Studio's own UI: File → Import 3D
  for the FBX packs, Asset Manager uploads, Game Settings, the command bar and Play.
- **Holiday Rush (the December event) is in the code,** so launching early in December matters.

## Setting up this PC

The repository is `panqpant/owner` on GitHub, branch **`claude/laughing-edison-njbaq9`**. It's a monorepo: this
game is the `ragdoll-couriers/` folder. Ignore `emerald-pc/` and the root `src/` (Sky Obby): those are other
projects.

```powershell
git clone -b claude/laughing-edison-njbaq9 https://github.com/panqpant/owner "<your folder>"
cd "<your folder>\ragdoll-couriers"
# tools: install Rokit (github.com/rojo-rbx/rokit), then:
rokit install            # rojo 7.7.1, lune 0.11.1, stylua 2.6.0 (rokit.toml)
rojo plugin install      # the Studio plugin
rojo serve               # then in Studio: Rojo plugin -> Connect
```

The art (about 790 MB, all committed) is in `art/export/`. Python 3 is only needed for `art/map/test_plan.py`.
Blender is only needed to **regenerate** art, which you shouldn't need to do now. The cloud used Blender 5.3 as a
Python module (`import bpy`). On Windows, run the scripts with `blender -b -P <script> -- <args>` and check how
each script reads its arguments first.

## Checks to run before every commit (no exceptions)

```powershell
lune run tools/syntax.luau (Get-ChildItem -Recurse src -Filter *.luau).FullName   # compile check
foreach ($t in Get-ChildItem tests -Filter *.spec.luau) { lune run $t.FullName }   # 13 test files, all pass
lune run tests/career.sim.luau      # launch career pacing (Career.luau); errors if a target is missed
stylua src                          # format (only src: don't reformat tests)
rojo build -o test.rbxl             # must build
python art/map/test_plan.py         # only if you touched the map/plan
```

`tools/free_names.py <file>` is a rough "undeclared name" finder. It was used instead of a type checker, because
luau-lsp couldn't be downloaded in the cloud. Here you can install luau-lsp and use that instead.

## Rules the owner set (still in force)

- **No-mistakes policy:** check your work properly before saying it's done: look at renders and screenshots
  close up, review code before running it, re-read a file after StyLua reformats it. When something you claimed
  was fixed wasn't, say so plainly.
- **Keep going without stopping** when they give a list of work; make the judgement calls yourself. They're
  blunt and swear when frustrated: take it as feedback and fix the thing, don't apologise at length.
- **Commit and push as you go** (fast commits; renders and previews separately). Commit messages end with the
  trailer lines the session gives you. No model names or IDs in commits. **No pull requests** unless asked.
- **Never ask for API keys or passwords in chat.**
- **Originality:**
  - Don't copy Totally Reliable Delivery Service (its look or its mechanics).
  - Don't recreate Mario Kart: borrowing *methods* (feedback craft, catch-up feel) is fine; borrowing its
    features isn't. The owner had a trick-boost system reverted for this.
  - Make all art in Blender, never Roblox library assets. The one exception is the real Roblox Pal Hair ("bacon
    hair") on the icon courier, which the owner asked for.
  - Store pages and thumbnails must be honest: every claim true, real gameplay only.
- **Earlier choices the owner made:**
  - Honest anti-cheat wording.
  - The "nuke the parcels" troll product was removed.
  - Promo clips rendered in Blender were rejected ("looks shit"): the owner screen-records real gameplay instead.
  - The icon shows a cardboard parcel (the fish tank wasn't recognisable).
  - Analytics funnel events: in the code (`Services/Track.luau`); they record only in the published game.
  - Mobile: early on the owner said "idc about mobile", but touch UI was built anyway and Roblox is mostly
    phones, so keep it working.

## The game in one paragraph

You're a courier on a wobbly vehicle in a 2,000-stud city built in Blender: Hub, Suburbs, Old Town, Docks,
Downtown, a mountain road, a causeway and a roundabout. Pick a job from a board of 3: one of 14,000 items, made
from 200 objects × 10 finishes × 7 colourways, with rarities from Common to Mythic. Ride it across town through
traffic and pedestrians without wiping out; ragdoll physics is the comedy. The parcel takes damage, and you're
paid by its condition, your speed and a pile of bonuses. Progression: 5 vehicles (Scooter, E-Bike, Cargo Bike,
Van, Rocket Scooter), upgrades, levels and titles, districts that open by level, promotions (pay stars), paints,
the Delivery Dex (a collection with sets and milestones), daily, weekly and monthly-season goals, leaderboards,
a server-wide co-op goal, and friend and convoy bonuses. There are 4 game passes and 11 developer products (Auto-Route was retired: navigation is free). Every
paid random item shows its odds.

## Code map (`src/`, synced by `default.project.json`)

- **`shared/`** holds pure logic, unit-tested with Lune. The data is in `Config.luau`: every price, reward,
  odds, event and code.
  - Pure modules: `Formula` (payout chain), `Bonuses`, `Daily` (login, daily and weekly), `Season` (the monthly
    free 10-tier track), `Shop`, `Progress`, `Offers` (job board and vehicle locks), `Items`, `Crate`,
    `Handling`, `WalkMath`.
  - Generated by the art scripts (don't hand-edit): `ItemSpec`, `ParcelSpecs`, `VehicleSpecs`, `Walks`,
    `Traffic`.
  - Waiting for uploaded asset ids: `ItemIcons` (item sheets), `UiIcons` (UI icons).
- **`server/Main.server.luau`** is the game loop.
  - What it does: offers, jobs, deliver (anti-cheat runs first), crashes and ragdoll, thieves, wipeouts and
    stunts, the co-op goal, challenges and the season. One RemoteEvent called `Couriers` handles every message
    kind, behind a per-player rate limit.
  - Services: `Data` (DataStore with session locks; idempotent receipts), `Profile` (the save shape and
    `reconcile`), `Store`, `Leaderboard` (OrderedDataStores), `Social`, `World`, `Actors`, `Vehicles`,
    `Ragdoll`, `Net`.
- **`client/`** holds the UI and effects.
  - Screens and styling: `Courier.client` (HUD, job board, result screen), `Menus` (Garage, Store, Dex, Daily,
    Settings, leaderboards), `Ui` (the style kit).
  - Effects and world: `Audio`, `Effects`, `Rider` (rider lean and wheel spin), `Traffic`, `Pedestrians`,
    `Tutorial`.
  - Utilities: `Quality` (automatic low-quality mode), `Diagnostics` (F3, Studio only).
- **`map/`**:
  - `AssetImporter`: run it from the command bar after Import 3D. It tidies the meshes, applies the palette
    SurfaceAppearance and sorts assets into `ServerStorage.CityAssets` / `ReplicatedStorage.PedAssets` /
    `TrafficAssets`.
  - `MapBuilder.build(offset, mood)`: places the city from `Layout.luau`, a generated file of about 620 KB.
  - `DecalIds`: 60 decal and sky ids to paste in.
- **Client state lives in attributes:**
  - On the player: Level, XpInto, XpNeed, Deliveries, Rank, Streak, Music, Sfx, Motion, Feel, Pass_*,
    LowQuality, Landed.
  - On workspace: CoopCount/Target/Ends/Done, JamStart/Until/Lost.
- **Docs:**
  - `README.md` (every feature) and `art/README.md` (every art pipeline).
  - Launch: `LAUNCH_CHECKLIST.md`, `art/marketing/STORE_PAGE.md`.
  - Research: `ADVICE_CHECKLIST.md` (top-developer advice), `art/BUDGET.md`, and `docs/` (the original plan,
    concept tournament, design playbook and YouTube research).

## Things learned the hard way

**Luau and Roblox**
- A local must be declared above its first use. When a function is used before its definition, forward-declare
  it (`local failJob` near the top, then `failJob = function ... end`). This bit us several times: `failJob`,
  `openGarageOn`, the `switchVehicle` ordering.
- StyLua 2.6 crashes on `//` inside a table constructor field; use `math.floor(a / b)` there.
- StyLua reformatting broke later exact-match patches more than once. Re-read the file before editing it.
- Vector2/Vector3 table keys compare by identity: use numeric bucket keys.
- Remote messages sent before any client listener connects all go to the FIRST listener. A script that connects late
  misses them (live only: Studio loads too fast to show it). `Courier.client` buffers from its first lines for this.
- Testing the late game in Studio: workspace attributes `FreshPlayer` = true (a throwaway save), `FreshXp` (lifetime XP) and
  `FreshTier` (career tier, everything below it owned). Clear them before saving the place.
- Testing with a real save: workspace attribute `TestSave` = true uses a separate store seeded from a read-only copy of the
  live one (save, load and away pay all work; the live save isn't touched). Clear it before saving the place.
- Test whole rides, not just the Admin "finish" button: in Studio, workspace attributes `TestMove` (Vector3: x steer, -z gas) and
  `TestSlide` (true) are the player's hands, and `Route.find` gives the road to follow. Clear them before saving.
- Special Deliveries: workspace attribute `TestHunt` = "Dragon", "Goose", "Meteor" or "Ufo" puts one on every board (Studio only). Clear it
  before saving. Read `vault/Gameplay/Special Deliveries.md` and `Smashing.md` before changing the chases or what breaks.
- Oddities: workspace attribute `TestOddity` = an id from `Oddities.luau` puts that one on every street job (Studio only). Clear it before saving.
- Two players: in Edit, `StudioTestService:ExecuteMultiplayerTestAsync(2, "two")` inside `task.spawn`; the server and clients
  appear as their own studios. End it from the server with `:EndTest("done")`.
- `screen_capture` doesn't draw BillboardGuis that are AlwaysOnTop: missing from a shot isn't proof they're missing in the game.
- Roblox's own prompts (notifications, purchases) take every click but don't show in `screen_capture`: dead buttons in a test may be one.
- Imported monster parts face backwards (Studio's 180° turn): `Monsters.luau` turns them back.
- Lune tests can't see Roblox. Modules take injected config, and tests load `Config.luau` through `luau.load`
  with an environment holding Lune's roblox Vector3, Color3 and Enum (see the existing specs).
- **Never chain a commit after a patch with `;`.** Twice a patch failed silently and the commit claimed a fix.
  Check that each edit applied.
- **Economy:** `tests/career.sim.luau` simulates income and errors when a pacing target is missed. Medians (Dec 2026): tiers at
  8, 27, 68, 183 and 305 minutes, going global at 602. Re-run after any price or reward change.

**Map and art pipeline (Blender → Roblox)**
- Blender (x, y, z) is Roblox (x, z, -y). Asset front +Y in Blender is the Roblox Front face (-Z). Export FBX
  with axis_forward `-Z`, axis_up `Y`, in studs.
- Everything uses one 8×8 palette atlas (`palette_color/metal/rough.png`): each face's UVs sit on one swatch.
- Found in the first Studio session: Roblox reads only the **first** UV layer. The old exports had an empty
  "UVMap" before the palette UVs, so Studio showed everything flat pink/magenta; `lib.Mesh` now writes one
  layer, and `python tools/fbx_uv.py list|fix <fbx>` checks or repairs an export without Blender. Studio also
  turns every imported FBX 180° (fronts at +Z; AssetImporter turns them back). In the command bar,
  `require` caches a module until Studio restarts: after a Rojo change, require a `:Clone()` of the Map folder.
  Parts named `Paint` are recoloured per instance.
- Coplanar overlapping faces render black in Cycles and z-fight in Roblox. This was the most common modelling
  bug: tile geometry, never overlap it.
- City: 40-stud grid cells, i and j from -25 to 25; free roads are Catmull–Rom curves with a 16% maximum grade.
  `test_plan.py` checks roads are connected, footprints don't overlap, addresses are reachable, terrain is flat
  at roads, traffic lanes are clear, and more. A billboard once blocked a traffic lane, and the test caught it.
  The plan uses one shared random sequence, so adding a random call shifts everything placed after it.
- The roundabout is one asset, ring and arms together, so its joins are seamless (the owner complained about
  seams).
- No GPU in the cloud: renders were Cycles on CPU. Here you may have a GPU (EEVEE), which is much faster.

**Roblox platform research (from ADVICE_CHECKLIST.md)**
- What the Home recommendations rank on, most important first: play-through rate, first-play bounce (players
  who leave within 61–180 s), play days per user and playtime per user. Playtime counts only up to 60 minutes a
  day, so a return visit beats a longer session. Next come intentional co-play days, qualified plays, and spend.
  Only players who came from Recommended for You count.
- Thumbnail personalisation: run 2–5 clearly different thumbnails, all active; change them only with an
  update; nothing important along the bottom edge.
- Update rhythm: a small update every 1–2 weeks, a big one every 2–3 months.

## Accounts, ids and outstanding launch work

- **Every asset id in the code is still empty or 0.** Things fall back to stand-ins until filled: lettered
  tiles, built-in sounds; passes and products set to 0 aren't offered. `LAUNCH_CHECKLIST.md` §4–5 lists exactly
  what to upload and where each id goes:
  - 55 item icon sheets
  - 35 UI icons
  - 60 decals and skies
  - 3 palette textures
  - 4 passes and 11 products
- **Codes:** LAUNCH (500 coins) and MAILEDIT (250), in `Config.Codes`.
- **Server size:** 20–24 players. The genre to set is Simulation → Vehicle Sim.
- **No Open Cloud key exists.** The one the owner typed in the cloud was made up. If you need one, the owner
  creates it on the Creator Dashboard and keeps it out of chat.

## Next code tasks once it's in Studio

1. Fix whatever breaks on the first Play: Output errors, the F3 numbers, the feel of the handling presets.
2. Tune handling and the camera from the owner's screen recording.
3. After publishing: read the funnel (`vault/Tech/Analytics.md`), then experiments.
4. Then the update rhythm in `ADVICE_CHECKLIST.md` §4.
