"""New high-demand Survivor: Ace guides (2026-12-25 buquan expansion).

Generates 7 standalone pages:
- /survivor-ace/ja/drones/
- /survivor-ace/ja/pilots-fighters/
- /survivor-ace/ja/guild-account-guide/
- /survivor-ace/tier-list/
- /survivor-ace/beginners-guide/
- /survivor-ace/zh-hant/pilots-fighters/
- /survivor-ace/ko/codes/
"""
from build_pokebonk import ext, section, table

P = '/survivor-ace/'
IMG = '/assets/survivor-ace/images/'
UPDATED = '2026-12-25'


def fig(filename, w, h, alt, eager=False):
    loading = 'eager' if eager else 'lazy'
    return (
        f'<figure class="game-image"><img src="{IMG}{filename}" '
        f'width="{w}" height="{h}" loading="{loading}" alt="{alt}"></figure>'
    )


def faq_block(heading, items):
    return (
        f'<section id="faq"><h2>{heading}</h2>'
        + ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in items)
        + '</section>'
    )


def ja_drones(shell):
    path = P + 'ja/drones/'
    title = 'ダダエース ドローン解放条件・最強ランキングと育成'
    desc = 'ダダエースのドローン解放条件（24章ウェーブ10）、全7種の最強ランキング、150%継承と無料リセット、ドローンキー入手先を解説。'
    quick_rows = [
        ['1位（最優先）', 'サンダーウィング', 'エピック', '150%（星10）', '上方向エネルギー場＋星4減速＋星10エリート/ボス追尾'],
        ['2位（高火力）', 'ファイアキャノン', 'エピック', '150%（星10）', '往復貫通パンチ＋星7壁反射＋星10会心時炎上'],
        ['つなぎ優秀', 'ブラスティー', 'エクセレント', '100%（星10）', '敵へ突進爆発＋星10連鎖爆破で雑魚処理向け'],
        ['つなぎ優秀', 'ボムレット', 'エクセレント', '100%（星10）', '直線レーザー＋星4巨大レーザー＋星10貫通化'],
        ['つなぎ優秀', 'センチネル', 'エクセレント', '100%（星10）', '最寄り敵へ自動ロック＋星7跳弾追尾'],
        ['つなぎ', 'ブレイズクラック', 'エクセレント', '100%（星10）', '斜め前方2方向弾＋星アップで弾数増加'],
        ['つなぎ', 'クイックファイア', 'エクセレント', '100%（星10）', '上方向へ高速連射＋星10連続弾数増加'],
    ]
    quick_tbl = table(['評価', 'ドローン名', 'レア度', '継承率上限', '主力スキルと強み'], quick_rows)

    parts = []
    unlock_html = (
        '<p>ドローンは<strong>メインステージ24のウェーブ10</strong>に到達すると解放されます（ウェーブ10で表示されない場合はチャプター24の最後までクリアしてください）。解放後はホーム画面下部<strong>「装備」タブ → 左端の「ドローン」アイコン</strong>から<strong>最大2機</strong>まで編成できます。</p>'
        '<p>ドローンは武器枠や戦闘中のスキル選択枠を消費せず自動で攻撃します。ステージ24まで届かない場合は、先にチャプター12解放のチップとチャプター20解放のパーツを装着し、装備を紫（エクセレント）以上に揃えて戦力を底上げするのが近道です。</p>'
        + fig('sa-drones-combat.webp', 760, 794, 'ダダエースの戦闘画面で自機の左右に2機の支援ドローンが並んで青い光線を上方向へ射撃している様子', eager=True)
    )
    parts.append(('unlock', 'ドローンはいつ解放される？装備と使い方', unlock_html))

    skills_rows = [
        ['サンダーウィング', '上方向へエネルギー場を展開', '範囲拡大・持続延長', '火力上昇＋敵の移動速度低下', '発動間隔短縮・ヒット間隔短縮', '減速強化＋エリートとボスを自動追尾'],
        ['ファイアキャノン', '往復する貫通パンチを前方発射', 'サイズ・弾速・火力上昇', 'クール短縮＋連続発射確率', '壁命中で小範囲の衝撃ダメージ', '炎の拳へ進化・飛距離で火力増＋会心時炎上'],
        ['ブラスティー', '敵に突進して爆発', '爆発中心部に追加ダメージ', '突進クール短縮', '爆発範囲とダメージ上昇', '爆発後に近くの敵へ追加突撃し連鎖爆発'],
        ['ボムレット', '上方向へ非貫通レーザー発射', 'レーザー持続時間延長', '数回ごとに巨大レーザー発射', 'クール短縮・ビーム幅拡大', 'レーザーが敵を貫通するよう進化'],
        ['センチネル', '最も近い敵を自動ロック攻撃', '命中時に確率で小爆発', 'ロック範囲・弾速・火力上昇', '確率で近くの敵1体へ跳弾', '確率で追加連射が発生'],
        ['ブレイズクラック', '斜め前方2方向へ弾を発射', '斜め弾の弾数増加', 'クールタイム短縮', '斜め弾の弾数がさらに増加', '弾サイズ拡大・火力上昇'],
        ['クイックファイア', '上方向へ自動射撃', '弾サイズ拡大・攻撃速度上昇', '前方弾数増加（単発火力は低下）', '攻撃クールタイム短縮', '連続発射弾数が増加'],
    ]
    skills_html = (
        '<p>Ver.1.6.0〜1.7.0 基準の全7ドローンは星1・星2・星4・星7・星10で専用スキルが解放されます。<strong>サンダーウィング</strong>と<strong>ファイアキャノン</strong>は最大星10で自機ステータスの<strong>150%</strong>（基礎攻撃+750／HP+4,500）を継承するため、長期育成の本命です。他のエクセレント5種は星10で100%継承（攻撃+500／HP+3,000）になります。</p>'
        + table(['ドローン', '星1', '星2', '星4', '星7', '星10'], skills_rows)
    )
    parts.append(('skills', '全7ドローンの星スキル比較表', skills_html))

    build_html = (
        '<p>ドローンは<strong>いつでも無料でリセット</strong>でき、星上げとレベル上げに使った素材が<strong>100%返還</strong>されます。エピック機体が揃う前に素材を温存する必要はありません。</p>'
        '<ol>'
        '<li><strong>序盤の2機編成：</strong>手元で最も星が高いエクセレント2機（ボムレット、ブラスティー、センチネルなど）に全素材を集中投資します。</li>'
        '<li><strong>サンダーウィング入手後：</strong>既存機体を100%リセットしてサンダーウィングへ移し、1機目に固定します（星4の減速から実用度が急上昇）。</li>'
        '<li><strong>2機目の選び方：</strong>ファイアキャノンの星が伸びていれば2機目に採用し、低星の間は高星のエクセレント機体で繋ぎます。</li>'
        '<li><strong>コレクションと増幅：</strong>星を上げた履歴は「ドローンコレクション」で全体の常時ダメージ上昇に寄与するため、未編成の機体も星上げが無駄になりません。</li>'
        '</ol>'
        + fig('sa-talent-research.webp', 760, 828, 'ダダエースの強化画面に表示された火力強化カードと育成ツリー一覧')
    )
    parts.append(('upgrade', 'おすすめの育て方と100%無料リセット活用', build_html))

    obtain_rows = [
        ['ドローン補給ボックス', 'ドローンキーまたはダイヤ', '本体または欠片（30個で合成）が排出。無料配布のドローンキー分で回し、ダイヤ消費はイベント優先が安全'],
        ['星海釣り祭などのイベント交換所', '釣り券・イベント通貨', '確実に狙いの機体を回収可能。星海釣り祭では累計222kg到達後にサンダーウィングやドローンキー（釣り券90,000枚）が交換対象'],
        ['ギフトコード・パス報酬', '配布キー・量子キー', '最新コードと7日間カーニバル／バトルパス報酬を回収して育成素材を補充'],
    ]
    obtain_html = (
        '<p>ドローン補給ボックスは狙いのエピック機体を一点引きしにくいため、無課金・微課金は<strong>イベント交換所でサンダーウィングやドローンキーを確保する</strong>ルートが最も確実です。</p>'
        + table(['入手ルート', '必要アイテム', '進め方のポイント'], obtain_rows)
        + f'<p>武器やS級装備の優先度、チャプター別の全解放条件は <a href="{P}ja/weapons-equipment/">最強武器・最強装備おすすめ</a>、パイロットとファイターの組み合わせは <a href="{P}ja/pilots-fighters/">最強パイロット・ファイター一覧</a> をあわせて確認してください。</p>'
    )
    parts.append(('obtain', 'ドローンキーとエピックドローンの入手方法', obtain_html))

    faqs = [
        ('ダダエースのドローンはいつ解放されますか？', 'メインステージ24のウェーブ10に到達すると解放されます。ウェーブ10で開かない場合はチャプター24をクリアすると装備タブ左端のドローン枠が使えるようになります。'),
        ('最強のおすすめドローンはどれですか？', 'エピックのサンダーウィングが1位、ファイアキャノンが2位です。どちらも星10で自機ステータス継承率が150%に達し、サンダーウィングは減速とボス追尾、ファイアキャノンは貫通と炎上で高難度に適しています。'),
        ('育てたドローンはリセットできますか？', 'はい。ドローンはいつでも星1・レベル1へリセットでき、強化に使った星上げ素材と育成素材は100%返還されるため、序盤は手持ちのエクセレント機体に集中投資して問題ありません。'),
    ]

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・ドローン攻略</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · ドローン</span><h1>ダダエースのドローン解放条件と最強ランキング</h1>'
        f'<p class="answer">ドローンはメインステージ24のウェーブ10で解放され、最大2機まで同時装備できます。最強1位は減速・追尾フィールドを持つエピックの「サンダーウィング」、2位は貫通パンチと炎上を持つ「ファイアキャノン」（いずれも星10継承率150%）です。育成素材は100%無料リセットできるため、揃うまでは高星のエクセレント機体を育てて問題ありません。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>'
        f'<p><a href="{P}tier-list/" lang="en">English Tier List &amp; Drones →</a> · <a href="{P}zh-hant/pilots-fighters/" lang="zh-Hant">繁中戰機與僚機攻略 →</a></p>'
        f'{quick_tbl}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('よくある質問（ドローン）', faqs)
        + f'<section class="related"><h2>関連ガイド</h2><a href="{P}ja/weapons-equipment/">ダダエース最強武器・最強装備 →</a><a href="{P}ja/pilots-fighters/">最強パイロット・ファイター一覧 →</a><a href="{P}ja/guild-account-guide/">ギルド・引き継ぎ・リセマラ解説 →</a><a href="{P}ja/codes/">最新ギフトコード一覧 →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='ja', content=True, image=IMG + 'sa-drones-combat.webp', fmt='entry')


