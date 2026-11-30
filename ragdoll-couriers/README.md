# Ragdoll Couriers: kill test

**First time in Studio? Follow [LAUNCH_CHECKLIST.md](LAUNCH_CHECKLIST.md).**

**What top Roblox developers advise, checked item by item: [ADVICE_CHECKLIST.md](ADVICE_CHECKLIST.md).**

The week-1 test from the plan (`docs/`): does riding a wobbly scooter with a fragile parcel feel fun on a
phone? If not, we switch to Flip It before building anything else.

## What's in it
- A test road from the **Depot** to **42 Fragile Lane**: speed bumps, loose crates, a ramp, cobbles, a narrow
  alley and a hill.
- A scooter with a cargo box. The parcel shifts around inside it.
- Crash into something or land badly and you ragdoll off; you're back on the scooter in under 2 seconds.
- Parcels cycle: Pillow → TV → Vase → Fish Tank. Pay = parcel value × condition, +20% if fast, +25% if you didn't crash.
- If you drop the parcel, ride next to it to scoop it up, or it comes back by itself after 20 seconds (−15%).
- **Feel** button: cycles three driving presets (Twitchy / Balanced / Heavy). **Reset** (or R) stands the scooter back up.

## Run it
1. Install [Rojo](https://rojo.space) (the Studio plugin and the CLI).
2. From this folder: `rojo serve`, then in Studio open a new **Baseplate**, delete the Baseplate part, and
   click **Connect** in the Rojo plugin.
3. Press **Play**. Controls: W/S or the arrow keys to go and brake, A/D to steer. On a phone you get the
   thumbstick plus big GO / STOP buttons.
4. To test on your phone: **File → Publish to Roblox**, then open the game on your phone. Device emulation in
   Studio is not the same thing.

## What to judge (the kill test)
Play 10 minutes on your phone, then answer:
1. Is the first crash funny?
2. Do you slow down for the TV without being told twice?
3. Does steering feel fine, or does it fight you? Which **Feel** preset is best?
4. Do you want "one more delivery"?

Two clear "no"s → switch to Flip It. Otherwise, tell me what felt off and I'll tune it.

## Tuning
Every number is in `src/shared/Config.luau`: driving presets, how hard a hit has to be to throw you off
(`CrashDeltaV`), parcel fragility, and pay.

## Tests
`lune run tests/formula.spec.luau` checks the damage and payout maths.

## Code layout
- `src/server/Main.server.luau`: the game loop: jobs, crashes, parcel damage, payouts, pedestrian effects.
- `src/server/Services/`:
  - `Net`: the one RemoteEvent, `ReplicatedStorage.Couriers`.
  - `World`: the test road, plus the city's addresses, spawn and walks when `workspace.City` exists.
  - `Actors`: customers and thieves.
  - `Vehicles`.
  - `Ragdoll`.
  - `Data`: saving.
  - `Profile`: the save format.
  - `Social`: name tags, friends in the server, convoy timing.
- `src/shared/`: `Config` (all tuning), `Formula` (pay maths), `WalkMath` and `Walks` (pedestrian paths).
- `src/client/`: driving, the HUD, job board and result screen (`Courier.client`), the Garage/Store/Dex/Daily/Settings
  menus (`Menus`), the look they share (`Ui`), sound (`Audio`), particles (`Effects.client`), traffic,
  pedestrians and the first-run tips (`Tutorial.client`).

## Screens
Built in code from `src/client/Ui.luau` to match the mock-ups in `art/export/ui/` (cream cards, thick
outlines, chunky buttons, rarity colours), on a virtual 1280 x 720 screen scaled to fit phones and PCs.
- **Camera:** Roblox's own camera, plus a gentle chase: driving forwards without touching the camera for 1.5 s
  swings it round behind the vehicle (in `Courier.client`, "CourierChase"). Drag to look around as normal.
- **Phones:** on touch screens the UI fits the screen's width instead of its height (~25% bigger on a landscape
  phone: menu buttons ~42 px, GO ~92 px); menus taller than the screen scroll; the menu buttons wrap into
  columns clear of the thumb buttons.
