/* Megabonk Pro Tools 7-Day Intent Test (Pure client-side, zero localStorage, zero PII, zero ad interference) */
(function () {
  'use strict';

  if (window.__mbProIntentInit) return;
  window.__mbProIntentInit = true;

  var ICONS = {
    pro: '/images/Tomes/Golden_Tome.png',
    optimizer: '/images/Items/Item_Anvil.png',
    compare: '/images/Items/Item_Boss_Buster.png',
    meta: '/images/Items/Item_Gamer_Goggles.png',
    luck: '/images/Items/Item_Clover.png',
    slots: '/images/Items/Item_Backpack.png',
    adfree: '/images/Items/Item_Golden_Shield.png',
    pass: '/images/Items/Item_Credit_Card_Green.png'
  };

  var FEATURES = [
    {
      id: 'auto_optimize',
      icon: ICONS.optimizer,
      title: 'Auto-Optimize Best DPS & Synergies',
      desc: 'Lock the weapons or tomes you already rolled mid-run and instantly compute the highest-synergy v1.0.69 loadout.'
    },
    {
      id: 'build_compare',
      icon: ICONS.compare,
      title: 'Side-by-Side Build Compare',
      desc: 'Compare two full character loadouts head-to-head on scaling stats, unlock paths, and Top 30 ranked overlap.'
    },
    {
      id: 'meta_diff',
      icon: ICONS.meta,
      title: 'Tier List & Luck Breakpoint Analyzer',
      desc: 'Overlay your custom tier list against Top 100 leaderboard usage and compute exact Luck/Shady Guy breakpoints.'
    },
    {
      id: 'slots_adfree',
      icon: ICONS.adfree,
      title: 'Unlimited Saved Slots + Ad-Free Focus Mode',
      desc: 'Keep unlimited named build presets across sessions and toggle a clean, ad-free tool workspace while you play.'
    }
  ];

  // Session-only 50/50 A/B price tier ($4.99 vs $8.99 one-time), zero localStorage/cookie
  var PRICE_TIER = Math.random() < 0.5 ? '4.99' : '8.99';
  var PAGE_KEY = (window.location && window.location.pathname ? window.location.pathname : '/').replace(/\/+$/, '') || '/';
  var modalEl = null;
  var activeFeature = 'auto_optimize';
  var reservedThisSession = false;

  function track(eventName, extra) {
    try {
      if (window.umami && typeof window.umami.track === 'function') {
        var payload = {
          page: PAGE_KEY,
          price_tier: PRICE_TIER
        };
        if (extra) {
          for (var k in extra) {
            if (Object.prototype.hasOwnProperty.call(extra, k)) payload[k] = extra[k];
          }
        }
        window.umami.track(eventName, payload);
      }
    } catch (e) {}
  }

  function injectStyles() {
    if (document.getElementById('mb-pro-intent-style')) return;
    var css = [
      '.mb-pro-strip{margin:14px 0;padding:12px 14px;border-radius:12px;background:linear-gradient(135deg,rgba(25,22,42,.95),rgba(18,28,48,.96));border:1px solid rgba(245,197,66,.34);display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;box-shadow:0 6px 20px rgba(0,0,0,.22);font-family:inherit;}',
      '.mb-pro-strip-l{display:flex;align-items:center;gap:10px;min-width:220px;flex:1;}',
      '.mb-pro-strip-icon{width:34px;height:34px;object-fit:contain;flex-shrink:0;border-radius:8px;background:rgba(245,197,66,.12);border:1px solid rgba(245,197,66,.35);padding:3px;}',
      '.mb-pro-strip-txt{display:flex;flex-direction:column;gap:2px;}',
      '.mb-pro-strip-title{font-size:13.5px;font-weight:800;color:#fef3c7;display:flex;align-items:center;gap:6px;flex-wrap:wrap;}',
      '.mb-pro-tag{display:inline-flex;align-items:center;padding:1px 7px;border-radius:999px;font-size:10.5px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;background:linear-gradient(135deg,#f59e0b,#fbbf24);color:#1a1306;}',
      '.mb-pro-strip-sub{font-size:12px;color:#cbd5e1;line-height:1.4;}',
      '.mb-pro-strip-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;}',
      '.mb-pro-btn{display:inline-flex;align-items:center;gap:7px;padding:7px 12px;border-radius:9px;border:1px solid rgba(251,191,36,.5);background:linear-gradient(135deg,rgba(245,158,11,.18),rgba(234,179,8,.10));color:#fef3c7;font-size:12.5px;font-weight:700;cursor:pointer;transition:transform .12s ease,background .15s ease,border-color .15s ease;text-decoration:none;line-height:1.25;}',
      '.mb-pro-btn:hover{background:linear-gradient(135deg,rgba(245,158,11,.32),rgba(234,179,8,.2));border-color:#fbbf24;transform:translateY(-1px);color:#fff;}',
      '.mb-pro-btn img{width:20px;height:20px;object-fit:contain;flex-shrink:0;}',
      '.mb-pro-btn-ghost{border-color:rgba(148,163,184,.4);background:rgba(15,23,42,.7);color:#e2e8f0;}',
      '.mb-pro-btn-ghost:hover{border-color:#93c5fd;background:rgba(30,41,59,.95);color:#fff;}',
      '.mb-pro-inline-btn{display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;border:1px solid rgba(251,191,36,.55);background:linear-gradient(135deg,rgba(245,158,11,.22),rgba(217,119,6,.16));color:#fef3c7;font-size:13px;font-weight:700;cursor:pointer;transition:all .15s ease;}',
      '.mb-pro-inline-btn:hover{background:linear-gradient(135deg,rgba(245,158,11,.36),rgba(217,119,6,.26));border-color:#fcd34d;color:#fff;}',
      '.mb-pro-inline-btn img{width:20px;height:20px;object-fit:contain;flex-shrink:0;}',
      '.mb-pro-backdrop{position:fixed;inset:0;z-index:99999;background:rgba(4,7,18,.78);backdrop-filter:blur(4px);display:none;align-items:center;justify-content:center;padding:16px;}',
      '.mb-pro-backdrop.is-open{display:flex;}',
      '.mb-pro-dialog{width:100%;max-width:540px;max-height:92vh;overflow-y:auto;border-radius:16px;background:#0f1629;border:1px solid rgba(251,191,36,.42);box-shadow:0 24px 60px rgba(0,0,0,.6);color:#f8fafc;padding:20px 20px 18px;position:relative;}',
      '.mb-pro-close{position:absolute;top:12px;right:12px;width:32px;height:32px;border-radius:8px;border:1px solid rgba(148,163,184,.3);background:rgba(15,23,42,.85);color:#cbd5e1;font-size:18px;line-height:1;cursor:pointer;display:flex;align-items:center;justify-content:center;}',
      '.mb-pro-close:hover{border-color:#f8fafc;color:#fff;}',
      '.mb-pro-head{display:flex;align-items:center;gap:12px;padding-right:34px;}',
      '.mb-pro-head img{width:46px;height:46px;object-fit:contain;border-radius:10px;background:rgba(245,158,11,.14);border:1px solid rgba(251,191,36,.4);padding:5px;flex-shrink:0;}',
      '.mb-pro-head h2{margin:0;font-size:19px;font-weight:800;color:#fef3c7;line-height:1.25;}',
      '.mb-pro-head p{margin:4px 0 0;font-size:12.5px;color:#94a3b8;line-height:1.4;}',
      '.mb-pro-list{display:grid;grid-template-columns:1fr;gap:8px;margin:14px 0;}',
      '.mb-pro-feat{display:flex;align-items:flex-start;gap:10px;padding:10px 11px;border-radius:10px;background:rgba(15,23,42,.85);border:1px solid rgba(71,85,105,.55);cursor:pointer;text-align:left;width:100%;color:inherit;transition:border-color .15s ease,background .15s ease;}',
      '.mb-pro-feat:hover{border-color:rgba(251,191,36,.5);}',
      '.mb-pro-feat.is-selected{border-color:#fbbf24;background:rgba(245,158,11,.12);}',
      '.mb-pro-feat img{width:30px;height:30px;object-fit:contain;flex-shrink:0;margin-top:1px;}',
      '.mb-pro-feat-t{font-size:13px;font-weight:700;color:#f8fafc;display:block;}',
      '.mb-pro-feat-d{font-size:11.8px;color:#cbd5e1;line-height:1.4;margin-top:2px;display:block;}',
      '.mb-pro-price-box{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 14px;border-radius:12px;background:rgba(245,158,11,.1);border:1px solid rgba(251,191,36,.38);margin-top:6px;}',
      '.mb-pro-price-l{display:flex;align-items:center;gap:10px;}',
      '.mb-pro-price-l img{width:32px;height:32px;object-fit:contain;}',
      '.mb-pro-price-num{font-size:22px;font-weight:900;color:#fde68a;line-height:1.1;}',
      '.mb-pro-price-note{font-size:11.5px;color:#cbd5e1;margin-top:2px;}',
      '.mb-pro-cta{padding:10px 16px;border-radius:10px;border:1px solid #fcd34d;background:linear-gradient(135deg,#f59e0b,#d97706);color:#111827;font-size:13.5px;font-weight:800;cursor:pointer;transition:transform .12s ease,filter .15s ease;}',
      '.mb-pro-cta:hover{filter:brightness(1.08);transform:translateY(-1px);}',
      '.mb-pro-cta:disabled{opacity:.72;cursor:default;transform:none;}',
      '.mb-pro-confirm{margin-top:12px;padding:11px 13px;border-radius:10px;background:rgba(16,185,129,.14);border:1px solid rgba(52,211,153,.45);color:#d1fae5;font-size:12.5px;line-height:1.5;display:none;}',
      '.mb-pro-confirm.is-visible{display:block;}',
      '.mb-pro-foot{margin-top:10px;font-size:11px;color:#94a3b8;text-align:center;line-height:1.45;}',
      '@media (max-width:640px){.mb-pro-strip{padding:11px;}.mb-pro-dialog{padding:16px 14px;}.mb-pro-price-box{flex-direction:column;align-items:stretch;}.mb-pro-cta{width:100%;text-align:center;}}'
    ].join('');
    var style = document.createElement('style');
    style.id = 'mb-pro-intent-style';
    style.textContent = css;
    document.head.appendChild(style);
  }

  function makeImg(src, size) {
    var img = document.createElement('img');
    img.src = src;
    img.alt = '';
    img.width = size;
    img.height = size;
    img.decoding = 'async';
    return img;
  }

  function ensureModal() {
    if (modalEl) return modalEl;
    var backdrop = document.createElement('div');
    backdrop.className = 'mb-pro-backdrop';
    backdrop.id = 'mb-pro-intent-modal';
    backdrop.setAttribute('role', 'dialog');
    backdrop.setAttribute('aria-modal', 'true');
    backdrop.setAttribute('aria-labelledby', 'mb-pro-modal-title');

    var dialog = document.createElement('div');
    dialog.className = 'mb-pro-dialog';

    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'mb-pro-close';
    closeBtn.setAttribute('aria-label', 'Close Megabonk Pro preview');
    closeBtn.innerHTML = '&times;';
    closeBtn.addEventListener('click', closeModal);

    var head = document.createElement('div');
    head.className = 'mb-pro-head';
    head.appendChild(makeImg(ICONS.pro, 46));
    var headText = document.createElement('div');
    var h2 = document.createElement('h2');
    h2.id = 'mb-pro-modal-title';
    h2.textContent = 'Megabonk.org Pro Toolkit (Early Access)';
    var sub = document.createElement('p');
    sub.textContent = 'All guides, wiki pages, and core planners remain 100% free. Pro adds time-saving power features for heavy runs.';
    headText.appendChild(h2);
    headText.appendChild(sub);
    head.appendChild(headText);

    var list = document.createElement('div');
    list.className = 'mb-pro-list';
    for (var i = 0; i < FEATURES.length; i++) {
      (function (feat) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'mb-pro-feat';
        btn.setAttribute('data-mb-pro-feat', feat.id);
        btn.appendChild(makeImg(feat.icon, 30));
        var box = document.createElement('span');
        var t = document.createElement('span');
        t.className = 'mb-pro-feat-t';
        t.textContent = feat.title;
        var d = document.createElement('span');
        d.className = 'mb-pro-feat-d';
        d.textContent = feat.desc;
        box.appendChild(t);
        box.appendChild(d);
        btn.appendChild(box);
        btn.addEventListener('click', function () {
          activeFeature = feat.id;
          syncSelectedFeature();
          track('pro_feature_vote', { feature: feat.id });
        });
        list.appendChild(btn);
      })(FEATURES[i]);
    }

    var priceBox = document.createElement('div');
    priceBox.className = 'mb-pro-price-box';
    var priceLeft = document.createElement('div');
    priceLeft.className = 'mb-pro-price-l';
    priceLeft.appendChild(makeImg(ICONS.pass, 32));
    var priceMeta = document.createElement('div');
    var priceNum = document.createElement('div');
    priceNum.className = 'mb-pro-price-num';
    priceNum.textContent = '$' + PRICE_TIER + ' One-Time';
    var priceNote = document.createElement('div');
    priceNote.className = 'mb-pro-price-note';
    priceNote.textContent = 'Lifetime pass · No subscription · Works with License Key';
    priceMeta.appendChild(priceNum);
    priceMeta.appendChild(priceNote);
    priceLeft.appendChild(priceMeta);

    var ctaBtn = document.createElement('button');
    ctaBtn.type = 'button';
    ctaBtn.className = 'mb-pro-cta';
    ctaBtn.id = 'mb-pro-cta-btn';
    ctaBtn.textContent = 'Unlock Pro — $' + PRICE_TIER;

    var confirmBox = document.createElement('div');
    confirmBox.className = 'mb-pro-confirm';
    confirmBox.id = 'mb-pro-confirm-box';

    ctaBtn.addEventListener('click', function () {
      if (!reservedThisSession) {
        reservedThisSession = true;
        track('pro_checkout_intent', { feature: activeFeature });
      }
      ctaBtn.disabled = true;
      ctaBtn.textContent = 'Early Access Demand Recorded';
      confirmBox.innerHTML =
        '<strong>Thank you — Pro Early Access is rolling out soon.</strong><br>' +
        'We have logged your interest in the <strong>$' + PRICE_TIER + ' one-time pass</strong> (no charge was made and no personal data was stored). ' +
        'Continue using all free Megabonk tools right now, or email <a href="/contact/" style="color:#fde68a;text-decoration:underline;">Megabonk.org Contact</a> if you want a 30% founder launch code.';
      confirmBox.classList.add('is-visible');
    });

    priceBox.appendChild(priceLeft);
    priceBox.appendChild(ctaBtn);

    var foot = document.createElement('div');
    foot.className = 'mb-pro-foot';
    foot.textContent = 'Click any feature above to vote for what ships first · No account or payment required during preview.';

    dialog.appendChild(closeBtn);
    dialog.appendChild(head);
    dialog.appendChild(list);
    dialog.appendChild(priceBox);
    dialog.appendChild(confirmBox);
    dialog.appendChild(foot);
    backdrop.appendChild(dialog);

    backdrop.addEventListener('click', function (ev) {
      if (ev.target === backdrop) closeModal();
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && backdrop.classList.contains('is-open')) closeModal();
    });

    document.body.appendChild(backdrop);
    modalEl = backdrop;
    return modalEl;
  }

  function syncSelectedFeature() {
    if (!modalEl) return;
    var nodes = modalEl.querySelectorAll('[data-mb-pro-feat]');
    for (var i = 0; i < nodes.length; i++) {
      var id = nodes[i].getAttribute('data-mb-pro-feat');
      nodes[i].classList.toggle('is-selected', id === activeFeature);
    }
  }

  function openModal(featureId) {
    activeFeature = featureId || 'auto_optimize';
    ensureModal();
    syncSelectedFeature();
    modalEl.classList.add('is-open');
    track('pro_btn_click', { feature: activeFeature });
    track('pro_modal_view', { feature: activeFeature });
  }

  function closeModal() {
    if (modalEl) modalEl.classList.remove('is-open');
  }

  function createProButton(iconSrc, label, featureId, inlineStyle) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = inlineStyle ? 'mb-pro-inline-btn' : 'mb-pro-btn';
    btn.appendChild(makeImg(iconSrc, 20));
    var span = document.createElement('span');
    span.textContent = label;
    btn.appendChild(span);
    var tag = document.createElement('span');
    tag.className = 'mb-pro-tag';
    tag.textContent = 'PRO';
    btn.appendChild(tag);
    btn.addEventListener('click', function () {
      openModal(featureId);
    });
    return btn;
  }

  function buildBannerStrip(title, sub, actions) {
    var strip = document.createElement('div');
    strip.className = 'mb-pro-strip';
    strip.setAttribute('data-mb-pro-strip', '1');

    var left = document.createElement('div');
    left.className = 'mb-pro-strip-l';
    var ic = makeImg(ICONS.pro, 34);
    ic.className = 'mb-pro-strip-icon';
    left.appendChild(ic);

    var txt = document.createElement('div');
    txt.className = 'mb-pro-strip-txt';
    var tEl = document.createElement('div');
    tEl.className = 'mb-pro-strip-title';
    var tSpan = document.createElement('span');
    tSpan.textContent = title;
    var tag = document.createElement('span');
    tag.className = 'mb-pro-tag';
    tag.textContent = 'PRO PREVIEW';
    tEl.appendChild(tSpan);
    tEl.appendChild(tag);

    var sEl = document.createElement('div');
    sEl.className = 'mb-pro-strip-sub';
    sEl.textContent = sub;
    txt.appendChild(tEl);
    txt.appendChild(sEl);
    left.appendChild(txt);

    var right = document.createElement('div');
    right.className = 'mb-pro-strip-actions';
    for (var i = 0; i < actions.length; i++) {
      right.appendChild(actions[i]);
    }

    strip.appendChild(left);
    strip.appendChild(right);
    return strip;
  }

  function mount() {
    injectStyles();

    // 1. Build Planner (/guides/builds/builder/)
    var bpExport = document.querySelector('.bp-export-bar');
    if (bpExport && bpExport.parentNode) {
      var bpStrip = buildBannerStrip(
        'Power Tools for Custom Loadouts',
        'Test automatic DPS optimization, side-by-side build comparisons, or ad-free focus mode.',
        [
          createProButton(ICONS.optimizer, 'Auto-Optimize DPS', 'auto_optimize', false),
          createProButton(ICONS.compare, 'Compare 2 Builds', 'build_compare', false)
        ]
      );
      bpExport.parentNode.insertBefore(bpStrip, bpExport.nextSibling);
      return;
    }

    // 2. Tier List Maker (/tier-lists/maker/)
    var tlmActions = document.querySelector('.tlm-quick-actions');
    if (tlmActions) {
      tlmActions.appendChild(createProButton(ICONS.meta, 'Compare vs Top 30 Meta', 'meta_diff', true));
      return;
    }

    // 3. Luck Calculator (/guides/stats/luck-explained/)
    var luckSec = document.getElementById('luck-calculator');
    if (luckSec) {
      var lkStrip = buildBannerStrip(
        'Luck & Breakpoint Optimizer',
        'Find the exact Luck Tome vs Clover breakpoint for Shady Guy shops and save presets across runs.',
        [
          createProButton(ICONS.luck, 'Breakpoint Optimizer', 'meta_diff', false),
          createProButton(ICONS.adfree, 'Ad-Free Focus Mode', 'slots_adfree', false)
        ]
      );
      luckSec.appendChild(lkStrip);
      return;
    }

    // 4. Builds Hub (/guides/builds/)
    var quickStart = document.querySelector('.build-quick-start');
    if (quickStart && quickStart.parentNode) {
      var openPlanner = document.createElement('a');
      openPlanner.className = 'mb-pro-btn mb-pro-btn-ghost';
      openPlanner.href = '/guides/builds/builder/';
      openPlanner.appendChild(makeImg(ICONS.slots, 20));
      var opTxt = document.createElement('span');
      opTxt.textContent = 'Free Build Planner';
      openPlanner.appendChild(opTxt);

      var hubStrip = buildBannerStrip(
        'Megabonk Build Toolkit',
        'Customize any of the 21 character builds for free, or preview upcoming Pro auto-optimization and side-by-side comparison tools.',
        [
          openPlanner,
          createProButton(ICONS.optimizer, 'Auto-Optimize DPS', 'auto_optimize', false),
          createProButton(ICONS.compare, 'Compare 2 Builds', 'build_compare', false)
        ]
      );
      quickStart.parentNode.insertBefore(hubStrip, quickStart.nextSibling);
      return;
    }

    // 5. Top Character Best Build pages (CL4NK, Fox, Calcium, Megachad)
    var cont = document.querySelector('.container');
    if (cont) {
      var charPlanner = document.createElement('a');
      charPlanner.className = 'mb-pro-btn mb-pro-btn-ghost';
      charPlanner.href = '/guides/builds/builder/';
      charPlanner.appendChild(makeImg(ICONS.slots, 20));
      var cpTxt = document.createElement('span');
      cpTxt.textContent = 'Edit in Free Planner';
      charPlanner.appendChild(cpTxt);

      var charStrip = buildBannerStrip(
        'Interactive Build Tools & Pro Preview',
        'Test weapon/tome swaps in the free Build Planner, or preview Megabonk Pro (Auto-Optimize DPS, 2-Build Compare & Ad-Free Mode).',
        [
          charPlanner,
          createProButton(ICONS.optimizer, 'Auto-Optimize Build', 'auto_optimize', false),
          createProButton(ICONS.compare, 'Compare Loadouts', 'build_compare', false)
        ]
      );
      cont.insertBefore(charStrip, cont.firstChild);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount);
  } else {
    mount();
  }
})();
