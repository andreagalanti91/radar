"""Palestra giornaliera (radar/palestra.py, research/palestra): regole, esiti, pagelle, promozioni, conto di carta, fonti mancanti, scheda. Tutto senza rete."""
import copy
import json
import math
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from radar import palestra as L

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
UTC = timezone.utc
H = 3600 * 1000
REP = {"weekly": {"status": "aperto", "side": "short"}, "weekly_eth": {"status": "aperto", "side": "short"}}


def ms(*a): return int(datetime(*a, tzinfo=UTC).timestamp() * 1000)


class Finta:
    """Prezzi fermi all'ultima chiusura del seme, salvo `mossa` {(moneta, giorno): (open, high, low, close) in multipli}."""
    def __init__(self, archivio_fino="2026-12-21", mossa=None, orarie=None, prezzo=None):
        s = pd.read_csv(L.SEME / "seme_dati.csv"); self.x = {a: s[s.moneta == a].set_index("date") for a in L.MONETE}; self.u = {a: x.iloc[-1] for a, x in self.x.items()}
        self.fino, self.mossa, self.ore, self.px, self.chiamate = date.fromisoformat(archivio_fino), mossa or {}, orarie or {}, prezzo or {}, []
    def _g(self, a, g):
        u = self.u[a]; m = self.mossa.get((a, str(g)), (1, 1.001, .999, 1)); return dict(zip(("open", "high", "low", "close"), (float(u.close) * k for k in m)), volume=float(u.volume) * (3 if (a, str(g)) in self.mossa else 1))
    def archivio(self, a, g):
        self.chiamate.append(("archivio", a, str(g))); return None if g > self.fino else {**self._g(a, g), "tbv": float(self.u[a].tbv), "oi": float(self.u[a].oi)}
    def candele(self, a):
        k = self.x[a][["open", "high", "low", "close", "volume"]].tail(40).astype(float); k.index = pd.to_datetime(k.index)
        for i in range(1, 12): g = date(2026, 12, 21) + timedelta(days=i); k.loc[pd.Timestamp(g)] = self._g(a, g)
        k["volume"] /= 7; return k
    def orarie(self, a): return self.ore.get(a, [])
    def funding(self, a): return []
    def prezzo(self, a): return self.px.get(a, float(self.u[a].close))


class Regole(unittest.TestCase):
    def test_come_lo_studio(self):
        """Le operazioni virtuali del seme (calcolate dal motore dello studio) nascono dagli stessi segnali del modulo."""
        s = json.loads((L.SEME / "seme.json").read_text()); d = pd.read_csv(L.SEME / "seme_dati.csv", parse_dates=["date"]); S = {a: L.segnali(d[d.moneta == a].set_index("date")[L.COL].astype(float)) for a in L.MONETE}; self.assertGreater(len(s["virtuali"]), 5)
        for v in s["virtuali"]: r = S[v["a"]].loc[v["g"]]; self.assertEqual(int(r[v["r"]]), v["d"], v); np.testing.assert_allclose(L.misure(float(r["atr"])), (v["sl"], v["tp"]), atol=2e-5)
        self.assertEqual(set(s["punteggi"]), set(L.NOMI)); self.assertEqual([k for k, p in s["punteggi"].items() if p["stato"] == "titolare"], ["R3"])
        self.assertIn("solo da una parte 0", (L.SEME / "verifica.txt").read_text())

    def test_limiti_dell_utente(self):
        for a in (.001, .02, .05, .3): sl, tp = L.misure(a); self.assertTrue(.03 <= sl <= .10 and .05 <= tp <= .15, (a, sl, tp))

    def test_niente_futuro(self):
        d = pd.read_csv(L.SEME / "seme_dati.csv", parse_dates=["date"]); x = d[d.moneta == "SOL"].set_index("date")[L.COL].astype(float); pd.testing.assert_frame_equal(L.segnali(x).iloc[:400], L.segnali(x.iloc[:400]))

    def test_tocca(self):
        self.assertEqual(L.tocca(1, 100, .05, .08, 100, 109, 94), -.05); self.assertEqual(L.tocca(1, 100, .05, .08, 100, 109, 99), .08); self.assertAlmostEqual(L.tocca(1, 100, .05, .08, 90, 91, 89), -.10)
        self.assertEqual(L.tocca(-1, 100, .05, .08, 100, 106, 90), -.05); self.assertEqual(L.tocca(-1, 100, .05, .08, 100, 101, 91), .08); self.assertIsNone(L.tocca(1, 100, .05, .08, 100, 104, 96))