def ja_pilots_fighters(shell):
    path = P + 'ja/pilots-fighters/'
    title = 'ダダエース 最強パイロット・ファイター一覧とおすすめ'
    desc = 'ダダエースの最強パイロットと全10ファイター（ナイトメア・ファントム・ダークナイト等）の星スキル、武器相性、Ver1.7.0新キャラを整理。'
    quick_rows = [
        ['S（最優先）', 'ナイトメア', 'ファイター', '夢境バフ＋全体崩壊＋最高HP敵への単体大火力（星5 ATK+500）'],
        ['S（最優先）', 'ファントム', 'ファイター', '16秒ごとに5秒間攻撃+50%・回避+30%、回避でCT短縮（星5 ATK+500）'],
        ['S（最上位）', 'マスターカピ', 'パイロット', 'エネルギーブレード特化。範囲拡大＋残存剣気でボス火力が高い'],
        ['S（最上位）', 'エースボディーガード', 'パイロット', 'フロストソー特化。刃拡大と回転加速で雑魚密集に強い'],
        ['S（最上位）', 'ヴァンパイア伯爵', 'パイロット', '灼熱ビーム特化。ビーム屈折回数増で雑魚とボスを同時削り'],
        ['S（最上位）', 'ディスコスター', 'パイロット', 'マグストームキャノン特化。15秒ごとに攻撃・回避大幅上昇'],
    ]
    quick_tbl = table(['Tier', '名前', '枠', '強みと採用理由'], quick_rows)

    parts = []
    f_rows = [
        ['S', 'ナイトメア', '悪夢降臨（星ごとに固有強化）', '+500', '雪原探検（Ver.1.7.0）等で登場。夢境中の攻速バフ、終了時の全画面攻撃、高HP敵狙撃がすべて揃う最上位機体'],
        ['S', 'ファントム', '幻影（16秒ごとに5秒間ATK+50%・回避+30%）', '+500', '星2で回避成功ごとにCT-3秒、星3でレーザー斉射。冬灯りの願い星イベント報酬対象'],
        ['A', 'ダークナイト', '居合斬り（15秒ごとに前方剣気）', '+500', '星3で次元斬＋ATK最大+30%累積、星4でCT-4秒。安定した継続火力'],
        ['A', 'スコーピオン', '致命の毒針（15秒ごとに毒レーザー5秒）', '+500', '星3でダメージ時に確率で腐食付与、星5で連続照射最大+100%。酸属性ビルドと高相性'],
        ['A', 'ファルコン', 'ファルコンストライク（12秒ごとにミサイル斉射）', '+400', 'ギルド育成で入手しやすい無課金有力機。星5でCT-3秒'],
        ['B', 'エンジェル', 'ラディアンス（15秒ごとに光弾斉射）', '+400', '星3で光弾会心時にHP回復（毎秒1回上限）が付き耐久寄り'],
        ['B', 'ナイトブレード', '放射パルス（被弾時に全画面衝撃波）', '+400', '星3で画面上の修理キット自動回収、被弾時の立て直しに便利'],
        ['C', 'ガーディアン／レンジャー', '固有スキルなし', '+400', '星上げは基礎ATKのみ。スキル持ち機体が入手できたら交代'],
        ['C', 'ヴァンガード', '固有スキルなし（事前登録100万人報酬）', '+150', '序盤の繋ぎ専用。最終ATK上限が低いため長期投資は非推奨'],
    ]
    fighters_html = (
        '<p>ファイター（戦闘機）は星1で固有スキルが解放され、星2〜5でスキル効果と基礎ATKが伸びます。Ver.1.7.0 基準の環境トップは<strong>ナイトメア</strong>と<strong>ファントム</strong>の2機です。無課金で早期に確保しやすい<strong>ファルコン</strong>や<strong>スコーピオン</strong>を繋ぎにしつつ、イベントでファントム／ナイトメアを狙うのが効率的です。</p>'
        + table(['Tier', 'ファイター名', '固有スキル', '星5 ATK', '評価と入手目安'], f_rows)
        + fig('sa-boss-dodge.webp', 760, 811, 'ダダエースのボス戦でピンク色の戦闘機が赤い弾幕を避けながら前方へ射撃する画面', eager=True)
    )
    parts.append(('fighters', '最強ファイター（機体）ランキング＆全10機スキル概要', fighters_html))

    p_rows = [
        ['S', 'マスターカピ', 'エネルギーブレード', 'エネルギー', '剣気の範囲拡大＋残存剣気が追加攻撃。高難度ボス戦の主力'],
        ['S', 'エースボディーガード', 'フロストソー', '氷', '鋸刃拡大＋周囲の敵が多いほど回転加速。密集ウェーブ処理に最強クラス'],
        ['S', 'ヴァンパイア伯爵', '灼熱ビーム', '炎', 'ビームの屈折回数増加と連鎖燃焼で雑魚とボスを同時処理'],
        ['S', 'ディスコスター', 'マグストームキャノン', '電磁', '一定間隔で攻撃速度・ダメージ・回避率が大幅上昇する瞬間火力型'],
        ['A', 'ウサギ警官', 'アークブラスター', '電磁', '命中時に雷被ダメ増・攻速減デバフを付与し雷編成を底上げ'],
        ['A', '毒丸', 'アシッドガン', '酸', '敵撃破時に腐食クナイを飛ばして酸ビルドの雑魚処理力を補う'],
        ['A', 'パンク・タマユキ', 'フロストブレード', '氷', '刃サイズ拡大＋デバフ敵への特効と会心氷爆'],
        ['A', 'ファラオ・レツ（Ver.1.7.0）', '爆燃ミサイル', '炎', '日冕斉射でソーラービーム追撃＋爆発燃焼へ強化'],
        ['A', 'バウンティハンター（Ver.1.7.0）', '高エネルギーレーザー', 'エネルギー', '照射時間延長と継続ダメージ上昇で対ボス貫通火力を強化'],
        ['A', 'マミーニャン／木乃伊アミュ（Ver.1.7.0）', '速射キャノン', '物理', '数発ごとに大型・高会心の崩壊弾頭を発射し物理編成を強化'],
    ]
    pilots_html = (
        '<p>パイロットは星1ごとに<strong>対応属性ダメージ+10%・会心ダメージ+10%</strong>（星5で各+50%）を獲得し、星1で専用スキルが解放されます。自分の主力武器と同じ属性・対象武器のパイロットを1名に絞って星上げすることが最重要です（低Tierでも星が進んだパイロットの方が無凸Sより実戦火力は高くなります）。</p>'
        + table(['評価', 'パイロット名', '対応武器', '属性', '専用スキルの特徴'], p_rows)
        + '<p><strong>変更場所：</strong>ホーム下部「装備」タブ → 中央「パイロット」アイコンから「出撃中」を切り替えます（チャプター1クリアで解放）。2026年12月22日〜2027年1月5日のクリスマスイベント「冬灯りの願い星」（開服8日目＋第21章参加）では、トナカイカウボーイ・サプライズウサキラ・カピマスターおよび機体ファントムが報酬ラインナップに含まれています。</p>'
        + fig('sa-weapon-draft-ja.webp', 760, 828, 'ダダエースの初期武器選択画面に表示されたエネルギーブレード、速射キャノン、マグストームキャノンと各属性アイコン')
    )
    parts.append(('pilots', '最強パイロットランキング＆武器シナジー表', pilots_html))

    tips_html = (
        '<ul>'
        '<li><strong>武器とパイロットの属性を統一する：</strong>星5パイロットの属性+50%は同属性武器にのみ乗るため、武器スキン・パイロット・主力武器の属性を合わせます。</li>'
        '<li><strong>1点集中で星上げする：</strong>Ver.1.3.0以降、武器は3枠・パイロットスキルは6枠まで拡張されましたが、育成リソースはまずメイン1名へ集中させてください。</li>'
        '<li><strong>イベント交換所を優先：</strong>高レアのパイロットやファントム／ナイトメアは「星海釣り祭」「雪原探検」「冬灯りの願い星」などのイベント交換が最も確実です。</li>'
        '</ul>'
    )
    parts.append(('synergy', '編成と育成の優先ルール', tips_html))

    faqs = [
        ('ダダエースの最強ファイター（機体）はどれですか？', 'Ver.1.7.0時点ではナイトメアとファントムが最上位です。ナイトメアは全体攻撃と高HP狙撃の両方を備え、ファントムは16秒ごとの攻撃+50%・回避+30%バフと回避によるCT短縮が強力です。'),
        ('最強パイロットは誰を優先すべきですか？', '汎用ランキング最上位はマスターカピ、エースボディーガード、ヴァンパイア伯爵、ディスコスターの4名です。ただし自分が星上げ済みの主力武器と同じ属性・対象武器のパイロットを優先する方が火力が伸びます。'),
        ('Ver.1.7.0で追加された新パイロットは？', '雪原探検（Ver.1.7.0）にあわせ、物理の崩壊弾頭型、炎のファラオ・レツ（爆燃ミサイル対応）、エネルギーのバウンティハンター（高エネルギーレーザー対応）の3名が追加されました。'),
    ]

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・パイロット＆ファイター</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · キャラ＆機体</span><h1>ダダエース最強パイロット・ファイターランキング一覧</h1>'
        f'<p class="answer">ファイターは「ナイトメア」と「ファントム」がSランク最優先、パイロットは主力武器に合わせて「マスターカピ」「エースボディーガード」「ヴァンパイア伯爵」「ディスコスター」から1名へ集中育成するのが最短です。星5で属性ダメージ+50%・会心ダメージ+50%が付くため、主力武器と属性を一致させてください。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>'
        f'<p><a href="{P}zh-hant/pilots-fighters/" lang="zh-Hant">繁體中文：戰機、駕駛員與僚機推薦 →</a> · <a href="{P}tier-list/" lang="en">English Tier List →</a></p>'
        f'{quick_tbl}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('よくある質問（パイロット・ファイター）', faqs)
        + f'<section class="related"><h2>関連ガイド</h2><a href="{P}ja/drones/">ドローン解放条件・最強ランキング →</a><a href="{P}ja/weapons-equipment/">最強武器・最強装備おすすめ →</a><a href="{P}ja/beginners-guide/">日本語・序盤攻略 →</a><a href="{P}ja/codes/">最新ギフトコード一覧 →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='ja', content=True, image=IMG + 'sa-boss-dodge.webp', fmt='entry')


