"""Vista Oggi come dashboard (22/12/2026, utente: via pre-analisi e 30 giorni, che stanno solo in Posizioni): riepilogo in testa, tre schede
in ordine fisso (posizioni · mercato · oggi), "Dettagli ›" in ognuna, frasi e barre per
short aperto, long aperto, nessuna posizione, uscita imminente e dati mancanti (eseguite con node sulle funzioni vere del modello),
numeri uguali a quelli di Posizioni (radar/weekly.exits_block)."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from radar import weekly

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
NODE = shutil.which("node")


def cut(a: str, b: str) -> str:
    return T[T.index(a):T.index(b)]


def oggi() -> str:
    i = T.index('<div class="view" id="v-oggi">')
    return T[i:T.index('<div class="view"', i + 10)]


# posizioni del report pubblicato del 26/11/2026 (chiusura del 25/11): BTC short da 65.286, ETH short da 2.125
BTC = dict(side="short", entry_px=65285.7, price=60458.01, best=58951.51, trail=75763.76, atr_w=6999.27, ema21=74273.45,
           expo=0.972, capital=30000.0, pnl_pct=7.23, fund7=0.00011, flow=-1.01)
ETH = dict(side="short", entry_px=2125.33, price=1692.65, best=1623.09, trail=2310.6, atr_w=278.85, ema21=2209.08,
           expo=0.813, capital=30000.0, pnl_pct=16.57, fund7=0.00006, flow=-0.73)


def pos(d: dict, status="aperto", entry="2026-11-16", **kw) -> dict:
    d = d | kw
    return {"status": status, "side": d["side"], "entry": entry, "week": "2026-11-22", "entry_px": d["entry_px"], "price": d["price"],
            "capital": d["capital"], "pnl_pct": d["pnl_pct"], "trail": d["trail"], "reason": kw.get("reason"),
            "uscite": weekly.exits_block(**{k: d[k] for k in BTC})}


QUESTIONS = ["Come vanno le posizioni?", "Il mercato è con noi?", "Cosa succede oggi?"]


class Struttura(unittest.TestCase):
    def test_ordine_delle_domande(self):
        o = oggi()
        h = re.findall(r'<h2 class="k-h qH" id="\w+">([^<]+)</h2>', o)
        self.assertEqual(h, QUESTIONS)
        self.assertEqual(o.count('<section class="k-card q"'), 3)
        self.assertLess(o.index('id="kSum"'), o.index('id="qPos"'))                # riga-riepilogo in testa
        for x in ('id="qExit"', 'id="qExitB"', 'id="qExitM"', 'id="qPreM"', 'id="qPre"', 'id="qCone"', "Cosa dice la pre-analisi?", "Quando escono?"):
            self.assertNotIn(x, o)                                                 # uscite e pre-analisi in una sola scheda

    def test_dettagli_in_ogni_scheda(self):
        secs = oggi().split('<section class="k-card q"')[1:]
        dest = ['href="#posizioni"', 'id="qMpM"', 'href="#notizie"']
        for s, d in zip(secs, dest):
            m = re.search(r'<(a|button)[^>]*class="k-more qMore"[^>]*>Dettagli<svg', s)
            self.assertTrue(m, s[:120])
            self.assertIn(d, m.group(0))
        # i popup contengono tutto ciò che c'era (nessuna informazione tolta): uscite, pre-analisi completa, mercato
        self.assertIn('$("kPreM").onclick = qPreSheet', T)
        ps = cut("function qPreSheet() {", "// \"Il mercato è con noi?\": frase")
        for x in ("qExitAns()", "Stop mobile", "Chiusura di domenica", "Distribuzione", "Stop in utile", "window.wkDlgOpen(X, b.dataset.a",
                  "X0.kv(px)", "X0.more()", "Altri dati della pre-analisi", "Uscite di W3.2"):
            self.assertIn(x, ps)
        self.assertIn("${drBox}${cond}${sig()}${ctx}${macroBox}${macFlags}${ctxD()}${hist}${flow}${liq}", T)
        self.assertIn('$("qMpM").onclick = () => openSheet("Il mercato è con noi? · perché ogni semaforo", body)', T)
        self.assertIn('const B = kSheet(`Dove può andare BTC in ${H} giorni`, html);', T)

    def test_tocchi_testi_e_colori(self):
        css = cut("/* =====\n   SISTEMA DI COMPONENTI k-", "\n</style>")   # intestazione del blocco accorciata il 04/12 (peso della pagina)
        self.assertGreater(len(css), 6000)
        self.assertIn("min-height:44px", re.search(r"\.k-more\{[^}]*\}", css).group(0))
        for px in re.findall(r"font:[^;]*?([\d.]+)rem", css) + re.findall(r"font-size:([\d.]+)rem", css):
            self.assertGreaterEqual(float(px) * 16, 13, px)                       # testi ≥ 13 px
        # semafori: blu/arancio/grigio con simbolo; verde e rosso restano per profitto e perdita
        self.assertIn(".k-light.fav{background:var(--tint);color:#fff} .k-light.con{background:var(--orange)", css)
        self.assertIn('const KL = { favore: ["fav", "+", "a favore"], neutro: ["neu", "=", "neutro"], contro: ["con", "−", "contro"] };', T)
        self.assertIn(".mpDot.favore{background:var(--tint)} .mpDot.contro{background:var(--orange)}", T)

    def test_pre_analisi_e_30_giorni_solo_in_posizioni(self):   # 22/12/2026 (utente)
        p = cut('<div class="view" id="v-posizioni"', '<div class="view" id="v-opzioni"')
        h = re.findall(r'<h2 class="k-h qH" id="\w+">([^<]+)</h2>', p)
        self.assertEqual(h, ["Pre-analisi · prossima decisione", "Dove può andare BTC in 30 giorni?"])
        for x in ('id="qPre"', 'id="qCone"', 'id="kPreM"', 'id="kConeM"'):
            self.assertIn(x, p)
            self.assertNotIn(x, oggi())
        self.assertNotIn("pvCard", T)                                              # il vecchio rimando a Oggi non serve più

    def test_mercato_a_colpo_d_occhio(self):   # 22/12/2026: arco e sei tessere toccabili con grafico, poco testo
        self.assertIn('id="kMpL"', T)
        self.assertIn("const arco = () =>", T)
        for w in ("Ciclo", "Dollaro", "Opzioni", "Paura", "Fed", "Futures"):
            self.assertIn(f'"{w}"', T)

    def test_parole_al_posto_delle_sigle(self):
        o = cut("// ---- Oggi · funzioni comuni", "function qPreSheet() {")
        for w in ("EMA", "Trailing", "trailing", "W3.2", "OPEX", "σ"):
            self.assertNotIn(w, re.sub(r"//[^\n]*", "", o), w)
        self.assertIn('opex: "Scadenza opzioni", vix: "Paura sulle borse"', T)
        self.assertIn('replace(/\\bFOMC\\b/g, "Fed")', T)


@unittest.skipUnless(NODE, "node non disponibile")
class Frasi(unittest.TestCase):
    """Le funzioni delle schede, eseguite con node sui dati di ogni caso (stessi helper di formato della pagina)."""
    JS = "\n".join(["const window = {};", cut("const nfIT = window.nfIT", "const nfS = "), cut("const usd = ", "const css = "),
                    next(l for l in T.splitlines() if l.startswith("const artD = window.artD")),
                    cut("function qxAt(U, x) {", "(function renderWeekly() {"),
                    cut("// ---- Sistema di componenti k-", "(function renderPosLine() {")])

    def run_case(self, R: dict, px: float, band=None, mp=None) -> dict:
        js = f"const R = {json.dumps(R)}; const REF = {{ px: {px} }};\n" + self.JS + f"""
