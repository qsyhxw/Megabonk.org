/* Baseball Duels local interactive tools — zero network calls, zero browser storage.
 * Provides:
 * 1. Safe one-click code copy & share-link copy with strict clipboard + execCommand fallback ("Copy manually").
 * 2. Ability Spin & Pity Budget Calculator with ?preset=/?tickets=/?lucky=/?pity=/?twox= URL params & Copy Share Link.
 * 3. Tickets vs. Release Cases Shop Budget Planner with ?bpreset=/?tickets=/?gems=/?canes= URL params & Copy Share Link.
 * 4. Accessible table filters with URL query pre-selection (?cat=, ?cur=, ?role=, ?q=, ?item=), zero CSS-selector injection.
 */
(function () {
  "use strict";

  var PITY_PRESETS = {
    "all-codes": { tickets: 3000, lucky: 12, pity: 0, twox: false },
    "twin-mirage": { tickets: 3000, lucky: 0, pity: 0, twox: false },
    "boomerang": { tickets: 2500, lucky: 2, pity: 0, twox: false },
    "legendary-250": { tickets: 12500, lucky: 40, pity: 0, twox: true },
    "godlike-500": { tickets: 25000, lucky: 80, pity: 0, twox: true }
  };

  var SHOP_PRESETS = {
    "code-loot": { tickets: 3000, gems: 0, canes: 0 },
    "slot-2": { tickets: 2500, gems: 24, canes: 100 },
    "starter-pack": { tickets: 5000, gems: 524, canes: 300 },
    "holiday-farm": { tickets: 1500, gems: 80, canes: 500 }
  };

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

  function selectElementText(el) {
    if (!el) return;
    try {
      if (typeof el.focus === "function" && typeof el.select === "function" && (el.tagName === "INPUT" || el.tagName === "TEXTAREA")) {
        el.focus();
        el.select();
        if (typeof el.setSelectionRange === "function") {
          el.setSelectionRange(0, String(el.value || "").length);
        }
        return;
      }
      if (!window.getSelection || !document.createRange) return;
      var range = document.createRange();
      range.selectNodeContents(el);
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
    }, 2200);
  }

  function fallbackCopy(text, restoreFocusEl) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand("copy") === true;
    } catch (_e) {
      ok = false;
    }
    document.body.removeChild(ta);
    if (restoreFocusEl && typeof restoreFocusEl.focus === "function") {
      try {
        restoreFocusEl.focus();
      } catch (_f) {}
    }
    return ok;
  }

  function copyTextSafely(text, btn, fallbackEl) {
    function onOk() {
      setBtnFeedback(btn, "Copied", "is-copied");
    }
    function onFail() {
      if (fallbackEl) selectElementText(fallbackEl);
      setBtnFeedback(btn, "Copy manually", "is-manual");
    }
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          p.then(onOk, function () {
            if (fallbackCopy(text, btn)) onOk();
            else onFail();
          });
          return;
        }
      } catch (_err) {
        // Fall through to execCommand fallback
      }
    }
    if (fallbackCopy(text, btn)) onOk();
    else onFail();
  }

  function initCopyButtons() {
    var btns = document.querySelectorAll(".copy-btn[data-code]");
    for (var i = 0; i < btns.length; i++) {
      btns[i].setAttribute("data-orig-label", btns[i].textContent.trim() || "Copy");
      btns[i].addEventListener("click", function () {
        var btn = this;
        var code = btn.getAttribute("data-code") || "";
        if (!code) return;
        var row = btn.closest("tr");
        var pill = row ? row.querySelector(".code-pill") : null;
        copyTextSafely(code, btn, pill);
      });
    }
  }

  function fmtInt(n) {
    return Math.max(0, Math.floor(Number(n) || 0)).toLocaleString("en-US");
  }

  function parseNonNegInt(raw, fallbackVal) {
    if (raw === null || raw === undefined || String(raw).trim() === "") return fallbackVal;
    if (!/^\d+$/.test(String(raw).trim())) return fallbackVal;
    var n = parseInt(String(raw).trim(), 10);
    return Number.isFinite(n) && n >= 0 ? Math.min(10000000, n) : fallbackVal;
  }

  function syncUrlWithoutStorage(queryStr, hashStr) {
    if (!window.history || typeof window.history.replaceState !== "function") return;
    try {
      var nextUrl = window.location.pathname + (queryStr ? "?" + queryStr : "") + (hashStr || "");
      window.history.replaceState(null, "", nextUrl);
    } catch (_e) {}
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
    var shareInput = document.getElementById("pity-share-url");
    var shareBtn = document.getElementById("pity-copy-link");
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll(".pity-preset-btn[data-preset]"));

    var activePreset = "";

    // Load default preset values from data attributes if present (keeps single source of truth with active codes)
    var codeTicketsAttr = parseNonNegInt(root.getAttribute("data-code-tickets"), 3000);
    var codeLuckyAttr = parseNonNegInt(root.getAttribute("data-code-lucky"), 12);
    PITY_PRESETS["all-codes"] = { tickets: codeTicketsAttr, lucky: codeLuckyAttr, pity: 0, twox: false };

    function applyUrlParams() {
      var params = new URLSearchParams(window.location.search);
      var pKey = (params.get("preset") || "").toLowerCase().trim();
      if (pKey && Object.prototype.hasOwnProperty.call(PITY_PRESETS, pKey)) {
        var cfg = PITY_PRESETS[pKey];
        inpTickets.value = String(cfg.tickets);
        inpLucky.value = String(cfg.lucky);
        inpPity.value = String(cfg.pity);
        if (chkLuck) chkLuck.checked = Boolean(cfg.twox);
      }
      if (params.has("tickets")) {
        inpTickets.value = String(parseNonNegInt(params.get("tickets"), parseNonNegInt(inpTickets.value, 0)));
      }
      if (params.has("lucky")) {
        inpLucky.value = String(parseNonNegInt(params.get("lucky"), parseNonNegInt(inpLucky.value, 0)));
      }
      if (params.has("pity")) {
        inpPity.value = String(parseNonNegInt(params.get("pity"), parseNonNegInt(inpPity.value, 0)));
      }
      if (params.has("twox") && chkLuck) {
        var tx = (params.get("twox") || "").toLowerCase();
        chkLuck.checked = tx === "1" || tx === "true";
      }
    }

    function syncPresets(tickets, lucky, curPity, twoX) {
      activePreset = "";
      for (var i = 0; i < presetBtns.length; i++) {
        var btn = presetBtns[i];
        var key = btn.getAttribute("data-preset") || "";
        var cfg = Object.prototype.hasOwnProperty.call(PITY_PRESETS, key) ? PITY_PRESETS[key] : null;
        var match = Boolean(cfg && cfg.tickets === tickets && cfg.lucky === lucky && cfg.pity === curPity && Boolean(cfg.twox) === twoX);
        if (match) activePreset = key;
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      }
    }

    function buildShareQuery(tickets, lucky, curPity, twoX) {
      var params = new URLSearchParams();
      params.set("tickets", String(tickets));
      params.set("lucky", String(lucky));
      params.set("pity", String(curPity));
      if (twoX) params.set("twox", "1");
      return params.toString();
    }

    function update(pushUrl) {
      var tickets = parseNonNegInt(inpTickets.value, 0);
      var lucky = parseNonNegInt(inpLucky.value, 0);
      var curPity = parseNonNegInt(inpPity.value, 0);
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

      syncPresets(tickets, lucky, curPity, twoX);
      var qStr = buildShareQuery(tickets, lucky, curPity, twoX);
      var fullShare = window.location.origin + window.location.pathname + "?" + qStr + "#pity-calculator";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) {
        syncUrlWithoutStorage(qStr, "#pity-calculator");
      }
    }

    for (var i = 0; i < presetBtns.length; i++) {
      presetBtns[i].addEventListener("click", function () {
        var key = this.getAttribute("data-preset") || "";
        if (!Object.prototype.hasOwnProperty.call(PITY_PRESETS, key)) return;
        var cfg = PITY_PRESETS[key];
        inpTickets.value = String(cfg.tickets);
        inpLucky.value = String(cfg.lucky);
        inpPity.value = String(cfg.pity);
        if (chkLuck) chkLuck.checked = Boolean(cfg.twox);
        update(true);
      });
    }

    if (shareBtn) {
      shareBtn.setAttribute("data-orig-label", shareBtn.textContent.trim() || "Copy Share Link");
      shareBtn.addEventListener("click", function () {
        var shareUrl = shareInput ? shareInput.value : window.location.href;
        copyTextSafely(shareUrl, shareBtn, shareInput);
      });
    }

    [inpTickets, inpLucky, inpPity, chkLuck].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", function () { update(true); });
      el.addEventListener("change", function () { update(true); });
    });

    applyUrlParams();
    update(false);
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
    var shareInput = document.getElementById("shop-share-url");
    var shareBtn = document.getElementById("shop-copy-link");
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll(".shop-preset-btn[data-bpreset]"));

    var activePreset = "";
    var codeTicketsAttr = parseNonNegInt(root.getAttribute("data-code-tickets"), 3000);
    SHOP_PRESETS["code-loot"] = { tickets: codeTicketsAttr, gems: 0, canes: 0 };

    function applyUrlParams() {
      var params = new URLSearchParams(window.location.search);
      var bKey = (params.get("bpreset") || "").toLowerCase().trim();
      if (bKey && Object.prototype.hasOwnProperty.call(SHOP_PRESETS, bKey)) {
        var cfg = SHOP_PRESETS[bKey];
        inpTickets.value = String(cfg.tickets);
        inpGems.value = String(cfg.gems);
        inpCanes.value = String(cfg.canes);
      }
      if (params.has("tickets")) {
        inpTickets.value = String(parseNonNegInt(params.get("tickets"), parseNonNegInt(inpTickets.value, 0)));
      }
      if (params.has("gems")) {
        inpGems.value = String(parseNonNegInt(params.get("gems"), parseNonNegInt(inpGems.value, 0)));
      }
      if (params.has("canes")) {
        inpCanes.value = String(parseNonNegInt(params.get("canes"), parseNonNegInt(inpCanes.value, 0)));
      }
    }

    function syncPresets(tickets, gems, canes) {
      activePreset = "";
      for (var i = 0; i < presetBtns.length; i++) {
        var btn = presetBtns[i];
        var key = btn.getAttribute("data-bpreset") || "";
        var cfg = Object.prototype.hasOwnProperty.call(SHOP_PRESETS, key) ? SHOP_PRESETS[key] : null;
        var match = Boolean(cfg && cfg.tickets === tickets && cfg.gems === gems && cfg.canes === canes);
        if (match) activePreset = key;
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      }
    }

    function buildShareQuery(tickets, gems, canes) {
      var params = new URLSearchParams();
      params.set("tickets", String(tickets));
      params.set("gems", String(gems));
      params.set("canes", String(canes));
      return params.toString();
    }

    function update(pushUrl) {
      var tickets = parseNonNegInt(inpTickets.value, 0);
      var gems = parseNonNegInt(inpGems.value, 0);
      var canes = parseNonNegInt(inpCanes.value, 0);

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

      syncPresets(tickets, gems, canes);
      var qStr = buildShareQuery(tickets, gems, canes);
      var fullShare = window.location.origin + window.location.pathname + "?" + qStr + "#budget-planner";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) {
        syncUrlWithoutStorage(qStr, "#budget-planner");
      }
    }

    for (var i = 0; i < presetBtns.length; i++) {
      presetBtns[i].addEventListener("click", function () {
        var key = this.getAttribute("data-bpreset") || "";
        if (!Object.prototype.hasOwnProperty.call(SHOP_PRESETS, key)) return;
        var cfg = SHOP_PRESETS[key];
        inpTickets.value = String(cfg.tickets);
        inpGems.value = String(cfg.gems);
        inpCanes.value = String(cfg.canes);
        update(true);
      });
    }

    if (shareBtn) {
      shareBtn.setAttribute("data-orig-label", shareBtn.textContent.trim() || "Copy Share Link");
      shareBtn.addEventListener("click", function () {
        var shareUrl = shareInput ? shareInput.value : window.location.href;
        copyTextSafely(shareUrl, shareBtn, shareInput);
      });
    }

    [inpTickets, inpGems, inpCanes].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", function () { update(true); });
      el.addEventListener("change", function () { update(true); });
    });

    applyUrlParams();
    update(false);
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
        target.classList.add("is-highlighted");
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
