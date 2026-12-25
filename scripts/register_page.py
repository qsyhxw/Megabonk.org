#!/usr/bin/env python3
"""Sync a game section's structure from its page manifest (SOP v3.24, 02 §2.6).

Usage:
  python register_page.py PROJECT_DIR GAME                  apply: rewrite nav / breadcrumbs / related, sync registries
  python register_page.py PROJECT_DIR GAME --sync-dates     also advance stale content-dates.json & sitemap.xml lastmod in place
  python register_page.py PROJECT_DIR GAME --check [--sync-dates]  report differences only (exit 1 if any)
  python register_page.py --self-test                       run built-in unit tests (stdlib only)

Manifest: PROJECT_DIR/data/GAME-pages.json (see 模板/pages.example.json). Rows with "plain": true
(trust pages, other-language pages) get the nav only, no breadcrumbs or related list.
Applied to every page listed (idempotent; run as the LAST build step or after manual edits):
  - desktop + mobile nav    <nav class="desktop-nav"> / <nav class="mobile-links"> get the manifest nav (current page marked)
  - breadcrumbs             <nav class="crumbs" data-reg> before the article head + BreadcrumbList JSON-LD (inner pages)
  - related tasks           <section class="related-tasks" data-reg> before "Back to top" (inner pages)
  - footer (v3.25)          when the manifest has a "footer" block: the page's last <footer> becomes
                            <footer class="site-footer" data-reg> (brand, section columns from rows with
                            "footer": true, fixed "links" anchors per column, recently updated, official links,
                            info row) — all pages incl. plain
Registries synced (only entries for this game's pages are added; with --sync-dates existing dates also advance monotonically in place; nothing else is removed):
  sitemap.xml <url> (& <lastmod> with --sync-dates), data/content-dates.json,
  data/game-seo.json "pages", config/integrations.json includes.
Checks: footer link count (15–25) and footer links back to the main site other than the info row,
orphan pages (fewer than 2 inbound links from other pages of the section), pages in the folder
missing from the manifest, manifest rows without a file.
"""
import html
import json
import re
import sys
import tempfile
from pathlib import Path

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_iso_date(val):
    return isinstance(val, str) and bool(ISO_DATE_RE.match(val))


def load(root, game):
    m = json.loads((root / "data" / f"{game}-pages.json").read_text(encoding="utf-8"))
    m["by"] = {p["slug"]: p for p in m["pages"]}
    # rows without their own "updated" take the latest date the manifest's "updates" list gives them
    for u in m.get("updates", []):
        row = m["by"].get(u.get("slug"))
        if row is not None and u.get("date") and "updated" not in row:
            row["_updated"] = max(row.get("_updated", ""), u["date"])
    for row in m["pages"]:
        if "_updated" in row:
            row["updated"] = row.pop("_updated")
    # footer.version_from reads the current version from a synced data file, so it never goes stale
    f = m.get("footer", {})
    src = f.get("version_from")
    if src:
        v = json.loads((root / src["file"]).read_text(encoding="utf-8"))
        for k in src["path"]:
            v = v[k]
        f["version"] = src.get("format", "{}").format(v)
    return m


def url(m, slug):
    return m["base"] + (slug + "/" if slug else "")


def file_of(root, m, slug):
    return root / m["base"].strip("/") / (slug + "/" if slug else "") / "index.html"


def nav_items(m):
    """Return ordered (href, label, slug_or_None) tuples for the section top nav."""
    items = []
    for s in m["nav"]:
        p = m["by"][s]
        label = p.get("nav_label") or next((x["label"] for x in m["sections"] if x["id"] == p.get("section")), p["title"])
        items.append((url(m, s), label, s))
    # nav_extra rows may carry "slug" so a real page that is not in "nav" (e.g. a hub whose first entries are anchors) is still marked current
    for x in m.get("nav_extra", []):
        items.append((x["href"], x["label"], x.get("slug") or None))
    return items


def nav_html(m, slug):
    out = []
    for href, label, item_slug in nav_items(m):
        cur = ' aria-current="page"' if (item_slug is not None and item_slug == slug) else ""
        out.append(f'<a href="{href}"{cur}>{html.escape(label)}</a>')
    return "".join(out)


