"""new.py：建立一個新 SOP 的草稿。

用法：python tools/new.py <id> "<標題>" <分類>
例如：python tools/new.py miniprep "質體小量抽取（miniprep）" molecular

草稿裡的 TODO 全部填完之前，check.py 會一直 FAIL，這是故意的。
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import schema  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    pid, title, cat = sys.argv[1:]
    site = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
    cats = [c["id"] for c in site["categories"]]
    if not re.match(schema.ID_PATTERN, pid):
        sys.exit(f"id「{pid}」必須是英文小寫 kebab-case，例如 pcr-taq")
    if cat not in cats:
        sys.exit(f"分類必須是 {cats} 之一；要新分類請先改 content/site.json 與 src/style.css")
    path = ROOT / "content" / "protocols" / f"{pid}.json"
    if path.exists():
        sys.exit(f"{path.name} 已經存在")

    draft = {
        "id": pid,
        "title": title,
        "category": cat,
        "level": 1,
        "time": "TODO 例如：約 30 分鐘",
        "summary": "TODO 一兩句話，60 字內",
        "tags": ["TODO"],
        "purpose": "TODO 這個實驗做完會得到什麼",
        "principle": "TODO 寫給大一新生看得懂的原理",
        "safety": [{"level": "caution", "text": "TODO 至少一條安全提醒"}],
        "equipment": ["TODO"],
        "reagents": {
            "scale": {"label": "TODO 反應數／配製體積", "unit": "管", "base": 1, "default": 1,
                      "excess": 0, "min": 1, "max": 96, "step": 1, "show_total": False},
            "items": [{"name": "TODO 試劑名稱", "stock": "", "final": "", "amount": 1,
                       "unit": "µL", "mode": "add", "note": ""}],
        },
        "steps": [{"text": "TODO 以動詞開頭，一步一個動作", "time": "", "tip": ""}],
        "senior_tip": "TODO 阿哲學長的口語提醒",
        "troubleshooting": [
            {"problem": "TODO", "cause": "TODO", "fix": "TODO"},
            {"problem": "TODO", "cause": "TODO", "fix": "TODO"},
        ],
        "related": [],
        "references": [{"text": "TODO 配方數字的來源", "url": ""}],
        "updated": datetime.date.today().isoformat(),
    }
    path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"已建立 {path.relative_to(ROOT)}，把所有 TODO 填完後執行 python tools/check.py")


if __name__ == "__main__":
    main()
