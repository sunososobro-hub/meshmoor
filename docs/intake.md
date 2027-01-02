# 收錄掃描：把遊戲裡還沒進素材庫的模型收進來

排程工人照這份做。一次一小批（最多 10 個檔），寧可少收。這裡是公開倉庫，推上去就收不回來。

## 掃哪裡
- 排程指令列的遊戲倉庫。讀不到的跳過，回覆裡寫是哪一個。
- `docs/intake-state.json` 記每個倉庫上次掃到的 commit（沒有就建）。沒有新 commit、也沒有上次剩下的，就直接結束。
- 找 `.glb`、`.gltf`、貼圖、音效，和 `catalog.json`／`games/` 比對，已收的（同內容或同一個東西）不重收。

## 授權：全部成立才收（除了 `third-party/` 以外都是 CC0）
*Everything outside `third-party/` is CC0; this list is for that part.*

- 能查到來源：本專案自己寫程式產生、owner 自己的 AI 生成圖，或明確標 CC0 的素材。
- MIT、Apache-2.0、BSD、CC BY 4.0 的素材：不進 CC0 區，只能放 `third-party/<來源名>/`，照 [`third-party/README.md`](../third-party/README.md)。排程掃描不自己收這種，列進下面的待確認單。
- CC BY-SA、GPL 類、禁止商用（NC）、禁止改作（ND）、付費素材、遊戲拆出來的、來源查不到的：兩區都不收。網路抓的，查得到來源和授權才算數。
- 來源寫進該資料夾的 README 或 `SOURCES*.json`。

## 敏感：中一項就不收
- 商標、品牌、店名、logo、看得出是別人 IP 的角色或造型。
- 真實人物的長相或聲音、照片裡認得出的人、車牌、地址、個資。
- 血腥、裸露、政治、宗教上可能冒犯的東西。
- 單上、README 或指令寫了私有、不公開、暫停公開的。
- 拿不準就是不收。

## 收
- 放哪、怎麼命名照 `tree-rules.md`；跑 `python3 tools/catalog.py --update`，拍照（`tools/shots.mjs`）並實際看過每一張。
- 不改遊戲倉庫、不動別的遊戲的 `games/` 版本檔、不 force push。
- 拿不準而沒收的，列在私有倉庫 `tiecuo` 的一張「素材收錄待確認」單（沒有就開），寫檔名和原因，不要寫在這個公開庫。同一個檔不重複列。
