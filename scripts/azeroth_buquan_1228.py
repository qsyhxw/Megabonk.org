"""2026-12-28 Azeroth Survivors content completion:
- CREATE /azeroth-survivors/games-like/ (Best Games Like Azeroth Survivors: WoW alternatives, free AI-era/vibe-coded browser survivors, mobile picks & Steam RPGs, plus Midgard Survivors closure notice and Hyrule Survivors disambiguation)
- UPDATE /azeroth-survivors/reborn-vs-original/ (Add contextual links to /azeroth-survivors/games-like/ and /azreborn/, refresh review date to 28 December 2026; protect TDK/H1/canonical)
- UPDATE /azeroth-survivors/about/ (Add contextual link from #made-with-ai to /azeroth-survivors/games-like/#ai-games; protect TDK/H1/canonical and keep ad-free)
"""
from azeroth_survivors_content import SOURCES, a, ext, para, ref, steps, table


def _replace_required(text, old, new, label):
    if old not in text:
        raise RuntimeError(f'azeroth_buquan_1228: expected marker not found ({label})')
    return text.replace(old, new, 1)


def register_sources():
    SOURCES['halls_steam'] = (
        'https://store.steampowered.com/app/2218750/Halls_of_Torment/',
        'Steam · Halls of Torment',
        'Checked 28 December 2026. Dark-fantasy survivors-like on PC (Steam/Microsoft Store), PS5, Xbox Series X|S, and iOS/Android mobile ports.'
    )


