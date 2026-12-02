"""The /mesh2 page: an empty trial page for the next mesh features. New
pieces are tried here before they move to /mesh. Not in the menu."""

MESH2_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="cyberpunk">
<head>
<script>try { document.documentElement.setAttribute('data-theme', localStorage.getItem('bluewatch_theme') || 'cyberpunk'); } catch (e) {}</script>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>BlueWatch - Mesh 2</title>
<style>
    :root {
        --bg-primary: #060410; --bg-panel: #0a0d12; --text-primary: #eaf6fa; --text-secondary: #7fa8b8; --text-muted: #45606e;
        --border-color: #16222e; --font-mono: 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', Consolas, monospace;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: var(--font-mono); background: var(--bg-primary); color: var(--text-primary); font-size: 13px; line-height: 1.5; min-height: 100vh; }
    .topbar { display: flex; align-items: center; justify-content: space-between; padding: 0.6rem 1rem; background: var(--bg-panel); border-bottom: 1px solid var(--border-color); }
    .page { padding: 1rem; max-width: 1400px; margin: 0 auto; }
    .head h1 { font-size: 1rem; font-weight: 700; }
    .note { color: var(--text-muted); font-size: 0.75rem; margin-top: 0.15rem; max-width: 60rem; }
    .x-card { background: var(--ui-card, var(--bg-panel)); border: 1px solid var(--border-color); padding: 1.2rem 1rem; color: var(--text-muted); font-size: 0.75rem; }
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
            <p class="note">Trial page for new mesh features. Nothing on trial right now; what works here moves to the Mesh page.</p>
        </div>
    </div>
    <div class="x-card">Nothing on trial right now.</div>
</div>
</body>
</html>
"""
