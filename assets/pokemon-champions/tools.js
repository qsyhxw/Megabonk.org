/* Pokémon Champions Interactive Tools (Zero-dependency, in-memory, zero storage, zero network) */
(function () {
  "use strict";

  function safeSelectValue(selectEl, paramVal) {
    if (!selectEl || !paramVal) return false;
    var opts = selectEl.options;
    for (var i = 0; i < opts.length; i++) {
      if (opts[i].value === paramVal) {
        selectEl.value = paramVal;
        return true;
      }
    }
    return false;
  }

  function rowSearchText(tr) {
    var cells = tr.querySelectorAll("td");
    var parts = [];
    for (var i = 0; i < cells.length; i++) {
      parts.push((cells[i].textContent || "").trim());
    }
    return parts.join(" ").toLowerCase();
  }

  /* 1. Hub Live Roster Lookup */
  function initHubLookup() {
    var input = document.getElementById("hub-search");
    var tierSel = document.getElementById("hub-tier");
    var grid = document.getElementById("hub-results");
    var countEl = document.getElementById("hub-count");
    if (!input || !grid) return;

    var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-slug]"));
    function render() {
      var q = (input.value || "").trim().toLowerCase();
      var t = tierSel ? tierSel.value : "all";
      var shown = 0;
      var limit = q || t !== "all" ? 24 : 4;
      for (var i = 0; i < cards.length; i++) {
        var c = cards[i];
        var hay = (c.getAttribute("data-search") || "").toLowerCase();
        var ct = c.getAttribute("data-tier") || "";
        var isMega = c.getAttribute("data-mega") === "1";
        var isMd = c.getAttribute("data-regmd") === "1";
        var okTier =
          t === "all" ||
          (t === "mega" && isMega) ||
          (t === "regmd" && isMd) ||
          ct === t;
        var okQ = !q || hay.indexOf(q) !== -1;
        if (okTier && okQ && shown < limit) {
          c.hidden = false;
          shown++;
        } else {
          c.hidden = true;
        }
      }
      if (countEl) {
        countEl.textContent =
          shown === 0
            ? "0 matching Pokémon — try a broader name or open the full Tier List."
            : "Showing " + shown + " of " + cards.length + " ranked Reg M-D Pokémon.";
      }
    }
    input.addEventListener("input", render);
    if (tierSel) tierSel.addEventListener("change", render);
    render();
  }

  /* 2. Tier List Table Filter + Sort + Safe URL Params + Anchor Auto-Unlock */
  function initTierFilter() {
    var table = document.getElementById("tier-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var qEl = document.getElementById("tier-q");
    var tierEl = document.getElementById("tier-select");
    var typeEl = document.getElementById("tier-type");
    var tagEl = document.getElementById("tier-tag");
    var sortEl = document.getElementById("tier-sort");
    var resetEl = document.getElementById("tier-reset");
    var countEl = document.getElementById("tier-count");

    var activeSlug = "";
    var params = new URLSearchParams(window.location.search);
    safeSelectValue(tierEl, params.get("tier") || "");
    safeSelectValue(typeEl, params.get("type") || "");
    safeSelectValue(tagEl, params.get("filter") || "");
    var slugParam = (params.get("pokemon") || "").trim().toLowerCase();
    if (slugParam) {
      for (var k = 0; k < rows.length; k++) {
        if ((rows[k].getAttribute("data-slug") || "") === slugParam) {
          activeSlug = slugParam;
          break;
        }
      }
    }

    function apply() {
      var q = (qEl ? qEl.value : "").trim().toLowerCase();
      var tf = tierEl ? tierEl.value : "all";
      var ty = typeEl ? typeEl.value : "all";
      var tg = tagEl ? tagEl.value : "all";
      var sv = sortEl ? sortEl.value : "score-desc";

      rows.sort(function (a, b) {
        if (sv === "name-asc") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sv === "score-asc") {
          return parseFloat(a.getAttribute("data-score") || "0") - parseFloat(b.getAttribute("data-score") || "0");
        }
        return parseFloat(b.getAttribute("data-score") || "0") - parseFloat(a.getAttribute("data-score") || "0");
      });
      for (var s = 0; s < rows.length; s++) {
        tbody.appendChild(rows[s]);
      }
      if (emptyRow) tbody.appendChild(emptyRow);

      var visible = 0;
      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        var okSlug = !activeSlug || r.getAttribute("data-slug") === activeSlug;
        var okTier = tf === "all" || r.getAttribute("data-tier") === tf;
        var types = (r.getAttribute("data-types") || "").split(",");
        var okType = ty === "all" || types.indexOf(ty) !== -1;
        var okTag =
          tg === "all" ||
          (tg === "mega" && r.getAttribute("data-mega") === "1") ||
          (tg === "regmd" && r.getAttribute("data-regmd") === "1") ||
          (tg === "singles" && r.getAttribute("data-singles") === "1");
        var okQ = !q || rowSearchText(r).indexOf(q) !== -1;
        var show = okSlug && okTier && okType && okTag && okQ;
        r.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " ranked Regulation M-D Pokémon.";
      }
    }

    function unlockForHash(hashStr) {
      var id = (hashStr || window.location.hash || "").replace(/^#/, "");
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !table.contains(target)) return;
      if (target.hidden) {
        activeSlug = "";
        if (qEl) qEl.value = "";
        if (tierEl) tierEl.value = "all";
        if (typeEl) typeEl.value = "all";
        if (tagEl) tagEl.value = "all";
        apply();
      }
      for (var i = 0; i < rows.length; i++) rows[i].classList.remove("is-highlighted");
      target.classList.add("is-highlighted");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    if (qEl) {
      qEl.addEventListener("input", function () {
        activeSlug = "";
        apply();
      });
    }
    [tierEl, typeEl, tagEl, sortEl].forEach(function (el) {
      if (el) el.addEventListener("change", apply);
    });
    if (resetEl) {
      resetEl.addEventListener("click", function () {
        activeSlug = "";
        if (qEl) qEl.value = "";
        if (tierEl) tierEl.value = "all";
        if (typeEl) typeEl.value = "all";
        if (tagEl) tagEl.value = "all";
        if (sortEl) sortEl.value = "score-desc";
        apply();
      });
    }

    var chips = document.querySelectorAll('.tier-chip[href^="#pk-"]');
    for (var c = 0; c < chips.length; c++) {
      chips[c].addEventListener("click", function (ev) {
        var href = this.getAttribute("href");
        if (href && href.charAt(0) === "#") {
          ev.preventDefault();
          if (history.replaceState) history.replaceState(null, "", href);
          unlockForHash(href);
        }
      });
    }
    window.addEventListener("hashchange", function () { unlockForHash(); });
    apply();
    if (window.location.hash) unlockForHash();
  }

  /* 3. Mega Evolutions 87-Entry Database Filter & Sort */
  function initMegaFilter() {
    var table = document.getElementById("mega-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var qEl = document.getElementById("mega-q");
    var batchEl = document.getElementById("mega-batch");
    var typeEl = document.getElementById("mega-type");
    var sortEl = document.getElementById("mega-sort");
    var resetEl = document.getElementById("mega-reset");
    var countEl = document.getElementById("mega-count");

    var activeSlug = "";
    var params = new URLSearchParams(window.location.search);
    safeSelectValue(batchEl, params.get("batch") || "");
    safeSelectValue(typeEl, params.get("type") || "");
    var megaParam = (params.get("mega") || "").trim().toLowerCase();
    if (megaParam) {
      for (var k = 0; k < rows.length; k++) {
        if ((rows[k].getAttribute("data-slug") || "") === megaParam) {
          activeSlug = megaParam;
          break;
        }
      }
    }

    function apply() {
      var q = (qEl ? qEl.value : "").trim().toLowerCase();
      var bf = batchEl ? batchEl.value : "all";
      var ty = typeEl ? typeEl.value : "all";
      var sv = sortEl ? sortEl.value : "bst-desc";

      rows.sort(function (a, b) {
        if (sv === "dex-asc") return parseInt(a.getAttribute("data-dex") || "0", 10) - parseInt(b.getAttribute("data-dex") || "0", 10);
        if (sv === "spe-desc") return parseInt(b.getAttribute("data-spe") || "0", 10) - parseInt(a.getAttribute("data-spe") || "0", 10);
        if (sv === "name-asc") return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        return parseInt(b.getAttribute("data-bst") || "0", 10) - parseInt(a.getAttribute("data-bst") || "0", 10);
      });
      for (var s = 0; s < rows.length; s++) tbody.appendChild(rows[s]);
      if (emptyRow) tbody.appendChild(emptyRow);

      var visible = 0;
      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        var okSlug = !activeSlug || r.getAttribute("data-slug") === activeSlug;
        var okBatch =
          bf === "all" ||
          (bf === "regmd" && r.getAttribute("data-regmd") === "1") ||
          (bf === "za" && r.getAttribute("data-za") === "1") ||
          (bf === "new-ability" && r.getAttribute("data-new-ab") === "1") ||
          (bf === "classic" && r.getAttribute("data-za") === "0");
        var types = (r.getAttribute("data-types") || "").split(",");
        var okType = ty === "all" || types.indexOf(ty) !== -1;
        var okQ = !q || rowSearchText(r).indexOf(q) !== -1;
        var show = okSlug && okBatch && okType && okQ;
        r.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) countEl.textContent = "Showing " + visible + " of " + rows.length + " Mega Evolutions.";
    }

    if (qEl) {
      qEl.addEventListener("input", function () {
        activeSlug = "";
        apply();
      });
    }
    [batchEl, typeEl, sortEl].forEach(function (el) {
      if (el) el.addEventListener("change", apply);
    });
    if (resetEl) {
      resetEl.addEventListener("click", function () {
        activeSlug = "";
        if (qEl) qEl.value = "";
        if (batchEl) batchEl.value = "all";
        if (typeEl) typeEl.value = "all";
        if (sortEl) sortEl.value = "bst-desc";
        apply();
      });
    }
    function unlockMegaHash(hashStr) {
      var id = (hashStr || window.location.hash || "").replace(/^#/, "");
      if (!id) return;
      var target = document.getElementById(id);
      if (!target || !table.contains(target)) return;
      if (target.hidden) {
        activeSlug = "";
        if (qEl) qEl.value = "";
        if (batchEl) batchEl.value = "all";
        if (typeEl) typeEl.value = "all";
        apply();
      }
      for (var i = 0; i < rows.length; i++) rows[i].classList.remove("is-highlighted");
      target.classList.add("is-highlighted");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    window.addEventListener("hashchange", function () { unlockMegaHash(); });
    apply();
    if (window.location.hash) unlockMegaHash();
  }

  /* 4. Copy Code Buttons (Strict Clipboard Fallback, SOP 08 F1) */
  function initCodeCopy() {
    var btns = document.querySelectorAll(".copy-btn[data-copy]");
    if (!btns.length) return;

    function selectCodeText(btn) {
      var row = btn.closest("tr");
      var codeEl = row ? row.querySelector(".code-pill") : null;
      if (codeEl && window.getSelection && document.createRange) {
        try {
          var range = document.createRange();
          range.selectNodeContents(codeEl);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
        } catch (e) {}
      }
    }

    function fallbackCopy(text) {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      var ok = false;
      try {
        ta.select();
        ok = document.execCommand("copy") === true;
      } catch (e) {
        ok = false;
      } finally {
        if (ta.parentNode) ta.parentNode.removeChild(ta);
      }
      return ok;
    }

    function setBtnState(btn, label, copied) {
      btn.textContent = label;
      btn.classList.toggle("copied", !!copied);
      if (copied) {
        window.setTimeout(function () {
          btn.textContent = "Copy";
          btn.classList.remove("copied");
        }, 1800);
      }
    }

    for (var i = 0; i < btns.length; i++) {
      btns[i].addEventListener("click", function () {
        var btn = this;
        var code = btn.getAttribute("data-copy") || "";
        if (!code) return;
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          try {
            var p = navigator.clipboard.writeText(code);
            if (p && typeof p.then === "function") {
              p.then(
                function () { setBtnState(btn, "Copied!", true); },
                function () {
                  if (fallbackCopy(code)) setBtnState(btn, "Copied!", true);
                  else { selectCodeText(btn); setBtnState(btn, "Copy manually", false); }
                }
              );
              return;
            }
          } catch (e) {}
        }
        if (fallbackCopy(code)) {
          setBtnState(btn, "Copied!", true);
        } else {
          selectCodeText(btn);
          setBtnState(btn, "Copy manually", false);
        }
      });
    }
  }

  /* 5. VP & Stat Points (32 / 66) Interactive Calculator */
  function initVpCalc() {
    var panel = document.getElementById("vp-calc-app");
    if (!panel) return;
    var statIds = ["sp-hp", "sp-atk", "sp-def", "sp-spa", "sp-spd", "sp-spe"];
    var movesEl = document.getElementById("vp-moves");
    var natureEl = document.getElementById("vp-nature");
    var abilityEl = document.getElementById("vp-ability");
    var recruitEl = document.getElementById("vp-recruit");
    var kpiPts = document.getElementById("kpi-pts");
    var kpiTrain = document.getElementById("kpi-train");
    var kpiTotal = document.getElementById("kpi-total");
    var kpiWins = document.getElementById("kpi-wins");
    var warnEl = document.getElementById("calc-warn");

    function spToEv(sp) {
      if (sp <= 0) return 0;
      return 4 + (sp - 1) * 8;
    }

    function recalc() {
      var totalSp = 0;
      var overSingle = false;
      for (var i = 0; i < statIds.length; i++) {
        var inp = document.getElementById(statIds[i]);
        var val = parseInt(inp ? inp.value : "0", 10);
        if (isNaN(val) || val < 0) val = 0;
        if (val > 32) overSingle = true;
        totalSp += val;
        var hint = document.getElementById(statIds[i] + "-ev");
        if (hint) {
          hint.textContent = "Lv.50 EV equiv: " + spToEv(Math.min(val, 32)) + " EV";
        }
      }
      var moves = parseInt(movesEl ? movesEl.value : "0", 10) || 0;
      var nat = natureEl && natureEl.checked ? 200 : 0;
      var ab = abilityEl && abilityEl.checked ? 400 : 0;
      var rec = recruitEl && recruitEl.checked ? 1000 : 0;

      var trainVp = totalSp * 2 + moves * 100 + nat + ab;
      var grandVp = trainVp + rec;
      var wins = Math.ceil(grandVp / 300);

      if (kpiPts) kpiPts.textContent = totalSp + " / 66";
      if (kpiTrain) kpiTrain.textContent = trainVp.toLocaleString() + " VP";
      if (kpiTotal) kpiTotal.textContent = grandVp.toLocaleString() + " VP";
      if (kpiWins) kpiWins.textContent = wins + (wins === 1 ? " Win" : " Wins");

      if (warnEl) {
        var msgs = [];
        if (overSingle) msgs.push("Each individual stat is capped at 32 Stat Points in Pokémon Champions.");
        if (totalSp > 66) msgs.push("Total Stat Points exceed the 66-point cap by " + (totalSp - 66) + ".");
        warnEl.textContent = msgs.join(" ");
        warnEl.classList.toggle("is-visible", msgs.length > 0);
      }
    }

    statIds.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener("input", recalc);
    });
    [movesEl, natureEl, abilityEl, recruitEl].forEach(function (el) {
      if (el) el.addEventListener("change", recalc);
    });
    var presets = panel.querySelectorAll("[data-preset]");
    for (var p = 0; p < presets.length; p++) {
      presets[p].addEventListener("click", function () {
        var vals = (this.getAttribute("data-preset") || "").split(",");
        if (vals.length === 6) {
          for (var j = 0; j < 6; j++) {
            var el = document.getElementById(statIds[j]);
            if (el) el.value = vals[j];
          }
          recalc();
        }
      });
    }
    recalc();
  }

  initHubLookup();
  initTierFilter();
  initMegaFilter();
  initCodeCopy();
  initVpCalc();
})();
