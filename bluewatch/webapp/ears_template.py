"""The /ears page (not in the menu yet): what the extra ears hear, and what
they add to BlueWatch's own radio. See earsreport.py."""

EARS_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
<script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BlueWatch - Ears</title>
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
    .head { margin-bottom: 1rem; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }

    .e-card { margin-bottom: 0.4rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.6rem 0.8rem; min-width: 0; }
    .e-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.75rem; margin-bottom: 0.45rem; }
    .cap2 { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .hint { font-size: 0.62rem; color: var(--text-muted); }
    .sp { flex: 1; }
    .chip { font: 0.58rem var(--font-mono); text-transform: uppercase; letter-spacing: 0.06em; background: transparent; color: var(--text-secondary);
        border: 1px solid var(--border-color); padding: 0.15rem 0.45rem; cursor: pointer; }
    .chip:hover { color: var(--text-primary); }
    .chip.on { color: var(--ui-accent, var(--accent-cyan)); border-color: var(--ui-accent, var(--accent-cyan)); }
    .chip:focus-visible, th button:focus-visible { outline: 2px solid var(--ui-accent, var(--accent-cyan)); outline-offset: 1px; }

    .tiles { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.4rem; }
    @media (max-width: 900px) { .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .tile { background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.55rem 0.7rem; }
    .tile b { display: block; font-size: 1.35rem; font-weight: 700; font-variant-numeric: tabular-nums; }
    .tile.key b { color: var(--ui-accent, var(--accent-cyan)); }

    .grid2 { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0.4rem; }
    @media (max-width: 900px) { .grid2 { grid-template-columns: 1fr; } }
    .ear { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0.1rem 0.75rem; padding: 0.4rem 0; border-top: 1px solid var(--border-color); }
    .ear:first-of-type { border-top: 0; }
    .ear .nums { font-size: 0.68rem; color: var(--text-secondary); font-variant-numeric: tabular-nums; }
    .bars { display: grid; grid-template-columns: minmax(6rem, 11rem) minmax(0, 1fr) 2.5rem; gap: 0.25rem 0.5rem; align-items: center; font-size: 0.7rem; }
    .bar { height: 0.55rem; background: var(--ui-track, var(--bg-tertiary)); }
    .bar i { display: block; height: 100%; background: var(--ui-accent, var(--accent-cyan)); }
    html[data-theme^="contrast"] .bar { border: 1px solid var(--text-primary); }
    .num { text-align: right; font-variant-numeric: tabular-nums; }

    .tbl-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 0.7rem; }
    th { text-align: left; font-weight: 400; padding: 0.25rem 0.4rem; border-bottom: 1px solid var(--border-color); white-space: nowrap; }
    th button { font: inherit; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-secondary); background: none; border: 0; cursor: pointer; }
    th button.on { color: var(--ui-accent, var(--accent-cyan)); }
    td { padding: 0.25rem 0.4rem; border-bottom: 1px solid var(--border-color); white-space: nowrap; font-variant-numeric: tabular-nums; }
    td.dev { white-space: normal; min-width: 12rem; }
    td.dev a { color: var(--text-primary); text-decoration: none; }
    td.dev a:hover { text-decoration: underline; }
    td.dev small { display: block; color: var(--text-muted); font-size: 0.62rem; }
    tr:hover td { background: var(--bg-hover); }
    .tag { display: inline-block; font-size: 0.52rem; font-weight: 700; letter-spacing: 0.06em; padding: 0 0.25rem; border: 1px solid currentColor; }
    .tag.ear { color: var(--ui-accent, var(--accent-cyan)); }
    .tag.here { color: var(--text-secondary); }
    .empty { color: var(--text-muted); font-size: 0.75rem; padding: 0.6rem 0; }
    .about { font-size: 0.62rem; color: var(--text-muted); padding: 0.3rem 0.1rem 1rem; max-width: 70rem; }
</style>
</head>
<body>
<header class="topbar">
    <div class="topbar-left"><a href="/" class="brand">BlueWatch</a></div>
