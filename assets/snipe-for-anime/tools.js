/* Snipe for Anime local interactive tools (pure in-memory, zero network, zero browser storage) */
(function () {
  "use strict";

  function safeCopyText(text, btn, sourceEl, statusEl) {
    function markCopied() {
      var orig = btn.getAttribute("data-orig-label") || btn.textContent;
      if (!btn.getAttribute("data-orig-label")) btn.setAttribute("data-orig-label", orig);
      btn.textContent = "Copied";
      btn.classList.add("is-copied");
      if (statusEl) statusEl.textContent = "Copied " + text + " to clipboard.";
      setTimeout(function () {
        btn.textContent = orig;
        btn.classList.remove("is-copied");
      }, 1800);
    }

    function markManual() {
      var orig = btn.getAttribute("data-orig-label") || btn.textContent;
      if (!btn.getAttribute("data-orig-label")) btn.setAttribute("data-orig-label", orig);
      btn.textContent = "Copy manually";
      btn.classList.remove("is-copied");
      if (statusEl) statusEl.textContent = "Clipboard blocked. Select and copy: " + text;
      if (sourceEl && window.getSelection && document.createRange) {
        try {
          var range = document.createRange();
          range.selectNodeContents(sourceEl);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
        } catch (_e) {}
      }
      setTimeout(function () {
        btn.textContent = orig;
      }, 2600);
    }

    function tryExecCommand() {
      var ta = null;
      try {
        ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.left = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand && document.execCommand("copy") === true;
        document.body.removeChild(ta);
        ta = null;
        if (ok) {
          markCopied();
        } else {
          markManual();
        }
      } catch (_err) {
        if (ta && ta.parentNode) ta.parentNode.removeChild(ta);
        markManual();
      }
    }

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          p.then(markCopied, tryExecCommand);
          return;
        }
      } catch (_syncErr) {
        tryExecCommand();
        return;
      }
    }
    tryExecCommand();
  }

  function initCopyButtons() {
    var btns = document.querySelectorAll("[data-copy-code]");
    for (var i = 0; i < btns.length; i++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var code = btn.getAttribute("data-copy-code") || "";
          var targetId = btn.getAttribute("data-copy-target");
          var statusId = btn.getAttribute("data-copy-status");
          var srcEl = targetId ? document.getElementById(targetId) : null;
          var stEl = statusId ? document.getElementById(statusId) : null;
          safeCopyText(code, btn, srcEl, stEl);
        });
      })(btns[i]);
    }
  }

  function setSelectSafe(selectEl, val) {
    if (!selectEl || val == null || val === "") return false;
    var s = String(val);
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === s) {
        selectEl.value = s;
        return true;
      }
    }
    return false;
  }

  function parseBoundedInt(raw, minVal, maxVal, fallback) {
    var s = String(raw == null ? "" : raw).trim();
    if (!/^[+-]?\d+(?:\.\d+)?$/.test(s)) {
      return { value: fallback, note: "Invalid number; using " + fallback + ".", valid: false };
    }
    if (s.charAt(0) === "-") {
      return { value: minVal, note: "Negative value clamped to " + minVal + ".", valid: false };
    }
    var hasDec = s.indexOf(".") !== -1;
    var n = parseInt(s.split(".")[0], 10);
    if (!isFinite(n) || isNaN(n)) {
      return { value: fallback, note: "Invalid number; using " + fallback + ".", valid: false };
    }
    if (n < minVal) return { value: minVal, note: "Clamped to minimum " + minVal + ".", valid: true };
    if (n > maxVal) return { value: maxVal, note: "Clamped to maximum " + maxVal.toLocaleString("en-US") + ".", valid: true };
    if (hasDec) return { value: n, note: "Decimal floored to " + n + ".", valid: true };
    return { value: n, note: "", valid: true };
  }

  function updateBrowserUrl(params, hash) {
    if (!window.history || typeof window.history.replaceState !== "function") return;
    try {
      var qs = params.toString();
      var next = window.location.pathname + (qs ? "?" + qs : "") + (hash || "");
      window.history.replaceState(null, "", next);
    } catch (_e) {}
  }

  function buildFullUrl(params, hash) {
    var base = (window.location.origin && window.location.origin !== "null")
      ? (window.location.origin + window.location.pathname)
      : ("https://megabonk.org" + window.location.pathname);
    var qs = params.toString();
    return base + (qs ? "?" + qs : "") + (hash || "");
  }

  function rowSearchText(tr) {
    var parts = [];
    for (var i = 0; i < tr.cells.length; i++) {
      parts.push((tr.cells[i].textContent || "").trim());
    }
    return parts.join(" ").toLowerCase();
  }

  function initFilterTables() {
    var containers = document.querySelectorAll("[data-sfa-filter-table]");
    var params = new URLSearchParams(window.location.search || "");

    for (var c = 0; c < containers.length; c++) {
      (function (wrap) {
        var table = wrap.querySelector("table");
        if (!table || !table.tBodies || !table.tBodies[0]) return;
        var tbody = table.tBodies[0];
        var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
        var searchInput = wrap.querySelector("[data-filter-search]");
        var catSelect = wrap.querySelector("[data-filter-cat]");
        var tierSelect = wrap.querySelector("[data-filter-tier]");
        var stageSelect = wrap.querySelector("[data-filter-stage]");
        var sortSelect = wrap.querySelector("[data-filter-sort]");
        var resetBtn = wrap.querySelector("[data-filter-reset]");
        var statusEl = wrap.querySelector("[data-filter-status]");
        var emptyRow = tbody.querySelector("tr[data-empty-row]");

        var activeSlug = "";
        var pSlug = params.get("item") || params.get("entity") || "";
        if (pSlug) {
          for (var s = 0; s < rows.length; s++) {
            if (rows[s].getAttribute("data-slug") === pSlug) {
              activeSlug = pSlug;
              rows[s].classList.add("is-highlight");
              break;
            }
          }
        }
        setSelectSafe(catSelect, params.get("cat") || "");
        setSelectSafe(tierSelect, params.get("tier") || "");
        setSelectSafe(stageSelect, params.get("stage") || "");
        setSelectSafe(sortSelect, params.get("sort") || "");
        if (searchInput && params.get("q")) {
          searchInput.value = params.get("q");
        }

        function sortRows() {
          if (!sortSelect) return;
          var mode = sortSelect.value || "default";
          rows.sort(function (a, b) {
            if (mode === "price-asc" || mode === "price-desc") {
              var pa = parseFloat(a.getAttribute("data-price") || "0");
              var pb = parseFloat(b.getAttribute("data-price") || "0");
              return mode === "price-asc" ? pa - pb : pb - pa;
            }
            if (mode === "rate-desc" || mode === "rate-asc") {
              var ra = parseFloat(a.getAttribute("data-rate") || "0");
              var rb = parseFloat(b.getAttribute("data-rate") || "0");
              return mode === "rate-desc" ? rb - ra : ra - rb;
            }
            if (mode === "dice-desc") {
              var da = parseInt(a.getAttribute("data-dice") || "0", 10);
              var db = parseInt(b.getAttribute("data-dice") || "0", 10);
              return db - da;
            }
            if (mode === "name-asc") {
              return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
            }
            var oa = parseInt(a.getAttribute("data-order") || "0", 10);
            var ob = parseInt(b.getAttribute("data-order") || "0", 10);
            return oa - ob;
          });
          for (var i = 0; i < rows.length; i++) {
            tbody.appendChild(rows[i]);
          }
          if (emptyRow) tbody.appendChild(emptyRow);
        }

        function applyFilters() {
          sortRows();
          var q = searchInput ? (searchInput.value || "").trim().toLowerCase() : "";
          var cat = catSelect ? (catSelect.value || "all") : "all";
          var tier = tierSelect ? (tierSelect.value || "all") : "all";
          var stage = stageSelect ? (stageSelect.value || "all") : "all";
          var shown = 0;

          for (var i = 0; i < rows.length; i++) {
            var tr = rows[i];
            var ok = true;
            if (activeSlug && tr.getAttribute("data-slug") !== activeSlug) ok = false;
            if (ok && cat !== "all" && tr.getAttribute("data-cat") !== cat) ok = false;
            if (ok && tier !== "all" && tr.getAttribute("data-tier") !== tier) ok = false;
            if (ok && stage !== "all" && tr.getAttribute("data-stage") !== stage) ok = false;
            if (ok && q && rowSearchText(tr).indexOf(q) === -1) ok = false;
            tr.hidden = !ok;
            if (ok) shown++;
          }
          if (emptyRow) emptyRow.hidden = shown > 0;
          if (statusEl) {
            statusEl.textContent = "Showing " + shown + " of " + rows.length + " entries";
          }
        }

        function unlockIfHidden(hashId) {
          if (!hashId) return;
          var target = document.getElementById(hashId);
          if (!target || !wrap.contains(target)) return;
          if (target.hidden) {
            activeSlug = "";
            if (searchInput) searchInput.value = "";
            if (catSelect) catSelect.value = "all";
            if (tierSelect) tierSelect.value = "all";
            if (stageSelect) stageSelect.value = "all";
            applyFilters();
          }
          for (var i = 0; i < rows.length; i++) rows[i].classList.remove("is-highlight");
          target.classList.add("is-highlight");
          if (typeof target.scrollIntoView === "function") {
            target.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }

        if (searchInput) {
          searchInput.addEventListener("input", function () {
            activeSlug = "";
            applyFilters();
          });
        }
        if (catSelect) catSelect.addEventListener("change", applyFilters);
        if (tierSelect) tierSelect.addEventListener("change", applyFilters);
        if (stageSelect) stageSelect.addEventListener("change", applyFilters);
        if (sortSelect) sortSelect.addEventListener("change", applyFilters);
        if (resetBtn) {
          resetBtn.addEventListener("click", function () {
            activeSlug = "";
            for (var r = 0; r < rows.length; r++) rows[r].classList.remove("is-highlight");
            if (searchInput) searchInput.value = "";
            if (catSelect) catSelect.value = "all";
            if (tierSelect) tierSelect.value = "all";
            if (stageSelect) stageSelect.value = "all";
            if (sortSelect) sortSelect.value = "default";
            applyFilters();
          });
        }

        var jumpLinks = document.querySelectorAll('a[href^="#"]');
        for (var j = 0; j < jumpLinks.length; j++) {
          (function (lnk) {
            lnk.addEventListener("click", function () {
              var id = (lnk.getAttribute("href") || "").slice(1);
              unlockIfHidden(id);
            });
          })(jumpLinks[j]);
        }
        window.addEventListener("hashchange", function () {
          unlockIfHidden((window.location.hash || "").slice(1));
        });

        applyFilters();
        if (window.location.hash) {
          unlockIfHidden(window.location.hash.slice(1));
        }
      })(containers[c]);
    }
  }

  function parseBudgetInput(raw) {
    var s = String(raw == null ? "" : raw).trim();
    if (!s) return { value: 0, note: "Enter a whole non-negative Robux amount (0-100,000).", valid: false };
    if (!/^[+-]?\d+(?:\.\d+)?$/.test(s)) {
      return { value: 0, note: "Invalid budget input. Enter a whole non-negative Robux amount (0-100,000).", valid: false };
    }
    if (s.charAt(0) === "-") {
      return { value: 0, note: "Negative budget clamped to 0 R$.", valid: false };
    }
    var hasDecimal = s.indexOf(".") !== -1;
    var intPart = parseInt(s.split(".")[0], 10);
    if (!isFinite(intPart) || isNaN(intPart) || intPart < 0) {
      return { value: 0, note: "Invalid budget input. Enter a whole non-negative Robux amount (0-100,000).", valid: false };
    }
    if (intPart > 100000) {
      return { value: 100000, note: "Budget clamped to 100,000 R$ max.", valid: true };
    }
    if (hasDecimal) {
      return { value: intPart, note: "Decimal input floored to " + intPart + " R$.", valid: true };
    }
    return { value: intPart, note: "", valid: true };
  }

  function initRobuxCalculator() {
    var box = document.getElementById("robux-budget-planner");
    if (!box) return;
    var checks = Array.prototype.slice.call(box.querySelectorAll("input[data-gp-price]"));
    var budgetInput = document.getElementById("gp-budget-input");
    var recBtn = document.getElementById("gp-recommend-btn");
    var clearBtn = document.getElementById("gp-clear-btn");
    var shareBtn = document.getElementById("gp-share-btn");
    var outTotal = document.getElementById("gp-out-total");
    var outCount = document.getElementById("gp-out-count");
    var outRem = document.getElementById("gp-out-remaining");
    var outNote = document.getElementById("gp-out-note");
    var presetBtns = Array.prototype.slice.call(box.querySelectorAll("[data-gp-preset]"));

    var presetMap = {};
    for (var pb = 0; pb < presetBtns.length; pb++) {
      var pid = presetBtns[pb].getAttribute("data-gp-preset") || "";
      if (pid) {
        presetMap[pid] = {
          btn: presetBtns[pb],
          budget: presetBtns[pb].getAttribute("data-gp-budget") || "100",
          picks: (presetBtns[pb].getAttribute("data-gp-picks") || "").split(",").filter(Boolean),
          note: presetBtns[pb].getAttribute("data-gp-note") || ""
        };
      }
    }

    function selectByIds(ids) {
      for (var i = 0; i < checks.length; i++) {
        var slug = checks[i].getAttribute("data-gp-id") || "";
        checks[i].checked = ids.indexOf(slug) !== -1;
      }
    }

    function recommendForBudget(overrideNote) {
      var parsed = parseBudgetInput(budgetInput ? budgetInput.value : "0");
      var budget = parsed.value;
      var ordered = checks.slice().sort(function (a, b) {
        return parseInt(a.getAttribute("data-gp-rank") || "99", 10) - parseInt(b.getAttribute("data-gp-rank") || "99", 10);
      });
      var spent = 0;
      for (var k = 0; k < ordered.length; k++) {
        var price = parseInt(ordered[k].getAttribute("data-gp-price") || "0", 10);
        if (parsed.valid && spent + price <= budget) {
          ordered[k].checked = true;
          spent += price;
        } else {
          ordered[k].checked = false;
        }
      }
      update(overrideNote || parsed.note);
    }

    function markPresetButton(activeId) {
      for (var i = 0; i < presetBtns.length; i++) {
        var isMatch = activeId && presetBtns[i].getAttribute("data-gp-preset") === activeId;
        presetBtns[i].classList.toggle("is-active", !!isMatch);
      }
    }

    function applyPreset(presetId) {
      var cfg = presetMap[presetId];
      if (!cfg) return false;
      if (budgetInput) budgetInput.value = cfg.budget;
      selectByIds(cfg.picks);
      markPresetButton(presetId);
      update(cfg.note);
      return true;
    }

    function update(overrideNotice) {
      var parsed = parseBudgetInput(budgetInput ? budgetInput.value : "0");
      var budget = parsed.value;
      var total = 0;
      var names = [];
      for (var i = 0; i < checks.length; i++) {
        if (checks[i].checked) {
          var p = parseInt(checks[i].getAttribute("data-gp-price") || "0", 10);
          total += p;
          names.push(checks[i].getAttribute("data-gp-name") || "");
        }
      }
      if (outTotal) outTotal.textContent = total.toLocaleString("en-US") + " R$";
      if (outCount) outCount.textContent = names.length + " / " + checks.length;
      if (outRem) {
        var diff = budget - total;
        outRem.textContent = diff >= 0 ? diff.toLocaleString("en-US") + " R$ left" : Math.abs(diff).toLocaleString("en-US") + " R$ over";
      }
      if (outNote) {
        var prefix = overrideNotice || parsed.note;
        if (!names.length) {
          outNote.textContent = prefix || "Select any official GamePass or enter a Robux budget and click Pick Best Combo.";
        } else {
          outNote.textContent = (prefix ? prefix + " " : "") + "Selected: " + names.join(", ") + " (" + total + " R$ total).";
        }
      }
    }

    for (var i = 0; i < checks.length; i++) {
      checks[i].addEventListener("change", function () {
        markPresetButton("");
        update("");
      });
    }
    if (budgetInput) {
      budgetInput.addEventListener("input", function () {
        markPresetButton("");
        update("");
      });
    }
    if (recBtn) {
      recBtn.addEventListener("click", function () {
        markPresetButton("");
        recommendForBudget("");
      });
    }
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        markPresetButton("");
        for (var k = 0; k < checks.length; k++) checks[k].checked = false;
        update("");
      });
    }
    for (var p = 0; p < presetBtns.length; p++) {
      (function (btn) {
        btn.addEventListener("click", function () {
          applyPreset(btn.getAttribute("data-gp-preset") || "");
        });
      })(presetBtns[p]);
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var parsed = parseBudgetInput(budgetInput ? budgetInput.value : "100");
        var pickedIds = [];
        for (var k = 0; k < checks.length; k++) {
          if (checks[k].checked) pickedIds.push(checks[k].getAttribute("data-gp-id") || "");
        }
        var q = new URLSearchParams();
        if (parsed.valid) q.set("budget", String(parsed.value));
        if (pickedIds.length) q.set("picks", pickedIds.join(","));
        updateBrowserUrl(q, "#robux-budget-planner");
        safeCopyText(buildFullUrl(q, "#robux-budget-planner"), shareBtn, null, outNote);
      });
    }

    var urlParams = new URLSearchParams(window.location.search || "");
    var initPreset = urlParams.get("preset") || "";
    var initPicks = (urlParams.get("picks") || "").split(",").filter(Boolean);
    var initBudget = urlParams.get("budget");
    if (initPreset && applyPreset(initPreset)) {
      return;
    }
    if (initBudget !== null && initBudget !== "") {
      if (budgetInput) budgetInput.value = initBudget;
      if (initPicks.length) {
        selectByIds(initPicks);
        update("Loaded custom Robux plan from URL.");
      } else {
        recommendForBudget("Auto-picked best combo for URL budget.");
      }
      return;
    }
    if (initPicks.length) {
      selectByIds(initPicks);
      update("Loaded selected GamePasses from URL.");
      return;
    }
    update("");
  }

  function initPityCalculator() {
    var box = document.getElementById("pity-calc");
    if (!box) return;
    var targetSel = document.getElementById("pity-target");
    var gemsInput = document.getElementById("pity-gems");
    var usedInput = document.getElementById("pity-used");
    var shareBtn = document.getElementById("pity-share-btn");
    var outChance = document.getElementById("pity-out-chance");
    var outPity = document.getElementById("pity-out-pity");
    var outAvg = document.getElementById("pity-out-avg");
    var outNote = document.getElementById("pity-out-note");

    var rates = {
      "shadow-monarch": { name: "Shadow Monarch (Secret)", pct: 0.05, pityPool: true, pityShare: 2.5 },
      "six-eyes": { name: "Six Eyes (Mythic)", pct: 0.1, pityPool: true, pityShare: 5.0 },
      "nine-tails": { name: "Nine Tails (Legendary)", pct: 1.85, pityPool: true, pityShare: 92.5 },
      "demon-mark": { name: "Demon Mark (Epic)", pct: 8.0, pityPool: false, pityShare: 0 },
      "water-breathing": { name: "Water Breathing (Rare)", pct: 20.0, pityPool: false, pityShare: 0 }
    };

    function render() {
      var key = targetSel ? targetSel.value : "nine-tails";
      var cfg = rates[key] || rates["nine-tails"];
      var gRes = parseBoundedInt(gemsInput ? gemsInput.value : "190", 0, 50000, 190);
      var uRes = parseBoundedInt(usedInput ? usedInput.value : "0", 0, 149, 0);
      var rolls = gRes.value;
      var used = uRes.value;
      var p = cfg.pct / 100.0;
      var rawProb = rolls > 0 ? (1 - Math.pow(1 - p, rolls)) : 0;
      var neededForPity = Math.max(0, 150 - used);
      var pityTriggers = Math.floor((used + rolls) / 150);
      var effProb = rawProb;
      if (cfg.pityPool && pityTriggers > 0) {
        var missPity = Math.pow(1 - (cfg.pityShare / 100.0), pityTriggers);
        effProb = 1 - ((1 - rawProb) * missPity);
      }

      if (outChance) outChance.textContent = (effProb * 100).toFixed(effProb < 0.01 ? 2 : 1) + "%";
      if (outPity) {
        if (rolls >= neededForPity) {
          outPity.textContent = pityTriggers + "x Legendary+ Pity";
        } else {
          outPity.textContent = (neededForPity - rolls) + " Gems to Pity";
        }
      }
      if (outAvg) outAvg.textContent = "~" + Math.round(100 / cfg.pct).toLocaleString("en-US") + " Gems";
      if (outNote) {
        var notes = [];
        if (gRes.note) notes.push(gRes.note);
        if (uRes.note) notes.push(uRes.note);
        if (cfg.pityPool) {
          notes.push(cfg.name + " is " + cfg.pct + "% per 1-Gem spin (" + cfg.pityShare + "% share of each 150-roll Legendary+ pity).");
        } else {
          notes.push(cfg.name + " is " + cfg.pct + "% per 1-Gem spin (below Legendary+ pity pool).");
        }
        outNote.textContent = notes.join(" ");
      }
    }

    var params = new URLSearchParams(window.location.search || "");
    setSelectSafe(targetSel, params.get("target") || "");
    if (gemsInput && params.get("gems") !== null) gemsInput.value = params.get("gems");
    if (usedInput && params.get("pity") !== null) usedInput.value = params.get("pity");

    if (targetSel) targetSel.addEventListener("change", render);
    if (gemsInput) gemsInput.addEventListener("input", render);
    if (usedInput) usedInput.addEventListener("input", render);
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var q = new URLSearchParams();
        if (targetSel) q.set("target", targetSel.value);
        if (gemsInput) q.set("gems", String(parseBoundedInt(gemsInput.value, 0, 50000, 190).value));
        if (usedInput) q.set("pity", String(parseBoundedInt(usedInput.value, 0, 149, 0).value));
        updateBrowserUrl(q, "#pity-calc");
        safeCopyText(buildFullUrl(q, "#pity-calc"), shareBtn, null, outNote);
      });
    }
    render();
  }

  function initRangePlanner() {
    var box = document.getElementById("range-planner");
    if (!box) return;
    var zoneSel = document.getElementById("rp-zone");
    var dummySel = document.getElementById("rp-dummy");
    var classSel = document.getElementById("rp-class");
    var boostSel = document.getElementById("rp-boost");
    var shareBtn = document.getElementById("rp-share-btn");
    var outTick = document.getElementById("rp-out-tick");
    var outHits = document.getElementById("rp-out-hits");
    var outAdvice = document.getElementById("rp-out-advice");
    var outNote = document.getElementById("rp-out-note");

    var zoneMap = {
      "shibuya": { name: "Shibuya", range: 500 },
      "marineford": { name: "Marineford", range: 15000 },
      "hidden-leaf": { name: "Hidden Leaf Village", range: 96000 },
      "infinity-castle": { name: "Infinity Castle", range: 384000 },
      "greed-island": { name: "Greed Island", range: 98300000 },
      "devil-city": { name: "Devil City", range: 25200000000 }
    };
    var dummyMap = {
      "stone": { name: "Stone Dummy ($20K)", perHit: 600, verified: false },
      "mecha": { name: "Mecha Robot Dummy ($3.1B)", perHit: 220000, verified: true },
      "magma": { name: "Magma Dummy ($43B)", perHit: 800000, verified: true }
    };
    var classMap = {
      "none": { name: "No Range Class (0%)", bonus: 0 },
      "hawk-eye": { name: "Hawk Eye (+5% Range)", bonus: 0.05 },
      "nine-tails": { name: "Nine Tails (+10% Range)", bonus: 0.10 },
      "six-eyes": { name: "Six Eyes (+10% Range)", bonus: 0.10 },
      "shadow-monarch": { name: "Shadow Monarch (+15% Range)", bonus: 0.15 }
    };

    function fmtNum(n) {
      if (n >= 1e9) return (n / 1e9).toFixed(2) + "B";
      if (n >= 1e6) return (n / 1e6).toFixed(2) + "M";
      if (n >= 1e3) return (n / 1e3).toFixed(1) + "K";
      return String(Math.round(n));
    }

    function render() {
      var z = zoneMap[zoneSel ? zoneSel.value : "devil-city"] || zoneMap["devil-city"];
      var d = dummyMap[dummySel ? dummySel.value : "magma"] || dummyMap["magma"];
      var cl = classMap[classSel ? classSel.value : "nine-tails"] || classMap["nine-tails"];
      var mult = parseFloat(boostSel ? boostSel.value : "2") || 1;
      var effectiveHit = Math.round(d.perHit * (1 + cl.bonus) * mult);
      var hitsNeeded = Math.max(1, Math.ceil(z.range / effectiveHit));

      if (outTick) outTick.textContent = "+" + fmtNum(effectiveHit) + " / hit";
      if (outHits) outHits.textContent = hitsNeeded.toLocaleString("en-US") + " hits";
      if (outAdvice) {
        outAdvice.textContent = (d.perHit === 220000 && z.range >= 98300000)
          ? "Upgrade to Magma ($43B) for 3.6x speed"
          : (hitsNeeded > 50000 ? "Upgrade dummy tier or stack x2/x3 Range" : "Reachable in active 20–30 min bursts");
      }
      if (outNote) {
        var basis = d.verified
          ? "Uses observed " + d.name + " base (" + fmtNum(d.perHit) + "/hit)"
          : "Uses estimated early-tier " + d.name + " tick (~" + fmtNum(d.perHit) + "/hit)";
        outNote.textContent = basis + " x " + mult + "x boost x " + cl.name + " toward " + z.name + " (" + fmtNum(z.range) + " Range).";
      }
    }

    var params = new URLSearchParams(window.location.search || "");
    setSelectSafe(zoneSel, params.get("zone") || "");
    setSelectSafe(dummySel, params.get("dummy") || "");
    setSelectSafe(classSel, params.get("class") || "");
    setSelectSafe(boostSel, params.get("boost") || "");

    [zoneSel, dummySel, classSel, boostSel].forEach(function (el) {
      if (el) el.addEventListener("change", render);
    });
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var q = new URLSearchParams();
        if (zoneSel) q.set("zone", zoneSel.value);
        if (dummySel) q.set("dummy", dummySel.value);
        if (classSel) q.set("class", classSel.value);
        if (boostSel) q.set("boost", boostSel.value);
        updateBrowserUrl(q, "#range-planner");
        safeCopyText(buildFullUrl(q, "#range-planner"), shareBtn, null, outNote);
      });
    }
    render();
  }

  function initLuckCalculator() {
    var box = document.getElementById("luck-calc");
    if (!box) return;
    var diceSel = document.getElementById("lc-dice");
    var classSel = document.getElementById("lc-class");
    var eventSel = document.getElementById("lc-event");
    var shareBtn = document.getElementById("lc-share-btn");
    var outMut = document.getElementById("lc-out-mut");
    var outSize = document.getElementById("lc-out-size");
    var outTarget = document.getElementById("lc-out-target");
    var outNote = document.getElementById("lc-out-note");

    var classStats = {
      "none": { name: "No Luck Class", mut: 0, size: 0 },
      "demon-mark": { name: "Demon Mark (Epic)", mut: 10, size: 0 },
      "nine-tails": { name: "Nine Tails (Legendary)", mut: 0, size: 15 },
      "six-eyes": { name: "Six Eyes (Mythic)", mut: 10, size: 0 },
      "shadow-monarch": { name: "Shadow Monarch (Secret)", mut: 20, size: 20 }
    };
    var eventInfo = {
      "normal": { name: "Standard Farming", rubyMult: "1x", tip: "Keep Lucky Snipe OFF until an outer-zone Secret/Divine spawns." },
      "blood-moon": { name: "Blood Moon Event", rubyMult: "3x Ruby", tip: "Stack Mutation Luck + Lucky Snipe on villains and Secret/Divine lanes." },
      "lucky-snipe": { name: "Lucky Snipe Active", rubyMult: "Boosted Rolls", tip: "Ideal window for Colossal Sniper (26.3%) and Lucky Shot (1 in 50,000)." },
      "unknown-spawn": { name: "Unknown Spawn (5s alert)", rubyMult: "1/100,000 Base", tip: "Sprint to the shooting alley immediately—combines naturally with Luck classes for $192M+/s catches." }
    };

    function render() {
      var dice = parseInt(diceSel ? diceSel.value : "6", 10) || 6;
      var cl = classStats[classSel ? classSel.value : "shadow-monarch"] || classStats["shadow-monarch"];
      var ev = eventInfo[eventSel ? eventSel.value : "blood-moon"] || eventInfo["blood-moon"];

      if (outMut) outMut.textContent = "+" + cl.mut + "% (" + ev.rubyMult + ")";
      if (outSize) outSize.textContent = "+" + cl.size + "% Size";
      if (outTarget) {
        if (cl.size >= 15 && cl.mut >= 20) outTarget.textContent = "Colossal Ruby / Completionist";
        else if (cl.size >= 15) outTarget.textContent = "Colossal Sniper (26.3% Badge)";
        else if (cl.mut >= 10) outTarget.textContent = "Blood Moon Ruby / Lucky Shot";
        else outTarget.textContent = "Upgrade Rifle Dice or Roll Class";
      }
      if (outNote) {
        outNote.textContent = dice + "-dice weapon + " + cl.name + " during " + ev.name + ". " + ev.tip;
      }
    }

    var params = new URLSearchParams(window.location.search || "");
    setSelectSafe(diceSel, params.get("dice") || "");
    setSelectSafe(classSel, params.get("class") || "");
    setSelectSafe(eventSel, params.get("event") || "");

    [diceSel, classSel, eventSel].forEach(function (el) {
      if (el) el.addEventListener("change", render);
    });
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var q = new URLSearchParams();
        if (diceSel) q.set("dice", diceSel.value);
        if (classSel) q.set("class", classSel.value);
        if (eventSel) q.set("event", eventSel.value);
        updateBrowserUrl(q, "#luck-calc");
        safeCopyText(buildFullUrl(q, "#luck-calc"), shareBtn, null, outNote);
      });
    }
    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterTables();
    initRobuxCalculator();
    initPityCalculator();
    initRangePlanner();
    initLuckCalculator();
  });
})();
