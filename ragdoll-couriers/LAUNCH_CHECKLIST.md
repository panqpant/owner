# Launch checklist: your first PC session

Do it in this order: the playtest comes before the hour of uploads, so if something is badly wrong you
find out early. Timings are rough.

## 1. Set up (15 min)
- [ ] Install Rojo: the Studio plugin and the command-line tool (https://rojo.space).
- [ ] In this folder: `rojo serve`. In Studio: new **Baseplate**, delete the Baseplate part, Rojo plugin → **Connect**.
- [ ] Game Settings → Security → **Enable Studio Access to API Services** (or saving won't work while testing).
- [ ] Press Play once. It should spawn you on a scooter on the test road. If you see errors in Output, copy them to me.

## 2. Import the art and build the city (30–45 min)
- [ ] **File → Import 3D** for each of the 4 packs in `art/export/import/` (`1_city`, `2_vehicles`, `3_deliverables`,
      `4_people`) and the 8 map files in `art/export/` (`Terrain_NW/NE/SW/SE`, `Road_Mountain`, `Road_Causeway`,
      `Road_Roundabout`, `PowerLines`). Scale unit: **Stud**. "Import as a single mesh": **off**.
- [ ] Upload the 6 palette textures (`art/export/palette_color.png`, `palette_metal.png`, `palette_rough.png` and their
      three `_flipped` copies) in the Asset Manager and copy their ids. New images take an hour or so before Studio
      can show them (magenta until then; Output says "Asset content representation is being generated").
- [ ] Command bar: `require(game.ServerStorage.Map.AssetImporter).run({ color = "rbxassetid://…", metal = "rbxassetid://…", rough = "rbxassetid://…" }, { color = …, metal = …, rough = … })`
      (plain palette ids first, then the `_flipped` ones).
      It lists anything missing.
- [ ] Command bar: `require(game.ServerStorage.Map.MapBuilder).build(Vector3.new(3000, 0, 0))`. Save the place.

## 3. First playtest: the important bit (30 min)
- [ ] Press Play, then **F3**: frame rate (aim for 60 on PC), ping, parts, traffic, pedestrians. Screenshot it.
- [ ] Ride straight off the spawn over the ramp: does the first wipeout feel funny? Does the camera follow?
- [ ] Do 3–4 deliveries: board, ride, the green light, the Delivered screen, coins flying in, level 2.
- [ ] Try the handling presets (Settings) and say which feels best, and what's wrong with it.
- [ ] Studio's **device emulator** (Test tab) → a phone: can you read and tap everything?
- [ ] **Screen-record 30–60 s** of all of this and send it to me. That's what I need most.

## 4. Uploads and ids (about 60 min, can be another day)
Upload in the Asset Manager (bulk import works); paste each id as `"rbxassetid://123…"`.
- [ ] **55 item icon sheets**, `art/export/items/sheet_01.png` … `sheet_55.png`, **in order** → `src/shared/ItemIcons.luau` (`sheets`).
- [ ] **35 UI icons** from `art/export/icons/` (menu, vehicles, upgrades, passes, products) → `src/shared/UiIcons.luau`.
- [ ] **14 sounds**, `art/export/audio/*.ogg` → `Config.Sounds` in `src/shared/Config.luau`.
- [ ] **Decals and sky**, `art/export/textures/` and `art/export/sky/` → `src/map/DecalIds.luau` (60 entries), then rebuild the city
      (step 2's last command, with `"day"` as a second argument).
- [ ] Until each is filled, the game shows a stand-in (lettered tile, built-in sound), so nothing breaks half-done.

## 5. Creator Dashboard (20 min)
- [ ] Create the **5 game passes** and **11 developer products** (names, prices and icons: `Config.Passes`,
      `Config.Products`, `art/export/icons/pass_*`, `product_*`) → paste their ids into `Config`. Anything left at 0
      isn't offered, so the store stays honest.
- [ ] **Server size: 20–24** (busy servers, and the server goal is sized per player).
- [ ] Title, description, genre (Simulation → Vehicle Sim), maturity questionnaire: copy from `art/marketing/STORE_PAGE.md`.
- [ ] Icon: `art/export/marketing/icon.png`; add `icon_b.png` and `icon_c.png` as an icon test if your account has it.
- [ ] Thumbnails: the order in `STORE_PAGE.md` for now; swap in real screenshots from step 3 as soon as you have them.
      Use 2-5 clearly different ones, all active (thumbnail personalization), nothing important along the bottom
      edge, and change them only with an update (see `ADVICE_CHECKLIST.md` §5).
- [ ] Make a Roblox Group (and a Discord if you like) and link it from the game page: where feedback comes from.
- [ ] Notifications (later): Engagement → Notifications, to message the players who opted in.

## 6. Launch
- [ ] Publish. Holiday Rush runs all December, so the earlier the better.
- [ ] Post the codes `LAUNCH` and `RAGDOLL` (or change them in `Config.Codes`).
- [ ] TikTok: real crash clips, 2–3 a day for two weeks.
- [ ] Ship something small every 1-2 weeks (plan in `ADVICE_CHECKLIST.md` §4).
- [ ] After a few days, check Dashboard → Analytics: how many players come back the next day. Under about 1 in 5:
      tell me where they quit, before spending on ads.
