"""build.py：把 content/（資料）+ src/（樣式與腳本）組成靜態網站 docs/。

用法：python tools/build.py            → 輸出到 docs/
      python tools/build.py <資料夾>   → 輸出到指定資料夾（check.py 用來比對 docs/ 是否最新）

docs/ 全部由這支程式產生，不要手動修改 docs/ 裡的檔案。只用 Python 標準函式庫。
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
SRC = ROOT / "src"


# ---------- 讀資料（utf-8-sig：Windows 編輯器存檔時加的 BOM 也能讀）----------

def load_site():
    return json.loads((CONTENT / "site.json").read_text(encoding="utf-8-sig"))


def load_protocols():
    out = []
    for p in sorted((CONTENT / "protocols").glob("*.json")):
        out.append(json.loads(p.read_text(encoding="utf-8-sig")))
    return out


# ---------- 小工具 ----------

def esc(s):
    return html.escape(str(s), quote=True)


def inline(text):
    """文字欄位允許 **粗體** 與 `程式碼` 兩種標記，其他一律跳脫。"""
    s = html.escape(str(text), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


def fmt(v):
    """數字顯示規則：和 src/app.js 的 fmt() 必須一致。"""
    if v == 0:
        return "0"
    a = abs(v)
    d = 1 if a >= 100 else 3 if a >= 1 else 4
    s = f"{v:.{d}f}".rstrip("0").rstrip(".")
    return s


def level_dots(level):
    dots = "".join(f'<span class="dot{" on" if i <= level else ""}"></span>' for i in range(1, 4))
    return f'<span class="level" title="難度 {level}：{schema.LEVELS[level]}" aria-label="難度 {level}／3">{dots}</span>'


def cat_chip(cat_id, cats):
    return f'<span class="chip cat-{esc(cat_id)}">{esc(cats[cat_id]["name"])}</span>'


def max_safety(p):
    order = list(schema.SAFETY_LEVELS)
    return max((s["level"] for s in p["safety"]), key=order.index)


ICON_FLASK = ('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3h6M10 3v6.2L4.6 18.4A1.8 1.8 0 0 0 6.2 21h11.6'
              'a1.8 1.8 0 0 0 1.6-2.6L14 9.2V3" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
              'stroke-linejoin="round"/><path d="M7.2 15h9.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>')

SAFETY_ICON = {
    "danger": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 20h20L12 3Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9.5v5M12 17.2v.3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    "caution": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 7.5v5.5M12 16.2v.3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    "info": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 11v5.5M12 7.8v.3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
}


# ---------- 版型 ----------

def layout(site, title, body, depth, active, description):
    pre = "../" * depth
    nav = [("index.html", "全部 SOP", "home"), ("contribute.html", "如何新增 SOP", "contribute")]
    nav_html = "".join(
        '<a href="' + pre + href + '"' + (' aria-current="page"' if key == active else "") + ">" + label + "</a>"
        for href, label, key in nav
    )
    full_title = site["name"] if title == site["name"] else f"{title}｜{site['short_name']}"
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="stylesheet" href="{pre}assets/style.css">
</head>
<body>
<a class="skip" href="#main">跳到主要內容</a>
<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="{pre}index.html">{ICON_FLASK}<span>{esc(site["name"])}</span></a>
    <nav class="topnav" aria-label="主要導覽">{nav_html}</nav>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="footer">
  <div class="wrap">
    <p>{esc(site["name"])}・內容依實驗室常見做法整理，實際操作請以所屬實驗室規定與試劑說明書為準。</p>
    <p><a href="{esc(site["repo"])}">GitHub 原始碼</a>・本站由 <code>tools/build.py</code> 依 <code>content/</code> 產生</p>
  </div>
</footer>
<script src="{pre}assets/app.js" defer></script>
</body>
</html>
"""


# ---------- 首頁 ----------

