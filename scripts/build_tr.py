#!/usr/bin/env python3
"""Deterministic single-source generator for Megabonk Turkish (/tr/) section.

Generates and maintains:
- 2 new single-entity F2 build guides:
    * tr/guides/builds/fox-best-build/index.html
    * tr/guides/builds/cl4nk-best-build/index.html
- Managed param-linked action strips & zero-storage Turkish build filter workbench across
  existing /tr/ pages (tr/index.html, tr/guides/builds/index.html,
  tr/guides/builds/noelle-best-build.html, tr/guides/characters/fox-kitsune-guide.html,
  tr/leaderboard/index.html).
- Shared registries (sitemap.xml, pages_list.txt, data/content-dates.json,
  config/integrations.json) preserving original line endings and in-place ordering.

Zero third-party dependencies. Supports --self-test and --check.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://megabonk.org"
DATA_REL = "data/tr-builds-data.json"
BUILDER_DATA_REL = "data/megabonk-builder-data.json"
CSS_REL = "assets/tr/tr-hub.css"
JS_REL = "assets/tr/tr-builds-filter.js"

UMAMI_TAG = (
    '<script defer src="https://stats.megabonk.org/script.js" '
    'data-website-id="be597e21-a994-45fc-8c3c-5893c6cece58"></script>'
)
GA4_TAGS = (
    '<script async src="https://www.googletagmanager.com/gtag/js?id=G-V5X87M8JFL"></script>\n'
    "  <script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}"
    "gtag('js',new Date());gtag('config','G-V5X87M8JFL');</script>"
)
NITROPAY_TAGS = (
    '<script data-cfasync="false">window.nitroAds=window.nitroAds||{'
    'createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},'
    'addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},'
    'queue:[]};</script>'
    '<script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script>'
    '<script defer src="/assets/nitropay-units.js?v=20261223"></script>'
)


def asset_hash(root: Path, rel_path: str) -> str:
    fp = root / rel_path
    if not fp.exists():
        raise FileNotFoundError(f"Missing static asset: {fp}")
    raw = fp.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()[:8]


def read_image_size(root: Path, web_path: str) -> tuple[int, int]:
    fp = root / web_path.lstrip("/")
    if not fp.is_file():
        raise FileNotFoundError(f"Missing image asset: {fp}")
    data = fp.read_bytes()
    # PNG
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    # WebP
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            return w, h
        if chunk == b"VP8L":
            b0, b1, b2, b3 = data[21], data[22], data[23], data[24]
            w = 1 + (((b1 & 0x3F) << 8) | b0)
            h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
            return w, h
        if chunk == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
    raise RuntimeError(f"Unsupported image header for {fp}")


def safe_json_ld(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def write_preserving_eol(fp: Path, text: str, default_eol: bytes = b"\n", strip_trailing: bool = True) -> bool:
    eol = default_eol
    if fp.exists():
        old_bytes = fp.read_bytes()
        if b"\r\n" in old_bytes:
            eol = b"\r\n"
    else:
        old_bytes = None
    normalized = text.replace("\r\n", "\n")
    if strip_trailing:
        normalized = "\n".join(ln.rstrip(" \t") for ln in normalized.split("\n"))
    if not normalized.endswith("\n"):
        normalized += "\n"
    out_bytes = normalized.encode("utf-8").replace(b"\n", eol)
    if old_bytes == out_bytes:
        return False
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_bytes(out_bytes)
    return True


def upsert_marker_block(source: str, start: str, end: str, body: str, anchor: str, where: str = "after") -> str:
    block = f"{start}\n{body}\n{end}"
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if pat.search(source):
        updated, count = pat.subn(lambda _: block, source, count=1)
        if count != 1:
            raise RuntimeError(f"Failed replacing marker block {start}")
        return updated
    if anchor not in source:
        raise RuntimeError(f"Anchor not found for {start}: {anchor!r}")
    if where == "after":
        return source.replace(anchor, f"{anchor}\n{block}", 1)
    if where == "before":
        return source.replace(anchor, f"{block}\n{anchor}", 1)
    raise ValueError(f"Invalid where={where!r}")


def ensure_stylesheet_link(source: str, href_path: str, version_hash: str) -> str:
    link_tag = f'<link rel="stylesheet" href="{href_path}?v={version_hash}">'
    pat = re.compile(
        r'<link\b[^>]*rel=["\']stylesheet["\'][^>]*href=["\']'
        + re.escape(href_path)
        + r'(?:\?[^"\']*)?["\'][^>]*>',
        re.I,
    )
    if pat.search(source):
        updated, count = pat.subn(lambda _: link_tag, source, count=1)
        if count != 1:
            raise RuntimeError(f"Failed updating stylesheet link for {href_path}")
        return updated
    if "</head>" not in source:
        raise RuntimeError("Missing </head> tag")
    return source.replace("</head>", f"{link_tag}\n</head>", 1)


def ensure_script_tag(source: str, src_path: str, version_hash: str) -> str:
    script_tag = f'<script defer src="{src_path}?v={version_hash}"></script>'
    pat = re.compile(
        r'<script\b[^>]*src=["\']'
        + re.escape(src_path)
        + r'(?:\?[^"\']*)?["\'][^>]*></script>',
        re.I,
    )
    if pat.search(source):
        updated, count = pat.subn(lambda _: script_tag, source, count=1)
        if count != 1:
            raise RuntimeError(f"Failed updating script tag for {src_path}")
        return updated
    if "</body>" not in source:
        raise RuntimeError("Missing </body> tag")
    return source.replace("</body>", f"{script_tag}\n</body>", 1)


def load_sources(root: Path) -> tuple[dict, dict, dict]:
    tr_data = json.loads((root / DATA_REL).read_text(encoding="utf-8"))
    builder_data = json.loads((root / BUILDER_DATA_REL).read_text(encoding="utf-8"))
    by_id = {
        k: {entry["id"]: entry for entry in builder_data[k]}
        for k in ("characters", "weapons", "tomes", "items")
    }
    return tr_data, builder_data, by_id


def render_action_strip(title: str, subtitle: str, items: list[dict]) -> str:
    chips = []
    for it in items:
        cls = "tr-action-chip is-primary" if it.get("primary") else "tr-action-chip"
        chips.append(
            f'<a class="{cls}" href="{html.escape(it["href"])}">'
            f'<strong>{html.escape(it["title"])}</strong>'
            f'<span>{html.escape(it["sub"])}</span></a>'
        )
    return (
        '<section class="tr-action-strip" aria-label="Hızlı sonraki adımlar">\n'
        '  <div class="tr-action-strip-head">\n'
        f'    <span class="tr-action-strip-title">{html.escape(title)}</span>\n'
        f'    <span class="tr-action-strip-sub">{html.escape(subtitle)}</span>\n'
        "  </div>\n"
        '  <div class="tr-action-grid">\n    '
        + "\n    ".join(chips)
        + "\n  </div>\n</section>"
    )


def render_single_entity_page(root: Path, tr_data: dict, by_id: dict, guide: dict, css_hash: str) -> str:
    ch = by_id["characters"][guide["id"]]
    ch_w, ch_h = read_image_size(root, ch["image"])
    patch = tr_data["patchVersion"]
    updated = tr_data["updated"]
    updated_tr = tr_data["updatedTr"]
    lb_ver = tr_data["leaderboardVersion"]

    # Breadcrumb + FAQPage JSON-LD
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Megabonk Türkçe", "item": f"{SITE}/tr/"},
            {"@type": "ListItem", "position": 2, "name": "Türkçe Build Rehberleri", "item": f"{SITE}/tr/guides/builds/"},
            {"@type": "ListItem", "position": 3, "name": guide["h1"], "item": guide["url"]},
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "inLanguage": "tr",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f["q"],
                "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
            }
            for f in guide["faqs"]
        ],
    }

    # First-screen 4-slot loadout grid
    slot_html = []
    for sl in guide["loadoutSlots"]:
        ent = by_id[sl["kind"]][sl["id"]]
        iw, ih = read_image_size(root, ent["image"])
        slot_html.append(
            '<div class="loadout-slot">'
            f'<img src="{html.escape(ent["image"])}" alt="" width="{iw}" height="{ih}" decoding="async">'
            "<div>"
            f'<div class="slot-k">{html.escape(sl["k"])}</div>'
            f'<div class="slot-v">{html.escape(sl["v"])}</div>'
            f'<div class="slot-n">{html.escape(sl["n"])}</div>'
            "</div></div>"
        )

    # Weapons cards
    weapon_cards = []
    for wp in guide["weapons"]:
        ent = by_id["weapons"][wp["id"]]
        iw, ih = read_image_size(root, ent["image"])
        core_cls = "tr-item-card is-core" if wp.get("core") else "tr-item-card"
        rate_pct = f"%{round(ent.get('top100Rate', 0) * 100)}" if ent.get("top100Rate", 0) > 0 else "Esnek"
        weapon_cards.append(
            f'<article class="{core_cls}">'
            '<div class="tr-item-head">'
            f'<img class="tr-item-icon" src="{html.escape(ent["image"])}" alt="" width="{iw}" height="{ih}" loading="lazy" decoding="async">'
            "<div>"
            f'<h3 class="tr-item-title">{html.escape(ent["name"])}</h3>'
            f'<span class="tr-item-tag">{html.escape(wp["tag"])}</span>'
            "</div></div>"
            f'<p class="tr-item-desc">{html.escape(wp["desc"])}</p>'
            f'<p class="tr-item-meta">Kilit: {html.escape(ent["unlock"])} · Top 100: {rate_pct} · '
            f'<a href="{html.escape(ent["page"])}">Veritabanı</a></p>'
            "</article>"
        )

    # Tome table rows
    tome_rows = []
    for tm in guide["tomes"]:
        ent = by_id["tomes"][tm["id"]]
        iw, ih = read_image_size(root, ent["image"])
        tome_rows.append(
            "<tr>"
            f'<td><img class="tr-inline-icon" src="{html.escape(ent["image"])}" alt="" width="{iw}" height="{ih}" loading="lazy" decoding="async">'
            f'<strong><a href="{html.escape(ent["page"])}">{html.escape(ent["name"])}</a></strong></td>'
            f'<td>{html.escape(tm["priority"])}</td>'
            f'<td>{html.escape(tm["route"])}</td>'
            f'<td>{html.escape(tm["desc"])}</td>'
            "</tr>"
        )

    # Core item cards
    item_cards = []
    for it in guide["items"]:
        ent = by_id["items"][it["id"]]
        iw, ih = read_image_size(root, ent["image"])
        core_cls = "tr-item-card is-core" if it.get("core") else "tr-item-card"
        item_cards.append(
            f'<article class="{core_cls}">'
            '<div class="tr-item-head">'
            f'<img class="tr-item-icon" src="{html.escape(ent["image"])}" alt="" width="{iw}" height="{ih}" loading="lazy" decoding="async">'
            "<div>"
            f'<h3 class="tr-item-title">{html.escape(ent["name"])}</h3>'
            f'<span class="tr-item-tag">{html.escape(it["tag"])} · {html.escape(ent["rarity"])}</span>'
            "</div></div>"
            f'<p class="tr-item-desc">{html.escape(it["desc"])}</p>'
            f'<p class="tr-item-meta">Etki: {html.escape(ent["effect"])} · '
            f'<a href="{html.escape(ent["page"])}">Detay</a></p>'
            "</article>"
        )

    # Phases list
    phase_items = "\n".join(
        f'<li><strong>{html.escape(ph["stage"])}:</strong> {html.escape(ph["text"])}</li>'
        for ph in guide["phases"]
    )

    # Alternatives table
    alt_rows = "\n".join(
        "<tr>"
        f'<td><strong>{html.escape(al["missing"])}</strong></td>'
        f'<td>{html.escape(al["swap"])}</td>'
        f'<td>{html.escape(al["tradeoff"])}</td>'
        "</tr>"
        for al in guide["alternatives"]
    )

    # Mistakes grid
    mistake_cards = "\n".join(
        '<article class="tr-mistake-card">'
        f'<h3>{html.escape(mk["title"])}</h3>'
        f'<p>{html.escape(mk["desc"])}</p>'
        "</article>"
        for mk in guide["mistakes"]
    )

    # FAQ accordion
    faq_blocks = "\n".join(
        f'<details><summary>{html.escape(fq["q"])}</summary><p>{html.escape(fq["a"])}</p></details>'
        for fq in guide["faqs"]
    )

    # Related builds inside /tr/
    related_defs = [
        ("fox", "Fox (Tilki) Build Rehberi", "Şans & Fire Staff + Katana", "/tr/guides/builds/fox-best-build/"),
        ("cl4nk", "CL4NK Kritik Build Rehberi", "Revolver + Overcrit S-Tier", "/tr/guides/builds/cl4nk-best-build/"),
        ("noelle", "Noelle Freeze Build Rehberi", "Frostwalker + Lightning Staff", "/tr/guides/builds/noelle-best-build"),
        ("dicehead", "Dicehead Builder Ön Ayarı", "Liderlik #1 · ?character=dicehead", "/guides/builds/builder/?character=dicehead"),
        ("calcium", "Calcium Builder Ön Ayarı", "Hız & Bone · ?character=calcium", "/guides/builds/builder/?character=calcium"),
    ]
    related_cards = []
    for cid, rtitle, rsub, rhref in related_defs:
        if cid == guide["id"]:
            continue
        rc = by_id["characters"][cid]
        rw, rh = read_image_size(root, rc["image"])
        related_cards.append(
            f'<a class="tr-related-card" href="{html.escape(rhref)}">'
            f'<img src="{html.escape(rc["image"])}" alt="" width="{rw}" height="{rh}" loading="lazy" decoding="async">'
            f'<div><strong>{html.escape(rtitle)}</strong><span>{html.escape(rsub)}</span></div>'
            "</a>"
        )

    action_strip = render_action_strip(
        "Hızlı Geçiş & Hesaplayıcılar",
        "Tek tıkla ön ayarlı araçlara veya diğer Türkçe rehberlere geç",
        guide["actionStrip"],
    )

    ranked = ch.get("rankedPreset") or {}
    ranked_weapons = ", ".join(by_id["weapons"][wid]["name"] for wid in ranked.get("weapons", []) if wid in by_id["weapons"])
    ranked_tomes = ", ".join(by_id["tomes"][tid]["name"] for tid in ranked.get("tomes", []) if tid in by_id["tomes"])

    nav_links = (
        '<a href="/tr/">Ana Sayfa</a>'
        '<a href="/tr/guides/builds/" aria-current="page">Build\'ler</a>'
        '<a href="/tr/guides/builds/fox-best-build/">Fox Build</a>'
        '<a href="/tr/guides/builds/cl4nk-best-build/">CL4NK Build</a>'
        '<a href="/tr/guides/builds/noelle-best-build">Noelle Build</a>'
        f'<a href="/guides/builds/builder/?character={html.escape(guide["id"])}">Build Planner</a>'
        '<a href="/tr/leaderboard/">Sıralama</a>'
    )

    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(guide["title"])}</title>
  <meta name="description" content="{html.escape(guide["description"])}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{html.escape(guide["url"])}">
  <link rel="alternate" hreflang="en" href="{html.escape(guide["enUrl"])}">
  <link rel="alternate" hreflang="tr" href="{html.escape(guide["url"])}">
  <link rel="alternate" hreflang="x-default" href="{html.escape(guide["enUrl"])}">
  <link rel="icon" href="/favicon.ico" type="image/x-icon">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="tr_TR">
  <meta property="og:locale:alternate" content="en_US">
  <meta property="og:site_name" content="Megabonk.org">
  <meta property="og:title" content="{html.escape(guide["title"])}">
  <meta property="og:description" content="{html.escape(guide["description"])}">
  <meta property="og:url" content="{html.escape(guide["url"])}">
  <meta property="og:image" content="{SITE}{html.escape(ch["image"])}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(guide["title"])}">
  <meta name="twitter:description" content="{html.escape(guide["description"])}">
  <meta name="twitter:image" content="{SITE}{html.escape(ch["image"])}">
  <link rel="stylesheet" href="/{CSS_REL}?v={css_hash}">
  <script type="application/ld+json">{safe_json_ld(breadcrumb_ld)}</script>
  <script type="application/ld+json">{safe_json_ld(faq_ld)}</script>
  {GA4_TAGS}
  {UMAMI_TAG}
  {NITROPAY_TAGS}
</head>
<body class="tr-build-page" data-format="build">
  <a class="tr-skip" href="#main">Ana içeriğe atla</a>
  <header class="tr-site-header">
    <div class="tr-wrap tr-header-inner">
      <a class="tr-brand" href="/tr/">
        <span class="tr-brand-badge">TR</span>
        <span>Megabonk.org</span>
      </a>
      <nav class="tr-desktop-nav" aria-label="Türkçe birincil gezinme">{nav_links}</nav>
      <details class="tr-mobile-nav">
        <summary>Menü</summary>
        <nav class="tr-mobile-menu-panel" aria-label="Mobil Türkçe gezinme">{nav_links}</nav>
      </details>
    </div>
  </header>

  <main id="main" class="tr-wrap tr-main">
    <ol class="tr-breadcrumbs" aria-label="İçerik yolu">
      <li><a href="/tr/">Megabonk TR</a></li>
      <li aria-hidden="true">/</li>
      <li><a href="/tr/guides/builds/">Build Rehberleri</a></li>
      <li aria-hidden="true">/</li>
      <li aria-current="page">{html.escape(ch["name"])}</li>
    </ol>

    <div class="tr-article-head">
      <h1>{html.escape(guide["h1"])}</h1>
      <p class="tr-byline">
        <span>Megabonk.org Türkçe · Güncelleme: {html.escape(updated_tr)}</span>
        <span class="tr-ver-pill">Yama {html.escape(patch)} · Liderlik v{html.escape(lb_ver)}</span>
      </p>
    </div>

    <section class="loadout" aria-label="Önerilen tam dizilim">
      <div class="loadout-head">
        <div class="loadout-hero-id">
          <img class="loadout-portrait" src="{html.escape(ch["image"])}" alt="{html.escape(ch["name"])} karakter portresi" width="{ch_w}" height="{ch_h}" decoding="async">
          <div>
            <span class="loadout-title">{html.escape(guide["loadoutTitle"])}</span>
            <span class="loadout-sub">{html.escape(guide["loadoutSub"])}</span>
          </div>
        </div>
        <span class="budget-pill">{html.escape(guide["badge"])}</span>
      </div>

      <div class="tr-cta-row" style="margin:0 0 14px;">
        <a class="tr-btn-primary" href="{html.escape(guide["primaryCta"]["href"])}">{html.escape(guide["primaryCta"]["label"])}</a>
        <a class="tr-btn-secondary" href="{html.escape(guide["secondaryCta"]["href"])}">{html.escape(guide["secondaryCta"]["label"])}</a>
      </div>

      <div class="loadout-grid">
        {"".join(slot_html)}
      </div>

      <p class="loadout-summary">{guide["summaryHtml"]}</p>
      <p class="loadout-summary"><strong>Sıralama v{html.escape(lb_ver)} Verisi ({ranked.get("runs", 0)}/{ranked.get("sampleSize", 0)} Top {ranked.get("sampleSize", 0)} koşu):</strong> Silahlar: {html.escape(ranked_weapons)} · Tome'lar: {html.escape(ranked_tomes)}.</p>
    </section>

    {action_strip}

    <nav class="tr-toc-strip" aria-label="Sayfa içi bölümler">
      <a href="#cekirdek-kurulum">Silah Kurulumu</a>
      <a href="#tome-sirasi">Tome Önceliği</a>
      <a href="#temel-esyalar">Temel Eşyalar</a>
      <a href="#asama-plani">Dakika Planı</a>
      <a href="#alternatifler">Alternatifler</a>
      <a href="#hatalar">Yaygın Hatalar</a>
      <a href="#faq">Sık Sorulanlar</a>
    </nav>

    <section id="cekirdek-kurulum" class="tr-section">
      <h2>Çekirdek Silah Kurulumu</h2>
      <p class="tr-section-lead">Yuva 1 her zaman karakterin başlangıç silahına kilitlidir. Yüksek skor için 2–4 silah havuzunu dar tut; her ek silah seviye atlama tekliflerini böler.</p>
      <div class="tr-card-grid">
        {"".join(weapon_cards)}
      </div>
    </section>

    <section id="tome-sirasi" class="tr-section">
      <h2>Tome Yükseltme Önceliği</h2>
      <p class="tr-section-lead">Sıralama ve standart koşu için iki net rota vardır. Her iki rotada da erken XP Tome pasif ölçeklenmeyi hızlandırdığı için 1. sırada gelir.</p>
      <div class="tr-table-wrap">
        <table class="tr-table">
          <thead>
            <tr>
              <th>Tome</th>
              <th>Öncelik</th>
              <th>Uygun Rota</th>
              <th>Neden Alınır?</th>
            </tr>
          </thead>
          <tbody>
            {"".join(tome_rows)}
          </tbody>
        </table>
      </div>
    </section>

    <section id="temel-esyalar" class="tr-section">
      <h2>Temel Eşya Sinerjileri</h2>
      <p class="tr-section-lead">Aşağıdaki 8 eşya, {html.escape(ch["name"])} pasifi ve v{html.escape(lb_ver)} liderlik koşularında en yüksek etkiyi veren temel havuzu oluşturur. Tüm 85 eşyayı <a href="/guides/builds/builder/?character={html.escape(guide["id"])}&amp;tab=items">Build Planner eşya sekmesinde</a> deneyebilirsin.</p>
      <div class="tr-card-grid">
        {"".join(item_cards)}
      </div>
    </section>

    <section id="asama-plani" class="tr-section">
      <h2>Dakika Dakika Oynanış Planı</h2>
      <ol class="tr-step-list">
        {phase_items}
      </ol>
    </section>

    <section id="alternatifler" class="tr-section">
      <h2>Eksik Parça ve Alternatif Seçenekler</h2>
      <div class="tr-table-wrap">
        <table class="tr-table">
          <thead>
            <tr>
              <th>Eksik Parça / Durum</th>
              <th>Yerine Ne Alınır?</th>
              <th>Denge / Fark</th>
            </tr>
          </thead>
          <tbody>
            {alt_rows}
          </tbody>
        </table>
      </div>
    </section>

    <section id="hatalar" class="tr-section">
      <h2>Kaçınman Gereken Yaygın Hatalar</h2>
      <div class="tr-mistake-grid">
        {mistake_cards}
      </div>
    </section>

    <section id="faq" class="tr-section">
      <h2>Sık Sorulan Sorular</h2>
      <div class="tr-faq-list">
        {faq_blocks}
      </div>
    </section>

    <section id="ilgili-buildler" class="tr-section">
      <h2>İlgili Megabonk Türkçe Build ve Araçlar</h2>
      <div class="tr-related-grid">
        {"".join(related_cards)}
      </div>
    </section>
  </main>

  <footer class="tr-site-footer">
    <div class="tr-wrap">
      <div class="tr-footer-grid">
        <div class="tr-footer-col">
          <h2>Megabonk Türkçe</h2>
          <p class="tr-footer-note">Bağımsız hayran rehberi (v{html.escape(patch)} · {html.escape(updated)}). Oyun verileri ve liderlik istatistikleri Megabonk.org yerel veri kataloğundan derlenir.</p>
          <p class="tr-footer-note">İletişim: <a href="mailto:contact@megabonk.org">contact@megabonk.org</a></p>
        </div>
        <div class="tr-footer-col">
          <h2>Türkçe Rehberler</h2>
          <a href="/tr/">Megabonk TR Ana Sayfa</a>
          <a href="/tr/guides/builds/">Tüm Türkçe Build'ler</a>
          <a href="/tr/guides/builds/fox-best-build/">Fox (Tilki) Build</a>
          <a href="/tr/guides/builds/cl4nk-best-build/">CL4NK Kritik Build</a>
          <a href="/tr/guides/builds/noelle-best-build">Noelle Freeze Build</a>
          <a href="/tr/guides/characters/fox-kitsune-guide">Fox Karakter Rehberi</a>
          <a href="/tr/leaderboard/">Türkçe Sıralama</a>
        </div>
        <div class="tr-footer-col">
          <h2>İnteraktif Araçlar</h2>
          <a href="/guides/builds/builder/?character={html.escape(guide["id"])}">Build Planner ({html.escape(ch["name"])})</a>
          <a href="/guides/stats/luck-explained/?preset=fox-early">Şans (Luck) Hesaplayıcı</a>
          <a href="/tier-lists/maker/?category=characters">Karakter Tier Maker</a>
          <a href="/tier-lists/maker/?category=weapons">Silah Tier Maker</a>
          <a href="/tr/guides/builds/?character={html.escape(guide["id"])}">TR Build Filtresi</a>
        </div>
        <div class="tr-footer-col">
          <h2>Veritabanı &amp; İngilizce</h2>
          <a href="/database/weapons/">Silah Veritabanı (30)</a>
          <a href="/database/tomes/">Tome Veritabanı (23)</a>
          <a href="/database/items/">Eşya Veritabanı (85)</a>
          <a href="{html.escape(guide["enUrl"])}">English {html.escape(ch["name"])} Build</a>
          <a href="/about/">Hakkımızda</a>
          <a href="/privacy-policy">Gizlilik Politikası</a>
        </div>
      </div>
      <div class="tr-footer-bottom">
        <span>Megabonk.org — Resmi olmayan topluluk wiki ve build araçları</span>
        <nav aria-label="Site bilgileri">
          <a href="/about/">About</a>
          <a href="/contact/">Contact</a>
          <a href="/privacy-policy">Privacy</a>
        </nav>
      </div>
    </div>
  </footer>
</body>
</html>
"""


