# 觀音坐像重做（#440）

`styles/taiwan/realistic/statues/guanyin_seated.glb`（`_mid`、`_far`）。原創造型，沒有照任何真廟的神像。舊的 `temple/guanyin_statue` 驗收沒採用，檔案留著。

| | 近 | 中 | 遠 |
|---|---|---|---|
| 三角形 | 7,760 | 2,845 | 1,249 |
| 貼圖（底色／法線／ORM，邊長） | 640／512／256 | 384／256／128 | 192／128／64 |
| 檔案 | 443 KB | 175 KB | 65 KB |

- 一個網格、一個材質 `painted_gilt_wood`。公尺、原點在底部中心、正面 +z，寬 1.15、高 1.60、深 0.92。底面沒有封（看不到）。
- 放上現有的 `lotus_throne`：蓮座縮放 0.62，座面高 0.868。
- 大小在 `temple` 類別上限內（7,800 面、740,000 貼圖像素、450 KB），沒有動 `tools/budget.json`。

## 對照驗收三點

| 意見 | 現在 |
|---|---|
| 認不出誰是誰 | 白衣披頭、冠上小坐佛、左手淨瓶插楊柳、右手施無畏印 |
| 腿和衣襬糊成一團、上身像沒穿 | 上面那條腿的裙襬有綠底金邊，壓在下面那條上，露出右腳腳掌；胸衣、腰帶、飄帶、外衣是分開的幾層 |
| 整尊單一木色 | 皮膚粉彩、白衣、綠胸衣、紅裙、藍飄帶各自上色；冠、瓔珞、臂釧、花紋貼金（金屬度在貼圖裡），磨掉的地方露出紅底 |

看圖：[改前改後](../shots/refine/440-guanyin.jpg)、[盤腿、斜側、背面](../shots/refine/440-guanyin-more.jpg)（three.js WebGL2，同機位同光）。沒有進遊戲看，手機幀時間和 WebGPU 未實測。

`tools/pbr_gate.py` 目前把這個材質列為 REVIEW（表面代號還沒登記；登記和審查依規定要另開 PR）。

## 重做

```
pip install bpy numpy scipy scikit-image trimesh embreex fast-simplification libigl pillow
python3 tools/temple/guanyin.py <暫存夾>          # 約 6 分鐘，加 --draft --near 約 1 分鐘
python3 tools/bake.py styles/taiwan/realistic/statues/guanyin_seated*.glb
```

- `tools/temple/sdf.py`：雕刻用的形狀函式。`guanyin.py`：造型和彩繪。`statue_bake.py`：減面、展開、烘焙，不認得是哪一尊。
- 頭和手來自本庫 `survivor_young_woman`（MakeHuman 身體，CC0），再改成閉眼、長耳、圓臉；其他都是程式雕的。沒有外部貼圖。

## 下三尊怎麼接

四尊同高 1.60、同面數和貼圖上限、同一套 `statue_bake.py`，不分主從。建議先把 `guanyin.py` 裡共用的（`person`、`make_face`、`legs`、`skirt`、`foot`、手、`paint` 的做舊）搬到 `tools/temple/seated.py`，每尊一支檔，只寫自己的差別；搬完重跑觀音，確認畫面一樣。

| 尊 | 輪廓要先分得出來 | 手和持物 | 顏色 |
|---|---|---|---|
| 地藏 | 光頭（不要冠和髮髻）、袈裟斜披露出內衣領、沒有白頭披 | 右手錫杖（立在身側，杖頭六環）、左手寶珠 | 袈裟紅底金格 |
| 文殊 | 頭頂五個小髻、短髮帶，冠低 | 右手舉劍、左手蓮花托經卷 | 藍綠外衣 |
| 普賢 | 高冠配垂到胸前的長髮帶 | 雙手持長柄蓮花或如意，橫過胸前 | 白綠外衣、金邊 |

- 臉可以共用同一張底，但臉寬、眉、嘴要各自調，不要四張一模一樣。
- 換手勢：改 `ARM`（肩、肘、腕三點）和 `HAND`（手掌朝向）；袖子、臂釧會跟著走。
- 露出的腳、兩層裙襬要留著，盤腿就是靠這兩個看出來的。
- 做過的坑：打包貼圖不要用 `xatlas`（頂點對應會亂，出現黑塊）；減面前先刪掉底面，不然面數降不下來。