def ja_guild_account(shell):
    path = P + 'ja/guild-account-guide/'
    title = 'ダダエース ギルド・引き継ぎ・リセマラ・ジェム使い道'
    desc = 'ダダエースのギルド脱退4時間制限とショップ優先度、Survivor: Ace IDでのデータ引き継ぎ、リセマラ非推奨の理由、ジェム・スターコイン使い道を解説。'
    parts = []
    guild_html = (
        '<p>ギルドに加入すると<strong>ギルドボス報酬・ギルドショップ・ギルド育成特典（Lv.7でファルコン解放など）</strong>が利用でき、無課金の育成速度が大きく変わります。</p>'
        '<ul>'
        '<li><strong>ギルドの抜け方・脱退クールタイム：</strong>ギルド画面のメンバー一覧や管理メニューから脱退できます。攻略情報では脱退後に<strong>次のギルド加入・新規作成まで4時間のクールタイム</strong>があると案内されているため、イベントやギルドボス集計直前の移動は避け、ゲーム内の確認ダイアログも確認してください。</li>'
        '<li><strong>サーバーとクロスサーバー制限：</strong>基本は同一サーバーのギルドのみ参加可能ですが、<strong>サーバー開設32日以上</strong>の区画では「クロスサーバー（賽区互通）」が自動解放され、同一エリア内の他サーバーギルドにも申請できます。</li>'
        '<li><strong>ギルドショップ優先度：</strong>隕石チケット・エースキー・チップキーを優先交換し、毎日ギルド活躍度を回収してください。</li>'
        '</ul>'
    )
    parts.append(('guild', 'ギルド加入メリット・抜け方（4時間制限）とショップ', guild_html))

    transfer_html = (
        '<p>機種変更やデータ消失対策には、設定画面から<strong>「Survivor: Ace ID」へメールアドレスを登録</strong>し、新端末で同じ ID にログインして引き継ぐ手順が案内されています。</p>'
        '<ol>'
        '<li>現在の端末で左上メニュー → <strong>設定</strong>を開く。</li>'
        '<li><strong>Survivor: Ace ID</strong>（連携設定）でメールアドレス登録を完了し、プロフィール上の<strong>ユーザーID（俗にゴリラIDと呼ばれる識別番号）</strong>をスクリーンショットで控える。</li>'
        '<li>新しい端末でアプリを起動し、同じ Survivor: Ace ID で元のサーバーへログインする。</li>'
        '</ol>'
        '<p><strong>注意点：</strong>攻略情報では異なるサーバーを選ぶと新規データになる場合があると案内されているため、移行時は元のサーバー選択を必ず確認してください。引き継ぎ設定前のアプリ削除はデータ消失につながる恐れがあるため避け、復旧が必要な場合は '
        f'{ext("https://support.survivor-ace.com/", "Survivor: Ace 公式サポート")} へユーザーIDを添えて問い合わせます。</p>'
        + fig('sa-talent-research.webp', 760, 828, 'ダダエースの育成画面に表示された天賦と研究タブの切り替え表示', eager=True)
    )
    parts.append(('transfer', 'データ引き継ぎ方法（Survivor: Ace ID／ゴリラID）', transfer_html))

    reroll_rows = [
        ['1周の所要時間', '約15分（ステージ1〜2を手動攻略）', 'オート機能がなく、途中で負けるとやり直し'],
        ['1周のガチャ回数', '合計4回（エース箱2回＋エリート箱2回）', 'コード併用でもエース装備箱の回数は増えない'],
        ['最高レア排出率', '0.05%（約2,000分の1）', '2回で引ける確率は約0.1%と極めて低い'],
        ['やり直し上限', 'サーバー変更回数に制限あり', '新サーバー枠が尽きるとリセット不可'],
    ]
    reroll_html = (
        '<p>結論として<strong>ダダエースはリセマラ非推奨</strong>です。11種の主力武器はチャプター進行で順次解放され、装備は後から100%無損で降格（素材返還）できるため、最新ギフトコードを受け取って早めに巡回（パトロール）報酬と7日間カーニバルを進める方が確実に強くなります。</p>'
        + table(['項目', '条件目安', 'リセマラ非推奨の理由'], reroll_rows)
    )
    parts.append(('reroll', 'リセマラは必要？非推奨の理由と数値', reroll_html))

    curr_rows = [
        ['ジェム（ダイヤ）', 'イベントの割引キー（週次2,100ダイヤ/10本など）やS級装備・パイロット交換イベント', '通常価格（3,000ダイヤ/10連）の常設単発・10連に即消費しない'],
        ['スターコイン', 'スターコインショップで限定の星核・週次キーを最優先、次点でコレクション', '通常周回で集まる一般素材には使わない'],
        ['量子キー', '星海釣り祭交換所（釣り券90,000枚等）・バトルパス・イベント交換で集める', '使用前にゲーム内のアイテム説明で対象ガチャを確認する'],
        ['パーツ（20章解放）', '極限サバイバルの生存時間報酬でパーツ宝箱を回収', '主力武器と火力・耐久枠へ優先装着'],
        ['PC・iPad対応', 'Google PlayでWindows対応表記あり、App StoreはiPhone（iOS 15.0以降）表記', 'Apple M1以降のMacは動作可だがmacOS未検証表記'],
    ]
    curr_html = (
        '<p>無課金・微課金で戦力を伸ばすには、毎日やるべきこと（巡回報酬回収・7日間カーニバル・ギルド任務・極限サバイバル）を欠かさず、通貨を割引イベントへ集中させるのが鉄則です。なお、イベント専用通貨（釣り券・紅石など）はイベント終了時に期限切れで消滅するため期間内に使い切ってください。</p>'
        + table(['項目・通貨', 'おすすめの使い道・入手先', '注意点'], curr_rows)
        + fig('sa-weapons-firepower.webp', 760, 811, 'ダダエースの戦闘画面で自機が中央の縦ビームと多数の金色の弾体で敵編隊を攻撃している様子')
    )
    parts.append(('currency', 'ジェム・スターコイン・量子キー・パーツの優先度とPC対応', curr_html))

    faqs = [
        ('ダダエースでギルドを脱退するとどうなりますか？', '攻略情報では脱退後に次のギルド加入または新規作成まで4時間のクールタイムがあると案内されています。最終仕様はゲーム内の脱退確認表示を確認し、イベント集計直前の移動は避けてください。'),
        ('機種変更のデータ引き継ぎ方法は？', 'ゲーム内設定の「Survivor: Ace ID」にメールアドレスを登録しておき、新しい端末で同じID・同じサーバーへログインします。万一の復旧問い合わせに備え、プロフィール画面のユーザーIDも控えておくと安全です。'),
        ('ダダエースはリセマラした方がいいですか？', 'リセマラは非推奨です。ステージ2クリアまで約15分かかり、通常ガチャ4回（エース装備箱2回＋エリート装備箱2回）のうちエース装備箱の最高レア単発率は0.05%（2回合計で約0.1%）のため、そのまま進める方が効率的です。'),
    ]

    toc = '<aside class="toc" aria-label="目次"><strong>目次</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 日本語・ギルド＆引き継ぎ</nav>'
        f'<header class="article-head" id="guide"><span class="tag">ダダエース · システム攻略</span><h1>ダダエースのギルド・引き継ぎ・リセマラ・ジェム使い道</h1>'
        f'<p class="answer">ギルド脱退時は攻略情報で再加入クールタイム（約4時間目安・ゲーム内表示を要確認）が案内されており、サーバー開設32日以降はクロスサーバーギルドにも対応します。機種変更は設定の「Survivor: Ace ID」へメール登録して同IDで引き継ぎます。リセマラは1周約15分・エース箱2回（単発0.05%）のため非推奨で、ジェムとスターコインは割引キーや星核・S装備イベントへ温存するのが最善です。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>'
        f'<p><a href="{P}beginners-guide/" lang="en">English Beginner Guide →</a> · <a href="{P}ja/beginners-guide/">日本語・序盤攻略 →</a></p></header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('よくある質問（ギルド・引き継ぎ・リセマラ）', faqs)
        + f'<section class="related"><h2>関連ガイド</h2><a href="{P}ja/drones/">ドローン解放条件・最強ランキング →</a><a href="{P}ja/pilots-fighters/">最強パイロット・ファイター一覧 →</a><a href="{P}ja/weapons-equipment/">最強武器・最強装備おすすめ →</a><a href="{P}ja/codes/">最新ギフトコード一覧 →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='ja', content=True, image=IMG + 'sa-talent-research.webp', fmt='other')


