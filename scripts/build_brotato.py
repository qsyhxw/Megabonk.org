"""Generate the reviewed Brotato section using the site's shared layout."""
from pathlib import Path
from html import escape
import json
from site_analytics import write_html
from brotato_content import PAGES,STORE,BASE,NEWS,PRESS,link,p,table
ROOT=Path(__file__).resolve().parents[1]
PREFIX='/brotato/'
AD='<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
MEDIA=json.loads((ROOT/'data/brotato-media.json').read_text(encoding='utf8'))
NAV=[('Start here',PREFIX),('Evolution',PREFIX+'evolution/'),('Co-op',PREFIX+'co-op/'),('Guides',PREFIX+'#guides'),('More games','/#more-games')]

def figure(key, loading='lazy'):
 m=MEDIA[key]
 cap='' if m.get('hide_caption') else f'<figcaption>{m["caption"]} {m["source_text"] if m.get("source_text") else link(m["source"],"Image source")}</figcaption>'
 return f'<figure class="game-image"><a href="{m["path"]}"><img src="{m["path"]}" width="{m["width"]}" height="{m["height"]}" alt="{escape(m["alt"],quote=True)}" loading="{loading}"></a>{cap}</figure>'

def shell(route,title,desc,body,image='steam-0',error=False,hub=False,fmt=None):
 nav=''.join(f'<a href="{u}">{t}</a>'for t,u in NAV)
 hubcss='<link rel="stylesheet" href="/assets/brotato/hub.css">' if hub else ''
 fmt_attr=f' data-format="{fmt}"' if fmt else ''
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><meta name="description" content="{escape(desc,quote=True)}"><link rel="canonical" href="https://megabonk.org{route}"><meta property="og:type" content="article"><meta property="og:title" content="{escape(title,quote=True)}"><meta property="og:description" content="{escape(desc,quote=True)}"><meta property="og:url" content="https://megabonk.org{route}"><meta property="og:image" content="https://megabonk.org{MEDIA[image]['path']}">{'<meta name="robots" content="noindex,follow">'if error else AD}<link rel="icon" href="/assets/brotato/favicon.ico"><link rel="apple-touch-icon" href="/assets/brotato/icon-180.png"><link rel="stylesheet" href="/assets/guide-article-layout.css"><link rel="stylesheet" href="/assets/brotato/theme.css">{hubcss}</head><body{fmt_attr} class="guide-layout bt-theme {"bt-hub" if hub else "bt-guide"}"><a class="skip" href="#main">Skip to content</a><header class="top"><div class="wrap"><a class="brand" href="/brotato/"><img src="/assets/brotato/logo.svg" width="44" height="44" alt=""><span>Brotato<small>Independent player guides</small></span></a><nav class="desktop-nav" aria-label="Brotato navigation">{nav}</nav><details class="mobile-nav"><summary>Menu</summary><nav class="mobile-links" aria-label="Brotato mobile navigation">{nav}</nav></details></div></header><main class="wrap" id="main">{body}</main><footer class="footer"></footer></body></html>'''

def article(slug,title,desc,answer,image,sections):
 toc='<nav class="toc" aria-label="On this page">'+''.join(f'<a href="#{i}">{h}</a>'for i,h,_ in sections)+'</nav>'
 review_date='26 December 2026' if slug in {'steam-workshop-suspended','mods','updates'} else '23 December 2026' if slug in {'bosses','evolution','caveman','shop'} else '4 December 2026' if slug in {'veteran','co-op'} else ('26 November 2026' if slug in {'unlocks','platforms','saves'} else '9 November 2026')
 h1='Brotato Steam Workshop Suspended — Malicious Mods Safety & Fix Guide' if slug=='steam-workshop-suspended' else title
 answer_html=answer if answer.lstrip().startswith('<') else f'<p>{answer}</p>'
 byline=f'Megabonk.org · Updated {review_date} · Default branch (22 Dec patch)' if slug=='steam-workshop-suspended' else f'Megabonk.org editors · Checked {review_date} · Source-based guidance, no gameplay test'
 fmt='fix' if slug=='steam-workshop-suspended' else None
 body=f'<header class="article-head" id="guide"><p class="eyebrow">BROTATO · FIELD GUIDE</p><h1>{h1}</h1><div class="answer">{answer_html}</div><p class="byline">{byline}</p></header><div class="article-layout">'+toc+'<article class="prose">'
 for n,(i,h,t) in enumerate(sections):
  body+=f'<section id="{i}"><h2>{h}</h2>{t}</section>'
  if n==0:body+=figure(image,'eager' if slug=='steam-workshop-suspended' else 'lazy')
 body+='<p><a href="#guide">Back to top ↑</a></p></article></div>'
 return shell(PREFIX+slug+'/',title,desc,body,image,fmt=fmt)

def home():
 from brotato_home import manifest,hero,blocks
 m=manifest();tasks,middle,faq=blocks(m)
 prose='<div class="article-layout"><article class="prose"><section id="setup"><h2>Primal Dread installation and platform check</h2>'+table(['Your copy','Action','Why'],[['Steam PC, base game owned','Install the DLC in the same Steam account, then inspect Item Sets.','Steam says the base game is required.'],['No base game','Compare the base game plus DLC bundle against separate purchases.','Primal Dread is expansion content.'],['PS5, PS4, Xbox, Switch or Switch 2','Wait for a platform-specific Primal Dread listing and confirmed launch.','Publisher briefing gives early 2027, not an exact day.'],['iOS or Android','Check the mobile publisher’s own listing when available.','The PC DLC purchase does not establish mobile ownership.'],['Steam Deck','Use the Steam PC entitlement path.','A console release window is a separate question.']])+p(link(STORE,'Steam DLC listing')+' confirms the base-game requirement. '+link(PRESS,'Publisher press briefing')+' gives the console and mobile window. Check your region’s storefront before purchasing.')+'</section>'+figure('item-set')+'<section id="missing"><h2>If installed content is missing</h2><ol><li>Confirm the DLC is owned by the account running the base game.</li><li>In Steam Library → Brotato → Properties → DLC, check installation.</li><li>Update and restart the game.</li><li>Open Item Sets from Character Selection and inspect Primal Dread, including the separate Curse and Evolution switches added on 2 December.</li><li>If the issue persists, record the game version, branch and active mods before asking support.</li></ol>'+p('The developer’s '+link(NEWS,'1.2 and 2 December announcements')+' explain that Item Sets can disable expansions, free updates, or Curse and Evolution separately. A missing character or shop item can be an enabled-content or switch issue. Use the <a href="/brotato/mods/">mod checklist</a> if the updated game crashes.')+'</section><section id="buy"><h2>Choose expansion content by the run you want</h2>'+p('Primal Dread adds the Jungle, Evolution and new characters, weapons and items. Abyssal Terrors is a separate expansion. If your goal is learning the base loop, begin with a simpler enabled-content set or toggle Curse or Evolution off in Item Sets while keeping the rest of the DLC. Choose Primal Dread with Evolution on when you want to manage the trade-off between stronger weapon or item scaling and changed enemy hazards. Use our <a href="/brotato/evolution/">Evolution guide</a> to understand that decision.')+p('The 22 December 2026 default-branch Codex patch is now live alongside the 2 December Steam Balancing Patch and 3 December Hotfix 1.2.0.6, adding the in-game Codex Mechanics tab (Primary Stats, Evolution, Curse, Endless and Misc.), 6-character pool/ban updates, separate Curse/Evolution switches, 2 starting weapon picks for five base characters and fixes for Caveman + Knot weapon burning, duplicated Jungle elites, Brachiosaurus foot damage and co-op weapon combining. Check the <a href="/brotato/updates/#codex-beta">live change summary</a> and <a href="/brotato/evolution/">Evolution choices</a> before copying an older launch build.')+p('New Dawn appears separately in Item Sets. It is not another name for Primal Dread. See <a href="/brotato/updates/">the update and branch guide</a> when a video appears to show different rules.')+'</section><section id="references"><h2>Reference and community routes</h2>'+p('Use '+link(BASE,'Steam’s base-game page')+' for the official product, '+link(NEWS,'developer announcements')+' for patches, and '+link('https://www.reddit.com/r/brotato/','r/brotato')+' for player discussion. Include map, branch, difficulty and Item Sets when asking for build help. '+link('https://steamdb.info/app/1942280/','SteamDB')+' is a third-party history and statistics service. Its player figures are not search volume.')+p('These pages synthesize public sources. Character reports retain their own source limitations. We have not completed game runs, tested multiplayer hardware or verified mod packages.')+'</section></article></div>'
 body=hero(figure("steam-0","eager"))+tasks+prose+middle+faq
 return shell(PREFIX,'Brotato Guides — Primal Dread Setup, Evolution and Co-op','Set up Brotato Primal Dread, check console timing, choose Evolution and find source-based Caveman, Veteran, co-op and update guides.',body,hub=True)

def build():
 for page in PAGES:
  f=ROOT/'brotato'/page[0]/'index.html';f.parent.mkdir(parents=True,exist_ok=True);write_html(f,article(*page),encoding='utf8')
 write_html(ROOT/'brotato/index.html',home(),encoding='utf8')
 write_html(ROOT/'brotato/404.html',shell('/brotato/404','Page not found | Brotato Guides','Find a Brotato task guide.','<article class="legal"><h1>Page not found</h1><p><a href="/brotato/">Return to Brotato guides</a></p></article>',error=True),encoding='utf8')
 f=ROOT/'index.html';write_html(f,f.read_text(encoding='utf8'),encoding='utf8')

 from brotato_trust import build as build_trust
 build_trust()
 import subprocess,sys
 subprocess.run([sys.executable,str(ROOT/'scripts/register_page.py'),str(ROOT),'brotato'],check=True)
 import register_page as rp
 m=rp.load(ROOT,'brotato');f=ROOT/'brotato/404.html';t=f.read_text(encoding='utf8')
 nav=rp.nav_html(m,None)
 import re
 t=re.sub(r'(<nav class="(?:desktop-nav|mobile-links)"[^>]*>).*?(</nav>)',lambda x:x[1]+nav+x[2],t,flags=re.S)
 ends=list(re.finditer(r'<footer[^>]*>.*?</footer>',t,flags=re.S))
 t=t[:ends[-1].start()]+rp.footer_html(m)+t[ends[-1].end():] if ends else t.replace('</body>',rp.footer_html(m)+'</body>',1)
 write_html(f,t,encoding='utf8')
 print('Built Brotato hub, seven task pages, About/Contact and scoped 404')
if __name__=='__main__':build()
