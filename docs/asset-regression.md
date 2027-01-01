# 素材增量自動驗收（保外觀優化）
 
只檢查這次 Git diff 的 GLB、PNG、JPEG、WebP（base/styles/phone），獨立貼圖變更時也找所有依賴的 GLB。直接使用兩個快照，不改素材、不改遊戲版號。新檔、刪除、骨架/動畫、語意材質名稱或具名節點變動不能當成無損優化自動放行。
 
## 跑法
 
在 Meshmoor checkout，Node 22.17+ 或 24：
 
```sh
npm ci --prefix tools/optimizer/regression
node --test tools/optimizer/regression/policy.test.mjs
node tools/optimizer/regression/run.mjs --base <old-commit> --out /tmp/asset-gate
```
 
工作目錄 HEAD 是候選版。另支援 `--before <dir> --after <dir> --paths <JSON 路徑陣列或 A2 report.json> --out <dir>`（來源與候選須完整含相對貼圖）。預設 100/1000 件混合模型；`--counts` 只供本機診斷，不縮減 CI。輸出 report.json、每件一張原版/新版/放大像素差圖；HOLD 回傳非零。沒有改動時為空報告。
 
- glTF validator 逐件；檔案大小、世界 AABB、具名節點及 transform/extras、語意材質名、繪製、三角形、載入的幾何 buffer 和解碼貼圖 RGBA 估算不得退步。
- 實際 Three.js WebGL2/GLTFLoader 同相機同光照 5 視角，輪廓差異 <= 0.1% 可見聯集、最大色頻差 <= 12/255、平均 <= 0.6/255。獨立貼圖的尺寸和可見像素不變。
- 一個同場景 100 / 1000 件實際 clone（不假設 GPU instancing）；固定路徑交替 AB/BA，暖機後五對，每對每版本兩幀。同步 GPU 讀回；配對平均幀時間中位數或 P95 退化超過 5% 即 HOLD，而不是只比較平均 FPS。環境出錯、缺測、視覺差異同樣 HOLD。記憶體是 Three.js 載入資源估算，非真實 VRAM。
- 此保外觀關卡不能替代人眼審美、碰撞/動畫或真手機及 WebGPU 驗收。故意改外觀的藝術 PR 不可標成無損優化，照原照圖審查。
 
## CI 與正式版
 
保外觀優化 PR 標題使用 `[asset-opt]`，budget CI 自動選差異、跑完整檢查並上傳 report；HOLD 不得合併。工具本身的 PR 用單元測試及 browser smoke（原圖 PASS，刻意變色 HOLD）。未標記的美術/新增素材仍走原 budget 審查，不宣稱通過此關卡。正式素材版本由遊戲獨立控制，通過也不自動切換。
 
## 遊戲固定場景（選用，不部署）
 
有已建置 Tin checkout 與兩份 Meshmoor Git worktree 時，沿用遊戲的 `tools/preview.mjs`：
 
```sh
node tools/optimizer/regression/tin-scenes.mjs --tin <built-tin> --before <baseline-worktree> --after <candidate-worktree> --report /tmp/asset-gate/report.json --out /tmp/tin-ab
```
 
同一遊戲 build、假地圖、時刻、亂數種子、街道/低空/遠景，逐站讀取實際模型路徑，統計 draw/triangles，記錄已覆蓋變更素材；未載到任何變更、fallback、場景不穩定或 >5% counts 退化 HOLD。此為 WebGL2 NODRAW 提交計數，不是 FPS；沒有修改、部署 Tin。未被場景覆蓋的變更由上面的逐模型測試提供資料，不能假裝已在遊戲中驗證。
 
## A2-1/A2-2 量產回放（#415）
 
基準 ddd28a1，候選 59d7928；24 件逐檔 SHA256 與入庫報告一致。兩輪使用 SwiftShader WebGL2，24 件 glTF validator 0 錯誤；120 視角每輪均零輪廓差異、最大色頻差 5/255。載入幾何 buffer 5,374,336 → 4,339,624 bytes，解碼貼圖估算一致 13,218,080 bytes。實際同場三角形不變。
 
| 測試 | Draw Calls 前→後 | FPS 前→後 | P95 ms 前→後 | 配對幀時間變動 | 結果 |
| --- | --- | --- | --- | --- | --- |
| 100 件 | 1195→1097 | 10.22→11.73 | 130.3→132.3 | -16.72% | PASS |
| 1000 件 | 11176→10186 | 1.86→1.42 | 846.6→1036.2 | +17.27% | HOLD |
| 1000 件重跑 | 11176→10186 | 2.52→2.08 | 540.6→798.7 | +20.61% | HOLD |
 
**A2 暫不升正式素材版本**：軟體渲染耗時退化重複出現，但不能外推至真手機，需硬體 / 遊戲場景交叉驗收。工具的 CI 只驗證工具正確工作，不能把這批 HOLD 當成 PASS。完整逐件與原始壓力樣本見 [A2 數據](asset-regression-a2.json)。
