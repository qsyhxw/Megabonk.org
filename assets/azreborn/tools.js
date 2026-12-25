/* Azeroth Survivors Reborn (AzReborn) local in-memory tools.
   Zero network requests, zero cookies, zero localStorage. */
(function () {
  "use strict";

  function norm(s) {
    return (s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function rowSearchText(tr) {
    var parts = [];
    var cells = tr.querySelectorAll("th, td");
    for (var i = 0; i < cells.length; i++) {
      parts.push((cells[i].textContent || "").trim());
    }
    if (tr.dataset.slug) parts.push(tr.dataset.slug);
    return norm(parts.join(" "));
  }

  function unlockHashTarget(container) {
    var hash = window.location.hash;
    if (!hash || hash.length < 2) return;
    var el = document.getElementById(hash.slice(1));
    if (!el) return;
    if (el.hidden || el.style.display === "none") {
      var resetBtn = container.querySelector("[data-reset-filter]");
      if (resetBtn) resetBtn.click();
    }
    var prev = container.querySelectorAll(".is-highlight");
    for (var i = 0; i < prev.length; i++) prev[i].classList.remove("is-highlight");
    el.classList.add("is-highlight");
    if (typeof el.scrollIntoView === "function") {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  /* 1. Generic Filter + Sort Table Controller (Tier List, Legends, Sets, Zones) */
  function initFilterTables() {
    var wraps = document.querySelectorAll("[data-azr-filter]");
    for (var w = 0; w < wraps.length; w++) {
      (function (wrap) {
        var tbody = wrap.querySelector("tbody");
        if (!tbody) return;
        var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
        var emptyRow = tbody.querySelector("tr[data-empty-row]");
        var searchInput = wrap.querySelector("[data-filter-search]");
        var selects = Array.prototype.slice.call(wrap.querySelectorAll("select[data-filter-key]"));
        var sortSelect = wrap.querySelector("select[data-sort-select]");
        var statusEl = wrap.querySelector("[data-filter-status]");
        var resetBtn = wrap.querySelector("[data-reset-filter]");
        var exactSlug = "";

        var params = new URLSearchParams(window.location.search);
        var slugParam = wrap.getAttribute("data-slug-param");
        if (slugParam && params.get(slugParam)) {
          exactSlug = norm(params.get(slugParam));
        }
        selects.forEach(function (sel) {
          var pKey = sel.getAttribute("data-param");
          if (pKey && params.get(pKey)) {
            var want = norm(params.get(pKey));
            for (var i = 0; i < sel.options.length; i++) {
              if (norm(sel.options[i].value) === want) {
                sel.value = sel.options[i].value;
                break;
              }
            }
          }
        });
        if (searchInput && params.get("q")) {
          searchInput.value = params.get("q");
        }

        function sortRows() {
          if (!sortSelect) return;
          var mode = sortSelect.value;
          rows.sort(function (a, b) {
            if (mode === "name-asc") {
              return (a.dataset.name || "").localeCompare(b.dataset.name || "");
            }
            if (mode === "order-asc") {
              return Number(a.dataset.order || 0) - Number(b.dataset.order || 0);
            }
            if (mode === "hp-desc") {
              return Number(b.dataset.hp || 0) - Number(a.dataset.hp || 0);
            }
            if (mode === "mythic-desc") {
              return Number(b.dataset.mythic || 0) - Number(a.dataset.mythic || 0) ||
                (a.dataset.name || "").localeCompare(b.dataset.name || "");
            }
            if (mode === "spells-desc") {
              return Number(b.dataset.spells || 0) - Number(a.dataset.spells || 0);
            }
            if (mode === "gold-desc") {
              return Number(b.dataset.gold || 0) - Number(a.dataset.gold || 0);
            }
            return Number(a.dataset.order || 0) - Number(b.dataset.order || 0);
          });
          rows.forEach(function (r) { tbody.appendChild(r); });
          if (emptyRow) tbody.appendChild(emptyRow);
        }

        function apply() {
          sortRows();
          var q = searchInput ? norm(searchInput.value) : "";
          var shown = 0;
          rows.forEach(function (r) {
            var ok = true;
            if (exactSlug) {
              ok = norm(r.dataset.slug) === exactSlug;
            }
            if (ok) {
              for (var i = 0; i < selects.length; i++) {
                var sel = selects[i];
                var v = norm(sel.value);
                if (!v || v === "all") continue;
                var attr = norm(r.getAttribute("data-" + sel.getAttribute("data-filter-key")) || "");
                if (attr !== v) {
                  ok = false;
                  break;
                }
              }
            }
            if (ok && q) {
              if (rowSearchText(r).indexOf(q) === -1) ok = false;
            }
            r.hidden = !ok;
            if (ok) shown++;
          });
          if (emptyRow) emptyRow.hidden = shown > 0;
          if (statusEl) {
            statusEl.textContent = "Showing " + shown + " of " + rows.length + " entries";
          }
        }

        if (searchInput) {
          searchInput.addEventListener("input", function () {
            exactSlug = "";
            apply();
          });
        }
        selects.forEach(function (sel) {
          sel.addEventListener("change", apply);
        });
        if (sortSelect) {
          sortSelect.addEventListener("change", apply);
        }
        if (resetBtn) {
          resetBtn.addEventListener("click", function () {
            exactSlug = "";
            if (searchInput) searchInput.value = "";
            selects.forEach(function (sel) { sel.value = "all"; });
            if (sortSelect) sortSelect.selectedIndex = 0;
            apply();
          });
        }

        apply();
        unlockHashTarget(wrap);
        window.addEventListener("hashchange", function () { unlockHashTarget(wrap); });
      })(wraps[w]);
    }
  }

  /* 2. Build Switcher + 52-Point Talent & Stat-Cap Checker (/azreborn/builds/) */
  function initBuildTools() {
    var root = document.querySelector("[data-azr-build-switcher]");
    if (root) {
      var tabs = Array.prototype.slice.call(root.querySelectorAll("[data-class-tab]"));
      var panels = Array.prototype.slice.call(root.querySelectorAll("[data-class-panel]"));
      function selectClass(slug) {
        var found = false;
        tabs.forEach(function (t) {
          var active = t.getAttribute("data-class-tab") === slug;
          t.setAttribute("aria-pressed", active ? "true" : "false");
          if (active) found = true;
        });
        if (!found && tabs.length) {
          slug = tabs[0].getAttribute("data-class-tab");
          tabs[0].setAttribute("aria-pressed", "true");
        }
        panels.forEach(function (p) {
          p.hidden = p.getAttribute("data-class-panel") !== slug;
        });
      }
      tabs.forEach(function (t) {
        t.addEventListener("click", function () {
          selectClass(t.getAttribute("data-class-tab"));
        });
      });
      var params = new URLSearchParams(window.location.search);
      var reqClass = norm(params.get("class") || "");
      selectClass(reqClass || (tabs[0] ? tabs[0].getAttribute("data-class-tab") : ""));
    }

    var calc = document.querySelector("[data-azr-cap-checker]");
    if (calc) {
      var t1 = calc.querySelector("#azr-t1");
      var t2 = calc.querySelector("#azr-t2");
      var t3 = calc.querySelector("#azr-t3");
      var cdr = calc.querySelector("#azr-cdr");
      var crit = calc.querySelector("#azr-crit");
      var dr = calc.querySelector("#azr-dr");
      var echo = calc.querySelector("#azr-echo");
      var haste = calc.querySelector("#azr-haste");
      var multi = calc.querySelector("#azr-multi");
      var out = calc.querySelector("[data-cap-output]");

      function evalCaps() {
        var p1 = Math.max(0, Math.min(52, parseInt(t1.value || "0", 10) || 0));
        var p2 = Math.max(0, Math.min(52, parseInt(t2.value || "0", 10) || 0));
        var p3 = Math.max(0, Math.min(52, parseInt(t3.value || "0", 10) || 0));
        var total = p1 + p2 + p3;
        var capsHit = [];
        var cVal = Number(cdr.value || 0);
        var crVal = Number(crit.value || 0);
        var dVal = Number(dr.value || 0);
        var eVal = Number(echo ? echo.value || 0 : 0);
        var hVal = Number(haste ? haste.value || 0 : 0);
        var mVal = Number(multi ? multi.value || 0 : 0);
        if (cVal > 80) capsHit.push("CDR exceeds base 80% cap (" + cVal + "% -> 80% effective unless raised by talent)");
        if (crVal > 100) capsHit.push("Crit exceeds 100% cap (" + crVal + "% -> 100% effective)");
        if (dVal > 60) capsHit.push("Damage Reduction exceeds 60% cap (" + dVal + "% -> 60% effective)");
        if (eVal > 100) capsHit.push("Echo exceeds 100% cap (" + eVal + "% -> 100% effective; max 2 casts)");
        if (hVal > 60) capsHit.push("Haste Buff exceeds 60% cap (" + hVal + "% -> 60% effective)");
        if (mVal > 300) capsHit.push("Multi-Strike exceeds 300% cap (" + mVal + "% -> 300% effective)");

        var capstones = (p1 >= 30 ? 1 : 0) + (p2 >= 30 ? 1 : 0) + (p3 >= 30 ? 1 : 0);
        var msgs = [];
        if (total > 52) {
          msgs.push("Over budget: " + total + "/52 talent points (" + (total - 52) + " points over; in-game runs drop excess from your smallest tree).");
        } else {
          msgs.push("Talent budget valid: " + total + "/52 points spent (" + (52 - total) + " remaining). Capstones unlocked (30+ pts): " + capstones + ".");
        }
        if (dVal >= 60) {
          msgs.push("Heroic I-Mythic single-hit cap (at 60% DR cap): 45% max HP per single hit (multi-hits & Endless uncapped).");
        } else if (dVal === 20) {
          msgs.push("Heroic I-Mythic single-hit cap (at 20% DR): 90% max HP per single hit (multi-hits & Endless uncapped).");
        } else {
          msgs.push("Official Heroic I-Mythic single-hit cap benchmarks: 90% max HP at 20% DR and 45% max HP at 60% DR cap (intermediate curve unpublished; multi-hits & Endless uncapped).");
        }
        if (capsHit.length) {
          msgs.push("Cap warnings: " + capsHit.join(" | "));
        } else {
          msgs.push("All 6 stat caps OK: CDR (" + cVal + "%/80%), Crit (" + crVal + "%/100%), DR (" + dVal + "%/60%), Echo (" + eVal + "%/100%), Haste (" + hVal + "%/60%), Multi-Strike (" + mVal + "%/300%).");
        }
        out.textContent = msgs.join(" ");
      }

      [t1, t2, t3, cdr, crit, dr, echo, haste, multi].forEach(function (inp) {
        if (inp) inp.addEventListener("input", evalCaps);
      });
      evalCaps();
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initFilterTables();
    initBuildTools();
  });
})();
