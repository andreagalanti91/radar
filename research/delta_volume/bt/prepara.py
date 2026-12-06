"""Prepara le serie al minuto per il backtest delta volume (PREREG + Deviazioni 1-6).

Legge dati/perp_1m.csv.gz e dati/spot_1m.csv.gz, calcola su griglia al minuto (perp completo):
  z (delta / dev. std dei 1.440 minuti precedenti), vol24 (dev. std rendimenti 1m dei 1.440 precedenti),
  impatto atteso dalla regressione rifatta ogni giorno sui 30 giorni precedenti, delta spot allineato.
Salva bt/_cache/serie.npz. Nessun look-ahead: ogni statistica usa solo minuti < t (regressione: giorni < giorno di t).
"""
import os
import numpy as np
import pandas as pd

QUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(QUI)
CACHE = os.path.join(QUI, "_cache")
W = 1440
MINP = 1200
GIORNI_REG = 30


def carica(nome, cols):
    df = pd.read_csv(os.path.join(BASE, "dati", nome), usecols=cols)
    return df


def main():
    os.makedirs(CACHE, exist_ok=True)
    p = carica("perp_1m.csv.gz", ["t_ms", "high", "low", "close", "quote_volume", "delta_usd"])
    p = p.sort_values("t_ms").reset_index(drop=True)
    t_ms = p["t_ms"].to_numpy(np.int64)
    assert np.all(np.diff(t_ms) == 60000), "perp non continuo"
    n = len(p)
    close = p["close"].to_numpy(float)
    low = p["low"].to_numpy(float)
    high = p["high"].to_numpy(float)
    qv = p["quote_volume"].to_numpy(float)
    valido = qv > 0  # Deviazione 1
    delta = np.where(valido, p["delta_usd"].to_numpy(float), np.nan)

    # Deviazione 2: dev. std mobile sui 1.440 minuti precedenti (t escluso)
    sd = pd.Series(delta).rolling(W, min_periods=MINP).std(ddof=1).shift(1).to_numpy()
    z = delta / sd
    z[~valido] = np.nan

    # rendimento del minuto
    r1 = np.full(n, np.nan)
    r1[1:] = np.log(close[1:] / close[:-1])
    r1v = np.where(valido, r1, np.nan)
    vol24 = pd.Series(r1v).rolling(W, min_periods=MINP).std(ddof=1).shift(1).to_numpy()

    # Deviazione 5: regressione r = a + b*imb + c*ln(qv), rifatta ogni giorno UTC sui 30 giorni precedenti
    giorno = (t_ms // 86_400_000).astype(np.int64)
    g0 = giorno[0]
    gi = giorno - g0
    ng = gi[-1] + 1
    imb = np.where(valido, delta / np.where(valido, qv, 1.0), np.nan)
    lqv = np.where(valido, np.log(np.where(valido, qv, 1.0)), np.nan)
    ok = valido & np.isfinite(r1) & np.isfinite(imb)
    X = np.stack([np.ones(n), imb, lqv], axis=1)
    X[~ok] = 0.0
    y = np.where(ok, r1, 0.0)
    xtx = np.zeros((ng, 3, 3))
    xty = np.zeros((ng, 3))
    for a in range(3):
        xty[:, a] = np.bincount(gi, weights=X[:, a] * y, minlength=ng)
        for b in range(3):
            xtx[:, a, b] = np.bincount(gi, weights=X[:, a] * X[:, b], minlength=ng)
    cnt = np.bincount(gi, weights=ok.astype(float), minlength=ng)
    cxtx = np.concatenate([np.zeros((1, 3, 3)), np.cumsum(xtx, axis=0)])
    cxty = np.concatenate([np.zeros((1, 3)), np.cumsum(xty, axis=0)])
    ccnt = np.concatenate([[0.0], np.cumsum(cnt)])
    coef = np.full((ng, 3), np.nan)
    for d in range(GIORNI_REG, ng):
        A = cxtx[d] - cxtx[d - GIORNI_REG]  # giorni d-30 .. d-1
        bvec = cxty[d] - cxty[d - GIORNI_REG]
        if ccnt[d] - ccnt[d - GIORNI_REG] < 0.9 * GIORNI_REG * 1440:
            continue
        coef[d] = np.linalg.solve(A, bvec)
    cg = coef[gi]
    pred = cg[:, 0] + cg[:, 1] * imb + cg[:, 2] * lqv
    pred = np.where(valido, pred, 0.0)
    pred[np.isnan(cg[:, 0])] = np.nan

    # spot allineato alla griglia del perp
    s = carica("spot_1m.csv.gz", ["t_ms", "quote_volume", "delta_usd"])
    idx = ((s["t_ms"].to_numpy(np.int64) - t_ms[0]) // 60000).astype(np.int64)
    m = (idx >= 0) & (idx < n)
    delta_spot = np.full(n, np.nan)
    sqv = s["quote_volume"].to_numpy(float)
    ds = np.where(sqv > 0, s["delta_usd"].to_numpy(float), np.nan)
    delta_spot[idx[m]] = ds[m]

    np.savez(os.path.join(CACHE, "serie.npz"), t_ms=t_ms, close=close, low=low, high=high, qv=qv,
             delta=delta, sd=sd, z=z, r1=r1, vol24=vol24, pred=pred, delta_spot=delta_spot,
             coef=coef, giorno0=np.array([g0]))
    print("righe", n, "z validi", np.isfinite(z).sum(), "pred validi", np.isfinite(pred).sum(),
          "spot validi", np.isfinite(delta_spot).sum())
    # coefficienti medi (diagnostica, non dipende dai rendimenti futuri)
    print("coef mediani a,b,c:", np.nanmedian(coef, axis=0))


if __name__ == "__main__":
    main()
