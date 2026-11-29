"""把 data/hub-icons.json 的 characters_* 映射写进 characters hub：统计格 emoji → 真实图标，搜索框放大镜 → 真实图标。幂等，缺映射报错。
用法：python scripts/apply_characters_icons.py [--page PATH]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
page = Path(sys.argv[sys.argv.index('--page') + 1]) if '--page' in sys.argv else ROOT / 'guides/characters/index.html'
D = json.loads((ROOT / 'data/hub-icons.json').read_text(encoding='utf-8'))
s = page.read_text(encoding='utf-8')
img = lambda p: f'<img class="gi" data-hub-icon src="{p}" width="32" height="32" alt="" decoding="async">'
def stat(m):
    label = m.group(3)
    if label not in D['characters_stats']:
        raise SystemExit(f'缺少映射: {label}')
    return m.group(1) + img(D['characters_stats'][label]) + m.group(2) + label + m.group(4)
s = re.sub(r'(<span class="tier-stat-number">)(?:[^<\w]{1,4})(</span>\s*<span class="tier-stat-label">)([^<]+)(</span>)', stat, s)
s = re.sub(r'(<span class="search-icon">)[^<]{1,4}(</span>)', lambda m: m.group(1) + img(D['characters_search']) + m.group(2), s)
s = re.sub(r'(<h1>)(\U0001F3AE)( )', r'\1<span class="emo" aria-hidden="true">\2</span>\3', s)
page.write_text(s, encoding='utf-8', newline='')
print('icons:', s.count('data-hub-icon'))