- **HUD:** coins (counts up), level badge and XP bar, the job card (item, destination, condition bar,
  distance, par countdown), round menu buttons on the right, GO / STOP thumb buttons on touch screens.
- **Job board:** three rarity cards. A vehicle-locked job says which vehicle it needs: *switches to Van*
  (you own it; taking the job swaps you in) or *locked: needs Van* (greyed out). Close it to ride around;
  the green JOBS button brings it back.
- **Garage:** vehicles on the left (riding / owned / price / level), stats and buy-or-ride on the right,
  upgrades with pips and prices.
- **Store:** passes and items with live Robux prices from Roblox; Mystery Crate odds shown.
- **Delivery Dex:** objects, their 70 variants (silhouettes until delivered) and the run history.
- **Daily:** login streak and the three challenges with progress bars.
- **Delivered:** stars for condition, the pay breakdown, coins counting up, XP, NEXT JOB.
Item pictures need the icon sheets uploaded (see *Items*); until then each shows a rarity tile with its initial.

## Keeping players
- **A goal from the first second:** the HUD always shows the next unlock ("NEXT: E-BIKE + OLD TOWN AT LEVEL 3"),
  and so does the Delivered screen.
- **Small wins early:** level 2 comes after about two deliveries (`Config.XPBase`, `Config.LevelXP`).
- **Introduced gradually:** Garage, Store, Dex and Daily appear after the first delivery; districts and vehicles
  unlock by level.
- **Better with friends:** +10% pay per Roblox friend in the same server, up to +30% (`Config.Bonus.friendStep`).
- **Make it yours:** 10 paint colours in the Garage, some unlocking with level (`Config.Paints`).
- **Codes:** typed in Settings, once each per player (`Config.Codes`; post new ones on your socials).
- **Steal hook:** ride over a rival's dropped parcel to swipe 20% of its pay, up to 100 coins (it bounces back to
  them a bit damaged).
- **Show-off:** name tags with level and title (`Config.Titles`), VIP tag; Legendary/Mythic deliveries announced server-wide.
- **Together:** Convoy bonus (+25%) for delivering within 60 s of a friend.
- **Events:** Spooky Season (October) and Holiday Rush (December): themed objects 4x as common, paying x2 (`Config.Events`).
- **Tips while away:** up to 8 hours of tips paid on return (`Config.AwayPerHour`).
- **Wipeouts:** every crash is measured (how far and how high you flew). One wipeout per job pays, up to 40
  coins and never more than a quarter of the job's pay; the biggest wipeout is a stat and a leaderboard
  (a "landing" further than 150 m is treated as a glitch or cheat). The camera follows the flying rider.
- **Stunts (kept small):** 1 s+ of clean airtime with a parcel aboard pays up to 12 coins, once per 10 s and at
  most 3 times per job, only if you land upright (`Config.Stunt`). No flips or combos: it's a delivery game with style, not a stunt game.
- **Growth:** an INVITE +10% button on the Delivered screen (Roblox's invite prompt, ties into the friends
  bonus), and a SHARE IT button after a new best wipeout, sharing a screenshot taken mid-flight (Roblox
  captures). Both hide themselves where the platform doesn't offer them.
- **First minute:** a new player's first job lies straight on past the Hub ramp, so it ends in a big wipeout.
- **Long-term goals:** **promotions** (Garage; from level 15, spend coins for a star on your name tag and +10%
  pay for good; each star costs 1.6x the last, up to 20), **a coin reward every level** (100 x the level) with
  titles up to level 50, **Dex milestones** (10, 25, 50... different items), **set rewards** (all 70 variants of an
  object: 20,000, announced), and **surprise big tips** (8% of deliveries pay x2).
- **Economy, simulated** (`lune run tests/economy.sim.luau [month]`: every income source, 45 s a delivery):
  E-Bike ~6 min, Cargo Bike ~12 min, upgrades through the mid-game, Van ~58 min, Rocket Scooter ~75 min,
  promotion stars at ~1.5 h, ~2 h, ~3 h, ~4 h; deliveries are 87% of income. Re-run it after changing prices.
