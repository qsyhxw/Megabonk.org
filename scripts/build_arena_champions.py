NITRO_ADS = '<script data-cfasync="false">window.nitroAds=window.nitroAds||{createAd:function(){return new Promise(e=>{window.nitroAds.queue.push(["createAd",arguments,e])})},addUserToken:function(){window.nitroAds.queue.push(["addUserToken",arguments])},queue:[]};</script><script data-cfasync="false" async src="https://s.nitropay.com/ads-2373.js"></script><script defer src="/assets/nitropay-units.js?v=20261223"></script>'
"""Build the Arena of Champions original-game entry and quickstart."""
from html import escape
from pathlib import Path

from play_recommendations import recommendations, stylesheet
from register_page import apply_page, load
from site_analytics import write_html

ROOT = Path(__file__).resolve().parents[1]
GAME_ID = 'arena-of-champions'
GAME = 'https://arenaofchampions.live/'
ASSETS = '/assets/arena-of-champions'


def build():
    manifest = load(ROOT, GAME_ID)
    url = manifest['base']
    canonical = manifest['site'] + url
    title = escape(manifest['pages'][0]['title'])
    task_cards = ''.join(
        f'<a href="#{task["id"]}"><strong>{escape(task["label"])} <span aria-hidden="true">↘</span></strong>'
        f'<span>{escape(task["summary"])}</span></a>'
        for task in manifest['tasks']
    )
    trust_links = ''.join(
        f'<a href="{link["href"]}">{escape(link["label"])}</a>'
        for link in manifest['trust_links']
    )
    body = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Play Arena of Champions Online | Megabonk.org</title>
<meta name="description" content="Open the original Arena of Champions browser game and find guest sign-in, Windows download, save progress and connection help.">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="/favicon.ico">
<link rel="stylesheet" href="/assets/guide-article-layout.css">
<link rel="stylesheet" href="{ASSETS}/theme.css">
<link rel="stylesheet" href="{ASSETS}/hub.css">
<meta property="og:type" content="website">
<meta property="og:title" content="Play Arena of Champions Online">
<meta property="og:description" content="A WoW-style arena PvP game, hosted by its original project.">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{manifest['site']}{ASSETS}/town-1052.webp">
{NITRO_ADS}
</head>
<body class="arena-of-champions-theme arena-of-champions-hub guide-layout" data-format="play" data-v320="1">
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap">
    <a class="brand" href="{url}"><span class="brand-mark" aria-hidden="true">A</span> Arena of Champions</a>
    <nav class="desktop-nav" aria-label="Main navigation"></nav>
    <details class="mobile-nav">
      <summary>Menu</summary>
      <nav class="mobile-links" aria-label="Mobile navigation"></nav>
    </details>
  </div>
</header>
<main id="main">
  <header class="arena-hero" id="guide">
    <figure class="arena-backdrop"><img src="{ASSETS}/town-640.webp" srcset="{ASSETS}/town-640.webp 640w, {ASSETS}/town-1052.webp 1052w" sizes="100vw" width="1052" height="473" fetchpriority="high" alt="Heroes gather around torchlight in the original Arena of Champions town lobby"><figcaption>Town lobby, captured 1 Nov 2026</figcaption></figure>
    <div class="wrap arena-hero-in">
      <div class="arena-intro" id="play">
        <p class="arena-platform">Desktop browser <span aria-hidden="true">·</span> PvP <span aria-hidden="true">·</span> Guest play</p>
        <h1>{title}</h1>
        <p class="arena-lead">Pick a hero and queue for WoW-style arena fights. Start with a desktop browser and a keyboard and mouse.</p>
        <ul class="bracket-chips" aria-label="Match sizes"><li>1v1</li><li>2v2</li><li>3v3</li></ul>
        <div class="arena-cta">
          <a class="primary" href="{GAME}" target="_blank" rel="noopener noreferrer">Open original game <span aria-hidden="true">↗</span></a>
          <p class="arena-destination">arenaofchampions.live opens in a new tab.</p>
        </div>
      </div>
    </div>
  </header>
