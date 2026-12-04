"""build.py: monta le due anteprime autonome (variante_A.html, variante_B.html) in stato/ux-varianti/seguiti/.

Prende dal template di produzione (sola lettura) il CSS, le icone e le funzioni dei componenti k-, così l'anteprima usa gli stessi
token e gli stessi componenti; aggiunge seguiti.css e seguiti.js (la sezione nuova). I dati stanno in dati/ e si caricano a richiesta.
Uso: python3 stato/ux-varianti/seguiti/sorgenti/build.py
"""
from pathlib import Path
import re

H = Path(__file__).resolve().parent
OUT = H.parent
T = (H.parents[3] / "radar" / "dashboard_template.html").read_text()

css = T[T.index("<style>") + 7:T.index("</style>")]
sym = T[T.index("<svg", T.index("</style>")):T.index("</defs></svg>") + len("</defs></svg>")]
a = T.index("// ---- Sistema di componenti k-")
kjs = T[a:T.index("// ---- Oggi", a)]
nfit = re.search(r"const nfIT = .*?\n.*?\n", T).group(0)
kside = re.search(r"const kSide = .*?\n", T).group(0)
dlg = re.search(r'<dialog class="dlg" id="sheet".*?</dialog>', T).group(0)

SHIM = """
const $ = id => document.getElementById(id);
window.toggleTheme = () => { const r = document.documentElement; r.dataset.theme = r.dataset.theme === "dark" ? "light" : "dark"; };
// popup unico (#sheet), versione ridotta di openSheet del template: stessa struttura e stesse classi
window.kSheet = (title, html) => { const d = $("sheet"), b = $("sheetB"); $("sheetT").textContent = title; if (!d.open) d._back = document.activeElement;
  b.innerHTML = html; if (!d.open) d.showModal(); d.scrollTop = 0; $("sheetX").focus({ preventScroll: true }); return b; };
addEventListener("DOMContentLoaded", () => { const d = $("sheet"); $("sheetX").onclick = () => d.close();
  d.addEventListener("click", e => { if (e.target === d) d.close(); });
  d.addEventListener("close", () => { const k = d._back; d._back = null; if (k && k.isConnected) k.focus({ preventScroll: true }); }); });
"""

PAGE = """<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Geist+Mono:wght@400;500;600&display=swap">
<title>Anteprima · Wallet seguiti · variante __VAR__</title>
<script>(function () { var t = new URLSearchParams(location.search).get("tema"); document.documentElement.dataset.theme = t === "dark" || t === "light" ? t : (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); })();</script>
<style>__CSS__
/* ---- sezione nuova ---- */
__SG__</style></head><body>
__SYM__
<div class="shell">
<aside class="side">
  <span class="logo"><svg viewBox="0 0 64 64"><use href="#mark"/></svg><span><b>radar<span>signal</span></b><small>anteprima</small></span></span>
  <div class="pvBar"><span class="pvTag">Wallet seguiti · variante</span>
    <div class="seg"><a class="b" href="variante_A.html"__CA__>A · blocchi</a><a class="b" href="variante_B.html"__CB__>B · tre viste</a></div>
    <button type="button" class="reload themeB" title="Tema chiaro o scuro" aria-label="Cambia tema chiaro o scuro" onclick="toggleTheme()"><svg viewBox="0 0 24 24" aria-hidden="true"><use href="#i-theme"/></svg></button>
    <span class="pvTag">Questa colonna è solo dell'anteprima: nel sito qui c'è il menu.</span></div>
</aside>
<div class="app">
  <header class="mbar"><span class="logo"><svg viewBox="0 0 64 64"><use href="#mark"/></svg></span>
    <span class="pvM"><a href="variante_A.html"__CA__>A</a><a href="variante_B.html"__CB__>B</a><button type="button" class="reload themeB" aria-label="Cambia tema chiaro o scuro" onclick="toggleTheme()"><svg viewBox="0 0 24 24" aria-hidden="true"><use href="#i-theme"/></svg></button></span></header>
  <div class="view" id="v-seguiti"></div>
</div></div>
__DLG__
<script>
__SHIM__
__NFIT____KSIDE__
__KJS__
window.SG_VAR = "__VAR__";
__JS__
</script></body></html>
"""

for v in "AB":
    cur = ' aria-current="page"'
    html = (PAGE.replace("__CSS__", css).replace("__SG__", (H / "seguiti.css").read_text()).replace("__SYM__", sym).replace("__DLG__", dlg)
            .replace("__SHIM__", SHIM).replace("__NFIT__", nfit).replace("__KSIDE__", kside).replace("__KJS__", kjs)
            .replace("__JS__", (H / "seguiti.js").read_text()).replace("__VAR__", v)
            .replace("__CA__", cur if v == "A" else "").replace("__CB__", cur if v == "B" else ""))
    (OUT / f"variante_{v}.html").write_text(html)
    print(f"variante_{v}.html", len(html))
