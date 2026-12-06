---
tags: [plans]
---
# Lessons Learned

- Declare Luau locals above their first use; forward-declare when needed.
- StyLua 2.6 crashes on `//` inside a table field.
- Don't require the new PlayerModule yourself: it breaks Roblox's camera.
- A local .rbxl saved from a published place can lose its link: then DataStores are off. Publish As
  over the existing place to relink.
- Command bar caches `require`: require a `:Clone()` of the module.

Full list: `CLAUDE.md` · Linked: [[Art Pipeline]], [[Saving]]
