"""Palestra · stato di partenza del ciclo dal vivo e numeri di riferimento. Uso: python semina.py <cache> [fino] → seme.json, seme_dati.csv, riferimento.json"""
import json, sys
import numpy as np, pandas as pd, requests
import pal as P, run as R, run2 as Q, run3 as S
SU = .975


def seme(X, T, fino):
    """Punteggi, stato delle regole e operazioni virtuali aperte alla chiusura di `fino`, con i soli dati fino a quel giorno."""
    d = .5 ** (1 / P.META); s, w, st = {}, {}, {}; _, log, _ = S.titolari(T[(T.fine <= fino) & ~T.aperta].reset_index(drop=True), su=SU); ch = T[(T.fine <= fino) & ~T.aperta]
    for k, y in ch.groupby("regola"): e = d ** ((fino - y.fine).dt.days.to_numpy()); s[k] = float((np.clip(y.R, -1.5, 1.6) * e).sum()); w[k] = float(e.sum())
    for g, k, a, *_ in log:
        if pd.Timestamp(g) <= fino: st[k] = a
    ap = T[(T.g < fino) & ((T.fine > fino) | T.aperta)]; V = []
    for r in ap.itertuples():
        x = X[r.a]; i = r.i; j = x.index.get_loc(fino) - i; f = x.funding.fillna(0).to_numpy()[i + 1:i + j + 1]; V.append(dict(r=r.regola, a=r.a, d=int(r.d), g=str(r.g.date()), ing=float(x.open.iloc[i + 1]), sl=round(float(r.sl), 6), tp=round(float(r.tp), 6), giorni=int(j), car=float(r.d * f.sum())))
    return dict(fino=str(fino.date()), punteggi={k: dict(s=round(s[k], 6), w=round(w[k], 6), n=int((ch.regola == k).sum()), stato=st.get(k, "riserva")) for k in sorted(s)}, virtuali=V, promozioni=[[str(g), k, a, p] for g, k, a, p, _ in log if pd.Timestamp(g) <= fino])


def storia(X, fino, n=450):
    return pd.concat([x[x.index <= fino].tail(n)[["open", "high", "low", "close", "volume", "tbv", "funding", "oi", "w"]].assign(moneta=a) for a, x in X.items()]).rename_axis("date").reset_index()[["date", "moneta", "open", "high", "low", "close", "volume", "tbv", "funding", "oi", "w"]]


def okx_funding(a):
    r, dopo = [], ""
    for _ in range(3): j = requests.get("https://www.okx.com/api/v5/public/funding-rate-history", params=dict(instId=f"{a}-USDT-SWAP", limit=100, after=dopo), timeout=30).json()["data"]; r += j; dopo = j[-1]["fundingTime"]
    f = pd.DataFrame(r); return f.realizedRate.astype(float).groupby(pd.to_datetime(f.fundingTime.astype("int64"), unit="ms").dt.normalize()).sum()


if __name__ == "__main__":
    w, eq = P.versi_w32(); X, eq = S.mondo(sys.argv[1]); fino = pd.Timestamp(sys.argv[2] if len(sys.argv) > 2 else "2026-12-21"); T, E = P.tabella(X)
    ok, log, _ = S.titolari(T[~T.aperta].reset_index(drop=True), su=SU); C = T[~T.aperta].reset_index(drop=True); da = pd.Timestamp("2022-01-01")
    for a, x in X.items(): m = x.funding.isna() & (x.index >= "2026-12-01"); x.loc[m, "funding"] = okx_funding(a).reindex(x.index[m]).to_numpy()   # dicembre: l'archivio mensile manca ancora
    sd, st = seme(X, T, fino), storia(X, fino); from radar import palestra as L
    for a in L.MONETE:   # segnali dell'ultimo giorno: entrano all'apertura dopo, lo studio non li ha ancora
        q = L.segnali(st[st.moneta == a].set_index("date")[L.COL].astype(float)).iloc[-1]
        for n in L.NOMI:
            if q[n] and not any((v["r"], v["a"], v["d"]) == (n, a, int(q[n])) for v in sd["virtuali"]): sl, tp = L.misure(float(q["atr"])); sd["virtuali"].append(dict(r=n, a=a, d=int(q[n]), g=sd["fino"], ing=None, sl=sl, tp=tp, giorni=0, car=0.0)); print("segnale dell'ultimo giorno:", n, a, int(q[n]))
    json.dump(sd, open("seme.json", "w"), indent=1); st.to_csv("seme_dati.csv", index=False, float_format="%.8g")
    t = C[ok & (C.g >= da)].assign(pr=lambda y: y.regola.ne("R3")).sort_values(["g", "pr"], kind="stable"); c = Q.conto(t, E, X, .01); z = ((eq["BTC"] + eq["ETH"]) / 2)["2022":]; wr, mw = R.ridotto(z, "2022-01-01", "2026-12-21")
    f = lambda k: {a: float(b) for a, b in P.misure(k).items()}; r3 = C[(C.regola == "R3") & (C.g >= da)]; zz, cc = z.pct_change().reindex(c.index).fillna(0), c.pct_change().fillna(0); lo = R.ridotto(c, "2022-01-01", "2026-12-21")[1]
    mm = (1 + .5 * mw * zz + .5 * lo * cc).cumprod(); k = R.ridotto(mm, "2022-01-01", "2026-12-21")[1]; mm = (1 + k * (.5 * mw * zz + .5 * lo * cc)).cumprod(); h = len(mm) // 2
    # l'aggiunta della palestra migliora W3.2? mesi interi ricampionati, a parità di calo (misure fissate sul periodo intero)
    M = pd.DataFrame(dict(w=wr.pct_change(), i=mm.pct_change())).fillna(0); mg = M.groupby(M.index.to_period("M")).sum().to_numpy(); r = np.random.default_rng(5); b = mg[r.integers(0, len(mg), (5000, len(mg)))]; sh = b.mean(1) / b.std(1); p = float((sh[:, 1] <= sh[:, 0]).mean())
    print("p insieme non migliore di W3.2:", round(p, 3), "| metà del periodo: insieme", [round(100 * float(q.iloc[-1] / q.iloc[0] - 1), 1) for q in (mm[:h], mm[h:])], "W3.2 ridotta", [round(100 * float(q.iloc[-1] / q.iloc[0] - 1), 1) for q in (wr[:h], wr[h:])])
    rif = dict(palestra=f(c), w32_ridotta=f(wr), insieme=f(mm), quota_w32=round(.5 * mw * k, 2), rischio_palestra=round(.5 * lo * k, 2), p_insieme=round(p, 3), segnali=len(t), r3=dict(n=len(r3), vinte=round(100 * float((r3.res > 0).mean())), media_vinta=round(100 * float(r3.res[r3.res > 0].mean()), 1), media_persa=round(100 * float(r3.res[r3.res <= 0].mean()), 1), peggiore=round(100 * float(r3.res.min()), 1)))
    json.dump(rif, open("riferimento.json", "w"), indent=1); print(json.dumps(rif, indent=1)); a = mm; print("insieme per anno", (a.resample("YE").last().pct_change().fillna(a.resample("YE").last().iloc[0] - 1) * 100).round(1).to_dict(), "\npalestra per anno", (c.resample("YE").last().pct_change().fillna(c.resample("YE").last().iloc[0] - 1) * 100).round(1).to_dict())
