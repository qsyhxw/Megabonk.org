/* Megabonk /tr/guides/builds/ Turkish interactive filter & zero-storage URL sharing
 * Zero external requests, zero browser storage or cookies, safe URLSearchParams handling.
 */
(function () {
  "use strict";

  var MAX_Q = 60;

  function normSlug(raw) {
    return String(raw == null ? "" : raw).toLowerCase().trim().replace(/[^a-z0-9-]/g, "");
  }

  function setSelectSafe(selectEl, value, fallback) {
    if (!selectEl) return fallback;
    var target = String(value == null ? "" : value);
    for (var i = 0; i < selectEl.options.length; i++) {
      if (selectEl.options[i].value === target) {
        selectEl.selectedIndex = i;
        return target;
      }
    }
    for (var j = 0; j < selectEl.options.length; j++) {
      if (selectEl.options[j].value === fallback) {
        selectEl.selectedIndex = j;
        break;
      }
    }
    return fallback;
  }

  function initTrBuildsFilter() {
    var root = document.getElementById("tr-builds-workbench");
    if (!root) return;

    var charSelect = document.getElementById("tr-filter-character");
    var tierSelect = document.getElementById("tr-filter-tier");
    var styleSelect = document.getElementById("tr-filter-style");
    var searchInput = document.getElementById("tr-filter-search");
    var countEl = document.getElementById("tr-filter-count");
    var emptyEl = document.getElementById("tr-filter-empty");
    var shareBtn = document.getElementById("tr-filter-share");
    var resetBtn = document.getElementById("tr-filter-reset");
    var statusEl = document.getElementById("tr-filter-status");
    var fallbackWrap = document.getElementById("tr-share-fallback");
    var fallbackInput = document.getElementById("tr-share-url");
    var cards = Array.prototype.slice.call(root.querySelectorAll("[data-tr-card]"));

    if (!cards.length) return;

    var state = {
      character: "all",
      tier: "all",
      style: "all",
      q: ""
    };

    function buildShareUrl() {
      var params = new URLSearchParams();
      if (state.character && state.character !== "all") params.set("character", state.character);
      if (state.tier && state.tier !== "all") params.set("tier", state.tier);
      if (state.style && state.style !== "all") params.set("style", state.style);
      if (state.q && state.q.trim()) params.set("q", state.q.trim().slice(0, MAX_Q));
      var qs = params.toString();
      var base = window.location.origin + window.location.pathname;
      return qs ? base + "?" + qs + "#tr-builds-workbench" : base + "#tr-builds-workbench";
    }

    function syncUrl() {
      if (!window.history || typeof window.history.replaceState !== "function") return;
      try {
        var params = new URLSearchParams();
        if (state.character && state.character !== "all") params.set("character", state.character);
        if (state.tier && state.tier !== "all") params.set("tier", state.tier);
        if (state.style && state.style !== "all") params.set("style", state.style);
        if (state.q && state.q.trim()) params.set("q", state.q.trim().slice(0, MAX_Q));
        var qs = params.toString();
        var next = window.location.pathname + (qs ? "?" + qs : "") + (window.location.hash || "");
        window.history.replaceState(null, "", next);
      } catch (err) {
        // Ignore history restrictions in sandboxed viewers
      }
    }

    function applyFilter(updateHistory) {
      var qLower = state.q.slice(0, MAX_Q).trim().toLowerCase();
      var shown = 0;

      for (var i = 0; i < cards.length; i++) {
        var card = cards[i];
        var slug = card.getAttribute("data-slug") || "";
        var tier = card.getAttribute("data-tier") || "";
        var styles = (card.getAttribute("data-styles") || "").split(",");
        var haystack = card.getAttribute("data-search") || "";

        var ok = true;
        if (state.character !== "all" && slug !== state.character) ok = false;
        if (ok && state.tier !== "all" && tier !== state.tier) ok = false;
        if (ok && state.style !== "all" && styles.indexOf(state.style) === -1) ok = false;
        if (ok && qLower && haystack.indexOf(qLower) === -1) ok = false;

        card.hidden = !ok;
        if (ok) shown += 1;
      }

      if (countEl) {
        countEl.textContent = shown + " / " + cards.length + " karakter dizilimi g\u00f6steriliyor";
      }
      if (emptyEl) {
        emptyEl.hidden = shown > 0;
      }
      if (updateHistory) {
        syncUrl();
      }
    }

    function applyInitialParams() {
      var params = new URLSearchParams(window.location.search);
      var rawChar = normSlug(params.get("character") || params.get("entity") || "");
      var rawTier = String(params.get("tier") || "").toUpperCase().trim();
      var rawStyle = normSlug(params.get("style") || "");
      var rawQ = String(params.get("q") || "").slice(0, MAX_Q).trim();

      state.character = setSelectSafe(charSelect, rawChar || "all", "all");
      state.tier = setSelectSafe(tierSelect, rawTier || "all", "all");
      state.style = setSelectSafe(styleSelect, rawStyle || "all", "all");
      state.q = rawQ;
      if (searchInput) searchInput.value = rawQ;

      applyFilter(false);
      var hasActiveFilter = (
        state.character !== "all" ||
        state.tier !== "all" ||
        state.style !== "all" ||
        Boolean(state.q)
      );
      if (hasActiveFilter && !window.location.hash && typeof root.scrollIntoView === "function") {
        try {
          root.scrollIntoView({ block: "start" });
        } catch (err) {
          // Ignore scroll failures in headless stubs
        }
      }
    }

    function showShareFallback(url, msg) {
      if (statusEl) statusEl.textContent = msg;
      if (fallbackWrap && fallbackInput) {
        fallbackWrap.hidden = false;
        fallbackInput.value = url;
        try {
          fallbackInput.focus();
          fallbackInput.select();
        } catch (err) {
          // Ignore focus failures
        }
      }
    }

    function copyShareLink() {
      syncUrl();
      var url = buildShareUrl();
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        try {
          var p = navigator.clipboard.writeText(url);
          if (p && typeof p.then === "function") {
            p.then(function () {
              if (statusEl) statusEl.textContent = "Filtre ba\u011flant\u0131s\u0131 panoya kopyaland\u0131.";
              if (fallbackWrap) fallbackWrap.hidden = true;
            }, function () {
              showShareFallback(url, "Otomatik kopyalama engellendi; ba\u011flant\u0131y\u0131 manuel kopyalay\u0131n.");
            });
            return;
          }
        } catch (err) {
          // Fallback below
        }
      }
      try {
        if (fallbackWrap && fallbackInput) {
          fallbackWrap.hidden = false;
          fallbackInput.value = url;
          fallbackInput.focus();
          fallbackInput.select();
          var copied = document.execCommand && document.execCommand("copy") === true;
          if (copied) {
            if (statusEl) statusEl.textContent = "Filtre ba\u011flant\u0131s\u0131 kopyaland\u0131.";
            return;
          }
        }
      } catch (err) {
        // Fallback message below
      }
      showShareFallback(url, "Ba\u011flant\u0131y\u0131 a\u015fa\u011f\u0131daki alandan manuel kopyalay\u0131n.");
    }

    if (charSelect) {
      charSelect.addEventListener("change", function () {
        state.character = charSelect.value || "all";
        applyFilter(true);
      });
    }
    if (tierSelect) {
      tierSelect.addEventListener("change", function () {
        state.tier = tierSelect.value || "all";
        applyFilter(true);
      });
    }
    if (styleSelect) {
      styleSelect.addEventListener("change", function () {
        state.style = styleSelect.value || "all";
        applyFilter(true);
      });
    }
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        var nextQ = String(searchInput.value || "").slice(0, MAX_Q);
        if (searchInput.value !== nextQ) searchInput.value = nextQ;
        state.q = nextQ;
        if (state.q.trim() && state.character !== "all") {
          state.character = setSelectSafe(charSelect, "all", "all");
        }
        applyFilter(true);
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        state.character = setSelectSafe(charSelect, "all", "all");
        state.tier = setSelectSafe(tierSelect, "all", "all");
        state.style = setSelectSafe(styleSelect, "all", "all");
        state.q = "";
        if (searchInput) searchInput.value = "";
        if (statusEl) statusEl.textContent = "Filtreler s\u0131f\u0131rland\u0131.";
        if (fallbackWrap) fallbackWrap.hidden = true;
        applyFilter(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", copyShareLink);
    }

    applyInitialParams();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initTrBuildsFilter);
  } else {
    initTrBuildsFilter();
  }
})();