def nav_problems(m):
    """Detect duplicate visible top-nav labels (e.g. two nav pages sharing one section label)."""
    out = []
    seen = {}
    for href, label, _ in nav_items(m):
        key = label.strip().lower()
        if key in seen:
            out.append(f'duplicate top-nav label "{label}" shared by {seen[key]} and {href} (split section or set nav_label)')
        else:
            seen[key] = href
    return out


def crumbs_html(m, slug):
    p = m["by"][slug]
    items = [(m["name"], url(m, ""))]
    sec = p.get("section")
    owner = next((s for s in m["nav"] if m["by"][s].get("section") == sec), None)
    if sec and owner and owner != slug:
        label = next(x["label"] for x in m["sections"] if x["id"] == sec)
        items.append((label, url(m, owner)))
    items.append((p["title"], None))
    vis = '<nav class="crumbs" data-reg aria-label="Breadcrumb">' + " <span aria-hidden=\"true\">›</span> ".join(
        f'<a href="{u}">{html.escape(n)}</a>' if u else f'<span aria-current="page">{html.escape(n)}</span>' for n, u in items) + "</nav>"
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, **({"item": m["site"] + (u or url(m, slug))})} for i, (n, u) in enumerate(items)]}
    return vis, '<script type="application/ld+json" data-reg="crumbs">' + json.dumps(ld, ensure_ascii=False) + "</script>"


def related_html(m, slug):
    p = m["by"][slug]
    picks = []
    same = [q["slug"] for q in m["pages"] if q["slug"] not in ("", slug) and q.get("section") == p.get("section")]
    for s in same[:2] + p.get("related", []):
        if s in m["by"] and s not in picks and s != slug:
            picks.append(s)
    picks = picks[:4]
    links = "".join(f'<a href="{url(m, s)}">{html.escape(m["by"][s]["title"])} <span aria-hidden="true">→</span></a>' for s in picks)
    links += f'<a href="{url(m, "")}">{html.escape(m["name"])} guide home <span aria-hidden="true">→</span></a>'
    return f'<section class="related-tasks" data-reg aria-label="Related guides"><h2>Related guides</h2><div class="related-links">{links}</div></section>'


def footer_html(m):
    f = m["footer"]
    e = html.escape
    cols = []
    # columns: footer.columns groups several sections under one heading; default is one column per section
    groups = f.get("columns") or [{"label": x["label"], "sections": [x["id"]]} for x in m["sections"]]
    for g in groups:
        rows = [p for sid in g.get("sections", []) for p in m["pages"] if p.get("footer") and p.get("section") == sid][:6]
        # "links": fixed anchors on real pages of the section, for small hubs whose tasks live as sections of one page
        extra = "".join(f'<a href="{x["href"]}">{e(x["label"])}</a>' for x in g.get("links", []))
        if rows or extra:
            cols.append(f'<div class="footer-col"><h2>{e(g["label"])}</h2>' + "".join(f'<a href="{url(m, p["slug"])}">{e(p["title"])}</a>' for p in rows) + extra + "</div>")
    recent = sorted((p for p in m["pages"] if p["slug"] and (not p.get("plain") or p.get("recent")) and p.get("updated")), key=lambda p: p["updated"], reverse=True)[:3]
    if recent:
        ver = f'<p class="footer-version">{e(f["version"])}</p>' if f.get("version") else ""
        cols.append('<div class="footer-col"><h2>Recently updated</h2>' + "".join(f'<a href="{url(m, p["slug"])}">{e(p["title"])}</a>' for p in recent) + ver + "</div>")
    if f.get("official"):
        cols.append('<div class="footer-col"><h2>Official links</h2>' + "".join(f'<a href="{x["href"]}" rel="noopener">{e(x["label"])}</a>' for x in f["official"][:3]) + "</div>")
    brand = f'<div class="footer-brand"><a href="{url(m, "")}"><strong>{e(f.get("name", m["name"]))}</strong></a><p>{e(f.get("tagline", ""))}</p><p>{e(f.get("disclaimer", ""))}</p></div>'
    info = "".join(f'<a href="{x["href"]}">{e(x["label"])}</a>' for x in f.get("info", []))
    return (f'<footer class="site-footer" data-reg><div class="wrap footer-grid">{brand}{"".join(cols)}</div>'
            f'<nav class="footer-info" aria-label="Site information"><div class="wrap">{info}</div></nav></footer>')


