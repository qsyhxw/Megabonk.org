"""D2 Survivors 2026-12-25 buquan pages: /warlock/, /the-siege/, and /ko/builds/.

Single sources of truth:
- data/d2-survivors-warlock.json
- data/d2-survivors-endgame.json
- data/d2-survivors-tier-list.json
Zero third-party dependencies (CI standard-library safe).
"""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = '/d2-survivors/'


def _load(name):
    return json.loads((ROOT / 'data' / name).read_text(encoding='utf-8'))


def warlock_faq():
    d = _load('d2-survivors-warlock.json')
    return [(x['q'], x['a']) for x in d['faq']]


def endgame_faq():
    d = _load('d2-survivors-endgame.json')
    return [(x['q'], x['a']) for x in d['faq']]


def ko_builds_faq():
    d = _load('d2-survivors-tier-list.json')
    pal = next(c for c in d['classes'] if c['id'] == 'paladin')
    war = next(c for c in d['classes'] if c['id'] == 'warlock')
    dru = next(c for c in d['classes'] if c['id'] == 'druid')
    sor = next(c for c in d['classes'] if c['id'] == 'sorceress')
    return [
        (
            'D2 서바이버(디아2 뱀서) 초보자에게 가장 좋은 직업은 무엇인가요?',
            f'보통~지옥 첫 클리어는 모든 오라가 동시에 켜지는 성기사(Paladin, SC #1 {pal["sc_top1"]}단)가 가장 편하며, 원거리 자동 사냥은 원소술사(Sorceress, HC #1 {sor["hc_top1"]}단)와 함정 암살자(Assassin)가 안정적입니다. 최종 공포 영역 고단 등반은 드루이드(SC #1 {dru["sc_top1"]}단)와 강령술사(SC #1 2023단·HC #1 1027단)가 가장 높습니다.'
        ),
        (
            '8번째 직업 악마술사(Warlock)는 어떻게 해금하나요?',
            f'디아블로 II: 레저렉션(Battle.net 또는 Steam) 설치 파일에서 데스크톱 앱이 리소스를 추출하면 악마술사와 마법서 15종·전용 룬어 5종이 자동으로 열립니다. 빌드 20261224.1부터 원작 1.14와 레저렉션이 함께 설치된 PC는 자동으로 레저렉션을 우선 선택하며, 악마술사는 소프트코어 {war["sc_top1"]}단(A티어)까지 검증되었습니다.'
        ),
        (
            '스킬 초기화(리셋)와 직업 변경은 어디서 하나요?',
            '직업 변경은 야영지 모닥불 주변의 다른 영웅을 클릭하면 즉시 전환되며 보관함·골드·찰시 등급·열쇠를 모두 공유합니다. 스킬 재선택(Re-draft)과 능력치 초기화는 바알 첫 처치 후 아카라(Akara)에게서 진행하며, 난이도별 무료 1회와 직전 빌드 복구(Restore) 1회를 제공합니다.'
        ),
    ]


def ko_mobile_faq():
    return [
        (
            'D2 서바이버(D2 Survivors)는 안드로이드 APK나 아이폰 공식 앱이 있나요?',
            '아니요. 빌드 20261224.1 기준 공식 Android APK나 iOS App Store 앱은 없으며 Windows 10/11(x64), macOS(Apple Silicon arm64 · Intel Mac x64), 64비트 Linux(스팀 덱 포함) 전용 데스크톱 앱만 배포됩니다. 검색 결과에 뜨는 비공식 APK 설치 파일은 악성코드 위험이 있으므로 받지 마세요.'
        ),
        (
            '스마트폰에서 최신 D2 서바이버(악마술사 포함)를 플레이하는 가장 좋은 방법은 무엇인가요?',
            'PC에 공식 데스크톱 앱을 설치하고 디아블로 II: 레저렉션 파일로 리소스를 추출한 뒤, Steam 비-Steam 게임 등록(Steam Input 활성화) + 모바일 스팀 링크(Steam Link) 또는 Sunshine·Moonlight 원격 스트리밍으로 연결하는 것이 가장 안정적입니다. D2 Survivors가 Xbox·PlayStation·Switch Pro 게임패드를 공식 지원해 터치 패드나 블루투스 컨트롤러로 모든 메뉴와 인벤토리를 조작할 수 있습니다.'
        ),
        (
            '예전에 모바일 브라우저에서 하던 D2 서바이버 세이브를 PC 앱으로 옮길 수 있나요?',
            '네. 공식 다운로드 안내에 따르면 기존 웹사이트의 SAVES 메뉴에서 게임 파일이 없는 상태(휴대폰 포함)에서도 Softcore 진행 데이터를 파일이나 코드로 내보낼 수 있으며, 데스크톱 앱의 SAVES에서 가져오면 이어집니다. 단, Hardcore는 내보내기·가져오기를 지원하지 않으며 온라인 영웅은 2027년 1월 31일까지 데스크톱 앱의 PLAY ONLINE → COPY TO OFFLINE으로 옮겨야 합니다.'
        ),
        (
            'd2survivors.lol/play/ 주소가 404로 뜨는데 사이트가 막힌 건가요?',
            '차단된 것이 아니라 제작자 framara가 공식 웹 플레이 경로(/play/)를 종료하고 오프라인 플레이를 지원하는 독립 데스크톱 앱으로 전환했기 때문입니다. 공식 최신판은 공식 홈페이지(d2survivors.lol/#download; Windows·Apple Silicon macOS·Linux는 /download/ 하위 페이지에서도 제공)에서 받아야 하며, 인터넷에서 여전히 열리는 웹 버전(play.d2survivors.org)은 악마술사와 공성전이 빠진 2026년 10월 구버전 호스팅입니다.'
        ),
    ]


