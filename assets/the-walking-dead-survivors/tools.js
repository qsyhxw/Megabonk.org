(function () {
  "use strict";

  function fallbackCopy(code) {
    try {
      var ta = document.createElement("textarea");
      ta.value = code;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      var ok = document.execCommand("copy") === true;
      document.body.removeChild(ta);
      return ok;
    } catch (_err) {
      return false;
    }
  }

  function selectCodeText(btn) {
    var row = btn.closest("tr");
    if (!row) return;
    var tok = row.querySelector(".code-token");
    if (!tok || !window.getSelection) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(tok);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_err) {
      /* ignore selection failure */
    }
  }

  function initCopyButtons() {
    var buttons = document.querySelectorAll("[data-copy-code]");
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy-code") || "";
        if (!code) return;
        function finish(ok) {
          if (ok) {
            btn.textContent = "Copied";
            btn.classList.add("copied");
            window.setTimeout(function () {
              btn.textContent = "Copy";
              btn.classList.remove("copied");
            }, 1800);
          } else {
            selectCodeText(btn);
            btn.textContent = "Copy manually";
            btn.classList.remove("copied");
          }
        }
        try {
          if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
            var p = navigator.clipboard.writeText(code);
            if (p && typeof p.then === "function") {
              p.then(
                function () { finish(true); },
                function () { finish(fallbackCopy(code)); }
              );
              return;
            }
          }
        } catch (_err) {
          /* fall through to execCommand */
        }
        finish(fallbackCopy(code));
      });
    });
  }

  function initFilterTable(wrap) {
    var tableId = wrap.getAttribute("data-filter-table");
    var table = document.getElementById(tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-row]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var countEl = document.getElementById(tableId + "-count");
    var searchEl = wrap.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(wrap.querySelectorAll("select[data-filter-key]"));
    var sortEl = wrap.querySelector("select[data-sort-select]");
    var resetBtn = wrap.querySelector("[data-filter-reset]");
    var activeSlug = "";

    function rowSearchText(tr) {
      var cells = tr.querySelectorAll("td");
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || "").trim());
      }
      var extra = tr.getAttribute("data-search") || "";
      if (extra) parts.push(extra);
      return parts.join(" ").toLowerCase();
    }

    function applySort() {
      if (!sortEl) return;
      var mode = sortEl.value;
      rows.sort(function (a, b) {
        if (mode === "name-asc") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "power-desc") {
          return Number(b.getAttribute("data-power") || 0) - Number(a.getAttribute("data-power") || 0);
        }
        if (mode === "cap-desc") {
          return Number(b.getAttribute("data-cap") || 0) - Number(a.getAttribute("data-cap") || 0);
        }
        if (mode === "steel-asc") {
          return Number(a.getAttribute("data-steel") || 0) - Number(b.getAttribute("data-steel") || 0);
        }
        if (mode === "steel-desc") {
          return Number(b.getAttribute("data-steel") || 0) - Number(a.getAttribute("data-steel") || 0);
        }
        if (mode === "level-desc") {
          return Number(b.getAttribute("data-level") || 0) - Number(a.getAttribute("data-level") || 0);
        }
        if (mode === "level-asc") {
          return Number(a.getAttribute("data-level") || 0) - Number(b.getAttribute("data-level") || 0);
        }
        return Number(a.getAttribute("data-order") || 0) - Number(b.getAttribute("data-order") || 0);
      });
      rows.forEach(function (r) { tbody.appendChild(r); });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : "";
      var visible = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (activeSlug && (tr.getAttribute("data-slug") || "") !== activeSlug) {
          ok = false;
        }
        if (ok && q) {
          var hay = rowSearchText(tr);
          var terms = q.split(/\s+/);
          for (var i = 0; i < terms.length; i++) {
            if (hay.indexOf(terms[i]) === -1) {
              ok = false;
              break;
            }
          }
        }
        if (ok) {
          for (var j = 0; j < selects.length; j++) {
            var key = selects[j].getAttribute("data-filter-key");
            var val = selects[j].value;
            if (val && val !== "all") {
              var rv = (tr.getAttribute("data-" + key) || "").toLowerCase();
              if (rv.indexOf(val.toLowerCase()) === -1) {
                ok = false;
                break;
              }
            }
          }
        }
        tr.classList.toggle("is-hidden", !ok);
        if (ok) visible += 1;
      });
      if (emptyRow) {
        emptyRow.classList.toggle("is-hidden", visible > 0);
      }
      if (countEl) {
        var noun = wrap.getAttribute("data-noun") || "entries";
        countEl.textContent = "Showing " + visible + " of " + rows.length + " " + noun;
      }
    }

    function resetAll() {
      activeSlug = "";
      if (searchEl) searchEl.value = "";
      selects.forEach(function (s) { s.value = "all"; });
      if (sortEl) sortEl.selectedIndex = 0;
      applySort();
      applyFilter();
    }

    function unlockTargetHash(hashStr) {
      if (!hashStr || hashStr.length < 2) return;
      var id = hashStr.slice(1);
      var target = document.getElementById(id);
      if (target && tbody.contains(target) && target.classList.contains("is-hidden")) {
        resetAll();
      }
      if (target && tbody.contains(target)) {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    // Parse query params (?troop=, ?stage=, ?role=, ?cat=, ?survivor=, ?q=)
    try {
      var params = new URLSearchParams(window.location.search);
      var ent = params.get("survivor") || params.get("entity") || "";
      if (ent) activeSlug = ent.toLowerCase();
      var pq = params.get("q") || "";
      if (pq && searchEl) searchEl.value = pq;
      selects.forEach(function (s) {
        var key = s.getAttribute("data-filter-key");
        var pv = params.get(key);
        if (pv) {
          for (var k = 0; k < s.options.length; k++) {
            if (s.options[k].value.toLowerCase() === pv.toLowerCase()) {
              s.value = s.options[k].value;
              break;
            }
          }
        }
      });
    } catch (_err) {
      /* ignore URLSearchParams issues */
    }

    if (searchEl) {
      searchEl.addEventListener("input", function () {
        activeSlug = "";
        applyFilter();
      });
    }
    selects.forEach(function (s) {
      s.addEventListener("change", applyFilter);
    });
    if (sortEl) {
      sortEl.addEventListener("change", function () {
        applySort();
        applyFilter();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var href = a.getAttribute("href");
      if (href && href.length > 1) {
        var tgt = document.getElementById(href.slice(1));
        if (tgt && tbody.contains(tgt)) {
          ev.preventDefault();
          unlockTargetHash(href);
          if (window.history && window.history.replaceState) {
            window.history.replaceState(null, "", href);
          }
        }
      }
    });

    window.addEventListener("hashchange", function () {
      unlockTargetHash(window.location.hash);
    });

    applySort();
    applyFilter();
    if (window.location.hash) {
      unlockTargetHash(window.location.hash);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    var filterBars = document.querySelectorAll("[data-filter-table]");
    filterBars.forEach(initFilterTable);
  });
})();