- **Weekly:** two weekly quests (8x a daily challenge, 6x the reward) and a THIS WEEK leaderboard that starts
  empty every Monday; the TOP menu shows it with the all-time boards.
- **Courier Season (monthly):** a free 10-tier track everyone is in (`src/shared/Season.luau`). 1 point per
  delivery, 3 per daily challenge, 10 per weekly quest; 25 points a tier. Tiers pay 250 x tier coins; tier 10
  pays 5,000 and that month's paint (`Config.SeasonPaints`), which can only be earned that month and stays in
  the Garage for good. Shown on the Daily screen with the days left. No rest week between seasons (yet).
- **Server goal (co-op):** everyone's deliveries count toward one target (10 per player); reach it within the
  20-minute round and everyone gets +500 (once per round). HUD bar.
- **Records:** biggest payout and longest clean streak show as NEW RECORD on the Delivered screen.
- **Two-drop jobs** (~1 board in 7): two addresses on one run, +20%.
- **Events:** Valentine's Rush (Feb), Easter Hunt (Apr), Summer Splash (Jul-Aug), Spooky Season (Oct), Holiday
  Rush (Dec).
- **Settings:** Screen shake off also removes the speed zoom (motion sickness).
- **Adaptive quality:** a device under ~28 FPS draws traffic closer in and fewer pedestrians (Quality.client).
- **EXPRESS jobs (skill):** about one board in four has an EXPRESS job with a deadline of 70% of par; beat it for
  x1.5 (`Config.Express`). The HUD counts the deadline down.
- **Convoy alerts:** when you deliver, your friends in the server are told they have 60 s for a convoy bonus.
- **Notifications:** after a player's first level-up the game asks once to send them Roblox notifications.
  To actually send any (e.g. "your daily reward is ready"), set up notification strings in the Creator
  Dashboard (Engagement → Notifications) and send them with Open Cloud's user notifications API from a
  scheduled job; the opt-in alone just builds the audience.
- **Locked jobs lead somewhere:** a job that needs a vehicle you don't own has a SEE THE VAN button that opens
  the Garage on that vehicle.
- **Weekend Double XP** every Saturday and Sunday (UTC), automatic; XP only, so coins don't inflate.
- **Day-7 jackpot:** every 7th day of a login streak pays x3 (`Daily.reward`); the Daily screen shows it coming.
- **Coins fly into the counter** after every delivery.
- **F3 in Studio:** FPS, ping, memory, parts, traffic and pedestrian counts (never in the published game).
- **Feedback craft** (the methods great arcade games use, applied to our own mechanics): parcel damage in
  readable stages (75/50/25%: a deeper crack each time, a shake, "Dented!", "Cracked!", "Hanging by a thread!");
  anticipation near the drop (the pillar pulses faster and a tick rises every 20 studs); a CLEAN STREAK counter
  that changes colour as it climbs (and "STREAK LOST" when a crash ends it); a thump and dust on hard landings;
  coins chime up the scale as they land.
- **Choice:** "New jobs" rerolls the board every 45 s.
- **A reason to come back:** the Daily screen shows tomorrow's streak reward; daily challenges and the featured
  x3 item change every day.

## Sound
Every sound is our own, synthesised by `art/audio/synth.py` (no samples): click, coin, star, deliver,
level up, crash, hit, near miss, rocket boost, thief alarm, an engine loop and a 30 s music loop, in
`art/export/audio/*.ogg`. Upload them (Asset Manager) and paste each id into `Config.Sounds`; until then
Studio's built-in sounds stand in for the main ones. `src/client/Audio.luau` plays them: every vehicle
has a 3D engine that rises in pitch and volume with speed (pitch per vehicle in `Config.EnginePitch`).
Music and effects can be turned off in **Settings** (saved per player, with the handling feel).

## Saving
`Services/Data` keeps each player's coins, XP and level, deliveries, vehicles, upgrades, districts, settings, stats, daily-reward state and processed purchase receipts in the DataStore `Couriers_v1`.
- Session-locked, so two servers never overwrite each other when a player hops.
- Retried on errors, autosaved every 2 minutes, and saved on leave and on shutdown.
- If a save can't be loaded, that player plays on a stand-in that is never saved (and never posted to the
  leaderboards), so a DataStore outage can't wipe anyone's progress. The lock rule is `Profile.lockOk` (tested).
