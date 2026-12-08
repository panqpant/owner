---
tags: [plans]
---
# Design Bible: the career in numbers

Step 2 of the [[Master Plan]]. Every tier, vehicle, job type, price, reward, unlock and prestige perk for the launch
game. The numbers live in `src/shared/Career.luau`; `tests/career.sim.luau` proves the pacing. Change a number there,
re-run the sim, then update this note. Steps 12-18 build the code on it.

## Pacing (the gate: passed)
`lune run tests/career.sim.luau` plays 7 simulated players from the moped to a second prestige, using the real delivery
pay chain (job board, condition, bonuses, chains, events, gifts, golden parcels). It plays one 60-minute session a day
and fails if the median player misses a target by more than 20%.

| Milestone | Target | Median (fastest-slowest) |
|---|---|---|
| Tier 2 | 15 min | 17 (15-20) |
| Tier 3 | 1 h | 68 min (41-77) |
| Tier 4 | 3 h | 204 min (137-221) |
| Tier 5 | 8 h | 514 min (470-554) |
| Tier 6 | 20 h | 1110 min (978-1227) |
| First prestige | 40 h | 2015 min (1750-2152) |
| Second prestige | faster than the first | 1612 min (1419-1660) |

Since 8 Dec 2026 the sim pays each craft for its real jobs: boat dock runs ×`BoatPay` (2), helicopter rooftop drops
×`RopeDrop.pay` (1.5), plane airdrops at their average landing (85% in the ring, half way out). That moved tier 6 and
prestige about 13% earlier, mostly the boat; still inside the gate, but with less room to spare.

Income mix in a first run: deliveries 75%, fleet away 11%, buildings 7%, fleet while playing 6%, gifts 2%. Delivering
stays the main way to earn at every tier, and the idle income never takes over.

Not in the sim yet: season coins, monthly events, passes and products (all extra on top), and the workshop's cosmetic
spending.

## Tiers
A tier opens when you reach its **level** and buy its **licence**. The licence includes the tier's first vehicle.
**Pay x** multiplies delivery pay (bigger loads, longer hauls). XP comes from the pay *before* this multiplier, so
levels don't run away at the top.

| Tier | Level | Licence | Pay x | Typical job | Place |
|---|---|---|---|---|---|
| 1 Moped Rookie | 1 | free | 1 | 45s | Hubtown |
| 2 Bike Courier | 8 | 5k | 1.3 | 45s | Hubtown |
| 3 Van Driver | 15 | 80k | 2 | 60s | Hubtown |
| 4 Depot Boss | 26 | 500k | 4 | 70s | Business Park |
| 5 Logistics Tycoon | 45 | 2.5M | 9 | 90s | Port City and Island Chain |
| 6 Sky Freight Mogul | 62 | 12M | 20 | 100s | Skyport, Snowpeak and Canyon |

**Tier-up ceremony** (step 12): a full-screen moment, the new vehicle driven out of a hangar, a free cosmetic for the
tier (a skin for its first vehicle) and a server-wide announcement. No coin reward: the licence is the goal.

## Vehicles
Every vehicle in a tier pays more than the one before it. In the sim, each one is bought before the next tier opens,
so none is dead content.

| Tier | Vehicle | Price | Level | Pay x | Short spec |
|---|---|---|---|---|---|
| 1 | Beat-up Moped | with the licence | - | 1 | Smokes, sputters, backfires; a panel falls off on hard landings. Slow, tips easily. |
| 1 | Scooter | 1.2k | 2 | 1.1 | Today's scooter. |
| 2 | E-Bike | with the licence | - | 1 | Today's e-bike: quick off the line, twitchy. |
| 2 | Cargo Bike | 6k | 11 | 1.15 | Today's cargo bike: two parcels, stable. |
| 2 | Stunt BMX | 12k | 14 | 1.25 | New: the best for stunt shortcuts and rooftop drops; small box. |
| 3 | Van | with the licence | - | 1 | Today's van: four parcels, heavy, hard to tip. |
| 3 | Box Van | 120k | 19 | 1.2 | New: big box for huge loads (pianos, sculptures). |
| 3 | Rocket Scooter | 220k | 23 | 1.35 | Today's rocket scooter: the late tier-3 prize, fastest in Hubtown. |
| 4 | Pickup Truck | with the licence | - | 1 | New: open bed, loads tie down; the depot boss's own ride. |
| 4 | Delivery Truck | 800k | 30 | 1.25 | New: box truck, the backbone of your fleet. |
| 5 | Semi with Trailer | with the licence | - | 1 | New: the trailer sways and can jack-knife. |
| 5 | Cargo Boat | 2.5M | 48 | 1.2 | New: island runs, waves rock the cargo. |
| 5 | Hovercraft | 3.5M | 52 | 1.35 | New: land and water, the shortcut machine. |
| 6 | Cargo Helicopter | with the licence | - | 1 | New: the parcel hangs on a rope and swings. |
| 6 | Snowmobile | 12M | 66 | 1.15 | New: Snowpeak's slopes and the ski jump. |
| 6 | Monster Truck | 17M | 70 | 1.25 | New: the Canyon, crushes small obstacles. |
| 6 | Cargo Plane | 26M | 75 | 1.4 | New: airdrops; owning it lets you Go Global. |

