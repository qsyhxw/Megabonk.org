/* Local browser-only interactive filters, presets, URL sync & Weight calculator for KORRIDOR guides.
   No network requests, no localStorage/cookies, progressive enhancement over static HTML tables. */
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

  function selectOptionCI(selectEl, rawVal) {
    if (!selectEl || rawVal === null || rawVal === "") return;
    var want = String(rawVal).trim().toLowerCase();
    var opts = selectEl.options;
    for (var i = 0; i < opts.length; i++) {
      if (opts[i].value.toLowerCase() === want) {
        selectEl.value = opts[i].value;
        return;
      }
    }
    for (var j = 0; j < opts.length; j++) {
      if (opts[j].value !== "all" && opts[j].value.toLowerCase().indexOf(want) !== -1) {
        selectEl.value = opts[j].value;
        return;
      }
    }
  }

  function replaceUrlParams(params, hash) {
    if (!window.history || !window.history.replaceState) return;
    var qs = params.toString();
    var h = hash !== undefined ? hash : window.location.hash;
    var next = window.location.pathname + (qs ? "?" + qs : "") + (h || "");
    try {
      window.history.replaceState(null, "", next);
    } catch (_) {}
  }

  function copyShareUrl(btn, statusEl, urlStr) {
    function flash(msg) {
      if (statusEl) {
        statusEl.textContent = msg;
      }
      if (btn) {
        var orig = btn.getAttribute("data-orig-label") || btn.textContent;
        if (!btn.getAttribute("data-orig-label")) btn.setAttribute("data-orig-label", orig);
        btn.textContent = msg;
        window.setTimeout(function () {
          btn.textContent = orig;
        }, 2000);
      }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(urlStr).then(
        function () { flash("Share link copied!"); },
        function () { flash("URL updated in bar"); }
      );
    } else {
      flash("URL updated in bar");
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

  // 1. Rune Weight & Shop Offset Calculator (/korridor/builds/)
  var calcRoot = document.getElementById("weight-calc");
  if (calcRoot) {
    var runeBoxes = Array.prototype.slice.call(calcRoot.querySelectorAll('input[type="checkbox"][data-kind="rune"]'));
    var offsetBoxes = Array.prototype.slice.call(calcRoot.querySelectorAll('input[type="checkbox"][data-kind="offset"]'));
    var allBoxes = runeBoxes.concat(offsetBoxes);
    var presetBtns = Array.prototype.slice.call(calcRoot.querySelectorAll("button.preset-btn[data-preset]"));
    var cardPresetLinks = Array.prototype.slice.call(document.querySelectorAll("a[data-load-preset]"));
    var outTotal = document.getElementById("wc-total");
    var outBreakdown = document.getElementById("wc-breakdown");
    var outStatus = document.getElementById("wc-status");
    var outPicked = document.getElementById("wc-picked");
    var outPresetNote = document.getElementById("wc-preset-note");
    var clearBtn = document.getElementById("wc-clear");
    var shareBtn = document.getElementById("wc-share");
    var shareStatus = document.getElementById("wc-share-status");

    var PRESETS = {
      "focus-echo-boss": {
        label: "Focus + Echo Boss Shredder",
        runes: ["spread", "scar"],
        offsets: ["bust-of-saint-louis"],
        note: "Core Focus + Echo have no published weight card; Spread (+25) + Scar (+5) with Bust of Saint Louis (-5) stays agile at +25 net."
      },
      "scar-silver-rapid": {
        label: "Silver Bullet + Scar Rapid-Hit",
        runes: ["silver-bullet", "scar", "silver-gem"],
        offsets: ["von-abegescheidenheit"],
        note: "Silver Bullet (+40) + Scar (+5) + Silver Gem (+20) totals +65 published weight; Von abegescheidenheit (-20) brings it down to +45."
      },
      "damocles-armor-tank": {
        label: "Damocles + Holy Bash Armor Tank",
        runes: [],
        offsets: ["escutcheon", "bust-of-saint-louis"],
        note: "Damocles, Holy Bash, Goliath, and Bloodbat carry no published weight card; Escutcheon (+5) is canceled out by Bust of Saint Louis (-5)."
      },
      "holy-bullet-opener": {
        label: "Holy Bullet + Fervor Burst",
        runes: [],
        offsets: ["flute", "heart-of-saint-luke"],
        note: "Focus, Holy Bullet, Holy Fervor, and Holy Cleanse carry no published weight card; Flute (-10) + Heart of Saint Luke (-5) add additive fire-rate speed."
      },
      "heavy-pierce-destroyer": {
        label: "Heavy Destroyer + Pierce Offset Check",
        runes: ["destroyer", "pierce", "spread"],
        offsets: ["glass-nail", "von-abegescheidenheit", "drums"],
        note: "Extreme heavy combo (+285 published) trimmed by Glass Nail (-50), Von abegescheidenheit (-20), and Drums (-10) — still pair Bust of Saint Antonio."
      }
    };

    var activePresetId = "";

    function getPreset(pid) {
      return pid && Object.prototype.hasOwnProperty.call(PRESETS, pid) ? PRESETS[pid] : null;
    }

    function setActivePresetUI(pid) {
      var pr = getPreset(pid);
      activePresetId = pr ? pid : "";
      presetBtns.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-preset") === activePresetId ? "true" : "false");
      });
      if (outPresetNote) {
        if (pr) {
          outPresetNote.textContent = "Preset loaded: " + pr.label + " — " + pr.note;
          outPresetNote.hidden = false;
        } else {
          outPresetNote.textContent = "";
          outPresetNote.hidden = true;
        }
      }
    }

    function buildCalcParams() {
      var p = new URLSearchParams();
      if (getPreset(activePresetId)) {
        p.set("preset", activePresetId);
        return p;
      }
      var rIds = [];
      runeBoxes.forEach(function (cb) { if (cb.checked) rIds.push(cb.getAttribute("data-id")); });
      var oIds = [];
      offsetBoxes.forEach(function (cb) { if (cb.checked) oIds.push(cb.getAttribute("data-id")); });
      if (rIds.length) p.set("runes", rIds.join(","));
      if (oIds.length) p.set("offset", oIds.join(","));
      return p;
    }

    function updateCalc(shouldSyncUrl) {
      var runeTotal = 0;
      var offsetTotal = 0;
      var picked = [];
      runeBoxes.forEach(function (cb) {
        if (cb.checked) {
          var w = Number(cb.getAttribute("data-weight") || 0);
          runeTotal += w;
          picked.push((cb.getAttribute("data-name") || cb.value) + " (+" + w + ")");
        }
      });
      offsetBoxes.forEach(function (cb) {
        if (cb.checked) {
          var w = Number(cb.getAttribute("data-weight") || 0);
          offsetTotal += w;
          picked.push((cb.getAttribute("data-name") || cb.value) + " (" + (w > 0 ? "+" : "") + w + ")");
        }
      });
      var net = runeTotal + offsetTotal;
      if (outTotal) outTotal.textContent = (net > 0 ? "+" : "") + String(net);
      if (outBreakdown) {
        outBreakdown.textContent = "Runes/Gems: +" + runeTotal + " · Shop Gear: " + (offsetTotal > 0 ? "+" : "") + offsetTotal;
      }
      if (outStatus) {
        if (!picked.length) {
          outStatus.textContent = "No weighted items selected — unlisted runes are excluded from this subtotal";
        } else if (net < 0) {
          outStatus.textContent = "Negative net weight — adds additively to fire-rate bonuses since the 24 Dec Winter Patch";
        } else if (net === 0) {
          outStatus.textContent = "Neutral net weight (0) — zero published movement or reload drag";
        } else if (net <= 50) {
          outStatus.textContent = "Low known drag — safe strafe speed for Cluny walls and Simon fire lanes";
        } else if (net <= 100) {
          outStatus.textContent = "Heavy published subtotal — add Haste or negative-weight shop gear (Glass Nail, Von abegescheidenheit)";
        } else {
          outStatus.textContent = "Very heavy subtotal — offset with Glass Nail (-50) or Bust of Saint Antonio before Cluny/Sorbonne";
        }
      }
      if (outPicked) {
        outPicked.textContent = picked.length ? picked.join(", ") : "None selected";
      }
      if (shouldSyncUrl) {
        replaceUrlParams(buildCalcParams(), "#weight-calc-sec");
      }
    }

    function applyPreset(pid, shouldSyncUrl) {
      var pr = getPreset(pid);
      if (!pr) return false;
      allBoxes.forEach(function (cb) { cb.checked = false; });
      runeBoxes.forEach(function (cb) {
        if (pr.runes.indexOf(cb.getAttribute("data-id")) !== -1) cb.checked = true;
      });
      offsetBoxes.forEach(function (cb) {
        if (pr.offsets.indexOf(cb.getAttribute("data-id")) !== -1) cb.checked = true;
      });
      setActivePresetUI(pid);
      updateCalc(shouldSyncUrl);
      return true;
    }

    allBoxes.forEach(function (cb) {
      cb.addEventListener("change", function () {
        setActivePresetUI("");
        updateCalc(true);
      });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-preset"), true);
      });
    });

    cardPresetLinks.forEach(function (a) {
      a.addEventListener("click", function (ev) {
        var pid = a.getAttribute("data-load-preset");
        if (getPreset(pid)) {
          ev.preventDefault();
          applyPreset(pid, true);
          var sec = document.getElementById("weight-calc-sec");
          if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        allBoxes.forEach(function (cb) { cb.checked = false; });
        setActivePresetUI("");
        replaceUrlParams(new URLSearchParams(), "");
        updateCalc(false);
        if (shareStatus) shareStatus.textContent = "";
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var params = buildCalcParams();
        replaceUrlParams(params, "#weight-calc-sec");
        var qs = params.toString();
        var fullUrl = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#weight-calc-sec";
        copyShareUrl(shareBtn, shareStatus, fullUrl);
      });
    }

    // Hydrate from URL query params (?preset=... or ?runes=...&offset=...)
    var cParams = new URLSearchParams(window.location.search);
    var pPreset = (cParams.get("preset") || "").trim().toLowerCase();
    if (getPreset(pPreset)) {
      applyPreset(pPreset, false);
    } else {
      var rParam = (cParams.get("runes") || "").trim().toLowerCase();
      var oParam = (cParams.get("offset") || "").trim().toLowerCase();
      if (rParam) {
        var rSet = rParam.split(",").map(function (s) { return s.trim(); }).filter(Boolean);
        runeBoxes.forEach(function (cb) {
          if (rSet.indexOf((cb.getAttribute("data-id") || "").toLowerCase()) !== -1) cb.checked = true;
        });
      }
      if (oParam) {
        var oSet = oParam.split(",").map(function (s) { return s.trim(); }).filter(Boolean);
        offsetBoxes.forEach(function (cb) {
          if (oSet.indexOf((cb.getAttribute("data-id") || "").toLowerCase()) !== -1) cb.checked = true;
        });
      }
      setActivePresetUI("");
      updateCalc(false);
    }
  }

  // 2 & 3. All 35 Runes & 35 Unique Gems Filters (/korridor/runes-tier-list/)
  var runeTable = document.getElementById("runes-table");
  var gemTable = document.getElementById("gems-table");
  if (runeTable || gemTable) {
    var rSearch = document.getElementById("rune-search");
    var rArea = document.getElementById("rune-area");
    var rTier = document.getElementById("rune-tier");
    var rSort = document.getElementById("rune-sort");
    var rCount = document.getElementById("rune-count");
    var rReset = document.getElementById("rune-reset");
    var rShare = document.getElementById("rune-share");
    var rShareStatus = document.getElementById("rune-share-status");

    var gSearch = document.getElementById("gem-search");
    var gShop = document.getElementById("gem-shop");
    var gCount = document.getElementById("gem-count");
    var gReset = document.getElementById("gem-reset");
    var gShare = document.getElementById("gem-share");
    var gShareStatus = document.getElementById("gem-share-status");

    function buildRuneGemParams(includeFreeText) {
      var p = new URLSearchParams();
      if (includeFreeText && rSearch && rSearch.value.trim()) p.set("q", rSearch.value.trim());
      if (rArea && rArea.value !== "all") p.set("area", rArea.value);
      if (rTier && rTier.value !== "all") p.set("tier", rTier.value);
      if (rSort && rSort.value !== "tier") p.set("sort", rSort.value);
      if (includeFreeText && gSearch && gSearch.value.trim()) p.set("gq", gSearch.value.trim());
      if (gShop && gShop.value !== "all") p.set("gshop", gShop.value);
      return p;
    }

    var rgParams = new URLSearchParams(window.location.search);
    if (rSearch && rgParams.get("q")) rSearch.value = rgParams.get("q");
    selectOptionCI(rArea, rgParams.get("area"));
    selectOptionCI(rTier, rgParams.get("tier"));
    selectOptionCI(rSort, rgParams.get("sort"));
    if (gSearch && rgParams.get("gq")) gSearch.value = rgParams.get("gq");
    selectOptionCI(gShop, rgParams.get("gshop") || rgParams.get("shop"));

    if (runeTable) {
      var tbody = runeTable.querySelector("tbody");
      var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
      var rEmpty = ensureEmptyRow(tbody, 6, "No runes match your current filter. Click Reset to view all runes.");
      var tierRank = { S: 1, A: 2, B: 3 };

      var applyRunes = function (shouldSync) {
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
          var ta = Object.prototype.hasOwnProperty.call(tierRank, a.getAttribute("data-tier")) ? tierRank[a.getAttribute("data-tier")] : 9;
          var tb = Object.prototype.hasOwnProperty.call(tierRank, b.getAttribute("data-tier")) ? tierRank[b.getAttribute("data-tier")] : 9;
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
        if (shouldSync) replaceUrlParams(buildRuneGemParams(false), "#all-runes");
      };

      if (rSearch) {
        rSearch.addEventListener("input", function () { applyRunes(false); });
      }
      [rArea, rTier, rSort].forEach(function (el) {
        if (!el) return;
        el.addEventListener("change", function () { applyRunes(true); });
      });
      if (rReset) {
        rReset.addEventListener("click", function () {
          if (rSearch) rSearch.value = "";
          if (rArea) rArea.value = "all";
          if (rTier) rTier.value = "all";
          if (rSort) rSort.value = "tier";
          applyRunes(true);
          if (rShareStatus) rShareStatus.textContent = "";
        });
      }
      if (rShare) {
        rShare.addEventListener("click", function () {
          var p = buildRuneGemParams(true);
          replaceUrlParams(p, "#all-runes");
          var qs = p.toString();
          var fullUrl = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#all-runes";
          copyShareUrl(rShare, rShareStatus, fullUrl);
        });
      }
      applyRunes(false);

      var revealRuneByHash = function (hash) {
        if (!hash || hash.indexOf("#rune-") !== 0) return;
        var target = document.getElementById(hash.slice(1));
        if (!target || !runeTable.contains(target)) return;
        if (target.hidden) {
          if (rSearch) rSearch.value = "";
          if (rArea) rArea.value = "all";
          if (rTier) rTier.value = "all";
          applyRunes(false);
        }
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      };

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

    if (gemTable) {
      var gTbody = gemTable.querySelector("tbody");
      var gRows = Array.prototype.slice.call(gTbody.querySelectorAll("tr"));
      var gEmpty = ensureEmptyRow(gTbody, 5, "No unique gems match your current filter. Click Reset to view all gems.");

      var applyGems = function (shouldSync) {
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
        if (shouldSync) replaceUrlParams(buildRuneGemParams(false), "#unique-gems");
      };

      if (gSearch) {
        gSearch.addEventListener("input", function () { applyGems(false); });
      }
      if (gShop) {
        gShop.addEventListener("change", function () { applyGems(true); });
      }
      if (gReset) {
        gReset.addEventListener("click", function () {
          if (gSearch) gSearch.value = "";
          if (gShop) gShop.value = "all";
          applyGems(true);
          if (gShareStatus) gShareStatus.textContent = "";
        });
      }
      if (gShare) {
        gShare.addEventListener("click", function () {
          var p = buildRuneGemParams(true);
          replaceUrlParams(p, "#unique-gems");
          var qs = p.toString();
          var fullUrl = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#unique-gems";
          copyShareUrl(gShare, gShareStatus, fullUrl);
        });
      }
      applyGems(false);
    }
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
    var iShare = document.getElementById("item-share");
    var iShareStatus = document.getElementById("item-share-status");
    var iTbody = itemTable.querySelector("tbody");
    var iRows = Array.prototype.slice.call(iTbody.querySelectorAll("tr"));
    var iEmpty = ensureEmptyRow(iTbody, 6, "No shop items match your filter. Click Reset to view all items.");

    var iParams = new URLSearchParams(window.location.search);
    if (iSearch && iParams.get("q")) iSearch.value = iParams.get("q");
    selectOptionCI(iShop, iParams.get("shop"));
    selectOptionCI(iCat, iParams.get("cat"));
    selectOptionCI(iSort, iParams.get("sort"));

    var currencyRank = { Gold: 1, Seals: 2, Unsellable: 3 };

    function buildItemParams(includeFreeText) {
      var p = new URLSearchParams();
      if (includeFreeText && iSearch && iSearch.value.trim()) p.set("q", iSearch.value.trim());
      if (iShop && iShop.value !== "all") p.set("shop", iShop.value);
      if (iCat && iCat.value !== "all") p.set("cat", iCat.value);
      if (iSort && iSort.value !== "shop") p.set("sort", iSort.value);
      return p;
    }

    function applyItems(shouldSync) {
      var q = (iSearch && iSearch.value || "").trim().toLowerCase();
      var shop = iShop ? iShop.value : "all";
      var cat = iCat ? iCat.value : "all";
      var sortBy = iSort ? iSort.value : "shop";

      iRows.sort(function (a, b) {
        if (sortBy === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sortBy === "price-asc" || sortBy === "price-desc") {
          var ca = Object.prototype.hasOwnProperty.call(currencyRank, a.getAttribute("data-currency")) ? currencyRank[a.getAttribute("data-currency")] : 9;
          var cb = Object.prototype.hasOwnProperty.call(currencyRank, b.getAttribute("data-currency")) ? currencyRank[b.getAttribute("data-currency")] : 9;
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
      if (shouldSync) replaceUrlParams(buildItemParams(false), "");
    }

    if (iSearch) {
      iSearch.addEventListener("input", function () { applyItems(false); });
    }
    [iShop, iCat, iSort].forEach(function (el) {
      if (!el) return;
      el.addEventListener("change", function () { applyItems(true); });
    });
    if (iReset) {
      iReset.addEventListener("click", function () {
        if (iSearch) iSearch.value = "";
        if (iShop) iShop.value = "all";
        if (iCat) iCat.value = "all";
        if (iSort) iSort.value = "shop";
        applyItems(true);
        if (iShareStatus) iShareStatus.textContent = "";
      });
    }
    if (iShare) {
      iShare.addEventListener("click", function () {
        var p = buildItemParams(true);
        replaceUrlParams(p, "#items-filter-box");
        var qs = p.toString();
        var fullUrl = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#items-filter-box";
        copyShareUrl(iShare, iShareStatus, fullUrl);
      });
    }
    applyItems(false);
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
    var aShare = document.getElementById("ach-share");
    var aShareStatus = document.getElementById("ach-share-status");
    var aTbody = achTable.querySelector("tbody");
    var aRows = Array.prototype.slice.call(aTbody.querySelectorAll("tr"));
    var aEmpty = ensureEmptyRow(aTbody, 5, "No achievements match your filter. Click Reset to view all achievements.");

    var aParams = new URLSearchParams(window.location.search);
    if (aSearch && aParams.get("q")) aSearch.value = aParams.get("q");
    selectOptionCI(aCat, aParams.get("cat"));
    selectOptionCI(aVis, aParams.get("vis"));
    selectOptionCI(aSort, aParams.get("sort"));

    function buildAchParams(includeFreeText) {
      var p = new URLSearchParams();
      if (includeFreeText && aSearch && aSearch.value.trim()) p.set("q", aSearch.value.trim());
      if (aCat && aCat.value !== "all") p.set("cat", aCat.value);
      if (aVis && aVis.value !== "all") p.set("vis", aVis.value);
      if (aSort && aSort.value !== "pct-desc") p.set("sort", aSort.value);
      return p;
    }

    function applyAchs(shouldSync) {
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
      if (shouldSync) replaceUrlParams(buildAchParams(false), "");
    }

    if (aSearch) {
      aSearch.addEventListener("input", function () { applyAchs(false); });
    }
    [aCat, aVis, aSort].forEach(function (el) {
      if (!el) return;
      el.addEventListener("change", function () { applyAchs(true); });
    });
    if (aReset) {
      aReset.addEventListener("click", function () {
        if (aSearch) aSearch.value = "";
        if (aCat) aCat.value = "all";
        if (aVis) aVis.value = "all";
        if (aSort) aSort.value = "pct-desc";
        applyAchs(true);
        if (aShareStatus) aShareStatus.textContent = "";
      });
    }
    if (aShare) {
      aShare.addEventListener("click", function () {
        var p = buildAchParams(true);
        replaceUrlParams(p, "#ach-filter-box");
        var qs = p.toString();
        var fullUrl = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#ach-filter-box";
        copyShareUrl(aShare, aShareStatus, fullUrl);
      });
    }
    applyAchs(false);
  }
})();
