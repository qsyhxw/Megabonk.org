"""全站统一顶部导航（批次 8，方案 B）：核心 6 项 + 次级入口行。

生成源（build_longtail_main.py、build_games_index.py）与迁移脚本共用同一份定义，避免再次出现多套导航。
链接一律使用站根绝对路径；当前页所在栏目用 aria-current="true" 标出。
"""
from html import escape

PRIMARY = [
    ('Guides', '/guides/'),
    ('Builds', '/guides/builds/'),
    ('Characters', '/guides/characters/'),
    ('Database', '/database/'),
    ('Tier Lists', '/tier-lists/'),
    ('Leaderboard', '/leaderboard/'),
]
# 次级入口：补回统一为 6 项后会失去顶栏内链的页面（weapons、tomes、bosses 等）
SECONDARY = [
    ('Weapons', '/database/weapons/'),
    ('Tomes', '/database/tomes/'),
    ('Bosses', '/guides/bosses/'),
    ('Achievements', '/guides/achievements/'),
    ('Mods', '/mods/'),
    ('Patch Notes', '/guides/patch-notes/'),
]
CSS_LINK = '<link rel="stylesheet" href="/assets/nav.css">'

# 次级入口所属栏目优先于核心入口匹配（/database/weapons/ 先匹配 Weapons，而不是 Database）
_ORDER = SECONDARY + sorted(PRIMARY, key=lambda p: -len(p[1]))


def _current(path):
    path = '/' + path.strip('/') + '/' if path.strip('/') else '/'
    for _, href in _ORDER:
        if path.startswith(href):
            return href
    return None


def _links(items, cur):
    return ''.join(
        f'<a href="{href}"' + (' aria-current="true"' if href == cur else '') + f'>{escape(label)}</a>'
        for label, href in items
    )


def render_header(path='/'):
    cur = _current(path)
    return (
        '<header class="mb-hdr"><div class="mb-hdr-main">'
        '<a class="mb-logo" href="/">Megabonk<span>.org</span></a>'
        f'<nav class="mb-nav" aria-label="Main navigation">{_links(PRIMARY, cur)}</nav></div>'
        f'<nav class="mb-sub" aria-label="More sections">{_links(SECONDARY, cur)}</nav></header>'
    )
