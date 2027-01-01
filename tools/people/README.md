# tools/people：寫實的現代台灣人

最外層是台灣人的腳本；其他人物腳本見最後一節。

一個描述（`people.py` 一筆）→ 一個 `styles/taiwan/realistic/characters/people/<名>.glb`。

- **身體和臉**：MakeHuman 基礎網格和滑桿（CC0），`body.py`。手臂先張開穿衣服，再放下，腋下的布才不會打結。
- **衣服**：從身體外殼剪一塊、放寬、用 Blender 布料模擬掛上去，皺褶是真的垂出來的（`cloth.py`、`wardrobe.py`）；布紋、車縫、口袋、拉鍊用程式畫（`paint.py`）。
- **皮膚**：毛孔、嘴唇、一根根眉毛、鬍碴、皺紋、指甲（`skin.py`）。**頭髮**：一束束髮片（`hair.py`，八種髮型）。沒有用任何照片，也沒有照哪個真人做。
- **檔案**：三個網格 `near`（約 5 萬面）、`middle`（1.4 萬）、`far`（4 千），共用一張底色（有洞，給頭髮）、一張法線、一張 ORM（WebP）。15 根骨頭，名字跟 `people_clips.glb`、`people_moves.glb` 一樣，沒有預轉，動作直接套。
- **換色**：網格的 `extras.parts` 記每件衣服是哪一段頂點，檔案的 `extras.dyes` 是建議的顏色（乘在頂點色上，線性）。

## 其他人物腳本（#447）
| 在哪 | 做什麼 |
|---|---|
| `passengers/` | 郵輪乘客和船員（`people.py`），以及換裝和死後膚色（`crew.py` 是共用件） |
| `hands/` | 第一人稱的手：裸手、握把、手套 |
| `drowned/` | 水下的九個人和坐著的司機（救援繩是道具，在 `tools/props/fittings/rope.py`） |
| `hero.py`、`moves.py`、`thick.py` | 主角、15 根骨頭的日常動作、身體加寬 |

## 重做或加人
```
pip install --break-system-packages bpy numpy scipy opencv-python-headless numba trimesh embreex pillow
git clone --depth 1 https://github.com/makehumancommunity/makehuman
MH_DATA=makehuman/makehuman/data PEOPLE_CACHE=/tmp/cloth python3 tools/people/person.py survivor_young_man styles/taiwan/realistic/characters/people
```
一個人約 4 分鐘；`PEOPLE_CACHE` 把模擬過的布留著，只改畫法時約 1.5 分鐘。用到的 MakeHuman 檔案列在 `SOURCES_people.json`（跑 `person.py` 會更新）。改完用看圖工具正面、背面、側臉、手都看過再推。

## 套裝（穿在任何身體外面）
`MH_DATA=… python3 tools/people/outfit.py styles/taiwan/realistic/characters/outfits` → `raincoat_rider.glb`（長雨衣、雨鞋、舊安全帽、口罩、工地手套、厚圍巾；顏色在頂點上，15 根骨頭）。遊戲照穿的人的骨頭位置挪動每個點，蓋住的身體面不畫。跑完再跑 `tools/bake.py`。

`zombie.py`：喪屍圖的最後一步（灰皮、血衣、深眼窩）。`people.py` 跑完後對 uncle、office_woman、worker、auntie、student_man、grandpa 的 glb 跑一次，蓋掉 `_dead.webp`。

`zombie_body.py`：已經有 GLB 的人 → 可以單獨載入的殭屍 `<名>_zombie.glb`（眼窩、臉頰凹下去，下巴歪掉張開，一邊肩膀下垂缺角，手指成爪，衣襬破，裡面是死後的底色圖；三級都跟著變，15 根骨頭和權重不動，做完自己檢查）。不用 MakeHuman、不用 Blender：`python3 tools/people/zombie_body.py styles/taiwan/realistic/characters/people/uncle.glb`。重做活人的 GLB 之後要重跑。

## 換新衣服（人人可用，#984）
`MH_DATA=… PEOPLE_CACHE=/tmp/cloth python3 tools/people/upgrade.py <people.py 的名字> <輸出夾> [cut] [bag] [wet]` → `<名>_v2.glb`（原檔不動）。不寫步驟就三步全做。第一次約 20 分鐘（布料細一級），有 `PEOPLE_CACHE` 時約 2 分鐘。還要 `pip install rtree`。

