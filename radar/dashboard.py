"""Genera la dashboard statica (site/index.html) con i dati di Oggi incorporati e i file JSON delle pagine secondarie accanto."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = Path(__file__).with_name("dashboard_template.html")
PAGES = Path(__file__).with_name("pages")   # pagine separate: Liquidazioni (spenta: LIQ_ON nel template), Book (spento: BOOK_ON), Wallet reale (wallet.html), wallet Hyperliquid (in pausa, hyperliquid.html); HTML + script che si registra in window.PAGES
# Pagine spente: il file resta in radar/pages ma entra in index.html solo se il suo interruttore nel template è acceso
# (`const BOOK_ON = true;`). Hyperliquid non ha interruttore nel template (pagina in pausa, senza voce di menu): per riaccenderla
# serve `const HL_ON = true;` nel template e la sua voce in VIEWS / PAGE_OF. Le pagine senza interruttore entrano sempre.
INTERRUTTORI = {"book.html": "BOOK_ON", "liquidazioni.html": "LIQ_ON", "hyperliquid.html": "HL_ON"}
BRAND = ROOT / "brand"
# Wallet seguiti (#seguiti): codice in radar/pages/seguiti.{js,css} e dati in data/seguiti/ (radar/seguiti.py, ogni ora), pubblicati
# come file a parte accanto a index.html (site/seguiti.js, site/seguiti/*.json) e scaricati solo aprendo la sezione (sgLoad nel template)
SEGUITI_DATI = ROOT / "data" / "seguiti"
SEGUITI_ANALISI = ROOT / "research" / "wallet_seguiti"   # analisi descrittive scritte (campo "analisi" di elenco.json)
WALLET_CONFIG = Path(__file__).with_name("wallet_config.json")   # Wallet reale: URL Supabase e chiave pubblica (supabase_config)
NOTE_HTML = re.compile(r"^<!--(?!__).*?-->\n?", re.S | re.M)   # commenti a inizio riga; resta il segnaposto delle pagine
NOTE_CSS = re.compile(r"^/\*(?:(?!\*/).)*\*/[ \t]*\n", re.S | re.M)   # commenti che occupano righe intere, solo dentro <style>
NOTE_JS = re.compile(r"^[ \t]*//[^\n]*\n", re.M)   # righe che sono solo un commento, solo dentro <script>
CONFRONTO_DATI = Path(__file__).with_name("confronto")   # Confronto strategie: dati fissi (research/libro_strategie/sito.py)
POPEYE_DATI = Path(__file__).with_name("popeye_dati")   # Popeye: sue operazioni (a mano, dai post) ed esito del test; lo stato dal vivo è data/popeye_carta.json
MANIFEST = {
    "name": "RadarSignal", "short_name": "RadarSignal",
    "description": "Segnali e analisi su crypto e mercati", "start_url": "./#oggi", "display": "standalone",
    "background_color": "#f4f5f7", "theme_color": "#f4f5f7",
    "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"}],
}

HEAD = """<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
<meta name="theme-color" content="#f4f5f7">
<meta name="color-scheme" content="light dark">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="description" content="RadarSignal: segnali e analisi su crypto e mercati">
<meta name="apple-mobile-web-app-title" content="RadarSignal">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="icon" type="image/svg+xml" href="icon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="manifest" href="manifest.webmanifest">
</head>
<body>
"""


_SCRIPT_ESC = {"<": "\\u003c", ">": "\\u003e", "&": "\\u0026", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def senza_note(t: str) -> str:
    """Toglie dal file pubblicato i commenti che servono solo a chi legge il sorgente (circa 9 KB di CSS e 26 KB di JS)."""
    t = re.sub(r"<style>.*?</style>", lambda m: NOTE_CSS.sub("", m.group()), NOTE_HTML.sub("", t), flags=re.S)
    return re.sub(r"<script>.*?</script>", lambda m: NOTE_JS.sub("", m.group()), t, flags=re.S)


def json_in_script(o) -> str:
    """JSON da incollare dentro <script> nell'HTML: nessun "<", ">", "&", U+2028/U+2029 grezzo, quindi un testo esterno
    (titolo RSS con "</script>" o "<!--") non può chiudere il blocco né eseguire codice. Letto da JS o json.loads dà lo stesso valore.
    Unica via per i segnaposto /*__DATA__*/, /*__SUPABASE__*/ e /*__BUILD__*/ (tests/test_sicurezza_html.py)."""
    return re.sub(r"[<>&\u2028\u2029]", lambda m: _SCRIPT_ESC[m.group()], json.dumps(o, default=str))


def render(report: dict, out: Path | None = None, standalone: bool = True) -> Path:
    out = out or ROOT / "site" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    # nell'interfaccia solo la strategia in uso (W3.2): conti su carta e candidati della ricerca restano fuori dalla pagina
    report = {k: v for k, v in report.items() if k not in ("paper", "lab")}
    jf = ROOT / "data" / "journal.json"  # registro dei trade reali via Telegram (radar/journal.py)
    if "journal" not in report and jf.exists():
        from .journal import averages, load
        j = load()
        report = dict(report, journal={"trades": j["trades"], "avg": averages(j)})
    if "journal" in report and "rvm" not in report["journal"]:   # "Reale contro modello" della pagina Movimenti
        from .journal import real_vs_model
        report = dict(report, journal=dict(report["journal"], rvm=real_vs_model(report["journal"])))
    if "limiti" not in report and report.get("weekly"):   # allarme "fuori dal backtest" (radar/limiti.py): solo calcolo
        from .limiti import status
        try:
            report = dict(report, limiti=status({"BTC": report.get("weekly"), "ETH": report.get("weekly_eth")}, report.get("journal")))
        except Exception as e:  # noqa: BLE001
            print(f"[dashboard] limiti storici non calcolati: {e!r}")
    if "scout" not in report and (ROOT / "data" / "wallet_picks.json").exists():   # balene del giorno (radar/scout.py)
        from .scout import summary
        report = dict(report, scout=summary(ROOT / "data"))
    tpl = TEMPLATE.read_text()
    report, files = split(report, liq_on=re.search(r"^\s*const LIQ_ON = true\b", tpl, re.M) is not None)
    sg = pubblica_seguiti(out.parent)
    if sg:
        report["_seguiti"] = sg
    cf = pubblica_confronto(out.parent)
    if cf:
        report["_confronto"], report["_confronto_dati"] = cf
    po = pubblica_popeye(out.parent)
    if po:
        report["_popeye"], report["_popeye_dati"] = po
    mk = pubblica_mercati(out.parent)
    if mk:
        report["_mercati"], report["_mercati_dati"] = mk
    sb = json_in_script(supabase_config())
    tpl, codice = parti_a_parte(tpl)   # codice di Scanner e Grafico (marcatori /*@parte:…*/ nel template)
    tpl = senza_note(tpl)       # note di sviluppo del template: ~5 KB che chi legge non vede
    report["_js"] = {}
    for k, body in codice.items():
        files[f"{k}.js"] = body
        report["_js"][k] = f"{k}.js?v={_impronta(body)}"
    inline, report["_pg"] = [], {}
    for f in pagine_accese(tpl):
        if f.name not in PAGINE_A_PARTE:
            inline.append(f.read_text())
            continue
        segnaposto, body = pagina_a_parte(f.read_text().replace("/*__SUPABASE__*/null", sb))
        inline.append(segnaposto)
        files[f"{f.stem}.js"] = body
        report["_pg"][f.stem] = f"{f.stem}.js?v={_impronta(body)}"
    report["_pgDep"] = {k: [d for d in PAGINE_A_PARTE[f"{k}.html"] if d in report["_pg"]] for k in report["_pg"]}
    # file secondari accanto a index.html (prima della pagina: chi apre la pagina nuova trova già i suoi file)
    for name, body in files.items():
        (out.parent / name).write_text(body, encoding="utf-8")
    html = tpl.replace("<!--__PAGES__-->", "\n".join(inline))
    html = html.replace("/*__SUPABASE__*/null", sb)
    html = html.replace("/*__BUILD__*/null", json_in_script(build_info()))
    html = html.replace("/*__DATA__*/null", json_in_script(report), 1)   # per ultimo: un testo esterno uguale a un segnaposto resta testo
    out.write_text((HEAD + html + "\n</body>\n</html>\n") if standalone else html)
    if standalone:
        for name in ("icon.svg", "favicon-32.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png"):
            shutil.copy(BRAND / name, out.parent / name)
        (out.parent / "manifest.webmanifest").write_text(json.dumps(MANIFEST, indent=1))
    return out


def pubblica_mercati(site: Path, dati: Path | None = None) -> tuple[str, dict] | None:
    """Mercati (scheda dello Scanner, 29/12/2026): site/mercati.js e site/mercati/{ora,grafici}.json, dalla fotografia oraria di radar/mercati.py (data/mercati_ora.json, fuori dal
    repository). Se in questo giro manca, la pagina c'è lo stesso e lo dichiara: meglio che dati vecchi senza dirlo."""
    try:
        body = _js_stile((PAGES / "mercati.css").read_text(encoding="utf-8")) + (PAGES / "mercati.js").read_text(encoding="utf-8")
        (site / "mercati.js").write_text(body, encoding="utf-8")
    except OSError as e:
        print(f"[dashboard] Mercati non pubblicato: {e!r}")
        return None
    v = None
    try:
        d = json.loads(((dati or ROOT / "data") / "mercati_ora.json").read_text(encoding="utf-8"))
        testi = {k: json.dumps(x, ensure_ascii=False, separators=(",", ":")) for k, x in (("grafici", d.pop("grafici")), ("ora", d))}
        (site / "mercati").mkdir(parents=True, exist_ok=True)
        for k, t in testi.items():
            (site / "mercati" / f"{k}.json").write_text(t, encoding="utf-8")
        v = _impronta("".join(testi.values()))
    except (OSError, ValueError, KeyError) as e:
        print(f"[dashboard] Mercati senza dati in questo giro: {e!r}")
    return f"mercati.js?v={_impronta(body)}", {"v": v}


