"""SOP 資料格式的唯一定義（single source of truth）。

build.py 用它產生「如何新增」頁的欄位表，check.py 用它驗證每個 SOP。
要改格式：先改這裡，再改 build.py 的呈現、CLAUDE.md 的說明，最後跑 check.py。
"""

# (欄位, 型別, 必填, 說明)
FIELDS = [
    ("id", "string", True, "英文小寫 kebab-case，必須和檔名相同，例如 pcr-taq"),
    ("title", "string", True, "頁面標題：中文名稱，必要時加英文或規格，例如「洋菜膠電泳（1% agarose gel）」"),
    ("category", "string", True, "分類 id，必須是 content/site.json 的 categories 之一"),
    ("level", "int 1–3", True, "難度：1 入門、2 需要練習、3 需要學長姐陪同"),
    ("time", "string", True, "總耗時，例如「約 30 分鐘」「約 2 小時＋隔夜培養」"),
    ("summary", "string", True, "卡片上的一兩句話摘要（60 字內）"),
    ("tags", "string[]", True, "搜尋用關鍵字，1–8 個"),
    ("purpose", "string", True, "目的：這個實驗做完會得到什麼"),
    ("principle", "string", True, "原理：寫給大一新生看得懂的解釋"),
    ("safety", "object[]", True, "安全提醒 {level, text}，至少 1 條；level 為 info / caution / danger"),
    ("equipment", "string[]", True, "器材清單"),
    ("reagents", "object", True, "試劑表 {scale, items}，見下方試劑表格式"),
    ("steps", "object[]", True, "步驟 {text, time, tip}，一步一個動作，以動詞開頭"),
    ("senior_tip", "string", True, "阿哲學長提醒：口語、一到三句、講最常見的失誤"),
    ("troubleshooting", "object[]", True, "常見問題 {problem, cause, fix}，至少 2 條"),
    ("related", "string[]", True, "相關 SOP 的 id（可為空陣列），必須存在且不能是自己"),
    ("references", "object[]", True, "來源 {text, url}，至少 1 條；url 可為空字串"),
    ("updated", "YYYY-MM-DD", True, "最後更新日期"),
]

SCALE_FIELDS = [
    ("label", "string", "換算輸入框的名稱，例如「反應數」「配製體積」"),
    ("unit", "string", "份數單位，例如「管」「mL」"),
    ("base", "number", "items 裡 amount 對應的份數，例如 1 管、1000 mL"),
    ("default", "number", "頁面打開時預設的份數"),
    ("excess", "number", "損耗比例，0.1 代表多配 10%；不需要就填 0"),
    ("min", "number", "輸入下限"),
    ("max", "number", "輸入上限"),
    ("step", "number", "輸入間距"),
    ("show_total", "bool", "是否顯示 master mix 合計（只加總 mode=add 且單位相同的項目）"),
]

ITEM_FIELDS = [
    ("name", "string", "試劑名稱，可附分子量，例如「Tris base（MW 121.14）」"),
    ("stock", "string", "原液濃度，固體寫「固體」，沒有就空字串"),
    ("final", "string", "最終濃度，沒有就空字串"),
    ("amount", "number", "base 份數時的用量（只寫數字）"),
    ("unit", "string", "用量單位，必須是 UNITS 之一"),
    ("mode", "string", "add 依份數換算／to 補至（換算後的總體積）／fixed 每份另加、不換算"),
    ("note", "string", "備註，沒有就空字串"),
]

SAFETY_LEVELS = {"info": "提醒", "caution": "注意", "danger": "危險"}
LEVELS = {1: "入門", 2: "需要練習", 3: "需要學長姐陪同"}
ITEM_MODES = {"add": "依份數換算", "to": "補至總體積", "fixed": "每份另加"}
UNITS = ["µL", "mL", "L", "ng", "µg", "mg", "g", "kg", "U", "盤", "片", "顆"]

ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"
