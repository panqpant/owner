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
- Switching vehicles re-seats the rider, retrying for up to a second.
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
