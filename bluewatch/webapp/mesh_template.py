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

    /* Day ring (meshactivity.py): same build as the RF log's Around the clock. */
    .md-card { margin-bottom: 0.75rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.8rem 1rem; }
    .md-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.4rem 0.75rem; margin-bottom: 0.6rem; }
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
    .mr-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 0.9rem; align-items: stretch; margin-bottom: 0.6rem; }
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
    .mr-count { position: absolute; bottom: 1rem; left: 1.3rem; font-size: 0.95rem; color: var(--text-primary); pointer-events: none; }
    .mr-side { display: grid; grid-template-columns: minmax(0, 1fr); grid-template-rows: auto 7.4rem minmax(0, 1fr); gap: 0.5rem; min-width: 0; min-height: 0; }
    .mr-chips { display: flex; flex-wrap: wrap; gap: 0.35rem; align-items: center; }
    .mr-chips .btn.on { border-color: var(--ui-accent, var(--accent-blue)); color: var(--text-primary); }
    .mr-zoom { margin-left: auto; background: var(--bg-tertiary); border: 1px solid var(--border-color); color: var(--text-primary); font: inherit; font-size: 0.7rem; padding: 0.25rem 0.4rem; }
    .mr-dot { display: inline-block; width: 10px; height: 10px; margin-right: 0.4rem; vertical-align: -1px; }
    .mr-sel { position: relative; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.65rem; overflow: hidden; }
    .mr-sel-h { font-size: 0.78rem; font-weight: 700; margin-bottom: 0.35rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mr-sel-h span { font-weight: 400; font-size: 0.62rem; color: var(--text-muted); margin-left: 0.3rem; }
    .mr-kv { display: grid; grid-template-columns: auto 1fr auto 1fr; gap: 0.15rem 0.7rem; font-size: 0.68rem; }
    .mr-kv span { color: var(--text-muted); }
    .mr-kv b { font-weight: 400; font-family: var(--font-mono); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mr-kv a { color: var(--ui-accent, var(--accent-blue)); text-decoration: none; }
    .mr-list { overflow-y: auto; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.3rem; }
    .mr-row { display: grid; grid-template-columns: auto minmax(0, 1fr) 4.2rem 4.4rem 3.6rem 5rem; gap: 0.5rem; align-items: baseline; width: 100%; background: none; border: 0; color: var(--text-primary); font: inherit; font-size: 0.68rem; text-align: left; padding: 0.22rem 0.35rem; cursor: pointer; }
    .mr-row:hover, .mr-row.on { background: var(--bg-hover); }
    .mr-row .nm { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .mr-row .dist, .mr-row .brg { font-family: var(--font-mono); text-align: right; }
    .mr-row .hp, .mr-row .ag { color: var(--text-muted); font-size: 0.6rem; text-align: right; white-space: nowrap; }
    .mr-pos { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; font-size: 0.65rem; color: var(--text-muted); }
    .mr-pos input { flex: 1; min-width: 12rem; background: var(--bg-primary); border: 1px solid var(--border-color); color: var(--text-primary); font: inherit; padding: 0.3rem 0.45rem; }
    .mr-pos-msg { font-size: 0.62rem; }
    @media (max-width: 900px) { .mr-grid { grid-template-columns: 1fr; } .mr-radar { aspect-ratio: 1.25 / 1; } .mr-side { grid-template-rows: auto 8rem 15rem; } .mr-time { font-size: 1.8rem; } .mr-date { font-size: 0.7rem; } }
    @media (max-width: 560px) { .mr-row { grid-template-columns: auto minmax(0, 1fr) 4rem 4.2rem; } .mr-row .hp, .mr-row .ag { display: none; } .mr-kv { grid-template-columns: auto 1fr; } }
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
    .md-ch svg { display: block; width: 100%; height: 100px; background: var(--ui-card-2, var(--bg-tertiary)); }
    .md-leg { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 0.2rem 0.8rem; font-size: 0.52rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin-bottom: 0.25rem; }
    .md-leg i { display: inline-block; width: 7px; height: 7px; margin-right: 0.3rem; }
    .md-ticks { display: flex; justify-content: space-between; font-size: 0.52rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin-top: 0.2rem; }
    .md-wait { height: 100px; display: grid; place-items: center; background: var(--ui-card-2, var(--bg-tertiary)); }
    @media (max-width: 900px) { .md-sig-cols { grid-template-columns: 1fr; } }
    @media (max-width: 560px) { .md-chips { grid-template-columns: 1fr 1fr; } .md-side { grid-template-columns: 1fr; grid-template-rows: 12rem 11rem 11rem; } .md-side.focus { grid-template-rows: 24rem; } .md-tiles { grid-template-columns: 1fr 1fr; } .rd-ev { grid-template-columns: 3rem minmax(0, 1fr) auto; } .rd-ev .dt { display: none; } }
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

    <div class="md-card" id="mr-card">
        <div class="md-head">
            <span class="cap2">Node radar</span>
            <span class="hint mr-sum"></span>
        </div>
        <div class="mr-grid">
            <div class="mr-radar"><canvas role="img" aria-label="Radar of the nodes around you, by distance and direction; north is up"></canvas>
                <div class="mr-clock"><div class="mr-time"></div><div class="mr-date"></div></div><div class="mr-count"></div>
                <div class="mr-nopos" hidden><b>The radar needs to know where you are</b><span>Write your position in the field under the radar (latitude, longitude), or give your own MeshCore or Meshtastic node a position. Then the nodes around you show up here, by distance and direction.</span></div></div>
            <div class="mr-side">
                <div class="mr-chips"></div>
                <div class="mr-sel"></div>
                <div class="mr-list"></div>
            </div>
        </div>
        <form class="mr-pos"><label>Your position</label><input placeholder="latitude, longitude (empty = your node's)" autocomplete="off"><button class="btn" type="submit">Save</button><span class="mr-pos-msg"></span></form>
        <div class="md-legend">
            <span><svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="4" fill="var(--k5)"/></svg>companion</span>
            <span><svg viewBox="0 0 12 12"><rect x="3" y="3" width="6" height="6" transform="rotate(45 6 6)" fill="none" stroke="var(--k3)" stroke-width="1.4"/></svg>repeater</span>
            <span><svg viewBox="0 0 12 12"><rect x="2.5" y="2.5" width="7" height="7" fill="none" stroke="var(--k6)" stroke-width="1.4"/></svg>room server, sensor, other</span>
            <span>line: heard directly</span><span>faded: not heard for a day</span><span>north is up; click a node</span>
        </div>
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

    <div class="md-card md-sig" id="md-sig">
        <div class="md-head">
            <span class="cap2">Reception</span>
            <span class="hint">Your nodes and listeners, and the signal of every packet they hear. Bars: packets. A low, flat line with few packets points at the antenna or the radio setting.</span>
        </div>
        <div class="md-sig-cols">
            <div class="md-sig-col" data-net="meshtastic">
                <div class="md-sig-h"><span class="md-net" style="--nc:var(--k2)">MT</span>Meshtastic</div>
                <div class="md-sig-st"><b id="count-meshtastic">&ndash;</b> <span id="sub-meshtastic">messages last 24 h</span><div id="status-meshtastic"></div><div class="md-pk"></div></div>
                <div class="md-sig-body"></div>
            </div>
            <div class="md-sig-col" data-net="meshcore">
                <div class="md-sig-h"><span class="md-net" style="--nc:var(--k4)">MC</span>MeshCore</div>
                <div class="md-sig-st"><b id="count-meshcore">&ndash;</b> <span id="sub-meshcore">messages last 24 h</span><div id="status-meshcore"></div><div class="md-pk"></div></div>
                <div class="md-sig-body"></div>
            </div>
        </div>
    <div class="card" id="sniffer-card" style="display:none; margin-top: 0.75rem;"><div class="cap">LoRa listeners</div><div id="sniffer-status"></div></div>


    </div>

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
        <p>Sending: only when you press Send or Send advert. One short reply on a public channel, at most one every 5 seconds and 10 % airtime per hour. Your node still sends its own node info or adverts, as its firmware is set. Name, region and preset: Config &gt; Mesh.</p>
        <p>Logged: Meshtastic channels with no key or the default key, MeshCore Public and #hashtag channels. Needs pip install meshtastic and/or meshcore.</p>
        <p>Nodes: from your own nodes and LoRa listeners. A MeshCore node counts only with a correctly signed advert, and packets that came over the internet (MQTT) are left out. Hops 0 = heard directly; for a relayed node the signal is that of the last repeater. Positions are what nodes say about themselves.</p>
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
            if (!rows.length) { box.appendChild(el('div', 'empty', 'No nodes yet. They come from your own Meshtastic or MeshCore node, or a LoRa listener board (Node connection below).')); return; }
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
        function renderSignal() {
            var box = document.getElementById('md-sig');
            if (!box || !data || !data.signal) return;
            var tile = function (v, l, k, dec) { return '<div class="md-tile" style="--kc:var(' + k + ')"><b>' + (v == null ? '–' : dec ? Number(v).toFixed(1) : Math.round(v)) + '</b><span>' + l + '</span></div>'; };
            ['meshtastic', 'meshcore'].forEach(function (net) {
                var s = data.signal[net] || {}, week = s.week || [], weekPts = [];
                for (var i = 0; i < week.length; i += 2) { var a = week[i], b = week[i + 1] || {}, rs = [a.rssi, b.rssi].filter(function (v) { return v != null; });
                    weekPts.push({rssi: rs.length ? rs.reduce(function (p, q) { return p + q; }, 0) / rs.length : null, packets: (a.packets || 0) + (b.packets || 0)}); }
                var col = box.querySelector('.md-sig-col[data-net="' + net + '"]');
                col.querySelector('.md-pk').textContent = (s.packets_24h || 0) + ' packets heard last 24 h';
                col.querySelector('.md-sig-body').innerHTML =
                    '<div class="md-tiles">' + tile(s.now, 'now', '--k1') + tile(s.floor, 'weakest', '--k5') + tile(s.peak, 'strongest', '--k3') + tile(s.snr, 'SNR avg', '--k4', true) + '</div>' +
                    '<div class="md-ch"><div class="md-ch-t">Reception · 24 h</div>' + sigChart(s.day || [], {left: '24 h ago', median: s.median, span: 'in the last 24 h'}) + '</div>' +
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
            return {here: {lat: 0, lon: 0, source: 'MeshCore node'}, own_name: 'BlueWatch Demo', nodes: nodes, unplaced: 9, position_text: ''};
        }

        function load() {
            var p = DEMO ? Promise.resolve(demo()) : fetch('/api/mesh/radar').then(function (r) { return r.json(); });
            p.then(function (d) {
                // a node heard again since the last look sends a ping
                (d.nodes || []).forEach(function (n) { var k = key(n), t = DEMO ? (n.age_s < 600 && Math.random() < 0.5 ? Date.now() : 0) : Date.parse(n.last_seen || 0) || 0;
                    if (lastSeen[k] != null && t > lastSeen[k]) pings.push({k: k, t0: performance.now() + Math.random() * 1500});
                    lastSeen[k] = Math.max(lastSeen[k] || 0, t); });
                data = d; render();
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
                var x = CX + p.x * R, y = C + p.y * R, la = levelA(p.n.age_s) * (sel && sel !== p.k ? 0.3 : 1);
                ctx.beginPath(); ctx.moveTo(CX, C); ctx.lineTo(x, y); ctx.strokeStyle = rgba(acc, 0.32 * la); ctx.lineWidth = 1; ctx.stroke();
                if (p.n.age_s != null && p.n.age_s < 600 && !still) {
                    var len = Math.hypot(x - CX, y - C), off = (now / 1000 * 26) % 14;
                    ctx.setLineDash([3, 11]); ctx.lineDashOffset = off; ctx.beginPath(); ctx.moveTo(CX, C); ctx.lineTo(x, y);
                    ctx.strokeStyle = rgba(acc, 0.9); ctx.lineWidth = 1.6; ctx.stroke(); ctx.setLineDash([]); ctx.lineDashOffset = 0;
                }
            });
            // pings: a packet came in from this node; never brighter than the rings
            pings = pings.filter(function (g) { return now - g.t0 < 1600; });
            pings.forEach(function (g) { if (now < g.t0) return; var p = plots.filter(function (q) { return q.k === g.k; })[0]; if (!p) return;
                var u = (now - g.t0) / 1600;
                ctx.beginPath(); ctx.arc(CX + p.x * R, C + p.y * R, 4 + 20 * u, 0, Math.PI * 2);
                ctx.strokeStyle = rgba(acc, RING_A * (1 - u)); ctx.lineWidth = 1.3; ctx.stroke(); });
            // the nodes: dot = companion, hollow diamond = repeater, hollow square = room or sensor
            plots.forEach(function (p) {
                var x = CX + p.x * R, y = C + p.y * R, col = rgb(css(KIND[p.n.kind][1]));
                var fl = flares[p.k] != null ? Math.max(0, 1 - (now - flares[p.k]) / 1400) : 0;
                var a = Math.min(1, levelA(p.n.age_s) + 0.6 * fl) * (sel && sel !== p.k ? 0.35 : 1);
                if (fl > 0) { ctx.beginPath(); ctx.arc(x, y, 5 + 5 * fl, 0, Math.PI * 2); ctx.fillStyle = rgba(col, 0.28 * fl); ctx.fill(); }
                ctx.strokeStyle = rgba(col, a); ctx.fillStyle = rgba(col, a); ctx.lineWidth = 1.4;
                var s2 = 1 + 0.35 * fl;
                if (p.n.kind === 'repeater') { ctx.beginPath(); ctx.moveTo(x, y - 5 * s2); ctx.lineTo(x + 5 * s2, y); ctx.lineTo(x, y + 5 * s2); ctx.lineTo(x - 5 * s2, y); ctx.closePath(); ctx.stroke(); }
                else if (p.n.kind === 'other') { ctx.strokeRect(x - 3.5 * s2, y - 3.5 * s2, 7 * s2, 7 * s2); }
                else { ctx.beginPath(); ctx.arc(x, y, 3 * s2, 0, Math.PI * 2); ctx.fill(); }
                if (sel === p.k) { ctx.beginPath(); ctx.arc(x, y, 11, 0, Math.PI * 2); ctx.strokeStyle = rgba(acc, 0.9); ctx.lineWidth = 1.2; ctx.stroke(); }
                // names: repeaters and the selected node always, others while they flare
                var show = sel === p.k ? 1 : Math.max(p.n.kind === 'repeater' ? 0.45 * levelA(p.n.age_s) : 0, fl);
                if (show > 0.02) {
                    ctx.font = (sel === p.k || fl > 0.3 ? '600 13px ' : '11px ') + mono; ctx.textBaseline = 'middle'; ctx.textAlign = p.x >= 0 ? 'left' : 'right';
                    ctx.fillStyle = rgba(txt, show); ctx.fillText(p.name, x + (p.x >= 0 ? 11 : -11), y + (p.stack || 0) * 15);
                }
            });
            // you: a core that pulses, with a ring
            var pulse = still ? 0.5 : 0.5 + 0.5 * Math.sin(now / 900);
            ctx.beginPath(); ctx.arc(CX, C, 8 + 3 * pulse, 0, Math.PI * 2); ctx.fillStyle = rgba(acc, 0.12 + 0.1 * pulse); ctx.fill();
            ctx.beginPath(); ctx.arc(CX, C, 7, 0, Math.PI * 2); ctx.strokeStyle = rgba(acc, 0.9); ctx.lineWidth = 1.5; ctx.stroke();
            ctx.beginPath(); ctx.arc(CX, C, 2.8, 0, Math.PI * 2); ctx.fillStyle = rgba(acc, 1); ctx.fill();
            var clk = new Date(), pad = function (n) { return String(n).padStart(2, '0'); };
            card.querySelector('.mr-time').textContent = pad(clk.getHours()) + ':' + pad(clk.getMinutes());
            card.querySelector('.mr-date').textContent = clk.toLocaleDateString('en-GB', {weekday: 'short', day: 'numeric', month: 'short'}).toUpperCase();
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
            card.querySelector('.mr-chips').innerHTML = '<button type="button" class="btn' + (!filter ? ' on' : '') + '" data-f="">All ' + (counts.companion + counts.repeater + counts.other) + '</button>' +
                Object.keys(KIND).map(function (k) { return '<button type="button" class="btn' + (filter === k ? ' on' : '') + '" data-f="' + k + '">' + dot(k) + '' + KIND[k][0] + ' ' + counts[k] + '</button>'; }).join('') +
                '<select class="mr-zoom" title="Range">' + [[0, 'auto range'], [2000, '2 km'], [5000, '5 km'], [20000, '20 km'], [50000, '50 km'], [150000, '150 km']].map(function (z) { return '<option value="' + z[0] + '"' + (zoom === z[0] ? ' selected' : '') + '>' + z[1] + '</option>'; }).join('') + '</select>';
            var s = (d.nodes || []).filter(function (n) { return key(n) === sel; })[0];
            card.querySelector('.mr-sel').innerHTML = s ? '<div class="mr-sel-h">' + dot(s.kind) + '' + esc(s.name || s.node) + ' <span>' + esc(s.role || '') + ' · ' + (s.network === 'meshcore' ? 'MeshCore' : 'Meshtastic') + '</span></div>' +
                '<div class="mr-kv"><span>Distance</span><b>' + km(s.distance_m) + '</b><span>Bearing</span><b>' + Math.round(s.bearing) + '° ' + esc(s.cardinal) + '</b><span>Hops</span><b>' + (hops(s.min_hops) || '–') + '</b>' +
                '<span>Signal</span><b>' + (s.rssi != null ? Math.round(s.rssi) + ' dBm' : '–') + (s.snr != null ? ' · SNR ' + Number(s.snr).toFixed(1) : '') + '</b><span>Heard</span><b>' + (age(s.age_s) || '–') + '</b>' +
                (s.lat != null ? '<span>Map</span><b><a target="_blank" rel="noopener noreferrer" href="https://www.openstreetmap.org/?mlat=' + encodeURIComponent(s.lat) + '&mlon=' + encodeURIComponent(s.lon) + '#map=13/' + encodeURIComponent(s.lat) + '/' + encodeURIComponent(s.lon) + '">' + Number(s.lat).toFixed(4) + ', ' + Number(s.lon).toFixed(4) + '</a></b>' : '') + '</div>'
                : '<div class="md-empty">Click a node on the radar or in the list.</div>';
            card.querySelector('.mr-list').innerHTML = nodes.length ? nodes.map(function (n) {
                return '<button type="button" class="mr-row' + (sel === key(n) ? ' on' : '') + '" data-k="' + esc(key(n)) + '">' + dot(n.kind) + '<span class="nm">' + esc(n.name || n.short_name || n.node) + '</span>' +
                    '<span class="dist">' + km(n.distance_m) + '</span><span class="brg">' + esc(n.cardinal) + ' ' + Math.round(n.bearing) + '°</span><span class="hp">' + hops(n.min_hops) + '</span><span class="ag">' + age(n.age_s) + '</span></button>';
            }).join('') : '<div class="md-empty">' + (d.here ? 'No node with a position yet.' : 'Set your position below, or give your own node one.') + '</div>';
            card.querySelector('.mr-sum').textContent = (d.here ? 'Centre: ' + (d.own_name ? d.own_name + ', ' : '') + 'position from ' + d.here.source : 'No position for the centre yet') + ' · ' + nodes.length + ' on the radar' + (d.unplaced ? ' · ' + d.unplaced + ' without a position' : '');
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
    loadNodes();
    setInterval(function() { if (!document.hidden && !oldestLoadedMore()) load(false); }, 10000);
    setInterval(function() { if (!document.hidden) loadNodes(); }, 15000);
    function oldestLoadedMore() { return document.getElementById('list-meshtastic').children.length + document.getElementById('list-meshcore').children.length > 200; }
</script>
</body>
</html>
"""