def render_tr_builds_workbench(root: Path, tr_data: dict, builder_data: dict, by_id: dict) -> str:
    fmeta = tr_data["filterMeta"]
    chars = sorted(
        builder_data["characters"],
        key=lambda c: (
            0 if c["id"] in ("fox", "cl4nk", "noelle") else 1,
            {"S": 0, "A": 1, "B": 2, "C": 3}.get(c.get("tier", "C"), 9),
            c["name"].lower(),
        ),
    )

    options_html = ['<option value="all">Tüm karakterler (' + str(len(chars)) + ")</option>"]
    for c in chars:
        options_html.append(f'<option value="{html.escape(c["id"])}">{html.escape(c["name"])}</option>')

    cards_html = []
    for c in chars:
        cid = c["id"]
        m = fmeta.get(cid, {})
        tr_url = m.get("trUrl")
        styles = m.get("styles", ["meta"])
        cw, ch_px = read_image_size(root, c["image"])
        sw_name = by_id["weapons"][c["startingWeaponId"]]["name"]
        tier = c.get("tier", "B")
        ranked = c.get("rankedPreset") or {}
        top_w = ", ".join(by_id["weapons"][wid]["name"] for wid in ranked.get("weapons", [])[:3] if wid in by_id["weapons"])
        summary = m.get("trSummary") or f"{sw_name} başlangıçlı {c['role']} dizilimi."
        search_blob = f"{c['name']} {cid} {sw_name} {top_w} {tier} {' '.join(styles)} {summary}".lower()
        if cid == "fox":
            search_blob += " tilki kitsune"
        if cid == "cl4nk":
            search_blob += " clank kritik overcrit"
        if cid == "dicehead":
            search_blob += " zar kafa"

        featured_cls = "tr-wb-card is-tr-featured" if tr_url else "tr-wb-card"
        tr_badge = '<span class="tr-wb-pill is-tr">TR Özel Rehber</span>' if tr_url else '<span class="tr-wb-pill">EN Rehber + TR Filtre</span>'

        links = []
        if tr_url:
            links.append(f'<a class="tr-wb-link is-guide" href="{html.escape(tr_url)}">Türkçe Build Rehberi</a>')
        else:
            links.append(f'<a class="tr-wb-link is-guide" href="{html.escape(c["buildPage"])}">Build Rehberi (EN)</a>')
        links.append(
            f'<a class="tr-wb-link" href="/guides/builds/builder/?character={html.escape(cid)}">Builder\'da Aç</a>'
        )
        if m.get("trExtra"):
            links.append(
                f'<a class="tr-wb-link" href="{html.escape(m["trExtra"])}">{html.escape(m["trExtraLabel"])}</a>'
            )

        cards_html.append(
            f'<article class="{featured_cls}" data-tr-card="1" data-slug="{html.escape(cid)}" '
            f'data-tier="{html.escape(tier)}" data-styles="{html.escape(",".join(styles))}" '
            f'data-search="{html.escape(search_blob)}">'
            '<div class="tr-wb-card-top">'
            f'<img src="{html.escape(c["image"])}" alt="" width="{cw}" height="{ch_px}" loading="lazy" decoding="async">'
            "<div>"
            f'<h3 class="tr-wb-card-name">{html.escape(c["name"])}</h3>'
            '<div class="tr-wb-badges">'
            f'<span class="tr-wb-pill is-tier">{html.escape(tier)}-Tier</span>'
            f"{tr_badge}"
            "</div></div></div>"
            f'<p class="tr-wb-meta"><strong>Silahlar:</strong> {html.escape(top_w or sw_name)}<br>{html.escape(summary)}</p>'
            f'<div class="tr-wb-links">{"".join(links)}</div>'
            "</article>"
        )

    quick_tools = render_action_strip(
        "Ön Ayarlı Hesaplayıcı ve Filtre Kısayolları",
        "Parametreli bağlantılarla (?character=, ?preset=, ?category=) doğrudan aracın ilgili görünümünü aç",
        [
            {"title": "Fox (Tilki) TR Build", "sub": "Özel Türkçe rehber", "href": "/tr/guides/builds/fox-best-build/", "primary": True},
            {"title": "CL4NK Kritik TR Build", "sub": "Özel Türkçe rehber", "href": "/tr/guides/builds/cl4nk-best-build/", "primary": True},
            {"title": "Noelle Freeze TR Build", "sub": "Özel Türkçe rehber", "href": "/tr/guides/builds/noelle-best-build", "primary": True},
            {"title": "Build Planner (21 Karakter)", "sub": "?character=fox ön ayarlı", "href": "/guides/builds/builder/?character=fox", "primary": False},
            {"title": "Şans (Luck) Hesaplayıcı", "sub": "?preset=fox-early ön ayarlı", "href": "/guides/stats/luck-explained/?preset=fox-early", "primary": False},
            {"title": "Tier List Maker", "sub": "?category=characters", "href": "/tier-lists/maker/?category=characters", "primary": False},
        ],
    )

    return (
        f"{quick_tools}\n"
        '<section id="tr-builds-workbench" class="tr-filter-workbench" aria-label="Türkçe Megabonk build filtresi">\n'
        '  <div class="tr-wb-head">\n'
        "    <div>\n"
        f'      <h2>Türkçe Build Filtresi &amp; Builder Kısayolları ({len(chars)} Karakter)</h2>\n'
        f'      <p class="tr-wb-sub">Yama {html.escape(tr_data["patchVersion"])} verisiyle karakter, tier veya oyun tarzına göre filtrele; tek tıkla <code>?character=</code> ön ayarlı Build Planner\'a geç veya URL\'yi paylaş.</p>\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="tr-wb-controls">\n'
        '    <div class="tr-filter-field">\n'
        '      <label for="tr-filter-character">Karakter</label>\n'
        f'      <select id="tr-filter-character">{"".join(options_html)}</select>\n'
        "    </div>\n"
        '    <div class="tr-filter-field">\n'
        '      <label for="tr-filter-tier">Tier</label>\n'
        '      <select id="tr-filter-tier">'
        '<option value="all">Tüm Tier\'lar</option>'
        '<option value="S">S-Tier</option>'
        '<option value="A">A-Tier</option>'
        '<option value="B">B-Tier</option>'
        '<option value="C">C-Tier</option>'
        "</select>\n"
        "    </div>\n"
        '    <div class="tr-filter-field">\n'
        '      <label for="tr-filter-style">Oynanış Tarzı</label>\n'
        '      <select id="tr-filter-style">'
        '<option value="all">Tüm Tarzlar</option>'
        '<option value="luck">Şans / Ekonomi (Luck)</option>'
        '<option value="crit">Kritik / Overcrit</option>'
        '<option value="freeze">Donma / Freeze</option>'
        '<option value="control">Alan Kontrolü / Tank</option>'
        '<option value="speed">Hız / Mobilite</option>'
        '<option value="meta">Sıralama Meta</option>'
        "</select>\n"
        "    </div>\n"
        '    <div class="tr-filter-field">\n'
        '      <label for="tr-filter-search">Hızlı Ara</label>\n'
        '      <input id="tr-filter-search" type="search" maxlength="60" placeholder="Örn: tilki, cl4nk, revolver..." autocomplete="off">\n'
        "    </div>\n"
        "  </div>\n"
        '  <div class="tr-wb-toolbar">\n'
        f'    <div id="tr-filter-count" class="tr-wb-count" aria-live="polite">{len(chars)} / {len(chars)} karakter dizilimi gösteriliyor</div>\n'
        '    <div class="tr-wb-actions">\n'
        '      <button type="button" id="tr-filter-share" class="tr-wb-btn is-accent">Filtre Linkini Kopyala</button>\n'
        '      <button type="button" id="tr-filter-reset" class="tr-wb-btn">Sıfırla</button>\n'
        "    </div>\n"
        "  </div>\n"
        '  <p id="tr-filter-status" class="tr-wb-sub" aria-live="polite"></p>\n'
        '  <div id="tr-share-fallback" class="tr-wb-share-fallback" hidden>\n'
        '    <label for="tr-share-url">Paylaşım bağlantısı:</label>\n'
        '    <input id="tr-share-url" type="text" readonly>\n'
        "  </div>\n"
        '  <div class="tr-wb-grid">\n    '
        + "\n    ".join(cards_html)
        + "\n  </div>\n"
        '  <p id="tr-filter-empty" class="tr-wb-empty" hidden>Seçili filtrelere uygun karakter bulunamadı. Filtreleri sıfırlayarak tüm 21 karakteri görebilirsin.</p>\n'
        "</section>"
    )


