/* Pokémon UNITE local interactive filters, roster lookup & zero-storage Build Planner. */
(function () {
  "use strict";

  var DEEP_GUIDES = {
    blastoise: "/pokemon-unite/builds/blastoise/",
    umbreon: "/pokemon-unite/builds/umbreon/",
    decidueye: "/pokemon-unite/builds/decidueye/"
  };

  function norm(s) {
    return String(s || "").toLowerCase().trim();
  }

  function qsParam(key) {
    try {
      return new URLSearchParams(window.location.search).get(key) || "";
    } catch (_) {
      return "";
    }
  }

  function selectOptionSafe(sel, val) {
    if (!sel || !val) return false;
    var target = norm(val);
    for (var i = 0; i < sel.options.length; i++) {
      if (norm(sel.options[i].value) === target) {
        sel.value = sel.options[i].value;
        return true;
      }
    }
    return false;
  }

  function copyTextSafe(text, statusEl, okMsg) {
    function report(msg) {
      if (statusEl) statusEl.textContent = msg;
    }
    function fallback() {
      var ok = false;
      var ta = null;
      try {
        ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.top = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        ta.setSelectionRange(0, text.length);
        ok = document.execCommand("copy") === true;
      } catch (_) {
        ok = false;
      } finally {
        if (ta && ta.parentNode) {
          ta.parentNode.removeChild(ta);
        }
      }
      report(ok ? okMsg : "Copy manually: " + text);
    }
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard.writeText(text).then(
          function () { report(okMsg); },
          function () { fallback(); }
        );
        return;
      }
    } catch (_) {
      // fall through to execCommand fallback
    }
    fallback();
  }

  /* 1. Hub 103-Pokemon Live Roster Lookup */
  function initHubLookup() {
    var box = document.querySelector("[data-unite-hub-lookup]");
    if (!box) return;
    var input = box.querySelector("[data-lookup-q]");
    var roleBtns = Array.prototype.slice.call(box.querySelectorAll("[data-lookup-role]"));
    var statusEl = box.querySelector("[data-lookup-count]");
    var grid = box.querySelector("[data-lookup-results]");
    var dataEl = document.getElementById("unite-roster-json");
    if (!input || !grid || !dataEl) return;

    var roster = [];
    try {
      roster = JSON.parse(dataEl.textContent || "[]");
    } catch (_) {
      return;
    }

    var activeRole = "All";

    function render() {
      var q = norm(input.value);
      var matches = roster.filter(function (p) {
        if (activeRole !== "All" && p.role !== activeRole) return false;
        if (!q) return true;
        var hay = [p.name, p.slug, p.role, p.damage, p.solo, p.comp, p.moves, p.items].join(" ").toLowerCase();
        return hay.indexOf(q) !== -1;
      });

      var limit = q ? 24 : 12;
      var shown = matches.slice(0, limit);
      grid.textContent = "";

      if (shown.length === 0) {
        var empty = document.createElement("p");
        empty.className = "build-note";
        empty.textContent = "No Pokémon matched that filter. Try clearing the search box or switching role.";
        grid.appendChild(empty);
      } else {
        shown.forEach(function (p) {
          var card = document.createElement("article");
          card.className = "lookup-card";

          var top = document.createElement("div");
          top.className = "lookup-card-top";
          var img = document.createElement("img");
          img.src = p.icon;
          img.width = 44;
          img.height = 44;
          img.alt = "";
          img.loading = "lazy";
          top.appendChild(img);

          var info = document.createElement("div");
          var nm = document.createElement("span");
          nm.className = "lookup-card-name";
          nm.textContent = p.name;
          var sub = document.createElement("span");
          sub.className = "lookup-card-sub";
          sub.textContent = p.role + " · " + p.damage + " · SoloQ " + p.solo + " / 5-Stack " + p.comp;
          info.appendChild(nm);
          info.appendChild(sub);
          top.appendChild(info);
          card.appendChild(top);

          var detail = document.createElement("div");
          detail.className = "lookup-card-sub";
          detail.textContent = p.moves + " | " + p.items;
          card.appendChild(detail);

          var links = document.createElement("div");
          links.className = "lookup-card-links";
          var a1 = document.createElement("a");
          if (DEEP_GUIDES[p.slug]) {
            a1.href = DEEP_GUIDES[p.slug];
            a1.textContent = "Deep build guide";
          } else {
            a1.href = "/pokemon-unite/builds/?pokemon=" + encodeURIComponent(p.slug) + "#build-" + p.slug;
            a1.textContent = "Full build";
          }
          var aPlan = document.createElement("a");
          aPlan.href = "/pokemon-unite/build-planner/?pokemon=" + encodeURIComponent(p.slug);
          aPlan.textContent = "Planner";
          var a2 = document.createElement("a");
          a2.href = "/pokemon-unite/tier-list/#unit-" + p.slug;
          a2.textContent = "Tier";
          var a3 = document.createElement("a");
          a3.href = "/pokemon-unite/emblems/?pokemon=" + encodeURIComponent(p.slug) + "#emblem-" + p.slug;
          a3.textContent = "Emblems";
          links.appendChild(a1);
          links.appendChild(aPlan);
          links.appendChild(a2);
          links.appendChild(a3);
          card.appendChild(links);

          grid.appendChild(card);
        });
      }

      if (statusEl) {
        statusEl.textContent =
          "Showing " + shown.length + " of " + matches.length + " matching Pokémon (" + roster.length + " total in Patch 1.25.1.2).";
      }
    }

    input.addEventListener("input", render);
    roleBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeRole = btn.getAttribute("data-lookup-role") || "All";
        roleBtns.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        render();
      });
    });

    render();
  }

  /* 2. Tier List Dual-Mode Switcher + Filter (table + grid synced) + Share Link + Anchor Unlock */
  function initTierList() {
    var root = document.querySelector("[data-unite-tier-tool]");
    if (!root) return;

    var modeBtns = Array.prototype.slice.call(root.querySelectorAll("[data-tier-mode]"));
    var gridSolo = document.getElementById("tier-grid-solo");
    var gridComp = document.getElementById("tier-grid-comp");
    var qInput = root.querySelector("[data-filter-q]");
    var roleSel = root.querySelector("[data-filter-role]");
    var dmgSel = root.querySelector("[data-filter-dmg]");
    var patchSel = root.querySelector("[data-filter-patch]");
    var resetBtn = root.querySelector("[data-filter-reset]");
    var shareBtn = root.querySelector("[data-filter-share]");
    var shareStatus = root.querySelector("[data-share-status]");
    var countEl = root.querySelector("[data-filter-count]");
    var rows = Array.prototype.slice.call(document.querySelectorAll("#roster-table tbody tr[data-slug]"));
    var emptyRow = document.querySelector("#roster-table tbody tr.empty-row");
    var chips = Array.prototype.slice.call(document.querySelectorAll(".tier-grid .unit-chip"));
    var tierRows = Array.prototype.slice.call(document.querySelectorAll(".tier-grid .tier-row"));

    var currentMode = qsParam("mode") === "comp" ? "comp" : "solo";

    function buildShareUrl() {
      var params = new URLSearchParams();
      if (currentMode === "comp") params.set("mode", "comp");
      if (roleSel && roleSel.value !== "All") params.set("role", roleSel.value);
      if (dmgSel && dmgSel.value !== "All") params.set("dmg", dmgSel.value);
      if (patchSel && patchSel.value !== "All") params.set("patch", patchSel.value);
      if (qInput && qInput.value.trim()) params.set("q", qInput.value.trim());
      var qs = params.toString();
      return window.location.origin + window.location.pathname + (qs ? "?" + qs : "");
    }

    function setMode(mode) {
      currentMode = mode === "comp" ? "comp" : "solo";
      if (gridSolo) gridSolo.hidden = currentMode !== "solo";
      if (gridComp) gridComp.hidden = currentMode !== "comp";
      modeBtns.forEach(function (btn) {
        var on = btn.getAttribute("data-tier-mode") === currentMode;
        btn.classList.toggle("is-active", on);
        btn.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    function applyFilters() {
      var q = norm(qInput ? qInput.value : "");
      var role = roleSel ? roleSel.value : "All";
      var dmg = dmgSel ? dmgSel.value : "All";
      var patch = patchSel ? patchSel.value : "All";

      var visible = 0;
      rows.forEach(function (tr) {
        var ok = true;
        if (role !== "All" && tr.getAttribute("data-role") !== role) ok = false;
        if (dmg !== "All" && tr.getAttribute("data-dmg") !== dmg) ok = false;
        if (patch === "changed" && !tr.getAttribute("data-patch")) ok = false;
        if (patch === "tbd" && tr.getAttribute("data-solo") !== "TBD" && tr.getAttribute("data-comp") !== "TBD") ok = false;
        if (ok && q) {
          var slug = tr.getAttribute("data-slug") || "";
          var text = (slug + " " + Array.prototype.map.call(tr.cells, function (c) { return c.textContent; }).join(" ")).toLowerCase();
          if (text.indexOf(q) === -1) ok = false;
        }
        tr.hidden = !ok;
        if (ok) visible++;
      });

      chips.forEach(function (chip) {
        var ok = true;
        if (role !== "All" && chip.getAttribute("data-role") !== role) ok = false;
        if (dmg !== "All" && chip.getAttribute("data-dmg") !== dmg) ok = false;
        if (patch === "changed" && !chip.getAttribute("data-patch")) ok = false;
        if (patch === "tbd" && chip.getAttribute("data-solo") !== "TBD" && chip.getAttribute("data-comp") !== "TBD") ok = false;
        if (ok && q) {
          var cslug = chip.getAttribute("data-slug") || "";
          if ((cslug + " " + norm(chip.textContent)).indexOf(q) === -1) ok = false;
        }
        chip.hidden = !ok;
      });

      tierRows.forEach(function (row) {
        var anyVis = Array.prototype.some.call(row.querySelectorAll(".unit-chip"), function (c) { return !c.hidden; });
        row.hidden = !anyVis;
      });

      if (emptyRow) emptyRow.hidden = visible > 0;
      if (countEl) {
        countEl.textContent = "Showing " + visible + " of " + rows.length + " Pokémon.";
      }
    }

    function resetAll() {
      if (qInput) qInput.value = "";
      if (roleSel) roleSel.value = "All";
      if (dmgSel) dmgSel.value = "All";
      if (patchSel) patchSel.value = "All";
      if (shareStatus) shareStatus.textContent = "";
      applyFilters();
    }

    function unlockHashTarget() {
      var hash = window.location.hash;
      if (!hash || hash.length < 2) return;
      var target = document.getElementById(hash.slice(1));
      if (target && target.hidden) {
        resetAll();
        if (typeof target.scrollIntoView === "function") {
          target.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }
    }

    modeBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        setMode(btn.getAttribute("data-tier-mode"));
      });
    });

    if (qInput) qInput.addEventListener("input", applyFilters);
    if (roleSel) roleSel.addEventListener("change", applyFilters);
    if (dmgSel) dmgSel.addEventListener("change", applyFilters);
    if (patchSel) patchSel.addEventListener("change", applyFilters);
    if (resetBtn) resetBtn.addEventListener("click", resetAll);
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var url = buildShareUrl();
        try { window.history.replaceState(null, "", url); } catch (_) {}
        copyTextSafe(url, shareStatus, "Filter link copied to clipboard.");
      });
    }

    selectOptionSafe(roleSel, qsParam("role"));
    selectOptionSafe(dmgSel, qsParam("dmg"));
    selectOptionSafe(patchSel, qsParam("patch"));
    var urlQ = qsParam("q");
    if (urlQ && qInput) qInput.value = urlQ;

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var href = chip.getAttribute("href") || "";
        if (href.charAt(0) === "#") {
          var t = document.getElementById(href.slice(1));
          if (t && t.hidden) resetAll();
        }
      });
    });

    window.addEventListener("hashchange", unlockHashTarget);
    setMode(currentMode);
    applyFilters();
    unlockHashTarget();
  }

  /* 3. Generic Filterable Cards or Table Tool (Builds, Held Items, Emblems) + Share Link */
  function initGenericFilters() {
    var tools = Array.prototype.slice.call(document.querySelectorAll("[data-unite-filter-tool]"));
    tools.forEach(function (tool) {
      var targetSel = tool.getAttribute("data-target-selector");
      var qInput = tool.querySelector("[data-filter-q]");
      var selects = Array.prototype.slice.call(tool.querySelectorAll("select[data-filter-attr]"));
      var resetBtn = tool.querySelector("[data-filter-reset]");
      var shareBtn = tool.querySelector("[data-filter-share]");
      var shareStatus = tool.querySelector("[data-share-status]");
      var countEl = tool.querySelector("[data-filter-count]");
      var emptySel = tool.getAttribute("data-empty-selector");
      var emptyEl = emptySel ? document.querySelector(emptySel) : null;
      var items = Array.prototype.slice.call(document.querySelectorAll(targetSel));
      var exactSlugFilter = "";

      function buildShareUrl() {
        var params = new URLSearchParams();
        if (exactSlugFilter) {
          params.set("pokemon", exactSlugFilter);
        } else if (qInput && qInput.value.trim()) {
          params.set("q", qInput.value.trim());
        }
        selects.forEach(function (sel) {
          var key = sel.getAttribute("data-url-param");
          if (key && sel.value !== "All") params.set(key, sel.value);
        });
        var qs = params.toString();
        return window.location.origin + window.location.pathname + (qs ? "?" + qs : "");
      }

      function apply() {
        var q = norm(qInput ? qInput.value : "");
        var shown = 0;
        items.forEach(function (el) {
          var ok = true;
          selects.forEach(function (sel) {
            var val = sel.value;
            if (val === "All") return;
            var attr = sel.getAttribute("data-filter-attr");
            if (el.getAttribute(attr) !== val) ok = false;
          });
          if (ok && exactSlugFilter) {
            if (norm(el.getAttribute("data-slug")) !== exactSlugFilter) ok = false;
          } else if (ok && q) {
            var slug = el.getAttribute("data-slug") || "";
            var name = el.getAttribute("data-name") || "";
            var txt = el.tagName === "TR"
              ? (slug + " " + name + " " + Array.prototype.map.call(el.cells, function (c) { return c.textContent; }).join(" ")).toLowerCase()
              : (slug + " " + name + " " + (el.textContent || "")).toLowerCase();
            if (txt.indexOf(q) === -1) ok = false;
          }
          el.hidden = !ok;
          if (ok) shown++;
        });
        if (emptyEl) emptyEl.hidden = shown > 0;
        if (countEl) {
          countEl.textContent = "Showing " + shown + " of " + items.length + " entries.";
        }
      }

      function resetAll() {
        exactSlugFilter = "";
        if (qInput) qInput.value = "";
        selects.forEach(function (s) { s.value = "All"; });
        if (shareStatus) shareStatus.textContent = "";
        apply();
      }

      function unlockHashTarget() {
        var hash = window.location.hash;
        if (!hash || hash.length < 2) return;
        var target = document.getElementById(hash.slice(1));
        if (target && target.hidden) {
          resetAll();
          if (typeof target.scrollIntoView === "function") {
            target.scrollIntoView({ behavior: "smooth", block: "center" });
          }
        }
      }

      if (qInput) {
        qInput.addEventListener("input", function () {
          exactSlugFilter = "";
          apply();
        });
      }
      selects.forEach(function (s) {
        s.addEventListener("change", function () {
          apply();
        });
      });
      if (resetBtn) resetBtn.addEventListener("click", resetAll);
      if (shareBtn) {
        shareBtn.addEventListener("click", function () {
          var url = buildShareUrl();
          try { window.history.replaceState(null, "", url); } catch (_) {}
          copyTextSafe(url, shareStatus, "Filter link copied to clipboard.");
        });
      }

      var urlPkm = norm(qsParam("pokemon"));
      if (urlPkm && qInput) {
        var matchedEl = null;
        for (var i = 0; i < items.length; i++) {
          if (norm(items[i].getAttribute("data-slug")) === urlPkm) {
            matchedEl = items[i];
            break;
          }
        }
        if (matchedEl) {
          exactSlugFilter = urlPkm;
          qInput.value = matchedEl.getAttribute("data-name") || urlPkm;
        } else {
          qInput.value = urlPkm.replace(/-/g, " ");
        }
      } else {
        var urlQ = qsParam("q");
        if (urlQ && qInput) qInput.value = urlQ;
      }

      selects.forEach(function (sel) {
        var key = sel.getAttribute("data-url-param");
        if (!key) return;
        selectOptionSafe(sel, qsParam(key));
      });

      var anchorLinks = Array.prototype.slice.call(document.querySelectorAll(".tier-grid .unit-chip"));
      anchorLinks.forEach(function (a) {
        a.addEventListener("click", function () {
          var href = a.getAttribute("href") || "";
          if (href.charAt(0) === "#") {
            var t = document.getElementById(href.slice(1));
            if (t && t.hidden) resetAll();
          }
        });
      });

      window.addEventListener("hashchange", unlockHashTarget);
      apply();
      unlockHashTarget();
    });
  }

  /* 4. Zero-Storage URL-Shareable Build Planner & Lv.40 Stat Calculator */
  function initBuildPlanner() {
    var root = document.querySelector("[data-unite-planner]");
    var dataEl = document.getElementById("unite-planner-json");
    if (!root || !dataEl) return;

    var cfg;
    try {
      cfg = JSON.parse(dataEl.textContent || "{}");
    } catch (_) {
      return;
    }

    function slugKey(s) {
      return norm(s).replace(/['.]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    }

    var pkBySlug = {};
    (cfg.pokemon || []).forEach(function (p) { pkBySlug[p.slug] = p; });
    var hiBySlug = {};
    var hiByName = {};
    (cfg.held_items || []).forEach(function (h) {
      hiBySlug[h.slug] = h;
      hiByName[norm(h.name)] = h;
      hiByName[slugKey(h.name)] = h;
    });
    var biBySlug = {};
    var biByName = {};
    (cfg.battle_items || []).forEach(function (b) {
      biBySlug[b.slug] = b;
      biByName[norm(b.name)] = b;
      biByName[slugKey(b.name)] = b;
    });
    var emById = {};
    (cfg.emblems || []).forEach(function (e) { emById[e.id] = e; });
    var presetById = {};
    (cfg.presets || []).forEach(function (pr) { presetById[pr.id] = pr; });

    var pkSel = root.querySelector("#pl-pokemon");
    var lvSel = root.querySelector("#pl-level");
    var m1Sel = root.querySelector("#pl-m1");
    var m2Sel = root.querySelector("#pl-m2");
    var i1Sel = root.querySelector("#pl-i1");
    var i2Sel = root.querySelector("#pl-i2");
    var i3Sel = root.querySelector("#pl-i3");
    var biSel = root.querySelector("#pl-bi");
    var emSel = root.querySelector("#pl-em");

    var imgEl = root.querySelector("#pl-img");
    var nameEl = root.querySelector("#pl-name");
    var metaEl = root.querySelector("#pl-meta");
    var stripEl = root.querySelector("#pl-item-strip");
    var statsEl = root.querySelector("#pl-stats");
    var warnEl = root.querySelector("#pl-warn");
    var deepLinkEl = root.querySelector("#pl-deep-link");
    var copyBtn = root.querySelector("#pl-copy");
    var shareBtn = root.querySelector("#pl-share");
    var resetBtn = root.querySelector("#pl-reset");
    var statusEl = root.querySelector("#pl-status");
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll("[data-pl-preset]"));

    var EMBLEM_MULTS = {
      "6-brown-6-white": { attack_pct: 4, hp_pct: 4 },
      "7-black-6-green": { cdr: 4, sp_attack_pct: 4 },
      "6-white-6-green": { hp_pct: 4, sp_attack_pct: 4 },
      "6-green-6-white-cdr": { sp_attack_pct: 4, hp_pct: 4 },
      "6-white-6-brown-tank": { hp_pct: 4, attack_pct: 4 },
      "7-red-4-white": { attack_speed: 8, hp_pct: 2 }
    };

    var SPECIAL_ONLY_ITEMS = {
      "choice-specs": true,
      "wise-glasses": true,
      "slick-spoon": true,
      "sp-atk-specs": true,
      "curse-incense": true,
      "shell-bell": true,
      "drive-lens": true
    };
    var PHYSICAL_ONLY_ITEMS = {
      "attack-weight": true,
      "razor-claw": true,
      "curse-bangle": true,
      "drain-crown": true,
      "weakness-policy": true,
      "accel-bracer": true
    };

    function populateMoveSelects(p) {
      m1Sel.textContent = "";
      m2Sel.textContent = "";
      (p.move1 || ["Primary Move"]).forEach(function (mv) {
        var opt = document.createElement("option");
        opt.value = mv;
        opt.textContent = mv;
        m1Sel.appendChild(opt);
      });
      (p.move2 || ["Secondary Move"]).forEach(function (mv) {
        var opt = document.createElement("option");
        opt.value = mv;
        opt.textContent = mv;
        m2Sel.appendChild(opt);
      });
    }

    function applyPokemonDefaults(slug, syncUrl) {
      var p = pkBySlug[slug] || cfg.pokemon[0];
      if (!p) return;
      selectOptionSafe(pkSel, p.slug);
      populateMoveSelects(p);
      if (p.default_moves && p.default_moves[0]) selectOptionSafe(m1Sel, p.default_moves[0]);
      if (p.default_moves && p.default_moves[1]) selectOptionSafe(m2Sel, p.default_moves[1]);

      var defItems = p.default_items || [];
      var itemSels = [i1Sel, i2Sel, i3Sel];
      for (var k = 0; k < 3; k++) {
        var h = hiByName[norm(defItems[k] || "")] || hiByName[slugKey(defItems[k] || "")];
        if (h) selectOptionSafe(itemSels[k], h.slug);
        else itemSels[k].value = "none";
      }
      var b = biByName[norm(p.default_battle || "Eject Button")] || biByName[slugKey(p.default_battle || "Eject Button")];
      if (b) selectOptionSafe(biSel, b.slug);
      selectOptionSafe(emSel, p.default_emblem || "6-brown-6-white");
      render(syncUrl);
    }

    function applyPreset(presetId, syncUrl) {
      var pr = presetById[presetId];
      if (!pr) return false;
      var p = pkBySlug[pr.pokemon];
      if (!p) return false;
      selectOptionSafe(pkSel, p.slug);
      selectOptionSafe(lvSel, String(pr.level || 13));
      populateMoveSelects(p);
      selectOptionSafe(m1Sel, pr.move1);
      selectOptionSafe(m2Sel, pr.move2);
      var itemSels = [i1Sel, i2Sel, i3Sel];
      for (var k = 0; k < 3; k++) {
        var h = hiByName[norm((pr.items || [])[k] || "")] || hiByName[slugKey((pr.items || [])[k] || "")];
        if (h) selectOptionSafe(itemSels[k], h.slug);
        else itemSels[k].value = "none";
      }
      var b = biByName[norm(pr.battle_item || "Eject Button")] || biByName[slugKey(pr.battle_item || "Eject Button")];
      if (b) selectOptionSafe(biSel, b.slug);
      selectOptionSafe(emSel, pr.emblem);
      presetBtns.forEach(function (btn) {
        btn.classList.toggle("is-active", btn.getAttribute("data-pl-preset") === presetId);
      });
      render(syncUrl);
      return true;
    }

    function currentUrl() {
      var params = new URLSearchParams();
      params.set("pokemon", pkSel.value);
      params.set("lv", lvSel.value);
      params.set("m1", m1Sel.value);
      params.set("m2", m2Sel.value);
      params.set("i1", i1Sel.value);
      params.set("i2", i2Sel.value);
      params.set("i3", i3Sel.value);
      params.set("bi", biSel.value);
      params.set("em", emSel.value);
      return window.location.origin + window.location.pathname + "?" + params.toString();
    }

    function render(syncUrl) {
      var p = pkBySlug[pkSel.value] || cfg.pokemon[0];
      if (!p) return;
      var lv = lvSel.value || "13";
      var base = (p.levels && p.levels[lv]) || (p.levels && p.levels["13"]) || {
        hp: 0, attack: 0, defense: 0, sp_attack: 0, sp_defense: 0, crit: 0, cdr: 0, attack_speed: 0, move_speed: 0
      };

      var warnings = [];

      // Enforce mandatory locked Slot 1 for signature Pokémon (Zacian & 6 Megas)
      var requiredSig = null;
      (cfg.held_items || []).forEach(function (h) {
        if (h.exclusive_to && h.exclusive_to.indexOf(p.name) !== -1) requiredSig = h;
      });
      if (requiredSig) {
        if (i1Sel.value !== requiredSig.slug) {
          i1Sel.value = requiredSig.slug;
          warnings.push("Fixed signature slot enforced: " + p.name + " locks " + requiredSig.name + " into Held Item Slot 1.");
        }
        i1Sel.disabled = true;
      } else {
        i1Sel.disabled = false;
      }

      var rawSlots = [i1Sel.value, i2Sel.value, i3Sel.value];
      var seen = {};
      var validItems = [];

      rawSlots.forEach(function (sl, idx) {
        if (!sl || sl === "none") return;
        var item = hiBySlug[sl];
        if (!item) return;
        if (seen[sl]) {
          warnings.push("Duplicate Held Item blocked: " + item.name + " in Slot " + (idx + 1) + " is ignored (cannot stack the same Held Item twice).");
          return;
        }
        if (item.exclusive_to && item.exclusive_to.length > 0 && item.exclusive_to.indexOf(p.name) === -1) {
          warnings.push("Exclusive item blocked: " + item.name + " can only be equipped by " + item.exclusive_to.join(", ") + " (stats excluded).");
          return;
        }
        if (p.damage === "Physical" && SPECIAL_ONLY_ITEMS[sl]) {
          warnings.push("Damage mismatch: " + item.name + " scales Special Attack, while " + p.name + " deals Physical damage.");
        } else if (p.damage === "Special" && PHYSICAL_ONLY_ITEMS[sl]) {
          warnings.push("Damage mismatch: " + item.name + " scales Physical Attack, while " + p.name + " deals Special damage.");
        }
        seen[sl] = true;
        validItems.push(item);
      });

      var bonus = { hp: 0, attack: 0, defense: 0, sp_attack: 0, sp_defense: 0, crit: 0, cdr: 0, attack_speed: 0, move_speed: 0 };
      validItems.forEach(function (it) {
        var st = it.lv40_stats || {};
        Object.keys(bonus).forEach(function (k) {
          if (typeof st[k] === "number") bonus[k] += st[k];
        });
      });

      var emMult = EMBLEM_MULTS[emSel.value] || {};
      var totalHp = Math.round((base.hp + bonus.hp) * (1 + (emMult.hp_pct || 0) / 100));
      var totalAtk = Math.round(((base.attack + bonus.attack) * (1 + (emMult.attack_pct || 0) / 100)) * 10) / 10;
      var totalSpA = Math.round(((base.sp_attack + bonus.sp_attack) * (1 + (emMult.sp_attack_pct || 0) / 100)) * 10) / 10;
      var totalDef = Math.round((base.defense + bonus.defense) * 10) / 10;
      var totalSpD = Math.round((base.sp_defense + bonus.sp_defense) * 10) / 10;
      var totalCrit = Math.round((base.crit + bonus.crit) * 100) / 100;
      var totalCdr = Math.round((base.cdr + bonus.cdr + (emMult.cdr || 0)) * 100) / 100;
      var totalAS = Math.round((base.attack_speed + bonus.attack_speed + (emMult.attack_speed || 0)) * 100) / 100;
      var totalSpd = Math.round(base.move_speed + bonus.move_speed);

      if (imgEl) imgEl.src = p.icon;
      if (nameEl) nameEl.textContent = p.name + " (Lv." + lv + ")";
      if (metaEl) {
        metaEl.textContent = p.role + " · " + p.damage + " · SoloQ " + p.solo + " / 5-Stack " + p.comp + " · " + m1Sel.value + " + " + m2Sel.value;
      }

      if (stripEl) {
        stripEl.textContent = "";
        validItems.forEach(function (it) {
          var pill = document.createElement("span");
          pill.className = "item-pill";
          var im = document.createElement("img");
          im.src = it.icon;
          im.width = 26;
          im.height = 26;
          im.alt = "";
          pill.appendChild(im);
          pill.appendChild(document.createTextNode(it.name));
          stripEl.appendChild(pill);
        });
        var bObj = biBySlug[biSel.value];
        if (bObj) {
          var bpill = document.createElement("span");
          bpill.className = "item-pill item-pill-battle";
          var bim = document.createElement("img");
          bim.src = bObj.icon;
          bim.width = 26;
          bim.height = 26;
          bim.alt = "";
          bpill.appendChild(bim);
          bpill.appendChild(document.createTextNode(bObj.name + " (" + bObj.cooldown + "s)"));
          stripEl.appendChild(bpill);
        }
      }

      if (statsEl) {
        statsEl.textContent = "";
        var tiles = [
          ["HP", String(totalHp), totalHp > base.hp ? "+" + (totalHp - base.hp) : "Base"],
          ["Attack", String(totalAtk), totalAtk > base.attack ? "+" + Math.round((totalAtk - base.attack) * 10) / 10 : "Base"],
          ["Sp. Atk", String(totalSpA), totalSpA > base.sp_attack ? "+" + Math.round((totalSpA - base.sp_attack) * 10) / 10 : "Base"],
          ["Defense", String(totalDef), totalDef > base.defense ? "+" + Math.round((totalDef - base.defense) * 10) / 10 : "Base"],
          ["Sp. Def", String(totalSpD), totalSpD > base.sp_defense ? "+" + Math.round((totalSpD - base.sp_defense) * 10) / 10 : "Base"],
          ["Crit Rate", totalCrit + "%", totalCrit > base.crit ? "+" + Math.round((totalCrit - base.crit) * 100) / 100 + "%" : "Base"],
          ["CDR", totalCdr + "%", totalCdr > base.cdr ? "+" + Math.round((totalCdr - base.cdr) * 100) / 100 + "%" : "Base"],
          ["Atk Speed", totalAS + "%", totalAS > base.attack_speed ? "+" + Math.round((totalAS - base.attack_speed) * 100) / 100 + "%" : "Base"],
          ["Move Spd", String(totalSpd), totalSpd > base.move_speed ? "+" + (totalSpd - base.move_speed) : "Base"]
        ];
        tiles.forEach(function (t) {
          var div = document.createElement("div");
          div.className = "stat-tile";
          var k = document.createElement("span");
          k.className = "stat-tile-k";
          k.textContent = t[0];
          var v = document.createElement("span");
          v.className = "stat-tile-v";
          v.textContent = t[1];
          var d = document.createElement("span");
          d.className = "stat-tile-d";
          d.textContent = t[2];
          div.appendChild(k);
          div.appendChild(v);
          div.appendChild(d);
          statsEl.appendChild(div);
        });
      }

      if (warnEl) {
        if (warnings.length > 0) {
          warnEl.hidden = false;
          warnEl.textContent = warnings.join(" ");
        } else {
          warnEl.hidden = true;
          warnEl.textContent = "";
        }
      }

      if (deepLinkEl) {
        if (DEEP_GUIDES[p.slug]) {
          deepLinkEl.href = DEEP_GUIDES[p.slug];
          deepLinkEl.textContent = "Read full " + p.name + " deep build guide →";
        } else {
          deepLinkEl.href = "/pokemon-unite/builds/?pokemon=" + encodeURIComponent(p.slug) + "#build-" + p.slug;
          deepLinkEl.textContent = "View " + p.name + " in Builds database →";
        }
      }

      if (syncUrl) {
        try { window.history.replaceState(null, "", currentUrl()); } catch (_) {}
      }
    }

    pkSel.addEventListener("change", function () {
      presetBtns.forEach(function (b) { b.classList.remove("is-active"); });
      applyPokemonDefaults(pkSel.value, true);
    });
    [lvSel, m1Sel, m2Sel, i1Sel, i2Sel, i3Sel, biSel, emSel].forEach(function (el) {
      el.addEventListener("change", function () {
        presetBtns.forEach(function (b) { b.classList.remove("is-active"); });
        render(true);
      });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-pl-preset"), true);
        if (statusEl) statusEl.textContent = "Loaded preset: " + btn.textContent.trim();
      });
    });

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var p = pkBySlug[pkSel.value] || cfg.pokemon[0];
        var em = emById[emSel.value];
        var bObj = biBySlug[biSel.value];
        var items = [i1Sel.value, i2Sel.value, i3Sel.value]
          .filter(function (v, idx, arr) { return v && v !== "none" && arr.indexOf(v) === idx && hiBySlug[v]; })
          .map(function (v) { return hiBySlug[v].name; });
        var summary = p.name + " (Lv." + lvSel.value + ", Patch 1.25.1.2) | Moves: " + m1Sel.value + " + " + m2Sel.value +
          " | Held Items (Lv.40): " + (items.join(", ") || "None") +
          " | Battle Item: " + (bObj ? bObj.name : "None") +
          " | Emblems: " + (em ? em.name : emSel.value) +
          " | " + currentUrl();
        copyTextSafe(summary, statusEl, "Build summary copied to clipboard.");
      });
    }

    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var url = currentUrl();
        try { window.history.replaceState(null, "", url); } catch (_) {}
        copyTextSafe(url, statusEl, "Shareable build URL copied to clipboard.");
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyPreset("blastoise-surf-pump", true);
        if (statusEl) statusEl.textContent = "Reset to Blastoise Surf + Hydro Pump preset.";
      });
    }

    // Initial state from URL parameters (?preset= > ?pokemon= + optional custom slots > default Blastoise preset)
    var qPreset = qsParam("preset");
    var qPokemon = qsParam("pokemon");
    if (qPreset && applyPreset(qPreset, false)) {
      return;
    }
    if (qPokemon && pkBySlug[norm(qPokemon)]) {
      applyPokemonDefaults(norm(qPokemon), false);
      selectOptionSafe(lvSel, qsParam("lv"));
      selectOptionSafe(m1Sel, qsParam("m1"));
      selectOptionSafe(m2Sel, qsParam("m2"));
      selectOptionSafe(i1Sel, qsParam("i1"));
      selectOptionSafe(i2Sel, qsParam("i2"));
      selectOptionSafe(i3Sel, qsParam("i3"));
      selectOptionSafe(biSel, qsParam("bi"));
      selectOptionSafe(emSel, qsParam("em"));
      render(false);
    } else {
      applyPreset("blastoise-surf-pump", false);
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initHubLookup();
    initTierList();
    initGenericFilters();
    initBuildPlanner();
  });
})();
