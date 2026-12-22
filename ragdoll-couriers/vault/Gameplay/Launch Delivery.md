---
tags: [gameplay]
---
# Launch Delivery

The ragdoll is the move, not the punishment. Near the drop-off at speed, **F** (LAUNCH on phones, X on a gamepad) throws the
rider off, hugging the parcel, head first. Steer in the air, land on the rings.

- Rings (`Config.Slam`): BULLSEYE +80%, NAILED IT +50%, SPLAT +30%, plus up to +30% for a long flight.
- A miss costs the parcel 15% (less with Padding) and counts as a crash. The tumble after landing never hurts it.
- The marker and arc show where you'd land; the prompt turns green when it's on the rings. Gravity is gentler in flight.
- Any land or water vehicle, `address` jobs only. Aircraft keep their own drops.
- Code: `src/shared/Slam.luau` (flight maths, spec), `src/client/Slam.client.luau`, `launchSlam`/`landSlam` in Main.server.
  The landing spot is the client's word, checked by `Slam.possible`.

Linked: [[Crashes and Ragdoll]], [[Delivery and Payout]], [[Job Twists]]
