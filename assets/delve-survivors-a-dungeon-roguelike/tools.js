/* Delve Survivors local interactive tools (pure in-memory, zero storage, zero network) */
(function () {
  "use strict";

  function initEditionPicker() {
    var form = document.getElementById("edition-picker-form");
    var out = document.getElementById("edition-picker-output");
    if (!form || !out) return;

    var platSel = document.getElementById("pick-platform");
    var prefSel = document.getElementById("pick-priority");
    var cloudSel = document.getElementById("pick-cloud");

    function update() {
      var plat = platSel ? platSel.value : "pc";
      var pref = prefSel ? prefSel.value : "lowest-price";
      var cloud = cloudSel ? cloudSel.value : "no";

      var headline = "";
      var detail = "";
      var caveat = "";

      if (plat === "ps5-xbox") {
        headline = "No PS5, Xbox, or Mobile version announced yet";
        detail = "Buy the Steam PC/macOS release ($12.99 USD, currently $10.39 at 20% off until Jan 4, 2027) or plan for the Nintendo Switch / Switch 2 launch on Jan 21, 2027.";
        caveat = "Avoid third-party mobile lookalikes with similar titles; iDiOSLAB and NGJ have only confirmed PC/Mac, Switch, and Switch 2.";
      } else if (plat === "switch2" && pref === "physical-ost") {
        headline = "Nintendo Switch 2 Physical Edition (Japan · JPY 4,950)";
        detail = "Scheduled for Jan 21, 2027 (planned, Japan). Early purchases are planned to include a numbered OST book; NGJ is preparing a serial-code merchandise giveaway, and store bonuses vary by retailer while supplies last.";
        caveat = "Ships as a Switch 2 Game-Key Card: an internet connection and full game download are required on first play.";
      } else if (plat === "switch2") {
        headline = "Nintendo Switch 2 Digital eShop (Planned Jan 21, 2027)";
        detail = "Planned at JPY 3,500 in Japan (~$19.99 USD reported in press coverage). Supports all 11 planned languages including English.";
        caveat = "If you want to play today at a lower price, Steam PC/Mac is already live at $10.39 USD during the launch-season 20% discount.";
      } else if (plat === "switch1") {
        headline = "Nintendo Switch Digital eShop (Planned Jan 21, 2027)";
        detail = "Planned at JPY 2,500 in Japan (~$16.99 USD reported in press coverage), ¥1,000 less than the Switch 2 digital tier.";
        caveat = "Physical Game-Key Card retail packages in Japan are listed exclusively for Nintendo Switch 2, not original Switch.";
      } else if (plat === "deck") {
        headline = "Steam PC Edition on Steam Deck ($10.39 Sale / $12.99 Base)";
        detail = "Developers tested Delve Survivors on Steam Deck throughout production with full controller support, keyboard/touch options, and adjustable text size.";
        caveat = cloud === "yes"
          ? "Important: Steam Cloud saves are not active yet (delayed while iDiOSLAB builds overwrite protection), so PC and Steam Deck saves stay local per device."
          : "Store compatibility badge still shows Unknown while awaiting official Valve review, though full controller input works out of the box.";
      } else {
        headline = pref === "physical-ost"
          ? "Steam Game + Soundtrack Bundle ($13.84 Sale / $17.98 Base)"
          : "Steam PC / macOS Digital ($10.39 at -20% through Jan 4, 2027)";
        detail = "Play Patch v1.0.5 immediately on Windows 10/11 (64-bit) or macOS 11+ (Apple Silicon M1+ or Intel) with 4 GB RAM and 1 GB storage.";
        caveat = cloud === "yes"
          ? "Note: Steam Cloud is still in development as of 21 Dec 2026; back up your local save before switching machines."
          : "No active standalone Steam demo is live right now after the Dec 3 Bullet Heaven 4.0 window ended.";
      }

      out.textContent = "";
      var h = document.createElement("p");
      var strong = document.createElement("strong");
      strong.textContent = "Recommended pick: " + headline;
      h.appendChild(strong);
      var p1 = document.createElement("p");
      p1.textContent = detail;
      var p2 = document.createElement("p");
      p2.textContent = caveat;
      out.appendChild(h);
      out.appendChild(p1);
      out.appendChild(p2);
    }

    form.addEventListener("change", update);
    update();
  }

  function initClassMatcher() {
    var form = document.getElementById("class-matcher-form");
    var out = document.getElementById("class-matcher-output");
    if (!form || !out) return;

    var styleSel = document.getElementById("match-style");
    var riskSel = document.getElementById("match-risk");

    function update() {
      var style = styleSel ? styleSel.value : "safe";
      var risk = riskSel ? riskSel.value : "casual";

      var clsId = "warrior";
      var clsName = "Warrior";
      var why = "Starts with STR 2 / DEF 2 and Rusty Sword. Highest early survivability while learning enemy turn rhythms, Spider Cave choke points, and melee bump combat.";

      if (style === "speed") {
        clsId = "archer";
        clsName = "Archer";
        why = "Starts with DEX 2, Bow Attack, and +20% movement speed to outpace swarms and manage the 1,000-turn torch clock. Upgrade armor early before facing the Slime Forest boss.";
      } else if (style === "spells") {
        clsId = "mage";
        clsName = "Mage";
        why = "Starts with MGC 3, Mage Bolts (buffed to lifetime 2 in Patch v1.0.5), and +10% XP gain to snowball Magic-scaling skills like Blood Siphon and Ice Storm.";
      }

      var modeName = "Casual";
      var modeNote = "Keep dungeon progress, equipment, and gold on death. Items drop normally in Casual; higher modes grant bonus drop rates.";
      if (risk === "roguelite") {
        modeName = "Casual Rogue (Rogue-lite)";
        modeNote = "Resets dungeon world progress to Spider Cave on death, but keeps equipment and gold with higher drop rates than Casual.";
      } else if (risk === "hardcore") {
        modeName = "HardCore";
        modeNote = "Lose all progress, equipment, and gold on death (pre-launch June 11, 2026 patch notes also noted save deletion) in exchange for the highest drop rates. Pair with Warrior or prioritize early defensive skills like Ice Block (30 HP in v1.0.5).";
      }

      var cards = document.querySelectorAll("[data-class-card]");
      for (var i = 0; i < cards.length; i++) {
        var card = cards[i];
        if (card.getAttribute("data-class-card") === clsId) {
          card.classList.add("highlight-card");
        } else {
          card.classList.remove("highlight-card");
        }
      }

      out.textContent = "";
      var p1 = document.createElement("p");
      var s1 = document.createElement("strong");
      s1.textContent = "Recommended start: " + clsName + " + " + modeName;
      p1.appendChild(s1);
      var p2 = document.createElement("p");
      p2.textContent = why;
      var p3 = document.createElement("p");
      p3.textContent = "Mode rule: " + modeNote;
      out.appendChild(p1);
      out.appendChild(p2);
      out.appendChild(p3);
    }

    form.addEventListener("change", update);
    update();
  }

  function initPatchLedger() {
    var table = document.getElementById("patch-ledger-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-cat]"));
    var emptyRow = document.getElementById("patch-empty-row");
    var searchInput = document.getElementById("patch-search");
    var sortSelect = document.getElementById("patch-sort");
    var countEl = document.getElementById("patch-count");
    var buttons = Array.prototype.slice.call(document.querySelectorAll("[data-cat-filter]"));
    var activeCat = "all";

    function rowSearchText(tr) {
      var cells = tr.querySelectorAll("td");
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || "").trim());
      }
      return parts.join(" ").toLowerCase();
    }

    function applyFilterAndSort() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var sortBy = sortSelect ? sortSelect.value : "date-desc";

      rows.sort(function (a, b) {
        var da = a.getAttribute("data-date") || "";
        var db = b.getAttribute("data-date") || "";
        var na = (a.getAttribute("data-name") || "").toLowerCase();
        var nb = (b.getAttribute("data-name") || "").toLowerCase();
        if (sortBy === "date-asc") return da.localeCompare(db) || na.localeCompare(nb);
        if (sortBy === "name-asc") return na.localeCompare(nb);
        return db.localeCompare(da) || na.localeCompare(nb);
      });

      var visible = 0;
      for (var i = 0; i < rows.length; i++) {
        var tr = rows[i];
        tbody.appendChild(tr);
        var cat = tr.getAttribute("data-cat") || "";
        var matchCat = activeCat === "all" || cat === activeCat;
        var matchQ = !q || rowSearchText(tr).indexOf(q) !== -1;
        if (matchCat && matchQ) {
          tr.classList.remove("is-hidden");
          visible++;
        } else {
          tr.classList.add("is-hidden");
        }
      }
      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.classList.toggle("is-hidden", visible > 0);
      }
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " verified patch and mechanics entries";
      }
    }

    function setCat(cat) {
      activeCat = cat;
      for (var i = 0; i < buttons.length; i++) {
        var b = buttons[i];
        b.setAttribute("aria-pressed", b.getAttribute("data-cat-filter") === activeCat ? "true" : "false");
      }
      applyFilterAndSort();
    }

    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        setCat(btn.getAttribute("data-cat-filter") || "all");
      });
    });

    if (searchInput) searchInput.addEventListener("input", applyFilterAndSort);
    if (sortSelect) sortSelect.addEventListener("change", applyFilterAndSort);

    // Preselect category from URL query ?cat=
    var params = new URLSearchParams(window.location.search);
    var urlCat = params.get("cat");
    if (urlCat) {
      var exists = buttons.some(function (b) { return b.getAttribute("data-cat-filter") === urlCat; });
      if (exists) activeCat = urlCat;
    }

    function unlockHashTarget() {
      rows.forEach(function (r) { r.classList.remove("is-targeted"); });
      var h = window.location.hash;
      if (!h || h.length < 2) return;
      var rawId = h.slice(1);
      var id = rawId;
      try {
        id = decodeURIComponent(rawId);
      } catch (e) {
        id = rawId;
      }
      var target = document.getElementById(id);
      if (!target || !table.contains(target)) return;
      if (target.classList.contains("is-hidden")) {
        if (searchInput) searchInput.value = "";
        setCat("all");
      }
      target.classList.add("is-targeted");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    setCat(activeCat);
    unlockHashTarget();
    window.addEventListener("hashchange", unlockHashTarget);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initEditionPicker();
    initClassMatcher();
    initPatchLedger();
  });
})();