def render_tr_home_hub(root: Path, tr_data: dict, by_id: dict) -> str:
    featured = [
        ("fox", "Fox (Tilki) En İyi Build", "RNG Blessing (+%1,5 Şans/sv) · Fire Staff + Katana sıralama ve menzilli rota.", "/tr/guides/builds/fox-best-build/", "/guides/builds/builder/?character=fox", "/guides/stats/luck-explained/?preset=fox-early", "Şans Hesaplayıcı"),
        ("cl4nk", "CL4NK En İyi Build (S-Tier)", "Crit Happens (+%1 Kritik/sv) · Revolver + Katana + Dexecutioner Overcrit kurulumu.", "/tr/guides/builds/cl4nk-best-build/", "/guides/builds/builder/?character=cl4nk", "/tier-lists/maker/?category=weapons", "Silah Tier Maker"),
        ("noelle", "Noelle Freeze Build", "Enduring (+%0,75 Boyut/sv) · Frostwalker + Lightning Staff güvenli alan kontrolü.", "/tr/guides/builds/noelle-best-build", "/guides/builds/builder/?character=noelle", "/tr/guides/builds/?character=noelle", "Filtrede Gör"),
    ]
    cards = []
    for cid, title, desc, guide_href, builder_href, extra_href, extra_label in featured:
        c = by_id["characters"][cid]
        cw, ch_px = read_image_size(root, c["image"])
        cards.append(
            '<article class="tr-home-entity-card">'
            '<div class="tr-home-entity-top">'
            f'<img src="{html.escape(c["image"])}" alt="" width="{cw}" height="{ch_px}" loading="lazy" decoding="async">'
            f"<h3>{html.escape(title)}</h3>"
            "</div>"
            f"<p>{html.escape(desc)}</p>"
            '<div class="tr-wb-links">'
            f'<a class="tr-wb-link is-guide" href="{html.escape(guide_href)}">Türkçe Rehber</a>'
            f'<a class="tr-wb-link" href="{html.escape(builder_href)}">Builder</a>'
            f'<a class="tr-wb-link" href="{html.escape(extra_href)}">{html.escape(extra_label)}</a>'
            "</div>"
            "</article>"
        )

    strip = render_action_strip(
        "Türkçe Hızlı Başlangıç & İnteraktif Araçlar",
        f"Megabonk {tr_data['patchVersion']} Türkçe rehber merkezi ve parametreli hesaplayıcılar",
        [
            {"title": "Türkçe Build Filtresi", "sub": "21 karakter · ?character= filtre", "href": "/tr/guides/builds/", "primary": True},
            {"title": "Fox (Tilki) Build", "sub": "Yeni özel Türkçe rehber", "href": "/tr/guides/builds/fox-best-build/", "primary": True},
            {"title": "CL4NK Kritik Build", "sub": "Yeni özel Türkçe rehber", "href": "/tr/guides/builds/cl4nk-best-build/", "primary": True},
            {"title": "Build Planner", "sub": "?character=dicehead ön ayarlı", "href": "/guides/builds/builder/?character=dicehead", "primary": False},
            {"title": "Şans (Luck) Hesaplayıcı", "sub": "?preset=fox-early ön ayarlı", "href": "/guides/stats/luck-explained/?preset=fox-early", "primary": False},
            {"title": "Fox Karakter & Sıralama", "sub": "Pasif, kilit ve liderlik", "href": "/tr/guides/characters/fox-kitsune-guide", "primary": False},
        ],
    )
    return (
        '<section class="tr-home-hub" aria-label="Türkçe Megabonk rehber merkezi">\n'
        '  <div class="tr-home-hub-box">\n'
        '    <div class="tr-home-hub-head">\n'
        "      <h2>Türkçe Öne Çıkan Build Rehberleri &amp; Hesaplayıcılar</h2>\n"
        f'      <span>Yama {html.escape(tr_data["patchVersion"])} · Güncelleme {html.escape(tr_data["updatedTr"])}</span>\n'
        "    </div>\n"
        f"    {strip}\n"
        '    <div class="tr-home-entity-grid">\n      '
        + "\n      ".join(cards)
        + "\n    </div>\n"
        '    <div class="tr-wb-links">\n'
        '      <a class="tr-wb-link is-guide" href="/tr/guides/builds/">Tüm 21 Karakter Build Filtresi →</a>\n'
        '      <a class="tr-wb-link" href="/tr/leaderboard/">Türkçe Sıralama (Leaderboard)</a>\n'
        '      <a class="tr-wb-link" href="/tier-lists/maker/?category=characters">Karakter Tier List Maker</a>\n'
        '      <a class="tr-wb-link" href="/guides/builds/builder/?character=calcium">Calcium Builder Ön Ayarı</a>\n'
        "    </div>\n"
        "  </div>\n"
        "</section>"
    )


