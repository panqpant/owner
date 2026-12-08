---
tags: [plan, world]
status: draft 2, every mainland town (8 Dec 2026)
---
# Street Plans (step 8)

Street-level layouts of every mainland town, zoomed in from the [[World Map]]. Drawn by
`art/map/street_plan.py` (`python art/map/street_plan.py [hubs|downtown|port_city|old_town|...]`, run from
`ragdoll-couriers/`; no arguments draws every sheet).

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
| Downtown and Hubtown Hub | 146 | 28 | 27 | 0 | 16 |
| Port City and Harbour Hub | 54 | 0 (+ helipad) | 21 | 12 | 15 |
| Pinecrest and Ridge Hub | 53 | 0 (+ helipad) | 0 | 0 | 6 |
| Old Town | 97 | 0 | 0 | 0 | 13 |
| Suburbs | 77 | 0 | 0 | 0 | 12 |
| Business Park | 39 | 2 (+ helipad) | 0 | 0 | 6 |
| Industrial Estate | 26 | 0 | 0 | 26 | 6 |
| Millbrook | 28 | 0 | 0 | 0 | 2 |
| Gullhaven | 38 | 0 | 1 (+ quay) | 0 | 3 |
| Dust Creek | 14 | 0 | 0 | 0 | 2 |
| Beach and Theme Park | 43 | 0 | 1 (+ pier) | 0 | 6 |
| Snowpeak Village | 15 | 0 | 0 | 0 | 2 |
| **Total** | **630** | **30** | **50** | **38** | **89** |

"Streets" counts named streets; alleys and closes aren't in it. Order agreed with the owner (8 Dec 2026): these
plans, then the greybox, then the art, and the owner's drive test last (see [[World Map]] build order).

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

![[plan_old_town.png]]
**Old Town:** no grid. Short crooked cobbled lanes (18 studs: a van fits, two pass slowly) and alleys meet at four
squares (Clock Square, Market Place, Well Square, Church Close). Terraces stand right on the street with no gaps.
It spreads both sides of the old town lane; the ring road is its east wall.

![[plan_suburbs.png]]
**Suburbs:** Maple Avenue with loops and cul-de-sacs off it (each close ends in a turning circle), houses behind
front gardens, the park, the school and the corner shop.

![[plan_business_park.png]]
**Business Park:** offices on a loose grid behind lawns, Fountain Court, and an HQ helipad; the tallest roofs take
helicopters.

![[plan_industrial.png]]
**Industrial Estate:** sheds and yards on the works road; every unit is a loading bay. The freight yard, the
recycling plant and the chimney.

![[plan_millbrook.png]] ![[plan_gullhaven.png]] ![[plan_dust_creek.png]] ![[plan_snowpeak.png]]
**Villages:** Millbrook (two loops, village green, watermill, pub), Gullhaven (harbour street down to the quay and
slipway, lookout on the cliff), Dust Creek (motel row, diner, water tower, ranch corral), Snowpeak Village (ski lift
plaza at the cable car, chalets, the observatory above).

![[plan_beach.png]]
**Beach:** the coast road with the promenade along the sand, the pier, and the theme park gate north of the road.

## Changes to the world map made by these plans

- **Gullhaven moved to the coast.** On draft 3 it stood 700 units inland, and its boat drop was on dry land. It
  now sits on the north-west shore with its own harbour.
- **New works road** (coast road to the farm lanes) through the industrial estate, which had no road at all.
- The three hub points moved to where the plaza sits on each sheet; drive times re-measured.

## Open points

- Customs and Chandler Street cross the west motorway in Port City: build them as underpasses, not junctions.
- Port City and Pinecrest have no tall buildings, so no rooftop heli drops; Harbour helipad and Ridge Hub's pad
  cover helicopters there.
- Landmark squares are drawn axis-aligned; the build turns them to the street grain.
- Still to plan at street level: the island villages (Gull Isle, Palm Key) and the theme park's inside (a set piece).
- The end check is strict: an end must touch its junction (within 4 studs of its half-width), not stop short.
