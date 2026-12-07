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
- Bumps damage the parcel; hard tilts and impacts crash you ([[Crashes and Ragdoll]]).
- Traffic and pedestrians make the route; near misses pay a little.

Leads to: [[Delivery and Payout]] · Tuned by: [[Garage and Upgrades]]
Code: `src/client/Courier.client.luau` (driving physics), `src/shared/Handling.luau`, `src/client/Rider.client.luau`, `src/client/Traffic.client.luau`, `src/client/Pedestrians.client.luau`
