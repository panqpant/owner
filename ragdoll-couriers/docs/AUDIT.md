# Ragdoll Couriers: launch audit (30 Nov 2026, first real Studio session)

Judged as a player would see it, not "does the code run". The systems are deep (streaks, Dex, season, co-op,
events, promotions); what is weak is everything a player meets in the first five minutes. Roblox's Home
ranking weighs play-through, first-play bounce (leaving within 1-3 minutes) and return days most, so the
first five minutes decide whether anything else gets seen.

## P0: the game is half-dressed (do before anything else)
1. **Silent.** All 14 sound ids are empty, so there's no music, no engine, no coin chime, no crash: the
   built-in fallbacks are thin. Sound is most of what makes a crash funny and a payout feel good.
   *Fix:* upload `art/export/audio/*.ogg`, paste the ids into `Config.Sounds`.
2. **Menus are lettered tiles.** No item pictures, no UI icons ("logos"): every card is a grey letter.
   *Fix:* upload the 55 item sheets and 35 UI icons, paste the ids into `ItemIcons` / `UiIcons`.
3. **Default sky, blank signs.** 60 decals (shop signs, billboards, posters) and the skybox aren't uploaded.
   *Fix:* upload `art/export/textures` + `sky`, fill `DecalIds`, rebuild with the `"day"` mood.

## P1: the first minute
4. **The job board opens over the world at spawn.** A new player's first view is a menu, not the city.
   *Fix:* first spawn shows the city for a beat with the scooter and the ramp ahead, then a compact job card;
   the full board only after the first delivery.
5. **Camera starts facing the rider.** *Fix:* put the camera behind the vehicle on every (re)spawn.
6. **The drop-off pillar wasn't visible** in my test rides. *Fix:* check the beam (width, transparency,
   distance) and make it unmistakable from anywhere: it's the player's only compass.
7. **No sense of speed.** Riding at 55 studs/s across wide plazas feels slow. *Fix:* speed lines / wind,
   stronger FOV kick, engine pitch with speed (once sound exists), camera lower and closer at speed.

## P2: looks
8. **Vehicles look basic** (owner: "terrible"). Blocky low-poly with flat colours. *Fix:* remodel the five
   vehicles in Blender with more shape (rounded body panels, chrome, lights that glow, a rider seat that
   fits) and give each a distinct silhouette. Needs Blender on this PC.
9. **Menus look plain.** Cream boxes on a dark tint. *Fix:* one visual pass on `Ui.luau` (the style kit):
   item art on every card, rarity-coloured card backs with a sheen, bigger headers with an icon, buttons
   with depth, open/close animation, sound on every press. Done in the kit, so every screen changes at once.
10. **Store says "Coming soon!"** until the passes and products exist. Hide the STORE button until then
    rather than show an empty screen.

## P3: is it fun for 30 minutes?
11. **Rides are samey.** A to B on wide roads, little in the way. The comedy (ragdoll) needs things to
    crash into on purpose. *Fix candidates (our own mechanics, not borrowed):* parcel-specific trouble
    (a live chicken that flaps loose, a fish tank that sloshes and spills on hard turns, balloons that
    lift the scooter on jumps), short-cut ramps placed on the obvious lines between districts, and
    moving hazards on the busiest routes.
12. **Payout moment is small.** The Delivered screen is a panel of numbers. *Fix:* a short sequence:
    parcel lands on the doorstep, customer reaction, condition stamp, coins burst, then the breakdown.
13. **Nothing pulls you back tomorrow except the streak.** *Fix:* a visible "tomorrow" teaser on leaving
    (tomorrow's featured item, the next season tier), and notifications once published.

## P4: before shipping
14. Phone pass (text sizes, button grid) - left to the very end on purpose.
15. Memory: Studio reports ~3.4 GB for server + client + editor together; measure the client alone on a
    real device before cutting anything.

## Fixed this session
Driving, HUD loading, menu X under the player list, map decode, duplicate Body, spawn crash, world turned
180 degrees, palette UVs, camera not following, camera jammed at the head, join board distances,
bought coins on leaderboards, "1 DAYS".
