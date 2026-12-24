/* Metro Madness local read-only interactive tools (zero network, zero cookies).
 * 1. Secret Combo Checker (data-driven from #mm-combo-rules JSON payload).
 * 2. Props Filter Table (category, Smelly & sort).
 * 3. Cards & Builds Filter Table (category, archetype & sort).
 * 4. Achievements Filter, Sort & In-Memory Checklist Tracker.
 */
(function () {
  "use strict";

  function qs(sel, root) {
    return (root || document).querySelector(sel);
  }
  function qsa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }
  function getParam(name) {
    try {
      return new URLSearchParams(window.location.search).get(name) || "";
    } catch (_) {
      return "";
    }
  }

  /* 1. Data-driven Secret Combo Checker */
  function initComboChecker() {
    var box = qs("#mm-combo-checker");
    if (!box) return;
    var s1 = qs("#mm-prop-1", box);
    var s2 = qs("#mm-prop-2", box);
    var s3 = qs("#mm-prop-3", box);
    var out = qs("#mm-combo-output", box);
    var resetBtn = qs("#mm-combo-reset", box);
    var rulesEl = qs("#mm-combo-rules", box) || qs("#mm-combo-rules");
    if (!s1 || !s2 || !s3 || !out || !rulesEl) return;

    var rules;
    try {
      rules = JSON.parse(rulesEl.textContent || "{}");
    } catch (_) {
      return;
    }

    var groups = rules.prop_groups || {};
    var combos = Array.isArray(rules.secret_combos) ? rules.secret_combos : [];
    var bonus = rules.discovery_bonus;
    var mult = rules.repeat_multiplier;
    var crossPct = rules.cross_bonus_pct;
    var secretCount = combos.length;
    var version = rules.version || "";
    var snack = rules.snack_corner || {};
    var smelly = rules.smelly_rule || {};
    var defaultPreset = (combos[0] && Array.isArray(combos[0].preset_props) && combos[0].preset_props.length === 3)
      ? combos[0].preset_props
      : [s1.options[0].value, s2.options[0].value, s3.options[0].value];

    function fmt(tpl) {
      return String(tpl || "")
        .replace(/\{bonus\}/g, String(bonus))
        .replace(/\{mult\}/g, String(mult))
        .replace(/\{cross\}/g, String(crossPct))
        .replace(/\{version\}/g, String(version))
        .replace(/\{secret_count\}/g, String(secretCount));
    }

    function computeCounts(picks) {
      var counts = {};
      var groupNames = Object.keys(groups);
      picks.forEach(function (v) {
        counts[v] = (counts[v] || 0) + 1;
        for (var i = 0; i < groupNames.length; i += 1) {
          var g = groupNames[i];
          if (Array.isArray(groups[g]) && groups[g].indexOf(v) !== -1) {
            var gk = "group:" + g;
            counts[gk] = (counts[gk] || 0) + 1;
          }
        }
      });
      return counts;
    }

    function matchesRule(counts, matcher) {
      if (!matcher) return false;
      var keys = Object.keys(matcher);
      if (!keys.length) return false;
      for (var i = 0; i < keys.length; i += 1) {
        var k = keys[i];
        var req = matcher[k];
        if (k.indexOf("min_") === 0) {
          var field = k.slice(4);
          if ((counts[field] || 0) < req) return false;
        } else {
          if ((counts[k] || 0) !== req) return false;
        }
      }
      return true;
    }

    function setPicks(arr) {
      if (arr && arr.length === 3) {
        s1.value = arr[0];
        s2.value = arr[1];
        s3.value = arr[2];
      }
    }

    function evaluate() {
      var picks = [s1.value, s2.value, s3.value];
      var labels = [
        s1.options[s1.selectedIndex].textContent,
        s2.options[s2.selectedIndex].textContent,
        s3.options[s3.selectedIndex].textContent
      ];
      var counts = computeCounts(picks);
      var uniqueCount = new Set(picks).size;

      out.textContent = "";
      var h = document.createElement("strong");
      var p = document.createElement("p");
      p.style.margin = "6px 0 0";

      var matchedSecret = null;
      for (var i = 0; i < combos.length; i += 1) {
        if (matchesRule(counts, combos[i].matcher)) {
          matchedSecret = combos[i];
          break;
        }
      }

      if (matchedSecret) {
        out.setAttribute("data-state", "secret");
        h.textContent =
          "Secret Combo Unlocked: " + matchedSecret.name +
          " (+" + bonus + " discovery, \u00d7" + mult + " ongoing)";
        p.textContent = fmt(matchedSecret.checker_note);
      } else if (matchesRule(counts, snack.matcher)) {
        out.setAttribute("data-state", "synergy");
        h.textContent =
          "Card Synergy Match: " + (snack.card_required || snack.name || "Card Synergy") +
          " (\u00d7" + mult + " when holding the " + (snack.card_required || snack.name || "card") + " card)";
        p.textContent =
          "Not one of the " + secretCount + " hidden Secret Sets. " + fmt(snack.effect);
      } else if (matchesRule(counts, smelly.matcher)) {
        out.setAttribute("data-state", "smelly");
        h.textContent = "Smelly Risk Warning (" + labels.join(" + ") + ")";
        p.textContent = fmt(smelly.note);
      } else if (uniqueCount === 1) {
        out.setAttribute("data-state", "neutral");
        h.textContent = "No Cross Bonus: Three identical props (" + labels[0] + ")";
        p.textContent =
          "In v" + version + ", two props of the same kind do not stack circle bonuses. " +
          "Swap in a different prop type for +" + crossPct + "% cross strength or load one of the " +
          secretCount + " Secret Sets above.";
      } else {
        out.setAttribute("data-state", "synergy");
        h.textContent =
          "Standard Cross Bonus (+" + crossPct + "% stronger on different overlapping props)";
        p.textContent =
          "These props do not trigger a 3-prop Secret Set, but any two different prop types whose circles cross boost each other by +" +
          crossPct + "% in v" + version + ".";
      }
      out.appendChild(h);
      out.appendChild(p);
    }

    [s1, s2, s3].forEach(function (sel) {
      sel.addEventListener("change", evaluate);
    });

    qsa("[data-preset-combo]", box).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var parts = (btn.getAttribute("data-preset-combo") || "").split(",");
        if (parts.length === 3) {
          setPicks(parts);
          evaluate();
        }
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        setPicks(defaultPreset);
        evaluate();
      });
    }

    var presetParam = getParam("combo");
    if (presetParam) {
      var btnMatch = qs('[data-combo-slug="' + presetParam.replace(/[^a-z0-9-]/gi, "") + '"]', box);
      if (btnMatch) {
        btnMatch.click();
      } else {
        setPicks(defaultPreset);
        evaluate();
      }
    } else {
      setPicks(defaultPreset);
      evaluate();
    }
  }

  /* 2. Generic Table Filter (Props, Cards, Achievements) */
  function initTableFilter(cfg) {
    var wrap = qs(cfg.rootSel);
    if (!wrap) return;
    var table = qs("table", wrap);
    var tbody = table ? qs("tbody", table) : null;
    if (!tbody) return;
    var rows = qsa("tr[data-slug]", tbody);
    var searchInput = qs(cfg.searchSel, wrap);
    var catSelect = cfg.catSel ? qs(cfg.catSel, wrap) : null;
    var extraSelect = cfg.extraSel ? qs(cfg.extraSel, wrap) : null;
    var sortSelect = cfg.sortSel ? qs(cfg.sortSel, wrap) : null;
    var statusEl = qs('[data-role="status"]', wrap);
    var emptyRow = qs("tr.mm-empty-row", tbody);
    var resetBtn = qs('[data-role="reset"]', wrap);
    var chips = qsa("[data-filter-chip]", wrap);

    function rowSearchText(tr) {
      return qsa("td, th", tr).map(function (c) {
        return (c.textContent || "").trim();
      }).join(" ").toLowerCase();
    }

    var rowMeta = rows.map(function (tr, idx) {
      return {
        el: tr,
        order: idx,
        slug: (tr.getAttribute("data-slug") || "").toLowerCase(),
        name: (tr.getAttribute("data-name") || tr.getAttribute("data-slug") || "").toLowerCase(),
        cat: (tr.getAttribute("data-cat") || "").toLowerCase(),
        extra: (tr.getAttribute("data-extra") || "").toLowerCase(),
        text: rowSearchText(tr)
      };
    });

    // Discard unknown deep-link slugs on init so they never shadow filters (A02)
    var rawSlug = cfg.slugParam ? getParam(cfg.slugParam).trim().toLowerCase() : "";
    var exactSlug = rowMeta.some(function (r) { return r.slug === rawSlug; }) ? rawSlug : "";

    function applySort() {
      if (!sortSelect) return;
      var mode = sortSelect.value || "default";
      var ordered = rowMeta.slice().sort(function (a, b) {
        if (mode === "name") return a.name.localeCompare(b.name);
        if (mode === "cat") return a.cat.localeCompare(b.cat) || a.name.localeCompare(b.name);
        return a.order - b.order;
      });
      ordered.forEach(function (item) {
        tbody.appendChild(item.el);
      });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var cat = catSelect ? catSelect.value.toLowerCase() : "all";
      var extra = extraSelect ? extraSelect.value.toLowerCase() : "all";
      var shown = 0;

      rowMeta.forEach(function (item) {
        var ok = true;
        if (exactSlug) {
          ok = item.slug === exactSlug;
        } else {
          if (cat && cat !== "all" && item.cat !== cat) ok = false;
          if (extra && extra !== "all" && item.extra.indexOf(extra) === -1) ok = false;
          if (q && item.text.indexOf(q) === -1) ok = false;
        }
        item.el.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + rowMeta.length + " " + cfg.noun;
      }
      chips.forEach(function (ch) {
        var val = (ch.getAttribute("data-filter-chip") || "").toLowerCase();
        var active = !exactSlug && val === cat;
        ch.classList.toggle("is-active", active);
        ch.setAttribute("aria-pressed", active ? "true" : "false");
      });
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        exactSlug = "";
        applyFilter();
      });
    }
    if (catSelect) {
      catSelect.addEventListener("change", function () {
        exactSlug = "";
        applyFilter();
      });
    }
    if (extraSelect) {
      extraSelect.addEventListener("change", function () {
        exactSlug = "";
        applyFilter();
      });
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        applySort();
        applyFilter();
      });
    }
    chips.forEach(function (ch) {
      ch.addEventListener("click", function () {
        exactSlug = "";
        if (catSelect) catSelect.value = ch.getAttribute("data-filter-chip") || "all";
        applyFilter();
      });
    });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        exactSlug = "";
        if (searchInput) searchInput.value = "";
        if (catSelect) catSelect.value = "all";
        if (extraSelect) extraSelect.value = "all";
        if (sortSelect) {
          sortSelect.value = "default";
          applySort();
        }
        applyFilter();
      });
    }

    // Unlock hidden target row when clicking in-page anchor
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var id = (a.getAttribute("href") || "").slice(1);
      if (!id) return;
      var target = document.getElementById(id);
      if (target && target.hidden && tbody.contains(target)) {
        exactSlug = "";
        if (searchInput) searchInput.value = "";
        if (catSelect) catSelect.value = "all";
        if (extraSelect) extraSelect.value = "all";
        applyFilter();
      }
    });

    // Apply initial query params
    var catParam = cfg.catParam ? getParam(cfg.catParam) : "";
    if (catParam && catSelect) {
      var opts = qsa("option", catSelect).map(function (o) { return o.value.toLowerCase(); });
      if (opts.indexOf(catParam.toLowerCase()) !== -1) {
        catSelect.value = catParam.toLowerCase();
      }
    }
    var extraParam = cfg.extraParam ? getParam(cfg.extraParam) : "";
    if (extraParam && extraSelect) {
      var eOpts = qsa("option", extraSelect).map(function (o) { return o.value.toLowerCase(); });
      if (eOpts.indexOf(extraParam.toLowerCase()) !== -1) {
        extraSelect.value = extraParam.toLowerCase();
      }
    }
    var qParam = cfg.qParam ? getParam(cfg.qParam) : "";
    if (qParam && searchInput) {
      searchInput.value = qParam;
    }

    applyFilter();
  }

  /* 3. Achievements Checklist Counter (session in-memory; zero cookies/storage) */
  function initAchievementsChecklist() {
    var wrap = qs("#mm-ach-tool");
    if (!wrap) return;
    var checks = qsa(".mm-ach-check", wrap);
    var counter = qs("#mm-ach-progress") || qs("#mm-ach-checked-count", wrap);
    var clearBtn = qs("#mm-ach-clear-checks", wrap);
    if (!checks.length || !counter) return;

    function updateCount() {
      var done = checks.filter(function (c) { return c.checked; }).length;
      counter.textContent = "Session checklist: " + done + " / " + checks.length + " checked";
    }

    checks.forEach(function (chk) {
      chk.addEventListener("change", function () {
        var row = chk.closest("tr");
        if (row) row.classList.toggle("mm-ach-done", chk.checked);
        updateCount();
      });
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        checks.forEach(function (chk) {
          chk.checked = false;
          var row = chk.closest("tr");
          if (row) row.classList.remove("mm-ach-done");
        });
        updateCount();
      });
    }

    updateCount();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initComboChecker();
    initTableFilter({
      rootSel: "#mm-props-tool",
      searchSel: "#mm-props-search",
      catSel: "#mm-props-cat",
      extraSel: "#mm-props-smelly",
      sortSel: "#mm-props-sort",
      slugParam: "prop",
      catParam: "cat",
      qParam: "q",
      noun: "props"
    });
    initTableFilter({
      rootSel: "#mm-cards-tool",
      searchSel: "#mm-cards-search",
      catSel: "#mm-cards-cat",
      extraSel: "#mm-cards-build",
      sortSel: "#mm-cards-sort",
      slugParam: "card",
      catParam: "cat",
      extraParam: "build",
      qParam: "q",
      noun: "cards"
    });
    initTableFilter({
      rootSel: "#mm-ach-tool",
      searchSel: "#mm-ach-search",
      catSel: "#mm-ach-cat",
      sortSel: "#mm-ach-sort",
      slugParam: "ach",
      catParam: "cat",
      qParam: "q",
      noun: "achievements"
    });
    initAchievementsChecklist();
  });
})();
