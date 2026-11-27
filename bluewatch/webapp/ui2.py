"""BlueWatch 2.0 look, shared by every page.

One place for what used to be copied into each template: the top bar
(Bluetooth rune + "Blue" in brand blue, "Watch" in white, the menu), a big
glitching page title like Config's, the themes and the box rules. Each page
template is passed through apply() once at import (see server.py), which
swaps its old top bar for this one, adds the hero title and links
/ui2.css and /ui2.js. The page's own CSS and JS keep working; ui2.css
only overrides tokens and shapes.

Design (operator, 2026-11-22; sketches in ../design/device-details-2.0/):
- Two themes only: "cyberpunk" (default, the Arctic Scream palette, a
  selectable accent ICE/AURORA/VIOLET/PLASMA) and high contrast (black on
  white or white on black, no grey carrying meaning).
- Square corners everywhere. No outlines around boxes. Large boxes get
  accent corner brackets, small ones a straight coloured top line.
- "All devices" is not in the menu; it is reached from the dashboard.
"""

import html as _html
import re

BRAND_BLUE = "#4f8cff"

NAV = [
    ("dashboard", "/", "Dashboard"),
    ("radar", "/radar", "Radar"),
    ("crowd", "/crowd", "Crowd"),
    ("mesh", "/mesh", "Mesh"),
    ("mesh2", "/mesh2", "Mesh 2"),
    ("mesh3", "/mesh3", "Mesh 3"),
    ("ears", "/ears", "Ears"),          # shown once an ear is set up (ui2.js)
    ("rf", "/rf", "RF log"),
    ("config", "/settings", "Config"),
]

_RUNE = ('<svg class="brand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg>')


def header(active: str) -> str:
    links = "".join(
        f'<a href="{href}" class="nav-link{" active" if key == active else ""}"'
        + (' data-nav-ears hidden' if key == "ears" and key != active else "") + f'>{label}</a>'
        for key, href, label in NAV
    )
    return (
        '<header class="topbar ui2-bar">'
        '<div class="topbar-left">'
        f'<a href="/" class="brand" aria-label="BlueWatch">{_RUNE}<span class="brand-text">Blue<span>Watch</span></span></a>'
        f'<nav class="nav">{links}</nav>'
        '</div>'
        '<div class="topbar-right ui2-tools">'
        '<button type="button" class="ui2-btn" id="ui2-accent" title="Accent colour">ICE</button>'
        '<button type="button" class="ui2-btn" id="ui2-theme" title="Theme: cyberpunk / high contrast">CYBER</button>'
        # Old pages look up #theme-toggle; keep a hidden one so their scripts don't break.
        '<button type="button" id="theme-toggle" hidden></button>'
        '</div>'
        '</header>'
    )


def hero(title: str, kana: str = "", right: str = "", tools: str = "") -> str:
    t = _html.escape(title)
    return (
        '<section class="ui2-hero">'
        # The kana sits on its own line above the whole row, so the title,
        # intro and control box below all start at the same height.
        + (f'<div class="config-kana ui2-kana">{_html.escape(kana)}</div>' if kana else "")
        + '<div class="hero-title">'
        + f'<h1 class="mark" data-t="{t}">{t}<i aria-hidden="true"></i></h1>'
        '</div>'
        f'<div class="ui2-hero-right">{right}</div>'
        f'<div class="ui2-hero-tools">{tools}</div>'
        '</section>'
    )


# Runs in <head> before first paint: only the two 2.0 themes exist, so an old
# saved "dark"/"light" becomes "cyberpunk". ?theme=contrast-dark (or
# contrast-light / cyberpunk) in the address picks one, e.g. for a wall display.
# Demo mode (?demo=1) for screenshots: answers made up for the 2.0 panels and
# pages that have no demo of their own, so no real names, messages or sensor
# IDs end up in a picture. Installed in <head>, before any page script fetches.
_DEMO_EARLY = r"""<script>(function(){try{
if(!(/[?&]demo=1/.test(location.search)||localStorage.getItem('bluewatch_demo_mode')==='true'))return;
var F=window.fetch.bind(window),now=Date.now();
var N=['Guest Phone','Kitchen Speaker','Smart Plug','Wireless Headset','Fitness Tracker','Smart TV','Tablet','Car Bluetooth','IoT Sensor','Robot Vacuum'];
function iso(s){return new Date(now-s*1000).toISOString();}
function J(o){return new Response(JSON.stringify(o),{headers:{'Content-Type':'application/json'}});}
var MSG=[['meshtastic','LongFast','Fjellrev','Morning! Anyone on the north side hearing me?',95],['meshtastic','LongFast','Nordlys Base','Loud and clear, 3 hops',80],
['meshcore','Public','Hiker-07','Repeater on the ridge is up again',300],['meshcore','#norway','Kystvakt','Test from the harbour',620],
['meshtastic','LongFast','Solar Node 2','Battery 87 %, all good',900],['meshcore','Public','Fjellrev','Thanks for the relay',1300],
['aprs','APLRT1','LA9XYZ-7','!6939.12N/01857.20E> LoRa APRS test',1800]];
function mesh(){return{messages:MSG.map(function(m,i){return{id:1000-i,network:m[0],channel:m[1],channel_idx:0,sender_name:m[2],sender_id:'!'+(305419896+i).toString(16),text:m[3],rssi:-90-i*3,snr:6-i,hops:i%3,received_at:iso(m[4])};}),
counts:{meshtastic:{messages:42,senders:9},meshcore:{messages:17,senders:5}},status:{meshtastic:'connected (demo)',meshcore:'connected (demo)'}};}
window.fetch=function(u,o){var url=String(u&&u.url||u),get=!o||!o.method||o.method==='GET';
if(get&&/^\/api\/mesh\/messages/.test(url))return Promise.resolve(J(mesh()));
if(get&&/^\/api\/lora-feed/.test(url)){var m=mesh();return Promise.resolve(J({messages:m.messages,status:m.status,lorawan:[{mac:'lorawan:0x000013',friendly_name:'The Things Network (LoRaWAN)',vendor:'The Things Network',last_seen:iso(140),rf_state:{operator:'The Things Network',netid:'0x000013',devices_last_hour:4}}]}));}
if(get&&/^\/api\/watch-names/.test(url))return Promise.resolve(J({text:'veh\nMyCar\nPixel*',names:[{line:'veh',hits:[{mac:'demo-1',name:'veh204',radio:'wifi',last_seen:iso(60)}]},{line:'MyCar',hits:[{mac:'demo-2',name:'MyCar',radio:'ble',last_seen:iso(7200)}]},{line:'Pixel*',hits:[]}]}));
if(get&&/^\/api\/sites/.test(url))return Promise.resolve(J({site_name:'Home',token_set:true,sites:[{id:'d1',name:'Cabin',url:'http://cabin.example:8080',state:'online',summary:{active_today:23,alerts:[],drones:[]}}]}));
if(get&&/^\/api\/rf-log/.test(url))return F(u,o).then(function(r){return r.json();}).then(function(ev){return J((ev||[]).map(function(e,i){var raw=Object.assign({},e.raw||{});if('id' in raw)raw.id=100+i%17;return Object.assign({},e,{device_key:'RF:'+e.model+':'+(100+i%17),raw:raw});}));});
if(get&&/^\/api\/device\/[^\/?]+(\?|$)/.test(url))return F(u,o).then(function(r){return r.json();}).then(function(d){if(d&&d.device){var h=0,m=String(d.device.mac||'');for(var i=0;i<m.length;i++)h=(h*31+m.charCodeAt(i))>>>0;
['friendly_name','name_conflict_name','identity_label','ibeacon_label'].forEach(function(k){if(d.device[k])d.device[k]=N[h%N.length];});}return J(d);});
if(get&&/^\/api\/settings(\?|$)/.test(url))return F(u,o).then(function(r){return r.json();}).then(function(d){if(d){if(d.ntfy_topic)d.ntfy_topic='bluewatch-demo-alerts';if(d.ntfy_token)d.ntfy_token='';if(d.heartbeat_url)d.heartbeat_url='https://example.com/ping';if(d.watch_names)d.watch_names='veh\nMyCar';if(d.trusted_ssids)d.trusted_ssids='HomeNet';}return J(d);});
if(get&&/^\/api\/mesh\/config/.test(url))return F(u,o).then(function(r){return r.json();}).then(function(d){if(d&&d.config){d.config.node_name='BlueWatch Demo';d.config.node_id_text='!12345678';}return J(d);});
if(get&&/^\/api\/dayring/.test(url))return F(u,o).then(function(r){return r.json();}).then(function(d){(d.most_seen||[]).forEach(function(x,i){x.name=N[i%N.length];});(d.alerts||[]).forEach(function(a,i){a.name=N[(i+5)%N.length];});return J(d);});
return F(u,o);};
}catch(e){}})();</script>"""

_EARLY = (
    "<script>(function(){try{var d=document.documentElement,q=new URLSearchParams(location.search).get('theme'),"
    "t=q||localStorage.getItem('bluewatch_theme');"
    "if(t!=='contrast-dark'&&t!=='contrast-light')t='cyberpunk';localStorage.setItem('bluewatch_theme',t);"
    "d.setAttribute('data-theme',t);var a=localStorage.getItem('bluewatch_accent');"
    "if(a)d.setAttribute('data-accent',a);}catch(e){}})();</script>"
)

# The title face Config already uses (Google Fonts, same link as SETTINGS_TEMPLATE).
_FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&display=swap" rel="stylesheet">')

_HEADER_RE = re.compile(r'<header class="topbar">.*?</header>', re.S)


def apply(page: str, active: str, title: str = "", kana: str = "", right: str = "", tools: str = "") -> str:
    """The template with the 2.0 top bar, hero title and stylesheet."""
    out, n = _HEADER_RE.subn(lambda m: header(active) + (hero(title, kana, right, tools) if title else ""), page, count=1)
    if n != 1:
        raise ValueError(f"ui2.apply: no top bar found for {active}")
    out = re.sub(r"<html([^>]*)>", r'<html\1 data-ui="2">', out, count=1)
    font = "" if "family=Orbitron" in out else _FONT
    out = out.replace("</head>", font + '<link rel="stylesheet" href="/ui2.css">' + _EARLY + _DEMO_EARLY + "</head>", 1)
    out = out.replace("</body>", '<script src="/ui2.js"></script></body>', 1)
    return out