def footer_problems(m):
    if "footer" not in m:
        return []
    out = []
    links = re.findall(r'href="([^"]+)"', footer_html(m))
    if not 15 <= len(links) <= 25:
        out.append(f"footer has {len(links)} links (aim for 15-25)")
    allowed = {x["href"] for x in m["footer"].get("info", [])} | {x["href"] for x in m["footer"].get("official", [])}
    for h in links:
        if h.startswith("/") and not h.startswith(m["base"]) and h not in allowed:
            out.append(f"footer links out of the section: {h}")
    return out


def apply_page(text, m, slug):
    nav = nav_html(m, slug)
    text = re.sub(r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)', lambda x: x[1] + nav + x[2], text, flags=re.S)
    text = re.sub(r'<nav class="crumbs" data-reg[^>]*>.*?</nav>', "", text, flags=re.S)
    want_ld = crumbs_html(m, slug)[1] if slug and not m["by"][slug].get("plain") else None
    if not (want_ld and want_ld in text):
        # an unchanged BreadcrumbList stays where it is, so later SEO editors that append to <head> stay idempotent
        text = re.sub(r'<script type="application/ld\+json" data-reg="crumbs">.*?</script>', "", text, flags=re.S)
    text = re.sub(r'<section class="related-tasks" data-reg[^>]*>.*?</section>', "", text, flags=re.S)
    if "footer" in m:
        foot = footer_html(m)
        ends = [x for x in re.finditer(r"<footer\b[^>]*>.*?</footer>", text, flags=re.S)]
        if ends:
            last = ends[-1]
            text = text[:last.start()] + foot + text[last.end():]
        else:
            text = text.replace("</body>", foot + "</body>", 1)
    if slug and not m["by"][slug].get("plain"):
        vis, ld = crumbs_html(m, slug)
        text = re.sub(r'(<header class="article-head"[^>]*>)', lambda x: vis + x[1], text, count=1)
        if ld not in text:
            # Place BreadcrumbList before any existing game-faq JSON-LD so subsequent
            # game_seo.edit() / check_game_seo.py stays byte-identical regardless of run order (v3.72).
            m_faq = re.search(r'\n?<script id="game-faq" type="application/ld\+json">', text)
            if m_faq:
                text = text[:m_faq.start()] + ld + text[m_faq.start():]
            else:
                text = text.replace("</head>", ld + "</head>", 1)
        rel = related_html(m, slug)
        if '<p><a href="#guide">Back to top' in text:
            text = text.replace('<p><a href="#guide">Back to top', rel + '<p><a href="#guide">Back to top', 1)
        else:
            # the page body can contain nested <article> cards (build tiles, play-rec
            # cards) before the actual closing tag of the outer prose article, so the
            # related block must go before the LAST </article>, not the first
            last = text.rfind("</article>")
            if last != -1:
                text = text[:last] + rel + text[last:]
    return text


def write_if_changed(path, text):
    """Leave unchanged files byte-identical (line endings included) so scoped CI gates see no edit."""
    with open(path, encoding="utf-8", newline="") as f:
        if f.read() == text:
            return
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def write_json_if_changed(path, data):
    # 保持原文件的换行符：Windows 上 write_text 会把 LF 写成 CRLF，整文件变成改动并让预跑误判为共享改动
    with open(path, encoding="utf-8", newline="") as f:
        raw = f.read()
    eol = "\r\n" if "\r\n" in raw else "\n"
    if json.loads(raw) != data:
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text.replace("\n", eol))


