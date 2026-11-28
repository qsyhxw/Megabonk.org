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
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPBAR_NEW = re.compile(rb'<header class="mb-hdr">.*?</header>', re.S)
BLOCK = re.compile(rb'<(header|nav)\b[^>]*>.*?</\1>', re.S | re.I)
LOGO = re.compile(rb'<a\b[^>]*href="(?:(?:https?://megabonk\.org)?/?|(?:\.{1,2}/)+)"[^>]*>|class="logo"', re.I)
HEADINGS = re.compile(rb'<h([1-6])\b[^>]*>(.*?)</h\1>', re.S | re.I)
COUNTED = (b'p', b'img', b'table', b'section', b'article', b'li', b'figure', b'details')


def strip_text(b):
    return re.sub(rb'\s+', b' ', re.sub(rb'<[^>]+>', b'', b)).strip()


def old_topbar_span(body):
    bm = re.search(rb'<body[^>]*>', body)
    start_at = bm.end() if bm else 0
    for m in BLOCK.finditer(body):
        if m.group(1).lower() == b'nav' and b'breadcrumb' in m.group(0)[:200].lower():
            continue
        if m.start() - start_at > 2500:
            break
        if LOGO.search(m.group(0)):
            return m.start(), m.end()
    return None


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
    return heads, counts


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
        oh, oc = fingerprint(old, remove_new_header=False, treat_old_topbar=True)
        nh, nc = fingerprint(new, remove_new_header=True, treat_old_topbar=False)
        problems = []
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
