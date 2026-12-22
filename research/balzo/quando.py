"""Il 22/12 con ogni punteggio del ciclo 6: a che ora avrebbe avvisato (perp OKX). «no 0.93» = è arrivato al 93% della soglia."""
import sys, pandas as pd, numpy as np
sys.path.insert(0, "../.."); from radar import sentinella as S
RAW = "/tmp/claude-0/s/531790966300/scratchpad/balzo/raw"; T = pd.read_csv("ciclo6.csv"); S.FINESTRE = (3, 5, 15, 30); ms = lambda t: int(pd.Timestamp(t).timestamp() * 1000); rows = []
for m in ("ZEC", "BTC", "ETH", "SOL"):
    c = pd.read_pickle(f"{RAW}/kl_{m}.pkl").c; c = c[(c.index.hour == 23) & (c.index.minute == 59)][-31:]; sg = float(np.log(c.astype(float)).diff().std()); K = pd.read_pickle(f"{RAW}/sett_{m}.pkl"); M = [(t, S.misura(K[K.t < ms(t)].to_numpy()[-10400:], sg)) for t in pd.date_range("2026-12-22 19:30", "2026-12-22 22:29", freq="1min")]; print(m, "σ giornaliera", round(100 * sg, 1), "%")
    for x in T[(T.m == m) & (T.d == 1) & (T.sig == 30)].itertuples():
        v = [(t, z[f"z{x.w}"] * z[f"V{x.w}"] ** x.p if z[f"z{x.w}"] >= 1.5 and z[f"V{x.w}"] >= 2 else 0) for t, z in M]; h = next((t for t, s in v if s >= x.y), None); rows.append((x.liv, x.w, x.p, m, f"{h:%H:%M}" if h is not None else f"no {max(s for _, s in v) / x.y:.2f}"))
D = pd.DataFrame(rows, columns=["liv", "w", "p", "m", "h"]); print(D.pivot(index=["liv", "w", "p"], columns="m", values="h")[["ZEC", "BTC", "ETH", "SOL"]].to_string())
