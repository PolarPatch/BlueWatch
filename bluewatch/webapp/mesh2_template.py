"""The /mesh2 page: a trial copy of the Mesh page with the next mesh
features built in, marked "new". Built from MESH_TEMPLATE at import, so it
follows every change to /mesh. What works here moves to /mesh. Not in the
menu.

Round 3 (wadamesh's mesh diagnostic apps, ideas only): message paths and
home repeaters beside routes and echoes; backbone, flooders, mesh depth,
route flaps, hash clashes and a repeater check as cards; routing facts in
the selected node's panel; a trace when a repeater refuses a status login.
"""

from .mesh_template import MESH_TEMPLATE


def _swap(s: str, old: str, new: str) -> str:
    if s.count(old) != 1:
        raise ValueError(f"Mesh 2: the Mesh page changed near {old[:60]!r}")
    return s.replace(old, new)


NEW = '<span class="badge new">new</span>'

CSS = r"""
    /* Mesh 2 trial: routing (meshroutes.py) */
    .badge.new { border-color: var(--ui-accent, var(--accent-cyan)); color: var(--ui-accent, var(--accent-cyan)); }
    .m2-rt-node { margin-top: 0.5rem; }
    .m2-rt-node .rts { font-size: 0.6rem; color: var(--text-secondary); margin: 0.1rem 0 0.3rem; }
    .m2-rt-node .rts div { padding: 0.08rem 0; border-bottom: 1px solid var(--border-color); }
    .m2-rc table { border-collapse: collapse; width: 100%; font-size: 0.64rem; margin-top: 0.4rem; }
    .m2-rc td { padding: 0.12rem 0.25rem; border-bottom: 1px solid var(--border-color); font-variant-numeric: tabular-nums; }
    .m2-rc td:first-child { color: var(--text-primary); }
    .m2-rc .err { color: var(--accent-red); }
    .m2-depth svg { display: block; width: 100%; height: 64px; margin-bottom: 0.3rem; }
    .m2-wins { display: inline-flex; gap: 0.2rem; }
    .m2-echo.cl .cp[data-key] { cursor: pointer; }
    .chat .m2-card { margin: 0.5rem 0 0; }
    .chat-log .m2-steps[data-route] { margin-top: 0.2rem; cursor: pointer; }
    .chat-log .m2-steps[data-route]:hover b, .chat-log .m2-steps.on b { color: var(--ui-accent, var(--accent-cyan)); }
"""

CARDS = r"""
    <div class="m2-row">
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Backbone</span>""" + NEW + r"""<span class="m2-wins"><button class="chip" type="button" data-rtw="300">5 min</button><button class="chip" type="button" data-rtw="900">15 min</button><button class="chip on" type="button" data-rtw="3600">1 h</button><button class="chip" type="button" data-rtw="86400">24 h</button></span><span class="hint" id="m2-bb-h">repeaters on the paths of relayed floods</span></div>
            <div class="m2-list" id="m2-bb"></div>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Flooders</span>""" + NEW + r"""<span class="hint" id="m2-fl-h">who sends the most, by where it came from</span></div>
            <div class="m2-list" id="m2-fl"></div>
        </div>
        <div class="m2-card m2-depth">
            <div class="m2-head"><span class="cap2">Mesh depth</span>""" + NEW + r"""<span class="hint" id="m2-dp-h">fewest hops to each node, from its adverts</span></div>
            <div id="m2-dp-bars"></div>
            <div class="m2-list" id="m2-dp"></div>
        </div>
    </div>

    <div class="m2-row">
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Route flaps</span>""" + NEW + r"""<span class="hint">nodes whose adverts keep coming by another route</span></div>
            <div class="m2-list" id="m2-fp"></div>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Hash clashes</span>""" + NEW + r"""<span class="hint" id="m2-cl-h">repeaters a one-byte path cannot tell apart</span></div>
            <div class="m2-list" id="m2-cl"></div>
        </div>
        <div class="m2-card m2-rc">
            <div class="m2-head"><span class="cap2">Repeater check</span>""" + NEW + r"""<span class="hint">a trace to each repeater heard in 3 days, one at a time</span></div>
            <div class="m2-ask"><button type="button" class="chip" id="m2-rc-go" title="Sends one trace per repeater (up to 12) from your MeshCore node, under the airtime budget">Check repeaters</button><span class="hint" id="m2-rc-st"></span></div>
            <div id="m2-rc"></div>
        </div>
    </div>

"""

