/* Pokémon Platinum Interactive Tools (Zero network, zero storage, safe textContent rendering) */
(function () {
  "use strict";

  var TIER_RANK = { "S+": 0, "S": 1, "A": 2, "B": 3, "C": 4, "D": 5 };
  var TIER_CLS = { "S+": "t-Sp", "S": "t-S", "A": "t-A", "B": "t-B", "C": "t-C", "D": "t-D" };

  function readPayload(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    try {
      return JSON.parse(el.textContent || "{}");
    } catch (e) {
      return null;
    }
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeTypePill(t) {
    return el("span", "type-pill tp-" + String(t).toLowerCase(), t);
  }

  /* 1. HUB: 210 Extended Sinnoh Dex Instant Lookup */
  function initHubLookup() {
    var data = readPayload("pt-dex-data");
    var grid = document.getElementById("dex-results");
    var qIn = document.getElementById("dex-q");
    var tSel = document.getElementById("dex-type");
    var finChk = document.getElementById("dex-final-only");
    var countEl = document.getElementById("dex-count");
    if (!data || !grid || !qIn || !tSel || !finChk || !countEl) return;

    function render() {
      var q = qIn.value.trim().toLowerCase();
      var typ = tSel.value;
      var onlyFin = finChk.checked;
      var matches = data.filter(function (p) {
        if (onlyFin && !p.is_final) return false;
        if (typ && p.types.indexOf(typ) === -1) return false;
        if (q) {
          var hay = (p.name + " #" + p.sinnoh_id + " " + p.types.join(" ") + " " + (p.story_tier || "")).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
      var showLimit = q || typ ? 60 : 24;
      var shown = matches.slice(0, showLimit);
      grid.textContent = "";
      if (!shown.length) {
        grid.appendChild(el("p", "", "No Sinnoh Pokémon match your current filter. Clear the search or switch type."));
      } else {
        shown.forEach(function (p) {
          var card = el("div", "dex-card");
          var img = document.createElement("img");
          img.className = "pkm-icon";
          img.src = p.icon;
          img.width = 44;
          img.height = 44;
          img.alt = "";
          img.loading = "lazy";
          card.appendChild(img);

          var info = el("div", "dex-info");
          var nm = el("span", "dex-name", "#" + String(p.sinnoh_id).padStart(3, "0") + " " + p.name);
          info.appendChild(nm);

          var pills = el("div");
          p.types.forEach(function (t) { pills.appendChild(makeTypePill(t)); });
          if (p.story_tier) {
            pills.appendChild(el("span", "tier-badge " + (TIER_CLS[p.story_tier] || "t-C"), p.story_tier));
          }
          info.appendChild(pills);

          var statsLine = el("div", "mon-sub", "BST " + p.bst + " · Spe " + p.spe + (p.is_final ? " · Final" : " · Pre-evo"));
          info.appendChild(statsLine);
          if (p.is_final) {
            var lnk = el("a", "", "View in Tier List");
            lnk.href = "/pokemon-platinum/tier-list/#mon-" + p.slug;
            lnk.style.fontSize = "0.8rem";
            info.appendChild(lnk);
          }
          card.appendChild(info);
          grid.appendChild(card);
        });
      }
      var extraNote = matches.length > shown.length ? " — narrow your search to view more entries (or open the Tier List for all 105 final evolutions)" : "";
      countEl.textContent = "Showing " + shown.length + " of " + matches.length + " matching Pokémon (" + data.length + " total in Extended Sinnoh Dex)" + extraNote;
    }

    qIn.addEventListener("input", render);
    tSel.addEventListener("change", render);
    finChk.addEventListener("change", render);
    render();
  }

  /* 2. TIER LIST: Dual-Mode (Story vs Hardcore Nuzlocke) + Multi-Filter + Hash Anchor Auto-Unlock */
  function initTierList() {
    var table = document.getElementById("pt-tier-table");
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var grid = document.getElementById("pt-tier-grid");
    var qIn = document.getElementById("tl-search");
    var tSel = document.getElementById("tl-type");
    var aSel = document.getElementById("tl-avail");
    var sortSel = document.getElementById("tl-sort");
    var noTradeChk = document.getElementById("tl-notrade");
    var noLegChk = document.getElementById("tl-noleg");
    var resetBtn = document.getElementById("tl-reset");
    var countEl = document.getElementById("tl-count");
    var modeBtns = Array.prototype.slice.call(document.querySelectorAll("[data-tier-mode]"));
    var modeBanner = document.getElementById("tl-mode-note");
    var emptyRow = document.getElementById("tl-empty-row");
    var currentMode = "story";

    function updateRowBadges() {
      rows.forEach(function (tr) {
        var tierVal = currentMode === "nuzlocke" ? tr.dataset.nuzlockeTier : tr.dataset.storyTier;
        var badge = tr.querySelector("[data-active-tier]");
        if (badge) {
          badge.textContent = tierVal;
          badge.className = "tier-badge " + (TIER_CLS[tierVal] || "t-C");
        }
      });
    }

    function rebuildTierGrid(visibleRows) {
      if (!grid) return;
      var buckets = { "S+": [], "S": [], "A": [], "B": [], "C": [], "D": [] };
      visibleRows.forEach(function (tr) {
        var tv = currentMode === "nuzlocke" ? tr.dataset.nuzlockeTier : tr.dataset.storyTier;
        if (buckets[tv]) buckets[tv].push(tr);
      });
      ["S+", "S", "A", "B", "C", "D"].forEach(function (tk) {
        var box = grid.querySelector('[data-tier-bucket="' + tk + '"]');
        if (!box) return;
        box.textContent = "";
        if (!buckets[tk].length) {
          box.appendChild(el("span", "mon-sub", "No Pokémon in this tier match active filters."));
          return;
        }
        buckets[tk].forEach(function (tr) {
          var a = el("a", "pkm-chip");
          a.href = "#mon-" + tr.dataset.slug;
          var img = document.createElement("img");
          img.className = "pkm-icon";
          img.src = tr.dataset.icon;
          img.width = 28;
          img.height = 28;
          img.alt = "";
          img.loading = "lazy";
          a.appendChild(img);
          a.appendChild(document.createTextNode(tr.dataset.name));
          box.appendChild(a);
        });
      });
    }

    function applyFilterAndSort() {
      var q = qIn ? qIn.value.trim().toLowerCase() : "";
      var typ = tSel ? tSel.value : "";
      var avail = aSel ? aSel.value : "";
      var sortBy = sortSel ? sortSel.value : "tier";
      var onlyNoTrade = noTradeChk ? noTradeChk.checked : false;
      var onlyNoLeg = noLegChk ? noLegChk.checked : false;

      updateRowBadges();

      var sorted = rows.slice().sort(function (a, b) {
        if (sortBy === "bst") return Number(b.dataset.bst) - Number(a.dataset.bst);
        if (sortBy === "spe") return Number(b.dataset.spe) - Number(a.dataset.spe);
        if (sortBy === "atk") return Number(b.dataset.atk) - Number(a.dataset.atk);
        if (sortBy === "spa") return Number(b.dataset.spa) - Number(a.dataset.spa);
        if (sortBy === "dex") return Number(a.dataset.dex) - Number(b.dataset.dex);
        var ta = currentMode === "nuzlocke" ? a.dataset.nuzlockeTier : a.dataset.storyTier;
        var tb = currentMode === "nuzlocke" ? b.dataset.nuzlockeTier : b.dataset.storyTier;
        if (TIER_RANK[ta] !== TIER_RANK[tb]) return TIER_RANK[ta] - TIER_RANK[tb];
        return Number(b.dataset.bst) - Number(a.dataset.bst);
      });

      var visible = [];
      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
        var ok = true;
        if (typ && tr.dataset.types.split(",").indexOf(typ) === -1) ok = false;
        if (avail && tr.dataset.avail !== avail) ok = false;
        if (onlyNoTrade && tr.dataset.notrade !== "true") ok = false;
        if (onlyNoLeg && tr.dataset.legendary === "true") ok = false;
        if (q) {
          var cells = Array.prototype.map.call(tr.cells, function (c) { return c.textContent; }).join(" ").toLowerCase();
          if (cells.indexOf(q) === -1) ok = false;
        }
        tr.hidden = !ok;
        if (!ok) tr.classList.remove("is-highlighted");
        if (ok) visible.push(tr);
      });
      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = visible.length > 0;
      }
      rebuildTierGrid(visible);
      if (countEl) {
        var modeLabel = currentMode === "nuzlocke" ? "Hardcore Nuzlocke" : "Standard Playthrough";
        countEl.textContent = "Showing " + visible.length + " of " + rows.length + " Sinnoh final evolutions (" + modeLabel + " rankings)";
      }
      if (modeBanner) {
        modeBanner.textContent = currentMode === "nuzlocke"
          ? "Hardcore Nuzlocke mode prioritizes survivability, Intimidate/Levitate pivoting, crit immunity, and guaranteed encounters under level caps."
          : "Standard Playthrough mode prioritizes story clear speed, early availability, HM/TM efficiency, and Gym + Champion Cynthia matchups.";
      }
    }

    function unlockAnchor(hash) {
      if (!hash || hash.indexOf("#mon-") !== 0) return;
      var target = document.getElementById(hash.slice(1));
      if (!target) return;
      if (target.hidden) {
        if (qIn) qIn.value = "";
        if (tSel) tSel.value = "";
        if (aSel) aSel.value = "";
        if (noTradeChk) noTradeChk.checked = false;
        if (noLegChk) noLegChk.checked = false;
        applyFilterAndSort();
      }
      rows.forEach(function (r) { r.classList.remove("is-highlighted"); });
      target.classList.add("is-highlighted");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    modeBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentMode = btn.dataset.tierMode;
        modeBtns.forEach(function (b) {
          var active = b.dataset.tierMode === currentMode;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        });
        applyFilterAndSort();
      });
    });

    if (qIn) qIn.addEventListener("input", applyFilterAndSort);
    if (tSel) tSel.addEventListener("change", applyFilterAndSort);
    if (aSel) aSel.addEventListener("change", applyFilterAndSort);
    if (sortSel) sortSel.addEventListener("change", applyFilterAndSort);
    if (noTradeChk) noTradeChk.addEventListener("change", applyFilterAndSort);
    if (noLegChk) noLegChk.addEventListener("change", applyFilterAndSort);
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        if (qIn) qIn.value = "";
        if (tSel) tSel.value = "";
        if (aSel) aSel.value = "";
        if (sortSel) sortSel.value = "tier";
        if (noTradeChk) noTradeChk.checked = false;
        if (noLegChk) noLegChk.checked = false;
        applyFilterAndSort();
      });
    }

    // Apply optional query params like ?mode=nuzlocke&type=Ice&notrade=1
    var sp = new URLSearchParams(window.location.search);
    if (sp.get("mode") === "nuzlocke") {
      currentMode = "nuzlocke";
      modeBtns.forEach(function (b) {
        var active = b.dataset.tierMode === "nuzlocke";
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-pressed", active ? "true" : "false");
      });
    }
    if (sp.get("type") && tSel) tSel.value = sp.get("type");
    if (sp.get("avail") && aSel) aSel.value = sp.get("avail");
    if (sp.get("notrade") === "1" && noTradeChk) noTradeChk.checked = true;

    applyFilterAndSort();

    document.addEventListener("click", function (ev) {
      var a = ev.target.closest('a[href^="#mon-"]');
      if (a) {
        ev.preventDefault();
        var h = a.getAttribute("href");
        history.replaceState(null, "", h);
        unlockAnchor(h);
      }
    });
    window.addEventListener("hashchange", function () { unlockAnchor(window.location.hash); });
    if (window.location.hash) unlockAnchor(window.location.hash);
  }

  /* 3. BEST TEAM: Interactive 6-Slot Gen 4 17-Type Weakness & Boss Coverage Calculator */
  function initTeamBuilder() {
    var payload = readPayload("pt-builder-data");
    var slotsEl = document.getElementById("tb-slots");
    var pickerEl = document.getElementById("tb-picker");
    var weakEl = document.getElementById("tb-weakness");
    var bossEl = document.getElementById("tb-boss-cov");
    var statusEl = document.getElementById("tb-status");
    var searchEl = document.getElementById("tb-search");
    var noTradeEl = document.getElementById("tb-notrade");
    var clearBtn = document.getElementById("tb-clear");
    if (!payload || !slotsEl || !pickerEl || !weakEl || !bossEl) return;

    var pool = payload.pool;
    var bySlug = {};
    pool.forEach(function (m) { bySlug[m.slug] = m; });
    var types = payload.types;
    var chart = payload.type_chart;
    var bossTypes = [
      { name: "Roark", type: "Rock" },
      { name: "Gardenia", type: "Grass" },
      { name: "Fantina", type: "Ghost" },
      { name: "Maylene", type: "Fighting" },
      { name: "Wake", type: "Water" },
      { name: "Byron", type: "Steel" },
      { name: "Candice", type: "Ice" },
      { name: "Volkner", type: "Electric" },
      { name: "Aaron", type: "Bug" },
      { name: "Bertha", type: "Ground" },
      { name: "Flint", type: "Fire" },
      { name: "Lucian", type: "Psychic" },
      { name: "Cynthia Ace", type: "Dragon" }
    ];

    var team = ["infernape", "staraptor", "garchomp", "gastrodon", "weavile", "magnezone"];

    function defMult(atkType, defTypes) {
      var m = 1.0;
      var row = chart[atkType] || {};
      defTypes.forEach(function (dt) {
        if (row[dt] !== undefined) m *= row[dt];
      });
      return m;
    }

    function renderAnalysis() {
      weakEl.textContent = "";
      bossEl.textContent = "";
      var mons = team.map(function (s) { return bySlug[s]; }).filter(Boolean);
      if (!mons.length) {
        weakEl.appendChild(el("p", "", "Select 1 to 6 Pokémon below (or load a starter preset) to inspect Gen 4 weaknesses."));
        bossEl.appendChild(el("p", "", "Boss coverage updates automatically as you build your squad."));
        return;
      }

      // Compute defensive profile across all 17 Gen 4 types (immunities tracked separately from resistances)
      var danger = [];
      var safe = [];
      types.forEach(function (atk) {
        var weakCnt = 0;
        var resistCnt = 0;
        var immuneCnt = 0;
        mons.forEach(function (m) {
          var mult = defMult(atk, m.types);
          if (mult > 1) weakCnt++;
          else if (mult === 0) immuneCnt++;
          else if (mult < 1) resistCnt++;
        });
        var defTotal = resistCnt + immuneCnt;
        if (weakCnt >= 3) {
          var defTxt = immuneCnt ? (resistCnt + " resist, " + immuneCnt + " immune") : (resistCnt + " resist");
          danger.push(atk + " (" + weakCnt + " weak, " + defTxt + ")");
        } else if (weakCnt === 0 && defTotal >= 2) {
          var sTxt = immuneCnt ? (resistCnt + " resist, " + immuneCnt + " immune") : (resistCnt + " resist");
          safe.push(atk + " (" + sTxt + ")");
        }
      });

      var tradeCount = mons.filter(function (m) { return !m.no_trade; }).length;
      var avgBst = Math.round(mons.reduce(function (a, m) { return a + m.bst; }, 0) / mons.length);

      weakEl.appendChild(el("p", "", "Average BST: " + avgBst + " · Trade evolutions required: " + tradeCount + " · Gen 4 Steel resists Ghost & Dark."));
      if (danger.length) {
        var ulD = el("ul");
        danger.forEach(function (txt) {
          var li = el("li", "", "Overlap warning: " + txt);
          li.style.color = "#991b1b";
          li.style.fontWeight = "700";
          ulD.appendChild(li);
        });
        weakEl.appendChild(ulD);
      } else {
        var okP = el("p", "", "No 3+ stacked type weaknesses detected across all 17 Gen 4 types.");
        okP.style.color = "#047857";
        okP.style.fontWeight = "700";
        weakEl.appendChild(okP);
      }
      if (safe.length) {
        weakEl.appendChild(el("p", "mon-sub", "Strong defensive walls: " + safe.slice(0, 6).join(" · ")));
      }
      weakEl.appendChild(el("p", "mon-sub", "Scope: calculated from base Gen 4 dual-types only (excludes abilities such as Levitate/Water Absorb and learned coverage moves)."));

      // Offensive STAB coverage against the 13 boss specialist single-types with type-specific TM advice
      var tmHints = {
        Rock: "Surf / Earthquake / Brick Break",
        Grass: "Flamethrower / Ice Beam / Fly",
        Ghost: "Shadow Ball / Dark Pulse",
        Fighting: "Psychic / Aerial Ace",
        Water: "Thunderbolt / Grass Knot",
        Steel: "Earthquake / Flamethrower / Brick Break",
        Ice: "Flamethrower / Brick Break / Rock Slide",
        Electric: "Earthquake",
        Bug: "Flamethrower / Aerial Ace / Rock Slide",
        Ground: "Surf / Ice Beam / Giga Drain",
        Fire: "Surf / Earthquake / Rock Slide",
        Psychic: "Shadow Ball / Dark Pulse / X-Scissor",
        Dragon: "Ice Beam / Dragon Claw"
      };
      var covered = [];
      var missing = [];
      bossTypes.forEach(function (b) {
        var hit = mons.some(function (m) {
          return m.types.some(function (mt) {
            var row = chart[mt] || {};
            return (row[b.type] || 1.0) > 1.0;
          });
        });
        if (hit) covered.push(b.name + " (" + b.type + ")");
        else missing.push(b.name + " (" + b.type + " -> " + (tmHints[b.type] || "Coverage TM") + ")");
      });

      bossEl.appendChild(el("p", "", "STAB super-effective coverage: " + covered.length + " / " + bossTypes.length + " Sinnoh boss specialties (primary boss type)."));
      if (missing.length) {
        var mp = el("p", "", "Fill gaps with coverage moves (TMs/HMs — verify individual learnsets & story timing): " + missing.join(" · "));
        mp.style.color = "#92400e";
        mp.style.fontWeight = "600";
        bossEl.appendChild(mp);
      } else {
        var fp = el("p", "", "100% STAB super-effective coverage across every Gym Leader, Elite Four specialty, and Cynthia's Dragon ace.");
        fp.style.color = "#047857";
        fp.style.fontWeight = "700";
        bossEl.appendChild(fp);
      }
    }

    function renderSlots() {
      slotsEl.textContent = "";
      for (var i = 0; i < 6; i++) {
        var slug = team[i];
        var m = slug ? bySlug[slug] : null;
        var box = el("div", "slot-box" + (m ? " is-filled" : ""));
        if (m) {
          var img = document.createElement("img");
          img.className = "pkm-icon";
          img.src = m.icon;
          img.width = 40;
          img.height = 40;
          img.alt = "";
          box.appendChild(img);
          box.appendChild(el("strong", "", m.name));
          var rm = el("button", "slot-rm", "Remove");
          rm.type = "button";
          (function (s) {
            rm.addEventListener("click", function () {
              team = team.filter(function (x) { return x !== s; });
              renderAll();
            });
          })(slug);
          box.appendChild(rm);
        } else {
          box.appendChild(el("span", "mon-sub", "Slot " + (i + 1)));
          box.appendChild(el("span", "mon-sub", "Empty"));
        }
        slotsEl.appendChild(box);
      }
      if (statusEl) {
        statusEl.textContent = "Active squad: " + team.length + " / 6 Pokémon selected.";
      }
    }

    function renderPicker() {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : "";
      var onlyNT = noTradeEl ? noTradeEl.checked : false;
      pickerEl.textContent = "";
      var list = pool.filter(function (m) {
        if (onlyNT && !m.no_trade) return false;
        if (q) {
          var hay = (m.name + " " + m.types.join(" ") + " " + m.story_tier).toLowerCase();
          if (hay.indexOf(q) === -1) return false;
        }
        return true;
      });
      if (!list.length) {
        pickerEl.appendChild(el("p", "", "No Pokémon match that filter."));
        return;
      }
      list.forEach(function (m) {
        var picked = team.indexOf(m.slug) !== -1;
        var btn = el("button", "pick-btn" + (picked ? " is-picked" : ""));
        btn.type = "button";
        btn.setAttribute("aria-pressed", picked ? "true" : "false");
        var img = document.createElement("img");
        img.className = "pkm-icon";
        img.src = m.icon;
        img.width = 28;
        img.height = 28;
        img.alt = "";
        img.loading = "lazy";
        btn.appendChild(img);
        btn.appendChild(el("span", "", m.name + " (" + m.story_tier + ")"));
        btn.addEventListener("click", function () {
          if (picked) {
            team = team.filter(function (x) { return x !== m.slug; });
          } else if (team.length < 6) {
            team.push(m.slug);
          } else if (statusEl) {
            statusEl.textContent = "Squad is full (6/6). Remove one Pokémon before adding " + m.name + ".";
            return;
          }
          renderAll();
        });
        pickerEl.appendChild(btn);
      });
    }

    function renderAll() {
      renderSlots();
      renderAnalysis();
      renderPicker();
    }

    Array.prototype.slice.call(document.querySelectorAll("[data-preset-team]")).forEach(function (btn) {
      btn.addEventListener("click", function () {
        var slugs = btn.dataset.presetTeam.split(",").filter(Boolean);
        team = slugs.slice(0, 6);
        renderAll();
        var tb = document.getElementById("team-builder");
        if (tb) tb.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });

    if (searchEl) searchEl.addEventListener("input", renderPicker);
    if (noTradeEl) noTradeEl.addEventListener("change", renderPicker);
    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        team = [];
        renderAll();
      });
    }

    renderAll();
  }

  /* 4. BOSSES: Group Filter + First Battle vs Post-Game Rematch Cap Toggle */
  function initBossFilter() {
    var btns = Array.prototype.slice.call(document.querySelectorAll("[data-boss-group]"));
    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-boss-card]"));
    var countEl = document.getElementById("boss-count");
    if (!btns.length || !cards.length) return;

    function filter(grp) {
      var vis = 0;
      cards.forEach(function (c) {
        var show = grp === "all" || c.dataset.bossCard === grp;
        c.hidden = !show;
        if (show) vis++;
      });
      if (countEl) {
        countEl.textContent = "Showing " + vis + " of " + cards.length + " major Platinum boss encounters.";
      }
    }

    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        btns.forEach(function (x) {
          var on = x === b;
          x.classList.toggle("is-active", on);
          x.setAttribute("aria-pressed", on ? "true" : "false");
        });
        filter(b.dataset.bossGroup);
      });
    });
    filter("all");
  }

  /* 5. GENERIC TABLE FILTER (Evolutions & Stones / HMs & TMs) */
  function initGenericTableFilter(cfg) {
    var table = document.getElementById(cfg.tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-row]"));
    var qIn = document.getElementById(cfg.searchId);
    var s1 = cfg.select1Id ? document.getElementById(cfg.select1Id) : null;
    var chk = cfg.checkId ? document.getElementById(cfg.checkId) : null;
    var countEl = document.getElementById(cfg.countId);
    var emptyRow = document.getElementById(cfg.emptyId);

    function apply() {
      var q = qIn ? qIn.value.trim().toLowerCase() : "";
      var v1 = s1 ? s1.value : "";
      var cv = chk ? chk.checked : false;
      var vis = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (v1 && tr.dataset.cat !== v1) ok = false;
        if (cv && tr.dataset.flag !== "true") ok = false;
        if (q) {
          var txt = Array.prototype.map.call(tr.cells, function (c) { return c.textContent; }).join(" ").toLowerCase();
          if (txt.indexOf(q) === -1) ok = false;
        }
        tr.hidden = !ok;
        if (ok) vis++;
      });
      if (emptyRow) emptyRow.hidden = vis > 0;
      if (countEl) countEl.textContent = "Showing " + vis + " of " + rows.length + " " + cfg.label;
    }

    if (qIn) qIn.addEventListener("input", apply);
    if (s1) s1.addEventListener("change", apply);
    if (chk) chk.addEventListener("change", apply);
    apply();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initHubLookup();
    initTierList();
    initTeamBuilder();
    initBossFilter();
    initGenericTableFilter({
      tableId: "evo-table", searchId: "evo-q", select1Id: "evo-method", checkId: "evo-notrade",
      countId: "evo-count", emptyId: "evo-empty", label: "special evolutions"
    });
    initGenericTableFilter({
      tableId: "tm-table", searchId: "tm-q", select1Id: "tm-cat", checkId: "tm-repeat",
      countId: "tm-count", emptyId: "tm-empty", label: "key offensive TMs"
    });
  });
})();
