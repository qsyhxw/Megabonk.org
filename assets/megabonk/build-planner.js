/* Megabonk Build Planner & Loadout Builder — pure client-side app (v1.0.69)
 * No external network requests, no localStorage, clean Canvas PNG export & URL hash sharing.
 */
(function () {
  "use strict";

  var DATA_URL = "/data/megabonk-builder-data.json";
  var MAX_ITEMS = 16;
  var MIN_TOME_LV = 1;
  var MAX_TOME_LV = 20;

  var app = {
    data: null,
    byId: { characters: {}, weapons: {}, tomes: {}, items: {} },
    state: {
      characterId: "dicehead",
      weaponCap: 4,
      tomeCap: 4,
      weapons: [], // extra weapons after locked starter (length <= weaponCap - 1)
      tomes: [],   // [{ id, lv }] (length <= tomeCap)
      items: [],   // [{ id, qty }] (length <= MAX_ITEMS)
      title: "Dicehead v1.0.69 Build"
    },
    ui: {
      pickerTab: "weapons",
      search: "",
      rarity: "all",
      sort: "usage",
      charSearch: ""
    }
  };

  var els = {};

  function $(id) {
    return document.getElementById(id);
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[ch];
    });
  }

  function setStatus(msg, isWarn) {
    if (!els.status) return;
    els.status.textContent = msg;
    els.status.classList.toggle("is-warn", !!isWarn);
  }

  function currentCharacter() {
    return app.byId.characters[app.state.characterId] || app.data.characters[0];
  }

  function allEquippedWeapons() {
    var ch = currentCharacter();
    var out = [ch.startingWeaponId];
    for (var i = 0; i < app.state.weapons.length; i++) {
      var wid = app.state.weapons[i];
      if (wid && out.indexOf(wid) === -1 && out.length < app.state.weaponCap) {
        out.push(wid);
      }
    }
    return out;
  }

  function trimToCaps() {
    var ch = currentCharacter();
    var starter = ch.startingWeaponId;
    var dedupW = [];
    for (var i = 0; i < app.state.weapons.length; i++) {
      var wid = app.state.weapons[i];
      if (wid && wid !== starter && app.byId.weapons[wid] && dedupW.indexOf(wid) === -1) {
        dedupW.push(wid);
      }
    }
    app.state.weapons = dedupW.slice(0, Math.max(0, app.state.weaponCap - 1));

    var dedupT = [];
    var seenT = {};
    for (var j = 0; j < app.state.tomes.length; j++) {
      var entry = app.state.tomes[j];
      if (entry && app.byId.tomes[entry.id] && !seenT[entry.id]) {
        seenT[entry.id] = true;
        var lv = Math.max(MIN_TOME_LV, Math.min(MAX_TOME_LV, parseInt(entry.lv, 10) || 1));
        dedupT.push({ id: entry.id, lv: lv });
      }
    }
    app.state.tomes = dedupT.slice(0, app.state.tomeCap);

    var dedupI = [];
    var seenI = {};
    for (var k = 0; k < app.state.items.length; k++) {
      var it = app.state.items[k];
      if (it && app.byId.items[it.id] && !seenI[it.id]) {
        seenI[it.id] = true;
        var qty = Math.max(1, Math.min(99, parseInt(it.qty, 10) || 1));
        dedupI.push({ id: it.id, qty: qty });
      }
    }
    app.state.items = dedupI.slice(0, MAX_ITEMS);
  }

  function computeTomeTotal(tome, lv) {
    var eff = tome.effect || "";
    if (/random stat/i.test(eff)) {
      return lv + " random stat roll" + (lv > 1 ? "s" : "");
    }
    var m = eff.match(/^\+([0-9]+(?:\.[0-9]+)?)(%|×|x)?\s+(.+)$/);
    if (!m) return eff + " (Lv " + lv + ")";
    var base = parseFloat(m[1]);
    var unit = m[2] || "";
    var label = m[3];
    var total = base * lv;
    var formatted = Number.isInteger(total) ? String(total) : total.toFixed(2).replace(/\.?0+$/, "");
    if (unit === "×" || unit === "x") {
      return "+" + formatted + "× " + label;
    }
    if (unit === "%") {
      return "+" + formatted + "% " + label;
    }
    if (label === "Projectile" && total !== 1) {
      return "+" + formatted + " Projectiles";
    }
    return "+" + formatted + " " + label;
  }

  function loadCharacter(charId, loadPreset) {
    if (!app.byId.characters[charId]) return;
    app.state.characterId = charId;
    var ch = currentCharacter();
    app.state.title = ch.name + " " + app.data.patchVersion + " Build";
    if (els.titleInput) els.titleInput.value = app.state.title;
    if (loadPreset) {
      applyRankedPreset(true);
    } else {
      trimToCaps();
      setStatus("Switched to " + ch.name + " (Slot 1 locked to starter weapon " + app.byId.weapons[ch.startingWeaponId].name + ").", false);
      renderAll();
    }
  }

  function applyRankedPreset(silentIntro) {
    var ch = currentCharacter();
    var preset = ch.rankedPreset;
    if (!preset) {
      setStatus("No ranked preset found for " + ch.name + ".", true);
      return;
    }
    var starter = ch.startingWeaponId;
    var extraW = [];
    for (var i = 0; i < preset.weapons.length; i++) {
      var wid = preset.weapons[i];
      if (wid !== starter && app.byId.weapons[wid] && extraW.indexOf(wid) === -1) {
        extraW.push(wid);
      }
    }
    // Expand cap only if needed? No — respect user's selected slot cap, or inform them if preset had more.
    var trimmedW = extraW.length > Math.max(0, app.state.weaponCap - 1);
    app.state.weapons = extraW.slice(0, Math.max(0, app.state.weaponCap - 1));

    var presetTomes = [];
    for (var j = 0; j < preset.tomes.length; j++) {
      var tid = preset.tomes[j];
      if (app.byId.tomes[tid]) presetTomes.push({ id: tid, lv: 5 });
    }
    var trimmedT = presetTomes.length > app.state.tomeCap;
    app.state.tomes = presetTomes.slice(0, app.state.tomeCap);

    var presetItems = [];
    var srcItems = preset.items || [];
    for (var k = 0; k < srcItems.length && presetItems.length < 8; k++) {
      var iid = srcItems[k];
      if (app.byId.items[iid]) presetItems.push({ id: iid, qty: 1 });
    }
    app.state.items = presetItems;
    trimToCaps();

    var note = "Loaded " + ch.name + " Top 30 ranked preset (" + preset.runs + "/" + preset.sampleSize + " runs on leaderboard v" + app.data.leaderboardVersion + ")";
    if (trimmedW || trimmedT) {
      note += " — trimmed to your " + app.state.weaponCap + "W / " + app.state.tomeCap + "T slot cap.";
    } else {
      note += ".";
    }
    setStatus(silentIntro ? note : note, trimmedW || trimmedT);
    renderAll();
  }

  function clearExtraSlots() {
    var ch = currentCharacter();
    app.state.weapons = [];
    app.state.tomes = [];
    app.state.items = [];
    setStatus("Cleared extra weapons, tomes, and items. " + ch.name + "'s starter weapon (" + app.byId.weapons[ch.startingWeaponId].name + ") stays locked in Slot 1.", false);
    renderAll();
  }

  function setCap(kind, val) {
    var cap = Math.max(2, Math.min(4, parseInt(val, 10) || 4));
    if (kind === "weapon") {
      var beforeW = app.state.weapons.length;
      app.state.weaponCap = cap;
      trimToCaps();
      var trimmed = beforeW > app.state.weapons.length;
      setStatus(
        "Weapon cap set to " + cap + " slots" + (trimmed ? " (removed extra weapons above cap)." : "."),
        trimmed
      );
    } else {
      var beforeT = app.state.tomes.length;
      app.state.tomeCap = cap;
      trimToCaps();
      var trimmedT = beforeT > app.state.tomes.length;
      setStatus(
        "Tome cap set to " + cap + " slots" + (trimmedT ? " (removed extra tomes above cap)." : "."),
        trimmedT
      );
    }
    renderAll();
  }

  function addWeapon(wid) {
    var w = app.byId.weapons[wid];
    if (!w) return;
    var equipped = allEquippedWeapons();
    if (equipped.indexOf(wid) !== -1) {
      setStatus(w.name + " is already equipped — duplicate weapons cannot occupy two slots.", true);
      return;
    }
    if (equipped.length >= app.state.weaponCap) {
      setStatus("All " + app.state.weaponCap + " weapon slots are full. Remove a weapon or raise Weapon Cap to 4.", true);
      return;
    }
    app.state.weapons.push(wid);
    setStatus("Added " + w.name + " to Weapon Slot " + (app.state.weapons.length + 1) + ".", false);
    renderAll();
  }

  function removeWeapon(wid) {
    var ch = currentCharacter();
    if (wid === ch.startingWeaponId) {
      setStatus("Slot 1 is locked to " + ch.name + "'s starting weapon.", true);
      return;
    }
    app.state.weapons = app.state.weapons.filter(function (id) { return id !== wid; });
    setStatus("Removed " + (app.byId.weapons[wid] ? app.byId.weapons[wid].name : wid) + " from loadout.", false);
    renderAll();
  }

  function addTome(tid) {
    var t = app.byId.tomes[tid];
    if (!t) return;
    for (var i = 0; i < app.state.tomes.length; i++) {
      if (app.state.tomes[i].id === tid) {
        setStatus(t.name + " is already equipped — duplicate tomes cannot occupy two slots.", true);
        return;
      }
    }
    if (app.state.tomes.length >= app.state.tomeCap) {
      setStatus("All " + app.state.tomeCap + " tome slots are full. Remove a tome or raise Tome Cap to 4.", true);
      return;
    }
    app.state.tomes.push({ id: tid, lv: 5 });
    setStatus("Added " + t.name + " (Lv 5) to Tome Slot " + app.state.tomes.length + ".", false);
    renderAll();
  }

  function removeTome(tid) {
    app.state.tomes = app.state.tomes.filter(function (x) { return x.id !== tid; });
    setStatus("Removed " + (app.byId.tomes[tid] ? app.byId.tomes[tid].name : tid) + ".", false);
    renderAll();
  }

  function stepTomeLevel(tid, delta) {
    for (var i = 0; i < app.state.tomes.length; i++) {
      if (app.state.tomes[i].id === tid) {
        app.state.tomes[i].lv = Math.max(MIN_TOME_LV, Math.min(MAX_TOME_LV, app.state.tomes[i].lv + delta));
        renderAll();
        return;
      }
    }
  }

  function addItem(iid) {
    var item = app.byId.items[iid];
    if (!item) return;
    for (var i = 0; i < app.state.items.length; i++) {
      if (app.state.items[i].id === iid) {
        app.state.items[i].qty = Math.min(99, app.state.items[i].qty + 1);
        setStatus("Stacked " + item.name + " to ×" + app.state.items[i].qty + ".", false);
        renderAll();
        return;
      }
    }
    if (app.state.items.length >= MAX_ITEMS) {
      setStatus("Core item bag reached " + MAX_ITEMS + " distinct items. Remove one before adding another.", true);
      return;
    }
    app.state.items.push({ id: iid, qty: 1 });
    setStatus("Added " + item.name + " (" + item.rarity + ") to core items.", false);
    renderAll();
  }

  function stepItemQty(iid, delta) {
    for (var i = 0; i < app.state.items.length; i++) {
      if (app.state.items[i].id === iid) {
        var next = app.state.items[i].qty + delta;
        if (next <= 0) {
          app.state.items.splice(i, 1);
        } else {
          app.state.items[i].qty = Math.min(99, next);
        }
        renderAll();
        return;
      }
    }
  }

  /* Rendering */
  function renderRoster() {
    var q = app.ui.charSearch.trim().toLowerCase();
    var chars = app.data.characters;
    var html = [];
    for (var i = 0; i < chars.length; i++) {
      var ch = chars[i];
      var match = !q || ch.name.toLowerCase().indexOf(q) !== -1 || (ch.role || "").toLowerCase().indexOf(q) !== -1;
      if (!match) continue;
      var active = ch.id === app.state.characterId;
      html.push(
        '<button type="button" class="bp-char-btn" data-char-id="' + escapeHtml(ch.id) + '" aria-pressed="' + (active ? "true" : "false") + '">' +
        '<img src="' + escapeHtml(ch.image) + '" alt="" width="30" height="30" decoding="async">' +
        '<span>' + escapeHtml(ch.name) + '</span></button>'
      );
    }
    if (!html.length) {
      html.push('<span class="bp-bag-empty">No characters match "' + escapeHtml(app.ui.charSearch) + '".</span>');
    }
    els.rosterGrid.innerHTML = html.join("");
  }

  function renderCharacterSummary() {
    var ch = currentCharacter();
    var tier = (ch.tier || "B").toUpperCase();
    var tierClass = "bp-pill bp-pill-tier-" + tier.toLowerCase();
    els.charPortrait.src = ch.image;
    els.charPortrait.alt = ch.name + " playable character portrait in Megabonk";
    els.charName.textContent = ch.name;
    els.charTier.className = tierClass;
    els.charTier.textContent = tier + " Tier";
    els.charDiff.textContent = (ch.difficulty || "Standard").replace(/^\w/, function (c) { return c.toUpperCase(); });
    els.charPassive.textContent = ch.passive || "";
    els.charBuildLink.href = ch.buildPage;
    els.charBuildLink.textContent = ch.name + " Best Build";
    els.charGuideLink.href = ch.page;
    els.charGuideLink.textContent = ch.name + " Character Guide";

    if (els.presetBtn) {
      var p = ch.rankedPreset;
      els.presetBtn.textContent = p
        ? "Load " + ch.name + " Top 30 Preset (" + p.runs + "/" + p.sampleSize + ")"
        : "Load Top 30 Preset";
    }
  }

  function renderCapControls() {
    var wBtns = document.querySelectorAll("[data-wcap]");
    for (var i = 0; i < wBtns.length; i++) {
      wBtns[i].setAttribute("aria-pressed", parseInt(wBtns[i].getAttribute("data-wcap"), 10) === app.state.weaponCap ? "true" : "false");
    }
    var tBtns = document.querySelectorAll("[data-tcap]");
    for (var j = 0; j < tBtns.length; j++) {
      tBtns[j].setAttribute("aria-pressed", parseInt(tBtns[j].getAttribute("data-tcap"), 10) === app.state.tomeCap ? "true" : "false");
    }
    var wMilestones = {
      2: "Starter cap (2 slots) — unlocked by default; keeps upgrade pool tight.",
      3: "3rd weapon slot — unlock at 25 lifetime Quests (50 Silver in Shop).",
      4: "4th weapon slot — unlock at 45 lifetime Quests (125 Silver in Shop)."
    };
    var tMilestones = {
      2: "Starter cap (2 slots) — unlocked by default.",
      3: "3rd tome slot — unlock at 35 lifetime Quests (35 Silver in Shop).",
      4: "4th tome slot — unlock at 55 lifetime Quests (Shop upgrade)."
    };
    if (els.weaponCapNote) els.weaponCapNote.textContent = wMilestones[app.state.weaponCap];
    if (els.tomeCapNote) els.tomeCapNote.textContent = tMilestones[app.state.tomeCap];
  }

  function renderWeaponSlots() {
    var equipped = allEquippedWeapons();
    var parts = [];
    for (var i = 0; i < app.state.weaponCap; i++) {
      var wid = equipped[i];
      if (wid && app.byId.weapons[wid]) {
        var w = app.byId.weapons[wid];
        var locked = i === 0;
        parts.push(
          '<div class="bp-slot' + (locked ? " is-locked" : "") + '" data-slot-weapon="' + escapeHtml(wid) + '">' +
          '<img src="' + escapeHtml(w.image) + '" alt="" width="42" height="42" decoding="async">' +
          '<div class="bp-slot-body">' +
          '<div class="bp-slot-name">' + (locked ? '<span class="bp-slot-tag">Starter</span>' : '') + escapeHtml(w.name) + '</div>' +
          '<div class="bp-slot-sub">' + escapeHtml(w.tier ? (w.tier + " Tier · ") : "") + escapeHtml(w.effect) + '</div>' +
          '</div>' +
          (locked ? '' : '<button type="button" class="bp-slot-rm" data-rm-weapon="' + escapeHtml(wid) + '" aria-label="Remove ' + escapeHtml(w.name) + '">&times;</button>') +
          '</div>'
        );
      } else {
        parts.push(
          '<button type="button" class="bp-slot is-empty" data-focus-tab="weapons">' +
          '<div class="bp-slot-body">' +
          '<div class="bp-slot-name">Weapon Slot ' + (i + 1) + ' (Empty)</div>' +
          '<div class="bp-slot-sub">Click a weapon in the picker to equip</div>' +
          '</div></button>'
        );
      }
    }
    els.weaponSlots.innerHTML = parts.join("");
    els.weaponCount.textContent = equipped.length + " / " + app.state.weaponCap;
  }

  function renderTomeSlots() {
    var parts = [];
    for (var i = 0; i < app.state.tomeCap; i++) {
      var entry = app.state.tomes[i];
      if (entry && app.byId.tomes[entry.id]) {
        var t = app.byId.tomes[entry.id];
        var totalText = computeTomeTotal(t, entry.lv);
        parts.push(
          '<div class="bp-slot" data-slot-tome="' + escapeHtml(t.id) + '">' +
          '<img src="' + escapeHtml(t.image) + '" alt="" width="42" height="42" decoding="async">' +
          '<div class="bp-slot-body">' +
          '<div class="bp-slot-name">' + escapeHtml(t.name) + '</div>' +
          '<div class="bp-slot-sub">' + escapeHtml(totalText) + '</div>' +
          '<div class="bp-lv-ctrl">' +
          '<button type="button" class="bp-lv-btn" data-tome-step="' + escapeHtml(t.id) + '" data-delta="-1" aria-label="Decrease ' + escapeHtml(t.name) + ' level">-</button>' +
          '<span class="bp-lv-val">Lv ' + entry.lv + '</span>' +
          '<button type="button" class="bp-lv-btn" data-tome-step="' + escapeHtml(t.id) + '" data-delta="1" aria-label="Increase ' + escapeHtml(t.name) + ' level">+</button>' +
          '</div></div>' +
          '<button type="button" class="bp-slot-rm" data-rm-tome="' + escapeHtml(t.id) + '" aria-label="Remove ' + escapeHtml(t.name) + '">&times;</button>' +
          '</div>'
        );
      } else {
        parts.push(
          '<button type="button" class="bp-slot is-empty" data-focus-tab="tomes">' +
          '<div class="bp-slot-body">' +
          '<div class="bp-slot-name">Tome Slot ' + (i + 1) + ' (Empty)</div>' +
          '<div class="bp-slot-sub">Click a tome in the picker to equip</div>' +
          '</div></button>'
        );
      }
    }
    els.tomeSlots.innerHTML = parts.join("");
    els.tomeCount.textContent = app.state.tomes.length + " / " + app.state.tomeCap;
  }

  function renderItemsBag() {
    if (!app.state.items.length) {
      els.itemsBag.innerHTML = '<span class="bp-bag-empty">No core items selected yet. Switch the picker to Items (85) to add late-run targets.</span>';
      els.itemsCount.textContent = "0 / " + MAX_ITEMS;
      return;
    }
    var parts = [];
    for (var i = 0; i < app.state.items.length; i++) {
      var entry = app.state.items[i];
      var it = app.byId.items[entry.id];
      if (!it) continue;
      var rClass = "rarity-" + (it.rarity || "common").toLowerCase();
      parts.push(
        '<span class="bp-item-chip ' + escapeHtml(rClass) + '" title="' + escapeHtml(it.effect) + '">' +
        '<img src="' + escapeHtml(it.image) + '" alt="" width="28" height="28" decoding="async">' +
        '<span>' + escapeHtml(it.name) + ' &times;' + entry.qty + '</span>' +
        '<button type="button" class="bp-qty-btn" data-item-step="' + escapeHtml(it.id) + '" data-delta="-1" aria-label="Decrease ' + escapeHtml(it.name) + ' quantity">-</button>' +
        '<button type="button" class="bp-qty-btn" data-item-step="' + escapeHtml(it.id) + '" data-delta="1" aria-label="Increase ' + escapeHtml(it.name) + ' quantity">+</button>' +
        '</span>'
      );
    }
    els.itemsBag.innerHTML = parts.join("");
    els.itemsCount.textContent = app.state.items.length + " / " + MAX_ITEMS;
  }

  function renderPicker() {
    var tab = app.ui.pickerTab;
    var tabBtns = document.querySelectorAll("[data-picker-tab]");
    for (var i = 0; i < tabBtns.length; i++) {
      tabBtns[i].setAttribute("aria-selected", tabBtns[i].getAttribute("data-picker-tab") === tab ? "true" : "false");
    }
    if (els.rarityWrap) {
      els.rarityWrap.hidden = tab !== "items";
    }

    var pool = app.data[tab] || [];
    var q = app.ui.search.trim().toLowerCase();
    var rarity = app.ui.rarity;
    var equippedW = allEquippedWeapons();
    var equippedT = app.state.tomes.map(function (x) { return x.id; });
    var itemQtyMap = {};
    for (var k = 0; k < app.state.items.length; k++) {
      itemQtyMap[app.state.items[k].id] = app.state.items[k].qty;
    }

    var filtered = pool.filter(function (entry) {
      if (tab === "items" && rarity !== "all" && (entry.rarity || "") !== rarity) return false;
      if (!q) return true;
      var hay = (entry.name + " " + (entry.effect || "") + " " + (entry.bestFor || "") + " " + (entry.rarity || "")).toLowerCase();
      return hay.indexOf(q) !== -1;
    });

    var tierOrder = { S: 0, A: 1, B: 2, C: 3, D: 4, "": 5 };
    filtered.sort(function (a, b) {
      if (app.ui.sort === "usage") {
        var diffU = (b.top100Rate || 0) - (a.top100Rate || 0);
        if (Math.abs(diffU) > 0.0001) return diffU;
      } else if (app.ui.sort === "tier") {
        var ta = tierOrder[a.tier || ""] != null ? tierOrder[a.tier || ""] : 5;
        var tb = tierOrder[b.tier || ""] != null ? tierOrder[b.tier || ""] : 5;
        if (ta !== tb) return ta - tb;
      }
      return a.name.localeCompare(b.name);
    });

    if (!filtered.length) {
      els.pickerList.innerHTML = '<div class="bp-bag-empty">No matching ' + escapeHtml(tab) + ' found. Clear filters to view all.</div>';
      return;
    }

    var cards = [];
    for (var j = 0; j < filtered.length; j++) {
      var e = filtered[j];
      var isEq = false;
      var badge = "";
      if (tab === "weapons" && equippedW.indexOf(e.id) !== -1) {
        isEq = true;
        badge = '<span class="bp-badge-eq">Equipped</span>';
      } else if (tab === "tomes" && equippedT.indexOf(e.id) !== -1) {
        isEq = true;
        badge = '<span class="bp-badge-eq">Equipped</span>';
      } else if (tab === "items" && itemQtyMap[e.id]) {
        isEq = true;
        badge = '<span class="bp-badge-eq">&times;' + itemQtyMap[e.id] + '</span>';
      }
      var metaBits = [];
      if (e.tier) metaBits.push(e.tier + " Tier");
      if (e.rarity) metaBits.push(e.rarity);
      if (e.top100Rate > 0) metaBits.push("Top 100: " + Math.round(e.top100Rate * 100) + "%");

      cards.push(
        '<button type="button" class="bp-pick' + (isEq ? " is-equipped" : "") + '" data-pick-type="' + escapeHtml(tab) + '" data-pick-id="' + escapeHtml(e.id) + '">' +
        '<img src="' + escapeHtml(e.image) + '" alt="" width="36" height="36" loading="lazy" decoding="async">' +
        '<div class="bp-pick-body">' +
        '<div class="bp-pick-name">' + escapeHtml(e.name) + badge + '</div>' +
        '<div class="bp-pick-desc">' + escapeHtml(e.effect || e.bestFor || "") + '</div>' +
        '<div class="bp-pick-meta">' + escapeHtml(metaBits.join(" · ")) + '</div>' +
        '</div></button>'
      );
    }
    els.pickerList.innerHTML = cards.join("");
  }

  function renderDiagnostics() {
    var ch = currentCharacter();
    var equippedW = allEquippedWeapons();
    var diags = [];

    // 1. Slot dilution advice
    if (equippedW.length <= 2) {
      diags.push({
        cls: "is-good",
        text: "Focused weapon pool (" + equippedW.length + " weapons): level-up offers concentrate heavily on your starter and secondary weapon, speeding up early scaling."
      });
    } else if (equippedW.length === 3) {
      diags.push({
        cls: "is-good",
        text: "Balanced 3-weapon pool: combines starter scaling with two support or boss-killer picks without over-diluting level-up offers."
      });
    } else {
      diags.push({
        cls: "is-warn",
        text: "Full 4-weapon pool: maximum coverage, but level-up offers split across four weapons. Many high-kill runs stick to 2–3 weapons unless chasing specific synergies."
      });
    }

    // 2. Tome coverage check
    if (app.state.tomes.length < app.state.tomeCap) {
      diags.push({
        cls: "is-warn",
        text: (app.state.tomeCap - app.state.tomes.length) + " empty tome slot" + (app.state.tomeCap - app.state.tomes.length > 1 ? "s" : "") + " remaining — switch the picker to Tomes to fill your scaling engine."
      });
    } else {
      var tomeNames = app.state.tomes.map(function (x) { return app.byId.tomes[x.id].name.replace(/ Tome$/, ""); }).join(" + ");
      diags.push({
        cls: "is-good",
        text: "Tome slots filled (" + app.state.tomes.length + "/" + app.state.tomeCap + "): " + tomeNames + "."
      });
    }

    // 3. Ranked preset comparison
    var p = ch.rankedPreset;
    if (p) {
      var sharedW = equippedW.filter(function (id) { return p.weapons.indexOf(id) !== -1; }).length;
      var sharedT = app.state.tomes.filter(function (x) { return p.tomes.indexOf(x.id) !== -1; }).length;
      diags.push({
        cls: "",
        text: ch.name + " Top 30 ranked baseline (v" + app.data.leaderboardVersion + ", " + p.sampleSize + " runs): matches " + sharedW + "/" + p.weapons.length + " top weapons and " + sharedT + "/" + p.tomes.length + " top tomes."
      });
    }

    els.diagList.innerHTML = diags.map(function (d) {
      return '<li class="bp-diag-item ' + d.cls + '">' + escapeHtml(d.text) + '</li>';
    }).join("");

    // Tome stat totals
    if (!app.state.tomes.length) {
      els.tomeSummary.innerHTML = '<span class="bp-stat-pill">Equip tomes to preview per-level scaling totals.</span>';
    } else {
      els.tomeSummary.innerHTML = app.state.tomes.map(function (x) {
        var t = app.byId.tomes[x.id];
        return '<span class="bp-stat-pill"><strong>' + escapeHtml(t.name.replace(/ Tome$/, "")) + ' Lv ' + x.lv + ':</strong> ' + escapeHtml(computeTomeTotal(t, x.lv)) + '</span>';
      }).join("");
    }

    // Complete Unlock Checklist
    var unlocks = [];
    if (ch.unlock && !/^starter|^default/i.test(ch.unlock)) {
      unlocks.push({ name: ch.name + " (Character)", req: ch.unlock, href: ch.page });
    }
    if (app.state.weaponCap >= 3) {
      unlocks.push({ name: "Weapon Slot 3", req: "Complete 25 lifetime Quests, then buy Weapon Slots (50 Silver) in Shop.", href: "/guides/megabonk-beginners-guide" });
    }
    if (app.state.weaponCap >= 4) {
      unlocks.push({ name: "Weapon Slot 4", req: "Complete 45 lifetime Quests, then buy Weapon Slots 2 (125 Silver) in Shop.", href: "/guides/megabonk-beginners-guide" });
    }
    if (app.state.tomeCap >= 3) {
      unlocks.push({ name: "Tome Slot 3", req: "Complete 35 lifetime Quests, then buy Tome Slots (35 Silver) in Shop.", href: "/guides/megabonk-beginners-guide" });
    }
    if (app.state.tomeCap >= 4) {
      unlocks.push({ name: "Tome Slot 4", req: "Complete 55 lifetime Quests, then buy Tome Slots 2 in Shop.", href: "/guides/megabonk-beginners-guide" });
    }

    for (var i = 0; i < equippedW.length; i++) {
      var w = app.byId.weapons[equippedW[i]];
      if (w && w.unlock && !/^default$/i.test(w.unlock.trim())) {
        unlocks.push({ name: w.name + " (Weapon)", req: w.unlock, href: w.page });
      }
    }
    for (var j = 0; j < app.state.tomes.length; j++) {
      var t = app.byId.tomes[app.state.tomes[j].id];
      if (t && t.unlock && !/^default$/i.test(t.unlock.trim())) {
        unlocks.push({ name: t.name, req: t.unlock, href: t.page });
      }
    }
    for (var k = 0; k < app.state.items.length; k++) {
      var it = app.byId.items[app.state.items[k].id];
      if (it && it.unlock && !/^default/i.test(it.unlock.trim())) {
        unlocks.push({ name: it.name + " (Item)", req: it.unlock, href: it.page });
      }
    }

    if (!unlocks.length) {
      els.unlockList.innerHTML = '<li><strong>Ready from run 1:</strong> Every piece in your current loadout is unlocked by default.</li>';
    } else {
      els.unlockList.innerHTML = unlocks.map(function (u) {
        return '<li><strong><a href="' + escapeHtml(u.href) + '">' + escapeHtml(u.name) + '</a>:</strong> ' + escapeHtml(u.req) + '</li>';
      }).join("");
    }
  }

  function renderAll() {
    renderRoster();
    renderCharacterSummary();
    renderCapControls();
    renderWeaponSlots();
    renderTomeSlots();
    renderItemsBag();
    renderPicker();
    renderDiagnostics();
  }

  /* URL Hash Sharing */
  function encodeStateToHash() {
    var payload = {
      c: app.state.characterId,
      wc: app.state.weaponCap,
      tc: app.state.tomeCap,
      w: app.state.weapons,
      t: app.state.tomes.map(function (x) { return [x.id, x.lv]; }),
      i: app.state.items.map(function (x) { return [x.id, x.qty]; }),
      n: (app.state.title || "").slice(0, 70)
    };
    var jsonStr = JSON.stringify(payload);
    var b64 = btoa(unescape(encodeURIComponent(jsonStr)))
      .replace(/\+/g, "-")
      .replace(/\//g, "_")
      .replace(/=+$/, "");
    return "#mb=" + b64;
  }

  function decodeStateFromHash() {
    var hash = window.location.hash || "";
    if (hash.indexOf("#mb=") !== 0) return false;
    try {
      var raw = hash.slice(4).replace(/-/g, "+").replace(/_/g, "/");
      while (raw.length % 4) raw += "=";
      var jsonStr = decodeURIComponent(escape(atob(raw)));
      var p = JSON.parse(jsonStr);
      if (!p || typeof p !== "object") return false;
      if (typeof p.c === "string" && app.byId.characters[p.c]) {
        app.state.characterId = p.c;
      }
      if (typeof p.wc === "number") app.state.weaponCap = Math.max(2, Math.min(4, Math.floor(p.wc)));
      if (typeof p.tc === "number") app.state.tomeCap = Math.max(2, Math.min(4, Math.floor(p.tc)));
      if (Array.isArray(p.w)) {
        app.state.weapons = p.w.filter(function (id) { return typeof id === "string" && !!app.byId.weapons[id]; });
      }
      if (Array.isArray(p.t)) {
        app.state.tomes = p.t
          .filter(function (pair) { return Array.isArray(pair) && typeof pair[0] === "string" && !!app.byId.tomes[pair[0]]; })
          .map(function (pair) { return { id: pair[0], lv: Math.max(MIN_TOME_LV, Math.min(MAX_TOME_LV, parseInt(pair[1], 10) || 1)) }; });
      }
      if (Array.isArray(p.i)) {
        app.state.items = p.i
          .filter(function (pair) { return Array.isArray(pair) && typeof pair[0] === "string" && !!app.byId.items[pair[0]]; })
          .map(function (pair) { return { id: pair[0], qty: Math.max(1, Math.min(99, parseInt(pair[1], 10) || 1)) }; });
      }
      if (typeof p.n === "string" && p.n.trim()) {
        app.state.title = p.n.trim().slice(0, 70);
      } else {
        app.state.title = currentCharacter().name + " " + app.data.patchVersion + " Build";
      }
      trimToCaps();
      return true;
    } catch (_err) {
      return false;
    }
  }

  function showManualShare(url) {
    if (!els.shareFallback || !els.shareUrlInput) return;
    els.shareFallback.hidden = false;
    els.shareUrlInput.value = url;
    els.shareUrlInput.focus();
    els.shareUrlInput.select();
    setStatus("Copy manually from the highlighted link box below.", true);
  }

  function copyShareLink() {
    var hash = encodeStateToHash();
    try {
      window.history.replaceState(null, "", hash);
    } catch (_e) {
      window.location.hash = hash;
    }
    var shareUrl = window.location.origin + window.location.pathname + hash;
    if (els.shareUrlInput) els.shareUrlInput.value = shareUrl;

    var fallbackCopy = function () {
      var copied = false;
      try {
        var ta = document.createElement("textarea");
        ta.value = shareUrl;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.top = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        copied = document.execCommand("copy") === true;
        document.body.removeChild(ta);
      } catch (_err) {
        copied = false;
      }
      if (copied) {
        if (els.shareFallback) els.shareFallback.hidden = true;
        setStatus("Build share link copied to clipboard.", false);
      } else {
        showManualShare(shareUrl);
      }
    };

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(shareUrl);
        if (p && typeof p.then === "function") {
          p.then(function () {
            if (els.shareFallback) els.shareFallback.hidden = true;
            setStatus("Build share link copied to clipboard.", false);
          }).catch(fallbackCopy);
          return;
        }
      } catch (_syncErr) {
        fallbackCopy();
        return;
      }
    }
    fallbackCopy();
  }

  /* Pure Client-Side Canvas PNG Export (1280px wide, clean, zero watermark wall) */
  function loadImageSafe(src) {
    return new Promise(function (resolve) {
      var img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = function () { resolve(img); };
      img.onerror = function () { resolve(null); };
      img.src = src;
    });
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + r);
    ctx.lineTo(x + w, y + h - r);
    ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    ctx.lineTo(x + r, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - r);
    ctx.lineTo(x, y + r);
    ctx.quadraticCurveTo(x, y, x + r, y);
    ctx.closePath();
  }

  function exportPng() {
    var ch = currentCharacter();
    var equippedW = allEquippedWeapons();
    var items = app.state.items;
    var tomes = app.state.tomes;

    var imgSources = [ch.image];
    equippedW.forEach(function (id) { imgSources.push(app.byId.weapons[id].image); });
    tomes.forEach(function (x) { imgSources.push(app.byId.tomes[x.id].image); });
    items.forEach(function (x) { imgSources.push(app.byId.items[x.id].image); });

    setStatus("Rendering 1280px PNG build card...", false);

    Promise.all(imgSources.map(loadImageSafe)).then(function (loaded) {
      var imgMap = {};
      for (var i = 0; i < imgSources.length; i++) {
        imgMap[imgSources[i]] = loaded[i];
      }

      var W = 1280;
      var itemRows = Math.max(1, Math.ceil(items.length / 4));
      var H = 560 + (items.length ? itemRows * 64 + 44 : 50);
      var canvas = document.createElement("canvas");
      canvas.width = W;
      canvas.height = H;
      var ctx = canvas.getContext("2d");

      // Background
      var bg = ctx.createLinearGradient(0, 0, W, H);
      bg.addColorStop(0, "#070a14");
      bg.addColorStop(1, "#131b31");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, W, H);

      // Header band
      ctx.fillStyle = "#161f38";
      drawRoundedRect(ctx, 32, 28, W - 64, 126, 14);
      ctx.fill();
      ctx.strokeStyle = "rgba(248, 196, 92, 0.55)";
      ctx.lineWidth = 2;
      ctx.stroke();

      var chImg = imgMap[ch.image];
      if (chImg) ctx.drawImage(chImg, 54, 46, 88, 88);

      ctx.fillStyle = "#ffffff";
      ctx.font = "bold 34px Arial, sans-serif";
      ctx.fillText((app.state.title || ch.name + " Build").slice(0, 52), 164, 82);

      ctx.fillStyle = "#f8c45c";
      ctx.font = "bold 18px Arial, sans-serif";
      ctx.fillText(
        ch.name + " (" + (ch.tier || "B") + " Tier)  ·  " + equippedW.length + "/" + app.state.weaponCap + " Weapons  ·  " + tomes.length + "/" + app.state.tomeCap + " Tomes  ·  Patch " + app.data.patchVersion,
        164,
        112
      );

      ctx.fillStyle = "#b8c3de";
      ctx.font = "16px Arial, sans-serif";
      ctx.fillText((ch.passive || "").slice(0, 108), 164, 138);

      // Weapons row
      ctx.fillStyle = "#f8c45c";
      ctx.font = "bold 20px Arial, sans-serif";
      ctx.fillText("WEAPONS (" + equippedW.length + "/" + app.state.weaponCap + ")", 36, 194);

      for (var wi = 0; wi < app.state.weaponCap; wi++) {
        var bx = 32 + wi * 308;
        var by = 208;
        ctx.fillStyle = wi === 0 ? "#242117" : "#1b243f";
        drawRoundedRect(ctx, bx, by, 294, 96, 10);
        ctx.fill();
        ctx.strokeStyle = wi === 0 ? "#f8c45c" : "rgba(180,192,224,0.28)";
        ctx.lineWidth = 1.5;
        ctx.stroke();

        var wid = equippedW[wi];
        if (wid && app.byId.weapons[wid]) {
          var w = app.byId.weapons[wid];
          var wImg = imgMap[w.image];
          if (wImg) ctx.drawImage(wImg, bx + 14, by + 20, 56, 56);
          ctx.fillStyle = "#ffffff";
          ctx.font = "bold 18px Arial, sans-serif";
          ctx.fillText(w.name.slice(0, 20), bx + 82, by + 44);
          ctx.fillStyle = wi === 0 ? "#f8c45c" : "#b8c3de";
          ctx.font = "14px Arial, sans-serif";
          ctx.fillText((wi === 0 ? "Starter · " : "") + (w.tier ? w.tier + " Tier" : ""), bx + 82, by + 68);
        } else {
          ctx.fillStyle = "#8a96b4";
          ctx.font = "16px Arial, sans-serif";
          ctx.fillText("Empty Weapon Slot " + (wi + 1), bx + 20, by + 54);
        }
      }

      // Tomes row
      ctx.fillStyle = "#69b8ff";
      ctx.font = "bold 20px Arial, sans-serif";
      ctx.fillText("TOMES (" + tomes.length + "/" + app.state.tomeCap + ")", 36, 344);

      for (var ti = 0; ti < app.state.tomeCap; ti++) {
        var tx = 32 + ti * 308;
        var ty = 358;
        ctx.fillStyle = "#1b243f";
        drawRoundedRect(ctx, tx, ty, 294, 104, 10);
        ctx.fill();
        ctx.strokeStyle = "rgba(105,184,255,0.34)";
        ctx.lineWidth = 1.5;
        ctx.stroke();

        var te = tomes[ti];
        if (te && app.byId.tomes[te.id]) {
          var t = app.byId.tomes[te.id];
          var tImg = imgMap[t.image];
          if (tImg) ctx.drawImage(tImg, tx + 14, ty + 24, 54, 54);
          ctx.fillStyle = "#ffffff";
          ctx.font = "bold 17px Arial, sans-serif";
          ctx.fillText(t.name.replace(/ Tome$/, "").slice(0, 18) + " · Lv " + te.lv, tx + 78, ty + 46);
          ctx.fillStyle = "#b8c3de";
          ctx.font = "14px Arial, sans-serif";
          ctx.fillText(computeTomeTotal(t, te.lv).slice(0, 26), tx + 78, ty + 72);
        } else {
          ctx.fillStyle = "#8a96b4";
          ctx.font = "16px Arial, sans-serif";
          ctx.fillText("Empty Tome Slot " + (ti + 1), tx + 20, ty + 56);
        }
      }

      // Core Items
      ctx.fillStyle = "#4ade80";
      ctx.font = "bold 20px Arial, sans-serif";
      ctx.fillText("CORE ITEMS (" + items.length + ")", 36, 502);

      if (!items.length) {
        ctx.fillStyle = "#8a96b4";
        ctx.font = "16px Arial, sans-serif";
        ctx.fillText("No core items selected", 36, 534);
      } else {
        for (var ii = 0; ii < items.length; ii++) {
          var col = ii % 4;
          var row = Math.floor(ii / 4);
          var ix = 32 + col * 308;
          var iy = 516 + row * 64;
          var it = app.byId.items[items[ii].id];
          ctx.fillStyle = "#161f38";
          drawRoundedRect(ctx, ix, iy, 294, 54, 8);
          ctx.fill();
          ctx.strokeStyle = it.rarity === "Legendary" ? "#f8c45c" : (it.rarity === "Epic" ? "#c084fc" : "rgba(180,192,224,0.28)");
          ctx.lineWidth = 1.2;
          ctx.stroke();
          var iImg = imgMap[it.image];
          if (iImg) ctx.drawImage(iImg, ix + 10, iy + 9, 36, 36);
          ctx.fillStyle = "#ffffff";
          ctx.font = "bold 15px Arial, sans-serif";
          ctx.fillText((it.name + " ×" + items[ii].qty).slice(0, 26), ix + 56, iy + 32);
        }
      }

      // Footer note
      ctx.fillStyle = "#8a96b4";
      ctx.font = "14px Arial, sans-serif";
      ctx.fillText("Megabonk.org/guides/builds/builder/  ·  Patch " + app.data.patchVersion, 36, H - 18);

      var slug = ch.id + "-megabonk-build.png";
      var link = document.createElement("a");
      link.download = slug;
      link.href = canvas.toDataURL("image/png");
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      setStatus("Downloaded " + slug + " (1280px PNG).", false);
    }).catch(function () {
      setStatus("Could not render PNG in this browser context.", true);
    });
  }

  function bindEvents() {
    els.rosterGrid.addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-char-id]");
      if (!btn) return;
      loadCharacter(btn.getAttribute("data-char-id"), true);
    });

    if (els.charSearch) {
      els.charSearch.addEventListener("input", function () {
        app.ui.charSearch = els.charSearch.value || "";
        renderRoster();
      });
    }

    if (els.presetBtn) {
      els.presetBtn.addEventListener("click", function () {
        applyRankedPreset(false);
      });
    }

    if (els.clearBtn) {
      els.clearBtn.addEventListener("click", clearExtraSlots);
    }

    if (els.exportBtn) {
      els.exportBtn.addEventListener("click", exportPng);
    }

    if (els.shareBtn) {
      els.shareBtn.addEventListener("click", copyShareLink);
    }

    if (els.titleInput) {
      els.titleInput.addEventListener("input", function () {
        app.state.title = (els.titleInput.value || "").slice(0, 70);
      });
    }

    document.addEventListener("click", function (ev) {
      var wcap = ev.target.closest("[data-wcap]");
      if (wcap) { setCap("weapon", wcap.getAttribute("data-wcap")); return; }

      var tcap = ev.target.closest("[data-tcap]");
      if (tcap) { setCap("tome", tcap.getAttribute("data-tcap")); return; }

      var rmW = ev.target.closest("[data-rm-weapon]");
      if (rmW) { removeWeapon(rmW.getAttribute("data-rm-weapon")); return; }

      var rmT = ev.target.closest("[data-rm-tome]");
      if (rmT) { removeTome(rmT.getAttribute("data-rm-tome")); return; }

      var tStep = ev.target.closest("[data-tome-step]");
      if (tStep) {
        stepTomeLevel(tStep.getAttribute("data-tome-step"), parseInt(tStep.getAttribute("data-delta"), 10));
        return;
      }

      var iStep = ev.target.closest("[data-item-step]");
      if (iStep) {
        stepItemQty(iStep.getAttribute("data-item-step"), parseInt(iStep.getAttribute("data-delta"), 10));
        return;
      }

      var focusTab = ev.target.closest("[data-focus-tab]");
      if (focusTab) {
        app.ui.pickerTab = focusTab.getAttribute("data-focus-tab");
        renderPicker();
        if (els.pickerSearch) els.pickerSearch.focus();
        return;
      }

      var pTab = ev.target.closest("[data-picker-tab]");
      if (pTab) {
        app.ui.pickerTab = pTab.getAttribute("data-picker-tab");
        app.ui.search = "";
        if (els.pickerSearch) els.pickerSearch.value = "";
        renderPicker();
        return;
      }

      var pick = ev.target.closest("[data-pick-id]");
      if (pick) {
        var pType = pick.getAttribute("data-pick-type");
        var pId = pick.getAttribute("data-pick-id");
        if (pType === "weapons") addWeapon(pId);
        else if (pType === "tomes") addTome(pId);
        else if (pType === "items") addItem(pId);
      }
    });

    if (els.pickerSearch) {
      els.pickerSearch.addEventListener("input", function () {
        app.ui.search = els.pickerSearch.value || "";
        renderPicker();
      });
    }

    if (els.raritySelect) {
      els.raritySelect.addEventListener("change", function () {
        app.ui.rarity = els.raritySelect.value || "all";
        renderPicker();
      });
    }

    if (els.sortSelect) {
      els.sortSelect.addEventListener("change", function () {
        app.ui.sort = els.sortSelect.value || "usage";
        renderPicker();
      });
    }
  }

  function applyInitialParams() {
    if (decodeStateFromHash()) {
      if (els.titleInput) els.titleInput.value = app.state.title;
      setStatus("Loaded shared Megabonk build from URL link.", false);
      renderAll();
      return;
    }

    // Safe query-param lookup (never interpolated into CSS selectors)
    var params = new URLSearchParams(window.location.search);
    var reqChar = (params.get("character") || "").toLowerCase().replace(/[^a-z0-9]/g, "");
    if (reqChar && app.byId.characters[reqChar]) {
      app.state.characterId = reqChar;
    }
    var reqTab = (params.get("tab") || "").toLowerCase();
    if (reqTab === "weapons" || reqTab === "tomes" || reqTab === "items") {
      app.ui.pickerTab = reqTab;
    }
    loadCharacter(app.state.characterId, true);
  }

  function init() {
    els = {
      rosterGrid: $("bp-roster-grid"),
      charSearch: $("bp-char-search"),
      charPortrait: $("bp-char-portrait"),
      charName: $("bp-char-name"),
      charTier: $("bp-char-tier"),
      charDiff: $("bp-char-diff"),
      charPassive: $("bp-char-passive"),
      charBuildLink: $("bp-char-build-link"),
      charGuideLink: $("bp-char-guide-link"),
      presetBtn: $("bp-preset-btn"),
      clearBtn: $("bp-clear-btn"),
      status: $("bp-status-line"),
      weaponCapNote: $("bp-wcap-note"),
      tomeCapNote: $("bp-tcap-note"),
      weaponSlots: $("bp-weapon-slots"),
      weaponCount: $("bp-weapon-count"),
      tomeSlots: $("bp-tome-slots"),
      tomeCount: $("bp-tome-count"),
      itemsBag: $("bp-items-bag"),
      itemsCount: $("bp-items-count"),
      titleInput: $("bp-title-input"),
      exportBtn: $("bp-export-btn"),
      shareBtn: $("bp-share-btn"),
      shareFallback: $("bp-share-fallback"),
      shareUrlInput: $("bp-share-url"),
      pickerSearch: $("bp-picker-search"),
      rarityWrap: $("bp-rarity-wrap"),
      raritySelect: $("bp-rarity-select"),
      sortSelect: $("bp-sort-select"),
      pickerList: $("bp-picker-list"),
      diagList: $("bp-diag-list"),
      tomeSummary: $("bp-tome-summary"),
      unlockList: $("bp-unlock-list")
    };

    if (!els.rosterGrid) return;

    fetch(DATA_URL)
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (data) {
        app.data = data;
        ["characters", "weapons", "tomes", "items"].forEach(function (k) {
          app.byId[k] = {};
          (data[k] || []).forEach(function (entry) {
            app.byId[k][entry.id] = entry;
          });
        });
        bindEvents();
        applyInitialParams();
      })
      .catch(function () {
        setStatus("Could not load Megabonk builder data. Static default loadout remains visible.", true);
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
