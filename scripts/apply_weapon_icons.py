import glob, json, re, sys

ROOT = "D:/Codex/Megabonk.org"
APPLY = "--apply" in sys.argv
cfg = json.load(open(ROOT + "/data/weapon-detail-icons.json", encoding="utf-8"))
MAP = cfg["map"]
KEEP = set(cfg["keep"])

# 装饰 emoji 候选（含变体选择符）；符号类由 KEEP 保护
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
            # 长尾装饰 emoji：删除字符及紧随的一个空格
            i = m.end()
            if t[i:i+1] == " ":
                i += 1
            continue
        i = m.end()
    out.append(t[i:])
    return "".join(out)

def transform(html):
    if "<body" not in html:
        raise ValueError("no body")
    head, body = html.split("<body", 1)
    body = "<body" + body
    parts = SPLIT.split(body)
    for k, part in enumerate(parts):
        if part and not part.startswith("<"):
            parts[k] = process_text(part)
    body = "".join(parts)
    # 页面外壳：加样式与类（幂等）
    if "/assets/detail-weapon.css" not in head:
        head = head.replace("</head>", '<link rel="stylesheet" href="/assets/detail-weapon.css"></head>', 1)
    if "mb-dweapon" not in body.split(">", 1)[0]:
        body = body.replace('<body class="mb-db">', '<body class="mb-db mb-dweapon">', 1)
    return head + body

changed, errs = [], []
for f in sorted(glob.glob(ROOT + "/database/weapons/*.html")):
    if f.endswith("index.html"):
        continue
    s = open(f, encoding="utf-8", newline="").read()
    try:
        n = transform(s)
    except Exception as e:
        errs.append((f, str(e))); continue
    if n != s:
        changed.append(f.replace("\\", "/").split("/database/")[1])
        if APPLY:
            open(f, "w", encoding="utf-8", newline="").write(n)
print("mode", "APPLY" if APPLY else "DRY", "changed", len(changed))
print("errors", errs)
