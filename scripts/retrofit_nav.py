"""把手写页面的旧顶栏替换为统一导航（批次 8）。只动顶栏块与 <head> 里的一条 link，其余字节不变。

用法：
  python scripts/retrofit_nav.py --list FILES.txt [--dry] [--add-if-missing]
FILES.txt：每行一个相对站点根的 html 路径。

安全保证（逐页）：
1. 只在 </head> 之后查找第一个 <header>…</header> 或 <nav>…</nav> 顶栏块；找不到则跳过（除非 --add-if-missing）。
2. 顶栏块必须包含站点 logo 链接（指向 / ），否则判为非顶栏（如面包屑）并跳过。
3. 写入前自检：把新顶栏块和 nav.css 链接移除、旧块放回，结果必须与原文件字节一致，否则不写入。
4. 已迁移页面（含 class="mb-hdr"）直接跳过，可重复运行。
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mb_nav import CSS_LINK, render_header  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BLOCK = re.compile(rb'<(header|nav)\b[^>]*>.*?</\1>', re.S | re.I)
# 站点 logo：指向站根的链接（绝对写法，或 ../ ./ 相对写法），或任意带 class="logo" 的元素（有的页面 logo 不是链接）。
LOGO = re.compile(
    rb'<a\b[^>]*href="(?:(?:https?://megabonk\.org)?/?|(?:\.{1,2}/)+)"[^>]*>|class="logo"',
    re.I,
)
CSS_B = CSS_LINK.encode()


# 站点顶栏里不会出现的"内容性元素"。块里只要有任何一个，就说明这是页内标题区（hero）而不是顶栏，
# 绝不能整块替换，否则会丢 H1/副标题/徽章等页面内容（批次 8b 曾因此误伤 5 个武器页）。
# 注意：<button>（移动端菜单开关）是顶栏的常见组成部分，不算内容性元素。
CONTENT = re.compile(rb'<(?:h[1-6]|p|section|article|table|img|figure|form|ul|ol)\b', re.I)


def is_pure_topbar(blk):
    """替换前的内容保护：块内含内容性元素则不是纯顶栏。
    例外：顶栏常见的 <ul> 导航列表、<img> 站点 logo 图不算内容；用文本量兜底（顶栏的可见文字很短）。"""
    probe = re.sub(rb'<ul\b[^>]*class="[^"]*nav[^"]*"[^>]*>.*?</ul>', b'', blk, flags=re.S | re.I)
    probe = re.sub(rb'<ul\b[^>]*>(?:\s*<li>\s*<a\b[^>]*>[^<]*</a>\s*</li>\s*)+</ul>', b'', probe, flags=re.S | re.I)
    probe = re.sub(rb'<img\b[^>]*class="[^"]*logo[^"]*"[^>]*>', b'', probe, flags=re.I)
    if CONTENT.search(probe):
        return False
    visible = len(re.sub(rb'\s+', b' ', re.sub(rb'<[^>]+>', b'', blk)).strip())
    return visible <= 260


def find_topbar(body):
    """返回 (start, end) 或 None。取 </head> 后的第一个含 logo 链接、且确属纯顶栏的 header/nav 块。
    若遇到含内容元素的候选块，返回 'CONTENT'，由调用方改走“新增”而不是“替换”。"""
    bm = re.search(rb'<body[^>]*>', body)
    start_at = bm.end() if bm else 0
    for m in BLOCK.finditer(body):
        blk = m.group(0)
        if m.group(1).lower() == b'nav' and b'breadcrumb' in blk[:200].lower():
            continue
        # 面包屑常被包在 <div class="breadcrumb"><div class="container"><nav>…：看块之前紧邻的上下文
        before = body[max(start_at, m.start() - 240):m.start()].lower()
        if b'breadcrumb' in before or b'crumb' in before:
            continue
        if m.start() - start_at > 2500:   # 顶栏应紧跟 <body>；更靠后的是页面中部区块，不碰
            break
        # 真正的站点顶栏必须有 logo 标记；仅有一个指向站根的链接（如面包屑里的 Home）不算
        has_logo_mark = re.search(rb'class="[^"]*\blogo\b[^"]*"', blk, re.I) is not None
        root_links = len(re.findall(rb'<a\b[^>]*href="(?:(?:https?://megabonk\.org)?/?|(?:\.{1,2}/)+)"', blk, re.I))
        site_links = len(re.findall(rb'<a\b', blk))
        if has_logo_mark or (root_links >= 1 and site_links >= 4):
            return (m.start(), m.end()) if is_pure_topbar(blk) else 'CONTENT'
    return None


def path_of(rel):
    p = '/' + rel.replace('\\', '/')
    p = re.sub(r'/index\.html$', '/', p)
    return re.sub(r'\.html$', '', p)


def retrofit(rel, add_if_missing=False):
    f = ROOT / rel
    raw = f.read_bytes()
    if b'class="mb-hdr"' in raw:
        return 'skip-done', None
    if b'http-equiv="refresh"' in raw:
        return 'skip-redirect', None
    h = raw.find(b'</head>')
    if h < 0:
        return 'skip-nohead', None
    head, body = raw[:h], raw[h:]
    new_hdr = render_header(path_of(rel)).encode()
    hit = find_topbar(body)
    if hit == 'CONTENT':
        # 候选块是页内标题区：保留它，只在 <body> 后新增导航（需 --add-if-missing，否则跳过并报出）
        if not add_if_missing:
            return 'skip-content-block', None
        hit = None
    if hit:
        s, e = hit
        old_blk = body[s:e]
        new_body = body[:s] + new_hdr + body[e:]
    elif add_if_missing:
        m = re.search(rb'<body[^>]*>', body)
        if not m:
            return 'skip-nobody', None
        old_blk = b''
        new_body = body[:m.end()] + new_hdr + body[m.end():]
        s = m.end()
    else:
        return 'skip-notopbar', None
    new_head = head + CSS_B
    out = new_head + new_body
    # 自检：还原后必须与原文件一致
    back_body = out[len(new_head):]
    back_body = back_body[:s] + old_blk + back_body[s + len(new_hdr):]
    if new_head[:-len(CSS_B)] + back_body != raw:
        return 'FAIL-selfcheck', None
    return 'ok', out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', required=True)
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--add-if-missing', action='store_true')
    a = ap.parse_args()
    files = [l.strip() for l in Path(a.list).read_text(encoding='utf-8').splitlines() if l.strip()]
    tally = {}
    bad = []
    for rel in files:
        status, out = retrofit(rel, a.add_if_missing)
        tally[status] = tally.get(status, 0) + 1
        if status != 'ok':
            if status not in ('skip-done',):
                bad.append((rel, status))
            continue
        if not a.dry:
            (ROOT / rel).write_bytes(out)
    print(tally)
    for r in bad:
        print('  ', r)
    return 1 if any(s.startswith('FAIL') for _, s in bad) else 0


if __name__ == '__main__':
    raise SystemExit(main())
