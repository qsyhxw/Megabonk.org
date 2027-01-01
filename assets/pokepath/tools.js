(function () {
  "use strict";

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

  function initSimilarTool(panel) {
    var tabs = Array.from(panel.querySelectorAll(".pp-mode-tab[data-sim-mode]"));
    var searchInput = panel.querySelector("[data-sim-search]");
    var platformSelect = panel.querySelector("[data-sim-platform]");
    var sortSelect = panel.querySelector("[data-sim-sort]");
    var resetBtn = panel.querySelector("[data-sim-reset]");
    var statusEl = panel.querySelector("[data-sim-status]");
    var tbody = panel.querySelector("tbody[data-sim-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeMode = (tabs[0] && tabs[0].getAttribute("data-sim-mode")) || "all";
    var pinnedSlug = "";

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var m = params.get("mode");
      if (m && tabs.some(function (t) { return t.getAttribute("data-sim-mode") === m; })) {
        activeMode = m;
      }
      var pf = params.get("platform");
      if (pf && platformSelect) {
        Array.from(platformSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === pf.toLowerCase()) platformSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
      var ent = params.get("game");
      if (ent && allRows.some(function (r) { return r.getAttribute("data-slug") === ent; })) {
        pinnedSlug = ent;
      }
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-sim-mode") === activeMode;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
    }

    function compareRows(a, b, sortKey) {
      var ra = Number(a.getAttribute("data-order")) || 999;
      var rb = Number(b.getAttribute("data-order")) || 999;
      if (sortKey === "pick") return ra - rb;
      if (sortKey === "td-first") {
        var ta = a.getAttribute("data-category") === "tower-defense" ? 0 : 1;
        var tb = b.getAttribute("data-category") === "tower-defense" ? 0 : 1;
        if (ta !== tb) return ta - tb;
        return ra - rb;
      }
      if (sortKey === "guide-first") {
        var ga = a.getAttribute("data-has-guide") === "1" ? 0 : 1;
        var gb = b.getAttribute("data-has-guide") === "1" ? 0 : 1;
        if (ga !== gb) return ga - gb;
        return ra - rb;
      }
      if (sortKey === "name") {
        var na = (a.getAttribute("data-name") || "").toLowerCase();
        var nb = (b.getAttribute("data-name") || "").toLowerCase();
        if (na !== nb) return na.localeCompare(nb);
        return ra - rb;
      }
      return ra - rb;
    }

    function render() {
      syncTabs();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var pf = platformSelect ? platformSelect.value.toLowerCase() : "";
      var sk = sortSelect ? sortSelect.value : "pick";

      var sorted = allRows.slice().sort(function (a, b) {
        return compareRows(a, b, sk);
      });

      var shown = 0;
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
        var slug = tr.getAttribute("data-slug") || "";
        var tags = (tr.getAttribute("data-tags") || "").split(",");
        var plats = (tr.getAttribute("data-platforms") || "").toLowerCase().split(",");
        var hasGuide = tr.getAttribute("data-has-guide") === "1";
        var hay = Array.from(tr.cells)
          .map(function (c) { return c.textContent.trim(); })
          .join(" ")
          .toLowerCase();

        var ok = true;
        if (pinnedSlug) {
          ok = slug === pinnedSlug;
        }
        if (ok && activeMode !== "all" && tags.indexOf(activeMode) === -1) ok = false;
        if (ok && pf) {
          if (pf === "has-guide") {
            if (!hasGuide) ok = false;
          } else if (pf === "coop" || pf === "open-source") {
            if (tags.indexOf(pf) === -1) ok = false;
          } else if (plats.indexOf(pf) === -1) {
            ok = false;
          }
        }
        if (ok && q && hay.indexOf(q) === -1) ok = false;

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + allRows.length + " active Pokémon fan games like PokéPath TD.";
      }
    }

    function unlockAnchor(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        activeMode = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (platformSelect) platformSelect.value = "";
        render();
      }
      highlightAndScroll(target, tbody);
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeMode = t.getAttribute("data-sim-mode");
        render();
      });
    });
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        render();
      });
    }
    if (platformSelect) platformSelect.addEventListener("change", render);
    if (sortSelect) sortSelect.addEventListener("change", render);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeMode = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (platformSelect) platformSelect.value = "";
        if (sortSelect) sortSelect.value = "pick";
        render();
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#game-"]');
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
      if (id.indexOf("game-") === 0) unlockAnchor(id);
    });

    applyParams();
    render();
    if (window.location.hash && window.location.hash.indexOf("#game-") === 0) {
      unlockAnchor(window.location.hash.slice(1));
    }
  }

  function initDbTool(panel) {
    var noun = panel.getAttribute("data-db-noun") || "entries";
    var idPrefix = panel.getAttribute("data-db-prefix") || "row-";
    var tabs = Array.from(panel.querySelectorAll(".pp-mode-tab[data-db-tab]"));
    var searchInput = panel.querySelector("[data-db-search]");
    var filterSelect = panel.querySelector("[data-db-filter]");
    var sortSelect = panel.querySelector("[data-db-sort]");
    var resetBtn = panel.querySelector("[data-db-reset]");
    var statusEl = panel.querySelector("[data-db-status]");
    var tbody = panel.querySelector("tbody[data-db-body]");
    if (!tbody) return;

    var allRows = Array.from(tbody.querySelectorAll("tr[data-slug]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var activeTab = (tabs[0] && tabs[0].getAttribute("data-db-tab")) || "all";
    var defaultSort = (sortSelect && sortSelect.value) || "order";
    var pinnedSlug = "";

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var t = params.get("tab") || params.get("group") || params.get("category");
      if (t && tabs.some(function (b) { return b.getAttribute("data-db-tab") === t; })) {
        activeTab = t;
      }
      var f = params.get("filter") || params.get("world") || params.get("terrain");
      if (f && filterSelect) {
        Array.from(filterSelect.options).forEach(function (o) {
          if (o.value.toLowerCase() === f.toLowerCase()) filterSelect.value = o.value;
        });
      }
      var q = params.get("q");
      if (q && searchInput) searchInput.value = q;
      var ent = params.get("entity") || params.get("item") || params.get("pokemon") || params.get("route");
      if (ent && allRows.some(function (r) { return r.getAttribute("data-slug") === ent; })) {
        pinnedSlug = ent;
      }
    }

    function syncTabs() {
      tabs.forEach(function (t) {
        var on = t.getAttribute("data-db-tab") === activeTab;
        t.setAttribute("aria-pressed", on ? "true" : "false");
        t.classList.toggle("is-active", on);
      });
    }

    function compareRows(a, b, sortKey) {
      var ra = Number(a.getAttribute("data-order")) || 9999;
      var rb = Number(b.getAttribute("data-order")) || 9999;
      if (sortKey === "order") return ra - rb;
      if (sortKey === "name") {
        var na = (a.getAttribute("data-name") || "").toLowerCase();
        var nb = (b.getAttribute("data-name") || "").toLowerCase();
        if (na !== nb) return na.localeCompare(nb);
        return ra - rb;
      }
      if (sortKey === "num-desc" || sortKey === "num-asc") {
        var va = Number(a.getAttribute("data-num")) || 0;
        var vb = Number(b.getAttribute("data-num")) || 0;
        if (va !== vb) return sortKey === "num-desc" ? vb - va : va - vb;
        return ra - rb;
      }
      if (sortKey === "num2-desc" || sortKey === "num2-asc") {
        var wa = Number(a.getAttribute("data-num2")) || 0;
        var wb = Number(b.getAttribute("data-num2")) || 0;
        if (wa !== wb) return sortKey === "num2-desc" ? wb - wa : wa - wb;
        return ra - rb;
      }
      return ra - rb;
    }

    function render() {
      syncTabs();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var fv = filterSelect ? filterSelect.value.toLowerCase() : "";
      var sk = sortSelect ? sortSelect.value : defaultSort;

      var sorted = allRows.slice().sort(function (a, b) {
        return compareRows(a, b, sk);
      });

      var shown = 0;
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
        var slug = tr.getAttribute("data-slug") || "";
        var tabTags = (tr.getAttribute("data-tabs") || "").toLowerCase().split(",");
        var filterTags = (tr.getAttribute("data-filter") || "").toLowerCase().split(",");
        var hay = Array.from(tr.cells)
          .map(function (c) { return c.textContent.trim(); })
          .join(" ")
          .toLowerCase();

        var ok = true;
        if (pinnedSlug) {
          ok = slug === pinnedSlug;
        }
        if (ok && activeTab !== "all" && tabTags.indexOf(activeTab.toLowerCase()) === -1) {
          ok = false;
        }
        if (ok && fv && filterTags.indexOf(fv) === -1) {
          ok = false;
        }
        if (ok && q && hay.indexOf(q) === -1) {
          ok = false;
        }

        tr.hidden = !ok;
        if (ok) shown += 1;
      });

      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }
      if (statusEl) {
        statusEl.textContent = "Showing " + shown + " of " + allRows.length + " " + noun + ".";
      }
    }

    function unlockAnchor(hashId) {
      if (!hashId) return;
      var target = document.getElementById(hashId);
      if (!target || !tbody.contains(target)) return;
      if (target.hidden) {
        activeTab = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (filterSelect) filterSelect.value = "";
        render();
      }
      highlightAndScroll(target, tbody);
    }

    tabs.forEach(function (t) {
      t.addEventListener("click", function () {
        activeTab = t.getAttribute("data-db-tab");
        render();
      });
    });
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        pinnedSlug = "";
        render();
      });
    }
    if (filterSelect) filterSelect.addEventListener("change", render);
    if (sortSelect) sortSelect.addEventListener("change", render);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeTab = "all";
        pinnedSlug = "";
        if (searchInput) searchInput.value = "";
        if (filterSelect) filterSelect.value = "";
        if (sortSelect) sortSelect.value = defaultSort;
        render();
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#' + idPrefix + '"]');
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
      if (id.indexOf(idPrefix) === 0) unlockAnchor(id);
    });

    applyParams();
    render();
    if (window.location.hash && window.location.hash.indexOf("#" + idPrefix) === 0) {
      unlockAnchor(window.location.hash.slice(1));
    }
  }

  function initTeamBuilder(panel) {
    var dataEl = document.getElementById("pp-builder-data");
    if (!dataEl) return;
    var payload;
    try {
      payload = JSON.parse(dataEl.textContent || "{}");
    } catch (e) {
      return;
    }
    var units = Array.isArray(payload.units) ? payload.units : [];
    var presets = Array.isArray(payload.presets) ? payload.presets : [];
    var aura = payload.aura || { sunflora_power_mult: 1.2, comfey_recharge_mult: 0.85 };
    var bySlug = Object.create(null);
    units.forEach(function (u) { bySlug[u.slug] = u; });
    var presetById = Object.create(null);
    presets.forEach(function (p) { presetById[p.id] = p; });
    function hasOwn(map, key) {
      return typeof key === "string" && Object.prototype.hasOwnProperty.call(map, key);
    }

    var selects = Array.from(panel.querySelectorAll("select[data-tb-select]"));
    var terrainSelect = panel.querySelector("[data-tb-terrain]");
    var copyBtn = panel.querySelector("[data-tb-copy]");
    var clearBtn = panel.querySelector("[data-tb-clear]");
    var alertEl = panel.querySelector("[data-tb-alert]");
    var baseDpsEl = panel.querySelector("[data-tb-base-dps]");
    var auraDpsEl = panel.querySelector("[data-tb-aura-dps]");
    var auraNoteEl = panel.querySelector("[data-tb-aura-note]");
    var countEl = panel.querySelector("[data-tb-count]");
    var terrainNoteEl = panel.querySelector("[data-tb-terrain-note]");
    var coverageEl = panel.querySelector("[data-tb-coverage]");
    var presetNoteEl = panel.querySelector("[data-tb-preset-note]");
    var presetBtns = Array.from(panel.querySelectorAll("[data-tb-preset]"));

    var state = { slots: ["", "", "", "", "", ""], terrain: "all", presetId: "" };

    function fmtNum(n) {
      return Math.round(n).toLocaleString("en-US");
    }

    function showAlert(msg) {
      if (!alertEl) return;
      if (!msg) {
        alertEl.hidden = true;
        alertEl.textContent = "";
      } else {
        alertEl.hidden = false;
        alertEl.textContent = msg;
      }
    }

    function syncUrl() {
      var hasAny = state.slots.some(Boolean);
      var params = new URLSearchParams();
      if (state.presetId && hasOwn(presetById, state.presetId)) {
        var pr = presetById[state.presetId];
        var prSlots = ["", "", "", "", "", ""];
        (pr.team || []).slice(0, 6).forEach(function (s, idx) { prSlots[idx] = s; });
        var sameTeam = prSlots.every(function (s, idx) { return state.slots[idx] === s; });
        if (sameTeam && state.terrain === (pr.terrain || "all")) {
          params.set("preset", state.presetId);
        } else {
          state.presetId = "";
        }
      }
      if (!params.get("preset")) {
        if (hasAny) {
          params.set("team", state.slots.map(function (s) { return s || "-"; }).join(","));
        } else {
          params.set("team", "empty");
        }
        if (state.terrain && state.terrain !== "all") params.set("terrain", state.terrain);
      }
      var qs = params.toString();
      var nextUrl = window.location.pathname + (qs ? "?" + qs : "");
      try {
        history.replaceState(null, "", nextUrl);
      } catch (e) {}
    }

    function render(shouldSyncUrl) {
      var activeTerrain = state.terrain || "all";
      if (terrainSelect) terrainSelect.value = activeTerrain;

      var leadUnit = hasOwn(bySlug, state.slots[0]) ? bySlug[state.slots[0]] : null;
      var hasSunflora = state.slots.indexOf("sunflora") !== -1;
      var hasComfey = state.slots.indexOf("comfey") !== -1;
      var auraMult = (hasSunflora ? (aura.sunflora_power_mult || 1.2) : 1) * (hasComfey ? (1 / (aura.comfey_recharge_mult || 0.85)) : 1);

      var totalBase = 0;
      var filledCount = 0;
      var mismatches = [];
      var tagSet = Object.create(null);

      selects.forEach(function (sel, idx) {
        var slug = state.slots[idx] || "";
        sel.value = slug;
        var u = hasOwn(bySlug, slug) ? bySlug[slug] : null;
        var imgEl = panel.querySelector('[data-tb-slot-img="' + idx + '"]');
        var dpsEl = panel.querySelector('[data-tb-slot-dps="' + idx + '"]');
        var metaEl = panel.querySelector('[data-tb-slot-meta="' + idx + '"]');
        var slotBox = panel.querySelector('[data-tb-slot="' + idx + '"]');

        if (!u) {
          if (imgEl) { imgEl.src = "/assets/pokepath/logo.svg"; imgEl.alt = ""; }
          if (dpsEl) dpsEl.textContent = "0 DPS";
          if (metaEl) metaEl.textContent = "Choose a Build 1.8.2 unit";
          if (slotBox) slotBox.classList.remove("is-mismatch");
          return;
        }

        filledCount += 1;
        var effDps = Number(u.dps) || 0;
        var extraNote = "";
        if (u.slug === "ditto" && leadUnit && leadUnit.slug !== "ditto") {
          effDps = Number(leadUnit.dps) || 0;
          extraNote = "Copies Slot 1 (" + leadUnit.name + ")";
          (leadUnit.tags || []).forEach(function (t) { tagSet[t] = true; });
        }
        totalBase += effDps;
        (u.tags || []).forEach(function (t) { tagSet[t] = true; });

        var terrainOk = activeTerrain === "all" || (Array.isArray(u.terrain) && u.terrain.indexOf(activeTerrain) !== -1);
        if (!terrainOk) mismatches.push(u.name);
        if (slotBox) slotBox.classList.toggle("is-mismatch", !terrainOk);

        if (imgEl) { imgEl.src = u.icon; imgEl.alt = u.name; }
        if (dpsEl) dpsEl.textContent = effDps > 0 ? fmtNum(effDps) + " DPS" : "Support / Flex";
        if (metaEl) {
          var terTxt = (u.terrain || []).map(function (t) { return t.charAt(0).toUpperCase() + t.slice(1); }).join(", ");
          metaEl.textContent = (extraNote ? extraNote + " · " : u.role + " · ") + terTxt + (terrainOk ? "" : " (No " + activeTerrain + " tile)");
        }
      });

      var totalAura = totalBase * auraMult;
      if (baseDpsEl) baseDpsEl.textContent = fmtNum(totalBase);
      if (auraDpsEl) auraDpsEl.textContent = fmtNum(totalAura);
      if (auraNoteEl) {
        var bits = [];
        if (hasSunflora) bits.push("Sunflora ×1.20");
        if (hasComfey) bits.push("Comfey ÷0.85");
        auraNoteEl.textContent = bits.length ? bits.join(" + ") + " (×" + auraMult.toFixed(2) + ", assumes full overlap)" : "Add Sunflora (+20%) / Comfey (-15% CD)";
      }
      if (countEl) countEl.textContent = filledCount + " / 6";
      if (terrainNoteEl) {
        if (activeTerrain === "all") {
          terrainNoteEl.textContent = "Mixed-terrain map view (pick a tile type to filter)";
        } else if (mismatches.length === 0) {
          terrainNoteEl.textContent = "All filled slots fit " + activeTerrain + " tiles";
        } else {
          terrainNoteEl.textContent = "Cannot place on " + activeTerrain + ": " + mismatches.join(", ");
        }
      }

      if (coverageEl) {
        var checks = [
          ["Armor Break", !!tagSet["armor"]],
          ["Invisibility Reveal", !!tagSet["reveal"]],
          ["AoE / Swarm", !!tagSet["aoe"]],
          ["Stun / Slow CC", !!(tagSet["stun"] || tagSet["slow"])],
          ["Aura Support", !!tagSet["aura"]],
          ["Gold Greed", !!tagSet["gold"]]
        ];
        coverageEl.innerHTML = checks.map(function (c) {
          return '<span class="pp-cov-pill ' + (c[1] ? "is-hit" : "is-miss") + '">' + (c[1] ? "✓ " : "— ") + c[0] + "</span>";
        }).join("");
      }

      presetBtns.forEach(function (b) {
        var on = b.getAttribute("data-tb-preset") === state.presetId;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-pressed", on ? "true" : "false");
      });

      if (presetNoteEl) {
        var pr = (state.presetId && hasOwn(presetById, state.presetId)) ? presetById[state.presetId] : null;
        if (pr) {
          presetNoteEl.hidden = false;
          presetNoteEl.innerHTML = '<strong>Preset active:</strong> ' + pr.note + (pr.guide_href ? ' <a href="' + pr.guide_href + '">Open full guide →</a>' : "");
        } else {
          presetNoteEl.hidden = true;
          presetNoteEl.textContent = "";
        }
      }

      if (shouldSyncUrl) syncUrl();
    }

    function applyPreset(id, shouldSync) {
      if (!hasOwn(presetById, id)) return false;
      var pr = presetById[id];
      state.presetId = id;
      state.terrain = pr.terrain || "all";
      state.slots = ["", "", "", "", "", ""];
      var seen = Object.create(null);
      var idx = 0;
      (pr.team || []).forEach(function (sl) {
        if (idx < 6 && hasOwn(bySlug, sl) && !seen[sl]) {
          state.slots[idx] = sl;
          seen[sl] = true;
          idx += 1;
        }
      });
      showAlert("");
      render(shouldSync);
      return true;
    }

    function applyParams() {
      var params = new URLSearchParams(window.location.search);
      var pr = params.get("preset");
      if (pr && hasOwn(presetById, pr)) {
        applyPreset(pr, false);
        return;
      }
      var hasTerrainParam = params.has("terrain");
      var ter = (params.get("terrain") || "").toLowerCase();
      if (["all", "field", "grass", "water", "mountain"].indexOf(ter) !== -1) {
        state.terrain = ter;
      }
      if (params.has("team")) {
        var teamRaw = (params.get("team") || "").trim();
        state.slots = ["", "", "", "", "", ""];
        if (teamRaw && teamRaw.toLowerCase() !== "empty") {
          var seen = Object.create(null);
          var dupes = [];
          teamRaw.split(",").slice(0, 6).forEach(function (raw, pos) {
            var sl = raw.trim().toLowerCase();
            if (!sl || sl === "-") return;
            if (!hasOwn(bySlug, sl)) return;
            if (seen[sl]) {
              dupes.push(bySlug[sl].name);
              return;
            }
            seen[sl] = true;
            state.slots[pos] = sl;
          });
          if (dupes.length) {
            showAlert("Removed duplicate Pokémon from shared URL: " + dupes.join(", ") + ".");
          }
        }
        render(false);
        return;
      }
      if (hasTerrainParam) {
        state.slots = ["", "", "", "", "", ""];
        render(false);
        return;
      }
      // Default to Route 2-1 Moltres preset on fresh open so users immediately see live math
      if (presets[0]) {
        applyPreset(presets[0].id, false);
      } else {
        render(false);
      }
    }

    selects.forEach(function (sel, idx) {
      sel.addEventListener("change", function () {
        var next = sel.value;
        if (next) {
          var existingIdx = state.slots.indexOf(next);
          if (existingIdx !== -1 && existingIdx !== idx) {
            var nm = bySlug[next] ? bySlug[next].name : next;
            sel.value = state.slots[idx];
            showAlert("Duplicate blocked: " + nm + " is already in Slot " + (existingIdx + 1) + ". Put it in Slot 1 and pick Ditto to mirror it.");
            return;
          }
        }
        state.slots[idx] = next;
        state.presetId = "";
        showAlert("");
        render(true);
      });
    });

    if (terrainSelect) {
      terrainSelect.addEventListener("change", function () {
        state.terrain = terrainSelect.value || "all";
        showAlert("");
        render(true);
      });
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-tb-preset"), true);
      });
    });

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        state.slots = ["", "", "", "", "", ""];
        state.presetId = "";
        state.terrain = "all";
        showAlert("Cleared all 6 slots.");
        render(true);
      });
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        syncUrl();
        var fullUrl = window.location.href;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(fullUrl).then(function () {
            showAlert("Share link copied to clipboard: " + fullUrl);
          }, function () {
            showAlert("Share URL updated in address bar: " + fullUrl);
          });
        } else {
          showAlert("Share URL updated in address bar: " + fullUrl);
        }
      });
    }

    applyParams();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-similar-tool]").forEach(initSimilarTool);
    document.querySelectorAll("[data-db-tool]").forEach(initDbTool);
    document.querySelectorAll("[data-team-builder]").forEach(initTeamBuilder);
  });
})();
