(function () {
  "use strict";

  /* PB Ranked 3v3 & 6v6 Team Builder — pure client-side, zero planner storage, URL-shareable. */
  var TYPES = [
    "Normal", "Fire", "Water", "Grass", "Electric", "Ice",
    "Fighting", "Poison", "Ground", "Flying", "Psychic", "Bug",
    "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy"
  ];

  var CHART = {
    Normal:   { Rock: 0.5, Ghost: 0, Steel: 0.5 },
    Fire:     { Fire: 0.5, Water: 0.5, Grass: 2, Ice: 2, Bug: 2, Rock: 0.5, Dragon: 0.5, Steel: 2 },
    Water:    { Fire: 2, Water: 0.5, Grass: 0.5, Ground: 2, Rock: 2, Dragon: 0.5 },
    Grass:    { Fire: 0.5, Water: 2, Grass: 0.5, Poison: 0.5, Ground: 2, Flying: 0.5, Bug: 0.5, Rock: 2, Dragon: 0.5, Steel: 0.5 },
    Electric: { Water: 2, Grass: 0.5, Electric: 0.5, Ground: 0, Flying: 2, Dragon: 0.5 },
    Ice:      { Fire: 0.5, Water: 0.5, Grass: 2, Ice: 0.5, Ground: 2, Flying: 2, Dragon: 2, Steel: 0.5 },
    Fighting: { Normal: 2, Ice: 2, Poison: 0.5, Flying: 0.5, Psychic: 0.5, Bug: 0.5, Rock: 2, Ghost: 0, Dark: 2, Steel: 2, Fairy: 0.5 },
    Poison:   { Grass: 2, Poison: 0.5, Ground: 0.5, Rock: 0.5, Ghost: 0.5, Steel: 0, Fairy: 2 },
    Ground:   { Fire: 2, Grass: 0.5, Electric: 2, Poison: 2, Flying: 0, Bug: 0.5, Rock: 2, Steel: 2 },
    Flying:   { Grass: 2, Electric: 0.5, Fighting: 2, Bug: 2, Rock: 0.5, Steel: 0.5 },
    Psychic:  { Fighting: 2, Poison: 2, Psychic: 0.5, Dark: 0, Steel: 0.5 },
    Bug:      { Fire: 0.5, Grass: 2, Fighting: 0.5, Poison: 0.5, Flying: 0.5, Psychic: 2, Ghost: 0.5, Dark: 2, Steel: 0.5, Fairy: 0.5 },
    Rock:     { Fire: 2, Ice: 2, Fighting: 0.5, Ground: 0.5, Flying: 2, Bug: 2, Steel: 0.5 },
    Ghost:    { Normal: 0, Psychic: 2, Ghost: 2, Dark: 0.5 },
    Dragon:   { Dragon: 2, Steel: 0.5, Fairy: 0 },
    Dark:     { Fighting: 0.5, Psychic: 2, Ghost: 2, Dark: 0.5, Fairy: 0.5 },
    Steel:    { Fire: 0.5, Water: 0.5, Electric: 0.5, Ice: 2, Rock: 2, Steel: 0.5, Fairy: 2 },
    Fairy:    { Fire: 0.5, Fighting: 2, Poison: 0.5, Dragon: 2, Dark: 2, Steel: 0.5 }
  };

  function defenseMultiplier(atkType, defTypes) {
    var row = CHART[atkType] || {};
    var mult = 1;
    for (var i = 0; i < defTypes.length; i++) {
      var v = row[defTypes[i]];
      if (v !== undefined) mult *= v;
    }
    return mult;
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function allowedGimmickKinds(f) {
    if (!f) return [];
    var kinds = [];
    if (f.mg) kinds.push("mega");
    if (f.gx) kinds.push("gmax");
    if (f.bd) kinds.push("bond");
    return kinds;
  }

  function isGimmickEligible(f) {
    return !!f && (f.mg || f.gx || f.bd || f.fg);
  }

  function initBuilder(root) {
    var dataEl = document.getElementById("pbg-tb-data");
    if (!dataEl) return;
    var DATA;
    try {
      DATA = JSON.parse(dataEl.textContent);
    } catch (e) {
      return;
    }

    var fighters = DATA.fighters || [];
    var byKey = {};
    fighters.forEach(function (f) { byKey[f.k] = f; });
    var presets = DATA.presets || {};
    var itemsCatalog = DATA.items || [];
    var buildLinks = DATA.build_links || {};

    var state = {
      format: "3v3",
      preset: "armarouge-zapdos-magearna",
      slots: [],
      gimmick: "",
      gimmickKind: "",
      invalidGimmick: "",
      items: {}
    };
    var hasInteracted = false;

    var formatBtns = Array.from(root.querySelectorAll("[data-tb-format]"));
    var presetBtns = Array.from(root.querySelectorAll("[data-tb-preset]"));
    var slotsWrap = root.querySelector("[data-tb-slots]");
    var pickerSearch = root.querySelector("[data-tb-search]");
    var pickerFilter = root.querySelector("[data-tb-filter]");
    var pickerList = root.querySelector("[data-tb-picker]");
    var validationEl = root.querySelector("[data-tb-validation]");
    var statsEl = root.querySelector("[data-tb-stats]");
    var coverageEl = root.querySelector("[data-tb-coverage]");
    var copyBtn = root.querySelector("[data-tb-copy]");
    var copyMsg = root.querySelector("[data-tb-copy-msg]");
    var clearBtn = root.querySelector("[data-tb-clear]");

    function maxSlots() { return state.format === "6v6" ? 6 : 3; }
    function maxItems() { return state.format === "6v6" ? 2 : 1; }

    function defaultKindFor(f) {
      var kinds = allowedGimmickKinds(f);
      if (kinds.length) return kinds[0];
      return f && f.fg ? "legend" : "";
    }

    function applyPreset(id, markInteracted) {
      var p = presets[id];
      if (!p) return false;
      state.preset = id;
      state.format = p.format || "3v3";
      state.slots = (p.team || []).filter(function (k) { return !!byKey[k]; }).slice(0, maxSlots());
      state.gimmick = p.gimmick && byKey[p.gimmick] ? p.gimmick : "";
      state.gimmickKind = state.gimmick ? (p.gimmick_kind || defaultKindFor(byKey[state.gimmick])) : "";
      state.invalidGimmick = "";
      state.items = {};
      if (p.items) {
        Object.keys(p.items).forEach(function (k) {
          if (state.slots.indexOf(k) !== -1) state.items[k] = p.items[k];
        });
      }
      if (markInteracted) hasInteracted = true;
      renderAll();
      return true;
    }

    function trimToFormat() {
      state.slots = state.slots.slice(0, maxSlots());
      if (state.gimmick && state.slots.indexOf(state.gimmick) === -1) {
        state.gimmick = "";
        state.gimmickKind = "";
      }
      Object.keys(state.items).forEach(function (k) {
        if (state.slots.indexOf(k) === -1) delete state.items[k];
      });
    }

    function loadFromUrl() {
      var params = new URLSearchParams(window.location.search);
      var presetId = params.get("preset");
      var hasTeamParam = params.has("team");
      var teamParam = params.get("team") || "";
      var fmtParam = params.get("format");
      var hasGimParam = params.has("gimmick");
      var gimParam = params.get("gimmick") || "";
      var itemsParam = params.get("items");

      if (presetId && presets[presetId]) {
        applyPreset(presetId, false);
      } else if (!hasTeamParam) {
        applyPreset("armarouge-zapdos-magearna", false);
      }

      if (fmtParam === "3v3" || fmtParam === "6v6") {
        if (state.format !== fmtParam) {
          state.format = fmtParam;
          state.preset = "";
          trimToFormat();
        }
      }

      if (hasTeamParam) {
        state.preset = "";
        var keys = teamParam
          ? teamParam.split(",").map(function (x) { return x.trim(); }).filter(function (k) { return !!byKey[k]; })
          : [];
        var uniq = [];
        keys.forEach(function (k) { if (uniq.indexOf(k) === -1) uniq.push(k); });
        if (uniq.length > 3 && !fmtParam) state.format = "6v6";
        state.slots = uniq.slice(0, maxSlots());
        state.gimmick = "";
        state.gimmickKind = "";
        state.invalidGimmick = "";
        state.items = {};
      }

      if (hasGimParam) {
        state.preset = "";
        state.invalidGimmick = "";
        if (!gimParam || gimParam === "none") {
          state.gimmick = "";
          state.gimmickKind = "";
        } else {
          var parts = gimParam.split(":");
          var gk = parts[0].trim();
          var gkind = (parts[1] || "").trim().toLowerCase();
          var gf = byKey[gk];
          if (!gf || state.slots.indexOf(gk) === -1) {
            state.gimmick = "";
            state.gimmickKind = "";
            state.invalidGimmick = gk;
          } else if (!isGimmickEligible(gf)) {
            state.gimmick = "";
            state.gimmickKind = "";
            state.invalidGimmick = gf.n;
          } else {
            var allowed = allowedGimmickKinds(gf);
            if (gkind && allowed.indexOf(gkind) === -1 && !(gkind === "legend" && gf.fg)) {
              state.gimmick = "";
              state.gimmickKind = "";
              state.invalidGimmick = gf.n + " (" + gkind + ")";
            } else {
              state.gimmick = gk;
              state.gimmickKind = gkind || defaultKindFor(gf);
            }
          }
        }
      }

      if (itemsParam) {
        state.preset = "";
        state.items = {};
        itemsParam.split(",").forEach(function (pair) {
          var idx = pair.indexOf(":");
          if (idx === -1) return;
          var k = pair.slice(0, idx).trim();
          var item = pair.slice(idx + 1).trim();
          if (state.slots.indexOf(k) !== -1 && itemsCatalog.indexOf(item) !== -1) {
            state.items[k] = item;
          }
        });
      }
    }

    function encodeGimmickParam() {
      if (!state.gimmick) return "none";
      return state.gimmickKind ? (state.gimmick + ":" + state.gimmickKind) : state.gimmick;
    }

    function buildUrlParams() {
      var params = new URLSearchParams();
      if (state.preset && presets[state.preset] && !state.invalidGimmick) {
        var p = presets[state.preset];
        var pGim = p.gimmick || "";
        var pKind = pGim ? (p.gimmick_kind || defaultKindFor(byKey[pGim])) : "";
        var sameTeam = p.format === state.format &&
          p.team.join(",") === state.slots.join(",") &&
          pGim === (state.gimmick || "") &&
          pKind === (state.gimmickKind || "") &&
          JSON.stringify(p.items || {}) === JSON.stringify(state.items || {});
        if (sameTeam) {
          params.set("preset", state.preset);
          return params.toString();
        }
      }
      params.set("format", state.format);
      params.set("team", state.slots.join(","));
      params.set("gimmick", encodeGimmickParam());
      var itemPairs = [];
      state.slots.forEach(function (k) {
        if (state.items[k]) itemPairs.push(k + ":" + state.items[k]);
      });
      if (itemPairs.length) params.set("items", itemPairs.join(","));
      return params.toString();
    }

    function syncUrl() {
      if (!hasInteracted) return;
      var qs = buildUrlParams();
      var next = window.location.pathname + (qs ? "?" + qs : "");
      try {
        history.replaceState(null, "", next);
      } catch (e) { /* ignore */ }
    }

    function validateTeam() {
      var errors = [];
      var notes = [];
      var cap = maxSlots();
      var itemCap = maxItems();

      if (state.invalidGimmick) {
        errors.push("Invalid gimmick parameter: " + state.invalidGimmick + " is not an eligible Mega, Gigantamax, Battle Bond or 600+ BST gimmick on this squad.");
      }

      if (state.slots.length < cap) {
        notes.push("Add " + (cap - state.slots.length) + " more fighter" + (cap - state.slots.length > 1 ? "s" : "") + " to complete your " + state.format + " squad.");
      }

      var forcedGimmicks = state.slots.filter(function (k) { return byKey[k] && byKey[k].fg; });
      if (forcedGimmicks.length > 1) {
        var names = forcedGimmicks.map(function (k) { return byKey[k].n; }).join(", ");
        errors.push("Gimmick conflict: " + names + " are all 600+ BST legendaries and each requires the single team Gimmick slot. Keep only one, or swap for a gimmick-free legendary like Zapdos (580 BST) or Regigigas.");
      }

      var activeGim = state.gimmick && state.slots.indexOf(state.gimmick) !== -1 ? byKey[state.gimmick] : null;
      if (activeGim && !isGimmickEligible(activeGim)) {
        errors.push("Invalid gimmick: " + activeGim.n + " has no Mega Evolution, Gigantamax, Battle Bond or 600+ BST legendary gimmick.");
      }
      if (activeGim && forcedGimmicks.length === 1 && forcedGimmicks[0] !== activeGim.k) {
        errors.push("Gimmick slot locked by " + byKey[forcedGimmicks[0]].n + " (600+ BST legendary): you cannot also assign Mega/G-Max/Battle Bond to " + activeGim.n + ".");
      }

      if (activeGim && state.gimmickKind === "mega" && state.items[activeGim.k]) {
        errors.push("Held item rule: " + activeGim.n + " is set to Mega Evolve and cannot hold " + state.items[activeGim.k] + ".");
      }

      var usedItems = [];
      var dupItems = [];
      state.slots.forEach(function (k) {
        var it = state.items[k];
        if (!it) return;
        if (usedItems.indexOf(it) !== -1 && dupItems.indexOf(it) === -1) dupItems.push(it);
        usedItems.push(it);
      });
      if (usedItems.length > itemCap) {
        errors.push("Held item cap exceeded: " + state.format + " allows at most " + itemCap + " held item" + (itemCap > 1 ? "s" : "") + " per team (currently " + usedItems.length + ").");
      }
      if (dupItems.length) {
        errors.push("Duplicate held item not allowed: " + dupItems.join(", ") + " can only appear once per team.");
      }

      return { errors: errors, notes: notes, forcedGimmicks: forcedGimmicks, usedItems: usedItems };
    }

    function renderSlots() {
      var cap = maxSlots();
      var forcedGimmicks = state.slots.filter(function (k) { return byKey[k] && byKey[k].fg; });
      var html = [];

      for (var i = 0; i < cap; i++) {
        var k = state.slots[i];
        if (!k || !byKey[k]) {
          html.push(
            '<div class="pbg-tb-slot is-empty">' +
              '<div class="pbg-tb-slot-num">Slot ' + (i + 1) + '</div>' +
              '<p>Select a fighter from the roster below to fill this ' + state.format + ' slot.</p>' +
            '</div>'
          );
          continue;
        }
        var f = byKey[k];
        var kinds = allowedGimmickKinds(f);
        var isGim = state.gimmick === k || f.fg;
        var isMegaActive = state.gimmick === k && state.gimmickKind === "mega";
        var lockedByOtherLegend = forcedGimmicks.length > 0 && forcedGimmicks.indexOf(k) === -1;
        var itemVal = state.items[k] || "";
        var itemOpts = '<option value="">No held item</option>' + itemsCatalog.map(function (it) {
          return '<option value="' + esc(it) + '"' + (it === itemVal ? ' selected' : '') + '>' + esc(it) + '</option>';
        }).join("");

        var gimTag = "";
        if (kinds.length > 1) {
          var curVal = state.gimmick === k ? state.gimmickKind : "";
          var gOpts = '<option value="">No Gimmick</option>';
          if (f.mg) gOpts += '<option value="mega"' + (curVal === "mega" ? ' selected' : '') + '>Mega Evolve (no item)</option>';
          if (f.gx) gOpts += '<option value="gmax"' + (curVal === "gmax" ? ' selected' : '') + '>Gigantamax (can hold item)</option>';
          if (f.bd) gOpts += '<option value="bond"' + (curVal === "bond" ? ' selected' : '') + '>Battle Bond</option>';
          gimTag = '<label class="pbg-tb-item-wrap"><span class="sr-only">Gimmick mode for ' + esc(f.n) + '</span>' +
            '<select data-tb-gimmick-select="' + esc(k) + '"' + (lockedByOtherLegend ? ' disabled' : '') + '>' + gOpts + '</select></label>';
        } else if (kinds.length === 1) {
          var singleKind = kinds[0];
          var gLabel = singleKind === "mega"
            ? (f.fg ? "Mega Evolve (600-BST slot)" : "Mega Evolve (no item)")
            : (singleKind === "gmax" ? "Gigantamax (can hold item)" : "Battle Bond");
          var checked = state.gimmick === k && state.gimmickKind === singleKind;
          gimTag = '<label class="pbg-tb-check"><input type="checkbox" data-tb-gimmick="' + esc(k) + '" data-tb-kind="' + singleKind + '"' +
            (checked ? ' checked' : '') + (lockedByOtherLegend ? ' disabled' : '') + '> ' + gLabel + '</label>';
          if (f.fg && !checked) {
            gimTag += '<span class="pbg-badge gimmick">600+ BST still uses Gimmick slot</span>';
          }
        } else if (f.fg) {
          gimTag = '<span class="pbg-badge gimmick">Uses Gimmick Slot (600+ BST)</span>';
        } else if (f.lg) {
          gimTag = '<span class="pbg-badge">Gimmick-Free Legend</span>';
        } else {
          gimTag = '<span class="pbg-badge">Slot-Free (' + f.bst + ' BST)</span>';
        }

        var modeStats = state.format === "6v6" ? f.m6 : f.m3;
        var wrStr = modeStats && modeStats.wr != null ? modeStats.wr.toFixed(1) + "% WR" : "—";
        var usgStr = modeStats ? modeStats.u.toFixed(1) + "% usage" : "No sample";
        var movesStr = modeStats && modeStats.mv && modeStats.mv.length ? modeStats.mv.join(", ") : "Check Tier List";
        var buildHref = buildLinks[k]
          ? '<a href="' + esc(buildLinks[k]) + '">Full Build Guide →</a>'
          : '';
        var tierHref = '/pokemon-battlegrounds/tier-list/?mode=' + (state.format === "6v6" ? "master_6v6" : "master_3v3") + '&q=' + encodeURIComponent(f.n) + '#all-fighters';

        html.push(
          '<div class="pbg-tb-slot' + (isGim ? ' has-gimmick' : '') + '">' +
            '<div class="pbg-tb-slot-top">' +
              '<img class="pbg-icon-lg" src="' + esc(f.ic) + '" width="38" height="38" alt="" loading="lazy">' +
              '<div>' +
                '<h3>' + esc(f.n) + '</h3>' +
                '<p class="pbg-tb-meta">' + esc(f.t.join(" / ")) + ' · ' + usgStr + ' · ' + wrStr + '</p>' +
              '</div>' +
              '<button type="button" class="pbg-tb-rm" data-tb-remove="' + esc(k) + '" aria-label="Remove ' + esc(f.n) + '">×</button>' +
            '</div>' +
            '<div class="pbg-tb-slot-controls">' +
              gimTag +
              '<label class="pbg-tb-item-wrap"><span class="sr-only">Held item for ' + esc(f.n) + '</span>' +
              '<select data-tb-item="' + esc(k) + '"' + (isMegaActive ? ' disabled title="Mega Evolution cannot hold an item"' : '') + '>' + itemOpts + '</select></label>' +
            '</div>' +
            '<p class="pbg-tb-moves"><strong>Top moves:</strong> ' + esc(movesStr) + '</p>' +
            '<div class="pbg-tb-slot-links">' +
              buildHref +
              '<a href="' + tierHref + '">Tier List Row →</a>' +
            '</div>' +
          '</div>'
        );
      }
      slotsWrap.innerHTML = html.join("");
    }

    function renderValidationAndStats() {
      var res = validateTeam();
      if (res.errors.length) {
        validationEl.className = "pbg-tb-banner is-error";
        validationEl.innerHTML = "<strong>Rule Check Failed (" + res.errors.length + "):</strong><ul>" +
          res.errors.map(function (e) { return "<li>" + esc(e) + "</li>"; }).join("") + "</ul>";
      } else if (res.notes.length) {
        validationEl.className = "pbg-tb-banner is-warn";
        validationEl.innerHTML = "<strong>Legal so far:</strong> " + esc(res.notes.join(" "));
      } else {
        var gimLabel = "Open (unused)";
        if (state.gimmick && byKey[state.gimmick]) {
          var kindTxt = state.gimmickKind === "mega" ? "Mega" : (state.gimmickKind === "gmax" ? "G-Max" : (state.gimmickKind === "bond" ? "Battle Bond" : "600+ BST"));
          gimLabel = byKey[state.gimmick].n + " (" + kindTxt + ")";
        } else if (res.forcedGimmicks[0]) {
          gimLabel = byKey[res.forcedGimmicks[0]].n + " (600+ BST slot)";
        }
        validationEl.className = "pbg-tb-banner is-ok";
        validationEl.innerHTML = "<strong>Legal " + state.format.toUpperCase() + " PB Ranked Team:</strong> " +
          state.slots.length + "/" + maxSlots() + " fighters · Held Items " + res.usedItems.length + "/" + maxItems() + " · Gimmick: " + esc(gimLabel) + ".";
      }

      var wrSum = 0, wrCount = 0, bstSum = 0;
      state.slots.forEach(function (k) {
        var f = byKey[k];
        if (!f) return;
        bstSum += f.bst || 0;
        var ms = state.format === "6v6" ? f.m6 : f.m3;
        if (ms && ms.wr != null) { wrSum += ms.wr; wrCount++; }
      });
      var avgWr = wrCount ? (wrSum / wrCount).toFixed(1) + "%" : "—";
      var avgBst = state.slots.length ? Math.round(bstSum / state.slots.length) : 0;
      statsEl.innerHTML =
        '<div><span>Format</span><strong>' + state.format.toUpperCase() + ' (' + state.slots.length + '/' + maxSlots() + ')</strong></div>' +
        '<div><span>Avg Master WR</span><strong>' + avgWr + '</strong></div>' +
        '<div><span>Avg Base Stat Total</span><strong>' + avgBst + '</strong></div>' +
        '<div><span>Held Items Used</span><strong>' + res.usedItems.length + ' / ' + maxItems() + '</strong></div>';

      var danger = [];
      var cells = TYPES.map(function (atk) {
        var weak = 0, resist = 0;
        state.slots.forEach(function (k) {
          var f = byKey[k];
          if (!f) return;
          var m = defenseMultiplier(atk, f.t);
          if (m > 1) weak++;
          else if (m < 1) resist++;
        });
        var cls = "pbg-cov-cell";
        if (weak >= 2 && resist === 0) {
          cls += " is-danger";
          danger.push(atk);
        } else if (resist >= 2 && weak === 0) {
          cls += " is-strong";
        }
        return '<div class="' + cls + '"><span class="cov-type">' + atk + '</span><span class="cov-nums">−' + weak + ' / +' + resist + '</span></div>';
      });
      var dangerNote = danger.length
        ? '<p class="pbg-cov-alert"><strong>Watch shared weaknesses:</strong> ' + esc(danger.join(", ")) + ' hit 2+ slots super-effectively with 0 resists. Check <a href="/pokemon-battlegrounds/tier-list/?mode=' + (state.format === "6v6" ? "master_6v6" : "master_3v3") + '&sort=winrate#all-fighters">high-WR counters in the Tier List →</a></p>'
        : '<p class="pbg-cov-ok"><strong>Balanced defensive profile:</strong> no unresisted 2+ shared type weaknesses across your current slots.</p>';
      coverageEl.innerHTML = dangerNote + '<div class="pbg-cov-grid">' + cells.join("") + '</div>';
    }

    function renderPicker() {
      var q = pickerSearch ? pickerSearch.value.trim().toLowerCase() : "";
      var flt = pickerFilter ? pickerFilter.value : "ou";
      var list = fighters.filter(function (f) {
        var ms = state.format === "6v6" ? f.m6 : f.m3;
        if (flt === "ou" && (!ms || ms.tr !== "OU")) return false;
        if (flt === "mega" && !f.mg) return false;
        if (flt === "free-legend" && !(f.lg && !f.fg)) return false;
        if (flt === "gmax" && !f.gx) return false;
        if (q) {
          var hay = (f.n + " " + f.t.join(" ") + " " + ((ms && ms.mv) ? ms.mv.join(" ") : "")).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
      list.sort(function (a, b) {
        var ma = state.format === "6v6" ? a.m6 : a.m3;
        var mb = state.format === "6v6" ? b.m6 : b.m3;
        return ((mb && mb.u) || -1) - ((ma && ma.u) || -1);
      });
      var cap = list.slice(0, 48);
      if (!cap.length) {
        pickerList.innerHTML = '<p class="pbg-tb-empty">No fighters match your filter. Switch to All 319 Fighters or clear your search.</p>';
        return;
      }
      pickerList.innerHTML = cap.map(function (f) {
        var ms = state.format === "6v6" ? f.m6 : f.m3;
        var onTeam = state.slots.indexOf(f.k) !== -1;
        var full = state.slots.length >= maxSlots();
        var tag = f.fg ? "600+ Gim" : (f.lg ? "Free Leg" : (f.mg ? "Mega" : f.t[0]));
        var wr = ms && ms.wr != null ? ms.wr.toFixed(1) + "%" : "—";
        var u = ms ? ms.u.toFixed(1) + "%" : "0%";
        return (
          '<button type="button" class="pbg-tb-pick' + (onTeam ? ' is-picked' : '') + '" data-tb-add="' + esc(f.k) + '"' + (onTeam || full ? ' disabled' : '') + '>' +
            '<img class="pbg-icon" src="' + esc(f.ic) + '" width="30" height="30" alt="" loading="lazy">' +
            '<span><strong>' + esc(f.n) + '</strong><small>' + u + ' · ' + wr + ' · ' + esc(tag) + '</small></span>' +
          '</button>'
        );
      }).join("");
    }

    function syncControls() {
      formatBtns.forEach(function (b) {
        var on = b.getAttribute("data-tb-format") === state.format;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });
      presetBtns.forEach(function (b) {
        var on = b.getAttribute("data-tb-preset") === state.preset;
        b.classList.toggle("is-active", on);
      });
    }

    function renderAll() {
      syncControls();
      renderSlots();
      renderValidationAndStats();
      renderPicker();
      syncUrl();
    }

    formatBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        var next = b.getAttribute("data-tb-format");
        if (next === state.format) return;
        state.format = next;
        state.preset = "";
        state.invalidGimmick = "";
        trimToFormat();
        hasInteracted = true;
        renderAll();
      });
    });

    presetBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        applyPreset(b.getAttribute("data-tb-preset"), true);
      });
    });

    slotsWrap.addEventListener("click", function (ev) {
      var rm = ev.target.closest("[data-tb-remove]");
      if (!rm) return;
      var k = rm.getAttribute("data-tb-remove");
      state.slots = state.slots.filter(function (x) { return x !== k; });
      if (state.gimmick === k) {
        state.gimmick = "";
        state.gimmickKind = "";
      }
      delete state.items[k];
      state.preset = "";
      state.invalidGimmick = "";
      hasInteracted = true;
      renderAll();
    });

    slotsWrap.addEventListener("change", function (ev) {
      var gimSel = ev.target.closest("[data-tb-gimmick-select]");
      if (gimSel) {
        var ks = gimSel.getAttribute("data-tb-gimmick-select");
        var kindVal = gimSel.value;
        if (kindVal) {
          state.gimmick = ks;
          state.gimmickKind = kindVal;
          if (kindVal === "mega") delete state.items[ks];
        } else if (state.gimmick === ks) {
          state.gimmick = "";
          state.gimmickKind = "";
        }
        state.preset = "";
        state.invalidGimmick = "";
        hasInteracted = true;
        renderAll();
        return;
      }
      var gim = ev.target.closest("[data-tb-gimmick]");
      if (gim) {
        var k = gim.getAttribute("data-tb-gimmick");
        var kind = gim.getAttribute("data-tb-kind") || "mega";
        if (gim.checked) {
          state.gimmick = k;
          state.gimmickKind = kind;
          if (kind === "mega") delete state.items[k];
        } else {
          state.gimmick = "";
          state.gimmickKind = "";
        }
        state.preset = "";
        state.invalidGimmick = "";
        hasInteracted = true;
        renderAll();
        return;
      }
      var sel = ev.target.closest("[data-tb-item]");
      if (sel) {
        var key = sel.getAttribute("data-tb-item");
        if (sel.value) state.items[key] = sel.value;
        else delete state.items[key];
        state.preset = "";
        hasInteracted = true;
        renderAll();
      }
    });

    pickerList.addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-tb-add]");
      if (!btn || btn.disabled) return;
      var k = btn.getAttribute("data-tb-add");
      if (state.slots.length >= maxSlots() || state.slots.indexOf(k) !== -1) return;
      state.slots.push(k);
      if (byKey[k] && byKey[k].fg && !state.gimmick) {
        state.gimmick = k;
        state.gimmickKind = defaultKindFor(byKey[k]);
      }
      state.preset = "";
      state.invalidGimmick = "";
      hasInteracted = true;
      renderAll();
    });

    if (pickerSearch) pickerSearch.addEventListener("input", renderPicker);
    if (pickerFilter) pickerFilter.addEventListener("change", renderPicker);
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        state.slots = [];
        state.gimmick = "";
        state.gimmickKind = "";
        state.invalidGimmick = "";
        state.items = {};
        state.preset = "";
        hasInteracted = true;
        renderAll();
      });
    }
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var qs = buildUrlParams();
        var url = window.location.origin + window.location.pathname + (qs ? "?" + qs : "");
        var ok = function () {
          if (copyMsg) {
            copyMsg.textContent = "Share link copied!";
            setTimeout(function () { copyMsg.textContent = ""; }, 2600);
          }
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(ok, function () { window.prompt("Copy team link:", url); });
        } else {
          window.prompt("Copy team link:", url);
        }
      });
    }

    loadFromUrl();
    renderAll();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-pbg-team-builder]").forEach(initBuilder);
  });
})();
