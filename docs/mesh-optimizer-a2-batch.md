# A2-1、A2-2 全庫候選驗收

基準 main ddd28a1da04f75708c01a9f2b1b720967ddd57ed。只做離線候選，保留原檔與所有遊戲設定。此 PR 提交可重現工具、測試與驗收資料，候選 GLB 另外打包供預覽，不直接替換素材。實機驗收及入庫前烘焙另行處理。

[比較圖 1](shots/refine/mesh-optimizer-a2-batch-1.jpg) · [比較圖 2](shots/refine/mesh-optimizer-a2-batch-2.jpg) · [逐檔資料及逐組 FPS](mesh-optimizer-a2-batch.json)

## 全庫結果

掃描 styles、base 內 1,034 個 GLB 和 5 個獨立 PNG。其他貼圖格式（WebP 等）未轉碼，避免像素變動。

| 分類 | 件數 | 結果 |
| --- | ---: | --- |
| A2-1 | 17 | 內嵌 PNG 無損壓縮，省 564,116 B |
| A2-2 | 9 | 靜態裝飾、植栽、欄杆等白名單，額外省 75,792 B |
| 最終候選 | 25 | 1 件同時經過兩階段 |
| 既有 LOD | 370 | 維持原檔，避免和 A4 衝突 |
| 互動／動畫 GLB | 421 | 整檔跳過 |
| 正在精修的主檔 | 12 | 依 #407、#381、#376、#294、#272 排除 |
| 其他 GLB | 206 | 無可用 PNG 或未符合安全材質批次條件 |
| 獨立 PNG | 5 | 3 件人物材質跳過，2 件無較小輸出 |

25 件候選檔案 8,234,552 → 7,594,644 B（−7.77%），整庫 GLB 346,689,896 → 346,049,988 B（−0.18%）。9 件材質合併的繪製數 41 → 17（−58.54%），整體候選 269 → 245。候選三角形維持 96,746，幾何緩衝區 5,388,064 → 5,329,912 B（含對齊、不含驅動配置）。內嵌壓縮圖片減少儲存量，不降低解碼後貼圖解析度或實機 VRAM。

## 自動驗收

- A2-1 保留 GLB JSON 語意（只允許 buffer 佈局改變）、所有非 PNG bufferView 位元組與 PNG 解碼像素。A2-2 比對三角形座標、展開後的逐角屬性、UV、材質參數、節點、貼圖，以及預期的頂點色與法線量化。跨節點批次只接受明確審查過的九個靜態模型。未核對的部件保留原檔。
- 全 25 件每件 5 個視角共 125 組，384×384 使用 A2 的 GLES3 簡化著色器，輪廓差異 0，色頻最大差異 1/255。透明材質預覽採簡化不透明著色，A2-1 實際透明參數未變。
- 重跑兩次 25 件輸出逐位元組一致。套用在獨立完整快照後，資產預算檢查通過。原 A1/A2 10 項測試和新增 3 項測試通過。
- 在暫存副本試跑倉庫 bake.py，24 件會被重新寫入，18 件保有來源原本的浮點 NORMAL 或 COLOR_0。重烘焙會改變超出 A2-1 的其他頂點資料，故保留已驗證候選，暫不入庫替換。候選為審查用途。

## 效能實測

llvmpipe / OpenGL ES 3.2 軟體渲染、960×768，固定旋轉軌跡，每版暖機 20 幀，32 對 AB / BA，每版每對 20 幀，同步 glFinish，包含 Python 提交。沒有實體 GPU、WebGPU、手機或 Tin 遊戲實測。

| 場景 | 原版 FPS | 候選 FPS | 原版 P95 ms | 候選 P95 ms | 配對增幅中位數 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 模型，第 1 輪 | 41.777 | 40.429 | 29.307 | 34.776 | −1.846% |
| 20 模型，第 2 輪 | 38.041 | 39.220 | 35.057 | 35.178 | +1.815% |
| 9 材質合併模型 | 102.075 | 114.483 | 16.944 | 13.564 | +15.425% |

20 模型同場 218 → 194 draws（−11.0%），三角形維持 76,178。整體 FPS 方向不一致，慢幀沒有可靠改善；單純減少 draw calls 的模型組有正向結果，但分布仍有波動。先用 Preview 與實機確認，不宣稱遊戲或手機 FPS 提升。

