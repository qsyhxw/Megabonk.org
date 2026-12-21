/* Dead by Daylight local table filters, anchor auto-unlock, and safe clipboard copy. No network or storage. */
(function () {
  "use strict";

  function norm(s) {
    return (s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function rowText(tr) {
    var parts = [];
    var cells = tr.querySelectorAll("td, th");
    for (var i = 0; i < cells.length; i++) {
      parts.push(cells[i].textContent || "");
    }
    if (tr.dataset.search) parts.push(tr.dataset.search);
    return norm(parts.join(" "));
  }

  function initFilterTool(tool) {
    var tableId = tool.getAttribute("data-table");
    var table = document.getElementById(tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;

    var searchInput = tool.querySelector("[data-filter='search']");
    var selects = Array.prototype.slice.call(tool.querySelectorAll("select[data-filter]"));
    var sortSelect = tool.querySelector("select[data-sort]");
    var resetBtn = tool.querySelector("[data-reset]");
    var countEl = tool.querySelector("[data-count]");
    var emptyRow = tbody.querySelector("tr.empty-row");
    var dataRows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-item]"));
    var total = dataRows.length;

    // Cache row search strings once
    dataRows.forEach(function (tr) {
      tr._searchCache = rowText(tr);
    });

    function compareRows(a, b, mode) {
      if (mode === "name") {
        return (a.dataset.name || "").localeCompare(b.dataset.name || "");
      }
      if (mode === "speed") {
        var sa = parseFloat(a.dataset.speed || "0");
        var sb = parseFloat(b.dataset.speed || "0");
        if (sb !== sa) return sb - sa;
      }
      if (mode === "radius") {
        var ra = parseFloat(a.dataset.radius || "99");
        var rb = parseFloat(b.dataset.radius || "99");
        if (ra !== rb) return ra - rb;
      }
      if (mode === "release") {
        var pa = parseInt(a.dataset.order || "0", 10);
        var pb = parseInt(b.dataset.order || "0", 10);
        if (pb !== pa) return pb - pa;
      }
      var ka = parseInt(a.dataset.rank || "999", 10);
      var kb = parseInt(b.dataset.rank || "999", 10);
      if (ka !== kb) return ka - kb;
      return (a.dataset.name || "").localeCompare(b.dataset.name || "");
    }

    function applySort() {
      var mode = sortSelect ? sortSelect.value : "rank";
      dataRows.sort(function (a, b) {
        return compareRows(a, b, mode);
      });
      var frag = document.createDocumentFragment();
      dataRows.forEach(function (tr) {
        frag.appendChild(tr);
      });
      if (emptyRow) frag.appendChild(emptyRow);
      tbody.appendChild(frag);
    }

    function applyFilters() {
      var q = searchInput ? norm(searchInput.value) : "";
      var activeFilters = selects
        .map(function (sel) {
          return { key: sel.getAttribute("data-filter"), val: norm(sel.value) };
        })
        .filter(function (f) {
          return f.val !== "";
        });

      var shown = 0;
      dataRows.forEach(function (tr) {
        var ok = true;
        if (q && tr._searchCache.indexOf(q) === -1) ok = false;
        if (ok) {
          for (var i = 0; i < activeFilters.length; i++) {
            var f = activeFilters[i];
            var rawVal = norm(tr.getAttribute("data-" + f.key) || "");
            if (f.key === "tag") {
              if (("|" + rawVal + "|").indexOf("|" + f.val + "|") === -1) {
                ok = false;
                break;
              }
            } else if (rawVal !== f.val) {
              ok = false;
              break;
            }
          }
        }
        tr.hidden = !ok;
        if (ok) shown++;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        var noun = countEl.getAttribute("data-noun") || "entries";
        countEl.textContent = "Showing " + shown + " of " + total + " " + noun;
      }
    }

    function resetAll() {
      if (searchInput) searchInput.value = "";
      selects.forEach(function (sel) {
        sel.value = "";
      });
      if (sortSelect) sortSelect.value = sortSelect.getAttribute("data-default") || "rank";
      applySort();
      applyFilters();
    }

    function unlockTargetById(id) {
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !table.contains(target)) return;
      if (target.hidden) {
        resetAll();
      }
      target.classList.remove("is-flash");
      void target.offsetWidth;
      target.classList.add("is-flash");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    // Apply URL query pre-filters if provided (e.g. ?tier=S&unlock=base-game)
    var params = new URLSearchParams(window.location.search);
    if (searchInput && params.get("q")) searchInput.value = params.get("q");
    selects.forEach(function (sel) {
      var key = sel.getAttribute("data-filter");
      var pv = params.get(key);
      if (pv) {
        for (var i = 0; i < sel.options.length; i++) {
          if (norm(sel.options[i].value) === norm(pv)) {
            sel.value = sel.options[i].value;
            break;
          }
        }
      }
    });

    if (searchInput) searchInput.addEventListener("input", applyFilters);
    selects.forEach(function (sel) {
      sel.addEventListener("change", applyFilters);
    });
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        applySort();
        applyFilters();
      });
    }
    if (resetBtn) resetBtn.addEventListener("click", resetAll);

    // Handle external chips / hash anchors pointing to filtered table rows
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest("a[href^='#']") : null;
      if (!a) return;
      var id = a.getAttribute("href").slice(1);
      var target = id ? document.getElementById(id) : null;
      if (target && table.contains(target)) {
        ev.preventDefault();
        if (history.replaceState) history.replaceState(null, "", "#" + id);
        unlockTargetById(id);
      }
    });

    window.addEventListener("hashchange", function () {
      if (window.location.hash.length > 1) {
        unlockTargetById(window.location.hash.slice(1));
      }
    });

    applySort();
    applyFilters();
    if (window.location.hash.length > 1) {
      unlockTargetById(window.location.hash.slice(1));
    }
  }

  function selectCodeText(btn) {
    var row = btn.closest("tr");
    var codeEl = row ? row.querySelector("code") : null;
    if (!codeEl || !window.getSelection) return;
    var range = document.createRange();
    range.selectNodeContents(codeEl);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-9999px";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand("copy") === true;
    } catch (e) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function setCopyFeedback(btn, label) {
    var orig = btn.getAttribute("data-orig-label") || btn.textContent;
    btn.setAttribute("data-orig-label", orig);
    btn.textContent = label;
    clearTimeout(btn._copyTimer);
    btn._copyTimer = setTimeout(function () {
      btn.textContent = orig;
    }, 2200);
  }

  function initCopyButtons() {
    var buttons = document.querySelectorAll("button[data-copy]");
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener("click", function () {
        var btn = this;
        var text = btn.getAttribute("data-copy") || "";
        if (!text) return;

        function onFail() {
          selectCodeText(btn);
          setCopyFeedback(btn, "Copy manually");
        }

        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          try {
            var p = navigator.clipboard.writeText(text);
            if (p && typeof p.then === "function") {
              p.then(
                function () {
                  setCopyFeedback(btn, "Copied");
                },
                function () {
                  if (fallbackCopy(text)) {
                    setCopyFeedback(btn, "Copied");
                  } else {
                    onFail();
                  }
                }
              );
              return;
            }
          } catch (e) {
            if (fallbackCopy(text)) {
              setCopyFeedback(btn, "Copied");
              return;
            }
            onFail();
            return;
          }
        }
        if (fallbackCopy(text)) {
          setCopyFeedback(btn, "Copied");
        } else {
          onFail();
        }
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var tools = document.querySelectorAll(".dbd-filter-bar[data-table]");
    for (var i = 0; i < tools.length; i++) {
      initFilterTool(tools[i]);
    }
    initCopyButtons();
  });
})();
