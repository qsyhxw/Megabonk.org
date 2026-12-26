(function () {
  'use strict';

  var VALID_CATEGORIES = ['characters', 'weapons', 'tomes', 'items'];
  var CATEGORY_META = {
    characters: { label: 'Characters', defaultTitle: 'My Megabonk Character Tier List (v1.0.69)', pixelArt: false },
    weapons: { label: 'Weapons', defaultTitle: 'My Megabonk Weapon Tier List (v1.0.69)', pixelArt: true },
    tomes: { label: 'Tomes', defaultTitle: 'My Megabonk Tome Tier List (v1.0.69)', pixelArt: true },
    items: { label: 'Items', defaultTitle: 'My Megabonk Item Tier List (v1.0.69)', pixelArt: true }
  };

  var COLOR_PALETTE = [
    '#ff5f6d',
    '#ffa94d',
    '#ffd43b',
    '#69db7c',
    '#74c0fc',
    '#b197fc',
    '#f783ac',
    '#ced4da'
  ];

  var DEFAULT_ROWS = [
    { id: 'S', label: 'S', color: '#ff5f6d' },
    { id: 'A', label: 'A', color: '#ffa94d' },
    { id: 'B', label: 'B', color: '#ffd43b' },
    { id: 'C', label: 'C', color: '#69db7c' },
    { id: 'D', label: 'D', color: '#74c0fc' }
  ];

  var rootEl = document.getElementById('tier-maker-app');
  if (!rootEl) return;

  var boardEl = document.getElementById('tlm-board');
  var poolEl = document.getElementById('tlm-pool');
  var titleInput = document.getElementById('tlm-title-input');
  var statusEl = document.getElementById('tlm-status-msg');
  var countEl = document.getElementById('tlm-placed-count');
  var searchInput = document.getElementById('tlm-search');
  var raritySelect = document.getElementById('tlm-rarity');
  var sortSelect = document.getElementById('tlm-sort');
  var usageBtn = document.getElementById('tlm-usage-btn');
  var presetBtn = document.getElementById('tlm-preset-btn');
  var addRowBtn = document.getElementById('tlm-add-row-btn');
  var clearBtn = document.getElementById('tlm-clear-btn');
  var exportBtn = document.getElementById('tlm-export-btn');
  var shareBtn = document.getElementById('tlm-share-btn');
  var shareFallback = document.getElementById('tlm-share-fallback');
  var shareInput = document.getElementById('tlm-share-url');
  var assignBar = document.getElementById('tlm-assign-bar');
  var assignImg = document.getElementById('tlm-assign-img');
  var assignName = document.getElementById('tlm-assign-name');
  var assignLink = document.getElementById('tlm-assign-link');
  var assignSub = document.getElementById('tlm-assign-sub');
  var assignBtns = document.getElementById('tlm-assign-btns');
  var tabButtons = Array.prototype.slice.call(document.querySelectorAll('.tlm-tab'));

  var state = {
    category: 'characters',
    title: CATEGORY_META.characters.defaultTitle,
    customTitle: false,
    rows: cloneDefaultRows(),
    placements: {}, // rowIndex -> [entityId, ...]
    selectedId: null,
    showUsage: false,
    search: '',
    rarity: 'all',
    sort: 'alpha',
    dragId: null,
    catalog: null,
    presets: null,
    usageMap: { characters: {}, weapons: {}, tomes: {}, items: {} },
    usageVersion: '1.0.65'
  };

  function cloneDefaultRows() {
    return DEFAULT_ROWS.map(function (r) {
      return { id: r.id, label: r.label, color: r.color };
    });
  }

  function resetPlacementsForRows(rows) {
    var p = {};
    for (var i = 0; i < rows.length; i++) p[i] = [];
    return p;
  }

  function getEntities(cat) {
    if (!state.catalog || !state.catalog.entities) return [];
    return state.catalog.entities[cat] || [];
  }

  function getEntityMap(cat) {
    var list = getEntities(cat);
    var map = {};
    for (var i = 0; i < list.length; i++) map[list[i].id] = list[i];
    return map;
  }

  function setStatus(msg) {
    if (statusEl) statusEl.textContent = msg;
  }

  function safeParseCategoryParam() {
    try {
      var params = new URLSearchParams(window.location.search);
      var raw = (params.get('category') || '').toLowerCase().trim();
      if (VALID_CATEGORIES.indexOf(raw) !== -1) return raw;
    } catch (e) {
      // ignore malformed URLSearchParams
    }
    return null;
  }

  function encodeShareState() {
    var payload = {
      v: 1,
      c: state.category,
      t: state.title,
      r: state.rows.map(function (r, idx) {
        return [r.label, r.color, state.placements[idx] || []];
      })
    };
    var json = JSON.stringify(payload);
    var bytes = new TextEncoder().encode(json);
    var bin = '';
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  function decodeShareState(hashStr) {
    try {
      var m = /^#?list=([A-Za-z0-9_-]+)$/.exec(hashStr || '');
      if (!m) return null;
      var b64 = m[1].replace(/-/g, '+').replace(/_/g, '/');
      while (b64.length % 4) b64 += '=';
      var bin = atob(b64);
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      var obj = JSON.parse(new TextDecoder().decode(bytes));
      if (!obj || obj.v !== 1 || VALID_CATEGORIES.indexOf(obj.c) === -1 || !Array.isArray(obj.r) || !obj.r.length) {
        return null;
      }
      return obj;
    } catch (e) {
      return null;
    }
  }

  function applyDecodedState(obj) {
    var entMap = getEntityMap(obj.c);
    var seen = {};
    var rows = [];
    var placements = {};
    for (var i = 0; i < Math.min(obj.r.length, 10); i++) {
      var item = obj.r[i];
      if (!Array.isArray(item) || item.length < 3) continue;
      var label = String(item[0] || 'T').slice(0, 12);
      var color = /^#[0-9a-fA-F]{6}$/.test(String(item[1] || '')) ? String(item[1]) : COLOR_PALETTE[i % COLOR_PALETTE.length];
      var ids = [];
      if (Array.isArray(item[2])) {
        for (var j = 0; j < item[2].length; j++) {
          var eid = String(item[2][j]);
          if (entMap[eid] && !seen[eid]) {
            seen[eid] = true;
            ids.push(eid);
          }
        }
      }
      placements[rows.length] = ids;
      rows.push({ id: 'R' + rows.length, label: label, color: color });
    }
    if (!rows.length) return false;
    state.category = obj.c;
    state.rows = rows;
    state.placements = placements;
    state.title = String(obj.t || CATEGORY_META[obj.c].defaultTitle).slice(0, 80);
    state.customTitle = true;
    state.selectedId = null;
    return true;
  }

  function removeEntityFromAllRows(entityId) {
    for (var i = 0; i < state.rows.length; i++) {
      var arr = state.placements[i] || [];
      var idx = arr.indexOf(entityId);
      if (idx !== -1) arr.splice(idx, 1);
    }
  }

  function placeEntity(entityId, rowIndex, beforeId) {
    removeEntityFromAllRows(entityId);
    if (rowIndex >= 0 && rowIndex < state.rows.length) {
      var arr = state.placements[rowIndex] || (state.placements[rowIndex] = []);
      if (beforeId) {
        var pos = arr.indexOf(beforeId);
        if (pos !== -1) {
          arr.splice(pos, 0, entityId);
        } else {
          arr.push(entityId);
        }
      } else {
        arr.push(entityId);
      }
    }
    render();
  }

  function getPlacedSet() {
    var s = {};
    for (var i = 0; i < state.rows.length; i++) {
      var arr = state.placements[i] || [];
      for (var j = 0; j < arr.length; j++) s[arr[j]] = i;
    }
    return s;
  }

  function getUsageRate(cat, id) {
    var m = state.usageMap[cat];
    if (!m || typeof m[id] !== 'number') return null;
    return m[id];
  }

  function entitySubtitle(entity) {
    if (state.category === 'characters') {
      return (entity.role || 'Playable character') + (entity.startingWeapon && entity.startingWeapon.name ? ' · Starter: ' + entity.startingWeapon.name : '');
    }
    if (state.category === 'items') {
      return (entity.rarity ? entity.rarity + ' · ' : '') + (entity.effect || 'Megabonk item');
    }
    if (state.category === 'weapons') {
      return 'Megabonk weapon (v1.0.69)';
    }
    return 'Megabonk Tome (v1.0.69)';
  }

  function createTokenEl(entity, inRowIndex) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'tlm-token' + (CATEGORY_META[state.category].pixelArt ? ' pixel-art' : '') + (state.selectedId === entity.id ? ' is-selected' : '');
    btn.draggable = true;
    btn.setAttribute('data-entity-id', entity.id);
    btn.setAttribute('aria-pressed', state.selectedId === entity.id ? 'true' : 'false');
    btn.title = entity.name + ' — click to assign tier or drag';

    var img = document.createElement('img');
    img.src = entity.image;
    img.alt = entity.name + ' — Megabonk ' + CATEGORY_META[state.category].label.slice(0, -1).toLowerCase() + ' icon';
    img.width = 52;
    img.height = 52;
    img.decoding = 'async';
    btn.appendChild(img);

    var nameSpan = document.createElement('span');
    nameSpan.className = 'tlm-token-name';
    nameSpan.textContent = entity.name;
    btn.appendChild(nameSpan);

    if (state.showUsage) {
      var rate = getUsageRate(state.category, entity.id);
      if (rate !== null) {
        var badge = document.createElement('span');
        badge.className = 'tlm-usage-badge';
        badge.textContent = Math.round(rate * 100) + '%';
        btn.appendChild(badge);
      }
    }

    btn.addEventListener('click', function (ev) {
      ev.stopPropagation();
      state.selectedId = state.selectedId === entity.id ? null : entity.id;
      render();
    });

    btn.addEventListener('dragstart', function (ev) {
      state.dragId = entity.id;
      btn.classList.add('dragging');
      if (ev.dataTransfer) {
        ev.dataTransfer.effectAllowed = 'move';
        ev.dataTransfer.setData('text/plain', entity.id);
      }
    });

    btn.addEventListener('dragend', function () {
      state.dragId = null;
      btn.classList.remove('dragging');
      clearDragHighlights();
    });

    if (inRowIndex >= 0) {
      btn.addEventListener('dragover', function (ev) {
        ev.preventDefault();
        if (ev.dataTransfer) ev.dataTransfer.dropEffect = 'move';
      });
      btn.addEventListener('drop', function (ev) {
        ev.preventDefault();
        ev.stopPropagation();
        var eid = state.dragId || (ev.dataTransfer ? ev.dataTransfer.getData('text/plain') : '');
        clearDragHighlights();
        if (eid && eid !== entity.id) {
          placeEntity(eid, inRowIndex, entity.id);
          setStatus('Moved ' + (getEntityMap(state.category)[eid]?.name || eid) + ' to ' + state.rows[inRowIndex].label + ' tier.');
        }
      });
    }

    return btn;
  }

  function clearDragHighlights() {
    var els = document.querySelectorAll('.drag-over');
    for (var i = 0; i < els.length; i++) els[i].classList.remove('drag-over');
  }

  function renderTabs() {
    for (var i = 0; i < tabButtons.length; i++) {
      var tb = tabButtons[i];
      var cat = tb.getAttribute('data-category');
      tb.setAttribute('aria-selected', cat === state.category ? 'true' : 'false');
    }
    if (raritySelect) {
      raritySelect.hidden = state.category !== 'items';
    }
    if (titleInput && titleInput.value !== state.title) {
      titleInput.value = state.title;
    }
    if (usageBtn) {
      usageBtn.setAttribute('aria-pressed', state.showUsage ? 'true' : 'false');
    }
  }

  function renderBoard() {
    var entMap = getEntityMap(state.category);
    boardEl.textContent = '';

    for (var i = 0; i < state.rows.length; i++) {
      (function (rowIdx) {
        var row = state.rows[rowIdx];
        var rowEl = document.createElement('div');
        rowEl.className = 'tier-row';
        rowEl.setAttribute('data-row-index', String(rowIdx));

        var labelCell = document.createElement('div');
        labelCell.className = 'tier-label-cell';
        labelCell.style.setProperty('--row-color', row.color);

        var labelInp = document.createElement('input');
        labelInp.type = 'text';
        labelInp.className = 'tier-label-input';
        labelInp.value = row.label;
        labelInp.maxLength = 12;
        labelInp.setAttribute('aria-label', 'Edit tier row ' + (rowIdx + 1) + ' label');
        labelInp.addEventListener('change', function () {
          row.label = labelInp.value.trim() || 'T' + (rowIdx + 1);
          renderAssignBar();
        });
        labelCell.appendChild(labelInp);

        var colorBtn = document.createElement('button');
        colorBtn.type = 'button';
        colorBtn.className = 'tier-color-btn';
        colorBtn.textContent = 'Color';
        colorBtn.setAttribute('aria-label', 'Cycle color for tier ' + row.label);
        colorBtn.addEventListener('click', function () {
          var cur = COLOR_PALETTE.indexOf(row.color);
          row.color = COLOR_PALETTE[(cur + 1) % COLOR_PALETTE.length];
          render();
        });
        labelCell.appendChild(colorBtn);

        var dropzone = document.createElement('div');
        dropzone.className = 'tier-dropzone';
        dropzone.setAttribute('aria-label', row.label + ' tier drop zone');

        var ids = state.placements[rowIdx] || [];
        if (!ids.length) {
          var hint = document.createElement('span');
          hint.className = 'tier-empty-hint';
          hint.textContent = 'Drag icons here or tap an icon below to place in ' + row.label;
          dropzone.appendChild(hint);
        } else {
          for (var j = 0; j < ids.length; j++) {
            var ent = entMap[ids[j]];
            if (ent) dropzone.appendChild(createTokenEl(ent, rowIdx));
          }
        }

        dropzone.addEventListener('dragover', function (ev) {
          ev.preventDefault();
          rowEl.classList.add('drag-over');
          if (ev.dataTransfer) ev.dataTransfer.dropEffect = 'move';
        });
        dropzone.addEventListener('dragleave', function (ev) {
          if (!rowEl.contains(ev.relatedTarget)) rowEl.classList.remove('drag-over');
        });
        dropzone.addEventListener('drop', function (ev) {
          ev.preventDefault();
          var eid = state.dragId || (ev.dataTransfer ? ev.dataTransfer.getData('text/plain') : '');
          clearDragHighlights();
          if (eid && entMap[eid]) {
            placeEntity(eid, rowIdx, null);
            setStatus('Placed ' + entMap[eid].name + ' in ' + row.label + ' tier.');
          }
        });

        var ctrls = document.createElement('div');
        ctrls.className = 'tier-row-controls';

        var upBtn = document.createElement('button');
        upBtn.type = 'button';
        upBtn.className = 'row-ctrl-btn';
        upBtn.textContent = 'Up';
        upBtn.disabled = rowIdx === 0;
        upBtn.setAttribute('aria-label', 'Move ' + row.label + ' row up');
        upBtn.addEventListener('click', function () {
          swapRows(rowIdx, rowIdx - 1);
        });

        var downBtn = document.createElement('button');
        downBtn.type = 'button';
        downBtn.className = 'row-ctrl-btn';
        downBtn.textContent = 'Dn';
        downBtn.disabled = rowIdx === state.rows.length - 1;
        downBtn.setAttribute('aria-label', 'Move ' + row.label + ' row down');
        downBtn.addEventListener('click', function () {
          swapRows(rowIdx, rowIdx + 1);
        });

        var clrBtn = document.createElement('button');
        clrBtn.type = 'button';
        clrBtn.className = 'row-ctrl-btn';
        clrBtn.textContent = 'Clr';
        clrBtn.setAttribute('aria-label', 'Clear ' + row.label + ' row');
        clrBtn.addEventListener('click', function () {
          state.placements[rowIdx] = [];
          render();
          setStatus('Returned all icons from ' + row.label + ' to unranked pool.');
        });

        var delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.className = 'row-ctrl-btn danger';
        delBtn.textContent = 'Del';
        delBtn.disabled = state.rows.length <= 2;
        delBtn.setAttribute('aria-label', 'Delete ' + row.label + ' row');
        delBtn.addEventListener('click', function () {
          if (state.rows.length <= 2) return;
          deleteRow(rowIdx);
        });

        ctrls.append(upBtn, downBtn, clrBtn, delBtn);
        rowEl.append(labelCell, dropzone, ctrls);
        boardEl.appendChild(rowEl);
      })(i);
    }
  }

  function swapRows(a, b) {
    if (a < 0 || b < 0 || a >= state.rows.length || b >= state.rows.length) return;
    var tmpR = state.rows[a];
    state.rows[a] = state.rows[b];
    state.rows[b] = tmpR;
    var tmpP = state.placements[a];
    state.placements[a] = state.placements[b];
    state.placements[b] = tmpP;
    render();
  }

  function deleteRow(idx) {
    state.rows.splice(idx, 1);
    var nextP = {};
    var k = 0;
    for (var i = 0; i <= state.rows.length; i++) {
      if (i === idx) continue;
      nextP[k++] = state.placements[i] || [];
    }
    state.placements = nextP;
    render();
    setStatus('Removed tier row and returned its icons to the unranked pool.');
  }

  function renderPool() {
    var list = getEntities(state.category);
    var placed = getPlacedSet();
    var q = state.search.trim().toLowerCase();
    var unranked = [];

    for (var i = 0; i < list.length; i++) {
      var e = list[i];
      if (placed[e.id] !== undefined) continue;
      if (state.category === 'items' && state.rarity !== 'all') {
        if ((e.rarity || '').toLowerCase() !== state.rarity.toLowerCase()) continue;
      }
      if (q) {
        var hay = (e.name + ' ' + (e.role || '') + ' ' + (e.effect || '') + ' ' + (e.rarity || '')).toLowerCase();
        if (hay.indexOf(q) === -1) continue;
      }
      unranked.push(e);
    }

    if (state.sort === 'usage') {
      unranked.sort(function (a, b) {
        var ua = getUsageRate(state.category, a.id);
        var ub = getUsageRate(state.category, b.id);
        var va = ua === null ? -1 : ua;
        var vb = ub === null ? -1 : ub;
        if (vb !== va) return vb - va;
        return a.name.localeCompare(b.name);
      });
    } else {
      unranked.sort(function (a, b) {
        return a.name.localeCompare(b.name);
      });
    }

    poolEl.textContent = '';
    if (!unranked.length) {
      var empty = document.createElement('p');
      empty.className = 'tier-empty-hint';
      empty.textContent = q || state.rarity !== 'all'
        ? 'No unranked icons match the current filter.'
        : 'All ' + list.length + ' ' + CATEGORY_META[state.category].label.toLowerCase() + ' are placed on your board.';
      poolEl.appendChild(empty);
    } else {
      for (var j = 0; j < unranked.length; j++) {
        poolEl.appendChild(createTokenEl(unranked[j], -1));
      }
    }

    if (countEl) {
      var placedCount = Object.keys(placed).length;
      countEl.textContent = placedCount + ' / ' + list.length + ' ranked';
    }
  }

  function renderAssignBar() {
    if (!assignBar) return;
    var entMap = getEntityMap(state.category);
    var ent = state.selectedId ? entMap[state.selectedId] : null;
    if (!ent) {
      assignBar.hidden = true;
      return;
    }
    assignBar.hidden = false;
    assignImg.src = ent.image;
    assignImg.alt = ent.name;
    assignName.textContent = ent.name;
    if (ent.page) {
      assignLink.href = ent.page;
      assignLink.hidden = false;
    } else {
      assignLink.hidden = true;
    }
    assignSub.textContent = entitySubtitle(ent);

    assignBtns.textContent = '';
    for (var i = 0; i < state.rows.length; i++) {
      (function (rowIdx) {
        var r = state.rows[rowIdx];
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'tlm-place-btn';
        b.style.background = r.color;
        b.style.color = '#0b1020';
        b.style.borderColor = r.color;
        b.textContent = r.label;
        b.addEventListener('click', function () {
          var targetName = ent.name;
          state.selectedId = null;
          placeEntity(ent.id, rowIdx, null);
          setStatus('Placed ' + targetName + ' in ' + r.label + ' tier.');
        });
        assignBtns.appendChild(b);
      })(i);
    }

    var poolBtn = document.createElement('button');
    poolBtn.type = 'button';
    poolBtn.className = 'tlm-place-btn';
    poolBtn.textContent = 'Unrank';
    poolBtn.addEventListener('click', function () {
      var targetName = ent.name;
      state.selectedId = null;
      placeEntity(ent.id, -1, null);
      setStatus('Moved ' + targetName + ' back to unranked pool.');
    });

    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'tlm-place-btn';
    closeBtn.textContent = 'Close';
    closeBtn.addEventListener('click', function () {
      state.selectedId = null;
      render();
    });

    assignBtns.append(poolBtn, closeBtn);
  }

  function render() {
    renderTabs();
    renderBoard();
    renderPool();
    renderAssignBar();
  }

  function switchCategory(cat, loadPresetAfter) {
    if (VALID_CATEGORIES.indexOf(cat) === -1) return;
    state.category = cat;
    state.rows = cloneDefaultRows();
    state.placements = resetPlacementsForRows(state.rows);
    state.selectedId = null;
    state.search = '';
    state.rarity = 'all';
    if (searchInput) searchInput.value = '';
    if (raritySelect) raritySelect.value = 'all';
    if (!state.customTitle) {
      state.title = CATEGORY_META[cat].defaultTitle;
    }
    if (loadPresetAfter) {
      applyEditorialPreset();
      return;
    }
    render();
    setStatus('Switched to ' + CATEGORY_META[cat].label + ' (' + getEntities(cat).length + ' v1.0.69 icons).');
  }

  function applyEditorialPreset() {
    if (!state.presets || !state.presets.presets || !state.presets.presets[state.category]) {
      setStatus('Editorial preset is still loading.');
      return;
    }
    var presetMap = state.presets.presets[state.category];
    state.rows = cloneDefaultRows();
    state.placements = resetPlacementsForRows(state.rows);
    var tierIndex = { S: 0, A: 1, B: 2, C: 3, D: 4 };
    var entList = getEntities(state.category);
    var placedCount = 0;
    for (var i = 0; i < entList.length; i++) {
      var e = entList[i];
      var t = presetMap[e.id];
      if (t && tierIndex[t] !== undefined) {
        state.placements[tierIndex[t]].push(e.id);
        placedCount++;
      }
    }
    state.selectedId = null;
    render();
    var note = state.category === 'items'
      ? 'Loaded Megabonk.org featured item preset (' + placedCount + ' rated S/A/B items; remaining ' + (entList.length - placedCount) + ' stay in the pool for custom ranking).'
      : 'Loaded Megabonk.org v1.0.69 editorial preset (' + placedCount + '/' + entList.length + ' ' + CATEGORY_META[state.category].label.toLowerCase() + '). Drag any icon to customize.';
    setStatus(note);
  }

  function loadImage(src) {
    return new Promise(function (resolve) {
      var img = new Image();
      img.onload = function () { resolve(img); };
      img.onerror = function () { resolve(null); };
      img.src = src;
    });
  }

  function exportPng() {
    var entMap = getEntityMap(state.category);
    var width = 1280;
    var pad = 28;
    var labelW = 126;
    var cellW = 84;
    var cellH = 92;
    var gap = 8;
    var rowPad = 12;
    var zoneW = width - pad * 2 - labelW - rowPad * 2;
    var cols = Math.max(1, Math.floor((zoneW + gap) / (cellW + gap)));

    var rowHeights = state.rows.map(function (r, idx) {
      var count = (state.placements[idx] || []).length;
      var lines = Math.max(1, Math.ceil(count / cols));
      return lines * cellH + (lines - 1) * gap + rowPad * 2;
    });

    var headerH = 88;
    var footerH = 44;
    var totalRowsH = rowHeights.reduce(function (a, b) { return a + b; }, 0) + (state.rows.length - 1) * 10;
    var height = headerH + totalRowsH + footerH + pad * 2;

    var allIds = [];
    for (var i = 0; i < state.rows.length; i++) {
      var arr = state.placements[i] || [];
      for (var j = 0; j < arr.length; j++) allIds.push(arr[j]);
    }

    setStatus('Rendering high-resolution PNG...');
    Promise.all(allIds.map(function (id) {
      return entMap[id] ? loadImage(entMap[id].image).then(function (img) { return [id, img]; }) : Promise.resolve([id, null]);
    })).then(function (loaded) {
      var imgMap = {};
      for (var k = 0; k < loaded.length; k++) imgMap[loaded[k][0]] = loaded[k][1];

      var canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      var ctx = canvas.getContext('2d');
      if (!ctx) {
        setStatus('Canvas export is unavailable in this browser.');
        return;
      }

      // Background
      ctx.fillStyle = '#090c18';
      ctx.fillRect(0, 0, width, height);

      // Header
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 30px -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif';
      ctx.textBaseline = 'top';
      ctx.fillText(state.title || CATEGORY_META[state.category].defaultTitle, pad, pad);

      ctx.fillStyle = '#b8c2dc';
      ctx.font = '600 16px -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif';
      ctx.fillText('Category: ' + CATEGORY_META[state.category].label + '  ·  Patch v1.0.69  ·  ' + allIds.length + ' ranked', pad, pad + 42);

      var y = pad + headerH;
      for (var rIdx = 0; rIdx < state.rows.length; rIdx++) {
        var row = state.rows[rIdx];
        var rh = rowHeights[rIdx];

        // Row bg
        ctx.fillStyle = '#151c31';
        ctx.fillRect(pad, y, width - pad * 2, rh);
        ctx.strokeStyle = 'rgba(180,190,218,0.28)';
        ctx.lineWidth = 1;
        ctx.strokeRect(pad + 0.5, y + 0.5, width - pad * 2 - 1, rh - 1);

        // Label block
        ctx.fillStyle = row.color;
        ctx.fillRect(pad, y, labelW, rh);
        ctx.fillStyle = '#0b1020';
        ctx.font = '900 28px -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(row.label, pad + labelW / 2, y + rh / 2);

        // Tokens
        var ids = state.placements[rIdx] || [];
        ctx.textAlign = 'center';
        for (var tIdx = 0; tIdx < ids.length; tIdx++) {
          var eid = ids[tIdx];
          var ent = entMap[eid];
          if (!ent) continue;
          var col = tIdx % cols;
          var line = Math.floor(tIdx / cols);
          var tx = pad + labelW + rowPad + col * (cellW + gap);
          var ty = y + rowPad + line * (cellH + gap);

          ctx.fillStyle = '#1e2742';
          ctx.fillRect(tx, ty, cellW, cellH);
          ctx.strokeStyle = 'rgba(180,190,218,0.22)';
          ctx.strokeRect(tx + 0.5, ty + 0.5, cellW - 1, cellH - 1);

          var im = imgMap[eid];
          if (im && im.naturalWidth > 0) {
            var maxDim = 56;
            var scale = Math.min(maxDim / im.naturalWidth, maxDim / im.naturalHeight);
            var dw = Math.round(im.naturalWidth * scale);
            var dh = Math.round(im.naturalHeight * scale);
            ctx.imageSmoothingEnabled = !CATEGORY_META[state.category].pixelArt;
            ctx.drawImage(im, tx + Math.round((cellW - dw) / 2), ty + 6 + Math.round((maxDim - dh) / 2), dw, dh);
          }

          ctx.fillStyle = '#eef2ff';
          ctx.font = '700 11px -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif';
          ctx.textBaseline = 'bottom';
          var label = ent.name.length > 13 ? ent.name.slice(0, 12) + '…' : ent.name;
          ctx.fillText(label, tx + cellW / 2, ty + cellH - 6);
        }

        y += rh + 10;
      }

      // Footer credit
      ctx.textAlign = 'left';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#94a3b8';
      ctx.font = '600 14px -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif';
      ctx.fillText('Created with Megabonk Tier List Maker — megabonk.org/tier-lists/maker/', pad, height - pad - 12);

      var dataUrl = canvas.toDataURL('image/png');
      var a = document.createElement('a');
      a.href = dataUrl;
      a.download = 'megabonk-' + state.category + '-tier-list.png';
      document.body.appendChild(a);
      a.click();
      a.remove();
      setStatus('Downloaded megabonk-' + state.category + '-tier-list.png (' + width + 'x' + height + ' PNG).');
    }).catch(function () {
      setStatus('PNG export failed. Try again after all icons finish loading.');
    });
  }

  function copyShareLink() {
    var encoded = encodeShareState();
    var shareUrl = window.location.origin + window.location.pathname + '?category=' + encodeURIComponent(state.category) + '#list=' + encoded;
    try {
      window.history.replaceState(null, '', '#list=' + encoded);
    } catch (e) {
      // ignore history errors
    }
    if (shareInput) shareInput.value = shareUrl;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(shareUrl).then(function () {
        if (shareFallback) shareFallback.hidden = true;
        setStatus('Copied shareable tier list link to clipboard.');
      }).catch(function () {
        if (shareFallback) shareFallback.hidden = false;
        if (shareInput) { shareInput.focus(); shareInput.select(); }
        setStatus('Clipboard access blocked — copy manually from the share URL field below.');
      });
    } else {
      if (shareFallback) shareFallback.hidden = false;
      if (shareInput) { shareInput.focus(); shareInput.select(); }
      setStatus('Copy manually from the share URL field below.');
    }
  }

  function bindStaticControls() {
    tabButtons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        switchCategory(btn.getAttribute('data-category'), false);
      });
    });

    if (titleInput) {
      titleInput.addEventListener('input', function () {
        state.title = titleInput.value;
        state.customTitle = true;
      });
    }

    if (presetBtn) {
      presetBtn.addEventListener('click', applyEditorialPreset);
    }

    if (usageBtn) {
      usageBtn.addEventListener('click', function () {
        state.showUsage = !state.showUsage;
        render();
        setStatus(state.showUsage
          ? 'Showing Leaderboard.gg Top 100 usage badges (v' + state.usageVersion + ' sample).'
          : 'Hidden Leaderboard.gg usage badges.');
      });
    }

    if (addRowBtn) {
      addRowBtn.addEventListener('click', function () {
        if (state.rows.length >= 10) {
          setStatus('Maximum of 10 tier rows reached.');
          return;
        }
        var nextIdx = state.rows.length;
        state.rows.push({
          id: 'R' + nextIdx,
          label: 'Tier ' + (nextIdx + 1),
          color: COLOR_PALETTE[nextIdx % COLOR_PALETTE.length]
        });
        state.placements[nextIdx] = [];
        render();
        setStatus('Added new tier row.');
      });
    }

    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        state.placements = resetPlacementsForRows(state.rows);
        state.selectedId = null;
        render();
        setStatus('Cleared all rows back to the unranked pool.');
      });
    }

    if (exportBtn) {
      exportBtn.addEventListener('click', exportPng);
    }

    if (shareBtn) {
      shareBtn.addEventListener('click', copyShareLink);
    }

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        state.search = searchInput.value;
        renderPool();
      });
    }

    if (raritySelect) {
      raritySelect.addEventListener('change', function () {
        state.rarity = raritySelect.value;
        renderPool();
      });
    }

    if (sortSelect) {
      sortSelect.addEventListener('change', function () {
        state.sort = sortSelect.value;
        renderPool();
      });
    }

    poolEl.addEventListener('dragover', function (ev) {
      ev.preventDefault();
      poolEl.classList.add('drag-over');
      if (ev.dataTransfer) ev.dataTransfer.dropEffect = 'move';
    });
    poolEl.addEventListener('dragleave', function (ev) {
      if (!poolEl.contains(ev.relatedTarget)) poolEl.classList.remove('drag-over');
    });
    poolEl.addEventListener('drop', function (ev) {
      ev.preventDefault();
      var eid = state.dragId || (ev.dataTransfer ? ev.dataTransfer.getData('text/plain') : '');
      clearDragHighlights();
      if (eid) {
        placeEntity(eid, -1, null);
        setStatus('Returned icon to unranked pool.');
      }
    });

    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && state.selectedId) {
        state.selectedId = null;
        render();
      }
    });
  }

  function hydrateLeaderboardUsage(meta) {
    if (!meta) return;
    state.usageVersion = String(meta.activeVersion || '1.0.65').replace(/^v/i, '');
    var overall = meta.overall || {};
    function fill(target, arr) {
      if (!Array.isArray(arr)) return;
      for (var i = 0; i < arr.length; i++) {
        if (arr[i] && arr[i].id) target[arr[i].id] = Number(arr[i].usageRate || 0);
      }
    }
    fill(state.usageMap.weapons, overall.topWeapons);
    fill(state.usageMap.tomes, overall.topTomes);
    fill(state.usageMap.items, overall.topItems);
    if (meta.characters && typeof meta.characters === 'object') {
      var sample = Number(meta.sampleSize || 100) || 100;
      Object.keys(meta.characters).forEach(function (cid) {
        var c = meta.characters[cid];
        if (c && typeof c.runs === 'number') {
          state.usageMap.characters[cid] = c.runs / sample;
        }
      });
    }
  }

  bindStaticControls();

  Promise.all([
    fetch('/data/entity-catalog.json').then(function (r) { if (!r.ok) throw new Error('catalog'); return r.json(); }),
    fetch('/data/megabonk-tier-maker-presets.json').then(function (r) { if (!r.ok) throw new Error('presets'); return r.json(); }),
    fetch('/data/leaderboard-meta.json').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
  ]).then(function (res) {
    state.catalog = res[0];
    state.presets = res[1];
    hydrateLeaderboardUsage(res[2]);

    var decoded = decodeShareState(window.location.hash);
    if (decoded && applyDecodedState(decoded)) {
      render();
      setStatus('Restored shared ' + CATEGORY_META[state.category].label.toLowerCase() + ' tier list from URL.');
      return;
    }

    var paramCat = safeParseCategoryParam();
    if (paramCat) {
      state.category = paramCat;
      state.title = CATEGORY_META[paramCat].defaultTitle;
    }
    state.placements = resetPlacementsForRows(state.rows);
    render();
    setStatus('Ready — drag icons into tiers, tap any icon on mobile, or click Load Editorial Preset.');
  }).catch(function () {
    setStatus('Could not load full catalog data. Reload the page to retry.');
  });
})();
