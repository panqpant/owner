---
tags: [gameplay]
---
# Riding

Hover-raycast vehicles: four suspension rays, arcade grip, self-righting up to a limit. Feel presets
x vehicle stats x upgrades decide the handling.

- **Directions** (23 Dec 2026): green dashes on the road, about 230 studs ahead, and a green line on both maps show the way
  by road. Before this the line pointed straight at the drop-off, through buildings. `world_graph.py` turns the plan's
  roads into one network (`WorldGraph.luau`; re-run it after any road change), `Route.luau` finds the quickest way (about
  1 ms) and `Directions.luau` draws it. Boats and aircraft keep the plain pointer. A green beacon marks the drop-off.
- **Handbrake:** Space, R1 or SLIDE. The back lets go and it swings round (`Config.Slide`). A corner taken well keeps its
  speed, but never adds any: this isn't a boost.
- On the gas it turns even at a standstill, so a nose against a wall isn't a trap.
- The camera stays out of buildings, rising over the rider when there's a wall right behind.
- Measured with a test driver on the Moped, ordinary jobs: average 41 studs/s before, 51 after.
- Parking: with no input, slow sliding is eased out and the vehicle is held where it stopped, using gentle pulls in
  flat world directions only. Measured: 0.000 drift and 0.000° spin over 10 s. A hard pull along the tilted body
  made it shake.
- The rider is weightless while seated, so their weight doesn't tip the nose (the Van pitched 5° before this).
- The imported model is placed by a wheel onto the spec's wheel. All five vehicles measure a wheel gap of
  0.07–0.10 studs at rest, where the Van used to float at 0.36.
- Switching vehicles re-seats the rider, retrying for up to a second. The rider is moved onto the new seat before
  sitting (the exact SeatWeld spot, root 1.5 + half the seat above it). Without this, switching from the Delivery
  Truck left the rider standing 2 studs lower and the client pulled the E-Bike 2 studs into the road. Measured after
  the fix, cycling 10 switches: every vehicle sits the same as from a fresh start.
- **Ramps and air** (`Config.Air`): leaving the top of a part named `Ramp` adds 0.6 × ground speed of upward speed,
  gravity is 30% in the air, and a level landing falls no faster than 12 studs/s so it doesn't trip the crash check.
  With fewer than 4 suspension rays touching, the springs push through the centre of mass (they used to flip the
  nose down at the lip). Air righting is now firmly damped. Measured on the Hub ramp: 1.1 s of air, 8.4 studs above
  the lip, lands upright (before: about 0.5 s, often a nose-dive). Throttle up a slope gets a climb assist.
- **Step 5 rides, measured in Play (7 Dec 2026):**
  - Pickup: 83 studs/s top, never tipped.
  - Snowmobile: 90 studs/s top, upright, the sled trails behind.
  - Semi: the trailer swings to 74° in a hard turn and straightens back to 2°, with no spin-out or flip.
  - Monster Truck: flattened 7 cars in 640 studs at up to 86 studs/s, still seated.
  - Exhaust smoke shows on the Moped and on the big rigs' stacks.
  - Wheel gaps at rest: Monster Truck 0.1; Semi rear −0.4, because the trailer loads the tractor's rear springs.
- **Camera for big vehicles:** while seated, the minimum zoom is 0.8 × the vehicle's bounding-box size (so about 19
  studs for the Monster Truck and 30 for the Semi). At Roblox's default 12.5 the camera sat inside the truck's cab
  and you couldn't see the road. The bikes work out below 12.5, so they keep the player's own zoom.
- Stunt ramps have a 7-stud back wall: drive into one from behind and you stop dead.
- **Auto-reset:** flipped (up vector below 0.5), slower than 10 studs/s and not ragdolled for 1.5 s
  (`Config.AutoResetSeconds`): the client sends `Reset` and the server stands the vehicle back up.
