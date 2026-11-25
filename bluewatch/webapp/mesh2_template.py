"""The /mesh2 page: a trial page for the mesh on a map. Nodes on
OpenStreetMap, the radio links heard between them, a message's route
through the repeaters, a network graph, hops, power and alerts. See
meshmap.py. The map is own code: OpenStreetMap tiles in a plain div, the
marks on a canvas; only the tiles are fetched from the internet."""

MESH2_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
<script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BlueWatch - Mesh 2</title>
<style>
    :root {
        --bg-primary: #060410; --bg-panel: #0a0d12; --bg-tertiary: #0d1117; --bg-hover: #131a24;
        --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e;
        --border-color: #16222e; --accent-cyan: #22d3ee;
        --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    [hidden] { display: none !important; }
    body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); font-size: 13px; line-height: 1.5; min-height: 100vh; }
    .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.6rem 1rem; background: var(--bg-panel); border-bottom: 1px solid var(--border-color); }
    .page { padding: 1rem; max-width: 1400px; margin: 0 auto; }
    .head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 0.75rem 1.5rem; margin-bottom: 1rem; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }

    .m2-card { margin-bottom: 0.4rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.6rem 0.8rem; min-width: 0; }
    .m2-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.75rem; margin-bottom: 0.45rem; }
    .cap2 { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .hint { font-size: 0.62rem; color: var(--text-muted); }
    .m2-sp { flex: 1; }
    .chip { font: 0.58rem var(--font-mono); text-transform: uppercase; letter-spacing: 0.06em; background: transparent; color: var(--text-secondary);
        border: 1px solid var(--border-color); padding: 0.15rem 0.45rem; cursor: pointer; }
    .chip:hover { color: var(--text-primary); }
    .chip.on { color: var(--ui-accent, var(--accent-cyan)); border-color: var(--ui-accent, var(--accent-cyan)); }
    .chip:focus-visible, .m2-map:focus-visible, button:focus-visible { outline: 2px solid var(--ui-accent, var(--accent-cyan)); outline-offset: 1px; }
    select.chip { padding: 0.1rem 0.3rem; }
    .tag { display: inline-block; font-size: 0.52rem; font-weight: 700; letter-spacing: 0.06em; padding: 0 0.25rem; border: 1px solid var(--nc); color: var(--nc); margin-right: 0.35rem; vertical-align: 1px; }
    .badge { display: inline-block; font-size: 0.5rem; text-transform: uppercase; letter-spacing: 0.06em; padding: 0 0.25rem; border: 1px solid var(--text-muted); color: var(--text-secondary); margin-left: 0.3rem; vertical-align: 1px; }

    /* map + side panel */
    .m2-grid { display: grid; grid-template-columns: minmax(0, 1fr) 19rem; gap: 0.6rem; }
    @media (max-width: 900px) { .m2-grid { grid-template-columns: 1fr; } }
    .m2-stage { position: relative; height: 34rem; max-height: 72vh; background: var(--ui-card-2, var(--bg-tertiary)); overflow: hidden; }
    .m2-map { position: absolute; inset: 0; overflow: hidden; touch-action: none; cursor: grab; }
    .m2-map.drag { cursor: grabbing; }
    .m2-tiles { position: absolute; inset: 0; }
    .m2-tiles img { position: absolute; width: 256px; height: 256px; user-select: none; -webkit-user-drag: none; pointer-events: none; }
    html[data-theme="cyberpunk"] .m2-tiles { filter: invert(1) hue-rotate(180deg) brightness(0.78) contrast(0.95) saturate(0.35); }
    html[data-theme="contrast-dark"] .m2-tiles { filter: grayscale(1) invert(1) contrast(1.25) brightness(0.8); }
    html[data-theme="contrast-light"] .m2-tiles { filter: grayscale(1) contrast(1.1); }
    .m2-canvas { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
    .m2-graph { position: absolute; inset: 0; width: 100%; height: 100%; cursor: pointer; }
    .m2-zoom { position: absolute; top: 0.5rem; left: 0.5rem; display: flex; flex-direction: column; gap: 2px; z-index: 2; }
    .m2-zoom button { width: 1.7rem; height: 1.7rem; font: 700 0.9rem var(--font-mono); background: var(--ui-card, var(--bg-panel)); color: var(--text-primary); border: 1px solid var(--border-color); cursor: pointer; }
    .m2-attr { position: absolute; right: 0; bottom: 0; z-index: 2; font-size: 0.55rem; padding: 0.05rem 0.35rem; background: var(--ui-card, var(--bg-panel)); color: var(--text-secondary); }
    .m2-attr a { color: inherit; }
    .m2-legend { position: absolute; left: 0.5rem; bottom: 0.4rem; z-index: 2; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-secondary);
        background: var(--ui-card, var(--bg-panel)); padding: 0.15rem 0.4rem; display: flex; gap: 0.7rem; flex-wrap: wrap; max-width: calc(100% - 9rem); }
    .m2-legend i { display: inline-block; width: 8px; height: 8px; margin-right: 0.25rem; vertical-align: 0; }
    .m2-empty { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; padding: 2rem; color: var(--text-secondary); font-size: 0.75rem; z-index: 3; background: var(--ui-card-2, var(--bg-tertiary)); }
    .m2-empty a { color: var(--ui-accent, var(--accent-cyan)); }

    .m2-side { display: flex; flex-direction: column; min-width: 0; min-height: 0; max-height: min(34rem, 72vh); }
    .m2-sel { background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.65rem; font-size: 0.68rem; overflow: auto; flex: 1; }
    .m2-sel h3 { font-size: 0.85rem; margin-bottom: 0.15rem; display: flex; align-items: center; gap: 0.3rem; }
    .m2-sel h3 .star { margin-left: auto; }
    .star { background: none; border: 0; color: var(--text-muted); cursor: pointer; font-size: 0.95rem; line-height: 1; padding: 0 0.15rem; }
    .star.on { color: var(--k3, #ffcb47); }
    .m2-kv { display: grid; grid-template-columns: auto 1fr; gap: 0.1rem 0.7rem; margin: 0.4rem 0; }
    .m2-kv dt { color: var(--text-muted); }
    .m2-kv dd { font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
    .m2-sel .sub { color: var(--text-secondary); font-size: 0.62rem; }
    .m2-chart { margin-top: 0.4rem; }
    .m2-chart svg { display: block; width: 100%; height: 70px; background: var(--ui-card, var(--bg-panel)); }
    .m2-chart .t { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.15rem; }

    /* lower cards */
    .m2-row { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.4rem; }
    .m2-row .m2-card { margin-bottom: 0; }
    @media (max-width: 1000px) { .m2-row { grid-template-columns: 1fr; } }
    .m2-hops svg { display: block; width: 100%; height: 140px; }
    /* no colours in the contrast themes: MeshCore bars and keys are outlined */
    html[data-theme^="contrast"] .bar-meshcore { fill: transparent; stroke: var(--text-primary); stroke-width: 1.5; }
    html[data-theme^="contrast"] .key-mc { background: transparent !important; border: 1.5px solid var(--text-primary); }
    .m2-list { max-height: 13rem; overflow: auto; font-size: 0.68rem; }
    .m2-list .it { display: flex; align-items: baseline; gap: 0.4rem; padding: 0.22rem 0.1rem; border-bottom: 1px solid var(--ui-line, var(--border-color)); cursor: pointer; }
    .m2-list .it:hover { background: var(--bg-hover); }
    .m2-list .it.on { background: var(--bg-hover); box-shadow: inset 2px 0 0 var(--ui-accent, var(--accent-cyan)); }
    .m2-list .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .m2-list .v { color: var(--text-secondary); font-variant-numeric: tabular-nums; white-space: nowrap; }
    .m2-bar { display: inline-block; width: 3rem; height: 6px; background: var(--ui-track, var(--bg-tertiary)); vertical-align: 1px; margin-right: 0.3rem; }
    .m2-bar b { display: block; height: 100%; background: var(--kc, var(--k3)); }
    .m2-route .rt { font-size: 0.62rem; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .m2-steps { font-size: 0.6rem; color: var(--text-muted); }
    .m2-steps b { color: var(--text-primary); font-weight: 400; }
    .m2-alerts label { display: flex; gap: 0.5rem; align-items: center; font-size: 0.7rem; padding: 0.2rem 0; cursor: pointer; }
    .m2-stats { display: grid; grid-template-columns: auto 1fr; gap: 0.1rem 0.7rem; font-size: 0.66rem; margin-top: 0.5rem; }
    .m2-stats dt { color: var(--text-muted); }
    .m2-alerts a { color: var(--ui-accent, var(--accent-cyan)); font-size: 0.66rem; }

    /* node table */
    .m2-table { width: 100%; border-collapse: collapse; font-size: 0.66rem; }
    .m2-table th { text-align: left; font-weight: 400; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-muted);
        padding: 0.2rem 0.4rem; border-bottom: 1px solid var(--border-color); position: sticky; top: 0; background: var(--ui-card, var(--bg-panel)); cursor: pointer; white-space: nowrap; }
    .m2-table td { padding: 0.22rem 0.4rem; border-bottom: 1px solid var(--ui-line, var(--border-color)); white-space: nowrap; font-variant-numeric: tabular-nums; }
    .m2-table tr { cursor: pointer; }
    .m2-table tbody tr:hover { background: var(--bg-hover); }
    .m2-table tr.on { background: var(--bg-hover); box-shadow: inset 2px 0 0 var(--ui-accent, var(--accent-cyan)); }
    .m2-table td.nm { max-width: 14rem; overflow: hidden; text-overflow: ellipsis; }
    .m2-tw { max-height: 24rem; overflow: auto; }
    .m2-tw.wide { overflow-x: auto; }
    .muted { color: var(--text-muted); }
    .m2-rec { display: grid; grid-template-columns: auto 1fr; gap: 0.25rem 0.7rem; font-size: 0.68rem; }
    .m2-rec dt { color: var(--text-muted); }
    .m2-rec dd { min-width: 0; }
    .m2-rec .big { font-size: 0.95rem; font-weight: 700; font-variant-numeric: tabular-nums; }
    .m2-rec a { color: inherit; text-decoration: none; border-bottom: 1px dotted var(--text-muted); cursor: pointer; }
    .m2-svg svg { display: block; width: 100%; }
    .m2-svg .ax { font: 8px ui-monospace, monospace; fill: var(--text-secondary); }
    .m2-svg .grid { stroke: var(--ui-line, var(--border-color)); stroke-width: 1; }
    .m2-svg circle { cursor: pointer; }
    html[data-theme^="contrast"] .dot-meshcore { fill: transparent; stroke: var(--text-primary); stroke-width: 1.5; }
    .m2-about { font-size: 0.62rem; color: var(--text-muted); padding: 0.3rem 0.1rem 1rem; max-width: 70rem; }
    @media (max-width: 600px) { .m2-stage { height: 24rem; } .m2-legend { display: none; } }
</style>
</head>
<body>
<header class="topbar">
    <div class="topbar-left"><a href="/" class="brand">BlueWatch</a></div>
</header>

<div class="page">
    <div class="head">
        <div>
            <h1>Mesh 2</h1>
            <p class="note">Trial page: the mesh on a map, the radio links heard between nodes, each message's way through the repeaters, hops, power and alerts. What works here moves to the Mesh page later.</p>
        </div>
    </div>

    <div class="m2-card" id="m2-mapcard">
        <div class="m2-head">
            <span class="cap2">Mesh map</span>
            <button type="button" class="chip on" data-view="map">Map</button>
            <button type="button" class="chip" data-view="graph">Network graph</button>
            <span class="m2-sp"></span>
            <button type="button" class="chip on" data-layer="links" title="Radio links heard between nodes">Links</button>
            <button type="button" class="chip on" data-layer="labels">Names</button>
            <button type="button" class="chip" data-layer="cover" title="How far away nodes were heard directly, by direction">Coverage</button>
            <button type="button" class="chip" data-layer="trails" title="Where moving nodes have been, last 7 days">Trails</button>
            <button type="button" class="chip" data-layer="favs" title="Only starred nodes">Favourites only</button>
            <select class="chip" id="m2-net" aria-label="Network"><option value="">All</option><option value="meshtastic">Meshtastic</option><option value="meshcore">MeshCore</option></select>
            <select class="chip" id="m2-range" aria-label="Range"><option value="0">Fit all</option><option value="5000">5 km</option><option value="20000">20 km</option><option value="50000">50 km</option></select>
        </div>
        <div class="m2-grid">
            <div class="m2-stage" id="m2-stage">
                <div class="m2-map" id="m2-map" tabindex="0" aria-label="Mesh map. Drag to move, scroll or + and - to zoom.">
                    <div class="m2-tiles" id="m2-tiles"></div>
                    <canvas class="m2-canvas" id="m2-canvas"></canvas>
                </div>
                <canvas class="m2-graph" id="m2-graph" hidden></canvas>
                <div class="m2-zoom" id="m2-zoom"><button type="button" data-z="1" aria-label="Zoom in">+</button><button type="button" data-z="-1" aria-label="Zoom out">&minus;</button></div>
                <div class="m2-legend" id="m2-legend"></div>
                <div class="m2-attr" id="m2-attr">&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors</div>
                <div class="m2-empty" id="m2-empty" hidden></div>
            </div>
            <div class="m2-side">
                <div class="m2-sel" id="m2-sel"><span class="hint">Click a node on the map, in the graph or in the table for its details. Click a message under Routes to see its way through the repeaters.</span></div>
            </div>
        </div>
    </div>

    <div class="m2-row">
        <div class="m2-card m2-hops">
            <div class="m2-head"><span class="cap2">How far away</span><span class="hint">nodes by fewest hops, last 7 days</span></div>
            <div id="m2-hops"></div>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Power</span><span class="hint">battery the nodes send about themselves</span></div>
            <div class="m2-list" id="m2-power"></div>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Cold nodes</span><span class="hint" id="m2-cold-h">not heard for 24 h</span></div>
            <div class="m2-list" id="m2-cold"></div>
        </div>
    </div>

    <div class="m2-row">
        <div class="m2-card m2-route" style="grid-column: span 2">
            <div class="m2-head"><span class="cap2">Routes</span><span class="hint">MeshCore messages and the repeaters that carried them; click one to draw it</span></div>
            <div class="m2-list" id="m2-routes"></div>
        </div>
        <div class="m2-card m2-alerts">
            <div class="m2-head"><span class="cap2">Alerts and feed</span></div>
            <label><input type="checkbox" id="m2-al-new"> Push alert for a new node</label>
            <label><input type="checkbox" id="m2-al-back"> Push alert when a node is back after 3+ days</label>
            <div class="hint">Sent with the push alerts set up under Config.</div>
            <div style="margin-top:0.4rem"><a href="/mesh2/feed.xml" target="_blank" rel="noopener">RSS feed</a> <span class="hint">new nodes and public messages (needs your login)</span></div>
            <dl class="m2-stats" id="m2-stats"></dl>
        </div>
    </div>

    <div class="m2-row">
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Records</span><span class="hint">the mesh's farthest and busiest</span></div>
            <dl class="m2-rec" id="m2-rec"></dl>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Busiest relays</span><span class="hint">packets over their links</span></div>
            <div class="m2-list" id="m2-relays"></div>
        </div>
        <div class="m2-card m2-svg">
            <div class="m2-head"><span class="cap2">Signal against distance</span><span class="hint">nodes heard directly</span></div>
            <div id="m2-scatter"></div>
        </div>
    </div>

    <div class="m2-row">
        <div class="m2-card m2-svg" style="grid-column: span 2">
            <div class="m2-head"><span class="cap2">Week</span><span class="hint">nodes heard per hour, by weekday, last 4 weeks</span></div>
            <div id="m2-week"></div>
        </div>
        <div class="m2-card m2-svg">
            <div class="m2-head"><span class="cap2">New nodes</span><span class="hint">heard for the first time, per day, 30 days</span></div>
            <div id="m2-new"></div>
        </div>
    </div>

    <div class="m2-card">
        <div class="m2-head"><span class="cap2">All nodes</span><span class="hint" id="m2-count"></span></div>
        <div class="m2-tw wide"><table class="m2-table" id="m2-table"><thead><tr>
            <th data-sort="favorite" aria-label="Favourite">&#9733;</th><th data-sort="name">Node</th><th data-sort="role">Role</th><th data-sort="hw">Hardware</th>
            <th data-sort="min_hops">Hops</th><th data-sort="distance_m">Distance</th><th data-sort="battery">Battery</th><th data-sort="voltage">Volt</th>
            <th data-sort="ch_util">Channel</th><th data-sort="temp">Temp</th><th data-sort="rssi">Signal</th><th data-sort="age_s">Heard</th>
        </tr></thead><tbody></tbody></table></div>
    </div>

    <p class="m2-about">Everything here is heard, never asked for: BlueWatch sends nothing to draw this page. Links come from relays (a Meshtastic packet names the last byte of the node that passed it on), from MeshCore flood paths (each repeater adds a byte of its key) and from the neighbour lists Meshtastic nodes send. A MeshCore path byte is only tied to a repeater when one known repeater fits. Meshtastic packets that came over the internet (MQTT) are left out. Coverage is drawn from nodes heard directly that give out a position; a trail is kept when a node says it moved 50 m or more. Map tiles from OpenStreetMap; ideas from MeshMonitor, OverMesh, MeshDash, meshcore-gui, groundcontrol and meshinfo (see CREDITS.md).</p>
</div>

<script>
(function () {
    'use strict';
    var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    var REDUCED = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
    var $ = function (id) { return document.getElementById(id); };
    var data = null, sel = null, route = null, view = 'map', net = '', layers = {links: true, labels: true, favs: false, cover: false, trails: false}, sortKey = 'age_s', sortDir = 1;
    var NETS = {meshtastic: ['MT', '--k2'], meshcore: ['MC', '--k4']};
    var css = function (v, fb) { var s = getComputedStyle(document.documentElement).getPropertyValue(v).trim(); return s || fb; };
    var nodeBy = {};

    function ago(s) { if (s == null) return '–'; if (s < 60) return 'now'; if (s < 3600) return Math.round(s / 60) + ' min'; if (s < 86400) return Math.round(s / 3600) + ' h'; return Math.round(s / 86400) + ' d'; }
    function dist(m) { if (m == null) return '–'; return m < 1000 ? m + ' m' : (m / 1000).toFixed(m < 10000 ? 1 : 0) + ' km'; }
    function label(n) { return n.name || n.short_name || n.node; }
    function levelA(age) { return age == null ? 0.2 : age < 600 ? 1 : age < 3600 ? 0.62 : age < 21600 ? 0.42 : 0.2; }
    function shown(n) { return (!net || n.network === net) && (!layers.favs || n.favorite); }

    // ---------------- demo ----------------
    function demo() {
        var C = [69.6492, 18.9553], now = Date.now(), iso = function (s) { return new Date(now - s * 1000).toISOString(); };
        var list = [
            ['meshcore', 'a1b2c3d4e5f60708', 'Tromsdalstind RPT', 'repeater', 0.035, -0.01, 0, 120, null],
            ['meshcore', 'b2c3d4e5f6070819', 'Fløya Repeater', 'repeater', 0.012, 0.03, 0, 40, null],
            ['meshcore', 'c3d4e5f60718293a', 'Kvaløya Ridge', 'repeater', -0.02, -0.16, 1, 600, null],
            ['meshcore', 'd4e5f6071829304b', 'Hiker-07', 'companion', 0.05, 0.09, 2, 1500, null],
            ['meshcore', 'e5f607182930415c', 'Kystvakt', 'companion', -0.06, 0.05, 1, 300, null],
            ['meshcore', 'f60718293041526d', 'Harbour Room', 'room server', -0.008, 0.012, 0, 900, null],
            ['meshcore', '0718293041526374', 'Ringvassøy RPT', 'repeater', 0.17, -0.21, 2, 2400, null],
            ['meshtastic', '!a1b2c3d4', 'Nordlys Base', 'router', 0.02, -0.04, 0, 60, 'Station G2'],
            ['meshtastic', '!b2c3d4e5', 'Fjellrev', 'client', 0.07, 0.02, 1, 200, 'T-Beam'],
            ['meshtastic', '!c3d4e5f6', 'Solar Node 2', 'router (late)', -0.04, -0.09, 1, 700, 'RAK4631'],
            ['meshtastic', '!d4e5f607', 'Boat 12', 'client', -0.11, 0.13, 3, 4000, 'Heltec V3'],
            ['meshtastic', '!e5f60718', 'Skihytta', 'client', 0.1, -0.12, 2, 200000, 'T-Echo'],
            ['meshtastic', '!f6071829', 'Tracker 4', 'tracker', null, null, 4, 5200, 'Heltec V3'],
            ['meshcore', '18293041526374a5', 'Sensor Laksvatn', 'sensor', null, null, 3, 260000, null]
        ];
        var nodes = list.map(function (r, i) {
            var lat = r[4] == null ? null : C[0] + r[4], lon = r[5] == null ? null : C[1] + r[5];
            var n = {network: r[0], node: r[1], key: r[0] + '|' + r[1], name: r[2], role: r[3], lat: lat, lon: lon, hw: r[8], min_hops: r[6], hops: r[6],
                age_s: r[7], last_seen: iso(r[7]), first_seen: iso(86400 * (3 + i)), packets: 20 + i * 13, rssi: -70 - i * 4, snr: 9 - i, best_rssi: -60 - i * 3,
                kind: /repeater|router/.test(r[3]) ? 'repeater' : /companion|client/.test(r[3]) ? 'companion' : 'other', favorite: i === 0 || i === 9, cold: r[7] > 86400, solar: i === 9};
            if (r[0] === 'meshtastic') { n.battery = [101, 74, 88, 41, 96, 23][i - 7] || 60; n.voltage = n.battery > 100 ? 5.1 : 3.4 + n.battery / 160; n.ch_util = 4 + i * 1.7; n.air_util = 0.4 + i / 9; n.temp = i === 9 ? 3.5 : null; n.telemetry_at = iso(600); }
            if (lat != null) { var dy = (lat - C[0]) * 111320, dx = (lon - C[1]) * 111320 * Math.cos(C[0] * Math.PI / 180); n.distance_m = Math.round(Math.hypot(dx, dy)); n.bearing = Math.round((Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360); }
            return n;
        });
        var K = function (i) { return nodes[i].key; }, L = function (a, b, p, age) { return {network: nodes[a === 'me' ? b : a].network, a: a === 'me' ? 'me' : K(a), b: K(b), packets: p, age_s: age, snr: 5}; };
        var links = [L('me', 0, 80, 100), L('me', 1, 45, 50), L('me', 5, 12, 900), L(0, 2, 30, 700), L(1, 3, 14, 1500), L(0, 4, 9, 300), L(2, 6, 6, 2500),
            L('me', 7, 70, 60), L(7, 8, 22, 200), L(7, 9, 25, 700), L(9, 10, 4, 4000), L(9, 11, 2, 200000), L(1, 4, 5, 400)];
        var hops = {meshtastic: [1, 2, 1, 1, 1, 0, 0, 0, 0], meshcore: [3, 2, 1, 1, 0, 0, 0, 0, 0]};
        var step = function (i) { return {hash: i == null ? null : nodes[i].node.slice(0, 2), key: i == null ? null : K(i)}; };
        var routes = [
            {id: 9, ts: iso(300), sender: 'Hiker-07', channel: 'Public', text: 'Repeater on the ridge is up again', hops: 2, steps: [{hash: null, key: K(3)}, step(1), step(0), {hash: null, key: 'me'}]},
            {id: 8, ts: iso(620), sender: 'Kystvakt', channel: '#norway', text: 'Test from the harbour', hops: 1, steps: [{hash: null, key: K(4)}, step(0), {hash: null, key: 'me'}]},
            {id: 7, ts: iso(2600), sender: 'Fiskebåt', channel: 'Public', text: 'Anyone out by Ringvassøy?', hops: 3, steps: [{hash: null, key: null}, step(6), step(2), {hash: '9f', key: null}, {hash: null, key: 'me'}]}
        ];
        nodes[10].moving = true; nodes[3].moving = true;
        var tr = function (i, dl) { var n = nodes[i]; return dl.map(function (d, j) { return [n.lat - d[0], n.lon - d[1], iso((dl.length - j) * 3600)]; }).concat([[n.lat, n.lon, iso(60)]]); };
        var trails = {}; trails[K(10)] = tr(10, [[0.06, -0.09], [0.045, -0.06], [0.03, -0.04], [0.012, -0.015]]); trails[K(3)] = tr(3, [[-0.03, 0.02], [-0.018, 0.012], [-0.007, 0.004]]);
        var week = {all: [], meshtastic: [], meshcore: []};
        for (var d = 0; d < 7; d++) { ['all', 'meshtastic', 'meshcore'].forEach(function (k) { week[k].push([]); });
            for (var hh = 0; hh < 24; hh++) { var base = 3 + 4 * Math.max(0, Math.sin((hh - 6) / 24 * Math.PI * 2)) + (d >= 5 && hh > 9 && hh < 18 ? 3 : 0), mt = Math.round(base * 0.6 * 10) / 10, mc = Math.round(base * 0.8 * 10) / 10;
                week.meshtastic[d].push(mt); week.meshcore[d].push(mc); week.all[d].push(Math.round((mt + mc) * 10) / 10); } }
        var npd = {meshtastic: [], meshcore: []}; for (var q = 0; q < 30; q++) { npd.meshtastic.push([0, 1, 0, 0, 2, 0, 1][q % 7]); npd.meshcore.push([1, 0, 0, 3, 0, 1, 0][(q * 3) % 7]); }
        var rec = {farthest_direct: {key: K(0), distance_m: nodes[0].distance_m}, farthest: {key: K(6), distance_m: nodes[6].distance_m, hops: 2},
            longest_link: {a: K(2), b: K(6), distance_m: 19400, packets: 6}, longest_route: {id: 7, hops: 3, sender: 'Fiskebåt'}, most_links: {key: K(0), links: 4}};
        var records = {all: rec, meshcore: rec, meshtastic: {farthest_direct: {key: K(7), distance_m: nodes[7].distance_m}, farthest: {key: K(11), distance_m: nodes[11].distance_m, hops: 2}, longest_link: {a: K(9), b: K(11), distance_m: 7900, packets: 2}, most_links: {key: K(9), links: 3}}};
        var relays = [[0, 119, 4], [7, 117, 3], [1, 64, 3], [9, 31, 3], [2, 36, 2], [8, 22, 1]].map(function (r) { return {key: K(r[0]), network: nodes[r[0]].network, packets: r[1], partners: r[2]}; });
        var shape = []; for (var h = 0; h < 24; h++) shape.push(Math.round(55 + 30 * Math.sin((h - 9) / 24 * 2 * Math.PI)));
        return {here: {lat: C[0], lon: C[1], source: 'demo'}, nodes: nodes, links: links, routes: routes, hops: hops, unresolved_links: 2,
            solar: {'meshtastic|!c3d4e5f6': {days: 5, shape: shape}}, cold_hours: 24, own_name: 'BlueWatch Demo', alerts: {new: true, back: false},
            stats: {nodes: nodes.length, placed: 12, cold: 2, favorites: 2, links: links.length, moving: 2, mqtt_skipped: 37, with_telemetry: 6},
            trails: trails, week: week, new_per_day: npd, records: records, relays: relays};
    }
    function demoHistory(n) {
        var out = [], now = Date.now();
        for (var i = 7 * 24; i >= 0; i -= 1) {
            var t = new Date(now - i * 3600e3), h = t.getHours();
            var b = n.solar ? 55 + 30 * Math.sin((h - 9) / 24 * 2 * Math.PI) : Math.max(5, (n.battery || 60) + i / 12);
            out.push({ts: t.toISOString(), battery: n.battery > 100 ? 101 : Math.min(100, Math.round(b)), ch_util: 5 + 4 * Math.abs(Math.sin(i / 7))});
        }
        var hours = []; for (var h2 = 0; h2 < 24; h2++) hours.push(n.kind === 'repeater' ? 50 + (h2 * 7) % 11 : Math.max(0, Math.round(30 * Math.sin((h2 - 6) / 24 * Math.PI * 2) + (h2 > 7 && h2 < 23 ? 15 : 0))));
        return {history: out, hours: hours};
    }

    // ---------------- map ----------------
    var mapEl = $('m2-map'), tilesEl = $('m2-tiles'), cv = $('m2-canvas'), ctx = cv.getContext('2d');
    var Z = 12, cx = 0, cy = 0, W = 0, H = 0, dpr = 1, tiles = {}, fitted = false;
    function ws(z) { return 256 * Math.pow(2, z); }
    function proj(lat, lon, z) { var s = ws(z), r = Math.PI / 180, y = Math.log(Math.tan(Math.PI / 4 + lat * r / 2)); return [(lon + 180) / 360 * s, (1 - y / Math.PI) / 2 * s]; }
    function unproj(x, y, z) { var s = ws(z); return [Math.atan(Math.sinh(Math.PI * (1 - 2 * y / s))) * 180 / Math.PI, x / s * 360 - 180]; }
    function toScreen(lat, lon) { var p = proj(lat, lon, Z); return [p[0] - cx + W / 2, p[1] - cy + H / 2]; }
    function setCenter(lat, lon) { var p = proj(lat, lon, Z); cx = p[0]; cy = p[1]; }
    function size() {
        var r = mapEl.getBoundingClientRect(); W = r.width; H = r.height; dpr = window.devicePixelRatio || 1;
        cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    }
    function drawTiles() {
        var n = Math.pow(2, Z), want = {};
        var x0 = Math.floor((cx - W / 2) / 256), x1 = Math.floor((cx + W / 2) / 256), y0 = Math.max(0, Math.floor((cy - H / 2) / 256)), y1 = Math.min(n - 1, Math.floor((cy + H / 2) / 256));
        for (var tx = x0; tx <= x1; tx++) for (var ty = y0; ty <= y1; ty++) {
            var wx = ((tx % n) + n) % n, k = Z + '/' + tx + '/' + ty;
            want[k] = 1;
            var img = tiles[k];
            if (!img) {
                img = tiles[k] = document.createElement('img');
                img.alt = ''; img.decoding = 'async'; img.loading = 'eager';
                img.src = 'https://tile.openstreetmap.org/' + Z + '/' + wx + '/' + ty + '.png';
                tilesEl.appendChild(img);
            }
            img.style.transform = 'translate(' + Math.round(tx * 256 - cx + W / 2) + 'px,' + Math.round(ty * 256 - cy + H / 2) + 'px)';
        }
        Object.keys(tiles).forEach(function (k) { if (!want[k]) { tiles[k].remove(); delete tiles[k]; } });
    }
    function zoomAt(dz, sx, sy) {
        var nz = Math.max(3, Math.min(18, Z + dz));
        if (nz === Z) return;
        sx = sx == null ? W / 2 : sx; sy = sy == null ? H / 2 : sy;
        var ll = unproj(cx + sx - W / 2, cy + sy - H / 2, Z);
        Z = nz;
        var p = proj(ll[0], ll[1], Z); cx = p[0] - sx + W / 2; cy = p[1] - sy + H / 2;
        render();
    }
    function fit(rangeM) {
        var pts = (data.nodes || []).filter(function (n) { return n.lat != null && shown(n); }).map(function (n) { return [n.lat, n.lon]; });
        var here = data.here;
        if (here) pts.push([here.lat, here.lon]);
        if (!pts.length) return;
        var c = here ? [here.lat, here.lon] : [pts.reduce(function (a, p) { return a + p[0]; }, 0) / pts.length, pts.reduce(function (a, p) { return a + p[1]; }, 0) / pts.length];
        if (rangeM > 0 && here) {
            var mpp = rangeM * 2 / Math.min(W, H);   // metres per pixel wanted
            Z = Math.max(3, Math.min(17, Math.floor(Math.log2(156543.03 * Math.cos(c[0] * Math.PI / 180) / mpp))));
            setCenter(c[0], c[1]); return;
        }
        var lats = pts.map(function (p) { return p[0]; }), lons = pts.map(function (p) { return p[1]; });
        for (Z = 16; Z > 3; Z--) {
            var a = proj(Math.max.apply(null, lats), Math.min.apply(null, lons), Z), b = proj(Math.min.apply(null, lats), Math.max.apply(null, lons), Z);
            if (b[0] - a[0] < W - 80 && b[1] - a[1] < H - 80) break;
        }
        var m = proj((Math.max.apply(null, lats) + Math.min.apply(null, lats)) / 2, (Math.max.apply(null, lons) + Math.min.apply(null, lons)) / 2, Z);
        cx = m[0]; cy = m[1];
    }

    var marks = [];   // what was drawn, for clicks: {x, y, r, key | cluster}
    function nodeXY(key) {
        if (key === 'me') return data.here ? toScreen(data.here.lat, data.here.lon) : null;
        var n = nodeBy[key];
        return n && n.lat != null ? toScreen(n.lat, n.lon) : null;
    }
    function shapePath(c, kind, x, y, r) {
        c.beginPath();
        if (kind === 'repeater') { c.moveTo(x, y - r * 1.25); c.lineTo(x + r * 1.25, y); c.lineTo(x, y + r * 1.25); c.lineTo(x - r * 1.25, y); c.closePath(); }
        else if (kind === 'other') { c.rect(x - r, y - r, r * 2, r * 2); }
        else c.arc(x, y, r, 0, Math.PI * 2);
    }
    function coverage() {
        var sec = []; for (var i = 0; i < 16; i++) sec.push(0);
        (data.nodes || []).forEach(function (n) {
            if (n.min_hops !== 0 || n.distance_m == null || n.bearing == null || !shown(n)) return;
            var i = Math.floor(((n.bearing + 11.25) % 360) / 22.5);
            sec[i] = Math.max(sec[i], n.distance_m);
        });
        return sec;
    }
    function drawMap(t) {
        if (!data) return;
        var c = ctx; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
        var fg = css('--text-primary', '#eaf6fa'), acc = css('--ui-accent', '#22d3ee'), bg = css('--ui-card', '#0d1117'), mut = css('--text-secondary', '#7fa8b8');
        var col = function (n) { return css(NETS[n.network] ? NETS[n.network][1] : '--k1', fg); };
        marks = [];
        // coverage: per 22.5° sector, the farthest node heard directly
        if (layers.cover && data.here) {
            var sec = coverage(), hc = toScreen(data.here.lat, data.here.lon), mpp = 156543.03392 * Math.cos(data.here.lat * Math.PI / 180) / Math.pow(2, Z);
            c.fillStyle = acc; c.strokeStyle = acc; c.lineWidth = 1;
            sec.forEach(function (m, i) {
                if (!m) return;
                var r = m / mpp, a0 = (i * 22.5 - 11.25 - 90) * Math.PI / 180, a1 = a0 + 22.5 * Math.PI / 180;
                c.beginPath(); c.moveTo(hc[0], hc[1]); c.arc(hc[0], hc[1], r, a0, a1); c.closePath();
                c.globalAlpha = 0.2; c.fill(); c.globalAlpha = 0.8; c.stroke();
            });
            c.globalAlpha = 1;
        }
        // trails: where moving nodes have been
        if (layers.trails && data.trails) {
            Object.keys(data.trails).forEach(function (k) {
                var n = nodeBy[k]; if (!n || !shown(n)) return;
                var pts = data.trails[k].map(function (p) { return toScreen(p[0], p[1]); });
                c.strokeStyle = col(n); c.lineWidth = k === sel ? 2.5 : 1.6; c.globalAlpha = k === sel ? 0.95 : 0.6; c.setLineDash([2, 3]);
                c.beginPath(); pts.forEach(function (p, i) { i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1]); }); c.stroke(); c.setLineDash([]);
                pts.forEach(function (p, i) { if (i === pts.length - 1) return; c.globalAlpha = 0.25 + 0.5 * i / pts.length; c.fillStyle = col(n); c.beginPath(); c.arc(p[0], p[1], 2, 0, Math.PI * 2); c.fill(); });
            });
            c.globalAlpha = 1;
        }
        // links
        if (layers.links) {
            (data.links || []).forEach(function (l) {
                var na = l.a === 'me' ? null : nodeBy[l.a], nb = nodeBy[l.b];
                if ((na && !shown(na)) || (nb && !shown(nb))) return;
                var a = nodeXY(l.a), b = nodeXY(l.b);
                if (!a || !b) return;
                c.globalAlpha = 0.25 + 0.5 * levelA(l.age_s);
                c.strokeStyle = css(NETS[l.network] ? NETS[l.network][1] : '--k1', fg);
                c.lineWidth = Math.min(5, 0.8 + Math.log2(1 + (l.packets || 1)) * 0.55);
                c.setLineDash(l.a === 'me' || l.b === 'me' ? [] : [4, 4]);
                c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke();
            });
            c.setLineDash([]); c.globalAlpha = 1;
        }
        // route
        if (route) {
            var pts = route.steps.map(function (s) { return s.key ? nodeXY(s.key) : null; }).filter(Boolean);
            if (pts.length > 1) {
                c.strokeStyle = acc; c.lineWidth = 3.5; c.lineCap = 'round';
                c.setLineDash([10, 8]); c.lineDashOffset = REDUCED ? 0 : -((t || 0) / 40) % 18;
                c.beginPath(); pts.forEach(function (p, i) { i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1]); }); c.stroke();
                c.setLineDash([]);
                pts.forEach(function (p, i) {
                    c.fillStyle = acc; c.beginPath(); c.arc(p[0], p[1], 8, 0, Math.PI * 2); c.fill();
                    c.fillStyle = bg; c.font = '700 9px ui-monospace,monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(i + 1), p[0], p[1] + 0.5);
                });
            }
        }
        // nodes, clustered when they crowd
        var placed = (data.nodes || []).filter(function (n) { return n.lat != null && shown(n); }).map(function (n) { var p = toScreen(n.lat, n.lon); return {n: n, x: p[0], y: p[1]}; })
            .filter(function (p) { return p.x > -40 && p.y > -40 && p.x < W + 40 && p.y < H + 40; });
        var cells = {}, groups = [];
        placed.forEach(function (p) {
            if (Z >= 14 || (sel && p.n.key === sel)) { groups.push([p]); return; }
            var k = Math.floor(p.x / 34) + ':' + Math.floor(p.y / 34);
            if (!cells[k]) { cells[k] = []; groups.push(cells[k]); }
            cells[k].push(p);
        });
        var placedLabels = [];
        groups.forEach(function (g) {
            if (g.length > 1) {
                var x = g.reduce(function (a, p) { return a + p.x; }, 0) / g.length, y = g.reduce(function (a, p) { return a + p.y; }, 0) / g.length, r = 9 + Math.min(8, g.length);
                c.globalAlpha = 0.92; c.fillStyle = bg; c.strokeStyle = fg; c.lineWidth = 1.5;
                c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill(); c.stroke(); c.globalAlpha = 1;
                c.fillStyle = fg; c.font = '700 10px ui-monospace,monospace'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(g.length), x, y + 0.5);
                marks.push({x: x, y: y, r: r + 3, cluster: g});
                return;
            }
            var p = g[0], n = p.n, a = levelA(n.age_s), r = n.kind === 'repeater' ? 6 : 5.5;
            c.globalAlpha = a; c.fillStyle = n.cold ? bg : col(n); c.strokeStyle = col(n); c.lineWidth = 1.6;
            shapePath(c, n.kind, p.x, p.y, r); c.fill(); c.stroke();
            if (n.favorite) { c.globalAlpha = Math.max(0.5, a); c.strokeStyle = css('--k3', fg); c.lineWidth = 1.2; c.beginPath(); c.arc(p.x, p.y, r + 4, 0, Math.PI * 2); c.stroke(); }
            if (n.key === sel) { c.globalAlpha = 1; c.strokeStyle = acc; c.lineWidth = 2; c.beginPath(); c.arc(p.x, p.y, r + 7, 0, Math.PI * 2); c.stroke(); }
            c.globalAlpha = 1;
            marks.push({x: p.x, y: p.y, r: 11, key: n.key});
            if (layers.labels || n.key === sel) {
                var txt = label(n); c.font = '10px ui-monospace,monospace';
                var w = c.measureText(txt).width, lx = p.x + 10, ly = p.y + 3;
                if (lx + w > W - 4) lx = p.x - 10 - w;
                for (var tries = 0; tries < 4 && placedLabels.some(function (b) { return lx < b[0] + b[2] && lx + w > b[0] && ly - 9 < b[1] + 2 && ly + 2 > b[1] - 9; }); tries++) ly += 11;
                placedLabels.push([lx, ly, w]);
                c.globalAlpha = Math.max(0.45, a); c.fillStyle = bg; c.fillRect(lx - 2, ly - 9, w + 4, 12);
                c.fillStyle = n.key === sel ? acc : fg; c.textAlign = 'left'; c.textBaseline = 'alphabetic'; c.fillText(txt, lx, ly); c.globalAlpha = 1;
            }
        });
        // here
        if (data.here) {
            var h = toScreen(data.here.lat, data.here.lon), pulse = REDUCED ? 0 : ((t || 0) % 2400) / 2400;
            c.strokeStyle = acc; c.globalAlpha = 0.7 * (1 - pulse); c.lineWidth = 1.5; c.beginPath(); c.arc(h[0], h[1], 7 + pulse * 16, 0, Math.PI * 2); c.stroke();
            c.globalAlpha = 1; c.fillStyle = acc; c.beginPath(); c.arc(h[0], h[1], 4.5, 0, Math.PI * 2); c.fill();
            c.strokeStyle = bg; c.lineWidth = 1.5; c.stroke();
        }
    }
    function render() { if (!W) size(); drawTiles(); drawMap(performance.now()); }

    // drag, wheel, pinch
    var pointers = {}, dragFrom = null, moved = 0, pinch0 = null;
    mapEl.addEventListener('pointerdown', function (e) {
        pointers[e.pointerId] = [e.clientX, e.clientY]; mapEl.setPointerCapture(e.pointerId);
        dragFrom = [e.clientX, e.clientY, cx, cy]; moved = 0; mapEl.classList.add('drag');
        var ids = Object.keys(pointers);
        if (ids.length === 2) { var a = pointers[ids[0]], b = pointers[ids[1]]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); }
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
        var dx = e.clientX - dragFrom[0], dy = e.clientY - dragFrom[1];
        moved = Math.max(moved, Math.abs(dx) + Math.abs(dy));
        cx = dragFrom[2] - dx; cy = dragFrom[3] - dy; render();
    });
    function up(e) {
        var wasClick = dragFrom && moved < 5 && Object.keys(pointers).length === 1;
        delete pointers[e.pointerId];
        if (!Object.keys(pointers).length) { dragFrom = null; pinch0 = null; mapEl.classList.remove('drag'); }
        if (wasClick) {
            var r = mapEl.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, best = null, bd = 1e9;
            marks.forEach(function (m) { var d = Math.hypot(m.x - x, m.y - y); if (d < m.r && d < bd) { bd = d; best = m; } });
            if (best && best.cluster) zoomAt(2, best.x, best.y);
            else if (best) select(best.key, false);
        }
    }
    mapEl.addEventListener('pointerup', up);
    mapEl.addEventListener('pointercancel', up);
    mapEl.addEventListener('wheel', function (e) { e.preventDefault(); var r = mapEl.getBoundingClientRect(); zoomAt(e.deltaY < 0 ? 1 : -1, e.clientX - r.left, e.clientY - r.top); }, {passive: false});
    mapEl.addEventListener('dblclick', function (e) { var r = mapEl.getBoundingClientRect(); zoomAt(1, e.clientX - r.left, e.clientY - r.top); });
    mapEl.addEventListener('keydown', function (e) {
        var step = {ArrowLeft: [-80, 0], ArrowRight: [80, 0], ArrowUp: [0, -80], ArrowDown: [0, 80]}[e.key];
        if (step) { cx += step[0]; cy += step[1]; render(); e.preventDefault(); }
        else if (e.key === '+' || e.key === '=') zoomAt(1); else if (e.key === '-') zoomAt(-1);
    });
    $('m2-zoom').addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { if (view === 'graph') return; zoomAt(+b.dataset.z); } });

    // ---------------- network graph ----------------
    var gcv = $('m2-graph'), gctx = gcv.getContext('2d'), gnodes = [], gedges = [], gIndex = {}, gHeat = 0;
    function buildGraph() {
        var keep = (data.nodes || []).filter(shown).slice().sort(function (a, b) { return (a.age_s || 1e12) - (b.age_s || 1e12); }).slice(0, 180);
        var old = gIndex; gIndex = {}; gnodes = [];
        var add = function (key, n) { var o = old[key]; var g = {key: key, n: n, x: o ? o.x : (Math.random() - 0.5) * 300, y: o ? o.y : (Math.random() - 0.5) * 300, vx: 0, vy: 0}; gIndex[key] = g; gnodes.push(g); };
        add('me', null);
        keep.forEach(function (n) { add(n.key, n); });
        gedges = (data.links || []).filter(function (l) { return gIndex[l.a] && gIndex[l.b]; });
        gHeat = 1;
    }
    function stepGraph() {
        if (gHeat < 0.02) return;
        var k = 60;
        for (var i = 0; i < gnodes.length; i++) { var a = gnodes[i];
            for (var j = i + 1; j < gnodes.length; j++) { var b = gnodes[j], dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy + 0.01, f = k * k / d2;
                if (d2 > 250000) continue;
                a.vx += dx * f * 0.02; a.vy += dy * f * 0.02; b.vx -= dx * f * 0.02; b.vy -= dy * f * 0.02; } }
        gedges.forEach(function (e) { var a = gIndex[e.a], b = gIndex[e.b], dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) || 1, f = (d - k) / d * 0.06;
            a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f; });
        gnodes.forEach(function (g) { if (g.key === 'me') { g.x = 0; g.y = 0; g.vx = g.vy = 0; return; }
            g.vx -= g.x * 0.003; g.vy -= g.y * 0.003; g.x += Math.max(-20, Math.min(20, g.vx)) * gHeat; g.y += Math.max(-20, Math.min(20, g.vy)) * gHeat; g.vx *= 0.6; g.vy *= 0.6; });
        gHeat *= 0.985;
    }
    var gScale = 1, gMarks = [];
    function drawGraph() {
        var r = gcv.getBoundingClientRect(), w = r.width, h = r.height, d = window.devicePixelRatio || 1;
        if (gcv.width !== Math.round(w * d)) { gcv.width = Math.round(w * d); gcv.height = Math.round(h * d); }
        var c = gctx; c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, w, h);
        var maxR = 10; gnodes.forEach(function (g) { maxR = Math.max(maxR, Math.abs(g.x), Math.abs(g.y)); });
        var target = Math.min(w, h) / 2 / (maxR + 40); gScale += (target - gScale) * 0.1;
        var X = function (g) { return w / 2 + g.x * gScale; }, Y = function (g) { return h / 2 + g.y * gScale; };
        var fg = css('--text-primary', '#eaf6fa'), bg = css('--ui-card', '#0d1117'), acc = css('--ui-accent', '#22d3ee');
        gedges.forEach(function (e) { var a = gIndex[e.a], b = gIndex[e.b];
            c.globalAlpha = 0.2 + 0.5 * levelA(e.age_s); c.strokeStyle = css(NETS[e.network] ? NETS[e.network][1] : '--k1', fg);
            c.lineWidth = Math.min(5, 0.8 + Math.log2(1 + (e.packets || 1)) * 0.55); c.beginPath(); c.moveTo(X(a), Y(a)); c.lineTo(X(b), Y(b)); c.stroke(); });
        c.globalAlpha = 1; gMarks = [];
        gnodes.forEach(function (g) {
            var x = X(g), y = Y(g);
            if (g.key === 'me') { c.fillStyle = acc; c.beginPath(); c.arc(x, y, 6, 0, Math.PI * 2); c.fill(); c.fillStyle = fg; c.font = '700 10px ui-monospace,monospace'; c.textAlign = 'center'; c.fillText(data.own_name || 'You', x, y - 12); return; }
            var n = g.n, cl = css(NETS[n.network] ? NETS[n.network][1] : '--k1', fg), a = levelA(n.age_s);
            c.globalAlpha = a; c.fillStyle = n.cold ? bg : cl; c.strokeStyle = cl; c.lineWidth = 1.5; shapePath(c, n.kind, x, y, 5); c.fill(); c.stroke();
            if (g.key === sel) { c.globalAlpha = 1; c.strokeStyle = acc; c.lineWidth = 2; c.beginPath(); c.arc(x, y, 11, 0, Math.PI * 2); c.stroke(); }
            if (layers.labels || g.key === sel) { c.globalAlpha = Math.max(0.5, a); c.fillStyle = g.key === sel ? acc : fg; c.font = '10px ui-monospace,monospace'; c.textAlign = 'left'; c.fillText(label(n), x + 8, y + 3); }
            c.globalAlpha = 1; gMarks.push({x: x, y: y, key: g.key});
        });
    }
    gcv.addEventListener('click', function (e) {
        var r = gcv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, best = null, bd = 14;
        gMarks.forEach(function (m) { var d = Math.hypot(m.x - x, m.y - y); if (d < bd) { bd = d; best = m; } });
        if (best && best.key !== 'me') select(best.key, false);
    });

    // ---------------- animation ----------------
    var visible = true, raf = 0;
    function loop(t) {
        raf = 0;
        if (!visible || document.hidden || !data) return;
        if (view === 'map') drawMap(t); else { stepGraph(); drawGraph(); }
        if (!REDUCED || (view === 'graph' && gHeat > 0.02)) raf = requestAnimationFrame(loop);
    }
    function kick() { if (!raf) raf = requestAnimationFrame(loop); }
    if ('IntersectionObserver' in window) new IntersectionObserver(function (en) { visible = en[0].isIntersecting; kick(); }).observe($('m2-stage'));
    document.addEventListener('visibilitychange', kick);
    window.addEventListener('resize', function () { size(); render(); if (data) { renderHops(); renderScatter(); renderWeek(); renderNew(); } kick(); });

    // ---------------- panels ----------------
    function select(key, center) {
        sel = key; var n = nodeBy[key];
        if (n && center && n.lat != null && view === 'map') { setCenter(n.lat, n.lon); }
        render(); renderSel(); renderTable(); renderScatter(); kick();
        if (center && n && n.lat != null && view === 'map') $('m2-mapcard').scrollIntoView({behavior: REDUCED ? 'auto' : 'smooth', block: 'nearest'});
    }
    function kv(rows) { return '<dl class="m2-kv">' + rows.filter(function (r) { return r[1] != null && r[1] !== ''; }).map(function (r) { return '<dt>' + r[0] + '</dt><dd>' + r[1] + '</dd>'; }).join('') + '</dl>'; }
    function lineChart(pts, field, lo, hi, unit, k) {
        var W2 = 300, H2 = 70, P = pts.filter(function (p) { return p[field] != null; });
        if (P.length < 2) return '';
        var t0 = Date.parse(P[0].ts), t1 = Date.parse(P[P.length - 1].ts) || t0 + 1, X = function (p) { return (Date.parse(p.ts) - t0) / Math.max(1, t1 - t0) * (W2 - 4) + 2; },
            Y = function (v) { return H2 - 4 - (Math.min(hi, Math.max(lo, v)) - lo) / (hi - lo) * (H2 - 10); };
        var d = P.map(function (p, i) { return (i ? 'L' : 'M') + X(p).toFixed(1) + ' ' + Y(p[field]).toFixed(1); }).join('');
        return '<svg viewBox="0 0 ' + W2 + ' ' + H2 + '" preserveAspectRatio="none" role="img" aria-label="' + field + ' over 7 days"><path d="' + d + '" fill="none" stroke="var(' + k + ')" stroke-width="1.5" vector-effect="non-scaling-stroke"/>' +
            '<text x="4" y="10" font-size="9" fill="var(--text-secondary)" font-family="ui-monospace,monospace">' + hi + unit + '</text><text x="4" y="' + (H2 - 4) + '" font-size="9" fill="var(--text-secondary)" font-family="ui-monospace,monospace">' + lo + unit + '</text></svg>';
    }
    function renderSel() {
        var box = $('m2-sel'), n = nodeBy[sel];
        if (!n) { box.innerHTML = '<span class="hint">Click a node on the map, in the graph or in the table for its details. Click a message under Routes to see its way through the repeaters.</span>'; return; }
        var tg = NETS[n.network] || ['?', '--k1'], links = (data.links || []).filter(function (l) { return l.a === n.key || l.b === n.key; });
        var nb = links.map(function (l) { var o = l.a === n.key ? l.b : l.a; return o === 'me' ? (data.own_name || 'You') : (nodeBy[o] ? label(nodeBy[o]) : o.split('|')[1]); });
        var bat = n.battery == null ? null : n.battery > 100 ? 'outside power' : Math.round(n.battery) + ' %';
        var solar = data.solar && data.solar[n.key];
        box.innerHTML = '<h3><span class="tag" style="--nc:var(' + tg[1] + ')">' + tg[0] + '</span>' + esc(label(n)) +
            '<button type="button" class="star' + (n.favorite ? ' on' : '') + '" data-fav="' + esc(n.key) + '" aria-label="Favourite" aria-pressed="' + !!n.favorite + '">' + (n.favorite ? '&#9733;' : '&#9734;') + '</button></h3>' +
            '<div class="sub">' + esc(n.role || 'node') + (n.hw ? ' · ' + esc(n.hw) : '') + (n.cold ? '<span class="badge">cold</span>' : '') + (solar ? '<span class="badge">solar</span>' : '') + (n.moving ? '<span class="badge">moving</span>' : '') + '</div>' +
            kv([['Heard', ago(n.age_s) + (n.age_s != null && n.age_s >= 60 ? ' ago' : '')], ['Distance', n.distance_m != null ? dist(n.distance_m) + (n.bearing != null ? ' · ' + Math.round(n.bearing) + '°' : '') : null],
                ['Hops', n.min_hops != null ? (n.min_hops === 0 ? 'direct' : n.min_hops) : null], ['Signal', n.rssi != null ? Math.round(n.rssi) + ' dBm' + (n.snr != null ? ' · SNR ' + n.snr : '') : null],
                ['Battery', bat], ['Voltage', n.voltage != null ? n.voltage.toFixed(2) + ' V' : null], ['Channel', n.ch_util != null ? n.ch_util.toFixed(1) + ' % busy' : null],
                ['Own airtime', n.air_util != null ? n.air_util.toFixed(1) + ' %' : null], ['Temperature', n.temp != null ? n.temp.toFixed(1) + ' °C' : null],
                ['Humidity', n.humidity != null ? Math.round(n.humidity) + ' %' : null], ['Packets', n.packets], ['Links', nb.length ? esc(nb.slice(0, 8).join(', ')) + (nb.length > 8 ? ' +' + (nb.length - 8) : '') : null],
                ['Node id', esc(n.node)], ['Map', n.lat != null ? '<a href="https://www.openstreetmap.org/?mlat=' + n.lat + '&mlon=' + n.lon + '#map=14/' + n.lat + '/' + n.lon + '" target="_blank" rel="noopener" style="color:inherit">OpenStreetMap</a>' : 'gives no position']]) +
            '<div id="m2-hist"></div>';
        {
            var p = DEMO ? Promise.resolve(demoHistory(n)) : fetch('/api/mesh2/node?network=' + encodeURIComponent(n.network) + '&node=' + encodeURIComponent(n.node)).then(function (r) { return r.json(); });
            p.then(function (h) {
                if (sel !== n.key) return;
                var hist = h.history || [], el = $('m2-hist');
                if (!el) return;
                el.innerHTML = hoursChart(h.hours) + (lineChart(hist, 'battery', 0, 100, '%', '--k3') ? '<div class="m2-chart"><div class="t">Battery · 7 days</div>' + lineChart(hist, 'battery', 0, 100, '%', '--k3') + '</div>' : '') +
                    (lineChart(hist, 'ch_util', 0, 50, '%', '--k5') ? '<div class="m2-chart"><div class="t">Channel busy · 7 days</div>' + lineChart(hist, 'ch_util', 0, 50, '%', '--k5') + '</div>' : '') +
                    (solar ? '<div class="m2-chart"><div class="t">Solar day · battery by hour</div>' + lineChart(solar.shape.map(function (v, i) { return {ts: new Date(2000, 0, 1, i).toISOString(), b: v}; }), 'b', 0, 100, '%', '--k3') + '</div>' : '');
            }).catch(function () {});
        }
    }
    function hoursChart(hrs) {
        if (!hrs || !hrs.some(function (v) { return v > 0; })) return '';
        var max = Math.max.apply(null, hrs) || 1, W2 = 300, H2 = 56, bw = W2 / 24, out = '';
        hrs.forEach(function (v, i) {
            var h = v / max * (H2 - 14);
            out += '<rect x="' + (i * bw + 1).toFixed(1) + '" y="' + (H2 - 11 - h).toFixed(1) + '" width="' + (bw - 2).toFixed(1) + '" height="' + h.toFixed(1) + '" fill="var(--ui-accent)"><title>' + String(i).padStart(2, '0') + ':00 · ' + v + ' min heard a day</title></rect>';
            if (i % 6 === 0) out += '<text x="' + (i * bw + 1) + '" y="' + (H2 - 1) + '" font-size="8" fill="var(--text-secondary)" font-family="ui-monospace,monospace">' + String(i).padStart(2, '0') + '</text>';
        });
        return '<div class="m2-chart"><div class="t">When it is heard · 7 days</div><svg viewBox="0 0 ' + W2 + ' ' + H2 + '" preserveAspectRatio="none" style="height:56px" role="img" aria-label="Minutes heard by hour of day">' + out + '</svg></div>';
    }
    $('m2-sel').addEventListener('click', function (e) { var b = e.target.closest('[data-fav]'); if (b) toggleFav(b.dataset.fav); });
    function toggleFav(key) {
        var n = nodeBy[key]; if (!n) return;
        n.favorite = !n.favorite;
        if (!DEMO) fetch('/api/mesh2/favorite', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({key: key, on: n.favorite})}).catch(function () {});
        renderSel(); renderTable(); render(); kick();
    }

    function renderHops() {
        var H = data.hops || {}, mt = H.meshtastic || [], mc = H.meshcore || [], max = 1, W2 = Math.max(260, Math.round($('m2-hops').clientWidth || 360)), H2 = 140;
        for (var i = 0; i < 9; i++) max = Math.max(max, (mt[i] || 0), (mc[i] || 0));
        var bw = (W2 - 20) / 9, out = '';
        for (i = 0; i < 9; i++) {
            [['meshtastic', mt[i] || 0, 0], ['meshcore', mc[i] || 0, 1]].forEach(function (s) {
                if (net && net !== s[0]) return;
                var h = s[1] / max * (H2 - 34), x = 10 + i * bw + 3 + s[2] * (bw - 6) / 2, w = (bw - 8) / 2;
                out += '<rect x="' + x.toFixed(1) + '" y="' + (H2 - 18 - h).toFixed(1) + '" width="' + w.toFixed(1) + '" height="' + Math.max(0, h).toFixed(1) + '" class="bar-' + s[0] + '" fill="var(' + NETS[s[0]][1] + ')"><title>' + s[1] + ' ' + (s[0] === 'meshcore' ? 'MeshCore' : 'Meshtastic') + ' nodes, ' + (i === 8 ? 'hops unknown' : i === 0 ? 'heard directly' : i + ' hops') + '</title></rect>';
                if (s[1]) out += '<text x="' + (x + w / 2).toFixed(1) + '" y="' + (H2 - 21 - h).toFixed(1) + '" font-size="8" text-anchor="middle" fill="var(--text-secondary)" font-family="ui-monospace,monospace">' + s[1] + '</text>';
            });
            out += '<text x="' + (10 + i * bw + bw / 2).toFixed(1) + '" y="' + (H2 - 5) + '" font-size="9" text-anchor="middle" fill="var(--text-secondary)" font-family="ui-monospace,monospace">' + (i === 8 ? '?' : i === 0 ? 'direct' : i) + '</text>';
        }
        $('m2-hops').innerHTML = '<svg viewBox="0 0 ' + W2 + ' ' + H2 + '" role="img" aria-label="Nodes by number of hops">' + out + '</svg>' +
            '<div class="m2-legend" style="position:static;background:none;padding:0"><span><i style="background:var(--k2)"></i>Meshtastic</span><span><i class="key-mc" style="background:var(--k4)"></i>MeshCore</span></div>';
    }
    function item(n, right) {
        var tg = NETS[n.network] || ['?', '--k1'];
        return '<div class="it' + (n.key === sel ? ' on' : '') + '" data-key="' + esc(n.key) + '" tabindex="0"><span class="tag" style="--nc:var(' + tg[1] + ')">' + tg[0] + '</span><span class="nm">' + esc(label(n)) + '</span>' + right + '</div>';
    }
    function renderPower() {
        var list = (data.nodes || []).filter(function (n) { return n.battery != null && shown(n); }).sort(function (a, b) { return a.battery - b.battery; });
        $('m2-power').innerHTML = list.length ? list.map(function (n) {
            var b = n.battery > 100 ? 100 : n.battery, solar = data.solar && data.solar[n.key];
            return item(n, (solar ? '<span class="badge">solar</span>' : '') + '<span class="v"><span class="m2-bar" style="--kc:var(' + (b < 25 ? '--k4' : '--k3') + ')"><b style="width:' + b + '%"></b></span>' + (n.battery > 100 ? 'plugged' : Math.round(n.battery) + ' %') + (n.voltage != null ? ' · ' + n.voltage.toFixed(2) + ' V' : '') + '</span>');
        }).join('') : '<div class="hint">No node has sent its battery yet. Meshtastic nodes send it every 30 min or so; MeshCore nodes do not.</div>';
    }
    function renderCold() {
        var list = (data.nodes || []).filter(function (n) { return n.cold && shown(n); }).sort(function (a, b) { return a.age_s - b.age_s; });
        $('m2-cold-h').textContent = 'not heard for ' + (data.cold_hours || 24) + ' h';
        $('m2-cold').innerHTML = list.length ? list.map(function (n) { return item(n, '<span class="v">' + ago(n.age_s) + ' ago</span>'); }).join('') : '<div class="hint">None. Every node was heard within the last ' + (data.cold_hours || 24) + ' hours.</div>';
    }
    function renderRoutes() {
        var rs = data.routes || [];
        $('m2-routes').innerHTML = rs.length ? rs.map(function (r, i) {
            var steps = r.steps.map(function (s, j) {
                if (s.key === 'me') return '<b>' + esc(data.own_name || 'you') + '</b>';
                if (j === 0) return '<b>' + esc(r.sender || '?') + '</b>';
                return s.key && nodeBy[s.key] ? '<b>' + esc(label(nodeBy[s.key])) + '</b>' : '?' + esc(s.hash || '');
            }).join(' → ');
            var when = r.ts ? new Date(r.ts).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'}) : '';
            return '<div class="it' + (route === r ? ' on' : '') + '" data-route="' + i + '" tabindex="0" style="display:block"><div class="rt">' + esc(when) + ' · ' + esc(r.channel || '') + ' · ' + esc(r.sender || '?') + ': ' + esc(r.text) + '</div>' +
                '<div class="m2-steps">' + (r.hops ? r.hops + ' hop' + (r.hops > 1 ? 's' : '') + ': ' : 'heard directly: ') + steps + '</div></div>';
        }).join('') : '<div class="hint">No routes yet. A route is read from a MeshCore message heard on a public channel; it needs the MeshCore node (RX log) or a bluewatch-lora listener.</div>';
    }
    function renderStats() {
        var s = data.stats || {};
        $('m2-stats').innerHTML = [['Nodes', s.nodes], ['On the map', s.placed], ['Links heard', s.links], ['Links not tied to a node', data.unresolved_links],
            ['With telemetry', s.with_telemetry], ['Moving', s.moving], ['MQTT packets left out', s.mqtt_skipped]].map(function (r) { return '<dt>' + r[0] + '</dt><dd>' + (r[1] == null ? '–' : r[1]) + '</dd>'; }).join('');
        $('m2-al-new').checked = !!(data.alerts && data.alerts.new); $('m2-al-back').checked = !!(data.alerts && data.alerts.back);
    }
    function renderTable() {
        var list = (data.nodes || []).filter(shown).slice();
        list.sort(function (a, b) {
            var x = a[sortKey], y = b[sortKey];
            if (sortKey === 'name') { x = label(a).toLowerCase(); y = label(b).toLowerCase(); }
            if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1;
            return (x < y ? -1 : x > y ? 1 : 0) * sortDir;
        });
        $('m2-count').textContent = list.length + ' node' + (list.length === 1 ? '' : 's');
        $('m2-table').querySelector('tbody').innerHTML = list.map(function (n) {
            var tg = NETS[n.network] || ['?', '--k1'];
            return '<tr data-key="' + esc(n.key) + '"' + (n.key === sel ? ' class="on"' : '') + '>' +
                '<td><button type="button" class="star' + (n.favorite ? ' on' : '') + '" data-fav="' + esc(n.key) + '" aria-label="Favourite" aria-pressed="' + !!n.favorite + '">' + (n.favorite ? '&#9733;' : '&#9734;') + '</button></td>' +
                '<td class="nm"><span class="tag" style="--nc:var(' + tg[1] + ')">' + tg[0] + '</span>' + esc(label(n)) + (n.cold ? '<span class="badge">cold</span>' : '') + (data.solar && data.solar[n.key] ? '<span class="badge">solar</span>' : '') + '</td>' +
                '<td>' + esc(n.role || '–') + '</td><td>' + esc(n.hw || '–') + '</td><td>' + (n.min_hops == null ? '–' : n.min_hops === 0 ? 'direct' : n.min_hops) + '</td>' +
                '<td>' + dist(n.distance_m) + '</td><td>' + (n.battery == null ? '–' : n.battery > 100 ? 'plugged' : Math.round(n.battery) + ' %') + '</td>' +
                '<td>' + (n.voltage == null ? '–' : n.voltage.toFixed(2)) + '</td><td>' + (n.ch_util == null ? '–' : n.ch_util.toFixed(1) + ' %') + '</td>' +
                '<td>' + (n.temp == null ? '–' : n.temp.toFixed(1) + '°') + '</td><td>' + (n.rssi == null ? '–' : Math.round(n.rssi)) + '</td><td>' + ago(n.age_s) + '</td></tr>';
        }).join('') || '<tr><td colspan="12" class="muted">No nodes heard yet.</td></tr>';
    }
    function nameOf(k) { return k === 'me' ? (data.own_name || 'You') : nodeBy[k] ? label(nodeBy[k]) : String(k).split('|')[1] || k; }
    function nodeLink(k) { return k === 'me' || !nodeBy[k] ? esc(nameOf(k)) : '<a data-key="' + esc(k) + '" tabindex="0">' + esc(nameOf(k)) + '</a>'; }
    function renderRecords() {
        var r = (data.records || {})[net || 'all'] || {}, rows = [];
        if (r.farthest_direct) rows.push(['Farthest heard directly', '<span class="big">' + dist(r.farthest_direct.distance_m) + '</span> ' + nodeLink(r.farthest_direct.key)]);
        if (r.farthest) rows.push(['Farthest node', '<span class="big">' + dist(r.farthest.distance_m) + '</span> ' + nodeLink(r.farthest.key) + (r.farthest.hops ? ' <span class="muted">' + r.farthest.hops + ' hops</span>' : '')]);
        if (r.longest_link) rows.push(['Longest link', '<span class="big">' + dist(r.longest_link.distance_m) + '</span> ' + nodeLink(r.longest_link.a) + ' ↔ ' + nodeLink(r.longest_link.b)]);
        if (r.longest_route) rows.push(['Longest route', '<span class="big">' + r.longest_route.hops + ' hops</span> ' + esc(r.longest_route.sender || '?')]);
        if (r.most_links) rows.push(['Most links', '<span class="big">' + r.most_links.links + '</span> ' + nodeLink(r.most_links.key)]);
        $('m2-rec').innerHTML = rows.length ? rows.map(function (x) { return '<dt>' + x[0] + '</dt><dd>' + x[1] + '</dd>'; }).join('') : '<dd class="hint" style="grid-column:1/-1">No records yet. They need nodes that give out a position, and your own position.</dd>';
    }
    function renderRelays() {
        var list = (data.relays || []).filter(function (r) { return nodeBy[r.key] && shown(nodeBy[r.key]); }), max = list.length ? list[0].packets || 1 : 1;
        $('m2-relays').innerHTML = list.length ? list.map(function (r) {
            return item(nodeBy[r.key], '<span class="v"><span class="m2-bar" style="--kc:var(--ui-accent)"><b style="width:' + Math.round(r.packets / max * 100) + '%"></b></span>' + r.packets + ' · ' + r.partners + ' link' + (r.partners === 1 ? '' : 's') + '</span>');
        }).join('') : '<div class="hint">No relays tied to a node yet. They show up as links are heard.</div>';
    }
    function renderScatter() {
        var el = $('m2-scatter'), pts = (data.nodes || []).filter(function (n) { return n.min_hops === 0 && n.distance_m != null && (n.best_rssi != null || n.rssi != null) && shown(n); });
        if (!pts.length) { el.innerHTML = '<div class="hint">Nothing to plot yet. It needs nodes heard directly that give out a position.</div>'; return; }
        var W2 = Math.max(240, Math.round(el.clientWidth || 300)), H2 = 150, L = 30, B = 16, maxD = Math.max(1000, Math.max.apply(null, pts.map(function (n) { return n.distance_m; })) * 1.08);
        var X = function (d) { return L + d / maxD * (W2 - L - 6); }, Y = function (v) { return 4 + (-40 - Math.max(-130, Math.min(-40, v))) / 90 * (H2 - B - 8); };
        var out = '';
        [-50, -70, -90, -110, -130].forEach(function (v) { out += '<line class="grid" x1="' + L + '" x2="' + (W2 - 4) + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text class="ax" x="2" y="' + (Y(v) + 3) + '">' + v + '</text>'; });
        for (var i = 0; i <= 4; i++) { var d = maxD * i / 4; out += '<text class="ax" x="' + X(d) + '" y="' + (H2 - 3) + '" text-anchor="' + (i === 0 ? 'start' : i === 4 ? 'end' : 'middle') + '">' + dist(Math.round(d)) + '</text>'; }
        pts.forEach(function (n) {
            var v = n.best_rssi != null ? n.best_rssi : n.rssi;
            out += '<circle class="dot-' + n.network + '" data-key="' + esc(n.key) + '" cx="' + X(n.distance_m).toFixed(1) + '" cy="' + Y(v).toFixed(1) + '" r="' + (n.key === sel ? 5 : 3.5) + '" fill="var(' + (NETS[n.network] || ['', '--k1'])[1] + ')"' + (n.key === sel ? ' stroke="var(--ui-accent)" stroke-width="2"' : '') + '><title>' + esc(label(n)) + ' · ' + dist(n.distance_m) + ' · best ' + Math.round(v) + ' dBm</title></circle>';
        });
        el.innerHTML = '<svg viewBox="0 0 ' + W2 + ' ' + H2 + '" role="img" aria-label="Best signal (dBm) against distance">' + out + '</svg>';
    }
    var DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    function renderWeek() {
        var g = (data.week || {})[net || 'all'], el = $('m2-week');
        if (!g || !g.some(function (r) { return r.some(function (v) { return v > 0; }); })) { el.innerHTML = '<div class="hint">Nothing heard yet.</div>'; return; }
        var max = 0; g.forEach(function (r) { r.forEach(function (v) { max = Math.max(max, v); }); });
        var W2 = Math.max(300, Math.round(el.clientWidth || 600)), L = 28, cw = (W2 - L) / 24, ch = 14, out = '', today = (new Date().getDay() + 6) % 7, nowH = new Date().getHours();
        g.forEach(function (r, d) {
            out += '<text class="ax" x="0" y="' + (d * ch + 10) + '"' + (d === today ? ' style="fill:var(--text-primary)"' : '') + '>' + DAYS[d] + '</text>';
            r.forEach(function (v, h) {
                out += '<rect x="' + (L + h * cw + 0.5).toFixed(1) + '" y="' + (d * ch + 1) + '" width="' + (cw - 1).toFixed(1) + '" height="' + (ch - 2) + '" fill="var(--ui-accent)" fill-opacity="' + (v ? (0.12 + 0.88 * v / max).toFixed(2) : 0.03) + '"' +
                    (d === today && h === nowH ? ' stroke="var(--text-primary)" stroke-width="1"' : '') + '><title>' + DAYS[d] + ' ' + String(h).padStart(2, '0') + ':00 · ' + v + ' nodes</title></rect>';
            });
        });
        for (var h = 0; h < 24; h += 3) out += '<text class="ax" x="' + (L + h * cw) + '" y="' + (7 * ch + 10) + '">' + String(h).padStart(2, '0') + '</text>';
        el.innerHTML = '<svg viewBox="0 0 ' + W2 + ' ' + (7 * ch + 13) + '" role="img" aria-label="Nodes heard by weekday and hour">' + out + '</svg>';
    }
    function renderNew() {
        var P = data.new_per_day || {}, el = $('m2-new'), mt = P.meshtastic || [], mc = P.meshcore || [], n = Math.max(mt.length, mc.length);
        if (!n) { el.innerHTML = ''; return; }
        var tot = [], max = 1;
        for (var i = 0; i < n; i++) { var a = net === 'meshcore' ? 0 : mt[i] || 0, b = net === 'meshtastic' ? 0 : mc[i] || 0; tot.push([a, b]); max = Math.max(max, a + b); }
        var W2 = Math.max(240, Math.round(el.clientWidth || 300)), H2 = 110, bw = W2 / n, out = '', sum = 0;
        tot.forEach(function (t, i) {
            var y = H2 - 14; sum += t[0] + t[1];
            [[t[0], 'meshtastic'], [t[1], 'meshcore']].forEach(function (s) {
                if (!s[0]) return; var h = s[0] / max * (H2 - 30); y -= h;
                out += '<rect class="bar-' + s[1] + '" x="' + (i * bw + 1).toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + Math.max(1, bw - 2).toFixed(1) + '" height="' + h.toFixed(1) + '" fill="var(' + NETS[s[1]][1] + ')"><title>' + s[0] + ' new ' + (s[1] === 'meshcore' ? 'MeshCore' : 'Meshtastic') + ' nodes, ' + (n - 1 - i ? (n - 1 - i) + ' days ago' : 'today') + '</title></rect>';
            });
        });
        out += '<text class="ax" x="0" y="' + (H2 - 2) + '">30 d ago</text><text class="ax" x="' + W2 + '" y="' + (H2 - 2) + '" text-anchor="end">today</text><text class="ax" x="0" y="9">' + sum + ' new in 30 days</text>';
        el.innerHTML = '<svg viewBox="0 0 ' + W2 + ' ' + H2 + '" role="img" aria-label="New nodes per day">' + out + '</svg>';
    }
    function renderLegend() {
        var parts = [];
        if (net !== 'meshcore') parts.push('<span><i style="background:var(--k2)"></i>Meshtastic</span>');
        if (net !== 'meshtastic') parts.push('<span><i class="key-mc" style="background:var(--k4)"></i>MeshCore</span>');
        parts.push('<span>◆ repeater</span><span>● companion</span><span>■ other</span><span>○ cold</span>');
        if (layers.trails) parts.push('<span>┄ trail</span>');
        $('m2-legend').innerHTML = parts.join('');
    }
    function renderEmpty() {
        var e = $('m2-empty'), placed = (data.nodes || []).some(function (n) { return n.lat != null; });
        if (view === 'map' && !placed && !data.here) {
            e.innerHTML = '<div>No node has given out a position yet, and there is no position for you.<br>Set your position under the radar on the <a href="/mesh">Mesh page</a>, or try the network graph.</div>';
            e.hidden = false;
        } else e.hidden = true;
    }
    function renderAll() {
        nodeBy = {}; (data.nodes || []).forEach(function (n) { nodeBy[n.key] = n; });
        if (route) route = (data.routes || []).filter(function (r) { return r.id === route.id; })[0] || null;
        renderEmpty(); renderLegend(); renderHops(); renderPower(); renderCold(); renderRoutes(); renderStats(); renderTable(); renderSel();
        renderRecords(); renderRelays(); renderScatter(); renderWeek(); renderNew();
        if (view === 'graph') buildGraph();
        if (!fitted && W) { fit(+$('m2-range').value); fitted = true; }
        render(); kick();
    }

    // lists and table: clicks
    document.querySelectorAll('#m2-power, #m2-cold, #m2-relays, #m2-rec, #m2-scatter').forEach(function (el) {
        el.addEventListener('click', function (e) { var it = e.target.closest('[data-key]'); if (it) select(it.dataset.key, true); });
        el.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var it = e.target.closest('[data-key]'); if (it) select(it.dataset.key, true); } });
    });
    $('m2-routes').addEventListener('click', function (e) {
        var it = e.target.closest('[data-route]'); if (!it) return;
        var r = data.routes[+it.dataset.route];
        route = route === r ? null : r;
        if (route && view === 'map') {
            var pts = route.steps.map(function (s) { var k = s.key; if (k === 'me') return data.here; var n = nodeBy[k]; return n && n.lat != null ? n : null; }).filter(Boolean);
            if (pts.length) { var la = pts.map(function (p) { return p.lat; }), lo = pts.map(function (p) { return p.lon; });
                setCenter((Math.max.apply(null, la) + Math.min.apply(null, la)) / 2, (Math.max.apply(null, lo) + Math.min.apply(null, lo)) / 2); }
            $('m2-mapcard').scrollIntoView({behavior: REDUCED ? 'auto' : 'smooth', block: 'nearest'});
        }
        renderRoutes(); render(); kick();
    });
    $('m2-table').addEventListener('click', function (e) {
        var f = e.target.closest('[data-fav]'); if (f) { toggleFav(f.dataset.fav); return; }
        var th = e.target.closest('th[data-sort]');
        if (th) { var k = th.dataset.sort; sortDir = sortKey === k ? -sortDir : (k === 'favorite' || k === 'battery' || k === 'rssi' ? -1 : 1); sortKey = k; renderTable(); return; }
        var tr = e.target.closest('tr[data-key]'); if (tr) select(tr.dataset.key, true);
    });
    document.querySelectorAll('[data-view]').forEach(function (b) {
        b.addEventListener('click', function () {
            view = b.dataset.view;
            document.querySelectorAll('[data-view]').forEach(function (x) { x.classList.toggle('on', x === b); });
            $('m2-map').hidden = view !== 'map'; $('m2-graph').hidden = view !== 'graph';
            $('m2-zoom').hidden = $('m2-attr').hidden = view !== 'map';
            if (view === 'graph') buildGraph(); else { size(); render(); }
            renderEmpty(); kick();
        });
    });
    document.querySelectorAll('[data-layer]').forEach(function (b) {
        b.addEventListener('click', function () { var k = b.dataset.layer; layers[k] = !layers[k]; b.classList.toggle('on', layers[k]); b.setAttribute('aria-pressed', layers[k]);
            if (k === 'favs') { renderAll(); } else { renderLegend(); render(); kick(); } });
        b.setAttribute('aria-pressed', !!layers[b.dataset.layer]);
    });
    $('m2-net').addEventListener('change', function () { net = this.value; renderAll(); });
    $('m2-range').addEventListener('change', function () { fit(+this.value); render(); kick(); });
    ['new', 'back'].forEach(function (k) {
        $('m2-al-' + k).addEventListener('change', function () {
            var body = {}; body[k] = this.checked;
            if (!DEMO) fetch('/api/mesh2/alerts', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}).catch(function () {});
        });
    });

    function load() {
        var p = DEMO ? Promise.resolve(demo()) : fetch('/api/mesh2').then(function (r) { return r.json(); });
        p.then(function (d) {
            if (data && d.here && data.here && (d.here.lat !== data.here.lat || d.here.lon !== data.here.lon)) fitted = false;
            data = d; size(); renderAll();
        }).catch(function () {});
    }
    load();
    setInterval(function () { if (!document.hidden) load(); }, 20000);
})();
</script>
</body>
</html>
"""
