/**
 * Pure Node stdlib regression tests for assets/anime-pixel-survivors/tools.js.
 * Covers B01 (URL param & hash preservation), B02 (single-source DOM pricing mutation),
 * B04 (evidence-bounded unknown code text), A01 (revive search hit), clipboard fallbacks,
 * malicious quote params, and empty passes=none roundtrip.
 */
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ROOT = path.resolve(__dirname, "..");
const TOOLS_JS = fs.readFileSync(path.join(ROOT, "assets/anime-pixel-survivors/tools.js"), "utf8");
const CODES_HTML = fs.readFileSync(path.join(ROOT, "anime-pixel-survivors/codes/index.html"), "utf8");
const WORLDS_HTML = fs.readFileSync(path.join(ROOT, "anime-pixel-survivors/worlds-and-gamepasses/index.html"), "utf8");

function decodeHtml(str) {
  return String(str)
    .replace(/&amp;/g, "&")
    .replace(/&quot;/g, '"')
    .replace(/&#x27;/g, "'")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">");
}

function parseAttrs(raw) {
  const out = {};
  const re = /([a-zA-Z0-9_-]+)(?:\s*=\s*"([^"]*)")?/g;
  let m;
  while ((m = re.exec(raw)) !== null) {
    out[m[1]] = m[2] !== undefined ? decodeHtml(m[2]) : "";
  }
  return out;
}

class FakeEl {
  constructor(tag, attrs = {}) {
    this.tagName = tag.toUpperCase();
    this.attrs = { ...attrs };
    this.id = attrs.id || "";
    this.value = attrs.value || "";
    this.checked = "checked" in attrs;
    this.hidden = "hidden" in attrs;
    this.textContent = "";
    this.options = [];
    this.children = [];
    this.listeners = {};
    this.style = {};
  }
  getAttribute(k) {
    return Object.prototype.hasOwnProperty.call(this.attrs, k) ? this.attrs[k] : null;
  }
  setAttribute(k, v) {
    this.attrs[k] = String(v);
    if (k === "id") this.id = String(v);
  }
  addEventListener(type, fn) {
    (this.listeners[type] ||= []).push(fn);
  }
  dispatch(type) {
    for (const fn of this.listeners[type] || []) fn({ target: this });
  }
  appendChild(child) {
    this.children.push(child);
    return child;
  }
  removeChild(child) {
    const idx = this.children.indexOf(child);
    if (idx !== -1) this.children.splice(idx, 1);
  }
  insertBefore(node, ref) {
    const oldIdx = this.children.indexOf(node);
    if (oldIdx !== -1) this.children.splice(oldIdx, 1);
    const refIdx = ref ? this.children.indexOf(ref) : -1;
    if (refIdx === -1) this.children.push(node);
    else this.children.splice(refIdx, 0, node);
  }
  focus() {}
  select() {}
  querySelectorAll(sel) {
    if (sel === "[data-sample-code]") return this.children.filter((c) => c.getAttribute("data-sample-code") !== null);
    if (sel === "[data-preset]") return this.children.filter((c) => c.getAttribute("data-preset") !== null);
    if (sel === "tr[data-status]") return this.children.filter((c) => c.tagName === "TR" && c.getAttribute("data-status") !== null);
    return [];
  }
}