def en_tier_list(shell):
    path = P + 'tier-list/'
    title = 'Survivor: Ace Tier List — Weapons, Fighters & Drones'
    desc = 'Complete Survivor: Ace tier list for v1.7.0: 11 base weapons, 10 fighters, best pilots, 7 drones (150% inheritance) and Ace Flight gear perks.'
    quick_rows = [
        ['S-Tier Weapons', 'Rapid Autocannon · HE Missile · Arc Blaster', 'Best all-round scaling across both boss bursts and dense waves'],
        ['S-Tier Fighters', 'Nightmare · Phantom', '+500 ATK at 5-star; full-screen Nightmare skills or +50% ATK / +30% Dodge state'],
        ['S-Tier Drones', 'Thunderwing · Cannon', 'Inherit 150% of fighter stats at 10-star (vs. 100% for other 5 drones)'],
        ['Best Gear Set', 'Ace Flight (Helmet, Suit, Boots priority)', 'Only set scaling to Chaos rarity; provides shield, Berserk drops and lethal revive'],
    ]
    quick_tbl = table(['Category', 'Top picks (v1.7.0)', 'Why they lead'], quick_rows)

    parts = []
    w_rows = [
        ['S', 'Rapid Autocannon', 'Physical', 'Full Barrage (2x shots) + Blast Rounds (crit explosions) + Ricochet/Split'],
        ['S', 'HE Missile', 'Fire', 'Tracking AoE; Charged Warhead cuts other weapon cooldowns by 10% on kills; Nuke or Cluster Bomb'],
        ['S', 'Arc Blaster', 'Lightning', 'Chain lightning with Escalating Thunder; EM Jamming deletes bullets; Arc Siphon heals on crits'],
        ['A', 'Corrosive Black Hole', 'Poison', 'Pulls crowds; Gravity Corrosion slows enemy bullets; Mass Collapse punishes bosses'],
        ['A', 'Scorch Ray', 'Fire', 'Extreme Range hits full screen; Melting Focus ramps single-target damage up to 250%'],
        ['A', 'Frost Sawblade', 'Ice', 'Zero-cooldown orbiting saws; Hardened Sawblade blocks bullets at 3-star'],
        ['A', 'High-Energy Laser', 'Energy', 'Line piercing + Charge Laser single-target ramp; Overload Barrier gives 30% damage reduction'],
        ['B', 'Energy Blade', 'Energy', 'High burst and Counterflow Blade bullet-clearing sustain, but short range raises risk'],
        ['B', 'Acid Launcher', 'Poison', 'Strong late-game boss melting (Devouring Acid up to 200%) with Agent Crunch + Scorpion, slower start'],
        ['B', 'Magstorm Cannon', 'Lightning', 'Wide frontal cone and hit-heal utility; excels in early crowd clear, requires mid-close range'],
        ['B', 'Frost Blades', 'Ice', 'Easy auto-tracking and freeze for dodging; lower ceiling than S-tier picks'],
    ]
    w_html = (
        '<p>Rankings combine v1.6.0–1.7.0 weapon upgrade pools with late-chapter survival and boss clear performance. Three new weapons were announced in v1.7.0 store notes without full English upgrade trees yet, so this table tracks the verified 11-weapon baseline. Always remember: <strong>a higher-star weapon paired with a matching-element pilot beats an unupgraded S-tier pick</strong>.</p>'
        + table(['Tier', 'Weapon', 'Element', 'Key breakthroughs & role'], w_rows)
        + fig('sa-weapons-firepower.webp', 760, 811, 'Survivor: Ace combat run showing a vertical center laser beam, golden projectile volleys and explosions across enemy waves', eager=True)
    )
    parts.append(('weapons', 'Weapon Tier List (All 11 Base Weapons)', w_html))

    f_rows = [
        ['S', 'Nightmare', 'Nightmare Descends', '+500', 'New Dreaming buff + Dream Collapse screen nuke + Purple Moonfall highest-HP strike (Snow Expedition)'],
        ['S', 'Phantom', 'Phantom State', '+500', '1-star: +50% ATK & +30% Dodge for 5s every 16s; 2-star: each dodge cuts CD by 3s; 3-star: laser barrage (Cozy Winter Wish reward)'],
        ['A', 'Black Knight', 'Iaido Slash', '+500', 'Forward slash every 15s; 3-star Dimensional Slash stacks up to +30% ATK'],
        ['A', 'Scorpion', 'Deadly Stinger', '+500', '5s Toxic Laser every 15s (7s at 4-star); applies Corrosion for poison builds'],
        ['A', 'Falcon', 'Falcon Strike', '+400', 'Homing missile volley every 12s (9s at 5-star); reliable F2P Guild unlock'],
        ['B', 'Angel', 'Radiance', '+400', 'Light Shot volley every 15s; 3-star restores HP on Light Shot crits'],
        ['B', 'Night Blade', 'Radiation Pulse', '+400', 'Screen-wide pulse when hit; 3-star auto-collects Repair Kits'],
        ['C', 'Guardian / Ranger', 'None', '+400', 'Flat ATK only; replace once any skill fighter unlocks'],
        ['C', 'Vanguard', 'None', '+150', 'Pre-registration starter plane; lowest 5-star ATK cap'],
    ]
    parts.append(('fighters', 'Fighter Tier List (All 10 Planes — Skill Summary)', '<p>Seven fighters unlock a 5-star plane skill starting at 1-star (while Guardian, Ranger and Vanguard only add flat ATK). Plane skills run on independent timers alongside your weapons.</p>' + table(['Tier', 'Fighter', 'Plane skill', '5-Star ATK', 'Key star highlights'], f_rows)))

    p_rows = [
        ['Adventurer Meow / Mummy Meow', 'Rapid Autocannon', 'Physical', 'Sweeping Spray (spread) / Collapse Warhead (heavy crit rounds)'],
        ['Alie / Pharaoh Blaze', 'HE Missile', 'Fire', 'Hive Volley (extra missiles) / Corona Salvo (Solar Beams + Explosive Burn)'],
        ['Sparkle Bunny / Officer Bunny', 'Arc Blaster', 'Lightning', 'Electromagnetic Core (auto arcs) / Arc Ticket (lightning damage debuff)'],
        ['Master Capy', 'Energy Blade', 'Energy', 'Lingering Sword Intent (extra sword zones; top boss burst for Energy Blade)'],
        ['Ace Bodyguard', 'Frost Sawblade', 'Ice', 'Frost Saw Guardian (larger, faster saws in heavy swarms)'],
        ['Vampire Count', 'Scorch Ray', 'Fire', 'Scorching Chain (extra beam refractions for wave + boss damage)'],
        ['Disco Superstar', 'Magstorm Cannon', 'Lightning', 'Deadly Beat (+ATK speed, +DMG, +Dodge state; dodge resets cooldown at 4-star)'],
        ['Bounty Hunter', 'High-Energy Laser', 'Energy', 'Beam Focus (longer laser duration and ramping damage)'],
        ['Agent Crunch / Poison Pill', 'Acid Launcher', 'Poison', 'Acid Rain Assault (extra giant acid rounds) / Corrosive Kunai'],
    ]
    parts.append(('pilots', 'Best Pilots by Signature Weapon', '<p>Every pilot adds +10% element damage and +10% Crit Damage per star (+50% each at 5-star), except Cowboy Meow (+500 flat ATK). Match your pilot element to your main weapon and focus stars on one carry pilot first.</p>' + table(['Pilot', 'Signature weapon', 'Element', 'Exclusive skill'], p_rows)))

    d_rows = [
        ['S', 'Thunderwing', '150% (ATK+750, HP+4,500)', 'Upward Energy Field; slows enemies at 4-star and tracks Elites/Bosses at 10-star'],
        ['S', 'Cannon', '150% (ATK+750, HP+4,500)', 'Piercing boomerang gauntlet; Wall Rebound at 7-star and Flaming Fist ignite at 10-star'],
        ['A', 'Blastie', '100% (ATK+500, HP+3,000)', 'Charges and explodes; 10-star chains extra explosions across nearby mobs'],
        ['A', 'Boomlet', '100% (ATK+500, HP+3,000)', 'Upward laser beam; Giant Laser at 4-star and full piercing at 10-star'],
        ['A', 'Sentinel', '100% (ATK+500, HP+3,000)', 'Auto-locks nearest enemy; ricochets at 7-star and bonus shot at 10-star'],
        ['B', 'Blazecrack / Quickfire', '100% (ATK+500, HP+3,000)', 'Early diagonal or upward volley drones; fine placeholders until Epic drones unlock'],
    ]
    d_html = (
        '<p>Drones unlock at <strong>Chapter 24 Wave 10</strong> (or Chapter 24 clear) and you can deploy <strong>2 drones</strong> at once. Resetting any drone refunds <strong>100% of star and level materials</strong>, so upgrade your highest-star Excellent drone right away and transfer everything to Thunderwing or Cannon once unlocked.</p>'
        + table(['Tier', 'Drone', '10-Star Inheritance', 'Skill highlights'], d_rows)
        + fig('sa-drones-combat.webp', 760, 794, 'Two support drones firing vertical blue beams alongside the main aircraft in Survivor: Ace')
    )
    parts.append(('drones', 'Drone Tier List (All 7 Drones)', d_html))

    g_rows = [
        ['Best in Slot', 'Ace Flight', 'Helmet, Suit, Boots first (then Necklace, Gloves)', 'Only set reaching Chaos rarity. Suit gives damage reduction + bullet shield; Boots give a lethal-hit revive + 2s invincibility; Helmet drops Berserk packs.'],
        ['F2P Ranged', 'Long-Range Tactical', 'Gloves, Necklace, Helmet', 'Higher damage and crit rate at long distance; pairs cleanly with Rapid Autocannon, HE Missile and High-Energy Laser.'],
        ['F2P Cooldown', 'Turbo Charge / Rapid Charge', 'Necklace, Gloves, Suit, Boots', 'Cuts highest-level weapon cooldown and adds cooldown reset chances; strong with single-weapon breakthrough runs.'],
        ['F2P Close / AoE', 'Vanguard / Overload Power', 'Boots (wave heal / max HP per kills)', 'Vanguard rewards close-range Energy Blade builds; Overload Power scales AoE radius and max HP per 50 kills.'],
    ]
    parts.append(('gear', 'Best Chip Sets & Gear Priority', '<p>Gear uses 5 chip slots (Helmet, Gloves, Suit, Necklace, Boots). Merge 5 identical-slot chips of the same rarity to upgrade, and downgrade freely with 100% blueprint refund when switching sets.</p>' + table(['Role', 'Chip set', 'Priority slots', 'Core perks'], g_rows)))

    faqs = [
        ('What is the best weapon in Survivor: Ace?', 'Rapid Autocannon, HE Missile and Arc Blaster are the strongest all-round weapons across both waves and bosses. For bullet-heavy late chapters, Energy Blade (Counterflow Blade) and Frost Sawblade are top defensive picks.'),
        ('What are the best fighter and drone in Survivor: Ace?', 'Nightmare and Phantom lead the fighter tier list. For drones, Thunderwing and Cannon are clear top picks because they inherit 150% of your fighter stats at 10 stars instead of 100%.'),
        ('Can I reset drones and gear without losing materials?', 'Yes. Drone resets refund 100% of star and level materials, and equipment supports lossless downgrading back to blueprints and fodder chips, so upgrading F2P placeholders never wastes resources.'),
    ]

    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Tier List</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Tier List</span><h1>Survivor: Ace Tier List: Best Weapons, Fighters, Pilots &amp; Drones</h1>'
        f'<p class="answer">For Patch v1.7.0, the top all-round weapons are Rapid Autocannon, HE Missile and Arc Blaster; Nightmare and Phantom lead fighters; Thunderwing and Cannon are the best drones (150% stat inheritance at 10-star); and Ace Flight Helmet, Suit and Boots form the strongest survival gear core.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>'
        f'<p><a href="{P}beginners-guide/">English Beginner’s Guide →</a> · <a href="{P}codes/">Active Gift Codes →</a></p>'
        f'{quick_tbl}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('Survivor: Ace Tier List FAQ', faqs)
        + f'<section class="related"><h2>Next guides</h2><a href="{P}beginners-guide/">Beginner’s Guide (EN) →</a><a href="{P}codes/">Gift Codes (Dec 2026) →</a><a href="{P}ja/drones/" lang="ja">日本語：ドローン最強 →</a><a href="{P}zh-hant/weapons-equipment/" lang="zh-Hant">繁中武器與裝備推薦 →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='en', content=True, image=IMG + 'sa-weapons-firepower.webp', fmt='entry')


