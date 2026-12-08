---
tags: [plan, world]
status: draft 1 for the owner's sign-off (8 Dec 2026)
---
# Street Plans (step 8)

Street-level layouts of the three hub towns, zoomed in from the [[World Map]]. Drawn by
`art/map/street_plan.py` (`python art/map/street_plan.py [hubs|downtown|port_city|pinecrest]`, run from
`ragdoll-couriers/`; no arguments draws all four sheets).

## How the sheets are made

- **By hand:** every street, plaza, park, quay, container yard and landmark is a placed point. Downtown and Port
  City use a slightly skewed local grid (each district its own angle); Pinecrest's streets are curves that follow
  the slope.
- **Generated:** buildings along each street side (frontage and depth per district), shrunk to fit their block,
  never on a street, plaza, the water or each other. Downtown also fills deep block middles with back buildings.
- **Checks (the script refuses to draw if one fails):** every street end meets another street, a plaza, a quay or a
  world road; nothing but piers, slipways and bridges sits in the river. World roads are joined to their junctions
  the same way the world map joins them.
- Counts on each sheet: addresses (one per building door), rooftop heli drops (12+ floors), boat drops (moorings
  every 60 studs on quays, piers, slipway) and loading bays (warehouses).

## Sheets

| Sheet | Addresses | Heli roofs | Boat drops | Loading bays | Streets |
|---|---|---|---|---|---|
| Downtown and Hubtown Hub | 137 | 37 | 27 | 0 | 16 |
| Port City and Harbour Hub | 50 | 0 (+ helipad) | 21 | 15 | 15 |
| Pinecrest and Ridge Hub | 56 | 0 (+ helipad) | 0 | 0 | 6 |

![[plan_hubs.png]]
**Hub plaza:** one 180 x 120 stud design built three times: Wobble Works garage (80 x 80, drive-in door), job
board, 6 spawn pads, vehicle spawner and a corner that differs per hub (stunt kicker at Hubtown, boat slipway at
Harbour, helipad at Ridge). Each sheet places the plaza at exactly this size.

![[plan_downtown.png]]
**Downtown:** a ring road around a skewed grid; the river runs through it with three bridges and quays both sides.
Parcel Tower Plaza, Market Gardens, a monorail with three stops, three subway entrances and the spiral car park.
Hubtown Hub sits on Hub Boulevard south of the river.

![[plan_port_city.png]]
**Port City:** the old harbour town north of the river (Harbour Road, Net Lane, Upper Town on Ropery Road above
the motorway), the drawbridge on the coast road, and the container port south of the river on a ruled grid
(cranes, yards, warehouses). Harbour Hub runs from Harbour Road down to the quay, with the slipway on it.

![[plan_pinecrest.png]]
**Pinecrest:** High Street along the slope, lanes looping uphill to the town square and the sawmill. Ridge Hub sits
between Station Road and the canyon road, with the helipad in its corner.

## Open points

- Customs and Chandler Street cross the west motorway in Port City: build them as underpasses, not junctions.
- Port City and Pinecrest have no tall buildings, so no rooftop heli drops; Harbour helipad and Ridge Hub's pad
  cover helicopters there.
- Landmark squares are drawn axis-aligned; the build turns them to the street grain.
- Still to plan at street level: Old Town, Suburbs, the business park, Millbrook, Dust Creek and Gullhaven.
