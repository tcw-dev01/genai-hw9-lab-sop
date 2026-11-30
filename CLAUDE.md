# CLAUDE.md：阿哲學長的實驗室手冊

這份文件寫給在這個 repo 工作的 AI（Claude Code、Codex 等）和人類協作者。**開始任何修改前先讀完這份文件。**
看完之後你應該能回答：「這個專案接下來要怎麼做下去？」答案就是：照著第 4 節的流程，一次加一個 SOP。

---

## 1. 專案目的

- **是什麼**：生科系大學部常用實驗的 SOP（標準作業流程）網站。一個實驗一頁，每頁格式完全一樣。
- **給誰看**：剛進實驗室的大學部學生。假設讀者修過普生、普化，但沒有自己配過藥、跑過膠。
- **要解決的問題**：口耳相傳的流程常漏掉細節（EDTA 要調 pH 才會溶、Taq 最後加），配藥也常算錯。所以每頁固定有安全提醒、會自動換算的試劑表、可勾選的步驟、常見問題。
- **語氣**：正文用清楚的書面中文（臺灣用語、繁體）；只有「學長提醒」用阿哲學長的口語。
- **網址**：<https://tcw-dev01.github.io/genai-hw9-lab-sop/>（GitHub Pages，從 `main` 分支的 `docs/` 發布）。

## 2. 目錄結構

```
content/
  site.json              網站名稱、標語、repo 網址、分類清單
  protocols/<id>.json    ★ 每個 SOP 一個檔，內容只放這裡
src/
  style.css              全站樣式（顏色 token、元件）
  app.js                 全站互動：搜尋篩選、用量換算、步驟勾選
tools/
  schema.py              SOP 欄位格式的唯一定義
  new.py                 建立新 SOP 草稿
  build.py               content/ + src/ → docs/
  check.py               規則檢查（格式、寫作規則、docs/ 是否最新）
  render_check.py        用 Edge 實際打開每一頁檢查畫面與互動
docs/                    ⚠ build 產物，GitHub Pages 發布這裡；不要手改
CHANGELOG.md             每次改內容都加一行
```

| 想改的東西 | 改哪裡 | 不要改 |
|---|---|---|
| 某個實驗的內容 | `content/protocols/<id>.json` | `docs/protocols/<id>.html` |
| 新增分類 | `content/site.json` ＋ `src/style.css` 的 `--cat-<id>` 與 `.cat-<id>` | — |
| 網頁版型、區塊順序 | `tools/build.py` | `docs/` |
| 顏色、字體、間距 | `src/style.css` 的 `:root` token | 在元件裡直接寫色碼 |
| 互動功能 | `src/app.js` | 引入外部 JS 套件 |
| SOP 欄位 | `tools/schema.py` → `build.py` → `check.py` → 本文件第 5 節 | 只改其中一處 |

## 3. 命名與放置規則

- **SOP id**：英文小寫 kebab-case，只能有 `a-z`、`0-9`、`-`。檔名＝id：`content/protocols/pcr-taq.json`。
  - 用「方法名＋區分用的規格」：`pcr-taq`、`agarose-gel`、`tae-50x`、`edta-0-5m`（小數點寫成 `-`）。
  - id 一旦發布就不要改（網址會壞）。要改名只改 `title`。
- **輸出網址**固定是 `docs/protocols/<id>.html`，由 build 自動產生。
- **分類**只能用 `site.json` 裡有的：`buffer`（溶液配製）、`molecular`（分子生物）、`micro`（微生物）。
- 一個實驗只有一頁。同一個實驗的變化版（例如 2% 膠）寫在原頁的 `tip` 或試劑換算，不要另開新頁；只有流程明顯不同才開新頁（例如 Taq PCR vs. 高保真 PCR）。

## 4. 新增或修改 SOP 的流程（一定要照順序）

1. **確認範圍**：先問使用者要加哪個實驗、用哪份說明書或手冊當依據。沒有來源就先停下來問，**不要憑記憶編配方**。
2. **建立草稿**：`python tools/new.py <id> "<標題>" <分類>`。
3. **填內容**：把草稿裡每個 `TODO` 換成真的內容，遵守第 5、6 節。順手把相關 SOP 填進 `related`（雙向：對方的 `related` 也加上這頁）。
4. **檢查**：`python tools/check.py`，必須 **0 FAIL**。WARN 要逐條看過，在回報時說明為什麼保留。
5. **產生網頁**：`python tools/build.py`，再跑一次 `check.py`（它會確認 `docs/` 和 `content/` 一致）。
6. **畫面檢查**：`python tools/render_check.py <截圖資料夾>`，必須 0 個問題；並至少看一張新頁面的手機截圖。
7. **紀錄**：在 `CHANGELOG.md` 最上面加一行：`- YYYY-MM-DD 新增／修改 <id>：一句話說明`。
8. **上傳**：使用者同意後才 commit、push。commit 訊息格式：`新增 SOP：<title>` 或 `修改 SOP <id>：<說明>`。

修改既有 SOP 時，跳過第 2 步，其他照做，並更新該檔的 `updated`。

## 5. SOP 內容格式

完整欄位定義在 `tools/schema.py`（網站的「如何新增 SOP」頁也是從它產生的）。重點如下：

