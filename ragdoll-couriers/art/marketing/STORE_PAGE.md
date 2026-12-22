# Store page (Creator Dashboard → your experience → Basic info / Thumbnails)

## Title (50 characters max)
Use the update tag while it's true, and change it with each event:

    🎄 Mailed It!

Later: `[UPDATE] Mailed It!`, `🎃 Mailed It!` (Spooky Season, October). Keep "Mailed It!" in every version: it's what
people search for once they've heard of it.

## Description (1,000 characters max; this is 808)

    YOU are the delivery! 📦💥 Ride at full speed, throw yourself off and land on the target, parcel in your arms.

    🎯 LAUNCH: aim, let go, steer in the air. Hit the middle for a BULLSEYE.
    🎲 No two jobs the same: lit fuses, greasy boxes, parcels that are alive...
    🚐 17 vehicles, from a beat-up moped to a cargo plane, each with its own upgrades.
    🏢 Build a company: hire 24 couriers, rescue them when they break down, buy landmarks and fly your flag over them.
    🌍 Go global: sell up and start again in a new city with new rules.
    💎 14,000 parcels to collect, from Common to MYTHIC.
    👥 Better with friends: +10% pay for each one in your server.
    🎄 HOLIDAY RUSH: Christmas parcels pay double all December!

    Use code LAUNCH for 500 free coins!

    Controls: WASD to ride, F to launch, R to reset. Phones and gamepads work too.

Notes:
- Every line is true in the game today (checked against the code). Keep it that way: misleading pages get
  reported, and players who feel tricked leave fast, which hurts recommendations.
- The search words players use are in there naturally: delivery, deliver, scooter, crash,
  city, codes.
- Change the code line whenever you post a new code (`Config.Codes`).

## Genre
**Simulation**, subgenre **Vehicle Sim** (or the closest the Dashboard offers). Not "Obby": players who
search obbies won't stay, and Roblox's recommendations judge you on whether they stay.

## Maturity questionnaire
Answer honestly. Expected result: **Minimal** or **Mild**. There's no blood or gore (ragdolls just tumble),
no realistic violence, no gambling with Robux beyond the Mystery Crate, whose odds are shown in the Store,
as Roblox requires. Check the questionnaire's wording on paid random items, and answer that part exactly.

## Icon (with an A/B test)
Main icon: `art/export/marketing/icon.png`. Alternatives for Roblox's icon and thumbnail testing
(Creator Dashboard → your experience → Thumbnails/Icon → Experiments, where your account has it):
- `icon_b.png`: blue starburst, a flying cardboard parcel. It says "delivery" at a glance, and cool colours stand out among the orange icons.
- `icon_c.png`: purple starburst, flying Legendary dragon egg. It plays on the rare-item hook.

All three use the same courier and face, so the game keeps one identity whichever wins. Run each pair for
at least a few days (roughly 1,000+ impressions each) before deciding. Keep the one with the higher
play rate, not the most clicks.

To rebuild: `python marketing/build_poster_icon.py` (main) and `python marketing/build_poster_icon.py b c`.

## Thumbnails (in this order: the first one does most of the work)
1. `thumb_ramp_crash_title.png`: the crash, with the logo
2. `thumb_legendary_title.png`: confetti and the trophy (the collecting/rarity hook)
3. `thumb_oldtown_fishtank.png`: a fragile parcel mid-crash in Old Town
4. `thumb_skeleton_jump.png`: big air off the construction site
5. `thumb_docks.png`: the chicken
6. `thumb_mountain.png`: the mountain road (the city is big)
7. `thumb_causeway_sunset.png`: a calm sunset ride
8. `thumb_piano.png`: the piano drop

Later: replace 3–8 with real in-game screenshots once it's in Studio. Real screenshots build trust, and
the thumbnails should match what players see in the first minute.
