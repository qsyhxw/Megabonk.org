'use strict';
(() => {
  const norm = s => String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

  function writeClipboard(text, statusEl, okMsg) {
    const fallback = () => {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try { ok = document.execCommand('copy') === true; } catch { ok = false; }
      document.body.removeChild(ta);
      if (statusEl) statusEl.textContent = ok ? okMsg : ('Copy manually: ' + text);
    };
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        const res = navigator.clipboard.writeText(text);
        if (res && typeof res.then === 'function') {
          res.then(() => { if (statusEl) statusEl.textContent = okMsg; }, fallback);
        } else if (statusEl) {
          statusEl.textContent = okMsg;
        }
      } catch {
        fallback();
      }
    } else {
      fallback();
    }
  }

  function matchOption(selectEl, rawVal) {
    if (!selectEl || !rawVal) return '';
    const want = String(rawVal).trim();
    const wantNorm = norm(want);
    for (let i = 0; i < selectEl.options.length; i++) {
      const v = selectEl.options[i].value;
      if (v === want) return v;
    }
    for (let i = 0; i < selectEl.options.length; i++) {
      const v = selectEl.options[i].value;
      if (v && (v.toLowerCase() === want.toLowerCase() || norm(v) === wantNorm)) return v;
    }
    return '';
  }

  const planner = document.querySelector('[data-planner]');
  if (planner) {
    const data = JSON.parse(document.querySelector('#recipe-data').textContent);
    const byName = new Map(data.map(r => [r.name, r]));
    const target = document.querySelector('#target');
    const version = document.querySelector('#version');
    const owned = [...document.querySelectorAll('.owned')];
    const view = document.querySelector('#view-route');
    const shareBtn = document.querySelector('#share-route');
    const clear = document.querySelector('#clear-route');
    const status = document.querySelector('#route-status');
    const shareStatus = document.querySelector('#share-status');
    const inlineOut = document.querySelector('#inline-route-output');
    const dialog = document.querySelector('#route-dialog');
    const output = document.querySelector('#route-output');
    const original = [...target.options].map(o => ({ value: o.value, text: o.textContent }));
    let opener;

    const node = (tag, text, cls) => {
      const el = document.createElement(tag);
      if (text) el.textContent = text;
      if (cls) el.className = cls;
      return el;
    };

    const renderRouteInto = (container, headingTag) => {
      container.replaceChildren();
      if (!target.value) return;
      const counts = new Map();
      for (const s of owned) if (s.value) counts.set(s.value, (counts.get(s.value) || 0) + 1);
      const missing = new Map();
      const walk = (name, depth = 0) => {
        const li = node('li');
        li.append(node('strong', name));
        if ((counts.get(name) || 0) > 0) {
          counts.set(name, counts.get(name) - 1);
          li.append(node('span', ' — already carried', 'carried'));
          return li;
        }
        const r = byName.get(name);
        if (!r || depth > 12) {
          missing.set(name, (missing.get(name) || 0) + 1);
          li.append(node('span', ' — starting ingredient needed'));
          return li;
        }
        li.append(node('span', ' — ' + r.version + ' recipe'));
        const ul = node('ul');
        r.inputs.forEach(i => ul.append(walk(i, depth + 1)));
        li.append(ul);
        return li;
      };
      const rObj = byName.get(target.value);
      const tree = node('ul', null, 'route-tree');
      tree.append(walk(target.value));
      container.append(node(headingTag, target.value + ' ingredient route'));
      container.append(tree);
      if (rObj && rObj.alternatives && rObj.alternatives.length) {
        container.append(node('p', 'Alternate recipe: ' + rObj.alternatives.map(a => a.join(' + ')).join(' or '), 'meta'));
      }
      container.append(node(headingTag === 'h3' ? 'h4' : 'h3', 'Remaining starting ingredients'));
      if (missing.size) {
        const ul = node('ul');
        for (const [name, count] of missing) ul.append(node('li', name + ' × ' + count));
        container.append(ul);
      } else {
        container.append(node('p', 'No ingredients remain in this plan: the selected target is already marked carried.'));
      }
      container.append(node('p', 'Each carried entry is consumed once by the plan. Upgrade components to Level 3 and choose Evolution at a fusion core.', 'meta'));
    };

    const buildShareUrl = () => {
      const q = new URLSearchParams();
      if (version.value && version.value !== 'All') q.set('set', version.value);
      if (target.value) q.set('target', target.value);
      const carriedVals = owned.map(s => s.value).filter(Boolean);
      if (carriedVals.length) q.set('carried', carriedVals.join(','));
      const base = (window.location.origin && window.location.origin !== 'null')
        ? (window.location.origin + window.location.pathname)
        : 'https://megabonk.org/ball-x-pit/evolutions/';
      const qs = q.toString();
      return qs ? (base + '?' + qs) : base;
    };

    const syncUrl = () => {
      if (window.history && typeof window.history.replaceState === 'function') {
        try {
          const parsed = new URL(buildShareUrl(), window.location.href);
          window.history.replaceState(null, '', parsed.pathname + parsed.search + window.location.hash);
        } catch { /* ignore */ }
      }
    };

    const rebuildTargets = () => {
      const prior = target.value;
      target.replaceChildren();
      for (const o of original) {
        if (!o.value || version.value === 'All' || byName.get(o.value)?.version === version.value) {
          const el = node('option', o.text);
          el.value = o.value;
          target.append(el);
        }
      }
      if ([...target.options].some(o => o.value === prior)) target.value = prior;
    };

    const selection = (updateUrl = false) => {
      const carriedCount = owned.filter(x => x.value).length;
      view.disabled = !target.value;
      if (shareBtn) shareBtn.disabled = !target.value && version.value === 'All' && carriedCount === 0;
      document.body.classList.toggle('route-ready', !!target.value);
      document.querySelector('#route-selection').textContent = target.value
        ? (target.value + ' · ' + carriedCount + ' carried')
        : (version.value !== 'All' ? ('Filtered: ' + version.value + ' set') : 'Choose a target');
      status.textContent = target.value
        ? ('Selected: ' + target.value + '. ' + carriedCount + ' carried entries. Route expanded below.')
        : (version.value !== 'All'
          ? ('Showing ' + (target.options.length - 1) + ' evolutions in the ' + version.value + ' set. Pick a target to expand its tree.')
          : 'Choose a target to plan a route.');
      if (inlineOut) {
        if (target.value) {
          inlineOut.hidden = false;
          renderRouteInto(inlineOut, 'h3');
        } else {
          inlineOut.hidden = true;
          inlineOut.replaceChildren();
        }
      }
      if (updateUrl) syncUrl();
    };

    version.addEventListener('change', () => { rebuildTargets(); selection(true); });
    target.addEventListener('change', () => selection(true));
    owned.forEach(o => o.addEventListener('change', () => selection(true)));

    view.addEventListener('click', () => {
      if (!target.value) return;
      opener = view;
      document.querySelector('#route-title').textContent = target.value + ' ingredient route';
      renderRouteInto(output, 'h3');
      dialog.showModal();
    });

    if (shareBtn) {
      shareBtn.addEventListener('click', () => {
        const url = buildShareUrl();
        syncUrl();
        writeClipboard(url, shareStatus || status, 'Shareable recipe URL copied to clipboard.');
      });
    }

    document.querySelector('#route-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => opener?.focus());
    clear.addEventListener('click', () => {
      version.value = 'All';
      rebuildTargets();
      target.value = '';
      owned.forEach(o => { o.value = ''; });
      if (shareStatus) shareStatus.textContent = '';
      selection(true);
      target.focus();
    });

    document.querySelectorAll('[data-pick-target]').forEach(btn => {
      btn.addEventListener('click', () => {
        const want = btn.getAttribute('data-pick-target') || '';
        const setVal = btn.getAttribute('data-pick-set') || 'All';
        version.value = matchOption(version, setVal) || 'All';
        rebuildTargets();
        const m = matchOption(target, want);
        if (m) {
          target.value = m;
          selection(true);
          planner.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });

    // Hydrate from URL query params (?set=&target=&carried=)
    const params = new URLSearchParams(window.location.search);
    const pSet = params.get('set') || params.get('version');
    const pTarget = params.get('target') || params.get('recipe') || params.get('ball');
    const pCarried = params.get('carried') || '';
    if (pSet) {
      const mSet = matchOption(version, pSet);
      if (mSet) {
        version.value = mSet;
        rebuildTargets();
      }
    }
    if (pTarget) {
      let mTarget = matchOption(target, pTarget);
      if (!mTarget && version.value !== 'All') {
        const want = String(pTarget).trim();
        const wantNorm = norm(want);
        const foundAny = original.find(o => o.value && (o.value === want || o.value.toLowerCase() === want.toLowerCase() || norm(o.value) === wantNorm));
        if (foundAny) {
          version.value = 'All';
          rebuildTargets();
          mTarget = foundAny.value;
        }
      }
      if (mTarget) target.value = mTarget;
    }
    if (pCarried) {
      const list = pCarried.split(',').map(x => x.trim()).filter(Boolean).slice(0, owned.length);
      list.forEach((item, idx) => {
        const mOwned = matchOption(owned[idx], item);
        if (mOwned) owned[idx].value = mOwned;
      });
    }
    selection(false);
  }

  // 30-character filterable database (/characters/)
  const charFilter = document.querySelector('[data-char-filter]');
  if (charFilter) {
    const searchEl = charFilter.querySelector('#char-search');
    const releaseEl = charFilter.querySelector('#char-release');
    const resetEl = charFilter.querySelector('#char-reset');
    const shareEl = charFilter.querySelector('#char-share');
    const countEl = document.querySelector('#char-count');
    const shareStatus = document.querySelector('#char-share-status');
    const tbody = document.querySelector('#char-table tbody');
    const rows = tbody ? [...tbody.querySelectorAll('tr[data-slug]')] : [];
    const emptyRow = tbody ? tbody.querySelector('tr[data-empty]') : null;
    let exactSlug = '';

    const rowText = tr => [...tr.cells].map(c => c.textContent.trim()).join(' ').toLowerCase();

    const applyCharFilter = (updateUrl = false) => {
      const q = (searchEl.value || '').trim().toLowerCase();
      const rel = releaseEl.value || 'All';
      let shown = 0;
      rows.forEach(tr => {
        const okRel = rel === 'All' || tr.dataset.release === rel;
        const okSlug = !exactSlug || tr.dataset.slug === exactSlug;
        const okQ = !q || rowText(tr).includes(q);
        const vis = okRel && okSlug && okQ;
        tr.hidden = !vis;
        if (vis) shown++;
      });
      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + shown + ' of ' + rows.length + ' characters' + (exactSlug ? ' (direct character link active)' : '') + '.';
      }
      if (updateUrl && window.history && typeof window.history.replaceState === 'function') {
        const sp = new URLSearchParams();
        if (rel !== 'All') sp.set('release', rel);
        if (exactSlug) sp.set('character', exactSlug);
        else if (q) sp.set('q', searchEl.value.trim());
        const qs = sp.toString();
        try { window.history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash); } catch { /* ignore */ }
      }
    };

    searchEl.addEventListener('input', () => { exactSlug = ''; applyCharFilter(true); });
    releaseEl.addEventListener('change', () => applyCharFilter(true));
    if (resetEl) {
      resetEl.addEventListener('click', () => {
        exactSlug = '';
        searchEl.value = '';
        releaseEl.value = 'All';
        if (shareStatus) shareStatus.textContent = '';
        applyCharFilter(true);
        searchEl.focus();
      });
    }
    if (shareEl) {
      shareEl.addEventListener('click', () => {
        applyCharFilter(true);
        writeClipboard(window.location.href, shareStatus, 'Shareable character filter URL copied.');
      });
    }

    const params = new URLSearchParams(window.location.search);
    const pRel = params.get('release');
    const pChar = params.get('character') || params.get('hero');
    const pQ = params.get('q');
    if (pRel) {
      const mRel = matchOption(releaseEl, pRel);
      if (mRel) releaseEl.value = mRel;
    }
    if (pChar) {
      const wantSlug = norm(pChar);
      if (rows.some(tr => tr.dataset.slug === wantSlug)) exactSlug = wantSlug;
      else searchEl.value = pChar;
    } else if (pQ) {
      searchEl.value = pQ;
    }
    applyCharFilter(false);
  }

  // Builds role & hero filter (/builds/)
  const buildFilter = document.querySelector('[data-build-filter]');
  if (buildFilter) {
    const searchEl = buildFilter.querySelector('#build-search');
    const roleEl = buildFilter.querySelector('#build-role');
    const resetEl = buildFilter.querySelector('#build-reset');
    const shareEl = buildFilter.querySelector('#build-share');
    const countEl = document.querySelector('#build-count');
    const shareStatus = document.querySelector('#build-share-status');
    const cards = [...document.querySelectorAll('.build-card[data-role]')];
    const emptyMsg = document.querySelector('#build-empty');
    let exactHero = '';

    const applyBuildFilter = (updateUrl = false) => {
      const q = (searchEl.value || '').trim().toLowerCase();
      const role = roleEl.value || 'all';
      let shown = 0;
      cards.forEach(c => {
        const roles = (c.dataset.role || '').split(',');
        const heroes = (c.dataset.heroes || '').split(',');
        const okRole = role === 'all' || roles.includes(role);
        const okHero = !exactHero || heroes.includes(exactHero);
        const okQ = !q || c.textContent.toLowerCase().includes(q);
        const vis = okRole && okHero && okQ;
        c.hidden = !vis;
        if (vis) shown++;
      });
      if (emptyMsg) emptyMsg.hidden = shown > 0;
      if (countEl) countEl.textContent = 'Showing ' + shown + ' of ' + cards.length + ' featured builds.';
      if (updateUrl && window.history && typeof window.history.replaceState === 'function') {
        const sp = new URLSearchParams();
        if (role !== 'all') sp.set('role', role);
        if (exactHero) sp.set('hero', exactHero);
        else if (q) sp.set('q', searchEl.value.trim());
        const qs = sp.toString();
        try { window.history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash); } catch { /* ignore */ }
      }
    };

    searchEl.addEventListener('input', () => { exactHero = ''; applyBuildFilter(true); });
    roleEl.addEventListener('change', () => applyBuildFilter(true));
    if (resetEl) {
      resetEl.addEventListener('click', () => {
        exactHero = '';
        searchEl.value = '';
        roleEl.value = 'all';
        if (shareStatus) shareStatus.textContent = '';
        applyBuildFilter(true);
        searchEl.focus();
      });
    }
    if (shareEl) {
      shareEl.addEventListener('click', () => {
        applyBuildFilter(true);
        writeClipboard(window.location.href, shareStatus, 'Shareable builds filter URL copied.');
      });
    }

    const params = new URLSearchParams(window.location.search);
    const pRole = params.get('role');
    const pHero = params.get('hero');
    const pQ = params.get('q');
    if (pRole) {
      const mRole = matchOption(roleEl, pRole);
      if (mRole) roleEl.value = mRole;
    }
    if (pHero) {
      const slugH = norm(pHero);
      if (cards.some(c => (c.dataset.heroes || '').split(',').includes(slugH))) exactHero = slugH;
      else searchEl.value = pHero;
    } else if (pQ) {
      searchEl.value = pQ;
    }
    applyBuildFilter(false);
  }

  // Matchmaker duo combination filter (/best-character-combinations/)
  const duoFilter = document.querySelector('[data-duo-filter]');
  if (duoFilter) {
    const searchEl = duoFilter.querySelector('#duo-search');
    const goalEl = duoFilter.querySelector('#duo-goal');
    const resetEl = duoFilter.querySelector('#duo-reset');
    const shareEl = duoFilter.querySelector('#duo-share');
    const countEl = document.querySelector('#duo-count');
    const shareStatus = document.querySelector('#duo-share-status');
    const chips = [...document.querySelectorAll('[data-duo-chip]')];
    const cards = [...document.querySelectorAll('.build-card[data-duo-goals]')];
    const emptyMsg = document.querySelector('#duo-empty');
    let exactHero = '';

    const syncChips = () => {
      chips.forEach(btn => {
        const wantHero = btn.dataset.duoHero || '';
        const wantGoal = btn.dataset.duoGoal || '';
        const active = (wantHero && exactHero === wantHero) || (wantGoal && !exactHero && goalEl.value === wantGoal);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
    };

    const applyDuoFilter = (updateUrl = false) => {
      const q = (searchEl.value || '').trim().toLowerCase();
      const goal = goalEl.value || 'all';
      let shown = 0;
      cards.forEach(c => {
        const goals = (c.dataset.duoGoals || '').split(',');
        const heroes = (c.dataset.heroes || '').split(',');
        const okGoal = goal === 'all' || goals.includes(goal);
        const okHero = !exactHero || heroes.includes(exactHero);
        const okQ = !q || c.textContent.toLowerCase().includes(q);
        const vis = okGoal && okHero && okQ;
        c.hidden = !vis;
        if (vis) shown++;
      });
      if (emptyMsg) emptyMsg.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = 'Showing ' + shown + ' of ' + cards.length + ' character combinations' + (exactHero ? ' (hero filter active)' : '') + '.';
      }
      syncChips();
      if (updateUrl && window.history && typeof window.history.replaceState === 'function') {
        const sp = new URLSearchParams();
        if (goal !== 'all') sp.set('goal', goal);
        if (exactHero) sp.set('hero', exactHero);
        else if (q) sp.set('q', searchEl.value.trim());
        const qs = sp.toString();
        try { window.history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash); } catch { /* ignore */ }
      }
    };

    searchEl.addEventListener('input', () => { exactHero = ''; applyDuoFilter(true); });
    goalEl.addEventListener('change', () => { exactHero = ''; applyDuoFilter(true); });
    chips.forEach(btn => {
      btn.addEventListener('click', () => {
        const wantHero = btn.dataset.duoHero || '';
        const wantGoal = btn.dataset.duoGoal || '';
        if (wantHero) {
          exactHero = (exactHero === wantHero) ? '' : wantHero;
          goalEl.value = 'all';
          searchEl.value = '';
        } else if (wantGoal) {
          exactHero = '';
          goalEl.value = (goalEl.value === wantGoal) ? 'all' : wantGoal;
          searchEl.value = '';
        }
        applyDuoFilter(true);
      });
    });
    if (resetEl) {
      resetEl.addEventListener('click', () => {
        exactHero = '';
        searchEl.value = '';
        goalEl.value = 'all';
        if (shareStatus) shareStatus.textContent = '';
        applyDuoFilter(true);
        searchEl.focus();
      });
    }
    if (shareEl) {
      shareEl.addEventListener('click', () => {
        applyDuoFilter(true);
        writeClipboard(window.location.href, shareStatus, 'Shareable combination filter URL copied.');
      });
    }

    const params = new URLSearchParams(window.location.search);
    const pGoal = params.get('goal') || params.get('role');
    const pHero = params.get('hero') || params.get('character');
    const pQ = params.get('q');
    if (pGoal) {
      const mGoal = matchOption(goalEl, pGoal);
      if (mGoal) goalEl.value = mGoal;
    }
    if (pHero) {
      const slugH = norm(pHero);
      if (cards.some(c => (c.dataset.heroes || '').split(',').includes(slugH))) exactHero = slugH;
      else searchEl.value = pHero;
    } else if (pQ) {
      searchEl.value = pQ;
    }
    applyDuoFilter(false);
  }

  // Optimal base layout blueprint switcher (/base-layout/)
  const layoutSwitcher = document.querySelector('[data-layout-switcher]');
  if (layoutSwitcher) {
    const btns = [...layoutSwitcher.querySelectorAll('[data-layout-preset]')];
    const panels = [...layoutSwitcher.querySelectorAll('[data-layout-panel]')];
    const shareBtn = layoutSwitcher.querySelector('#layout-share');
    const shareStatus = layoutSwitcher.querySelector('#layout-share-status');
    const valid = new Set(btns.map(b => b.dataset.layoutPreset));
    let current = btns[0] ? btns[0].dataset.layoutPreset : 'gold';

    const selectPreset = (preset, updateUrl = false) => {
      const next = valid.has(preset) ? preset : (btns[0] ? btns[0].dataset.layoutPreset : 'gold');
      current = next;
      btns.forEach(b => b.setAttribute('aria-pressed', b.dataset.layoutPreset === next ? 'true' : 'false'));
      panels.forEach(p => { p.hidden = p.dataset.layoutPanel !== next; });
      if (updateUrl && window.history && typeof window.history.replaceState === 'function') {
        const sp = new URLSearchParams();
        sp.set('preset', next);
        try { window.history.replaceState(null, '', window.location.pathname + '?' + sp.toString() + window.location.hash); } catch { /* ignore */ }
      }
    };

    btns.forEach(b => b.addEventListener('click', () => selectPreset(b.dataset.layoutPreset, true)));
    if (shareBtn) {
      shareBtn.addEventListener('click', () => {
        selectPreset(current, true);
        writeClipboard(window.location.href, shareStatus, 'Shareable base layout preset URL copied.');
      });
    }

    const params = new URLSearchParams(window.location.search);
    const pPreset = norm(params.get('preset') || '');
    selectPreset(valid.has(pPreset) ? pPreset : current, false);
  }

  // Trophy clear checklist (/trophy-guide/)
  const checklist = document.querySelector('[data-checklist]');
  if (checklist) {
    const key = 'megabonk.ball-x-pit.clears.v1';
    const boxes = [...checklist.querySelectorAll('[data-clear]')];
    const status = document.querySelector('#clear-progress');
    let saved = {};
    let storage = true;
    try {
      saved = JSON.parse(localStorage.getItem(key) || '{}');
      if (!saved || typeof saved !== 'object') saved = {};
    } catch { storage = false; }
    boxes.forEach(b => { b.checked = saved[b.dataset.clear] === true; });
    const update = () => {
      status.textContent = boxes.filter(b => b.checked).length + ' / ' + boxes.length + ' manual clear notes.' + (storage ? ' Saved on this device.' : ' Storage unavailable; changes last for this visit only.');
    };
    boxes.forEach(b => b.addEventListener('change', () => {
      saved[b.dataset.clear] = b.checked;
      try { localStorage.setItem(key, JSON.stringify(saved)); } catch { storage = false; }
      update();
    }));
    document.querySelector('#reset-clears').addEventListener('click', () => {
      boxes.forEach(b => { b.checked = false; });
      saved = {};
      try { localStorage.removeItem(key); } catch { storage = false; }
      update();
    });
    update();
  }
})();