def en_beginners_guide(shell):
    path = P + 'beginners-guide/'
    title = 'Survivor: Ace Beginner’s Guide — Breakthroughs & Tips'
    desc = 'Start Survivor: Ace fast: single-weapon breakthroughs, +30%/-60% element matchups, chapter unlocks (Ch. 1–24), best in-run chips and F2P spending.'
    first_steps = (
        '<ol>'
        '<li><strong>Redeem active codes first:</strong> Claim <code>WS1222</code> (before Dec 27), <code>XMASGIFT</code> (Dec 25) and the 12 permanent codes on our <a href="/survivor-ace/codes/">Gift Codes page</a> for instant keys, blueprints and gems.</li>'
        '<li><strong>Focus 1–2 weapons to breakthrough:</strong> Unlike Survivor.io, you do not need a matching passive. Picking the same weapon repeatedly triggers a branching breakthrough on the 3rd pick.</li>'
        '<li><strong>Check enemy element icons before drafting:</strong> Tap the top-right stage enemy panel—weakness deals <strong>+30% damage</strong>, while resistance cuts damage by <strong>-60%</strong>.</li>'
        '<li><strong>Upgrade gear and Talent freely:</strong> Gear downgrades refund 100% of blueprints and chips, and drone resets refund 100% of materials.</li>'
        '<li><strong>Push main chapters instead of rerolling:</strong> Rerolling takes ~15 minutes for 4 draws (2 Ace Gear Boxes + 2 Elite Gear Boxes), and the 0.05% top-rarity rate applies only to the 2 Ace pulls (~0.1% combined). Clearing chapters unlocks Equipment (Ch. 1), Boxes (Ch. 2), Chips (Ch. 12), Parts (Ch. 20) and Drones (Ch. 24).</li>'
        '</ol>'
    )

    parts = []
    loop_html = (
        '<p>Your fighter shoots automatically while you drag anywhere on screen to dodge bullets and lasers. Keep your aircraft in the lower third of the screen so you have maximum reaction time against telegraphed lasers and fast waves. Every stage clears in 15 waves with elites at waves 5 and 10 and a final boss at wave 15.</p>'
        '<p><strong>Wheel &amp; pool trick:</strong> Boss lucky wheels strongly favor upgrading general modules you already picked (Attack Chip, Cooling Module, Crit Chip, Vitality Chip). Each general chip caps early, so maxing one or two useful modules removes them from the pool and raises your odds of hitting weapon breakthroughs.</p>'
        + fig('sa-winter-en.webp', 760, 811, 'Survivor: Ace winter stage combat showing an aircraft firing straight up while dodging green enemies', eager=True)
    )
    parts.append(('core-loop', 'Core Combat Loop & Single-Weapon Breakthroughs', loop_html))

    elem_rows = [
        ['Hit Enemy Weakness', '+30% damage (1.3x)', 'Match at least one main weapon to the stage weakness icon'],
        ['Hit Enemy Resistance', '-60% damage (0.4x)', 'Swap off resisted weapons immediately—3.25x gap vs. weakness'],
        ['Miniaturize! (In-run chip)', 'Shrinks hitbox + boosts dodge', 'Top defensive pick for bullet-hell bosses; beats Repair Drop Boost in boss waves'],
        ['Crit Chip (In-run chip)', 'Applies to all elements', 'Confirmed by official support to work on Fire, Ice, Poison, Lightning, Energy and Physical'],
        ['Revival Chip / Ad Revive', 'Full HP + screen knockback', 'One free ad revive or 50-gem revive per run clears tight wave-15 bosses'],
    ]
    elem_html = (
        '<p>There are six damage elements: <strong>Physical, Fire, Ice, Lightning, Energy and Poison</strong>. Pilots and weapon skins grant +10% damage for their matching element per star (up to +50% at 5-star), so align your carry pilot, weapon skin and primary weapon to the same element.</p>'
        + table(['Mechanic / Chip', 'Effect', 'How to use it'], elem_rows)
        + fig('sa-boss-dodge.webp', 760, 811, 'Boss wave in Survivor: Ace showing red bullet patterns and aircraft positioning at the bottom of the screen')
    )
    parts.append(('elements', 'Elements (+30% / -60%) & Best In-Run Chips', elem_html))

    unlock_rows = [
        ['Chapter 1 Clear', 'Equipment & Pilot Swap', 'Equip highest-rarity chips across all 5 slots; swap pilots under Equipment tab'],
        ['Chapter 2 Play', 'Ace & Elite Gear Boxes', 'Spend free keys from gift codes and 7-Day Carnival tasks'],
        ['Chapter 4–9', 'Launch Rewards & Marble Lab', 'Unlocks early milestone packs and Marble Lab event access'],
        ['Chapter 12', 'Chips System', 'Equip higher-rarity chips as player level increases'],
        ['Chapter 20 Clear', 'Parts System & Snow Expedition', 'Farm Parts chests in Extreme Survival; Snow Expedition also requires Server Day 31'],
        ['Chapter 21 + Day 8', 'Cozy Winter Wish (Dec 22–Jan 5)', 'Holiday event featuring Phantom fighter and seasonal Pilot rewards'],
        ['Chapter 24 Wave 10', 'Drones (2 Slots)', 'Unlock automatic wingmen; see our Tier List for Thunderwing & Cannon priority'],
        ['Server Day 32', 'Cross-Region Servers', 'Unlocks cross-server Guild applications and shared region chat'],
    ]
    unlock_html = (
        '<p>Between runs, invest Gold first into your 5 gear slots (Gloves and Necklace boost ATK; Helmet, Suit and Boots boost HP), then Talent and Research (use weapon-specific blueprints only on your main weapon). Save Gems for discounted weekly key packs (2,100 Gems for 10 keys instead of 3,000) and high-value S-tier or Pilot events, and remember that event currencies (fishing tickets, event orbs) expire when each event ends.</p>'
        + table(['Milestone', 'Unlocks', 'What to do right away'], unlock_rows)
        + fig('sa-talent-research.webp', 760, 828, 'Survivor: Ace Talent and Research permanent upgrade screen showing Advanced Firepower Lv.5')
    )
    parts.append(('progression', 'Chapter Unlock Roadmap & F2P Spending', unlock_html))

    acc_html = (
        '<p>Before switching phones, open <strong>Settings → Survivor: Ace ID</strong> and bind your email address so your progress transfers safely. Switching to a different server starts a fresh level-1 save. For official downloads or account support, use '
        f'{ext("https://www.survivor-ace.com/", "Survivor: Ace official website")} or {ext("https://support.survivor-ace.com/", "Survivor: Ace Support")}.</p>'
    )
    parts.append(('account', 'Saving Progress & Account Binding', acc_html))

    faqs = [
        ('Should I reroll in Survivor: Ace?', 'No. Unlocking gear boxes takes roughly 15 minutes through Chapter 2 for 4 draws (2 Ace Gear Boxes + 2 Elite Gear Boxes), and the 0.05% top-rarity odds apply only to the 2 Ace draws (~0.1% combined). Claiming gift codes, 7-Day Carnival rewards and Patrol income progresses much faster.'),
        ('How do weapon evolutions work in Survivor: Ace?', 'Weapons do not require a specific passive item to evolve. Picking the same weapon twice and selecting it a third time triggers a branching breakthrough choice directly.'),
        ('When do Drones and Parts unlock in Survivor: Ace?', 'Parts unlock after clearing Chapter 20, and Drones unlock at Chapter 24 Wave 10 (or upon clearing Chapter 24).'),
    ]

    toc = '<aside class="toc" aria-label="On this page"><strong>On this page</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / Beginner’s Guide</nav>'
        f'<header class="article-head" id="guide"><span class="tag">Survivor: Ace · Beginner</span><h1>Survivor: Ace Beginner’s Guide: Breakthroughs, Unlocks &amp; F2P Tips</h1>'
        f'<p class="answer">Focus every run on 1–2 main weapons to trigger single-weapon breakthroughs, check enemy element icons (+30% weakness vs. -60% resistance), skip rerolling, and push to Chapter 20 (Parts) and Chapter 24 (Drones) while claiming 7-Day Carnival and gift code keys.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>'
        f'<p><a href="{P}zh-hant/beginners-guide/" lang="zh-Hant">繁體中文新手攻略 →</a> · <a href="{P}ja/beginners-guide/" lang="ja">日本語・序盤攻略 →</a></p>'
        f'{first_steps}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('Beginner’s Guide FAQ', faqs)
        + f'<section class="related"><h2>Next guides</h2><a href="{P}tier-list/">Tier List: Weapons, Fighters &amp; Drones →</a><a href="{P}codes/">Active Gift Codes (Dec 2026) →</a><a href="{P}ja/drones/" lang="ja">日本語：ドローン攻略 →</a><a href="{P}#guides">All Survivor: Ace guides →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='en', content=True, image=IMG + 'sa-winter-en.webp', fmt='beginner')


