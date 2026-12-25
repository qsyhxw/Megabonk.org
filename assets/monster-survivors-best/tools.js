(function () {
  "use strict";

  function norm(v) {
    return String(v || "").toLowerCase().trim();
  }

  function setValidSelectOption(selectEl, rawVal) {
    if (!selectEl || !rawVal) return false;
    var target = norm(rawVal);
    for (var i = 0; i < selectEl.options.length; i++) {
      if (norm(selectEl.options[i].value) === target) {
        selectEl.value = selectEl.options[i].value;
        return true;
      }
    }
    return false;
  }

  function initFilterTables() {
    var sections = document.querySelectorAll("[data-filter-root]");
    sections.forEach(function (root) {
      var table = root.querySelector("table[data-filter-table]");
      if (!table) return;
      var tbody = table.querySelector("tbody");
      var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
      var emptyRow = tbody.querySelector("tr.empty-row");
      var searchInput = root.querySelector("[data-filter='search']");
      var tierSelect = root.querySelector("[data-filter='tier']");
      var roleSelect = root.querySelector("[data-filter='role']");
      var sortSelect = root.querySelector("[data-filter='sort']");
      var resetBtn = root.querySelector("[data-filter='reset']");
      var chips = Array.prototype.slice.call(root.querySelectorAll("[data-chip-filter]"));
      var statusEl = root.querySelector("[data-role='status']");
      var entityNoun = root.getAttribute("data-noun") || "items";
      var activeSlug = "";

      function rowSearchText(tr) {
        var cells = tr.querySelectorAll("td");
        var parts = [];
        for (var i = 0; i < cells.length; i++) {
          parts.push(cells[i].textContent || "");
        }
        return norm(parts.join(" ") + " " + (tr.getAttribute("data-slug") || ""));
      }

      function applySort() {
        if (!sortSelect) return;
        var mode = sortSelect.value || "rank";
        rows.sort(function (a, b) {
          if (mode === "name") {
            return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
          }
          if (mode === "tier") {
            var ta = Number(a.getAttribute("data-tier-order") || "99");
            var tb = Number(b.getAttribute("data-tier-order") || "99");
            if (ta !== tb) return ta - tb;
          }
          return Number(a.getAttribute("data-rank") || "999") - Number(b.getAttribute("data-rank") || "999");
        });
        rows.forEach(function (r) {
          tbody.appendChild(r);
        });
        if (emptyRow) tbody.appendChild(emptyRow);
      }

      function applyFilter() {
        applySort();
        var q = searchInput ? norm(searchInput.value) : "";
        var tier = tierSelect ? norm(tierSelect.value) : "all";
        var role = roleSelect ? norm(roleSelect.value) : "all";
        var shown = 0;

        rows.forEach(function (tr) {
          var ok = true;
          if (activeSlug && tr.getAttribute("data-slug") !== activeSlug) ok = false;
          if (ok && tier !== "all" && norm(tr.getAttribute("data-tier")) !== tier) ok = false;
          if (ok && role !== "all" && norm(tr.getAttribute("data-role-key")) !== role) ok = false;
          if (ok && q && rowSearchText(tr).indexOf(q) === -1) ok = false;
          tr.classList.toggle("is-hidden", !ok);
          if (ok) shown++;
        });

        if (emptyRow) emptyRow.classList.toggle("is-hidden", shown > 0);
        if (statusEl) {
          statusEl.textContent = "Showing " + shown + " of " + rows.length + " " + entityNoun;
        }
      }

      function resetAll() {
        activeSlug = "";
        if (searchInput) searchInput.value = "";
        if (tierSelect) tierSelect.value = "all";
        if (roleSelect) roleSelect.value = "all";
        if (sortSelect) sortSelect.value = "rank";
        chips.forEach(function (btn) {
          btn.setAttribute("aria-pressed", btn.getAttribute("data-chip-filter") === "all" ? "true" : "false");
        });
        applyFilter();
      }

      function focusTargetById(id) {
        if (!id) return;
        var target = document.getElementById(id);
        if (!target || target.tagName !== "TR" || !root.contains(target)) return;
        if (target.classList.contains("is-hidden")) {
          resetAll();
        }
        rows.forEach(function (r) { r.classList.remove("row-highlight"); });
        target.classList.add("row-highlight");
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }

      if (searchInput) {
        searchInput.addEventListener("input", function () {
          activeSlug = "";
          applyFilter();
        });
      }
      if (tierSelect) {
        tierSelect.addEventListener("change", function () {
          chips.forEach(function (btn) {
            btn.setAttribute("aria-pressed", norm(btn.getAttribute("data-chip-filter")) === norm(tierSelect.value) ? "true" : "false");
          });
          applyFilter();
        });
      }
      if (roleSelect) roleSelect.addEventListener("change", applyFilter);
      if (sortSelect) sortSelect.addEventListener("change", applyFilter);
      if (resetBtn) resetBtn.addEventListener("click", resetAll);

      chips.forEach(function (btn) {
        btn.addEventListener("click", function () {
          var val = btn.getAttribute("data-chip-filter") || "all";
          activeSlug = "";
          if (tierSelect) setValidSelectOption(tierSelect, val);
          chips.forEach(function (other) {
            other.setAttribute("aria-pressed", other === btn ? "true" : "false");
          });
          applyFilter();
        });
      });

      // Read URL query params safely by iterating select.options (08 F4 v3.106)
      var params = new URLSearchParams(window.location.search);
      var qTier = norm(params.get("tier"));
      var qRole = norm(params.get("role"));
      var qEntity = norm(
        params.get("weapon") ||
        params.get("hero") ||
        params.get("set") ||
        params.get("pet") ||
        params.get("combo") ||
        params.get("entity")
      );
      if (qTier && tierSelect && setValidSelectOption(tierSelect, qTier)) {
        chips.forEach(function (btn) {
          btn.setAttribute("aria-pressed", norm(btn.getAttribute("data-chip-filter")) === qTier ? "true" : "false");
        });
      }
      if (qRole && roleSelect) {
        setValidSelectOption(roleSelect, qRole);
      }
      if (qEntity) {
        var matched = rows.some(function (r) { return r.getAttribute("data-slug") === qEntity; });
        if (matched) activeSlug = qEntity;
      }

      // Listen to tier-chip anchor clicks and hashchange to unlock hidden rows
      document.addEventListener("click", function (ev) {
        var a = ev.target && ev.target.closest ? ev.target.closest("a[href^='#']") : null;
        if (!a) return;
        var hashId = (a.getAttribute("href") || "").slice(1);
        var el = document.getElementById(hashId);
        if (el && el.tagName === "TR" && root.contains(el)) {
          focusTargetById(hashId);
        }
      });
      window.addEventListener("hashchange", function () {
        focusTargetById((window.location.hash || "").slice(1));
      });

      applyFilter();
      if (window.location.hash) {
        focusTargetById(window.location.hash.slice(1));
      }
    });
  }

  function initLoadoutChecker() {
    var panel = document.querySelector("[data-loadout-checker]");
    if (!panel) return;
    var dataEl = document.getElementById("loadout-checker-data");
    if (!dataEl) return;
    var db;
    try {
      db = JSON.parse(dataEl.textContent);
    } catch (_e) {
      return;
    }

    var heroSel = panel.querySelector("#lc-hero");
    var w1Sel = panel.querySelector("#lc-w1");
    var w2Sel = panel.querySelector("#lc-w2");
    var w3Sel = panel.querySelector("#lc-w3");
    var w4Sel = panel.querySelector("#lc-w4");
    var gearSel = panel.querySelector("#lc-gear");
    var petSel = panel.querySelector("#lc-pet");
    var presetBtns = panel.querySelectorAll("[data-preset]");
    var resetBtn = panel.querySelector("#lc-reset");

    var mClear = panel.querySelector("#lc-m-clear");
    var mBoss = panel.querySelector("#lc-m-boss");
    var mSustain = panel.querySelector("#lc-m-sustain");
    var mGrade = panel.querySelector("#lc-m-grade");
    var notesList = panel.querySelector("#lc-notes");

    var weaponBySlug = {};
    (db.weapons || []).forEach(function (w) { weaponBySlug[w.slug] = w; });
    var heroBySlug = {};
    (db.heroes || []).forEach(function (h) { heroBySlug[h.slug] = h; });
    var gearBySlug = {};
    (db.gear || []).forEach(function (g) { gearBySlug[g.slug] = g; });
    var petBySlug = {};
    (db.pets || []).forEach(function (p) { petBySlug[p.slug] = p; });

    function evaluate() {
      var hero = heroBySlug[heroSel.value] || db.heroes[0];
      var rawSlugs = [w1Sel.value, w2Sel.value, w3Sel.value, w4Sel.value];
      var counts = {};
      var uniqueWeapons = [];
      rawSlugs.forEach(function (s) {
        if (!weaponBySlug[s]) return;
        counts[s] = (counts[s] || 0) + 1;
        if (counts[s] === 1) uniqueWeapons.push(weaponBySlug[s]);
      });
      var duplicateLabels = [];
      Object.keys(counts).forEach(function (s) {
        if (counts[s] > 1) {
          duplicateLabels.push(weaponBySlug[s].name.split(" (")[0] + " x" + counts[s]);
        }
      });
      var gear = gearBySlug[gearSel.value] || db.gear[0];
      var pet = petBySlug[petSel.value] || db.pets[0];

      var clearScore = 0;
      var bossScore = 0;
      var sustainScore = 0;
      uniqueWeapons.forEach(function (w) {
        clearScore += Number(w.clear_score || 0);
        bossScore += Number(w.boss_score || 0);
        sustainScore += Number(w.sustain_score || 0);
      });
      sustainScore += Number(hero.sustain_bonus || 0) + Number(gear.sustain_bonus || 0);
      bossScore += Number(hero.boss_bonus || 0) + Number(gear.boss_bonus || 0);
      clearScore += Number(hero.clear_bonus || 0);

      var notes = [];
      var hasDuplicates = duplicateLabels.length > 0;
      if (hasDuplicates) {
        notes.push("Duplicate weapon selected (" + duplicateLabels.join(", ") + "): duplicate slots are not double-counted. Mix distinct weapon roles to cover Crowd Clear, Boss Burst, and Sustain.");
      }
      var hasPlasma = uniqueWeapons.some(function (w) { return w.slug === "plasma-beam"; });
      if (hasPlasma && hero.slug !== "echo") {
        notes.push("Plasma Beam is Echo's exclusive weapon — switch Hero to Echo or swap Slot 1 to Chain Lightning or Wand.");
      }
      if (clearScore < 8) {
        notes.push("Low crowd clear: add Plasma Beam (Echo), Chain Lightning, or Wand so late waves do not swarm you.");
      }
      if (bossScore < 8) {
        notes.push("Low boss DPS: slot Sword, Shotgun, or Sniper to break high-HP boss stages.");
      }
      if (sustainScore < 4) {
        notes.push("Thin sustain: add Bat Gun (Life Steal), Guardian (deflection), swap to Balancio/Rootsy, or mix Cursed Helmet for Dodge.");
      }
      if (pet.slug === "prospero") {
        notes.push("Pet effect (economy only): Prospero activates 50% in-run shop discounts at Legendary, accelerating weapon merges.");
      } else if (pet.slug === "shimmerling") {
        notes.push("Pet effect (economy only): Shimmerling doubles coin drops at Legendary; switch to Prospero when pushing hard stage walls.");
      } else {
        notes.push("Pet effect (utility note): Combat pets fall off in late chapters; switch to Prospero for stage progression when unlocked.");
      }
      notes.push("Gear rule: 4 matching pieces activate the set bonus, leaving 2 flex slots (e.g. Strike Gloves + Cursed Helmet).");

      var total = clearScore + bossScore + sustainScore;
      var grade = "B-Tier Niche";
      if (hasDuplicates) {
        grade = "Duplicate Slot";
      } else if (hasPlasma && hero.slug !== "echo") {
        grade = "Check Hero";
      } else if (clearScore >= 10 && bossScore >= 10 && sustainScore >= 5 && total >= 28) {
        grade = "S-Tier Meta";
      } else if (clearScore >= 8 && bossScore >= 8 && total >= 22) {
        grade = "A-Tier Solid";
      }

      mClear.textContent = clearScore + " pts";
      mBoss.textContent = bossScore + " pts";
      mSustain.textContent = sustainScore + " pts";
      mGrade.textContent = grade;

      notesList.textContent = "";
      notes.forEach(function (line) {
        var li = document.createElement("li");
        li.textContent = line;
        notesList.appendChild(li);
      });
    }

    function applyPreset(preset) {
      if (!preset) return;
      setValidSelectOption(heroSel, preset.hero);
      setValidSelectOption(w1Sel, preset.weapons[0]);
      setValidSelectOption(w2Sel, preset.weapons[1]);
      setValidSelectOption(w3Sel, preset.weapons[2]);
      setValidSelectOption(w4Sel, preset.weapons[3]);
      setValidSelectOption(gearSel, preset.gear);
      setValidSelectOption(petSel, preset.pet);
      evaluate();
    }

    [heroSel, w1Sel, w2Sel, w3Sel, w4Sel, gearSel, petSel].forEach(function (el) {
      if (el) el.addEventListener("change", evaluate);
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var key = btn.getAttribute("data-preset");
        var preset = (db.presets || []).filter(function (p) { return p.id === key; })[0];
        applyPreset(preset);
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyPreset(db.presets[0]);
      });
    }

    // Optional URL preset (?preset=balancio-f2p)
    var params = new URLSearchParams(window.location.search);
    var qPreset = norm(params.get("preset"));
    if (qPreset) {
      var found = (db.presets || []).filter(function (p) { return norm(p.id) === qPreset; })[0];
      if (found) applyPreset(found);
      else evaluate();
    } else {
      evaluate();
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initFilterTables();
    initLoadoutChecker();
  });
})();
