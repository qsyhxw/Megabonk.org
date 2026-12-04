"""tier-lists hub 分类卡：emoji → 站内真实游戏图标（data/hub-icons.json tierlists_categories）。幂等，缺映射报错。
用法：python scripts/apply_tierlists_icons.py [--page PATH]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
page = Path(sys.argv[sys.argv.index('--page') + 1]) if '--page' in sys.argv else ROOT / 'tier-lists/index.html'
M = json.loads((ROOT / 'data/hub-icons.json').read_text(encoding='utf-8'))['tierlists_categories']
s = page.read_text(encoding='utf-8')
seen = set()
def card(m):
    cid = m.group(2)
    if cid not in M: raise SystemExit(f'缺少映射: {cid}')
    seen.add(cid)
    return m.group(1) + f'<img class="gi" data-hub-icon src="{M[cid]}" width="48" height="48" alt="" decoding="async">'
s = re.sub(r'(<a id="([^"]+)" class="category-card"[^>]*>\s*)<div class="category-icon" aria-hidden="true">[^<]*</div>', card, s)
if seen != set(M): raise SystemExit(f'卡片 {sorted(seen)} 与映射 {sorted(M)} 不一致')
page.write_text(s, encoding='utf-8', newline='')
print('tier icons:', len(seen))
