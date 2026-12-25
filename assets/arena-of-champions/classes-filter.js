(function () {
  "use strict";

  var form = document.getElementById("class-filter-form");
  var table = document.getElementById("classes-table");
  if (!form || !table) return;

  var tbody = table.querySelector("tbody");
  if (!tbody) return;

  var qInput = document.getElementById("filter-search");
  var roleSel = document.getElementById("filter-role");
  var resSel = document.getElementById("filter-resource");
  var sortSel = document.getElementById("filter-sort");
  var resetBtn = document.getElementById("filter-reset");
  var statusEl = document.getElementById("filter-status");
  var emptyRow = document.getElementById("classes-empty-row");
  var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
  var total = rows.length;
  var exactSlug = "";

  function selectSafeOption(sel, val) {
    if (!sel || !val) return false;
    var target = String(val).toLowerCase();
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value.toLowerCase() === target) {
        sel.value = sel.options[i].value;
        return true;
      }
    }
    sel.selectedIndex = 0;
    return false;
  }

  function rowSearchText(tr) {
    var cells = tr.querySelectorAll("td, th");
    var parts = [];
    for (var i = 0; i < cells.length; i++) {
      var t = (cells[i].textContent || "").trim();
      if (t) parts.push(t);
    }
    var extra = tr.getAttribute("data-search") || "";
    if (extra) parts.push(extra);
    return parts.join(" ").toLowerCase();
  }

  function sortRows() {
    var mode = sortSel ? sortSel.value : "default";
    var sorted = rows.slice().sort(function (a, b) {
      if (mode === "hp-desc") {
        var ah = parseInt(a.getAttribute("data-hp") || "0", 10);
        var bh = parseInt(b.getAttribute("data-hp") || "0", 10);
        if (bh !== ah) return bh - ah;
      } else if (mode === "specs-desc") {
        var as = parseInt(a.getAttribute("data-specs") || "0", 10);
        var bs = parseInt(b.getAttribute("data-specs") || "0", 10);
        if (bs !== as) return bs - as;
      } else if (mode === "name-asc") {
        var an = (a.getAttribute("data-name") || "").toLowerCase();
        var bn = (b.getAttribute("data-name") || "").toLowerCase();
        if (an < bn) return -1;
        if (an > bn) return 1;
      }
      var ai = parseInt(a.getAttribute("data-order") || "0", 10);
      var bi = parseInt(b.getAttribute("data-order") || "0", 10);
      return ai - bi;
    });
    for (var i = 0; i < sorted.length; i++) {
      tbody.appendChild(sorted[i]);
    }
    if (emptyRow) tbody.appendChild(emptyRow);
  }

  function applyFilter() {
    sortRows();
    var q = qInput ? qInput.value.trim().toLowerCase() : "";
    var role = roleSel ? roleSel.value.toLowerCase() : "all";
    var res = resSel ? resSel.value.toLowerCase() : "all";
    var shown = 0;

    for (var i = 0; i < rows.length; i++) {
      var tr = rows[i];
      var slug = (tr.getAttribute("data-slug") || "").toLowerCase();
      var rRoles = (tr.getAttribute("data-roles") || "").toLowerCase();
      var rRes = (tr.getAttribute("data-resource") || "").toLowerCase();
      var ok = true;

      if (exactSlug && slug !== exactSlug) ok = false;
      if (ok && role !== "all" && rRoles.indexOf(role) === -1) ok = false;
      if (ok && res !== "all" && rRes !== res) ok = false;
      if (ok && q && !exactSlug && rowSearchText(tr).indexOf(q) === -1) ok = false;

      tr.hidden = !ok;
      if (ok) shown++;
    }

    if (emptyRow) emptyRow.hidden = shown > 0;
    if (statusEl) {
      statusEl.textContent = "Showing " + shown + " of " + total + " classes";
    }
  }

  function readParams() {
    try {
      var params = new URLSearchParams(window.location.search || "");
      var pRole = params.get("role");
      var pRes = params.get("resource");
      var pSort = params.get("sort");
      var pClass = params.get("class");
      var pQ = params.get("q");
      if (pRole) selectSafeOption(roleSel, pRole);
      if (pRes) selectSafeOption(resSel, pRes);
      if (pSort) selectSafeOption(sortSel, pSort);
      if (pClass) {
        var targetSlug = pClass.trim().toLowerCase();
        for (var i = 0; i < rows.length; i++) {
          if ((rows[i].getAttribute("data-slug") || "").toLowerCase() === targetSlug) {
            exactSlug = targetSlug;
            if (qInput) qInput.value = rows[i].getAttribute("data-name") || targetSlug;
            break;
          }
        }
      } else if (pQ && qInput) {
        qInput.value = pQ.trim();
      }
    } catch (_) {
      // Ignore malformed query strings
    }
  }

  if (qInput) {
    qInput.addEventListener("input", function () {
      exactSlug = "";
      applyFilter();
    });
  }
  if (roleSel) {
    roleSel.addEventListener("change", function () {
      applyFilter();
    });
  }
  if (resSel) {
    resSel.addEventListener("change", function () {
      applyFilter();
    });
  }
  if (sortSel) {
    sortSel.addEventListener("change", function () {
      applyFilter();
    });
  }
  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      exactSlug = "";
      if (qInput) qInput.value = "";
      if (roleSel) roleSel.selectedIndex = 0;
      if (resSel) resSel.selectedIndex = 0;
      if (sortSel) sortSel.selectedIndex = 0;
      applyFilter();
    });
  }

  // Unlock hidden rows automatically if an anchor hash targets a class row
  function unlockHash() {
    var h = (window.location.hash || "").replace(/^#/, "");
    if (!h) return;
    var el = document.getElementById(h);
    if (el && el.hidden) {
      exactSlug = "";
      if (qInput) qInput.value = "";
      if (roleSel) roleSel.selectedIndex = 0;
      if (resSel) resSel.selectedIndex = 0;
      applyFilter();
    }
  }
  window.addEventListener("hashchange", unlockHash);

  readParams();
  applyFilter();
  unlockHash();
})();
