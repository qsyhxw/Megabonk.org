/* Mythic Survivors local interactive tools (in-memory only; zero network or storage). */
(function () {
  "use strict";

  // 1. Hub Quick Finder Tabs
  var tabs = document.querySelectorAll("[data-ms-tab]");
  if (tabs.length) {
    tabs.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-ms-tab");
        tabs.forEach(function (b) {
          var active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        });
        document.querySelectorAll("[data-ms-panel]").forEach(function (panel) {
          panel.hidden = panel.getAttribute("data-ms-panel") !== key;
        });
      });
    });
  }

  // 2. Copy Gift Code Buttons (/mythic-survivors/codes/)
  document.querySelectorAll("[data-copy-code]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.getAttribute("data-copy-code") || "";
      var status = document.getElementById("copy-status");
      function done(ok) {
        if (!ok) {
          btn.textContent = "Copy manually";
          if (status) status.textContent = "Copy unavailable in this browser; select and copy " + code + " manually.";
          return;
        }
        var prev = btn.textContent;
        btn.textContent = "Copied";
        if (status) status.textContent = "Copied code " + code + " to clipboard.";
        setTimeout(function () { btn.textContent = prev; }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        try {
          var p = navigator.clipboard.writeText(code);
          if (p && typeof p.then === "function") {
            p.then(function () { done(true); }).catch(function () { fallbackCopy(code, done); });
          } else {
            fallbackCopy(code, done);
          }
        } catch (e) {
          fallbackCopy(code, done);
        }
      } else {
        fallbackCopy(code, done);
      }
    });
  });

  function fallbackCopy(text, cb) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "absolute";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy") === true; } catch (e) { ok = false; }
    document.body.removeChild(ta);
    cb(ok);
  }

  function safeSelectByValue(sel, rawVal) {
    if (!sel || !rawVal) return false;
    var target = String(rawVal).trim().toLowerCase();
    var aliasMap = { archer: "ranger", mage: "arcanist" };
    if (aliasMap[target]) target = aliasMap[target];
    var opts = Array.prototype.slice.call(sel.options);
    for (var i = 0; i < opts.length; i++) {
      if (opts[i].value.toLowerCase() === target) {
        sel.value = opts[i].value;
        return true;
      }
    }
    return false;
  }

  // 3. Weapon Tier List Filter (/mythic-survivors/tier-list/)
  var weaponTable = document.getElementById("weapon-tier-table");
  if (weaponTable) {
    var clsSelect = document.getElementById("filter-weapon-class");
    var gradeSelect = document.getElementById("filter-weapon-grade");
    var searchInput = document.getElementById("filter-weapon-search");
    var countEl = document.getElementById("weapon-filter-count");
    var rows = Array.prototype.slice.call(weaponTable.querySelectorAll("tbody tr"));

    function applyWeaponFilter() {
      var cVal = clsSelect ? clsSelect.value : "all";
      var gVal = gradeSelect ? gradeSelect.value : "all";
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var shown = 0;
      rows.forEach(function (tr) {
        var okC = cVal === "all" || tr.getAttribute("data-class") === cVal;
        var okG = gVal === "all" || tr.getAttribute("data-grade") === gVal;
        var cellsText = Array.prototype.map.call(tr.cells, function (td) { return td.textContent || ""; }).join(" ");
        var aliasText = tr.getAttribute("data-alias") || "";
        var okQ = !q || (cellsText + " " + aliasText).toLowerCase().indexOf(q) !== -1;
        var vis = okC && okG && okQ;
        tr.hidden = !vis;
        if (vis) shown++;
      });
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " weapons";
      }
    }

    if (clsSelect) clsSelect.addEventListener("change", applyWeaponFilter);
    if (gradeSelect) gradeSelect.addEventListener("change", applyWeaponFilter);
    if (searchInput) searchInput.addEventListener("input", applyWeaponFilter);

    try {
      var params = new URLSearchParams(window.location.search);
      safeSelectByValue(clsSelect, params.get("class"));
      safeSelectByValue(gradeSelect, params.get("grade"));
    } catch (e) {}
    applyWeaponFilter();
  }

  // 4. Class Side-by-Side Comparison Tool (/mythic-survivors/best-class/)
  var cmpA = document.getElementById("compare-class-a");
  var cmpB = document.getElementById("compare-class-b");
  var cmpDataEl = document.getElementById("ms-classes-json");
  if (cmpA && cmpB && cmpDataEl) {
    var classesList = [];
    try { classesList = JSON.parse(cmpDataEl.textContent || "[]"); } catch (e) {}
    var byId = {};
    classesList.forEach(function (c) { byId[c.id] = c; });

    function renderCol(elId, cls) {
      var box = document.getElementById(elId);
      if (!box || !cls) return;
      box.innerHTML = "";
      var head = document.createElement("div");
      head.className = "compare-head";
      var img = document.createElement("img");
      img.src = cls.icon;
      img.alt = "";
      img.width = 52;
      img.height = 52;
      img.className = "class-icon-sm";
      var meta = document.createElement("div");
      var h = document.createElement("strong");
      h.textContent = cls.name + " (" + cls.type + ")";
      var sub = document.createElement("div");
      sub.className = "muted-note";
      sub.textContent = cls.role + " · Overall " + cls.tier_overall + " · Boss " + cls.tier_boss + " · Arena " + cls.tier_arena;
      meta.appendChild(h);
      meta.appendChild(sub);
      head.appendChild(img);
      head.appendChild(meta);
      box.appendChild(head);

      var dl = document.createElement("ul");
      [
        "Defense: " + (cls.melee_dr ? "30% innate melee damage reduction (outside Arena & Guild Wars)" : "Ranged (no 30% melee reduction)"),
        "Lv.100 Global Mastery: " + cls.mastery_100,
        "Top Weapons: " + cls.signature_weapons.join(", "),
        "Best Armor Sets: " + cls.best_armor_sets.join(" / "),
        "Talent System: " + cls.talent_system,
        "Best Role: " + cls.best_for
      ].forEach(function (line) {
        var li = document.createElement("li");
        li.textContent = line;
        dl.appendChild(li);
      });
      box.appendChild(dl);
    }

    function updateCompare() {
      renderCol("compare-out-a", byId[cmpA.value]);
      renderCol("compare-out-b", byId[cmpB.value]);
    }
    cmpA.addEventListener("change", updateCompare);
    cmpB.addEventListener("change", updateCompare);
    updateCompare();
  }

  // 5. Interactive Rune Rank Lookup & Forge Calculator (/mythic-survivors/runes-forge/)
  var runeSelect = document.getElementById("rune-rank-select");
  var runeTable = document.getElementById("rune-values-table");
  if (runeSelect && runeTable) {
    var rankBadge = document.getElementById("rune-drop-summary");
    var dropMap = {};
    try { dropMap = JSON.parse((document.getElementById("ms-drops-json") || {}).textContent || "{}"); } catch (e) {}

    function updateRuneRank() {
      var rk = runeSelect.value;
      runeTable.querySelectorAll("tbody tr").forEach(function (tr) {
        var val = tr.getAttribute("data-rank-" + rk.toLowerCase().replace(/[^a-z0-9]+/g, "-")) || "-";
        var cell = tr.querySelector(".rune-roll-val");
        if (cell) cell.textContent = val;
      });
      if (rankBadge && dropMap[rk]) {
        rankBadge.textContent = rk + " salvage drop chance: " + dropMap[rk].standard + " (standard gear) · " + dropMap[rk].s_tier + " (S-Tier gear)";
      }
    }
    runeSelect.addEventListener("change", updateRuneRank);
    updateRuneRank();

    var runeSort = document.getElementById("rune-sort-select");
    if (runeSort) {
      var runeBody = runeTable.querySelector("tbody");
      function applyRuneSort() {
        if (!runeBody) return;
        var mode = runeSort.value;
        var list = Array.prototype.slice.call(runeBody.querySelectorAll("tr"));
        list.sort(function (a, b) {
          if (mode === "weight") {
            return (parseFloat(b.getAttribute("data-weight") || "0") - parseFloat(a.getAttribute("data-weight") || "0")) ||
              (parseInt(a.getAttribute("data-idx") || "0", 10) - parseInt(b.getAttribute("data-idx") || "0", 10));
          }
          if (mode === "ascmax") {
            return (parseFloat(b.getAttribute("data-ascmax") || "0") - parseFloat(a.getAttribute("data-ascmax") || "0")) ||
              (parseInt(a.getAttribute("data-idx") || "0", 10) - parseInt(b.getAttribute("data-idx") || "0", 10));
          }
          return parseInt(a.getAttribute("data-idx") || "0", 10) - parseInt(b.getAttribute("data-idx") || "0", 10);
        });
        list.forEach(function (tr) { runeBody.appendChild(tr); });
      }
      runeSort.addEventListener("change", applyRuneSort);
      applyRuneSort();
    }
  }

  var forgeSelect = document.getElementById("forge-level-select");
  var forgeOut = document.getElementById("forge-calc-out");
  var forgeDataEl = document.getElementById("ms-forge-json");
  if (forgeSelect && forgeOut && forgeDataEl) {
    var forgeList = [];
    try { forgeList = JSON.parse(forgeDataEl.textContent || "[]"); } catch (e) {}
    var forgeByLv = {};
    forgeList.forEach(function (row) { forgeByLv[String(row.level)] = row; });

    function updateForge() {
      var row = forgeByLv[forgeSelect.value];
      if (!row) return;
      var pct = parseFloat(String(row.exalted_chance).replace("%", "")) || 0;
      var avgCrafts = pct > 0 ? Math.round(100 / pct) : 0;
      var avgEmbers = avgCrafts * row.ember_cost;
      forgeOut.textContent =
        "Forge Level " + row.level + " — Cost: " + row.ember_cost + " Embers per craft · " +
        "Craft Odds: " + row.odds + " · " +
        "Post-Ch.35 Bonus Exalted Rune Chance: " + row.exalted_chance +
        " (expected ~" + avgCrafts.toLocaleString() + " crafts / ~" + avgEmbers.toLocaleString() + " Embers per Exalted roll).";
    }
    forgeSelect.addEventListener("change", updateForge);
    updateForge();
  }

  // 6. Skill & Ultimate Tier List Filter (/mythic-survivors/skills-tier-list/)
  var skillTable = document.getElementById("skill-tier-table");
  if (skillTable) {
    var skCls = document.getElementById("filter-skill-class");
    var skCat = document.getElementById("filter-skill-cat");
    var skSearch = document.getElementById("filter-skill-search");
    var skCount = document.getElementById("skill-filter-count");
    var skEmpty = document.getElementById("skill-empty-msg");
    var skRows = Array.prototype.slice.call(skillTable.querySelectorAll("tbody tr"));

    function applySkillFilter() {
      var cVal = skCls ? skCls.value : "all";
      var catVal = skCat ? skCat.value : "all";
      var q = skSearch ? skSearch.value.trim().toLowerCase() : "";
      var shown = 0;
      skRows.forEach(function (tr) {
        var classes = (tr.getAttribute("data-classes") || "").split("|");
        var okC = cVal === "all" || classes.indexOf("All") !== -1 || classes.indexOf(cVal) !== -1;
        var okCat = catVal === "all" || tr.getAttribute("data-category") === catVal;
        var rowText = Array.prototype.map.call(tr.cells, function (td) { return td.textContent || ""; }).join(" ");
        var okQ = !q || rowText.toLowerCase().indexOf(q) !== -1;
        var vis = okC && okCat && okQ;
        tr.hidden = !vis;
        if (vis) shown++;
      });
      if (skCount) {
        skCount.textContent = "Showing " + shown + " of " + skRows.length + " abilities & ultimates";
      }
      if (skEmpty) {
        skEmpty.hidden = shown > 0;
      }
    }

    if (skCls) skCls.addEventListener("change", applySkillFilter);
    if (skCat) skCat.addEventListener("change", applySkillFilter);
    if (skSearch) skSearch.addEventListener("input", applySkillFilter);

    // Unlock hidden filtered rows when jumping from top .tier-grid chips (03 §8)
    document.querySelectorAll("[data-ms-jump]").forEach(function (link) {
      link.addEventListener("click", function () {
        var tid = link.getAttribute("data-ms-jump");
        var target = tid ? document.getElementById(tid) : null;
        if (target && target.hidden) {
          if (skCls) skCls.value = "all";
          if (skCat) skCat.value = "all";
          if (skSearch) skSearch.value = "";
          applySkillFilter();
        }
      });
    });

    try {
      var sp = new URLSearchParams(window.location.search);
      safeSelectByValue(skCls, sp.get("class"));
      safeSelectByValue(skCat, sp.get("category"));
    } catch (e) {}
    applySkillFilter();
  }

  // 7. 36-Point Talent Tree Preset Switcher (/reaver-build/ & /druid-build/)
  var treeBox = document.querySelector("[data-ms-tree-box]");
  var treeDataEl = document.getElementById("ms-tree-presets-json");
  var treeTable = document.getElementById("tree-nodes-table");
  if (treeBox && treeDataEl && treeTable) {
    var presets = {};
    try { presets = JSON.parse(treeDataEl.textContent || "{}"); } catch (e) {}
    var treeBtns = treeBox.querySelectorAll("[data-ms-tree-preset]");
    var treeSummary = document.getElementById("tree-preset-summary");
    var tRows = Array.prototype.slice.call(treeTable.querySelectorAll("tbody tr"));

    function applyTreePreset(key) {
      var p = presets[key];
      if (!p) return;
      treeBtns.forEach(function (b) {
        var active = b.getAttribute("data-ms-tree-preset") === key;
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-pressed", active ? "true" : "false");
      });
      var total = 0;
      tRows.forEach(function (tr) {
        var pts = parseInt(tr.getAttribute("data-pts-" + key) || "0", 10) || 0;
        var maxR = tr.getAttribute("data-max-ranks") || "1";
        total += pts;
        tr.classList.toggle("is-picked", pts > 0);
        tr.classList.toggle("is-skipped", pts === 0);
        var cell = tr.querySelector(".tree-pts-cell");
        if (cell) {
          cell.textContent = "";
          var span = document.createElement("span");
          span.className = "badge " + (pts > 0 ? "badge-s" : "badge-c");
          span.textContent = pts + "/" + maxR;
          cell.appendChild(span);
        }
      });
      if (treeSummary) {
        treeSummary.textContent = p.label + " (" + total + "/36 pts): " + p.summary;
      }
    }

    treeBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyTreePreset(btn.getAttribute("data-ms-tree-preset"));
      });
    });
  }
})();
