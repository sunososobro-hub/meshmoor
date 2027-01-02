# modern/realistic

## People

`athlete_normal.glb`, `athlete_slim.glb`, `athlete_power.glb`, `athlete_heavy.glb`: one man in four builds, plain shirt, knee-length sports trousers and socks. No logo, no hair on top (made to wear a cap), no animation.

- About 27,100 triangles, 1.86 m, metres, +Y up, facing +Z, 24 bones with identity rest rotation. All four share the same topology and bones.
- Recolour by material: `Shirt`, `Pants`, `Leather` (belt and feet), `Socks`, `Hair`, `Skin`, `EyeWhite`, `Iris`.
- The skin texture is not embedded: it loads from `../../base/textures/skin/`. Keep the folder layout or set your own map.
- The rig is not the 15-bone Three Kingdoms rig; those clips do not play on it without retargeting.

CC0 1.0: derived from the MakeHuman base mesh and targets (CC0) through cloudball `assets/players.b64.txt`. Rebuild with `base/tools/pack_to_glb.py`.

## Cruise-ship furniture and fittings (26)

An ageing luxury liner: mahogany, brass, red velvet, cream paint. `index.json` lists every model with Chinese name, size, triangle count, and its movable parts.

- Metres, base at y = 0, front faces +z. Things that hang on a wall have their back at z = 0; the ceiling lamp has its top at y = 0.
- Movable parts (doors, trunk lid, slot lever, roulette wheel, shower curtain, seat) are separate nodes with the origin on the hinge or axle: just rotate the node.
- `buffet_table`, `kitchen_counter` and `balcony_railing` are 1.6 m wide and can be placed end to end.
- Textures are shared in `tex/`, not embedded: keep the folder layout. Soft shadows are baked into vertex colours (`COLOR_0`).
- All geometry and textures are made by code: `tools/kits/rooms/textures.py` and `tools/kits/rooms/shapes.py` (`pip install bpy opencv-python-headless`). Change a shape there and run `python3 tools/kits/rooms/shapes.py <name>`. `display_case` and `costume_rack` (with its `_mid`) come from `tools/props/furniture/showcase.py`, `beach_cabin` and `ad_board` from `tools/props/furniture/leisure.py`. `roulette_table`, and `roulette_skirt`, `lounger_towel` (each with its `_mid`) come from `tools/props/furniture/hiding.py`. `grand_piano`, and `folding_screen`, `theatre_seat`, `prop_trunk` (each with its `_mid`) come from `tools/props/furniture/salon.py`, their pictures from `python3 tools/props/furniture/salon_tex.py styles/modern/realistic/tex`; they have material names of their own (`FrenchPolish`, `Plush`, `PianoLacquer`, `Hide` ...). `watertight_door`, `fire_box` and `emergency_phone` (with its `_mid`) come from `tools/props/fittings/alarms.py`; `trash_cart` from `tools/props/furniture/carts.py`, `staff_locker`, `laundry_cart` and `roll_cage` (both with `_mid`) and `towel_cart` from `tools/props/furniture/backstage.py`, `bookcase` and `double_bed` (with its `_mid`) from `tools/props/furniture/cabin.py`; `grand_stair`, `service_stair`, `gallery_edge`, `pipe_rack` and `skylight` from `tools/buildings/deck_interiors/stairs.py`; the door's `leaf` is one mesh, a child of `body`.
- Reference sheets: `docs/refs/cruise/`.
- People in `characters/`: 8 passengers and crew, each with a `_zombie` on the same body, first person hands, and `people_clips.glb` with every motion. `people_moves.glb`: everyday walking, jogging, running and three ways of standing with both hands free, feet that do not slide, and holding a forearm up to be looked at (`tools/people/moves.py`). Made by `tools/people/passengers/people.py` (needs the MakeHuman data, see its top); 15-bone rig shared with the `civ_*` villagers. The two crew members then get their uniform from `tools/people/passengers/crew.py`: running `people.py` for them brings the old torn shirt back.

CC0 1.0, original work: designed with the owner's own AI-generated reference images.

## Motorway (14)

`highway/`: barriers, sign gantries, blank green signs, kilometre and speed plates, tall lamps. Metres, ground at y = 0, +z is the side the traffic sees; each with `_mid` and `_far`. Made by `tools/props/street/highway.py`; its top says how the parts join, `index.json` has the sizes and mounts.