def apply_buquan_1228(pages):
    register_sources()
    seen_reborn = False

    for d in pages:
        if d['slug'] == 'reborn-vs-original/':
            seen_reborn = True
            d['review_note'] = 'Updated 28 December 2026 · Original v0.148.0 & Reborn v0.8.29'
            updated_parts = []
            patched_choose = False
            for pid, title, body in d['parts']:
                if pid == 'choose':
                    extra = para(
                        '<strong>Need full 12-class Reborn builds or more alternatives?</strong> '
                        'Read our dedicated <a href="/azreborn/">Azeroth Survivors Reborn (v0.8.29) guide &amp; wiki →</a> '
                        'for 12-class tier lists and Mythic setups, or compare 11 Warcraft, free browser, mobile, and Steam picks on '
                        + a('games-like/', 'Best games like Azeroth Survivors')
                    )
                    if 'Best games like Azeroth Survivors' not in body:
                        body = body + extra
                    patched_choose = True
                updated_parts.append((pid, title, body))
            if not patched_choose:
                raise RuntimeError('azeroth_buquan_1228: choose section missing on reborn-vs-original/')
            d['parts'] = updated_parts

    if not seen_reborn:
        raise RuntimeError('azeroth_buquan_1228: reborn-vs-original/ page not found')

    pages.append(dict(
        id='AZ1228-01',
        slug='games-like/',
        title='Games Like Azeroth Survivors: Browser, WoW & AI-Era Picks',
        h1='Best Games Like Azeroth Survivors',
        desc='Compare 11 games like Azeroth Survivors: WoW alternatives (Reborn, Hordes, Spires), free AI-era browser survivors, mobile picks, and Steam RPGs.',
        review_note='Updated 28 December 2026 · Original v0.148.0 & 11 alternatives checked',
        answer=(
            'For <strong>more Warcraft classes and 36 zones</strong>, play <strong>Azeroth Survivors Reborn</strong> (free browser &amp; desktop, 12 classes) or <strong>Hordes of Azeroth</strong> (local WoW 1.12.1 server). '
            'For <strong>free browser &amp; AI-era fan survivors</strong>, try <strong>D2 Survivors</strong>, <strong>PokeBonk</strong>, or <strong>PokéSurvivor</strong>; '
            'for <strong>native mobile or Steam RPG depth</strong>, pick <strong>Soulstone Survivors</strong>, <strong>Halls of Torment</strong>, <strong>Mythic Survivors</strong>, <strong>Vampire Survivors</strong>, or <strong>Brotato</strong>. '
            'Skip <em>Midgard Survivors</em> (closed 15 December 2026).' + ref('game')
        ),
        parts=[
            (
                'quick-compare',
                '11 games like Azeroth Survivors at a glance',
                table(
                    ['Game', 'Type &amp; theme', 'Platforms &amp; price', 'Co-op', 'Best reason to play'],
                    [
                        [
                            '<a href="/azreborn/"><strong style="white-space:nowrap">Azeroth Survivors Reborn</strong></a>',
                            'WoW 3.3.5a horde survivor',
                            'WebGPU browser, Win, Mac, Linux · Free',
                            '5-player Campaign, 10-player Warband',
                            '12 classes (adds Monk, DH, DK), 36 Classic–WotLK zones &amp; Discord cloud saves (v0.8.29).'
                        ],
                        [
                            '<a href="/hordes-of-azeroth/"><strong style="white-space:nowrap">Hordes of Azeroth</strong></a>',
                            'WoW 1.12.1 local-server survivor',
                            'PC (requires WoW 1.12.1 enUS files) · Free',
                            '1–4 player self-hosted co-op',
                            '32 Azeroth zones, 650 mastery nodes, Transmog &amp; Hardcore Mode (v0.6.4).'
                        ],
                        [
                            '<a href="/spires-of-azeroth/"><strong style="white-space:nowrap">Spires of Azeroth</strong></a>',
                            'WoW Classic roguelike deckbuilder',
                            'Browser, Win, Mac, Linux, iOS, Android · Free',
                            '2-player Co-op',
                            '9 Classic classes, 429 spells &amp; 40 zones if you want turn-based Warcraft runs (v1.0.6).'
                        ],
                        [
                            '<a href="/d2-survivors/"><strong style="white-space:nowrap">D2 Survivors</strong></a>',
                            'Diablo II-style fan survivor',
                            'Hosted browser + desktop app · Free',
                            'Solo &amp; edition-specific modes',
                            'Classic dark-ARPG classes and loot loop; desktop route uses compatible D2 files.'
                        ],
                        [
                            '<a href="/pokebonk/"><strong style="white-space:nowrap">PokeBonk</strong></a>',
                            '3D Pokémon browser survivor',
                            'PC, iPhone &amp; Android browser · Free',
                            'Online modes &amp; leaderboards',
                            'Instant browser play with 138 League partners, move fusions &amp; 3D arenas (Season 3).'
                        ],
                        [
                            '<a href="/poke-survivor/"><strong style="white-space:nowrap">PokéSurvivor</strong></a>',
                            '2D pixel Pokémon browser survivor',
                            'PC &amp; mobile browser · Free',
                            'Co-op &amp; rifts',
                            'Lightweight pixel survivor with physical/special move builds and quick browser runs.'
                        ],
                        [
                            '<a href="/mythic-survivors/"><strong style="white-space:nowrap">Mythic Survivors</strong></a>',
                            'Fantasy RPG mobile survivor',
                            'iOS &amp; Android · Free (IAP)',
                            'Guild &amp; Arena modes',
                            'Native phone play with 6 classes, 36-point talent trees, 32 weapons &amp; 18 runes (v1.1.6).'
                        ],
                        [
                            '<a href="/soulstone-survivors/"><strong style="white-space:nowrap">Soulstone Survivors</strong></a>',
                            '3D dark-fantasy action survivor',
                            'PC (Steam), PS5, Xbox · Paid',
                            'Solo (official co-op planned H2 2027; PC mod)',
                            '23 Void Hunters, 83 runes &amp; telegraphed MMO-style boss fights (1.0+).'
                        ],
                        [
                            '<strong style="white-space:nowrap">Halls of Torment</strong>',
                            '90s Diablo-style gothic survivor',
                            'PC, PS5, Xbox (Paid); iOS/Android (Freemium)',
                            'Solo',
                            'Pre-rendered classic ARPG art, distinct RPG classes &amp; permanent gear retrieval.'
                        ],
                        [
                            '<a href="/vampire-survivors/"><strong style="white-space:nowrap">Vampire Survivors</strong></a>',
                            'Classic gothic horde survivor',
                            'PC/Console (Paid); iOS/Android &amp; itch demo (Free)',
                            'Local &amp; online co-op (full game)',
                            'Genre benchmark with huge weapon evolution depth and a free browser demo.'
                        ],
                        [
                            '<a href="/brotato/"><strong style="white-space:nowrap">Brotato</strong></a>',
                            'Top-down arena wave roguelite',
                            'PC, Console, iOS/Android · Paid / Free mobile',
                            'Local co-op (PC/Console)',
                            'Fast wave shop loop stacking up to 6 weapons for tight stat min-maxing.'
                        ],
                    ]
                )
            ),
            (
                'wow-alternatives',
                'Direct Warcraft & Azeroth alternatives',
                para(
                    'If what hooked you is <strong>Warcraft classes, Classic zones, and familiar spell icons</strong>, '
                    'start with these three free fan projects before moving outside Azeroth:'
                ) + steps([
                    '<strong><a href="/azreborn/">Azeroth Survivors Reborn</a> (closest overall upgrade):</strong> Runs on a 3.3.5a client with <strong>12 classes</strong> (unlocking Monk, Demon Hunter, and Death Knight by clearing Classic, TBC, and Wrath campaigns), 36 zones, 243 legendary amulets, and native Windows/macOS/Linux launchers alongside WebGPU browser play. Saves do not transfer from Aethus’s original—see ' + a('reborn-vs-original/', 'Original vs. Reborn side-by-side') + '.',
                    '<strong><a href="/hordes-of-azeroth/">Hordes of Azeroth</a> (best for WoW 1.12.1 owners):</strong> An open-source local-server survivor mode (v0.6.4) with 9 classes, 32 zones, 650 mastery nodes, Transmog, Hardcore Mode, and 1–4 player self-hosted co-op. Unlike Aethus’s instant web client, it requires your own compatible WoW 1.12.1 enUS files (~3 GB)—read our <a href="/hordes-of-azeroth/vs-azeroth-survivors/">Hordes vs. Azeroth Survivors breakdown →</a>.',
                    '<strong><a href="/spires-of-azeroth/">Spires of Azeroth</a> (best Warcraft spin-off if you want strategy):</strong> Same Classic WoW class identity (9 classes, 429 spell cards, 40 zones, 2-player co-op) rebuilt as a free turn-based roguelike deckbuilder that runs on browsers, PC, iOS, and Android.'
                ])
            ),
            (
                'ai-games',
                'Free browser & AI-era fan survivors (“vibe-coded” wave)',
                para(
                    'Players searching for <strong>“AI games like Azeroth Survivors”</strong> are almost always looking for the 2026 wave of '
                    '<strong>free, browser-playable, nostalgic IP fan survivors</strong> often nicknamed “vibe-coded” projects on Reddit and YouTube—not AI text-adventure chatbots. '
                    'To keep the record straight: Aethus has not published a statement confirming which AI coding tools, if any, were used to build original Azeroth Survivors ('
                    + a('about/#made-with-ai', 'read our AI origin note') + '). '
                    'If you want other active, zero-purchase browser survivors from that same fan-game wave, pick one of these:'
                ) + table(
                    ['Browser fan survivor', 'Franchise feel', 'Setup &amp; device notes', 'Where to start'],
                    [
                        [
                            '<strong style="white-space:nowrap">D2 Survivors</strong>',
                            'Diablo II dark ARPG',
                            'Hosted web build + desktop client (original desktop route needs compatible Diablo II files).',
                            '<a href="/d2-survivors/">D2 Survivors setup &amp; play guide →</a>'
                        ],
                        [
                            '<strong style="white-space:nowrap">PokeBonk</strong>',
                            '3D Pokémon horde survivor',
                            'Instant browser play on PC, iPhone, and Android; 138 League partners and move fusions.',
                            '<a href="/pokebonk/">PokeBonk builds &amp; browser play →</a>'
                        ],
                        [
                            '<strong style="white-space:nowrap">PokéSurvivor</strong>',
                            '2D pixel Pokémon Mystery Dungeon',
                            'Instant browser play on desktop and phone with co-op, rifts, and gift codes.',
                            '<a href="/poke-survivor/">PokéSurvivor controls &amp; play →</a>'
                        ],
                    ]
                ) + para(
                    '<strong>Two lookalike names to watch out for before downloading anything:</strong> '
                    '<strong>Midgard Survivors</strong> (the Ragnarok Online browser survivor frequently mentioned alongside Azeroth Survivors) '
                    '<strong>officially shut down on 15 December 2026</strong> at the copyright holder’s request—avoid unofficial re-upload archives (<a href="/midgard-survivors/">closure notice &amp; archive →</a>). '
                    'Meanwhile, <strong>Hyrule Survivors</strong> is not a browser game; the name refers to community Ocarina of Time mods (<a href="/hyrule-survivors/">Hyrule Survivors mod guide →</a>). '
                    'Want even more instant web options? See our <a href="/games-like-vampire-survivors/">browser games like Vampire Survivors hub →</a>.'
                )
            ),
            (
                'mobile-picks',
                'Mobile-friendly games like Azeroth Survivors (iOS & Android)',
                para(
                    'Because original Azeroth Survivors has <strong>no official iOS App Store app or Android APK</strong> (it only runs through mobile WebGPU browsers—see '
                    + a('mobile/', 'our iOS &amp; Android Safari WebGPU guide') + '), '
                    'players who want smooth touch controls and offline stability on phones should pick a native mobile release:'
                ) + steps([
                    '<strong><a href="/mythic-survivors/">Mythic Survivors</a> (closest mobile RPG class + talent tree loop):</strong> Native iOS and Android roguelite (v1.1.6) with 6 distinct fantasy classes (including Archer, Mage, Reaver, and Druid), 36-point talent trees, 32 weapons, and 18 runes.',
                    '<strong><a href="/vampire-survivors/">Vampire Survivors</a> (best free native mobile game):</strong> Full official iOS and Android release with complete weapon evolutions, zero paywalls on the core game, and smooth thumbstick controls.',
                    '<strong>Halls of Torment (best dark-fantasy mobile port):</strong> Official Android and iOS mobile version by Erabit bringing classic Diablo-inspired visuals, RPG classes, and gear progression to phones.',
                    '<strong><a href="/brotato/">Brotato</a> &amp; <a href="/spires-of-azeroth/">Spires of Azeroth</a>:</strong> Pick Brotato for fast 6-weapon arena waves on mobile, or Spires of Azeroth if you specifically want Classic Warcraft spells in a phone-friendly turn-based format.'
                ])
            ),
            (
                'steam-rpg',
                'PC & Steam dark-fantasy survivors with deeper builds',
                para(
                    'Once you finish Onyxia’s Lair Oblivion (' + a('onyxia/', 'Onyxia raid guide') + ') and want a full commercial PC game with polished graphics, endgame progression, and controller support, start here:'
                ) + steps([
                    '<strong><a href="/soulstone-survivors/">Soulstone Survivors</a> (closest MMO raid boss feel):</strong> 1.0+ release on Steam, PS5, and Xbox featuring 23 Void Hunters, 83 runes, 72 Titan Hunt powers, and high-visibility ground telegraphs that feel directly like dodging WoW raid mechanics.',
                    '<strong>Halls of Torment (closest classic Blizzard aesthetic):</strong> 90s pre-rendered dark-fantasy atmosphere with Warrior, Archer, Cleric, and Warlock archetypes plus persistent item retrieval—available on ' + ext('https://store.steampowered.com/app/2218750/Halls_of_Torment/', 'Steam') + ', PS5, Xbox Series X|S, and mobile.' + ref('halls_steam'),
                    '<strong><a href="/vampire-survivors/">Vampire Survivors</a> &amp; <a href="/brotato/">Brotato</a>:</strong> The two genre pillars—Vampire Survivors for massive secret unlocks and weapon evolutions (try the free browser demo first), or Brotato for crisp wave-by-wave shop theorycrafting.',
                    '<strong>Death Must Die (Steam Early Access):</strong> Solo PC action roguelite pairing Hades-style god blessings with Diablo-style gear slots and hero archetypes (single-player only; no official co-op mode).'
                ])
            ),
            (
                'faq',
                'FAQ',
                '<div class="faq-list">'
                '<details><summary>What is the closest game to Azeroth Survivors?</summary>'
                '<p>Azeroth Survivors Reborn is the closest direct alternative: it is also free and playable in a WebGPU browser (plus Windows, macOS, and Linux launchers), expanding the formula to 12 classes (adding Monk, Demon Hunter, and Death Knight), 36 zones across Classic, TBC, and Wrath, and up to 10-player Warband raids. If you own WoW 1.12.1 enUS files and prefer a self-hosted PC setup, Hordes of Azeroth is the other direct Warcraft survivor.</p></details>'
                '<details><summary>What do people mean by "AI games like Azeroth Survivors"?</summary>'
                '<p>Most players use "AI games like Azeroth Survivors" to look for the 2026 wave of free browser and open-source nostalgic fan survivors often called "vibe-coded" games—such as Azeroth Survivors Reborn, Hordes of Azeroth, D2 Survivors, PokeBonk, and PokéSurvivor. Aethus has not publicly confirmed which AI tools, if any, were used on the original game, and these are real-time action survivors rather than AI text-adventure chatbots.</p></details>'
                '<details><summary>What are the best free browser games like Azeroth Survivors with no download?</summary>'
                '<p>The strongest active browser-playable alternatives with no Steam purchase are Azeroth Survivors Reborn (12-class Warcraft WebGPU), Spires of Azeroth (Classic Warcraft deckbuilder), PokeBonk (3D Pokémon survivor), PokéSurvivor (2D pixel Pokémon survivor), D2 Survivors (hosted web edition), and poncle’s official Vampire Survivors browser demo. Avoid Midgard Survivors downloads, as that project officially closed on 15 December 2026.</p></details>'
                '<details><summary>What are the best mobile games like Azeroth Survivors on iOS and Android?</summary>'
                '<p>For native phone controls instead of a mobile WebGPU browser tab, play Mythic Survivors (6 fantasy classes and 36-point talent trees), Vampire Survivors (free full mobile release), Halls of Torment (classic dark-fantasy mobile port), or Brotato. If you still want to run Aethus’s original game on iPhone or Android, use Safari 26 (iOS 26) or updated Chrome/Edge in landscape mode at wow.aethus.pl.</p></details>'
                '</div>'
            ),
        ],
        related=[
            ('reborn-vs-original/', 'Azeroth Survivors vs. Reborn'),
            ('play/', 'Play original Azeroth Survivors'),
            ('mobile/', 'Phone & tablet play'),
            ('beginners-guide/', 'Beginner’s guide'),
        ],
    ))
    return pages


def patch_buquan_1228(path, html):
    """Post-theme patch for /azeroth-survivors/about/ (#made-with-ai link to /games-like/#ai-games)."""
    if path == '/azeroth-survivors/about/':
        marker = 'id="az-ai-games-link"'
        if marker not in html:
            old = 'This is an entity check, not evidence for an AI-generated percentage or a statement that the original used no AI.</p></section>'
            addition = (
                'This is an entity check, not evidence for an AI-generated percentage or a statement that the original used no AI.</p>'
                '<p id="az-ai-games-link">Looking for other free browser or “vibe-coded” fan survivors from the same wave? '
                'See <a href="/azeroth-survivors/games-like/#ai-games">Best games like Azeroth Survivors →</a>.</p></section>'
            )
            html = _replace_required(html, old, addition, 'about/ insert games-like/#ai-games link')
    return html
