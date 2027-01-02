"""Mercati, pagina (02/01/2027, richiesta dell'utente, base Popeye): prezzi dal vivo, «Che cosa è cambiato», mappa del range, schede sul telefono.

Problema: prezzi vecchi fino a un'ora, sul telefono tabella tagliata, nessuna indicazione di che cosa fosse cambiato, range senza frase né eventi."""
import json, shutil, subprocess, unittest
from pathlib import Path

JS = (Path(__file__).resolve().parents[1] / "radar/pages/mercati.js").read_text()
BASE = """
const ORA = 36e5, T = 1e12 - 1e12 % ORA, R = { _mercati_dati: { v: "x" } }, window = {}; let largo = false; const matchMedia = () => ({ get matches() { return !largo; } });
const escS = x => String(x), nfIT = (x, d = 0) => (+x).toFixed(d).replace(".", ","), kStat = (...a) => a.join("|");
const M = (a, px, g1, o = {}) => ({ a, nome: null, azione: false, elenco: true, px, g1, g7: .1, g30: null, tendenza: { v: "su", ema21: 90, sma40: 80 }, fase: {}, range: { v: "nessuno" }, ritracciamento: {}, forza: {}, vol: .03, scambi: 1e6, fascia: { 7: null, 30: null }, ...o });
const ev = (v, o) => ({ v, alto: 110, basso: 90, dal: T - 99 * ORA, t: T - 5 * ORA, px: v === "sotto" ? 88 : 112, est: v === "sotto" ? 85 : 115, fine: null, r: null, ...o });
const q = { n: 10, su: 5, m: 0 }, st = { uscite: 9, x1: q, x7: q, rientri: 3, finiti: 4, bordo: 1, r: q, giorni: 2 };
const D0 = { aggiornato: T, errori: [], mercati: [M("BTC", 100, -.05), M("SU", 100, .04), M("POCO", 100, .01), M("FORTE", 100, -.09), M("FUORI", 88, -.01), M("DENTRO", 95, -.01), M("NV", 50, .05, { azione: true, nome: "Nvidia" })],
  diario: { avvio: T, min: [100, 60], vivo: st, storia: { tutti: st, sopra: st, sotto: st, frase: "" }, eventi: { FUORI: [ev("sotto")], DENTRO: [ev("sotto", { r: { t: T - 2 * ORA, px: 92, es: null, tf: null, x: null } })] } } };
globalThis.fetch = async u => ({ ok: true, json: async () => JSON.parse(JSON.stringify(D0)) });
"""