| 欄位 | 規則 |
|---|---|
| `title` | 中文名稱，必要時加括號說明規格，例如「洋菜膠電泳（1% agarose gel）」 |
| `summary` | 60 字內，卡片上顯示；講「這是做什麼的」＋「最關鍵的一件事」 |
| `level` | 1 入門／2 需要練習／3 需要學長姐陪同 |
| `safety` | 至少 1 條，依嚴重程度排序（danger → caution → info） |
| `reagents.scale` | 換算的單位：反應類用「管」、溶液類用「mL」；PCR 這種 master mix 設 `excess: 0.1` |
| `reagents.items` | `amount` 只寫數字，單位寫在 `unit`；`mode`：`add` 照份數換算、`to` 補至總體積、`fixed` 每份另加（例如模板 DNA） |
| `steps` | 一步一個動作，**以動詞開頭**；時間寫在 `time`，注意事項寫在 `tip` |
| `senior_tip` | 阿哲學長口語，1–3 句，講新手最常犯的錯，不重複步驟內容 |
| `troubleshooting` | 至少 2 條，每條都要有問題、可能原因、解決方法 |
| `references` | 至少 1 條；配方數字的來源。`url` 只放確定存在的 https 網址，不確定就留空字串 |

**安全等級怎麼選**

- `danger`：會讓人受傷：腐蝕性化學品、高溫突沸、UV、高壓電、致突變物。
- `caution`：會讓實驗失敗、汙染或違反實驗室規定：生物廢棄物、酵素要放冰上。
- `info`：好習慣：對照組、桌面消毒、標籤。

## 6. 寫作規則（check.py 會自動檢查標 ✔ 的項目）

- ✔ 微升、微莫耳寫 `µL`、`µM`、`µg`，不寫 `uL`、`ul`。
- ✔ 溫度寫 `°C`，不寫 `℃` 或「度C」。
- ✔ 數字和單位之間空一格：`25 µL`、`95 °C`、`250 rpm`（違反會 WARN）。
- ✔ 沒有 `TODO`、沒有格式外的欄位、`related` 指到存在的頁面且雙向互連。
- 範圍用 en dash：`15–30 秒`；負溫度用減號：`−20 °C`。
- 化學式用下標字元：`H₂O`、`Na₂EDTA·2H₂O`、`Mg²⁺`。
- 文字欄位只能用 `**粗體**` 和 `` `程式碼` `` 兩種標記，不要寫 HTML。
- **數字必須有來源**：配方用量、溫度、時間都要來自 `references`。自己的經驗只能寫在 `senior_tip` 或 `tip`，而且不能和來源矛盾。
- 不寫任何人名、實驗室內部資料、儀器財產編號。

## 7. 網頁風格

- 風格：乾淨的實驗筆記本。米白底、深藍黑字、青綠色（`--accent`）為主色；支援深色模式（`prefers-color-scheme`）。
- **顏色只能用 `src/style.css` 的 `:root` token**。分類色是 `--cat-<id>`，安全色是 `--danger`／`--caution`／`--info`，深色模式要同時定義。
- 每個 SOP 頁的區塊順序固定：目的與原理 → 安全注意 → 器材 → 試劑與用量 → 步驟 → 學長提醒 → 常見問題 → 參考資料 → 相關 SOP。**安全注意一定在試劑和步驟之前。**
- 手機（390 px 寬）不能有整頁水平捲動；試劑表在手機上會變成一列一張小卡。
- 只用 Python 標準函式庫和原生 JS，不引入框架、CDN 或字型檔，確保 GitHub Pages 直接能跑、離線也能看。
- 圖示用 `build.py` 裡的 inline SVG，不用 emoji 當圖示。

## 8. AI 修改時的規則

**要做**
- 修改前先讀相關的 `content/protocols/*.json` 和本文件；修改後跑第 4 節的檢查。
- 不確定的科學事實（濃度、溫度、時間）先問使用者或查說明書，並在回報時說明依據。
- 回報時列出：改了哪些檔案、check／render_check 的結果、有哪些 WARN 以及原因。

**不要做**
- 不要手改 `docs/`；`check.py` 會抓到。
- 不要為了讓 check 通過而刪掉安全提醒、常見問題，或放寬 `check.py` 的規則。要改規則，先和使用者討論，再同步修改 `schema.py`、`check.py`、本文件。
- 不要更改已發布 SOP 的 `id`。
- 不要在沒有使用者同意時 push 或改 GitHub 設定。

## 9. 完成定義（Definition of Done）

- [ ] `python tools/check.py` → 0 FAIL
- [ ] `python tools/render_check.py` → 0 個問題，看過手機截圖
- [ ] 新頁面出現在首頁卡片、分類計數正確、搜尋關鍵字找得到
- [ ] `related` 雙向連結
- [ ] `CHANGELOG.md` 已更新
- [ ] 使用者確認後 commit、push，確認 GitHub Pages 上線

## 10. 接下來可以做的 SOP（待辦清單）

依優先順序。做完一個就從這裡移到 `CHANGELOG.md`。

1. `miniprep`：質體小量抽取（molecular；轉形之後）
2. `restriction-digest`：限制酶切（molecular；接電泳）
3. `nanodrop`：核酸濃度測定（molecular）
4. `glycerol-stock`：菌種甘油保存（micro）
5. `te-buffer`：TE buffer 配製（buffer；用到 EDTA 母液）