UI2_CSS = r"""
/* ---------- tokens ---------- */
html[data-ui="2"] { --ui-accent: #22d3ee; --ui-glitch: #22d3ee; --ui-blue: #4f8cff; --k1: #7c8cf8; --k2: #3fb9a5; --k3: #ffcb47; --k4: #f472b6; --k5: #4fb3e8; --k6: #a78bfa;
  --ui-card: #0d1117; --ui-card-2: #161b22; --ui-track: #16222e; --ui-line: #1c232c; }
html[data-ui="2"][data-accent="aurora"] { --ui-accent: #3fb950; --ui-glitch: #3fb950; }
html[data-ui="2"][data-accent="violet"] { --ui-accent: #a78bfa; --ui-glitch: #a78bfa; }
html[data-ui="2"][data-accent="plasma"] { --ui-accent: #ff1a8c; --ui-glitch: #ff1a8c; }
html[data-ui="2"][data-theme="cyberpunk"] {
  --bg-primary: #060410; --bg-secondary: #0d1117; --bg-tertiary: #161b22; --bg-hover: #1c232c; --bg-panel: #0d1117;
  --text-primary: #eaf6fa; --text-secondary: #a6afb9; --text-muted: #7fa8b8;
  --accent-cyan: var(--ui-accent); --accent-blue: #4f8cff; --accent-red: #ff1a8c; --accent-amber: #ffcb47; --accent-orange: #a78bfa;
  --border-color: #1c232c;
}
html[data-ui="2"][data-theme="contrast-dark"] {
  --bg-primary: #000; --bg-secondary: #000; --bg-tertiary: #000; --bg-hover: #222; --bg-panel: #000;
  --text-primary: #fff; --text-secondary: #fff; --text-muted: #fff;
  --accent-cyan: #fff; --accent-blue: #fff; --accent-red: #fff; --accent-amber: #fff; --accent-orange: #fff; --accent-green: #fff;
  --border-color: #fff; --ui-accent: #fff; --ui-blue: #fff; --k1: #fff; --k2: #fff; --k3: #fff; --k4: #fff; --k5: #fff; --k6: #fff;
  --ui-card: #000; --ui-card-2: #000; --ui-track: #000; --ui-line: #fff;
}
html[data-ui="2"][data-theme="contrast-light"] {
  --bg-primary: #fff; --bg-secondary: #fff; --bg-tertiary: #fff; --bg-hover: #ddd; --bg-panel: #fff;
  --text-primary: #000; --text-secondary: #000; --text-muted: #000;
  --accent-cyan: #000; --accent-blue: #000; --accent-red: #000; --accent-amber: #000; --accent-orange: #000; --accent-green: #000;
  --border-color: #000; --ui-accent: #000; --ui-blue: #000; --k1: #000; --k2: #000; --k3: #000; --k4: #000; --k5: #000; --k6: #000;
  --ui-card: #fff; --ui-card-2: #fff; --ui-track: #fff; --ui-line: #000;
}

/* ---------- shapes: square, no outlines ---------- */
html[data-ui="2"] *, html[data-ui="2"] *::before, html[data-ui="2"] *::after { border-radius: 0 !important; }
html[data-ui="2"] body { background: var(--bg-primary) !important; background-image: none !important; }
html[data-ui="2"] .panel, html[data-ui="2"] .stat-card, html[data-ui="2"] .stat-box, html[data-ui="2"] .table-container,
html[data-ui="2"] .card, html[data-ui="2"] .modal, html[data-ui="2"] .radar-wrap, html[data-ui="2"] .list, html[data-ui="2"] .chart-card {
  border: 0 !important; box-shadow: none !important; position: relative; }
html[data-ui="2"][data-theme^="contrast"] .panel, html[data-ui="2"][data-theme^="contrast"] .stat-card,
html[data-ui="2"][data-theme^="contrast"] .table-container, html[data-ui="2"][data-theme^="contrast"] .card,
html[data-ui="2"][data-theme^="contrast"] .modal { border: 2px solid var(--text-primary) !important; }
/* large boxes: accent corner brackets */
html[data-ui="2"] .panel::before, html[data-ui="2"] .panel::after, html[data-ui="2"] .ui2-big::before, html[data-ui="2"] .ui2-big::after,
html[data-ui="2"] .table-container::before, html[data-ui="2"] .table-container::after,
html[data-ui="2"] .stat-box:not(.stat-numbers)::before, html[data-ui="2"] .stat-box:not(.stat-numbers)::after,
html[data-ui="2"] .chart-card::before, html[data-ui="2"] .chart-card::after, html[data-ui="2"] .list::before, html[data-ui="2"] .list::after,
html[data-ui="2"] .radar-wrap::before, html[data-ui="2"] .radar-wrap::after {
  content: "" !important; position: absolute !important; width: 12px !important; height: 12px !important; pointer-events: none; z-index: 1; border: 0 !important; background: none !important; }
html[data-ui="2"] .panel::before, html[data-ui="2"] .ui2-big::before, html[data-ui="2"] .table-container::before,
html[data-ui="2"] .stat-box:not(.stat-numbers)::before, html[data-ui="2"] .chart-card::before, html[data-ui="2"] .list::before, html[data-ui="2"] .radar-wrap::before {
  top: 0 !important; left: 0 !important; right: auto !important; bottom: auto !important;
  border-top: 2px solid var(--ui-accent) !important; border-left: 2px solid var(--ui-accent) !important; }
html[data-ui="2"] .panel::after, html[data-ui="2"] .ui2-big::after, html[data-ui="2"] .table-container::after,
html[data-ui="2"] .stat-box:not(.stat-numbers)::after, html[data-ui="2"] .chart-card::after, html[data-ui="2"] .list::after, html[data-ui="2"] .radar-wrap::after {
  bottom: 0 !important; right: 0 !important; top: auto !important; left: auto !important;
  border-bottom: 2px solid var(--ui-accent) !important; border-right: 2px solid var(--ui-accent) !important; }
html[data-ui="2"] .panel > .panel-header::before { display: none !important; }
html[data-ui="2"] .panel-header { background: transparent !important; border: 0 !important; color: var(--text-muted) !important;
  text-transform: uppercase; letter-spacing: .14em; font-size: .62rem !important; text-shadow: none !important; }
/* small boxes: a straight coloured top line, k1..k4 left to right */
html[data-ui="2"] .ui2-tile, html[data-ui="2"] .stat-cell, html[data-ui="2"] .cards > .card { position: relative; background: var(--ui-card-2); }
html[data-ui="2"] .ui2-tile::after, html[data-ui="2"] .stat-cell::after, html[data-ui="2"] .cards > .card::after {
  content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc, var(--ui-accent)); }
html[data-ui="2"] .cards > .card::before { display: none !important; }
html[data-ui="2"] .stat-cell:nth-child(1), html[data-ui="2"] .cards > .card:nth-child(1) { --kc: var(--k1); }
html[data-ui="2"] .stat-cell:nth-child(2), html[data-ui="2"] .cards > .card:nth-child(2) { --kc: var(--k2); }
html[data-ui="2"] .stat-cell:nth-child(3), html[data-ui="2"] .cards > .card:nth-child(3) { --kc: var(--k3); }
html[data-ui="2"] .stat-cell:nth-child(4), html[data-ui="2"] .cards > .card:nth-child(4) { --kc: var(--k4); }
html[data-ui="2"] .stat-cell .stat-num, html[data-ui="2"] .cards > .card .big { color: var(--kc) !important; text-shadow: none !important; }
html[data-ui="2"] .stat-cell .stat-cap, html[data-ui="2"] .cards > .card .cap { color: var(--kc) !important; }

/* controls */
html[data-ui="2"] .btn, html[data-ui="2"] .filter-btn, html[data-ui="2"] select, html[data-ui="2"] .form-input, html[data-ui="2"] .search-input,
html[data-ui="2"] input[type="text"], html[data-ui="2"] input[type="search"], html[data-ui="2"] input[type="number"], html[data-ui="2"] textarea {
  border-color: transparent !important; background-color: var(--ui-card-2) !important; }
html[data-ui="2"][data-theme^="contrast"] .btn, html[data-ui="2"][data-theme^="contrast"] select,
html[data-ui="2"][data-theme^="contrast"] input, html[data-ui="2"][data-theme^="contrast"] textarea { border: 2px solid var(--text-primary) !important; }
html[data-ui="2"] .btn:hover, html[data-ui="2"] .filter-btn:hover { box-shadow: inset 0 -2px 0 var(--ui-accent); }
html[data-ui="2"] .btn-primary { background: var(--ui-accent) !important; color: #061418 !important; }
html[data-ui="2"] input[type="checkbox"], html[data-ui="2"] input[type="range"] { accent-color: var(--ui-accent); }
html[data-ui="2"] :focus-visible { outline: 2px solid var(--ui-accent); outline-offset: 2px; }

/* ---------- top bar ---------- */
html[data-ui="2"] .ui2-bar { display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; padding: .6rem 1.1rem;
  background: var(--ui-card) !important; border: 0 !important; flex-wrap: wrap; }
html[data-ui="2"] .ui2-bar .topbar-left { display: flex; align-items: center; gap: 1.6rem; flex-wrap: wrap; }
html[data-ui="2"] .ui2-bar .brand { display: flex; align-items: center; gap: .45rem; text-decoration: none; }
html[data-ui="2"] .ui2-bar .brand-icon { width: 1.15rem; height: 1.15rem; color: var(--ui-blue) !important; }
html[data-ui="2"] .ui2-bar .brand-text { font-weight: 700; font-size: .95rem; letter-spacing: .05em; color: var(--ui-blue) !important; text-shadow: none !important; }
html[data-ui="2"] .ui2-bar .brand-text span { color: #ffffff !important; }
html[data-ui="2"][data-theme="contrast-light"] .ui2-bar .brand-text span { color: #000 !important; }
html[data-ui="2"] .ui2-bar .nav { display: flex; gap: .15rem; flex-wrap: wrap; }
html[data-ui="2"] .ui2-bar .nav-link { color: var(--text-secondary); text-decoration: none; padding: .45rem .7rem; font-size: .75rem;
  background: none !important; border: 0 !important; border-bottom: 2px solid transparent !important; }
html[data-ui="2"] .ui2-bar .nav-link:hover { color: var(--text-primary); background: var(--ui-card-2) !important; }
html[data-ui="2"] .ui2-bar .nav-link.active { color: var(--text-primary); border-bottom-color: var(--ui-accent) !important; }
html[data-ui="2"] .ui2-tools { display: flex; gap: .4rem; }
html[data-ui="2"] .ui2-btn { font: 600 .65rem var(--font-mono, ui-monospace, monospace); letter-spacing: .1em; padding: .35rem .6rem;
  background: var(--ui-card-2); color: var(--text-secondary); border: 0; cursor: pointer; }
html[data-ui="2"] .ui2-btn:hover { color: var(--text-primary); box-shadow: inset 0 -2px 0 var(--ui-accent); }
html[data-ui="2"] #ui2-accent { color: var(--ui-accent); }

/* ---------- hero: one big glitching title, optional text to the right ---------- */
html[data-ui="2"] .ui2-hero, html[data-ui="2"] .config-hero { position: relative; display: flex; flex-wrap: wrap; align-items: flex-end;
  gap: 1rem 2.5rem; padding: clamp(1.25rem, 3.5vw, 2.6rem) 1.25rem 1.1rem; border: 0 !important; overflow: hidden; }
html[data-ui="2"] .ui2-hero::after { content: ''; position: absolute; inset: 0; opacity: .035; pointer-events: none;
  background-image: repeating-linear-gradient(0deg, #fff 0 1px, transparent 1px 2px); }
html[data-ui="2"] .ui2-hero .hero-title { flex: none; }
/* Pages with a centred 1400px column (Crowd, Mesh, Radar, RF log): the title
   row lines up with the column's edges, so the title starts where the cards do. */
html[data-ui="2"] body:has(> .page, > .radar-page) > .ui2-hero {
  padding-left: max(1rem, calc((100% - 1400px) / 2 + 1rem)); padding-right: max(1rem, calc((100% - 1400px) / 2 + 1rem)); }
html[data-ui="2"] body:has(> .page, > .radar-page) > .ui2-hero .ui2-hero-tools { margin-left: auto; }
/* Config (a 700px column) and About (800px): the same, for their columns. */
html[data-ui="2"] .config-hero { padding-left: max(1.5rem, calc((100% - 700px) / 2 + 1.5rem)); padding-right: max(1.5rem, calc((100% - 700px) / 2 + 1.5rem)); }
html[data-ui="2"] body:has(main.main) > .ui2-hero { padding-left: max(1rem, calc((100% - 800px) / 2 + 1rem)); padding-right: max(1rem, calc((100% - 800px) / 2 + 1rem)); }
html[data-ui="2"] .ui2-hero-right { flex: 1 1 18rem; max-width: 46rem; color: var(--text-secondary); font-size: .8rem; line-height: 1.55; padding-bottom: .35rem; }
html[data-ui="2"] .ui2-hero-tools { flex: none; display: flex; gap: .5rem; align-items: flex-end; padding-bottom: .3rem; }
html[data-ui="2"] .config-kana { font-size: .8rem; letter-spacing: .5em; margin-bottom: .4rem; color: var(--ui-accent); opacity: .8; }
html[data-ui="2"] .mark { position: relative; display: inline-block; font-family: 'Orbitron', var(--font-mono, ui-monospace, monospace);
  font-weight: 900; font-size: clamp(2.2rem, 8vw, 4.5rem); line-height: .9; letter-spacing: .03em; color: var(--text-primary); margin: 0; cursor: default; }
html[data-ui="2"] .mark::before, html[data-ui="2"] .mark::after, html[data-ui="2"] .mark i { content: attr(data-t); position: absolute; inset: 0;
  pointer-events: none; mix-blend-mode: screen; font-style: normal; }
html[data-ui="2"] .mark::before { color: var(--ui-accent); transform: translate(calc(var(--gx, 0px) * -1.15), calc(var(--gy, 0px) * -1)); animation: ui2-mark-a 2.6s steps(1) infinite; }
html[data-ui="2"] .mark::after { color: #ff1a8c; transform: translate(calc(var(--gx, 0px) * 1.15), var(--gy, 0px)); animation: ui2-mark-b 3.1s steps(1) infinite; }
html[data-ui="2"] .mark i { color: #a78bfa; transform: translate(calc(var(--gx, 0px) * .5), calc(var(--gy, 0px) * -1.4)); animation: ui2-mark-c 4.3s steps(1) infinite; }
/* B/W and W/B keep the same colour glitch as the colour theme (the chosen accent, not the theme's black/white) */
html[data-ui="2"][data-theme^="contrast"] .mark::before { color: var(--ui-glitch); }
html[data-ui="2"][data-theme="contrast-light"] .mark::before, html[data-ui="2"][data-theme="contrast-light"] .mark::after,
html[data-ui="2"][data-theme="contrast-light"] .mark i { mix-blend-mode: multiply; }
@keyframes ui2-mark-a { 0%, 14% { clip-path: inset(0 0 100% 0); } 15%, 17% { clip-path: inset(8% 0 74% 0); } 18%, 52% { clip-path: inset(0 0 100% 0); } 53%, 55% { clip-path: inset(46% 0 32% 0); } 56%, 85% { clip-path: inset(0 0 100% 0); } 86%, 89% { clip-path: inset(70% 0 12% 0); } 90%, 100% { clip-path: inset(0 0 100% 0); } }
@keyframes ui2-mark-b { 0%, 22% { clip-path: inset(100% 0 0 0); } 23%, 26% { clip-path: inset(32% 0 52% 0); } 27%, 61% { clip-path: inset(100% 0 0 0); } 62%, 64% { clip-path: inset(76% 0 8% 0); } 65%, 93% { clip-path: inset(100% 0 0 0); } 94%, 97% { clip-path: inset(12% 0 68% 0); } 98%, 100% { clip-path: inset(100% 0 0 0); } }
@keyframes ui2-mark-c { 0%, 40% { clip-path: inset(100% 0 0 0); } 41%, 43% { clip-path: inset(58% 0 26% 0); } 44%, 78% { clip-path: inset(100% 0 0 0); } 79%, 81% { clip-path: inset(20% 0 62% 0); } 82%, 100% { clip-path: inset(100% 0 0 0); } }
@media (prefers-reduced-motion: reduce) { html[data-ui="2"] .mark::before, html[data-ui="2"] .mark::after, html[data-ui="2"] .mark i { display: none; } }
/* a box of controls on the right of the hero (Radar's counts and controls) */
html[data-ui="2"] .ui2-toolbox { position: relative; background: var(--ui-card); padding: .8rem 1rem; max-width: 34rem; z-index: 1; }
html[data-ui="2"] .ui2-toolbox::before, html[data-ui="2"] .ui2-toolbox::after { content: ""; position: absolute; width: 10px; height: 10px; pointer-events: none; }
html[data-ui="2"] .ui2-toolbox::before { top: 0; left: 0; border-top: 2px solid var(--ui-accent); border-left: 2px solid var(--ui-accent); }
html[data-ui="2"] .ui2-toolbox::after { bottom: 0; right: 0; border-bottom: 2px solid var(--ui-accent); border-right: 2px solid var(--ui-accent); }
html[data-ui="2"] .ui2-toolbox .radar-head { margin: 0; justify-content: flex-start; }
html[data-ui="2"] .ui2-toolbox .controls { margin: 0; }
html[data-ui="2"] .page > .head:has(> div:only-child) { display: none; }  /* nothing left once title and controls moved up */
html[data-ui="2"] .ui2-hero-tools:empty { display: none; }
html[data-ui="2"] .ui2-hero { align-items: flex-start; row-gap: .5rem; }
html[data-ui="2"] .ui2-kana { flex: 0 0 100%; margin: 0; }
html[data-ui="2"] .ui2-hero-right { align-self: flex-start; margin-top: .4rem; padding-bottom: 0; }  /* top-aligned with the title */
html[data-ui="2"] .ui2-hero-tools { padding-bottom: 0; align-self: flex-start; margin-top: .4rem; }  /* top edge level with the title letters */
html[data-ui="2"] body.radar-fullscreen .ui2-hero, html[data-ui="2"] body.radar-fullscreen .ui2-bar { display: none !important; }
/* pages whose own title + note moved into the hero */
html[data-ui="2"] .page > .head > div:first-child { display: none; }
html[data-ui="2"] .page > .head { justify-content: flex-end; margin-top: -.25rem; }
@media (max-width: 700px) { html[data-ui="2"] .ui2-hero { flex-direction: column; align-items: flex-start; } }

/* ---------- dashboard: day ring (2.0) ---------- */
html[data-ui="2"] .dayring { display: block; margin-bottom: .75rem; padding: 1rem 1.1rem; background: var(--ui-card) !important; }
html[data-ui="2"] .dayring .dr-head { display: flex; justify-content: space-between; align-items: center; gap: .75rem; }
html[data-ui="2"] .dr-btns { display: flex; gap: .4rem; }
html[data-ui="2"] .dr-btn { font: 600 .62rem var(--font-mono, monospace); letter-spacing: .12em; padding: .35rem .65rem; background: var(--ui-card-2);
  color: var(--text-secondary); border: 0; cursor: pointer; text-decoration: none; }
html[data-ui="2"] .dr-btn:hover { color: var(--text-primary); box-shadow: inset 0 -2px 0 var(--ui-accent); }
html[data-ui="2"] .stat-link { text-decoration: none; color: inherit; cursor: pointer; }
html[data-ui="2"] .stat-link:hover { background: var(--ui-track) !important; }
html[data-ui="2"] .dr-body { overflow: hidden; margin-top: .8rem; transition: height .35s cubic-bezier(.2,.7,.2,1), opacity .25s ease; }
html[data-ui="2"] .dayring.closed .dr-body { margin-top: 0; }
@media (prefers-reduced-motion: reduce) { html[data-ui="2"] .dr-body { transition: none; } }
html[data-ui="2"] .dr-grid { display: grid; grid-template-columns: minmax(260px, 360px) 1fr; gap: 1.6rem; align-items: start; }
html[data-ui="2"] .dr-ringbox { position: relative; }
html[data-ui="2"] .dr-ringbox svg { display: block; width: 100%; height: auto; overflow: visible; }
html[data-ui="2"] .dr-center { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; pointer-events: none; }
html[data-ui="2"] .dr-big { font: 600 1.3rem var(--font-mono, monospace); color: var(--text-primary); }
html[data-ui="2"] .dr-lbl { font-size: .62rem; color: var(--text-secondary); }
html[data-ui="2"] .dayring .stat-numbers { background: none !important; padding: 0 !important; margin-bottom: 1rem; gap: .5rem !important; }
html[data-ui="2"] .dayring .stat-cell { padding: .7rem .75rem .6rem; }
html[data-ui="2"] .dayring .stat-num { font-size: 1.55rem !important; }
html[data-ui="2"] .dr-time { font: 600 1.05rem var(--font-mono, monospace); margin: .2rem 0 .6rem; }
html[data-ui="2"] .dr-tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: .5rem; }
html[data-ui="2"] .dr-tile { display: grid; padding: .6rem .7rem; }
html[data-ui="2"] .dr-tile span { font-size: .6rem; text-transform: uppercase; letter-spacing: .1em; color: var(--kc); }
html[data-ui="2"] .dr-tile b { font: 600 1.3rem var(--font-mono, monospace); color: var(--text-primary); }
html[data-ui="2"] .dr-tile i { font-style: normal; font-size: .65rem; color: var(--text-muted); }
html[data-ui="2"] .dr-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem; margin-top: .9rem; }
html[data-ui="2"] .dr-line { display: grid; grid-template-columns: 10px minmax(0, 1fr) auto; gap: .5rem; align-items: center; min-height: 1.75rem;
  border-bottom: 1px solid var(--ui-line); font-size: .72rem; }
html[data-ui="2"] .dr-line > span:nth-child(2) { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html[data-ui="2"] .dr-line .sw { width: 10px; height: 10px; }
html[data-ui="2"] .dr-line .st { font-size: .65rem; color: var(--text-muted); }
html[data-ui="2"] .dr-line.away { color: var(--text-muted); }
html[data-ui="2"] .dr-legend { display: flex; flex-wrap: wrap; gap: .4rem 1rem; margin-top: .8rem; font-size: .58rem; text-transform: uppercase;
  letter-spacing: .1em; color: var(--text-muted); }
html[data-ui="2"] .dr-legend i { display: inline-block; width: 9px; height: 9px; margin-right: .35rem; vertical-align: -1px; }
html[data-ui="2"] .dr-legend i.dash { border-top: 2px dashed var(--text-secondary); height: 0; vertical-align: 2px; }
html[data-ui="2"] .dr-legend i.multi { background: linear-gradient(90deg, var(--k1) 0 20%, var(--k2) 20% 40%, var(--k5) 40% 60%, var(--k4) 60% 80%, var(--k6) 80%); }
html[data-ui="2"] .dr-pin { margin-left: auto; }
html[data-ui="2"] #dayring ~ .stat-pair { grid-template-columns: 1fr !important; }
html[data-ui="2"] #dayring ~ .stat-pair .priority-card { display: none !important; }
@media (min-width: 1100px) { html[data-ui="2"] #dayring ~ .stat-pair .filter-sliders { grid-template-columns: max-content 1fr 4.5rem max-content 1fr 4.5rem; column-gap: 1.25rem; } }
@media (max-width: 1100px) { html[data-ui="2"] .dr-grid { grid-template-columns: 1fr; } html[data-ui="2"] .dr-ringbox { max-width: 360px; margin: 0 auto; width: 100%; }
  html[data-ui="2"] .dr-tiles { grid-template-columns: 1fr 1fr; } }
/* dashboard sidebar: Categories only */
html[data-ui="2"] .sidebar { background: var(--ui-card); }
html[data-ui="2"] .panel-header { padding-left: 1.1rem !important; }

/* dashboard list: draggable column headers */
html[data-ui="2"] .device-table th[draggable="true"] { cursor: grab; }
html[data-ui="2"] .device-table th.ui2-dragging { opacity: .4; }
html[data-ui="2"] .device-table th.ui2-drop-l { box-shadow: inset 3px 0 0 var(--ui-accent); }
html[data-ui="2"] .device-table th.ui2-drop-r { box-shadow: inset -3px 0 0 var(--ui-accent); }
html[data-ui="2"] .ui2-colreset { margin-left: .5rem; }
html[data-ui="2"] .ui2-colreset[hidden] { display: none !important; }
html[data-ui="2"] .nav-link[hidden] { display: none !important; }

/* Device Details: signal charts right under the Live panel */
html[data-ui="2"] .signal-cols { margin: .9rem 0 .4rem; }

/* Device Details 2.0 */
html[data-ui="2"] .signal-cols .heatmap-section { margin-top: 0 !important; padding-top: 0 !important; }
html[data-ui="2"] .signal-cols { align-items: start; }
html[data-ui="2"] #live-signal-chart, html[data-ui="2"] #rssi-chart { height: auto !important; }
html[data-ui="2"] .ui2-chart-legend { display: flex; justify-content: flex-end; gap: .9rem; font-size: .55rem; text-transform: uppercase; letter-spacing: .1em; color: var(--text-muted); margin-bottom: .3rem; }
html[data-ui="2"] .ui2-chart-legend i { display: inline-block; width: 7px; height: 7px; margin-right: .35rem; vertical-align: 0; }
html[data-ui="2"] .ui2-chart-ticks { display: flex; justify-content: space-between; font-size: .55rem; text-transform: uppercase; letter-spacing: .1em; color: var(--text-muted); margin-top: .3rem; }
html[data-ui="2"] .dd-day { background: var(--ui-card); padding: .8rem 1rem .7rem; margin: .5rem 0 .4rem; }
html[data-ui="2"] .dd-day:empty { display: none; }
html[data-ui="2"] .dd-head { display: flex; justify-content: space-between; gap: .6rem; margin-bottom: .6rem; font-size: .6rem; text-transform: uppercase; letter-spacing: .14em; color: var(--text-muted); }
html[data-ui="2"] .dd-grid { display: grid; grid-template-columns: minmax(200px, 260px) 1fr; gap: 1.2rem; align-items: start; }
html[data-ui="2"] .dd-ring { position: relative; }
html[data-ui="2"] .dd-ring svg { display: block; width: 100%; height: auto; overflow: visible; }
html[data-ui="2"] .dd-center { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; pointer-events: none; }
html[data-ui="2"] .dd-big { font: 600 1.5rem var(--font-mono, monospace); color: var(--text-primary); }
html[data-ui="2"] .dd-lbl { font-size: .6rem; color: var(--text-secondary); }
html[data-ui="2"] .dd-time { font: 600 .95rem var(--font-mono, monospace); margin-bottom: .5rem; }
html[data-ui="2"] .dd-cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: .5rem; }
html[data-ui="2"] .dd-card { position: relative; background: var(--ui-card-2); padding: .55rem .65rem; }
html[data-ui="2"] .dd-card::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
html[data-ui="2"] .dd-card .cap { font-size: .55rem; text-transform: uppercase; letter-spacing: .12em; color: var(--kc); margin-bottom: .3rem; }
html[data-ui="2"] .dd-kv { display: flex; justify-content: space-between; gap: .5rem; font-size: .7rem; padding: .12rem 0; }
html[data-ui="2"] .dd-kv span:first-child { color: var(--text-secondary); }
html[data-ui="2"] .dd-kv span:last-child { font-family: var(--font-mono, monospace); white-space: nowrap; }
html[data-ui="2"] .dd-kv span:first-child { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html[data-ui="2"] .dd-range { position: relative; height: 26px; margin: .3rem 0 .1rem; }
html[data-ui="2"] .dd-range .tr { position: absolute; top: 6px; left: 0; right: 0; height: 4px; background: var(--ui-track); }
html[data-ui="2"] .dd-range .sp { position: absolute; top: 6px; height: 4px; background: color-mix(in srgb, var(--k1) 50%, transparent); }
html[data-ui="2"] .dd-range .md { position: absolute; top: 1px; width: 2px; height: 14px; background: var(--k1); }
html[data-ui="2"] .dd-range .ax { position: absolute; bottom: 0; left: 0; right: 0; display: flex; justify-content: space-between; font-size: .52rem; color: var(--text-muted); }
html[data-ui="2"] .dd-legend { display: flex; flex-wrap: wrap; gap: .3rem .9rem; margin-top: .6rem; font-size: .55rem; text-transform: uppercase; letter-spacing: .1em; color: var(--text-muted); }
html[data-ui="2"] .dd-legend i { display: inline-block; width: 8px; height: 8px; margin-right: .3rem; vertical-align: -1px; }
@media (max-width: 760px) { html[data-ui="2"] .dd-grid { grid-template-columns: 1fr; } html[data-ui="2"] .dd-ring { max-width: 260px; margin: 0 auto; width: 100%; }
  html[data-ui="2"] .dd-cards { grid-template-columns: 1fr; } }

html[data-ui="2"] .dd-grid { grid-template-columns: minmax(230px, 300px) 1fr; }
html[data-ui="2"] .dd-cards { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
html[data-ui="2"] .dd-tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: .45rem; margin-bottom: .8rem; }
html[data-ui="2"] .dd-tile { position: relative; display: grid; background: var(--ui-card-2); padding: .5rem .6rem; }
html[data-ui="2"] .dd-tile::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
html[data-ui="2"] .dd-tile span { font-size: .52rem; text-transform: uppercase; letter-spacing: .1em; color: var(--kc); white-space: nowrap; }
html[data-ui="2"] .dd-tile b { font: 600 1.05rem var(--font-mono, monospace); color: var(--kc); white-space: nowrap; }
html[data-ui="2"] .dd-tile i { font-style: normal; font-size: .58rem; color: var(--text-muted); }
html[data-ui="2"] .dd-wdrow { display: grid; grid-template-columns: 2.1rem 1fr 2.2rem; gap: .4rem; align-items: center; font-size: .62rem; padding: .06rem 0; }
html[data-ui="2"] .dd-wdrow > span:first-child { color: var(--text-secondary); }
html[data-ui="2"] .dd-wdrow > span:last-child { text-align: right; font-family: var(--font-mono, monospace); color: var(--text-muted); }
html[data-ui="2"] .dd-wdrow .tr { height: 6px; background: var(--ui-track); }
html[data-ui="2"] .dd-wdrow .tr i { display: block; height: 100%; }
html[data-ui="2"] .dd-legend i.multi { background: linear-gradient(90deg, var(--k1) 0 14%, var(--k2) 14% 28%, var(--k5) 28% 43%, var(--k3) 43% 57%, var(--k4) 57% 71%, var(--k6) 71% 86%, var(--ui-accent) 86%); }
/* Time nearby, Hourly, Daily and Timeline now live in the ring above */
html[data-ui="2"] #device-modal .detail-grid ~ .heatmap-cols:not(.signal-cols) { display: none; }
@media (max-width: 760px) { html[data-ui="2"] .dd-tiles { grid-template-columns: 1fr 1fr; } html[data-ui="2"] .dd-cards { grid-template-columns: 1fr; } }

/* Device Details header: no fill, tighter, Scan Unit / Watch level with the title */
html[data-ui="2"] #device-modal .modal-header { background: transparent !important; border-bottom: 0 !important; padding: .35rem .75rem .15rem !important; align-items: center; }
html[data-ui="2"] #device-modal .modal-header .btn { padding: .25rem .55rem !important; }
/* Live panel: no box or fill, accent corner brackets only */
html[data-ui="2"] .live-panel { border: 0 !important; background: transparent !important; position: relative; padding: .2rem 0 .3rem !important; margin-bottom: .5rem !important; }
/* the Device Details window already has corner brackets: none on the Live panel */
html[data-ui="2"] .live-panel::before, html[data-ui="2"] .live-panel::after { display: none !important; }
html[data-ui="2"] .live-panel .live-head { margin-bottom: .35rem !important; }
html[data-ui="2"] .live-panel .live-top { margin-bottom: .35rem !important; gap: .35rem !important; }
html[data-ui="2"] .live-panel .live-trace { height: 120px !important; }
html[data-ui="2"] .live-panel::before, html[data-ui="2"] .live-panel::after { content: ""; position: absolute; width: 12px; height: 12px; pointer-events: none; }
html[data-ui="2"] .live-panel::before { top: 0; left: 0; border-top: 2px solid var(--ui-accent); border-left: 2px solid var(--ui-accent); }
html[data-ui="2"] .live-panel::after { bottom: 0; right: 0; border-bottom: 2px solid var(--ui-accent); border-right: 2px solid var(--ui-accent); }
/* NOW / FLOOR / PEAK / SPREAD: smaller value, label after it on the same line */
html[data-ui="2"] .live-tile { border: 0 !important; background: var(--ui-card-2) !important; display: flex; flex-direction: row-reverse; justify-content: flex-end;
  align-items: baseline; gap: .45rem; padding: .35rem .55rem !important; text-align: left !important; }
html[data-ui="2"] .live-tile::after { content: ""; top: 0 !important; left: 0; right: 0 !important; width: auto !important; height: 2px !important; border: 0 !important; background: var(--kc, var(--text-muted)); }
html[data-ui="2"] .live-tile:nth-child(1) { --kc: var(--text-secondary); } html[data-ui="2"] .live-tile.floor { --kc: var(--k1); }
html[data-ui="2"] .live-tile.peak { --kc: var(--k3); } html[data-ui="2"] .live-tile.spread { --kc: var(--k4); }
html[data-ui="2"] .live-tile .v { font-size: 1.05rem !important; font-weight: 700 !important; line-height: 1.2 !important; }
html[data-ui="2"] .live-tile .k { font-size: .55rem !important; color: var(--text-muted) !important; }
html[data-ui="2"] .live-win { border: 0 !important; background: var(--ui-card-2) !important; }
/* Live panel: no gradient "SIGNAL 60 s / ADVERTS" bar (the head already says it),
   and no paths list or "BLUETOOTH / 1 PATH" in the head (operator, 2026-11-22) */
html[data-ui="2"] #device-modal .live-win-title, html[data-ui="2"] #device-modal #live-paths,
html[data-ui="2"] #device-modal #live-radio, html[data-ui="2"] #device-modal #live-npaths,
html[data-ui="2"] #device-modal #live-word, html[data-ui="2"] #device-modal #live-dbm { display: none !important; }
/* Paths: smaller text */
html[data-ui="2"] .live-paths { font-size: .66rem !important; gap: .2rem .7rem !important; }
html[data-ui="2"] .live-paths .h { font-size: .55rem !important; }
html[data-ui="2"] #live-signal-avg { display: none !important; }
/* the "-64 dBm" line under Live signal repeats the Live panel: hidden */
html[data-ui="2"] #live-signal-section > div:has(#live-signal-rssi) { display: none !important; }
html[data-ui="2"] .dd-head:has(.dd-pin:empty) { display: none; }

html[data-ui="2"] #live-signal-chart { display: none !important; }
html[data-ui="2"] .ui2-hist24 { background: var(--bg-tertiary); padding: .5rem; }
html[data-ui="2"] .ui2-chart-wait { color: var(--text-muted); font-size: .72rem; text-align: center; padding: 2.2rem 0; }
html[data-ui="2"] .ui2-firstlast { font-size: .66rem; color: var(--text-muted); margin-top: .3rem; }

/* high contrast extras */
html[data-ui="2"][data-theme^="contrast"] body { font-size: 1.06em; }
html[data-ui="2"][data-theme^="contrast"] .nav-link.active { text-decoration: underline; text-underline-offset: 5px; }
/* B/W and W/B: the logo keeps its blue; Class and Group in the device list are plain text, no boxes */
html[data-ui="2"][data-theme^="contrast"] .ui2-bar .brand-icon,
html[data-ui="2"][data-theme^="contrast"] .ui2-bar .brand-text { color: #4f8cff !important; }
html[data-ui="2"][data-theme^="contrast"] .device-table .cls { border-left-color: currentColor; }
html[data-ui="2"][data-theme^="contrast"] .device-table .grp { color: var(--text-primary); }
html[data-ui="2"][data-theme^="contrast"] .device-table .type-badge,
html[data-ui="2"][data-theme^="contrast"] .device-table td.group-name span {
  background: none !important; border: 0 !important; box-shadow: none !important; color: var(--text-primary) !important; padding: 0 !important; font-weight: 400 !important; }
/* B/W and W/B: hovered table row inverted (device list, RF log, ...): white bar with black text, or black with white */
html[data-ui="2"][data-theme="contrast-dark"] tbody tr:hover:not(:has(td.empty)),
html[data-ui="2"][data-theme="contrast-dark"] tbody tr:hover:not(:has(td.empty)) td { background: #fff !important; }
html[data-ui="2"][data-theme="contrast-dark"] tbody tr:hover:not(:has(td.empty)) td,
html[data-ui="2"][data-theme="contrast-dark"] tbody tr:hover:not(:has(td.empty)) td * { color: #000 !important; }
html[data-ui="2"][data-theme="contrast-light"] tbody tr:hover:not(:has(td.empty)),
html[data-ui="2"][data-theme="contrast-light"] tbody tr:hover:not(:has(td.empty)) td { background: #000 !important; }
html[data-ui="2"][data-theme="contrast-light"] tbody tr:hover:not(:has(td.empty)) td,
html[data-ui="2"][data-theme="contrast-light"] tbody tr:hover:not(:has(td.empty)) td * { color: #fff !important; }
/* ---------- drone warning pop-up (every page) ---------- */
html[data-ui="2"] .ui2-drone-overlay { position: fixed; inset: 0; z-index: 10000; display: grid; place-items: center; padding: 16px;
  background: color-mix(in srgb, #000 72%, transparent); }
html[data-ui="2"] .ui2-drone-overlay[hidden] { display: none; }
html[data-ui="2"] .ui2-drone { width: min(560px, 100%); max-height: calc(100vh - 32px); overflow: auto; background: var(--bg-primary);
  border: 3px solid var(--ui-drone); box-shadow: 0 0 0 1px #000; animation: ui2-drone-pulse 1.2s steps(2) infinite; }
html[data-ui="2"] .ui2-drone-head { display: flex; align-items: center; gap: .8rem; padding: .9rem 1.1rem; background: var(--ui-drone); color: #000; }
html[data-ui="2"] .ui2-drone-head b { font: 900 clamp(1.3rem, 5vw, 2rem) 'Orbitron', var(--font-mono, monospace); letter-spacing: .06em; }
html[data-ui="2"] .ui2-drone-head span { font: 600 .7rem var(--font-mono, monospace); text-transform: uppercase; letter-spacing: .12em; margin-left: auto; }
html[data-ui="2"] .ui2-drone-body { padding: .9rem 1.1rem .4rem; }
html[data-ui="2"] .ui2-drone-item { padding: .6rem 0; border-bottom: 1px solid var(--ui-line); }
html[data-ui="2"] .ui2-drone-item:last-child { border-bottom: 0; }
html[data-ui="2"] .ui2-drone-name { font: 700 1.05rem var(--font-mono, monospace); color: var(--text-primary); }
html[data-ui="2"] .ui2-drone-kv { display: grid; grid-template-columns: 7.5rem 1fr; gap: .15rem .6rem; margin-top: .4rem; font-size: .75rem; }
html[data-ui="2"] .ui2-drone-kv span:nth-child(odd) { color: var(--text-muted); text-transform: uppercase; font-size: .62rem; letter-spacing: .1em; padding-top: .1rem; }
html[data-ui="2"] .ui2-drone-kv span:nth-child(even) { font-family: var(--font-mono, monospace); color: var(--text-primary); overflow-wrap: anywhere; }
html[data-ui="2"] .ui2-drone-kv a { color: var(--ui-accent); }
html[data-ui="2"] .ui2-drone-foot { display: flex; flex-wrap: wrap; gap: .5rem; justify-content: flex-end; padding: .7rem 1.1rem 1rem; }
html[data-ui="2"] .ui2-drone-foot button { font: 700 .72rem var(--font-mono, monospace); letter-spacing: .1em; text-transform: uppercase; padding: .55rem .9rem;
  border: 2px solid var(--ui-drone); background: transparent; color: var(--text-primary); cursor: pointer; }
html[data-ui="2"] .ui2-drone-foot button.primary { background: var(--ui-drone); color: #000; }
html[data-ui="2"] .ui2-drone-demo { font-size: .65rem; color: var(--text-muted); padding: 0 1.1rem; }
html[data-ui="2"] { --ui-drone: #ff3b3b; }
html[data-ui="2"][data-theme="contrast-light"] { --ui-drone: #d00000; }
@keyframes ui2-drone-pulse { 0% { border-color: var(--ui-drone); } 50% { border-color: var(--text-primary); } }
@media (prefers-reduced-motion: reduce) { html[data-ui="2"] .ui2-drone { animation: none; } }

/* ---------- dashboard sidebar: names to watch for, LoRa mini chat ---------- */
html[data-ui="2"] .ui2-side-body { padding: .25rem .55rem .5rem; font-size: .72rem; }
html[data-ui="2"] .ui2-name-row { padding: .3rem 0; border-bottom: 1px solid var(--ui-line); }
html[data-ui="2"] .ui2-name-row:last-child { border-bottom: 0; }
html[data-ui="2"] .ui2-name-top { display: flex; align-items: center; gap: .4rem; }
html[data-ui="2"] .ui2-name-top b { font: 600 .74rem var(--font-mono, monospace); color: var(--text-primary); flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
html[data-ui="2"] .ui2-name-top i { font-style: normal; font-size: .62rem; color: var(--text-muted); }
html[data-ui="2"] .ui2-name-top i.on { color: #3fb950; }
html[data-ui="2"] .ui2-x { background: none; border: 0; color: var(--text-muted); cursor: pointer; font-size: .8rem; padding: 0 .15rem; }
html[data-ui="2"] .ui2-x:hover { color: var(--text-primary); }
html[data-ui="2"] .ui2-name-hit { display: block; width: 100%; text-align: left; background: none; border: 0; padding: .1rem 0 0 .6rem; cursor: pointer;
  font: .66rem var(--font-mono, monospace); color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
html[data-ui="2"] .ui2-name-hit:hover { color: var(--ui-accent); }
html[data-ui="2"] .ui2-side-empty { color: var(--text-muted); font-size: .68rem; padding: .3rem 0; line-height: 1.45; }
html[data-ui="2"] .ui2-side-empty a { color: var(--ui-accent); }
html[data-ui="2"] .ui2-chat { max-height: 22rem; overflow-y: auto; display: flex; flex-direction: column; gap: .35rem; }
html[data-ui="2"] .ui2-msg { background: var(--ui-card-2); padding: .35rem .45rem; border-left: 2px solid var(--kc, var(--k1)); }
html[data-ui="2"] .ui2-msg-h { display: flex; gap: .4rem; font-size: .6rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: .06em; }
html[data-ui="2"] .ui2-msg-h b { color: var(--kc, var(--k1)); font-weight: 600; text-transform: none; letter-spacing: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
html[data-ui="2"] .ui2-msg-h span:last-child { margin-left: auto; white-space: nowrap; }
html[data-ui="2"] .ui2-msg-t { font-size: .72rem; color: var(--text-primary); overflow-wrap: anywhere; margin-top: .1rem; }
html[data-ui="2"] .ui2-side-foot { display: flex; justify-content: space-between; align-items: center; padding: .3rem .55rem .5rem; font-size: .65rem; }
html[data-ui="2"] .ui2-side-foot a { color: var(--ui-accent); text-decoration: none; }

"""

