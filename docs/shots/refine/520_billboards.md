# 遠景平面圖：寫實相思樹、檳榔樹

![舊／新](520_billboards.jpg)

從 `styles/modern/realistic/nature/farm/` 的近景模型烤出，512×512，跟 [418](418.md) 同一支程式、同一種格式：底緣在地面、中心在樹幹，`fill` 都是 1，邊長就是樹高。**新檔名**：`farm_acacia`、`farm_betel_palm`；舊的兩張留著，給還在用低模樹的版本。

裁切用的矩形（左上為原點，`[左,上,右,下]`，含 16 像素邊），不重疊，一個樹冠、一個樹幹：見下表。圖裡已經帶淡淡的光影，比 `farm/` 遠級模型的圖暗約兩成；要接得起來，顏色乘上「提亮」那一欄。

| 名字 | 樹冠 | 樹幹 | 提亮（線性 RGB） |
|---|---|---|---|
| `farm_acacia` | `[49,0,452,265]` | `[170,265,421,512]` | 1.22, 1.24, 1.20 |
| `farm_betel_palm` | `[132,0,374,155]` | `[232,155,282,512]` | 1.22, 1.20, 1.27 |

重烤：

```sh
THREE_DIR=<three@0.128> PLAYWRIGHT=<playwright> CHROME=<chromium> BILLBOARD_ONLY=farm_acacia,farm_betel_palm node tools/billboards/bake.mjs
```