def node(c: str):
    r = subprocess.run(["node", "-e", BASE + JS + "\nconst MK = window.MK; (async () => { await MK.carica(); " + c + " })().then(x => console.log(JSON.stringify(x)))"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


RETE = """let giu = false, url = []; const ora = Date.now(), g = async u => { url.push(decodeURIComponent(u)); if (giu) throw new Error("rete"); return [["BTC", 102, 100, 0], ["SU", 200, 190, 0], ["FORTE", 7, 5, 36e5]].map(([a, p, o, d]) => ({ symbol: a + "USDT", lastPrice: String(p), openPrice: String(o), closeTime: ora - d, count: 3 })); };
"""


@unittest.skipUnless(shutil.which("node"), "node non installato")
class Pagina(unittest.TestCase):
    def test_prezzi_dal_vivo(self):
        """Una sola richiesta per tutti; chi non ha scambi da 15 minuti tiene il prezzo dell'ora."""
        o = node(RETE + "await MK.vivo(g, ora); const f = a => { const m = MK.trova(a); return [m.px, +m.g1.toFixed(4), +m.g7.toFixed(4), m.vivo]; }; return { n: url.length, u: url[0], btc: f('BTC'), forte: f('FORTE'), t: MK.quando() };")
        self.assertEqual(o["n"], 1); self.assertIn('"BTCUSDT"', o["u"]); self.assertIn('"NVUSDT"', o["u"]); self.assertEqual(o["btc"], [102, .02, .122, True]); self.assertEqual(o["forte"], [100, -.09, .1, False]); self.assertIn("Prezzi dal vivo", o["t"])

    def test_due_giri_non_si_sommano_e_senza_rete_si_torna_all_ora(self):
        o = node(RETE + "await MK.vivo(g, ora); await MK.vivo(g, ora); const a = MK.trova('BTC').g7; giu = true; await MK.vivo(g, ora); const b = MK.trova('BTC').px; const n = Date.now; Date.now = () => n() + 2e5; await MK.vivo(g); return { a, b, c: MK.trova('BTC').px, t: MK.quando() };")
        self.assertAlmostEqual(o["a"], .122); self.assertEqual((o["b"], o["c"]), (102, 100)); self.assertNotIn("dal vivo,", o["t"]); self.assertIn("non arrivati", o["t"])   # una lettura fallita non basta a buttare un prezzo fresco

    def test_gruppi_del_giorno(self):
        o = node("return Object.fromEntries(['usciti', 'rientrati', 'insoliti', 'contro', 'range'].map(k => [k, MK.tutti().filter(MK.FIL[k][1]).map(m => m.a)]));")
        self.assertEqual(o, {"usciti": ["FUORI"], "rientrati": ["DENTRO"], "insoliti": ["FORTE"], "contro": ["SU"], "range": ["DENTRO"]})   # POCO sale troppo poco, NV è un'azione

    def test_ordine_mette_in_cima_chi_si_e_mosso(self):
        self.assertEqual(node("return MK.ordina(MK.tutti().map(m => ({ t: m.a, n: m.a, m })), ['mossa', -1]).map(x => x.t).slice(0, 3);"), ["BTC", "FORTE", "NV"])

    def test_mappa_in_una_frase(self):
        o = node("const f = a => MK.sopra(MK.trova(a)); return ['FUORI', 'DENTRO', 'BTC'].map(f);")
        self.assertIn("È uscito sotto il range", o[0]); self.assertIn("Torna nel range sopra $90,00", o[0]); self.assertIn("resta debole", o[0]); self.assertIn("È rientrato nel range", o[1]); self.assertIn("Bordo opposto: $110,0", o[1]); self.assertIn("nessun vantaggio provato", o[1])
        self.assertIn("Nessun range riconoscibile", o[2]); self.assertIn("Tendenza di fondo", o[0]); self.assertIn("sulle settimane", o[0])

    def test_bordi_fermi_con_il_prezzo_dal_vivo(self):
        """Fuori dal range con il prezzo di adesso tornato dentro: il rientro vale solo alla chiusura dell'ora, e lo si dice."""
        o = node("const g = async () => [{ symbol: 'FUORIUSDT', lastPrice: '91', openPrice: '89', closeTime: Date.now(), count: 1 }]; await MK.vivo(g); return MK.sopra(MK.trova('FUORI'));"); self.assertIn("vale solo se l'ora chiude sopra $90,00", o)

    def test_telefono_schede_computer_tabella(self):
        o = node("const L = MK.tutti().map(m => ({ t: m.a, n: m.a, m })); const a = MK.elenco(L, ['mossa', -1]); largo = true; return [a, MK.elenco(L, ['mossa', -1])];")
        self.assertEqual((o[0].count('class="mkC"'), o[0].count("<table")), (7, 0)); self.assertEqual((o[1].count('class="mkC"'), o[1].count('id="mkT"')), (0, 1)); self.assertIn("Uscito sotto $90,00", o[0])

    def test_diario_assente_si_dichiara(self):
        o = node("D0.diario = null; await MK.carica(); return [MK.sintesi(), MK.cambi(), MK.diario(), MK.sopra(MK.trova('FUORI'))];"); self.assertIn("diario non arrivato", o[0]); self.assertIn("uscite e rientri mancano", o[1]); self.assertIn("non è arrivato", o[2]); self.assertIn("Nessun range", o[3])

    def test_diario_niente_giudizio_sotto_i_minimi(self):
        o = node("return MK.diario();"); self.assertIn("Nessun giudizio prima di 100 rientri conclusi e 60 giorni diversi", o); self.assertIn("Non è un segnale", o); self.assertIn("rientrato, in corso", o)


if __name__ == "__main__":
    unittest.main()
