---
tags: [gameplay]
---
# Job Board

The 3 (or 4 with the +1 Job Offer pass) cards you pick from. Each offer is one item, an address or a
customer on foot, a distance and a price. Locked offers say which vehicle they need.

- Offers are rolled near you, from the districts your level has opened ([[Districts]]).
- Special offers: EXPRESS (beat a tighter par), 2 DROPS, featured object of the day (x3), event items.
- A brand-new player's first job is always a plain Pillow past the Hub ramp ([[Tutorial]]).
- NEW JOBS reroll, with a cooldown.
- Taking a job plays the **reveal**: the item big in its rarity colour, NEW! if it isn't in your
  [[Delivery Dex]] yet, rays and confetti for rarer parcels. Tap to skip. (`reveal` in `Courier.client.luau`)

Feeds: [[Riding]] · Rolls from: [[Items and Rarity]] · Pay from: [[Economy]]
Code: `src/server/Main.server.luau` (makeOffers, startJob), `src/shared/Offers.luau`, board UI in `src/client/Courier.client.luau` (showBoard)
