---
tags: [tech]
---
# Audio

**Effects:** real recorded sounds from Kenney's CC0 packs (free for any use), chosen by measuring
length, loudness, brightness and, for jingles, whether the notes climb (happy) or fall (sad).
Sources and originals: `art/audio/kenney/SOURCES.md`. Uploaded as `RC_sfx_<name>`.

| Sound | What | Used for |
|---|---|---|
| click | soft pop | every button, rising ticks near the drop-off |
| coin | clean ting | each coin flying into the counter (pitch climbs) |
| star | round ding | result stars, NEW! stamps, clean streak |
| deliver | steel-drum jingle, rising | delivery |
| levelup | steel-drum arpeggio | level up, parcel reveal |
| crash / hit | body thump / soft thud | wipeouts / bumps |
| nearmiss, boost, thief | blip / swoosh / alert | bonuses and the thief |

**Music:** a shuffled playlist of 4 full-length tracks from Roblox's licensed library (APMOfficial),
~9 minutes before a repeat: Sunday Chilling, Bouncy Funk, Lo-fi Chill A, Summer Days.

**Mix:** effects x0.6 (`Config.SfxVolume`), music 0.14, engine a quiet hum. The old city ambience
layer is gone. Engine is still the old synth loop, just quieter (no licensed loop found).

## Engine sounds for the step 5 vehicles
**Owner's verdict (7 Dec 2026):** approved the Box Van (Cadillac), Delivery Truck (dump truck 2) and Snowmobile
(snow kart); these are in `Config.EngineSounds` with a gain that evens out loudness. Rejected as awful: the moped,
BMX and Semi picks (and the Cadillac isn't approved for the Pickup). The monster truck pick couldn't be played on its
store page (a player upload). Those five need new candidates.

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

Listen: `https://create.roblox.com/store/asset/<id>`. Vehicles without their own sound use `Config.Sounds.engine`.

Code: `src/client/Audio.luau`, `Config.Sounds`, `Config.Music` · Linked: [[Client and HUD]], [[Improvement List]]
