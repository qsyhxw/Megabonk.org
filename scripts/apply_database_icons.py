"""database hub 分类卡图标：按 data/hub-icons.json 的 database_categories 统一写成站内真实游戏图标（替换原图或补齐缺失）。幂等，缺映射报错。
用法：python scripts/apply_database_icons.py [--page PATH]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
page = Path(sys.argv[sys.argv.index('--page') + 1]) if '--page' in sys.argv else ROOT / 'database/index.html'
M = json.loads((ROOT / 'data/hub-icons.json').read_text(encoding='utf-8'))['database_categories']
s = page.read_text(encoding='utf-8')
seen = set()
def card(m):
    href, body = m.group(2), m.group(3)
    if href not in M:
        raise SystemExit(f'缺少映射: {href}')
    seen.add(href)
    img = f'<img src="{M[href]}" alt="" width="32" height="32" class="category-icon" data-hub-icon decoding="async">'
    body = re.sub(r'\s*<img[^>]*class="category-icon"[^>]*>', '', body, count=1)
    return m.group(1) + '\n                ' + img + body
s = re.sub(r'(<div class="category-card[^"]*" onclick="location\.href=\'([^\']+)\'">)(.*?)(?=<h3 class="category-title")', card, s, flags=re.S)
if seen != set(M):
    raise SystemExit(f'卡片 {sorted(seen)} 与映射 {sorted(M)} 不一致')
page.write_text(s, encoding='utf-8', newline='')
print('category icons:', len(seen))