function runToolsOnPage(html, fullUrl, options = {}) {
  const byId = new Map();
  const extraLists = { copyBtns: [], activeNodes: [], wrongRows: [] };

  function reg(el) {
    if (el.id) byId.set(el.id, el);
    return el;
  }

  // Parse planner container attrs (and optional mutated attrs)
  const plannerMatch = html.match(/<div[^>]*id="aps-worlds-planner"[^>]*>/);
  if (plannerMatch) {
    const attrs = { ...parseAttrs(plannerMatch[0]), ...(options.plannerOverrides || {}) };
    const root = reg(new FakeEl("div", attrs));
    for (const m of html.matchAll(/<button[^>]*data-preset="([^"]+)"[^>]*>/g)) {
      root.appendChild(new FakeEl("button", parseAttrs(m[0])));
    }
  }

  // Parse code checker container
  const checkerMatch = html.match(/<div[^>]*id="aps-code-checker"[^>]*>/);
  if (checkerMatch) {
    const root = reg(new FakeEl("div", parseAttrs(checkerMatch[0])));
    for (const m of html.matchAll(/<button[^>]*data-sample-code="([^"]+)"[^>]*>/g)) {
      root.appendChild(new FakeEl("button", parseAttrs(m[0])));
    }
  }

  // Parse selects and options
  for (const m of html.matchAll(/<select([^>]*)>([\s\S]*?)<\/select>/g)) {
    const sel = reg(new FakeEl("select", parseAttrs(m[1])));
    for (const om of m[2].matchAll(/<option([^>]*)>([\s\S]*?)<\/option>/g)) {
      const oa = parseAttrs(om[1]);
      sel.options.push({ value: oa.value !== undefined ? oa.value : decodeHtml(om[2]).trim() });
    }
    if (sel.options.length) sel.value = sel.options[0].value;
  }

  // Parse inputs
  for (const m of html.matchAll(/<input([^>]*)>/g)) {
    reg(new FakeEl("input", parseAttrs(m[1])));
  }

  // Parse buttons & spans/p with id
  for (const m of html.matchAll(/<(button|span|p)([^>]*id="[^"]+"[^>]*)>([\s\S]*?)<\/\1>/g)) {
    const el = reg(new FakeEl(m[1], parseAttrs(m[2])));
    el.textContent = decodeHtml(m[3].replace(/<[^>]+>/g, "")).trim();
  }

  // Parse wrong-game tbody
  const wrongTbodyMatch = html.match(/<tbody[^>]*id="aps-wrong-tbody"[^>]*>([\s\S]*?)<\/tbody>/);
  if (wrongTbodyMatch) {
    const tb = reg(new FakeEl("tbody", { id: "aps-wrong-tbody" }));
    for (const rm of wrongTbodyMatch[1].matchAll(/<tr([^>]*)>/g)) {
      const tr = reg(new FakeEl("tr", parseAttrs(rm[1])));
      tb.appendChild(tr);
      if (tr.getAttribute("data-code") !== null) extraLists.wrongRows.push(tr);
    }
  }

  // Parse gamepass tbody
  const passTbodyMatch = html.match(/<tbody[^>]*id="aps-pass-tbody"[^>]*>([\s\S]*?)<\/tbody>/);
  if (passTbodyMatch) {
    const tb = reg(new FakeEl("tbody", { id: "aps-pass-tbody" }));
    for (const rm of passTbodyMatch[1].matchAll(/<tr([^>]*)>/g)) {
      const tr = reg(new FakeEl("tr", parseAttrs(rm[1])));
      tb.appendChild(tr);
    }
  }

  const parsed = new URL(fullUrl);
  const locationObj = {
    origin: parsed.origin,
    pathname: parsed.pathname,
    search: parsed.search,
    hash: parsed.hash,
  };
  const historyCalls = [];
  const historyObj = {
    replaceState(_st, _t, nextUrl) {
      historyCalls.push(nextUrl);
      const u = new URL(nextUrl, locationObj.origin);
      locationObj.pathname = u.pathname;
      locationObj.search = u.search;
      locationObj.hash = u.hash;
    },
  };

  let copiedViaClipboard = null;
  const navigatorObj = options.navigator || {
    clipboard: {
      writeText(txt) {
        copiedViaClipboard = txt;
        return Promise.resolve();
      },
    },
  };

  const docListeners = {};
  const bodyEl = new FakeEl("body");
  const documentObj = {
    body: bodyEl,
    getElementById: (id) => byId.get(id) || null,
    querySelectorAll: (sel) => {
      if (sel === "[data-copy-code]") return extraLists.copyBtns;
      if (sel === "[data-active-code]") return extraLists.activeNodes;
      if (sel === "#aps-wrong-tbody tr[data-code]") return extraLists.wrongRows;
      return [];
    },
    createElement: (tag) => new FakeEl(tag),
    execCommand: () => Boolean(options.execCommandOk),
    addEventListener: (t, fn) => (docListeners[t] ||= []).push(fn),
  };

  const sandbox = {
    window: { location: locationObj, history: historyObj },
    document: documentObj,
    navigator: navigatorObj,
    URLSearchParams,
    Number,
    isFinite,
    parseInt,
    isNaN,
    String,
    Object,
    Array,
    Math,
  };
  vm.createContext(sandbox);
  vm.runInContext(TOOLS_JS, sandbox);
  for (const fn of docListeners.DOMContentLoaded || []) fn();

  return {
    byId,
    location: locationObj,
    historyCalls,
    getCopied: () => copiedViaClipboard,
  };
}

// 1. B01: Worlds URL params + hash preserved on load AND after interacting with planner
{
  const url = "https://megabonk.org/anime-pixel-survivors/worlds-and-gamepasses/?status=on-sale&sort=price-asc&q=half+HP#gamepasses-db";
  const env = runToolsOnPage(WORLDS_HTML, url);
  assert.equal(env.location.hash, "#gamepasses-db", "initial hash must be preserved");
  assert.equal(env.historyCalls.length, 0, "initial load must not clobber URL via replaceState");
  assert.equal(env.byId.get("aps-pass-count").textContent, "Showing 1 of 7 official Roblox GamePasses.");

  // Now toggle VIP checkbox: status/sort/q and #gamepasses-db must remain intact
  const vip = env.byId.get("aps-pass-vip");
  vip.checked = true;
  vip.dispatch("change");
  assert.equal(env.location.hash, "#gamepasses-db", "hash must stay preserved after planner update");
  const sp = new URLSearchParams(env.location.search);
  assert.equal(sp.get("status"), "on-sale");
  assert.equal(sp.get("sort"), "price-asc");
  assert.equal(sp.get("q"), "half HP");
  assert.equal(sp.get("passes"), "vip");
}

