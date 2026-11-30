# 阿哲學長的實驗室手冊

生科系大學部常用實驗的 SOP 網站。一個實驗一頁，格式都一樣；試劑用量輸入份數就會自動換算。

- 網站：<https://tcw-dev01.github.io/genai-hw9-lab-sop/>
- 專案規則（給 AI 與協作者）：[`CLAUDE.md`](CLAUDE.md)（[`AGENTS.md`](AGENTS.md) 指向同一份規則）

## 目前收錄

| 分類 | SOP |
|---|---|
| 溶液配製 | [0.5 M EDTA（pH 8.0）](https://tcw-dev01.github.io/genai-hw9-lab-sop/protocols/edta-0-5m.html)、[50X TAE](https://tcw-dev01.github.io/genai-hw9-lab-sop/protocols/tae-50x.html)、[LB 培養基](https://tcw-dev01.github.io/genai-hw9-lab-sop/protocols/lb-medium.html) |
| 分子生物 | [洋菜膠電泳](https://tcw-dev01.github.io/genai-hw9-lab-sop/protocols/agarose-gel.html)、[Taq PCR](https://tcw-dev01.github.io/genai-hw9-lab-sop/protocols/pcr-taq.html) |
| 微生物 | [熱休克轉形](https://tcw-dev01.github.io/genai-hw9-lab-sop/protocols/heat-shock-transformation.html) |

## 運作方式

```
content/protocols/<id>.json ──┐
content/site.json ────────────┼─► tools/build.py ─► docs/（GitHub Pages）
src/style.css、src/app.js ────┘          ▲
tools/schema.py（欄位定義）──────────────┤
                                         └─ tools/check.py 檢查內容規則與 docs/ 是否最新
```

每個 SOP 頁的區塊固定為：目的與原理 → 安全注意 → 器材 → 試劑與用量（可換算）→ 步驟（可勾選）→ 學長提醒 → 常見問題 → 參考資料 → 相關 SOP。

## 新增一個 SOP

```bash
python tools/new.py lb-medium "LB 培養基配製" buffer   # 1. 建草稿
# 2. 把 content/protocols/lb-medium.json 裡的 TODO 全部填完
python tools/check.py                                   # 3. 0 FAIL 才能繼續
python tools/build.py                                   # 4. 產生 docs/
python tools/check.py                                   # 5. 確認 docs/ 是最新的
python tools/render_check.py shots/                     # 6. 用 Edge 檢查畫面與互動（需要 playwright）
```

只需要 Python 3.10 以上（標準函式庫）；`render_check.py` 另外需要 `pip install playwright` 與 Microsoft Edge。

## 聲明

內容依試劑說明書與常用實驗手冊整理，僅供學習參考；實際操作請以所屬實驗室規定與試劑說明書為準。