## 重現

在基準快照加上此 PR 工具。Python 3.10+、NumPy、Pillow、Linux EGL/Mesa、Noto Sans CJK TC。

~~~sh
python3 -m unittest discover -s tools -p 'test*optimizer*.py'
python3 -m unittest discover -s tools -p test_batch_a2.py
python3 tools/optimizer/batch_a2.py --out ../a2-candidates --workers 4
LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=4 python3 tools/optimizer/compare_a2_batch.py ../a2-candidates
~~~

輸出 assets/ 只含通過的候選（相對路徑與原庫一致），a2-1/ 與 a2-2/ 留存中間候選，report.json 保存每個輸入的 SHA-256、理由和驗收，benchmark.json 保存每組 FPS。需指定原庫根目錄作工作目錄，輸出目錄必須不存在。不得將新檔自動覆蓋正式素材。重跑時先更新正在精修和互動模型排除清單。

## 入庫補驗（2026-12-30）

草稿 PR 的第二次提交包含 24 個已烘焙候選，取代原來的 25 件離線候選提案。木桌原有 BYTE NORMAL 未宣告量化擴充且沒有四位元組 stride，修正後檔案超過原始預算，因此不修改。

- 24 件檔案 8,217,648 → 6,609,564 B（−19.57%），繪製 267 → 243（−8.99%），幾何緩衝 5,374,336 → 4,339,624 B（−19.25%），三角形 96,374 不變。18 個原本浮點法線或色彩的候選改成對齊的整數格式；其餘屬性、索引、UV、材質和節點結構相對於上一輪候選保持原樣。
- 使用獨立的入庫烘焙路徑 `bake.py --a2-safe`，不改一般烘焙行為。重跑 24 件位元組一致，15 項單元測試與完整候選快照資產預算通過。
- Khronos glTF Validator 2.0.0-dev.3.10，24 件零錯誤。金爐有一條既有切線空間警告，原檔相同。
- Chromium 158 / Three.js r188 / ANGLE SwiftShader WebGL2，24 件原版和入庫候選各五個視角，真實 GLTFLoader/PBR 材質（含透明）共 120 組，輪廓差異為 0，單一像素色頻最大差 4/255，各視角最大平均色頻差 0.081/255。詳細數值見 [入庫資料](mesh-optimizer-a2-admission.json)。

以 20 件同場 960×768、12 對 AB/BA、每版每對 12 幀，固定相機，逐幀 glFinish + 單像素讀回同步（不含載入或螢幕更新）。20 件繪製 225 → 201。

| 軟體渲染場景 | 原版 FPS | 入庫候選 FPS | 原版 P95 ms | 入庫候選 P95 ms |
| --- | ---: | ---: | ---: | ---: |
| 20 模型 | 25.02 | 25.72 | 53.0 | 53.3 |
| 9 個材質合併 | 75.39 | 70.74 | 19.9 | 23.5 |

配對增幅中位數分別 −1.11%、−1.40%。首輪沒有逐幀讀回，資料只供辨識同步差異。不能據此宣稱手機 FPS 改善。WebGPU SwiftShader 兩次建立 backend 後無法渲染（外部 Instance reference 已失效），無有效 WebGPU 數據。未改 Tin、版本、部署、既有 LOD 或其他人的精修。

重現：在 PR 父提交的原始資產快照執行候選生成、畫面驗證與入庫流程。

~~~sh
python3 tools/optimizer/finalize_a2.py ../a2-candidates --out ../a2-admission
python3 -m unittest discover -s tools -p test_finalize_a2.py
npm install --prefix /tmp/a2-browser @sparticuz/chromium@158.0.1 playwright-core three@0.188.0 gltf-validator@2.0.0-dev.3.10
A2_TOOLS=/tmp/a2-browser node tools/optimizer/verify_a2_browser.mjs ../a2-admission
A2_GPU=1 A2_TOOLS=/tmp/a2-browser node tools/optimizer/verify_a2_browser.mjs ../a2-admission
~~~

工具使用軟體 GPU，實機驗證另外執行。Catalog 記錄 origin/main 的已發布快照，草稿階段維持原樣，合併時才依 repo 流程更新。