def render_ko_mobile(shell, figure):
    patch = '20261224.1'
    updated = '2026-12-26'
    title = 'D2 Survivors 모바일 가이드: 폰 플레이·스팀 링크·스팀 덱'
    desc = (
        f'D2 서바이버(디아2 뱀서) 모바일 가능 여부(빌드 {patch}): 공식 APK 유무, '
        '스팀 링크·문라이트 원격과 게임패드 버튼표, 스팀 덱 설치, 옛 폰 웹 세이브 복구 정리.'
    )

    sections_nav = [
        ('why-404', '모바일 웹 404 이유·가짜 APK 주의'),
        ('remote-play', '폰에서 최신판 플레이 (스팀 링크·문라이트)'),
        ('gamepad', '공식 게임패드 전체 버튼표'),
        ('steam-deck', '스팀 덱 공식 설치 경로'),
        ('old-saves', '옛 폰 세이브 복구·온라인 복사'),
        ('faq', '자주 묻는 질문'),
    ]
    toc = '<aside class="toc"><strong>목차</strong>' + ''.join(
        f'<a href="#{sid}">{escape(lbl)}</a>' for sid, lbl in sections_nav
    ) + '</aside>'

    crumbs = f'<nav class="crumbs"><a href="{P}">D2 Survivors</a> / <a href="{P}ko/">한국어 가이드</a> / 모바일 플레이</nav>'
    platform_table = (
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>기기 / 환경</th><th>최신 빌드 (20261224.1)</th><th>필요 조건</th><th>추천 용도</th></tr></thead>'
        '<tbody>'
        '<tr><td><strong>Windows 10/11 (x64) · macOS (Apple Silicon / Intel)</strong></td><td>공식 지원 (데스크톱 앱)</td><td>디아블로 II 1.14 또는 레저렉션(Steam 포함) + 1.5 GB 여유 공간</td><td>메인 플레이 · 원격 호스트</td></tr>'
        '<tr><td><strong>스팀 덱 / Linux (x64 AppImage)</strong></td><td>공식 지원 (베타)</td><td>AppImage 실행 권한 + Wine/Proton 내 D2/D2R 경로 지정</td><td>PC 없이 휴대 네이티브 플레이</td></tr>'
        '<tr><td><strong>안드로이드 / 아이폰·아이패드 (원격)</strong></td><td>스팀 링크·문라이트로 최신 지원</td><td>PC 데스크톱 앱 실행 + 스팀 링크/문라이트 + 가상/블루투스 패드</td><td>폰에서 최신 8직업·공성전 플레이</td></tr>'
        '<tr><td><strong>모바일 웹 브라우저 (구버전 웹 창)</strong></td><td>구버전만 가능 (20261019.1)</td><td>제3자 웹 창(play.d2survivors.org) · 별도 세이브</td><td>설치 없이 짧은 체험 (악마술사·8×4 부적·공성전 없음)</td></tr>'
        '<tr><td><strong>비공식 Android APK / 에뮬레이터</strong></td><td>미지원 (비권장)</td><td>공식 모바일 배포 없음 · 가짜 APK 사기 주의</td><td>보안·조작 오류 위험으로 피할 것</td></tr>'
        '</tbody></table></div>'
    )

    head = (
        f'{crumbs}<header class="article-head" id="guide">'
        f'<span class="tag">한국어 모바일·플랫폼 가이드 · 빌드 {escape(patch)}</span>'
        f'<h1>D2 Survivors 모바일(디아2 뱀서): 스마트폰 플레이 방법과 플랫폼 정리</h1>'
        f'<p class="meta">Megabonk.org · 업데이트 {escape(updated)} · 빌드 {escape(patch)}</p>'
        f'<div class="answer"><p><strong>결론부터:</strong> D2 Survivors는 <strong>공식 Android APK나 iOS 앱이 없는</strong> 데스크톱 전용 오프라인 앱(Windows·macOS·Linux/스팀 덱)이며, 기존 공식 웹 주소(<code>d2survivors.lol/play/</code>)는 404로 종료되었습니다. '
        f'스마트폰에서 최신 빌드(8번째 직업 악마술사·공성전·8×4 부적 창 포함)를 즐기려면 <strong>PC 데스크톱 앱 + 스팀 링크(Steam Link)/문라이트 원격 스트리밍</strong>에 공식 게임패드 조작을 조합하는 것이 가장 쾌적하며, PC 없이 들고 다니며 하려면 <strong>스팀 덱(Linux AppImage)</strong>이 유일한 공식 휴대 환경입니다.</p></div>'
        f'{platform_table}</header>'
    )

    sec_404 = (
        '<section id="why-404"><h2>왜 모바일 웹 글이 많은데 d2survivors.lol은 404인가요?</h2>'
        '<p>2026년 10~11월 초기에는 공식 사이트에서 웹 브라우저 실행(HOSTED FILES 포함)을 잠시 제공했기 때문에 유튜브와 커뮤니티에 “폰 브라우저로 디아2 뱀서 하는 법” 글이 많이 남아 있습니다. '
        '하지만 제작자 framara가 저작권·안정성 대응으로 웹 실행 경로(<code>/play/</code>)를 내리고, 플레이어 본인의 디아블로 II 1.14 또는 레저렉션 파일에서 에셋을 한 번 추출해 오프라인으로 돌리는 <strong>전용 데스크톱 앱</strong>으로 전환했습니다.</p>'
        '<ul>'
        '<li><strong>가짜 APK 주의:</strong> 검색 결과에 나오는 <code>D2 Survivors APK 다운로드</code> 파일은 모두 비공식입니다. 공식 설치 파일은 <a href="https://d2survivors.lol/#download" target="_blank" rel="noopener noreferrer">D2 Survivors 공식 홈페이지 다운로드 영역 ↗</a>에서 제공하는 Windows·macOS(Apple Silicon/Intel)·Linux용뿐입니다(<code>/download/</code> 하위 페이지에는 Intel Mac을 제외한 3종 표기).</li>'
        f'<li><strong>여전히 열리는 웹 버전의 정체:</strong> 제3자 호스팅(<a href="{P}play/">이 사이트의 웹 게임 창</a> / <code>play.d2survivors.org</code>)은 2026년 10월 구버전(메뉴 20261019.1 · 인게임 20261020.1)에 머물러 있어 <a href="{P}warlock/">악마술사(Warlock)</a>, <a href="{P}the-siege/">공성전(The Siege)·장인의 도구</a>, 8×4 부적 창, 6종 파괴 부적이 없고 공식 데스크톱 앱과 세이브가 호환되지 않습니다. 또한 데스크톱 키보드 기준 UI라 스마트폰 터치 조작이 불편합니다.</li>'
        '<li><strong>안드로이드 Windows 에뮬레이터(Winlator 등) 한계:</strong> 공식 지원 대상이 아니며 1.5 GB 이상의 원본 D2/D2R 파일 복사, XInput 패드 인식 실패, 프레임 저하가 잦아 홈 PC 원격 스트리밍이나 스팀 덱보다 훨씬 불안정합니다.</li>'
        '</ul>'
        + figure('setup', 'D2 Survivors 원본 데스크톱·파일 설정 선택 화면', '', 1)
        + '</section>'
    )

    sec_remote = (
        '<section id="remote-play"><h2>스마트폰(안드로이드·아이폰)으로 최신 빌드 플레이하기</h2>'
        '<p>D2 Survivors는 스킬이 자동 시전되고 공식 게임패드로 캠프·레벨업 카드·인벤토리·보관함 전체를 조작할 수 있어, PC에서 앱을 띄우고 스마트폰으로 스트리밍할 때 조작 이질감이 거의 없습니다.</p>'
        '<ol>'
        '<li><strong>PC에 최신 데스크톱 앱 설치:</strong> 공식 홈페이지(<code>d2survivors.lol/#download</code>; Intel Mac은 <em>다른 운영체제</em>에서 선택)에서 Windows(SmartScreen 경고 시 <em>추가 정보 → 실행</em>) 또는 macOS(13+) 앱을 설치하고 디아블로 II 1.14 또는 레저렉션 폴더에서 리소스를 추출합니다(약 1분 30초). 빌드 20261224.1부터 1.14와 레저렉션이 함께 설치된 PC는 자동으로 레저렉션을 선택해 악마술사가 바로 열립니다.</li>'
        '<li><strong>Steam에 비-Steam 게임으로 추가 (또는 Sunshine 설치):</strong> PC Steam 좌측 하단 <em>게임 추가 → 비 Steam 게임 추가</em>로 D2 Survivors 실행 파일을 등록하고, 속성에서 <strong>Steam Input</strong>을 켜면 모바일 가상 패드와 블루투스 컨트롤러가 표준 Xbox 입력으로 안정 전달됩니다. 더 낮은 지연을 원하면 PC에 Sunshine, 폰에 Moonlight 앱을 연결하세요.</li>'
        '<li><strong>모바일 앱 연결 및 컨트롤러 설정:</strong> 스마트폰(Android·iOS)에서 <strong>Steam Link</strong> 또는 <strong>Moonlight</strong>를 실행해 PC와 페어링한 뒤, 터치 오버레이 패드를 켜거나 Xbox·PlayStation·모바일 클립 패드를 연결합니다.</li>'
        '<li><strong>스트리밍 화질·렉 최적화:</strong> 작은 폰 화면에서 투사체가 뭉개지거나 렉이 생기면 게임 내 <strong>Options → VIDEO OPTIONS</strong>에서 <em>SKILL EFFECTS · SUMMONS · MERCENARY</em> 투명도를 낮추고 <em>WEATHER</em>를 끄세요. 전체화면 전환은 <strong>F11</strong>(Mac: <code>Ctrl+Cmd+F</code>)이며, 내장 그래픽 PC는 빌드 20261224.1에서 큰 화면 속도가 약 2배 빨라졌습니다.</li>'
        '</ol>'
        f'<p>PC 설치 오류나 렉 해결 상세는 <a href="{P}ko/#start">한국어 설치·렉 해결 메인 가이드</a>와 <a href="{P}setup/#performance">영문 Setup &amp; Performance 가이드</a>를 참고하세요.</p>'
        '</section>'
    )

    sec_gamepad = (
        '<section id="gamepad"><h2>공식 게임패드 전체 조작표 (원격·스팀 덱 공통)</h2>'
        '<p>공식 위키(빌드 20261224.1) 기준 Xbox, PlayStation, Switch Pro 패드로 마우스 없이 게임 전체를 플레이할 수 있습니다. 패드와 키보드 중 마지막으로 누른 입력이 화면을 제어하며, 패드 사용 중에는 마우스 포인터가 자동 숨김됩니다.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>동작 / 화면</th><th>Xbox (스팀 덱)</th><th>PlayStation</th><th>Switch Pro</th><th>세부 동작</th></tr></thead>'
        '<tbody>'
        '<tr><td><strong>영웅 이동</strong></td><td>왼쪽 스틱</td><td>왼쪽 스틱</td><td>왼쪽 스틱</td><td>살짝 밀면 천천히 이동 · 기술은 자동 시전</td></tr>'
        '<tr><td><strong>메뉴 이동 · 선택</strong></td><td>십자키/스틱 · A</td><td>십자키/스틱 · X(Cross)</td><td>십자키/스틱 · B</td><td>금색 테두리가 클릭 대상 사이를 이동</td></tr>'
        '<tr><td><strong>뒤로 가기 · 취소</strong></td><td>B 또는 Start</td><td>O(Circle) 또는 Options</td><td>A 또는 +</td><td>메뉴·야영지 창 닫기</td></tr>'
        '<tr><td><strong>레벨업 카드 리롤</strong></td><td>X</td><td>Square(□)</td><td>Y</td><td>카드 등장 후 1.2초 오입력 방지 딜레이 있음</td></tr>'
        '<tr><td><strong>레벨업 카드 스킵</strong></td><td>Y</td><td>Triangle(△)</td><td>X</td><td>경험치·골드 유지하고 다음 단계로</td></tr>'
        '<tr><td><strong>레벨업 카드 제외(Banish)</strong></td><td>RB</td><td>R1</td><td>R</td><td>해당 판 카드 풀에서 영구 제외</td></tr>'
        '<tr><td><strong>인벤토리 집기 · 놓기</strong></td><td>A</td><td>Cross(×)</td><td>B</td><td>아이템·부적 위치 이동</td></tr>'
        '<tr><td><strong>장비 바로 장착</strong></td><td>X</td><td>Square(□)</td><td>Y</td><td>인벤토리·보관함에서 즉시 착용</td></tr>'
        '<tr><td><strong>판매 · 보관함 이동</strong></td><td>Y</td><td>Triangle(△)</td><td>X</td><td>착용 장비·부적 및 창 열린 직후에는 오작동 방지</td></tr>'
        '<tr><td><strong>장비 비교 (Shift)</strong></td><td>LB 길게 누르기</td><td>L1 길게 누르기</td><td>L 길게 누르기</td><td>현재 착용 장비와 수치 나란히 비교</td></tr>'
        '</tbody></table></div>'
        '<p><strong>팁:</strong> D-input 모드 패드 등 비표준 장치는 버튼을 한 번 눌러야 활성화되며, 다른 창에 포커스가 있을 때는 패드가 D2 Survivors를 건드리지 않아 원격 중 실수를 줄여 줍니다.</p>'
        '</section>'
    )

    sec_deck = (
        '<section id="steam-deck"><h2>PC 없이 휴대 플레이: 스팀 덱(Steam Deck) 공식 설치</h2>'
        '<p>휴대 기기에서 PC 스트리밍 없이 단독 실행하고 싶다면 공식 Linux(x64) 빌드를 지원하는 <strong>스팀 덱</strong>이 가장 확실합니다.</p>'
        '<ol>'
        '<li>스팀 덱을 <strong>데스크톱 모드</strong>로 전환한 뒤 공식 다운로드 페이지에서 <code>D2-Survivors-linux-x64.AppImage</code>를 내려받습니다.</li>'
        '<li>파일 속성에서 <strong>실행 가능(Is Executable)</strong>을 체크하거나 터미널에서 <code>chmod +x D2-Survivors-linux-x64.AppImage</code>를 실행합니다.</li>'
        '<li>데스크톱 Steam에서 <em>비 Steam 게임 추가</em>로 해당 AppImage를 등록하면 게임 모드에서도 바로 실행되고, 앱이 스스로 최신 빌드를 업데이트합니다.</li>'
        '<li>디아블로 II 1.14 또는 레저렉션 설치 경로를 자동으로 찾지 못하면, 파일 선택 창에서 <code>Ctrl+H</code>로 숨긴 폴더를 표시한 뒤 Wine/Proton 프리픽스(<code>~/.local/share/Steam/steamapps/compatdata</code>) 안의 설치 폴더를 지정하세요.</li>'
        '</ol>'
        '</section>'
    )

    sec_saves = (
        '<section id="old-saves"><h2>예전 폰 웹 세이브 복구 &amp; 12/31 온라인 종료 복사</h2>'
        '<p>과거 스마트폰 브라우저로 공식 웹사이트에서 플레이하던 기록이 남아 있다면, 아직 게임 파일이 없더라도 휴대폰에서 직접 백업을 꺼내 PC·스팀 덱 데스크톱 앱으로 옮길 수 있습니다.</p>'
        '<ol>'
        '<li>기존에 플레이하던 스마트폰 브라우저에서 공식 사이트의 <strong>SAVES(저장 데이터)</strong> 메뉴를 엽니다(공식 안내 기준 게임 파일 없이 휴대폰에서도 내보내기 가능).</li>'
        '<li><strong>파일 저장</strong> 또는 <strong>코드 복사</strong>로 Softcore 저장 데이터를 백업해 PC나 스팀 덱으로 전송합니다(Hardcore는 내보내기·가져오기 불가).</li>'
        '<li>데스크톱 앱의 <strong>SAVES → 가져오기(Import)</strong>로 불러옵니다. 기존 데스크톱 세이브가 있다면 덮어쓰기 전에 먼저 별도 백업을 만들어 두세요.</li>'
        '</ol>'
        '<p><strong>온라인 플레이 종료 일정(빌드 20261224.1):</strong> 온라인 모드는 <strong>2026년 12월 31일</strong> 종료되며 오프라인 플레이는 영구 유지됩니다. '
        '온라인 영웅(소프트코어·하드코어 모두)은 <strong>2027년 1월 31일까지</strong> 데스크톱 앱의 <strong>PLAY ONLINE → ACCOUNT → COPY TO OFFLINE</strong>(종료 후에는 PLAY ONLINE 로그인 화면)에서 기기 오프라인 저장으로 복사할 수 있습니다. '
        f'자세한 백업·에디터 규칙은 <a href="{P}ko/#save">한국어 세이브 안내</a>와 <a href="{P}saves/#online-close">영문 Saves 가이드</a>를 확인하세요.</p>'
        + figure('saves', 'D2 Survivors SAVES 내보내기 및 가져오기 대화상자 화면', '', 1)
        + '</section>'
    )

    fq_html = ''.join(
        f'<details class="d2-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in ko_mobile_faq()
    )
    sec_faq = f'<section id="faq"><h2>자주 묻는 질문 (FAQ)</h2><div class="d2-faq">{fq_html}</div></section>'

    related = (
        '<section class="related"><h2>다음 가이드</h2>'
        f'<p><a href="{P}ko/">디아2 뱀서 설치·세이브·렉 해결 메인 가이드 →</a></p>'
        f'<p><a href="{P}ko/builds/">디아2 뱀서 티어표·전 8직업 추천 빌드·용병 →</a></p>'
        f'<p><a href="{P}setup/">English Setup, Mobile &amp; Steam Deck Guide →</a></p>'
        f'<p><a href="{P}saves/">Saves, Continue &amp; Online-to-Offline Copy →</a></p>'
        f'<p><a href="{P}play/">구버전 웹 게임 창 (체험용·별도 세이브) →</a></p>'
        '</section>'
    )

    body = (
        head
        + f'<div class="article-layout">{toc}<article class="prose">'
        + sec_404 + sec_remote + sec_gamepad + sec_deck + sec_saves + sec_faq + related
        + '</article></div>'
    )
    return shell(P + 'ko/mobile/', title, desc, body, lang='ko', fmt='platform').replace(
        'https://megabonk.org/assets/d2-survivors/original-menu-1280.webp',
        'https://megabonk.org/assets/d2-survivors/setup-1280.webp',
    )


