---
tags: [gameplay]
---
# Riding

Hover-raycast vehicles: four suspension rays, arcade grip, self-righting up to a limit. Feel presets
x vehicle stats x upgrades decide the handling.

- A green beacon marks the drop-off and a guide line runs from you to it, free for everyone (GPS along roads: [[Master Plan]] step 9).
- Bumps damage the parcel; hard tilts and impacts crash you ([[Crashes and Ragdoll]]).
- Traffic and pedestrians make the route; near misses pay a little.

Leads to: [[Delivery and Payout]] · Tuned by: [[Garage and Upgrades]]
Code: `src/client/Courier.client.luau` (driving physics), `src/shared/Handling.luau`, `src/client/Rider.client.luau`, `src/client/Traffic.client.luau`, `src/client/Pedestrians.client.luau`