</header>

<div class="page">
    <div class="head">
        <div>
            <h1>Ears</h1>
            <p class="note">What the extra ears hear, and what they add to BlueWatch's own radio: devices only an ear picks up, and which listener is nearest.</p>
        </div>
    </div>

    <div class="e-card">
        <div class="e-head" style="margin-bottom: 0;">
            <span class="cap2">Window</span>
            <button type="button" class="chip" data-hours="1">1 h</button>
            <button type="button" class="chip on" data-hours="24">24 h</button>
            <button type="button" class="chip" data-hours="168">7 days</button>
            <span class="cap2" style="margin-left: 0.6rem;">Filter</span>
            <button type="button" class="chip" id="e-apple" aria-pressed="false" title="Leave out devices made by Apple, everywhere on the page">Hide Apple</button>
            <span class="sp"></span>
            <span class="hint" id="e-updated"></span>
        </div>
    </div>

    <div class="tiles" id="e-tiles"></div>

    <div class="grid2">
        <div class="e-card">
            <div class="e-head"><span class="cap2">Each ear</span><span class="hint">devices · only this ear · nearer this ear than BlueWatch</span></div>
            <div id="e-ears"></div>
        </div>
        <div class="e-card">
            <div class="e-head"><span class="cap2">Heard only by the ears, by type</span></div>
            <div id="e-types"></div>
        </div>
    </div>

    <div class="e-card">
        <div class="e-head">
            <span class="cap2">Devices</span>
            <button type="button" class="chip on" data-show="ears">Only the ears</button>
            <button type="button" class="chip" data-show="both">Both</button>
            <button type="button" class="chip" data-show="">All</button>
            <span class="sp"></span>
            <span class="hint" id="e-count"></span>
        </div>
        <div class="tbl-wrap"><table>
            <thead><tr>
                <th><button type="button" data-sort="name">Device</button></th>
                <th><button type="button" data-sort="type">Type</button></th>
                <th><button type="button" data-sort="listener">Heard by</button></th>
                <th class="num"><button type="button" data-sort="ear_best_cal" class="on">Ear dBm</button></th>
                <th class="num"><button type="button" data-sort="local_best">Here dBm</button></th>
                <th><button type="button" data-sort="nearer">Nearer</button></th>
                <th class="num"><button type="button" data-sort="hits">Adverts</button></th>
                <th class="num"><button type="button" data-sort="ear_last">Last</button></th>
            </tr></thead>
            <tbody id="e-rows"></tbody>
        </table></div>
    </div>

    <p class="about">Ears only listen: they never send anything over Bluetooth. "Ear dBm" is the strongest signal any ear heard from the device in the window, with the ear's calibration added; "Here dBm" is the strongest BlueWatch's own radio heard. "Nearer" compares the two. Devices only an ear hears are the ones the ear adds; a device is new when BlueWatch first saw it in the window.</p>
</div>

