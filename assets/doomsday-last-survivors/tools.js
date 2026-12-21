(function () {
  "use strict";

  function fallbackSelect(el) {
    if (!el || !window.getSelection || !document.createRange) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_) {}
  }

  function execCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand("copy") === true;
    } catch (_) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function initCopyButtons() {
    var buttons = document.querySelectorAll("[data-copy-code]");
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy-code") || "";
        var codeEl = btn.closest("tr") ? btn.closest("tr").querySelector("code.code-str") : null;
        var orig = btn.getAttribute("data-orig-label") || btn.textContent;
        btn.setAttribute("data-orig-label", orig);

        function markCopied() {
          btn.setAttribute("data-state", "copied");
          btn.textContent = "Copied";
          window.setTimeout(function () {
            btn.removeAttribute("data-state");
            btn.textContent = orig;
          }, 1800);
        }

        function markManual() {
          btn.setAttribute("data-state", "manual");
          btn.textContent = "Copy manually";
          fallbackSelect(codeEl);
        }

        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          try {
            var p = navigator.clipboard.writeText(code);
            if (p && typeof p.then === "function") {
              p.then(markCopied, function () {
                if (execCopy(code)) markCopied();
                else markManual();
              });
              return;
            }
          } catch (_) {
            // Fall through to execCommand
          }
        }
        if (execCopy(code)) markCopied();
        else markManual();
      });
    });
  }

  function initFilterableTables() {
    var containers = document.querySelectorAll("[data-filter-root]");
    containers.forEach(function (root) {
      var tableId = root.getAttribute("data-filter-root");
      var table = document.getElementById(tableId);
      if (!table) return;
      var tbody = table.querySelector("tbody");
      if (!tbody) return;

      var rows = Array.from(tbody.querySelectorAll("tr[data-row]"));
      var emptyRow = tbody.querySelector("tr[data-empty-row]");
      var searchInput = root.querySelector("[data-filter-search]");
      var selects = Array.from(root.querySelectorAll("select[data-filter-key]"));
      var sortSelect = root.querySelector("select[data-sort-select]");
      var resetBtn = root.querySelector("[data-filter-reset]");
      var countEl = root.querySelector("[data-filter-count]");

      // Apply URL query params to pre-select filters
      var params = new URLSearchParams(window.location.search);
      selects.forEach(function (sel) {
        var key = sel.getAttribute("data-filter-key");
        var qv = params.get(key);
        if (qv) {
          var matched = Array.from(sel.options).find(function (o) {
            return o.value.toLowerCase() === qv.toLowerCase();
          });
          if (matched) sel.value = matched.value;
        }
      });

      function rowSearchText(tr) {
        return Array.from(tr.cells)
          .map(function (td) { return (td.textContent || "").trim(); })
          .join(" ")
          .toLowerCase();
      }

      function applySort() {
        if (!sortSelect) return;
        var mode = sortSelect.value;
        var sorted = rows.slice().sort(function (a, b) {
          if (mode === "rank") {
            return Number(a.getAttribute("data-rank") || 999) - Number(b.getAttribute("data-rank") || 999);
          }
          if (mode === "name") {
            return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
          }
          if (mode === "level-asc") {
            return Number(a.getAttribute("data-level") || 0) - Number(b.getAttribute("data-level") || 0);
          }
          if (mode === "level-desc") {
            return Number(b.getAttribute("data-level") || 0) - Number(a.getAttribute("data-level") || 0);
          }
          if (mode === "cap-desc") {
            return Number(b.getAttribute("data-cap") || 0) - Number(a.getAttribute("data-cap") || 0);
          }
          return 0;
        });
        sorted.forEach(function (tr) { tbody.appendChild(tr); });
        if (emptyRow) tbody.appendChild(emptyRow);
      }

      function applyFilter() {
        var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
        var visible = 0;
        rows.forEach(function (tr) {
          var ok = true;
          selects.forEach(function (sel) {
            var val = sel.value;
            if (!val || val === "all") return;
            var key = sel.getAttribute("data-filter-key");
            var attr = (tr.getAttribute("data-" + key) || "").toLowerCase();
            var tokens = attr.split("|").map(function (s) { return s.trim(); });
            if (tokens.indexOf(val.toLowerCase()) === -1) ok = false;
          });
          if (ok && q) {
            if (rowSearchText(tr).indexOf(q) === -1) ok = false;
          }
          tr.hidden = !ok;
          if (ok) visible += 1;
        });
        if (emptyRow) emptyRow.hidden = visible > 0;
        if (countEl) {
          countEl.textContent = "Showing " + visible + " of " + rows.length + " entries";
        }
      }

      function resetAll() {
        if (searchInput) searchInput.value = "";
        selects.forEach(function (sel) { sel.value = "all"; });
        applyFilter();
      }

      if (searchInput) searchInput.addEventListener("input", applyFilter);
      selects.forEach(function (sel) { sel.addEventListener("change", applyFilter); });
      if (sortSelect) {
        sortSelect.addEventListener("change", function () {
          applySort();
          applyFilter();
        });
      }
      if (resetBtn) resetBtn.addEventListener("click", resetAll);

      // Anchor unlock contract: clicking external tier chips pointing to a filtered-out row clears filters first
      document.querySelectorAll('a[href^="#row-"]').forEach(function (link) {
        link.addEventListener("click", function () {
          var targetId = link.getAttribute("href").slice(1);
          var targetRow = document.getElementById(targetId);
          if (!targetRow || !tbody.contains(targetRow)) return;
          if (targetRow.hidden) {
            resetAll();
          }
          rows.forEach(function (r) { r.classList.remove("is-highlighted"); });
          targetRow.classList.add("is-highlighted");
        });
      });

      // Default sort + filter on load
      applySort();
      applyFilter();
    });
  }

  function initLoadoutFilter() {
    var root = document.querySelector("[data-loadout-root]");
    if (!root) return;
    var cards = Array.from(document.querySelectorAll(".loadout[data-troop]"));
    var selects = Array.from(root.querySelectorAll("select[data-loadout-key]"));
    var resetBtn = root.querySelector("[data-loadout-reset]");
    var countEl = root.querySelector("[data-loadout-count]");
    var emptyEl = document.getElementById("loadout-empty");

    var params = new URLSearchParams(window.location.search);
    selects.forEach(function (sel) {
      var key = sel.getAttribute("data-loadout-key");
      var qv = params.get(key);
      if (qv) {
        var matched = Array.from(sel.options).find(function (o) {
          return o.value.toLowerCase() === qv.toLowerCase();
        });
        if (matched) sel.value = matched.value;
      }
    });

    function run() {
      var shown = 0;
      cards.forEach(function (card) {
        var ok = true;
        selects.forEach(function (sel) {
          var val = sel.value;
          if (!val || val === "all") return;
          var key = sel.getAttribute("data-loadout-key");
          var attr = (card.getAttribute("data-" + key) || "").toLowerCase();
          var tokens = attr.split("|").map(function (s) { return s.trim(); });
          if (tokens.indexOf(val.toLowerCase()) === -1) ok = false;
        });
        card.hidden = !ok;
        if (ok) shown += 1;
      });
      if (emptyEl) emptyEl.hidden = shown > 0;
      if (countEl) countEl.textContent = "Showing " + shown + " of " + cards.length + " squad pairings";
    }

    selects.forEach(function (sel) { sel.addEventListener("change", run); });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        selects.forEach(function (sel) { sel.value = "all"; });
        run();
      });
    }
    run();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterableTables();
    initLoadoutFilter();
  });
})();
