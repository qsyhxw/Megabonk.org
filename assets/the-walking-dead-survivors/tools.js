(function () {
  "use strict";

  function fallbackCopy(text) {
    try {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.left = "-9999px";
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      var ok = document.execCommand("copy") === true;
      document.body.removeChild(ta);
      return ok;
    } catch (_err) {
      return false;
    }
  }

  function copyText(text, onDone) {
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          p.then(
            function () { onDone(true); },
            function () { onDone(fallbackCopy(text)); }
          );
          return;
        }
      }
    } catch (_err) {
      /* fall through */
    }
    onDone(fallbackCopy(text));
  }

  function selectCodeText(btn) {
    var row = btn.closest("tr");
    if (!row) return;
    var tok = row.querySelector(".code-token");
    if (!tok || !window.getSelection) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(tok);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_err) {
      /* ignore selection failure */
    }
  }

  function initCopyButtons() {
    var buttons = document.querySelectorAll("[data-copy-code]");
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var code = btn.getAttribute("data-copy-code") || "";
        if (!code) return;
        copyText(code, function (ok) {
          if (ok) {
            btn.textContent = "Copied";
            btn.classList.add("copied");
            window.setTimeout(function () {
              btn.textContent = "Copy";
              btn.classList.remove("copied");
            }, 1800);
          } else {
            selectCodeText(btn);
            btn.textContent = "Copy manually";
            btn.classList.remove("copied");
          }
        });
      });
    });
  }

  function initFilterTable(wrap, totalBars) {
    var tableId = wrap.getAttribute("data-filter-table");
    var table = document.getElementById(tableId);
    if (!table) return;
    var tbody = table.querySelector("tbody");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-row]"));
    var emptyRow = tbody.querySelector("tr.empty-row");
    var countEl = document.getElementById(tableId + "-count");
    var searchEl = wrap.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(wrap.querySelectorAll("select[data-filter-key]"));
    var sortEl = wrap.querySelector("select[data-sort-select]");
    var resetBtn = wrap.querySelector("[data-filter-reset]");
    var shareBtn = wrap.querySelector("[data-filter-share]");
    var paramScope = wrap.getAttribute("data-param-scope") || "";
    var activeSlug = "";

    function rowSearchText(tr) {
      var cells = tr.querySelectorAll("td");
      var parts = [];
      for (var i = 0; i < cells.length; i++) {
        parts.push((cells[i].textContent || "").trim());
      }
      var extra = tr.getAttribute("data-search") || "";
      if (extra) parts.push(extra);
      return parts.join(" ").toLowerCase();
    }

    function buildFilterUrl() {
      var params = new URLSearchParams();
      if (activeSlug) {
        params.set(tableId === "survivor-table" ? "survivor" : "slug", activeSlug);
      }
      if (searchEl && searchEl.value.trim()) {
        params.set("q", searchEl.value.trim());
      }
      selects.forEach(function (s) {
        var key = s.getAttribute("data-filter-key");
        if (s.value && s.value !== "all") {
          params.set(key, s.value);
        }
      });
      if (sortEl && sortEl.selectedIndex > 0) {
        params.set("sort", sortEl.value);
      }
      var qs = params.toString();
      var anchor = paramScope ? "#" + paramScope : "";
      return window.location.origin + window.location.pathname + (qs ? "?" + qs : "") + anchor;
    }

    function syncUrlState() {
      if (totalBars > 1 || !window.history || !window.history.replaceState) return;
      try {
        var nextUrl = buildFilterUrl();
        var rel = nextUrl.slice(window.location.origin.length);
        window.history.replaceState(null, "", rel);
      } catch (_err) {
        /* ignore history state error */
      }
    }

    function applySort() {
      if (!sortEl) return;
      var mode = sortEl.value;
      rows.sort(function (a, b) {
        if (mode === "name-asc") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "power-desc") {
          return Number(b.getAttribute("data-power") || 0) - Number(a.getAttribute("data-power") || 0);
        }
        if (mode === "cap-desc") {
          return Number(b.getAttribute("data-cap") || 0) - Number(a.getAttribute("data-cap") || 0);
        }
        if (mode === "steel-asc") {
          return Number(a.getAttribute("data-steel") || 0) - Number(b.getAttribute("data-steel") || 0);
        }
        if (mode === "steel-desc") {
          return Number(b.getAttribute("data-steel") || 0) - Number(a.getAttribute("data-steel") || 0);
        }
        if (mode === "level-desc") {
          return Number(b.getAttribute("data-level") || 0) - Number(a.getAttribute("data-level") || 0);
        }
        if (mode === "level-asc") {
          return Number(a.getAttribute("data-level") || 0) - Number(b.getAttribute("data-level") || 0);
        }
        return Number(a.getAttribute("data-order") || 0) - Number(b.getAttribute("data-order") || 0);
      });
      rows.forEach(function (r) { tbody.appendChild(r); });
      if (emptyRow) tbody.appendChild(emptyRow);
    }

    function applyFilter(pushState) {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : "";
      var visible = 0;
      var highlightedRow = null;
      rows.forEach(function (tr) {
        var ok = true;
        var slug = (tr.getAttribute("data-slug") || "").toLowerCase();
        if (activeSlug && slug !== activeSlug) {
          ok = false;
        }
        if (ok && q) {
          var hay = rowSearchText(tr);
          var terms = q.split(/\s+/);
          for (var i = 0; i < terms.length; i++) {
            if (hay.indexOf(terms[i]) === -1) {
              ok = false;
              break;
            }
          }
        }
        if (ok) {
          for (var j = 0; j < selects.length; j++) {
            var key = selects[j].getAttribute("data-filter-key");
            var val = selects[j].value;
            if (val && val !== "all") {
              var rv = (tr.getAttribute("data-" + key) || "").toLowerCase();
              if (rv.indexOf(val.toLowerCase()) === -1) {
                ok = false;
                break;
              }
            }
          }
        }
        tr.classList.toggle("is-hidden", !ok);
        var isHl = Boolean(ok && activeSlug && slug === activeSlug);
        tr.classList.toggle("row-highlight", isHl);
        if (isHl) highlightedRow = tr;
        if (ok) visible += 1;
      });
      if (emptyRow) {
        emptyRow.classList.toggle("is-hidden", visible > 0);
      }
      if (countEl) {
        var noun = wrap.getAttribute("data-noun") || "entries";
        countEl.textContent = "Showing " + visible + " of " + rows.length + " " + noun;
      }
      if (pushState) syncUrlState();
      return highlightedRow;
    }

    function resetAll() {
      activeSlug = "";
      if (searchEl) searchEl.value = "";
      selects.forEach(function (s) { s.value = "all"; });
      if (sortEl) sortEl.selectedIndex = 0;
      applySort();
      applyFilter(true);
    }

    function unlockTargetHash(hashStr) {
      if (!hashStr || hashStr.length < 2) return;
      var id = hashStr.slice(1);
      var target = document.getElementById(id);
      if (target && tbody.contains(target) && target.classList.contains("is-hidden")) {
        resetAll();
      }
      if (target && tbody.contains(target)) {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    // Parse query params (?troop=, ?stage=, ?role=, ?cat=, ?survivor=, ?slug=, ?tier=, ?rarity=, ?q=, ?sort=)
    var hadParam = false;
    try {
      var params = new URLSearchParams(window.location.search);
      var ent = params.get("survivor") || params.get("slug") || params.get("entity") || "";
      if (ent) {
        var hasMatchingSlug = rows.some(function (r) {
          return (r.getAttribute("data-slug") || "").toLowerCase() === ent.toLowerCase();
        });
        if (hasMatchingSlug) {
          activeSlug = ent.toLowerCase();
          hadParam = true;
        }
      }
      var pq = params.get("q") || "";
      if (pq && searchEl) {
        searchEl.value = pq;
        hadParam = true;
      }
      selects.forEach(function (s) {
        var key = s.getAttribute("data-filter-key");
        var pv = params.get(key);
        if (pv) {
          for (var k = 0; k < s.options.length; k++) {
            if (s.options[k].value.toLowerCase() === pv.toLowerCase()) {
              s.value = s.options[k].value;
              hadParam = true;
              break;
            }
          }
        }
      });
      var psort = params.get("sort");
      if (psort && sortEl) {
        for (var m = 0; m < sortEl.options.length; m++) {
          if (sortEl.options[m].value.toLowerCase() === psort.toLowerCase()) {
            sortEl.value = sortEl.options[m].value;
            hadParam = true;
            break;
          }
        }
      }
    } catch (_err) {
      /* ignore URLSearchParams issues */
    }

    if (searchEl) {
      searchEl.addEventListener("input", function () {
        activeSlug = "";
        applyFilter(true);
      });
    }
    selects.forEach(function (s) {
      s.addEventListener("change", function () {
        activeSlug = "";
        applyFilter(true);
      });
    });
    if (sortEl) {
      sortEl.addEventListener("change", function () {
        applySort();
        applyFilter(true);
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAll);
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var url = buildFilterUrl();
        copyText(url, function (ok) {
          shareBtn.textContent = ok ? "Link Copied" : "Copy URL from bar";
          shareBtn.classList.toggle("copied", ok);
          window.setTimeout(function () {
            shareBtn.textContent = "Copy Filter Link";
            shareBtn.classList.remove("copied");
          }, 1800);
        });
      });
    }

    document.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var href = a.getAttribute("href");
      if (href && href.length > 1) {
        var tgt = document.getElementById(href.slice(1));
        if (tgt && tbody.contains(tgt)) {
          ev.preventDefault();
          unlockTargetHash(href);
          if (window.history && window.history.replaceState) {
            window.history.replaceState(null, "", href);
          }
        }
      }
    });

    window.addEventListener("hashchange", function () {
      unlockTargetHash(window.location.hash);
    });

    applySort();
    var hl = applyFilter(false);
    if (window.location.hash) {
      unlockTargetHash(window.location.hash);
    } else if (hl && hadParam) {
      hl.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function initFormationBuilder() {
    var root = document.getElementById("twds-formation-builder");
    var dataEl = document.getElementById("twds-builder-data");
    if (!root || !dataEl) return;

    var payload;
    try {
      payload = JSON.parse(dataEl.textContent || "{}");
    } catch (_err) {
      return;
    }

    var survBySlug = {};
    (payload.survivors || []).forEach(function (s) { survBySlug[s.slug] = s; });
    var vehBySlug = {};
    (payload.vehicles || []).forEach(function (v) { vehBySlug[v.slug] = v; });
    var presetById = {};
    (payload.presets || []).forEach(function (p) { presetById[p.id] = p; });
    var chems = payload.chemistries || [];
    var troops = payload.troops || [];
    var base = payload.base || "/the-walking-dead-survivors/";

    var s1El = document.getElementById("fb-s1");
    var s2El = document.getElementById("fb-s2");
    var s3El = document.getElementById("fb-s3");
    var troopEl = document.getElementById("fb-troop");
    var tierEl = document.getElementById("fb-tier");
    var vehEl = document.getElementById("fb-veh");
    var copyBtn = document.getElementById("fb-copy-link");
    var resetBtn = document.getElementById("fb-reset");
    var urlOut = document.getElementById("fb-share-url");
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll("[data-preset-id]"));

    var outTitle = document.getElementById("fb-out-title");
    var outBadge = document.getElementById("fb-out-badge");
    var outTrio = document.getElementById("fb-out-trio");
    var outChem = document.getElementById("fb-out-chem");
    var outPower = document.getElementById("fb-out-power");
    var outCap = document.getElementById("fb-out-cap");
    var outCrew = document.getElementById("fb-out-crew");
    var outCounter = document.getElementById("fb-out-counter");
    var outTroopMeta = document.getElementById("fb-out-troop-meta");
    var outVehMeta = document.getElementById("fb-out-veh-meta");
    var outGlobals = document.getElementById("fb-out-globals");
    var outLinks = document.getElementById("fb-out-links");

    var countersMap = {
      Melee: { beats: "Sharpshooter", weak: "Cavalry", building: "Fire Station" },
      Cavalry: { beats: "Melee", weak: "Sharpshooter", building: "Stables" },
      Sharpshooter: { beats: "Cavalry", weak: "Melee", building: "Police Station" }
    };

    var entityGuides = {
      "ezekiel": { href: base + "ezekiel/", label: "Ezekiel Build & Price Guide" },
      "negan": { href: base + "negan/", label: "Negan Clan Store & Chemistry Guide" },
      "beta": { href: base + "whisperers-event/", label: "Whisperers Event & Melee Build" },
      "alpha": { href: base + "whisperers-event/", label: "Whisperers Event & Melee Build" },
      "lydia": { href: base + "whisperers-event/", label: "Whisperers Event & Melee Build" }
    };

    function fmtInt(n) {
      return Number(n || 0).toLocaleString("en-US");
    }

    function escapeHtml(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function currentPresetMatch() {
      var keys = [s1El.value, s2El.value, s3El.value].slice().sort().join(",");
      for (var i = 0; i < (payload.presets || []).length; i++) {
        var p = payload.presets[i];
        var pk = [p.s1, p.s2, p.s3].slice().sort().join(",");
        if (pk === keys && p.troop === troopEl.value && String(p.tier) === String(tierEl.value) && p.veh === vehEl.value) {
          return p;
        }
      }
      return null;
    }

    function buildShareUrl() {
      var matched = currentPresetMatch();
      var params = new URLSearchParams();
      if (matched) {
        params.set("preset", matched.id);
      } else {
        params.set("s1", s1El.value);
        params.set("s2", s2El.value);
        params.set("s3", s3El.value);
        params.set("troop", troopEl.value);
        params.set("tier", tierEl.value);
        params.set("veh", vehEl.value);
      }
      return window.location.origin + window.location.pathname + "?" + params.toString();
    }

    function findBestChemistry(selectedSlugs, troopType) {
      var best = null;
      chems.forEach(function (c) {
        var hits = 0;
        var missing = [];
        c.member_slugs.forEach(function (ms, idx) {
          if (selectedSlugs.indexOf(ms) !== -1) hits += 1;
          else missing.push(c.members[idx]);
        });
        if (hits < 2) return;
        var troopMatch = (c.troop_type === "Any" || c.troop_type === troopType);
        var score = hits * 100 + (troopMatch ? 30 : 0) + (c.tier === "S+" ? 10 : c.tier === "S" ? 6 : 2);
        if (!best || score > best.score) {
          best = { chem: c, hits: hits, missing: missing, troopMatch: troopMatch, score: score };
        }
      });
      return best;
    }

    function render(pushHistory) {
      var slugs = [s1El.value, s2El.value, s3El.value];
      var uniqueSlugs = [];
      slugs.forEach(function (sl) {
        if (sl && uniqueSlugs.indexOf(sl) === -1) uniqueSlugs.push(sl);
      });
      var picked = uniqueSlugs.map(function (sl) { return survBySlug[sl]; }).filter(Boolean);
      var hasDup = uniqueSlugs.length < 3;
      var troopType = troopEl.value;
      var tierNum = Number(tierEl.value || 10);
      var veh = vehBySlug[vehEl.value] || (payload.vehicles || [])[0];
      var matchedPreset = currentPresetMatch();

      presetBtns.forEach(function (b) {
        b.classList.toggle("is-active", Boolean(matchedPreset && b.getAttribute("data-preset-id") === matchedPreset.id));
      });

      if (outTitle) {
        outTitle.textContent = matchedPreset ? matchedPreset.name : ("Custom " + troopType + " Formation");
      }
      if (outBadge) {
        outBadge.textContent = troopType + " · T" + tierNum;
      }

      // Render trio portraits
      if (outTrio) {
        outTrio.innerHTML = picked.map(function (s) {
          var imgHtml = s.icon
            ? '<img src="' + escapeHtml(s.icon) + '" width="56" height="56" alt="">'
            : '<span class="row-monogram" aria-hidden="true">' + escapeHtml(s.name.slice(0, 2).toUpperCase()) + "</span>";
          return '<div class="trio-member">' + imgHtml + "<span>" + escapeHtml(s.name) + " (" + escapeHtml(s.tier) + ")</span></div>";
        }).join("");
      }

      // Chemistry evaluation
      var chemRes = findBestChemistry(uniqueSlugs, troopType);
      if (outChem) {
        outChem.classList.remove("is-partial", "is-none");
        if (hasDup) {
          outChem.classList.add("is-none");
          outChem.innerHTML = "<strong>Duplicate survivor selected:</strong> Choose three distinct combat survivors to evaluate a full 3-hero Chemistry bonus.";
        } else if (chemRes && chemRes.hits === 3) {
          var warnTroop = chemRes.troopMatch
            ? ""
            : " <em>(Note: " + escapeHtml(chemRes.chem.title) + " buffs " + escapeHtml(chemRes.chem.troop_type) + " troops—switch Troop Class to " + escapeHtml(chemRes.chem.troop_type) + " to maximize value.)</em>";
          outChem.innerHTML = "<strong>Full 3/3 Chemistry Active — " + escapeHtml(chemRes.chem.title) + ":</strong> " + escapeHtml(chemRes.chem.bonus_3) + "." + warnTroop;
        } else if (chemRes && chemRes.hits === 2) {
          outChem.classList.add("is-partial");
          outChem.innerHTML = "<strong>Partial 2/3 Chemistry — " + escapeHtml(chemRes.chem.title) + ":</strong> " + escapeHtml(chemRes.chem.bonus_2) + ". Swap in <strong>" + escapeHtml(chemRes.missing.join(", ")) + "</strong> to unlock full 3-hero bonus (" + escapeHtml(chemRes.chem.bonus_3) + ").";
        } else {
          outChem.classList.add("is-none");
          outChem.innerHTML = "<strong>No active Chemistry trio:</strong> Mixed heroes forfeit +30%–40% troop stats and +1 Combat Speed. Pick a preset above or match 3 members from our Chemistry database.";
        }
      }

      // Totals
      var sumPower = 0;
      var sumCap = 0;
      var atkVals = [];
      picked.forEach(function (s) {
        sumPower += Number(s.power_10s || 0);
        sumCap += Number(s.troop_capacity_10s || 0);
        if (typeof s.crew_atk_pct === "number") atkVals.push(s.crew_atk_pct);
      });
      var avgCrew = atkVals.length ? (atkVals.reduce(function (a, b) { return a + b; }, 0) / atkVals.length).toFixed(1) + "%" : "N/A";
      var ctr = countersMap[troopType] || countersMap.Melee;

      if (outPower) outPower.textContent = fmtInt(sumPower);
      if (outCap) outCap.textContent = fmtInt(sumCap) + " troops";
      if (outCrew) outCrew.textContent = avgCrew + " Avg Crew Atk";
      if (outCounter) outCounter.textContent = "Beats " + ctr.beats + " · Weak to " + ctr.weak;

      // Troop tier lookup
      var tObj = troops.find(function (t) { return t.troop_type === troopType && Number(t.tier) === tierNum; });
      if (outTroopMeta && tObj) {
        outTroopMeta.innerHTML =
          "<strong>" + escapeHtml(tObj.troop_type) + " T" + tObj.tier + " Unit Stats:</strong> Power " + tObj.power +
          " · Atk " + tObj.attack + " · Def " + tObj.defense + " · HP " + tObj.health + " · Speed " + tObj.speed +
          " · Unlock: <strong>" + escapeHtml(tObj.building) + " Lv." + tObj.building_level + "</strong>.";
      }

      // Vehicle summary
      if (outVehMeta && veh) {
        outVehMeta.innerHTML =
          "<strong>Vehicle — " + escapeHtml(veh.name) + " (" + escapeHtml(veh.role) + "):</strong> " +
          fmtInt(veh.copper) + " Copper · " + fmtInt(veh.iron) + " Iron · <strong>" + fmtInt(veh.steel) + " Steel</strong> (" + fmtInt(veh.total_materials) + " total). " +
          escapeHtml(veh.note);
      }

      // Global buffs
      if (outGlobals) {
        outGlobals.innerHTML = picked.map(function (s) {
          return "<li><strong>" + escapeHtml(s.name) + ":</strong> " + escapeHtml(s.global_buff) + "</li>";
        }).join("");
      }

      // Dynamic deep-links (?param= handoffs to every relevant filter & single-entity guide)
      if (outLinks) {
        var links = [];
        var seenGuide = {};
        picked.forEach(function (s) {
          var g = entityGuides[s.slug];
          if (g && !seenGuide[g.href]) {
            seenGuide[g.href] = true;
            links.push('<a class="btn-primary-link" href="' + escapeHtml(g.href) + '">' + escapeHtml(g.label) + " →</a>");
          }
        });
        links.push('<a class="btn-secondary-link" href="' + base + 'tier-list/?troop=' + encodeURIComponent(troopType) + '">Filter ' + escapeHtml(troopType) + " Heroes →</a>");
        links.push('<a class="btn-secondary-link" href="' + base + 'best-formations/?troop=' + encodeURIComponent(troopType) + '#all-chemistry">' + escapeHtml(troopType) + " Chemistries →</a>");
        if (tObj) {
          links.push('<a class="btn-secondary-link" href="' + base + 'town-hall-requirements/?q=' + encodeURIComponent(tObj.building) + '">' + escapeHtml(tObj.building) + " TH Prereqs →</a>");
        }
        if (veh) {
          links.push('<a class="btn-secondary-link" href="' + base + 'vehicles/?slug=' + encodeURIComponent(veh.slug) + '">' + escapeHtml(veh.name) + " Material Costs →</a>");
        }
        outLinks.innerHTML = links.join("");
      }

      var shareUrl = buildShareUrl();
      if (urlOut) urlOut.textContent = shareUrl;
      if (pushHistory && window.history && window.history.replaceState) {
        try {
          window.history.replaceState(null, "", shareUrl.slice(window.location.origin.length));
        } catch (_err) {
          /* ignore */
        }
      }
    }

    function applyPreset(pid, pushHistory) {
      var p = presetById[pid];
      if (!p) return;
      s1El.value = p.s1;
      s2El.value = p.s2;
      s3El.value = p.s3;
      troopEl.value = p.troop;
      tierEl.value = String(p.tier);
      vehEl.value = p.veh;
      render(pushHistory);
    }

    // Hydrate from URL params (?preset=, ?s1=, ?s2=, ?s3=, ?troop=, ?tier=, ?veh=)
    try {
      var params = new URLSearchParams(window.location.search);
      var pid = (params.get("preset") || "").toLowerCase();
      var hasAnyCustom = Boolean(
        params.get("s1") || params.get("s2") || params.get("s3") ||
        params.get("troop") || params.get("tier") || params.get("veh")
      );
      if (pid && presetById[pid]) {
        applyPreset(pid, false);
      } else if (!hasAnyCustom) {
        applyPreset("fierce-defenders-melee", false);
      } else {
        var ps1 = (params.get("s1") || "").toLowerCase();
        var ps2 = (params.get("s2") || "").toLowerCase();
        var ps3 = (params.get("s3") || "").toLowerCase();
        var ptroop = params.get("troop") || "";
        var ptier = params.get("tier") || "";
        var pveh = (params.get("veh") || "").toLowerCase();

        // If only s1 is provided (e.g. from Tier List "Plan" button), auto-fill their best chemistry partners!
        if (ps1 && survBySlug[ps1] && !ps2 && !ps3) {
          s1El.value = ps1;
          var matchC = chems.find(function (c) { return c.member_slugs.indexOf(ps1) !== -1; });
          if (matchC) {
            var others = matchC.member_slugs.filter(function (x) { return x !== ps1; });
            if (others[0] && survBySlug[others[0]]) s2El.value = others[0];
            if (others[1] && survBySlug[others[1]]) s3El.value = others[1];
            if (!ptroop && matchC.troop_type !== "Any") troopEl.value = matchC.troop_type;
          }
        } else {
          if (ps1 && survBySlug[ps1]) s1El.value = ps1;
          if (ps2 && survBySlug[ps2]) s2El.value = ps2;
          if (ps3 && survBySlug[ps3]) s3El.value = ps3;
        }
        if (ptroop && countersMap[ptroop]) troopEl.value = ptroop;
        if (ptier && Number(ptier) >= 1 && Number(ptier) <= 10) tierEl.value = String(Number(ptier));
        if (pveh && vehBySlug[pveh]) vehEl.value = pveh;
        render(false);
      }
    } catch (_err) {
      render(false);
    }

    [s1El, s2El, s3El, troopEl, tierEl, vehEl].forEach(function (el) {
      if (el) el.addEventListener("change", function () { render(true); });
    });

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-preset-id"), true);
      });
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyPreset("fierce-defenders-melee", true);
      });
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var shareUrl = buildShareUrl();
        copyText(shareUrl, function (ok) {
          copyBtn.textContent = ok ? "Share Link Copied" : "Copy URL from bar";
          copyBtn.classList.toggle("copied", ok);
          window.setTimeout(function () {
            copyBtn.textContent = "Copy Share Link";
            copyBtn.classList.remove("copied");
          }, 1800);
        });
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCopyButtons();
    var filterBars = document.querySelectorAll("[data-filter-table]");
    filterBars.forEach(function (bar) {
      initFilterTable(bar, filterBars.length);
    });
    initFormationBuilder();
  });
})();