def pubblica_popeye(site: Path) -> tuple[str, dict] | None:
    """Popeye (voce di «Altro», 29/12/2026): site/popeye.js e site/popeye/{operazioni,test,carta}.json. Senza operazioni o test la voce resta
    nascosta; senza lo stato dal vivo (radar/popeye.py) la pagina c'è lo stesso. Gli avvisi in coda non si pubblicano."""
    try:
        f = {k: json.loads((POPEYE_DATI / f"{k}.json").read_text(encoding="utf-8")) for k in ("operazioni", "test")}
        body = _js_stile((PAGES / "popeye.css").read_text(encoding="utf-8")) + (PAGES / "popeye.js").read_text(encoding="utf-8")
        try:
            carta = json.loads((ROOT / "data" / "popeye_carta.json").read_text(encoding="utf-8"))
            f["carta"] = {k: carta[k] for k in ("avvio", "aggiornato", "flussi", "livelli", "chiuse", "riepilogo")}
        except (OSError, ValueError, KeyError) as e:
            print(f"[dashboard] Popeye senza stato dal vivo: {e!r}")
        (site / "popeye").mkdir(parents=True, exist_ok=True)
        testi = {k: json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in f.items()}
        for k, t in testi.items():
            (site / "popeye" / f"{k}.json").write_text(t, encoding="utf-8")
        (site / "popeye.js").write_text(body, encoding="utf-8")
        return f"popeye.js?v={_impronta(body)}", {"v": _impronta("".join(testi.values())), "carta": "carta" in f}
    except (OSError, ValueError, KeyError) as e:
        print(f"[dashboard] Popeye non pubblicato: {e!r}")
        return None


