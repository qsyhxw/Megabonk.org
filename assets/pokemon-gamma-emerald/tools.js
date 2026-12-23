(function () {
  "use strict";

  /* 1. Mystery Gift Code Copy with strict fallback (08 F1 v3.43) */
  function selectElementText(el) {
    if (!el || !window.getSelection || !document.createRange) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_e) {}
  }

  function legacyCopy(text) {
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
    } catch (_e) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function setBtnFeedback(btn, ok, codeEl) {
    var orig = btn.getAttribute("data-orig") || btn.textContent;
    btn.setAttribute("data-orig", orig);
    if (ok) {
      btn.textContent = "Copied";
      btn.setAttribute("data-state", "copied");
    } else {
      selectElementText(codeEl);
      btn.textContent = "Copy manually";
      btn.setAttribute("data-state", "manual");
    }
    window.setTimeout(function () {
      btn.textContent = orig;
      btn.removeAttribute("data-state");
    }, 2200);
  }

  document.addEventListener("click", function (ev) {
    var btn = ev.target && ev.target.closest ? ev.target.closest("[data-copy-code]") : null;
    if (!btn) return;
    var code = btn.getAttribute("data-copy-code") || "";
    var row = btn.closest("tr");
    var codeEl = row ? row.querySelector(".code-pill") : null;
    if (!code) return;

    var done = false;
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(code);
        if (p && typeof p.then === "function") {
          done = true;
          p.then(
            function () {
              setBtnFeedback(btn, true, codeEl);
            },
            function () {
              setBtnFeedback(btn, legacyCopy(code), codeEl);
            }
          );
        }
      } catch (_syncErr) {
        done = false;
      }
    }
    if (!done) {
      setBtnFeedback(btn, legacyCopy(code), codeEl);
    }
  });

  /* 2. Reusable Accessible Table Filter (08 F4 v3.40/v3.60) */
  function initFilterTable(root) {
    var tbody = root.querySelector("tbody[data-filter-body]");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchInput = root.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
    var resetBtn = root.querySelector("[data-filter-reset]");
    var statusEl = root.querySelector("[data-filter-status]");
    var noun = root.getAttribute("data-filter-noun") || "items";
    var colCount = (root.querySelectorAll("thead th").length) || 4;
    var activeSlug = "";

    function rowSearchText(tr) {
      return Array.prototype.map.call(tr.cells, function (c) {
        return (c.textContent || "").trim();
      }).join(" ").toLowerCase();
    }

    var params = new URLSearchParams(window.location.search);
    var paramEntity = params.get("entity") || params.get("pokemon") || params.get("platform") || "";
    if (paramEntity) {
      activeSlug = paramEntity.trim().toLowerCase();
    }
    selects.forEach(function (sel) {
      var k = sel.getAttribute("data-filter-key");
      var pv = params.get(k);
      if (pv) {
        Array.prototype.forEach.call(sel.options, function (opt) {
          if (opt.value.toLowerCase() === pv.toLowerCase()) {
            sel.value = opt.value;
          }
        });
      }
    });

    function removeEmptyRow() {
      var old = tbody.querySelector("tr.empty-row");
      if (old) old.parentNode.removeChild(old);
    }

    function applyFilters() {
      removeEmptyRow();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var visible = 0;

      rows.forEach(function (tr) {
        var ok = true;
        if (activeSlug) {
          ok = (tr.getAttribute("data-slug") || "").toLowerCase() === activeSlug;
        }
        if (ok && q) {
          ok = rowSearchText(tr).indexOf(q) !== -1;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var sel = selects[i];
            var val = sel.value;
            if (!val || val === "all") continue;
            var k = sel.getAttribute("data-filter-key");
            var rowVal = (tr.getAttribute("data-" + k) || "").toLowerCase();
            if (rowVal.indexOf(val.toLowerCase()) === -1) {
              ok = false;
              break;
            }
          }
        }
        tr.hidden = !ok;
        if (ok) visible++;
      });

      if (visible === 0) {
        var emptyTr = document.createElement("tr");
        emptyTr.className = "empty-row";
        var td = document.createElement("td");
        td.colSpan = colCount;
        td.textContent = "No matching " + noun + " found. Click Reset to view all " + rows.length + " " + noun + ".";
        emptyTr.appendChild(td);
        tbody.appendChild(emptyTr);
      }

      if (statusEl) {
        statusEl.textContent = "Showing " + visible + " of " + rows.length + " " + noun;
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        activeSlug = "";
        applyFilters();
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener("change", applyFilters);
    });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeSlug = "";
        if (searchInput) searchInput.value = "";
        selects.forEach(function (sel) {
          sel.value = "all";
        });
        applyFilters();
      });
    }

    applyFilters();
  }

  var filterRoots = document.querySelectorAll("[data-filter-root]");
  Array.prototype.forEach.call(filterRoots, initFilterTable);
})();
