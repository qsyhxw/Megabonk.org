(function () {
  "use strict";

  var MODE_META = {
    master_3v3: { label: "3v3 · Master Ball+", key: "m3" },
    all_3v3: { label: "3v3 · All Players", key: "a3" },
    master_6v6: { label: "6v6 · Master Ball+", key: "m6" },
    all_6v6: { label: "6v6 · All Players", key: "a6" }
  };

  function clearHighlight(container) {
    container.querySelectorAll(".is-highlight").forEach(function (el) {
      el.classList.remove("is-highlight");
    });
  }

  function highlightAndScroll(el, container) {
    if (!el) return;
    clearHighlight(container || document);
    el.classList.add("is-highlight");
    el.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  function initTierTool(panel) {
    var tabs = Array.from(panel.querySelectorAll(".pbg-mode-tab[data-mode]"));
    var searchInput = panel.querySelector("[data-pbg-search]");
    var tierSelect = panel.querySelector("[data-pbg-tier]");
    var typeSelect = panel.querySelector("[data-pbg-type]");
    var tagSelect = panel.querySelector("[data-pbg-tag]");
    var sortSelect = panel.querySelector("[data-pbg-sort]");
    var resetBtn = panel.querySelector("[data-pbg-reset]");
    var copyBtn = panel.querySelector("[data-pbg-copy-url]");
    var copyFeedback = panel.querySelector("[data-pbg-copy-feedback]");
    var statusEl = panel.querySelector("[data-pbg-status]");
    var sampleEl = panel.querySelector("[data-pbg-sample]");
    var tbody = panel.querySelector("tbody[data-pbg-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-fighter]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeMode = "master_3v3";
    var hasUserInteracted = false;

    var samples = {};
    tabs.forEach(function (t) {
      samples[t.getAttribute("data-mode")] = t.getAttribute("data-sample") || "";
    });

    function parseMetric(tr, modeKey) {
      var raw = tr.getAttribute("data-" + modeKey) || "";
      if (!raw) return null;
      var parts = raw.split("|");
      return {
        rank: parseInt(parts[0], 10) || 9999,
        tier: parts[1] || "NU",
        usage: parseFloat(parts[2]) || 0,
        winRate: parts[3] === "" ? null : parseFloat(parts[3]),
        uses: parseInt(parts[4], 10) || 0
      };
    }

    function applyRowMode(tr, metaKey) {
      var m = parseMetric(tr, metaKey);
      var moves = tr.getAttribute("data-" + metaKey + "-moves") || "";
      var rankCell = tr.querySelector("[data-col='rank']");
      var tierCell = tr.querySelector("[data-col='tier']");
      var usageCell = tr.querySelector("[data-col='usage']");
      var wrCell = tr.querySelector("[data-col='wr']");
      var usesCell = tr.querySelector("[data-col='uses']");
      var movesCell = tr.querySelector("[data-col='moves']");

      if (!m) {
        tr.setAttribute("data-cur-rank", "9999");
        tr.setAttribute("data-cur-tier", "");
        tr.setAttribute("data-cur-usage", "-1");
        tr.setAttribute("data-cur-wr", "-1");
        if (rankCell) rankCell.textContent = "—";
        if (tierCell) {
          tierCell.textContent = "—";
          tierCell.className = "pbg-utag u-NU";
        }
        if (usageCell) usageCell.textContent = "No sample";
        if (wrCell) wrCell.textContent = "—";
        if (usesCell) usesCell.textContent = "0";
        if (movesCell) movesCell.textContent = "No sample in this mode";
        return;
      }

      tr.setAttribute("data-cur-rank", String(m.rank));
      tr.setAttribute("data-cur-tier", m.tier);
      tr.setAttribute("data-cur-usage", String(m.usage));
      tr.setAttribute("data-cur-wr", m.winRate === null ? "-1" : String(m.winRate));

      if (rankCell) rankCell.textContent = String(m.rank);
      if (tierCell) {
        tierCell.textContent = m.tier;
        tierCell.className = "pbg-utag u-" + m.tier;
      }
      if (usageCell) usageCell.textContent = m.usage.toFixed(2) + "%";
      if (wrCell) wrCell.textContent = m.winRate === null ? "—" : m.winRate.toFixed(1) + "%";
      if (usesCell) usesCell.textContent = m.uses.toLocaleString("en-US");
      if (movesCell) movesCell.textContent = moves || "—";
    }

    function buildQueryString() {
      var params = new URLSearchParams();
      if (activeMode && activeMode !== "master_3v3") params.set("mode", activeMode);
      if (tierSelect && tierSelect.value) params.set("tier", tierSelect.value);
      if (typeSelect && typeSelect.value) params.set("type", typeSelect.value);
      if (tagSelect && tagSelect.value) params.set("filter", tagSelect.value);
      if (sortSelect && sortSelect.value && sortSelect.value !== "usage") params.set("sort", sortSelect.value);
      if (searchInput && searchInput.value.trim()) params.set("q", searchInput.value.trim());
      return params.toString();
    }

    function syncUrl() {
      if (!hasUserInteracted) return;
      var qs = buildQueryString();
      var base = window.location.pathname;
      var hash = window.location.hash || (qs ? "#all-fighters" : "");
      var nextUrl = qs ? base + "?" + qs + hash : base + (window.location.hash || "");
      try {
        history.replaceState(null, "", nextUrl);
      } catch (e) {
        /* ignore restricted history contexts */
      }
    }

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var m = params.get("mode");
      if (m && MODE_META[m]) activeMode = m;
      var tr = params.get("tier");
      if (tr && tierSelect) {
        Array.from(tierSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === tr.toLowerCase()) tierSelect.value = o.value;
        });
      }
      var tp = params.get("type");
      if (tp && typeSelect) {
        Array.from(typeSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === tp.toLowerCase()) typeSelect.value = o.value;
        });
      }
      var tg = params.get("filter");
      if (tg && tagSelect) {
        Array.from(tagSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === tg.toLowerCase()) tagSelect.value = o.value;
        });
      }
      var s = params.get("sort");
      if (s && sortSelect) {
        Array.from(sortSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === s.toLowerCase()) sortSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-mode") === activeMode;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
      if (sampleEl && samples[activeMode]) {
        sampleEl.textContent = samples[activeMode];
      }
    }

    function render() {
      syncTabs();
      var meta = MODE_META[activeMode] || MODE_META.master_3v3;
      allRows.forEach(function (tr) {
        applyRowMode(tr, meta.key);
      });

      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var wantTier = tierSelect ? tierSelect.value : "";
      var wantType = typeSelect ? typeSelect.value.toLowerCase() : "";
      var wantTag = tagSelect ? tagSelect.value : "";
      var sortKey = sortSelect ? sortSelect.value : "usage";

      var sorted = allRows.slice().sort(function (a, b) {
        if (sortKey === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (sortKey === "bst") {
          var ba = parseInt(a.getAttribute("data-bst"), 10) || 0;
          var bb = parseInt(b.getAttribute("data-bst"), 10) || 0;
          if (bb !== ba) return bb - ba;
          return parseInt(a.getAttribute("data-cur-rank"), 10) - parseInt(b.getAttribute("data-cur-rank"), 10);
        }
        if (sortKey === "winrate") {
          var wa = parseFloat(a.getAttribute("data-cur-wr"));
          var wb = parseFloat(b.getAttribute("data-cur-wr"));
          if (wb !== wa) return wb - wa;
          return parseFloat(b.getAttribute("data-cur-usage")) - parseFloat(a.getAttribute("data-cur-usage"));
        }
        var ua = parseFloat(a.getAttribute("data-cur-usage"));
        var ub = parseFloat(b.getAttribute("data-cur-usage"));
        if (ub !== ua) return ub - ua;
        return parseInt(a.getAttribute("data-cur-rank"), 10) - parseInt(b.getAttribute("data-cur-rank"), 10);
      });

      var shown = 0;
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
        var hay = Array.from(tr.cells).map(function (c) { return c.textContent.trim(); }).join(" ").toLowerCase();
        var rowTier = tr.getAttribute("data-cur-tier") || "";
        var rowTypes = (tr.getAttribute("data-types") || "").toLowerCase().split(",");
        var isMega = tr.getAttribute("data-mega") === "1";
        var isGmax = tr.getAttribute("data-gmax") === "1";
        var isLeg = tr.getAttribute("data-legend") === "1";
        var fillsGimmick = tr.getAttribute("data-gimmick") === "1";

        var ok = true;
        if (q && hay.indexOf(q) === -1) ok = false;
        if (wantTier && rowTier !== wantTier) ok = false;
        if (wantType && rowTypes.indexOf(wantType) === -1) ok = false;
        if (wantTag === "mega" && !isMega) ok = false;
        if (wantTag === "gmax" && !isGmax) ok = false;
        if (wantTag === "legend" && !isLeg) ok = false;
        if (wantTag === "free-legend" && !(isLeg && !fillsGimmick)) ok = false;

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + allRows.length + " fighters in " + meta.label + ".";
      }
      syncUrl();
    }

    function unlockAnchor(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !tbody.contains(target)) return;
      if (activeMode !== "master_3v3" || target.hidden) {
        activeMode = "master_3v3";
        if (searchInput) searchInput.value = "";
        if (tierSelect) tierSelect.value = "";
        if (typeSelect) typeSelect.value = "";
        if (tagSelect) tagSelect.value = "";
        if (sortSelect) sortSelect.value = "usage";
        render();
      }
      highlightAndScroll(target, tbody);
    }

    function triggerRender() {
      hasUserInteracted = true;
      render();
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeMode = t.getAttribute("data-mode");
        triggerRender();
      });
    });
    if (searchInput) searchInput.addEventListener("input", triggerRender);
    if (tierSelect) tierSelect.addEventListener("change", triggerRender);
    if (typeSelect) typeSelect.addEventListener("change", triggerRender);
    if (tagSelect) tagSelect.addEventListener("change", triggerRender);
    if (sortSelect) sortSelect.addEventListener("change", triggerRender);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeMode = "master_3v3";
        if (searchInput) searchInput.value = "";
        if (tierSelect) tierSelect.value = "";
        if (typeSelect) typeSelect.value = "";
        if (tagSelect) tagSelect.value = "";
        if (sortSelect) sortSelect.value = "usage";
        hasUserInteracted = true;
        render();
      });
    }
    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var qs = buildQueryString();
        var shareUrl = window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + "#all-fighters";
        var showMsg = function (msg) {
          if (copyFeedback) {
            copyFeedback.textContent = msg;
            setTimeout(function () { copyFeedback.textContent = ""; }, 2600);
          }
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(shareUrl).then(function () {
            showMsg("Filter URL copied!");
          }, function () {
            window.prompt("Copy this filter URL:", shareUrl);
          });
        } else {
          window.prompt("Copy this filter URL:", shareUrl);
        }
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#fighter-"]');
      if (!a) return;
      var id = a.getAttribute("href").slice(1);
      if (document.getElementById(id)) {
        ev.preventDefault();
        history.replaceState(null, "", "#" + id);
        unlockAnchor(id);
      }
    });

    window.addEventListener("hashchange", function () {
      var id = window.location.hash.replace(/^#/, "");
      if (id.indexOf("fighter-") === 0) unlockAnchor(id);
    });

    applyParams();
    render();
    if (window.location.hash && window.location.hash.indexOf("#fighter-") === 0) {
      unlockAnchor(window.location.hash.slice(1));
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-pbg-tier-tool]").forEach(initTierTool);
  });
})();
