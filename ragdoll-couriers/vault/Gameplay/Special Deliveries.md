---
tags: [gameplay]
---
# Special Deliveries

Something wants the parcel back, and it chases you the whole way. After the 10th delivery, then one board in four, the first
street job on the [[Job Board]] turns into one. It's always the best-paid job on the board that you can take.

| Parcel | Chaser | How to beat it |
|---|---|---|
| Dragon Egg | Its mother flies ahead, looking back, and spits fire | Swerve out of the red rings |
| Golden Goose | A 32-stud goose runs behind, leaps ahead of you and pecks | Don't slow down |
| Meteorite | More meteors | Weave |
| UFO | It waits out in front, then its beam slides back at you, slower than you can ride | Outrun the green |

- **Every attack warns first**: a ring fills up on the ground, then it lands. Nothing speeds up because you're winning.
- **Stars**: 3 untouched (+50%), 2 for one or two hits (+20%), else 1. The best is saved (`profile.hunts`) and shown on the card.
- New players meet all four in order; after that it's whichever has the fewest stars.
- Paid as the parcel it replaced, not as a Rare or better, or a first Dragon Egg would be worth ten jobs.
- Hits never take the parcel below 40% (`Hunts.floor`), so a rough first chase still pays; crashes still can.
- Hits knock you about but stay under the crash threshold. Everyone sees everyone's chaser; only yours attacks.
- The rider's own client reports hits, so a cheat could keep three stars. Fine for now; see the comment on `onHuntHit`.

Test it: workspace attribute `TestHunt` = "Dragon", "Goose", "Meteor" or "Ufo" (Studio only) puts it on every board.
Models: `art/assets/monsters.py` makes the FBX and `MonsterSpecs.luau`; in Studio they're `ReplicatedStorage.Monsters`.

Code: `src/shared/Hunts.luau` (rules, spec), `src/client/Hunts.client.luau`, `src/client/Monsters.luau` (posing, rings, bangs),
`onHuntHit` and `makeOffers` in Main.server
Linked: [[Job Board]], [[Delivery and Payout]], [[Server Events]], [[Smashing]], [[Oddities]]
