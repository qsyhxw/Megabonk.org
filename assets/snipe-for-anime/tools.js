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
    if (!selectEl || !val) return false;
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === val) {
        selectEl.value = val;
        return true;
      }
    }
    return false;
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
              break;
            }
          }
        }
        setSelectSafe(catSelect, params.get("cat") || "");
        setSelectSafe(tierSelect, params.get("tier") || "");
        setSelectSafe(sortSelect, params.get("sort") || "");
        if (searchInput && params.get("q")) {
          searchInput.value = params.get("q");
        }

        function sortRows() {
          if (!sortSelect) return;
          var mode = sortSelect.value || "default";
          rows.sort(function (a, b) {
            if (mode === "price-asc" || mode === "price-desc") {
              var pa = parseInt(a.getAttribute("data-price") || "0", 10);
              var pb = parseInt(b.getAttribute("data-price") || "0", 10);
              return mode === "price-asc" ? pa - pb : pb - pa;
            }
            if (mode === "rate-desc") {
              var ra = parseInt(a.getAttribute("data-rate") || "0", 10);
              var rb = parseInt(b.getAttribute("data-rate") || "0", 10);
              return rb - ra;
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
          var shown = 0;

          for (var i = 0; i < rows.length; i++) {
            var tr = rows[i];
            var ok = true;
            if (activeSlug && tr.getAttribute("data-slug") !== activeSlug) ok = false;
            if (ok && cat !== "all" && tr.getAttribute("data-cat") !== cat) ok = false;
            if (ok && tier !== "all" && tr.getAttribute("data-tier") !== tier) ok = false;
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
        if (sortSelect) sortSelect.addEventListener("change", applyFilters);
        if (resetBtn) {
          resetBtn.addEventListener("click", function () {
            activeSlug = "";
            if (searchInput) searchInput.value = "";
            if (catSelect) catSelect.value = "all";
            if (tierSelect) tierSelect.value = "all";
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
    // Reject scientific notation (1e2), stray letters, or multiple dots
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
    var outTotal = document.getElementById("gp-out-total");
    var outCount = document.getElementById("gp-out-count");
    var outRem = document.getElementById("gp-out-remaining");
    var outNote = document.getElementById("gp-out-note");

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
      checks[i].addEventListener("change", function () { update(""); });
    }
    if (budgetInput) {
      budgetInput.addEventListener("input", function () { update(""); });
    }
    if (recBtn) {
      recBtn.addEventListener("click", function () {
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
        update(parsed.note);
      });
    }
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        for (var k = 0; k < checks.length; k++) checks[k].checked = false;
        update("");
      });
    }
    update("");
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initFilterTables();
    initRobuxCalculator();
  });
})();
