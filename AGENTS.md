# AGENTS.md

本專案的完整規則寫在 [`CLAUDE.md`](CLAUDE.md)，所有 AI agent（Codex、Claude Code、Gemini 等）都照那份文件做。

最短版本：
1. SOP 內容只改 `content/protocols/<id>.json`；`docs/` 是 build 產物，不要手改。
2. 新增 SOP：`python tools/new.py <id> "<標題>" <分類>` → 填完所有 TODO → `python tools/check.py` → `python tools/build.py` → `python tools/check.py` → `python tools/render_check.py`。
3. 配方數字一定要有 `references` 來源；不確定就問使用者，不要編。
4. 改完在 `CHANGELOG.md` 加一行；使用者同意後才 push。
