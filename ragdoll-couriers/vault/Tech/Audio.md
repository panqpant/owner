---
tags: [tech]
---
# Audio

Redone 22 Dec 2026. No synthesised sound is left. Everything is in `Config`: `Sounds`, `Wind`, `Ambience`, `Music`,
`EngineSounds`; `src/client/Audio.luau` plays it.

**Effects:** the UI pops and jingles are Kenney CC0 recordings (`art/audio/kenney/SOURCES.md`); the rest are real
recordings from Roblox's licensed ProSoundEffects and APM libraries. Most have several takes (a random one plays, with
a little pitch wander), so a crash never sounds the same twice.

| Sound | What | Used for |
|---|---|---|
| click, coin, star, deliver, reveal | Kenney pops, dings, steel drums | buttons, coins, stars, delivery, parcel reveal |
| launch + whistleUp | whoosh and a rising slide whistle | throwing yourself off |
| thud | a body hitting the ground | landing, wipeouts |
| cheer, tada | a crowd; an APM "Ta Dah" | in the rings; dead centre |
| splat + lost | a dropped cake; a falling slide whistle | a missed landing |
| crash, hit | metal and debris; cardboard | wipeouts; bumps to the parcel |
| whoosh, horn | air; a cross driver (half the time) | near misses |
| buy | a shop till | any time your coins go down |
| phone, news, levelup, thief | ding, bicycle bell, brass fanfare, police whistle | texts, announcements, level up, thief |

**Loops:** wind in your ears from 45 studs/s, on a vehicle or in the air. Very quiet ambience by area (attribute `Area`
from Minimap): traffic in the city, gulls on the coast, wind in Snowpeak and Dust Creek, birds everywhere else.

**Music:** 12 licensed APM tracks (funk, ska, surf), shuffled, each levelled to about -16 dB; it dips under a fanfare.

**Mix (measured, loudest quarter second after gain):** big moments -20 to -23 dB, effects -24 to -32, music about -33.
Effects x0.6 (`Config.SfxVolume`), music 0.14, engines silent when stopped.

**Latency:** every take is kept loaded in `SoundService.Takes`. A sound that isn't held loads again each time and was
heard 0.3 s late; held, it's 0.02 to 0.05 s.

**Finding more:** the public endpoint `apis.roblox.com/toolbox-service/v1/marketplace/3?keyword=` lists ids (filter by
creator ProSoundEffects or APMOfficial); measure in Edit with AudioPlayer, Wire and AudioAnalyzer.