- `concrete_barrier` and `steel_guardrail` are 4 m along x; a gantry is `gantry_leg`, bays of 2 m (`gantry_bay`), `gantry_leg`: a wider road gets more bays, nothing is stretched.
- Plates hang with their origin on the points `sign` in `extras.sockets` of `gantry_bay` and `sign_cantilever`. Nothing is written on them: `face_front` (and `face_back` of `kilometre_plate`) is the blank, with one whole picture (0..1) across it. The white line and the red ring are around it, not on it.
- `head` in `extras.sockets` of the lamps is where the light leaves them; the glowing face is the material `Lamp`.

CC0 1.0. Shapes follow the usual published dimensions of such things (New Jersey barrier 0.81 m high and 0.61 m wide, W-beam 0.31 m); the sizes of the plates and the gantry are estimates.

## The liner and its decks

`vehicles/ocean_liner.glb` is the whole ship from outside: 330 m, bow towards +z, waterline at y = 0. The other parts build four walkable decks (crew passage, indoor street, cabins, top deck).

- Wall pieces (`interiors/walls/`) are 1.6 m wide and 3.4 m high with their back at z = 0; `gallery_edge` has the floor at y = 0 and hangs 0.6 m below it; stairs rise 4 m over 6.4 m from +z to -z.
- `<name>_mid.glb` is a light copy for scenes with hundreds of pieces. Made by `tools/props/lod.mjs`.
- Rebuild: `python3 tools/vehicles/boats/ship_textures.py styles/modern/realistic/tex`, then `python3 tools/kits/rooms/ship.py [name ...]`. The lifeboat (node `cover` is the lid, hinge on the +x side): `python3 tools/vehicles/boats/lifeboat.py`. The bar (`bar_counter`, `bar_shelf`): `python3 tools/props/furniture/bar.py`. The dining set (`round_table`, `buffet_table`, both with `_mid`, `kitchen_counter`, `kitchen_cupboard`): `python3 tools/props/furniture/dining.py`. Its own materials `SteelSheet`, `Napery`, `Jacquard`, `GoldSatin`, `Gilt` and `Crystal` get their pictures from `python3 tools/props/furniture/dining_tex.py styles/modern/realistic/tex`. The generator set and the washing machine (`engine_block`, `washing_machine`): `python3 tools/props/machines/machines.py`. The two planters (`planter_tree`, `round_planter`): `python3 tools/nature/plants/planters.py`. The chandelier, `tube_lamp` and `lamp_post`: `python3 tools/props/lighting/lamps.py`. `cargo_crates`, `luggage_pile` and `ceiling_lamp` (with its `_mid`): `python3 tools/props/cargo/freight.py`; their boards, stitched hide and sheet of stencils and labels (all names invented) come from `python3 tools/props/cargo/freight_tex.py styles/modern/realistic/tex`.

All original, CC0. Layout follows how large liners are arranged in general; no real ship, name or logo is copied.

## Off-road trucks and river valley (20)

An old off-road truck and a grey slate valley in the rain. `index.json` lists sizes, triangle counts, movable parts and their pivots. Most have `_mid` and `_far` copies. Pictures are inside the files, except the leaves and bark in `nature/forest/tex/`.

**Truck** (`vehicles/offroad_*`), our own design: no real make, badge or plate.
- `offroad_body` comes without wheels. Recolour with the colour of material `Paint` (default yellow). Moves: `door_l`, `door_r` (about y), `tailgate` (hinge at its foot, about x), `hood`. The mud on the paint is a thin see-through layer of its own (material `Mud`, webp picture), so it stays mud-coloured when `Paint` changes.
- `offroad_wheel` turns about x, outside towards +x; turn it 180 degrees about y for the right side. Places: x = +-0.80, y = 0.44, z = 1.20 (front) and -1.15 (rear).
- `offroad_roof_rack` goes at (0, 1.846, -0.68).
- `offroad_cockpit` is the inside seen by the driver, same origin as the body. Hide the body's `cabin` and `windshield` when it is in. Eye about (0.36, 1.50, -0.12) looking to +z. Moves: `wiper_l`, `wiper_r` (about the glass normal), `steering_wheel`, `mirror`. `steering_wheel` turns about its pivot (0.36, 1.115, 0.075) and its own axis, the unit vector (0, 0.4695, -0.8829) in model coordinates, out of the hub towards the driver: a positive angle is a turn to the left. Turned about z alone the rim wobbles. All of this is in its `extras.sockets` too (`view_driver`, `steer_axis`, `wiper_l_axis`, `wiper_r_axis`, `vehicle_footprint`; docs/vehicle-sockets.md): read it from there, and another cockpit fits without a change in the game.

