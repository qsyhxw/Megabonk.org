import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLY = "--apply" in sys.argv
cfg = json.load(open(ROOT + "/data/achievement-detail-icons.json", encoding="utf-8"))
MAP = cfg["map"]
KEEP = set(cfg["keep"])

EMO = re.compile(r'(?:[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2B06\u2B07\u2190-\u21FF\u2300-\u23FF\u2B00-\u2BFF]\uFE0F?)')
SPLIT = re.compile(r'(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', re.S)

def icon_tag(src):
    return f'<img class="gi" src="{src}" width="20" height="20" alt="" decoding="async">'

def process_text(t):
    out, i = [], 0
    for m in EMO.finditer(t):
        out.append(t[i:m.start()])
        ch = m.group(0)
        base = ch.replace("\uFE0F", "")
        if ch in KEEP or base in KEEP:
            out.append(ch)
        elif ch in MAP:
            out.append(icon_tag(MAP[ch]))
        elif base in MAP:
            out.append(icon_tag(MAP[base]))
        else:
            i = m.end()
            if t[i:i+1] == " ":
                i += 1
            continue
        i = m.end()
    out.append(t[i:])
    return "".join(out)

TABLE = re.compile(r'(?<!<div class="table-wrap">)(<table\b.*?</table>)', re.S)

def transform(html):
    head, body = html.split("<body", 1)
    body = "<body" + body
    # 裸表格包一层 table-wrap，手机宽度下横向滚动而不撑破页面
    body = TABLE.sub(lambda m: '<div class="table-wrap">' + m.group(1) + '</div>', body)
    parts = SPLIT.split(body)
    for k, part in enumerate(parts):
        if part and not part.startswith("<"):
            parts[k] = process_text(part)
    body = "".join(parts)
    if "/assets/detail-achievement.css" not in head:
        head = head.replace("</head>", '<link rel="stylesheet" href="/assets/detail-achievement.css"></head>', 1)
    open_tag, rest = body.split(">", 1)
    if "mb-dach" not in open_tag:
        open_tag = re.sub(r'class="([^"]*)"', lambda m: f'class="{m.group(1)} mb-dach"', open_tag, count=1)
    return head + open_tag + ">" + rest

if __name__ == "__main__":
    changed, errs = [], []
    files = sorted(glob.glob(ROOT + "/guides/achievements/*.html") + glob.glob(ROOT + "/guides/achievements/*/index.html"))
    files = [f for f in files if os.path.basename(os.path.dirname(f)) != "achievements" or os.path.basename(f) != "index.html"]
    for f in files:
        s = open(f, encoding="utf-8", newline="").read()
        try:
            n = transform(s)
        except Exception as e:
            errs.append((f, str(e))); continue
        if n != s:
            changed.append(os.path.relpath(f, ROOT).replace("\\", "/"))
            if APPLY:
                open(f, "w", encoding="utf-8", newline="").write(n)
    print("mode", "APPLY" if APPLY else "DRY", "changed", len(changed))
    print("errors", errs)
