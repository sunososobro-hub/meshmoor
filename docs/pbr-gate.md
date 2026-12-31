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
- 不解碼像素，所以 ORM 通道內容、UV 密度沒有驗。
- PASS 只代表資料合規，不代表遊戲有畫出來（WebP、外部貼圖、palette UV 要在遊戲端驗收）。
- 能改 repo 的帳號也能改這支 gate 和 workflow，也能自己開審查 PR；「誰可以合審查 PR」要靠 GitHub 權限或人工把關。
