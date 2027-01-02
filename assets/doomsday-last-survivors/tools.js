/* Doomsday: Last Survivors local interactive tools — zero network calls, zero browser storage.
 * Provides:
 * 1. Safe code copy & share-link copy (clipboard -> execCommand -> "Copy manually" fallback).
 * 2. Zero-storage ?param= URL-synced filterable tables & loadout cards + Copy Filter Link.
 * 3. Interactive Squad & Beast Planner (/hero-combinations/#squad-planner) with ?preset= & conflict guards.
 * 4. Interactive Beast Trigger Chance & Tier 0-13 Fragment Calculator (/beasts/#beast-calculator) with ?bpreset=.
 * 5. Interactive Enhanced Alloy +1..+20 Budget Calculator (/equipment-and-armaments/#alloy-calculator) with ?apreset=.
 * 6. Interactive Top Commander Points Calculator (/events/#tc-calculator) with ?tcpreset= & 3M Superstar cap.
 * 7. Interactive 74-Point Hero Talent Split Planner (/talent-trees/#talent-planner) with ?tpreset= & ?hero=.
 * 8. Interactive Troop Training, Batch Healing & Speedup Calculator (/troops-and-speedups/#troop-calculator) with ?tspreset=.
 */
(function () {
  "use strict";

  function fallbackSelect(el) {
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
    } catch (_) {}
  }

  function execCopy(text, restoreFocusEl) {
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
    } catch (_) {
      ok = false;
    }
    document.body.removeChild(ta);
    if (restoreFocusEl && typeof restoreFocusEl.focus === "function") {
      try {
        restoreFocusEl.focus();
      } catch (_) {}
    }
    return ok;
  }

  function copyTextSafely(text, btn, fallbackEl) {
    var orig = btn.getAttribute("data-orig-label") || btn.textContent.trim() || "Copy";
    btn.setAttribute("data-orig-label", orig);

    function markCopied() {
      btn.setAttribute("data-state", "copied");
      btn.textContent = "Copied";
      window.setTimeout(function () {
        btn.removeAttribute("data-state");
        btn.textContent = orig;
      }, 2000);
    }

    function markManual() {
      btn.setAttribute("data-state", "manual");
      btn.textContent = "Copy manually";
      fallbackSelect(fallbackEl);
    }

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          p.then(markCopied, function () {
            if (execCopy(text, btn)) markCopied();
            else markManual();
          });
          return;
        }
      } catch (_) {
        // Fall through
      }
    }
    if (execCopy(text, btn)) markCopied();
    else markManual();
  }

  function safeSelectByValue(sel, rawVal) {
    if (!sel || rawVal == null || rawVal === "") return false;
    var norm = String(rawVal).toLowerCase().trim();
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value.toLowerCase() === norm) {
        sel.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function parseClampedInt(raw, fallbackVal, minVal, maxVal) {
    if (raw === null || raw === undefined || String(raw).trim() === "") return fallbackVal;
    if (!/^\d+$/.test(String(raw).trim())) return fallbackVal;
    var n = parseInt(String(raw).trim(), 10);
    if (!Number.isFinite(n)) return fallbackVal;
    if (n < minVal) return minVal;
    if (n > maxVal) return maxVal;
    return n;
  }

  function parseRawSignedInt(raw) {
    if (raw === null || raw === undefined) return { ok: true, val: 0 };
    var s = String(raw).trim();
    if (s === "") return { ok: true, val: 0 };
    if (!/^-?\d+$/.test(s)) return { ok: false, val: NaN };
    var n = parseInt(s, 10);
    if (!Number.isFinite(n)) return { ok: false, val: NaN };
    return { ok: true, val: n };
  }

  function parseClampedFloat(raw, fallbackVal, minVal, maxVal) {
    if (raw === null || raw === undefined || String(raw).trim() === "") return fallbackVal;
    var s = String(raw).trim();
    if (!/^\d+(?:\.\d+)?$/.test(s)) return fallbackVal;
    var n = parseFloat(s);
    if (!Number.isFinite(n)) return fallbackVal;
    if (n < minVal) return minVal;
    if (n > maxVal) return maxVal;
    return Math.round(n * 100) / 100;
  }

  function fmtInt(n) {
    return Math.max(0, Math.round(Number(n) || 0)).toLocaleString("en-US");
  }

  function syncUrl(queryStr, hashStr) {
    if (!window.history || typeof window.history.replaceState !== "function") return;
    try {
      var next = window.location.pathname + (queryStr ? "?" + queryStr : "") + (hashStr || "");
      window.history.replaceState(null, "", next);
    } catch (_) {}
  }

  function initCopyButtons() {
    var buttons = document.querySelectorAll("[data-copy-code]");
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy-code") || "";
        var codeEl = btn.closest("tr") ? btn.closest("tr").querySelector("code.code-str") : null;
        copyTextSafely(code, btn, codeEl);
      });
    });
  }

  function initFilterableTables() {
    var containers = document.querySelectorAll("[data-filter-root]");
    containers.forEach(function (root) {
      var tableId = root.getAttribute("data-filter-root");
      var table = document.getElementById(tableId);
      if (!table) return;
      var tbody = table.querySelector("tbody");
      if (!tbody) return;

      var rows = Array.from(tbody.querySelectorAll("tr[data-row]"));
      var emptyRow = tbody.querySelector("tr[data-empty-row]");
      var searchInput = root.querySelector("[data-filter-search]");
      var selects = Array.from(root.querySelectorAll("select[data-filter-key]"));
      var sortSelect = root.querySelector("select[data-sort-select]");
      var resetBtn = root.querySelector("[data-filter-reset]");
      var shareBtn = root.querySelector("[data-filter-share]");
      var countEl = root.querySelector("[data-filter-count]");
      var sectionHash = root.id ? "#" + root.id : "";

      // Apply URL query params safely without CSS selector injection
      var params = new URLSearchParams(window.location.search);
      selects.forEach(function (sel) {
        var key = sel.getAttribute("data-filter-key");
        safeSelectByValue(sel, params.get(key));
      });
      if (searchInput && params.has("q")) {
        searchInput.value = String(params.get("q") || "").slice(0, 80);
      }
      if (sortSelect && params.has("sort")) {
        safeSelectByValue(sortSelect, params.get("sort"));
      }

      function rowSearchText(tr) {
        return Array.from(tr.cells)
          .map(function (td) { return (td.textContent || "").trim(); })
          .join(" ")
          .toLowerCase();
      }

      function buildFilterUrl() {
        var sp = new URLSearchParams();
        selects.forEach(function (sel) {
          if (sel.value && sel.value !== "all") {
            sp.set(sel.getAttribute("data-filter-key"), sel.value);
          }
        });
        if (searchInput && searchInput.value.trim()) {
          sp.set("q", searchInput.value.trim());
        }
        if (sortSelect && sortSelect.selectedIndex > 0) {
          sp.set("sort", sortSelect.value);
        }
        var qs = sp.toString();
        return window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + sectionHash;
      }

      function applySort() {
        if (!sortSelect) return;
        var mode = sortSelect.value;
        var sorted = rows.slice().sort(function (a, b) {
          if (mode === "rank") {
            return Number(a.getAttribute("data-rank") || 999) - Number(b.getAttribute("data-rank") || 999);
          }
          if (mode === "name") {
            return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
          }
          if (mode === "level-asc") {
            return Number(a.getAttribute("data-level") || 0) - Number(b.getAttribute("data-level") || 0);
          }
          if (mode === "level-desc") {
            return Number(b.getAttribute("data-level") || 0) - Number(a.getAttribute("data-level") || 0);
          }
          if (mode === "cap-desc") {
            return Number(b.getAttribute("data-cap") || 0) - Number(a.getAttribute("data-cap") || 0);
          }
          return 0;
        });
        sorted.forEach(function (tr) { tbody.appendChild(tr); });
        if (emptyRow) tbody.appendChild(emptyRow);
      }

      function applyFilter() {
        var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
        var visible = 0;
        rows.forEach(function (tr) {
          var ok = true;
          selects.forEach(function (sel) {
            var val = sel.value;
            if (!val || val === "all") return;
            var key = sel.getAttribute("data-filter-key");
            var attr = (tr.getAttribute("data-" + key) || "").toLowerCase();
            var tokens = attr.split("|").map(function (s) { return s.trim(); });
            if (tokens.indexOf(val.toLowerCase()) === -1) ok = false;
          });
          if (ok && q) {
            if (rowSearchText(tr).indexOf(q) === -1) ok = false;
          }
          tr.hidden = !ok;
          if (ok) visible += 1;
        });
        if (emptyRow) emptyRow.hidden = visible > 0;
        if (countEl) {
          countEl.textContent = "Showing " + visible + " of " + rows.length + " entries";
        }
      }

      function resetAll() {
        if (searchInput) searchInput.value = "";
        selects.forEach(function (sel) { sel.value = "all"; });
        if (sortSelect) sortSelect.selectedIndex = 0;
        applySort();
        applyFilter();
      }

      if (searchInput) searchInput.addEventListener("input", applyFilter);
      selects.forEach(function (sel) { sel.addEventListener("change", applyFilter); });
      if (sortSelect) {
        sortSelect.addEventListener("change", function () {
          applySort();
          applyFilter();
        });
      }
      if (resetBtn) resetBtn.addEventListener("click", resetAll);
      if (shareBtn) {
        shareBtn.addEventListener("click", function () {
          var url = buildFilterUrl();
          var qPart = url.indexOf("?") !== -1 ? url.split("?")[1].split("#")[0] : "";
          syncUrl(qPart, sectionHash);
          copyTextSafely(url, shareBtn, null);
        });
      }

      // Anchor unlock contract: clicking external tier chips pointing to a filtered-out row clears filters first
      document.querySelectorAll('a[href^="#row-"]').forEach(function (link) {
        link.addEventListener("click", function () {
          var targetId = link.getAttribute("href").slice(1);
          var targetRow = document.getElementById(targetId);
          if (!targetRow || !tbody.contains(targetRow)) return;
          if (targetRow.hidden) {
            resetAll();
          }
          rows.forEach(function (r) { r.classList.remove("is-highlighted"); });
          targetRow.classList.add("is-highlighted");
        });
      });

      applySort();
      applyFilter();
    });
  }

  function initLoadoutFilter() {
    var root = document.querySelector("[data-loadout-root]");
    if (!root) return;
    var cards = Array.from(document.querySelectorAll(".loadout[data-troop]"));
    var selects = Array.from(root.querySelectorAll("select[data-loadout-key]"));
    var resetBtn = root.querySelector("[data-loadout-reset]");
    var shareBtn = root.querySelector("[data-loadout-share]");
    var countEl = root.querySelector("[data-loadout-count]");
    var emptyEl = document.getElementById("loadout-empty");

    var params = new URLSearchParams(window.location.search);
    selects.forEach(function (sel) {
      var key = sel.getAttribute("data-loadout-key");
      safeSelectByValue(sel, params.get(key));
    });

    function run() {
      var shown = 0;
      cards.forEach(function (card) {
        var ok = true;
        selects.forEach(function (sel) {
          var val = sel.value;
          if (!val || val === "all") return;
          var key = sel.getAttribute("data-loadout-key");
          var attr = (card.getAttribute("data-" + key) || "").toLowerCase();
          var tokens = attr.split("|").map(function (s) { return s.trim(); });
          if (tokens.indexOf(val.toLowerCase()) === -1) ok = false;
        });
        card.hidden = !ok;
        if (ok) shown += 1;
      });
      if (emptyEl) emptyEl.hidden = shown > 0;
      if (countEl) countEl.textContent = "Showing " + shown + " of " + cards.length + " squad pairings";
    }

    selects.forEach(function (sel) { sel.addEventListener("change", run); });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        selects.forEach(function (sel) { sel.value = "all"; });
        run();
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var sp = new URLSearchParams();
        selects.forEach(function (sel) {
          if (sel.value && sel.value !== "all") {
            sp.set(sel.getAttribute("data-loadout-key"), sel.value);
          }
        });
        var qs = sp.toString();
        syncUrl(qs, "#pair-directory");
        var url = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#pair-directory";
        copyTextSafely(url, shareBtn, null);
      });
    }
    run();
  }

  /* 3. Interactive Squad & Beast Planner (/hero-combinations/#squad-planner) */
  function initSquadPlanner() {
    var dataEl = document.getElementById("dls-planner-data");
    var root = document.getElementById("squad-planner-app");
    if (!dataEl || !root) return;
    var DATA;
    try {
      DATA = JSON.parse(dataEl.textContent);
    } catch (_) {
      return;
    }

    var heroesBySlug = {};
    (DATA.heroes || []).forEach(function (h) { heroesBySlug[h.slug] = h; });
    var beastsBySlug = {};
    (DATA.beasts || []).forEach(function (b) { beastsBySlug[b.slug] = b; });
    var presetsById = {};
    (DATA.presets || []).forEach(function (p) { presetsById[p.id] = p; });

    var selPrimary = document.getElementById("sp-primary");
    var selAssistant = document.getElementById("sp-assistant");
    var selLBeast = document.getElementById("sp-lbeast");
    var selSBeast = document.getElementById("sp-sbeast");
    var selCS = document.getElementById("sp-cs");
    var outSummary = document.getElementById("sp-summary");
    var outAlerts = document.getElementById("sp-alerts");
    var outNote = document.getElementById("sp-note");
    var shareInput = document.getElementById("sp-share-url");
    var shareBtn = document.getElementById("sp-copy-link");
    var presetBtns = Array.from(root.querySelectorAll("[data-sp-preset]"));

    var ELEM_BEATS = {
      Fire: "Beats Grass (+5% additive DMG), weak to Water (-5%)",
      Grass: "Beats Water (+5% additive DMG), weak to Fire (-5%)",
      Water: "Beats Fire (+5% additive DMG), weak to Grass (-5%)",
      Physical: "Neutral (no +5% bonus and no -5% elemental counter)"
    };
    var CS_PCT = { 1: 30, 2: 40, 3: 50, 4: 60, 5: 70 };
    var DEEP_GUIDES = {
      felix: "/doomsday-last-survivors/felix-build/",
      sophie: "/doomsday-last-survivors/sophie-build/",
      sakura: "/doomsday-last-survivors/sakura-build/",
      "catherine-calamity": "/doomsday-last-survivors/catherine-build/"
    };

    function applyPreset(pid) {
      var cfg = presetsById[pid];
      if (!cfg) return;
      safeSelectByValue(selPrimary, cfg.primary);
      safeSelectByValue(selAssistant, cfg.assistant);
      safeSelectByValue(selLBeast, cfg.lbeast);
      safeSelectByValue(selSBeast, cfg.sbeast);
      safeSelectByValue(selCS, String(cfg.cs || 5));
    }

    function applyUrlParams() {
      applyPreset("felix-chasey");
      var params = new URLSearchParams(window.location.search);
      var pid = (params.get("preset") || "").toLowerCase().trim();
      if (pid && Object.prototype.hasOwnProperty.call(presetsById, pid)) {
        applyPreset(pid);
      }
      if (params.has("primary")) safeSelectByValue(selPrimary, params.get("primary"));
      if (params.has("assistant")) safeSelectByValue(selAssistant, params.get("assistant"));
      if (params.has("lbeast")) safeSelectByValue(selLBeast, params.get("lbeast"));
      if (params.has("sbeast")) safeSelectByValue(selSBeast, params.get("sbeast"));
      if (params.has("cs")) safeSelectByValue(selCS, String(parseClampedInt(params.get("cs"), 5, 1, 5)));
    }

    function matchActivePreset(pSlug, aSlug, lbSlug, sbSlug, csLv) {
      var matched = "";
      presetBtns.forEach(function (btn) {
        var pid = btn.getAttribute("data-sp-preset") || "";
        var cfg = presetsById[pid];
        var isHit = Boolean(
          cfg &&
          cfg.primary === pSlug &&
          cfg.assistant === aSlug &&
          cfg.lbeast === lbSlug &&
          cfg.sbeast === sbSlug &&
          Number(cfg.cs || 5) === csLv
        );
        if (isHit) matched = pid;
        btn.classList.toggle("is-active", isHit);
        btn.setAttribute("aria-pressed", isHit ? "true" : "false");
      });
      return matched;
    }

    function render(pushUrl) {
      var pHero = heroesBySlug[selPrimary.value] || DATA.heroes[0];
      var aHero = heroesBySlug[selAssistant.value] || DATA.heroes[1];
      var lBeast = beastsBySlug[selLBeast.value] || DATA.beasts[0];
      var sBeast = beastsBySlug[selSBeast.value] || DATA.beasts[1];
      var csLv = parseClampedInt(selCS.value, 5, 1, 5);
      var csPct = CS_PCT[csLv] || 70;

      var matchedPreset = matchActivePreset(pHero.slug, aHero.slug, lBeast.slug, sBeast.slug, csLv);
      var errors = [];
      var warnings = [];

      if (pHero.slug === aHero.slug) {
        errors.push("Duplicate Hero Conflict: " + pHero.name + " cannot occupy both Primary and Assistant slots. Choose a different Assistant commander.");
      }
      if (lBeast.slug === sBeast.slug) {
        errors.push("Duplicate Beast Conflict: " + lBeast.name + " cannot be assigned to both Leader and Support Beast slots.");
      }
      var flexClasses = { Leader: true, Overall: true };
      if (pHero.slug !== aHero.slug && pHero.troop !== aHero.troop && !flexClasses[pHero.troop] && !flexClasses[aHero.troop]) {
        warnings.push("Troop Class Mismatch: " + pHero.name + " (" + pHero.troop + ") + " + aHero.name + " (" + aHero.troop + ") dilutes Primary Red talent tree & Armament class bonuses. Pair two " + pHero.troop + " heroes for PvP.");
      }
      if (pHero.troop !== "Leader" && pHero.troop !== "Overall" && lBeast.best_troop && lBeast.best_troop.toLowerCase().indexOf(pHero.troop.toLowerCase()) === -1 && lBeast.best_troop.toLowerCase().indexOf("mixed") === -1) {
        warnings.push("Beast Synergy Note: " + lBeast.name + " (" + lBeast.element + ") is typically slotted with " + lBeast.best_troop + " squads rather than pure " + pHero.troop + ".");
      }
      if (csLv < 5) {
        warnings.push("Support Inheritance Below Cap: Combat Support " + csLv + " transfers " + csPct + "% of " + sBeast.name + "'s stats & Chips (max 70% at Combat Support V).");
      }

      outSummary.textContent = "";
      var kvRows = [
        ["Active Talents & Armaments", pHero.name + " (" + pHero.talents.join(" / ") + ") — Primary only"],
        ["Assistant Contribution", aHero.slug === pHero.slug ? "Invalid duplicate slot" : aHero.name + " (" + aHero.tier + "-Tier " + aHero.troop + ") — Skills only"],
        ["Recommended March Troops", flexClasses[pHero.troop] ? "Mixed / PvE Adventure or Rally Support" : "100% Pure " + pHero.troop + " Troops"],
        ["Leader Beast Element", lBeast.name + " (" + lBeast.element + ") — " + (ELEM_BEATS[lBeast.element] || "Neutral")],
        ["Support Beast Transfer", lBeast.slug === sBeast.slug ? "Invalid duplicate beast" : sBeast.name + " (" + sBeast.element + ") -> " + csPct + "% stats & Chips (1st skill inactive)"]
      ];
      kvRows.forEach(function (pair) {
        var box = document.createElement("div");
        var k = document.createElement("span");
        var v = document.createElement("strong");
        k.textContent = pair[0];
        v.textContent = pair[1];
        box.appendChild(k);
        box.appendChild(v);
        outSummary.appendChild(box);
      });

      outAlerts.textContent = "";
      if (!errors.length && !warnings.length) {
        var okLi = document.createElement("li");
        okLi.className = "calc-alert-ok";
        okLi.textContent = "Valid synergy: 100% " + pHero.troop + " troop alignment, zero slot conflicts, and full 70% Support Beast inheritance.";
        outAlerts.appendChild(okLi);
      }
      errors.forEach(function (msg) {
        var li = document.createElement("li");
        li.className = "calc-alert-err";
        li.textContent = msg;
        outAlerts.appendChild(li);
      });
      warnings.forEach(function (msg) {
        var li = document.createElement("li");
        li.className = "calc-alert-warn";
        li.textContent = msg;
        outAlerts.appendChild(li);
      });

      if (outNote) {
        var noteParts = [];
        if (matchedPreset && presetsById[matchedPreset]) {
          noteParts.push(presetsById[matchedPreset].note);
        } else {
          noteParts.push("Custom march: keep " + pHero.name + " highest level as Primary so all talent points and Armaments apply.");
        }
        outNote.textContent = noteParts.join(" ");
        if (DEEP_GUIDES[pHero.slug]) {
          var aLink = document.createElement("a");
          aLink.href = DEEP_GUIDES[pHero.slug];
          aLink.textContent = " Read full " + pHero.name + " Build & 74-Pt Talent Guide ->";
          outNote.appendChild(aLink);
        }
      }

      var hasConflicts = errors.length > 0;
      if (shareBtn) {
        shareBtn.disabled = hasConflicts;
        if (hasConflicts) {
          shareBtn.textContent = "Fix conflicts to share";
          shareBtn.removeAttribute("data-state");
        } else {
          shareBtn.textContent = shareBtn.getAttribute("data-orig-label") || "Copy Share Link";
        }
      }

      if (hasConflicts) {
        if (shareInput) shareInput.value = "Resolve duplicate hero/beast conflict before sharing.";
        return;
      }

      var sp = new URLSearchParams();
      if (matchedPreset) {
        sp.set("preset", matchedPreset);
      } else {
        sp.set("primary", pHero.slug);
        sp.set("assistant", aHero.slug);
        sp.set("lbeast", lBeast.slug);
        sp.set("sbeast", sBeast.slug);
        sp.set("cs", String(csLv));
      }
      var qs = sp.toString();
      var fullShare = window.location.origin + window.location.pathname + "?" + qs + "#squad-planner";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) syncUrl(qs, "#squad-planner");
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-sp-preset") || "");
        render(true);
      });
    });

    [selPrimary, selAssistant, selLBeast, selSBeast, selCS].forEach(function (sel) {
      if (sel) sel.addEventListener("change", function () { render(true); });
    });

    if (shareBtn) {
      shareBtn.setAttribute("data-orig-label", shareBtn.textContent.trim() || "Copy Share Link");
      shareBtn.addEventListener("click", function () {
        if (shareBtn.disabled) return;
        if (selPrimary.value === selAssistant.value || selLBeast.value === selSBeast.value) return;
        copyTextSafely(shareInput ? shareInput.value : window.location.href, shareBtn, shareInput);
      });
    }

    applyUrlParams();
    render(false);
  }

  /* 4. Interactive Beast Trigger Chance & Tier 0-13 Fragment Calculator (/beasts/#beast-calculator) */
  function initBeastCalculator() {
    var root = document.getElementById("beast-calc-app");
    if (!root) return;

    var B_PRESETS = {
      "early-chip": { att: 160, curtier: 0, tgttier: 7, owned: 0 },
      "leg-r3": { att: 360, curtier: 4, tgttier: 10, owned: 60 },
      "leg-r5": { att: 500, curtier: 7, tgttier: 13, owned: 120 },
      "oc-max": { att: 620, curtier: 0, tgttier: 13, owned: 0 }
    };
    // Verified step cost per tier promotion (Tier 1..13, sum = 1,200)
    var TIER_STEP = [0, 60, 60, 60, 60, 60, 60, 60, 120, 120, 120, 120, 120, 180];

    var inpAtt = document.getElementById("bc-att");
    var selCur = document.getElementById("bc-curtier");
    var selTgt = document.getElementById("bc-tgttier");
    var inpOwned = document.getElementById("bc-owned");
    var outChance = document.getElementById("bc-out-chance");
    var outMarginal = document.getElementById("bc-out-marginal");
    var outGross = document.getElementById("bc-out-gross");
    var outNeed = document.getElementById("bc-out-need");
    var shareInput = document.getElementById("bc-share-url");
    var shareBtn = document.getElementById("bc-copy-link");
    var presetBtns = Array.from(root.querySelectorAll("[data-bc-preset]"));

    function applyUrlParams() {
      var params = new URLSearchParams(window.location.search);
      var pk = (params.get("bpreset") || "").toLowerCase().trim();
      if (pk && Object.prototype.hasOwnProperty.call(B_PRESETS, pk)) {
        var cfg = B_PRESETS[pk];
        inpAtt.value = String(cfg.att);
        selCur.value = String(cfg.curtier);
        selTgt.value = String(cfg.tgttier);
        inpOwned.value = String(cfg.owned);
      }
      if (params.has("att")) inpAtt.value = String(parseClampedInt(params.get("att"), 360, 0, 5000));
      if (params.has("curtier")) safeSelectByValue(selCur, String(parseClampedInt(params.get("curtier"), 0, 0, 13)));
      if (params.has("tgttier")) safeSelectByValue(selTgt, String(parseClampedInt(params.get("tgttier"), 13, 0, 13)));
      if (params.has("owned")) inpOwned.value = String(parseClampedInt(params.get("owned"), 0, 0, 5000));
    }

    function update(pushUrl) {
      var att = parseClampedInt(inpAtt.value, 0, 0, 5000);
      var curT = parseClampedInt(selCur.value, 0, 0, 13);
      var tgtT = parseClampedInt(selTgt.value, 13, 0, 13);
      if (tgtT < curT) {
        tgtT = curT;
        selTgt.value = String(tgtT);
      }
      var owned = parseClampedInt(inpOwned.value, 0, 0, 5000);

      var chance = (att / (att + 600)) * 100;
      var chancePlus100 = ((att + 100) / (att + 700)) * 100;
      var delta100 = chancePlus100 - chance;

      var gross = 0;
      for (var t = curT + 1; t <= tgtT; t++) {
        gross += TIER_STEP[t];
      }
      var rem = Math.max(0, gross - owned);

      outChance.textContent = chance.toFixed(1) + "%";
      outMarginal.textContent = "+" + delta100.toFixed(1) + "% (next +100 Att)";
      outGross.textContent = fmtInt(gross) + " Fragments (T" + curT + " -> T" + tgtT + ")";
      outNeed.textContent = rem === 0 ? "Target Covered (0 short)" : fmtInt(rem) + " Fragments short";

      var matched = "";
      presetBtns.forEach(function (btn) {
        var k = btn.getAttribute("data-bc-preset") || "";
        var cfg = B_PRESETS[k];
        var hit = Boolean(cfg && cfg.att === att && cfg.curtier === curT && cfg.tgttier === tgtT && cfg.owned === owned);
        if (hit) matched = k;
        btn.classList.toggle("is-active", hit);
        btn.setAttribute("aria-pressed", hit ? "true" : "false");
      });

      var sp = new URLSearchParams();
      if (matched) {
        sp.set("bpreset", matched);
      } else {
        sp.set("att", String(att));
        sp.set("curtier", String(curT));
        sp.set("tgttier", String(tgtT));
        sp.set("owned", String(owned));
      }
      var qs = sp.toString();
      var fullShare = window.location.origin + window.location.pathname + "?" + qs + "#beast-calculator";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) syncUrl(qs, "#beast-calculator");
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var cfg = B_PRESETS[btn.getAttribute("data-bc-preset") || ""];
        if (!cfg) return;
        inpAtt.value = String(cfg.att);
        selCur.value = String(cfg.curtier);
        selTgt.value = String(cfg.tgttier);
        inpOwned.value = String(cfg.owned);
        update(true);
      });
    });

    [inpAtt, selCur, selTgt, inpOwned].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", function () { update(true); });
      el.addEventListener("change", function () { update(true); });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyTextSafely(shareInput ? shareInput.value : window.location.href, shareBtn, shareInput);
      });
    }

    applyUrlParams();
    update(false);
  }

  /* 5. Interactive Enhanced Alloy +1 to +20 Calculator (/equipment-and-armaments/#alloy-calculator) */
  function initAlloyCalculator() {
    var dataEl = document.getElementById("dls-alloy-data");
    var root = document.getElementById("alloy-calc-app");
    if (!dataEl || !root) return;
    var STEPS;
    try {
      STEPS = JSON.parse(dataEl.textContent);
    } catch (_) {
      return;
    }

    var A_PRESETS = {
      "early-10": { fromlv: 0, tolv: 10, pieces: 1, owned: 0 },
      "push-10-20": { fromlv: 10, tolv: 20, pieces: 1, owned: 0 },
      "max-20": { fromlv: 0, tolv: 20, pieces: 1, owned: 0 },
      "full-set-20": { fromlv: 0, tolv: 20, pieces: 6, owned: 0 }
    };

    var selFrom = document.getElementById("ac-from");
    var selTo = document.getElementById("ac-to");
    var selPieces = document.getElementById("ac-pieces");
    var inpOwned = document.getElementById("ac-owned");
    var outSingle = document.getElementById("ac-out-single");
    var outTotal = document.getElementById("ac-out-total");
    var outNeed = document.getElementById("ac-out-need");
    var shareInput = document.getElementById("ac-share-url");
    var shareBtn = document.getElementById("ac-copy-link");
    var presetBtns = Array.from(root.querySelectorAll("[data-ac-preset]"));

    function applyUrlParams() {
      var params = new URLSearchParams(window.location.search);
      var pk = (params.get("apreset") || "").toLowerCase().trim();
      if (pk && Object.prototype.hasOwnProperty.call(A_PRESETS, pk)) {
        var cfg = A_PRESETS[pk];
        selFrom.value = String(cfg.fromlv);
        selTo.value = String(cfg.tolv);
        selPieces.value = String(cfg.pieces);
        inpOwned.value = String(cfg.owned);
      }
      if (params.has("fromlv")) safeSelectByValue(selFrom, String(parseClampedInt(params.get("fromlv"), 0, 0, 19)));
      if (params.has("tolv")) safeSelectByValue(selTo, String(parseClampedInt(params.get("tolv"), 20, 1, 20)));
      if (params.has("pieces")) safeSelectByValue(selPieces, String(parseClampedInt(params.get("pieces"), 1, 1, 6)));
      if (params.has("owned")) inpOwned.value = String(parseClampedInt(params.get("owned"), 0, 0, 500000));
    }

    function update(pushUrl) {
      var fromLv = parseClampedInt(selFrom.value, 0, 0, 19);
      var toLv = parseClampedInt(selTo.value, 20, 1, 20);
      if (toLv <= fromLv) {
        toLv = Math.min(20, fromLv + 1);
        selTo.value = String(toLv);
      }
      var pieces = parseClampedInt(selPieces.value, 1, 1, 6);
      var owned = parseClampedInt(inpOwned.value, 0, 0, 500000);

      var single = 0;
      for (var i = 0; i < STEPS.length; i++) {
        if (STEPS[i].level > fromLv && STEPS[i].level <= toLv) {
          single += STEPS[i].step_alloy;
        }
      }
      var total = single * pieces;
      var rem = Math.max(0, total - owned);

      outSingle.textContent = fmtInt(single) + " Alloy (+" + fromLv + " -> +" + toLv + ")";
      outTotal.textContent = fmtInt(total) + " Alloy (" + pieces + (pieces === 1 ? " piece)" : " pieces)");
      outNeed.textContent = rem === 0 ? "Fully Covered (0 short)" : fmtInt(rem) + " Enhanced Alloy short";

      var matched = "";
      presetBtns.forEach(function (btn) {
        var k = btn.getAttribute("data-ac-preset") || "";
        var cfg = A_PRESETS[k];
        var hit = Boolean(cfg && cfg.fromlv === fromLv && cfg.tolv === toLv && cfg.pieces === pieces && cfg.owned === owned);
        if (hit) matched = k;
        btn.classList.toggle("is-active", hit);
        btn.setAttribute("aria-pressed", hit ? "true" : "false");
      });

      var sp = new URLSearchParams();
      if (matched) {
        sp.set("apreset", matched);
      } else {
        sp.set("fromlv", String(fromLv));
        sp.set("tolv", String(toLv));
        sp.set("pieces", String(pieces));
        sp.set("owned", String(owned));
      }
      var qs = sp.toString();
      var fullShare = window.location.origin + window.location.pathname + "?" + qs + "#alloy-calculator";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) syncUrl(qs, "#alloy-calculator");
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var cfg = A_PRESETS[btn.getAttribute("data-ac-preset") || ""];
        if (!cfg) return;
        selFrom.value = String(cfg.fromlv);
        selTo.value = String(cfg.tolv);
        selPieces.value = String(cfg.pieces);
        inpOwned.value = String(cfg.owned);
        update(true);
      });
    });

    [selFrom, selTo, selPieces, inpOwned].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", function () { update(true); });
      el.addEventListener("change", function () { update(true); });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyTextSafely(shareInput ? shareInput.value : window.location.href, shareBtn, shareInput);
      });
    }

    applyUrlParams();
    update(false);
  }

  /* 6. Interactive Top Commander Points Calculator (/events/#tc-calculator) */
  function initTopCommanderCalculator() {
    var root = document.getElementById("tc-calc-app");
    if (!root) return;

    var TC_PRESETS = {
      "armament-dump": { checks: ["armament-pro", "armament-pro-2", "speed-boost"], superstar: true, tcwindow: "early" },
      "f2p-hoard": { checks: ["speed-boost", "hero-enhancement", "troop-training", "effective-cleanup"], superstar: true, tcwindow: "early" },
      "full-hoard": { checks: ["speed-boost", "hero-enhancement", "troop-training", "workshop-specialist", "armament-pro", "armament-pro-2", "greatest-hunter", "effective-cleanup"], superstar: true, tcwindow: "early" }
    };
    var SUPERSTAR_CAP = 3000000;

    var boxes = Array.from(root.querySelectorAll('input[type="checkbox"][data-tc-id]'));
    var chkSuper = document.getElementById("tc-superstar");
    var selWindow = document.getElementById("tc-window");
    var outBase = document.getElementById("tc-out-base");
    var outBonus = document.getElementById("tc-out-bonus");
    var outTotal = document.getElementById("tc-out-total");
    var outAdvice = document.getElementById("tc-out-advice");
    var shareInput = document.getElementById("tc-share-url");
    var shareBtn = document.getElementById("tc-copy-link");
    var presetBtns = Array.from(root.querySelectorAll("[data-tc-preset]"));

    function applyChecks(list, sup, winMode) {
      var set = {};
      list.forEach(function (id) { set[id] = true; });
      boxes.forEach(function (cb) {
        cb.checked = !!set[cb.getAttribute("data-tc-id")];
      });
      if (chkSuper) chkSuper.checked = !!sup;
      if (selWindow && winMode) safeSelectByValue(selWindow, winMode);
    }

    function applyUrlParams() {
      var params = new URLSearchParams(window.location.search);
      var pk = (params.get("tcpreset") || "").toLowerCase().trim();
      if (pk && Object.prototype.hasOwnProperty.call(TC_PRESETS, pk)) {
        applyChecks(TC_PRESETS[pk].checks, TC_PRESETS[pk].superstar, TC_PRESETS[pk].tcwindow);
      }
      if (params.has("tasks")) {
        var rawTasks = String(params.get("tasks") || "").trim();
        var parts = rawTasks ? rawTasks.split(",").map(function (s) { return s.trim().toLowerCase(); }).filter(Boolean) : [];
        applyChecks(parts, chkSuper ? chkSuper.checked : true, selWindow ? selWindow.value : "early");
      }
      if (params.has("superstar") && chkSuper) {
        var sv = (params.get("superstar") || "").toLowerCase();
        chkSuper.checked = sv === "1" || sv === "true";
      }
      if (params.has("tcwindow") && selWindow) {
        safeSelectByValue(selWindow, params.get("tcwindow"));
      }
    }

    function update(pushUrl) {
      var base = 0;
      var eligibleBase = 0;
      var phase56Base = 0;
      var flexSelected = [];
      var selected = [];
      var winMode = selWindow ? selWindow.value : "early";
      boxes.forEach(function (cb) {
        if (cb.checked) {
          var pts = Number(cb.getAttribute("data-tc-pts") || 0);
          var scope = cb.getAttribute("data-tc-scope") || "never";
          selected.push(cb.getAttribute("data-tc-id"));
          base += pts;
          if (scope === "always") {
            eligibleBase += pts;
          } else if (scope === "flex") {
            flexSelected.push(cb.getAttribute("data-tc-id"));
            if (winMode === "early") eligibleBase += pts;
            else phase56Base += pts;
          } else {
            phase56Base += pts;
          }
        }
      });
      var supOn = !!(chkSuper && chkSuper.checked);
      var bonus = supOn ? Math.min(eligibleBase, SUPERSTAR_CAP) : 0;
      var total = base + bonus;

      outBase.textContent = fmtInt(base) + " pts (" + fmtInt(eligibleBase) + " Phase I-IV eligible)";
      outBonus.textContent = supOn
        ? ("+" + fmtInt(bonus) + " pts (Phase I-IV only, 3M cap)")
        : "0 pts (Superstar off)";
      outTotal.textContent = fmtInt(total) + " Multi-Phase TC Points";

      if (outAdvice) {
        var flexNote = flexSelected.length
          ? (winMode === "early"
            ? " Multi-phase tasks (Speed Boost / Greatest Hunter / Cleanup) are assumed completed during Phase I or IV Superstar windows."
            : " Multi-phase tasks are set to Phase V/VI completion (1x base, no Superstar).")
          : "";
        if (selected.length === 0) {
          outAdvice.textContent = "Select at least one Top Commander timed challenge above to calculate your multi-phase hoard score.";
        } else if (supOn && eligibleBase === 0) {
          outAdvice.textContent = "Phase V/VI completion only (" + fmtInt(phase56Base) + " pts): Superstar runs strictly during Phases I-IV, so selected tasks earn 1x base (0 bonus)." + flexNote;
        } else if (supOn && phase56Base > 0) {
          outAdvice.textContent = "Multi-phase hoard sum: Superstar +100% applies only to Phase I-IV eligible tasks (" + fmtInt(eligibleBase) + " pts -> +" + fmtInt(bonus) + " bonus); Phase V/VI tasks (" + fmtInt(phase56Base) + " pts) are added at 1x base." + flexNote;
        } else if (supOn) {
          outAdvice.textContent = "Phase I-IV Superstar window active: +" + fmtInt(bonus) + " bonus (" + fmtInt(Math.max(0, SUPERSTAR_CAP - eligibleBase)) + " eligible headroom left under the 3,000,000 cap)." + flexNote;
        } else {
          outAdvice.textContent = "Tip: activating Superstar +100% during Phases I-IV on eligible tasks (" + fmtInt(eligibleBase) + " pts) would add +" + fmtInt(Math.min(eligibleBase, SUPERSTAR_CAP)) + " bonus points." + flexNote;
        }
      }

      var selKey = selected.slice().sort().join(",");
      var matched = "";
      presetBtns.forEach(function (btn) {
        var k = btn.getAttribute("data-tc-preset") || "";
        var cfg = TC_PRESETS[k];
        var hit = Boolean(cfg && cfg.checks.slice().sort().join(",") === selKey && Boolean(cfg.superstar) === supOn && cfg.tcwindow === winMode);
        if (hit) matched = k;
        btn.classList.toggle("is-active", hit);
        btn.setAttribute("aria-pressed", hit ? "true" : "false");
      });

      var sp = new URLSearchParams();
      if (matched) {
        sp.set("tcpreset", matched);
      } else {
        sp.set("tasks", selected.join(","));
        sp.set("superstar", supOn ? "1" : "0");
        sp.set("tcwindow", winMode);
      }
      var qs = sp.toString();
      var fullShare = window.location.origin + window.location.pathname + "?" + qs + "#tc-calculator";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) syncUrl(qs, "#tc-calculator");
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var cfg = TC_PRESETS[btn.getAttribute("data-tc-preset") || ""];
        if (!cfg) return;
        applyChecks(cfg.checks, cfg.superstar, cfg.tcwindow);
        update(true);
      });
    });

    boxes.forEach(function (cb) { cb.addEventListener("change", function () { update(true); }); });
    if (chkSuper) chkSuper.addEventListener("change", function () { update(true); });
    if (selWindow) selWindow.addEventListener("change", function () { update(true); });
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyTextSafely(shareInput ? shareInput.value : window.location.href, shareBtn, shareInput);
      });
    }

    applyUrlParams();
    update(false);
  }

  /* 7. Interactive 74-Point Hero Talent Split Planner (/talent-trees/#talent-planner) */
  function initTalentPlanner() {
    var dataEl = document.getElementById("dls-talent-data");
    var root = document.getElementById("talent-planner-app");
    if (!dataEl || !root) return;
    var DATA;
    try {
      DATA = JSON.parse(dataEl.textContent);
    } catch (_) {
      return;
    }

    var heroesBySlug = {};
    (DATA.heroes || []).forEach(function (h) { heroesBySlug[h.slug] = h; });
    var treesByName = {};
    (DATA.trees || []).forEach(function (t) { treesByName[t.name] = t; });
    var presetsById = {};
    (DATA.presets || []).forEach(function (p) { presetsById[p.id] = p; });

    var selHero = document.getElementById("tp-hero");
    var inpP1 = document.getElementById("tp-p1");
    var inpP2 = document.getElementById("tp-p2");
    var inpP3 = document.getElementById("tp-p3");
    var lblP1 = document.getElementById("tp-lbl1");
    var lblP2 = document.getElementById("tp-lbl2");
    var lblP3 = document.getElementById("tp-lbl3");
    var outTotal = document.getElementById("tp-out-total");
    var outRem = document.getElementById("tp-out-rem");
    var outSplit = document.getElementById("tp-out-split");
    var outAlerts = document.getElementById("tp-alerts");
    var outNote = document.getElementById("tp-note");
    var shareInput = document.getElementById("tp-share-url");
    var shareBtn = document.getElementById("tp-copy-link");
    var presetBtns = Array.from(root.querySelectorAll("[data-tp-preset]"));

    var MAX_PTS = 74;

    function applyPreset(pid) {
      var cfg = presetsById[pid];
      if (!cfg) return;
      safeSelectByValue(selHero, cfg.hero);
      inpP1.value = String(cfg.p1);
      inpP2.value = String(cfg.p2);
      inpP3.value = String(cfg.p3);
    }

    function applyUrlParams() {
      applyPreset("sakura-meta");
      var params = new URLSearchParams(window.location.search);
      var pid = (params.get("tpreset") || "").toLowerCase().trim();
      if (pid && Object.prototype.hasOwnProperty.call(presetsById, pid)) {
        applyPreset(pid);
      }
      if (params.has("hero")) {
        if (safeSelectByValue(selHero, params.get("hero")) && !pid && !params.has("p1") && !params.has("p2") && !params.has("p3")) {
          // Default 33/0/41 split when jumping via ?hero=<slug>
          inpP1.value = "33";
          inpP2.value = "0";
          inpP3.value = "41";
        }
      }
      if (params.has("p1")) {
        var rp1 = parseRawSignedInt(params.get("p1"));
        inpP1.value = rp1.ok ? String(rp1.val) : "33";
      }
      if (params.has("p2")) {
        var rp2 = parseRawSignedInt(params.get("p2"));
        inpP2.value = rp2.ok ? String(rp2.val) : "0";
      }
      if (params.has("p3")) {
        var rp3 = parseRawSignedInt(params.get("p3"));
        inpP3.value = rp3.ok ? String(rp3.val) : "41";
      }
    }

    function render(pushUrl) {
      var hero = heroesBySlug[selHero.value] || DATA.heroes[0];
      var tNames = hero.talents || ["Tree 1", "Tree 2", "Tree 3"];
      if (lblP1) lblP1.textContent = "Tree 1: " + tNames[0] + " (0-74)";
      if (lblP2) lblP2.textContent = "Tree 2: " + tNames[1] + " (0-74)";
      if (lblP3) lblP3.textContent = "Tree 3: " + tNames[2] + " (0-74)";

      var r1 = parseRawSignedInt(inpP1.value);
      var r2 = parseRawSignedInt(inpP2.value);
      var r3 = parseRawSignedInt(inpP3.value);
      var invalidFormat = !r1.ok || !r2.ok || !r3.ok;
      var p1 = r1.ok ? r1.val : 0;
      var p2 = r2.ok ? r2.val : 0;
      var p3 = r3.ok ? r3.val : 0;
      var negOrSingleOver = p1 < 0 || p2 < 0 || p3 < 0 || p1 > MAX_PTS || p2 > MAX_PTS || p3 > MAX_PTS;
      var total = p1 + p2 + p3;
      var rem = MAX_PTS - total;
      var over = invalidFormat || negOrSingleOver || total > MAX_PTS;

      outTotal.textContent = invalidFormat ? ("Invalid / " + MAX_PTS + " pts") : (total + " / " + MAX_PTS + " pts");
      if (invalidFormat) {
        outRem.textContent = "Enter whole numbers (0-74)";
      } else if (p1 < 0 || p2 < 0 || p3 < 0) {
        outRem.textContent = "Negative tree value not allowed";
      } else if (total > MAX_PTS || p1 > MAX_PTS || p2 > MAX_PTS || p3 > MAX_PTS) {
        outRem.textContent = "Over cap by " + Math.max(0, total - MAX_PTS) + " pts";
      } else {
        outRem.textContent = rem + " pts unspent";
      }
      outSplit.textContent = invalidFormat
        ? (tNames[0] + " — · " + tNames[1] + " — · " + tNames[2] + " —")
        : (tNames[0] + " " + p1 + " · " + tNames[1] + " " + p2 + " · " + tNames[2] + " " + p3);

      var matched = "";
      presetBtns.forEach(function (btn) {
        var k = btn.getAttribute("data-tp-preset") || "";
        var cfg = presetsById[k];
        var hit = Boolean(!over && cfg && cfg.hero === hero.slug && cfg.p1 === p1 && cfg.p2 === p2 && cfg.p3 === p3);
        if (hit) matched = k;
        btn.classList.toggle("is-active", hit);
        btn.setAttribute("aria-pressed", hit ? "true" : "false");
      });

      outAlerts.textContent = "";
      if (over) {
        var errLi = document.createElement("li");
        errLi.className = "calc-alert-err";
        if (invalidFormat || p1 < 0 || p2 < 0 || p3 < 0) {
          errLi.textContent = "Invalid Talent Input: Enter whole numbers between 0 and 74 per tree (total max 74) to enable sharing.";
        } else {
          errLi.textContent = "Budget Exceeded: Level 60 heroes cap at 74 total talent points (and 74 max in any single tree). Reduce your trees by " + Math.max(1, total - MAX_PTS) + " points to enable sharing.";
        }
        outAlerts.appendChild(errLi);
      } else if (p1 > 0 && p2 > 0 && p3 > 0) {
        var warnLi = document.createElement("li");
        warnLi.className = "calc-alert-warn";
        warnLi.textContent = "3-Way Split Warning: Splitting points across all three trees prevents reaching deep capstone nodes. Most Lv 60 builds allocate 2 trees (e.g. 33 / 0 / 41).";
        outAlerts.appendChild(warnLi);
      } else {
        var okLi = document.createElement("li");
        okLi.className = "calc-alert-ok";
        okLi.textContent = "Valid Primary Hero Plan: Remember talents apply ONLY when " + hero.name + " leads the march as Primary (inactive in Assistant slot).";
        outAlerts.appendChild(okLi);
      }

      if (outNote) {
        if (matched && presetsById[matched]) {
          outNote.textContent = presetsById[matched].note;
        } else {
          var t1Info = treesByName[tNames[0]];
          var t3Info = treesByName[tNames[2]];
          outNote.textContent = hero.name + " (" + hero.tier + "-Tier " + hero.troop + "): " +
            (t1Info ? tNames[0] + " focuses on " + t1Info.role + ". " : "") +
            (t3Info ? tNames[2] + " focuses on " + t3Info.role + "." : "");
        }
      }

      if (shareBtn) {
        shareBtn.disabled = over;
        if (over) {
          shareBtn.textContent = "Fix >74 pts to share";
          shareBtn.removeAttribute("data-state");
        } else {
          shareBtn.textContent = shareBtn.getAttribute("data-orig-label") || "Copy Share Link";
        }
      }
      if (over) {
        if (shareInput) shareInput.value = "Reduce total points to 74 or less before sharing.";
        return;
      }

      var sp = new URLSearchParams();
      if (matched) {
        sp.set("tpreset", matched);
      } else {
        sp.set("hero", hero.slug);
        sp.set("p1", String(p1));
        sp.set("p2", String(p2));
        sp.set("p3", String(p3));
      }
      var qs = sp.toString();
      var fullShare = window.location.origin + window.location.pathname + "?" + qs + "#talent-planner";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) syncUrl(qs, "#talent-planner");
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-tp-preset") || "");
        render(true);
      });
    });

    if (selHero) selHero.addEventListener("change", function () { render(true); });
    [inpP1, inpP2, inpP3].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", function () { render(true); });
      el.addEventListener("change", function () { render(true); });
    });

    if (shareBtn) {
      shareBtn.setAttribute("data-orig-label", shareBtn.textContent.trim() || "Copy Share Link");
      shareBtn.addEventListener("click", function () {
        if (shareBtn.disabled) return;
        copyTextSafely(shareInput ? shareInput.value : window.location.href, shareBtn, shareInput);
      });
    }

    applyUrlParams();
    render(false);
  }

  /* 8. Interactive Troop Training, Batch Healing & Speedup Calculator (/troops-and-speedups/#troop-calculator) */
  function initTroopSpeedupCalculator() {
    var root = document.getElementById("troop-calc-app");
    if (!root) return;

    // Verified base seconds per troop (0% speed bonus; T5/T6 excluded -> use Custom/Batch mode)
    var BASE_SEC = { 0: 0, 1: 15, 2: 30, 3: 60, 4: 80 };
    var TS_PRESETS = {
      "t4-10k-train": { mode: "training", from: 0, to: 4, count: 10000, speed: 60, sdays: 3, shours: 0, smins: 0, batch: 1000, mpk: 60, helps: 20, hmin: 1 },
      "t1-to-t4-promote": { mode: "training", from: 1, to: 4, count: 10000, speed: 60, sdays: 2, shours: 0, smins: 0, batch: 1000, mpk: 60, helps: 20, hmin: 1 },
      "pompeii-12k-heal": { mode: "healing", from: 0, to: 4, count: 12000, speed: 0, sdays: 0, shours: 0, smins: 0, batch: 1000, mpk: 60, helps: 20, hmin: 1 },
      "t5-custom-batch": { mode: "healing", from: 0, to: 4, count: 20000, speed: 0, sdays: 0, shours: 0, smins: 0, batch: 2000, mpk: 95, helps: 25, hmin: 1 }
    };

    var selMode = document.getElementById("ts-mode");
    var selFrom = document.getElementById("ts-from");
    var selTo = document.getElementById("ts-to");
    var inpCount = document.getElementById("ts-count");
    var inpSpeed = document.getElementById("ts-speed");
    var inpDays = document.getElementById("ts-sdays");
    var inpHours = document.getElementById("ts-shours");
    var inpMins = document.getElementById("ts-smins");
    var inpBatch = document.getElementById("ts-batch");
    var inpMpk = document.getElementById("ts-mpk");
    var inpHelps = document.getElementById("ts-helps");
    var inpHmin = document.getElementById("ts-hmin");

    var grpTrain = root.querySelectorAll("[data-ts-group='training']");
    var grpHeal = root.querySelectorAll("[data-ts-group='healing']");
    var outL1 = document.getElementById("ts-lbl-1");
    var outV1 = document.getElementById("ts-out-1");
    var outL2 = document.getElementById("ts-lbl-2");
    var outV2 = document.getElementById("ts-out-2");
    var outL3 = document.getElementById("ts-lbl-3");
    var outV3 = document.getElementById("ts-out-3");
    var outL4 = document.getElementById("ts-lbl-4");
    var outV4 = document.getElementById("ts-out-4");
    var outNote = document.getElementById("ts-note");
    var shareInput = document.getElementById("ts-share-url");
    var shareBtn = document.getElementById("ts-copy-link");
    var presetBtns = Array.from(root.querySelectorAll("[data-ts-preset]"));

    function fmtDurationSec(totalSec) {
      var s = Math.max(0, Math.round(totalSec));
      var d = Math.floor(s / 86400);
      var h = Math.floor((s % 86400) / 3600);
      var m = Math.floor((s % 3600) / 60);
      var remS = s % 60;
      if (d > 0) return d + "d " + h + "h " + m + "m";
      if (h > 0) return h + "h " + m + "m";
      if (m > 0) return m + "m " + remS + "s";
      return remS + "s";
    }

    function applyPreset(pid) {
      var cfg = TS_PRESETS[pid];
      if (!cfg) return;
      safeSelectByValue(selMode, cfg.mode);
      safeSelectByValue(selFrom, String(cfg.from));
      safeSelectByValue(selTo, String(cfg.to));
      inpCount.value = String(cfg.count);
      inpSpeed.value = String(cfg.speed);
      inpDays.value = String(cfg.sdays);
      inpHours.value = String(cfg.shours);
      inpMins.value = String(cfg.smins);
      inpBatch.value = String(cfg.batch);
      inpMpk.value = String(cfg.mpk);
      inpHelps.value = String(cfg.helps);
      inpHmin.value = String(cfg.hmin);
    }

    function applyUrlParams() {
      applyPreset("t4-10k-train");
      var params = new URLSearchParams(window.location.search);
      var pid = (params.get("tspreset") || "").toLowerCase().trim();
      if (pid && Object.prototype.hasOwnProperty.call(TS_PRESETS, pid)) {
        applyPreset(pid);
      }
      if (params.has("tmode")) safeSelectByValue(selMode, params.get("tmode"));
      if (params.has("from")) safeSelectByValue(selFrom, String(parseClampedInt(params.get("from"), 0, 0, 3)));
      if (params.has("to")) safeSelectByValue(selTo, String(parseClampedInt(params.get("to"), 4, 1, 4)));
      if (params.has("count")) inpCount.value = String(parseClampedInt(params.get("count"), 10000, 1, 500000));
      if (params.has("speed")) inpSpeed.value = String(parseClampedInt(params.get("speed"), 60, 0, 500));
      if (params.has("sdays")) inpDays.value = String(parseClampedInt(params.get("sdays"), 3, 0, 365));
      if (params.has("shours")) inpHours.value = String(parseClampedInt(params.get("shours"), 0, 0, 500));
      if (params.has("smins")) inpMins.value = String(parseClampedInt(params.get("smins"), 0, 0, 5000));
      if (params.has("batch")) inpBatch.value = String(parseClampedInt(params.get("batch"), 1000, 100, 50000));
      if (params.has("mpk")) inpMpk.value = String(parseClampedFloat(params.get("mpk"), 60, 0.1, 2000));
      if (params.has("helps")) inpHelps.value = String(parseClampedInt(params.get("helps"), 20, 0, 50));
      if (params.has("hmin")) inpHmin.value = String(parseClampedFloat(params.get("hmin"), 1, 0, 15));
    }

    function render(pushUrl) {
      var mode = selMode.value === "healing" ? "healing" : "training";
      grpTrain.forEach(function (el) { el.hidden = mode !== "training"; });
      grpHeal.forEach(function (el) { el.hidden = mode !== "healing"; });

      var count = parseClampedInt(inpCount.value, 10000, 1, 500000);
      var fromT = parseClampedInt(selFrom.value, 0, 0, 3);
      var toT = parseClampedInt(selTo.value, 4, 1, 4);
      if (toT <= fromT) {
        toT = Math.min(4, fromT + 1);
        selTo.value = String(toT);
      }
      var speed = parseClampedInt(inpSpeed.value, 0, 0, 500);
      var sdays = parseClampedInt(inpDays.value, 0, 0, 365);
      var shours = parseClampedInt(inpHours.value, 0, 0, 500);
      var smins = parseClampedInt(inpMins.value, 0, 0, 5000);
      var batch = parseClampedInt(inpBatch.value, 1000, 100, 50000);
      var mpk = parseClampedFloat(inpMpk.value, 60, 0.1, 2000);
      var helps = parseClampedInt(inpHelps.value, 20, 0, 50);
      var hmin = parseClampedFloat(inpHmin.value, 1, 0, 15);

      if (mode === "training") {
        var unitBase = BASE_SEC[toT] - BASE_SEC[fromT];
        // Integer-scaled arithmetic: totalSec = round(unitBase * count * 100 / (100 + speed))
        var totalBaseSec = unitBase * count;
        var actualSec = Math.round((totalBaseSec * 100) / (100 + speed));
        var unitActual = (unitBase * 100) / (100 + speed);
        var bagSec = (sdays * 86400) + (shours * 3600) + (smins * 60);
        var diffSec = actualSec - bagSec;

        outL1.textContent = fromT === 0 ? ("Base Time (T" + toT + " Fresh)") : ("Base Diff (T" + fromT + " -> T" + toT + ")");
        outV1.textContent = unitBase + "s/troop (" + unitActual.toFixed(1) + "s at +" + speed + "%)";
        outL2.textContent = "Total Training Time (" + fmtInt(count) + " Troops)";
        outV2.textContent = fmtDurationSec(actualSec) + " (" + fmtInt(Math.round(actualSec / 60)) + " min)";
        outL3.textContent = "Your Speedup Bag Total";
        outV3.textContent = fmtDurationSec(bagSec) + " (" + fmtInt(Math.round(bagSec / 60)) + " min)";
        outL4.textContent = diffSec > 0 ? "Speedup Shortage" : "Remaining Speedup Buffer";
        outV4.textContent = diffSec > 0 ? ("Short " + fmtDurationSec(diffSec)) : ("Covered (+" + fmtDurationSec(-diffSec) + " left)");
        if (outNote) {
          outNote.textContent = "Uses verified T1-T4 base training seconds (15s / 30s / 60s / 80s; upgrades take the exact difference). For T5/T6 training or Hospital healing, switch to Custom Rate & Batch Healing mode and read your exact minutes per 1,000 from your in-game Barracks or Hospital screen.";
        }
      } else {
        var fullBatches = Math.floor(count / batch);
        var remTroops = count % batch;
        var totalBatches = fullBatches + (remTroops > 0 ? 1 : 0);
        var helpCut = helps * hmin;
        // Exact integer tenths of minutes to avoid IEEE float drift
        var fullBatchMin = (mpk * batch) / 1000;
        var fullAfter = Math.max(0, fullBatchMin - helpCut);
        var remBatchMin = remTroops > 0 ? (mpk * remTroops) / 1000 : 0;
        var remAfter = remTroops > 0 ? Math.max(0, remBatchMin - helpCut) : 0;
        var batchedTotalMin = (fullBatches * fullAfter) + remAfter;
        var singleQueueMin = Math.max(0, ((mpk * count) / 1000) - helpCut);
        var savedMin = Math.max(0, singleQueueMin - batchedTotalMin);
        var savedPct = singleQueueMin > 0 ? ((savedMin / singleQueueMin) * 100) : 0;

        outL1.textContent = "Total Batches Needed";
        outV1.textContent = fmtInt(totalBatches) + " batches (" + fmtInt(batch) + "/batch)";
        outL2.textContent = "Batched Total Time (After Helps)";
        outV2.textContent = batchedTotalMin.toFixed(1) + " min (" + fmtDurationSec(batchedTotalMin * 60) + ")";
        outL3.textContent = "One Big Queue Time (1 Round Helps)";
        outV3.textContent = singleQueueMin.toFixed(1) + " min (" + fmtDurationSec(singleQueueMin * 60) + ")";
        outL4.textContent = "Time Saved by Batching";
        outV4.textContent = savedMin.toFixed(1) + " min saved (" + savedPct.toFixed(1) + "%)";
        if (outNote) {
          outNote.textContent = "Illustrative presets (12k / 20k) use a linear-duration, fixed-minute-per-help model: real savings depend on actual Alliance Helps clicked per batch and exclude wait time between help clicks. Supports decimal minutes (e.g. 60.5 min/1,000 or 0.5 min/help).";
        }
      }

      var matched = "";
      presetBtns.forEach(function (btn) {
        var k = btn.getAttribute("data-ts-preset") || "";
        var cfg = TS_PRESETS[k];
        var hit = false;
        if (cfg && cfg.mode === mode) {
          if (mode === "training") {
            hit = cfg.from === fromT && cfg.to === toT && cfg.count === count && cfg.speed === speed && cfg.sdays === sdays && cfg.shours === shours && cfg.smins === smins;
          } else {
            hit = cfg.count === count && cfg.batch === batch && cfg.mpk === mpk && cfg.helps === helps && cfg.hmin === hmin;
          }
        }
        if (hit) matched = k;
        btn.classList.toggle("is-active", hit);
        btn.setAttribute("aria-pressed", hit ? "true" : "false");
      });

      var sp = new URLSearchParams();
      if (matched) {
        sp.set("tspreset", matched);
      } else {
        sp.set("tmode", mode);
        sp.set("count", String(count));
        if (mode === "training") {
          sp.set("from", String(fromT));
          sp.set("to", String(toT));
          sp.set("speed", String(speed));
          sp.set("sdays", String(sdays));
          sp.set("shours", String(shours));
          sp.set("smins", String(smins));
        } else {
          sp.set("batch", String(batch));
          sp.set("mpk", String(mpk));
          sp.set("helps", String(helps));
          sp.set("hmin", String(hmin));
        }
      }
      var qs = sp.toString();
      var fullShare = window.location.origin + window.location.pathname + "?" + qs + "#troop-calculator";
      if (shareInput) shareInput.value = fullShare;
      if (pushUrl) syncUrl(qs, "#troop-calculator");
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-ts-preset") || "");
        render(true);
      });
    });

    [selMode, selFrom, selTo, inpCount, inpSpeed, inpDays, inpHours, inpMins, inpBatch, inpMpk, inpHelps, inpHmin].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", function () { render(true); });
      el.addEventListener("change", function () { render(true); });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyTextSafely(shareInput ? shareInput.value : window.location.href, shareBtn, shareInput);
      });
    }

    applyUrlParams();
    render(false);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterableTables();
    initLoadoutFilter();
    initSquadPlanner();
    initBeastCalculator();
    initAlloyCalculator();
    initTopCommanderCalculator();
    initTalentPlanner();
    initTroopSpeedupCalculator();
  });
})();
