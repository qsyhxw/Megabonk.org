/* Local browser-only interactive filters & Weight calculator for KORRIDOR guides.
   No network requests, no storage, progressive enhancement over static HTML tables. */
(function () {
  "use strict";

  // 1. Rune Weight & Loadout Calculator (/korridor/builds/)
  var calcRoot = document.getElementById("weight-calc");
  if (calcRoot) {
    var boxes = Array.prototype.slice.call(calcRoot.querySelectorAll('input[type="checkbox"][data-weight]'));
    var outTotal = document.getElementById("wc-total");
    var outStatus = document.getElementById("wc-status");
    var outPicked = document.getElementById("wc-picked");
    var clearBtn = document.getElementById("wc-clear");

    function updateCalc() {
      var total = 0;
      var picked = [];
      boxes.forEach(function (cb) {
        if (cb.checked) {
          total += Number(cb.getAttribute("data-weight") || 0);
          picked.push(cb.getAttribute("data-name") || cb.value);
        }
      });
      if (outTotal) outTotal.textContent = String(total);
      if (outStatus) {
        if (total === 0) {
          outStatus.textContent = "No weighted runes selected — unlisted runes are excluded from this subtotal";
        } else if (total <= 50) {
          outStatus.textContent = "Published subtotal only — low known drag; unlisted runes are excluded";
        } else if (total <= 100) {
          outStatus.textContent = "Heavy published subtotal — add Haste or negative-weight shop gear";
        } else {
          outStatus.textContent = "Very heavy published subtotal — offset with negative-weight shop gear before Cluny/Sorbonne";
        }
      }
      if (outPicked) {
        outPicked.textContent = picked.length ? picked.join(", ") : "None selected";
      }
    }

    boxes.forEach(function (cb) { cb.addEventListener("change", updateCalc); });
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        boxes.forEach(function (cb) { cb.checked = false; });
        updateCalc();
      });
    }
    updateCalc();
  }

  // 2. All 35 Runes Filter & Sorter (/korridor/runes-tier-list/)
  var runeTable = document.getElementById("runes-table");
  if (runeTable) {
    var rSearch = document.getElementById("rune-search");
    var rArea = document.getElementById("rune-area");
    var rTier = document.getElementById("rune-tier");
    var rSort = document.getElementById("rune-sort");
    var rCount = document.getElementById("rune-count");
    var rReset = document.getElementById("rune-reset");
    var tbody = runeTable.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
    var tierRank = { S: 1, A: 2, B: 3 };

    function applyRunes() {
      var q = (rSearch && rSearch.value || "").trim().toLowerCase();
      var area = rArea ? rArea.value : "all";
      var tier = rTier ? rTier.value : "all";
      var sortBy = rSort ? rSort.value : "tier";

      rows.sort(function (a, b) {
        if (sortBy === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sortBy === "area") {
          return (a.getAttribute("data-area") || "").localeCompare(b.getAttribute("data-area") || "");
        }
        if (sortBy === "weight") {
          return Number(b.getAttribute("data-weight") || -1) - Number(a.getAttribute("data-weight") || -1);
        }
        var ta = tierRank[a.getAttribute("data-tier")] || 9;
        var tb = tierRank[b.getAttribute("data-tier")] || 9;
        if (ta !== tb) return ta - tb;
        return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
      });

      var shown = 0;
      rows.forEach(function (tr) {
        tbody.appendChild(tr);
        var okArea = area === "all" || tr.getAttribute("data-area") === area;
        var okTier = tier === "all" || tr.getAttribute("data-tier") === tier;
        var okQ = !q || tr.textContent.toLowerCase().indexOf(q) !== -1;
        var show = okArea && okTier && okQ;
        tr.hidden = !show;
        if (show) shown += 1;
      });
      if (rCount) rCount.textContent = "Showing " + shown + " of " + rows.length + " runes";
    }

    [rSearch, rArea, rTier, rSort].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", applyRunes);
      el.addEventListener("change", applyRunes);
    });
    if (rReset) {
      rReset.addEventListener("click", function () {
        if (rSearch) rSearch.value = "";
        if (rArea) rArea.value = "all";
        if (rTier) rTier.value = "all";
        if (rSort) rSort.value = "tier";
        applyRunes();
      });
    }
    applyRunes();

    function revealRuneByHash(hash) {
      if (!hash || hash.indexOf("#rune-") !== 0) return;
      var target = document.getElementById(hash.slice(1));
      if (!target || !runeTable.contains(target)) return;
      if (target.hidden) {
        if (rSearch) rSearch.value = "";
        if (rArea) rArea.value = "all";
        if (rTier) rTier.value = "all";
        applyRunes();
      }
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    Array.prototype.slice.call(document.querySelectorAll('a.tier-chip[href^="#rune-"]')).forEach(function (a) {
      a.addEventListener("click", function () {
        revealRuneByHash(a.getAttribute("href"));
      });
    });
    window.addEventListener("hashchange", function () {
      revealRuneByHash(window.location.hash);
    });
    if (window.location.hash && window.location.hash.indexOf("#rune-") === 0) {
      revealRuneByHash(window.location.hash);
    }
  }

  // 3. All 35 Unique Gems Shop Filter (/korridor/runes-tier-list/#unique-gems)
  var gemTable = document.getElementById("gems-table");
  if (gemTable) {
    var gSearch = document.getElementById("gem-search");
    var gShop = document.getElementById("gem-shop");
    var gCount = document.getElementById("gem-count");
    var gReset = document.getElementById("gem-reset");
    var gRows = Array.prototype.slice.call(gemTable.querySelectorAll("tbody tr"));

    function applyGems() {
      var q = (gSearch && gSearch.value || "").trim().toLowerCase();
      var shop = gShop ? gShop.value : "all";
      var shown = 0;
      gRows.forEach(function (tr) {
        var okShop = shop === "all" || tr.getAttribute("data-shop") === shop;
        var okQ = !q || tr.textContent.toLowerCase().indexOf(q) !== -1;
        var show = okShop && okQ;
        tr.hidden = !show;
        if (show) shown += 1;
      });
      if (gCount) gCount.textContent = "Showing " + shown + " of " + gRows.length + " unique gems";
    }

    [gSearch, gShop].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", applyGems);
      el.addEventListener("change", applyGems);
    });
    if (gReset) {
      gReset.addEventListener("click", function () {
        if (gSearch) gSearch.value = "";
        if (gShop) gShop.value = "all";
        applyGems();
      });
    }
    applyGems();
  }
})();
