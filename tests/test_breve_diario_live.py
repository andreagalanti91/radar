"""Registro e diario delle operazioni brevi in tempo reale (12/12/2026; dal 14/12/2026 nella vista Posizioni, parte «brevi» del
template, perché la vista Breve è stata tolta): la pagina rilegge data/journal.json dal ramo pubblicato ogni minuto, ricalcola nel
browser il riepilogo delle operazioni brevi con la stessa logica di journal.breve_registro (porting in JS, blocco «@regjs»), mostra le
brevi aperte col prezzo dal vivo e apre la scheda da sola se ce n'è una. Qui: struttura del template ed equivalenza JS/Python del
riepilogo su un diario d'esempio (node; senza node il test si salta)."""
from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from radar import journal

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
PARTE = re.search(r"/\*@parte:brevi\*/(.*?)/\*@fine:brevi\*/", T, re.S).group(1)
NODE = shutil.which("node")
JURL = "https://raw.githubusercontent.com/andreagalanti91/radar/claude/vibrant-brahmagupta-fvv2gh/data/journal.json"


def diario_esempio() -> dict:
    """Breve BTC aperta con stop, ETH breve chiusa in guadagno, W3.2 aperta, più i casi limite del calcolo (uscita parziale,
    chiusa senza quantità: R sul prezzo, chiusa senza stop, valori a metà per l'arrotondamento)."""
    j = {"exchange": "bybit", "ref": {}, "trades": [   # W3.2 aperta: resta fuori dal registro breve
        {"id": "2026-12-07-1", "strategy": "w2", "asset": "BTC", "side": "short", "exchange": "bybit", "signal_date": "2026-12-06",
         "entries": [{"price": 89310.0, "qty": 0.3, "fee": 13.4, "time": "2026-12-07 06:12:00", "kind": "ingresso"}],
         "exits": [], "exit": None, "result_pct": None, "signal": {}, "note": None}]}
    with mock.patch.object(journal, "capital_of", lambda a: 30000.0):
        H = lambda txt, when: journal.handle(txt, when, j, {})   # noqa: E731
        H("/entrato 1500 2 eth long breve stop 1470 comm 1,5", "2026-12-10 08:00:00")
        H("/aggiungi 1490,5 1 eth breve comm 0,75", "2026-12-10 09:00:00")
        H("/uscito 1545,5 eth breve comm 2,3 target", "2026-12-10 15:30:00")                 # ETH chiusa in guadagno
        H("/entrato 2000 eth short breve stop 2050", "2026-12-11 09:00:00")                  # senza quantità: R sul prezzo
        H("/uscito 2012,35 eth breve", "2026-12-11 10:00:00")
        H("/entrato 48000 0,05 btc short breve", "2026-12-11 11:00:00")                      # senza stop
        H("/uscito 47100,5 btc breve comm 1,13", "2026-12-11 13:00:00")
        H("/entrato 47250 0,1 btc long breve stop 46400 comm 2,4", "2026-12-12 09:00:00")    # BTC breve aperta con stop
        H("/entrato 1460 1 eth long breve stop 1440", "2026-12-12 09:30:00")                 # uscita parziale: resta aperta
        H("/uscito 1475 0,4 eth breve", "2026-12-12 10:00:00")
    return j


def run_js(j: dict, n: int) -> dict:
    blocco = PARTE[PARTE.index("// @regjs"):PARTE.index("// @fine-regjs")]
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "r.js"
        f.write_text(blocco + f"\nprocess.stdout.write(JSON.stringify(breveRegistro({json.dumps(j)}, {n})));\n")
        out = subprocess.run([NODE, str(f)], capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class TestStruttura(unittest.TestCase):
    def test_diario_riletto_dal_ramo_pubblicato(self):
        self.assertIn(f'const JURL = "{JURL}";', PARTE)
        self.assertIn('fetch(JURL + "?t=" + Date.now(), { cache: "no-store" })', PARTE)
        self.assertIn("jTimer = setInterval(jPull, 6e4)", PARTE)                    # ogni minuto, solo con la vista aperta
        self.assertIn("if (JR.busy || !on || document.hidden) return;", PARTE)
        self.assertIn("catch (_) { /* resta il diario del report */ }", PARTE)      # rete assente: niente errori
        self.assertIn("aggiornato alle ${at(JR.at)}", PARTE)
        self.assertIn("if (jTimer) { clearInterval(jTimer); jTimer = null; }", PARTE)

    def test_nessuna_scrittura(self):
        blocco = PARTE[PARTE.index("// @regjs"):PARTE.index("// ---- calcolatore")]
        for w in ("method:", "POST", "localStorage", "brCopy", "clipboard", "const cmd = `/entrato"):
            self.assertNotIn(w, blocco)

    def test_aperte_dal_vivo_e_apertura_automatica(self):
        self.assertIn("onRef(() => { if (on) regLive(); });", PARTE)              # a ogni prezzo del websocket (onRef)
        self.assertIn("if (k && k !== regAuto && D) D.open = true;", PARTE)
        self.assertIn('<span class="k-pill brRegP" id="brRegP" hidden></span>', T)
        self.assertNotRegex(T[T.index('id="brReg"') - 40:T.index('id="brRegB"')], r"<details[^>]* open")
        self.assertIn("stop ${pxF(r.asset, r.stop)} superato", PARTE[PARTE.index("function regLive("):])

    def test_solo_brevi_w32_solo_contate(self):
        self.assertIn('t.strategy === "breve"', PARTE[PARTE.index("// @regjs"):PARTE.index("// @fine-regjs")])
        reg = PARTE[PARTE.index("function regDraw("):PARTE.index("// ---- calcolatore")]
        self.assertIn("conta come W3.2 (le schede qui sopra)", reg)
        self.assertNotIn("tutte le strategie", reg)


@unittest.skipUnless(NODE, "node non disponibile")
class TestEquivalenzaJsPython(unittest.TestCase):
    def test_stesso_riepilogo_e_stesse_righe(self):
        j = diario_esempio()
        self.assertEqual(sum(1 for t in j["trades"] if journal.is_breve(t)), 5)
        for n in (20, 3):
            py = json.loads(json.dumps(journal.breve_registro(copy.deepcopy(j), n)))
            py.pop("help")
            self.assertEqual(run_js(j, n), py)

    def test_riepilogo_atteso(self):
        s = journal.breve_registro(diario_esempio())["riepilogo"]
        self.assertEqual((s["n"], s["chiuse"], s["aperte"]), (5, 3, 2))
        self.assertGreater(s["pnl_usd"], 0)

    def test_arrotondamento_come_python(self):
        blocco = PARTE[PARTE.index("// @regjs"):PARTE.index("// @fine-regjs")]
        casi = [2.675, 0.125, 0.375, -2.5, 1.005, 47100.005, 1e-7, 123456.789, -0.0049, 0.5, 1.5, 2.5]
        expr = "[" + ",".join(f"[{x}, {d}]" for x in casi for d in (0, 1, 2, 3, 8)) + "]"
        code = blocco.replace("  const breveRegistro = (() => {", "  const breveRegistro = (() => { globalThis.PR = (x, n) => pr(x, n);", 1)
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "p.js"
            f.write_text(code + f"\nprocess.stdout.write(JSON.stringify({expr}.map(([x, d]) => PR(x, d))));\n")
            out = subprocess.run([NODE, str(f)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        js = json.loads(out.stdout)
        py = [round(x, d) for x in casi for d in (0, 1, 2, 3, 8)]
        self.assertEqual(js, [float(x) for x in py])


if __name__ == "__main__":
    unittest.main()
