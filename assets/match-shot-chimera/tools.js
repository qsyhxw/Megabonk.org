/* Match Shot Chimera — Local zero-network, zero-storage interactive filters, URL-shareable planners & 29-achievement tracker */
(function () {
  "use strict";

  function qs(sel, root) {
    return (root || document).querySelector(sel);
  }
  function qsa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }
  function norm(s) {
    return String(s || "").toLowerCase().trim();
  }
  function rowText(tr) {
    return qsa("td,th", tr)
      .map(function (c) {
        return (c.textContent || "").trim();
      })
      .join(" ")
      .toLowerCase();
  }
  function selectOptionSafe(selectEl, rawVal) {
    if (!selectEl || rawVal === null || rawVal === "") return false;
    var want = norm(rawVal);
    var opts = selectEl.options;
    for (var i = 0; i < opts.length; i++) {
      if (norm(opts[i].value) === want) {
        selectEl.value = opts[i].value;
        return true;
      }
    }
    return false;
  }
  function replaceUrlParams(params, hash) {
    if (params && typeof params.delete === "function") {
      params.delete("q");
    }
    var qsStr = params ? params.toString() : "";
    var h = hash !== undefined ? hash : window.location.hash;
    var next = window.location.pathname + (qsStr ? "?" + qsStr : "") + (h || "");
    if (window.history && window.history.replaceState) {
      try {
        window.history.replaceState(null, "", next);
      } catch (_e) {
        /* ignore sandboxed history errors */
      }
    }
    return next;
  }
  function fallbackExecCopy(text, triggerEl) {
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
      var ok = document.execCommand && document.execCommand("copy") === true;
      return Boolean(ok);
    } catch (_e) {
      return false;
    } finally {
      if (ta && ta.parentNode) {
        ta.parentNode.removeChild(ta);
      }
      if (triggerEl && typeof triggerEl.focus === "function") {
        try {
          triggerEl.focus();
        } catch (_f) {
          /* ignore focus error */
        }
      }
    }
  }
  function copyShareUrl(btn, statusEl, urlStr) {
    function flash(msg) {
      if (statusEl) statusEl.textContent = msg;
      if (btn) {
        var orig = btn.getAttribute("data-orig-label") || btn.textContent;
        if (!btn.getAttribute("data-orig-label")) btn.setAttribute("data-orig-label", orig);
        btn.textContent = msg;
        window.setTimeout(function () {
          btn.textContent = orig;
        }, 2200);
      }
    }
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard.writeText(urlStr).then(
          function () {
            flash("Share link copied");
          },
          function () {
            flash(fallbackExecCopy(urlStr, btn) ? "Share link copied" : "Copy manually from address bar");
          }
        );
        return;
      }
    } catch (_e) {
      /* fall through to execCommand */
    }
    flash(fallbackExecCopy(urlStr, btn) ? "Share link copied" : "Copy manually from address bar");
  }

  /* 1. Filterable & sortable table engine with live ?param= URL sync, Copy Share Link & anchor auto-unlock */
  function initFilterTable(container) {
    var table = qs("table.data-table", container);
    if (!table || !table.tBodies.length) return;
    var tbody = table.tBodies[0];
    var rows = qsa("tr[data-slug]", tbody);
    var searchInput = qs('[data-filter="search"]', container);
    var catSelect = qs('[data-filter="cat"]', container);
    var subSelect = qs('[data-filter="sub"]', container);
    var sortSelect = qs('[data-filter="sort"]', container);
    var resetBtn = qs('[data-action="reset"]', container);
    var shareBtn = qs('[data-action="share-table"]', container);
    var shareStatus = qs('[data-role="share-status"]', container);
    var statusEl = qs('[data-role="status"]', container);
    var emptyRow = qs("tr[data-empty-row]", tbody);
    var noun = container.getAttribute("data-noun") || "items";
    var paramCat = container.getAttribute("data-param-cat") || "cat";
    var paramSlug = container.getAttribute("data-param-slug") || "item";
    var pinnedSlug = "";

    function applySort() {
      if (!sortSelect) return;
      var mode = sortSelect.value || "default";
      var ordered = rows.slice();
      ordered.sort(function (a, b) {
        if (mode === "pct-desc") {
          var pa = parseFloat(a.getAttribute("data-pct"));
          var pb = parseFloat(b.getAttribute("data-pct"));
          pa = isNaN(pa) ? -1 : pa;
          pb = isNaN(pb) ? -1 : pb;
          if (pb !== pa) return pb - pa;
        } else if (mode === "pct-asc") {
          var pa2 = parseFloat(a.getAttribute("data-pct"));
          var pb2 = parseFloat(b.getAttribute("data-pct"));
          pa2 = isNaN(pa2) ? 999 : pa2;
          pb2 = isNaN(pb2) ? 999 : pb2;
          if (pa2 !== pb2) return pa2 - pb2;
        } else if (mode === "name-asc") {
          var na = norm(a.getAttribute("data-name"));
          var nb = norm(b.getAttribute("data-name"));
          if (na < nb) return -1;
          if (na > nb) return 1;
        }
        return (
          parseInt(a.getAttribute("data-order") || "0", 10) -
          parseInt(b.getAttribute("data-order") || "0", 10)
        );
      });
      ordered.forEach(function (r) {
        tbody.appendChild(r);
      });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function syncTableUrl(hashOverride) {
      try {
        var params = new URLSearchParams(window.location.search || "");
        var cat = catSelect ? catSelect.value : "all";
        var sub = subSelect ? subSelect.value : "all";
        var sort = sortSelect ? sortSelect.value : "default";
        if (cat && norm(cat) !== "all") params.set(paramCat, cat);
        else params.delete(paramCat);
        if (sub && norm(sub) !== "all") params.set("sub", sub);
        else params.delete("sub");
        if (sort && sort !== "default") params.set("sort", sort);
        else params.delete("sort");
        /* Keep free-text search in memory only so user input never leaks into share URLs or page analytics */
        params.delete("q");
        if (pinnedSlug) params.set(paramSlug, pinnedSlug);
        else params.delete(paramSlug);
        return replaceUrlParams(params, hashOverride);
      } catch (_e) {
        return window.location.pathname + (hashOverride || "");
      }
    }

    function applyFilters(shouldSyncUrl) {
      applySort();
      var q = searchInput ? norm(searchInput.value) : "";
      var cat = catSelect ? norm(catSelect.value) : "all";
      var sub = subSelect ? norm(subSelect.value) : "all";
      var shown = 0;

      rows.forEach(function (r) {
        var slug = norm(r.getAttribute("data-slug"));
        var rCat = norm(r.getAttribute("data-cat"));
        var rSub = norm(r.getAttribute("data-sub"));
        var ok = true;
        if (pinnedSlug) {
          ok = slug === pinnedSlug;
        }
        if (ok && cat && cat !== "all") {
          ok = rCat === cat;
        }
        if (ok && sub && sub !== "all") {
          ok = rSub === sub;
        }
        if (ok && q) {
          ok = rowText(r).indexOf(q) !== -1;
        }
        r.hidden = !ok;
        r.classList.toggle("row-highlight", Boolean(pinnedSlug && ok));
        if (ok) shown += 1;
      });

      if (emptyRow) {
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        var extra = pinnedSlug ? " (filtered to selected entry)" : "";
        statusEl.textContent =
          "Showing " + shown + " of " + rows.length + " " + noun + extra + ".";
      }
      qsa("[data-cat-chip]", container).forEach(function (chip) {
        var val = norm(chip.getAttribute("data-cat-chip"));
        chip.setAttribute("aria-pressed", val === cat ? "true" : "false");
      });
      if (shouldSyncUrl) syncTableUrl();
    }

    function unlockTargetById(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !container.contains(target)) return;
      if (target.hidden) {
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (catSelect) catSelect.value = "all";
        if (subSelect) subSelect.value = "all";
        applyFilters(true);
      }
      rows.forEach(function (r) {
        r.classList.remove("row-highlight");
      });
      if (target.tagName === "TR") {
        target.classList.add("row-highlight");
      }
      if (typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        applyFilters(true);
      });
    }
    if (catSelect) {
      catSelect.addEventListener("change", function () {
        applyFilters(true);
      });
    }
    if (subSelect) {
      subSelect.addEventListener("change", function () {
        applyFilters(true);
      });
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        applyFilters(true);
      });
    }
    qsa("[data-cat-chip]", container).forEach(function (chip) {
      chip.addEventListener("click", function () {
        pinnedSlug = "";
        if (catSelect) {
          selectOptionSafe(catSelect, chip.getAttribute("data-cat-chip") || "all");
        }
        applyFilters(true);
      });
    });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (catSelect) catSelect.value = "all";
        if (subSelect) subSelect.value = "all";
        if (sortSelect) sortSelect.value = "default";
        applyFilters(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var anchor = container.id ? "#" + container.id : "";
        var relUrl = syncTableUrl(anchor);
        var url = window.location.origin + relUrl;
        copyShareUrl(shareBtn, shareStatus, url);
      });
    }

    try {
      var params = new URLSearchParams(window.location.search || "");
      selectOptionSafe(catSelect, params.get(paramCat));
      selectOptionSafe(subSelect, params.get("sub"));
      selectOptionSafe(sortSelect, params.get("sort"));
      var qSlug = params.get(paramSlug);
      if (qSlug) {
        var want = norm(qSlug);
        var exact = rows.some(function (r) {
          return norm(r.getAttribute("data-slug")) === want;
        });
        if (exact) pinnedSlug = want;
      }
    } catch (_e) {
      /* ignore URLSearchParams edge error */
    }

    applyFilters(false);

    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var href = a.getAttribute("href") || "";
      if (href.length > 1) {
        unlockTargetById(href.slice(1));
      }
    });
    window.addEventListener("hashchange", function () {
      if (window.location.hash && window.location.hash.length > 1) {
        unlockTargetById(window.location.hash.slice(1));
      }
    });
    if (window.location.hash && window.location.hash.length > 1) {
      unlockTargetById(window.location.hash.slice(1));
    }
  }

  /* 2. Characters page: Run & Challenge Planner 2.0 (presets + live ?param= sync + Copy Share Link) */
  function initRunPlanner(root) {
    var dataEl = qs("#msc-planner-data", root);
    if (!dataEl) return;
    var cfg;
    try {
      cfg = JSON.parse(dataEl.textContent || "{}");
    } catch (_e) {
      return;
    }
    var selChar = qs("#plan-char", root);
    var selDiff = qs("#plan-diff", root);
    var selSpeed = qs("#plan-speed", root);
    var selGoal = qs("#plan-goal", root);
    var outBox = qs("#planner-output", root);
    var shareBtn = qs('[data-action="share-planner"]', root);
    var shareStatus = qs('[data-role="planner-share-status"]', root);
    var presetBtns = qsa("[data-plan-preset]", root);
    if (!selChar || !selDiff || !selSpeed || !selGoal || !outBox) return;

    var PRESETS = {
      "first-clear": { char: "jeremy", diff: "0", speed: "1.0", goal: "standard" },
      "perry-2hp": { char: "perry", diff: "0", speed: "1.0", goal: "standard" },
      "wally-x3": { char: "wally", diff: "0", speed: "3.0", goal: "score10k" },
      "secret-portal": { char: "jeremy", diff: "0", speed: "1.5", goal: "portal" },
      "diff3-destroyer": { char: "wally", diff: "3", speed: "1.0", goal: "standard" }
    };

    var charBySlug = {};
    (cfg.characters || []).forEach(function (c) {
      charBySlug[c.slug] = c;
    });
    var achByApi = {};
    (cfg.achievements || []).forEach(function (a) {
      achByApi[a.api_name] = a;
    });
    var diffByLv = {};
    (cfg.difficulties || []).forEach(function (d) {
      diffByLv[String(d.level)] = d;
    });
    var speedById = {};
    (cfg.speeds || []).forEach(function (s) {
      speedById[String(s.id)] = s;
    });

    var activePreset = "";

    function syncPresetUI() {
      presetBtns.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-plan-preset") === activePreset ? "true" : "false");
      });
    }

    function syncUrl() {
      try {
        var params = new URLSearchParams(window.location.search || "");
        params.set("char", selChar.value);
        params.set("diff", selDiff.value);
        params.set("speed", selSpeed.value);
        params.set("goal", selGoal.value);
        if (activePreset) params.set("preset", activePreset);
        else params.delete("preset");
        return replaceUrlParams(params, "#run-planner");
      } catch (_e) {
        return window.location.pathname + "#run-planner";
      }
    }

    function render(shouldSync) {
      var ch = charBySlug[selChar.value] || (cfg.characters || [])[0];
      var df = diffByLv[selDiff.value] || (cfg.difficulties || [])[0];
      var sp = speedById[selSpeed.value] || (cfg.speeds || [])[0];
      var goal = selGoal.value || "standard";
      if (!ch || !df || !sp) return;

      var unlockApis = [];
      if (ch.achievement_api) unlockApis.push(ch.achievement_api);
      if (df.achievement_api) unlockApis.push(df.achievement_api);
      if (sp.achievement_api) unlockApis.push(sp.achievement_api);
      if (goal === "portal") {
        unlockApis.push("beatKing");
        unlockApis.push("beatHive");
      } else if (goal === "score10k") {
        unlockApis.push("score5k");
        unlockApis.push("score10k");
      } else {
        unlockApis.push("beatKing");
      }

      var seen = {};
      var unlocks = [];
      unlockApis.forEach(function (api) {
        if (!seen[api] && achByApi[api]) {
          seen[api] = true;
          unlocks.push(achByApi[api]);
        }
      });

      var prep = [];
      var costs = cfg.ichor_preview_costs || {};
      var ghCost = costs.grow_heart_r1 != null ? costs.grow_heart_r1 : 100;
      var mhCost = costs.match_heal_r1 != null ? costs.match_heal_r1 : 50;
      var hhCoin = cfg.rocket_half_heart_coin != null ? cfg.rocket_half_heart_coin : 200;
      if (ch.base_hp <= 2) {
        prep.push(
          "Buy Grow Heart (" +
            ghCost +
            " Ichor at Rank 1 in EA preview UI) before starting—" +
            ch.name +
            " starts at " +
            ch.base_hp +
            " base HP in Patch " +
            (cfg.version || "1.0") +
            "."
        );
      } else {
        prep.push(ch.name + " starts with " + ch.base_hp + " base HP (" + ch.skill_name + ").");
      }
      if (parseInt(df.level, 10) >= 2 || goal === "portal") {
        prep.push("Unlock Formation Bonus and Scouts in the Ichor Shop so you can afford Match Burst upgrades before Level 2 and enter the post-Level-3 portal healthy.");
      } else {
        prep.push(
          "Grab Match Heal Rank 1 (" +
            mhCost +
            " Ichor in EA preview UI) and Formation Bonus first to stop spending early Rocket coins on " +
            hhCoin +
            "-coin half hearts."
        );
      }
      if (sp.score_bonus) {
        prep.push(sp.label + " activates Beta 0.11+ speed score bonuses—pair with Wally shield walls or Boosters if patterns feel tight.");
      } else if (goal === "score10k") {
        prep.push("Tip: Switching speed above x1.0 enables the score bonus needed to reach 5,000–10,000 score milestones faster.");
      }

      while (outBox.firstChild) outBox.removeChild(outBox.firstChild);

      var h3 = document.createElement("h3");
      h3.textContent = ch.name + " · " + df.label + " · " + sp.label;
      outBox.appendChild(h3);

      var p1 = document.createElement("p");
      p1.textContent = "Base HP: " + ch.base_hp + " · Active Mechanic: " + ch.skill_exact;
      outBox.appendChild(p1);

      var p2 = document.createElement("p");
      p2.textContent = "Recommended Ichor & Run Plan: " + prep.join(" ");
      outBox.appendChild(p2);

      var p3 = document.createElement("p");
      p3.textContent = "Targeted Steam Achievements (" + unlocks.length + " eligible on a clear):";
      outBox.appendChild(p3);

      var ul = document.createElement("ul");
      ul.className = "planner-ach-list";
      unlocks.forEach(function (a) {
        var li = document.createElement("li");
        li.textContent = a.name + " (" + a.global_percent.toFixed(1) + "% global) — " + a.description;
        ul.appendChild(li);
      });
      outBox.appendChild(ul);

      var deepRow = document.createElement("p");
      deepRow.className = "planner-deep-links";
      var guideHref =
        ch.slug === "perry"
          ? "/match-shot-chimera/perry-build/"
          : ch.slug === "wally"
          ? "/match-shot-chimera/wally-build/"
          : "/match-shot-chimera/beginners-guide/";
      var guideLabel =
        ch.slug === "perry"
          ? "Open full Perry 2-HP Build Guide"
          : ch.slug === "wally"
          ? "Open full Wally Shield Wall Build Guide"
          : "Open Beginner & Jeremy Starter Guide";
      var a1 = document.createElement("a");
      a1.href = guideHref;
      a1.textContent = guideLabel;
      deepRow.appendChild(a1);
      if (goal === "portal") {
        deepRow.appendChild(document.createTextNode(" · "));
        var a2 = document.createElement("a");
        a2.href = "/match-shot-chimera/final-boss-portal-ending/";
        a2.textContent = "Open Final Boss Portal & Ending Guide";
        deepRow.appendChild(a2);
      } else if (goal === "score10k" || sp.score_bonus) {
        deepRow.appendChild(document.createTextNode(" · "));
        var a3 = document.createElement("a");
        a3.href =
          "/match-shot-chimera/speed-score-10k-guide/?char=" +
          encodeURIComponent(ch.slug) +
          "&speed=" +
          encodeURIComponent(sp.id) +
          "&goal=" +
          encodeURIComponent(goal === "score10k" ? "score10k" : "speed3") +
          "#speed-planner";
        a3.textContent = "Open Speed & 10k Score Calculator";
        deepRow.appendChild(a3);
      }
      outBox.appendChild(deepRow);

      syncPresetUI();
      if (shouldSync) syncUrl();
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var pid = btn.getAttribute("data-plan-preset") || "";
        var p = PRESETS[pid];
        if (!p) return;
        activePreset = pid;
        selectOptionSafe(selChar, p.char);
        selectOptionSafe(selDiff, p.diff);
        selectOptionSafe(selSpeed, p.speed);
        selectOptionSafe(selGoal, p.goal);
        render(true);
      });
    });

    [selChar, selDiff, selSpeed, selGoal].forEach(function (el) {
      el.addEventListener("change", function () {
        activePreset = "";
        render(true);
      });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var relUrl = syncUrl();
        var url = window.location.origin + relUrl;
        copyShareUrl(shareBtn, shareStatus, url);
      });
    }

    try {
      var params = new URLSearchParams(window.location.search || "");
      var qPreset = norm(params.get("preset"));
      if (qPreset && Object.prototype.hasOwnProperty.call(PRESETS, qPreset)) {
        activePreset = qPreset;
        var pp = PRESETS[qPreset];
        selectOptionSafe(selChar, pp.char);
        selectOptionSafe(selDiff, pp.diff);
        selectOptionSafe(selSpeed, pp.speed);
        selectOptionSafe(selGoal, pp.goal);
      }
      selectOptionSafe(selChar, params.get("char"));
      selectOptionSafe(selDiff, params.get("diff"));
      selectOptionSafe(selSpeed, params.get("speed"));
      selectOptionSafe(selGoal, params.get("goal"));
    } catch (_e) {
      /* ignore */
    }

    render(false);
  }

  /* 3. Economy page: Zero-Storage URL-Shareable Ichor Spend & Big Gains (10 Upgrades) Planner */
  function initIchorPlanner(root) {
    var dataEl = qs("#msc-ichor-data", root);
    if (!dataEl) return;
    var cfg;
    try {
      cfg = JSON.parse(dataEl.textContent || "{}");
    } catch (_e) {
      return;
    }
    var boxes = qsa('input[type="checkbox"][data-ichor-id]', root);
    var presetBtns = qsa("[data-ichor-preset]", root);
    var clearBtn = qs('[data-action="clear-ichor"]', root);
    var shareBtn = qs('[data-action="share-ichor"]', root);
    var shareStatus = qs('[data-role="ichor-share-status"]', root);
    var outBox = qs("#ichor-planner-output", root);
    if (!boxes.length || !outBox) return;

    var stepById = {};
    (cfg.steps || []).forEach(function (s) {
      stepById[s.id] = s;
    });
    var PRESETS = {
      "first-clear": ["mh1", "gh1", "fb", "scouts"],
      "perry-2hp": ["mh1", "gh1", "gh2", "fb", "scouts", "rev1"],
      "coin-fix": ["fb", "scouts", "mh1", "da1"],
      "big-gains-10": ["mh1", "gh1", "fb", "scouts", "da1", "da2", "boost1", "fast1", "rev1", "gh2"]
    };
    var activePreset = "";

    function selectedIds() {
      return boxes
        .filter(function (b) {
          return b.checked;
        })
        .map(function (b) {
          return b.getAttribute("data-ichor-id");
        });
    }

    function syncUrl() {
      try {
        var params = new URLSearchParams(window.location.search || "");
        var ids = selectedIds();
        params.set("ichor", ids.length ? ids.join(",") : "none");
        if (activePreset) params.set("preset", activePreset);
        else params.delete("preset");
        return replaceUrlParams(params, "#ichor-planner");
      } catch (_e) {
        return window.location.pathname + "#ichor-planner";
      }
    }

    function render(shouldSync) {
      var ids = selectedIds();
      var knownTotal = 0;
      var knownCount = 0;
      var unprintedCount = 0;
      var hasFb = false;
      var hasScouts = false;
      var hasGh1 = false;
      var hasMh1 = false;

      ids.forEach(function (id) {
        var st = stepById[id];
        if (!st) return;
        if (typeof st.known_ea_cost === "number") {
          knownTotal += st.known_ea_cost;
          knownCount += 1;
        } else {
          unprintedCount += 1;
        }
        if (id === "fb") hasFb = true;
        if (id === "scouts") hasScouts = true;
        if (id === "gh1") hasGh1 = true;
        if (id === "mh1") hasMh1 = true;
      });

      var totalPicked = ids.length;
      var bigGainsLeft = Math.max(0, 10 - totalPicked);
      var advice = [];
      if (!hasFb || !hasScouts) {
        advice.push(
          "Economy gap: add Formation Bonus and Scouts so early runs clear the " +
            (cfg.rocket_half_heart_coin || 200) +
            "-coin Rocket floor and fund Match Burst weapons."
        );
      } else {
        advice.push("Economy engine ready: Formation Bonus + Scouts cover early Rocket upgrades and 1,000-coin saving.");
      }
      if (!hasGh1) {
        advice.push(
          "Durability note: add Grow Heart Rank 1 before pushing Perry (" +
            (cfg.perry_hp || 2) +
            " base HP in Patch " +
            (cfg.version || "1.0") +
            ")."
        );
      }
      if (!hasMh1) {
        advice.push("Sustain note: Match Heal Rank 1 is the cheapest EA preview sustain buy and replaces expensive Rocket heals.");
      }
      if (bigGainsLeft === 0) {
        advice.push("Big Gains milestone reached: 10+ Ichor upgrades selected.");
      } else {
        advice.push("Big Gains progress: " + totalPicked + "/10 upgrades selected (" + bigGainsLeft + " more needed for the 10-upgrade achievement).");
      }

      while (outBox.firstChild) outBox.removeChild(outBox.firstChild);

      var h3 = document.createElement("h3");
      h3.textContent =
        "Selected: " +
        totalPicked +
        " Ichor Upgrades · Known EA Preview Subtotal: " +
        knownTotal +
        " Ichor";
      outBox.appendChild(h3);

      var pScope = document.createElement("p");
      pScope.textContent =
        "Cost breakdown: " +
        knownCount +
        " selected item(s) have published EA preview UI prices totaling " +
        knownTotal +
        " Ichor; " +
        unprintedCount +
        " selected item(s) have no published 1.0 Ichor price in official patch notes (not counted as 0).";
      outBox.appendChild(pScope);

      var pAdv = document.createElement("p");
      pAdv.textContent = advice.join(" ");
      outBox.appendChild(pAdv);

      presetBtns.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-ichor-preset") === activePreset ? "true" : "false");
      });
      if (shouldSync) syncUrl();
    }

    function applyIds(list) {
      var want = {};
      list.forEach(function (id) {
        want[norm(id)] = true;
      });
      boxes.forEach(function (b) {
        b.checked = Boolean(want[norm(b.getAttribute("data-ichor-id"))]);
      });
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var pid = btn.getAttribute("data-ichor-preset") || "";
        if (!Object.prototype.hasOwnProperty.call(PRESETS, pid)) return;
        activePreset = pid;
        applyIds(PRESETS[pid]);
        render(true);
      });
    });

    boxes.forEach(function (b) {
      b.addEventListener("change", function () {
        activePreset = "";
        render(true);
      });
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        activePreset = "";
        applyIds([]);
        render(true);
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var relUrl = syncUrl();
        var url = window.location.origin + relUrl;
        copyShareUrl(shareBtn, shareStatus, url);
      });
    }

    try {
      var params = new URLSearchParams(window.location.search || "");
      var qPreset = norm(params.get("preset"));
      var qIchor = params.get("ichor");
      if (qIchor !== null) {
        if (norm(qIchor) === "none" || norm(qIchor) === "") {
          activePreset = "";
          applyIds([]);
        } else {
          applyIds(qIchor.split(","));
        }
      } else if (qPreset && Object.prototype.hasOwnProperty.call(PRESETS, qPreset)) {
        activePreset = qPreset;
        applyIds(PRESETS[qPreset]);
      } else {
        activePreset = "first-clear";
        applyIds(PRESETS["first-clear"]);
      }
    } catch (_e) {
      applyIds(PRESETS["first-clear"]);
    }

    render(false);
  }

  /* 4. Achievements page: Zero-Storage URL-Shareable 29-Achievement Progress Checklist & Next-Run Recommender */
  function initAchTracker(root) {
    var checkboxes = qsa('input[type="checkbox"][data-ach-api]', root);
    var summaryEl = qs("#ach-progress-summary", root);
    var barFill = qs("#ach-progress-fill", root);
    var nextEl = qs("#ach-next-recommendation", root);
    var presetBtns = qsa("[data-ach-preset]", root);
    var clearBtn = qs('[data-action="clear-ach"]', root);
    var shareBtn = qs('[data-action="share-ach"]', root);
    var shareStatus = qs('[data-role="ach-share-status"]', root);
    if (!checkboxes.length || !summaryEl) return;

    var PRESETS = {
      "phase1": ["beatCrab", "beatSkull", "beatKing", "winDifficulty0", "winAsJeremy", "score1k", "score3k", "buy10IchorUpgrades"],
      "phase2": ["beatCrab", "beatCarp", "beatSkull", "beatFactory", "beatKing", "winDifficulty0", "winAsJeremy", "winAsWally", "winAsPerry", "winAs3", "score1k", "score3k", "playerLevel15", "buy10IchorUpgrades"],
      "phase3": ["beatCrab", "beatCarp", "beatSkull", "beatFactory", "beatKing", "beatHive", "winDifficulty0", "winAsJeremy", "winAsWally", "winAsPerry", "winAs3", "winSpeed1_5", "winSpeed2", "winSpeed2_5", "winSpeed3", "score1k", "score3k", "score5k", "score10k", "playerLevel15", "buy10IchorUpgrades"]
    };
    var activePreset = "";

    function doneSet() {
      var s = {};
      checkboxes.forEach(function (cb) {
        if (cb.checked) s[cb.getAttribute("data-ach-api")] = true;
      });
      return s;
    }

    function syncUrl(hashOverride) {
      try {
        var params = new URLSearchParams(window.location.search || "");
        var doneList = Object.keys(doneSet());
        if (doneList.length) params.set("done", doneList.join(","));
        else params.delete("done");
        return replaceUrlParams(params, hashOverride);
      } catch (_e) {
        return window.location.pathname + (hashOverride || "");
      }
    }

    function render(shouldSync) {
      var done = doneSet();
      var total = checkboxes.length;
      var count = Object.keys(done).length;
      var pct = total ? Math.round((count / total) * 100) : 0;

      summaryEl.textContent =
        "Tracked progress: " + count + " / " + total + " achievements (" + pct + "%) — saved in URL only (zero cookies/storage).";
      if (barFill) {
        barFill.style.width = pct + "%";
      }

      if (nextEl) {
        var recTitle = "";
        var recHref = "";
        if (!done.winDifficulty0 || !done.winAsJeremy) {
          recTitle = "Next best run: Jeremy on Difficulty 0 (unlocks First Win, Jeremy the Great, Crab/Deadeye/King).";
          recHref = "/match-shot-chimera/characters/?preset=first-clear#run-planner";
        } else if (!done.beatHive) {
          recTitle = "Next best run: Enter the post-Level-3 portal to clear Final Boss (Homeworld) and unlock the 1.0 ending.";
          recHref = "/match-shot-chimera/final-boss-portal-ending/";
        } else if (!done.winAsPerry) {
          recTitle = "Next best run: Perry on Difficulty 0 after Grow Heart Rank 1 (unlocks Reflector).";
          recHref = "/match-shot-chimera/perry-build/";
        } else if (!done.winAsWally || !done.winSpeed3 || !done.score10k) {
          recTitle = "Next best run: Wally on Difficulty 0 + x2–x3 Speed to stack Wally Was Here, Speed tiers, and 5k/10k Ascendant.";
          recHref = "/match-shot-chimera/speed-score-10k-guide/?char=wally&speed=3.0&goal=score10k#speed-planner";
        } else if (!done.winDifficulty3) {
          recTitle = "Next best run: Wally or Jeremy on Difficulty 1 → 3 for Stepping Up, Bravery, and The Destroyer.";
          recHref = "/match-shot-chimera/characters/?preset=diff3-destroyer#run-planner";
        } else {
          recTitle = "Core milestones checked! Mop up remaining cumulative coin or 10-win milestones.";
          recHref = "/match-shot-chimera/ichor-shop-and-upgrades/";
        }
        while (nextEl.firstChild) nextEl.removeChild(nextEl.firstChild);
        nextEl.appendChild(document.createTextNode(recTitle + " "));
        var a = document.createElement("a");
        a.href = recHref;
        a.textContent = "Open route guide";
        nextEl.appendChild(a);
      }

      presetBtns.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-ach-preset") === activePreset ? "true" : "false");
      });
      if (shouldSync) syncUrl();
    }

    function applyList(list) {
      var want = {};
      list.forEach(function (k) {
        want[norm(k)] = true;
      });
      checkboxes.forEach(function (cb) {
        cb.checked = Boolean(want[norm(cb.getAttribute("data-ach-api"))]);
      });
    }

    checkboxes.forEach(function (cb) {
      cb.addEventListener("change", function () {
        activePreset = "";
        render(true);
      });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var pid = btn.getAttribute("data-ach-preset") || "";
        if (!Object.prototype.hasOwnProperty.call(PRESETS, pid)) return;
        activePreset = pid;
        applyList(PRESETS[pid]);
        render(true);
      });
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        activePreset = "";
        applyList([]);
        render(true);
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var relUrl = syncUrl("#ach-tracker");
        var url = window.location.origin + relUrl;
        copyShareUrl(shareBtn, shareStatus, url);
      });
    }

    try {
      var params = new URLSearchParams(window.location.search || "");
      var qDone = params.get("done");
      if (qDone) {
        applyList(qDone.split(","));
      }
    } catch (_e) {
      /* ignore */
    }

    render(false);
  }

  /* 5. Speed & 10k Score page: Interactive Target, Speed & 1,000-Coin Banking Planner */
  function initSpeedPlanner(root) {
    var dataEl = qs("#msc-speed-data", root);
    if (!dataEl) return;
    var cfg;
    try {
      cfg = JSON.parse(dataEl.textContent || "{}");
    } catch (_e) {
      return;
    }
    var selGoal = qs("#sp-goal", root);
    var selChar = qs("#sp-char", root);
    var selSpeed = qs("#sp-speed", root);
    var outBox = qs("#speed-planner-output", root);
    var shareBtn = qs('[data-action="share-speed"]', root);
    var shareStatus = qs('[data-role="speed-share-status"]', root);
    if (!selGoal || !selChar || !selSpeed || !outBox) return;

    var charBySlug = {};
    (cfg.characters || []).forEach(function (c) {
      charBySlug[c.slug] = c;
    });

    function syncUrl() {
      try {
        var params = new URLSearchParams(window.location.search || "");
        params.set("goal", selGoal.value);
        params.set("char", selChar.value);
        params.set("speed", selSpeed.value);
        return replaceUrlParams(params, "#speed-planner");
      } catch (_e) {
        return window.location.pathname + "#speed-planner";
      }
    }

    function render(shouldSync) {
      var goal = selGoal.value || "score10k";
      var ch = charBySlug[selChar.value] || (cfg.characters || [])[0];
      var speed = selSpeed.value || "2.0";
      var speedNum = parseFloat(speed) || 1.0;
      if (!ch) return;

      var diffAdvice = "Difficulty 0 (Standard)";
      var scoutAdvice = "Pick Coin Scouts in Level 1–2";
      var rocketAdvice = "Skip " + (cfg.rocket_half_heart_coin || 200) + "-coin Half Hearts; invest in 1 primary Match Burst weapon.";
      var scoreNote = "";
      var achTargets = [];

      if (goal === "score5k") {
        achTargets = ["Arrived (5,000 Score)", "Power Whelming (3,000 Score)"];
        scoreNote = speedNum >= 1.5
          ? "At x" + speed + " speed, Beta 0.11+ speed score bonuses help cross 5,000 on a full Level 3 clear."
          : "Raise speed to at least x1.5 or x2.0 to activate Beta 0.11+ speed score bonuses for 5,000 points.";
      } else if (goal === "score10k") {
        achTargets = ["Ascendant (10,000 Score)", "Arrived (5,000 Score)", "Homeworld (4th Boss Portal)"];
        scoutAdvice = "Pick Coin Scouts in Level 1 to fund a Level 3 Match Burst, then enter the post-Level-3 portal for bonus 4th-boss score.";
        scoreNote = speedNum >= 2.0
          ? "At x" + speed + " speed on Difficulty 0, combine match-3 chains with the 4th boss portal to push 10,000 points."
          : "Switch to x2.0–x3.0 speed on Difficulty 0—x1.0/x1.5 rarely generates enough base score for 10,000.";
      } else if (goal === "coin1k") {
        achTargets = ["Big Ticket Item (1,000 Coin Single Item)", "Big Spender (10,000 Cumulative Coin)"];
        scoutAdvice = "Unlock Formation Bonus + Scouts in the Ichor Shop and favor Coin Scouts across Levels 1–2 to keep your coin bankroll climbing.";
        rocketAdvice = "Skip optional " + (cfg.rocket_half_heart_coin || 200) + "/" + (cfg.rocket_full_heart_coin || 400) + "-coin Rocket heals when Match Heal keeps you healthy; exact 1,000-coin item names are not listed in patch notes, so hold cash until a 1,000-coin item appears.";
        scoreNote = "Difficulty 0 at x1.0–x1.5 speed makes careful Formation Bonus aiming easier while you save coins toward the 1,000-coin achievement threshold.";
      } else {
        achTargets = ["That was too fast. (x3 Speed)", "FAST (x2.5)", "GOTTA GO (x2)", "Speedster (x1.5)"];
        scoutAdvice = "Grab Coin Scouts early for Match Burst burst clears so you spend less time dodging high-speed bosses.";
        scoreNote = ch.slug === "wally"
          ? "Wally (3 HP + 2-hit Shield Wall) is the safest high-speed pick—absorb dense volleys to drop walls."
          : ch.slug === "perry"
          ? "Perry starts at " + ch.base_hp + " HP in Patch " + (cfg.version || "1.0") + "; unlock Grow Heart + Revive before x2.5–x3.0 speed."
          : "Jeremy pairs well with Boosters + Match Heal on high speed to melt bosses during Focus Fire windows.";
      }

      while (outBox.firstChild) outBox.removeChild(outBox.firstChild);

      var h3 = document.createElement("h3");
      h3.textContent = ch.name + " (" + ch.base_hp + " HP) · x" + speed + " Speed · " + diffAdvice;
      outBox.appendChild(h3);

      var p1 = document.createElement("p");
      p1.textContent = "Speed & Scoring Strategy: " + scoreNote;
      outBox.appendChild(p1);

      var p2 = document.createElement("p");
      p2.textContent = "Scout & Rocket Economy Rule: " + scoutAdvice + " " + rocketAdvice;
      outBox.appendChild(p2);

      var p3 = document.createElement("p");
      p3.textContent = "Target Milestones:";
      outBox.appendChild(p3);

      var ul = document.createElement("ul");
      ul.className = "planner-ach-list";
      achTargets.forEach(function (t) {
        var li = document.createElement("li");
        li.textContent = t;
        ul.appendChild(li);
      });
      outBox.appendChild(ul);

      if (shouldSync) syncUrl();
    }

    [selGoal, selChar, selSpeed].forEach(function (el) {
      el.addEventListener("change", function () {
        render(true);
      });
    });

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var relUrl = syncUrl();
        var url = window.location.origin + relUrl;
        copyShareUrl(shareBtn, shareStatus, url);
      });
    }

    try {
      var params = new URLSearchParams(window.location.search || "");
      selectOptionSafe(selGoal, params.get("goal"));
      selectOptionSafe(selChar, params.get("char"));
      selectOptionSafe(selSpeed, params.get("speed"));
    } catch (_e) {
      /* ignore */
    }

    render(false);
  }

  document.addEventListener("DOMContentLoaded", function () {
    qsa("[data-msc-table]").forEach(initFilterTable);
    qsa("[data-msc-planner]").forEach(initRunPlanner);
    qsa("[data-msc-ichor-planner]").forEach(initIchorPlanner);
    qsa("[data-msc-ach-tracker]").forEach(initAchTracker);
    qsa("[data-msc-speed-planner]").forEach(initSpeedPlanner);
  });
})();