**Pickup** (`vehicles/pickup_body`), double cab, also our own design; made to be flooded, with a full `cabin` behind the glass.
- Uses `offroad_wheel` at x = +-0.85, y = 0.44, z = 1.62 (front) and -1.68 (rear). Recolour with `Paint` (default dark grey).
- Moves: `door_fl`, `door_rl` (left, about y, open = -1.0 rad), `door_fr`, `door_rr` (right, +1.0), `tailgate` (about x, open = -1.4), `hood`. `bed_rack` (rack, boards, water cans) can be hidden.
- 56,000 triangles: use `_mid` beyond about 15 m.

**Props**: `crate_tool` (moves: `lid`), `duffel_bag`, `radio_mobile` (loose part `mic`), `tow_rope`.

**Valley** (stones, driftwood and slope in `nature/valley/`, plants in `nature/forest/`)
- `slate_bank` is a 6 x 4 m patch with sunken edges: overlap them. `slate_cliff` (14 x 9 m) and `forest_slope` (90 x 62 m, for 40 m away or more) have a front only; put trees in front of the slope.
- Trees and shrub: cut-out leaves (`MASK`), webp pictures (`EXT_texture_webp`). Always draw them with InstancedMesh. `silvergrass` is real blades with `uv` and `uv1` like the dry grass in `three-kingdoms/realistic/nature`.
- Water, spray, drops on the glass and mist belong to the game.

CC0 1.0, original work, all made by code: `tools/vehicles/trucks/` (`vehicles.py`, `pickup.py`) and `tools/props/cargo/gear.py`, then `tools/kits/offroad/pack.py`; the river stones are `tools/nature/stones/river.py`, the valley plants `tools/nature/plants/valley/plants.py`. Body, wheel and roof rack now come from `tools/vehicles/trucks/truck.py` (run it after `vehicles.py` and `pack.py`); `slate_cliff`, `slate_bank` and `forest_slope` from `valley_field.py`.

## Everyday cars (`vehicles/cars/`): saloon, hatchback, city car, coupe, nineties saloon

Our own designs: no real make, no badge, the plates are blank. Made by `tools/vehicles/cars/sedans.py` (then `sedans_pack.py`), CC0.

- `sedan_body`, `hatchback_body`, `citycar_body`, `coupe_body`, `sedan_90s_body` come without wheels. Empty nodes `wheel_fl`, `wheel_fr`, `wheel_rl`, `wheel_rr` mark the hubs (right-hand ones are already turned round): hang a copy of the wheel there. `index.json` -> `wheels` says which wheel, its places and its scale.
- `car_wheel_alloy` and `car_wheel_cap` turn about x, outside towards +x, radius 0.32 m.
- Recolour with the colour of material `Paint`: its picture is white, the default colour is only a factor.
- Nodes: `door_*` (left ones open with about -1.0 rad about y, right ones +1.0), `hood`, `trunk` or `tailgate`, `headlight_l`, `headlight_r`, `taillight_l`, `taillight_r`, `bumper_front`, `bumper_rear`, `steering_wheel`, `cabin`, `plate_f`, `plate_r` (hide them or put your own text on `Plate`). Pivots are in `index.json`.
- Lamps: make `Headlight`, `Taillight` and `Indicator` glow to switch them on.
- Around 50,000 / 13,500 / 3,500 triangles: use `_mid` beyond about 12 m, `_far` beyond about 40 m.

## Work trucks (`vehicles/cars/truck_*`): drop-side, canvas, box, garbage, concrete mixer

Lorries as they are seen in Taiwanese streets. Our own designs: no real make, badge, office name or plate (plates are blank: nodes `plate_f`, `plate_r`). Made by `tools/vehicles/trucks/trucks.py`, CC0.

