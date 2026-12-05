"""hub 页面的装饰 emoji → 站内真实游戏图标（data/hub-icons.json emoji_map）。无映射的装饰 emoji 直接删除。
保留 UI 字形（☰、✓）。先解包 .emo 包裹层，再替换；幂等。用法：python scripts/clean_hub_emoji.py PAGE [PAGE ...]"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / 'data/hub-icons.json').read_text(encoding='utf-8'))['emoji_map']
KEEP = {'☰', '✓'}
EMO = re.compile(r'(?:[\U0001F300-\U0001FAFF]|[\u2600-\u27BF])\ufe0f?')
def img(path):
    return f'<img class="gi ti" src="{path}" width="32" height="32" alt="" style="width:1.1em;height:1.1em;vertical-align:-.2em" decoding="async">'
for arg in sys.argv[1:]:
    p = Path(arg)
    s = p.read_text(encoding='utf-8')
    s = re.sub(r'<span class="emo" aria-hidden="true">([^<]*)</span>', r'\1', s)
    head, sep, body = s.partition('<body')
    def fix(text):
        def rep(m):
            e = m.group(0)
            if e.replace('\ufe0f', '') in KEEP: return e
            key = e if e in M else e.replace('\ufe0f', '')
            if key in M: return img(M[key])
            return ''
        return EMO.sub(rep, text)
    # 仅处理 body 内的可见文字与标签，跳过 script/style 内容
    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>)', body, flags=re.S | re.I)
    body = ''.join(x if x.lower().startswith(('<script', '<style')) else fix(x) for x in parts)
    p.write_text(head + sep + body, encoding='utf-8', newline='')
    print(p, 'done')