class Impara(unittest.TestCase):
    def reg(self, **p):
        return {"fino": "2026-12-21", "virtuali": [], "promozioni": [], "diario": [], "punteggi": {n: {"s": 0.0, "w": 50.0, "n": 50, "stato": "riserva", **p.get(n, {})} for n in L.NOMI}}
    def mondo(self, g="2026-12-22", **k):
        d = pd.read_csv(L.SEME / "seme_dati.csv", parse_dates=["date"]); X = {a: d[d.moneta == a].set_index("date")[L.COL].astype(float) for a in L.MONETE}
        for a, x in X.items(): c = x.close.iloc[-1]; o, h, l, e = k.get(a, (1, 1.001, .999, 1)); x.loc[pd.Timestamp(g)] = [c * o, c * h, c * l, c * e, x.volume.iloc[-1], x.tbv.iloc[-1], 0.0, x.oi.iloc[-1], -1.0]
        return X

    def test_esito_e_pagella(self):
        r = self.reg(); r["virtuali"] = [dict(r="R3", a="BTC", d=1, g="2026-12-21", ing=None, sl=.05, tp=.075, giorni=0, car=0.0)]; L.impara(r, self.mondo(BTC=(1, 1.09, .99, 1.05)), date(2026, 12, 22)); att = (.075 - .003) / .05
        self.assertEqual(r["diario"][-1]["chiusi"][0]["R"], round(att, 3)); self.assertAlmostEqual(r["punteggi"]["R3"]["s"], att, 3); self.assertAlmostEqual(r["punteggi"]["R3"]["w"], 50 * .5 ** (1 / 730) + 1, 9); self.assertEqual((r["fino"], r["punteggi"]["R3"]["n"]), ("2026-12-22", 51))

    def test_tempo_scaduto(self):
        r = self.reg(); r["virtuali"] = [dict(r="R3", a="BTC", d=-1, g="2026-12-02", ing=45026.7, sl=.1, tp=.15, giorni=19, car=.001)]; L.impara(r, self.mondo(BTC=(1, 1.001, .97, .98)), date(2026, 12, 22)); self.assertAlmostEqual(r["diario"][-1]["chiusi"][0]["R"], (1 - self.mondo(BTC=(1, 1.001, .97, .98))["BTC"].close.iloc[-1] / 45026.7 - .001 - .003) / .1, 3)

    def test_promozione_e_retrocessione(self):
        r = self.reg(R1={"s": 21.0, "w": 80.0}, R2={"s": 19.0, "w": 80.0}, R3={"s": 5.0, "w": 80.0, "stato": "titolare"}, R4={"s": 20.0, "w": 39.0}, R6={"s": 9.0, "w": 80.0, "stato": "titolare"}, R7={"s": 12.0, "w": 80.0, "stato": "titolare"}); L.impara(r, self.mondo(), date(2026, 12, 22)); st = {k: p["stato"] for k, p in r["punteggi"].items()}
        self.assertGreater(L.prob(r["punteggi"]["R4"]), .975)                                                            # R4 ha la probabilità ma pochi casi: resta riserva
        self.assertEqual({k: st[k] for k in ("R1", "R2", "R3", "R4", "R6", "R7")}, {"R1": "riserva", "R2": "riserva", "R3": "riserva", "R4": "riserva", "R6": "riserva", "R7": "titolare"})   # probabilità 97%, 95%, 67%, 99% ma 39 casi, 78%, 85%
        r = self.reg(R1={"s": 30.0, "w": 80.0}); L.impara(r, self.mondo(), date(2026, 12, 22)); self.assertEqual(r["promozioni"][0][:3], ["2026-12-22", "R1", "titolare"])


