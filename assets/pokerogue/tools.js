/* PokeRogue interactive zero-storage client tools (v2026-12-31).
 * Handles:
 *  1. DNA Splicers Fusion Calculator (?p1=&p2=&preset=)
 *  2. Biome Map & Shortest Route Finder (?from=&to=&biome=&q=)
 *  3. Mystery Encounters Filter (?event=&tier=&wave=&q=)
 *  4. Form Items (Gigantamax & Mega/Primal) Filter (?type=&q=&species=)
 * Zero network requests, zero localStorage/cookies, safe option matching.
 */
(function () {
  'use strict';

  var TYPES = [
    'Normal', 'Fire', 'Water', 'Electric', 'Grass', 'Ice',
    'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug',
    'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy'
  ];

  // Defense chart: multiplier when defending type is hit by attacking type
  var CHART = {
    Normal: { Fighting: 2, Ghost: 0 },
    Fire: { Water: 2, Ground: 2, Rock: 2, Fire: 0.5, Grass: 0.5, Ice: 0.5, Bug: 0.5, Steel: 0.5, Fairy: 0.5 },
    Water: { Electric: 2, Grass: 2, Fire: 0.5, Water: 0.5, Ice: 0.5, Steel: 0.5 },
    Electric: { Ground: 2, Electric: 0.5, Flying: 0.5, Steel: 0.5 },
    Grass: { Fire: 2, Ice: 2, Poison: 2, Flying: 2, Bug: 2, Water: 0.5, Electric: 0.5, Grass: 0.5, Ground: 0.5 },
    Ice: { Fire: 2, Fighting: 2, Rock: 2, Steel: 2, Ice: 0.5 },
    Fighting: { Flying: 2, Psychic: 2, Fairy: 2, Bug: 0.5, Rock: 0.5, Dark: 0.5 },
    Poison: { Ground: 2, Psychic: 2, Grass: 0.5, Fighting: 0.5, Poison: 0.5, Bug: 0.5, Fairy: 0.5 },
    Ground: { Water: 2, Grass: 2, Ice: 2, Poison: 0.5, Rock: 0.5, Electric: 0 },
    Flying: { Electric: 2, Ice: 2, Rock: 2, Grass: 0.5, Fighting: 0.5, Bug: 0.5, Ground: 0 },
    Psychic: { Bug: 2, Ghost: 2, Dark: 2, Fighting: 0.5, Psychic: 0.5 },
    Bug: { Fire: 2, Flying: 2, Rock: 2, Grass: 0.5, Fighting: 0.5, Ground: 0.5 },
    Rock: { Water: 2, Grass: 2, Fighting: 2, Ground: 2, Steel: 2, Normal: 0.5, Fire: 0.5, Poison: 0.5, Flying: 0.5 },
    Ghost: { Ghost: 2, Dark: 2, Poison: 0.5, Bug: 0.5, Normal: 0, Fighting: 0 },
    Dragon: { Ice: 2, Dragon: 2, Fairy: 2, Fire: 0.5, Water: 0.5, Electric: 0.5, Grass: 0.5 },
    Dark: { Fighting: 2, Bug: 2, Fairy: 2, Ghost: 0.5, Dark: 0.5, Psychic: 0 },
    Steel: { Fire: 2, Fighting: 2, Ground: 2, Normal: 0.5, Grass: 0.5, Ice: 0.5, Flying: 0.5, Psychic: 0.5, Bug: 0.5, Rock: 0.5, Dragon: 0.5, Steel: 0.5, Fairy: 0.5, Poison: 0 },
    Fairy: { Poison: 2, Steel: 2, Fighting: 0.5, Bug: 0.5, Dark: 0.5, Dragon: 0 }
  };

  function safeSelectValue(select, val) {
    if (!select || val == null) return false;
    var s = String(val);
    for (var i = 0; i < select.options.length; i++) {
      if (select.options[i].value === s) {
        select.selectedIndex = i;
        return true;
      }
    }
    return false;
  }

  function updateQueryParams(paramsObj) {
    if (!window.history || !window.history.replaceState) return;
    var url = new URL(window.location.href);
    var keys = Object.keys(paramsObj);
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      var v = paramsObj[k];
      if (v === null || v === undefined || v === '' || v === 'all') {
        url.searchParams.delete(k);
      } else {
        url.searchParams.set(k, String(v));
      }
    }
    try {
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (_) {}
  }

  function copyShareLink(btn, statusEl) {
    var href = window.location.href;
    function done(ok) {
      if (statusEl) {
        statusEl.textContent = ok ? 'Share link copied.' : 'Copy manually from the address bar.';
      }
      if (btn) {
        var orig = btn.getAttribute('data-label') || 'Copy Share Link';
        btn.textContent = ok ? 'Copied link' : 'Copy manually';
        window.setTimeout(function () { btn.textContent = orig; }, 2200);
      }
    }
    function fallback() {
      try {
        var ta = document.createElement('textarea');
        ta.value = href;
        ta.setAttribute('readonly', '');
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand('copy') === true;
        document.body.removeChild(ta);
        done(ok);
      } catch (_) {
        done(false);
      }
    }
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        var p = navigator.clipboard.writeText(href);
        if (p && typeof p.then === 'function') {
          p.then(function () { done(true); }, function () { fallback(); });
        } else {
          fallback();
        }
      } catch (_) {
        fallback();
      }
    } else {
      fallback();
    }
  }

  function clearEl(el) {
    while (el && el.firstChild) el.removeChild(el.firstChild);
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function calcDefense(types) {
    var weak4 = [], weak2 = [], resist = [], immune = [];
    for (var i = 0; i < TYPES.length; i++) {
      var atk = TYPES[i];
      var mult = 1;
      for (var j = 0; j < types.length; j++) {
        var def = types[j];
        var m = (CHART[def] && CHART[def][atk] !== undefined) ? CHART[def][atk] : 1;
        mult *= m;
      }
      if (mult === 0) immune.push(atk);
      else if (mult >= 4) weak4.push(atk);
      else if (mult > 1) weak2.push(atk);
      else if (mult < 1) resist.push(atk);
    }
    return { weak4: weak4, weak2: weak2, resist: resist, immune: immune };
  }

  function fuseName(n1, n2) {
    var a = n1.replace(/^(Primal|Mega)\s+/i, '');
    var b = n2.replace(/^(Primal|Mega)\s+/i, '');
    var p1 = a.slice(0, Math.max(3, Math.ceil(a.length / 2)));
    var p2 = b.slice(Math.floor(b.length / 2));
    return p1 + p2.toLowerCase();
  }

  function initFusionCalculator() {
    var root = document.getElementById('pr-fusion-tool');
    var dataNode = document.getElementById('pr-fusion-data');
    if (!root || !dataNode) return;
    var payload;
    try { payload = JSON.parse(dataNode.textContent); } catch (_) { return; }

    var roster = payload.roster || [];
    var presets = payload.presets || [];
    var bySlug = {};
    for (var i = 0; i < roster.length; i++) bySlug[roster[i].slug] = roster[i];
    var presetById = {};
    for (var j = 0; j < presets.length; j++) presetById[presets[j].id] = presets[j];

    var sel1 = document.getElementById('pr-fuse-p1');
    var sel2 = document.getElementById('pr-fuse-p2');
    var swapBtn = document.getElementById('pr-fuse-swap');
    var copyBtn = document.getElementById('pr-fuse-copy');
    var statusEl = document.getElementById('pr-fuse-status');
    var out = document.getElementById('pr-fuse-result');
    var presetBtns = root.querySelectorAll('[data-fusion-preset]');

    if (!sel1 || !sel2 || !out) return;

    function render(syncUrl, activePresetId) {
      var a = bySlug[sel1.value] || roster[0];
      var b = bySlug[sel2.value] || roster[1];
      if (!a || !b) return;

      if (syncUrl) {
        if (activePresetId) {
          updateQueryParams({ preset: activePresetId, p1: null, p2: null });
        } else {
          updateQueryParams({ preset: null, p1: a.slug, p2: b.slug });
        }
      }

      for (var k = 0; k < presetBtns.length; k++) {
        var pid = presetBtns[k].getAttribute('data-fusion-preset');
        var pr = presetById[pid];
        var match = pr && pr.p1 === a.slug && pr.p2 === b.slug;
        presetBtns[k].setAttribute('aria-pressed', match ? 'true' : 'false');
      }

      clearEl(out);

      // Guard: same roster entry selected
      if (a.slug === b.slug) {
        out.appendChild(el('p', 'pr-warn', 'Same roster entry selected: pick two distinct Pokémon entries to preview fusion inheritance (in-game you cannot splice the same individual Pokémon with itself).'));
        if (statusEl) {
          statusEl.textContent = 'Select two distinct Pokémon entries to calculate fusion stats and defenses.';
        }
        return;
      }

      // Official v1.12.3.1 2-tier type fallback (src/field/pokemon.ts):
      // Primary from 1st; Secondary from 2nd's type2 (or type1 if mono-type);
      // if duplicate of 1st's type1, try 2nd's type1; if still duplicate, keep 1st's type2.
      var t1 = a.types[0];
      var t2 = b.types.length > 1 ? b.types[1] : b.types[0];
      if (t2 === t1) t2 = b.types[0];
      if (t2 === t1) t2 = a.types.length > 1 ? a.types[1] : null;
      var fusedTypes = (t2 && t2 !== t1) ? [t1, t2] : [t1];
      var def = calcDefense(fusedTypes);

      // Header row with sprites + fused name + types
      var head = el('div', 'pr-fuse-head');
      if (a.sprite) {
        var im1 = document.createElement('img');
        im1.src = '/assets/pokerogue/' + a.sprite;
        im1.alt = '';
        im1.width = 56;
        im1.height = 56;
        im1.className = 'pr-mini-sprite';
        head.appendChild(im1);
      }
      head.appendChild(el('span', 'pr-fuse-plus', '+'));
      if (b.sprite) {
        var im2 = document.createElement('img');
        im2.src = '/assets/pokerogue/' + b.sprite;
        im2.alt = '';
        im2.width = 56;
        im2.height = 56;
        im2.className = 'pr-mini-sprite';
        head.appendChild(im2);
      }
      var titleBox = el('div', 'pr-fuse-title');
      titleBox.appendChild(el('strong', null, fuseName(a.name, b.name) + ' (' + a.name + ' + ' + b.name + ')'));
      titleBox.appendChild(el('span', 'pr-type-line', 'Fused Type: ' + fusedTypes.join(' / ')));
      head.appendChild(titleBox);
      out.appendChild(head);

      // Matching preset note if any
      for (var p = 0; p < presets.length; p++) {
        if (presets[p].p1 === a.slug && presets[p].p2 === b.slug) {
          out.appendChild(el('p', 'pr-preset-note', presets[p].note));
          break;
        }
      }

      // Key inheritance grid
      var grid = el('div', 'pr-fuse-grid');
      var cards = [
        ['Active Passive (from 1st, if unlocked)', a.passive || '—'],
        ['Active Main Ability (from 2nd, replaces 1st)', b.ability || '—'],
        ['Level, IVs & Nature', 'Kept from 1st (' + a.name + ')'],
        ['Moves & Shiny Luck', 'Combined move pools + Luck adds together (cap 14)']
      ];
      for (var c = 0; c < cards.length; c++) {
        var cell = el('div', 'pr-fuse-cell');
        cell.appendChild(el('span', 'pr-cell-k', cards[c][0]));
        cell.appendChild(el('strong', 'pr-cell-v', cards[c][1]));
        grid.appendChild(cell);
      }
      out.appendChild(grid);

      // Averaged stats table
      var labels = ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe'];
      var tw = el('div', 'table-wrap');
      var tbl = document.createElement('table');
      var thead = document.createElement('thead');
      var htr = document.createElement('tr');
      ['Stat', '1st (' + a.name + ')', '2nd (' + b.name + ')', 'Fused (Avg)', 'Change vs 1st'].forEach(function (h) {
        htr.appendChild(el('th', null, h));
      });
      thead.appendChild(htr);
      tbl.appendChild(thead);
      var tbody = document.createElement('tbody');
      var bst1 = 0, bst2 = 0, bstF = 0;
      for (var s = 0; s < 6; s++) {
        var v1 = a.stats[s], v2 = b.stats[s];
        var vf = Math.ceil((v1 + v2) / 2);
        bst1 += v1; bst2 += v2; bstF += vf;
        var diff = vf - v1;
        var tr = document.createElement('tr');
        tr.appendChild(el('td', null, labels[s]));
        tr.appendChild(el('td', null, v1));
        tr.appendChild(el('td', null, v2));
        tr.appendChild(el('td', null, vf));
        tr.appendChild(el('td', null, (diff >= 0 ? '+' : '') + diff));
        tbody.appendChild(tr);
      }
      var trB = document.createElement('tr');
      trB.appendChild(el('td', null, 'BST Total'));
      trB.appendChild(el('td', null, bst1));
      trB.appendChild(el('td', null, bst2));
      trB.appendChild(el('td', null, bstF));
      var dB = bstF - bst1;
      trB.appendChild(el('td', null, (dB >= 0 ? '+' : '') + dB));
      tbody.appendChild(trB);
      tbl.appendChild(tbody);
      tw.appendChild(tbl);
      out.appendChild(tw);

      // Defensive matchup summary (with Wave 200 Eternatus check)
      var defBox = el('div', 'pr-def-box');
      defBox.appendChild(el('p', null, '4× Weak: ' + (def.weak4.length ? def.weak4.join(', ') : 'None') + ' · 2× Weak: ' + (def.weak2.length ? def.weak2.join(', ') : 'None')));
      defBox.appendChild(el('p', null, 'Immune: ' + (def.immune.length ? def.immune.join(', ') : 'None') + ' · Resists: ' + (def.resist.length ? def.resist.join(', ') : 'None')));
      var eterNote = [];
      if (def.immune.indexOf('Dragon') !== -1) eterNote.push('Immune to Eternatus Dragon moves');
      if (def.immune.indexOf('Poison') !== -1) eterNote.push('Immune to Poison');
      if (b.ability && b.ability.indexOf('Well-Baked Body') !== -1) eterNote.push('Well-Baked Body absorbs Flamethrower (+2 Def)');
      if (b.ability && b.ability.indexOf('Wonder Guard') !== -1) eterNote.push('Wonder Guard blocks all non-super-effective hits');
      if (eterNote.length) {
        defBox.appendChild(el('p', 'pr-boss-tag', 'Boss Matchup Highlight: ' + eterNote.join(' · ')));
      }
      out.appendChild(defBox);

      if (statusEl) {
        statusEl.textContent = 'Calculated fusion: ' + a.name + ' (1st) + ' + b.name + ' (2nd) -> ' + fusedTypes.join('/') + ', BST ' + bstF + '.';
      }
    }

    // Read URL params safely
    var qs = new URLSearchParams(window.location.search);
    var pParam = qs.get('preset');
    var p1Param = qs.get('p1');
    var p2Param = qs.get('p2');
    var initialPreset = null;
    if (pParam && presetById[pParam]) {
      safeSelectValue(sel1, presetById[pParam].p1);
      safeSelectValue(sel2, presetById[pParam].p2);
      initialPreset = pParam;
    } else {
      if (p1Param) safeSelectValue(sel1, p1Param);
      if (p2Param) safeSelectValue(sel2, p2Param);
    }

    sel1.addEventListener('change', function () { render(true, null); });
    sel2.addEventListener('change', function () { render(true, null); });
    if (swapBtn) {
      swapBtn.addEventListener('click', function () {
        var tmp = sel1.value;
        safeSelectValue(sel1, sel2.value);
        safeSelectValue(sel2, tmp);
        render(true, null);
      });
    }
    if (copyBtn) {
      copyBtn.addEventListener('click', function () { copyShareLink(copyBtn, statusEl); });
    }
    for (var m = 0; m < presetBtns.length; m++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var pid = btn.getAttribute('data-fusion-preset');
          var pr = presetById[pid];
          if (!pr) return;
          safeSelectValue(sel1, pr.p1);
          safeSelectValue(sel2, pr.p2);
          render(true, pid);
        });
      })(presetBtns[m]);
    }
    render(false, initialPreset);
  }

  function initBiomePlanner() {
    var root = document.getElementById('pr-biome-tool');
    var dataNode = document.getElementById('pr-biome-data');
    if (!root || !dataNode) return;
    var biomes;
    try { biomes = JSON.parse(dataNode.textContent); } catch (_) { return; }

    var bySlug = {};
    var incoming = {};
    for (var i = 0; i < biomes.length; i++) {
      bySlug[biomes[i].slug] = biomes[i];
      incoming[biomes[i].slug] = [];
    }
    for (var j = 0; j < biomes.length; j++) {
      var src = biomes[j];
      var links = src.links || [];
      for (var k = 0; k < links.length; k++) {
        if (incoming[links[k].slug]) {
          incoming[links[k].slug].push(src.biome + ' (' + links[k].chance + '%)');
        }
      }
    }

    var fromSel = document.getElementById('pr-biome-from');
    var toSel = document.getElementById('pr-biome-to');
    var filterInput = document.getElementById('pr-biome-search');
    var copyBtn = document.getElementById('pr-biome-copy');
    var resetBtn = document.getElementById('pr-biome-reset');
    var routeOut = document.getElementById('pr-biome-route');
    var countEl = document.getElementById('pr-biome-count');
    var table = document.getElementById('pr-biome-table');
    var emptyRow = document.getElementById('pr-biome-empty');
    var quickBtns = root.querySelectorAll('[data-biome-route]');

    function findShortestPath(startSlug, goalSlug) {
      if (startSlug === goalSlug) return [{ slug: startSlug, chance: 100 }];
      var queue = [[{ slug: startSlug, chance: 100 }]];
      var visited = {};
      visited[startSlug] = true;
      while (queue.length) {
        var path = queue.shift();
        var last = path[path.length - 1].slug;
        var node = bySlug[last];
        if (!node) continue;
        var edges = node.links || [];
        for (var e = 0; e < edges.length; e++) {
          var nxt = edges[e].slug;
          if (nxt === goalSlug) {
            return path.concat([{ slug: nxt, chance: edges[e].chance }]);
          }
          if (!visited[nxt]) {
            visited[nxt] = true;
            queue.push(path.concat([{ slug: nxt, chance: edges[e].chance }]));
          }
        }
      }
      return null;
    }

    var exactSlug = null;

    function updateRoute(syncUrl) {
      if (!fromSel || !toSel || !routeOut) return;
      var f = fromSel.value;
      var t = toSel.value;
      clearEl(routeOut);
      if (f && t) {
        if (t === 'end') {
          routeOut.appendChild(el('p', null, 'Classic Mode forces every run into the End biome at Wave 191 regardless of your current biome. No Map route is needed to reach End.'));
        } else {
          var path = findShortestPath(f, t);
          if (!path) {
            routeOut.appendChild(el('p', null, 'No direct Map path from ' + bySlug[f].biome + ' to ' + bySlug[t].biome + '.'));
          } else {
            var steps = [];
            var prob = 1;
            for (var p = 0; p < path.length; p++) {
              var bname = bySlug[path[p].slug].biome;
              if (p === 0) steps.push(bname);
              else {
                steps.push(bname + ' (' + path[p].chance + '%)');
                prob *= (path[p].chance / 100);
              }
            }
            var hops = path.length - 1;
            var optNote = prob < 1 ? (' · ~' + Math.round(prob * 100) + '% approx. combined optional-exit chance') : ' · all transitions 100% with Map';
            routeOut.appendChild(el('strong', null, 'Shortest Map Route (' + hops + ' transition' + (hops === 1 ? '' : 's') + optNote + '):'));
            routeOut.appendChild(el('p', 'pr-route-steps', steps.join(' → ')));
            var dest = bySlug[t];
            if (dest && dest.notable_bosses && dest.notable_bosses.length) {
              routeOut.appendChild(el('p', 'pr-route-meta', 'Notable ' + dest.biome + ' rare bosses: ' + dest.notable_bosses.join(', ') + '.'));
            }
            if (incoming[t] && incoming[t].length) {
              routeOut.appendChild(el('p', 'pr-route-meta', 'All entrances into ' + dest.biome + ': ' + incoming[t].join(', ') + '.'));
            }
          }
        }
      }
      if (syncUrl) {
        updateQueryParams({
          from: f || null,
          to: t || null,
          biome: exactSlug || null,
          q: (!exactSlug && filterInput && filterInput.value.trim()) ? filterInput.value.trim() : null
        });
      }
    }

    function applyFilter(syncUrl) {
      if (!table) return;
      var q = filterInput ? filterInput.value.trim().toLowerCase() : '';
      var rows = table.querySelectorAll('tbody tr[data-slug]');
      var visible = 0;
      for (var r = 0; r < rows.length; r++) {
        var row = rows[r];
        var slug = row.getAttribute('data-slug') || '';
        var cells = row.querySelectorAll('td');
        var parts = [];
        for (var c = 0; c < cells.length; c++) parts.push(cells[c].textContent.trim());
        var hay = parts.join(' ').toLowerCase();
        var show = exactSlug ? (slug === exactSlug) : (!q || hay.indexOf(q) !== -1);
        row.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + visible + ' of ' + rows.length + ' biomes' + (exactSlug && bySlug[exactSlug] ? ' (focused: ' + bySlug[exactSlug].biome + ')' : '') + '.';
      }
      if (syncUrl) updateRoute(true);
    }

    var qs = new URLSearchParams(window.location.search);
    var bParam = qs.get('biome');
    var fromParam = qs.get('from');
    var toParam = qs.get('to');
    var qParam = qs.get('q');

    if (fromParam) safeSelectValue(fromSel, fromParam);
    if (toParam) safeSelectValue(toSel, toParam);
    if (bParam && bySlug[bParam]) {
      exactSlug = bParam;
      if (toSel) safeSelectValue(toSel, bParam);
      if (filterInput) filterInput.value = bySlug[bParam].biome;
    } else if (qParam && filterInput) {
      filterInput.value = qParam;
    }

    if (fromSel) fromSel.addEventListener('change', function () { updateRoute(true); });
    if (toSel) toSel.addEventListener('change', function () {
      exactSlug = null;
      if (filterInput) filterInput.value = '';
      applyFilter(false);
      updateRoute(true);
    });
    if (filterInput) {
      filterInput.addEventListener('input', function () {
        exactSlug = null;
        applyFilter(true);
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        exactSlug = null;
        if (filterInput) filterInput.value = '';
        safeSelectValue(fromSel, 'town');
        safeSelectValue(toSel, 'space');
        applyFilter(false);
        updateRoute(false);
        updateQueryParams({ from: null, to: null, biome: null, q: null });
      });
    }
    if (copyBtn) {
      copyBtn.addEventListener('click', function () { copyShareLink(copyBtn, countEl); });
    }
    for (var qb = 0; qb < quickBtns.length; qb++) {
      (function (btn) {
        btn.addEventListener('click', function () {
          var pair = (btn.getAttribute('data-biome-route') || '').split(':');
          if (pair.length !== 2) return;
          exactSlug = null;
          safeSelectValue(fromSel, pair[0]);
          safeSelectValue(toSel, pair[1]);
          if (filterInput) filterInput.value = '';
          applyFilter(false);
          updateRoute(true);
        });
      })(quickBtns[qb]);
    }

    updateRoute(false);
    applyFilter(false);
  }

  function initMysteryFilter() {
    var root = document.getElementById('pr-enc-tool');
    var table = document.getElementById('pr-enc-table');
    if (!root || !table) return;

    var searchEl = document.getElementById('pr-enc-search');
    var tierEl = document.getElementById('pr-enc-tier');
    var waveEl = document.getElementById('pr-enc-wave');
    var copyBtn = document.getElementById('pr-enc-copy');
    var resetBtn = document.getElementById('pr-enc-reset');
    var countEl = document.getElementById('pr-enc-count');
    var emptyRow = document.getElementById('pr-enc-empty');
    var exactSlug = null;

    function apply(syncUrl) {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : '';
      var tier = tierEl ? tierEl.value : 'all';
      var waveRaw = waveEl ? waveEl.value.trim() : '';
      var waveNum = waveRaw !== '' && /^\d+$/.test(waveRaw) ? parseInt(waveRaw, 10) : null;
      var rows = table.querySelectorAll('tbody tr[data-slug]');
      var visible = 0;

      for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        var slug = row.getAttribute('data-slug') || '';
        var rTier = row.getAttribute('data-tier') || '';
        var wmin = parseInt(row.getAttribute('data-wmin') || '10', 10);
        var wmax = parseInt(row.getAttribute('data-wmax') || '180', 10);
        var wmod = row.getAttribute('data-wmod') || '';
        var cells = row.querySelectorAll('td');
        var parts = [];
        for (var c = 0; c < cells.length; c++) parts.push(cells[c].textContent.trim());
        var hay = parts.join(' ').toLowerCase();

        var okSlug = exactSlug ? (slug === exactSlug) : true;
        var okQ = exactSlug ? true : (!q || hay.indexOf(q) !== -1);
        var okTier = (tier === 'all' || rTier.toLowerCase() === tier.toLowerCase());
        var okWave = (waveNum === null || (waveNum >= wmin && waveNum <= wmax));
        if (okWave && waveNum !== null && wmod) {
          var allowedMods = wmod.split(',');
          okWave = allowedMods.indexOf(String(waveNum % 10)) !== -1;
        }

        var show = okSlug && okQ && okTier && okWave;
        row.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + visible + ' of ' + rows.length + ' Mystery Encounters' + (waveNum !== null ? ' within Wave ' + waveNum + ' window (also check party/money/item triggers)' : '') + '.';
      }
      if (syncUrl) {
        updateQueryParams({
          event: exactSlug || null,
          tier: tier !== 'all' ? tier : null,
          wave: waveNum !== null ? waveNum : null,
          q: (!exactSlug && q) ? searchEl.value.trim() : null
        });
      }
    }

    var qs = new URLSearchParams(window.location.search);
    var evParam = qs.get('event');
    var tierParam = qs.get('tier');
    var waveParam = qs.get('wave');
    var qParam = qs.get('q');

    if (tierParam) safeSelectValue(tierEl, tierParam);
    if (waveParam && /^\d+$/.test(waveParam) && waveEl) waveEl.value = waveParam;
    if (evParam) {
      var rows = table.querySelectorAll('tbody tr[data-slug]');
      for (var r = 0; r < rows.length; r++) {
        if (rows[r].getAttribute('data-slug') === evParam) {
          exactSlug = evParam;
          if (searchEl) searchEl.value = rows[r].getAttribute('data-title') || evParam;
          break;
        }
      }
    } else if (qParam && searchEl) {
      searchEl.value = qParam;
    }

    if (searchEl) searchEl.addEventListener('input', function () { exactSlug = null; apply(true); });
    if (tierEl) tierEl.addEventListener('change', function () { apply(true); });
    if (waveEl) waveEl.addEventListener('input', function () { apply(true); });
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        exactSlug = null;
        if (searchEl) searchEl.value = '';
        if (waveEl) waveEl.value = '';
        safeSelectValue(tierEl, 'all');
        apply(false);
        updateQueryParams({ event: null, tier: null, wave: null, q: null });
      });
    }
    if (copyBtn) copyBtn.addEventListener('click', function () { copyShareLink(copyBtn, countEl); });

    apply(false);
  }

  function initFormFilter() {
    var root = document.getElementById('pr-form-tool');
    var table = document.getElementById('pr-form-table');
    if (!root || !table) return;

    var searchEl = document.getElementById('pr-form-search');
    var typeEl = document.getElementById('pr-form-type');
    var copyBtn = document.getElementById('pr-form-copy');
    var resetBtn = document.getElementById('pr-form-reset');
    var countEl = document.getElementById('pr-form-count');
    var emptyRow = document.getElementById('pr-form-empty');
    var exactSlug = null;

    function apply(syncUrl) {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : '';
      var ftype = typeEl ? typeEl.value : 'all';
      var rows = table.querySelectorAll('tbody tr[data-slug]');
      var visible = 0;

      for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        var slug = row.getAttribute('data-slug') || '';
        var spSlug = row.getAttribute('data-species-slug') || '';
        var rType = row.getAttribute('data-form-type') || '';
        var cells = row.querySelectorAll('td');
        var parts = [];
        for (var c = 0; c < cells.length; c++) parts.push(cells[c].textContent.trim());
        var hay = parts.join(' ').toLowerCase();

        var okSlug = exactSlug ? (slug === exactSlug || spSlug === exactSlug) : true;
        var okQ = exactSlug ? true : (!q || hay.indexOf(q) !== -1);
        var okType = (ftype === 'all' || rType === ftype);
        var show = okSlug && okQ && okType;
        row.hidden = !show;
        if (show) visible++;
      }
      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + visible + ' of ' + rows.length + ' form-change triggers.';
      }
      if (syncUrl) {
        updateQueryParams({
          type: ftype !== 'all' ? ftype : null,
          species: exactSlug || null,
          q: (!exactSlug && q) ? searchEl.value.trim() : null
        });
      }
    }

    var qs = new URLSearchParams(window.location.search);
    var tParam = qs.get('type');
    var spParam = qs.get('species');
    var qParam = qs.get('q');

    if (tParam) safeSelectValue(typeEl, tParam);
    if (spParam) {
      var spNorm = spParam.toLowerCase();
      var rows = table.querySelectorAll('tbody tr[data-slug]');
      for (var r = 0; r < rows.length; r++) {
        if (rows[r].getAttribute('data-slug') === spNorm || rows[r].getAttribute('data-species-slug') === spNorm) {
          exactSlug = spNorm;
          if (searchEl) searchEl.value = rows[r].getAttribute('data-species') || spParam;
          break;
        }
      }
    } else if (qParam && searchEl) {
      searchEl.value = qParam;
    }

    if (searchEl) searchEl.addEventListener('input', function () { exactSlug = null; apply(true); });
    if (typeEl) typeEl.addEventListener('change', function () { apply(true); });
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        exactSlug = null;
        if (searchEl) searchEl.value = '';
        safeSelectValue(typeEl, 'all');
        apply(false);
        updateQueryParams({ type: null, species: null, q: null });
      });
    }
    if (copyBtn) copyBtn.addEventListener('click', function () { copyShareLink(copyBtn, countEl); });

    apply(false);
  }

  document.addEventListener('DOMContentLoaded', function () {
    initFusionCalculator();
    initBiomePlanner();
    initMysteryFilter();
    initFormFilter();
  });
})();
