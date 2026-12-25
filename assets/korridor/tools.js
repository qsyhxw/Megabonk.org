/* Local browser-only interactive filters & Weight calculator for KORRIDOR guides.
   No network requests, no storage, progressive enhancement over static HTML tables. */
(function () {
  "use strict";

  function rowSearchText(tr) {
    var cells = tr.querySelectorAll("td");
    var parts = [];
    for (var i = 0; i < cells.length; i++) {
      parts.push((cells[i].textContent || "").trim());
    }
    return parts.join(" ").toLowerCase();
  }

  function selectOptionIfValid(selectEl, rawVal) {
    if (!selectEl || rawVal === null || rawVal === "") return;
    var opts = selectEl.options;
    for (var i = 0; i < opts.length; i++) {
      if (opts[i].value === rawVal) {
        selectEl.value = rawVal;
        return;
      }
    }
  }

  function ensureEmptyRow(tbody, colSpan, message) {
    var empty = tbody.querySelector("tr.empty-filter-row");
    if (!empty) {
      empty = document.createElement("tr");
      empty.className = "empty-filter-row";
      var td = document.createElement("td");
      td.colSpan = colSpan;
      td.textContent = message;
      empty.appendChild(td);
      tbody.appendChild(empty);
    }
    return empty;
  }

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
    var rEmpty = ensureEmptyRow(tbody, 6, "No runes match your current filter. Click Reset to view all runes.");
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
        var okQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        var show = okArea && okTier && okQ;
        tr.hidden = !show;
        if (show) shown += 1;
      });
      tbody.appendChild(rEmpty);
      rEmpty.hidden = shown > 0;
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
    var gTbody = gemTable.querySelector("tbody");
    var gRows = Array.prototype.slice.call(gTbody.querySelectorAll("tr"));
    var gEmpty = ensureEmptyRow(gTbody, 5, "No unique gems match your current filter. Click Reset to view all gems.");

    function applyGems() {
      var q = (gSearch && gSearch.value || "").trim().toLowerCase();
      var shop = gShop ? gShop.value : "all";
      var shown = 0;
      gRows.forEach(function (tr) {
        var okShop = shop === "all" || tr.getAttribute("data-shop") === shop;
        var okQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        var show = okShop && okQ;
        tr.hidden = !show;
        if (show) shown += 1;
      });
      gTbody.appendChild(gEmpty);
      gEmpty.hidden = shown > 0;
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

  // 4. All 89 Shop Items Filter & Sorter (/korridor/items/)
  var itemTable = document.getElementById("items-table");
  if (itemTable) {
    var iSearch = document.getElementById("item-search");
    var iShop = document.getElementById("item-shop");
    var iCat = document.getElementById("item-cat");
    var iSort = document.getElementById("item-sort");
    var iCount = document.getElementById("item-count");
    var iReset = document.getElementById("item-reset");
    var iTbody = itemTable.querySelector("tbody");
    var iRows = Array.prototype.slice.call(iTbody.querySelectorAll("tr"));
    var iEmpty = ensureEmptyRow(iTbody, 6, "No shop items match your filter. Click Reset to view all items.");

    var iParams = new URLSearchParams(window.location.search);
    if (iSearch && iParams.get("q")) iSearch.value = iParams.get("q");
    selectOptionIfValid(iShop, iParams.get("shop"));
    selectOptionIfValid(iCat, iParams.get("cat"));

    var currencyRank = { Gold: 1, Seals: 2, Unsellable: 3 };

    function applyItems() {
      var q = (iSearch && iSearch.value || "").trim().toLowerCase();
      var shop = iShop ? iShop.value : "all";
      var cat = iCat ? iCat.value : "all";
      var sortBy = iSort ? iSort.value : "shop";

      iRows.sort(function (a, b) {
        if (sortBy === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sortBy === "price-asc" || sortBy === "price-desc") {
          var ca = currencyRank[a.getAttribute("data-currency")] || 9;
          var cb = currencyRank[b.getAttribute("data-currency")] || 9;
          if (ca !== cb) return ca - cb;
          var pa = Number(a.getAttribute("data-price") || 0);
          var pb = Number(b.getAttribute("data-price") || 0);
          if (pa !== pb) return sortBy === "price-asc" ? pa - pb : pb - pa;
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        var sa = Number(a.getAttribute("data-order") || 0);
        var sb = Number(b.getAttribute("data-order") || 0);
        return sa - sb;
      });

      var shown = 0;
      iRows.forEach(function (tr) {
        iTbody.appendChild(tr);
        var rowShops = (tr.getAttribute("data-shop") || "").toLowerCase();
        var okShop = shop === "all" || rowShops.indexOf(shop.toLowerCase()) !== -1;
        var okCat = cat === "all" || tr.getAttribute("data-cat") === cat;
        var okQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        var show = okShop && okCat && okQ;
        tr.hidden = !show;
        if (show) shown += 1;
      });
      iTbody.appendChild(iEmpty);
      iEmpty.hidden = shown > 0;
      if (iCount) iCount.textContent = "Showing " + shown + " of " + iRows.length + " shop items";
    }

    [iSearch, iShop, iCat, iSort].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", applyItems);
      el.addEventListener("change", applyItems);
    });
    if (iReset) {
      iReset.addEventListener("click", function () {
        if (iSearch) iSearch.value = "";
        if (iShop) iShop.value = "all";
        if (iCat) iCat.value = "all";
        if (iSort) iSort.value = "shop";
        applyItems();
      });
    }
    applyItems();
  }

  // 5. All 105 Achievements Filter & Sorter (/korridor/achievements/)
  var achTable = document.getElementById("achievements-table");
  if (achTable) {
    var aSearch = document.getElementById("ach-search");
    var aCat = document.getElementById("ach-cat");
    var aVis = document.getElementById("ach-vis");
    var aSort = document.getElementById("ach-sort");
    var aCount = document.getElementById("ach-count");
    var aReset = document.getElementById("ach-reset");
    var aTbody = achTable.querySelector("tbody");
    var aRows = Array.prototype.slice.call(aTbody.querySelectorAll("tr"));
    var aEmpty = ensureEmptyRow(aTbody, 5, "No achievements match your filter. Click Reset to view all achievements.");

    var aParams = new URLSearchParams(window.location.search);
    if (aSearch && aParams.get("q")) aSearch.value = aParams.get("q");
    selectOptionIfValid(aCat, aParams.get("cat"));
    selectOptionIfValid(aVis, aParams.get("vis"));

    function applyAchs() {
      var q = (aSearch && aSearch.value || "").trim().toLowerCase();
      var cat = aCat ? aCat.value : "all";
      var vis = aVis ? aVis.value : "all";
      var sortBy = aSort ? aSort.value : "pct-desc";

      aRows.sort(function (a, b) {
        if (sortBy === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sortBy === "pct-asc") {
          var pa = Number(a.getAttribute("data-pct") || 0);
          var pb = Number(b.getAttribute("data-pct") || 0);
          if (pa !== pb) return pa - pb;
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        var pdA = Number(a.getAttribute("data-pct") || 0);
        var pdB = Number(b.getAttribute("data-pct") || 0);
        if (pdA !== pdB) return pdB - pdA;
        return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
      });

      var shown = 0;
      aRows.forEach(function (tr) {
        aTbody.appendChild(tr);
        var okCat = cat === "all" || tr.getAttribute("data-cat") === cat;
        var okVis = vis === "all" || tr.getAttribute("data-vis") === vis;
        var okQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        var show = okCat && okVis && okQ;
        tr.hidden = !show;
        if (show) shown += 1;
      });
      aTbody.appendChild(aEmpty);
      aEmpty.hidden = shown > 0;
      if (aCount) aCount.textContent = "Showing " + shown + " of " + aRows.length + " achievements";
    }

    [aSearch, aCat, aVis, aSort].forEach(function (el) {
      if (!el) return;
      el.addEventListener("input", applyAchs);
      el.addEventListener("change", applyAchs);
    });
    if (aReset) {
      aReset.addEventListener("click", function () {
        if (aSearch) aSearch.value = "";
        if (aCat) aCat.value = "all";
        if (aVis) aVis.value = "all";
        if (aSort) aSort.value = "pct-desc";
        applyAchs();
      });
    }
    applyAchs();
  }
})();