JS = r"""
    // ---------------- Mesh 2 trial: routing (ideas from wadamesh's diagnostic apps) ----------------
    var routing = null, rtWin = 3600, rcTimer = null;
    var NEWB = '<span class="badge new">new</span>';
    function hn(h) { if (h === '') return 'heard directly'; var x = routing && routing.names[h]; return x ? (x.name || '#' + h + (x.n > 1 ? ' (' + x.n + ' repeaters)' : '')) : '#' + h; }
    function hkey(h) { var x = routing && routing.names[h]; return x && x.node ? 'meshcore|' + x.node : null; }
    function pathHtml(p) { return p && p.length ? p.map(function (h) { return esc(hn(h)); }).join(' → ') : 'direct'; }
    function when(t) { var d = new Date(t * 1000), now = new Date(); return (d.toDateString() === now.toDateString() ? '' : (d.getMonth() + 1) + '/' + d.getDate() + ' ') + d.toTimeString().slice(0, 5); }
    function mcNode(id, name) { var k = 'meshcore|' + id; return nodeBy[k] || {key: k, network: 'meshcore', node: id, name: name || id.slice(0, 8)}; }
    function winTxt(s) { return s < 3600 ? s / 60 + ' min' : s / 3600 + ' h'; }
    function plain(key, nm, right) { return key ? '<div class="it" data-key="' + esc(key) + '" tabindex="0"><span class="nm">' + nm + '</span>' + right + '</div>' : '<div class="it" style="cursor:default"><span class="nm">' + nm + '</span>' + right + '</div>'; }
    function renderRouting() {
        var R = routing; if (!R) return;
        var none = function (t) { return '<div class="hint">' + t + '</div>'; };
        var bb = R.backbone || {repeaters: []};
        $('m2-bb-h').textContent = bb.relayed + ' relayed floods in ' + winTxt(R.window_s) + '; share of them each repeater was on';
        $('m2-bb').innerHTML = bb.repeaters.length ? bb.repeaters.map(function (r) {
            return plain(hkey(r.hash), esc(hn(r.hash)), '<span class="v">' + r.packets + ' · ' + r.share + ' %' + (r.last ? ' · last hop ' + r.last : '') + '</span>'); }).join('')
            : none('No relayed flood heard in ' + winTxt(R.window_s) + '.');
        var fl = R.flooders || {origins: []};
        $('m2-fl-h').textContent = fl.packets + ' packets in ' + winTxt(R.window_s);
        $('m2-fl').innerHTML = fl.origins.length ? fl.origins.map(function (g) {
            var nm = g.kind === 'node' ? esc(g.name || g.id.slice(0, 8)) : g.kind === 'sender' ? esc(g.name) + ' <span class="hint">channel</span>'
                : g.kind === 'hint' ? 'key ' + esc(g.id) + ' <span class="hint">one byte: a hint</span>' : g.kind === 'via' ? 'via ' + esc(hn(g.id)) + ' <span class="hint">sender unknown</span>'
                : g.kind === 'direct' ? 'heard directly <span class="hint">sender unknown</span>' : 'unknown';
            return plain(g.kind === 'node' ? 'meshcore|' + g.id : g.kind === 'via' ? hkey(g.id) : null, nm,
                '<span class="v" title="' + esc(g.types.map(function (t) { return t.type + ' ' + t.packets; }).join(', ')) + '">' + g.packets + ' · ' + g.share + ' %</span>'); }).join('')
            : none('Nothing heard in ' + winTxt(R.window_s) + '.');
        var dp = R.depth || {nodes: [], hist: []};
        $('m2-dp-h').textContent = dp.deepest == null ? 'fewest hops to each node, from its adverts' : dp.nodes.length + ' nodes; the farthest ' + dp.deepest + ' hop' + (dp.deepest === 1 ? '' : 's') + ' away';
        if (dp.hist.length) {
            var mx = Math.max.apply(null, dp.hist.map(function (h) { return h.nodes; })) || 1, n = dp.deepest + 1, bw = 300 / Math.max(n, 4), svg = '';
            dp.hist.forEach(function (h) { var hh = h.nodes / mx * 44;
                svg += '<rect x="' + (h.hops * bw + 2).toFixed(1) + '" y="' + (52 - hh).toFixed(1) + '" width="' + (bw - 4).toFixed(1) + '" height="' + hh.toFixed(1) + '" fill="var(--ui-accent, var(--accent-cyan))"><title>' + h.hops + ' hops: ' + h.nodes + ' nodes</title></rect>' +
                    '<text x="' + (h.hops * bw + bw / 2).toFixed(1) + '" y="63" font-size="9" text-anchor="middle" fill="var(--text-secondary)" font-family="ui-monospace,monospace">' + (h.hops === 0 ? 'direct' : h.hops) + ' · ' + h.nodes + '</text>'; });
            $('m2-dp-bars').innerHTML = '<svg viewBox="0 0 300 64" preserveAspectRatio="none" role="img" aria-label="Nodes by fewest hops">' + svg + '</svg>';
        } else $('m2-dp-bars').innerHTML = '';
        $('m2-dp').innerHTML = dp.nodes.length ? dp.nodes.map(function (d) {
            return item(mcNode(d.node, d.name), '<span class="v">' + (d.min === 0 ? 'direct' : d.min + ' hop' + (d.min === 1 ? '' : 's')) + (d.max !== d.min ? ' – ' + d.max : '') + '</span>'); }).join('')
            : none('No advert heard yet. Nodes advertise every few hours.');
        $('m2-fp').innerHTML = (R.flaps || []).length ? R.flaps.map(function (f) {
            return item(mcNode(f.node, f.name), '<span class="v" title="' + f.distinct + ' different routes">' + f.changes + ' of ' + (f.adverts - 1) + ' changed</span>'); }).join('')
            : none('No node has advertised twice yet.');
        var cl = R.clashes || {groups: []};
        $('m2-cl-h').textContent = cl.repeaters + ' repeaters on ' + cl.bytes_used + ' first bytes; ' + (256 - cl.bytes_used) + ' bytes free';
        $('m2-cl').innerHTML = cl.groups.length ? cl.groups.map(function (g) {
            return '<div class="m2-echo cl"><b>#' + esc(g.byte) + '</b> <span class="hint">' + g.members.length + ' repeaters share it; shortest names below</span><div class="cps">' +
                g.members.map(function (m) { return '<span class="cp" data-key="meshcore|' + esc(m.node) + '" tabindex="0"><b>' + esc(m.name || m.node.slice(0, 8)) + '</b> #' + esc(m.short) + '</span>'; }).join('') + '</div></div>'; }).join('')
            : none('Every repeater heard has its own first byte.');
        $('m2-msgpaths').innerHTML = (R.msgpaths || []).length ? R.msgpaths.map(function (s) {
            return '<div class="m2-echo"><b>' + esc(s.sender) + '</b> <span class="hint">' + s.messages + ' message' + (s.messages === 1 ? '' : 's') + ' · ' + s.routes_seen + ' route' + (s.routes_seen === 1 ? '' : 's') + ' · last ' + when(s.t) + '</span><div class="cps">' +
                s.routes.map(function (r) { return '<span class="cp"><b>' + r.messages + '×</b> ' + pathHtml(r.path) + '</span>'; }).join('') + '</div></div>'; }).join('')
            : none('No channel message with a readable sender yet. Senders are read on the public channel and the hashtag channels you listen to.');
        $('m2-homereps').innerHTML = (R.homereps || []).length ? R.homereps.map(function (r) {
            return '<div class="m2-echo"><b>' + esc(hn(r.hash)) + '</b> <span class="hint">' + r.senders.length + ' sender' + (r.senders.length === 1 ? '' : 's') + ' · ' + r.messages + ' messages</span><div class="cps">' +
                r.senders.map(function (s) { return '<span class="cp"><b>' + esc(s.sender) + '</b> ' + s.messages + (s.share < 100 ? ' · ' + s.share + ' % of theirs' : '') + '</span>'; }).join('') + '</div></div>'; }).join('')
            : none('No channel message with a readable sender yet.');
        if (sel) renderSel();
    }
    function routingHtml(n) {
        if (!routing || n.network !== 'meshcore') return '';
        var d = (routing.depth.nodes || []).filter(function (x) { return x.node === n.node; })[0],
            f = (routing.flaps || []).filter(function (x) { return x.node === n.node; })[0],
            g = (routing.clashes.groups || []).filter(function (x) { return x.members.some(function (m) { return m.node === n.node; }); })[0],
            mp = (routing.msgpaths || []).filter(function (x) { return x.sender === n.name; })[0],
            hr = (routing.homereps || []).filter(function (r) { return n.node && r.hash && n.node.indexOf(r.hash) === 0; })[0];
        var rows = [['Depth', d ? (d.min === 0 ? 'direct' : d.min + ' hop' + (d.min === 1 ? '' : 's')) + (d.max !== d.min ? ', up to ' + d.max : '') + ' · ' + d.copies + ' advert copies' : null],
            ['Route', f ? f.changes + ' changes in ' + f.adverts + ' adverts · ' + f.distinct + ' routes' : null],
            ['Path hash', g ? '#' + esc(g.byte) + ' is shared by ' + g.members.length + ' repeaters; #' + esc(g.members.filter(function (m) { return m.node === n.node; })[0].short) + ' names it alone' : null],
            ['Home of', hr ? hr.senders.length + ' sender' + (hr.senders.length === 1 ? '' : 's') + ' (first repeater on their path)' : null]];
        var routes = f ? f.routes : mp ? mp.routes : [];
        if (!rows.some(function (r) { return r[1]; }) && !routes.length) return '';
        return '<div class="m2-rt-node"><div class="cap2">Routing ' + NEWB + '</div>' + kv(rows) +
            (routes.length ? '<div class="cap2">' + (f ? 'Recent advert routes' : 'Message routes') + '</div><div class="rts">' + routes.map(function (r) {
                return '<div>' + (r.t ? when(r.t) + ' · ' : '') + (r.messages ? r.messages + '× · ' : '') + pathHtml(r.path) + '</div>'; }).join('') + '</div>' : '') + '</div>';
    }
    function demoRouting() {
        var now = Date.now() / 1000, ids = {};
        (data.nodes || []).forEach(function (n) { if (n.network === 'meshcore') ids[n.name] = n.node; });
        var A = 'a1', B = 'b2', C = 'c3', F = 'f6', G = '07';
        var names = {}; [['a1', 'Tromsdalstind RPT'], ['b2', 'Fløya Repeater'], ['c3', 'Kvaløya Ridge'], ['f6', 'Harbour Room'], ['07', 'Ringvassøy RPT']].forEach(function (x) { names[x[0]] = {name: x[1], node: ids[x[1]], n: 1}; });
        names['9f'] = {name: null, node: null, n: 2};
        var R = function (m, p) { return {t: now - m * 60, path: p}; };
        return {window_s: rtWin, names: names,
            backbone: {relayed: rtWin >= 3600 ? 212 : Math.round(212 * rtWin / 3600), repeaters: [[A, 168, 79, 121], [B, 97, 46, 61], [C, 52, 25, 18], [G, 31, 15, 0], ['9f', 12, 6, 0], [F, 6, 3, 6]].map(function (r) { return {hash: r[0], packets: Math.round(r[1] * Math.min(1, rtWin / 3600)), share: r[2], last: Math.round(r[3] * Math.min(1, rtWin / 3600))}; })},
            flooders: {packets: 318, origins: [{kind: 'node', id: ids['Sensor Laksvatn'], name: 'Sensor Laksvatn', packets: 74, share: 23, types: [{type: 'ADVERT', packets: 74}]},
                {kind: 'sender', id: 'Hiker-07', name: 'Hiker-07', packets: 41, share: 13, types: [{type: 'CHANNEL MSG', packets: 41}]},
                {kind: 'via', id: G, packets: 38, share: 12, types: [{type: 'CHANNEL DATA', packets: 30}, {type: 'PATH', packets: 8}]},
                {kind: 'hint', id: '#d4', packets: 22, share: 7, types: [{type: 'DIRECT MSG', packets: 14}, {type: 'ACK', packets: 8}]},
                {kind: 'node', id: ids['Tromsdalstind RPT'], name: 'Tromsdalstind RPT', packets: 12, share: 4, types: [{type: 'ADVERT', packets: 12}]},
                {kind: 'direct', id: '', packets: 9, share: 3, types: [{type: 'ACK', packets: 9}]}]},
            depth: {deepest: 3, hist: [{hops: 0, nodes: 3}, {hops: 1, nodes: 2}, {hops: 2, nodes: 1}, {hops: 3, nodes: 1}],
                nodes: [['Tromsdalstind RPT', 0, 1], ['Fløya Repeater', 0, 2], ['Harbour Room', 0, 0], ['Kvaløya Ridge', 1, 2], ['Kystvakt', 1, 3], ['Ringvassøy RPT', 2, 3], ['Sensor Laksvatn', 3, 4]].map(function (x) { return {node: ids[x[0]], name: x[0], min: x[1], max: x[2], copies: 9 + x[2] * 3}; })},
            flaps: [{node: ids['Kystvakt'], name: 'Kystvakt', adverts: 9, changes: 6, distinct: 3, routes: [R(40, [A]), R(220, [B, A]), R(400, [A]), R(580, [C, A]), R(760, [B, A])]},
                {node: ids['Ringvassøy RPT'], name: 'Ringvassøy RPT', adverts: 12, changes: 2, distinct: 2, routes: [R(90, [C, A]), R(270, [C, A]), R(450, ['9f', B])]},
                {node: ids['Tromsdalstind RPT'], name: 'Tromsdalstind RPT', adverts: 14, changes: 0, distinct: 1, routes: [R(30, []), R(210, [])]}],
            clashes: {repeaters: 9, bytes_used: 7, groups: [{byte: 'a1', members: [{node: ids['Tromsdalstind RPT'], name: 'Tromsdalstind RPT', short: 'a1b2', role: 'repeater'}, {node: 'a1f0c2d3e4f50617', name: 'Senja Hub', short: 'a1f0', role: 'repeater'}]},
                {byte: '9f', members: [{node: '9f01aa02bb03cc04', name: 'Malangen RPT', short: '9f01', role: 'repeater'}, {node: '9f7e6d5c4b3a2918', name: 'Balsfjord Room', short: '9f7e', role: 'room server'}]}]},
            msgpaths: [{sender: 'Hiker-07', messages: 14, routes_seen: 3, t: now - 300, routes: [{path: [B, A], messages: 9}, {path: [B], messages: 4}, {path: [C, A], messages: 1}]},
                {sender: 'Kystvakt', messages: 6, routes_seen: 2, t: now - 620, routes: [{path: [A], messages: 5}, {path: [], messages: 1}]},
                {sender: 'Fiskebåt', messages: 3, routes_seen: 1, t: now - 2600, routes: [{path: ['9f', C, A], messages: 3}]}],
            homereps: [{hash: B, messages: 18, senders: [{sender: 'Hiker-07', messages: 13, share: 93}, {sender: 'Turgruppa', messages: 5, share: 100}]},
                {hash: A, messages: 5, senders: [{sender: 'Kystvakt', messages: 5, share: 83}]},
                {hash: '9f', messages: 3, senders: [{sender: 'Fiskebåt', messages: 3, share: 100}]},
                {hash: '', messages: 2, senders: [{sender: 'Kystvakt', messages: 1, share: 17}, {sender: 'Hiker-07', messages: 1, share: 7}]}]};
    }
    function loadRouting() {
        if (DEMO) { routing = demoRouting(); renderRouting(); return; }
        fetch('/api/mesh2/routing?window=' + rtWin).then(function (r) { return r.json(); }).then(function (x) { routing = x; renderRouting(); }).catch(function () {});
    }
    document.querySelectorAll('[data-rtw]').forEach(function (b) {
        b.addEventListener('click', function () { rtWin = +b.dataset.rtw;
            document.querySelectorAll('[data-rtw]').forEach(function (x) { x.classList.toggle('on', x === b); }); loadRouting(); });
    });
    ['m2-bb', 'm2-fl', 'm2-dp', 'm2-fp', 'm2-cl'].forEach(function (id) {
        var el = $(id);
        el.addEventListener('click', function (e) { var it = e.target.closest('[data-key]'); if (it) select(it.dataset.key, true); });
        el.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var it = e.target.closest('[data-key]'); if (it) select(it.dataset.key, true); } });
    });
    function renderRc(st) {
        var rows = st.rows || [];
        $('m2-rc-st').textContent = st.running ? 'checking ' + (rows.length + 1) + ' of ' + st.total + '…' : rows.length ? 'done: ' + rows.filter(function (r) { return r.ok; }).length + ' of ' + rows.length + ' answered' : '';
        $('m2-rc-go').disabled = !!st.running;
        $('m2-rc').innerHTML = rows.length ? '<table><tr><td class="hint">Repeater</td><td class="hint">hops</td><td class="hint">there</td><td class="hint">back</td><td class="hint">time</td></tr>' + rows.map(function (r) {
            return '<tr><td>' + esc(r.name || r.node.slice(0, 8)) + '</td>' + (r.ok ? '<td>' + r.hops + '</td><td>' + (r.at_target == null ? '–' : (+r.at_target).toFixed(1) + ' dB') + '</td><td>' + (r.back_here == null ? '–' : (+r.back_here).toFixed(1) + ' dB') + '</td><td>' + (r.rtt_ms / 1000).toFixed(1) + ' s</td>'
                : '<td colspan="4" class="err">' + esc(r.error || 'no answer') + '</td>') + '</tr>'; }).join('') + '</table>'
            : '<div class="hint">Sends one trace per repeater from your MeshCore node, along its known route and back. "There" is how well the repeater heard the hop before it, "back" how well your node heard the answer.</div>';
    }
    function pollRc() {
        fetch('/api/mesh2/repcheck').then(function (r) { return r.json(); }).then(function (st) { renderRc(st); clearTimeout(rcTimer); if (st.running) rcTimer = setTimeout(pollRc, 3000); }).catch(function () {});
    }
    $('m2-rc-go').addEventListener('click', function () {
        if (DEMO) {
            var demoRows = [{node: 'a1b2c3d4e5f60708', name: 'Tromsdalstind RPT', ok: true, hops: 1, at_target: 9.5, back_here: 8.25, rtt_ms: 1840},
                {node: 'b2c3d4e5f6070819', name: 'Fløya Repeater', ok: true, hops: 1, at_target: 4.25, back_here: 6, rtt_ms: 2210},
                {node: 'c3d4e5f60718293a', name: 'Kvaløya Ridge', ok: true, hops: 2, at_target: -3.5, back_here: 7.75, rtt_ms: 4920},
                {node: '0718293041526374', name: 'Ringvassøy RPT', ok: false, error: 'no answer'}], st = {running: true, total: 4, rows: []};
            (function step() { renderRc(st); if (st.rows.length < demoRows.length) { setTimeout(function () { st.rows.push(demoRows[st.rows.length]); st.running = st.rows.length < demoRows.length; step(); }, 700); } })();
            return;
        }
        $('m2-rc-go').disabled = true;
        fetch('/api/mesh2/repcheck', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'}).then(function (r) { return r.json(); }).then(function (d) {
            if (!d.ok) { $('m2-rc-go').disabled = false; $('m2-rc-st').textContent = d.error || 'Could not start'; return; }
            pollRc();
        }).catch(function () { $('m2-rc-go').disabled = false; $('m2-rc-st').textContent = 'Could not reach BlueWatch'; });
    });
    if (!DEMO) pollRc(); else renderRc({rows: []});
    // Each MeshCore message's way through the repeaters, under its text in the chat.
    function fuseRoutes() {
        var box = document.getElementById('list-meshcore'), src = $('m2-routes');
        if (!box || !data || !src) return;
        box.querySelectorAll('.m2-steps[data-route]').forEach(function (x) { x.remove(); });
        var byId = {}, byKey = {};
        box.querySelectorAll('.msg[data-mid]').forEach(function (r) { byId[r.dataset.mid] = r; byKey[r.dataset.mkey] = r; });
        (data.routes || []).forEach(function (rt, i) {
            var r = byId[rt.id] || byKey[(rt.sender || '') + '|' + (rt.text || '')], st = src.querySelector('[data-route="' + i + '"] .m2-steps');
            if (!r || !st) return;
            var d = st.cloneNode(true); d.dataset.route = i; d.tabIndex = 0; d.title = 'Show this route on the map';
            if (route === rt) d.classList.add('on');
            (r.children[2] || r).appendChild(d);
        });
    }
    document.addEventListener('bw-chat', fuseRoutes);
    function chatRoute(e) {
        var it = e.target.closest('.m2-steps[data-route]'); if (!it) return;
        var r = $('m2-routes').querySelector('.it[data-route="' + it.dataset.route + '"]'); if (r) r.click();
    }
    $('list-meshcore').addEventListener('click', chatRoute);
    $('list-meshcore').addEventListener('keydown', function (e) { if (e.key === 'Enter') chatRoute(e); });

"""


