"""The /mesh2 page: trial page for new mesh features before they move to
/mesh. Network health, status lights with questions to a node, echoes and
the packet analyser (meshpackets.py). Ideas from MeshEye (MalinchevART,
GPL-3.0; ideas only, no code)."""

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
        --g-ok: #3fb950; --g-watch: #ffcb47; --g-bad: #ff1a8c; --g-orange: #ff8c42; --g-grey: #45606e;
        --n-mt: #3fb950; --n-mc: #22d3ee;
    }
    html[data-theme^="contrast"] { --g-ok: var(--text-primary); --g-watch: var(--text-primary); --g-bad: var(--text-primary);
        --g-orange: var(--text-primary); --g-grey: var(--text-primary); --n-mt: var(--text-primary); --n-mc: var(--text-primary); }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    [hidden] { display: none !important; }
    body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); font-size: 13px; line-height: 1.5; min-height: 100vh; }
    .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.6rem 1rem; background: var(--bg-panel); border-bottom: 1px solid var(--border-color); }
    .page { padding: 1rem; max-width: 1400px; margin: 0 auto; }
    .head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 0.75rem 1.5rem; margin-bottom: 1rem; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }

    .x-card { margin-bottom: 0.4rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.6rem 0.8rem; min-width: 0; }
    .x-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.6rem; margin-bottom: 0.5rem; }
    .cap2 { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .hint { font-size: 0.62rem; color: var(--text-muted); }
    .sp { flex: 1; }
    .chip { font: 0.58rem var(--font-mono); text-transform: uppercase; letter-spacing: 0.06em; background: transparent; color: var(--text-secondary);
        border: 1px solid var(--border-color); padding: 0.15rem 0.45rem; cursor: pointer; }
    .chip:hover { color: var(--text-primary); }
    .chip.on { color: var(--ui-accent, var(--accent-cyan)); border-color: var(--ui-accent, var(--accent-cyan)); }
    .chip:disabled { opacity: 0.4; cursor: default; }
    .chip:focus-visible, button:focus-visible, .pk:focus-visible { outline: 2px solid var(--ui-accent, var(--accent-cyan)); outline-offset: 1px; }
    .empty { padding: 1rem 0.2rem; color: var(--text-muted); font-size: 0.72rem; }
    .net { font-size: 0.55rem; border: 1px solid currentColor; padding: 0 0.3rem; text-transform: uppercase; letter-spacing: 0.05em; white-space: nowrap; }
    .net.meshtastic { color: var(--n-mt); }
    .net.meshcore { color: var(--n-mc); }
    .mut { color: var(--text-muted); }
    .num { font-variant-numeric: tabular-nums; }

    /* health */
    .hl { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.4rem; }
    @media (max-width: 1000px) { .hl { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 520px) { .hl { grid-template-columns: 1fr; } }
    .ht { background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.7rem; min-width: 0; border-top: 2px solid var(--gc, var(--g-grey)); }
    .ht.ok { --gc: var(--g-ok); } .ht.watch { --gc: var(--g-watch); } .ht.bad { --gc: var(--g-bad); }
    .ht .top { display: flex; justify-content: space-between; gap: 0.4rem; align-items: baseline; }
    .ht .g { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--gc); }
    .ht .v { font-size: 1.45rem; font-weight: 700; line-height: 1.15; font-variant-numeric: tabular-nums; margin-top: 0.15rem; }
    .ht .v small { font-size: 0.62rem; font-weight: 400; color: var(--text-secondary); margin-left: 0.3rem; }
    .ht .c { font-size: 0.62rem; color: var(--text-secondary); }
    .ht .w { font-size: 0.6rem; color: var(--text-muted); margin-top: 0.35rem; line-height: 1.4; }

    /* status lights + answer */
    .row2 { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); gap: 0.4rem; }
    @media (max-width: 1000px) { .row2 { grid-template-columns: 1fr; } }
    .lights { max-height: 30rem; overflow-y: auto; }
    .li { display: grid; grid-template-columns: 1rem minmax(0, 1fr) auto; gap: 0.2rem 0.6rem; align-items: center; padding: 0.4rem 0.2rem; border-bottom: 1px solid var(--border-color); }
    .li:last-child { border-bottom: 0; }
    .lamp { width: 0.7rem; height: 0.7rem; border-radius: 50% !important; background: var(--lc); }
    .li.green { --lc: var(--g-ok); } .li.yellow { --lc: var(--g-watch); } .li.orange { --lc: var(--g-orange); } .li.red { --lc: var(--g-bad); } .li.grey { --lc: var(--g-grey); }
    html[data-theme^="contrast"] .li.grey .lamp, html[data-theme^="contrast"] .li.yellow .lamp { background: transparent; border: 2px solid var(--text-primary); }
    html[data-theme^="contrast"] .li.orange .lamp { background: transparent; border: 2px dashed var(--text-primary); }
    .li .nm { font-size: 0.75rem; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .li .nm .net { margin-right: 0.4rem; }
    .li .st { font-size: 0.62rem; color: var(--text-secondary); }
    .li .st b { color: var(--lc); font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; }
    .li .asks { display: flex; gap: 0.25rem; flex-wrap: wrap; justify-content: flex-end; }
    .li .info { grid-column: 2 / 4; }
    .answer { font-size: 0.72rem; }
    .answer .q { font-size: 0.62rem; color: var(--text-secondary); margin-bottom: 0.4rem; }
    .answer .err { color: var(--g-bad); }
    .answer table { border-collapse: collapse; width: 100%; }
    .answer td { padding: 0.15rem 0.3rem; border-bottom: 1px solid var(--border-color); font-variant-numeric: tabular-nums; }
    .answer td:first-child { color: var(--text-secondary); }
    .hops { display: flex; flex-wrap: wrap; align-items: center; gap: 0.25rem; margin: 0.2rem 0 0.5rem; }
    .hop { border: 1px solid var(--border-color); padding: 0.1rem 0.35rem; font-size: 0.66rem; }
    .hop i { font-style: normal; color: var(--text-muted); margin-left: 0.3rem; }
    .arrow { color: var(--text-muted); }

    /* echoes */
    .echoes { max-height: 26rem; overflow-y: auto; }
    .ec { padding: 0.45rem 0.2rem; border-bottom: 1px solid var(--border-color); }
    .ec:last-child { border-bottom: 0; }
    .ec .t { display: flex; gap: 0.5rem; align-items: baseline; flex-wrap: wrap; font-size: 0.72rem; }
    .ec .t b { font-weight: 600; }
    .cps { display: flex; flex-wrap: wrap; gap: 0.3rem; margin-top: 0.3rem; }
    .cp { background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.2rem 0.45rem; font-size: 0.62rem; color: var(--text-secondary); }
    .cp b { color: var(--text-primary); font-weight: 600; }

    /* packets */
    .pks { max-height: 34rem; overflow-y: auto; font-size: 0.68rem; }
    .pk { display: grid; grid-template-columns: 4.6rem 6rem 7.2rem minmax(0, 1fr) 3rem 6.5rem 7.5rem 3.2rem; gap: 0.5rem; padding: 0.25rem 0.2rem; border-bottom: 1px solid var(--border-color); cursor: pointer; align-items: baseline; }
    .pk:hover { background: var(--bg-hover); }
    .pk.h { cursor: default; color: var(--text-muted); font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.06em; position: sticky; top: 0; background: var(--ui-card, var(--bg-panel)); }
    .pk.h:hover { background: var(--ui-card, var(--bg-panel)); }
    .pk .who { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .pk .ty { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .pk.copy { color: var(--text-muted); }
    .pk.copy .ty { font-weight: 400; }
    .hex { grid-column: 1 / -1; font-size: 0.62rem; color: var(--text-secondary); word-break: break-all; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.35rem 0.5rem; cursor: text; }
    .hex div + div { margin-top: 0.2rem; }
    @media (max-width: 900px) { .pk { grid-template-columns: 4.6rem 6.5rem minmax(0, 1fr) 6.5rem; } .pk .opt { display: none; } }
    .about { margin-top: 0.5rem; color: var(--text-muted); font-size: 0.62rem; line-height: 1.45; }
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
            <p class="note">Trial page for new mesh features: network health, status lights with questions to a node, echoes and the packet analyser. What works moves to the Mesh page.</p>
        </div>
    </div>

    <div class="x-card">
        <div class="x-head"><span class="cap2">Network health</span><span class="hint">the last hour, against the day before · what this listener hears</span></div>
        <div class="hl" id="health"><div class="empty">Loading…</div></div>
    </div>

    <div class="row2">
        <div class="x-card">
            <div class="x-head"><span class="cap2">Status lights</span><span class="hint">late against each node's own usual gap, 7 days</span><span class="sp"></span>
                <button class="chip on" data-lf="all">All</button><button class="chip" data-lf="late">Late</button>
                <button class="chip" data-lf="meshcore">MeshCore</button><button class="chip" data-lf="meshtastic">Meshtastic</button></div>
            <div class="lights" id="lights"><div class="empty">Loading…</div></div>
        </div>
        <div class="x-card">
            <div class="x-head"><span class="cap2">Ask a node</span><span class="hint">one short request through your own node</span></div>
            <div class="answer" id="answer"><div class="empty">Use the buttons beside a node: Status, Telemetry or Trace for MeshCore, Trace, Position or Telemetry for Meshtastic. The node answers over the air; it can take up to a minute.</div></div>
        </div>
    </div>

    <div class="x-card">
        <div class="x-head"><span class="cap2">Echoes</span><span class="hint">the same packet heard more than once: through other repeaters, or by another listener</span></div>
        <div class="echoes" id="echoes"><div class="empty">Loading…</div></div>
    </div>

    <div class="x-card">
        <div class="x-head"><span class="cap2">Packet analyser</span><span class="hint" id="pk-count"></span><span class="sp"></span>
            <button class="chip on" data-pn="all">All</button><button class="chip" data-pn="meshcore">MeshCore</button><button class="chip" data-pn="meshtastic">Meshtastic</button>
            <button class="chip" data-pc="1" title="Hide copies of packets already listed">First copy only</button>
            <button class="chip" id="pk-pause">Pause</button></div>
        <div class="pks" id="pks"><div class="pk h"><span>Time</span><span>Network</span><span>Type</span><span>From → to</span><span class="opt">Hops</span><span class="opt">Path</span><span>RSSI / SNR</span><span class="opt">Bytes</span></div><div id="pk-rows"><div class="empty">Waiting for packets…</div></div></div>
    </div>

    <p class="about">Packets are kept in memory only (the newest 500) and never written to disk. Encrypted packets show only their header. Asking a node sends one short request over the air under the same airtime limit as replies (one message at most every 5 s, 10 % airtime per hour). Ideas from MeshEye (MalinchevART).</p>
</div>

<script>
(function () {
    'use strict';
    var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
    function $(id) { return document.getElementById(id); }
    function netTag(n) { return '<span class="net ' + esc(n) + '">' + (n === 'meshtastic' ? 'MT' : 'MC') + '</span>'; }
    function hhmmss(t) { var d = new Date(t * 1000); return d.toTimeString().slice(0, 8); }
    function dur(min) { if (min == null) return '?'; if (min < 60) return min + ' min'; if (min < 2880) return (min / 60).toFixed(min < 600 ? 1 : 0) + ' h'; return Math.round(min / 1440) + ' d'; }
    function sig(r, s) { return (r == null ? '–' : Math.round(r)) + ' / ' + (s == null ? '–' : (+s).toFixed(1)); }
    function short(id) { id = String(id || ''); return id.length > 12 ? id.slice(0, 10) + '…' : id; }
    function listener(l) { l = String(l || ''); if (/ node$/.test(l)) return 'own node'; var p = l.split('/'); return p[p.length - 1] || l; }

    // ---------------- demo ----------------
    var demoSeq = 0;
    var DN = ['Hilltop RPT', 'Fjord Relay', 'Harbour Node', 'Ridge 868', 'Cabin Base', 'Valley Room', 'Kayak', 'Tower North', 'Birch Lane', 'Old Mill'];
    function demoHealth() {
        return {metrics: [
            {key: 'traffic', label: 'Traffic', value: '4.2', unit: 'packets/min', grade: 'ok', compare: 'usual 3.8/min', why: 'Packets heard per minute in the last hour. A sudden jump is a chatty node, a broken repeater looping, or an advert storm; nothing at all means the listener hears nothing.'},
            {key: 'airtime', label: 'Channel busy', value: '7.9', unit: '% of the hour', grade: 'ok', compare: 'MT 2.1 % · MC 7.9 %', why: 'Time on air of everything heard here, from packet size and the radio preset. Above 25 % Meshtastic nodes start holding back their own packets and messages get lost.'},
            {key: 'repeats', label: 'Repeats', value: '64', unit: '% copies', grade: 'watch', compare: '161 of 252 packets', why: 'How many packets were a copy of one already heard, passed on by another repeater. Some is the mesh working; most of all traffic being copies means too many repeaters flooding the same packets.'},
            {key: 'noise', label: 'Noise floor', value: '-112', unit: 'dBm', grade: 'ok', compare: 'usual -114 dBm', why: 'The background noise on the mesh frequency, from RSSI and SNR of each packet. Higher than usual means something nearby is loud on the band and weak nodes drown.'},
            {key: 'nodes', label: 'Active nodes', value: '14', unit: 'of 23', grade: 'ok', compare: 'heard in the last hour, of those heard in 24 h', why: 'Nodes heard in the last hour, against all heard in the last 24 hours. Many fewer than usual points at a dead repeater or a deaf listener.'}]};
    }
    function demoLights() {
        var L = ['red', 'orange', 'yellow', 'green', 'green', 'green', 'green', 'green', 'grey', 'green'];
        var R = ['repeater', 'repeater', 'companion', 'repeater', 'client', 'room server', 'companion', 'router', 'client', 'repeater'];
        return {nodes: DN.map(function (n, i) {
            var u = [60, 30, 120, 15, 45, 60, 240, 20, null, 30][i], late = [900, 160, 280, 8, 30, 12, 100, 4, 3000, 22][i];
            var mt = R[i] === 'client' || R[i] === 'router';
            return {network: mt ? 'meshtastic' : 'meshcore', node: mt ? '!a1b2c3' + i + '0' : 'd3m0' + i + 'aa55ee77', name: n, role: R[i],
                public_key: mt ? null : 'd3m0' + i + 'aa55ee77', late_min: late, usual_min: u, visits: u ? 40 : 2, light: L[i]};
        })};
    }
    function demoEchoes() {
        var now = Date.now() / 1000;
        return {echoes: [0, 1, 2, 3].map(function (i) {
            var c = [];
            for (var k = 0; k < 2 + (i % 3); k++) c.push({t: now - i * 70 + k * 1.3, listener: k === 2 ? '/dev/ttyUSB1' : 'MeshCore node', rssi: -88 - k * 9 - i, snr: 9 - k * 4.5, hops: k + 1, path: ['a3', '5f', '19'].slice(0, k + 1)});
            return {t: now - i * 70, network: i === 2 ? 'meshtastic' : 'meshcore', type: ['CHANNEL MSG', 'ADVERT', 'POSITION', 'DIRECT MSG'][i], src: i === 2 ? '!a1b2c340' : '#7c', name: DN[i + 2], copies: c};
        })};
    }
    function demoPackets(since) {
        var out = [], now = Date.now() / 1000, n = since ? 1 + Math.floor(Math.random() * 3) : 30;
        var T = ['ADVERT', 'CHANNEL MSG', 'ACK', 'DIRECT MSG', 'PATH', 'REQUEST', 'POSITION', 'NODEINFO', 'TELEMETRY', 'ENCRYPTED'];
        for (var i = 0; i < n; i++) {
            demoSeq++;
            var ty = T[demoSeq % T.length], mt = ['POSITION', 'NODEINFO', 'TELEMETRY', 'ENCRYPTED'].indexOf(ty) >= 0;
            var hops = demoSeq % 4, path = ['a3', '5f', '19'].slice(0, hops % 3);
            var hex = ''; for (var j = 0; j < 40 + demoSeq % 30; j++) hex += ('0' + ((demoSeq * 37 + j * 11) % 256).toString(16)).slice(-2);
            out.push({seq: demoSeq, t: now - (n - i) * 2, network: mt ? 'meshtastic' : 'meshcore', listener: 'MeshCore node', type: ty,
                src: mt ? '!a1b2c3' + (demoSeq % 9) + '0' : '#' + ('0' + (demoSeq * 7 % 256).toString(16)).slice(-2), dst: ty === 'DIRECT MSG' ? '#4e' : null,
                name: demoSeq % 3 ? DN[demoSeq % DN.length] : null, hops: hops, path: path, rssi: -80 - demoSeq % 35, snr: 10 - demoSeq % 18,
                len: hex.length / 2, copy: demoSeq % 5 === 0 ? 2 : 1, hex: hex});
        }
        return {packets: out, seq: demoSeq};
    }

    function get(url, demoFn) {
        if (DEMO) return Promise.resolve(demoFn());
        return fetch(url).then(function (r) { return r.json(); });
    }

    // ---------------- health ----------------
    function loadHealth() {
        get('/api/mesh2/health', demoHealth).then(function (d) {
            var m = d.metrics || [];
            $('health').innerHTML = m.map(function (x) {
                return '<div class="ht ' + esc(x.grade) + '"><div class="top"><span class="cap2">' + esc(x.label) + '</span><span class="g">' + esc(x.grade) + '</span></div>' +
                    '<div class="v">' + esc(x.value) + '<small>' + esc(x.unit) + '</small></div><div class="c">' + esc(x.compare) + '</div><div class="w">' + esc(x.why) + '</div></div>';
            }).join('') || '<div class="empty">No packets heard yet.</div>';
        }).catch(function () {});
    }

    // ---------------- status lights + ask ----------------
    var lightFilter = 'all', lightRows = [];
    var WORD = {green: 'on time', yellow: 'late', orange: 'very late', red: 'missing', grey: 'learning'};
    function asks(n) {
        var q = n.network === 'meshtastic' ? ['trace', 'position', 'telemetry']
            : (n.role === 'repeater' || n.role === 'room server') ? ['status', 'telemetry', 'trace'] : ['telemetry'];
        return q.map(function (w) { return '<button class="chip" data-ask="' + w + '" data-net="' + esc(n.network) + '" data-node="' + esc(n.node) + '" data-name="' + esc(n.name || n.node) + '">' + w + '</button>'; }).join('');
    }
    function drawLights() {
        var rows = lightRows.filter(function (n) {
            if (lightFilter === 'late') return n.light === 'yellow' || n.light === 'orange' || n.light === 'red';
            if (lightFilter === 'meshcore' || lightFilter === 'meshtastic') return n.network === lightFilter;
            return true;
        });
        $('lights').innerHTML = rows.map(function (n) {
            var st = '<b>' + WORD[n.light] + '</b> · ';
            st += n.usual_min != null ? 'quiet ' + dur(n.late_min) + ', usually every ' + dur(n.usual_min) : 'quiet ' + dur(n.late_min) + ', not enough visits yet (' + (n.visits || 0) + ')';
            return '<div class="li ' + esc(n.light) + '"><span class="lamp" title="' + WORD[n.light] + '"></span>' +
                '<div><div class="nm">' + netTag(n.network) + esc(n.name || short(n.node)) + ' <span class="mut">' + esc(n.role || '') + '</span></div><div class="st">' + st + '</div></div>' +
                '<div class="asks">' + asks(n) + '</div></div>';
        }).join('') || '<div class="empty">' + (lightRows.length ? 'No node matches.' : 'No mesh nodes heard in the last 14 days.') + '</div>';
    }
    function loadLights() {
        get('/api/mesh2/lights', demoLights).then(function (d) { lightRows = d.nodes || []; drawLights(); }).catch(function () {});
    }
    document.querySelectorAll('[data-lf]').forEach(function (b) {
        b.addEventListener('click', function () {
            lightFilter = b.getAttribute('data-lf');
            document.querySelectorAll('[data-lf]').forEach(function (x) { x.classList.toggle('on', x === b); });
            drawLights();
        });
    });

    function hopsHtml(list) {
        return '<div class="hops">' + list.map(function (h, i) {
            return (i ? '<span class="arrow">→</span>' : '') + '<span class="hop">' + esc(h.label) + (h.snr != null ? '<i>' + (+h.snr).toFixed(1) + ' dB</i>' : '') + '</span>';
        }).join('') + '</div>';
    }
    function nodeName(id) {
        var n = lightRows.filter(function (x) { return x.node === id || (x.public_key && id && x.public_key.indexOf(id) === 0); })[0];
        return n && n.name ? n.name : id;
    }
    function table(obj) {
        var keys = Object.keys(obj || {});
        if (!keys.length) return '<div class="mut">The node answered with nothing to show.</div>';
        return '<table>' + keys.map(function (k) { return '<tr><td>' + esc(k) + '</td><td>' + esc(obj[k]) + '</td></tr>'; }).join('') + '</table>';
    }
    function showAnswer(q, a) {
        var h = '<div class="q">' + q + '</div>';
        if (a.kind === 'trace' && a.towards) {
            h += '<div class="cap2">Towards</div>' + hopsHtml(a.towards.map(function (x, i) { return {label: i ? nodeName(x.node) : 'you', snr: x.snr}; }));
            if (a.back && a.back.length) h += '<div class="cap2">Back</div>' + hopsHtml(a.back.map(function (x, i, all) { return {label: i === all.length - 1 ? 'you' : nodeName(x.node), snr: x.snr}; }));
        } else if (a.kind === 'trace') {
            h += '<div class="cap2">There and back</div>' + hopsHtml([{label: 'you'}].concat((a.path || []).map(function (x, i, all) { return {label: x.hash ? '#' + x.hash : (i === all.length - 1 ? 'you' : '?'), snr: x.snr}; })));
        } else if (a.kind === 'telemetry' && a.lpp) {
            var o = {}; a.lpp.forEach(function (x, i) { o[(x.type || 'value') + (o[x.type] !== undefined ? ' ' + i : '')] = x.value; });
            h += table(o);
        } else {
            h += table(a.values);
        }
        $('answer').innerHTML = h;
    }
    document.addEventListener('click', function (e) {
        var b = e.target.closest('[data-ask]');
        if (!b) return;
        var what = b.getAttribute('data-ask'), net = b.getAttribute('data-net'), node = b.getAttribute('data-node'), name = b.getAttribute('data-name');
        var q = esc(what.charAt(0).toUpperCase() + what.slice(1)) + ' · ' + esc(name);
        $('answer').innerHTML = '<div class="q">' + q + '</div><div class="mut">Asking… the answer comes over the air, up to a minute.</div>';
        document.querySelectorAll('[data-ask]').forEach(function (x) { x.disabled = true; });
        var p;
        if (DEMO) {
            p = new Promise(function (res) { setTimeout(function () {
                var a = what === 'status' ? {kind: 'status', values: {bat: 4012, uptime: 864000, noise_floor: -114, last_rssi: -97, last_snr: 6.25, nb_recv: 18233, nb_sent: 9120, airtime: 3021, flood_dups: 812, direct_dups: 40}}
                    : what === 'trace' && net === 'meshcore' ? {kind: 'trace', plan: ['a3', 'd3', 'a3'], path: [{hash: 'a3', snr: 8.5}, {hash: 'd3', snr: 4.25}, {hash: 'a3', snr: 5}, {snr: 9.75}]}
                    : what === 'trace' ? {kind: 'trace', towards: [{node: '!12345678', snr: null}, {node: '!a1b2c370', snr: 6.5}, {node: node, snr: 3.25}], back: [{node: node, snr: null}, {node: '!a1b2c370', snr: 4}, {node: '!12345678', snr: 7.5}]}
                    : what === 'position' ? {kind: 'position', values: {latitude: 59.91, longitude: 10.75, altitude: 112}}
                    : {kind: 'telemetry', values: {battery: 87, voltage: 4.08, ch_util: 12.4, air_util: 2.1, uptime: 340211}};
                res({ok: true, answer: a});
            }, 900); });
        } else {
            p = fetch('/api/mesh2/ask', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({network: net, node: node, what: what})}).then(function (r) { return r.json(); });
        }
        p.then(function (d) {
            if (d && d.ok) showAnswer(q, d.answer || {});
            else $('answer').innerHTML = '<div class="q">' + q + '</div><div class="err">' + esc((d && d.error) || 'No answer') + '</div>';
        }).catch(function () {
            $('answer').innerHTML = '<div class="q">' + q + '</div><div class="err">Could not reach BlueWatch</div>';
        }).then(function () { document.querySelectorAll('[data-ask]').forEach(function (x) { x.disabled = false; }); });
    });

    // ---------------- echoes ----------------
    function loadEchoes() {
        get('/api/mesh2/echoes', demoEchoes).then(function (d) {
            $('echoes').innerHTML = (d.echoes || []).map(function (g) {
                var t0 = g.copies[0] ? g.copies[0].t : g.t;
                return '<div class="ec"><div class="t"><span class="mut num">' + hhmmss(g.t) + '</span>' + netTag(g.network) + '<b>' + esc(g.type) + '</b>' +
                    '<span>' + esc(g.name || short(g.src) || 'unknown sender') + '</span><span class="mut">heard ' + g.copies.length + '×</span></div><div class="cps">' +
                    g.copies.map(function (c, i) {
                        var p = (c.path || []).length ? ' via ' + c.path.map(esc).join(' → ') : (c.hops === 0 ? ' direct' : '');
                        return '<span class="cp"><b>' + (i ? '+' + (c.t - t0).toFixed(1) + ' s' : 'first') + '</b> ' + esc(listener(c.listener)) +
                            (c.hops != null ? ' · ' + c.hops + ' hop' + (c.hops === 1 ? '' : 's') : '') + p + ' · ' + sig(c.rssi, c.snr) + '</span>';
                    }).join('') + '</div></div>';
            }).join('') || '<div class="empty">No packet heard twice yet.</div>';
        }).catch(function () {});
    }

    // ---------------- packets ----------------
    var pkSeq = 0, pkRows = [], pkNet = 'all', pkFirst = false, paused = false, openSeq = null;
    function drawPackets() {
        var rows = pkRows.filter(function (p) { return (pkNet === 'all' || p.network === pkNet) && (!pkFirst || p.copy === 1); });
        $('pk-count').textContent = pkRows.length ? pkRows.length + ' packets in view' + (paused ? ' · paused' : '') : '';
        $('pk-rows').innerHTML = rows.slice().reverse().map(function (p) {
            var who = esc(p.name || short(p.src) || '?') + (p.dst ? ' <span class="mut">→ ' + esc(short(p.dst)) + '</span>' : '');
            var html = '<div class="pk' + (p.copy > 1 ? ' copy' : '') + '" tabindex="0" data-seq="' + p.seq + '"><span class="mut num">' + hhmmss(p.t) + '</span><span>' + netTag(p.network) + ' <span class="mut">' + esc(listener(p.listener).slice(0, 10)) + '</span></span>' +
                '<span class="ty">' + esc(p.type) + (p.copy > 1 ? ' ×' + p.copy : '') + '</span><span class="who">' + who + '</span>' +
                '<span class="opt num">' + (p.hops == null ? '–' : p.hops) + '</span><span class="opt">' + esc((p.path || []).join(' ')) + '</span>' +
                '<span class="num">' + sig(p.rssi, p.snr) + '</span><span class="opt num">' + (p.len || '') + '</span></div>';
            if (openSeq === p.seq) {
                html += '<div class="hex"><div>route ' + esc(p.route || '?') + ' · ' + esc(p.network) + ' · heard by ' + esc(p.listener || '?') + (p.src ? ' · from ' + esc(p.src) : '') + '</div>' +
                    (p.hex ? '<div>' + esc(p.hex.replace(/(..)/g, '$1 ')) + '</div>' : '<div class="mut">no raw bytes (decoded by the node)</div>') + '</div>';
            }
            return html;
        }).join('') || '<div class="empty">Waiting for packets…</div>';
    }
    function loadPackets() {
        if (paused) return;
        get('/api/mesh2/packets?since=' + pkSeq, function () { return demoPackets(pkSeq); }).then(function (d) {
            if (d.seq < pkSeq) pkRows = [];   // BlueWatch restarted
            pkRows = pkRows.concat(d.packets || []).slice(-500);
            pkSeq = d.seq || pkSeq;
            drawPackets();
        }).catch(function () {});
    }
    $('pk-rows').addEventListener('click', function (e) {
        var r = e.target.closest('.pk');
        if (!r) return;
        var s = +r.getAttribute('data-seq');
        openSeq = openSeq === s ? null : s;
        drawPackets();
    });
    $('pk-rows').addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.classList.contains('pk')) e.target.click(); });
    document.querySelectorAll('[data-pn]').forEach(function (b) {
        b.addEventListener('click', function () {
            pkNet = b.getAttribute('data-pn');
            document.querySelectorAll('[data-pn]').forEach(function (x) { x.classList.toggle('on', x === b); });
            drawPackets();
        });
    });
    document.querySelector('[data-pc]').addEventListener('click', function (e) { pkFirst = !pkFirst; e.currentTarget.classList.toggle('on', pkFirst); drawPackets(); });
    $('pk-pause').addEventListener('click', function (e) { paused = !paused; e.currentTarget.classList.toggle('on', paused); e.currentTarget.textContent = paused ? 'Resume' : 'Pause'; drawPackets(); });

    loadHealth(); loadLights(); loadEchoes(); loadPackets();
    setInterval(loadPackets, 3000);
    setInterval(loadEchoes, 10000);
    setInterval(loadHealth, 30000);
    setInterval(loadLights, 60000);
})();
</script>
</body>
</html>
"""
