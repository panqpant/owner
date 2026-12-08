---
tags: [plan, progression]
status: draft for the owner's sign-off (8 Dec 2026)
---
# Tuning Garage (master plan step 7)

A drive-in garage where you customise every part of every vehicle, with the depth of a big console tuning shop.
The look, names, menus and camera are our own. Decisions so far are in [[Master Plan]] step 7. The questions
for the owner are at the bottom.

## Status
- **7a built (8 Dec 2026, commit 79352c0), tested in Studio Play:**
  - Working: the prompt at the bay; roll-in, door slam and rider fling into the beanbag; the paint and finish
    tabs with the spray beat; a 15,000-coin Chrome purchase; drive-out and the camera hand-back; driving away.
  - Not tested yet: the upgrade purchase and its rev beat (the test save is maxed), touch and gamepad.
  - **Interior art (commit db91589, published as version 33):** `art/assets/workshop.py`, packed as
    `export/import/5_garage.fbx`, filed into `ReplicatedStorage.GarageAssets`. The old blocks stay as invisible
    colliders, and the door, turntable and beanbag art is welded to them. Still to come: the spray arm, the
    mallet rig and the noodle-eating idle are code stand-ins, and the lift reads a bit like a goalpost.
  - **Paint zones (commit 87ffff0):** all 17 vehicles export Trim, Box (the Semi: TrailerBox) parts next to Paint.
    Zone faces sit on the white swatch, because `SurfaceAppearance.Color` multiplies: blue over the old orange came
    out olive. Each zone's Blender colour is its factory tint (`FactoryTrim`/`FactoryBox` on Body, from the
    `ZONES` table in `Vehicles.luau`; rebuilding prints `ZONE <part> <colour>` to check against it). Checked in
    Play on the hovercraft: body, trim and box tints and the factory reset. Not yet seen on the trucks or bikes.
    Vehicles with no trim or box (Moped, Pickup, Snowmobile, Monster Truck, Heli, Plane) show that tab greyed.
  - **Finishes:** Chrome uses the Foil material, which reads as glittery foil rather than a mirror. Every finish
    needs judging on a properly painted vehicle.
- **7b first pass (commit a88ff59, published as version 34), tested in Studio Play:**
  - The owner called the beanbag tacky, and wanted a cooler entry and AAA-style menus (original, not a copy).
    The beanbag and rider dismount are gone: the rider stays on. Entering is a cinematic: dark bay, door slam,
    lamps clicking on one by one while the camera sweeps, then a WOBBLE WORKS title card on a dark band (white
    on the lit garage was unreadable).
  - The new menu is `src/client/GarageMenu.luau`: a left-hand list (Workshop > Respray / Finish / Extras /
    Performance / Drive Out), with try-on on focus, a coins pill and input-specific hints. Keyboard tested;
    mouse wheel, gamepad and touch aren't tested yet.
  - Extras (`Config.Tuning.extras`): underglow (steady, pulse, strobe), speed trail and coloured tyre smoke.
    The server writes them as `X_` attributes on Body, and `src/client/Extras.luau` draws them on every
    client, so everyone sees everyone's. They're placed from the model's bounding box, about 1 stud up,
    because the body part sits inside some art (the hovercraft skirt) and vehicles sink into the turntable.
    Underglow uses a low PointLight: at body centre it washed the whole vehicle white.
    Tested: buying the underglow, trail and smoke and seeing them in the preview. Not yet: a two-player
    check that others see them, and pulse and strobe.
  - Pedestrians: `Avatars.dressed` now keeps only avatars with clothing and a hair, hat or face. This fixed
    the plain white walkers, but it hasn't been checked on a live server yet.
  - Still to do in 7b: rims, tyres, headlights, horns, window tint, plates, box skins and bobbleheads.
