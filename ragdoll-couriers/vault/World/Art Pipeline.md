---
tags: [world, art]
---
# Art Pipeline

Everything is modelled in Blender by script, on one 8x8 palette atlas, exported as FBX, imported
with File > Import 3D, then tidied by `AssetImporter`.

On this PC: Blender 5.3 portable at `D:\Blenderlender-5.3.0-windows-x64` (Pillow installed in its
Python). Run a script with `blender -b -P run_build.py -- build.py <Asset...>` style wrappers that
set sys.argv after `--`. Rebuilding one pack: call `export_all.pack(name, PACKS[name])`.
Re-import: File > Import (3D) the FBX files, then the AssetImporter in the command bar (it replaces old copies).

Gotchas: Studio turns FBX 180°; Roblox reads only the first UV layer; uploads max out at 1024 px.
Linked: [[City Map]], [[Uploads and Asset Ids]], [[Lessons Learned]]
Docs: `art/README.md`
