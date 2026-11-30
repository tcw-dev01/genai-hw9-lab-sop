"""check.py：檢查所有 SOP 是否符合 CLAUDE.md 的規則，以及 docs/ 是否是最新的 build 結果。

用法：python tools/check.py
結束碼：有任何 FAIL 時為 1。WARN 不會讓檢查失敗，但要在回報時說明。
"""
import filecmp
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import schema  # noqa: E402

ROOT = build.ROOT
fails, warns = [], []


def fail(where, msg):
    fails.append(f"{where}: {msg}")


def warn(where, msg):
    warns.append(f"{where}: {msg}")


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        for x in obj:
            yield from all_strings(x)
    elif isinstance(obj, dict):
        for x in obj.values():
            yield from all_strings(x)


# 書寫規則（對應 CLAUDE.md「寫作規則」）
BAD_UNITS = re.compile(r"\d\s*(uL|ul|UL|uM|ug)\b|\b(uL|ul)\b")
NO_SPACE = re.compile(r"\d(µL|mL|°C|mM|µM|kb|rpm)")
BAD_DEGREE = re.compile(r"℃|度C|° C")


def check_protocol(path, d, ids, cats):
    w = path.name
    required = [f[0] for f in schema.FIELDS if f[2]]
    for k in required:
        if k not in d:
            fail(w, f"缺少必填欄位 {k}")
    extra = set(d) - {f[0] for f in schema.FIELDS}
    if extra:
        fail(w, f"有格式外的欄位 {sorted(extra)}（要新增欄位請先改 tools/schema.py）")
    if any(k not in d for k in required):
        return

    if not re.match(schema.ID_PATTERN, d["id"]):
        fail(w, f"id「{d['id']}」不是 kebab-case")
    if path.stem != d["id"]:
        fail(w, f"檔名必須是 {d['id']}.json")
    for k in ["title", "time", "summary", "purpose", "principle", "senior_tip"]:
        if not is_str(d[k]):
            fail(w, f"{k} 必須是非空字串")
    if is_str(d["summary"]) and len(d["summary"]) > 60:
        warn(w, f"summary 有 {len(d['summary'])} 字，建議 60 字內")
    if d["category"] not in cats:
        fail(w, f"category「{d['category']}」不在 site.json 的分類中")
    if d["level"] not in schema.LEVELS:
        fail(w, "level 必須是 1、2 或 3")
    if not (isinstance(d["tags"], list) and 1 <= len(d["tags"]) <= 8 and all(is_str(t) for t in d["tags"])):
        fail(w, "tags 必須是 1–8 個字串")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(d["updated"])):
        fail(w, "updated 必須是 YYYY-MM-DD")

    # 安全
    if not d["safety"]:
        fail(w, "safety 至少要有 1 條")
    for i, s in enumerate(d["safety"], 1):
        if s.get("level") not in schema.SAFETY_LEVELS:
            fail(w, f"safety[{i}] level 必須是 {list(schema.SAFETY_LEVELS)}")
        if not is_str(s.get("text")):
            fail(w, f"safety[{i}] 缺少 text")

    if not (d["equipment"] and all(is_str(e) for e in d["equipment"])):
        fail(w, "equipment 至少要有 1 項")

    # 試劑表
    r = d["reagents"]
    sc = r.get("scale", {})
    for k, t, _ in schema.SCALE_FIELDS:
        if k not in sc:
            fail(w, f"reagents.scale 缺少 {k}")
    if all(k in sc for k, _, _ in schema.SCALE_FIELDS):
        if not all(is_num(sc[k]) for k in ["base", "default", "excess", "min", "max", "step"]):
            fail(w, "reagents.scale 的數值欄位必須是數字")
        elif not (sc["min"] <= sc["default"] <= sc["max"] and sc["base"] > 0 and 0 <= sc["excess"] < 1):
            fail(w, "reagents.scale 需要 min ≤ default ≤ max、base > 0、0 ≤ excess < 1")
        if not isinstance(sc["show_total"], bool):
            fail(w, "reagents.scale.show_total 必須是 true/false")
    items = r.get("items", [])
    if not items:
        fail(w, "reagents.items 至少要有 1 項")
    for i, it in enumerate(items, 1):
        where = f"reagents.items[{i}]"
        for k, _, _ in schema.ITEM_FIELDS:
            if k not in it:
                fail(w, f"{where} 缺少 {k}")
        if not is_str(it.get("name")):
            fail(w, f"{where} 缺少 name")
        if not is_num(it.get("amount")) or it.get("amount", 0) <= 0:
            fail(w, f"{where} amount 必須是正數")
        if it.get("unit") not in schema.UNITS:
            fail(w, f"{where} unit「{it.get('unit')}」不在可用單位 {schema.UNITS}")
        if it.get("mode") not in schema.ITEM_MODES:
            fail(w, f"{where} mode 必須是 {list(schema.ITEM_MODES)}")
    if sc.get("show_total"):
        units = {it.get("unit") for it in items if it.get("mode") == "add"}
        if len(units) != 1:
            fail(w, f"show_total 為 true，但 mode=add 的項目單位不只一種：{sorted(map(str, units))}")

    # 步驟
    if not d["steps"]:
        fail(w, "steps 至少要有 1 步")
    for i, s in enumerate(d["steps"], 1):
        if not is_str(s.get("text")):
            fail(w, f"steps[{i}] 缺少 text")
        for k in ["time", "tip"]:
            if k not in s:
                fail(w, f"steps[{i}] 缺少 {k}（沒有就填空字串）")
        if is_str(s.get("text")) and len(s["text"]) > 90:
            warn(w, f"steps[{i}] 有 {len(s['text'])} 字，可能塞了不只一個動作")

    if len(d["troubleshooting"]) < 2:
        fail(w, "troubleshooting 至少要 2 條")
    for i, t in enumerate(d["troubleshooting"], 1):
        if not all(is_str(t.get(k)) for k in ["problem", "cause", "fix"]):
            fail(w, f"troubleshooting[{i}] 需要 problem、cause、fix")

    for rel in d["related"]:
        if rel == d["id"]:
            fail(w, "related 不能連到自己")
        elif rel not in ids:
            fail(w, f"related「{rel}」不存在")

    if not d["references"]:
        fail(w, "references 至少要 1 條")
    for i, ref in enumerate(d["references"], 1):
        if not is_str(ref.get("text")):
            fail(w, f"references[{i}] 缺少 text")
        url = ref.get("url", None)
        if url is None or (url and not url.startswith("https://")):
            fail(w, f"references[{i}] url 必須是 https:// 開頭或空字串")

    # 書寫規則：掃過所有文字
    for s in all_strings(d):
        if "TODO" in s:
            fail(w, f"還有沒填完的 TODO：「{s[:30]}」")
        if BAD_UNITS.search(s):
            fail(w, f"微升／微克要寫 µL／µg：「{s[:40]}」")
        if BAD_DEGREE.search(s):
            fail(w, f"溫度要寫 °C：「{s[:40]}」")
        if NO_SPACE.search(s):
            warn(w, f"數字和單位之間要空一格：「{s[:40]}」")