- **7b second pass (commits 3e626a0 and ab1d6ad, published as version 35):** horns, box skins, number plates,
  window tint and headlight colour. The owner agreed to cut rims, tyres, body kits and bobbleheads to after launch.
  - Vehicles now have Glass, Lights and Plate/PlateFront/TrailerPlate zone parts (vehicles.py, heroes.py).
  - Horn: H, ButtonL3 or the HONK touch button; the server plays it on the body so everyone nearby hears it
    (ProSoundEffects library sounds; the owner still has to listen and swap any that are wrong).
  - Plates: 1,000 coins; filtered with TextService and refused if the filter changes anything; empty = username.
    No plate on the Moped, Monster Truck, Snowmobile, bikes, boats or aircraft.
  - Box skins: a Roblox material on the box. Cardboard, Wood crate and Diamond plate use their own colour,
    because in the box colour they looked like plain paint.
  - Verified in Play: Van ice-blue headlights, Beep beep horn sound loads, COURIER7 plates front and rear,
    Limo tint (dark glass, palette off), skins Rusty, Neon, Wood, Cardboard, Diamond plate on the Scooter.
  - Not verified: the plate editor's new bottom-right position, a filter refusal, a two-player check.
    The Scooter's rear plate sits under the box overhang, so the chase camera can't see it.
    Also restyle the other menus to match, and decide how Chrome should look.
- Code: `src/client/Garage.luau`, `src/shared/Tuning.luau` (tests: `tests/tuning.spec.luau`), `Config.Tuning`, and
  the server's `enterGarage`, `exitGarage` and `onTune` in `Main.server.luau`.

## The visit, shot by shot
You can go in only without a job (so the anti-cheat and job timers never see it). Every beat can be skipped
with any button, so repeat buyers aren't stuck watching it.

1. **Arrive.** Ride into the glowing bay at the Hub garage (the existing `garage` landmark gets one bay
   rebuilt as the entrance). The roller door rolls up, rattling.
2. **Drive in.** The camera cuts from your chase cam to a low shot inside as you roll onto a turntable. The door
   slams down behind you, and dust falls from the ceiling.
3. **Hop off.** The rider gets flung off (ragdoll) into a beanbag in the corner and stays there for the visit,
   eating noodles. Idle comedy: now and then they fall out of the beanbag.
4. **Browse.** The turntable slowly spins your vehicle. Choosing a category moves the camera to that part (wheels:
   low side shot; roof: high three-quarter; horn: close on the front). Every option previews live on your
   vehicle.
5. **Buy.** Each category has its own quick, over-the-top beat, at most about 1.5 s:
   - **Paint:** a robot spray arm drops in and blasts the whole vehicle. A cloud fills the screen and clears to
     the new colour. Paint drips on the floor.
   - **Wheels:** the old wheels pop off and bounce away. The new ones drop from the ceiling and land on the hubs.
   - **Body kit:** the part is slammed on with a giant cartoon mallet. Bonk, dust, the vehicle bounces on its
     suspension.
   - **Horn:** you test it, and it blows the rider out of the beanbag.
   - **Lights:** the shop lights cut out and only your new lights shine for a second.
   - **Performance:** the engine revs and the whole garage shakes. Tools fall off the wall.
6. **Leave.** EXIT: the rider runs back and dives onto the seat, the door rolls up, and the camera holds a
   front shot as you burst out into daylight. Then you're back on the chase cam with full control. There is no
   speed boost: you roll out at normal speed.

## How it works (tech)
- **Private showroom:** the interior is a room only you see. The client builds it off-map with a local copy of
  your vehicle, so 20 players can use the garage at once and nobody sees anyone else's. Your real vehicle is
  parked (anchored) at the bay while you're inside. There's no teleport, so the anti-cheat is unaffected.
- **Preview is client-only;** buying is one message, `Tune`, through the existing `Couriers` remote. The server
  checks the item, price, level and ownership, takes the coins, saves, and rebuilds the looks of your real
  vehicle. Parts the server builds reach every other player on their own.
- **Looks never change physics:** every cosmetic part is `Massless`, `CanCollide = false`, `CanQuery = false`,
  welded to the body. Handling comes only from `Config.Vehicles` and the upgrade levels, as now.
- **Save shape (Profile):**
  - `tuning[vehicle]`: the chosen kit part per slot, the 3 paint zones, finish, livery, rim, tyre, tyre smoke,
    headlights, underglow and its pattern, horn, window tint, plate text, box skin and bobblehead.
  - `owned`: a set of keys such as `kit:Van:front:3` or `rim:retro2`.
  - Roughly 1 KB a player. `reconcile` fills in defaults for old saves.
