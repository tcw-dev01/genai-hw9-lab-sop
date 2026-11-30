// 阿哲學長的實驗室手冊 — 全站互動（不依賴任何外部套件）
// 1. 首頁：搜尋與分類篩選  2. SOP 頁：試劑用量換算、步驟勾選、目錄高亮
(function () {
  "use strict";

  // 數字顯示規則：和 tools/build.py 的 fmt() 必須一致
  function fmt(v) {
    if (v === 0) return "0";
    var a = Math.abs(v);
    var d = a >= 100 ? 1 : a >= 1 ? 3 : 4;
    return String(parseFloat(v.toFixed(d)));
  }

  function store(key, value) {
    try {
      if (value === undefined) return JSON.parse(localStorage.getItem(key) || "null");
      localStorage.setItem(key, JSON.stringify(value));
    } catch (e) { return null; }
  }

  // ---------- 首頁 ----------
  var q = document.getElementById("q");
  var cards = document.querySelectorAll("#cards .card");
  if (q && cards.length) {
    var filters = document.querySelectorAll(".filter");
    var current = "all";
    var empty = document.getElementById("empty");
    var apply = function () {
      var words = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      var shown = 0;
      cards.forEach(function (c) {
        var okCat = current === "all" || c.dataset.category === current;
        var text = c.dataset.search;
        var okText = words.every(function (w) { return text.indexOf(w) !== -1; });
        c.hidden = !(okCat && okText);
        if (!c.hidden) shown++;
      });
      empty.hidden = shown !== 0;
    };
    filters.forEach(function (b) {
      b.addEventListener("click", function () {
        current = b.dataset.filter;
        filters.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        apply();
      });
    });
    q.addEventListener("input", apply);
  }

  // ---------- SOP 頁：試劑換算 ----------
  var scaler = document.querySelector(".scaler");
  if (scaler) {
    var input = document.getElementById("scaleInput");
    var base = parseFloat(scaler.dataset.base);
    var excess = parseFloat(scaler.dataset.excess);
    var perUnit = scaler.dataset.unit;
    var rows = document.querySelectorAll(".reagents tbody tr");
    var total = document.getElementById("mixTotal");
    var recalc = function () {
      var n = parseFloat(input.value);
      var valid = isFinite(n) && n > 0;
      input.setAttribute("aria-invalid", String(!valid));
      if (!valid) return;
      var sums = {};
      rows.forEach(function (r) {
        var amt = parseFloat(r.dataset.amount), unit = r.dataset.unit, mode = r.dataset.mode;
        var cell = r.querySelector(".now"), text;
        if (mode === "fixed") {
          text = "每" + perUnit + "另加 " + fmt(amt) + " " + unit;
        } else if (mode === "to") {
          text = "補至 " + fmt(amt * n / base) + " " + unit;
        } else {
          var v = amt * n / base * (1 + excess);
          sums[unit] = (sums[unit] || 0) + v;
          text = fmt(v) + " " + unit;
        }
        cell.textContent = text;
      });
      if (total) {
        var units = Object.keys(sums);
        total.textContent = units.length === 1 ? fmt(sums[units[0]]) + " " + units[0] : "—";
      }
    };
    scaler.querySelectorAll("[data-step]").forEach(function (b) {
      b.addEventListener("click", function () {
        var step = parseFloat(input.step) || 1;
        var v = (parseFloat(input.value) || 0) + step * parseFloat(b.dataset.step);
        v = Math.min(parseFloat(input.max), Math.max(parseFloat(input.min), v));
        input.value = String(parseFloat(v.toFixed(6)));
        recalc();
      });
    });
    input.addEventListener("input", recalc);
    recalc();
  }

  // ---------- SOP 頁：步驟勾選（只存在自己的瀏覽器）----------
  var sop = document.querySelector("[data-sop]");
  if (sop) {
    var key = "sop-steps:" + sop.dataset.sop;
    var boxes = sop.querySelectorAll(".steps input[type=checkbox]");
    var saved = store(key) || [];
    boxes.forEach(function (b) {
      b.checked = saved.indexOf(b.dataset.stepIndex) !== -1;
      b.addEventListener("change", function () {
        var on = [];
        boxes.forEach(function (x) { if (x.checked) on.push(x.dataset.stepIndex); });
        store(key, on);
      });
    });
    var reset = document.getElementById("resetSteps");
    if (reset) reset.addEventListener("click", function () {
      boxes.forEach(function (b) { b.checked = false; });
      store(key, []);
    });

    // 目錄高亮
    var links = document.querySelectorAll(".toc a");
    if (links.length && "IntersectionObserver" in window) {
      var map = {};
      links.forEach(function (a) { map[a.getAttribute("href").slice(1)] = a; });
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            links.forEach(function (a) { a.classList.remove("active"); });
            if (map[e.target.id]) map[e.target.id].classList.add("active");
          }
        });
      }, { rootMargin: "-80px 0px -70% 0px" });
      sop.querySelectorAll("section[id]").forEach(function (s) { io.observe(s); });
    }
  }
})();