def render_card(p, cats, depth):
    pre = "../" * depth
    sl = max_safety(p)
    search = " ".join([p["title"], p["summary"], " ".join(p["tags"]), cats[p["category"]]["name"]]).lower()
    safety_badge = (f'<span class="badge badge-{sl}">{SAFETY_ICON[sl]}{schema.SAFETY_LEVELS[sl]}</span>'
                    if sl != "info" else "")
    return f"""<article class="card" data-category="{esc(p['category'])}" data-search="{esc(search)}">
  <div class="card-top">{cat_chip(p['category'], cats)}{safety_badge}</div>
  <h3><a href="{pre}protocols/{esc(p['id'])}.html">{esc(p['title'])}</a></h3>
  <p>{inline(p['summary'])}</p>
  <div class="card-meta">{level_dots(p['level'])}<span>{esc(p['time'])}</span></div>
</article>"""


def render_index(site, protocols, cats):
    counts = {c["id"]: sum(1 for p in protocols if p["category"] == c["id"]) for c in site["categories"]}
    chips = '<button class="filter" data-filter="all" aria-pressed="true">全部 <span>' + str(len(protocols)) + "</span></button>"
    chips += "".join(
        f'<button class="filter cat-{esc(c["id"])}" data-filter="{esc(c["id"])}" aria-pressed="false" title="{esc(c["desc"])}">'
        f'{esc(c["name"])} <span>{counts[c["id"]]}</span></button>'
        for c in site["categories"]
    )
    cards = "\n".join(render_card(p, cats, 0) for p in protocols)
    body = f"""<section class="hero">
  <p class="eyebrow">生科系大學部 · 實驗 SOP</p>
  <h1>{esc(site["name"])}</h1>
  <p class="lead">{esc(site["tagline"])}</p>
</section>
<section class="toolbar" aria-label="搜尋與篩選">
  <label class="search">
    <span class="sr-only">搜尋 SOP</span>
    <svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="m16 16 4.5 4.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
    <input id="q" type="search" placeholder="搜尋實驗、試劑或關鍵字，例如 EDTA、電泳" autocomplete="off">
  </label>
  <div class="filters" role="group" aria-label="分類">{chips}</div>
</section>
<section class="grid" id="cards" aria-live="polite">
{cards}
</section>
<p class="empty" id="empty" hidden>找不到符合的 SOP。換個關鍵字，或到「如何新增 SOP」看看怎麼加一頁。</p>
"""
    return layout(site, site["name"], body, 0, "home", site["tagline"])


# ---------- SOP 頁 ----------