- **Plate text** is filtered with `TextService` when the vehicle is built. It's limited to 8 characters, and
  blank if the filter fails.
- **Underglow and light patterns:** the server sets an attribute; each client animates its own lights (steady,
  pulse or chase). Low-quality mode turns underglow off for other players.
- **The existing Garage menu stays** for buying and switching vehicles, and keeps its upgrade buttons (they work
  anywhere, which matters on phones); the tuning garage's TUNE tab sells the same upgrades with the rev beat. Paint
  moved out of the Garage menu into the tuning garage.

## The catalogue
**17 vehicles:** Moped, Scooter, E-Bike, Cargo Bike, Stunt BMX, Van, Box Van, Pickup Truck, Delivery Truck,
Semi, Monster Truck, Snowmobile, Rocket Scooter, Cargo Boat, Hovercraft, Cargo Heli and Cargo Plane.

| Category | What's in it | Count at launch | Where it applies |
|---|---|---|---|
| Body kit | 6 slots per vehicle, stock plus 4 options each (slot names per family below) | 17 x 6 x 4 = **408 parts** | Per vehicle |
| Paint | Primary, secondary and trim zones; 32 colours (the 10 current, the 12 season colours, 10 new) | 32 colours | Any vehicle |
| Finish | Gloss, Matte, Metallic, Pearl, Chrome, Chameleon (slowly shifts colour) | 6 | Any vehicle |
| Livery | Stripes, flames, checks, camo, courier wrap and others, modelled per vehicle | 4 per vehicle = **68**; 2 a season after | Per vehicle |
| Rims | 4 families (Street, Off-road, Retro, Toon) x 4 designs, scaled to each wheel | 16 | 12 wheeled vehicles |
| Tyres | Street, Chunky, Whitewall, Slick (looks only) and tyre smoke colours | 4 tyres, 12 smoke colours | Wheeled vehicles |
| Craft extras (instead of wheels) | Boats: hull colour and wake colour. Air: tail art and contrail colour. Snowmobile: ski and track colour. | 8 each | 5 craft |
| Lights | Headlight tint; underglow colour and pattern | 8 tints; 12 glow colours x 3 patterns | Any vehicle |
| Horns | Real recorded horns (clown, air horn, goose, train, foghorn...); the owner picks, as with engines | 12 | Any vehicle |
| Window tint | Clear, Smoke, Dark, Mirror | 4 | Vehicles with glass |
| Plate | Your own 8-character text | - | Vehicles with plates |
| Parcel box skin | Box colourways and badges | 10 | Any vehicle |
| Bobblehead | Small figure on the dash or handlebar that wobbles with the ragdoll physics | 8 | Any vehicle |
| Trail | Coloured trail behind you at speed | 10 | Any vehicle |
| Performance | Engine, Suspension, Brakes, Padding, Cargo Hold: the existing 5 upgrades x 5 levels | 25 levels | Every vehicle (as now) |

**Kit slot names by family:**
- **Cars and trucks:** Front bumper, Rear bumper, Side skirts, Roof (rack, light bar, spoiler), Exhaust,
  Mirrors.
- **Two-wheelers:** Front fairing, Rear rack, Fenders, Handlebars, Seat, Basket or bag.
- **Boats and hovercraft:** Bow, Stern, Rails, Mast or roof, Exhaust stack, Fenders.
- **Aircraft:** Nose, Tail fin, Wingtips or skids, Belly pod, Exhausts, Roof.

**Tier look still applies:** Style Bible wear by tier (battered moped, branded depot vehicles). Kit parts follow
each vehicle's tier, so the Moped's kits are taped-on scrap and the Semi's are chrome stacks and hazard bars.

## Prices (coins; all optional, so the economy sims don't change)
Price = base + share x the vehicle's value, so a part for the 26M plane costs more than one for the free scooter.
A vehicle's value is its price. Vehicles given free as a tier reward (Pickup Truck, Semi, Cargo Heli) use the
price of the dearest vehicle unlocked before them, so their parts aren't bargains.

