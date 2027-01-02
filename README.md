# meshmoor 零件工廠

**除了 [`third-party/`](third-party/README.md) 以外都是 CC0，放心下載**：可商用、可改、可轉傳，不用問、不用標名字。`third-party/` 的素材也能商用，但要標名字，照各資料夾的 `LICENSE`。

![素材圖牆：模型、貼圖、音效（音效以波形表示）](docs/wall.webp)

```mermaid
flowchart LR
  A["素材庫<br>模型・貼圖・音效"] -->|推上 main| B["Cloudflare R2"] -->|下載| C["遊戲載入"]
```

<details><summary><b>全部模型照片</b>（按題材分）</summary>

<!-- tree:start -->
<details open><summary><b>三國・低模</b>　96 個</summary><br>

![三國・低模的模型照片](docs/shots/three-kingdoms-lowpoly.webp)

</details>
<details><summary><b>三國・寫實</b>　35 個</summary><br>

![三國・寫實的模型照片](docs/shots/three-kingdoms-realistic.webp)

</details>
<details><summary><b>台灣・低模</b>　248 個</summary><br>

![台灣・低模的模型照片](docs/shots/taiwan-lowpoly.webp)

</details>
<details><summary><b>台灣・寫實</b>　75 個</summary><br>

![台灣・寫實的模型照片](docs/shots/taiwan-realistic.webp)

</details>
<details><summary><b>現代・低模</b>　84 個</summary><br>

![現代・低模的模型照片](docs/shots/modern-lowpoly.webp)

</details>
<details><summary><b>現代・寫實</b>　287 個</summary><br>

![現代・寫實的模型照片](docs/shots/modern-realistic.webp)

</details>
<!-- tree:end -->

</details>
<details><summary><b>零件樹、常用文件、英文說明</b></summary>

*Everything outside [`third-party/`](third-party/README.md) is CC0, free for anything. Commercial use, changes and re-sharing are all fine. No need to ask or credit; "meshmoor" is welcome if you want to. Files in `third-party/` need credit: follow the `LICENSE` and `SOURCE.md` in each folder.*

![零件樹：先分題材，再分低模或寫實，再分種類](docs/tree.svg)

**怎麼運作**：在這裡改模型 → 自動送到 R2 → 玩家下載。

| 我想要 | 看這裡 |
|---|---|
| 放新零件 | [分類規則](docs/tree-rules.md) |
| 放要標名字的素材（MIT、CC BY…） | [third-party 規則](third-party/README.md) |
| 讓遊戲用這些零件 | [接入說明](docs/connect-a-game.md) |
| 知道 R2 怎麼運作、做到哪了 | [R2 計畫](docs/r2-plan.md) |
| 查零件名、動作、限制 | [Model details](docs/models.md) |

<details><summary>In English: what this is, how to release and reuse</summary>

Shared 3D models and textures for our games. Every push to `main` is copied to Cloudflare R2, and the games are being moved to load from there. Folders follow the tree above since 2026-12-25; the old names still work for the games (`tools/r2/moved.json`). Logos, team names, songs and Mixamo-derived animations never go in this repo; it is public.

### Release a model

1. Change the model and push to `main`. Note the full 40-character commit, and wait until the `r2` check on that commit is green.
2. In a second commit, put that commit in `games/<game>/version.json`: `{"ref":"<commit>"}`. Players get it in about 5 minutes.
3. Something wrong? Put the previous commit back.

Run `python3 tools/catalog.py --update` after adding or changing models, then push `catalog.json`. Never force-push: released games point at old commits.

### Use the models in another project

Pick a shelf in [`catalog.json`](catalog.json), copy its `ref` into your project. No credit needed, except for shelves in `third-party/`: show the shelf's `credit`. Address: `https://cdn.jsdelivr.net/gh/sunososobro-hub/meshmoor@<ref>/<path>/<file>`. A commit never changes, so your project keeps looking the same.

`version.json` in the root is read only by an older live build of Army at the Walls. Leave it until that build is replaced.

</details>

</details>

## License

除了 `third-party/` 以外都是 [CC0 1.0](LICENSE)。根目錄的 `LICENSE` 只管 `third-party/` 以外的檔案；`third-party/` 每個資料夾照自己的 `LICENSE`，要顯示的名字寫在 `SOURCE.md`。

[CC0 1.0](LICENSE) for everything outside `third-party/`, since 2026-12-24 (earlier commits said CC BY 4.0). The `LICENSE` in the root does not cover `third-party/`: each folder there has its own `LICENSE`, and the credit to show is in its `SOURCE.md`. Where the CC0 sources we built on came from: `base/README.md`, `styles/modern/realistic/README.md` and the `SOURCES*.json` files.
