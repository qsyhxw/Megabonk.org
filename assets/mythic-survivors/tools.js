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
          if (status) status.textContent = "Copy unavailable in this browser; select and copy " + code + " manually.";
          return;
        }
        var prev = btn.textContent;
        btn.textContent = "Copied";
        if (status) status.textContent = "Copied code " + code + " to clipboard.";
        setTimeout(function () { btn.textContent = prev; }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(code).then(function () { done(true); }).catch(function () { fallbackCopy(code, done); });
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
    try { ok = Boolean(document.execCommand("copy")); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    cb(ok);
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
        var okQ = !q || (tr.textContent || "").toLowerCase().indexOf(q) !== -1;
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

    // Support ?class= query deep-link
    try {
      var params = new URLSearchParams(window.location.search);
      var qc = params.get("class");
      if (qc && clsSelect) {
        Array.prototype.slice.call(clsSelect.options).forEach(function (opt) {
          if (opt.value.toLowerCase() === qc.toLowerCase()) clsSelect.value = opt.value;
        });
      }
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
      img.alt = cls.name;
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
      forgeOut.innerHTML =
        "<strong>Forge Level " + row.level + "</strong> — Cost: <strong>" + row.ember_cost + " Embers</strong> per craft · " +
        "Craft Odds: <strong>" + row.odds + "</strong> · " +
        "Post-Ch.35 Bonus Exalted Rune Chance: <strong>" + row.exalted_chance + "</strong> " +
        "(expected ~" + avgCrafts.toLocaleString() + " crafts / ~" + avgEmbers.toLocaleString() + " Embers per Exalted roll).";
    }
    forgeSelect.addEventListener("change", updateForge);
    updateForge();
  }
})();
