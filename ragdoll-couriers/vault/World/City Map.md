---
tags: [world]
---
# City Map

A 2,000-stud city built in Blender: Hub, Suburbs, Old Town, Docks, Downtown, mountain road,
causeway, roundabout. 1,020 addresses, traffic lanes and pedestrian walks. Checked by
`art/map/test_plan.py`.

**Signs and billboards (v2, 6 Dec 2026):** 29 signs, billboards and posters rendered in Blender
(`art/textures/render_decals.py`): bevelled boards, extruded Fredoka lettering, the game's own models
as pictures. Road markings, cracks, graffiti and particles stay flat (`build_textures.py`). All 60
image ids are in `src/map/DecalIds.luau` (uploaded as `RC_dec_<name>`); rebuild the city to apply:
`require(game.ServerStorage.Map:Clone().MapBuilder).build(Vector3.new(3000, 0, 0))`.

Code: `src/map/MapBuilder.luau`, `src/map/Layout.luau` (generated), `art/map/`
Linked: [[Districts]], [[Art Pipeline]]