UI2_JS = r"""

// ---------- Ears in the menu: only once an ear is set up ----------
(function () {
  var link = document.querySelector('[data-nav-ears]');
  if (!link) return;
  var KEY = 'bluewatch_has_ears';
  try { if (localStorage.getItem(KEY) === '1') link.hidden = false; } catch (e) {}
  if (/[?&]demo=1/.test(location.search)) { link.hidden = false; return; }
  fetch('/api/ears').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
    if (!d) return;
    var any = (d.ears || []).length > 0;
    link.hidden = !any;
    try { localStorage.setItem(KEY, any ? '1' : '0'); } catch (e) {}
  }).catch(function () {});
})();

// ---------- Device Details 2.0: calm signal charts and the device's day ring ----------
(function () {
  if (!document.getElementById('dayring')) return;
  function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
  function hh(n) { return String(n).padStart(2, '0'); }

  // Smooth line, dotted median, soft bands; legend NOW / MEDIAN and time labels.
  function calmChart(container, values, left, right, fixed) {
    var W = 600, H = 120, pts = values.filter(function (v) { return v != null; });
    if (pts.length < 2) return;
    var lo = fixed ? fixed[0] : Math.floor((Math.min.apply(null, pts) - 4) / 5) * 5;
    var hi = fixed ? fixed[1] : Math.ceil((Math.max.apply(null, pts) + 4) / 5) * 5;
    if (hi - lo < 10) { hi += 5; lo -= 5; }
    var y = function (v) { return H - 6 - ((Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * (H - 12); };
    var n = values.length, xy = [];
    values.forEach(function (v, i) { if (v != null) xy.push([i * W / (n - 1), y(v)]); });
    var d = 'M' + xy[0][0].toFixed(1) + ' ' + xy[0][1].toFixed(1);
    for (var i = 1; i < xy.length; i++) { var mx = (xy[i - 1][0] + xy[i][0]) / 2;
      d += ' C' + mx.toFixed(1) + ' ' + xy[i - 1][1].toFixed(1) + ' ' + mx.toFixed(1) + ' ' + xy[i][1].toFixed(1) + ' ' + xy[i][0].toFixed(1) + ' ' + xy[i][1].toFixed(1); }
    var sorted = pts.slice().sort(function (a, b) { return a - b; }), med = sorted[Math.floor(sorted.length / 2)];
    var bands = '', track = css('--ui-track');
    for (var b = 0; b < 6; b++) bands += '<rect x="' + (b * 100 + 3) + '" y="0" width="94" height="' + H + '" fill="' + track + '" opacity=".55"/>';
    var last = xy[xy.length - 1], line = css('--k1') || '#7c8cf8';
    container.innerHTML =
      '<div class="ui2-chart-legend"><span><i style="background:' + line + '"></i>now</span><span><i style="background:' + css('--text-muted') + '"></i>median ' + med + ' dBm</span></div>' +
      '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none" style="display:block;width:100%;height:110px">' + bands +
      '<line x1="0" x2="' + W + '" y1="' + y(med) + '" y2="' + y(med) + '" stroke="' + css('--text-secondary') + '" stroke-dasharray="2 5" stroke-width="1.2" vector-effect="non-scaling-stroke"/>' +
      '<path d="' + d + '" fill="none" stroke="' + line + '" stroke-width="1.6" vector-effect="non-scaling-stroke"/>' +
      '<circle cx="' + last[0] + '" cy="' + last[1] + '" r="3" fill="' + line + '"/></svg>' +
      '<div class="ui2-chart-ticks"><span>' + left + '</span><span>' + right + '</span></div>';
  }
  function bucket(list, key, n) {
    if (list.length <= n) return list.map(function (s) { return s[key]; });
    var out = [], step = list.length / n;
    for (var i = 0; i < n; i++) { var a = Math.floor(i * step), b = Math.max(a + 1, Math.floor((i + 1) * step)), sum = 0, c = 0;
      for (var j = a; j < b; j++) { if (list[j][key] != null) { sum += list[j][key]; c++; } }
      out.push(c ? Math.round(sum / c) : null); }
    return out;
  }
  // The page calls these by name; replace them with the calm versions.
  window.renderLiveSignalChart = function (container, sightings) {
    if (!sightings || sightings.length < 2) return;
    calmChart(container, bucket(sightings, 'rssi', 90), '15 min ago', 'now', [-100, -30]);
  };
  window.renderRssiChart = function (container, rows) {
    if (!rows || rows.length < 2) return;
    var f = function (t) { return new Date(t).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }); };
    calmChart(container, bucket(rows, 'rssi', 140), f(rows[0].timestamp), f(rows[rows.length - 1].timestamp));
  };

  // The device's day ring (sketch E), with the old Hourly and Daily charts
  // folded in: one ring of the hours it is around and seven thin inner rings
  // for Monday..Sunday. Day by day (in the hour panel) replaces the Timeline.
  var WD = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  var WD_COL = ['var(--k1)', 'var(--k2)', 'var(--k5)', 'var(--k3)', 'var(--k4)', 'var(--k6)', 'var(--ui-accent)'];
  function ring(box, data) {
    var C = 160, R0 = 108, R1 = 146, pinned = null, NOW = data.hour, N = data.days;
    // weekday of each day in the window (0 = Monday)
    var first = new Date(data.first_day + 'T12:00:00'), wd = [], perWd = [0, 0, 0, 0, 0, 0, 0];
    for (var i = 0; i < N; i++) { var dd = new Date(first.getTime() + i * 864e5), w = (dd.getDay() + 6) % 7; wd.push(w); perWd[w]++; }
    data.hours.forEach(function (o) { o.wd = [0, 0, 0, 0, 0, 0, 0]; o.present.forEach(function (p, i) { if (p) o.wd[wd[i]]++; }); });
    function pt(a, r) { return [C + r * Math.cos(a), C + r * Math.sin(a)]; }
    function ang(h) { return (h / 24) * 2 * Math.PI - Math.PI / 2; }
    function seg(h, r0, r1, extra) { var a0 = ang(h) + .022, a1 = ang(h + 1) - .022, p0 = pt(a0, r0), p1 = pt(a1, r0), p2 = pt(a1, r1), p3 = pt(a0, r1);
      return '<path ' + extra + ' d="M' + p0 + ' A' + r0 + ' ' + r0 + ' 0 0 1 ' + p1 + ' L' + p2 + ' A' + r1 + ' ' + r1 + ' 0 0 0 ' + p3 + ' Z"/>'; }
    var hrs = function (m) { return m >= 60 ? Math.round(m / 60) + ' h' : Math.round(m) + ' min'; };
    var tiles = [];  // Time nearby / Sessions / Average / Longest were cut (operator, 2026-11-22)
    box.innerHTML =
      '<div class="dd-head"><span></span><span class="dd-pin"></span></div>' +
      '<div class="dd-grid"><div><div class="dd-ring"><svg viewBox="0 0 320 320" role="img" aria-label="When this device is around, by hour and weekday"></svg>' +
      '<div class="dd-center"><div><div class="dd-big"></div><div class="dd-lbl"></div></div></div></div>' +
      '</div>' +
      '<div>' + (tiles.length ? '<div class="dd-tiles">' + tiles.map(function (t, i) {
        return '<div class="dd-tile" style="--kc:var(--k' + (i + 1) + ')"><span>' + t[0] + '</span><b>' + t[1] + '</b><i>' + t[2] + '</i></div>'; }).join('') + '</div>' : '') +
      '<div class="dd-time"></div><div class="dd-cards">' +
      '<div class="dd-card" style="--kc:var(--k1)"><div class="cap">Signal</div><div class="dd-kv"><span>Median</span><span class="s-med"></span></div>' +
      '<div class="dd-range"><div class="tr"></div><div class="sp"></div><div class="md"></div><div class="ax"><span>-100</span><span>-40</span></div></div>' +
      '<div class="dd-kv"><span>Distance</span><span class="s-dist"></span></div></div>' +
      '<div class="dd-card" style="--kc:var(--k2)"><div class="cap">Activity</div><div class="dd-kv"><span>Present</span><span class="a-days"></span></div>' +
      '<div class="dd-kv"><span>Per day</span><span class="a-sig"></span></div><div class="dd-kv"><span>Today</span><span class="a-today"></span></div></div>' +
      '<div class="dd-card" style="--kc:var(--k3)"><div class="cap">By weekday</div><div class="dd-wd"></div></div>' +
      '<div class="dd-card" style="--kc:var(--k4)"><div class="cap">Routine &middot; ' + N + ' days</div>' +
      '<div class="dd-kv"><span>Usually arrives</span><span class="r-in"></span></div><div class="dd-kv"><span>Usually leaves</span><span class="r-out"></span></div>' +
      '<div class="dd-kv"><span>Hours a day</span><span class="r-hrs"></span></div><div class="dd-kv"><span>Most days</span><span class="r-wd"></span></div></div>' +
      '</div></div></div>' +
      '<div class="dd-legend"><span><i class="multi"></i>inner rings: Mon &rarr; Sun</span>' +
      '<span><i style="background:var(--k3); width:3px"></i>now</span><span><i style="background:#3fb950"></i>here today</span><span>hover an hour &middot; click to lock</span></div>';
    var svg = box.querySelector('.dd-ring svg'), q = function (s) { return box.querySelector(s); };
    // Routine: per day the first and last hour heard, medians over the days it came.
    (function () {
      var firsts = [], lasts = [], counts = [], med = function (a) { a = a.slice().sort(function (x, y) { return x - y; }); return a[Math.floor(a.length / 2)]; };
      for (var di = 0; di < N; di++) { var f = null, l = null, c = 0;
        data.hours.forEach(function (o) { if (o.present[di]) { if (f == null) f = o.h; l = o.h; c++; } });
        if (c) { firsts.push(f); lasts.push(l); counts.push(c); } }
      if (!counts.length) return;
      var mf = med(firsts), ml = med(lasts), allDay = mf === 0 && ml === 23 && med(counts) >= 20;
      q('.r-in').textContent = allDay ? 'all day' : hh(mf) + ':00';
      q('.r-out').textContent = allDay ? '–' : hh((ml + 1) % 24) + ':00';
      q('.r-hrs').textContent = Math.round(counts.reduce(function (a, b) { return a + b; }, 0) / counts.length) + ' h';
      var best = 0; for (var w = 1; w < 7; w++) { var tw = 0, tb = 0;
        data.hours.forEach(function (o) { tw += perWd[w] ? o.wd[w] / perWd[w] : 0; tb += perWd[best] ? o.wd[best] / perWd[best] : 0; });
        if (tw > tb) best = w; }
      q('.r-wd').textContent = WD[best];
    })();
    function draw(active) {
      var acc = css('--ui-accent'), track = css('--ui-track'), faint = css('--text-muted'), k3 = css('--k3'), out = '';
      data.hours.forEach(function (o) {
        var p = o.days / N, rr = R0 + (R1 - R0) * Math.max(.1, p), on = active == null || active === o.h;
        out += seg(o.h, R0, R1, 'fill="' + track + '" opacity=".6"');
        if (o.days) out += seg(o.h, R0, rr, 'fill="' + acc + '" opacity="' + (on ? .3 + p * .7 : .18) + '"');
        WD.forEach(function (_, w) { var r0 = 96 - w * 8, f = perWd[w] ? o.wd[w] / perWd[w] : 0;
          out += seg(o.h, r0, r0 + 5, 'fill="' + track + '" opacity=".45"');
          if (f > 0) out += seg(o.h, r0, r0 + 5, 'fill="' + WD_COL[w] + '" opacity="' + ((on ? .25 : .12) + f * (on ? .75 : .25)) + '"'); });
        if (o.present[N - 1] && o.h <= NOW) { var a0 = ang(o.h) + .022, a1 = ang(o.h + 1) - .022, p0 = pt(a0, R0 - 5), p1 = pt(a1, R0 - 5);
          out += '<path d="M' + p0 + ' A' + (R0 - 5) + ' ' + (R0 - 5) + ' 0 0 1 ' + p1 + '" stroke="#3fb950" stroke-width="2" fill="none"/>'; }
        if (active === o.h) out += seg(o.h, 40, R1 + 4, 'fill="none" stroke="' + acc + '" stroke-width="1.5"');
      });
      for (var h = 0; h < 24; h += 3) { var t = pt(ang(h), R1 + 12); out += '<text x="' + t[0] + '" y="' + (t[1] + 4) + '" text-anchor="middle" font-size="10" fill="' + faint + '" font-family="ui-monospace,monospace">' + hh(h) + '</text>'; }
      var na = ang(NOW + data.minute / 60), n0 = pt(na, 40), n1 = pt(na, R1 + 3);
      out += '<line x1="' + n0[0] + '" y1="' + n0[1] + '" x2="' + n1[0] + '" y2="' + n1[1] + '" stroke="' + k3 + '" stroke-width="2.5"/>';
      data.hours.forEach(function (o) { out += seg(o.h, 38, R1 + 16, 'fill="transparent" class="dd-hit" data-h="' + o.h + '" tabindex="0" role="button" aria-label="' + hh(o.h) + ':00" style="cursor:pointer;outline:none"'); });
      svg.innerHTML = out;
      svg.querySelectorAll('.dd-hit').forEach(function (el) { var hr = +el.getAttribute('data-h');
        // Redrawing puts a new target under a resting pointer; without this
        // check that re-fires mouseenter and the ring redraws non-stop.
        el.addEventListener('mouseenter', function () { if (pinned == null && shown !== hr) show(hr); });
        el.addEventListener('focus', function () { show(hr); });
        el.addEventListener('click', function (e) { e.stopPropagation(); pinned = pinned === hr ? null : hr; show(pinned); }); });
    }
    var shown;
    function show(h) {
      shown = h;
      var o = data.hours[h == null ? NOW : h], set = function (s, v) { q(s).textContent = v; };
      set('.dd-big', h == null ? hh(NOW) + ':' + hh(data.minute) : Math.round(o.days / N * 100) + '%');
      set('.dd-lbl', h == null ? 'now' : hh(o.h) + '–' + hh((o.h + 1) % 24) + ' · ' + o.days + '/' + N + ' days');
      set('.dd-time', hh(o.h) + ':00–' + hh((o.h + 1) % 24) + ':00' + (h == null ? '  (now)' : ''));
      set('.dd-pin', pinned != null ? 'locked · click again to release' : '');
      set('.s-med', o.median == null ? '–' : o.median + ' dBm');
      var pos = function (v) { return Math.max(0, Math.min(100, (v + 100) / 60 * 100)) + '%'; };
      if (o.lo != null && o.hi != null) { q('.sp').style.left = pos(o.lo); q('.sp').style.width = Math.max(1, (o.hi - o.lo) / 60 * 100) + '%'; q('.sp').hidden = false; } else q('.sp').hidden = true;
      if (o.median != null) { q('.md').style.left = pos(o.median); q('.md').hidden = false; } else q('.md').hidden = true;
      set('.s-dist', o.median == null ? '–' : (o.median > -65 ? 'near' : o.median > -78 ? 'house' : 'far'));
      q('.s-dist').title = o.median == null ? '' : (o.median > -65 ? 'same room' : o.median > -78 ? 'in the house' : 'outside or far away');
      set('.a-days', o.days + '/' + N + ' d');
      set('.a-sig', o.days ? o.per_day : '–');
      set('.a-today', o.present[N - 1] ? 'here' : (o.h > NOW ? 'not yet' : 'away'));
      var wdBox = q('.dd-wd'); wdBox.textContent = '';
      WD.forEach(function (name, w) { var f = perWd[w] ? o.wd[w] / perWd[w] : 0, row = document.createElement('div'); row.className = 'dd-wdrow';
        row.innerHTML = '<span>' + name + '</span><span class="tr"><i style="width:' + Math.round(f * 100) + '%;background:' + WD_COL[w] + '"></i></span><span>' + o.wd[w] + '/' + perWd[w] + '</span>';
        wdBox.appendChild(row); });
      draw(h);
    }
    svg.addEventListener('mouseleave', function () { if (pinned == null) show(null); });
    box.addEventListener('click', function () { if (pinned != null) { pinned = null; show(null); } });
    show(null);
  }
  function load(box) {
    var mac = box.getAttribute('data-mac'); if (!mac || box.getAttribute('data-done')) return;
    box.setAttribute('data-done', '1');
    var enc = encodeURIComponent(mac);
    fetch('/api/device/' + enc + '/day').then(function (r) { return r.json(); }).then(function (d) {
      if (d && d.hours && d.hours.some(function (o) { return o.days; })) ring(box, d); }).catch(function () {});
  }
  // Under the Live panel: "Signal history · 24 h" (left, with first / last
  // seen) and "Signal history · 7 days" (right). The 15-minute "Live signal"
  // chart and the presence bar are dropped: the Live panel already covers now.
  window.renderLiveSignalChart = function () {};
  function tidyLive() {
    var sec = document.getElementById('live-signal-section'), footer = document.getElementById('live-signal-footer'),
        box = document.querySelector('.dd-day[data-mac]');
    if (!sec || !footer || !box || sec.getAttribute('data-ui2')) return;
    sec.setAttribute('data-ui2', '1');
    var t = sec.querySelector('.heatmap-title'); if (t) t.textContent = 'Signal history · 24 h';
    var t7 = document.querySelector('#rssi-section .heatmap-title'); if (t7) t7.textContent = 'Signal history · 7 days';
    var holder = document.createElement('div'); holder.hidden = true;   // presence and avg stay in the DOM for the page JS
    var track = document.getElementById('live-signal-presence-track'); if (track) holder.appendChild(track.parentElement);
    sec.appendChild(holder);
    var chart = document.createElement('div'); chart.className = 'ui2-hist24';
    chart.innerHTML = '<div class="ui2-chart-wait">Loading…</div>';
    sec.insertBefore(chart, document.getElementById('live-signal-chart'));
    var foot = document.createElement('div'); foot.className = 'ui2-firstlast'; foot.appendChild(footer); sec.insertBefore(foot, chart.nextSibling);
    fetch('/api/device/' + encodeURIComponent(box.getAttribute('data-mac')) + '/rssi?days=1').then(function (r) { return r.json(); }).then(function (d) {
      var rows = d.rssi_history || [];
      if (rows.length < 2) { chart.innerHTML = '<div class="ui2-chart-wait">Not enough data in the last 24 h</div>'; return; }
      // 15-minute slots across the last 24 h, so the line sits at the right
      // time and gaps show when the device was away.
      var end = Date.now(), startT = end - 864e5, slots = [], sums = [];
      for (var i = 0; i < 96; i++) { slots.push(0); sums.push(0); }
      rows.forEach(function (r) { var k = Math.floor((new Date(r.timestamp).getTime() - startT) / 9e5);
        if (k >= 0 && k < 96 && r.rssi != null) { slots[k]++; sums[k] += r.rssi; } });
      calmChart(chart, slots.map(function (n, i) { return n ? Math.round(sums[i] / n) : null; }), '24 h ago', 'now');
    }).catch(function () { chart.innerHTML = '<div class="ui2-chart-wait">Error</div>'; });
  }
  new MutationObserver(function () { document.querySelectorAll('.dd-day[data-mac]:not([data-done])').forEach(load); tidyLive(); })
    .observe(document.body, { childList: true, subtree: true });
  // #device=<address> opens that device's details, so a device can be linked to.
  var m = /^#device=(.+)$/.exec(location.hash);
  if (m && typeof window.showDevice === 'function') setTimeout(function () { window.showDevice(decodeURIComponent(m[1])); }, 600);
})();

// ---------- dashboard list: drag column headers to reorder (saved per browser) ----------
(function () {
  if (!document.getElementById('dayring')) return;
  var table = document.querySelector('#devices-container .device-table'), tbody = document.getElementById('device-list');
  if (!table || !tbody) return;
  // CELLS: the order the rows are rendered in. DEFAULT: the order shown.
  var CELLS = ['class', 'group', 'identifier', 'mac', 'vendor', 'rssi', 'sightings', 'last_seen'];
  var DEFAULT = ['class', 'mac', 'identifier', 'group', 'vendor', 'rssi', 'sightings', 'last_seen'];
  var NAME = ['identifier', 'mac', 'vendor'];  // one wide cell in the compact view
  var KEY = 'bluewatch_columns', order = DEFAULT.slice();
  try { var saved = JSON.parse(localStorage.getItem(KEY) || 'null');
    // The Confidence column is gone (now a dot in Class): drop it from a saved order.
    if (Array.isArray(saved)) saved = saved.filter(function (k) { return k !== 'confidence'; });
    // An order saved before the new default was just the old default: drop it.
    if (Array.isArray(saved) && saved.join() === CELLS.join()) saved = null;
    if (Array.isArray(saved) && saved.length === DEFAULT.length && DEFAULT.every(function (k) { return saved.indexOf(k) >= 0; })) order = saved; } catch (e) {}
  var headRow = table.querySelector('thead tr');
  function compactOrder() { var out = [], named = false;
    order.forEach(function (k) { if (NAME.indexOf(k) >= 0) { if (!named) { out.push('name'); named = true; } } else out.push(k); }); return out; }
  function isCompact() { return !!tbody.querySelector('td[colspan="3"]'); }
  function apply() {
    var compact = isCompact(), eff = compact ? compactOrder() : order;
    var ths = {}; headRow.querySelectorAll('th[data-sort]').forEach(function (th) { ths[th.getAttribute('data-sort')] = th; });
    eff.forEach(function (k) { if (k === 'name') NAME.forEach(function (n) { if (ths[n]) headRow.appendChild(ths[n]); }); else if (ths[k]) headRow.appendChild(ths[k]); });
    Array.prototype.forEach.call(tbody.rows, function (tr) {
      var c = tr.cells, map = {};
      if (c.length === CELLS.length + 1) CELLS.forEach(function (k, i) { map[k] = c[i + 1]; });
      else if (c.length === 7) ['class', 'group', 'name', 'rssi', 'sightings', 'last_seen'].forEach(function (k, i) { map[k] = c[i + 1]; });
      else return;
      var cells = eff.map(function (k) { return map[k]; });
      cells.forEach(function (td) { if (td) tr.appendChild(td); });
    });
    resetBtn.hidden = order.join() === DEFAULT.join();
  }
  // Reset button next to the filters' "All devices" count.
  var resetBtn = document.createElement('button');
  resetBtn.type = 'button'; resetBtn.className = 'filter-btn ui2-colreset'; resetBtn.textContent = 'Reset columns'; resetBtn.hidden = true;
  resetBtn.title = 'Back to the default column order';
  var fh = document.querySelector('.filters-head'); if (fh) fh.appendChild(resetBtn);
  resetBtn.addEventListener('click', function () { order = DEFAULT.slice(); try { localStorage.removeItem(KEY); } catch (e) {} apply(); });
  var dragging = null;
  function clearMarks() { headRow.querySelectorAll('.ui2-drop-l, .ui2-drop-r').forEach(function (t) { t.classList.remove('ui2-drop-l', 'ui2-drop-r'); }); }
  headRow.querySelectorAll('th[data-sort]').forEach(function (th) {
    th.draggable = true;
    th.title = (th.title ? th.title + ' · ' : '') + 'Drag to move this column';
    th.addEventListener('dragstart', function (e) { dragging = th.getAttribute('data-sort'); th.classList.add('ui2-dragging');
      try { e.dataTransfer.setData('text/plain', dragging); e.dataTransfer.effectAllowed = 'move'; } catch (err) {} });
    th.addEventListener('dragend', function () { th.classList.remove('ui2-dragging'); dragging = null; clearMarks(); });
    th.addEventListener('dragover', function (e) { if (!dragging) return; e.preventDefault(); clearMarks();
      var r = th.getBoundingClientRect(); th.classList.add(e.clientX < r.left + r.width / 2 ? 'ui2-drop-l' : 'ui2-drop-r'); });
    th.addEventListener('dragleave', function () { th.classList.remove('ui2-drop-l', 'ui2-drop-r'); });
    th.addEventListener('drop', function (e) {
      e.preventDefault(); var target = th.getAttribute('data-sort'); clearMarks();
      if (!dragging || dragging === target) return;
      var r = th.getBoundingClientRect(), after = e.clientX >= r.left + r.width / 2;
      order.splice(order.indexOf(dragging), 1);
      order.splice(order.indexOf(target) + (after ? 1 : 0), 0, dragging);
      try { localStorage.setItem(KEY, JSON.stringify(order)); } catch (err) {}
      apply();
    });
  });
  new MutationObserver(apply).observe(tbody, { childList: true });
  apply();
})();

// ---------- dashboard: day ring (only where #dayring exists) ----------
(function () {
  var box = document.getElementById('dayring');
  if (!box) return;
  function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
  function hh(n) { return String(n).padStart(2, '0'); }
  var svg = document.getElementById('dr-ring'), data = null, pinned = null, C = 180;
  var MOST_COLORS = ['var(--k1)', 'var(--k2)', 'var(--k5)', 'var(--k4)', 'var(--k6)'];
  function pt(a, r) { return [C + r * Math.cos(a), C + r * Math.sin(a)]; }
  function ang(h) { return (h / 24) * 2 * Math.PI - Math.PI / 2; }
  function seg(h, r0, r1, extra) {
    var a0 = ang(h) + .02, a1 = ang(h + 1) - .02, p0 = pt(a0, r0), p1 = pt(a1, r0), p2 = pt(a1, r1), p3 = pt(a0, r1);
    return '<path ' + extra + ' d="M' + p0 + ' A' + r0 + ' ' + r0 + ' 0 0 1 ' + p1 + ' L' + p2 + ' A' + r1 + ' ' + r1 + ' 0 0 0 ' + p3 + ' Z"/>';
  }
  function draw(active) {
    if (!data) return;
    var acc = css('--ui-accent'), track = css('--ui-track') || '#16222e', k3 = css('--k3'), k4 = css('--k4'), faint = css('--text-muted'), t2 = css('--text-secondary');
    var O0 = 104, O1 = 140, N0 = 90, N1 = 99, hours = data.hours;
    var max = 1; hours.forEach(function (o) { max = Math.max(max, o.today || 0, o.usual || 0); });
    var maxNew = 1; hours.forEach(function (o) { maxNew = Math.max(maxNew, o.new || 0); });
    var out = '';
    hours.forEach(function (o) {
      var dim = active != null && active !== o.h;
      out += seg(o.h, O0, O1, 'fill="' + track + '" opacity=".55"');
      if (o.today != null) out += seg(o.h, O0, O0 + (O1 - O0) * o.today / max, 'fill="' + acc + '" opacity="' + (dim ? .3 : .9) + '"');
      if (o.usual != null) { var ru = O0 + (O1 - O0) * o.usual / max, a0 = ang(o.h) + .02, a1 = ang(o.h + 1) - .02;
        out += '<path d="M' + pt(a0, ru) + ' A' + ru + ' ' + ru + ' 0 0 1 ' + pt(a1, ru) + '" stroke="' + t2 + '" stroke-width="1.5" stroke-dasharray="2 2" fill="none"/>'; }
      out += seg(o.h, N0, N1, 'fill="' + track + '" opacity=".55"');
      if (o.new) out += seg(o.h, N0, N0 + (N1 - N0) * Math.min(1, o.new / maxNew), 'fill="' + k3 + '" opacity="' + (dim ? .3 : .9) + '"');
      (data.most_seen || []).forEach(function (m, i) { var r0 = 78 - i * 9;
        out += seg(o.h, r0, r0 + 6, 'fill="' + track + '" opacity=".45"');
        if (m.hours[o.h]) out += seg(o.h, r0, r0 + 6, 'fill="' + MOST_COLORS[i] + '" opacity="' + (dim ? .3 : .95) + '"'); });
      if (active === o.h) out += seg(o.h, 40, O1 + 3, 'fill="none" stroke="' + acc + '" stroke-width="1.5"');
    });
    var stack = {};
    (data.alerts || []).forEach(function (a) { if (a.hour == null) return; var k = stack[a.hour] = (stack[a.hour] || 0) + 1;
      if (k > 3) return; var p = pt(ang(a.hour + .5), O1 + 9 + (k - 1) * 12);
      out += '<rect x="' + (p[0] - 5) + '" y="' + (p[1] - 5) + '" width="10" height="10" fill="' + k4 + '"/>'; });
    for (var h = 0; h < 24; h += 3) { var p = pt(ang(h), O1 + 30);
      out += '<text x="' + p[0] + '" y="' + (p[1] + 4) + '" text-anchor="middle" font-size="10" fill="' + faint + '" font-family="ui-monospace,monospace">' + hh(h) + '</text>'; }
    var na = ang(data.hour + data.minute / 60), q0 = pt(na, 40), q1 = pt(na, O1 + 4);
    out += '<line x1="' + q0[0] + '" y1="' + q0[1] + '" x2="' + q1[0] + '" y2="' + q1[1] + '" stroke="' + k3 + '" stroke-width="2.5"/>';
    hours.forEach(function (o) { out += seg(o.h, 40, O1 + 24, 'fill="transparent" class="dr-hit" data-h="' + o.h + '" tabindex="0" role="button" aria-label="' + hh(o.h) + ':00" style="cursor:pointer;outline:none"'); });
    svg.innerHTML = out;
    svg.querySelectorAll('.dr-hit').forEach(function (el) { var h = +el.getAttribute('data-h');
      el.addEventListener('mouseenter', function () { if (pinned == null) show(h); });
      el.addEventListener('focus', function () { show(h); });
      el.addEventListener('click', function (e) { e.stopPropagation(); pinned = pinned === h ? null : h; show(pinned); }); });
  }
  function line(box, color, name, state, away) {
    var d = document.createElement('div'); d.className = 'dr-line' + (away ? ' away' : '');
    var s = document.createElement('span'); s.className = 'sw'; s.style.background = color; d.appendChild(s);
    var n = document.createElement('span'); n.textContent = name; d.appendChild(n);
    var t = document.createElement('span'); t.className = 'st'; t.textContent = state; d.appendChild(t); box.appendChild(d);
  }
  function show(h) {
    if (!data) return;
    var o = data.hours[h == null ? data.hour : h], fut = o.today == null, set = function (id, v) { document.getElementById(id).textContent = v; };
    set('dr-big', h == null ? hh(data.hour) + ':' + hh(data.minute) : (fut ? '–' : o.today));
    set('dr-lbl', h == null ? 'now' : hh(o.h) + ':00 · ' + (fut ? 'not yet' : 'devices'));
    set('dr-time', hh(o.h) + ':00–' + hh((o.h + 1) % 24) + ':00' + (h == null ? '  (now)' : ''));
    set('dr-pin', pinned != null ? 'locked · click again to release' : 'hover an hour · click to lock');
    set('dr-dev', fut ? '–' : o.today);
    var diff = (fut || !o.usual) ? null : Math.round((o.today - o.usual) / o.usual * 100);
    set('dr-dev-d', o.usual == null ? 'no history yet' : 'usual ' + o.usual + (diff == null ? '' : ' · ' + (diff >= 0 ? '+' : '') + diff + '%'));
    set('dr-ppl', o.people == null ? '–' : o.people);
    set('dr-new', fut ? '–' : o.new);
    var al = (data.alerts || []).filter(function (a) { return a.hour === o.h; });
    set('dr-al', fut ? '–' : al.length);
    set('dr-al-d', al.length ? al.map(function (a) { return a.icon; }).join(' · ') : 'none');
    var m = document.getElementById('dr-most'); m.textContent = '';
    for (var i = 0; i < 5; i++) { var x = (data.most_seen || [])[i];
      if (x) { var here = !fut && x.hours[o.h]; line(m, MOST_COLORS[i], x.name, fut ? '–' : (here ? 'here' : 'away'), !here); }
      else line(m, 'transparent', i === 0 ? 'nothing yet' : '', '', true); }
    var p = document.getElementById('dr-pri'); p.textContent = '';
    for (var j = 0; j < 5; j++) { var a = al[j];
      if (a) line(p, 'var(--k4)', a.icon + '  ' + a.name, a.dismissed_at ? 'dismissed' : 'open', !!a.dismissed_at);
      else line(p, 'transparent', j === 0 ? 'no alerts this hour' : '', '', true); }
    draw(h);
  }
  function load() {
    fetch('/api/dayring').then(function (r) { return r.json(); }).then(function (d) { data = d; show(pinned); }).catch(function () {});
  }
  svg.addEventListener('mouseleave', function () { if (pinned == null) show(null); });
  document.addEventListener('click', function () { if (pinned != null) { pinned = null; show(null); } });
  window.addEventListener('resize', function () { show(pinned); });
  load(); setInterval(function () { if (!document.hidden) load(); }, 60000);

  // Hide / show, remembered in this browser; open by default.
  var body = document.getElementById('dr-body'), btn = document.getElementById('dr-toggle'), KEY = 'bluewatch_dayring_open', open = true;
  try { open = localStorage.getItem(KEY) !== '0'; } catch (e) {}
  function apply(o, animate) {
    btn.innerHTML = o ? 'HIDE &#10005;' : 'SHOW &#65291;'; btn.setAttribute('aria-expanded', String(o)); box.classList.toggle('closed', !o);
    if (!animate || window.matchMedia('(prefers-reduced-motion: reduce)').matches) { body.hidden = !o; body.style.height = ''; body.style.opacity = ''; return; }
    if (o) { body.hidden = false; var h = body.scrollHeight; body.style.height = '0px'; body.style.opacity = '0'; void body.offsetHeight;
      body.style.height = h + 'px'; body.style.opacity = '1';
      body.addEventListener('transitionend', function done(e) { if (e.propertyName === 'height') { body.style.height = ''; body.removeEventListener('transitionend', done); } }); }
    else { body.style.height = body.scrollHeight + 'px'; void body.offsetHeight; body.style.height = '0px'; body.style.opacity = '0';
      body.addEventListener('transitionend', function done(e) { if (e.propertyName === 'height') { body.hidden = true; body.style.height = ''; body.removeEventListener('transitionend', done); } }); }
  }
  apply(open, false);
  btn.addEventListener('click', function (e) { e.stopPropagation(); open = !open; try { localStorage.setItem(KEY, open ? '1' : '0'); } catch (err) {} apply(open, true); });
})();
(function () {
  var d = document.documentElement;
  var THEMES = ['cyberpunk', 'contrast-dark', 'contrast-light'];
  var THEME_LABEL = { 'cyberpunk': 'CYBER', 'contrast-dark': 'B/W', 'contrast-light': 'W/B' };
  var ACCENTS = ['ice', 'aurora', 'violet', 'plasma'];
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function redraw() { try { window.dispatchEvent(new Event('resize')); } catch (e) {} }
  function setTheme(t) {
    if (THEMES.indexOf(t) < 0) t = 'cyberpunk';
    d.setAttribute('data-theme', t); store('bluewatch_theme', t);
    var b = document.getElementById('ui2-theme'); if (b) b.textContent = THEME_LABEL[t];
    redraw();
  }
  function setAccent(a) {
    if (ACCENTS.indexOf(a) < 0) a = 'ice';
    d.setAttribute('data-accent', a); store('bluewatch_accent', a);
    var b = document.getElementById('ui2-accent'); if (b) b.textContent = a.toUpperCase();
    redraw();
  }
  function cycleTheme() { var t = d.getAttribute('data-theme'); setTheme(THEMES[(THEMES.indexOf(t) + 1) % THEMES.length]); }
  setTheme(d.getAttribute('data-theme'));
  setAccent(read('bluewatch_accent') || 'ice');
  var tb = document.getElementById('ui2-theme'); if (tb) tb.addEventListener('click', cycleTheme);
  var ab = document.getElementById('ui2-accent');
  if (ab) ab.addEventListener('click', function () { var a = d.getAttribute('data-accent'); setAccent(ACCENTS[(ACCENTS.indexOf(a) + 1) % ACCENTS.length]); });
  // Pages that still call their own toggleTheme()/applyTheme() get the 2.0 themes.
  window.toggleTheme = cycleTheme;
  window.applyTheme = setTheme;
  window.BlueWatchUI = { setTheme: setTheme, setAccent: setAccent };

  // Glitch titles lean toward the cursor (Config's original effect, now on every page).
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !window.matchMedia('(hover: hover)').matches) return;
  var marks = Array.prototype.slice.call(document.querySelectorAll('.mark'));
  if (!marks.length) return;
  var raf = null;
  window.addEventListener('pointermove', function (e) {
    if (raf) return;
    raf = requestAnimationFrame(function () {
      raf = null;
      marks.forEach(function (m) {
        var r = m.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
        var dist = Math.hypot(dx, dy), s = Math.max(0, 1 - dist / 760), k = 16 * s * s;
        m.style.setProperty('--gx', (dx / (dist || 1) * k).toFixed(2) + 'px');
        m.style.setProperty('--gy', (dy / (dist || 1) * k * .5).toFixed(2) + 'px');
      });
    });
  }, { passive: true });
})();
// ---------- drone warning pop-up: on every page, the moment a drone is heard ----------
(function () {
  var ACK_KEY = 'bluewatch_drone_ack', acked = {};
  try { acked = JSON.parse(localStorage.getItem(ACK_KEY) || '{}') || {}; } catch (e) {}
  var demo = /[?&]drone-demo=1/.test(location.search);
  var overlay = document.createElement('div');
  overlay.className = 'ui2-drone-overlay'; overlay.hidden = true;
  overlay.setAttribute('role', 'alertdialog'); overlay.setAttribute('aria-modal', 'true'); overlay.setAttribute('aria-labelledby', 'ui2-drone-title');
  document.body.appendChild(overlay);
  var shown = [];
  function esc(v) { return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function ago(t) { var s = Math.max(0, (Date.now() - new Date(t).getTime()) / 1000);
    return s < 60 ? Math.round(s) + ' s ago' : s < 3600 ? Math.round(s / 60) + ' min ago' : new Date(t).toLocaleString(); }
  function beep() {
    try { var C = window.AudioContext || window.webkitAudioContext, ctx = new C();
      [0, .25, .5].forEach(function (d) { var o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'square'; o.frequency.value = 880;
        g.gain.value = .08; o.connect(g); g.connect(ctx.destination); o.start(ctx.currentTime + d); o.stop(ctx.currentTime + d + .15); });
    } catch (e) {}
  }
  // Reaching someone who is in another tab or app: a system notification
  // (click brings this tab forward), a flashing tab title and favicon. A page
  // cannot raise its own tab, so this is as far as a browser allows. System
  // notifications need HTTPS (or localhost) and the viewer's permission.
  var baseTitle = document.title, flashTimer = null, iconLink = null, baseIcon = null;
  function flash(on) {
    if (!iconLink) { iconLink = document.querySelector('link[rel~="icon"]'); baseIcon = iconLink ? iconLink.href : null; }
    clearInterval(flashTimer); flashTimer = null;
    if (!on) { document.title = baseTitle; if (iconLink && baseIcon) iconLink.href = baseIcon; return; }
    var red = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><rect width="16" height="16" fill="#ff3b3b"/><text x="8" y="13" font-size="13" text-anchor="middle" fill="#000">!</text></svg>');
    var odd = false;
    flashTimer = setInterval(function () { odd = !odd; document.title = odd ? '⚠ DRONE NEARBY' : baseTitle;
      if (iconLink) iconLink.href = odd ? red : (baseIcon || red); }, 800);
  }
  function notifySystem(drones) {
    if (!('Notification' in window) || Notification.permission !== 'granted') return;
    try {
      var d = drones[0], n = new Notification('⚠ Drone nearby', {
        body: drones.length > 1 ? drones.length + ' drones nearby' : (d.name + (d.rssi != null ? ' · ' + d.rssi + ' dBm' : '')),
        tag: 'bluewatch-drone', requireInteraction: true, renotify: true });
      n.onclick = function () { window.focus(); n.close(); };
    } catch (e) {}
    try { if (navigator.vibrate) navigator.vibrate([300, 150, 300]); } catch (e) {}
  }
  window.ui2AskNotify = function (btn) {
    if (!('Notification' in window) || !window.isSecureContext) {
      if (btn) btn.textContent = 'Needs HTTPS (Config > Security)'; return; }
    Notification.requestPermission().then(function (p) { if (btn) btn.textContent = p === 'granted' ? 'Desktop alerts on' : 'Desktop alerts blocked'; });
  };
  document.addEventListener('visibilitychange', function () { if (!document.hidden) flash(false); });
  function pos(lat, lon) { return typeof lat === 'number' && typeof lon === 'number'
    ? '<a href="https://www.openstreetmap.org/?mlat=' + lat + '&mlon=' + lon + '#map=17/' + lat + '/' + lon + '" target="_blank" rel="noopener">' + lat.toFixed(5) + ', ' + lon.toFixed(5) + '</a>' : null; }
  function render(drones) {
    var radio = { ble: 'Bluetooth', wifi: 'Wi-Fi', both: 'Bluetooth' };
    overlay.innerHTML = '<div class="ui2-drone"><div class="ui2-drone-head"><b id="ui2-drone-title">&#9888; DRONE</b><span>' +
      drones.length + (drones.length === 1 ? ' drone' : ' drones') + ' nearby</span></div>' +
      (demo ? '<div class="ui2-drone-demo" style="padding-top:.6rem">Example (?drone-demo=1): no real drone.</div>' : '') +
      '<div class="ui2-drone-body">' + drones.map(function (d) {
        var st = d.state || {}, rows = [];
        rows.push(['Heard', (d.present ? 'now' : ago(d.last_seen)) + (d.rssi != null ? ' · ' + d.rssi + ' dBm' : '') + (d.radio ? ' · ' + (radio[d.radio] || d.radio) : '')]);
        rows.push(['First seen', ago(d.first_seen)]);
        var p = pos(st.latitude, st.longitude); if (p) rows.push(['Drone at', p]);
        if (st.altitude_m != null) rows.push(['Altitude', esc(st.altitude_m) + ' m' + (st.height_m != null ? ' (' + esc(st.height_m) + ' m above ground)' : '')]);
        var op = pos(st.operator_latitude, st.operator_longitude); if (op) rows.push(['Pilot at', op]);
        if (st.uas_id) rows.push(['Drone ID', esc(st.uas_id)]);
        if (st.operator_id) rows.push(['Operator', esc(st.operator_id)]);
        if (st.evidence) rows.push(['Why', esc(st.evidence)]);
        return '<div class="ui2-drone-item"><div class="ui2-drone-name">' + esc(d.name) + '</div><div class="ui2-drone-kv">' +
          rows.map(function (r) { return '<span>' + r[0] + '</span><span>' + (r[0] === 'Heard' || r[0] === 'First seen' ? esc(r[1]) : r[1]) + '</span>'; }).join('') +
          '<span>Address</span><span>' + esc(d.mac) + '</span></div></div>';
      }).join('') + '</div><div class="ui2-drone-foot">' +
      (drones.length === 1 && !demo ? '<button type="button" data-act="open">Open device</button>' : '') +
      (('Notification' in window) && Notification.permission === 'default' ? '<button type="button" data-act="notify">Desktop alerts</button>' : '') +
      '<button type="button" data-act="dismiss">Clear alert</button><button type="button" class="primary" data-act="ack">OK, seen</button></div></div>';
    overlay.hidden = false;
    var b = overlay.querySelector('[data-act="ack"]'); if (b) b.focus();
  }
  function close(how) {
    overlay.hidden = true;
    shown.forEach(function (d) { acked[d.alert_id] = Date.now(); });
    try { var keep = {}; Object.keys(acked).slice(-200).forEach(function (k) { keep[k] = acked[k]; }); localStorage.setItem(ACK_KEY, JSON.stringify(keep)); } catch (e) {}
    if (how === 'dismiss' && !demo) shown.forEach(function (d) { if (String(d.alert_id).indexOf('site:') === 0) return;
      fetch('/api/priority/alerts/' + d.alert_id + '/dismiss', { method: 'POST' }).catch(function () {}); });
    if (how === 'open' && shown[0] && typeof window.showDevice === 'function') window.showDevice(shown[0].mac);
    else if (how === 'open' && shown[0]) location.href = '/#device=' + encodeURIComponent(shown[0].mac);
  }
  overlay.addEventListener('click', function (e) { var a = e.target.closest('[data-act]'); if (!a) return;
    if (a.getAttribute('data-act') === 'notify') { window.ui2AskNotify(a); return; }
    flash(false); close(a.getAttribute('data-act')); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !overlay.hidden) close('ack'); });
  function check() {
    if (demo) {
      shown = [{ alert_id: 'demo', mac: 'demo-drone', name: 'DJI Mini 4 Pro (1581F6Z9C23A00XY)', radio: 'wifi', rssi: -71, present: true,
        first_seen: new Date(Date.now() - 40e3).toISOString(), last_seen: new Date().toISOString(),
        state: { latitude: 69.64920, longitude: 18.95530, altitude_m: 112, height_m: 58, operator_latitude: 69.64788, operator_longitude: 18.96011,
                 uas_id: '1581F6Z9C23A00XY', operator_id: 'NOR87astrdge12k8', evidence: 'Remote ID (Wi-Fi NAN)' } }];
      if (overlay.hidden && !acked.demo) { render(shown); beep(); if (document.hidden) { flash(true); notifySystem(shown); } }
      return;
    }
    fetch('/api/drone-alerts').then(function (r) { return r.json(); }).then(function (d) {
      var all = (d && d.drones) || [], fresh = all.filter(function (x) { return !acked[x.alert_id]; });
      if (!fresh.length) return;
      var isNew = fresh.some(function (x) { return !shown.some(function (y) { return y.alert_id === x.alert_id; }); });
      shown = all.filter(function (x) { return x.present || !acked[x.alert_id]; });
      if (isNew || overlay.hidden) { render(shown); if (isNew) { beep(); if (document.hidden) { flash(true); notifySystem(fresh); } } }
    }).catch(function () {});
  }
  check();
  setInterval(check, demo ? 60000 : 4000);
})();

// ---------- dashboard sidebar: names to watch for, LoRa mini chat ----------
(function () {
  var cats = document.getElementById('categories-panel');
  if (!cats || !document.getElementById('dayring')) return;
  function esc(v) { return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function ago(t) { var s = Math.max(0, (Date.now() - new Date(t).getTime()) / 1000);
    return s < 90 ? 'now' : s < 3600 ? Math.round(s / 60) + ' min' : s < 86400 ? Math.round(s / 3600) + ' h' : Math.round(s / 86400) + ' d'; }

  // Names to watch for
  var names = document.createElement('div');
  names.className = 'panel'; names.id = 'ui2-names-panel';
  names.innerHTML = '<div class="panel-header">Names to watch for</div><div class="ui2-side-body" id="ui2-names"></div>' +
    '<div class="new-cat"><button type="button" class="new-cat-link" id="ui2-name-add" title="Or drag a device here from the list">+ New name</button>' +
    '<input type="text" class="search-input" id="ui2-name-input" placeholder="Name, veh* or My?Car, Enter to save" hidden maxlength="60"></div>';
  cats.insertAdjacentElement('afterend', names);
  var list = names.querySelector('#ui2-names'), input = names.querySelector('#ui2-name-input'), addBtn = names.querySelector('#ui2-name-add'), text = '';
  function drawNames(d) {
    text = d.text || '';
    if (!d.names || !d.names.length) {
      list.innerHTML = '<div class="ui2-side-empty">No names yet. Add a Bluetooth or Wi-Fi name, or drag a device here from the list, to get an alert when it shows up.</div>'; return; }
    list.innerHTML = d.names.map(function (n) {
      var last = n.hits[0], here = last && (Date.now() - new Date(last.last_seen).getTime()) < 120e3;
      return '<div class="ui2-name-row"><div class="ui2-name-top"><b title="' + esc(n.line) + '">' + esc(n.line) + '</b><i class="' + (here ? 'on' : '') + '">' +
        (last ? (here ? 'here now' : ago(last.last_seen)) : 'not seen') + '</i><button type="button" class="ui2-x" data-del="' + esc(n.line) + '" title="Remove">&times;</button></div>' +
        n.hits.slice(0, 3).map(function (h) { return '<button type="button" class="ui2-name-hit" data-mac="' + esc(h.mac) + '">' +
          (h.radio === 'wifi' ? 'Wi-Fi · ' : 'BT · ') + esc(h.name) + '</button>'; }).join('') + '</div>';
    }).join('');
  }
  function loadNames() { fetch('/api/watch-names').then(function (r) { return r.json(); }).then(drawNames).catch(function () {}); }
  function saveNames(t) { fetch('/api/watch-names', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ names: t }) })
    .then(function (r) { return r.json(); }).then(drawNames).catch(function () {}); }
  addBtn.addEventListener('click', function () { addBtn.hidden = true; input.hidden = false; input.focus(); });
  input.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && input.value.trim()) { saveNames((text ? text + '\n' : '') + input.value.trim()); input.value = ''; }
    if (e.key === 'Escape' || e.key === 'Enter') { input.hidden = true; addBtn.hidden = false; } });
  input.addEventListener('blur', function () { input.hidden = true; addBtn.hidden = false; });
  list.addEventListener('click', function (e) {
    var del = e.target.closest('[data-del]');
    if (del) { var line = del.getAttribute('data-del'); saveNames(text.split('\n').filter(function (l) { return l.trim() !== line; }).join('\n')); return; }
    var hit = e.target.closest('[data-mac]');
    if (hit && typeof window.showDevice === 'function') window.showDevice(hit.getAttribute('data-mac'));
  });
  // Drag a device from the list onto this panel to watch for its name.
  names.addEventListener('dragover', function (e) {
    if (typeof draggedDeviceMac === 'undefined' || !draggedDeviceMac) return;
    e.preventDefault(); names.classList.add('category-drop-target'); });
  names.addEventListener('dragleave', function () { names.classList.remove('category-drop-target'); });
  names.addEventListener('drop', function (e) {
    names.classList.remove('category-drop-target');
    if (typeof draggedDeviceMac === 'undefined' || !draggedDeviceMac) return;
    e.preventDefault();
    var mac = draggedDeviceMac;
    fetch('/api/device/' + encodeURIComponent(mac)).then(function (r) { return r.json(); }).then(function (d) {
      var dev = (d && d.device) || {}, nm = (dev.friendly_name || '').trim();
      if (!nm) { list.insertAdjacentHTML('afterbegin', '<div class="ui2-side-empty">That device sends no name, so there is nothing to watch for.</div>'); return; }
      if (text.split('\n').some(function (l) { return l.trim().toLowerCase() === nm.toLowerCase(); })) return;
      saveNames((text ? text + '\n' : '') + nm);
    }).catch(function () {});
  });
  loadNames(); setInterval(loadNames, 30000);

  // LoRa mini chat: public Meshtastic / MeshCore messages and LoRaWAN operators
  var lora = document.createElement('div');
  lora.className = 'panel'; lora.id = 'ui2-lora-panel';
  lora.innerHTML = '<div class="panel-header">LoRa</div><div class="ui2-side-body"><div class="ui2-chat" id="ui2-chat" aria-live="polite"></div></div>' +
    '<div class="ui2-side-foot"><span id="ui2-lora-status"></span><a href="/mesh">Mesh page &rarr;</a></div>';
  names.insertAdjacentElement('afterend', lora);
  var chat = lora.querySelector('#ui2-chat'), status = lora.querySelector('#ui2-lora-status');
  var NET = { meshtastic: ['Meshtastic', 'var(--k2)'], meshcore: ['MeshCore', 'var(--k6)'], lorawan: ['LoRaWAN', 'var(--k3)'], aprs: ['LoRa APRS', 'var(--k4)'] };
  function loadLora() {
    fetch('/api/lora-feed').then(function (r) { return r.json(); }).then(function (d) {
      var items = [];
      (d.messages || []).forEach(function (m) { items.push({ t: m.received_at, net: m.network, who: m.sender_name || m.sender_id || '?', where: m.channel || '', text: m.text }); });
      (d.lorawan || []).forEach(function (o) { var st = o.rf_state || {};
        items.push({ t: o.last_seen, net: 'lorawan', who: st.operator || o.vendor || o.friendly_name, where: st.netid || '',
          text: (st.devices_last_hour || 1) + (st.devices_last_hour === 1 ? ' device' : ' devices') + ' in the last hour', mac: o.mac }); });
      items.sort(function (a, b) { return new Date(b.t) - new Date(a.t); });
      items = items.slice(0, 30);
      var st = d.status || {}, on = Object.keys(st).filter(function (k) { return st[k] && st[k] !== 'off'; });
      status.textContent = on.length ? on.length + (on.length === 1 ? ' source' : ' sources') : 'no source';
      if (!items.length) {
        chat.innerHTML = '<div class="ui2-side-empty">Nothing heard yet. Connect a Meshtastic or MeshCore node, or a bluewatch-lora listener, on the <a href="/mesh">Mesh page</a>. ' +
          'Public channel messages and LoRaWAN networks show up here.</div>'; return; }
      chat.innerHTML = items.map(function (m) { var n = NET[m.net] || [m.net, 'var(--k1)'];
        return '<div class="ui2-msg" style="--kc:' + n[1] + '"' + (m.mac ? ' data-mac="' + esc(m.mac) + '"' : '') + '><div class="ui2-msg-h"><b>' + esc(m.who) + '</b><span>' + esc(n[0]) +
          (m.where ? ' · ' + esc(m.where) : '') + '</span><span>' + ago(m.t) + '</span></div><div class="ui2-msg-t">' + esc(m.text) + '</div></div>'; }).join('');
    }).catch(function () {});
  }
  chat.addEventListener('click', function (e) { var m = e.target.closest('[data-mac]'); if (m && typeof window.showDevice === 'function') window.showDevice(m.getAttribute('data-mac')); });

  // Sites (sites.py): other BlueWatch sites, shown only when some are set up.
  var sitesPanel = document.createElement('div');
  sitesPanel.className = 'panel'; sitesPanel.id = 'ui2-sites-panel'; sitesPanel.hidden = true;
  sitesPanel.innerHTML = '<div class="panel-header">Sites</div><div class="ui2-side-body" id="ui2-sites"></div>';
  cats.insertAdjacentElement('afterend', sitesPanel);
  function loadSites() {
    fetch('/api/sites').then(function (r) { return r.json(); }).then(function (d) {
      var list = d.sites || []; sitesPanel.hidden = !list.length; if (!list.length) return;
      sitesPanel.querySelector('#ui2-sites').innerHTML = list.map(function (x) { var sm = x.summary || {}, on = x.state === 'online', al = (sm.alerts || []).length, dr = (sm.drones || []).length;
        return '<div class="ui2-name-row"><div class="ui2-name-top"><b>' + esc(x.name) + '</b><i class="' + (on ? 'on' : '') + '">' + (on ? 'online' : esc(x.state || '…')) + '</i></div>' +
          '<div class="ui2-side-empty" style="padding:.1rem 0">' + (on ? (Number(sm.active_today) || 0) + ' today · ' + al + (al === 1 ? ' alert' : ' alerts') + (dr ? ' · ⚠ ' + dr + ' drone' : '') +
          ' · <a href="' + esc(x.url) + '/" target="_blank" rel="noopener">open</a>' : esc(x.error || '')) + '</div></div>'; }).join('');
    }).catch(function () {});
  }
  loadSites(); setInterval(loadSites, 60000);
  loadLora(); setInterval(loadLora, 15000);
})();

"""
