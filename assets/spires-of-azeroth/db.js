/* Spires of Azeroth interactive database filter, sort, URL preselect, share-link copy and anchor unlock (zero-storage, zero deps). */
(function () {
  "use strict";

  function safeLower(str) {
    return (str || "").toString().trim().toLowerCase();
  }

  function rowSearchText(el) {
    if (el.dataset.search) return el.dataset.search.toLowerCase();
    if (el.tagName === "TR" && el.cells && el.cells.length) {
      var parts = [];
      for (var i = 0; i < el.cells.length; i++) {
        var t = (el.cells[i].textContent || "").trim();
        if (t) parts.push(t);
      }
      return parts.join(" ").toLowerCase();
    }
    return (el.textContent || "").replace(/\s+/g, " ").trim().toLowerCase();
  }

  function selectByValue(sel, rawVal) {
    if (!sel || !sel.options || rawVal == null) return false;
    var target = String(rawVal);
    for (var i = 0; i < sel.options.length; i++) {
      if (sel.options[i].value === target) {
        sel.selectedIndex = i;
        return true;
      }
    }
    var lower = target.toLowerCase();
    for (var j = 0; j < sel.options.length; j++) {
      if (sel.options[j].value.toLowerCase() === lower) {
        sel.selectedIndex = j;
        return true;
      }
    }
    return false;
  }

  function copyShareText(text, onDone) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(text).then(function () { onDone(true); }, function () { fallbackCopy(text, onDone); });
    } else {
      fallbackCopy(text, onDone);
    }
  }

  function fallbackCopy(text, onDone) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (_e) { ok = false; }
    document.body.removeChild(ta);
    onDone(ok);
  }

  var controllers = [];

  function initContainer(box) {
    var items = Array.prototype.slice.call(box.querySelectorAll("[data-filter-item]"));
    if (!items.length) return;
    var searchInput = box.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(box.querySelectorAll("select[data-filter-key]"));
    var sortSelect = box.querySelector("select[data-filter-sort]");
    var resetBtn = box.querySelector("[data-filter-reset]");
    var shareBtn = box.querySelector("[data-filter-share]");
    var countEl = box.querySelector("[data-filter-count]");
    var emptyEl = box.querySelector("[data-filter-empty]");
    var tbody = box.querySelector("tbody[data-filter-list]") || box.querySelector("[data-filter-list]");
    var entityParam = box.getAttribute("data-entity-param") || "entity";
    var unitLabel = box.getAttribute("data-unit-label") || "entries";
    var exactSlug = "";

    items.forEach(function (el, idx) {
      el._sazSearch = rowSearchText(el);
      el._sazOrder = idx;
    });

    function buildFilterUrl() {
      var params = new URLSearchParams();
      if (exactSlug) params.set(entityParam, exactSlug);
      var qVal = searchInput ? searchInput.value.trim() : "";
      if (qVal) params.set("q", qVal);
      selects.forEach(function (sel) {
        var v = sel.value;
        if (v && v !== "all") {
          var paramName = sel.getAttribute("data-url-param") || sel.getAttribute("data-filter-key");
          params.set(paramName, v);
        }
      });
      if (sortSelect && sortSelect.value && sortSelect.value !== "default") {
        params.set("sort", sortSelect.value);
      }
      var qs = params.toString();
      var hash = box.id ? "#" + box.id : "";
      return window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + hash;
    }

    function sortItems() {
      if (!sortSelect || !tbody) return;
      var mode = sortSelect.value || "default";
      var sorted = items.slice();
      sorted.sort(function (a, b) {
        if (mode === "name-asc") {
          return safeLower(a.dataset.name).localeCompare(safeLower(b.dataset.name));
        }
        if (mode === "name-desc") {
          return safeLower(b.dataset.name).localeCompare(safeLower(a.dataset.name));
        }
        if (mode === "cost-asc") {
          var ca = parseFloat(a.dataset.cost);
          var cb = parseFloat(b.dataset.cost);
          if (isNaN(ca)) ca = 99;
          if (isNaN(cb)) cb = 99;
          return ca !== cb ? ca - cb : safeLower(a.dataset.name).localeCompare(safeLower(b.dataset.name));
        }
        if (mode === "cost-desc") {
          var da = parseFloat(a.dataset.cost);
          var db = parseFloat(b.dataset.cost);
          if (isNaN(da)) da = -1;
          if (isNaN(db)) db = -1;
          return da !== db ? db - da : safeLower(a.dataset.name).localeCompare(safeLower(b.dataset.name));
        }
        if (mode === "tier-asc") {
          var ta = parseFloat(a.dataset.tier || "99");
          var tb = parseFloat(b.dataset.tier || "99");
          return ta !== tb ? ta - tb : a._sazOrder - b._sazOrder;
        }
        return a._sazOrder - b._sazOrder;
      });
      var frag = document.createDocumentFragment();
      sorted.forEach(function (el) {
        frag.appendChild(el);
      });
      if (emptyEl && emptyEl.parentNode === tbody) {
        frag.appendChild(emptyEl);
      }
      tbody.appendChild(frag);
    }

    function apply() {
      var q = searchInput ? safeLower(searchInput.value) : "";
      var activeFilters = selects.map(function (sel) {
        return { key: sel.getAttribute("data-filter-key"), val: safeLower(sel.value) };
      });
      var shown = 0;
      items.forEach(function (el) {
        var ok = true;
        if (exactSlug && safeLower(el.dataset.slug) !== exactSlug) {
          ok = false;
        }
        if (ok && q && el._sazSearch.indexOf(q) === -1) {
          ok = false;
        }
        if (ok) {
          for (var i = 0; i < activeFilters.length; i++) {
            var f = activeFilters[i];
            if (!f.val || f.val === "all") continue;
            var actual = safeLower(el.getAttribute("data-" + f.key));
            if (actual !== f.val) {
              ok = false;
              break;
            }
          }
        }
        el.hidden = !ok;
        if (ok) shown++;
      });

      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + items.length + " " + unitLabel;
      }
      if (emptyEl) {
        emptyEl.hidden = shown > 0;
      }
    }

    function resetAll() {
      exactSlug = "";
      if (searchInput) searchInput.value = "";
      selects.forEach(function (sel) {
        sel.selectedIndex = 0;
      });
      if (sortSelect) sortSelect.selectedIndex = 0;
      sortItems();
      apply();
    }

    try {
      var params = new URLSearchParams(window.location.search);
      var ent = params.get(entityParam);
      if (ent) {
        var wantSlug = safeLower(ent);
        var hasExact = items.some(function (el) {
          return safeLower(el.dataset.slug) === wantSlug;
        });
        if (hasExact) {
          exactSlug = wantSlug;
        } else if (searchInput) {
          searchInput.value = ent;
        }
      }
      var qParam = params.get("q");
      if (qParam && searchInput && !exactSlug) {
        searchInput.value = qParam;
      }
      selects.forEach(function (sel) {
        var paramName = sel.getAttribute("data-url-param") || sel.getAttribute("data-filter-key");
        var pv = params.get(paramName);
        if (pv !== null) {
          selectByValue(sel, pv);
        }
      });
      if (sortSelect) {
        var sv = params.get("sort");
        if (sv !== null) selectByValue(sortSelect, sv);
      }
    } catch (_e) {
      // Malformed query string falls back to default state
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        exactSlug = "";
        apply();
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener("change", apply);
    });
    if (sortSelect) {
      sortSelect.addEventListener("change", function () {
        sortItems();
        apply();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var url = buildFilterUrl();
        try {
          if (window.history && typeof window.history.replaceState === "function") {
            window.history.replaceState(null, "", url);
          }
        } catch (_e) {}
        copyShareText(url, function (ok) {
          var prev = shareBtn.dataset.origLabel || shareBtn.textContent;
          shareBtn.dataset.origLabel = prev;
          shareBtn.textContent = ok ? "Link copied!" : "URL updated";
          setTimeout(function () { shareBtn.textContent = prev; }, 2200);
        });
      });
    }
    box.addEventListener("click", function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest("[data-filter-reset-inline]") : null;
      if (btn) resetAll();
    });

    sortItems();
    apply();

    controllers.push({ box: box, resetAll: resetAll });
  }

  function unlockHashTarget(rawHash) {
    if (!rawHash || rawHash.length < 2) return;
    var id = "";
    try {
      id = decodeURIComponent(rawHash.slice(1));
    } catch (_e) {
      id = rawHash.slice(1);
    }
    if (!id) return;
    var target = document.getElementById(id);
    if (!target) return;
    var wasHidden = target.hidden;
    if (wasHidden) {
      controllers.forEach(function (ctrl) {
        if (ctrl.box.contains(target)) {
          ctrl.resetAll();
        }
      });
    }
    if (wasHidden && !target.hidden && typeof target.scrollIntoView === "function") {
      target.scrollIntoView({ behavior: "auto", block: "center" });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var boxes = document.querySelectorAll("[data-saz-filter]");
    for (var i = 0; i < boxes.length; i++) {
      initContainer(boxes[i]);
    }
    if (window.location.hash) {
      unlockHashTarget(window.location.hash);
    }
  });

  window.addEventListener("hashchange", function () {
    unlockHashTarget(window.location.hash);
  });

  document.addEventListener("click", function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
    if (!a) return;
    var href = a.getAttribute("href");
    if (href && href.length > 1) {
      unlockHashTarget(href);
    }
  });
})();
