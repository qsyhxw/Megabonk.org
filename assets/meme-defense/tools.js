/* Meme Defense local-only interactive tools (no external network, no storage).
 * 1. Clipboard copy buttons & share-link buttons with strict fallback ("Copy manually")
 * 2. Unit & Evolution searchable/filterable table with ?role=/?source=/?rarity=/?tier=/?q=/?unit= presets & hash unlock
 * 3. Time Chamber AFK yield & drop-rate calculator with ?preset=/?minutes=/?vip= & ?trait= row highlight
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

    function rowText(tr) {
      var cells = tr.querySelectorAll("td");
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || "").trim());
      }
      return parts.join(" ").toLowerCase();
    }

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

    // Parse query params safely without CSS selector interpolation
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

    // Hash anchor unlock for hidden rows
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
      // Exact rational value = (drops * rateBp) / 10000 with no IEEE-754 error.
      // Formats up to 4 decimals, keeping at least 2 decimals (e.g. 0.0625, 0.0375, 3.00, 3.75).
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

      // Exact integer drop count: 1 drop every 3 full minutes
      var drops = Math.floor(clamped / 3);

      // Guaranteed base gems: launch UI shows 10 Gems base payout per drop; table row lists Gems x3 100%
      var baseGems = drops * 10;
      var bonusGems = drops * 3;

      // Exact rational basis points (over 10,000):
      // Standard: Stat Cube 5.00% (500), Trait Shard 3.00% (300)
      // VIP (+25% luck): Stat Cube 6.25% (625), Trait Shard 3.75% (375)
      var cubeRateBp = isVip ? 625 : 500;
      var shardRateBp = isVip ? 375 : 300;

      // Cumulative independent-roll odds P(>=1) = 1 - (1 - p)^drops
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

    // Apply URL query parameters safely (?preset=, ?minutes=, ?vip=, ?trait=)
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
      var pTrait = params.get("trait");
      if (pTrait) {
        var traitRows = document.querySelectorAll("tr[data-trait]");
        traitRows.forEach(function (tr) {
          if (tr.getAttribute("data-trait") === pTrait) {
            tr.classList.add("is-highlighted");
            tr.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        });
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

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterTable();
    initTierAnchorHighlight();
    initTimeChamberCalc();
  });
})();
