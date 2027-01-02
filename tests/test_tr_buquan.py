import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TrBuquanTests(unittest.TestCase):
    def test_new_single_entity_guides_structure_and_param_links(self):
        expected = [
            (
                ROOT / "tr/guides/builds/fox-best-build/index.html",
                "https://megabonk.org/tr/guides/builds/fox-best-build/",
                "/guides/builds/builder/?character=fox",
                "/guides/stats/luck-explained/?preset=fox-early",
            ),
            (
                ROOT / "tr/guides/builds/cl4nk-best-build/index.html",
                "https://megabonk.org/tr/guides/builds/cl4nk-best-build/",
                "/guides/builds/builder/?character=cl4nk",
                "/tier-lists/maker/?category=weapons",
            ),
        ]
        for path, canon, link1, link2 in expected:
            with self.subTest(path=path.as_posix()):
                self.assertTrue(path.is_file())
                html_text = path.read_text(encoding="utf-8")
                self.assertIn('<html lang="tr">', html_text)
                self.assertIn('data-format="build"', html_text)
                self.assertIn(f'<link rel="canonical" href="{canon}">', html_text)
                self.assertIn(link1, html_text)
                self.assertIn(link2, html_text)
                self.assertIn('class="loadout"', html_text)
                self.assertIn('class="tr-action-strip"', html_text)
                self.assertIn('<section id="faq"', html_text)
                self.assertGreaterEqual(len(re.findall(r"<img\b", html_text)), 15)
                # Ensure visible FAQ count matches FAQPage JSON-LD
                faq_ld = next(
                    json.loads(block)
                    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_text, re.S)
                    if '"FAQPage"' in block
                )
                self.assertEqual(len(faq_ld["mainEntity"]), html_text.count("<details>"))

    def test_existing_tr_pages_have_param_linkage(self):
        checks = {
            "tr/index.html": [
                "/tr/guides/builds/fox-best-build/",
                "/tr/guides/builds/cl4nk-best-build/",
                "/guides/builds/builder/?character=fox",
                "/guides/stats/luck-explained/?preset=fox-early",
            ],
            "tr/guides/builds/index.html": [
                'id="tr-builds-workbench"',
                "/tr/guides/builds/fox-best-build/",
                "/tr/guides/builds/cl4nk-best-build/",
                "/tr/guides/builds/noelle-best-build",
                "/guides/builds/builder/?character=fox",
                "/guides/builds/builder/?character=cl4nk",
                "/assets/tr/tr-builds-filter.js?v=",
            ],
            "tr/guides/builds/noelle-best-build.html": [
                "/guides/builds/builder/?character=noelle",
                "/tr/guides/builds/?character=noelle",
                "/tr/guides/builds/fox-best-build/",
                "/tr/guides/builds/cl4nk-best-build/",
                '<section id="faq"',
                '"inLanguage":"tr"',
            ],
            "tr/guides/characters/fox-kitsune-guide.html": [
                "/tr/guides/builds/fox-best-build/",
                "/guides/builds/builder/?character=fox",
                "/guides/stats/luck-explained/?preset=fox-early",
                "/tr/guides/builds/?character=fox",
            ],
            "tr/leaderboard/index.html": [
                "/tr/guides/builds/fox-best-build/",
                "/tr/guides/builds/cl4nk-best-build/",
                "/guides/builds/builder/?character=dicehead",
                "/tier-lists/maker/?category=characters",
            ],
        }
        for rel, tokens in checks.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            for tok in tokens:
                with self.subTest(page=rel, token=tok):
                    self.assertIn(tok, text)

    def test_reciprocal_hreflang_with_english_guides(self):
        pairs = [
            (
                ROOT / "tr/guides/builds/fox-best-build/index.html",
                ROOT / "guides/builds/fox-best-build.html",
                "https://megabonk.org/tr/guides/builds/fox-best-build/",
                "https://megabonk.org/guides/builds/fox-best-build",
            ),
            (
                ROOT / "tr/guides/builds/cl4nk-best-build/index.html",
                ROOT / "guides/builds/cl4nk-best-build.html",
                "https://megabonk.org/tr/guides/builds/cl4nk-best-build/",
                "https://megabonk.org/guides/builds/cl4nk-best-build",
            ),
        ]
        for tr_p, en_p, tr_u, en_u in pairs:
            tr_txt = tr_p.read_text(encoding="utf-8")
            en_txt = en_p.read_text(encoding="utf-8")
            self.assertIn(f'hreflang="en" href="{en_u}"', tr_txt)
            self.assertIn(f'hreflang="tr" href="{tr_u}"', tr_txt)
            self.assertIn(f'hreflang="x-default" href="{en_u}"', tr_txt)
            self.assertIn(f'hreflang="tr" href="{tr_u}"', en_txt)
            self.assertIn(f'hreflang="en" href="{en_u}"', en_txt)
            self.assertIn(f'hreflang="x-default" href="{en_u}"', en_txt)

    def test_tr_builds_filter_js_safe_params_and_zero_storage(self):
        js_text = (ROOT / "assets/tr/tr-builds-filter.js").read_text(encoding="utf-8")
        self.assertNotIn("localStorage", js_text)
        self.assertNotIn("sessionStorage", js_text)
        self.assertNotIn("document.cookie", js_text)
        self.assertNotIn("querySelector('option[", js_text)
        self.assertNotIn('querySelector("option[', js_text)
        # Execute Node syntax & truth-table check including malicious quote param ?character=%22
        node_script = r"""
const fs = require('fs');
const vm = require('vm');
const code = fs.readFileSync(process.argv[1], 'utf8');

function runCase(search) {
  let domCb = null;
  const makeSelect = (vals) => ({
    options: vals.map(v => ({ value: v })),
    selectedIndex: 0,
    get value() { return this.options[this.selectedIndex].value; },
    listeners: {},
    addEventListener(ev, fn) { this.listeners[ev] = fn; }
  });
  const cards = [
    { attrs: { 'data-slug': 'fox', 'data-tier': 'C', 'data-styles': 'luck,meta', 'data-search': 'fox tilki fire staff' }, hidden: false },
    { attrs: { 'data-slug': 'cl4nk', 'data-tier': 'S', 'data-styles': 'crit,meta', 'data-search': 'cl4nk clank revolver' }, hidden: false },
    { attrs: { 'data-slug': 'noelle', 'data-tier': 'B', 'data-styles': 'freeze,control', 'data-search': 'noelle frostwalker' }, hidden: false }
  ].map(c => ({ ...c, getAttribute(k) { return this.attrs[k] || ''; } }));

  const els = {
    'tr-builds-workbench': { querySelectorAll: () => cards },
    'tr-filter-character': makeSelect(['all', 'fox', 'cl4nk', 'noelle']),
    'tr-filter-tier': makeSelect(['all', 'S', 'A', 'B', 'C']),
    'tr-filter-style': makeSelect(['all', 'luck', 'crit', 'freeze']),
    'tr-filter-search': {
      value: '',
      listeners: {},
      addEventListener(ev, fn) { this.listeners[ev] = fn; }
    },
    'tr-filter-count': { textContent: '' },
    'tr-filter-empty': { hidden: true },
    'tr-filter-share': { addEventListener() {} },
    'tr-filter-reset': { addEventListener() {} },
    'tr-filter-status': { textContent: '' },
    'tr-share-fallback': { hidden: true },
    'tr-share-url': { value: '' }
  };
  let lastUrl = '';
  const sandbox = {
    URLSearchParams,
    window: {
      location: { origin: 'https://megabonk.org', pathname: '/tr/guides/builds/', search, hash: '' },
      history: { replaceState(_s, _t, u) { lastUrl = u; } }
    },
    navigator: {},
    document: {
      readyState: 'complete',
      getElementById: (id) => els[id] || null,
      addEventListener: (ev, fn) => { domCb = fn; }
    }
  };
  vm.runInNewContext(code, sandbox);
  return {
    shown: cards.filter(c => !c.hidden).map(c => c.attrs['data-slug']),
    countText: els['tr-filter-count'].textContent,
    charVal: els['tr-filter-character'].value,
    emptyHidden: els['tr-filter-empty'].hidden,
    els,
    cards,
    getLastUrl: () => lastUrl
  };
}

const c1 = runCase('?character=fox');
if (JSON.stringify(c1.shown) !== '["fox"]') throw new Error('Expected fox only: ' + JSON.stringify(c1));
const c2 = runCase('?character=cl4nk&tier=S');
if (JSON.stringify(c2.shown) !== '["cl4nk"]') throw new Error('Expected cl4nk only: ' + JSON.stringify(c2));
const c3 = runCase('?character=%22&tier=%27');
if (c3.shown.length !== 3 || c3.charVal !== 'all') throw new Error('Malicious quote param failed: ' + JSON.stringify(c3));
const c4 = runCase('?q=tilki');
if (JSON.stringify(c4.shown) !== '["fox"]') throw new Error('Turkish alias search failed: ' + JSON.stringify(c4));
const c5 = runCase('?q=nonexistent999');
if (c5.shown.length !== 0 || c5.emptyHidden !== false) throw new Error('Zero-match empty state failed: ' + JSON.stringify(c5));
// Long >60 char input must match round-tripped URL filter identically
const c6 = runCase('');
c6.els['tr-filter-search'].value = ' '.repeat(0) + 'cl4nk' + ' '.repeat(55) + 'extra_tail_over_60_chars';
c6.els['tr-filter-search'].listeners.input();
const liveShown = c6.cards.filter(c => !c.hidden).map(c => c.attrs['data-slug']);
const qsPart = c6.getLastUrl().includes('?') ? '?' + c6.getLastUrl().split('?')[1] : '';
const c6Reload = runCase(qsPart);
if (JSON.stringify(liveShown) !== JSON.stringify(c6Reload.shown)) {
  throw new Error('Long search round-trip mismatch: ' + JSON.stringify(liveShown) + ' vs ' + JSON.stringify(c6Reload.shown));
}
console.log('NODE_TR_FILTER_OK');
"""
        proc = subprocess.run(
            ["node", "-e", node_script, str(ROOT / "assets/tr/tr-builds-filter.js")],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("NODE_TR_FILTER_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
