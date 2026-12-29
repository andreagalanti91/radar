"""Il placebo vettoriale di research/popeye/run.py dà gli stessi R del motore vero sugli stessi ingressi."""
import importlib.util, unittest
from pathlib import Path
import numpy as np
import pandas as pd
from radar import popeye_motore as M

SP = importlib.util.spec_from_file_location("popeye_run", Path(__file__).resolve().parents[1] / "research/popeye/run.py"); RUN = importlib.util.module_from_spec(SP)


class Placebo(unittest.TestCase):
    def test_uguale_al_motore(self):
        import sys
        argv, sys.argv = sys.argv, ["run.py"]
        try: SP.loader.exec_module(RUN)
        finally: sys.argv = argv
        g = np.random.default_rng(3); n = 96 * 420; c = 100 * np.exp(np.cumsum(g.normal(0, .002, n))); o = np.r_[100, c[:-1]]
        d = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * (1 + g.random(n) * .001), low=np.minimum(o, c) * (1 - g.random(n) * .001), close=c, q=1.0), index=pd.date_range("2024-01-01", periods=n, freq="15min")); RUN.K = 150
        for s in (-1, 1):
            S = M.Serie(M.griglia(d), s, 1); i0 = 96 * 200; p = S.o[i0]; a = abs(p)
            for parz in (True, False):
                x = dict(prezzo=p, stop0=p + .01 * a, meta=p - .015 * a, basso=p - .03 * a, alto=p + .004 * a, ingresso=S.t15[i0], parziale=parz); visti = []

                class G:                                          # generatore finto: ricorda gli indici estratti
                    def integers(self, lo, hi, k): visti[:] = list(np.random.default_rng(1).integers(lo, hi, k)); return np.array(visti)
                v = RUN.placebo(S, x, False, G())
                for i, r in zip(visti, v):
                    q = S.o[i]; b = abs(q); y = M.nuovo(dict(var="V1", alto=q + .004 * b, basso=q - .03 * b, meta=q - .015 * b, estremo=0, t=S.t15[i] - pd.Timedelta(days=1), tipo="mercato", entra=q, stop=q + .01 * b, parziale=parz)); j = i
                    while not M.passo(y, S.t15[j], S.o[j], S.h[j], S.l[j], S.c[j], 1): j += 1
                    self.assertAlmostEqual(y["r"], r, delta=.012, msg=f"{s} {parz} {i} {y['motivo']}")   # scarto: funding a passi di una candela


if __name__ == "__main__":
    unittest.main()