| 步驟 | 檔案 | 看得出的距離（阿伯實測） |
|---|---|---|
| `cut` 新版型：敞開的格子短袖襯衫、白汗衫、褲腳落在鞋上 | `cuts.py` | 15 公尺 |
| `bag` 皮帶和腰包（大件配件） | `carry.py` | 8 公尺 |
| `wet` 死後的三張圖，血有厚度、會反光（`_dead.webp`、`_dead_normal.webp`、`_dead_orm.webp`） | `dead_wet.py` | 2 公尺 |

- 跑完、入庫前照規矩跑 `tools/bake.py <名>_v2.glb`。
- 只加貼圖密度幾乎看不出來，不單獨做；新衣服片數多，才跟著用 2048。鑰匙、錶、筆只有近看有用。
- 要換顏色、格子、褲管、袖長：從 Python 叫 `fine` → `new_cut(o, …)` → `hip_bag` → `build`。`new_cut` 是男裝版型，套到別人身上要拍圖看過。
- `uncle_v2.py`：阿伯自己的組合（三步＋鑰匙、錶、筆）；`dense`、`cut` 是對照用的前兩步，不入庫。`shots.mjs`：同位置、同光線拍 2／8／15 公尺並排。
- 其他七人（#984 T3）：`others_v2.py <輸出夾> [名字…]`，一人一列配方。手臂細的人用較合身的外衣（寬的袖子會在腋下皺破）；腰窄的人放寬 `tee_within`。記憶體 8 GB 一次只跑一個，跑死亡圖被砍就把 `person.build` 和 `dead_wet.dress` 分兩個程序。

## 換新的頭（人人可用）
描述裡加 `head=dict(...)`（`head.py`），身體和衣服一個點都不動，所以 `PEOPLE_CACHE` 裡的布可以沿用。例子：`uncle_v3.py`。

| 欄位 | 管什麼 |
|---|---|
| `shape`、`age` | 只給頭用的 MakeHuman 滑桿和年紀，領口以下不變 |
| `line` | 髮際線：從正面到後頸，離眼睛多高（角度見 `head.ANG`） |
| `skin` | 一層層的膚色、曬黑、皺紋（同時是凹痕）、眼袋、嘴唇、痣、鬍渣（見 `head.face`） |
| `hair` | 一層貼頭皮、一層髮束、一層散髮：`back` 往後梳的短髮、`short_beard` 小鬍子和下巴、`brows` 眉毛；新髮型在 `head.STYLES` 加一個函式 |
| `sheet` | 髮片的圖：髮色、白髮比例 |

死後：`upgrade.build(o, out, skin=head.dead)`。只試過男性；女性、長髮還沒有。頭髮現在是最花面數的一項（約 1.5 萬面，含鬍子）。

## 瘦身（人人可用，#984 的後續）
`MESHOPT=<npm 套件 meshoptimizer 1.x>/index.js python3 tools/people/slim.py <夾>/uncle_v3.glb uncle_v4` → `uncle_v4.glb` 和死後三張圖，舊檔不動。只讀做好的檔，不用 MakeHuman、Blender，約 20 秒。

- **貼圖 2048 → 1024，但不是單純縮一半**：舊版面近一半是空的，後腦和臉一樣密。每一塊照邊剪下、照看得多近縮（`LOOK`、頭另有 `ACROSS`／`DOWN`），重新排滿。阿伯的臉留 79%、襯衫 60% 的密度（單純縮一半是 50%）。
- 死後：顏色 1024、皺褶 512、反光 256。
- 面數只從手、褲子、頭髮、鞋底省（`KEEP`），留下的點都是舊的，骨架、換色、分件照舊。頂點色存 8 位元。
- 頭髮四周要留寬（`APART`）：不然遠看時縮圖會把旁邊衣服的血色混進頭髮。
- 套到別人身上要拍圖看過（阿伯和其他七人做過）。沒有死亡圖的人（路人）只出 GLB。

## 魏軍甲兵共用件（#447）
`lamellar.py`（甲片列、盔、腰帶、肩帶、寫回 GLB）和 `lamellar_paint.py`（鐵、繩、鎏金銅、皮、織邊、布）給 `tools/people/soldiers/army_kit.py`、`spearman.py`、`armor.py`、`crossbowman.py` 用。函式第一個參數是呼叫它的腳本，種子、尺寸、顏色都從那裡讀；某一個兵畫法不同的部分，寫在他自己的腳本裡。舊輸入取自 git 歷史，commit 寫在各腳本開頭。
士兵和平民腳本在 `soldiers/`，第一人稱手臂在 `hands/arms.py`；`tools/weapons/melee/shield_sword/` 是盾和刀，屬武器。
