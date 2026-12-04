"""leaderboard hub 卡片图标：emoji → 站内真实游戏图标（data/hub-icons.json leaderboard_cards）。幂等，缺映射报错。
用法：python scripts/apply_leaderboard_icons.py [--page PATH]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
page = Path(sys.argv[sys.argv.index('--page') + 1]) if '--page' in sys.argv else ROOT / 'leaderboard/index.html'
M = json.loads((ROOT / 'data/hub-icons.json').read_text(encoding='utf-8'))['leaderboard_cards']
s = page.read_text(encoding='utf-8')
seen = set()
def card(m):
    href = m.group(2).replace('/index', '')
    key = href if href in M else href.rstrip('/') + '/' if href.rstrip('/') + '/' in M else href
    if key not in M: raise SystemExit(f'缺少映射: {href}')
    seen.add(key)
    return m.group(1) + f'<img class="gi" data-hub-icon src="{M[key]}" width="48" height="48" alt="" decoding="async">'
s = re.sub(r'(<a href="([^"]+)" class="hub-card">\s*)<div class="hub-icon">[^<]*</div>', card, s)
if seen != set(M): raise SystemExit(f'卡片 {sorted(seen)} 与映射 {sorted(M)} 不一致')
page.write_text(s, encoding='utf-8', newline='')
print('leaderboard icons:', len(seen))
