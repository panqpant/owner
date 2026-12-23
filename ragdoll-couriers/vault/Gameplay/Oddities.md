---
tags: [gameplay]
---
# Oddities

Something daft turns up on your road: 36 of them, on about one delivery in ten (the owner's number). They're there for variety. The ride comes
first, so nothing here is solid, nothing hurts the parcel, and missing one costs nothing.

| Way to play | Which | Paid for |
|---|---|---|
| Ram it | piñata, piggy bank, wedding cake, gumballs, watermelon, snowman, pumpkin, present | hitting it |
| Catch it | treasure chest, golden goose, butler, turkey, robot vacuum, lobster, hot dog | catching it: it runs at 68% of your best speed |
| Dodge it | basketball, beach ball, cheese, disco ball, globe, football | not being hit |
| Don't hit them | ducks, penguins, gnomes, tortoises, cows, robot dogs | a clean pass; less for each one hit |
| Grab them | donuts, teddies, tacos, burgers, dinos | catching 8 |
| Ride under it | sofa, piano, hot tub, a cow and a UFO | passing under |

- **When**: from the 4th delivery. The 1 in 10 is rolled on every job and waits for the next one that suits: 700 studs of road or
  more, on land, and no express, chase, rescue, tight clock or overtime.
- **Which**: three times in four, one they haven't met.
- **Pay**: 60 coins x tier pay, x3 the first time ("NEW SURPRISE · 5 of 36 found"). Saved in `profile.oddities`.
- It waits for a straight bit of the way ahead, and plays on your own screen only.
- How well it went is the client's word: capped, once a job, never big. See the comment in Main.server.

Add one: a line in `Oddities.list` with any model from CityAssets. A model that faces right goes in `SIDEWAYS` in the client.
Test it: workspace attribute `TestOddity` = an id (Studio only) puts it on every street job. Clear it before saving.

Code: `src/shared/Oddities.luau` (rules, spec), `src/client/Oddities.client.luau`, `begin job` and `"Oddity"` in Main.server,
models copied by `Secrets.server.luau`
Linked: [[Special Deliveries]], [[Smashing]], [[Road Events and Secrets]], [[Job Board]]