def patch_tr_home(root: Path, tr_data: dict, by_id: dict, css_hash: str) -> str:
    fp = root / "tr/index.html"
    src = fp.read_text(encoding="utf-8")
    src = ensure_stylesheet_link(src, f"/{CSS_REL}", css_hash)

    # 00 §5A exception 1 (language mismatch on /tr/ high-impression low-CTR page)
    old_title = "<title>Megabonk Wiki & Guide 2026 - Builds, Tier Lists, Weapons</title>"
    new_title = "<title>Megabonk Wiki &amp; Türkçe Rehber 2026 - En İyi Build'ler, Tier List</title>"
    if old_title in src:
        src = src.replace(old_title, new_title, 1)
    elif new_title not in src:
        raise RuntimeError("Unexpected <title> in tr/index.html")

    # Normalize legacy absolute/relative <img src> paths under /tr/ to root-relative /images/
    src = re.sub(r'(<img\b[^>]*\bsrc=")https://megabonk\.org/images/', r'\1/images/', src)
    src = src.replace('src="images/', 'src="/images/')
    src = src.replace("src='images/", "src='/images/")

    hub_html = render_tr_home_hub(root, tr_data, by_id)
    src = upsert_marker_block(
        src,
        "<!-- TR_HOME_HUB_START -->",
        "<!-- TR_HOME_HUB_END -->",
        hub_html,
        "<!-- ✅ 新增！Top Tasks 按钮条 - 提高首屏转化率 -->",
        where="before",
    )
    return src


