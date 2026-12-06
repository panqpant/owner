---
tags: [retention, social]
---
# Server Events

Every 8 minutes, two minutes of something for the whole server (first one 4 minutes in), announced with a
banner and shown on the HUD with a countdown between them:
- **GOLDEN HOUR**: every delivery x1.5
- **FRAGILE FRENZY**: fragile parcels x2
- **BOOM TOWN**: deliveries to one district x2
- **PARCEL RAIN**: 12 [[Golden Parcels]] drop on the Hub for a minute

Never the same kind twice in a row. The pay applies in [[Delivery and Payout]] as a bonus line.

Code: `Config.ServerEvents`, `Session.eventFor`/`eventMult`, the events loop in `Main.server.luau`;
workspace attributes EventName/EventText/EventUntil/EventNext
