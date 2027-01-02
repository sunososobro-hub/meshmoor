# 汽車尺寸、輪心與輪組掛點（#431）

## 通用規格

沿用 `nodes[0].extras.sockets`（`{name: [[x,y,z], ...]}`，公尺，Y 朝上、+Z 朝前）。所有近、中、遠景使用近景的同一套基準，不將簡化版輪廓變動傳給消費端。
- `vehicle_bounds`：近景車身實際包圍盒（兩角 min/max，含後視鏡、外部配件；不含獨立輪胎）；旋轉鼓以實際 POSITION 頂點轉換量測，其餘使用 POSITION accessor min/max 加上節點階層平移。
- `vehicle_footprint`：原有設計名義長寬（水平兩角），保留既有消費端數值以供之後相容接入。**不是包含後視鏡的幾何外框，也不是新的碰撞規則。** 接入端不可把兩者直接互換。
- `wheel_fl/fr/rl/rr`：按車身原有輪子節點命名；三軸車用 `wheel_r1l/r1r/r2l/r2r`。每個兩點為輪心及其名義接地點，兩點距離即名義半徑。左右輪座標保留正負 X。
- `*_in` 表示獨立掛載的內輪；`*_embedded_in` 僅為一體式雙胎組合的內胎輪心（**不可再掛一個 mesh**）。`service_wheel_dual` 的內胎中心距外胎 .335 m，來自 service.py。
- 獨立輪組的 `wheel_radius` 兩點為原點與近景量測的 +Y 胎面半徑；`wheel_embedded_in` 供一體式雙胎組合識別。輪子旋轉／縮放由既有 node transform 或資產 index、消費端設定處理，未改動。
- 10 款具輪節點的車使用實際 GLB 的中心座標（近中遠逐檔比對），其餘依既有資產 index、生成器 `tools/vehicles/cars/vans.py`、`tools/vehicles/cars/service.py`、`tools/vehicles/trucks/pickup.py` 與既有消費端對照。五款休旅／廂車沒有獨立 wheel nodes，X 使用既有裝配值，Y/Z 對照生成器輪拱與輪組半徑。未自行猜新座標。
- Hatchback 的素材 index 預設鋁圈、現有消費端使用鐵圈；兩組同半徑，保留選擇差異。不移動材質或配件。
- `tools/vehicle_sockets.json` 為可重跑的資料，`python3 tools/sockets.py --vehicles` 寫入，`python3 tools/sockets.py --check-vehicles` 驗證三個 LOD 及既有輪節點。若生成器更改尺寸或輪子，須重新量測及更新資料，不能無條件沿用舊座標。

## 駕駛艙和機車車頭（第一人稱，tin-apocalypse#1467）

檔名有 `cockpit` 的 GLB（現在是 `offroad_cockpit`、`moto_cockpit`）。同一套格式，寫在 `nodes[0].extras.sockets`；遊戲照這些掛、照這些轉，換一個駕駛艙不用改遊戲程式。

| 掛點 | 哪些要有 | 兩點的意思 |
|---|---|---|
| `view_driver` | 都要 | 第一人稱鏡頭放哪裡；往前看 1 公尺的點（和車廂的 `view_front` 同一種寫法）。機車的 `eye` 是騎士真正的眼睛，這個比它稍後面，手才在畫面裡 |
| `steer_axis` | 都要 | 方向盤或龍頭的轉軸：節點 `steering_wheel`／`handlebar` 的原點；往下沿著轉向柱的一點。**軸的方向＝第一點減第二點**（朝駕駛），右手定則正轉是左轉 |
| `wiper_*_axis` | 每個 `wiper_*` 節點一組，名字是節點名加 `_axis` | 雨刷軸心（節點原點）；往車內的一點。軸的方向同樣是第一點減第二點（穿出玻璃），負轉是從停的位置往上刷 |
| `vehicle_footprint` | 有 `steering_wheel` 的 | 原本配的那台車的名義長寬，和車身的同名掛點同義；遊戲拿寬度換算裝進別台車要拉多寬 |