def patch_tr_builds_hub(root: Path, tr_data: dict, builder_data: dict, by_id: dict, css_hash: str, js_hash: str) -> str:
    fp = root / "tr/guides/builds/index.html"
    src = fp.read_text(encoding="utf-8")
    src = ensure_stylesheet_link(src, f"/{CSS_REL}", css_hash)
    src = ensure_script_tag(src, f"/{JS_REL}", js_hash)

    # Re-route legacy English card links for Fox, CL4NK, Noelle to real Turkish single-entity pages
    replacements = [
        (
            'href="https://megabonk.org/guides/builds/fox-best-build"',
            'href="/tr/guides/builds/fox-best-build/"',
        ),
        (
            'href="https://megabonk.org/guides/builds/cl4nk-best-build"',
            'href="/tr/guides/builds/cl4nk-best-build/"',
        ),
        (
            'href="https://megabonk.org/guides/builds/noelle-best-build"',
            'href="/tr/guides/builds/noelle-best-build"',
        ),
        (
            "Fox'un her seviyede %1 Luck kazanması",
            "Fox'un her seviyede +%1,5 Luck kazanması",
        ),
    ]
    for old_s, new_s in replacements:
        if old_s in src:
            src = src.replace(old_s, new_s)
        elif new_s not in src:
            raise RuntimeError(f"Expected substring missing in tr/guides/builds/index.html: {old_s!r}")

    wb_html = render_tr_builds_workbench(root, tr_data, builder_data, by_id)
    src = upsert_marker_block(
        src,
        "<!-- TR_WORKBENCH_START -->",
        "<!-- TR_WORKBENCH_END -->",
        wb_html,
        '<div class="container">',
        where="after",
    )
    return src


