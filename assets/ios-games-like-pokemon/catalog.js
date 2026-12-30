(function () {
  "use strict";

  function norm(s) {
    return (s || "").toLowerCase().replace(/\s+/g, " ").trim();
  }

  function rowText(tr) {
    var parts = [];
    var cells = tr.querySelectorAll("td");
    for (var i = 0; i < cells.length; i++) {
      parts.push((cells[i].textContent || "").trim());
    }
    if (tr.dataset.tags) parts.push(tr.dataset.tags);
    if (tr.dataset.slug) parts.push(tr.dataset.slug);
    return norm(parts.join(" "));
  }

  function copyText(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return false; });
    }
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(ta);
      return Promise.resolve(!!ok);
    } catch (e) {
      return Promise.resolve(false);
    }
  }

  function initWidget(root) {
    var table = root.querySelector("table.igp-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchInput = root.querySelector("[data-role='search']");
    var sortSelect = root.querySelector("[data-role='sort']");
    var resetBtn = root.querySelector("[data-role='reset']");
    var shareBtn = root.querySelector("[data-role='share']");
    var chips = Array.prototype.slice.call(root.querySelectorAll(".filter-chip[data-filter]"));
    var statusEl = root.querySelector("[data-role='status']");
    var emptyRow = tbody.querySelector("tr.empty-row");
    var totalCount = rows.length;
    var defaultSort = sortSelect ? (sortSelect.dataset.defaultSort || sortSelect.value || "rating-desc") : "rating-desc";
    var state = {
      filter: "all",
      query: "",
      sort: defaultSort,
      exactSlug: ""
    };

    function matchesFilter(tr, filterKey) {
      if (!filterKey || filterKey === "all") return true;
      var tags = (tr.dataset.tags || "").split(/\s+/).filter(Boolean);
      return tags.indexOf(filterKey) !== -1;
    }

    function compareRows(a, b, mode) {
      var ra = parseFloat(a.dataset.rating || "0") || 0;
      var rb = parseFloat(b.dataset.rating || "0") || 0;
      var ca = parseFloat(a.dataset.cost || "0") || 0;
      var cb = parseFloat(b.dataset.cost || "0") || 0;
      var va = parseInt(a.dataset.votes || "0", 10) || 0;
      var vb = parseInt(b.dataset.votes || "0", 10) || 0;
      var ua = a.dataset.updated || "";
      var ub = b.dataset.updated || "";
      var na = (a.dataset.name || "").toLowerCase();
      var nb = (b.dataset.name || "").toLowerCase();
      if (mode === "cost-asc") return ca - cb || rb - ra || na.localeCompare(nb);
      if (mode === "votes-desc") return vb - va || rb - ra || na.localeCompare(nb);
      if (mode === "updated-desc") return ub.localeCompare(ua) || rb - ra || na.localeCompare(nb);
      if (mode === "name-asc") return na.localeCompare(nb);
      return rb - ra || vb - va || na.localeCompare(nb);
    }

    function buildShareUrl() {
      var params = new URLSearchParams();
      if (state.filter && state.filter !== "all") params.set("filter", state.filter);
      if (state.exactSlug) {
        params.set("game", state.exactSlug);
      } else if (state.query && state.query.trim()) {
        params.set("q", state.query.trim());
      }
      if (state.sort && state.sort !== defaultSort) params.set("sort", state.sort);
      var qs = params.toString();
      var base = window.location.origin + window.location.pathname;
      return base + (qs ? "?" + qs : "") + "#catalog";
    }

    function syncUrl() {
      if (!window.history || typeof window.history.replaceState !== "function") return;
      try {
        var params = new URLSearchParams();
        if (state.filter && state.filter !== "all") params.set("filter", state.filter);
        if (state.exactSlug) {
          params.set("game", state.exactSlug);
        } else if (state.query && state.query.trim()) {
          params.set("q", state.query.trim());
        }
        if (state.sort && state.sort !== defaultSort) params.set("sort", state.sort);
        var qs = params.toString();
        var next = window.location.pathname + (qs ? "?" + qs : "") + (window.location.hash || "");
        window.history.replaceState(null, "", next);
      } catch (e) {}
    }

    function syncChips() {
      for (var i = 0; i < chips.length; i++) {
        var active = chips[i].dataset.filter === state.filter;
        chips[i].setAttribute("aria-pressed", active ? "true" : "false");
      }
    }

    function apply(shouldSyncUrl) {
      rows.sort(function (a, b) {
        return compareRows(a, b, state.sort);
      });
      var shown = 0;
      var q = norm(state.query);
      for (var i = 0; i < rows.length; i++) {
        var tr = rows[i];
        tbody.appendChild(tr);
        var ok = matchesFilter(tr, state.filter);
        if (ok && state.exactSlug) {
          ok = tr.dataset.slug === state.exactSlug;
        } else if (ok && q) {
          ok = rowText(tr).indexOf(q) !== -1;
        }
        tr.hidden = !ok;
        if (ok) shown += 1;
      }
      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        var extra = state.exactSlug ? " (filtered by game link — click Reset for all)" : "";
        statusEl.textContent = "Showing " + shown + " of " + totalCount + " verified App Store entries" + extra + ".";
      }
      syncChips();
      if (shouldSyncUrl) syncUrl();
    }

    function resetAll() {
      state.filter = "all";
      state.query = "";
      state.exactSlug = "";
      if (searchInput) searchInput.value = "";
      if (sortSelect) {
        sortSelect.value = defaultSort;
        state.sort = defaultSort;
      }
      rows.forEach(function (r) { r.classList.remove("row-highlight"); });
      apply(true);
    }

    function revealAnchorTarget(hash) {
      if (!hash || hash.length < 2) return;
      var id = decodeURIComponent(hash.slice(1));
      var target = document.getElementById(id);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        resetAll();
      }
      rows.forEach(function (r) { r.classList.remove("row-highlight"); });
      target.classList.add("row-highlight");
      if (typeof target.scrollIntoView === "function") {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    chips.forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.exactSlug = "";
        state.filter = btn.dataset.filter || "all";
        apply(true);
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.exactSlug = "";
        state.query = searchInput.value;
        apply(true);
      });
    }

    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        state.sort = sortSelect.value;
        apply(true);
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }

    if (shareBtn) {
      var origLabel = shareBtn.textContent || "Copy Share Link";
      var timer = null;
      shareBtn.addEventListener("click", function () {
        syncUrl();
        var url = buildShareUrl();
        copyText(url).then(function (ok) {
          if (timer) clearTimeout(timer);
          shareBtn.textContent = ok ? "Link Copied!" : "URL Ready in Bar";
          shareBtn.classList.add("is-copied");
          if (statusEl) {
            statusEl.textContent = ok
              ? "Copied shareable filter link to clipboard (no cookies or local storage used)."
              : "Shareable filter link updated in the browser address bar.";
          }
          timer = setTimeout(function () {
            shareBtn.textContent = origLabel;
            shareBtn.classList.remove("is-copied");
          }, 2200);
        });
      });
    }

    // URL query parameter pre-selection (?filter=...&game=...&q=...&sort=...)
    try {
      var params = new URLSearchParams(window.location.search);
      var pFilter = params.get("filter");
      if (pFilter && chips.some(function (c) { return c.dataset.filter === pFilter; })) {
        state.filter = pFilter;
      }
      var pGame = params.get("game");
      if (pGame) {
        var matched = rows.some(function (r) { return r.dataset.slug === pGame; });
        if (matched) {
          state.exactSlug = pGame;
        }
      }
      var pQ = params.get("q");
      if (pQ && !state.exactSlug) {
        state.query = pQ;
        if (searchInput) searchInput.value = pQ;
      }
      var pSort = params.get("sort");
      if (pSort && sortSelect) {
        var hasSort = Array.prototype.some.call(sortSelect.options, function (opt) { return opt.value === pSort; });
        if (hasSort) {
          sortSelect.value = pSort;
          state.sort = pSort;
        }
      }
    } catch (e) {}

    apply(false);

    // Support anchor jump unlocking hidden rows (03 §8)
    document.addEventListener("click", function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest("a[href^='#']") : null;
      if (!link) return;
      var href = link.getAttribute("href");
      if (href && href.length > 1) {
        revealAnchorTarget(href);
      }
    });
    window.addEventListener("hashchange", function () {
      revealAnchorTarget(window.location.hash);
    });
    if (window.location.hash) {
      revealAnchorTarget(window.location.hash);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var widgets = document.querySelectorAll("[data-igp-catalog]");
    for (var i = 0; i < widgets.length; i++) {
      initWidget(widgets[i]);
    }
  });
})();
