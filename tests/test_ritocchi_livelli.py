"""Ritocchi dei livelli dopo la verifica sul sito del 05/12/2026 (stato/STATO-livelli-sotto-prezzo.md, «Verifica sul sito»):
1) pre-analisi: «Contesto, non segnale: decide W3.2.» una volta sola anche quando la nota del server la contiene già;
2) pre-analisi: distanza dei livelli dal prezzo di riferimento del Grafico (REF.px, live), non da quello dell'aggiornamento;
3) Grafico: etichette dei livelli fuori dall'asse dei prezzi (non coprono i numeri dell'asse), senza sovrapporsi fra loro, nessun
   supporto o resistenza senza etichetta; linee che cadrebbero nella fascia dei volumi non disegnate (riquadro ▼/▲).
La nota di radar/livelli.py (punto 4) è in tests/test_livelli.py (test_nota_fissa)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar/dashboard_template.html").read_text()
NODE = shutil.which("node")
CNS = "Contesto, non segnale: decide W3.2."


def block(start: str, end: str) -> str:
    i = T.index(start)
    return T[i:T.index(end, i)]


def run_node(js: str):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "x.js"
        p.write_text(js)
        out = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


PV = block("  const fasc = o =>", "  const ctx = TD && IT.length ?")
STUB = """const nfIT = x => String(Math.round(x)); const usd = x => "$" + Math.round(x); const escS = t => String(t);
const pc1 = x => (x > 0 ? "+" : "") + x.toFixed(1) + "%"; const pP = x => x == null ? "–" : x + "%"; const num = x => x != null && x !== "" && isFinite(+x);
"""


class PreAnalisi(unittest.TestCase):
    def test_frase_una_volta(self):
        self.assertNotIn('${TD.note ? TD.note + " " : ""}Contesto, non segnale', T)
        ctxd = block("  const ctxD = () =>", "  const cond = conds ?")
        self.assertIn("${tdNote}", ctxd)
        self.assertNotIn(CNS, ctxd)

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_frase_una_volta_eseguita(self):
        js = STUB + "const R = {}; window = {};\nconst out = [];\n" + "".join(
            f"{{ const TD = {json.dumps(td)};\n{PV}\n out.push(tdNote); }}\n" for td in
            ({"note": CNS}, {"note": "Prezzi alla chiusura del 04/12. " + CNS}, {"note": "Altro."}, {})) + "console.log(JSON.stringify(out));"
        out = run_node(js)
        for t in out:
            self.assertEqual(t.count(CNS), 1, t)
        self.assertEqual(out[2], "Altro. " + CNS)

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_distanza_dal_prezzo_live(self):
        sr = [{"name": "R1", "lo": 49000, "hi": 49000, "dist_pct": 7.69, "hold_pct": 62, "random_pct": 62},
              {"name": "S1", "lo": 38555, "hi": 38555, "dist_pct": -15.26, "hold_pct": None, "random_pct": None}]
        js = STUB + f"""const TD = {{ sr: {json.dumps(sr)} }}, SR = TD.sr; const out = {{}};
{{ var window = {{ REF: {{ px: 42800, live: true, lab: "live · binance" }} }}; const REF = window.REF; const R = {{ livelli: {{ prezzo: 45500 }} }};
{PV}
 const P = srRef(); out.live = {{ html: srTbl(P), txt: srPxTxt(P) }}; }}
{{ var window = {{}}; const REF = {{}}; const R = {{ livelli: {{ prezzo: 45500 }} }};
{PV}
 const P = srRef(); out.agg = {{ html: srTbl(P), txt: srPxTxt(P) }}; }}
console.log(JSON.stringify(out));"""
        out = run_node(js)
        self.assertIn("+14.5%", out["live"]["html"])          # 49.000 / 42.800 − 1, come nel Grafico
        self.assertIn("-9.9%", out["live"]["html"])           # 38.555 / 42.800 − 1
        self.assertNotIn("+7.7%", out["live"]["html"])
        self.assertIn("$42800", out["live"]["txt"])
        self.assertIn("live", out["live"]["txt"])
        self.assertIn("+7.7%", out["agg"]["html"])            # senza prezzo di riferimento: quello dell'aggiornamento, dichiarato
        self.assertIn("aggiornamento", out["agg"]["txt"])
        self.assertIn("$45500", out["agg"]["txt"])
        self.assertNotIn("49000–49000", out["live"]["html"])  # livello singolo: niente "fascia" a–a

    def test_distanza_calcolata_allapertura(self):
        # il blocco si costruisce quando si apre il popup (prezzo live di quel momento), non al caricamento della pagina
        self.assertIn("${ctxD()}", T)


GX = block("  const VOLT = .84, GAPL = 15;", "  const relabel = () => {")


class Grafico(unittest.TestCase):
    def test_etichette_fuori_dallasse(self):
        rl = block("  const relabel = () => {", "  let rq = 0; const reL")
        self.assertNotIn("axisLabelVisible", rl)                  # nessuna etichetta di livello sull'asse dei prezzi
        self.assertIn('id="gxLabs"', T)
        self.assertIn("lineVisible: vis", rl)                     # linee fuori dall'area delle candele non disegnate
        self.assertIn("yMax = h * VOLT", rl)
        self.assertIn('scaleMargins: { top: VOLT, bottom: 0 }', T)  # stessa soglia della fascia dei volumi

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_posto_senza_sovrapposizioni(self):
        # caso del sito il 05/12 a 400 px (coordinate in px): Trailing 63.052, R 60.000 e R 57.800 a meno di 14 px l'uno dall'altro,
        # liquidazioni ammassate fra 38 e 41 k
        tags = [("trailing", 153), ("resistenza", 166.5), ("resistenza", 176), ("resistenza", 195), ("resistenza", 214),
                ("resistenza", 228), ("supporto", 243), ("supporto", 259), ("liq_long", 247), ("liq_long", 250),
                ("liq_long", 252), ("liq_short", 229), ("media", 117), ("media", 130)]
        tj = json.dumps([{"o": {"tipo": t}, "y": y, "s": f"{t[:3]} {y}"} for t, y in tags])
        out = run_node(f"{GX}\nconsole.log(JSON.stringify(place({tj}, 8, 270)));")
        imp = [t for t in tags if t[0] in ("trailing", "resistenza", "supporto")]
        got = {(g["o"]["tipo"], g["y"]) for g in out}
        for t in imp:
            self.assertIn(t, got)                                  # nessun supporto/resistenza/trailing senza etichetta
        for i, a in enumerate(out):
            for b in out[i + 1:]:
                sovrap = abs(a["ty"] - b["ty"]) < 15 and a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"]
                self.assertFalse(sovrap, (a, b))
            self.assertLessEqual(abs(a["ty"] - a["y"]), 20)        # vicino alla sua linea


if __name__ == "__main__":
    unittest.main()