def zh_pilots_fighters(shell):
    path = P + 'zh-hant/pilots-fighters/'
    title = '噠噠戰機戰機推薦、駕駛員與全7僚機攻略'
    desc = '整理噠噠戰機（達達戰機）全戰機3技能自由混搭、夜刃/幻影/夢魘/毒蠍評價、主力駕駛員與全7台僚機星級比較及100%免費重置技巧。'
    quick_rows = [
        ['T0 頂尖戰機', '夢魘／幻影', '戰機', '夢魘具全畫面夢境爆發與高血狙擊；幻影每16秒攻擊+50%、閃避+30%'],
        ['開荒／無課戰機', '夜刃號／毒蠍／獵鷹', '戰機', '夜刃受傷炸場清彈幕；毒蠍星幣免費換；公會 Lv.7 免費領獵鷹'],
        ['主力駕駛員', '大師卡皮／王牌保鑣／吸血鬼伯爵／迪斯可巨星', '駕駛員', '星級每星給同屬性傷害+10%與暴傷+10%，單點投資對應主武器'],
        ['頂尖僚機（150%繼承）', '雷霆之翼（サンダーウィング）／火焰加農（Cannon）', '僚機', '10星繼承戰機150%屬性，遠高於其餘5台100%繼承；可100%免費重置'],
    ]
    quick_tbl = table(['定位', '推薦對象', '系統', '核心亮點'], quick_rows)

    parts = []
    f_rows = [
        ['S（活動頂規）', '夢魘（Nightmare）', '夢境降臨（每星獨立效果）', '+500', 'v1.7.0 雪境探險主打新戰機。夢境期間增攻增速、結束觸發全畫面夢境崩塌，4星追加紫月降臨重擊最高血量目標'],
        ['S（爆發神機）', '幻影（Phantom）', '幻影狀態（每16秒增攻50%・閃避30%）', '+500', '2星閃避縮短冷卻3秒、3星進場齊射光束。2026/12/22–2027/1/5「暖冬星願」聖誕活動獎勵之一'],
        ['A（穩定劍氣）', '黑武士（Black Knight）', '居合斬（每15秒前方斬擊）', '+500', '3星命中觸發次元斬並疊加最高+30%攻擊力，4星冷卻-4秒'],
        ['A（無課腐蝕）', '毒蠍（Scorpion）', '致命毒刺（每15秒毒光束5秒）', '+500', '開服7日衝刺星幣即可免費換，3星後造成傷害有機率附帶腐蝕狀態，搭酸液槍秒王極佳'],
        ['A（公會免費）', '獵鷹號（Falcon）', '獵鷹突襲（每12秒追蹤飛彈）', '+400', '加入公會升至 Lv.7 免費入手，補強爆燃導彈與群體範圍清怪'],
        ['B（開荒保命）', '夜刃號（Night Blade）', '放射脈衝（受擊觸發全畫面衝擊波）', '+400', '前期被怪包圍時可「賣血炸場」清怪與消彈，3星自動拾取場上修理包'],
        ['B（續航補血）', '天使（Angel）', '聖光齊射（每15秒前方光彈）', '+400', '3星光彈暴擊每秒可回復少量 HP，偏向容錯流派'],
        ['C（過渡）', '守護者／遊俠／先鋒', '無戰機主動技能', '+400 / +150', '僅提供固定攻擊力加成，拿到任一技能型戰機後即可替換'],
    ]
    fighters_html = (
        '<p><strong>戰機養成關鍵（必看）：</strong>解鎖多架戰機後，你可以任選 1 架喜愛的外觀出戰，並<strong>同時掛載最多 3 架不同戰機的被動技能</strong>自由混搭。無課建議儘早透過開服 7 日衝刺換「毒蠍」、公會 Lv.7 領「獵鷹號」，再於「暖冬星願」或「雪境探險」補齊「幻影」與「夢魘」。</p>'
        + table(['評價', '戰機名稱', '專屬技能', '5星攻擊', '實戰定位與取得方式'], f_rows)
        + fig('sa-boss-dodge.webp', 760, 811, '噠噠戰機首領戰實機畫面：戰機於畫面下方閃避紅色彈幕並持續反擊', eager=True)
    )
    parts.append(('fighters', '戰機強度排行與 3 技能混搭指南', fighters_html))

    p_rows = [
        ['主力高推', '大師卡皮（Master Capy）', '能量光劍', '能量', '擴大光劍範圍並殘留劍氣追擊，暖冬星願活動可取得'],
        ['主力高推', '王牌保鑣（Ace Bodyguard）', '冰凍鋸盤', '冰凍', '放大鋸盤尺寸，周圍敵人越多旋轉越快，星海釣魚祭大獎'],
        ['主力高推', '吸血鬼伯爵（Vampire Count）', '灼熱射線', '火焰', '增加光束折射與連鎖灼燒，同時清理雜魚與打王'],
        ['主力高推', '迪斯可巨星（Disco Superstar）', '磁暴槍', '電磁', '週期進入狂熱狀態大幅提高攻速、傷害與閃避率'],
        ['開荒百搭', '雪炮（Snow Cannon）', '冰刃彈', '冰凍', '每 18 秒自動發射 10 發小型冰刃，零門檻全場補傷'],
        ['開荒爆炸', '阿烈（Alie）', '爆燃導彈', '火焰', '定時發射蜂巢導彈，新手推圖極穩'],
        ['腐蝕核心', '浣熊特工（Agent Crunch）', '酸液槍', '腐蝕', '每 15 發追加 3 發巨型酸液彈，搭毒蠍戰機秒王'],
        ['v1.7.0 新角', '木乃伊阿喵／法老阿烈／賞金獵人', '速射機砲／爆燃導彈／高能激光', '物理／火／能量', '雪境探險版本實裝，各自提供對應屬性+10%與暴傷+10%基礎成長（同批另預告酸系浪漫大亨）'],
    ]
    pilots_html = (
        '<p>駕駛員與戰機同樣支援 <strong>3 個被動技能插槽</strong>，每升 1 星增加對應屬性傷害 +10% 與暴擊傷害 +10%（5 星各 +50%）。請務必<strong>集中資源單點培養 1 名與主力武器同屬性的駕駛員</strong>，其餘角色解鎖後掛載被動技能即可，切忌平均分散培養。</p>'
        + table(['推薦位階', '駕駛員名稱', '專屬武器', '屬性', '核心技能與特色'], p_rows)
        + '<p><strong>2026 聖誕活動「暖冬星願」（12/22 08:00 起 14 天）：</strong>開服第 8 天且推至第 21 章可參加，獎勵含駕駛員「麋鹿牛牛、驚喜兔兔、大師卡皮」、戰機「幻影」與三款武器外觀。請留意活動代幣（如魚券、紅石寶珠）於活動結束時會清空，務必於期限前換完。</p>'
    )
    parts.append(('pilots', '駕駛員推薦與單點養成原則', pilots_html))

    d_rows = [
        ['150% 頂規首選', '雷霆之翼（Thunderwing）', '史詩', '向上展開能量力場；4星減緩敵人移速，10星自動追擊精英怪與首領'],
        ['150% 頂規輸出', '火焰加農（Cannon）', '史詩', '直線貫穿回旋重拳；7星撞牆反彈震波，10星進化烈焰拳暴擊點燃'],
        ['100% 實用過渡', '爆裂突擊（Blastie）', '卓越', '衝向敵群自爆，10星觸發連鎖爆破清小怪效率高'],
        ['100% 實用過渡', '光束僚機（Boomlet）', '卓越', '直線向上雷射，4星定期發射巨型光束，10星具貫穿能力'],
        ['100% 實用過渡', '哨兵（Sentinel）', '卓越', '自動鎖定最近敵人射擊，7星具跳彈追擊效果'],
        ['100% 早期過渡', '烈焰裂紋（Blazecrack）／速射僚機（Quickfire）', '卓越', '斜向雙彈或直線連射，取得史詩僚機前可先撐戰力'],
    ]
    drones_html = (
        '<p><strong>僚機（無人機）解鎖與重置：</strong>主線推進至<strong>第 24 章第 10 波（或通關第 24 章）</strong>解鎖僚機槽位，最多可同時裝備 <strong>2 台僚機</strong>（不佔用武器格）。遊戲中共有 7 台僚機（常見台服攻略亦按防禦環繞／直線貫穿流派稱呼極速守衛、量子磁流炮等定位），其中兩台史詩僚機 10 星可繼承戰機 <strong>150% 屬性</strong>（ATK+750／HP+4,500），其餘 5 台為 100%。</p>'
        '<p><strong>100% 無損免費重置：</strong>僚機隨時可一鍵重置回 1 星 1 級並全額退還升星與升級材料，前期拿到任一高星卓越僚機請放心先升滿推圖，日後入手史詩僚機再無損轉移即可。</p>'
        + table(['定位', '僚機名稱（英文原名）', '品階', '關鍵星級技能'], d_rows)
        + fig('sa-drones-combat.webp', 760, 794, '噠噠戰機實戰中戰機左右兩側搭載兩台僚機同步發射藍色光束')
    )
    parts.append(('drones', '全 7 台僚機（無人機）比較與 100% 免費重置', drones_html))

    faqs = [
        ('噠噠戰機無課最推薦先拿哪幾架戰機？', '無課前期優先透過開服 7 日衝刺星幣換「毒蠍」、加入公會升至 Lv.7 免費領「獵鷹號」，並留意「暖冬星願」與「雪境探險」活動累積兌換「幻影」或「夢魘」。'),
        ('僚機什麼時候解鎖？練錯可以重置嗎？', '推進至主線第 24 章第 10 波（或通關第 24 章）即可解鎖最多 2 個僚機槽位。僚機支援隨時 100% 免費重置退還全部材料，前期可放心優先培養手邊星數最高的卓越僚機。'),
        ('駕駛員要全部平均升級嗎？', '不建議平均培養。駕駛員每星提供對應屬性傷害+10%與暴傷+10%，建議將升星資源集中給 1 名與自己主力武器同屬性的駕駛員，其餘角色解鎖掛載被動技能槽即可。'),
    ]

    toc = '<aside class="toc" aria-label="本頁內容"><strong>本頁內容</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">常見問題</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 繁中戰機與駕駛員</nav>'
        f'<header class="article-head" id="guide"><span class="tag">噠噠戰機 · 戰機＆駕駛員</span><h1>噠噠戰機戰機推薦、駕駛員搭配與全 7 僚機攻略</h1>'
        f'<p class="answer">戰機頂規首推「夢魘」與「幻影」，無課優先拿「毒蠍」「獵鷹」並善用 3 技能自由混搭；駕駛員採單點集中升星配同屬性主武器（推薦大師卡皮、王牌保鑣、吸血鬼伯爵、迪斯可巨星）；第 24 章解鎖的 7 台僚機可隨時 100% 免費重置，長期鎖定 150% 屬性繼承的雷霆之翼與火焰加農。</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>'
        f'<p><a href="{P}ja/pilots-fighters/" lang="ja">日本語：最強パイロット・ファイター →</a> · <a href="{P}tier-list/" lang="en">English Tier List →</a></p>'
        f'{quick_tbl}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('常見問題（戰機・駕駛員・僚機）', faqs)
        + f'<section class="related"><h2>相關攻略</h2><a href="{P}zh-hant/weapons-equipment/">繁中武器、裝備與商店兌換 →</a><a href="{P}zh-hant/beginners-guide/">繁中新手開荒攻略 →</a><a href="{P}zh-hant/codes/">最新 14 組禮包碼 →</a><a href="{P}#guides">Survivor: Ace 攻略總覽 →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='zh-Hant', content=True, image=IMG + 'sa-boss-dodge.webp', fmt='entry')