// 2. B01 on Codes page: hash #code-checker preserved on load & interaction
{
  const url = "https://megabonk.org/anime-pixel-survivors/codes/?code=OPENBETA#code-checker";
  const env = runToolsOnPage(CODES_HTML, url);
  assert.equal(env.location.hash, "#code-checker");
  assert.equal(env.byId.get("aps-check-verdict").textContent, "Wrong-Game Code");
  env.byId.get("aps-code-input").value = "MASKSANDREAPERS";
  env.byId.get("aps-code-input").dispatch("input");
  assert.equal(env.location.hash, "#code-checker");
  assert.match(env.location.search, /code=MASKSANDREAPERS/);
}

// 3. B02: Single-source DOM attributes drive planner math & advice (VIP 499 -> 549 yields 1197 R$ with Extra Life 249 + 2x Gear 399)
{
  const url = "https://megabonk.org/anime-pixel-survivors/worlds-and-gamepasses/?preset=full-onsale";
  const env = runToolsOnPage(WORLDS_HTML, url, {
    plannerOverrides: { "data-vip-price": "549", "data-vip-gems": "60", "data-life-price": "249", "data-gear-price": "399" },
  });
  assert.equal(env.byId.get("aps-out-robux").textContent, "1197 R$");
  assert.equal(env.byId.get("aps-out-gems").textContent, "1,800 Gems");
  assert.match(env.byId.get("aps-out-plan").textContent, /1197 R\$ total/);
}

// 3b. B02 strict zero-hardcode & overflow guard: invalid/missing/unsafe-integer DOM attrs must NEVER fall back or overflow
{
  const url = "https://megabonk.org/anime-pixel-survivors/worlds-and-gamepasses/?preset=full-onsale";
  for (const badVal of ["invalid", "9007199254740993", "9".repeat(400)]) {
    const env = runToolsOnPage(WORLDS_HTML, url, {
      plannerOverrides: { "data-vip-price": badVal },
    });
    assert.equal(env.byId.get("aps-out-robux").textContent, "—", `badVal=${badVal.slice(0, 20)} must degrade robux`);
    assert.equal(env.byId.get("aps-out-gems").textContent, "—");
    assert.equal(env.byId.get("aps-out-equiv").textContent, "Pricing unavailable");
    assert.doesNotMatch(env.byId.get("aps-out-robux").textContent, /499|748|Infinity/);
    assert.match(env.byId.get("aps-out-plan").textContent, /Pricing metadata is missing or invalid/);
  }
}

// 4. B04: Unknown code message stays strictly evidence-bounded
{
  const env = runToolsOnPage(CODES_HTML, "https://megabonk.org/anime-pixel-survivors/codes/?code=FAKE999");
  assert.equal(env.byId.get("aps-check-verdict").textContent, "Unverified / Not Listed");
  assert.doesNotMatch(env.byId.get("aps-check-detail").textContent, /has not launched a public promo code box/i);
}

// 5. A01: Searching "revive" finds Extra Life
{
  const env = runToolsOnPage(WORLDS_HTML, "https://megabonk.org/anime-pixel-survivors/worlds-and-gamepasses/?q=revive");
  assert.equal(env.byId.get("aps-pass-count").textContent, "Showing 1 of 7 official Roblox GamePasses.");
  const visible = env.byId.get("aps-pass-tbody").children.filter((tr) => tr.getAttribute("data-status") && !tr.hidden);
  assert.equal(visible.length, 1);
  assert.equal(visible[0].getAttribute("data-name"), "Extra Life");
}

// 6. Malicious quote params + passes=none roundtrip + clipboard fallback manual copy
{
  const env = runToolsOnPage(
    WORLDS_HTML,
    "https://megabonk.org/anime-pixel-survivors/worlds-and-gamepasses/?world=%22&status=%22&passes=none",
    {
      navigator: { clipboard: { writeText() { throw new Error("blocked"); } } },
      execCommandOk: false,
    }
  );
  assert.equal(env.byId.get("aps-out-robux").textContent, "0 R$");
  env.byId.get("aps-plan-share-btn").dispatch("click");
  assert.match(env.byId.get("aps-plan-share-status").textContent, /^Copy manually: .*passes=none.*#robux-planner$/);
}

// 7. Zero storage / zero fetch / zero hardcoded price constants static guard on tools.js (strip comments first)
const CODE_ONLY = TOOLS_JS.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/.*$/gm, "");
assert.doesNotMatch(CODE_ONLY, /\b(localStorage|sessionStorage|indexedDB|fetch|XMLHttpRequest)\b/);
assert.doesNotMatch(CODE_ONLY, /\b(499|399|249|748|1147)\b/, "tools.js must not hardcode Roblox pass prices");

console.log("PASS: Anime Pixel Survivors tools.js regression suite (8 assertions OK).");