def render_warlock(shell, figure):
    d = _load('d2-survivors-warlock.json')
    st = d['stats']
    lb = d['ladder']
    total_skills = sum(len(t['skills']) for t in d['trees'])
    total_evos = len(d['evolutions'])
    patch = d['patch']
    updated = d['updated']

    title = 'D2 Survivors Warlock Guide: Skills, Builds & Unlock'
    desc = (
        f'D2 Survivors Warlock guide (Patch {patch}): D2R/Steam unlock, all {total_skills} skills '
        f'and {total_evos} evolutions, Grimoires, 5 Runewords, and SC #{lb["sc_top1"]} build.'
    )

    sections_nav = [
        ('unlock', 'Unlock & D2R files'),
        ('builds', f'Best builds (SC #{lb["sc_top1"]} & HC #{lb["hc_top1"]})'),
        ('evolutions', f'All {total_evos} evolution paths'),
        ('skills', f'All {total_skills} Warlock skills'),
        ('items', 'Grimoires, Runewords & Uniques'),
        ('faq', 'FAQ'),
    ]
    toc = '<aside class="toc"><strong>On this page</strong>' + ''.join(
        f'<a href="#{sid}">{escape(lbl)}</a>' for sid, lbl in sections_nav
    ) + '</aside>'

    head = (
        f'<header class="article-head" id="guide">'
        f'<span class="tag">8th Class Guide · Patch {escape(patch)}</span>'
        f'<h1>D2 Survivors Warlock Guide: Unlock, Skills &amp; Best Build</h1>'
        f'<p class="meta">Megabonk.org · Updated {escape(updated)} · Patch {escape(patch)}</p>'
        f'<div class="answer">'
        f'<p><img src="/assets/d2-survivors/icons/warlock.webp" width="48" height="48" alt="" style="float:left;margin:0 12px 6px 0;border-radius:4px;">'
        f'<strong>Unlock &amp; best build:</strong> Extract your <em>Diablo II: Resurrected</em> install (Battle.net or Steam) in the desktop app—Patch {escape(patch)} auto-selects Resurrected on dual installs. '
        f'For Terror pushing, run the verified SC #{lb["sc_top1"]} Eldritch/Chaos hybrid (<strong>Mirrored Blades + Eldritch Blast + Blade Warp + Abyss + Sigil: Death</strong>) with <strong>Beast + Phoenix</strong>, <strong>Wraithstep</strong>, and a Might Desert Mercenary.</p>'
        f'</div></header>'
    )

    sec_unlock = (
        '<section id="unlock"><h2>How to unlock the Warlock &amp; base stats</h2>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Property</th><th>Warlock value (Patch 20261224.1)</th></tr></thead>'
        '<tbody>'
        f'<tr><td><strong>Required game files</strong></td><td>Diablo II: Resurrected install with Warlock (Battle.net or Steam; classic LoD 1.14 keeps 7 classes). Dual installs auto-pick D2R from Patch {escape(patch)}.</td></tr>'
        f'<tr><td><strong>Starting attributes</strong></td><td>STR {st["str"]} · DEX {st["dex"]} · VIT {st["vit"]} · ENE {st["ene"]} (AUTO STATS default: {escape(st["auto_stat"])})</td></tr>'
        f'<tr><td><strong>Life &amp; Mana scaling</strong></td><td>{st["life_lv1"]} base Life, +{st["life_per_lv"]} Life/level, +{st["life_per_vit"]} Life/VIT, {st["mana_lv1"]} base Mana</td></tr>'
        '<tr><td><strong>Online vs offline lock</strong></td><td>Starting an online run with Warlock files binds that online account to D2R files permanently (note: online play closes Dec 31, 2026; copy heroes offline by Jan 31, 2027 via <a href="/d2-survivors/saves/#online-close">Saves</a>). Offline play stays open either way.</td></tr>'
        '<tr><td><strong>Switching from 1.14</strong></td><td>Open the desktop app menu → <em>Re-extract game files…</em> → <em>CHANGE FOLDER</em> and point to your D2R folder (<a href="/d2-survivors/setup/">Setup guide</a>).</td></tr>'
        '</tbody></table></div>'
        + figure('druid-select', 'D2 Survivors hero campfire selection screen where classes are picked before a run', '', 1)
        + '</section>'
    )

    sc_skills_li = ''.join(f'<li>{escape(s)}</li>' for s in lb['sc_skills'])
    sc_pass_li = ''.join(f'<li>{escape(s)}</li>' for s in lb['sc_passives'])
    sc_gear_li = ''.join(f'<li>{escape(s)}</li>' for s in lb['sc_gear'])
    hc_skills_li = ''.join(f'<li>{escape(s)}</li>' for s in lb['hc_skills'])
    hc_gear_li = ''.join(f'<li>{escape(s)}</li>' for s in lb['hc_gear'])

    sec_builds = (
        f'<section id="builds"><h2>Best Warlock builds (SC #{lb["sc_top1"]} &amp; HC #{lb["hc_top1"]})</h2>'
        f'<p>On the December 25, 2026 server-verified Terror leaderboard, Warlock climbed to <strong>Softcore #1 Tier {lb["sc_top1"]}</strong> '
        f'(Top-5 median {lb["sc_top5_med"]}, #20 floor {lb["sc_rank20"]}; clear time {lb["sc_time_sec"]}s on Patch {escape(lb["sc_build_ver"])}) '
        f'and <strong>Hardcore #1 Tier {lb["hc_top1"]}</strong>. See how Warlock compares against all 8 heroes in the '
        f'<a href="{P}tier-list/">D2 Survivors Tier List</a>.</p>'
        '<div class="class-card">'
        f'<div class="class-card-head"><span class="tier-pill tier-pill-a">SC #{lb["sc_top1"]}</span><h3>Eldritch / Chaos Hybrid (Softcore Endgame)</h3></div>'
        f'<p><strong>Mercenary:</strong> {escape(lb["sc_merc"])}. Focuses on rapid-casting Eldritch blades alongside Chaos Abyss and Sigil: Death AoE, boosted by Beast Fanaticism and Phoenix.</p>'
        f'<p><strong>Active skills (10):</strong></p><ul>{sc_skills_li}</ul>'
        f'<p><strong>Passives (10):</strong></p><ul>{sc_pass_li}</ul>'
        f'<p><strong>Core gear:</strong></p><ul>{sc_gear_li}</ul>'
        '</div>'
        '<div class="class-card">'
        f'<div class="class-card-head"><span class="tier-pill tier-pill-a">HC #{lb["hc_top1"]}</span><h3>Safe Demon / Eldritch Climber (Hardcore)</h3></div>'
        f'<p><strong>Mercenary:</strong> {escape(lb["hc_merc"])}. Trades pure speed for Chains of Honor, Verdungo’s Hearty Cord, Replenish Life, and Summon Defiler / Bind Demon meat shields.</p>'
        f'<p><strong>Core skills:</strong></p><ul>{hc_skills_li}</ul>'
        f'<p><strong>Core gear:</strong></p><ul>{hc_gear_li}</ul>'
        '</div>'
        '<p><strong>Leveling route (Normal → Hell):</strong> Start with <em>Miasma Bolt</em> + <em>Faster Cast Rate</em> (evolves into Miasma Chain → Abyss) or <em>Cleave</em> + <em>Psychic Ward</em> (evolves into Eldritch Blast) to finish Deckard Cain’s <a href="/d2-survivors/quests/">One Tree quests</a> cleanly before mixing trees in Hell and Terror tiers.</p>'
        '</section>'
    )

    evo_rows = ''.join(
        f'<tr><td><strong>{escape(e["tree"])}</strong></td><td>{escape(e["chain"])}</td></tr>'
        for e in d['evolutions']
    )
    sec_evos = (
        f'<section id="evolutions"><h2>All {total_evos} Warlock evolution paths</h2>'
        '<p>Max the base skill (Lv 8), hold its catalyst passive, reach the evolution’s required level, and open a champion or boss chest to trigger the upgrade:</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Skill tree</th><th>Evolution recipe (Base + Catalyst → Evolution)</th></tr></thead>'
        f'<tbody>{evo_rows}</tbody></table></div></section>'
    )

    tree_blocks = []
    for t in d['trees']:
        rows = ''.join(
            f'<tr><td><strong>{escape(s["name"])}</strong></td><td>{escape(s["kind"])}</td><td>Lv {s["req"]}</td><td>{s["max"]}</td></tr>'
            for s in t['skills']
        )
        tree_blocks.append(
            f'<h3>{escape(t["name"])} ({len(t["skills"])} skills)</h3>'
            '<div class="table-wrap" tabindex="0"><table>'
            '<thead><tr><th>Skill</th><th>Type</th><th>Req. Lv</th><th>Max Lv</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
        )
    sec_skills = (
        f'<section id="skills"><h2>All {total_skills} Warlock skills by tree</h2>'
        '<p>Every Warlock skill casts automatically on its own recharge, matching the other seven classes. '
        'Note from Patch 20261217.2: <strong>Bind Demon</strong> cannot bind Uber Tristram’s Prime Evils, the Diablo Clone, or the smiths in Tools of the Trade.</p>'
        + ''.join(tree_blocks)
        + figure('skill-tree', 'D2 Survivors skill tree panel showing active skills and passives', '', 1)
        + '</section>'
    )

    item_rows = ''.join(
        f'<tr><td><strong>{escape(x["category"])}</strong></td><td>{escape(x["items"])}</td><td>{escape(x["availability"])}</td></tr>'
        for x in d['exclusive_items']
    )
    sec_items = (
        '<section id="items"><h2>Warlock Grimoires, 5 Runewords &amp; exclusive Uniques</h2>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Item group</th><th>Items &amp; rules</th><th>Availability</th></tr></thead>'
        f'<tbody>{item_rows}</tbody></table></div>'
        f'<p>Pair Warlock gear with the <a href="{P}runewords/">94+5 Runewords &amp; 8×4 Charm Window guide</a>, '
        f'craft custom Warlock Grimoires at <a href="{P}forge/">Charsi’s Forge</a> (Tools of the Trade), and farm a +3 Warlock '
        f'<a href="{P}ubers/">Hellfire Torch</a> in Uber Tristram.</p>'
        '</section>'
    )

    fq_html = ''.join(
        f'<details class="d2-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in warlock_faq()
    )
    sec_faq = f'<section id="faq"><h2>FAQ</h2><div class="d2-faq">{fq_html}</div></section>'

    body = (
        head
        + f'<div class="article-layout">{toc}<article class="prose">'
        + sec_unlock + sec_builds + sec_evos + sec_skills + sec_items + sec_faq
        + '</article></div>'
    )
    return shell(P + 'warlock/', title, desc, body, fmt='entry').replace(
        'https://megabonk.org/assets/d2-survivors/original-menu-1280.webp',
        'https://megabonk.org/assets/d2-survivors/druid-select-1280.webp',
    )