- Bodies: `truck_flatbed`, `truck_canvas`, `truck_box`, `truck_garbage`, `truck_mixer`, each with `_mid` (beyond about 12 m) and `_far` (beyond about 40 m). They come without wheels.
- Wheels: empty nodes `wheel_*` carry place, turn and scale: hang a copy of the wheel named in `index.json` (`wheel`) on each. A wheel turns about its own x. Outer rear wheels of a pair are put on the other way round, so they show their hollow side, as on real lorries.
- Recolour with the colour of the materials `Paint` (cab), `Canvas`, `Box` (cargo box), `Body` (garbage container), `Drum` and `Stripe` (mixer): the pictures under them are white.
- Moves (radians, from the pivots in `index.json`): `door_l` about y -1.0, `door_r` +1.0; `gate_l` about z -1.57, `gate_r` +1.57, `tailgate` of the two open lorries about x -1.57; `cargo_door_l` about y -1.8, `cargo_door_r` +1.8, `side_door` -1.8; garbage: `tailgate` about x +0.9, `packer` about x (it hangs on `tailgate`, with the foot boards and back lamps); mixer: `drum` spins about its own z (the slant is in the node), `chute` swings about y.
- Lamps are nodes (`headlight_l`, `headlight_r`, `taillight_l`, `taillight_r`, `marker_lamps`, `beacon*`): light up `Headlight`, `Taillight`, `Indicator`, `Reverse`, `Beacon`. Seats, dash and `steering_wheel` are inside; hide `cabin` far away.
- Hide `canvas` on `truck_canvas` for the bare hoops.

## The drowned, a truck driver and a rescue rope (11)

- `apparitions/drowned_1` to `drowned_9`: nine different people, men and women, standing still, faces turned into a spiral. Turn the picture of material `SpiralFace` (centre 0.5, 0.5) to make the face move; share it with the emissive map. Meant for murky water, 3.5 m or more away. Feet at y = 0.
- `characters/driver_man`: a man seated with his hands out to a wheel, same 24 bones as `athletes/`. Turn bone `head`. In `vehicles/pickup_body` he sits at (0.40, 0.02, 0.13).
- `props/rescue_rope`: hangs down, origin at the top of its `loop`. Flat tow strap with a sewn eye; made by `tools/props/fittings/rope.py` (run it again after `build.mjs`, which still writes the old round one).
- All made by `tools/people/drowned/build.mjs`: change a line in `PEOPLE` and run it again. The driver's clothes, boots, cap and hair come from `tools/people/drowned/driver.py`: run it after, on the file `build.mjs` made.

CC0 1.0. Bodies derived from `athletes/athlete_normal.glb` (MakeHuman, CC0); the rest is original work.

## Bank beside a road (10): `nature/bank/`

What covers a slope beside a road: knee-high grass, low grass that lies over the kerb, grass with seeds, a patch 2.7 m wide for further away, and three slate stones (boulder, slab, shard) that sit half in the earth. The grass is bent blades coloured by their corners, 144 triangles near, 32 to 48 `_mid`, 26 to 39 `_far`, no picture; base at 0. `TEXCOORD_0.y` and `TEXCOORD_1.x` = how much a corner moves in the wind. `earth_bank` is a bare slope of soil with stones in it, 3.6 x 2.0 m and 1.1 m high, to be placed by itself; its higher back is towards -z. The stones and the slope share one set of PBR maps, `tex/bank_stone_{c,n,orm}.webp` (orm: R occlusion, G roughness; no light or shade in the colour), so all of them fit in one draw call.

| | near | `_mid` | `_far` |
|---|---|---|---|
| `bank_boulder` | 396 | 196 | 102 |
| `bank_slab` | 396 | 194 | 66 |
| `bank_shard` | 298 | 138 | 22 |
| `earth_bank` | 1,110 | 350 | 90 |

Grass by `tools/nature/plants/bank.py`, stones and slope by `tools/nature/stones/bank_pbr.py` (colour and relief from ambientCG Rock023, Rock051, Ground103, all CC0); the grass and stones are laid out and drawn by `bankRules` and `createForestAround` of partmoor. CC0 1.0.

`bank_face_a` and `_b` (its mirror) are bare rock for land too steep for grass: patches 14 m wide and 8 m deep, stored without the slope they lie on (y = height over the slope, -z uphill). Add the slope when drawing (`lean` in partmoor): they never float, and look like a cliff on slopes of 0.9 to 2.2 metres per metre. Overlap them. 2,300 triangles, 760 `_mid`, 140 `_far`, one picture `tex/bank_face_c.webp`. Made by `tools/nature/stones/bank_face.py` from `slate_cliff`.

## Hill wood (13): `nature/forest/`

