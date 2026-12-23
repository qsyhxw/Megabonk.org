/* PokéSurvivor Doofcraft Edition — Zero-dependency client filter, copy & Guild Token calculator */
(function () {
  "use strict";

  function norm(s) {
    return String(s || "").toLowerCase().trim();
  }

  /* 1. Filterable tables (Dex, Forms, Held Items) with deep-link & anchor auto-unlock */
  function initFilterTable(root) {
    var table = root.querySelector("table[data-filter-table]");
    if (!table) return;
    var tbody = table.tBodies[0];
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.rows).filter(function (r) {
      return !r.hasAttribute("data-empty-row");
    });
    var emptyRow = tbody.querySelector("tr[data-empty-row]");
    var searchInput = root.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-attr]"));
    var sortSel = root.querySelector("select[data-filter-sort]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var countEl = root.querySelector("[data-filter-count]");
    var pageLimit = parseInt(table.getAttribute("data-page-limit") || "0", 10);
    var showAllBtn = root.querySelector("[data-show-all]");
    var showAll = pageLimit <= 0;
    var pinnedSlug = "";

    function rowSearchText(tr) {
      var cells = Array.prototype.slice.call(tr.cells).map(function (c) {
        return (c.textContent || "").trim();
      });
      return (cells.join(" ") + " " + (tr.getAttribute("data-slug") || "")).toLowerCase();
    }

    var rowMeta = rows.map(function (tr, idx) {
      return {
        tr: tr,
        idx: idx,
        slug: (tr.getAttribute("data-slug") || "").toLowerCase(),
        text: rowSearchText(tr)
      };
    });

    function sortRows() {
      if (!sortSel) return;
      var val = sortSel.value || "";
      var parts = val.split(":");
      var key = parts[0];
      var dir = parts[1] === "asc" ? 1 : -1;
      rowMeta.sort(function (a, b) {
        if (!key || key === "default") return a.idx - b.idx;
        var av = a.tr.getAttribute("data-" + key) || "";
        var bv = b.tr.getAttribute("data-" + key) || "";
        var an = parseFloat(av);
        var bn = parseFloat(bv);
        if (!isNaN(an) && !isNaN(bn)) {
          if (an !== bn) return (an - bn) * dir;
          return a.idx - b.idx;
        }
        return av.localeCompare(bv) * dir;
      });
      rowMeta.forEach(function (m) {
        tbody.appendChild(m.tr);
      });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      sortRows();
      var q = searchInput ? norm(searchInput.value) : "";
      var matched = [];
      rowMeta.forEach(function (m) {
        var ok = true;
        if (pinnedSlug) {
          ok = m.slug === pinnedSlug;
        } else if (q && m.text.indexOf(q) === -1) {
          ok = false;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var s = selects[i];
            var v = norm(s.value);
            if (!v || v === "all") continue;
            var attr = s.getAttribute("data-filter-attr");
            var rv = norm(m.tr.getAttribute("data-" + attr) || "");
            if (rv.split(",").indexOf(v) === -1 && rv !== v) {
              ok = false;
              break;
            }
          }
        }
        if (ok) matched.push(m);
      });

      var limit = (!showAll && !q && !pinnedSlug && pageLimit > 0) ? pageLimit : matched.length;
      var visibleSet = new Set(matched.slice(0, limit).map(function (m) { return m.tr; }));

      rowMeta.forEach(function (m) {
        m.tr.hidden = !visibleSet.has(m.tr);
      });
      if (emptyRow) {
        emptyRow.hidden = matched.length > 0;
      }
      if (showAllBtn) {
        if (matched.length > limit) {
          showAllBtn.hidden = false;
          showAllBtn.textContent = "Show all " + matched.length + " matching rows";
        } else {
          showAllBtn.hidden = true;
        }
      }
      if (countEl) {
        var noun = table.getAttribute("data-noun") || "entries";
        if (matched.length > limit) {
          countEl.textContent = "Showing top " + limit + " of " + matched.length + " matching " + noun + " (" + rows.length + " total)";
        } else {
          countEl.textContent = "Showing " + matched.length + " of " + rows.length + " " + noun;
        }
      }
    }

    function resetAll() {
      pinnedSlug = "";
      if (searchInput) searchInput.value = "";
      selects.forEach(function (s) { s.value = "all"; });
      if (sortSel) sortSel.selectedIndex = 0;
      applyFilter();
    }

    function unlockTargetById(id) {
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        showAll = true;
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        selects.forEach(function (s) { s.value = "all"; });
        applyFilter();
      }
      rowMeta.forEach(function (m) { m.tr.classList.remove("row-highlight"); });
      target.classList.add("row-highlight");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        applyFilter();
      });
    }
    selects.forEach(function (s) {
      s.addEventListener("change", applyFilter);
    });
    if (sortSel) {
      sortSel.addEventListener("change", applyFilter);
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }
    if (showAllBtn) {
      showAllBtn.addEventListener("click", function () {
        showAll = true;
        applyFilter();
      });
    }

    // Read URL query params (?pokemon=, ?tier=, ?category=, ?kind=)
    var params = new URLSearchParams(window.location.search);
    var pSlug = norm(params.get("pokemon") || params.get("entity") || params.get("item"));
    if (pSlug) {
      var foundSlug = rowMeta.find(function (m) { return m.slug === pSlug; });
      if (!foundSlug && pSlug.indexOf("shadow-") === 0) {
        var altSlug = pSlug.slice(7) + "-shadow";
        foundSlug = rowMeta.find(function (m) { return m.slug === altSlug; });
      }
      if (foundSlug) {
        pinnedSlug = foundSlug.slug;
        showAll = true;
      }
    }
    selects.forEach(function (s) {
      var attr = s.getAttribute("data-filter-attr");
      var pv = norm(params.get(attr));
      if (pv) {
        var opt = Array.prototype.slice.call(s.options).find(function (o) { return norm(o.value) === pv; });
        if (opt) s.value = opt.value;
      }
    });

    // Anchor unlock for tier-chip clicks and initial hash
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var id = a.getAttribute("href").slice(1);
      if (document.getElementById(id) && tbody.contains(document.getElementById(id))) {
        ev.preventDefault();
        if (history.replaceState) history.replaceState(null, "", "#" + id);
        unlockTargetById(id);
      }
    });
    window.addEventListener("hashchange", function () {
      unlockTargetById(window.location.hash.slice(1));
    });

    applyFilter();
    if (window.location.hash) {
      unlockTargetById(window.location.hash.slice(1));
    }
  }

  /* 2. Exact integer/rational Guild War Token Calculator (SOP 03 §8 v3.56, zero float drift) */
  function initGuildCalculator() {
    var box = document.querySelector("[data-guild-calc]");
    if (!box) return;
    var resSel = box.querySelector("#gw-result");
    var tierSel = box.querySelector("#gw-tier");
    var mvpChk = box.querySelector("#gw-mvp");
    var warsInput = box.querySelector("#gw-wars");
    var outMatch = box.querySelector("[data-out-match]");
    var outTotal = box.querySelector("[data-out-total]");
    var outSeason = box.querySelector("[data-out-season]");
    var seasonPayouts = [500, 1000, 1750, 2500];
    // Multipliers [1, 1.25, 1.5, 2] represented as exact integer quarters [4, 5, 6, 8] / 4
    var tierQuarters = [4, 5, 6, 8];

    function recalc() {
      var base = parseInt(resSel.value, 10) || 150;
      var tierIdx = Math.max(0, Math.min(3, parseInt(tierSel.value, 10) || 0));
      var mvp = mvpChk.checked ? 50 : 0;
      var wars = parseInt(warsInput.value, 10);
      if (isNaN(wars) || wars < 1) wars = 1;
      if (wars > 52) wars = 52;
      warsInput.value = String(wars);

      var perMatch = Math.floor(((base + mvp) * tierQuarters[tierIdx]) / 4);
      var seasonBonus = seasonPayouts[tierIdx];
      var multiTotal = perMatch * wars;

      if (outMatch) outMatch.textContent = perMatch.toLocaleString("en-US") + " Tokens";
      if (outTotal) outTotal.textContent = multiTotal.toLocaleString("en-US") + " Tokens";
      if (outSeason) outSeason.textContent = seasonBonus.toLocaleString("en-US") + " Tokens";
    }

    [resSel, tierSel, mvpChk, warsInput].forEach(function (el) {
      if (el) el.addEventListener("change", recalc);
      if (el && el.tagName === "INPUT") el.addEventListener("input", recalc);
    });
    recalc();
  }

  /* 3. Clipboard Copy with strict boolean & manual fallback (SOP 08 F1 v3.43) */
  function initCopyButtons() {
    document.addEventListener("click", function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest("[data-copy-code]") : null;
      if (!btn) return;
      var code = btn.getAttribute("data-copy-code") || "";
      var row = btn.closest("tr");
      var codeEl = row ? row.querySelector("code") : null;

      function fallback() {
        var ok = false;
        try {
          var ta = document.createElement("textarea");
          ta.value = code;
          ta.setAttribute("readonly", "");
          ta.style.position = "fixed";
          ta.style.left = "-9999px";
          document.body.appendChild(ta);
          ta.select();
          ok = document.execCommand("copy") === true;
          document.body.removeChild(ta);
        } catch (e) {
          ok = false;
        }
        if (ok) {
          btn.textContent = "Copied";
          setTimeout(function () { btn.textContent = "Copy"; }, 1800);
        } else {
          if (codeEl && window.getSelection) {
            var range = document.createRange();
            range.selectNodeContents(codeEl);
            var sel = window.getSelection();
            sel.removeAllRanges();
            sel.addRange(range);
          }
          btn.textContent = "Copy manually";
        }
      }

      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        try {
          navigator.clipboard.writeText(code).then(
            function () {
              btn.textContent = "Copied";
              setTimeout(function () { btn.textContent = "Copy"; }, 1800);
            },
            fallback
          );
        } catch (e) {
          fallback();
        }
      } else {
        fallback();
      }
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    Array.prototype.slice.call(document.querySelectorAll("[data-filter-root]")).forEach(initFilterTable);
    initGuildCalculator();
    initCopyButtons();
  });
})();
