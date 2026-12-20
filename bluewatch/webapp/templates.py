"""HTML templates for the BlueWatch web dashboard."""

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
    <script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BlueWatch</title>
    <style>
        :root {
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #1c232c;
            --bg-hover: #242c37;
            --bg-panel: #161b22;
            --text-primary: #e6edf3;
            --text-secondary: #a6afb9;
            --text-muted: #7d8590;
            --accent-red: #2563eb;
            --accent-orange: #ea580c;
            --accent-amber: #d97706;
            --accent-green: #16a34a;
            --accent-blue: #2563eb;
            --accent-cyan: #0891b2;
            --border-color: #30363d;
            --border-active: #484f58;
            --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
        }

        [data-theme="light"] {
            --bg-primary: #f5f5f5;
            --bg-secondary: #e8e8e8;
            --bg-tertiary: #ffffff;
            --bg-hover: #d8d8d8;
            --bg-panel: #efefef;
            --text-primary: #1a1a1a;
            --text-secondary: #555555;
            --text-muted: #888888;
            --border-color: #cccccc;
            --border-active: #999999;
        }

        /* Low-vision contrast control (issue #2): rather than a separate
           fixed "dim" theme, the Config > Display contrast slider
           interpolates bg/text/border-color variables between each
           theme's own default values (above/below) and a softer endpoint,
           applied as inline custom properties (see applyContrast() in the
           script block) that override whichever [data-theme] is active. */

        /* Cyberpunk theme -- near-pure-black with thin neon strokes, glow
           headings and bracket-cornered panels, matched to WDGWars' own
           screens (operator's reference: the Uplink/Home/Chat views). */
        [data-theme="cyberpunk"] {
            --bg-primary: #060410;
            --bg-secondary: #0a0d12;
            --bg-tertiary: #0d1117;
            --bg-hover: #131a24;
            --bg-panel: #0a0d12;
            --text-primary: #eaf6fa;
            --text-secondary: #7fa8b8;
            --text-muted: #45606e;
            --accent-red: #ff1a8c;
            --accent-orange: #a78bfa;
            --accent-amber: #ffcb47;
            --accent-green: #ff1a8c;
            --accent-blue: #4f8cff;
            --accent-cyan: #22d3ee;
            --border-color: #16222e;
            --border-active: #22d3ee;
        }
        [data-theme="cyberpunk"] body {
            background-image: radial-gradient(circle at 15% 0%, rgba(34, 211, 238, 0.05), transparent 45%),
                               radial-gradient(circle at 85% 100%, rgba(255, 26, 140, 0.04), transparent 45%),
                               repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.012) 0px, rgba(255, 255, 255, 0.012) 1px, transparent 1px, transparent 3px);
        }
        [data-theme="cyberpunk"] .page-heading, [data-theme="cyberpunk"] .panel-header,
        [data-theme="cyberpunk"] .brand-text {
            text-shadow: 0 0 10px rgba(34, 211, 238, 0.35);
        }
        /* Bracket-cornered panels -- the small L-shaped corner marks visible
           on every card in WDGWars' UI, done as four pseudo-element corners
           rather than an image so it scales with the panel. */
        [data-theme="cyberpunk"] .panel {
            position: relative;
            border-radius: 4px;
            background: var(--bg-panel);
        }
        [data-theme="cyberpunk"] .panel::before, [data-theme="cyberpunk"] .panel::after,
        [data-theme="cyberpunk"] .panel > .panel-header::before {
            content: '';
            position: absolute;
            width: 0.6rem;
            height: 0.6rem;
            border-color: var(--accent-blue);
            pointer-events: none;
        }
        [data-theme="cyberpunk"] .panel::before {
            top: -1px; left: -1px;
            border-top: 2px solid var(--accent-blue);
            border-left: 2px solid var(--accent-blue);
        }
        [data-theme="cyberpunk"] .panel::after {
            bottom: -1px; right: -1px;
            border-bottom: 2px solid var(--accent-blue);
            border-right: 2px solid var(--accent-blue);
        }

        [data-theme="light"] .type-phone { background: #dbeafe; color: #1d4ed8; }
        [data-theme="light"] .type-laptop { background: #ccfbf1; color: #0f766e; }
        [data-theme="light"] .type-audio { background: #f3e8ff; color: #7c3aed; }
        [data-theme="light"] .type-watch { background: #dcfce7; color: #15803d; }
        [data-theme="light"] .type-smart { background: #fef3c7; color: #b45309; }
        [data-theme="light"] .type-tv { background: #fce7f3; color: #be185d; }
        [data-theme="light"] .type-vehicle { background: #fef9c3; color: #a16207; }
        [data-theme="light"] .type-unknown { background: #e5e5e5; color: #555; }
        [data-theme="light"] .modal-overlay.active { background: rgba(0, 0, 0, 0.5); }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        /* Thin, subtle scrollbars */
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: var(--border-active); }
        * { scrollbar-width: thin; scrollbar-color: var(--border-color) transparent; }

        body {
            font-family: var(--font-mono);
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            font-size: 13px;
            line-height: 1.5;
        }

        /* Top Bar */
        .topbar {
            background: var(--bg-secondary);
            border-bottom: 1px solid var(--border-color);
            padding: 0.5rem 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .topbar-left {
            display: flex;
            align-items: center;
            gap: 1.5rem;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            text-decoration: none;
            color: inherit;
        }

        .brand-icon {
            color: var(--accent-blue);
            width: 1.1rem;
            height: 1.1rem;
        }

        .brand-text {
            font-weight: 700;
            font-size: 0.9rem;
            letter-spacing: 0.05em;
            
            color: var(--accent-blue);
        }

        .brand-text span {
            color: #ffffff;
        }

        .nav {
            display: flex;
            gap: 0.25rem;
        }

        .nav-link {
            color: var(--text-secondary);
            text-decoration: none;
            font-size: 0.75rem;
            padding: 0.4rem 0.75rem;
            border-radius: 6px;
            
            letter-spacing: 0.05em;
            transition: all 0.1s;
        }

        .nav-link:hover, .nav-link.active {
            color: var(--text-primary);
            background: var(--bg-tertiary);
        }
        [data-theme="cyberpunk"] .nav-link {
            border-bottom: 2px solid transparent;
        }
        [data-theme="cyberpunk"] .nav-link.active {
            border-bottom-color: var(--accent-red);
            border-radius: 6px 6px 0 0;
        }

        .topbar-right {
            display: flex;
            align-items: center;
            gap: 1.5rem;
        }

        .total-units {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            font-size: 0.8rem;
            color: var(--text-secondary);
        }

        .total-units-icon {
            color: var(--accent-blue);
        }

        .status-indicator {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.7rem;
            
            letter-spacing: 0.1em;
        }

        .status-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: var(--accent-green);
            box-shadow: 0 0 6px var(--accent-green);
            animation: pulse 2s infinite;
        }

        .status-dot.scanning { background: var(--accent-amber); box-shadow: 0 0 6px var(--accent-amber); }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.4; }
        }

        .timestamp {
            font-size: 0.7rem;
            color: var(--text-muted);
        }

        /* Main Layout */
        .main {
            display: grid;
            grid-template-columns: 320px 1fr;
            min-height: calc(100vh - 45px);
        }

        /* Sidebar */
        .sidebar {
            background: var(--bg-panel);
            border-right: 1px solid var(--border-color);
            padding: 1rem;
            overflow-y: auto;
            position: sticky;
            top: 45px;
            height: calc(100vh - 45px);
            align-self: start;
        }

        .panel {
            margin-bottom: 1.5rem;
        }

        .panel-header {
            font-size: 0.65rem;
            
            letter-spacing: 0.15em;
            color: var(--text-muted);
            margin-bottom: 0.75rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid var(--border-color);
        }

        .stat-grid {
            display: grid;
            gap: 0.5rem;
        }

        .stat-item {
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 0.75rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .stat-label {
            font-size: 0.6rem;
            color: var(--text-secondary);

            letter-spacing: 0.05em;
        }

        .stat-value {
            font-size: 0.95rem;
            font-weight: 700;
        }

        .stat-value.red { color: var(--accent-red); }
        .stat-value.amber { color: var(--accent-amber); }
        .stat-value.green { color: var(--accent-green); }
        .stat-value.blue { color: var(--accent-blue); }

        /* Filters */
        .filter-group {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }

        .category-node {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.35rem 0.5rem;
            border-radius: 6px;
            cursor: grab;
            font-size: 0.78rem;
        }
        .category-node:hover { background: var(--bg-tertiary); }
        .category-node.active { background: var(--bg-tertiary); box-shadow: inset 2px 0 0 var(--accent-blue); }
        .category-node.category-drop-target { outline: 2px dashed var(--accent-blue); outline-offset: -2px; }
        .category-children { margin-left: 1.1rem; border-left: 1px solid var(--border-color); }
        .category-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .category-delete {
            background: transparent;
            border: none;
            color: var(--text-muted);
            cursor: pointer;
            font-size: 0.9rem;
            line-height: 1;
            padding: 0 0.25rem;
        }
        .category-delete:hover { color: var(--accent-red); }

        .filter-btn {
            background: transparent;
            border: 1px solid transparent;
            color: var(--text-secondary);
            font-family: var(--font-mono);
            font-size: 0.75rem;
            padding: 0.5rem 0.75rem;
            text-align: left;
            cursor: pointer;
            border-radius: 6px;
            transition: all 0.1s;
            display: flex;
            justify-content: space-between;
        }

        .filter-btn:hover {
            background: var(--bg-hover);
            color: var(--text-primary);
        }

        .filter-btn.active {
            background: var(--bg-tertiary);
            border-color: var(--accent-red);
            color: var(--text-primary);
        }

        .filter-count {
            color: var(--text-muted);
            font-size: 0.7rem;
        }

        /* Content Area */
        .content {
            padding: 1rem;
            overflow-y: auto;
        }

        /* Search Bar */
        .search-bar {
            display: flex;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }

        .search-input {
            flex: 1;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.6rem 0.75rem;
            color: var(--text-primary);
            font-family: var(--font-mono);
            font-size: 0.8rem;
        }

        .search-input:focus {
            outline: none;
            border-color: var(--accent-red);
        }

        .search-input::placeholder { color: var(--text-muted); }

        .form-input {
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.6rem 0.75rem;
            color: var(--text-primary);
            font-family: var(--font-mono);
            font-size: 0.8rem;
            width: 100%;
        }

        .form-input:focus {
            outline: none;
            border-color: var(--accent-red);
        }

        .kbd {
            display: inline-block;
            padding: 0.15rem 0.4rem;
            font-size: 0.65rem;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 2px;
            color: var(--text-muted);
        }

        .btn {
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            color: var(--text-secondary);
            font-family: var(--font-mono);
            font-size: 0.7rem;
            padding: 0.6rem 1rem;
            cursor: pointer;
            border-radius: 6px;
            
            letter-spacing: 0.05em;
            transition: all 0.1s;
        }

        .btn:hover {
            background: var(--bg-hover);
            color: var(--text-primary);
            border-color: var(--border-active);
        }

        .btn-primary {
            background: var(--accent-red);
            border-color: var(--accent-red);
            color: white;
        }

        .btn-primary:hover {
            background: #1d4ed8;
        }

        /* Device Table */
        .priority-dismiss { position: absolute; top: 2px; right: 3px; width: 1.1rem; height: 1.1rem; padding: 0; line-height: 1; border: none; border-radius: 50%; background: transparent; color: var(--text-muted); font-size: 0.95rem; cursor: pointer; }
        .priority-dismiss:hover { background: var(--bg-hover); color: var(--text-primary); }
        .priority-clear { margin-left: auto; background: transparent; border: none; color: var(--text-muted); font-size: 0.65rem; cursor: pointer; text-decoration: underline; }
        .priority-clear:hover { color: var(--text-primary); }
        /* Sidebar: compact one-line category rows (neutral colors) */
        .cat-tile { display: flex; align-items: center; gap: 0.4rem; padding: 0.15rem 0.3rem; margin: 0; border-radius: 4px; }
        .cat-tile:hover { background: var(--bg-tertiary); }
        .cat-tile.active { background: var(--bg-hover); box-shadow: none; }
        .cat-tile.active .cat-name { color: var(--text-primary); font-weight: 700; }
        .cat-body { flex: 1; min-width: 0; display: flex; align-items: center; gap: 0.4rem; cursor: pointer; }
        .cat-name { flex: 1; min-width: 0; font-size: 0.74rem; font-weight: 500; color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .cat-tile:hover .cat-name, .cat-tile.active .cat-name { color: var(--text-primary); }
        .cat-strip { flex: none; display: grid; grid-template-columns: repeat(24, 2px); gap: 1px; height: 0.5rem; }
        .cat-strip i { border-radius: 1px; background: var(--bg-hover); }
        .cat-tile.active .cat-strip i { background: var(--bg-tertiary); }
        .cat-strip i.a1 { background: color-mix(in srgb, var(--accent-blue, #2563eb) 30%, var(--bg-hover)); }
        .cat-strip i.a2 { background: color-mix(in srgb, var(--accent-blue, #2563eb) 55%, var(--bg-hover)); }
        .cat-strip i.a3 { background: color-mix(in srgb, var(--accent-blue, #2563eb) 80%, var(--bg-hover)); }
        .cat-strip i.a4 { background: var(--accent-blue, #2563eb); }
        .cat-count { flex: none; min-width: 1.2rem; text-align: right; font-size: 0.72rem; font-variant-numeric: tabular-nums; color: var(--text-muted); }
        .cat-dots { flex: none; display: inline-flex; align-items: center; gap: 0.25rem; min-width: 0.5rem; }
        .cat-dot { width: 0.5rem; height: 0.5rem; border-radius: 50%; }
        .cat-dot.now { background: #3fb950; animation: catPulse 2.2s ease-in-out infinite; }
        .cat-dot.alert { background: #f59e0b; }
        @keyframes catPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
        #categories-tree .category-children { margin-left: 0; border-left: none; }
        /* Sidebar panels: no divider lines, neutral buttons */
        .sidebar .panel { margin-bottom: 1rem; }
        .sidebar .panel-header { border-bottom: none; padding-bottom: 0; margin-bottom: 0.45rem; }
        .sidebar .btn-primary { background: var(--bg-tertiary); border-color: var(--border-color); color: var(--text-primary); }
        .new-cat { padding: 0.25rem 0.3rem 0; }
        .new-cat-link { background: none; border: none; padding: 0.15rem 0; color: var(--text-muted); font-family: var(--font-mono); font-size: 0.72rem; cursor: pointer; }
        .new-cat-link:hover { color: var(--text-primary); }
        .new-cat .search-input { width: 100%; font-size: 0.72rem; padding: 0.3rem 0.5rem; }
        .range-row { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; }
        .range-row .search-input { min-width: 0; font-size: 0.68rem; padding: 0.35rem 0.4rem; font-variant-numeric: tabular-nums; }
        .range-row .btn { padding: 0.35rem 0.5rem; font-size: 0.68rem; }

        .table-count { font-size: 0.72rem; color: var(--text-muted); white-space: nowrap; }
        .stat-cap { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; margin-top: 0.3rem; line-height: 1.3; }
        .filter-checks { display: flex; flex-wrap: wrap; gap: 0.4rem 1.25rem; margin-bottom: 0.55rem; }
        .filter-check { display: flex; align-items: center; gap: 0.4rem; font-size: 0.75rem; color: var(--text-secondary); cursor: pointer; }
        .filter-sliders { display: grid; grid-template-columns: max-content 1fr 4.5rem; gap: 0.45rem 0.75rem; align-items: center; }
        .filter-sliders .stat-cap { margin: 0; }
        .filter-sliders input[type="range"] { width: 100%; min-width: 0; }
        .slider-value { font-size: 0.75rem; color: var(--text-primary); text-align: right; white-space: nowrap; }
        /* Statistics graphs at the top of All devices */
        .stats-panels { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; margin-bottom: 0.75rem; }
        .stats-card { background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.8rem 1rem; min-width: 0; }
        .stats-title { font-size: 0.65rem; letter-spacing: 0.1em; color: var(--text-muted); text-transform: uppercase; margin-bottom: 0.6rem; }
        .stats-chart svg { width: 100%; height: auto; display: block; }
        .stats-note { font-size: 0.6rem; color: var(--text-muted); margin-top: 0.5rem; line-height: 1.4; }
        .stats-empty { font-size: 0.75rem; color: var(--text-muted); padding: 2rem 0; text-align: center; }
        .stats-legend { display: flex; flex-wrap: wrap; gap: 0.25rem 1rem; font-size: 0.65rem; color: var(--text-secondary); margin-top: 0.6rem; }
        .legend-dot { display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 2px; margin-right: 0.35rem; vertical-align: baseline; }
        .type-row { display: grid; grid-template-columns: 7.5rem 1fr 4.2rem; gap: 0.6rem; align-items: center; font-size: 0.7rem; margin-bottom: 0.4rem; color: var(--text-secondary); }
        .type-row .type-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-primary); }
        .type-row .type-count { text-align: right; white-space: nowrap; }
        .type-bar-track { background: var(--bg-tertiary); border-radius: 3px; height: 0.8rem; }
        .type-bar { height: 100%; border-radius: 3px; }
        .stats-axis { font-size: 8px; fill: var(--text-muted); font-family: var(--font-mono); }
        @media (max-width: 1200px) { .stats-panels { grid-template-columns: 1fr; } }

        .table-container {
            background: var(--bg-panel);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            overflow: hidden;
        }

        .table-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.75rem 1rem;
            background: var(--bg-tertiary);
            border-bottom: 1px solid var(--border-color);
        }

        .table-title {
            font-size: 0.7rem;
            
            letter-spacing: 0.1em;
            color: var(--text-secondary);
        }

        .table-actions {
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            align-items: center;
        }

        .selected-summary {
            color: var(--accent-amber);
        }

        .device-table {
            width: 100%;
            border-collapse: collapse;
        }

        .device-table th {
            text-align: left;
            padding: 0.6rem 0.75rem;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            font-size: 0.65rem;
            font-weight: 600;

            letter-spacing: 0.1em;
            color: var(--text-muted);
            background: var(--bg-secondary);
            border-bottom: 1px solid var(--border-color);
        }

        .device-table th.select-col,
        .device-table td.select-col {
            width: 34px;
            padding: 0.4rem 0.5rem;
            text-align: center;
        }

        .row-select-checkbox {
            accent-color: var(--accent-red);
            cursor: pointer;
        }

        .device-table th.sortable {
            cursor: pointer;
            user-select: none;
            transition: color 0.1s ease, background 0.1s ease;
        }

        .device-table th.sortable:hover {
            color: var(--text-primary);
            background: var(--bg-tertiary);
        }

        .device-table th.sortable.active {
            color: var(--text-primary);
            background: var(--bg-tertiary);
        }

        .sort-indicator {
            margin-left: 0.35rem;
            font-size: 0.6rem;
            opacity: 0.7;
        }

        .device-table td {
            padding: 0.45rem 0.75rem 0.4rem;
            font-size: 0.8rem;
            border-bottom: 1px solid var(--border-color);
            vertical-align: middle;
        }
        .device-table td.rssi-value { white-space: nowrap; }

        .device-table tr:hover {
            background: var(--bg-hover);
        }

        .device-table tr.selected {
            background: rgba(220, 38, 38, 0.15);
        }

        .device-table tr.selected:hover {
            background: rgba(220, 38, 38, 0.22);
        }

        .device-table tr:last-child td { border-bottom: none; }

        .device-table tr { cursor: pointer; user-select: none; }

        .bulk-select {
            min-width: 140px;
            font-size: 0.7rem;
            padding: 0.4rem 0.5rem;
        }

        .pagination-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            padding: 0.65rem 0.9rem;
            border-top: 1px solid var(--border-color);
            background: var(--bg-tertiary);
            flex-wrap: wrap;
        }

        .pagination-left,
        .pagination-right {
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }

        .pagination-center {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            flex-wrap: wrap;
            justify-content: center;
        }

        .page-numbers {
            display: flex;
            align-items: center;
            gap: 0.25rem;
            flex-wrap: wrap;
        }

        .page-number-btn {
            min-width: 2rem;
            padding: 0.35rem 0.45rem;
            font-size: 0.7rem;
            line-height: 1;
        }

        .page-number-btn.active {
            background: var(--accent-red);
            border-color: var(--accent-red);
            color: #fff;
        }

        .page-ellipsis {
            color: var(--text-muted);
            font-size: 0.75rem;
            padding: 0 0.1rem;
        }

        /* Device Type Badge */
        .identity-badge {
            display: inline-block;
            padding: 0.05rem 0.4rem;
            border-radius: 8px;
            font-size: 0.65rem;
            background: var(--accent-blue);
            color: white;
        }

        .type-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-size: 0.7rem;
            font-weight: 500;

            letter-spacing: 0.05em;
        }

        .type-phone { background: #1e3a5f; color: #60a5fa; }
        .type-laptop { background: #1a3a3a; color: #5eead4; }
        .type-audio { background: #3a1e3a; color: #c084fc; }
        .type-watch { background: #1e3a2e; color: #4ade80; }
        .type-smart { background: #3a2e1e; color: #fbbf24; }
        .type-tv { background: #3a1e2e; color: #f472b6; }
        .type-vehicle { background: #3a3a1e; color: #facc15; }
        .type-unknown { background: #2a2a2a; color: #888; }
        [data-theme="cyberpunk"] .type-phone { background: #0a2233; color: #22d3ee; }
        [data-theme="cyberpunk"] .type-laptop { background: #0a2e2a; color: #ff1a8c; }
        [data-theme="cyberpunk"] .type-audio { background: #241033; color: #c084fc; }
        [data-theme="cyberpunk"] .type-watch { background: #0a2e1e; color: #ff1a8c; }
        [data-theme="cyberpunk"] .type-smart { background: #2e2308; color: #ffcb47; }
        [data-theme="cyberpunk"] .type-tv { background: #330a24; color: #ff4fb8; }
        [data-theme="cyberpunk"] .type-vehicle { background: #241033; color: #a78bfa; }
        [data-theme="cyberpunk"] .type-unknown { background: #0a2630; color: #22d3ee; border: 1px dashed #16404f; }

        .mac-addr {
            font-size: 0.75rem;
            color: var(--text-secondary);
            letter-spacing: 0.02em;
        }

        .vendor-name {
            color: var(--text-muted);
            font-size: 0.75rem;
        }

        .device-name {
            color: var(--text-primary);
        }

        .sighting-count {
            font-size: 0.8rem;
            color: var(--accent-amber);
        }

        .last-seen {
            font-size: 0.75rem;
            color: var(--text-muted);
        }

        .last-seen.recent, td.recent {
            color: var(--accent-green);
        }

        .watched-star {
            color: var(--accent-amber);
            margin-right: 0.25rem;
        }

        /* Modal */
        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.85);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.15s;
        }

        .modal-overlay.active {
            opacity: 1;
            pointer-events: all;
        }

        .modal {
            background: var(--bg-panel);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            width: 90%;
            max-width: 700px;
            max-height: 85vh;
            overflow-y: auto;
        }

        .modal-header {
            padding: 0.5rem 0.75rem;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: var(--bg-tertiary);
        }

        .modal-title {
            font-size: 0.8rem;
            
            letter-spacing: 0.1em;
        }

        .modal-close {
            background: transparent;
            border: none;
            color: var(--text-muted);
            cursor: pointer;
            font-size: 1.25rem;
            line-height: 1;
        }

        .modal-close:hover { color: var(--text-primary); }

        .modal-body {
            padding: 1rem;
        }

        .detail-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 0.15rem 1rem;
            margin-bottom: 1rem;
        }

        .detail-item {
            padding: 0.35rem 0;
            border-bottom: 1px solid var(--border-color);
        }

        .detail-item.full { grid-column: 1 / -1; }

        .detail-label {
            font-size: 0.6rem;
            
            letter-spacing: 0.1em;
            color: var(--text-muted);
            margin-bottom: 0.15rem;
        }

        .detail-value {
            font-size: 0.85rem;
            color: var(--text-primary);
            word-break: break-all;
        }

        .detail-value.mono { font-family: var(--font-mono); }
        .detail-value.highlight { color: var(--accent-amber); }

        /* Editable fields (Identifier/Type/Vendor OUI/Group) inside the
        detail grid -- flattened to look like plain text (no visible
        box/border/background), matching Address's plain label+value
        look, while staying fully editable underneath. */
        .detail-item .form-input {
            border: none;
            background: transparent;
            padding: 0;
            width: auto;
            max-width: 100%;
        }
        .detail-item select.form-input { cursor: pointer; }

        /* Heatmaps */
        .heatmap-section {
            margin-top: 1rem;
        }

        /* Device Details > Live: NOW / FLOOR / PEAK / SPREAD tiles, a 60 s
           trace in a little OS window, a headline state and one row per
           radio path (livesignal.py). Look after SquachWatch-CYD's sensing
           screen (ideas only). */
        .live-panel { --live-hot: #ec4899; margin: 0 0 1rem; border: 1px solid var(--border-color); border-radius: 8px; padding: 0.6rem 0.7rem 0.7rem; background: var(--bg-tertiary); }
        .live-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.2rem 1rem; font-family: var(--font-mono, monospace); font-size: 0.74rem; letter-spacing: 0.04em; color: var(--text-secondary); margin-bottom: 0.55rem; text-transform: uppercase; }
        .live-head .live-on { color: var(--accent-green); font-weight: 700; }
        .live-head .live-on::before, .live-head .live-off::before { content: ''; display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 50%; background: currentColor; margin-right: 0.4rem; vertical-align: 0.02rem; }
        .live-head .live-on::before { box-shadow: 0 0 6px currentColor; }
        .live-head .live-off { color: var(--text-muted); font-weight: 700; }
        .live-head .live-dbm { margin-left: auto; color: var(--text-primary); font-weight: 700; }
        .live-top { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.45rem; margin-bottom: 0.5rem; }
        .live-tile { border: 2px solid var(--border-color); border-radius: 3px; padding: 0.2rem 0.4rem 0.3rem; text-align: center; background: var(--bg-primary); position: relative; }
        .live-tile::after { content: ''; position: absolute; top: -2px; right: -2px; width: 0.45rem; height: 0.45rem; border-top: 2px solid var(--text-muted); border-right: 2px solid var(--text-muted); }
        .live-tile .k { font-family: var(--font-mono, monospace); font-size: 0.62rem; letter-spacing: 0.1em; color: var(--text-secondary); }
        .live-tile .v { font-family: var(--font-mono, monospace); font-size: 1.9rem; font-weight: 800; line-height: 1.05; color: var(--text-primary); font-variant-numeric: tabular-nums; }
        .live-tile.floor .v { color: var(--accent-blue); }
        .live-tile.peak .v { color: var(--accent-amber); }
        .live-tile.spread .v { color: var(--accent-green); }
        .live-win { border: 2px solid var(--border-color); border-radius: 3px; background: var(--bg-primary); overflow: hidden; }
        .live-win-title { display: flex; justify-content: space-between; align-items: center; padding: 0.1rem 0.4rem; font-family: var(--font-mono, monospace); font-size: 0.62rem; letter-spacing: 0.06em; color: var(--bg-primary); background: linear-gradient(90deg, var(--accent-blue), var(--live-hot)); }
        .live-win-title::after { content: ''; width: 0.5rem; height: 0.5rem; border: 1.5px solid var(--bg-primary); }
        .live-trace { height: 150px; }
        .live-trace svg { width: 100%; height: 100%; display: block; }
        .live-trace .ln { fill: none; stroke: var(--accent-blue); stroke-width: 2; }
        .live-trace .ln.raw { stroke-width: 1; opacity: 0.35; }
        .live-trace .ln.sm { stroke-width: 2.5; stroke-linejoin: round; }
        .live-trace .fill { fill: url(#liveHatch); stroke: none; }
        .live-trace .hatch { stroke: var(--live-hot); stroke-width: 1.2; opacity: 0.55; }
        .live-trace .med { stroke: var(--accent-amber); stroke-width: 1.5; stroke-dasharray: 5 4; }
        .live-trace .grid { stroke: var(--border-color); stroke-width: 1; }
        .live-trace .lbl { fill: var(--text-muted); font-size: 10px; font-family: monospace; }
        .live-trace .medlbl { fill: var(--accent-amber); font-size: 10px; font-family: monospace; font-weight: 700; }
        .live-trace .pk { fill: none; stroke: var(--text-primary); stroke-width: 1.3; }
        .live-trace .valbox { fill: var(--bg-primary); stroke: var(--live-hot); stroke-width: 1.5; }
        .live-trace .valtxt { fill: var(--text-primary); font-size: 13px; font-weight: 800; font-family: monospace; }
        .live-word { font-size: 0.66rem; letter-spacing: 0.08em; padding: 0 0.4rem; border-radius: 3px; border: 1px solid var(--border-color); color: var(--text-muted); }
        .live-word:empty { display: none; }
        .live-word.closer, .live-word.moving { color: var(--live-hot); border-color: var(--live-hot); }
        .live-word.further { color: var(--accent-amber); border-color: var(--accent-amber); }
        .live-paths { display: grid; grid-template-columns: minmax(6rem, 1.3fr) max-content max-content minmax(8rem, 2.4fr) max-content; gap: 0.3rem 0.8rem; align-items: center; font-family: var(--font-mono, monospace); font-size: 0.82rem; }
        .live-paths .h { font-size: 0.66rem; letter-spacing: 0.08em; color: var(--text-secondary); text-transform: uppercase; }
        .live-paths .h.first { background: var(--accent-blue); color: var(--bg-primary); padding: 0 0.35rem; border-radius: 2px; }
        .live-paths .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-primary); text-transform: uppercase; border-left: 3px solid var(--accent-blue); padding-left: 0.35rem; }
        .live-paths .num { text-align: right; font-variant-numeric: tabular-nums; color: var(--text-primary); }
        .live-paths .stale, .live-paths .nm.stale { color: var(--text-muted); border-left-color: var(--border-color); }
        .live-bar { display: flex; gap: 2px; position: relative; height: 0.85rem; }
        .live-bar i { flex: 1; background: var(--border-color); border-radius: 1px; opacity: 0.6; }
        .live-bar i.lo { background: var(--accent-blue); opacity: 1; }
        .live-bar i.hi { background: var(--live-hot); opacity: 1; }
        .live-bar b { position: absolute; top: -3px; bottom: -3px; width: 3px; background: var(--accent-amber); border-radius: 1px; }
        @media (max-width: 600px) {
            .live-top { grid-template-columns: repeat(2, 1fr); }
            .live-tile .v { font-size: 1.5rem; }
            .live-paths { grid-template-columns: minmax(5rem, 1fr) max-content minmax(5rem, 1.6fr); }
            .live-paths .wide { display: none; }
        }

        .heatmap-title {
            font-size: 0.65rem;

            letter-spacing: 0.1em;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
        }

        /* Two sections side by side instead of stacked -- compresses the
        modal's overall height noticeably on the wider layout above. */
        .heatmap-grid-2col {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0 1.25rem;
        }
        .heatmap-grid-2col .heatmap-section { margin-top: 1rem; }
        @media (max-width: 640px) {
            .heatmap-grid-2col { grid-template-columns: 1fr; }
        }

        /* Two independent columns (instead of grid rows that couple the two
        sides): each column stacks tightly, so e.g. Daily Activity sits right
        under Signal History. The last section in each column is pushed to
        the bottom, so the bottom lines (Hourly hours / Timeline dates) line
        up. On narrow screens the columns dissolve and `order` restores a
        single stacked list. */
        .heatmap-cols {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0 1.25rem;
        }
        .heatmap-col {
            display: flex;
            flex-direction: column;
        }
        .heatmap-col .heatmap-section { margin-top: 1rem; }
        .heatmap-col .heatmap-section:last-child { margin-top: auto; padding-top: 1rem; }
        @media (max-width: 640px) {
            .heatmap-cols { grid-template-columns: 1fr; }
            .heatmap-col { display: contents; }
            .heatmap-col .heatmap-section:last-child { margin-top: 1rem; padding-top: 0; }
        }

        .dwell-stat-card {
            padding: 0.2rem 0;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            gap: 0.15rem;
        }
        .dwell-stat-value { font-size: 1.15rem; font-weight: 700; line-height: 1; }
        .dwell-stat-label {
            font-size: 0.55rem;
            letter-spacing: 0.08em;
            color: var(--text-muted);
        }

        .heatmap {
            font-size: 0.8rem;
        }

        .heatmap-labels {
            color: var(--text-muted);
            font-size: 0.65rem;
            margin-bottom: 0.25rem;
        }

        .activity-grid {
            display: grid;
            gap: 3px;
        }

        .activity-grid.hourly {
            grid-template-columns: repeat(24, 1fr);
        }

        .activity-grid.daily {
            grid-template-columns: repeat(7, 1fr);
        }

        .activity-cell {
            aspect-ratio: 1;
            max-height: 26px;
            border-radius: 2px;
            background: var(--bg-hover);
            cursor: pointer;
            transition: opacity 0.1s;
        }

        .activity-cell:hover { opacity: 0.8; }
        .activity-cell.l1 { background: rgba(220, 38, 38, 0.25); }
        .activity-cell.l2 { background: rgba(220, 38, 38, 0.5); }
        .activity-cell.l3 { background: rgba(220, 38, 38, 0.75); }
        .activity-cell.l4 { background: var(--accent-red); }

        .activity-labels {
            display: grid;
            gap: 3px;
            margin-top: 2px;
            font-size: 0.55rem;
            color: var(--text-muted);
            text-align: center;
        }

        .activity-labels.hourly { grid-template-columns: repeat(24, 1fr); }
        .activity-labels.daily { grid-template-columns: repeat(7, 1fr); }

        /* Timeline Chart */
        .timeline-chart {
            display: flex;
            align-items: flex-end;
            gap: 2px;
            height: 50px;
            padding: 0.5rem 0;
        }

        .timeline-bar {
            flex: 1;
            min-width: 3px;
            background: var(--accent-red);
            border-radius: 1px 1px 0 0;
            transition: background 0.1s;
            cursor: pointer;
            opacity: 0.7;
        }

        .timeline-bar:hover {
            opacity: 1;
            background: var(--accent-orange);
        }

        .timeline-labels {
            display: flex;
            justify-content: space-between;
            font-size: 0.55rem;
            color: var(--text-muted);
            margin-top: 2px;
        }

        /* RSSI Chart */
        .rssi-chart {
            position: relative;
            height: 70px;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 0.5rem;
            overflow: hidden;
        }

        .rssi-chart svg { width: 100%; height: 100%; }
        .rssi-line { fill: none; stroke: var(--text-primary); stroke-width: 1.5; }
        .rssi-area { fill: url(#rssiGradient); }
        .rssi-label { font-size: 0.55rem; fill: var(--text-muted); }

        /* Action Buttons in Modal */
        .btn-watch {
            background: transparent;
            border: 1px solid var(--accent-amber);
            color: var(--accent-amber);
            padding: 0.3rem 0.7rem;
            font-size: 0.65rem;
        }

        .btn-watch.active {
            background: var(--accent-amber);
            color: #000;
        }

        /* Footer */
        .footer {
            text-align: center;
            padding: 0.75rem;
            font-size: 0.65rem;
            color: var(--text-muted);
            border-top: 1px solid var(--border-color);
            background: var(--bg-secondary);
        }

        .footer a { color: var(--accent-red); text-decoration: none; }
        .footer a:hover { text-decoration: underline; }

        .theme-toggle {
            background: transparent;
            border: 1px solid var(--border-color);
            color: var(--text-secondary);
            font-family: var(--font-mono);
            font-size: 0.75rem;
            padding: 0.3rem 0.5rem;
            cursor: pointer;
            border-radius: 6px;
            transition: all 0.1s;
        }

        .theme-toggle:hover {
            color: var(--text-primary);
            border-color: var(--border-active);
        }

        /* Responsive */
        @media (max-width: 900px) {
            .main { grid-template-columns: 1fr; }
            .sidebar { display: none; }
        }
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
                <a href="/all" class="nav-link active">All devices</a>
                <a href="/radar" class="nav-link">Radar</a>
                <a href="/crowd" class="nav-link">Crowd</a>
                <a href="/mesh" class="nav-link">Mesh</a>
                <a href="/rf" class="nav-link">RF log</a>
                <a href="/settings" class="nav-link">Config</a>
            </nav>
        </div>
        <div class="topbar-right">
            <button class="theme-toggle" id="theme-toggle" onclick="toggleTheme()" title="Cycle theme: dark / light / cyberpunk">☀</button>
        </div>
    </header>

    <div class="main">
        <aside class="sidebar">
            <div class="panel" id="filters-panel">
                <div class="panel-header">Filters</div>
                <div class="filter-checks">
                    <label class="filter-check" title="Hides devices BlueWatch has already identified with a known Class (e.g. Tracker, Phone) -- independent of whether they've been filed into a Group.">
                        <input type="checkbox" id="hide-classified-toggle" onchange="toggleHideClassified()">
                        Hide classified
                    </label>
                    <label class="filter-check" title="Hides devices already sorted into a category folder -- independent of whether their Class is known.">
                        <input type="checkbox" id="hide-grouped-toggle" onchange="toggleHideGrouped()">
                        Hide grouped
                    </label>
                    <label class="filter-check" title="Hides unknown devices that have neither an identifier nor a vendor -- nothing to go on. Devices you have categorized or watched are never hidden this way.">
                        <input type="checkbox" id="hide-nameless-toggle" onchange="toggleHideNameless()">
                        Hide unknowns
                    </label>
                    <label class="filter-check" title="Hides Apple devices (by vendor, identifier or Apple's Bluetooth company ID). Devices you have categorized or watched are never hidden this way.">
                        <input type="checkbox" id="hide-apple-toggle" onchange="toggleHideApple()">
                        Hide Apple
                    </label>
                </div>
                <div class="filter-sliders">
                    <span class="stat-cap">Seen within</span>
                    <input type="range" id="seen-within-slider" min="1" max="7" step="1" value="1" oninput="onSeenWithinChange()">
                    <span id="seen-within-value" class="slider-value">off</span>
                    <span class="stat-cap">First seen within</span>
                    <input type="range" id="first-seen-slider" min="1" max="7" step="1" value="1" oninput="onFirstSeenSliderChange()">
                    <span id="first-seen-slider-value" class="slider-value">off</span>
                    <span class="stat-cap">Sightings &ge;</span>
                    <input type="range" id="sightings-threshold" min="1" max="50" value="1" step="1" oninput="onSightingsThresholdChange()">
                    <span id="sightings-threshold-value" class="slider-value">1</span>
                    <span class="stat-cap">RSSI &ge;</span>
                    <input type="range" id="rssi-threshold" min="-100" max="-20" value="-100" step="1" oninput="onRssiThresholdChange()">
                    <span id="rssi-threshold-value" class="slider-value">-100 dBm</span>
                </div>
            </div>

            <div class="panel" id="categories-panel">
                <div class="panel-header">Categories</div>
                <button class="filter-btn" id="all-devices-btn" onclick="showAllDevices()" style="width: 100%; justify-content: flex-start; gap: 0.4rem; margin-bottom: 0.5rem;">All devices <span id="count-all" class="filter-count" style="color: inherit; font-size: inherit;">--</span></button>
                <div id="categories-tree" style="padding: 0.25rem;"></div>
                <div class="new-cat">
                    <button type="button" class="new-cat-link" id="new-cat-link" onclick="showNewCategory()">+ New category</button>
                    <input type="text" class="search-input" id="new-category-name" placeholder="Category name, Enter to save" hidden onkeydown="newCategoryKey(event)" onblur="hideNewCategory()">
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Search</div>
                <input type="text" class="search-input" id="search" placeholder="Search MAC, vendor or identifier..." style="width: 100%; font-size: 0.75rem;">
                <div id="time-range" style="margin-top: 0.5rem;">
                    <div class="range-row">
                        <input type="text" inputmode="numeric" maxlength="16" autocomplete="off" class="search-input" id="search-start" placeholder="dd.mm.yyyy hh:mm" title="From (dd.mm.yyyy hh:mm)" oninput="maskDateTime(this)">
                        <input type="text" inputmode="numeric" maxlength="16" autocomplete="off" class="search-input" id="search-end" placeholder="dd.mm.yyyy hh:mm" title="To (dd.mm.yyyy hh:mm)" oninput="maskDateTime(this)">
                    </div>
                    <div class="range-row" style="margin-top: 0.4rem;">
                        <button class="btn" onclick="clearSearchAll()">Clear</button>
                        <button class="btn" onclick="sortLongest()" title="Devices known the longest (first to last seen) at the top. Fieldwatch idea.">Longest heard</button>
                        <button class="btn" onclick="searchByDateRange()">Search</button>
                    </div>
                </div>
            </div>

        </aside>

        <main class="content">
            <section class="stats-panels" id="stats-panels">
                <div class="stats-card">
                    <div class="stats-title">Devices detected each hour</div>
                    <div class="stats-chart" id="chart-hourly"><div class="stats-empty">Loading&hellip;</div></div>
                    <div class="stats-note">unique addresses per hour, last 24 h (randomized addresses count once each)</div>
                </div>
                <div class="stats-card">
                    <div class="stats-title">Who's active when</div>
                    <div class="stats-chart" id="chart-stacked"><div class="stats-empty">Loading&hellip;</div></div>
                    <div class="stats-legend" id="legend-stacked"></div>
                    <div class="stats-note">by type, last 24 h &mdash; hover a bar for the breakdown</div>
                </div>
                <div class="stats-card">
                    <div class="stats-title">Device types seen</div>
                    <div id="chart-types"><div class="stats-empty">Loading&hellip;</div></div>
                    <div class="stats-note" id="types-note">devices active in the last 15 minutes</div>
                </div>
            </section>
            <div class="table-container" id="priority-box" style="margin-bottom: 0.75rem; padding: 0.6rem 0.75rem; display: none;">
                <div style="display: flex; align-items: center; gap: 0.4rem; margin-bottom: 0.4rem;">
                    <span style="color: #f5c518; font-size: 0.9rem;">★</span>
                    <span class="table-title" style="font-size: 0.8rem;">Priority</span>
                    <span style="font-size: 0.7rem; color: var(--text-muted);">watched devices and type alerts &mdash; always shown, ignores filters</span>
                </div>
                <div id="priority-list" style="display: flex; flex-wrap: wrap; gap: 0.5rem;"></div>
            </div>
            <div class="table-container" id="devices-container">
                <table class="device-table">
                    <thead>
                        <tr>
                            <th class="select-col"><input type="checkbox" id="select-all-checkbox" class="row-select-checkbox" aria-label="Select all rows"></th>
                            <th class="sortable" data-sort="class">Class<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="mac">Address<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="identifier">Identifier<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="vendor">Vendor<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="rssi">RSSI<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="sightings">Sightings<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="last_seen">Last seen<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="group">Group<span class="sort-indicator"></span></th>
                        </tr>
                    </thead>
                    <tbody id="device-list">
                        <tr><td colspan="9" style="text-align: center; padding: 2rem; color: var(--text-muted);">Initializing scanner...</td></tr>
                    </tbody>
                </table>
                <div class="pagination-bar">
                    <div class="pagination-left">
                        <span id="page-info" style="font-size: 0.7rem; color: var(--text-muted);">Page --/--</span>
                    </div>
                    <div class="pagination-center">
                        <button class="btn" id="prev-page-btn" onclick="changePage(-1)">Prev</button>
                        <div class="page-numbers" id="page-numbers"></div>
                        <button class="btn" id="next-page-btn" onclick="changePage(1)">Next</button>
                    </div>
                    <div class="pagination-right">
                        <span style="font-size: 0.7rem; color: var(--text-muted);">Rows/page</span>
                        <select class="form-input bulk-select" id="page-size-select" onchange="changePageSize(this.value)">
                            <option value="25">25</option>
                            <option value="50" selected>50</option>
                            <option value="100">100</option>
                            <option value="150">150</option>
                            <option value="250">250</option>
                        </select>
                    </div>
                </div>
            </div>

            <div class="table-container" id="name-groups-container" style="display: none;">
                <div class="table-header">
                    <span class="table-title">Devices Sharing a Name <span id="name-groups-count" class="selected-summary" style="display: none;"></span></span>
                    <span style="font-size: 0.7rem; color: var(--text-muted);">
                        Identical advertised name across multiple MACs — likely MAC randomization.
                    </span>
                </div>
                <div id="name-groups-list" style="padding: 0.5rem 1rem 1rem;">
                    <div style="text-align: center; padding: 2rem; color: var(--text-muted);">Loading...</div>
                </div>
            </div>
        </main>
    </div>


    <!-- Target Detail Modal -->
    <div class="modal-overlay" id="device-modal">
        <div class="modal">
            <div class="modal-header">
                <span class="modal-title">Device Details</span>
                <div style="display: flex; align-items: center; gap: 0.5rem;">
                    <button class="btn" id="scan-unit-btn" onclick="scanUnit(currentDeviceMac)" title="Actively contact this device to ask what it supports (BLE GATT services / Classic SDP records). Unlike the rest of BlueWatch, this connects to the device rather than only listening.">Scan Unit</button>
                    <button class="btn btn-watch" id="watch-btn" onclick="toggleWatch(currentDeviceMac)"></button>
                    <button class="btn" id="mute-btn" onclick="toggleMute(currentDeviceMac)" title="Mute: no push alert of any kind for this one device, while it stays on the list (Fieldwatch idea)."></button>
                    <button class="modal-close" onclick="closeModal()">&times;</button>
                </div>
            </div>
            <div class="modal-body" id="modal-content">
                <!-- Dynamic content -->
            </div>
        </div>
    </div>

    <!-- Shortcuts Modal -->
    <div class="modal-overlay" id="shortcuts-modal">
        <div class="modal" style="max-width: 400px;">
            <div class="modal-header">
                <span class="modal-title">Keyboard Shortcuts</span>
                <button class="modal-close" onclick="closeShortcutsModal()">&times;</button>
            </div>
            <div class="modal-body" style="padding: 1rem;">
                <div style="display: grid; gap: 0.5rem;">
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">/</span><span style="color: var(--text-secondary);">Focus search</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">r</span><span style="color: var(--text-secondary);">Refresh devices</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">Esc</span><span style="color: var(--text-secondary);">Close modal</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">w</span><span style="color: var(--text-secondary);">Toggle watch (in modal)</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">1</span><span style="color: var(--text-secondary);">Show all devices</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">2</span><span style="color: var(--text-secondary);">Show watched only</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">3</span><span style="color: var(--text-secondary);">Filter phones</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">4</span><span style="color: var(--text-secondary);">Filter laptops</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0;"><span class="kbd">5</span><span style="color: var(--text-secondary);">Filter audio</span></div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Contrast slider (issue #2): interpolates bg/text/border between each
        // theme's own default colors and a softer endpoint, applied as inline
        // custom properties that override whichever [data-theme] is active.
        // 100 = untouched theme default, 0 = softest. See Config > Display.
        const THEME_CONTRAST_ENDPOINTS = {
            dark: {
                full: {'--bg-primary': '#0d1117', '--bg-secondary': '#161b22', '--bg-tertiary': '#1c232c', '--bg-hover': '#242c37', '--text-primary': '#e6edf3', '--text-secondary': '#a6afb9', '--border-color': '#30363d'},
                soft: {'--bg-primary': '#21262d', '--bg-secondary': '#2d333b', '--bg-tertiary': '#343b44', '--bg-hover': '#3a424c', '--text-primary': '#c9d1d9', '--text-secondary': '#9198a1', '--border-color': '#454c56'},
            },
            light: {
                full: {'--bg-primary': '#f5f5f5', '--bg-secondary': '#e8e8e8', '--bg-tertiary': '#ffffff', '--bg-hover': '#d8d8d8', '--text-primary': '#1a1a1a', '--text-secondary': '#555555', '--border-color': '#cccccc'},
                soft: {'--bg-primary': '#e4e4e4', '--bg-secondary': '#d9d9d9', '--bg-tertiary': '#eaeaea', '--bg-hover': '#cfcfcf', '--text-primary': '#3a3a3a', '--text-secondary': '#5f5f5f', '--border-color': '#bbbbbb'},
            },
            cyberpunk: {
                full: {'--bg-primary': '#060410', '--bg-secondary': '#0a0d12', '--bg-tertiary': '#0d1117', '--bg-hover': '#131a24', '--text-primary': '#eaf6fa', '--text-secondary': '#7fa8b8', '--border-color': '#16222e'},
                soft: {'--bg-primary': '#1a1626', '--bg-secondary': '#221c30', '--bg-tertiary': '#282136', '--bg-hover': '#332b42', '--text-primary': '#c9d8de', '--text-secondary': '#7f96a0', '--border-color': '#3a3248'},
            },
        };

        function _hexToRgb(hex) {
            const n = parseInt(hex.slice(1), 16);
            return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
        }
        function _rgbToHex(rgb) {
            return '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
        }
        function _lerpColor(a, b, t) {
            const ra = _hexToRgb(a), rb = _hexToRgb(b);
            return _rgbToHex(ra.map((v, i) => v + (rb[i] - v) * t));
        }

        function getContrast() {
            const v = parseInt(localStorage.getItem('bluewatch_contrast'), 10);
            return isNaN(v) ? 100 : Math.max(0, Math.min(100, v));
        }

        function applyContrast(theme, contrast) {
            const endpoints = THEME_CONTRAST_ENDPOINTS[theme] || THEME_CONTRAST_ENDPOINTS.dark;
            const root = document.documentElement.style;
            const t = (contrast === undefined || contrast === null) ? 100 : contrast;
            if (t >= 100) {
                for (const k of Object.keys(endpoints.full)) root.removeProperty(k);
                return;
            }
            const mix = 1 - (Math.max(0, t) / 100);
            for (const k of Object.keys(endpoints.full)) {
                root.setProperty(k, _lerpColor(endpoints.full[k], endpoints.soft[k], mix));
            }
        }

        function applyTheme(theme) {
            document.documentElement.setAttribute('data-theme', theme);
            applyContrast(theme, getContrast());
            const btn = document.getElementById('theme-toggle');
            if (btn) btn.textContent = theme === 'light' ? '☽' : (theme === 'cyberpunk' ? '⚡' : '☀');
        }

        function toggleTheme() {
            const order = ['dark', 'light', 'cyberpunk'];
            const current = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            const next = order[(order.indexOf(current) + 1) % order.length];
            localStorage.setItem('bluewatch_theme', next);
            applyTheme(next);
        }

        applyTheme(localStorage.getItem('bluewatch_theme') || 'cyberpunk');

        const PAGE_SIZE_OPTIONS = [25, 50, 100, 150, 250];
        const PAGE_SIZE_STORAGE_KEY = 'bluewatch_page_size_v2';

        function normalizePageSize(value) {
            const parsed = Number.parseInt(value, 10);
            if (!Number.isFinite(parsed)) return 50;
            if (PAGE_SIZE_OPTIONS.includes(parsed)) return parsed;
            return 50;
        }

        let allDevices = [];
        let currentFilter = 'all';
        let currentGroupId = null;
        let hideClassified = localStorage.getItem('bluewatch_hide_classified') === 'true';
        let hideGrouped = localStorage.getItem('bluewatch_hide_grouped') === 'true';
        let hideNameless = localStorage.getItem('bluewatch_hide_nameless') === 'true';
        let hideApple = localStorage.getItem('bluewatch_hide_apple') === 'true';
        let rssiThreshold = -100;
        let sightingsThreshold = 1;
        let dateFilteredDevices = null;
        let compactView = localStorage.getItem('bluewatch_compact_view') === 'true';
        let screenshotMode = localStorage.getItem('bluewatch_screenshot_mode') === 'true';
        let clickToOpen = localStorage.getItem('bluewatch_click_to_open') === 'true';
        const defaultSortState = { column: 'last_seen', direction: 'desc' };
        let sortState = { ...defaultSortState };
        let selectedMacs = new Set();
        let lastSelectedIndex = null;
        let currentVisibleDevices = [];
        let rowClickTimer = null;
        let searchDebounceTimer = null;
        let pagination = {
            page: 1,
            pageSize: normalizePageSize(localStorage.getItem(PAGE_SIZE_STORAGE_KEY)),
            totalPages: 1,
            totalMatching: 0,
            hasPrev: false,
            hasNext: false,
        };

        function getServerSortDirection() {
            return sortState.direction;
        }

        // "Seen within": how far back the list reaches ("off" = no time limit).
        const SEEN_WITHIN_LEVELS = [
            { seconds: 0, label: 'off' }, { seconds: 60, label: '1 min' }, { seconds: 300, label: '5 min' },
            { seconds: 900, label: '15 min' }, { seconds: 3600, label: '1 h' },
            { seconds: 21600, label: '6 h' }, { seconds: 86400, label: '24 h' },
        ];
        let seenWithinLevel = 1;  // All devices defaults to off
        try {
            const savedSeconds = parseInt(localStorage.getItem('bluewatch_all_seen_within_s'), 10);
            const idx = SEEN_WITHIN_LEVELS.findIndex(l => l.seconds === savedSeconds);
            if (idx >= 0) seenWithinLevel = idx + 1;
        } catch (e) {}

        function onSeenWithinChange() {
            const slider = document.getElementById('seen-within-slider');
            seenWithinLevel = parseInt(slider.value, 10);
            const level = SEEN_WITHIN_LEVELS[seenWithinLevel - 1];
            document.getElementById('seen-within-value').textContent = level.label;
            try { localStorage.setItem('bluewatch_all_seen_within_s', String(level.seconds)); } catch (e) {}
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function toggleHideNameless() {
            const checkbox = document.getElementById('hide-nameless-toggle');
            hideNameless = checkbox ? checkbox.checked : false;
            localStorage.setItem('bluewatch_hide_nameless', hideNameless);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function toggleHideApple() {
            const checkbox = document.getElementById('hide-apple-toggle');
            hideApple = checkbox ? checkbox.checked : false;
            localStorage.setItem('bluewatch_hide_apple', hideApple);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function onRssiThresholdChange() {
            const slider = document.getElementById('rssi-threshold');
            rssiThreshold = parseInt(slider.value, 10);
            document.getElementById('rssi-threshold-value').textContent = rssiThreshold + ' dBm';
            renderDevices();
        }

        function onSightingsThresholdChange() {
            const slider = document.getElementById('sightings-threshold');
            sightingsThreshold = parseInt(slider.value, 10);
            document.getElementById('sightings-threshold-value').textContent = sightingsThreshold;
            renderDevices();
        }

        function buildDevicesUrl() {
            const params = new URLSearchParams();
            params.set('page', pagination.page);
            params.set('page_size', pagination.pageSize);
            params.set('filter', currentFilter);
            // A specific category is a deliberate browse: no time window and no
            // "unknowns" filter there.
            const viewingSpecificCategory = !(hideClassified || hideGrouped) && currentGroupId !== null && currentGroupId !== '__all__';
            if (!viewingSpecificCategory) {
                const seenSeconds = SEEN_WITHIN_LEVELS[seenWithinLevel - 1].seconds;
                if (seenSeconds > 0) params.set('active_within', String(seenSeconds));
            }
            if (hideClassified || hideGrouped) {
                if (hideClassified) params.set('hide_classified', '1');
                if (hideGrouped) params.set('hide_grouped', '1');
            } else if (currentGroupId !== null) {
                params.set('group_id', currentGroupId);
            }
            if (hideNameless && !viewingSpecificCategory) params.set('hide_nameless', '1');
            if (hideApple && !viewingSpecificCategory) params.set('hide_apple', '1');
            params.set('sort', sortState.column);
            params.set('direction', getServerSortDirection());

            const searchInput = document.getElementById('search');
            const searchTerm = searchInput ? searchInput.value.trim() : '';
            if (searchTerm) params.set('search', searchTerm);

            const firstSeenLevel = parseInt(document.getElementById('first-seen-slider').value, 10);
            if (firstSeenLevel > 1) {
                params.set('first_seen', FIRST_SEEN_LEVELS[firstSeenLevel - 2]);
            }

            return '/api/devices?' + params.toString();
        }

        // Levels 1-6 on the "First seen within" slider. Untouched (the
        // default) applies no filter at all -- only once the operator
        // actually drags it does it start narrowing to "first seen within
        // this window", same spirit as the Sightings/RSSI sliders but
        // those have a naturally permissive end (1 sighting / -100 dBm
        // effectively shows everyone); first-seen has no such end since
        // even the loosest window (30d) would hide long-established
        // devices, so it stays off until deliberately touched.
        const FIRST_SEEN_LEVELS = ['6h', '12h', '24h', '48h', '7d', '30d'];
        const FIRST_SEEN_LABELS = ['off', '6h', '12h', '24h', '48h', 'this week', 'this month'];

        function onFirstSeenSliderChange() {
            const level = parseInt(document.getElementById('first-seen-slider').value, 10);
            document.getElementById('first-seen-slider-value').textContent = FIRST_SEEN_LABELS[level - 1];
            pagination.page = 1;
            refreshDevices();
        }

        function queueDeviceRefresh(resetPage = false) {
            if (resetPage) pagination.page = 1;
            if (searchDebounceTimer) clearTimeout(searchDebounceTimer);
            searchDebounceTimer = setTimeout(() => {
                searchDebounceTimer = null;
                refreshDevices();
            }, 250);
        }

        function toggleViewMode() {
            compactView = !compactView;
            localStorage.setItem('bluewatch_compact_view', compactView);
            updateViewToggle();
            renderDevices();
        }

        function updateViewToggle() {
            const btn = document.getElementById('view-toggle');
            if (btn) {
                btn.innerHTML = compactView ? '◫ Detailed View' : '☰ Compact View';
            }
        }

        function toggleScreenshotMode() {
            screenshotMode = !screenshotMode;
            localStorage.setItem('bluewatch_screenshot_mode', screenshotMode);
            updateScreenshotToggle();
            renderDevices();
        }

        function updateScreenshotToggle() {
            const btn = document.getElementById('screenshot-toggle');
            if (btn) {
                btn.innerHTML = screenshotMode ? '📷 Screenshot Mode ON' : '📷 Screenshot Mode';
                btn.style.background = screenshotMode ? 'var(--accent-red)' : '';
                btn.style.color = screenshotMode ? 'white' : '';
            }
        }

        function toggleClickToOpen() {
            clickToOpen = !clickToOpen;
            localStorage.setItem('bluewatch_click_to_open', clickToOpen);
            updateClickToOpenToggle();
        }

        function updateClickToOpenToggle() {
            const btn = document.getElementById('click-to-open-toggle');
            if (btn) {
                btn.innerHTML = clickToOpen ? '👆 Click to Open ON' : '👆 Click to Open';
                btn.style.background = clickToOpen ? 'var(--accent-blue)' : '';
                btn.style.color = clickToOpen ? 'white' : '';
            }
        }

        let nameGroupsActive = false;

        function toggleNameGroups() {
            nameGroupsActive = !nameGroupsActive;
            const devicesEl = document.getElementById('devices-container');
            const groupsEl = document.getElementById('name-groups-container');
            if (devicesEl) devicesEl.style.display = nameGroupsActive ? 'none' : '';
            if (groupsEl) groupsEl.style.display = nameGroupsActive ? '' : 'none';
            const btn = document.getElementById('name-groups-toggle');
            if (btn) {
                btn.innerHTML = nameGroupsActive ? '🔗 Group by Name ON' : '🔗 Group by Name';
                btn.style.background = nameGroupsActive ? 'var(--accent-blue)' : '';
                btn.style.color = nameGroupsActive ? 'white' : '';
            }
            if (nameGroupsActive) loadNameGroups();
        }

        async function loadNameGroups() {
            const container = document.getElementById('name-groups-list');
            const countEl = document.getElementById('name-groups-count');
            if (!container) return;
            container.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">Loading...</div>';
            try {
                const response = await fetch('/api/name-groups');
                const data = await response.json();
                const groups = data.groups || [];
                if (countEl) {
                    countEl.style.display = '';
                    countEl.textContent = '· ' + groups.length + ' name' + (groups.length === 1 ? '' : 's');
                }
                if (groups.length === 0) {
                    container.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">No names are shared across multiple addresses.</div>';
                    return;
                }
                container.innerHTML = groups.map(renderNameGroup).join('');
            } catch (error) {
                container.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">Error loading name groups</div>';
            }
        }

        function renderNameGroup(g) {
            const name = obfuscateName(g.name) || '(unnamed)';
            const { text: lastSeen, tooltip: lastSeenTooltip } = formatLastSeen(g.last_seen);
            const vendor = g.vendor ? ' · ' + g.vendor : '';
            const randomized = g.randomized_count > 0
                ? '<span title="' + g.randomized_count + ' of ' + g.device_count + ' addresses are randomized" style="font-size: 0.65rem; color: var(--accent-amber); border: 1px solid var(--accent-amber); border-radius: 3px; padding: 0 0.3rem; margin-left: 0.5rem;">' + g.randomized_count + ' randomized</span>'
                : '';
            const members = (g.macs || []).map(mac => {
                const shownMac = isMacOSUUID(mac) ? obfuscateMAC(mac).substring(0, 13) + '...' : obfuscateMAC(mac);
                return '<div onclick="showDevice(\\'' + mac + '\\')" title="' + mac + '" style="font-family: monospace; font-size: 0.72rem; color: var(--text-secondary); padding: 0.25rem 0.5rem; border-bottom: 1px solid var(--border-color); cursor: pointer;">' + shownMac + '</div>';
            }).join('');
            return '<div style="margin-bottom: 1rem; border: 1px solid var(--border-color); border-radius: 6px; overflow: hidden;">' +
                '<div style="display: flex; justify-content: space-between; align-items: center; padding: 0.6rem 0.75rem; background: var(--bg-tertiary);">' +
                '<div style="min-width: 0;">' +
                '<span style="font-size: 0.85rem; color: var(--text-primary); font-weight: 600;">' + (g.type_icon || '') + ' ' + name + '</span>' + randomized +
                '<div style="font-size: 0.65rem; color: var(--text-muted);">' + g.device_count + ' addresses' + vendor + ' · ' + g.total_sightings + ' sightings · last seen <span title="' + lastSeenTooltip + '">' + lastSeen + '</span></div>' +
                '</div>' +
                '<span style="font-size: 1.1rem; font-weight: 700; color: var(--accent-blue); margin-left: 0.75rem;">' + g.device_count + '</span>' +
                '</div>' + members + '</div>';
        }

        function isMacOSUUID(addr) {
            return /^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$/.test(addr);
        }

        // Demo Mode: full redaction for public screenshots (all MACs zeroed,
        // names/vendors/categories swapped for generic placeholders) -- a
        // stronger version of Screenshot Mode's partial masking. Enable via
        // the browser console: localStorage.setItem('bluewatch_demo_mode','true'); location.reload();
        let demoMode = localStorage.getItem('bluewatch_demo_mode') === 'true' || new URLSearchParams(window.location.search).get('demo') === '1';
        const DEMO_NAMES = ['Guest Phone', 'Kitchen Speaker', 'Smart Plug', 'Wireless Headset', 'Fitness Tracker', 'Smart TV', 'Tablet', 'Car Bluetooth', 'IoT Sensor', 'Robot Vacuum', 'Doorbell Camera', 'Smart Watch', 'Bluetooth Mouse', 'Game Controller', 'E-bike Lock'];
        let demoNameCounter = 0;

        function obfuscateMAC(mac) {
            if (demoMode) return mac ? '00:00:00:00:00:00' : mac;
            if (!screenshotMode || !mac) return mac;
            // Handle macOS UUID-format addresses
            if (isMacOSUUID(mac)) {
                return mac.substring(0, 8) + '-XXXX-XXXX-XXXX-XXXXXXXXXXXX';
            }
            // Show first 2 octets, hide the rest: AA:BB:XX:XX:XX:XX
            const parts = mac.split(':');
            if (parts.length === 6) {
                return parts[0] + ':' + parts[1] + ':XX:XX:XX:XX';
            }
            return mac.substring(0, 5) + ':XX:XX:XX:XX';
        }

        function obfuscateName(name) {
            if (demoMode) return name ? DEMO_NAMES[(demoNameCounter++) % DEMO_NAMES.length] : name;
            if (!screenshotMode || !name) return name;
            // Show first 2 chars, then asterisks
            if (name.length <= 2) return '**';
            return name.substring(0, 2) + '*'.repeat(Math.min(name.length - 2, 8));
        }

        function showShortcutsModal() {
            document.getElementById('shortcuts-modal').classList.add('active');
        }

        function closeShortcutsModal() {
            document.getElementById('shortcuts-modal').classList.remove('active');
        }

        // Only the newest request may update the screen: a slower, older
        // request (e.g. the live "active now" refresh) finishing after the one
        // for the category just clicked used to put the full list back.
        // One fetch at a time: a refresh asked for while one is running is
        // queued and runs once it finishes. Dropping every reply that had a
        // newer request behind it meant that on a busy Pi, where a fetch
        // takes longer than the gap between live sightings, nothing was
        // ever drawn. A reply for filters that have since changed is not
        // drawn; the queued refresh fetches the new ones.
        let devicesRefreshBusy = false;
        let devicesRefreshAgain = false;
        async function refreshDevices() {
            if (devicesRefreshBusy) { devicesRefreshAgain = true; return; }
            devicesRefreshBusy = true;
            const url = buildDevicesUrl();
            try {
                const response = await fetch(url);
                const data = await response.json();
                if (url !== buildDevicesUrl()) { devicesRefreshAgain = true; return; }
                allDevices = data.devices || [];
                const knownMacs = new Set(allDevices.map(d => d.mac));
                selectedMacs = new Set([...selectedMacs].filter(mac => knownMacs.has(mac)));
                pagination.page = data.page || pagination.page;
                pagination.pageSize = data.page_size || pagination.pageSize;
                pagination.totalPages = data.total_pages || 1;
                pagination.totalMatching = data.total_matching || 0;
                pagination.hasPrev = !!data.has_prev;
                pagination.hasNext = !!data.has_next;
                localStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(pagination.pageSize));
                updateStats(data);
                updateFilterCounts(data.filter_counts);
                updatePaginationUI();
                if (!dateFilteredDevices) renderDevices();
                updateSelectionUI();
            } catch (error) {
                console.error('Scan error:', error);
            } finally {
                devicesRefreshBusy = false;
                if (devicesRefreshAgain) {
                    devicesRefreshAgain = false;
                    refreshDevices();
                }
            }
        }

        function updateStats(data) {
            // (Total units seen was removed from the header -- data.total
            // is still returned by the API but nothing displays it now.)
        }

        // ==================== Live sighting stream (SSE) ====================
        // /api/live-events pushes the instant a device is upserted from a
        // scan (daemon.py, right after db.upsert_device()) -- rather than
        // waiting up to the poll interval (setInterval(refreshDevices,...)
        // below) to notice it. Deliberately does NOT merge the pushed
        // device into allDevices client-side (that array is one server-
        // computed page under the current filter/sort -- blindly inserting
        // a device risks putting it somewhere it doesn't belong, e.g. past
        // a filter that would exclude it). Instead each push triggers a
        // debounced real refresh -- coalesces a burst of many devices from
        // one scan cycle into a single fetch instead of one per device --
        // so what's on screen is always server-truth, just fetched near-
        // instantly instead of on the next scheduled tick.
        let liveEventSource = null;
        let liveRefreshDebounce = null;
        function startLiveEventStream() {
            if (liveEventSource) return;
            liveEventSource = new EventSource('/api/live-events');
            liveEventSource.onmessage = () => {
                clearTimeout(liveRefreshDebounce);
                liveRefreshDebounce = setTimeout(() => {
                    refreshDevices();
                    loadPriorityDevices();
                }, 200);
            };
            // EventSource reconnects on its own after a drop/server
            // restart -- nothing to do here beyond letting it retry.
        }

        // ==================== Priority box (watched + type alerts) ====================
        // Always-visible box that surfaces watched devices and devices whose
        // type is on the Type-Based Alerts list (Config > Alerts), ignoring
        // whatever filters are active in the main table below -- so e.g. a
        // brand-new drone MAC still jumps out even if "Hide categorized" or
        // a First Seen filter would otherwise hide it.
        async function loadPriorityDevices() {
            try {
                const res = await fetch('/api/devices/priority');
                const data = await res.json();
                renderPriorityBox(data.devices || []);
            } catch (e) {
                console.error('Failed to load priority devices:', e);
            }
        }

        function renderPriorityBox(devices) {
            const box = document.getElementById('priority-box');
            const list = document.getElementById('priority-list');
            if (!box || !list) return;
            if (devices.length === 0) {
                box.style.display = 'none';
                return;
            }
            box.style.display = '';
            list.innerHTML = devices.map(d => {
                const name = obfuscateName(d.friendly_name || d.vendor || d.mac);
                const isSticky = !!d.alert_id;
                const isAlert = d.reason === 'type_alert';
                const star = '<span style="color:#f5c518;" title="Watched device">★</span>';
                const badge = isAlert
                    ? (d.watched ? star : '') + '<span style="color:#f59e0b; font-size:0.6rem; font-weight:600; letter-spacing:0.03em;" title="Type alert: ' + escapeHtml(d.type_label) + '">ALERT</span>'
                    : star;
                let when = '';
                if (isSticky) {
                    when = d.present
                        ? '<span style="font-size:0.6rem; color: var(--accent-green, #16a34a);">now</span>'
                        : '<span style="font-size:0.6rem; color: var(--text-muted);" title="Last seen ' + escapeHtml(new Date(d.last_seen).toLocaleString()) + '">gone · ' + escapeHtml(formatLastSeen(d.last_seen).text) + '</span>';
                }
                const close = isSticky
                    ? '<button type="button" class="priority-dismiss" title="Acknowledge and remove \u2014 I have seen this" aria-label="Acknowledge alert" onclick="dismissPriorityAlert(' + d.alert_id + ', event)">×</button>'
                    : '';
                return '<div onclick="showDevice(\\'' + d.mac + '\\')" style="cursor:pointer; position:relative; display:flex; align-items:center; gap:0.4rem; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 0.3rem ' + (close ? '1.6rem' : '0.6rem') + ' 0.3rem 0.6rem; font-size: 0.75rem;">'
                    + badge
                    + '<span class="type-badge ' + getTypeClass(d.device_type) + '" style="font-size:0.65rem; padding:0.1rem 0.35rem;">' + d.type_icon + '</span>'
                    + '<span>' + escapeHtml(name) + '</span>'
                    + when
                    + close
                    + '</div>';
            }).join('');
            const clearAll = document.getElementById('priority-clear-all');
            if (clearAll) clearAll.hidden = devices.filter(d => d.alert_id).length < 2;
        }

        async function dismissPriorityAlert(id, ev) {
            if (ev) ev.stopPropagation();
            try { await fetch('/api/priority/alerts/' + id + '/dismiss', { method: 'POST' }); } catch (e) {}
            loadPriorityDevices();
        }

        async function dismissAllPriorityAlerts() {
            try { await fetch('/api/priority/alerts/dismiss-all', { method: 'POST' }); } catch (e) {}
            loadPriorityDevices();
        }

        // ==================== Categories (sidebar tree) ====================
        let categoriesCache = [];

        async function loadCategories() {
            try {
                const res = await fetch('/api/groups');
                const data = await res.json();
                categoriesCache = data.groups || [];
                cachedGroups = categoriesCache;  // single source of truth -- see loadGroupsForDevice/loadGroupsForBulkSelect
                renderCategoryTree();
                loadCategoryStats();
            } catch (e) {
                console.error('Failed to load categories:', e);
            }
        }

        function groupOptionLabel(g) {
            if (g.parent_id) {
                const parent = cachedGroups.find(p => p.id === g.parent_id);
                return (parent ? parent.name + ' › ' : '') + g.name;
            }
            return g.name;
        }

        function renderCategoryTree() {
            if (dragInProgress) { redrawAfterDrag.tree = true; return; }
            const el = document.getElementById('categories-tree');
            if (!el) return;
            const topLevel = categoriesCache.filter(g => !g.parent_id);
            if (topLevel.length === 0) {
                el.innerHTML = '<div style="font-size: 0.75rem; color: var(--text-muted); padding: 0.5rem 0.25rem;">No categories yet</div>';
                return;
            }
            el.innerHTML = topLevel.map(g => renderCategoryNode(g)).join('');
        }

        // ---- Category stats (counts, presence, 24 h activity) ----
        let categoryStats = { groups: {}, views: {} };

        async function loadCategoryStats() {
            try {
                const res = await fetch('/api/categories/stats');
                if (!res.ok) return;
                categoryStats = await res.json();
                renderCategoryTree();
            } catch (e) { console.error('Category stats error:', e); }
        }

        // A category's numbers include its subcategories.
        function categoryAggregate(group) {
            const own = (categoryStats.groups || {})[String(group.id)] || { total: 0, present: 0, alerts: 0, activity: new Array(24).fill(0) };
            const agg = { total: own.total, present: own.present, alerts: own.alerts, activity: own.activity.slice() };
            categoriesCache.filter(g => g.parent_id === group.id).forEach(child => {
                const c = categoryAggregate(child);
                agg.total += c.total; agg.present += c.present; agg.alerts += c.alerts;
                c.activity.forEach((n, i) => { agg.activity[i] += n; });
            });
            return agg;
        }

        function activityStrip(activity) {
            const max = Math.max(1, ...activity);
            return '<span class="cat-strip" title="Devices seen per hour, last 24 h">' + activity.map((n, i) => {
                const level = n === 0 ? 0 : Math.max(1, Math.ceil((n / max) * 4));
                return '<i class="a' + level + '" title="' + n + ' devices"></i>';
            }).join('') + '</span>';
        }

        function renderCategoryNode(group, depth) {
            depth = depth || 0;
            const children = categoriesCache.filter(g => g.parent_id === group.id);
            const childrenHtml = children.length
                ? '<div class="category-children">' + children.map(c => renderCategoryNode(c, depth + 1)).join('') + '</div>'
                : '';
            const isActive = currentGroupId === group.id;
            const st = categoryAggregate(group);
            const dots = (st.present > 0 ? '<i class="cat-dot now" title="' + st.present + ' here now"></i>' : '') +
                (st.alerts ? '<i class="cat-dot alert" title="' + st.alerts + ' open alert(s)"></i>' : '');
            return (
                '<div class="category-node cat-tile' + (depth ? ' cat-child' : '') + (isActive ? ' active' : '') + '" style="padding-left:' + (0.3 + depth * 0.7) + 'rem" draggable="true" data-id="' + group.id + '" ' +
                'ondragstart="onCategoryDragStart(event, ' + group.id + ')" ' +
                'ondragover="onCategoryDragOver(event)" ' +
                'ondragleave="onCategoryDragLeave(event)" ' +
                'ondrop="onCategoryDrop(event, ' + group.id + ')">' +
                '<span class="cat-body" onclick="selectCategory(' + group.id + ')" title="' + escapeHtml(obfuscateName(group.name)) + '">' +
                '<span class="cat-name">' + escapeHtml(obfuscateName(group.name)) + '</span>' +
                activityStrip(st.activity) +
                '</span>' +
                '<span class="cat-count">' + st.total + '</span>' +
                '<span class="cat-dots">' + dots + '</span>' +
                '</div>' + childrenHtml
            );
        }

        function selectCategory(groupId) {
            currentGroupId = (currentGroupId === groupId) ? null : groupId;
            currentFilter = 'all';
            // Picking a specific category and hiding all categorized devices
            // are contradictory -- the category selection wins, and the
            // checkbox unchecking itself makes that visible instead of the
            // click silently doing nothing.
            setHideClassified(false);
            setHideGrouped(false);
            const allBtn = document.getElementById('all-devices-btn');
            if (allBtn) allBtn.classList.remove('active');
            renderCategoryTree();
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function showAllDevices() {
            currentGroupId = '__all__';
            currentFilter = 'all';
            setHideClassified(false);
            setHideGrouped(false);
            renderCategoryTree();
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function setHideClassified(value) {
            hideClassified = value;
            localStorage.setItem('bluewatch_hide_classified', hideClassified);
            const checkbox = document.getElementById('hide-classified-toggle');
            if (checkbox) checkbox.checked = value;
        }

        function toggleHideClassified() {
            const checkbox = document.getElementById('hide-classified-toggle');
            setHideClassified(checkbox ? checkbox.checked : false);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function setHideGrouped(value) {
            hideGrouped = value;
            localStorage.setItem('bluewatch_hide_grouped', hideGrouped);
            const checkbox = document.getElementById('hide-grouped-toggle');
            if (checkbox) checkbox.checked = value;
        }

        function toggleHideGrouped() {
            const checkbox = document.getElementById('hide-grouped-toggle');
            setHideGrouped(checkbox ? checkbox.checked : false);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function escapeHtml(s) {
            const d = document.createElement('div');
            d.textContent = s;
            return d.innerHTML;
        }

        // Apple Continuity "Nearby Info" live activity snapshot (screen
        // on/idle/driving, etc.) -- only shown when the device has ever
        // produced one (Apple devices only) and it's recent enough to
        // still reflect current state rather than something stale from
        // long before the device was last even seen.
        function appleActivityHtml(d) {
            if (!d.apple_activity || !d.apple_activity_at) return '';
            const ageMs = Date.now() - new Date(d.apple_activity_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const a = d.apple_activity;
            let screenLabel = 'unknown';
            let screenColor = 'var(--text-muted)';
            if (a.screen_on === true) { screenLabel = 'on'; screenColor = '#16a34a'; }
            else if (a.screen_on === false) { screenLabel = 'off'; screenColor = '#555'; }
            let line = 'Screen: <span style="color:' + screenColor + ';">' + screenLabel + '</span> — ' + escapeHtml(a.activity || '');
            const extras = [];
            if (a.wifi_on === true) extras.push('WiFi on');
            if (a.watch_locked === true) extras.push('Watch locked');
            if (a.airdrop_receiving === true) extras.push('AirDrop on');
            if (extras.length) line += ' (' + extras.join(', ') + ')';
            return '<div class="detail-item full"><div class="detail-label">Apple Activity (live)</div><div class="detail-value" style="font-size:0.8rem;">' + line + '</div></div>';
        }

        // Samsung VD-family power state (TV/AV/monitor/fridge) -- same
        // live/recent-only treatment as appleActivityHtml above.
        function samsungStatusHtml(d) {
            if (!d.samsung_status || !d.samsung_status_at) return '';
            const ageMs = Date.now() - new Date(d.samsung_status_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const s = d.samsung_status;
            const powerColors = { on: '#16a34a', standby: '#d97706', off: '#555' };
            const color = powerColors[s.power] || 'var(--text-muted)';
            const line = escapeHtml(s.device_class || 'device') + ': <span style="color:' + color + ';">' + escapeHtml(s.power || 'unknown') + '</span>';
            return '<div class="detail-item full"><div class="detail-label">Samsung Status (live)</div><div class="detail-value" style="font-size:0.8rem;">' + line + '</div></div>';
        }

        // Fast Pair Battery Notification (earbuds/case) -- same
        // live/recent-only treatment as appleActivityHtml above.
        function fastpairBatteryHtml(d) {
            if (!d.fastpair_battery || !d.fastpair_battery_at) return '';
            const ageMs = Date.now() - new Date(d.fastpair_battery_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const b = d.fastpair_battery;
            const labels = { left: 'L', right: 'R', case: 'Case' };
            const parts = [];
            for (const key of ['left', 'right', 'case']) {
                const comp = b[key];
                if (!comp) continue;
                let seg = labels[key] + ' ' + (comp.pct === null || comp.pct === undefined ? '?' : comp.pct + '%');
                if (comp.charging) seg += '⚡';
                parts.push(seg);
            }
            if (!parts.length) return '';
            return '<div class="detail-item full"><div class="detail-label">Battery (live)</div><div class="detail-value" style="font-size:0.8rem;">' + parts.join(' · ') + '</div></div>';
        }

        // ASTM F3411/OpenDroneID Remote ID -- same live/recent-only
        // treatment as appleActivityHtml above. Only one ASTM message
        // type arrives per advertisement (Basic ID, Location, Self ID,
        // System, or Operator ID), so this renders whatever the most
        // recent sighting happened to carry, not an accumulated picture.
        function droneStateHtml(d) {
            if (!d.drone_state || !d.drone_state_at) return '';
            const ageMs = Date.now() - new Date(d.drone_state_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const s = d.drone_state;
            const parts = [];
            if (s.uas_id) parts.push('UAS ID ' + escapeHtml(s.uas_id) + (s.ua_type ? ' (' + escapeHtml(s.ua_type) + ')' : ''));
            if (s.maker) parts.push(escapeHtml(s.maker));
            if (s.latitude !== undefined && s.longitude !== undefined) {
                let pos = 'Position ' + s.latitude + ', ' + s.longitude;
                if (s.altitude_m !== undefined) pos += ' @ ' + s.altitude_m + 'm';
                parts.push(pos);
            }
            if (s.status) parts.push('Status: ' + escapeHtml(s.status));
            if (s.self_id) parts.push('"' + escapeHtml(s.self_id) + '"');
            if (s.operator_latitude !== undefined && s.operator_longitude !== undefined) {
                let op = 'Operator @ ' + s.operator_latitude + ', ' + s.operator_longitude;
                if (s.operator_altitude_m !== undefined) op += ' @ ' + s.operator_altitude_m + 'm';
                if (s.operator_location) op += ' (' + escapeHtml(s.operator_location) + ')';
                parts.push(op);
            }
            if (s.eu_category || s.eu_class) parts.push('EU ' + escapeHtml([s.eu_category, s.eu_class].filter(Boolean).join(' ')));
            if (s.operator_id) parts.push('Operator ID ' + escapeHtml(s.operator_id));
            if (s.auth_type) parts.push('Auth: ' + escapeHtml(s.auth_type) + ' (page ' + escapeHtml(s.auth_page) + (s.auth_last_page !== undefined ? '/' + escapeHtml(s.auth_last_page) : '') + ')' + (s.auth_time ? ' ' + new Date(s.auth_time).toLocaleString() : '') + ', not verified');
            if (!parts.length) return '';
            return '<div class="detail-item full"><div class="detail-label">Drone Remote ID (live)</div><div class="detail-value" style="font-size:0.8rem;">' + parts.join(' · ') + '</div></div>';
        }

        // Sub-GHz (rtl_433) sensor readings -- TPMS, weather stations, etc.
        // Unlike drone_state above there's no fixed schema (rtl_433 has
        // 200+ protocols, each with its own fields), so this formats
        // whatever numeric/boolean fields showed up generically rather
        // than naming each one -- still readable, since field names are
        // already things like temperature_C or battery_ok.
        function rfStateHtml(d) {
            if (!d.rf_state || !d.rf_state_at) return '';
            const ageMs = Date.now() - new Date(d.rf_state_at).getTime();
            if (ageMs > 30 * 60 * 1000) return '';
            const unitFor = k => {
                if (/_C$/.test(k)) return '°C';
                if (/_F$/.test(k)) return '°F';
                if (/_hPa$/.test(k)) return ' hPa';
                if (/_kPa$/.test(k)) return ' kPa';
                if (/_km_h$/.test(k)) return ' km/h';
                if (/_mm$/.test(k)) return ' mm';
                if (/_mph$/.test(k)) return ' mph';
                if (/_V$/.test(k)) return ' V';
                if (/_m_s$/.test(k)) return ' m/s';
                if (/_m$/.test(k)) return ' m';
                if (/_deg$/.test(k)) return '°';
                if (k === 'humidity') return '%';
                return '';
            };
            const nameFor = k => k.replace(/_(ok|C|F|hPa|kPa|km_h|mm|mph|V|m_s|m|deg|s|dB|dBm|Hz|kHz|MHz|W|kWh|lux|in|inHg|ms)$/, '').replace(/_/g, ' ')
                .replace(/\\b\\w/g, c => c.toUpperCase());
            const parts = [];
            for (const [k, v] of Object.entries(d.rf_state)) {
                if (v === null || v === undefined || typeof v === 'object') continue;
                let val = v;
                if (k.endsWith('_ok')) val = v ? 'OK' : 'LOW';
                else if (typeof v === 'boolean') val = v ? 'yes' : 'no';
                parts.push(escapeHtml(nameFor(k)) + ': ' + escapeHtml(String(val)) + unitFor(k));
            }
            if (!parts.length) return '';
            return '<div class="detail-item full"><div class="detail-label">' + (d.bt_type === 'wifi' ? 'Wi-Fi (live)' : 'Sub-GHz reading (live)') + '</div><div class="detail-value" style="font-size:0.8rem;">' + parts.join(' · ') + '</div></div>';
        }

        // DULT (Detecting Unwanted Location Trackers) -- network_id is a
        // raw registered number (the IETF spec doesn't publish the id->name
        // table), near_owner is the accessory's own live self-assessment.
        // Flock/Axon/Raven radio clues graded low/medium/high by how specific
        // and corroborated they are (classifier.surveillance_evidence). Not a
        // probability: names can be spoofed and an OUI only names the radio.
        // Several fixed-address units from the same maker numbered in a row
        // (db.get_address_run): likely one batch, e.g. one installer's cameras.
        function addressRunHtml(d) {
            const r = d.address_run;
            if (!r || !r.units) return '';
            return '<div class="detail-item full"><div class="detail-label">Rollout clue</div><div class="detail-value" style="font-size:0.8rem;">'
                + r.units + ' units with near-consecutive addresses (' + escapeHtml(r.first) + ' \u2013 ' + escapeHtml(r.last)
                + '), seen in the last ' + r.days + ' days. Usually one batch: one installer, fleet or building.</div></div>';
        }

        function surveillanceHtml(d) {
            const s = d.surveillance;
            if (!s) return '';
            const color = s.level === 'high' ? 'var(--accent-red, #f85149)'
                : s.level === 'medium' ? 'var(--accent-orange, #d29922)' : 'var(--text-secondary, #8b949e)';
            return '<div class="detail-item full"><div class="detail-label">Surveillance clues</div><div class="detail-value" style="font-size:0.8rem;">'
                + escapeHtml(s.vendor) + ' · <span style="color: ' + color + ';">' + escapeHtml(s.level) + '</span> · '
                + s.evidence.map(escapeHtml).join(' + ') + '</div></div>';
        }

        function dultStateHtml(d) {
            if (!d.dult_state || !d.dult_state_at) return '';
            const ageMs = Date.now() - new Date(d.dult_state_at).getTime();
            if (ageMs > 30 * 60 * 1000) return '';
            const s = d.dult_state;
            const status = s.near_owner
                ? '<span style="color: var(--accent-green, #3fb950);">near owner</span>'
                : '<span style="color: var(--accent-red, #f85149);">separated</span>';
            return '<div class="detail-item full"><div class="detail-label">DULT tracker (live)</div><div class="detail-value" style="font-size:0.8rem;">' + status + ' · network ID ' + escapeHtml(s.network_id) + '</div></div>';
        }

        // Open advertisement formats decoded server-side (advdecode.py):
        // each block is a title plus label/value rows, and an optional chip.
        function advStateHtml(d) {
            if (!Array.isArray(d.adv_state) || !d.adv_state_at) return '';
            const ageMs = Date.now() - new Date(d.adv_state_at).getTime();
            if (ageMs > 30 * 60 * 1000) return '';
            return d.adv_state.map(b => {
                if (!b || !Array.isArray(b.rows)) return '';
                const chip = b.chip ? '<span style="color: ' + (b.alert ? 'var(--accent-red, #f85149)' : 'var(--accent-green, #3fb950)') + ';">' + escapeHtml(b.chip) + '</span> · ' : '';
                const rows = b.rows.map(r => escapeHtml(String(r[0])) + ': ' + escapeHtml(String(r[1]))).join(' · ');
                return '<div class="detail-item full"><div class="detail-label">' + escapeHtml(b.title || 'Advertisement') + ' (live)</div><div class="detail-value" style="font-size:0.8rem;">' + chip + rows + '</div></div>';
            }).join('');
        }

        function showNewCategory() {
            document.getElementById('new-cat-link').hidden = true;
            const input = document.getElementById('new-category-name');
            input.hidden = false;
            input.focus();
        }

        function hideNewCategory() {
            const input = document.getElementById('new-category-name');
            if (!input || input.hidden) return;
            input.hidden = true;
            input.value = '';
            document.getElementById('new-cat-link').hidden = false;
        }

        function newCategoryKey(ev) {
            if (ev.key === 'Enter') { ev.preventDefault(); createCategory(); }
            else if (ev.key === 'Escape') { hideNewCategory(); }
        }

        async function createCategory() {
            const input = document.getElementById('new-category-name');
            const name = (input.value || '').trim();
            if (!name) return;
            try {
                await fetch('/api/groups', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, color: '#3b82f6', icon: '📁' }),
                });
                input.value = '';
                hideNewCategory();
                await loadCategories();
            } catch (e) {
                console.error('Failed to create category:', e);
            }
        }

        async function deleteCategory(groupId) {
            if (!confirm('Delete this category? Devices in it revert to Unknown; subcategories are promoted to top-level.')) return;
            try {
                await fetch('/api/groups/' + groupId, { method: 'DELETE' });
                await loadCategories();
            } catch (e) {
                console.error('Failed to delete category:', e);
            }
        }

        let draggedCategoryId = null;
        let draggedDeviceMac = null;

        // While something is being dragged, the category tree and the device
        // list must not be redrawn: replacing the dragged row or the folder
        // under the pointer cancels the drop (the live refreshes do that every
        // few seconds). Redraws wait until the drag ends.
        var dragInProgress = false;
        var redrawAfterDrag = { tree: false, devices: false };
        document.addEventListener('dragstart', () => { dragInProgress = true; });
        document.addEventListener('dragend', () => {
            dragInProgress = false;
            if (redrawAfterDrag.tree) { redrawAfterDrag.tree = false; renderCategoryTree(); }
            if (redrawAfterDrag.devices) { redrawAfterDrag.devices = false; renderDevices(); }
        });

        function onCategoryDragStart(event, groupId) {
            draggedCategoryId = groupId;
            draggedDeviceMac = null;
            event.dataTransfer.effectAllowed = 'move';
        }

        function onDeviceDragStart(event, mac) {
            draggedDeviceMac = mac;
            draggedCategoryId = null;
            event.dataTransfer.effectAllowed = 'move';
        }

        function onCategoryDragOver(event) {
            event.preventDefault();
            event.currentTarget.classList.add('category-drop-target');
        }

        function onCategoryDragLeave(event) {
            event.currentTarget.classList.remove('category-drop-target');
        }

        async function onCategoryDrop(event, targetGroupId) {
            event.preventDefault();
            event.stopPropagation();
            event.currentTarget.classList.remove('category-drop-target');

            if (draggedDeviceMac !== null) {
                const mac = draggedDeviceMac;
                draggedDeviceMac = null;
                try {
                    await fetch('/api/device/' + encodeURIComponent(mac) + '/group', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: targetGroupId }),
                    });
                    await refreshDevices();
                } catch (e) {
                    console.error('Failed to assign device to category:', e);
                }
                return;
            }

            if (draggedCategoryId === null || draggedCategoryId === targetGroupId) return;
            try {
                const res = await fetch('/api/groups/' + draggedCategoryId + '/reparent', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ parent_id: targetGroupId }),
                });
                if (!res.ok) {
                    const err = await res.json();
                    alert(err.error || 'Could not nest that category there');
                }
                draggedCategoryId = null;
                await loadCategories();
            } catch (e) {
                console.error('Failed to reparent category:', e);
            }
        }

        function updateFilterCounts(serverCounts = null) {
            const counts = serverCounts || { all: 0, watched: 0, phone: 0, laptop: 0, audio: 0, smart: 0, unknown: 0 };
            if (!serverCounts) {
                allDevices.forEach(d => {
                    counts.all++;
                    if (d.watched) counts.watched++;
                    if (d.device_type === 'phone') counts.phone++;
                    else if (d.device_type === 'laptop' || d.device_type === 'computer') counts.laptop++;
                    else if (d.device_type === 'audio' || d.device_type === 'speaker') counts.audio++;
                    else if (d.device_type === 'smart') counts.smart++;
                    else if (d.device_type === 'unknown') counts.unknown++;
                });
            }
            Object.keys(counts).forEach(k => {
                const el = document.getElementById('count-' + k);
                if (el) el.textContent = counts[k];
            });
        }

        // Date/time fields are plain text "dd.mm.yyyy hh:mm" (no calendar widget):
        // digits are typed, dots / space / colon are inserted automatically.
        function maskDateTime(el) {
            const d = el.value.replace(/\\D/g, '').slice(0, 12);
            let out = d.slice(0, 2);
            if (d.length > 2) out += '.' + d.slice(2, 4);
            if (d.length > 4) out += '.' + d.slice(4, 8);
            if (d.length > 8) out += ' ' + d.slice(8, 10);
            if (d.length > 10) out += ':' + d.slice(10, 12);
            el.value = out;
        }

        // "dd.mm.yyyy[ hh:mm]" -> "yyyy-mm-ddThh:mm"; '' when empty; null when invalid.
        function parseDateTimeText(text) {
            const t = (text || '').trim();
            if (!t) return '';
            const m = t.match(/^(\\d{2})\\.(\\d{2})\\.(\\d{4})(?: (\\d{2}):(\\d{2}))?$/);
            if (!m) return null;
            const [, dd, mm, yyyy, hh = '00', mi = '00'] = m;
            if (+mm < 1 || +mm > 12 || +dd < 1 || +dd > 31 || +hh > 23 || +mi > 59) return null;
            return yyyy + '-' + mm + '-' + dd + 'T' + hh + ':' + mi;
        }

        function formatDateTimeText(date) {
            const pad = n => String(n).padStart(2, '0');
            return pad(date.getDate()) + '.' + pad(date.getMonth() + 1) + '.' + date.getFullYear() +
                ' ' + pad(date.getHours()) + ':' + pad(date.getMinutes());
        }

        async function searchByDateRange() {
            const startInput = parseDateTimeText(document.getElementById('search-start').value);
            const endInput = parseDateTimeText(document.getElementById('search-end').value);
            if (startInput === null || endInput === null) {
                alert('Use the format dd.mm.yyyy hh:mm, for example 19.09.2026 14:30');
                return;
            }
            if (!startInput && !endInput) { clearDateFilters(); return; }
            if (!startInput && !endInput) { clearDateFilters(); return; }
            try {
                let url = '/api/search?';
                if (startInput) url += 'start=' + encodeURIComponent(new Date(startInput).toISOString()) + '&';
                if (endInput) url += 'end=' + encodeURIComponent(new Date(endInput).toISOString());
                const response = await fetch(url);
                const data = await response.json();
                if (!response.ok) {
                    alert('Date query failed: ' + (data.error || response.status));
                    return;
                }
                dateFilteredDevices = data.devices || [];
                selectedMacs.clear();
                lastSelectedIndex = null;
                updatePaginationUI();
                renderDevices();
                if (dateFilteredDevices.length === 0) {
                    alert('No devices had a sighting in that date range.');
                }
            } catch (error) {
                console.error('Query error:', error);
                alert('Date query failed: ' + error.message);
            }
        }

        function clearSearchAll() {
            document.getElementById('search').value = '';
            clearDateFilters();
        }

        function clearDateFilters() {
            document.getElementById('search-start').value = '';
            document.getElementById('search-end').value = '';
            dateFilteredDevices = null;
            updatePaginationUI();
            refreshDevices();
        }

        function resetSort() {
            sortState = { ...defaultSortState };
            updateSortIndicators();
            if (dateFilteredDevices !== null) {
                renderDevices();
                return;
            }
            pagination.page = 1;
            refreshDevices();
        }

        function sortLongest() {
            sortState = {column: 'longest', direction: 'desc'};
            updateSortIndicators();
            if (dateFilteredDevices !== null) { renderDevices(); return; }
            pagination.page = 1;
            refreshDevices();
        }

        function setSort(column) {
            if (sortState.column === column) {
                sortState.direction = sortState.direction === 'asc' ? 'desc' : 'asc';
            } else {
                sortState.column = column;
                sortState.direction = 'asc';
            }
            updateSortIndicators();
            if (dateFilteredDevices !== null) {
                renderDevices();
                return;
            }
            pagination.page = 1;
            refreshDevices();
        }

        function updatePaginationUI() {
            const pageInfo = document.getElementById('page-info');
            const prevBtn = document.getElementById('prev-page-btn');
            const nextBtn = document.getElementById('next-page-btn');
            const pageNumbers = document.getElementById('page-numbers');
            const pageSizeSelect = document.getElementById('page-size-select');
            if (!pageInfo || !prevBtn || !nextBtn || !pageNumbers) return;
            if (pageSizeSelect) {
                pageSizeSelect.value = String(pagination.pageSize);
            }

            const paginationCenter = document.querySelector('.pagination-center');
            const paginationRight = document.querySelector('.pagination-right');

            if (dateFilteredDevices !== null) {
                pageInfo.textContent = 'Date range query — showing all ' + dateFilteredDevices.length + ' matching devices (no paging)';
                if (paginationCenter) paginationCenter.style.display = 'none';
                if (paginationRight) paginationRight.style.display = 'none';
                return;
            }

            if (paginationCenter) paginationCenter.style.display = '';
            if (paginationRight) paginationRight.style.display = '';
            pageInfo.textContent = 'Page ' + pagination.page + '/' + Math.max(1, pagination.totalPages);
            prevBtn.disabled = !pagination.hasPrev;
            nextBtn.disabled = !pagination.hasNext;
            if (pageSizeSelect) pageSizeSelect.disabled = false;
            renderPageNumbers(pageNumbers);
        }

        function getPageTokens(totalPages, currentPage) {
            if (totalPages <= 7) {
                return Array.from({ length: totalPages }, (_, i) => i + 1);
            }

            const tokens = [1];
            let start = Math.max(2, currentPage - 1);
            let end = Math.min(totalPages - 1, currentPage + 1);

            if (currentPage <= 3) {
                start = 2;
                end = 4;
            } else if (currentPage >= totalPages - 2) {
                start = totalPages - 3;
                end = totalPages - 1;
            }

            if (start > 2) tokens.push('…');
            for (let page = start; page <= end; page++) tokens.push(page);
            if (end < totalPages - 1) tokens.push('…');
            tokens.push(totalPages);

            return tokens;
        }

        function renderPageNumbers(container) {
            const totalPages = Math.max(1, pagination.totalPages);
            const currentPage = Math.min(Math.max(1, pagination.page), totalPages);
            const tokens = getPageTokens(totalPages, currentPage);

            container.innerHTML = tokens.map(token => {
                if (typeof token !== 'number') {
                    return '<span class="page-ellipsis">' + token + '</span>';
                }

                const activeClass = token === currentPage ? ' active' : '';
                return (
                    '<button class="btn page-number-btn' + activeClass + '"' +
                    ' onclick="goToPage(' + token + ')">' +
                    token +
                    '</button>'
                );
            }).join('');
        }

        function goToPage(page) {
            if (dateFilteredDevices !== null) return;
            const targetPage = Math.max(1, Math.min(page, pagination.totalPages));
            if (targetPage === pagination.page) return;
            pagination.page = targetPage;
            selectedMacs.clear();
            lastSelectedIndex = null;
            refreshDevices();
        }

        function changePage(delta) {
            if (dateFilteredDevices !== null) return;
            const nextPage = pagination.page + delta;
            goToPage(nextPage);
        }

        function changePageSize(value) {
            const nextPageSize = normalizePageSize(value);
            if (nextPageSize === pagination.pageSize) return;
            pagination.pageSize = nextPageSize;
            localStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(nextPageSize));
            pagination.page = 1;
            selectedMacs.clear();
            lastSelectedIndex = null;

            if (dateFilteredDevices !== null) {
                updatePaginationUI();
                return;
            }
            refreshDevices();
        }

        function updateSortIndicators() {
            document.querySelectorAll('.device-table th.sortable').forEach(th => {
                const indicator = th.querySelector('.sort-indicator');
                if (!indicator) return;
                const isActive = th.dataset.sort === sortState.column;
                th.classList.toggle('active', isActive);
                if (!isActive) {
                    indicator.textContent = '';
                } else {
                    indicator.textContent = sortState.direction === 'asc' ? '▲' : '▼';
                }
            });
        }

        function getSortValue(device, column) {
            switch (column) {
                case 'class':
                    return (device.type_label || device.device_type || '').toLowerCase();
                case 'mac':
                    return (device.mac || '').toLowerCase();
                case 'vendor':
                    return (device.vendor || '').toLowerCase();
                case 'identifier':
                    return (device.friendly_name || '').toLowerCase();
                case 'sightings':
                    return Number.isFinite(device.total_sightings) ? device.total_sightings : -1;
                case 'longest':
                    return (device.first_seen && device.last_seen)
                        ? new Date(device.last_seen).getTime() - new Date(device.first_seen).getTime() : -1;
                case 'rssi':
                    return Number.isFinite(device.last_rssi) ? device.last_rssi : null;
                case 'last_seen':
                    // Raw timestamp (ms since epoch) so normal asc/desc sorting is
                    // intuitive: desc = highest timestamp = most recent first.
                    // Undated devices sort as the oldest possible value.
                    return device.last_seen ? new Date(device.last_seen).getTime() : Number.NEGATIVE_INFINITY;
                case 'group':
                    return (device.group_name || '').toLowerCase();
                default:
                    return '';
            }
        }

        function applySort(devices) {
            const sorted = [...devices];
            const direction = sortState.direction === 'asc' ? 1 : -1;
            sorted.sort((a, b) => {
                const aVal = getSortValue(a, sortState.column);
                const bVal = getSortValue(b, sortState.column);
                if (aVal === null && bVal === null) return 0;
                if (aVal === null) return 1;
                if (bVal === null) return -1;
                if (aVal < bVal) return -1 * direction;
                if (aVal > bVal) return 1 * direction;
                return 0;
            });
            return sorted;
        }

        function updateSelectionUI() {
            const selectedCount = selectedMacs.size;
            const summary = document.getElementById('selected-count');
            if (summary) {
                if (selectedCount > 0) {
                    summary.style.display = 'inline';
                    summary.textContent = '· ' + selectedCount + ' selected';
                } else {
                    summary.style.display = 'none';
                    summary.textContent = '';
                }
            }

            updateSelectAllCheckbox();
            updateBulkActionState();
        }

        function updateSelectAllCheckbox() {
            const checkbox = document.getElementById('select-all-checkbox');
            if (!checkbox) return;
            if (!currentVisibleDevices || currentVisibleDevices.length === 0) {
                checkbox.checked = false;
                checkbox.indeterminate = false;
                checkbox.disabled = true;
                return;
            }
            checkbox.disabled = false;
            const selectedVisibleCount = currentVisibleDevices.filter(d => selectedMacs.has(d.mac)).length;
            checkbox.checked = selectedVisibleCount > 0 && selectedVisibleCount === currentVisibleDevices.length;
            checkbox.indeterminate = selectedVisibleCount > 0 && selectedVisibleCount < currentVisibleDevices.length;
        }

        function updateBulkActionState() {
            const hasSelection = selectedMacs.size > 0;
            const bulkGroupSelect = document.getElementById('bulk-group-select');
            const bulkGroupApply = document.getElementById('bulk-group-apply');
            const bulkWatchSelect = document.getElementById('bulk-watch-select');
            const bulkWatchApply = document.getElementById('bulk-watch-apply');
            const clearBtn = document.getElementById('clear-selection-btn');

            if (bulkGroupSelect) bulkGroupSelect.disabled = !hasSelection;
            if (bulkGroupApply) bulkGroupApply.disabled = !hasSelection;
            if (bulkWatchSelect) bulkWatchSelect.disabled = !hasSelection;
            if (bulkWatchApply) bulkWatchApply.disabled = !hasSelection;
            if (clearBtn) clearBtn.disabled = !hasSelection;
        }

        function clearSelection() {
            selectedMacs.clear();
            lastSelectedIndex = null;
            renderDevices();
        }

        function toggleSelectAllVisible() {
            if (!currentVisibleDevices || currentVisibleDevices.length === 0) return;
            const allSelected = currentVisibleDevices.every(d => selectedMacs.has(d.mac));
            if (allSelected) {
                currentVisibleDevices.forEach(d => selectedMacs.delete(d.mac));
            } else {
                currentVisibleDevices.forEach(d => selectedMacs.add(d.mac));
            }
            renderDevices();
        }

        function toggleRowCheckbox(event, mac, index) {
            event.stopPropagation();
            if (event.target.checked) {
                selectedMacs.add(mac);
            } else {
                selectedMacs.delete(mac);
            }
            lastSelectedIndex = index;
            renderDevices();
        }

        function handleRowClick(event, mac, index) {
            if (event.target && event.target.closest('input.row-select-checkbox')) return;
            const isCtrl = event.ctrlKey || event.metaKey;
            const isShift = event.shiftKey;

            if (isShift && lastSelectedIndex !== null && currentVisibleDevices.length > 0) {
                const start = Math.max(0, Math.min(lastSelectedIndex, index));
                const end = Math.min(currentVisibleDevices.length - 1, Math.max(lastSelectedIndex, index));
                if (!isCtrl) selectedMacs.clear();
                for (let i = start; i <= end; i++) {
                    selectedMacs.add(currentVisibleDevices[i].mac);
                }
            } else if (isCtrl) {
                if (selectedMacs.has(mac)) {
                    selectedMacs.delete(mac);
                } else {
                    selectedMacs.add(mac);
                }
            } else {
                if (selectedMacs.has(mac)) {
                    selectedMacs.delete(mac);
                } else {
                    selectedMacs.clear();
                    selectedMacs.add(mac);
                }
            }

            lastSelectedIndex = index;
            // Delay renderDevices so the dblclick event can fire on the original
            // <tr> element before innerHTML replaces it. Without this delay,
            // the first click destroys the row and dblclick never fires.
            if (rowClickTimer) clearTimeout(rowClickTimer);
            rowClickTimer = setTimeout(() => { rowClickTimer = null; renderDevices(); }, 250);
        }

        function getContrastColor(hexColor) {
            if (!hexColor) return 'var(--text-primary)';
            // Remove # if present
            const hex = hexColor.replace('#', '');
            // Parse RGB values
            const r = parseInt(hex.substr(0, 2), 16);
            const g = parseInt(hex.substr(2, 2), 16);
            const b = parseInt(hex.substr(4, 2), 16);
            // Calculate relative luminance
            const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
            // Return black for light backgrounds, white for dark
            return luminance > 0.5 ? '#000000' : '#ffffff';
        }

        function renderDevices() {
            if (dragInProgress) { redrawAfterDrag.devices = true; return; }
            const tbody = document.getElementById('device-list');
            const sourceDevices = dateFilteredDevices !== null ? dateFilteredDevices : allDevices;
            // Devices with no recent RSSI reading are never hidden by the threshold.
            let visibleDevices = sourceDevices.filter(d =>
                (d.last_rssi == null || d.last_rssi >= rssiThreshold) &&
                (d.total_sightings == null || d.total_sightings >= sightingsThreshold)
            );

            if (dateFilteredDevices !== null) {
                const searchTerm = document.getElementById('search').value.toLowerCase();
                visibleDevices = sourceDevices.filter(d => {
                    if (currentFilter === 'watched') {
                        if (!d.watched) return false;
                    } else if (currentFilter === 'laptop') {
                        if (d.device_type !== 'laptop' && d.device_type !== 'computer') return false;
                    } else if (currentFilter !== 'all' && d.device_type !== currentFilter) {
                        return false;
                    }
                    if (searchTerm) {
                        const searchable = [d.mac, d.vendor, d.friendly_name].join(' ').toLowerCase();
                        if (!searchable.includes(searchTerm)) return false;
                    }
                    return true;
                });
                visibleDevices = applySort(visibleDevices);
                const visibleCountEl = document.getElementById('visible-count');
                if (visibleCountEl) visibleCountEl.textContent = visibleDevices.length;
            } else {
                const visibleCountEl = document.getElementById('visible-count');
                if (visibleCountEl) visibleCountEl.textContent = pagination.totalMatching || visibleDevices.length;
            }

            currentVisibleDevices = visibleDevices;

            if (visibleDevices.length === 0) {
                tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; padding: 2rem; color: var(--text-muted);">No targets match criteria</td></tr>';
                updateSelectionUI();
                return;
            }

            tbody.innerHTML = visibleDevices.map((d, index) => {
                const typeClass = getTypeClass(d.device_type);
                const { text: lastSeen, tooltip: lastSeenTooltip } = formatLastSeen(d.last_seen);
                const isRecent = isRecentlySeen(d.last_seen);
                const watchedStar = d.watched ? '<span class="watched-star">★</span>' : '';
                const isSelected = selectedMacs.has(d.mac);
                const rowClass = isSelected ? 'selected' : '';
                const checkedAttr = isSelected ? 'checked' : '';

                // Build group pill HTML -- clickable, jumps into that
                // category's list view (same as clicking it in the sidebar).
                let groupHtml = '';
                if (d.group_name && d.group_color) {
                    const textColor = getContrastColor(d.group_color);
                    groupHtml = '<span onclick="event.stopPropagation(); selectCategory(' + d.group_id + ');" style="cursor: pointer; background: ' + d.group_color + '; color: ' + textColor + '; padding: 0.15rem 0.5rem; border-radius: 3px; font-size: 0.7rem; font-weight: 500;" title="View this category">' + obfuscateName(d.group_name) + '</span>';
                } else if (d.group_name) {
                    groupHtml = '<span onclick="event.stopPropagation(); selectCategory(' + d.group_id + ');" style="cursor: pointer; background: var(--bg-tertiary); color: var(--text-secondary); padding: 0.15rem 0.5rem; border-radius: 3px; font-size: 0.7rem;" title="View this category">' + obfuscateName(d.group_name) + '</span>';
                }

                if (compactView) {
                    // Compact: Type, Name/MAC, Sightings, Last Seen, Group
                    const rawDisplayName = d.friendly_name || d.vendor || d.mac;
                    let displayName = d.friendly_name ? obfuscateName(rawDisplayName) : (d.vendor ? rawDisplayName : obfuscateMAC(rawDisplayName));
                    if (d.identity_mac_count > 1) {
                        displayName += ' <span class="identity-badge" title="' + d.identity_mac_count + ' MAC addresses clustered as one device (rotation)' + (d.identity_link_method ? ' · linked by ' + d.identity_link_method : '') + '">×' + d.identity_mac_count + '</span>';
                    }
                    // Truncate long macOS UUID addresses in compact view
                    if (!d.friendly_name && !d.vendor && isMacOSUUID(d.mac)) {
                        displayName = displayName.substring(0, 13) + '...';
                    }
                    return '<tr class="' + rowClass + '" draggable="true" ondragstart="onDeviceDragStart(event, \\'' + d.mac + '\\')" onclick="handleRowClick(event, \\'' + d.mac + '\\', ' + index + ')" ondblclick="showDevice(\\'' + d.mac + '\\')" style="height: auto;">' +
                        '<td class="select-col"><input type="checkbox" class="row-select-checkbox" ' + checkedAttr + ' onclick="toggleRowCheckbox(event, \\'' + d.mac + '\\', ' + index + ')"></td>' +
                        '<td style="padding: 0.4rem 0.5rem;"><span class="type-badge ' + typeClass + '" style="font-size: 0.65rem; padding: 0.15rem 0.4rem;">' + watchedStar + d.type_icon + '</span></td>' +
                        '<td colspan="3" style="padding: 0.4rem 0.5rem; font-size: 0.75rem;">' + displayName + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;">' + (d.last_rssi != null ? d.last_rssi + ' dBm' : '—') + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;">' + d.total_sightings + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;" class="' + (isRecent ? 'recent' : '') + '" title="Last seen: ' + lastSeenTooltip + (d.first_seen ? ' \\u2022 First seen: ' + new Date(d.first_seen).toLocaleString() : '') + '">' + lastSeen + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;">' + groupHtml + '</td>' +
                        '</tr>';
                }

                return '<tr class="' + rowClass + '" draggable="true" ondragstart="onDeviceDragStart(event, \\'' + d.mac + '\\')" onclick="handleRowClick(event, \\'' + d.mac + '\\', ' + index + ')" ondblclick="showDevice(\\'' + d.mac + '\\')">' +
                    '<td class="select-col"><input type="checkbox" class="row-select-checkbox" ' + checkedAttr + ' onclick="toggleRowCheckbox(event, \\'' + d.mac + '\\', ' + index + ')"></td>' +
                    '<td><span class="type-badge ' + typeClass + '">' + watchedStar + d.type_icon + ' ' + d.type_label + '</span></td>' +
                    '<td class="mac-addr" title="' + d.mac + '">' + (isMacOSUUID(d.mac) ? obfuscateMAC(d.mac).substring(0, 13) + '...' : obfuscateMAC(d.mac)) +
                    (d.name_conflict_at ? ' <span class="name-conflict-badge" style="color: var(--accent-red, #dc2626);" title="Possible spoofing: this MAC previously advertised a different name (now: ' + escapeHtml(d.name_conflict_name || '') + ')">⚠</span>' : '') +
                    '</td>' +
                    '<td class="device-name">' + (d.friendly_name ? obfuscateName(d.friendly_name) : '') +
                    (d.live_chip ? ' <span class="live-chip" style="font-size:0.7rem; padding:0 0.35rem; border-radius:4px; border:1px solid ' + (d.live_chip.alert ? 'var(--accent-red, #f85149)' : 'var(--border-color, #30363d)') + '; color: ' + (d.live_chip.alert ? 'var(--accent-red, #f85149)' : 'var(--text-secondary, #8b949e)') + ';">' + escapeHtml(d.live_chip.text) + '</span>' : '') +
                    (d.identity_mac_count > 1 ? ' <span class="identity-badge" title="' + d.identity_mac_count + ' MAC addresses clustered as one device (rotation)' + (d.identity_link_method ? ' · linked by ' + d.identity_link_method : '') + '">×' + d.identity_mac_count + '</span>' : '') +
                    '</td>' +
                    '<td class="vendor-name">' + (d.vendor ? obfuscateName(d.vendor) : '') + '</td>' +
                    '<td class="rssi-value">' + (d.last_rssi != null ? d.last_rssi + ' dBm' : '—') + '</td>' +
                    '<td class="sighting-count">' + d.total_sightings + '</td>' +
                    '<td class="last-seen ' + (isRecent ? 'recent' : '') + '" title="Last seen: ' + lastSeenTooltip + (d.first_seen ? ' \\u2022 First seen: ' + new Date(d.first_seen).toLocaleString() : '') + '">' + lastSeen + '</td>' +
                    '<td class="group-name">' + groupHtml + '</td>' +
                    '</tr>';
            }).join('');
            updateSelectionUI();
        }

        // ==================== Statistics graphs ====================
        const STATS_PALETTE = ['#5b6cf0', '#3fb9a5', '#d9a441', '#b083c9', '#e0707a'];
        const STATS_GREY = '#6e7681';
        const STATS_OTHER = '#4b5563';
        let statsColors = {};

        function statsAssignColors(data) {
            statsColors = {};
            const ranked = Object.entries(data.types_24h || {}).sort((a, b) => b[1] - a[1]).map(e => e[0]);
            let next = 0;
            ranked.forEach(t => {
                if (t === 'unknown') { statsColors[t] = STATS_GREY; return; }
                statsColors[t] = next < STATS_PALETTE.length ? STATS_PALETTE[next++] : STATS_OTHER;
            });
            Object.keys((data.active_now || {}).types || {}).forEach(t => {
                if (!(t in statsColors)) statsColors[t] = t === 'unknown' ? STATS_GREY : STATS_OTHER;
            });
        }

        function statsNiceMax(v) {
            if (v <= 4) return 4;
            const pow = Math.pow(10, Math.floor(Math.log10(v)));
            for (const m of [1, 2, 2.5, 5, 10]) { if (m * pow >= v) return m * pow; }
            return 10 * pow;
        }

        // Shared bar-chart frame: y grid + labels, x labels every 6 hours.
        function statsBarChart(container, hours, drawBar) {
            const W = 360, H = 150, L = 26, T = 8, B = 16, R = 4;
            const max = statsNiceMax(Math.max(1, ...hours.map(h => h.unique)));
            const plotW = W - L - R, plotH = H - T - B;
            const slot = plotW / hours.length, bw = slot * 0.68;
            let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img">';
            [0, 0.5, 1].forEach(f => {
                const y = T + plotH - f * plotH;
                svg += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1"' + (f === 0 ? '' : ' stroke-dasharray="2 3"') + '/>';
                svg += '<text class="stats-axis" x="' + (L - 4) + '" y="' + (y + 3) + '" text-anchor="end">' + Math.round(max * f) + '</text>';
            });
            hours.forEach((h, i) => {
                const x = L + i * slot + (slot - bw) / 2;
                svg += drawBar(h, x, bw, T, plotH, max, i === hours.length - 1);
                if (parseInt(h.label, 10) % 6 === 0) {
                    svg += '<text class="stats-axis" x="' + (x + bw / 2) + '" y="' + (H - 3) + '" text-anchor="middle">' + h.label + '</text>';
                }
            });
            container.innerHTML = svg + '</svg>';
        }

        function renderStatsHourly(data) {
            statsBarChart(document.getElementById('chart-hourly'), data.hours, (h, x, bw, T, plotH, max, isNow) => {
                const bh = Math.max(h.unique > 0 ? 1.5 : 0, (h.unique / max) * plotH);
                const fill = isNow ? 'var(--accent-blue, #2563eb)' : 'var(--text-muted)';
                return '<rect x="' + x + '" y="' + (T + plotH - bh) + '" width="' + bw + '" height="' + bh + '" rx="2" fill="' + fill + '" opacity="' + (isNow ? 1 : 0.55) + '"><title>' + h.label + ':00 \u2014 ' + h.unique + ' devices</title></rect>';
            });
        }

        function renderStatsStacked(data) {
            const order = Object.entries(data.types_24h || {}).sort((a, b) => b[1] - a[1]).map(e => e[0]);
            statsBarChart(document.getElementById('chart-stacked'), data.hours, (h, x, bw, T, plotH, max) => {
                let y = T + plotH, out = '';
                const parts = order.filter(t => h.types[t]).map(t => [t, h.types[t]]);
                const tip = h.label + ':00 \u2014 ' + h.unique + ' devices\\n' + parts.map(p => (data.type_labels[p[0]] || p[0]) + ': ' + p[1]).join('\\n');
                parts.slice().reverse().forEach(([t, n], idx, arr) => {
                    const sh = (n / max) * plotH;
                    y -= sh;
                    out += '<rect x="' + x + '" y="' + y + '" width="' + bw + '" height="' + Math.max(sh - 0.5, 0.5) + '" fill="' + statsColors[t] + '"/>';
                });
                return '<g>' + out + '<rect x="' + x + '" y="' + T + '" width="' + bw + '" height="' + plotH + '" fill="transparent"><title>' + escapeHtml(tip) + '</title></rect></g>';
            });
            const legend = order.slice(0, 6).map(t => '<span><span class="legend-dot" style="background:' + statsColors[t] + '"></span>' + escapeHtml(data.type_labels[t] || t) + '</span>');
            document.getElementById('legend-stacked').innerHTML = legend.join('');
        }

        function renderStatsTypes(data) {
            const now = data.active_now || { total: 0, types: {} };
            const rows = Object.entries(now.types).sort((a, b) => b[1] - a[1]).slice(0, 8);
            const el = document.getElementById('chart-types');
            if (!rows.length) { el.innerHTML = '<div class="stats-empty">No devices active right now</div>'; return; }
            const top = rows[0][1];
            el.innerHTML = rows.map(([t, n]) => {
                const pct = now.total ? Math.round(n * 100 / now.total) : 0;
                return '<div class="type-row"><span class="type-name" title="' + escapeHtml(data.type_labels[t] || t) + '">' + escapeHtml(data.type_labels[t] || t) + '</span>' +
                    '<div class="type-bar-track"><div class="type-bar" style="width:' + Math.max(2, n * 100 / top) + '%; background:' + statsColors[t] + '"></div></div>' +
                    '<span class="type-count">' + n + ' (' + pct + '%)</span></div>';
            }).join('');
            document.getElementById('types-note').textContent = Object.keys(now.types).length + ' types, ' + now.total + ' devices active in the last ' + now.window_minutes + ' minutes';
        }

        async function loadStatsOverview() {
            try {
                const response = await fetch('/api/stats/overview');
                if (!response.ok) return;
                const data = await response.json();
                statsAssignColors(data);
                renderStatsHourly(data);
                renderStatsStacked(data);
                renderStatsTypes(data);
            } catch (error) { console.error('Stats error:', error); }
        }

        function getTypeClass(type) {
            const classes = { phone: 'type-phone', laptop: 'type-laptop', computer: 'type-laptop', tablet: 'type-phone', smart: 'type-smart', audio: 'type-audio', speaker: 'type-audio', watch: 'type-watch', wearable: 'type-watch', tv: 'type-tv', vehicle: 'type-vehicle' };
            return classes[type] || 'type-unknown';
        }

        function formatLastSeen(isoString) {
            if (!isoString) return { text: '—', tooltip: '' };
            const date = new Date(isoString);
            const now = new Date();
            const tooltip = date.toLocaleString();
            const diffMins = Math.floor((now - date) / 60000);
            let text;
            if (diffMins < 1) text = 'NOW';
            else if (diffMins < 60) text = diffMins + 'm ago';
            else if (diffMins < 1440) {
                const h = Math.floor(diffMins / 60);
                const m = diffMins % 60;
                text = m > 0 ? h + 'h ' + m + 'm ago' : h + 'h ago';
            } else {
                const diffDays = Math.floor(diffMins / 1440);
                if (diffDays === 1) text = 'Yesterday ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                else if (diffDays < 7) text = diffDays + 'd ago';
                else text = date.toLocaleDateString();
            }
            return { text, tooltip };
        }

        function isRecentlySeen(isoString) {
            if (!isoString) return false;
            return (new Date() - new Date(isoString)) < 600000;
        }

        async function showDevice(mac) {
            // Cancel any pending single-click re-render so it doesn't
            // disrupt the modal that the double-click is about to open.
            if (rowClickTimer) { clearTimeout(rowClickTimer); rowClickTimer = null; }
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac));
                const data = await response.json();
                renderModal(data);
                document.getElementById('device-modal').classList.add('active');
            } catch (error) { console.error('Error:', error); }
        }

        let currentDeviceMac = null;
        let liveSignalPollTimer = null;

        function renderModal(data) {
            const d = data.device;
            currentDeviceMac = d.mac;
            const content = document.getElementById('modal-content');

            const proximityColors = { immediate: '#16a34a', near: '#d97706', far: '#ea580c', remote: '#dc2626', unknown: '#555' };
            const proximityZone = data.proximity_zone || 'unknown';
            const proximityColor = proximityColors[proximityZone] || '#555';

            const watchBtn = document.getElementById('watch-btn');
            if (watchBtn) {
                watchBtn.textContent = d.watched ? '★ Watching' : '☆ Watch';
                watchBtn.className = d.watched ? 'btn btn-watch active' : 'btn btn-watch';
            }
            setMuteBtn(d.notify_arrive === 'off');
            const scanBtn = document.getElementById('scan-unit-btn');
            if (scanBtn) { scanBtn.disabled = false; scanBtn.textContent = 'Scan Unit'; }

            content.innerHTML = '<div class="live-panel" id="live-panel">' +
                '<div class="live-head"><span class="live-off" id="live-state">Live</span><span id="live-radio">listening</span><span id="live-rate">0/s</span><span id="live-npaths"></span><span class="live-word" id="live-word"></span><span class="live-dbm" id="live-dbm">— dBm</span></div>' +
                '<div class="live-top">' +
                '<div class="live-tile"><div class="k">NOW</div><div class="v" id="live-now">—</div></div>' +
                '<div class="live-tile floor"><div class="k">FLOOR</div><div class="v" id="live-floor">—</div></div>' +
                '<div class="live-tile peak"><div class="k">PEAK</div><div class="v" id="live-peak">—</div></div>' +
                '<div class="live-tile spread"><div class="k">SPREAD</div><div class="v" id="live-spread">—</div></div>' +
                '</div>' +
                '<div class="live-win"><div class="live-win-title" id="live-win-title">SIGNAL  60 s</div><div class="live-trace" id="live-trace"></div></div>' +
                '<div class="live-paths" id="live-paths" style="margin-top: 0.55rem;"></div>' +
                '</div>' +
                '<div class="detail-grid">' +
                '<div class="detail-item"><div class="detail-label">Address</div><div class="detail-value mono" style="font-size:' + (isMacOSUUID(d.mac) ? '0.65rem' : '0.85rem') + '; word-break: break-all;">' + obfuscateMAC(d.mac) + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Identifier' + (d.identity_mac_count > 1 ? ' <span class="identity-badge" title="' + d.identity_mac_count + ' MAC addresses clustered as one device (rotation)' + (d.identity_link_method ? ' · linked by ' + d.identity_link_method : '') + '">×' + d.identity_mac_count + '</span>' : '') + '</div><input class="form-input" id="device-identifier" value="' + escapeHtml(d.friendly_name || '') + '" placeholder="No identifier -- set manually" style="font-size: 0.85rem;" onchange="setDeviceName(\\'' + d.mac + '\\', this.value)"></div>' +
                (d.name_conflict_at ? '<div class="detail-item full" style="border-color: var(--accent-red, #dc2626);"><div class="detail-label" style="color: var(--accent-red, #dc2626);">⚠ Possible Spoofing</div><div class="detail-value">This MAC previously advertised a different name. Now seen as: "' + escapeHtml(d.name_conflict_name || '') + '" (at ' + new Date(d.name_conflict_at).toLocaleString() + ')</div></div>' : '') +
                '<div class="detail-item"><div class="detail-label">Type</div><select class="form-input" id="device-type" onchange="setDeviceType(\\'' + d.mac + '\\', this.value)" style="font-size: 0.8rem;"></select></div>' +
                '<div class="detail-item"><div class="detail-label">Confidence</div><div class="detail-value">' + confidenceSelect(d) + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Vendor OUI</div><input class="form-input" id="device-vendor" value="' + escapeHtml(d.vendor || '') + '" placeholder="Unknown -- set manually" style="font-size: 0.85rem;" onchange="setDeviceVendor(\\'' + d.mac + '\\', this.value)"></div>' +
                '<div class="detail-item"><div class="detail-label">Proximity</div><div class="detail-value" style="color: ' + proximityColor + '; ">' + proximityZone + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Sightings</div><div class="detail-value highlight">' + d.total_sightings + '</div></div>' +
                appleActivityHtml(d) +
                samsungStatusHtml(d) +
                fastpairBatteryHtml(d) +
                droneStateHtml(d) +
                rfStateHtml(d) +
                dultStateHtml(d) +
                advStateHtml(d) +
                surveillanceHtml(d) +
                addressRunHtml(d) +
                '<div class="detail-item full" id="ears-heard-item" hidden><div class="detail-label">Heard by</div><div class="detail-value" id="ears-heard" style="font-size:0.8rem;"></div></div>' +
                '<div class="detail-item"' + (d.identity_mac_count > 1 && d.identity_first_seen ? ' title="Earliest sighting across all ' + d.identity_mac_count + ' rotated addresses clustered under this identity"' : '') + '><div class="detail-label">First seen</div><div class="detail-value mono">' + (d.identity_mac_count > 1 && d.identity_first_seen ? new Date(d.identity_first_seen).toLocaleString() : (d.first_seen ? new Date(d.first_seen).toLocaleString() : '—')) + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Last seen</div><div class="detail-value mono">' + (d.last_seen ? new Date(d.last_seen).toLocaleString() : '—') + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Activity Pattern</div><div class="detail-value">' + (data.pattern || 'Insufficient data') + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">BLE Services</div><div class="detail-value mono" style="font-size:0.75rem;">' + (data.uuid_names && data.uuid_names.length > 0 ? data.uuid_names.join(', ') : '—') + '</div></div>' +
                rawAdvHtml(d) +
                '<div class="detail-item full"><div class="detail-label">Assign to Group</div><select class="form-input" id="device-group" onchange="setDeviceGroup(\\'' + d.mac + '\\', this.value)" style="font-size: 0.8rem;"><option value="">No group</option></select></div>' +
                '<div class="detail-item full"><div class="detail-label">Notes</div><textarea class="form-input" id="device-notes" rows="3" style="font-size: 0.8rem; resize: vertical; display: block; width: 100%; box-sizing: border-box;" placeholder="Add notes...">' + (d.notes || '') + '</textarea><div style="display: flex; align-items: center; gap: 0.6rem; margin-top: 0.35rem;"><button class="btn" style="padding: 0.3rem 0.6rem;" onclick="saveNotes(\\'' + d.mac + '\\')">Save Notes</button><span id="notes-msg" style="display: none; padding: 0.25rem 0.6rem; border-radius: 6px; font-size: 0.75rem; background: rgba(63, 185, 80, 0.15); color: #3fb950;"></span></div></div>' +
                '</div>' +
                '<div class="heatmap-section" id="scan-unit-section" hidden>' +
                '<div class="heatmap-title">Scan Unit Result</div>' +
                '<div id="scan-unit-result" style="font-size: 0.75rem; font-family: monospace; white-space: pre-wrap; word-break: break-all; max-height: 300px; overflow-y: auto;"></div>' +
                '</div>' +
                '<div class="heatmap-cols">' +
                '<div class="heatmap-col">' +
                '<div class="heatmap-section" style="order:1;" id="live-signal-section">' +
                '<div class="heatmap-title">Live Signal</div>' +
                '<div class="rssi-chart" id="live-signal-chart" style="height: 120px;"></div>' +
                '<div style="display: flex; justify-content: space-between; align-items: baseline; font-size: 0.8rem; color: var(--text-muted); margin-top: 0.25rem;">' +
                '<span style="display: flex; align-items: baseline; gap: 0.3rem;"><span id="live-signal-rssi" style="font-weight: 400; color: var(--text-primary);">—</span><span id="live-signal-trend" style="font-family: monospace; font-weight: 700;"></span><span id="live-signal-avg">avg —</span></span>' +
                '<span id="live-signal-footer">first — · last —</span>' +
                '</div>' +
                '<div style="margin-top: 0.35rem;">' +
                '<div style="display: flex; justify-content: space-between; font-size: 0.65rem; color: var(--text-muted); margin-bottom: 0.15rem;">' +
                '<span>Presence (last 15 min)</span><span id="live-signal-presence-pct">0%</span>' +
                '</div>' +
                '<div id="live-signal-presence-track" style="height: 10px;"></div>' +
                '</div></div>' +
                '<div class="heatmap-section" style="order:3;">' +
                '<div class="heatmap-title">Time Nearby (30d)</div>' +
                '<div id="dwell-stats" class="heatmap" style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.5rem;"><div style="color: var(--text-muted);">Loading...</div></div>' +
                '</div>' +
                '<div class="heatmap-section" style="order:5;">' +
                '<div class="heatmap-title">Hourly Activity (30d)</div>' +
                '<div class="heatmap">' + renderHourlyHeatmap(data.hourly_data) + '</div>' +
                '</div>' +
                '</div>' +
                '<div class="heatmap-col">' +
                '<div class="heatmap-section" style="order:2;" id="rssi-section">' +
                '<div class="heatmap-title">Signal History (7d)</div>' +
                '<div class="rssi-chart" id="rssi-chart" style="height: 120px;"><div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding-top: 1.5rem;">Loading...</div></div>' +
                '</div>' +
                '<div class="heatmap-section" style="order:4;">' +
                '<div class="heatmap-title">Daily Activity</div>' +
                '<div class="heatmap">' + renderDailyHeatmap(data.daily_data) + '</div>' +
                '</div>' +
                '<div class="heatmap-section" style="order:6;">' +
                '<div class="heatmap-title">Timeline (30d)</div>' +
                renderTimeline(data.timeline) +
                '</div>' +
                '</div>' +
                '</div>' +
                (d.identity_id ? (
                    '<div class="heatmap-section">' +
                    '<div class="heatmap-title">Linked Addresses (' + (d.identity_mac_count || 1) + ')</div>' +
                    '<div id="identity-macs" class="heatmap">Loading...</div>' +
                    '</div>'
                ) : '') +
                '';

            loadRssiChart(d.mac);
            startLiveSignalPolling(d.mac);
            loadDwellStats(d.mac);
            loadGroupsForDevice(d.group_id);
            loadDeviceTypes(d.device_type);
            if (d.identity_id) loadIdentityMacs(d.identity_id, d.mac);
        }

        async function loadIdentityMacs(identityId, currentMac) {
            const el = document.getElementById('identity-macs');
            if (!el) return;
            try {
                const res = await fetch('/api/identity/' + identityId + '/macs');
                const data = await res.json();
                el.innerHTML = (data.macs || []).map(m =>
                    '<div style="display:flex; justify-content:space-between; align-items:center; padding:0.3rem 0; border-bottom:1px solid var(--border-color); font-size:0.75rem; gap:0.5rem;">' +
                    '<span class="mono">' + m.mac + (m.mac === currentMac ? ' (current)' : '') + '</span>' +
                    '<span style="color:var(--text-muted);">first ' + (m.first_seen ? new Date(m.first_seen).toLocaleString() : '—') + '</span>' +
                    '<span style="color:var(--text-muted);">last ' + (m.last_seen ? new Date(m.last_seen).toLocaleString() : '—') + '</span>' +
                    '<span style="color:var(--text-muted);">' + m.total_sightings + ' sightings</span>' +
                    '<button class="btn" style="padding:0.1rem 0.4rem; font-size:0.65rem;" onclick="unmergeAndRefresh(\\'' + m.mac + '\\')">Unmerge</button>' +
                    '</div>'
                ).join('');
            } catch (e) {
                el.textContent = 'Failed to load';
            }
        }

        async function unmergeAndRefresh(mac) {
            await fetch('/api/device/' + encodeURIComponent(mac) + '/unmerge', { method: 'POST' });
            await refreshDevices();
            showDevice(mac);
        }

        let cachedGroups = [];

        async function loadGroupsForDevice(currentGroupId) {
            const select = document.getElementById('device-group');
            if (!select) return;

            // Use cached groups if available
            if (cachedGroups.length === 0) {
                try {
                    const response = await fetch('/api/groups');
                    const data = await response.json();
                    cachedGroups = data.groups || [];
                } catch (error) { return; }
            }

            select.innerHTML = '<option value="">No group</option>' +
                cachedGroups.map(g => '<option value="' + g.id + '"' + (g.id === currentGroupId ? ' selected' : '') + '>' + groupOptionLabel(g) + '</option>').join('');
        }

        async function loadGroupsForBulkSelect() {
            const select = document.getElementById('bulk-group-select');
            if (!select) return;

            if (cachedGroups.length === 0) {
                try {
                    const response = await fetch('/api/groups');
                    const data = await response.json();
                    cachedGroups = data.groups || [];
                } catch (error) {
                    return;
                }
            }

            select.innerHTML = '<option value="">Assign group...</option>' +
                '<option value="__none__">No group</option>' +
                cachedGroups.map(g => '<option value="' + g.id + '">' + groupOptionLabel(g) + '</option>').join('');
        }

        async function setDeviceVendor(mac, vendor) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/vendor', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ vendor: vendor })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting vendor:', error); }
        }

        async function setDeviceName(mac, name) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/name', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: name })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting identifier:', error); }
        }

        async function scanUnit(mac) {
            const btn = document.getElementById('scan-unit-btn');
            const section = document.getElementById('scan-unit-section');
            const result = document.getElementById('scan-unit-result');
            btn.disabled = true;
            btn.textContent = 'Scanning...';
            section.hidden = false;
            result.textContent = 'Actively contacting device, this may take up to 30 seconds (longer if the adapter is mid-scan and needs a retry)...';
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/scan', { method: 'POST' });
                const data = await response.json();
                if (!data.ok) {
                    result.textContent = 'Scan failed: ' + (data.error || 'unknown error');
                } else if (data.bt_type === 'classic' || data.records) {
                    if (!data.records || data.records.length === 0) {
                        result.textContent = 'Connected, but no SDP service records advertised.';
                    } else {
                        result.textContent = data.records.map((r, i) =>
                            'Service ' + (i + 1) + ':\\n' +
                            Object.entries(r).map(([k, v]) => '  ' + k + ': ' + v).join('\\n')
                        ).join('\\n\\n');
                    }
                } else {
                    let lines = [];
                    if (data.device_info && Object.keys(data.device_info).length > 0) {
                        lines.push('Device Information:');
                        for (const [k, v] of Object.entries(data.device_info)) {
                            lines.push('  ' + k + ': ' + v);
                        }
                        lines.push('');
                    }
                    lines.push('GATT Services (' + data.services.length + '):');
                    for (const svc of data.services) {
                        lines.push('  ' + svc.uuid + (svc.description ? ' (' + svc.description + ')' : ''));
                        for (const c of svc.characteristics) {
                            lines.push('    ' + c.uuid + (c.name ? ' (' + c.name + ')' : '') + ' [' + c.properties.join(', ') + ']' + (c.value ? ' = ' + c.value : ''));
                        }
                    }
                    result.textContent = lines.join('\\n');
                }

                if (data.applied && Object.keys(data.applied).length > 0) {
                    const appliedLines = ['Auto-filled from scan (fields that were empty):'];
                    for (const [k, v] of Object.entries(data.applied)) {
                        appliedLines.push('  ' + k + ': ' + v);
                    }
                    result.textContent = appliedLines.join('\\n') + '\\n\\n' + result.textContent;
                }

                if (data.ok) {
                    // Re-fetch the device from scratch rather than trust
                    // the scan response's partial "applied" set -- this
                    // guarantees the visible Type/Vendor/Identifier fields
                    // always match what actually landed in the database,
                    // with no separate save step for the operator.
                    try {
                        const freshResp = await fetch('/api/device/' + encodeURIComponent(mac));
                        const fresh = await freshResp.json();
                        const d = fresh.device;
                        const vendorInput = document.getElementById('device-vendor');
                        if (vendorInput) vendorInput.value = d.vendor || '';
                        const idInput = document.getElementById('device-identifier');
                        if (idInput) idInput.value = d.friendly_name || '';
                        await loadDeviceTypes(d.device_type);
                    } catch (e) { /* non-fatal -- scan result itself still shown */ }
                    refreshDevices();
                }
            } catch (error) {
                result.textContent = 'Scan failed: ' + error;
            } finally {
                btn.disabled = false;
                btn.textContent = 'Scan Unit';
            }
        }

        let cachedDeviceTypes = [];

        async function loadDeviceTypes(currentType) {
            const select = document.getElementById('device-type');
            if (!select) return;

            if (cachedDeviceTypes.length === 0) {
                try {
                    const response = await fetch('/api/device-types');
                    const data = await response.json();
                    cachedDeviceTypes = data.types || [];
                } catch (error) { return; }
            }

            select.innerHTML = cachedDeviceTypes.map(t =>
                '<option value="' + t.value + '"' + (t.value === currentType ? ' selected' : '') + '>' + t.icon + ' ' + t.label + '</option>'
            ).join('');
        }

        // Confidence in Device details: a dropdown like Type. "Auto" keeps
        // the classifier's grade; High/Medium/Low set it by hand.
        const CONF_SQ = { high: '#3fb950', medium: '#e3b341', low: '#f85149' };
        const CONF_NAMES = { high: 'High', medium: 'Medium', low: 'Low', manual: 'Set by hand' };
        // Raw advertising data (manufacturer / service data) as hex, folded.
        // Hidden in demo mode: the bytes can carry identifiers.
        function rawAdvHtml(d) {
            const rows = d.raw_adv || [];
            if (!rows.length || /[?&]demo=1/.test(location.search)) return '';
            try { if (localStorage.getItem('bluewatch_demo_mode') === 'true') return ''; } catch (e) {}
            return '<div class="detail-item full"><details><summary class="detail-label" style="cursor:pointer;">Raw advertising data (' + rows.length + ')</summary>' +
                rows.map(r => '<div style="margin-top:4px; font-size:0.72rem;"><span style="color:var(--text-secondary);">' +
                    (r.kind === 'manufacturer' ? 'Manufacturer ' : 'Service ') + escapeHtml(r.key) + (r.name ? ' · ' + escapeHtml(r.name) : '') +
                    ' · ' + (r.hex.length / 2) + ' bytes</span><div class="mono" style="word-break:break-all; color:var(--text-primary);">' +
                    escapeHtml(r.hex.replace(/(..)/g, '$1 ').trim()) + '</div></div>').join('') +
                '</details></div>';
        }

        function confidenceSelect(d) {
            const cur = d.confidence_manual ? d.confidence : '';
            const autoName = CONF_NAMES[d.auto_confidence] || 'not graded';
            const opt = (v, label) => '<option value="' + v + '"' + (v === cur ? ' selected' : '') + '>' + label + '</option>';
            return '<div style="display:flex; align-items:center; gap:8px;">' +
                '<span id="conf-square" style="flex:none; display:inline-block; width:8px; height:8px; background:' + (CONF_SQ[d.confidence] || 'transparent') + '; outline:' + (CONF_SQ[d.confidence] ? 'none' : '1px solid var(--text-muted)') + ';"></span>' +
                '<select class="form-input" data-mac="' + escapeHtml(d.mac) + '" data-auto="' + escapeHtml(d.auto_confidence || '') + '" onchange="setDeviceConfidence(this)" style="font-size: 0.8rem;">' +
                opt('', 'Auto (' + escapeHtml(autoName) + ')') + opt('high', 'High') + opt('medium', 'Medium') + opt('low', 'Low') +
                '</select></div>' +
                '<div id="conf-reason" style="font-size: 0.7rem; color: var(--text-muted); margin-top: 3px;">' + escapeHtml(d.confidence_reason || '') + '</div>';
        }

        async function setDeviceConfidence(sel) {
            const value = sel.value || null;
            const shown = value || sel.dataset.auto;
            const sq = document.getElementById('conf-square');
            if (sq) { sq.style.background = CONF_SQ[shown] || 'transparent'; sq.style.outline = CONF_SQ[shown] ? 'none' : '1px solid var(--text-muted)'; }
            const reason = document.getElementById('conf-reason');
            if (reason) reason.textContent = value ? 'set by hand' : 'automatic, updates on the next refresh';
            try {
                await fetch('/api/device/' + encodeURIComponent(sel.dataset.mac) + '/confidence', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ confidence: value })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting confidence:', error); }
        }

        async function setDeviceType(mac, deviceType) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/type', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ device_type: deviceType })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting device type:', error); }
        }

        async function setDeviceGroup(mac, groupId) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/group', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ group_id: groupId ? parseInt(groupId) : null })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting group:', error); }
        }

        async function applyBulkMerge() {
            const macs = Array.from(selectedMacs);
            if (macs.length < 2) {
                alert('Select at least 2 devices to merge as one.');
                return;
            }
            const deviceMap = new Map(allDevices.map(d => [d.mac, d]));
            const names = new Set(macs.map(m => (deviceMap.get(m) || {}).friendly_name).filter(Boolean));
            let name;
            if (names.size === 1) {
                name = [...names][0];
            } else {
                name = prompt(
                    names.size > 1
                        ? 'Selected devices have different names (' + [...names].join(', ') + '). Name for the merged device:'
                        : 'Name for the merged device:',
                    ''
                );
                if (!name) return;
            }
            try {
                await fetch('/api/devices/merge', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ macs, name }),
                });
                clearSelection();
                await refreshDevices();
            } catch (error) {
                console.error('Error merging devices:', error);
            }
        }

        async function applyBulkGroup() {
            const select = document.getElementById('bulk-group-select');
            if (!select || !select.value) return;
            if (selectedMacs.size === 0) return;

            const groupValue = select.value;
            const groupId = groupValue === '__none__' ? null : parseInt(groupValue);
            const macs = Array.from(selectedMacs);

            try {
                await Promise.all(macs.map(mac =>
                    fetch('/api/device/' + encodeURIComponent(mac) + '/group', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: groupId })
                    })
                ));
                refreshDevices();
            } catch (error) {
                console.error('Error applying bulk group:', error);
            }
        }

        async function applyBulkWatch() {
            const select = document.getElementById('bulk-watch-select');
            if (!select || !select.value) return;
            if (selectedMacs.size === 0) return;

            const desired = select.value;
            const deviceMap = new Map(allDevices.map(d => [d.mac, d]));
            const macs = Array.from(selectedMacs);
            const requests = [];

            macs.forEach(mac => {
                const device = deviceMap.get(mac);
                if (!device) return;
                if (desired === 'on' && !device.watched) {
                    requests.push(fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' }));
                }
                if (desired === 'off' && device.watched) {
                    requests.push(fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' }));
                }
            });

            try {
                await Promise.all(requests);
                refreshDevices();
            } catch (error) {
                console.error('Error applying bulk watch:', error);
            }
        }

        async function loadDwellStats(mac) {
            const container = document.getElementById('dwell-stats');
            if (!container) return;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/dwell?days=30');
                const data = await response.json();
                container.innerHTML =
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-amber);">' + Math.round(data.total_minutes) + '</div><div class="dwell-stat-label">TOTAL MIN</div></div>' +
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-green);">' + data.session_count + '</div><div class="dwell-stat-label">SESSIONS</div></div>' +
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-blue);">' + Math.round(data.avg_session_minutes) + '</div><div class="dwell-stat-label">AVG MIN</div></div>' +
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-red);">' + Math.round(data.longest_session_minutes) + '</div><div class="dwell-stat-label">LONGEST</div></div>';
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted);">Error loading data</div>';
            }
        }

        let correlationMac = null;

        function reloadCorrelated() {
            if (correlationMac) loadCorrelatedDevices(correlationMac);
        }

        async function loadCorrelatedDevices(mac) {
            correlationMac = mac;
            const container = document.getElementById('correlated-devices');
            if (!container) return;
            const gapEl = document.getElementById('corr-gap');
            const edgeEl = document.getElementById('corr-edge');
            const gap = Math.max(1, parseInt(gapEl && gapEl.value) || 15);
            const edge = Math.max(1, parseInt(edgeEl && edgeEl.value) || 5);
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/correlation?days=30&gap=' + gap + '&edge=' + edge);
                const data = await response.json();
                if (!data.correlated_devices || data.correlated_devices.length === 0) {
                    container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem;">No correlated devices found</div>';
                    return;
                }
                container.innerHTML = data.correlated_devices.slice(0, 5).map(c => {
                    const rawPrimaryName = c.friendly_name || c.vendor || 'Unknown';
                    const primaryName = c.friendly_name ? obfuscateName(rawPrimaryName) : rawPrimaryName;
                    const rawSecondaryInfo = c.friendly_name ? (c.vendor || c.mac) : c.mac;
                    const secondaryInfo = (c.friendly_name && c.vendor) ? rawSecondaryInfo : obfuscateMAC(rawSecondaryInfo);
                    const corrBar = '<div style="background: var(--accent-red); height: 4px; width: ' + c.correlation_score + '%; border-radius: 2px;"></div>';
                    const syncedEdges = (c.synced_arrivals || 0) + (c.synced_departures || 0);
                    const syncLine = syncedEdges > 0
                        ? '<div style="font-size: 0.65rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">⇄ ' + (c.synced_arrivals || 0) + ' arrivals / ' + (c.synced_departures || 0) + ' departures in sync</div>'
                        : '';
                    const corrTitle = 'Correlation ' + c.correlation_score + '% (co-presence ' + (c.cooccurrence_score != null ? c.cooccurrence_score : 0) + '%, transition sync ' + (c.transition_score != null ? c.transition_score : 0) + '%)';
                    return '<div title="' + corrTitle + '" style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid var(--border-color); cursor: pointer;" onclick="showDevice(\\'' + c.mac + '\\')">' +
                        '<div style="flex: 1; min-width: 0;">' +
                        '<div style="font-size: 0.8rem; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + primaryName + '</div>' +
                        '<div style="font-size: 0.65rem; color: var(--text-muted); font-family: var(--font-mono); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + secondaryInfo + '</div>' +
                        syncLine +
                        '</div>' +
                        '<div style="display: flex; align-items: center; gap: 0.5rem; margin-left: 0.5rem;">' +
                        '<div style="width: 50px;">' + corrBar + '</div>' +
                        '<span style="font-size: 0.7rem; color: var(--accent-amber); min-width: 32px; text-align: right;">' + c.correlation_score + '%</span>' +
                        '</div></div>';
                }).join('');
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted);">Error loading data</div>';
            }
        }

        function formatPing(seconds) {
            if (seconds == null) return 'n/a';
            if (seconds >= 90) return '~' + Math.round(seconds / 60) + 'm';
            return '~' + Math.round(seconds) + 's';
        }

        async function loadRotationCandidates(mac) {
            const container = document.getElementById('rotation-candidates');
            if (!container) return;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/rotation?days=7');
                const data = await response.json();
                const candidates = data.candidates || [];
                const t = data.target;
                let html = '';
                if (t) {
                    html += '<div style="font-size: 0.65rem; color: var(--text-muted); margin-bottom: 0.4rem;">This device: RSSI ' + t.mean_rssi + '±' + t.rssi_stddev + ' dBm · ping ' + formatPing(t.ping_interval_seconds) + '</div>';
                }
                if (candidates.length === 0) {
                    html += '<div style="color: var(--text-muted); font-size: 0.75rem;">No likely rotation siblings found</div>';
                    container.innerHTML = html;
                    return;
                }
                html += candidates.map(c => {
                    const rawPrimary = c.friendly_name || c.vendor || c.mac;
                    const primaryName = c.friendly_name ? obfuscateName(rawPrimary) : (c.vendor ? rawPrimary : obfuscateMAC(c.mac));
                    const overlapPct = Math.round((c.overlap_ratio || 0) * 100);
                    const detail = 'RSSI ' + c.mean_rssi + '±' + c.rssi_stddev + ' (Δ' + c.rssi_delta + ') · ping ' + formatPing(c.ping_interval_seconds) + ' · ' + overlapPct + '% overlap';
                    const nameBadge = c.name_match ? ' <span style="font-size: 0.6rem; color: var(--accent-amber); border: 1px solid var(--accent-amber); border-radius: 3px; padding: 0 0.25rem; vertical-align: middle;">name match</span>' : '';
                    const bar = '<div style="background: var(--accent-amber); height: 4px; width: ' + c.confidence + '%; border-radius: 2px;"></div>';
                    const title = 'Confidence ' + c.confidence + '% — ' + (c.name_match ? 'shares this device\\'s advertised name, plus ' : '') + 'similar signal strength, non-overlapping presence, similar ping cadence. Heuristic, not definitive.';
                    return '<div title="' + title + '" style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid var(--border-color); cursor: pointer;" onclick="showDevice(\\'' + c.mac + '\\')">' +
                        '<div style="flex: 1; min-width: 0;">' +
                        '<div style="font-size: 0.8rem; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + primaryName + nameBadge + '</div>' +
                        '<div style="font-size: 0.65rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + detail + '</div>' +
                        '</div>' +
                        '<div style="display: flex; align-items: center; gap: 0.5rem; margin-left: 0.5rem;">' +
                        '<div style="width: 50px;">' + bar + '</div>' +
                        '<span style="font-size: 0.7rem; color: var(--accent-amber); min-width: 32px; text-align: right;">' + c.confidence + '%</span>' +
                        '</div></div>';
                }).join('');
                container.innerHTML = html;
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted);">Error loading data</div>';
            }
        }

        async function saveNotes(mac) {
            const notes = document.getElementById('device-notes').value;
            try {
                const resp = await fetch('/api/device/' + encodeURIComponent(mac) + '/notes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ notes: notes })
                });
                const msg = document.getElementById('notes-msg');
                if (msg) {
                    const ok = resp.ok;
                    msg.textContent = ok ? 'Saved' : 'Could not save';
                    msg.style.background = ok ? 'rgba(63, 185, 80, 0.15)' : 'rgba(248, 81, 73, 0.15)';
                    msg.style.color = ok ? '#3fb950' : '#f85149';
                    msg.style.display = 'inline-block';
                    clearTimeout(window._notesMsgTimer);
                    window._notesMsgTimer = setTimeout(() => { msg.style.display = 'none'; }, 2500);
                }
            } catch (error) { console.error('Error:', error); }
        }

        function renderHourlyHeatmap(hourlyData) {
            if (!hourlyData || Object.keys(hourlyData).length === 0) return '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem 0;">No data</div>';
            var offset = -(new Date().getTimezoneOffset() / 60);
            var shifted = {};
            for (var h in hourlyData) {
                var localHour = ((parseInt(h) + offset) % 24 + 24) % 24;
                shifted[localHour] = (shifted[localHour] || 0) + hourlyData[h];
            }
            var max = Math.max(...Object.values(shifted), 1);
            var cells = '';
            var labels = '';
            for (var i = 0; i < 24; i++) {
                var count = shifted[i] || 0;
                var level = count === 0 ? 0 : Math.ceil((count / max) * 4);
                var label = i < 10 ? '0' + i : '' + i;
                cells += '<div class="activity-cell l' + level + '" title="' + label + ':00 — ' + count + ' sightings"></div>';
                labels += '<span>' + (i % 6 === 0 ? label : '') + '</span>';
            }
            return '<div class="activity-grid hourly">' + cells + '</div><div class="activity-labels hourly">' + labels + '</div>';
        }

        function renderDailyHeatmap(dailyData) {
            if (!dailyData || Object.keys(dailyData).length === 0) return '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem 0;">No data</div>';
            var days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
            var max = Math.max(...Object.values(dailyData), 1);
            var cells = '';
            var labels = '';
            for (var d = 0; d < 7; d++) {
                var count = dailyData[d] || dailyData[String(d)] || 0;
                var level = count === 0 ? 0 : Math.ceil((count / max) * 4);
                cells += '<div class="activity-cell l' + level + '" title="' + days[d] + ' — ' + count + ' sightings"></div>';
                labels += '<span>' + days[d] + '</span>';
            }
            return '<div class="activity-grid daily">' + cells + '</div><div class="activity-labels daily">' + labels + '</div>';
        }

        function renderTimeline(timeline) {
            if (!timeline || timeline.length === 0) return '<div style="color: var(--text-muted); font-size: 0.75rem;">No data</div>';
            const maxCount = Math.max(...timeline.map(d => d.count));
            const bars = timeline.map(d => {
                const height = maxCount > 0 ? (d.count / maxCount * 100) : 0;
                const date = new Date(d.date);
                const tooltip = date.toLocaleDateString() + ': ' + d.count + ' sightings';
                return '<div class="timeline-bar" style="height: ' + height + '%" title="' + tooltip + '"></div>';
            }).join('');
            const firstDate = new Date(timeline[0].date);
            const lastDate = new Date(timeline[timeline.length - 1].date);
            const formatDate = (d) => d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
            return '<div class="timeline-chart">' + bars + '</div><div class="timeline-labels"><span>' + formatDate(firstDate) + '</span><span>' + formatDate(lastDate) + '</span></div>';
        }

        async function loadRssiChart(mac) {
            const container = document.getElementById('rssi-chart');
            if (!container) return;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/rssi?days=7');
                const data = await response.json();
                if (!data.rssi_history || data.rssi_history.length < 2) {
                    container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding-top: 1.5rem;">Insufficient data</div>';
                    return;
                }
                renderRssiChart(container, data.rssi_history);
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding-top: 1.5rem;">Error</div>';
            }
        }

        function renderRssiChart(container, rssiData) {
            // The long-term counterpart to renderLiveSignalChart's fixed
            // -30/-100 live scale (Fieldwatch's own device-history views
            // use a similarly settled, gridded look, just auto-scaled to
            // this device's actual multi-day range rather than a fixed
            // live window -- no "current reading" dot or trend arrow here,
            // this is a static historical read, not a live one).
            const width = container.clientWidth - 20;
            const height = container.clientHeight || 50;
            const padding = { left: 30, right: 10, top: 6, bottom: 15 };
            const rssiValues = rssiData.map(d => d.rssi);
            const dataMin = Math.min(...rssiValues);
            const dataMax = Math.max(...rssiValues);
            // A little headroom so the line never touches the frame, then
            // snapped to 5 dBm so gridline labels land on round numbers.
            const minRssi = Math.floor((dataMin - 3) / 5) * 5;
            const maxRssi = Math.ceil((dataMax + 3) / 5) * 5;
            const range = (maxRssi - minRssi) || 10;
            const xScale = (i) => padding.left + (i / (rssiData.length - 1)) * (width - padding.left - padding.right);
            const yScale = (rssi) => padding.top + (1 - (rssi - minRssi) / range) * (height - padding.top - padding.bottom);
            const linePath = rssiData.map((d, i) => (i === 0 ? 'M' : 'L') + xScale(i) + ',' + yScale(d.rssi)).join(' ');
            const areaPath = linePath + ' L' + xScale(rssiData.length - 1) + ',' + (height - padding.bottom) + ' L' + padding.left + ',' + (height - padding.bottom) + ' Z';
            const firstTime = new Date(rssiData[0].timestamp);
            const lastTime = new Date(rssiData[rssiData.length - 1].timestamp);
            const formatTime = (d) => d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

            // 4 evenly-spaced horizontal gridlines across the device's own
            // observed range, plus 3 dashed vertical time dividers --
            // same "quartered grid" language as the live chart, just
            // scaled to this device's real history instead of a fixed
            // -30/-100 window.
            let grid = '';
            for (let i = 0; i <= 3; i++) {
                const dbm = Math.round(minRssi + range * i / 3);
                const y = yScale(dbm);
                grid += '<line x1="' + padding.left + '" y1="' + y + '" x2="' + width + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1" opacity="' + (i === 0 || i === 3 ? '1' : '0.6') + '" stroke-dasharray="' + (i === 0 || i === 3 ? 'none' : '3,4') + '"/>';
                grid += '<text x="2" y="' + (y + 3) + '" class="rssi-label" font-size="8">' + dbm + '</text>';
            }
            grid += '<line x1="' + padding.left + '" y1="' + padding.top + '" x2="' + padding.left + '" y2="' + (height - padding.bottom) + '" stroke="var(--border-color)" stroke-width="1.2"/>';
            for (let c = 1; c < 4; c++) {
                const x = padding.left + (width - padding.left - padding.right) * c / 4;
                grid += '<line x1="' + x + '" y1="' + padding.top + '" x2="' + x + '" y2="' + (height - padding.bottom) + '" stroke="var(--border-color)" stroke-width="0.75" stroke-dasharray="3,5" opacity="0.5"/>';
            }

            container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" preserveAspectRatio="none">' +
                '<defs><linearGradient id="rssiGradient" x1="0%" y1="0%" x2="0%" y2="100%">' +
                '<stop offset="0%" style="stop-color: var(--text-primary); stop-opacity: 0.25"/>' +
                '<stop offset="100%" style="stop-color: var(--text-primary); stop-opacity: 0.03"/>' +
                '</linearGradient></defs>' +
                grid +
                '<path class="rssi-area" d="' + areaPath + '"/>' +
                '<path class="rssi-line" d="' + linePath + '"/>' +
                '<text class="rssi-label" x="' + padding.left + '" y="' + (height - 2) + '">' + formatTime(firstTime) + '</text>' +
                '<text class="rssi-label" x="' + (width - padding.right) + '" y="' + (height - 2) + '" text-anchor="end">' + formatTime(lastTime) + '</text>' +
                '</svg>';
        }

        function setMuteBtn(muted) {
            const b = document.getElementById('mute-btn');
            if (!b) return;
            b.textContent = muted ? 'Muted' : 'Mute';
            b.className = muted ? 'btn active' : 'btn';
            b.dataset.muted = muted ? '1' : '';
        }

        async function toggleMute(mac) {
            const b = document.getElementById('mute-btn');
            const muted = !(b && b.dataset.muted);
            try {
                const r = await fetch('/api/device/' + encodeURIComponent(mac) + '/notify', {method: 'POST',
                    headers: {'Content-Type': 'application/json'}, body: JSON.stringify({event: 'arrive', mode: muted ? 'off' : null})});
                if (r.ok) setMuteBtn(muted);
            } catch (error) { console.error('Error:', error); }
        }

        async function toggleWatch(mac) {
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' });
                const data = await response.json();
                const btn = document.getElementById('watch-btn');
                if (data.watched) {
                    btn.textContent = '★ Watching';
                    btn.className = 'btn btn-watch active';
                } else {
                    btn.textContent = '☆ Watch';
                    btn.className = 'btn btn-watch';
                }
                refreshDevices();
            } catch (error) { console.error('Error:', error); }
        }

        // Live Signal panel -- polls a short recent window while the
        // Device Details modal is open, for a Fieldwatch-style "signal
        // trend + presence" view (OffGridPete/Fieldwatch, MIT licensed,
        // reimplemented against BlueWatch's own sightings data). Started
        // from renderModal(), stopped from closeModal() so the timer
        // never outlives the modal it's updating.
        const LIVE_SIGNAL_WINDOW_MINUTES = 15;
        const LIVE_SIGNAL_POLL_MS = 1000;

        function startLiveSignalPolling(mac) {
            stopLiveSignalPolling();
            fetchAndRenderLiveSignal(mac);
            fetchAndRenderLive(mac);
            fetchAndRenderEars(mac);
            let ticks = 0;
            liveSignalPollTimer = setInterval(function() {
                if (mac !== currentDeviceMac) { stopLiveSignalPolling(); return; }
                fetchAndRenderLiveSignal(mac);
                fetchAndRenderLive(mac);
                if (++ticks % 3 === 0) fetchAndRenderEars(mac);
            }, LIVE_SIGNAL_POLL_MS);
        }

        // "Heard by" row: which radios hear this device -- this BlueWatch's
        // own and every remote ear (Config > Ears) -- strongest first, with
        // the nearest one called out. Hidden until at least one ear exists.
        function earLabel(r) {
            if (r.local) return 'This BlueWatch';
            return r.listener === r.ear || r.listener === 'ear' ? r.ear : r.listener + ' (' + r.ear + ')';
        }

        async function fetchAndRenderEars(mac) {
            const item = document.getElementById('ears-heard-item');
            const el = document.getElementById('ears-heard');
            if (!item || !el) return;
            let data;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/ears');
                data = await response.json();
            } catch (error) { return; }
            if (mac !== currentDeviceMac || !data.has_ears) return;
            const live = (data.live || []).slice().sort(function(a, b) {
                return (a.seconds_ago > 60) - (b.seconds_ago > 60) || (b.rssi_cal != null ? b.rssi_cal : b.rssi) - (a.rssi_cal != null ? a.rssi_cal : a.rssi);
            });
            const nearest = data.nearest;
            // One ear (e.g. a single Home Assistant) -> the room name says it
            // all; several ears -> keep the ear name to tell rooms apart.
            const earCount = new Set(live.filter(function(r) { return !r.local; }).map(function(r) { return r.ear; })).size;
            const rowLabel = function(r) { return earCount > 1 || r.local ? earLabel(r) : (r.listener === 'ear' ? r.ear : r.listener); };
            let html = '';
            if (nearest) {
                html += '<div style="margin-bottom: 0.35rem;">Nearest: <strong style="color: var(--accent-blue, #58a6ff);">' + escapeHtml(earLabel(nearest)) + '</strong></div>';
            }
            html += live.map(function(r) {
                const lvl = r.rssi_cal != null ? r.rssi_cal : r.rssi;
                const pct = Math.max(4, Math.min(100, Math.round((lvl + 100) / 70 * 100)));
                const stale = r.seconds_ago > 60;
                const isNearest = nearest && earLabel(r) === earLabel(nearest);
                return '<div style="display: grid; grid-template-columns: minmax(7rem, 12rem) 1fr 4.2rem 3.2rem; gap: 0.5rem; align-items: center; opacity: ' + (stale ? '0.5' : '1') + ';">' +
                    '<span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;' + (isNearest ? ' font-weight: 600;' : '') + '" title="' + escapeHtml(earLabel(r)) + '">' + escapeHtml(rowLabel(r)) + '</span>' +
                    '<span style="height: 6px; border-radius: 3px; background: var(--bg-tertiary);"><span style="display: block; height: 100%; width: ' + pct + '%; border-radius: 3px; background: ' + (isNearest ? 'var(--accent-blue, #58a6ff)' : 'var(--text-muted)') + ';"></span></span>' +
                    '<span class="mono" style="text-align: right;"' + (r.offset ? ' title="' + r.rssi + ' dBm heard, ' + (r.offset > 0 ? '+' : '') + r.offset + ' dB calibration"' : '') + '>' + Math.round(lvl) + ' dBm' + (r.offset ? '*' : '') + '</span>' +
                    '<span class="mono" style="text-align: right; color: var(--text-muted);">' + formatDurationCompact(r.seconds_ago) + '</span>' +
                    '</div>';
            }).join('');
            if (!live.length) {
                const last = (data.history || [])[0];
                html += last
                    ? '<span style="color: var(--text-muted);">Not heard right now · last by ' + escapeHtml(last.listener === 'ear' ? last.ear_name : last.listener + ' (' + last.ear_name + ')') + ', ' + new Date(last.last_heard).toLocaleString() + '</span>'
                    : '<span style="color: var(--text-muted);">Not heard by any remote ear yet</span>';
            }
            el.innerHTML = html;
            item.hidden = false;
        }

        // Device Details > Live (see /api/device/{mac}/live, livesignal.py):
        // every advertisement/frame of the last 60 s, per radio path.
        const LIVE_WORDS = {
            steady: ['Steady', 'holding still'], closer: ['Closer', 'signal is rising'],
            further: ['Further', 'signal is falling'], moving: ['Moving', 'signal is jumping around'],
            quiet: ['Quiet', 'nothing heard'], waiting: ['Listening', 'waiting for the first advert']
        };
        function liveSet(id, text) { const el = document.getElementById(id); if (el) el.textContent = text; }
        function liveQuality(rssi) { return Math.max(0, Math.min(99, Math.round((rssi + 100) / 70 * 100))); }
        function liveBar(rssi, median) {
            const lo = -100, hi = -30, n = 24;
            const frac = v => Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
            const on = Math.round(frac(rssi) * n);
            const mid = median != null ? Math.round(frac(median) * n) : n;
            let html = '<span class="live-bar">';
            for (let i = 0; i < n; i++) html += '<i class="' + (i < on ? (i >= mid ? 'hi' : 'lo') : '') + '"></i>';
            if (median != null) html += '<b style="left: calc(' + (frac(median) * 100).toFixed(1) + '% - 1px);" title="median"></b>';
            return html + '</span>';
        }
        function liveTrace(samples, st, smooth) {
            const W = 640, H = 150, win = 60, padR = 46;
            if (!samples.length) return '';
            const vals = samples.map(s => s[1]);
            let lo = Math.min.apply(null, vals) - 4, hi = Math.max.apply(null, vals) + 6;
            if (hi - lo < 18) { const mid = (hi + lo) / 2; lo = mid - 9; hi = mid + 9; }
            const x = t => ((t + win) / win * (W - padR)).toFixed(1);
            const y = v => (H - 6 - (v - lo) / (hi - lo) * (H - 16)).toFixed(1);
            let d = '';
            samples.forEach((s, i) => { d += (i ? ' H' + x(s[0]) + ' V' + y(s[1]) : 'M' + x(s[0]) + ' ' + y(s[1])); });
            const last = samples[samples.length - 1];
            d += ' H' + x(0);
            const area = d + ' V' + H + ' H' + x(samples[0][0]) + ' Z';
            let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">' +
                '<defs><pattern id="liveHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hatch" x1="0" y1="0" x2="0" y2="7"/></pattern></defs>';
            [-45, -30, -15].forEach(t => {
                svg += '<line class="grid" x1="' + x(t) + '" x2="' + x(t) + '" y1="0" y2="' + H + '"/><text class="lbl" x="' + (Number(x(t)) + 3) + '" y="' + (H - 5) + '">' + t + 's</text>';
            });
            svg += '<path class="fill" d="' + area + '"/>';
            if (st.median != null) {
                const my = y(st.median);
                svg += '<line class="med" x1="0" x2="' + (W - padR) + '" y1="' + my + '" y2="' + my + '"/>' +
                    '<text class="medlbl" x="5" y="' + (Number(my) - 4) + '">MEDIAN ' + Math.round(st.median) + '</text>';
            }
            // Raw adverts as a faint step line, the smoothed signal on top.
            let sm = '';
            (smooth || []).forEach((p, i) => { sm += (i ? ' L' : 'M') + x(p[0]) + ' ' + y(Math.max(lo, Math.min(hi, p[1]))); });
            svg += '<path class="ln' + (sm ? ' raw' : '') + '" d="' + d + '"/>';
            if (sm) svg += '<path class="ln sm" d="' + sm + '"/>';
            const shown = st.now != null ? st.now : last[1];
            const vy = Math.max(12, Math.min(H - 12, Number(y(shown))));
            svg += '<rect class="valbox" x="' + (W - padR + 4) + '" y="' + (vy - 11) + '" width="' + (padR - 8) + '" height="22" rx="2"/>' +
                '<text class="valtxt" x="' + (W - padR / 2) + '" y="' + (vy + 5) + '" text-anchor="middle">' + Math.round(shown) + '</text>';
            return svg + '</svg>';
        }
        // Demo mode (?demo=1): a made-up device walking past four listeners,
        // so the panel can be seen and screenshotted without a real signal.
        function liveDemoData() {
            const now = Date.now() / 1000;
            const paths = [
                {path: 'ble', label: 'This unit (Bluetooth)', base: -64, rate: 9},
                {path: 'ear:1:Garage', label: 'Garage', base: -71, rate: 6},
                {path: 'ear:2:Barn', label: 'Barn', base: -82, rate: 4},
                {path: 'ear:3:Workshop', label: 'Workshop', base: -77, rate: 5}
            ];
            const wave = t => 9 * Math.sin(t / 7) + 6 * Math.sin(t / 2.3) + (Math.sin(t * 3.7) > 0.93 ? 12 : 0);
            const samples = [];
            for (let i = 0; i < 60 * 8; i++) {
                const ago = -60 + i / 8;
                const t = now + ago;
                samples.push([ago, Math.round(-64 + wave(t) + 2 * Math.sin(t * 11.3))]);
            }
            const vals = samples.map(x => x[1]).slice().sort((a, b) => a - b);
            const median = vals[Math.floor(vals.length / 2)];
            const recent = samples.slice(-80).map(x => x[1]), before = samples.slice(-240, -80).map(x => x[1]);
            const avg = a => a.reduce((x, y) => x + y, 0) / a.length;
            const trend = avg(recent) - avg(before);
            const state = trend >= 4 ? 'closer' : trend <= -4 ? 'further' : (Math.max.apply(null, recent) - Math.min.apply(null, recent) > 14 ? 'moving' : 'steady');
            const out = paths.map((p, k) => {
                const r = Math.round(p.base + wave(now + k * 9));
                return {path: p.path, label: p.label, ear: p.label, rssi: r, rate: p.rate + Math.round(Math.sin(now / 3 + k) * 2), seconds_ago: k === 3 && Math.sin(now / 20) > 0.6 ? 22 : 0.3, low: r - 8, high: r + 8};
            }).sort((a, b) => b.rssi - a.rssi);
            const smooth = samples.map((p, i) => { const w = samples.slice(Math.max(0, i - 4), i + 1).map(q => q[1]).sort((a, b) => a - b); return [p[0], w[w.length >> 1]]; });
            return {smooth: smooth, stats: {now: samples[samples.length - 1][1], floor: vals[0], peak: vals[vals.length - 1], spread: vals[vals.length - 1] - vals[0], median: median, rate: 8, state: state}, samples: samples, paths: out};
        }

        async function fetchAndRenderLive(mac) {
            if (!document.getElementById('live-panel')) return;
            let data;
            if (demoMode) {
                data = liveDemoData();
            } else try {
                const r = await fetch('/api/device/' + encodeURIComponent(mac) + '/live');
                if (!r.ok) return;
                data = await r.json();
            } catch (e) { return; }
            if (mac !== currentDeviceMac) return;
            const st = data.stats || {};
            const paths = data.paths || [];
            const word = LIVE_WORDS[st.state] || LIVE_WORDS.waiting;
            const live = st.state && st.state !== 'quiet' && st.state !== 'waiting';
            const stateEl = document.getElementById('live-state');
            if (stateEl) stateEl.className = live ? 'live-on' : 'live-off';
            const radios = Array.from(new Set(paths.map(p => p.path.startsWith('ear:') ? 'ears' : p.path)));
            liveSet('live-radio', radios.length ? radios.map(r => ({ble: 'Bluetooth', wifi: 'Wi-Fi', rf: 'RTL-SDR', ears: 'Remote ears'})[r] || r).join(' + ') : 'listening');
            liveSet('live-rate', (st.rate || 0) + '/s');
            liveSet('live-npaths', paths.length ? (paths.length + (paths.length === 1 ? ' path' : ' paths')) : '');
            liveSet('live-dbm', st.now != null ? st.now + ' dBm' : '— dBm');
            liveSet('live-now', st.now != null ? st.now : '—');
            liveSet('live-floor', st.floor != null ? st.floor : '—');
            liveSet('live-peak', st.peak != null ? st.peak : '—');
            liveSet('live-spread', st.spread != null ? '+' + st.spread : '—');
            liveSet('live-win-title', 'SIGNAL   60 s   ADVERTS ' + (st.rate || 0) + '/s');
            const wordEl = document.getElementById('live-word');
            if (wordEl) {
                wordEl.textContent = live || st.state === 'quiet' ? word[0] : '';
                wordEl.className = 'live-word ' + (st.state || 'waiting');
                wordEl.title = word[1];
            }
            const trace = document.getElementById('live-trace');
            if (trace) trace.innerHTML = liveTrace(data.samples || [], st, data.smooth || []);
            const list = document.getElementById('live-paths');
            if (list) {
                let html = paths.length ? '<span class="h first">Paths ' + paths.length + '</span><span class="h num">dBm</span><span class="h num wide">Rate</span><span class="h">Signal</span><span class="h num wide">Q</span>' : '';
                paths.forEach(p => {
                    const stale = p.seconds_ago > 15 ? ' stale' : '';
                    html += '<span class="nm' + stale + '" title="' + escapeHtml((p.ear || p.label) + (stale ? ' (last heard ' + Math.round(p.seconds_ago) + ' s ago)' : '')) + '">' + escapeHtml(p.label) + '</span>' +
                        '<span class="num' + stale + '">' + p.rssi + '</span>' +
                        '<span class="num wide' + stale + '">' + p.rate + '/s</span>' +
                        liveBar(p.rssi, st.median) +
                        '<span class="num wide' + stale + '" title="signal quality 0-99">' + liveQuality(p.rssi) + '</span>';
                });
                list.innerHTML = html;
            }
        }

        function stopLiveSignalPolling() {
            if (liveSignalPollTimer) { clearInterval(liveSignalPollTimer); liveSignalPollTimer = null; }
        }

        function formatDurationCompact(seconds) {
            // "1h 10m" / "14s" style -- matches Fieldwatch's own
            // "first Xh Xm · last Xs" card footer.
            seconds = Math.max(0, Math.round(seconds));
            if (seconds < 60) return seconds + "s";
            const mins = Math.floor(seconds / 60);
            if (mins < 60) return mins + "m";
            const hrs = Math.floor(mins / 60);
            const remMins = mins % 60;
            return hrs + "h" + (remMins ? " " + remMins + "m" : "");
        }

        async function fetchAndRenderLiveSignal(mac) {
            const rssiEl = document.getElementById("live-signal-rssi");
            const trendEl = document.getElementById("live-signal-trend");
            const avgEl = document.getElementById("live-signal-avg");
            const footerEl = document.getElementById("live-signal-footer");
            const chartEl = document.getElementById("live-signal-chart");
            const pctEl = document.getElementById("live-signal-presence-pct");
            const trackEl = document.getElementById("live-signal-presence-track");
            if (!rssiEl) return; // modal closed mid-flight

            let data;
            try {
                const response = await fetch("/api/device/" + encodeURIComponent(mac) + "/live-signal?minutes=" + LIVE_SIGNAL_WINDOW_MINUTES);
                data = await response.json();
            } catch (error) {
                return; // transient -- next poll tick retries
            }
            if (mac !== currentDeviceMac) return; // modal switched devices while this was in flight

            if (data.current_rssi === null || data.current_rssi === undefined) {
                rssiEl.textContent = "—";
                rssiEl.style.color = "var(--text-muted)";
                if (trendEl) trendEl.textContent = "";
            } else {
                const rssi = data.current_rssi;
                rssiEl.textContent = rssi + " dBm";
                rssiEl.style.color = "var(--text-primary)";
                if (trendEl) {
                    // Trend arrow: last sample vs. the average of the
                    // previous few -- same idea as Fieldwatch's RssiTrend
                    // (>>/>/=/</<<), just derived here instead of carried
                    // from the API. Theme text colour throughout, matching the
                    // reference card exactly -- no quality-color coding.
                    const s = data.sightings || [];
                    if (s.length >= 4) {
                        const prevWindow = s.slice(-4, -1);
                        const prevAvg = prevWindow.reduce((a, x) => a + x.rssi, 0) / prevWindow.length;
                        const delta = rssi - prevAvg;
                        let mark = "=";
                        if (delta >= 8) mark = "»";
                        else if (delta >= 3) mark = "›";
                        else if (delta <= -8) mark = "«";
                        else if (delta <= -3) mark = "‹";
                        trendEl.textContent = mark;
                        trendEl.style.color = "var(--text-primary)";
                    } else {
                        trendEl.textContent = "";
                    }
                }
            }

            if (pctEl) pctEl.textContent = (data.presence_pct || 0) + "%";
            if (trackEl) renderPresenceTrack(trackEl, data.sightings || [], LIVE_SIGNAL_WINDOW_MINUTES);

            const s = data.sightings || [];
            if (avgEl) {
                if (s.length) {
                    const avg = Math.round(s.reduce((a, x) => a + x.rssi, 0) / s.length);
                    avgEl.textContent = "avg " + avg;
                } else {
                    avgEl.textContent = "avg —";
                }
            }
            if (footerEl) {
                if (s.length) {
                    const firstTs = new Date(s[0].timestamp).getTime();
                    const firstAgo = (Date.now() - firstTs) / 1000;
                    const lastAgo = data.last_seen_seconds_ago;
                    footerEl.textContent = "first " + formatDurationCompact(firstAgo)
                        + " · last " + (lastAgo == null ? "—" : formatDurationCompact(lastAgo));
                } else {
                    footerEl.textContent = "no signal in the last " + LIVE_SIGNAL_WINDOW_MINUTES + " min";
                }
            }

            if (chartEl) {
                if (data.sightings && data.sightings.length >= 2) {
                    renderLiveSignalChart(chartEl, data.sightings);
                } else {
                    chartEl.innerHTML = '<div style="color: var(--text-muted); font-size: 0.7rem; text-align: center; padding-top: 1rem;">Not enough recent data yet</div>';
                }
            }
        }

        function renderLiveSignalChart(container, sightings) {
            const width = container.clientWidth - 20 || 200;
            const height = container.clientHeight || 64;
            const padding = { left: 28, right: 6, top: 8, bottom: 14 };
            // Fixed y-axis (unlike renderRssiChart's auto-scaled one) so the
            // chart doesn't visibly rescale/jitter on every 3s poll tick as
            // new points trickle in -- matches the -30/-50/-70/-100 dBm
            // scale and gridline layout of Fieldwatch's own Signal trend
            // graph (Sparkline() in its Widgets.kt).
            const minRssi = -100, maxRssi = -30;
            const majorTicks = [-30, -50, -70, -100];
            const minorTicks = [-40, -60, -80, -90];
            const xScale = (i) => padding.left + (i / (sightings.length - 1)) * (width - padding.left - padding.right);
            const yScale = (rssi) => {
                const clamped = Math.max(minRssi, Math.min(maxRssi, rssi));
                return padding.top + (1 - (clamped - minRssi) / (maxRssi - minRssi)) * (height - padding.top - padding.bottom);
            };
            const lastRssi = sightings[sightings.length - 1].rssi;
            const lineColor = "var(--text-primary)";
            const linePath = sightings.map((s, i) => (i === 0 ? "M" : "L") + xScale(i) + "," + yScale(s.rssi)).join(" ");
            const areaPath = linePath + " L" + xScale(sightings.length - 1) + "," + (height - padding.bottom) + " L" + padding.left + "," + (height - padding.bottom) + " Z";

            let grid = "";
            majorTicks.forEach((dbm) => {
                const y = yScale(dbm);
                grid += '<line x1="' + padding.left + '" y1="' + y + '" x2="' + width + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1"/>';
                grid += '<text x="2" y="' + (y + 3) + '" class="rssi-label" font-size="8">' + dbm + "</text>";
            });
            minorTicks.forEach((dbm) => {
                const y = yScale(dbm);
                grid += '<line x1="' + padding.left + '" y1="' + y + '" x2="' + width + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="0.75" stroke-dasharray="3,4" opacity="0.6"/>';
            });
            grid += '<line x1="' + padding.left + '" y1="' + yScale(-30) + '" x2="' + padding.left + '" y2="' + yScale(-100) + '" stroke="var(--border-color)" stroke-width="1.2"/>';
            // Three vertical dashed dividers across the time axis, same
            // "quartered" look as Fieldwatch's own gridlines.
            for (let c = 1; c < 4; c++) {
                const x = padding.left + (width - padding.left - padding.right) * c / 4;
                grid += '<line x1="' + x + '" y1="' + yScale(-30) + '" x2="' + x + '" y2="' + yScale(-100) + '" stroke="var(--border-color)" stroke-width="0.75" stroke-dasharray="3,5" opacity="0.5"/>';
            }

            const lastX = xScale(sightings.length - 1);
            const lastY = yScale(lastRssi);

            container.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '" preserveAspectRatio="none">' +
                '<defs><linearGradient id="liveSignalGradient" x1="0%" y1="0%" x2="0%" y2="100%">' +
                '<stop offset="0%" style="stop-color: ' + lineColor + '; stop-opacity: 0.3"/>' +
                '<stop offset="100%" style="stop-color: ' + lineColor + '; stop-opacity: 0.05"/>' +
                "</linearGradient></defs>" +
                grid +
                '<path class="rssi-area" d="' + areaPath + '" style="fill: url(#liveSignalGradient); stroke: none;"/>' +
                '<path class="rssi-line" d="' + linePath + '" style="stroke: ' + lineColor + ';"/>' +
                '<circle cx="' + lastX + '" cy="' + lastY + '" r="3.4" style="fill: ' + lineColor + ';"/>' +
                "</svg>";
        }

        function renderPresenceTrack(container, sightings, windowMinutes) {
            // Fieldwatch-style presence track (PresenceTrack() in its
            // Widgets.kt): actual time SPANS the device was present within
            // the window, not just a single aggregate percentage -- groups
            // consecutive sightings less than 45s apart (3x the poll
            // cadence) into one continuous span so brief gaps between
            // individual adverts don't fragment into dozens of slivers.
            const width = container.clientWidth || 260;
            const height = container.clientHeight || 16;
            if (!sightings.length) {
                container.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '"><rect width="' + width + '" height="' + height + '" rx="3" fill="var(--bg-tertiary)"/></svg>';
                return;
            }
            const windowMs = windowMinutes * 60 * 1000;
            const now = Date.now();
            const start = now - windowMs;
            const GAP_MS = 45000;
            const spans = [];
            let spanStart = null, prevTs = null;
            sightings.forEach((s) => {
                const ts = new Date(s.timestamp).getTime();
                if (spanStart === null) {
                    spanStart = ts;
                } else if (ts - prevTs > GAP_MS) {
                    spans.push([spanStart, prevTs]);
                    spanStart = ts;
                }
                prevTs = ts;
            });
            if (spanStart !== null) spans.push([spanStart, prevTs]);

            const xOf = (ts) => ((Math.max(start, Math.min(now, ts)) - start) / windowMs) * width;
            let bars = '<rect width="' + width + '" height="' + height + '" rx="3" fill="var(--bg-tertiary)"/>';
            spans.forEach(([a, b]) => {
                const x1 = xOf(a), x2 = xOf(b);
                const w = Math.max(2, x2 - x1);
                bars += '<rect x="' + x1 + '" y="' + (height * 0.15) + '" width="' + w + '" height="' + (height * 0.7) + '" rx="1.5" fill="var(--accent-blue)" opacity="0.85"/>';
            });
            container.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '" preserveAspectRatio="none">' + bars + "</svg>";
        }

        function closeModal() {
            stopLiveSignalPolling();
            document.getElementById('device-modal').classList.remove('active');
        }

        function csvField(val) {
            const s = String(val);
            if (s.includes(',') || s.includes('"') || s.includes('\\n')) {
                return '"' + s.replace(/"/g, '""') + '"';
            }
            return s;
        }

        document.querySelectorAll('.device-table th.sortable').forEach(th => {
            th.addEventListener('click', () => setSort(th.dataset.sort));
        });

        const selectAllCheckbox = document.getElementById('select-all-checkbox');
        if (selectAllCheckbox) {
            selectAllCheckbox.addEventListener('change', toggleSelectAllVisible);
        }

        document.getElementById('search').addEventListener('input', () => {
            if (dateFilteredDevices !== null) {
                renderDevices();
                return;
            }
            selectedMacs.clear();
            lastSelectedIndex = null;
            queueDeviceRefresh(true);
        });
        document.getElementById('device-modal').addEventListener('click', (e) => { if (e.target.id === 'device-modal') closeModal(); });
        document.getElementById('shortcuts-modal').addEventListener('click', (e) => { if (e.target.id === 'shortcuts-modal') closeShortcutsModal(); });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ignore if typing in input/textarea
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

            const modalActive = document.getElementById('device-modal').classList.contains('active');

            if (e.key === 'Escape') {
                closeModal();
                closeShortcutsModal();
            } else if (e.key === 'r' || e.key === 'R') {
                // Refresh
                refreshDevices();
            } else if (e.key === '/') {
                // Focus search
                e.preventDefault();
                document.getElementById('search').focus();
            } else if (e.key === 'w' && modalActive && currentDeviceMac) {
                // Toggle watch on current device
                toggleWatch(currentDeviceMac);
            } else if (e.key === '1') {
                document.querySelector('[data-filter="all"]').click();
            } else if (e.key === '2') {
                document.querySelector('[data-filter="watched"]').click();
            } else if (e.key === '3') {
                document.querySelector('[data-filter="phone"]').click();
            } else if (e.key === '4') {
                document.querySelector('[data-filter="laptop"]').click();
            } else if (e.key === '5') {
                document.querySelector('[data-filter="audio"]').click();
            } else if (e.key === '?') {
                showShortcutsModal();
            }
        });

        function toDatetimeLocalValue(date) {
            const pad = n => String(n).padStart(2, '0');
            return date.getFullYear() + '-' + pad(date.getMonth() + 1) + '-' + pad(date.getDate()) +
                'T' + pad(date.getHours()) + ':' + pad(date.getMinutes());
        }

        (function initDateRangeDefaults() {
            const startEl = document.getElementById('search-start');
            const endEl = document.getElementById('search-end');
            if (!startEl || !endEl) return;
            const now = new Date();
            const anHourAgo = new Date(now.getTime() - 60 * 60 * 1000);
            startEl.value = formatDateTimeText(anHourAgo);
            endEl.value = formatDateTimeText(now);
        })();

        (function initHideCategorized() {
            const classCb = document.getElementById('hide-classified-toggle');
            if (classCb) classCb.checked = hideClassified;
            const groupCb = document.getElementById('hide-grouped-toggle');
            if (groupCb) groupCb.checked = hideGrouped;
            const namelessCb = document.getElementById('hide-nameless-toggle');
            if (namelessCb) namelessCb.checked = hideNameless;
            const appleCb = document.getElementById('hide-apple-toggle');
            if (appleCb) appleCb.checked = hideApple;
            const seenSlider = document.getElementById('seen-within-slider');
            if (seenSlider) {
                seenSlider.value = String(seenWithinLevel);
                document.getElementById('seen-within-value').textContent = SEEN_WITHIN_LEVELS[seenWithinLevel - 1].label;
            }
        })();

        updateViewToggle();
        updateSortIndicators();
        loadGroupsForBulkSelect();

        // Deep link from the radar: /all#device=<address> opens that device's details.
        (function openDeviceFromHash() {
            const m = location.hash.match(/^#device=(.+)$/);
            if (m) setTimeout(function() { showDevice(decodeURIComponent(m[1])); }, 400);
        })();
        loadCategories();
        setInterval(function() { if (!document.hidden) loadCategoryStats(); }, 15000);
        updateSelectionUI();
        updatePaginationUI();
        refreshDevices();
        setInterval(function() { if (!document.hidden) refreshDevices(); }, 10000);
        loadStatsOverview();
        setInterval(loadStatsOverview, 300000);
        loadPriorityDevices();
        setInterval(function() { if (!document.hidden) loadPriorityDevices(); }, 10000);
        document.addEventListener('visibilitychange', function() { if (!document.hidden) refreshDevices(); });
        startLiveEventStream();
    </script>
</body>
</html>
"""

SETTINGS_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
    <script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BlueWatch</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@700;900&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #1c232c;
            --bg-hover: #242c37;
            --text-primary: #e6edf3;
            --text-secondary: #a6afb9;
            --text-muted: #7d8590;
            --accent-red: #2563eb;
            --accent-blue: #2563eb;
            --accent-green: #16a34a;
            --border-color: #30363d;
            --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', Consolas, monospace;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); min-height: 100vh; font-size: 13px; }

        .topbar { background: var(--bg-secondary); border-bottom: 1px solid var(--border-color); padding: 0.5rem 1rem; display: flex; justify-content: space-between; align-items: center; }
        .topbar-left { display: flex; align-items: center; gap: 1.5rem; }
        .brand { display: flex; align-items: center; gap: 0.5rem; text-decoration: none; color: inherit; }
        .brand-icon { color: var(--accent-blue); width: 1.1rem; height: 1.1rem; }
        .brand-text { font-weight: 700; font-size: 0.9rem; letter-spacing: 0.05em;  color: var(--accent-blue); }
        .brand-text span { color: #ffffff; }
        .nav { display: flex; gap: 0.25rem; }
        .nav-link { color: var(--text-secondary); text-decoration: none; font-size: 0.75rem; padding: 0.4rem 0.75rem; border-radius: 6px;  letter-spacing: 0.05em; transition: all 0.1s; }
        .nav-link:hover, .nav-link.active { color: var(--text-primary); background: var(--bg-tertiary); }
        [data-theme="cyberpunk"] .nav-link { border-bottom: 2px solid transparent; }
    [data-theme="cyberpunk"] .nav-link.active { border-bottom-color: var(--accent-red); border-radius: 6px 6px 0 0; }

        [data-theme="light"] { --bg-primary: #f5f5f5; --bg-secondary: #e8e8e8; --bg-tertiary: #ffffff; --bg-hover: #d8d8d8; --text-primary: #1a1a1a; --text-secondary: #555555; --text-muted: #888888; --accent-red: #2563eb; --accent-green: #16a34a; --border-color: #cccccc; }
        [data-theme="cyberpunk"] { --bg-primary: #060410; --bg-secondary: #0a0d12; --bg-tertiary: #0d1117; --bg-hover: #131a24; --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e; --accent-red: #ff1a8c; --accent-blue: #4f8cff; --accent-cyan: #22d3ee; --accent-orange: #a78bfa; --accent-green: #ff1a8c; --border-color: #16222e; }
        [data-theme="cyberpunk"] .panel { position: relative; border-radius: 4px; }
        [data-theme="cyberpunk"] .panel::before, [data-theme="cyberpunk"] .panel::after { content: ''; position: absolute; width: 0.55rem; height: 0.55rem; pointer-events: none; }
        [data-theme="cyberpunk"] .panel::before { top: -1px; left: -1px; border-top: 2px solid var(--accent-blue); border-left: 2px solid var(--accent-blue); }
        [data-theme="cyberpunk"] .panel::after { bottom: -1px; right: -1px; border-bottom: 2px solid var(--accent-blue); border-right: 2px solid var(--accent-blue); }
        [data-theme="cyberpunk"] .page-heading { text-shadow: 0 0 10px rgba(34, 211, 238, 0.35); }

        .theme-toggle { background: transparent; border: 1px solid var(--border-color); color: var(--text-secondary); font-family: var(--font-mono); font-size: 0.75rem; padding: 0.3rem 0.5rem; cursor: pointer; border-radius: 6px; transition: all 0.1s; }
        .theme-toggle:hover { color: var(--text-primary); border-color: var(--border-active, #999); }

        /* Config hero -- a big glitching title ("CONFIG"), same 3-ghost
           clip-path technique as WDGWars' own "UPLINK" mark (operator's
           reference, wdgwars.pl/uplink): three colored copies of the same
           text sliced in and out on independent rhythms via clip-path, so
           the tears never land in sync. Reacts to the cursor via --gx/--gy
           (see the script block); holds still if the visitor prefers
           reduced motion or has no hover-capable pointer. Uses the app's
           own accent tokens (not WDGWars' own hex values) so it stays
           correct across dark/light/cyberpunk instead of only looking
           right in one theme. */
        /* Hero is a 3-column row: title, nav (wrapped to ~2 lines, about as
           wide as the CONFIG mark itself), and a reserved empty column on
           the right for whatever lands there next. */
        .config-hero { position: relative; display: flex; flex-wrap: wrap; align-items: flex-end; gap: 1rem 2rem; padding: clamp(1.5rem, 4vw, 3rem) 1.25rem 1.25rem; border-bottom: 1px solid var(--border-color); overflow: hidden; }
        .config-hero::after { content: ''; position: absolute; inset: 0; opacity: 0.035; background-image: repeating-linear-gradient(0deg, #fff 0 1px, transparent 1px 2px); pointer-events: none; }
        .hero-title { flex: none; }
        .hero-empty { flex: 1; min-width: 6rem; }
        .config-kana { font-size: 0.8rem; letter-spacing: 0.5em; margin-bottom: 0.4rem; color: var(--accent-cyan, var(--accent-blue)); opacity: 0.8; }
        .mark { position: relative; display: inline-block; font-family: 'Orbitron', var(--font-mono); font-weight: 900; font-size: clamp(2.2rem, 8vw, 4.5rem); line-height: 0.9; letter-spacing: 0.03em; color: var(--text-primary); cursor: default; }
        .mark::before, .mark::after, .mark i { content: attr(data-t); position: absolute; inset: 0; pointer-events: none; mix-blend-mode: screen; font-style: normal; }
        .mark::before { color: var(--accent-cyan, var(--accent-blue)); transform: translate(calc(var(--gx, 0px) * -1.15), calc(var(--gy, 0px) * -1)); animation: mark-a 2.6s steps(1) infinite; }
        .mark::after { color: var(--accent-red); transform: translate(calc(var(--gx, 0px) * 1.15), var(--gy, 0px)); animation: mark-b 3.1s steps(1) infinite; }
        .mark i { color: var(--accent-orange, var(--accent-cyan)); transform: translate(calc(var(--gx, 0px) * .5), calc(var(--gy, 0px) * -1.4)); animation: mark-c 4.3s steps(1) infinite; }
        @keyframes mark-a { 0%, 14% { clip-path: inset(0 0 100% 0); } 15%, 17% { clip-path: inset(8% 0 74% 0); } 18%, 52% { clip-path: inset(0 0 100% 0); } 53%, 55% { clip-path: inset(46% 0 32% 0); } 56%, 85% { clip-path: inset(0 0 100% 0); } 86%, 89% { clip-path: inset(70% 0 12% 0); } 90%, 100% { clip-path: inset(0 0 100% 0); } }
        @keyframes mark-b { 0%, 22% { clip-path: inset(100% 0 0 0); } 23%, 26% { clip-path: inset(32% 0 52% 0); } 27%, 61% { clip-path: inset(100% 0 0 0); } 62%, 64% { clip-path: inset(76% 0 8% 0); } 65%, 93% { clip-path: inset(100% 0 0 0); } 94%, 97% { clip-path: inset(12% 0 68% 0); } 98%, 100% { clip-path: inset(100% 0 0 0); } }
        @keyframes mark-c { 0%, 40% { clip-path: inset(100% 0 0 0); } 41%, 43% { clip-path: inset(58% 0 26% 0); } 44%, 78% { clip-path: inset(100% 0 0 0); } 79%, 81% { clip-path: inset(20% 0 62% 0); } 82%, 100% { clip-path: inset(100% 0 0 0); } }
        @media (prefers-reduced-motion: reduce) { .mark::before, .mark::after, .mark i { display: none; } }

        /* Nav lives in the hero now (see .config-hero above), wrapped to
           roughly the CONFIG mark's own width rather than a full-width
           strip -- was a left sidebar, then a horizontal strip below the
           title; both moved here per operator feedback. */
        .config-nav { flex: 0 1 auto; display: flex; flex-wrap: wrap; align-content: flex-start; gap: 0.25rem 1rem; max-width: 40rem; padding-bottom: 0.2rem; }
        .config-nav a { color: var(--text-muted); text-decoration: none; font-size: 0.72rem; padding: 0.2rem 0; letter-spacing: 0.08em; border-bottom: 2px solid transparent; transition: all 0.15s; }
        .config-nav a:hover { color: var(--text-secondary); }
        .config-nav a.active { color: var(--text-primary); border-bottom-color: var(--accent-red); }
        @media (max-width: 700px) {
            .config-hero { flex-direction: column; align-items: flex-start; }
            .config-nav { max-width: none; }
            .hero-empty { display: none; }
        }

        .main { max-width: 700px; margin: 0 auto; padding: 2rem 1.5rem; }
        .page-header { margin-bottom: 2rem; padding-bottom: 1rem; border-bottom: 1px solid var(--border-color); }
        .page-title { font-size: 0.75rem;  letter-spacing: 0.15em; color: var(--text-muted); margin-bottom: 0.5rem; }
        .page-heading { font-size: 1.25rem; font-weight: 700; }

        .panel { background: var(--bg-secondary); border: 1px solid var(--border-color); border-radius: 10px; margin-bottom: 1.5rem; }
        .panel-header { padding: 0.75rem 1rem; background: var(--bg-tertiary); border-bottom: 1px solid var(--border-color); font-size: 0.7rem;  letter-spacing: 0.1em; color: var(--text-secondary); }
        .panel-body { padding: 1rem; }

        .form-group { margin-bottom: 1rem; }
        .form-label { display: block; font-size: 0.7rem;  letter-spacing: 0.1em; color: var(--text-muted); margin-bottom: 0.5rem; }
        .form-input { width: 100%; padding: 0.6rem 0.75rem; border: 1px solid var(--border-color); border-radius: 6px; background: var(--bg-tertiary); color: var(--text-primary); font-family: var(--font-mono); font-size: 0.8rem; }
        .form-input:focus { outline: none; border-color: var(--accent-red); }

        .form-check { display: flex; align-items: flex-start; gap: 0.75rem; padding: 0.75rem; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; margin-bottom: 0.5rem; cursor: pointer; }
        .form-check:hover { border-color: var(--accent-red); }
        .form-check input { width: 16px; height: 16px; accent-color: var(--accent-red); margin-top: 2px; }
        .form-check-label { font-size: 0.8rem; }
        .form-check-desc { font-size: 0.7rem; color: var(--text-muted); margin-top: 0.25rem; }

        .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
        .form-hint { font-size: 0.7rem; color: var(--text-muted); margin-top: 0.25rem; }

        .btn { padding: 0.6rem 1.25rem; border-radius: 6px; font-family: var(--font-mono); font-size: 0.7rem; font-weight: 500; cursor: pointer; border: 1px solid var(--border-color); background: var(--bg-tertiary); color: var(--text-secondary);  letter-spacing: 0.05em; text-decoration: none; display: inline-block; transition: all 0.1s; }
        .btn:hover { background: var(--bg-hover); color: var(--text-primary); }
        .btn.on { border-color: var(--accent-blue); color: var(--text-primary); background: var(--bg-hover); }
        .btn-primary { background: var(--accent-red); border-color: var(--accent-red); color: white; }
        .btn-primary:hover { background: #1d4ed8; }

        .btn-row { display: flex; gap: 0.75rem; margin-top: 1.5rem; }

        .status-msg { padding: 0.75rem 1rem; border-radius: 6px; font-size: 0.8rem; margin-bottom: 1rem; display: none; border: 1px solid; }
        .status-msg.success { background: rgba(22, 163, 74, 0.1); color: var(--accent-green); border-color: var(--accent-green); display: block; }
        .status-msg.error { background: rgba(220, 38, 38, 0.1); color: var(--accent-red); border-color: var(--accent-red); display: block; }
        .status-msg.inline { margin: 0.75rem 0; }

        .config-tab { display: none; }

        .footer { text-align: center; padding: 1.5rem; font-size: 0.65rem; color: var(--text-muted); border-top: 1px solid var(--border-color); }
        .footer a { color: var(--accent-red); text-decoration: none; }
    </style>
</head>
<body>
    <header class="topbar">
        <div class="topbar-left">
            <a href="/" class="brand"><svg class="brand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg><span class="brand-text">Blue<span>Watch</span></span></a>
            <nav class="nav">
                <a href="/" class="nav-link">Dashboard</a>
                <a href="/all" class="nav-link">All devices</a>
                <a href="/radar" class="nav-link">Radar</a>
                <a href="/crowd" class="nav-link">Crowd</a>
                <a href="/mesh" class="nav-link">Mesh</a>
                <a href="/rf" class="nav-link">RF log</a>
                <a href="/settings" class="nav-link active">Config</a>
            </nav>
        </div>
        <div><button class="theme-toggle" id="theme-toggle" onclick="toggleTheme()" title="Cycle theme: dark / light / cyberpunk">☀</button></div>
    </header>

    <div class="config-hero">
        <div class="hero-title">
            <div class="config-kana">コンフィグ</div>
            <h1 class="mark" id="config-mark" data-t="CONFIG" style="--gx: 0px; --gy: 0px;">CONFIG<i aria-hidden="true"></i></h1>
        </div>
        <nav class="config-nav">
            <a href="#alerts" data-tab="alerts" class="active" onclick="switchTab('alerts')">Alerts</a>
            <a href="#operations" data-tab="operations" onclick="switchTab('operations')">Operations</a>
            <a href="#groups" data-tab="groups" onclick="switchTab('groups')">Groups</a>
            <a href="#classes" data-tab="classes" onclick="switchTab('classes')">Classes</a>
            <a href="#security" data-tab="security" onclick="switchTab('security')">Security</a>
            <a href="#wigle" data-tab="wigle" onclick="switchTab('wigle')">WiGLE</a>
            <a href="#fastpair" data-tab="fastpair" onclick="switchTab('fastpair')">Fast Pair</a>
            <a href="#esp32" data-tab="esp32" onclick="switchTab('esp32')">ESP32 Scanner</a>
            <a href="#ears" data-tab="ears" onclick="switchTab('ears')">Ears</a>
            <a href="#rtl433" data-tab="rtl433" onclick="switchTab('rtl433')">Radios (SDR)</a>
            <a href="#mesh" data-tab="mesh" onclick="switchTab('mesh')">Mesh</a>
            <a href="#sites" data-tab="sites" onclick="switchTab('sites')">Sites</a>
            <a href="#display" data-tab="display" onclick="switchTab('display')">Display</a>
            <a href="#export" data-tab="export" onclick="switchTab('export')">Export</a>
            <a href="#about" data-tab="about" onclick="switchTab('about')">About</a>
        </nav>
        <div class="hero-empty"></div>
    </div>

    <main class="main">
        <div id="status-msg" class="status-msg"></div>

        <!-- Alerts Tab -->
        <div class="config-tab" id="tab-alerts">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Alert Configuration</h1>
            </div>

            <form id="settings-form">
                <div class="panel">
                    <div class="panel-header">Push Notification Channel (ntfy)</div>
                    <div class="panel-body">
                        <div class="form-group">
                            <label class="form-label">Topic Identifier</label>
                            <input type="text" class="form-input" id="ntfy_topic" placeholder="e.g., bluewatch-ops-alerts">
                        </div>
                        <div class="form-group">
                            <label class="form-label">ntfy Server</label>
                            <input type="text" class="form-input" id="ntfy_server" placeholder="https://ntfy.sh">
                            <div class="form-hint">For a self-hosted ntfy. Leave empty for the default (<span id="ntfy_server_default">https://ntfy.sh</span>).</div>
                        </div>
                        <div class="form-group">
                            <label class="form-label">Access Token</label>
                            <input type="password" class="form-input" id="ntfy_token" autocomplete="new-password" placeholder="tk_...">
                            <label class="form-check" id="ntfy_token_clear_row" style="display: none; margin-top: 6px;">
                                <input type="checkbox" id="ntfy_token_clear">
                                <div><div class="form-check-label">Remove saved token</div></div>
                            </label>
                            <div class="form-hint" id="ntfy_token_hint">Only needed for a protected topic. Sent as a Bearer token.</div>
                        </div>
                        <label class="form-check">
                            <input type="checkbox" id="ntfy_enabled">
                            <div>
                                <div class="form-check-label">Enable Push Notifications</div>
                                <div class="form-check-desc">Route alerts through the ntfy server above</div>
                            </div>
                        </label>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Alert Triggers</div>
                    <div class="panel-body">
                        <label class="form-check">
                            <input type="checkbox" id="notify_new_device">
                            <div>
                                <div class="form-check-label">New Target Acquired</div>
                                <div class="form-check-desc">Alert on first contact with unknown device</div>
                            </div>
                        </label>
                        <div id="new-device-threshold-field" style="display: none; margin: 0.5rem 0 0.5rem 2rem;">
                            <label class="form-label">Persistence Threshold (min)</label>
                            <input type="number" class="form-input" id="new_device_threshold_minutes" value="0" min="0" max="1440" style="width: 120px;">
                            <div class="form-hint">0 = immediate alert, &gt;0 = alert after device persists this long</div>
                        </div>
                        <label class="form-check">
                            <input type="checkbox" id="notify_watched_return">
                            <div>
                                <div class="form-check-label">Watched Target Returns</div>
                                <div class="form-check-desc">Alert when monitored target re-enters range</div>
                            </div>
                        </label>
                        <label class="form-check">
                            <input type="checkbox" id="notify_watched_leave">
                            <div>
                                <div class="form-check-label">Watched Target Departs</div>
                                <div class="form-check-desc">Alert when monitored target exits range</div>
                            </div>
                        </label>
                        <label class="form-check">
                            <input type="checkbox" id="notify_watched_approach">
                            <div>
                                <div class="form-check-label">Watched Target Approaching</div>
                                <div class="form-check-desc">Alert when a watched device's signal climbs 15 dB or more within 3 minutes, to -70 dBm or louder: someone carrying it is coming closer. At most once per half hour per device.</div>
                            </div>
                        </label>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Watched Devices</div>
                    <div class="panel-body">
                        <div class="form-hint" style="margin-bottom: 0.5rem;">Every device currently marked as a Watched target (Device of Interest) -- these are what trigger the "Watched Target Returns/Departs" alerts above. Remove one here to stop watching it, same as un-watching it from its device detail page.</div>
                        <div id="watched-devices-list" style="display: flex; flex-direction: column; gap: 0.5rem;">Loading...</div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Type-Based Alerts</div>
                    <div class="panel-body">
                        <div class="form-hint" style="margin-bottom: 0.5rem;">Alert immediately whenever a device of one of these types is detected, regardless of whether it's been categorized -- e.g. a Flipper Zero nearby is worth knowing about every time it reappears, not just once.</div>
                        <div id="type-alert-types" style="display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem;">Loading...</div>
                        <div class="form-group" style="margin: 0.9rem 0 0;">
                            <label class="form-label" for="min_alert_confidence">Minimum Confidence</label>
                            <select id="min_alert_confidence" class="form-input" style="max-width: 22rem;">
                                <option value="low">Low: every match</option>
                                <option value="medium">Medium: skip guesses from a word in the name</option>
                                <option value="high">High: registered IDs and exact protocols only</option>
                            </select>
                            <div class="form-hint">How sure BlueWatch must be of the type before it alerts. High = an ID registered to the maker or an exact protocol (Remote ID, AirTag, Flipper). Medium = a product name or a maker with many products. Low = a word in the name, a generic module, a guess. Drones and types you set by hand always alert. Each device's grade is on Device Details.</div>
                        </div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Detection Thresholds</div>
                    <div class="panel-body">
                        <div class="form-row">
                            <div class="form-group">
                                <label class="form-label">Absence Threshold (min)</label>
                                <input type="number" class="form-input" id="watched_absence_minutes" value="30" min="1" max="1440">
                            </div>
                            <div class="form-group">
                                <label class="form-label">Return Threshold (min)</label>
                                <input type="number" class="form-input" id="watched_return_minutes" value="5" min="1" max="60">
                            </div>
                        </div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">BLE Recon Alerts</div>
                    <div class="panel-body">
                        <div class="form-hint" style="margin-bottom: 0.75rem;">Passive detectors on BLE advertisements already being received. Inspired by AWOKxDAG's "BLE Spam Watch" and "FOLLOW" tracker alert.</div>
                        <label class="form-check">
                            <input type="checkbox" id="ble_spam_alert_enabled">
                            <div>
                                <div class="form-check-label">BLE Advertisement Flood</div>
                                <div class="form-check-desc">Alert on a burst of Apple/Microsoft/Samsung pairing-popup-style advertisements system-wide -- may indicate a spam/DoS attack against nearby phones</div>
                            </div>
                        </label>
                        <div style="margin: 0.5rem 0 0.75rem 2rem; display: flex; gap: 1rem; flex-wrap: wrap;">
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">Threshold (adverts)</label>
                                <input type="number" class="form-input" id="ble_spam_threshold" value="40" min="5" max="1000" style="width: 110px;">
                            </div>
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">Window (seconds)</label>
                                <input type="number" class="form-input" id="ble_spam_window_seconds" value="15" min="3" max="300" style="width: 110px;">
                            </div>
                        </div>
                        <label class="form-check">
                            <input type="checkbox" id="tracker_follow_alert_enabled">
                            <div>
                                <div class="form-check-label">Tracker Lingering Nearby</div>
                                <div class="form-check-desc">Alert once a Find My/Tile/SmartTag-type device has been detected repeatedly over a long enough span -- distinct from Type-Based Alerts above, which fire on every reappearance</div>
                            </div>
                        </label>
                        <div style="margin: 0.5rem 0 0 2rem; display: flex; gap: 1rem; flex-wrap: wrap;">
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">Min. Sightings</label>
                                <input type="number" class="form-input" id="tracker_follow_min_sightings" value="30" min="2" max="10000" style="width: 110px;">
                            </div>
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">Min. Span (minutes)</label>
                                <input type="number" class="form-input" id="tracker_follow_min_minutes" value="20" min="1" max="10080" style="width: 110px;">
                            </div>
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">Max. Gap (minutes)</label>
                                <input type="number" class="form-input" id="tracker_follow_max_gap_minutes" value="20" min="1" max="1440" style="width: 110px;">
                            </div>
                        </div>
                        <div class="form-check-desc" style="margin: 0.35rem 0 0 2rem;">A tag that says it is with its owner is skipped. A Samsung SmartTag away from its owner is followed across address changes. A gap longer than Max. Gap starts the span over.</div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Drones and Names</div>
                    <div class="panel-body">
                        <label class="form-check" style="margin-top: 0;">
                            <input type="checkbox" id="drone_alert_enabled">
                            <div>
                                <div class="form-check-label">Drone Nearby</div>
                                <div class="form-check-desc">Alert at once when any drone is heard, whatever the signal: Remote ID over Bluetooth or Wi-Fi, DJI DroneID, drone makers' address blocks, RC links. One more alert when three or more new drones show up within 10 minutes.</div>
                            </div>
                        </label>
                        <div style="margin: 0.4rem 0 0 2rem;">
                            <button type="button" class="btn" onclick="window.ui2AskNotify && window.ui2AskNotify(this)">Allow desktop alerts in this browser</button>
                            <div class="form-check-desc">A warning box opens on every BlueWatch page. When the tab is in the background, the tab title flashes and, with desktop alerts allowed, a system notification brings it forward when clicked. Desktop alerts need HTTPS. Push alerts (ntfy) reach your phone either way.</div>
                        </div>
                        <div class="form-group" style="margin: 0.75rem 0 0;">
                            <label class="form-label">Names to Watch For</label>
                            <textarea class="form-input" id="watch_names" rows="3" placeholder="One name per line, e.g. veh* or MyCar" style="max-width: 420px;"></textarea>
                            <div class="form-check-desc">Alert when a Bluetooth device or a Wi-Fi network (needs Wi-Fi ears) uses one of these names. Plain text matches the start of the name; * and ? match a whole name. Case is ignored. At least 2 letters or digits.</div>
                        </div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Wi-Fi Alerts</div>
                    <div class="panel-body">
                        <div class="form-group" style="margin-top: 0;">
                            <label class="form-label">Trusted Wi-Fi Networks (needs Wi-Fi ears)</label>
                            <textarea class="form-input" id="trusted_ssids" rows="3" placeholder="One network name per line" style="max-width: 420px;"></textarea>
                            <div class="form-check-desc">For the first days after a name is added, every access point sending it is learned. After that, a new access point with that name alerts when it uses weaker security, comes from another maker or a made-up address, or is far louder than the known ones. BlueWatch never joins the network.</div>
                        </div>
                        <div class="form-group" style="margin: 0;">
                            <label class="form-label">Learn For (days)</label>
                            <input type="number" class="form-input" id="trusted_learn_days" value="3" min="0" max="60" style="width: 110px;">
                        </div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Radio Alerts (RTL-SDR)</div>
                    <div class="panel-body">
                        <label class="form-check" style="margin-top: 0;">
                            <input type="checkbox" id="rf_jam_alert_enabled">
                            <div>
                                <div class="form-check-label">Possible Jamming</div>
                                <div class="form-check-desc">Alert when the noise floor on a hopped frequency (433.92, 868.3 MHz ...) stays far above its normal level. That is what a car-key or alarm jammer looks like. Normal is learned from the last 24 hours; nothing alerts during the first hour. See the band monitor on the RF log page.</div>
                            </div>
                        </label>
                        <div style="margin: 0.5rem 0 0 2rem; display: flex; gap: 1rem; flex-wrap: wrap;">
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">Over Normal (dB)</label>
                                <input type="number" class="form-input" id="rf_jam_threshold_db" value="10" min="3" max="40" style="width: 110px;">
                            </div>
                            <div class="form-group" style="margin: 0;">
                                <label class="form-label">For (minutes)</label>
                                <input type="number" class="form-input" id="rf_jam_minutes" value="2" min="1" max="60" style="width: 110px;">
                            </div>
                        </div>
                    </div>
                </div>

                <div class="btn-row">
                    <button type="submit" class="btn btn-primary">Save Configuration</button>
                    <a href="/" class="btn">Cancel</a>
                </div>
            </form>
        </div>

        <!-- Operations Tab -->
        <div class="config-tab" id="tab-operations">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Operations</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Never store</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: .5rem;">Addresses BlueWatch should never record: your own phones, a neighbour who asked, a whole maker's address block. One per line: a full address (AA:BB:CC:DD:EE:FF) or the first 3 to 5 bytes (AA:BB:CC). Text after # is a note. A listed device is not stored, not shown and never alerts.</p>
                    <textarea class="form-input" id="exclude-list" rows="5" style="max-width: 32rem; font-family: var(--font-mono, monospace);" placeholder="AA:BB:CC:DD:EE:FF  # my phone&#10;F0:C8:8B           # a whole maker block"></textarea>
                    <div style="margin-top: .5rem; display: flex; gap: .5rem; flex-wrap: wrap; align-items: center;">
                        <button class="btn" type="button" onclick="saveExclude(false)">Save</button>
                        <button class="btn" type="button" onclick="if (confirm('Delete every stored device on this list, with its history? This cannot be undone.')) saveExclude(true)">Save and delete stored matches</button>
                        <span id="exclude-saved" class="form-check-desc"></span>
                    </div>
                </div>
            </div>

            <form id="operations-form">
                <div class="panel">
                    <div class="panel-header">Heartbeat Check-In</div>
                    <div class="panel-body">
                        <div class="form-group">
                            <label class="form-label">Heartbeat URL</label>
                            <input type="url" class="form-input" id="heartbeat_url" placeholder="e.g., https://uptime.example.com/api/push/abc123">
                            <div class="form-hint">POST JSON payload with hostname, uptime, device count. Leave empty to disable.</div>
                        </div>
                        <div class="form-group">
                            <label class="form-label">Interval (seconds)</label>
                            <input type="number" class="form-input" id="heartbeat_interval" value="300" min="30" max="86400" style="width: 160px;">
                            <div class="form-hint">How often to send heartbeat pings (default: 300s / 5 min)</div>
                        </div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Web Server</div>
                    <div class="panel-body">
                        <div class="form-group">
                            <label class="form-label">Port</label>
                            <input type="number" class="form-input" id="web_port" placeholder="8080" min="1" max="65535" style="width: 160px;">
                            <div class="form-hint">Change the dashboard's port if 8080 conflicts with another device on the network. Takes effect on the next restart of the bluewatch service (systemctl restart bluewatch) -- saving alone doesn't rebind it live. Leave empty for the default (8080).</div>
                        </div>
                    </div>
                </div>

                <div class="panel">
                    <div class="panel-header">Storage Rotation</div>
                    <div class="panel-body">
                        <div class="form-group">
                            <label class="form-label">Prune Sightings Older Than (days)</label>
                            <input type="number" class="form-input" id="prune_days" value="0" min="0" max="3650" style="width: 160px;">
                            <div class="form-hint">Automatically prune records older than this many days. 0 = keep forever.</div>
                        </div>
                        <div class="form-group">
                            <label class="form-label">Only Prune Devices With Fewer Than (sightings)</label>
                            <input type="number" class="form-input" id="prune_min_sightings" value="0" min="0" max="1000000" style="width: 160px;">
                            <div class="form-hint">When set above 0, pruning removes whole stale devices (and their sightings) that are both older than the age limit and have fewer than this many total sightings. Watched devices and devices assigned to any category are never pruned. 0 = prune old sightings by age only, keeping device records.</div>
                        </div>
                        <div class="form-group">
                            <label class="form-label">Forget Devices Not Seen For (days)</label>
                            <input type="number" class="form-input" id="device_retention_days" value="0" min="0" max="3650" style="width: 160px;">
                            <div class="form-hint">Removes device records (and their sightings) that have not been seen for this many days, however often they were seen before. Most of them are rotating Bluetooth addresses that never come back. Watched, categorised, named and noted devices, and devices linked to a known identity, are always kept. Runs hourly. 0 = keep forever.</div>
                        </div>
                    </div>
                </div>

                <div class="btn-row">
                    <button type="submit" class="btn btn-primary">Save Configuration</button>
                    <a href="/" class="btn">Cancel</a>
                </div>
            </form>
        </div>

        <!-- Groups Tab -->
        <div class="config-tab" id="tab-groups">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Device Groups</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Device Groups</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Organize targets into custom groups for easier tracking</p>
                    <div id="groups-list" style="margin-bottom: 1rem;"></div>
                    <div style="display: flex; gap: 0.5rem;">
                        <input type="text" class="form-input" id="new-group-name" placeholder="New group name" style="flex: 1;">
                        <input type="color" id="new-group-color" value="#3b82f6" style="width: 40px; height: 38px; border: 1px solid var(--border-color); background: var(--bg-tertiary); cursor: pointer;">
                        <button type="button" class="btn btn-primary" onclick="createGroup()">Add Group</button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Classes Tab -->
        <div class="config-tab" id="tab-classes">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Device Classes</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Custom Classes</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">BlueWatch ships with a set of built-in device classes (Phone, Watch, Camera, etc.) that the automatic classifier assigns. Add your own here for anything that doesn't fit -- e.g. a "Lawnmower" class for a robotic mower -- and it becomes selectable in every device's Type dropdown, same as a built-in one. Built-in classes can't be edited or removed here.</p>
                    <div id="custom-types-list" style="display: flex; flex-direction: column; gap: 0.5rem; margin-bottom: 1rem;">Loading...</div>
                    <div style="display: flex; gap: 0.5rem;">
                        <input type="text" class="form-input" id="new-type-icon" placeholder="[MOW]" style="width: 90px;" maxlength="12">
                        <input type="text" class="form-input" id="new-type-label" placeholder="New class name, e.g. Lawnmower" style="flex: 1;">
                        <button type="button" class="btn btn-primary" onclick="createCustomType()">Add Class</button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Security Tab -->
        <div class="config-tab" id="tab-security">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Access Control</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Access Control</div>
                <div class="panel-body">
                    <label class="form-check">
                        <input type="checkbox" id="auth_enabled">
                        <div>
                            <div class="form-check-label">Enable Authentication</div>
                            <div class="form-check-desc">Require login to access the dashboard</div>
                        </div>
                    </label>
                    <div id="auth-fields" style="display: none; margin-top: 1rem;">
                        <div class="form-group">
                            <label class="form-label">Username</label>
                            <input type="text" class="form-input" id="auth_username" autocapitalize="none" autocorrect="off" spellcheck="false" autocomplete="username">
                        </div>
                        <div class="form-group">
                            <label class="form-label">Password</label>
                            <input type="password" class="form-input" id="auth_password" autocomplete="new-password" placeholder="Enter new password">
                        </div>
                    </div>
                    <div class="btn-row" style="margin-top: 1rem;">
                        <button type="button" class="btn btn-primary" onclick="saveAuthSettings()">Update Access Control</button>
                        <button type="button" class="btn" onclick="logout()" id="logout-btn" style="display: none;">Logout</button>
                    </div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">HTTPS</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: .6rem;">Serve the dashboard over HTTPS on its own port, beside plain HTTP (which the CYD display, ears and Home Assistant keep using). Browsers only allow desktop drone alerts on HTTPS. <b>Self-signed</b>: BlueWatch makes its own certificate; download it below and mark it trusted on each phone or PC, or accept the browser warning. <b>Own certificate</b>: paste one from Let's Encrypt (needs your own domain, DNS-01), <code>tailscale cert</code> (a *.ts.net name) or your own CA. A public CA cannot issue one for a 192.168.x.x address.</p>
                    <div class="form-row">
                        <div class="form-group"><label class="form-label">HTTPS</label><select class="form-input" id="tls-mode"><option value="off">Off</option><option value="self-signed">Self-signed</option><option value="own">Own certificate</option></select></div>
                        <div class="form-group"><label class="form-label">Port</label><input class="form-input" id="tls-port" type="number" min="1" max="65535" style="width: 7rem;"></div>
                    </div>
                    <div id="tls-own" hidden>
                        <div class="form-group"><label class="form-label">Certificate (PEM, with chain)</label><textarea class="form-input" id="tls-cert" rows="4" style="font-family: var(--font-mono, monospace); max-width: 36rem;" placeholder="-----BEGIN CERTIFICATE-----"></textarea></div>
                        <div class="form-group"><label class="form-label">Private key (PEM)</label><textarea class="form-input" id="tls-key" rows="4" style="font-family: var(--font-mono, monospace); max-width: 36rem;" placeholder="-----BEGIN PRIVATE KEY-----"></textarea></div>
                    </div>
                    <div style="display: flex; gap: .5rem; flex-wrap: wrap; align-items: center; margin-top: .4rem;">
                        <button class="btn" type="button" onclick="saveTls(false)">Save</button>
                        <button class="btn" type="button" id="tls-renew" onclick="saveTls(true)">New self-signed certificate</button>
                        <a class="btn" id="tls-download" href="/api/tls/certificate.crt">Download certificate</a>
                    </div>
                    <div id="tls-status" class="form-check-desc" style="margin-top: .5rem;"></div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Identity Resolving Keys (IRK)</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Add an IRK from one of your own devices to cryptographically resolve its privacy-randomized address across rotations -- proof, not a name-matching guess. Only works for devices you hold the key for; there's no way to resolve a stranger's randomized address.</p>
                    <div id="irk-keys-list" style="margin-bottom: 1rem;"></div>
                    <div style="display: flex; gap: 0.5rem;">
                        <input type="text" class="form-input" id="new-irk-label" placeholder="Label (e.g. My Phone)" style="flex: 1;">
                        <input type="text" class="form-input" id="new-irk-hex" placeholder="IRK (32 hex chars)" style="flex: 2;">
                        <button type="button" class="btn btn-primary" onclick="createIrkKey()">Add</button>
                    </div>
                </div>
            </div>

        </div>

        <!-- WiGLE Tab -->
        <div class="config-tab" id="tab-wigle">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">WiGLE Vendor Lookup</h1>
            </div>

            <div class="panel">
                <div class="panel-header">WiGLE Vendor Lookup</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Fills in a vendor/name for devices our own OUI lookups can't identify, using WiGLE.net's crowdsourced Bluetooth database. Only ever reads a device's recorded name -- never its location history. Free-tier quota is small, so at most 1 new lookup is spent per scan cycle. This key lives only in this instance's database, not in the source code, so it's never carried along into a fork or shared copy of this project.</p>
                    <div id="wigle-status" style="font-size: 0.8rem; margin-bottom: 1rem; color: var(--text-muted);">Loading...</div>
                    <div style="display: flex; gap: 0.5rem;">
                        <input type="text" class="form-input" id="wigle-api-name" placeholder="API Name" style="flex: 1;">
                        <input type="password" class="form-input" id="wigle-api-token" placeholder="API Token" style="flex: 1;">
                        <button type="button" class="btn btn-primary" onclick="saveWigleSettings()">Save</button>
                        <button type="button" class="btn" id="wigle-clear-btn" onclick="clearWigleSettings()" style="display: none;">Clear</button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Fast Pair Tab -->
        <div class="config-tab" id="tab-fastpair">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Fast Pair Verification</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Fast Pair Anti-Spoof Verification</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.75rem;">Fast Pair is Google's Bluetooth pairing protocol, used by many earbuds, speakers, and Android accessories to announce what they are. BlueWatch already identifies Fast Pair devices for free, automatically, with no setup -- it looks up the Model ID each device broadcasts in a bundled offline database of ~2,900 known devices.</p>
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">The toggle below is a separate, optional extra: a genuine Fast Pair device holds a secret key proving it really is the Model ID it claims to be. When enabled, "Scan Unit" can challenge a device to prove this, catching a spoofed or cloned advertisement pretending to be a device it isn't. This check only works for Model IDs you've manually added a verification key for (see below) -- it changes nothing about the free identification above, which keeps working regardless.</p>
                    <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
                        <input type="checkbox" id="fastpair-enabled" onchange="saveFastpairSettings()">
                        <label for="fastpair-enabled" style="font-size: 0.85rem;">Enable the extra spoof-check challenge in Scan Unit</label>
                    </div>
                    <details style="font-size: 0.75rem; color: var(--text-muted);">
                        <summary style="cursor: pointer;">How do I add a verification key for a device?</summary>
                        <p style="margin-top: 0.5rem;">Google does not publish a self-service API for looking up a device model's Anti-Spoofing Public Key -- this spoof-check only works for models you've added by hand to the local key file on the BlueWatch host (<code>fastpair_keys.json</code> under its data directory), mapping a 3-byte Model ID to its 64-byte public key from a source you trust. Without an entry there for a given device, BlueWatch simply skips the check for it (the free name/manufacturer identification still applies).</p>
                    </details>
                </div>
            </div>
        </div>

        <!-- ESP32 Scanner Tab -->
        <div class="config-tab" id="tab-esp32">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">ESP32 Scanner</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Second BLE Radio (ESP32-S3)</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">If you have an ESP32-S3 flashed with <a href="https://github.com/blesploit/esp32-firmware" target="_blank" rel="noopener" style="color: var(--accent-blue);">blesploit's observer firmware</a>, plug it into a USB port on this host. It appears as a USB-Ethernet device and exposes a raw BLE advertisement feed over WebSocket -- BlueWatch runs it purely as an independent second radio (passive observation only, no connecting/cloning), so it keeps listening continuously even while the built-in adapter is busy with a Scan Unit poll.</p>
                    <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
                        <input type="checkbox" id="esp32-enabled" onchange="saveEsp32Settings()">
                        <label for="esp32-enabled" style="font-size: 0.85rem;">Enable ESP32 second scanner</label>
                    </div>
                    <div style="display: flex; gap: 0.5rem; align-items: center;">
                        <label for="esp32-host" style="font-size: 0.8rem; color: var(--text-muted); white-space: nowrap;">Host / IP</label>
                        <input type="text" class="form-input" id="esp32-host" placeholder="192.168.5.1" style="max-width: 12rem;" onchange="saveEsp32Settings()">
                    </div>
                </div>
            </div>
        </div>

        <!-- Remote Ears Tab -->
        <div class="config-tab" id="tab-ears">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Remote Ears</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Perimeter</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: .5rem;">Put ears around the property (garage, barn, gate) and give each a zone and a ring below. BlueWatch's own radio is the inner zone named here. Alerts: something heard by an outer ear and then within 5 minutes by an inner one ("coming in"), and a never-seen device by an outer ear in the quiet hours. Categorized and watched devices are expected and do not alert.</p>
                    <div class="form-row">
                        <div class="form-group"><label class="form-label">This radio's zone</label><input class="form-input" id="per-main" placeholder="House" maxlength="30"></div>
                        <div class="form-group"><label class="form-label">Quiet hours</label><select class="form-input" id="per-quiet-mode" onchange="perMode()" style="width: auto;"><option value="auto">Learned from this place</option><option value="manual">Set by hand</option></select></div>
                        <div class="form-group" id="per-quiet-hours"><label class="form-label">From / to</label><span style="display:flex; gap:.3rem;"><select class="form-input" id="per-quiet-a" style="width: auto;"><option value="00">00:00</option><option value="01">01:00</option><option value="02">02:00</option><option value="03">03:00</option><option value="04">04:00</option><option value="05">05:00</option><option value="06">06:00</option><option value="07">07:00</option><option value="08">08:00</option><option value="09">09:00</option><option value="10">10:00</option><option value="11">11:00</option><option value="12">12:00</option><option value="13">13:00</option><option value="14">14:00</option><option value="15">15:00</option><option value="16">16:00</option><option value="17">17:00</option><option value="18">18:00</option><option value="19">19:00</option><option value="20">20:00</option><option value="21">21:00</option><option value="22">22:00</option><option value="23">23:00</option></select><select class="form-input" id="per-quiet-b" style="width: auto;"><option value="00">00:00</option><option value="01">01:00</option><option value="02">02:00</option><option value="03">03:00</option><option value="04">04:00</option><option value="05">05:00</option><option value="06">06:00</option><option value="07">07:00</option><option value="08">08:00</option><option value="09">09:00</option><option value="10">10:00</option><option value="11">11:00</option><option value="12">12:00</option><option value="13">13:00</option><option value="14">14:00</option><option value="15">15:00</option><option value="16">16:00</option><option value="17">17:00</option><option value="18">18:00</option><option value="19">19:00</option><option value="20">20:00</option><option value="21">21:00</option><option value="22">22:00</option><option value="23">23:00</option></select></span></div>
                        <div class="form-group" style="align-self: flex-end;"><button class="btn" type="button" onclick="savePerimeter()">Save</button></div>
                    </div>
                    <div id="per-now" class="form-check-desc"></div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Extra listeners around the house</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">An ear is another passive Bluetooth listener that reports what it hears to this BlueWatch: Home Assistant with its Bluetooth proxies (the <strong>BlueWatch Ears</strong> integration), a second Raspberry Pi running <code>bluewatch-ear</code>, or anything else that speaks the small ear API. Devices heard by an ear show up as normal, and Device Details shows which listener hears them loudest -- in practice, which room they are in. Ears only listen; nothing is ever transmitted.</p>
                    <div id="ears-list" style="font-size: 0.8rem;"><span style="color: var(--text-muted);">Loading…</span></div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Add an ear</div>
                <div class="panel-body">
                    <div style="display: flex; gap: 0.5rem; align-items: center; flex-wrap: wrap;">
                        <input type="text" class="form-input" id="ear-new-name" placeholder="e.g. Home Assistant, Garage Pi" maxlength="40" style="max-width: 16rem;" onkeydown="if (event.key === 'Enter') createEar()">
                        <button class="btn" onclick="createEar()">Create ear token</button>
                    </div>
                    <div id="ear-new-result" hidden style="margin-top: 1rem; font-size: 0.8rem;">
                        <p style="margin-bottom: 0.5rem;">Token for <strong id="ear-new-result-name"></strong>. Copy it now -- BlueWatch only keeps a fingerprint of it and cannot show it again.</p>
                        <div style="display: flex; gap: 0.5rem; align-items: center; margin-bottom: 1rem;">
                            <input type="text" class="form-input mono" id="ear-new-token" readonly style="font-size: 0.75rem;" onclick="this.select()">
                            <button class="btn" onclick="copyEarText('ear-new-token')">Copy</button>
                        </div>
                        <div style="color: var(--text-muted); font-size: 0.75rem; line-height: 1.6;">
                            <div><strong style="color: var(--text-secondary);">Home Assistant:</strong> install the BlueWatch Ears integration, then enter <span class="mono" id="ear-new-url"></span> and the token.</div>
                            <div><strong style="color: var(--text-secondary);">Another Linux box / Pi:</strong></div>
                            <pre class="mono" id="ear-new-cli" style="white-space: pre-wrap; word-break: break-all; background: var(--bg-tertiary); padding: 0.5rem; border-radius: 6px; margin: 0.25rem 0 0;"></pre>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <!-- RTL-SDR Tab -->
        <div class="config-tab" id="tab-rtl433">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Radios (SDR)</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Radios and their jobs</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.75rem;">Every RTL-SDR and HackRF plugged into this host, and what each one does. Several can run at once, each with its own job. Receive only: BlueWatch starts only receiving tools for these radios (rtl_433) and never the HackRF's transmit tool. A HackRF needs the <code>hackrf</code> and <code>soapysdr-module-hackrf</code> packages.</p>
                    <div id="sdr-list" style="font-size: 0.8rem;">Looking for radios…</div>
                    <p style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.5rem;">Changes apply within 30 seconds. <b>rtl_433</b> uses the frequencies below; <b>rtl_433 on 868 MHz</b> parks a second radio (or the HackRF) there so neither has to hop.</p>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Sub-GHz Discovery (433/868 MHz)</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">If an RTL-SDR dongle is plugged into this host, BlueWatch runs <a href="https://github.com/merbanan/rtl_433" target="_blank" rel="noopener" style="color: var(--accent-blue);">rtl_433</a> to passively receive on the 433/868 MHz ISM band -- TPMS (tyre pressure) sensors, weather stations, doorbells, remotes and more, alongside Bluetooth and LAN devices. Receive only: nothing is ever transmitted. Off entirely if no dongle or the <code>rtl_433</code> tool is present, regardless of this setting.</p>
                    <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem;">
                        <input type="checkbox" id="rtl433-enabled" onchange="saveRtl433Settings()">
                        <label for="rtl433-enabled" style="font-size: 0.85rem;">Enable sub-GHz discovery</label>
                    </div>
                    <div style="display: flex; gap: 0.5rem; align-items: center;">
                        <label for="rtl433-frequencies" style="font-size: 0.8rem; color: var(--text-muted); white-space: nowrap;">Frequencies</label>
                        <input type="text" class="form-input" id="rtl433-frequencies" placeholder="433.92M,868.3M" style="max-width: 16rem;" onchange="saveRtl433Settings()">
                    </div>
                    <p style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.5rem;">Comma-separated, hopped between every few seconds. 433.92M covers almost everything; 868.3M catches some newer sensors and doorbells too.</p>
                    <div style="display: flex; gap: 0.5rem; align-items: center; margin-top: 1rem;">
                        <label for="rtl433-meters" style="font-size: 0.8rem; color: var(--text-muted); white-space: nowrap;">Utility meters</label>
                        <select class="form-input" id="rtl433-meters" style="max-width: 16rem;" onchange="saveRtl433Settings()">
                            <option value="off">Off</option>
                            <option value="eu">Europe (Wireless M-Bus, 868.95 MHz)</option>
                            <option value="na">North America (ERT, Neptune, Badger, 912-916 MHz)</option>
                        </select>
                    </div>
                    <p style="font-size: 0.7rem; color: var(--text-muted); margin-top: 0.5rem;">Adds the frequencies wireless water, heat, gas and electricity meters send on to the hop list above. Each frequency gets an equal share of the dongle's time. Meters are shown by ID and maker only: their readings say when a home is in use, so BlueWatch never stores them. In North America, 868.3M in the list above can be removed.</p>
                </div>
            </div>
        </div>

        <!-- Mesh Tab -->
        <div class="config-tab" id="tab-mesh">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Mesh</h1>
            </div>
            <div class="panel">
                <div class="panel-header">This node</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.75rem;">BlueWatch works like a listening repeater or room server: it logs everything on the public Meshtastic and MeshCore channels, and you can reply from the Mesh page. Replies go out through your LoRa listener board (its own LoRa chip), or else your own Meshtastic or MeshCore node. Nothing is sent unless you press Send.</p>
                    <div class="form-row">
                        <div class="form-group"><label class="form-label">Node name</label><input class="form-input" id="mesh-node-name" maxlength="30" placeholder="BlueWatch"></div>
                        <div class="form-group"><label class="form-label">Short name (4)</label><input class="form-input" id="mesh-short-name" maxlength="4" placeholder="BW" style="width: 6rem;"></div>
                        <div class="form-group"><label class="form-label">Meshtastic node number</label><input class="form-input" id="mesh-node-id" readonly style="width: 9rem; font-family: var(--font-mono, monospace);"></div>
                    </div>
                </div>
            </div>
            <div class="panel">
                <div class="panel-header">Radio settings</div>
                <div class="panel-body">
                    <div class="form-row">
                        <div class="form-group"><label class="form-label">Region</label><select class="form-input" id="mesh-region"></select></div>
                        <div class="form-group"><label class="form-label">Meshtastic preset</label><select class="form-input" id="mesh-preset"></select></div>
                        <div class="form-group"><label class="form-label">Meshtastic channel name</label><input class="form-input" id="mesh-channel" maxlength="11" placeholder="LongFast"></div>
                    </div>
                    <div id="mesh-custom" hidden style="margin-top: .5rem;">
                        <div class="form-check-desc" style="margin-bottom: .4rem;">Rest of the world: the frequency, bandwidth (kHz), spreading factor and coding rate (5-8) your local meshes use.</div>
                        <div class="form-row" data-net="meshtastic"><div class="form-group"><label class="form-label">Meshtastic MHz</label><input class="form-input mc-f"></div><div class="form-group"><label class="form-label">BW</label><input class="form-input mc-bw" style="width:6rem"></div><div class="form-group"><label class="form-label">SF</label><input class="form-input mc-sf" style="width:5rem"></div><div class="form-group"><label class="form-label">CR</label><input class="form-input mc-cr" style="width:5rem"></div></div>
                        <div class="form-row" data-net="meshcore"><div class="form-group"><label class="form-label">MeshCore MHz</label><input class="form-input mc-f"></div><div class="form-group"><label class="form-label">BW</label><input class="form-input mc-bw" style="width:6rem"></div><div class="form-group"><label class="form-label">SF</label><input class="form-input mc-sf" style="width:5rem"></div><div class="form-group"><label class="form-label">CR</label><input class="form-input mc-cr" style="width:5rem"></div></div>
                    </div>
                    <div id="mesh-radios" class="form-check-desc" style="margin-top: .6rem; font-family: var(--font-mono, monospace);"></div>
                    <div class="form-group" style="margin-top: .75rem;"><label class="form-label">TX key for LoRa boards on TCP</label><input class="form-input" id="mesh-tx-key" maxlength="40" placeholder="unchanged" style="max-width: 20rem;">
                        <div class="form-check-desc">Only needed when a listener board is reached over Wi-Fi (tcp:). Set the same key on the board with <code>txkey &lt;key&gt;</code> over USB. Over USB no key is needed.</div></div>
                    <button class="btn" type="button" onclick="saveMeshConfig()">Save</button> <span id="mesh-saved" class="form-check-desc"></span>
                </div>
            </div>
        </div>

        <!-- Sites Tab -->
        <div class="config-tab" id="tab-sites">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Sites</h1>
            </div>
            <div class="panel">
                <div class="panel-header">This BlueWatch as a site</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: .5rem;">A cabin, a workshop or a relative's house can run its own BlueWatch and show up on your main one. Give this one a name and a site token, then add it on the main BlueWatch below with its address and the token. Each site keeps its own devices and alerts; the main one shows counts, open alerts and drones per site. Connect sites over a VPN (Tailscale, WireGuard), never through an open port.</p>
                    <div class="form-row">
                        <div class="form-group"><label class="form-label">Site name</label><input class="form-input" id="site-name" maxlength="40" placeholder="Cabin"></div>
                        <div class="form-group" style="align-self: flex-end;"><button class="btn" type="button" onclick="saveSites({ site_name: document.getElementById('site-name').value })">Save name</button>
                            <button class="btn" type="button" onclick="if (confirm('Make a new site token? The old one stops working.')) saveSites({ new_token: true })">New site token</button></div>
                    </div>
                    <div id="site-token" class="form-check-desc" style="font-family: var(--font-mono, monospace);"></div>
                </div>
            </div>
            <div class="panel">
                <div class="panel-header">Other sites</div>
                <div class="panel-body">
                    <div id="sites-list" style="font-size: .8rem;"></div>
                    <div class="form-row" style="margin-top: .6rem;">
                        <div class="form-group"><label class="form-label">Name</label><input class="form-input" id="site-new-name" maxlength="40" placeholder="Cabin"></div>
                        <div class="form-group"><label class="form-label">Address</label><input class="form-input" id="site-new-url" placeholder="http://cabin-pi.tailnet.ts.net:8080" style="min-width: 18rem;"></div>
                        <div class="form-group"><label class="form-label">Site token</label><input class="form-input" id="site-new-token" placeholder="bws_…"></div>
                        <div class="form-group"><label class="form-label">HTTPS fingerprint (self-signed only)</label><input class="form-input" id="site-new-fp" placeholder="SHA-256, optional"></div>
                        <div class="form-group" style="align-self: flex-end;"><button class="btn" type="button" onclick="addSite()">Add</button></div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Display Tab -->
        <div class="config-tab" id="tab-display">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Display</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Theme</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Stored in this browser only -- each device/browser remembers its own choice.</p>
                    <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
                        <button class="btn" id="theme-btn-dark" onclick="setDisplayTheme('dark')">Dark</button>
                        <button class="btn" id="theme-btn-light" onclick="setDisplayTheme('light')">Light</button>
                        <button class="btn" id="theme-btn-cyberpunk" onclick="setDisplayTheme('cyberpunk')">Cyberpunk</button>
                    </div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Contrast</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Feature request, Contrast. Softens background/text/border within the selected theme -- 100 is normal, lower reduces contrast.</p>
                    <div style="display: flex; align-items: center; gap: 0.75rem; max-width: 26rem;">
                        <span style="font-size: 0.7rem; color: var(--text-muted);">Soft</span>
                        <input type="range" id="contrast-slider" min="0" max="100" value="100" style="flex: 1;" oninput="onContrastInput(this.value)" onchange="saveContrast(this.value)">
                        <span style="font-size: 0.7rem; color: var(--text-muted);">Full</span>
                        <span id="contrast-value" style="font-size: 0.8rem; min-width: 2.5rem; text-align: right;">100</span>
                    </div>
                    <div style="margin-top: 0.75rem;">
                        <button class="btn" onclick="setContrastPreset(35)">Dim (preset)</button>
                        <button class="btn" onclick="setContrastPreset(100)">Reset to full</button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Export Tab -->
        <div class="config-tab" id="tab-export">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">Export</h1>
            </div>

            <div class="panel">
                <div class="panel-header">Export Devices</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Download every known device (every category included) as a single file.</p>
                    <div style="display: flex; gap: 0.5rem; align-items: center;">
                        <select class="form-input" id="export-format" aria-label="Export format" style="max-width: 10rem;">
                            <option value="csv" selected>CSV</option>
                            <option value="json">JSON</option>
                        </select>
                        <button type="button" class="btn btn-primary" id="export-btn" onclick="exportData()">Export</button>
                    </div>
                    <div style="margin-top: 0.75rem;">
                        <div style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.35rem;">Leave out these categories (for example your own gear, so a file you share does not list it):</div>
                        <div id="export-exclude" style="display: flex; flex-wrap: wrap; gap: 0.35rem 1rem; font-size: 0.75rem;"></div>
                    </div>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">Automatic Export &amp; Cleanup</div>
                <div class="panel-body">
                    <p style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 1rem;">Every night, observations older than the number of days below are written to CSV files (one per day) on this device and then removed from the database, which keeps BlueWatch fast. The device list and the hourly overview behind the statistics graphs are kept.</p>
                    <div class="form-group">
                        <label class="form-check" style="display: flex; align-items: center; gap: 0.5rem; cursor: pointer;">
                            <input type="checkbox" id="auto_export_enabled"> Export and remove old observations automatically
                        </label>
                    </div>
                    <div class="form-group">
                        <label class="form-label">Older than (days)</label>
                        <input type="number" class="form-input" id="auto_export_days" value="14" min="1" max="3650" style="width: 160px;">
                        <div class="form-hint">Files are saved in <span id="auto_export_dir" style="font-family: var(--font-mono);">&hellip;</span></div>
                    </div>
                    <div class="btn-row">
                        <button type="button" class="btn btn-primary" onclick="saveAutoExport()">Save</button>
                        <button type="button" class="btn" id="auto-export-run-btn" onclick="runAutoExport()">Export now</button>
                    </div>
                    <div id="auto-export-summary" style="font-size: 0.75rem; color: var(--text-muted); margin-top: 1rem;"></div>
                    <div id="auto-export-files" style="margin-top: 0.75rem;"></div>
                </div>
            </div>
        </div>

        <!-- About Tab -->
        <div class="config-tab" id="tab-about">
            <div class="page-header">
                <div class="page-title">System Configuration</div>
                <h1 class="page-heading">About</h1>
            </div>

            <div class="panel">
                <div class="panel-body" style="text-align: center; padding: 2rem 1.5rem;">
                    <img src="/assets/logo.png" alt="BlueWatch logo" style="width: 260px; height: 260px; margin-bottom: 1.5rem;">
                    <p style="font-size: 0.85rem; line-height: 1.6; color: var(--text-secondary); max-width: 560px; margin: 0 auto 1rem;">
                        BlueWatch passively detects Bluetooth devices (BLE and Classic) in your area and helps you tell them apart from the noise: categorize the devices you already know, and BlueWatch surfaces the moment something new enters range instead of burying it under dozens of familiar devices.
                    </p>
                    <p style="font-size: 0.85rem; line-height: 1.6; color: var(--text-secondary); max-width: 560px; margin: 0 auto 1rem;">
                        Forked from <a href="https://github.com/dannymcc/bluehood" target="_blank" rel="noopener" style="color: var(--accent-blue);">bluehood</a> by Danny McClelland (MIT licensed), since grown into its own project.
                    </p>
                    <p style="font-size: 0.78rem; color: var(--text-muted); margin-bottom: 0.75rem;">
                        Like BlueWatch? Buy PolarPatch a coffee
                    </p>
                    <a href="https://buymeacoffee.com/p0larpatch" target="_blank" rel="noopener" style="display: inline-block; margin-bottom: 1.5rem;">
                        <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy PolarPatch a coffee" style="height: 42px;">
                    </a>
                    <p style="font-size: 0.8rem; color: var(--text-secondary); margin-bottom: 1.25rem;">
                        Questions or interest? <a href="mailto:p0larpatch@proton.me" style="color: var(--accent-blue);">p0larpatch@proton.me</a>
                    </p>
                    <a href="https://github.com/PolarPatch/BlueWatch" target="_blank" rel="noopener" class="btn btn-primary" style="display: inline-block; text-decoration: none;">View on GitHub</a>
                </div>
            </div>

            <div class="panel">
                <div class="panel-body" style="padding: 1.25rem 1.5rem;">
                    <h2 style="font-size: 0.9rem; margin-bottom: 0.75rem;">What's new</h2>
                    <!--WHATS_NEW-->
                </div>
            </div>
        </div>
    </main>



    <script>
        // Demo mode (?demo=1 before the #tab, or the bluewatch_demo_mode flag), as on the other
        // pages: category and watchlist names become placeholders and addresses are zeroed.
        const demoMode = localStorage.getItem('bluewatch_demo_mode') === 'true' || new URLSearchParams(window.location.search).get('demo') === '1';
        const DEMO_GROUPS = ['Family', 'Guests', 'Home', 'Neighbours', 'Office', 'Vehicles', 'Visitors', 'Work', 'Other'];
        const DEMO_NAMES = ['Guest Phone', 'Kitchen Speaker', 'Smart Plug', 'Wireless Headset', 'Fitness Tracker', 'Smart TV', 'Tablet', 'Car Bluetooth', 'IoT Sensor', 'Robot Vacuum', 'Doorbell Camera', 'Smart Watch', 'Bluetooth Mouse', 'Game Controller', 'E-bike Lock'];
        // Contrast slider (issue #2): interpolates bg/text/border between each
        // theme's own default colors and a softer endpoint, applied as inline
        // custom properties that override whichever [data-theme] is active.
        // 100 = untouched theme default, 0 = softest. See Config > Display.
        const THEME_CONTRAST_ENDPOINTS = {
            dark: {
                full: {'--bg-primary': '#0d1117', '--bg-secondary': '#161b22', '--bg-tertiary': '#1c232c', '--bg-hover': '#242c37', '--text-primary': '#e6edf3', '--text-secondary': '#a6afb9', '--border-color': '#30363d'},
                soft: {'--bg-primary': '#21262d', '--bg-secondary': '#2d333b', '--bg-tertiary': '#343b44', '--bg-hover': '#3a424c', '--text-primary': '#c9d1d9', '--text-secondary': '#9198a1', '--border-color': '#454c56'},
            },
            light: {
                full: {'--bg-primary': '#f5f5f5', '--bg-secondary': '#e8e8e8', '--bg-tertiary': '#ffffff', '--bg-hover': '#d8d8d8', '--text-primary': '#1a1a1a', '--text-secondary': '#555555', '--border-color': '#cccccc'},
                soft: {'--bg-primary': '#e4e4e4', '--bg-secondary': '#d9d9d9', '--bg-tertiary': '#eaeaea', '--bg-hover': '#cfcfcf', '--text-primary': '#3a3a3a', '--text-secondary': '#5f5f5f', '--border-color': '#bbbbbb'},
            },
            cyberpunk: {
                full: {'--bg-primary': '#060410', '--bg-secondary': '#0a0d12', '--bg-tertiary': '#0d1117', '--bg-hover': '#131a24', '--text-primary': '#eaf6fa', '--text-secondary': '#7fa8b8', '--border-color': '#16222e'},
                soft: {'--bg-primary': '#1a1626', '--bg-secondary': '#221c30', '--bg-tertiary': '#282136', '--bg-hover': '#332b42', '--text-primary': '#c9d8de', '--text-secondary': '#7f96a0', '--border-color': '#3a3248'},
            },
        };

        function _hexToRgb(hex) {
            const n = parseInt(hex.slice(1), 16);
            return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
        }
        function _rgbToHex(rgb) {
            return '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
        }
        function _lerpColor(a, b, t) {
            const ra = _hexToRgb(a), rb = _hexToRgb(b);
            return _rgbToHex(ra.map((v, i) => v + (rb[i] - v) * t));
        }

        function getContrast() {
            const v = parseInt(localStorage.getItem('bluewatch_contrast'), 10);
            return isNaN(v) ? 100 : Math.max(0, Math.min(100, v));
        }

        function applyContrast(theme, contrast) {
            const endpoints = THEME_CONTRAST_ENDPOINTS[theme] || THEME_CONTRAST_ENDPOINTS.dark;
            const root = document.documentElement.style;
            const t = (contrast === undefined || contrast === null) ? 100 : contrast;
            if (t >= 100) {
                for (const k of Object.keys(endpoints.full)) root.removeProperty(k);
                return;
            }
            const mix = 1 - (Math.max(0, t) / 100);
            for (const k of Object.keys(endpoints.full)) {
                root.setProperty(k, _lerpColor(endpoints.full[k], endpoints.soft[k], mix));
            }
        }

        function applyTheme(theme) {
            document.documentElement.setAttribute('data-theme', theme);
            applyContrast(theme, getContrast());
            const btn = document.getElementById('theme-toggle');
            if (btn) btn.textContent = theme === 'light' ? '☽' : (theme === 'cyberpunk' ? '⚡' : '☀');
        }
        function toggleTheme() {
            const order = ['dark', 'light', 'cyberpunk'];
            const current = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            const next = order[(order.indexOf(current) + 1) % order.length];
            localStorage.setItem('bluewatch_theme', next);
            applyTheme(next);
        }
        applyTheme(localStorage.getItem('bluewatch_theme') || 'cyberpunk');

        // CONFIG hero glitch -- ghosts lean toward the cursor, same as
        // WDGWars' own UPLINK mark. Skipped entirely for reduced-motion or
        // touch-only visitors (mirrors the CSS's own reduced-motion rule).
        (function() {
            var mark = document.getElementById('config-mark');
            if (!mark) return;
            if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
            if (!window.matchMedia('(hover: hover)').matches) return;
            var rafId = null;
            window.addEventListener('pointermove', function(e) {
                if (rafId) return;
                rafId = requestAnimationFrame(function() {
                    rafId = null;
                    var r = mark.getBoundingClientRect();
                    var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
                    var dx = e.clientX - cx, dy = e.clientY - cy;
                    var d = Math.hypot(dx, dy);
                    var strength = Math.max(0, 1 - d / 760);
                    var k = 16 * strength * strength;
                    mark.style.setProperty('--gx', (dx / (d || 1) * k).toFixed(2) + 'px');
                    mark.style.setProperty('--gy', (dy / (d || 1) * k * 0.5).toFixed(2) + 'px');
                });
            }, { passive: true });
        })();

        function switchTab(tab) {
            document.querySelectorAll('.config-tab').forEach(function(t) { t.style.display = 'none'; });
            document.querySelectorAll('.config-nav a').forEach(function(a) { a.classList.remove('active'); });
            var tabEl = document.getElementById('tab-' + tab);
            if (tabEl) tabEl.style.display = 'block';
            var navEl = document.querySelector('[data-tab="' + tab + '"]');
            if (navEl) navEl.classList.add('active');
            history.replaceState(null, '', '#' + tab);
        }

        async function loadSettings() {
            try {
                const response = await fetch('/api/settings');
                const data = await response.json();
                document.getElementById('ntfy_topic').value = data.ntfy_topic || '';
                document.getElementById('ntfy_enabled').checked = data.ntfy_enabled;
                document.getElementById('ntfy_server').value = data.ntfy_server || '';
                document.getElementById('ntfy_server').placeholder = data.ntfy_server_default || 'https://ntfy.sh';
                document.getElementById('ntfy_server_default').textContent = data.ntfy_server_default || 'https://ntfy.sh';
                document.getElementById('ntfy_token').value = '';
                document.getElementById('ntfy_token_clear').checked = false;
                document.getElementById('ntfy_token_clear_row').style.display = data.ntfy_token_set ? '' : 'none';
                document.getElementById('ntfy_token_hint').textContent = data.ntfy_token_set
                    ? 'A token is saved. Type a new one to replace it, or leave empty to keep it. Changing the server removes it unless you type it again.'
                    : 'Only needed for a protected topic. Sent as a Bearer token.';
                document.getElementById('notify_new_device').checked = data.notify_new_device;
                document.getElementById('new_device_threshold_minutes').value = data.new_device_threshold_minutes || 0;
                document.getElementById('new-device-threshold-field').style.display = data.notify_new_device ? 'block' : 'none';
                document.getElementById('notify_watched_return').checked = data.notify_watched_return;
                document.getElementById('notify_watched_leave').checked = data.notify_watched_leave;
                document.getElementById('notify_watched_approach').checked = !!data.notify_watched_approach;
                document.getElementById('watched_absence_minutes').value = data.watched_absence_minutes;
                document.getElementById('watched_return_minutes').value = data.watched_return_minutes;
                document.getElementById('heartbeat_url').value = data.heartbeat_url || '';
                document.getElementById('heartbeat_interval').value = data.heartbeat_interval || 300;
                document.getElementById('prune_days').value = data.prune_days || 0;
                document.getElementById('prune_min_sightings').value = data.prune_min_sightings || 0;
                document.getElementById('device_retention_days').value = data.device_retention_days || 0;
                document.getElementById('web_port').value = data.web_port || '';
                document.getElementById('ble_spam_alert_enabled').checked = data.ble_spam_alert_enabled;
                document.getElementById('ble_spam_threshold').value = data.ble_spam_threshold || 40;
                document.getElementById('ble_spam_window_seconds').value = data.ble_spam_window_seconds || 15;
                document.getElementById('tracker_follow_alert_enabled').checked = data.tracker_follow_alert_enabled;
                document.getElementById('tracker_follow_min_sightings').value = data.tracker_follow_min_sightings || 30;
                document.getElementById('tracker_follow_min_minutes').value = data.tracker_follow_min_minutes || 20;
                document.getElementById('tracker_follow_max_gap_minutes').value = data.tracker_follow_max_gap_minutes || 20;
                document.getElementById('trusted_ssids').value = data.trusted_ssids || '';
                document.getElementById('drone_alert_enabled').checked = data.drone_alert_enabled !== false;
                document.getElementById('min_alert_confidence').value = data.min_alert_confidence || 'low';
                document.getElementById('watch_names').value = data.watch_names || '';
                document.getElementById('trusted_learn_days').value = (data.trusted_learn_days ?? 3);
                document.getElementById('rf_jam_alert_enabled').checked = data.rf_jam_alert_enabled !== false;
                document.getElementById('rf_jam_threshold_db').value = data.rf_jam_threshold_db || 10;
                document.getElementById('rf_jam_minutes').value = data.rf_jam_minutes || 2;

                const typesResp = await fetch('/api/device-types');
                const typesData = await typesResp.json();
                const selectedTypes = new Set(data.type_alert_types || []);
                document.getElementById('type-alert-types').innerHTML = typesData.types.map(function(t) {
                    return '<label class="form-check" style="flex: 0 0 auto;">'
                        + '<input type="checkbox" class="type-alert-checkbox" value="' + t.value + '"' + (selectedTypes.has(t.value) ? ' checked' : '') + '>'
                        + '<div><div class="form-check-label">' + t.icon + ' ' + t.label + '</div></div>'
                        + '</label>';
                }).join('');
            } catch (error) { showStatus('Error loading configuration', 'error'); }
        }

        async function loadWatchedDevices() {
            const el = document.getElementById('watched-devices-list');
            if (!el) return;
            try {
                const response = await fetch('/api/devices?filter=watched&page_size=250&sort=last_seen&direction=desc');
                const data = await response.json();
                const devices = data.devices || [];
                el.textContent = '';
                if (devices.length === 0) {
                    var empty = document.createElement('div');
                    empty.className = 'form-hint';
                    empty.textContent = 'No devices are currently watched.';
                    el.appendChild(empty);
                    return;
                }
                devices.forEach(function(d) {
                    const name = demoMode ? DEMO_NAMES[devices.indexOf(d) % DEMO_NAMES.length] : (d.friendly_name || d.vendor || d.mac);
                    var row = document.createElement('div');
                    row.style.cssText = 'display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.4rem 0.6rem; background: var(--bg-secondary); border-radius: 6px;';
                    var info = document.createElement('div');
                    info.style.cssText = 'min-width: 0;';
                    var nameLine = document.createElement('div');
                    nameLine.style.cssText = 'font-size: 0.85rem; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;';
                    nameLine.textContent = (d.type_icon || '') + ' ' + name;
                    var macLine = document.createElement('div');
                    macLine.style.cssText = 'font-size: 0.7rem; color: var(--text-muted);';
                    macLine.textContent = demoMode ? '00:00:00:00:00:00' : d.mac;
                    info.appendChild(nameLine);
                    info.appendChild(macLine);
                    var removeBtn = document.createElement('button');
                    removeBtn.type = 'button';
                    removeBtn.className = 'btn';
                    removeBtn.style.cssText = 'flex: 0 0 auto;';
                    removeBtn.textContent = 'Remove';
                    removeBtn.addEventListener('click', function() { unwatchDevice(d.mac); });
                    row.appendChild(info);
                    row.appendChild(removeBtn);
                    el.appendChild(row);
                });
            } catch (error) {
                el.textContent = '';
                var errEl = document.createElement('div');
                errEl.className = 'form-hint';
                errEl.textContent = 'Error loading watched devices.';
                el.appendChild(errEl);
            }
        }

        async function unwatchDevice(mac) {
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' });
                if (response.ok) {
                    showStatus('Removed from watched devices', 'success');
                    loadWatchedDevices();
                } else {
                    showStatus('Error removing watched device', 'error');
                }
            } catch (error) { showStatus('Error removing watched device', 'error'); }
        }

        function gatherAllSettings() {
            return {
                ntfy_topic: document.getElementById('ntfy_topic').value,
                ntfy_enabled: document.getElementById('ntfy_enabled').checked,
                ntfy_server: document.getElementById('ntfy_server').value,
                ntfy_token: document.getElementById('ntfy_token').value,
                ntfy_token_clear: document.getElementById('ntfy_token_clear').checked,
                notify_new_device: document.getElementById('notify_new_device').checked,
                type_alert_types: Array.from(document.querySelectorAll('.type-alert-checkbox:checked')).map(function(el) { return el.value; }),
                new_device_threshold_minutes: parseInt(document.getElementById('new_device_threshold_minutes').value) || 0,
                notify_watched_return: document.getElementById('notify_watched_return').checked,
                notify_watched_leave: document.getElementById('notify_watched_leave').checked,
                notify_watched_approach: document.getElementById('notify_watched_approach').checked,
                watched_absence_minutes: parseInt(document.getElementById('watched_absence_minutes').value),
                watched_return_minutes: parseInt(document.getElementById('watched_return_minutes').value),
                heartbeat_url: document.getElementById('heartbeat_url').value,
                heartbeat_interval: parseInt(document.getElementById('heartbeat_interval').value) || 300,
                prune_days: parseInt(document.getElementById('prune_days').value) || 0,
                prune_min_sightings: parseInt(document.getElementById('prune_min_sightings').value) || 0,
                device_retention_days: parseInt(document.getElementById('device_retention_days').value) || 0,
                web_port: document.getElementById('web_port').value,
                ble_spam_alert_enabled: document.getElementById('ble_spam_alert_enabled').checked,
                ble_spam_threshold: parseInt(document.getElementById('ble_spam_threshold').value) || 40,
                ble_spam_window_seconds: parseInt(document.getElementById('ble_spam_window_seconds').value) || 15,
                tracker_follow_alert_enabled: document.getElementById('tracker_follow_alert_enabled').checked,
                tracker_follow_min_sightings: parseInt(document.getElementById('tracker_follow_min_sightings').value) || 30,
                tracker_follow_min_minutes: parseInt(document.getElementById('tracker_follow_min_minutes').value) || 20,
                tracker_follow_max_gap_minutes: parseInt(document.getElementById('tracker_follow_max_gap_minutes').value) || 20,
                trusted_ssids: document.getElementById('trusted_ssids').value,
                drone_alert_enabled: document.getElementById('drone_alert_enabled').checked,
                min_alert_confidence: document.getElementById('min_alert_confidence').value,
                watch_names: document.getElementById('watch_names').value,
                trusted_learn_days: (() => { const v = parseInt(document.getElementById('trusted_learn_days').value); return isNaN(v) ? 3 : v; })(),
                rf_jam_alert_enabled: document.getElementById('rf_jam_alert_enabled').checked,
                rf_jam_threshold_db: parseInt(document.getElementById('rf_jam_threshold_db').value) || 10,
                rf_jam_minutes: parseInt(document.getElementById('rf_jam_minutes').value) || 2,
            };
        }

        async function saveSettings(e) {
            e.preventDefault();
            try {
                const response = await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(gatherAllSettings()) });
                if (response.ok) {
                    showStatus('Configuration saved', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error saving configuration', 'error');
                }
            } catch (error) { showStatus('Error saving configuration', 'error'); }
        }

        async function saveOperations(e) {
            e.preventDefault();
            try {
                const response = await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(gatherAllSettings()) });
                if (response.ok) {
                    showStatus('Configuration saved', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error saving configuration', 'error');
                }
            } catch (error) { showStatus('Error saving configuration', 'error'); }
        }

        // The status message used to sit at the very top of the page, out of
        // sight when you press a Save button further down. Track the button
        // that was last pressed and show the message directly above its
        // button row (between the last settings box and Save / Cancel).
        let lastActionBtn = null;
        document.addEventListener('click', function(e) {
            const btn = e.target.closest ? e.target.closest('button') : null;
            if (btn) lastActionBtn = btn;
        }, true);
        document.addEventListener('submit', function(e) {
            lastActionBtn = e.submitter || e.target.querySelector('[type="submit"]') || lastActionBtn;
        }, true);

        let statusTimer = null;
        function showStatus(message, type) {
            const el = document.getElementById('status-msg');
            const btn = lastActionBtn;
            let inline = false;
            if (btn && btn.isConnected && btn.offsetParent !== null) {
                const anchor = btn.closest('.btn-row') || btn.parentElement;
                if (anchor && anchor.previousElementSibling !== el) anchor.insertAdjacentElement('beforebegin', el);
                inline = true;
            } else {
                // No button context (e.g. a page-load message): back to the top.
                const main = document.querySelector('main.main');
                if (main && main.firstElementChild !== el) main.insertBefore(el, main.firstChild);
            }
            el.textContent = message;
            el.className = 'status-msg ' + (inline ? 'inline ' : '') + type;
            el.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
            clearTimeout(statusTimer);
            if (type === 'success') statusTimer = setTimeout(function() { el.className = 'status-msg'; }, 4000);
        }

        async function loadAuthStatus() {
            try {
                const response = await fetch('/api/auth/status');
                const data = await response.json();
                document.getElementById('auth_enabled').checked = data.auth_enabled;
                document.getElementById('auth_username').value = data.username || '';
                document.getElementById('auth-fields').style.display = data.auth_enabled ? 'block' : 'none';
                document.getElementById('logout-btn').style.display = data.authenticated && data.auth_enabled ? 'inline-block' : 'none';
            } catch (error) { console.error('Error loading auth status'); }
        }

        document.getElementById('notify_new_device').addEventListener('change', function(e) {
            document.getElementById('new-device-threshold-field').style.display = e.target.checked ? 'block' : 'none';
        });

        document.getElementById('auth_enabled').addEventListener('change', function(e) {
            document.getElementById('auth-fields').style.display = e.target.checked ? 'block' : 'none';
        });

        async function saveAuthSettings() {
            const enabled = document.getElementById('auth_enabled').checked;
            const username = document.getElementById('auth_username').value;
            const password = document.getElementById('auth_password').value;

            if (enabled && (!username || !password)) {
                showStatus('Username and password required', 'error');
                return;
            }

            try {
                const response = await fetch('/api/auth/setup', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ enabled: enabled, username: username, password: password })
                });
                if (response.ok) {
                    showStatus('Access control updated', 'success');
                    document.getElementById('auth_password').value = '';
                    loadAuthStatus();
                } else {
                    const data = await response.json();
                    showStatus(data.error || 'Error updating access control', 'error');
                }
            } catch (error) { showStatus('Error updating access control', 'error'); }
        }

        async function logout() {
            try {
                await fetch('/api/auth/logout', { method: 'POST' });
                window.location.href = '/login';
            } catch (error) { console.error('Logout error'); }
        }

        async function loadGroups() {
            try {
                const response = await fetch('/api/groups');
                const data = await response.json();
                const container = document.getElementById('groups-list');
                if (!data.groups || data.groups.length === 0) {
                    container.textContent = '';
                    var empty = document.createElement('div');
                    empty.style.cssText = 'color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem;';
                    empty.textContent = 'No groups created yet';
                    container.appendChild(empty);
                    return;
                }
                container.textContent = '';
                data.groups.forEach(function(g) {
                    var row = document.createElement('div');
                    row.style.cssText = 'display: flex; align-items: center; gap: 0.75rem; padding: 0.6rem; background: var(--bg-tertiary); border-radius: 3px; margin-bottom: 0.5rem;';
                    var swatch = document.createElement('div');
                    swatch.style.cssText = 'width: 12px; height: 12px; border-radius: 2px; background: ' + g.color + ';';
                    var name = document.createElement('span');
                    name.style.cssText = 'flex: 1; font-size: 0.85rem;';
                    name.textContent = demoMode ? DEMO_GROUPS[data.groups.indexOf(g) % DEMO_GROUPS.length] : g.name;
                    var renameBtn = document.createElement('button');
                    renameBtn.className = 'btn';
                    renameBtn.style.cssText = 'padding: 0.25rem 0.5rem; font-size: 0.7rem;';
                    renameBtn.textContent = 'Rename';
                    renameBtn.addEventListener('click', function() { renameGroup(g); });
                    var btn = document.createElement('button');
                    btn.className = 'btn';
                    btn.style.cssText = 'padding: 0.25rem 0.5rem; font-size: 0.7rem;';
                    btn.textContent = 'Delete';
                    btn.addEventListener('click', function() { deleteGroup(g.id); });
                    row.appendChild(swatch);
                    row.appendChild(name);
                    row.appendChild(renameBtn);
                    row.appendChild(btn);
                    container.appendChild(row);
                });
            } catch (error) { console.error('Error loading groups'); }
        }

        async function createGroup() {
            const name = document.getElementById('new-group-name').value.trim();
            const color = document.getElementById('new-group-color').value;
            if (!name) { showStatus('Group name required', 'error'); return; }

            try {
                const response = await fetch('/api/groups', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: name, color: color, icon: String.fromCodePoint(128193) })
                });
                if (response.ok) {
                    document.getElementById('new-group-name').value = '';
                    loadGroups();
                    showStatus('Group created', 'success');
                } else {
                    showStatus('Error creating group', 'error');
                }
            } catch (error) { showStatus('Error creating group', 'error'); }
        }

        async function loadCustomTypes() {
            try {
                const response = await fetch('/api/custom-types');
                const data = await response.json();
                const container = document.getElementById('custom-types-list');
                if (!container) return;
                container.textContent = '';
                if (!data.types || data.types.length === 0) {
                    var empty = document.createElement('div');
                    empty.style.cssText = 'color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem;';
                    empty.textContent = 'No custom classes yet';
                    container.appendChild(empty);
                    return;
                }
                data.types.forEach(function(t) {
                    var row = document.createElement('div');
                    row.style.cssText = 'display: flex; align-items: center; gap: 0.75rem; padding: 0.6rem; background: var(--bg-tertiary); border-radius: 3px;';
                    var icon = document.createElement('span');
                    icon.style.cssText = 'font-family: monospace; font-size: 0.8rem; color: var(--text-muted); min-width: 3rem;';
                    icon.textContent = t.icon;
                    var label = document.createElement('span');
                    label.style.cssText = 'flex: 1; font-size: 0.85rem;';
                    label.textContent = t.label;
                    var renameBtn = document.createElement('button');
                    renameBtn.className = 'btn';
                    renameBtn.style.cssText = 'padding: 0.25rem 0.5rem; font-size: 0.7rem;';
                    renameBtn.textContent = 'Edit';
                    renameBtn.addEventListener('click', function() { editCustomType(t); });
                    var delBtn = document.createElement('button');
                    delBtn.className = 'btn';
                    delBtn.style.cssText = 'padding: 0.25rem 0.5rem; font-size: 0.7rem;';
                    delBtn.textContent = 'Delete';
                    delBtn.addEventListener('click', function() { deleteCustomType(t.key); });
                    row.appendChild(icon);
                    row.appendChild(label);
                    row.appendChild(renameBtn);
                    row.appendChild(delBtn);
                    container.appendChild(row);
                });
            } catch (error) { console.error('Error loading custom classes'); }
        }

        async function createCustomType() {
            const icon = document.getElementById('new-type-icon').value.trim() || '[???]';
            const label = document.getElementById('new-type-label').value.trim();
            if (!label) { showStatus('Class name required', 'error'); return; }

            try {
                const response = await fetch('/api/custom-types', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ icon: icon, label: label })
                });
                if (response.ok) {
                    document.getElementById('new-type-icon').value = '';
                    document.getElementById('new-type-label').value = '';
                    loadCustomTypes();
                    showStatus('Class created', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error creating class', 'error');
                }
            } catch (error) { showStatus('Error creating class', 'error'); }
        }

        async function editCustomType(t) {
            const newLabel = prompt('Class name', t.label);
            if (newLabel === null) return;
            const trimmedLabel = newLabel.trim();
            if (!trimmedLabel) return;
            const newIcon = prompt('Icon', t.icon);
            if (newIcon === null) return;
            const trimmedIcon = newIcon.trim() || '[???]';
            try {
                const response = await fetch('/api/custom-types/' + encodeURIComponent(t.key), {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ icon: trimmedIcon, label: trimmedLabel })
                });
                if (response.ok) { loadCustomTypes(); showStatus('Class updated', 'success'); }
                else { showStatus('Error updating class', 'error'); }
            } catch (error) { showStatus('Error updating class', 'error'); }
        }

        async function deleteCustomType(key) {
            if (!confirm('Delete this class? Devices already set to it keep the raw value but show as Unknown until reassigned.')) return;
            try {
                const response = await fetch('/api/custom-types/' + encodeURIComponent(key), { method: 'DELETE' });
                if (response.ok) { loadCustomTypes(); showStatus('Class deleted', 'success'); }
                else { showStatus('Error deleting class', 'error'); }
            } catch (error) { showStatus('Error deleting class', 'error'); }
        }

        async function loadIrkKeys() {
            try {
                const response = await fetch('/api/irk-keys');
                const data = await response.json();
                const container = document.getElementById('irk-keys-list');
                if (!container) return;
                if (!data.irk_keys || data.irk_keys.length === 0) {
                    container.textContent = '';
                    var empty = document.createElement('div');
                    empty.style.cssText = 'color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem;';
                    empty.textContent = 'No IRKs configured yet';
                    container.appendChild(empty);
                    return;
                }
                container.textContent = '';
                data.irk_keys.forEach(function(k) {
                    var row = document.createElement('div');
                    row.style.cssText = 'display: flex; align-items: center; gap: 0.75rem; padding: 0.6rem; background: var(--bg-tertiary); border-radius: 3px; margin-bottom: 0.5rem;';
                    var name = document.createElement('span');
                    name.style.cssText = 'flex: 1; font-size: 0.85rem;';
                    name.textContent = k.label + '  ';
                    var maskedSpan = document.createElement('span');
                    maskedSpan.style.cssText = 'color: var(--text-muted); font-size: 0.75rem;';
                    maskedSpan.textContent = k.irk_masked;
                    name.appendChild(maskedSpan);
                    var btn = document.createElement('button');
                    btn.className = 'btn';
                    btn.style.cssText = 'padding: 0.25rem 0.5rem; font-size: 0.7rem;';
                    btn.textContent = 'Delete';
                    btn.addEventListener('click', function() { deleteIrkKey(k.id); });
                    row.appendChild(name);
                    row.appendChild(btn);
                    container.appendChild(row);
                });
            } catch (error) { console.error('Error loading IRK keys'); }
        }

        async function createIrkKey() {
            const label = document.getElementById('new-irk-label').value.trim();
            const irk = document.getElementById('new-irk-hex').value.trim();
            if (!label || !irk) { showStatus('Label and IRK are both required', 'error'); return; }
            try {
                const response = await fetch('/api/irk-keys', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ label: label, irk: irk })
                });
                if (response.ok) {
                    document.getElementById('new-irk-label').value = '';
                    document.getElementById('new-irk-hex').value = '';
                    loadIrkKeys();
                    showStatus('IRK added', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error adding IRK', 'error');
                }
            } catch (error) { showStatus('Error adding IRK', 'error'); }
        }

        async function deleteIrkKey(id) {
            if (!confirm('Delete this IRK?')) return;
            try {
                const response = await fetch('/api/irk-keys/' + id, { method: 'DELETE' });
                if (response.ok) { loadIrkKeys(); showStatus('IRK deleted', 'success'); }
                else { showStatus('Error deleting IRK', 'error'); }
            } catch (error) { showStatus('Error deleting IRK', 'error'); }
        }

        async function loadWigleSettings() {
            const statusEl = document.getElementById('wigle-status');
            const clearBtn = document.getElementById('wigle-clear-btn');
            if (!statusEl) return;
            try {
                const response = await fetch('/api/wigle-settings');
                const data = await response.json();
                if (data.configured) {
                    statusEl.textContent = 'Configured -- ' + data.api_name_masked + ' / ' + data.api_token_masked;
                    statusEl.style.color = 'var(--accent-green)';
                    if (clearBtn) clearBtn.style.display = '';
                } else {
                    statusEl.textContent = 'Not configured';
                    statusEl.style.color = 'var(--text-muted)';
                    if (clearBtn) clearBtn.style.display = 'none';
                }
            } catch (error) {
                statusEl.textContent = 'Error loading status';
            }
        }

        async function saveWigleSettings() {
            const apiName = document.getElementById('wigle-api-name').value.trim();
            const apiToken = document.getElementById('wigle-api-token').value.trim();
            if (!apiName || !apiToken) { showStatus('API Name and API Token are both required', 'error'); return; }
            try {
                const response = await fetch('/api/wigle-settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ api_name: apiName, api_token: apiToken })
                });
                if (response.ok) {
                    document.getElementById('wigle-api-name').value = '';
                    document.getElementById('wigle-api-token').value = '';
                    loadWigleSettings();
        loadFastpairSettings();
        loadEsp32Settings();
        loadRtl433Settings();
        loadWatchedDevices();
        loadDisplaySettings();
                    showStatus('WiGLE credentials saved', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error saving WiGLE credentials', 'error');
                }
            } catch (error) { showStatus('Error saving WiGLE credentials', 'error'); }
        }

        async function clearWigleSettings() {
            if (!confirm('Remove the saved WiGLE credentials?')) return;
            try {
                const response = await fetch('/api/wigle-settings', { method: 'DELETE' });
                if (response.ok) { loadWigleSettings(); showStatus('WiGLE credentials cleared', 'success'); }
                else { showStatus('Error clearing WiGLE credentials', 'error'); }
            } catch (error) { showStatus('Error clearing WiGLE credentials', 'error'); }
        }

        async function loadFastpairSettings() {
            const enabledBox = document.getElementById('fastpair-enabled');
            if (!enabledBox) return;
            try {
                const response = await fetch('/api/fastpair-settings');
                const data = await response.json();
                enabledBox.checked = !!data.enabled;
            } catch (error) { /* leave checkbox as-is */ }
        }

        async function saveFastpairSettings() {
            const enabled = document.getElementById('fastpair-enabled').checked;
            try {
                const response = await fetch('/api/fastpair-settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ enabled: enabled })
                });
                if (response.ok) {
                    showStatus('Fast Pair settings saved', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error saving Fast Pair settings', 'error');
                }
            } catch (error) { showStatus('Error saving Fast Pair settings', 'error'); }
        }

        // --- Remote ears (Config > Ears) ---
        function earEsc(s) {
            return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {
                return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c];
            });
        }

        function earAgo(seconds) {
            if (seconds == null) return 'never';
            if (seconds < 60) return seconds + 's ago';
            if (seconds < 3600) return Math.floor(seconds / 60) + 'm ago';
            if (seconds < 86400) return Math.floor(seconds / 3600) + 'h ago';
            return Math.floor(seconds / 86400) + 'd ago';
        }

        function earWifi(rssi) {
            if (rssi == null) return '';
            const q = rssi >= -60 ? 'strong' : rssi >= -70 ? 'good' : rssi >= -80 ? 'weak' : 'very weak';
            return ' · Wi-Fi ' + rssi + ' dBm (' + q + ')';
        }
        function earStats(e) {
            return (e.devices_today || 0) + ' devices in 24 h · ' + (e.heard_total || 0).toLocaleString() + ' adverts total' +
                earWifi((e.status || {}).wifi_rssi) +
                (e.software ? ' · ' + earEsc(e.software) : '') + (e.last_address ? ' · from ' + earEsc(e.last_address) : '') +
                ' · token …' + earEsc(e.token_hint);
        }
        function earState(e) {
            const st = e.status || {};
            if (!e.enabled) return 'paused';
            if (st.online) return 'listening · ' + earAgo(st.seconds_since);
            if (e.last_contact) return 'quiet · last ' + new Date(e.last_contact).toLocaleString();
            return 'waiting for first contact';
        }
        let earsShape = null;
        async function loadEars(statusOnly) {
            const el = document.getElementById('ears-list');
            if (!el) return;
            let data;
            try {
                const response = await fetch('/api/ears');
                data = await response.json();
            } catch (error) { return; }
            const rows = data.ears || [];
            // what the fields and buttons show; the rest is patched in place
            const shape = JSON.stringify([data.local_rssi_offset, rows.map(function(e) {
                return [e.id, e.name, e.enabled, e.zone, e.ring, e.rssi_offsets, !!(e.status || {}).online,
                        ((e.status || {}).listeners || []).map(function(l) { return l.name; })];
            })]);
            if (statusOnly && shape === earsShape) {
                rows.forEach(function(e) {
                    const s = el.querySelector('[data-ear-state="' + e.id + '"]');
                    const t = el.querySelector('[data-ear-stats="' + e.id + '"]');
                    if (s) s.textContent = '· ' + earState(e);
                    if (t) t.innerHTML = earStats(e);
                });
                return;
            }
            if (statusOnly && el.contains(document.activeElement) &&
                /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement.tagName)) return;
            earsShape = shape;
            if (!rows.length) {
                el.innerHTML = '<span style="color: var(--text-muted);">No ears yet. Create a token below to add one.</span>';
                return;
            }
            const calHint = '<div style="font-size: 0.72rem; color: var(--text-muted); padding-bottom: 0.5rem; border-bottom: 1px solid var(--border-color);">' +
                '<strong style="color: var(--text-secondary);">Calibration</strong> · dB added to what a listener hears before Device Details picks the nearest one. ' +
                'An ear with an amplifier or a better antenna reads louder than it is: give it a minus. Test with one device placed the same distance from two listeners. ' +
                '<div style="margin-top: 0.35rem; display: flex; gap: 0.4rem; align-items: center;">This BlueWatch (own radio) ' + '<input type="number" step="1" min="-30" max="30" class="form-input" style="width: 3.8rem !important; min-width: 0 !important; padding: 0.1rem 0.3rem;" data-ear-local-cal="1" value="' + (data.local_rssi_offset || 0) + '" title="dB added before the nearest listener is picked">' + ' dB</div></div>';
            el.innerHTML = calHint + rows.map(function(e) {
                const offs = e.rssi_offsets || {};
                const st = e.status || {};
                let dot, state;
                if (!e.enabled) { dot = 'var(--text-muted)'; state = 'paused'; }
                else if (st.online) { dot = 'var(--accent-green, #3fb950)'; state = 'listening · ' + earAgo(st.seconds_since); }
                else if (e.last_contact) { dot = 'var(--accent-amber, #d29922)'; state = 'quiet · last ' + new Date(e.last_contact).toLocaleString(); }
                else { dot = 'var(--text-muted)'; state = 'waiting for first contact'; }
                const names = (st.listeners || []).map(function(l) { return l.name; });
                // one listener that is the ear itself: the whole-ear field covers it
                const perListener = names.length > 1 || Object.keys(offs).some(function(k) { return k && names.indexOf(k) < 0; });
                Object.keys(offs).forEach(function(k) { if (k && names.indexOf(k) < 0) names.push(k); });
                const listeners = names.map(function(name) {
                    const l = (st.listeners || []).filter(function(x) { return x.name === name; })[0];
                    return '<span style="display: inline-flex; gap: 0.3rem; align-items: center; padding: 0.05rem 0.2rem 0.05rem 0.45rem; margin: 0.15rem 0.25rem 0 0; border: 1px solid var(--border-color); border-radius: 999px; opacity: ' + (!l || l.seconds_since > 120 ? '0.55' : '1') + ';">' + earEsc(name) +
                        (perListener && name !== 'ear' ? ' ' + '<input type="number" step="1" min="-30" max="30" class="form-input" style="width: 3.8rem !important; min-width: 0 !important; padding: 0.1rem 0.3rem;" data-ear-cal="' + e.id + '" data-ear-listener="' + earEsc(name) + '" value="' + (offs[name] || 0) + '" title="dB added before the nearest listener is picked">' : '') + '</span>';
                }).join('');
                return '<div style="display: flex; gap: 0.75rem; align-items: flex-start; justify-content: space-between; padding: 0.6rem 0; border-bottom: 1px solid var(--border-color);">' +
                    '<div style="min-width: 0;">' +
                    '<div><span style="display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: ' + dot + '; margin-right: 0.4rem;"></span><strong>' + earEsc(e.name) + '</strong> <span style="color: var(--text-muted);" data-ear-state="' + e.id + '">· ' + earEsc(state) + '</span></div>' +
                    '<div style="color: var(--text-muted); font-size: 0.72rem; margin-top: 0.2rem;" data-ear-stats="' + e.id + '">' + earStats(e) + '</div>' +
                    (perListener && listeners ? '<div style="margin-top: 0.2rem; font-size: 0.72rem;">Listeners ' + listeners + '</div>' : '') +
                    '<div style="margin-top: 0.45rem; display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; font-size: 0.72rem;"><span style="width: 5.5rem;">Zone</span>' +
                    '<input class="form-input" style="width: 9rem; padding: 0.2rem 0.4rem;" data-ear-zone="' + e.id + '" value="' + earEsc(e.zone || '') + '" placeholder="Barn, Gate…">' +
                    '<select class="form-input" style="padding: 0.2rem 0.4rem;" data-ear-ring="' + e.id + '">' +
                    ['', 'outer', 'inner'].map(function(r) { return '<option value="' + r + '"' + ((e.ring || '') === r ? ' selected' : '') + '>' +
                        (r === 'outer' ? 'Outer (edge of the property)' : r === 'inner' ? 'Inner (near the house)' : 'Not in the perimeter') + '</option>'; }).join('') +
                    '</select></div>' +
                    '<div style="margin-top: 0.35rem; display: flex; gap: 0.4rem; align-items: center; font-size: 0.72rem;"><span style="width: 5.5rem;">Calibration</span>' + '<input type="number" step="1" min="-30" max="30" class="form-input" style="width: 3.8rem !important; min-width: 0 !important; padding: 0.1rem 0.3rem;" data-ear-cal="' + e.id + '" data-ear-listener="" value="' + (offs[''] || 0) + '" title="dB added before the nearest listener is picked">' + ' dB</div>' +
                    '</div>' +
                    '<div style="display: flex; gap: 0.4rem; flex-shrink: 0;">' +
                    '<button class="btn" style="padding: 0.25rem 0.6rem;" data-ear-toggle="' + e.id + '" data-ear-enabled="' + (e.enabled ? '1' : '0') + '">' + (e.enabled ? 'Pause' : 'Resume') + '</button>' +
                    '<button class="btn" style="padding: 0.25rem 0.6rem;" data-ear-remove="' + e.id + '" data-ear-name="' + earEsc(e.name) + '">Remove</button>' +
                    '</div></div>';
            }).join('');
        }

        document.addEventListener('change', async function(ev) {
            if (ev.target.closest('[data-ear-local-cal]')) {
                await fetch('/api/ears-local', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ offset: +ev.target.value || 0 }) });
                showStatus('Calibration saved', 'success');
                return;
            }
            const cal = ev.target.closest('[data-ear-cal]');
            if (cal) {
                const id = cal.getAttribute('data-ear-cal'), map = {};
                document.querySelectorAll('[data-ear-cal]').forEach(function(i) {
                    if (i.getAttribute('data-ear-cal') === id && +i.value) map[i.getAttribute('data-ear-listener')] = +i.value;
                });
                await fetch('/api/ears/' + id, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rssi_offsets: map }) });
                showStatus('Calibration saved', 'success');
                return;
            }
            const z = ev.target.closest('[data-ear-zone]'), r = ev.target.closest('[data-ear-ring]');
            if (!z && !r) return;
            const id = (z || r).getAttribute(z ? 'data-ear-zone' : 'data-ear-ring');
            await fetch('/api/ears/' + id, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(z ? { zone: z.value } : { ring: r.value }) });
            showStatus(z ? 'Zone saved' : 'Ring saved', 'success');
            earsShape = null; loadEars();
        });
        document.addEventListener('click', async function(ev) {
            const toggle = ev.target.closest('[data-ear-toggle]');
            const remove = ev.target.closest('[data-ear-remove]');
            if (toggle) {
                const id = toggle.getAttribute('data-ear-toggle');
                const enabled = toggle.getAttribute('data-ear-enabled') !== '1';
                await fetch('/api/ears/' + id, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ enabled: enabled }) });
                showStatus(enabled ? 'Ear resumed' : 'Ear paused', 'success');
                loadEars();
            } else if (remove) {
                if (remove.getAttribute('data-confirm') !== '1') {
                    remove.setAttribute('data-confirm', '1');
                    remove.textContent = 'Click again to remove';
                    setTimeout(function() { remove.removeAttribute('data-confirm'); remove.textContent = 'Remove'; }, 4000);
                    return;
                }
                await fetch('/api/ears/' + remove.getAttribute('data-ear-remove'), { method: 'DELETE' });
                showStatus('Ear removed, its token no longer works', 'success');
                loadEars();
            }
        });

        async function createEar() {
            const input = document.getElementById('ear-new-name');
            const name = input.value.trim();
            if (!name) { input.focus(); return; }
            const response = await fetch('/api/ears', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: name }) });
            const data = await response.json().catch(() => ({}));
            if (!response.ok) { showStatus(data.error || 'Could not create ear', 'error'); return; }
            input.value = '';
            const url = window.location.origin;
            document.getElementById('ear-new-result-name').textContent = data.name;
            document.getElementById('ear-new-token').value = data.token;
            document.getElementById('ear-new-url').textContent = url;
            document.getElementById('ear-new-cli').textContent = 'bluewatch-ear --hub ' + url + ' --token ' + data.token + ' --name "' + data.name + '"';
            document.getElementById('ear-new-result').hidden = false;
            showStatus('Ear created', 'success');
            loadEars();
        }

        async function copyEarText(id) {
            const el = document.getElementById(id);
            try { await navigator.clipboard.writeText(el.value); showStatus('Copied', 'success'); }
            catch (error) { el.select(); document.execCommand('copy'); }
        }

        setInterval(function() {
            const tab = document.getElementById('tab-ears');
            // status text only; the fields are redrawn just when they changed
            if (tab && tab.style.display === 'block' && !document.hidden) loadEars(true);
        }, 5000);

        async function loadEsp32Settings() {
            const enabledBox = document.getElementById('esp32-enabled');
            if (!enabledBox) return;
            try {
                const response = await fetch('/api/esp32-scanner-settings');
                const data = await response.json();
                enabledBox.checked = !!data.enabled;
                document.getElementById('esp32-host').value = data.host || '192.168.5.1';
            } catch (error) { /* leave fields as-is */ }
        }

        async function saveEsp32Settings() {
            const enabled = document.getElementById('esp32-enabled').checked;
            const host = document.getElementById('esp32-host').value;
            try {
                const response = await fetch('/api/esp32-scanner-settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ enabled: enabled, host: host })
                });
                if (response.ok) {
                    showStatus('ESP32 scanner settings saved', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error saving ESP32 scanner settings', 'error');
                }
            } catch (error) { showStatus('Error saving ESP32 scanner settings', 'error'); }
        }

        async function loadRtl433Settings() {
            const enabledBox = document.getElementById('rtl433-enabled');
            if (!enabledBox) return;
            try {
                const response = await fetch('/api/rtl433-settings');
                const data = await response.json();
                enabledBox.checked = !!data.enabled;
                document.getElementById('rtl433-frequencies').value = data.frequencies || '433.92M,868.3M';
                document.getElementById('rtl433-meters').value = data.meters || 'off';
            } catch (error) { /* leave fields as-is */ }
        }

        // ---- Sites ----
        var sitesData = { sites: [] };
        function sitesShow(d) { sitesData = d; if (!document.getElementById('site-name')) return;
            document.getElementById('site-name').value = d.site_name || '';
            if (d.token) document.getElementById('site-token').textContent = 'New site token (shown once, copy it now): ' + d.token;
            else document.getElementById('site-token').textContent = d.token_set ? 'A site token is set.' : 'No site token yet: other BlueWatch installations cannot read this one.';
            document.getElementById('sites-list').innerHTML = !d.sites.length ? '<div class="form-check-desc">No other sites yet.</div>' :
                d.sites.map(function (x, i) { var sm = x.summary || {};
                    return '<div style="display:flex; justify-content:space-between; gap:.5rem; padding:.4rem 0; border-bottom:1px solid var(--border-color);"><div><b>' + sdrEsc(x.name) + '</b> · ' + sdrEsc(x.url) +
                        '<div class="form-check-desc">' + (x.state === 'online' ? 'online · ' + (Number(sm.active_today) || 0) + ' devices today · ' + ((sm.alerts || []).length) + ' open alerts' : sdrEsc(x.state || 'not checked yet') + (x.error ? ' · ' + sdrEsc(x.error) : '')) + '</div></div>' +
                        '<button class="btn" type="button" onclick="removeSite(' + i + ')">Remove</button></div>'; }).join(''); }
        function saveSites(body) { return fetch('/api/sites', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
            .then(function (r) { return r.json(); }).then(sitesShow); }
        function addSite() { var list = sitesData.sites.map(function (x) { return { id: x.id, name: x.name, url: x.url }; });
            list.push({ name: document.getElementById('site-new-name').value, url: document.getElementById('site-new-url').value, token: document.getElementById('site-new-token').value,
                fingerprint: document.getElementById('site-new-fp').value });
            saveSites({ sites: list }).then(function () { ['site-new-name', 'site-new-url', 'site-new-token', 'site-new-fp'].forEach(function (k) { document.getElementById(k).value = ''; }); }); }
        function removeSite(i) { var list = sitesData.sites.map(function (x) { return { id: x.id, name: x.name, url: x.url }; }); list.splice(i, 1); saveSites({ sites: list }); }
        fetch('/api/sites').then(function (r) { return r.json(); }).then(sitesShow).catch(function () {});
        // ---- Perimeter ----
        function perShow(d) { if (!document.getElementById('per-main')) return;
            document.getElementById('per-main').value = d.main_zone || '';
            var auto = !d.quiet || d.quiet === 'auto', q = (auto ? d.quiet_now : d.quiet || '23-06').split('-');
            document.getElementById('per-quiet-mode').value = auto ? 'auto' : 'manual';
            document.getElementById('per-quiet-a').value = q[0]; document.getElementById('per-quiet-b').value = q[1]; perMode();
            var z = d.zones || []; document.getElementById('per-now').textContent = !d.active ? 'Not active: give at least one ear the outer ring.' :
                (z.length ? 'Last 5 minutes: ' + z.map(function (x) { return x.zone + ' ' + x.devices; }).join(' · ') : 'Nothing heard in the last 5 minutes.'); }
        fetch('/api/perimeter').then(function (r) { return r.json(); }).then(perShow).catch(function () {});
        function savePerimeter() { fetch('/api/perimeter', { method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ main_zone: document.getElementById('per-main').value,
                quiet: document.getElementById('per-quiet-mode').value === 'auto' ? 'auto' : document.getElementById('per-quiet-a').value + '-' + document.getElementById('per-quiet-b').value }) })
            .then(function (r) { return r.json(); }).then(function (d) { if (d.error) alert(d.error); else perShow(d); }); }
        // Learned: the hours are shown (greyed) but set by BlueWatch from the
        // quietest stretch of the last 14 days.
        function perMode() { var auto = document.getElementById('per-quiet-mode').value === 'auto';
            ['per-quiet-a', 'per-quiet-b'].forEach(function (k) { document.getElementById(k).disabled = auto; });
            document.getElementById('per-quiet-hours').title = auto ? 'Learned: the quietest hours of the last 14 days, updated every 6 hours' : ''; }
        // ---- HTTPS ----
        function tlsShow(d) {
            if (!document.getElementById('tls-mode')) return;
            document.getElementById('tls-mode').value = d.mode; document.getElementById('tls-port').value = d.port;
            document.getElementById('tls-own').hidden = d.mode !== 'own';
            document.getElementById('tls-renew').hidden = d.mode !== 'self-signed';
            document.getElementById('tls-download').hidden = d.mode !== 'self-signed';
            var c = d.certificate || {}, link = 'https://' + location.hostname + ':' + d.port + '/';
            document.getElementById('tls-status').innerHTML = d.mode === 'off' ? 'HTTPS is off.' :
                (d.running ? 'Running: <a href="' + link + '">' + link + '</a>' : 'Not running.') +
                (c.expires ? '<br>' + c.subject + ' · valid until ' + new Date(c.expires).toLocaleDateString() + (c.names && c.names.length ? '<br>Names: ' + c.names.join(', ') : '') : '');
        }
        fetch('/api/tls').then(function (r) { return r.json(); }).then(tlsShow).catch(function () {});
        document.addEventListener('change', function (e) { if (e.target && e.target.id === 'tls-mode') { var m = e.target.value;
            document.getElementById('tls-own').hidden = m !== 'own'; document.getElementById('tls-renew').hidden = m !== 'self-signed'; } });
        function saveTls(renew) {
            var body = { mode: document.getElementById('tls-mode').value, port: document.getElementById('tls-port').value, renew: renew,
                cert: document.getElementById('tls-cert').value, key: document.getElementById('tls-key').value };
            fetch('/api/tls', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
                .then(function (r) { return r.json(); }).then(function (d) {
                    if (d.error) { document.getElementById('tls-status').textContent = d.error; return; }
                    document.getElementById('tls-cert').value = ''; document.getElementById('tls-key').value = ''; tlsShow(d); });
        }
        // ---- Never store ----
        fetch('/api/exclude').then(function (r) { return r.json(); }).then(function (d) { var t = document.getElementById('exclude-list'); if (t) t.value = d.text || ''; }).catch(function () {});
        function saveExclude(purge) {
            fetch('/api/exclude', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: document.getElementById('exclude-list').value, purge: purge }) })
                .then(function (r) { return r.json(); }).then(function (d) {
                    document.getElementById('exclude-saved').textContent = d.error || ('Saved: ' + d.full + ' addresses, ' + d.blocks + ' blocks' + (purge ? ', ' + d.removed + ' stored devices deleted' : '') + '.'); });
        }
        // ---- Mesh config ----
        function meshFill(d) {
            var c = d.config || {};
            document.getElementById('mesh-node-name').value = c.node_name || '';
            document.getElementById('mesh-short-name').value = c.short_name || '';
            document.getElementById('mesh-node-id').value = c.node_id_text || '';
            document.getElementById('mesh-channel').value = c.meshtastic_channel || '';
            document.getElementById('mesh-region').innerHTML = (d.regions || []).map(function (r) { return '<option value="' + r.id + '"' + (r.id === c.region ? ' selected' : '') + '>' + r.label + '</option>'; }).join('');
            document.getElementById('mesh-preset').innerHTML = (d.presets || []).map(function (p) { return '<option' + (p === c.meshtastic_preset ? ' selected' : '') + '>' + p + '</option>'; }).join('');
            document.getElementById('mesh-custom').hidden = c.region !== 'OTHER';
            ['meshtastic', 'meshcore'].forEach(function (n) { var row = document.querySelector('#mesh-custom [data-net="' + n + '"]'), v = c['custom_' + n] || {};
                row.querySelector('.mc-f').value = v.freq || ''; row.querySelector('.mc-bw').value = v.bw || ''; row.querySelector('.mc-sf').value = v.sf || ''; row.querySelector('.mc-cr').value = v.cr || ''; });
            var r = d.radios || {};
            document.getElementById('mesh-radios').innerHTML = Object.keys(r).map(function (k) { var x = r[k];
                return k + ': ' + x.freq + ' MHz · BW ' + x.bw + ' kHz · SF' + x.sf + ' · CR 4/' + x.cr + ' · sync 0x' + x.sync.toString(16).toUpperCase(); }).join('<br>') +
                (c.tx_key_set ? '<br>TX key set' : '');
        }
        function loadMeshConfig() { fetch('/api/mesh/config').then(function (r) { return r.json(); }).then(meshFill).catch(function () {}); }
        document.addEventListener('change', function (e) { if (e.target && e.target.id === 'mesh-region') document.getElementById('mesh-custom').hidden = e.target.value !== 'OTHER'; });
        function saveMeshConfig() {
            var body = { node_name: document.getElementById('mesh-node-name').value, short_name: document.getElementById('mesh-short-name').value,
                meshtastic_channel: document.getElementById('mesh-channel').value, region: document.getElementById('mesh-region').value,
                meshtastic_preset: document.getElementById('mesh-preset').value };
            var key = document.getElementById('mesh-tx-key').value; if (key) body.tx_key = key;
            if (body.region === 'OTHER') ['meshtastic', 'meshcore'].forEach(function (n) { var row = document.querySelector('#mesh-custom [data-net="' + n + '"]');
                body['custom_' + n] = { freq: row.querySelector('.mc-f').value, bw: row.querySelector('.mc-bw').value, sf: row.querySelector('.mc-sf').value, cr: row.querySelector('.mc-cr').value }; });
            fetch('/api/mesh/config', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
                .then(function (r) { return r.json(); }).then(function (d) {
                    document.getElementById('mesh-saved').textContent = d.error ? d.error : 'Saved. LoRa boards on USB get the new settings within 15 seconds.';
                    if (!d.error) { meshFill(d); document.getElementById('mesh-tx-key').value = ''; } });
        }
        loadMeshConfig();
        // ---- Radios (SDR): list, role per radio, sweep levels ----
        function sdrEsc(v) { return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
        async function loadSdr() {
            var box = document.getElementById('sdr-list');
            if (!box) return;
            try {
                var d = await (await fetch('/api/sdr')).json();
                if (!d.devices.length) {
                    box.innerHTML = '<div style="color: var(--text-muted);">No RTL-SDR or HackRF found on USB. With a single RTL-SDR in a container, rtl_433 still runs with the settings below.</div>';
                } else {
                    box.innerHTML = '<table class="device-table" style="width:100%"><thead><tr><th>Radio</th><th>Serial</th><th>Job</th><th>State</th></tr></thead><tbody>' +
                        d.devices.map(function (x) {
                            var opts = d.roles
                                .map(function (r) { return '<option value="' + r.role + '"' + (r.role === x.role ? ' selected' : '') + '>' + sdrEsc(r.label) + '</option>'; }).join('');
                            return '<tr><td>' + sdrEsc(x.label) + (x.port ? '<div style="font-size:.65rem;color:var(--text-muted)">USB port ' + sdrEsc(x.port) + '</div>' : '') +
                                '</td><td style="font-family: var(--font-mono, monospace)">' + sdrEsc(x.serial || ('#' + x.index)) +
                                (x.shared_serial ? '<div style="font-size:.65rem;color:var(--text-muted);font-family:inherit">Same serial as another radio: kept apart by USB port. ' +
                                    '<button type="button" class="btn sdr-serial" data-key="' + sdrEsc(x.key) + '" style="font-size:.65rem;padding:.1rem .4rem">Give it its own serial</button></div>' : '') +
                                '</td><td><select class="form-input sdr-role" data-key="' + sdrEsc(x.key) + '">' + opts + '</select></td><td>' +
                                sdrEsc(x.state || '–') + (x.error ? '<div style="font-size:.65rem;color:var(--text-muted)">' + sdrEsc(x.error) + '</div>' : '') + '</td></tr>';
                        }).join('') + '</tbody></table>';
                }
            } catch (e) { box.textContent = 'Could not read the radio list.'; }
        }
        document.addEventListener('click', async function (e) {
            var b = e.target.closest && e.target.closest('.sdr-serial'); if (!b) return;
            if (!confirm('Write a new serial into this RTL-SDR? rtl_433 pauses for a few seconds. Afterwards, unplug the radio and plug it in again.')) return;
            b.disabled = true; b.textContent = 'Writing...';
            try {
                var r = await (await fetch('/api/sdr/serial', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ key: b.getAttribute('data-key') }) })).json();
                alert(r.message || r.error || 'Done');
            } catch (err) { alert('Could not reach BlueWatch.'); }
            loadSdr();
        });
        document.addEventListener('change', async function (e) {
            var sel = e.target.closest && e.target.closest('.sdr-role'); if (!sel) return;
            var body = {}; body[sel.getAttribute('data-key')] = sel.value;
            await fetch('/api/sdr/roles', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
            setTimeout(loadSdr, 500);
        });
        loadSdr(); setInterval(loadSdr, 10000);

        async function saveRtl433Settings() {
            const enabled = document.getElementById('rtl433-enabled').checked;
            const frequencies = document.getElementById('rtl433-frequencies').value;
            const meters = document.getElementById('rtl433-meters').value;
            try {
                const response = await fetch('/api/rtl433-settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ enabled: enabled, frequencies: frequencies, meters: meters })
                });
                if (response.ok) {
                    showStatus('RTL-SDR settings saved', 'success');
                } else {
                    const err = await response.json().catch(() => ({}));
                    showStatus(err.error || 'Error saving RTL-SDR settings', 'error');
                }
            } catch (error) { showStatus('Error saving RTL-SDR settings', 'error'); }
        }

        // Display (theme + contrast) -- purely client-side, stored in
        // localStorage only (same as the theme toggle itself always was),
        // nothing to load from the server. See applyTheme()/applyContrast()
        // near the top of this script.
        function loadDisplaySettings() {
            const theme = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            const contrast = getContrast();
            for (const t of ['dark', 'light', 'cyberpunk']) {
                const btn = document.getElementById('theme-btn-' + t);
                if (btn) btn.classList.toggle('on', t === theme);
            }
            const slider = document.getElementById('contrast-slider');
            const label = document.getElementById('contrast-value');
            if (slider) slider.value = contrast;
            if (label) label.textContent = contrast;
        }

        function setDisplayTheme(theme) {
            localStorage.setItem('bluewatch_theme', theme);
            applyTheme(theme);
            loadDisplaySettings();
        }

        function onContrastInput(value) {
            const theme = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            applyContrast(theme, parseInt(value, 10));
            const label = document.getElementById('contrast-value');
            if (label) label.textContent = value;
        }

        function saveContrast(value) {
            localStorage.setItem('bluewatch_contrast', value);
        }

        function setContrastPreset(value) {
            const slider = document.getElementById('contrast-slider');
            if (slider) slider.value = value;
            onContrastInput(value);
            saveContrast(value);
        }

        async function renameGroup(g) {
            const newName = prompt('Rename group', g.name);
            if (newName === null) return;
            const trimmed = newName.trim();
            if (!trimmed || trimmed === g.name) return;
            try {
                const response = await fetch('/api/groups/' + g.id, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: trimmed, color: g.color, icon: g.icon, parent_id: g.parent_id })
                });
                if (response.ok) { loadGroups(); showStatus('Group renamed', 'success'); }
                else { showStatus('Error renaming group', 'error'); }
            } catch (error) { showStatus('Error renaming group', 'error'); }
        }

        async function deleteGroup(id) {
            if (!confirm('Delete this group?')) return;
            try {
                const response = await fetch('/api/groups/' + id, { method: 'DELETE' });
                if (response.ok) { loadGroups(); showStatus('Group deleted', 'success'); }
                else { showStatus('Error deleting group', 'error'); }
            } catch (error) { showStatus('Error deleting group', 'error'); }
        }

        // ---- Automatic export & cleanup ----
        function fmtBytes(n) {
            if (n >= 1073741824) return (n / 1073741824).toFixed(1) + ' GB';
            if (n >= 1048576) return (n / 1048576).toFixed(1) + ' MB';
            if (n >= 1024) return Math.round(n / 1024) + ' KB';
            return n + ' B';
        }

        let autoExportPoll = null;

        async function loadAutoExport() {
            try {
                const response = await fetch('/api/export/auto');
                if (!response.ok) return;
                const d = await response.json();
                if (document.activeElement !== document.getElementById('auto_export_days')) {
                    document.getElementById('auto_export_days').value = d.days;
                }
                document.getElementById('auto_export_enabled').checked = d.enabled;
                document.getElementById('auto_export_dir').textContent = d.directory;
                const btn = document.getElementById('auto-export-run-btn');
                btn.disabled = d.running;
                btn.textContent = d.running ? 'Exporting\u2026' : 'Export now';

                let summary = 'Free space: ' + fmtBytes(d.free_bytes) + ' \u00b7 Exported files: ' + d.files.length + ' (' + fmtBytes(d.total_bytes) + ')';
                if (d.last_run) {
                    const r = d.last_result || {};
                    const what = r.ok === false ? 'failed: ' + (r.error || 'unknown error')
                        : (r.days ? r.rows + ' observations from ' + r.days + ' day(s) exported and removed' : 'nothing older than the limit');
                    summary += '<br>Last run: ' + new Date(d.last_run).toLocaleString() + ' \u2014 ' + what;
                    if (r.remaining_days) summary += ' (' + r.remaining_days + ' more day(s) will follow)';
                }
                document.getElementById('auto-export-summary').innerHTML = summary;

                document.getElementById('auto-export-files').innerHTML = d.files.length ? (
                    '<table class="device-table" style="width:100%; font-size:0.75rem;"><thead><tr><th>File</th><th>Size</th><th>Written</th><th></th></tr></thead><tbody>' +
                    d.files.slice(0, 60).map(function(f) {
                        return '<tr><td style="font-family: var(--font-mono);">' + f.name + '</td><td>' + fmtBytes(f.size) + '</td><td>' + new Date(f.modified).toLocaleString() + '</td>' +
                            '<td><a href="/api/export/files/' + encodeURIComponent(f.name) + '" download>Download</a></td></tr>';
                    }).join('') + '</tbody></table>'
                ) : '';

                if (d.running && !autoExportPoll) {
                    autoExportPoll = setInterval(loadAutoExport, 3000);
                } else if (!d.running && autoExportPoll) {
                    clearInterval(autoExportPoll);
                    autoExportPoll = null;
                }
            } catch (error) { console.error('Auto export status error:', error); }
        }

        async function saveAutoExport() {
            try {
                const response = await fetch('/api/export/auto', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        enabled: document.getElementById('auto_export_enabled').checked,
                        days: parseInt(document.getElementById('auto_export_days').value, 10)
                    })
                });
                const data = await response.json();
                if (!response.ok) { showStatus(data.error || 'Could not save', 'error'); return; }
                showStatus('Automatic export saved', 'success');
                loadAutoExport();
            } catch (error) { showStatus('Could not save automatic export', 'error'); }
        }

        async function runAutoExport() {
            if (!confirm('Write every day of observations older than the limit to CSV files and remove them from the database now?')) return;
            try {
                const response = await fetch('/api/export/auto/run', { method: 'POST' });
                const data = await response.json();
                if (!response.ok) { showStatus(data.error || 'Could not start export', 'error'); return; }
                showStatus('Export started', 'success');
                loadAutoExport();
                setTimeout(loadAutoExport, 1000);
            } catch (error) { showStatus('Could not start export', 'error'); }
        }

        async function loadExportExclude() {
            const box = document.getElementById('export-exclude');
            if (!box) return;
            try {
                const d = await (await fetch('/api/groups')).json();
                box.innerHTML = '';
                (d.groups || []).filter(g => !g.parent_id).forEach(g => {
                    const label = document.createElement('label');
                    label.style.cssText = 'display: flex; gap: 0.35rem; align-items: center; cursor: pointer;';
                    const cb = document.createElement('input');
                    cb.type = 'checkbox'; cb.value = String(g.id);
                    label.appendChild(cb);
                    label.appendChild(document.createTextNode((g.icon || '') + ' ' + g.name));
                    box.appendChild(label);
                });
                if (!box.children.length) box.textContent = 'No categories yet.';
            } catch (e) {}
        }
        loadExportExclude();

        function exportData() {
            const exportBtn = document.getElementById('export-btn');
            const originalLabel = exportBtn ? exportBtn.textContent : null;
            try {
                const formatSelect = document.getElementById('export-format');
                const exportFormat = formatSelect ? formatSelect.value : 'csv';

                // POST through a hidden form + iframe so the page is never navigated away.
                let iframe = document.getElementById('export-sink');
                if (!iframe) {
                    iframe = document.createElement('iframe');
                    iframe.id = 'export-sink';
                    iframe.name = 'export-sink';
                    iframe.style.display = 'none';
                    document.body.appendChild(iframe);
                }
                const form = document.createElement('form');
                form.method = 'POST';
                form.action = '/api/devices/export';
                form.target = 'export-sink';
                const input = document.createElement('input');
                input.type = 'hidden';
                input.name = 'format';
                input.value = exportFormat;
                form.appendChild(input);
                const skip = Array.from(document.querySelectorAll('#export-exclude input:checked')).map(c => c.value);
                if (skip.length) {
                    const ex = document.createElement('input');
                    ex.type = 'hidden'; ex.name = 'exclude_groups'; ex.value = skip.join(',');
                    form.appendChild(ex);
                }
                document.body.appendChild(form);
                if (exportBtn) { exportBtn.disabled = true; exportBtn.textContent = 'Exporting...'; }
                form.submit();
                setTimeout(() => {
                    if (form.parentNode) document.body.removeChild(form);
                    if (exportBtn) { exportBtn.disabled = false; exportBtn.textContent = originalLabel; }
                }, 2000);
            } catch (error) {
                console.error('Export error:', error);
                alert('Export failed. Please try again.');
                if (exportBtn) { exportBtn.disabled = false; exportBtn.textContent = originalLabel; }
            }
        }

        document.getElementById('settings-form').addEventListener('submit', saveSettings);
        document.getElementById('operations-form').addEventListener('submit', saveOperations);

        // Tab routing: read hash on load, default to alerts
        var hash = window.location.hash.replace('#', '') || 'alerts';
        switchTab(['alerts', 'operations', 'groups', 'classes', 'security', 'wigle', 'fastpair', 'esp32', 'ears', 'rtl433', 'display', 'export', 'about'].indexOf(hash) !== -1 ? hash : 'alerts');

        loadSettings();
        loadAuthStatus();
        loadAutoExport();
        loadGroups();
        loadCustomTypes();
        loadIrkKeys();
        loadWigleSettings();
        loadFastpairSettings();
        loadEsp32Settings();
        loadEars();
        loadRtl433Settings();
        loadWatchedDevices();
        loadDisplaySettings();
    </script>
</body>
</html>
"""

ABOUT_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
    <script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BlueWatch</title>
    <style>
        :root {
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #1c232c;
            --text-primary: #e6edf3;
            --text-secondary: #a6afb9;
            --text-muted: #7d8590;
            --accent-red: #2563eb;
            --accent-blue: #2563eb;
            --accent-amber: #d97706;
            --border-color: #30363d;
            --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', Consolas, monospace;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); min-height: 100vh; font-size: 13px; }

        .topbar { background: var(--bg-secondary); border-bottom: 1px solid var(--border-color); padding: 0.5rem 1rem; display: flex; justify-content: space-between; align-items: center; }
        .topbar-left { display: flex; align-items: center; gap: 1.5rem; }
        .brand { display: flex; align-items: center; gap: 0.5rem; text-decoration: none; color: inherit; }
        .brand-icon { color: var(--accent-blue); width: 1.1rem; height: 1.1rem; }
        .brand-text { font-weight: 700; font-size: 0.9rem; letter-spacing: 0.05em;  color: var(--accent-blue); }
        .brand-text span { color: #ffffff; }
        .nav { display: flex; gap: 0.25rem; }
        .nav-link { color: var(--text-secondary); text-decoration: none; font-size: 0.75rem; padding: 0.4rem 0.75rem; border-radius: 6px;  letter-spacing: 0.05em; transition: all 0.1s; }
        .nav-link:hover, .nav-link.active { color: var(--text-primary); background: var(--bg-tertiary); }
        [data-theme="cyberpunk"] .nav-link { border-bottom: 2px solid transparent; }
    [data-theme="cyberpunk"] .nav-link.active { border-bottom-color: var(--accent-red); border-radius: 6px 6px 0 0; }

        [data-theme="light"] { --bg-primary: #f5f5f5; --bg-secondary: #e8e8e8; --bg-tertiary: #ffffff; --bg-hover: #d8d8d8; --text-primary: #1a1a1a; --text-secondary: #555555; --text-muted: #888888; --accent-red: #2563eb; --accent-amber: #d97706; --border-color: #cccccc; }
        [data-theme="cyberpunk"] { --bg-primary: #060410; --bg-secondary: #0a0d12; --bg-tertiary: #0d1117; --bg-hover: #131a24; --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e; --accent-red: #ff1a8c; --accent-blue: #4f8cff; --accent-cyan: #22d3ee; --accent-amber: #ffcb47; --border-color: #16222e; }

        .theme-toggle { background: transparent; border: 1px solid var(--border-color); color: var(--text-secondary); font-family: var(--font-mono); font-size: 0.75rem; padding: 0.3rem 0.5rem; cursor: pointer; border-radius: 6px; transition: all 0.1s; }
        .theme-toggle:hover { color: var(--text-primary); border-color: var(--border-active, #999); }

        .main { max-width: 800px; margin: 0 auto; padding: 2rem 1rem; }

        .hero { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 0.5rem 0.7rem; text-align: center; margin-bottom: 2.5rem; padding: 2rem; background: var(--bg-secondary); border: 1px solid var(--border-color); border-radius: 10px; }
        .hero-icon { color: var(--accent-blue, #2563eb); line-height: 0; }
        .hero-icon svg { width: 2rem; height: 2rem; }
        .hero-title { font-size: 1.75rem; font-weight: 700; letter-spacing: 0.05em; color: var(--accent-blue, #2563eb); line-height: 1; }
        .hero-title span { color: #ffffff; }
        [data-theme="light"] .hero-title span { color: var(--text-primary); }
        .hero-tagline { flex-basis: 100%; font-size: 0.8rem; color: var(--text-muted);  letter-spacing: 0.15em; }

        .panel { background: var(--bg-secondary); border: 1px solid var(--border-color); border-radius: 10px; margin-bottom: 1.5rem; }
        .panel-header { padding: 0.75rem 1rem; background: var(--bg-tertiary); border-bottom: 1px solid var(--border-color); font-size: 0.7rem;  letter-spacing: 0.1em; color: var(--accent-red); }
        .panel-body { padding: 1rem; }
        .panel-body p { color: var(--text-secondary); line-height: 1.8; margin-bottom: 0.75rem; font-size: 0.85rem; }
        .panel-body p:last-child { margin-bottom: 0; }
        .panel-body a { color: var(--accent-red); text-decoration: none; }
        .panel-body a:hover { text-decoration: underline; }

        .capability-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; }
        .capability { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 1rem; text-align: center; }
        .capability-icon { font-size: 1.25rem; margin-bottom: 0.5rem; }
        .capability-name { font-size: 0.7rem; font-weight: 600;  letter-spacing: 0.05em; margin-bottom: 0.25rem; }
        .capability-desc { font-size: 0.65rem; color: var(--text-muted); }
        html[data-theme^="contrast"] .capability-icon { filter: grayscale(1); }

        .warning { background: rgba(220, 38, 38, 0.1); border: 1px solid var(--accent-red); border-radius: 6px; padding: 1rem; margin-top: 1rem; }
        .warning-title { color: var(--accent-red); font-size: 0.7rem;  letter-spacing: 0.1em; margin-bottom: 0.5rem; display: flex; align-items: center; gap: 0.5rem; }
        .warning p { color: var(--text-secondary); font-size: 0.8rem; line-height: 1.6; }

        .version { text-align: center; padding: 1.5rem; color: var(--text-muted); font-size: 0.75rem; letter-spacing: 0.1em; }

        .footer { text-align: center; padding: 1.5rem; font-size: 0.65rem; color: var(--text-muted); border-top: 1px solid var(--border-color); }
        .footer a { color: var(--accent-red); text-decoration: none; }

        @media (max-width: 600px) { .capability-grid { grid-template-columns: repeat(2, 1fr); } }
    </style>
</head>
<body>
    <header class="topbar">
        <div class="topbar-left">
            <a href="/" class="brand"><svg class="brand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg><span class="brand-text">Blue<span>Watch</span></span></a>
            <nav class="nav">
                <a href="/" class="nav-link">Dashboard</a>
                <a href="/all" class="nav-link">All devices</a>
                <a href="/radar" class="nav-link">Radar</a>
                <a href="/crowd" class="nav-link">Crowd</a>
                <a href="/mesh" class="nav-link">Mesh</a>
                <a href="/rf" class="nav-link">RF log</a>
                <a href="/settings" class="nav-link">Config</a>
            </nav>
        </div>
        <div><button class="theme-toggle" id="theme-toggle" onclick="toggleTheme()" title="Cycle theme: dark / light / cyberpunk">☀</button></div>
    </header>

    <main class="main">
        <div class="hero">
            <div class="hero-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg></div>
            <h1 class="hero-title">Blue<span>Watch</span></h1>
            <p class="hero-tagline">Passive Radio Neighbourhood Monitor</p>
        </div>

        <div class="panel">
            <div class="panel-header">Mission Brief</div>
            <div class="panel-body">
                <p>BlueWatch is a passive radio monitor for authorized security assessments, research and your own surroundings. It identifies and classifies the Bluetooth devices in range, and since 2.0 also listens with RTL-SDR and HackRF radios (433/868 MHz), LoRa listener boards (Meshtastic, MeshCore, LoRaWAN, APRS), Wi-Fi ears and extra ears around the property. Receive only: no SDR ever transmits.</p>
                <p>Developed in response to the <a href="https://whisperpair.eu/">WhisperPair vulnerability</a> (CVE-2025-36911), this framework demonstrates the surveillance potential of Bluetooth metadata collection.</p>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">Capabilities</div>
            <div class="panel-body">
                <div class="capability-grid">
                    <div class="capability">
                        <div class="capability-icon">📡</div>
                        <div class="capability-name">Dual-Mode Scan</div>
                        <div class="capability-desc">BLE + Classic BT</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">🔍</div>
                        <div class="capability-name">Device Types</div>
                        <div class="capability-desc">Vendor and type recognition</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">📻</div>
                        <div class="capability-name">SDR Radios</div>
                        <div class="capability-desc">RTL-SDR + HackRF, receive only</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">📶</div>
                        <div class="capability-name">Band Monitor</div>
                        <div class="capability-desc">Noise floor and jamming alert</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">🛰</div>
                        <div class="capability-name">LoRa Mesh</div>
                        <div class="capability-desc">Meshtastic, MeshCore, APRS</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">👂</div>
                        <div class="capability-name">Ears</div>
                        <div class="capability-desc">More listeners, zones, perimeter</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">📺</div>
                        <div class="capability-name">Wi-Fi Ears</div>
                        <div class="capability-desc">Attack tools and Remote ID</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">🚁</div>
                        <div class="capability-name">Drone Warning</div>
                        <div class="capability-desc">Position and pilot</div>
                    </div>
                    <div class="capability">
                        <div class="capability-icon">🔔</div>
                        <div class="capability-name">Alert System</div>
                        <div class="capability-desc">Push notifications</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="panel">
            <div class="panel-header">What's New</div>
            <div class="panel-body"><!--WHATS_NEW--></div>
        </div>

        <div class="panel">
            <div class="panel-header">Legal Notice</div>
            <div class="panel-body">
                <div class="warning">
                    <div class="warning-title">⚠ Authorization Required</div>
                    <p>This tool is intended for authorized security testing, research, and educational purposes only. Operators must ensure compliance with applicable laws and obtain proper authorization before deployment. Unauthorized surveillance of Bluetooth devices may violate privacy laws in your jurisdiction.</p>
                </div>
            </div>
        </div>

        <div class="version">v<!--VERSION--> // <a href="https://github.com/PolarPatch/BlueWatch" target="_blank" rel="noopener" style="color: inherit;">GitHub</a></div>
    </main>

    

    <script>
        // Contrast slider (issue #2): interpolates bg/text/border between each
        // theme's own default colors and a softer endpoint, applied as inline
        // custom properties that override whichever [data-theme] is active.
        // 100 = untouched theme default, 0 = softest. See Config > Display.
        const THEME_CONTRAST_ENDPOINTS = {
            dark: {
                full: {'--bg-primary': '#0d1117', '--bg-secondary': '#161b22', '--bg-tertiary': '#1c232c', '--bg-hover': '#242c37', '--text-primary': '#e6edf3', '--text-secondary': '#a6afb9', '--border-color': '#30363d'},
                soft: {'--bg-primary': '#21262d', '--bg-secondary': '#2d333b', '--bg-tertiary': '#343b44', '--bg-hover': '#3a424c', '--text-primary': '#c9d1d9', '--text-secondary': '#9198a1', '--border-color': '#454c56'},
            },
            light: {
                full: {'--bg-primary': '#f5f5f5', '--bg-secondary': '#e8e8e8', '--bg-tertiary': '#ffffff', '--bg-hover': '#d8d8d8', '--text-primary': '#1a1a1a', '--text-secondary': '#555555', '--border-color': '#cccccc'},
                soft: {'--bg-primary': '#e4e4e4', '--bg-secondary': '#d9d9d9', '--bg-tertiary': '#eaeaea', '--bg-hover': '#cfcfcf', '--text-primary': '#3a3a3a', '--text-secondary': '#5f5f5f', '--border-color': '#bbbbbb'},
            },
            cyberpunk: {
                full: {'--bg-primary': '#060410', '--bg-secondary': '#0a0d12', '--bg-tertiary': '#0d1117', '--bg-hover': '#131a24', '--text-primary': '#eaf6fa', '--text-secondary': '#7fa8b8', '--border-color': '#16222e'},
                soft: {'--bg-primary': '#1a1626', '--bg-secondary': '#221c30', '--bg-tertiary': '#282136', '--bg-hover': '#332b42', '--text-primary': '#c9d8de', '--text-secondary': '#7f96a0', '--border-color': '#3a3248'},
            },
        };

        function _hexToRgb(hex) {
            const n = parseInt(hex.slice(1), 16);
            return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
        }
        function _rgbToHex(rgb) {
            return '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
        }
        function _lerpColor(a, b, t) {
            const ra = _hexToRgb(a), rb = _hexToRgb(b);
            return _rgbToHex(ra.map((v, i) => v + (rb[i] - v) * t));
        }

        function getContrast() {
            const v = parseInt(localStorage.getItem('bluewatch_contrast'), 10);
            return isNaN(v) ? 100 : Math.max(0, Math.min(100, v));
        }

        function applyContrast(theme, contrast) {
            const endpoints = THEME_CONTRAST_ENDPOINTS[theme] || THEME_CONTRAST_ENDPOINTS.dark;
            const root = document.documentElement.style;
            const t = (contrast === undefined || contrast === null) ? 100 : contrast;
            if (t >= 100) {
                for (const k of Object.keys(endpoints.full)) root.removeProperty(k);
                return;
            }
            const mix = 1 - (Math.max(0, t) / 100);
            for (const k of Object.keys(endpoints.full)) {
                root.setProperty(k, _lerpColor(endpoints.full[k], endpoints.soft[k], mix));
            }
        }

        function applyTheme(theme) {
            document.documentElement.setAttribute('data-theme', theme);
            applyContrast(theme, getContrast());
            const btn = document.getElementById('theme-toggle');
            if (btn) btn.textContent = theme === 'light' ? '☽' : (theme === 'cyberpunk' ? '⚡' : '☀');
        }
        function toggleTheme() {
            const order = ['dark', 'light', 'cyberpunk'];
            const current = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            const next = order[(order.indexOf(current) + 1) % order.length];
            localStorage.setItem('bluewatch_theme', next);
            applyTheme(next);
        }
        applyTheme(localStorage.getItem('bluewatch_theme') || 'cyberpunk');
    </script>
</body>
</html>
"""

LIVE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
    <script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BlueWatch - Live</title>
    <style>
        :root {
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #1c232c;
            --bg-hover: #242c37;
            --bg-panel: #161b22;
            --text-primary: #e6edf3;
            --text-secondary: #a6afb9;
            --text-muted: #7d8590;
            --accent-red: #2563eb;
            --accent-orange: #ea580c;
            --accent-amber: #d97706;
            --accent-green: #16a34a;
            --accent-blue: #2563eb;
            --accent-cyan: #0891b2;
            --border-color: #30363d;
            --border-active: #484f58;
            --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
        }

        [data-theme="light"] {
            --bg-primary: #f5f5f5;
            --bg-secondary: #e8e8e8;
            --bg-tertiary: #ffffff;
            --bg-hover: #d8d8d8;
            --bg-panel: #efefef;
            --text-primary: #1a1a1a;
            --text-secondary: #555555;
            --text-muted: #888888;
            --border-color: #cccccc;
            --border-active: #999999;
        }

        /* Low-vision contrast control (issue #2): rather than a separate
           fixed "dim" theme, the Config > Display contrast slider
           interpolates bg/text/border-color variables between each
           theme's own default values (above/below) and a softer endpoint,
           applied as inline custom properties (see applyContrast() in the
           script block) that override whichever [data-theme] is active. */

        /* Cyberpunk theme -- near-pure-black with thin neon strokes, glow
           headings and bracket-cornered panels, matched to WDGWars' own
           screens (operator's reference: the Uplink/Home/Chat views). */
        [data-theme="cyberpunk"] {
            --bg-primary: #060410;
            --bg-secondary: #0a0d12;
            --bg-tertiary: #0d1117;
            --bg-hover: #131a24;
            --bg-panel: #0a0d12;
            --text-primary: #eaf6fa;
            --text-secondary: #7fa8b8;
            --text-muted: #45606e;
            --accent-red: #ff1a8c;
            --accent-orange: #a78bfa;
            --accent-amber: #ffcb47;
            --accent-green: #ff1a8c;
            --accent-blue: #4f8cff;
            --accent-cyan: #22d3ee;
            --border-color: #16222e;
            --border-active: #22d3ee;
        }
        [data-theme="cyberpunk"] body {
            background-image: radial-gradient(circle at 15% 0%, rgba(34, 211, 238, 0.05), transparent 45%),
                               radial-gradient(circle at 85% 100%, rgba(255, 26, 140, 0.04), transparent 45%),
                               repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.012) 0px, rgba(255, 255, 255, 0.012) 1px, transparent 1px, transparent 3px);
        }
        [data-theme="cyberpunk"] .page-heading, [data-theme="cyberpunk"] .panel-header,
        [data-theme="cyberpunk"] .brand-text {
            text-shadow: 0 0 10px rgba(34, 211, 238, 0.35);
        }
        /* Bracket-cornered panels -- the small L-shaped corner marks visible
           on every card in WDGWars' UI, done as four pseudo-element corners
           rather than an image so it scales with the panel. */
        [data-theme="cyberpunk"] .panel {
            position: relative;
            border-radius: 4px;
            background: var(--bg-panel);
        }
        [data-theme="cyberpunk"] .panel::before, [data-theme="cyberpunk"] .panel::after,
        [data-theme="cyberpunk"] .panel > .panel-header::before {
            content: '';
            position: absolute;
            width: 0.6rem;
            height: 0.6rem;
            border-color: var(--accent-blue);
            pointer-events: none;
        }
        [data-theme="cyberpunk"] .panel::before {
            top: -1px; left: -1px;
            border-top: 2px solid var(--accent-blue);
            border-left: 2px solid var(--accent-blue);
        }
        [data-theme="cyberpunk"] .panel::after {
            bottom: -1px; right: -1px;
            border-bottom: 2px solid var(--accent-blue);
            border-right: 2px solid var(--accent-blue);
        }

        [data-theme="light"] .type-phone { background: #dbeafe; color: #1d4ed8; }
        [data-theme="light"] .type-laptop { background: #ccfbf1; color: #0f766e; }
        [data-theme="light"] .type-audio { background: #f3e8ff; color: #7c3aed; }
        [data-theme="light"] .type-watch { background: #dcfce7; color: #15803d; }
        [data-theme="light"] .type-smart { background: #fef3c7; color: #b45309; }
        [data-theme="light"] .type-tv { background: #fce7f3; color: #be185d; }
        [data-theme="light"] .type-vehicle { background: #fef9c3; color: #a16207; }
        [data-theme="light"] .type-unknown { background: #e5e5e5; color: #555; }
        [data-theme="light"] .modal-overlay.active { background: rgba(0, 0, 0, 0.5); }

        * { margin: 0; padding: 0; box-sizing: border-box; }

        /* Thin, subtle scrollbars */
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: var(--border-color); border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: var(--border-active); }
        * { scrollbar-width: thin; scrollbar-color: var(--border-color) transparent; }

        body {
            font-family: var(--font-mono);
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            font-size: 13px;
            line-height: 1.5;
        }

        /* Top Bar */
        .topbar {
            background: var(--bg-secondary);
            border-bottom: 1px solid var(--border-color);
            padding: 0.5rem 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: sticky;
            top: 0;
            z-index: 100;
        }

        .topbar-left {
            display: flex;
            align-items: center;
            gap: 1.5rem;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            text-decoration: none;
            color: inherit;
        }

        .brand-icon {
            color: var(--accent-blue);
            width: 1.1rem;
            height: 1.1rem;
        }

        .brand-text {
            font-weight: 700;
            font-size: 0.9rem;
            letter-spacing: 0.05em;
            
            color: var(--accent-blue);
        }

        .brand-text span {
            color: #ffffff;
        }

        .nav {
            display: flex;
            gap: 0.25rem;
        }

        .nav-link {
            color: var(--text-secondary);
            text-decoration: none;
            font-size: 0.75rem;
            padding: 0.4rem 0.75rem;
            border-radius: 6px;
            
            letter-spacing: 0.05em;
            transition: all 0.1s;
        }

        .nav-link:hover, .nav-link.active {
            color: var(--text-primary);
            background: var(--bg-tertiary);
        }
        [data-theme="cyberpunk"] .nav-link {
            border-bottom: 2px solid transparent;
        }
        [data-theme="cyberpunk"] .nav-link.active {
            border-bottom-color: var(--accent-red);
            border-radius: 6px 6px 0 0;
        }

        .topbar-right {
            display: flex;
            align-items: center;
            gap: 1.5rem;
        }

        .total-units {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            font-size: 0.8rem;
            color: var(--text-secondary);
        }

        .total-units-icon {
            color: var(--accent-blue);
        }

        .status-indicator {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.7rem;
            
            letter-spacing: 0.1em;
        }

        .status-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: var(--accent-green);
            box-shadow: 0 0 6px var(--accent-green);
            animation: pulse 2s infinite;
        }

        .status-dot.scanning { background: var(--accent-amber); box-shadow: 0 0 6px var(--accent-amber); }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.4; }
        }

        .timestamp {
            font-size: 0.7rem;
            color: var(--text-muted);
        }

        /* Main Layout */
        .main {
            display: grid;
            grid-template-columns: 320px 1fr;
            min-height: calc(100vh - 45px);
        }

        /* Sidebar */
        .sidebar {
            background: var(--bg-panel);
            border-right: 1px solid var(--border-color);
            padding: 1rem;
            overflow-y: auto;
            position: sticky;
            top: 45px;
            height: calc(100vh - 45px);
            align-self: start;
        }

        .panel {
            margin-bottom: 1.5rem;
        }

        .panel-header {
            font-size: 0.65rem;
            
            letter-spacing: 0.15em;
            color: var(--text-muted);
            margin-bottom: 0.75rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid var(--border-color);
        }

        .stat-grid {
            display: grid;
            gap: 0.5rem;
        }

        .stat-item {
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 0.75rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .stat-label {
            font-size: 0.6rem;
            color: var(--text-secondary);

            letter-spacing: 0.05em;
        }

        .stat-value {
            font-size: 0.95rem;
            font-weight: 700;
        }

        .stat-value.red { color: var(--accent-red); }
        .stat-value.amber { color: var(--accent-amber); }
        .stat-value.green { color: var(--accent-green); }
        .stat-value.blue { color: var(--accent-blue); }

        /* Filters */
        .filter-group {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }

        .category-node {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.35rem 0.5rem;
            border-radius: 6px;
            cursor: grab;
            font-size: 0.78rem;
        }
        .category-node:hover { background: var(--bg-tertiary); }
        .category-node.active { background: var(--bg-tertiary); box-shadow: inset 2px 0 0 var(--accent-blue); }
        .category-node.category-drop-target { outline: 2px dashed var(--accent-blue); outline-offset: -2px; }
        .category-children { margin-left: 1.1rem; border-left: 1px solid var(--border-color); }
        /* Sidebar: compact one-line category rows (neutral colors) */
        .cat-tile { display: flex; align-items: center; gap: 0.4rem; padding: 0.15rem 0.3rem; margin: 0; border-radius: 4px; }
        .cat-tile:hover { background: var(--bg-tertiary); }
        .cat-tile.active { background: var(--bg-hover); box-shadow: none; }
        .cat-tile.active .cat-name { color: var(--text-primary); font-weight: 700; }
        .cat-body { flex: 1; min-width: 0; display: flex; align-items: center; gap: 0.4rem; cursor: pointer; }
        .cat-name { flex: 1; min-width: 0; font-size: 0.74rem; font-weight: 500; color: var(--text-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .cat-tile:hover .cat-name, .cat-tile.active .cat-name { color: var(--text-primary); }
        .cat-strip { flex: none; display: grid; grid-template-columns: repeat(24, 2px); gap: 1px; height: 0.5rem; }
        .cat-strip i { border-radius: 1px; background: var(--bg-hover); }
        .cat-tile.active .cat-strip i { background: var(--bg-tertiary); }
        .cat-strip i.a1 { background: color-mix(in srgb, var(--accent-blue, #2563eb) 30%, var(--bg-hover)); }
        .cat-strip i.a2 { background: color-mix(in srgb, var(--accent-blue, #2563eb) 55%, var(--bg-hover)); }
        .cat-strip i.a3 { background: color-mix(in srgb, var(--accent-blue, #2563eb) 80%, var(--bg-hover)); }
        .cat-strip i.a4 { background: var(--accent-blue, #2563eb); }
        .cat-count { flex: none; min-width: 1.2rem; text-align: right; font-size: 0.72rem; font-variant-numeric: tabular-nums; color: var(--text-muted); }
        .cat-dots { flex: none; display: inline-flex; align-items: center; gap: 0.25rem; min-width: 0.5rem; }
        .cat-dot { width: 0.5rem; height: 0.5rem; border-radius: 50%; }
        .cat-dot.now { background: #3fb950; animation: catPulse 2.2s ease-in-out infinite; }
        .cat-dot.alert { background: #f59e0b; }
        @keyframes catPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } }
        #categories-tree .category-children { margin-left: 0; border-left: none; }
        /* Sidebar panels: no divider lines, neutral buttons */
        .sidebar .panel { margin-bottom: 1rem; }
        .sidebar .panel-header { border-bottom: none; padding-bottom: 0; margin-bottom: 0.45rem; }
        .sidebar .btn-primary { background: var(--bg-tertiary); border-color: var(--border-color); color: var(--text-primary); }
        .new-cat { padding: 0.25rem 0.3rem 0; }
        .new-cat-link { background: none; border: none; padding: 0.15rem 0; color: var(--text-muted); font-family: var(--font-mono); font-size: 0.72rem; cursor: pointer; }
        .new-cat-link:hover { color: var(--text-primary); }
        .new-cat .search-input { width: 100%; font-size: 0.72rem; padding: 0.3rem 0.5rem; }
        .range-row { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; }
        .range-row .search-input { min-width: 0; font-size: 0.68rem; padding: 0.35rem 0.4rem; font-variant-numeric: tabular-nums; }
        .range-row .btn { padding: 0.35rem 0.5rem; font-size: 0.68rem; }
        .category-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .category-delete {
            background: transparent;
            border: none;
            color: var(--text-muted);
            cursor: pointer;
            font-size: 0.9rem;
            line-height: 1;
            padding: 0 0.25rem;
        }
        .category-delete:hover { color: var(--accent-red); }

        .filter-btn {
            background: transparent;
            border: 1px solid transparent;
            color: var(--text-secondary);
            font-family: var(--font-mono);
            font-size: 0.75rem;
            padding: 0.5rem 0.75rem;
            text-align: left;
            cursor: pointer;
            border-radius: 6px;
            transition: all 0.1s;
            display: flex;
            justify-content: space-between;
        }

        .filter-btn:hover {
            background: var(--bg-hover);
            color: var(--text-primary);
        }

        .filter-btn.active {
            background: var(--bg-tertiary);
            border-color: var(--accent-red);
            color: var(--text-primary);
        }

        .filter-count {
            color: var(--text-muted);
            font-size: 0.7rem;
        }

        /* Content Area */
        .content {
            padding: 1rem;
            overflow-y: auto;
        }

        /* Search Bar */
        .search-bar {
            display: flex;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }

        .search-input {
            flex: 1;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.6rem 0.75rem;
            color: var(--text-primary);
            font-family: var(--font-mono);
            font-size: 0.8rem;
        }

        .search-input:focus {
            outline: none;
            border-color: var(--accent-red);
        }

        .search-input::placeholder { color: var(--text-muted); }

        .form-input {
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 6px;
            padding: 0.6rem 0.75rem;
            color: var(--text-primary);
            font-family: var(--font-mono);
            font-size: 0.8rem;
            width: 100%;
        }

        .form-input:focus {
            outline: none;
            border-color: var(--accent-red);
        }

        .kbd {
            display: inline-block;
            padding: 0.15rem 0.4rem;
            font-size: 0.65rem;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 2px;
            color: var(--text-muted);
        }

        .btn {
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            color: var(--text-secondary);
            font-family: var(--font-mono);
            font-size: 0.7rem;
            padding: 0.6rem 1rem;
            cursor: pointer;
            border-radius: 6px;
            
            letter-spacing: 0.05em;
            transition: all 0.1s;
        }

        .btn:hover {
            background: var(--bg-hover);
            color: var(--text-primary);
            border-color: var(--border-active);
        }

        .btn-primary {
            background: var(--accent-red);
            border-color: var(--accent-red);
            color: white;
        }

        .btn-primary:hover {
            background: #1d4ed8;
        }

        /* Live stats */
        .stat-card { background: var(--bg-panel); border: 1px solid var(--border-color); border-radius: 10px; padding: 0.5rem 0.6rem; }
        /* Two equal boxes side by side: key numbers | most seen */
        .stat-pair { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 0.75rem; align-items: stretch; }
        .stat-box { padding: 0.7rem 1rem; min-width: 0; }
        .stat-numbers { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.75rem; align-items: start; }
        .stat-cell { display: flex; flex-direction: column; min-width: 0; }
        .stat-num { font-size: 1.4rem; font-weight: 700; line-height: 1.15; font-variant-numeric: tabular-nums; }
        .stat-cap { font-size: 0.55rem; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.05em; margin-top: 0.3rem; line-height: 1.3; }
        .stat-seen { display: flex; flex-direction: column; }
        .stat-seen-title { margin: 0 0 0.45rem 0; }
        .most-seen-list { display: flex; flex-wrap: wrap; gap: 0.4rem 1.25rem; align-content: flex-start; }
        .filters-box, .priority-card { display: flex; flex-direction: column; }
        .filters-head { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; margin-bottom: 0.55rem; }
        .filters-title, .priority-title { margin: 0; }
        .filter-checks { display: flex; flex-wrap: wrap; gap: 0.4rem 1.25rem; margin-bottom: 0.55rem; }
        .filter-check { display: flex; align-items: center; gap: 0.4rem; font-size: 0.75rem; color: var(--text-secondary); cursor: pointer; }
        .filter-sliders { display: grid; grid-template-columns: max-content 1fr 4.5rem; gap: 0.45rem 0.75rem; align-items: center; }
        .filter-sliders .stat-cap { margin: 0; }
        .filter-sliders input[type="range"] { width: 100%; min-width: 0; }
        .slider-value { font-size: 0.75rem; color: var(--text-primary); text-align: right; white-space: nowrap; }
        .priority-head { display: flex; align-items: center; gap: 0.4rem; margin-bottom: 0.55rem; flex-wrap: wrap; }
        .priority-hint { font-size: 0.65rem; color: var(--text-muted); }
        .priority-list { display: flex; flex-wrap: wrap; gap: 0.5rem; align-content: flex-start; max-height: 9rem; overflow-y: auto; }
        .priority-empty { font-size: 0.75rem; color: var(--text-muted); }
        .priority-dismiss { position: absolute; top: 2px; right: 3px; width: 1.1rem; height: 1.1rem; padding: 0; line-height: 1; border: none; border-radius: 50%; background: transparent; color: var(--text-muted); font-size: 0.95rem; cursor: pointer; }
        .priority-dismiss:hover { background: var(--bg-hover); color: var(--text-primary); }
        .priority-clear { margin-left: auto; background: transparent; border: none; color: var(--text-muted); font-size: 0.65rem; cursor: pointer; text-decoration: underline; }
        .priority-clear:hover { color: var(--text-primary); }
        @media (max-width: 900px) {
            .stat-pair { grid-template-columns: 1fr; }
        }
        .stat-sub { font-size: 0.6rem; color: var(--text-secondary); margin-top: 0.15rem; }
        /* No bulk-select/merge toolbar on the live dashboard -- the checkbox
           column it drove has nothing left to trigger. */
        .select-col { display: none; }

        /* Device Table */
        .table-container {
            background: var(--bg-panel);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            overflow: hidden;
        }

        .table-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.75rem 1rem;
            background: var(--bg-tertiary);
            border-bottom: 1px solid var(--border-color);
        }

        .table-title {
            font-size: 0.7rem;
            
            letter-spacing: 0.1em;
            color: var(--text-secondary);
        }

        .table-actions {
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            align-items: center;
        }

        .selected-summary {
            color: var(--accent-amber);
        }

        .device-table {
            width: 100%;
            border-collapse: collapse;
        }

        .device-table th {
            text-align: left;
            padding: 0.6rem 0.75rem;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            font-size: 0.65rem;
            font-weight: 600;

            letter-spacing: 0.1em;
            color: var(--text-muted);
            background: var(--bg-secondary);
            border-bottom: 1px solid var(--border-color);
        }

        .device-table th.select-col,
        .device-table td.select-col {
            width: 34px;
            padding: 0.4rem 0.5rem;
            text-align: center;
        }

        .row-select-checkbox {
            accent-color: var(--accent-red);
            cursor: pointer;
        }

        .device-table th.sortable {
            cursor: pointer;
            user-select: none;
            transition: color 0.1s ease, background 0.1s ease;
        }

        .device-table th.sortable:hover {
            color: var(--text-primary);
            background: var(--bg-tertiary);
        }

        .device-table th.sortable.active {
            color: var(--text-primary);
            background: var(--bg-tertiary);
        }

        .sort-indicator {
            margin-left: 0.35rem;
            font-size: 0.6rem;
            opacity: 0.7;
        }

        .device-table td {
            padding: 0.45rem 0.75rem 0.4rem;
            font-size: 0.8rem;
            border-bottom: 1px solid var(--border-color);
            vertical-align: middle;
        }
        .device-table td.rssi-value { white-space: nowrap; }

        .device-table tr:hover {
            background: var(--bg-hover);
        }

        .device-table tr.selected {
            background: rgba(220, 38, 38, 0.15);
        }

        .device-table tr.selected:hover {
            background: rgba(220, 38, 38, 0.22);
        }

        .device-table tr:last-child td { border-bottom: none; }

        .device-table tr { cursor: pointer; user-select: none; }

        .bulk-select {
            min-width: 140px;
            font-size: 0.7rem;
            padding: 0.4rem 0.5rem;
        }

        .pagination-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            padding: 0.65rem 0.9rem;
            border-top: 1px solid var(--border-color);
            background: var(--bg-tertiary);
            flex-wrap: wrap;
        }

        .pagination-left,
        .pagination-right {
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }

        .pagination-center {
            display: flex;
            align-items: center;
            gap: 0.35rem;
            flex-wrap: wrap;
            justify-content: center;
        }

        .page-numbers {
            display: flex;
            align-items: center;
            gap: 0.25rem;
            flex-wrap: wrap;
        }

        .page-number-btn {
            min-width: 2rem;
            padding: 0.35rem 0.45rem;
            font-size: 0.7rem;
            line-height: 1;
        }

        .page-number-btn.active {
            background: var(--accent-red);
            border-color: var(--accent-red);
            color: #fff;
        }

        .page-ellipsis {
            color: var(--text-muted);
            font-size: 0.75rem;
            padding: 0 0.1rem;
        }

        /* Device Type Badge */
        .identity-badge {
            display: inline-block;
            padding: 0.05rem 0.4rem;
            border-radius: 8px;
            font-size: 0.65rem;
            background: var(--accent-blue);
            color: white;
        }

        /* Class: a thin line in the class colour, then the name; no box. */
        .device-table .cls { display: inline-flex; align-items: center; border-left: 2px solid var(--cc, #6b7280); padding: 0.05rem 0 0.05rem 0.55rem; font-size: 0.8rem; white-space: nowrap; }
        .device-table .cls .cls-name { color: var(--text-primary); }
        .device-table .cls .watched-star { margin-right: 0.3rem; }
        /* Category: quiet text with its path. */
        .device-table .grp { color: var(--text-secondary); font-size: 0.78rem; cursor: pointer; }
        .device-table .grp:hover { color: var(--text-primary); text-decoration: underline; text-underline-offset: 3px; }
        .device-table .grp-none { color: var(--text-muted); }

        .type-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-size: 0.7rem;
            font-weight: 500;

            letter-spacing: 0.05em;
        }

        .type-phone { background: #1e3a5f; color: #60a5fa; }
        .type-laptop { background: #1a3a3a; color: #5eead4; }
        .type-audio { background: #3a1e3a; color: #c084fc; }
        .type-watch { background: #1e3a2e; color: #4ade80; }
        .type-smart { background: #3a2e1e; color: #fbbf24; }
        .type-tv { background: #3a1e2e; color: #f472b6; }
        .type-vehicle { background: #3a3a1e; color: #facc15; }
        .type-unknown { background: #2a2a2a; color: #888; }
        [data-theme="cyberpunk"] .type-phone { background: #0a2233; color: #22d3ee; }
        [data-theme="cyberpunk"] .type-laptop { background: #0a2e2a; color: #ff1a8c; }
        [data-theme="cyberpunk"] .type-audio { background: #241033; color: #c084fc; }
        [data-theme="cyberpunk"] .type-watch { background: #0a2e1e; color: #ff1a8c; }
        [data-theme="cyberpunk"] .type-smart { background: #2e2308; color: #ffcb47; }
        [data-theme="cyberpunk"] .type-tv { background: #330a24; color: #ff4fb8; }
        [data-theme="cyberpunk"] .type-vehicle { background: #241033; color: #a78bfa; }
        [data-theme="cyberpunk"] .type-unknown { background: #0a2630; color: #22d3ee; border: 1px dashed #16404f; }

        .mac-addr {
            font-size: 0.75rem;
            color: var(--text-secondary);
            letter-spacing: 0.02em;
        }

        .vendor-name {
            color: var(--text-muted);
            font-size: 0.75rem;
        }

        .device-name {
            color: var(--text-primary);
        }

        .sighting-count {
            font-size: 0.8rem;
            color: var(--accent-amber);
        }

        .last-seen {
            font-size: 0.75rem;
            color: var(--text-muted);
        }

        .last-seen.recent, td.recent {
            color: var(--accent-green);
        }

        .watched-star {
            color: var(--accent-amber);
            margin-right: 0.25rem;
        }

        /* Modal */
        .modal-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.85);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
            opacity: 0;
            pointer-events: none;
            transition: opacity 0.15s;
        }

        .modal-overlay.active {
            opacity: 1;
            pointer-events: all;
        }

        .modal {
            background: var(--bg-panel);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            width: 90%;
            max-width: 700px;
            max-height: 85vh;
            overflow-y: auto;
        }

        .modal-header {
            padding: 0.5rem 0.75rem;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: var(--bg-tertiary);
        }

        .modal-title {
            font-size: 0.8rem;
            
            letter-spacing: 0.1em;
        }

        .modal-close {
            background: transparent;
            border: none;
            color: var(--text-muted);
            cursor: pointer;
            font-size: 1.25rem;
            line-height: 1;
        }

        .modal-close:hover { color: var(--text-primary); }

        .modal-body {
            padding: 1rem;
        }

        .detail-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 0.15rem 1rem;
            margin-bottom: 1rem;
        }

        .detail-item {
            padding: 0.35rem 0;
            border-bottom: 1px solid var(--border-color);
        }

        .detail-item.full { grid-column: 1 / -1; }

        .detail-label {
            font-size: 0.6rem;
            
            letter-spacing: 0.1em;
            color: var(--text-muted);
            margin-bottom: 0.15rem;
        }

        .detail-value {
            font-size: 0.85rem;
            color: var(--text-primary);
            word-break: break-all;
        }

        .detail-value.mono { font-family: var(--font-mono); }
        .detail-value.highlight { color: var(--accent-amber); }

        /* Editable fields (Identifier/Type/Vendor OUI/Group) inside the
        detail grid -- flattened to look like plain text (no visible
        box/border/background), matching Address's plain label+value
        look, while staying fully editable underneath. */
        .detail-item .form-input {
            border: none;
            background: transparent;
            padding: 0;
            width: auto;
            max-width: 100%;
        }
        .detail-item select.form-input { cursor: pointer; }

        /* Heatmaps */
        .heatmap-section {
            margin-top: 1rem;
        }

        /* Device Details > Live: NOW / FLOOR / PEAK / SPREAD tiles, a 60 s
           trace in a little OS window, a headline state and one row per
           radio path (livesignal.py). Look after SquachWatch-CYD's sensing
           screen (ideas only). */
        .live-panel { --live-hot: #ec4899; margin: 0 0 1rem; border: 1px solid var(--border-color); border-radius: 8px; padding: 0.6rem 0.7rem 0.7rem; background: var(--bg-tertiary); }
        .live-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.2rem 1rem; font-family: var(--font-mono, monospace); font-size: 0.74rem; letter-spacing: 0.04em; color: var(--text-secondary); margin-bottom: 0.55rem; text-transform: uppercase; }
        .live-head .live-on { color: var(--accent-green); font-weight: 700; }
        .live-head .live-on::before, .live-head .live-off::before { content: ''; display: inline-block; width: 0.55rem; height: 0.55rem; border-radius: 50%; background: currentColor; margin-right: 0.4rem; vertical-align: 0.02rem; }
        .live-head .live-on::before { box-shadow: 0 0 6px currentColor; }
        .live-head .live-off { color: var(--text-muted); font-weight: 700; }
        .live-head .live-dbm { margin-left: auto; color: var(--text-primary); font-weight: 700; }
        .live-top { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.45rem; margin-bottom: 0.5rem; }
        .live-tile { border: 2px solid var(--border-color); border-radius: 3px; padding: 0.2rem 0.4rem 0.3rem; text-align: center; background: var(--bg-primary); position: relative; }
        .live-tile::after { content: ''; position: absolute; top: -2px; right: -2px; width: 0.45rem; height: 0.45rem; border-top: 2px solid var(--text-muted); border-right: 2px solid var(--text-muted); }
        .live-tile .k { font-family: var(--font-mono, monospace); font-size: 0.62rem; letter-spacing: 0.1em; color: var(--text-secondary); }
        .live-tile .v { font-family: var(--font-mono, monospace); font-size: 1.9rem; font-weight: 800; line-height: 1.05; color: var(--text-primary); font-variant-numeric: tabular-nums; }
        .live-tile.floor .v { color: var(--accent-blue); }
        .live-tile.peak .v { color: var(--accent-amber); }
        .live-tile.spread .v { color: var(--accent-green); }
        .live-win { border: 2px solid var(--border-color); border-radius: 3px; background: var(--bg-primary); overflow: hidden; }
        .live-win-title { display: flex; justify-content: space-between; align-items: center; padding: 0.1rem 0.4rem; font-family: var(--font-mono, monospace); font-size: 0.62rem; letter-spacing: 0.06em; color: var(--bg-primary); background: linear-gradient(90deg, var(--accent-blue), var(--live-hot)); }
        .live-win-title::after { content: ''; width: 0.5rem; height: 0.5rem; border: 1.5px solid var(--bg-primary); }
        .live-trace { height: 150px; }
        .live-trace svg { width: 100%; height: 100%; display: block; }
        .live-trace .ln { fill: none; stroke: var(--accent-blue); stroke-width: 2; }
        .live-trace .ln.raw { stroke-width: 1; opacity: 0.35; }
        .live-trace .ln.sm { stroke-width: 2.5; stroke-linejoin: round; }
        .live-trace .fill { fill: url(#liveHatch); stroke: none; }
        .live-trace .hatch { stroke: var(--live-hot); stroke-width: 1.2; opacity: 0.55; }
        .live-trace .med { stroke: var(--accent-amber); stroke-width: 1.5; stroke-dasharray: 5 4; }
        .live-trace .grid { stroke: var(--border-color); stroke-width: 1; }
        .live-trace .lbl { fill: var(--text-muted); font-size: 10px; font-family: monospace; }
        .live-trace .medlbl { fill: var(--accent-amber); font-size: 10px; font-family: monospace; font-weight: 700; }
        .live-trace .pk { fill: none; stroke: var(--text-primary); stroke-width: 1.3; }
        .live-trace .valbox { fill: var(--bg-primary); stroke: var(--live-hot); stroke-width: 1.5; }
        .live-trace .valtxt { fill: var(--text-primary); font-size: 13px; font-weight: 800; font-family: monospace; }
        .live-word { font-size: 0.66rem; letter-spacing: 0.08em; padding: 0 0.4rem; border-radius: 3px; border: 1px solid var(--border-color); color: var(--text-muted); }
        .live-word:empty { display: none; }
        .live-word.closer, .live-word.moving { color: var(--live-hot); border-color: var(--live-hot); }
        .live-word.further { color: var(--accent-amber); border-color: var(--accent-amber); }
        .live-paths { display: grid; grid-template-columns: minmax(6rem, 1.3fr) max-content max-content minmax(8rem, 2.4fr) max-content; gap: 0.3rem 0.8rem; align-items: center; font-family: var(--font-mono, monospace); font-size: 0.82rem; }
        .live-paths .h { font-size: 0.66rem; letter-spacing: 0.08em; color: var(--text-secondary); text-transform: uppercase; }
        .live-paths .h.first { background: var(--accent-blue); color: var(--bg-primary); padding: 0 0.35rem; border-radius: 2px; }
        .live-paths .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text-primary); text-transform: uppercase; border-left: 3px solid var(--accent-blue); padding-left: 0.35rem; }
        .live-paths .num { text-align: right; font-variant-numeric: tabular-nums; color: var(--text-primary); }
        .live-paths .stale, .live-paths .nm.stale { color: var(--text-muted); border-left-color: var(--border-color); }
        .live-bar { display: flex; gap: 2px; position: relative; height: 0.85rem; }
        .live-bar i { flex: 1; background: var(--border-color); border-radius: 1px; opacity: 0.6; }
        .live-bar i.lo { background: var(--accent-blue); opacity: 1; }
        .live-bar i.hi { background: var(--live-hot); opacity: 1; }
        .live-bar b { position: absolute; top: -3px; bottom: -3px; width: 3px; background: var(--accent-amber); border-radius: 1px; }
        @media (max-width: 600px) {
            .live-top { grid-template-columns: repeat(2, 1fr); }
            .live-tile .v { font-size: 1.5rem; }
            .live-paths { grid-template-columns: minmax(5rem, 1fr) max-content minmax(5rem, 1.6fr); }
            .live-paths .wide { display: none; }
        }

        .heatmap-title {
            font-size: 0.65rem;

            letter-spacing: 0.1em;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
        }

        /* Two sections side by side instead of stacked -- compresses the
        modal's overall height noticeably on the wider layout above. */
        .heatmap-grid-2col {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0 1.25rem;
        }
        .heatmap-grid-2col .heatmap-section { margin-top: 1rem; }
        @media (max-width: 640px) {
            .heatmap-grid-2col { grid-template-columns: 1fr; }
        }

        /* Two independent columns (instead of grid rows that couple the two
        sides): each column stacks tightly, so e.g. Daily Activity sits right
        under Signal History. The last section in each column is pushed to
        the bottom, so the bottom lines (Hourly hours / Timeline dates) line
        up. On narrow screens the columns dissolve and `order` restores a
        single stacked list. */
        .heatmap-cols {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0 1.25rem;
        }
        .heatmap-col {
            display: flex;
            flex-direction: column;
        }
        .heatmap-col .heatmap-section { margin-top: 1rem; }
        .heatmap-col .heatmap-section:last-child { margin-top: auto; padding-top: 1rem; }
        @media (max-width: 640px) {
            .heatmap-cols { grid-template-columns: 1fr; }
            .heatmap-col { display: contents; }
            .heatmap-col .heatmap-section:last-child { margin-top: 1rem; padding-top: 0; }
        }

        .dwell-stat-card {
            padding: 0.2rem 0;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
            gap: 0.15rem;
        }
        .dwell-stat-value { font-size: 1.15rem; font-weight: 700; line-height: 1; }
        .dwell-stat-label {
            font-size: 0.55rem;
            letter-spacing: 0.08em;
            color: var(--text-muted);
        }

        .heatmap {
            font-size: 0.8rem;
        }

        .heatmap-labels {
            color: var(--text-muted);
            font-size: 0.65rem;
            margin-bottom: 0.25rem;
        }

        .activity-grid {
            display: grid;
            gap: 3px;
        }

        .activity-grid.hourly {
            grid-template-columns: repeat(24, 1fr);
        }

        .activity-grid.daily {
            grid-template-columns: repeat(7, 1fr);
        }

        .activity-cell {
            aspect-ratio: 1;
            max-height: 26px;
            border-radius: 2px;
            background: var(--bg-hover);
            cursor: pointer;
            transition: opacity 0.1s;
        }

        .activity-cell:hover { opacity: 0.8; }
        .activity-cell.l1 { background: rgba(220, 38, 38, 0.25); }
        .activity-cell.l2 { background: rgba(220, 38, 38, 0.5); }
        .activity-cell.l3 { background: rgba(220, 38, 38, 0.75); }
        .activity-cell.l4 { background: var(--accent-red); }

        .activity-labels {
            display: grid;
            gap: 3px;
            margin-top: 2px;
            font-size: 0.55rem;
            color: var(--text-muted);
            text-align: center;
        }

        .activity-labels.hourly { grid-template-columns: repeat(24, 1fr); }
        .activity-labels.daily { grid-template-columns: repeat(7, 1fr); }

        /* Timeline Chart */
        .timeline-chart {
            display: flex;
            align-items: flex-end;
            gap: 2px;
            height: 50px;
            padding: 0.5rem 0;
        }

        .timeline-bar {
            flex: 1;
            min-width: 3px;
            background: var(--accent-red);
            border-radius: 1px 1px 0 0;
            transition: background 0.1s;
            cursor: pointer;
            opacity: 0.7;
        }

        .timeline-bar:hover {
            opacity: 1;
            background: var(--accent-orange);
        }

        .timeline-labels {
            display: flex;
            justify-content: space-between;
            font-size: 0.55rem;
            color: var(--text-muted);
            margin-top: 2px;
        }

        /* RSSI Chart */
        .rssi-chart {
            position: relative;
            height: 70px;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 0.5rem;
            overflow: hidden;
        }

        .rssi-chart svg { width: 100%; height: 100%; }
        .rssi-line { fill: none; stroke: var(--text-primary); stroke-width: 1.5; }
        .rssi-area { fill: url(#rssiGradient); }
        .rssi-label { font-size: 0.55rem; fill: var(--text-muted); }

        /* Action Buttons in Modal */
        .btn-watch {
            background: transparent;
            border: 1px solid var(--accent-amber);
            color: var(--accent-amber);
            padding: 0.3rem 0.7rem;
            font-size: 0.65rem;
        }

        .btn-watch.active {
            background: var(--accent-amber);
            color: #000;
        }

        /* Footer */
        .footer {
            text-align: center;
            padding: 0.75rem;
            font-size: 0.65rem;
            color: var(--text-muted);
            border-top: 1px solid var(--border-color);
            background: var(--bg-secondary);
        }

        .footer a { color: var(--accent-red); text-decoration: none; }
        .footer a:hover { text-decoration: underline; }

        .theme-toggle {
            background: transparent;
            border: 1px solid var(--border-color);
            color: var(--text-secondary);
            font-family: var(--font-mono);
            font-size: 0.75rem;
            padding: 0.3rem 0.5rem;
            cursor: pointer;
            border-radius: 6px;
            transition: all 0.1s;
        }

        .theme-toggle:hover {
            color: var(--text-primary);
            border-color: var(--border-active);
        }

        /* Responsive */
        @media (max-width: 900px) {
            .main { grid-template-columns: 1fr; }
            .sidebar { display: none; }
        }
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
                <a href="/" class="nav-link active">Dashboard</a>
                <a href="/all" class="nav-link">All devices</a>
                <a href="/radar" class="nav-link">Radar</a>
                <a href="/crowd" class="nav-link">Crowd</a>
                <a href="/mesh" class="nav-link">Mesh</a>
                <a href="/rf" class="nav-link">RF log</a>
                <a href="/settings" class="nav-link">Config</a>
            </nav>
        </div>
        <div class="topbar-right">
            <button class="theme-toggle" id="theme-toggle" onclick="toggleTheme()" title="Cycle theme: dark / light / cyberpunk">☀</button>
        </div>
    </header>

    <div class="main">
        <aside class="sidebar">
            <div class="panel" id="categories-panel">
                <div class="panel-header">Categories</div>
                <div id="categories-tree" style="padding: 0.25rem;"></div>
                <div class="new-cat">
                    <button type="button" class="new-cat-link" id="new-cat-link" onclick="showNewCategory()">+ New category</button>
                    <input type="text" class="search-input" id="new-category-name" placeholder="Category name, Enter to save" hidden onkeydown="newCategoryKey(event)" onblur="hideNewCategory()">
                </div>
            </div>

            <div class="panel" hidden>
                <div class="panel-header">Search</div>
                <input type="text" class="search-input" id="search" placeholder="Search MAC, vendor or identifier..." style="width: 100%; font-size: 0.75rem;">
                <div id="time-range" style="margin-top: 0.5rem;">
                    <div class="range-row">
                        <input type="text" inputmode="numeric" maxlength="16" autocomplete="off" class="search-input" id="search-start" placeholder="dd.mm.yyyy hh:mm" title="From (dd.mm.yyyy hh:mm)" oninput="maskDateTime(this)">
                        <input type="text" inputmode="numeric" maxlength="16" autocomplete="off" class="search-input" id="search-end" placeholder="dd.mm.yyyy hh:mm" title="To (dd.mm.yyyy hh:mm)" oninput="maskDateTime(this)">
                    </div>
                    <div class="range-row" style="margin-top: 0.4rem;">
                        <button class="btn" onclick="clearSearchAll()">Clear</button>
                        <button class="btn" onclick="searchByDateRange()">Search</button>
                    </div>
                </div>
            </div>

            <div class="panel" hidden>
                <div class="panel-header">Scan Unit (Batch)</div>
                <div style="display: flex; flex-direction: column; gap: 0.5rem;">
                    <button class="btn" id="batch-scan-btn" onclick="startBatchScan()" style="width: 100%; font-size: 0.75rem;" title="Runs Scan Unit (active GATT read) against every currently-visible Unknown device, one at a time, with a short timeout per device -- most will not answer (out of range, or an iPhone ignoring the connection), so this moves on fast rather than waiting out the full single-scan timeout on each.">⚡ Scan Unknown Devices</button>
                    <div id="batch-scan-progress" hidden>
                        <div style="display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.35rem;">
                            <span id="batch-scan-status" style="font-size: 0.7rem; color: var(--text-secondary);">Scanning...</span>
                            <button class="btn" id="batch-scan-cancel-btn" onclick="cancelBatchScan()" style="font-size: 0.65rem; padding: 0.2rem 0.5rem;">Cancel</button>
                        </div>
                        <div style="background: var(--bg-tertiary); border-radius: 3px; height: 5px; overflow: hidden;">
                            <div id="batch-scan-bar" style="background: var(--accent-blue); height: 100%; width: 0%; transition: width 0.2s;"></div>
                        </div>
                        <div id="batch-scan-log" style="margin-top: 0.4rem; font-size: 0.65rem; color: var(--text-muted); max-height: 8rem; overflow-y: auto;"></div>
                    </div>
                </div>
            </div>

        </aside>

        <main class="content">
            <section class="stat-card dayring ui2-big" id="dayring">
                <div class="dr-head">
                    <span class="stat-cap">The day around you &middot; today vs usual</span>
                    <span class="dr-btns">
                        <button type="button" class="dr-btn" id="dr-toggle" aria-expanded="true" aria-controls="dr-body">HIDE &#10005;</button>
                    </span>
                </div>
                <div class="dr-body" id="dr-body">
                    <div class="dr-grid">
                        <div class="dr-ringbox">
                            <svg id="dr-ring" viewBox="0 0 360 360" role="img" aria-label="Devices per hour today"></svg>
                            <div class="dr-center"><div><div class="dr-big" id="dr-big">--</div><div class="dr-lbl" id="dr-lbl"></div></div></div>
                        </div>
                        <div class="dr-side">
                            <div class="stat-card stat-box stat-numbers">
                    <div class="stat-cell"><div class="stat-num" id="stat-active-now">--</div><div class="stat-cap">Active now</div></div>
                    <a class="stat-cell stat-link" href="/devices" title="Every device BlueWatch has heard, with search"><div class="stat-num" id="stat-total-devices">--</div><div class="stat-cap">All known devices &rarr;</div></a>
                    <div class="stat-cell"><div class="stat-num" id="stat-new-today">--</div><div class="stat-cap">New today (inc. MAC-change)</div></div>
                    <div class="stat-cell"><div class="stat-num" id="stat-new-today-fixed">--</div><div class="stat-cap">New today (fixed)</div></div>
                </div>
                            <div class="dr-time" id="dr-time"></div>
                            <div class="dr-tiles">
                                <div class="ui2-tile dr-tile" style="--kc: var(--ui-accent)"><span>Devices</span><b id="dr-dev">--</b><i id="dr-dev-d"></i></div>
                                <div class="ui2-tile dr-tile" style="--kc: var(--k2)"><span>People</span><b id="dr-ppl">--</b><i>estimated from phones</i></div>
                                <div class="ui2-tile dr-tile" style="--kc: var(--k3)"><span>New</span><b id="dr-new">--</b><i>never seen before</i></div>
                                <div class="ui2-tile dr-tile" style="--kc: var(--k4)"><span>Alerts</span><b id="dr-al">--</b><i id="dr-al-d"></i></div>
                            </div>
                            <div class="dr-cols">
                                <div><div class="stat-cap">Most seen &middot; this hour</div><div id="dr-most"></div></div>
                                <div><div class="stat-cap" style="color: var(--k3)">&#9733; Priority &middot; this hour</div><div id="dr-pri"></div></div>
                            </div>
                        </div>
                    </div>
                    <div class="dr-legend"><span><i style="background: var(--ui-accent)"></i>devices today</span><span><i class="dash"></i>usual</span><span><i style="background: var(--k3)"></i>new</span><span><i class="multi"></i>inner rings: most seen, one each</span><span><i style="background: var(--k4)"></i>alerts at their hour</span><span><i style="background: var(--k3); width: 3px"></i>now</span><span id="dr-pin" class="dr-pin">hover an hour &middot; click to lock</span></div>
                </div>
            </section>
            <div hidden><div class="stat-card stat-box stat-seen"><div id="most-seen-list" class="most-seen-list"></div></div></div>
            <div class="stat-pair">
                <div class="stat-card stat-box filters-box">
                    <div class="filters-head">
                        <span class="stat-cap filters-title">Filters</span>
                        <button class="filter-btn" id="all-devices-btn" onclick="showAllDevices()" style="gap: 0.4rem; padding: 0.3rem 0.6rem;">All devices <span id="count-all" class="filter-count" style="color: inherit; font-size: inherit;">--</span></button>
                        <button class="filter-btn" onclick="sortLongest()" title="Devices known the longest (first to last seen) at the top. Fieldwatch idea." style="padding: 0.3rem 0.6rem;">Longest heard</button>
                    </div>
                    <div class="filter-checks">
                        <label class="filter-check" title="Hides devices BlueWatch has already identified with a known Class (e.g. Tracker, Phone) -- independent of whether they've been filed into a Group.">
                        <input type="checkbox" id="hide-classified-toggle" onchange="toggleHideClassified()">
                        Hide classified
                    </label>
                        <label class="filter-check" title="Hides devices already sorted into a category folder -- independent of whether their Class is known.">
                        <input type="checkbox" id="hide-grouped-toggle" onchange="toggleHideGrouped()">
                        Hide grouped
                    </label>
                    <label class="filter-check" title="Hides unknown devices that have neither an identifier nor a vendor -- nothing to go on. Devices you have categorized, watched or that trigger an alert are never hidden this way.">
                        <input type="checkbox" id="hide-nameless-toggle" onchange="toggleHideNameless()">
                        Hide unknowns
                    </label>
                    <label class="filter-check" title="Hides Apple devices (by vendor, identifier or Apple's Bluetooth company ID). Devices you have categorized or watched are never hidden this way.">
                        <input type="checkbox" id="hide-apple-toggle" onchange="toggleHideApple()">
                        Hide Apple
                    </label>
                    </div>
                    <div class="filter-sliders">
                        <span class="stat-cap">Seen within</span>
                        <input type="range" id="seen-within-slider" min="1" max="7" step="1" value="7" oninput="onSeenWithinChange()">
                        <span id="seen-within-value" class="slider-value">24 h</span>
                        <span class="stat-cap">First seen within</span>
                        <input type="range" id="first-seen-slider" min="1" max="7" step="1" value="1" oninput="onFirstSeenSliderChange()">
                        <span id="first-seen-slider-value" class="slider-value">off</span>
                        <span class="stat-cap">Sightings &ge;</span>
                        <input type="range" id="sightings-threshold" min="1" max="50" value="1" step="1" oninput="onSightingsThresholdChange()">
                        <span id="sightings-threshold-value" class="slider-value">1</span>
                        <span class="stat-cap">RSSI &ge;</span>
                        <input type="range" id="rssi-threshold" min="-100" max="-20" value="-100" step="1" oninput="onRssiThresholdChange()">
                        <span id="rssi-threshold-value" class="slider-value">-100 dBm</span>
                    </div>
                </div>
                <div class="stat-card stat-box priority-card" id="priority-box" hidden>
                    <div class="priority-head">
                        <span style="color: #f5c518; font-size: 0.9rem;">&#9733;</span>
                        <span class="stat-cap priority-title">Priority</span>
                        <span class="priority-hint">watched devices and type alerts &mdash; they stay until you acknowledge them with the cross</span>
                        <button type="button" class="priority-clear" id="priority-clear-all" onclick="dismissAllPriorityAlerts()" hidden>Dismiss all</button>
                    </div>
                    <div id="priority-list" class="priority-list"></div>
                </div>
            </div>
            <div class="table-container" id="devices-container">
                <table class="device-table">
                    <thead>
                        <tr>
                            <th class="select-col"><input type="checkbox" id="select-all-checkbox" class="row-select-checkbox" aria-label="Select all rows"></th>
                            <th class="sortable" data-sort="class">Class<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="group">Group<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="identifier">Identifier<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="mac">Address<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="vendor">Vendor<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="rssi">RSSI<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="sightings">Sightings<span class="sort-indicator"></span></th>
                            <th class="sortable" data-sort="last_seen">Last seen<span class="sort-indicator"></span></th>
                        </tr>
                    </thead>
                    <tbody id="device-list">
                        <tr><td colspan="9" style="text-align: center; padding: 2rem; color: var(--text-muted);">Initializing scanner...</td></tr>
                    </tbody>
                </table>
                <div class="pagination-bar">
                    <div class="pagination-left">
                        <span id="page-info" style="font-size: 0.7rem; color: var(--text-muted);">Page --/--</span>
                    </div>
                    <div class="pagination-center">
                        <button class="btn" id="prev-page-btn" onclick="changePage(-1)">Prev</button>
                        <div class="page-numbers" id="page-numbers"></div>
                        <button class="btn" id="next-page-btn" onclick="changePage(1)">Next</button>
                    </div>
                    <div class="pagination-right">
                        <span style="font-size: 0.7rem; color: var(--text-muted);">Rows/page</span>
                        <select class="form-input bulk-select" id="page-size-select" onchange="changePageSize(this.value)">
                            <option value="25">25</option>
                            <option value="50" selected>50</option>
                            <option value="100">100</option>
                            <option value="150">150</option>
                            <option value="250">250</option>
                        </select>
                    </div>
                </div>
            </div>

            <div class="table-container" id="name-groups-container" style="display: none;">
                <div class="table-header">
                    <span class="table-title">Devices Sharing a Name <span id="name-groups-count" class="selected-summary" style="display: none;"></span></span>
                    <span style="font-size: 0.7rem; color: var(--text-muted);">
                        Identical advertised name across multiple MACs — likely MAC randomization.
                    </span>
                </div>
                <div id="name-groups-list" style="padding: 0.5rem 1rem 1rem;">
                    <div style="text-align: center; padding: 2rem; color: var(--text-muted);">Loading...</div>
                </div>
            </div>
        </main>
    </div>


    <!-- Target Detail Modal -->
    <div class="modal-overlay" id="device-modal">
        <div class="modal">
            <div class="modal-header">
                <span class="modal-title">Device Details</span>
                <div style="display: flex; align-items: center; gap: 0.5rem;">
                    <button class="btn" id="scan-unit-btn" onclick="scanUnit(currentDeviceMac)" title="Actively contact this device to ask what it supports (BLE GATT services / Classic SDP records). Unlike the rest of BlueWatch, this connects to the device rather than only listening.">Scan Unit</button>
                    <button class="btn btn-watch" id="watch-btn" onclick="toggleWatch(currentDeviceMac)"></button>
                    <button class="btn" id="mute-btn" onclick="toggleMute(currentDeviceMac)" title="Mute: no push alert of any kind for this one device, while it stays on the list (Fieldwatch idea)."></button>
                    <button class="modal-close" onclick="closeModal()">&times;</button>
                </div>
            </div>
            <div class="modal-body" id="modal-content">
                <!-- Dynamic content -->
            </div>
        </div>
    </div>

    <!-- Shortcuts Modal -->
    <div class="modal-overlay" id="shortcuts-modal">
        <div class="modal" style="max-width: 400px;">
            <div class="modal-header">
                <span class="modal-title">Keyboard Shortcuts</span>
                <button class="modal-close" onclick="closeShortcutsModal()">&times;</button>
            </div>
            <div class="modal-body" style="padding: 1rem;">
                <div style="display: grid; gap: 0.5rem;">
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">/</span><span style="color: var(--text-secondary);">Focus search</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">r</span><span style="color: var(--text-secondary);">Refresh devices</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">Esc</span><span style="color: var(--text-secondary);">Close modal</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">w</span><span style="color: var(--text-secondary);">Toggle watch (in modal)</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">1</span><span style="color: var(--text-secondary);">Show all devices</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">2</span><span style="color: var(--text-secondary);">Show watched only</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">3</span><span style="color: var(--text-secondary);">Filter phones</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0; border-bottom: 1px solid var(--border-color);"><span class="kbd">4</span><span style="color: var(--text-secondary);">Filter laptops</span></div>
                    <div style="display: flex; justify-content: space-between; padding: 0.4rem 0;"><span class="kbd">5</span><span style="color: var(--text-secondary);">Filter audio</span></div>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Contrast slider (issue #2): interpolates bg/text/border between each
        // theme's own default colors and a softer endpoint, applied as inline
        // custom properties that override whichever [data-theme] is active.
        // 100 = untouched theme default, 0 = softest. See Config > Display.
        const THEME_CONTRAST_ENDPOINTS = {
            dark: {
                full: {'--bg-primary': '#0d1117', '--bg-secondary': '#161b22', '--bg-tertiary': '#1c232c', '--bg-hover': '#242c37', '--text-primary': '#e6edf3', '--text-secondary': '#a6afb9', '--border-color': '#30363d'},
                soft: {'--bg-primary': '#21262d', '--bg-secondary': '#2d333b', '--bg-tertiary': '#343b44', '--bg-hover': '#3a424c', '--text-primary': '#c9d1d9', '--text-secondary': '#9198a1', '--border-color': '#454c56'},
            },
            light: {
                full: {'--bg-primary': '#f5f5f5', '--bg-secondary': '#e8e8e8', '--bg-tertiary': '#ffffff', '--bg-hover': '#d8d8d8', '--text-primary': '#1a1a1a', '--text-secondary': '#555555', '--border-color': '#cccccc'},
                soft: {'--bg-primary': '#e4e4e4', '--bg-secondary': '#d9d9d9', '--bg-tertiary': '#eaeaea', '--bg-hover': '#cfcfcf', '--text-primary': '#3a3a3a', '--text-secondary': '#5f5f5f', '--border-color': '#bbbbbb'},
            },
            cyberpunk: {
                full: {'--bg-primary': '#060410', '--bg-secondary': '#0a0d12', '--bg-tertiary': '#0d1117', '--bg-hover': '#131a24', '--text-primary': '#eaf6fa', '--text-secondary': '#7fa8b8', '--border-color': '#16222e'},
                soft: {'--bg-primary': '#1a1626', '--bg-secondary': '#221c30', '--bg-tertiary': '#282136', '--bg-hover': '#332b42', '--text-primary': '#c9d8de', '--text-secondary': '#7f96a0', '--border-color': '#3a3248'},
            },
        };

        function _hexToRgb(hex) {
            const n = parseInt(hex.slice(1), 16);
            return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
        }
        function _rgbToHex(rgb) {
            return '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
        }
        function _lerpColor(a, b, t) {
            const ra = _hexToRgb(a), rb = _hexToRgb(b);
            return _rgbToHex(ra.map((v, i) => v + (rb[i] - v) * t));
        }

        function getContrast() {
            const v = parseInt(localStorage.getItem('bluewatch_contrast'), 10);
            return isNaN(v) ? 100 : Math.max(0, Math.min(100, v));
        }

        function applyContrast(theme, contrast) {
            const endpoints = THEME_CONTRAST_ENDPOINTS[theme] || THEME_CONTRAST_ENDPOINTS.dark;
            const root = document.documentElement.style;
            const t = (contrast === undefined || contrast === null) ? 100 : contrast;
            if (t >= 100) {
                for (const k of Object.keys(endpoints.full)) root.removeProperty(k);
                return;
            }
            const mix = 1 - (Math.max(0, t) / 100);
            for (const k of Object.keys(endpoints.full)) {
                root.setProperty(k, _lerpColor(endpoints.full[k], endpoints.soft[k], mix));
            }
        }

        function applyTheme(theme) {
            document.documentElement.setAttribute('data-theme', theme);
            applyContrast(theme, getContrast());
            const btn = document.getElementById('theme-toggle');
            if (btn) btn.textContent = theme === 'light' ? '☽' : (theme === 'cyberpunk' ? '⚡' : '☀');
        }

        function toggleTheme() {
            const order = ['dark', 'light', 'cyberpunk'];
            const current = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            const next = order[(order.indexOf(current) + 1) % order.length];
            localStorage.setItem('bluewatch_theme', next);
            applyTheme(next);
        }

        applyTheme(localStorage.getItem('bluewatch_theme') || 'cyberpunk');

        const PAGE_SIZE_OPTIONS = [25, 50, 100, 150, 250];
        const PAGE_SIZE_STORAGE_KEY = 'bluewatch_page_size_v2';

        function normalizePageSize(value) {
            const parsed = Number.parseInt(value, 10);
            if (!Number.isFinite(parsed)) return 50;
            if (PAGE_SIZE_OPTIONS.includes(parsed)) return parsed;
            return 50;
        }

        let allDevices = [];
        let currentFilter = 'all';
        let currentGroupId = null;
        let hideClassified = localStorage.getItem('bluewatch_hide_classified') === 'true';
        let hideGrouped = localStorage.getItem('bluewatch_hide_grouped') === 'true';
        let hideNameless = localStorage.getItem('bluewatch_hide_nameless') === 'true';
        let hideApple = localStorage.getItem('bluewatch_hide_apple') === 'true';
        let rssiThreshold = -100;
        let sightingsThreshold = 1;
        let dateFilteredDevices = null;
        let compactView = localStorage.getItem('bluewatch_compact_view') === 'true';
        let screenshotMode = localStorage.getItem('bluewatch_screenshot_mode') === 'true';
        let clickToOpen = localStorage.getItem('bluewatch_click_to_open') === 'true';
        const defaultSortState = { column: 'last_seen', direction: 'desc' };
        let sortState = { ...defaultSortState };
        let selectedMacs = new Set();
        let lastSelectedIndex = null;
        let currentVisibleDevices = [];
        let rowClickTimer = null;
        let searchDebounceTimer = null;
        let pagination = {
            page: 1,
            pageSize: normalizePageSize(localStorage.getItem(PAGE_SIZE_STORAGE_KEY)),
            totalPages: 1,
            totalMatching: 0,
            hasPrev: false,
            hasNext: false,
        };

        function getServerSortDirection() {
            return sortState.direction;
        }

        // "Seen within": how far back the list reaches. Devices are sorted by last
        // seen, so what is here now is on page 1 and older ones follow. "off" =
        // no time limit (every known device).
        const SEEN_WITHIN_LEVELS = [
            { seconds: 0, label: 'off' }, { seconds: 60, label: '1 min' }, { seconds: 300, label: '5 min' },
            { seconds: 900, label: '15 min' }, { seconds: 3600, label: '1 h' },
            { seconds: 21600, label: '6 h' }, { seconds: 86400, label: '24 h' },
        ];
        let seenWithinLevel = SEEN_WITHIN_LEVELS.length;  // default: 24 h
        try {
            const savedSeconds = parseInt(localStorage.getItem('bluewatch_seen_within_s'), 10);
            const idx = SEEN_WITHIN_LEVELS.findIndex(l => l.seconds === savedSeconds);
            if (idx >= 0) seenWithinLevel = idx + 1;
        } catch (e) {}

        function onSeenWithinChange() {
            const slider = document.getElementById('seen-within-slider');
            seenWithinLevel = parseInt(slider.value, 10);
            const level = SEEN_WITHIN_LEVELS[seenWithinLevel - 1];
            document.getElementById('seen-within-value').textContent = level.label;
            try { localStorage.setItem('bluewatch_seen_within_s', String(level.seconds)); } catch (e) {}
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function initSeenWithin() {
            const slider = document.getElementById('seen-within-slider');
            if (!slider) return;
            slider.value = String(seenWithinLevel);
            document.getElementById('seen-within-value').textContent = SEEN_WITHIN_LEVELS[seenWithinLevel - 1].label;
        }
        initSeenWithin();

        function buildDevicesUrl() {
            const params = new URLSearchParams();
            params.set('page', pagination.page);
            params.set('page_size', pagination.pageSize);
            params.set('filter', currentFilter);
            // A specific category is a deliberate historical browse (same as
            // /all), not a "what's nearby right now" query -- only the
            // default/All-devices/hide-categorized views stay live-windowed.
            const hidingAnything = hideClassified || hideGrouped;
            const viewingSpecificCategory = !hidingAnything && currentGroupId !== null && currentGroupId !== '__all__';
            if (!viewingSpecificCategory) {
                const seenSeconds = SEEN_WITHIN_LEVELS[seenWithinLevel - 1].seconds;
                if (seenSeconds > 0) params.set('active_within', String(seenSeconds));
            }
            if (hidingAnything) {
                if (hideClassified) params.set('hide_classified', '1');
                if (hideGrouped) params.set('hide_grouped', '1');
            } else if (currentGroupId !== null) {
                params.set('group_id', currentGroupId);
            } else if (SEEN_WITHIN_LEVELS[seenWithinLevel - 1].seconds === 0) {
                params.set('group_id', '__all__');  // "off": every device, categorized ones too
            }
            if (hideNameless && !viewingSpecificCategory) params.set('hide_nameless', '1');
            if (hideApple && !viewingSpecificCategory) params.set('hide_apple', '1');
            params.set('sort', sortState.column);
            params.set('direction', getServerSortDirection());

            const searchInput = document.getElementById('search');
            const searchTerm = searchInput ? searchInput.value.trim() : '';
            if (searchTerm) params.set('search', searchTerm);

            const firstSeenLevel = parseInt(document.getElementById('first-seen-slider').value, 10);
            if (firstSeenLevel > 1) {
                params.set('first_seen', FIRST_SEEN_LEVELS[firstSeenLevel - 2]);
            }

            return '/api/devices?' + params.toString();
        }

        // Levels 1-6 on the "First seen within" slider. Untouched (the
        // default) applies no filter at all -- only once the operator
        // actually drags it does it start narrowing to "first seen within
        // this window", same spirit as the Sightings/RSSI sliders but
        // those have a naturally permissive end (1 sighting / -100 dBm
        // effectively shows everyone); first-seen has no such end since
        // even the loosest window (30d) would hide long-established
        // devices, so it stays off until deliberately touched.
        const FIRST_SEEN_LEVELS = ['6h', '12h', '24h', '48h', '7d', '30d'];
        const FIRST_SEEN_LABELS = ['off', '6h', '12h', '24h', '48h', 'this week', 'this month'];

        function onFirstSeenSliderChange() {
            const level = parseInt(document.getElementById('first-seen-slider').value, 10);
            document.getElementById('first-seen-slider-value').textContent = FIRST_SEEN_LABELS[level - 1];
            pagination.page = 1;
            refreshDevices();
        }

        async function loadLiveStats() {
            try {
                const response = await fetch('/api/live-stats?window=60');
                const data = await response.json();
                document.getElementById('stat-active-now').textContent = data.active_now ?? '--';
                document.getElementById('stat-total-devices').textContent = data.total_devices ?? '--';
                document.getElementById('stat-new-today').textContent = data.new_today ?? '--';
                document.getElementById('stat-new-today-fixed').textContent = data.new_today_fixed ?? '--';
                const listEl = document.getElementById('most-seen-list');
                const items = data.most_seen || [];
                if (items.length === 0) {
                    listEl.innerHTML = '<span style="color: var(--text-muted); font-size: 0.8rem;">No data yet</span>';
                } else {
                    listEl.innerHTML = items.map(function(d) {
                        const name = obfuscateName(d.friendly_name || d.vendor || d.mac);
                        return '<div style="min-width: 80px; max-width: 150px;">' +
                            '<div style="font-size: 0.8rem; font-weight: 600; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="' + escapeHtml(name) + '">' + escapeHtml(name) + '</div>' +
                            '<div style="font-size: 0.6rem; color: var(--text-muted);">' + d.total_sightings + ' sightings</div>' +
                            '</div>';
                    }).join('');
                }
            } catch (error) { console.error('Error loading live stats:', error); }
        }

        function queueDeviceRefresh(resetPage = false) {
            if (resetPage) pagination.page = 1;
            if (searchDebounceTimer) clearTimeout(searchDebounceTimer);
            searchDebounceTimer = setTimeout(() => {
                searchDebounceTimer = null;
                refreshDevices();
            }, 250);
        }

        function toggleViewMode() {
            compactView = !compactView;
            localStorage.setItem('bluewatch_compact_view', compactView);
            updateViewToggle();
            renderDevices();
        }

        function updateViewToggle() {
            const btn = document.getElementById('view-toggle');
            if (btn) {
                btn.innerHTML = compactView ? '◫ Detailed View' : '☰ Compact View';
            }
        }

        function toggleScreenshotMode() {
            screenshotMode = !screenshotMode;
            localStorage.setItem('bluewatch_screenshot_mode', screenshotMode);
            updateScreenshotToggle();
            renderDevices();
        }

        function updateScreenshotToggle() {
            const btn = document.getElementById('screenshot-toggle');
            if (btn) {
                btn.innerHTML = screenshotMode ? '📷 Screenshot Mode ON' : '📷 Screenshot Mode';
                btn.style.background = screenshotMode ? 'var(--accent-red)' : '';
                btn.style.color = screenshotMode ? 'white' : '';
            }
        }

        function toggleClickToOpen() {
            clickToOpen = !clickToOpen;
            localStorage.setItem('bluewatch_click_to_open', clickToOpen);
            updateClickToOpenToggle();
        }

        function updateClickToOpenToggle() {
            const btn = document.getElementById('click-to-open-toggle');
            if (btn) {
                btn.innerHTML = clickToOpen ? '👆 Click to Open ON' : '👆 Click to Open';
                btn.style.background = clickToOpen ? 'var(--accent-blue)' : '';
                btn.style.color = clickToOpen ? 'white' : '';
            }
        }

        let nameGroupsActive = false;

        function toggleNameGroups() {
            nameGroupsActive = !nameGroupsActive;
            const devicesEl = document.getElementById('devices-container');
            const groupsEl = document.getElementById('name-groups-container');
            if (devicesEl) devicesEl.style.display = nameGroupsActive ? 'none' : '';
            if (groupsEl) groupsEl.style.display = nameGroupsActive ? '' : 'none';
            const btn = document.getElementById('name-groups-toggle');
            if (btn) {
                btn.innerHTML = nameGroupsActive ? '🔗 Group by Name ON' : '🔗 Group by Name';
                btn.style.background = nameGroupsActive ? 'var(--accent-blue)' : '';
                btn.style.color = nameGroupsActive ? 'white' : '';
            }
            if (nameGroupsActive) loadNameGroups();
        }

        async function loadNameGroups() {
            const container = document.getElementById('name-groups-list');
            const countEl = document.getElementById('name-groups-count');
            if (!container) return;
            container.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">Loading...</div>';
            try {
                const response = await fetch('/api/name-groups');
                const data = await response.json();
                const groups = data.groups || [];
                if (countEl) {
                    countEl.style.display = '';
                    countEl.textContent = '· ' + groups.length + ' name' + (groups.length === 1 ? '' : 's');
                }
                if (groups.length === 0) {
                    container.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">No names are shared across multiple addresses.</div>';
                    return;
                }
                container.innerHTML = groups.map(renderNameGroup).join('');
            } catch (error) {
                container.innerHTML = '<div style="text-align: center; padding: 2rem; color: var(--text-muted);">Error loading name groups</div>';
            }
        }

        function renderNameGroup(g) {
            const name = obfuscateName(g.name) || '(unnamed)';
            const { text: lastSeen, tooltip: lastSeenTooltip } = formatLastSeen(g.last_seen);
            const vendor = g.vendor ? ' · ' + g.vendor : '';
            const randomized = g.randomized_count > 0
                ? '<span title="' + g.randomized_count + ' of ' + g.device_count + ' addresses are randomized" style="font-size: 0.65rem; color: var(--accent-amber); border: 1px solid var(--accent-amber); border-radius: 3px; padding: 0 0.3rem; margin-left: 0.5rem;">' + g.randomized_count + ' randomized</span>'
                : '';
            const members = (g.macs || []).map(mac => {
                const shownMac = isMacOSUUID(mac) ? obfuscateMAC(mac).substring(0, 13) + '...' : obfuscateMAC(mac);
                return '<div onclick="showDevice(\\'' + mac + '\\')" title="' + mac + '" style="font-family: monospace; font-size: 0.72rem; color: var(--text-secondary); padding: 0.25rem 0.5rem; border-bottom: 1px solid var(--border-color); cursor: pointer;">' + shownMac + '</div>';
            }).join('');
            return '<div style="margin-bottom: 1rem; border: 1px solid var(--border-color); border-radius: 6px; overflow: hidden;">' +
                '<div style="display: flex; justify-content: space-between; align-items: center; padding: 0.6rem 0.75rem; background: var(--bg-tertiary);">' +
                '<div style="min-width: 0;">' +
                '<span style="font-size: 0.85rem; color: var(--text-primary); font-weight: 600;">' + (g.type_icon || '') + ' ' + name + '</span>' + randomized +
                '<div style="font-size: 0.65rem; color: var(--text-muted);">' + g.device_count + ' addresses' + vendor + ' · ' + g.total_sightings + ' sightings · last seen <span title="' + lastSeenTooltip + '">' + lastSeen + '</span></div>' +
                '</div>' +
                '<span style="font-size: 1.1rem; font-weight: 700; color: var(--accent-blue); margin-left: 0.75rem;">' + g.device_count + '</span>' +
                '</div>' + members + '</div>';
        }

        function isMacOSUUID(addr) {
            return /^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$/.test(addr);
        }

        // Demo Mode: full redaction for public screenshots (all MACs zeroed,
        // names/vendors/categories swapped for generic placeholders) -- a
        // stronger version of Screenshot Mode's partial masking. Enable via
        // the browser console: localStorage.setItem('bluewatch_demo_mode','true'); location.reload();
        let demoMode = localStorage.getItem('bluewatch_demo_mode') === 'true' || new URLSearchParams(window.location.search).get('demo') === '1';
        const DEMO_NAMES = ['Guest Phone', 'Kitchen Speaker', 'Smart Plug', 'Wireless Headset', 'Fitness Tracker', 'Smart TV', 'Tablet', 'Car Bluetooth', 'IoT Sensor', 'Robot Vacuum', 'Doorbell Camera', 'Smart Watch', 'Bluetooth Mouse', 'Game Controller', 'E-bike Lock'];
        let demoNameCounter = 0;

        function obfuscateMAC(mac) {
            if (demoMode) return mac ? '00:00:00:00:00:00' : mac;
            if (!screenshotMode || !mac) return mac;
            // Handle macOS UUID-format addresses
            if (isMacOSUUID(mac)) {
                return mac.substring(0, 8) + '-XXXX-XXXX-XXXX-XXXXXXXXXXXX';
            }
            // Show first 2 octets, hide the rest: AA:BB:XX:XX:XX:XX
            const parts = mac.split(':');
            if (parts.length === 6) {
                return parts[0] + ':' + parts[1] + ':XX:XX:XX:XX';
            }
            return mac.substring(0, 5) + ':XX:XX:XX:XX';
        }

        function obfuscateName(name) {
            if (demoMode) return name ? DEMO_NAMES[(demoNameCounter++) % DEMO_NAMES.length] : name;
            if (!screenshotMode || !name) return name;
            // Show first 2 chars, then asterisks
            if (name.length <= 2) return '**';
            return name.substring(0, 2) + '*'.repeat(Math.min(name.length - 2, 8));
        }

        function showShortcutsModal() {
            document.getElementById('shortcuts-modal').classList.add('active');
        }

        function closeShortcutsModal() {
            document.getElementById('shortcuts-modal').classList.remove('active');
        }

        // Only the newest request may update the screen: a slower, older
        // request (e.g. the live "active now" refresh) finishing after the one
        // for the category just clicked used to put the full list back.
        // One fetch at a time: a refresh asked for while one is running is
        // queued and runs once it finishes. Dropping every reply that had a
        // newer request behind it meant that on a busy Pi, where a fetch
        // takes longer than the gap between live sightings, nothing was
        // ever drawn. A reply for filters that have since changed is not
        // drawn; the queued refresh fetches the new ones.
        let devicesRefreshBusy = false;
        let devicesRefreshAgain = false;
        async function refreshDevices() {
            if (devicesRefreshBusy) { devicesRefreshAgain = true; return; }
            devicesRefreshBusy = true;
            const url = buildDevicesUrl();
            try {
                const response = await fetch(url);
                const data = await response.json();
                if (url !== buildDevicesUrl()) { devicesRefreshAgain = true; return; }
                allDevices = data.devices || [];
                const knownMacs = new Set(allDevices.map(d => d.mac));
                selectedMacs = new Set([...selectedMacs].filter(mac => knownMacs.has(mac)));
                pagination.page = data.page || pagination.page;
                pagination.pageSize = data.page_size || pagination.pageSize;
                pagination.totalPages = data.total_pages || 1;
                pagination.totalMatching = data.total_matching || 0;
                pagination.hasPrev = !!data.has_prev;
                pagination.hasNext = !!data.has_next;
                localStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(pagination.pageSize));
                updateStats(data);
                updateFilterCounts(data.filter_counts);
                updatePaginationUI();
                if (!dateFilteredDevices) renderDevices();
                updateSelectionUI();
            } catch (error) {
                console.error('Scan error:', error);
            } finally {
                devicesRefreshBusy = false;
                if (devicesRefreshAgain) {
                    devicesRefreshAgain = false;
                    refreshDevices();
                }
            }
        }

        // ==================== Batch Scan Unit ====================
        let batchScanPollTimer = null;

        async function startBatchScan() {
            const macs = currentVisibleDevices.map(d => d.mac);
            if (macs.length === 0) {
                alert('No devices match the current filters to scan.');
                return;
            }
            if (macs.length > 200) {
                alert('Too many devices to batch-scan at once (' + macs.length + ', max 200) -- narrow the filters first (e.g. First seen within, or a higher Sightings threshold).');
                return;
            }
            if (!confirm('Actively connect to ' + macs.length + ' device(s) one at a time to try to identify them? Most will not answer (out of range, or a phone ignoring the connection) -- this may take a few minutes.')) {
                return;
            }

            const btn = document.getElementById('batch-scan-btn');
            btn.disabled = true;
            const panel = document.getElementById('batch-scan-progress');
            panel.hidden = false;
            document.getElementById('batch-scan-bar').style.width = '0%';
            document.getElementById('batch-scan-log').textContent = '';
            document.getElementById('batch-scan-status').textContent = 'Starting...';

            try {
                const response = await fetch('/api/scan-unit/batch', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ macs: macs })
                });
                if (!response.ok) {
                    const err = await response.json().catch(() => ({}));
                    document.getElementById('batch-scan-status').textContent = err.error || 'Failed to start batch scan';
                    btn.disabled = false;
                    return;
                }
            } catch (error) {
                document.getElementById('batch-scan-status').textContent = 'Failed to start batch scan';
                btn.disabled = false;
                return;
            }

            batchScanPollTimer = setInterval(pollBatchScan, 1000);
            pollBatchScan();
        }

        async function pollBatchScan() {
            let data;
            try {
                const response = await fetch('/api/scan-unit/batch');
                data = await response.json();
            } catch (error) {
                return;
            }

            const total = data.total || 0;
            const completed = data.completed || 0;
            const pct = total > 0 ? Math.round((completed / total) * 100) : 0;
            document.getElementById('batch-scan-bar').style.width = pct + '%';

            const statusEl = document.getElementById('batch-scan-status');
            if (data.running) {
                statusEl.textContent = 'Scanning ' + completed + ' / ' + total + (data.current_mac ? ' -- currently ' + data.current_mac : '');
            } else {
                clearInterval(batchScanPollTimer);
                batchScanPollTimer = null;
                document.getElementById('batch-scan-btn').disabled = false;
                const identified = (data.results || []).filter(r => r.ok && r.applied && Object.keys(r.applied).length > 0).length;
                statusEl.textContent = 'Done: ' + completed + ' scanned, ' + identified + ' identified something new.';
                if (identified > 0) refreshDevices();
            }

            const logEl = document.getElementById('batch-scan-log');
            logEl.textContent = '';
            (data.results || []).slice().reverse().slice(0, 20).forEach(r => {
                const line = document.createElement('div');
                if (r.ok && r.applied && Object.keys(r.applied).length > 0) {
                    line.style.color = 'var(--accent-green, #22c55e)';
                    line.textContent = r.mac + ': identified (' + Object.entries(r.applied).map(([k, v]) => k + '=' + v).join(', ') + ')';
                } else if (r.ok) {
                    line.textContent = r.mac + ': connected, nothing new to add';
                } else {
                    line.textContent = r.mac + ': ' + (r.error || 'failed');
                }
                logEl.appendChild(line);
            });
        }

        async function cancelBatchScan() {
            try {
                await fetch('/api/scan-unit/batch', { method: 'DELETE' });
            } catch (error) { /* best-effort */ }
        }

        function updateStats(data) {
            // (Total units seen was removed from the header -- data.total
            // is still returned by the API but nothing displays it now.)
        }

        // ==================== Live sighting stream (SSE) ====================
        // /api/live-events pushes the instant a device is upserted from a
        // scan (daemon.py, right after db.upsert_device()) -- rather than
        // waiting up to the poll interval (setInterval(refreshDevices,...)
        // below) to notice it. Deliberately does NOT merge the pushed
        // device into allDevices client-side (that array is one server-
        // computed page under the current filter/sort -- blindly inserting
        // a device risks putting it somewhere it doesn't belong, e.g. past
        // a filter that would exclude it). Instead each push triggers a
        // debounced real refresh -- coalesces a burst of many devices from
        // one scan cycle into a single fetch instead of one per device --
        // so what's on screen is always server-truth, just fetched near-
        // instantly instead of on the next scheduled tick.
        let liveEventSource = null;
        let liveRefreshDebounce = null;
        function startLiveEventStream() {
            if (liveEventSource) return;
            liveEventSource = new EventSource('/api/live-events');
            liveEventSource.onmessage = () => {
                clearTimeout(liveRefreshDebounce);
                liveRefreshDebounce = setTimeout(() => {
                    refreshDevices();
                    loadPriorityDevices();
                }, 200);
            };
            // EventSource reconnects on its own after a drop/server
            // restart -- nothing to do here beyond letting it retry.
        }

        // ==================== Priority box (watched + type alerts) ====================
        // Always-visible box that surfaces watched devices and devices whose
        // type is on the Type-Based Alerts list (Config > Alerts), ignoring
        // whatever filters are active in the main table below -- so e.g. a
        // brand-new drone MAC still jumps out even if "Hide categorized" or
        // a First Seen filter would otherwise hide it.
        async function loadPriorityDevices() {
            try {
                const res = await fetch('/api/devices/priority');
                const data = await res.json();
                renderPriorityBox(data.devices || []);
            } catch (e) {
                console.error('Failed to load priority devices:', e);
            }
        }

        function renderPriorityBox(devices) {
            const box = document.getElementById('priority-box');
            const list = document.getElementById('priority-list');
            if (!box || !list) return;
            box.style.display = '';
            if (devices.length === 0) {
                list.innerHTML = '<span class="priority-empty">No watched devices or type alerts right now</span>';
                return;
            }
            list.innerHTML = devices.map(d => {
                const name = obfuscateName(d.friendly_name || d.vendor || d.mac);
                const isSticky = !!d.alert_id;
                const isAlert = d.reason === 'type_alert';
                const star = '<span style="color:#f5c518;" title="Watched device">★</span>';
                const badge = isAlert
                    ? (d.watched ? star : '') + '<span style="color:#f59e0b; font-size:0.6rem; font-weight:600; letter-spacing:0.03em;" title="Type alert: ' + escapeHtml(d.type_label) + '">ALERT</span>'
                    : star;
                let when = '';
                if (isSticky) {
                    when = d.present
                        ? '<span style="font-size:0.6rem; color: var(--accent-green, #16a34a);">now</span>'
                        : '<span style="font-size:0.6rem; color: var(--text-muted);" title="Last seen ' + escapeHtml(new Date(d.last_seen).toLocaleString()) + '">gone · ' + escapeHtml(formatLastSeen(d.last_seen).text) + '</span>';
                }
                const close = isSticky
                    ? '<button type="button" class="priority-dismiss" title="Acknowledge and remove \u2014 I have seen this" aria-label="Acknowledge alert" onclick="dismissPriorityAlert(' + d.alert_id + ', event)">×</button>'
                    : '';
                return '<div onclick="showDevice(\\'' + d.mac + '\\')" style="cursor:pointer; position:relative; display:flex; align-items:center; gap:0.4rem; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 0.3rem ' + (close ? '1.6rem' : '0.6rem') + ' 0.3rem 0.6rem; font-size: 0.75rem;">'
                    + badge
                    + '<span class="type-badge ' + getTypeClass(d.device_type) + '" style="font-size:0.65rem; padding:0.1rem 0.35rem;">' + d.type_icon + '</span>'
                    + '<span>' + escapeHtml(name) + '</span>'
                    + when
                    + close
                    + '</div>';
            }).join('');
            const clearAll = document.getElementById('priority-clear-all');
            if (clearAll) clearAll.hidden = devices.filter(d => d.alert_id).length < 2;
        }

        async function dismissPriorityAlert(id, ev) {
            if (ev) ev.stopPropagation();
            try { await fetch('/api/priority/alerts/' + id + '/dismiss', { method: 'POST' }); } catch (e) {}
            loadPriorityDevices();
        }

        async function dismissAllPriorityAlerts() {
            try { await fetch('/api/priority/alerts/dismiss-all', { method: 'POST' }); } catch (e) {}
            loadPriorityDevices();
        }

        // ==================== Categories (sidebar tree) ====================
        let categoriesCache = [];

        async function loadCategories() {
            try {
                const res = await fetch('/api/groups');
                const data = await res.json();
                categoriesCache = data.groups || [];
                cachedGroups = categoriesCache;  // single source of truth -- see loadGroupsForDevice/loadGroupsForBulkSelect
                renderCategoryTree();
                loadCategoryStats();
            } catch (e) {
                console.error('Failed to load categories:', e);
            }
        }

        function groupOptionLabel(g) {
            if (g.parent_id) {
                const parent = cachedGroups.find(p => p.id === g.parent_id);
                return (parent ? parent.name + ' › ' : '') + g.name;
            }
            return g.name;
        }

        function renderCategoryTree() {
            if (dragInProgress) { redrawAfterDrag.tree = true; return; }
            const el = document.getElementById('categories-tree');
            if (!el) return;
            const topLevel = categoriesCache.filter(g => !g.parent_id);
            if (topLevel.length === 0) {
                el.innerHTML = '<div style="font-size: 0.75rem; color: var(--text-muted); padding: 0.5rem 0.25rem;">No categories yet</div>';
                return;
            }
            el.innerHTML = topLevel.map(g => renderCategoryNode(g)).join('');
        }

        // ---- Category stats (counts, presence, 24 h activity) ----
        let categoryStats = { groups: {}, views: {} };

        async function loadCategoryStats() {
            try {
                const res = await fetch('/api/categories/stats');
                if (!res.ok) return;
                categoryStats = await res.json();
                renderCategoryTree();
            } catch (e) { console.error('Category stats error:', e); }
        }

        // A category's numbers include its subcategories.
        function categoryAggregate(group) {
            const own = (categoryStats.groups || {})[String(group.id)] || { total: 0, present: 0, alerts: 0, activity: new Array(24).fill(0) };
            const agg = { total: own.total, present: own.present, alerts: own.alerts, activity: own.activity.slice() };
            categoriesCache.filter(g => g.parent_id === group.id).forEach(child => {
                const c = categoryAggregate(child);
                agg.total += c.total; agg.present += c.present; agg.alerts += c.alerts;
                c.activity.forEach((n, i) => { agg.activity[i] += n; });
            });
            return agg;
        }

        function activityStrip(activity) {
            const max = Math.max(1, ...activity);
            return '<span class="cat-strip" title="Devices seen per hour, last 24 h">' + activity.map((n, i) => {
                const level = n === 0 ? 0 : Math.max(1, Math.ceil((n / max) * 4));
                return '<i class="a' + level + '" title="' + n + ' devices"></i>';
            }).join('') + '</span>';
        }

        function renderCategoryNode(group, depth) {
            depth = depth || 0;
            const children = categoriesCache.filter(g => g.parent_id === group.id);
            const childrenHtml = children.length
                ? '<div class="category-children">' + children.map(c => renderCategoryNode(c, depth + 1)).join('') + '</div>'
                : '';
            const isActive = currentGroupId === group.id;
            const st = categoryAggregate(group);
            const dots = (st.present > 0 ? '<i class="cat-dot now" title="' + st.present + ' here now"></i>' : '') +
                (st.alerts ? '<i class="cat-dot alert" title="' + st.alerts + ' open alert(s)"></i>' : '');
            return (
                '<div class="category-node cat-tile' + (depth ? ' cat-child' : '') + (isActive ? ' active' : '') + '" style="padding-left:' + (0.3 + depth * 0.7) + 'rem" draggable="true" data-id="' + group.id + '" ' +
                'ondragstart="onCategoryDragStart(event, ' + group.id + ')" ' +
                'ondragover="onCategoryDragOver(event)" ' +
                'ondragleave="onCategoryDragLeave(event)" ' +
                'ondrop="onCategoryDrop(event, ' + group.id + ')">' +
                '<span class="cat-body" onclick="selectCategory(' + group.id + ')" title="' + escapeHtml(obfuscateName(group.name)) + '">' +
                '<span class="cat-name">' + escapeHtml(obfuscateName(group.name)) + '</span>' +
                activityStrip(st.activity) +
                '</span>' +
                '<span class="cat-count">' + st.total + '</span>' +
                '<span class="cat-dots">' + dots + '</span>' +
                '</div>' + childrenHtml
            );
        }

        function selectCategory(groupId) {
            currentGroupId = (currentGroupId === groupId) ? null : groupId;
            currentFilter = 'all';
            // Picking a specific category and hiding all categorized devices
            // are contradictory -- the category selection wins, and the
            // checkbox unchecking itself makes that visible instead of the
            // click silently doing nothing.
            setHideClassified(false);
            setHideGrouped(false);
            const allBtn = document.getElementById('all-devices-btn');
            if (allBtn) allBtn.classList.remove('active');
            renderCategoryTree();
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function showAllDevices() {
            currentGroupId = '__all__';
            currentFilter = 'all';
            setHideClassified(false);
            setHideGrouped(false);
            renderCategoryTree();
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function setHideClassified(value) {
            hideClassified = value;
            localStorage.setItem('bluewatch_hide_classified', hideClassified);
            const checkbox = document.getElementById('hide-classified-toggle');
            if (checkbox) checkbox.checked = value;
        }

        function toggleHideClassified() {
            const checkbox = document.getElementById('hide-classified-toggle');
            setHideClassified(checkbox ? checkbox.checked : false);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function setHideGrouped(value) {
            hideGrouped = value;
            localStorage.setItem('bluewatch_hide_grouped', hideGrouped);
            const checkbox = document.getElementById('hide-grouped-toggle');
            if (checkbox) checkbox.checked = value;
        }

        function toggleHideNameless() {
            const checkbox = document.getElementById('hide-nameless-toggle');
            hideNameless = checkbox ? checkbox.checked : false;
            localStorage.setItem('bluewatch_hide_nameless', hideNameless);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function toggleHideApple() {
            const checkbox = document.getElementById('hide-apple-toggle');
            hideApple = checkbox ? checkbox.checked : false;
            localStorage.setItem('bluewatch_hide_apple', hideApple);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function toggleHideGrouped() {
            const checkbox = document.getElementById('hide-grouped-toggle');
            setHideGrouped(checkbox ? checkbox.checked : false);
            selectedMacs.clear();
            lastSelectedIndex = null;
            pagination.page = 1;
            refreshDevices();
        }

        function onRssiThresholdChange() {
            const slider = document.getElementById('rssi-threshold');
            rssiThreshold = parseInt(slider.value, 10);
            document.getElementById('rssi-threshold-value').textContent = rssiThreshold + ' dBm';
            renderDevices();
        }

        function onSightingsThresholdChange() {
            const slider = document.getElementById('sightings-threshold');
            sightingsThreshold = parseInt(slider.value, 10);
            document.getElementById('sightings-threshold-value').textContent = sightingsThreshold;
            renderDevices();
        }

        function escapeHtml(s) {
            const d = document.createElement('div');
            d.textContent = s;
            return d.innerHTML;
        }

        // Apple Continuity "Nearby Info" live activity snapshot (screen
        // on/idle/driving, etc.) -- only shown when the device has ever
        // produced one (Apple devices only) and it's recent enough to
        // still reflect current state rather than something stale from
        // long before the device was last even seen.
        function appleActivityHtml(d) {
            if (!d.apple_activity || !d.apple_activity_at) return '';
            const ageMs = Date.now() - new Date(d.apple_activity_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const a = d.apple_activity;
            let screenLabel = 'unknown';
            let screenColor = 'var(--text-muted)';
            if (a.screen_on === true) { screenLabel = 'on'; screenColor = '#16a34a'; }
            else if (a.screen_on === false) { screenLabel = 'off'; screenColor = '#555'; }
            let line = 'Screen: <span style="color:' + screenColor + ';">' + screenLabel + '</span> — ' + escapeHtml(a.activity || '');
            const extras = [];
            if (a.wifi_on === true) extras.push('WiFi on');
            if (a.watch_locked === true) extras.push('Watch locked');
            if (a.airdrop_receiving === true) extras.push('AirDrop on');
            if (extras.length) line += ' (' + extras.join(', ') + ')';
            return '<div class="detail-item full"><div class="detail-label">Apple Activity (live)</div><div class="detail-value" style="font-size:0.8rem;">' + line + '</div></div>';
        }

        // Samsung VD-family power state (TV/AV/monitor/fridge) -- same
        // live/recent-only treatment as appleActivityHtml above.
        function samsungStatusHtml(d) {
            if (!d.samsung_status || !d.samsung_status_at) return '';
            const ageMs = Date.now() - new Date(d.samsung_status_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const s = d.samsung_status;
            const powerColors = { on: '#16a34a', standby: '#d97706', off: '#555' };
            const color = powerColors[s.power] || 'var(--text-muted)';
            const line = escapeHtml(s.device_class || 'device') + ': <span style="color:' + color + ';">' + escapeHtml(s.power || 'unknown') + '</span>';
            return '<div class="detail-item full"><div class="detail-label">Samsung Status (live)</div><div class="detail-value" style="font-size:0.8rem;">' + line + '</div></div>';
        }

        // Fast Pair Battery Notification (earbuds/case) -- same
        // live/recent-only treatment as appleActivityHtml above.
        function fastpairBatteryHtml(d) {
            if (!d.fastpair_battery || !d.fastpair_battery_at) return '';
            const ageMs = Date.now() - new Date(d.fastpair_battery_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const b = d.fastpair_battery;
            const labels = { left: 'L', right: 'R', case: 'Case' };
            const parts = [];
            for (const key of ['left', 'right', 'case']) {
                const comp = b[key];
                if (!comp) continue;
                let seg = labels[key] + ' ' + (comp.pct === null || comp.pct === undefined ? '?' : comp.pct + '%');
                if (comp.charging) seg += '⚡';
                parts.push(seg);
            }
            if (!parts.length) return '';
            return '<div class="detail-item full"><div class="detail-label">Battery (live)</div><div class="detail-value" style="font-size:0.8rem;">' + parts.join(' · ') + '</div></div>';
        }

        // ASTM F3411/OpenDroneID Remote ID -- same live/recent-only
        // treatment as appleActivityHtml above. Only one ASTM message
        // type arrives per advertisement (Basic ID, Location, Self ID,
        // System, or Operator ID), so this renders whatever the most
        // recent sighting happened to carry, not an accumulated picture.
        function droneStateHtml(d) {
            if (!d.drone_state || !d.drone_state_at) return '';
            const ageMs = Date.now() - new Date(d.drone_state_at).getTime();
            if (ageMs > 5 * 60 * 1000) return '';
            const s = d.drone_state;
            const parts = [];
            if (s.uas_id) parts.push('UAS ID ' + escapeHtml(s.uas_id) + (s.ua_type ? ' (' + escapeHtml(s.ua_type) + ')' : ''));
            if (s.maker) parts.push(escapeHtml(s.maker));
            if (s.latitude !== undefined && s.longitude !== undefined) {
                let pos = 'Position ' + s.latitude + ', ' + s.longitude;
                if (s.altitude_m !== undefined) pos += ' @ ' + s.altitude_m + 'm';
                parts.push(pos);
            }
            if (s.status) parts.push('Status: ' + escapeHtml(s.status));
            if (s.self_id) parts.push('"' + escapeHtml(s.self_id) + '"');
            if (s.operator_latitude !== undefined && s.operator_longitude !== undefined) {
                let op = 'Operator @ ' + s.operator_latitude + ', ' + s.operator_longitude;
                if (s.operator_altitude_m !== undefined) op += ' @ ' + s.operator_altitude_m + 'm';
                if (s.operator_location) op += ' (' + escapeHtml(s.operator_location) + ')';
                parts.push(op);
            }
            if (s.eu_category || s.eu_class) parts.push('EU ' + escapeHtml([s.eu_category, s.eu_class].filter(Boolean).join(' ')));
            if (s.operator_id) parts.push('Operator ID ' + escapeHtml(s.operator_id));
            if (s.auth_type) parts.push('Auth: ' + escapeHtml(s.auth_type) + ' (page ' + escapeHtml(s.auth_page) + (s.auth_last_page !== undefined ? '/' + escapeHtml(s.auth_last_page) : '') + ')' + (s.auth_time ? ' ' + new Date(s.auth_time).toLocaleString() : '') + ', not verified');
            if (!parts.length) return '';
            return '<div class="detail-item full"><div class="detail-label">Drone Remote ID (live)</div><div class="detail-value" style="font-size:0.8rem;">' + parts.join(' · ') + '</div></div>';
        }

        // Sub-GHz (rtl_433) sensor readings -- TPMS, weather stations, etc.
        // Unlike drone_state above there's no fixed schema (rtl_433 has
        // 200+ protocols, each with its own fields), so this formats
        // whatever numeric/boolean fields showed up generically rather
        // than naming each one -- still readable, since field names are
        // already things like temperature_C or battery_ok.
        function rfStateHtml(d) {
            if (!d.rf_state || !d.rf_state_at) return '';
            const ageMs = Date.now() - new Date(d.rf_state_at).getTime();
            if (ageMs > 30 * 60 * 1000) return '';
            const unitFor = k => {
                if (/_C$/.test(k)) return '°C';
                if (/_F$/.test(k)) return '°F';
                if (/_hPa$/.test(k)) return ' hPa';
                if (/_kPa$/.test(k)) return ' kPa';
                if (/_km_h$/.test(k)) return ' km/h';
                if (/_mm$/.test(k)) return ' mm';
                if (/_mph$/.test(k)) return ' mph';
                if (/_V$/.test(k)) return ' V';
                if (/_m_s$/.test(k)) return ' m/s';
                if (/_m$/.test(k)) return ' m';
                if (/_deg$/.test(k)) return '°';
                if (k === 'humidity') return '%';
                return '';
            };
            const nameFor = k => k.replace(/_(ok|C|F|hPa|kPa|km_h|mm|mph|V|m_s|m|deg|s|dB|dBm|Hz|kHz|MHz|W|kWh|lux|in|inHg|ms)$/, '').replace(/_/g, ' ')
                .replace(/\\b\\w/g, c => c.toUpperCase());
            const parts = [];
            for (const [k, v] of Object.entries(d.rf_state)) {
                if (v === null || v === undefined || typeof v === 'object') continue;
                let val = v;
                if (k.endsWith('_ok')) val = v ? 'OK' : 'LOW';
                else if (typeof v === 'boolean') val = v ? 'yes' : 'no';
                parts.push(escapeHtml(nameFor(k)) + ': ' + escapeHtml(String(val)) + unitFor(k));
            }
            if (!parts.length) return '';
            return '<div class="detail-item full"><div class="detail-label">' + (d.bt_type === 'wifi' ? 'Wi-Fi (live)' : 'Sub-GHz reading (live)') + '</div><div class="detail-value" style="font-size:0.8rem;">' + parts.join(' · ') + '</div></div>';
        }

        // DULT (Detecting Unwanted Location Trackers) -- network_id is a
        // raw registered number (the IETF spec doesn't publish the id->name
        // table), near_owner is the accessory's own live self-assessment.
        // Flock/Axon/Raven radio clues graded low/medium/high by how specific
        // and corroborated they are (classifier.surveillance_evidence). Not a
        // probability: names can be spoofed and an OUI only names the radio.
        // Several fixed-address units from the same maker numbered in a row
        // (db.get_address_run): likely one batch, e.g. one installer's cameras.
        function addressRunHtml(d) {
            const r = d.address_run;
            if (!r || !r.units) return '';
            return '<div class="detail-item full"><div class="detail-label">Rollout clue</div><div class="detail-value" style="font-size:0.8rem;">'
                + r.units + ' units with near-consecutive addresses (' + escapeHtml(r.first) + ' \u2013 ' + escapeHtml(r.last)
                + '), seen in the last ' + r.days + ' days. Usually one batch: one installer, fleet or building.</div></div>';
        }

        function surveillanceHtml(d) {
            const s = d.surveillance;
            if (!s) return '';
            const color = s.level === 'high' ? 'var(--accent-red, #f85149)'
                : s.level === 'medium' ? 'var(--accent-orange, #d29922)' : 'var(--text-secondary, #8b949e)';
            return '<div class="detail-item full"><div class="detail-label">Surveillance clues</div><div class="detail-value" style="font-size:0.8rem;">'
                + escapeHtml(s.vendor) + ' · <span style="color: ' + color + ';">' + escapeHtml(s.level) + '</span> · '
                + s.evidence.map(escapeHtml).join(' + ') + '</div></div>';
        }

        function dultStateHtml(d) {
            if (!d.dult_state || !d.dult_state_at) return '';
            const ageMs = Date.now() - new Date(d.dult_state_at).getTime();
            if (ageMs > 30 * 60 * 1000) return '';
            const s = d.dult_state;
            const status = s.near_owner
                ? '<span style="color: var(--accent-green, #3fb950);">near owner</span>'
                : '<span style="color: var(--accent-red, #f85149);">separated</span>';
            return '<div class="detail-item full"><div class="detail-label">DULT tracker (live)</div><div class="detail-value" style="font-size:0.8rem;">' + status + ' · network ID ' + escapeHtml(s.network_id) + '</div></div>';
        }

        // Open advertisement formats decoded server-side (advdecode.py):
        // each block is a title plus label/value rows, and an optional chip.
        function advStateHtml(d) {
            if (!Array.isArray(d.adv_state) || !d.adv_state_at) return '';
            const ageMs = Date.now() - new Date(d.adv_state_at).getTime();
            if (ageMs > 30 * 60 * 1000) return '';
            return d.adv_state.map(b => {
                if (!b || !Array.isArray(b.rows)) return '';
                const chip = b.chip ? '<span style="color: ' + (b.alert ? 'var(--accent-red, #f85149)' : 'var(--accent-green, #3fb950)') + ';">' + escapeHtml(b.chip) + '</span> · ' : '';
                const rows = b.rows.map(r => escapeHtml(String(r[0])) + ': ' + escapeHtml(String(r[1]))).join(' · ');
                return '<div class="detail-item full"><div class="detail-label">' + escapeHtml(b.title || 'Advertisement') + ' (live)</div><div class="detail-value" style="font-size:0.8rem;">' + chip + rows + '</div></div>';
            }).join('');
        }

        function showNewCategory() {
            document.getElementById('new-cat-link').hidden = true;
            const input = document.getElementById('new-category-name');
            input.hidden = false;
            input.focus();
        }

        function hideNewCategory() {
            const input = document.getElementById('new-category-name');
            if (!input || input.hidden) return;
            input.hidden = true;
            input.value = '';
            document.getElementById('new-cat-link').hidden = false;
        }

        function newCategoryKey(ev) {
            if (ev.key === 'Enter') { ev.preventDefault(); createCategory(); }
            else if (ev.key === 'Escape') { hideNewCategory(); }
        }

        async function createCategory() {
            const input = document.getElementById('new-category-name');
            const name = (input.value || '').trim();
            if (!name) return;
            try {
                await fetch('/api/groups', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, color: '#3b82f6', icon: '📁' }),
                });
                input.value = '';
                hideNewCategory();
                await loadCategories();
            } catch (e) {
                console.error('Failed to create category:', e);
            }
        }

        async function deleteCategory(groupId) {
            if (!confirm('Delete this category? Devices in it revert to Unknown; subcategories are promoted to top-level.')) return;
            try {
                await fetch('/api/groups/' + groupId, { method: 'DELETE' });
                await loadCategories();
            } catch (e) {
                console.error('Failed to delete category:', e);
            }
        }

        let draggedCategoryId = null;
        let draggedDeviceMac = null;

        // While something is being dragged, the category tree and the device
        // list must not be redrawn: replacing the dragged row or the folder
        // under the pointer cancels the drop (the live refreshes do that every
        // few seconds). Redraws wait until the drag ends.
        var dragInProgress = false;
        var redrawAfterDrag = { tree: false, devices: false };
        document.addEventListener('dragstart', () => { dragInProgress = true; });
        document.addEventListener('dragend', () => {
            dragInProgress = false;
            if (redrawAfterDrag.tree) { redrawAfterDrag.tree = false; renderCategoryTree(); }
            if (redrawAfterDrag.devices) { redrawAfterDrag.devices = false; renderDevices(); }
        });

        function onCategoryDragStart(event, groupId) {
            draggedCategoryId = groupId;
            draggedDeviceMac = null;
            event.dataTransfer.effectAllowed = 'move';
        }

        function onDeviceDragStart(event, mac) {
            draggedDeviceMac = mac;
            draggedCategoryId = null;
            event.dataTransfer.effectAllowed = 'move';
        }

        function onCategoryDragOver(event) {
            event.preventDefault();
            event.currentTarget.classList.add('category-drop-target');
        }

        function onCategoryDragLeave(event) {
            event.currentTarget.classList.remove('category-drop-target');
        }

        async function onCategoryDrop(event, targetGroupId) {
            event.preventDefault();
            event.stopPropagation();
            event.currentTarget.classList.remove('category-drop-target');

            if (draggedDeviceMac !== null) {
                const mac = draggedDeviceMac;
                draggedDeviceMac = null;
                try {
                    await fetch('/api/device/' + encodeURIComponent(mac) + '/group', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: targetGroupId }),
                    });
                    await refreshDevices();
                } catch (e) {
                    console.error('Failed to assign device to category:', e);
                }
                return;
            }

            if (draggedCategoryId === null || draggedCategoryId === targetGroupId) return;
            try {
                const res = await fetch('/api/groups/' + draggedCategoryId + '/reparent', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ parent_id: targetGroupId }),
                });
                if (!res.ok) {
                    const err = await res.json();
                    alert(err.error || 'Could not nest that category there');
                }
                draggedCategoryId = null;
                await loadCategories();
            } catch (e) {
                console.error('Failed to reparent category:', e);
            }
        }

        function updateFilterCounts(serverCounts = null) {
            const counts = serverCounts || { all: 0, watched: 0, phone: 0, laptop: 0, audio: 0, smart: 0, unknown: 0 };
            if (!serverCounts) {
                allDevices.forEach(d => {
                    counts.all++;
                    if (d.watched) counts.watched++;
                    if (d.device_type === 'phone') counts.phone++;
                    else if (d.device_type === 'laptop' || d.device_type === 'computer') counts.laptop++;
                    else if (d.device_type === 'audio' || d.device_type === 'speaker') counts.audio++;
                    else if (d.device_type === 'smart') counts.smart++;
                    else if (d.device_type === 'unknown') counts.unknown++;
                });
            }
            Object.keys(counts).forEach(k => {
                const el = document.getElementById('count-' + k);
                if (el) el.textContent = counts[k];
            });
        }

        // Date/time fields are plain text "dd.mm.yyyy hh:mm" (no calendar widget):
        // digits are typed, dots / space / colon are inserted automatically.
        function maskDateTime(el) {
            const d = el.value.replace(/\\D/g, '').slice(0, 12);
            let out = d.slice(0, 2);
            if (d.length > 2) out += '.' + d.slice(2, 4);
            if (d.length > 4) out += '.' + d.slice(4, 8);
            if (d.length > 8) out += ' ' + d.slice(8, 10);
            if (d.length > 10) out += ':' + d.slice(10, 12);
            el.value = out;
        }

        // "dd.mm.yyyy[ hh:mm]" -> "yyyy-mm-ddThh:mm"; '' when empty; null when invalid.
        function parseDateTimeText(text) {
            const t = (text || '').trim();
            if (!t) return '';
            const m = t.match(/^(\\d{2})\\.(\\d{2})\\.(\\d{4})(?: (\\d{2}):(\\d{2}))?$/);
            if (!m) return null;
            const [, dd, mm, yyyy, hh = '00', mi = '00'] = m;
            if (+mm < 1 || +mm > 12 || +dd < 1 || +dd > 31 || +hh > 23 || +mi > 59) return null;
            return yyyy + '-' + mm + '-' + dd + 'T' + hh + ':' + mi;
        }

        function formatDateTimeText(date) {
            const pad = n => String(n).padStart(2, '0');
            return pad(date.getDate()) + '.' + pad(date.getMonth() + 1) + '.' + date.getFullYear() +
                ' ' + pad(date.getHours()) + ':' + pad(date.getMinutes());
        }

        async function searchByDateRange() {
            const startInput = parseDateTimeText(document.getElementById('search-start').value);
            const endInput = parseDateTimeText(document.getElementById('search-end').value);
            if (startInput === null || endInput === null) {
                alert('Use the format dd.mm.yyyy hh:mm, for example 19.09.2026 14:30');
                return;
            }
            if (!startInput && !endInput) { clearDateFilters(); return; }
            try {
                let url = '/api/search?';
                if (startInput) url += 'start=' + encodeURIComponent(new Date(startInput).toISOString()) + '&';
                if (endInput) url += 'end=' + encodeURIComponent(new Date(endInput).toISOString());
                const response = await fetch(url);
                const data = await response.json();
                if (!response.ok) {
                    alert('Date query failed: ' + (data.error || response.status));
                    return;
                }
                dateFilteredDevices = data.devices || [];
                selectedMacs.clear();
                lastSelectedIndex = null;
                updatePaginationUI();
                renderDevices();
                if (dateFilteredDevices.length === 0) {
                    alert('No devices had a sighting in that date range.');
                }
            } catch (error) {
                console.error('Query error:', error);
                alert('Date query failed: ' + error.message);
            }
        }

        function clearSearchAll() {
            document.getElementById('search').value = '';
            clearDateFilters();
        }

        function clearDateFilters() {
            document.getElementById('search-start').value = '';
            document.getElementById('search-end').value = '';
            dateFilteredDevices = null;
            updatePaginationUI();
            refreshDevices();
        }

        function resetSort() {
            sortState = { ...defaultSortState };
            updateSortIndicators();
            if (dateFilteredDevices !== null) {
                renderDevices();
                return;
            }
            pagination.page = 1;
            refreshDevices();
        }

        function sortLongest() {
            sortState = {column: 'longest', direction: 'desc'};
            updateSortIndicators();
            if (dateFilteredDevices !== null) { renderDevices(); return; }
            pagination.page = 1;
            refreshDevices();
        }

        function setSort(column) {
            if (sortState.column === column) {
                sortState.direction = sortState.direction === 'asc' ? 'desc' : 'asc';
            } else {
                sortState.column = column;
                sortState.direction = 'asc';
            }
            updateSortIndicators();
            if (dateFilteredDevices !== null) {
                renderDevices();
                return;
            }
            pagination.page = 1;
            refreshDevices();
        }

        function updatePaginationUI() {
            const pageInfo = document.getElementById('page-info');
            const prevBtn = document.getElementById('prev-page-btn');
            const nextBtn = document.getElementById('next-page-btn');
            const pageNumbers = document.getElementById('page-numbers');
            const pageSizeSelect = document.getElementById('page-size-select');
            if (!pageInfo || !prevBtn || !nextBtn || !pageNumbers) return;
            if (pageSizeSelect) {
                pageSizeSelect.value = String(pagination.pageSize);
            }

            const paginationCenter = document.querySelector('.pagination-center');
            const paginationRight = document.querySelector('.pagination-right');

            if (dateFilteredDevices !== null) {
                pageInfo.textContent = 'Date range query — showing all ' + dateFilteredDevices.length + ' matching devices (no paging)';
                if (paginationCenter) paginationCenter.style.display = 'none';
                if (paginationRight) paginationRight.style.display = 'none';
                return;
            }

            if (paginationCenter) paginationCenter.style.display = '';
            if (paginationRight) paginationRight.style.display = '';
            pageInfo.textContent = 'Page ' + pagination.page + '/' + Math.max(1, pagination.totalPages);
            prevBtn.disabled = !pagination.hasPrev;
            nextBtn.disabled = !pagination.hasNext;
            if (pageSizeSelect) pageSizeSelect.disabled = false;
            renderPageNumbers(pageNumbers);
        }

        function getPageTokens(totalPages, currentPage) {
            if (totalPages <= 7) {
                return Array.from({ length: totalPages }, (_, i) => i + 1);
            }

            const tokens = [1];
            let start = Math.max(2, currentPage - 1);
            let end = Math.min(totalPages - 1, currentPage + 1);

            if (currentPage <= 3) {
                start = 2;
                end = 4;
            } else if (currentPage >= totalPages - 2) {
                start = totalPages - 3;
                end = totalPages - 1;
            }

            if (start > 2) tokens.push('…');
            for (let page = start; page <= end; page++) tokens.push(page);
            if (end < totalPages - 1) tokens.push('…');
            tokens.push(totalPages);

            return tokens;
        }

        function renderPageNumbers(container) {
            const totalPages = Math.max(1, pagination.totalPages);
            const currentPage = Math.min(Math.max(1, pagination.page), totalPages);
            const tokens = getPageTokens(totalPages, currentPage);

            container.innerHTML = tokens.map(token => {
                if (typeof token !== 'number') {
                    return '<span class="page-ellipsis">' + token + '</span>';
                }

                const activeClass = token === currentPage ? ' active' : '';
                return (
                    '<button class="btn page-number-btn' + activeClass + '"' +
                    ' onclick="goToPage(' + token + ')">' +
                    token +
                    '</button>'
                );
            }).join('');
        }

        function goToPage(page) {
            if (dateFilteredDevices !== null) return;
            const targetPage = Math.max(1, Math.min(page, pagination.totalPages));
            if (targetPage === pagination.page) return;
            pagination.page = targetPage;
            selectedMacs.clear();
            lastSelectedIndex = null;
            refreshDevices();
        }

        function changePage(delta) {
            if (dateFilteredDevices !== null) return;
            const nextPage = pagination.page + delta;
            goToPage(nextPage);
        }

        function changePageSize(value) {
            const nextPageSize = normalizePageSize(value);
            if (nextPageSize === pagination.pageSize) return;
            pagination.pageSize = nextPageSize;
            localStorage.setItem(PAGE_SIZE_STORAGE_KEY, String(nextPageSize));
            pagination.page = 1;
            selectedMacs.clear();
            lastSelectedIndex = null;

            if (dateFilteredDevices !== null) {
                updatePaginationUI();
                return;
            }
            refreshDevices();
        }

        function updateSortIndicators() {
            document.querySelectorAll('.device-table th.sortable').forEach(th => {
                const indicator = th.querySelector('.sort-indicator');
                if (!indicator) return;
                const isActive = th.dataset.sort === sortState.column;
                th.classList.toggle('active', isActive);
                if (!isActive) {
                    indicator.textContent = '';
                } else {
                    indicator.textContent = sortState.direction === 'asc' ? '▲' : '▼';
                }
            });
        }

        function getSortValue(device, column) {
            switch (column) {
                case 'class':
                    return (device.type_label || device.device_type || '').toLowerCase();
                case 'mac':
                    return (device.mac || '').toLowerCase();
                case 'vendor':
                    return (device.vendor || '').toLowerCase();
                case 'identifier':
                    return (device.friendly_name || '').toLowerCase();
                case 'sightings':
                    return Number.isFinite(device.total_sightings) ? device.total_sightings : -1;
                case 'longest':
                    return (device.first_seen && device.last_seen)
                        ? new Date(device.last_seen).getTime() - new Date(device.first_seen).getTime() : -1;
                case 'rssi':
                    return Number.isFinite(device.last_rssi) ? device.last_rssi : null;
                case 'last_seen':
                    // Raw timestamp (ms since epoch) so normal asc/desc sorting is
                    // intuitive: desc = highest timestamp = most recent first.
                    // Undated devices sort as the oldest possible value.
                    return device.last_seen ? new Date(device.last_seen).getTime() : Number.NEGATIVE_INFINITY;
                case 'group':
                    return (device.group_name || '').toLowerCase();
                default:
                    return '';
            }
        }

        function applySort(devices) {
            const sorted = [...devices];
            const direction = sortState.direction === 'asc' ? 1 : -1;
            sorted.sort((a, b) => {
                const aVal = getSortValue(a, sortState.column);
                const bVal = getSortValue(b, sortState.column);
                if (aVal === null && bVal === null) return 0;
                if (aVal === null) return 1;
                if (bVal === null) return -1;
                if (aVal < bVal) return -1 * direction;
                if (aVal > bVal) return 1 * direction;
                return 0;
            });
            return sorted;
        }

        function updateSelectionUI() {
            const selectedCount = selectedMacs.size;
            const summary = document.getElementById('selected-count');
            if (summary) {
                if (selectedCount > 0) {
                    summary.style.display = 'inline';
                    summary.textContent = '· ' + selectedCount + ' selected';
                } else {
                    summary.style.display = 'none';
                    summary.textContent = '';
                }
            }

            updateSelectAllCheckbox();
            updateBulkActionState();
        }

        function updateSelectAllCheckbox() {
            const checkbox = document.getElementById('select-all-checkbox');
            if (!checkbox) return;
            if (!currentVisibleDevices || currentVisibleDevices.length === 0) {
                checkbox.checked = false;
                checkbox.indeterminate = false;
                checkbox.disabled = true;
                return;
            }
            checkbox.disabled = false;
            const selectedVisibleCount = currentVisibleDevices.filter(d => selectedMacs.has(d.mac)).length;
            checkbox.checked = selectedVisibleCount > 0 && selectedVisibleCount === currentVisibleDevices.length;
            checkbox.indeterminate = selectedVisibleCount > 0 && selectedVisibleCount < currentVisibleDevices.length;
        }

        function updateBulkActionState() {
            const hasSelection = selectedMacs.size > 0;
            const bulkGroupSelect = document.getElementById('bulk-group-select');
            const bulkGroupApply = document.getElementById('bulk-group-apply');
            const bulkWatchSelect = document.getElementById('bulk-watch-select');
            const bulkWatchApply = document.getElementById('bulk-watch-apply');
            const clearBtn = document.getElementById('clear-selection-btn');

            if (bulkGroupSelect) bulkGroupSelect.disabled = !hasSelection;
            if (bulkGroupApply) bulkGroupApply.disabled = !hasSelection;
            if (bulkWatchSelect) bulkWatchSelect.disabled = !hasSelection;
            if (bulkWatchApply) bulkWatchApply.disabled = !hasSelection;
            if (clearBtn) clearBtn.disabled = !hasSelection;
        }

        function clearSelection() {
            selectedMacs.clear();
            lastSelectedIndex = null;
            renderDevices();
        }

        function toggleSelectAllVisible() {
            if (!currentVisibleDevices || currentVisibleDevices.length === 0) return;
            const allSelected = currentVisibleDevices.every(d => selectedMacs.has(d.mac));
            if (allSelected) {
                currentVisibleDevices.forEach(d => selectedMacs.delete(d.mac));
            } else {
                currentVisibleDevices.forEach(d => selectedMacs.add(d.mac));
            }
            renderDevices();
        }

        function toggleRowCheckbox(event, mac, index) {
            event.stopPropagation();
            if (event.target.checked) {
                selectedMacs.add(mac);
            } else {
                selectedMacs.delete(mac);
            }
            lastSelectedIndex = index;
            renderDevices();
        }

        function handleRowClick(event, mac, index) {
            if (event.target && event.target.closest('input.row-select-checkbox')) return;
            const isCtrl = event.ctrlKey || event.metaKey;
            const isShift = event.shiftKey;

            if (isShift && lastSelectedIndex !== null && currentVisibleDevices.length > 0) {
                const start = Math.max(0, Math.min(lastSelectedIndex, index));
                const end = Math.min(currentVisibleDevices.length - 1, Math.max(lastSelectedIndex, index));
                if (!isCtrl) selectedMacs.clear();
                for (let i = start; i <= end; i++) {
                    selectedMacs.add(currentVisibleDevices[i].mac);
                }
            } else if (isCtrl) {
                if (selectedMacs.has(mac)) {
                    selectedMacs.delete(mac);
                } else {
                    selectedMacs.add(mac);
                }
            } else {
                if (selectedMacs.has(mac)) {
                    selectedMacs.delete(mac);
                } else {
                    selectedMacs.clear();
                    selectedMacs.add(mac);
                }
            }

            lastSelectedIndex = index;
            // Delay renderDevices so the dblclick event can fire on the original
            // <tr> element before innerHTML replaces it. Without this delay,
            // the first click destroys the row and dblclick never fires.
            if (rowClickTimer) clearTimeout(rowClickTimer);
            rowClickTimer = setTimeout(() => { rowClickTimer = null; renderDevices(); }, 250);
        }

        function getContrastColor(hexColor) {
            if (!hexColor) return 'var(--text-primary)';
            // Remove # if present
            const hex = hexColor.replace('#', '');
            // Parse RGB values
            const r = parseInt(hex.substr(0, 2), 16);
            const g = parseInt(hex.substr(2, 2), 16);
            const b = parseInt(hex.substr(4, 2), 16);
            // Calculate relative luminance
            const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
            // Return black for light backgrounds, white for dark
            return luminance > 0.5 ? '#000000' : '#ffffff';
        }

        function renderDevices() {
            if (dragInProgress) { redrawAfterDrag.devices = true; return; }
            const tbody = document.getElementById('device-list');
            const sourceDevices = dateFilteredDevices !== null ? dateFilteredDevices : allDevices;
            // Devices with no recent RSSI reading are never hidden by the
            // threshold -- the slider filters by signal strength, not by
            // whether we happen to have a fresh reading.
            let visibleDevices = sourceDevices.filter(d =>
                (d.last_rssi == null || d.last_rssi >= rssiThreshold) &&
                (d.total_sightings == null || d.total_sightings >= sightingsThreshold)
            );

            if (dateFilteredDevices !== null) {
                const searchTerm = document.getElementById('search').value.toLowerCase();
                visibleDevices = sourceDevices.filter(d => {
                    if (currentFilter === 'watched') {
                        if (!d.watched) return false;
                    } else if (currentFilter === 'laptop') {
                        if (d.device_type !== 'laptop' && d.device_type !== 'computer') return false;
                    } else if (currentFilter !== 'all' && d.device_type !== currentFilter) {
                        return false;
                    }
                    if (searchTerm) {
                        const searchable = [d.mac, d.vendor, d.friendly_name].join(' ').toLowerCase();
                        if (!searchable.includes(searchTerm)) return false;
                    }
                    return true;
                });
                visibleDevices = applySort(visibleDevices);
            }

            currentVisibleDevices = visibleDevices;

            if (visibleDevices.length === 0) {
                tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; padding: 2rem; color: var(--text-muted);">No targets match criteria</td></tr>';
                updateSelectionUI();
                return;
            }

            tbody.innerHTML = visibleDevices.map((d, index) => {
                const typeClass = getTypeClass(d.device_type);
                const { text: lastSeen, tooltip: lastSeenTooltip } = formatLastSeen(d.last_seen);
                const isRecent = isRecentlySeen(d.last_seen);
                const watchedStar = d.watched ? '<span class="watched-star">★</span>' : '';
                const isSelected = selectedMacs.has(d.mac);
                const rowClass = isSelected ? 'selected' : '';
                const checkedAttr = isSelected ? 'checked' : '';

                // Build group pill HTML -- clickable, jumps into that
                // category's list view (same as clicking it in the sidebar).
                // Category as quiet text with its path ("Naboer › IoT"),
                // clickable into that category's list.
                let groupHtml = '';
                if (d.group_name) {
                    groupHtml = '<span class="grp" onclick="event.stopPropagation(); selectCategory(' + d.group_id + ');" title="View this category">' + obfuscateName(d.group_path || d.group_name) + '</span>';
                }

                if (compactView) {
                    // Compact: Type, Name/MAC, Sightings, Last Seen, Group
                    const rawDisplayName = d.friendly_name || d.vendor || d.mac;
                    let displayName = d.friendly_name ? obfuscateName(rawDisplayName) : (d.vendor ? rawDisplayName : obfuscateMAC(rawDisplayName));
                    if (d.identity_mac_count > 1) {
                        displayName += ' <span class="identity-badge" title="' + d.identity_mac_count + ' MAC addresses clustered as one device (rotation)' + (d.identity_link_method ? ' · linked by ' + d.identity_link_method : '') + '">×' + d.identity_mac_count + '</span>';
                    }
                    // Truncate long macOS UUID addresses in compact view
                    if (!d.friendly_name && !d.vendor && isMacOSUUID(d.mac)) {
                        displayName = displayName.substring(0, 13) + '...';
                    }
                    return '<tr class="' + rowClass + '" draggable="true" ondragstart="onDeviceDragStart(event, \\'' + d.mac + '\\')" onclick="handleRowClick(event, \\'' + d.mac + '\\', ' + index + ')" ondblclick="showDevice(\\'' + d.mac + '\\')" style="height: auto;">' +
                        '<td class="select-col"><input type="checkbox" class="row-select-checkbox" ' + checkedAttr + ' onclick="toggleRowCheckbox(event, \\'' + d.mac + '\\', ' + index + ')"></td>' +
                        '<td style="padding: 0.4rem 0.5rem;"><span class="cls" style="--cc:' + typeColor(d.device_type) + '">' + watchedStar + '<span class="cls-name">' + escapeHtml(d.type_label || '') + '</span>' + confidenceDot(d.confidence) + '</span></td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;">' + groupHtml + '</td>' +
                        '<td colspan="3" style="padding: 0.4rem 0.5rem; font-size: 0.75rem;">' + displayName + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;">' + (d.last_rssi != null ? d.last_rssi + ' dBm' : '—') + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;">' + d.total_sightings + '</td>' +
                        '<td style="padding: 0.4rem 0.5rem; font-size: 0.7rem;" class="' + (isRecent ? 'recent' : '') + '" title="Last seen: ' + lastSeenTooltip + (d.first_seen ? ' \\u2022 First seen: ' + new Date(d.first_seen).toLocaleString() : '') + '">' + lastSeen + '</td>' +
                        '</tr>';
                }

                return '<tr class="' + rowClass + '" draggable="true" ondragstart="onDeviceDragStart(event, \\'' + d.mac + '\\')" onclick="handleRowClick(event, \\'' + d.mac + '\\', ' + index + ')" ondblclick="showDevice(\\'' + d.mac + '\\')">' +
                    '<td class="select-col"><input type="checkbox" class="row-select-checkbox" ' + checkedAttr + ' onclick="toggleRowCheckbox(event, \\'' + d.mac + '\\', ' + index + ')"></td>' +
                    '<td><span class="cls" style="--cc:' + typeColor(d.device_type) + '">' + watchedStar + '<span class="cls-name">' + escapeHtml(d.type_label || '') + '</span>' + confidenceDot(d.confidence) + '</span></td>' +
                    '<td class="group-name">' + groupHtml + '</td>' +
                    '<td class="device-name">' + (d.friendly_name ? obfuscateName(d.friendly_name) : '') +
                    (d.live_chip ? ' <span class="live-chip" style="font-size:0.7rem; padding:0 0.35rem; border-radius:4px; border:1px solid ' + (d.live_chip.alert ? 'var(--accent-red, #f85149)' : 'var(--border-color, #30363d)') + '; color: ' + (d.live_chip.alert ? 'var(--accent-red, #f85149)' : 'var(--text-secondary, #8b949e)') + ';">' + escapeHtml(d.live_chip.text) + '</span>' : '') +
                    (d.identity_mac_count > 1 ? ' <span class="identity-badge" title="' + d.identity_mac_count + ' MAC addresses clustered as one device (rotation)' + (d.identity_link_method ? ' · linked by ' + d.identity_link_method : '') + '">×' + d.identity_mac_count + '</span>' : '') +
                    '</td>' +
                    '<td class="mac-addr" title="' + d.mac + '">' + (isMacOSUUID(d.mac) ? obfuscateMAC(d.mac).substring(0, 13) + '...' : obfuscateMAC(d.mac)) +
                    (d.name_conflict_at ? ' <span class="name-conflict-badge" style="color: var(--accent-red, #dc2626);" title="Possible spoofing: this MAC previously advertised a different name (now: ' + escapeHtml(d.name_conflict_name || '') + ')">⚠</span>' : '') +
                    '</td>' +
                    '<td class="vendor-name">' + (d.vendor ? obfuscateName(d.vendor) : '') + '</td>' +
                    '<td class="rssi-value">' + (d.last_rssi != null ? d.last_rssi + ' dBm' : '—') + '</td>' +
                    '<td class="sighting-count">' + d.total_sightings + '</td>' +
                    '<td class="last-seen ' + (isRecent ? 'recent' : '') + '" title="Last seen: ' + lastSeenTooltip + (d.first_seen ? ' \\u2022 First seen: ' + new Date(d.first_seen).toLocaleString() : '') + '">' + lastSeen + '</td>' +
                    '</tr>';
            }).join('');
            updateSelectionUI();
        }

        // Confidence as a small square next to the class: green high, amber
        // medium, red low. Nothing for a class set by hand or not graded.
        // Fixed colours: the themes repaint their accents (B/W, pink "green").
        const CONF_COLORS = { high: '#3fb950', medium: '#e3b341', low: '#f85149' };
        function confidenceDot(c) {
            if (!CONF_COLORS[c]) return '';
            const label = { high: 'High', medium: 'Medium', low: 'Low' }[c];
            return '<span class="conf-dot" title="Confidence: ' + label + ' (details on the device)" style="display:inline-block; width:6px; height:6px; margin-left:7px; vertical-align:middle; background:' + CONF_COLORS[c] + ';"></span>';
        }

        // One colour per class, for the thin line before the class name.
        const TYPE_COLORS = { phone: '#60a5fa', tablet: '#60a5fa', laptop: '#2dd4bf', computer: '#2dd4bf', audio: '#c084fc', speaker: '#c084fc',
            watch: '#4ade80', wearable: '#4ade80', health: '#fb7185', smart: '#fbbf24', tv: '#f472b6', vehicle: '#facc15', tracker: '#22d3ee',
            flipper: '#ff7a45', drone: '#ef4444', camera: '#f87171', attack: '#ef4444', skimmer: '#f97316', glasses: '#a78bfa', mesh: '#34d399',
            radio: '#fb923c', network: '#94a3b8', printer: '#a3a3a3', beacon: '#38bdf8', lock: '#eab308', meter: '#84cc16', gaming: '#818cf8' };
        function typeColor(type) { return TYPE_COLORS[type] || '#6b7280'; }

        function getTypeClass(type) {
            const classes = { phone: 'type-phone', laptop: 'type-laptop', computer: 'type-laptop', tablet: 'type-phone', smart: 'type-smart', audio: 'type-audio', speaker: 'type-audio', watch: 'type-watch', wearable: 'type-watch', tv: 'type-tv', vehicle: 'type-vehicle' };
            return classes[type] || 'type-unknown';
        }

        function formatLastSeen(isoString) {
            if (!isoString) return { text: '—', tooltip: '' };
            const date = new Date(isoString);
            const now = new Date();
            const tooltip = date.toLocaleString();
            const diffMins = Math.floor((now - date) / 60000);
            let text;
            if (diffMins < 1) text = 'NOW';
            else if (diffMins < 60) text = diffMins + 'm ago';
            else if (diffMins < 1440) {
                const h = Math.floor(diffMins / 60);
                const m = diffMins % 60;
                text = m > 0 ? h + 'h ' + m + 'm ago' : h + 'h ago';
            } else {
                const diffDays = Math.floor(diffMins / 1440);
                if (diffDays === 1) text = 'Yesterday ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                else if (diffDays < 7) text = diffDays + 'd ago';
                else text = date.toLocaleDateString();
            }
            return { text, tooltip };
        }

        function isRecentlySeen(isoString) {
            if (!isoString) return false;
            return (new Date() - new Date(isoString)) < 600000;
        }

        async function showDevice(mac) {
            // Cancel any pending single-click re-render so it doesn't
            // disrupt the modal that the double-click is about to open.
            if (rowClickTimer) { clearTimeout(rowClickTimer); rowClickTimer = null; }
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac));
                const data = await response.json();
                renderModal(data);
                document.getElementById('device-modal').classList.add('active');
            } catch (error) { console.error('Error:', error); }
        }

        let currentDeviceMac = null;
        let liveSignalPollTimer = null;

        function renderModal(data) {
            const d = data.device;
            currentDeviceMac = d.mac;
            const content = document.getElementById('modal-content');

            const proximityColors = { immediate: '#16a34a', near: '#d97706', far: '#ea580c', remote: '#dc2626', unknown: '#555' };
            const proximityZone = data.proximity_zone || 'unknown';
            const proximityColor = proximityColors[proximityZone] || '#555';

            const watchBtn = document.getElementById('watch-btn');
            if (watchBtn) {
                watchBtn.textContent = d.watched ? '★ Watching' : '☆ Watch';
                watchBtn.className = d.watched ? 'btn btn-watch active' : 'btn btn-watch';
            }
            setMuteBtn(d.notify_arrive === 'off');
            const scanBtn = document.getElementById('scan-unit-btn');
            if (scanBtn) { scanBtn.disabled = false; scanBtn.textContent = 'Scan Unit'; }

            content.innerHTML = '<div class="live-panel" id="live-panel">' +
                '<div class="live-head"><span class="live-off" id="live-state">Live</span><span id="live-radio">listening</span><span id="live-rate">0/s</span><span id="live-npaths"></span><span class="live-word" id="live-word"></span><span class="live-dbm" id="live-dbm">— dBm</span></div>' +
                '<div class="live-top">' +
                '<div class="live-tile"><div class="k">NOW</div><div class="v" id="live-now">—</div></div>' +
                '<div class="live-tile floor"><div class="k">FLOOR</div><div class="v" id="live-floor">—</div></div>' +
                '<div class="live-tile peak"><div class="k">PEAK</div><div class="v" id="live-peak">—</div></div>' +
                '<div class="live-tile spread"><div class="k">SPREAD</div><div class="v" id="live-spread">—</div></div>' +
                '</div>' +
                '<div class="live-win"><div class="live-win-title" id="live-win-title">SIGNAL  60 s</div><div class="live-trace" id="live-trace"></div></div>' +
                '<div class="live-paths" id="live-paths" style="margin-top: 0.55rem;"></div>' +
                '</div>' +
                // 2.0: the two signal charts sit right under the Live panel.
                '<div class="heatmap-cols signal-cols">' +
                '<div class="heatmap-col">' +
                '<div class="heatmap-section" id="live-signal-section">' +
                '<div class="heatmap-title">Live Signal</div>' +
                '<div class="rssi-chart" id="live-signal-chart" style="height: 120px;"></div>' +
                '<div style="display: flex; justify-content: space-between; align-items: baseline; font-size: 0.8rem; color: var(--text-muted); margin-top: 0.25rem;">' +
                '<span style="display: flex; align-items: baseline; gap: 0.3rem;"><span id="live-signal-rssi" style="font-weight: 400; color: var(--text-primary);">—</span><span id="live-signal-trend" style="font-family: monospace; font-weight: 700;"></span><span id="live-signal-avg">avg —</span></span>' +
                '<span id="live-signal-footer">first — · last —</span>' +
                '</div>' +
                '<div style="margin-top: 0.35rem;">' +
                '<div style="display: flex; justify-content: space-between; font-size: 0.65rem; color: var(--text-muted); margin-bottom: 0.15rem;">' +
                '<span>Presence (last 15 min)</span><span id="live-signal-presence-pct">0%</span>' +
                '</div>' +
                '<div id="live-signal-presence-track" style="height: 10px;"></div>' +
                '</div></div>' +
                '</div>' +
                '<div class="heatmap-col">' +
                '<div class="heatmap-section" id="rssi-section">' +
                '<div class="heatmap-title">Signal History (7d)</div>' +
                '<div class="rssi-chart" id="rssi-chart" style="height: 120px;"><div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding-top: 1.5rem;">Loading...</div></div>' +
                '</div>' +
                '</div>' +
                '</div>' +
                // 2.0: this device's day, last 30 days (ring drawn by /ui2.js).
                '<div class="dd-day ui2-big" data-mac="' + escapeHtml(d.mac) + '"></div>' +
                '<div class="detail-grid">' +
                '<div class="detail-item"><div class="detail-label">Address</div><div class="detail-value mono" style="font-size:' + (isMacOSUUID(d.mac) ? '0.65rem' : '0.85rem') + '; word-break: break-all;">' + obfuscateMAC(d.mac) + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Identifier' + (d.identity_mac_count > 1 ? ' <span class="identity-badge" title="' + d.identity_mac_count + ' MAC addresses clustered as one device (rotation)' + (d.identity_link_method ? ' · linked by ' + d.identity_link_method : '') + '">×' + d.identity_mac_count + '</span>' : '') + '</div><input class="form-input" id="device-identifier" value="' + escapeHtml(d.friendly_name || '') + '" placeholder="No identifier -- set manually" style="font-size: 0.85rem;" onchange="setDeviceName(\\'' + d.mac + '\\', this.value)"></div>' +
                (d.name_conflict_at ? '<div class="detail-item full" style="border-color: var(--accent-red, #dc2626);"><div class="detail-label" style="color: var(--accent-red, #dc2626);">⚠ Possible Spoofing</div><div class="detail-value">This MAC previously advertised a different name. Now seen as: "' + escapeHtml(d.name_conflict_name || '') + '" (at ' + new Date(d.name_conflict_at).toLocaleString() + ')</div></div>' : '') +
                '<div class="detail-item"><div class="detail-label">Type</div><select class="form-input" id="device-type" onchange="setDeviceType(\\'' + d.mac + '\\', this.value)" style="font-size: 0.8rem;"></select></div>' +
                '<div class="detail-item"><div class="detail-label">Confidence</div><div class="detail-value">' + confidenceSelect(d) + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Vendor OUI</div><input class="form-input" id="device-vendor" value="' + escapeHtml(d.vendor || '') + '" placeholder="Unknown -- set manually" style="font-size: 0.85rem;" onchange="setDeviceVendor(\\'' + d.mac + '\\', this.value)"></div>' +
                '<div class="detail-item"><div class="detail-label">Proximity</div><div class="detail-value" style="color: ' + proximityColor + '; ">' + proximityZone + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Sightings</div><div class="detail-value highlight">' + d.total_sightings + '</div></div>' +
                appleActivityHtml(d) +
                samsungStatusHtml(d) +
                fastpairBatteryHtml(d) +
                droneStateHtml(d) +
                rfStateHtml(d) +
                dultStateHtml(d) +
                advStateHtml(d) +
                surveillanceHtml(d) +
                addressRunHtml(d) +
                '<div class="detail-item full" id="ears-heard-item" hidden><div class="detail-label">Heard by</div><div class="detail-value" id="ears-heard" style="font-size:0.8rem;"></div></div>' +
                '<div class="detail-item"' + (d.identity_mac_count > 1 && d.identity_first_seen ? ' title="Earliest sighting across all ' + d.identity_mac_count + ' rotated addresses clustered under this identity"' : '') + '><div class="detail-label">First seen</div><div class="detail-value mono">' + (d.identity_mac_count > 1 && d.identity_first_seen ? new Date(d.identity_first_seen).toLocaleString() : (d.first_seen ? new Date(d.first_seen).toLocaleString() : '—')) + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Last seen</div><div class="detail-value mono">' + (d.last_seen ? new Date(d.last_seen).toLocaleString() : '—') + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">Activity Pattern</div><div class="detail-value">' + (data.pattern || 'Insufficient data') + '</div></div>' +
                '<div class="detail-item"><div class="detail-label">BLE Services</div><div class="detail-value mono" style="font-size:0.75rem;">' + (data.uuid_names && data.uuid_names.length > 0 ? data.uuid_names.join(', ') : '—') + '</div></div>' +
                rawAdvHtml(d) +
                '<div class="detail-item full"><div class="detail-label">Assign to Group</div><select class="form-input" id="device-group" onchange="setDeviceGroup(\\'' + d.mac + '\\', this.value)" style="font-size: 0.8rem;"><option value="">No group</option></select></div>' +
                '<div class="detail-item full"><div class="detail-label">Notes</div><textarea class="form-input" id="device-notes" rows="3" style="font-size: 0.8rem; resize: vertical; display: block; width: 100%; box-sizing: border-box;" placeholder="Add notes...">' + (d.notes || '') + '</textarea><div style="display: flex; align-items: center; gap: 0.6rem; margin-top: 0.35rem;"><button class="btn" style="padding: 0.3rem 0.6rem;" onclick="saveNotes(\\'' + d.mac + '\\')">Save Notes</button><span id="notes-msg" style="display: none; padding: 0.25rem 0.6rem; border-radius: 6px; font-size: 0.75rem; background: rgba(63, 185, 80, 0.15); color: #3fb950;"></span></div></div>' +
                '</div>' +
                '<div class="heatmap-section" id="scan-unit-section" hidden>' +
                '<div class="heatmap-title">Scan Unit Result</div>' +
                '<div id="scan-unit-result" style="font-size: 0.75rem; font-family: monospace; white-space: pre-wrap; word-break: break-all; max-height: 300px; overflow-y: auto;"></div>' +
                '</div>' +
                '<div class="heatmap-cols">' +
                '<div class="heatmap-col">' +
                '<div class="heatmap-section" style="order:3;">' +
                '<div class="heatmap-title">Time Nearby (30d)</div>' +
                '<div id="dwell-stats" class="heatmap" style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.5rem;"><div style="color: var(--text-muted);">Loading...</div></div>' +
                '</div>' +
                '<div class="heatmap-section" style="order:5;">' +
                '<div class="heatmap-title">Hourly Activity (30d)</div>' +
                '<div class="heatmap">' + renderHourlyHeatmap(data.hourly_data) + '</div>' +
                '</div>' +
                '</div>' +
                '<div class="heatmap-col">' +
                '<div class="heatmap-section" style="order:4;">' +
                '<div class="heatmap-title">Daily Activity</div>' +
                '<div class="heatmap">' + renderDailyHeatmap(data.daily_data) + '</div>' +
                '</div>' +
                '<div class="heatmap-section" style="order:6;">' +
                '<div class="heatmap-title">Timeline (30d)</div>' +
                renderTimeline(data.timeline) +
                '</div>' +
                '</div>' +
                '</div>' +
                (d.identity_id ? (
                    '<div class="heatmap-section">' +
                    '<div class="heatmap-title">Linked Addresses (' + (d.identity_mac_count || 1) + ')</div>' +
                    '<div id="identity-macs" class="heatmap">Loading...</div>' +
                    '</div>'
                ) : '') +
                '';

            loadRssiChart(d.mac);
            startLiveSignalPolling(d.mac);
            loadDwellStats(d.mac);
            loadGroupsForDevice(d.group_id);
            loadDeviceTypes(d.device_type);
            if (d.identity_id) loadIdentityMacs(d.identity_id, d.mac);
        }

        async function loadIdentityMacs(identityId, currentMac) {
            const el = document.getElementById('identity-macs');
            if (!el) return;
            try {
                const res = await fetch('/api/identity/' + identityId + '/macs');
                const data = await res.json();
                el.innerHTML = (data.macs || []).map(m =>
                    '<div style="display:flex; justify-content:space-between; align-items:center; padding:0.3rem 0; border-bottom:1px solid var(--border-color); font-size:0.75rem; gap:0.5rem;">' +
                    '<span class="mono">' + m.mac + (m.mac === currentMac ? ' (current)' : '') + '</span>' +
                    '<span style="color:var(--text-muted);">first ' + (m.first_seen ? new Date(m.first_seen).toLocaleString() : '—') + '</span>' +
                    '<span style="color:var(--text-muted);">last ' + (m.last_seen ? new Date(m.last_seen).toLocaleString() : '—') + '</span>' +
                    '<span style="color:var(--text-muted);">' + m.total_sightings + ' sightings</span>' +
                    '<button class="btn" style="padding:0.1rem 0.4rem; font-size:0.65rem;" onclick="unmergeAndRefresh(\\'' + m.mac + '\\')">Unmerge</button>' +
                    '</div>'
                ).join('');
            } catch (e) {
                el.textContent = 'Failed to load';
            }
        }

        async function unmergeAndRefresh(mac) {
            await fetch('/api/device/' + encodeURIComponent(mac) + '/unmerge', { method: 'POST' });
            await refreshDevices();
            showDevice(mac);
        }

        let cachedGroups = [];

        async function loadGroupsForDevice(currentGroupId) {
            const select = document.getElementById('device-group');
            if (!select) return;

            // Use cached groups if available
            if (cachedGroups.length === 0) {
                try {
                    const response = await fetch('/api/groups');
                    const data = await response.json();
                    cachedGroups = data.groups || [];
                } catch (error) { return; }
            }

            select.innerHTML = '<option value="">No group</option>' +
                cachedGroups.map(g => '<option value="' + g.id + '"' + (g.id === currentGroupId ? ' selected' : '') + '>' + groupOptionLabel(g) + '</option>').join('');
        }

        async function loadGroupsForBulkSelect() {
            const select = document.getElementById('bulk-group-select');
            if (!select) return;

            if (cachedGroups.length === 0) {
                try {
                    const response = await fetch('/api/groups');
                    const data = await response.json();
                    cachedGroups = data.groups || [];
                } catch (error) {
                    return;
                }
            }

            select.innerHTML = '<option value="">Assign group...</option>' +
                '<option value="__none__">No group</option>' +
                cachedGroups.map(g => '<option value="' + g.id + '">' + groupOptionLabel(g) + '</option>').join('');
        }

        async function setDeviceVendor(mac, vendor) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/vendor', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ vendor: vendor })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting vendor:', error); }
        }

        async function setDeviceName(mac, name) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/name', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name: name })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting identifier:', error); }
        }

        async function scanUnit(mac) {
            const btn = document.getElementById('scan-unit-btn');
            const section = document.getElementById('scan-unit-section');
            const result = document.getElementById('scan-unit-result');
            btn.disabled = true;
            btn.textContent = 'Scanning...';
            section.hidden = false;
            result.textContent = 'Actively contacting device, this may take up to 30 seconds (longer if the adapter is mid-scan and needs a retry)...';
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/scan', { method: 'POST' });
                const data = await response.json();
                if (!data.ok) {
                    result.textContent = 'Scan failed: ' + (data.error || 'unknown error');
                } else if (data.bt_type === 'classic' || data.records) {
                    if (!data.records || data.records.length === 0) {
                        result.textContent = 'Connected, but no SDP service records advertised.';
                    } else {
                        result.textContent = data.records.map((r, i) =>
                            'Service ' + (i + 1) + ':\\n' +
                            Object.entries(r).map(([k, v]) => '  ' + k + ': ' + v).join('\\n')
                        ).join('\\n\\n');
                    }
                } else {
                    let lines = [];
                    if (data.device_info && Object.keys(data.device_info).length > 0) {
                        lines.push('Device Information:');
                        for (const [k, v] of Object.entries(data.device_info)) {
                            lines.push('  ' + k + ': ' + v);
                        }
                        lines.push('');
                    }
                    lines.push('GATT Services (' + data.services.length + '):');
                    for (const svc of data.services) {
                        lines.push('  ' + svc.uuid + (svc.description ? ' (' + svc.description + ')' : ''));
                        for (const c of svc.characteristics) {
                            lines.push('    ' + c.uuid + (c.name ? ' (' + c.name + ')' : '') + ' [' + c.properties.join(', ') + ']' + (c.value ? ' = ' + c.value : ''));
                        }
                    }
                    result.textContent = lines.join('\\n');
                }

                if (data.applied && Object.keys(data.applied).length > 0) {
                    const appliedLines = ['Auto-filled from scan (fields that were empty):'];
                    for (const [k, v] of Object.entries(data.applied)) {
                        appliedLines.push('  ' + k + ': ' + v);
                    }
                    result.textContent = appliedLines.join('\\n') + '\\n\\n' + result.textContent;
                }

                if (data.ok) {
                    // Re-fetch the device from scratch rather than trust
                    // the scan response's partial "applied" set -- this
                    // guarantees the visible Type/Vendor/Identifier fields
                    // always match what actually landed in the database,
                    // with no separate save step for the operator.
                    try {
                        const freshResp = await fetch('/api/device/' + encodeURIComponent(mac));
                        const fresh = await freshResp.json();
                        const d = fresh.device;
                        const vendorInput = document.getElementById('device-vendor');
                        if (vendorInput) vendorInput.value = d.vendor || '';
                        const idInput = document.getElementById('device-identifier');
                        if (idInput) idInput.value = d.friendly_name || '';
                        await loadDeviceTypes(d.device_type);
                    } catch (e) { /* non-fatal -- scan result itself still shown */ }
                    refreshDevices();
                }
            } catch (error) {
                result.textContent = 'Scan failed: ' + error;
            } finally {
                btn.disabled = false;
                btn.textContent = 'Scan Unit';
            }
        }

        let cachedDeviceTypes = [];

        async function loadDeviceTypes(currentType) {
            const select = document.getElementById('device-type');
            if (!select) return;

            if (cachedDeviceTypes.length === 0) {
                try {
                    const response = await fetch('/api/device-types');
                    const data = await response.json();
                    cachedDeviceTypes = data.types || [];
                } catch (error) { return; }
            }

            select.innerHTML = cachedDeviceTypes.map(t =>
                '<option value="' + t.value + '"' + (t.value === currentType ? ' selected' : '') + '>' + t.icon + ' ' + t.label + '</option>'
            ).join('');
        }

        // Confidence in Device details: a dropdown like Type. "Auto" keeps
        // the classifier's grade; High/Medium/Low set it by hand.
        const CONF_SQ = { high: '#3fb950', medium: '#e3b341', low: '#f85149' };
        const CONF_NAMES = { high: 'High', medium: 'Medium', low: 'Low', manual: 'Set by hand' };
        // Raw advertising data (manufacturer / service data) as hex, folded.
        // Hidden in demo mode: the bytes can carry identifiers.
        function rawAdvHtml(d) {
            const rows = d.raw_adv || [];
            if (!rows.length || /[?&]demo=1/.test(location.search)) return '';
            try { if (localStorage.getItem('bluewatch_demo_mode') === 'true') return ''; } catch (e) {}
            return '<div class="detail-item full"><details><summary class="detail-label" style="cursor:pointer;">Raw advertising data (' + rows.length + ')</summary>' +
                rows.map(r => '<div style="margin-top:4px; font-size:0.72rem;"><span style="color:var(--text-secondary);">' +
                    (r.kind === 'manufacturer' ? 'Manufacturer ' : 'Service ') + escapeHtml(r.key) + (r.name ? ' · ' + escapeHtml(r.name) : '') +
                    ' · ' + (r.hex.length / 2) + ' bytes</span><div class="mono" style="word-break:break-all; color:var(--text-primary);">' +
                    escapeHtml(r.hex.replace(/(..)/g, '$1 ').trim()) + '</div></div>').join('') +
                '</details></div>';
        }

        function confidenceSelect(d) {
            const cur = d.confidence_manual ? d.confidence : '';
            const autoName = CONF_NAMES[d.auto_confidence] || 'not graded';
            const opt = (v, label) => '<option value="' + v + '"' + (v === cur ? ' selected' : '') + '>' + label + '</option>';
            return '<div style="display:flex; align-items:center; gap:8px;">' +
                '<span id="conf-square" style="flex:none; display:inline-block; width:8px; height:8px; background:' + (CONF_SQ[d.confidence] || 'transparent') + '; outline:' + (CONF_SQ[d.confidence] ? 'none' : '1px solid var(--text-muted)') + ';"></span>' +
                '<select class="form-input" data-mac="' + escapeHtml(d.mac) + '" data-auto="' + escapeHtml(d.auto_confidence || '') + '" onchange="setDeviceConfidence(this)" style="font-size: 0.8rem;">' +
                opt('', 'Auto (' + escapeHtml(autoName) + ')') + opt('high', 'High') + opt('medium', 'Medium') + opt('low', 'Low') +
                '</select></div>' +
                '<div id="conf-reason" style="font-size: 0.7rem; color: var(--text-muted); margin-top: 3px;">' + escapeHtml(d.confidence_reason || '') + '</div>';
        }

        async function setDeviceConfidence(sel) {
            const value = sel.value || null;
            const shown = value || sel.dataset.auto;
            const sq = document.getElementById('conf-square');
            if (sq) { sq.style.background = CONF_SQ[shown] || 'transparent'; sq.style.outline = CONF_SQ[shown] ? 'none' : '1px solid var(--text-muted)'; }
            const reason = document.getElementById('conf-reason');
            if (reason) reason.textContent = value ? 'set by hand' : 'automatic, updates on the next refresh';
            try {
                await fetch('/api/device/' + encodeURIComponent(sel.dataset.mac) + '/confidence', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ confidence: value })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting confidence:', error); }
        }

        async function setDeviceType(mac, deviceType) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/type', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ device_type: deviceType })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting device type:', error); }
        }

        async function setDeviceGroup(mac, groupId) {
            try {
                await fetch('/api/device/' + encodeURIComponent(mac) + '/group', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ group_id: groupId ? parseInt(groupId) : null })
                });
                refreshDevices();
            } catch (error) { console.error('Error setting group:', error); }
        }

        async function applyBulkMerge() {
            const macs = Array.from(selectedMacs);
            if (macs.length < 2) {
                alert('Select at least 2 devices to merge as one.');
                return;
            }
            const deviceMap = new Map(allDevices.map(d => [d.mac, d]));
            const names = new Set(macs.map(m => (deviceMap.get(m) || {}).friendly_name).filter(Boolean));
            let name;
            if (names.size === 1) {
                name = [...names][0];
            } else {
                name = prompt(
                    names.size > 1
                        ? 'Selected devices have different names (' + [...names].join(', ') + '). Name for the merged device:'
                        : 'Name for the merged device:',
                    ''
                );
                if (!name) return;
            }
            try {
                await fetch('/api/devices/merge', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ macs, name }),
                });
                clearSelection();
                await refreshDevices();
            } catch (error) {
                console.error('Error merging devices:', error);
            }
        }

        async function applyBulkGroup() {
            const select = document.getElementById('bulk-group-select');
            if (!select || !select.value) return;
            if (selectedMacs.size === 0) return;

            const groupValue = select.value;
            const groupId = groupValue === '__none__' ? null : parseInt(groupValue);
            const macs = Array.from(selectedMacs);

            try {
                await Promise.all(macs.map(mac =>
                    fetch('/api/device/' + encodeURIComponent(mac) + '/group', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ group_id: groupId })
                    })
                ));
                refreshDevices();
            } catch (error) {
                console.error('Error applying bulk group:', error);
            }
        }

        async function applyBulkWatch() {
            const select = document.getElementById('bulk-watch-select');
            if (!select || !select.value) return;
            if (selectedMacs.size === 0) return;

            const desired = select.value;
            const deviceMap = new Map(allDevices.map(d => [d.mac, d]));
            const macs = Array.from(selectedMacs);
            const requests = [];

            macs.forEach(mac => {
                const device = deviceMap.get(mac);
                if (!device) return;
                if (desired === 'on' && !device.watched) {
                    requests.push(fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' }));
                }
                if (desired === 'off' && device.watched) {
                    requests.push(fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' }));
                }
            });

            try {
                await Promise.all(requests);
                refreshDevices();
            } catch (error) {
                console.error('Error applying bulk watch:', error);
            }
        }

        async function loadDwellStats(mac) {
            const container = document.getElementById('dwell-stats');
            if (!container) return;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/dwell?days=30');
                const data = await response.json();
                container.innerHTML =
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-amber);">' + Math.round(data.total_minutes) + '</div><div class="dwell-stat-label">TOTAL MIN</div></div>' +
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-green);">' + data.session_count + '</div><div class="dwell-stat-label">SESSIONS</div></div>' +
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-blue);">' + Math.round(data.avg_session_minutes) + '</div><div class="dwell-stat-label">AVG MIN</div></div>' +
                    '<div class="dwell-stat-card"><div class="dwell-stat-value" style="color: var(--accent-red);">' + Math.round(data.longest_session_minutes) + '</div><div class="dwell-stat-label">LONGEST</div></div>';
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted);">Error loading data</div>';
            }
        }

        let correlationMac = null;

        function reloadCorrelated() {
            if (correlationMac) loadCorrelatedDevices(correlationMac);
        }

        async function loadCorrelatedDevices(mac) {
            correlationMac = mac;
            const container = document.getElementById('correlated-devices');
            if (!container) return;
            const gapEl = document.getElementById('corr-gap');
            const edgeEl = document.getElementById('corr-edge');
            const gap = Math.max(1, parseInt(gapEl && gapEl.value) || 15);
            const edge = Math.max(1, parseInt(edgeEl && edgeEl.value) || 5);
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/correlation?days=30&gap=' + gap + '&edge=' + edge);
                const data = await response.json();
                if (!data.correlated_devices || data.correlated_devices.length === 0) {
                    container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem;">No correlated devices found</div>';
                    return;
                }
                container.innerHTML = data.correlated_devices.slice(0, 5).map(c => {
                    const rawPrimaryName = c.friendly_name || c.vendor || 'Unknown';
                    const primaryName = c.friendly_name ? obfuscateName(rawPrimaryName) : rawPrimaryName;
                    const rawSecondaryInfo = c.friendly_name ? (c.vendor || c.mac) : c.mac;
                    const secondaryInfo = (c.friendly_name && c.vendor) ? rawSecondaryInfo : obfuscateMAC(rawSecondaryInfo);
                    const corrBar = '<div style="background: var(--accent-red); height: 4px; width: ' + c.correlation_score + '%; border-radius: 2px;"></div>';
                    const syncedEdges = (c.synced_arrivals || 0) + (c.synced_departures || 0);
                    const syncLine = syncedEdges > 0
                        ? '<div style="font-size: 0.65rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">⇄ ' + (c.synced_arrivals || 0) + ' arrivals / ' + (c.synced_departures || 0) + ' departures in sync</div>'
                        : '';
                    const corrTitle = 'Correlation ' + c.correlation_score + '% (co-presence ' + (c.cooccurrence_score != null ? c.cooccurrence_score : 0) + '%, transition sync ' + (c.transition_score != null ? c.transition_score : 0) + '%)';
                    return '<div title="' + corrTitle + '" style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid var(--border-color); cursor: pointer;" onclick="showDevice(\\'' + c.mac + '\\')">' +
                        '<div style="flex: 1; min-width: 0;">' +
                        '<div style="font-size: 0.8rem; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + primaryName + '</div>' +
                        '<div style="font-size: 0.65rem; color: var(--text-muted); font-family: var(--font-mono); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + secondaryInfo + '</div>' +
                        syncLine +
                        '</div>' +
                        '<div style="display: flex; align-items: center; gap: 0.5rem; margin-left: 0.5rem;">' +
                        '<div style="width: 50px;">' + corrBar + '</div>' +
                        '<span style="font-size: 0.7rem; color: var(--accent-amber); min-width: 32px; text-align: right;">' + c.correlation_score + '%</span>' +
                        '</div></div>';
                }).join('');
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted);">Error loading data</div>';
            }
        }

        function formatPing(seconds) {
            if (seconds == null) return 'n/a';
            if (seconds >= 90) return '~' + Math.round(seconds / 60) + 'm';
            return '~' + Math.round(seconds) + 's';
        }

        async function loadRotationCandidates(mac) {
            const container = document.getElementById('rotation-candidates');
            if (!container) return;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/rotation?days=7');
                const data = await response.json();
                const candidates = data.candidates || [];
                const t = data.target;
                let html = '';
                if (t) {
                    html += '<div style="font-size: 0.65rem; color: var(--text-muted); margin-bottom: 0.4rem;">This device: RSSI ' + t.mean_rssi + '±' + t.rssi_stddev + ' dBm · ping ' + formatPing(t.ping_interval_seconds) + '</div>';
                }
                if (candidates.length === 0) {
                    html += '<div style="color: var(--text-muted); font-size: 0.75rem;">No likely rotation siblings found</div>';
                    container.innerHTML = html;
                    return;
                }
                html += candidates.map(c => {
                    const rawPrimary = c.friendly_name || c.vendor || c.mac;
                    const primaryName = c.friendly_name ? obfuscateName(rawPrimary) : (c.vendor ? rawPrimary : obfuscateMAC(c.mac));
                    const overlapPct = Math.round((c.overlap_ratio || 0) * 100);
                    const detail = 'RSSI ' + c.mean_rssi + '±' + c.rssi_stddev + ' (Δ' + c.rssi_delta + ') · ping ' + formatPing(c.ping_interval_seconds) + ' · ' + overlapPct + '% overlap';
                    const nameBadge = c.name_match ? ' <span style="font-size: 0.6rem; color: var(--accent-amber); border: 1px solid var(--accent-amber); border-radius: 3px; padding: 0 0.25rem; vertical-align: middle;">name match</span>' : '';
                    const bar = '<div style="background: var(--accent-amber); height: 4px; width: ' + c.confidence + '%; border-radius: 2px;"></div>';
                    const title = 'Confidence ' + c.confidence + '% — ' + (c.name_match ? 'shares this device\\'s advertised name, plus ' : '') + 'similar signal strength, non-overlapping presence, similar ping cadence. Heuristic, not definitive.';
                    return '<div title="' + title + '" style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid var(--border-color); cursor: pointer;" onclick="showDevice(\\'' + c.mac + '\\')">' +
                        '<div style="flex: 1; min-width: 0;">' +
                        '<div style="font-size: 0.8rem; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + primaryName + nameBadge + '</div>' +
                        '<div style="font-size: 0.65rem; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">' + detail + '</div>' +
                        '</div>' +
                        '<div style="display: flex; align-items: center; gap: 0.5rem; margin-left: 0.5rem;">' +
                        '<div style="width: 50px;">' + bar + '</div>' +
                        '<span style="font-size: 0.7rem; color: var(--accent-amber); min-width: 32px; text-align: right;">' + c.confidence + '%</span>' +
                        '</div></div>';
                }).join('');
                container.innerHTML = html;
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted);">Error loading data</div>';
            }
        }

        async function saveNotes(mac) {
            const notes = document.getElementById('device-notes').value;
            try {
                const resp = await fetch('/api/device/' + encodeURIComponent(mac) + '/notes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ notes: notes })
                });
                const msg = document.getElementById('notes-msg');
                if (msg) {
                    const ok = resp.ok;
                    msg.textContent = ok ? 'Saved' : 'Could not save';
                    msg.style.background = ok ? 'rgba(63, 185, 80, 0.15)' : 'rgba(248, 81, 73, 0.15)';
                    msg.style.color = ok ? '#3fb950' : '#f85149';
                    msg.style.display = 'inline-block';
                    clearTimeout(window._notesMsgTimer);
                    window._notesMsgTimer = setTimeout(() => { msg.style.display = 'none'; }, 2500);
                }
            } catch (error) { console.error('Error:', error); }
        }

        function renderHourlyHeatmap(hourlyData) {
            if (!hourlyData || Object.keys(hourlyData).length === 0) return '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem 0;">No data</div>';
            var offset = -(new Date().getTimezoneOffset() / 60);
            var shifted = {};
            for (var h in hourlyData) {
                var localHour = ((parseInt(h) + offset) % 24 + 24) % 24;
                shifted[localHour] = (shifted[localHour] || 0) + hourlyData[h];
            }
            var max = Math.max(...Object.values(shifted), 1);
            var cells = '';
            var labels = '';
            for (var i = 0; i < 24; i++) {
                var count = shifted[i] || 0;
                var level = count === 0 ? 0 : Math.ceil((count / max) * 4);
                var label = i < 10 ? '0' + i : '' + i;
                cells += '<div class="activity-cell l' + level + '" title="' + label + ':00 — ' + count + ' sightings"></div>';
                labels += '<span>' + (i % 6 === 0 ? label : '') + '</span>';
            }
            return '<div class="activity-grid hourly">' + cells + '</div><div class="activity-labels hourly">' + labels + '</div>';
        }

        function renderDailyHeatmap(dailyData) {
            if (!dailyData || Object.keys(dailyData).length === 0) return '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding: 1rem 0;">No data</div>';
            var days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
            var max = Math.max(...Object.values(dailyData), 1);
            var cells = '';
            var labels = '';
            for (var d = 0; d < 7; d++) {
                var count = dailyData[d] || dailyData[String(d)] || 0;
                var level = count === 0 ? 0 : Math.ceil((count / max) * 4);
                cells += '<div class="activity-cell l' + level + '" title="' + days[d] + ' — ' + count + ' sightings"></div>';
                labels += '<span>' + days[d] + '</span>';
            }
            return '<div class="activity-grid daily">' + cells + '</div><div class="activity-labels daily">' + labels + '</div>';
        }

        function renderTimeline(timeline) {
            if (!timeline || timeline.length === 0) return '<div style="color: var(--text-muted); font-size: 0.75rem;">No data</div>';
            const maxCount = Math.max(...timeline.map(d => d.count));
            const bars = timeline.map(d => {
                const height = maxCount > 0 ? (d.count / maxCount * 100) : 0;
                const date = new Date(d.date);
                const tooltip = date.toLocaleDateString() + ': ' + d.count + ' sightings';
                return '<div class="timeline-bar" style="height: ' + height + '%" title="' + tooltip + '"></div>';
            }).join('');
            const firstDate = new Date(timeline[0].date);
            const lastDate = new Date(timeline[timeline.length - 1].date);
            const formatDate = (d) => d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
            return '<div class="timeline-chart">' + bars + '</div><div class="timeline-labels"><span>' + formatDate(firstDate) + '</span><span>' + formatDate(lastDate) + '</span></div>';
        }

        async function loadRssiChart(mac) {
            const container = document.getElementById('rssi-chart');
            if (!container) return;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/rssi?days=7');
                const data = await response.json();
                if (!data.rssi_history || data.rssi_history.length < 2) {
                    container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding-top: 1.5rem;">Insufficient data</div>';
                    return;
                }
                renderRssiChart(container, data.rssi_history);
            } catch (error) {
                container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center; padding-top: 1.5rem;">Error</div>';
            }
        }

        function renderRssiChart(container, rssiData) {
            // The long-term counterpart to renderLiveSignalChart's fixed
            // -30/-100 live scale (Fieldwatch's own device-history views
            // use a similarly settled, gridded look, just auto-scaled to
            // this device's actual multi-day range rather than a fixed
            // live window -- no "current reading" dot or trend arrow here,
            // this is a static historical read, not a live one).
            const width = container.clientWidth - 20;
            const height = container.clientHeight || 50;
            const padding = { left: 30, right: 10, top: 6, bottom: 15 };
            const rssiValues = rssiData.map(d => d.rssi);
            const dataMin = Math.min(...rssiValues);
            const dataMax = Math.max(...rssiValues);
            // A little headroom so the line never touches the frame, then
            // snapped to 5 dBm so gridline labels land on round numbers.
            const minRssi = Math.floor((dataMin - 3) / 5) * 5;
            const maxRssi = Math.ceil((dataMax + 3) / 5) * 5;
            const range = (maxRssi - minRssi) || 10;
            const xScale = (i) => padding.left + (i / (rssiData.length - 1)) * (width - padding.left - padding.right);
            const yScale = (rssi) => padding.top + (1 - (rssi - minRssi) / range) * (height - padding.top - padding.bottom);
            const linePath = rssiData.map((d, i) => (i === 0 ? 'M' : 'L') + xScale(i) + ',' + yScale(d.rssi)).join(' ');
            const areaPath = linePath + ' L' + xScale(rssiData.length - 1) + ',' + (height - padding.bottom) + ' L' + padding.left + ',' + (height - padding.bottom) + ' Z';
            const firstTime = new Date(rssiData[0].timestamp);
            const lastTime = new Date(rssiData[rssiData.length - 1].timestamp);
            const formatTime = (d) => d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

            // 4 evenly-spaced horizontal gridlines across the device's own
            // observed range, plus 3 dashed vertical time dividers --
            // same "quartered grid" language as the live chart, just
            // scaled to this device's real history instead of a fixed
            // -30/-100 window.
            let grid = '';
            for (let i = 0; i <= 3; i++) {
                const dbm = Math.round(minRssi + range * i / 3);
                const y = yScale(dbm);
                grid += '<line x1="' + padding.left + '" y1="' + y + '" x2="' + width + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1" opacity="' + (i === 0 || i === 3 ? '1' : '0.6') + '" stroke-dasharray="' + (i === 0 || i === 3 ? 'none' : '3,4') + '"/>';
                grid += '<text x="2" y="' + (y + 3) + '" class="rssi-label" font-size="8">' + dbm + '</text>';
            }
            grid += '<line x1="' + padding.left + '" y1="' + padding.top + '" x2="' + padding.left + '" y2="' + (height - padding.bottom) + '" stroke="var(--border-color)" stroke-width="1.2"/>';
            for (let c = 1; c < 4; c++) {
                const x = padding.left + (width - padding.left - padding.right) * c / 4;
                grid += '<line x1="' + x + '" y1="' + padding.top + '" x2="' + x + '" y2="' + (height - padding.bottom) + '" stroke="var(--border-color)" stroke-width="0.75" stroke-dasharray="3,5" opacity="0.5"/>';
            }

            container.innerHTML = '<svg viewBox="0 0 ' + width + ' ' + height + '" preserveAspectRatio="none">' +
                '<defs><linearGradient id="rssiGradient" x1="0%" y1="0%" x2="0%" y2="100%">' +
                '<stop offset="0%" style="stop-color: var(--text-primary); stop-opacity: 0.25"/>' +
                '<stop offset="100%" style="stop-color: var(--text-primary); stop-opacity: 0.03"/>' +
                '</linearGradient></defs>' +
                grid +
                '<path class="rssi-area" d="' + areaPath + '"/>' +
                '<path class="rssi-line" d="' + linePath + '"/>' +
                '<text class="rssi-label" x="' + padding.left + '" y="' + (height - 2) + '">' + formatTime(firstTime) + '</text>' +
                '<text class="rssi-label" x="' + (width - padding.right) + '" y="' + (height - 2) + '" text-anchor="end">' + formatTime(lastTime) + '</text>' +
                '</svg>';
        }

        function setMuteBtn(muted) {
            const b = document.getElementById('mute-btn');
            if (!b) return;
            b.textContent = muted ? 'Muted' : 'Mute';
            b.className = muted ? 'btn active' : 'btn';
            b.dataset.muted = muted ? '1' : '';
        }

        async function toggleMute(mac) {
            const b = document.getElementById('mute-btn');
            const muted = !(b && b.dataset.muted);
            try {
                const r = await fetch('/api/device/' + encodeURIComponent(mac) + '/notify', {method: 'POST',
                    headers: {'Content-Type': 'application/json'}, body: JSON.stringify({event: 'arrive', mode: muted ? 'off' : null})});
                if (r.ok) setMuteBtn(muted);
            } catch (error) { console.error('Error:', error); }
        }

        async function toggleWatch(mac) {
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/watch', { method: 'POST' });
                const data = await response.json();
                const btn = document.getElementById('watch-btn');
                if (data.watched) {
                    btn.textContent = '★ Watching';
                    btn.className = 'btn btn-watch active';
                } else {
                    btn.textContent = '☆ Watch';
                    btn.className = 'btn btn-watch';
                }
                refreshDevices();
            } catch (error) { console.error('Error:', error); }
        }

        // Live Signal panel -- polls a short recent window while the
        // Device Details modal is open, for a Fieldwatch-style "signal
        // trend + presence" view (OffGridPete/Fieldwatch, MIT licensed,
        // reimplemented against BlueWatch's own sightings data). Started
        // from renderModal(), stopped from closeModal() so the timer
        // never outlives the modal it's updating.
        const LIVE_SIGNAL_WINDOW_MINUTES = 15;
        const LIVE_SIGNAL_POLL_MS = 1000;

        function startLiveSignalPolling(mac) {
            stopLiveSignalPolling();
            fetchAndRenderLiveSignal(mac);
            fetchAndRenderLive(mac);
            fetchAndRenderEars(mac);
            let ticks = 0;
            liveSignalPollTimer = setInterval(function() {
                if (mac !== currentDeviceMac) { stopLiveSignalPolling(); return; }
                fetchAndRenderLiveSignal(mac);
                fetchAndRenderLive(mac);
                if (++ticks % 3 === 0) fetchAndRenderEars(mac);
            }, LIVE_SIGNAL_POLL_MS);
        }

        // "Heard by" row: which radios hear this device -- this BlueWatch's
        // own and every remote ear (Config > Ears) -- strongest first, with
        // the nearest one called out. Hidden until at least one ear exists.
        function earLabel(r) {
            if (r.local) return 'This BlueWatch';
            return r.listener === r.ear || r.listener === 'ear' ? r.ear : r.listener + ' (' + r.ear + ')';
        }

        async function fetchAndRenderEars(mac) {
            const item = document.getElementById('ears-heard-item');
            const el = document.getElementById('ears-heard');
            if (!item || !el) return;
            let data;
            try {
                const response = await fetch('/api/device/' + encodeURIComponent(mac) + '/ears');
                data = await response.json();
            } catch (error) { return; }
            if (mac !== currentDeviceMac || !data.has_ears) return;
            const live = (data.live || []).slice().sort(function(a, b) {
                return (a.seconds_ago > 60) - (b.seconds_ago > 60) || (b.rssi_cal != null ? b.rssi_cal : b.rssi) - (a.rssi_cal != null ? a.rssi_cal : a.rssi);
            });
            const nearest = data.nearest;
            // One ear (e.g. a single Home Assistant) -> the room name says it
            // all; several ears -> keep the ear name to tell rooms apart.
            const earCount = new Set(live.filter(function(r) { return !r.local; }).map(function(r) { return r.ear; })).size;
            const rowLabel = function(r) { return earCount > 1 || r.local ? earLabel(r) : (r.listener === 'ear' ? r.ear : r.listener); };
            let html = '';
            if (nearest) {
                html += '<div style="margin-bottom: 0.35rem;">Nearest: <strong style="color: var(--accent-blue, #58a6ff);">' + escapeHtml(earLabel(nearest)) + '</strong></div>';
            }
            html += live.map(function(r) {
                const lvl = r.rssi_cal != null ? r.rssi_cal : r.rssi;
                const pct = Math.max(4, Math.min(100, Math.round((lvl + 100) / 70 * 100)));
                const stale = r.seconds_ago > 60;
                const isNearest = nearest && earLabel(r) === earLabel(nearest);
                return '<div style="display: grid; grid-template-columns: minmax(7rem, 12rem) 1fr 4.2rem 3.2rem; gap: 0.5rem; align-items: center; opacity: ' + (stale ? '0.5' : '1') + ';">' +
                    '<span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;' + (isNearest ? ' font-weight: 600;' : '') + '" title="' + escapeHtml(earLabel(r)) + '">' + escapeHtml(rowLabel(r)) + '</span>' +
                    '<span style="height: 6px; border-radius: 3px; background: var(--bg-tertiary);"><span style="display: block; height: 100%; width: ' + pct + '%; border-radius: 3px; background: ' + (isNearest ? 'var(--accent-blue, #58a6ff)' : 'var(--text-muted)') + ';"></span></span>' +
                    '<span class="mono" style="text-align: right;"' + (r.offset ? ' title="' + r.rssi + ' dBm heard, ' + (r.offset > 0 ? '+' : '') + r.offset + ' dB calibration"' : '') + '>' + Math.round(lvl) + ' dBm' + (r.offset ? '*' : '') + '</span>' +
                    '<span class="mono" style="text-align: right; color: var(--text-muted);">' + formatDurationCompact(r.seconds_ago) + '</span>' +
                    '</div>';
            }).join('');
            if (!live.length) {
                const last = (data.history || [])[0];
                html += last
                    ? '<span style="color: var(--text-muted);">Not heard right now · last by ' + escapeHtml(last.listener === 'ear' ? last.ear_name : last.listener + ' (' + last.ear_name + ')') + ', ' + new Date(last.last_heard).toLocaleString() + '</span>'
                    : '<span style="color: var(--text-muted);">Not heard by any remote ear yet</span>';
            }
            el.innerHTML = html;
            item.hidden = false;
        }

        // Device Details > Live (see /api/device/{mac}/live, livesignal.py):
        // every advertisement/frame of the last 60 s, per radio path.
        const LIVE_WORDS = {
            steady: ['Steady', 'holding still'], closer: ['Closer', 'signal is rising'],
            further: ['Further', 'signal is falling'], moving: ['Moving', 'signal is jumping around'],
            quiet: ['Quiet', 'nothing heard'], waiting: ['Listening', 'waiting for the first advert']
        };
        function liveSet(id, text) { const el = document.getElementById(id); if (el) el.textContent = text; }
        function liveQuality(rssi) { return Math.max(0, Math.min(99, Math.round((rssi + 100) / 70 * 100))); }
        function liveBar(rssi, median) {
            const lo = -100, hi = -30, n = 24;
            const frac = v => Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
            const on = Math.round(frac(rssi) * n);
            const mid = median != null ? Math.round(frac(median) * n) : n;
            let html = '<span class="live-bar">';
            for (let i = 0; i < n; i++) html += '<i class="' + (i < on ? (i >= mid ? 'hi' : 'lo') : '') + '"></i>';
            if (median != null) html += '<b style="left: calc(' + (frac(median) * 100).toFixed(1) + '% - 1px);" title="median"></b>';
            return html + '</span>';
        }
        function liveTrace(samples, st, smooth) {
            const W = 640, H = 150, win = 60, padR = 46;
            if (!samples.length) return '';
            const vals = samples.map(s => s[1]);
            let lo = Math.min.apply(null, vals) - 4, hi = Math.max.apply(null, vals) + 6;
            if (hi - lo < 18) { const mid = (hi + lo) / 2; lo = mid - 9; hi = mid + 9; }
            const x = t => ((t + win) / win * (W - padR)).toFixed(1);
            const y = v => (H - 6 - (v - lo) / (hi - lo) * (H - 16)).toFixed(1);
            let d = '';
            samples.forEach((s, i) => { d += (i ? ' H' + x(s[0]) + ' V' + y(s[1]) : 'M' + x(s[0]) + ' ' + y(s[1])); });
            const last = samples[samples.length - 1];
            d += ' H' + x(0);
            const area = d + ' V' + H + ' H' + x(samples[0][0]) + ' Z';
            let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">' +
                '<defs><pattern id="liveHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hatch" x1="0" y1="0" x2="0" y2="7"/></pattern></defs>';
            [-45, -30, -15].forEach(t => {
                svg += '<line class="grid" x1="' + x(t) + '" x2="' + x(t) + '" y1="0" y2="' + H + '"/><text class="lbl" x="' + (Number(x(t)) + 3) + '" y="' + (H - 5) + '">' + t + 's</text>';
            });
            svg += '<path class="fill" d="' + area + '"/>';
            if (st.median != null) {
                const my = y(st.median);
                svg += '<line class="med" x1="0" x2="' + (W - padR) + '" y1="' + my + '" y2="' + my + '"/>' +
                    '<text class="medlbl" x="5" y="' + (Number(my) - 4) + '">MEDIAN ' + Math.round(st.median) + '</text>';
            }
            // Raw adverts as a faint step line, the smoothed signal on top.
            let sm = '';
            (smooth || []).forEach((p, i) => { sm += (i ? ' L' : 'M') + x(p[0]) + ' ' + y(Math.max(lo, Math.min(hi, p[1]))); });
            svg += '<path class="ln' + (sm ? ' raw' : '') + '" d="' + d + '"/>';
            if (sm) svg += '<path class="ln sm" d="' + sm + '"/>';
            const shown = st.now != null ? st.now : last[1];
            const vy = Math.max(12, Math.min(H - 12, Number(y(shown))));
            svg += '<rect class="valbox" x="' + (W - padR + 4) + '" y="' + (vy - 11) + '" width="' + (padR - 8) + '" height="22" rx="2"/>' +
                '<text class="valtxt" x="' + (W - padR / 2) + '" y="' + (vy + 5) + '" text-anchor="middle">' + Math.round(shown) + '</text>';
            return svg + '</svg>';
        }
        // Demo mode (?demo=1): a made-up device walking past four listeners,
        // so the panel can be seen and screenshotted without a real signal.
        function liveDemoData() {
            const now = Date.now() / 1000;
            const paths = [
                {path: 'ble', label: 'This unit (Bluetooth)', base: -64, rate: 9},
                {path: 'ear:1:Garage', label: 'Garage', base: -71, rate: 6},
                {path: 'ear:2:Barn', label: 'Barn', base: -82, rate: 4},
                {path: 'ear:3:Workshop', label: 'Workshop', base: -77, rate: 5}
            ];
            const wave = t => 9 * Math.sin(t / 7) + 6 * Math.sin(t / 2.3) + (Math.sin(t * 3.7) > 0.93 ? 12 : 0);
            const samples = [];
            for (let i = 0; i < 60 * 8; i++) {
                const ago = -60 + i / 8;
                const t = now + ago;
                samples.push([ago, Math.round(-64 + wave(t) + 2 * Math.sin(t * 11.3))]);
            }
            const vals = samples.map(x => x[1]).slice().sort((a, b) => a - b);
            const median = vals[Math.floor(vals.length / 2)];
            const recent = samples.slice(-80).map(x => x[1]), before = samples.slice(-240, -80).map(x => x[1]);
            const avg = a => a.reduce((x, y) => x + y, 0) / a.length;
            const trend = avg(recent) - avg(before);
            const state = trend >= 4 ? 'closer' : trend <= -4 ? 'further' : (Math.max.apply(null, recent) - Math.min.apply(null, recent) > 14 ? 'moving' : 'steady');
            const out = paths.map((p, k) => {
                const r = Math.round(p.base + wave(now + k * 9));
                return {path: p.path, label: p.label, ear: p.label, rssi: r, rate: p.rate + Math.round(Math.sin(now / 3 + k) * 2), seconds_ago: k === 3 && Math.sin(now / 20) > 0.6 ? 22 : 0.3, low: r - 8, high: r + 8};
            }).sort((a, b) => b.rssi - a.rssi);
            const smooth = samples.map((p, i) => { const w = samples.slice(Math.max(0, i - 4), i + 1).map(q => q[1]).sort((a, b) => a - b); return [p[0], w[w.length >> 1]]; });
            return {smooth: smooth, stats: {now: samples[samples.length - 1][1], floor: vals[0], peak: vals[vals.length - 1], spread: vals[vals.length - 1] - vals[0], median: median, rate: 8, state: state}, samples: samples, paths: out};
        }

        async function fetchAndRenderLive(mac) {
            if (!document.getElementById('live-panel')) return;
            let data;
            if (demoMode) {
                data = liveDemoData();
            } else try {
                const r = await fetch('/api/device/' + encodeURIComponent(mac) + '/live');
                if (!r.ok) return;
                data = await r.json();
            } catch (e) { return; }
            if (mac !== currentDeviceMac) return;
            const st = data.stats || {};
            const paths = data.paths || [];
            const word = LIVE_WORDS[st.state] || LIVE_WORDS.waiting;
            const live = st.state && st.state !== 'quiet' && st.state !== 'waiting';
            const stateEl = document.getElementById('live-state');
            if (stateEl) stateEl.className = live ? 'live-on' : 'live-off';
            const radios = Array.from(new Set(paths.map(p => p.path.startsWith('ear:') ? 'ears' : p.path)));
            liveSet('live-radio', radios.length ? radios.map(r => ({ble: 'Bluetooth', wifi: 'Wi-Fi', rf: 'RTL-SDR', ears: 'Remote ears'})[r] || r).join(' + ') : 'listening');
            liveSet('live-rate', (st.rate || 0) + '/s');
            liveSet('live-npaths', paths.length ? (paths.length + (paths.length === 1 ? ' path' : ' paths')) : '');
            liveSet('live-dbm', st.now != null ? st.now + ' dBm' : '— dBm');
            liveSet('live-now', st.now != null ? st.now : '—');
            liveSet('live-floor', st.floor != null ? st.floor : '—');
            liveSet('live-peak', st.peak != null ? st.peak : '—');
            liveSet('live-spread', st.spread != null ? '+' + st.spread : '—');
            liveSet('live-win-title', 'SIGNAL   60 s   ADVERTS ' + (st.rate || 0) + '/s');
            const wordEl = document.getElementById('live-word');
            if (wordEl) {
                wordEl.textContent = live || st.state === 'quiet' ? word[0] : '';
                wordEl.className = 'live-word ' + (st.state || 'waiting');
                wordEl.title = word[1];
            }
            const trace = document.getElementById('live-trace');
            if (trace) trace.innerHTML = liveTrace(data.samples || [], st, data.smooth || []);
            const list = document.getElementById('live-paths');
            if (list) {
                let html = paths.length ? '<span class="h first">Paths ' + paths.length + '</span><span class="h num">dBm</span><span class="h num wide">Rate</span><span class="h">Signal</span><span class="h num wide">Q</span>' : '';
                paths.forEach(p => {
                    const stale = p.seconds_ago > 15 ? ' stale' : '';
                    html += '<span class="nm' + stale + '" title="' + escapeHtml((p.ear || p.label) + (stale ? ' (last heard ' + Math.round(p.seconds_ago) + ' s ago)' : '')) + '">' + escapeHtml(p.label) + '</span>' +
                        '<span class="num' + stale + '">' + p.rssi + '</span>' +
                        '<span class="num wide' + stale + '">' + p.rate + '/s</span>' +
                        liveBar(p.rssi, st.median) +
                        '<span class="num wide' + stale + '" title="signal quality 0-99">' + liveQuality(p.rssi) + '</span>';
                });
                list.innerHTML = html;
            }
        }

        function stopLiveSignalPolling() {
            if (liveSignalPollTimer) { clearInterval(liveSignalPollTimer); liveSignalPollTimer = null; }
        }

        function formatDurationCompact(seconds) {
            // "1h 10m" / "14s" style -- matches Fieldwatch's own
            // "first Xh Xm · last Xs" card footer.
            seconds = Math.max(0, Math.round(seconds));
            if (seconds < 60) return seconds + "s";
            const mins = Math.floor(seconds / 60);
            if (mins < 60) return mins + "m";
            const hrs = Math.floor(mins / 60);
            const remMins = mins % 60;
            return hrs + "h" + (remMins ? " " + remMins + "m" : "");
        }

        async function fetchAndRenderLiveSignal(mac) {
            const rssiEl = document.getElementById("live-signal-rssi");
            const trendEl = document.getElementById("live-signal-trend");
            const avgEl = document.getElementById("live-signal-avg");
            const footerEl = document.getElementById("live-signal-footer");
            const chartEl = document.getElementById("live-signal-chart");
            const pctEl = document.getElementById("live-signal-presence-pct");
            const trackEl = document.getElementById("live-signal-presence-track");
            if (!rssiEl) return; // modal closed mid-flight

            let data;
            try {
                const response = await fetch("/api/device/" + encodeURIComponent(mac) + "/live-signal?minutes=" + LIVE_SIGNAL_WINDOW_MINUTES);
                data = await response.json();
            } catch (error) {
                return; // transient -- next poll tick retries
            }
            if (mac !== currentDeviceMac) return; // modal switched devices while this was in flight

            if (data.current_rssi === null || data.current_rssi === undefined) {
                rssiEl.textContent = "—";
                rssiEl.style.color = "var(--text-muted)";
                if (trendEl) trendEl.textContent = "";
            } else {
                const rssi = data.current_rssi;
                rssiEl.textContent = rssi + " dBm";
                rssiEl.style.color = "var(--text-primary)";
                if (trendEl) {
                    // Trend arrow: last sample vs. the average of the
                    // previous few -- same idea as Fieldwatch's RssiTrend
                    // (>>/>/=/</<<), just derived here instead of carried
                    // from the API. Theme text colour throughout, matching the
                    // reference card exactly -- no quality-color coding.
                    const s = data.sightings || [];
                    if (s.length >= 4) {
                        const prevWindow = s.slice(-4, -1);
                        const prevAvg = prevWindow.reduce((a, x) => a + x.rssi, 0) / prevWindow.length;
                        const delta = rssi - prevAvg;
                        let mark = "=";
                        if (delta >= 8) mark = "»";
                        else if (delta >= 3) mark = "›";
                        else if (delta <= -8) mark = "«";
                        else if (delta <= -3) mark = "‹";
                        trendEl.textContent = mark;
                        trendEl.style.color = "var(--text-primary)";
                    } else {
                        trendEl.textContent = "";
                    }
                }
            }

            if (pctEl) pctEl.textContent = (data.presence_pct || 0) + "%";
            if (trackEl) renderPresenceTrack(trackEl, data.sightings || [], LIVE_SIGNAL_WINDOW_MINUTES);

            const s = data.sightings || [];
            if (avgEl) {
                if (s.length) {
                    const avg = Math.round(s.reduce((a, x) => a + x.rssi, 0) / s.length);
                    avgEl.textContent = "avg " + avg;
                } else {
                    avgEl.textContent = "avg —";
                }
            }
            if (footerEl) {
                if (s.length) {
                    const firstTs = new Date(s[0].timestamp).getTime();
                    const firstAgo = (Date.now() - firstTs) / 1000;
                    const lastAgo = data.last_seen_seconds_ago;
                    footerEl.textContent = "first " + formatDurationCompact(firstAgo)
                        + " · last " + (lastAgo == null ? "—" : formatDurationCompact(lastAgo));
                } else {
                    footerEl.textContent = "no signal in the last " + LIVE_SIGNAL_WINDOW_MINUTES + " min";
                }
            }

            if (chartEl) {
                if (data.sightings && data.sightings.length >= 2) {
                    renderLiveSignalChart(chartEl, data.sightings);
                } else {
                    chartEl.innerHTML = '<div style="color: var(--text-muted); font-size: 0.7rem; text-align: center; padding-top: 1rem;">Not enough recent data yet</div>';
                }
            }
        }

        function renderLiveSignalChart(container, sightings) {
            const width = container.clientWidth - 20 || 200;
            const height = container.clientHeight || 64;
            const padding = { left: 28, right: 6, top: 8, bottom: 14 };
            // Fixed y-axis (unlike renderRssiChart's auto-scaled one) so the
            // chart doesn't visibly rescale/jitter on every 3s poll tick as
            // new points trickle in -- matches the -30/-50/-70/-100 dBm
            // scale and gridline layout of Fieldwatch's own Signal trend
            // graph (Sparkline() in its Widgets.kt).
            const minRssi = -100, maxRssi = -30;
            const majorTicks = [-30, -50, -70, -100];
            const minorTicks = [-40, -60, -80, -90];
            const xScale = (i) => padding.left + (i / (sightings.length - 1)) * (width - padding.left - padding.right);
            const yScale = (rssi) => {
                const clamped = Math.max(minRssi, Math.min(maxRssi, rssi));
                return padding.top + (1 - (clamped - minRssi) / (maxRssi - minRssi)) * (height - padding.top - padding.bottom);
            };
            const lastRssi = sightings[sightings.length - 1].rssi;
            const lineColor = "var(--text-primary)";
            const linePath = sightings.map((s, i) => (i === 0 ? "M" : "L") + xScale(i) + "," + yScale(s.rssi)).join(" ");
            const areaPath = linePath + " L" + xScale(sightings.length - 1) + "," + (height - padding.bottom) + " L" + padding.left + "," + (height - padding.bottom) + " Z";

            let grid = "";
            majorTicks.forEach((dbm) => {
                const y = yScale(dbm);
                grid += '<line x1="' + padding.left + '" y1="' + y + '" x2="' + width + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="1"/>';
                grid += '<text x="2" y="' + (y + 3) + '" class="rssi-label" font-size="8">' + dbm + "</text>";
            });
            minorTicks.forEach((dbm) => {
                const y = yScale(dbm);
                grid += '<line x1="' + padding.left + '" y1="' + y + '" x2="' + width + '" y2="' + y + '" stroke="var(--border-color)" stroke-width="0.75" stroke-dasharray="3,4" opacity="0.6"/>';
            });
            grid += '<line x1="' + padding.left + '" y1="' + yScale(-30) + '" x2="' + padding.left + '" y2="' + yScale(-100) + '" stroke="var(--border-color)" stroke-width="1.2"/>';
            // Three vertical dashed dividers across the time axis, same
            // "quartered" look as Fieldwatch's own gridlines.
            for (let c = 1; c < 4; c++) {
                const x = padding.left + (width - padding.left - padding.right) * c / 4;
                grid += '<line x1="' + x + '" y1="' + yScale(-30) + '" x2="' + x + '" y2="' + yScale(-100) + '" stroke="var(--border-color)" stroke-width="0.75" stroke-dasharray="3,5" opacity="0.5"/>';
            }

            const lastX = xScale(sightings.length - 1);
            const lastY = yScale(lastRssi);

            container.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '" preserveAspectRatio="none">' +
                '<defs><linearGradient id="liveSignalGradient" x1="0%" y1="0%" x2="0%" y2="100%">' +
                '<stop offset="0%" style="stop-color: ' + lineColor + '; stop-opacity: 0.3"/>' +
                '<stop offset="100%" style="stop-color: ' + lineColor + '; stop-opacity: 0.05"/>' +
                "</linearGradient></defs>" +
                grid +
                '<path class="rssi-area" d="' + areaPath + '" style="fill: url(#liveSignalGradient); stroke: none;"/>' +
                '<path class="rssi-line" d="' + linePath + '" style="stroke: ' + lineColor + ';"/>' +
                '<circle cx="' + lastX + '" cy="' + lastY + '" r="3.4" style="fill: ' + lineColor + ';"/>' +
                "</svg>";
        }

        function renderPresenceTrack(container, sightings, windowMinutes) {
            // Fieldwatch-style presence track (PresenceTrack() in its
            // Widgets.kt): actual time SPANS the device was present within
            // the window, not just a single aggregate percentage -- groups
            // consecutive sightings less than 45s apart (3x the poll
            // cadence) into one continuous span so brief gaps between
            // individual adverts don't fragment into dozens of slivers.
            const width = container.clientWidth || 260;
            const height = container.clientHeight || 16;
            if (!sightings.length) {
                container.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '"><rect width="' + width + '" height="' + height + '" rx="3" fill="var(--bg-tertiary)"/></svg>';
                return;
            }
            const windowMs = windowMinutes * 60 * 1000;
            const now = Date.now();
            const start = now - windowMs;
            const GAP_MS = 45000;
            const spans = [];
            let spanStart = null, prevTs = null;
            sightings.forEach((s) => {
                const ts = new Date(s.timestamp).getTime();
                if (spanStart === null) {
                    spanStart = ts;
                } else if (ts - prevTs > GAP_MS) {
                    spans.push([spanStart, prevTs]);
                    spanStart = ts;
                }
                prevTs = ts;
            });
            if (spanStart !== null) spans.push([spanStart, prevTs]);

            const xOf = (ts) => ((Math.max(start, Math.min(now, ts)) - start) / windowMs) * width;
            let bars = '<rect width="' + width + '" height="' + height + '" rx="3" fill="var(--bg-tertiary)"/>';
            spans.forEach(([a, b]) => {
                const x1 = xOf(a), x2 = xOf(b);
                const w = Math.max(2, x2 - x1);
                bars += '<rect x="' + x1 + '" y="' + (height * 0.15) + '" width="' + w + '" height="' + (height * 0.7) + '" rx="1.5" fill="var(--accent-blue)" opacity="0.85"/>';
            });
            container.innerHTML = '<svg viewBox="0 0 ' + width + " " + height + '" preserveAspectRatio="none">' + bars + "</svg>";
        }

        function closeModal() {
            stopLiveSignalPolling();
            document.getElementById('device-modal').classList.remove('active');
        }

        function csvField(val) {
            const s = String(val);
            if (s.includes(',') || s.includes('"') || s.includes('\\n')) {
                return '"' + s.replace(/"/g, '""') + '"';
            }
            return s;
        }

        document.querySelectorAll('.device-table th.sortable').forEach(th => {
            th.addEventListener('click', () => setSort(th.dataset.sort));
        });

        const selectAllCheckbox = document.getElementById('select-all-checkbox');
        if (selectAllCheckbox) {
            selectAllCheckbox.addEventListener('change', toggleSelectAllVisible);
        }

        document.getElementById('search').addEventListener('input', () => {
            if (dateFilteredDevices !== null) {
                renderDevices();
                return;
            }
            selectedMacs.clear();
            lastSelectedIndex = null;
            queueDeviceRefresh(true);
        });
        document.getElementById('device-modal').addEventListener('click', (e) => { if (e.target.id === 'device-modal') closeModal(); });
        document.getElementById('shortcuts-modal').addEventListener('click', (e) => { if (e.target.id === 'shortcuts-modal') closeShortcutsModal(); });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Ignore if typing in input/textarea
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

            const modalActive = document.getElementById('device-modal').classList.contains('active');

            if (e.key === 'Escape') {
                closeModal();
                closeShortcutsModal();
            } else if (e.key === 'r' || e.key === 'R') {
                // Refresh
                refreshDevices();
            } else if (e.key === '/') {
                // Focus search
                e.preventDefault();
                document.getElementById('search').focus();
            } else if (e.key === 'w' && modalActive && currentDeviceMac) {
                // Toggle watch on current device
                toggleWatch(currentDeviceMac);
            } else if (e.key === '1') {
                document.querySelector('[data-filter="all"]').click();
            } else if (e.key === '2') {
                document.querySelector('[data-filter="watched"]').click();
            } else if (e.key === '3') {
                document.querySelector('[data-filter="phone"]').click();
            } else if (e.key === '4') {
                document.querySelector('[data-filter="laptop"]').click();
            } else if (e.key === '5') {
                document.querySelector('[data-filter="audio"]').click();
            } else if (e.key === '?') {
                showShortcutsModal();
            }
        });

        function toDatetimeLocalValue(date) {
            const pad = n => String(n).padStart(2, '0');
            return date.getFullYear() + '-' + pad(date.getMonth() + 1) + '-' + pad(date.getDate()) +
                'T' + pad(date.getHours()) + ':' + pad(date.getMinutes());
        }

        (function initDateRangeDefaults() {
            const startEl = document.getElementById('search-start');
            const endEl = document.getElementById('search-end');
            if (!startEl || !endEl) return;
            const now = new Date();
            const anHourAgo = new Date(now.getTime() - 60 * 60 * 1000);
            startEl.value = formatDateTimeText(anHourAgo);
            endEl.value = formatDateTimeText(now);
        })();

        (function initHideCategorized() {
            const classCb = document.getElementById('hide-classified-toggle');
            if (classCb) classCb.checked = hideClassified;
            const groupCb = document.getElementById('hide-grouped-toggle');
            if (groupCb) groupCb.checked = hideGrouped;
            const namelessCb = document.getElementById('hide-nameless-toggle');
            if (namelessCb) namelessCb.checked = hideNameless;
            const appleCb = document.getElementById('hide-apple-toggle');
            if (appleCb) appleCb.checked = hideApple;
        })();

        updateViewToggle();
        updateSortIndicators();
        loadGroupsForBulkSelect();
        loadCategories();
        setInterval(function() { if (!document.hidden) loadCategoryStats(); }, 15000);
        updateSelectionUI();
        updatePaginationUI();
        refreshDevices();
        loadLiveStats();
        setInterval(function() { if (!document.hidden) refreshDevices(); }, 5000);
        loadPriorityDevices();
        setInterval(function() { if (!document.hidden) loadPriorityDevices(); }, 5000);
        setInterval(function() { if (!document.hidden) loadLiveStats(); }, 3000);
        document.addEventListener('visibilitychange', function() { if (!document.hidden) refreshDevices(); });
        startLiveEventStream();
    </script>
</body>
</html>
"""

LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
    <script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BlueWatch</title>
    <style>
        :root {
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-tertiary: #1c232c;
            --text-primary: #e6edf3;
            --text-secondary: #a6afb9;
            --text-muted: #7d8590;
            --accent-red: #2563eb;
            --border-color: #30363d;
            --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', Consolas, monospace;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); min-height: 100vh; display: flex; align-items: center; justify-content: center; }

        .login-container { width: 100%; max-width: 380px; padding: 1rem; }

        .login-box { background: var(--bg-secondary); border: 1px solid var(--border-color); border-radius: 10px; padding: 2rem; }

        /* Icon and name on one line, like the top menu; subtitle below. */
        .login-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 0.5rem 0.6rem; text-align: center; margin-bottom: 2rem; }
        .login-icon { color: var(--accent-blue, #2563eb); line-height: 0; }
        .login-icon svg { width: 1.75rem; height: 1.75rem; }
        .login-title { font-size: 1.5rem; font-weight: 700; letter-spacing: 0.05em; color: var(--accent-blue, #2563eb); line-height: 1; }
        .login-title span { color: #ffffff; }
        [data-theme="light"] .login-title span { color: var(--text-primary); }
        .login-subtitle { flex-basis: 100%; font-size: 0.7rem; color: var(--text-muted);  letter-spacing: 0.15em; margin-top: 0.25rem; }

        .form-group { margin-bottom: 1rem; }
        .form-label { display: block; font-size: 0.65rem;  letter-spacing: 0.1em; color: var(--text-muted); margin-bottom: 0.5rem; }
        .form-input { width: 100%; padding: 0.75rem; border: 1px solid var(--border-color); border-radius: 6px; background: var(--bg-tertiary); color: var(--text-primary); font-family: var(--font-mono); font-size: 0.9rem; }
        .form-input:focus { outline: none; border-color: var(--accent-red); }

        .btn { width: 100%; padding: 0.75rem; border: none; border-radius: 6px; background: var(--accent-red); color: white; font-family: var(--font-mono); font-size: 0.8rem; font-weight: 600;  letter-spacing: 0.1em; cursor: pointer; transition: background 0.1s; }
        .btn:hover { background: #1d4ed8; }

        .error-msg { background: rgba(220, 38, 38, 0.1); border: 1px solid var(--accent-red); border-radius: 6px; padding: 0.75rem; margin-bottom: 1rem; color: var(--accent-red); font-size: 0.8rem; text-align: center; display: none; }
        .error-msg.show { display: block; }

        [data-theme="light"] { --bg-primary: #f5f5f5; --bg-secondary: #e8e8e8; --bg-tertiary: #ffffff; --text-primary: #1a1a1a; --text-secondary: #555555; --text-muted: #888888; --accent-red: #2563eb; --border-color: #cccccc; }
        [data-theme="cyberpunk"] { --bg-primary: #060410; --bg-secondary: #0a0d12; --bg-tertiary: #0d1117; --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e; --accent-red: #ff1a8c; --accent-blue: #4f8cff; --accent-cyan: #22d3ee; --border-color: #16222e; }

        .theme-toggle { position: fixed; top: 1rem; right: 1rem; background: transparent; border: 1px solid var(--border-color); color: var(--text-secondary); font-family: var(--font-mono); font-size: 0.75rem; padding: 0.3rem 0.5rem; cursor: pointer; border-radius: 6px; transition: all 0.1s; }
        .theme-toggle:hover { color: var(--text-primary); border-color: var(--border-active, #999); }
    </style>
</head>
<body>
    <button class="theme-toggle" id="theme-toggle" onclick="toggleTheme()" title="Cycle theme: dark / light / cyberpunk">☀</button>
    <div class="login-container">
        <div class="login-box">
            <div class="login-header">
                <div class="login-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m7 7 10 10-5 5V2l5 5L7 17"/></svg></div>
                <h1 class="login-title">Blue<span>Watch</span></h1>
                <p class="login-subtitle">Authentication Required</p>
            </div>

            <div class="error-msg" id="error-msg">Invalid credentials</div>

            <form id="login-form">
                <div class="form-group">
                    <label class="form-label">Username</label>
                    <input type="text" class="form-input" id="username" name="username" autocomplete="username" autocapitalize="none" autocorrect="off" spellcheck="false" required>
                </div>
                <div class="form-group">
                    <label class="form-label">Password</label>
                    <input type="password" class="form-input" id="password" name="password" autocomplete="current-password" required>
                </div>
                <button type="submit" class="btn">Authenticate</button>
            </form>
        </div>
    </div>

    <script>
        // Contrast slider (issue #2): interpolates bg/text/border between each
        // theme's own default colors and a softer endpoint, applied as inline
        // custom properties that override whichever [data-theme] is active.
        // 100 = untouched theme default, 0 = softest. See Config > Display.
        const THEME_CONTRAST_ENDPOINTS = {
            dark: {
                full: {'--bg-primary': '#0d1117', '--bg-secondary': '#161b22', '--bg-tertiary': '#1c232c', '--bg-hover': '#242c37', '--text-primary': '#e6edf3', '--text-secondary': '#a6afb9', '--border-color': '#30363d'},
                soft: {'--bg-primary': '#21262d', '--bg-secondary': '#2d333b', '--bg-tertiary': '#343b44', '--bg-hover': '#3a424c', '--text-primary': '#c9d1d9', '--text-secondary': '#9198a1', '--border-color': '#454c56'},
            },
            light: {
                full: {'--bg-primary': '#f5f5f5', '--bg-secondary': '#e8e8e8', '--bg-tertiary': '#ffffff', '--bg-hover': '#d8d8d8', '--text-primary': '#1a1a1a', '--text-secondary': '#555555', '--border-color': '#cccccc'},
                soft: {'--bg-primary': '#e4e4e4', '--bg-secondary': '#d9d9d9', '--bg-tertiary': '#eaeaea', '--bg-hover': '#cfcfcf', '--text-primary': '#3a3a3a', '--text-secondary': '#5f5f5f', '--border-color': '#bbbbbb'},
            },
            cyberpunk: {
                full: {'--bg-primary': '#060410', '--bg-secondary': '#0a0d12', '--bg-tertiary': '#0d1117', '--bg-hover': '#131a24', '--text-primary': '#eaf6fa', '--text-secondary': '#7fa8b8', '--border-color': '#16222e'},
                soft: {'--bg-primary': '#1a1626', '--bg-secondary': '#221c30', '--bg-tertiary': '#282136', '--bg-hover': '#332b42', '--text-primary': '#c9d8de', '--text-secondary': '#7f96a0', '--border-color': '#3a3248'},
            },
        };

        function _hexToRgb(hex) {
            const n = parseInt(hex.slice(1), 16);
            return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
        }
        function _rgbToHex(rgb) {
            return '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
        }
        function _lerpColor(a, b, t) {
            const ra = _hexToRgb(a), rb = _hexToRgb(b);
            return _rgbToHex(ra.map((v, i) => v + (rb[i] - v) * t));
        }

        function getContrast() {
            const v = parseInt(localStorage.getItem('bluewatch_contrast'), 10);
            return isNaN(v) ? 100 : Math.max(0, Math.min(100, v));
        }

        function applyContrast(theme, contrast) {
            const endpoints = THEME_CONTRAST_ENDPOINTS[theme] || THEME_CONTRAST_ENDPOINTS.dark;
            const root = document.documentElement.style;
            const t = (contrast === undefined || contrast === null) ? 100 : contrast;
            if (t >= 100) {
                for (const k of Object.keys(endpoints.full)) root.removeProperty(k);
                return;
            }
            const mix = 1 - (Math.max(0, t) / 100);
            for (const k of Object.keys(endpoints.full)) {
                root.setProperty(k, _lerpColor(endpoints.full[k], endpoints.soft[k], mix));
            }
        }

        function applyTheme(theme) {
            document.documentElement.setAttribute('data-theme', theme);
            applyContrast(theme, getContrast());
            const btn = document.getElementById('theme-toggle');
            if (btn) btn.textContent = theme === 'light' ? '☽' : (theme === 'cyberpunk' ? '⚡' : '☀');
        }
        function toggleTheme() {
            const order = ['dark', 'light', 'cyberpunk'];
            const current = document.documentElement.getAttribute('data-theme') || 'cyberpunk';
            const next = order[(order.indexOf(current) + 1) % order.length];
            localStorage.setItem('bluewatch_theme', next);
            applyTheme(next);
        }
        applyTheme(localStorage.getItem('bluewatch_theme') || 'cyberpunk');

        document.getElementById('login-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;

            try {
                const response = await fetch('/api/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });

                if (response.ok) {
                    window.location.href = '/';
                } else {
                    let msg = 'Invalid credentials';
                    try { const d = await response.json(); if (d && d.error) msg = d.error; } catch (e) {}
                    const el = document.getElementById('error-msg');
                    el.textContent = msg;
                    el.classList.add('show');
                }
            } catch (error) {
                const el = document.getElementById('error-msg');
                el.textContent = 'Could not reach the server';
                el.classList.add('show');
            }
        });
    </script>
</body>
</html>
"""