| Item | Base | Share of vehicle price |
|---|---|---|
| Kit part (options 1 to 4 get pricier) | 500 / 1,000 / 2,000 / 4,000 | 0.5% / 1% / 1.5% / 2% |
| Livery | 3,000 | 2% |
| Finish (owned on all vehicles once bought) | 1,000 (Gloss free) to 25,000 (Chameleon) | - |
| Colours | Free, unlocked by level, as now | - |
| Rims, tyres, smoke, lights, horns, tint, box, bobblehead, trail (owned on all vehicles) | 500 to 15,000 | - |
| Performance | The current upgrade costs (unchanged) | - |

**Examples:**
- Scooter top kit part: 4,000.
- Box Van (120k): 6,400.
- Snowmobile (12M): 244,000.

Completing everything is a long coin sink for top players, next to promotions.

## Art (Blender, the existing pipeline)
- **Body kits:** 408 parts.
  - Modelled in place on each vehicle, so each one welds to the body at the vehicle's origin; no mount points
    needed.
  - Built by script in `art/assets/` with `lib.Mesh`, on the palette atlas; `Paint` and `Trim` mesh names take
    the per-instance colour.
  - Checked: no part clips the rider or the parcel box (a script test using the same bounds the renders use).
- **Paint zones:**
  - Each vehicle is re-exported with its paint split into `Paint` (primary), `Paint2` (secondary) and `Trim`
    meshes.
  - `Vehicles.luau` already recolours every part whose name starts with `Paint`; Trim gets the same treatment.
- **Finishes:**
  - Each finish changes the material and the palette's metal and roughness on the Paint parts.
  - Risk: SurfaceAppearance may not take per-instance roughness. Prototype all 6 finishes on one vehicle in
    Studio first; if one can't be done well, swap it out rather than fake it.
- **Liveries:** per-vehicle overlay meshes sitting just off the paint, not overlapping it, so they don't z-fight.
- **Rims:** 16 shared designs, scaled to each wheel's radius. They spin with the existing `Rider` wheel spin.
- **Garage interior:** turntable, spray arm, mallet rig, beanbag, tool wall, roller door and signage, all
  following the Style Bible.
- **Effort:** body kits are most of the art. Road vehicles come first; boats and aircraft get theirs last and
  could launch with fewer slots if time runs short.

## Build order (each phase playable and published)
1. **7a: the garage itself.**
   - The flow, cameras and beats, the private showroom, the `Tune` message and saving.
   - Paint zones, finishes, colours and the Performance tab (moved in from the Garage menu).
   - Mostly code; art is limited to the interior and the paint splits.
2. **7b: everything shared.** Rims and tyres, smoke, lights and underglow, horns, tint, plates, box skins,
   bobbleheads, trails and craft extras.
3. **7c: body kits and liveries.**
   - Road vehicles first, then two-wheelers, then boats and aircraft.
   - Each batch is checked in game from the chase cam and the garage cam before the next one starts.

## Gate (from the master plan)
- **Fit:** every part fits its vehicle without clipping the rider or the parcel box.
- **Physics:** looks never change it, checked by riding a fully kitted vehicle against a stock one with the F3
  numbers.
- **Performance tiers:** they stay inside the caps, and the economy and career sims still pass.
- **Save and network:** the loadout saves, loads and replicates cheaply, measured with 20 players' worth of
  kitted vehicles.
- **Touch:** every menu works on a phone, with thumb-sized buttons along the side.
- **Feel:** the owner signs off the cutscene feel.

## Questions for the owner
1. **The garage's name.** Options: *Wobble Works*, *Bodge & Bolt*, *Dent & Paint*, or your own.
2. **Robux.**
   - Recommended: coins only at launch, with season liveries as free-track rewards.
   - Add 2-3 Robux livery packs in a later update once it's clear what sells.
   - The alternative: Robux packs at launch.
3. **Kit parts per vehicle.**
   - Recommended: bought per vehicle, like upgrades now. That fits the per-vehicle models and is the bigger coin
     sink.
   - The alternative: buy a style once and it unlocks on every vehicle that has it.

Code: (to come) `src/client/Garage.luau`, `src/shared/Tuning.luau` (pure rules, Lune-tested),
`Config.Tuning`, `src/server/Services/Vehicles.luau` (build cosmetics)
Related: [[Garage and Upgrades]], [[Economy]], [[Style Bible]], [[Anti-cheat]], [[Audio]]