def sync_registries(root, m, check, sync_dates=False):
    diffs = []
    pages = [p for p in m["pages"] if file_of(root, m, p["slug"]).exists()]
    rels = [file_of(root, m, p["slug"]).relative_to(root).as_posix() for p in pages]
    # sitemap: add missing <url> entries; with sync_dates=True also advance existing <lastmod> in place only when manifest updated > current
    sp = root / "sitemap.xml"
    if sp.exists():
        t = open(sp, encoding="utf-8", newline="").read()
        for p in pages:
            loc = m["site"] + url(m, p["slug"])
            upd = p.get("updated", "")
            if f"<loc>{loc}</loc>" not in t:
                diffs.append(f"sitemap missing {loc}")
                if not check:
                    entry = f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{upd}</lastmod>\n    <changefreq>weekly</changefreq>\n  </url>\n"
                    nl = "\r\n" if "\r\n" in t else "\n"
                    t = t.replace("</urlset>", entry.replace("\n", nl) + "</urlset>", 1)
            elif sync_dates and _is_iso_date(upd):
                pat = re.compile(rf"(<loc>{re.escape(loc)}</loc>\s*<lastmod>)(\d{{4}}-\d{{2}}-\d{{2}})(</lastmod>)")
                match = pat.search(t)
                if match and upd > match.group(2):
                    cur = match.group(2)
                    diffs.append(f"sitemap lastmod stale {loc}: {cur} -> {upd}")
                    if not check:
                        t = t[:match.start(2)] + upd + t[match.end(2):]
        if not check:
            write_if_changed(sp, t)
    # content dates: add missing entries; with sync_dates=True also advance existing ISO dates in place only when manifest updated > current
    cp = root / "data" / "content-dates.json"
    if cp.exists():
        d = json.loads(cp.read_text(encoding="utf-8"))
        for p in pages:
            k = m["site"] + url(m, p["slug"])
            upd = p.get("updated")
            if k not in d and upd:
                diffs.append(f"content-dates missing {k}")
                d[k] = upd
            elif sync_dates and k in d and _is_iso_date(upd) and _is_iso_date(d.get(k)) and upd > d[k]:
                diffs.append(f"content-dates stale {k}: {d[k]} -> {upd}")
                d[k] = upd
        if not check:
            write_json_if_changed(cp, d)
    # SEO registry
    gp = root / "data" / "game-seo.json"
    if gp.exists():
        d = json.loads(gp.read_text(encoding="utf-8"))
        for r in rels:
            if r not in d.get("pages", {}):
                diffs.append(f"game-seo missing {r}")
                d.setdefault("pages", {})[r] = {"questions": [], "reviewed_candidates": [], "faq_review": "Registered by register_page.py; review visible FAQ.", "language_review": "No equivalent translated page."}
        if not check:
            write_json_if_changed(gp, d)
    # integrations
    ip = root / "config" / "integrations.json"
    if ip.exists() and m.get("integrations"):
        d = json.loads(ip.read_text(encoding="utf-8"))
        # trust pages ("plain") never get page integrations such as ads (00 §2)
        ordinary = [file_of(root, m, p["slug"]).relative_to(root).as_posix() for p in pages if not p.get("plain")]
        want = {i: list(ordinary) for i in m["integrations"].get("all", [])}
        vid = m["integrations"].get("video")
        if vid:
            want.setdefault(vid, []).extend(file_of(root, m, p["slug"]).relative_to(root).as_posix() for p in pages if p.get("video"))
        by_id = {i["id"]: i for i in d.get("integrations", []) if "id" in i}
        for req_id in want:
            rule = by_id.get(req_id)
            if rule is None:
                diffs.append(f"integration unknown in manifest: {req_id} not found in config/integrations.json")
            elif rule.get("enabled") is False:
                diffs.append(f"integration disabled in manifest: {req_id} has enabled=false in config/integrations.json")
        changed_integrations = False
        for i in d["integrations"]:
            if i.get("enabled") is False:
                continue
            for r in want.get(i["id"], []):
                if r not in i["include"]:
                    diffs.append(f"integration {i['id']} missing {r}")
                    i["include"].append(r)
                    changed_integrations = True
        if not check and changed_integrations:
            latest_upd = max((p.get("updated", "") for p in pages if _is_iso_date(p.get("updated", ""))), default="")
            if _is_iso_date(latest_upd):
                cur_review = str(d.get("review_date", ""))
                if not _is_iso_date(cur_review) or cur_review < latest_upd:
                    d["review_date"] = latest_upd
                cur_ref = str(d.get("change_reference", ""))
                if not _is_iso_date(cur_ref[:10]) or cur_ref[:10] < latest_upd:
                    sec_id = m.get("game") or m["base"].strip("/")
                    d["change_reference"] = f"{latest_upd} {sec_id} register_page integration sync"
            write_json_if_changed(ip, d)
    return diffs