Trees and undergrowth of a warm, wet hill wood, made to be drawn by the thousand: two slim broadleaf trees with bare limbs, two round ones, two Japanese cedars, two saplings, a clump of bamboo, a wild shrub, roadside weeds with small white flowers, a fern, a giant taro. `silvergrass` and the two big valley trees with their shrub are in the same folder.

| | triangles | use |
|---|---|---|
| `<name>` | trees 900 to 2,100, undergrowth 100 to 260 | up to about 30 m |
| `<name>_mid` | trees 180 to 450, undergrowth 20 to 46 | 30 to 85 m |
| `<name>_far` | trees 48, undergrowth 6 | beyond: pictures of the near one, three from the sides and one from above |

- One mesh and one material each. All near and mid files share `tex/forest_c.webp` and `forest_n.webp`, all far ones `tex/forest_far_c.webp`: load each picture once and draw with instancing.
- Normals point out from the crown, so a tree is lit as one round thing. For the best look do not turn the normal round on the back of a leaf, and fade a card that is seen from its edge.
- `COLOR_0` is how much light gets in there. `TEXCOORD_1`: x = how much it moves in the wind (0 is wood, above 0.05 is leaf), y = a number per branch.
- Small copies of a cut-out picture lose their leaves: lower the alpha cut-off with distance.
- Metres, foot at y = 0 (trunks go 0.35 m into the ground), +y up. Scale 0.75 to 1.25 for more sizes.
- Remake: `python3 tools/nature/plants/forest/atlas.py`, `python3 tools/nature/plants/forest/trees.py`, `node tools/nature/plants/forest/bake.mjs`, `python3 tools/nature/plants/forest/trees.py far`.

CC0 1.0, original work, all drawn by code; no photograph and nobody else's model.

## 綠蠵龜（`nature/sea/green_turtle.glb`）

成龜，背甲 1 公尺，含鰭寬 1.35 m、頭尾長 1.32 m。頭朝 +z、背朝 +y，原點在背甲中間（和別的零件「底部在 y = 0」不同：游泳的東西）。一個網格、一個材質 `turtle_skin`、一張底色圖（webp）。近 3,060 三角形、512 圖；遠 `_far` 967 三角形、384 圖。兩級同一副骨架、同樣的動作。`COLOR_0` 是烤好的遮蔽（灰階，乘在底色上）。

- 動作（都能循環，頭尾同姿勢）：`swim` 慢游 4 秒、`graze` 低頭吃海藻 6 秒（咬三口，嘴會開）、`breathe` 抬頭換氣 6 秒（2.1～3.3 秒張嘴）。位移只有原地小幅起伏，前進、下潛由遊戲移動整隻
- 骨頭：`root` → `neck` → `head` → `jaw`；`root` → `tail`；`root` → `arm_l` → `hand_l` → `tip_l`（前鰭）；`root` → `leg_l` → `foot_l`（後鰭）；右邊是 `_r`。`_l` 是動物的左邊（+x）。靜止姿勢沒有旋轉，要自己轉就轉這些節點
- 不用骨架也行：靜止姿勢鰭是攤開的，partmoor `shoal` 的 `createManta`（`rigid` 約 0.55）可以直接拍前鰭
- 自製，CC0 1.0：`python3 tools/nature/sea/turtle.py`，再跑 `tools/bake.py`

## 珊瑚（`nature/sea/coral_*.glb`）

台灣西南海域淺海的珊瑚：`coral_table` 桌形（寬 1.2 m、高 0.52）、`coral_branch` 分枝（寬 0.75、高 0.41）、`coral_brain` 腦紋團塊（寬 1.0、高 0.65）、`coral_soft` 皮革狀軟珊瑚一大兩小（寬 0.85、高 0.41）。實際大小，公尺；原點在底部中間，底座往下多 4 公分，地不平也不會懸空。

一個網格、一個材質、一張底色圖（近 512、遠 `_far` 256），`COLOR_0` 是烤好的遮蔽和深淺。近 990～3,300 三角形，給身邊幾公尺用；`_far` 140～270 三角形，給大量重複畫的用。要換顏色就整體染色，不另存檔。自製，CC0 1.0：`python3 tools/nature/sea/corals.py`，再跑 `tools/bake.py`。

## 熱帶魚（`nature/sea/fish_*.glb`）

