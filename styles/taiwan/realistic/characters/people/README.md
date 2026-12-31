# people：隨機台灣人

`male.bin`、`female.bin`（頭、38 條捏臉滑桿、髮型、衣服、手臂，各三個精細度）加一張共用貼圖 `people.webp`。
用編號生人的程式是 partmoor 的 `people` 零件；15 根骨頭跟 `styles/modern/realistic/characters/people_clips.glb` 同名，動作直接套。
身體以 MakeHuman（CC0）為底，皮膚、頭髮、衣服花紋是程式畫的，沒有用任何照片。CC0 1.0。

`survivor_man.glb`：固定長相的主角（有貼圖、有骨架，約 5.4 萬面，身高 1.75 m），骨頭名稱和動作跟上面同一套。衣服身體取自 `modern/realistic/characters/guest_5`（改色、加畫），頭取自 `three-kingdoms/realistic/characters/army_cloth`，短髮和背包是程式做的；改 `tools/people/hero.py` 重跑。CC0 1.0。

`survivor_*.glb`（青年、中年、老年，男女各一，穿外套）和 `student_man`、`office_woman`、`uncle`、`auntie`、`grandpa`、`grandma`、`worker`、`shopkeeper`（短袖的路人）：寫實的一整個人，近中遠三級、底色／法線／ORM 三張貼圖、可換衣服顏色，由 `tools/people` 做，做法和怎麼加人看那裡的 README。路人另有 `mask`、`sleeves` 兩個網格（口罩、長袖），預設不在場景裡。`<名>_dead.webp` 是同一個人死後的底色圖，換上去就是殭屍。`uncle_zombie.glb`、`survivor_young_woman_zombie.glb` 是連身形也變了的殭屍版（`tools/people/zombie_body.py`），單獨載入就能用。沒有照任何真人做。身體網格取自 MakeHuman（CC0，用到的檔列在 `SOURCES_people.json`），衣服、頭髮、鞋和所有貼圖都是程式做的。CC0 1.0。

`uncle_v2.glb`：阿伯的新衣服（近 4.8 萬面、中 1.4 萬、遠 4 千，貼圖 2048），骨架和零件名跟 `uncle` 一樣，多了 `jacket` 和小配件。死後多兩張：`uncle_v2_dead_normal.webp`、`uncle_v2_dead_orm.webp`（濕血的起伏和反光）。重做：`tools/people/uncle_v2.py`。

`uncle_v3.glb`：衣服同 `uncle_v2`，換了頭：有年紀的臉、灰白短髮、小鬍子和下巴鬍（近 5.5 萬面、中 1.6 萬、遠 4.8 千）。死後三張圖（`_dead`、`_dead_normal`、`_dead_orm`）的皮膚也重畫：屍斑、混濁的眼睛，血不蓋住五官。重做：`tools/people/uncle_v3.py`。

`uncle_v4.glb`：`uncle_v3` 的瘦身版，樣子一樣（近 4.4 萬面、中 1.5 萬、遠 4.8 千，貼圖 1024；死後三張圖 1024／512／256）。整組貼圖攤開 19 MB（`uncle_v3` 96 MB、`uncle` 17 MB）。貼圖版面不同，死後的圖不能跟 `uncle_v3` 混用。重做：`tools/people/slim.py`。

`office_woman_v3`、`worker_v3`、`auntie_v3`、`student_man_v3`、`grandpa_v3`、`shopkeeper_v3`、`grandma_v3`：各自 `_v2` 的瘦身版，樣子一樣（近 3.8～4.6 萬面，貼圖 1024；前五人另有死後三張圖 1024／512／256）。版面不同，死後的圖不能跟 `_v2` 混用。重做：`tools/people/slim.py <夾>/<名>_v2.glb <名>_v3`。