def render_reagents(p):
    r = p["reagents"]
    sc = r["scale"]
    base_label = f'{fmt(sc["base"])} {sc["unit"]}'
    rows = []
    for it in r["items"]:
        amt, unit, mode = it["amount"], it["unit"], it["mode"]
        if mode == "to":
            per = f"補至 {fmt(amt)} {unit}"
        elif mode == "fixed":
            per = f"{fmt(amt)} {unit}／每{sc['unit']}"
        else:
            per = f"{fmt(amt)} {unit}"
        # 預設份數下的「本次用量」由 build 先算好，沒有 JS 也看得到
        factor = sc["default"] / sc["base"] * (1 + sc["excess"])
        if mode == "fixed":
            now = f"每{sc['unit']}另加 {fmt(amt)} {unit}"
        elif mode == "to":
            now = f"補至 {fmt(amt * sc['default'] / sc['base'])} {unit}"
        else:
            now = f"{fmt(amt * factor)} {unit}"
        note = f'<span class="note">{inline(it["note"])}</span>' if it["note"] else ""
        rows.append(
            f'<tr data-amount="{amt}" data-unit="{esc(unit)}" data-mode="{mode}">'
            f'<th scope="row">{inline(it["name"])}{note}</th>'
            f'<td data-label="原液">{esc(it["stock"]) or "—"}</td><td data-label="最終濃度">{esc(it["final"]) or "—"}</td>'
            f'<td class="num" data-label="配方">{esc(per)}</td><td class="num now" data-label="本次用量">{esc(now)}</td></tr>'
        )
    excess_note = (f'已含 {fmt(sc["excess"] * 100)}% 損耗（{esc(sc["label"])} × {fmt(1 + sc["excess"])}）。'
                   if sc["excess"] else "")
    total = ""
    if sc["show_total"]:
        total = '<tfoot><tr><th scope="row" colspan="4">Master mix 合計（不含「每份另加」的項目）</th><td class="num" id="mixTotal"></td></tr></tfoot>'
    return f"""<div class="scaler" data-base="{sc['base']}" data-excess="{sc['excess']}" data-unit="{esc(sc['unit'])}">
  <label for="scaleInput">{esc(sc['label'])}</label>
  <div class="stepper">
    <button type="button" data-step="-1" aria-label="減少">−</button>
    <input id="scaleInput" type="number" inputmode="decimal" value="{sc['default']}" min="{sc['min']}" max="{sc['max']}" step="{sc['step']}">
    <button type="button" data-step="1" aria-label="增加">＋</button>
  </div>
  <span class="unit">{esc(sc['unit'])}</span>
  <p class="hint">{excess_note}配方原本以 {esc(base_label)} 計算，改份數後「本次用量」會自動換算。</p>
</div>
<div class="table-wrap">
<table class="reagents">
  <thead><tr><th scope="col">試劑</th><th scope="col">原液</th><th scope="col">最終濃度</th><th scope="col" class="num">配方（{esc(base_label)}）</th><th scope="col" class="num">本次用量</th></tr></thead>
  <tbody>
  {"".join(rows)}
  </tbody>
  {total}
</table>
</div>"""