<script>
(function () {
    'use strict';
    var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
    var $ = function (id) { return document.getElementById(id); };
    var hours = 24, show = 'ears', sortKey = 'ear_best_cal', sortDir = -1, data = null, hideApple = false;
    try { hours = +localStorage.getItem('bluewatch_ears_hours') || 24; hideApple = localStorage.getItem('bluewatch_ears_hide_apple') === '1'; } catch (e) {}

    function ageS(ts) { var t = Date.parse(ts); return isNaN(t) ? null : Math.max(0, (Date.now() - t) / 1000); }
    function ago(s) { if (s == null) return '–'; if (s < 60) return 'now'; if (s < 3600) return Math.round(s / 60) + ' min'; if (s < 86400) return Math.round(s / 3600) + ' h'; return Math.round(s / 86400) + ' d'; }
    function dbm(v) { return v == null ? '–' : Math.round(v); }
    function n(v) { return (v || 0).toLocaleString(); }

    function demo() {
        var types = ['phone', 'smart_home', 'audio', 'watch', 'tracker', 'computer', 'unknown'];
        var listeners = ['Bedroom ear', 'Garage proxy'];
        var devices = [];
        for (var i = 0; i < 60; i++) {
            var onlyEar = i % 3 !== 0, best = -50 - (i * 7) % 45;
            devices.push({mac: 'DE:MO:00:00:00:' + (10 + i), name: i % 4 ? 'Device ' + (i + 1) : null, vendor: ['Apple', 'Samsung', 'Xiaomi', 'Sony', null][i % 5],
                type: types[i % types.length], listener: listeners[i % 2], ear_best: best, ear_best_cal: best, local_best: onlyEar ? null : best - 8 + (i % 5) * 4,
                seen_by: onlyEar ? 'ears' : 'both', nearer: onlyEar || i % 5 < 2 ? 'ear' : 'here', hits: 20 + (i * 37) % 900,
                ear_last: new Date(Date.now() - (i * 97 % 3600) * 1000).toISOString(), first_seen: new Date(Date.now() - (i % 6 ? 9e8 : 3600e3)).toISOString()});
        }
        return {hours: hours, summary: {ears_total: 60, only_ears: 40, both: 20, nearer_ear: 46, nearer_here: 14, local_total: 210, only_here: 190},
            ears: [{id: 1, name: 'Bedroom ear', devices: 34, only_this: 22, nearer: 27, hits: 14000, wifi_rssi: -71}, {id: 2, name: 'Home Assistant', devices: 26, only_this: 14, nearer: 19, hits: 9100}],
            only_ear_types: [['phone', 12], ['smart_home', 9], ['audio', 6], ['watch', 6], ['tracker', 4], ['unknown', 3]], devices: devices};
    }

    function tiles(s) {
        var t = [['Heard by the ears', s.ears_total, ''], ['Only the ears', s.only_ears, 'key'], ['Both', s.both, ''],
                 ['Only BlueWatch', s.only_here, ''], ['Nearer an ear', s.nearer_ear, '']];
        $('e-tiles').innerHTML = t.map(function (x) {
            return '<div class="tile ' + x[2] + '"><span class="cap2">' + x[0] + '</span><b>' + n(x[1]) + '</b></div>';
        }).join('');
    }

    function earsList(list) {
        if (!list.length) { $('e-ears').innerHTML = '<div class="empty">No ears yet. Add one under Settings → Ears.</div>'; return; }
        $('e-ears').innerHTML = list.map(function (e) {
            var w = e.wifi_rssi, wq = w == null ? '' : w >= -60 ? 'strong' : w >= -70 ? 'good' : w >= -80 ? 'weak' : 'very weak';
            return '<div class="ear"><strong>' + esc(e.name) + '</strong><span class="nums">' + n(e.hits) + ' adverts' +
                (w == null ? '' : ' · Wi-Fi ' + w + ' dBm (' + wq + ')') + '</span>' +
                '<span class="nums">' + n(e.devices) + ' devices · ' + n(e.only_this) + ' only this ear · ' + n(e.nearer) + ' nearer this ear</span><span></span></div>';
        }).join('');
    }

    function typeBars(types) {
        if (!types.length) { $('e-types').innerHTML = '<div class="empty">Nothing that only the ears heard in this window.</div>'; return; }
        var max = types[0][1];
        $('e-types').innerHTML = '<div class="bars">' + types.slice(0, 12).map(function (t) {
            return '<span>' + esc(String(t[0]).replace(/_/g, ' ')) + '</span><span class="bar"><i style="width: ' + Math.max(2, t[1] / max * 100) + '%"></i></span><span class="num">' + t[1] + '</span>';
        }).join('') + '</div>';
    }

    function sortVal(d, k) {
        if (k === 'name') return (d.name || d.vendor || d.mac || '').toLowerCase();
        if (k === 'ear_last') return Date.parse(d.ear_last) || 0;
        var v = d[k];
        return v == null ? -9999 : v;
    }

    function table() {
        var since = Date.now() - data.hours * 3600e3;
        var rows = data.devices.filter(function (d) { return !show || d.seen_by === show; });
        rows.sort(function (a, b) { var x = sortVal(a, sortKey), y = sortVal(b, sortKey); return (x < y ? -1 : x > y ? 1 : 0) * sortDir; });
        $('e-count').textContent = rows.length + ' devices' + (data.truncated ? ' (strongest 400)' : '');
        if (!rows.length) { $('e-rows').innerHTML = '<tr><td colspan="8" class="empty">No devices here in this window.</td></tr>'; return; }
        $('e-rows').innerHTML = rows.map(function (d) {
            var isNew = d.first_seen && Date.parse(d.first_seen) >= since;
            var title = d.name || d.vendor || d.mac;
            return '<tr><td class="dev"><a href="/#device=' + encodeURIComponent(d.mac) + '">' + esc(title) + '</a>' +
                (isNew ? ' <span class="tag ear">NEW</span>' : '') +
                '<small>' + esc(d.mac) + (d.name && d.vendor ? ' · ' + esc(d.vendor) : '') + '</small></td>' +
                '<td>' + esc(String(d.type || 'unknown').replace(/_/g, ' ')) + '</td>' +
                '<td>' + esc(d.listener) + '</td>' +
                '<td class="num">' + dbm(d.ear_best_cal) + '</td>' +
                '<td class="num">' + dbm(d.local_best) + '</td>' +
                '<td><span class="tag ' + d.nearer + '">' + (d.nearer === 'ear' ? 'EAR' : 'HERE') + '</span></td>' +
                '<td class="num">' + n(d.hits) + '</td>' +
                '<td class="num">' + ago(ageS(d.ear_last)) + '</td></tr>';
        }).join('');
    }

    function render() {
        tiles(data.summary); earsList(data.ears); typeBars(data.only_ear_types); table();
        $('e-updated').textContent = 'updated ' + new Date().toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
    }

    async function load() {
        if (DEMO) {
            data = demo();
            if (hideApple) data.devices = data.devices.filter(function (d) { return !/^apple/i.test(d.vendor || ''); });
            render(); return;
        }
        try {
            var r = await fetch('/api/ears-report?hours=' + hours + (hideApple ? '&hide_apple=1' : ''));
            if (!r.ok) return;
            data = await r.json(); render();
        } catch (e) {}
    }

    document.addEventListener('click', function (ev) {
        var h = ev.target.closest('[data-hours]'), s = ev.target.closest('[data-show]'), k = ev.target.closest('[data-sort]');
        if (ev.target.closest('#e-apple')) {
            hideApple = !hideApple;
            try { localStorage.setItem('bluewatch_ears_hide_apple', hideApple ? '1' : '0'); } catch (e) {}
            syncChips(); load();
        } else if (h) {
            hours = +h.getAttribute('data-hours');
            try { localStorage.setItem('bluewatch_ears_hours', hours); } catch (e) {}
            syncChips(); load();
        } else if (s) {
            show = s.getAttribute('data-show'); syncChips(); if (data) table();
        } else if (k) {
            var key = k.getAttribute('data-sort');
            if (key === sortKey) sortDir = -sortDir; else { sortKey = key; sortDir = (key === 'name' || key === 'type' || key === 'listener') ? 1 : -1; }
            document.querySelectorAll('[data-sort]').forEach(function (b) { b.classList.toggle('on', b === k); });
            if (data) table();
        }
    });
    function syncChips() {
        document.querySelectorAll('[data-hours]').forEach(function (b) { b.classList.toggle('on', +b.getAttribute('data-hours') === hours); });
        document.querySelectorAll('[data-show]').forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-show') === show); });
        var a = $('e-apple'); a.classList.toggle('on', hideApple); a.setAttribute('aria-pressed', hideApple ? 'true' : 'false');
    }
    syncChips(); load();
    setInterval(function () { if (!document.hidden) load(); }, 30000);
})();
</script>
</body>
</html>
"""