- To save while testing in Studio, turn on **Game Settings → Security → Enable Studio Access to API Services**. Without it, progress lasts for the session only, with one warning.
- New fields added to `Services/Profile.luau` appear in old saves automatically. Test: `lune run tests/profile.spec.luau`.

## Vehicles
All five (Scooter, E-Bike, Cargo Bike, Van, Rocket Scooter) are built from `src/shared/VehicleSpecs.luau`. That file is generated by `art/vehicle_specs.py` from the same Blender models as the FBX files: seat, cargo box, wheels, suspension rays and ride height.
- **Looks:** import `art/export/Vehicle_*.fbx` into `ServerStorage.CityAssets` and the real models are used, with Paint parts coloured and wheels spinning. Until then, blocks stand in.
- **Handling:** `src/shared/Handling.luau` combines the Feel preset, the vehicle's traits (`Config.Vehicles`) and its upgrade levels (`Config.Upgrades`). The client drives with that.
- **What the server uses:** the van and padding soak up parcel damage, sturdier vehicles are harder to fall off, and the cargo upgrade holds the parcel firmer.
- Players ride the vehicle equipped in their save. The garage to buy and switch comes with the shop. Test: `lune run tests/handling.spec.luau`.

## Parcels and the job board
All 18 parcels are in `Config.Parcels`: pay, fragility, level needed, rarity and season. Sizes are generated into `src/shared/ParcelSpecs.luau` by `art/parcel_specs.py`. Import `Parcel_*.fbx` into `ServerStorage.CityAssets` and the real models ride on the physics box.
- **Job board:** after every delivery (and on joining) you get 3 offers and pick one. A new player's first job is always the Pillow.
- **What's offered:** only parcels unlocked at your level that fit your vehicle's cargo box (turned whichever way fits). The cargo bike and van open up bigger jobs: furniture needs the van.
- **Legendaries** (Chicken, Gold Statue, Alien Egg) come up rarely. The Present is December-only and the Pumpkin October-only.
- **Pay** scales with distance, from ×0.6 to ×2 of the parcel's pay at 500 studs. In the city, about 1 board in 3 includes a customer on foot.
- Test: `lune run tests/offers.spec.luau`.

## Progression
Every delivery gives XP: 10, plus 1 per 5 coins paid. Level L needs 100 × L^1.4 more XP, so levels get steadily slower.
- **Levels gate parcels** (`Config.Parcels[].level`), **vehicles** (`Config.Vehicles[].level`) and **districts** (`Config.Districts`): Suburbs from the start, Old Town at 3, Docks at 6, Downtown at 9, Mountain at 12.
- Jobs and customers only come from open districts.
- Level-ups show a pop-up naming any new district, and Level is on the leaderboard.
- Test: `lune run tests/progress.spec.luau`.

## Garage and upgrades
The **Garage** button lists the five vehicles and five upgrades.
- **Vehicles:** buying one needs its level and price. Switching only happens between jobs: the vehicle is rebuilt under you and the job board refreshes, since a bigger box fits bigger parcels.
- **Upgrades:** Engine, Suspension, Brakes, Padding and Cargo Hold go up to level 5 and cost more each level. They apply straight away.
- The rules are in `src/shared/Shop.luau`. The server enforces them and the client greys out what you can't do yet. Test: `lune run tests/shop.spec.luau`.

## Passes and products
Every ID is 0 in `Config.Passes` and `Config.Products` until you create them on the Creator Dashboard (icons: `art/export/icons/`). Anything at 0 isn't shown in the **Store**.

