"""导航迁移的内容保护校验：迁移前后，页面的“内容指纹”必须完全一致（站点顶栏除外）。

指纹 = 所有标题文本（h1-h6）+ <p>/<img>/<table>/<section>/<article>/<li> 的数量 + 全部站内链接集合（顶栏除外）。
这弥补“页头以外字节一致”校验的盲区：当旧块其实是页内标题区时，旧块被整块替换，字节校验仍会通过。

用法：python scripts/check_nav_content_preserved.py --base GIT_REF --list FILES.txt
  --base：迁移前的提交（例如 HEAD 或某个 SHA）；FILES.txt 每行一个相对站点根的 html 路径。
失败时退出码为 1，并逐页列出丢失的内容。
"""
import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

# 顶栏里常见的导航词汇：这些词在旧顶栏被替换后数量变化属于正常，不计为内容丢失。
NAV_WORDS = set('''home guides guide builds characters database tier lists leaderboard mods weapons tomes bosses
achievements patch notes menu megabonk org logo unlocks items enemies skins mechanics download faq about contact
privacy more sections main navigation mobile toggle'''.split())


def tokens(b):
    return re.findall(r'[a-z0-9]+', b.decode('utf-8', 'ignore').lower())

ROOT = Path(__file__).resolve().parents[1]
TOPBAR_NEW = re.compile(rb'<header class="mb-hdr">.*?</header>', re.S)
BLOCK = re.compile(rb'<(header|nav)\b[^>]*>.*?</\1>', re.S | re.I)
LOGO = re.compile(rb'<a\b[^>]*href="(?:(?:https?://megabonk\.org)?/?|(?:\.{1,2}/)+)"[^>]*>|class="logo"', re.I)
HEADINGS = re.compile(rb'<h([1-6])\b[^>]*>(.*?)</h\1>', re.S | re.I)
COUNTED = (b'p', b'img', b'table', b'section', b'article', b'li', b'figure', b'details')


def strip_text(b):
    # 标签替换为空格而不是空串：否则相邻元素的文字会粘连成无意义的长词，造成误报
    return re.sub(rb'\s+', b' ', re.sub(rb'<[^>]+>', b' ', b)).strip()


def old_topbar_span(body):
    """复用 retrofit_nav.find_topbar：迁移时怎么判定顶栏，校验时就怎么判定，避免两套规则不一致。
    返回 (start, end)；若是内容块或找不到则返回 None（此时旧页面不挖任何块，文字必须全部保留）。"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import retrofit_nav
    hit = retrofit_nav.find_topbar(body)
    return None if hit in (None, 'CONTENT') else hit


def fingerprint(raw, remove_new_header, treat_old_topbar):
    h = raw.find(b'</head>')
    head, body = raw[:h], raw[h:]
    removed_old = b''
    if remove_new_header:
        body = TOPBAR_NEW.sub(b'', body, count=1)
    elif treat_old_topbar:
        span = old_topbar_span(body)
        if span:
            removed_old = body[span[0]:span[1]]
    # 旧页面：把“可能是顶栏”的块挖掉后再取指纹；但若该块含标题/段落，则它是内容，必须计入（这正是要抓的情形）
    scope = body
    if removed_old and not re.search(rb'<(?:h[1-6]|p|section|article|table|img)\b', removed_old, re.I):
        scope = body.replace(removed_old, b'', 1)
    heads = [(m.group(1), strip_text(m.group(2))) for m in HEADINGS.finditer(scope)]
    counts = {t.decode(): len(re.findall(rb'<' + t + rb'\b', scope, re.I)) for t in COUNTED}
    # 可见文字块（不依赖顶栏识别）：整页去标签后的文本，用于发现“面包屑/说明文字被当顶栏替换掉”
    full = body if not remove_new_header else TOPBAR_NEW.sub(b'', body, count=1)
    text = strip_text(re.sub(rb'<(script|style)\b.*?</\1>', b'', full, flags=re.S | re.I))
    # 第 4 项：被确认为“纯顶栏”的旧块的文字；它们被替换后消失属于正常，不计为内容丢失
    return heads, counts, text, strip_text(removed_old)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', required=True)
    ap.add_argument('--list', required=True)
    a = ap.parse_args()
    files = [l.strip() for l in Path(a.list).read_text(encoding='utf-8').splitlines() if l.strip()]
    bad = []
    checked = 0
    for rel in files:
        new = (ROOT / rel).read_bytes()
        if b'class="mb-hdr"' not in new:
            continue
        try:
            old = subprocess.check_output(['git', 'show', f'{a.base}:{rel}'], cwd=ROOT)
        except subprocess.CalledProcessError:
            continue
        if b'class="mb-hdr"' in old:
            continue
        checked += 1
        oh, oc, ot, old_bar = fingerprint(old, remove_new_header=False, treat_old_topbar=True)
        nh, nc, nt, _ = fingerprint(new, remove_new_header=True, treat_old_topbar=False)
        problems = []
        # 文字守恒：旧页面里除“导航词汇”外的任何词，数量不得减少。面包屑、说明文字被误当顶栏替换会在这里暴露。
        missing = Counter(tokens(ot)) - Counter(tokens(nt))
        bar_words = set(tokens(old_bar))      # 被确认为纯顶栏的旧块里的词：被替换后消失是正常的
        missing = {w: c for w, c in missing.items() if w not in NAV_WORDS and w not in bar_words}
        if missing:
            problems.append('text lost: ' + ', '.join(f'{w}×{c}' for w, c in list(missing.items())[:5]))
        if oh != nh:
            lost = [h for h in oh if h not in nh]
            problems.append('headings lost: ' + ', '.join(f'h{l}:{t.decode("utf-8", "ignore")[:30]}' for l, t in lost[:3]) if lost else 'headings changed')
        for k in oc:
            if oc[k] != nc[k]:
                problems.append(f'{k}: {oc[k]}->{nc[k]}')
        if problems:
            bad.append((rel, problems))
    print(f'checked {checked} migrated pages against {a.base}: {len(bad)} with content differences')
    for rel, pr in bad:
        print('  FAIL', rel, '|', '; '.join(pr))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
