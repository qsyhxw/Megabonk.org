"""把 data/hub-icons.json 里的真实游戏图标写进 builds hub（guides/builds/index.html）。幂等：已写入的不重复。

- 快速入口链接、标签页按钮、玩法卡/路线卡各插入一个 <img class="gi" data-hub-icon alt="">（装饰性，alt 为空）。
- H1/H2/按钮文字里的 emoji（H1 的文字不变，仅 emoji 被包起来，用户确认可改；tests.test_build_hub 已同步） 用 <span class="emo" aria-hidden="true"> 包起来（文字仍在，样式里隐藏）。
- 映射缺失时报错，防止入口悄悄没有图标。
用法：python scripts/apply_hub_icons.py [--check]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'guides' / 'builds' / 'index.html'
DATA = json.loads((ROOT / 'data' / 'hub-icons.json').read_text(encoding='utf-8'))
EMOJI = '(?:\U0001F3C6|\U0001F3AD|⚔️?|\U0001F4C8)'


def img(path, size):
    return f'<img class="gi" data-hub-icon src="{path}" width="{size}" height="{size}" alt="" decoding="async">'


def main():
    check = '--check' in sys.argv
    s = PAGE.read_text(encoding='utf-8')
    missing = []

    def quick(m):
        href = m.group(2)
        if 'data-hub-icon' in m.group(0):
            return m.group(0)
        p = DATA['quick_start'].get(href)
        if not p:
            missing.append(('quick_start', href))
            return m.group(0)
        return m.group(1) + img(p, 32) + m.group(3)
    s = re.sub(r'(<a href="([^"]+)">)((?:Find a character|Check ranked|Browse by playstyle|Start with the beginner)[^<]*</a>)', quick, s)

    def tab(m):
        key = m.group(2)
        if 'data-hub-icon' in m.group(0):
            return m.group(0)
        p = DATA['tabs'].get(key)
        if not p:
            missing.append(('tabs', key))
            return m.group(0)
        return m.group(1) + img(p, 32) + m.group(3)
    s = re.sub(r'(<button class="tab-button[^"]*" data-tab="([^"]+)">\s*<span>)(.*?</span>)', tab, s, flags=re.S)

    def card(m):
        href = m.group(3)
        if 'data-hub-icon' in m.group(0):
            return m.group(0)
        p = DATA['cards'].get(href)
        if not p:
            missing.append(('cards', href))
            return m.group(0)
        return m.group(1) + img(p, 32) + m.group(4)
    s = re.sub(r'(<a class="(playstyle-card|hub-route-card)" href="([^"]+)">\s*)(<span class="route-kicker">)', card, s)

    s = re.sub(r'(<(?:h1|h2|span)[^>]*>\s*(?:<img[^>]*data-hub-icon[^>]*>\s*)?)(' + EMOJI + r')(\s)', r'\1<span class="emo" aria-hidden="true">\2</span>\3', s)
    s = s.replace('<span class="emo" aria-hidden="true"><span class="emo" aria-hidden="true">', '<span class="emo" aria-hidden="true">')
    if missing:
        raise SystemExit(f'hub-icons.json 缺少映射：{missing}')
    n = s.count('data-hub-icon')
    expected = len(DATA['quick_start']) + len(DATA['tabs']) + len(DATA['cards'])
    if n != expected:
        raise SystemExit(f'图标数量 {n} != 映射条目 {expected}，请检查页面结构是否变化')
    if check:
        print('ok', n, 'icons')
        return
    PAGE.write_text(s, encoding='utf-8', newline='')
    print(f'hub icons applied: {n}')


if __name__ == '__main__':
    main()