`fish_butterfly` 漂浮蝴蝶魚 18 cm、`fish_sergeant` 條紋豆娘魚（雀鯛科）16 cm、`fish_parrot` 綠鸚哥魚 32 cm、`fish_idol` 角蝶魚 20 cm。實際大小，公尺。鼻朝 +z、背朝 +y，原點在身體長度中間：直接給 partmoor `shoal` 的 `createShoal` 用，不用 `facing`。沒有骨架和動畫，擺尾由顯卡做。

一個網格、一個雙面材質 `fish_skin`（鰭是單片）、一張底色圖（近 512、遠 `_far` 128），左右兩側共用。近約 400～460 三角形，`_far` 約 100～115。自製，CC0 1.0：`python3 tools/nature/sea/fish.py`，再跑 `tools/bake.py`。

## 海草與海藻（`nature/sea/seagrass.glb`、`nature/sea/sargassum.glb`）

`seagrass` 泰來藻一叢（寬約 0.9 m、高 0.28），海龜吃的那種；`sargassum` 馬尾藻一叢（高 0.47 m，有小氣囊）。實際大小，公尺；原點在海底中間，根往下 3 公分。

葉片是真的三角形，不用去背圖，沒有透明排序問題；材質雙面。`COLOR_0` 根部最暗。近約 1,900～2,000 三角形，`_far` 約 250。要隨水流擺動，照頂點高度 y 推即可（y = 0 不動）。自製，CC0 1.0：`python3 tools/nature/sea/seagrass.py`，再跑 `tools/bake.py`。

## Street pots (3): `nature/pots/`

A clay pot, a brown plastic pot and a polystyrene box grown full, as they stand along Taiwanese house fronts. `<name>` 140 to 240 triangles (up to about 20 m), `<name>_mid` 74 to 120.

