---
tags: [progression]
---
# Your Company

Opens with the Depot Boss licence (tier 4, about 68 minutes in). Rules in `src/shared/Company.luau` (spec: `company.spec`), live
side in `src/server/Services/CompanyServer.luau`, screen in `src/client/CompanyScreen.luau`, the world in `Company.client.luau`.

## Couriers
- 24 characters (portraits: `art/marketing/build_crew.py`), nine traits. Three look for work at a time; you see who they are and
  what they cost before hiring. Nothing is random or paid for with Robux.
- Each drives a vehicle you own and aren't riding. Better vehicle, its upgrades, their level and their trait set their pay.
- They pay in with every delivery, and at half pay for up to 4 hours while you're away.
- Their vans are cars of the normal traffic, repainted on every screen (`Traffic.client`). Honk at your own for a bonus.
- **Breakdowns:** every 7 to 11 minutes one gets stuck. The next board has a RESCUE job: reach them, take the parcel, finish the
  drop, x2 pay. Left alone, they sort it out in 8 minutes.

## Landmarks
- 12 real places, each with its own perk and fast travel. Your flag flies there; if several players own one, the biggest
  company's does.

## Going global
- Needs level 60 and the Cargo Plane. Sells coins, level, vehicles, couriers and landmarks for Global Stars; keeps skills, mastery,
  the Dex, Overtime and paint.
- You pick one of three markets for the next run, and each changes its rules (Pedalgrad: bikes pay x3; Boomburg: launches x2.5).
- Stars buy perks for good. Fame never runs out. Old promotion stars became Global Stars one for one (save v4).

Linked: [[Garage and Upgrades]], [[Skills and Mastery]], [[Launch Delivery]], [[Economy]]
