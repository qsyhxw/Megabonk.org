/* Lexicon Virus local interactive filters, Rule Builder & Protocol Synergy Checker.
 * Runs strictly in memory — zero network requests, zero cookies, zero storage.
 */
(function () {
  "use strict";

  function norm(s) {
    return String(s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function rowText(tr) {
    return norm(
      Array.prototype.map
        .call(tr.cells, function (td) {
          return td.textContent || "";
        })
        .join(" ")
    );
  }

  /* 1. Generic Filterable Table (Tags, Mods, Units) with deep-link ?color=/?cat=/?tag= */
  function initFilterTable(panel) {
    var tableId = panel.getAttribute("data-table-id");
    var table = tableId ? document.getElementById(tableId) : null;
    if (!table || !table.tBodies || !table.tBodies[0]) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchInput = panel.querySelector('input[data-filter="search"]');
    var select1 = panel.querySelector('select[data-filter="primary"]');
    var select2 = panel.querySelector('select[data-filter="secondary"]');
    var sortSel = panel.querySelector('select[data-filter="sort"]');
    var chips = Array.prototype.slice.call(panel.querySelectorAll(".chip-btn[data-chip]"));
    var resetBtn = panel.querySelector('button[data-action="reset"]');
    var statusEl = panel.querySelector('[data-role="status"]');
    var emptyRow = tbody.querySelector("tr.empty-row");
    var itemLabel = panel.getAttribute("data-item-label") || "items";
    var paramPrimary = panel.getAttribute("data-param-primary") || "cat";
    var paramSlug = panel.getAttribute("data-param-slug") || "item";
    var pinnedSlug = "";

    rows.forEach(function (tr, idx) {
      tr.setAttribute("data-orig-idx", String(idx));
    });

    function sortRows() {
      if (!sortSel) return;
      var mode = sortSel.value || "default";
      var sorted = rows.slice().sort(function (a, b) {
        if (mode === "name-asc" || mode === "name-desc") {
          var na = norm(a.getAttribute("data-name") || a.cells[0].textContent);
          var nb = norm(b.getAttribute("data-name") || b.cells[0].textContent);
          var cmp = na < nb ? -1 : na > nb ? 1 : 0;
          return mode === "name-desc" ? -cmp : cmp;
        }
        if (mode === "group") {
          var ga = norm(a.getAttribute("data-primary"));
          var gb = norm(b.getAttribute("data-primary"));
          if (ga !== gb) return ga < gb ? -1 : 1;
        }
        return parseInt(a.getAttribute("data-orig-idx"), 10) - parseInt(b.getAttribute("data-orig-idx"), 10);
      });
      sorted.forEach(function (tr) {
        tbody.insertBefore(tr, emptyRow || null);
      });
    }

    function applyFilter() {
      sortRows();
      var q = norm(searchInput ? searchInput.value : "");
      var pVal = norm(select1 ? select1.value : "");
      var sVal = norm(select2 ? select2.value : "");
      var shown = 0;

      rows.forEach(function (tr) {
        var rPrimary = norm(tr.getAttribute("data-primary"));
        var rSecondary = norm(tr.getAttribute("data-secondary"));
        var rSlug = norm(tr.getAttribute("data-slug"));
        var ok = true;
        if (pinnedSlug && rSlug !== pinnedSlug) ok = false;
        if (ok && pVal && pVal !== "all" && rPrimary !== pVal) ok = false;
        if (ok && sVal && sVal !== "all" && rSecondary !== sVal) ok = false;
        if (ok && q && rowText(tr).indexOf(q) === -1) ok = false;
        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (statusEl) {
        statusEl.textContent =
          "Showing " + shown + " of " + rows.length + " " + itemLabel + (pinnedSlug ? " (exact match)" : "");
      }
      chips.forEach(function (btn) {
        var val = norm(btn.getAttribute("data-chip"));
        var active = (!pVal && val === "all") || (pVal && val === pVal);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
        btn.classList.toggle("is-active", active);
      });
    }

    chips.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var val = btn.getAttribute("data-chip") || "all";
        if (select1) select1.value = val;
        if (val === "all") pinnedSlug = "";
        applyFilter();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        applyFilter();
      });
    }
    if (select1) {
      select1.addEventListener("change", function () {
        applyFilter();
      });
    }
    if (select2) {
      select2.addEventListener("change", function () {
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
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (select1) select1.value = "all";
        if (select2) select2.value = "all";
        if (sortSel) sortSel.value = "default";
        applyFilter();
      });
    }

    // Read URL query params (?color=red, ?tag=self, ?cat=Demolition, etc.)
    try {
      var sp = new URLSearchParams(window.location.search);
      var qPrimary = sp.get(paramPrimary);
      var qSlug = sp.get(paramSlug);
      if (qPrimary && select1) {
        var matched = Array.prototype.some.call(select1.options, function (o) {
          return norm(o.value) === norm(qPrimary);
        });
        if (matched) select1.value = qPrimary;
      }
      if (qSlug) {
        var sNorm = norm(qSlug);
        var hasRow = rows.some(function (tr) {
          return norm(tr.getAttribute("data-slug")) === sNorm;
        });
        if (hasRow) pinnedSlug = sNorm;
      }
    } catch (_e) {}

    // Auto-unlock hidden row when jumping to an in-page #anchor
    window.addEventListener("hashchange", function () {
      var id = (window.location.hash || "").replace(/^#/, "");
      if (!id) return;
      var target = document.getElementById(id);
      if (target && target.hidden) {
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (select1) select1.value = "all";
        if (select2) select2.value = "all";
        applyFilter();
      }
    });

    applyFilter();
  }

  /* 2. Interactive 3-Slot Rule Builder (/lexicon-virus/tags/) */
  function initRuleBuilder() {
    var box = document.getElementById("rule-builder");
    if (!box) return;
    var rSel = document.getElementById("rb-red");
    var bSel = document.getElementById("rb-blue");
    var gSel = document.getElementById("rb-gold");
    var hSel = document.getElementById("rb-host");
    var outSentence = document.getElementById("rb-sentence");
    var outMeta = document.getElementById("rb-meta");
    if (!rSel || !bSel || !gSel || !hSel || !outSentence || !outMeta) return;

    function render() {
      var rOpt = rSel.options[rSel.selectedIndex];
      var bOpt = bSel.options[bSel.selectedIndex];
      var gOpt = gSel.options[gSel.selectedIndex];
      var host = hSel.value;
      var rPhrase = rOpt.getAttribute("data-phrase") || rOpt.textContent;
      var bPhrase = bOpt.getAttribute("data-phrase") || bOpt.textContent;
      var gPhrase = (gOpt.getAttribute("data-phrase") || gOpt.textContent).replace("{t}", bPhrase);
      outSentence.textContent = rPhrase + ", " + gPhrase + ".";

      var dur = host === "enemy" ? "1 turn (3 turns with Long affix)" : "3 turns (5 turns with Long affix)";
      var notes = [];
      if (bOpt.value === "self" && host === "enemy" && (gOpt.value === "dmg-15" || gOpt.value === "dmg-25" || gOpt.value === "blast-20")) {
        notes.push("Classic self-destruct rewrite: enemy turns its own damage inward.");
      } else if (rOpt.value === "when-hit" && host === "player") {
        notes.push("Counterattack rule: fully blocked Shield hits will not trigger When Hit.");
      } else if (rOpt.value === "on-inject") {
        notes.push("Immediate trigger: fires as soon as another tag is injected into the unit.");
      } else if (gOpt.value === "charge" && host === "enemy" && bOpt.value === "nearest-foe") {
        notes.push("Converts enemy attacks targeting you into +1 Compute next turn (max +2).");
      } else if (bOpt.value === "lines") {
        notes.push("Pierces full row and column (friend or foe): keep yourself off both axes.");
      } else {
        notes.push("Costs 1 Compute to inject at any distance into an unlocked matching slot.");
      }
      outMeta.textContent = "Injection durability on " + host + ": " + dur + ". " + notes.join(" ");
    }

    [rSel, bSel, gSel, hSel].forEach(function (el) {
      el.addEventListener("change", render);
    });
    render();
  }

  /* 3. Protocol & Mod Synergy Checker (/lexicon-virus/builds/) — enforces unique mod slots */
  function initSynergyChecker() {
    var box = document.getElementById("synergy-checker");
    if (!box) return;
    var protoSel = document.getElementById("sc-protocol");
    var infSel = document.getElementById("sc-infection");
    var modSels = [
      document.getElementById("sc-mod-1"),
      document.getElementById("sc-mod-2"),
      document.getElementById("sc-mod-3"),
    ].filter(Boolean);
    var outStats = document.getElementById("sc-stats");
    var outNotes = document.getElementById("sc-notes");
    var outWarn = document.getElementById("sc-warn");
    if (!protoSel || !infSel || !outStats || !outNotes || !outWarn) return;

    function render() {
      var pOpt = protoSel.options[protoSel.selectedIndex];
      var baseHp = parseInt(pOpt.getAttribute("data-hp") || "50", 10);
      var baseMoves = parseInt(pOpt.getAttribute("data-moves") || "2", 10);
      var baseCompute = parseInt(pOpt.getAttribute("data-compute") || "3", 10);
      var protoSlug = pOpt.value;
      var inf = parseInt(infSel.value || "0", 10);

      var hp = baseHp - (inf >= 2 ? 6 : 0);
      var moves = baseMoves;
      var compute = baseCompute;
      var resets = inf >= 4 ? 1 : 3;
      var restHeal = inf >= 1 ? 10 : 15;

      var picked = [];
      var dupes = [];
      var seen = {};
      modSels.forEach(function (sel) {
        var v = sel.value;
        if (!v || v === "none") return;
        if (seen[v]) {
          dupes.push(sel.options[sel.selectedIndex].textContent);
          return;
        }
        seen[v] = true;
        picked.push(v);
      });

      // Deduplicated stat contributions (Gale starts with Sprint Module Lv1 -> adding Sprint Module upgrades to Lv2 = 4 moves)
      if (seen["armor"]) hp += 10;
      if (seen["sprint-module"]) moves += 1;
      if (seen["backup-core"]) resets += 1;

      var synergyNotes = [];
      if (protoSlug === "demolition") {
        var demoBits = [];
        if (seen["shaped-charge"]) demoBits.push("Shaped Charge adds +10 enemy blast damage on top of High Explosive's 30-dmg blasts");
        if (seen["salvage"]) demoBits.push("Salvage drops fresh powder kegs on blast kills for room-wide chains");
        if (seen["blast-suit"]) demoBits.push("Blast Suit halves blast damage you take (mitigating High Explosive's 30 self-blast risk)");
        if (demoBits.length) synergyNotes.push("Demolition synergy: " + demoBits.join("; ") + ".");
      }
      if (protoSlug === "mirror") {
        var mirBits = [];
        if (seen["shock-shell"]) mirBits.push("Shock Shell cuts incoming chip damage by 2 per hit without blocking When Hit triggers");
        if (seen["self-repair"]) mirBits.push("Self-Repair heals +3 HP whenever your Thorn Shell rule triggers");
        if (seen["dual-core"]) mirBits.push("Dual Core fires your own rule effect twice per trigger");
        if (mirBits.length) synergyNotes.push("Mirror counter synergy: " + mirBits.join("; ") + ".");
      }
      if (protoSlug === "resonance") {
        var resBits = [];
        if (seen["chain-refund"]) resBits.push("Chain Refund restores 1 Compute when your own action starts a chain of 3+ triggers (once per turn)");
        if (seen["critical-mass"]) resBits.push("Critical Mass deals 10 AoE damage to all enemies on 5+ chains (1/turn)");
        if (seen["chain-bonus"]) resBits.push("Chain Bonus grants +3 extra bits per trigger in your longest chain on victory");
        if (resBits.length) synergyNotes.push("Resonance chain synergy: " + resBits.join("; ") + ".");
      }
      if (protoSlug === "gale" && seen["parasite-needle"]) {
        synergyNotes.push("Zero-Compute loop: Gale's free Quickdraw Extract pairs with Parasite Needle's free Inject every turn.");
      }
      if (inf >= 5 && (seen["black-market-pass"] || seen["bounty-hunter"] || seen["miner"])) {
        synergyNotes.push("Infection 5 economy counter active: offsets the +25% Shop cost and -25% bit income penalty.");
      }
      if (!synergyNotes.length) {
        synergyNotes.push(
          picked.length
            ? "Solid general utility loadout (" + picked.length + " unique mod" + (picked.length > 1 ? "s" : "") + " selected)."
            : "Select up to 3 unique mods to test stat changes and protocol synergies."
        );
      }

      outStats.textContent =
        "Starting HP: " + hp +
        " | Free Moves/Turn: " + moves +
        " | Base Compute: " + compute +
        " | Battle Resets: " + resets +
        " | Rest Stop Heal: " + restHeal + " HP";
      outNotes.textContent = synergyNotes.join(" ");

      var warnings = [];
      if (dupes.length) {
        warnings.push("Duplicate mod ignored (" + dupes.join(", ") + "): duplicate pickups upgrade an existing mod to Lv2 instead of double-stacking separate slots.");
      }
      if (protoSlug === "gale" && seen["sprint-module"]) {
        warnings.push("Note: Gale Protocol starts with Sprint Module Lv1 (3 moves); selecting it here models upgrading to Lv2 (4 moves/turn) without using an extra slot.");
      }
      if (hp <= 30) {
        warnings.push("Low HP warning (" + hp + " HP): avoid Overclock Core (-8 Max HP) and Memory Leak (-6 Max HP) unless you draft Armor first.");
      }
      outWarn.textContent = warnings.join(" ");
      outWarn.hidden = warnings.length === 0;
    }

    [protoSel, infSel].concat(modSels).forEach(function (el) {
      el.addEventListener("change", render);
    });
    render();
  }

  document.addEventListener("DOMContentLoaded", function () {
    Array.prototype.forEach.call(document.querySelectorAll("[data-table-id]"), initFilterTable);
    initRuleBuilder();
    initSynergyChecker();
  });
})();
