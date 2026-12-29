/* MECHA [REBALANCED] Local Interactive Tools — zero network, zero storage, pure in-memory */
(function () {
  "use strict";

  function parseStrictInt(raw, minVal, maxVal) {
    var s = String(raw == null ? "" : raw).trim();
    if (!/^\d+$/.test(s)) return { ok: false, val: null };
    var n = Number(s);
    if (!Number.isSafeInteger(n) || n < minVal || n > maxVal) {
      return { ok: false, val: null };
    }
    return { ok: true, val: n };
  }

  function safeSelectByValue(sel, rawVal) {
    if (!sel || rawVal == null) return false;
    var target = String(rawVal).trim().toLowerCase();
    for (var i = 0; i < sel.options.length; i++) {
      if (String(sel.options[i].value).toLowerCase() === target) {
        sel.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function formatInt(n) {
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }

  /* 1. Copy-code buttons with dual-fallback (sync throw, async reject, execCommand boolean) */
  function selectElementText(el) {
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      if (sel) {
        sel.removeAllRanges();
        sel.addRange(range);
      }
    } catch (_err) {
      /* ignore selection errors */
    }
  }

  function legacyExecCopy(text) {
    var ta = null;
    try {
      ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      return document.execCommand("copy") === true;
    } catch (_err) {
      return false;
    } finally {
      if (ta && ta.parentNode) {
        ta.parentNode.removeChild(ta);
      }
    }
  }

  function initCopyButtons() {
    var btns = document.querySelectorAll("[data-copy-code]");
    btns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy-code") || "";
        var row = btn.closest("tr");
        var codeEl = row ? row.querySelector("code") : null;
        var done = function (ok) {
          if (ok) {
            btn.textContent = "Copied";
            window.setTimeout(function () {
              btn.textContent = "Copy";
            }, 1600);
          } else {
            if (codeEl) selectElementText(codeEl);
            btn.textContent = "Copy manually";
          }
        };
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          try {
            var p = navigator.clipboard.writeText(code);
            if (p && typeof p.then === "function") {
              p.then(
                function () { done(true); },
                function () { done(legacyExecCopy(code)); }
              );
              return;
            }
          } catch (_err) {
            done(legacyExecCopy(code));
            return;
          }
        }
        done(legacyExecCopy(code));
      });
    });
  }

  /* 2. VIP 299 R$ (+50% Cash & XP) Exact Integer Calculator on /mecha/codes/ */
  function initVipCalculator() {
    var box = document.getElementById("vip-calculator");
    if (!box) return;
    var roundsEl = document.getElementById("vip-rounds");
    var cashEl = document.getElementById("vip-cash");
    var xpEl = document.getElementById("vip-xp");
    var statusEl = document.getElementById("vip-status");
    var outDayCash = document.getElementById("vip-out-day-cash");
    var outWeekCash = document.getElementById("vip-out-week-cash");
    var outDayXp = document.getElementById("vip-out-day-xp");
    var outRobuxRatio = document.getElementById("vip-out-ratio");

    function update() {
      var r = parseStrictInt(roundsEl.value, 0, 200);
      var c = parseStrictInt(cashEl.value, 0, 100000);
      var x = parseStrictInt(xpEl.value, 0, 100000);
      if (!r.ok || !c.ok || !x.ok) {
        statusEl.textContent = "Enter whole numbers only (Rounds: 0-200, Cash/XP per round: 0-100,000).";
        outDayCash.textContent = "--";
        outWeekCash.textContent = "--";
        outDayXp.textContent = "--";
        outRobuxRatio.textContent = "--";
        return;
      }
      var baseDailyCash = BigInt(r.val) * BigInt(c.val);
      var bonusDailyCash = (baseDailyCash * 50n) / 100n;
      var bonusWeeklyCash = bonusDailyCash * 7n;
      var baseDailyXp = BigInt(r.val) * BigInt(x.val);
      var bonusDailyXp = (baseDailyXp * 50n) / 100n;
      var totalWeeklyRounds = r.val * 7;

      outDayCash.textContent = "+" + formatInt(bonusDailyCash.toString()) + " Cash";
      outWeekCash.textContent = "+" + formatInt(bonusWeeklyCash.toString()) + " Cash";
      outDayXp.textContent = "+" + formatInt(bonusDailyXp.toString()) + " XP";
      outRobuxRatio.textContent = totalWeeklyRounds > 0
        ? formatInt(totalWeeklyRounds) + " boosted rounds/wk"
        : "0 rounds/wk";
      statusEl.textContent =
        "Formula estimate (+50% integer floor per day x 7) across " + r.val + " round(s)/day (299 R$ one-time pass; official per-round odd-number rounding is unpublished).";
    }

    [roundsEl, cashEl, xpEl].forEach(function (el) {
      if (el) el.addEventListener("input", update);
    });
    update();
  }

  /* 3. Radio Tower Rescue Timer Calculator on /mecha/survival-guide/ */
  function initRadioCalculator() {
    var box = document.getElementById("radio-calculator");
    if (!box) return;
    var baseEl = document.getElementById("radio-base-sec");
    var fixedEl = document.getElementById("radio-fixed-count");
    var statusEl = document.getElementById("radio-status");
    var outSaved = document.getElementById("radio-out-saved");
    var outRemain = document.getElementById("radio-out-remain");
    var outTrigger = document.getElementById("radio-out-trigger");

    function update() {
      var b = parseStrictInt(baseEl.value, 0, 600);
      var f = parseStrictInt(fixedEl.value, 0, 3);
      if (!b.ok || !f.ok) {
        statusEl.textContent = "Enter a whole baseline timer between 0 and 600 seconds, and 0 to 3 fixed radios.";
        outSaved.textContent = "--";
        outRemain.textContent = "--";
        outTrigger.textContent = "--";
        return;
      }
      if (f.val === 3) {
        outSaved.textContent = "All 3 fixed";
        outRemain.textContent = "0s wait";
        outTrigger.textContent = "Instant Rescue Call";
        statusEl.textContent = "Official Rebalancing rule: fixing all 3 radios calls rescue helicopters immediately.";
      } else {
        var saved = f.val * 20;
        var remain = Math.max(0, b.val - saved);
        outSaved.textContent = "-" + saved + "s";
        outRemain.textContent = remain + "s";
        outTrigger.textContent = (3 - f.val) + " radio(s) left for instant call";
        statusEl.textContent = "Each repaired radio cuts 20 seconds off the rescue countdown unless a MECHA destroys it.";
      }
    }

    [baseEl, fixedEl].forEach(function (el) {
      if (el) {
        el.addEventListener("input", update);
        el.addEventListener("change", update);
      }
    });
    update();
  }

  /* 4. Filterable Database Tables + Safe Query Param + Anchor Auto-Unlock */
  function initFilterTable(cfg) {
    var table = document.getElementById(cfg.tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = document.getElementById(cfg.emptyRowId);
    var searchEl = document.getElementById(cfg.searchId);
    var filterEl = document.getElementById(cfg.filterId);
    var sortEl = cfg.sortId ? document.getElementById(cfg.sortId) : null;
    var resetEl = document.getElementById(cfg.resetId);
    var countEl = document.getElementById(cfg.countId);
    var activeSlug = "";

    function rowSearchText(tr) {
      return Array.prototype.slice.call(tr.cells).map(function (td) {
        return (td.textContent || "").trim();
      }).join(" ").toLowerCase();
    }

    function applySort() {
      if (!sortEl) return;
      var mode = sortEl.value;
      rows.sort(function (a, b) {
        if (mode === "rate-asc") return Number(a.dataset.rate) - Number(b.dataset.rate);
        if (mode === "rate-desc") return Number(b.dataset.rate) - Number(a.dataset.rate);
        if (mode === "total-asc") return Number(a.dataset.total) - Number(b.dataset.total);
        if (mode === "total-desc") return Number(b.dataset.total) - Number(a.dataset.total);
        if (mode === "day-desc") return Number(b.dataset.day) - Number(a.dataset.day);
        return Number(a.dataset.order) - Number(b.dataset.order);
      });
      rows.forEach(function (tr) { tbody.appendChild(tr); });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      applySort();
      var q = searchEl ? searchEl.value.trim().toLowerCase() : "";
      var fval = filterEl ? filterEl.value.toLowerCase() : "all";
      var shown = 0;

      rows.forEach(function (tr) {
        var cat = (tr.getAttribute(cfg.filterAttr) || "").toLowerCase();
        var slug = (tr.getAttribute("data-slug") || "").toLowerCase();
        var okSlug = !activeSlug || slug === activeSlug;
        var okCat = fval === "all" || cat === fval;
        var okSearch = !q || rowSearchText(tr).indexOf(q) !== -1;
        var vis = okSlug && okCat && okSearch;
        tr.hidden = !vis;
        if (vis) shown++;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " " + cfg.unitLabel;
      }
    }

    function unlockTargetById(targetId) {
      if (!targetId) return;
      var target = document.getElementById(targetId);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        activeSlug = "";
        if (searchEl) searchEl.value = "";
        if (filterEl) filterEl.value = "all";
        applyFilter();
      }
      target.scrollIntoView({ behavior: "smooth", block: "center" });
      target.classList.add("is-flash");
      window.setTimeout(function () {
        target.classList.remove("is-flash");
      }, 1800);
    }

    /* Read URL params safely without CSS attribute selector injection */
    try {
      var params = new URLSearchParams(window.location.search);
      var qFilter = params.get(cfg.paramName);
      if (qFilter && filterEl) safeSelectByValue(filterEl, qFilter);
      var qEntity = params.get("entity");
      if (qEntity) {
        var norm = qEntity.trim().toLowerCase();
        var exists = rows.some(function (tr) {
          return (tr.getAttribute("data-slug") || "").toLowerCase() === norm;
        });
        if (exists) activeSlug = norm;
      }
    } catch (_err) {
      /* ignore malformed URL params */
    }

    if (searchEl) {
      searchEl.addEventListener("input", function () {
        activeSlug = "";
        applyFilter();
      });
    }
    if (filterEl) {
      filterEl.addEventListener("change", applyFilter);
    }
    if (sortEl) {
      sortEl.addEventListener("change", applyFilter);
    }
    if (resetEl) {
      resetEl.addEventListener("click", function () {
        activeSlug = "";
        if (searchEl) searchEl.value = "";
        if (filterEl) filterEl.value = "all";
        if (sortEl) sortEl.selectedIndex = 0;
        applyFilter();
      });
    }

    /* Chip anchor click & hashchange unlock */
    document.querySelectorAll('a[href^="#"]').forEach(function (a) {
      a.addEventListener("click", function () {
        var h = (a.getAttribute("href") || "").slice(1);
        unlockTargetById(h);
      });
    });
    window.addEventListener("hashchange", function () {
      unlockTargetById((window.location.hash || "").slice(1));
    });

    applyFilter();
    if (window.location.hash) {
      unlockTargetById(window.location.hash.slice(1));
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initVipCalculator();
    initRadioCalculator();
    initFilterTable({
      tableId: "mechs-maps-table",
      emptyRowId: "mechs-maps-empty",
      searchId: "mm-search",
      filterId: "mm-cat",
      resetId: "mm-reset",
      countId: "mm-count",
      filterAttr: "data-cat",
      paramName: "cat",
      unitLabel: "entries"
    });
    initFilterTable({
      tableId: "badges-table",
      emptyRowId: "badges-empty",
      searchId: "badge-search",
      filterId: "badge-role",
      sortId: "badge-sort",
      resetId: "badge-reset",
      countId: "badge-count",
      filterAttr: "data-role",
      paramName: "role",
      unitLabel: "badges"
    });
  });
})();
