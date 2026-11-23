"""The /mesh page: messages on public Meshtastic and MeshCore channels,
read from the operator's own node. See meshlog.py."""

MESH_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
<script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BlueWatch - Mesh</title>
<style>
    :root {
        --bg-primary: #0d1117; --bg-panel: #161b22; --bg-tertiary: #1c232c; --bg-hover: #242c37;
        --text-primary: #e6edf3; --text-secondary: #a6afb9; --text-muted: #7d8590;
        --border-color: #30363d; --accent-blue: #2563eb; --accent-cyan: #38bdf8; --accent-red: #f85149; --accent-amber: #f59e0b;
        --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
    }
    [data-theme="light"] {
        --bg-primary: #f5f5f5; --bg-panel: #ffffff; --bg-tertiary: #ececec; --bg-hover: #dedede;
        --text-primary: #1a1a1a; --text-secondary: #555555; --text-muted: #888888; --border-color: #d0d0d0;
        --accent-cyan: #0284c7;
    }
    [data-theme="cyberpunk"] {
        --bg-primary: #060410; --bg-panel: #0a0d12; --bg-tertiary: #0d1117; --bg-hover: #131a24;
        --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e;
        --border-color: #16222e; --accent-blue: #4f8cff; --accent-cyan: #22d3ee; --accent-red: #ff1a8c; --accent-amber: #ffcb47;
    }
    [data-theme="cyberpunk"] body {
        background-image: radial-gradient(circle at 15% 0%, rgba(34, 211, 238, 0.05), transparent 45%),
                           radial-gradient(circle at 85% 100%, rgba(255, 26, 140, 0.04), transparent 45%),
                           repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.012) 0px, rgba(255, 255, 255, 0.012) 1px, transparent 1px, transparent 3px);
    }
    [data-theme="cyberpunk"] .head h1, [data-theme="cyberpunk"] .brand-text, [data-theme="cyberpunk"] .big {
        text-shadow: 0 0 10px rgba(34, 211, 238, 0.35);
    }
    [data-theme="cyberpunk"] .card { border-radius: 4px; position: relative; }
    [data-theme="cyberpunk"] .card::before { content: ''; position: absolute; top: -1px; left: -1px; width: 0.6rem; height: 0.6rem;
        border-top: 2px solid var(--accent-cyan); border-left: 2px solid var(--accent-cyan); }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); font-size: 13px; line-height: 1.5; min-height: 100vh; }
    .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.6rem 1rem; background: var(--bg-panel); border-bottom: 1px solid var(--border-color); }
    .topbar-left { display: flex; align-items: center; gap: 1.5rem; }
    .brand { display: flex; align-items: center; gap: 0.5rem; text-decoration: none; color: inherit; }
    .brand-icon { color: var(--accent-blue); width: 1.1rem; height: 1.1rem; }
    .brand-text { font-weight: 700; font-size: 0.9rem; letter-spacing: 0.05em; color: var(--accent-blue); }
    .brand-text span { color: #ffffff; }
    [data-theme="light"] .brand-text span, [data-theme="cyberpunk"] .brand-text span { color: var(--text-primary); }
    .nav { display: flex; gap: 0.25rem; flex-wrap: wrap; }
    .nav-link { color: var(--text-secondary); text-decoration: none; padding: 0.35rem 0.7rem; border-radius: 6px; font-size: 0.75rem; }
    .nav-link:hover { color: var(--text-primary); background: var(--bg-tertiary); }
    .nav-link.active { color: var(--text-primary); background: var(--bg-tertiary); }
    [data-theme="cyberpunk"] .nav-link { border-bottom: 2px solid transparent; }
    [data-theme="cyberpunk"] .nav-link.active { border-bottom-color: var(--accent-red); border-radius: 6px 6px 0 0; }
    .theme-toggle { background: transparent; border: 1px solid var(--border-color); color: var(--text-secondary); border-radius: 6px; padding: 0.25rem 0.5rem; cursor: pointer; font-family: var(--font-mono); }

    .page { padding: 1rem; max-width: 1400px; margin: 0 auto; }
    .head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 0.75rem 1.5rem; margin-bottom: 1rem; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }
    .btn { background: var(--bg-tertiary); border: 1px solid var(--border-color); color: var(--text-secondary); border-radius: 6px; padding: 0.3rem 0.7rem; font-family: var(--font-mono); font-size: 0.72rem; cursor: pointer; }
    .btn:hover { background: var(--bg-hover); }
    .btn.on { color: var(--accent-cyan); border-color: var(--accent-cyan); }
    .controls { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .search { background: var(--bg-panel); border: 1px solid var(--border-color); color: var(--text-primary); border-radius: 6px; padding: 0.3rem 0.6rem; font-family: var(--font-mono); font-size: 0.72rem; width: 14rem; max-width: 100%; }
    .cards { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.75rem; margin-bottom: 0.75rem; }
    @media (max-width: 700px) { .cards { grid-template-columns: 1fr; } }
    .card { background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.8rem 1rem; min-width: 0; }
    .cap { font-size: 0.6rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.06em; }
    .big { font-size: 1.7rem; font-weight: 700; line-height: 1.1; font-variant-numeric: tabular-nums; color: var(--accent-cyan); margin-top: 0.2rem; }
    .sub { font-size: 0.7rem; color: var(--text-muted); margin-top: 0.2rem; overflow-wrap: anywhere; }
    .dot { display: inline-block; width: 0.5rem; height: 0.5rem; border-radius: 50%; background: var(--text-muted); margin-right: 0.35rem; vertical-align: middle; }
    .dot.ok { background: #3fb950; }
    .dot.bad { background: var(--accent-amber); }
    .settings { margin-bottom: 0.75rem; }
    .settings summary { cursor: pointer; font-size: 0.72rem; color: var(--text-secondary); }
    .settings .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: 0.75rem; margin-top: 0.6rem; }
    .settings label { display: block; font-size: 0.65rem; color: var(--text-secondary); margin-bottom: 0.2rem; }
    .settings input { width: 100%; background: var(--bg-primary); border: 1px solid var(--border-color); color: var(--text-primary); border-radius: 6px; padding: 0.35rem 0.55rem; font-family: var(--font-mono); font-size: 0.72rem; }
    .settings .hint { font-size: 0.65rem; color: var(--text-muted); margin-top: 0.25rem; }
    .settings .row { display: flex; align-items: center; gap: 0.75rem; margin-top: 0.7rem; flex-wrap: wrap; }
    .msg-saved { font-size: 0.7rem; color: var(--text-muted); }
    .list { background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 10px; }
    .msg { display: grid; grid-template-columns: 7.5rem 6.5rem 1fr auto; gap: 0.75rem; padding: 0.55rem 1rem; border-bottom: 1px solid var(--border-color); align-items: baseline; }
    .msg:last-child { border-bottom: none; }
    .chats { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
    @media (max-width: 1000px) { .chats { grid-template-columns: 1fr; } }
    .chat { display: flex; flex-direction: column; min-width: 0; }
    .chat-head { display: flex; align-items: center; justify-content: space-between; gap: .5rem; padding: .4rem .2rem; font-size: .8rem; }
    .chat-tools { display: flex; align-items: center; gap: .4rem; }
    .mention { color: var(--accent-cyan); font-weight: 600; }
    .msg.to-us { box-shadow: inset 2px 0 0 var(--accent-cyan); }
    .chat-chan { background: var(--bg-primary); color: var(--text-primary); border: 1px solid var(--border-color); font-size: .72rem; padding: .2rem .4rem; }
    .chat-log { height: 26rem; overflow-y: auto; display: flex; flex-direction: column; }
    .chat-log .msg { grid-template-columns: 4.2rem 1fr auto; }
    .chat-log .msg .net { display: none; }
    .chat-log .msg.mine .who { color: var(--accent-cyan, #22d3ee); }
    .chat-send { display: flex; gap: .4rem; margin-top: .45rem; }
    .chat-send input { flex: 1; min-width: 0; background: var(--bg-primary); color: var(--text-primary); border: 1px solid var(--border-color); padding: .45rem .6rem; font-size: .78rem; }
    .chat-msg { font-size: .68rem; color: var(--text-muted); min-height: 1rem; margin-top: .25rem; }
    @media (max-width: 800px) { .msg { grid-template-columns: 1fr; gap: 0.15rem; } }
    .when { color: var(--text-muted); font-size: 0.7rem; font-variant-numeric: tabular-nums; }
    .net { font-size: 0.65rem; border: 1px solid var(--border-color); border-radius: 4px; padding: 0 0.35rem; color: var(--text-secondary); justify-self: start; }
    .net.meshtastic { color: #3fb950; border-color: #3fb950; }
    .net.meshcore { color: var(--accent-cyan); border-color: var(--accent-cyan); }
    .who { font-weight: 600; color: var(--text-primary); }
    .chan { color: var(--text-muted); font-size: 0.7rem; margin-left: 0.4rem; }
    .text { margin-top: 0.1rem; white-space: pre-wrap; overflow-wrap: anywhere; }
    .sig { color: var(--text-muted); font-size: 0.65rem; text-align: right; white-space: nowrap; }
    .empty { padding: 1.5rem 1rem; color: var(--text-muted); font-size: 0.75rem; }
    .more { margin: 0.75rem 0; text-align: center; }
    .nodes-head { display: flex; align-items: center; justify-content: space-between; gap: .5rem; flex-wrap: wrap; margin: 1.1rem 0 .4rem; }
    .nodes-head b { font-size: .8rem; }
    .nodes-head .sub { margin: 0; }
    .node { display: grid; grid-template-columns: minmax(10rem, 1.6fr) 6.5rem 7rem 5rem 8rem 4.5rem minmax(8rem, 1fr) 5.5rem; gap: .6rem; padding: .45rem 1rem; border-bottom: 1px solid var(--border-color); align-items: baseline; font-size: .74rem; }
    .node:last-child { border-bottom: none; }
    .node.h { color: var(--text-muted); font-size: .62rem; text-transform: uppercase; letter-spacing: .06em; }
    .node .nm { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .node .id { color: var(--text-muted); font-size: .66rem; margin-left: .35rem; font-weight: 400; }
    .node .num { font-variant-numeric: tabular-nums; color: var(--text-secondary); }
    .node .pos a { color: var(--text-secondary); }
    .node .direct { color: #3fb950; }
    .nodes-list { max-height: 30rem; overflow-y: auto; }
    @media (max-width: 900px) { .node { grid-template-columns: 1fr auto; } .node .opt { display: none; } .node.h { display: none; } }
    .about { margin-top: 0.75rem; color: var(--text-muted); font-size: 0.72rem; max-width: 60rem; }
    .about p + p { margin-top: 0.4rem; }
</style>
</head>
<body>
<header class="topbar">
    <div class="topbar-left">
        <a href="/" class="brand">
            <svg class="brand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg>
            <span class="brand-text">Blue<span>Watch</span></span>
        </a>
        <nav class="nav">
            <a href="/" class="nav-link">Dashboard</a>
            <a href="/all" class="nav-link">All devices</a>
            <a href="/radar" class="nav-link">Radar</a>
            <a href="/crowd" class="nav-link">Crowd</a>
            <a href="/mesh" class="nav-link active">Mesh</a>
            <a href="/rf" class="nav-link">RF log</a>
            <a href="/settings" class="nav-link">Config</a>
        </nav>
    </div>
    <button class="theme-toggle" id="theme-toggle" title="Cycle theme: dark / light / cyberpunk">&#9889;</button>
</header>

<div class="page">
    <div class="head">
        <div>
            <h1>Mesh</h1>
            <p class="note">Messages on the public Meshtastic and MeshCore channels, read from your own node. Direct messages and private channels are never logged.</p>
        </div>
        <div class="controls">
            <input class="search" id="search" type="search" placeholder="Search text or sender">
        </div>
    </div>

    <div class="cards">
        <div class="card"><div class="cap">Meshtastic</div><div class="big" id="count-meshtastic">&ndash;</div><div class="sub" id="sub-meshtastic">messages last 24 h</div><div class="sub" id="status-meshtastic"></div></div>
        <div class="card"><div class="cap">MeshCore</div><div class="big" id="count-meshcore">&ndash;</div><div class="sub" id="sub-meshcore">messages last 24 h</div><div class="sub" id="status-meshcore"></div></div>
    </div>

    <div class="card" id="sniffer-card" style="display:none; margin-bottom: 0.75rem;"><div class="cap">LoRa listeners</div><div id="sniffer-status"></div></div>


    <div class="chats">
        <section class="chat" data-chat="meshtastic">
            <div class="chat-head"><b>Meshtastic</b><select class="chat-chan" id="chan-meshtastic" title="Channel"></select></div>
            <div class="list chat-log" id="list-meshtastic"><div class="empty">Loading&hellip;</div></div>
            <form class="chat-send" data-send="meshtastic"><input maxlength="200" placeholder="Reply on Meshtastic as …" autocomplete="off"><button class="btn" type="submit">Send</button></form>
            <div class="chat-msg" id="msg-meshtastic"></div>
        </section>
        <section class="chat" data-chat="meshcore">
            <div class="chat-head"><b>MeshCore</b><span class="chat-tools"><button class="btn" type="button" id="advert" title="The node sends one advert with its name and key, so other nodes list it">Send advert</button><select class="chat-chan" id="chan-meshcore" title="Channel"></select></span></div>
            <div class="list chat-log" id="list-meshcore"><div class="empty">Loading&hellip;</div></div>
            <form class="chat-send" data-send="meshcore"><input maxlength="120" placeholder="Reply on MeshCore as …" autocomplete="off"><button class="btn" type="submit">Send</button></form>
            <div class="chat-msg" id="msg-meshcore"></div>
        </section>
    </div>
    <div class="more"><button class="btn" id="more" style="display:none;">Older messages</button></div>

    <div class="nodes-head">
        <div><b>Nodes heard</b> <span class="sub" id="nodes-sum"></span></div>
        <div class="controls">
            <button class="btn on" data-nodes="">All</button>
            <button class="btn" data-nodes="meshtastic">Meshtastic</button>
            <button class="btn" data-nodes="meshcore">MeshCore</button>
        </div>
    </div>
    <div class="list nodes-list" id="nodes"><div class="empty">Loading&hellip;</div></div>
    <div id="list" hidden></div>

    <details class="card settings" id="settings">
        <summary>Node connection</summary>
        <form id="settings-form">
            <div class="grid">
                <div>
                    <label for="set-meshtastic">Meshtastic node</label>
                    <input id="set-meshtastic" placeholder="/dev/ttyUSB0 or tcp:192.168.1.50" autocomplete="off">
                    <div class="hint">USB serial port, or tcp:host for a node with Wi-Fi (port 4403). Empty = off.</div>
                </div>
                <div>
                    <label for="set-meshcore">MeshCore companion</label>
                    <input id="set-meshcore" placeholder="/dev/ttyACM0 or tcp:192.168.1.60" autocomplete="off">
                    <div class="hint">USB serial companion, or tcp:host for a Wi-Fi companion (port 5000). Empty = off.</div>
                </div>
                <div>
                    <label for="set-sniffers">LoRa listener boards</label>
                    <textarea id="set-sniffers" rows="2" placeholder="tcp:192.168.1.70&#10;/dev/ttyUSB1" style="width:100%; background: var(--bg-primary); border: 1px solid var(--border-color); color: var(--text-primary); border-radius: 6px; padding: 0.35rem 0.55rem; font-family: var(--font-mono); font-size: 0.72rem;"></textarea>
                    <div class="hint">Heltec V3 boards running the bluewatch-lora firmware. They only listen, except a reply you send from this page (firmware 0.3+). One per line, USB or tcp:host (port 5050).</div>
                </div>
                <div>
                    <label for="set-hashtags">MeshCore #hashtag channels</label>
                    <input id="set-hashtags" placeholder="#norway #oslo" autocomplete="off">
                    <div class="hint">Decrypted by the listeners besides Public. Their keys come from the name, so anyone can read them.</div>
                </div>
                <div>
                    <label for="set-keep">Keep messages (days, 0 = forever)</label>
                    <input id="set-keep" type="number" min="0" max="3650" value="90">
                </div>
            </div>
            <div class="row"><button class="btn" type="submit">Save</button><span class="msg-saved" id="saved"></span></div>
        </form>
    </details>

    <div class="about">
        <p>BlueWatch only sends when you press Send: one short reply on a public channel, through your LoRa listener board (bluewatch-lora 0.3+, its own LoRa chip), or else your own Meshtastic or MeshCore node. At most one message every 5 seconds and 10 % airtime per hour. The node name, region and preset are in Config &gt; Mesh. The node itself still does what its firmware is set to do: a Meshtastic node sends its own node info and a MeshCore companion its adverts.</p>
        <p>Logged: Meshtastic channels with no key or the published default key, MeshCore's Public channel and #hashtag channels. Needs the optional Python packages: pip install meshtastic and/or meshcore.</p>
        <p>Nodes heard: every Meshtastic packet names its sender, and names, role and position come from node info on the default channels. A MeshCore node shows up when it sends an advert, and only when the advert's signature checks out. Hops 0 = heard directly; a relayed node is somewhere in the mesh, and its signal is that of the repeater. Positions are what the node gives out about itself. Packets that came over the internet (MQTT) are left out.</p>
        <p>LoRa listener boards receive, and BlueWatch decrypts the public channels with their published keys. One board hears one setting (Meshtastic LongFast 869.525 MHz or MeshCore EU/UK Narrow 869.618 MHz), so use one per network, or let one alternate with "hop on". A message heard by both a node and a listener is stored once.</p>
    </div>
</div>

<script>
    function themeIcon() {
        var t = document.documentElement.getAttribute('data-theme');
        document.getElementById('theme-toggle').textContent = t === 'light' ? '☽' : (t === 'cyberpunk' ? '⚡' : '☀');
    }
    document.getElementById('theme-toggle').onclick = function() {
        var order = ['dark', 'light', 'cyberpunk'];
        var cur = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
        var next = order[(order.indexOf(cur) + 1) % order.length];
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('bluewatch_theme', next); } catch (e) {}
        themeIcon();
    };
    themeIcon();

    var net = '', query = '', oldest = null;
    var list = document.getElementById('list'), more = document.getElementById('more');

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text !== undefined && text !== null) e.textContent = text;
        return e;
    }
    function when(ts) {
        var d = new Date(ts), now = new Date();
        var hm = d.toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
        return d.toDateString() === now.toDateString() ? hm : d.toLocaleDateString([], {day: 'numeric', month: 'short'}) + ' ' + hm;
    }
    function row(m) {
        var r = el('div', 'msg');
        var w = el('span', 'when', when(m.received_at));
        w.title = new Date(m.received_at).toLocaleString();
        r.appendChild(w);
        r.appendChild(el('span', 'net ' + (m.network === 'meshcore' ? 'meshcore' : 'meshtastic'), m.network === 'meshcore' ? 'MeshCore' : 'Meshtastic'));
        var body = el('div');
        var who = el('span', 'who', m.sender_name || m.sender_id || 'unknown');
        if (m.sender_id && m.sender_name) who.title = m.sender_id;
        body.appendChild(who);
        body.appendChild(el('span', 'chan', /^#/.test(m.channel || '') ? m.channel : '#' + (m.channel || m.channel_idx)));
        body.appendChild(mentionText(m.text, r));
        r.appendChild(body);
        var sig = [];
        if (m.rssi !== null && m.rssi !== undefined) sig.push(Math.round(m.rssi) + ' dBm');
        if (m.snr !== null && m.snr !== undefined) sig.push('SNR ' + Number(m.snr).toFixed(1));
        if (m.hops !== null && m.hops !== undefined) sig.push(m.hops + (m.hops === 1 ? ' hop' : ' hops'));
        if (m.repeats) sig.push('heard ' + m.repeats + '\u00d7 more' + (/ \(sent\)$/.test(m.sender_name || '') ? ' (repeated)' : ''));
        r.appendChild(el('span', 'sig', sig.join('  ')));
        return r;
    }
    // "@[Name]" (how MeshCore apps address a node) as a highlighted name;
    // a message to this node gets a line on the left.
    function myNames() {
        var out = [];
        if (meshCfg.node_name) out.push(meshCfg.node_name.toLowerCase());
        if (window.meshcoreName) out.push(window.meshcoreName.toLowerCase());
        return out;
    }
    function mentionText(text, row) {
        var box = el('div', 'text'), re = /@\[([^\]]{1,40})\]/g, last = 0, m, mine = myNames();
        while ((m = re.exec(text || '')) !== null) {
            if (m.index > last) box.appendChild(document.createTextNode(text.slice(last, m.index)));
            var tag = el('span', 'mention', '@' + m[1]);
            if (mine.indexOf(m[1].toLowerCase()) >= 0) { tag.title = 'to this node'; row.classList.add('to-us'); }
            box.appendChild(tag);
            last = re.lastIndex;
        }
        if (last < (text || '').length) box.appendChild(document.createTextNode(text.slice(last)));
        return box;
    }
    function statusLine(id, text) {
        var box = document.getElementById(id);
        box.textContent = '';
        var dot = el('span', 'dot' + (/^connected/.test(text) ? ' ok' : (text === 'off' ? '' : ' bad')));
        box.appendChild(dot);
        box.appendChild(document.createTextNode(text === 'off' ? 'not set up' : text));
    }
    function url(before) {
        var p = new URLSearchParams();
        if (net) p.set('network', net);
        if (query) p.set('q', query);
        if (before) p.set('before', before);
        return '/api/mesh/messages?' + p.toString();
    }
    function load(append) {
        fetch(url(append ? oldest : null)).then(function(r) { return r.json(); }).then(function(data) {
            ['meshtastic', 'meshcore'].forEach(function(n) {
                var c = (data.counts || {})[n] || {messages: 0, senders: 0};
                document.getElementById('count-' + n).textContent = c.messages;
                document.getElementById('sub-' + n).textContent = 'messages last 24 h, from ' + c.senders + (c.senders === 1 ? ' sender' : ' senders');
                statusLine('status-' + n, (data.status || {})[n] || 'off');
                if (n === 'meshcore') { var mm = /^connected as (.+?), public channels/.exec((data.status || {}).meshcore || ''); window.meshcoreName = mm ? mm[1] : ''; }
            });
            var sn = Object.keys(data.status || {}).filter(function(k) { return k.indexOf('sniffer ') === 0; });
            var box = document.getElementById('sniffer-status');
            box.textContent = '';
            sn.forEach(function(k) {
                var d = el('div', 'sub');
                d.appendChild(el('b', null, k.slice(8) + ': '));
                box.appendChild(d);
                var span = el('span');
                d.appendChild(span);
                var id = 'sn-' + Math.random().toString(36).slice(2);
                span.id = id;
                statusLine(id, data.status[k]);
            });
            document.getElementById('sniffer-card').style.display = sn.length ? '' : 'none';
            var msgs = data.messages || [];
            if (msgs.length) oldest = msgs[msgs.length - 1].id;
            ['meshtastic', 'meshcore'].forEach(function(n) {
                var box = document.getElementById('list-' + n), atBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 40;
                var mine = msgs.filter(function(m) { return m.network === n; });
                if (!append) box.textContent = '';
                if (!append && !mine.length) box.appendChild(el('div', 'empty', query ? 'No messages match.' : 'No messages yet. Connect a node or a LoRa listener under Node connection.'));
                mine.slice().reverse().forEach(function(m) { var r = row(m); if (/ \(sent\)$/.test(m.sender_name || '')) r.classList.add('mine');
                    if (append) box.insertBefore(r, box.firstChild); else box.appendChild(r); });
                var chans = {}; mine.forEach(function(m) { if (m.channel) chans[m.channel] = 1; });
                var sel = document.getElementById('chan-' + n), cur = sel.value;
                var opts = Object.keys(chans); var def = n === 'meshtastic' ? (meshCfg.meshtastic_channel || 'LongFast') : 'Public';
                if (opts.indexOf(def) < 0) opts.unshift(def);
                sel.innerHTML = opts.map(function(c) { return '<option>' + c.replace(/[<>&"]/g, '') + '</option>'; }).join('');
                if (cur && opts.indexOf(cur) >= 0) sel.value = cur;
                if (!append && atBottom) box.scrollTop = box.scrollHeight;
            });
            more.style.display = msgs.length >= 200 ? '' : 'none';
        }).catch(function() {});
    }
    document.querySelectorAll('[data-net]').forEach(function(b) {
        b.addEventListener('click', function() {
            net = b.getAttribute('data-net');
            document.querySelectorAll('[data-net]').forEach(function(x) { x.classList.toggle('on', x === b); });
            load(false);
        });
    });
    var timer = null;
    document.getElementById('search').addEventListener('input', function(e) {
        clearTimeout(timer);
        timer = setTimeout(function() { query = e.target.value.trim(); load(false); }, 300);
    });
    more.addEventListener('click', function() { load(true); });

    fetch('/api/mesh/settings').then(function(r) { return r.json(); }).then(function(s) {
        document.getElementById('set-meshtastic').value = s.meshtastic || '';
        document.getElementById('set-meshcore').value = s.meshcore || '';
        document.getElementById('set-keep').value = s.keep_days;
        document.getElementById('set-sniffers').value = (s.sniffers || []).join('\n');
        document.getElementById('set-hashtags').value = (s.hashtags || []).join(' ');
        if (!s.meshtastic && !s.meshcore && !(s.sniffers || []).length) document.getElementById('settings').open = true;
    }).catch(function() {});
    document.getElementById('settings-form').addEventListener('submit', function(e) {
        e.preventDefault();
        var saved = document.getElementById('saved');
        fetch('/api/mesh/settings', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({
            meshtastic: document.getElementById('set-meshtastic').value,
            meshcore: document.getElementById('set-meshcore').value,
            keep_days: parseInt(document.getElementById('set-keep').value, 10) || 0,
            sniffers: document.getElementById('set-sniffers').value,
            hashtags: document.getElementById('set-hashtags').value
        })}).then(function(r) { return r.json(); }).then(function(res) {
            saved.textContent = res.error ? res.error : 'Saved. Connecting within 15 seconds.';
            setTimeout(function() { load(false); }, 16000);
        }).catch(function() { saved.textContent = 'Could not save.'; });
    });

    var meshCfg = {};
    fetch('/api/mesh/config').then(function(r) { return r.json(); }).then(function(d) {
        meshCfg = d.config || {};
        document.querySelectorAll('.chat-send input').forEach(function(i) {
            i.placeholder = 'Reply as ' + (meshCfg.node_name || 'BlueWatch') + ' (Config > Mesh)'; });
    }).catch(function() {});
    document.getElementById('advert').addEventListener('click', function() {
        var b = this, msg = document.getElementById('msg-meshcore');
        b.disabled = true; msg.textContent = 'Sending advert…';
        fetch('/api/mesh/advert', {method: 'POST'}).then(function(r) { return r.json(); }).then(function(res) {
            msg.textContent = res.ok ? 'Advert sent' + (res.name ? ' as ' + res.name : '') + '.' : (res.error || 'Not sent');
        }).catch(function() { msg.textContent = 'Not sent.'; }).finally(function() { b.disabled = false; });
    });
    document.querySelectorAll('.chat-send').forEach(function(f) {
        f.addEventListener('submit', function(e) {
            e.preventDefault();
            var n = f.getAttribute('data-send'), input = f.querySelector('input'), msg = document.getElementById('msg-' + n), btn = f.querySelector('button');
            var text = input.value.trim(); if (!text) return;
            btn.disabled = true; msg.textContent = 'Sending…';
            fetch('/api/mesh/send', {method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({network: n, channel: document.getElementById('chan-' + n).value, text: text})})
                .then(function(r) { return r.json(); }).then(function(res) {
                    msg.textContent = res.ok ? 'Sent via ' + res.via : (res.error || 'Not sent');
                    if (res.ok) { input.value = ''; load(false); }
                }).catch(function() { msg.textContent = 'Not sent.'; }).finally(function() { btn.disabled = false; });
        });
    });
    // Nodes heard (meshnodes.py)
    var nodeNet = '';
    function ago(ts) {
        var s = Math.max(0, (Date.now() - new Date(ts)) / 1000);
        if (s < 60) return Math.round(s) + ' s';
        if (s < 3600) return Math.round(s / 60) + ' min';
        if (s < 86400) return Math.round(s / 3600) + ' h';
        return Math.round(s / 86400) + ' d';
    }
    function nodeRow(n) {
        var r = el('div', 'node');
        var name = el('span', 'nm', n.name || n.short_name || (n.network === 'meshcore' ? 'unnamed' : n.node));
        name.title = (n.name || '') + (n.short_name ? ' (' + n.short_name + ')' : '') + '\n' + (n.public_key || n.node);
        if (n.name || n.short_name || n.network === 'meshcore') name.appendChild(el('span', 'id', n.network === 'meshcore' ? n.node.slice(0, 8) : n.node));
        r.appendChild(name);
        r.appendChild(el('span', 'net opt ' + (n.network === 'meshcore' ? 'meshcore' : 'meshtastic'), n.network === 'meshcore' ? 'MeshCore' : 'Meshtastic'));
        r.appendChild(el('span', 'opt', n.role || ''));
        var hops = n.min_hops === null || n.min_hops === undefined ? '' : (n.min_hops === 0 ? 'direct' : n.min_hops + (n.min_hops === 1 ? ' hop' : ' hops'));
        var h = el('span', 'num opt' + (n.min_hops === 0 ? ' direct' : ''), hops);
        h.title = 'fewest hops seen' + (n.hops !== null && n.hops !== undefined ? '; last ' + n.hops : '');
        r.appendChild(h);
        var sig = [];
        if (n.rssi !== null && n.rssi !== undefined) sig.push(Math.round(n.rssi) + ' dBm');
        if (n.snr !== null && n.snr !== undefined) sig.push('SNR ' + Number(n.snr).toFixed(1));
        var sg = el('span', 'num opt', sig.join('  '));
        if (n.best_rssi !== null && n.best_rssi !== undefined) sg.title = 'strongest ' + Math.round(n.best_rssi) + ' dBm';
        r.appendChild(sg);
        r.appendChild(el('span', 'num opt', String(n.packets || 0)));
        var pos = el('span', 'pos opt');
        if (n.lat !== null && n.lat !== undefined && n.lon !== null && n.lon !== undefined) {
            var a = el('a', null, Number(n.lat).toFixed(4) + ', ' + Number(n.lon).toFixed(4));
            a.href = 'https://www.openstreetmap.org/?mlat=' + encodeURIComponent(n.lat) + '&mlon=' + encodeURIComponent(n.lon) + '#map=14/' + encodeURIComponent(n.lat) + '/' + encodeURIComponent(n.lon);
            a.target = '_blank'; a.rel = 'noopener noreferrer';
            a.title = 'Position the node gives out about itself';
            pos.appendChild(a);
        }
        r.appendChild(pos);
        var w = el('span', 'when', n.last_seen ? ago(n.last_seen) : '');
        if (n.last_seen) w.title = 'last heard ' + new Date(n.last_seen).toLocaleString() + (n.first_seen ? '\nfirst heard ' + new Date(n.first_seen).toLocaleString() : '');
        r.appendChild(w);
        return r;
    }
    function loadNodes() {
        fetch('/api/mesh/nodes' + (nodeNet ? '?network=' + nodeNet : '')).then(function(r) { return r.json(); }).then(function(d) {
            var box = document.getElementById('nodes'), rows = d.nodes || [];
            box.textContent = '';
            var day = rows.filter(function(n) { return Date.now() - new Date(n.last_seen) < 86400000; }).length;
            var direct = rows.filter(function(n) { return n.min_hops === 0; }).length;
            document.getElementById('nodes-sum').textContent = rows.length ? d.total + ' in all, ' + day + ' last 24 h, ' + direct + ' heard directly' : '';
            if (!rows.length) { box.appendChild(el('div', 'empty', 'No nodes yet. They come from a LoRa listener board (Node connection below).')); return; }
            var h = el('div', 'node h');
            ['Node', 'Network', 'Role', 'Hops', 'Signal', 'Packets', 'Position', 'Heard'].forEach(function(t, i) { h.appendChild(el('span', i ? 'opt' : '', t)); });
            box.appendChild(h);
            rows.forEach(function(n) { box.appendChild(nodeRow(n)); });
        }).catch(function() {});
    }
    document.querySelectorAll('[data-nodes]').forEach(function(b) {
        b.addEventListener('click', function() {
            nodeNet = b.getAttribute('data-nodes');
            document.querySelectorAll('[data-nodes]').forEach(function(x) { x.classList.toggle('on', x === b); });
            loadNodes();
        });
    });

    load(false);
    loadNodes();
    setInterval(function() { if (!document.hidden && !oldestLoadedMore()) load(false); }, 10000);
    setInterval(function() { if (!document.hidden) loadNodes(); }, 15000);
    function oldestLoadedMore() { return document.getElementById('list-meshtastic').children.length + document.getElementById('list-meshcore').children.length > 200; }
</script>
</body>
</html>
"""
