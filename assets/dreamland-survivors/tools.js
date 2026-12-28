/* Dreamland Survivors local interactive tools (pure in-memory, zero network, zero browser storage). */
(function () {
  "use strict";

  function setSelectSafe(selectEl, val) {
    if (!selectEl || !val) return false;
    var opts = selectEl.options;
    for (var i = 0; i < opts.length; i++) {
      if (opts[i].value === val) {
        selectEl.value = val;
        return true;
      }
    }
    return false;
  }

  /* 1. F10 Click-to-Play Lazy Loader on Hub */
  function initPlayStage() {
    var stage = document.querySelector("[data-ds-play-stage]");
    if (!stage) return;
    var launchBtn = stage.querySelector("[data-ds-launch]");
    var cover = stage.querySelector("[data-ds-cover]");
    var frame = stage.querySelector("iframe[data-game-frame]");
    var fsBtn = stage.querySelector("[data-ds-fullscreen]");
    var embedUrl = stage.getAttribute("data-embed-url") || "";

    function launch() {
      if (!frame || !embedUrl) return;
      if (!frame.getAttribute("src")) {
        frame.setAttribute("src", embedUrl);
      }
      if (cover) cover.hidden = true;
      frame.hidden = false;
      stage.setAttribute("data-playing", "true");
    }

    if (launchBtn) {
      launchBtn.addEventListener("click", launch);
    }
    if (fsBtn) {
      fsBtn.addEventListener("click", function () {
        if (!frame || frame.hidden) launch();
        var target = stage.querySelector(".ds-play-frame-box") || stage;
        if (document.fullscreenElement) {
          if (document.exitFullscreen) document.exitFullscreen().catch(function () {});
        } else if (target && target.requestFullscreen) {
          target.requestFullscreen().catch(function () {});
        }
      });
    }
  }

  /* 2. Generic Filter + Sort Table Engine (F4 + Anchor Auto-Unlock per 03 §8 & v3.106) */
  function initFilterTable(tableId) {
    var root = document.querySelector('[data-ds-table="' + tableId + '"]');
    if (!root) return;
    var table = root.querySelector("table");
    if (!table || !table.tBodies[0]) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.ds-empty-row");
    var searchInput = root.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
    var sortSelect = root.querySelector("select[data-filter-sort]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var countEl = root.querySelector("[data-filter-count]");
    var activeSlug = "";

    function rowSearchText(row) {
      var cells = row.querySelectorAll("td");
      var parts = [row.getAttribute("data-slug") || ""];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || "").trim());
      }
      return parts.join(" ").toLowerCase();
    }

    rows.forEach(function (r) {
      r._searchText = rowSearchText(r);
    });

    function sortRows() {
      if (!sortSelect) return;
      var val = sortSelect.value || "default";
      rows.sort(function (a, b) {
        if (val === "default") {
          return Number(a.getAttribute("data-order") || 0) - Number(b.getAttribute("data-order") || 0);
        }
        var parts = val.split(":");
        var key = parts[0];
        var dir = parts[1] === "asc" ? 1 : -1;
        var av = a.getAttribute("data-" + key) || "";
        var bv = b.getAttribute("data-" + key) || "";
        var an = Number(av);
        var bn = Number(bv);
        if (!isNaN(an) && !isNaN(bn) && av !== "" && bv !== "") {
          if (an !== bn) return (an - bn) * dir;
        } else if (av !== bv) {
          return av.localeCompare(bv) * dir;
        }
        return Number(a.getAttribute("data-order") || 0) - Number(b.getAttribute("data-order") || 0);
      });
      rows.forEach(function (r) {
        tbody.appendChild(r);
      });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      var q = searchInput ? (searchInput.value || "").trim().toLowerCase() : "";
      var visible = 0;
      rows.forEach(function (r) {
        var ok = true;
        if (activeSlug && r.getAttribute("data-slug") !== activeSlug) {
          ok = false;
        }
        if (ok && q && r._searchText.indexOf(q) === -1) {
          ok = false;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var s = selects[i];
            var fv = s.value;
            if (fv && fv !== "all") {
              var k = s.getAttribute("data-filter-key");
              var rv = r.getAttribute("data-" + k) || "";
              if (rv !== fv) {
                ok = false;
                break;
              }
            }
          }
        }
        r.hidden = !ok;
        if (ok) visible++;
      });
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " entries";
      }
    }

    function resetAll() {
      activeSlug = "";
      if (searchInput) searchInput.value = "";
      selects.forEach(function (s) { s.value = "all"; });
      if (sortSelect) sortSelect.value = "default";
      sortRows();
      applyFilter();
    }

    // Parse URL query parameters safely (no CSS selector interpolation)
    try {
      var params = new URLSearchParams(window.location.search);
      var slugParam = params.get("weapon") || params.get("item") || params.get("hero") || params.get("entity") || "";
      if (slugParam) {
        var exact = rows.some(function (r) { return r.getAttribute("data-slug") === slugParam; });
        if (exact) {
          activeSlug = slugParam;
        } else if (searchInput) {
          searchInput.value = slugParam;
        }
      }
      selects.forEach(function (s) {
        var k = s.getAttribute("data-filter-key");
        var pv = params.get(k);
        if (pv) setSelectSafe(s, pv);
      });
      var sp = params.get("sort");
      if (sp && sortSelect) setSelectSafe(sortSelect, sp);
      var qp = params.get("q");
      if (qp && searchInput) searchInput.value = qp;
    } catch (e) {}

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        activeSlug = "";
        applyFilter();
      });
    }
    selects.forEach(function (s) {
      s.addEventListener("change", applyFilter);
    });
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        sortRows();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }

    // Unlock hidden target row when clicking anchor chips or hashchange
    function revealAnchor(hashStr) {
      var id = (hashStr || "").replace(/^#/, "");
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        resetAll();
      }
      rows.forEach(function (r) { r.classList.remove("is-highlighted"); });
      target.classList.add("is-highlighted");
      if (target.scrollIntoView) target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var href = a.getAttribute("href");
      if (href && href.length > 1) {
        var target = document.getElementById(href.slice(1));
        if (target && tbody.contains(target)) {
          revealAnchor(href);
        }
      }
    });
    window.addEventListener("hashchange", function () {
      revealAnchor(window.location.hash);
    });

    sortRows();
    applyFilter();
    if (window.location.hash) revealAnchor(window.location.hash);
  }

  /* 3. Heroes & Builds: 4-Weapon + 4-Tome Loadout Validator (duplicate-slot guard per 03 §8) */
  function initBuildValidator() {
    var box = document.getElementById("ds-build-validator");
    var dataEl = document.getElementById("ds-build-data");
    if (!box || !dataEl) return;
    var cfg;
    try { cfg = JSON.parse(dataEl.textContent); } catch (e) { return; }

    var heroSel = box.querySelector("#bv-hero");
    var wSels = [1, 2, 3, 4].map(function (i) { return box.querySelector("#bv-w" + i); });
    var tSels = [1, 2, 3, 4].map(function (i) { return box.querySelector("#bv-t" + i); });
    var outHero = box.querySelector("#bv-out-hero");
    var outSilver = box.querySelector("#bv-out-silver");
    var outRating = box.querySelector("#bv-out-rating");
    var outEvos = box.querySelector("#bv-out-evos");
    var outWarn = box.querySelector("#bv-out-warn");
    var presetBtns = Array.prototype.slice.call(box.querySelectorAll("[data-bv-preset]"));

    var tierScore = { S: 3, A: 2, B: 1 };

    function evaluate() {
      var hId = heroSel.value;
      var hero = cfg.heroes[hId];
      var chosenW = wSels.map(function (s) { return s.value; });
      var chosenT = tSels.map(function (s) { return s.value; });

      var uniqW = [];
      var dupW = [];
      chosenW.forEach(function (id) {
        if (uniqW.indexOf(id) === -1) uniqW.push(id);
        else if (dupW.indexOf(id) === -1) dupW.push(id);
      });

      var uniqT = [];
      var dupT = [];
      chosenT.forEach(function (id) {
        if (uniqT.indexOf(id) === -1) uniqT.push(id);
        else if (dupT.indexOf(id) === -1) dupT.push(id);
      });

      var warnings = [];
      var missingStarter = !!(hero && uniqW.indexOf(hero.starting_weapon) === -1);
      if (dupW.length > 0) {
        warnings.push("Duplicate weapon slot detected (" + dupW.map(function (id) { return cfg.weapons[id].name; }).join(", ") + "): Dreamland Survivors allows 4 distinct weapons only. Fix duplicate slots to evaluate this build.");
      }
      if (dupT.length > 0) {
        warnings.push("Duplicate tome slot detected (" + dupT.map(function (id) { return cfg.tomes[id].name; }).join(", ") + "): Pick 4 distinct tomes.");
      }
      if (missingStarter) {
        warnings.push(hero.name + " always begins the run with " + cfg.weapons[hero.starting_weapon].name + " in Slot 1. Add " + cfg.weapons[hero.starting_weapon].name + " back into your 4 weapon slots for a valid in-run loadout.");
      }

      // Silver unlock cost (remember: hero's starting weapon is usable even if not bought in shop!)
      var silverCost = hero ? hero.cost : 0;
      uniqW.forEach(function (id) {
        if (hero && id === hero.starting_weapon) return;
        silverCost += cfg.weapons[id] ? cfg.weapons[id].cost : 0;
      });

      var wSum = 0;
      uniqW.forEach(function (id) {
        wSum += tierScore[cfg.weapons[id].tier] || 1;
      });
      var hasSustain = uniqW.indexOf("aura") !== -1 || uniqW.indexOf("orbit") !== -1 || uniqT.indexOf("armor") !== -1 || uniqT.indexOf("vitality") !== -1;
      var hasScale = uniqT.indexOf("might") !== -1 || uniqT.indexOf("haste") !== -1 || uniqT.indexOf("precision") !== -1 || uniqT.indexOf("quantity") !== -1;

      var rating = "B-Tier (Plains Ready — Editorial)";
      if (dupW.length > 0 || dupT.length > 0) {
        rating = "Invalid — Fix Duplicate Slots";
      } else if (missingStarter) {
        rating = "Invalid — Missing Hero Starting Weapon";
      } else if (uniqW.length === 4 && wSum >= 10 && hasSustain && hasScale) {
        rating = "S-Tier (Crypt 3.07M HP Scaling — Editorial)";
      } else if (uniqW.length === 4 && wSum >= 8 && (hasSustain || hasScale)) {
        rating = "A-Tier (Frostlands Scaling — Editorial)";
      }

      outHero.textContent = hero ? hero.name + " (" + hero.per_level + ")" : "-";
      outSilver.textContent = silverCost.toLocaleString() + " Silver";
      outRating.textContent = rating;
      outEvos.textContent = uniqW.map(function (id) { return cfg.weapons[id].evo; }).join(" · ");

      if (warnings.length > 0) {
        outWarn.textContent = warnings.join(" ");
        outWarn.hidden = false;
      } else {
        outWarn.textContent = "";
        outWarn.hidden = true;
      }
    }

    function hasPreset(key) {
      return !!(key && cfg.presets && Object.prototype.hasOwnProperty.call(cfg.presets, key));
    }

    function applyPreset(pId) {
      if (!hasPreset(pId)) return;
      var p = cfg.presets[pId];
      setSelectSafe(heroSel, p.hero);
      p.weapons.forEach(function (w, i) { if (wSels[i]) setSelectSafe(wSels[i], w); });
      p.tomes.forEach(function (t, i) { if (tSels[i]) setSelectSafe(tSels[i], t); });
      evaluate();
    }

    heroSel.addEventListener("change", evaluate);
    wSels.forEach(function (s) { s.addEventListener("change", evaluate); });
    tSels.forEach(function (s) { s.addEventListener("change", evaluate); });
    presetBtns.forEach(function (b) {
      b.addEventListener("click", function () { applyPreset(b.getAttribute("data-bv-preset")); });
    });

    function slotsNeedInit() {
      var ws = wSels.map(function (s) { return s.value; });
      var ts = tSels.map(function (s) { return s.value; });
      var uw = ws.filter(function (v, idx) { return ws.indexOf(v) === idx; });
      var ut = ts.filter(function (v, idx) { return ts.indexOf(v) === idx; });
      return uw.length < 4 || ut.length < 4;
    }

    try {
      var pParam = new URLSearchParams(window.location.search).get("preset");
      if (hasPreset(pParam)) {
        applyPreset(pParam);
      } else if (slotsNeedInit() && hasPreset("mage-tempest-snowball")) {
        applyPreset("mage-tempest-snowball");
      } else {
        evaluate();
      }
    } catch (e) {
      if (slotsNeedInit() && hasPreset("mage-tempest-snowball")) {
        applyPreset("mage-tempest-snowball");
      } else {
        evaluate();
      }
    }
  }

  /* 4. Items & Tomes: Luck Softcap (100) Real-Time Rarity Calculator */
  function initLuckCalculator() {
    var box = document.getElementById("luck-calculator");
    if (!box) return;
    var inputLuck = box.querySelector("#lc-luck");
    var sourceSel = box.querySelector("#lc-source");
    var outEff = box.querySelector("#lc-eff");
    var outC = box.querySelector("#lc-c");
    var outR = box.querySelector("#lc-r");
    var outE = box.querySelector("#lc-e");
    var outL = box.querySelector("#lc-l");

    var weightsMap = {
      levelup: [100, 30, 9, 2.2],
      shrine: [100, 30, 9, 2.2],
      chest: [100, 55, 18, 5],
      cursed: [0, 0, 70, 30]
    };
    var luckCoeff = [0, 0.022, 0.035, 0.05];

    function calc() {
      var raw = Number(inputLuck.value);
      if (!isFinite(raw) || raw < 0) raw = 0;
      if (raw > 1000) raw = 1000;
      var src = sourceSel.value || "levelup";
      var totalLuck = raw + (src === "shrine" ? 25 : 0);
      var eff = totalLuck / (1 + totalLuck / 100);
      var baseW = weightsMap[src] || weightsMap.levelup;
      var scaled = baseW.map(function (w, i) { return w * (1 + eff * luckCoeff[i]); });
      var sum = scaled.reduce(function (a, b) { return a + b; }, 0) || 1;
      outEff.textContent = eff.toFixed(1) + " / 100" + (src === "shrine" ? " (incl. +25 Altar)" : "");
      outC.textContent = ((scaled[0] / sum) * 100).toFixed(1) + "%";
      outR.textContent = ((scaled[1] / sum) * 100).toFixed(1) + "%";
      outE.textContent = ((scaled[2] / sum) * 100).toFixed(1) + "%";
      outL.textContent = ((scaled[3] / sum) * 100).toFixed(1) + "%";
    }

    inputLuck.addEventListener("input", calc);
    sourceSel.addEventListener("change", calc);
    calc();
  }

  /* 5. Maps & Upgrades: Integer-Exact Second-Precision Silver Payout Calculator (03 §8) */
  function initSilverCalculator() {
    var box = document.getElementById("silver-calculator");
    if (!box) return;
    var inMin = box.querySelector("#sc-minutes");
    var inSec = box.querySelector("#sc-seconds");
    var inKills = box.querySelector("#sc-kills");
    var inLevel = box.querySelector("#sc-level");
    var inBoss = box.querySelector("#sc-boss");
    var inGold = box.querySelector("#sc-gold");
    var outRaw = box.querySelector("#sc-raw");
    var outFinal = box.querySelector("#sc-final");
    var outCapNote = box.querySelector("#sc-cap-note");

    function clampInt(el, minV, maxV) {
      if (!el) return minV;
      var n = Math.floor(Number(el.value) || 0);
      if (n < minV) n = minV;
      if (n > maxV) n = maxV;
      return n;
    }

    function clampMinutes(el) {
      if (!el) return 0;
      var n = Number(el.value);
      if (!isFinite(n) || n < 0) n = 0;
      if (n > 120) n = 120;
      return n;
    }

    function calc() {
      // Exact 1/60000-Silver integer arithmetic matching client MetaSystem.silverFor(r):
      // raw = (elapsedSec / 60) * 14 + kills * 0.015 + level * 2 + bossKills * 150 + gold * 0.05
      // Multiply by 60000:
      // 1 sec => 14000, 1 kill => 900, 1 level => 120000, 1 boss => 9000000, 1 gold => 3000
      // Soft cap 300 => 18000000; above soft cap: floor(300 + (raw - 300) * 0.5) = floor((18000000 + raw60k) / 120000)
      var mins = clampMinutes(inMin);
      var extraSecs = clampInt(inSec, 0, 59);
      var totalSec = Math.round(mins * 60) + extraSecs;
      var kills = clampInt(inKills, 0, 500000);
      var lvl = clampInt(inLevel, 1, 500);
      var bosses = clampInt(inBoss, 0, 3);
      var gold = clampInt(inGold, 0, 500000);

      var raw60k = totalSec * 14000 + kills * 900 + lvl * 120000 + bosses * 9000000 + gold * 3000;
      var softCap60k = 18000000;
      var finalSilver;
      if (raw60k <= softCap60k) {
        finalSilver = Math.floor(raw60k / 60000);
        outCapNote.textContent = "Below 300 soft cap (100% rate)";
      } else {
        finalSilver = Math.floor((softCap60k + raw60k) / 120000);
        outCapNote.textContent = "Above 300 soft cap (excess taxed at 50%)";
      }
      outRaw.textContent = (raw60k / 60000).toFixed(2) + " Silver";
      outFinal.textContent = finalSilver.toLocaleString() + " Silver";
    }

    [inMin, inSec, inKills, inLevel, inBoss, inGold].forEach(function (el) {
      if (el) el.addEventListener("input", calc);
    });
    calc();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initPlayStage();
    initFilterTable("weapons");
    initFilterTable("items");
    initBuildValidator();
    initLuckCalculator();
    initSilverCalculator();
  });
})();
