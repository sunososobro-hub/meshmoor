# Blender 踩坑表

`tools/` 裡用 `bpy` 的腳本會碰到的坑。每一條都在 Blender 5.3.1（`pip install bpy`）實際重現過（2027-01-01）；換大版本要重試。
題目的線索來自 [RNT56/agent-skill-blender-export-three.js](https://github.com/RNT56/agent-skill-blender-export-three.js) 的 `GOTCHAS.md`（MIT，`630165a`），文字和結論是自己跑出來寫的。

「像素檢查」＝ `python3 tools/pixel_check.py <檔>`（[pbr-gate.md](pbr-gate.md)）。

## 烘焙

| 坑 | 會怎樣 | 怎麼避 | 哪支檢查會抓到 |
|---|---|---|---|
| 材質裡要寫入的 Image Texture 節點不是「作用中**而且**選取」，少一個都算 | `bake()` 不報錯，只印一行 Info、回傳 `{'CANCELLED'}`；圖是全黑的，尺寸正常 | `nodes.active = t; t.select = True`（新建的節點本來就是選取的，複製或改過選取的才會中）；看回傳值是不是 `{'FINISHED'}` | 像素檢查：全平 |
| 高模烘到低模，射線距離（`cage_extrusion`、`max_ray_distance`）不夠，全部打空 | 回傳 `{'FINISHED'}`，圖還是全黑，**看回傳值看不出來** | 距離抓兩個模型最大間隙以上；另烘一張命中圖來補洞，看 `nature/stones/bank_pbr.py` | 像素檢查：全平。**只有局部打空抓不到**，要看圖 |
| 材質沒有凹凸就烘法線 | 得到整張 (128,128,255)，佔一張圖卻沒作用 | 沒有凹凸就不要放法線圖 | 像素檢查：法線全平，列待看 |
| `image.pixels` 是從最下面一列開始存 | 直接當一般陣列用，圖上下顛倒；法線圖顛倒，凹凸的上下方向也跟著反 | 讀用 `base/baking.py` 的 `pixels()`，它已經翻好；寫回去要自己 `[::-1]` | 沒有，要看圖 |
| ORM 存成一般 JPG 或有損 WebP | 顏色取樣減半，三個不相干的通道互相滲：實測 AO 有細紋時，金屬通道平均偏 3、最多偏 14（滿分 255） | 金屬要準就用 PNG、無損 WebP，或 JPG 關掉取樣減半（OpenCV `IMWRITE_JPEG_SAMPLING_FACTOR_444`、Pillow `subsampling=0`），最多只偏 3 | 沒有。偏差小，金屬全 0 的材質多半看不出來 |

## 匯出

| 坑 | 會怎樣 | 怎麼避 | 哪支檢查會抓到 |
|---|---|---|---|
| 葉子、柵欄用 `material.blend_method = 'CLIP'` 設鏤空 | 匯出不看它，GLB 變成 `BLEND`（半透明），排序會錯、也比較慢 | 貼圖 Alpha 先接一個 Math 節點（Round）再接 Principled 的 Alpha，就會是 `MASK` | `check.py --budget` 只管有沒有透明，不分兩種；用 `pbr_gate.py` 的材質資料或直接讀 GLB 的 `alphaMode` |
| glTF 匯出的法線是 float，頂點色是 16-bit | 檔案白白變大 | 匯出後跑 `python3 tools/bake.py <檔>` | `check.py --config` 擋 float 的法線和頂點色 |

## 寫腳本

| 坑 | 會怎樣 | 怎麼避 | 哪支檢查會抓到 |
|---|---|---|---|
| 用 `is` 比節點（`nodes.active is t`） | 一定是 False，每次取都是新的包裝 | 用 `==` | 沒有；常見後果是上面的全黑圖 |
| 搬動物件後馬上讀 `matrix_world` | 讀到搬之前的位置 | 先 `bpy.context.view_layer.update()` | 沒有，模型位置會錯 |
| 還在編輯模式就讀 `o.data` | 讀到進編輯模式之前的網格（切一刀後仍看到 4 個點，離開後才是 9 個） | 先 `mode_set(mode='OBJECT')` | 沒有 |
| 刪掉物件後馬上走訪 `view_layer.objects` | 裡面還有 `None`；舊變數一碰就 `ReferenceError` | 刪完先 `view_layer.update()` | 腳本會直接報錯 |
| `read_factory_settings` | 整個場景清空 | 只在沒有視窗的腳本開頭用 | 沒有 |
| `material.use_nodes = True` | 現在只是警告，Blender 6.0 會拿掉；5.3 新材質本來就有節點 | 新腳本不用寫；舊的升 6.0 時再改 | 執行時的警告 |