class Giro(unittest.TestCase):
    def setUp(self): t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)
    def giro(self, net, *q): return L.giro(REP, self.d, datetime(*q, tzinfo=UTC), net)
    def stato(self): return json.loads((self.d / L.FILE).read_text())
    ROTT = {("TRX", "2026-12-22"): (1, 1.08, .999, 1.075)}

    def rottura(self, **k):
        """TRX in compressione, poi rottura al rialzo il 22/12: la titolare R3 deve entrare. La compressione è imposta al seme nella copia di prova."""
        self.giro(Finta(), 2026, 12, 22, 13); p = self.d / L.STORIA; d = pd.read_csv(p); m = d.moneta == "TRX"; i = d.index[m][-45:]; c = float(d.loc[i[-1], "close"]); r = np.random.default_rng(0).normal(0, .0015, 45)
        d.loc[i, "close"] = c * (1 + r); d.loc[i, "open"] = c; d.loc[i, "high"] = c * 1.006; d.loc[i, "low"] = c * .994; d.loc[i[-1], "close"] = c; d.to_csv(p, index=False); s = self.stato(); s["virtuali"] = []; (self.d / L.FILE).write_text(json.dumps(s))
        return Finta(mossa=self.ROTT, **k), c

    def test_nasce_dal_seme(self):
        b = self.giro(Finta(), 2026, 12, 22, 13); self.assertEqual((b["valore"], b["avvio"], b["fino"], b["aperte"]), (10000.0, "2026-12-22", "2026-12-21", [])); self.assertEqual(b["pagelle"][0]["r"], "R3"); prima = [(self.d / f).read_bytes() for f in (L.FILE, L.STORIA)]
        self.assertEqual(self.giro(Finta(), 2026, 12, 22, 14), b); self.assertEqual([(self.d / f).read_bytes() for f in (L.FILE, L.STORIA)], prima)

    def test_entra_subito_e_impara_dopo(self):
        """00:35 UTC: archivio assente, si entra con le candele OKX. Alle 11 arriva l'archivio: si impara, senza entrare due volte."""
        n, c = self.rottura(); b = self.giro(n, 2026, 12, 23, 0, 35); self.assertEqual([(p["a"], p["d"], p["r"]) for p in b["aperte"]], [("TRX", 1, "R3")]); self.assertEqual(b["fino"], "2026-12-21")
        p = self.stato()["conto"]["aperte"][0]; self.assertAlmostEqual(p["noz"] * p["sl"], 100, 1); self.assertTrue(.03 <= p["sl"] <= .10 and .05 <= p["tp"] <= .15); self.assertEqual(p["scade"][:10], "2027-01-12")
        n.fino = date(2026, 12, 22); b = self.giro(n, 2026, 12, 23, 11); self.assertEqual((b["fino"], len(b["aperte"]), len(b["righe"])), ("2026-12-22", 1, 2)); self.assertIn(("R3", "TRX", 1), {(v["r"], v["a"], v["d"]) for v in self.stato()["virtuali"]})

    def test_le_riserve_non_entrano(self):
        n, _ = self.rottura(); s = self.stato(); s["punteggi"]["R3"].update(stato="riserva"); (self.d / L.FILE).write_text(json.dumps(s)); self.assertEqual(self.giro(n, 2026, 12, 23, 0, 35)["aperte"], [])

    def test_segnale_vecchio_saltato(self):
        n, _ = self.rottura(); b = self.giro(n, 2026, 12, 23, 20); self.assertEqual((b["aperte"], b["saltati"]), ([], 1))

    def test_uscite(self):
        for nome, ore, att in (("obiettivo", [(1, 1.0, 1.02, .99, 1.01), (2, 1.0, 1.2, .99, 1.1)], 1), ("stop", [(1, 1.0, 1.2, .8, 1.0)], -1), ("prima dell'ingresso", [(0, 1.0, 1.5, .5, 1.0)], 0)):
            with self.subTest(nome):
                n, c = self.rottura(); self.giro(n, 2026, 12, 23, 0, 35); px = self.stato()["conto"]["aperte"][0]["px"]; n.ore["TRX"] = [[ms(2026, 12, 23, h), *(px * k for k in r)] for h, *r in ore]; b = self.giro(n, 2026, 12, 23, 3); p = b["chiuse"][0] if b["chiuse"] else None
                if att == 0: self.assertEqual((len(b["aperte"]), p), (1, None))
                else: self.assertEqual((p["perche"], len(b["aperte"])), (nome, 0)); self.assertAlmostEqual(b["valore"], 10000 + p["utile"], 2); self.assertAlmostEqual(p["utile"], 100 / p["sl"] * ((p["tp"] if att > 0 else -p["sl"]) - .003), 0)
                for f in self.d.iterdir(): f.unlink()

    def test_venti_giorni(self):
        n, c = self.rottura(); self.giro(n, 2026, 12, 23, 0, 35); px = self.stato()["conto"]["aperte"][0]["px"]; n.ore["TRX"] = [[ms(2027, 1, 12, 0), px * 1.02, px * 1.02, px * 1.02, px * 1.02]]; b = self.giro(n, 2027, 1, 12, 0, 40); self.assertEqual(b["chiuse"][0]["perche"], "tempo"); self.assertAlmostEqual(b["chiuse"][0]["pct"], 1.7, 1)

    def test_freno(self):
        n, _ = self.rottura(); s = self.stato(); s["conto"].update(cassa=9500.0, picco=10000.0); (self.d / L.FILE).write_text(json.dumps(s)); self.giro(n, 2026, 12, 23, 0, 35); p = self.stato()["conto"]["aperte"][0]; self.assertAlmostEqual(p["noz"] * p["sl"], 9500 * .01 * .5, 1)

    def test_archivio_fermo(self):
        """Un file che manca da più di 3 giorni non blocca l'apprendimento: valgono le candele OKX, col volume in scala Binance."""
        self.giro(Finta(), 2026, 12, 22, 13); b = self.giro(Finta(), 2026, 12, 27, 11); self.assertEqual(b["fino"], "2026-12-23"); d = pd.read_csv(self.d / L.STORIA); x = d[(d.moneta == "BTC") & (d.date == "2026-12-22")].iloc[0]; self.assertTrue(math.isnan(x.tbv)); self.assertAlmostEqual(x.volume / float(Finta().u["BTC"].volume), 1, 3); self.assertEqual(len(d[d.moneta == "BTC"]), 450)

    def test_file_rotto_non_riparte(self):
        (self.d / L.FILE).write_text("{rotto")
        with self.assertRaises(ValueError): self.giro(Finta(), 2026, 12, 22, 13)
        self.assertEqual((self.d / L.FILE).read_text(), "{rotto")

    def test_errore_di_rete_non_scrive(self):
        self.giro(Finta(), 2026, 12, 22, 13); prima = (self.d / L.FILE).read_bytes(); n = Finta(); n.candele = lambda a: (_ for _ in ()).throw(RuntimeError("giù"))
        with self.assertRaises(RuntimeError): self.giro(n, 2026, 12, 23, 1)
        self.assertEqual((self.d / L.FILE).read_bytes(), prima)


