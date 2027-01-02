# tools/：分層

照「做出來的是什麼」分，不照哪個遊戲在用分。下層不依賴上層。

| 層 | 資料夾 | 放什麼 | 可以依賴 |
|---|---|---|---|
| 底層 | `base/` | 什麼模型都用得到的：GLB 打包、網格、低模造型、上色、烘焙、看圖有沒有壞（`pixels`）、每公尺幾個像素（`density`）、貼圖照實際尺寸該重複幾次（`wrap`） | 不依賴其他 `tools/` 資料夾 |
| 工具包 | `kits/rooms/` `kits/offroad/` `kits/siege/` | 給腳本借用的整套工具（有幾支本身也產模型） | `base/` |
| 種類 | `people/` | 人物 | `base/`、`kits/`、別的種類 |
| | `buildings/` | 建築、建築構件 | |
| | `nature/` | 動物、植物、石頭地形 | |
| | `weapons/` | 槍砲、刀械、弓箭、攻城器具 | |
| | `vehicles/` | 汽車、貨車、機車、船、乘載用的、殘骸 | |
| | `props/`、`sounds/` | 道具（含燈）、音效與語音 | |

預烤光照：`light_bake.py`（說明 [`../docs/light-bake.md`](../docs/light-bake.md)，光線和第二組 UV 在 `base/lightmap.py`）。

其他：`surfaces/`、`billboards/` 做貼圖和遠景圖；最外層的 `bake` `check` `budget` `catalog` `lod` `same` `pixel_check` `density_check` `density_gate` 等和 `optimizer/` `pbr/` `r2/` 是檢查與流程工具，不是模型腳本。

還沒搬、在等開著的 PR：`shops/`、`street/build.py`、`nature/trees.py`、`nature/flowerpots.py`。新腳本不要放進這幾處。

## 新腳本放哪

1. 做某個東西的 → 對應種類底下照類型的子夾（例如 `props/furniture/`）；沒有合適的才開新夾。
2. 兩支以上、跨資料夾要借的函式 → 不看模型種類都用得到、又不需要別的資料夾的放 `base/`；一整套造型用的工具放 `kits/`。只有隔壁那支要借，就留在原本的腳本裡。
3. 匯入：把需要的資料夾加進 `sys.path`。`kits/rooms` 和 `kits/offroad` 各有一支 `kit.py`，`kits/rooms` 和 `kits/siege` 各有一支 `shapes.py`，一支腳本只加自己要的那一夾。
4. 讀寫 GLB 用 `base/glb.py`。

## 重構用 `same.py` 驗

改動只是整理程式時，產出必須和改之前一樣。先 commit，再跑：

    python3 tools/same.py --need styles/taiwan/lowpoly -- python3 tools/props/outdoor/outdoor.py

`--need` 列腳本會讀寫的資料夾。搬過位置的腳本，指令要新舊路徑都能跑：

    python3 tools/same.py --need styles/taiwan/lowpoly -- bash -c 'python3 $(ls <新路徑> <舊路徑> 2>/dev/null | head -1)'

`SAME` 才算過；`CANNOT JUDGE` 和跑不起來的要在 PR 裡寫明。
