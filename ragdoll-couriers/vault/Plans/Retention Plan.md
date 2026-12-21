---
tags: [plan]
---
# Retention Plan: a player is never bored

The owner, 21 Dec 2026: plan the whole game for audience retention and high quality, using human psychology so it
works. This plan sits over the [[Master Plan]] and decides *how* each step keeps players: what they feel every
10 seconds, every few minutes, every session, every day. Numbers come from the [[Design Bible]]; the research is
in `ADVICE_CHECKLIST.md`.

## What we are trying to move
Roblox ranks a game (most important first) on play-through rate, **first-play bounce** (leaving at 1-3 minutes),
**play days per user**, playtime per user (counted up to 60 minutes a day), then intentional co-play days. So:
1. Nobody leaves in the first 3 minutes.
2. Every session ends with a reason to come back tomorrow (a second day beats a second hour).
3. Friends make it better, never required.

Our own checks, so it's measured and not hoped:
- `tools/survey/boring_roads.py`: share of road with **nothing interesting in sight for over 10 s** at Scooter
  speed. 21 Dec: **19%**, worst stretch 46 s (ridge road). Target: **under 3%, nothing over 15 s.**
- `tools/survey/empty_land.py`: dry land over 60 studs from anything made. 21 Dec: **24%** (Snowpeak 52%, Dust
  Creek 48%, Pinecrest 35%). Target: **under 8%**, and no district over 20%.
- After publishing: the onboarding funnel and D1/D7 return from analytics (Master Plan step 19).

## The rhythm: something new at every time scale
| Every | The player gets | Where it comes from |
|---|---|---|
| **10 s** riding | something new in sight: a landmark, a business, a jump, a view, an event | the map (below) |
| **30-60 s** | a small win: a near-miss, a clean jump, a stunt, a coin line, a shortcut found | riding feedback, set pieces |
| **2-4 min** | a delivery ends with a big moment, the next job board, a level bar that moved | job loop, result screen |
| **10-15 min** | an unlock: a new vehicle, district, upgrade, Dex set entry, title | Design Bible pacing |
| **a session** | a discovery (new area on the map, a gnome, a secret) and a goal nearly done | secrets, Dex, goals |
| **a day** | the daily gift and challenges, a streak day | Daily |
| **a week / month** | weekly quests, the season's exclusive reward | Weekly, Season |
| **1-2 weeks** | an update: new parcels, a vehicle, an event, a code | live ops |

## The psychology we use, and where
Real effects, used to make the game more fun and more readable. Each one has a home in a system:
- **Curiosity (an unanswered question pulls you forward).** Big landmarks visible from far away on every road: the
  observatory, the dam, the airfield tower, the rollercoaster. The map starts fogged and fills as you explore. A
  locked district is seen before it opens. Mystery parcels show their rarity, not the item, until delivered.
