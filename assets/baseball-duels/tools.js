/* Baseball Duels local interactive tools — zero network calls, zero browser storage.
 * Provides:
 * 1. Safe one-click code copy with strict clipboard + execCommand fallback.
 * 2. Ability Spin & Pity Budget Calculator (250 Tickets/Basic Spin, 1 Lucky Spin = 5 Pity, 250/500/1000 pity bars).
 * 3. Tickets vs. Release Cases Value Planner.
 * 4. Accessible table filters with URL query pre-selection (?cat=, ?cur=, ?role=, ?q=, ?item=), zero CSS-selector injection.
 */
(function () {
  "use strict";

  function safeSelectOption(selectEl, targetVal) {
    if (!selectEl || targetVal == null || targetVal === "") return false;
    var norm = String(targetVal).toLowerCase();
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value.toLowerCase() === norm) {
        selectEl.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function selectCodeText(btn) {
    var row = btn.closest("tr");
    if (!row) return;
    var pill = row.querySelector(".code-pill");
    if (!pill || !window.getSelection || !document.createRange) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(pill);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_e) {}
  }

  function setBtnFeedback(btn, label, cls) {
    var orig = btn.getAttribute("data-orig-label") || "Copy";
    btn.setAttribute("data-orig-label", orig);
    btn.textContent = label;
    btn.classList.remove("is-copied", "is-manual");
    if (cls) btn.classList.add(cls);
    window.setTimeout(function () {
      btn.textContent = orig;
      btn.classList.remove("is-copied", "is-manual");
    }, 2000);
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand("copy") === true;
    } catch (_e) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function initCopyButtons() {
    var btns = document.querySelectorAll(".copy-btn[data-code]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        var btn = this;
        var code = btn.getAttribute("data-code") || "";
        if (!code) return;
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          try {
            var p = navigator.clipboard.writeText(code);
            if (p && typeof p.then === "function") {
              p.then(
                function () {
                  setBtnFeedback(btn, "Copied", "is-copied");
                },
                function () {
                  if (fallbackCopy(code)) {
                    setBtnFeedback(btn, "Copied", "is-copied");
                  } else {
                    selectCodeText(btn);
                    setBtnFeedback(btn, "Copy manually", "is-manual");
                  }
                }
              );
              return;
            }
          } catch (_err) {
            // Fall through to execCommand fallback
          }
        }
        if (fallbackCopy(code)) {
          setBtnFeedback(btn, "Copied", "is-copied");
        } else {
          selectCodeText(btn);
          setBtnFeedback(btn, "Copy manually", "is-manual");
        }
      });
    }
  }

  function fmtInt(n) {
    return Math.max(0, Math.floor(Number(n) || 0)).toLocaleString("en-US");
  }

  function initPityCalculator() {
    var root = document.getElementById("pity-calculator-app");
    if (!root) return;
    var inpTickets = document.getElementById("calc-tickets");
    var inpLucky = document.getElementById("calc-lucky");
    var inpPity = document.getElementById("calc-pity");
    var chkLuck = document.getElementById("calc-2x-luck");

    var outTotalPity = document.getElementById("out-total-pity");
    var outBasicSpins = document.getElementById("out-basic-spins");
    var outLeg = document.getElementById("out-leg-rem");
    var outGod = document.getElementById("out-god-rem");
    var outLim = document.getElementById("out-lim-rem");
    var outAdvice = document.getElementById("out-pity-advice");

    function update() {
      var tickets = Math.max(0, parseInt(inpTickets.value, 10) || 0);
      var lucky = Math.max(0, parseInt(inpLucky.value, 10) || 0);
      var curPity = Math.max(0, parseInt(inpPity.value, 10) || 0);
      var twoX = !!(chkLuck && chkLuck.checked);

      var basicSpins = Math.floor(tickets / 250);
      var gainedPity = basicSpins + lucky * 5;
      var totalPity = curPity + gainedPity;

      var legRem = Math.max(0, 250 - totalPity);
      var godRem = Math.max(0, 500 - totalPity);
      var limRem = Math.max(0, 1000 - totalPity);

      outBasicSpins.textContent = fmtInt(basicSpins) + " Basic + " + fmtInt(lucky) + " Lucky";
      outTotalPity.textContent = fmtInt(totalPity) + " Pity (+" + fmtInt(gainedPity) + ")";

      outLeg.textContent =
        legRem === 0
          ? "Reached (0 Pity left)"
          : fmtInt(legRem) + " Pity (" + fmtInt(Math.ceil(legRem / 5)) + " Lucky or " + fmtInt(legRem * 250) + " Tickets)";
      outGod.textContent =
        godRem === 0
          ? "Reached (0 Pity left)"
          : fmtInt(godRem) + " Pity (" + fmtInt(Math.ceil(godRem / 5)) + " Lucky or " + fmtInt(godRem * 250) + " Tickets)";
      outLim.textContent =
        limRem === 0
          ? "Reached 50% Limited Pity"
          : fmtInt(limRem) + " Pity (" + fmtInt(Math.ceil(limRem / 5)) + " Lucky or " + fmtInt(limRem * 250) + " Tickets)";

      if (twoX) {
        outAdvice.textContent =
          "2x Luck scenario selected: if a 2x Luck banner is currently live on your server, prioritize spending your " +
          fmtInt(lucky) +
          " Lucky Spins during that window while still earning +5 Pity per Lucky Spin (exact Lucky Odds multipliers are not published in-game).";
      } else {
        outAdvice.textContent =
          "Standard scenario: use Basic Spins (250 Tickets, +1 Pity) for an early Rare roll (Twin Mirage or Boomerang), and consider saving Lucky Spins (+5 Pity each) if a 2x Luck event is active on your server.";
      }
    }

    [inpTickets, inpLucky, inpPity, chkLuck].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", update);
      el.addEventListener("change", update);
    });
    update();
  }

  function initShopBudgetPlanner() {
    var root = document.getElementById("shop-budget-app");
    if (!root) return;
    var inpTickets = document.getElementById("shop-tickets");
    var inpGems = document.getElementById("shop-gems");
    var inpCanes = document.getElementById("shop-canes");

    var outSpins = document.getElementById("shop-out-spins");
    var outCases = document.getElementById("shop-out-cases");
    var outGemsPlan = document.getElementById("shop-out-gems");
    var outCanesPlan = document.getElementById("shop-out-canes");

    function update() {
      var tickets = Math.max(0, parseInt(inpTickets.value, 10) || 0);
      var gems = Math.max(0, parseInt(inpGems.value, 10) || 0);
      var canes = Math.max(0, parseInt(inpCanes.value, 10) || 0);

      var basicCount = Math.floor(tickets / 250);
      var releaseCount = Math.floor(tickets / 500);
      var xmasCount = Math.floor(canes / 100);

      outSpins.textContent = fmtInt(basicCount) + " Basic Spins (+" + fmtInt(basicCount) + " Pity)";
      outCases.textContent = fmtInt(releaseCount) + " Release Cases (cosmetic skins only)";

      if (gems < 24) {
        outGemsPlan.textContent = "Need " + fmtInt(24 - gems) + " more Gems to unlock the 2nd Ability Slot (24 Gems).";
      } else if (gems < 500) {
        outGemsPlan.textContent =
          "Can unlock 2nd Ability Slot (24 Gems) now with " +
          fmtInt(gems - 24) +
          " Gems left; need " +
          fmtInt(524 - gems) +
          " more Gems to buy both the 2nd Slot and the 500-Gem Beginner Starter Pack.";
      } else if (gems < 524) {
        outGemsPlan.textContent =
          "Can buy EITHER the Beginner Starter Pack (500 Gems, " +
          fmtInt(gems - 500) +
          " Gems left) OR the 2nd Ability Slot (24 Gems) now; need " +
          fmtInt(524 - gems) +
          " more Gems to buy both (524 Gems total).";
      } else {
        outGemsPlan.textContent =
          "Can afford both 2nd Ability Slot (24 Gems) + Beginner Starter Pack (500 Gems) for 524 Gems total, with " +
          fmtInt(gems - 524) +
          " Gems remaining.";
      }

      outCanesPlan.textContent =
        xmasCount > 0
          ? fmtInt(xmasCount) + " Christmas Cases (100 Candy Canes each; " + fmtInt(canes % 100) + " Candy Canes left)"
          : "Need " + fmtInt(100 - canes) + " more Candy Canes for 1 Christmas Case.";
    }

    [inpTickets, inpGems, inpCanes].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", update);
      el.addEventListener("change", update);
    });
    update();
  }

  function initFilterTable(cfg) {
    var table = document.getElementById(cfg.tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var qInput = document.getElementById(cfg.searchId);
    var sel1 = cfg.sel1Id ? document.getElementById(cfg.sel1Id) : null;
    var sel2 = cfg.sel2Id ? document.getElementById(cfg.sel2Id) : null;
    var sortSel = cfg.sortId ? document.getElementById(cfg.sortId) : null;
    var resetBtn = document.getElementById(cfg.resetId);
    var countEl = document.getElementById(cfg.countId);
    var emptyRow = document.getElementById(cfg.emptyRowId);

    var pinnedSlug = "";

    // URL query pre-selection (safe option iteration, zero CSS selector interpolation)
    var params = new URLSearchParams(window.location.search);
    if (sel1 && cfg.param1 && params.has(cfg.param1)) {
      safeSelectOption(sel1, params.get(cfg.param1));
    }
    if (sel2 && cfg.param2 && params.has(cfg.param2)) {
      safeSelectOption(sel2, params.get(cfg.param2));
    }
    if (sortSel && params.has("sort")) {
      safeSelectOption(sortSel, params.get("sort"));
    }
    if (params.has("item")) {
      var rawSlug = (params.get("item") || "").toLowerCase().trim();
      for (var k = 0; k < rows.length; k++) {
        if ((rows[k].getAttribute("data-slug") || "").toLowerCase() === rawSlug) {
          pinnedSlug = rawSlug;
          break;
        }
      }
    }
    if (qInput && params.has("q") && !pinnedSlug) {
      qInput.value = params.get("q") || "";
    }

    function rowText(tr) {
      var cells = tr.querySelectorAll("td");
      var parts = [];
      for (var j = 0; j < cells.length; j++) {
        parts.push((cells[j].textContent || "").trim());
      }
      return parts.join(" ").toLowerCase();
    }

    function priceForRow(tr) {
      var cur = sel2 ? (sel2.value || "all").toLowerCase() : "all";
      if (cur !== "all") {
        var key = "data-price-" + cur.replace(/\s+/g, "-");
        var specific = tr.getAttribute(key);
        if (specific !== null && specific !== "") {
          return Number(specific) || 0;
        }
      }
      return Number(tr.getAttribute("data-price")) || 0;
    }

    function applySort() {
      if (!sortSel) return;
      var mode = sortSel.value || "default";
      rows.sort(function (a, b) {
        if (mode === "name-asc") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "name-desc") {
          return (b.getAttribute("data-name") || "").localeCompare(a.getAttribute("data-name") || "");
        }
        if (mode === "price-asc") {
          return priceForRow(a) - priceForRow(b);
        }
        if (mode === "price-desc") {
          return priceForRow(b) - priceForRow(a);
        }
        return (Number(a.getAttribute("data-order")) || 0) - (Number(b.getAttribute("data-order")) || 0);
      });
      for (var i = 0; i < rows.length; i++) {
        tbody.insertBefore(rows[i], emptyRow || null);
      }
    }

    function applyFilter() {
      applySort();
      var q = qInput ? qInput.value.trim().toLowerCase() : "";
      var v1 = sel1 ? sel1.value.toLowerCase() : "all";
      var v2 = sel2 ? sel2.value.toLowerCase() : "all";
      var shown = 0;

      for (var i = 0; i < rows.length; i++) {
        var tr = rows[i];
        var slug = (tr.getAttribute("data-slug") || "").toLowerCase();
        var f1 = (tr.getAttribute(cfg.attr1) || "").toLowerCase();
        var f2 = cfg.attr2 ? (tr.getAttribute(cfg.attr2) || "").toLowerCase() : "";

        var ok = true;
        if (pinnedSlug && slug !== pinnedSlug) ok = false;
        if (ok && v1 !== "all" && f1.split(",").indexOf(v1) === -1) ok = false;
        if (ok && sel2 && v2 !== "all" && f2.split(",").indexOf(v2) === -1) ok = false;
        if (ok && q && rowText(tr).indexOf(q) === -1) ok = false;

        tr.hidden = !ok;
        if (ok) shown++;
      }

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " " + cfg.unitLabel;
      }
    }

    if (qInput) {
      qInput.addEventListener("input", function () {
        pinnedSlug = "";
        applyFilter();
      });
    }
    if (sel1) sel1.addEventListener("change", applyFilter);
    if (sel2) sel2.addEventListener("change", applyFilter);
    if (sortSel) sortSel.addEventListener("change", applyFilter);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        pinnedSlug = "";
        if (qInput) qInput.value = "";
        if (sel1) sel1.selectedIndex = 0;
        if (sel2) sel2.selectedIndex = 0;
        if (sortSel) sortSel.selectedIndex = 0;
        applyFilter();
      });
    }

    // Unlock filtered rows when jumping to an anchor inside table
    function unlockHashTarget() {
      var hash = (window.location.hash || "").replace(/^#/, "");
      if (!hash) return;
      var target = document.getElementById(hash);
      if (target && table.contains(target) && target.hidden) {
        pinnedSlug = "";
        if (qInput) qInput.value = "";
        if (sel1) sel1.selectedIndex = 0;
        if (sel2) sel2.selectedIndex = 0;
        applyFilter();
        target.scrollIntoView();
      }
    }
    window.addEventListener("hashchange", unlockHashTarget);

    applyFilter();
    unlockHashTarget();
  }

  function initReviewByNotices() {
    var nodes = document.querySelectorAll("[data-review-by]");
    if (!nodes.length) return;
    var nowIso = new Date().toISOString().slice(0, 10);
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      var reviewBy = (el.getAttribute("data-review-by") || "").trim();
      if (reviewBy && nowIso > reviewBy) {
        el.hidden = false;
      }
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initReviewByNotices();
    initCopyButtons();
    initPityCalculator();
    initShopBudgetPlanner();
    initFilterTable({
      tableId: "shop-items-table",
      searchId: "shop-filter-q",
      sel1Id: "shop-filter-cat",
      sel2Id: "shop-filter-cur",
      sortId: "shop-filter-sort",
      resetId: "shop-filter-reset",
      countId: "shop-filter-count",
      emptyRowId: "shop-empty-row",
      param1: "cat",
      param2: "cur",
      attr1: "data-cat",
      attr2: "data-cur",
      unitLabel: "shop items",
    });
    initFilterTable({
      tableId: "abilities-table",
      searchId: "ab-filter-q",
      sel1Id: "ab-filter-role",
      sel2Id: null,
      sortId: "ab-filter-sort",
      resetId: "ab-filter-reset",
      countId: "ab-filter-count",
      emptyRowId: "ab-empty-row",
      param1: "role",
      param2: null,
      attr1: "data-role",
      attr2: null,
      unitLabel: "verified abilities",
    });
  });
})();
