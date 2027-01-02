/* Anime Pixel Survivors — zero-storage interactive tools (single-source DOM attrs, URL-param shareable, no localStorage, no network) */
(function () {
  "use strict";

  function safeSetSelect(selectEl, value, fallback) {
    if (!selectEl) return fallback;
    var target = value == null ? "" : String(value);
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === target) {
        selectEl.value = target;
        return target;
      }
    }
    selectEl.value = fallback;
    return fallback;
  }

  var MAX_SAFE_ATTR = 1000000000;

  function readStrictIntAttr(el, attr) {
    if (!el) return null;
    var raw = el.getAttribute(attr);
    if (raw === null || raw === undefined) return null;
    var trimmed = String(raw).trim();
    if (!/^\d+$/.test(trimmed) || trimmed.length > 10) return null;
    var v = Number(trimmed);
    if (!isFinite(v) || Math.floor(v) !== v || v < 0 || v > MAX_SAFE_ATTR) return null;
    if (typeof Number.isSafeInteger === "function" && !Number.isSafeInteger(v)) return null;
    return v;
  }

  function mergeReplaceUrl(updates, keepHash) {
    try {
      var params = new URLSearchParams(window.location.search);
      var keys = Object.keys(updates);
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        var val = updates[k];
        if (val === null || val === undefined || val === "") {
          params.delete(k);
        } else {
          params.set(k, String(val));
        }
      }
      var qs = params.toString();
      var hash = keepHash ? (window.location.hash || "") : "";
      window.history.replaceState(null, "", window.location.pathname + (qs ? "?" + qs : "") + hash);
    } catch (_err) {
      /* ignore in sandboxed contexts */
    }
  }

  function copyText(text, statusEl) {
    function setMsg(msg) {
      if (statusEl) statusEl.textContent = msg;
    }
    function fallbackExec() {
      try {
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
        } catch (_err) {
          ok = false;
        }
        document.body.removeChild(ta);
        if (ok) {
          setMsg("Copied to clipboard.");
        } else {
          setMsg("Copy manually: " + text);
        }
      } catch (_err2) {
        setMsg("Copy manually: " + text);
      }
    }

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          p.then(
            function () {
              setMsg("Copied to clipboard.");
            },
            function () {
              fallbackExec();
            }
          );
          return;
        }
      } catch (_syncErr) {
        fallbackExec();
        return;
      }
    }
    fallbackExec();
  }

  function initActiveCodeCopy() {
    var btns = document.querySelectorAll("[data-copy-code]");
    for (var i = 0; i < btns.length; i++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var code = btn.getAttribute("data-copy-code") || "";
          var statusEl = document.getElementById("codes-copy-status");
          copyText(code, statusEl);
        });
      })(btns[i]);
    }
  }

  /* 1. Codes Page: Fake & Wrong-Game Code Checker + Table Filter */
  function initCodeChecker() {
    var root = document.getElementById("aps-code-checker");
    if (!root) return;

    var inputEl = document.getElementById("aps-code-input");
    var catEl = document.getElementById("aps-wrong-cat");
    var checkBtn = document.getElementById("aps-code-check-btn");
    var resetBtn = document.getElementById("aps-code-reset-btn");
    var shareBtn = document.getElementById("aps-code-share-btn");
    var shareStatus = document.getElementById("aps-code-share-status");
    var outBadge = document.getElementById("aps-check-verdict");
    var outGame = document.getElementById("aps-check-game");
    var outDetail = document.getElementById("aps-check-detail");
    var countEl = document.getElementById("aps-wrong-count");
    var emptyRow = document.getElementById("aps-wrong-empty");
    var rows = Array.prototype.slice.call(document.querySelectorAll("#aps-wrong-tbody tr[data-code]"));

    var catalog = {};
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      catalog[(r.getAttribute("data-code") || "").toUpperCase()] = {
        code: r.getAttribute("data-code") || "",
        game: r.getAttribute("data-game") || "",
        cat: r.getAttribute("data-cat") || "",
        why: r.getAttribute("data-why") || ""
      };
    }

    var activeCodes = {};
    var activeNodes = document.querySelectorAll("[data-active-code]");
    for (var a = 0; a < activeNodes.length; a++) {
      var ac = (activeNodes[a].getAttribute("data-active-code") || "").toUpperCase();
      if (ac) {
        activeCodes[ac] = activeNodes[a].getAttribute("data-active-reward") || "Active reward";
      }
    }

    function buildUrl() {
      var params = new URLSearchParams(window.location.search);
      var codeVal = (inputEl.value || "").trim().toUpperCase();
      var catVal = catEl ? catEl.value : "all";
      if (codeVal) {
        params.set("code", codeVal);
      } else {
        params.delete("code");
      }
      if (catVal && catVal !== "all") {
        params.set("cat", catVal);
      } else {
        params.delete("cat");
      }
      var qs = params.toString();
      return window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#code-checker";
    }

    function syncUrl() {
      var codeVal = (inputEl.value || "").trim().toUpperCase();
      var catVal = catEl ? catEl.value : "all";
      mergeReplaceUrl(
        {
          code: codeVal || null,
          cat: catVal && catVal !== "all" ? catVal : null
        },
        true
      );
    }

    function filterTable() {
      var catVal = catEl ? catEl.value : "all";
      var q = (inputEl.value || "").trim().toLowerCase();
      var visible = 0;
      for (var j = 0; j < rows.length; j++) {
        var row = rows[j];
        var rowCat = row.getAttribute("data-cat") || "";
        var text = (
          (row.getAttribute("data-code") || "") + " " +
          (row.getAttribute("data-game") || "") + " " +
          (row.getAttribute("data-why") || "")
        ).toLowerCase();
        var matchCat = catVal === "all" || rowCat === catVal;
        var matchQ = !q || text.indexOf(q) !== -1;
        var show = matchCat && matchQ;
        row.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " verified wrong-game / clone codes.";
      }
    }

    function evaluateCode(shouldSyncUrl) {
      var raw = (inputEl.value || "").trim().toUpperCase();
      if (!raw) {
        outBadge.textContent = "0 Verified Public Codes";
        outGame.textContent = "Survive and Level! (Place 87916927036680)";
        outDetail.textContent = "Enter any code you saw online (such as OPENBETA or MASKSANDREAPERS) to check which Roblox game it actually belongs to.";
      } else if (Object.prototype.hasOwnProperty.call(activeCodes, raw)) {
        outBadge.textContent = "Listed Active Code";
        outGame.textContent = "Anime Pixel Survivors (Place 87916927036680)";
        outDetail.textContent = raw + " is currently listed in our active code table for: " + activeCodes[raw] + ".";
      } else if (Object.prototype.hasOwnProperty.call(catalog, raw)) {
        var hit = catalog[raw];
        outBadge.textContent = "Wrong-Game Code";
        outGame.textContent = hit.game;
        outDetail.textContent = raw + " belongs to " + hit.game + ", not Anime Pixel Survivors (Place 87916927036680). " + hit.why;
      } else {
        outBadge.textContent = "Unverified / Not Listed";
        outGame.textContent = "Not listed for Place 87916927036680";
        outDetail.textContent = raw + " is not listed as an official public Anime Pixel Survivors code as of our latest check. No public promo codes are listed in Place 87916927036680's official description; use the official Roblox group reward and in-run chests instead.";
      }
      filterTable();
      if (shouldSyncUrl) syncUrl();
    }

    var sampleBtns = root.querySelectorAll("[data-sample-code]");
    for (var s = 0; s < sampleBtns.length; s++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          inputEl.value = btn.getAttribute("data-sample-code") || "";
          if (shareStatus) shareStatus.textContent = "";
          evaluateCode(true);
        });
      })(sampleBtns[s]);
    }

    if (checkBtn) checkBtn.addEventListener("click", function () { evaluateCode(true); });
    if (inputEl) {
      inputEl.addEventListener("input", function () { evaluateCode(true); });
    }
    if (catEl) {
      catEl.addEventListener("change", function () {
        if (shareStatus) shareStatus.textContent = "";
        filterTable();
        syncUrl();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        inputEl.value = "";
        safeSetSelect(catEl, "all", "all");
        if (shareStatus) shareStatus.textContent = "";
        evaluateCode(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyText(buildUrl(), shareStatus);
      });
    }

    var initParams = new URLSearchParams(window.location.search);
    var initCode = initParams.get("code");
    var initCat = initParams.get("cat");
    if (initCode) inputEl.value = initCode.slice(0, 48);
    safeSetSelect(catEl, initCat || "all", "all");
    evaluateCode(false);
  }

  /* 2. Worlds & Gamepasses Page: Run & Robux Value Planner (single-source DOM attributes) */
  function initWorldsPlanner() {
    var root = document.getElementById("aps-worlds-planner");
    if (!root) return;

    var VIP_PRICE = readStrictIntAttr(root, "data-vip-price");
    var VIP_GEMS = readStrictIntAttr(root, "data-vip-gems");
    var VIP_SILVER_PCT = readStrictIntAttr(root, "data-vip-silver");
    var LIFE_PRICE = readStrictIntAttr(root, "data-life-price");
    var GEAR_PRICE = readStrictIntAttr(root, "data-gear-price");
    var NUKE_PRICE = readStrictIntAttr(root, "data-nuke-price");
    var MAGNET_PRICE = readStrictIntAttr(root, "data-magnet-price");
    var PRICING_VALID =
      VIP_PRICE !== null &&
      VIP_GEMS !== null &&
      VIP_SILVER_PCT !== null &&
      LIFE_PRICE !== null &&
      GEAR_PRICE !== null &&
      NUKE_PRICE !== null &&
      MAGNET_PRICE !== null;

    var worldEl = document.getElementById("aps-plan-world");
    var diffEl = document.getElementById("aps-plan-diff");
    var coopEl = document.getElementById("aps-plan-coop");
    var daysEl = document.getElementById("aps-plan-days");
    var vipBox = document.getElementById("aps-pass-vip");
    var lifeBox = document.getElementById("aps-pass-extra-life");
    var gearBox = document.getElementById("aps-pass-2x-gear");
    var shareBtn = document.getElementById("aps-plan-share-btn");
    var shareStatus = document.getElementById("aps-plan-share-status");
    var resetBtn = document.getElementById("aps-plan-reset-btn");

    var outRobux = document.getElementById("aps-out-robux");
    var outGems = document.getElementById("aps-out-gems");
    var outSilver = document.getElementById("aps-out-silver");
    var outEquiv = document.getElementById("aps-out-equiv");
    var outPlan = document.getElementById("aps-out-plan");
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll("[data-preset]"));

    var WORLD_NOTES = {
      "orc-plains": "World 1 (Orc Plains, 3 stages): Follow the red arrow to wake Orc Warchief at the Boss Gate, grab chests for starter Silver, and fill both Tome slots early.",
      "haunted-crypt": "World 2 (Haunted Crypt, 3 stages): Pair a crowd-clear signature move with Swiftness Tome so elites cannot pin you before the Final Swarm.",
      "dark-keep": "World 3 (Dark Keep, 3 stages): Star up duplicate heroes from Summons before pushing Stage 3; save Rerolls for high-rarity damage upgrades.",
      "demon-realm": "World 4 (Demon Realm, 3 stages): Dense waves reward 2–4 player Co-Op overlap and level 5+ signature move scaling.",
      "hell": "World 5 (Hell, 3 stages): Final world before endless Nightmare leaderboards; prioritize survive-first kiting and coordinated Boss Gate wakes."
    };

    var DIFF_NOTES = {
      "normal": "Normal difficulty focuses on unlocking the next world and banking chest Silver.",
      "hard": "Hard difficulty tests hero star levels and Tome synergy; Extra Life gives a clean safety net for Boss Gates.",
      "nightmare": "Nightmare (Endless) scales infinitely for leaderboard ranks; VIP daily Gems + 4-player Co-Op maximize long-term roster power."
    };

    var PRESETS = {
      "f2p": { world: "orc-plains", diff: "normal", coop: "1", days: 30, vip: false, life: false, gear: false },
      "solo-push": { world: "dark-keep", diff: "hard", coop: "1", days: 30, vip: false, life: true, gear: false },
      "daily-farm": { world: "demon-realm", diff: "hard", coop: "2", days: 30, vip: true, life: false, gear: false },
      "full-onsale": { world: "hell", diff: "nightmare", coop: "4", days: 30, vip: true, life: true, gear: true }
    };

    function selectedPassesToken() {
      var arr = [];
      if (vipBox && vipBox.checked) arr.push("vip");
      if (lifeBox && lifeBox.checked) arr.push("extra-life");
      if (gearBox && gearBox.checked) arr.push("2x-gear");
      return arr.length ? arr.join(",") : "none";
    }

    function clampDays() {
      var raw = parseInt(daysEl ? daysEl.value : "30", 10);
      if (isNaN(raw) || raw < 1) raw = 1;
      if (raw > 365) raw = 365;
      if (daysEl) daysEl.value = String(raw);
      return raw;
    }

    function buildUrl() {
      var params = new URLSearchParams(window.location.search);
      params.set("world", worldEl.value);
      params.set("diff", diffEl.value);
      params.set("coop", coopEl.value);
      params.set("days", String(clampDays()));
      params.set("passes", selectedPassesToken());
      params.delete("preset");
      return window.location.origin + window.location.pathname + "?" + params.toString() + "#robux-planner";
    }

    function syncUrl() {
      mergeReplaceUrl(
        {
          world: worldEl.value,
          diff: diffEl.value,
          coop: coopEl.value,
          days: String(clampDays()),
          passes: selectedPassesToken(),
          preset: null
        },
        true
      );
    }

    function highlightPreset(activeKey) {
      for (var i = 0; i < presetBtns.length; i++) {
        var isMatch = activeKey && presetBtns[i].getAttribute("data-preset") === activeKey;
        presetBtns[i].setAttribute("aria-pressed", isMatch ? "true" : "false");
      }
    }

    function compute(presetKey, shouldSyncUrl) {
      var w = worldEl.value;
      var d = diffEl.value;
      var coop = parseInt(coopEl.value, 10) || 1;
      var days = clampDays();
      var hasVip = !!(vipBox && vipBox.checked);
      var hasLife = !!(lifeBox && lifeBox.checked);
      var hasGear = !!(gearBox && gearBox.checked);

      if (!PRICING_VALID) {
        outRobux.textContent = "—";
        outGems.textContent = "—";
        outSilver.textContent = "—";
        outEquiv.textContent = "Pricing unavailable";
        outPlan.textContent = "Pricing metadata is missing or invalid in the page markup. Check the verified Roblox GamePass table above before spending Robux.";
        highlightPreset(presetKey || "");
        if (shouldSyncUrl) syncUrl();
        return;
      }

      var robux = (hasVip ? VIP_PRICE : 0) + (hasLife ? LIFE_PRICE : 0) + (hasGear ? GEAR_PRICE : 0);
      var gems = hasVip ? VIP_GEMS * days : 0;
      var silverBonus = hasVip ? "+" + VIP_SILVER_PCT + "% / run" : "Base 100%";
      var nukesEq = robux > 0 && NUKE_PRICE > 0 ? Math.floor(robux / NUKE_PRICE) : 0;
      var magnetsEq = robux > 0 && MAGNET_PRICE > 0 ? Math.floor(robux / MAGNET_PRICE) : 0;

      outRobux.textContent = robux + " R$";
      outGems.textContent = gems.toLocaleString("en-US") + " Gems";
      outSilver.textContent = silverBonus;
      outEquiv.textContent = robux > 0 ? nukesEq + " Nukes / " + magnetsEq + " Magnets" : "0 R$ (Free Route)";

      var coopText = coop === 1
        ? "Solo run: keep one movement boost (Swiftness Tome) so you can kite Boss Gates safely."
        : coop + "-player Co-Op: split enemy pull angles around the Boss Gate and revive windows stay far more forgiving.";

      var passAdvice = "";
      if (!hasVip && !hasLife && !hasGear) {
        passAdvice = "Zero-Robux setup: claim the free Survive and Level! Roblox group reward, open minimap chests every stage, and skip single-use " + NUKE_PRICE + " R$ Nukes / " + MAGNET_PRICE + " R$ Magnets.";
      } else if (hasVip && hasLife && hasGear) {
        passAdvice = "All 3 On-Sale GamePasses selected (" + (VIP_PRICE + LIFE_PRICE + GEAR_PRICE) + " R$ total): VIP yields " + gems.toLocaleString("en-US") + " Gems across " + days + " login days plus +" + VIP_SILVER_PCT + "% Silver, Extra Life grants one half-HP revive every run, and 2x Gear doubles every run gear and chest drop. Note: Auto Summon, 2x Silver, Lucky, and Hero Power remain Off-Sale.";
      } else {
        var pickedParts = [];
        if (hasVip) pickedParts.push("VIP (" + VIP_PRICE + " R$: " + gems.toLocaleString("en-US") + " Gems over " + days + " days + " + VIP_SILVER_PCT + "% Silver)");
        if (hasLife) pickedParts.push("Extra Life (" + LIFE_PRICE + " R$: 1 half-HP revive every run)");
        if (hasGear) pickedParts.push("2x Gear (" + GEAR_PRICE + " R$: doubles every gear and chest reward from runs)");
        passAdvice = "Selected On-Sale bundle (" + robux + " R$ total): " + pickedParts.join(" + ") + " — stronger permanent value than spending " + nukesEq + " single-use Nukes.";
      }

      outPlan.textContent = (WORLD_NOTES[w] || "") + " " + (DIFF_NOTES[d] || "") + " " + coopText + " " + passAdvice;
      highlightPreset(presetKey || "");
      if (shouldSyncUrl) syncUrl();
    }

    function applyPreset(key, shouldSyncUrl) {
      if (!Object.prototype.hasOwnProperty.call(PRESETS, key)) return false;
      var p = PRESETS[key];
      safeSetSelect(worldEl, p.world, "orc-plains");
      safeSetSelect(diffEl, p.diff, "normal");
      safeSetSelect(coopEl, p.coop, "1");
      if (daysEl) daysEl.value = String(p.days);
      if (vipBox) vipBox.checked = p.vip;
      if (lifeBox) lifeBox.checked = p.life;
      if (gearBox) gearBox.checked = !!p.gear;
      if (shareStatus) shareStatus.textContent = "";
      compute(key, shouldSyncUrl);
      return true;
    }

    for (var i = 0; i < presetBtns.length; i++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          applyPreset(btn.getAttribute("data-preset") || "", true);
        });
      })(presetBtns[i]);
    }

    [worldEl, diffEl, coopEl, daysEl, vipBox, lifeBox, gearBox].forEach(function (el) {
      if (!el) return;
      el.addEventListener("change", function () {
        if (shareStatus) shareStatus.textContent = "";
        compute("", true);
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyPreset("f2p", true);
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        copyText(buildUrl(), shareStatus);
      });
    }

    var params = new URLSearchParams(window.location.search);
    var pKey = params.get("preset");
    if (pKey && Object.prototype.hasOwnProperty.call(PRESETS, pKey)) {
      applyPreset(pKey, false);
    } else {
      safeSetSelect(worldEl, params.get("world") || "orc-plains", "orc-plains");
      safeSetSelect(diffEl, params.get("diff") || "normal", "normal");
      safeSetSelect(coopEl, params.get("coop") || "1", "1");
      if (daysEl && params.get("days")) daysEl.value = params.get("days");
      var passParam = params.get("passes");
      if (passParam !== null) {
        var tokens = passParam.split(",").map(function (x) { return x.trim().toLowerCase(); });
        if (vipBox) vipBox.checked = tokens.indexOf("vip") !== -1;
        if (lifeBox) lifeBox.checked = tokens.indexOf("extra-life") !== -1;
        if (gearBox) gearBox.checked = tokens.indexOf("2x-gear") !== -1;
      }
      compute("", false);
    }
  }

  /* 3. GamePasses Database Filter & Sort (preserves planner params & hash) */
  function initPassFilter() {
    var statusEl = document.getElementById("aps-pass-status-filter");
    var searchEl = document.getElementById("aps-pass-search");
    var sortEl = document.getElementById("aps-pass-sort");
    var countEl = document.getElementById("aps-pass-count");
    var emptyRow = document.getElementById("aps-pass-empty");
    var tbody = document.getElementById("aps-pass-tbody");
    if (!statusEl || !searchEl || !tbody) return;

    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-status]"));

    function sortRows() {
      var mode = sortEl ? sortEl.value : "default";
      var ordered = rows.slice();
      ordered.sort(function (a, b) {
        if (mode === "price-asc") {
          var pa = parseInt(a.getAttribute("data-price") || "999999", 10);
          var pb = parseInt(b.getAttribute("data-price") || "999999", 10);
          return pa - pb || (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "name-asc") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "status") {
          var sa = a.getAttribute("data-status") === "on-sale" ? 0 : 1;
          var sb = b.getAttribute("data-status") === "on-sale" ? 0 : 1;
          return sa - sb || parseInt(a.getAttribute("data-order") || "0", 10) - parseInt(b.getAttribute("data-order") || "0", 10);
        }
        return parseInt(a.getAttribute("data-order") || "0", 10) - parseInt(b.getAttribute("data-order") || "0", 10);
      });
      for (var k = 0; k < ordered.length; k++) {
        tbody.insertBefore(ordered[k], emptyRow || null);
      }
      rows = ordered;
    }

    function runFilter(shouldSyncUrl) {
      sortRows();
      var st = statusEl.value;
      var q = (searchEl.value || "").trim().toLowerCase();
      var visible = 0;
      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        var rSt = r.getAttribute("data-status") || "";
        var text = (r.getAttribute("data-search") || "").toLowerCase();
        var show = (st === "all" || rSt === st) && (!q || text.indexOf(q) !== -1);
        r.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " official Roblox GamePasses.";
      }
      if (shouldSyncUrl) {
        mergeReplaceUrl(
          {
            status: st && st !== "all" ? st : null,
            sort: sortEl && sortEl.value !== "default" ? sortEl.value : null,
            q: (searchEl.value || "").trim() || null
          },
          true
        );
      }
    }

    var params = new URLSearchParams(window.location.search);
    safeSetSelect(statusEl, params.get("status") || "all", "all");
    safeSetSelect(sortEl, params.get("sort") || "default", "default");
    if (params.get("q")) searchEl.value = params.get("q").slice(0, 60);

    statusEl.addEventListener("change", function () { runFilter(true); });
    searchEl.addEventListener("input", function () { runFilter(true); });
    if (sortEl) sortEl.addEventListener("change", function () { runFilter(true); });
    runFilter(false);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initActiveCodeCopy();
    initCodeChecker();
    initWorldsPlanner();
    initPassFilter();
  });
})();
