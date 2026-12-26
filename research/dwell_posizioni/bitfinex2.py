"""Completa cache/bfx.npz solo dove serve: le 24 ore prima di ogni tocco forte BTC fra le due date. Rispetta il limite pubblico (attese crescenti)."""
import sys, time, numpy as np, pandas as pd, requests, pos as P, esegui as E
z = E.mon("BTC"); F = P.r.forti(z); f = P.K / "bfx.npz"; q = np.load(f); X, T0 = q["x"], int(q["t0"]); fatto = {tuple(a) for a in q["fatto"]}; g = lambda d: int(pd.Timestamp(d).value // 60_000_000_000) - T0
i = np.sort(F["e"]) + int(z.g0.value // 60_000_000_000) - T0; i = i[(i >= max(g(sys.argv[1]), 1500)) & (i < g(sys.argv[2]))]; pag = []
for m in i:
    if np.isfinite(X[m - 1451:m - 9]).any(0).all() and np.isfinite(X[m - 1451:m - 1400]).any(0).all() and np.isfinite(X[m - 60:m - 9]).any(0).all(): continue
    if not pag or m - 9 > pag[-1] + 9999: pag.append(m - 1500)
print("pagine", len(pag), flush=True); S = requests.Session(); pausa = 6
for n, da in enumerate(pag):
    for j, l in enumerate(("long", "short")):
        for t in range(30):
            r = S.get(f"https://api-pub.bitfinex.com/v2/stats1/pos.size:1m:tBTCUSD:{l}/hist", params=dict(limit=10000, sort=1, start=(T0 + da) * 60000, end=(T0 + da + 9999) * 60000), timeout=60)
            if r.status_code == 200: break
            pausa = min(pausa + 2, 20); print(da, l, r.status_code, flush=True); time.sleep(75)
        r.raise_for_status(); a = np.array(r.json(), float).reshape(-1, 2); k = (a[:, 0] // 60000 - T0).astype(int); u = (k >= 0) & (k < len(X)); X[k[u], j] = a[u, 1]; time.sleep(pausa)
    if n % 5 == 4: np.savez_compressed(f, x=X, t0=T0, fatto=q["fatto"]); print(n + 1, "/", len(pag), flush=True)
np.savez_compressed(f, x=X, t0=T0, fatto=q["fatto"]); print("fine", flush=True)