<div class="wrap">
  <nav class="task-grid" aria-label="On this page">{task_cards}</nav>

  <article class="arena-notes prose" aria-label="Arena of Champions starting guide">
    <section id="start">
      <h2>From guest sign-in to the arena</h2>
      <ol class="start-steps">
        <li><strong>Enter as a guest.</strong> Wait for the sign-in screen on the original site, then choose <b>Play as Guest</b>. Your heroes, talents, settings and ratings stay tied to that session from your first match.</li>
        <li><strong>Set up controls and utility slots.</strong> Pick a hero, open <b>Key Bindings</b> and check targeting keys: default bindings use <kbd>Shift</kbd>+<kbd>F1</kbd>–<kbd>F3</kbd> for arena enemies and <kbd>F2</kbd>/<kbd>F3</kbd> for teammates. The mouse wheel can also be bound with modifiers, and <b>Lock action bar</b> stops accidental drags (<kbd>Shift</kbd>-drag still moves spells). Click the gold arrow above the two utility slots beside your bar to swap between <b>Gladiator's Medallion</b>, <b>Bandage</b>, <b>Infuse</b>, <b>Hustle</b> and <b>Healing Tonic</b>.</li>
        <li><strong>Practice, duel or queue.</strong> Warm up against <b>Practice</b> bots, challenge players in town to a <b>Duel</b>, or enter the stands to <b>Watch</b> matches (<kbd>Tab</kbd> follows fighters). When ready, queue for <b>1v1</b>, <b>2v2</b> or <b>3v3</b> (rated or unrated). Later client builds (v0.37+) also list a rated <b>Solo Shuffle</b> queue.</li>
      </ol>

      <h3>Classes and modes at a glance</h3>
      <p>The core roster is built around classic Warcraft-style arena classes with distinct specs and crowd-control kits: <strong>Warrior</strong>, <strong>Mage</strong>, <strong>Priest</strong>, <strong>Rogue</strong>, <strong>Hunter</strong>, <strong>Paladin</strong>, <strong>Warlock</strong>, <strong>Druid</strong> and <strong>Shaman</strong> (with <strong>Death Knight</strong> listed in later v0.37+ client notes). Because balance patches and rating resets change the meta frequently and there is no public web win-rate API, check the in-game leaderboard class filter before committing to a main.</p>
    </section>

    <section id="desktop">
      <h2>Windows download, safety and guest progress</h2>
      <p>You can play immediately in a desktop browser without installing anything, or switch to the standalone Windows app on the exact same server. There is no official Steam page and no official Android APK or iOS app.</p>
      <div class="arena-table-wrap">
        <table class="arena-table">
          <thead>
            <tr><th>Platform</th><th>How to play</th><th>Best for</th></tr>
          </thead>
          <tbody>
            <tr><td>Desktop browser</td><td>Open <strong>arenaofchampions.live</strong> in a WebGL/WebGPU-capable browser and click <strong>Play as Guest</strong>.</td><td>Instant sessions on Windows, macOS or Linux without installing files.</td></tr>
            <tr><td>Windows client</td><td>Click <strong>Download for Windows</strong> on the original sign-in screen (auto-updates after install).</td><td>Lower latency and smoother frame pacing if the browser build feels laggy.</td></tr>
            <tr><td>Steam / Mobile</td><td>Not officially listed on Steam, Google Play or the App Store.</td><td>Avoid third-party APK or mirror EXE re-uploads; use a desktop keyboard and mouse.</td></tr>
          </tbody>
        </table>
      </div>
      <p><strong>Windows SmartScreen notice:</strong> The original client notes that Windows may show a <em>"Windows protected your PC"</em> prompt on first launch because the standalone executable is not yet code-signed. Only run a file downloaded directly from the <strong>Download for Windows</strong> button on <code>arenaofchampions.live</code>, then use <strong>More info</strong> if you choose to proceed.</p>
      <p><strong>Keeping guest progress and appearing on leaderboards:</strong> Signing out of a guest session on the same device does not erase it—clicking <strong>Play as Guest</strong> restores it. To move your progress to the Windows app, play on another device, or appear on the in-game leaderboard, click <strong>Save Progress</strong> in the bottom-right corner in town, register an email, name and password, and sign in with that account in the Windows client. Keep your browser data until you confirm the account loads your heroes.</p>
      <figure class="game-image" data-game-image="aoc-login">
        <a href="{ASSETS}/login-1280.webp" aria-label="Open full-size Arena of Champions sign-in screenshot">
          <img src="{ASSETS}/login-800.webp" srcset="{ASSETS}/login-800.webp 800w, {ASSETS}/login-1280.webp 1280w" sizes="(max-width:800px) calc(100vw - 56px), 700px" width="1400" height="900" loading="lazy" alt="The original Arena of Champions sign-in menu offers guest access and a Windows download">
        </a>
      </figure>
    </section>

    <section id="help">
      <h2>Connection, loading and lag fixes</h2>
      <p>Start at the <a href="#play">original game link</a> in an up-to-date desktop browser, then match your symptom below:</p>
      <div class="arena-table-wrap">
        <table class="arena-table">
          <thead>
            <tr><th>Symptom</th><th>Likely cause</th><th>What to do</th></tr>
          </thead>
          <tbody>
            <tr><td>Security verification screen</td><td>Cloudflare browser check before the game loads.</td><td>Wait for the verification step to finish instead of rapidly refreshing; disable aggressive script blockers on the game domain.</td></tr>
            <tr><td>Stuck on "Loading..."</td><td>First visit downloads the WebAssembly build (~11 MB transfer, ~50 MB unpacked).</td><td>Keep the tab active on a stable connection for a minute, or test in a clean Chrome/Edge window without extensions.</td></tr>
            <tr><td>"Failed to start:" or blank canvas</td><td>Browser WebGL/WebGPU or hardware acceleration issue.</td><td>Enable hardware acceleration in browser settings, update GPU drivers, and copy the full error suffix if asking for help in Discord.</td></tr>
            <tr><td>"Something went wrong on the server"</td><td>Temporary server restart, patch deploy or queue hiccup.</td><td>Wait a few minutes and reconnect; check the in-town Discord server for live maintenance notices.</td></tr>
            <tr><td>High ping or choppy browser play</td><td>Browser WebAssembly/render overhead.</td><td>Toggle FPS and latency in the interface settings; if ping stays high in the browser, switch to the official Windows client.</td></tr>
          </tbody>
        </table>
      </div>
      <p class="arena-check">Checked 4 December 2026: arenaofchampions.live currently shows a browser security verification screen before the sign-in menu. Screenshots on this page show the original client captured on 1 November 2026.</p>
    </section>

    <section id="choose">
      <h2>Other games named Arena of Champions</h2>
      <p>Several unrelated games and modes share the same name. Use the table below to make sure you are in the right place:</p>
      <div class="arena-table-wrap">
        <table class="arena-table">
          <thead>
            <tr><th>Title</th><th>Genre &amp; platform</th><th>How it differs</th></tr>
          </thead>
          <tbody>
            <tr><td>Arena of Champions (this page)</td><td>Browser &amp; Windows PvP arena</td><td>Manual WoW-style abilities, 1v1/2v2/3v3 queues and town duels at arenaofchampions.live.</td></tr>
            <tr><td><a href="/azeroth-survivors/">Azeroth Survivors</a></td><td>Browser auto-attack survivors</td><td>PvE enemy waves and automatic spells with completely separate characters, builds and saves.</td></tr>
            <tr><td>Genshin Impact / Last Epoch / Immortals Fenyx Rising</td><td>In-game event or wave mode</td><td>Built-in modes inside those games (such as Genshin TCG), not a standalone browser arena.</td></tr>
            <tr><td>Arena Champions (Android / Roblox)</td><td>Mobile fighting / Roblox</td><td>Separate mobile and Roblox projects by different developers; not a mobile port of arenaofchampions.live.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="faq">
      <h2>Frequently asked questions</h2>
      <div class="faq-list">
        <div class="faq-item">
          <h3>Is Arena of Champions safe to download, and is it on Steam or mobile?</h3>
          <p>Arena of Champions is not on Steam, Google Play or the App Store. Play directly in a desktop browser or use only the Download for Windows button on the arenaofchampions.live sign-in screen. Windows may show a SmartScreen warning on first launch because the standalone client is not yet code-signed; avoid third-party EXE or APK mirrors.</p>
        </div>
        <div class="faq-item">
          <h3>How do I save guest progress and move to the Windows client?</h3>
          <p>In town, click Save Progress in the bottom-right corner and create an account with an email, name and password. Then open the Windows app and sign in with that account. On the same device, signing out of a guest does not erase it, and Play as Guest brings it back.</p>
        </div>
        <div class="faq-item">
          <h3>Why is Arena of Champions not loading or lagging in my browser?</h3>
          <p>Wait for any Cloudflare browser check to clear and give the first-time WebAssembly download a moment to finish. If you see a "Failed to start:" error, enable browser hardware acceleration and update GPU drivers. If matches feel laggy in the browser, switching to the official Windows client usually improves frame pacing and latency.</p>
        </div>
        <div class="faq-item">
          <h3>Where can I find the Arena of Champions Discord and leaderboard?</h3>
          <p>Once inside the town lobby, look for the in-town Discord NPC (Khan Thunderhoof) or the Join our Discord button for patch notes and matchmaking chat. The class-filtered leaderboard is inside the game client, and guest profiles appear on it after you use Save Progress.</p>
        </div>
        <div class="faq-item">
          <h3>Arena PvP or a survival run?</h3>
          <p>Choose Arena of Champions for online PvP with manual abilities. Choose Azeroth Survivors for automatic spells and enemy waves. The two games use separate characters, builds and saves.</p>
        </div>
      </div>
    </section>
  </article>

  {recommendations(GAME_ID, limit=4)}
</div>
</main>
<footer class="footer">
  <div class="wrap footer-grid">
    <div><strong>Arena of Champions</strong><p>Independent game guide by Megabonk.org.</p></div>
    <nav aria-label="Site information">{trust_links}<a href="#more-games">More games</a></nav>
  </div>
</footer>
</body>
</html>
'''
    target = ROOT / GAME_ID / 'index.html'
    write_html(target, stylesheet(apply_page(body, manifest, '')), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    build()
