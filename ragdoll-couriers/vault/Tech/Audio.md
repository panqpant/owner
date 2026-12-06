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

Code: `src/client/Audio.luau`, `Config.Sounds`, `Config.Music` · Linked: [[Client and HUD]], [[Improvement List]]