**Upgrades** (engine, suspension, brakes, padding, cargo hold) stay as they are and work on every vehicle. In step 7
they move into the workshop. Prices are unchanged: `cost x (level + 1)^2` up to level 5, about 77k for all of them.

## Job types
Each tier adds new job types; the old ones stay on the board.

| Tier | Job type | Short spec |
|---|---|---|
| 1 | Standard drop | Today's job: an item, an address, paid by condition, speed and bonuses. |
| 1 | Customer on foot | Today's: find them at the green light. |
| 1 | Two-drop, Express | Today's. |
| 2 | Rooftop drop | The address is a rooftop: find the ramp or the car-park route up. |
| 2 | Stunt shortcut | A marked jump on the route; land it for a bonus. |
| 3 | Multi-drop route | 3-5 stops in one run, paid per stop plus a route bonus. |
| 3 | Huge and fragile | Pianos, glass sculptures, aquariums: the Box Van's jobs. |
| 4 | Contracts | Deliver N of a kind before the day ends for a lump sum. |
| 4 | Fleet dispatch | Send your hired couriers on jobs (their income is below). |
| 5 | Heavy haul | A swaying trailer; tight roads and hairpins. |
| 5 | Island run | Boat between the Island Chain's docks; waves and ramps. |
| 5 | Container drop | Port City's crane loads you; a timed run to the warehouse. |
| 6 | Airdrop | Drop the parcel from the plane onto a target; closer pays more. |
| 6 | Rope delivery | The helicopter lowers a swinging parcel onto a rooftop or summit. |
| 6 | Mountain supply | Snowmobile runs up Snowpeak in storms. |
| 6 | Canyon crush | Monster truck routes over the Canyon's wrecks and jumps. |

## Fleet (tier 4 on)
- Up to 10 hired couriers (13 with the Extra Courier Slot perk). Slot n costs `150k x 2.1^(n-1)`.
- Each courier earns 150 coins a minute times the tier's fleet multiplier (tier 4: x1, tier 5: x3, tier 6: x8).
- That income comes in while you play, and at 50% while you're away, for up to 4 hours a day.
- Their vans visibly drive the streets in your colours (step 14).

## Buildings (tier 4 on)
- 12 buildings to buy and brand. Building n costs `600k x 1.9^(n-1)`.
- Each one earns `price / 2400` coins a minute while you play, so it pays itself back in 40 hours of play.
- They are a show-off and coin sink first, and income second.

## Prestige: Go Global
- **When:** tier 6, level 80 and owning the Cargo Plane. In the sim that's about 38 hours.
- **What resets:** coins, level, tier, vehicles, upgrades, fleet and buildings. You start again on the moped.
- **What's kept:** the Delivery Dex, cosmetics, badges, Global Stars and perks.
- **Fresh stamps:** first-delivery bonuses count again every run. Without this, the sim's second climb started slower
  than the first.
- **Global Stars** = company value / 15M, at least 3. Company value is everything spent on licences, vehicles, slots
  and buildings. A first run gives about 8.

| Perk | Cost | Max | Effect per point |
|---|---|---|---|
| Fast Learner | 1 | 5 | +15% XP |
| Global Pay | 1 | 10 | +15% all pay |
| Fast Track | 1 | 5 | Licences 10% cheaper |
| Head Start | 1 | 5 | 50k coins at the start of a run |
| Extra Courier Slot | 2 | 3 | +1 courier slot |

Promotion stars are cut ([[Keep Merge Cut]]). Stars already earned convert to Global Stars, one for one, when step 18
ships, so nobody loses them.

## Rewards that carry over from today
These are unchanged and in the sim:
- level rewards (100 x level)
- Dex milestones
- daily login and challenges
- playtime gifts (scaled by the tier's pay)
- golden parcels
- delivery chains
- server events

Season coins and monthly events stay as they are, on top.

## Money (fair)
Passes and products are reviewed in step 19. The rules from the plan hold: cosmetics, premium season, extra courier
slots, VIP and time skips. Never pay-to-navigate, never pay-to-tier-up.

Linked: [[Master Plan]], [[Keep Merge Cut]], [[Economy]]
