NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""Reviewed, lightweight Warhammer task; no speculative launch database."""
from pathlib import Path
from html import escape
import json
from site_analytics import write_html
ROOT=Path(__file__).resolve().parents[1]
ROUTE='/warhammer-survivors/co-op/'
FAQ='https://aurochdigital.com/warhammer-survivors-faq'
STORE='https://store.steampowered.com/app/3669620/Warhammer_Survivors/'
LOCAL='https://poncle.games/coop-faq'
ONLINE='https://poncle.games/vs-online-faq'
SQUAD='https://steamcommunity.com/games/3669620/announcements/detail/683016729753813577'
def ext(u,t):return f'<a href="{u}" target="_blank" rel="noopener noreferrer">{t} ↗<span class="sr-only"> (opens in a new tab)</span></a>'
def build():
 nav='<a href="#status">Launch status</a><a href="#squad">Squads</a><a href="#friends">Play with friends</a><a href="/#more-games">More games</a>'
 sections=[
 ('status','Warhammer Survivors co-op: the launch answer',f'''<p><strong>Plan for one human player.</strong> Auroch Digital's {ext(FAQ,'official FAQ')} says the launch focuses on single-player and that the community will be told if multiplayer is added. That covers both offline and online co-op: there is no announced launch option for a second person on the couch or across the internet.</p><p>The {ext(STORE,'Steam listing')} also identifies Single-player. As checked on 7 November 2026, the full game is still scheduled for 10 November; the available demo is not proof of a later multiplayer mode. A future possibility is not a confirmed release plan.</p><p>If playing together is essential, do not buy two copies or a console online subscription specifically for Warhammer Survivors co-op. Neither supplies the missing game mode.</p>'''),
 ('squad','Several characters on screen do not mean several players',f'''<p>Warhammer's squad system adds followers to a solo run. The developer's {ext(SQUAD,'Squad System announcement')} describes Keywords that determine who can wield a weapon: a weapon your champion cannot use can bring a follower who uses it for you. Those allies are part of your loadout, rather than a friend joining with another controller.</p><figure><a href="/assets/warhammer-survivors/squad-1280.webp"><img src="/assets/warhammer-survivors/squad-800.webp" srcset="/assets/warhammer-survivors/squad-800.webp 800w, /assets/warhammer-survivors/squad-1280.webp 1280w" sizes="(max-width:800px) calc(100vw - 40px), 800px" width="1920" height="1080" alt="A Warhammer Survivors champion and armed allies beside a tank, surrounded by Tyranids" loading="lazy"></a><figcaption>Official Steam gameplay image, © Games Workshop Limited. Several allies are visible; this is not evidence of multiplayer. Capture build unspecified; checked 7 November 2026.</figcaption></figure><p>Use the distinction when reading trailers or looking for a join button: <strong>a larger squad changes the solo build; it does not change the human player count.</strong> We have not tested a full run or a multiplayer workaround.</p>'''),
 ('friends','Choose a workable plan for your group',f'''<p>If your goal is a survivors run with friends, Vampire Survivors is a separate game with documented co-op modes. Its partnership with Warhammer does not transfer those modes to Warhammer Survivors. Use your devices to choose the next step:</p><div class="table-wrap" tabindex="0" role="region" aria-label="Group play choices; scroll horizontally"><table><thead><tr><th>Your group</th><th>Practical route</th><th>Check before starting</th></tr></thead><tbody><tr><td>Want Warhammer heroes specifically</td><td>Play individual Warhammer Survivors runs or take turns</td><td>Taking turns remains a solo session; no simultaneous friends mode is announced.</td></tr><tr><td>Two to four people at one screen</td><td>Vampire Survivors local co-op</td><td>Each player needs an input device. Multiple people cannot share one keyboard.</td></tr><tr><td>Friends on separate PCs or consoles</td><td>Vampire Survivors online co-op, after checking the platform pair</td><td>Each person needs a device and copy; different platform ecosystems are not universally compatible.</td></tr><tr><td>Mobile players</td><td>Vampire Survivors local co-op on one device with additional controllers</td><td>Landscape mode required; the online FAQ excludes mobile at online launch.</td></tr><tr><td>Two local players plus a remote friend</td><td>Re-plan the devices before choosing online</td><td>Vampire Survivors cannot mix couch and online modes in one session.</td></tr></tbody></table></div><p>These choices combine the two developers' rules; they are not our performance tests. For Vampire Survivors local requirements, use {ext(LOCAL,"poncle's local co-op FAQ")}. For online copies, subscriptions, mixed-mode restrictions and platform compatibility, use {ext(ONLINE,"poncle's online FAQ")}. The older local FAQ's online answer predates the separate online FAQ.</p><p>For the exact platform pairing and setup, continue to our <a href="/vampire-survivors/co-op/">Vampire Survivors co-op compatibility guide</a>. For example, Steam and Xbox are not one ecosystem merely because both can run on a PC; Xbox and the Microsoft Store/Game Pass PC version are the documented pair.</p>'''),
 ('save','Keep multiplayer and save transfer separate',f'''<p>Being able to move a save does not let two people share a run. Likewise, Steam Cloud on the product listing is not a promise of cross-platform progression. Do not assume that buying a console or mobile copy will preserve your PC unlocks.</p><p>Auroch's {ext('https://steamcommunity.com/app/3669620/announcements/','6 October release announcement')} explicitly says the earlier demo does not transfer progress to the updated demo, and demo progress does not carry into the full game. If your only reason for grinding now is to enter launch with completed unlocks, that effort will not accomplish it. Use the demo to judge whether you enjoy the solo loop instead.</p>'''),
 ('next','Before you invite anyone',f'''<ol><li>Decide whether Warhammer characters or simultaneous group play is your priority.</li><li>For Warhammer, plan separate solo sessions. Recheck the {ext(FAQ,'developer FAQ')} if a later update announces multiplayer.</li><li>For Vampire Survivors, write down each person's store/platform and whether they share a screen; check those against the <a href="/vampire-survivors/co-op/">co-op compatibility guide</a> before buying extra copies.</li></ol><p>Warhammer Survivors is a standalone Auroch Digital game, not a Vampire Survivors DLC. We do not provide an unofficial network patch or claim a working co-op mod.</p>''')]
 body=''.join(f'<section id="{i}"><h2>{h}</h2>{t}</section>'for i,h,t in sections)
 title='Warhammer Survivors Co-op: Solo Status & Friends Options'
 desc='Warhammer Survivors launches as single-player. Separate squads from co-op and choose a workable survivors game for local, online or mobile friends.'
 html=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="https://megabonk.org{ROUTE}"><meta property="og:type" content="article"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="https://megabonk.org{ROUTE}"><meta property="og:image" content="https://megabonk.org/assets/warhammer-survivors/squad-1280.webp"><link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/pokebonk/site.css"><link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/vampire-survivors/site.css">{NITRO_ADS}</head><body class="guide-layout vs-guide"><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="/"><span>Megabonk.org<small>Independent games &amp; guides</small></span></a><nav class="desktop-nav" aria-label="Warhammer Survivors navigation">{nav}</nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Warhammer Survivors mobile navigation">{nav}</nav></details></div></header><main id="main" class="wrap"><header class="article-head" id="guide"><p>WARHAMMER SURVIVORS · PRE-RELEASE GUIDE</p><h1>Can you play Warhammer Survivors in co-op?</h1><div class="answer"><p><strong>No launch co-op has been announced: Warhammer Survivors is single-player.</strong> Its squad followers are not a multiplayer mode. If playing with friends is the deciding factor, compare the local and online alternatives below before buying extra copies.</p></div><p class="byline">Megabonk.org editors · Checked 7 November 2026 · Full release planned for 10 November · Source-based, not a gameplay test</p></header><nav class="toc" aria-label="On this page">{''.join(f'<a href="#{i}">{h}</a>'for i,h,_ in sections)}</nav><div class="article-layout"><article class="prose">{body}<p><a href="#guide">Back to top ↑</a></p></article></div></main><footer class="footer"><div class="wrap footer-grid"><div><strong>Independent player guides</strong><p>Not affiliated with Auroch Digital, Games Workshop or poncle. Game names and images belong to their owners.</p><a href="/#more-games">More games →</a></div><nav aria-label="Site information"><a href="/about/">About</a><a href="/contact/">Contact</a><a href="/privacy-policy">Privacy</a></nav></div></footer></body></html>'''
 p=ROOT/'warhammer-survivors/co-op/index.html';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(html,encoding='utf8')
 from warhammer_survivors_pages import build as build_tasks
 build_tasks()
 from warhammer_v321 import apply as v321
 v321()
 from warhammer_characters import build as build_characters
 build_characters()
 from warhammer_fill_v323 import build as build_fill
 build_fill()
 from warhammer_buquan_20261208 import build as build_buquan
 build_buquan()
 from warhammer_buquan_20261208_r2 import build as build_buquan_r2
 build_buquan_r2()
 from warhammer_buquan_20261222 import build as build_buquan_1222
 build_buquan_1222()
 from warhammer_buquan_20261224 import build as build_buquan_1224
 build_buquan_1224()
 from warhammer_buquan_20261225 import build as build_buquan_1225
 build_buquan_1225()
 from warhammer_buquan_20261226 import build as build_buquan_1226
 build_buquan_1226()
 from warhammer_secrets_codes import build as build_secrets_codes, build_de as build_secrets_codes_de
 build_secrets_codes(as_of_updated=True)
 build_secrets_codes_de(as_of_updated=True)
 from warhammer_trust import build as build_trust
 build_trust()
 # v3.24/v3.25: nav, breadcrumbs, related guides, footer and registries from data/warhammer-survivors-pages.json
 import subprocess,sys
 subprocess.run([sys.executable,str(Path(__file__).resolve().parent/'register_page.py'),str(ROOT),'warhammer-survivors'],check=True)
 for _rel in (
  'warhammer-survivors/secrets/index.html',
  'warhammer-survivors/updates/index.html',
  'warhammer-survivors/majoris-boss/index.html',
  'warhammer-survivors/co-op/index.html',
  'warhammer-survivors/bosses/index.html',
  'warhammer-survivors/tier-list/index.html',
  'warhammer-survivors/evolutions/index.html',
  'warhammer-survivors/legend-of-catachan/index.html',
  'warhammer-survivors/ru/extremis-bosses/index.html',
  'warhammer-survivors/es/jefes-extremis/index.html',
  'warhammer-survivors/de/bosse-besiegen/index.html',
  'warhammer-survivors/de/geheimnisse/index.html',
  'warhammer-survivors/de/legende-von-catachan/index.html',
 ):
  _p=ROOT/_rel;write_html(_p,_p.read_text(encoding='utf8'),encoding='utf8')
 f=ROOT/'index.html';write_html(f,f.read_text(encoding='utf8'),encoding='utf8')
if __name__=='__main__':build()
