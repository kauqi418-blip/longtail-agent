# DEMO_SCRIPT — Solana Long-Tail Sentinel（賽道 A）

> 3 分鐘（180 秒）示範錄影腳本。全程**繁體中文**口播，關鍵詞可夾一句英文。
> 錄影前提醒：`.env` 已填好 CoinGecko Analyst 金鑰（`x-cg-pro-api-key`），**畫面絕對不要出現金鑰**，也不要打開 `.env` 檔。
> 錄影前先開好終端機、`cd C:\Users\kauqi\OneDrive\桌面\longtail-agent`，並執行 `$env:PYTHONPATH="src"`。

---

## 段落 0｜開場（0:00 – 0:15）

- **畫面**：停在終端機，游標閃爍。可先 `cls` 清畫面。
- **指令**：無。
- **要講的重點**
  - 中文：「這是一支給 Solana 長尾迷因幣與代幣化股票（xStocks）用的 24/7 風險哨兵，沒有 UI，是給 AI Agent 用的 CLI 加 MCP。」
  - English: "A CLI + MCP risk sentinel for Solana long-tail tokens."

---

## 段落 1｜環境與資料源（0:15 – 0:35）

- **畫面**：輸入指令後停一下，讓終端機顯示。
- **指令**：
  ```
  python -m longtail_agent catalog
  ```
- **要講的重點**
  - 中文：「它盯的是真實的 xStocks 鑄造地址，資料來自 CoinGecko Analyst API 加上 Solana 鏈上 RPC；現在是 Live 模式，不是假資料。」
  - English: "Real xStock mints, live CoinGecko Analyst + Solana RPC."

---

## 段落 2｜連線實測 ping（0:35 – 1:05）

- **畫面**：游標停在指令行，按下 Enter，等 JSON 出現（約 2–3 秒）。
- **指令**：
  ```
  python -m longtail_agent ping
  ```
- **要講的重點**
  - 中文：「ping 一次同時驗證兩個來源：CoinGecko 回『To the Moon』、Solana 回『ok』，`has_key` 是 true，代表 Analyst 金鑰已載入。」
  - English: "CoinGecko and Solana both green — the Analyst key is loaded."
- **畫面提示**：手指可指一下 `"mode": "live"` 與 `"solana": "ok"`。

---

## 段落 3｜核心風險掃描 scan（1:05 – 1:45）

- **畫面**：游標停在指令行，Enter，等結果（約 5–8 秒）。
- **指令**：
  ```
  python -m longtail_agent scan XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB
  ```
- **要講的重點**
  - 中文：「掃描特斯拉 xStock。它拿到即時價格、流動性、FDV、成交量，再回鏈上直接讀 SPL 鑄造帳戶，抓出『鑄造權還活著』是高風險、『凍結權還活著』是中風險，總分 32 分。」
  - English: "Live market data plus a direct SPL mint read — live authorities flagged."
- **畫面提示**：指到 `score 32/100 (medium)` 與兩行 `[high]`／`[medium]` findings。

---

## 段落 4｜可追溯盡職調查 memo（1:45 – 2:15）

- **畫面**：游標停在指令行，Enter。
- **指令**：
  ```
  python -m longtail_agent memo XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB
  ```
- **要講的重點**
  - 中文：「memo 把同樣的資料輸出成一份人看得懂的報告，重點是每一條結論後面都標了來源——這筆是 CoinGecko、那筆是 Solana RPC，完全可追溯。」
  - English: "Same numbers, human-readable, every finding traceable to its source."
- **畫面提示**：指到每個 finding 下面的 `source: solana-rpc`。

---

## 段落 5｜MCP 工具化（2:15 – 2:45）

- **畫面**：先 `cls` 清畫面，再輸入指令；出現後停在等待輸入狀態 2–3 秒即可（伺服器會持續等 JSON-RPC）。
- **指令**：
  ```
  python -m longtail_agent serve-mcp
  ```
  若想示範「掛進 Claude Code」，在另一個小視窗跑這行（不用真的連上）：
  ```
  claude mcp add --transport stdio sol-sentinel -- python -m longtail_agent serve-mcp
  ```
- **要講的重點**
  - 中文：「同一個引擎可以掛成 MCP server，總共 7 個工具：scan_token、token_memo、compare_tokens、get_price、watchlist 跟 alerts。任何支援 MCP 的 Agent 都能直接呼叫，例如 Claude Code。」
  - English: "Ship the same engine as an MCP server — 7 tools any MCP agent can call."

---

## 段落 6｜收尾（2:45 – 3:00）

- **畫面**：停在全景。
- **指令**：無。
- **要講的重點**
  - 中文：「一句話：一點就掃、每個數字都有出處、24 小時幫你盯著長尾代幣。CoinGecko 與 Solana 的資料，全部來自真實 API。」
  - English: "One command, every number traceable, watching the long tail 24/7."
- **結尾字幕（可選）**：`Solana Long-Tail Sentinel · CoinGecko × Superteam`

---

## 錄影檢查清單

- [ ] 終端機字體放大（建議 16–18pt），背景深色。
- [ ] 畫面無 `.env`、無任何金鑰字串（金鑰一律只留在 `.env`）。
- [ ] Live 模式（`has_key` 為 true）已在 ping 段落清楚露出。
- [ ] 每段指令按 Enter 前先停半秒，方便後製剪接。