def pubblica_confronto(site: Path) -> tuple[str, dict] | None:
    """Confronto strategie (voce di «Altro», 23/12/2026): site/confronto.js (CSS e JS di radar/pages/confronto.*) e site/confronto/
    (radar/confronto/, dati fissi da research/libro_strategie/sito.py). Ritorna ("confronto.js?v=impronta", {"v": impronta dei dati})
    o None se manca qualcosa: la voce resta nascosta e il resto del sito si pubblica lo stesso."""
    js, css = PAGES / "confronto.js", PAGES / "confronto.css"
    try:
        dati = (CONFRONTO_DATI / "confronto.json").read_text(encoding="utf-8")
        n = len(json.loads(dati)["S"])
        if not n:
            return None
        shutil.copytree(CONFRONTO_DATI, site / "confronto", dirs_exist_ok=True)
        body = _js_stile(css.read_text(encoding="utf-8")) + js.read_text(encoding="utf-8")
        (site / "confronto.js").write_text(body, encoding="utf-8")
        return f"confronto.js?v={_impronta(body)}", {"v": _impronta(dati)}
    except (OSError, ValueError, KeyError) as e:
        print(f"[dashboard] Confronto strategie non pubblicato: {e!r}")
        return None


def pubblica_seguiti(site: Path, dati: Path | None = None) -> str | None:
    """Wallet seguiti: site/seguiti.js (CSS di radar/pages/seguiti.css + JS di radar/pages/seguiti.js) e site/seguiti/ con
    elenco.json, <indirizzo>.json, analisi_<indirizzo>.json (solo se elenco.json indica un file di research/wallet_seguiti/) e,
    se ci sono, validita.json (radar/seguiti_check.py), confronto.json e copia_carta.json.
    Ritorna "seguiti.js?v=impronta" (il template lo scarica alla prima apertura di #seguiti) o None se manca qualcosa:
    un errore qui non ferma la pubblicazione del resto del sito."""
    dati = dati or SEGUITI_DATI
    js, css = PAGES / "seguiti.js", PAGES / "seguiti.css"
    try:
        elenco = json.loads((dati / "elenco.json").read_text(encoding="utf-8"))
        if not (js.exists() and css.exists() and isinstance(elenco, list)):
            return None
        cart = site / "seguiti"
        cart.mkdir(parents=True, exist_ok=True)
        pubblicato = []
        for v in elenco:
            a = str((v or {}).get("indirizzo", "")).lower()
            if not re.fullmatch(r"0x[0-9a-f]{40}", a):
                continue
            v = dict(v, indirizzo=a)
            if (dati / f"{a}.json").exists():
                shutil.copy(dati / f"{a}.json", cart / f"{a}.json")
            else:
                v.pop("riepilogo", None)   # nessun file da aprire: l'elenco lo mostra come "dati non ancora raccolti"
            src = SEGUITI_ANALISI / Path(str(v.pop("analisi", "") or "")).name
            if src.suffix == ".json" and src.is_file():
                shutil.copy(src, cart / f"analisi_{a}.json")
                v["analisi"] = f"analisi_{a}.json"
            pubblicato.append(v)
        (cart / "elenco.json").write_text(json.dumps(pubblicato, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        # facoltativi: validità giornaliera e proposte (radar/seguiti_check.py), confronto fra i wallet (radar/seguiti.py,
        # scrivi_confronto) e copia sulla carta (radar/copia_carta.py, 21/12/2026)
        for nome in ("validita.json", "confronto.json", "copia_carta.json"):
            if (dati / nome).is_file():
                shutil.copy(dati / nome, cart / nome)
        body = (f"(function(){{var s=document.createElement('style');s.textContent={json.dumps(css.read_text(encoding='utf-8'))};"
                f"document.head.appendChild(s);}})();\n" + js.read_text(encoding="utf-8"))
        (site / "seguiti.js").write_text(body, encoding="utf-8")
        return f"seguiti.js?v={hashlib.sha1(body.encode()).hexdigest()[:10]}"
    except (OSError, ValueError) as e:
        print(f"[dashboard] Wallet seguiti non pubblicati: {e!r}")
        return None


# ---- prima apertura leggera (07/12/2026): oltre ai dati, anche il codice delle viste secondarie sta in file a parte accanto a index.html.
# 1) Pagine di radar/pages in PAGINE_A_PARTE (Wallet, Profilo): in index.html resta solo la sezione vuota con il riquadro di stato
#    (id="lzPg_<nome>"); <nome>.js porta markup, CSS e script della pagina e la scarica il router alla prima apertura (pgView nel
#    template), prima le dipendenze (il Profilo usa window.WalletAPI della pagina Wallet). R._pg = {nome: "nome.js?v=impronta"}.
# 2) Codice del template tra /*@parte:<k>*/ e /*@fine:<k>*/ (JS nello <script>, CSS nello <style>): va in <k>.js e lo scarica
#    lazyData(k) insieme a <k>.json (stesso riquadro "Caricamento…" e Riprova di lazyView). R._js = {k: "k.js?v=impronta"}.
PAGINE_A_PARTE = {"wallet.html": (), "profilo.html": ("wallet",)}   # pagina → pagine da caricare prima
PARTE = re.compile(r"/\*@parte:(\w+)\*/(.*?)/\*@fine:\1\*/", re.S)


def _impronta(body: str) -> str:
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:10]


def _js_stile(css: str) -> str:
    """Script che aggiunge il CSS in fondo al body: dopo lo <style> della pagina, come quando era incollato lì."""
    return f"(function(){{var s=document.createElement('style');s.textContent={json.dumps(css)};document.body.appendChild(s);}})();\n" if css.strip() else ""


def parti_a_parte(template: str) -> tuple[str, dict[str, str]]:
    """(template senza le parti marcate, {k: contenuto di k.js}). CSS o JS secondo dove sta il marcatore (dentro <style> o no)."""
    css, js = {}, {}
    for m in PARTE.finditer(template):
        prima = template[:m.start()]
        in_style = prima.rfind("<style") > prima.rfind("</style>")
        (css if in_style else js).setdefault(m.group(1), []).append(m.group(2))
    out = PARTE.sub(lambda m: f"/*@{m.group(1)}: file a parte*/", template)
    return out, {k: _js_stile("\n".join(css.get(k, []))) + "\n".join(js.get(k, [])) for k in sorted(set(css) | set(js))}


def pagina_a_parte(txt: str) -> tuple[str, str]:
    """(segnaposto per index.html, contenuto di <nome>.js) di una pagina di radar/pages: markup, CSS e script."""
    css = "\n".join(re.findall(r"<style>(.*?)</style>", txt, re.S))
    js = "\n".join(re.findall(r"<script>(.*?)</script>", txt, re.S))
    markup = re.sub(r"<style>.*?</style>|<script>.*?</script>|<!--.*?-->", "", txt, flags=re.S).strip()
    m = re.match(r'<div class="view" id="v-(\w+)" hidden>', markup)
    if not m:
        raise ValueError("pagina senza <div class=\"view\" id=\"v-…\" hidden> in testa")
    v = m.group(1)
    segnaposto = f'<div class="view" id="v-{v}" hidden><div class="card lzBox" id="lzPg_{v}" role="status" hidden></div></div>'
    inserisci = (f"(function(){{var o=document.getElementById({json.dumps('v-' + v)}),t=document.createElement('template');t.innerHTML={json.dumps(markup)};"
                 f"var n=t.content.firstElementChild;if(o){{n.hidden=o.hidden;o.parentNode.replaceChild(n,o);}}else document.body.appendChild(n);}})();\n")
    return segnaposto, _js_stile(css) + inserisci + js


def pagine_accese(template: str) -> list[Path]:
    """File di radar/pages da incollare nella pagina, in ordine alfabetico: quelli senza interruttore e quelli con l'interruttore
    acceso nel template (INTERRUTTORI). Le pagine spente non pesano su index.html."""
    if not PAGES.exists():
        return []
    def acceso(nome: str) -> bool:
        sw = INTERRUTTORI.get(nome)
        return sw is None or re.search(rf"^\s*const {sw} = true\b", template, re.M) is not None
    return [f for f in sorted(PAGES.glob("*.html")) if acceso(f.name)]


def build_info() -> dict:
    """Versione mostrata nel Profilo: commit corto del codice (GITHUB_SHA nel workflow, altrimenti git locale; None se non disponibile)."""
    sha = os.environ.get("GITHUB_SHA", "").strip()[:7] or None
    if not sha:
        import subprocess
        try:
            r = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=3)
            sha = r.stdout.strip() or None if r.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            sha = None
    return {"commit": sha}


