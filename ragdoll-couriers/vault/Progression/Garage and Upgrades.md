---
tags: [progression]
---
# Garage and Upgrades

`src/client/GarageScreen.luau`; numbers in `src/shared/Career.luau`; rules in `src/shared/Shop.luau`.

- **All 17 vehicles**, in six tiers. A **licence** (level + coins) opens a tier and includes its first vehicle.
- **Pay goes with what you ride:** tier pay x the vehicle's own. XP comes from the pay before that.
- **Upgrades belong to one vehicle** (engine, tyres, suspension, brakes, padding, cargo; boats and aircraft have fewer), five
  levels each, dearer up the tiers. Old saves (v2 to v3) kept their levels on every vehicle they owned.
- **Loaner of the day:** one vehicle from tier 3 up is free for everyone, a different one each day. It pays like a good vehicle
  of your own tier (`Career.payFor`), so it can't buy the career.
- New players start on the Beat-up Moped.

Linked: [[Economy]], [[Tuning Garage]], [[Skills and Mastery]]
