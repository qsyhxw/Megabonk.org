"""December 26, 2026 PokeBonk Korean & App completion (PB-BUQUAN-1226-R2, v0.11.50 / build my3fvmwl):
- CREATE /pokebonk/ko/ (Korean Guide Hub for 포켓봉크 / 포켓퐁크 / 포켓몽크 / 포켓본크, 1:1 hreflang with /pokebonk/)
- CREATE /pokebonk/ko/tier-list/ (Korean 138 League partner Tier List with region filter & official KO roles/passives)
- CREATE /pokebonk/ko/builds/ (Korean 48 S/A copyable builds & move fusions with official KO fusion/passive/item strings)
- UPDATE /pokebonk/ko/beginners-guide/ (Preserve TDK/H1/canonical per 00 §5A; upgrade body to v0.11.50, Lab, Apps, FAQ & KO cross-links)
- UPDATE /pokebonk/mobile/ (Preserve TDK/H1/canonical per 00 §5A; update #install-apps to Desktop App 1.5.0 / Android 1.0.1 & Poke Bonk app wording)
- Cross-link /pokebonk/tier-list/, /pokebonk/builds/ & /pokebonk/beginners-guide/ to their Korean counterparts.
"""
from html import escape as e
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
DATE_KO = '2026년 12월 26일'
VERSION = 'v0.11.50'
PORTRAIT = '/assets/pokebonk/portraits/{:03d}.png'
TYPE_COLOR = {
    'normal': '#9a9a7a', 'fire': '#e8733a', 'water': '#4a8fe0', 'grass': '#5aa84a', 'electric': '#e6b927',
    'ice': '#6cc3d0', 'fighting': '#b3413b', 'poison': '#9a4fa0', 'ground': '#c8a25a', 'flying': '#8a9be8',
    'psychic': '#e8578a', 'bug': '#94a52a', 'rock': '#ad9a4a', 'ghost': '#6a5a9a', 'dragon': '#6a4fe0',
    'dark': '#6a5848', 'steel': '#9aa2b0', 'fairy': '#e08ac8', 'status': '#8a8a8a',
}
TIER_LABEL_KO = {'S': '최상위', 'A': '강력', 'B': '무난', 'C': '상황별'}
CLASS_KO = {'special': '특수', 'physical': '물리', 'status': '변화'}
CREDIT_NOTE_KO = (
    '<p class="credit-note" id="portrait-credits">'
    'Pokémon images and names belong to Nintendo, Creatures Inc. and GAME FREAK Inc.; '
    'shown for identification. <a href="/pokebonk/contact/">Rights contact</a>.</p>'
)


def _load(name):
    return json.loads((ROOT / 'data' / name).read_text(encoding='utf8'))


def _slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower().replace('♀', 'f').replace('♂', 'm')).strip('-')


def _replace_once(html, old, new, label):
    if old not in html:
        raise RuntimeError(f'Missing expected patch target [{label}]: {old[:120]!r}')
    return html.replace(old, new, 1)


def _sub_once(pattern, repl, html, label, flags=0):
    out, count = re.subn(pattern, repl, html, count=1, flags=flags)
    if count < 1:
        raise RuntimeError(f'Regex patch target not matched [{label}]: {pattern!r}')
    return out


def _set_format(html, fmt):
    if 'data-format=' in html:
        return re.sub(r'data-format="[^"]*"', f'data-format="{fmt}"', html, count=1)
    return _replace_once(html, '<body ', f'<body data-format="{fmt}" ', f'set-format-{fmt}')


def _finalize_ko_page(page, og_img_path, fmt, meta_text):
    page['html'] = _sub_once(r'<figure>.*?</figure>', '', page['html'], f'strip-default-figure-{fmt}', flags=re.S)
    page['html'] = _replace_once(
        page['html'],
        'https://megabonk.org/assets/pokebonk/forest-1280.webp',
        f'https://megabonk.org{og_img_path}',
        f'og-image-{fmt}',
    )
    page['html'] = _sub_once(
        r'<p class="meta">.*?</p>',
        f'<p class="meta">{e(meta_text)}</p>',
        page['html'],
        f'meta-line-{fmt}',
        flags=re.S,
    )
    page['html'] = _set_format(page['html'], fmt)
    if 'id="portrait-credits"' not in page['html']:
        page['html'] = _replace_once(page['html'], '</main>', CREDIT_NOTE_KO + '</main>', f'credit-{fmt}')


def _type_chip_ko(t, types_ko):
    label = types_ko.get(t, t.title())
    return f'<span class="type-chip" style="--tc:{TYPE_COLOR.get(t, "#888")}">{e(label)}</span>'


def _faq_html(items):
    return ''.join(
        f'<details class="pb-faq"><summary>{e(q)}</summary><p>{e(a)}</p></details>'
        for q, a in items
    )


def _ko_name(pid, en_name, g):
    return g['pokemon'].get(str(pid), en_name)


def _ko_tier_grid(tier_data, built_names, g):
    rows = tier_data['rows']
    kanto_n = sum(1 for r in rows if r.get('region', 'kanto') == 'kanto')
    johto_n = sum(1 for r in rows if r.get('region') == 'johto')
    groups = []
    for tier in ('S', 'A', 'B', 'C'):
        members = [r for r in rows if r.get('tier') == tier]
        cells = ''.join(
            f'<a class="tier-cell" data-region="{r.get("region", "kanto")}" '
            f'href="{("/pokebonk/ko/builds/#build-" + _slug(r["name"])) if r["name"] in built_names else "/pokebonk/pokemon/"}" '
            f'title="{e(_ko_name(r["id"], r["name"], g))} ({e(r["name"])})">'
            f'<img src="{PORTRAIT.format(r["id"])}" width="56" height="56" alt="" loading="lazy" decoding="async">'
            f'<span>{e(_ko_name(r["id"], r["name"], g))}</span></a>'
            for r in members
        )
        groups.append(
            f'<div class="tier-row tier-{tier}"><div class="tier-label"><strong>{tier}</strong>'
            f'<small>{TIER_LABEL_KO[tier]}</small></div><div class="tier-cells">{cells}</div></div>'
        )
    return (
        '<section class="tier-grid" id="tier-grid" aria-label="포켓봉크 티어표">'
        f'<p class="tier-note">전체 {len(rows)}종 리그 파트너 · 시즌 3 기반 커뮤니티 종합 순위 · v0.11.50 호환 · '
        'S·A티어 아이콘을 클릭하면 한국어 추천 빌드로 바로 이동합니다. '
        '(꼬부기·꼬렛·콘팡·디그다·뮤츠는 v0.10.11 밸런스 변경 반영 전 기준이며, 시즌 5 호연 신규 파트너는 별도 집계 예정입니다.)</p>'
        '<fieldset class="tier-filter"><legend class="sr-only">지역 필터</legend>'
        f'<input type="radio" name="tier-region" id="tr-all" checked><label for="tr-all">전체 ({len(rows)})</label>'
        f'<input type="radio" name="tier-region" id="tr-kanto"><label for="tr-kanto">관동 ({kanto_n})</label>'
        f'<input type="radio" name="tier-region" id="tr-johto"><label for="tr-johto">성도 ({johto_n})</label></fieldset>'
        + ''.join(groups)
        + '</section>'
    )