- 資料在 `tools/sockets.py` 的 `COCKPITS`。重跑生成器（或新做一個駕駛艙）之後跑 `python3 tools/sockets.py` 補寫；只動 JSON，幾何不變。
- `python3 tools/sockets.py --check-cockpits [檔案]` 查：缺掛點、軸心不在節點原點（差超過 1.5 mm）、`steer_axis` 不是盤緣自己的軸，都不過。`tools/check.py --budget`（CI）會跑。
- 節點名也是約定：`steering_wheel`、`wiper_*`；機車 `handlebar`、`tach_bar`（scale.x 0..1 是轉速）、`digit_100`／`digit_10`／`digit_1`（一張圖並排 0～9 和空白共 11 格）、材質 `mirror`、`paint`。

## 資產清單（m）

| 車身 | 名義寬×長 | 實際包圍盒寬×高×長 | 名義／輪組半徑最大差 (mm) |
|---|---:|---:|---:|
| ambulance | 2.00 × 5.59 | 2.578 × 2.585 × 5.595 | 0.53 |
| bus_city | 2.50 × 11.92 | 2.820 × 3.000 × 11.918 | 0.53 |
| citycar_body | 1.55 × 3.43 | 1.828 × 1.695 × 3.434 | 0.87 |
| coach | 2.50 × 12.22 | 2.800 × 3.241 × 12.222 | 0.53 |
| coupe_body | 1.80 × 4.38 | 1.989 × 1.181 × 4.377 | 1.01 |
| fire_engine | 2.50 × 8.51 | 2.999 × 2.998 × 8.514 | 0.53 |
| hatchback_body | 1.80 × 4.15 | 2.122 × 1.310 × 4.152 | 1.00 |
| mpv | 1.86 × 4.80 | 2.346 × 1.625 × 4.800 | 1.00 |
| police_car | 1.86 × 4.90 | 2.262 × 1.686 × 4.904 | 0.53 |
| sedan_90s_body | 1.70 × 4.45 | 2.027 × 1.408 × 4.452 | 0.94 |
| sedan_body | 1.80 × 4.66 | 2.134 × 1.283 × 4.662 | 1.00 |
| suv_family | 1.86 × 4.73 | 2.327 × 1.570 × 4.727 | 1.24 |
| suv_small | 1.80 × 4.18 | 2.207 × 1.433 × 4.176 | 1.00 |
| taxi_estate | 1.80 × 4.69 | 2.165 × 1.544 × 4.693 | 0.88 |
| truck_box | 2.10 × 6.17 | 2.419 × 2.910 × 6.171 | 0.00 |
| truck_canvas | 1.90 × 5.33 | 2.170 × 2.276 × 5.333 | 0.20 |
| truck_flatbed | 1.60 × 4.16 | 1.961 × 1.869 × 4.158 | 0.00 |
| truck_garbage | 2.30 × 7.20 | 2.798 × 2.705 × 7.200 | 0.00 |
| truck_mixer | 2.50 × 7.99 | 3.047 × 3.322 × 7.991 | 0.00 |
| van_box | 1.70 × 4.84 | 2.131 × 1.755 × 4.835 | 1.00 |
| pickup_body | 1.95 × 5.71 | 2.373 × 1.727 × 5.713 | 1.08 |

輪組：car_wheel_alloy、car_wheel_cap、service_wheel_dual、service_wheel_large、service_wheel_small、suv_wheel、truck_wheel、truck_wheel_small、van_wheel、offroad_wheel。

## 驗收

- 21 車身、10 輪組 × 3 階，共 93 GLB；輪心對照及各 LOD metadata 完全一致。
- 所有 GLB 原始 JSON 除新增第一個 node 的 extras.sockets 外解析後完全一致；BIN chunk 與其後全部資料逐位元組一致。原點、幾何、索引、貼圖、材質、動畫、節點／transform 不動。
- 105,286,740 → 105,312,544 bytes，增加 25,804 bytes (0.0245%)；每檔增加都低於原始大小的 10%。既有 float NORMAL/COLOR_0 未重烘焙（避免超出 metadata 範圍）；這不是減面或烘焙交付。
- [前後頂點投影與掛點示意](shots/refine/431.jpg)：實際近景 POSITION 投影，並非材質畫面或遊戲實拍；橘線為名義輪胎半徑。所有幾何相同已由上述 byte comparison 證明。
- 未修改遊戲、版本或發布配置；未做手機 FPS、碰撞或交通驗收；消費端另行接入。未以軟體渲染假冒實機。