def render_the_siege(shell, figure):
    d = _load('d2-survivors-endgame.json')
    patch = d['patch']
    updated = d['updated']

    title = 'D2 Survivors Endgame: The Siege, Terror & Crafting'
    desc = (
        f'D2 Survivors endgame guide (Patch {patch}): The Siege & Infernal Siege clock tiers, '
        'Boons, Terror 18 affixes & scaling, and Tools of the Trade crafting.'
    )

    sections_nav = [
        ('choose-mode', 'Which endgame mode to run'),
        ('the-siege', 'The Siege & Infernal Siege'),
        ('boons', 'Run levels & cross-class Boons'),
        ('terror-tiers', 'Terror Tiers: waves, affixes & scaling'),
        ('tools-of-trade', 'Tools of the Trade (Terror 100+)'),
        ('faq', 'FAQ'),
    ]
    toc = '<aside class="toc"><strong>On this page</strong>' + ''.join(
        f'<a href="#{sid}">{escape(lbl)}</a>' for sid, lbl in sections_nav
    ) + '</aside>'

    head = (
        f'<header class="article-head" id="guide">'
        f'<span class="tag">Endgame Guide · Patch {escape(patch)}</span>'
        f'<h1>D2 Survivors Endgame: The Siege, Terror Tiers &amp; Tools of the Trade</h1>'
        f'<p class="meta">Megabonk.org · Updated {escape(updated)} · Patch {escape(patch)}</p>'
        f'<div class="answer"><p>Defeating <strong>Hell Baal</strong> unlocks two endgame tracks on the Act V waypoint: '
        f'<strong>Terror Tiers</strong> (10-minute affixed pushes that unlock <em>Tools of the Trade</em> at Tier 100 and <em>The Infernal Siege</em> at Tier 300) '
        f'and <strong>The Siege</strong> (one endless, affix-free multi-act run whose tier climbs with your played clock, awarding cross-class Boons, Cow Tier portals, and 1.5× Uber Keys in Infernal Siege).</p></div>'
        '</header>'
    )

    mode_rows = ''.join(
        f'<tr><td><strong>{escape(m["mode"])}</strong></td><td>{escape(m["unlock"])}</td><td>{escape(m["structure"])}</td><td>{escape(m["best_for"])}</td></tr>'
        for m in d['mode_comparison']
    )
    sec_choose = (
        '<section id="choose-mode"><h2>Which endgame mode should you run?</h2>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Mode</th><th>Unlock</th><th>Format</th><th>Best for</th></tr></thead>'
        f'<tbody>{mode_rows}</tbody></table></div>'
        + figure('run', 'D2 Survivors endgame wave combat showing monster density and automatic skills', '', 1)
        + '</section>'
    )

    clock_rows = ''.join(
        f'<tr><td>{c["minutes"]} min</td><td>Terror {c["siege_tier"]:,}</td><td>Terror {c["infernal_tier"]:,}</td></tr>'
        for c in d['siege_clock']
    )
    sec_siege = (
        '<section id="the-siege"><h2>The Siege &amp; The Infernal Siege</h2>'
        '<p><strong>The Siege</strong> starts in Act I of Hell at Terror 1 and climbs continuously with played time (pausing under menus, boon cards, and portal choices). '
        'Clearing an act boss in under <strong>1:55</strong> advances the clock by <strong>+2 minutes</strong> (under <strong>2:05</strong> adds <strong>+1 minute</strong>). '
        'Unlike Terror tiers, The Siege has <strong>no affixes</strong>, <strong>no 10:00 failure timer</strong>, and a capped field (80 monsters in wave 1 to 150 in wave 9). '
        'Once your class clears <strong>Terror 300</strong>, <strong>The Infernal Siege</strong> opens starting at Terror 300 with <strong>1.25×</strong> elite item drops and <strong>1.5× Uber key odds</strong> (overflowing past 100% into a second key).</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Minutes played</th><th>The Siege tier</th><th>The Infernal Siege tier</th></tr></thead>'
        f'<tbody>{clock_rows}</tbody></table></div>'
        '<ul>'
        '<li><strong>Four portals after each act boss:</strong> The nearest portal is always the blue <strong>Town Portal</strong> (leave alive with everything—Hardcore’s safe exit). Three red portals roll different acts: <strong>1 in 12</strong> rolls <em>Act I · The Secret Cow Level</em> (+100% MF, 4× Stone of Jordan; carrying <a href="/d2-survivors/quests/#cow-level">Wirt’s Leg</a> guarantees one Cow portal), and <strong>1 in 4</strong> holds the <strong>Treasure Thief</strong> (drops a full boss stack of Burning Essences of Terror: 1 below T50, 7 at T300, 21 at T1,000).</li>'
        '<li><strong>Softcore stash &amp; Gate Falls:</strong> In Softcore, a Stash chest spawns beside the blue portal so banked loot is permanent even if you later die (Hardcore has no mid-run stash). If monsters keep the field full for <strong>60 consecutive seconds</strong>, <em>“The gate fell”</em> ends the run alive with all gear kept.</li>'
        '</ul></section>'
    )

    rl_rows = ''.join(
        f'<tr><td>Lv {r["level"]}</td><td>{r["kills_needed"]:,}</td><td>{r["total_kills"]:,}</td><td>{r["normal"]}</td><td>{r["magic"]}</td><td>{r["rare"]}</td><td>{r["unique"]}</td></tr>'
        for r in d['run_levels']
    )
    bv_rows = ''.join(
        f'<tr><td>{escape(b["boon"])}</td><td>{b["normal"]}</td><td>{b["magic"]}</td><td>{b["rare"]}</td><td>{b["unique"]}</td></tr>'
        for b in d['boon_values']
    )
    cc_rows = ''.join(
        f'<tr><td><strong>{escape(c["cls"])}</strong></td><td>{escape(c["skills"])}</td><td>{escape(c["passives"])}</td></tr>'
        for c in d['cross_class_boons']
    )
    sec_boons = (
        '<section id="boons"><h2>The Siege Run Levels &amp; cross-class Boons</h2>'
        '<p>Kills fill a blue run-level bar under your XP bar (400 kills for Lv 1, +16% per level; ~6% of elite chests also spawn as Golden Chests granting 1 extra boon). '
        'Every boon lasts for that Siege run only and never banks; you get 2 Rerolls, Skips, and Banishes (+1 per Charsi rank, up to 5) plus an optional <strong>Auto-pick</strong> toggle.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Run Level</th><th>Kills for level</th><th>Total kills</th><th>Normal</th><th>Magic</th><th>Rare</th><th>Unique</th></tr></thead>'
        f'<tbody>{rl_rows}</tbody></table></div>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Boon type</th><th>Normal</th><th>Magic</th><th>Rare</th><th>Unique</th></tr></thead>'
        f'<tbody>{bv_rows}</tbody></table></div>'
        '<h3>Cross-class skills &amp; passives available as Siege Boons</h3>'
        '<p>Heroes are never offered their own class’s boons, and pure spellcasters are never offered weapon strikes or wereforms (Berserk, Whirlwind, Vengeance, Zeal, Guided Arrow, Werewolf, Werebear).</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Source class</th><th>Active skills (up to Lv 20)</th><th>Passives</th></tr></thead>'
        f'<tbody>{cc_rows}</tbody></table></div></section>'
    )

    tm_rows = ''.join(
        f'<tr><td>Tier {m["tier"]}</td><td>{m["mlvl"]}</td><td>{m["monsters"]:,}</td><td>{m["life"]}</td><td>{m["dmg"]}</td><td>{m["xp"]}</td><td>{m["affixes"]}</td></tr>'
        for m in d['terror_milestones']
    )
    tc_rows = ''.join(
        f'<tr><td><strong>{escape(c["damage"])}</strong></td><td>{escape(c["affix"])}</td><td>T{c["from_tier"]}+</td><td>{escape(c["adds"])}</td><td>{escape(c["counter"])}</td></tr>'
        for c in d['terror_counters']
    )
    sec_terror = (
        '<section id="terror-tiers"><h2>Terror Tiers: waves, 18 affixes &amp; scaling</h2>'
        '<ul>'
        '<li><strong>9 waves + 10:00 boss clock:</strong> Each tier has 9 waves (min 11s per wave, max 60s on waves 1–8) followed by the act boss, who must fall within <strong>10:00</strong>. Clear under <strong>3:30</strong> to jump <strong>+3 tiers</strong>, or under <strong>5:00</strong> to jump <strong>+2 tiers</strong>.</li>'
        '<li><strong>Terror defense &amp; item level caps:</strong> Every Terror tier raises your <strong>Damage Reduced cap to 75%</strong>, elemental resistance caps to <strong>87.5%</strong> (<strong>97.5%</strong> max), and doubles Vitality life scaling. From <strong>Tier 14+</strong>, every drop rolls at <strong>ilvl 99</strong>; from Tier 1, every drop meets the ilvl 86 gate for top <a href="/d2-survivors/runewords/">Runewords</a>.</li>'
        '<li><strong>Deep Terror scaling (Tier 266+):</strong> Past Tier 266, monster and boss life rises by +0.68% compounding per tier (~3.1× tables at T700, 11.9× at T1,000), and Crushing Blow shrinks proportionally (~1/2 at T600, 1/12 at T1,000, 1/55 at T1,300).</li>'
        '<li><strong>Affix unlock schedule:</strong> T1 Extra Strong/Fast/Cursed/Fire/Cold/Lightning Enchanted/Mana Burn; T2 Spectral Hit (+20% Fire/Cold/Light Res), Stone Skin, Multiple Shots; T3 Possessed Champions, More Elite Packs; T4 Might/Fanaticism/Conviction/Holy Freeze Auras; T5 Healing −40%; T7 <strong>No Potions in the Belt</strong>.</li>'
        '</ul>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Terror Tier</th><th>mlvl</th><th>Monsters</th><th>Life</th><th>Damage</th><th>XP</th><th>Affixes</th></tr></thead>'
        f'<tbody>{tm_rows}</tbody></table></div>'
        '<h3>How to counter Terror resistance affixes</h3>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Your damage</th><th>Blocking affix</th><th>From</th><th>Effect</th><th>Best counter</th></tr></thead>'
        f'<tbody>{tc_rows}</tbody></table></div></section>'
    )

    td_rows = ''.join(
        f'<tr><td><strong>{escape(r["source"])}</strong></td><td>{escape(r["festering"])}</td><td>{escape(r["charged"])}</td><td>{escape(r["larzuk"])}</td></tr>'
        for r in d['tot_drops']
    )
    mf_rows = ''.join(
        f'<tr><td><strong>{escape(r["tier"])}</strong></td><td>{escape(r["roll"])}</td><td>{escape(r["mf0"])}</td><td>{escape(r["mf300"])}</td><td>{escape(r["mf1000"])}</td></tr>'
        for r in d['tot_mf_odds']
    )
    sec_tot = (
        '<section id="tools-of-trade"><h2>Tools of the Trade (Terror 100+ item crafting)</h2>'
        '<p>Clear <strong>Terror 100</strong> to unlock Charsi’s <em>Tools of the Trade</em>—a free 7-wave run on the River of Flame (scaling from Terror 100 on wave 1 by +25 tiers per wave to Terror 250 on wave 7). '
        'Pick 1 exceptional armor/class item/weapon/ring/amulet/quiver (or <a href="/d2-survivors/warlock/">Warlock Grimoire</a>) and up to <strong>6 stat lines</strong>, each carrying a run-long handicap (such as −10% to −40% elemental damage, −5 to −30 All Res, +10%–50% monster life, No Potions, or adding Griswold and Hephasto beside The Smith). '
        'Spend <strong>Charged Essence of Hatred</strong> (1 to Reroll) and <strong>Festering Essence of Destruction</strong> (1/2/3 to Raise a card toward Unique), defeat The Smith (or leave early via <em>Face The Smith</em>), then temper and upgrade the orange crafted item at <a href="/d2-survivors/forge/">Charsi’s Forge</a>.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Essence source</th><th>Festering (Raise)</th><th>Charged (Reroll)</th><th>Larzuk’s Essence</th></tr></thead>'
        f'<tbody>{td_rows}</tbody></table></div>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>Card tier</th><th>Stat roll</th><th>At 0% MF</th><th>At 300% MF</th><th>At 1,000% MF</th></tr></thead>'
        f'<tbody>{mf_rows}</tbody></table></div>'
        '<h3>Why All Resistances stops appearing &amp; how a craft is lost</h3>'
        '<ul>'
        '<li><strong>Blocked lines (missing All Resistances or Unique FCR):</strong> The pick screen lists lines that can no longer roll directly underneath your item. Taking any single resistance immediately locks <strong>All Resistances</strong> out of the remaining pool, and taking a regular Faster Cast Rate affix locks the Unique FCR line—always pick <strong>All Resistances</strong> before any single-element resist if you want it on the item.</li>'
        '<li><strong>How a craft is lost:</strong> Dying during Tools of the Trade—or leaving the run before defeating The Smith—destroys the unfinished item and forfeits every Charged and Festering Essence spent on it (in Hardcore, death also loses the hero).</li>'
        '<li><strong>Forge upgrade note:</strong> Crafted weapons and armor can be upgraded from Exceptional to Elite for 6 Burning Essences of Terror at <a href="/d2-survivors/forge/">Charsi’s Forge</a> while keeping every line, but Rings, Amulets, and Quivers have no higher base tier.</li>'
        '</ul>'
        + figure('character', 'D2 Survivors character panel displaying endgame stats, resistances, and equipped gear', '', 1)
        + '</section>'
    )

    fq_html = ''.join(
        f'<details class="d2-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in endgame_faq()
    )
    sec_faq = f'<section id="faq"><h2>FAQ</h2><div class="d2-faq">{fq_html}</div></section>'

    body = (
        head
        + f'<div class="article-layout">{toc}<article class="prose">'
        + sec_choose + sec_siege + sec_boons + sec_terror + sec_tot + sec_faq
        + '</article></div>'
    )
    return shell(P + 'the-siege/', title, desc, body, fmt='entry').replace(
        'https://megabonk.org/assets/d2-survivors/original-menu-1280.webp',
        'https://megabonk.org/assets/d2-survivors/run-1280.webp',
    )