def self_test():
    """Verify monotonic forward date sync, key/order & CRLF preservation, --check mode, and idempotency."""
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "data").mkdir()
        (root / "demo" / "guide-a").mkdir(parents=True)
        (root / "demo" / "guide-b").mkdir(parents=True)
        (root / "demo" / "guide-new").mkdir(parents=True)
        for p in ("demo/index.html", "demo/guide-a/index.html", "demo/guide-b/index.html", "demo/guide-new/index.html"):
            (root / p).write_text("<html><body></body></html>\n", encoding="utf-8")

        manifest = {
            "game": "demo",
            "name": "Demo",
            "base": "/demo/",
            "site": "https://example.com",
            "sections": [{"id": "g", "label": "Guides"}],
            "nav": ["guide-a"],
            "pages": [
                {"slug": "", "title": "Demo Home", "section": "", "updated": "2026-12-23"},
                {"slug": "guide-a", "title": "Guide A", "section": "g", "updated": "2026-12-23"},
                {"slug": "guide-b", "title": "Guide B", "section": "g", "updated": "2026-12-10"},
                {"slug": "guide-new", "title": "Guide New", "section": "g", "updated": "2026-12-23"},
            ],
        }
        (root / "data" / "demo-pages.json").write_text(json.dumps(manifest), encoding="utf-8")

        # Seed CRLF sitemap & content-dates:
        # - home & guide-a have stale older dates (should advance in place)
        # - guide-b has a newer date 2026-12-20 > manifest 2026-12-10 (must NOT roll back)
        # - other-game entry sits between them (order & EOL must stay intact)
        sm_seed = (
            '<?xml version="1.0" encoding="UTF-8"?>\r\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\r\n'
            '  <url>\r\n    <loc>https://example.com/demo/</loc>\r\n    <lastmod>2026-12-20</lastmod>\r\n    <changefreq>weekly</changefreq>\r\n  </url>\r\n'
            '  <url>\r\n    <loc>https://example.com/other/</loc>\r\n    <lastmod>2026-11-01</lastmod>\r\n    <changefreq>weekly</changefreq>\r\n  </url>\r\n'
            '  <url>\r\n    <loc>https://example.com/demo/guide-a/</loc>\r\n    <lastmod>2026-12-21</lastmod>\r\n    <changefreq>weekly</changefreq>\r\n  </url>\r\n'
            '  <url>\r\n    <loc>https://example.com/demo/guide-b/</loc>\r\n    <lastmod>2026-12-20</lastmod>\r\n    <changefreq>weekly</changefreq>\r\n  </url>\r\n'
            '</urlset>\r\n'
        )
        (root / "sitemap.xml").write_bytes(sm_seed.encode("utf-8"))
        cd_seed = (
            '{\r\n'
            '  "https://example.com/demo/": "2026-12-20",\r\n'
            '  "https://example.com/other/": "2026-11-01",\r\n'
            '  "https://example.com/demo/guide-a/": "2026-12-21",\r\n'
            '  "https://example.com/demo/guide-b/": "2026-12-20"\r\n'
            '}\r\n'
        )
        (root / "data" / "content-dates.json").write_bytes(cd_seed.encode("utf-8"))

        m = load(root, "demo")
        # 0. Default mode (sync_dates=False) only reports/adds missing URLs and leaves existing dates untouched
        diffs_default = sync_registries(root, m, check=True)
        if any("stale" in x for x in diffs_default):
            raise RuntimeError(f"Default mode must not touch existing dates, got: {diffs_default}")
        # 1. --check --sync-dates reports stale + missing without mutating files
        diffs_chk = sync_registries(root, m, check=True, sync_dates=True)
        if not any("sitemap lastmod stale https://example.com/demo/: 2026-12-20 -> 2026-12-23" in x for x in diffs_chk):
            raise RuntimeError(f"Expected stale sitemap diff for home, got: {diffs_chk}")
        if not any("content-dates stale https://example.com/demo/guide-a/: 2026-12-21 -> 2026-12-23" in x for x in diffs_chk):
            raise RuntimeError(f"Expected stale content-dates diff for guide-a, got: {diffs_chk}")
        if any("guide-b" in x for x in diffs_chk):
            raise RuntimeError(f"Unexpected rollback diff for guide-b: {diffs_chk}")
        if (root / "sitemap.xml").read_bytes() != sm_seed.encode("utf-8"):
            raise RuntimeError("--check mode must not modify sitemap.xml")
        if (root / "data" / "content-dates.json").read_bytes() != cd_seed.encode("utf-8"):
            raise RuntimeError("--check mode must not modify content-dates.json")

        # 2. Apply mode with sync_dates=True updates in place, preserves CRLF and order, does not roll back guide-b
        sync_registries(root, m, check=False, sync_dates=True)
        sm_after = (root / "sitemap.xml").read_bytes()
        cd_after = (root / "data" / "content-dates.json").read_bytes()
        if b"\r\n" not in sm_after or b"\r\r\n" in sm_after:
            raise RuntimeError("sitemap.xml CRLF preservation failed")
        if b"\r\n" not in cd_after or b"\r\r\n" in cd_after:
            raise RuntimeError("content-dates.json CRLF preservation failed")
        cd_obj = json.loads(cd_after.decode("utf-8"))
        want_keys = [
            "https://example.com/demo/",
            "https://example.com/other/",
            "https://example.com/demo/guide-a/",
            "https://example.com/demo/guide-b/",
            "https://example.com/demo/guide-new/",
        ]
        if list(cd_obj.keys()) != want_keys:
            raise RuntimeError(f"content-dates key order mutated: {list(cd_obj.keys())}")
        if cd_obj["https://example.com/demo/"] != "2026-12-23" or cd_obj["https://example.com/demo/guide-a/"] != "2026-12-23":
            raise RuntimeError(f"content-dates did not advance stale entries: {cd_obj}")
        if cd_obj["https://example.com/demo/guide-b/"] != "2026-12-20":
            raise RuntimeError(f"content-dates rolled back newer date: {cd_obj}")
        if cd_obj["https://example.com/demo/guide-new/"] != "2026-12-23":
            raise RuntimeError(f"content-dates missed new entry: {cd_obj}")
        sm_text = sm_after.decode("utf-8")
        if "<loc>https://example.com/demo/</loc>\r\n    <lastmod>2026-12-23</lastmod>" not in sm_text:
            raise RuntimeError("sitemap home lastmod not updated in place")
        if "<loc>https://example.com/demo/guide-b/</loc>\r\n    <lastmod>2026-12-20</lastmod>" not in sm_text:
            raise RuntimeError("sitemap guide-b lastmod unexpectedly changed")
        if sm_text.index("/demo/</loc>") > sm_text.index("/other/</loc>") or sm_text.index("/other/</loc>") > sm_text.index("/demo/guide-a/</loc>"):
            raise RuntimeError("sitemap entry order mutated")

        # 3. Idempotent second run produces zero diffs and identical bytes
        diffs_2 = sync_registries(root, m, check=True, sync_dates=True)
        if diffs_2:
            raise RuntimeError(f"Expected 0 diffs after apply, got: {diffs_2}")
        sync_registries(root, m, check=False, sync_dates=True)
        if (root / "sitemap.xml").read_bytes() != sm_after or (root / "data" / "content-dates.json").read_bytes() != cd_after:
            raise RuntimeError("Second apply run was not byte-identical")

        # 4. BreadcrumbList JSON-LD must precede existing game-faq JSON-LD for order-independent idempotency
        faq_script = '\n<script id="game-faq" type="application/ld+json">{"@type":"FAQPage"}</script>'
        base_inner = (
            '<!doctype html><html><head><title>A</title></head>'
            '<body><nav class="desktop-nav"></nav><main><header class="article-head"><h1>A</h1></header>'
            '<article class="prose"><p>Body</p></article></main></body></html>'
        )
        pre_faq = base_inner.replace("</head>", faq_script + "</head>", 1)
        out_a = apply_page(pre_faq, m, "guide-a")
        out_b_mid = apply_page(base_inner, m, "guide-a")
        out_b = out_b_mid.replace("</head>", faq_script + "</head>", 1)
        if out_a != out_b:
            raise RuntimeError("BreadcrumbList + game-faq order drift between run orders")
        if out_a.index('data-reg="crumbs"') >= out_a.index('id="game-faq"'):
            raise RuntimeError("BreadcrumbList JSON-LD must precede game-faq JSON-LD")
        sim_seo = re.sub(r'\n?<script id="game-faq" type="application/ld\+json">.*?</script>', "", out_a, flags=re.S)
        sim_seo = sim_seo.replace("</head>", faq_script + "</head>", 1)
        if sim_seo != out_a:
            raise RuntimeError("Simulated check_game_seo render drift after register_page apply_page")

        # 5. Manifest integration guard: reject disabled or unknown integration IDs, allow enabled IDs (v3.109)
        (root / "config").mkdir()
        ip = root / "config" / "integrations.json"
        integ_seed = {
            "integrations": [
                {"id": "adsense-1", "enabled": False, "include": []},
                {"id": "nitropay-stub", "enabled": True, "include": ["demo/index.html"]},
            ]
        }
        ip.write_text(json.dumps(integ_seed, indent=2) + "\n", encoding="utf-8")
        m_bad = dict(m, integrations={"all": ["adsense-1", "nonexistent-ad"]})
        bad_diffs = sync_registries(root, m_bad, check=False)
        if not any("integration disabled in manifest: adsense-1" in x for x in bad_diffs):
            raise RuntimeError(f"Expected disabled integration error, got: {bad_diffs}")
        if not any("integration unknown in manifest: nonexistent-ad" in x for x in bad_diffs):
            raise RuntimeError(f"Expected unknown integration error, got: {bad_diffs}")
        integ_after_bad = json.loads(ip.read_text(encoding="utf-8"))
        if integ_after_bad["integrations"][0]["include"]:
            raise RuntimeError("Disabled integration include list must not be mutated")
        m_ok = dict(m, integrations={"all": ["nitropay-stub"]})
        ok_diffs = sync_registries(root, m_ok, check=False)
        if any("disabled" in x or "unknown" in x for x in ok_diffs):
            raise RuntimeError(f"Unexpected error for enabled integration: {ok_diffs}")
        integ_after_ok = json.loads(ip.read_text(encoding="utf-8"))
        if "demo/guide-new/index.html" not in integ_after_ok["integrations"][1]["include"]:
            raise RuntimeError("Enabled integration was not populated with missing ordinary page")

        # 6. Guarded integration audit metadata sync (v3.110):
        #    - real include addition advances older review_date & change_reference (strict <)
        #    - same-day change_reference is preserved (never overwritten)
        #    - future review_date & change_reference never roll back
        #    - zero include additions leave review_date & change_reference untouched (byte-identical)

        # 6a. Older review_date / change_reference advance when a missing page is added
        ip.write_text(json.dumps({
            "review_date": "2026-10-01",
            "change_reference": "2026-10-01 old-section update",
            "integrations": [{"id": "nitropay-stub", "enabled": True, "include": ["demo/index.html"]}],
        }, indent=2) + "\n", encoding="utf-8")
        sync_registries(root, m_ok, check=False)
        obj_6a = json.loads(ip.read_text(encoding="utf-8"))
        if obj_6a.get("review_date") != "2026-12-23":
            raise RuntimeError(f"Expected review_date to advance to 2026-12-23, got: {obj_6a.get('review_date')}")
        if not str(obj_6a.get("change_reference", "")).startswith("2026-12-23 demo "):
            raise RuntimeError(f"Expected change_reference to advance for demo, got: {obj_6a.get('change_reference')}")

        # 6b. Same-day change_reference must be preserved (strict <, never overwrite same-day)
        same_day_ref = "2026-12-23 other-game manual note"
        ip.write_text(json.dumps({
            "review_date": "2026-12-23",
            "change_reference": same_day_ref,
            "integrations": [{"id": "nitropay-stub", "enabled": True, "include": ["demo/index.html"]}],
        }, indent=2) + "\n", encoding="utf-8")
        sync_registries(root, m_ok, check=False)
        obj_6b = json.loads(ip.read_text(encoding="utf-8"))
        if obj_6b.get("change_reference") != same_day_ref:
            raise RuntimeError(f"Same-day change_reference was overwritten: {obj_6b.get('change_reference')}")

        # 6c. Future review_date & change_reference must never roll back
        future_ref = "2026-12-30 future-section note"
        ip.write_text(json.dumps({
            "review_date": "2026-12-30",
            "change_reference": future_ref,
            "integrations": [{"id": "nitropay-stub", "enabled": True, "include": ["demo/index.html"]}],
        }, indent=2) + "\n", encoding="utf-8")
        sync_registries(root, m_ok, check=False)
        obj_6c = json.loads(ip.read_text(encoding="utf-8"))
        if obj_6c.get("review_date") != "2026-12-30" or obj_6c.get("change_reference") != future_ref:
            raise RuntimeError(f"Future audit metadata rolled back: {obj_6c}")

        # 6d. No include changes must leave older audit metadata byte-identical (prevents empty-change full CI fallback)
        all_ordinary = [
            "demo/index.html",
            "demo/guide-a/index.html",
            "demo/guide-b/index.html",
            "demo/guide-new/index.html",
        ]
        noop_seed = json.dumps({
            "review_date": "2026-10-01",
            "change_reference": "2026-10-01 old-section unchanged",
            "integrations": [{"id": "nitropay-stub", "enabled": True, "include": all_ordinary}],
        }, indent=2) + "\n"
        ip.write_text(noop_seed, encoding="utf-8")
        noop_diffs = sync_registries(root, m_ok, check=False)
        if noop_diffs:
            raise RuntimeError(f"Expected 0 diffs on already-synced integrations, got: {noop_diffs}")
        if ip.read_text(encoding="utf-8") != noop_seed:
            raise RuntimeError("No-op integration sync must not touch review_date or change_reference")
        # 7. Duplicate top-nav label detection & nav_label override (v3.111)
        m_dup = dict(m, nav=["guide-a", "guide-b"])
        dup_probs = nav_problems(m_dup)
        if not any('duplicate top-nav label "Guides"' in x for x in dup_probs):
            raise RuntimeError(f"Expected duplicate top-nav label error, got: {dup_probs}")
        m_fixed = dict(m, nav=["guide-a", "guide-b"], by={
            **m["by"],
            "guide-b": {**m["by"]["guide-b"], "nav_label": "Guide B"},
        })
        if nav_problems(m_fixed):
            raise RuntimeError(f"Unexpected nav_problems with nav_label override: {nav_problems(m_fixed)}")
        if ">Guide B<" not in nav_html(m_fixed, "guide-b"):
            raise RuntimeError("nav_label override not rendered in nav_html")
    print("PASS: register_page.py --self-test (default isolation, --sync-dates monotonic forward sync, order/CRLF preservation, no rollback, JSON-LD order idempotency, disabled/unknown integration guard, guarded audit metadata sync, duplicate top-nav label guard)")


