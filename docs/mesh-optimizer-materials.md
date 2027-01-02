# A2 靜態 GLB 材質合併與 PNG 壓縮

[改前與改後](shots/refine/mesh-optimizer-a2.jpg) · [各模型與逐組量測](mesh-optimizer-a2.json)

這個離線工具只輸出新目錄和 report.json。未輸出時沿用原檔。沒有遊戲載入、部署或回寫步驟。可傳入多個檔案或資料夾。Python 3.10+、NumPy 和 Pillow，從倉庫根目錄執行。

~~~sh
python3 tools/material_optimizer.py --out ../a2-safe styles/taiwan/lowpoly
~~~

- 預設只合併同 mesh、同一材質索引的相鄰相容 primitive，保留節點和材質控制。內嵌 PNG 重新壓縮 IDAT，只有無附加區塊的 8 位 RGB/RGBA 才另試重選濾波器並驗證像素。沒有改解析度或做圖集。
- **下列試驗有開 --static-parts**。這個選項限不會被個別控制的靜態部件。同層無變換的單一 primitive 葉節點可以合併。若材質只差名稱和底色，將底色寫進 16 位正規化頂點色，法線轉為帶對齊的 8 位有號正規化格式。載入器需支援 KHR_mesh_quantization。保留位置和 UV，依完整屬性焊接。舊節點仍在，但幾何綁在第一個節點且材質名可能改變。report.json 的 batches 記錄來源。依名稱換色、隱藏、碰撞、拆件和互動都需另驗，未通過前不要取代正式素材。
- 透明、骨架、動畫、形變、稀疏、外部資料或未知擴充略過。共享 mesh 不做合併。候選必須縮小檔案，三角形數相同，且頂點、材質、primitive、幾何和內嵌圖片位元組均不增加。幾何依唯一 bufferView 含 stride 計算，不含驅動配置，無實機 VRAM 量測。

## 重現 10 個模型

Linux EGL surfaceless、Mesa GLES 3、Noto Sans CJK。以 db4875e5 的樣本執行。以下輸出目錄必須是新的。

~~~sh
python3 -m unittest discover -s tools -p 'test*optimizer*.py'
python3 tools/material_optimizer.py --static-parts --out ../a2-test $(python3 -c 'from tools.optimizer.compare_materials import MODELS; print(*MODELS)')
LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=4 python3 tools/optimizer/compare_materials.py ../a2-test
~~~

5 個減少繪製次數，另 3 個只縮小 PNG，六角燈柱和機車沿用原檔。檔案共 1,165,520 → 1,107,352 B，幾何 1,020,777 → 1,009,665 B，材質 59 → 38，頂點 33,503 → 32,469，三角形維持 23,717。無損 PNG 壓縮只減少儲存和傳輸量。

每個模型先核對三角形座標，再以原檔外框取景，5 個角度各 384 × 384 比較前景及 RGB。50 組輪廓差異皆為 0，最大色頻誤差 1/255。圖取方位 32°、仰角 21°。使用簡化光照，不能代表遊戲所有著色、陰影及互動。

960 × 432 同時畫 10 件，兩版各暖機 24 幀，64 組 AB / BA 交替，每版每組 24 幀，固定旋轉軌跡。計入 Python 提交與每幀 glFinish，排除載入和螢幕同步。JSON 每對均按原版、測試版排列。以總幀數除耗時計算整體 FPS。繪製 61 → 40 次，FPS 111.058 → 113.633，P95 幀時間 11.598 → 11.686 ms，41/64 組較快，配對增幅中位數 +1.90%，第 10 至 90 百分位約 −10.8% 至 +16.6%。短測方向不一致。這是 llvmpipe 軟體渲染，不足以判定手機、WebGPU 或遊戲卡頓改善。
