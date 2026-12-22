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

**Hot Contracts** are every other event: everyone races their own next delivery, best pace against the distance wins. Podium
coins scale with tier and with how many finish (`Config.Contract`). The rest rotate as before.

**GIANT GOOSE** is the first event in every server, then one in four. A 90-stud goose walks up and down Hub Boulevard. Ram its
feet at speed: each hit takes off your speed in health (330, plus 260 for each other courier). It stomps every 6 seconds; the
ring shows where. Down it goes, into 14 golden parcels, and everyone who rammed it is paid by damage done.
Where it is comes from the server's clock (`Hunts.walk`), so nothing is sent while it walks.
Code: `Hunts.Goose`, `src/client/Goose.client.luau`, `gooseIn`/`onRam` in Main.server. F2 panel: GIANT GOOSE.
