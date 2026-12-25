"""Prova sulla carta del range settimanale (radar/range_carta.py): niente futuro, ingresso dopo il giro, stop prima dell'obiettivo, verdetto."""
import json, tempfile, unittest
from pathlib import Path
from unittest import mock
import numpy as np
import pandas as pd
from radar import range_carta as R

LUN = pd.Timestamp("2026-06-01")            # lunedì


def serie(punti, fine):
    """Prezzo a tratti lineari fra (ore da LUN, prezzo), candele da 15 minuti, volume costante."""
    i = pd.date_range(LUN, periods=fine * 4, freq=R.Q15); c = np.interp(np.arange(1, len(i) + 1) / 4, *zip(*punti)); o = np.r_[punti[0][1], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c), low=np.minimum(o, c), close=c, q=1.0, tbq=.6), index=i)


# tre settimane fra 100 e 120; nella quarta scende a 102 e poi risale oltre 110 (mid)
P = [(0, 110)] + [(24 * k, 120 if k % 2 else 100) for k in range(1, 21)] + [(504, 112), (530, 102), (560, 114), (600, 119.5), (640, 121), (700, 121)]
D = serie(P, 700); G = pd.Series(np.linspace(80, 110, 260), pd.date_range(end=D.index[-1].normalize() - pd.Timedelta(days=1), periods=260))
S = [g for g in R.segnali(D, G, "4h") if g["t"] > LUN + pd.Timedelta(hours=504)]


class Segnali(unittest.TestCase):
    def test_riconquista_del_mid(self):
        self.assertEqual(len(S), 1); g = S[0]; self.assertEqual(g["lato"], 1); self.assertAlmostEqual(g["tp"], 120, places=6)
        c = D.close[g["t"] - R.Q15]; self.assertGreater(c, 110); self.assertLess(D.close[g["t"] - R.Q15 * 17], 110); self.assertLess(g["stop"], 105)

    def test_niente_futuro(self):
        for k in R.VERS:
            tutti = R.segnali(D, G, k)
            for ore in (540, 552, 556, 560, 580, 640):
                t = LUN + pd.Timedelta(hours=ore); self.assertEqual(R.segnali(D[D.index < t], G[G.index < t.normalize()], k), [g for g in tutti if g["t"] <= t], (k, ore))

    def test_senza_vwap_a_favore_niente_4h(self):
        d = D.copy(); d.loc[d.index < LUN + pd.Timedelta(hours=504), ["q"]] = 1.0; alto = d.index[(d.close > 118)]; d.loc[alto, "q"] = 500.0
        self.assertEqual([g for g in R.segnali(d, G, "4h") if g["t"] > LUN + pd.Timedelta(hours=504) and g["t"] < LUN + pd.Timedelta(hours=580)], [])


