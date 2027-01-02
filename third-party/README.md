# third-party/：要標名字的素材

**這一區不是 CC0。** 除了 `third-party/` 以外，整個素材庫都是 CC0。用這裡的東西，要照該資料夾的 `LICENSE` 做，並顯示 `SOURCE.md` 寫的名字。

*Files in this folder are not CC0. Everything outside `third-party/` is. Follow the `LICENSE` in each folder and show the credit line given in its `SOURCE.md`.*

## 收什麼

| 收 | 不收 |
|---|---|
| MIT、Apache-2.0、BSD-2-Clause、BSD-3-Clause、CC BY 4.0 的素材，和用這類程式烘出來的圖 | CC BY-SA、GPL 類、禁止商用（NC）、禁止改作（ND）、付費、遊戲拆出來的、來源查不到的 |

本來就是 CC0 的放原本的地方，不放這裡。商標、真人長相這類敏感的東西，照 [`docs/intake.md`](../docs/intake.md) 一樣不收。

## 放法

一個來源一個資料夾 `third-party/<來源名>/`（英文小寫，單字用 `-` 接），裡面一定要有：

- `LICENSE`：授權全文，照抄原本的。同一個來源有兩種授權就分成兩個資料夾。
- `SOURCE.md`：照下面的格式，每項一行。Apache-2.0 的來源有 `NOTICE` 就一起放進來。

```markdown
# 範例貼圖

- 作者：Jane Example
- 版權行：Copyright (c) 2025 Jane Example
- 網址：https://example.com/textures
- commit：0123456789abcdef0123456789abcdef01234567
- 授權：MIT
- 改了什麼：縮成 1024 px，轉成 webp
- 要顯示的名字：Textures by Jane Example (MIT)
```

- `commit` 要完整 40 碼；來源沒有 commit 就寫下載日期 `YYYY-MM-DD`。
- `授權` 只能寫上表左欄的名字。MIT 和 BSD 的版權行要和 `LICENSE` 裡的一樣。
- 要在首頁看到模型，附 `index.json`，格式和 `styles/taiwan/realistic/index.json` 一樣。沒附的，首頁只列名字和授權。

## 兩邊不混

`third-party/` 的東西不能拿去做 CC0 區的素材。混了就整件算 `third-party/`，放這裡。反過來可以：這裡的素材可以用 CC0 區的貼圖。

## 步驟

1. 放好檔案，先 commit。
2. 第一次放，在 `tools/budget.json` 的 `caps` 加一列 `third-party/<來源名>`，PR 寫為什麼是這個數字。
3. 要做手機版小檔，把檔名加進 `tools/phone.py` 的 `FILES` 再跑一次。`LICENSE` 和 `SOURCE.md` 會自動跟著，並註明圖有縮小。
4. 跑 `python3 tools/catalog.py --update`。`catalog.json` 的 `license`、`credit` 從 `SOURCE.md` 填，不要手改。
5. 跑 `python3 tools/third_party.py`。CI 跑的是同一支，缺檔、缺名字、授權不收、兩邊混了都會紅。

遊戲用了這裡的東西，要在遊戲裡顯示「要顯示的名字」。R2 的清單裡，檔案和它的 `LICENSE`、`SOURCE.md` 在同一個資料夾名底下；缺任何一份，那個來源整包不會上傳。

檢查看不出「用這裡的貼圖重新烘過的 CC0 素材」，這一項靠做的人和看 PR 的人把關。零件樹和照片牆目前只畫 CC0 區。