def supabase_config() -> dict | None:
    """Accesso del Wallet reale (radar/pages/wallet.html, supabase/LEGGIMI.md): URL del progetto e chiave anon/publishable da
    radar/wallet_config.json (override: RADAR_SUPABASE_URL e RADAR_SUPABASE_ANON, entrambe), pubblica per design
    (la sicurezza la dà la Row Level Security di supabase/schema.sql). Mai la chiave service_role. None = Wallet non configurato."""
    url, anon = os.environ.get("RADAR_SUPABASE_URL", "").strip(), os.environ.get("RADAR_SUPABASE_ANON", "").strip()
    if not (url and anon) and WALLET_CONFIG.exists():   # file pubblico nel repo; le variabili d'ambiente, se presenti, lo sostituiscono
        try:
            c = json.loads(WALLET_CONFIG.read_text())
            url, anon = str(c.get("url") or "").strip(), str(c.get("anon") or "").strip()
        except (ValueError, OSError) as e:
            print(f"[dashboard] radar/wallet_config.json non leggibile: {e!r}")
            return None
    if not (url.startswith("https://") and anon):
        return None
    if _secret_key(anon):
        print("[dashboard] RADAR_SUPABASE_ANON contiene una chiave segreta (service_role): Wallet lasciato non configurato")
        return None
    return {"url": url.rstrip("/"), "anon": anon}


