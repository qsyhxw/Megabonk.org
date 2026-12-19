/* Pokémon Survivor Burst local interactive tools (Megabonk.org)
   Pure client-side helpers: no network calls, no storage writes, no tracking.
   Covers:
   1. Copy buttons on /codes/ with strict clipboard + execCommand boolean fallback
   2. Category filter on /updates/
   3. 5-mode switcher + hash auto-unlock on /tier-list/
   4. 119-Pokemon search/mode/unlock filter + numeric sort + query param preselect on /pokemon/
*/
(function () {
  "use strict";

  function selectCodeText(btn) {
    var row = btn.closest("tr");
    var codeEl = row ? row.querySelector("code.code-pill") : null;
    if (!codeEl) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(codeEl);
      var sel = window.getSelection();
      if (sel) {
        sel.removeAllRanges();
        sel.addRange(range);
      }
    } catch (_) {}
  }

  function setCopyState(btn, state, label) {
    btn.setAttribute("data-state", state);
    btn.textContent = label;
    window.setTimeout(function () {
      btn.setAttribute("data-state", "idle");
      btn.textContent = "Copy";
    }, 2200);
  }

  function fallbackExecCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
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
    var btns = document.querySelectorAll("button.copy-btn[data-copy]");
    btns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var text = btn.getAttribute("data-copy") || "";
        if (!text) return;
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          try {
            var p = navigator.clipboard.writeText(text);
            if (p && typeof p.then === "function") {
              p.then(
                function () {
                  setCopyState(btn, "copied", "Copied");
                },
                function () {
                  if (fallbackExecCopy(text)) {
                    setCopyState(btn, "copied", "Copied");
                  } else {
                    selectCodeText(btn);
                    setCopyState(btn, "manual", "Copy manually");
                  }
                }
              );
              return;
            }
          } catch (_) {
            // Fall through to execCommand
          }
        }
        if (fallbackExecCopy(text)) {
          setCopyState(btn, "copied", "Copied");
        } else {
          selectCodeText(btn);
          setCopyState(btn, "manual", "Copy manually");
        }
      });
    });
  }

  function initPatchFilter() {
    var select = document.getElementById("psb-patch-cat");
    var search = document.getElementById("psb-patch-q");
    var status = document.getElementById("psb-patch-status");
    var cards = Array.prototype.slice.call(document.querySelectorAll(".patch-card[data-cat]"));
    var empty = document.getElementById("psb-patch-empty");
    if (!select || !cards.length) return;

    function apply() {
      var cat = select.value;
      var q = (search ? search.value : "").trim().toLowerCase();
      var shown = 0;
      cards.forEach(function (card) {
        var cOk = cat === "all" || card.getAttribute("data-cat") === cat;
        var text = (card.textContent || "").toLowerCase();
        var qOk = !q || text.indexOf(q) !== -1;
        var vis = cOk && qOk;
        card.hidden = !vis;
        if (vis) shown += 1;
      });
      if (empty) empty.hidden = shown > 0;
      if (status) {
        status.textContent = "Showing " + shown + " of " + cards.length + " verified patch releases.";
      }
    }

    select.addEventListener("change", apply);
    if (search) search.addEventListener("input", apply);
    apply();
  }

  function initTierTabs() {
    var tabs = Array.prototype.slice.call(document.querySelectorAll(".mode-tab[data-mode-panel]"));
    var panels = Array.prototype.slice.call(document.querySelectorAll(".tier-mode-panel[data-mode]"));
    var runPanels = Array.prototype.slice.call(document.querySelectorAll(".runs-mode-panel[data-mode]"));
    if (!tabs.length || !panels.length) return;

    function showMode(mode) {
      tabs.forEach(function (t) {
        var active = t.getAttribute("data-mode-panel") === mode;
        t.setAttribute("aria-pressed", active ? "true" : "false");
        t.classList.toggle("is-active", active);
      });
      panels.forEach(function (p) {
        p.hidden = p.getAttribute("data-mode") !== mode;
      });
      runPanels.forEach(function (p) {
        p.hidden = p.getAttribute("data-mode") !== mode;
      });
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        showMode(t.getAttribute("data-mode-panel"));
      });
    });

    var params = new URLSearchParams(window.location.search);
    var initMode = params.get("mode");
    if (initMode && panels.some(function (p) { return p.getAttribute("data-mode") === initMode; })) {
      showMode(initMode);
    }

    function unlockFromHash() {
      var hash = window.location.hash.replace(/^#/, "");
      if (!hash) return;
      var target = document.getElementById(hash);
      if (!target) return;
      var panel = target.closest(".tier-mode-panel[data-mode], .runs-mode-panel[data-mode]");
      if (panel && panel.hidden) {
        showMode(panel.getAttribute("data-mode"));
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }

    window.addEventListener("hashchange", unlockFromHash);
    unlockFromHash();
  }

  function initRosterTable() {
    var table = document.getElementById("psb-roster-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var qInput = document.getElementById("psb-roster-q");
    var modeSel = document.getElementById("psb-roster-mode");
    var unlockSel = document.getElementById("psb-roster-unlock");
    var sortSel = document.getElementById("psb-roster-sort");
    var statusEl = document.getElementById("psb-roster-status");
    var emptyRow = document.getElementById("psb-roster-empty");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));

    function rowText(tr) {
      return Array.prototype.map.call(tr.cells, function (c) {
        return (c.textContent || "").trim();
      }).join(" ").toLowerCase();
    }

    function apply(resetForHash) {
      if (resetForHash) {
        if (qInput) qInput.value = "";
        if (modeSel) modeSel.value = "all";
        if (unlockSel) unlockSel.value = "all";
      }
      var q = (qInput ? qInput.value : "").trim().toLowerCase();
      var mode = modeSel ? modeSel.value : "all";
      var unlock = unlockSel ? unlockSel.value : "all";
      var sortBy = sortSel ? sortSel.value : "top100";

      rows.sort(function (a, b) {
        if (sortBy === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sortBy === "score") {
          return Number(b.getAttribute("data-score") || 0) - Number(a.getAttribute("data-score") || 0);
        }
        if (sortBy === "modes") {
          var dm = Number(b.getAttribute("data-modes-count") || 0) - Number(a.getAttribute("data-modes-count") || 0);
          return dm !== 0 ? dm : Number(b.getAttribute("data-top100") || 0) - Number(a.getAttribute("data-top100") || 0);
        }
        var dt = Number(b.getAttribute("data-top100") || 0) - Number(a.getAttribute("data-top100") || 0);
        if (dt !== 0) return dt;
        return Number(b.getAttribute("data-score") || 0) - Number(a.getAttribute("data-score") || 0);
      });

      var shown = 0;
      rows.forEach(function (tr) {
        tbody.appendChild(tr);
        var mList = (tr.getAttribute("data-modes") || "").split(",");
        var mOk = mode === "all" || mList.indexOf(mode) !== -1;
        var uOk = unlock === "all" || tr.getAttribute("data-unlock") === unlock;
        var qOk = !q || rowText(tr).indexOf(q) !== -1;
        var vis = mOk && uOk && qOk;
        tr.hidden = !vis;
        if (vis) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + rows.length + " ranked playable Pokémon.";
      }
    }

    var params = new URLSearchParams(window.location.search);
    if (modeSel && params.get("mode")) {
      var mv = params.get("mode");
      if (Array.prototype.some.call(modeSel.options, function (o) { return o.value === mv; })) {
        modeSel.value = mv;
      }
    }
    if (unlockSel && params.get("unlock")) {
      var uv = params.get("unlock");
      if (Array.prototype.some.call(unlockSel.options, function (o) { return o.value === uv; })) {
        unlockSel.value = uv;
      }
    }

    if (qInput) qInput.addEventListener("input", function () { apply(false); });
    if (modeSel) modeSel.addEventListener("change", function () { apply(false); });
    if (unlockSel) unlockSel.addEventListener("change", function () { apply(false); });
    if (sortSel) sortSel.addEventListener("change", function () { apply(false); });

    // Auto-unlock hidden filtered row when jumping to a #poke-<slug> anchor
    function ensureHashVisible() {
      var hash = window.location.hash.replace(/^#/, "");
      if (!hash) return;
      var el = document.getElementById(hash);
      if (el && el.tagName === "TR" && el.hidden) {
        apply(true);
        el.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
    window.addEventListener("hashchange", ensureHashVisible);

    apply(false);
    ensureHashVisible();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    initPatchFilter();
    initTierTabs();
    initRosterTable();
  });
})();