class Conto(unittest.TestCase):
    def giri(self, ore, st=None, avvio=520):
        st = st or R.vuoto()
        for h in ore:
            t = LUN + pd.Timedelta(hours=h); R.passo(st, D[D.index + R.Q15 <= t], G[G.index < t.normalize()], "4h", t, LUN + pd.Timedelta(hours=avvio))
        return st

    def test_entra_dopo_il_giro_e_chiude(self):
        h = (S[0]["t"] - LUN) / pd.Timedelta(hours=1); st = self.giri([h + .7]); self.assertIsNone(st["aperta"]); self.assertEqual(st["attesa"]["entra"], str(S[0]["t"] + pd.Timedelta(minutes=45)))
        self.giri([h + 1.7], st); o = st["aperta"]; self.assertEqual(o["ingresso"], str(S[0]["t"] + pd.Timedelta(minutes=45))); self.assertAlmostEqual(o["prezzo"], D.open[o["ingresso"]]); self.assertAlmostEqual(o["quota"], min(1, .02 / o["sd"]))
        self.giri(range(int(h) + 3, 700), st); self.assertIsNone(st["aperta"]); c = st["chiuse"][0]; self.assertEqual(c["motivo"], "obiettivo"); self.assertAlmostEqual(c["prezzo_uscita"], 120, places=6)
        gg = (pd.Timestamp(c["uscita"]) - R.Q15 - pd.Timestamp(c["ingresso"])) / pd.Timedelta(days=1); r = 120 / c["prezzo"] - 1 - .0014 - .0003 * gg; self.assertAlmostEqual(c["r"], r, places=9); self.assertAlmostEqual(st["conto"], 10000 * (1 + c["quota"] * r), places=6)

    def test_salvataggio_a_meta_non_cambia_nulla(self):
        h = int((S[0]["t"] - LUN) / pd.Timedelta(hours=1)); a = self.giri(range(525, 690)); b = self.giri(range(525, h + 5)); b = self.giri(range(h + 5, 690), json.loads(json.dumps(b))); self.assertEqual(a, b)

    def test_segnale_visto_tardi_e_perso(self):
        h = (S[0]["t"] - LUN) / pd.Timedelta(hours=1); st = self.giri([h + 3.5]); self.assertIsNone(st["attesa"]); self.assertEqual(st["persi"], 1); self.giri([h + 4], st); self.assertEqual(st["persi"], 1)

    def test_segnali_prima_dell_avvio_ignorati(self):
        h = (S[0]["t"] - LUN) / pd.Timedelta(hours=1); st = self.giri([h + .5], avvio=h + .2); self.assertIsNone(st["attesa"]); self.assertEqual(st["persi"], 0)

    def test_stop_prima_dell_obiettivo_e_salto(self):
        i = pd.date_range(LUN, periods=3, freq=R.Q15); o = lambda s=1: dict(lato=s, ingresso=str(i[0]), prezzo=100.0, sd=.05, td=.05, quota=.4, letta=str(i[0]), peggio=0.0, ultimo=100.0)
        d = pd.DataFrame(dict(open=[100, 100, 90], high=[101, 106, 91], low=[99, 94, 89], close=[100, 100, 90], q=1.0, tbq=.5), index=i); a = o(); self.assertTrue(R.segui(a, d, "4h")); self.assertEqual((a["motivo"], a["prezzo_uscita"]), ("stop", 95))
        b = o(); self.assertTrue(R.segui(b, d.drop(i[1]), "4h")); self.assertEqual(b["prezzo_uscita"], 90); s = o(-1); self.assertTrue(R.segui(s, d, "4h")); self.assertEqual(s["prezzo_uscita"], 105); self.assertAlmostEqual(s["r"], -.05 - .0014)

    def test_limiti_di_ingresso(self):
        g = dict(lato=1, stop=88.0, tp=120.0); self.assertIsNone(R.apri(g, 100, "4h")); g["stop"] = 95.0; self.assertEqual(tuple(round(x, 6) for x in R.apri(g, 100, "4h")), (.05, .2)); self.assertIsNone(R.apri(g, 119.5, "4h")); self.assertIsNone(R.apri(g, 94, "4h")); self.assertAlmostEqual(R.apri({**g, "tp": None}, 100, "1h")[1], .1)


class Verdetto(unittest.TestCase):
    def ops(self, n, r): return [dict(ingresso=str(LUN + pd.Timedelta(days=i)), quota=.5, r=r(i)) for i in range(n)]

    def test_soglie(self):
        b = R.vuoto(); c = self.ops(150, lambda i: .03 if i % 2 else -.01); self.assertEqual(R.verdetto(b, c), "in prova"); b["chiuse"] = self.ops(20, lambda i: .03 if i % 2 else -.02); b["conto"] = 10500
        self.assertEqual(R.verdetto(b, c), "regge"); self.assertEqual(R.verdetto(b, c[:149]), "in prova"); self.assertEqual(R.verdetto({**b, "conto": 9900}, c), "non regge"); self.assertEqual(R.verdetto({**b, "calo": .16}, []), "fermata")
        self.assertEqual(R.verdetto(b, self.ops(100, lambda i: .01 if i % 3 else -.06)), "fermata")

    def test_giro_con_una_moneta_che_non_risponde(self):
        def leggi(m, ora):
            if m == "SOL": raise ValueError("rete")
            return D[D.index + R.Q15 <= ora], G
        with mock.patch.object(R, "candele", side_effect=lambda m, i, n, ora: leggi(m, ora)[0] if i == "15m" else pd.DataFrame(dict(close=G))): s = R.giro(None, LUN + pd.Timedelta(hours=600))
        self.assertEqual(s["errori"], ["SOL: ValueError"]); self.assertEqual(len(s["monete"]), 11); self.assertEqual(s["riepilogo"]["4h"]["verdetto"], "in prova"); self.assertAlmostEqual(s["livelli"]["mid"], 110, places=6)

    def test_senza_btc_non_scrive(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(R, "candele", side_effect=ValueError("rete")): f = Path(t) / "x.json"; self.assertEqual(R.main(f), 1); self.assertFalse(f.exists())


class Giro(unittest.TestCase):
    def test_passo_isolato_nel_workflow(self):
        s = (Path(R.__file__).resolve().parents[1] / ".github/workflows/daily.yml").read_text(encoding="utf-8"); p = s.split("- name: Range settimanale sulla carta")[1].split("      - name:")[0]
        self.assertIn("continue-on-error: true", p); self.assertIn("run: python -m radar.range_carta", p); self.assertNotIn("TELEGRAM", p)
        self.assertLess(s.index("run: python -m radar.cli daily"), s.index("run: python -m radar.range_carta")); self.assertLess(s.index("run: python -m radar.range_carta"), s.index("\n          git add data/\n"))


if __name__ == "__main__":
    unittest.main()
