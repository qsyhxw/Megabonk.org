/* Reviewed rules: poncle's online FAQ, checked 5 November 2026.
   Absence of a documented pairing is unknown, not inferred compatibility.
   Zero-storage URL param support (?p1=&p2=) + Copy share link (v3.142). */
(function () {
  'use strict';

  var ALLOWED = ['steam', 'ms', 'xbox', 'ps4', 'ps5', 'switch', 'mobile', 'demo', 'epic', 'other'];

  function sanitizeParam(val) {
    if (!val || typeof val !== 'string') return '';
    var v = val.trim().toLowerCase();
    return ALLOWED.indexOf(v) !== -1 ? v : '';
  }

  function decide(a, b) {
    if (!a || !b) return { state: 'choose', title: 'Choose both copies first', text: 'Select the device and storefront each player will actually launch.' };
    if (a === 'mobile' || b === 'mobile') return { state: 'unsupported', title: 'No documented native online route for mobile', text: 'The current online FAQ excludes mobile at launch. Local mobile co-op is a separate mode; the developer documents landscape play with additional Bluetooth controllers. Do not buy another copy expecting phone-to-PC online play.' };
    if (a === 'demo' || b === 'demo') return { state: 'unsupported', title: 'The old browser demo is not the online edition', text: 'The original itch.io demo predates native online co-op. Choose the current commercial edition on a supported device; its progress is separate from the old demo.' };
    if (a === b && ['steam', 'ms', 'xbox', 'ps4', 'ps5', 'switch'].indexOf(a) !== -1) return { state: 'supported', title: 'A documented online route is available', text: 'Use the same current commercial edition and start Online. Each player needs their own device and copy. The host chooses the stage; for a DLC run everyone must own that DLC. A console online subscription may also be required.' };
    if ((['ms', 'xbox'].indexOf(a) !== -1 && ['ms', 'xbox'].indexOf(b) !== -1) || (['ps4', 'ps5'].indexOf(a) !== -1 && ['ps4', 'ps5'].indexOf(b) !== -1)) return { state: 'supported', title: 'Supported within this platform ecosystem', text: 'poncle explicitly documents this pairing. Each player still needs a device and copy. Start Online, share the room code (or use Xbox platform invites), and check that everyone owns the DLC you plan to use.' };
    if (['epic', 'other'].indexOf(a) !== -1 || ['epic', 'other'].indexOf(b) !== -1) return { state: 'unknown', title: 'This exact storefront pairing needs confirmation', text: 'The reviewed FAQ does not name this exact pair. Do not infer compatibility from both copies running on a PC, or from cross-save support. Check the developer FAQ for your precise stores before buying or troubleshooting a room code.' };
    return { state: 'unsupported', title: 'These copies cross separate online ecosystems', text: 'The current FAQ does not support cross-ecosystem play. A room code does not bridge Steam and consoles, Xbox and PlayStation, or other separate ecosystems. Use a documented compatible pair, or investigate the separate shared-screen Remote Play route on Steam.' };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { decide: decide, sanitizeParam: sanitizeParam };
  }
  if (typeof document === 'undefined') return;

  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-9999px';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy') === true; } catch (_) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function flashLabel(btn, nextLabel) {
    var orig = btn.getAttribute('data-orig') || btn.textContent;
    if (!btn.getAttribute('data-orig')) btn.setAttribute('data-orig', orig);
    btn.textContent = nextLabel;
    if (btn._t) clearTimeout(btn._t);
    btn._t = setTimeout(function () { btn.textContent = orig; }, 1800);
  }

  var form = document.getElementById('pair-form');
  if (!form) return;
  var result = document.getElementById('pair-result');
  var title = document.getElementById('pair-title');
  var text = document.getElementById('pair-text');
  var status = document.getElementById('pair-status');

  // Inject zero-storage "Copy share link" button beside Reset.
  var resetBtn = form.querySelector('button[type="reset"]');
  var shareBtn = form.querySelector('[data-pair-share]');
  if (!shareBtn && resetBtn) {
    shareBtn = document.createElement('button');
    shareBtn.type = 'button';
    shareBtn.className = 'vs-share-btn';
    shareBtn.setAttribute('data-pair-share', '1');
    shareBtn.textContent = 'Copy share link';
    resetBtn.insertAdjacentElement('afterend', shareBtn);
  }

  function syncUrl(a, b) {
    if (!window.history || typeof window.history.replaceState !== 'function') return;
    try {
      var out = new URLSearchParams();
      if (a) out.set('p1', a);
      if (b) out.set('p2', b);
      var qs = out.toString();
      var next = window.location.pathname + (qs ? '?' + qs : '') + (window.location.hash || '');
      window.history.replaceState(null, '', next);
    } catch (_) {}
  }

  function render(a, b, shouldFocus) {
    var d = decide(a, b);
    title.textContent = d.title;
    text.textContent = d.text;
    result.hidden = false;
    result.dataset.state = d.state;
    status.textContent = 'Result ready below: ' + d.title;
    syncUrl(a, b);
    if (shouldFocus) {
      result.scrollIntoView({ block: 'center', behavior: 'instant' });
      title.focus({ preventScroll: true });
    }
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    render(form.elements.player1.value, form.elements.player2.value, true);
  });

  form.addEventListener('reset', function () {
    result.hidden = true;
    status.textContent = 'Choose two copies to check a documented route.';
    syncUrl('', '');
  });

  if (shareBtn) {
    shareBtn.addEventListener('click', function () {
      var a = form.elements.player1.value;
      var b = form.elements.player2.value;
      syncUrl(a, b);
      var out = new URLSearchParams();
      if (a) out.set('p1', a);
      if (b) out.set('p2', b);
      var qs = out.toString();
      var url = window.location.origin + window.location.pathname + (qs ? '?' + qs : '') + '#check';
      function onFail() {
        flashLabel(shareBtn, fallbackCopy(url) ? 'Link copied' : 'Copy URL from bar');
      }
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        try {
          var p = navigator.clipboard.writeText(url);
          if (p && typeof p.then === 'function') {
            p.then(function () { flashLabel(shareBtn, 'Link copied'); }, onFail);
          } else {
            flashLabel(shareBtn, 'Link copied');
          }
        } catch (_) { onFail(); }
      } else {
        onFail();
      }
    });
  }

  // Auto-apply ?p1=&p2= (or ?player1=&player2=) query parameters safely on load.
  var params = new URLSearchParams(window.location.search);
  var p1 = sanitizeParam(params.get('p1') || params.get('player1'));
  var p2 = sanitizeParam(params.get('p2') || params.get('player2'));
  if (p1) form.elements.player1.value = p1;
  if (p2) form.elements.player2.value = p2;
  if (p1 && p2) {
    render(p1, p2, false);
  }
})();