def patch_tr_noelle(root: Path, css_hash: str) -> str:
    fp = root / "tr/guides/builds/noelle-best-build.html"
    src = fp.read_text(encoding="utf-8")
    src = ensure_stylesheet_link(src, f"/{CSS_REL}", css_hash)

    # Sync English FAQPage JSON-LD to match visible Turkish FAQ verbatim + add id="faq"
    tr_faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "inLanguage": "tr",
        "mainEntity": [
            {
                "@type": "Question",
                "name": "Noelle için en iyi silah hangisi?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Frostwalker Build'i tanımlayan parça; Lightning Staff ise toplanmış hedefleri güvenilir şekilde temizler. Birlikte hem kontrol hem de geniş bir vurma alanı sağlarlar.",
                },
            },
            {
                "@type": "Question",
                "name": "Noelle için hangi Tome'lara öncelik vermeliyim?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Önce Size, sonra Cooldown. Dalgalar stabil hale geldiğinde Damage ve Quantity ekle. Erken oyunda XP/Luck gayet iyi; Curse'ü ise daha sonra getir.",
                },
            },
            {
                "@type": "Question",
                "name": "Noelle yeni başlayanlar için iyi mi?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Evet — freeze kontrolü hataları tolere ediyor ve spacing'i öğrenmene yardım ediyor. Gücü patch'lere ve item roll'larına göre değişse de öğrenme süreci için oldukça konforlu bir seçenek.",
                },
            },
            {
                "@type": "Question",
                "name": "Noelle'in freeze Build'iyle hangi item'lar iyi sinerji yakalar?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Ice Cube (%20 on-hit Ice), Ice Crystal (+%7.5 freeze şansı), Battery (+%8 attack speed), Gym Sauce (damage scaling), Mirror (kısa süreli invulnerability).",
                },
            },
        ],
    }
    faq_script_pat = re.compile(
        r'<script type="application/ld\+json">\s*\{[\s\S]*?"@type"\s*:\s*"FAQPage"[\s\S]*?\}\s*</script>',
        re.I,
    )
    new_faq_script = f'<script type="application/ld+json">{safe_json_ld(tr_faq_ld)}</script>'
    updated, count = faq_script_pat.subn(lambda _: new_faq_script, src, count=1)
    if count != 1:
        raise RuntimeError("Could not locate FAQPage JSON-LD in tr/guides/builds/noelle-best-build.html")
    src = updated

    if '<section class="faq-section">' in src:
        src = src.replace('<section class="faq-section">', '<section id="faq" class="faq-section">', 1)
    elif '<section id="faq" class="faq-section">' not in src:
        raise RuntimeError("Could not locate faq-section in tr/guides/builds/noelle-best-build.html")

    strip = render_action_strip(
        "Noelle Hızlı Araçlar & Türkçe Rehberler",
        "Bu dizilimi Build Planner'da aç veya diğer Türkçe tekil build rehberlerine geç",
        [
            {"title": "Build Planner (Noelle)", "sub": "?character=noelle ön ayarlı", "href": "/guides/builds/builder/?character=noelle", "primary": True},
            {"title": "TR Build Filtresi", "sub": "?character=noelle filtresi", "href": "/tr/guides/builds/?character=noelle", "primary": True},
            {"title": "Şans Hesaplayıcı", "sub": "?preset=snowball", "href": "/guides/stats/luck-explained/?preset=snowball", "primary": False},
            {"title": "Fox (Tilki) Build", "sub": "Şans & Fire Staff rehberi", "href": "/tr/guides/builds/fox-best-build/", "primary": False},
            {"title": "CL4NK Kritik Build", "sub": "Revolver Overcrit S-Tier", "href": "/tr/guides/builds/cl4nk-best-build/", "primary": False},
            {"title": "Megabonk TR Ana Sayfa", "sub": "Tüm Türkçe rehberler", "href": "/tr/", "primary": False},
        ],
    )
    src = upsert_marker_block(
        src,
        "<!-- TR_NOELLE_STRIP_START -->",
        "<!-- TR_NOELLE_STRIP_END -->",
        strip,
        '<div class="container">',
        where="after",
    )
    return src


def patch_tr_fox_character(root: Path, css_hash: str) -> str:
    fp = root / "tr/guides/characters/fox-kitsune-guide.html"
    src = fp.read_text(encoding="utf-8")
    src = ensure_stylesheet_link(src, f"/{CSS_REL}", css_hash)

    strip = render_action_strip(
        "Fox Build & Hesaplayıcı Kısayolları",
        "Karakter özetinden doğrudan tam Fox Build rehberine veya parametreli araçlara geç",
        [
            {"title": "Fox (Tilki) Tam Build", "sub": "Yeni Türkçe özel rehber", "href": "/tr/guides/builds/fox-best-build/", "primary": True},
            {"title": "Build Planner (Fox)", "sub": "?character=fox ön ayarlı", "href": "/guides/builds/builder/?character=fox", "primary": True},
            {"title": "Şans Hesaplayıcı (Fox)", "sub": "?preset=fox-early ön ayarlı", "href": "/guides/stats/luck-explained/?preset=fox-early", "primary": True},
            {"title": "TR Build Filtresi", "sub": "?character=fox görünümü", "href": "/tr/guides/builds/?character=fox", "primary": False},
            {"title": "CL4NK Kritik Build", "sub": "S-Tier Overcrit dizilimi", "href": "/tr/guides/builds/cl4nk-best-build/", "primary": False},
            {"title": "Noelle Freeze Build", "sub": "Frostwalker kontrol rehberi", "href": "/tr/guides/builds/noelle-best-build", "primary": False},
        ],
    )
    anchor = '<section class="section" id="pasif">'
    src = upsert_marker_block(
        src,
        "<!-- TR_FOX_CHAR_STRIP_START -->",
        "<!-- TR_FOX_CHAR_STRIP_END -->",
        strip,
        anchor,
        where="before",
    )
    return src


def patch_tr_leaderboard(root: Path, css_hash: str) -> str:
    fp = root / "tr/leaderboard/index.html"
    src = fp.read_text(encoding="utf-8")
    src = ensure_stylesheet_link(src, f"/{CSS_REL}", css_hash)

    strip = (
        '<section class="tr-lb-strip" aria-label="Türkçe build ve araç kısayolları">\n'
        '  <h2 class="tr-lb-strip-title">Türkçe Build Rehberleri &amp; Ön Ayarlı Hesaplayıcılar</h2>\n'
        '  <div class="tr-lb-links">\n'
        '    <a href="/tr/">Megabonk TR Ana Sayfa</a>\n'
        '    <a href="/tr/guides/builds/">TR Build Filtresi (21 Karakter)</a>\n'
        '    <a href="/tr/guides/builds/fox-best-build/">Fox (Tilki) Build</a>\n'
        '    <a href="/tr/guides/builds/cl4nk-best-build/">CL4NK Kritik Build</a>\n'
        '    <a href="/tr/guides/builds/noelle-best-build">Noelle Freeze Build</a>\n'
        '    <a href="/guides/builds/builder/?character=dicehead">Builder: Dicehead (#1)</a>\n'
        '    <a href="/guides/builds/builder/?character=fox">Builder: Fox (#2)</a>\n'
        '    <a href="/tier-lists/maker/?category=characters">Tier List Maker</a>\n'
        "  </div>\n"
        "</section>"
    )
    anchor = '<div class="card">'
    src = upsert_marker_block(
        src,
        "<!-- TR_LB_STRIP_START -->",
        "<!-- TR_LB_STRIP_END -->",
        strip,
        anchor,
        where="before",
    )
    return src