def _build() -> str:
    s = MESH_TEMPLATE
    s = _swap(s, "<title>BlueWatch - Mesh</title>", "<title>BlueWatch - Mesh 2</title>")
    s = _swap(s, "<h1>Mesh</h1>", "<h1>Mesh 2</h1>")
    s = _swap(s, '<p class="note">Messages on the public Meshtastic and MeshCore channels, read from your own node. Direct messages and private channels are never logged.</p>',
              '<p class="note">Trial copy of the Mesh page. New here: routing views after wadamesh: message paths, home repeaters, backbone, flooders, mesh depth, route flaps, hash clashes and a repeater check, marked new.</p>')
    s = s.replace("</style>", CSS + "</style>", 1)
    # chat rows carry their message id; the chat says when it has redrawn
    s = _swap(s, "mine.forEach(function(m) { var r = row(m);",
              "mine.forEach(function(m) { var r = row(m); r.dataset.mid = m.id; r.dataset.mkey = (m.sender_name || '') + '|' + (m.text || '').slice(0, 140);")
    s = _swap(s, "            more.style.display = msgs.length >= 200 ? '' : 'none';\n",
              "            more.style.display = msgs.length >= 200 ? '' : 'none';\n            document.dispatchEvent(new Event('bw-chat'));\n")
    s = _swap(s, "    function renderRoutes() {\n", "    function renderRoutes() {\n        setTimeout(fuseRoutes, 0);\n")
    # Routes now sit in the chat itself; the card keeps echoes, paths and home repeaters
    s = _swap(s, '<span class="cap2">Routes</span><span class="m2-tabs"><button class="chip on" type="button" data-rtab="routes">Routes</button><button class="chip" type="button" data-rtab="echoes">Echoes</button>',
              '<span class="cap2">Paths</span><span class="m2-tabs"><button class="chip on" type="button" data-rtab="echoes">Echoes</button>')
    s = _swap(s, '<span class="hint" id="m2-rt-hint">MeshCore messages and the repeaters that carried them; click one to draw it</span>',
              '<span class="hint" id="m2-rt-hint">the same packet heard more than once: through other repeaters, or by another listener</span>')
    s = _swap(s, '<div class="m2-list" id="m2-routes"></div>\n            <div class="m2-list" id="m2-echoes" hidden></div>',
              '<div class="m2-list" id="m2-routes" hidden></div>\n            <div class="m2-list" id="m2-echoes"></div>')
    # Routes card: two more tabs
    s = _swap(s, '<button class="chip on" type="button" data-rtab="echoes">Echoes</button></span>',
              '<button class="chip on" type="button" data-rtab="echoes">Echoes</button><button class="chip" type="button" data-rtab="msgpaths">Message paths</button><button class="chip" type="button" data-rtab="homereps">Home repeaters</button></span>' + NEW)
    s = _swap(s, '<div class="m2-list" id="m2-echoes"></div>',
              '<div class="m2-list" id="m2-echoes"></div>\n            <div class="m2-list" id="m2-msgpaths" hidden></div>\n            <div class="m2-list" id="m2-homereps" hidden></div>')
    s = _swap(s, "$('m2-routes').hidden = t !== 'routes'; $('m2-echoes').hidden = t !== 'echoes';\n"
                 "            $('m2-rt-hint').textContent = t === 'routes' ? 'MeshCore messages and the repeaters that carried them; click one to draw it'\n"
                 "                : 'the same packet heard more than once: through other repeaters, or by another listener';",
              "['routes', 'echoes', 'msgpaths', 'homereps'].forEach(function (k) { $('m2-' + k).hidden = t !== k; });\n"
              "            $('m2-rt-hint').textContent = {routes: 'MeshCore messages and the repeaters that carried them; click one to draw it',\n"
              "                echoes: 'the same packet heard more than once: through other repeaters, or by another listener',\n"
              "                msgpaths: 'every route each channel sender\\'s messages took, most used first',\n"
              "                homereps: 'the first repeater on each sender\\'s path: the one nearest them'}[t];")
    # Routes and echoes move into the MeshCore chat box, alerts and feed
    # into the Meshtastic one; the row under the map goes.
    start = s.index('    <div class="m2-row">\n        <div class="m2-card m2-route" style="grid-column: span 2">')
    end = s.index('    <div class="m2-row">', start + 10)
    row = s[start:end]
    route = row[row.index('        <div class="m2-card m2-route"'):row.index('        <div class="m2-card m2-alerts">')]
    alerts = row[row.index('        <div class="m2-card m2-alerts">'):row.rindex('    </div>')]
    s = s[:start] + s[end:]
    route = route.replace(' style="grid-column: span 2"', '')
    s = _swap(s, '<div class="chat-msg" id="msg-meshcore"></div>\n', '<div class="chat-msg" id="msg-meshcore"></div>\n' + route)
    s = _swap(s, '<div class="chat-msg" id="msg-meshtastic"></div>\n', '<div class="chat-msg" id="msg-meshtastic"></div>\n' + alerts)
    # new cards before Records
    s = _swap(s, '    <div class="m2-row">\n        <div class="m2-card">\n            <div class="m2-head"><span class="cap2">Records</span>',
              CARDS + '    <div class="m2-row">\n        <div class="m2-card">\n            <div class="m2-head"><span class="cap2">Records</span>')
    # node panel, answers, loading
    s = _swap(s, "askButtons(n) + '<div id=\"m2-hist\"></div>';", "routingHtml(n) + askButtons(n) + '<div id=\"m2-hist\"></div>';")
    s = _swap(s, "    function showAnswer(a) {\n        var h = '';", "    function showAnswer(a) {\n        var h = a.note ? '<div class=\"hint\">' + esc(a.note) + '</div>' : '';")
    s = _swap(s, "    function loadExtra() {\n", JS + "    function loadExtra() {\n        loadRouting();\n")
    return s


MESH2_TEMPLATE = _build()