- **Variable reward (not knowing what you'll get).** Item rolls (Common to Mythic), golden parcels, random road
  events, a rare spawn on the job board. All odds shown, as now.
- **Goal gradient (effort speeds up near the finish).** Bars always show "2 more", Dex sets show "1 left", the
  result screen shows the closest goal next. Pick the goal shown so it's the nearest one.
- **Open loops (an unfinished task stays on your mind).** The session-end screen names one thing that's nearly
  done and the reward for it. Daily challenges reset with one ticked off by logging in (endowed progress).
- **Flow (challenge matched to skill).** New jobs scale distance and fragility with level; easy deliveries keep
  coming between hard ones so it never walls you.
- **Peak-end rule (people remember the best moment and the last one).** Every delivery ends on the result screen's
  big moment. A failed job ends on the funny crash replay and a consolation, never a bare "FAILED".
- **Competence and mastery.** Visible skill: stunt names, clean-run streaks, time trials on every big road,
  leaderboards for friends first.
- **Ownership (we value what we built).** Paints, the garage, the depot plot in the Business Park, the Dex showroom.
- **Social presence.** Other couriers on the road, server goal, convoy and friend bonuses, crews later.
- **Surprise and comedy.** Ragdoll crashes, absurd parcels, road events. The comedy is the hook: the first crash
  happens in the first ride.

## The lines we don't cross
Roblox's rules ban manipulative monetisation, most players are children, and the owner's rule is an honest store.
These would also cost us: Roblox downranks games players downvote. So, never:
- fake timers or fake scarcity ("only 2 left!") on anything you pay for;
- a paid offer pushed straight after a failure, or a "pay to keep your progress" moment;
- streaks that punish hard to sell a restore (a missed day costs the jackpot, not the streak's history);
- paid random items without odds, or odds that change unseen;
- guilt messages ("your courier misses you"), or notifications the player didn't opt into;
- anything that shows better in the store than in the game.
Free rewards may use every technique above. Spending must stay a calm, clear choice.

## The map: never more than 10 seconds of nothing
"Interesting" is something you'd turn your head for: a landmark or set piece, a business you can deliver to, a
farm or site, a jump, a viewpoint, a road event. Trees and hedges are scenery, not interest.

**Rules for every road**
1. Something interesting in sight at least every 10 s at Scooter speed (600 studs), measured by `boring_roads.py`.
2. A landmark on the horizon from every long road (to steer by and to want to reach).
3. Every 1,000 studs of open road has one *thing to do*: a jump, a shortcut, a time-trial gate, a viewpoint.
4. Every vehicle class has places to deliver everywhere: roads (ground), jetties and quays (boats: **0 docks in
   the build today**), rooftops and summits (helicopter: 206 rooftops), drop zones and the runway (plane).
5. No district over 20% empty land; open land is fine when it's beautiful ([[Landscape Plan]]).

**The worst stretches today (21 Dec), to fix first**
ridge road 46 s, forest road 34 s, island road 31 s, switchbacks 23 s, snow trail 2 22 s, dam road 18 s, gull road
18 s, Gullhaven 17 s, snow trail 14 s, pine trail 14 s, south motorway 12 s, east motorway 11 s.

**What fills them (in build order)**
1. **Boat jetties** on the coast, river and lake: deliveries for boats, a thing in sight on every coast road.
2. **The mountains** (north-east, the biggest empty area): the dam and spillway on the dam road, the mine on the
   forest road, the cable car and summit observatory above the switchbacks and ridge road (seen from half the map),
   waterfalls and caves, the campsite and fire lookout on the trails, viewpoints at hairpins.
3. **The airfield** (east, Dust Creek's empty land): runway, tower, hangars, drop zones; the plane's home.
4. **Roadside stops on long roads:** petrol stations, a diner, a lay-by with a view, a farm shop, each a delivery
   address (kit models; new ones need Blender).
5. **Road events:** sheep crossing, a broken-down van, roadworks, a convoy, a festival in a town square, rare and
   random so a known road still surprises.
6. **Secrets on every road:** gnomes (100), golden-parcel spots, shortcuts that open once found, time-trial gates.
7. **Beach and theme park, countryside extras, industrial and stadium:** content and set pieces in the filled
   areas.

## The first 3 minutes (the biggest single number)
- 0-10 s: on a vehicle, already moving, facing something fun (a ramp). No menu first.
- under 60 s: the first job taken; the first crash is funny, not punishing.
- under 2 min: the first delivery done, with the big result moment and a level-up.
- under 3 min: the first unlock shown and reachable ("2 more deliveries"), and the next landmark in view.
- Tips appear only when they matter, never a wall of text. The funnel is measured after publishing.

## Sessions and coming back
- End of session: a "today" summary (coins, best moment, items delivered) and the one goal that's nearly done.
- Tomorrow: the daily gift, fresh challenges with one ticked, a streak day; the job board has a rare parcel.
- Away: company-sim income while offline (Master Plan step 14) gives a reason to return and spend.
- Notifications: opt-in only, about real things (season ending, event starting, your depot's income).
- Updates every 1-2 weeks keep a new thing to see; seasonal events every month.

## Quality bar (part of retention)
Players leave over bugs, lag and ugliness as fast as over boredom. Every step: checked from the player's view,
playable on a phone, steady frame rate (Quality mode), no text cut off, every menu to the garage-menu bar
([[Style Bible]]).

## Order of work from here
1. Boat jetties everywhere (fast, kit only) and re-run both surveys.
2. The mountains, then the airfield (new Blender kits).
3. Roadside stops and road events until `boring_roads.py` is under 3% with nothing over 15 s.
4. Secrets (gnomes, shortcuts, time trials, scenic spots) across the map.
5. The remaining big areas.
6. Then the first-3-minutes pass, the session-end screen and the open-loop goal pick (steps 10-12).

## Progress
- 21 Dec: boat jetties done (50 jetties, 85 docked addresses; boats float on terrain water). Mountain stops done
  (16 kit-built businesses): boring road 19% → 7%. Mountain set pieces done (Stillwater Dam, Deepdelve Mine,
  Tarn Falls, Highpoint Lookout, each a delivery door): boring road 7% → 5%. Dust Creek Airfield done (runway,
  hangars, tower, cargo, drop zone: 5 doors): Dust Creek empty land 50% → 36%. Roadside stops done (14 coast + 8 canyon, Countryside):
  boring road 5% → 2%, longest gap 11 s. Road events and secrets done ([[Road Events and Secrets]]): sheep,
  breakdowns, roadworks, spills; 100 gnomes, 8 time trials, golden parcels in the big world. Left out: convoys, a
  town festival, shortcuts that open once found. The remaining areas done
  ([[Greybox]], "Attractions"): stadium, fair, balloons, wind farm, Big Air, ice palace, scout camp, maze. The first 3
  minutes done ([[Tutorial]]): first delivery and level-up about 20 s after the loading screen lifts. Next: the session-end
  screen and the open-loop goal pick.
- **To do later (owner, 21 Dec):** fill in Snowpeak and Pinecrest so they're less boring: their open land was 51% and
  36% empty, the worst on the map (48% and 36% after the ski area, ice palace and scout camp: still to do). Re-run `tools/survey/empty_land.py` after the set pieces and fill what's left.
