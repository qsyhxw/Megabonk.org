(function () {
  "use strict";

  function selectElementText(el) {
    if (!el || !window.getSelection || !document.createRange) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_e) {}
  }

  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand("copy") === true;
    } catch (_e) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function copyText(text, onDone) {
    var done = false;
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === "function") {
          done = true;
          p.then(
            function () { onDone(true); },
            function () { onDone(legacyCopy(text)); }
          );
        }
      } catch (_syncErr) {
        done = false;
      }
    }
    if (!done) {
      onDone(legacyCopy(text));
    }
  }

  function setBtnFeedback(btn, ok, codeEl, okLabel) {
    var orig = btn.getAttribute("data-orig") || btn.textContent;
    btn.setAttribute("data-orig", orig);
    if (ok) {
      btn.textContent = okLabel || "Copied";
      btn.setAttribute("data-state", "copied");
    } else {
      selectElementText(codeEl);
      btn.textContent = "Copy manually";
      btn.setAttribute("data-state", "manual");
    }
    window.setTimeout(function () {
      btn.textContent = orig;
      btn.removeAttribute("data-state");
    }, 2200);
  }

  function replaceUrlSearch(params, hash) {
    if (!window.history || typeof window.history.replaceState !== "function") return;
    try {
      var qs = params.toString();
      var next = window.location.pathname + (qs ? ("?" + qs) : "") + (hash || "");
      window.history.replaceState(null, "", next);
    } catch (_e) {}
  }

  function buildFullUrl(params, hash) {
    var base = (window.location.origin && window.location.origin !== "null")
      ? (window.location.origin + window.location.pathname)
      : ("https://megabonk.org" + window.location.pathname);
    var qs = params.toString();
    return base + (qs ? ("?" + qs) : "") + (hash || "");
  }

  /* 1. Mystery Gift Code Copy with strict fallback (08 F1 v3.43) */
  document.addEventListener("click", function (ev) {
    var btn = ev.target && ev.target.closest ? ev.target.closest("[data-copy-code]") : null;
    if (!btn) return;
    var code = btn.getAttribute("data-copy-code") || "";
    var row = btn.closest("tr");
    var codeEl = row ? row.querySelector(".code-pill") : null;
    if (!code) return;
    copyText(code, function (ok) {
      setBtnFeedback(btn, ok, codeEl, "Copied");
    });
  });

  /* 2. Reusable Accessible Table Filter with Bidirectional ?param= Sync & Share Link */
  function initFilterTable(root) {
    var tbody = root.querySelector("tbody[data-filter-body]");
    if (!tbody) return;
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchInput = root.querySelector("[data-filter-search]");
    var selects = Array.prototype.slice.call(root.querySelectorAll("select[data-filter-key]"));
    var resetBtn = root.querySelector("[data-filter-reset]");
    var shareBtn = root.querySelector("[data-filter-share]");
    var statusEl = root.querySelector("[data-filter-status]");
    var shareMsgEl = root.querySelector("[data-filter-share-status]");
    var quickBtns = Array.prototype.slice.call(root.querySelectorAll("[data-quick-filter]"));
    var noun = root.getAttribute("data-filter-noun") || "items";
    var entityParamName = root.getAttribute("data-param-entity") || "entity";
    var sectionHash = root.getAttribute("data-filter-hash") || "";
    var colCount = (root.querySelectorAll("thead th").length) || 4;
    var activeSlug = "";

    function rowSearchText(tr) {
      return Array.prototype.map.call(tr.cells, function (c) {
        return (c.textContent || "").trim();
      }).join(" ").toLowerCase();
    }

    var params = new URLSearchParams(window.location.search);
    var paramEntity = params.get(entityParamName) || params.get("entity") || params.get("pokemon") || params.get("platform") || params.get("symptom") || params.get("secret") || "";
    if (paramEntity) {
      var candidateSlug = paramEntity.trim().toLowerCase();
      var hasMatch = rows.some(function (tr) {
        return (tr.getAttribute("data-slug") || "").toLowerCase() === candidateSlug;
      });
      if (hasMatch) {
        activeSlug = candidateSlug;
      } else if (searchInput) {
        searchInput.value = paramEntity.trim();
      }
    }
    var paramQ = params.get("q") || params.get("search") || "";
    if (paramQ && searchInput && !searchInput.value) {
      searchInput.value = paramQ.trim();
    }
    selects.forEach(function (sel) {
      var k = sel.getAttribute("data-filter-key");
      var pv = params.get(k);
      if (pv) {
        Array.prototype.forEach.call(sel.options, function (opt) {
          if (opt.value.toLowerCase() === pv.toLowerCase()) {
            sel.value = opt.value;
          }
        });
      }
    });

    function collectFilterParams() {
      var p = new URLSearchParams(window.location.search);
      p.delete(entityParamName);
      p.delete("entity");
      p.delete("q");
      selects.forEach(function (sel) {
        p.delete(sel.getAttribute("data-filter-key"));
      });
      if (activeSlug) {
        p.set(entityParamName, activeSlug);
      }
      selects.forEach(function (sel) {
        if (sel.value && sel.value !== "all") {
          p.set(sel.getAttribute("data-filter-key"), sel.value);
        }
      });
      return p;
    }

    function removeEmptyRow() {
      var old = tbody.querySelector("tr.empty-row");
      if (old) old.parentNode.removeChild(old);
    }

    function updateQuickPillStates() {
      quickBtns.forEach(function (btn) {
        var targetKey = btn.getAttribute("data-quick-key") || "";
        var targetVal = (btn.getAttribute("data-quick-val") || "").toLowerCase();
        var isOn = false;
        if (targetKey === "entity") {
          isOn = activeSlug === targetVal;
        } else if (targetKey === "q") {
          isOn = searchInput && searchInput.value.trim().toLowerCase() === targetVal;
        } else {
          selects.forEach(function (sel) {
            if (sel.getAttribute("data-filter-key") === targetKey && sel.value.toLowerCase() === targetVal) {
              isOn = true;
            }
          });
        }
        btn.classList.toggle("is-active", isOn);
        btn.setAttribute("aria-pressed", isOn ? "true" : "false");
      });
    }

    function applyFilters(syncUrl) {
      removeEmptyRow();
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var visible = 0;

      rows.forEach(function (tr) {
        var slug = (tr.getAttribute("data-slug") || "").toLowerCase();
        var ok = true;
        if (activeSlug) {
          ok = slug === activeSlug;
        }
        if (ok && q) {
          ok = rowSearchText(tr).indexOf(q) !== -1;
        }
        if (ok) {
          for (var i = 0; i < selects.length; i++) {
            var sel = selects[i];
            var val = sel.value;
            if (!val || val === "all") continue;
            var k = sel.getAttribute("data-filter-key");
            var rowVal = (tr.getAttribute("data-" + k) || "").toLowerCase();
            if (rowVal.indexOf(val.toLowerCase()) === -1) {
              ok = false;
              break;
            }
          }
        }
        tr.hidden = !ok;
        tr.classList.toggle("is-focused", Boolean(activeSlug && slug === activeSlug));
        if (ok) visible++;
      });

      if (visible === 0) {
        var emptyTr = document.createElement("tr");
        emptyTr.className = "empty-row";
        var td = document.createElement("td");
        td.colSpan = colCount;
        td.textContent = "No matching " + noun + " found. Click Reset to view all " + rows.length + " " + noun + ".";
        emptyTr.appendChild(td);
        tbody.appendChild(emptyTr);
      }

      if (statusEl) {
        var extra = activeSlug ? (" (filtered via ?" + entityParamName + "=" + activeSlug + ")") : "";
        statusEl.textContent = "Showing " + visible + " of " + rows.length + " " + noun + extra;
      }
      updateQuickPillStates();
      if (syncUrl) {
        replaceUrlSearch(collectFilterParams(), sectionHash);
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        activeSlug = "";
        applyFilters(true);
      });
    }
    selects.forEach(function (sel) {
      sel.addEventListener("change", function () {
        activeSlug = "";
        applyFilters(true);
      });
    });
    quickBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var k = btn.getAttribute("data-quick-key") || "";
        var v = btn.getAttribute("data-quick-val") || "";
        activeSlug = "";
        if (searchInput) searchInput.value = "";
        selects.forEach(function (sel) { sel.value = "all"; });
        if (k === "entity") {
          activeSlug = v.toLowerCase();
        } else if (k === "q" && searchInput) {
          searchInput.value = v;
        } else {
          selects.forEach(function (sel) {
            if (sel.getAttribute("data-filter-key") === k) {
              sel.value = v;
            }
          });
        }
        applyFilters(true);
      });
    });
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        activeSlug = "";
        if (searchInput) searchInput.value = "";
        selects.forEach(function (sel) { sel.value = "all"; });
        if (shareMsgEl) shareMsgEl.textContent = "";
        applyFilters(true);
      });
    }
    if (shareBtn) {
      shareBtn.addEventListener("click", function () {
        var nextParams = collectFilterParams();
        replaceUrlSearch(nextParams, sectionHash);
        var url = buildFullUrl(nextParams, sectionHash);
        copyText(url, function (ok) {
          setBtnFeedback(shareBtn, ok, null, "Link copied");
          if (shareMsgEl) {
            shareMsgEl.textContent = ok
              ? ("Shareable filter link copied: " + url)
              : ("Copy link manually: " + url);
          }
        });
      });
    }

    applyFilters(false);
  }

  /* 3. Zero-Storage URL-Shareable 3-Gym Team Builder & Coverage Calculator */
  function initTeamBuilder() {
    var dataEl = document.getElementById("pge-builder-data");
    var root = document.getElementById("pge-team-builder");
    if (!dataEl || !root) return;

    var DATA = JSON.parse(dataEl.textContent);
    var picksBySlug = {};
    DATA.picks.forEach(function (p) { picksBySlug[p.slug] = p; });
    var presetsById = {};
    DATA.presets.forEach(function (pr) { presetsById[pr.id] = pr; });

    var starterSel = document.getElementById("tb-starter");
    var slotsGrid = document.getElementById("tb-slots");
    var covGrid = document.getElementById("tb-coverage");
    var alertsList = document.getElementById("tb-alerts");
    var countBadge = document.getElementById("tb-count");
    var summaryText = document.getElementById("tb-summary");
    var statusEl = document.getElementById("tb-copy-status");
    var btnShare = document.getElementById("tb-share");
    var btnCopy = document.getElementById("tb-copy");
    var btnReset = document.getElementById("tb-reset");
    var presetBtns = Array.prototype.slice.call(root.querySelectorAll("[data-tb-preset]"));
    var poolBtns = Array.prototype.slice.call(root.querySelectorAll("[data-tb-toggle]"));
    var tableAddBtns = Array.prototype.slice.call(document.querySelectorAll("[data-tb-add]"));

    var starterSlugs = ["mudkip", "treecko", "torchic"];
    var state = {
      starter: "mudkip",
      team: ["mudkip", "ralts", "shroomish", "wingull", "geodude", "aron"],
      preset: "mudkip-core"
    };

    function sanitizeTeam(list, starter) {
      var out = [];
      if (starter && picksBySlug[starter]) {
        out.push(starter);
      }
      list.forEach(function (s) {
        if (!picksBySlug[s]) return;
        if (starterSlugs.indexOf(s) !== -1 && s !== starter) return;
        if (out.indexOf(s) === -1 && out.length < 6) {
          out.push(s);
        }
      });
      return out;
    }

    function computeCoverage(teamSlugs) {
      var gyms = [
        { key: "roxanne", label: "Gym 1: Roxanne (Rock)", ideal: 2 },
        { key: "brawly", label: "Gym 2: Brawly (Fighting)", ideal: 2 },
        { key: "wattson", label: "Gym 3: Wattson (Electric)", ideal: 2 },
        { key: "rematches", label: "Post-EA 2F Rematches", ideal: 3 }
      ];
      return gyms.map(function (g) {
        var matches = teamSlugs.filter(function (slug) {
          var p = picksBySlug[slug];
          return p && Array.isArray(p.gym_tags) && p.gym_tags.indexOf(g.key) !== -1;
        });
        var rating = "Gap";
        var cls = "badge-no";
        if (matches.length >= g.ideal) {
          rating = "Strong (" + matches.length + ")";
          cls = "badge-ok";
        } else if (matches.length >= 1) {
          rating = "Covered (" + matches.length + ")";
          cls = "badge-warn";
        }
        return {
          key: g.key,
          label: g.label,
          matches: matches,
          rating: rating,
          cls: cls
        };
      });
    }

    function buildBuilderParams() {
      var p = new URLSearchParams(window.location.search);
      p.delete("preset");
      p.delete("starter");
      p.delete("team");
      if (state.preset && presetsById[state.preset]) {
        p.set("preset", state.preset);
      } else {
        p.set("starter", state.starter);
        if (state.team.length) {
          p.set("team", state.team.join(","));
        }
      }
      return p;
    }

    function renderBuilder(syncUrl) {
      if (starterSel) starterSel.value = state.starter;
      if (countBadge) countBadge.textContent = state.team.length + " / 6 Slots";

      presetBtns.forEach(function (b) {
        var active = b.getAttribute("data-tb-preset") === state.preset;
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-pressed", active ? "true" : "false");
      });

      poolBtns.forEach(function (b) {
        var slug = b.getAttribute("data-tb-toggle");
        var inTeam = state.team.indexOf(slug) !== -1;
        var lockedStarter = slug === state.starter;
        b.classList.toggle("is-selected", inTeam);
        b.setAttribute("aria-pressed", inTeam ? "true" : "false");
        b.disabled = lockedStarter || (!inTeam && state.team.length >= 6);
      });

      tableAddBtns.forEach(function (b) {
        var slug = b.getAttribute("data-tb-add");
        var inTeam = state.team.indexOf(slug) !== -1;
        if (slug === state.starter) {
          b.textContent = "Starter";
          b.disabled = true;
        } else if (inTeam) {
          b.textContent = "In Team";
          b.disabled = false;
        } else {
          b.textContent = "+ Add";
          b.disabled = state.team.length >= 6;
        }
        b.classList.toggle("is-selected", inTeam);
      });

      if (slotsGrid) {
        slotsGrid.textContent = "";
        for (var i = 0; i < 6; i++) {
          var slug = state.team[i];
          var card = document.createElement("div");
          card.className = "tb-slot-card" + (slug ? "" : " is-empty");
          if (slug && picksBySlug[slug]) {
            var p = picksBySlug[slug];
            var img = document.createElement("img");
            img.src = p.icon;
            img.width = 40;
            img.height = 40;
            img.alt = "";
            img.className = "pkm-icon";
            var info = document.createElement("div");
            info.className = "tb-slot-info";
            var nameEl = document.createElement("strong");
            nameEl.textContent = p.name;
            var metaEl = document.createElement("span");
            metaEl.textContent = p.types + " · " + p.best_vs;
            info.appendChild(nameEl);
            info.appendChild(metaEl);
            card.appendChild(img);
            card.appendChild(info);
            if (slug !== state.starter) {
              var rm = document.createElement("button");
              rm.type = "button";
              rm.className = "tb-slot-rm";
              rm.textContent = "Remove";
              rm.setAttribute("aria-label", "Remove " + p.name);
              rm.setAttribute("data-tb-remove", slug);
              card.appendChild(rm);
            } else {
              var tag = document.createElement("span");
              tag.className = "badge badge-ok";
              tag.textContent = "Starter";
              card.appendChild(tag);
            }
          } else {
            var emptyTxt = document.createElement("span");
            emptyTxt.className = "tb-empty-label";
            emptyTxt.textContent = "Slot " + (i + 1) + " — pick a teammate below";
            card.appendChild(emptyTxt);
          }
          slotsGrid.appendChild(card);
        }
      }

      var cov = computeCoverage(state.team);
      if (covGrid) {
        covGrid.textContent = "";
        cov.forEach(function (c) {
          var box = document.createElement("div");
          box.className = "tb-cov-card";
          var head = document.createElement("div");
          head.className = "tb-cov-head";
          var title = document.createElement("strong");
          title.textContent = c.label;
          var badge = document.createElement("span");
          badge.className = "badge " + c.cls;
          badge.textContent = c.rating;
          head.appendChild(title);
          head.appendChild(badge);
          var names = document.createElement("p");
          names.textContent = c.matches.length
            ? c.matches.map(function (s) { return picksBySlug[s].name; }).join(", ")
            : "No dedicated counter selected yet";
          box.appendChild(head);
          box.appendChild(names);
          covGrid.appendChild(box);
        });
      }

      if (alertsList) {
        alertsList.textContent = "";
        var notes = [];
        cov.forEach(function (c) {
          if (c.key === "roxanne" && c.matches.length === 0) {
            notes.push({ cls: "tb-alert-err", text: "Gym 1 (Roxanne) gap: add Shroomish (Petalburg Woods) or Wingull (Route 103/104) to cover Rock types." });
          }
          if (c.key === "brawly" && c.matches.length === 0) {
            notes.push({ cls: "tb-alert-err", text: "Gym 2 (Brawly) gap: add Route 102 Ralts, Granite Cave Abra, or Wingull for Psychic/Flying coverage." });
          }
          if (c.key === "wattson" && c.matches.length === 0) {
            notes.push({ cls: "tb-alert-err", text: "Gym 3 (Wattson) gap: add Marshtomp (Mudkip), Granite Cave Geodude, or Combusken so Magneton does not wall you." });
          }
        });
        if (state.team.indexOf("magnemite") !== -1) {
          notes.push({ cls: "tb-alert-warn", text: "Shiny Magnemite relies on the community-reported ZAPPY Mystery Gift code—verify availability at the Pokémon Center 2F Online Counter." });
        }
        if (notes.length === 0) {
          notes.push({ cls: "tb-alert-ok", text: "All 3 Early Access Gyms (Roxanne, Brawly, Wattson) and 2F Trainer Rematches are covered cleanly." });
        }
        notes.forEach(function (n) {
          var li = document.createElement("li");
          li.className = n.cls;
          li.textContent = n.text;
          alertsList.appendChild(li);
        });
      }

      if (summaryText) {
        if (state.preset && presetsById[state.preset]) {
          summaryText.textContent = presetsById[state.preset].summary;
        } else {
          summaryText.textContent = "Custom " + state.team.length + "-Pokémon Early Access squad built around " + picksBySlug[state.starter].name + ". Copy the Share URL to keep or send this exact lineup.";
        }
      }

      if (syncUrl) {
        replaceUrlSearch(buildBuilderParams(), "#team-builder");
      }
    }

    function applyPreset(presetId, syncUrl) {
      var pr = presetsById[presetId];
      if (!pr) return;
      state.preset = pr.id;
      state.starter = pr.starter;
      state.team = sanitizeTeam(pr.team.slice(), pr.starter);
      renderBuilder(syncUrl);
    }

    function toggleMember(slug) {
      if (!picksBySlug[slug]) return;
      if (starterSlugs.indexOf(slug) !== -1) {
        state.starter = slug;
        state.preset = "";
        state.team = sanitizeTeam(state.team, slug);
        renderBuilder(true);
        return;
      }
      var idx = state.team.indexOf(slug);
      if (idx !== -1) {
        state.team.splice(idx, 1);
      } else if (state.team.length < 6) {
        state.team.push(slug);
      }
      state.preset = "";
      renderBuilder(true);
    }

    if (starterSel) {
      starterSel.addEventListener("change", function () {
        var nextStarter = starterSel.value;
        if (starterSlugs.indexOf(nextStarter) === -1) return;
        state.starter = nextStarter;
        state.preset = "";
        state.team = sanitizeTeam(state.team, nextStarter);
        renderBuilder(true);
      });
    }

    presetBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyPreset(btn.getAttribute("data-tb-preset"), true);
        if (statusEl) statusEl.textContent = "Loaded preset: " + btn.textContent.trim();
      });
    });

    poolBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        toggleMember(btn.getAttribute("data-tb-toggle"));
      });
    });

    tableAddBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        toggleMember(btn.getAttribute("data-tb-add"));
      });
    });

    if (slotsGrid) {
      slotsGrid.addEventListener("click", function (ev) {
        var rm = ev.target && ev.target.closest ? ev.target.closest("[data-tb-remove]") : null;
        if (!rm) return;
        toggleMember(rm.getAttribute("data-tb-remove"));
      });
    }

    if (btnShare) {
      btnShare.addEventListener("click", function () {
        var p = buildBuilderParams();
        replaceUrlSearch(p, "#team-builder");
        var url = buildFullUrl(p, "#team-builder");
        copyText(url, function (ok) {
          setBtnFeedback(btnShare, ok, null, "Link copied");
          if (statusEl) {
            statusEl.textContent = ok
              ? ("Shareable team URL copied to clipboard: " + url)
              : ("Copy link manually: " + url);
          }
        });
      });
    }

    if (btnCopy) {
      btnCopy.addEventListener("click", function () {
        var cov = computeCoverage(state.team);
        var url = buildFullUrl(buildBuilderParams(), "#team-builder");
        var lines = [
          "Pokémon Gamma Emerald Early Access 3-Gym Team (" + state.team.length + "/6)",
          "Starter: " + picksBySlug[state.starter].name,
          "Lineup: " + state.team.map(function (s) { return picksBySlug[s].name; }).join(" | "),
          "Coverage: " + cov.map(function (c) { return c.label + " -> " + c.rating; }).join("; "),
          "Share URL: " + url
        ];
        copyText(lines.join("\n"), function (ok) {
          setBtnFeedback(btnCopy, ok, null, "Copied");
          if (statusEl) {
            statusEl.textContent = ok ? "Team summary copied to clipboard." : "Copy manually from the summary above.";
          }
        });
      });
    }

    if (btnReset) {
      btnReset.addEventListener("click", function () {
        applyPreset("mudkip-core", true);
        if (statusEl) statusEl.textContent = "Reset to Mudkip 3-Gym Sweep preset.";
      });
    }

    /* Decode incoming URL parameters (?team=, ?starter=, ?preset=, ?pokemon=, ?gym=) */
    var params = new URLSearchParams(window.location.search);
    var pTeam = params.get("team") || "";
    var pStarter = (params.get("starter") || "").trim().toLowerCase();
    var pPreset = (params.get("preset") || "").trim().toLowerCase();
    var pPokemon = (params.get("pokemon") || "").trim().toLowerCase();
    var pGym = (params.get("gym") || "").trim().toLowerCase();

    if (pTeam) {
      var list = pTeam.split(",").map(function (s) { return s.trim().toLowerCase(); }).filter(function (s) { return !!picksBySlug[s]; });
      var detectedStarter = (starterSlugs.indexOf(pStarter) !== -1) ? pStarter : "";
      if (!detectedStarter) {
        list.forEach(function (s) {
          if (!detectedStarter && starterSlugs.indexOf(s) !== -1) detectedStarter = s;
        });
      }
      state.starter = detectedStarter || "mudkip";
      state.preset = "";
      state.team = sanitizeTeam(list, state.starter);
      renderBuilder(false);
      if (statusEl) statusEl.textContent = "Loaded shared team from URL.";
    } else if (pPreset && presetsById[pPreset]) {
      applyPreset(pPreset, false);
      if (statusEl) statusEl.textContent = "Loaded preset from URL: " + presetsById[pPreset].label;
    } else if (pStarter && starterSlugs.indexOf(pStarter) !== -1) {
      var starterMap = { mudkip: "mudkip-core", treecko: "treecko-fast", torchic: "torchic-breaker" };
      applyPreset(starterMap[pStarter] || "mudkip-core", false);
      if (statusEl) statusEl.textContent = "Loaded starter lineup from URL: " + picksBySlug[pStarter].name;
    } else if (pGym === "brawly") {
      applyPreset("ralts-brawly", false);
    } else if (pGym === "wattson") {
      applyPreset("wattson-wall", false);
    } else if (pGym === "roxanne") {
      applyPreset("mudkip-core", false);
    } else if (pPokemon && picksBySlug[pPokemon]) {
      if (starterSlugs.indexOf(pPokemon) !== -1) {
        var sm = { mudkip: "mudkip-core", treecko: "treecko-fast", torchic: "torchic-breaker" };
        applyPreset(sm[pPokemon], false);
      } else {
        state.starter = "mudkip";
        state.preset = "";
        var base = ["mudkip", pPokemon, "ralts", "shroomish", "wingull", "geodude"];
        state.team = sanitizeTeam(base, "mudkip");
        renderBuilder(false);
      }
      if (statusEl) statusEl.textContent = "Highlighted " + picksBySlug[pPokemon].name + " in Team Builder from URL.";
    } else {
      applyPreset("mudkip-core", false);
    }
  }

  var filterRoots = document.querySelectorAll("[data-filter-root]");
  Array.prototype.forEach.call(filterRoots, initFilterTable);
  initTeamBuilder();
})();
