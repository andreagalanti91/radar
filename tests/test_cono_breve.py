"""Cono calibrato B2 della vista Breve (lezione 148): radar/cono_breve.py, fonte "cono_b2" del registro (radar/previsioni_breve.py)
e resa nel grafico ALC. Coefficienti: copia di research/previsione_breve/modello.json (il test la confronta con l'originale)."""
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from radar import breve, cono_breve as cb, previsioni_breve as pb

ROOT = Path(__file__).resolve().parents[1]
RICERCA = ROOT / "research" / "previsione_breve"
T0 = 1_797_000_000 - 1_797_000_000 % 86400 + 18 * 3600       # chiusura di un'ora (18:00 UTC)
B = 900


def pb_core():
    sys.path.insert(0, str(RICERCA))
    try:
        import pb_core
    finally:
        sys.path.remove(str(RICERCA))
    return pb_core


def orarie(n=800, fine=pd.Timestamp("2026-12-09 18:00"), noise=0.004, seed=1, p0=50000.0, ultimo=None):
    """n candele orarie chiuse; l'ultima apre a fine − 1h. `ultimo`: rendimento log dell'ultima ora (forzato)."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(end=fine - pd.Timedelta(hours=1), periods=n, freq="h")
    lr = rng.normal(0, noise, n)
    if ultimo is not None:
        lr[-1] = ultimo
    c = p0 * np.exp(np.cumsum(lr))
    o = np.r_[p0, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


class TestModello(unittest.TestCase):
    def test_copia_identica_alla_ricerca(self):
        r = json.loads((RICERCA / "modello.json").read_text())
        m = json.loads(cb.MODELLO.read_text())
        self.assertEqual(m["cono"], r["cono"])                               # stessi coefficienti, bit per bit
        for k, v in r.items():
            self.assertEqual(m[k], v, k)
        self.assertEqual(cb.MODELLO.parent, ROOT / "radar")                  # il codice di produzione non legge research/
        self.assertNotRegex(Path(cb.__file__).read_text(), r'["\']research')

    def test_soglia_agitata_scritta_con_la_data(self):
        A = cb.modello()["agitata"]
        self.assertEqual(set(A["rho_p95"]), {"BTC", "ETH"})
        self.assertTrue(all(1.5 < v < 2.2 for v in A["rho_p95"].values()))
        self.assertEqual(A["r1z_abs"], 3.0)
        self.assertRegex(A["calcolato"], r"^\d{4}-\d{2}-\d{2}$")

    def test_riapplicazione_identica_a_pb_core(self):
        C = pb_core()
        M = json.loads((RICERCA / "modello.json").read_text())
        n = 0
        for a, cono in M["cono"].items():
            for oz, spec in cono.items():
                H = int(oz[:-1])
                s0, s1 = spec["soglie_regime"]
                for rho in (0.1, s0 - 1e-12, s0, s0 + 1e-12, 0.85, s1, 1.4, 3.0):
                    for prezzo, sig in ((47893.87, 0.008731), (1463.56, 0.009285), (91234.5, 0.0031)):
                        atteso = C.apply_cone(spec, prezzo, sig, rho, H)
                        self.assertEqual(cb.applica(cb.modello()["cono"][a][oz], prezzo, sig, rho, H), atteso)
                        n += 1
                self.assertIsNone(cb.applica(spec, 100.0, 0.01, None, H))
                self.assertIsNone(cb.applica(spec, 100.0, 0.01, float("nan"), H))
        self.assertEqual(n, 2 * 3 * 8 * 3)

    def test_sigma_rho_r1z_come_la_ricerca(self):
        """σ1h, ρ e r1z dal vivo uguali a pb_core.features sulle stesse candele orarie (passeggiata con buchi)."""
        C = pb_core()
        hb = C.synthetic_hourly(seed=4, t0=C._m(2024, 1, 1), t_end=C._m(2024, 3, 15))
        c = np.asarray(hb["c"], float).copy()
        c[[900, 1300, 1301]] = np.nan                                        # ore mancanti: nessun riempimento
        hb["c"] = c
        F = C.features(hb)
        idx = pd.to_datetime(hb["t"] * 60, unit="s")
        df = pd.DataFrame({"open": hb["o"], "high": hb["h"], "low": hb["l"], "close": c}, index=idx)
        prove = 0
        for i in (800, 1000, 1290, 1310, 1330, 1700):
            h = df.iloc[:i + 1].dropna(subset=["close"])
            S = cb.stato(h) if h.index[-1] == idx[i] else None
            if not np.isfinite(F["sig"][i]):
                self.assertTrue(S is None)
                continue
            self.assertAlmostEqual(S["sigma1h"] / F["sig"][i], 1.0, places=10)
            if np.isfinite(F["rho"][i]):
                self.assertAlmostEqual(S["rho"] / F["rho"][i], 1.0, places=10)
                prove += 1
            else:
                self.assertIsNone(S["rho"])                                    # buco nelle ultime 24 ore
            self.assertAlmostEqual(S["r1z"], F["X"][i, 0], places=10)
        self.assertGreaterEqual(prove, 3)


class TestCalcolo(unittest.TestCase):
    def test_cono_in_prezzi_e_scarti(self):
        h = orarie()
        c = cb.calcola(h, "BTC")
        S = cb.stato(h)
        for H in (1, 4, 24):
            x = cb.applica(cb.modello()["cono"]["BTC"][f"{H}h"], S["prezzo"], S["sigma1h"], S["rho"], H)
            o = c["oriz"][f"{H}h"]
            self.assertAlmostEqual(o["p10"], x["p10"], places=2)
            self.assertAlmostEqual(o["p90"], x["p90"], places=2)
            self.assertLess(o["p10"], o["p50"])
            self.assertLess(o["p50"], o["p90"])
            self.assertAlmostEqual(S["prezzo"] * math.exp(o["log"][0]), x["p10"], delta=x["p10"] * 1e-6)
        self.assertEqual(c["t0"], "2026-12-09T18:00:00Z")                   # chiusura dell'ultima ora
        self.assertEqual(c["t0_s"], int(pd.Timestamp("2026-12-09 18:00", tz="UTC").timestamp()))
        self.assertIn(c["regime_nome"], ("basso", "medio", "alto"))
        json.dumps(c, allow_nan=False)

    def test_rho_mancante(self):
        h = orarie()
        self.assertIsNone(cb.calcola(h.drop(h.index[-10]), "BTC"))           # un'ora mancante nelle ultime 24: niente cono
        self.assertIsNone(cb.calcola(h.iloc[-500:], "BTC"))                  # σ1h senza 600 ore
        self.assertIsNone(cb.calcola(None, "ETH"))
        self.assertIsNotNone(cb.calcola(h.drop(h.index[-30]), "BTC"))        # buco fuori dalle 24 ore: c'è

    def test_ora_agitata(self):
        p95 = cb.modello()["agitata"]["rho_p95"]["BTC"]
        self.assertEqual(cb.agitata("BTC", p95 + 0.01, 0.5), (True, ["rho"]))
        self.assertEqual(cb.agitata("BTC", p95, 0.5), (False, []))           # «supera»: uguale non basta
        self.assertEqual(cb.agitata("BTC", 1.0, -3.0), (True, ["r1z"]))
        self.assertEqual(cb.agitata("BTC", 1.0, 2.99), (False, []))
        self.assertEqual(cb.agitata("ETH", None, None), (False, []))
        c = cb.calcola(orarie(noise=0.004, ultimo=0.004 * 4), "BTC")         # ultima ora a circa 4σ
        self.assertTrue(c["agitata"])
        self.assertIn("r1z", c["agitata_motivi"])
        self.assertFalse(cb.calcola(orarie(noise=0.004, ultimo=0.0), "BTC")["agitata"])

    def test_nel_report_di_breve(self):
        def rotto(*a, **k):
            raise ConnectionError("rete finta")
        with tempfile.TemporaryDirectory() as d:
            out = breve.giro(None, None, pd.Timestamp("2026-12-09 18:20"), data_dir=d, get=rotto, hourly=lambda a, n: (orarie(), "test"))
            json.dumps(out, allow_nan=False)
            K = out["cono"]
            self.assertEqual((K["metodo"], K["lezione"]), ("B2", 148))
            self.assertEqual(set(K["asset"]), {"BTC", "ETH"})
            self.assertTrue(all(K["asset"][a]["oriz"]["4h"]["p90"] > 0 for a in K["asset"]))
            self.assertTrue(all("_cono" not in out["asset"][a] for a in out["asset"]))
            out = breve.giro(None, None, pd.Timestamp("2026-12-09 18:20"), data_dir=d, get=rotto, hourly=lambda a, n: (None, None))
            self.assertEqual(out["cono"]["asset"], {"BTC": None, "ETH": None})


# ════════════════════════════════════ registro ════════════════════════════════════
def cono_report(t0, prezzo=100.0, log=(-0.01, 0.0, 0.01), regime=1, agitata=False, cand=None, assets=("BTC",)):
    """report minimo: cono B2 con t0 (chiusura dell'ultima ora) e candele 15m dell'ALC (per ancora ed esiti)."""
    co = {a: {"t0_s": t0, "prezzo": prezzo, "regime": regime, "agitata": agitata,
              "oriz": {f"{H}h": {"log": [v * math.sqrt(H) for v in log]} for H in (1, 4, 24)}} for a in assets}
    alc = {a: {"ok": True, "candele": cand or []} for a in assets}
    return {"breve": {"cono": {"asset": co}}, "alc": {"asset": alc}}


def candele(t_start, prezzi):
    return [[t_start + i * B, c, c, c, c, 1.0] for i, c in enumerate(prezzi)]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def reg(self):
        return json.loads((self.d / pb.FILE).read_text())


class TestRegistro(Base):
    def test_finestre_per_orizzonte(self):
        out = pb.giro(cono_report(T0), self.d, T0 + 600)
        self.assertEqual(out["nuove"], 3)
        R = self.reg()
        self.assertEqual({(r["oriz"], r["scad"] - r["t0"]) for r in R["previsioni"]}, {("1h", 3600), ("4h", 14400), ("24h", 86400)})
        self.assertEqual({k for k in R["finestre"]}, {"cono_b2|BTC|1h", "cono_b2|BTC|4h", "cono_b2|BTC|24h"})
        self.assertTrue(all(r["lati"] == 1 and r["fonte"] == "cono_b2" and r["tipo"] == "cono" for r in R["previsioni"]))
        self.assertEqual(pb.giro(cono_report(T0), self.d, T0 + 1200)["nuove"], 0)       # stesso giro
        self.assertEqual(pb.giro(cono_report(T0 + 3600), self.d, T0 + 4200)["nuove"], 1)   # ora dopo: solo 1h
        self.assertEqual(pb.giro(cono_report(T0 + 4 * 3600), self.d, T0 + 4 * 3600 + 60)["nuove"], 2)   # 1h e 4h
        self.assertEqual(pb.giro(cono_report(T0 + 2 * 3600), self.d, T0 + 2 * 3600 + 7300)["nuove"], 0)   # cono vecchio: no

    def test_ancora_sulla_candela_dell_alc(self):
        cand = candele(T0 - 4 * B, [100.0, 100.0, 100.0, 101.0])           # la candela che chiude a t0 vale 101 (perp)
        pb.giro(cono_report(T0, prezzo=100.5, cand=cand), self.d, T0 + 600)
        r = next(x for x in self.reg()["previsioni"] if x["oriz"] == "1h")
        self.assertEqual((r["prezzo"], r["ancora"]), (101.0, "alc"))
        self.assertAlmostEqual(r["hi"], round(101.0 * math.exp(0.01), 1))
        pb.giro(cono_report(T0 + 3600, prezzo=100.5), self.d, T0 + 4200)     # senza candela: prezzo del cono
        r = next(x for x in self.reg()["previsioni"] if x["t0"] == T0 + 3600)
        self.assertEqual((r["prezzo"], r["ancora"]), (100.5, "breve"))

    def test_dentro_sopra_sotto(self):
        for chiusura, atteso in ((100.5, "dentro"), (101.2, "sopra"), (98.9, "sotto"), (100.0 * math.exp(0.01) - 0.01, "dentro")):
            with self.subTest(chiusura=chiusura):
                d = tempfile.TemporaryDirectory()
                try:
                    pb.giro(cono_report(T0), Path(d.name), T0 + 600)
                    cand = candele(T0, [100.0, 100.0, 100.0, chiusura])
                    pb.giro(cono_report(T0, cand=cand), Path(d.name), T0 + 3600 + 30)
                    R = json.loads((Path(d.name) / pb.FILE).read_text())
                    r = next(x for x in R["previsioni"] if x["oriz"] == "1h")
                    self.assertEqual(r["esito"], atteso)
                    self.assertEqual(r["t_esito"], T0 + 3600)
                    self.assertIsNone(next(x for x in R["previsioni"] if x["oriz"] == "4h")["esito"])   # 4 ore non ancora passate
                finally:
                    d.cleanup()

    def test_alc_resta_dentro_fuori(self):
        r = {"tipo": "cono", "asset": "BTC", "t0": T0, "scad": T0 + B, "lo": 99.0, "hi": 101.0}
        pb.risolvi(r, {T0: (0, 0, 0, 102.0)}, T0 + B)
        self.assertEqual(r["esito"], "fuori")


def finto(a, oriz, regime, agitata, esito, t_esito, i):
    return {"fonte": "cono_b2", "asset": a, "tipo": "cono", "oriz": oriz, "t0": t_esito - 3600, "scad": t_esito, "esito": esito,
            "t_esito": t_esito, "regime": regime, "agitata": agitata, "lati": 1, "prezzo": 1.0, "lo": 1.0, "hi": 1.0,
            "id": f"cono_b2|{a}|cono|{oriz}|{i}"}


class TestRiepilogo(unittest.TestCase):
    NOW = T0 + 200 * 86400

    def test_per_regime_e_periodi(self):
        now, P = self.NOW, []
        P += [finto("BTC", "1h", 0, False, "dentro", now - 3600 * (k + 1), k) for k in range(8)]          # ultimi 7 giorni
        P += [finto("BTC", "1h", 0, False, "sopra", now - 3600 * 10, 8), finto("BTC", "4h", 2, True, "sotto", now - 3600 * 11, 9)]
        P += [finto("BTC", "24h", 1, False, "dentro", now - 20 * 86400, 10)]                                  # 20 giorni fa
        P += [finto("BTC", "4h", 2, True, "dentro", now - 60 * 86400, 11)]                                    # 60 giorni fa
        reg = pb._vuoto()
        reg["previsioni"] = [dict(x, t0=now - 3600) for x in P]   # tutte ancora nel file (tenuta per t0)
        K = pb.riepilogo_cono(reg, now)["asset"]["BTC"]
        self.assertEqual((K["tutti"]["7g"]["n"], K["tutti"]["7g"]["dentro"], K["tutti"]["7g"]["sopra"], K["tutti"]["7g"]["sotto"]), (10, 8, 1, 1))
        self.assertEqual((K["tutti"]["30g"]["n"], K["tutti"]["90g"]["n"]), (11, 12))
        self.assertEqual(K["basso"]["7g"]["n"], 9)
        self.assertEqual((K["alto"]["90g"]["n"], K["agitata"]["90g"]["n"], K["agitata"]["90g"]["dentro"]), (2, 2, 1))
        self.assertEqual(K["medio"]["30g"]["n"], 1)
        self.assertEqual(K["oriz"]["4h"]["90g"]["n"], 2)
        self.assertEqual(K["tutti"]["7g"]["pct"], 80.0)
        self.assertEqual(K["tutti"]["7g"]["ic"], list(pb.wilson(8, 10)))
        for cat in ("tutti", "basso", "medio", "alto", "agitata"):
            self.assertEqual(set(K[cat]), {"7g", "30g", "90g"})

    def test_uscite_dal_file_restano_nei_periodi(self):
        """Tenuta corta: dopo 8 giorni le previsioni escono dal file ma restano nei 30 e 90 giorni (conteggi per giorno)."""
        now = self.NOW
        reg = pb._vuoto()
        reg["previsioni"] = [finto("ETH", "1h", 2, True, "dentro" if k < 7 else "sotto", now - 40 * 86400 + k * 3600, k) for k in range(10)]
        reg["previsioni"].append(finto("ETH", "1h", 0, False, "dentro", now - 3600, 99))
        prima = pb.riepilogo_cono(reg, now)["asset"]["ETH"]
        self.assertEqual(pb.pulisci(reg, now), 10)
        self.assertEqual(len(reg["previsioni"]), 1)
        dopo = pb.riepilogo_cono(reg, now)["asset"]["ETH"]
        for cat in ("tutti", "alto", "agitata", "basso"):
            self.assertEqual(dopo[cat]["90g"], prima[cat]["90g"], cat)
        self.assertEqual(dopo["tutti"]["30g"]["n"], 1)
        g = pb.riepilogo(reg, now)["cono_b2"]["ETH"]["cono"]["1h"]
        self.assertEqual((g["90g"]["n"], g["90g"]["ok"], g["tot"]["n"], g["7g"]["n"]), (11, 8, 11, 1))
        with tempfile.TemporaryDirectory() as d:                             # i conteggi per giorno passano dal file
            pb.salva(reg, Path(d))
            self.assertEqual(pb.carica(Path(d))["giorni"], reg["giorni"])
        pb.pulisci(reg, now + 70 * 86400)                                   # oltre 100 giorni: fuori dai conteggi, resta nel totale
        self.assertEqual(list(reg["giorni"]["cono_b2|ETH|cono|1h"]), [pb._giorno(now - 3600)])   # resta solo l'ultima, uscita ora
        self.assertEqual(pb.riepilogo(reg, now + 70 * 86400)["cono_b2"]["ETH"]["cono"]["1h"]["tot"]["n"], 11)

    def test_revisione(self):
        now = self.NOW

        def cella(dentro, sopra, sotto, oriz="4h", a="BTC"):
            es = ["dentro"] * dentro + ["sopra"] * sopra + ["sotto"] * sotto
            return [finto(a, oriz, 1, False, e, now - 3600 * (k + 1), f"{oriz}{a}{k}") for k, e in enumerate(es)]
        reg = pb._vuoto()
        reg["previsioni"] = cella(40, 5, 5)                                  # 80%, ma 50 esiti: si valuta
        R = pb.riepilogo_cono(reg, now)["revisione"]
        self.assertEqual((R["revisione"], R["motivo"], R["celle_valutate"]), (False, None, ["BTC 4h"]))
        reg["previsioni"] = cella(35, 7, 8)                                  # 70%
        R = pb.riepilogo_cono(reg, now)["revisione"]
        self.assertTrue(R["revisione"])
        self.assertIn("BTC 4h: dentro 70.0% a 90 giorni, fuori da 74–86%", R["motivo"])
        reg["previsioni"] = cella(40, 8, 2)                                  # 80% dentro, coda sopra 16%
        R = pb.riepilogo_cono(reg, now)["revisione"]
        self.assertTrue(R["revisione"])
        self.assertIn("coda sopra 16.0%", R["motivo"])
        reg["previsioni"] = cella(30, 5, 5, oriz="24h")                      # 75%, ma solo 40 esiti: non valutata
        R = pb.riepilogo_cono(reg, now)["revisione"]
        self.assertEqual((R["revisione"], R["celle_valutate"]), (False, []))
        reg["previsioni"] = cella(45, 0, 5) + cella(50, 6, 4, oriz="1h", a="ETH")    # 90% dentro: troppo largo anche così
        R = pb.riepilogo_cono(reg, now)["revisione"]
        self.assertTrue(R["revisione"])
        self.assertIn("BTC 4h", R["motivo"])
        self.assertNotIn("ETH 1h", R["motivo"])

    def test_nel_giro_e_grafico_non_affollato(self):
        with tempfile.TemporaryDirectory() as d:
            out = pb.giro(cono_report(T0, assets=("BTC", "ETH")), Path(d), T0 + 600)
        self.assertEqual(set(out["cono_b2"]["asset"]), {"BTC", "ETH"})
        self.assertEqual(out["cono_b2"]["asset"]["BTC"]["aperte"], 3)
        self.assertIn("revisione", out["cono_b2"])
        reg = pb._vuoto()
        reg["previsioni"] = [finto("BTC", "1h", 0, False, "dentro", self.NOW - 3600 * k, k) for k in range(1, 200)]
        reg["previsioni"].append({"fonte": "alc", "asset": "BTC", "tipo": "direzione", "oriz": "3h", "t0": self.NOW - 400 * 3600,
                                  "scad": self.NOW - 397 * 3600, "prezzo": 1.0, "dir": 1, "esito": "giusta", "id": "x"})
        g = pb.grafico(reg)["BTC"]
        self.assertEqual([x["f"] for x in g["risolte"]], ["alc"])            # i coni non tolgono posto alle finestre ALC


class TestPagina(unittest.TestCase):
    T = (ROOT / "radar" / "dashboard_template.html").read_text()
    PARTE = re.search(r"/\*@parte:alc\*/(.*?)/\*@fine:alc\*/", T, re.S).group(1)

    def has(self, x, testo=None):
        self.assertTrue(x in (self.PARTE if testo is None else testo), x)

    def test_cono_nel_grafico(self):
        self.has("const coX = () => { const C = R.breve && R.breve.cono;")
        self.has("AL.co = coGeo();")
        self.has("coPaint(bk, x, y);")                                      # dietro le candele
        self.has('o["1h"].log')
        self.has('o["4h"].log.map(v => v / 2)')
        self.has("AL.C.find(b => b.time === t0 - AL.bar)")                   # ancora sulla candela che chiude a t0
        self.has("b && b.inv, e && e[1], e && e[3]")                         # scala: anche il cono a 4 ore
        self.has("Math.max(nF, nB)")                                         # spazio a destra per il cono

    def test_legenda_e_ora_agitata(self):
        self.has("Cono calibrato: circa 80% dentro")
        self.has("cono ALC (stima a mano, ~62%)")
        self.has("cono calibrato non disponibile in questo giro")
        self.has("ora agitata: il cono è meno affidabile (circa 2 volte su 3 dentro)")
        self.has('$("alcAg").hidden = !(ag && ag.agitata)')
        self.has('<p class="alcAg" id="alcAg" hidden></p><p class="alcLive" id="alcLive" hidden></p>', self.T)
        self.assertIn(".alcAg{", self.T)
        self.assertIn("color:var(--orange)", self.T[self.T.index(".alcAg{"):self.T.index(".alcAg{") + 200])

    def test_riga_dal_vivo(self):
        self.has("Cono calibrato: dentro <b>${kz.dentro} su ${kz.n} (${pc0(kz.pct)})</b>")
        self.has("Cono calibrato: <b>in raccolta</b>")
        self.has("kz && kz.n >= kmin")

    def test_tabella_per_regime(self):
        f = self.PARTE[self.PARTE.index("function coTab("):]
        for x in ('[["7g", "7 giorni"], ["30g", "30 giorni"], ["90g", "90 giorni"]]', "R.previsioni_breve.cono_b2", "pct_sopra", "pct_sotto"):
            self.has(x, f)
        self.has('[["tutti", "Tutte"], ["basso", "Bassa"], ["medio", "Media"], ["alto", "Alta"], ["agitata", "Ore agitate"]]')
        self.has('f !== "cono_b2"')                                         # niente doppione nella tabella dell'ALC
        self.has("E.innerHTML = coTab() + ")

    def test_nessuna_direzione_nuova(self):
        f = self.PARTE[self.PARTE.index("// ---- cono calibrato B2"):self.PARTE.index("const alcRe = ")]
        for w in ("rialzo", "ribasso", "long", "short", "▲", "▼"):
            self.assertNotIn(w, f.lower() if w.isalpha() else f)


if __name__ == "__main__":
    unittest.main()