**The first five vehicles (22 Dec 2026, measured only: the owner hasn't judged them by ear yet)**

| Vehicle | Sound | Id | Gain |
|---|---|---|---|
| Scooter | Go Kart Exhaust Constant 2 | 9112787844 | 0.4 |
| E-Bike | Electric Wheelchair 4 (a small electric motor) | 9114265506 | 2.8 |
| Cargo Bike | 10 Speed Bicycle 1 | 9112909168 | 4 |
| Van | 1934 Rolls-Royce idle, from behind | 9112919555 | 0.85 |
| Rocket Scooter | Rocket Engine Constant | 9119414082 | 0.7 |

## Engine sounds for the step 5 vehicles
Every step 5 vehicle now has a recorded loop the owner picked by ear (7 Dec 2026), in `Config.EngineSounds`:

| Vehicle | Sound | Id | Gain |
|---|---|---|---|
| Moped | Virage Go Kart 2 | 9120434251 | 0.5 (the owner wants it quieter) |
| Stunt BMX | 10 Speed Bicycle 1 | 9112909168 | 4 (a bike is near-silent) |
| Box Van | Cadillac | 9112945424 | 1.46 |
| Pickup | 1988 Chevy Pickup Idle 2 | 9112988132 | 0.8 |
| Delivery Truck | 1982 Diesel Dump Truck 2 | 9112735322 | 0.35 |
| Semi | 1979 Mack Semi 2 | 9112971190 | 1.0 |
| Snowmobile | Go Kart Engine Constant 1 | 9112787430 | 1.0 |
| Monster Truck | Hot Rod Humming Idle 1 | 9114833653 | 2.5 |

## Engine sounds for the step 6 craft
The owner picked these by ear on 8 Dec 2026 from a measured shortlist of 25 ProSoundEffects takes (gain brings each
to about -26 dB, like the step 5 picks):

| Craft | Sound | Id | Gain | Notes |
|---|---|---|---|---|
| Cargo Boat | Bow Wash Slow Trolling Speed 2 | 9112750624 | 0.66 | engine and water, the steadiest take (sd 1.0) |
| Hovercraft | Jet Skis Some Chop 1 | 9112798559 | 1.4 | |
| Cargo Helicopter | Bell Huey Hovering Fly By 3 | 9113417561 | 0.9 | loops only 4-14 s (`loop`): every helicopter take is a fly-by, and that stretch held -23 to -26 dB |
| Cargo Plane | Douglas DC-8 Jet 1 | 9112773830 | 0.9 | |

Aircraft keep an `idle` level while someone is seated (helicopter 0.8, plane 0.4), so a hovering helicopter isn't
silent, and they rev against their flying speed (`Config.Flight`), not their taxi speed. Checked in Play: the
helicopter sat at volume 0.058 parked and seated, inside its 4-14 s loop; the plane at 0.014; the hovercraft silent
at a standstill. Other options measured: Landing Craft Interior 1-3 (boat), Pod Idle Constant and an electric
propeller throb (hovercraft), Huey Hover 1 and 2 (helicopter), Harbor Air 1 and 5 (plane).

**How engines play (owner, 7 Dec 2026: "too loud", and only when driving):** silent at a standstill, fading in over
the first few studs/s; peak volume 0.1 x gain (was 0.15, with a 0.05 idle hum). Recorded loops bend pitch only
0.9 to about 1.4, so they don't turn into chipmunks. Checked in Play on the
moped: volume 0 when stopped, about 0.05 riding, pitch 0.9 to 1.32.

First round: the owner approved the Box Van, Delivery Truck and Snowmobile picks and rejected the rest.

### Second shortlist (measured 7 Dec 2026; the owner picked one per vehicle, see above)
All ProSoundEffects (playable on the store page). For clips over 20 s "seam" compares the start with the 20 s mark, not
the true loop point. The approved Snowmobile sound is "Go Kart Engine Constant 1", so the moped options are other
karts and engines.

| Vehicle | Option | Id | Mean | sd | Peak | Notes |
|---|---|---|---|---|---|---|
| Moped | Go Kart Exhaust 2 | 9112787844 | -17.8 | 1.9 | 0.65 | 50 s, steady |
| Moped | Go Kart Exhaust 1 | 9112787824 | -19.3 | 2.1 | 0.65 | 51 s |
| Moped | Virage Go Kart 2 | 9120434251 | -24.9 | 1.2 | 0.25 | 160 s, the steadiest |
| Moped | Lawn Mower Motor 2 | 9116245012 | -16.7 | 2.1 | 0.81 | 92 s, a cheap buzzy motor |
| Stunt BMX | 10 Speed Bicycle 1 | 9112909168 | -47.0 | 6.5 | 0.24 | bikes are near-silent: pedal and chain takes are -54 to -57 dB. Option: no engine, wind and tyres only |
| Semi | 1979 Mack Semi 2 | 9112971190 | -26.1 | 0.9 | 0.74 | 130 s, very steady |
| Semi | 1995 Peterbilt Semi 2 (b) | 9112736261 | -15.9 | 1.0 | 0.83 | 66 s |
| Semi | 1995 Peterbilt Semi 2 | 9112736315 | -15.7 | 1.1 | 0.86 | 88 s |
| Pickup | 2003 Dodge Ram long idle | 9125349929 | -37.1 | 2.7 | 0.77 | 73 s, steady but quiet |
| Pickup | 1988 Chevy Pickup Idle 2 | 9112988132 | -24.1 | 5.9 | 0.67 | 35 s, lumpier |
| Monster Truck | Hot Rod Humming Idle 1 | 9114833653 | -35.4 | 3.4 | 0.16 | 32 s, V8 rumble |
| Monster Truck | Hot Rod Humming Idle 2 | 9114833668 | -31.0 | 7.8 | 0.80 | 78 s, revs in it |

Dropped: Go Kart Constant 2 and Gas Powered Cart (the kart family is covered), Mack Semi 1 (10 s, 21 dB seam), Chevy
Idle 1 (10.6 dB seam), the pedal and chain takes (almost silent).

### First shortlist (measured 7 Dec 2026)
Measured in Studio with an AudioAnalyzer over each clip's middle 80%: mean loudness, steadiness (sd of the level:
low is an even drone, which is right for a pitched loop), peak (1.00 = clipped) and seam (level at the end vs the
start: near 0 loops without a bump). ProSoundEffects and APM are Roblox's licensed libraries; "player" means a
public player upload, with unknown origin.

| Vehicle | Pick | Id | Mean | sd | Peak | Seam | Notes |
|---|---|---|---|---|---|---|---|
| Moped | comic moped (PSE) | 9112760393 | -24.1 | 3.9 | 0.82 | 0.0 | the only clean moped; Honda Elite takes are uneven (sd 5-11, seams to -13.6) |
| Moped (alt) | 2-stroke snowmobile (player) | 73145939574193 | -30.1 | 2.2 | 0.19 | -2.0 | short 3.8 s loop, a moped-like buzz |
| Stunt BMX | Stingray bike (PSE) | 9126005199 | -35.0 | 7.0 | 0.66 | 0.0 | pedals and chain, so it's uneven by nature |
| Box Van / Pickup | Cadillac (PSE) | 9112945424 | -29.3 | 6.5 | 0.53 | -0.1 | Dodge WC has a 7.4 dB seam, Jeep a 27 dB seam |
| Delivery Truck | dump truck 2 (PSE) | 9112735322 | -16.9 | 2.5 | 0.93 | -2.5 | take 1 clips (peak 1.00) |
| Semi | Peterbilt (PSE) | 9112736299 | -15.6 | 0.4 | 0.77 | 0.0 | the best of the 18: 46 s, rock steady |
| Snowmobile | snow kart (PSE) | 9112787430 | -26.1 | 1.8 | 0.30 | -2.1 | |
| Monster Truck | monster rev loop (player) | 75362628796361 | -17.4 | 0.5 | 0.38 | -1.3 | the idle take clips; the Chevelle (PSE) has a 8.9 dB seam |

Listen: `https://create.roblox.com/store/asset/<id>`.

Code: `src/client/Audio.luau`, `Config.Sounds`, `Config.Music` · Linked: [[Client and HUD]], [[Improvement List]]
