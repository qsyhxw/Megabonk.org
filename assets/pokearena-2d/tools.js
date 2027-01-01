/* Poké Arena 2D zero-storage URL-shareable interactive tools (V1.12.0) */
(function () {
  'use strict';

  function copyText(text, statusEl, okMsg) {
    function done(msg) {
      if (statusEl) statusEl.textContent = msg;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () {
        done(okMsg || 'Copied!');
      }).catch(function () {
        fallbackCopy(text, statusEl, okMsg);
      });
    } else {
      fallbackCopy(text, statusEl, okMsg);
    }
  }

  function fallbackCopy(text, statusEl, okMsg) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      if (statusEl) statusEl.textContent = okMsg || 'Copied!';
    } catch (e) {
      if (statusEl) statusEl.textContent = 'Copy manually from the address bar.';
    }
  }

  function syncUrl(params) {
    try {
      var u = new URL(window.location.href);
      u.search = params.toString();
      window.history.replaceState(null, '', u.pathname + (u.search ? u.search : '') + u.hash);
    } catch (e) {}
  }

  /* 1. Generic URL-synced filterable table (pokemon-list, tier-list, boss-challenges) */
  function initFilterTable(root) {
    var searchEl = root.querySelector('[data-pa-search]');
    var selects = Array.prototype.slice.call(root.querySelectorAll('[data-pa-select]'));
    var sortEl = root.querySelector('[data-pa-sort]');
    var countEl = root.querySelector('[data-pa-count]');
    var resetBtn = root.querySelector('[data-pa-reset]');
    var shareBtn = root.querySelector('[data-pa-share]');
    var statusEl = root.querySelector('[data-pa-status]');
    var tbody = root.querySelector('tbody');
    if (!tbody) return;

    var emptyRow = tbody.querySelector('[data-empty-row]');
    var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-row]'));
    var total = rows.length;

    // Hydrate from URL query params
    var qs = new URLSearchParams(window.location.search);
    if (searchEl && qs.get('q')) searchEl.value = qs.get('q');
    selects.forEach(function (sel) {
      var key = sel.getAttribute('data-pa-select');
      var val = qs.get(key);
      if (val) {
        var opt = Array.prototype.slice.call(sel.options).find(function (o) {
          return o.value.toLowerCase() === val.toLowerCase();
        });
        if (opt) sel.value = opt.value;
      }
    });
    if (sortEl && qs.get('sort')) {
      var sopt = Array.prototype.slice.call(sortEl.options).find(function (o) {
        return o.value === qs.get('sort');
      });
      if (sopt) sortEl.value = sopt.value;
    }

    function apply(pushUrl) {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : '';
      var active = {};
      selects.forEach(function (sel) {
        active[sel.getAttribute('data-pa-select')] = sel.value;
      });

      var visible = [];
      rows.forEach(function (tr) {
        var ok = true;
        if (q) {
          var hay = (tr.getAttribute('data-search') || tr.textContent || '').toLowerCase();
          if (hay.indexOf(q) === -1) ok = false;
        }
        if (ok) {
          Object.keys(active).forEach(function (k) {
            var v = active[k];
            if (!v || v === 'all') return;
            var attr = (tr.getAttribute('data-' + k) || '').toLowerCase();
            if (k === 'type') {
              var parts = attr.split(',');
              if (parts.indexOf(v.toLowerCase()) === -1) ok = false;
            } else if (attr !== v.toLowerCase()) {
              ok = false;
            }
          });
        }
        tr.hidden = !ok;
        if (ok) visible.push(tr);
      });

      if (sortEl && sortEl.value) {
        var sp = sortEl.value.split(':');
        var field = sp[0];
        var dir = sp[1] === 'asc' ? 1 : -1;
        visible.sort(function (a, b) {
          var av = a.getAttribute('data-' + field) || '';
          var bv = b.getAttribute('data-' + field) || '';
          var an = parseFloat(av);
          var bn = parseFloat(bv);
          if (!isNaN(an) && !isNaN(bn)) return (an - bn) * dir;
          return av.localeCompare(bv) * dir;
        });
        visible.forEach(function (tr) { tbody.appendChild(tr); });
        if (emptyRow) tbody.appendChild(emptyRow);
      }

      if (emptyRow) emptyRow.hidden = visible.length > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + visible.length + ' of ' + total + ' entries';
      }

      if (pushUrl) {
        var p = new URLSearchParams();
        if (q) p.set('q', q);
        selects.forEach(function (sel) {
          var k = sel.getAttribute('data-pa-select');
          if (sel.value && sel.value !== 'all') p.set(k, sel.value);
        });
        if (sortEl && sortEl.value && sortEl.value !== sortEl.options[0].value) {
          p.set('sort', sortEl.value);
        }
        syncUrl(p);
      }
    }

    if (searchEl) searchEl.addEventListener('input', function () { apply(true); });
    selects.forEach(function (sel) {
      sel.addEventListener('change', function () { apply(true); });
    });
    if (sortEl) sortEl.addEventListener('change', function () { apply(true); });
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        if (searchEl) searchEl.value = '';
        selects.forEach(function (sel) { sel.value = 'all'; });
        if (sortEl) sortEl.selectedIndex = 0;
        if (statusEl) statusEl.textContent = '';
        apply(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        apply(true);
        copyText(window.location.href, statusEl, 'Filter link copied to clipboard.');
      });
    }

    apply(false);
  }

  /* 2. Interactive Team Builder, 1v1 Matchup Compare & Infinite Tower Item Calculator */
  function initTeamBuilder(root) {
    var dataEl = document.getElementById('pa-roster-data');
    if (!dataEl) return;
    var DATA;
    try { DATA = JSON.parse(dataEl.textContent); } catch (e) { return; }

    var roster = DATA.roster || [];
    var items = DATA.tower_items || [];
    var caps = DATA.tower_caps || {};
    var typeChart = DATA.type_chart || {};
    var byId = {};
    roster.forEach(function (r) { byId[r.id] = r; });
    var itemById = {};
    items.forEach(function (it) { itemById[it.id] = it; });

    var p1Sel = document.getElementById('tb-p1');
    var p2Sel = document.getElementById('tb-p2');
    var stageSel = document.getElementById('tb-stage');
    var megaChk = document.getElementById('tb-mega');
    var surgeChk = document.getElementById('tb-surge');
    var t1Sel = document.getElementById('tb-t1');
    var t2Sel = document.getElementById('tb-t2');
    var t3Sel = document.getElementById('tb-t3');
    var i1Sel = document.getElementById('tb-i1');
    var i2Sel = document.getElementById('tb-i2');
    var i3Sel = document.getElementById('tb-i3');
    var outCompare = document.getElementById('tb-compare-out');
    var outSummary = document.getElementById('tb-summary-out');
    var shareBtn = document.getElementById('tb-share');
    var copyBtn = document.getElementById('tb-copy');
    var resetBtn = document.getElementById('tb-reset');
    var statusEl = document.getElementById('tb-status');
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll('[data-preset]'));

    var PRESETS = {
      'arceus-tower': { p1: 'arceus', p2: 'mewtwo', stage: 'final', mega: false, surge: true, team: ['arceus', 'mewtwo', 'rayquaza'], items: ['shellbell', 'bigroot', 'focussash'], label: 'Arceus Immortal Tower Sustain' },
      'mewtwo-mega': { p1: 'mewtwo', p2: 'arceus', stage: 'final', mega: true, surge: true, team: ['mewtwo', 'riolu', 'groudon'], items: ['quickclaw', 'metronome', 'focussash'], label: 'Mega Mewtwo Y Psystrike Burst' },
      'rayquaza-mega': { p1: 'rayquaza', p2: 'groudon', stage: 'final', mega: true, surge: true, team: ['rayquaza', 'kyogre', 'arceus'], items: ['choiceband', 'shellbell', 'focussash'], label: 'Mega Rayquaza Co-op & Boss Breaker' },
      'triple-mega': { p1: 'charmander', p2: 'gastly', stage: 'final', mega: true, surge: false, team: ['charmander', 'mewtwo', 'riolu'], items: ['luckyegg', 'muscleband', 'leftovers'], label: 'Draft 3v3 Balanced Triple Mega' },
      'starter-league': { p1: 'charmander', p2: 'squirtle', stage: 'final', mega: true, surge: false, team: ['charmander', 'squirtle', 'bulbasaur'], items: ['luckyegg', 'oran', 'muscleband'], label: 'Starter League Clear Core' },
      'boss-burst': { p1: 'riolu', p2: 'arceus', stage: 'final', mega: true, surge: true, team: ['riolu', 'groudon', 'rayquaza'], items: ['choiceband', 'lifeorb', 'focussash'], label: 'Max ATK Boss Burst (2x Raid Window)' },
      'gengar-control': { p1: 'gastly', p2: 'darkrai', stage: 'final', mega: true, surge: false, team: ['gastly', 'darkrai', 'jirachi'], items: ['quickclaw', 'metronome', 'shellbell'], label: 'Mega Gengar / Darkrai Control' },
      'primal-duo': { p1: 'groudon', p2: 'kyogre', stage: 'final', mega: true, surge: true, team: ['groudon', 'kyogre', 'rayquaza'], items: ['assaultvest', 'shellbell', 'leftovers'], label: 'Weather Trio Primal Clash' }
    };

    function getStats(f, stageMode, useMega, useSurge, selectedItems) {
      var st = stageMode === 'base' ? f.stages[0] : f.stages[f.stages.length - 1];
      var hp = st.hp * 1.8;
      var atk = st.atk;
      var def = st.def;
      var spd = st.spd;
      var formName = st.name;
      var types = (st.types && st.types.length ? st.types : f.types).slice();
      var moves = stageMode === 'base' ? f.moves : f.final_moves;

      var megaActive = !!(useMega && stageMode === 'final' && f.mega);
      if (megaActive) {
        formName = f.mega.name;
        atk += f.mega.atk_bonus || 0;
        def += f.mega.def_bonus || 0;
        spd += f.mega.spd_bonus || 0;
        if (f.mega.types && f.mega.types.length) types = f.mega.types.slice();
        if (f.mega.moves) moves = f.mega.moves;
      }

      // Apply Infinite Tower items (only to P1 when items passed)
      var atkMult = 1, defMult = 1, hpMult = 1, spdMult = 1, cdMult = 1, regen = 0, lifesteal = 0, expBonus = 0, ultBonus = 0;
      var notes = [];
      (selectedItems || []).forEach(function (iid) {
        var it = itemById[iid];
        if (!it || !it.effects) return;
        var ef = it.effects;
        if (ef.atk) atkMult *= ef.atk;
        if (ef.def) defMult *= ef.def;
        if (ef.hp) hpMult *= ef.hp;
        if (ef.vel) spdMult *= ef.vel;
        if (ef.cd) cdMult *= ef.cd;
        if (ef.regen) regen += ef.regen;
        if (ef.roba) lifesteal += ef.roba;
        if (ef.exp) expBonus += ef.exp;
        if (ef.ulti) ultBonus += ef.ulti;
        if (ef.evio && stageMode === 'base') { hpMult *= ef.evio; defMult *= ef.evio; }
        if (ef.aguante) notes.push('Focus Sash: survives 1 lethal hit at 1 HP');
        if (ef.baya) notes.push(it.name + ': heals ' + Math.round(ef.baya.cura * 100) + '% under ' + Math.round(ef.baya.bajo * 100) + '% HP');
        if (ef.curas) notes.push('Big Root: +' + Math.round(ef.curas * 100) + '% healing strength');
        if (ef.coste) notes.push('Life Orb recoil: -0.6% HP per hit landed');
      });

      function clamp(val, range) {
        if (!range || !range.length) return val;
        return Math.max(range[0], Math.min(range[1], val));
      }
      atkMult = clamp(atkMult, caps.atk);
      defMult = clamp(defMult, caps.def);
      hpMult = clamp(hpMult, caps.hp);
      spdMult = clamp(spdMult, caps.vel);
      cdMult = clamp(cdMult, caps.cd);
      if (caps.regen) regen = Math.min(regen, caps.regen);
      if (caps.roba) lifesteal = Math.min(lifesteal, caps.roba);

      if (useSurge) atkMult *= 1.3;

      return {
        id: f.id,
        formName: formName,
        role: f.role,
        types: types,
        hp: Math.round(hp * hpMult),
        spd: Math.round(spd * spdMult),
        atk: +(atk * atkMult).toFixed(2),
        def: +(def * defMult).toFixed(2),
        cdMult: +cdMult.toFixed(2),
        regenPct: +(regen * 100).toFixed(2),
        lifestealPct: Math.round(lifesteal * 100),
        expPct: Math.round(expBonus * 100),
        ultPct: Math.round(ultBonus * 100),
        startEnergy: f.role === 'Physical' ? 60 : 30,
        hasMega: !!f.mega,
        moves: moves || {},
        notes: notes,
        guideUrl: f.guide_url || ''
      };
    }

    function typeMult(atkTypes, defTypes) {
      var best = null;
      (atkTypes || []).forEach(function (at) {
        var row = typeChart[at] || {};
        var m = 1;
        (defTypes || []).forEach(function (dt) {
          var v = row[dt];
          if (typeof v === 'number') m *= v;
        });
        if (best === null || m > best) best = m;
      });
      return best === null ? 1 : +best.toFixed(2);
    }

    function esc(s) {
      return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function barPct(val, max) {
      return Math.max(8, Math.min(100, Math.round((val / max) * 100)));
    }

    function moveTableHtml(st) {
      var order = [['lmb', 'LMB'], ['rmb', 'RMB'], ['esp', 'Space'], ['q', 'Q'], ['e', 'E (Ult)']];
      var rows = order.map(function (pair) {
        var mv = st.moves[pair[0]];
        if (!mv) return '';
        var dmg = mv.dmg != null ? (mv.hits > 1 ? mv.dmg + ' × ' + mv.hits : mv.dmg) : 'Utility';
        var cd = mv.cd != null ? +(mv.cd * st.cdMult).toFixed(2) + 's' : '—';
        return '<tr><td><kbd>' + pair[1] + '</kbd></td><td><strong>' + esc(mv.name) + '</strong></td><td>' + esc(mv.type || '—') + '</td><td>' + esc(dmg) + '</td><td>' + esc(cd) + '</td></tr>';
      }).join('');
      return '<div class="pa-table-wrap"><table class="pa-table"><thead><tr><th>Key</th><th>Move</th><th>Type</th><th>Base Dmg</th><th>CD</th></tr></thead><tbody>' + rows + '</tbody></table></div>';
    }

    function render(pushUrl) {
      var f1 = byId[p1Sel.value] || roster[0];
      var f2 = byId[p2Sel.value] || roster[1];
      var stageMode = stageSel.value;
      if (stageMode === 'base') {
        megaChk.disabled = true;
      } else {
        megaChk.disabled = false;
      }
      var useMega = stageMode === 'final' && megaChk.checked;
      var useSurge = surgeChk.checked;
      var rawSlots = [i1Sel.value, i2Sel.value, i3Sel.value];
      var selItems = rawSlots.filter(Boolean);
      var teamIds = [t1Sel.value, t2Sel.value, t3Sel.value].filter(Boolean);

      var s1 = getStats(f1, stageMode, useMega, useSurge, selItems);
      var s2 = getStats(f2, stageMode, useMega, useSurge, []);

      var m12 = typeMult(s1.types, s2.types);
      var m21 = typeMult(s2.types, s1.types);

      var cardHtml = '<div class="pa-vs-grid">' +
        [s1, s2].map(function (st, idx) {
          var cls = idx === 1 ? ' pa-bar-p2' : '';
          var extra = idx === 0 && selItems.length ? ' · +' + selItems.length + ' Tower items' : '';
          var gLink = st.guideUrl ? ' · <a href="' + esc(st.guideUrl) + '">Full guide →</a>' : '';
          return '<div class="pa-fighter-box">' +
            '<strong>' + esc(st.formName) + '</strong><br>' +
            '<small><span class="pa-role pa-role-' + esc(st.role.toLowerCase()) + '">' + esc(st.role) + '</span> ' + esc(st.types.join(' / ')) + extra + gLink + '</small>' +
            '<div class="pa-stat-row"><span>In-Game HP</span><div class="pa-bar' + cls + '"><i style="width:' + barPct(st.hp, 260) + '%"></i></div><span>' + st.hp + '</span></div>' +
            '<div class="pa-stat-row"><span>Attack</span><div class="pa-bar' + cls + '"><i style="width:' + barPct(st.atk, 2.5) + '%"></i></div><span>' + st.atk + 'x</span></div>' +
            '<div class="pa-stat-row"><span>Defense</span><div class="pa-bar' + cls + '"><i style="width:' + barPct(st.def, 2.5) + '%"></i></div><span>' + st.def + 'x</span></div>' +
            '<div class="pa-stat-row"><span>Speed</span><div class="pa-bar' + cls + '"><i style="width:' + barPct(st.spd, 200) + '%"></i></div><span>' + st.spd + '</span></div>' +
            '<small>Start Energy: <strong>' + st.startEnergy + '</strong> · CD Scale: <strong>' + st.cdMult + 'x</strong></small>' +
          '</div>';
        }).join('') +
      '</div>' +
      '<h4>' + esc(s1.formName) + ' active moveset</h4>' + moveTableHtml(s1) +
      '<h4>' + esc(s2.formName) + ' active moveset</h4>' + moveTableHtml(s2);

      if (outCompare) outCompare.innerHTML = cardHtml;

      // Draft 3v3 & Tower summary
      var teamObjs = teamIds.map(function (id) { return byId[id]; }).filter(Boolean);
      var roles = {};
      var megaCount = 0;
      var avgSpd = 0;
      teamObjs.forEach(function (t) {
        roles[t.role] = (roles[t.role] || 0) + 1;
        if (t.mega) megaCount += 1;
        avgSpd += t.final_spd;
      });
      if (teamObjs.length) avgSpd = Math.round(avgSpd / teamObjs.length);
      var roleCount = Object.keys(roles).length;
      var roleVerdict = roleCount === 3 ? 'Balanced 3-role Draft (Physical + Hybrid + Ranged)' : (roleCount === 2 ? '2-role coverage — consider adding the missing role for Draft 3v3' : 'Single-role stack — vulnerable to counter-zoning');

      var itemBadges = selItems.length ? selItems.map(function (id) { return itemById[id] ? itemById[id].name : id; }).join(' + ') : 'None (Standard PvP)';
      var notesHtml = s1.notes.length ? '<ul>' + s1.notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul>' : '';

      var sumHtml = '<dl class="keymap">' +
        '<div><dt>1v1 Focus</dt><dd><strong>' + esc(s1.formName) + '</strong> vs <strong>' + esc(s2.formName) + '</strong></dd></div>' +
        '<div><dt>Surge (80+ Energy)</dt><dd>' + (useSurge ? 'Active (+30% ATK applied)' : 'Off (base ATK)') + '</dd></div>' +
        '<div><dt>Raw Type Chart (off by default)</dt><dd>' + esc(s1.formName) + ' ' + m12 + 'x · ' + esc(s2.formName) + ' ' + m21 + 'x</dd></div>' +
        '<div><dt>Draft 3v3 Squad</dt><dd>' + esc(teamObjs.map(function (t) { return t.name; }).join(' / ')) + '</dd></div>' +
        '<div><dt>Role Coverage</dt><dd>' + esc(roleVerdict) + '</dd></div>' +
        '<div><dt>Squad Megas / Avg SPD</dt><dd>' + megaCount + ' Mega-capable · ' + avgSpd + ' SPD</dd></div>' +
        '<div><dt>Tower Items (P1)</dt><dd>' + esc(itemBadges) + '</dd></div>' +
        '<div><dt>Tower Modifiers</dt><dd>Regen ' + s1.regenPct + '%/s · Lifesteal ' + s1.lifestealPct + '% · EXP +' + s1.expPct + '% · Ult +' + s1.ultPct + '%</dd></div>' +
      '</dl>' + notesHtml;

      if (outSummary) outSummary.innerHTML = sumHtml;

      if (pushUrl) {
        var p = new URLSearchParams();
        p.set('p1', f1.id);
        p.set('p2', f2.id);
        p.set('stage', stageMode);
        p.set('mega', megaChk.checked ? '1' : '0');
        p.set('surge', useSurge ? '1' : '0');
        p.set('team', teamIds.join(','));
        p.set('items', selItems.length ? rawSlots.join(',') : 'none');
        syncUrl(p);
      }
    }

    function applyPreset(key) {
      var pr = PRESETS[key];
      if (!pr) return;
      if (byId[pr.p1]) p1Sel.value = pr.p1;
      if (byId[pr.p2]) p2Sel.value = pr.p2;
      stageSel.value = pr.stage || 'final';
      megaChk.checked = !!pr.mega;
      surgeChk.checked = !!pr.surge;
      if (pr.team && pr.team.length === 3) {
        if (byId[pr.team[0]]) t1Sel.value = pr.team[0];
        if (byId[pr.team[1]]) t2Sel.value = pr.team[1];
        if (byId[pr.team[2]]) t3Sel.value = pr.team[2];
      }
      var it = pr.items || [];
      i1Sel.value = it[0] || '';
      i2Sel.value = it[1] || '';
      i3Sel.value = it[2] || '';
      presetBtns.forEach(function (b) {
        b.setAttribute('aria-pressed', b.getAttribute('data-preset') === key ? 'true' : 'false');
      });
      render(true);
    }

    // Hydrate from URL query params (applies preset first, then any explicit param overrides)
    var qs = new URLSearchParams(window.location.search);
    var hasPreset = !!(qs.get('preset') && PRESETS[qs.get('preset')]);
    if (hasPreset) {
      applyPreset(qs.get('preset'));
    }
    if (qs.get('p1') && byId[qs.get('p1')]) p1Sel.value = qs.get('p1');
    if (qs.get('p2') && byId[qs.get('p2')]) p2Sel.value = qs.get('p2');
    if (qs.get('stage') === 'base' || qs.get('stage') === 'final') stageSel.value = qs.get('stage');
    if (qs.has('mega')) {
      megaChk.checked = (qs.get('mega') === '1' || qs.get('mega') === 'true');
    }
    if (qs.has('surge')) {
      surgeChk.checked = (qs.get('surge') === '1' || qs.get('surge') === 'true');
    }
    if (qs.get('team')) {
      var tparts = qs.get('team').split(',');
      if (tparts[0] && byId[tparts[0]]) t1Sel.value = tparts[0];
      if (tparts[1] && byId[tparts[1]]) t2Sel.value = tparts[1];
      if (tparts[2] && byId[tparts[2]]) t3Sel.value = tparts[2];
    }
    if (qs.has('items')) {
      i1Sel.value = '';
      i2Sel.value = '';
      i3Sel.value = '';
      var rawItems = qs.get('items');
      if (rawItems && rawItems !== 'none') {
        var iparts = rawItems.split(',');
        if (iparts[0] && itemById[iparts[0]]) i1Sel.value = iparts[0];
        if (iparts[1] && itemById[iparts[1]]) i2Sel.value = iparts[1];
        if (iparts[2] && itemById[iparts[2]]) i3Sel.value = iparts[2];
      }
    }
    render(hasPreset);

    [p1Sel, p2Sel, stageSel, megaChk, surgeChk, t1Sel, t2Sel, t3Sel, i1Sel, i2Sel, i3Sel].forEach(function (el) {
      if (el) el.addEventListener('change', function () {
        presetBtns.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
        render(true);
      });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyPreset(btn.getAttribute('data-preset'));
        if (statusEl) statusEl.textContent = 'Loaded preset: ' + btn.textContent;
      });
    });

    if (shareBtn) {
      shareBtn.addEventListener('click', function () {
        render(true);
        copyText(window.location.href, statusEl, 'Shareable build link copied.');
      });
    }
    if (copyBtn) {
      copyBtn.addEventListener('click', function () {
        var txt = 'Poké Arena 2D V1.12.0 Build — ' + p1Sel.options[p1Sel.selectedIndex].text +
          ' vs ' + p2Sel.options[p2Sel.selectedIndex].text +
          ' | 3v3 Team: ' + [t1Sel, t2Sel, t3Sel].map(function (s) { return s.options[s.selectedIndex].text; }).join(', ') +
          ' | Tower Items: ' + ([i1Sel, i2Sel, i3Sel].map(function (s) { return s.value ? s.options[s.selectedIndex].text : ''; }).filter(Boolean).join(', ') || 'None') +
          ' | ' + window.location.href;
        copyText(txt, statusEl, 'Build summary copied.');
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        p1Sel.value = 'arceus';
        p2Sel.value = 'mewtwo';
        stageSel.value = 'final';
        megaChk.checked = true;
        surgeChk.checked = false;
        t1Sel.value = 'arceus';
        t2Sel.value = 'mewtwo';
        t3Sel.value = 'rayquaza';
        i1Sel.value = '';
        i2Sel.value = '';
        i3Sel.value = '';
        presetBtns.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
        if (statusEl) statusEl.textContent = 'Reset to default comparison.';
        render(true);
      });
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-pa-filter-table]').forEach(initFilterTable);
    document.querySelectorAll('[data-pa-builder]').forEach(initTeamBuilder);
  });
})();
