/* Doomsday: Last Survivors local interactive tools — zero network calls, zero browser storage.
 * Provides:
 * 1. Safe code copy & share-link copy (clipboard -> execCommand -> "Copy manually" fallback).
 * 2. Zero-storage ?param= URL-synced filterable tables & loadout cards + Copy Filter Link.
 * 3. Interactive Squad & Beast Planner (/hero-combinations/#squad-planner) with ?preset= & conflict guards.
 * 4. Interactive Beast Trigger Chance & Tier 0-13 Fragment Calculator (/beasts/#beast-calculator) with ?bpreset=.
 * 5. Interactive Enhanced Alloy +1..+20 Budget Calculator (/equipment-and-armaments/#alloy-calculator) with ?apreset=.
 * 6. Interactive Top Commander Points Calculator (/events/#tc-calculator) with ?tcpreset= & 3M Superstar cap.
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
      sophie: "/doomsday-last-survivors/sophie-build/"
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

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterableTables();
    initLoadoutFilter();
    initSquadPlanner();
    initBeastCalculator();
    initAlloyCalculator();
    initTopCommanderCalculator();
  });
})();
