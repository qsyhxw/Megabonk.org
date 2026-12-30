/* Spires of Azeroth 51-Point Talent Calculator & URL Build Sharer (zero-storage, zero deps, official TBC race-class matrix). */
(function () {
  "use strict";

  var dataEl = document.getElementById("saz-planner-data");
  if (!dataEl) return;
  var DATA;
  try {
    DATA = JSON.parse(dataEl.textContent);
  } catch (_e) {
    return;
  }

  var CAP = DATA.cap || 51;
  var MID_PRESSURE = DATA.mid_pressure || 0.035;
  var CLASSES = {};
  DATA.classes.forEach(function (c) { CLASSES[c.id] = c; });
  var RACIALS = {};
  DATA.racials.forEach(function (r) { RACIALS[r.race] = r; });
  var BOSSES = {};
  (DATA.bosses || []).forEach(function (b) { BOSSES[b.id] = b; });

  var state = {
    classId: DATA.classes[0].id,
    raceId: DATA.racials[0].race,
    bossId: (DATA.bosses && DATA.bosses[0] ? DATA.bosses[0].id : "ragnaros"),
    points: [[], [], []],
    midRun: 0,
    presetNote: ""
  };

  var classTabsEl = document.getElementById("pl-class-tabs");
  var raceSelectEl = document.getElementById("pl-race");
  var racePreviewEl = document.getElementById("pl-race-preview");
  var bossSelectEl = document.getElementById("pl-boss");
  var treesEl = document.getElementById("pl-trees");
  var spentEl = document.getElementById("pl-spent");
  var leftEl = document.getElementById("pl-left");
  var splitEl = document.getElementById("pl-split");
  var classMetaEl = document.getElementById("pl-class-meta");
  var buildLinkEl = document.getElementById("pl-build-link");
  var cardsLinkEl = document.getElementById("pl-cards-link");
  var activeListEl = document.getElementById("pl-active-list");
  var midInputEl = document.getElementById("pl-midrun");
  var midOutEl = document.getElementById("pl-midrun-out");
  var statusEl = document.getElementById("pl-status");
  var btnPreset = document.getElementById("pl-load-preset");
  var btnReset = document.getElementById("pl-reset");
  var btnShare = document.getElementById("pl-share");
  var btnCopyText = document.getElementById("pl-copy-text");

  function allowedRacesFor(cid) {
    var cls = CLASSES[cid];
    if (cls && Array.isArray(cls.allowedRaces) && cls.allowedRaces.length) {
      return cls.allowedRaces;
    }
    return DATA.racials.map(function (r) { return r.race; });
  }

  function isRaceAllowed(cid, rid) {
    return allowedRacesFor(cid).indexOf(rid) !== -1;
  }

  function defaultRaceFor(cid) {
    var preset = DATA.presets[cid];
    if (preset && preset.race && isRaceAllowed(cid, preset.race)) {
      return preset.race;
    }
    return allowedRacesFor(cid)[0];
  }

  function zeroPoints(cls) {
    return cls.trees.map(function (tr) {
      return tr.talents.map(function () { return 0; });
    });
  }

  function treeSum(arr) {
    var s = 0;
    for (var i = 0; i < arr.length; i++) s += arr[i];
    return s;
  }

  function totalSpent() {
    return treeSum(state.points[0]) + treeSum(state.points[1]) + treeSum(state.points[2]);
  }

  function pointsBeforeTier(tr, pts, tier) {
    var s = 0;
    for (var i = 0; i < tr.talents.length; i++) {
      if (tr.talents[i].tier < tier) s += pts[i];
    }
    return s;
  }

  function isTreeValid(tr, pts) {
    for (var i = 0; i < tr.talents.length; i++) {
      var p = pts[i] || 0;
      if (p < 0 || p > tr.talents[i].max) return false;
      if (p > 0) {
        var req = (tr.talents[i].tier - 1) * 5;
        if (pointsBeforeTier(tr, pts, tr.talents[i].tier) < req) return false;
      }
    }
    return true;
  }

  function canAdd(ti, ni) {
    var cls = CLASSES[state.classId];
    var tr = cls.trees[ti];
    var node = tr.talents[ni];
    var cur = state.points[ti][ni];
    if (cur >= node.max) return false;
    if (totalSpent() >= CAP) return false;
    var req = (node.tier - 1) * 5;
    return pointsBeforeTier(tr, state.points[ti], node.tier) >= req;
  }

  function canRemove(ti, ni) {
    var cur = state.points[ti][ni];
    if (cur <= 0) return false;
    var cls = CLASSES[state.classId];
    var tr = cls.trees[ti];
    var test = state.points[ti].slice();
    test[ni] = cur - 1;
    return isTreeValid(tr, test);
  }

  function encodeUrl() {
    var tStr = state.points.map(function (arr) { return arr.join(""); }).join("-");
    var params = new URLSearchParams();
    params.set("c", state.classId);
    params.set("r", state.raceId);
    params.set("t", tStr);
    if (state.midRun > 0) params.set("m", String(state.midRun));
    if (state.bossId && state.bossId !== "ragnaros") params.set("boss", state.bossId);
    return window.location.origin + window.location.pathname + "?" + params.toString();
  }

  function syncHistory() {
    try {
      var url = encodeUrl();
      if (window.history && typeof window.history.replaceState === "function") {
        window.history.replaceState(null, "", url);
      }
    } catch (_e) {}
  }

  function loadPreset(cid, keepNotice) {
    var cls = CLASSES[cid] || DATA.classes[0];
    var preset = DATA.presets[cls.id];
    state.classId = cls.id;
    state.points = zeroPoints(cls);
    if (preset && Array.isArray(preset.trees)) {
      for (var ti = 0; ti < 3; ti++) {
        if (Array.isArray(preset.trees[ti]) && preset.trees[ti].length === cls.trees[ti].talents.length) {
          state.points[ti] = preset.trees[ti].slice();
        }
      }
      state.raceId = defaultRaceFor(cls.id);
      state.presetNote = preset.label || (cls.name + " 51-pt preset");
    } else {
      state.raceId = defaultRaceFor(cls.id);
      state.presetNote = cls.name + " custom build";
    }
    if (!keepNotice && statusEl) {
      statusEl.textContent = "Loaded " + state.presetNote + " (" + totalSpent() + "/" + CAP + " pts).";
    }
  }

  function parseInitialUrl() {
    try {
      var params = new URLSearchParams(window.location.search);
      var bParam = (params.get("boss") || "").trim().toLowerCase();
      if (bParam && BOSSES[bParam]) state.bossId = bParam;

      var presetParam = (params.get("preset") || "").trim().toLowerCase();
      if (presetParam && CLASSES[presetParam]) {
        loadPreset(presetParam, true);
        var mPre = parseInt(params.get("m") || "0", 10);
        if (!isNaN(mPre) && mPre >= 0 && mPre <= CAP) state.midRun = mPre;
        return;
      }
      var cParam = (params.get("c") || "").trim().toLowerCase();
      var rParam = (params.get("r") || "").trim().toLowerCase();
      var tParam = (params.get("t") || "").trim();
      var mParam = parseInt(params.get("m") || "0", 10);
      if (cParam && CLASSES[cParam]) {
        state.classId = cParam;
        var cls = CLASSES[cParam];
        state.points = zeroPoints(cls);
        if (rParam && isRaceAllowed(cParam, rParam)) {
          state.raceId = rParam;
        } else {
          state.raceId = defaultRaceFor(cParam);
          if (rParam && statusEl) {
            statusEl.textContent = "Selected race is not valid for " + cls.name + " in build " + DATA.build + "; switched to " + RACIALS[state.raceId].raceName + ".";
          }
        }
        if (!isNaN(mParam) && mParam >= 0 && mParam <= CAP) state.midRun = mParam;
        if (tParam) {
          var parts = tParam.split("-");
          if (parts.length === 3) {
            var candidate = [[], [], []];
            var validAll = true;
            var sumAll = 0;
            for (var ti = 0; ti < 3; ti++) {
              var tr = cls.trees[ti];
              if (parts[ti].length !== tr.talents.length) { validAll = false; break; }
              for (var ni = 0; ni < tr.talents.length; ni++) {
                var val = parseInt(parts[ti].charAt(ni), 10);
                if (isNaN(val) || val < 0 || val > tr.talents[ni].max) { validAll = false; break; }
                candidate[ti].push(val);
                sumAll += val;
              }
              if (!validAll || !isTreeValid(tr, candidate[ti])) { validAll = false; break; }
            }
            if (validAll && sumAll <= CAP) {
              state.points = candidate;
              state.presetNote = cls.name + " shared URL build";
              return;
            }
          }
        }
        loadPreset(cParam, true);
        if (rParam && isRaceAllowed(cParam, rParam)) state.raceId = rParam;
        return;
      }
    } catch (_e) {}
    loadPreset("warrior", true);
  }

  function renderClassTabs() {
    classTabsEl.textContent = "";
    DATA.classes.forEach(function (cls) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "saz-pl-tab" + (cls.id === state.classId ? " is-active" : "");
      btn.setAttribute("aria-pressed", cls.id === state.classId ? "true" : "false");
      btn.dataset.classId = cls.id;
      var img = document.createElement("img");
      img.src = "/assets/spires-of-azeroth/icons/" + cls.icon + ".webp";
      img.width = 24;
      img.height = 24;
      img.alt = "";
      img.className = "saz-icon saz-icon--sm";
      var span = document.createElement("span");
      span.textContent = cls.name;
      btn.appendChild(img);
      btn.appendChild(span);
      btn.addEventListener("click", function () {
        if (state.classId !== cls.id) {
          loadPreset(cls.id, false);
          syncHistory();
          renderAll();
        }
      });
      classTabsEl.appendChild(btn);
    });
  }

  function renderRace() {
    if (!raceSelectEl) return;
    var allowed = allowedRacesFor(state.classId);
    if (allowed.indexOf(state.raceId) === -1) {
      state.raceId = defaultRaceFor(state.classId);
    }
    raceSelectEl.textContent = "";
    allowed.forEach(function (rid) {
      var r = RACIALS[rid];
      if (!r) return;
      var opt = document.createElement("option");
      opt.value = r.race;
      opt.textContent = r.raceName + " (" + r.faction + ") — " + r.cardName;
      raceSelectEl.appendChild(opt);
    });
    raceSelectEl.value = state.raceId;
    var curR = RACIALS[state.raceId] || RACIALS[allowed[0]];
    if (racePreviewEl && curR) {
      racePreviewEl.textContent = "";
      var img = document.createElement("img");
      img.src = "/assets/spires-of-azeroth/icons/" + curR.icon + ".webp";
      img.width = 28;
      img.height = 28;
      img.alt = "";
      img.className = "saz-icon saz-icon--sm";
      var txt = document.createElement("div");
      var strong = document.createElement("strong");
      strong.textContent = curR.raceName + " · " + curR.cardName + " (0 Energy, Exhaust)";
      var p = document.createElement("span");
      p.textContent = curR.text;
      txt.appendChild(strong);
      txt.appendChild(p);
      racePreviewEl.appendChild(img);
      racePreviewEl.appendChild(txt);
    }
  }

  function renderMidRun() {
    if (!midInputEl || !midOutEl) return;
    if (bossSelectEl && !bossSelectEl.options.length && Array.isArray(DATA.bosses)) {
      DATA.bosses.forEach(function (b) {
        var opt = document.createElement("option");
        opt.value = b.id;
        opt.textContent = b.name + " (" + b.hp[0] + "–" + b.hp[1] + " base HP)";
        bossSelectEl.appendChild(opt);
      });
    }
    if (bossSelectEl) bossSelectEl.value = state.bossId;
    var boss = BOSSES[state.bossId] || { name: "Ragnaros", hp: [820, 900] };
    midInputEl.value = String(state.midRun);
    var pct = (state.midRun * MID_PRESSURE * 100).toFixed(1).replace(/\.0$/, "");
    var lo = Math.round(boss.hp[0] * (1 + state.midRun * MID_PRESSURE));
    var hi = Math.round(boss.hp[1] * (1 + state.midRun * MID_PRESSURE));
    if (state.midRun === 0) {
      midOutEl.textContent = "0 mid-run pts = +0% enemy HP (allocate between runs for zero Hardened Foes penalty; " + boss.name + " stays " + boss.hp[0] + "–" + boss.hp[1] + " HP).";
    } else {
      midOutEl.textContent = state.midRun + " mid-run pt(s) = +" + pct + "% Hardened Foes enemy HP for this run (" + boss.name + " scales to " + lo + "–" + hi + " HP).";
    }
  }

  function renderTrees() {
    var cls = CLASSES[state.classId];
    treesEl.textContent = "";
    cls.trees.forEach(function (tr, ti) {
      var col = document.createElement("div");
      col.className = "saz-pl-tree";

      var head = document.createElement("div");
      head.className = "saz-pl-tree-head";
      var h3 = document.createElement("h3");
      h3.textContent = tr.name;
      var badge = document.createElement("span");
      badge.className = "saz-pl-tree-pts";
      badge.textContent = treeSum(state.points[ti]) + " pts";
      head.appendChild(h3);
      head.appendChild(badge);
      col.appendChild(head);

      var grid = document.createElement("div");
      grid.className = "saz-pl-grid";

      tr.talents.forEach(function (node, ni) {
        var cur = state.points[ti][ni];
        var req = (node.tier - 1) * 5;
        var unlocked = pointsBeforeTier(tr, state.points[ti], node.tier) >= req;
        var addOk = canAdd(ti, ni);
        var remOk = canRemove(ti, ni);

        var card = document.createElement("div");
        card.className = "saz-pl-node" + (cur >= node.max ? " is-max" : cur > 0 ? " is-active" : unlocked ? " is-open" : " is-locked");

        var top = document.createElement("div");
        top.className = "saz-pl-node-top";
        var img = document.createElement("img");
        img.src = "/assets/spires-of-azeroth/icons/" + node.icon + ".webp";
        img.width = 32;
        img.height = 32;
        img.alt = "";
        img.className = "saz-icon";
        var meta = document.createElement("div");
        meta.className = "saz-pl-node-meta";
        var title = document.createElement("strong");
        title.textContent = node.name;
        var rowInfo = document.createElement("span");
        rowInfo.textContent = "R" + node.tier + " (" + req + "+) · " + cur + "/" + node.max;
        meta.appendChild(title);
        meta.appendChild(rowInfo);
        top.appendChild(img);
        top.appendChild(meta);
        card.appendChild(top);

        var desc = document.createElement("p");
        desc.className = "saz-pl-node-desc";
        desc.textContent = cur === 1 && node.max > 1 && node.desc_r1 ? node.desc_r1 : (node.desc_max || node.desc_r1 || "");
        card.appendChild(desc);

        var actions = document.createElement("div");
        actions.className = "saz-pl-node-btns";
        var bMinus = document.createElement("button");
        bMinus.type = "button";
        bMinus.className = "saz-pl-step";
        bMinus.textContent = "−";
        bMinus.setAttribute("aria-label", "Remove point from " + node.name);
        bMinus.disabled = !remOk;
        bMinus.addEventListener("click", function () {
          if (canRemove(ti, ni)) {
            state.points[ti][ni] -= 1;
            syncHistory();
            renderAll();
          }
        });

        var bPlus = document.createElement("button");
        bPlus.type = "button";
        bPlus.className = "saz-pl-step";
        bPlus.textContent = "+";
        bPlus.setAttribute("aria-label", "Add point to " + node.name);
        bPlus.disabled = !addOk;
        bPlus.addEventListener("click", function () {
          if (canAdd(ti, ni)) {
            state.points[ti][ni] += 1;
            syncHistory();
            renderAll();
          }
        });

        actions.appendChild(bMinus);
        actions.appendChild(bPlus);
        card.appendChild(actions);
        grid.appendChild(card);
      });

      col.appendChild(grid);
      treesEl.appendChild(col);
    });
  }

  function renderSummary() {
    var cls = CLASSES[state.classId];
    var spent = totalSpent();
    var left = CAP - spent;
    var s0 = treeSum(state.points[0]);
    var s1 = treeSum(state.points[1]);
    var s2 = treeSum(state.points[2]);

    spentEl.textContent = spent + " / " + CAP;
    leftEl.textContent = left + " remaining";
    splitEl.textContent = cls.trees[0].name + " " + s0 + " / " + cls.trees[1].name + " " + s1 + " / " + cls.trees[2].name + " " + s2;
    if (classMetaEl) {
      classMetaEl.textContent = cls.name + " · " + cls.startingHp + " Base HP (+" + cls.noviceHp + " Novice) · T1: " + cls.t1Set;
    }
    if (buildLinkEl) {
      buildLinkEl.href = "/spires-of-azeroth/builds/" + cls.id + "/";
      buildLinkEl.textContent = cls.name + " Full Build Guide →";
    }
    if (cardsLinkEl) {
      cardsLinkEl.href = "/spires-of-azeroth/cards/?class=" + cls.id;
      cardsLinkEl.textContent = "All " + cls.cardCount + " " + cls.name + " Cards →";
    }

    activeListEl.textContent = "";
    var activeCount = 0;
    cls.trees.forEach(function (tr, ti) {
      tr.talents.forEach(function (node, ni) {
        var cur = state.points[ti][ni];
        if (cur > 0) {
          activeCount++;
          var li = document.createElement("li");
          var strong = document.createElement("strong");
          strong.textContent = "[" + tr.name + "] " + node.name + " (" + cur + "/" + node.max + "): ";
          var span = document.createElement("span");
          span.textContent = cur === 1 && node.max > 1 && node.desc_r1 ? node.desc_r1 : (node.desc_max || node.desc_r1 || "");
          li.appendChild(strong);
          li.appendChild(span);
          activeListEl.appendChild(li);
        }
      });
    });
    if (!activeCount) {
      var emptyLi = document.createElement("li");
      emptyLi.textContent = "No points allocated yet. Click + on Row 1 talents or load the recommended 51-pt preset.";
      activeListEl.appendChild(emptyLi);
    }
  }

  function renderAll() {
    renderClassTabs();
    renderRace();
    renderMidRun();
    renderTrees();
    renderSummary();
  }

  function copyString(text, okMsg) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(text).then(function () {
        if (statusEl) statusEl.textContent = okMsg;
      }, function () {
        fallbackCopy(text, okMsg);
      });
    } else {
      fallbackCopy(text, okMsg);
    }
  }

  function fallbackCopy(text, okMsg) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
      if (statusEl) statusEl.textContent = okMsg;
    } catch (_e) {
      if (statusEl) statusEl.textContent = "Share URL ready in your browser address bar.";
    }
    document.body.removeChild(ta);
  }

  if (raceSelectEl) {
    raceSelectEl.addEventListener("change", function () {
      if (isRaceAllowed(state.classId, raceSelectEl.value)) {
        state.raceId = raceSelectEl.value;
        syncHistory();
        renderRace();
      }
    });
  }

  if (bossSelectEl) {
    bossSelectEl.addEventListener("change", function () {
      if (BOSSES[bossSelectEl.value]) {
        state.bossId = bossSelectEl.value;
        syncHistory();
        renderMidRun();
      }
    });
  }

  if (midInputEl) {
    midInputEl.addEventListener("input", function () {
      var v = parseInt(midInputEl.value || "0", 10);
      state.midRun = isNaN(v) ? 0 : Math.max(0, Math.min(CAP, v));
      syncHistory();
      renderMidRun();
    });
  }

  if (btnPreset) {
    btnPreset.addEventListener("click", function () {
      loadPreset(state.classId, false);
      syncHistory();
      renderAll();
    });
  }

  if (btnReset) {
    btnReset.addEventListener("click", function () {
      state.points = zeroPoints(CLASSES[state.classId]);
      state.midRun = 0;
      syncHistory();
      renderAll();
      if (statusEl) statusEl.textContent = "Reset all talent points to 0/" + CAP + ".";
    });
  }

  if (btnShare) {
    btnShare.addEventListener("click", function () {
      var url = encodeUrl();
      syncHistory();
      copyString(url, "Copied shareable build link (" + totalSpent() + "/" + CAP + " pts) to clipboard!");
    });
  }

  if (btnCopyText) {
    btnCopyText.addEventListener("click", function () {
      var cls = CLASSES[state.classId];
      var r = RACIALS[state.raceId];
      var lines = [
        "Spires of Azeroth (" + DATA.build + ") — " + cls.name + " (" + totalSpent() + "/" + CAP + " pts)",
        "Race: " + (r ? r.raceName + " (" + r.cardName + ")" : state.raceId),
        "Split: " + cls.trees.map(function (tr, i) { return tr.name + " " + treeSum(state.points[i]); }).join(" / "),
        "Link: " + encodeUrl()
      ];
      cls.trees.forEach(function (tr, ti) {
        var picks = [];
        tr.talents.forEach(function (n, ni) {
          if (state.points[ti][ni] > 0) picks.push(n.name + " " + state.points[ti][ni] + "/" + n.max);
        });
        if (picks.length) lines.push(tr.name + ": " + picks.join(", "));
      });
      copyString(lines.join("\n"), "Copied build summary text to clipboard!");
    });
  }

  parseInitialUrl();
  renderAll();
})();