| | Item | What it does |
|---|---|---|
| **Passes** | 2x Pay | Double coins |
| | Bubble Wrap Pro | Half parcel damage |
| | VIP | +10% pay |
| | Auto-Route | A guide line from you to every drop-off (everyone else gets the light pillar over it) |
| | +1 Job Offer | Four offers per board (uses the `pass_garage_slot` icon) |
| **Products** | Coin packs | Four sizes |
| | Rocket Boost | +50% speed for 30 s |
| | Insurance | Next delivery pays at least 75% condition |
| | Lucky 15 | Double coins for 15 minutes |
| | Banana Peel | Crashes the next rival to ride over it |
| | Traffic Jam | Every car in the city stops for 30 s, for everyone (announced to the server); synced through the traffic clock |
| | Starter Pack | Coins, plus the E-Bike the first time |
| | Mystery Crate | Odds are shown in the store, as Roblox requires |


- **Purchase safety:** each purchase is granted exactly once. Receipt IDs are kept in the save, and Roblox is only told "granted" after the save succeeds.
- **Passes bought elsewhere** are picked up on join.
- Test: `lune run tests/crate.spec.luau`.

## Traffic and moving hazards
- **Traffic:** `python art/map/traffic.py` writes `src/shared/Traffic.luau`: 14 closed loops around the road grid with 125 cars, taxis, vans and buses. They drive in the right-hand lane with smooth corners.
  - Each player's game computes every vehicle from its loop, speed and the server clock, so traffic is in the same place for everyone with no network cost.
  - Riding into traffic is a real crash.
  - Loops avoid any road cell with something in the lane (ramps, cranes, boulders). `map/test_plan.py` checks every lane point stays on asphalt and clear of everything placed.
- **Hazards:** the wrecking balls swing and the site hoist cages go up and down on the same shared clock. The cage carries whatever is standing in it.
- **Models:** import `Traffic_Car/Taxi/Van/Bus` into `ReplicatedStorage.TrafficAssets`. Blocks stand in until then.
- The static buses in the layout are skipped by MapBuilder, since they drive with the traffic now.

## Items, the job board and the Delivery Dex
Deliverables are items: 200 objects × 10 finishes × 7 colourways, from `src/shared/Items.luau`.
- **Job board:** rarities are weighted by `Config.RarityWeights` and unlocked by level (`Config.RarityLevel`).
  - Only modelled objects appear.
  - At most one offer per board needs a vehicle other than the one you're on (`Config.MaxLockedOffers`). Its card says which vehicle: tap to switch if you own it (you're swapped into it), or it shows locked with "buy it in the Garage".
  - Cards are coloured by rarity and tagged FRAGILE, ON FOOT, FEATURED x3 or NEW!.
- **Bonuses** (`Config.Bonus`, `src/shared/Bonuses.luau`), shown on the delivery pop-up:
  - New item ×1.5
  - Perfect (100%) ×1.25
  - Clean streak +5% per delivery in a row, up to +50%
  - Set complete ×1.1
  - Featured object of the day ×3
  - Rush hour in Downtown ×1.5, 10 minutes in every 30
  - District regular ×1.1 after 25 deliveries there
- **The Dex** (Dex button):
  - Every object with how many of its 70 variants you've delivered.
  - Tap an object for its variants: the icon, or a silhouette until delivered, with times delivered and best condition.
  - A History tab with your last 50 runs.
  - Icons come from the uploaded icon sheets (`src/shared/ItemIcons.luau`). Until then, coloured tiles stand in.
- Tests: `lune run tests/offers.spec.luau`, `tests/bonuses.spec.luau`, `tests/items.spec.luau`.

## Daily rewards, challenges and leaderboards
- **Login streak:** 100 coins on day 1, +100 a day up to 700 from day 7. Missing a day resets it. It's claimed automatically when you join.
- **Three daily challenges per player**, the same on every server all day and new tomorrow (`src/shared/Daily.luau`).
  - Picked from: deliver N, deliver Rare-or-better, perfect deliveries, near misses, a customer hand-over, catching a thief, coins earned, and a clean streak.
  - Each pays coins and 50 XP. The **Daily** button shows progress.
  - Test: `lune run tests/daily.spec.luau`.
- **Leaderboards** (`Services/Leaderboard`): lifetime coins earned and items collected. The top 10 of each show on the Hub's leaderboard board, refreshed every minute. They work in the published game, since they need DataStore access.