def _secret_key(k: str) -> bool:
    """True per le chiavi che non devono mai finire nella pagina: sb_secret_… o JWT con ruolo service_role."""
    if k.startswith("sb_secret_"):
        return True
    parts = k.split(".")
    if len(parts) == 3:
        import base64
        try:
            body = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
            return body.get("role") != "anon"
        except Exception:  # noqa: BLE001
            return False
    return False


# ---- pagina leggera (26/11/2026): nella pagina restano i dati di Oggi e di Posizioni; i dati pesanti delle pagine secondarie vanno
# in file JSON accanto a index.html, che la pagina scarica alla prima apertura di quella pagina (window.lazyData nel template) e
# unisce in R. Ogni file è una "toppa" con la stessa forma del report: {"livelli": {"serie": ...}} si unisce in R.livelli.serie.
# R._lazy = {pagina: "file.json?v=impronta"}: l'impronta del contenuto evita di unire un file vecchio rimasto in cache a una pagina
# nuova. resto.json raccoglie ciò che la pagina non usa (resta pubblicato, nessuna pagina lo scarica).
LAZY_FILES = {"grafico": "grafico.json", "scanner": "scanner.json", "movimenti": "movimenti.json", "notizie": "news.json", "opzioni": "opzioni.json"}
RESTO = ("equity", "trades", "series", "scout", "orderbook",   # non letti dalla pagina (scout: pagina Wallet in pausa)
         "stats", "liqsources", "uscite_carta")   # 07/12/2026: nessuna vista li legge (uscite_carta: registro sulla carta, fuori dal tool)
