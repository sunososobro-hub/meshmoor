# PBR 全庫 dry-run

掃描基準：main `05a7d05`。逐槽明細：[dry-run-slots.csv](dry-run-slots.csv)。重做：`python3 tools/pbr_gate.py --report <資料夾>`。

- GLB：1052
- 實際繪製的材質槽：2923
- 沒有 baseColor 貼圖的槽：1902（分布在 653 個 GLB；只是事實，不等於違規）
- 讀取失敗：0

| 狀態 | 代碼 | 材質槽／檔 | GLB 數 |
|---|---|---:|---:|
| 合格 textured PBR | PASS | 0 | 0 |
| 核准 factor-only | EXEMPT_FACTOR | 0 | 0 |
| 核准 special | EXEMPT_SPECIAL | 0 | 0 |
| 未分類 | UNCLASSIFIED | 2913 | 1038 |
| 缺必需圖 | MISSING | 0 | 0 |
| 疑似不匹配／待審 | REVIEW | 10 | 10 |
| 無可見 mesh | NO_MESH | 11 | 11 |

## REVIEW 範例
- `styles/modern/realistic/furniture/home/fridge.glb` merged：有部件的 UV 全部落在同一點，貼圖只取到一個像素
- `styles/modern/realistic/furniture/service/luggage_pile.glb` Iron：有部件的 UV 全部落在同一點，貼圖只取到一個像素
- `styles/taiwan/lowpoly/buildings/shop_flower_2f.glb` tex：有部件的 UV 全部落在同一點，貼圖只取到一個像素
- `styles/taiwan/lowpoly/buildings/shop_generic.glb` tex：有部件的 UV 全部落在同一點，貼圖只取到一個像素
- `styles/taiwan/lowpoly/buildings/shop_noodle.glb` tex：有部件的 UV 全部落在同一點，貼圖只取到一個像素

## UNCLASSIFIED 範例
- `phone/styles/three-kingdoms/realistic/characters/wei_spear.glb` Soldier：沒有審查紀錄
- `phone/styles/three-kingdoms/realistic/characters/wei_spear.glb` MHSkin：沒有審查紀錄
- `phone/styles/three-kingdoms/realistic/characters/wei_spear.glb` Hair：沒有審查紀錄
- `styles/modern/lowpoly/ballpark/detailed/bases.glb` m0：沒有審查紀錄
- `styles/modern/lowpoly/ballpark/detailed/bases.glb` m1：沒有審查紀錄

## NO_MESH 範例
- `styles/modern/realistic/characters/people_clips.glb` ：
- `styles/modern/realistic/characters/people_moves.glb` ：
- `styles/three-kingdoms/lowpoly/anims/basic.glb` ：
- `styles/three-kingdoms/lowpoly/anims/elder.glb` ：
- `styles/three-kingdoms/lowpoly/anims/farmer.glb` ：
