"""Scanner: prezzo di adesso e risultato di ogni operazione (02/01/2027, richiesta dell'utente).

Problema: nuovi ingressi, operazioni in corso e lista dei movimenti mostravano solo la chiusura della domenica, senza prezzo attuale, senza
risultato dei nuovi ingressi e senza totale. Coperti: fonti in ordine, prezzi fermi o di un'altra moneta scartati, rete assente, prezzo
scaduto, segno long/short, totale con la stessa somma, contorno blu dei pannelli solo con mouse e tastiera, commenti JS tolti dal file pubblicato."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from radar import dashboard as D

T = (Path(__file__).resolve().parents[1] / "radar" / "dashboard_template.html").read_text()
JS = re.search(r"^const scVivo = .*?^\}\)\(\);", T, re.S | re.M).group()


def node(codice: str):
    r = subprocess.run(["node", "-e", JS + "\n(async () => {" + codice + "})().then(x => console.log(JSON.stringify(x)))"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# rete finta: OKX ha SOL, VECCHIA (scambio di un'ora fa) e DIV (altra moneta); Bitget ha KAS; Binance ha BEAMX e la coppia sospesa XMR
RETE = """const ora = 1e12, chieste = [];
const g = async u => { chieste.push(u); if (giu) throw new Error("rete");
  if (u.includes("okx.com")) return { data: [["SOL", 50, 0], ["VECCHIA", 9, 36e5], ["DIV", 900, 0]].map(([t, p, d]) => ({ instId: t + "-USDT-SWAP", last: String(p), ts: String(ora - d) })) };
  if (u.endsWith("symbol=KASUSDT") && u.includes("bitget")) return { data: [{ lastPr: "0.02" }] };
  if (u.endsWith("symbol=BEAMXUSDT") && u.includes("binance")) return { lastPrice: "0.003", closeTime: ora - 1000, count: 900 };
  if (u.endsWith("symbol=XMRUSDT") && u.includes("binance")) return { lastPrice: "118.7", closeTime: ora - 30 * 864e5, count: 1 };
  throw new Error("400"); };
const ts = ["SOL", "KAS", "BEAMX", "XMR", "VECCHIA", "DIV"], rif = { SOL: 55, KAS: .021, BEAMX: .0031, XMR: 390, VECCHIA: 9, DIV: 3 };
"""


@unittest.skipUnless(shutil.which("node"), "node non installato")
class Prezzi(unittest.TestCase):
    def test_fonti_in_ordine_e_prezzi_falsi_scartati(self):
        o = node("let giu = false;" + RETE + "const n = await scVivo.giro(ts, rif, g, ora); return { n, px: ts.map(t => scVivo.di(t, ora)), st: scVivo.S.st };")
        self.assertEqual(o, {"n": 3, "px": [50, 0.02, 0.003, None, None, None], "st": "ok"})   # XMR sospesa, VECCHIA ferma, DIV omonima: nessun prezzo

    def test_una_richiesta_per_tutte_le_monete_okx(self):
        o = node("let giu = false;" + RETE + "await scVivo.giro(['SOL'], rif, g, ora); return chieste.length;")
        self.assertEqual(o, 1)

    def test_rete_assente_e_prezzo_scaduto(self):
        o = node("let giu = true;" + RETE + "await scVivo.giro(ts, rif, g, ora); const a = [scVivo.S.st, scVivo.S.at, scVivo.di('SOL', ora)]; giu = false;"
                 "await scVivo.giro(ts, rif, g, ora); giu = true; await scVivo.giro(ts, rif, g, ora + 6e4);"
                 "return [a, scVivo.di('SOL', ora + 6e4), scVivo.di('SOL', ora + 2e5)];")
        self.assertEqual(o, [["errore", 0, None], 50, None])   # dopo 3 minuti un prezzo non è più «adesso»

    def test_risultato_nel_verso_della_posizione(self):
        o = node("return [scVivo.ris(100, 110, 'long'), scVivo.ris(100, 110, 'short'), scVivo.ris(100, 80, 'short'), scVivo.ris(null, 80, 'long'), scVivo.ris(100, null, 'long')];")
        self.assertEqual([None if x is None else round(x, 6) for x in o], [10, -10, 20, None, None])

    def test_totale_con_la_stessa_somma(self):
        o = node("""const ops = [{ t: "A", lato: "long", px_in: 10, usc: "2026-12-14", rend: -12 }, { t: "B", lato: "short", px_in: 10, rend: 1 },
          { t: "C", lato: "long", px_in: 10, rend: 4 }, { t: "D", lato: "long", px_in: 10, attesa: true, rend: null }];
          return scVivo.conto(ops, t => t === "B" ? 7 : t === "A" ? 99 : null);""")
        self.assertEqual({k: round(v, 6) for k, v in o.items()}, {"n": 3, "senza": 1, "m": round((-12 + 30 + 4) / 3, 6), "su": 2})   # A chiusa: vale il registro


class Pagina(unittest.TestCase):
    def test_prezzo_e_risultato_nelle_tre_liste(self):
        for x in ('c("Adesso", usd$(pOra(r))', 'c("Risultato", mOra(r)', 'st("Totale", TT)', 'st("Chiuse", TC)', 'st("In corso", TA)', '["pos", "In corso"]', "adesso ${p5(pOra(r))}"):
            self.assertIn(x, T)

    def test_contorno_dei_pannelli_solo_con_mouse_e_tastiera(self):
        self.assertIn("@media (hover:none){#v-scanner .scPanel,#v-notizie .nwPanel{outline:0}}", T)   # telefono: niente righe blu ai lati
        self.assertIn(".scPanel:focus-visible{outline:2px solid var(--tint)", T)                        # tastiera: il fuoco resta visibile

    def test_commenti_js_fuori_dal_file_pubblicato(self):
        t = D.senza_note('<p>\n// testo\n</p><script>\n// nota\nconst a = "//x"; // in coda\n  // altra\nb();\n</script>')
        self.assertEqual(t, '<p>\n// testo\n</p><script>\nconst a = "//x"; // in coda\nb();\n</script>')


if __name__ == "__main__":
    unittest.main()
