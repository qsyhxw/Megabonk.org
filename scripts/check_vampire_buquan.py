"""Zero-dependency validator for Vampire Survivors dynamic pages & single-entity guides (SOP v3.142)."""
import copy
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import vampire_buquan_20261228 as mod28
import vampire_buquan_20261222 as mod22
import vampire_progression as mod_prog
import vampire_entities_20261230 as mod30
import vampire_entities_20270101 as mod01


def _table(head, rows):
    return (
        '<table><thead><tr>'
        + ''.join(f'<th>{h}</th>' for h in head)
        + '</tr></thead><tbody>'
        + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
        + '</tbody></table>'
    )


def _ext(url, label):
    return f'<a href="{url}">{label}</a>'


def _extract(html, pattern, label):
    m = re.search(pattern, html, re.S)
    if not m:
        raise RuntimeError(f'Missing section {label}')
    return m.group(1)


def verify_rendered(data):
    pages = dict(mod28.pages(None, _ext, _table))
    # 1. Codes page count assertions by block (unique codes vs total reward rows)
    c_html = pages['/vampire-survivors/codes/']
    c_total = len(data['spells'])
    c_unique = len({s['spell'].lower() for s in data['spells']})
    meta_c = _extract(c_html, r'<meta name="description" content="([^"]+)"', 'codes meta')
    ans_c = _extract(c_html, r'<div class="answer">(.*?)</div>', 'codes answer')
    cnt_c = _extract(c_html, r'data-count[^>]*>(.*?)</p>', 'codes count')
    if f'Copy {c_unique} unique Vampire Survivors spell codes ({c_total} unlock rows)' not in meta_c:
        raise RuntimeError(f'codes meta count mismatch: {meta_c}')
    if f'these {c_unique} unique Vampire Survivors spell codes ({c_total} listed unlock entries)' not in ans_c:
        raise RuntimeError(f'codes answer count mismatch: {ans_c}')
    if f'Showing {c_total} of {c_total} entries' not in cnt_c:
        raise RuntimeError(f'codes toolbar count mismatch: {cnt_c}')

    # 2. Arcanas page count assertions by block
    a_html = pages['/vampire-survivors/arcanas/']
    a_total = len(data['arcanas'])
    a_reg = sum(1 for a in data['arcanas'] if a['deck'] == 'Arcana')
    a_dark = sum(1 for a in data['arcanas'] if a['deck'] == 'Darkana')
    meta_a = _extract(a_html, r'<meta name="description" content="([^"]+)"', 'arcanas meta')
    ans_a = _extract(a_html, r'<div class="answer">(.*?)</div>', 'arcanas answer')
    cnt_a = _extract(a_html, r'data-count[^>]*>(.*?)</p>', 'arcanas count')
    if f'all {a_reg} Arcanas and {a_dark} Darkanas' not in meta_a:
        raise RuntimeError(f'arcanas meta mismatch: {meta_a}')
    if f'has {a_total} modifier cards' not in ans_a:
        raise RuntimeError(f'arcanas answer mismatch: {ans_a}')
    if f'Showing {a_total} of {a_total} entries' not in cnt_a:
        raise RuntimeError(f'arcanas toolbar mismatch: {cnt_a}')

    # 3. PowerUps page count & arithmetic consistency
    p_html = pages['/vampire-survivors/powerups/']
    p_total = len(data['powerups'])
    p_ranks = sum(p['max_level'] for p in data['powerups'])
    p_base = sum(p['base_total'] for p in data['powerups'])
    ans_p = _extract(p_html, r'<div class="answer">(.*?)</div>', 'powerups answer')
    faq_p = _extract(p_html, r'<section id="faq">(.*?)</section>', 'powerups faq')
    cnt_p = _extract(p_html, r'data-count[^>]*>(.*?)</p>', 'powerups count')
    if f'all {p_total} entries ({p_ranks} total ranks' not in ans_p:
        raise RuntimeError(f'powerups answer mismatch: {ans_p}')
    if f'{p_base:,} Gold in base prices' not in faq_p:
        raise RuntimeError('powerups faq base sum mismatch')
    if f'Showing {p_total} of {p_total} entries' not in cnt_p:
        raise RuntimeError(f'powerups toolbar mismatch: {cnt_p}')

    # 4. Relics page count assertions
    r_html = pages['/vampire-survivors/relics/']
    r_total = len(data['relics'])
    meta_r = _extract(r_html, r'<meta name="description" content="([^"]+)"', 'relics meta')
    cnt_r = _extract(r_html, r'data-count[^>]*>(.*?)</p>', 'relics count')
    if f'all {r_total} Vampire Survivors relics' not in meta_r:
        raise RuntimeError(f'relics meta mismatch: {meta_r}')
    if f'Showing {r_total} of {r_total} entries' not in cnt_r:
        raise RuntimeError(f'relics toolbar mismatch: {cnt_r}')

    # 5. Stages page count assertions
    s_html = pages['/vampire-survivors/stages/']
    s_total = len(data['stages'])
    meta_s = _extract(s_html, r'<meta name="description" content="([^"]+)"', 'stages meta')
    cnt_s = _extract(s_html, r'data-count[^>]*>(.*?)</p>', 'stages count')
    if f'all {s_total} primary Vampire Survivors stages' not in meta_s:
        raise RuntimeError(f'stages meta mismatch: {meta_s}')
    if f'Showing {s_total} of {s_total} entries' not in cnt_s:
        raise RuntimeError(f'stages toolbar mismatch: {cnt_s}')

    # 6. Biggus Discus achievement & zone count assertions
    _, bd_html = mod22.biggus_discus_page(_table, _ext)
    bd_ach = len(data['biggus_achievements'])
    bd_zones = len(data['biggus_zones'])
    ans_bd = _extract(bd_html, r'<div class="answer">(.*?)</div>', 'biggus answer')
    if f'all {bd_ach} EXTRA achievements' not in ans_bd or f'adds {bd_zones} stage zones' not in ans_bd:
        raise RuntimeError('biggus answer dynamic count mismatch')

    # 7. Evolutions page dynamic recipe count assertion (2026-12-30 upgrade)
    prog_pages = dict(mod_prog.pages(None, _ext, _table))
    ev_html = prog_pages['/vampire-survivors/evolutions/']
    ev_total = len(data['base_evolutions'])
    cnt_ev = _extract(ev_html, r'data-count[^>]*>(.*?)</p>', 'evolutions count')
    if f'Showing {ev_total} of {ev_total} entries' not in cnt_ev:
        raise RuntimeError(f'evolutions toolbar count mismatch: {cnt_ev}')

    # 8. Single-entity guides (Sammy, Queen Sigma, Yellow Sign & Crimson Shroud) smoke assertions
    ent_pages = dict(mod30.pages(None, _ext, _table) + mod01.pages(None, _ext, _table))
    for route, marker in [
        ('/vampire-survivors/sammy/', 'happybirthday'),
        ('/vampire-survivors/queen-sigma/', 'Sole Solution'),
        ('/vampire-survivors/yellow-sign/', 'iwanttoseeitagain'),
        ('/vampire-survivors/crimson-shroud/', 'Divine Bloodline'),
    ]:
        html = ent_pages[route]
        if marker not in html or 'class="vs-quick-bar"' not in html:
            raise RuntimeError(f'entity guide missing expected block: {route}')


