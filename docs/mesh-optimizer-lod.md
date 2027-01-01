# Mesh Optimizer A3 · 離線產生近、中、遠景

`tools/lod.py --out` 接受倉庫內的 GLB 或資料夾，保留相對路徑並輸出到新目錄。只在本機執行，不下載套件。舊的 `--config` 仍使用 npx / gltfpack 並寫入原素材目錄，兩個模式互斥。

## 使用方式

需要 Python 3.10 以上、NumPy、Node.js 和本機 meshoptimizer 1.1 的 ESM 簡化器。測試使用 Node 24、three@0.188.0 套件裡的 `examples/jsm/libs/meshopt_simplifier.module.js`。將 SIMPLIFIER 設為信任的本機模組絕對路徑。從倉庫根目錄執行。

```sh
python3 tools/lod.py --out ../trial --simplifier "$SIMPLIFIER" styles/taiwan/lowpoly/civic/hospital.glb
```

支援多個參數、目錄遞迴與去重。請將輸出放在輸入樹外。略過既有的 `_mid.glb`、`_far.glb`，不覆寫檔案。查閱 `lod.json` 的每筆狀態。

- `generated` 會得到原名 GLB（近景原檔）、`_mid.glb`、`_far.glb`。如果下一級沒有減面，或任一預算增加，沿用上一級並在 `fallback` 記錄。
- `original` 沿用來源，不產生任何檔案。這版只處理有索引、不透明、靜態的三角形。沿用 A1 的限制，含骨架、動畫、形變、透明、外部資源、擴充和稀疏存取的模型會略過。
- `error` 保留來源並繼續下一個模型，整批結束回傳非零。沒有修改版本、遊戲載入流程或正式資產的步驟。

## 保留形狀

各級都從原版獨立簡化。每個 primitive 保護 26 個方向的極值點及其相鄰代表面。使用法線、頂點色及 UV 作為簡化權重，重新索引時保留原屬性型別與數值。共用 POSITION 的 primitive 取保留頂點聯集，節點、變換、材質和嵌入貼圖都沿用原資料。

| 候選 | 目標面數比例 | 初始相對誤差上限 | 最小輪廓 IoU |
| --- | ---: | ---: | ---: |
| 中景 | 50% | 0.0035 | 97.5% |
| 遠景 | 25% | 0.009 | 95% |

離線護欄在 192×192 以五個方向比較每個 primitive 投影遮罩的交集除以聯集。未達門檻時將誤差上限減半再試，最多六次，仍不合格則保留該 primitive。薄桿、鏤空結構和小件可能只省少量三角形。這個雙面投影檢查不會驗證所有視角的內部細節、光照或陰影。

## 固定十個樣本

另需 Python Playwright、本機 Chromium 和 three@0.170.0。將 CHROME 設為瀏覽器執行檔，THREE_DIR 設為 r170 套件目錄。比較圖中文使用 Noto Sans CJK TC。以下測試只寫入新目錄。

```sh
python3 -m unittest discover -s tools -p 'test_*.py'
node --test tools/optimizer/silhouette.test.mjs
python3 tools/lod.py --out ../lod-trial --simplifier "$SIMPLIFIER" $(PYTHONPATH=tools/optimizer python3 -c 'from lod_compare import MODELS; print(*MODELS)')
python3 tools/optimizer/lod_compare.py --three "$THREE_DIR" --chrome "$CHROME" ../lod-trial
```

輸出高解析度 `sheet.jpg` 和縮圖 `preview.jpg`。三欄同角度、同照明、同大小，以便看出幾何變化。另以中景 128×128、遠景 56×56 渲染五個方向，檢查世界座標外框、Draw Call、三角形數與輪廓。只看圖時可帶 `--rounds 0`。

![近中遠景比較](shots/refine/mesh-optimizer-a3.jpg)

## 數據讀法

`fps.json` 記錄 Chromium WebGL2 / SwiftShader 960×432、4× MSAA 的離屏實測。畫面同時繪製十個模型，原版與 LOD 在每組使用相同投影尺寸、視角、旋轉和光線。近、中、遠的外框對角線分別為 180、128、56 像素。混合場景每組近 2、中 3、遠 5，輪換模型所處距離。近景兩邊是同一模型，用於觀察量測波動。

每個場景每版暖機 8 幀，再測 10 對，每版每組 20 幀，AB 與 BA 交替，共 1,600 個計時幀。每幀同步讀回一個像素，包含同步成本。各版本 FPS 各取中位數，配對變化為每對的 `100 × (LOD / 原版 − 1)` 再取中位數。未涵蓋實機、WebGPU、載入、切換抖動、畫面合成或遊戲邏輯。幾何資料量只加總頂點與索引，不代表實際顯存。三個等級若同時常駐會額外佔用記憶體。

## 基線 2a3bf23 的量測

入選的是尚無中遠景檔的十個靜態模型。三十個 GLB 重跑後逐位元組相同。所有版本每幀合計 18 個 Draw Call。五視角相對原版的最小輪廓重疊率為中景 98.22%、遠景 97.07%，使用 alpha 覆蓋量加權。遠景醫院窗框、機車輪圈等細節有簡化。

| 層級 | 三角形 | 頂點 | 幾何資料 bytes | GLB bytes |
| --- | ---: | ---: | ---: | ---: |
| 近景 | 50,880 | 88,937 | 2,327,836 | 2,352,156 |
| 中景 | 33,259 | 59,473 | 1,545,280 | 1,563,004 |
| 遠景 | 22,306 | 38,472 | 990,821 | 1,008,504 |

| 場景 | 原版 FPS 中位數 | LOD FPS 中位數 | 配對變化中位數 | 提升組數 |
| --- | ---: | ---: | ---: | ---: |
| 全近景，原版自比 | 7.35 | 7.04 | −3.1% | 4 / 10 |
| 全中景 | 7.56 | 10.30 | +28.9% | 10 / 10 |
| 全遠景 | 12.94 | 19.33 | +52.4% | 10 / 10 |
| 混合距離 | 8.63 | 12.25 | +38.5% | 9 / 10 |

不同距離佔用的像素不同，應在同一列內比較。近景對照已顯示計時波動，這組數字不能外推為手機 FPS 收益。本次沒有讓任何遊戲載入候選檔。