def _ko_build_tile(x, g):
    kname = _ko_name(x['id'], x['name'], g)
    types_ko = g['types']
    moves_ko = g['moves']
    items_ko = g['items']
    vits_ko = g['vitamins']
    fusions_ko = g['fusions']
    passives_ko = g['passives']
    pdescs_ko = g['passive_descs']

    move_items = []
    for m in x['moves']:
        mk = moves_ko.get(m['name'])
        label = f'{mk} ({m["name"]})' if mk and mk != m['name'] else m['name']
        move_items.append(
            f'<li class="{"fuse" if m["fusion"] else ""}">{_type_chip_ko(m["type"], types_ko)}{e(label)}</li>'
        )
    moves_html = ''.join(move_items)

    item_detail = ''.join(
        f'<li><strong>{e(items_ko[i["name"]]["ko"])} ({e(i["name"])})</strong> '
        f'<span>{e(items_ko[i["name"]]["desc"])}</span></li>'
        for i in x['items']
    )
    items_inline = ' · '.join(e(items_ko[i['name']]['ko']) for i in x['items'])
    vits_inline = ', '.join(f'{vits_ko.get(v, v)} ({v})' for v in x['vitamins'])

    fusion_html = ''
    if x.get('fusion'):
        fn_en = x['fusion']['name']
        fn_ko = fusions_ko.get(fn_en, fn_en)
        fusion_html = f'<p class="tile-fusion">전용 융합: <strong>{e(fn_ko)}</strong> ({e(fn_en)})</p>'

    pname_en = x['passive']['name']
    pname_ko = passives_ko.get(pname_en, pname_en)
    pdesc_ko = pdescs_ko.get(x['passive']['desc'], x['passive']['desc'])
    cls_label = f'{CLASS_KO.get(x["class"], x["class"])} · {types_ko.get(x["main_type"], x["main_type"])}'

    return (
        f'<article class="build-tile tier-{x["tier"]}" id="build-{_slug(x["name"])}">'
        f'<header><img src="{PORTRAIT.format(x["id"])}" width="56" height="56" alt="" loading="lazy" decoding="async">'
        f'<div><h3>{e(kname)} <small style="font-weight:600;opacity:.75">{e(x["name"])}</small></h3>'
        f'<p><span class="tier-badge tier-{x["tier"]}">{x["tier"]}</span>'
        f'{"".join(_type_chip_ko(t, types_ko) for t in x["types"])}'
        f'<span class="cls">{e(cls_label)}</span></p></div></header>'
        f'<ol class="tile-moves">{moves_html}</ol>{fusion_html}'
        f'<p class="tile-items">{items_inline}</p>'
        f'<details><summary>아이템 효과·비타민·패시브 보기</summary>'
        f'<ul class="tile-detail">{item_detail}</ul>'
        f'<p><strong>비타민:</strong> {e(vits_inline)}</p>'
        f'<p><strong>패시브 · {e(pname_ko)}:</strong> {e(pdesc_ko)}</p>'
        f'</details></article>'
    )


def _ko_builds_block(loadouts_data, g):
    loads = loadouts_data['loadouts']
    s_list = [x for x in loads if x['tier'] == 'S']
    a_list = [x for x in loads if x['tier'] == 'A']
    return (
        '<section class="loadouts" id="best-builds" aria-label="포켓봉크 추천 빌드">'
        '<p class="tier-note">기술 4개를 순서대로 채우고 <span class="fuse-key">굵게 표시된 융합 재료 2개</span>를 우선 레벨업한 뒤 '
        '빌의 기계(Bill’s Machine)에서 전용 융합 기술을 완성하세요. 아래 아이템·비타민은 등장 시 우선 선택합니다.</p>'
        f'<h2 class="loadout-h2">S티어 추천 빌드 ({len(s_list)}종)</h2>'
        '<div class="build-grid">' + ''.join(_ko_build_tile(x, g) for x in s_list) + '</div>'
        f'<h2 class="loadout-h2">A티어 추천 빌드 ({len(a_list)}종)</h2>'
        '<div class="build-grid">' + ''.join(_ko_build_tile(x, g) for x in a_list) + '</div>'
        '</section>'
    )


