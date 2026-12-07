"""The /mesh page: messages on public Meshtastic and MeshCore channels,
read from the operator's own node. See meshlog.py. Each MeshCore message
shows its route under its text; the routing cards come from meshroutes.py."""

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
    .chats { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 0.75rem; }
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
    .about { margin-top: 0.5rem; color: var(--text-muted); font-size: 0.62rem; line-height: 1.45; max-width: none; }
    .about p + p { margin-top: 0.2rem; }

    /* Day ring (meshactivity.py): same build as the RF log's Around the clock. */
    .md-card { margin-bottom: 0.4rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.6rem 0.8rem; }
    .md-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.4rem 0.75rem; margin-bottom: 0.45rem; }
    .md-head .cap2 { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .md-head .hint { font-size: 0.65rem; color: var(--text-muted); }
    .md-grid { display: grid; grid-template-columns: minmax(260px, 380px) 1fr; gap: 1.4rem; align-items: start; }
    .md-ring { position: relative; margin: 0.4rem 0.6rem 1rem; }
    .md-ring svg { display: block; width: 100%; height: auto; overflow: visible; }
    .md-center { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; pointer-events: none; }
    .md-center .v { font: 700 2.1rem var(--font-mono); line-height: 1; }
    .md-center .l { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; line-height: 1.35; white-space: pre-line; color: var(--text-secondary); margin-top: 0.25rem; }
    .md-chips { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.45rem; margin-bottom: 0.6rem; }
    .rd-chip { position: relative; display: grid; text-align: left; gap: 0.05rem; background: var(--ui-card-2, var(--bg-tertiary)); border: 0; color: var(--text-primary); padding: 0.5rem 0.6rem; cursor: pointer; font: inherit; min-width: 0; }
    .rd-chip::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--cc); }
    .rd-chip b { font: 600 1.25rem var(--font-mono); color: var(--cc); }
    .rd-chip span { font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--cc); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .rd-chip i { font-style: normal; font-size: 0.56rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .rd-chip:hover { background: var(--bg-hover); }
    .rd-chip.on { outline: 1px solid var(--cc); outline-offset: -1px; }
    .rd-chip.on::after { height: 4px; }
    .rd-chip.dim { opacity: 0.45; }
    /* Fixed heights, so the panel never jumps with how much is in it; long lists scroll. */
    .md-side { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 11.5rem 11rem; gap: 0.5rem; }
    .md-side > div { position: relative; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.65rem; min-width: 0; overflow-y: auto; }
    .md-side.focus > .rd-focus { grid-row: 1 / -1; display: flex; flex-direction: column; overflow: hidden; }
    .md-side.focus .rd-list { flex: 1; max-height: none; min-height: 0; }
    .md-side > div::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
    .md-side .md-hour, .md-side .rd-focus { grid-column: 1 / -1; }
    .md-side .cap { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--kc); margin-bottom: 0.35rem; }
    .rd-focus .cap { display: flex; justify-content: space-between; align-items: baseline; gap: 0.5rem; }
    .rd-back { background: none; border: 0; color: var(--text-muted); font: inherit; font-size: 0.55rem; letter-spacing: 0.1em; text-transform: uppercase; cursor: pointer; padding: 0; }
    .rd-back:hover { color: var(--text-primary); }
    .rd-counts { display: flex; flex-wrap: wrap; gap: 0.2rem 1rem; font-size: 0.68rem; color: var(--text-secondary); margin-bottom: 0.35rem; }
    .rd-counts i { display: inline-block; width: 7px; height: 7px; background: var(--cc); margin-right: 0.35rem; }
    .rd-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(6.5rem, 1fr)); gap: 0.4rem; margin: 0.2rem 0 0.6rem; }
    .rd-stat { display: grid; background: var(--ui-card, var(--bg-panel)); padding: 0.4rem 0.55rem; min-width: 0; }
    .rd-stat b { font: 600 1.05rem var(--font-mono); color: var(--kc); white-space: nowrap; }
    .rd-stat span { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); }
    .rd-list { max-height: 19rem; overflow-y: auto; padding-right: 0.3rem; }
    .rd-list .rd-sub { margin: 0.7rem 0 0.35rem; }
    .rd-ev { display: grid; grid-template-columns: 3.4rem minmax(0, 1fr) auto auto; gap: 0.6rem; align-items: baseline; font-size: 0.68rem; padding: 0.16rem 0 0.16rem 0.5rem; border-left: 2px solid var(--cc); margin-bottom: 0.2rem; }
    .rd-ev .tm { font-family: var(--font-mono); color: var(--text-secondary); }
    .rd-ev .nm { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .rd-ev .nm i { font-style: normal; color: var(--text-muted); font-size: 0.6rem; margin-left: 0.3rem; }
    .rd-ev .tg { color: var(--cc); font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.06em; white-space: nowrap; }
    .rd-ev .dt { color: var(--text-muted); font-size: 0.6rem; white-space: nowrap; text-align: right; }
    .md-net { display: inline-block; font-size: 0.52rem; font-weight: 700; color: var(--nc); border: 1px solid var(--nc); padding: 0 0.2rem; margin-right: 0.4rem; letter-spacing: 0.04em; vertical-align: 1px; }
    .md-new { font-size: 0.52rem; text-transform: uppercase; color: var(--k3); letter-spacing: 0.06em; }
    .md-empty { font-size: 0.7rem; color: var(--text-muted); }
    .md-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 0.9rem; margin-top: 0.6rem; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-muted); }
    .md-legend svg { width: 12px; height: 12px; vertical-align: -2px; margin-right: 0.3rem; }
    @keyframes rd-blink { 50% { opacity: 0.25; } }
    .rd-now { animation: rd-blink 2s steps(1) infinite; }
    @media (prefers-reduced-motion: reduce) { .rd-now { animation: none; } }
    @media (max-width: 900px) { .md-grid { grid-template-columns: 1fr; } .md-ring { max-width: 340px; margin: 0 auto 1rem; width: 100%; } }
    /* Node radar: own code after wadamesh's Nearby app and the T-Pager radar */
    /* Radar left, its controls and list right, sharing the height. */
    .mr-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0.6rem; align-items: stretch; margin-bottom: 0.4rem; }
    .mr-radar { position: relative; aspect-ratio: 1.35 / 1; width: 100%; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.9rem 1.1rem; box-sizing: border-box; }
    .mr-radar canvas { display: block; width: 100%; height: 100%; cursor: pointer; }
    .mr-clock { position: absolute; top: 1rem; left: 1.3rem; pointer-events: none; }
    .mr-time { font: 300 2.1rem var(--font-mono); line-height: 1; color: var(--text-primary); }
    .mr-date { font-size: 0.72rem; letter-spacing: 0.06em; color: var(--text-primary); margin-top: 0.35rem; }
    .mr-nopos { position: absolute; inset: 0; display: grid; place-content: center; gap: 0.5rem; text-align: center; padding: 2rem; }
    .mr-nopos[hidden] { display: none; }
    .mr-nopos b { font-size: 1rem; color: var(--text-primary); }
    .mr-nopos span { font-size: 0.75rem; color: var(--text-secondary); max-width: 34rem; }
    .mr-radar.off .mr-clock, .mr-radar.off .mr-count { display: none; }
    .mr-chips label { font-size: 0.62rem; color: var(--text-muted); }
    .mr-count { position: absolute; bottom: 1rem; left: 1.3rem; font-size: 0.95rem; color: var(--text-primary); pointer-events: none; }
    .mr-side { display: grid; grid-template-columns: minmax(0, 1fr); grid-template-rows: minmax(0, 1fr) 7.4rem; gap: 0.5rem; min-width: 0; min-height: 0; }
    .mr-chips { display: flex; gap: 0.4rem; align-items: center; margin-left: 0.6rem; }
    .mr-chips .btn.on { border-color: var(--ui-accent, var(--accent-blue)); color: var(--text-primary); }
    .mr-zoom { background: var(--bg-tertiary); border: 1px solid var(--border-color); color: var(--text-primary); font: inherit; font-size: 0.7rem; padding: 0.25rem 0.4rem; }
    .mr-dot { display: inline-block; width: 10px; height: 10px; margin-right: 0.4rem; vertical-align: -1px; }
    .mr-sel { position: relative; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.65rem; overflow: hidden; }
    .mr-sel-h { font-size: 0.78rem; font-weight: 700; margin-bottom: 0.35rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mr-sel-h span { font-weight: 400; font-size: 0.62rem; color: var(--text-muted); margin-left: 0.3rem; }
    .mr-kv { display: grid; grid-template-columns: auto 1fr auto 1fr auto 1fr; gap: 0.15rem 0.7rem; font-size: 0.68rem; }
    .mr-kv span { color: var(--text-muted); }
    .mr-kv b { font-weight: 400; font-family: var(--font-mono); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mr-kv a { color: var(--ui-accent, var(--accent-blue)); text-decoration: none; }
    .mr-list { overflow-y: auto; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0 0.3rem 0.3rem; }
    /* Same look as the old Nodes heard table: a header, a line per node. */
    .mr-row { display: grid; grid-template-columns: 0.9rem minmax(0, 1fr) 4rem 4.3rem 3.6rem 4.4rem 4.8rem; gap: 0.5rem; align-items: baseline; width: 100%; background: none; border: 0; border-bottom: 1px solid var(--border-color); color: var(--text-primary); font: inherit; font-size: 0.74rem; text-align: left; padding: 0.42rem 0.5rem; cursor: pointer; }
    .mr-row:hover, .mr-row.on { background: var(--bg-hover); }
    .mr-row .nm { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mr-row .dist, .mr-row .brg { font-family: var(--font-mono); text-align: right; }
    .mr-row .hp, .mr-row .ag, .mr-row .sg { color: var(--text-secondary); font-size: 0.68rem; text-align: right; white-space: nowrap; }
    .mr-row .nm { font-weight: 600; }
    .mr-row .nm i { font-style: normal; color: var(--text-muted); font-size: 0.6rem; margin-left: 0.3rem; }
    .mr-row.unplaced .dist { color: var(--text-muted); }
    .mr-row.h { cursor: default; font-size: 0.55rem; font-weight: 400; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); position: sticky; top: 0; z-index: 1; background: var(--ui-card-2, var(--bg-tertiary)); padding-top: 0.55rem; }
    .mr-row.h:hover { background: var(--ui-card-2, var(--bg-tertiary)); }
    .mr-row.h span { text-align: right; }
    .mr-row.h span:nth-child(2) { text-align: left; }
    #mr-card .md-head { flex-wrap: nowrap; align-items: center; }
    /* Your position: bottom right corner of the radar view */
    .mr-pos { position: absolute; right: 1rem; bottom: 0.9rem; display: flex; align-items: center; gap: 0.4rem; font-size: 0.62rem; color: var(--text-muted); z-index: 2; }
    @media (max-width: 600px) { .mr-pos { top: 0.6rem; bottom: auto; right: 0.6rem; } .mr-pos label { display: none; } .mr-pos input { width: 8.5rem !important; } }
    .mr-pos input { width: 11.5rem; background: var(--bg-primary); border: 1px solid var(--border-color); color: var(--text-primary); font: inherit; padding: 0.3rem 0.45rem; }
    .mr-pos-msg { font-size: 0.62rem; }
    @media (max-width: 900px) { .mr-grid { grid-template-columns: 1fr; } .mr-radar { aspect-ratio: 1.25 / 1; } .mr-side { grid-template-rows: 15rem 8rem; } .mr-time { font-size: 1.8rem; } .mr-date { font-size: 0.7rem; } }
    @media (max-width: 560px) { .mr-row { grid-template-columns: 0.9rem minmax(0, 1fr) 3.8rem 4rem; } .mr-row .hp, .mr-row .ag, .mr-row .sg { display: none; } .mr-kv { grid-template-columns: auto 1fr; } }
    .md-sig-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem; }
    .md-sig-col { min-width: 0; }
    .md-sig-h { display: flex; align-items: center; font-size: 1.35rem; font-weight: 700; letter-spacing: 0.02em; margin-bottom: 0.35rem; }
    .md-sig-h .md-net { font-size: 0.7rem; padding: 0.05rem 0.3rem; margin-right: 0.6rem; }
    .md-sig-st { font-size: 0.72rem; color: var(--text-secondary); margin-bottom: 0.7rem; line-height: 1.6; }
    .md-sig-st b { font: 700 1.05rem var(--font-mono); color: var(--text-primary); }
    .md-sig-st .md-pk { color: var(--text-muted); }
    .md-tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.4rem; margin-bottom: 0.6rem; }
    .md-tile { position: relative; display: flex; align-items: baseline; gap: 0.4rem; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.45rem 0.55rem; min-width: 0; }
    .md-tile::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
    .md-tile b { font: 700 1.05rem var(--font-mono); color: var(--kc); }
    .md-tile span { font-size: 0.52rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .md-ch { margin-bottom: 0.6rem; }
    .md-ch-t { font-size: 0.6rem; color: var(--text-secondary); margin-bottom: 0.25rem; }
    .md-span { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; border-bottom: 1px dotted var(--text-muted); }
    .md-span:hover, .md-span:focus-visible { color: var(--text-primary); border-bottom-color: var(--text-primary); }
    .md-ch svg { display: block; width: 100%; height: 100px; background: var(--ui-card-2, var(--bg-tertiary)); }
    .md-leg { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 0.2rem 0.8rem; font-size: 0.52rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin-bottom: 0.25rem; }
    .md-leg i { display: inline-block; width: 7px; height: 7px; margin-right: 0.3rem; }
    .md-ticks { display: flex; justify-content: space-between; font-size: 0.52rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin-top: 0.2rem; }
    .md-wait { height: 100px; display: grid; place-items: center; background: var(--ui-card-2, var(--bg-tertiary)); }
    @media (max-width: 900px) { .md-sig-cols { grid-template-columns: 1fr; } }
    @media (max-width: 560px) { .md-chips { grid-template-columns: 1fr 1fr; } .md-side { grid-template-columns: 1fr; grid-template-rows: 12rem 11rem 11rem; } .md-side.focus { grid-template-rows: 24rem; } .md-tiles { grid-template-columns: 1fr 1fr; } .rd-ev { grid-template-columns: 3rem minmax(0, 1fr) auto; } .rd-ev .dt { display: none; } }
    /* Mesh map and node stats (meshmap.py) */
    [hidden] { display: none !important; }
    .m2-card { margin-bottom: 0.4rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.6rem 0.8rem; min-width: 0; }
    .m2-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.75rem; margin-bottom: 0.45rem; }
    .cap2 { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .m2-card .hint, .m2-row .hint { font-size: 0.62rem; color: var(--text-muted); }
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

    .m2-card .muted { color: var(--text-muted); }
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

    /* Mesh 2 pieces on /mesh (meshpackets.py): health, status lamps, replay, echoes, movers, ask */
    .mh-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.4rem; }
    @media (max-width: 1000px) { .mh-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 520px) { .mh-grid { grid-template-columns: 1fr; } }
    .mh-t { background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.45rem 0.6rem; border-top: 2px solid var(--gc, var(--text-muted)); min-width: 0; }
    .mh-t.ok { --gc: #3fb950; } .mh-t.watch { --gc: #ffcb47; } .mh-t.bad { --gc: #ff1a8c; }
    html[data-theme^="contrast"] .mh-t { --gc: var(--text-primary); }
    .mh-t .top { display: flex; justify-content: space-between; gap: 0.3rem; align-items: baseline; }
    .mh-t .g { font-size: 0.52rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--gc); }
    .mh-t .v { font-size: 1.25rem; font-weight: 700; font-variant-numeric: tabular-nums; line-height: 1.2; }
    .mh-t .v small { font-size: 0.6rem; font-weight: 400; color: var(--text-secondary); margin-left: 0.25rem; }
    .mh-t .c { font-size: 0.6rem; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mh-why { margin-top: 0.4rem; font-size: 0.62rem; color: var(--text-muted); }
    .mh-why summary { cursor: pointer; color: var(--text-secondary); }
    .mh-why dl { display: grid; grid-template-columns: 7rem 1fr; gap: 0.2rem 0.6rem; margin-top: 0.3rem; }
    .mh-why dt { color: var(--text-secondary); }
    .lamp { display: inline-block; width: 0.5rem; height: 0.5rem; border-radius: 50% !important; background: var(--lc, var(--text-muted)); margin-right: 0.3rem; vertical-align: middle; flex: none; }
    .lamp.green { --lc: #3fb950; } .lamp.yellow { --lc: #ffcb47; } .lamp.orange { --lc: #ff8c42; } .lamp.red { --lc: #ff1a8c; } .lamp.grey { --lc: #45606e; }
    html[data-theme^="contrast"] .lamp { --lc: var(--text-primary); }
    html[data-theme^="contrast"] .lamp.grey, html[data-theme^="contrast"] .lamp.yellow { background: transparent; border: 1.5px solid var(--text-primary); }
    html[data-theme^="contrast"] .lamp.orange { background: transparent; border: 1.5px dashed var(--text-primary); }
    .mr-replay { display: flex; align-items: center; gap: 0.5rem; margin: 0.1rem 0 0.2rem; flex-wrap: wrap; }
    .mr-replay input[type=range] { flex: 1; min-width: 8rem; accent-color: var(--ui-accent, var(--accent-cyan)); }
    .mr-replay .rt { font-family: var(--font-mono); font-size: 0.68rem; color: var(--text-secondary); }
    .mr-strip { display: block; width: 100%; height: 28px; cursor: pointer; margin-bottom: 0.3rem; }
    .m2-tabs { display: inline-flex; gap: 0.25rem; }
    .m2-ask { display: flex; gap: 0.25rem; flex-wrap: wrap; margin: 0.45rem 0 0.25rem; }
    .m2-ans { font-size: 0.66rem; }
    .m2-ans table { border-collapse: collapse; width: 100%; }
    .m2-ans td { padding: 0.1rem 0.25rem; border-bottom: 1px solid var(--border-color); font-variant-numeric: tabular-nums; }
    .m2-ans td:first-child { color: var(--text-secondary); }
    .m2-ans .err { color: var(--accent-red); }
    .m2-hops { display: flex; flex-wrap: wrap; gap: 0.2rem; align-items: center; margin: 0.15rem 0 0.35rem; }
    .m2-hop { border: 1px solid var(--border-color); padding: 0 0.3rem; }
    .m2-hop i { font-style: normal; color: var(--text-muted); margin-left: 0.25rem; }
    .m2-echo { padding: 0.35rem 0.1rem; border-bottom: 1px solid var(--border-color); font-size: 0.68rem; }
    .m2-echo .cps { display: flex; flex-wrap: wrap; gap: 0.25rem; margin-top: 0.2rem; }
    .m2-echo .cp { background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.1rem 0.35rem; font-size: 0.6rem; color: var(--text-secondary); }
    .m2-echo .cp b { color: var(--text-primary); }
    .m2-movers { margin-top: 0.7rem; }
    .m2-movers .mv-h { display: flex; align-items: center; gap: 0.25rem; flex-wrap: wrap; margin-bottom: 0.25rem; }
    .m2-zt { font-size: 0.5rem; text-transform: uppercase; letter-spacing: 0.06em; border: 1px solid currentColor; padding: 0 0.25rem; margin-left: 0.3rem; }
    .m2-zt.out { color: var(--accent-red); } .m2-zt.in { color: var(--accent-amber); } .m2-zt.stay { color: var(--text-muted); }

    /* Routing (meshroutes.py) */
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
    </div>

    <div class="md-card" id="mh-card">
        <div class="md-head"><span class="cap2">Network health</span><span class="hint">the last hour against the day before · what your radios hear</span></div>
        <div class="mh-grid" id="mh-grid"><div class="md-empty">Loading&hellip;</div></div>
        <details class="mh-why"><summary>What the numbers mean</summary><dl id="mh-why"></dl></details>
    </div>

    <div class="md-card" id="mr-card">
        <div class="md-head">
            <span class="cap2">Node radar</span>

        </div>
        <div class="mr-grid">
            <div class="mr-radar"><canvas role="img" aria-label="Radar of the nodes around you, by distance and direction; north is up"></canvas>
                <div class="mr-clock"><div class="mr-time"></div><div class="mr-date"></div></div><div class="mr-count"></div>
                <form class="mr-pos"><span class="mr-pos-msg"></span><label>Your position</label><input placeholder="lat, lon (empty = your node's)" autocomplete="off"><button class="btn" type="submit">Save</button><span class="mr-chips"></span></form>
                <div class="mr-nopos" hidden><b>The radar needs to know where you are</b><span>Write your position in the field under the radar (latitude, longitude), or give your own MeshCore or Meshtastic node a position. Then the nodes around you show up here, by distance and direction.</span></div></div>
            <div class="mr-side">
                <div class="mr-list"></div>
                <div class="mr-sel"></div>
            </div>
        </div>
        <div class="md-legend">
            <span><svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="4" fill="var(--k5)"/></svg>companion</span>
            <span><svg viewBox="0 0 12 12"><rect x="3" y="3" width="6" height="6" transform="rotate(45 6 6)" fill="none" stroke="var(--k3)" stroke-width="1.4"/></svg>repeater</span>
            <span><svg viewBox="0 0 12 12"><rect x="2.5" y="2.5" width="7" height="7" fill="none" stroke="var(--k6)" stroke-width="1.4"/></svg>room server, sensor, other</span>
            <span>line: heard directly</span><span>faded: not heard for a day</span><span>north is up; click a node</span>
            <span><i class="lamp green"></i>on time <i class="lamp yellow"></i>late <i class="lamp orange"></i>very late <i class="lamp red"></i>missing, against the node's own usual gap</span>
        </div>
        <div class="mr-replay"><button class="btn" type="button" id="mr-play">Replay 24 h</button><input type="range" id="mr-slot" min="0" max="143" value="143" aria-label="Replay time" hidden><span class="rt" id="mr-rt">last 24 h, nodes heard per 10 minutes · click the strip to look back</span><button class="btn" type="button" id="mr-live" hidden>Back to live</button></div>
        <svg class="mr-strip" id="mr-strip" viewBox="0 0 144 28" preserveAspectRatio="none" role="img" aria-label="Nodes heard per 10 minutes, last 24 hours"></svg>
    </div>


    <div class="md-card" id="md-card" hidden>
        <div class="md-head">
            <span class="cap2">Around the clock</span>
            <span class="hint">Messages and nodes heard, last 24 h. Hover an hour, click to lock. Click a box for more about that kind.</span>
        </div>
        <div class="md-grid">
            <div><div class="md-ring"><svg viewBox="0 0 360 360" role="img" aria-label="Mesh activity by hour: messages, companions, repeaters and other nodes"></svg>
                <div class="md-center"><div><div class="v"></div><div class="l"></div></div></div></div></div>
            <div><div class="md-chips"></div><div class="md-side"></div></div>
        </div>
        <div class="md-legend">
            <span><svg viewBox="0 0 12 12"><rect x="1" y="3" width="10" height="6" fill="var(--k1)"/></svg>bars: last 24 h, stacked</span>
            <span><svg viewBox="0 0 12 12"><rect x="1" y="4" width="10" height="4" fill="var(--text-secondary)"/></svg>outer band: all packets</span>
            <span><svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="3.5" fill="var(--k2)"/></svg>Meshtastic message</span>
            <span><svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="3.5" fill="var(--k4)"/></svg>MeshCore message</span>
            <span>dots deeper in: more hops away</span>
            <span>inner rings: the 7 days before</span>
        </div>
    </div>

    <div class="chats">
        <section class="chat" data-chat="meshtastic">
            <div class="chat-head"><b>Meshtastic</b><select class="chat-chan" id="chan-meshtastic" title="Channel"></select></div>
            <div class="list chat-log" id="list-meshtastic"><div class="empty">Loading&hellip;</div></div>
            <form class="chat-send" data-send="meshtastic"><input maxlength="200" placeholder="Reply on Meshtastic as …" autocomplete="off"><button class="btn" type="submit">Send</button></form>
            <div class="chat-msg" id="msg-meshtastic"></div>
        <div class="m2-card m2-alerts">
            <div class="m2-head"><span class="cap2">Alerts and feed</span></div>
            <label><input type="checkbox" id="m2-al-new"> Push alert for a new node</label>
            <label><input type="checkbox" id="m2-al-back"> Push alert when a node is back after 3+ days</label>
            <div class="hint">Sent with the push alerts set up under Config.</div>
            <div style="margin-top:0.4rem"><a href="/mesh2/feed.xml" target="_blank" rel="noopener">RSS feed</a> <span class="hint">new nodes and public messages (needs your login)</span></div>
            <dl class="m2-stats" id="m2-stats"></dl>
        </div>
        </section>
        <section class="chat" data-chat="meshcore">
            <div class="chat-head"><b>MeshCore</b><span class="chat-tools"><button class="btn" type="button" id="advert" title="The node sends one advert with its name and key, so other nodes list it">Send advert</button><select class="chat-chan" id="chan-meshcore" title="Channel"></select></span></div>
            <div class="list chat-log" id="list-meshcore"><div class="empty">Loading&hellip;</div></div>
            <form class="chat-send" data-send="meshcore"><input maxlength="120" placeholder="Reply on MeshCore as …" autocomplete="off"><button class="btn" type="submit">Send</button></form>
            <div class="chat-msg" id="msg-meshcore"></div>
        <div class="m2-card m2-route">
            <div class="m2-head"><span class="cap2">Paths</span><span class="m2-tabs"><button class="chip on" type="button" data-rtab="echoes">Echoes</button><button class="chip" type="button" data-rtab="msgpaths">Message paths</button><button class="chip" type="button" data-rtab="homereps">Home repeaters</button></span><span class="hint" id="m2-rt-hint">the same packet heard more than once: through other repeaters, or by another listener</span></div>
            <div class="m2-list" id="m2-routes" hidden></div>
            <div class="m2-list" id="m2-echoes"></div>
            <div class="m2-list" id="m2-msgpaths" hidden></div>
            <div class="m2-list" id="m2-homereps" hidden></div>
        </div>
        </section>
    </div>
    <div class="more"><button class="btn" id="more" style="display:none;">Older messages</button></div>

    <div class="md-card md-sig" id="md-sig">
        <div class="md-head">
            <span class="cap2">Reception</span>
            <span class="hint">Your nodes and listeners, and the signal of every packet they hear. Bars: packets. A low, flat line with few packets points at the antenna or the radio setting.</span>
        </div>
        <div class="md-sig-cols">
            <div class="md-sig-col" data-sig="meshtastic">
                <div class="md-sig-h"><span class="md-net" style="--nc:var(--k2)">MT</span>Meshtastic</div>
                <div class="md-sig-st"><b id="count-meshtastic">&ndash;</b> <span id="sub-meshtastic">messages last 24 h</span><div id="status-meshtastic"></div><div class="md-pk"></div></div>
                <div class="md-sig-body"></div>
            </div>
            <div class="md-sig-col" data-sig="meshcore">
                <div class="md-sig-h"><span class="md-net" style="--nc:var(--k4)">MC</span>MeshCore</div>
                <div class="md-sig-st"><b id="count-meshcore">&ndash;</b> <span id="sub-meshcore">messages last 24 h</span><div id="status-meshcore"></div><div class="md-pk"></div></div>
                <div class="md-sig-body"></div>
            </div>
        </div>
    <div class="card" id="sniffer-card" style="display:none; margin-top: 0.75rem;"><div class="cap">LoRa listeners</div><div id="sniffer-status"></div></div>


    </div>


    <div id="list" hidden></div>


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
                <div class="m2-sel" id="m2-sel"><span class="hint">Click a node on the map, in the graph or in a list for its details. Click a message under Routes to see its way through the repeaters.</span></div>
            </div>
        </div>
    </div>


    <div class="m2-row">
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Backbone</span><span class="m2-wins"><button class="chip" type="button" data-rtw="300">5 min</button><button class="chip" type="button" data-rtw="900">15 min</button><button class="chip on" type="button" data-rtw="3600">1 h</button><button class="chip" type="button" data-rtw="86400">24 h</button></span><span class="hint" id="m2-bb-h">repeaters on the paths of relayed floods</span></div>
            <div class="m2-list" id="m2-bb"></div>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Flooders</span><span class="hint" id="m2-fl-h">who sends the most, by where it came from</span></div>
            <div class="m2-list" id="m2-fl"></div>
        </div>
        <div class="m2-card m2-depth">
            <div class="m2-head"><span class="cap2">Mesh depth</span><span class="hint" id="m2-dp-h">fewest hops to each node, from its adverts</span></div>
            <div id="m2-dp-bars"></div>
            <div class="m2-list" id="m2-dp"></div>
        </div>
    </div>

    <div class="m2-row">
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Route flaps</span><span class="hint">nodes whose adverts keep coming by another route</span></div>
            <div class="m2-list" id="m2-fp"></div>
        </div>
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Hash clashes</span><span class="hint" id="m2-cl-h">repeaters a one-byte path cannot tell apart</span></div>
            <div class="m2-list" id="m2-cl"></div>
        </div>
        <div class="m2-card m2-rc">
            <div class="m2-head"><span class="cap2">Repeater check</span><span class="hint">a trace to each repeater heard in 3 days, one at a time</span></div>
            <div class="m2-ask"><button type="button" class="chip" id="m2-rc-go" title="Sends one trace per repeater (up to 12) from your MeshCore node, under the airtime budget">Check repeaters</button><span class="hint" id="m2-rc-st"></span></div>
            <div id="m2-rc"></div>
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
        <div class="m2-card">
            <div class="m2-head"><span class="cap2">Late nodes</span><span class="hint" id="m2-cold-h">not heard for 24 h</span></div>
            <div class="m2-list" id="m2-cold"></div>
        </div>
    </div>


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
                    <div class="hint">Heltec V3 boards running the bluewatch-lora firmware. They only listen, except a reply you send from this page (firmware 0.3+). One board hears one network, or alternates with "hop on". One per line, USB or tcp:host (port 5050).</div>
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
        <p>Sends only when you press Send or Send advert: one short reply, at most every 5 s and 10 % airtime an hour; your node still sends its own adverts. Logged: Meshtastic channels with no or the default key, MeshCore Public and #hashtags (pip install meshtastic / meshcore). Nodes: MeshCore only with a signed advert, no MQTT. Hops 0 = heard directly. Name, region and preset: Config &gt; Mesh.</p>
    </div>

    <p class="m2-about">Everything here is heard, never asked for: BlueWatch sends nothing to draw this page. Links come from relays (a Meshtastic packet names the last byte of the node that passed it on), from MeshCore flood paths (each repeater adds a byte of its key) and from the neighbour lists Meshtastic nodes send. A MeshCore path byte is only tied to a repeater when one known repeater fits. Meshtastic packets that came over the internet (MQTT) are left out. Coverage is drawn from nodes heard directly that give out a position; a trail is kept when a node says it moved 50 m or more. Map tiles from OpenStreetMap; ideas from MeshMonitor, OverMesh, MeshDash, meshcore-gui, groundcontrol and meshinfo (see CREDITS.md).</p>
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
                // Newest on top, oldest at the bottom; "Older messages" adds below.
                var box = document.getElementById('list-' + n), keep = box.scrollTop;
                var mine = msgs.filter(function(m) { return m.network === n; });
                if (!append) box.textContent = '';
                if (!append && !mine.length) box.appendChild(el('div', 'empty', query ? 'No messages match.' : 'No messages yet. Connect a node or a LoRa listener under Node connection.'));
                mine.forEach(function(m) { var r = row(m); r.dataset.mid = m.id; r.dataset.mkey = (m.sender_name || '') + '|' + (m.text || '').slice(0, 140); if (/ \(sent\)$/.test(m.sender_name || '')) r.classList.add('mine'); box.appendChild(r); });
                var chans = {}; mine.forEach(function(m) { if (m.channel) chans[m.channel] = 1; });
                var sel = document.getElementById('chan-' + n), cur = sel.value;
                var opts = Object.keys(chans); var def = n === 'meshtastic' ? (meshCfg.meshtastic_channel || 'LongFast') : 'Public';
                if (opts.indexOf(def) < 0) opts.unshift(def);
                sel.innerHTML = opts.map(function(c) { return '<option>' + c.replace(/[<>&"]/g, '') + '</option>'; }).join('');
                if (cur && opts.indexOf(cur) >= 0) sel.value = cur;
                if (!append) box.scrollTop = keep < 40 ? 0 : keep;
            });
            more.style.display = msgs.length >= 200 ? '' : 'none';
            document.dispatchEvent(new Event('bw-chat'));
        }).catch(function() {});
    }
    document.querySelectorAll('[data-net]').forEach(function(b) {
        b.addEventListener('click', function() {
            net = b.getAttribute('data-net');
            document.querySelectorAll('[data-net]').forEach(function(x) { x.classList.toggle('on', x === b); });
            load(false);
        });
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
    function ago(ts) {
        var s = Math.max(0, (Date.now() - new Date(ts)) / 1000);
        if (s < 60) return Math.round(s) + ' s';
        if (s < 3600) return Math.round(s / 60) + ' min';
        if (s < 86400) return Math.round(s / 3600) + ' h';
        return Math.round(s / 86400) + ' d';
    }


    // ---------- Mesh day ring: messages and nodes around the clock ----------
    (function () {
        var card = document.getElementById('md-card');
        if (!card) return;
        var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
        var KINDS = [
            {k: 'message', label: 'Messages', unit: 'public channels', col: '--k1'},
            {k: 'companion', label: 'Companions', unit: 'heard 24 h', col: '--k5'},
            {k: 'repeater', label: 'Repeaters', unit: 'heard 24 h', col: '--k3'},
            {k: 'other', label: 'Rooms & sensors', unit: 'and other nodes', col: '--k6'}
        ];
        var NET_COL = {meshtastic: '--k2', meshcore: '--k4'};
        var data = null, pinned = null, focus = null, shownH, showFn = function () {};
        function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
        function col(k) { var c = KINDS.filter(function (x) { return x.k === k; })[0]; return css(c ? c.col : NET_COL[k]) || '#888'; }
        function hh(n) { return String(n).padStart(2, '0'); }
        function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
        function tm(iso) { var d = new Date(iso); return hh(d.getHours()) + ':' + hh(d.getMinutes()); }
        function agoTxt(iso) { var s = (Date.now() - new Date(iso)) / 1000; return s < 90 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' d ago'; }
        function hopsTxt(h) { return h == null ? '' : h === 0 ? 'direct' : h + (h === 1 ? ' hop' : ' hops'); }
        function netTag(n) { return '<span class="md-net" style="--nc:' + col(n) + '">' + (n === 'meshcore' ? 'MC' : 'MT') + '</span>'; }

        function demo() {
            var now = new Date(), nowT = now.getTime(), rnd = (function (s) { return function () { s = (s * 16807) % 2147483647; return s / 2147483647; }; })(7);
            var hours = [], week = [], msgs = [], nodes = [];
            var names = ['Fjellrev', 'Nordlys Base', 'Hiker-07', 'Kystvakt', 'Solar Node 2', 'Tromsø-Rpt', 'Ridge Repeater', 'Harbour Room', 'Weather-3', 'Ferry 12', 'LA9XYZ', 'Cabin'];
            var kinds = ['companion', 'companion', 'companion', 'companion', 'repeater', 'repeater', 'repeater', 'other', 'other', 'companion', 'companion', 'repeater'];
            var roles = {companion: 'companion', repeater: 'repeater', other: 'room server'};
            var busy = function (h) { return Math.max(0.05, Math.sin((h - 6) / 24 * 2 * Math.PI) * 0.8 + (h >= 18 && h <= 22 ? 0.6 : 0)); };
            for (var h = 0; h < 24; h++) hours.push({message: 0, companion: 0, repeater: 0, other: 0, packets: Math.round(40 + busy(h) * 120 + rnd() * 30), meshtastic: 0, meshcore: 0});
            for (var i = 0; i < 70; i++) {
                var t = nowT - rnd() * 864e5, dh = new Date(t).getHours();
                if (rnd() > busy(dh)) continue;
                var who = Math.floor(rnd() * 6), net = rnd() < 0.55 ? 'meshcore' : 'meshtastic';
                msgs.push({ts: new Date(t).toISOString(), network: net, channel: net === 'meshcore' ? 'Public' : 'LongFast', sender_name: names[who], hops: Math.floor(rnd() * 5), rssi: -80 - Math.round(rnd() * 40), snr: Math.round(rnd() * 20 - 8)});
                hours[dh].message++; hours[dh][net]++;
            }
            msgs.sort(function (a, b) { return new Date(a.ts) - new Date(b.ts); });
            names.forEach(function (n, k) {
                var kind = kinds[k], last = nowT - rnd() * (k > 9 ? 864e5 : 6 * 3600e3), hrs = 0;
                for (var h2 = 0; h2 < 24; h2++) if (kind === 'repeater' ? rnd() < 0.85 : rnd() < busy(h2) * 0.6) { hours[h2][kind]++; hrs++; }
                var hl = []; for (var h5 = 0; h5 < 24; h5++) if (kind === 'repeater' || (h5 + k) % 3 === 0) hl.push(h5);
                nodes.push({network: k % 3 === 0 ? 'meshtastic' : 'meshcore', node: (0x1a2b3c4d + k * 7919).toString(16), name: n, role: roles[kind], kind: kind, last: new Date(last).toISOString(), hours: hl,
                    minutes_24h: hrs * 3, hours_24h: hrs, hops: k % 4, min_hops: k % 4 === 3 ? 1 : k % 4, rssi: -70 - k * 4, snr: 9 - k, new: k === 11 || k === 8, first_seen: new Date(nowT - (k === 11 ? 3 : 200) * 3600e3).toISOString()});
            });
            for (var w = 0; w < 7; w++) { var row = []; for (var h3 = 0; h3 < 24; h3++) row.push({message: rnd() < busy(h3) * 0.5 ? Math.ceil(rnd() * 4) : 0, nodes: Math.round(busy(h3) * 8 * rnd())}); week.push(row); }
            var mt = msgs.filter(function (m) { return m.network === 'meshtastic'; }).length;
            var senders = {};
            msgs.forEach(function (m) { var s = senders[m.sender_name] = senders[m.sender_name] || {name: m.sender_name, network: m.network, messages: 0, hops: m.hops, last: m.ts}; s.messages++; s.last = m.ts; });
            var sigDemo = function (base, rate, seed) {
                var day = [], wk = [], all = [];
                for (var i = 0; i < 96; i++) { var hr = (now.getHours() + 24 - (95 - i) / 4) % 24, pk = Math.round(busy(Math.floor(hr)) * rate * (0.6 + rnd() * 0.8));
                    var r = pk ? Math.round((base + 6 * Math.sin((i + seed) / 9) + rnd() * 4) * 10) / 10 : null;
                    if (r != null) all.push(r);
                    day.push({packets: pk, rssi: r, lo: r == null ? null : r - 6 - Math.round(rnd() * 8), hi: r == null ? null : r + 4 + Math.round(rnd() * 6), snr: r == null ? null : Math.round((r + 112) / 3 * 10) / 10}); }
                for (var j = 0; j < 168; j++) { var pk2 = Math.round(busy((now.getHours() + 24 - (167 - j) % 24) % 24) * rate * 4 * (0.5 + rnd()));
                    wk.push({packets: pk2, rssi: pk2 ? Math.round((base + 5 * Math.sin((j + seed) / 13) + rnd() * 3) * 10) / 10 : null}); }
                all.sort(function (a, b) { return a - b; });
                return {day: day, week: wk, packets_24h: day.reduce(function (s2, d2) { return s2 + d2.packets; }, 0), now: all.length ? day.filter(function (d2) { return d2.rssi != null; }).pop().rssi : null,
                    median: all[all.length >> 1], floor: all[0] - 9, peak: all[all.length - 1] + 7, snr: 4.6 + seed / 10};
            };
            return {now: now.toISOString(), hours: hours, week: week, messages: msgs, nodes: nodes, signal: {meshtastic: sigDemo(-104, 9, 3), meshcore: sigDemo(-96, 14, 11)},
                totals: {message: msgs.length, companion: 7, repeater: 4, other: 2}, known: {companion: 23, repeater: 9, other: 4},
                senders: Object.keys(senders).map(function (k) { return senders[k]; }).sort(function (a, b) { return b.messages - a.messages; }),
                stats: {per_network: {meshtastic: mt, meshcore: msgs.length - mt}, packets_24h: hours.reduce(function (s, o) { return s + o.packets; }, 0), busiest_hour: 20, avg_hops: 1.8, max_hops: 4, new_nodes: 2}};
        }

        // ---------- Reception per network (like Device details' signal charts) ----------
        function sigChart(pts, opts) {
            // pts: [{rssi, lo, hi, packets}] evenly spaced, oldest first; null rssi = nothing heard.
            var W = 600, H = 110, n = pts.length, vals = [];
            pts.forEach(function (p) { if (p.rssi != null) vals.push(p.rssi); if (p.lo != null) vals.push(p.lo); if (p.hi != null) vals.push(p.hi); });
            if (vals.length < 2) return '<div class="md-empty md-wait">Nothing heard ' + opts.span + '</div>';
            var lo = Math.floor((Math.min.apply(null, vals) - 3) / 5) * 5, hi = Math.ceil((Math.max.apply(null, vals) + 3) / 5) * 5;
            if (hi - lo < 20) { var mid = (hi + lo) / 2; lo = Math.floor(mid - 10); hi = Math.ceil(mid + 10); }
            var x = function (i) { return (n > 1 ? i / (n - 1) * W : 0).toFixed(1); }, y = function (v) { return (H - 22 - (v - lo) / (hi - lo) * (H - 30)).toFixed(1); };
            var line = css('--k1') || '#7c8cf8', track = css('--ui-track') || css('--bg-tertiary'), muted = css('--text-muted'), sec = css('--text-secondary');
            var out = '', band = '', d = '', prev = false, maxPk = Math.max.apply(null, pts.map(function (p) { return p.packets || 0; }).concat([1]));
            for (var b = 0; b < 6; b++) out += '<rect x="' + (b * 100 + 3) + '" y="0" width="94" height="' + (H - 16) + '" fill="' + track + '" opacity=".55"/>';
            pts.forEach(function (p, i) {
                if (p.lo != null && p.hi != null) band += '<line x1="' + x(i) + '" x2="' + x(i) + '" y1="' + y(p.lo) + '" y2="' + y(p.hi) + '" stroke="' + line + '" stroke-width="2.5" opacity=".22" vector-effect="non-scaling-stroke"/>';
                if (p.rssi != null) { d += (prev ? ' L' : ' M') + x(i) + ' ' + y(p.rssi); prev = true; } else prev = false;
                if (p.packets) out += '<rect x="' + (x(i) - 1.5) + '" y="' + (H - 2 - Math.max(1, p.packets / maxPk * 12)).toFixed(1) + '" width="3" height="' + Math.max(1, p.packets / maxPk * 12).toFixed(1) + '" fill="' + sec + '" opacity=".55"/>';
            });
            var med = opts.median != null ? opts.median : null;
            if (med != null) out += '<line x1="0" x2="' + W + '" y1="' + y(med) + '" y2="' + y(med) + '" stroke="' + sec + '" stroke-dasharray="2 5" stroke-width="1.2" vector-effect="non-scaling-stroke"/>';
            out += band + '<path d="' + d + '" fill="none" stroke="' + line + '" stroke-width="1.6" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>';
            var last = -1; pts.forEach(function (p, i) { if (p.rssi != null) last = i; });
            if (last >= 0) out += '<line x1="' + x(last) + '" x2="' + x(last) + '" y1="' + y(pts[last].rssi) + '" y2="' + y(pts[last].rssi) + '" stroke="' + line + '" stroke-width="7" stroke-linecap="round" vector-effect="non-scaling-stroke"/>';
            return '<div class="md-leg"><span><i style="background:' + line + '"></i>signal dBm</span><span><i style="background:' + line + ';opacity:.3"></i>weakest–strongest</span>' +
                (med != null ? '<span><i style="background:' + muted + '"></i>median ' + Math.round(med) + '</span>' : '') + '<span><i style="background:' + sec + '"></i>packets</span></div>' +
                '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none"><text x="4" y="11" font-size="9" fill="' + muted + '" font-family="ui-monospace,monospace">' + hi + '</text>' +
                '<text x="4" y="' + (H - 20) + '" font-size="9" fill="' + muted + '" font-family="ui-monospace,monospace">' + lo + '</text>' + out + '</svg>' +
                '<div class="md-ticks"><span>' + opts.left + '</span><span>now</span></div>';
        }
        var sigSpan = 12;
        try { if (localStorage.getItem('bw-mesh-sigspan') === '6') sigSpan = 6; } catch (e) {}
        (function () {
            var b = document.getElementById('md-sig');
            if (b) b.addEventListener('click', function (e) {
                if (!e.target.closest('.md-span')) return;
                sigSpan = sigSpan === 12 ? 6 : 12;
                try { localStorage.setItem('bw-mesh-sigspan', String(sigSpan)); } catch (e2) {}
                renderSignal();
            });
        })();
        function renderSignal() {
            var box = document.getElementById('md-sig');
            if (!box || !data || !data.signal) return;
            var tile = function (v, l, k, dec) { return '<div class="md-tile" style="--kc:var(' + k + ')"><b>' + (v == null ? '–' : dec ? Number(v).toFixed(1) : Math.round(v)) + '</b><span>' + l + '</span></div>'; };
            ['meshtastic', 'meshcore'].forEach(function (net) {
                var s = data.signal[net] || {}, week = s.week || [], weekPts = [];
                for (var i = 0; i < week.length; i += 2) { var a = week[i], b = week[i + 1] || {}, rs = [a.rssi, b.rssi].filter(function (v) { return v != null; });
                    weekPts.push({rssi: rs.length ? rs.reduce(function (p, q) { return p + q; }, 0) / rs.length : null, packets: (a.packets || 0) + (b.packets || 0)}); }
                var col = box.querySelector('.md-sig-col[data-sig="' + net + '"]');
                // The last 6 or 12 hours (15-minute slots) and the last 7 days.
                var half = (s.day || []).slice(-sigSpan * 4), rs = [], lows = [], highs = [], snrs = [], pk = 0, nowV = null;
                half.forEach(function (d2) { pk += d2.packets || 0; if (d2.rssi != null) { rs.push(d2.rssi); nowV = d2.rssi; }
                    if (d2.lo != null) lows.push(d2.lo); if (d2.hi != null) highs.push(d2.hi); if (d2.snr != null) snrs.push(d2.snr); });
                rs.sort(function (a, b) { return a - b; });
                var med = rs.length ? rs[rs.length >> 1] : null;
                col.querySelector('.md-pk').textContent = pk + ' packets heard last ' + sigSpan + ' h';
                col.querySelector('.md-sig-body').innerHTML =
                    '<div class="md-tiles">' + tile(nowV, 'now', '--k1') + tile(lows.length ? Math.min.apply(null, lows) : null, 'weakest', '--k5') +
                    tile(highs.length ? Math.max.apply(null, highs) : null, 'strongest', '--k3') + tile(snrs.length ? snrs.reduce(function (a, b) { return a + b; }, 0) / snrs.length : null, 'SNR avg', '--k4', true) + '</div>' +
                    '<div class="md-ch"><div class="md-ch-t"><button type="button" class="md-span" title="Switch between 6 and 12 hours">Reception · ' + sigSpan + ' h</button></div>' + sigChart(half, {left: sigSpan + ' h ago', median: med, span: 'in the last ' + sigSpan + ' h'}) + '</div>' +
                    '<div class="md-ch"><div class="md-ch-t">Reception · 7 days</div>' + sigChart(weekPts, {left: new Date(Date.now() - 6 * 864e5).toLocaleDateString([], {day: 'numeric', month: 'short'}), median: s.median, span: 'in 7 days'}) + '</div>';
            });
        }
        function load() {
            var p = DEMO ? Promise.resolve(demo()) : fetch('/api/mesh/day').then(function (r) { return r.json(); });
            p.then(function (d) {
                data = d;
                var any = d.hours.some(function (o) { return o.message || o.companion || o.repeater || o.other || o.packets; });
                card.hidden = !any;
                if (any) render();
                renderSignal();
            }).catch(function () {});
        }

        function render() {
            var d = data, nowD = new Date(d.now), NOW = nowD.getHours(), MIN = nowD.getMinutes();
            card.querySelector('.md-chips').innerHTML = KINDS.map(function (c) {
                return '<button type="button" class="rd-chip' + (focus === c.k ? ' on' : focus ? ' dim' : '') + '" data-kind="' + c.k + '" aria-pressed="' + (focus === c.k) + '" title="' + (focus === c.k ? 'Back to all' : 'Show more about ' + c.label.toLowerCase()) + '" style="--cc:' + col(c.k) + '">' +
                    '<b>' + (d.totals[c.k] || 0) + '</b><span>' + c.label + '</span><i>' + (c.k === 'message' ? c.unit : (d.known[c.k] || 0) + ' known · ' + c.unit) + '</i></button>';
            }).join('');
            var svg = card.querySelector('.md-ring svg'), C = 180;
            function pt(a, r) { return [(C + r * Math.cos(a)).toFixed(1), (C + r * Math.sin(a)).toFixed(1)]; }
            function ang(h) { return (h / 24) * 2 * Math.PI - Math.PI / 2; }
            function seg(h0, h1, r0, r1, extra) { var a0 = ang(h0), a1 = ang(h1), p0 = pt(a0, r0), p1 = pt(a1, r0), p2 = pt(a1, r1), p3 = pt(a0, r1);
                return '<path ' + extra + ' d="M' + p0 + ' A' + r0 + ' ' + r0 + ' 0 0 1 ' + p1 + ' L' + p2 + ' A' + r1 + ' ' + r1 + ' 0 0 0 ' + p3 + ' Z"/>'; }
            var lit = function (k) { return !focus || focus === k; };
            var weight = function (o, k) { return Math.log(1 + (o[k] || 0)); };
            var maxStack = Math.max.apply(null, d.hours.map(function (o) { return KINDS.reduce(function (s, c) { return s + weight(o, c.k); }, 0); }).concat([Math.log(21)]));
            var maxPk = Math.max.apply(null, d.hours.map(function (o) { return o.packets || 0; }).concat([1]));
            var weekKey = focus === 'message' ? 'message' : focus ? 'nodes' : null, weekMax = {message: 1, nodes: 1};
            d.week.forEach(function (row) { row.forEach(function (o) { weekMax.message = Math.max(weekMax.message, o.message); weekMax.nodes = Math.max(weekMax.nodes, o.nodes); }); });

            function draw(active) {
                var track = css('--ui-track') || css('--bg-tertiary'), faint = css('--text-muted'), acc = css('--ui-accent'), out = '';
                for (var m = 0; m < 120; m++) { var a = m / 120 * 2 * Math.PI - Math.PI / 2, big = m % 5 === 0, q0 = pt(a, big ? 124 : 126), q1 = pt(a, 129);
                    out += '<line x1="' + q0[0] + '" y1="' + q0[1] + '" x2="' + q1[0] + '" y2="' + q1[1] + '" stroke="' + faint + '" stroke-width="' + (big ? 1.2 : .6) + '" opacity="' + (big ? .7 : .35) + '"/>'; }
                d.hours.forEach(function (o, h) {
                    var on = active == null || active === h, r = 132, pad = 0.06;
                    out += seg(h + pad, h + 1 - pad, 132, 170, 'fill="' + track + '" opacity=".35"');
                    KINDS.forEach(function (c) { var len = weight(o, c.k) / maxStack * 38;
                        if (len > 0.3) { out += seg(h + pad, h + 1 - pad, r, r + len, 'fill="' + col(c.k) + '" opacity="' + (!lit(c.k) ? .1 : on ? .92 : .25) + '"'); r += len + 0.8; } });
                    // all packets heard: a thin outer band, brighter = busier air
                    if (o.packets) out += seg(h + pad, h + 1 - pad, 173, 177, 'fill="' + css('--text-secondary') + '" opacity="' + ((on ? .15 : .05) + (on ? .75 : .2) * Math.sqrt(o.packets / maxPk)) + '"');
                    d.week.forEach(function (row, w) { var o2 = row[h], r0 = 86 - w * 7, k2 = weekKey || (o2.message ? 'message' : 'nodes'), v = o2[k2];
                        out += seg(h + .04, h + .96, r0, r0 + 4.5, 'fill="' + track + '" opacity=".5"');
                        if (v) out += seg(h + .04, h + .96, r0, r0 + 4.5, 'fill="' + (k2 === 'message' ? col('message') : col(focus && focus !== 'message' ? focus : 'companion')) + '" opacity="' + ((on ? .3 : .1) + (on ? .7 : .2) * Math.sqrt(v / weekMax[k2])) + '"'); });
                    if (active === h) out += seg(h, h + 1, 36, 180, 'fill="none" stroke="' + acc + '" stroke-width="1.4"');
                });
                // messages in orbit at their minute: deeper in = more hops away
                if (lit('message')) d.messages.forEach(function (msg) {
                    var t = new Date(msg.ts), a = ang(t.getHours() + t.getMinutes() / 60), c = pt(a, 117 - Math.min(msg.hops == null ? 0 : msg.hops, 5) * 4.5);
                    var on = active == null || active === t.getHours();
                    out += '<circle cx="' + c[0] + '" cy="' + c[1] + '" r="2.7" fill="' + col(msg.network) + '" opacity="' + (on ? .95 : .2) + '"/>';
                });
                for (var h4 = 0; h4 < 24; h4 += 3) { var tp = pt(ang(h4), 190); out += '<text x="' + tp[0] + '" y="' + (Number(tp[1]) + 4) + '" text-anchor="middle" font-size="10" fill="' + faint + '" font-family="ui-monospace,monospace">' + hh(h4) + '</text>'; }
                var na = ang(NOW + MIN / 60), n0 = pt(na, 36), n1 = pt(na, 180);
                out += '<line x1="' + n0[0] + '" y1="' + n0[1] + '" x2="' + n1[0] + '" y2="' + n1[1] + '" stroke="' + css('--k3') + '" stroke-width="2.2"/>' +
                    '<rect class="rd-now" x="' + (Number(n1[0]) - 3.5) + '" y="' + (Number(n1[1]) - 3.5) + '" width="7" height="7" fill="' + css('--k3') + '"/>';
                var vis = svg.querySelector('.md-vis');
                if (!vis) {
                    var hits = '';
                    for (var x = 0; x < 24; x++) hits += seg(x, x + 1, 34, 188, 'fill="transparent" class="md-hit" data-h="' + x + '" tabindex="0" role="button" aria-label="' + hh(x) + ':00" style="cursor:pointer;outline:none"');
                    svg.innerHTML = '<g class="md-vis"></g><g>' + hits + '</g>';
                    vis = svg.querySelector('.md-vis');
                    svg.querySelectorAll('.md-hit').forEach(function (el) { var hr = +el.getAttribute('data-h');
                        el.addEventListener('mouseenter', function () { if (pinned == null && shownH !== hr) showFn(hr); });
                        el.addEventListener('focus', function () { showFn(hr); });
                        el.addEventListener('click', function (e) { e.stopPropagation(); pinned = pinned === hr ? null : hr; showFn(pinned); }); });
                    svg.addEventListener('mouseleave', function () { if (pinned == null) showFn(null); });
                }
                vis.innerHTML = out;
            }

            var side = card.querySelector('.md-side');
            var row = function (cc, t, nm, tg, dt) { return '<div class="rd-ev" style="--cc:' + cc + '"><span class="tm">' + t + '</span><span class="nm">' + nm + '</span><span class="tg">' + tg + '</span><span class="dt">' + dt + '</span></div>'; };
            var stat = function (v, l) { return '<div class="rd-stat"><b>' + v + '</b><span>' + l + '</span></div>'; };
            var msgRow = function (m) { return row(col(m.network), tm(m.ts), netTag(m.network) + esc(m.sender_name || m.sender_id || '?') + ' <i>' + esc(m.channel || '') + '</i>', hopsTxt(m.hops), m.rssi != null ? Math.round(m.rssi) + ' dBm' : ''); };
            var nodeRow = function (n) { return row(col(n.kind), tm(n.last), netTag(n.network) + esc(n.name || n.node) + (n.new ? ' <b class="md-new">new</b>' : '') + ' <i>' + esc(n.role) + '</i>',
                hopsTxt(n.min_hops), (n.rssi != null ? Math.round(n.rssi) + ' dBm · ' : '') + (n.snr != null ? 'SNR ' + Number(n.snr).toFixed(1) + ' · ' : '') + n.hours_24h + ' h'); };
            var inHour = function (iso, h) { return h == null || new Date(iso).getHours() === h; };

            function overview(h) {
                var hr = h == null ? NOW : h, o = d.hours[hr];
                var ms = d.messages.filter(function (m) { return inHour(m.ts, hr); }).reverse();
                side.innerHTML = '<div class="md-hour" style="--kc:' + css('--ui-accent') + '"><div class="cap">' + hh(hr) + ':00–' + hh((hr + 1) % 24) + ':00' + (h == null ? ' (now)' : pinned != null ? ' · locked' : '') + '</div>' +
                    '<div class="rd-counts">' + KINDS.map(function (c) { return '<span style="--cc:' + col(c.k) + '"><i></i>' + (o[c.k] || 0) + ' ' + c.label.toLowerCase() + '</span>'; }).join('') +
                    '<span style="--cc:' + css('--text-secondary') + '"><i></i>' + (o.packets || 0) + ' packets</span></div>' +
                    (ms.length ? ms.map(msgRow).join('') : '<div class="md-empty">No messages this hour.</div>') + '</div>' +
                    '<div style="--kc:' + col('message') + '"><div class="cap">Most active · 24 h</div>' + (d.senders.length ? d.senders.map(function (s) {
                        return row(col(s.network), s.messages + '×', netTag(s.network) + esc(s.name), s.hops != null ? '~' + s.hops + ' hops' : '', agoTxt(s.last)); }).join('') : '<div class="md-empty">No messages in the last 24 h.</div>') + '</div>' +
                    '<div style="--kc:' + col('repeater') + '"><div class="cap">Repeaters heard · 24 h</div>' + (function () { var rp = d.nodes.filter(function (n) { return n.kind === 'repeater'; });
                        return rp.length ? rp.map(nodeRow).join('') : '<div class="md-empty">None heard in the last 24 h.</div>'; })() + '</div>';
            }
            function focused(h) {
                var when = h == null ? 'last 24 h' : hh(h) + ':00–' + hh((h + 1) % 24) + ':00' + (pinned != null ? ' · locked' : '');
                var label = KINDS.filter(function (c) { return c.k === focus; })[0].label, html = '', list = '';
                if (focus === 'message') {
                    var ms = d.messages.filter(function (m) { return inHour(m.ts, h); }).reverse(), st = d.stats;
                    html = stat(ms.length, 'messages') + stat((st.per_network.meshtastic || 0) + ' / ' + (st.per_network.meshcore || 0), 'Meshtastic / MeshCore') +
                        stat(st.avg_hops != null ? st.avg_hops : '–', 'average hops') + stat(st.max_hops != null ? st.max_hops : '–', 'most hops') + stat(st.busiest_hour != null ? hh(st.busiest_hour) + ':00' : '–', 'busiest hour');
                    list = ms.map(msgRow).join('');
                    if (d.senders.length) list += '<div class="cap rd-sub">Who writes · 24 h</div>' + d.senders.map(function (s) {
                        return row(col(s.network), s.messages + '×', netTag(s.network) + esc(s.name), s.hops != null ? '~' + s.hops + ' hops' : '', agoTxt(s.last)); }).join('');
                } else {
                    var ns = d.nodes.filter(function (n) { return n.kind === focus && (h == null || (n.hours || []).indexOf(h) >= 0); });
                    var direct = ns.filter(function (n) { return n.min_hops === 0; }).length, nw = ns.filter(function (n) { return n.new; }).length;
                    html = stat(ns.length, 'heard ' + (h == null ? '24 h' : 'this hour')) + stat(d.known[focus] || 0, 'known in all') + stat(direct, 'heard directly') + stat(nw, 'new today') +
                        stat(ns.filter(function (n) { return n.network === 'meshcore'; }).length + ' / ' + ns.filter(function (n) { return n.network === 'meshtastic'; }).length, 'MeshCore / Meshtastic');
                    list = ns.map(nodeRow).join('');
                }
                side.innerHTML = '<div class="rd-focus" style="--kc:' + col(focus) + '"><div class="cap">' + label + ' · ' + when + '<button type="button" class="rd-back">all kinds &times;</button></div>' +
                    '<div class="rd-stats">' + html + '</div><div class="rd-list">' + (list || '<div class="md-empty">Nothing ' + (h == null ? 'in the last 24 h.' : 'this hour.') + '</div>') + '</div></div>';
            }
            function show(h) {
                shownH = h;
                var fk = focus || 'message', big = card.querySelector('.md-center .v'), lbl = card.querySelector('.md-center .l');
                var word = {message: 'messages', companion: 'companions', repeater: 'repeaters', other: 'other nodes'}[fk];
                big.style.color = col(fk);
                big.textContent = h == null ? (d.totals[fk] || 0) : (d.hours[h][fk] || 0);
                lbl.textContent = word + '\n' + (h == null ? '24 h' : hh(h) + '–' + hh((h + 1) % 24));
                side.classList.toggle('focus', !!focus);
                if (focus) focused(h); else overview(h);
                draw(h);
            }
            showFn = show;
            show(pinned);
        }
        card.addEventListener('click', function (e) {
            var chip = e.target.closest('.rd-chip');
            if (chip || e.target.closest('.rd-back')) { focus = chip && focus !== chip.dataset.kind ? chip.dataset.kind : null; render(); return; }
            if (pinned != null && !e.target.closest('.md-hit')) { pinned = null; render(); }
        });
        load();
        setInterval(function () { if (!document.hidden) load(); }, 60000);
    })();


    // ---------- Node radar: nodes with a position, by distance and bearing from here ----------
    (function () {
        var card = document.getElementById('mr-card');
        if (!card) return;
        var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
        var KIND = {companion: ['Companions', '--k5'], repeater: ['Repeaters', '--k3'], other: ['Rooms & sensors', '--k6']};
        var data = null, sel = null, filter = '', zoom = 0;
        try { zoom = +localStorage.getItem('bluewatch_mesh_radar_zoom') || 0; } catch (e) {}
        function css(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
        function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); }
        function km(m) { return m == null ? '–' : m < 1000 ? Math.round(m) + ' m' : m < 10000 ? (m / 1000).toFixed(1) + ' km' : Math.round(m / 1000) + ' km'; }
        function age(s) { return s == null ? '' : s < 90 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' d ago'; }
        function hops(h) { return h == null ? '' : h === 0 ? 'direct' : h + (h === 1 ? ' hop' : ' hops'); }
        function key(n) { return n.network + ':' + n.node; }
        function dot(kind) {
            var c = 'var(' + KIND[kind][1] + ')', sh = kind === 'repeater' ? '<rect x="2.5" y="2.5" width="7" height="7" transform="rotate(45 6 6)" fill="' + c + '"/>'
                : kind === 'other' ? '<rect x="2" y="2" width="8" height="8" fill="' + c + '"/>' : '<circle cx="6" cy="6" r="4" fill="' + c + '"/>';
            return '<svg class="mr-dot" viewBox="0 0 12 12">' + sh + '</svg>';
        }

        function demo() {
            var rnd = (function (s) { return function () { s = (s * 16807) % 2147483647; return s / 2147483647; }; })(19);
            var names = ['Ridge Repeater', 'Harbour Room', 'Fjellrev', 'Solar Node 2', 'Kystvakt', 'Tromsø-Rpt', 'Hiker-07', 'Cabin', 'Ferry 12', 'Weather-3', 'Nordlys Base', 'Island Rpt'];
            var roles = ['repeater', 'room server', 'companion', 'repeater', 'companion', 'repeater', 'companion', 'companion', 'client', 'sensor', 'companion', 'router'];
            var kinds = {repeater: 'repeater', router: 'repeater', 'room server': 'other', sensor: 'other', companion: 'companion', client: 'companion'};
            var nodes = names.map(function (n, i) {
                var d = Math.round(300 + Math.pow(rnd(), 1.6) * 38000), b = Math.round(rnd() * 3600) / 10;
                return {network: i % 3 ? 'meshcore' : 'meshtastic', node: 'demo' + i, name: n, role: roles[i], kind: kinds[roles[i]], distance_m: d, bearing: b,
                    cardinal: ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.floor((b + 22.5) / 45) % 8], min_hops: i % 4 === 0 ? 0 : i % 3, hops: i % 3,
                    rssi: -70 - Math.round(d / 900), snr: Math.round((9 - d / 5000) * 10) / 10, age_s: i < 4 ? 120 + i * 200 : Math.round(rnd() * 200000), lat: null, lon: null};
            }).sort(function (a, b) { return a.distance_m - b.distance_m; });
            ['Bike-Tracker', 'Mountain Rpt', 'Kayak 4'].forEach(function (n, i) {
                nodes.push({network: i ? 'meshtastic' : 'meshcore', node: 'nopos' + i, name: n, role: i === 1 ? 'router' : 'client', kind: i === 1 ? 'repeater' : 'companion',
                    min_hops: i + 1, hops: i + 1, rssi: -105 - i * 3, snr: -2 - i, age_s: 900 + i * 4000, packets: 3 + i, first_seen: new Date(Date.now() - 3 * 864e5).toISOString()}); });
            return {here: {lat: 0, lon: 0, source: 'MeshCore node'}, own_name: 'BlueWatch Demo', nodes: nodes, unplaced: 3, position_text: ''};
        }

        // ---- status lights and the 24-hour replay (meshpackets.py) ----
        var lights = {}, rp = {d: null, by: {}, on: false, slot: 143, timer: null, at: 0};
        var WORD = {green: 'on time', yellow: 'late', orange: 'very late', red: 'missing', grey: 'learning'};
        function dur(m) { return m == null ? '?' : m < 60 ? m + ' min' : m < 2880 ? (m / 60).toFixed(m < 600 ? 1 : 0) + ' h' : Math.round(m / 1440) + ' d'; }
        function lamp(n) { var L = lights[key(n)]; if (!L) return '';
            return '<i class="lamp ' + L.light + '" title="' + WORD[L.light] + (L.usual_min != null ? ': quiet ' + dur(L.late_min) + ', usually every ' + dur(L.usual_min) : '') + '"></i>'; }
        function statusKV(n) { var L = lights[key(n)]; if (!L) return '';
            return '<span>Status</span><b><i class="lamp ' + L.light + '"></i>' + WORD[L.light] + (L.usual_min != null ? ' · usually every ' + dur(L.usual_min) : ' · ' + (L.visits || 0) + ' visits so far') + '</b>'; }
        function demoLights(d) { var out = {}; (d.nodes || []).forEach(function (n, i) { var a = n.age_s || 0;
            out[key(n)] = {light: i % 7 === 6 ? 'grey' : a < 3600 ? 'green' : a < 21600 ? 'yellow' : a < 86400 ? 'orange' : 'red', late_min: Math.round(a / 60), usual_min: i % 7 === 6 ? null : 30 + (i % 4) * 30, visits: 12}; }); return out; }
        function demoReplay(d) { var nodes = (d.nodes || []).map(function (n, i) { var s = [], every = [3, 6, 2, 12, 4, 8, 18, 5, 24, 7, 9, 11, 30, 4, 6][i % 15];
            for (var k = i % every; k < 144; k += every) if (!(n.age_s > 86400 && k > 60)) s.push(k); return {network: n.network, node: n.node, slots: s}; });
            return {start: new Date(Date.now() - 864e5).toISOString(), slot_min: 10, slots: 144, nodes: nodes}; }
        function loadExtra(d) {
            if (DEMO) { lights = demoLights(d); if (!rp.d) setReplay(demoReplay(d)); return; }
            fetch('/api/mesh2/lights').then(function (r) { return r.json(); }).then(function (x) {
                var o = {}; (x.nodes || []).forEach(function (n) { o[key(n)] = n; }); lights = o; render(); }).catch(function () {});
            if (Date.now() - rp.at > 300000 && !rp.on) { rp.at = Date.now();
                fetch('/api/mesh2/replay').then(function (r) { return r.json(); }).then(setReplay).catch(function () {}); }
        }
        function setReplay(x) {
            rp.d = x; rp.by = {}; (x.nodes || []).forEach(function (n) { var o = {}; n.slots.forEach(function (k) { o[k] = 1; }); rp.by[key(n)] = o; });
            var cnt = [], mx = 1; for (var k = 0; k < 144; k++) { var c = 0; for (var q in rp.by) if (rp.by[q][k]) c++; cnt.push(c); if (c > mx) mx = c; }
            rp.cnt = cnt; rp.mx = mx; drawStrip();
        }
        function drawStrip() {
            if (!rp.cnt) return;
            document.getElementById('mr-strip').innerHTML = rp.cnt.map(function (c, k) { var h = 26 * c / rp.mx, on = rp.on && k === rp.slot;
                return '<rect x="' + k + '" y="' + (27 - h).toFixed(1) + '" width=".8" height="' + h.toFixed(1) + '" fill="' + (on ? 'var(--text-primary)' : 'var(--ui-accent)') + '" opacity="' + (on ? 1 : rp.on ? 0.4 : 0.6) + '"><title>' + c + ' nodes</title></rect>'; }).join('');
        }
        function slotTime(k) { return new Date(Date.parse(rp.d.start) + (k + 1) * rp.d.slot_min * 60000); }
        function setSlot(k) {
            rp.slot = Math.max(0, Math.min(143, k));
            var now = performance.now();
            plots.forEach(function (p) { if (rp.by[p.k] && rp.by[p.k][rp.slot]) flares[p.k] = now; });
            var t = slotTime(rp.slot), n = rp.cnt ? rp.cnt[rp.slot] : 0;
            document.getElementById('mr-slot').value = rp.slot;
            document.getElementById('mr-rt').textContent = 'replay ' + t.toTimeString().slice(0, 5) + ' · ' + n + (n === 1 ? ' node' : ' nodes') + ' heard in these 10 minutes';
            drawStrip();
            if (!running) frame(performance.now());
        }
        function replayOn(on, k) {
            rp.on = on;
            ['mr-slot', 'mr-live'].forEach(function (id) { document.getElementById(id).hidden = !on; });
            if (!on) { clearInterval(rp.timer); rp.timer = null; document.getElementById('mr-play').textContent = 'Replay 24 h';
                document.getElementById('mr-rt').textContent = 'last 24 h, nodes heard per 10 minutes · click the strip to look back'; drawStrip(); if (!running) frame(performance.now()); return; }
            setSlot(k == null ? rp.slot : k);
        }
        // how solid a node is drawn: by its age live, by the replay slot when replaying
        function lvl(p) {
            if (!rp.on) return levelA(p.n.age_s);
            var b = rp.by[p.k] || {};
            return b[rp.slot] ? 1 : (b[rp.slot - 1] || b[rp.slot - 2]) ? 0.45 : 0.1;
        }
        document.getElementById('mr-play').addEventListener('click', function () {
            if (!rp.d) return;
            var b = this;
            if (rp.timer) { clearInterval(rp.timer); rp.timer = null; b.textContent = 'Play'; return; }
            if (!rp.on || rp.slot >= 143) replayOn(true, 0);
            b.textContent = 'Pause';
            rp.timer = setInterval(function () { if (rp.slot >= 143) { clearInterval(rp.timer); rp.timer = null; b.textContent = 'Play'; return; } setSlot(rp.slot + 1); }, 220);
        });
        document.getElementById('mr-live').addEventListener('click', function () { replayOn(false); });
        document.getElementById('mr-slot').addEventListener('input', function () { setSlot(+this.value); });
        document.getElementById('mr-strip').addEventListener('click', function (e) {
            if (!rp.d) return; var r = this.getBoundingClientRect();
            var k = Math.floor((e.clientX - r.left) / r.width * 144);
            if (!rp.on) replayOn(true, k); else setSlot(k);
            if (rp.timer) { clearInterval(rp.timer); rp.timer = null; document.getElementById('mr-play').textContent = 'Play'; }
        });

        function load() {
            var p = DEMO ? Promise.resolve(demo()) : fetch('/api/mesh/radar').then(function (r) { return r.json(); });
            p.then(function (d) {
                // a node heard again since the last look sends a ping
                (d.nodes || []).forEach(function (n) { var k = key(n), t = DEMO ? (n.age_s < 600 && Math.random() < 0.5 ? Date.now() : 0) : Date.parse(n.last_seen || 0) || 0;
                    if (lastSeen[k] != null && t > lastSeen[k]) pings.push({k: k, t0: performance.now() + Math.random() * 1500});
                    lastSeen[k] = Math.max(lastSeen[k] || 0, t); });
                data = d; loadExtra(d); render();
            }).catch(function () {});
        }


        // ---- the radar screen, drawn every frame: dotted rings, a turning sweep
        // with a fading tail, pulse rings from the centre, and a blip with the
        // node's name each time the sweep passes a node. After the T-Pager.
        // After wadamesh's Constellation screensaver (behaviour only, own code).
        var plots = [], flares = {}, pings = [], sonar = [], lastAng = null, running = false, visible = true, SWEEP_MS = 6000;
        var clutter = [];
        (function () { var r0 = 11; for (var i = 0; i < 70; i++) { r0 = (r0 * 16807) % 2147483647; var a = r0 / 2147483647 * 360; r0 = (r0 * 16807) % 2147483647; clutter.push({a: a, r: 0.12 + 0.86 * Math.sqrt(r0 / 2147483647)}); } })();
        // How solid a node is by when it was last heard: under 10 min solid, over 6 h a ghost.
        function levelA(age) { return age == null ? 0.2 : age < 600 ? 1 : age < 3600 ? 0.62 : age < 21600 ? 0.42 : 0.2; }
        var lastSeen = {};
        var canvas = card.querySelector('.mr-radar canvas'), ctx = canvas.getContext('2d');
        var still = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        function rgb(c) { ctx.fillStyle = '#000'; ctx.fillStyle = c || '#888'; var v = ctx.fillStyle;
            if (v[0] === '#') return [parseInt(v.slice(1, 3), 16), parseInt(v.slice(3, 5), 16), parseInt(v.slice(5, 7), 16)];
            var m = v.match(/[\d.]+/g) || [136, 136, 136]; return [+m[0], +m[1], +m[2]]; }
        function rgba(c, a) { return 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + Math.max(0, Math.min(1, a)).toFixed(3) + ')'; }
        function frame(now) {
            if (!data || !data.here) { running = false; return; }
            var W = canvas.clientWidth, H = canvas.clientHeight, dpr = window.devicePixelRatio || 1;
            if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) { canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); }
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, W, H);
            var CX = W / 2, C = H / 2, R = Math.min(H / 2 - 10, W / 2 - 10), acc = rgb(css('--ui-accent')), txt = rgb(css('--text-primary')), mono = 'ui-monospace, SFMono-Regular, Menlo, monospace';
            var rad = function (deg) { return (deg - 90) * Math.PI / 180; }, RING_A = 0.38;
            // range rings: dotted and faint, a scale rather than content
            ctx.lineCap = 'round';
            [0.36, 0.68, 1].forEach(function (f) {
                ctx.beginPath(); ctx.setLineDash([0.01, 6]); ctx.lineWidth = 1.8;
                ctx.strokeStyle = rgba(acc, RING_A); ctx.arc(CX, C, R * f, 0, Math.PI * 2); ctx.stroke();
            });
            ctx.setLineDash([]);
            // the beam: one turn in six seconds, a 40 degree afterglow behind it
            var ang = still ? 40 : ((now % SWEEP_MS) / SWEEP_MS) * 360;
            if (lastAng != null && !still && ang < lastAng) sonar.push(now);          // passed north: a ring rolls out
            for (var i = 0; i < 40; i++) {
                ctx.beginPath(); ctx.moveTo(CX, C); ctx.arc(CX, C, R, rad(ang - i - 1), rad(ang - i)); ctx.closePath();
                ctx.fillStyle = rgba(acc, 0.36 * Math.pow(1 - i / 40, 2)); ctx.fill();
            }
            ctx.beginPath(); ctx.moveTo(CX, C); ctx.lineTo(CX + R * Math.cos(rad(ang)), C + R * Math.sin(rad(ang)));
            ctx.strokeStyle = rgba(acc, 0.7); ctx.lineWidth = 1.2; ctx.stroke();
            // faint returns scattered in the afterglow, like a radar's clutter
            clutter.forEach(function (c) { var behind = ((ang - c.a) % 360 + 360) % 360; if (behind > 40) return;
                ctx.beginPath(); ctx.arc(CX + c.r * R * Math.cos(rad(c.a)), C + c.r * R * Math.sin(rad(c.a)), 1.1, 0, Math.PI * 2);
                ctx.fillStyle = rgba(acc, 0.5 * (1 - behind / 40)); ctx.fill(); });
            // the sonar ring
            sonar = sonar.filter(function (t0) { return now - t0 < 1800; });
            sonar.forEach(function (t0) { var p = (now - t0) / 1800;
                ctx.beginPath(); ctx.arc(CX, C, R * p, 0, Math.PI * 2); ctx.strokeStyle = rgba(acc, RING_A * (1 - p)); ctx.lineWidth = 1.4; ctx.stroke(); });
            // a node the beam crosses flares and settles back
            if (lastAng != null && !still) {
                var from = lastAng, to = ang < lastAng ? ang + 360 : ang;
                plots.forEach(function (p) { var b = p.ang < from ? p.ang + 360 : p.ang; if (b > from && b <= to) flares[p.k] = now; });
            }
            lastAng = ang;
            // routes: nodes heard directly, with light running in along the fresh ones
            plots.forEach(function (p) {
                if (p.n.min_hops !== 0) return;
                var x = CX + p.x * R, y = C + p.y * R, la = lvl(p) * (sel && sel !== p.k ? 0.3 : 1);
                ctx.beginPath(); ctx.moveTo(CX, C); ctx.lineTo(x, y); ctx.strokeStyle = rgba(acc, 0.32 * la); ctx.lineWidth = 1; ctx.stroke();
                if (!rp.on && p.n.age_s != null && p.n.age_s < 600 && !still) {
                    var len = Math.hypot(x - CX, y - C), off = (now / 1000 * 26) % 14;
                    ctx.setLineDash([3, 11]); ctx.lineDashOffset = off; ctx.beginPath(); ctx.moveTo(CX, C); ctx.lineTo(x, y);
                    ctx.strokeStyle = rgba(acc, 0.9); ctx.lineWidth = 1.6; ctx.stroke(); ctx.setLineDash([]); ctx.lineDashOffset = 0;
                }
            });
            // pings: a packet came in from this node; never brighter than the rings
            pings = pings.filter(function (g) { return now - g.t0 < 1600 && !rp.on; });
            pings.forEach(function (g) { if (now < g.t0) return; var p = plots.filter(function (q) { return q.k === g.k; })[0]; if (!p) return;
                var u = (now - g.t0) / 1600;
                ctx.beginPath(); ctx.arc(CX + p.x * R, C + p.y * R, 4 + 20 * u, 0, Math.PI * 2);
                ctx.strokeStyle = rgba(acc, RING_A * (1 - u)); ctx.lineWidth = 1.3; ctx.stroke(); });
            // the nodes: dot = companion, hollow diamond = repeater, hollow square = room or sensor
            var placedLabels = [];
            plots.forEach(function (p) {
                var x = CX + p.x * R, y = C + p.y * R, col = rgb(css(KIND[p.n.kind][1]));
                var fl = flares[p.k] != null ? Math.max(0, 1 - (now - flares[p.k]) / 1400) : 0;
                var a = Math.min(1, lvl(p) + 0.6 * fl) * (sel && sel !== p.k ? 0.35 : 1);
                if (fl > 0) { ctx.beginPath(); ctx.arc(x, y, 5 + 5 * fl, 0, Math.PI * 2); ctx.fillStyle = rgba(col, 0.28 * fl); ctx.fill(); }
                ctx.strokeStyle = rgba(col, a); ctx.fillStyle = rgba(col, a); ctx.lineWidth = 1.4;
                var s2 = 1 + 0.35 * fl;
                if (p.n.kind === 'repeater') { ctx.beginPath(); ctx.moveTo(x, y - 5 * s2); ctx.lineTo(x + 5 * s2, y); ctx.lineTo(x, y + 5 * s2); ctx.lineTo(x - 5 * s2, y); ctx.closePath(); ctx.stroke(); }
                else if (p.n.kind === 'other') { ctx.strokeRect(x - 3.5 * s2, y - 3.5 * s2, 7 * s2, 7 * s2); }
                else { ctx.beginPath(); ctx.arc(x, y, 3 * s2, 0, Math.PI * 2); ctx.fill(); }
                if (sel === p.k) { ctx.beginPath(); ctx.arc(x, y, 11, 0, Math.PI * 2); ctx.strokeStyle = rgba(acc, 0.9); ctx.lineWidth = 1.2; ctx.stroke(); }
                // names: repeaters and the selected node always, others while they flare
                var show = sel === p.k ? 1 : Math.max(p.n.kind === 'repeater' ? 0.45 * lvl(p) : 0, rp.on && lvl(p) === 1 ? 0.8 : 0, fl);
                if (show > 0.02) {
                    ctx.font = (sel === p.k || fl > 0.3 ? '600 13px ' : '11px ') + mono; ctx.textBaseline = 'middle';
                    // names go outward, unless that would run off the edge
                    var tw = ctx.measureText(p.name).width, right = p.x >= 0;
                    if (right && x + 11 + tw > W - 2) right = false; else if (!right && x - 11 - tw < 2) right = true;
                    ctx.textAlign = right ? 'left' : 'right';
                    // and never across another name: step down until free
                    var lx = right ? x + 11 : x - 11 - tw, ly = y + (p.stack || 0) * 15;
                    for (var tries = 0; tries < 5 && placedLabels.some(function (b) { return lx < b[0] + b[2] && lx + tw > b[0] && Math.abs(ly - b[1]) < 13; }); tries++) ly += 13;
                    placedLabels.push([lx, ly, tw]);
                    ctx.fillStyle = rgba(txt, show); ctx.fillText(p.name, x + (right ? 11 : -11), ly);
                }
            });
            // you: a core that pulses, with a ring
            var pulse = still ? 0.5 : 0.5 + 0.5 * Math.sin(now / 900);
            ctx.beginPath(); ctx.arc(CX, C, 8 + 3 * pulse, 0, Math.PI * 2); ctx.fillStyle = rgba(acc, 0.12 + 0.1 * pulse); ctx.fill();
            ctx.beginPath(); ctx.arc(CX, C, 7, 0, Math.PI * 2); ctx.strokeStyle = rgba(acc, 0.9); ctx.lineWidth = 1.5; ctx.stroke();
            ctx.beginPath(); ctx.arc(CX, C, 2.8, 0, Math.PI * 2); ctx.fillStyle = rgba(acc, 1); ctx.fill();
            var clk = rp.on && rp.d ? slotTime(rp.slot) : new Date(), pad = function (n) { return String(n).padStart(2, '0'); };
            card.querySelector('.mr-time').textContent = pad(clk.getHours()) + ':' + pad(clk.getMinutes());
            card.querySelector('.mr-date').textContent = (rp.on ? 'REPLAY · ' : '') + clk.toLocaleDateString('en-GB', {weekday: 'short', day: 'numeric', month: 'short'}).toUpperCase();
            running = !still && visible && !document.hidden;
            if (running) requestAnimationFrame(frame);
        }
        if ('IntersectionObserver' in window) new IntersectionObserver(function (es) {
            visible = es[0].isIntersecting;
            if (visible && !running && data) frame(performance.now());
        }).observe(canvas);
        document.addEventListener('visibilitychange', function () { if (!document.hidden && !running && data) frame(performance.now()); });
        canvas.addEventListener('click', function (e) {
            var r = canvas.getBoundingClientRect(), CX = r.width / 2, C = r.height / 2, R = Math.min(r.height / 2 - 10, r.width / 2 - 10), best = null, bd = 14;
            plots.forEach(function (p) { var dx = CX + p.x * R - (e.clientX - r.left), dy = C + p.y * R - (e.clientY - r.top), dd = Math.sqrt(dx * dx + dy * dy);
                if (dd < bd) { bd = dd; best = p.k; } });
            sel = best && sel !== best ? best : null;
            render();
        });

        function render() {
            var d = data;
            var nodes = (d.nodes || []).filter(function (n) { return n.distance_m != null && (!filter || n.kind === filter); });
            var far = nodes.map(function (n) { return n.distance_m; });
            var auto = far.length ? Math.max(1000, far.slice().sort(function (a, b) { return a - b; })[Math.max(0, Math.ceil(far.length * 0.95) - 1)] * 1.12) : 5000;
            var maxD = zoom || auto;
            // Positions as fractions of the radius (square root, so near nodes get room; never on the centre).
            plots = nodes.map(function (n) {
                var f = 0.08 + 0.92 * Math.sqrt(Math.min(n.distance_m, maxD) / maxD), a = (n.bearing - 90) * Math.PI / 180;
                return {n: n, k: key(n), ang: (n.bearing % 360 + 360) % 360, x: f * Math.cos(a), y: f * Math.sin(a),
                        name: String(n.name || n.short_name || n.node).slice(0, 22), fresh: n.age_s != null && n.age_s < 86400};
            });
            // Nodes standing (almost) on the same spot: spread them in a small
            // fan around the spot and stack their names, so nothing overlaps.
            var done = {};
            plots.forEach(function (p, i) {
                if (done[i]) return;
                var group = [i];
                for (var j = i + 1; j < plots.length; j++) if (!done[j] && Math.abs(plots[j].x - p.x) < 0.045 && Math.abs(plots[j].y - p.y) < 0.045) group.push(j);
                if (group.length < 2) { p.stack = 0; return; }
                var cx = 0, cy = 0;
                group.forEach(function (g) { cx += plots[g].x; cy += plots[g].y; done[g] = true; });
                cx /= group.length; cy /= group.length;
                group.forEach(function (g, k) { var a = -Math.PI / 2 + k * 2 * Math.PI / group.length, q = plots[g];
                    q.x = cx + 0.035 * Math.cos(a); q.y = cy + 0.035 * Math.sin(a); q.stack = k - (group.length - 1) / 2; q.group = group.length; });
            });
            card.querySelector('.mr-count').textContent = plots.length + (plots.length === 1 ? ' node' : ' nodes');
            var noPos = card.querySelector('.mr-nopos');
            noPos.hidden = !!d.here;
            card.querySelector('.mr-radar').classList.toggle('off', !d.here);
            if (!d.here) { running = false; ctx.clearRect(0, 0, canvas.width, canvas.height); }
            if (d.here && !running) frame(performance.now());

            // side: chips, selected node, list by distance
            var counts = {companion: 0, repeater: 0, other: 0};
            (d.nodes || []).forEach(function (n) { if (n.distance_m != null) counts[n.kind]++; });
            // One list for every kind (no filter buttons); only the range is a choice.
            card.querySelector('.mr-chips').innerHTML = '<label>Range</label><select class="mr-zoom" title="How far the outer ring reaches">' + [[0, 'auto range'], [2000, '2 km'], [5000, '5 km'], [20000, '20 km'], [50000, '50 km'], [150000, '150 km']].map(function (z) { return '<option value="' + z[0] + '"' + (zoom === z[0] ? ' selected' : '') + '>' + z[1] + '</option>'; }).join('') + '</select>';
            var s = (d.nodes || []).filter(function (n) { return key(n) === sel; })[0];
            card.querySelector('.mr-sel').innerHTML = s ? '<div class="mr-sel-h">' + dot(s.kind) + '' + esc(s.name || s.node) + ' <span>' + esc(s.role || '') + ' · ' + (s.network === 'meshcore' ? 'MeshCore' : 'Meshtastic') + '</span></div>' +
                '<div class="mr-kv">' + statusKV(s) + '<span>Distance</span><b>' + km(s.distance_m) + '</b><span>Bearing</span><b>' + (s.bearing != null ? Math.round(s.bearing) + '° ' + esc(s.cardinal) : '–') + '</b><span>Hops</span><b>' + (hops(s.min_hops) || '–') + '</b>' +
                '<span>Signal</span><b>' + (s.rssi != null ? Math.round(s.rssi) + ' dBm' : '–') + (s.snr != null ? ' · SNR ' + Number(s.snr).toFixed(1) : '') + (s.best_rssi != null ? ' · best ' + Math.round(s.best_rssi) : '') + '</b><span>Heard</span><b>' + (age(s.age_s) || '–') + '</b>' +
                '<span>Packets</span><b>' + (s.packets || 0) + '</b><span>First</span><b>' + (s.first_seen ? esc(new Date(s.first_seen).toLocaleString([], {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'})) : '–') + '</b>' +
                '<span>Node</span><b title="' + esc(s.public_key || s.node) + '">' + esc(s.network === 'meshcore' ? String(s.node).slice(0, 8) : s.node) + '</b>' +
                (s.lat != null ? '<span>Map</span><b><a target="_blank" rel="noopener noreferrer" href="https://www.openstreetmap.org/?mlat=' + encodeURIComponent(s.lat) + '&mlon=' + encodeURIComponent(s.lon) + '#map=13/' + encodeURIComponent(s.lat) + '/' + encodeURIComponent(s.lon) + '">' + Number(s.lat).toFixed(4) + ', ' + Number(s.lon).toFixed(4) + '</a></b>' : '') + '</div>'
                : '<div class="md-empty">Click a node on the radar or in the list.</div>';
            // Every node heard, in one list: those on the radar by distance, then the rest.
            var all = d.nodes || [];
            card.querySelector('.mr-list').innerHTML = all.length ? '<div class="mr-row h"><span></span><span>Node</span><span>Distance</span><span>Direction</span><span>Hops</span><span>Signal</span><span>Heard</span></div>' + all.map(function (n) {
                return '<button type="button" class="mr-row' + (sel === key(n) ? ' on' : '') + (n.distance_m == null ? ' unplaced' : '') + '" data-k="' + esc(key(n)) + '">' + dot(n.kind) +
                    '<span class="nm">' + lamp(n) + '<span class="md-net" style="--nc:var(' + (n.network === 'meshcore' ? '--k4' : '--k2') + ')">' + (n.network === 'meshcore' ? 'MC' : 'MT') + '</span>' + esc(n.name || n.short_name || n.node) + ' <i>' + esc(n.role || '') + '</i></span>' +
                    '<span class="dist">' + (n.distance_m != null ? km(n.distance_m) : '–') + '</span><span class="brg">' + (n.bearing != null ? esc(n.cardinal) + ' ' + Math.round(n.bearing) + '°' : '') + '</span>' +
                    '<span class="hp">' + hops(n.min_hops) + '</span><span class="sg">' + (n.rssi != null ? Math.round(n.rssi) + ' dBm' : '') + '</span><span class="ag">' + age(n.age_s) + '</span></button>';
            }).join('') : '<div class="md-empty">No nodes yet. They come from your own Meshtastic or MeshCore node, or a LoRa listener (Node connection below).</div>';
            var inp = card.querySelector('.mr-pos input');
            if (inp && document.activeElement !== inp) inp.value = d.position_text || '';
        }
        card.addEventListener('click', function (e) {
            var n = e.target.closest('[data-k]');
            if (n) { sel = sel === n.dataset.k ? null : n.dataset.k; render(); return; }
            var f = e.target.closest('[data-f]');
            if (f) { filter = f.dataset.f; render(); }
        });
        card.addEventListener('change', function (e) {
            if (!e.target.classList.contains('mr-zoom')) return;
            zoom = +e.target.value;
            try { localStorage.setItem('bluewatch_mesh_radar_zoom', String(zoom)); } catch (er) {}
            render();
        });
        card.querySelector('.mr-pos').addEventListener('submit', function (e) {
            e.preventDefault();
            var msg = card.querySelector('.mr-pos-msg');
            if (DEMO) { msg.textContent = 'Not saved in demo mode'; return; }
            fetch('/api/mesh/radar-position', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({position: card.querySelector('.mr-pos input').value})})
                .then(function (r) { return r.json(); }).then(function (r) { msg.textContent = r.ok ? 'Saved' : (r.error || 'Not saved'); if (r.ok) load(); })
                .catch(function () { msg.textContent = 'Not saved'; });
        });
        load();
        setInterval(function () { if (!document.hidden) load(); }, 8000);
    })();

    load(false);
    setInterval(function() { if (!document.hidden && !oldestLoadedMore()) load(false); }, 10000);
    function oldestLoadedMore() { return document.getElementById('list-meshtastic').children.length + document.getElementById('list-meshcore').children.length > 200; }
</script>
<script>
(function () {
    'use strict';
    var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    var REDUCED = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
    var $ = function (id) { return document.getElementById(id); };
    var data = null, sel = null, route = null, view = 'map', net = '', layers = {links: true, labels: true, favs: false, cover: false, trails: false};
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
        var rec = {farthest_direct: {key: K(0), distance_m: nodes[0].distance_m}, farthest: {key: K(6), distance_m: nodes[6].distance_m, hops: 2},
            longest_link: {a: K(2), b: K(6), distance_m: 19400, packets: 6}, longest_route: {id: 7, hops: 3, sender: 'Fiskebåt'}, most_links: {key: K(0), links: 4}};
        var records = {all: rec, meshcore: rec, meshtastic: {farthest_direct: {key: K(7), distance_m: nodes[7].distance_m}, farthest: {key: K(11), distance_m: nodes[11].distance_m, hops: 2}, longest_link: {a: K(9), b: K(11), distance_m: 7900, packets: 2}, most_links: {key: K(9), links: 3}}};
        var relays = [[0, 119, 4], [7, 117, 3], [1, 64, 3], [9, 31, 3], [2, 36, 2], [8, 22, 1]].map(function (r) { return {key: K(r[0]), network: nodes[r[0]].network, packets: r[1], partners: r[2]}; });
        var shape = []; for (var h = 0; h < 24; h++) shape.push(Math.round(55 + 30 * Math.sin((h - 9) / 24 * 2 * Math.PI)));
        return {here: {lat: C[0], lon: C[1], source: 'demo'}, nodes: nodes, links: links, routes: routes, hops: hops, unresolved_links: 2,
            solar: {'meshtastic|!c3d4e5f6': {days: 5, shape: shape}}, cold_hours: 24, own_name: 'BlueWatch Demo', alerts: {new: true, back: false},
            stats: {nodes: nodes.length, placed: 12, cold: 2, favorites: 2, links: links.length, moving: 2, mqtt_skipped: 37, with_telemetry: 6},
            trails: trails, records: records, relays: relays};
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
    window.addEventListener('resize', function () { size(); render(); kick(); });

    // ---------------- panels ----------------
    function select(key, center) {
        sel = key; var n = nodeBy[key];
        if (n && center && n.lat != null && view === 'map') { setCenter(n.lat, n.lon); }
        render(); renderSel(); kick();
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

    // ---------------- Mesh 2 pieces: lights, echoes, movers, ask ----------------
    var lightsBy = {}, echoes = [], movers = null, zoneKm = 5, extraAt = 0;
    var WORD = {green: 'on time', yellow: 'late', orange: 'very late', red: 'missing', grey: 'learning'};
    function dur(m) { return m == null ? '?' : m < 60 ? m + ' min' : m < 2880 ? (m / 60).toFixed(m < 600 ? 1 : 0) + ' h' : Math.round(m / 1440) + ' d'; }
    function sig(r, s) { return (r == null ? '–' : Math.round(r)) + ' / ' + (s == null ? '–' : (+s).toFixed(1)); }
    function km(m) { return m == null ? '?' : (m / 1000).toFixed(m < 10000 ? 1 : 0) + ' km'; }
    function demoExtra(d) {
        var L = {}, now = Date.now() / 1000;
        (d.nodes || []).forEach(function (n, i) { var a = n.age_s || 0;
            L[n.key] = {network: n.network, node: n.node, light: i === 12 ? 'grey' : a < 3600 ? 'green' : a < 21600 ? 'yellow' : a < 86400 ? 'orange' : 'red', late_min: Math.round(a / 60), usual_min: i === 12 ? null : [30, 60, 20, 120, 45][i % 5], visits: 14}; });
        var ec = [0, 1, 2].map(function (i) { var c = [];
            for (var k = 0; k < 2 + i; k++) c.push({t: now - i * 90 + k * 1.2, listener: k === 2 ? '/dev/ttyUSB1' : 'MeshCore node', rssi: -86 - k * 8, snr: 8 - k * 4, hops: k + 1, path: ['a1', 'b2', 'c3'].slice(0, k + 1)});
            return {t: now - i * 90, network: 'meshcore', type: ['CHANNEL MSG', 'ADVERT', 'DIRECT MSG'][i], src: '#d4', name: ['Hiker-07', 'Fløya Repeater', 'Kystvakt'][i], copies: c}; });
        var mv = {here: true, nodes: [
            {network: 'meshtastic', node: '!d4e5f607', name: 'Boat 12', points: 31, path_m: 14800, straight_m: 6200, from_here_start_m: 3100, from_here_end_m: 9300},
            {network: 'meshcore', node: 'd4e5f6071829304b', name: 'Hiker-07', points: 12, path_m: 5200, straight_m: 3900, from_here_start_m: 7800, from_here_end_m: 4100}]};
        return {lights: L, echoes: ec, movers: mv};
    }

    // ---------------- routing (ideas from wadamesh's diagnostic apps) ----------------
    var routing = null, rtWin = 3600, rcTimer = null;
    var NEWB = '';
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

    function loadExtra() {
        loadRouting();
        if (DEMO) { var x = demoExtra(data); lightsBy = x.lights; echoes = x.echoes; movers = x.movers; renderCold(); renderEchoes(); if (!sel) renderSel(); return; }
        fetch('/api/mesh2/lights').then(function (r) { return r.json(); }).then(function (x) {
            var o = {}; (x.nodes || []).forEach(function (n) { o[n.network + '|' + n.node] = n; }); lightsBy = o; renderCold(); if (sel) renderSel(); }).catch(function () {});
        fetch('/api/mesh2/echoes').then(function (r) { return r.json(); }).then(function (x) { echoes = x.echoes || []; renderEchoes(); }).catch(function () {});
        if (Date.now() - extraAt > 300000) { extraAt = Date.now();
            fetch('/api/mesh2/movers').then(function (r) { return r.json(); }).then(function (x) { movers = x; if (!sel) renderSel(); }).catch(function () {}); }
    }
    function renderEchoes() {
        $('m2-echoes').innerHTML = echoes.length ? echoes.map(function (g) {
            var t0 = g.copies[0] ? g.copies[0].t : g.t;
            return '<div class="m2-echo"><b>' + esc(g.type) + '</b> ' + esc(g.name || g.src || 'unknown sender') + ' <span class="hint">' + new Date(g.t * 1000).toTimeString().slice(0, 5) + ' · heard ' + g.copies.length + '×</span><div class="cps">' +
                g.copies.map(function (c, i) {
                    var via = (c.path || []).length ? ' via ' + c.path.map(esc).join(' → ') : (c.hops === 0 ? ' direct' : '');
                    var who = /( node)$/.test(c.listener || '') ? 'own node' : String(c.listener || '').split('/').pop();
                    return '<span class="cp"><b>' + (i ? '+' + (c.t - t0).toFixed(1) + ' s' : 'first') + '</b> ' + esc(who) + (c.hops != null ? ' · ' + c.hops + ' hop' + (c.hops === 1 ? '' : 's') : '') + via + ' · ' + sig(c.rssi, c.snr) + '</span>';
                }).join('') + '</div></div>';
        }).join('') : '<div class="hint">No packet heard twice yet. Copies come back through other repeaters, or from a second listener.</div>';
    }
    document.querySelectorAll('[data-rtab]').forEach(function (b) {
        b.addEventListener('click', function () {
            var t = b.dataset.rtab;
            document.querySelectorAll('[data-rtab]').forEach(function (x) { x.classList.toggle('on', x === b); });
            ['routes', 'echoes', 'msgpaths', 'homereps'].forEach(function (k) { $('m2-' + k).hidden = t !== k; });
            $('m2-rt-hint').textContent = {routes: 'MeshCore messages and the repeaters that carried them; click one to draw it',
                echoes: 'the same packet heard more than once: through other repeaters, or by another listener',
                msgpaths: 'every route each channel sender\'s messages took, most used first',
                homereps: 'the first repeater on each sender\'s path: the one nearest them'}[t];
        });
    });
    function moversHtml() {
        if (!movers || !(movers.nodes || []).length) return '';
        var z = zoneKm * 1000;
        return '<div class="m2-movers"><div class="mv-h"><span class="cap2">Moved in the last 24 h</span><span class="m2-sp"></span>' +
            [1, 5, 10, 25].map(function (k) { return '<button type="button" class="chip' + (k === zoneKm ? ' on' : '') + '" data-zone="' + k + '">' + k + ' km</button>'; }).join('') + '</div>' +
            '<div class="m2-list">' + movers.nodes.map(function (m) {
                var k = m.network + '|' + m.node, n = nodeBy[k] || {key: k, network: m.network, node: m.node, name: m.name}, tag = '';
                if (m.from_here_start_m != null) { var a = m.from_here_start_m <= z, b = m.from_here_end_m <= z;
                    tag = a && !b ? '<span class="m2-zt out">left zone</span>' : !a && b ? '<span class="m2-zt in">came into zone</span>' : '<span class="m2-zt stay">' + (b ? 'inside' : 'outside') + '</span>'; }
                return item(n, '<span class="v">' + km(m.path_m) + (m.from_here_end_m != null ? ' · ' + km(m.from_here_end_m) + ' from you' : '') + tag + '</span>');
            }).join('') + '</div>' + (movers.here ? '' : '<div class="hint">Set your position under the radar to watch a zone.</div>') + '</div>';
    }
    function askButtons(n) {
        var q = n.network === 'meshtastic' ? ['trace', 'position', 'telemetry'] : (n.role === 'repeater' || n.role === 'room server') ? ['status', 'telemetry', 'trace'] : ['telemetry'];
        return '<div class="m2-ask">' + q.map(function (w) { return '<button type="button" class="chip" data-ask="' + w + '">' + w + '</button>'; }).join('') + '</div><div class="m2-ans" id="m2-ans"></div>';
    }
    function hopsHtml(list) {
        return '<div class="m2-hops">' + list.map(function (h, i) { return (i ? '<span class="hint">→</span>' : '') + '<span class="m2-hop">' + esc(h.label) + (h.snr != null ? '<i>' + (+h.snr).toFixed(1) + ' dB</i>' : '') + '</span>'; }).join('') + '</div>';
    }
    function nameOf(id) { for (var k in nodeBy) { var n = nodeBy[k]; if (n.node === id || (n.public_key && id && n.public_key.indexOf(id) === 0)) return label(n); } return id; }
    function table(o) { var ks = Object.keys(o || {}); return ks.length ? '<table>' + ks.map(function (k) { return '<tr><td>' + esc(k) + '</td><td>' + esc(o[k]) + '</td></tr>'; }).join('') + '</table>' : '<div class="hint">The node answered with nothing to show.</div>'; }
    function showAnswer(a) {
        var h = a.note ? '<div class="hint">' + esc(a.note) + '</div>' : '';
        if (a.kind === 'trace' && a.towards) {
            h += '<div class="cap2">Towards</div>' + hopsHtml(a.towards.map(function (x, i) { return {label: i ? nameOf(x.node) : 'you', snr: x.snr}; }));
            if (a.back && a.back.length) h += '<div class="cap2">Back</div>' + hopsHtml(a.back.map(function (x, i, all) { return {label: i === all.length - 1 ? 'you' : nameOf(x.node), snr: x.snr}; }));
        } else if (a.kind === 'trace') {
            h += '<div class="cap2">There and back</div>' + hopsHtml([{label: 'you'}].concat((a.path || []).map(function (x, i, all) { return {label: x.hash ? '#' + x.hash : (i === all.length - 1 ? 'you' : '?'), snr: x.snr}; })));
        } else if (a.kind === 'telemetry' && a.lpp) { var o = {}; a.lpp.forEach(function (x, i) { o[(x.type || 'value') + (o[x.type] !== undefined ? ' ' + i : '')] = x.value; }); h += table(o); }
        else h += table(a.values);
        return h;
    }
    function demoAnswer(what, n) {
        return what === 'status' ? {kind: 'status', values: {bat: 4012, uptime: 864000, noise_floor: -114, last_rssi: -97, last_snr: 6.25, nb_recv: 18233, nb_sent: 9120, flood_dups: 812}}
            : what === 'trace' && n.network === 'meshcore' ? {kind: 'trace', path: [{hash: 'a1', snr: 8.5}, {hash: n.node.slice(0, 2), snr: 4.25}, {hash: 'a1', snr: 5}, {snr: 9.75}]}
            : what === 'trace' ? {kind: 'trace', towards: [{node: '!12345678'}, {node: '!a1b2c3d4', snr: 6.5}, {node: n.node, snr: 3.25}], back: [{node: n.node}, {node: '!a1b2c3d4', snr: 4}, {node: '!12345678', snr: 7.5}]}
            : what === 'position' ? {kind: 'position', values: {latitude: n.lat, longitude: n.lon, altitude: 112}}
            : {kind: 'telemetry', values: {battery: 87, voltage: 4.08, ch_util: 12.4, air_util: 2.1}};
    }
    $('m2-sel').addEventListener('click', function (e) {
        var z = e.target.closest('[data-zone]');
        if (z) { zoneKm = +z.dataset.zone; renderSel(); return; }
        var mv = e.target.closest('.m2-movers [data-key]');
        if (mv) { select(mv.dataset.key, true); return; }
        var b = e.target.closest('[data-ask]'), who = e.target.closest('[data-discover]');
        if (!b && !who) return;
        var n = nodeBy[sel], what = b ? b.dataset.ask : 'discover', out = $('m2-ans');
        if (!out) return;
        document.querySelectorAll('[data-ask], [data-discover]').forEach(function (x) { x.disabled = true; });
        out.innerHTML = '<div class="hint">' + (what === 'discover' ? 'Listening for answers… about 12 seconds.' : 'Asking… the answer comes over the air, up to a minute.') + '</div>';
        var p;
        if (DEMO) p = new Promise(function (res) { setTimeout(function () { res(what === 'discover' ? {ok: true, nodes: [{public_key: 'a1b2c3d4', name: 'Tromsdalstind RPT', role: 'repeater', snr_there: 9.5, snr_here: 8.25, rssi_here: -84},
            {public_key: 'b2c3d4e5', name: 'Fløya Repeater', role: 'repeater', snr_there: 3.25, snr_here: 4, rssi_here: -97}]} : {ok: true, answer: demoAnswer(what, n)}); }, 800); });
        else p = fetch(what === 'discover' ? '/api/mesh2/discover' : '/api/mesh2/ask', {method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(what === 'discover' ? {} : {network: n.network, node: n.node, what: what})}).then(function (r) { return r.json(); });
        p.then(function (d) {
            var o = $('m2-ans'); if (!o) return;
            if (!d || !d.ok) { o.innerHTML = '<div class="err">' + esc((d && d.error) || 'No answer') + '</div>'; return; }
            if (what === 'discover') { var ns = d.nodes || [];
                o.innerHTML = '<div class="cap2">' + ns.length + ' answered</div>' + (ns.length ? '<table><tr><td>Node</td><td>heard you</td><td>heard here</td></tr>' + ns.map(function (x) {
                    return '<tr><td>' + esc(x.name || String(x.public_key).slice(0, 8)) + '</td><td>' + (x.snr_there == null ? '–' : (+x.snr_there).toFixed(1) + ' dB') + '</td><td>' + sig(x.rssi_here, x.snr_here) + '</td></tr>'; }).join('') + '</table>'
                    : '<div class="hint">No neighbour answered. Repeaters need recent firmware to answer.</div>');
            } else o.innerHTML = showAnswer(d.answer || {});
        }).catch(function () { var o = $('m2-ans'); if (o) o.innerHTML = '<div class="err">Could not reach BlueWatch</div>'; })
          .then(function () { document.querySelectorAll('[data-ask], [data-discover]').forEach(function (x) { x.disabled = false; }); });
    });
    function renderSel() {
        var box = $('m2-sel'), n = nodeBy[sel];
        if (!n) { box.innerHTML = '<span class="hint">Click a node on the map, in the graph or in a list for its details. Click a message under Routes to see its way through the repeaters.</span>' +
            '<div class="m2-ask"><button type="button" class="chip" data-discover="1" title="MeshCore discover: one request from your node; the neighbours answer with how well they heard you">Who hears me</button></div><div class="m2-ans" id="m2-ans"></div>' + moversHtml(); return; }
        var Lt = lightsBy[n.key];
        var tg = NETS[n.network] || ['?', '--k1'], links = (data.links || []).filter(function (l) { return l.a === n.key || l.b === n.key; });
        var nb = links.map(function (l) { var o = l.a === n.key ? l.b : l.a; return o === 'me' ? (data.own_name || 'You') : (nodeBy[o] ? label(nodeBy[o]) : o.split('|')[1]); });
        var bat = n.battery == null ? null : n.battery > 100 ? 'outside power' : Math.round(n.battery) + ' %';
        var solar = data.solar && data.solar[n.key];
        box.innerHTML = '<h3><span class="tag" style="--nc:var(' + tg[1] + ')">' + tg[0] + '</span>' + esc(label(n)) +
            '<button type="button" class="star' + (n.favorite ? ' on' : '') + '" data-fav="' + esc(n.key) + '" aria-label="Favourite" aria-pressed="' + !!n.favorite + '">' + (n.favorite ? '&#9733;' : '&#9734;') + '</button></h3>' +
            '<div class="sub">' + esc(n.role || 'node') + (n.hw ? ' · ' + esc(n.hw) : '') + (n.cold ? '<span class="badge">cold</span>' : '') + (solar ? '<span class="badge">solar</span>' : '') + (n.moving ? '<span class="badge">moving</span>' : '') + '</div>' +
            kv([['Status', Lt ? '<i class="lamp ' + Lt.light + '"></i>' + WORD[Lt.light] + (Lt.usual_min != null ? ' · usually every ' + dur(Lt.usual_min) : '') : null], ['Heard', ago(n.age_s) + (n.age_s != null && n.age_s >= 60 ? ' ago' : '')], ['Distance', n.distance_m != null ? dist(n.distance_m) + (n.bearing != null ? ' · ' + Math.round(n.bearing) + '°' : '') : null],
                ['Hops', n.min_hops != null ? (n.min_hops === 0 ? 'direct' : n.min_hops) : null], ['Signal', n.rssi != null ? Math.round(n.rssi) + ' dBm' + (n.snr != null ? ' · SNR ' + n.snr : '') : null],
                ['Battery', bat], ['Voltage', n.voltage != null ? n.voltage.toFixed(2) + ' V' : null], ['Channel', n.ch_util != null ? n.ch_util.toFixed(1) + ' % busy' : null],
                ['Own airtime', n.air_util != null ? n.air_util.toFixed(1) + ' %' : null], ['Temperature', n.temp != null ? n.temp.toFixed(1) + ' °C' : null],
                ['Humidity', n.humidity != null ? Math.round(n.humidity) + ' %' : null], ['Packets', n.packets], ['Links', nb.length ? esc(nb.slice(0, 8).join(', ')) + (nb.length > 8 ? ' +' + (nb.length - 8) : '') : null],
                ['Node id', esc(n.node)], ['Map', n.lat != null ? '<a href="https://www.openstreetmap.org/?mlat=' + n.lat + '&mlon=' + n.lon + '#map=14/' + n.lat + '/' + n.lon + '" target="_blank" rel="noopener" style="color:inherit">OpenStreetMap</a>' : 'gives no position']]) +
            routingHtml(n) + askButtons(n) + '<div id="m2-hist"></div>';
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
        renderSel(); render(); kick();
    }

    function item(n, right) {
        var tg = NETS[n.network] || ['?', '--k1'];
        return '<div class="it' + (n.key === sel ? ' on' : '') + '" data-key="' + esc(n.key) + '" tabindex="0"><span class="tag" style="--nc:var(' + tg[1] + ')">' + tg[0] + '</span><span class="nm">' + esc(label(n)) + '</span>' + right + '</div>';
    }
    function renderCold() {
        var late = Object.keys(lightsBy).map(function (k) { return lightsBy[k]; }).filter(function (L) { return /red|orange|yellow/.test(L.light); });
        if (late.length) {
            var ord = {red: 0, orange: 1, yellow: 2};
            late.sort(function (a, b) { return ord[a.light] - ord[b.light] || b.late_min - a.late_min; });
            $('m2-cold-h').textContent = 'quiet longer than their own usual gap';
            var rows = late.map(function (L) { var n = nodeBy[L.network + '|' + L.node]; return n && shown(n) ? item(n, '<span class="v" title="usually every ' + dur(L.usual_min) + '"><i class="lamp ' + L.light + '"></i>' + dur(L.late_min) + ' / ' + dur(L.usual_min) + '</span>') : ''; }).join('');
            if (rows) { $('m2-cold').innerHTML = rows; return; }
        }
        var list = (data.nodes || []).filter(function (n) { return n.cold && shown(n); }).sort(function (a, b) { return a.age_s - b.age_s; });
        $('m2-cold-h').textContent = 'not heard for ' + (data.cold_hours || 24) + ' h';
        $('m2-cold').innerHTML = list.length ? list.map(function (n) { return item(n, '<span class="v">' + ago(n.age_s) + ' ago</span>'); }).join('') : '<div class="hint">None. Every node was heard within the last ' + (data.cold_hours || 24) + ' hours.</div>';
    }
    function renderRoutes() {
        setTimeout(fuseRoutes, 0);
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
            e.innerHTML = '<div>No node has given out a position yet, and there is no position for you.<br>Set your position under the radar above, or try the network graph.</div>';
            e.hidden = false;
        } else e.hidden = true;
    }
    function renderAll() {
        nodeBy = {}; (data.nodes || []).forEach(function (n) { nodeBy[n.key] = n; });
        if (route) route = (data.routes || []).filter(function (r) { return r.id === route.id; })[0] || null;
        renderEmpty(); renderLegend(); renderCold(); renderRoutes(); renderStats(); renderSel();
        renderRecords(); renderRelays();
        if (view === 'graph') buildGraph();
        if (!fitted && W) { fit(+$('m2-range').value); fitted = true; }
        render(); kick();
    }

    // lists and table: clicks
    document.querySelectorAll('#m2-cold, #m2-relays, #m2-rec').forEach(function (el) {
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
            data = d; size(); renderAll(); loadExtra();
        }).catch(function () {});
    }
    load();
    setInterval(function () { if (!document.hidden) load(); }, 20000);
})();
</script>
<script>
(function () {
    'use strict';
    var DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]; }); };
    function demo() { return {metrics: [
        {key: 'traffic', label: 'Traffic', value: '4.2', unit: 'packets/min', grade: 'ok', compare: 'usual 3.8/min', why: 'Packets heard per minute in the last hour. A sudden jump is a chatty node, a broken repeater looping, or an advert storm; nothing at all means the listener hears nothing.'},
        {key: 'airtime', label: 'Channel busy', value: '7.9', unit: '% of the hour', grade: 'ok', compare: 'MT 2.1 % · MC 7.9 %', why: 'Time on air of everything heard here, from packet size and the radio preset. Above 25 % Meshtastic nodes start holding back their own packets and messages get lost.'},
        {key: 'repeats', label: 'Repeats', value: '64', unit: '% copies', grade: 'watch', compare: '161 of 252 packets', why: 'How many packets were a copy of one already heard, passed on by another repeater. Some is the mesh working; most of all traffic being copies means too many repeaters flooding the same packets.'},
        {key: 'noise', label: 'Noise floor', value: '-112', unit: 'dBm', grade: 'ok', compare: 'usual -114 dBm', why: 'The background noise on the mesh frequency, from RSSI and SNR of each packet. Higher than usual means something nearby is loud on the band and weak nodes drown.'},
        {key: 'nodes', label: 'Active nodes', value: '14', unit: 'of 23', grade: 'ok', compare: 'heard in the last hour, of 24 h', why: 'Nodes heard in the last hour, against all heard in the last 24 hours. Many fewer than usual points at a dead repeater or a deaf listener.'}]}; }
    function load() {
        var p = DEMO ? Promise.resolve(demo()) : fetch('/api/mesh2/health').then(function (r) { return r.json(); });
        p.then(function (d) {
            var m = d.metrics || [];
            document.getElementById('mh-grid').innerHTML = m.map(function (x) {
                return '<div class="mh-t ' + esc(x.grade) + '" title="' + esc(x.why) + '"><div class="top"><span class="cap2">' + esc(x.label) + '</span><span class="g">' + esc(x.grade) + '</span></div>' +
                    '<div class="v">' + esc(x.value) + '<small>' + esc(x.unit) + '</small></div><div class="c">' + esc(x.compare) + '</div></div>';
            }).join('');
            document.getElementById('mh-why').innerHTML = m.map(function (x) { return '<dt>' + esc(x.label) + '</dt><dd>' + esc(x.why) + '</dd>'; }).join('');
        }).catch(function () {});
    }
    load();
    setInterval(function () { if (!document.hidden) load(); }, 30000);
})();
</script>
</body>
</html>
"""