const strip = s => s.replace(/<[^>]+>/g, " ").replace(/\\s+/g, " ").trim();
const O = ASSETS_Q().filter(a => isOpenX(a[2]) && a[2].uscite && a[2].uscite.calc);
console.log(JSON.stringify({{ pos: strip(qPosHtml().split('<div class="k-list">')[0]), pos_html: strip(qPosHtml()),
  exit: strip(qExitAns()), bars: O.map(([t, , X, p]) => strip(qExitBar(t, X, p))), bars_html: O.map(([t, , X, p]) => qExitBar(t, X, p)),
  lights: qPreLights({px}).map(l => l.join(" | ")), short: qPreShort({px}, {json.dumps(band)}), card: strip(qPreHtml({px})),
  pre: strip(qPreAns({px}, "29/11", {json.dumps(band)})), mp: strip(qMpAns({json.dumps((mp or {}).get("side"))}, {json.dumps((mp or {}).get("c"))})) }}));"""
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.js"
            p.write_text(js)
            out = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_short_aperti_report_del_26_11(self):
        R = {"date": "2026-11-25", "weekly": pos(BTC), "weekly_eth": pos(ETH, entry="2026-11-09")}
        o = self.run_case(R, BTC["price"], mp={"side": "short", "c": {"favore": 1, "neutro": 3, "contro": 2}})
        # 30.000 $ × 7,23% = 2.169 $ (BTC) + 4.971 $ (ETH) = 7.140 $ su 60.000 $: gli stessi numeri del report e di Posizioni;
        # 04/12 (A2): senza il prezzo dal vivo di ETH il totale dichiara la data della chiusura usata
        self.assertEqual(o["pos"], "Risultato in tutto +$7.140 +11,9% sul capitale · ETH alla chiusura del 25/11")
        self.assertIn("Bitcoin Short dal 16/11 · ingresso $65.286 +$2.169 +7,2%", o["pos_html"])   # verso nella pillola unica (k-side)
        self.assertIn("Ethereum Short dal 09/11 · ingresso $2.125 · alla chiusura del 25/11 +$4.971 +16,6%", o["pos_html"])
        self.assertEqual(o["exit"], "Non prima di domenica 29/11, a meno che BTC salga del 25% e tocchi lo stop mobile.")
        u = R["weekly"]["uscite"]
        self.assertEqual((round(u["ema21"]["usd"]), round(u["trail"]["usd"])), (-4051, -4718))
        # barra stop ↔ prezzo ↔ uscita in profitto con la distanza in %
        self.assertEqual(o["bars"][0], "BTC $60.458 75.764 stop · +25% ~47.800 in utile sotto · −21%")
        self.assertEqual(o["bars"][1], "ETH $1.693 2.311 stop · +37% ~1.430 in utile sotto · −16%")
        self.assertIn('aria-label="BTC: prezzo $60.458, stop a $75.764 (+25,3%), in utile sotto $47.788 (−21,0%)"', o["bars_html"][0])
        self.assertEqual(o["lights"], ["Uscita di domenica | favore | lontana · BTC +23% · ETH +31%", "Distribuzione | favore | non attiva"])
        self.assertEqual(o["short"], "restano aperte")
        self.assertIn("domenica 29/11 decisione alla chiusura settimanale Domenica restano aperte: nessuna uscita è vicina.", o["card"])
        self.assertEqual(o["pre"], "Domenica 29/11 restano aperte: nessuna uscita è vicina.")
        self.assertEqual(o["mp"], "Non del tutto: 1 segnale a favore , 2 contro , 3 neutri.")

    def test_long_aperto(self):
        L = dict(BTC, side="long", entry_px=55000.0, price=60458.01, best=61000.0, trail=50000.0, ema21=56500.0, pnl_pct=9.5, flow=0.8)
        R = {"weekly": pos(L), "weekly_eth": {"status": "flat", "side": None, "week": "2026-11-22"}}
        o = self.run_case(R, L["price"], mp={"side": "long", "c": {"favore": 2, "neutro": 3, "contro": 1}})
        self.assertEqual(o["pos"], "Risultato della posizione aperta +$2.850 +9,5% sul capitale")
        self.assertIn("Ethereum · nessuna posizione prossima decisione domenica 29/11", o["pos_html"])
        self.assertEqual(o["exit"], "Non prima di domenica 29/11, a meno che BTC scenda del 17% e tocchi lo stop mobile.")
        self.assertEqual(o["bars"], ["BTC $60.458 50.000 stop · −17% 56.500 in utile · −7%"])   # la media a 21 settimane è sopra l'ingresso
        self.assertEqual(o["short"], "resta aperta")
        self.assertEqual(o["pre"], "Domenica 29/11 resta aperta: nessuna uscita è vicina.")
        self.assertEqual(o["mp"], "Per lo più sì: 2 segnali a favore , 1 contro , 3 neutri.")

    def test_nessuna_posizione(self):
        f = {"status": "flat", "side": None, "week": "2026-11-22"}
        R = {"weekly": dict(f), "weekly_eth": dict(f)}
        o = self.run_case(R, 60458.0, band={"outcome": "none"}, mp={"side": None, "c": {"favore": 0, "neutro": 6, "contro": 0}})
        self.assertEqual(o["pos"], "Nessuna posizione aperta: si aspetta il prossimo segnale.")
        self.assertEqual(o["exit"], "Nessuna posizione aperta, niente da chiudere. La prossima decisione è domenica 29/11.")
        self.assertEqual((o["bars"], o["lights"], o["short"]), ([], [], "nessun ingresso"))
        self.assertEqual(o["pre"], "Domenica 29/11 nessun ingresso: con i dati di oggi le condizioni non ci sono.")
        self.assertEqual(o["mp"], "Nessuna posizione aperta: i semafori dicono solo com'è il mercato.")
        o = self.run_case(R, 57000.0, band={"outcome": "short"})
        self.assertEqual(o["pre"], "Se domenica 29/11 chiude come oggi, scatta un segnale short: ingresso lunedì.")
        self.assertEqual(o["short"], "segnale short se chiude così")
        R["weekly"] = dict(f, status="segnale", side="short")
        self.assertEqual(self.run_case(R, 57000.0)["pos"], "Nessuna posizione aperta: lunedì BTC entra short.")

    def test_uscita_imminente(self):
        # BTC chiude sopra la media a 21 settimane: se domenica resta così esce; ETH ha già il segnale di uscita (esce lunedì)
        R = {"weekly": pos(BTC, ema21=60000.0), "weekly_eth": pos(ETH, status="uscita", entry="2026-11-09", reason="ema")}
        o = self.run_case(R, 60458.01)
        self.assertEqual(o["exit"], "ETH esce lunedì 23/11 all'apertura, per la chiusura oltre la media a 21 settimane. "
                                    "Se domenica 29/11 chiude come oggi, BTC esce in profitto: è sopra $60.000.")
        self.assertEqual(o["pre"], "ETH esce lunedì 23/11: l'uscita è già decisa. Se domenica 29/11 chiude come oggi, BTC esce.")
        self.assertIn("esce lunedì 23/11", o["pos_html"])
        self.assertEqual(o["lights"][0], "Uscita di domenica | contro | scatta per BTC")
        self.assertEqual(o["short"], "ETH esce lunedì")
        self.assertEqual(o["bars"][0], "BTC $60.458 75.764 stop · +25% 60.000 in utile · −1%")
        # vicina ma non ancora oltre: la frase e il semaforo lo dicono con la distanza
        o = self.run_case({"weekly": pos(BTC, ema21=62000.0)}, 60458.01)
        self.assertEqual(o["pre"], "Domenica 29/11 resta aperta, ma BTC è a 3% dalla soglia di uscita.")
        self.assertEqual(o["lights"][0], "Uscita di domenica | neutro | vicina · BTC +3%")
        # distribuzione attiva alla chiusura della domenica
        R = {"weekly": pos(BTC)}
        R["weekly"]["uscite"]["dist"]["attiva"] = True
        o = self.run_case(R, 60458.01)
        self.assertEqual(o["exit"], "Se domenica 29/11 resta così, BTC esce in profitto per distribuzione.")
        self.assertIn("Distribuzione | contro | attiva: BTC", o["lights"])
        self.assertEqual(o["short"], "BTC esce se chiude così")

    def test_dati_mancanti(self):
        o = self.run_case({}, 60458.0)
        self.assertEqual(o["pos"], "Dati delle posizioni non disponibili in questo momento.")
        self.assertEqual(o["exit"], "Dati delle uscite non disponibili in questo momento.")
        self.assertEqual(o["pre"], "Pre-analisi non disponibile in questo momento.")
        self.assertEqual(o["card"], "Pre-analisi non disponibile in questo momento.")
        self.assertEqual(o["mp"], "Dati del mercato non disponibili in questo momento.")
        R = {"weekly": dict(pos(BTC), uscite=None)}
        o = self.run_case(R, 60458.0)
        self.assertEqual(o["exit"], "Uscite non disponibili per BTC: vedi i Dettagli.")
        self.assertEqual(o["pos"], "Risultato della posizione aperta +$2.169 +7,2% sul capitale · ETH non compreso")   # risultato dal report (pnl_pct); 04/12 (A3): ETH mancante dichiarato
        self.assertEqual(o["bars"], [])

    def test_frasi_senza_consigli(self):
        src = cut("// ---- Oggi · funzioni comuni", "(function renderPosLine() {")
        for w in ("compra", "vendi", "conviene", "dovresti", "consiglio", "andrà", "arriverà"):
            self.assertNotIn(w, src.lower())


if __name__ == "__main__":
    unittest.main()
