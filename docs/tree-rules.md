# 分類規則：零件樹

這裡是零件工廠。零件照「它是什麼」分，不照「哪個遊戲在用」分。

**節點（node）＝資料夾，葉子（leaf）＝一個零件。**

這份管素材。做素材的程式放哪，看 [`../tools/README.md`](../tools/README.md)。

## 每一層只回答一個問題

| 層 | 問題 | 可以填什麼 | 誰能新增 |
|---|---|---|---|
| 1 | 誰能用？ | `base`（不分題材、不分畫風）、`styles` | 固定，不能加 |
| 2 | 什麼題材？ | `three-kingdoms`、`taiwan`、`modern` | 先問 owner |
| 3 | 什麼畫風？ | `lowpoly`、`realistic` | 固定，不能加 |
| 4 | 是什麼東西？ | `characters`、`buildings`、`nature`、`weapons`、`vehicles`… | 自己決定，先看有沒有現成的 |
| 5 | 哪一種？（可以不要） | `characters/recruit`、`buildings/shops`… | 自己決定 |

`third-party/` 不在這棵樹裡：那裡放要標名字的素材，照來源分，規則看 [`../third-party/README.md`](../third-party/README.md)。

`base` 沒有第 2、3 層，直接從第 4 層開始，例如 `base/textures/ground/`。

**前三層是「誰能用、題材、畫風」，東西本身只分第 4、5 兩層。** 還有第三種分法時不加深資料夾，用[標籤](#標籤)。

例：綠蠵龜同時是海底的、動物、龜、台灣有。資料夾只選一個：`styles/modern/realistic/nature/sea/green_turtle.glb`，也就是大家能用（`styles`）→ 現代 → 寫實 → 自然 → 海底。其他角度寫標籤：`"tags": ["sea", "animal", "turtle", "taiwan"]`，從哪一邊都找得到。題材選「現代」是因為牠不是台灣才有的造型；「台灣看得到」是標籤的事。

## 節點

1. 一個節點底下，**只放子節點，或只放零件，不要混放**。`README.md`、`index.json`、`manifest.json` 和共用貼圖 `tex/` 不算。
2. 零件只放在第 4 層或第 5 層。
3. 一個節點**超過 20 個零件就再往下分**；分出來不到 3 個的，先不要另開。
4. 最深到第 5 層。還想再分，多半是第 4 層分得不對。

## 葉子

5. 一個零件算一片葉子：主檔，加上遠看用的 `<名>_mid.glb`、`<名>_far.glb`。數素材時只算一個。
6. **一個零件只放一個地方。** 兩邊都說得通時，選「它是什麼」：廟裡的燈籠放 `lighting`，不放 `temple`。
7. 只差顏色不要另存一個檔，放白底版讓遊戲染色。
8. 能拆就拆：頭、盔、甲分開放，遊戲自己組。真的要整件的，跟零件放同一類，名字寫清楚。

## 名字

9. 資料夾和檔名用英文小寫，單字用 `_` 或 `-` 接。中文名寫在該層的 `index.json`。
10. 名字裡不要有遊戲名、版本號、日期、作者。
11. 檔名、原點、方向、零件名定了就不改。要大改就用新檔名。

## 標籤

寫在該層 `index.json` 每件的 `tags`。**只能用下表的詞**；要加詞，先改這張表。

<!-- tags:start -->
| 問題 | 詞 |
|---|---|
| 棲地 | `sea` 海底、`shore` 海岸、`valley` 溪谷、`forest` 山林、`roadside` 路邊坡、`farm` 農地、`garden` 庭園、`street` 街邊、`grassland` 草原、`sky` 天空 |
| 動物或植物 | `animal` 動物、`plant` 植物、`landform` 石頭地形 |
| 哪一類 | `fish` 魚、`coral` 珊瑚、`turtle` 龜、`mammal` 獸、`bird` 鳥、`seaweed` 海草海藻、`tree` 樹、`bamboo` 竹、`shrub` 灌木、`grass` 草、`herb` 草花、`fern` 蕨、`crop` 作物、`potted` 盆栽、`deadwood` 枯木、`stone` 石塊、`slope` 坡壁 |
| 地區 | `taiwan` 台灣看得到、`north_china` 華北 |
<!-- tags:end -->

- 自然類（`nature`、`animals`）每件必填：「動物或植物」一個、「哪一類」一個。棲地、地區知道才寫，棲地可以寫兩個以上。其他類可以不寫，碰到時順手補。
- 查：`python3 tools/catalog.py --tag 海底 動物`（中文、英文都行，兩個以上是「都要有」）。
- 改完跑 `python3 tools/catalog.py --update`，標籤會收進 `catalog.json`。用了表外的詞、自然類沒填、忘了更新，CI 都會紅（`tools/test_base_tags.py`）。

## 新零件放哪裡

1. 每個題材、每種畫風都能用？→ `base/`
2. 不是 → 選題材 → 選畫風 → 選種類。
3. 沒有合適的題材 → 停下來問 owner，附一個建議名字。
4. 只有一個遊戲會用到？**還是照上面放**。不是零件的東西（遊戲設定、版本檔、遊戲專用打包檔）放遊戲自己的倉庫。

## 搬動

2026-12-25 已經照這棵樹搬好。之後要再搬一個檔或資料夾：

1. `git mv` 過去，在 `tools/r2/moved.json` 加一行 `["新位置", "舊位置"]`（資料夾結尾要有 `/`，**只加不刪**）。之後的清單會同時寫新舊兩個名字，遊戲不用改、不用重新部署。
2. glb 用相對路徑抓貼圖的（`tex/…`、`../tex/…`），跟貼圖一起搬，不然會變白。只是往下搬一層、貼圖又是大家共用的，不要改 glb（改了新舊兩個名字就只有一個找得到貼圖）：照 `nature/tex` 的做法，放一個指到共用 `tex` 的捷徑（給本機工具用），再把用到的圖各寫一行進 `moved.json`（給遊戲用）。`tools/test_base_moved.py` 會逐件查貼圖找不找得到。
3. 跑 `python3 tools/catalog.py --update`，照片用 `tools/shots.mjs` 重拍。

舊名字只給已經做好的遊戲用。**新檔一律放新位置，新遊戲一律寫新位置。**

## 還留在 `games/` 的

每個遊戲的版本檔、設定、台詞、音效清單，和 `games/cloudball/body/`（球員身體的專用檔，要回 cloudball 倉庫）。模型不要再放進去。