def check_style(cats):
    css = (ROOT / "src" / "style.css").read_text(encoding="utf-8")
    for c in cats:
        if f"--cat-{c}:" not in css:
            fail("src/style.css", f"缺少分類顏色 --cat-{c}")
        if f".cat-{c} " not in css and f".cat-{c}," not in css:
            fail("src/style.css", f"缺少 .cat-{c} 樣式")


def check_docs_fresh():
    docs = ROOT / "docs"
    if not docs.exists():
        fail("docs/", "還沒 build，請執行 python tools/build.py")
        return
    with tempfile.TemporaryDirectory() as tmp:
        build.build(Path(tmp) / "out")
        cmp = filecmp.dircmp(Path(tmp) / "out", docs)

        def walk(c, prefix=""):
            for f in c.left_only:
                fail("docs/", f"缺少 {prefix}{f}（content 有改但沒重新 build）")
            for f in c.right_only:
                fail("docs/", f"多出 {prefix}{f}（docs/ 只能由 build.py 產生）")
            _, mismatch, errors = filecmp.cmpfiles(c.left, c.right, c.common_files, shallow=False)
            for f in mismatch + errors:
                fail("docs/", f"{prefix}{f} 不是最新的 build 結果（請重新 build，不要手改 docs/）")
            for name, sub in c.subdirs.items():
                walk(sub, f"{prefix}{name}/")
        walk(cmp)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    site = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8-sig"))
    cats = [c["id"] for c in site["categories"]]
    paths = sorted((ROOT / "content" / "protocols").glob("*.json"))
    data = {}
    for p in paths:
        try:
            data[p] = json.loads(p.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            fail(p.name, f"JSON 格式錯誤：{e}")
    ids = {d.get("id") for d in data.values()}
    if len(ids) != len(data):
        fail("content/protocols", "有重複的 id")
    for p, d in data.items():
        check_protocol(p, d, ids, cats)
    # related 必須雙向
    by_id = {d.get("id"): d for d in data.values()}
    for d in data.values():
        for rel in d.get("related", []):
            if rel in by_id and d.get("id") not in by_id[rel].get("related", []):
                fail(f"{rel}.json", f"related 要雙向：{d.get('id')} 連到這頁，這頁也要連回 {d.get('id')}")
    check_style(cats)
    if not fails:  # 內容有錯時先不比對 docs，避免 build 本身失敗
        check_docs_fresh()

    print(f"== check：{len(data)} 個 SOP，{len(fails)} FAIL，{len(warns)} WARN ==")
    for f in fails:
        print("  FAIL", f)
    for x in warns:
        print("  WARN", x)
    if not fails:
        print("  PASS 格式、書寫規則、分類顏色、docs/ 皆符合規則")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