def render_protocol(site, p, cats, by_id):
    toc = [("purpose", "目的與原理"), ("safety", "安全注意"), ("equipment", "器材"), ("reagents", "試劑與用量"),
           ("steps", "步驟"), ("tip", "學長提醒"), ("trouble", "常見問題"), ("refs", "參考資料")]

    safety = "".join(
        f'<li class="callout callout-{s["level"]}">{SAFETY_ICON[s["level"]]}<div><strong>{schema.SAFETY_LEVELS[s["level"]]}</strong>{inline(s["text"])}</div></li>'
        for s in p["safety"]
    )
    equipment = "".join(f"<li>{inline(e)}</li>" for e in p["equipment"])
    steps = []
    for i, s in enumerate(p["steps"], 1):
        time = f'<span class="time">{esc(s["time"])}</span>' if s.get("time") else ""
        tip = f'<p class="step-tip">{inline(s["tip"])}</p>' if s.get("tip") else ""
        steps.append(
            f'<li class="step"><label><input type="checkbox" data-step-index="{i}"><span class="step-no">{i}</span>'
            f'<span class="step-body"><span class="step-text">{inline(s["text"])}</span>{time}{tip}</span></label></li>'
        )
    trouble = "".join(
        f'<tr><th scope="row">{inline(t["problem"])}</th><td>{inline(t["cause"])}</td><td>{inline(t["fix"])}</td></tr>'
        for t in p["troubleshooting"]
    )
    refs = "".join(
        f'<li>{inline(r["text"])}' + (f' <a href="{esc(r["url"])}" rel="noopener">連結</a>' if r["url"] else "") + "</li>"
        for r in p["references"]
    )
    related = ""
    if p["related"]:
        related = ('<section class="related" aria-labelledby="h-related"><h2 id="h-related">相關 SOP</h2><div class="grid">'
                   + "".join(render_card(by_id[r], cats, 1) for r in p["related"]) + "</div></section>")

    toc_html = "".join(f'<li><a href="#{k}">{v}</a></li>' for k, v in toc)
    src_url = f'{site["repo"]}/blob/{site["branch"]}/content/protocols/{p["id"]}.json'
    body = f"""<nav class="crumbs" aria-label="麵包屑"><a href="../index.html">全部 SOP</a><span aria-hidden="true">/</span>{esc(cats[p['category']]['name'])}</nav>
<header class="sop-head">
  <div class="card-top">{cat_chip(p['category'], cats)}</div>
  <h1>{esc(p['title'])}</h1>
  <p class="lead">{inline(p['summary'])}</p>
  <dl class="meta">
    <div><dt>難度</dt><dd>{level_dots(p['level'])} {schema.LEVELS[p['level']]}</dd></div>
    <div><dt>耗時</dt><dd>{esc(p['time'])}</dd></div>
    <div><dt>更新</dt><dd><time datetime="{esc(p['updated'])}">{esc(p['updated'])}</time></dd></div>
  </dl>
</header>
<div class="sop-layout">
<aside class="toc" aria-label="本頁目錄"><p>本頁目錄</p><ol>{toc_html}</ol></aside>
<article class="sop" data-sop="{esc(p['id'])}">
  <section id="purpose"><h2>目的與原理</h2><p><strong>目的</strong>　{inline(p['purpose'])}</p><p><strong>原理</strong>　{inline(p['principle'])}</p></section>
  <section id="safety"><h2>安全注意</h2><ul class="callouts">{safety}</ul></section>
  <section id="equipment"><h2>器材</h2><ul class="cols">{equipment}</ul></section>
  <section id="reagents"><h2>試劑與用量</h2>{render_reagents(p)}</section>
  <section id="steps"><h2>步驟</h2>
    <p class="hint">做完一步就勾一步，勾選狀態只存在你自己的瀏覽器。<button type="button" class="link-btn" id="resetSteps">全部取消勾選</button></p>
    <ol class="steps">{"".join(steps)}</ol>
  </section>
  <section id="tip"><h2>學長提醒</h2><blockquote class="senior"><p>{inline(p['senior_tip'])}</p><footer>— 阿哲學長</footer></blockquote></section>
  <section id="trouble"><h2>常見問題</h2><div class="table-wrap"><table class="trouble"><thead><tr><th scope="col">問題</th><th scope="col">可能原因</th><th scope="col">解決方法</th></tr></thead><tbody>{trouble}</tbody></table></div></section>
  <section id="refs"><h2>參考資料</h2><ul class="refs">{refs}</ul>
    <p class="edit">這一頁由 <a href="{esc(src_url)}"><code>content/protocols/{esc(p['id'])}.json</code></a> 產生。</p></section>
</article>
</div>
{related}
"""
    return layout(site, p["title"], body, 1, None, p["summary"])


# ---------- 如何新增 ----------

