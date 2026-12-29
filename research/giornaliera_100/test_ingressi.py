"""Il prezzo usato per rifare le operazioni deve essere quello d'ingresso archiviato (entro 0,15% di mediana)."""
import pickle, unittest, numpy as np, pandas as pd, u as U
class T(unittest.TestCase):
    def test_prezzi(self):
        t0, O, *_ = U.prezzi(); F = pickle.load(open(U.K / "F.pkl", "rb")); v = pickle.load(open(U.R_ / "dwell_revisione/cache/V.pkl", "rb"))["BTC"]["1,5%", ""]; m = pickle.load(open(U.R_ / "dwell_nuove/cache/ops.pkl", "rb"))["BTC"][(4, (5, 1, 1))]; W = pd.read_csv(U.R_ / "w32_ufficiale/tab_operazioni_2018.csv")
        P = {"Infraday": v["p"], "migrazione": m["p"], "W3.2": W.prezzo_in.values, "swing 4h": pd.read_csv(U.R_ / "range_swing/operazioni_4h.csv").p_in.values, "swing 1h": pd.read_csv(U.R_ / "range_swing/operazioni_1h.csv").p_in.values}
        for a, p in P.items():
            e = F[a]["e"]; 
            if len(e) != len(p): i = np.searchsorted(e, F[a]["orig"]["e"]); e = e[i]; self.assertEqual(len(e), len(p), a)
            s = np.median((O[e] / p - 1) * F[a]["orig"]["d"]); z = np.median(np.abs(O[e] / p - 1)); print(a, f"scarto {100*z:.3f}% con verso {100*s:+.3f}%"); self.assertLess(z, .0015, a)
if __name__ == "__main__": unittest.main()
