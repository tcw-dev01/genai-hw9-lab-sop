"""render_check.py：用瀏覽器實際打開 docs/ 的每一頁，檢查畫面與互動（check.py 只看得到文字）。

用法：python tools/render_check.py [截圖資料夾]
需要：pip install playwright，並使用本機的 Microsoft Edge（channel="msedge"）。
檢查項目：
  1. 每頁沒有 JS 錯誤、手機寬度沒有水平捲動
  2. 首頁搜尋「EDTA」只留下相關卡片；分類篩選正常
  3. PCR 頁把反應數改成 12：buffer 應為 33 µL、master mix 合計 316.8 µL
  4. 步驟勾選重新整理後仍保留
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if out:
    out.mkdir(parents=True, exist_ok=True)

pages = ["index.html", "contribute.html"] + [f"protocols/{p.name}" for p in sorted((DOCS / "protocols").glob("*.html"))]
errors = []

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge")
    for name, vp, scheme in [("desk", {"width": 1366, "height": 860}, "light"),
                             ("dark", {"width": 1366, "height": 860}, "dark"),
                             ("phone", {"width": 390, "height": 844}, "light")]:
        ctx = b.new_context(viewport=vp, color_scheme=scheme)
        for rel in pages:
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, rel=rel: errors.append(f"{name} {rel}: JS 錯誤 {e}"))
            pg.on("console", lambda m, rel=rel: errors.append(f"{name} {rel}: {m.text}") if m.type == "error" else None)
            pg.goto((DOCS / rel).as_uri())
            pg.wait_for_timeout(150)
            if pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"):
                errors.append(f"{name} {rel}: 頁面水平捲動")
            # 文字被擠成直排（例如 grid 把文字放進很窄的欄）：寬度很窄但高度很高的文字元素
            squeezed = pg.evaluate("""[...document.querySelectorAll('main *')].filter(el => {
                if (el.closest('svg')) return false;
                const hasText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
                if (!hasText) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.width < 48 && r.height > 70;
            }).map(el => el.tagName + ':' + el.textContent.trim().slice(0, 12))""")
            for s in squeezed:
                errors.append(f"{name} {rel}: 文字被擠成直排 {s}")
            if out:
                pg.screenshot(path=str(out / f"{name}_{rel.replace('/', '_')}.png"), full_page=True)
            pg.close()
        ctx.close()

    # 互動檢查
    ctx = b.new_context(viewport={"width": 1366, "height": 860})
    pg = ctx.new_page()
    pg.goto((DOCS / "index.html").as_uri())
    total = pg.locator("#cards .card").count()
    pg.fill("#q", "EDTA")
    vis = pg.locator("#cards .card:not([hidden])")
    texts = [t.lower() for t in vis.all_inner_texts()]
    if not (0 < vis.count() < total):
        errors.append(f"搜尋 EDTA 後顯示 {vis.count()}／{total} 張卡片")
    pg.fill("#q", "")
    pg.click('.filter[data-filter="micro"]')
    if pg.locator('#cards .card:not([hidden])').count() != pg.locator('#cards .card[data-category="micro"]').count():
        errors.append("分類篩選「微生物」結果不正確")
    pg.fill("#q", "完全不存在的關鍵字")
    if pg.locator("#empty").is_hidden():
        errors.append("沒有結果時沒有顯示提示")

    pg.goto((DOCS / "protocols" / "pcr-taq.html").as_uri())
    pg.fill("#scaleInput", "12")
    buf = pg.locator(".reagents tbody tr").nth(0).locator(".now").inner_text()
    tot = pg.locator("#mixTotal").inner_text()
    if buf != "33 µL" or tot != "316.8 µL":
        errors.append(f"PCR 12 管換算錯誤：buffer={buf}，合計={tot}（應為 33 µL／316.8 µL）")
    pg.click('[data-step="1"]')
    if pg.input_value("#scaleInput") != "13":
        errors.append("＋按鈕沒有作用")
    pg.locator('.steps input[data-step-index="2"]').check()
    pg.reload()
    if not pg.locator('.steps input[data-step-index="2"]').is_checked():
        errors.append("步驟勾選重新整理後沒有保留")
    ctx.close()
    b.close()

sys.stdout.reconfigure(encoding="utf-8")
print(f"== render_check：{len(pages)} 頁 × 3 種畫面，{len(errors)} 個問題 ==")
for e in errors:
    print("  FAIL", e)
if not errors:
    print("  PASS 無 JS 錯誤、無水平捲動；搜尋、篩選、用量換算、步驟勾選皆正常")
sys.exit(1 if errors else 0)
