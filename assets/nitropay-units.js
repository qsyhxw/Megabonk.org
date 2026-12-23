/* Megabonk.org NitroPay ad unit layout controller (Site ID: 2373) */
(function () {
  'use strict';
  if (window.__megabonkNitroInit) return;
  window.__megabonkNitroInit = true;

  var path = (window.location && window.location.pathname ? window.location.pathname : '/').toLowerCase();
  if (/\/(?:about|contact|privacy|privacy-policy|404)(?:\/|\.html)?$/.test(path)) return;
  var robots = document.querySelector('meta[name="robots"]');
  if (robots && /noindex/i.test(robots.getAttribute('content') || '')) return;

  function registerUnits() {
    var nitro = window.nitroAds;
    if (!nitro || typeof nitro.createAd !== 'function') return;

    // 1. Full-device bottom anchor (Desktop + Tablet + Mobile)
    nitro.createAd('megabonk_anchor', {
      format: 'anchor-v2',
      anchor: 'bottom',
      anchorBgColor: 'rgb(0 0 0 / 80%)',
      anchorClose: true,
      anchorPersistClose: false,
      anchorStickyOffset: 0,
      mediaQuery: '(min-width: 0px)',
      report: { enabled: true, icon: true, wording: 'Report Ad', position: 'top-right' }
    });

    // 2. Desktop dual sticky side rails (Left + Right)
    nitro.createAd('megabonk_side_rail_left', {
      format: 'rail',
      rail: 'left',
      railOffsetTop: 0,
      railOffsetBottom: 0,
      railCollisionWhitelist: [],
      railCloseColor: '#666666',
      railSpacing: 10,
      railStack: false,
      railStickyTop: 70,
      railVerticalAlign: 'top',
      mediaQuery: '(min-width: 1280px)',
      report: { enabled: true, icon: true, wording: 'Report Ad', position: 'top-right' }
    });

    nitro.createAd('megabonk_side_rail_right', {
      format: 'rail',
      rail: 'right',
      railOffsetTop: 0,
      railOffsetBottom: 0,
      railCollisionWhitelist: [],
      railCloseColor: '#666666',
      railSpacing: 10,
      railStack: false,
      railStickyTop: 70,
      railVerticalAlign: 'top',
      mediaQuery: '(min-width: 1280px)',
      report: { enabled: true, icon: true, wording: 'Report Ad', position: 'top-left' }
    });

    // Floating Outstream Video (enable once NitroPay support activates Video on Site 2373):
    // nitro.createAd('megabonk_floating_video', {
    //   format: 'floating',
    //   floating: { position: 'left' },
    //   mediaQuery: '(min-width: 1025px)',
    //   report: { enabled: true, icon: true, wording: 'Report Ad', position: 'top-left' }
    // });

    // 3. Responsive in-content Display units (1 to 3 slots depending on page length)
    injectInContentAds(nitro);
  }

  function directChildren(el, tag) {
    var out = [];
    if (!el || !el.children) return out;
    for (var i = 0; i < el.children.length; i++) {
      var child = el.children[i];
      if (child.tagName && child.tagName.toLowerCase() === tag) {
        out.push(child);
      }
    }
    return out;
  }

  function filterContentSections(list) {
    var out = [];
    for (var i = 0; i < list.length; i++) {
      var s = list[i];
      var cls = (s.className && typeof s.className === 'string') ? s.className : '';
      if (/\b(?:hero|related-tasks|breadcrumbs)\b/i.test(cls)) continue;
      out.push(s);
    }
    return out;
  }

  function findAnchors() {
    var article = document.querySelector('main article');
    if (article) {
      var artSecs = filterContentSections(directChildren(article, 'section'));
      if (artSecs.length >= 2) return artSecs;
    }

    var main = document.querySelector('main');
    if (main) {
      var mainSecs = filterContentSections(directChildren(main, 'section'));
      if (mainSecs.length >= 2) return mainSecs;
      var nestedSecs = filterContentSections(Array.prototype.slice.call(main.querySelectorAll('section')));
      if (nestedSecs.length >= 2) return nestedSecs;
    }

    var container = document.querySelector('.container, .content');
    if (container) {
      var contSecs = filterContentSections(directChildren(container, 'section'));
      if (contSecs.length >= 2) return contSecs;
    }

    var allSecs = filterContentSections(Array.prototype.slice.call(document.querySelectorAll('body > section, main section')));
    if (allSecs.length >= 2) return allSecs;

    return [];
  }

  function makeSlot(id) {
    var existing = document.getElementById(id);
    if (existing) return existing;
    var div = document.createElement('div');
    div.id = id;
    div.className = 'np-in-content';
    div.style.cssText = 'margin:24px auto;text-align:center;max-width:100%;overflow:hidden;';
    return div;
  }

  function mountDisplay(nitro, id) {
    nitro.createAd(id, {
      format: 'display',
      sizes: [[970, 90], [970, 250], [728, 90], [300, 250], [320, 100], [320, 50]],
      collapseEmpty: true,
      renderVisibleOnly: true,
      visibleMargin: 800,
      report: { enabled: true, icon: true, wording: 'Report Ad', position: 'bottom-right' }
    });
  }

  function injectInContentAds(nitro) {
    var sections = findAnchors();
    var placed = [];

    if (sections.length >= 2) {
      var plan = [{ id: 'megabonk_in_content', idx: 0 }];
      if (sections.length >= 4) {
        plan.push({ id: 'megabonk_in_content_2', idx: Math.max(2, Math.floor(sections.length * 0.45)) });
      }
      if (sections.length >= 7) {
        var idx3 = Math.min(sections.length - 2, Math.floor(sections.length * 0.78));
        if (idx3 > plan[plan.length - 1].idx + 1) {
          plan.push({ id: 'megabonk_in_content_3', idx: idx3 });
        }
      }
      for (var i = 0; i < plan.length; i++) {
        var target = sections[plan[i].idx];
        if (target && target.parentNode) {
          var slot = makeSlot(plan[i].id);
          if (!slot.parentNode) {
            target.parentNode.insertBefore(slot, target.nextSibling);
          }
          placed.push(plan[i].id);
        }
      }
    } else {
      var fallback = document.querySelector('main article') || document.querySelector('main') || document.querySelector('.container');
      if (fallback && (fallback.textContent || '').trim().length > 400) {
        var slot0 = makeSlot('megabonk_in_content');
        if (!slot0.parentNode) fallback.appendChild(slot0);
        placed.push('megabonk_in_content');
      }
    }

    for (var j = 0; j < placed.length; j++) {
      mountDisplay(nitro, placed[j]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', registerUnits, { once: true });
  } else {
    registerUnits();
  }
})();
