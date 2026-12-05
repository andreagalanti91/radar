"""Rimonta le due anteprime autonome: CSS base e componenti k- copiati dal template (sola lettura), CSS/JS della card (prefisso fs-),
dati veri da ../dati.json inseriti nella pagina (si apre anche da file://)."""
from pathlib import Path
import re
H = Path(__file__).resolve().parent; ROOT = H.parents[3]; OUT = H.parent
tpl = (ROOT / "radar/dashboard_template.html").read_text().splitlines()
base = "\n".join(tpl[9:47])                                 # :root chiaro/scuro, reset, body
sel = [i for i, l in enumerate(tpl[860:1000], 860) if ".k-" in l and "#v-" not in l and "#wk" not in l and "#pv" not in l]
k = "\n".join(tpl[i] + (tpl[i + 1] if tpl[i].count("{") != tpl[i].count("}") else "") for i in sel)   # regole su due righe
css = base + "\n" + k + "\n" + (H / "fs.css").read_text()
js = (H / "fs.js").read_text(); data = (OUT / "dati.json").read_text()
for var, title in (("A", "barre sulla soglia"), ("B", "grafico orario")):
    html = f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Anteprima · Funding e flussi · variante {var}</title>
<script>(function(){{var t=new URLSearchParams(location.search).get("tema");document.documentElement.dataset.theme=t==="dark"||t==="light"?t:(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");}})();</script>
<style>
{css}
</style></head>
<body><main class="app fs-app"><p class="fs-pv">Anteprima {var} · {title} · dati veri del repository · solo informativo</p><section id="fsCard" class="k-card"></section></main>
<script>window.FS_VAR="{var}";window.FS_DATA={data};</script>
<script>
{js}
</script></body></html>
"""
    (OUT / f"variante_{var}.html").write_text(html)
    print(var, len(html.encode()), "byte")
