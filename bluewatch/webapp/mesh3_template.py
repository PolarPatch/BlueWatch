"""The /mesh3 page: a trial page for live mesh traffic. Every packet the
radio hears is drawn as a streak from the sender through the repeaters to
here, coloured by type; a message heard through several repeaters shows all
its ways at once; click one to pin it with the name of each stop. Packets
per minute, filters by type, network and repeater. Ideas from MESHtop
(HamRadioDude, MIT). Data from /api/mesh3 (meshlive.py) and the nodes from
/api/mesh2; the map is the same own code as Mesh 2."""

MESH3_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
<script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BlueWatch - Mesh 3</title>
<style>
    :root {
        --bg-primary: #060410; --bg-panel: #0a0d12; --bg-tertiary: #0d1117; --bg-hover: #131a24;
        --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e;
        --border-color: #16222e; --accent-cyan: #22d3ee;
        --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
        --g-advert: #ffb547; --g-channel: #39d0ff; --g-dm: #5eead4; --g-trace: #b78cff; --g-path: #3ddc97; --g-control: #8b98a8;
        --pin: #ffb547;
    }
    html[data-theme="light"] { --g-advert: #b86e00; --g-channel: #0077b6; --g-dm: #0f8a7a; --g-trace: #7340c8; --g-path: #18834f; --g-control: #5b6878; --pin: #c25400; }
    /* no colours in the contrast themes: groups differ by line pattern instead */
    html[data-theme^="contrast"] { --g-advert: var(--text-primary); --g-channel: var(--text-primary); --g-dm: var(--text-primary); --g-trace: var(--text-primary); --g-path: var(--text-primary); --g-control: var(--text-primary); --pin: var(--text-primary); }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    [hidden] { display: none !important; }
    body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); font-size: 13px; line-height: 1.5; min-height: 100vh; }
    .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.6rem 1rem; background: var(--bg-panel); border-bottom: 1px solid var(--border-color); }
    .page { padding: 1rem; max-width: 1400px; margin: 0 auto; }
    .head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 0.75rem 1.5rem; margin-bottom: 1rem; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }

    .m3-card { margin-bottom: 0.4rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.6rem 0.8rem; min-width: 0; }
    .m3-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.6rem; margin-bottom: 0.45rem; }
    .cap2 { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .hint { font-size: 0.62rem; color: var(--text-muted); }
    .sp { flex: 1; }
    .chip { font: 0.58rem var(--font-mono); text-transform: uppercase; letter-spacing: 0.06em; background: transparent; color: var(--text-secondary);
        border: 1px solid var(--border-color); padding: 0.15rem 0.45rem; cursor: pointer; }
    .chip:hover { color: var(--text-primary); }
    .chip.on { color: var(--ui-accent, var(--accent-cyan)); border-color: var(--ui-accent, var(--accent-cyan)); }
    .chip.g { color: var(--text-muted); }
    .chip.g.on { color: var(--gc); border-color: var(--gc); }
    .chip.g i { display: inline-block; width: 7px; height: 7px; background: var(--gc); margin-right: 0.3rem; vertical-align: 0; opacity: 0.35; }
    .chip.g.on i { opacity: 1; }
    html[data-theme^="contrast"] .chip.g i { background: transparent; border: 1px solid var(--gc); }
    html[data-theme^="contrast"] .chip.g.on i { background: var(--gc); }
    select.chip { padding: 0.1rem 0.3rem; max-width: 12rem; }
    .chip:focus-visible, .m3-map:focus-visible, button:focus-visible { outline: 2px solid var(--ui-accent, var(--accent-cyan)); outline-offset: 1px; }

    .m3-tiles { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.4rem; }
    @media (max-width: 900px) { .m3-tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .m3-tile { background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.5rem 0.7rem; min-width: 0; }
    .m3-tile .v { font-size: 1.3rem; font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.2; }
    .m3-tile .s { font-size: 0.6rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .m3-tile svg { display: block; width: 100%; height: 30px; margin-top: 0.15rem; }

    .m3-grid { display: grid; grid-template-columns: minmax(0, 1fr) 21rem; gap: 0.6rem; }
    @media (max-width: 900px) { .m3-grid { grid-template-columns: 1fr; } }
    .m3-stage { position: relative; height: 36rem; max-height: 74vh; background: var(--ui-card-2, var(--bg-tertiary)); overflow: hidden; }
    .m3-map { position: absolute; inset: 0; overflow: hidden; touch-action: none; cursor: grab; }
    .m3-map.drag { cursor: grabbing; }
    .m3-tl { position: absolute; inset: 0; }
    .m3-tl img { position: absolute; width: 256px; height: 256px; user-select: none; -webkit-user-drag: none; pointer-events: none; }
    html[data-theme="cyberpunk"] .m3-tl { filter: invert(1) hue-rotate(180deg) brightness(0.62) contrast(0.95) saturate(0.3); }
    html[data-theme="contrast-dark"] .m3-tl { filter: grayscale(1) invert(1) contrast(1.25) brightness(0.7); }
    html[data-theme="contrast-light"] .m3-tl { filter: grayscale(1) contrast(1.1); }
    .m3-tl.off { display: none; }
    .m3-canvas { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
    .m3-zoom { position: absolute; top: 0.5rem; left: 0.5rem; display: flex; flex-direction: column; gap: 2px; z-index: 2; }
    .m3-zoom button { width: 1.7rem; height: 1.7rem; font: 700 0.9rem var(--font-mono); background: var(--ui-card, var(--bg-panel)); color: var(--text-primary); border: 1px solid var(--border-color); cursor: pointer; }
    .m3-attr { position: absolute; right: 0; bottom: 0; z-index: 2; font-size: 0.55rem; padding: 0.05rem 0.35rem; background: var(--ui-card, var(--bg-panel)); color: var(--text-secondary); }
    .m3-attr a { color: inherit; }
    .m3-ppm { position: absolute; top: 0.5rem; right: 0.5rem; z-index: 2; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.2rem 0.5rem; font-size: 0.6rem; color: var(--text-secondary); text-align: right; }
    .m3-ppm b { display: block; font-size: 1rem; color: var(--text-primary); font-variant-numeric: tabular-nums; }
    .m3-empty { position: absolute; inset: auto 0 2rem 0; text-align: center; color: var(--text-secondary); font-size: 0.7rem; z-index: 2; pointer-events: none; }

    .m3-side { display: flex; flex-direction: column; min-width: 0; min-height: 0; max-height: min(36rem, 74vh); gap: 0.4rem; }
    .m3-pin { background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.5rem 0.6rem; font-size: 0.66rem; max-height: 50%; overflow: auto; }
    .m3-pin h3 { font-size: 0.78rem; display: flex; gap: 0.4rem; align-items: baseline; }
    .m3-pin h3 button { margin-left: auto; }
    .m3-pin .txt { color: var(--text-secondary); margin: 0.2rem 0 0.35rem; overflow-wrap: anywhere; }
    .m3-way { padding: 0.2rem 0; border-top: 1px solid var(--ui-line, var(--border-color)); }
    .m3-way .st { display: inline; }
    .m3-way .st b { font-weight: 400; color: var(--text-primary); }
    .m3-way .st em { font-style: normal; color: var(--text-muted); }
    .m3-way .ar { color: var(--text-muted); margin: 0 0.2rem; }
    .m3-feed { flex: 1; min-height: 8rem; overflow: auto; font-size: 0.66rem; background: var(--ui-card-2, var(--bg-tertiary)); }
    .m3-it { display: grid; grid-template-columns: 3.6rem minmax(0, 1fr) auto; gap: 0 0.4rem; padding: 0.25rem 0.45rem; border-left: 3px solid var(--gc); border-bottom: 1px solid var(--ui-line, var(--border-color)); cursor: pointer; }
    .m3-it:hover, .m3-it.on { background: var(--bg-hover); }
    .m3-it.on { box-shadow: inset 0 0 0 1px var(--pin); }
    .m3-it .tg { color: var(--gc); font-size: 0.55rem; font-weight: 700; letter-spacing: 0.05em; }
    .m3-it .wh { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .m3-it .tx { grid-column: 2 / 4; color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .m3-it .mt { color: var(--text-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
    .m3-it.new { animation: m3-in 0.8s ease-out; }
    @keyframes m3-in { from { background: var(--bg-hover); } to { background: transparent; } }
    @media (prefers-reduced-motion: reduce) { .m3-it.new { animation: none; } }

    .m3-row { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.4rem; }
    .m3-row .m3-card { margin-bottom: 0; }
    @media (max-width: 1000px) { .m3-row { grid-template-columns: 1fr; } }
    .m3-list { max-height: 15rem; overflow: auto; font-size: 0.66rem; }
    .m3-list .r { display: flex; gap: 0.4rem; align-items: baseline; padding: 0.2rem 0.1rem; border-bottom: 1px solid var(--ui-line, var(--border-color)); cursor: pointer; }
    .m3-list .r:hover { background: var(--bg-hover); }
    .m3-list .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .m3-list .v { color: var(--text-secondary); font-variant-numeric: tabular-nums; white-space: nowrap; }
    .m3-bar { display: inline-block; width: 3.5rem; height: 6px; background: var(--ui-track, var(--bg-tertiary)); vertical-align: 1px; margin-right: 0.3rem; }
    .m3-bar b { display: block; height: 100%; background: var(--gc, var(--ui-accent, var(--accent-cyan))); }
    html[data-theme^="contrast"] .m3-bar b { background: var(--text-primary); }
    .m3-about { font-size: 0.62rem; color: var(--text-muted); padding: 0.3rem 0.1rem 1rem; max-width: 70rem; }
    @media (max-width: 600px) { .m3-stage { height: 24rem; } }
</style>
</head>
<body>
<header class="topbar">
    <div class="topbar-left"><a href="/" class="brand">BlueWatch</a></div>
</header>

<div class="page">
    <div class="head">
        <div>
            <h1>Mesh 3</h1>
            <p class="note">Trial page: live mesh traffic. Each packet is a streak from the sender through the repeaters to here; a message heard through several repeaters shows every way it came. The best of this moves to the Mesh page later.</p>
        </div>
    </div>

    <div class="m3-tiles">
        <div class="m3-tile"><div class="cap2">Packets per minute</div><div class="v" id="t-ppm">–</div><svg id="t-spark" viewBox="0 0 120 30" preserveAspectRatio="none" aria-hidden="true"></svg></div>
        <div class="m3-tile"><div class="cap2">Packets in view</div><div class="v" id="t-n">–</div><div class="s" id="t-n-s"></div></div>
        <div class="m3-tile"><div class="cap2">Ways per message</div><div class="v" id="t-ways">–</div><div class="s" id="t-ways-s">copies heard of the same packet</div></div>
        <div class="m3-tile"><div class="cap2">Repeaters placed</div><div class="v" id="t-res">–</div><div class="s" id="t-res-s">path bytes tied to a repeater</div></div>
        <div class="m3-tile"><div class="cap2">Busiest type</div><div class="v" id="t-type">–</div><div class="s" id="t-type-s"></div></div>
    </div>

    <div class="m3-card">
        <div class="m3-head">
            <span class="cap2">Live map</span>
            <span id="m3-groups"></span>
            <span class="sp"></span>
            <select class="chip" id="m3-net" aria-label="Network"><option value="">All networks</option><option value="meshcore">MeshCore</option><option value="meshtastic">Meshtastic</option></select>
            <select class="chip" id="m3-via" aria-label="Only via this repeater"><option value="">Via any repeater</option></select>
            <button type="button" class="chip on" id="m3-names">Names</button>
            <button type="button" class="chip on" id="m3-tilesbtn" title="OpenStreetMap tiles under the map">Map</button>
            <button type="button" class="chip" id="m3-replay" title="Draw the stored and recent packets again">Replay</button>
            <button type="button" class="chip" id="m3-pause" aria-pressed="false">Pause</button>
        </div>
        <div class="m3-grid">
            <div class="m3-stage">
                <div class="m3-map" id="m3-map" tabindex="0" aria-label="Live mesh map. Drag to move, scroll or + and - to zoom.">
                    <div class="m3-tl" id="m3-tl"></div>
                    <canvas class="m3-canvas" id="m3-cv"></canvas>
                </div>
                <div class="m3-zoom" id="m3-zoom"><button type="button" data-z="1" aria-label="Zoom in">+</button><button type="button" data-z="-1" aria-label="Zoom out">&minus;</button></div>
                <div class="m3-ppm"><b id="m3-ppm">–</b>packets / min</div>
                <div class="m3-attr">&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors</div>
                <div class="m3-empty" id="m3-empty" hidden></div>
            </div>
            <div class="m3-side">
                <div class="m3-pin" id="m3-pin"><span class="hint">Click a packet in the list to pin all the ways it came, with the name of each stop.</span></div>
                <div class="m3-feed" id="m3-feed" aria-live="off"></div>
            </div>
        </div>
    </div>

    <div class="m3-row">
        <div class="m3-card">
            <div class="m3-head"><span class="cap2">Through the repeaters</span><span class="hint">packets carried, in view</span></div>
            <div class="m3-list" id="m3-relays"></div>
        </div>
        <div class="m3-card">
            <div class="m3-head"><span class="cap2">Messages heard many ways</span><span class="hint">copies of one packet</span></div>
            <div class="m3-list" id="m3-multi"></div>
        </div>
        <div class="m3-card">
            <div class="m3-head"><span class="cap2">By type</span><span class="hint">packets in view</span></div>
            <div class="m3-list" id="m3-types"></div>
        </div>
    </div>

    <p class="m3-about">BlueWatch only listens to draw this page. A MeshCore flood packet carries one key byte for each repeater it passed; which repeater a byte means is guessed: of the known repeaters that fit, the one nearest the next stop, walking back from here (a dotted stop is a guess among several). A 1-byte guess farther than 60 km is dropped, so is any hop over 400 km. A Meshtastic packet names its sender, its hops and the last byte of the node that passed it on. Packets are kept in memory only, the newest 1000. Ideas from MESHtop by HamRadioDude (MIT, see CREDITS.md); map tiles from OpenStreetMap.</p>
</div>

<script>
(function () {
    'use strict';
    var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    var REDUCED = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
    var $ = function (id) { return document.getElementById(id); };
    var css = function (v, fb) { var s = getComputedStyle(document.documentElement).getPropertyValue(v).trim(); return s || fb; };
    var GROUPS = [['advert', 'Advert'], ['channel', 'Channel'], ['dm', 'DM'], ['trace', 'Trace'], ['path', 'Path'], ['control', 'Control']];
    var DASH = {advert: [], channel: [], dm: [6, 3], trace: [2, 3], path: [8, 3, 2, 3], control: [1, 4]};   // contrast themes
    var store = function (k, v) { try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; } };
    var groupOn = store('bluewatch_mesh3_groups') || {advert: true, channel: true, dm: true, trace: true, path: true, control: false};
    var net = '', via = '', names = true, paused = false, tilesOn = true;
    var mesh = null, nodeBy = {}, items = [], byHash = {}, seq = 0, rate = null, pin = null, anims = [];

    function gcol(g) { return css('--g-' + g, '#8b98a8'); }
    function contrast() { return /^contrast/.test(document.documentElement.getAttribute('data-theme') || ''); }
    function ago(ts) { var s = Math.max(0, (Date.now() - Date.parse(ts)) / 1000); if (isNaN(s)) return ''; if (s < 60) return Math.round(s) + ' s'; if (s < 3600) return Math.round(s / 60) + ' min'; if (s < 86400) return Math.round(s / 3600) + ' h'; return Math.round(s / 86400) + ' d'; }
    function nodeName(key) { if (key === 'me') return mesh && mesh.own_name || 'here'; var n = nodeBy[key]; return n ? (n.name || n.short_name || n.node) : null; }
    function who(it) { return it.sender_name || nodeName(it.sender) || (it.src ? (it.network === 'meshcore' ? '#' + it.src.slice(0, 2) : it.src) : 'unknown'); }
    function pass(it) {
        if (!groupOn[it.group]) return false;
        if (net && it.network !== net) return false;
        if (via && !it.stops.some(function (s) { return s.key === via; })) return false;
        return true;
    }

    // ---------------- demo ----------------
    var demoNodes = null;
    function demoMesh() {
        var C = [69.6492, 18.9553];
        var list = [
            ['a1b2c3d4e5f60708', 'Tromsdalstind RPT', 'repeater', 0.035, -0.01], ['b2c3d4e5f6070819', 'Fløya Repeater', 'repeater', 0.012, 0.03],
            ['c3d4e5f60718293a', 'Kvaløya Ridge', 'repeater', -0.02, -0.16], ['0718293041526374', 'Ringvassøy RPT', 'repeater', 0.17, -0.21],
            ['5a18293041526374', 'Hamna Hill', 'repeater', 0.09, 0.07], ['d4e5f6071829304b', 'Hiker-07', 'companion', 0.05, 0.09],
            ['e5f607182930415c', 'Kystvakt', 'companion', -0.06, 0.05], ['f60718293041526d', 'Harbour Room', 'room server', -0.008, 0.012],
            ['9a07182930415c11', 'Fiskebåt', 'companion', 0.21, -0.3], ['77e5f6071829304b', 'Sommarøy', 'companion', -0.03, -0.33]
        ];
        var nodes = list.map(function (r) { return {network: 'meshcore', node: r[0], key: 'meshcore|' + r[0], public_key: r[0], name: r[1], role: r[2], kind: r[2] === 'repeater' ? 'repeater' : r[2] === 'companion' ? 'companion' : 'other', lat: C[0] + r[3], lon: C[1] + r[4]}; });
        [['!a1b2c3d4', 'Nordlys Base', 'router', 0.02, -0.05], ['!b2c3d4e5', 'Fjellrev', 'client', 0.075, 0.025], ['!c3d4e5f6', 'Solar Node 2', 'router', -0.045, -0.09], ['!d4e5f607', 'Boat 12', 'client', -0.11, 0.13]].forEach(function (r) {
            nodes.push({network: 'meshtastic', node: r[0], key: 'meshtastic|' + r[0], name: r[1], role: r[2], kind: r[2] === 'router' ? 'repeater' : 'companion', lat: C[0] + r[3], lon: C[1] + r[4]});
        });
        demoNodes = nodes;
        return {here: {lat: C[0], lon: C[1], source: 'demo'}, nodes: nodes, own_name: 'BlueWatch Demo'};
    }
    var demoSeq = 0, demoTexts = ['Repeater on the ridge is up again', 'Test from the harbour', 'Anyone out by Ringvassøy?', 'Snow on the pass, careful', 'Heard you 3 hops away'];
    function demoPacket(back) {
        var K = function (i) { return demoNodes[i].key; }, st = function (i, guess) { return {hash: demoNodes[i].node.slice(0, 2), key: K(i), guess: !!guess}; };
        var routes = [[5, [1, 0]], [6, [0]], [8, [3, 2, 0]], [9, [2, 0]], [5, [4, 1]], [6, [1]], [8, [3, 0]], [7, []]];
        var groups = ['channel', 'channel', 'advert', 'advert', 'dm', 'path', 'trace', 'control', 'channel'];
        var g = groups[Math.floor(Math.random() * groups.length)], r = routes[Math.floor(Math.random() * routes.length)];
        var base = {network: 'meshcore', group: g, label: {channel: 'CHANNEL', advert: 'ADVERT', dm: 'DM', path: 'PATH', trace: 'TRACE', control: 'ACK'}[g], route: 'flood',
            hash: 'demo' + (++demoSeq), sender: K(r[0]), sender_name: demoNodes[r[0]].name, channel: g === 'channel' ? 'Public' : null,
            text: g === 'channel' ? demoTexts[demoSeq % demoTexts.length] : null};
        var ts = new Date(Date.now() - (back || 0) * 1000).toISOString();
        var ways = g === 'channel' && Math.random() < 0.7 ? 1 + Math.floor(Math.random() * 3) : 1, out = [];
        for (var w = 0; w < ways; w++) {
            var path = r[1].slice();
            if (w === 1) path = path.length ? [path[0], 4].filter(function (x, i, a) { return a.indexOf(x) === i; }) : [1];
            if (w === 2) path = [2, 0];
            var stops = [{hash: null, key: K(r[0])}].concat(path.map(function (i, j) { return st(i, j === 0 && i === 2); })).concat([{hash: null, key: 'me'}]);
            out.push(Object.assign({}, base, {seq: ++seq, ts: ts, copy: w + 1, hops: path.length, rssi: -80 - Math.round(Math.random() * 30), snr: Math.round(Math.random() * 20 - 8), stops: stops}));
        }
        if (Math.random() < 0.25) {
            var mt = [[10, [], 1], [11, [10], 2], [13, [12], 1]][Math.floor(Math.random() * 3)];
            out.push({seq: ++seq, ts: ts, network: 'meshtastic', group: ['advert', 'channel', 'control'][Math.floor(Math.random() * 3)], label: 'POSITION', route: 'flood', hash: 'mt' + demoSeq, copy: 1,
                sender: K(mt[0]), sender_name: demoNodes[mt[0]].name, hops: mt[2], stops: [{hash: null, key: K(mt[0])}].concat(mt[1].map(function (i) { return {hash: demoNodes[i].node.slice(-2), key: K(i)}; })).concat([{hash: null, key: 'me'}])});
        }
        return out;
    }

    // ---------------- map ----------------
    var mapEl = $('m3-map'), tl = $('m3-tl'), cv = $('m3-cv'), ctx = cv.getContext('2d');
    var Z = 12, cx = 0, cy = 0, W = 0, H = 0, dpr = 1, tiles = {}, fitted = false;
    function ws(z) { return 256 * Math.pow(2, z); }
    function proj(lat, lon, z) { var s = ws(z), r = Math.PI / 180, y = Math.log(Math.tan(Math.PI / 4 + lat * r / 2)); return [(lon + 180) / 360 * s, (1 - y / Math.PI) / 2 * s]; }
    function unproj(x, y, z) { var s = ws(z); return [Math.atan(Math.sinh(Math.PI * (1 - 2 * y / s))) * 180 / Math.PI, x / s * 360 - 180]; }
    function toScreen(lat, lon) { var p = proj(lat, lon, Z); return [p[0] - cx + W / 2, p[1] - cy + H / 2]; }
    function size() { var r = mapEl.getBoundingClientRect(); W = r.width; H = r.height; dpr = window.devicePixelRatio || 1; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    function drawTiles() {
        if (!tilesOn) return;
        var n = Math.pow(2, Z), want = {};
        var x0 = Math.floor((cx - W / 2) / 256), x1 = Math.floor((cx + W / 2) / 256), y0 = Math.max(0, Math.floor((cy - H / 2) / 256)), y1 = Math.min(n - 1, Math.floor((cy + H / 2) / 256));
        for (var tx = x0; tx <= x1; tx++) for (var ty = y0; ty <= y1; ty++) {
            var wx = ((tx % n) + n) % n, k = Z + '/' + tx + '/' + ty;
            want[k] = 1;
            var img = tiles[k];
            if (!img) { img = tiles[k] = document.createElement('img'); img.alt = ''; img.decoding = 'async'; img.src = 'https://tile.openstreetmap.org/' + Z + '/' + wx + '/' + ty + '.png'; tl.appendChild(img); }
            img.style.transform = 'translate(' + Math.round(tx * 256 - cx + W / 2) + 'px,' + Math.round(ty * 256 - cy + H / 2) + 'px)';
        }
        Object.keys(tiles).forEach(function (k) { if (!want[k]) { tiles[k].remove(); delete tiles[k]; } });
    }
    function zoomAt(dz, sx, sy) {
        var nz = Math.max(3, Math.min(18, Z + dz)); if (nz === Z) return;
        sx = sx == null ? W / 2 : sx; sy = sy == null ? H / 2 : sy;
        var ll = unproj(cx + sx - W / 2, cy + sy - H / 2, Z); Z = nz;
        var p = proj(ll[0], ll[1], Z); cx = p[0] - sx + W / 2; cy = p[1] - sy + H / 2;
        render();
    }
    function fit() {
        var pts = (mesh.nodes || []).filter(function (n) { return n.lat != null; }).map(function (n) { return [n.lat, n.lon]; });
        if (mesh.here) pts.push([mesh.here.lat, mesh.here.lon]);
        if (!pts.length) return false;
        var lats = pts.map(function (p) { return p[0]; }), lons = pts.map(function (p) { return p[1]; });
        for (Z = 15; Z > 3; Z--) {
            var a = proj(Math.max.apply(null, lats), Math.min.apply(null, lons), Z), b = proj(Math.min.apply(null, lats), Math.max.apply(null, lons), Z);
            if (b[0] - a[0] < W - 80 && b[1] - a[1] < H - 80) break;
        }
        var m = proj((Math.max.apply(null, lats) + Math.min.apply(null, lats)) / 2, (Math.max.apply(null, lons) + Math.min.apply(null, lons)) / 2, Z);
        cx = m[0]; cy = m[1]; return true;
    }
    function ll(key) {
        if (key === 'me') return mesh && mesh.here ? [mesh.here.lat, mesh.here.lon] : null;
        var n = nodeBy[key]; return n && n.lat != null ? [n.lat, n.lon] : null;
    }
    function wayPts(it) {   // stops with a place, in order; null stops are skipped
        var out = [];
        it.stops.forEach(function (s) { var p = s.key ? ll(s.key) : null; if (p && !(out.length && out[out.length - 1].key === s.key)) out.push({ll: p, key: s.key, guess: s.guess}); });
        return out;
    }
    function shape(c, kind, x, y, r) {
        c.beginPath();
        if (kind === 'repeater') { c.moveTo(x, y - r * 1.25); c.lineTo(x + r * 1.25, y); c.lineTo(x, y + r * 1.25); c.lineTo(x - r * 1.25, y); c.closePath(); }
        else if (kind === 'other') c.rect(x - r, y - r, r * 2, r * 2);
        else c.arc(x, y, r, 0, Math.PI * 2);
    }

    // streaks: one per packet, the head runs sender -> here, then it fades (MESHtop's idea)
    var lit = {};   // node key -> time it last carried a packet
    function addAnim(it, t0) {
        var pts = wayPts(it);
        if (pts.length < 2) return;
        anims.push({it: it, pts: pts, t0: t0, dur: 500 + 380 * (pts.length - 1)});
        if (anims.length > 140) anims.splice(0, anims.length - 140);
    }
    function polyAt(sp, cum, d) {
        for (var i = 1; i < sp.length; i++) if (cum[i] >= d) { var seg = cum[i] - cum[i - 1], f = seg > 0 ? (d - cum[i - 1]) / seg : 0; return [sp[i - 1][0] + (sp[i][0] - sp[i - 1][0]) * f, sp[i - 1][1] + (sp[i][1] - sp[i - 1][1]) * f]; }
        return sp[sp.length - 1];
    }
    function stroke(c, sp, cum, a, b) {
        if (b <= a) return;
        c.beginPath(); var p = polyAt(sp, cum, a); c.moveTo(p[0], p[1]);
        for (var i = 1; i < sp.length; i++) if (cum[i] > a && cum[i] < b) c.lineTo(sp[i][0], sp[i][1]);
        p = polyAt(sp, cum, b); c.lineTo(p[0], p[1]); c.stroke();
    }
    function drawPin(c, t) {
        if (!pin) return;
        var ways = (byHash[pin] || []).filter(Boolean), col = css('--pin', '#ffb547'), bg = css('--ui-card', '#0d1117'), fg = css('--text-primary', '#eaf6fa');
        var stopsSeen = {};
        ways.forEach(function (it, wi) {
            var pts = wayPts(it).map(function (p) { var s = toScreen(p.ll[0], p.ll[1]); return {x: s[0], y: s[1], key: p.key, guess: p.guess}; });
            if (pts.length < 2) return;
            c.strokeStyle = col; c.lineWidth = 4 - Math.min(2, wi * 0.8); c.globalAlpha = 0.9 - wi * 0.12; c.lineCap = 'round'; c.lineJoin = 'round';
            c.setLineDash([10, 7]); c.lineDashOffset = REDUCED ? 0 : -(t / 45) % 17;
            c.beginPath(); pts.forEach(function (p, i) { i ? c.lineTo(p.x, p.y) : c.moveTo(p.x, p.y); }); c.stroke(); c.setLineDash([]);
            pts.forEach(function (p) { if (!stopsSeen[p.key]) stopsSeen[p.key] = p; });
        });
        c.globalAlpha = 1;
        Object.keys(stopsSeen).forEach(function (k) {
            var p = stopsSeen[k], end = k === 'me';
            c.fillStyle = end ? css('--ui-accent', '#22d3ee') : col; c.strokeStyle = bg; c.lineWidth = 2;
            c.beginPath(); c.arc(p.x, p.y, end ? 7 : 6, 0, Math.PI * 2); c.fill(); c.stroke();
            if (p.guess) { c.strokeStyle = col; c.setLineDash([2, 2]); c.beginPath(); c.arc(p.x, p.y, 10, 0, Math.PI * 2); c.stroke(); c.setLineDash([]); }
            var txt = nodeName(k) || '?'; c.font = '11px ui-monospace,monospace';
            var w = c.measureText(txt).width;
            c.globalAlpha = 0.85; c.fillStyle = bg; c.fillRect(p.x + 10, p.y - 8, w + 8, 15); c.globalAlpha = 1;
            c.fillStyle = fg; c.textAlign = 'left'; c.textBaseline = 'middle'; c.fillText(txt, p.x + 14, p.y);
        });
    }
    function draw(t) {
        var c = ctx; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
        if (!mesh) return;
        var fg = css('--text-primary', '#eaf6fa'), acc = css('--ui-accent', '#22d3ee'), bg = css('--ui-card', '#0d1117'), mut = css('--text-muted', '#45606e'), con = contrast();
        // nodes, dim; lit up for a moment when they carry a packet
        var labels = [], pinned = {};
        if (pin && byHash[pin]) byHash[pin].forEach(function (it) { it.stops.forEach(function (st) { if (st.key) pinned[st.key] = 1; }); });
        (mesh.nodes || []).forEach(function (n) {
            if (n.lat == null || (net && n.network !== net)) return;
            var p = toScreen(n.lat, n.lon); if (p[0] < -20 || p[1] < -20 || p[0] > W + 20 || p[1] > H + 20) return;
            var hot = lit[n.key] ? Math.max(0, 1 - (t - lit[n.key]) / 4000) : 0, r = n.kind === 'repeater' ? 5 : 4;
            c.globalAlpha = 0.45 + 0.55 * hot; c.fillStyle = hot > 0.05 ? fg : bg; c.strokeStyle = n.key === via ? acc : fg; c.lineWidth = n.key === via ? 2.2 : 1.2;
            shape(c, n.kind, p[0], p[1], r + hot * 2); c.fill(); c.stroke();
            if (names && !pinned[n.key] && (n.kind === 'repeater' || hot > 0.05 || n.key === via)) labels.push([p[0], p[1], n.name || n.short_name || n.node, hot]);
        });
        c.globalAlpha = 1;
        // streaks
        anims = anims.filter(function (a) { return t - a.t0 < a.dur + 1800; });
        anims.forEach(function (a) {
            if (!pass(a.it)) return;
            var sp = a.pts.map(function (p) { return toScreen(p.ll[0], p.ll[1]); }), cum = [0];
            for (var i = 1; i < sp.length; i++) cum.push(cum[i - 1] + Math.hypot(sp[i][0] - sp[i - 1][0], sp[i][1] - sp[i - 1][1]));
            var L = cum[cum.length - 1]; if (L < 2) return;
            var prog = REDUCED ? 1 : Math.max(0, (t - a.t0) / a.dur), fade = prog <= 1 ? 1 : Math.max(0, 1 - (t - a.t0 - a.dur) / 1800);
            var head = Math.min(1, prog) * L, col = gcol(a.it.group);
            c.strokeStyle = col; c.lineCap = 'round'; c.lineJoin = 'round';
            c.setLineDash(con ? DASH[a.it.group] || [] : []);
            c.globalAlpha = 0.28 * fade; c.lineWidth = 2; stroke(c, sp, cum, 0, head);
            c.globalAlpha = 0.95 * fade; c.lineWidth = 3; stroke(c, sp, cum, Math.max(0, head - Math.min(90, L * 0.35)), head);
            c.setLineDash([]);
            if (prog < 1) { var hp = polyAt(sp, cum, head); c.fillStyle = col; c.globalAlpha = 1; c.beginPath(); c.arc(hp[0], hp[1], 3.2, 0, Math.PI * 2); c.fill(); }
            // light up each stop as the head passes it
            for (var j = 0; j < a.pts.length; j++) if (cum[j] <= head && a.pts[j].key !== 'me') lit[a.pts[j].key] = Math.max(lit[a.pts[j].key] || 0, a.t0 + (L ? cum[j] / L : 0) * a.dur);
        });
        c.globalAlpha = 1;
        drawPin(c, t);
        // labels last, so streaks never cover them
        var boxes = [];
        c.font = '10px ui-monospace,monospace'; c.textAlign = 'left'; c.textBaseline = 'alphabetic';
        labels.forEach(function (l) {
            var w = c.measureText(l[2]).width, lx = l[0] + 9, ly = l[1] + 3;
            if (lx + w > W - 4) lx = l[0] - 9 - w;
            for (var k = 0; k < 4 && boxes.some(function (b) { return lx < b[0] + b[2] && lx + w > b[0] && ly - 9 < b[1] + 2 && ly + 2 > b[1] - 9; }); k++) ly += 11;
            boxes.push([lx, ly, w]);
            c.globalAlpha = 0.5 + 0.5 * l[3]; c.fillStyle = bg; c.fillRect(lx - 2, ly - 9, w + 4, 12);
            c.fillStyle = l[3] > 0.05 ? fg : mut; c.fillText(l[2], lx, ly);
        });
        c.globalAlpha = 1;
        if (mesh.here) {
            var h = toScreen(mesh.here.lat, mesh.here.lon), pulse = REDUCED ? 0 : (t % 2400) / 2400;
            c.strokeStyle = acc; c.globalAlpha = 0.7 * (1 - pulse); c.lineWidth = 1.5; c.beginPath(); c.arc(h[0], h[1], 7 + pulse * 16, 0, Math.PI * 2); c.stroke();
            c.globalAlpha = 1; c.fillStyle = acc; c.beginPath(); c.arc(h[0], h[1], 4.5, 0, Math.PI * 2); c.fill(); c.strokeStyle = bg; c.lineWidth = 1.5; c.stroke();
        }
    }
    function render() { if (!W) size(); drawTiles(); draw(performance.now()); }
    var raf = 0;
    function loop(t) { draw(t); raf = (anims.length || pin || !REDUCED) ? requestAnimationFrame(loop) : 0; }
    function kick() { if (!raf) raf = requestAnimationFrame(loop); }

    var pointers = {}, dragFrom = null, moved = 0, pinch0 = null;
    mapEl.addEventListener('pointerdown', function (e) {
        pointers[e.pointerId] = [e.clientX, e.clientY]; mapEl.setPointerCapture(e.pointerId);
        dragFrom = [e.clientX, e.clientY, cx, cy]; moved = 0; mapEl.classList.add('drag');
        var ids = Object.keys(pointers); if (ids.length === 2) { var a = pointers[ids[0]], b = pointers[ids[1]]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); }
    });
    mapEl.addEventListener('pointermove', function (e) {
        if (!pointers[e.pointerId]) return;
        pointers[e.pointerId] = [e.clientX, e.clientY];
        var ids = Object.keys(pointers);
        if (ids.length === 2 && pinch0) {
            var a = pointers[ids[0]], b = pointers[ids[1]], d = Math.hypot(a[0] - b[0], a[1] - b[1]), r = mapEl.getBoundingClientRect();
            if (d / pinch0 > 1.6 || d / pinch0 < 0.62) { zoomAt(d > pinch0 ? 1 : -1, (a[0] + b[0]) / 2 - r.left, (a[1] + b[1]) / 2 - r.top); pinch0 = d; }
            moved = 99; return;
        }
        if (!dragFrom) return;
        var dx = e.clientX - dragFrom[0], dy = e.clientY - dragFrom[1]; moved = Math.max(moved, Math.abs(dx) + Math.abs(dy));
        cx = dragFrom[2] - dx; cy = dragFrom[3] - dy; render();
    });
    function up(e) { delete pointers[e.pointerId]; if (!Object.keys(pointers).length) { dragFrom = null; pinch0 = null; mapEl.classList.remove('drag'); } }
    mapEl.addEventListener('pointerup', up); mapEl.addEventListener('pointercancel', up);
    mapEl.addEventListener('wheel', function (e) { e.preventDefault(); var r = mapEl.getBoundingClientRect(); zoomAt(e.deltaY < 0 ? 1 : -1, e.clientX - r.left, e.clientY - r.top); }, {passive: false});
    mapEl.addEventListener('dblclick', function (e) { var r = mapEl.getBoundingClientRect(); zoomAt(1, e.clientX - r.left, e.clientY - r.top); });
    mapEl.addEventListener('keydown', function (e) {
        var step = {ArrowLeft: [-80, 0], ArrowRight: [80, 0], ArrowUp: [0, -80], ArrowDown: [0, 80]}[e.key];
        if (step) { cx += step[0]; cy += step[1]; render(); e.preventDefault(); } else if (e.key === '+' || e.key === '=') zoomAt(1); else if (e.key === '-') zoomAt(-1);
    });
    $('m3-zoom').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) zoomAt(+b.dataset.z); });
    window.addEventListener('resize', function () { size(); render(); });

    // ---------------- lists ----------------
    function stopText(s) {
        if (s.key === 'me') return '<b>' + esc(nodeName('me')) + '</b>';
        var nm = s.key ? nodeName(s.key) : null;
        if (nm) return '<b>' + esc(nm) + '</b>' + (s.guess ? ' <em>(guess)</em>' : '');
        return '<em>' + (s.hash ? '#' + esc(s.hash) : 'unknown') + '</em>';
    }
    function showPin() {
        var el = $('m3-pin');
        if (!pin || !byHash[pin]) { el.innerHTML = '<span class="hint">Click a packet in the list to pin all the ways it came, with the name of each stop.</span>'; return; }
        var ways = byHash[pin], f = ways[0];
        var h = '<h3><span class="tg" style="color:var(--g-' + esc(f.group) + ')">' + esc(f.label) + '</span>' + esc(who(f)) + '<button type="button" class="chip" id="m3-unpin">Unpin</button></h3>';
        h += '<div class="txt">' + (f.text ? esc((f.channel ? f.channel + ': ' : '') + f.text) : esc(f.network === 'meshcore' ? 'MeshCore' : 'Meshtastic') + (f.route === 'direct' ? ', sent direct' : '')) + '</div>';
        h += '<div class="hint">' + ways.length + (ways.length === 1 ? ' way' : ' ways') + ' heard · ' + esc(ago(f.ts)) + ' ago</div>';
        ways.forEach(function (w, i) {
            h += '<div class="m3-way"><span class="hint">' + (i + 1) + '. ' + (w.hops == null ? '' : w.hops + ' hop' + (w.hops === 1 ? '' : 's')) + (w.snr != null ? ' · SNR ' + esc(w.snr) : '') + (w.rssi != null ? ' · ' + esc(w.rssi) + ' dBm' : '') + '</span><br>' +
                w.stops.map(function (s) { return '<span class="st">' + stopText(s) + '</span>'; }).join('<span class="ar">&rarr;</span>') + '</div>';
        });
        el.innerHTML = h;
        $('m3-unpin').addEventListener('click', function () { pin = null; showPin(); feed(); });
    }
    var shownSeq = {};
    function feed() {
        var firsts = [], seenH = {};
        for (var i = items.length - 1; i >= 0 && firsts.length < 80; i--) {
            var it = items[i]; if (seenH[it.hash] || !pass(it)) continue;
            seenH[it.hash] = 1; firsts.push(it);
        }
        $('m3-feed').innerHTML = firsts.length ? firsts.map(function (it) {
            var n = (byHash[it.hash] || []).length, isNew = !shownSeq[it.seq]; shownSeq[it.seq] = 1;
            return '<div class="m3-it' + (it.hash === pin ? ' on' : '') + (isNew && !it.stored ? ' new' : '') + '" data-h="' + esc(it.hash) + '" style="--gc:var(--g-' + esc(it.group) + ')">' +
                '<span class="tg">' + esc(it.label) + '</span><span class="wh">' + esc(who(it)) + '</span><span class="mt">' + (it.hops == null ? '' : it.hops === 0 ? 'direct · ' : it.hops + (it.hops === 1 ? ' hop · ' : ' hops · ')) + (n > 1 ? n + ' ways · ' : '') + esc(ago(it.ts)) + '</span>' +
                (it.text ? '<span class="tx">' + esc((it.channel ? it.channel + ': ' : '') + it.text) + '</span>' : '') + '</div>';
        }).join('') : '<div class="hint" style="padding:0.6rem">' + (items.length ? 'Nothing matches the filters.' : 'Waiting for traffic. Streaks appear as packets are heard.') + '</div>';
    }
    $('m3-feed').addEventListener('click', function (e) {
        var r = e.target.closest('.m3-it'); if (!r) return;
        pin = pin === r.dataset.h ? null : r.dataset.h; showPin(); feed(); kick();
    });
    function bar(v, max, g) { return '<span class="m3-bar"' + (g ? ' style="--gc:var(--g-' + g + ')"' : '') + '><b style="width:' + Math.round(100 * v / (max || 1)) + '%"></b></span>'; }
    function stats() {
        var vis = items.filter(pass), relays = {}, types = {}, total = 0, placed = 0, hashes = {};
        vis.forEach(function (it) {
            types[it.group] = (types[it.group] || 0) + 1;
            hashes[it.hash] = (hashes[it.hash] || 0) + 1;
            it.stops.slice(1, -1).forEach(function (s) { total++; if (s.key) { placed++; relays[s.key] = (relays[s.key] || 0) + 1; } });
        });
        var rl = Object.keys(relays).map(function (k) { return [k, relays[k]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 14), rmax = rl.length ? rl[0][1] : 1;
        $('m3-relays').innerHTML = rl.length ? rl.map(function (r) { return '<div class="r" data-via="' + esc(r[0]) + '"><span class="nm">' + esc(nodeName(r[0]) || r[0]) + '</span><span class="v">' + bar(r[1], rmax) + r[1] + '</span></div>'; }).join('') : '<div class="hint">No repeater named yet.</div>';
        var multi = Object.keys(hashes).filter(function (h) { return hashes[h] > 1; }).sort(function (a, b) { return hashes[b] - hashes[a]; }).slice(0, 14);
        $('m3-multi').innerHTML = multi.length ? multi.map(function (h) { var f = byHash[h][0]; return '<div class="r" data-h="' + esc(h) + '"><span class="nm">' + esc(who(f)) + (f.text ? ': ' + esc(f.text) : '') + '</span><span class="v">' + hashes[h] + ' ways</span></div>'; }).join('') : '<div class="hint">No packet heard more than one way yet.</div>';
        var tmax = Math.max.apply(null, GROUPS.map(function (g) { return types[g[0]] || 0; }).concat([1]));
        $('m3-types').innerHTML = GROUPS.map(function (g) { return '<div class="r"><span class="nm">' + g[1] + '</span><span class="v">' + bar(types[g[0]] || 0, tmax, g[0]) + (types[g[0]] || 0) + '</span></div>'; }).join('');
        var nh = Object.keys(hashes).length;
        $('t-n').textContent = vis.length; $('t-n-s').textContent = nh + ' distinct packets';
        $('t-ways').textContent = nh ? (vis.length / nh).toFixed(1) : '–';
        $('t-res').textContent = total ? Math.round(100 * placed / total) + ' %' : '–'; $('t-res-s').textContent = placed + ' of ' + total + ' path bytes tied to a repeater';
        var top = GROUPS.slice().sort(function (a, b) { return (types[b[0]] || 0) - (types[a[0]] || 0); })[0];
        $('t-type').textContent = types[top[0]] ? top[1] : '–'; $('t-type-s').textContent = types[top[0]] ? types[top[0]] + ' packets' : '';
    }
    $('m3-relays').addEventListener('click', function (e) { var r = e.target.closest('[data-via]'); if (r) { via = via === r.dataset.via ? '' : r.dataset.via; $('m3-via').value = via; refresh(); } });
    $('m3-multi').addEventListener('click', function (e) { var r = e.target.closest('[data-h]'); if (r) { pin = r.dataset.h; showPin(); feed(); kick(); } });
    function showRate() {
        var v;
        if (DEMO) { var cut = Date.now() - 60000; v = items.filter(function (i) { return !i.stored && Date.parse(i.ts) > cut; }).length; }
        else v = rate ? rate.last_min : null;
        $('t-ppm').textContent = v == null ? '–' : v; $('m3-ppm').textContent = v == null ? '–' : v;
        var mins = rate && rate.minutes ? rate.minutes.map(function (m) { return (net ? m[net] : m.meshcore + m.meshtastic) || 0; }) : [];
        if (DEMO && !mins.length) for (var i = 0; i < 60; i++) mins.push(Math.round(4 + 3 * Math.sin(i / 6) + (i % 7 === 0 ? 4 : 0)));
        var mx = Math.max.apply(null, mins.concat([1]));
        $('t-spark').innerHTML = mins.length ? mins.map(function (m, i) { var h = 28 * m / mx; return '<rect x="' + (i * 2) + '" y="' + (30 - h).toFixed(1) + '" width="1.4" height="' + h.toFixed(1) + '" fill="currentColor" opacity="0.7"></rect>'; }).join('') : '';
    }
    function viaOptions() {
        var reps = (mesh.nodes || []).filter(function (n) { return n.kind === 'repeater' || n.role === 'room server'; }).sort(function (a, b) { return String(a.name || a.node).localeCompare(String(b.name || b.node)); });
        $('m3-via').innerHTML = '<option value="">Via any repeater</option>' + reps.map(function (n) { return '<option value="' + esc(n.key) + '"' + (n.key === via ? ' selected' : '') + '>Via ' + esc(n.name || n.node) + '</option>'; }).join('');
    }
    function refresh() { feed(); stats(); showRate(); showPin(); kick(); }

    // ---------------- controls ----------------
    $('m3-groups').innerHTML = GROUPS.map(function (g) { return '<button type="button" class="chip g' + (groupOn[g[0]] ? ' on' : '') + '" data-g="' + g[0] + '" style="--gc:var(--g-' + g[0] + ')" aria-pressed="' + !!groupOn[g[0]] + '"><i></i>' + g[1] + '</button>'; }).join(' ');
    $('m3-groups').addEventListener('click', function (e) {
        var b = e.target.closest('[data-g]'); if (!b) return;
        groupOn[b.dataset.g] = !groupOn[b.dataset.g]; b.classList.toggle('on', groupOn[b.dataset.g]); b.setAttribute('aria-pressed', groupOn[b.dataset.g]);
        store('bluewatch_mesh3_groups', groupOn); refresh();
    });
    $('m3-net').addEventListener('change', function () { net = this.value; refresh(); });
    $('m3-via').addEventListener('change', function () { via = this.value; refresh(); });
    $('m3-names').addEventListener('click', function () { names = !names; this.classList.toggle('on', names); kick(); });
    $('m3-tilesbtn').addEventListener('click', function () { tilesOn = !tilesOn; this.classList.toggle('on', tilesOn); tl.classList.toggle('off', !tilesOn); render(); });
    $('m3-pause').addEventListener('click', function () { paused = !paused; this.classList.toggle('on', paused); this.setAttribute('aria-pressed', paused); this.textContent = paused ? 'Paused' : 'Pause'; });
    $('m3-replay').addEventListener('click', function () {
        var now = performance.now(), list = items.filter(pass).slice(-60);
        list.forEach(function (it, i) { addAnim(it, now + i * 140); });
        kick();
    });

    // ---------------- data ----------------
    function ingest(list, animate) {
        var now = performance.now(), k = 0;
        list.forEach(function (it) {
            items.push(it);
            (byHash[it.hash] = byHash[it.hash] || []).push(it);
            if (animate && !paused) addAnim(it, now + (k++) * 90);
        });
        if (items.length > 1200) {
            var drop = items.splice(0, items.length - 1200);
            drop.forEach(function (it) { var a = byHash[it.hash]; if (a) { a.splice(a.indexOf(it), 1); if (!a.length) delete byHash[it.hash]; } });
        }
    }
    function loadMesh() {
        var p = DEMO ? Promise.resolve(demoMesh()) : fetch('/api/mesh2').then(function (r) { return r.json(); });
        return p.then(function (d) {
            mesh = d; nodeBy = {}; (d.nodes || []).forEach(function (n) { nodeBy[n.key] = n; });
            viaOptions();
            if (!fitted) { size(); fitted = fit(); }
            var empty = $('m3-empty');
            if (!d.here && !(d.nodes || []).some(function (n) { return n.lat != null; })) { empty.hidden = false; empty.textContent = 'No position yet: set yours on the Mesh page so the map has a centre.'; }
            else empty.hidden = true;
            render();
        }).catch(function () {});
    }
    function poll(first) {
        if (DEMO) {
            if (first) { var back = []; for (var i = 30; i > 0; i--) back = back.concat(demoPacket(i * 9)); back.forEach(function (it) { it.seq = ++seq; }); ingest(back, false); }
            else if (!paused) ingest(demoPacket(0), true);
            refresh(); return Promise.resolve();
        }
        if (paused && !first) return Promise.resolve();
        return fetch('/api/mesh3?after=' + seq).then(function (r) { return r.json(); }).then(function (d) {
            if (d.history) {
                var have = {}; items.forEach(function (i) { have[i.hash] = 1; });
                ingest(d.history.filter(function (h) { return !have[h.hash]; }).reverse().map(function (h) { h.stored = true; return h; }), false);
            }
            ingest(d.items || [], !first);
            seq = d.seq || seq; rate = d.rate; refresh();
        }).catch(function () {});
    }
    loadMesh().then(function () { return poll(true); });
    setInterval(function () { if (!document.hidden) poll(false); }, DEMO ? 1600 : 2000);
    setInterval(function () { if (!document.hidden) loadMesh(); }, 60000);
    setInterval(function () { if (!document.hidden) { feed(); showRate(); } }, 15000);
})();
</script>
</body>
</html>
"""