def sync_sitemap(root: Path, tr_data: dict) -> bool:
    fp = root / "sitemap.xml"
    raw = fp.read_bytes()
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    updated = tr_data["updated"]

    tr_existing_urls = [
        f"{SITE}/tr/",
        f"{SITE}/tr/guides/builds/",
        f"{SITE}/tr/guides/builds/noelle-best-build",
        f"{SITE}/tr/guides/characters/fox-kitsune-guide",
        f"{SITE}/tr/leaderboard/",
    ]
    for url in tr_existing_urls:
        pat = re.compile(
            r"(<url>\s*<loc>" + re.escape(url) + r"</loc>\s*<lastmod>)([^<]+)(</lastmod>)",
            re.S,
        )
        m = pat.search(text)
        if not m:
            raise RuntimeError(f"Expected existing /tr/ URL missing from sitemap.xml: {url}")
        if m.group(2) < updated:
            text = pat.sub(lambda mm: f"{mm.group(1)}{updated}{mm.group(3)}", text, count=1)

    new_urls = [g["url"] for g in tr_data["singleEntityGuides"]]
    anchor_pat = re.compile(
        r"(<url>\s*<loc>" + re.escape(f"{SITE}/tr/guides/builds/") + r"</loc>.*?</url>)",
        re.S,
    )
    m_anchor = anchor_pat.search(text)
    if not m_anchor:
        raise RuntimeError("Missing /tr/guides/builds/ block in sitemap.xml")

    inserts = []
    for url in new_urls:
        if f"<loc>{url}</loc>" in text:
            pat = re.compile(
                r"(<url>\s*<loc>" + re.escape(url) + r"</loc>\s*<lastmod>)([^<]+)(</lastmod>)",
                re.S,
            )
            text = pat.sub(
                lambda mm: f"{mm.group(1)}{updated if mm.group(2) < updated else mm.group(2)}{mm.group(3)}",
                text,
                count=1,
            )
        else:
            inserts.append(
                "  <url>\n"
                f"    <loc>{url}</loc>\n"
                f"    <lastmod>{updated}</lastmod>\n"
                "    <changefreq>weekly</changefreq>\n"
                "    <priority>0.8</priority>\n"
                "  </url>"
            )
    if inserts:
        block = m_anchor.group(1) + "\n" + "\n".join(inserts)
        text = text[: m_anchor.start(1)] + block + text[m_anchor.end(1) :]

    out_bytes = text.encode("utf-8").replace(b"\n", eol)
    if out_bytes == raw:
        return False
    fp.write_bytes(out_bytes)
    return True


def sync_pages_list(root: Path, tr_data: dict) -> bool:
    fp = root / "pages_list.txt"
    raw = fp.read_bytes()
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    lines = raw.decode("utf-8").replace("\r\n", "\n").splitlines()
    new_urls = [g["url"] for g in tr_data["singleEntityGuides"]]
    missing = [u for u in new_urls if u not in lines]
    if not missing:
        return False
    anchor = f"{SITE}/tr/guides/builds/"
    if anchor not in lines:
        raise RuntimeError(f"Missing anchor in pages_list.txt: {anchor}")
    idx = lines.index(anchor) + 1
    for offset, u in enumerate(missing):
        lines.insert(idx + offset, u)
    out = ("\n".join(lines) + "\n").encode("utf-8").replace(b"\n", eol)
    if out == raw:
        return False
    fp.write_bytes(out)
    return True


def sync_content_dates(root: Path, tr_data: dict) -> bool:
    fp = root / "data/content-dates.json"
    raw = fp.read_bytes()
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    dates = json.loads(raw.decode("utf-8"))
    updated = tr_data["updated"]
    all_tr_urls = [
        f"{SITE}/tr/",
        f"{SITE}/tr/guides/builds/",
        f"{SITE}/tr/guides/builds/fox-best-build/",
        f"{SITE}/tr/guides/builds/cl4nk-best-build/",
        f"{SITE}/tr/guides/builds/noelle-best-build",
        f"{SITE}/tr/guides/characters/fox-kitsune-guide",
        f"{SITE}/tr/leaderboard/",
    ]
    changed = False
    for u in all_tr_urls:
        prev = dates.get(u)
        if not prev or prev < updated:
            dates[u] = updated
            changed = True
    if not changed:
        return False
    out = (json.dumps(dates, ensure_ascii=False, indent=2) + "\n").encode("utf-8").replace(b"\n", eol)
    fp.write_bytes(out)
    return True


def _insert_in_place_after_tr(lst: list[str], new_items: list[str]) -> bool:
    changed = False
    tr_indices = [i for i, v in enumerate(lst) if isinstance(v, str) and v.startswith("tr/")]
    insert_at = (tr_indices[-1] + 1) if tr_indices else len(lst)
    for item in new_items:
        if item not in lst:
            lst.insert(insert_at, item)
            insert_at += 1
            changed = True
    return changed