def ko_codes(shell, limited_codes, active_codes, expired_codes, paths):
    path = paths['ko']
    title = '탕탕 에이스 쿠폰 코드・입력 방법 (2026년 12월)'
    desc = '탕탕 에이스(Survivor: Ace) 최신 쿠폰 WS1222・XMASGIFT・KRGIFT 14종, 입력 방법, 만료 목록 정리.'
    lim_rows = [
        [f'<code>{c}</code>', tag, ko_r, deadline]
        for c, tag, _, _, _, ko_r, deadline in limited_codes
    ]
    act_rows = [
        [f'<code>{c}</code>', tag, ko_r, '기한 미표기']
        for c, tag, _, _, _, ko_r in active_codes
    ]
    quick_tbl = table(['쿠폰 코드', '구분', '보상 내용', '기한 / 상태'], lim_rows + act_rows)

    parts = []
    notes_html = (
        '<p>코드는 <strong>영문 대문자 그대로</strong> 앞뒤 공백 없이 입력해야 합니다. <code>KRGIFT</code>, <code>ACETW</code>, <code>ACEJP</code> 접두사는 지역 캠페인 표기이며 서버 조건에 따라 교차 적용 여부가 달라질 수 있습니다. 스태미나가 포함된 보상은 우편함에 남겨두었다가 필요할 때 수령하는 편이 효율적입니다.</p>'
        '<p>공식 디스코드 <code>#giftcode</code> 채널에서는 매주 금요일 혜택과 1회용 개인 코드(Takeoff Pack: 클래식 열쇠 ×5, 랜덤 장비 설계도 ×100)가 별도로 배포됩니다.</p>'
    )
    parts.append(('notes', '쿠폰 사용 시 주의사항 & 공식 디스코드 혜택', notes_html))

    steps = [
        '탕탕 에이스(Survivor: Ace)를 실행하고 튜토리얼을 완료해 메인 로비로 이동합니다.',
        '화면 왼쪽 상단의 <strong>메뉴(줄 3개 / 프로필)</strong> 아이콘을 누릅니다.',
        '<strong>설정(Settings)</strong>으로 들어가 하단의 <strong>쿠폰 코드 / 기프트 코드(Gift Code)</strong> 버튼을 선택합니다.',
        '위 표의 코드를 대문자로 정확히 붙여넣고 확인을 누릅니다.',
        '게임 내 <strong>우편함</strong>에서 보상을 수령합니다(엘리트 열쇠는 2챕터 해금 후 상자에서 사용).',
    ]
    parts.append(('redeem', '탕탕 에이스 쿠폰 입력 방법', '<ol>' + ''.join(f'<li>{s}</li>' for s in steps) + '</ol>'))

    exp_rows = [[f'<code>{c}</code>', d, '만료'] for c, d in expired_codes]
    parts.append(('expired', '만료된 기간 한정 쿠폰 목록', '<p>2026년 12월 25일 기준 기한이 지난 코드입니다. 중복 입력을 피하기 위해 정리해 두었습니다:</p>' + table(['만료 코드', '안내 마감일', '상태'], exp_rows)))

    which_html = (
        '<p>이 페이지의 쿠폰은 Gorilla Studio의 공중 슈팅 신작 <strong>탕탕 에이스(Survivor: Ace, 패키지명 <code>com.survivor.ace</code>)</strong> 전용입니다. 전작 <strong>탕탕특공대(Survivor.io)</strong>의 겨울 코드(<code>majorsnow26</code>, <code>minorsnow26</code>)나 웹 교환 페이지는 사용할 수 없습니다.</p>'
        f'<p>{ext("https://www.survivor-ace.com/", "Survivor: Ace 공식 사이트")} · {ext("https://play.google.com/store/apps/details?hl=ko&id=com.survivor.ace", "Google Play · 고객 지원")}</p>'
        + fig('sa-winter-kr.webp', 760, 811, '탕탕에이스 한국어 로고가 표시된 겨울 설원 공중전 인게임 전투 화면', eager=True)
    )
    parts.append(('which-game', '탕탕특공대와의 구분 및 공식 링크', which_html))

    faqs = [
        ('탕탕 에이스 최신 기간 한정 쿠폰은 무엇인가요?', '2026년 12월 25일 기준 동지 한정 쿠폰 WS1222(공지 마감 12월 27일 23:59)와 XMASGIFT(12월 25일 23:59 UTC+8 마감)가 수록되어 있으며, KRGIFT00/55/66/88 및 ACEWIN26 등 12종의 기한 미표기 코드도 함께 정리되어 있습니다.'),
        ('쿠폰을 입력했는데 사용할 수 없다고 나오면 어떻게 하나요?', '영문 대문자와 앞뒤 공백을 먼저 확인하고, 위 만료 목록(JINGLE, SNOWY, FLY185 등)이나 이미 계정당 1회 수령한 코드인지 점검하세요. 일부 지역 태그 코드는 서버에 따라 제한될 수 있습니다.'),
        ('탕탕 에이스 계정 연동은 어디서 하나요?', '게임 내 설정 메뉴의 Survivor: Ace ID에서 이메일을 등록하면 기기 변경 시 동일한 ID로 로그인해 데이터를 이어받을 수 있습니다.'),
    ]

    lang_links = (
        f'<p><a href="{paths["en"]}" lang="en">English codes →</a> · '
        f'<a href="{paths["zh-Hant"]}" lang="zh-Hant">繁體中文禮包碼 →</a> · '
        f'<a href="{paths["ja"]}" lang="ja">日本語コード →</a></p>'
    )
    toc = '<aside class="toc" aria-label="목차"><strong>목차</strong>' + ''.join(f'<a href="#{i}">{t}</a>' for i, t, _ in parts) + '<a href="#faq">FAQ</a></aside>'
    body = (
        f'<nav class="crumbs" aria-label="Breadcrumb"><a href="{P}">Survivor: Ace</a> / 한국어 쿠폰</nav>'
        f'<header class="article-head" id="guide"><span class="tag">탕탕 에이스 · 쿠폰</span><h1>탕탕 에이스 쿠폰 코드 모음 및 입력 방법</h1>'
        f'<p class="answer">2026년 12월 25일 기준 탕탕 에이스(Survivor: Ace) 수록 쿠폰은 기간 한정 2종(WS1222 12/27 마감·XMASGIFT 12/25 마감)과 기한 미표기 12종(KRGIFT00/55/66/88, ACEWIN26, GOODACE, ACE666 등) 총 14종입니다(서버·지역 조건에 따라 적용 여부 상이). 메인 화면 왼쪽 위 메뉴 → 설정 → 쿠폰 코드에서 대문자로 입력 후 우편함에서 수령하세요.</p>'
        f'<p class="meta">Megabonk.org · Updated {UPDATED} · Patch v1.7.0</p>{lang_links}'
        f'{quick_tbl}</header>'
        f'<div class="article-layout"><article class="prose">'
        + ''.join(section(*x) for x in parts)
        + faq_block('자주 묻는 질문 (쿠폰・계정)', faqs)
        + f'<section class="related"><h2>관련 가이드</h2><a href="{P}tier-list/" lang="en">English Tier List (Weapons &amp; Drones) →</a><a href="{P}beginners-guide/" lang="en">English Beginner’s Guide →</a><a href="{P}codes/" lang="en">English Gift Codes →</a><a href="{P}#guides">All Survivor: Ace guides →</a></section></article>{toc}</div>'
    )
    return path, shell(path, title, desc, body, lang='ko', content=True, image=IMG + 'sa-winter-kr.webp', fmt='codes')


def make_expansion_pages(shell, limited_codes, active_codes, expired_codes, paths):
    return [
        ja_drones(shell),
        ja_pilots_fighters(shell),
        ja_guild_account(shell),
        en_tier_list(shell),
        en_beginners_guide(shell),
        zh_pilots_fighters(shell),
        ko_codes(shell, limited_codes, active_codes, expired_codes, paths),
    ]
