/* Midgard Survivors zero-storage interactive planner & filter tables (SOP v3.142).
   Zero network requests, zero localStorage/cookies. URL query params (?preset=, ?class=, ?set=, ?pacts=, ?mode=, ?boss=, ?mechanic=, ?map=) drive deep linking and sharing. */
(function () {
  "use strict";

  function clamp(num, min, max) {
    if (isNaN(num)) return min;
    return Math.max(min, Math.min(max, num));
  }

  function safeLower(v) {
    return (v == null ? "" : String(v)).trim().toLowerCase();
  }

  /* ---------- 1. GENERIC FILTER TABLES (?set=, ?map=, ?class=, ?role=, ?boss=, ?mechanic=) ---------- */
  function initFilterTables() {
    var wraps = document.querySelectorAll("[data-mg-filter]");
    if (!wraps.length) return;
    var params = new URLSearchParams(window.location.search);

    Array.prototype.forEach.call(wraps, function (wrap) {
      var table = wrap.querySelector("table");
      var tbody = table ? table.querySelector("tbody") : null;
      if (!tbody) return;

      var searchEl = wrap.querySelector("[data-filter-search]");
      var selects = Array.prototype.slice.call(wrap.querySelectorAll("[data-filter-select]"));
      var sortEl = wrap.querySelector("[data-filter-sort]");
      var countEl = wrap.querySelector("[data-filter-count]");
      var resetEl = wrap.querySelector("[data-filter-reset]");
      var bannerEl = wrap.querySelector("[data-filter-banner]");
      var emptyRow = tbody.querySelector("[data-empty-row]");
      var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
      var exactParam = wrap.getAttribute("data-exact-param") || "";
      var activeSlug = null;

      function applySort() {
        if (!sortEl) return;
        var parts = (sortEl.value || "").split(":");
        var key = parts[0];
        var dir = parts[1] === "desc" ? -1 : 1;
        rows.sort(function (a, b) {
          var av = safeLower(a.getAttribute("data-" + key));
          var bv = safeLower(b.getAttribute("data-" + key));
          var an = parseFloat(av);
          var bn = parseFloat(bv);
          if (!isNaN(an) && !isNaN(bn)) return (an - bn) * dir;
          return av.localeCompare(bv) * dir;
        });
        rows.forEach(function (r) { tbody.appendChild(r); });
        if (emptyRow) tbody.appendChild(emptyRow);
      }

      function rowText(tr) {
        return Array.prototype.map.call(tr.cells, function (c) {
          return (c.textContent || "").trim().toLowerCase();
        }).join(" ");
      }

      function apply() {
        applySort();
        var q = searchEl ? safeLower(searchEl.value) : "";
        var visible = 0;
        var matchedRow = null;

        rows.forEach(function (tr) {
          var ok = true;
          var slug = safeLower(tr.getAttribute("data-slug"));
          tr.classList.remove("mg-row-focus");

          if (activeSlug && slug !== activeSlug) {
            ok = false;
          }
          if (ok && q && rowText(tr).indexOf(q) === -1) {
            ok = false;
          }
          if (ok) {
            for (var i = 0; i < selects.length; i++) {
              var sel = selects[i];
              var attr = sel.getAttribute("data-filter-select");
              var val = safeLower(sel.value);
              if (val && val !== "all") {
                var rv = safeLower(tr.getAttribute("data-" + attr));
                var parts = rv.split(",").map(function (s) { return s.trim(); });
                if (parts.indexOf(val) === -1) {
                  ok = false;
                  break;
                }
              }
            }
          }
          tr.hidden = !ok;
          if (ok) {
            visible += 1;
            if (activeSlug && slug === activeSlug) {
              tr.classList.add("mg-row-focus");
              matchedRow = tr;
            }
          }
        });

        if (emptyRow) emptyRow.hidden = visible > 0;
        if (countEl) {
          countEl.textContent = "Showing " + visible + " of " + rows.length + " entries";
        }
        if (bannerEl) {
          if (activeSlug && matchedRow) {
            bannerEl.hidden = false;
            bannerEl.textContent = "Direct filter active (" + exactParam + "=" + activeSlug + "). Click Reset to view all " + rows.length + " entries.";
          } else {
            bannerEl.hidden = true;
          }
        }
      }

      function resetAll() {
        activeSlug = null;
        if (searchEl) searchEl.value = "";
        selects.forEach(function (sel) { sel.value = "all"; });
        apply();
      }

      function unlockHash(hashStr) {
        var id = (hashStr || window.location.hash || "").replace(/^#/, "");
        if (!id) return;
        var target = document.getElementById(id);
        if (target && tbody.contains(target) && target.hidden) {
          resetAll();
          target.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }

      if (searchEl) {
        searchEl.addEventListener("input", function () {
          activeSlug = null;
          apply();
        });
      }
      selects.forEach(function (sel) {
        sel.addEventListener("change", function () {
          activeSlug = null;
          apply();
        });
      });
      if (sortEl) sortEl.addEventListener("change", apply);
      if (resetEl) resetEl.addEventListener("click", resetAll);

      document.addEventListener("click", function (e) {
        var a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
        if (a) unlockHash(a.getAttribute("href"));
      });
      window.addEventListener("hashchange", function () { unlockHash(window.location.hash); });

      // Read query params safely without ever interpolating into CSS selectors
      if (exactParam) {
        var ep = safeLower(params.get(exactParam));
        if (ep) {
          var exists = rows.some(function (r) { return safeLower(r.getAttribute("data-slug")) === ep; });
          if (exists) activeSlug = ep;
        }
      }
      var qParam = params.get("q");
      if (qParam && searchEl) searchEl.value = qParam;

      selects.forEach(function (sel) {
        var attr = sel.getAttribute("data-filter-select");
        var v = safeLower(params.get(attr));
        if (v) {
          Array.prototype.forEach.call(sel.options, function (opt) {
            if (safeLower(opt.value) === v) sel.value = opt.value;
          });
        }
      });

      apply();
      unlockHash(window.location.hash);
    });
  }

  /* ---------- 2. BUILD PLANNER & PATCH 0.3.7.3 FORMULA CALCULATOR ---------- */
  function initBuildPlanner() {
    var dataEl = document.getElementById("mg-planner-data");
    if (!dataEl) return;
    var DATA;
    try {
      DATA = JSON.parse(dataEl.textContent);
    } catch (e) {
      return;
    }

    var byId = function (arr) {
      var m = {};
      arr.forEach(function (x) { m[x.id] = x; });
      return m;
    };

    var CLASSES = byId(DATA.classes);
    var SETS = byId(DATA.sets);
    var PACTS = byId(DATA.pacts);
    var PRESETS = byId(DATA.presets);

    var selPreset = document.getElementById("mg-preset");
    var selClass = document.getElementById("mg-class");
    var selSet = document.getElementById("mg-set");
    var selMode = document.getElementById("mg-mode");
    var pactBox = document.getElementById("mg-pacts");

    var inNormalLv = document.getElementById("mg-normal-lv");
    var inCardPct = document.getElementById("mg-card-pct");
    var inStacks = document.getElementById("mg-stacks");
    var inAfflictions = document.getElementById("mg-afflictions");
    var inFreeSlots = document.getElementById("mg-free-slots");
    var inStarPct = document.getElementById("mg-star-pct");
    var inBaseCd = document.getElementById("mg-base-cd");
    var inHaste = document.getElementById("mg-haste");

    var outSprite = document.getElementById("mg-out-sprite");
    var outTitle = document.getElementById("mg-out-title");
    var outSubtitle = document.getElementById("mg-out-subtitle");
    var outKpis = document.getElementById("mg-out-kpis");
    var outMath = document.getElementById("mg-out-math");
    var outAlerts = document.getElementById("mg-out-alerts");
    var outLinks = document.getElementById("mg-out-links");
    var outShareStatus = document.getElementById("mg-share-status");
    var btnShare = document.getElementById("mg-btn-share");
    var btnReset = document.getElementById("mg-btn-reset");

    function checkedPacts() {
      var list = [];
      pactBox.querySelectorAll('input[type="checkbox"]:checked').forEach(function (cb) {
        if (PACTS[cb.value] && list.indexOf(cb.value) === -1) list.push(cb.value);
      });
      return list;
    }

    function applyPreset(pid) {
      var pr = PRESETS[pid];
      if (!pr) return;
      selPreset.value = pr.id;
      if (CLASSES[pr.class_id]) selClass.value = pr.class_id;
      if (SETS[pr.set_id]) selSet.value = pr.set_id;
      if (selMode) selMode.value = pr.mode || "endless-tower";
      pactBox.querySelectorAll('input[type="checkbox"]').forEach(function (cb) {
        cb.checked = pr.pacts.indexOf(cb.value) !== -1;
      });
      inNormalLv.value = String(pr.normal_lv != null ? pr.normal_lv : 7);
      inCardPct.value = String(pr.card_pct != null ? pr.card_pct : 6);
      inStacks.value = String(pr.stacks != null ? pr.stacks : 0);
      inAfflictions.value = String(pr.afflictions != null ? pr.afflictions : 2);
      inFreeSlots.value = String(pr.free_slots != null ? pr.free_slots : 0);
      inStarPct.value = String(pr.star_pct != null ? pr.star_pct : 55);
      inBaseCd.value = String(pr.base_cd != null ? pr.base_cd : 2.0);
      inHaste.value = String(pr.haste != null ? pr.haste : 0.35);
    }

    function compute() {
      var cls = CLASSES[selClass.value] || DATA.classes[0];
      var st = SETS[selSet.value] || DATA.sets[0];
      var mode = selMode ? selMode.value : "endless-tower";
      var pacts = checkedPacts();

      var normalLv = clamp(parseInt(inNormalLv.value, 10), 5, 25);
      var cardPct = clamp(parseFloat(inCardPct.value), 0, 50);
      var stacks = clamp(parseInt(inStacks.value, 10), 0, 200);
      var afflictions = clamp(parseInt(inAfflictions.value, 10), 0, 3);
      var freeSlots = clamp(parseInt(inFreeSlots.value, 10), 0, 5);
      var starPct = clamp(parseInt(inStarPct.value, 10), 0, 120);
      var baseCd = clamp(parseFloat(inBaseCd.value), 0.2, 30);
      var haste = clamp(parseFloat(inHaste.value), 0, 5);

      var exLv = Math.max(1, normalLv - 4);
      var extraLv = exLv - 1;
      var exBonusPct = (Math.min(extraLv, 5) * 10) + (Math.min(Math.max(extraLv - 5, 0), 140) * 5) + (Math.max(extraLv - 145, 0) * 2.5);
      var autocastMult = 1 + 6 * (cardPct / 100);
      var mobStacks = Math.min(stacks, 20);
      var reactionBossMult = 1 + 0.06 * stacks;
      var reactionMobMult = 1 + 0.06 * mobStacks;

      var hasAgony = pacts.indexOf("agony") !== -1;
      var agonyMult = hasAgony ? (1 + 0.12 * afflictions) : 1.0;

      var hasDevotion = pacts.indexOf("devotion") !== -1;
      var hasSolitude = pacts.indexOf("solitude") !== -1;
      var devHaste = hasDevotion ? (0.08 * freeSlots) : 0;
      var totalHaste = haste + devHaste;
      var finalCd = baseCd / (1 + totalHaste);

      var maxDanger = 0;
      pacts.forEach(function (pid) {
        if (PACTS[pid] && PACTS[pid].unlock > maxDanger) maxDanger = PACTS[pid].unlock;
      });

      var errors = [];
      var warnings = [];

      if (pacts.length > 3) {
        errors.push("Gray's Pacts limit exceeded: selected " + pacts.length + " of max 3 pacts. Uncheck " + (pacts.length - 3) + " pact(s).");
      }
      if (starPct > 60) {
        warnings.push("Star Potential +% all stats (" + starPct + "%) exceeds the +60% cap by +" + (starPct - 60) + "%. Extra % beyond +60% is wasted on Star Potential lines (Einherjar, item-innate all-stats % and normal cards still stack uncapped).");
      }
      if (cls.id === "mage" && pacts.indexOf("elements") !== -1) {
        warnings.push("Wizard / High Wizard trap: Pact of the Elements cannot build Wizard elemental reaction stacks (20/200 cap). Swap it for Pact of Affinity, Glacial Pact or Pact of Agony.");
      }
      if (st.is_ns_dmg) {
        warnings.push("Patch 0.3.7.2 note: " + st.name + " includes 'N s of your damage' mechanics whose self-compounding bug was fixed (~13x lower runaway damage). Retest DPS on Training Ground dummies.");
      }
      if (pacts.indexOf("obsession") !== -1 && freeSlots < 3) {
        warnings.push("Pact of Obsession requires carrying exactly 1 attack skill — verify your free attack slots match.");
      }
      if (cls.id === "super-novice") {
        warnings.push("Super Novice Patch 0.3.7.3: Blessing, Increase AGI, Improve Concentration & Ninja Aura are now passives (free active slots), and Clone Blade casts your equipped skills at full level. Keep Plagiarism damage multipliers <= 2.");
      }

      return {
        cls: cls, st: st, mode: mode, pacts: pacts,
        normalLv: normalLv, exLv: exLv, exBonusPct: exBonusPct,
        cardPct: cardPct, autocastMult: autocastMult,
        stacks: stacks, mobStacks: mobStacks, reactionBossMult: reactionBossMult, reactionMobMult: reactionMobMult,
        afflictions: afflictions, hasAgony: hasAgony, agonyMult: agonyMult,
        freeSlots: freeSlots, hasDevotion: hasDevotion, hasSolitude: hasSolitude,
        starPct: starPct, baseCd: baseCd, totalHaste: totalHaste, finalCd: finalCd,
        maxDanger: maxDanger, errors: errors, warnings: warnings
      };
    }

    function buildShareUrl(st) {
      var u = new URL(window.location.href);
      u.search = "";
      u.searchParams.set("class", st.cls.id);
      u.searchParams.set("set", st.st.id);
      u.searchParams.set("mode", st.mode);
      u.searchParams.set("pacts", st.pacts.join(","));
      u.searchParams.set("nlv", String(st.normalLv));
      u.searchParams.set("card", String(st.cardPct));
      u.searchParams.set("stacks", String(st.stacks));
      u.searchParams.set("aff", String(st.afflictions));
      u.searchParams.set("free", String(st.freeSlots));
      u.searchParams.set("star", String(st.starPct));
      u.searchParams.set("cd", String(st.baseCd));
      u.searchParams.set("haste", String(inHaste.value));
      return u.toString();
    }

    function render() {
      var st = compute();
      if (outSprite) {
        outSprite.src = st.cls.sprite;
        outSprite.alt = st.cls.short + " class sprite";
      }
      if (outTitle) outTitle.textContent = st.cls.name;
      if (outSubtitle) outSubtitle.textContent = st.st.name + " · " + st.pacts.length + "/3 Pacts (Danger " + st.maxDanger + "+)";

      // KPIs
      outKpis.textContent = "";
      var kpis = [
        ["EX Level", "EX Lv " + st.exLv + " (+" + st.exBonusPct + "%)"],
        ["Autocast Mult", "x" + st.autocastMult.toFixed(2)],
        ["Final Cooldown", st.finalCd.toFixed(2) + " s"],
        ["Punish on Break", "x5.20 (+300% x 1.3)"]
      ];
      kpis.forEach(function (pair) {
        var box = document.createElement("div");
        box.className = "mg-kpi";
        var lbl = document.createElement("span");
        var val = document.createElement("strong");
        lbl.textContent = pair[0];
        val.textContent = pair[1];
        box.appendChild(lbl);
        box.appendChild(val);
        outKpis.appendChild(box);
      });

      // Detailed formula readout
      outMath.textContent = "";
      var rows = [
        ["Class Rule", st.cls.class_rule],
        ["Selected Set", st.st.name + " (Drops: " + st.st.maps + ")"],
        ["2pc / 4pc Bonus", st.st.two_pc + " | " + st.st.four_pc],
        ["Pacts (" + st.pacts.length + "/3)", st.pacts.length ? st.pacts.map(function (id) { return PACTS[id].name; }).join(", ") : "None selected"],
        ["EX Inheritance", "Normal Lv " + st.normalLv + " -> EX Lv " + st.exLv + " (+" + st.exBonusPct + "% standard tier over EX Lv 1 base; skill-specific rates vary)"],
        ["Owned-Skill Card Proc", st.cardPct + "% card -> x(1 + 6 x " + (st.cardPct / 100).toFixed(2) + ") = x" + st.autocastMult.toFixed(2)],
        ["Reaction Resonance", st.stacks + " boss stacks = x" + st.reactionBossMult.toFixed(2) + " (mob cap " + st.mobStacks + " = x" + st.reactionMobMult.toFixed(2) + ")"],
        ["Pact of Agony", st.hasAgony ? (st.afflictions + " afflictions -> x" + st.agonyMult.toFixed(2)) : "Not equipped (max x1.36 at 3 afflictions)"],
        ["Cooldown Formula", st.baseCd.toFixed(2) + "s / (1 + " + st.totalHaste.toFixed(2) + " haste) = " + st.finalCd.toFixed(2) + "s"],
        ["Star Potential Cap", Math.min(st.starPct, 60) + "% active / 60% cap" + (st.starPct > 60 ? " (" + (st.starPct - 60) + "% overflow)" : "")]
      ];
      if (st.hasDevotion) {
        rows.push(["Pact of Devotion (" + st.freeSlots + " free)", "+" + (st.freeSlots * 20) + "% skill dmg · +" + (st.freeSlots * 0.08).toFixed(2) + " haste · +" + (st.freeSlots * 10) + "% area"]);
      }
      if (st.hasSolitude) {
        rows.push(["Pact of Solitude (" + st.freeSlots + " free)", "+" + st.freeSlots + " targets · +" + (st.freeSlots * 0.5).toFixed(1) + " reach · +" + (st.freeSlots * 12) + "% basic dmg · +" + (st.freeSlots * 4) + "% crit"]);
      }
      rows.forEach(function (pair) {
        var row = document.createElement("div");
        row.className = "mg-kv-row";
        var k = document.createElement("span");
        var v = document.createElement("strong");
        k.textContent = pair[0];
        v.textContent = pair[1];
        row.appendChild(k);
        row.appendChild(v);
        outMath.appendChild(row);
      });

      // Alerts
      outAlerts.textContent = "";
      if (!st.errors.length && !st.warnings.length) {
        var okLi = document.createElement("li");
        okLi.className = "mg-alert-ok";
        okLi.textContent = "Valid Patch 0.3.7.3 setup: Pact count (<=3) and Star Potential (+60% cap) pass all checks.";
        outAlerts.appendChild(okLi);
      }
      st.errors.forEach(function (msg) {
        var li = document.createElement("li");
        li.className = "mg-alert-err";
        li.textContent = msg;
        outAlerts.appendChild(li);
      });
      st.warnings.forEach(function (msg) {
        var li = document.createElement("li");
        li.className = "mg-alert-warn";
        li.textContent = msg;
        outAlerts.appendChild(li);
      });

      // Dynamic deep links out to Equipment Filter, Boss Directory, and Class Guide
      outLinks.textContent = "";
      var linkList = [
        { href: "/midgard-survivors/equipment/?set=" + encodeURIComponent(st.st.id), label: "Farm " + st.st.name + " in Equipment Filter ->" },
        { href: "/midgard-survivors/builds/?class=" + encodeURIComponent(st.cls.id), label: "View " + st.cls.short + " in Classes Table ->" }
      ];
      if (st.st.boss_slugs && st.st.boss_slugs.length) {
        linkList.push({
          href: "/midgard-survivors/mvp-bosses/?boss=" + encodeURIComponent(st.st.boss_slugs[0]),
          label: "Counter Map MVP in Boss Guide ->"
        });
      }
      if (st.cls.guide_url && st.cls.guide_url.indexOf("?class=") === -1) {
        linkList.unshift({ href: st.cls.guide_url, label: "Open Full " + st.cls.short + " Deep Guide ->" });
      }
      linkList.forEach(function (item) {
        var a = document.createElement("a");
        a.className = "mg-deep-link";
        a.href = item.href;
        a.textContent = item.label;
        outLinks.appendChild(a);
      });
    }

    // Bind events
    selPreset.addEventListener("change", function () {
      if (selPreset.value && PRESETS[selPreset.value]) {
        applyPreset(selPreset.value);
        render();
      }
    });
    [selClass, selSet, selMode, inNormalLv, inCardPct, inStacks, inAfflictions, inFreeSlots, inStarPct, inBaseCd, inHaste].forEach(function (el) {
      if (el) el.addEventListener("input", render);
      if (el) el.addEventListener("change", render);
    });
    pactBox.addEventListener("change", render);

    if (btnReset) {
      btnReset.addEventListener("click", function () {
        applyPreset("high-wizard-reaction");
        if (window.history && window.history.replaceState) {
          window.history.replaceState(null, "", window.location.pathname);
        }
        if (outShareStatus) outShareStatus.textContent = "Reset to default preset.";
        render();
      });
    }

    if (btnShare) {
      btnShare.addEventListener("click", function () {
        var st = compute();
        var shareUrl = buildShareUrl(st);
        if (window.history && window.history.replaceState) {
          window.history.replaceState(null, "", shareUrl);
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(shareUrl).then(function () {
            if (outShareStatus) outShareStatus.textContent = "Shareable URL copied! (Zero browser storage used.)";
          }).catch(function () {
            if (outShareStatus) outShareStatus.textContent = "URL updated in address bar — copy it directly to share.";
          });
        } else {
          if (outShareStatus) outShareStatus.textContent = "URL updated in address bar — copy it directly to share.";
        }
      });
    }

    // Hydrate from query params (?preset=, ?class=, ?set=, ?pacts=, ?mode=, ...)
    var params = new URLSearchParams(window.location.search);
    var pPreset = safeLower(params.get("preset"));
    if (pPreset && PRESETS[pPreset]) {
      applyPreset(pPreset);
    } else {
      applyPreset("high-wizard-reaction");
    }

    var pClass = safeLower(params.get("class"));
    if (pClass && CLASSES[pClass]) {
      selClass.value = pClass;
      if (!pPreset && CLASSES[pClass].preset_id && PRESETS[CLASSES[pClass].preset_id]) {
        applyPreset(CLASSES[pClass].preset_id);
        selClass.value = pClass;
      }
    }
    var pSet = safeLower(params.get("set"));
    if (pSet && SETS[pSet]) selSet.value = pSet;

    var pMode = safeLower(params.get("mode"));
    if (pMode && selMode) {
      Array.prototype.forEach.call(selMode.options, function (opt) {
        if (safeLower(opt.value) === pMode) selMode.value = opt.value;
      });
    }
    var pPacts = params.get("pacts");
    if (pPacts !== null) {
      var wanted = pPacts.split(",").map(safeLower).filter(Boolean);
      pactBox.querySelectorAll('input[type="checkbox"]').forEach(function (cb) {
        cb.checked = wanted.indexOf(safeLower(cb.value)) !== -1;
      });
    }
    if (params.get("nlv")) inNormalLv.value = String(clamp(parseInt(params.get("nlv"), 10), 5, 25));
    if (params.get("card")) inCardPct.value = String(clamp(parseFloat(params.get("card")), 0, 50));
    if (params.get("stacks")) inStacks.value = String(clamp(parseInt(params.get("stacks"), 10), 0, 200));
    if (params.get("aff")) inAfflictions.value = String(clamp(parseInt(params.get("aff"), 10), 0, 3));
    if (params.get("free")) inFreeSlots.value = String(clamp(parseInt(params.get("free"), 10), 0, 5));
    if (params.get("star")) inStarPct.value = String(clamp(parseInt(params.get("star"), 10), 0, 120));
    if (params.get("cd")) inBaseCd.value = String(clamp(parseFloat(params.get("cd")), 0.2, 30));
    if (params.get("haste")) inHaste.value = String(clamp(parseFloat(params.get("haste")), 0, 5));

    render();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      initFilterTables();
      initBuildPlanner();
    });
  } else {
    initFilterTables();
    initBuildPlanner();
  }
})();
