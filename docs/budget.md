# 素材大小關卡

素材推上 `main` 就會送到 R2，遊戲的 CI 看不到，所以大小在這裡擋（`.github/workflows/budget.yml`，#371）。

```
python3 tools/check.py --budget
```

範圍：`base/`、`styles/`、`games/`、`phone/`、`third-party/` 底下的素材檔（`.json`、`.md`、程式不算）。

| 項目 | 怎麼算 |
|---|---|
| 三角形 | 畫出來的數量：同一個網格用兩次算兩次 |
| 貼圖像素 | GLB 用到的所有貼圖（內嵌＋外部）寬×高加總；圖檔就是自己的寬×高 |
| 材質數、繪製次數 | 材質幾個；網格片段畫幾次 |
| 透明 | 有 `BLEND`／`MASK` 材質，或圖檔帶透明色版 |
| 檔案大小 | bytes。聲音只看這一項 |

同一個指令也查方向盤朝向（`tools/steering.py`，#581）：有 `steering_wheel` 節點的 GLB，車頭朝 +z 時盤的上緣要比下緣靠前，裝反就紅。併在 `cabin` 裡、沒有節點的查不到。

也查駕駛艙和機車車頭的掛點（`tools/sockets.py --check-cockpits`，[vehicle-sockets.md](vehicle-sockets.md)）：缺一個，或跟模型對不上就紅。

同一個流程另有一步列出太糊或拉長的模型（`tools/density_gate.py`，#586），**不合格會擋**（例外登錄在 `tools/pbr/blur_ok.json`），見 [pbr-gate.md](pbr-gate.md)「糊貼圖關卡」。

## 規則

- `tools/budget.json` 的 `files` 有列的檔：任何一項不得超過列的數字的 1.1 倍（透明不能從無變有）。
- 沒列、但 base commit 已經有的檔：跟那個版本比，一樣 1.1 倍。
- 新檔案（改名、搬家也算）：不得超過 `caps` 裡它那一類的上限。類別是資料夾：`styles/<題材>/<畫風>/<種類>`，沒有就用同畫風的 `styles/*/<畫風>`；`base/`、`games/` 由近到遠找。
- 上限是 2026-12-29 各類現有最大值加約一成（20 以下照現有最大值）。
- 「同時出現幾百個以上的每個不超過 400 三角形」這類規定看 [refine.md](refine.md)，關卡看不出來。

## 真的要放寬

同一個 PR 裡寫原因：

```
python3 tools/check.py --budget --update --why "為什麼要變大" styles/…/檔.glb
```

新類別或新檔超過類別上限而且合理：上面這行把它記進 `files`，或改 `caps` 那一列並在 PR 寫原因。