def apply_ko_buquan(ctx):
    P, pages, article, table, section, ext = (
        ctx['P'], ctx['PAGES'], ctx['article'], ctx['table'], ctx['section'], ctx['ext']
    )
    old_date, old_ver = ctx['DATE'], ctx['VERSION']
    ctx['DATE'], ctx['VERSION'] = DATE_KO, VERSION

    tier_data = _load('pokebonk-consensus-tier.json')
    loadouts_data = _load('pokebonk-loadouts.json')
    g = _load('pokebonk-ko-glossary.json')

    rows = tier_data['rows']
    loads = loadouts_data['loadouts']
    built_names = {x['name'] for x in loads}
    s_rows = [r for r in rows if r['tier'] == 'S']
    a_rows = [r for r in rows if r['tier'] == 'A']

    # =========================================================================
    # 1. CREATE /pokebonk/ko/ (Korean Guide Hub — 포켓봉크 / 포켓퐁크 / 포켓몽크 / 포켓본크)
    # =========================================================================
    ko_hub_cards = [
        (150, '티어표 (전체 138종)', '관동·성도 S~C 등급 보드와 목적별 추천', '/pokebonk/ko/tier-list/'),
        (251, '추천 빌드 (48종)', 'S·A티어 기술 순서·융합·아이템 바로 복사', '/pokebonk/ko/builds/'),
        (25, '초보자 공략·조작', '게스트 시작·스타터·조작키·저장 문제 해결', '/pokebonk/ko/beginners-guide/'),
        (133, '바로 플레이 (Play)', '브라우저 내 실행 창과 pokebonk.com 원작 입구', '/pokebonk/play/'),
        (81, '연구소(Lab) 계산기', '27종 영구 강화 비용과 친밀도·Big Bag 우선순위', '/pokebonk/lab/'),
        (151, '전설·환상 21종 해금', '관동 5·성도 6·호연 10 전설 조건 전체 표', '/pokebonk/legendaries/'),
    ]
    ko_cards_html = (
        '<section id="quick-guides" data-hub-entries aria-label="포켓봉크 핵심 한국어 가이드" style="margin:6px 0 22px">'
        '<h2 style="margin-top:0">핵심 한국어 가이드 바로가기</h2>'
        '<div class="pb-actions" style="margin:0 0 16px">'
        '<a class="pb-btn pb-btn-red" href="/pokebonk/play/" style="text-decoration:none"><span aria-hidden="true">▶</span> 바로 플레이</a>'
        '<a class="pb-btn pb-btn-light" href="https://pokebonk.com/?lang=ko" target="_blank" rel="noopener noreferrer" style="text-decoration:none;border:2px solid #182d42">pokebonk.com 원작 ↗</a>'
        '</div>'
        '<nav class="pb-cards" aria-label="포켓봉크 핵심 한국어 가이드" style="margin-top:0;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))">'
        + ''.join(
            f'<a class="pb-card" href="{href}" style="text-decoration:none">'
            f'<span class="pb-card-icon"><img src="{PORTRAIT.format(pid)}" width="56" height="56" alt="" decoding="async"></span>'
            f'<span class="pb-card-text"><strong>{e(title)}</strong><small>{e(blurb)}</small></span></a>'
            for pid, title, blurb, href in ko_hub_cards
        )
        + '</nav></section>'
    )

    top3 = [x for x in loads if x['tier'] == 'S'][:3]
    top3_cards = ''.join(
        f'<a class="pb-build" href="/pokebonk/ko/builds/#build-{_slug(x["name"])}" style="text-decoration:none">'
        f'<img src="{PORTRAIT.format(x["id"])}" width="72" height="72" alt="" decoding="async">'
        f'<span><b class="pb-tier">S</b><strong>{e(_ko_name(x["id"], x["name"], g))} ({e(x["name"])})</strong>'
        f'<small>{e(" · ".join(g["moves"].get(m["name"], m["name"]) for m in x["moves"]))}</small>'
        f'<small class="pb-fuse">{e(g["fusions"].get(x["fusion"]["name"], x["fusion"]["name"])) if x.get("fusion") else ""}'
        f'{" · " if x.get("fusion") else ""}{e(g["items"][x["items"][0]["name"]]["ko"])}</small></span></a>'
        for x in top3
    )

    ko_season5_table = table(
        ['시스템 (v0.11.50)', '핵심 규칙 요약', '상세 데이터 (영문)'],
        [
            ('호연 386 도감 & 시즌 5', '관동·성도에 이어 호연 3세대 파트너, 4개 신규 맵, 키우미집(포핀), 메가/맥스 랭크 및 대전 토너먼트 추가', '<a href="/pokebonk/season-5/">Season 5 가이드 →</a>'),
            ('가방(Bag) & Big Bag', '출격 전 1회용 부스트 9종 중 최대 2개 장착(연구소 Big Bag 4,000 별의모래 해금 시 3개). 일일 상점 구매마다 +50% 가격 상승', '<a href="/pokebonk/bag/">Bag 9종 표 →</a>'),
            ('붕괴(Collapse) & 귀환 포털', '서바이벌 60:00부터 최대 HP 비율 지속 피해(90:00 회복 0%) 시작. 40:00부터 5분마다 열리는 귀환 포털로 탈출 시 별의모래 +50%', '<a href="/pokebonk/collapse/">Collapse 공식 →</a>'),
            ('연장전(Overtime) & 인장', '클래식 성소 보스 격파 후 재점화된 제단에서 시작(기본 6라운드×30초, 최대 24라운드). 도전의 인장 1개당 배율 +0.1·별의모래 +15', '<a href="/pokebonk/overtime/">Overtime 가이드 →</a>'),
            ('전설·환상 21종 해금', '관동 5·성도 6·호연 10 전설의 선행 조건(예: 뮤는 관동 78종, 뮤츠는 60종+삼새+바위사막 어려움)을 채운 뒤 성소에서 약화시키면 자동 합류', '<a href="/pokebonk/legendaries/">전설 21종 표 →</a>'),
            ('포켓디펜스 & v0.11.50 수정', '딜리버드의 크리스마스 타워 디펜스 진행. v0.11.50에서 방울탑 칠색조의 종 판정, 포켓디펜스 곡사 공격, iPhone/iPad 리그 메모리 누수 수정', '<a href="/pokebonk/updates/">패치 노트 →</a>'),
        ],
    )

    ko_lab_table = table(
        ['우선순위', '연구소(Lab) 업그레이드', '비용 / 단계', '먼저 올리는 이유'],
        [
            ('1순위', '4번째 기술 슬롯 (4th Move Slot)', '1,275 별의모래 (1단계)', '전용 융합 재료 2개와 주력 화력을 동시에 굴리는 핵심 기반'),
            ('2순위', '4번째 레벨업 선택지 (4th Choice)', '2,550 별의모래 (1단계)', '원하는 기술·아이템이 뜰 확률을 크게 올려 빌드 완성 안정화'),
            ('3순위', '경험치·행운·리롤/금지(Banish)', '초중반 단계별 투자', '성장과 전설 등급 업그레이드·이로치 확률(행운)을 동시에 확보'),
            ('4순위', 'Big Bag (가방 3번째 슬롯)', '4,000 별의모래 (1단계)', '출격 전 가방 소모품 슬롯을 2칸에서 3칸으로 확장'),
            ('5순위', '친밀도(Affinity) · 지명 수배(Wanted) · 하얀 비드로', '친밀도 18단계 / 수배 3단계 / 비드로 5단계', '시즌 5 신규 영구 성장 및 특정 파트너·뮤 도감 파밍 가속'),
        ],
    )

    ko_platform_table = table(
        ['기기 / 플랫폼', '공식 실행·설치 경로 (v0.11.50)', '참고 사항'],
        [
            ('Windows / macOS / Linux', 'pokebonk.com 브라우저 바로 실행 또는 게임 메뉴 <strong>앱(App)</strong>에서 공식 데스크톱 앱(v1.5.0) 설치', '데스크톱 앱은 디스플레이 설정(V-Sync·모니터 선택) 지원, 오프라인 불가'),
            ('Android (7.0+)', '모바일 Chrome 브라우저 실행 또는 pokebonk.com 메뉴의 공식 Android 앱(v1.0.1) 설치', '외부 사이트의 비공식 Mod APK·핵 앱은 Anticheat 2.0 정지 위험'),
            ('iPhone / iPad (iOS)', 'Safari / Chrome 브라우저로 pokebonk.com 접속 (App Store 앱 없음)', 'v0.11.50에서 리그 메모리 최적화 적용; 홈 화면 추가 단축 아이콘 가능'),
            ('컨트롤러 / 스팀덱', 'Xbox·PlayStation·Switch 패드 기본 인식 (설정 → 조작에서 키 변경)', '스팀덱은 공식 Linux 앱 또는 브라우저 경로 권장 (<a href="/pokebonk/controller/">패드 키맵 →</a>)'),
        ],
    )

    ko_hub_faq = [
        (
            '포켓봉크(포케봉크)는 어디서 무료로 플레이하나요?',
            '공식 사이트 pokebonk.com/?lang=ko 를 열면 설치 없이 브라우저에서 게스트로 바로 무료 플레이할 수 있습니다. PC(Windows·macOS·Linux)와 Android 공식 앱도 게임 화면의 앱 메뉴에서 무료로 내려받을 수 있습니다.',
        ),
        (
            '포켓봉크와 포케봉크·포켓퐁크는 같은 게임인가요?',
            '네, 모두 개발자 Charcher가 만든 무료 3D 포켓몬 팬 서바이버 게임 PokeBonk를 부르는 한글 검색 표기입니다. 유료 Steam 게임 Megabonk나 2D 게임 PokéSurvivor와는 별개의 게임입니다.',
        ),
        (
            '포켓봉크 티어표에서 지금 가장 강한 포켓몬은 누구인가요?',
            '시즌 3 기준 전체 138종 중 세레비, 치코리타, 헤라크로스, 칠색조, 라이코, 스이쿤, 프리져, 이상해씨 등 14종이 S티어에 올라 있습니다. 초보자는 회복 패시브가 있는 이상해씨나 치코리타, 골드 파밍은 나옹으로 시작하는 것이 안정적입니다.',
        ),
        (
            '포켓봉크 쿠폰 코드나 무료 기프트 코드가 있나요?',
            'v0.11.50 기준 무료 보상용 프로모션 코드 입력창은 없습니다. 대신 Builds → 빌드 코드(Import code)에 PBB1…로 시작하는 빌드 코드를 붙여넣거나 Rental 탭에서 상위 트레이너 빌드를 복사할 수 있습니다.',
        ),
        (
            '포켓봉크 연구소(Lab)는 무엇부터 업그레이드해야 하나요?',
            '4번째 기술 슬롯(1,275 별의모래)과 4번째 선택지(2,550 별의모래)를 최우선으로 해금한 뒤, 경험치·행운·리롤과 Big Bag(4,000), 시즌 5 친밀도(18단계)·지명 수배·하얀 비드로 순서로 올리는 것이 효율적입니다.',
        ),
        (
            '포켓봉크는 오프라인 플레이나 iOS 앱을 지원하나요?',
            '아니요. 브라우저와 공식 PC·안드로이드 앱 모두 세션 저장과 리더보드 연동을 위해 인터넷 연결이 필요합니다. iPhone과 iPad는 App Store 앱이 없으므로 Safari 브라우저로 접속하세요.',
        ),
    ]

    ko_hub_img = (
        '<figure class="game-image">'
        '<a href="/assets/pokebonk/main-first/entry-1280.webp" target="_blank" rel="noopener" aria-label="원본 이미지 열기">'
        '<img src="/assets/pokebonk/main-first/entry-1280.webp" width="1280" height="889" '
        'alt="포켓봉크 pokebonk.com 게스트 입장 및 계정 로그인 시작 화면" loading="eager">'
        '</a></figure>'
    )

    article(
        'ko',
        '포켓봉크 공략 위키: 티어표·빌드·연구소·다운로드',
        '포켓봉크 (PokeBonk) 한국어 공략 위키',
        '포켓봉크(PokeBonk) 한국어 공략 위키: 시즌 5 v0.11.50 기준 전체 138종 티어표, S·A티어 48종 추천 빌드, 연구소 우선순위, 공식 PC·안드로이드 앱 다운로드 및 전설 해금 정리.',
        '<strong>포켓봉크</strong>(포케봉크·포켓퐁크·포켓몽크로도 검색)는 '
        '<strong>pokebonk.com</strong>에서 설치 없이 무료로 즐기는 3D 포켓몬 서바이버 팬 게임입니다. '
        '아래에서 <strong>v0.11.50</strong> 기준 전체 138종 티어표, 바로 복사하는 48종 추천 빌드, 연구소(Lab) 우선순위와 공식 앱 설치 방법을 바로 확인하세요.',
        [
            (
                'top-builds-ko',
                '지금 가장 인기 있는 S티어 추천 빌드',
                '<p>기술 4개 해금 순서와 전용 융합, 핵심 아이템을 한눈에 보고 클릭해 상세 빌드를 확인하세요.</p>'
                f'<div class="pb-builds">{top3_cards}</div>'
                '<p class="pb-row-links"><a href="/pokebonk/ko/builds/">S·A티어 48종 전체 빌드 →</a> · '
                '<a href="/pokebonk/ko/tier-list/">전체 138종 티어표 →</a></p>',
            ),
            (
                'season5-v1150',
                '시즌 5 (v0.11.50) 핵심 시스템 & 최신 패치',
                '<p>2026년 12월 26일 기준 라이브 클라이언트는 <strong>시즌 5 v0.11.50</strong>입니다. '
                '최근 추가된 호연 도감, 가방(Bag), 붕괴(Collapse), 연장전(Overtime)과 전설 21종 규칙을 정리했습니다.</p>'
                + ko_season5_table
                + ko_hub_img,
            ),
            (
                'lab-priority',
                '연구소(Lab) 업그레이드 추천 순서',
                '<p>별의모래(Stardust)는 초기 효율이 압도적인 슬롯·선택지 해금에 먼저 투자하세요. '
                '전체 27종 정밀 비용 계산은 <a href="/pokebonk/lab/">연구소 계산기(영문)</a>에서 바로 시뮬레이션할 수 있습니다.</p>'
                + ko_lab_table,
            ),
            (
                'apps-platforms',
                '공식 앱 다운로드(PC·안드로이드) · iOS · 컨트롤러',
                '<p>포켓봉크는 브라우저 플레이가 기본이며, 공식 앱이 필요하다면 반드시 게임 내부 <strong>앱(App)</strong> 버튼에서만 받으세요. '
                '무단 수정된 핵/Mod APK는 Anticheat 2.0 정지 대상입니다(<a href="/pokebonk/cheats/">치트·연습장 규정 →</a>).</p>'
                + ko_platform_table,
            ),
            (
                'all-ko-guides',
                '한국어 가이드 & 영문 데이터베이스 바로가기',
                '<ul>'
                '<li><strong>한국어 핵심 공략 4종:</strong> <a href="/pokebonk/ko/tier-list/">전체 138종 티어표</a> · '
                '<a href="/pokebonk/ko/builds/">S·A티어 48종 추천 빌드 &amp; 융합</a> · '
                '<a href="/pokebonk/ko/beginners-guide/">초보자 시작·조작·저장 공략</a> · '
                '<a href="/pokebonk/play/">브라우저 바로 플레이</a></li>'
                '<li><strong>빌드·융합 심화 (영문):</strong> <a href="/pokebonk/move-fusions/">전체 기술 융합 레시피</a> · '
                '<a href="/pokebonk/items-vitamins/">아이템 126종 &amp; 비타민 상한</a> · '
                '<a href="/pokebonk/build-planner/">빌드 플래너</a> · '
                '<a href="/pokebonk/build-codes/">PBB1 빌드 코드</a> · '
                '<a href="/pokebonk/relics-rifts/">유물 62종 &amp; 균열</a></li>'
                '<li><strong>도감·보스·모드 (영문):</strong> <a href="/pokebonk/pokemon/">포켓몬 도감</a> · '
                '<a href="/pokebonk/evolution/">진화 레벨표</a> · '
                '<a href="/pokebonk/type-chart/">타입 상성 계산기</a> · '
                '<a href="/pokebonk/shiny/">이로치 확률 &amp; 천장</a> · '
                '<a href="/pokebonk/mewtwo/">뮤츠</a> · <a href="/pokebonk/mew/">뮤</a> · <a href="/pokebonk/moltres/">파이어</a></li>'
                '<li><strong>협동·오류 해결 (영문):</strong> <a href="/pokebonk/multiplayer/">2~4인 협동 멀티플레이</a> · '
                '<a href="/pokebonk/troubleshooting/">Retry 로딩·저장 오류 해결</a> · '
                '<a href="/pokebonk/megabonk-vs-pokebonk/">포켓봉크 vs 메가봉크 차이</a></li>'
                '</ul>',
            ),
            ('faq', '자주 묻는 질문 (FAQ)', _faq_html(ko_hub_faq)),
        ],
        [],
        [
            ('ko/tier-list/', '포켓봉크 티어표 (138종)'),
            ('ko/builds/', '포켓봉크 추천 빌드 (48종)'),
            ('ko/beginners-guide/', '포켓봉크 초보자 공략'),
            ('play/', '브라우저에서 바로 플레이'),
        ],
        lang='ko',
    )
    p_ko = pages[P + 'ko/']
    _finalize_ko_page(p_ko, '/assets/pokebonk/main-first/entry-1280.webp', 'other', f'Megabonk.org · 업데이트 {DATE_KO} · 시즌 5 {VERSION}')
    p_ko['html'] = _replace_once(
        p_ko['html'],
        '</head>',
        '<link rel="stylesheet" href="/assets/pokebonk/hub.css"></head>',
        'ko-hub-load-hub-css',
    )
    p_ko['html'] = _replace_once(
        p_ko['html'],
        '<article class="prose">',
        '<article class="prose">' + ko_cards_html,
        'ko-hub-insert-cards',
    )

    # =========================================================================
    # 2. CREATE /pokebonk/ko/tier-list/ (Korean 138 League Partner Tier List)
    # =========================================================================
    top_s_names = ', '.join(_ko_name(r['id'], r['name'], g) for r in s_rows[:6])
    ko_goal_table = table(
        ['플레이 목적', '추천 파트너', '선택 이유', '주의할 점'],
        [
            ('초보자 첫 클리어', '이상해씨 · 꼬부기 · 치코리타', '이상해씨와 치코리타는 자체 회복 패시브, 꼬부기는 방어력·보호막으로 실수를 버티기 쉬움', '화력이 부족해지면 타입 강화 아이템과 융합 기술을 우선 챙겨야 함'),
            ('별의모래·골드 파밍', '나옹 (Meowth) · 메타몽', '나옹은 골드/재화 수급 효율이 높아 초반 상점·비타민·업그레이드 해금 속도가 빠름', '직접 전투 내구가 약하므로 회복 아이템(먹다남은음식) 병행 권장'),
            ('서바이벌 60분 생존', '세레비 · 잠만보 · 치코리타 · 스이쿤', '세레비의 시간 되감기 회복과 높은 최대 HP·군중 제어로 40분 아포칼립스~60분 붕괴 구간을 견딤', '60:00 이후 붕괴 피해가 누적되므로 40분부터 열리는 귀환 포털(+50%) 타이밍 체크'),
            ('고난도(악몽)·보스 폭딜', '칠색조 · 라이코 · 헤라크로스 · 뮤츠 · 프리져', '전설 보너스(+10% 피해/HP/속도)와 강력한 광역 융합·얼티밋으로 보스와 물량을 빠르게 정리', '전설 파트너는 선행 리그 해금 조건 충족 필요 (<a href="/pokebonk/legendaries/">전설 21종 해금표 →</a>)'),
        ],
    )

    s_detail_rows = []
    for r in s_rows:
        kn = _ko_name(r['id'], r['name'], g)
        t_str = ' / '.join(g['types'].get(t, t) for t in r['types'])
        role_ko = g['roles'].get(r['role'], r['role'])
        pass_ko = g['passives'].get(r['passive'], r['passive'])
        reg_ko = '성도' if r.get('region') == 'johto' else '관동'
        build_link = f'<a href="/pokebonk/ko/builds/#build-{_slug(r["name"])}">빌드 보기 →</a>'
        s_detail_rows.append((f'<strong>{e(kn)}</strong> ({e(r["name"])})', f'{e(reg_ko)} · {e(t_str)}', e(role_ko), e(pass_ko), build_link))
    ko_s_table = table(['S티어 파트너', '지역 · 타입', '공식 역할', '공식 패시브', '추천 빌드'], s_detail_rows)

    a_detail_rows = []
    for r in a_rows:
        kn = _ko_name(r['id'], r['name'], g)
        t_str = ' / '.join(g['types'].get(t, t) for t in r['types'])
        pass_ko = g['passives'].get(r['passive'], r['passive'])
        reg_ko = '성도' if r.get('region') == 'johto' else '관동'
        build_link = f'<a href="/pokebonk/ko/builds/#build-{_slug(r["name"])}">빌드 →</a>'
        a_detail_rows.append((f'<strong>{e(kn)}</strong> ({e(r["name"])})', f'{e(reg_ko)} · {e(t_str)}', e(pass_ko), build_link))
    ko_a_table = table(['A티어 파트너 (34종)', '지역 · 타입', '공식 패시브', '추천 빌드'], a_detail_rows)

    ko_tier_faq = [
        (
            '포켓봉크 티어표는 어떤 기준으로 매겨졌나요?',
            '시즌 3 공개 티어 리스트(Lorepond 전체 138종)를 70%, 관동 79종의 시즌 2 3개 커뮤니티 합의 점수를 30% 반영해 S(14종)·A(34종)·B(50종)·C(40종)으로 분류했습니다.',
        ),
        (
            '포켓봉크 초보자 스타터 3종(이상해씨·파이리·꼬부기) 중 누가 가장 좋나요?',
            '티어표 기준 이상해씨(S티어)가 회복 패시브 덕분에 첫 클리어에 가장 안정적입니다. 파이리(A티어)는 불꽃 화력이 강하고, 꼬부기(B티어)는 방어·보호막으로 조작을 익히기 좋습니다.',
        ),
        (
            '시즌 5 호연 지방 포켓몬은 티어표에 포함되어 있나요?',
            '현재 138종 보드는 관동 79종과 성도 59종 기준입니다. v0.11.x 시즌 5에 추가된 호연 신규 파트너들은 다중 커뮤니티 평가 데이터가 확보되는 대로 반영할 예정입니다.',
        ),
        (
            '티어표에서 고른 포켓몬의 추천 기술과 아이템은 어디서 보나요?',
            '상단 티어 보드에서 S·A티어 포켓몬 아이콘을 클릭하면 한국어 추천 빌드 페이지의 해당 포켓몬 카드(기술 4개 순서·전용 융합·아이템·비타민)로 바로 이동합니다.',
        ),
    ]

    article(
        'ko/tier-list',
        '포켓봉크 티어표: 전체 138종 파트너 등급·스타터 추천',
        '포켓봉크 티어표 (전체 138종 파트너)',
        '포켓봉크(PokeBonk) 관동·성도 리그 파트너 전체 138종 티어표. S~C 등급별 아이콘 보드, 지역 필터, 초보자·파밍·서바이벌 목적별 추천과 빌드 링크를 한눈에 확인하세요.',
        f'포켓봉크 전체 138종 파트너 중 최상위 S티어는 <strong>{e(top_s_names)}</strong> 등 {len(s_rows)}종이며, '
        '초보자 첫 스타터는 <strong>이상해씨</strong>(회복)와 <strong>치코리타</strong>(방어·회복)가 가장 안정적입니다. '
        '아래 보드에서 관동·성도 지역 필터를 전환하고 아이콘을 눌러 한국어 빌드로 바로 이동하세요.',
        [
            (
                'goal-picks',
                '목적별 추천 파트너 (초보자·파밍·서바이벌·고난도)',
                '<p>단순 등급만 보기보다 지금 목표(첫 클리어·별의모래 파밍·60분 생존·악몽 보스)에 맞는 파트너를 고르면 훨씬 빠르게 성장할 수 있습니다.</p>'
                + ko_goal_table,
            ),
            (
                'tier-s-details',
                f'S티어 {len(s_rows)}종 상세 평가 (역할·패시브·빌드)',
                '<p>모든 역할과 패시브 명칭은 포켓봉크 v0.11.50 공식 한국어 클라이언트 표기를 따릅니다.</p>'
                + ko_s_table,
            ),
            (
                'tier-a-summary',
                f'A티어 {len(a_rows)}종 전체 목록 & 빌드 링크',
                '<p>A티어는 전용 융합과 핵심 아이템만 맞춰도 클래식 어려움~악몽 난이도를 충분히 돌파하는 주력군입니다.</p>'
                + ko_a_table,
            ),
            (
                'patch-notes',
                '버전·밸런스 참고 (v0.10.11 ~ v0.11.50)',
                '<ul>'
                '<li><strong>v0.10.11 변경 대상:</strong> 꼬부기, 꼬렛, 콘팡, 디그다, 뮤츠는 키트 조정이 있었으며 위 보드는 시즌 3 기준 점수를 유지하고 있습니다.</li>'
                '<li><strong>시즌 5 호연 확장:</strong> v0.11.26~v0.11.50에서 호연 386 도감과 신규 전설 10종이 추가되었습니다. 전설 해금 조건은 <a href="/pokebonk/legendaries/">전설 21종 표</a>, 호연 변경점은 <a href="/pokebonk/season-5/">시즌 5 가이드</a>를 참고하세요.</li>'
                '<li><strong>직접 조합 비교:</strong> 보유 중인 연구소(Lab) 레벨과 아이템을 반영한 계산은 <a href="/pokebonk/build-planner/">빌드 플래너</a>와 <a href="/pokebonk/pokemon/">포켓몬 도감</a>에서 확인할 수 있습니다.</li>'
                '</ul>',
            ),
            ('faq', '자주 묻는 질문 (FAQ)', _faq_html(ko_tier_faq)),
        ],
        [],
        [
            ('ko/builds/', '포켓봉크 S·A티어 48종 추천 빌드'),
            ('ko/', '포켓봉크 한국어 공략 위키'),
            ('ko/beginners-guide/', '초보자 시작·조작 공략'),
            ('tier-list/', 'English Tier List (138 Partners)'),
        ],
        lang='ko',
    )
    p_kt = pages[P + 'ko/tier-list/']
    _finalize_ko_page(p_kt, '/assets/pokebonk/portraits/150.png', 'tier', f'Megabonk.org · 업데이트 {DATE_KO} · 시즌 3 기준 / {VERSION} 호환')
    p_kt['html'] = _replace_once(
        p_kt['html'],
        '</header><div class="article-layout">',
        '</header>' + _ko_tier_grid(tier_data, built_names, g) + '<div class="article-layout">',
        'ko-tier-insert-grid',
    )

    # =========================================================================
    # 3. CREATE /pokebonk/ko/builds/ (Korean 48 S/A Copyable Builds & Fusions)
    # =========================================================================
    ko_phase_table = table(
        ['구간', '핵심 운영 목표', '구체적 행동 체크'],
        [
            ('초반 (0~5분)', '성장 스탯 확보 + 융합 재료 슬롯 보존', '경험치·행운·포케달러 비타민을 우선 확보하고, 파트너의 전용 융합 재료 기술 2개를 먼저 집어 슬롯 낭비를 막으세요.'),
            ('중반 (5~10분)', '전용 융합 완성 + 타입·분류 아이템 집중', '빌의 기계(Bill’s Machine)에서 굵게 표시된 융합 재료 2개를 합치고, 물리/특수(힘의머리띠·특수안경)와 주력 타입 아이템을 겹쳐 화력을 끌어올립니다.'),
            ('후반 · 연장전', '기술 압축(슬리프) + 군중 제어/생존 보강', '행운을 충분히 높인 뒤 슬리프(Hypno)로 약한 기술을 정리하고 전설 등급 업그레이드와 회복/방어 아이템(먹다남은음식·큰뿌리·돌격조끼)으로 버팁니다.'),
        ],
    )

    ko_alt_table = table(
        ['부족한 슬롯', '대체 아이템 추천', '감수해야 할 트레이드오프'],
        [
            ('주력 타입 강화 (×1.4)', '특수안경(+15% 특수) 또는 힘의머리띠(+15% 물리)', '타입 상태이상 +10% 보너스는 빠지지만 보조 기술까지 피해가 고르게 상승'),
            ('회복/생존 (먹다남은음식·큰뿌리)', '돌격조끼(+20 방어력, 추가 방어력 +25%) 또는 맥스업 비타민', '초당 자동 회복은 줄어드나 후반 탄막·엘리트 즉사 위험 완화'),
            ('전용 융합 재료 미등장', '리롤(F)·금지(Z)로 후보 풀 압축 후 일반 공용 융합 활용', '최대 고점은 소폭 낮아지지만 중반 웨이브 정리 공백 방지 (<a href="/pokebonk/move-fusions/">융합 레시피 →</a>)'),
        ],
    )

    ko_builds_faq = [
        (
            '포켓봉크에서 기술 융합은 어떻게 발동하나요?',
            '파트너별 굵게 표시된 융합 재료 기술 2개를 모두 보유하고 요구 조건을 채운 뒤, 필드 상점/이벤트의 빌의 기계(Bill’s Machine)에서 합치면 강력한 전용 융합 기술로 진화합니다.',
        ),
        (
            '빌드 코드(PBB1…)와 렌탈(Rental) 빌드는 어떻게 사용하나요?',
            '게임 메인 메뉴에서 Builds → Import code 를 열고 PBB1…로 시작하는 코드를 붙여넣으면 빌드가 즉시 불러와집니다. 코드가 없다면 Builds → Rental 탭에서 상위 랭커의 검증된 구성을 그대로 복사할 수 있습니다.',
        ),
        (
            '물리 빌드와 특수 빌드의 비타민·아이템 차이는 무엇인가요?',
            '물리 주력 파트너는 힘의머리띠(Muscle Band)와 타우린(Protein), 특수 주력 파트너는 특수안경(Wise Glasses)과 리보플라빈(Calcium)을 우선 선택하고, 방어 패시브가 없으면 맥스업(HP Up)을 추가합니다.',
        ),
        (
            '48종 외에 B·C티어나 호연 파트너 빌드는 어떻게 짜나요?',
            '영문 빌드 플래너(/pokebonk/build-planner/)에서 원하는 파트너의 기술 슬롯(3칸 vs 4칸), 아이템 중복 상한, 비타민과 보유 연구소 레벨을 직접 조합해 공유 링크로 저장할 수 있습니다.',
        ),
    ]

    article(
        'ko/builds',
        '포켓봉크 빌드 추천: S·A티어 48종 기술 융합·아이템',
        '포켓봉크 추천 빌드 (S·A티어 48종 & 융합 기술)',
        '포켓봉크(PokeBonk) S·A티어 48종 파트너별 바로 복사하는 추천 빌드. 기술 4개 해금 순서, 전용 융합 기술, 핵심 아이템·비타민과 공식 패시브 설명, PBB1 빌드 코드 적용법까지 정리.',
        f'포켓봉크 S·A티어 <strong>전체 {len(loads)}종</strong> 파트너의 바로 따라 하는 추천 빌드입니다. '
        '각 카드의 기술 4개를 순서대로 집고 <strong>굵은 글씨 2개</strong>를 우선 올려 전용 융합을 완성한 뒤, '
        '물리(힘의머리띠·타우린) 또는 특수(특수안경·리보플라빈) 핵심 아이템을 맞추세요.',
        [
            (
                'build-order',
                '인게임 빌드 운영 순서 (초반·중반·후반)',
                '<p>아무리 좋은 S티어 파트너라도 초반에 무작위로 기술을 채우면 융합 슬롯이 막힙니다. 아래 3단계 흐름대로 업그레이드를 고르세요.</p>'
                + ko_phase_table,
            ),
            (
                'build-codes',
                'PBB1 빌드 코드 & 렌탈(Rental) 바로 복사하기',
                '<ol>'
                '<li>' + ext('https://pokebonk.com/?lang=ko', 'pokebonk.com 원작') + ' 메인 화면에서 <strong>Builds</strong> 메뉴를 엽니다.</li>'
                '<li>공유받은 코드가 있다면 <strong>빌드 코드 가져오기(Import code)</strong>에 <code>PBB1…</code> 문자열을 붙여넣고 활성화하세요.</li>'
                '<li>직접 조합하기 어렵다면 <strong>Rental</strong> 탭에서 제작자·순위를 확인하고 원하는 계획을 복사한 뒤, <a href="/pokebonk/archive/">Archive(보관)</a>에서 불필요한 아이템을 제외하세요.</li>'
                '</ol>'
                '<p>세부 규칙과 오류 해결은 <a href="/pokebonk/build-codes/">PBB1 빌드 코드 가이드</a>, 직접 시뮬레이션은 <a href="/pokebonk/build-planner/">빌드 플래너</a>에서 이용할 수 있습니다.</p>',
            ),
            (
                'alternatives',
                '핵심 아이템 대체표 & 흔한 빌드 실수',
                ko_alt_table
                + '<ul>'
                '<li><strong>실수 1 — 융합 재료 전 슬롯 꽉 채우기:</strong> 4번째 기술 슬롯(연구소 1,275 별의모래)이 없다면 융합 재료 2개를 먼저 확보할 자리를 비워 두세요.</li>'
                '<li><strong>실수 2 — 물리/특수 분류 혼동:</strong> 불꽃·풀·물 타입이라도 기술마다 물리/특수가 다릅니다. 카드 상단 배지(물리·특수)에 맞는 아이템과 비타민을 고르세요.</li>'
                '<li><strong>실수 3 — 후반 생존·CC 무시:</strong> 고난도·연장전에서는 깡공 비타민 몇 %보다 회복(먹다남은음식·큰뿌리), 방어(돌격조끼), 빙결/둔화 군중 제어가 생존을 가릅니다.</li>'
                '<li><strong>실수 4 — 아이템 보관(Archive) 미활용:</strong> 빌드 계획별로 쓰지 않는 아이템을 Archive에서 꺼두면 핵심 아이템 등장 확률이 올라갑니다.</li>'
                '</ul>',
            ),
            ('faq', '자주 묻는 질문 (FAQ)', _faq_html(ko_builds_faq)),
        ],
        [],
        [
            ('ko/tier-list/', '포켓봉크 티어표 (138종)'),
            ('ko/', '포켓봉크 한국어 공략 위키'),
            ('move-fusions/', '전체 기술 융합 레시피 (영문)'),
            ('builds/', 'English Best Builds (48 Loadouts)'),
        ],
        lang='ko',
    )
    p_kb = pages[P + 'ko/builds/']
    _finalize_ko_page(p_kb, '/assets/pokebonk/portraits/251.png', 'build', f'Megabonk.org · 업데이트 {DATE_KO} · 시즌 3 기준 / {VERSION} 공식 한국어 표기')
    p_kb['html'] = _replace_once(
        p_kb['html'],
        '</header><div class="article-layout">',
        '</header>' + _ko_builds_block(loadouts_data, g) + '<div class="article-layout">',
        'ko-builds-insert-grid',
    )

    # =========================================================================
    # 4. UPDATE /pokebonk/ko/beginners-guide/ (Strict TDK protection per 00 §5A)
    # =========================================================================
    p_kbg = pages[P + 'ko/beginners-guide/']
    kbg_html = p_kbg['html']

    # Replace stale v0.11.11 #ko-season-five section with v0.11.50 hub + direct Korean links
    new_ko_s5 = (
        '<section id="ko-season-five"><h2>시즌 5 (v0.11.50) 핵심: 티어표·빌드·연구소·공식 앱 바로가기</h2>'
        '<p>2026년 12월 26일 기준 포켓봉크(포케봉크) 원작은 <strong>시즌 5 (v0.11.50)</strong>입니다. '
        '한국어 전용 핵심 가이드와 최신 시스템을 바로 확인하세요:</p>'
        '<ul>'
        '<li><strong>한국어 공략 위키 총정리:</strong> <a href="/pokebonk/ko/">포켓봉크 한국어 위키 메인 →</a> (호연 386·가방·붕괴·연장전·전설 21종 한눈에 보기)</li>'
        '<li><strong>한국어 티어표 (전체 138종):</strong> <a href="/pokebonk/ko/tier-list/">포켓봉크 티어표 바로가기 →</a> (관동·성도 필터, 초보자/파밍/서바이벌 추천)</li>'
        '<li><strong>한국어 추천 빌드 (48종):</strong> <a href="/pokebonk/ko/builds/">S·A티어 48종 빌드 &amp; 융합 →</a> (기술 4개 순서·전용 융합·아이템·비타민)</li>'
        '<li><strong>연구소(Lab) 추천 순서:</strong> 4번째 기술 슬롯(1,275) → 4번째 선택지(2,550) → Big Bag(4,000) → 시즌 5 <strong>친밀도(Affinity 18단계)</strong>·<strong>지명 수배(Wanted 3단계)</strong>·<strong>하얀 비드로(White Flute 5단계)</strong> 순서로 올리세요. <a href="/pokebonk/lab/">연구소 계산기 →</a></li>'
        '<li><strong>공식 앱 다운로드 (v0.11.50):</strong> 브라우저 외에 pokebonk.com 게임 메뉴의 <strong>앱(App)</strong>에서 공식 데스크톱 앱(Windows·macOS·Linux v1.5.0)과 Android 앱(v1.0.1)을 무료로 받을 수 있습니다. iPhone/iPad는 Safari 브라우저 전용입니다.</li>'
        '<li><strong>빌드 코드 &amp; 신규 시스템:</strong> 무료 기프트 코드는 없으며 <code>Builds → Import code</code>에서 <code>PBB1…</code> 빌드 코드를 불러옵니다. '
        '신규 <a href="/pokebonk/bag/">가방(Bag 9종)</a> · <a href="/pokebonk/collapse/">붕괴(60분 공식)</a> · <a href="/pokebonk/overtime/">연장전(Overtime)</a> · <a href="/pokebonk/legendaries/">전설 21종 해금</a>도 함께 참고하세요.</li>'
        '</ul></section>'
    )
    kbg_html = _sub_once(
        r'<section id="ko-season-five">.*?</section>',
        lambda _: new_ko_s5,
        kbg_html,
        'kbg-upgrade-s5-section',
        flags=re.S,
    )
    kbg_html = _replace_once(
        kbg_html,
        '<a href="#ko-season-five">시즌 5(v0.11.11) 핵심: 티어표·연구소(Lab)·크리스마스 이벤트·빌드 코드</a>',
        '<a href="#ko-season-five">시즌 5 (v0.11.50) 핵심: 티어표·빌드·연구소·공식 앱 바로가기</a>',
        'kbg-upgrade-s5-toc',
    )
    # Fix outdated November expedition tense ("종료 예정입니다" -> ended Nov 19)
    kbg_html = _replace_once(
        kbg_html,
        '대원정은 11월 19일 17:30 UTC 종료 예정입니다.',
        '대원정(Great Expedition) 이벤트는 11월 19일 17:30 UTC에 종료되었으며, 현재 시즌 5 및 포켓디펜스가 진행 중입니다.',
        'kbg-fix-expedition-ended',
    )
    # Fix stale "#next-goal" tier disclaimer to point to the new Korean Tier List & Builds
    kbg_html = _replace_once(
        kbg_html,
        '<p><strong>티어:</strong> 이 가이드는 통제된 승률 순위를 측정하지 않았습니다. 회복이 필요하면 이상해씨, 방어 여유가 필요하면 꼬부기처럼 현재 문제에 맞는 역할부터 비교하세요.</p>',
        '<p><strong>티어 &amp; 빌드:</strong> 전체 138종 파트너 등급과 목적별 추천은 <a href="/pokebonk/ko/tier-list/">포켓봉크 한국어 티어표</a>에서, S·A티어 48종 기술 융합과 아이템 조합은 <a href="/pokebonk/ko/builds/">포켓봉크 추천 빌드</a>에서 바로 확인하세요.</p>',
        'kbg-fix-next-goal-tier',
    )
    # Add visible #faq section before .related (synced 1:1 with data/game-seo.json)
    kbg_faq = [
        (
            '포켓봉크 처음 시작할 때 어떤 스타터를 고르는 게 좋나요?',
            '회복 패시브로 실수를 버티기 쉬운 이상해씨(Bulbasaur)가 첫 클리어에 가장 안정적입니다. 방어막 위주로 조작을 익히려면 꼬부기, 불꽃 화력을 원하면 파이리를 선택하세요.',
        ),
        (
            '포켓봉크는 PC나 핸드폰에 꼭 다운로드해야 하나요?',
            '다운로드 없이 pokebonk.com/?lang=ko 브라우저에서 바로 무료 플레이할 수 있습니다. 설치형을 원하면 게임 메뉴의 앱(App)에서 공식 Windows·macOS·Linux(v1.5.0) 또는 Android(v1.0.1) 앱을 받으세요. iPhone은 Safari 브라우저로 실행합니다.',
        ),
        (
            '포켓봉크 게스트 계정이 사라지지 않게 하려면 어떻게 하나요?',
            '게스트 계정은 60일 동안 접속하지 않으면 삭제됩니다. 브라우저 캐시·사이트 데이터를 지우기 전에 기존 브라우저에서 게임 내 계정 전환(회원가입 연동)을 먼저 진행하세요.',
        ),
        (
            '포켓봉크에서 친구와 협동(멀티플레이)이나 컨트롤러를 쓸 수 있나요?',
            '네, 2~4인 협동(Co-op Beta) 방 생성 및 코드 참가를 지원하며 Xbox·PlayStation·Switch 컨트롤러도 기본 인식됩니다. 키 변경은 게임 내 설정 → 조작에서 할 수 있습니다.',
        ),
    ]
    if 'id="faq"' not in kbg_html:
        kbg_faq_block = section('faq', '자주 묻는 질문 (FAQ)', _faq_html(kbg_faq))
        kbg_html = _replace_once(kbg_html, '<section class="related">', kbg_faq_block + '<section class="related">', 'kbg-add-faq')
        kbg_html = _replace_once(kbg_html, '</aside>', '<a href="#faq">자주 묻는 질문 (FAQ)</a></aside>', 'kbg-add-faq-toc')
    p_kbg['html'] = kbg_html

    # =========================================================================
    # 5. UPDATE /pokebonk/mobile/#install-apps (Desktop App 1.5.0 / Android 1.0.1 & Poke Bonk app wording; TDK protected)
    # =========================================================================
    p_mob = pages[P + 'mobile/']
    mob_html = p_mob['html']
    mob_html = _replace_once(
        mob_html,
        'You can play PokeBonk straight in any browser with zero download, or install the <strong>official free apps</strong> directly from the <strong>App</strong> pill inside the menu at',
        'Looking for the official <strong>PokeBonk (Poke Bonk) app</strong>? You can play straight in any browser with zero download, or install the <strong>official free apps</strong> directly from the <strong>App</strong> pill inside the menu at',
        'mobile-poke-bonk-app-wording',
    )
    mob_html = _replace_once(
        mob_html,
        'Official Windows Installer (Desktop App 1.3.0+) via the "App" pill on pokebonk.com',
        'Official Windows Installer (Desktop App v1.5.0) via the "App" pill on pokebonk.com',
        'mobile-desktop-app-150',
    )
    mob_html = _replace_once(
        mob_html,
        'Official Android app via the "App" pill on pokebonk.com (or mobile Chrome browser)',
        'Official Android app (v1.0.1) via the "App" pill on pokebonk.com (or mobile Chrome browser)',
        'mobile-android-app-101',
    )
    p_mob['html'] = mob_html

    # =========================================================================
    # 6. Contextual cross-links from English pages to new Korean pages
    # =========================================================================
    for slug, link_html, label in [
        (
            'tier-list',
            '<p lang="ko"><a href="/pokebonk/ko/tier-list/">한국어: 포켓봉크 티어표 (전체 138종) →</a> · <a href="/pokebonk/ko/">한국어 공략 위키</a></p>',
            'en-tier-ko-link',
        ),
        (
            'builds',
            '<p lang="ko"><a href="/pokebonk/ko/builds/">한국어: 포켓봉크 S·A티어 48종 추천 빌드 →</a> · <a href="/pokebonk/ko/">한국어 공략 위키</a></p>',
            'en-builds-ko-link',
        ),
        (
            'beginners-guide',
            '<p><a href="/pokebonk/ko/beginners-guide/">한국어: 포케봉크 시작 방법</a> · <a href="/pokebonk/ko/">포켓봉크 한국어 공략 위키</a></p>',
            'en-bg-ko-link',
        ),
    ]:
        p_en = pages[P + slug + '/']
        if slug == 'beginners-guide':
            p_en['html'] = _replace_once(
                p_en['html'],
                '<p><a href="/pokebonk/ko/beginners-guide/">한국어: 포케봉크 시작 방법</a></p>',
                link_html,
                label,
            )
        else:
            p_en['html'] = _replace_once(
                p_en['html'],
                '<section class="related">',
                link_html + '<section class="related">',
                label,
            )

    ctx['DATE'], ctx['VERSION'] = old_date, old_ver
