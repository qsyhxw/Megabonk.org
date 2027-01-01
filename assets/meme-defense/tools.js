/* Meme Defense local-only interactive tools (no external network, no storage).
 * 1. Clipboard copy buttons & share-link buttons with strict fallback ("Copy manually")
 * 2. Unit & Evolution searchable/filterable table with ?role=/?source=/?rarity=/?tier=/?q=/?unit= presets & hash unlock
 * 3. Traits filterable table (?cat=/?trarity=/?tq=/?trait=) + Time Chamber AFK yield calculator (?preset=/?minutes=/?vip=)
 * 4. Stat Grade (67->F) & DPS Boost Calculator (?preset=/?dmg=/?spa=/?grade=/?tmod=)
 * 5. Summon Pity & Gem Budget Calculator (?spreset=/?gems=/?tickets=/?svip=)
 */
(function () {
  "use strict";

  var TC_PRESETS = {
    "1h-f2p": { minutes: 60, vip: "standard", label: "1h Standard F2P" },
    "3h-f2p": { minutes: 180, vip: "standard", label: "3h Standard" },
    "overnight-f2p": { minutes: 480, vip: "standard", label: "8h Overnight F2P" },
    "overnight-vip": { minutes: 480, vip: "vip", label: "8h Overnight VIP" },
    "dexter-hunt": { minutes: 1440, vip: "vip", label: "24h VIP Dexter Hunt" },
    "coolkid-grind": { minutes: 4320, vip: "vip", label: "72h VIP Cool Kid Grind" }
  };

  var STAT_GRADES = {
    "67":  { dmgPct: 21.0,  cumPct: 0.15,  verified: true,  label: "67 (+20.0–22.0% DMG)" },
    "SSS": { dmgPct: 19.55, cumPct: 0.95,  verified: true,  label: "SSS (+19.2–19.9% DMG)" },
    "SS":  { dmgPct: 18.8,  cumPct: 2.00,  verified: true,  label: "SS (+18.5–19.1% DMG)" },
    "S+":  { dmgPct: 18.1,  cumPct: 3.50,  verified: true,  label: "S+ (+17.8–18.4% DMG)" },
    "S":   { dmgPct: 17.35, cumPct: 5.50,  verified: true,  label: "S (+17.0–17.7% DMG)" },
    "S-":  { dmgPct: 16.35, cumPct: 8.50,  verified: true,  label: "S- (+15.8–16.9% DMG)" },
    "A+":  { dmgPct: 15.35, cumPct: 12.00, verified: true,  label: "A+ (+14.8–15.9% DMG)" },
    "A":   { dmgPct: 13.6,  cumPct: 16.00, verified: true,  label: "A (+12.5–14.7% DMG)" },
    "A-":  { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "A- (Lower 84% band; unverified % = 0% modeled)" },
    "B+":  { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "B+ (Lower 84% band; unverified % = 0% modeled)" },
    "B":   { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "B (Lower 84% band; unverified % = 0% modeled)" },
    "B-":  { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "B- (Lower 84% band; unverified % = 0% modeled)" },
    "C+":  { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "C+ (Lower 84% band; unverified % = 0% modeled)" },
    "C":   { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "C (Lower 84% band; unverified % = 0% modeled)" },
    "C-":  { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "C- (Lower 84% band; unverified % = 0% modeled)" },
    "F":   { dmgPct: 0.0,   cumPct: 100.0, verified: false, label: "F (Lowest grade; 0% baseline)" }
  };

  var SPA_GRADES = {
    "none": { spaPct: 0.0,  label: "Base / Unverified SPA Grade (0%)" },
    "SSS":  { spaPct: 9.75, label: "SSS SPA Grade (-9.6% to -9.9% SPA, 0.80%)" },
    "67":   { spaPct: 11.0, label: "67 SPA Grade (-10.0% to -12.0% SPA, 0.15%)" }
  };

  var TRAIT_MODS = {
    "none":       { dmgPct: 0,   spaPct: 0,  label: "No Attack Trait" },
    "force3":     { dmgPct: 20,  spaPct: 0,  label: "Force III (+20% DMG)" },
    "adaptation": { dmgPct: 30,  spaPct: 10, label: "Adaptation Max (+30% DMG, -10% SPA)" },
    "knight":     { dmgPct: 135, spaPct: 10, label: "Knight (+135% DMG, -10% SPA)" },
    "emperor":    { dmgPct: 225, spaPct: 20, label: "Emperor Spaced (+225% DMG, -20% SPA)" },
    "meme-god":   { dmgPct: 300, spaPct: 5,  label: "Meme God (+300% DMG, -5% SPA)" }
  };

  var STAT_PRESETS = {
    "gowjo-up7":    { dmg: 22500, spa: 7.3,  grade: "S",   spagrade: "none", tmod: "none",     label: "Gowjo Up7 (S DMG)" },
    "raga-max":     { dmg: 45000, spa: 7.6,  grade: "SSS", spagrade: "SSS",  tmod: "meme-god", label: "Raga Max + Meme God (SSS)" },
    "67kid-up3":    { dmg: 4500,  spa: 6.27, grade: "A",   spagrade: "none", tmod: "force3",   label: "67 Kid Up3 + Force III (A)" },
    "67-target":    { dmg: 22500, spa: 7.3,  grade: "67",  spagrade: "67",   tmod: "knight",   label: "67 Ceiling + Knight" },
    "haruto-start": { dmg: 292,   spa: 7.0,  grade: "A",   spagrade: "none", tmod: "none",     label: "Round Haruto Starter (A)" }
  };

  var SUMMON_PRESETS = {
    "50pull-f2p":  { gems: 2500,  tickets: 0, vip: "standard", label: "50-Pull F2P (2,500 Gems)" },
    "50pull-vip":  { gems: 2250,  tickets: 0, vip: "vip",      label: "50-Pull VIP (2,250 Gems)" },
    "jupiter-13k": { gems: 13000, tickets: 5, vip: "standard", label: "Jupiter 13K Gems + 5 Tickets" },
    "mythic-pity": { gems: 25000, tickets: 0, vip: "standard", label: "500-Pull Mythic Pity (F2P)" }
  };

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
    } catch (_) {
      /* ignore selection failure */
    }
  }

  function execCopyFallback(text, restoreFocusEl) {
    var ta = null;
    try {
      ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      return document.execCommand("copy") === true;
    } catch (_) {
      return false;
    } finally {
      if (ta && ta.parentNode) {
        ta.parentNode.removeChild(ta);
      }
      if (restoreFocusEl && typeof restoreFocusEl.focus === "function") {
        try {
          restoreFocusEl.focus();
        } catch (_) {
          /* ignore focus restore failure */
        }
      }
    }
  }

  function setBtnState(btn, state, label) {
    var orig = btn.getAttribute("data-orig-label") || "Copy";
    btn.setAttribute("data-state", state);
    btn.textContent = label;
    window.setTimeout(function () {
      btn.removeAttribute("data-state");
      btn.textContent = orig;
    }, 2200);
  }

  function copyTextWithFallback(text, btn, fallbackSelectEl) {
    function onFail() {
      if (fallbackSelectEl) selectElementText(fallbackSelectEl);
      setBtnState(btn, "manual", "Copy manually");
    }
    function onSuccess() {
      setBtnState(btn, "copied", "Copied");
    }
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          p.then(onSuccess, function () {
            if (execCopyFallback(text, btn)) onSuccess();
            else onFail();
          });
          return;
        }
      } catch (_) {
        /* fall through to execCommand */
      }
    }
    if (execCopyFallback(text, btn)) onSuccess();
    else onFail();
  }

  function initCopyButtons() {
    var btns = document.querySelectorAll("button.copy-btn[data-copy]");
    btns.forEach(function (btn) {
      btn.setAttribute("data-orig-label", btn.textContent.trim() || "Copy");
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy") || "";
        var row = btn.closest("tr");
        var codeEl = row ? row.querySelector(".code-chip") : null;
        copyTextWithFallback(code, btn, codeEl);
      });
    });
  }

  function safeSelectOption(selectEl, value) {
    if (!selectEl || !value) return false;
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === value) {
        selectEl.value = value;
        return true;
      }
    }
    return false;
  }

  function rowText(tr) {
    var cells = tr.querySelectorAll("td");
    var parts = [];
    for (var i = 0; i < cells.length; i++) {
      parts.push((cells[i].textContent || "").trim());
    }
    return parts.join(" ").toLowerCase();
  }

  function initFilterTable() {
    var table = document.getElementById("units-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchInput = document.getElementById("filter-search");
    var tierSelect = document.getElementById("filter-tier");
    var roleSelect = document.getElementById("filter-role");
    var sourceSelect = document.getElementById("filter-source");
    var raritySelect = document.getElementById("filter-rarity");
    var resetBtn = document.getElementById("filter-reset");
    var copyLinkBtn = document.getElementById("filter-copy-link");
    var shareInput = document.getElementById("filter-share-url");
    var countEl = document.getElementById("filter-count");
    var emptyRow = document.getElementById("units-empty-row");
    var presetBtns = Array.prototype.slice.call(document.querySelectorAll(".unit-preset-btn"));

    var pinnedSlug = "";

    function syncPresetState() {
      var q = searchInput ? searchInput.value.trim() : "";
      var tier = tierSelect ? tierSelect.value : "all";
      var role = roleSelect ? roleSelect.value : "all";
      var src = sourceSelect ? sourceSelect.value : "all";
      var rar = raritySelect ? raritySelect.value : "all";
      presetBtns.forEach(function (btn) {
        var bTier = btn.getAttribute("data-tier") || "all";
        var bRole = btn.getAttribute("data-role") || "all";
        var bSrc = btn.getAttribute("data-source") || "all";
        var bRar = btn.getAttribute("data-rarity") || "all";
        var bQ = btn.getAttribute("data-q") || "";
        var match =
          !pinnedSlug &&
          tier === bTier &&
          role === bRole &&
          src === bSrc &&
          rar === bRar &&
          q.toLowerCase() === bQ.toLowerCase();
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      });
    }

    function buildFilterShareUrl() {
      var params = new URLSearchParams();
      if (pinnedSlug) params.set("unit", pinnedSlug);
      if (tierSelect && tierSelect.value !== "all") params.set("tier", tierSelect.value);
      if (roleSelect && roleSelect.value !== "all") params.set("role", roleSelect.value);
      if (raritySelect && raritySelect.value !== "all") params.set("rarity", raritySelect.value);
      if (sourceSelect && sourceSelect.value !== "all") params.set("source", sourceSelect.value);
      if (searchInput && searchInput.value.trim()) params.set("q", searchInput.value.trim());
      var qs = params.toString();
      var base = window.location.origin + window.location.pathname;
      return base + (qs ? "?" + qs : "") + "#units-table";
    }

    function applyFilter() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var tier = tierSelect ? tierSelect.value : "all";
      var role = roleSelect ? roleSelect.value : "all";
      var src = sourceSelect ? sourceSelect.value : "all";
      var rar = raritySelect ? raritySelect.value : "all";
      var shown = 0;

      rows.forEach(function (tr) {
        var slug = tr.getAttribute("data-slug") || "";
        var okSlug = !pinnedSlug || slug === pinnedSlug;
        var okTier = tier === "all" || (tr.getAttribute("data-tier") || "") === tier;
        var okRole = role === "all" || (tr.getAttribute("data-role") || "") === role;
        var okSrc = src === "all" || (tr.getAttribute("data-source") || "") === src;
        var okRar = rar === "all" || (tr.getAttribute("data-rarity") || "") === rar;
        var okQ = !q || rowText(tr).indexOf(q) !== -1;

        var vis = okSlug && okTier && okRole && okSrc && okRar && okQ;
        tr.hidden = !vis;
        if (vis) shown += 1;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " verified units";
      }
      if (shareInput) {
        shareInput.value = buildFilterShareUrl();
      }
      syncPresetState();
    }

    function resetAll() {
      pinnedSlug = "";
      if (searchInput) searchInput.value = "";
      if (tierSelect) tierSelect.value = "all";
      if (roleSelect) roleSelect.value = "all";
      if (sourceSelect) sourceSelect.value = "all";
      if (raritySelect) raritySelect.value = "all";
      applyFilter();
    }

    try {
      var params = new URLSearchParams(window.location.search);
      var pTier = params.get("tier");
      var pRole = params.get("role");
      var pSrc = params.get("source");
      var pRar = params.get("rarity");
      var pQ = params.get("q");
      var pUnit = params.get("unit") || params.get("entity");
      if (pTier) safeSelectOption(tierSelect, pTier);
      if (pRole) safeSelectOption(roleSelect, pRole);
      if (pSrc) safeSelectOption(sourceSelect, pSrc);
      if (pRar) safeSelectOption(raritySelect, pRar);
      if (pQ && searchInput) searchInput.value = pQ.slice(0, 60);
      if (pUnit) {
        var matched = rows.some(function (r) {
          return r.getAttribute("data-slug") === pUnit;
        });
        if (matched) pinnedSlug = pUnit;
      }
    } catch (_) {
      /* ignore URLSearchParams errors */
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        applyFilter();
      });
    }
    [tierSelect, roleSelect, sourceSelect, raritySelect].forEach(function (sel) {
      if (sel) sel.addEventListener("change", applyFilter);
    });
    if (resetBtn) resetBtn.addEventListener("click", resetAll);

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        pinnedSlug = "";
        if (tierSelect) tierSelect.value = "all";
        if (roleSelect) roleSelect.value = "all";
        if (sourceSelect) sourceSelect.value = "all";
        if (raritySelect) raritySelect.value = "all";
        if (searchInput) searchInput.value = "";

        var bTier = btn.getAttribute("data-tier");
        var bRole = btn.getAttribute("data-role");
        var bSrc = btn.getAttribute("data-source");
        var bRar = btn.getAttribute("data-rarity");
        var bQ = btn.getAttribute("data-q");
        if (bTier) safeSelectOption(tierSelect, bTier);
        if (bRole) safeSelectOption(roleSelect, bRole);
        if (bSrc) safeSelectOption(sourceSelect, bSrc);
        if (bRar) safeSelectOption(raritySelect, bRar);
        if (bQ && searchInput) searchInput.value = bQ;
        applyFilter();
      });
    });

    if (copyLinkBtn) {
      copyLinkBtn.setAttribute("data-orig-label", copyLinkBtn.textContent.trim() || "Copy Filter Link");
      copyLinkBtn.addEventListener("click", function () {
        var shareUrl = buildFilterShareUrl();
        if (shareInput) shareInput.value = shareUrl;
        copyTextWithFallback(shareUrl, copyLinkBtn, shareInput);
      });
    }

    function unlockHashTarget() {
      var hash = window.location.hash ? window.location.hash.slice(1) : "";
      if (!hash) return;
      var target = document.getElementById(hash);
      if (!target) return;
      if (target.tagName === "TR" && target.hidden) {
        resetAll();
      }
      rows.forEach(function (r) { r.classList.remove("is-highlighted"); });
      if (target.tagName === "TR") {
        target.classList.add("is-highlighted");
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    applyFilter();
    unlockHashTarget();
    window.addEventListener("hashchange", unlockHashTarget);
  }

  function initTraitsFilter() {
    var table = document.getElementById("traits-data-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-trait]"));
    var searchInput = document.getElementById("trait-search");
    var catSelect = document.getElementById("trait-cat");
    var rarSelect = document.getElementById("trait-rarity");
    var resetBtn = document.getElementById("trait-reset");
    var copyLinkBtn = document.getElementById("trait-copy-link");
    var shareInput = document.getElementById("trait-share-url");
    var countEl = document.getElementById("trait-count");
    var emptyRow = document.getElementById("traits-empty-row");
    var presetBtns = Array.prototype.slice.call(document.querySelectorAll(".trait-preset-btn"));

    function buildTraitShareUrl() {
      var params = new URLSearchParams();
      if (catSelect && catSelect.value !== "all") params.set("cat", catSelect.value);
      if (rarSelect && rarSelect.value !== "all") params.set("trarity", rarSelect.value);
      if (searchInput && searchInput.value.trim()) params.set("tq", searchInput.value.trim());
      var qs = params.toString();
      return window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#traits-table";
    }

    function syncPresetBtns() {
      var cat = catSelect ? catSelect.value : "all";
      var rar = rarSelect ? rarSelect.value : "all";
      var q = searchInput ? searchInput.value.trim() : "";
      presetBtns.forEach(function (btn) {
        var bCat = btn.getAttribute("data-cat") || "all";
        var bRar = btn.getAttribute("data-trarity") || "all";
        var match = cat === bCat && rar === bRar && q === "";
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      });
    }

    function applyTraitFilter() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var cat = catSelect ? catSelect.value : "all";
      var rar = rarSelect ? rarSelect.value : "all";
      var shown = 0;

      rows.forEach(function (tr) {
        var okCat = cat === "all" || (tr.getAttribute("data-cat") || "") === cat;
        var okRar = rar === "all" || (tr.getAttribute("data-trarity") || "") === rar;
        var okQ = !q || rowText(tr).indexOf(q) !== -1;
        var vis = okCat && okRar && okQ;
        tr.hidden = !vis;
        if (vis) shown += 1;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " core Mythical & Legendary traits";
      }
      if (shareInput) shareInput.value = buildTraitShareUrl();
      syncPresetBtns();
    }

    function resetTraits() {
      if (searchInput) searchInput.value = "";
      if (catSelect) catSelect.value = "all";
      if (rarSelect) rarSelect.value = "all";
      applyTraitFilter();
    }

    var highlightTrait = "";
    try {
      var params = new URLSearchParams(window.location.search);
      var pCat = params.get("cat");
      var pRar = params.get("trarity");
      var pQ = params.get("tq");
      var pTrait = params.get("trait");
      if (pCat) safeSelectOption(catSelect, pCat);
      if (pRar) safeSelectOption(rarSelect, pRar);
      if (pQ && searchInput) searchInput.value = pQ.slice(0, 50);
      if (pTrait) highlightTrait = pTrait;
    } catch (_) {
      /* ignore URLSearchParams errors */
    }

    if (searchInput) searchInput.addEventListener("input", applyTraitFilter);
    [catSelect, rarSelect].forEach(function (sel) {
      if (sel) sel.addEventListener("change", applyTraitFilter);
    });
    if (resetBtn) resetBtn.addEventListener("click", resetTraits);

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (searchInput) searchInput.value = "";
        if (catSelect) catSelect.value = "all";
        if (rarSelect) rarSelect.value = "all";
        var bCat = btn.getAttribute("data-cat");
        var bRar = btn.getAttribute("data-trarity");
        if (bCat) safeSelectOption(catSelect, bCat);
        if (bRar) safeSelectOption(rarSelect, bRar);
        applyTraitFilter();
      });
    });

    if (copyLinkBtn) {
      copyLinkBtn.setAttribute("data-orig-label", copyLinkBtn.textContent.trim() || "Copy Trait Filter Link");
      copyLinkBtn.addEventListener("click", function () {
        var url = buildTraitShareUrl();
        if (shareInput) shareInput.value = url;
        copyTextWithFallback(url, copyLinkBtn, shareInput);
      });
    }

    applyTraitFilter();

    if (highlightTrait) {
      rows.forEach(function (tr) {
        if (tr.getAttribute("data-trait") === highlightTrait) {
          if (tr.hidden) resetTraits();
          tr.classList.add("is-highlighted");
          tr.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      });
    }

    window.addEventListener("hashchange", function () {
      var hash = window.location.hash ? window.location.hash.slice(1) : "";
      if (!hash) return;
      var target = document.getElementById(hash);
      if (target && target.tagName === "TR") {
        if (target.hidden) resetTraits();
        rows.forEach(function (r) { r.classList.remove("is-highlighted"); });
        target.classList.add("is-highlighted");
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  }

  function initTierAnchorHighlight() {
    var chips = document.querySelectorAll(".tier-chip[href^='#']");
    if (!chips.length) return;
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var id = chip.getAttribute("href").slice(1);
        var el = document.getElementById(id);
        if (!el) return;
        document.querySelectorAll(".is-highlighted").forEach(function (n) {
          n.classList.remove("is-highlighted");
        });
        el.classList.add("is-highlighted");
      });
    });
  }

  function initTimeChamberCalc() {
    var form = document.getElementById("tc-calc-form");
    if (!form) return;
    var minsInput = document.getElementById("tc-minutes");
    var vipSelect = document.getElementById("tc-vip");
    var outDrops = document.getElementById("tc-out-drops");
    var outGems = document.getElementById("tc-out-gems");
    var outCubes = document.getElementById("tc-out-cubes");
    var outShards = document.getElementById("tc-out-shards");
    var outDexter = document.getElementById("tc-out-dexter");
    var outCool = document.getElementById("tc-out-cool");
    var outNote = document.getElementById("tc-out-note");
    var presetBtns = Array.prototype.slice.call(document.querySelectorAll(".tc-preset-btn[data-preset]"));
    var copyCalcBtn = document.getElementById("tc-copy-link");
    var shareCalcInput = document.getElementById("tc-share-url");
    var activePresetKey = "";

    function fmtExactBp(drops, rateBp) {
      var total = drops * rateBp;
      var whole = Math.floor(total / 10000);
      var rem = total % 10000;
      var frac = String(rem).padStart(4, "0").replace(/0+$/, "");
      if (frac.length < 2) frac = frac.padEnd(2, "0");
      return whole.toLocaleString("en-US") + "." + frac;
    }

    function syncPresetButtons(clamped, vipVal) {
      activePresetKey = "";
      presetBtns.forEach(function (btn) {
        var key = btn.getAttribute("data-preset") || "";
        var cfg = Object.prototype.hasOwnProperty.call(TC_PRESETS, key) ? TC_PRESETS[key] : null;
        var match = Boolean(cfg && cfg.minutes === clamped && cfg.vip === vipVal);
        if (match) activePresetKey = key;
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      });
    }

    function buildCalcShareUrl(clamped, vipVal) {
      var params = new URLSearchParams();
      if (activePresetKey) {
        params.set("preset", activePresetKey);
      } else {
        params.set("minutes", String(clamped));
        params.set("vip", vipVal);
      }
      return window.location.origin + window.location.pathname + "?" + params.toString() + "#time-chamber";
    }

    function getClampedMinutes() {
      var raw = NaN;
      if (minsInput) {
        var strVal = String(minsInput.value || "").trim();
        if (strVal !== "") {
          if (typeof minsInput.valueAsNumber === "number" && Number.isFinite(minsInput.valueAsNumber)) {
            raw = Math.trunc(minsInput.valueAsNumber);
          } else {
            var parsed = Number(strVal);
            if (Number.isFinite(parsed)) raw = Math.trunc(parsed);
          }
        }
      }
      if (!Number.isFinite(raw)) raw = 60;
      return Math.max(3, Math.min(43200, raw));
    }

    function update() {
      var clamped = getClampedMinutes();
      var vipVal = vipSelect && vipSelect.value === "vip" ? "vip" : "standard";
      var isVip = vipVal === "vip";
      var drops = Math.floor(clamped / 3);
      var baseGems = drops * 10;
      var bonusGems = drops * 3;
      var cubeRateBp = isVip ? 625 : 500;
      var shardRateBp = isVip ? 375 : 300;
      var pDex = isVip ? 1 / 10000 : 1 / 12500;
      var pCool = isVip ? 1 / 80000 : 1 / 100000;
      var probDexPct = (1 - Math.pow(1 - pDex, drops)) * 100;
      var probCoolPct = (1 - Math.pow(1 - pCool, drops)) * 100;

      if (outDrops) outDrops.textContent = drops.toLocaleString("en-US");
      if (outGems) outGems.textContent = baseGems.toLocaleString("en-US") + " (+" + bonusGems.toLocaleString("en-US") + ")";
      if (outCubes) outCubes.textContent = fmtExactBp(drops, cubeRateBp);
      if (outShards) outShards.textContent = fmtExactBp(drops, shardRateBp);
      if (outDexter) outDexter.textContent = probDexPct.toFixed(2) + "%";
      if (outCool) outCool.textContent = probCoolPct.toFixed(3) + "%";
      syncPresetButtons(clamped, vipVal);
      if (shareCalcInput) {
        shareCalcInput.value = buildCalcShareUrl(clamped, vipVal);
      }
      if (outNote) {
        var presetLabel = activePresetKey && TC_PRESETS[activePresetKey] ? " [" + TC_PRESETS[activePresetKey].label + "]" : "";
        outNote.textContent =
          "Calculated for " + clamped.toLocaleString("en-US") + " min" + presetLabel + " (" +
          drops.toLocaleString("en-US") + " drops, " +
          (isVip ? "VIP +25% luck" : "Standard non-VIP") +
          "). Model assumes fixed, independent 3-minute launch-week rates (Dec 23, 2026); Cool Kid odds apply only while limited stock remains.";
      }
    }

    try {
      var params = new URLSearchParams(window.location.search);
      var pPreset = params.get("preset");
      if (pPreset && Object.prototype.hasOwnProperty.call(TC_PRESETS, pPreset)) {
        var cfg = TC_PRESETS[pPreset];
        if (minsInput) minsInput.value = String(cfg.minutes);
        safeSelectOption(vipSelect, cfg.vip);
      }
      var pMins = params.get("minutes");
      if (pMins !== null && pMins !== "" && /^-?\d+(\.\d+)?$/.test(pMins.trim())) {
        var num = Math.trunc(Number(pMins.trim()));
        if (Number.isFinite(num) && minsInput) {
          minsInput.value = String(Math.max(3, Math.min(43200, num)));
        }
      }
      var pVip = params.get("vip");
      if (pVip === "vip" || pVip === "standard") {
        safeSelectOption(vipSelect, pVip);
      }
    } catch (_) {
      /* ignore URLSearchParams errors */
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-preset") || "";
        if (!Object.prototype.hasOwnProperty.call(TC_PRESETS, key)) return;
        var cfg = TC_PRESETS[key];
        if (minsInput) minsInput.value = String(cfg.minutes);
        safeSelectOption(vipSelect, cfg.vip);
        update();
      });
    });

    if (copyCalcBtn) {
      copyCalcBtn.setAttribute("data-orig-label", copyCalcBtn.textContent.trim() || "Copy Preset Link");
      copyCalcBtn.addEventListener("click", function () {
        var clamped = getClampedMinutes();
        var vipVal = vipSelect && vipSelect.value === "vip" ? "vip" : "standard";
        var shareUrl = buildCalcShareUrl(clamped, vipVal);
        if (shareCalcInput) shareCalcInput.value = shareUrl;
        copyTextWithFallback(shareUrl, copyCalcBtn, shareCalcInput);
      });
    }

    if (minsInput) minsInput.addEventListener("input", update);
    if (vipSelect) vipSelect.addEventListener("change", update);
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      update();
    });
    update();
  }

  function initStatGradeCalc() {
    var form = document.getElementById("stat-calc-form");
    if (!form) return;
    var dmgInput = document.getElementById("stat-dmg");
    var spaInput = document.getElementById("stat-spa");
    var gradeSelect = document.getElementById("stat-grade");
    var spaGradeSelect = document.getElementById("stat-spagrade");
    var tmodSelect = document.getElementById("stat-tmod");
    var outBaseDps = document.getElementById("stat-out-basedps");
    var outDmg = document.getElementById("stat-out-dmg");
    var outSpa = document.getElementById("stat-out-spa");
    var outDps = document.getElementById("stat-out-dps");
    var outGain = document.getElementById("stat-out-gain");
    var outOdds = document.getElementById("stat-out-odds");
    var outNote = document.getElementById("stat-out-note");
    var presetBtns = Array.prototype.slice.call(document.querySelectorAll(".stat-preset-btn[data-preset]"));
    var copyBtn = document.getElementById("stat-copy-link");
    var shareInput = document.getElementById("stat-share-url");
    var activePreset = "";

    function parsePos(el, fallback, minV, maxV) {
      var n = el ? Number(String(el.value || "").trim()) : NaN;
      if (!Number.isFinite(n) || n <= 0) n = fallback;
      return Math.max(minV, Math.min(maxV, n));
    }

    function syncPresets(dmg, spa, grade, spagrade, tmod) {
      activePreset = "";
      presetBtns.forEach(function (btn) {
        var key = btn.getAttribute("data-preset") || "";
        var cfg = Object.prototype.hasOwnProperty.call(STAT_PRESETS, key) ? STAT_PRESETS[key] : null;
        var match = Boolean(
          cfg &&
          Math.abs(cfg.dmg - dmg) < 0.01 &&
          Math.abs(cfg.spa - spa) < 0.01 &&
          cfg.grade === grade &&
          cfg.spagrade === spagrade &&
          cfg.tmod === tmod
        );
        if (match) activePreset = key;
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      });
    }

    function buildShareUrl(dmg, spa, grade, spagrade, tmod) {
      var params = new URLSearchParams();
      if (activePreset) {
        params.set("preset", activePreset);
      } else {
        params.set("dmg", String(dmg));
        params.set("spa", String(spa));
        params.set("grade", grade);
        if (spagrade !== "none") params.set("spagrade", spagrade);
        params.set("tmod", tmod);
      }
      return window.location.origin + window.location.pathname + "?" + params.toString() + "#stat-calc";
    }

    function update() {
      var dmg = parsePos(dmgInput, 22500, 1, 10000000);
      var spa = parsePos(spaInput, 7.3, 0.2, 60);
      var gradeKey = gradeSelect && Object.prototype.hasOwnProperty.call(STAT_GRADES, gradeSelect.value) ? gradeSelect.value : "S";
      var spaKey = spaGradeSelect && Object.prototype.hasOwnProperty.call(SPA_GRADES, spaGradeSelect.value) ? spaGradeSelect.value : "none";
      var tmodKey = tmodSelect && Object.prototype.hasOwnProperty.call(TRAIT_MODS, tmodSelect.value) ? tmodSelect.value : "none";
      var gCfg = STAT_GRADES[gradeKey];
      var sCfg = SPA_GRADES[spaKey];
      var tCfg = TRAIT_MODS[tmodKey];

      var baseDps = dmg / spa;
      // Separate Damage grade and verified SPA grade rolls layered multiplicatively with Attack trait
      var effDmg = dmg * (1 + gCfg.dmgPct / 100) * (1 + tCfg.dmgPct / 100);
      var effSpa = Math.max(0.2, spa * (1 - sCfg.spaPct / 100) * (1 - tCfg.spaPct / 100));
      var finalDps = effDmg / effSpa;
      var gainPct = ((finalDps / baseDps) - 1) * 100;

      var oddsText = gCfg.verified
        ? gCfg.cumPct.toFixed(2) + "% (~" + Math.round(100 / gCfg.cumPct).toLocaleString("en-US") + " cubes avg)"
        : "Lower 84% band";

      if (outBaseDps) outBaseDps.textContent = Math.round(baseDps).toLocaleString("en-US");
      if (outDmg) outDmg.textContent = Math.round(effDmg).toLocaleString("en-US");
      if (outSpa) outSpa.textContent = effSpa.toFixed(2) + "s";
      if (outDps) outDps.textContent = Math.round(finalDps).toLocaleString("en-US");
      if (outGain) outGain.textContent = "+" + gainPct.toFixed(1) + "%";
      if (outOdds) outOdds.textContent = oddsText;

      syncPresets(dmg, spa, gradeKey, spaKey, tmodKey);
      if (shareInput) shareInput.value = buildShareUrl(dmg, spa, gradeKey, spaKey, tmodKey);
      if (outNote) {
        outNote.textContent =
          "Formula: DPS = Damage / SPA using DMG Grade " + gCfg.label + " + " + sCfg.label + " + " + tCfg.label +
          ". Damage and SPA roll independently; A- through F bonuses are not published so they model at 0% baseline.";
      }
    }

    try {
      var params = new URLSearchParams(window.location.search);
      var pPreset = params.get("preset");
      if (pPreset && Object.prototype.hasOwnProperty.call(STAT_PRESETS, pPreset)) {
        var cfg = STAT_PRESETS[pPreset];
        if (dmgInput) dmgInput.value = String(cfg.dmg);
        if (spaInput) spaInput.value = String(cfg.spa);
        safeSelectOption(gradeSelect, cfg.grade);
        safeSelectOption(spaGradeSelect, cfg.spagrade);
        safeSelectOption(tmodSelect, cfg.tmod);
      }
      var pDmg = params.get("dmg");
      if (pDmg !== null && /^\d+(\.\d+)?$/.test(pDmg.trim()) && dmgInput) {
        dmgInput.value = String(Math.max(1, Math.min(10000000, Number(pDmg.trim()))));
      }
      var pSpa = params.get("spa");
      if (pSpa !== null && /^\d+(\.\d+)?$/.test(pSpa.trim()) && spaInput) {
        spaInput.value = String(Math.max(0.2, Math.min(60, Number(pSpa.trim()))));
      }
      var pGrade = params.get("grade");
      if (pGrade) safeSelectOption(gradeSelect, pGrade);
      var pSpaGrade = params.get("spagrade");
      if (pSpaGrade) safeSelectOption(spaGradeSelect, pSpaGrade);
      var pTmod = params.get("tmod");
      if (pTmod) safeSelectOption(tmodSelect, pTmod);
    } catch (_) {
      /* ignore URLSearchParams errors */
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-preset") || "";
        if (!Object.prototype.hasOwnProperty.call(STAT_PRESETS, key)) return;
        var cfg = STAT_PRESETS[key];
        if (dmgInput) dmgInput.value = String(cfg.dmg);
        if (spaInput) spaInput.value = String(cfg.spa);
        safeSelectOption(gradeSelect, cfg.grade);
        safeSelectOption(spaGradeSelect, cfg.spagrade);
        safeSelectOption(tmodSelect, cfg.tmod);
        update();
      });
    });

    if (copyBtn) {
      copyBtn.setAttribute("data-orig-label", copyBtn.textContent.trim() || "Copy Calc Link");
      copyBtn.addEventListener("click", function () {
        var dmg = parsePos(dmgInput, 22500, 1, 10000000);
        var spa = parsePos(spaInput, 7.3, 0.2, 60);
        var gradeKey = gradeSelect && Object.prototype.hasOwnProperty.call(STAT_GRADES, gradeSelect.value) ? gradeSelect.value : "S";
        var spaKey = spaGradeSelect && Object.prototype.hasOwnProperty.call(SPA_GRADES, spaGradeSelect.value) ? spaGradeSelect.value : "none";
        var tmodKey = tmodSelect && Object.prototype.hasOwnProperty.call(TRAIT_MODS, tmodSelect.value) ? tmodSelect.value : "none";
        var url = buildShareUrl(dmg, spa, gradeKey, spaKey, tmodKey);
        if (shareInput) shareInput.value = url;
        copyTextWithFallback(url, copyBtn, shareInput);
      });
    }

    [dmgInput, spaInput].forEach(function (el) {
      if (el) el.addEventListener("input", update);
    });
    [gradeSelect, spaGradeSelect, tmodSelect].forEach(function (el) {
      if (el) el.addEventListener("change", update);
    });
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      update();
    });
    update();
  }

  function initSummonCalc() {
    var form = document.getElementById("summon-calc-form");
    if (!form) return;
    var gemsInput = document.getElementById("sum-gems");
    var ticketsInput = document.getElementById("sum-tickets");
    var vipSelect = document.getElementById("sum-vip");
    var outPulls = document.getElementById("sum-out-pulls");
    var outLeft = document.getElementById("sum-out-left");
    var outLeg = document.getElementById("sum-out-leg");
    var outMyth = document.getElementById("sum-out-myth");
    var outMythOdds = document.getElementById("sum-out-mythodds");
    var outGold = document.getElementById("sum-out-gold");
    var outNote = document.getElementById("sum-out-note");
    var presetBtns = Array.prototype.slice.call(document.querySelectorAll(".summon-preset-btn[data-spreset]"));
    var copyBtn = document.getElementById("summon-copy-link");
    var shareInput = document.getElementById("summon-share-url");
    var activePreset = "";

    function parseNonNeg(el, fallback, maxV) {
      var n = el ? Math.trunc(Number(String(el.value || "").trim())) : NaN;
      if (!Number.isFinite(n) || n < 0) n = fallback;
      return Math.max(0, Math.min(maxV, n));
    }

    function syncPresets(gems, tickets, vipVal) {
      activePreset = "";
      presetBtns.forEach(function (btn) {
        var key = btn.getAttribute("data-spreset") || "";
        var cfg = Object.prototype.hasOwnProperty.call(SUMMON_PRESETS, key) ? SUMMON_PRESETS[key] : null;
        var match = Boolean(cfg && cfg.gems === gems && cfg.tickets === tickets && cfg.vip === vipVal);
        if (match) activePreset = key;
        btn.classList.toggle("is-active", match);
        btn.setAttribute("aria-pressed", match ? "true" : "false");
      });
    }

    function buildShareUrl(gems, tickets, vipVal) {
      var params = new URLSearchParams();
      if (activePreset) {
        params.set("spreset", activePreset);
      } else {
        params.set("gems", String(gems));
        params.set("tickets", String(tickets));
        params.set("svip", vipVal);
      }
      return window.location.origin + window.location.pathname + "?" + params.toString() + "#summon-calc";
    }

    function update() {
      var gems = parseNonNeg(gemsInput, 2500, 5000000);
      var tickets = parseNonNeg(ticketsInput, 0, 10000);
      var vipVal = vipSelect && vipSelect.value === "vip" ? "vip" : "standard";
      var cost = vipVal === "vip" ? 45 : 50;
      var gemPulls = Math.floor(gems / cost);
      var leftover = gems % cost;
      var totalPulls = gemPulls + tickets;

      var legPity = Math.floor(totalPulls / 50);
      var legPct = Math.min(100, (totalPulls / 50) * 100);
      var mythPity = Math.floor(totalPulls / 500);
      var mythPct = Math.min(100, (totalPulls / 500) * 100);
      var mythChance = (1 - Math.pow(399 / 400, totalPulls)) * 100;
      // Expected Gold selling ~2/3 Rare (50G) and ~1/3 Epic (200G): ~97.35 Gold/pull
      var estGold = Math.round(totalPulls * (0.667 * 50 + 0.32 * 200));

      if (outPulls) outPulls.textContent = totalPulls.toLocaleString("en-US");
      if (outLeft) outLeft.textContent = leftover.toLocaleString("en-US") + " Gems";
      if (outLeg) outLeg.textContent = legPity >= 1 ? legPity + "x (" + totalPulls + "/50)" : legPct.toFixed(0) + "% (" + totalPulls + "/50)";
      if (outMyth) outMyth.textContent = mythPity >= 1 ? mythPity + "x (" + totalPulls + "/500)" : mythPct.toFixed(1) + "% (" + totalPulls + "/500)";
      if (outMythOdds) outMythOdds.textContent = mythChance.toFixed(1) + "%";
      if (outGold) outGold.textContent = "~" + estGold.toLocaleString("en-US") + " Gold";

      syncPresets(gems, tickets, vipVal);
      if (shareInput) shareInput.value = buildShareUrl(gems, tickets, vipVal);
      if (outNote) {
        outNote.textContent =
          "Calculated at " + cost + " Gems/pull (" + (vipVal === "vip" ? "VIP 10% discount" : "Standard F2P") +
          ") + " + tickets.toLocaleString("en-US") + " Summon Tickets. Gold return models 66.7% Rare (50G) + 32.0% Epic (200G) = ~97.35 Gold/pull; community-reported pity (~50 Legendary / ~500 Mythical) and ~1/400 raw Mythical odds.";
      }
    }

    try {
      var params = new URLSearchParams(window.location.search);
      var pPreset = params.get("spreset");
      if (pPreset && Object.prototype.hasOwnProperty.call(SUMMON_PRESETS, pPreset)) {
        var cfg = SUMMON_PRESETS[pPreset];
        if (gemsInput) gemsInput.value = String(cfg.gems);
        if (ticketsInput) ticketsInput.value = String(cfg.tickets);
        safeSelectOption(vipSelect, cfg.vip);
      }
      var pGems = params.get("gems");
      if (pGems !== null && /^\d+$/.test(pGems.trim()) && gemsInput) {
        gemsInput.value = String(Math.min(5000000, Number(pGems.trim())));
      }
      var pTickets = params.get("tickets");
      if (pTickets !== null && /^\d+$/.test(pTickets.trim()) && ticketsInput) {
        ticketsInput.value = String(Math.min(10000, Number(pTickets.trim())));
      }
      var pVip = params.get("svip");
      if (pVip === "vip" || pVip === "standard") safeSelectOption(vipSelect, pVip);
    } catch (_) {
      /* ignore URLSearchParams errors */
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-spreset") || "";
        if (!Object.prototype.hasOwnProperty.call(SUMMON_PRESETS, key)) return;
        var cfg = SUMMON_PRESETS[key];
        if (gemsInput) gemsInput.value = String(cfg.gems);
        if (ticketsInput) ticketsInput.value = String(cfg.tickets);
        safeSelectOption(vipSelect, cfg.vip);
        update();
      });
    });

    if (copyBtn) {
      copyBtn.setAttribute("data-orig-label", copyBtn.textContent.trim() || "Copy Budget Link");
      copyBtn.addEventListener("click", function () {
        var gems = parseNonNeg(gemsInput, 2500, 5000000);
        var tickets = parseNonNeg(ticketsInput, 0, 10000);
        var vipVal = vipSelect && vipSelect.value === "vip" ? "vip" : "standard";
        var url = buildShareUrl(gems, tickets, vipVal);
        if (shareInput) shareInput.value = url;
        copyTextWithFallback(url, copyBtn, shareInput);
      });
    }

    [gemsInput, ticketsInput].forEach(function (el) {
      if (el) el.addEventListener("input", update);
    });
    if (vipSelect) vipSelect.addEventListener("change", update);
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      update();
    });
    update();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterTable();
    initTraitsFilter();
    initTierAnchorHighlight();
    initTimeChamberCalc();
    initStatGradeCalc();
    initSummonCalc();
  });
})();
