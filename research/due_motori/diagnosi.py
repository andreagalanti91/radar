"""due_motori · diagnosi DOPO l'esito (descrittiva: non cambia il verdetto). Uso: diagnosi.py scelte|placebo|stili → stampa"""
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dm as E  # noqa: E402
import pr_ls as L  # noqa: E402
import pr_run as P  # noqa: E402
import pr_stat as T  # noqa: E402

A0, A1 = "2021-01-01", "2026-11-30"
pn, _, _ = P.carica_ls(); M = E.matrici(pn); SEG = L.segnali(pn)
_d = pd.read_csv(E.HERE.parent / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); BTC = _d[_d["serie"] == "BTCUSDT"].set_index("data")
F = E.sett(E.fattori(M, E.D(), BTC)[A0:A1]); RF = E.sett((P.rf_giornaliero() / 365.25)[A0:A1])


def corri(a):
    S, g, d = a
    r = E.libro({**M, "S": S}, g, d); return r["eq"].pct_change()[A0:A1], r["ordini"][A0:A1].sum(), r["rot"][A0:A1].sum()


def sette(pool, S, d=E.D(), giorni=range(7)):
    q = pool.map(corri, [(S, g, d) for g in giorni]); n = len(F) * len(giorni)
    return pd.concat([x[0] for x in q], axis=1).mean(axis=1), sum(x[1] for x in q) / n, sum(x[2] for x in q) / n


def riga(n, r, o=0, t=0, FF=None):
    y = E.sett(r) - RF; FF = F if FF is None else FF; v = [T.alfa(z, FF, 8, B=500) for z in (y, y[:"2023"], y["2024":], y["2022":])]; m = T.metriche((1 + r).cumprod())
    print(f"{n:<38} alfa {v[0]['alfa']:+6.1f} (t {v[0]['t']:+.1f}) | 21–23 {v[1]['alfa']:+6.1f} | 24–26 {v[2]['alfa']:+6.1f} | senza 21 {v[3]['alfa']:+6.1f} (t {v[3]['t']:+.1f}) | CAGR {m['cagr']:5.1f} calo {m['dd']:6.1f} | ordini {o:.1f} rot {t:.2f}", flush=True)


def main(cosa):
    s = M["S"]
    with Pool(2) as pool:
        if cosa == "scelte":
            riga("base", *sette(pool, s))
            for n, d in {"P3 originale, 7 giorni": E.D(liq_min=5e6, n=None, fascia=0.), "P3 + liquidità 50M": E.D(n=None, fascia=0.), "8+8 senza permanenza": E.D(tieni=0.), "8+8 ribilanciate ogni settimana": E.D(fascia=0.),
                         "5+5": E.D(n=5), "12+12": E.D(n=12, n_min=30), "liquidità 20M": E.D(liq_min=20e6), "liquidità 100M": E.D(liq_min=100e6), "resta 30%": E.D(tieni=.3), "resta 50%": E.D(tieni=.5)}.items(): riga(n, *sette(pool, s, d))
            for k in (1, 3, 7): x = np.full_like(s, np.nan); x[k:] = s[:-k]; riga(f"segnale vecchio di {k} giorni in più", *sette(pool, x))
        if cosa == "stili":
            lr = np.log(pn["close"]).diff(); st = {"momentum 14 g": SEG["MOM14"], "momentum 30 g": SEG["MOM30"], "inversione 3 g": -lr.rolling(3).sum(), "funding basso": SEG["P2"], "volatilità bassa": -lr.rolling(60, min_periods=45).std(), "momentum 90 g": lr.rolling(90).sum()}
            base = sette(pool, s); riga("base", *base); FF = F.copy()
            for n, x in st.items(): q = sette(pool, x.to_numpy(float)); riga("libro " + n, *q); FF[n] = E.sett(q[0])
            riga("base oltre i 6 stili", *base, FF=FF); a = T.alfa(E.sett(base[0]) - RF, FF, 8, B=500); print("beta", dict(zip(FF, np.round(a["beta"], 2))))
        if cosa == "placebo":
            z = np.random.default_rng(1); R = []
            def caso(rho): return np.where(np.isfinite(s), L.punteggi_casuali(*s.shape, rho, z), np.nan)
            for rho in (.8, .9, .95): print("rho", rho, "rotazione %.2f" % sette(pool, caso(rho), giorni=[0])[2])
            for _ in range(60):
                y = (E.sett(sette(pool, caso(float(sys.argv[2])))[0]) - RF).dropna(); X = F.reindex(y.index).dropna()
                R.append(100 * T.ANNO * np.linalg.lstsq(np.column_stack([np.ones(len(X)), X]), y[X.index].to_numpy(), rcond=None)[0][0])
            R = np.array(R); print(f"placebo 60 copie × 7 tranche: media {R.mean():+.1f}, sd {R.std():.1f}, massimo {R.max():+.1f}")


if __name__ == "__main__":
    main(sys.argv[1])
