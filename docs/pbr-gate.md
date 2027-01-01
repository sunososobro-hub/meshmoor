# PBR 材質閘門（#438）

品質底線看根目錄 `AGENTS.md`。這裡只講工具怎麼跑。現在 CI 是 **dry-run：只列問題，不擋**；拿掉 `.github/workflows/budget.yml` 裡的 `--dry-run` 才會擋。

```
python3 tools/pbr_gate.py --report /tmp/pbr                  # 全庫：summary.md + slots.csv
BASE=origin/main python3 tools/pbr_gate.py --gate            # 只看這次新增或實質變更的材質
python3 tools/pbr_gate.py --show styles/…/檔.glb             # 每個槽的名稱、簽章、狀態
```

## 檔案

| 檔 | 內容 |
|---|---|
| `tools/pbr/registry.json` | 共用表面：`surface_id`、類別、可染色、允許模式、貼圖與角色、建議尺寸、來源、授權、版本 |
| `tools/pbr/reviews.json` | 美術審查紀錄。**目前是空的**，所以沒有任何材質是合格或例外 |

貼圖角色決定色彩空間與通道：`baseColor` sRGB；`normal` 線性 RGB（OpenGL +Y）；`orm` 線性 R=AO、G=粗糙、B=金屬；`roughness` 單通道。

## 審查紀錄

```json
{"material": "Glass", "signature": "<--show 的值>", "surface_id": "glass_clear", "mode": "factor_only_pbr",
 "factors": {"metallic": 0, "roughness": 0.08}, "reviewer": "…", "date": "YYYY-MM-DD",
 "reason": "具體技術理由", "evidence": "https://github.com/…審查留言"}
```

- `mode`：`textured_pbr`、`factor_only_pbr`、`special_render`（另填 `special`：`unlit`／`emissive`／`billboard`／`far_lod`）。
- 簽章包含係數、透明模式、貼圖內容、texCoord、sampler、UV 狀態、頂點色有無；不含幾何。任何一項改了就要重審。
- 紀錄用「材質名＋簽章」對應，同材質的 LOD 共用一筆；改名、換圖、降貼圖尺寸都要另一筆。
- **審查要單獨一個 PR 先合併。** gate 只認 base commit 的 registry 和紀錄，改它們的 PR 不能同時改 GLB。

## 什麼會紅

新增或變更後的槽不是 PASS／EXEMPT，且不是同一檔原本就有的同簽章舊缺料（按數量算，所以拆分會紅）。內容完全相同的搬檔不算新增。新的 `_mid`／`_far` 檔算新增。

## 檢查不到的

- 「看起來是不是那種材質」只能靠人審；工具只擋：沒審查、缺圖缺 UV、UV 塌成一點、拿了別的表面的圖、同一張圖塞不同通道、灰階圖當 normal／ORM。
- `pbr_gate.py` 不解碼像素；全平的圖和接縫由下面的像素檢查看。UV 密度兩支都沒驗。
- PASS 只代表資料合規，不代表遊戲有畫出來（WebP、外部貼圖、palette UV 要在遊戲端驗收）。
- 能改 repo 的帳號也能改這支 gate 和 workflow，也能自己開審查 PR；「誰可以合審查 PR」要靠 GitHub 權限或人工把關。

## 像素檢查（#516）

檔案和尺寸都正常、內容卻是壞的，閘門看不出來，用這支開圖看。**還沒接進 CI**，要不要擋由擁有者決定。

```
python3 tools/pixel_check.py 檔.glb 圖.webp …               # 單一檔
BASE=origin/main python3 tools/pixel_check.py --changed     # 只看這次新增或改過的圖
python3 tools/pixel_check.py --report /tmp/pixels           # 全庫，約 1 分鐘：summary.md + images.csv
```

結束碼：1 有壞圖；2 沒有壞圖但有「沒檢查」（讀不了、檔案不在、KTX2），**不算通過**；0 其他。`--dry-run` 一律 0。需要 numpy 和 Pillow。

| 檢查 | 判錯 | 只列待看 |
|---|---|---|
| Base Color | 最暗到最亮差 5 階以內（頭尾各去掉 0.1%） | 全白（等於沒貼圖）；顏色全平但有透明形狀 |
| Normal | 全平，而且不是 (128,128,255) | 全平，朝上 |
| ORM | 用到的通道全是 0 | 某個通道固定，會寫是哪個、多少 |
| `_mask`、`_r`、`_h`、發光 | 不判錯 | 整張固定 |
| 接縫（只有會重複鋪的圖） | 頭尾相接的差是圖內最大相鄰差的 2 倍以上 | 1.6～2 倍 |

- 哪些圖會重複鋪：`tools/pbr/tiling.json`。`base/textures/` 預設上下左右都鋪，例外寫理由；圖集和模型自己的貼圖不查接縫。
- 產貼圖的腳本存檔前可以直接問：`from base import pixels`，`pixels.require(陣列, 'baseColor', wrap='xy', name='檔名')`，壞的會丟 `ValueError`，不會寫到磁碟。範例 `tools/surfaces/sidewalk_tiles.py`。陣列要是 0～255。
- 門檻來自庫內分布（2027-01-01，1,398 張不同的圖）：真正素色的圖最多差 4 階，最平的正常圖差 7 階；354 張會鋪的圖最大 1.84 倍。
- 接縫的算法參考 [RNT56/agent-skill-blender-export-three.js](https://github.com/RNT56/agent-skill-blender-export-three.js) 的 `seam_ratio`（MIT，`630165a`）。跟「最大」的相鄰差比，磚縫、木板縫才不會被當成接縫；程式是自己寫的，另外多比一次整段色調，抓細紋底下的明暗落差。

**這支抓不到的**

- 接縫比圖裡本來就有的硬邊弱：磚排錯位、切在磚縫旁、草地或沙地的淡淡色差。把庫裡好的圖故意切短 2,115 次，判錯 23%、連待看 33%；同一組貼圖（顏色、法線、ORM）只要有一張中就算的話是 44%、56%。抽看 15 張漏掉的，多數肉眼也很淡。**過了不代表鋪起來好看，新的鋪面還是要看圖。**
- 烘壞一部分（射線局部打空、某個零件是黑的）。
- 「全平」只說圖裡沒東西，不一定是烘壞，也可能本來就要素色。素色直接用材質的顏色係數，不要放貼圖。

Blender 會造成這些壞圖的原因：[blender-traps.md](blender-traps.md)。
