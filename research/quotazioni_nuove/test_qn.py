"""python3 research/quotazioni_nuove/test_qn.py — prove su dati costruiti, nessun dato reale."""
import sys, unittest
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qn_motore as M  # noqa: E402


def finto(drift_nuove=-0.01, giorni=500, seme=0, vecchie=30, nuove=40, gruppo=1):
    rng = np.random.default_rng(seme); cal = pd.date_range("2020-01-01", periods=giorni)
    nomi = ["BTCUSDT"] + [f"V{i}USDT" for i in range(vecchie)] + [f"N{i}USDT" for i in range(nuove)]
    r = rng.normal(0, .02, (giorni, len(nomi))); r += -.0002; r[:, 1 + vecchie:] += drift_nuove       # −σ²/2: rendimento medio semplice nullo
    c = pd.DataFrame(100 * np.exp(np.cumsum(r, 0)), cal, nomi)
    for i in range(nuove):
        c.iloc[:200 + 5 * gruppo * (i // gruppo), 1 + vecchie + i] = np.nan
    o = c.shift(1); o = o.where(o.notna(), c)
    return dict(open=o.where(c.notna()), high=c * 1.01, low=c * .99, close=c, quote_volume=c.notna().replace(False, np.nan) * 5e7,
                tbs=c * 0 + .5, f=c * 0)


class T(unittest.TestCase):
    def test_pesi_neutrali_e_tetto(self):
        S = M.prepara(finto()); r = M.R(); W = M.pesi(M.nuove(S, r), S, r)
        self.assertTrue(np.allclose(W.sum(1), 0)); self.assertLessEqual(-W.min(), .05 + 1e-12)
        self.assertLessEqual(np.where(W < 0, -W, 0).sum(1).max(), .5 + 1e-9); self.assertTrue((W != 0).any())

    def test_eta(self):
        pn = finto(); S = M.prepara(pn); sel = M.nuove(S, M.R())
        eta = pn["close"].notna().cumsum().reindex(S["sab"]).to_numpy()
        self.assertTrue(((eta[sel] >= 15) & (eta[sel] <= 180)).all())
        self.assertFalse(sel[:, :31].any())                        # presenti dall'inizio: mai «nuove»

    def test_nessuno_sguardo_al_futuro(self):
        pn = finto(); S = M.prepara(pn); k = 45; t = S["lun"][k]; r = M.R(sotto=True)
        a = M.pesi(M.nuove(S, r), S, r)[k]
        p2 = {n: v.copy() for n, v in pn.items()}
        for n in ("high", "low", "close", "quote_volume", "f"):
            p2[n].loc[t - pd.Timedelta(days=1):] *= 3.0
        S2 = M.prepara(p2); self.assertTrue(np.array_equal(a, M.pesi(M.nuove(S2, r), S2, r)[k])); self.assertTrue(a.any())

    def test_sotto_primo_giorno(self):
        S = M.prepara(finto()); sel = M.nuove(S, M.R(sotto=True))
        i, j = np.nonzero(sel); self.assertTrue((S["c_sab"][i, j] < S["c_primo"][j]).all())

    def test_segno_e_fasi(self):
        pn = finto(-.01); SS = [M.prepara(pn, k) for k in range(7)]; q = M.corri(SS, M.R())
        self.assertGreater(q["lordo"][q["attive"]].mean(), .01)    # le nuove scendono del 7% a settimana: lo short guadagna circa 3,5%
        q0 = M.corri([M.prepara(finto(0.0, seme=3), k) for k in range(7)], M.R()); self.assertLess(abs(q0["lordo"].mean()), .005)
        self.assertEqual((SS[2]["R"][5, 0]), (lambda o, t: o[t + pd.Timedelta(days=7)] / o[t] - 1)(pn["open"]["BTCUSDT"], SS[2]["lun"][5] + pd.Timedelta(days=2)))

    def test_funding_short_paga(self):
        pn = finto(0.0); pn["f"] = pn["f"] - .001; q = M.corri([M.prepara(pn)], M.R())
        W = q["W"][0]; k = int(np.flatnonzero(W.any(1))[5]); self.assertAlmostEqual(q["funding"].iloc[k], (W[k] * .007).sum(), delta=.002)

    def test_placebo(self):
        SS = [M.prepara(finto(-.01), k) for k in range(2)]; q = M.corri(SS, M.R())
        p = M.placebo(SS, q["W"], np.random.default_rng(1)); self.assertLess(abs(p.mean()), .006); self.assertLess(p.mean(), q["netto"].mean())

    def test_copertura_mercato(self):
        S = M.prepara(finto()); r = M.R(copertura="mercato"); W = M.pesi(M.nuove(S, r), S, r)
        self.assertTrue(np.allclose(W.sum(1), 0)); self.assertFalse(W[:, 0].any())


if __name__ == "__main__":
    unittest.main()
