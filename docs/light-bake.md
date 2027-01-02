# 預烤光照（partmoor#285）

把不會動的場景的光先算好：軟陰影、從窗戶進來的天光、牆面互相反過來的顏色。遊戲裡只讀一張圖，用 partmoor 的 `bakedlight` 套上。

```
pip install numba --break-system-packages            # 沒有也能跑，慢約一百倍
python3 tools/light_bake.py 房間.light.json --draft   # 光線少，先看燈擺得對不對
python3 tools/light_bake.py 房間.light.json
python3 tools/bake.py 房間.glb                        # 入庫前照舊壓一次
```

進：一個 glb、一份設定。出：同一個 glb 加上第二組 UV（`TEXCOORD_1`），和每組光一張 `<out>_<名字>.webp`。有哪幾組光、圖檔名、倍率寫在 glb 場景的 `extras.bakedLight`，每個節點的 `extras.baked` 是它在圖上的位置。原本的頂點、材質、貼圖不變；一個頂點剛好在兩塊交界時會變成兩個。

## 設定

```json
{
  "in": "room_raw.glb", "out": "room.glb", "size": 512, "skip": ["door*"], "clear": ["Lamp"],
  "sets": {
    "day":   { "top": 4, "sky": { "top": [1.9, 2.5, 3.5], "horizon": [3.4, 3.6, 3.8], "below": [1.1, 1.05, 0.9] },
               "lights": [{ "kind": "sun", "to": [-1, 0.78, 0.22], "color": [1, 0.9, 0.74], "intensity": 9, "degrees": 1.5 }] },
    "night": { "top": 4, "lights": [{ "kind": "point", "at": [0, 1.76, 0.15], "radius": 0.07, "color": [1, 0.72, 0.42], "intensity": 2.6 }] }
  }
}
```

路徑從設定檔的資料夾算起。組數和名字不限，用同一批光線算，多一組只多一點時間。

| 一組光裡 | |
|---|---|
| `sky` | `top` 頭頂、`horizon` 地平線、`below` 從下面來的。數字是「整個天空都是這個顏色時，空地得到多少光」 |
| `lights` | `sun`：`to` 朝太陽的方向、`degrees` 看起來多大（越大影子越軟）。`point`：`at`、`radius`。`spot`：再加 `way`、`angle`（半角）、`soft`。`panel`：`at`、`way`、`half_u`、`half_v`（半寬、半高的向量）。都有 `color`、`intensity`，單位跟 three.js 一樣（點光是燭光） |
| `glow` | `{ "材質名": [r, g, b] }` 這組裡那個材質自己發多亮；不寫就用材質的 emissive |
| `top` | 圖裡最亮存到多少。不寫就看最亮的地方；有燈貼著燈罩、有大太陽時一定要寫，不然暗的地方只剩幾階，牆上看得到色塊 |

| 整體 | 預設 | |
|---|---|---|
| `size` | 512 | 圖的邊長；每公尺幾格由工具塞滿為止，會印出來。房間 20 到 50 格就夠 |
| `skip` | `[]` | 會動的節點（門、抽屜）：不烤、也不擋光。有骨架、變形的自動跳過 |
| `clear` | `[]` | 不擋光的材質，例如包住燈的燈泡。半透明（BLEND）的自動算 |
| `share` | `{}` | `{ "天花板": 0.5 }` 某些節點少分一點格子 |
| `samples` `sky_samples` `soft` `bounces` | 256、1024、64、6 | 反光的光線、天空的光線、軟陰影取樣、反幾次 |
| `even` `edge` | 2、.8 | 把顆粒抹平幾格、影子邊緣抹幾格 |
| `gap` `angle` `offset` `buried` `quality` | 1、45、.001、.5、98 | 塊和塊的空隙（格）、幾度以內併成一塊、光線離開表面幾公尺、多少光線打到背面就當作埋在東西裡、webp 品質（100 是不失真） |

同一個網格用在好幾個節點：幾何只存一份，每個節點在圖上各有自己的位置。

## 示範

`python3 tools/buildings/rooms/light_room.py`：4.8×4 公尺的房間，4,868 個三角形，兩張 512 圖共 123 KB，兩核心約一分半。並排圖和每格時間在 partmoor `docs/sky.md`。

## 坑

- **網格要密合**。牆的角落頂在別人邊的中間（T 型接縫）會透光點；牆比天花板高出一點點，那一條就曬到外面的天光，烤出一條亮邊。
- 燈的網格會擋住自己的光：材質放進 `clear`。
- 單面的牆從背面打到算「埋在裡面」，光線多數打到背面的格子改用旁邊的。薄板要兩面都有面，或材質設雙面。
- 一塊表面自己疊到自己（螺旋、捲起來的布）會提醒，把 `angle` 調小。
- 鏤空（MASK）當成實心。反光只算漫射，鏡子和玻璃不會把光打到別處。
- 每次結果一樣：取樣由格子編號決定，不用亂數。

## 測試

`tools/test_base_lightmap.py`：太陽、天空、點光、聚光、面板、封閉盒子的反光都跟公式比；軟陰影寬度、埋住的格子、第二組 UV 不重疊；沒裝 numba 也跑得完。`tools/test_base_light_bake.py`：整支工具走一遍，檢查 glb 裡的東西。（要 Pillow；CI 沒裝，會跳過，改工具後請在本機跑）