- Also in this folder, from the cruise ship: `potted_palm`, `planter_tree`, `round_planter`, `hedge_box`. Their pictures are the shared ones of `tex/`, reached through the link `nature/tex`.
- One mesh, one material, one shared picture `tex/pots_c.webp` (its leaves are cut from the hill wood's). Draw them like the hill wood: cut-out, both sides, do not turn the normal round; `COLOR_0` is how much light gets in.
- Metres, foot at y = 0. CC0 1.0, made by `tools/nature/plants/pots_real.py`.

## Street cars: SUVs, vans, taxi

`vehicles/cars/`, made by `tools/vehicles/cars/vans.py`. Our own designs: no real make, badge, plate or company name. All have `_mid` and `_far`; sizes, moving parts and wheel places (`note`) are in `index.json`.

- Bodies come without wheels. A wheel turns about x, outside towards +x; turn it 180 degrees about y for the right side.
- Recolour with the colour of material `Paint` (white picture underneath). Number plates are blank.
- Moves: `door_fl`, `door_rl` (left, about y, open = -1.0 rad), `door_fr`, `door_rr` (right, +1.0), `tailgate` (about x, open = +1.2), `hood` (about x, open = -0.7), `steering_wheel`.
- `mpv` and `van_box` have sliding rear doors: move `door_rl` / `door_rr` 0.07 out in x, then back in z (`note` says how far). `van_box` has no `hood`.
- `taxi_estate`: `roof_sign` is the light box (material `SignLamp`); hide it for an ordinary estate car.
- Lamps are nodes of their own (`headlight_l`, `headlight_r`, `taillight_l`, `taillight_r`): light up their materials `Headlight`, `Taillight`, `Indicator`.
- Seats, dashboard and wheel are in `cabin` and `steering_wheel`; hide both far away.

CC0 1.0, original work, all made by code.

## Big and official cars: city bus, coach, ambulance, patrol car, fire engine

`vehicles/cars/`, made by `tools/vehicles/cars/service.py`, CC0. Our own designs: no real make, badge, unit name or plate; the ambulance has no protected emblem. Letters (救護車, 警察, 消防車) sit in node `marking`, those on a door or bonnet in `marking_<door>` (a child of it, so they move along); hide them if not wanted.

- `bus_city`, `coach`, `ambulance`, `police_car`, `fire_engine` come without wheels. `index.json` -> `wheels` says which wheel goes where (`file`, and `file_rear` where the back axle has twin tyres; places are for the left side, put a second one at -x turned 180 degrees about y). Wheels turn about x: `service_wheel_large` (front of big ones), `service_wheel_dual` (twin, behind), `service_wheel_small`.
- Recolour with materials `Paint` and `Accent` (second colour); their pictures are white.
- Flashing lights are nodes: `beacon_l`, `beacon_r` (roof bar), and `beacon_front_*`, `beacon_side_*`, `beacon_rear_*` where fitted. They share materials `Beacon_red` / `Beacon_blue`: clone the material before making one node glow. Lamps: `headlight_*`, `taillight_*`, `indicator_*`; `worklight` on the ambulance and fire engine.
- Doors, `steering_wheel`, `monitor` (water cannon), `stretcher`, `hood` turn or move about the pivots in `index.json`. Route signs of the bus: `sign_front`, `sign_side`, `sign_rear`.
- Use `_mid` beyond about 20 m and `_far` beyond about 60 m.

## Townhouse furniture (`furniture/home/`)

`sofa`, `coffee_table`, `tv_cabinet`, `fridge`: a living room and kitchen of today. Metres, base at y = 0, front +z, centred (put the -z side against the wall), shared textures in `tex/`, soft shadows in `COLOR_0`. The family altar is `../../taiwan/realistic/furniture/altar_table.glb`. CC0 1.0, all made by code: `python3 tools/props/furniture/furniture.py`.

## Ruined-city street pieces

`street/`, `vehicles/wrecks/` and two things in `props/` (military backpack, arm bandage). Metres, front +z; `fire_escape` has its back at z = 0, its drop ladder ends 0.9 m above y = 0; `pole_fallen` starts at its stump (origin) and runs towards +x; `litter_*` are patches meant to be repeated and turned. One shared picture, `tex/debris_c.jpg` (16 tiles), with tint and soft shadow in `COLOR_0`. All made by code: `python3 tools/props/street/apocalypse.py [name ...]` (needs numpy, scipy, pillow); `vehicles/wrecks/sedan_wrecked.glb` is our `sedan_body_mid` crumpled and rusted by `python3 tools/vehicles/wrecks/wreck.py`. No text, no logo.

## 車站零件（5）：月台門、紅橫樑、八角窗、長椅、資訊牌外框

蓋車站裡面用的，配 `base/textures/railway/` 的車站材質（天花板、牆磚、導盲磚、橘浪板、灰金屬板；一張鋪多大看 [`base/README.md`](../../../base/README.md)）。都有 `_mid`、`_far`，節點名三級相同。沒有業者標誌、沒有文字。公尺，底在 y = 0，+z 是乘客那一側，x 沿著月台。

| 檔 | 尺寸（寬 × 高 × 深） | 接法 |
|---|---|---|
| `fittings/platform_gate` | 4.00 × 1.34 × 0.19 | 每 4 m 放一段，左右直接相接，兩段的半根柱子合成一根。滑門 `gate_L` 沿 x 移 -0.92、`gate_R` 移 +0.92 是全開，門洞淨寬 1.84。底座深 0.18，離月台邊留 7 cm 以上 |
| `interiors/structure/station_beam_red` | 4.00 × 0.45 × 0.17 | 每 4 m 一段。兩面中間各有 3.86 × 0.35 m 的平面可以貼字。換色改材質 `PaintRed` 的顏色 |
| `interiors/structure/light_room` | 5.00 × 2.70 × 4.00 | 預烤光照的示範房間，附沙發、茶几、書架、兩盞燈；旁邊兩張 `light_room_day.webp`、`light_room_night.webp` 是烤好的光。怎麼烤看 `docs/light-bake.md`，由 `tools/buildings/rooms/light_room.py` 產生 |
| `fittings/window_octagon` | 1.20 × 1.20 × 0.16 | 牆上開對邊 1.12 m 的八角洞（平的一邊朝下），洞中心在零件底往上 0.60 m；牆厚中心放 z = 0，牆厚 12 cm 剛好夾住 |
| `furniture/leisure/platform_bench` | 1.80 × 0.85 × 0.51 | 椅背在 -z，離牆 30 cm 以上 |
| `fittings/info_board_frame` | 1.48 × 2.15 × 0.32 | `face_front`、`face_back` 是空白牌面，1.19 × 1.24 m，UV 是整張 0..1，換材質 `InfoFace` 的貼圖就能放內容 |

- 材質：`EnamelSteel`（烤漆，顏色在 `COLOR_0`）、`PaintRed`、`InfoFace`、`Glass`（透明，只有係數）、`WoodRaw`（長椅木條，縮小的 `surface/wood_raw`，ambientCG Wood096，CC0）。前四種是平滑表面，不用貼圖。`COLOR_0` 也含淡淡的遮蔽。
- 遠近：`_mid` 大約 12 m 外，`_far` 大約 35 m 外（推測值，遊戲裡未實測）。
- 擺起來的樣子：[示意月台](../../../docs/shots/refine/522-platform.jpg)、[三級比較](../../../docs/shots/refine/522-parts.jpg)。
- 自製，CC0 1.0：`python3 tools/props/fittings/station.py`（會順便烘焙並寫進 `index.json`）。

## 電車（`vehicles/rail/`，5）：車頭、中間節、連通道，車內另外一檔

坐在裡面看風景用的都會電車，自己設計，沒有業者標誌、編號、文字。公尺，y = 0 是軌面，+z 往前，**+x 是左邊**，原點在車中央。

| 檔 | 是什麼 | 三角形 近／中／遠 | 繪製次數 |
|---|---|---|---|
| `metro_head` | 車頭外觀 | 20,433／4,745／1,129 | 24／19／7 |
| `metro_middle` | 中間節外觀 | 18,080／4,152／880 | 22／17／5 |
| `metro_gangway` | 連通道 | 1,230／466／160 | 5／5／4 |
| `metro_head_cabin`、`metro_middle_cabin` | 車內，只有近和 `_mid` | 57,666／8,154、65,792／8,346 | 5／5 |

- **怎麼疊**：車內和外觀放同一個位置。近級外觀的玻璃是透明的、殼只有外面那一面，**一定要配車內**：自己坐的那節配近級車內，其他節配 `_cabin_mid`。`_mid`、`_far` 的玻璃是不透明深色，不用載車內。
- **尺寸**：車身長 23.50、寬 3.18、車頂 3.75（含空調 3.96），地板 1.10，標準軌，輪徑 0.86，軸距 2.20。車窗寬 2.56、高 1.22（下緣離地板 0.74），坐著的眼高是離地板 1.20。
- **接車**：兩節車身中間空 0.60，所以兩節中心相距 24.10；連通道放在正中間（車中心往前或往後 12.05）。最後一節用車頭轉 180 度。彎道上 `half_f` 跟前車轉、`half_r` 跟後車轉，`sleeve` 留在中間遮縫。
- **節點**：`bogie_f`、`bogie_r` 在 z = ±7.25，繞自己的 y 轉；底下的 `bogie_*_axle_1/2` 繞 x 轉就是輪子在滾。`doors_left_f`、`doors_left_r`、`doors_right_f`、`doors_right_r`：同一側往前滑、往後滑的門各一個節點（一側三個門口一起開，省繪製次數）。
- **開門**：根節點 `extras.slide`，每個門節點兩個位移：先往外 0.05，再沿車身 ±0.73。門開著會比車身寬約 3 公分，月台邊要留空。
- **掛點**：根節點 `extras.sockets`。`view_window_left_1/2`、`view_window_right_1/2`：從對面長椅坐著看左邊／右邊車窗；`view_front`（只有車頭）：往前看。每個是兩點：眼睛的位置、視線往前 1 公尺的點。另有 `coupling_f/r`（接車點）、`door_left/right`（門口，地板高）、`bogie_f/r`。
- **遠近**：`_mid` 大約 40 m 外，`_far` 大約 120 m 外（推測值，遊戲裡未實測）。`_far` 的車門和輪軸併進車身和轉向架，沒有獨立節點。
- **材質**：`TrainPaint`、`TrainDark`、`CabinPanel`（平滑表面，顏色在 `COLOR_0`）、`SeatFabric`（共用的 `surface/fabric`）、`FloorVinyl`（程式產生的地板花紋）、`GlassOut`（從外面看是深色）、`GlassIn`（從裡面看幾乎全透明）、`GlassDark`（中遠級）、`HeadLamp`、`TailLamp`、`LampStrip`。前後端要換亮燈，改 `HeadLamp`、`TailLamp` 的自發光。
- 圖：[外觀](../../../docs/shots/refine/521-outside.jpg)、[車內](../../../docs/shots/refine/521-inside.jpg)、[三級](../../../docs/shots/refine/521-levels.jpg)、[和概念圖比](../../../docs/shots/refine/521-concept.jpg)。
- 自製，CC0 1.0；座椅布紋是 ambientCG Fabric083（CC0）：`python3 tools/vehicles/rail/metro.py`。