def table(rows, head):
    th = "".join(f'<th scope="col">{h}</th>' for h in head)
    tr = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-wrap"><table class="schema"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def render_contribute(site):
    fields = table([(f"`{n}`", t, "必填" if req else "選填", d) for n, t, req, d in schema.FIELDS],
                   ["欄位", "型別", "", "說明"])
    scale = table([(f"`{n}`", t, d) for n, t, d in schema.SCALE_FIELDS], ["scale 欄位", "型別", "說明"])
    items = table([(f"`{n}`", t, d) for n, t, d in schema.ITEM_FIELDS], ["items 欄位", "型別", "說明"])
    cats = "".join(f'<li>{cat_chip(c["id"], {c["id"]: c})} <code>{esc(c["id"])}</code>：{esc(c["desc"])}</li>'
                   for c in site["categories"])
    safety = "".join(f'<li class="callout callout-{k}">{SAFETY_ICON[k]}<div><strong>{v}</strong><code>{k}</code></div></li>'
                     for k, v in schema.SAFETY_LEVELS.items())
    units = "、".join(f"<code>{u}</code>" for u in schema.UNITS)
    body = f"""<header class="sop-head">
  <p class="eyebrow">給人和 AI 的共同規則</p>
  <h1>如何新增一個 SOP</h1>
  <p class="lead">每個實驗都是 <code>content/protocols/</code> 裡的一個 JSON 檔。網頁不用手寫，跑 <code>build.py</code> 就會產生。完整規則在 repo 根目錄的 <code>CLAUDE.md</code>。</p>
</header>
<article class="sop prose">
<section><h2>五個步驟</h2>
<ol class="flow">
  <li><strong>建立草稿</strong><span><code>python tools/new.py &lt;id&gt; "&lt;標題&gt;" &lt;分類&gt;</code></span></li>
  <li><strong>填內容</strong><span>把草稿裡所有 <code>TODO</code> 換成真的內容，數字要有參考資料</span></li>
  <li><strong>檢查</strong><span><code>python tools/check.py</code>，必須 0 FAIL</span></li>
  <li><strong>產生網頁</strong><span><code>python tools/build.py</code>，再跑一次 check 確認 <code>docs/</code> 是最新的</span></li>
  <li><strong>紀錄與上傳</strong><span>在 <code>CHANGELOG.md</code> 加一行，commit 後 push，GitHub Pages 自動更新</span></li>
</ol></section>
<section><h2>分類</h2><ul class="plain">{cats}</ul><p>要新增分類：在 <code>content/site.json</code> 加一筆，並在 <code>src/style.css</code> 加對應的 <code>--cat-&lt;id&gt;</code> 顏色（check.py 會檢查）。</p></section>
<section><h2>安全等級</h2><ul class="callouts compact">{safety}</ul><p><code>danger</code> 是會受傷的事（腐蝕、高溫、UV、高壓電）；<code>caution</code> 是會讓實驗失敗或造成汙染的事；<code>info</code> 是好習慣。</p></section>
<section><h2>欄位</h2>{fields}</section>
<section><h2>試劑表格式</h2><p>網頁上的用量換算公式：本次用量 = amount × 份數 ÷ base × (1 + excess)。<code>mode: "to"</code> 不乘損耗，<code>mode: "fixed"</code> 不換算。</p>{scale}{items}<p>可用單位：{units}</p></section>
<section><h2>寫作規則</h2>
<ul>
  <li>數字和單位之間空一格：<code>25 µL</code>、<code>95 °C</code>、<code>30 秒</code>。微升寫 <code>µL</code>，不要寫 uL 或 ul。</li>
  <li>每一步只做一件事，以動詞開頭（秤取、加入、放入⋯⋯）。注意事項放 <code>tip</code>，不要塞在步驟裡。</li>
  <li>配方數字（用量、溫度、時間）必須來自 <code>references</code> 列出的來源，不可以自己編。</li>
  <li>學長提醒用口語，講新手最常犯的錯，不要重複步驟。</li>
</ul></section>
</article>
"""
    return layout(site, "如何新增 SOP", body, 0, "contribute", "新增實驗 SOP 的步驟、欄位格式與寫作規則")


# ---------- 主程式 ----------

def build(out_dir):
    out = Path(out_dir)
    site = load_site()
    cats = {c["id"]: c for c in site["categories"]}
    protocols = load_protocols()
    by_id = {p["id"]: p for p in protocols}
    order = {c["id"]: i for i, c in enumerate(site["categories"])}
    protocols.sort(key=lambda p: (order.get(p["category"], 99), p["level"], p["id"]))

    if out.exists():
        shutil.rmtree(out)
    (out / "protocols").mkdir(parents=True)
    (out / "assets").mkdir()
    for f in SRC.iterdir():
        shutil.copyfile(f, out / "assets" / f.name)

    def write(rel, text):
        (out / rel).write_text(text, encoding="utf-8", newline="\n")

    write("index.html", render_index(site, protocols, cats))
    write("contribute.html", render_contribute(site))
    for p in protocols:
        write(f"protocols/{p['id']}.html", render_protocol(site, p, cats, by_id))
    write(".nojekyll", "")
    return len(protocols)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    target = sys.argv[1] if len(sys.argv) > 1 else ROOT / "docs"
    n = build(target)
    print(f"build 完成：{n} 個 SOP → {target}")
