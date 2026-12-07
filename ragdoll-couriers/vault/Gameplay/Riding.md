---
tags: [gameplay]
---
# Riding

Hover-raycast vehicles: four suspension rays, arcade grip, self-righting up to a limit. Feel presets
x vehicle stats x upgrades decide the handling.

- A green beacon marks the drop-off. The route pointer is free for everyone: a 30-stud green ribbon on the road
  from your front bumper toward the drop-off. If the drop-off is behind you, it starts at the front corner on the
  side you should turn to and runs back beside the vehicle. GPS along roads comes in [[Master Plan]] step 9.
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

Leads to: [[Delivery and Payout]] · Tuned by: [[Garage and Upgrades]]
Code: `src/client/Courier.client.luau` (driving physics), `src/shared/Handling.luau`, `src/client/Rider.client.luau`, `src/client/Traffic.client.luau`, `src/client/Pedestrians.client.luau`
