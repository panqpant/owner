---
tags: [progression]
---
# Garage and Upgrades

5 vehicles (Scooter, E-Bike, Cargo Bike, Van, Rocket Scooter) bought with [[Coins]] at a level;
5 upgrades (engine, suspension, brakes, padding, cargo hold; they work on every vehicle). Paint, finishes and
looks are in the [[Tuning Garage]] (Wobble Works at the Hub) since 8 Dec 2026; the Garage menu points there.

**Looks (v2, 6 Dec 2026):** chunky toy shapes in each vehicle's colour (Scooter red, E-Bike blue,
Cargo Bike green, Van orange, Rocket purple), cream trims, and a branded courier box with the round
parcel badge. Extras: e-bike front basket, cargo-bike safety flag, van roof sign and beacons, striped
rockets with flames. Physics points are unchanged from v1, so handling is the same.
Model: `art/assets/vehicles.py` · Previews: `art/previews/_vehicles.png`

Affects: [[Riding]], which items you can carry ([[Job Board]])
Code: `Config.Vehicles`, `Config.Upgrades`, `Config.Paints`, `src/client/Menus.luau` (showGarage), `src/server/Services/Vehicles.luau`