def esempio():
    """Dopo due mesi: importi inventati, solo per la pagina."""
    reg = {"avvio": "2026-12-22", **json.loads((L.SEME / "seme.json").read_text()), "fino": "2027-02-20", "visti": [], "saltati": [], "diario": [{"g": "2027-02-19", "nuovi": 2, "chiusi": [{"r": "R3", "R": 1.4}, {"r": "R2", "R": -1.05}], "cambi": []}, {"g": "2027-02-20", "nuovi": 1, "chiusi": [], "cambi": [["R6", "titolare", .98]]}],
           "conto": {"capitale": 10000.0, "cassa": 10231.4, "picco": 10290.0, "righe": [["2026-12-22", 10000.0], ["2027-02-20", 10231.4]], "aperte": [dict(a="SOL", d=-1, r="R3", g="2027-02-18", entrata="2027-02-19T00:35+00:00", px=61.2, sl=.082, tp=.123, noz=1247.0, scade="2027-03-11T00:00+00:00", visto=0, ora=58.4, fund=-.0004),
           dict(a="TRX", d=1, r="R6", g="2027-02-19", entrata="2027-02-20T00:35+00:00", px=.2811, sl=.041, tp=.0615, noz=2490.0, scade="2027-03-12T00:00+00:00", visto=0, ora=.2794, fund=.0001)], "chiuse": [dict(a="ETH", d=1, r="R3", entrata="2027-01-08T00:35+00:00", px=1610.0, sl=.07, tp=.105, uscita="2027-01-15T14:00+00:00", perche="obiettivo", pct=10.1, utile=144.2), dict(a="BTC", d=-1, r="R3", entrata="2027-01-20T00:35+00:00", px=45100.0, sl=.05, tp=.075, uscita="2027-01-23T09:00+00:00", perche="stop", pct=-5.4, utile=-107.9)]}}
    reg["punteggi"]["R6"]["stato"] = "titolare"; return L.build(reg, datetime(2027, 2, 21, 1, tzinfo=UTC))


def avvio():
    with tempfile.TemporaryDirectory() as t: return L.giro(REP, Path(t), datetime(2026, 12, 22, 13, tzinfo=UTC), Finta())


class Pagina(unittest.TestCase):
    def test_scheda(self):
        v = T[T.index('<div class="view" id="v-palestra"'):T.index('<div class="view" id="v-metodo"')]; self.assertIn('id="paCard"', v); self.assertEqual(T.count('id="paCard"'), 1); self.assertIn('if (ok === "palestra") lazyView("brevi", "lzPal"', T); self.assertIn('Dati non disponibili', T[T.index('function renderPalestra'):][:900]); i = T.index("function renderPalestra"); self.assertLess(T.rindex("/*@parte:brevi*/", 0, i), i); self.assertGreater(T.index("/*@fine:brevi*/"), i); self.assertIn("nessun ordine viene inviato", T[i:i + 7000])

    def test_aggancio_e_nessun_avviso(self):
        s = (ROOT / "radar" / "cli.py").read_text(); self.assertGreater(s.index('report["palestra"]'), s.index('report["weekly_eth"]')); self.assertIn('"palestra", "mercato"', s); m = (ROOT / "radar" / "palestra.py").read_text().lower(); self.assertNotIn("telegram", m); r = copy.deepcopy(REP); avvio(); self.assertEqual(r, REP)

    def test_numeri_dello_studio(self):
        r = json.loads((L.SEME / "riferimento.json").read_text()); self.assertEqual((L.RIF["cagr"], L.RIF["calo"], L.RIF["n"], L.RIF["insieme_cagr"], L.RIF["w32_cagr"]), (r["palestra"]["cagr"], r["palestra"]["calo"], r["r3"]["n"], r["insieme"]["cagr"], r["w32_ridotta"]["cagr"]))


if __name__ == "__main__":
    unittest.main()
