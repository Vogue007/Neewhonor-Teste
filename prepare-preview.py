"""Build a public, isolated static preview without the production domain or services."""
from pathlib import Path
import json
import re
import shutil

source = Path("original")
preview = Path("preview")
preview.mkdir(exist_ok=True)
for path in source.iterdir():
    if path.is_file() and (path.suffix in {".js", ".css", ".ico", ".webmanifest"} or path.name == "index.html"):
        if path.name not in {"config.js", "sw.js"}:
            shutil.copy2(path, preview / path.name)
for folder in ("assets", "models", "icons"):
    if (source / folder).is_dir():
        shutil.copytree(source / folder, preview / folder, dirs_exist_ok=True)
for required in ("index.html", "nh-lobby.js", "nh-lobby.css", "wallet.js", "models", "assets"):
    assert (preview / required).exists(), f"Missing required file: {required}"

# Deliberately do not publish CNAME, backend directories, wallet credentials or a service worker.
(preview / "config.js").write_text("window.NH_CONFIG = { supabaseUrl: '', supabaseAnonKey: '' };\n")
(preview / ".nojekyll").touch()
index = preview / "index.html"
html = index.read_text(encoding="utf-8")
html = re.sub(r'<meta property="og:(?:url|image)"[^>]*>\s*', "", html)
html = re.sub(r'<script src="https://cdn\.jsdelivr\.net/npm/mqtt@[^"]+"></script>', "", html)
html, count = re.subn(r"function needNet\(\)\{[^\n]*\}", "function needNet(){menuErr('Partidas online desativadas nesta prévia.');return false}", html)
assert count == 1, "Network guard could not be installed"
html = re.sub(r"if\('serviceWorker' in navigator&&location\.protocol==='https:'\)navigator\.serviceWorker\.register\('sw\.js'\)[^\n]*", "", html)
assert "serviceWorker.register(" not in html, "Unexpected service worker registration"
html = html.replace("</head>", """<meta name="robots" content="noindex,nofollow">
<style>
#menu #previewNotice{order:0;grid-column:1/-1;color:#ffe1a0;font-size:12px;padding:8px 10px;background:#302614;border:1px solid #a68a4d;border-radius:8px;margin:0}
#menu #wRow,#menu #refCard,#menu #bCreate,#menu #joinForm,#menu .or,#menu #bInstall,#menu #paidWeek,#nhSkins{display:none!important}
</style></head>""", 1)
html = html.replace('<div class="menu">\n<button id="bQuick"', '<div class="menu">\n<p id="previewNotice">AMBIENTE DE TESTE · Carteira, apostas e partidas online desligadas.</p>\n<button id="bQuick"', 1)
assert 'id="previewNotice"' in html
# Additional defense: no requests to production payment and matchmaking hosts.
html = html.replace("</head>", """<meta http-equiv="Content-Security-Policy" content="connect-src 'self' https://cdn.jsdelivr.net https://storage.googleapis.com https://tfhub.dev https://www.kaggle.com https://fonts.googleapis.com https://fonts.gstatic.com blob: data:"></head>""", 1)
index.write_text(html, encoding="utf-8")
manifest = preview / "manifest.webmanifest"
if manifest.exists():
    data = json.loads(manifest.read_text())
    data.update(name="NEEWHONOR — Teste", short_name="NH Teste", id="./", start_url="./?app=1", scope="./")
    manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2))
assert not (preview / "CNAME").exists()
assert not (preview / "sw.js").exists()
print("Isolated preview prepared successfully")

# GitHub Pages enabled; trigger initial preview deployment.
