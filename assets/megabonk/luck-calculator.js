/* Pure client-side Megabonk Luck Rarity Calculator (zero storage, zero network requests) */
(function () {
  "use strict";

  var BASE_WEIGHTS = [
    { key: "common", label: "Common", w: 70 },
    { key: "rare", label: "Rare", w: 15 },
    { key: "epic", label: "Epic", w: 6 },
    { key: "legendary", label: "Legendary", w: 1.5 }
  ];

  var CONTEXT_MULT = {
    "standard": { mult: 1.0, label: "Standard (1.0x: Level-Up, Chest, Shrine, Shady Guy at stage entry)" },
    "moai-low": { mult: 0.5, label: "Moai 0.5x Mode (half Luck scaling)" },
    "moai-high": { mult: 1.5, label: "Moai 1.5x Mode (boosted Luck scaling)" }
  };

  var PRESETS = {
    "fresh": { fox: 0, tome: 0, clover: 0, cards: 0, chests: 0, extra: 0, ctx: "standard", label: "Fresh Run (0%)" },
    "fox-early": { fox: 30, tome: 5, clover: 2, cards: 0, chests: 0, extra: 0, ctx: "standard", label: "Early Fox (105%)" },
    "snowball": { fox: 50, tome: 20, clover: 4, cards: 2, chests: 25, extra: 125, ctx: "standard", label: "Mid-Run Snowball (500%)" },
    "high-luck": { fox: 0, tome: 60, clover: 8, cards: 3, chests: 40, extra: 200, ctx: "standard", label: "Late Run (1,000%)" },
    "endless": { fox: 100, tome: 99, clover: 15, cards: 4, chests: 60, extra: 928, ctx: "standard", label: "Endless Swarm (2,500%)" }
  };

  function clampInt(val, min, max, fallback) {
    var n = Number(val);
    if (!Number.isFinite(n)) return fallback;
    n = Math.round(n);
    if (n < min) return min;
    if (n > max) return max;
    return n;
  }

  function calcOdds(effectiveLuckPct) {
    var L = Math.max(0, Number(effectiveLuckPct) || 0);
    var S = Math.log(L / 100 + 1) * 1.5;
    var weights = [];
    var total = 0;
    for (var i = 0; i < BASE_WEIGHTS.length; i++) {
      var w = BASE_WEIGHTS[i].w * Math.pow(1.5, -(3 - i) * S);
      weights.push(w);
      total += w;
    }
    var out = {};
    for (var j = 0; j < BASE_WEIGHTS.length; j++) {
      out[BASE_WEIGHTS[j].key] = total > 0 ? (weights[j] / total) * 100 : 0;
    }
    return out;
  }

  function setSelectSafe(selectEl, value, fallback) {
    if (!selectEl) return fallback;
    var matched = false;
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === value) {
        selectEl.selectedIndex = i;
        matched = true;
        break;
      }
    }
    if (!matched) {
      for (var j = 0; j < selectEl.options.length; j++) {
        if (selectEl.options[j].value === fallback) {
          selectEl.selectedIndex = j;
          break;
        }
      }
      return fallback;
    }
    return value;
  }

  function init() {
    var form = document.getElementById("lk-calc-form");
    if (!form) return;

    var elFox = document.getElementById("lk-fox");
    var elTome = document.getElementById("lk-tome");
    var elClover = document.getElementById("lk-clover");
    var elCards = document.getElementById("lk-cards");
    var elChests = document.getElementById("lk-chests");
    var elExtra = document.getElementById("lk-extra");
    var elCtx = document.getElementById("lk-ctx");

    var elTotalVal = document.getElementById("lk-total-val");
    var elTotalSub = document.getElementById("lk-total-sub");
    var elEffVal = document.getElementById("lk-eff-val");
    var elEffSub = document.getElementById("lk-eff-sub");
    var elMarginal = document.getElementById("lk-marginal-note");
    var elCardWarn = document.getElementById("lk-card-warn");
    var elStatus = document.getElementById("lk-share-status");
    var elFallback = document.getElementById("lk-share-fallback");
    var elShareUrl = document.getElementById("lk-share-url");

    var barEls = {
      common: { pct: document.getElementById("lk-pct-common"), fill: document.getElementById("lk-fill-common") },
      rare: { pct: document.getElementById("lk-pct-rare"), fill: document.getElementById("lk-fill-rare") },
      epic: { pct: document.getElementById("lk-pct-epic"), fill: document.getElementById("lk-fill-epic") },
      legendary: { pct: document.getElementById("lk-pct-legendary"), fill: document.getElementById("lk-fill-legendary") }
    };

    var presetBtns = Array.prototype.slice.call(document.querySelectorAll("[data-lk-preset]"));

    function readState() {
      var fox = clampInt(elFox.value, 0, 500, 0);
      var tome = clampInt(elTome.value, 0, 300, 0);
      var clover = clampInt(elClover.value, 0, 100, 0);
      var cards = clampInt(elCards.value, 0, 50, 0);
      var chests = clampInt(elChests.value, 0, 500, 0);
      var extra = clampInt(elExtra.value, 0, 50000, 0);
      var ctx = CONTEXT_MULT[elCtx.value] ? elCtx.value : "standard";
      return { fox: fox, tome: tome, clover: clover, cards: cards, chests: chests, extra: extra, ctx: ctx };
    }

    function applyState(st) {
      elFox.value = String(clampInt(st.fox, 0, 500, 0));
      elTome.value = String(clampInt(st.tome, 0, 300, 0));
      elClover.value = String(clampInt(st.clover, 0, 100, 0));
      elCards.value = String(clampInt(st.cards, 0, 50, 0));
      elChests.value = String(clampInt(st.chests, 0, 500, 0));
      elExtra.value = String(clampInt(st.extra, 0, 50000, 0));
      setSelectSafe(elCtx, st.ctx || "standard", "standard");
    }

    function matchPreset(st) {
      var keys = Object.keys(PRESETS);
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        var p = PRESETS[k];
        if (
          p.fox === st.fox && p.tome === st.tome && p.clover === st.clover &&
          p.cards === st.cards && p.chests === st.chests && p.extra === st.extra &&
          p.ctx === st.ctx
        ) {
          return k;
        }
      }
      return null;
    }

    function buildShareUrl(st) {
      var base = window.location.origin + window.location.pathname;
      var matched = matchPreset(st);
      var params = new URLSearchParams();
      if (matched) {
        params.set("preset", matched);
      } else {
        params.set("fox", String(st.fox));
        params.set("tome", String(st.tome));
        params.set("clover", String(st.clover));
        params.set("cards", String(st.cards));
        params.set("chests", String(st.chests));
        params.set("extra", String(st.extra));
        if (st.ctx !== "standard") params.set("ctx", st.ctx);
      }
      return base + "?" + params.toString() + "#luck-calculator";
    }

    function render(syncHistory) {
      var st = readState();
      var foxLuck = st.fox * 1.5;
      var tomeLuck = st.tome * 8;
      var cloverLuck = st.clover * 10;
      var cardLuck = st.cards * st.chests * 2;
      var totalLuck = foxLuck + tomeLuck + cloverLuck + cardLuck + st.extra;

      var ctxInfo = CONTEXT_MULT[st.ctx] || CONTEXT_MULT.standard;
      var effectiveLuck = totalLuck * ctxInfo.mult;

      var odds = calcOdds(effectiveLuck);
      var plus100 = calcOdds(effectiveLuck + 100);
      var legGain = plus100.legendary - odds.legendary;

      elTotalVal.textContent = (Number.isInteger(totalLuck) ? totalLuck.toLocaleString("en-US") : totalLuck.toFixed(1)) + "%";
      elTotalSub.textContent = "Fox " + foxLuck.toFixed(1).replace(/\.0$/, "") + "% + Tome " + tomeLuck + "% + Clover " + cloverLuck + "% + Cards " + cardLuck + "% + Extra " + st.extra + "%";

      elEffVal.textContent = (Number.isInteger(effectiveLuck) ? effectiveLuck.toLocaleString("en-US") : effectiveLuck.toFixed(1)) + "%";
      elEffSub.textContent = ctxInfo.label;

      var keys = ["common", "rare", "epic", "legendary"];
      for (var i = 0; i < keys.length; i++) {
        var k = keys[i];
        var pct = odds[k];
        barEls[k].pct.textContent = pct.toFixed(2) + "%";
        barEls[k].fill.style.width = Math.max(0.5, Math.min(100, pct)).toFixed(2) + "%";
      }

      var returnTier = legGain >= 3.0 ? "high value" : (legGain >= 1.2 ? "moderate value" : "diminishing returns — prioritize Damage, Crit, or Attack Speed if survival is tight");
      elMarginal.textContent = "Next +100% Luck adds +" + legGain.toFixed(2) + " percentage points to Legendary odds (" + odds.legendary.toFixed(2) + "% -> " + plus100.legendary.toFixed(2) + "%): " + returnTier + ".";

      if (st.cards > 0) {
        var pricePct = st.cards * 10;
        elCardWarn.hidden = false;
        elCardWarn.textContent = "Green Credit Card trade-off (v1.0.49): " + st.cards + " card" + (st.cards > 1 ? "s add" : " adds") + " +" + pricePct + "% to chest prices. Pair with Gold Gain or stop stacking cards once chest costs outpace your income.";
      } else {
        elCardWarn.hidden = true;
      }

      var matched = matchPreset(st);
      for (var b = 0; b < presetBtns.length; b++) {
        var btn = presetBtns[b];
        btn.setAttribute("aria-pressed", btn.getAttribute("data-lk-preset") === matched ? "true" : "false");
      }

      var shareUrl = buildShareUrl(st);
      if (elShareUrl) elShareUrl.value = shareUrl;
      if (syncHistory && window.history && typeof window.history.replaceState === "function") {
        try {
          var rel = shareUrl.replace(window.location.origin, "");
          window.history.replaceState(null, "", rel);
        } catch (e) {
          // Ignore replaceState restriction on non-http origins
        }
      }
    }

    function loadFromQuery() {
      var params = new URLSearchParams(window.location.search);
      var presetKey = params.get("preset");
      if (presetKey && Object.prototype.hasOwnProperty.call(PRESETS, presetKey)) {
        applyState(PRESETS[presetKey]);
        render(false);
        return;
      }
      var hasAny = ["fox", "tome", "clover", "cards", "chests", "extra", "ctx"].some(function (k) {
        return params.has(k);
      });
      if (hasAny) {
        applyState({
          fox: clampInt(params.get("fox"), 0, 500, 0),
          tome: clampInt(params.get("tome"), 0, 300, 0),
          clover: clampInt(params.get("clover"), 0, 100, 0),
          cards: clampInt(params.get("cards"), 0, 50, 0),
          chests: clampInt(params.get("chests"), 0, 500, 0),
          extra: clampInt(params.get("extra"), 0, 50000, 0),
          ctx: CONTEXT_MULT[params.get("ctx")] ? params.get("ctx") : "standard"
        });
        render(false);
        return;
      }
      applyState(PRESETS.snowball);
      render(false);
    }

    [elFox, elTome, elClover, elCards, elChests, elExtra, elCtx].forEach(function (el) {
      el.addEventListener("input", function () { render(true); });
      el.addEventListener("change", function () { render(true); });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var k = btn.getAttribute("data-lk-preset");
        if (PRESETS[k]) {
          applyState(PRESETS[k]);
          render(true);
          elStatus.textContent = "Loaded preset: " + PRESETS[k].label + ".";
        }
      });
    });

    var resetBtn = document.getElementById("lk-reset-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyState(PRESETS.fresh);
        render(true);
        elStatus.textContent = "Reset calculator to 0% baseline.";
      });
    }

    var shareBtn = document.getElementById("lk-share-btn");
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var url = buildShareUrl(readState());
        elShareUrl.value = url;

        function showManual() {
          elFallback.hidden = false;
          elShareUrl.focus();
          elShareUrl.select();
          elStatus.textContent = "Copy manually from the link box below.";
        }

        try {
          if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
            navigator.clipboard.writeText(url).then(function () {
              elFallback.hidden = true;
              elStatus.textContent = "Share link copied to clipboard.";
            }, function () {
              var ok = false;
              try {
                elFallback.hidden = false;
                elShareUrl.select();
                ok = document.execCommand("copy") === true;
              } catch (e2) { ok = false; }
              if (ok) {
                elFallback.hidden = true;
                elStatus.textContent = "Share link copied to clipboard.";
              } else {
                showManual();
              }
            });
            return;
          }
        } catch (e) {
          // Fall through to execCommand fallback
        }

        var copied = false;
        try {
          elFallback.hidden = false;
          elShareUrl.select();
          copied = document.execCommand("copy") === true;
        } catch (e3) {
          copied = false;
        }
        if (copied) {
          elFallback.hidden = true;
          elStatus.textContent = "Share link copied to clipboard.";
        } else {
          showManual();
        }
      });
    }

    loadFromQuery();
  }

  // Expose pure calculation function for deterministic unit verification
  window.__megabonkLuckCalc = { calcOdds: calcOdds, PRESETS: PRESETS };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
