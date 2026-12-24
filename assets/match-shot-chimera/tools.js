/* Match Shot Chimera — Local zero-network, zero-storage interactive filters & Run Planner */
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

  /* Generic filterable & sortable table engine with exact data-slug deep-link + anchor auto-unlock */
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

    function applyFilters() {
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
        applyFilters();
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
        applyFilters();
      });
    }
    if (catSelect) {
      catSelect.addEventListener("change", function () {
        applyFilters();
      });
    }
    if (subSelect) {
      subSelect.addEventListener("change", function () {
        applyFilters();
      });
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", applyFilters);
    }
    qsa("[data-cat-chip]", container).forEach(function (chip) {
      chip.addEventListener("click", function () {
        pinnedSlug = "";
        if (catSelect) {
          catSelect.value = chip.getAttribute("data-cat-chip") || "all";
        }
        applyFilters();
      });
    });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (catSelect) catSelect.value = "all";
        if (subSelect) subSelect.value = "all";
        if (sortSelect) sortSelect.value = "default";
        applyFilters();
      });
    }

    /* Read initial URL query parameters (e.g. ?cat=Bosses or ?boss=carpy-die-em) */
    try {
      var params = new URLSearchParams(window.location.search || "");
      var qCat = params.get(paramCat);
      var qSub = params.get("sub");
      var qSlug = params.get(paramSlug);
      if (qCat && catSelect) {
        qsa("option", catSelect).forEach(function (opt) {
          if (norm(opt.value) === norm(qCat)) catSelect.value = opt.value;
        });
      }
      if (qSub && subSelect) {
        qsa("option", subSelect).forEach(function (opt) {
          if (norm(opt.value) === norm(qSub)) subSelect.value = opt.value;
        });
      }
      if (qSlug) {
        var want = norm(qSlug);
        var exact = rows.some(function (r) {
          return norm(r.getAttribute("data-slug")) === want;
        });
        if (exact) {
          pinnedSlug = want;
        }
      }
    } catch (_e) {
      /* ignore URLSearchParams edge error */
    }

    applyFilters();

    /* Listen to in-page anchor clicks & hashchange so hidden filtered rows auto-unlock */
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

  /* Characters page: Run & Challenge Planner */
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
    if (!selChar || !selDiff || !selSpeed || !selGoal || !outBox) return;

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

    function render() {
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

      /* Deduplicate while keeping order */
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
    }

    /* Optional ?char= deep-link support */
    try {
      var params = new URLSearchParams(window.location.search || "");
      var qChar = norm(params.get("char"));
      if (qChar && charBySlug[qChar]) {
        selChar.value = qChar;
      }
    } catch (_e) {
      /* ignore */
    }

    [selChar, selDiff, selSpeed, selGoal].forEach(function (el) {
      el.addEventListener("change", render);
    });
    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    qsa("[data-msc-table]").forEach(initFilterTable);
    qsa("[data-msc-planner]").forEach(initRunPlanner);
  });
})();