def sync_integrations(root: Path, tr_data: dict, js_hash: str) -> bool:
    fp = root / "config/integrations.json"
    raw = fp.read_bytes()
    eol = b"\r\n" if b"\r\n" in raw else b"\n"
    cfg = json.loads(raw.decode("utf-8"))

    new_html_rels = [g["relPath"] for g in tr_data["singleEntityGuides"]]
    changed = False

    for rule in cfg.get("integrations", []):
        if rule.get("id") in ("nitropay-stub", "nitropay-loader", "nitropay-units"):
            if rule.get("enabled") is not True:
                raise RuntimeError(f"Expected enabled rule {rule.get('id')}")
            if _insert_in_place_after_tr(rule["include"], new_html_rels):
                changed = True

    expected_src = f"/{JS_REL}?v={js_hash}"
    filter_rule = next((r for r in cfg["integrations"] if r.get("id") == "tr-builds-filter"), None)
    desired_rule = {
        "id": "tr-builds-filter",
        "kind": "functional",
        "enabled": True,
        "authorization": "2027-01-02 TR-BUQUAN pure client-side Turkish build filter & zero-storage URL sharing for tr/guides/builds/index.html only.",
        "include": ["tr/guides/builds/index.html"],
        "exclude": [],
        "checks": [
            {
                "tag": "script",
                "attrs": {"src": expected_src},
                "boolean_attrs": ["defer"],
                "location": "body",
                "count": 1,
            }
        ],
    }
    if filter_rule is None:
        cfg["integrations"].append(desired_rule)
        changed = True
    elif filter_rule != desired_rule:
        idx = cfg["integrations"].index(filter_rule)
        cfg["integrations"][idx] = desired_rule
        changed = True

    if changed:
        updated = tr_data["updated"]
        prev_date = str(cfg.get("review_date") or "")
        if not prev_date or prev_date < updated:
            cfg["review_date"] = updated
        prev_ref = str(cfg.get("change_reference") or "")
        m_ref = re.match(r"^(\d{4}-\d{2}-\d{2})\b", prev_ref)
        prev_ref_date = m_ref.group(1) if m_ref else ""
        if not prev_ref_date or prev_ref_date < updated:
            cfg["change_reference"] = f"{updated} TR-BUQUAN fox & cl4nk builds + param tool linkage"

    if not changed:
        return False
    out = (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").encode("utf-8").replace(b"\n", eol)
    fp.write_bytes(out)
    return True


def build_all(root: Path, check_only: bool = False) -> list[str]:
    tr_data, builder_data, by_id = load_sources(root)
    css_hash = asset_hash(root, CSS_REL)
    js_hash = asset_hash(root, JS_REL)

    outputs: dict[Path, tuple[str, bool]] = {}
    for guide in tr_data["singleEntityGuides"]:
        outputs[root / guide["relPath"]] = (render_single_entity_page(root, tr_data, by_id, guide, css_hash), True)

    outputs[root / "tr/index.html"] = (patch_tr_home(root, tr_data, by_id, css_hash), False)
    outputs[root / "tr/guides/builds/index.html"] = (patch_tr_builds_hub(root, tr_data, builder_data, by_id, css_hash, js_hash), False)
    outputs[root / "tr/guides/builds/noelle-best-build.html"] = (patch_tr_noelle(root, css_hash), False)
    outputs[root / "tr/guides/characters/fox-kitsune-guide.html"] = (patch_tr_fox_character(root, css_hash), False)
    outputs[root / "tr/leaderboard/index.html"] = (patch_tr_leaderboard(root, css_hash), False)

    drifted = []
    for fp, (content, strip_flag) in outputs.items():
        if check_only:
            cur = fp.read_text(encoding="utf-8") if fp.exists() else ""
            if cur.replace("\r\n", "\n").rstrip() != content.replace("\r\n", "\n").rstrip():
                drifted.append(fp.relative_to(root).as_posix())
        else:
            if write_preserving_eol(fp, content, strip_trailing=strip_flag):
                drifted.append(fp.relative_to(root).as_posix())

    if check_only:
        # Also verify shared registries are already in sync (no missing entries)
        tr_urls = [g["url"] for g in tr_data["singleEntityGuides"]]
        sm_txt = (root / "sitemap.xml").read_text(encoding="utf-8")
        pl_txt = (root / "pages_list.txt").read_text(encoding="utf-8")
        cd_obj = json.loads((root / "data/content-dates.json").read_text(encoding="utf-8"))
        ig_obj = json.loads((root / "config/integrations.json").read_text(encoding="utf-8"))
        for u in tr_urls:
            if f"<loc>{u}</loc>" not in sm_txt:
                drifted.append("sitemap.xml")
            if u not in pl_txt.splitlines():
                drifted.append("pages_list.txt")
            if u not in cd_obj:
                drifted.append("data/content-dates.json")
        filter_rule = next((r for r in ig_obj.get("integrations", []) if r.get("id") == "tr-builds-filter"), None)
        if not filter_rule or filter_rule["checks"][0]["attrs"]["src"] != f"/{JS_REL}?v={js_hash}":
            drifted.append("config/integrations.json")
        drifted = sorted(set(drifted))
    else:
        for fn, label in (
            (lambda: sync_sitemap(root, tr_data), "sitemap.xml"),
            (lambda: sync_pages_list(root, tr_data), "pages_list.txt"),
            (lambda: sync_content_dates(root, tr_data), "data/content-dates.json"),
            (lambda: sync_integrations(root, tr_data, js_hash), "config/integrations.json"),
        ):
            if fn():
                drifted.append(label)
    return drifted


def run_self_test(root: Path) -> None:
    tr_data, builder_data, by_id = load_sources(root)
    css_hash = asset_hash(root, CSS_REL)
    js_hash = asset_hash(root, JS_REL)

    # 1. Single-entity guide section assertions
    for guide in tr_data["singleEntityGuides"]:
        doc = render_single_entity_page(root, tr_data, by_id, guide, css_hash)
        if 'data-format="build"' not in doc:
            raise RuntimeError(f"Missing data-format=build on {guide['slug']}")
        if 'class="loadout"' not in doc:
            raise RuntimeError(f"Missing .loadout card on {guide['slug']}")
        if f'?character={guide["id"]}' not in doc:
            raise RuntimeError(f"Missing ?character={guide['id']} tool link on {guide['slug']}")
        if '<section id="faq"' not in doc:
            raise RuntimeError(f"Missing #faq container on {guide['slug']}")
        # Verify JSON-LD parses cleanly and matches visible FAQ count
        ld_blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', doc, re.S)
        faq_obj = next((json.loads(b) for b in ld_blocks if '"FAQPage"' in b), None)
        if not faq_obj or len(faq_obj["mainEntity"]) != len(guide["faqs"]):
            raise RuntimeError(f"FAQPage JSON-LD mismatch on {guide['slug']}")
        if doc.count("<details>") != len(guide["faqs"]):
            raise RuntimeError(f"Visible FAQ details count mismatch on {guide['slug']}")
        # Ensure minimum icons >= 15
        imgs = re.findall(r"<img\b", doc)
        if len(imgs) < 15:
            raise RuntimeError(f"Too few real game icons on {guide['slug']}: {len(imgs)}")

    # 2. Workbench minus-1 mutation assertion (single source of truth)
    wb_full = render_tr_builds_workbench(root, tr_data, builder_data, by_id)
    n_full = len(builder_data["characters"])
    if f"{n_full} / {n_full} karakter dizilimi" not in wb_full:
        raise RuntimeError("Workbench initial count mismatch")
    if wb_full.count('data-tr-card="1"') != n_full:
        raise RuntimeError("Workbench card count mismatch")

    mutated = copy.deepcopy(builder_data)
    mutated["characters"] = mutated["characters"][:-1]
    wb_mut = render_tr_builds_workbench(root, tr_data, mutated, by_id)
    if f"{n_full - 1} / {n_full - 1} karakter dizilimi" not in wb_mut:
        raise RuntimeError("Minus-1 mutation failed on workbench counter")
    if wb_mut.count('data-tr-card="1"') != n_full - 1:
        raise RuntimeError("Minus-1 mutation failed on workbench cards")

    # 3. Legacy page patching assertions (in-memory)
    home_doc = patch_tr_home(root, tr_data, by_id, css_hash)
    for required in (
        "21 Playable Characters",
        "all 21 playable characters",
        "all 21 character rankings",
        "Each of the 30 weapons",
        "85 Items &amp; Synergies",
        "/tr/guides/builds/fox-best-build/",
        "/tr/guides/builds/cl4nk-best-build/",
        "/guides/builds/builder/?character=fox",
        "/guides/stats/luck-explained/?preset=fox-early",
    ):
        if required not in home_doc:
            raise RuntimeError(f"Missing required token in tr/index.html: {required}")

    noelle_doc = patch_tr_noelle(root, css_hash)
    if "?character=noelle" not in noelle_doc or '<section id="faq"' not in noelle_doc:
        raise RuntimeError("Noelle patch missing param link or #faq id")
    if "What is the best weapon for Noelle?" in noelle_doc:
        raise RuntimeError("Stale English FAQPage JSON-LD survived in Noelle page")

    fox_char_doc = patch_tr_fox_character(root, css_hash)
    if "/tr/guides/builds/fox-best-build/" not in fox_char_doc or "?preset=fox-early" not in fox_char_doc:
        raise RuntimeError("Fox character guide missing build/calculator links")

    lb_doc = patch_tr_leaderboard(root, css_hash)
    if "/guides/builds/builder/?character=dicehead" not in lb_doc:
        raise RuntimeError("Leaderboard patch missing builder param link")

    builds_doc = patch_tr_builds_hub(root, tr_data, builder_data, by_id, css_hash, js_hash)
    if f"/{JS_REL}?v={js_hash}" not in builds_doc:
        raise RuntimeError("Builds hub missing hashed tr-builds-filter.js")

    print(f"SELF_TEST_PASS: 2 single-entity guides + 5 patched /tr/ pages + minus-1 mutation ({n_full}->{n_full - 1}) verified.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Megabonk /tr/ section.")
    parser.add_argument("--self-test", action="store_true", help="Run in-memory assertions and mutation checks.")
    parser.add_argument("--check", action="store_true", help="Verify generated outputs match disk without writing.")
    args = parser.parse_args()

    if args.self_test:
        run_self_test(ROOT)
        return 0

    drifted = build_all(ROOT, check_only=args.check)
    if args.check:
        if drifted:
            print("CHECK_FAIL: drifted files:", ", ".join(drifted))
            return 1
        print("CHECK_PASS: all /tr/ generated files match source.")
        return 0

    print(f"BUILD_TR_OK: updated {len(drifted)} files" + (f" ({', '.join(drifted)})" if drifted else " (no changes)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