LIQMAP_KEEP = ("price", "sources", "as_of", "ts")   # liqmap: Oggi legge solo prezzo e fonti (REF); il resto serve solo a Liquidazioni (spenta)
CHART_KEEP = 5   # weekly[_eth].chart: la pagina legge l'ultima chiusura e la SMA 40 di 4 settimane fa (condsHtml)…
CHART_POS = 60   # …e le chiusure con la data per il grafico della posizione (22/12/2026)


def _is_noi(n: dict) -> bool:
    """Stessa regola di isNoi nel template: notizie "per noi" (le uniche che servono a Oggi)."""
    return n.get("group") == "noi" if n.get("group") else n.get("level") != "basso"


def split(report: dict, liq_on: bool = False) -> tuple[dict, dict[str, str]]:
    """(report per la pagina, {nome file: contenuto JSON}). Non modifica il report ricevuto.
    liq_on: pagina Liquidazioni accesa (LIQ_ON nel template): liqmap resta intera nella pagina."""
    r, files, resto = dict(report), {}, {}
    lazy = {k: {} for k in LAZY_FILES}

    def dump(o) -> str:
        return json.dumps(o, default=str, separators=(",", ":"))

    for k in RESTO:
        if k in r:
            resto[k] = r.pop(k)
    if not liq_on and isinstance(r.get("liqmap"), dict):
        lq = r["liqmap"]
        r["liqmap"] = {k: v for k, v in lq.items() if k in LIQMAP_KEEP}
        if len(r["liqmap"]) < len(lq):
            resto["liqmap"] = {k: v for k, v in lq.items() if k not in LIQMAP_KEEP}
    s = resto.get("series")
    if isinstance(s, dict) and s.get("date"):
        r["series_start"] = s["date"][0]   # prima data dello storico giornaliero (simulatore senza W3.2)
    if isinstance(r.get("livelli"), dict) and "serie" in r["livelli"]:   # candele 1D del Grafico
        r["livelli"] = dict(r["livelli"])
        lazy["grafico"]["livelli"] = {"serie": r["livelli"].pop("serie")}
    if "livelli_famiglie" in r:   # famiglie di livelli informativi (radar/livelli_famiglie.py): servono solo al Grafico
        lazy["grafico"]["livelli_famiglie"] = r.pop("livelli_famiglie")
    r.pop("dwell_levels", None)   # i Dwell Levels non si disegnano più (01/01/2027: nel Grafico solo «Dwell formula»); restano in data/ per avvisi e Infraday
    gf = PAGES / "grafico_famiglie.js"   # il loro selettore: codice a parte, scaricato da renderChart (R._gxf)
    if gf.exists():
        files[gf.name] = gf.read_text(encoding="utf-8")
        r["_gxf"] = f"{gf.name}?v={hashlib.sha1(files[gf.name].encode()).hexdigest()[:10]}"
    mk = r.pop("opzioni_mercato", None)   # mercato delle opzioni (radar/opzioni_mercato.py, 23/12/2026): serve solo alla pagina Opzioni
    if mk:
        lazy["opzioni"]["opzioni_mercato"] = mk
        r["opz_costo"] = ((mk.get("BTC") or {}).get("costo") or {}).get("stato")   # «care»: una parola per il contratto pronto
    for k in ("scanner", "trx_carta", "scommesse", "emergenti_carta", "flussi"):
        if k in r:
            lazy["scanner"][k] = r.pop(k)
    for key in ("weekly", "weekly_eth"):
        W = r.get(key)
        if not isinstance(W, dict):
            continue
        W = r[key] = dict(W)
        if isinstance(W.get("chart"), dict):
            resto.setdefault(key, {})["chart"] = W["chart"]
            W["chart"] = {k: v[-(CHART_POS if k in ("c", "d") else CHART_KEEP):] if isinstance(v, list) else v for k, v in W["chart"].items()}
        H = W.get("history")
        if isinstance(H, dict):
            H = W["history"] = dict(H)
            for k in ("eq_dates", "eq1", "eq2"):
                if k not in H:
                    continue
                v = H.pop(k)
                if key == "weekly" and k in ("eq_dates", "eq1"):   # equity giornaliera: simulatore e Dettagli in Movimenti
                    lazy["movimenti"].setdefault("weekly", {}).setdefault("history", {})[k] = v
                else:
                    resto.setdefault(key, {}).setdefault("history", {})[k] = v
    # eventi e notizie sulle azioni seguite (radar/eventi_azioni.py, 21/12/2026): ~75 KB che servono solo alla pagina Notizie
    eventi = r.pop("eventi_azioni", None)
    if isinstance(eventi, dict):   # estratto minimo per la riga di Oggi (eaToday): eventi ad alto impatto fino a domani
        import datetime as _dt
        try:   # «oggi» = giorno dell'aggiornamento del blocco (UTC); se manca, la data di sistema
            oggi = _dt.date.fromisoformat(str(eventi.get("aggiornato_il") or "")[:10])
        except ValueError:
            oggi = _dt.datetime.now(_dt.timezone.utc).date()
        lim = oggi + _dt.timedelta(days=1)
        vicini = [e for e in eventi.get("prossimi") or [] if isinstance(e, dict) and e.get("impatto") == "alto"
                  and str(e.get("data") or "9999") <= lim.isoformat()]
        if vicini:
            tk = {t for e in vicini for t in (e.get("tickers") or [])}
            r["eventi_azioni"] = {"estratto": True, "prossimi": vicini,
                                  "titoli": [{"ticker": t.get("ticker"), "perche": t.get("perche")}
                                             for t in eventi.get("titoli") or [] if isinstance(t, dict) and t.get("ticker") in tk]}
    if isinstance(r.get("news"), list):   # Oggi usa solo le notizie "per noi"; la pagina Notizie le scarica tutte da news.json
        lazy["notizie"] = {"news": r["news"], "calendar": r.get("calendar", []), "banks": r.get("banks", [])}
        if eventi is not None:
            lazy["notizie"]["eventi_azioni"] = eventi
        r["news"] = [n for n in r["news"] if isinstance(n, dict) and _is_noi(n)]
    else:   # news.json c'è sempre: la pagina lo ricarica ogni 10 minuti
        body = {"news": [], "calendar": r.get("calendar", []), "banks": r.get("banks", [])}
        if eventi is not None:
            body["eventi_azioni"] = eventi
        files["news.json"] = dump(body)
    r["_lazy"] = {}
    for k, body in lazy.items():
        if not body:
            continue
        txt = dump(body)
        files[LAZY_FILES[k]] = txt
        r["_lazy"][k] = f"{LAZY_FILES[k]}?v={hashlib.sha1(txt.encode()).hexdigest()[:10]}"
    r.pop("alc", None)   # indicatore ALC tolto il 14/12/2026 (lezione 147): un report vecchio che lo contiene non lo porta in pagina
    # vista Breve tolta il 14/12/2026: monitor, grafico e registro delle previsioni di breve non vanno più in pagina né in
    # grafico_breve.json (un report vecchio che li contiene li porta solo in resto.json). Il registro delle operazioni brevi sta in
    # Posizioni e legge il diario (report["journal"], data/journal.json), non report["breve"]
    for k in ("breve", "grafico_breve", "previsioni_breve"):
        if k in r:
            resto[k] = r.pop(k)
    files["resto.json"] = dump(resto)
    return r, files