def self_test():
    orig_load_28 = mod28.load_data
    orig_load_22 = mod22.load_buquan_data
    orig_load_prog = mod_prog.load_buquan_data
    try:
        base = orig_load_28()
        verify_rendered(base)
        mutated = copy.deepcopy(base)
        mutated['spells'].pop()
        mutated['arcanas'].pop()
        mutated['powerups'].pop()
        mutated['relics'].pop()
        mutated['stages'].pop()
        mutated['biggus_achievements'].pop()
        mutated['biggus_zones'].pop()
        mutated['base_evolutions'].pop()
        mod28.load_data = lambda: mutated
        mod22.load_buquan_data = lambda: mutated
        mod_prog.load_buquan_data = lambda: mutated
        verify_rendered(mutated)
    finally:
        mod28.load_data = orig_load_28
        mod22.load_buquan_data = orig_load_22
        mod_prog.load_buquan_data = orig_load_prog
    print('SELF_TEST_PASS: live + 1-item-removed mutation assertions verified across all 8 dynamic pages + 4 entity guides.')


def main():
    if '--self-test' in sys.argv:
        self_test()
    else:
        verify_rendered(mod28.load_data())
        print('PASS: Vampire Survivors data & rendered counts consistent.')


if __name__ == '__main__':
    main()