def render_ko_builds(shell, figure):
    d = _load('d2-survivors-tier-list.json')
    ls = d['ladder_summary']
    patch = d['patch']
    updated = d['updated']
    n_cls = len(d['classes'])
    n_mercs = len(d['mercenaries'])

    title = f'D2 서바이버 티어표·추천 빌드·용병 공략 (빌드 {patch})'
    desc = (
        f'D2 서바이버(디아2 뱀서) 빌드 {patch} 전 8직업(악마술사 포함) 서버 검증 래더 티어표, '
        '소프트코어·하드코어 최고 단수 추천 빌드, 용병 5종 랭킹 및 스킬 초기화 공략.'
    )

    ko_info = {
        'druid': ('소프트코어 1위 (2112단)·Top-20 최저선 1위', '충격파 + 회색곰 소환 + 분노 + 허리케인/회오리바람', '사막 용병(위세) / HC 서리 투덜이', '활력당 생명력(+4)이 낮아 초반 하드코어 실수에 주의하세요.'),
        'necromancer': ('SC 2000단·HC 1000단 유일 동시 돌파', '뼈 창 + 뼈 감옥 + 부활 + 강철 골렘 + 피해 증폭/저항 감소', '서리 투덜이(울버린의 심장)', '비디오 옵션의 SUMMONS 투명도 슬라이더를 낮춰 투사체 시야를 확보하세요.'),
        'sorceress': ('하드코어 전체 1위 (1285단)·올라운더', '연쇄 번개 + 운석 낙하 + 전자기장 + 서릿발 + 마력 보호막', '도적 정찰병(내면의 시야·폭발 화살)', '마력 보호막과 저항이 갖춰지기 전 근접 번개 파장 진입은 피하세요.'),
        'assassin': ('소프트코어 Top-20 안정성 2위 (1650단)', '불사조 일격 + 천둥의 손톱 + 얼음 칼날(모자이크) 또는 번개/죽음 파수기', '사막 용병(위세)', '육성은 함정(트랩신)이 편하며 모자이크 무술은 후반 장비 의존도가 높습니다.'),
        'amazon': ('하드코어 전체 2위 (1033단)·원거리 안전 클리어', '점화 화살 + 속사 + 빙결 화살 + 발키리 (또는 번개의 격노)', '강철 늑대단(SC) / 서리 투덜이(HC)', '소프트코어 최고점(1653단)은 소환·마법 직업보다 낮지만 생존력이 최상급입니다.'),
        'warlock': ('A티어 승격! 8번째 신규 직업 (SC 1810단)', '거울상 칼날 + 기괴한 작렬 + 칼날 이동 + 심연 + 인장: 죽음', '사막 용병(위세)', '레저렉션(Steam 포함) 파일 추출이 필요하며 악마 속박은 우버·디아 클론에 불가합니다.'),
        'paladin': ('초보 입문 1순위·모든 오라 동시 발동 (SC 1890단)', '축복받은 망치 + 열정 + 추방 + 공격/방어 오라 풀스택', '도적 정찰병(내면의 시야·폭발 화살)', '보통~지옥 육성은 최강이나 공포 고단 등반 시 장비 세팅 격차가 큽니다.'),
        'barbarian': ('최고 체력 성장 (+8/활력)·안정적 보스전 (SC 1727단)', '열상자(이중 투척) + 광폭화 + 집중 공격 + 광분 + 섬뜩한 호신부', '사막 용병(위세)', '중반 파밍 속도를 끌어올리려면 엘리트 투척 무기나 찰시 강화 장비가 중요합니다.'),
    }

    ko_merc_why = {
        'Desert Mercenary (Act II)': '16개 직업 1위 중 7명이 선택. 위세(Might)·인내(Defiance) 상시 오라와 90레벨 4,060 생명력으로 가장 범용성이 높습니다.',
        'Rogue Scout (Act I)': '하드코어 1위 원소술사(1285단)·성기사 등 4명이 선택. 왼손 화살통 장착과 이동 사격 AI, 100% 내면의 시야가 핵심입니다.',
        'Frost Grump (Christmas Event)': '하드코어 1000단 돌파 2직업(아마존·강령술사) 포함 4명이 선택. 1월 1일 전 100골드로 영구 고용하며 울버린의 심장(+181% 피해)과 쌍수 도끼/철퇴를 사용합니다.',
        'Iron Wolf (Act III)': '소프트코어 아마존 1위(1653단) 채택. 정예·보스 전자기장(지옥/공포 50%까지)과 100% 마법부여를 제공합니다.',
        'Barbarian (Act V)': '높은 자체 피해 감소(29%)와 광분 탱킹이 장점이지만 파티 전체 오라·저주 배수가 없어 고단 1위 채택률은 낮습니다.',
    }

    # Build tier grid (skip empty tiers like B if 0 classes)
    by_tier = {t['id']: [] for t in d['tiers']}
    for c in d['classes']:
        by_tier[c['tier']].append(c)
    t_rows = []
    for t in d['tiers']:
        tid = t['id']
        if not by_tier[tid]:
            continue
        chips = ''.join(
            f'<a class="tier-chip" href="#ko-class-{escape(c["id"])}">'
            f'<img src="{escape(c["icon"])}" width="128" height="128" alt="" loading="eager">'
            f'<span class="tier-chip-text"><strong>{escape(c["ko_name"])}</strong>'
            f'<small>SC #{c["sc_top1"]} · HC #{c["hc_top1"]}</small></span></a>'
            for c in by_tier[tid]
        )
        t_rows.append(
            f'<div class="tier-row tier-row-{tid.lower()}">'
            f'<div class="tier-badge tier-badge-{tid.lower()}" aria-label="{escape(tid)} 티어">{escape(tid)}</div>'
            f'<div class="tier-chips">{chips}</div></div>'
        )
    tier_grid = '<div class="tier-grid" role="region" aria-label="D2 서바이버 직업 티어표">' + ''.join(t_rows) + '</div>'

    sections_nav = [
        ('ko-goals', '목적별 추천 직업'),
        ('ko-ladder', '전 8직업 서버 검증 래더표'),
        ('ko-builds', '전 8직업 추천 빌드·용병'),
        ('ko-mercs', '용병 5종 티어표'),
        ('ko-tips', '스킬 초기화·파괴 부적·필수 공략'),
        ('faq', '자주 묻는 질문'),
    ]
    toc = '<aside class="toc"><strong>목차</strong>' + ''.join(
        f'<a href="#{sid}">{escape(lbl)}</a>' for sid, lbl in sections_nav
    ) + '</aside>'

    crumbs = f'<nav class="crumbs"><a href="{P}">D2 Survivors</a> / <a href="{P}ko/">한국어 가이드</a> / 티어표·빌드</nav>'
    head = (
        f'{crumbs}<header class="article-head" id="guide">'
        f'<span class="tag">한국어 공략 · 빌드 {escape(patch)}</span>'
        f'<h1>D2 서바이버 티어표 &amp; 전 8직업 추천 빌드 (디아2 뱀서)</h1>'
        f'<p class="meta">Megabonk.org · 업데이트 {escape(updated)} · 빌드 {escape(patch)} · 공식 서버 검증 래더 기준 (12/31 온라인 마감 전 최신 스냅샷)</p>'
        f'<div class="answer"><p><strong>S티어(드루이드·강령술사·원소술사·암살자):</strong> '
        f'초보 첫 클리어는 <strong>성기사</strong>, 소프트코어 최고 단수는 <strong>드루이드(2112단)·강령술사(2023단)</strong>, '
        f'하드코어는 <strong>원소술사(1285단)·아마존(1033단)·강령술사(1027단)</strong>가 최강입니다. 신규 8번째 직업 <strong>악마술사(Warlock)</strong>도 SC 1810단 돌파로 A티어에 안착했습니다.</p></div>'
        '</header>'
        f'<section class="tier-board" aria-label="직업 티어표">{tier_grid}</section>'
    )

    sec_goals = (
        '<section id="ko-goals"><h2>목적별 추천 직업 한눈에 보기</h2>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>목적</th><th>추천 직업</th><th>강점</th><th>주의할 점</th></tr></thead>'
        '<tbody>'
        '<tr><td><strong>초보 보통~지옥 입문</strong></td><td>성기사, 원소술사, 암살자(함정)</td><td>성기사는 뽑은 모든 오라가 동시 발동하며, 원소술사·함정 암살자는 화면 밖 안전 사냥이 쉽습니다.</td><td>성기사는 공포 영역 중반 이후 장비 세팅 의존도가 높아집니다.</td></tr>'
        '<tr><td><strong>소프트코어 공포 고단 등반</strong></td><td>드루이드, 강령술사, 성기사, 원소술사</td><td>드루이드(2112단)와 강령술사(2023단)만 2000단을 돌파했으며, 성기사(1890단)·원소술사(1831단)·악마술사(1810단)가 뒤를 잇습니다.</td><td>장인의 도구(Tools of the Trade) 크래프트와 8×4 파괴 부적 세팅이 필요합니다.</td></tr>'
        '<tr><td><strong>하드코어 1목숨 생존</strong></td><td>원소술사, 아마존, 강령술사</td><td>3직업 모두 하드코어 1000단을 돌파했습니다(원소술사 1285단·아마존 1033단·강령술사 1027단).</td><td>원소술사는 마력 보호막·활력 확보 전 초반 급사를 조심해야 합니다.</td></tr>'
        '<tr><td><strong>파밍·보스·우버 공략</strong></td><td>야만용사, 악마술사, 원소술사</td><td>야만용사는 활력당 체력 +8로 최상급 탱킹을 자랑하며, 악마술사는 야수+불사조 세팅으로 1810단을 7분대 돌파했습니다.</td><td>악마술사는 레저렉션(D2R) 파일이 필요하며 근접 빌드는 피해 감소 75%를 맞춰야 합니다.</td></tr>'
        '</tbody></table></div>'
        + figure('druid-select', 'D2 Survivors 영웅 선택 캠프 화면', '', 1)
        + '</section>'
    )

    sc_sorted = sorted(d['classes'], key=lambda c: c['sc_top1'], reverse=True)
    ladder_rows = ''.join(
        f'<tr><td><a href="#ko-class-{escape(c["id"])}"><strong>{escape(c["ko_name"])} ({escape(c["name"])})</strong></a></td>'
        f'<td><span class="tier-pill tier-pill-{c["tier"].lower()}">{escape(c["tier"])}</span></td>'
        f'<td>{c["sc_top1"]}</td><td>{c["sc_rank20"]}</td>'
        f'<td>{c["hc_top1"]}</td><td>{c["hc_rank20"]}</td>'
        f'<td>{"레저렉션(D2R) 필수" if c["id"] == "warlock" else "1.14 / D2R 모두 가능"}</td></tr>'
        for c in sc_sorted
    )
    sec_ladder = (
        f'<section id="ko-ladder"><h2>전 {n_cls}직업 서버 검증 공포 영역 래더 수치 ({escape(updated)})</h2>'
        f'<p>소프트코어 1단 검증 클리어 {ls["sc_tier1_runs"]:,}회({ls["sc_tier1_players"]:,}명)와 하드코어 {ls["hc_tier1_runs"]:,}회({ls["hc_tier1_players"]:,}명)의 공식 서버 리플레이 데이터 기준입니다. '
        f'<strong>안내:</strong> 온라인 플레이는 2026년 12월 31일 종료되며, 2027년 1월 31일까지 <a href="{P}ko/#save">오프라인 복사</a>가 가능합니다. '
        f'영문 상세 데이터는 <a href="{P}tier-list/">English Tier List</a>에서 확인할 수 있습니다.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>직업</th><th>티어</th><th>SC 1위</th><th>SC 20위</th><th>HC 1위</th><th>HC 20위</th><th>필요 게임 파일</th></tr></thead>'
        f'<tbody>{ladder_rows}</tbody></table></div></section>'
    )

    cards = []
    for c in d['classes']:
        role, bld, merc, caut = ko_info[c['id']]
        detail_link = f'<a href="{P}warlock/">악마술사 30스킬·진화·장비 상세 가이드 →</a>' if c['id'] == 'warlock' else f'<a href="{P}builds/#{escape(c["id"])}">{escape(c["name"])} 영문 상세 빌드·스탯 →</a>'
        cards.append(
            f'<div class="class-card" id="ko-class-{escape(c["id"])}">'
            f'<div class="class-card-head"><span class="tier-pill tier-pill-{c["tier"].lower()}">{escape(c["tier"])}</span>'
            f'<h3>{escape(c["ko_name"])} ({escape(c["name"])}) <small>— {escape(role)}</small></h3></div>'
            f'<ul>'
            f'<li><strong>핵심 추천 빌드:</strong> {escape(bld)}</li>'
            f'<li><strong>추천 용병:</strong> {escape(merc)}</li>'
            f'<li><strong>검증 기록:</strong> 소프트코어 1위 {c["sc_top1"]}단(20위 {c["sc_rank20"]}단) · 하드코어 1위 {c["hc_top1"]}단</li>'
            f'<li><strong>주의사항:</strong> {escape(caut)}</li>'
            f'</ul><p>{detail_link}</p></div>'
        )
    sec_builds = (
        f'<section id="ko-builds"><h2>전 {n_cls}직업 추천 빌드 &amp; 용병 세팅</h2>'
        + ''.join(cards)
        + figure('run', 'D2 Survivors 전투 진행 및 몬스터 웨이브 화면', '', 1)
        + '</section>'
    )

    merc_rows = ''.join(
        f'<tr><td><strong>{escape(m["ko_name"])}</strong></td>'
        f'<td><span class="tier-pill tier-pill-{m["tier"].lower()}">{escape(m["tier"])}</span></td>'
        f'<td>{m["top1_picks"]} / {m["top1_total"]}</td>'
        f'<td>{escape(ko_merc_why[m["name"]])}</td></tr>'
        for m in d['mercenaries']
    )
    sec_mercs = (
        f'<section id="ko-mercs"><h2>용병 {n_mercs}종 티어표 (16개 직업 1위 채택률)</h2>'
        '<p>야영지의 카샤(Kashya)에게서 고용하며 단축키 <strong>O</strong>로 장비를 장착합니다. 용병이 쓰러져도 플레이 30초 후 자동 부활합니다.</p>'
        '<div class="table-wrap" tabindex="0"><table>'
        '<thead><tr><th>용병</th><th>티어</th><th>1위 채택</th><th>특징 및 추천 이유</th></tr></thead>'
        f'<tbody>{merc_rows}</tbody></table></div></section>'
    )

    sec_tips = (
        '<section id="ko-tips"><h2>공략 핵심 팁: 스킬 초기화·부적·엔드게임</h2>'
        '<ul>'
        '<li><strong>스킬 초기화 &amp; 직업 변경:</strong> 바알을 처음 처치하면 아카라(Akara)에게서 스킬 재선택(Re-draft)·능력치 초기화를 할 수 있습니다. 다른 직업으로 바꾸려면 모닥불 주변 영웅을 클릭하기만 하면 되며, 보관함·골드·찰시 등급은 모두 공유됩니다.</li>'
        '<li><strong>8×4 부적 창(H) &amp; 파괴 부적(Sunder):</strong> 부적은 일반 인벤토리가 아니라 <strong>H</strong>로 여는 8×4 부적 창에 넣어야만 적용됩니다. 지옥·공포 단계에서 드랍되는 6종 파괴 부적으로 면역을 95%로 깬 뒤, 피해 증폭·노화·적 저항 감소가 온전히 적용됩니다.</li>'
        f'<li><strong>엔드게임 파밍:</strong> 지옥 바알 처치 후 공포 영역(Terror 100 장인의 도구·Terror 300 지옥의 공성전)과 <a href="{P}the-siege/">공성전(The Siege)</a>, <a href="{P}ubers/">우버(애니참·횃불)</a>, <a href="{P}quests/">퀘스트 24종·카우방</a>으로 이어집니다.</li>'
        f'<li><strong>우버(지옥불 횃불 열쇠 &amp; 디아블로 클론):</strong> 열쇠는 공포 영역·공성전에서 백작(I막 8웨이브, 10%→29%)·소환사(II막 8웨이브, 13%→38%)·니흘라탁(V막 4웨이브, 12%→34%)이 드랍하며 지옥의 공성전은 1.5배입니다. 요르단의 반지 1개를 공포 영역이 열린 영웅으로 상인에게 팔면 다음 일반 공포 단계에서 디아블로 클론(어나이얼러스 확정 드랍)이 등장합니다 (<a href="{P}ubers/">열쇠 드롭률·우버 공략 →</a>).</li>'
        f'<li><strong>설치·세이브·렉 해결 &amp; 모바일:</strong> <a href="{P}ko/">한국어 설치·세이브·오프라인 복사 메인 가이드 →</a> · <a href="{P}ko/mobile/">모바일(폰·스팀 링크·스팀 덱) 플레이 가이드 →</a></li>'
        '</ul></section>'
    )

    fq_html = ''.join(
        f'<details class="d2-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in ko_builds_faq()
    )
    sec_faq = f'<section id="faq"><h2>자주 묻는 질문 (FAQ)</h2><div class="d2-faq">{fq_html}</div></section>'

    related = (
        '<section class="related"><h2>다음 가이드</h2>'
        f'<p><a href="{P}ko/">디아2 뱀서 설치·세이브·오프라인 복사 메인 가이드 →</a></p>'
        f'<p><a href="{P}ko/mobile/">D2 Survivors 모바일·스팀 링크·스팀 덱 가이드 →</a></p>'
        f'<p><a href="{P}warlock/">Warlock(악마술사) 30스킬·진화·전용 아이템 가이드 →</a></p>'
        f'<p><a href="{P}the-siege/">The Siege(공성전)·공포 영역·장인의 도구 가이드 →</a></p>'
        f'<p><a href="{P}tier-list/">English D2 Survivors Tier List (all 8 classes) →</a></p>'
        '</section>'
    )

    body = (
        head
        + f'<div class="article-layout">{toc}<article class="prose">'
        + sec_goals + sec_ladder + sec_builds + sec_mercs + sec_tips + sec_faq + related
        + '</article></div>'
    )
    return shell(P + 'ko/builds/', title, desc, body, lang='ko', fmt='tier').replace(
        'https://megabonk.org/assets/d2-survivors/original-menu-1280.webp',
        'https://megabonk.org/assets/d2-survivors/druid-select-1280.webp',
    )
