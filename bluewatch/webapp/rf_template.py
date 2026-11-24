"""The /rf page: a temporary, raw firehose view of everything rtl_433
decodes on 433/868 MHz -- every event, un-deduplicated, independent of
the devices table. Purely diagnostic: it exists so the operator can see
what actually gets picked up before deciding what deserves proper
handling. Receive-only, same as everything sub-GHz in this project."""

RF_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
    <script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BlueWatch - RF log</title>
<style>
    :root {
        --bg-primary: #0d1117; --bg-panel: #161b22; --bg-tertiary: #1c232c; --bg-hover: #242c37;
        --text-primary: #e6edf3; --text-secondary: #a6afb9; --text-muted: #7d8590;
        --border-color: #30363d; --accent-blue: #2563eb; --accent-green: #3fb950; --accent-amber: #f59e0b; --accent-red: #f85149;
        --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
    }
    [data-theme="light"] {
        --bg-primary: #f5f5f5; --bg-panel: #ffffff; --bg-tertiary: #ececec; --bg-hover: #dedede;
        --text-primary: #1a1a1a; --text-secondary: #555555; --text-muted: #888888; --border-color: #d0d0d0;
    }
    /* Cyberpunk -- same palette/treatment as the rest of the app, see
       Config > Display and templates.py's own cyberpunk block. */
    [data-theme="cyberpunk"] {
        --bg-primary: #060410; --bg-panel: #0a0d12; --bg-tertiary: #0d1117; --bg-hover: #131a24;
        --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e;
        --border-color: #16222e; --accent-blue: #4f8cff; --accent-cyan: #22d3ee; --accent-orange: #a78bfa; --accent-green: #ff1a8c; --accent-amber: #ffcb47;
    }
    [data-theme="cyberpunk"] body {
        background-image: radial-gradient(circle at 15% 0%, rgba(34, 211, 238, 0.05), transparent 45%),
                           radial-gradient(circle at 85% 100%, rgba(255, 26, 140, 0.04), transparent 45%),
                           repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.012) 0px, rgba(255, 255, 255, 0.012) 1px, transparent 1px, transparent 3px);
    }
    [data-theme="cyberpunk"] .head h1, [data-theme="cyberpunk"] .brand-text {
        text-shadow: 0 0 10px rgba(34, 211, 238, 0.35);
    }
    [data-theme="cyberpunk"] table {
        position: relative;
        border-radius: 4px;
    }
    [data-theme="cyberpunk"] table::before, [data-theme="cyberpunk"] table::after {
        content: ''; position: absolute; width: 0.6rem; height: 0.6rem; pointer-events: none;
    }
    [data-theme="cyberpunk"] table::before { top: -1px; left: -1px; border-top: 2px solid var(--accent-blue); border-left: 2px solid var(--accent-blue); }
    [data-theme="cyberpunk"] table::after { bottom: -1px; right: -1px; border-bottom: 2px solid var(--accent-blue); border-right: 2px solid var(--accent-blue); }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); font-size: 13px; line-height: 1.5; min-height: 100vh; }
    .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.6rem 1rem; background: var(--bg-panel); border-bottom: 1px solid var(--border-color); }
    .topbar-left { display: flex; align-items: center; gap: 1.5rem; }
    .brand { display: flex; align-items: center; gap: 0.5rem; text-decoration: none; color: inherit; }
    .brand-icon { color: var(--accent-blue); width: 1.1rem; height: 1.1rem; }
    .brand-text { font-weight: 700; font-size: 0.9rem; letter-spacing: 0.05em; color: var(--accent-blue); }
    .brand-text span { color: #ffffff; }
    [data-theme="light"] .brand-text span { color: var(--text-primary); }
    [data-theme="cyberpunk"] .brand-text span { color: var(--text-primary); }
    .nav { display: flex; gap: 0.25rem; }
    .nav-link { color: var(--text-secondary); text-decoration: none; padding: 0.35rem 0.7rem; border-radius: 6px; font-size: 0.75rem; }
    .nav-link:hover { color: var(--text-primary); background: var(--bg-tertiary); }
    .nav-link.active { color: var(--text-primary); background: var(--bg-tertiary); }
    [data-theme="cyberpunk"] .nav-link { border-bottom: 2px solid transparent; }
    [data-theme="cyberpunk"] .nav-link.active { border-bottom-color: var(--accent-red); border-radius: 6px 6px 0 0; }
    .theme-toggle { background: transparent; border: 1px solid var(--border-color); color: var(--text-secondary); border-radius: 6px; padding: 0.25rem 0.5rem; cursor: pointer; font-family: var(--font-mono); }

    .page { padding: 1rem; max-width: 1400px; margin: 0 auto; }
    .head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.75rem 1.5rem; margin-bottom: 0.75rem; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }
    .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1rem; }
    .controls label { display: flex; align-items: center; gap: 0.4rem; font-size: 0.75rem; color: var(--text-secondary); cursor: pointer; }
    .controls select, .btn { background: var(--bg-tertiary); border: 1px solid var(--border-color); color: var(--text-primary); border-radius: 6px; padding: 0.3rem 0.6rem; font-family: var(--font-mono); font-size: 0.72rem; cursor: pointer; }
    .btn:hover { background: var(--bg-hover); }
    .btn.on { color: var(--accent-amber); border-color: var(--accent-amber); }
    .count { color: var(--text-secondary); font-size: 0.8rem; }
    .count b { color: var(--text-primary); font-variant-numeric: tabular-nums; }

    .model-filter { display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; margin-bottom: 0.75rem; }
    .model-filter .label { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); margin-right: 0.2rem; }
    .model-chip { background: var(--bg-tertiary); border: 1px solid var(--border-color); color: var(--text-secondary); border-radius: 999px; padding: 0.15rem 0.6rem; font-size: 0.7rem; cursor: pointer; user-select: none; }
    .model-chip.hidden-model { color: var(--text-muted); text-decoration: line-through; opacity: 0.6; border-style: dashed; }
    .model-chip .n { color: var(--text-muted); margin-left: 0.3rem; }

    /* Same "Filters | Priority" two-column layout and class names as the
       dashboard's own stat-pair, so the two pages read as one product. */
    .stat-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 0.75rem; align-items: stretch; }
    @media (max-width: 900px) { .stat-pair { grid-template-columns: 1fr; } }
    .stat-card { background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.5rem 0.6rem; }
    .stat-box { padding: 0.7rem 1rem; min-width: 0; }
    .stat-cap { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; }
    .filters-box, .priority-card { display: flex; flex-direction: column; }
    .filters-head { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; margin-bottom: 0.55rem; }
    .filters-title, .priority-title { margin: 0; }
    .filter-count { font-size: 0.72rem; color: var(--text-secondary); }
    .filter-count b { color: var(--text-primary); font-variant-numeric: tabular-nums; }
    .filter-checks { display: flex; flex-wrap: wrap; gap: 0.4rem 1.25rem; margin-bottom: 0.55rem; }
    .filter-check { display: flex; align-items: center; gap: 0.4rem; font-size: 0.75rem; color: var(--text-secondary); cursor: pointer; }
    .filter-sliders { display: grid; grid-template-columns: max-content 1fr 4.5rem; gap: 0.45rem 0.75rem; align-items: center; }
    .filter-sliders .stat-cap { margin: 0; }
    .filter-sliders input[type="range"] { width: 100%; min-width: 0; }
    .slider-value { font-size: 0.75rem; color: var(--text-primary); text-align: right; white-space: nowrap; }
    .priority-head { display: flex; align-items: center; gap: 0.4rem; margin-bottom: 0.55rem; flex-wrap: wrap; }
    .priority-hint { font-size: 0.65rem; color: var(--text-muted); }
    .priority-list { display: flex; flex-wrap: wrap; gap: 0.5rem; align-content: flex-start; max-height: 9rem; overflow-y: auto; }
    .priority-clear { margin-left: auto; background: transparent; border: none; color: var(--text-muted); font-size: 0.65rem; cursor: pointer; text-decoration: underline; }
    .priority-clear:hover { color: var(--text-primary); }
    .priority-dismiss { position: absolute; top: 2px; right: 3px; width: 1.1rem; height: 1.1rem; padding: 0; line-height: 1; border: none; border-radius: 50%; background: transparent; color: var(--text-muted); font-size: 0.95rem; cursor: pointer; }
    .priority-dismiss:hover { background: var(--bg-hover); color: var(--text-primary); }
    .priority-tag { background: var(--accent-amber); color: #1a1200; font-weight: 700; font-size: 0.62rem; padding: 0.05rem 0.35rem; border-radius: 4px; letter-spacing: 0.03em; }

    /* Band monitor */
    .band-card { margin-bottom: 0.75rem; }
    .band-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.4rem 0.75rem; margin-bottom: 0.5rem; }
    .band-rows { display: grid; grid-template-columns: max-content max-content repeat(3, max-content) max-content minmax(8rem, 1fr); gap: 0.35rem 1rem; align-items: center; font-size: 0.75rem; }
    .band-rows .h { font-size: 0.6rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
    .band-rows .num { text-align: right; font-variant-numeric: tabular-nums; }
    .band-freq { font-weight: 700; white-space: nowrap; }
    .band-freq .tuned { color: var(--accent-blue); font-size: 0.6rem; margin-left: 0.3rem; }
    .band-state { font-size: 0.62rem; font-weight: 700; padding: 0.05rem 0.4rem; border-radius: 4px; border: 1px solid var(--border-color); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.03em; white-space: nowrap; }
    .band-state.normal { color: var(--accent-green); border-color: var(--accent-green); }
    .band-state.elevated { color: var(--accent-amber); border-color: var(--accent-amber); }
    .band-state.jammed { color: #fff; background: var(--accent-red); border-color: var(--accent-red); }
    .band-spark { width: 100%; height: 28px; display: block; }
    .band-spark .line { fill: none; stroke: var(--accent-blue); stroke-width: 1.2; }
    .band-spark .base { stroke: var(--text-muted); stroke-dasharray: 3 3; stroke-width: 1; }
    .band-spark .limit { stroke: var(--accent-red); stroke-dasharray: 2 4; stroke-width: 1; opacity: 0.6; }
    .band-cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(19rem, 1fr)); gap: 1rem; }
    .band-col { min-width: 0; }
    .band-col-h { display: flex; align-items: baseline; gap: 0.5rem; margin-bottom: 0.45rem; font-size: 0.78rem; font-weight: 700; }
    .band-col-h .sub { font-weight: 400; font-size: 0.6rem; color: var(--text-muted); margin-left: auto; }
    .band-tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.35rem; margin-bottom: 0.45rem; }
    .band-tile { position: relative; display: grid; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.4rem 0.5rem; min-width: 0; }
    .band-tile::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
    .band-tile b { font: 700 0.95rem var(--font-mono); color: var(--kc); }
    .band-tile span { font-size: 0.5rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); white-space: nowrap; }
    .band-chart svg { display: block; width: 100%; height: 96px; background: var(--ui-card-2, var(--bg-tertiary)); }
    .band-leg, .band-ticks { display: flex; flex-wrap: wrap; gap: 0.2rem 0.8rem; font-size: 0.5rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); }
    .band-leg { justify-content: flex-end; margin-bottom: 0.2rem; }
    .band-ticks { justify-content: space-between; margin-top: 0.2rem; }
    .band-leg i { display: inline-block; width: 7px; height: 7px; margin-right: 0.3rem; }
    .band-events { margin-top: 0.6rem; font-size: 0.72rem; color: var(--text-secondary); display: flex; flex-direction: column; gap: 0.2rem; }
    .band-events b { color: var(--accent-red); }
    @media (max-width: 700px) {
        .band-rows { grid-template-columns: max-content max-content repeat(2, max-content) 1fr; }
        .band-rows .wide-only { display: none; }
    }

    /* RF day ring: every rtl_433 device around the clock. Outer bars: the
       last 24 h by hour, stacked per category. Dots in orbit: car passes at
       their minute (filled = a car that comes back). Spokes: remote
       presses. Thin inner rings: the 7 days before. */
    .rd-card { margin-bottom: 0.75rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.8rem 1rem; }
    .rd-grid { display: grid; grid-template-columns: minmax(260px, 380px) 1fr; gap: 1.4rem; align-items: start; }
    .rd-ring { position: relative; margin: 0.4rem 0.6rem 1rem; }
    .rd-ring svg { display: block; width: 100%; height: auto; overflow: visible; }
    .rd-center { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; pointer-events: none; }
    .rd-center .v { font: 700 2.1rem var(--font-mono); line-height: 1; }
    .rd-center .l { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; line-height: 1.35; white-space: pre-line; color: var(--text-secondary); margin-top: 0.25rem; }
    .rd-chips { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.45rem; margin-bottom: 0.6rem; }
    .rd-chip { position: relative; display: grid; text-align: left; gap: 0.05rem; background: var(--ui-card-2, var(--bg-tertiary)); border: 0; color: var(--text-primary); padding: 0.5rem 0.6rem; cursor: pointer; font: inherit; min-width: 0; }
    .rd-chip::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--cc); }
    .rd-chip b { font: 600 1.25rem var(--font-mono); color: var(--cc); }
    .rd-chip span { font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--cc); }
    .rd-chip i { font-style: normal; font-size: 0.56rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .rd-chip.on { outline: 1px solid var(--cc); outline-offset: -1px; }
    .rd-chip.on::after { height: 4px; }
    .rd-chip.dim { opacity: 0.45; }
    .rd-focus { grid-column: 1 / -1; --kc: var(--ui-accent); }
    .rd-focus .cap { display: flex; justify-content: space-between; align-items: baseline; gap: 0.5rem; }
    .rd-back { background: none; border: 0; color: var(--text-muted); font: inherit; font-size: 0.55rem; letter-spacing: 0.1em; text-transform: uppercase; cursor: pointer; padding: 0; }
    .rd-back:hover { color: var(--text-primary); }
    .rd-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(6.5rem, 1fr)); gap: 0.4rem; margin: 0.2rem 0 0.6rem; }
    .rd-stat { display: grid; background: var(--ui-card, var(--bg-panel)); padding: 0.4rem 0.55rem; }
    .rd-stat b { font: 600 1.05rem var(--font-mono); color: var(--kc); }
    .rd-stat span { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); }
    .rd-list { max-height: 19rem; overflow-y: auto; padding-right: 0.3rem; }
    .rd-list .rd-sub { margin: 0.7rem 0 0.35rem; }
    .rd-ev .nm i { font-style: normal; color: var(--text-muted); font-size: 0.6rem; margin-left: 0.3rem; }
    button.rd-ev { width: 100%; background: none; border-top: 0; border-right: 0; border-bottom: 0; color: var(--text-primary); font: inherit; text-align: left; cursor: pointer; }
    button.rd-ev:hover { background: var(--bg-hover); }
    .rd-chip:hover { background: var(--bg-hover); }
    /* Fixed heights, so the panel never jumps with how much is in it; long lists scroll. */
    .rd-side { display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 11.5rem 11rem; gap: 0.5rem; }
    .rd-side > div { position: relative; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.65rem; min-width: 0; overflow-y: auto; }
    .rd-side.focus > .rd-focus { grid-row: 1 / -1; display: flex; flex-direction: column; overflow: hidden; }
    .rd-side.focus .rd-list { flex: 1; max-height: none; min-height: 0; }
    .rd-side > div::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
    .rd-side .rd-hour { grid-column: 1 / -1; --kc: var(--ui-accent, var(--accent-blue)); }
    .rd-side .rd-regulars { --kc: var(--k4); }
    .rd-side .rd-remotes { --kc: var(--k3); }
    .rd-side .cap { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--kc); margin-bottom: 0.35rem; }
    .rd-counts { display: flex; flex-wrap: wrap; gap: 0.2rem 1rem; font-size: 0.68rem; color: var(--text-secondary); margin-bottom: 0.35rem; }
    .rd-counts i { display: inline-block; width: 7px; height: 7px; background: var(--cc); margin-right: 0.35rem; }
    .rd-ev { display: grid; grid-template-columns: 3.4rem minmax(0, 1fr) auto auto; gap: 0.6rem; align-items: baseline; font-size: 0.68rem; padding: 0.16rem 0 0.16rem 0.5rem; border-left: 2px solid var(--cc); margin-bottom: 0.2rem; }
    .rd-ev .tm { font-family: var(--font-mono); color: var(--text-secondary); }
    .rd-ev .nm { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .rd-ev .tg { color: var(--cc); font-size: 0.6rem; text-transform: uppercase; letter-spacing: 0.06em; white-space: nowrap; }
    .rd-ev .dt { color: var(--text-muted); font-size: 0.6rem; white-space: nowrap; text-align: right; }
    .rd-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 0.9rem; margin-top: 0.6rem; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-muted); }
    .rd-legend svg { width: 12px; height: 12px; vertical-align: -2px; margin-right: 0.3rem; }
    @keyframes rd-blink { 50% { opacity: 0.25; } }
    .rd-now { animation: rd-blink 2s steps(1) infinite; }
    @media (prefers-reduced-motion: reduce) { .rd-now { animation: none; } }
    @media (max-width: 900px) { .rd-grid { grid-template-columns: 1fr; } .rd-ring { max-width: 340px; margin: 0 auto; width: 100%; } }
    @media (max-width: 560px) { .rd-chips { grid-template-columns: 1fr 1fr; } .rd-side { grid-template-columns: 1fr; grid-template-rows: 12rem 11rem 11rem; } .rd-side.focus { grid-template-rows: 24rem; } .rd-ev { grid-template-columns: 3rem minmax(0, 1fr) auto; } .rd-ev .dt { display: none; } }

    /* Weather stations: one tile per station, the chosen one opens below
       with a day ring (temperature by hour) and 24 h / 7 day charts. */
    .wx-card { margin-bottom: 0.75rem; background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 0.8rem 1rem; }
    .wx-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.4rem 0.75rem; margin-bottom: 0.6rem; }
    .wx-tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(13.5rem, 1fr)); gap: 0.5rem; }
    .wx-tile { position: relative; text-align: left; background: var(--ui-card-2, var(--bg-tertiary)); border: 1px solid transparent; color: var(--text-primary); padding: 0.6rem 0.7rem 0.5rem; cursor: pointer; font: inherit; display: grid; gap: 0.15rem; min-width: 0; }
    .wx-tile::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--wc, var(--text-muted)); }
    .wx-tile:hover { background: var(--bg-hover); }
    .wx-tile.sel { border-color: var(--ui-accent, var(--accent-blue)); }
    .wx-tile.stale { opacity: 0.55; }
    .wx-tile .nm { font-size: 0.72rem; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .wx-tile .sub { font-size: 0.6rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .wx-tile .row { display: flex; align-items: baseline; gap: 0.6rem; margin-top: 0.2rem; }
    .wx-tile .big { font: 600 1.45rem var(--font-mono); color: var(--wc, var(--text-primary)); font-variant-numeric: tabular-nums; }
    .wx-tile .hum { font: 600 0.85rem var(--font-mono); color: var(--text-secondary); }
    .wx-tile .more { font-size: 0.62rem; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .wx-tile .foot { display: flex; justify-content: space-between; gap: 0.5rem; font-size: 0.58rem; color: var(--text-muted); }
    .wx-tile .bat { color: var(--accent-red); font-weight: 700; }
    .wx-tile svg { display: block; width: 100%; height: 22px; margin-top: 0.15rem; }
    .wx-detail { margin-top: 0.75rem; }
    .wx-detail:empty { display: none; }
    .wx-dhead { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0.4rem 1rem; margin-bottom: 0.6rem; }
    .wx-dhead .t { font-size: 0.85rem; font-weight: 700; }
    .wx-dhead .t span { font-weight: 400; color: var(--text-muted); font-size: 0.7rem; margin-left: 0.5rem; }
    .wx-dhead .t .wx-silent { color: var(--accent-amber); }
    .wx-dhead a { font-size: 0.65rem; color: var(--ui-accent, var(--accent-blue)); text-decoration: none; }
    .wx-grid { display: grid; grid-template-columns: minmax(220px, 290px) 1fr; gap: 1.2rem; align-items: start; }
    .wx-ring { position: relative; }
    .wx-ring svg { display: block; width: 100%; height: auto; overflow: visible; }
    .wx-center { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; pointer-events: none; }
    .wx-center .v { font: 600 1.6rem var(--font-mono); }
    .wx-center .l { font-size: 0.6rem; color: var(--text-secondary); }
    .wx-cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.5rem; }
    .wx-c { position: relative; background: var(--ui-card-2, var(--bg-tertiary)); padding: 0.55rem 0.65rem; min-width: 0; }
    .wx-c::after { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 2px; background: var(--kc); }
    .wx-c .cap { font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.12em; color: var(--kc); margin-bottom: 0.3rem; }
    .wx-kv { display: flex; justify-content: space-between; gap: 0.5rem; font-size: 0.7rem; padding: 0.12rem 0; }
    .wx-kv span:first-child { color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .wx-kv span:last-child { font-family: var(--font-mono); white-space: nowrap; }
    .wx-charts { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem 1.2rem; margin-top: 0.9rem; }
    .wx-charts .wide { grid-column: 1 / -1; }
    .wx-ch { min-width: 0; }
    .wx-ch .ttl { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.2rem 0.6rem; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-muted); margin-bottom: 0.3rem; }
    .wx-ch .ttl i { display: inline-block; width: 7px; height: 7px; margin-right: 0.35rem; }
    .wx-ch svg { display: block; width: 100%; height: 110px; }
    .wx-ch .ticks { display: flex; justify-content: space-between; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-muted); margin-top: 0.3rem; }
    .wx-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 0.9rem; margin-top: 0.6rem; font-size: 0.55rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-muted); }
    .wx-legend i { display: inline-block; width: 22px; height: 7px; margin-right: 0.35rem; vertical-align: 0; }
    .wx-empty { font-size: 0.72rem; color: var(--text-muted); }
    @media (max-width: 760px) {
        .wx-grid { grid-template-columns: 1fr; }
        .wx-ring { max-width: 260px; margin: 0 auto; width: 100%; }
        .wx-charts { grid-template-columns: 1fr; }
    }
    @media (max-width: 420px) { .wx-cards { grid-template-columns: 1fr; } }

    table { width: 100%; border-collapse: collapse; background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 8px; overflow: hidden; }
    thead th { text-align: left; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted); padding: 0.5rem 0.7rem; border-bottom: 1px solid var(--border-color); background: var(--bg-tertiary); position: sticky; top: 0; }
    tbody td { padding: 0.45rem 0.7rem; border-bottom: 1px solid var(--border-color); vertical-align: top; font-size: 0.78rem; }
    tbody tr:last-child td { border-bottom: none; }
    tbody tr:hover { background: var(--bg-hover); }
    tbody tr.is-new { animation: flash 1.5s ease-out; }
    @keyframes flash { from { background: rgba(63,185,80,0.25); } to { background: transparent; } }
    thead th.sortable { cursor: pointer; user-select: none; }
    thead th.sortable:hover { color: var(--text-primary); }
    thead th.sortable.sorted { color: var(--text-primary); }
    thead th.sortable.sorted::after { content: ' \25BC'; font-size: 0.6rem; }
    thead th.sortable.sorted.asc::after { content: ' \25B2'; }
    .t-time { white-space: nowrap; color: var(--text-secondary); }
    .t-model { font-weight: 600; }
    .t-key { color: var(--text-muted); font-size: 0.72rem; }
    .t-rssi { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
    .t-raw { color: var(--text-secondary); font-size: 0.72rem; word-break: break-all; max-width: 40rem; }
    .table-wrap { max-height: 78vh; overflow: auto; border-radius: 8px; }
    .empty { padding: 2rem; text-align: center; color: var(--text-muted); }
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
            <a href="/mesh" class="nav-link">Mesh</a>
            <a href="/rf" class="nav-link active">RF log</a>
            <a href="/settings" class="nav-link">Config</a>
        </nav>
    </div>
    <button class="theme-toggle" id="theme-toggle" title="Cycle theme: dark / light / cyberpunk">&#9728;</button>
</header>

<div class="page">
    <div class="head">
        <div>
            <h1>RF log (temporary)</h1>
            <p class="note">Raw, un-deduplicated feed of everything rtl_433 decodes on 433/868 MHz -- separate from the device list. Diagnostic only: use it to see what turns up and decide what's worth building proper handling for.</p>
        </div>
        <div class="controls">
            <span class="count"><b id="count">0</b> shown <span id="count-total" style="color: var(--text-muted);"></span></span>
            <button class="btn on" id="pause-btn" onclick="togglePause()">Pause</button>
            <button class="btn" onclick="loadLog(true)">Refresh now</button>
        </div>
    </div>

    <div class="stat-card stat-box band-card" id="band-card" hidden>
        <div class="band-head">
            <span class="stat-cap">Band monitor</span>
            <span class="priority-hint" id="band-hint">Noise floor per frequency, last 24 h. A floor that stays far over normal can be a jammer.</span>
        </div>
        <div class="band-cols" id="band-rows"></div>
        <div class="band-events" id="band-events"></div>
    </div>

    <div class="stat-pair">
        <div class="stat-card stat-box filters-box">
            <div class="filters-head">
                <span class="stat-cap filters-title">Filters</span>
                <span class="filter-count">All events <b id="count-events-all">0</b></span>
            </div>
            <div class="filter-checks">
                <label class="filter-check" title="Hides weather-station models (Nexus-TH, LaCrosse, Bresser, Auriol, Fine Offset, etc.)">
                    <input type="checkbox" id="hide-weather-toggle" onchange="toggleWeatherStations()">
                    Hide weather stations
                </label>
            </div>
            <div class="filter-sliders">
                <span class="stat-cap">RSSI &ge;</span>
                <input type="range" id="rssi-threshold" min="-40" max="0" value="-40" step="1" oninput="onRssiThresholdChange()" title="rtl_433 signal level in dB below the receiver's full scale">
                <span id="rssi-threshold-value" class="slider-value">all</span>
            </div>
        </div>
        <div class="stat-card stat-box priority-card" id="priority-box">
            <div class="priority-head">
                <span style="color: #f5c518; font-size: 0.9rem;">&#9733;</span>
                <span class="stat-cap priority-title">TPMS</span>
                <span class="priority-hint">Tyre-pressure sensors seen recently &mdash; stay until dismissed</span>
                <button type="button" class="priority-clear" id="priority-clear-all" onclick="dismissAllTpms()" hidden>Dismiss all</button>
            </div>
            <div class="priority-list" id="priority-list"></div>
        </div>
    </div>

    <div class="rd-card" id="rd-card" hidden>
        <div class="wx-head">
            <span class="stat-cap">Around the clock</span>
            <span class="priority-hint">Everything heard on 433/868 MHz, last 24 h. Hover an hour, click to lock. Click a box for more about that kind.</span>
        </div>
        <div class="rd-grid">
            <div><div class="rd-ring"><svg viewBox="0 0 360 360" role="img" aria-label="RF activity by hour: cars, remotes, weather and other"></svg>
                <div class="rd-center"><div><div class="v"></div><div class="l"></div></div></div></div></div>
            <div>
                <div class="rd-chips"></div>
                <div class="rd-side"><div class="rd-hour"></div><div class="rd-regulars"></div><div class="rd-remotes"></div></div>
            </div>
        </div>
        <div class="rd-legend">
            <span><svg viewBox="0 0 12 12"><rect x="1" y="3" width="10" height="6" fill="var(--k4)"/></svg>bars: last 24 h, stacked</span>
            <span><svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="3.5" fill="var(--k4)"/></svg>car that comes back</span>
            <span><svg viewBox="0 0 12 12"><circle cx="6" cy="6" r="3.5" fill="none" stroke="var(--k4)" stroke-width="1.3"/></svg>new car</span>
            <span><svg viewBox="0 0 12 12"><rect x="5" y="1" width="2.4" height="10" fill="var(--k3)"/></svg>remote press</span>
            <span>inner rings: the 7 days before</span>
        </div>
    </div>

    <div class="wx-card" id="wx-card" hidden>
        <div class="wx-head">
            <span class="stat-cap">Weather stations</span>
            <span class="priority-hint" id="wx-hint">Sensors that report temperature, humidity, soil moisture, wind or rain. Click one for its day. Name it with a note in Device details.</span>
        </div>
        <div class="wx-tiles" id="wx-tiles"></div>
        <div class="wx-detail" id="wx-detail"></div>
    </div>

    <div class="model-filter" id="model-filter"><span class="label">Models (click to hide)</span></div>
    <div class="table-wrap">
        <table>
            <thead>
                <tr><th class="sortable" data-sort="time">Time</th><th class="sortable" data-sort="model">Model</th><th class="sortable" data-sort="key">Key</th><th class="sortable" data-sort="rssi" title="Signal level from rtl_433 in dB relative to the receiver's full scale: closer to 0 is stronger. Not comparable with Bluetooth dBm.">RSSI (dB)</th><th>Decoded fields</th></tr>
            </thead>
            <tbody id="rows"><tr><td colspan="5" class="empty">Loading...</td></tr></tbody>
        </table>
    </div>
</div>

<script>
    (function() {
        var saved = localStorage.getItem('bluewatch_theme');
        if (saved) document.documentElement.setAttribute('data-theme', saved);
    })();
    document.getElementById('theme-toggle').onclick = function() {
        var order = ['dark', 'light', 'cyberpunk'];
        var cur = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
        var next = order[(order.indexOf(cur) + 1) % order.length];
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('bluewatch_theme', next); } catch (e) {}
    };

    var paused = false;
    var lastMaxId = 0;
    var META_KEYS = {time:1, model:1, id:1, mic:1, protocol:1, rssi:1, snr:1, noise:1};

    // Hide-by-model filter (e.g. drop a common weather station like
    // Nexus-TH once you've seen enough of it) -- remembered per browser,
    // same as the theme choice. Chips are rebuilt from whatever models are
    // actually present each refresh, so new models just show up.
    var hiddenModels = {};
    try {
        var storedHidden = JSON.parse(localStorage.getItem('bluewatch_rf_hidden_models') || '[]');
        storedHidden.forEach(function(m) { hiddenModels[m] = true; });
    } catch (e) {}

    function saveHiddenModels() {
        try { localStorage.setItem('bluewatch_rf_hidden_models', JSON.stringify(Object.keys(hiddenModels))); } catch (e) {}
    }

    function toggleModel(model) {
        if (hiddenModels[model]) delete hiddenModels[model];
        else hiddenModels[model] = true;
        saveHiddenModels();
        renderFromCache();
    }

    // Same name patterns as classifier.py's rtl_433 weather-station match
    // (TYPE_SMART_HOME block) -- kept in sync by hand since this list is
    // small and rarely changes; matches loosely against the raw model
    // string rtl_433 reports, same as everywhere else on this page.
    var WEATHER_PATTERNS = [
        'lacrosse', 'la crosse', 'bresser', 'auriol', 'fineoffset', 'fine offset',
        'oregon-th', 'oregon scientific', 'nexus-th', 'wh1080', 'wh31', 'wh51',
        'wh65', 'wh80', 'wh90', 'wh45', 'ws80', 'ws90',
    ];

    function isWeatherModel(model) {
        var m = (model || '').toLowerCase();
        return WEATHER_PATTERNS.some(function(p) { return m.indexOf(p) !== -1; });
    }

    function toggleWeatherStations() {
        var checked = document.getElementById('hide-weather-toggle').checked;
        var models = {};
        lastEvents.forEach(function(e) { models[e.model || '?'] = true; });
        Object.keys(models).filter(isWeatherModel).forEach(function(m) {
            if (checked) hiddenModels[m] = true;
            else delete hiddenModels[m];
        });
        saveHiddenModels();
        renderFromCache();
    }

    var rssiFloor = -40;
    function onRssiThresholdChange() {
        rssiFloor = parseInt(document.getElementById('rssi-threshold').value, 10);
        document.getElementById('rssi-threshold-value').textContent = rssiFloor > -40 ? rssiFloor + ' dB' : 'all';
        renderFromCache();
    }

    // TPMS priority box -- separate from the model-hide filter above:
    // stays visible (doesn't scroll away in the table) until acknowledged,
    // same idea as the dashboard's own Priority box for watched devices.
    // Dismissed keys are in-memory only (reset on refresh) -- this page is
    // meant to be watched live, not treated as a persistent alert log.
    var dismissedTpms = {};

    function isTpmsModel(model) {
        return (model || '').toLowerCase().indexOf('tpms') !== -1;
    }

    function dismissTpms(key) {
        dismissedTpms[key] = true;
        renderPriorityBox();
    }

    function dismissAllTpms() {
        lastEvents.forEach(function(e) {
            if (isTpmsModel(e.model)) dismissedTpms[e.device_key || e.model] = true;
        });
        renderPriorityBox();
    }

    function renderPriorityBox() {
        var list = document.getElementById('priority-list');
        var clearBtn = document.getElementById('priority-clear-all');
        var latestByKey = {};
        lastEvents.forEach(function(e) {
            if (!isTpmsModel(e.model)) return;
            var key = e.device_key || e.model;
            if (dismissedTpms[key]) return;
            if (!latestByKey[key] || e.id > latestByKey[key].id) latestByKey[key] = e;
        });
        var cards = Object.keys(latestByKey).map(function(k) { return latestByKey[k]; })
            .sort(function(a, b) { return b.id - a.id; });

        clearBtn.hidden = cards.length < 2;
        if (!cards.length) {
            list.innerHTML = '<span style="font-size: 0.72rem; color: var(--text-muted);">None right now</span>';
            return;
        }
        list.innerHTML = cards.map(function(e) {
            var key = e.device_key || e.model;
            return '<div style="position:relative; display:flex; align-items:center; gap:0.4rem; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 0.3rem 1.6rem 0.3rem 0.6rem; font-size: 0.75rem;">' +
                '<span class="priority-tag">TPMS</span>' +
                '<span>' + escapeHtml(e.model || '?') + '</span>' +
                '<span style="color: var(--text-muted); font-size: 0.68rem;">' + escapeHtml(fmtTime(e.timestamp)) + '</span>' +
                '<button type="button" class="priority-dismiss" title="Dismiss" data-key="' + escapeHtml(key) + '">&times;</button>' +
                '</div>';
        }).join('');
    }

    // device_key/model come from RF-decoded data (not fully trusted --
    // a crafted transmission could in principle contain quote/angle-bracket
    // characters), so the dismiss button carries its key via a data
    // attribute (HTML-escaped above) rather than a string-built inline
    // onclick handler, and this single delegated listener reads it back.
    document.getElementById('priority-list').addEventListener('click', function(e) {
        var btn = e.target.closest('.priority-dismiss');
        if (btn) dismissTpms(btn.dataset.key);
    });

    // Same data-attribute + delegated-listener pattern for the model
    // chips -- model names are also RF-decoded, not trusted input.
    document.getElementById('model-filter').addEventListener('click', function(e) {
        var chip = e.target.closest('.model-chip');
        if (chip && chip.dataset.model !== undefined) toggleModel(chip.dataset.model);
    });

    // Times arrive as UTC with Z; show them in this browser's local time.
    function fmtTime(ts) {
        if (!ts) return '';
        const d = new Date(ts);
        if (isNaN(d)) return ts;
        const pad = n => String(n).padStart(2, '0');
        return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' ' +
            pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
    }

    function escapeHtml(s) {
        return String(s).replace(/[&<>"']/g, function(c) {
            return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];
        });
    }

    function fmtFields(raw) {
        var parts = [];
        for (var k in raw) {
            if (!raw.hasOwnProperty(k) || META_KEYS[k]) continue;
            var v = raw[k];
            if (v === null || v === undefined || typeof v === 'object') continue;
            parts.push(escapeHtml(k) + '=' + escapeHtml(v));
        }
        return parts.join(' &middot; ') || '<span style="color:var(--text-muted)">(no extra fields)</span>';
    }

    function togglePause() {
        paused = !paused;
        var b = document.getElementById('pause-btn');
        b.textContent = paused ? 'Resume' : 'Pause';
        b.classList.toggle('on', !paused);
    }

    var lastEvents = [];

    // Sortable columns, like the device lists. Newest first by default;
    // the choice is remembered per browser.
    var sortKey = 'time', sortAsc = false;
    try {
        var savedSort = JSON.parse(localStorage.getItem('bluewatch_rf_sort') || 'null');
        if (savedSort && savedSort.key) { sortKey = savedSort.key; sortAsc = !!savedSort.asc; }
    } catch (e) {}
    function sortValue(e) {
        if (sortKey === 'model') return (e.model || '').toLowerCase();
        if (sortKey === 'key') return (e.device_key || '').toLowerCase();
        if (sortKey === 'rssi') return e.rssi;
        return e.id;
    }
    function sortEvents(list) {
        return list.slice().sort(function(a, b) {
            var va = sortValue(a), vb = sortValue(b);
            if (va == null && vb == null) return b.id - a.id;
            if (va == null) return 1;            // no reading: always last
            if (vb == null) return -1;
            if (va < vb) return sortAsc ? -1 : 1;
            if (va > vb) return sortAsc ? 1 : -1;
            return b.id - a.id;
        });
    }
    function markSortHeader() {
        document.querySelectorAll('th.sortable').forEach(function(th) {
            th.classList.toggle('sorted', th.dataset.sort === sortKey);
            th.classList.toggle('asc', th.dataset.sort === sortKey && sortAsc);
        });
    }
    document.querySelector('thead').addEventListener('click', function(ev) {
        var th = ev.target.closest('th.sortable');
        if (!th) return;
        if (th.dataset.sort === sortKey) sortAsc = !sortAsc;
        else { sortKey = th.dataset.sort; sortAsc = sortKey === 'model' || sortKey === 'key'; }
        try { localStorage.setItem('bluewatch_rf_sort', JSON.stringify({key: sortKey, asc: sortAsc})); } catch (e) {}
        markSortHeader();
        renderFromCache();
    });
    markSortHeader();

    function renderFromCache() {
        var events = lastEvents;
        renderPriorityBox();
        var counts = {};
        events.forEach(function(e) { var m = e.model || '?'; counts[m] = (counts[m] || 0) + 1; });
        var models = Object.keys(counts).sort();
        var filterEl = document.getElementById('model-filter');
        var html = '<span class="label">Models (click to hide)</span>';
        models.forEach(function(m) {
            html += '<span class="model-chip' + (hiddenModels[m] ? ' hidden-model' : '') + '" data-model="' + escapeHtml(m) + '">' +
                escapeHtml(m) + '<span class="n">' + counts[m] + '</span></span>';
        });
        filterEl.innerHTML = html;

        var weatherModelsNow = models.filter(isWeatherModel);
        document.getElementById('hide-weather-toggle').checked =
            weatherModelsNow.length > 0 && weatherModelsNow.every(function(m) { return hiddenModels[m]; });

        document.getElementById('count-events-all').textContent = events.length;

        var visible = sortEvents(events).filter(function(e) {
            if (hiddenModels[e.model || '?']) return false;
            if (e.rssi != null && rssiFloor > -40 && e.rssi < rssiFloor) return false;  // far left = no floor
            return true;
        });
        document.getElementById('count').textContent = visible.length;
        var totalEl = document.getElementById('count-total');
        totalEl.textContent = visible.length !== events.length ? ('of ' + events.length) : '';

        var tbody = document.getElementById('rows');
        if (!events.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty">No sub-GHz events yet -- waiting for rtl_433 / RTL-SDR.</td></tr>';
            return;
        }
        if (!visible.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty">Nothing matches the current filters -- click a chip above or lower the RSSI floor.</td></tr>';
            return;
        }
        var rowsHtml = '';
        for (var i = 0; i < visible.length; i++) {
            var e = visible[i];
            var isNew = e.id > lastMaxId && lastMaxId > 0;
            rowsHtml += '<tr' + (isNew ? ' class="is-new"' : '') + '>' +
                '<td class="t-time">' + escapeHtml(fmtTime(e.timestamp)) + '</td>' +
                '<td class="t-model">' + escapeHtml(e.model || '?') + '</td>' +
                '<td class="t-key">' + escapeHtml(e.device_key || '') + '</td>' +
                '<td class="t-rssi">' + (e.rssi != null ? Number(e.rssi).toFixed(1) : '-') + '</td>' +
                '<td class="t-raw">' + fmtFields(e.raw || {}) + '</td>' +
                '</tr>';
        }
        tbody.innerHTML = rowsHtml;
    }

    function loadLog(force) {
        if (paused && !force) return;
        fetch('/api/rf-log?limit=300').then(function(r) { return r.json(); }).then(function(events) {
            var maxId = events.length ? events[0].id : lastMaxId;
            lastEvents = events;
            renderFromCache();
            lastMaxId = maxId;
        }).catch(function() {});
    }

    loadLog(true);
    setInterval(function() { loadLog(false); }, 4000);

    function bandEsc(v) {
        return String(v == null ? '' : v).replace(/[&<>"']/g, function(c) {
            return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c];
        });
    }
    function bandDb(v) { return v == null ? '-' : Number(v).toFixed(1); }
    function bandSpark(hist, baseline, limit) {
        var pts = hist.filter(function(r) { return r.avg != null; });
        if (pts.length < 2) return '<svg class="band-spark"></svg>';
        var t0 = Date.now() - 24 * 3600 * 1000, t1 = Date.now();
        var vals = pts.map(function(r) { return r.max != null ? r.max : r.avg; }).concat(pts.map(function(r) { return r.avg; }));
        if (baseline != null) vals.push(baseline, limit);
        var lo = Math.min.apply(null, vals) - 1, hi = Math.max.apply(null, vals) + 1;
        function x(t) { return ((t - t0) / (t1 - t0) * 300).toFixed(1); }
        function y(v) { return (28 - (v - lo) / (hi - lo) * 26 - 1).toFixed(1); }
        var d = pts.map(function(r, i) { return (i ? 'L' : 'M') + x(new Date(r.start).getTime()) + ' ' + y(r.avg); }).join(' ');
        var out = '<svg class="band-spark" viewBox="0 0 300 28" preserveAspectRatio="none">';
        if (baseline != null) {
            out += '<line class="base" x1="0" x2="300" y1="' + y(baseline) + '" y2="' + y(baseline) + '"/>';
            out += '<line class="limit" x1="0" x2="300" y1="' + y(limit) + '" y2="' + y(limit) + '"/>';
        }
        return out + '<path class="line" d="' + d + '" vector-effect="non-scaling-stroke"/></svg>';
    }
    // Noise floor per 5 minutes, last 24 h, like the signal charts in Device
    // details: average as a line, the loudest moment as a faint band, decodes
    // as small bars at the bottom, normal and the jamming line dashed.
    function bandChart(hist, baseline, limit) {
        var W = 600, H = 96, t1 = Date.now(), t0 = t1 - 864e5, pts = hist.filter(function(r) { return r.avg != null; });
        if (pts.length < 2) return '<div class="wx-empty" style="height:96px;display:grid;place-items:center">Not enough yet</div>';
        var vals = [];
        pts.forEach(function(r) { vals.push(r.avg); if (r.max != null) vals.push(r.max); });
        if (baseline != null) vals.push(baseline, limit);
        var lo = Math.floor(Math.min.apply(null, vals) - 1), hi = Math.ceil(Math.max.apply(null, vals) + 1);
        if (hi - lo < 8) { var m = (hi + lo) / 2; lo = Math.floor(m - 4); hi = Math.ceil(m + 4); }
        var css = function(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); };
        var line = css('--k1') || '#7c8cf8', sec = css('--text-secondary'), muted = css('--text-muted'), track = css('--ui-track') || css('--bg-tertiary');
        var x = function(t) { return ((t - t0) / (t1 - t0) * W).toFixed(1); }, y = function(v) { return (H - 18 - (v - lo) / (hi - lo) * (H - 26)).toFixed(1); };
        var out = '', d = '', prevT = null, maxDec = Math.max.apply(null, pts.map(function(r) { return r.decodes || 0; }).concat([1]));
        for (var k = 0; k < 6; k++) out += '<rect x="' + (k * 100 + 3) + '" y="0" width="94" height="' + (H - 14) + '" fill="' + track + '" opacity=".55"/>';
        if (baseline != null) {
            out += '<line x1="0" x2="' + W + '" y1="' + y(baseline) + '" y2="' + y(baseline) + '" stroke="' + sec + '" stroke-dasharray="2 5" stroke-width="1.2" vector-effect="non-scaling-stroke"/>';
            out += '<line x1="0" x2="' + W + '" y1="' + y(limit) + '" y2="' + y(limit) + '" stroke="' + (css('--accent-red') || sec) + '" stroke-dasharray="6 4" stroke-width="1" opacity=".6" vector-effect="non-scaling-stroke"/>';
        }
        pts.forEach(function(r) {
            var t = new Date(r.start).getTime();
            if (r.max != null) out += '<line x1="' + x(t) + '" x2="' + x(t) + '" y1="' + y(r.avg) + '" y2="' + y(r.max) + '" stroke="' + line + '" stroke-width="2" opacity=".25" vector-effect="non-scaling-stroke"/>';
            d += (prevT != null && t - prevT <= 15 * 60e3 ? ' L' : ' M') + x(t) + ' ' + y(r.avg); prevT = t;
            if (r.decodes) { var hb = Math.max(1.5, r.decodes / maxDec * 10); out += '<rect x="' + (x(t) - 1.5) + '" y="' + (H - 1 - hb).toFixed(1) + '" width="3" height="' + hb.toFixed(1) + '" fill="' + sec + '" opacity=".7"/>'; }
        });
        out += '<path d="' + d + '" fill="none" stroke="' + line + '" stroke-width="1.6" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>';
        return '<div class="band-leg"><span><i style="background:' + line + '"></i>noise dB</span><span><i style="background:' + line + ';opacity:.3"></i>loudest</span>' +
            '<span><i style="background:' + muted + '"></i>normal</span><span><i style="background:' + sec + '"></i>decodes</span></div>' +
            '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none"><text x="4" y="10" font-size="9" fill="' + muted + '" font-family="ui-monospace,monospace">' + hi + '</text>' +
            '<text x="4" y="' + (H - 16) + '" font-size="9" fill="' + muted + '" font-family="ui-monospace,monospace">' + lo + '</text>' + out + '</svg>' +
            '<div class="band-ticks"><span>24 h ago</span><span>now</span></div>';
    }
    function bandWhen(iso) {
        if (!iso) return '';
        var d = new Date(iso);
        return d.toLocaleDateString([], {month: 'short', day: 'numeric'}) + ' ' + d.toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
    }
    var BAND_STATE_TEXT = {normal: 'normal', learning: 'learning', elevated: 'elevated', jammed: 'jamming?', idle: 'not hopped'};
    function loadBand() {
        fetch('/api/rf-band').then(function(r) { return r.json(); }).then(function(b) {
            var card = document.getElementById('band-card');
            if (!b.bands || !b.bands.length) { card.hidden = true; return; }
            card.hidden = false;
            var html = '';
            b.bands.forEach(function(band) {
                var st = band.state || 'idle', hist = band.history || [], lim = band.baseline != null ? band.baseline + b.threshold_db : null;
                var maxes = hist.map(function(r) { return r.max; }).filter(function(v) { return v != null; });
                var peak = maxes.length ? Math.max.apply(null, maxes) : null, dec = hist.reduce(function(s2, r) { return s2 + (r.decodes || 0); }, 0);
                var tile = function(v, l, k) { return '<div class="band-tile" style="--kc:var(' + k + ')"><b>' + v + '</b><span>' + l + '</span></div>'; };
                html += '<div class="band-col"><div class="band-col-h">' + bandEsc(band.freq) + ' MHz' + (band.tuned ? '<span class="tuned" style="color:var(--accent-blue)" title="Being listened to right now">&#9679;</span>' : '') +
                    '<span class="band-state ' + bandEsc(st) + '">' + bandEsc(BAND_STATE_TEXT[st] || st) + '</span><span class="sub">' + dec + ' decodes · 24 h</span></div>' +
                    '<div class="band-tiles">' + tile(bandDb(band.level), 'noise now', '--k1') + tile(bandDb(band.baseline), 'normal', '--k5') + tile(bandDb(peak), 'loudest', '--k3') +
                    tile(band.delta == null ? '-' : (band.delta > 0 ? '+' : '') + Number(band.delta).toFixed(1), 'over normal', '--k4') + '</div>' +
                    '<div class="band-chart">' + bandChart(hist, band.baseline, lim) + '</div></div>';
            });
            document.getElementById('band-rows').innerHTML = html;
            document.getElementById('band-hint').textContent = 'Noise floor per frequency, last 24 h (dashed: normal and the alert line ' + b.threshold_db + ' dB over it). A floor that stays over the line for ' + b.min_minutes + ' min can be a jammer.' + (b.running ? '' : ' rtl_433 is not running.');
            var ev = (b.events || []).slice(0, 8).map(function(e) {
                return '<span><b>' + bandEsc(e.freq) + ' MHz</b> ' + bandEsc(bandWhen(e.started)) + (e.ended ? ' &ndash; ' + bandEsc(bandWhen(e.ended)) : ' &ndash; still going') +
                    ', ' + (e.delta != null ? '+' + Number(e.delta).toFixed(0) : '?') + ' dB over normal</span>';
            }).join('');
            document.getElementById('band-events').innerHTML = ev ? '<span class="stat-cap">Possible jamming</span>' + ev : '';
        }).catch(function() {});
    }
    loadBand();
    setInterval(loadBand, 30000);

    // ---------- Weather stations ----------
    var WX_DEMO = /[?&]demo=1/.test(location.search) || (function () { try { return localStorage.getItem('bluewatch_demo_mode') === 'true'; } catch (e) { return false; } })();
    var wxSelected = null, wxStations = [], wxDetailKey = null, wxPinned = null, wxDetail = null;
    try { wxSelected = localStorage.getItem('bluewatch_rf_station'); } catch (e) {}
    function wxCss(v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); }
    function wxHh(n) { return String(n).padStart(2, '0'); }
    function wxContrast() { return /^contrast/.test(document.documentElement.getAttribute('data-theme') || ''); }
    // Fixed scale, so a colour always means the same temperature.
    var WX_STOPS = [[-20, [124, 140, 248]], [-5, [79, 140, 255]], [3, [34, 211, 238]], [12, [63, 185, 165]], [20, [255, 203, 71]], [28, [255, 26, 140]]];
    function wxColor(t) {
        if (t == null) return wxCss('--text-muted') || '#7fa8b8';
        if (wxContrast()) return wxCss('--text-primary');
        if (t <= WX_STOPS[0][0]) return 'rgb(' + WX_STOPS[0][1] + ')';
        for (var i = 1; i < WX_STOPS.length; i++) {
            if (t <= WX_STOPS[i][0]) {
                var a = WX_STOPS[i - 1], b = WX_STOPS[i], f = (t - a[0]) / (b[0] - a[0]);
                return 'rgb(' + a[1].map(function (v, k) { return Math.round(v + (b[1][k] - v) * f); }).join(',') + ')';
            }
        }
        return 'rgb(' + WX_STOPS[WX_STOPS.length - 1][1] + ')';
    }
    function wxT(t) { return t == null ? '–' : (Math.round(t * 10) / 10).toFixed(1) + '°'; }
    function wxAgo(iso) {
        var s = (Date.now() - new Date(iso).getTime()) / 1000;
        if (s < 90) return 'just now';
        if (s < 3600) return Math.round(s / 60) + ' min ago';
        if (s < 86400) return Math.round(s / 3600) + ' h ago';
        return Math.round(s / 86400) + ' d ago';
    }
    function wxName(st) { return st.name || st.model; }
    function wxSub(st) {
        return [st.name ? st.model : null, st.channel != null ? 'ch ' + st.channel : null, st.id != null ? 'id ' + st.id : null].filter(Boolean).join(' · ');
    }
    function wxExtras(v) {
        var out = [];
        if (v.moisture != null) out.push('soil ' + Math.round(v.moisture) + ' %');
        if (v.wind != null) out.push('wind ' + v.wind.toFixed(1) + ' km/h');
        if (v.rain != null) out.push('rain ' + v.rain.toFixed(1) + ' mm');
        if (v.pressure != null) out.push(Math.round(v.pressure) + ' hPa');
        return out.join(' · ');
    }
    function wxSpark(vals) {
        var pts = [];
        vals.forEach(function (v, i) { if (v != null) pts.push([i, v]); });
        if (pts.length < 2) return '<svg viewBox="0 0 100 22"></svg>';
        var lo = Math.min.apply(null, pts.map(function (p) { return p[1]; })) - 0.5, hi = Math.max.apply(null, pts.map(function (p) { return p[1]; })) + 0.5;
        var x = function (i) { return (i / 23 * 100).toFixed(1); }, y = function (v) { return (20 - (v - lo) / (hi - lo) * 18).toFixed(1); };
        var d = '', prev = -2;
        pts.forEach(function (p) { d += (p[0] === prev + 1 ? ' L' : ' M') + x(p[0]) + ' ' + y(p[1]); prev = p[0]; });
        return '<svg viewBox="0 0 100 22" preserveAspectRatio="none"><path d="' + d + '" fill="none" stroke="' + wxCss('--text-secondary') + '" stroke-width="1.2" vector-effect="non-scaling-stroke"/></svg>';
    }

    function wxDemoStations() {
        var now = Date.now(), list = [
            {key: 'RF:Nexus-TH:21', model: 'Nexus-TH', id: 21, channel: 1, name: 'Veranda', base: 3, amp: 4, hum: 78, ago: 40},
            {key: 'RF:Fineoffset-WH51:0b4e2', model: 'Fineoffset-WH51', id: '0b4e2', channel: null, name: 'Greenhouse', base: 14, amp: 6, hum: null, soil: 46, ago: 150},
            {key: 'RF:Bresser-6in1:5513', model: 'Bresser-6in1', id: 5513, channel: 0, name: null, base: 1, amp: 3, hum: 85, wind: true, ago: 70}
        ];
        return list.map(function (d, k) {
            var spark = [];
            for (var i = 0; i < 24; i++) { var h = (new Date(now - (23 - i) * 3600e3)).getHours(); spark.push(Math.round((d.base + d.amp * Math.sin((h - 9) / 24 * 2 * Math.PI)) * 10) / 10); }
            var t = spark[23], v = {temperature: t, battery_ok: k === 2 ? 0 : 1};
            if (d.hum != null) v.humidity = d.hum - Math.round(t);
            if (d.soil != null) v.moisture = d.soil;
            if (d.wind) { v.wind = 11.2; v.gust = 17.6; v.rain = 3.6; }
            return {key: d.key, model: d.model, id: d.id, channel: d.channel, name: d.name, values: v, rssi: -8 - k * 4.5,
                last_seen: new Date(now - d.ago * 1000).toISOString(), first_seen: new Date(now - 6 * 864e5).toISOString(),
                readings_24h: 280 - k * 31, spark: spark, t_min: Math.min.apply(null, spark), t_max: Math.max.apply(null, spark),
                h_min: d.hum != null ? d.hum - 9 : null, h_max: d.hum != null ? d.hum + 4 : null, _demo: d};
        });
    }
    function wxDemoDetail(st) {
        var d = st._demo, now = Date.now(), out = [];
        for (var t = now - 7 * 864e5; t <= now; t += 300e3) {
            var dt = new Date(t), h = dt.getHours() + dt.getMinutes() / 60, day = Math.floor((now - t) / 864e5);
            var temp = d.base + d.amp * Math.sin((h - 9) / 24 * 2 * Math.PI) + 1.6 * Math.sin(day * 1.7) + 0.3 * Math.sin(t / 7e5);
            var r = {ts: dt.toISOString(), rssi: st.rssi, temperature: Math.round(temp * 10) / 10};
            if (d.hum != null) r.humidity = Math.round(d.hum - temp + 3 * Math.sin(day));
            if (d.soil != null) r.moisture = d.soil - day;
            if ((t / 300e3) % 7 > 1.2) out.push(r);   // a missed decode now and then
        }
        return {key: st.key, now: new Date(now).toISOString(), readings: out};
    }

    function loadStations() {
        var p = WX_DEMO ? Promise.resolve({stations: wxDemoStations()}) : fetch('/api/rf-stations').then(function (r) { return r.json(); });
        p.then(function (d) {
            wxStations = d.stations || [];
            var card = document.getElementById('wx-card');
            card.hidden = !wxStations.length;
            if (!wxStations.length) return;
            if (!wxStations.some(function (s) { return s.key === wxSelected; })) wxSelected = wxStations[0].key;
            renderWxTiles();
            loadWxDetail(wxSelected);
        }).catch(function () {});
    }
    function renderWxTiles() {
        document.getElementById('wx-tiles').innerHTML = wxStations.map(function (st) {
            var v = st.values || {}, stale = (Date.now() - new Date(st.last_seen).getTime()) > 3 * 3600e3;
            var main = v.temperature != null ? wxT(v.temperature) : v.moisture != null ? Math.round(v.moisture) + ' %' : v.wind != null ? v.wind.toFixed(1) : '–';
            return '<button type="button" class="wx-tile' + (st.key === wxSelected ? ' sel' : '') + (stale ? ' stale' : '') + '" data-key="' + escapeHtml(st.key) + '" style="--wc:' + wxColor(v.temperature) + '">' +
                '<span class="nm">' + escapeHtml(wxName(st)) + '</span>' +
                '<span class="sub">' + escapeHtml(wxSub(st)) + '</span>' +
                '<span class="row"><span class="big">' + escapeHtml(main) + '</span>' + (v.humidity != null ? '<span class="hum">' + Math.round(v.humidity) + ' %</span>' : '') + '</span>' +
                (wxExtras(v) && v.temperature != null ? '<span class="more">' + escapeHtml(wxExtras(v)) + '</span>' : '') +
                wxSpark(st.spark || []) +
                '<span class="foot"><span>' + (st.t_min != null ? wxT(st.t_min) + ' / ' + wxT(st.t_max) + ' 24 h' : '') + '</span><span>' +
                (v.battery_ok === 0 ? '<span class="bat">battery low</span> · ' : '') + escapeHtml(wxAgo(st.last_seen)) + '</span></span>' +
                '</button>';
        }).join('');
    }
    document.getElementById('wx-tiles').addEventListener('click', function (e) {
        var t = e.target.closest('.wx-tile');
        if (!t) return;
        wxSelected = t.dataset.key;
        try { localStorage.setItem('bluewatch_rf_station', wxSelected); } catch (er) {}
        wxPinned = null;
        renderWxTiles();
        loadWxDetail(wxSelected);
    });
    function loadWxDetail(key) {
        var st = wxStations.filter(function (s) { return s.key === key; })[0];
        if (!st) return;
        var p = WX_DEMO ? Promise.resolve(wxDemoDetail(st)) : fetch('/api/rf-station?key=' + encodeURIComponent(key)).then(function (r) { return r.json(); });
        p.then(function (d) { if (key === wxSelected) renderWxDetail(st, d); }).catch(function () {});
    }

    // Readings -> per clock hour: the last 24 h (outer ring) and the 7 days before, newest outside.
    function wxHours(readings, now) {
        var nowT = new Date(now).getTime(), day0 = new Date(nowT); day0.setHours(0, 0, 0, 0);
        var hours = [];
        for (var h = 0; h < 24; h++) hours.push({h: h, t: [], hum: [], days: [[], [], [], [], [], [], []], all: []});
        readings.forEach(function (r) {
            if (r.temperature == null && r.humidity == null) return;
            var dt = new Date(r.ts), age = nowT - dt.getTime(), o = hours[dt.getHours()];
            if (r.temperature != null) o.all.push(r.temperature);
            if (age <= 864e5) { if (r.temperature != null) o.t.push(r.temperature); if (r.humidity != null) o.hum.push(r.humidity); return; }
            var back = Math.floor(age / 864e5) - 1;   // 0 = the day before the last 24 h
            if (back < 7 && r.temperature != null) o.days[back].push(r.temperature);
        });
        var avg = function (a) { return a.length ? a.reduce(function (x, y) { return x + y; }, 0) / a.length : null; };
        hours.forEach(function (o) {
            o.temp = avg(o.t); o.humidity = avg(o.hum); o.dayT = o.days.map(avg);
            o.avg7 = avg(o.all); o.lo = o.all.length ? Math.min.apply(null, o.all) : null; o.hi = o.all.length ? Math.max.apply(null, o.all) : null;
        });
        return hours;
    }

    function wxChart(vals, opts) {
        // vals: [[time ms, value]], drawn from opts.t0 to opts.t1; a gap over opts.gap ms breaks the line.
        var W = 600, H = 120, pts = vals.filter(function (p) { return p[1] != null; });
        if (pts.length < 2) return '<div class="wx-empty">Not enough readings yet</div>';
        var ys = pts.map(function (p) { return p[1]; });
        var lo = Math.floor(Math.min.apply(null, ys) - 1), hi = Math.ceil(Math.max.apply(null, ys) + 1);
        if (hi - lo < (opts.minSpan || 4)) { var m = (hi + lo) / 2; lo = Math.floor(m - (opts.minSpan || 4) / 2); hi = Math.ceil(m + (opts.minSpan || 4) / 2); }
        var x = function (t) { return ((t - opts.t0) / (opts.t1 - opts.t0) * W).toFixed(1); };
        var y = function (v) { return (H - 8 - (v - lo) / (hi - lo) * (H - 16)).toFixed(1); };
        var d = '', dots = '';
        pts.forEach(function (p, i) {
            var joinPrev = i > 0 && p[0] - pts[i - 1][0] <= opts.gap, joinNext = i < pts.length - 1 && pts[i + 1][0] - p[0] <= opts.gap;
            d += (joinPrev ? ' L' : ' M') + x(p[0]) + ' ' + y(p[1]);
            if (!joinPrev && !joinNext) dots += '<line x1="' + x(p[0]) + '" x2="' + x(p[0]) + '" y1="' + y(p[1]) + '" y2="' + y(p[1]) + '" stroke="' + opts.color + '" stroke-width="5" stroke-linecap="round" vector-effect="non-scaling-stroke"/>';
        });
        var mean = ys.reduce(function (a, b) { return a + b; }, 0) / ys.length, last = pts[pts.length - 1];
        var bands = '', track = wxCss('--ui-track') || wxCss('--bg-tertiary'), n = opts.bands || 6;
        for (var b = 0; b < n; b++) bands += '<rect x="' + (b * W / n + 3) + '" y="0" width="' + (W / n - 6) + '" height="' + H + '" fill="' + track + '" opacity=".55"/>';
        var zero = opts.zero && lo < 0 && hi > 0 ? '<line x1="0" x2="' + W + '" y1="' + y(0) + '" y2="' + y(0) + '" stroke="' + wxCss('--k5') + '" stroke-width="1" opacity=".5" vector-effect="non-scaling-stroke"/>' : '';
        return '<div class="ttl"><span>' + opts.title + '</span><span><i style="background:' + opts.color + '"></i>now ' + opts.fmt(last[1]) +
            ' &nbsp; <i style="background:' + wxCss('--text-muted') + '"></i>avg ' + opts.fmt(mean) + ' &nbsp; ' + opts.fmt(Math.min.apply(null, ys)) + ' – ' + opts.fmt(Math.max.apply(null, ys)) + '</span></div>' +
            '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">' + bands + zero +
            '<line x1="0" x2="' + W + '" y1="' + y(mean) + '" y2="' + y(mean) + '" stroke="' + wxCss('--text-secondary') + '" stroke-dasharray="2 5" stroke-width="1.2" vector-effect="non-scaling-stroke"/>' +
            '<path d="' + d + '" fill="none" stroke="' + opts.color + '" stroke-width="1.6" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>' + dots +
            '<line x1="' + x(last[0]) + '" x2="' + x(last[0]) + '" y1="' + y(last[1]) + '" y2="' + y(last[1]) + '" stroke="' + opts.color + '" stroke-width="7" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>' +
            '<div class="ticks"><span>' + opts.left + '</span><span>' + opts.right + '</span></div>';
    }

    function renderWxDetail(st, data) {
        var box = document.getElementById('wx-detail'), readings = data.readings || [], nowIso = data.now || new Date().toISOString();
        var nowD = new Date(nowIso), NOW = nowD.getHours(), MIN = nowD.getMinutes(), hours = wxHours(readings, nowIso);
        var v = st.values || {}, hasT = readings.some(function (r) { return r.temperature != null; }), hasH = readings.some(function (r) { return r.humidity != null; });
        var nowT = nowD.getTime(), day = readings.filter(function (r) { return nowT - new Date(r.ts).getTime() <= 864e5; });
        var tDay = day.map(function (r) { return r.temperature; }).filter(function (t) { return t != null; });
        var tAll = readings.map(function (r) { return r.temperature; }).filter(function (t) { return t != null; });
        var avg = function (a) { return a.length ? a.reduce(function (x, y) { return x + y; }, 0) / a.length : null; };
        var mn = function (a) { return a.length ? Math.min.apply(null, a) : null; }, mx = function (a) { return a.length ? Math.max.apply(null, a) : null; };
        var daysHeard = {};
        readings.forEach(function (r) { daysHeard[r.ts.slice(0, 10)] = 1; });
        var kv = function (k, val, cls) { return '<div class="wx-kv"><span>' + k + '</span><span' + (cls ? ' class="' + cls + '"' : '') + '>' + val + '</span></div>'; };
        var nowRows = '';
        if (v.temperature != null) nowRows += kv('Temperature', wxT(v.temperature));
        if (v.humidity != null) nowRows += kv('Humidity', Math.round(v.humidity) + ' %');
        if (v.moisture != null) nowRows += kv('Soil moisture', Math.round(v.moisture) + ' %');
        if (v.wind != null) nowRows += kv('Wind', v.wind.toFixed(1) + (v.gust != null ? ' / ' + v.gust.toFixed(1) : '') + ' km/h');
        if (v.wind_dir != null) nowRows += kv('Direction', Math.round(v.wind_dir) + '°');
        if (v.rain != null) nowRows += kv('Rain total', v.rain.toFixed(1) + ' mm');
        if (v.pressure != null) nowRows += kv('Pressure', Math.round(v.pressure) + ' hPa');
        if (v.battery_ok != null) nowRows += kv('Battery', v.battery_ok ? 'ok' : '<b style="color:var(--accent-red)">low</b>');
        nowRows += kv('Signal', st.rssi != null ? Number(st.rssi).toFixed(1) + ' dB' : '–') + kv('Last heard', escapeHtml(wxAgo(st.last_seen)));
        box.innerHTML =
            '<div class="wx-dhead"><div class="t">' + escapeHtml(wxName(st)) + '<span>' + escapeHtml(wxSub(st)) + '</span>' +
            (Date.now() - new Date(st.last_seen).getTime() > 3 * 3600e3 ? '<span class="wx-silent">silent since ' + escapeHtml(new Date(st.last_seen).toLocaleString([], {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'})) +
                (v.battery_ok === 0 ? ' &middot; battery low, change it' : '') + '</span>' : '') + '</div>' +
            '<a href="/#device=' + encodeURIComponent(st.key) + '">Device details &rarr;</a></div>' +
            '<div class="wx-grid">' +
            (hasT ? '<div><div class="wx-ring"><svg viewBox="0 0 320 320" role="img" aria-label="Temperature by hour, last 24 h and the 7 days before"></svg>' +
                '<div class="wx-center"><div><div class="v"></div><div class="l"></div></div></div></div></div>' : '<div class="wx-empty">No temperature from this sensor.</div>') +
            '<div><div class="wx-cards">' +
            '<div class="wx-c" style="--kc:var(--k1)"><div class="cap">Now</div>' + nowRows + '</div>' +
            '<div class="wx-c" style="--kc:var(--k3)"><div class="cap wx-hcap"></div><div class="wx-hour"></div></div>' +
            '<div class="wx-c" style="--kc:var(--k2)"><div class="cap">Last 24 h</div>' + kv('Lowest', wxT(mn(tDay))) + kv('Highest', wxT(mx(tDay))) + kv('Average', wxT(avg(tDay))) +
                (hasH ? kv('Humidity', st.h_min != null ? Math.round(st.h_min) + '–' + Math.round(st.h_max) + ' %' : '–') : '') + kv('Readings', day.length) + '</div>' +
            '<div class="wx-c" style="--kc:var(--k4)"><div class="cap">7 days</div>' + kv('Lowest', wxT(mn(tAll))) + kv('Highest', wxT(mx(tAll))) + kv('Average', wxT(avg(tAll))) +
                kv('Days heard', Object.keys(daysHeard).length) + kv('First heard', escapeHtml(new Date(st.first_seen).toLocaleDateString([], {month: 'short', day: 'numeric'}))) + '</div>' +
            '</div></div></div>' +
            '<div class="wx-charts"></div>' +
            (hasT ? '<div class="wx-legend"><span><i style="background:linear-gradient(90deg,' + WX_STOPS.map(function (s) { return wxColor(s[0]); }).join(',') + ')"></i>-20° &rarr; 28°</span>' +
                '<span>outer ring: last 24 h &middot; inner rings: the 7 days before</span><span>hover an hour &middot; click to lock</span></div>' : '');

        // Charts: temperature and humidity 24 h, temperature 7 days.
        var series = function (key, since) { return readings.filter(function (r) { return nowT - new Date(r.ts).getTime() <= since; }).map(function (r) { return [new Date(r.ts).getTime(), r[key]]; }); };
        var fmtT = function (t) { return wxT(t); }, fmtP = function (h) { return Math.round(h) + ' %'; };
        var charts = '', recent = day.length >= 2;
        if (hasT && recent) charts += '<div class="wx-ch">' + wxChart(series('temperature', 864e5), {title: 'Temperature · 24 h', t0: nowT - 864e5, t1: nowT, gap: 1800e3, color: wxColor(v.temperature), fmt: fmtT, left: '24 h ago', right: 'now', zero: true}) + '</div>';
        if (!recent) {}
        else if (hasH) charts += '<div class="wx-ch">' + wxChart(series('humidity', 864e5), {title: 'Humidity · 24 h', t0: nowT - 864e5, t1: nowT, gap: 1800e3, color: wxCss('--k5'), fmt: fmtP, left: '24 h ago', right: 'now', minSpan: 10}) + '</div>';
        else if (readings.some(function (r) { return r.moisture != null; })) charts += '<div class="wx-ch">' + wxChart(series('moisture', 864e5), {title: 'Soil moisture · 24 h', t0: nowT - 864e5, t1: nowT, gap: 1800e3, color: wxCss('--k2'), fmt: fmtP, left: '24 h ago', right: 'now', minSpan: 10}) + '</div>';
        if (hasT) {
            var wk = function (d) { return new Date(d).toLocaleDateString([], {weekday: 'short', day: 'numeric'}); };
            var hourly = {}, hourlyPts = [];
            series('temperature', 7 * 864e5).forEach(function (p) { if (p[1] == null) return; var k = Math.floor(p[0] / 3600e3); (hourly[k] = hourly[k] || []).push(p[1]); });
            Object.keys(hourly).sort(function (a, b) { return a - b; }).forEach(function (k) { hourlyPts.push([(+k + 0.5) * 3600e3, avg(hourly[k])]); });
            charts += '<div class="wx-ch wide">' + wxChart(hourlyPts, {title: 'Temperature · 7 days, hourly', t0: nowT - 7 * 864e5, t1: nowT, gap: 3 * 3600e3, color: wxColor(avg(tAll)), fmt: fmtT, left: wk(nowT - 7 * 864e5), right: 'now', bands: 7, zero: true}) + '</div>';
        }
        box.querySelector('.wx-charts').innerHTML = charts;
        if (!hasT) { box.querySelector('.wx-hcap').parentNode.remove(); return; }

        // The ring: same geometry as the device's day ring in Device details.
        var svg = box.querySelector('.wx-ring svg'), C = 160, R0 = 108, R1 = 146;
        function pt(a, r) { return [C + r * Math.cos(a), C + r * Math.sin(a)]; }
        function ang(h) { return (h / 24) * 2 * Math.PI - Math.PI / 2; }
        function seg(h, r0, r1, extra) { var a0 = ang(h) + .022, a1 = ang(h + 1) - .022, p0 = pt(a0, r0), p1 = pt(a1, r0), p2 = pt(a1, r1), p3 = pt(a0, r1);
            return '<path ' + extra + ' d="M' + p0 + ' A' + r0 + ' ' + r0 + ' 0 0 1 ' + p1 + ' L' + p2 + ' A' + r1 + ' ' + r1 + ' 0 0 0 ' + p3 + ' Z"/>'; }
        function draw(active) {
            var track = wxCss('--ui-track') || wxCss('--bg-tertiary'), faint = wxCss('--text-muted'), acc = wxCss('--ui-accent'), out = '';
            hours.forEach(function (o) {
                var on = active == null || active === o.h;
                out += seg(o.h, R0, R1, 'fill="' + track + '" opacity=".6"');
                if (o.temp != null) out += seg(o.h, R0, R1, 'fill="' + wxColor(o.temp) + '" opacity="' + (on ? .9 : .3) + '"');
                o.dayT.forEach(function (t, w) { var r0 = 96 - w * 8;
                    out += seg(o.h, r0, r0 + 5, 'fill="' + track + '" opacity=".45"');
                    if (t != null) out += seg(o.h, r0, r0 + 5, 'fill="' + wxColor(t) + '" opacity="' + (on ? .85 : .25) + '"'); });
                if (active === o.h) out += seg(o.h, 40, R1 + 4, 'fill="none" stroke="' + acc + '" stroke-width="1.5"');
            });
            for (var h = 0; h < 24; h += 3) { var t = pt(ang(h), R1 + 12); out += '<text x="' + t[0] + '" y="' + (t[1] + 4) + '" text-anchor="middle" font-size="10" fill="' + faint + '" font-family="ui-monospace,monospace">' + wxHh(h) + '</text>'; }
            var na = ang(NOW + MIN / 60), n0 = pt(na, 40), n1 = pt(na, R1 + 3);
            out += '<line x1="' + n0[0] + '" y1="' + n0[1] + '" x2="' + n1[0] + '" y2="' + n1[1] + '" stroke="' + wxCss('--k3') + '" stroke-width="2.5"/>';
            hours.forEach(function (o) { out += seg(o.h, 38, R1 + 16, 'fill="transparent" class="wx-hit" data-h="' + o.h + '" tabindex="0" role="button" aria-label="' + wxHh(o.h) + ':00" style="cursor:pointer;outline:none"'); });
            svg.innerHTML = out;
            svg.querySelectorAll('.wx-hit').forEach(function (el) { var hr = +el.getAttribute('data-h');
                el.addEventListener('mouseenter', function () { if (wxPinned == null) show(hr); });
                el.addEventListener('focus', function () { show(hr); });
                el.addEventListener('click', function (e) { e.stopPropagation(); wxPinned = wxPinned === hr ? null : hr; show(wxPinned); }); });
        }
        function show(h) {
            var o = hours[h == null ? NOW : h];
            var big = h == null ? v.temperature : o.temp;
            box.querySelector('.wx-center .v').textContent = wxT(big);
            box.querySelector('.wx-center .v').style.color = wxColor(big);
            var fresh = Date.now() - new Date(st.last_seen).getTime() < 3600e3;
            box.querySelector('.wx-center .l').textContent = h == null ? (fresh ? 'now' : wxAgo(st.last_seen)) + (v.humidity != null ? ' · ' + Math.round(v.humidity) + ' %' : '')
                : wxHh(o.h) + '–' + wxHh((o.h + 1) % 24) + (o.humidity != null ? ' · ' + Math.round(o.humidity) + ' %' : '');
            box.querySelector('.wx-hcap').textContent = wxHh(o.h) + ':00–' + wxHh((o.h + 1) % 24) + ':00' + (h == null ? ' (now)' : wxPinned != null ? ' · locked' : '');
            box.querySelector('.wx-hour').innerHTML = kv('Last 24 h', wxT(o.temp)) + kv('7-day average', wxT(o.avg7)) +
                kv('7-day range', o.lo != null ? wxT(o.lo) + ' – ' + wxT(o.hi) : '–') + (o.humidity != null ? kv('Humidity', Math.round(o.humidity) + ' %') : '') +
                kv('Days with data', o.dayT.filter(function (t) { return t != null; }).length + (o.temp != null ? 1 : 0) + '/8');
            draw(h);
        }
        svg.addEventListener('mouseleave', function () { if (wxPinned == null) show(null); });
        box.querySelector('.wx-grid').addEventListener('click', function () { if (wxPinned != null) { wxPinned = null; show(null); } });
        show(wxPinned);
    }
    loadStations();
    setInterval(loadStations, 60000);

    // ---------- RF day ring: everything heard, around the clock ----------
    var RD_CATS = [
        {k: 'car', label: 'Cars', unit: 'passes', col: '--k4'},
        {k: 'remote', label: 'Remotes', unit: 'presses', col: '--k3'},
        {k: 'weather', label: 'Weather', unit: 'stations', col: '--k2'},
        {k: 'other', label: 'Other', unit: 'devices', col: '--k6'}
    ];
    // rdFocus: the kind picked in the boxes above the panel (null = all).
    // The ring then lights up that kind, and the panel lists all of it.
    var rdData = null, rdPinned = null, rdFocus = null, rdShown, rdShow = function () {};
    function rdCol(k) { var c = RD_CATS.filter(function (x) { return x.k === k; })[0]; return wxCss(c.col) || '#888'; }
    function rdTime(iso) { var d = new Date(iso); return wxHh(d.getHours()) + ':' + wxHh(d.getMinutes()); }

    function rdDemo() {
        var now = new Date(), nowT = now.getTime(), hours = [], week = [], passes = [], presses = [];
        var rnd = (function (s) { return function () { s = (s * 16807) % 2147483647; return s / 2147483647; }; })(42);
        var busy = function (h) { return Math.max(0, Math.sin((h - 5) / 24 * 2 * Math.PI) + (h === 7 || h === 8 || h === 16 || h === 17 ? 0.9 : 0)); };
        for (var h = 0; h < 24; h++) hours.push({car: 0, remote: 0, weather: 12, other: Math.round(rnd() * 3), devices: 0});
        var models = ['Toyota', 'Renault', 'Hyundai-VDO', 'Citroen', 'Ford', 'Schrader'];
        for (var i = 0; i < 46; i++) {
            var t = nowT - rnd() * 864e5, hh = new Date(t).getHours();
            if (rnd() > busy(hh) * 0.8 + 0.08) continue;
            var reg = rnd() < 0.35;
            passes.push({start: new Date(t).toISOString(), model: models[Math.floor(rnd() * models.length)], sensors: 1 + Math.floor(rnd() * 4), regular: reg, days: reg ? 2 + Math.floor(rnd() * 12) : 1, car: 'c' + i});
            hours[hh].car++;
        }
        [[7.2, 'ON'], [7.3, 'OFF'], [16.9, 'ON'], [22.4, 'OFF'], [12.1, 'button=1'], [18.6, 'ring']].forEach(function (p, i) {
            var d = new Date(now); d.setHours(Math.floor(p[0]), Math.round((p[0] % 1) * 60), 0, 0); if (d > now) d = new Date(d.getTime() - 864e5);
            presses.push({ts: d.toISOString(), model: i === 5 ? 'Doorbell' : 'Nexa-Security', info: p[1], id: i === 5 ? '771' : '1224'});
            hours[d.getHours()].remote++;
        });
        for (var w = 0; w < 7; w++) { var row = []; for (var h2 = 0; h2 < 24; h2++) row.push({car: Math.round(busy(h2) * 3 * rnd()), remote: rnd() < 0.08 ? 1 : 0, other: rnd() < 0.2 ? 1 : 0}); week.push(row); }
        return {now: now.toISOString(), hours: hours, week: week, passes: passes, presses: presses,
            totals: {car: passes.length, remote: presses.length, weather: 3, other: 4},
            regulars: [{model: 'Toyota', days: 12, passes: 23, sensors: ['a1', 'a2', 'a3', 'a4'], usual_hour: 7, last: new Date(nowT - 5400e3).toISOString()},
                {model: 'Renault', days: 6, passes: 9, sensors: ['b1', 'b2'], usual_hour: 16, last: new Date(nowT - 4 * 3600e3).toISOString()},
                {model: 'Ford', days: 3, passes: 3, sensors: ['c1'], usual_hour: 12, last: new Date(nowT - 30 * 3600e3).toISOString()}],
            other: [{model: 'Efergy-e2CT', id: '0', minutes_24h: 1310, hours: 24, last: new Date(nowT - 40e3).toISOString()},
                {model: 'Interlogix-Security', id: '806080', minutes_24h: 3, hours: 2, last: new Date(nowT - 3 * 3600e3).toISOString()},
                {model: 'Generic-Remote', id: '4417', minutes_24h: 1, hours: 1, last: new Date(nowT - 9 * 3600e3).toISOString()},
                {model: 'Ambient-Weather', id: '96', minutes_24h: 2, hours: 1, last: new Date(nowT - 14 * 3600e3).toISOString()}],
            remotes: [{id: '771', model: 'Doorbell', info: 'ring', presses_24h: 1, last: presses[5].ts}, {id: '1224', model: 'Nexa-Security', info: 'OFF', presses_24h: 5, last: presses[3].ts}]};
    }

    function loadRfDay() {
        var p = WX_DEMO ? Promise.resolve(rdDemo()) : fetch('/api/rf-day').then(function (r) { return r.json(); });
        p.then(function (d) {
            rdData = d;
            var any = d.hours.some(function (o) { return o.car || o.remote || o.weather || o.other; });
            document.getElementById('rd-card').hidden = !any;
            if (any) renderRfDay();
        }).catch(function () {});
    }

    function renderRfDay() {
        var d = rdData, box = document.getElementById('rd-card');
        var nowD = new Date(d.now), NOW = nowD.getHours(), MIN = nowD.getMinutes();
        box.querySelector('.rd-chips').innerHTML = RD_CATS.map(function (c) {
            return '<button type="button" class="rd-chip' + (rdFocus === c.k ? ' on' : rdFocus ? ' dim' : '') + '" data-cat="' + c.k + '" aria-pressed="' + (rdFocus === c.k) + '" title="' + (rdFocus === c.k ? 'Back to all' : 'Show more about ' + c.label.toLowerCase()) + '" style="--cc:' + rdCol(c.k) + '">' +
                '<b>' + (d.totals[c.k] || 0) + '</b><span>' + c.label + '</span><i>' + c.unit + ' 24 h</i></button>';
        }).join('');
        var svg = box.querySelector('.rd-ring svg'), C = 180;
        function pt(a, r) { return [(C + r * Math.cos(a)).toFixed(1), (C + r * Math.sin(a)).toFixed(1)]; }
        function ang(h) { return (h / 24) * 2 * Math.PI - Math.PI / 2; }
        function seg(h0, h1, r0, r1, extra) { var a0 = ang(h0), a1 = ang(h1), p0 = pt(a0, r0), p1 = pt(a1, r0), p2 = pt(a1, r1), p3 = pt(a0, r1);
            return '<path ' + extra + ' d="M' + p0 + ' A' + r0 + ' ' + r0 + ' 0 0 1 ' + p1 + ' L' + p2 + ' A' + r1 + ' ' + r1 + ' 0 0 0 ' + p3 + ' Z"/>'; }
        var shown = RD_CATS;
        var lit = function (k) { return !rdFocus || rdFocus === k; };
        var weekKinds = rdFocus && rdFocus !== 'weather' ? [rdFocus] : ['car', 'remote', 'other'];
        var weight = function (o, k) { return Math.log(1 + (o[k] || 0)); };
        // A full bar means 20 or more in that hour, so one lone press stays small.
        var maxStack = Math.max.apply(null, d.hours.map(function (o) { return shown.reduce(function (s, c) { return s + weight(o, c.k); }, 0); }).concat([Math.log(21)]));
        var weekMax = 1;
        var weekTot = function (o) { return weekKinds.reduce(function (s, k) { return s + o[k]; }, 0); };
        d.week.forEach(function (row) { row.forEach(function (o) { weekMax = Math.max(weekMax, weekTot(o)); }); });

        function draw(active) {
            var track = wxCss('--ui-track') || wxCss('--bg-tertiary'), faint = wxCss('--text-muted'), acc = wxCss('--ui-accent'), out = '';
            // minute dial: 120 fine ticks, longer every hour
            for (var m = 0; m < 120; m++) { var a = m / 120 * 2 * Math.PI - Math.PI / 2, big = m % 5 === 0, q0 = pt(a, big ? 124 : 126), q1 = pt(a, 129);
                out += '<line x1="' + q0[0] + '" y1="' + q0[1] + '" x2="' + q1[0] + '" y2="' + q1[1] + '" stroke="' + faint + '" stroke-width="' + (big ? 1.2 : .6) + '" opacity="' + (big ? .7 : .35) + '"/>'; }
            d.hours.forEach(function (o, h) {
                var on = active == null || active === h, r = 132, pad = 0.06;
                out += seg(h + pad, h + 1 - pad, 132, 174, 'fill="' + track + '" opacity=".35"');
                shown.forEach(function (c) { var len = weight(o, c.k) / maxStack * 42;
                    if (len > 0.3) { out += seg(h + pad, h + 1 - pad, r, r + len, 'fill="' + rdCol(c.k) + '" opacity="' + (!lit(c.k) ? .1 : on ? .92 : .25) + '"'); r += len + 0.8; } });
                d.week.forEach(function (row, w) { var o2 = row[h], tot = rdFocus === 'weather' ? 0 : weekTot(o2), r0 = 86 - w * 7;
                    out += seg(h + .04, h + .96, r0, r0 + 4.5, 'fill="' + track + '" opacity=".5"');
                    if (tot) { var dom = weekKinds.slice().sort(function (a, b) { return o2[b] - o2[a]; })[0];
                        out += seg(h + .04, h + .96, r0, r0 + 4.5, 'fill="' + rdCol(dom) + '" opacity="' + ((on ? .3 : .1) + (on ? .7 : .2) * Math.sqrt(tot / weekMax)) + '"'); } });
                if (active === h) out += seg(h, h + 1, 36, 178, 'fill="none" stroke="' + acc + '" stroke-width="1.4"');
            });
            // car passes: dots in orbit at their minute; a car that comes back is filled
            if (lit('car')) {
                var lastA = -9, lane = 0;
                d.passes.slice().sort(function (a, b) { return new Date(a.start) - new Date(b.start); }).forEach(function (p) {
                    var t = new Date(p.start), a = ang(t.getHours() + t.getMinutes() / 60);
                    lane = a - lastA < 0.07 ? (lane + 1) % 3 : 0; lastA = a;
                    var c = pt(a, 116 - lane * 6), col = rdCol('car'), on = active == null || active === t.getHours();
                    out += '<circle cx="' + c[0] + '" cy="' + c[1] + '" r="' + (p.regular ? 3 : 2.6) + '" fill="' + (p.regular ? col : 'none') + '" stroke="' + col + '" stroke-width="1.3" opacity="' + (on ? 1 : .25) + '"/>';
                });
            }
            // remote presses: short spokes at their minute
            if (lit('remote')) d.presses.forEach(function (p) {
                var t = new Date(p.ts), a = ang(t.getHours() + t.getMinutes() / 60), q0 = pt(a, 94), q1 = pt(a, 104), on = active == null || active === t.getHours();
                out += '<line x1="' + q0[0] + '" y1="' + q0[1] + '" x2="' + q1[0] + '" y2="' + q1[1] + '" stroke="' + rdCol('remote') + '" stroke-width="2.4" stroke-linecap="square" opacity="' + (on ? 1 : .25) + '"/>';
            });
            for (var hh = 0; hh < 24; hh += 3) { var tp = pt(ang(hh), 188); out += '<text x="' + tp[0] + '" y="' + (Number(tp[1]) + 4) + '" text-anchor="middle" font-size="10" fill="' + faint + '" font-family="ui-monospace,monospace">' + wxHh(hh) + '</text>'; }
            var na = ang(NOW + MIN / 60), n0 = pt(na, 36), n1 = pt(na, 178);
            out += '<line x1="' + n0[0] + '" y1="' + n0[1] + '" x2="' + n1[0] + '" y2="' + n1[1] + '" stroke="' + wxCss('--k3') + '" stroke-width="2.2"/>' +
                '<rect class="rd-now" x="' + (Number(n1[0]) - 3.5) + '" y="' + (Number(n1[1]) - 3.5) + '" width="7" height="7" fill="' + wxCss('--k3') + '"/>';
            // Only the picture is redrawn; the hover targets stay, so the
            // pointer never lands on a fresh element and re-triggers itself.
            var vis = svg.querySelector('.rd-vis');
            if (!vis) {
                var hits = '';
                for (var hit = 0; hit < 24; hit++) hits += seg(hit, hit + 1, 34, 186, 'fill="transparent" class="rd-hit" data-h="' + hit + '" tabindex="0" role="button" aria-label="' + wxHh(hit) + ':00" style="cursor:pointer;outline:none"');
                svg.innerHTML = '<g class="rd-vis"></g><g>' + hits + '</g>';
                vis = svg.querySelector('.rd-vis');
                svg.querySelectorAll('.rd-hit').forEach(function (el) { var hr = +el.getAttribute('data-h');
                    el.addEventListener('mouseenter', function () { if (rdPinned == null && rdShown !== hr) rdShow(hr); });
                    el.addEventListener('focus', function () { rdShow(hr); });
                    el.addEventListener('click', function (e) { e.stopPropagation(); rdPinned = rdPinned === hr ? null : hr; rdShow(rdPinned); }); });
                svg.addEventListener('mouseleave', function () { if (rdPinned == null) rdShow(null); });
            }
            vis.innerHTML = out;
        }
        function show(h) {
            rdShown = h;
            var big = box.querySelector('.rd-center .v'), lbl = box.querySelector('.rd-center .l'), panel = box.querySelector('.rd-hour');
            var fk = rdFocus || 'car', fc = RD_CATS.filter(function (c) { return c.k === fk; })[0];
            var word = {car: 'cars', remote: 'presses', weather: 'readings', other: 'heard'}[fk];
            big.style.color = rdCol(fk);
            if (h == null) {
                big.textContent = d.totals[fk] || 0;
                lbl.textContent = (fk === 'weather' ? 'stations' : fk === 'other' ? 'devices' : word) + '\n24 h';
            } else {
                big.textContent = d.hours[h][fk] || 0;
                lbl.textContent = word + '\n' + wxHh(h) + '–' + wxHh((h + 1) % 24);
            }
            if (rdFocus) { renderFocus(h); draw(h); return; }
            var hr = h == null ? NOW : h, o3 = d.hours[hr];
            var ev = [];
            d.passes.forEach(function (p) { if (new Date(p.start).getHours() === hr) ev.push([p.start, 'car', escapeHtml(p.model), p.regular ? 'back · ' + p.days + ' days' : 'new', p.sensors + (p.sensors === 1 ? ' tyre' : ' tyres')]); });
            d.presses.forEach(function (p) { if (new Date(p.ts).getHours() === hr) ev.push([p.ts, 'remote', escapeHtml(p.model), escapeHtml(p.info || 'pressed'), 'id ' + escapeHtml(p.id)]); });
            ev.sort(function (a, b) { return new Date(b[0]) - new Date(a[0]); });
            panel.innerHTML = '<div class="cap">' + wxHh(hr) + ':00–' + wxHh((hr + 1) % 24) + ':00' + (h == null ? ' (now)' : rdPinned != null ? ' · locked' : '') + '</div>' +
                '<div class="rd-counts">' + RD_CATS.map(function (c) { return '<span style="--cc:' + rdCol(c.k) + '"><i></i>' + (o3[c.k] || 0) + ' ' + c.label.toLowerCase() + '</span>'; }).join('') + '</div>' +
                (ev.length ? '<div class="rd-events">' + ev.slice(0, 8).map(function (e) {
                    return '<div class="rd-ev" style="--cc:' + rdCol(e[1]) + '"><span class="tm">' + rdTime(e[0]) + '</span><span class="nm">' + e[2] + '</span><span class="tg">' + e[3] + '</span><span class="dt">' + e[4] + '</span></div>';
                }).join('') + (ev.length > 8 ? '<div class="wx-empty">+ ' + (ev.length - 8) + ' more</div>' : '') + '</div>' : '<div class="wx-empty">No cars or remote presses this hour.</div>');
            draw(h);
        }
        var side = box.querySelector('.rd-side');
        side.classList.toggle('focus', !!rdFocus);
        // The full list for the kind in focus; a hovered or locked hour narrows it.
        function renderFocus(h) {
            var inHour = function (iso) { return h == null || new Date(iso).getHours() === h; };
            var when = h == null ? 'last 24 h' : wxHh(h) + ':00–' + wxHh((h + 1) % 24) + ':00' + (rdPinned != null ? ' · locked' : '');
            var row = function (k, tm, nm, tg, dt) { return '<div class="rd-ev" style="--cc:' + rdCol(k) + '"><span class="tm">' + tm + '</span><span class="nm">' + nm + '</span><span class="tg">' + tg + '</span><span class="dt">' + dt + '</span></div>'; };
            var stat = function (v, l) { return '<div class="rd-stat"><b>' + v + '</b><span>' + l + '</span></div>'; };
            var busiest = function (k) { var b = 0; d.hours.forEach(function (o, i) { if (o[k] > d.hours[b][k]) b = i; }); return d.hours[b][k] ? wxHh(b) + ':00' : '–'; };
            var html = '', list = '';
            if (rdFocus === 'car') {
                var ps = d.passes.filter(function (p) { return inHour(p.start); }).sort(function (a, b) { return new Date(b.start) - new Date(a.start); });
                var back = ps.filter(function (p) { return p.regular; }).length;
                html = '<div class="rd-stats">' + stat(ps.length, 'passes') + stat(ps.length - back, 'new cars') + stat(back, 'come back') + stat(busiest('car'), 'busiest hour') + '</div>';
                list = ps.map(function (p) { return row('car', rdTime(p.start), escapeHtml(p.model), p.regular ? 'back · ' + p.days + ' days' : 'new', p.sensors + (p.sensors === 1 ? ' tyre' : ' tyres')); }).join('');
                if (d.regulars.length) list += '<div class="cap rd-sub">Cars that come back</div>' + d.regulars.map(function (c) {
                    return row('car', c.usual_hour != null ? '~' + wxHh(c.usual_hour) + ':00' : '', escapeHtml(c.model), c.days + ' days · ' + c.passes + '×', escapeHtml(wxAgo(c.last))); }).join('');
            } else if (rdFocus === 'remote') {
                var pr = d.presses.filter(function (p) { return inHour(p.ts); }).sort(function (a, b) { return new Date(b.ts) - new Date(a.ts); });
                html = '<div class="rd-stats">' + stat(pr.length, 'presses') + stat(new Set(pr.map(function (p) { return p.id; })).size, 'remotes') + stat(busiest('remote'), 'busiest hour') + stat(d.remotes.length, 'known, 30 days') + '</div>';
                list = pr.map(function (p) { return row('remote', rdTime(p.ts), escapeHtml(p.model), escapeHtml(p.info || 'pressed'), 'id ' + escapeHtml(p.id)); }).join('');
                if (d.remotes.length) list += '<div class="cap rd-sub">All remotes and buttons</div>' + d.remotes.map(function (r) {
                    return row('remote', rdTime(r.last), escapeHtml(r.model) + ' <i>id ' + escapeHtml(r.id) + '</i>', escapeHtml(r.info || 'pressed'), escapeHtml(wxAgo(r.last)) + ' · ' + r.presses_24h + '× 24 h'); }).join('');
            } else if (rdFocus === 'weather') {
                var temps = wxStations.map(function (st) { return (st.values || {}).temperature; }).filter(function (t) { return t != null; });
                html = '<div class="rd-stats">' + stat(wxStations.length, 'stations, 7 days') + stat(d.totals.weather || 0, 'heard 24 h') +
                    stat(temps.length ? wxT(Math.min.apply(null, temps)) : '–', 'coldest now') + stat(temps.length ? wxT(Math.max.apply(null, temps)) : '–', 'warmest now') + '</div>';
                list = wxStations.map(function (st) { var v = st.values || {};
                    return '<button type="button" class="rd-ev rd-go" data-key="' + escapeHtml(st.key) + '" style="--cc:' + wxColor(v.temperature) + '"><span class="tm">' + wxT(v.temperature) + '</span><span class="nm">' + escapeHtml(wxName(st)) + '</span>' +
                        '<span class="tg">' + (v.humidity != null ? Math.round(v.humidity) + ' %' : v.moisture != null ? 'soil ' + Math.round(v.moisture) + ' %' : '') + (v.battery_ok === 0 ? ' · battery low' : '') + '</span><span class="dt">' + escapeHtml(wxAgo(st.last_seen)) + '</span></button>'; }).join('');
            } else {
                var ot = (d.other || []).filter(function (o) { return h == null || new Date(o.last).getHours() === h || o.hours > 1; });
                html = '<div class="rd-stats">' + stat(d.totals.other || 0, 'devices') + stat(busiest('other'), 'busiest hour') + '</div>';
                list = ot.map(function (o) { return row('other', rdTime(o.last), escapeHtml(o.model) + ' <i>id ' + escapeHtml(o.id) + '</i>', o.hours + (o.hours === 1 ? ' hour' : ' hours'), o.minutes_24h + ' min heard'); }).join('');
            }
            side.innerHTML = '<div class="rd-focus" style="--kc:' + rdCol(rdFocus) + '"><div class="cap">' + RD_CATS.filter(function (c) { return c.k === rdFocus; })[0].label + ' · ' + when +
                '<button type="button" class="rd-back">all kinds &times;</button></div>' + html +
                '<div class="rd-list">' + (list || '<div class="wx-empty">Nothing ' + (h == null ? 'in the last 24 h.' : 'this hour.') + '</div>') + '</div></div>';
        }
        if (rdFocus) { rdShow = show; show(rdPinned); return; }
        if (!side.querySelector('.rd-hour')) side.innerHTML = '<div class="rd-hour"></div><div class="rd-regulars"></div><div class="rd-remotes"></div>';
        box.querySelector('.rd-regulars').innerHTML = '<div class="cap">Cars that come back</div>' + (d.regulars.length ? d.regulars.slice(0, 6).map(function (c) {
            return '<div class="rd-ev" style="--cc:' + rdCol('car') + '"><span class="tm">' + (c.usual_hour != null ? '~' + wxHh(c.usual_hour) + ':00' : '') + '</span><span class="nm">' + escapeHtml(c.model) + '</span>' +
                '<span class="tg">' + c.days + ' days · ' + c.passes + '×</span><span class="dt">' + escapeHtml(wxAgo(c.last)) + '</span></div>';
        }).join('') : '<div class="wx-empty">None yet. A car counts when its tyre sensors are heard on two different days.</div>');
        box.querySelector('.rd-remotes').innerHTML = '<div class="cap">Remotes and buttons</div>' + (d.remotes.length ? d.remotes.slice(0, 6).map(function (r) {
            return '<div class="rd-ev" style="--cc:' + rdCol('remote') + '"><span class="tm">' + rdTime(r.last) + '</span><span class="nm">' + escapeHtml(r.model) + '</span>' +
                '<span class="tg">' + escapeHtml(r.info || 'pressed') + '</span><span class="dt">' + r.presses_24h + '× 24 h</span></div>';
        }).join('') : '<div class="wx-empty">No presses heard.</div>');
        rdShow = show;
        show(rdPinned);
    }
    document.getElementById('rd-card').addEventListener('click', function (e) {
        var chip = e.target.closest('.rd-chip');
        if (chip || e.target.closest('.rd-back')) {
            rdFocus = chip && rdFocus !== chip.dataset.cat ? chip.dataset.cat : null;
            renderRfDay();
            return;
        }
        var go = e.target.closest('.rd-go');
        if (go) {
            wxSelected = go.dataset.key;
            renderWxTiles();
            loadWxDetail(wxSelected);
            document.getElementById('wx-card').scrollIntoView({behavior: 'smooth', block: 'start'});
            return;
        }
        if (rdPinned != null && !e.target.closest('.rd-hit')) { rdPinned = null; renderRfDay(); }
    });
    loadRfDay();
    setInterval(loadRfDay, 60000);
</script>
</body>
</html>
"""