- **Beat-up Moped** (step 5, tier 1's start from step 12): the Style Bible hero with an open cardboard crate the
  Scooter's size, so it carries what the Scooter carries. Slower (0.85 speed), tips easier (0.7 upright) and throws
  you off sooner (0.85 crash resist), all tested. The crate sits 0.24 studs behind the rider's back (measured in Play);
  the first build had them 0.11 studs inside it. Not in the Garage until step 12; ride it with RIDE NEXT ([[Test Panel]]).
- **Stunt BMX** (step 5, tier 2): lime frame, tall riser bars with a crossbar pad, a gyro, four pegs, a race plate
  and a courier box the E-Bike's size (it carries E-Bike parcels). Faster than the E-Bike (1.15 speed, 1.35 accel),
  sharper (1.25 turn) and survives harder landings (1.2 crash resist), all tested. Box 0.24 studs behind the rider's
  back and wheels on the ground (0.04 gap), measured in Play. Engine sound waits for the owner ([[Audio]]).
- Bumps damage the parcel; hard tilts and impacts crash you ([[Crashes and Ragdoll]]).
- Traffic and pedestrians make the route; near misses pay a little.
- **Pedestrians are real Roblox avatars** (7 Dec 2026, owner: "actual roblox avatars").
  - Where they come from: `server/Services/Avatars` builds R15 rigs into `ReplicatedStorage.PedAvatars` from the
    players in the server plus random Roblox users (`Config.PedAvatars`: 16 random, at most 24 looks; ids that
    don't exist are skipped). In Play, 16 built within about 20 s.
  - On the client: each ped is a clone with an anchored root, walking with Roblox's default R15 walk and idle
    animations. The walk cycle's speed matches the walking pace (8 studs/s per cycle).
  - Customers and thieves pick their avatar from the server's actor id, so every player sees the same person.
  - Hitting one swaps their joints for ball sockets and they fly off limp (checked in Play), then fade out.
  - Spawning waits until 6 looks are ready (at most 15 s), so the first crowd isn't all copies of you.
  - With no web access, the Blender people (or blocks) still stand in.
  - This is an exception to the "all art in Blender" rule, at the owner's request (like the bacon hair).
- **Big avatars fit every step 5 vehicle** (measured in Play at the largest standard size: height 1.05, width
  1.0, head 1.0). Everyone seats, and the torso clears the cargo box by 0.30 (Moped) to 7.97 (Snowmobile) studs.
  The head and hats sit below the roof top on every cab: 0.49 Pickup, 0.55 Monster Truck, 0.89 Delivery Truck,
  0.95 Semi, 1.5 Box Van. Not tested: Rthro-style tall bodies.
- **Big avatars fit every step 6 craft** (8 Dec 2026, same scales, checked by eye from close side views, with the
  hull see-through and the arms painted red; rays can't measure these, because the visible meshes aren't queryable).
  - Boat: open helm, head clear.
  - Helicopter and plane: inside the shell, nothing showing through.
  - Hovercraft: needed a fix (version 30). The shoulders showed through the cabin roof beside the wheelhouse. The
    wheelhouse was widened (half-width 1.6 → 2.4) and the seat lowered 0.6; now clean on both sides, with the head
    inside the wheelhouse.
  - The helicopter's windscreen renders opaque, so you can't see the pilot from outside.
- **Water and air (step 6, ridden in Play 7 Dec 2026).** Body's `Medium` attribute decides what the rays stand on:
  ground vehicles ignore the Water parts (drive off the quay and you sink), boats see only the water, the hovercraft
  both.
  - **Cargo Boat:** launched at the slipway off the Docks quay. It floats at y −0.3 and rocks: each ray's rest height
    swings with `Config.Waves`. The rays start 6 studs above the hull, because a ray that starts under the water's
    top face never hits it (the first boat sank to the seabed). Boats only get jobs at the 8 quay addresses within
    100 studs of open sea (`World.docks`). The drop circle sits on the water by the wall. Boat jobs pay ×2
    (`Config.BoatPay`, version 29). The quay is close to the slipway, so on distance alone they paid 48–366, less than
    a scooter. Checked on the board: a 450-base amp at 85 m now offers 554, where before it was 277.
  - **Hovercraft:** spawns wherever you are, drives up the beach from the sea (56 studs/s, upright).
  - **Cargo Helicopter** (`Config.Flight`): hold up to lift off, then it cruises at about 73 studs/s and stops when
    you let go. The crate hangs about 10 studs below on a rope and swings. It lands when two skid rays touch (on a
    hillside all four never did, and it hovered).
  - **Cargo Plane:** take-off at 50 studs/s plus up; climbed to 113 at 109 studs/s, dived down and touched down on
    grass upright. There is no runway yet (the airfield is step 8). From the depot it rolls into the Hub fountain,
    and on the quay road its 27-stud wings hit the gantry cranes. The Docks spine (x −560) works.
  - Deliveries count only within `Config.DropHeight` (25) of the circle's height. No stunt scoring in the air.
  - **Rooftop drops** (helicopter jobs, `Config.RopeDrop`, version 31): every helicopter job goes to the middle of
    a flat roof near an address, at least 15 studs above its street (`World.rooftops`: 119 of 1,020 addresses,
    mostly Downtown offices and apartments; pitched roofs don't count). Hover in the beam and lower the crate onto
    the light; it delivers when the crate is within 6 studs of the roof while the helicopter is still 5 or more
    studs above it, so landing on the roof doesn't count. Pays ×1.5. Delivered in Play from 45 studs up at 100%.
    The first scan looked for flat spots around the address, but they landed on roof edges and only 2 passed; now
    it tests the middle of the building the ray hit.
  - **Helicopter altitude hold:** the crate is its own body on the rope, and its weight dragged the helicopter
    into a steady sink with nothing pressed (it settled onto the street). The climb speed now eases from the last
    commanded value instead of the measured one.
  - **Airdrops** (plane jobs, `Config.Airdrop`): fly over the 120-stud ring and press F (DROP on phones, X on a
    gamepad), at least 30 studs above it. The parcel leaves through the belly and parachutes down at 18 studs/s,
    drifting on with the plane's speed (losing 60% of it a second, so lead the ring by roughly a second at
    cruise). The camera follows it down ("PARCEL AWAY!") and comes back to the plane when it lands. Inside the
    ring it delivers with up to +100% at the centre ("Bullseye" from 85%, else "On target"); outside it, or on a
    roof, the parcel is lost. Two runs in Play: +65% and +70%. The ring and a solid bullseye are drawn on the
    client, because the server's zone part hadn't streamed in that far up (only the beam showed).
  - A locked offer on a boat, helicopter or plane ("TAKE: VAN") is a plain street job: picking it switches you
    into a street vehicle. Before, it kept the dock target and the boat pay.
  - **The world's edge** (`Config.Edge`, 1,350 studs from the centre): you can't go further out, and the nose swings
    back in. A boat sailed straight off the end of the sea before this.
  - Rotors, fans and props are `Turn_` Motor6Ds that spin up while seated (Rider.client).
  - The camera starts further back and higher for big craft (1.1 × length, 1.4 × height): level with the
    hovercraft's ducts, you couldn't see the rider.

- Off a ramp the nose used to swing up to 89° (the parcel dragged the tail down); stronger righting in the air lands it flat.

Leads to: [[Delivery and Payout]], [[Smashing]] · Tuned by: [[Garage and Upgrades]]
Code: `src/client/Courier.client.luau` (driving physics), `src/shared/Handling.luau`, `src/client/Rider.client.luau`, `src/client/Traffic.client.luau`, `src/client/Pedestrians.client.luau`

## Hopping up hills (fixed 23 Dec 2026)
`Climb.luau` helps a vehicle over a kerb. It took any uphill road for a kerb on long vehicles, so the Snowmobile hopped its way up hills and hurt
the parcel (54-67 false hops in 470 studs; the Van had 4). It now needs a sudden rise: 0.6 studs within 1.2. Five Snowmobile and two Delivery
Truck runs on mountain roads afterwards: no hits, no wipeouts.
