/* Survivor's Arsenal — Local In-Memory Mod Stack Checker & Database Filters (No storage, no network) */
(function () {
  "use strict";

  function initStackChecker(root) {
    var checks = root.querySelectorAll('input[type="checkbox"][data-stack-mod]');
    var output = root.querySelector("[data-stack-output]");
    if (!checks.length || !output) return;

    function update() {
      var sel = {};
      checks.forEach(function (cb) {
        sel[cb.getAttribute("data-stack-mod")] = cb.checked;
      });

      var hasModular = Boolean(sel.essentials || sel.decor || sel.still_alive);
      var conflictLegacyModular = Boolean(sel.legacy && hasModular);
      var conflictStructModular = Boolean(sel.structures && hasModular);

      output.textContent = "";
      output.classList.toggle("is-conflict", conflictLegacyModular || conflictStructModular);

      var heading = document.createElement("strong");
      var list = document.createElement("ul");

      function addLine(text) {
        var li = document.createElement("li");
        li.textContent = text;
        list.appendChild(li);
      }

      if (conflictLegacyModular) {
        heading.textContent = "Conflict detected: do not mix Legacy 1.1.7 with the modular 1.20.1 split.";
        addLine("Remove Survivor's Arsenal [Legacy] (modId: survivorsarsenal) when running sa_core (Lib), sa_combat (Essentials), sa_decor (Loot Crates & Decor), or sa_still_alive.");
        addLine("Recommended: uncheck Legacy and run Lib 1.0.1 + Essentials 1.0.0 + Decor 1.0.3 on Forge >= 47.4.10 (< 48) with GeckoLib >= 4.8.3 (< 5.0).");
        output.appendChild(heading);
        output.appendChild(list);
        return;
      }

      if (conflictStructModular) {
        heading.textContent = "Namespace mismatch warning: Community Structures v1.0.1 targets Legacy (survivorsarsenal:), not sa_decor:.";
        addLine("All 4 NBT templates inside Community Structures 1.0.1 (quarantine, house, umbrella, watchtower) reference survivorsarsenal:* blocks rather than sa_decor:* blocks.");
        addLine("To use Community Structures v1.0.1 safely, uncheck modular jars and pair it with Legacy 1.1.7 + Berezka API >= 1.2.9.1.");
        if (sel.decor || sel.still_alive) {
          addLine("For the modern 3-module split (sa_core + sa_combat + sa_decor), uncheck Community Structures and run Forge >= 47.4.10 (< 48) with GeckoLib >= 4.8.3 (< 5.0) and Curios API >= 5.14.1.");
        } else {
          addLine("For the modern modular split (sa_core + sa_combat), uncheck Community Structures and run Forge >= 47.0.0 with GeckoLib >= 4.8.3 and Curios API >= 5.14.1.");
        }
        output.appendChild(heading);
        output.appendChild(list);
        return;
      }

      if (!hasModular && !sel.legacy && !sel.structures) {
        heading.textContent = "Select at least one module above to generate your exact 1.20.1 Forge install list.";
        output.appendChild(heading);
        return;
      }

      if (sel.legacy || sel.structures) {
        var legJars = [];
        var legDeps = ["Forge 47.x", "Minecraft 1.20.1"];
        if (sel.legacy) {
          legJars.push("Survivor's Arsenal [Legacy] (modId: survivorsarsenal, v1.1.7_test_version)");
          legDeps.push("Curios API >= 5.14.1", "GeckoLib >= 4.4.4", "MrCrayfish Framework >= 0.8.0");
        }
        if (sel.structures) {
          legJars.push("Survivors Arsenal: Community Structures (modId: survivors_arsenal_community_structures, v1.0.1)");
          legDeps.push("Berezka API >= 1.2.9.1");
        }
        heading.textContent = sel.legacy
          ? "Legacy Stack (" + legJars.length + " Survivor's Arsenal JAR" + (legJars.length > 1 ? "s" : "") + ")"
          : "Community Structures Addon (Legacy Namespace Required)";
        addLine("Selected JARs: " + legJars.join(" + ") + ".");
        addLine("Mandatory loader & libraries: " + legDeps.join(", ") + ".");
        if (sel.structures && !sel.legacy) {
          addLine("Important: Community Structures 1.0.1 NBT templates use survivorsarsenal:* block IDs from Legacy 1.1.7 (not sa_decor:*). Pair with Legacy 1.1.7.");
        } else {
          addLine("Note: Legacy 1.1.7 includes 7 built-in structures (gas_station, mini_gas_station, house1-5) and is incompatible with sa_core / sa_combat / sa_decor / Still Alive.");
        }
        output.appendChild(heading);
        output.appendChild(list);
        return;
      }

      // Pure modular branch (sa_core + sa_combat / sa_decor / sa_still_alive)
      var needEssentials = Boolean(sel.essentials || sel.still_alive);
      var needDecor = Boolean(sel.decor || sel.still_alive);
      var jars = ["Survivor's Arsenal: Lib (modId: sa_core, v1.0.1)"];
      var deps = [needDecor ? "Forge >= 47.4.10 (< 48)" : "Forge >= 47.0.0", "Minecraft 1.20.1"];

      // Exact intersection of GeckoLib bounds across selected modules
      if (needDecor) {
        deps.push("GeckoLib >= 4.8.3 (< 5.0)");
      } else if (needEssentials) {
        deps.push("GeckoLib >= 4.8.3");
      }

      if (needEssentials) {
        jars.push("Survivor's Arsenal: Essentials (modId: sa_combat, v1.0.0)");
        deps.push("Curios API >= 5.14.1");
      }
      if (needDecor) {
        jars.push("Survivor's Arsenal: Loot Crates & Decor (modId: sa_decor, v1.0.3)");
      }
      if (sel.still_alive) {
        jars.push("Survivor's Arsenal: Still Alive (modId: sa_still_alive, JAR v0.1.73 / CF 0.2.5)");
      }

      var optMods = [];
      if (needDecor || sel.still_alive) optMods.push("JEI >= 15.20.0.112");
      if (needDecor) optMods.push("Lootr >= 0.7.28 (per-player crates)");
      if (needEssentials) optMods.push("Better Combat (54 weapon attribute profiles)");
      if (needEssentials || needDecor) optMods.push("TACZ >= 1.0.0 (Merchant trades & compat)");

      heading.textContent = "Valid Modular Stack (" + jars.length + " Survivor's Arsenal JARs)";
      addLine("Required Survivor's Arsenal files: " + jars.join(" + ") + ".");
      addLine("Mandatory loader & libraries: " + deps.join(", ") + ".");
      if (sel.still_alive && (!sel.essentials || !sel.decor)) {
        addLine("Auto-added: Still Alive strictly requires sa_core >= 1.0.1, sa_combat >= 1.0.0, and sa_decor >= 1.0.3.");
      }
      if (optMods.length) {
        addLine("Optional compatible mods for this selection: " + optMods.join(", ") + ".");
      }

      output.appendChild(heading);
      output.appendChild(list);
    }

    checks.forEach(function (cb) {
      cb.addEventListener("change", update);
    });
    update();
  }

  function initFilterTable(panel) {
    var tableId = panel.getAttribute("data-filter-table");
    var table = document.getElementById(tableId);
    if (!table || !table.tBodies.length) return;
    var tbody = table.tBodies[0];
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-item-row]"));
    var emptyRow = tbody.querySelector("tr[data-empty-row]");
    var searchEl = panel.querySelector("[data-filter-search]");
    var selectA = panel.querySelector("[data-filter-a]");
    var selectB = panel.querySelector("[data-filter-b]");
    var sortEl = panel.querySelector("[data-filter-sort]");
    var resetBtn = panel.querySelector("[data-filter-reset]");
    var statusEl = panel.querySelector("[data-filter-status]");
    var noun = panel.getAttribute("data-filter-noun") || "entries";

    function rowText(tr) {
      var cells = tr.querySelectorAll("td");
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || "").trim());
      }
      return parts.join(" ").toLowerCase();
    }

    function applySort() {
      if (!sortEl) return;
      var mode = sortEl.value;
      var sorted = rows.slice().sort(function (a, b) {
        if (mode === "heal-desc") {
          return parseFloat(b.getAttribute("data-num") || "0") - parseFloat(a.getAttribute("data-num") || "0");
        }
        if (mode === "time-asc") {
          return parseFloat(a.getAttribute("data-num2") || "999") - parseFloat(b.getAttribute("data-num2") || "999");
        }
        var na = (a.getAttribute("data-name") || "").toLowerCase();
        var nb = (b.getAttribute("data-name") || "").toLowerCase();
        return na < nb ? -1 : na > nb ? 1 : 0;
      });
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
      });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter() {
      applySort();
      var q = searchEl ? searchEl.value.trim().toLowerCase() : "";
      var fa = selectA ? selectA.value : "all";
      var fb = selectB ? selectB.value : "all";
      var shown = 0;

      rows.forEach(function (tr) {
        var ok = true;
        if (fa !== "all" && tr.getAttribute("data-fa") !== fa) ok = false;
        if (fb !== "all" && tr.getAttribute("data-fb") !== fb) ok = false;
        if (q && rowText(tr).indexOf(q) === -1) ok = false;
        tr.hidden = !ok;
        if (ok) shown++;
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + rows.length + " " + noun;
      }
    }

    function resetAll() {
      if (searchEl) searchEl.value = "";
      if (selectA) selectA.value = "all";
      if (selectB) selectB.value = "all";
      applyFilter();
    }

    var params = new URLSearchParams(window.location.search);
    var pKeyA = panel.getAttribute("data-param-a");
    var pKeyB = panel.getAttribute("data-param-b");
    if (pKeyA && selectA && params.get(pKeyA)) {
      var valA = params.get(pKeyA);
      for (var i = 0; i < selectA.options.length; i++) {
        if (selectA.options[i].value.toLowerCase() === valA.toLowerCase()) {
          selectA.value = selectA.options[i].value;
          break;
        }
      }
    }
    if (pKeyB && selectB && params.get(pKeyB)) {
      var valB = params.get(pKeyB);
      for (var j = 0; j < selectB.options.length; j++) {
        if (selectB.options[j].value.toLowerCase() === valB.toLowerCase()) {
          selectB.value = selectB.options[j].value;
          break;
        }
      }
    }

    if (searchEl) searchEl.addEventListener("input", applyFilter);
    if (selectA) selectA.addEventListener("change", applyFilter);
    if (selectB) selectB.addEventListener("change", applyFilter);
    if (sortEl) sortEl.addEventListener("change", applyFilter);
    if (resetBtn) resetBtn.addEventListener("click", resetAll);

    function unlockAnchor(hash) {
      if (!hash || hash.length < 2) return;
      var targetId;
      try {
        targetId = decodeURIComponent(hash.slice(1));
      } catch (e) {
        return;
      }
      var target = document.getElementById(targetId);
      if (!target || !table.contains(target)) return;
      if (target.hidden) resetAll();
      rows.forEach(function (r) {
        r.classList.remove("is-highlighted");
      });
      target.classList.add("is-highlighted");
      if (typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    window.addEventListener("hashchange", function () {
      unlockAnchor(window.location.hash);
    });
    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var href = a.getAttribute("href");
      if (href && href.length > 1) unlockAnchor(href);
    });

    applyFilter();
    if (window.location.hash) unlockAnchor(window.location.hash);
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-stack-checker]").forEach(initStackChecker);
    document.querySelectorAll("[data-filter-table]").forEach(initFilterTable);
  });
})();