def main():
    if "--self-test" in sys.argv:
        self_test()
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    sync_dates = "--sync-dates" in sys.argv
    root, game = Path(args[0]).resolve(), args[1]
    m = load(root, game)
    diffs = []
    folder = root / m["base"].strip("/")
    listed = {file_of(root, m, p["slug"]).resolve() for p in m["pages"]}
    for f in folder.rglob("index.html"):
        if f.resolve() not in listed and not any(x in f.parts for x in ("_private",)):
            diffs.append(f"page not in manifest: {f.relative_to(root).as_posix()}")
    for p in m["pages"]:
        f = file_of(root, m, p["slug"])
        if not f.exists():
            diffs.append(f"manifest row without file: {p['slug']}")
            continue
        old = f.read_text(encoding="utf-8")
        new = apply_page(old, m, p["slug"])
        if new != old:
            diffs.append(f"structure out of date: {f.relative_to(root).as_posix()}")
            if not check:
                f.write_text(new, encoding="utf-8", newline="\n")
    diffs += sync_registries(root, m, check, sync_dates=sync_dates)
    diffs += ["nav: " + x for x in nav_problems(m)]
    diffs += ["footer: " + x for x in footer_problems(m)]
    # orphans: inbound links from other section pages
    texts = {p["slug"]: file_of(root, m, p["slug"]).read_text(encoding="utf-8") for p in m["pages"] if file_of(root, m, p["slug"]).exists()}
    for s in texts:
        if not s or m["by"][s].get("plain"):
            continue
        n = sum(1 for o, t in texts.items() if o != s and f'href="{url(m, s)}' in t)
        if n < 2:
            diffs.append(f"orphan risk: {url(m, s)} has {n} inbound links from the section")
    warn = ("orphan", "page not", "manifest row", "footer:", "nav:", "integration disabled", "integration unknown")
    for d in diffs:
        print(("WARN  " if d.startswith(warn) else "DIFF  " if check else "FIXED ") + d)
    hard = [d for d in diffs if d.startswith(warn)]
    print(f"{len(m['pages'])} pages in manifest; {len(diffs) - len(hard)} {'differences' if check else 'updates'}; {len(hard)} warnings")
    sys.exit(1 if (check and diffs) or hard else 0)


if __name__ == "__main__":
    main()
