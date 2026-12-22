---
tags: [plans]
---
# Style Bible: the look and sound

Step 3 of the [[Master Plan]]. The rules every model, screen, effect and sound follows from here on, and the
reference renders they're held to. **Waiting for the owner's sign-off** before anything is mass-produced.

Reference renders: `art/previews/style/` (moped_front, moped_rear, heli, district), made by `art/style/render.py`
from `art/style/heroes.py`. They're quick EEVEE renders, using the game's own palette and kit, so they show what
Roblox can show.

## The idea in one line
**Chunky toy world, pushed to EXTREME.** Every object is big, round, bright and readable from the chase camera, and
every vehicle has one over-the-top feature you remember. The comedy comes from physics and wear, never from gore.

## Shapes and models
- **Chunky and rounded:** generous bevels (about 1/10 of the object's smallest size), no thin fiddly parts, fat
  tyres. Silhouettes must read at 60 studs: if you squint at the thumbnail, you can tell what it is.
- **One hero feature per vehicle**, exaggerated:
  - Moped: smoke and tape.
  - Helicopter: the oversized rotor and the swinging crate.
  - Rocket Scooter: the rocket.
  - Monster Truck: the wheels.
- **Wear tells the tier.** The look moves from battered to gleaming as you climb:

| Tier | Look |
|---|---|
| 1 Moped Rookie | Battered: rust patches, tape Xs over cracks, mismatched panels (a teal fender on a coral moped), a drooping mirror, a torn seat, a box held on with bungee cords, smoke. |
| 2 Bike Courier | Street: stickers, scuffs, bright two-tone paint. |
| 3 Van Driver | Working pro: clean, the courier box and badge, roof light. |
| 4 Depot Boss | Branded: your company colours and logo on everything. |
| 5 Logistics Tycoon | Industrial: heavy, chunky, hazard stripes, chrome stacks. |
| 6 Sky Freight Mogul | Premium heavy-lift: two-tone livery, belt line, framed glass, beacons, hazard-striped tails. |

- **Every vehicle carries the courier badge** (round, red disc, little taped parcel) where the chase camera sees it.
- **Kit and palette:** one 8x8 palette atlas, every face on one swatch, built by script in Blender (`lib.Mesh`). The
  palette has 10 free swatches left, enough for the new places' accents (ice blue, canyon red, snow, lava).
- **Paint parts** take the per-instance colour (skins, and different buildings on one street). Renders recolour them
  as the game does: the district render was all white until they did.
- **Budget:** at most 10k triangles per part (already checked on every build); a hero vehicle about 8-15k in all.

## Colour
- **Saturated, warm and friendly:** coral, sky blue, yellow, lime, pink, teal, orange and cream on buildings; dark
  roofs and charcoal trims to frame them.
- **Reserved meanings** (never used for decoration where they could confuse):

| Colour | Means |
|---|---|
| Green | Your route and the drop-off; "go". |
| Gold | Coins, money, legendary. |
| Red | Danger, damage, fragile. |
| Purple | Rare and mythic. |
| Orange | Hazards, beacons, warnings. |

- **Each place gets its own mood:**
  - Hubtown: bright and warm.
  - Port City: blues and rust.
  - Island Chain: turquoise and sand.
  - Snowpeak: icy white and blue, with orange accents.
  - Canyon: red-orange and dust.
  - Skyport: white, chrome and navy.

## Light
Roblox Future lighting. Hubtown runs a warm low sun with soft shadows. Each place has its own sky and fog colour, and
day/night (step 11) shifts them. Glass stays opaque tint (it's cheap); only parcels that need it are see-through.

## UI
- **The quality bar is now the Wobble Works garage menu** (owner, 8 Dec 2026: "when you get to the rest of the
  menus and UI I want them to look just as good as the new garage UI"). The aim is a AAA studio's menus, not
  "vibe coded" ones. The reference is `src/client/GarageMenu.luau`; see [[Tuning Garage]]. What makes it work:
  - a dark, solid header banner with the title in heavy italic caps, an orange accent line and a small subtitle;
  - a page bar with a breadcrumb ("EXTRAS / UNDERGLOW") and a counter ("3 / 13");
  - flat dark rows, the focused row solid white with dark bold text, and a right-hand value column (price with
    a coin, OWNED, or a tick);
  - colour chips, pips for levels, a details box under the list, and a coins pill top-right;
  - button hints that match the input (keys, gamepad or touch), and full keyboard and gamepad control;
  - restrained motion: slides and fades on Quint easing, no bouncing; plus cinematic touches where they earn it
    (letterbox bars, a dark-band title card, camera moves);
  - readable over anything: white text always sits on a dark band or panel, never straight on the 3D world.
  Every screen gets this treatment in step 10 (UI v2): HUD, job board, result screen, Store, Dex, Daily,
  Settings, leaderboards, career and company. Check each screen in Play on PC and phone sizes before calling it done.
- The older kit in `Ui.luau`: Fredoka One, a thick dark outline on text and panels (UIStroke 2-3 px), chunky rounded
  buttons, ribbon headers with the logo, bouncy pop-ins (Back easing, 0.15-0.25 s), and the blur behind menus.
- **Icons are rendered in Blender** from the same models, never drawn flat.
- Big tap targets (at least 44 px on phones) and nothing important along the bottom edge.
- The reserved colours above apply to UI too.

## Effects
- **Crashes:** a dust burst, sparks and stars, a short camera shake, and a quarter-second of slow motion on the big
  ones. Then the ragdoll does the comedy.
- **Speed:** speed lines and wind past 80% of top speed; a boost adds flames and a camera kick.
- **Money:** coins pop out in arcs and fly to the counter; gold sparkle on golden parcels.
- **Tier-up:** the hangar door opens, the new vehicle rolls out under a spotlight, and confetti.
- **Wear effects:** the moped's smoke puffs (a ParticleEmitter: dark lumpy puffs, the render's clusters show the
  shape), drips and sparks on damaged vehicles.
- **Budget:** effects never hide the road or the parcel. Phone quality mode halves particle counts.

## Sound (the full redo)
The synthesised beeps are gone for good (the owner called them "ear rape"):
- **Engines:** one per vehicle class, recorded or licensed and pitched by speed. The moped coughs and backfires; the
  helicopter thumps.
- **Crashes:** soft cartoon impacts with real thuds, not harsh clips.
- **UI:** soft, satisfying pops and clicks.
- **Music:** one relaxed track per place (upbeat for Hubtown, sea shanty flavour for Port City, and so on).
- **Mix:** music quieter than effects, nothing harsh or piercing, and a slider for each.
- **Source:** Roblox's licensed audio library (cleared for use in experiences) or recordings, subject to the owner's
  choice. Every sound is listened to before it ships.

## What the renders show
- **Moped (tier 1):** coral paint, rust coming through, a taped crack in the leg shield and a taped-up headlight, a
  teal fender off another bike, a drooping mirror and a snapped one, a torn seat with foam and tape, a rusty muffler
  with smoke, and a box tied on with red bungee cords with an L-plate.
- **Cargo helicopter (tier 6):**
  - a chunky two-tone cabin with a white belt line and a framed windscreen
  - side windows, and a door with a big badge
  - sponsons with striped caps and fat tyres
  - an engine deck with stacks and a beacon
  - a striped tail boom with a shrouded tail rotor
  - four thick red-tipped blades
  - a spreader bar holding a FRAGILE crate
  - v3, modelled on a real light helicopter (the AS350): teardrop pod, bubble windscreen, slim boom, skids. The owner rejected v1 (an egg) and v2 (a boxy nose).
- **District:** an Old Town street built from today's kit, with buildings recoloured as in game, and the moped, the
  van and the helicopter at scale.

Linked: [[Master Plan]], [[Design Bible]], [[Art Pipeline]], [[Audio]]

## The menu kit (22 Dec 2026)

`Ui.luau` carries the tuning garage look everywhere: near-black panels, hairline borders, corners of 6 or less, Gotham heavy
italic headings, one accent line. HUD rule: while riding, only what matters to the ride (MENU and RESET, job card, twists).
