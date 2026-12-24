"""Aggiunta 1: controlli sulla finalista 1 (nessuna scelta di parametri)."""
import json, sys, ctypes as ct
import numpy as np, pandas as pd, rs, run
from concurrent.futures import ThreadPoolExecutor
TFn, RG, CF = "1h", 3, (1, 3, 2, 1, 2); PER = {"2018-22": ("2018-01-01", "2023-01-01"), "2023-26": ("2023-01-01", "2026-12-24")}
def rias(t, **k): c = rs.conto(t, **k); return f"op {c['n']:3d} vinte {c['wr']*100:4.1f}% fine {c['fine']:7.0f} calo {c['dd']*100:4.1f}% PF {c['pf']:.2f} media {t.r.mean()*100:+.2f}%"
def indipendente(d, da, a, ore=1, mult=2, giorni=14):
    """Riscrittura senza guardare il motore: settimana lun-dom UTC, candele 1h, ingressi e uscite a mano."""
    d = d[:len(d) // 96 * 96]; h = d.resample(f"{ore}h").agg(dict(open="first", high="max", low="min", close="last")); w = d.groupby(d.index.normalize() - pd.to_timedelta(d.index.weekday, unit="D")).agg(dict(high="max", low="min"))
    lun = h.index.normalize() - pd.to_timedelta(h.index.weekday, unit="D"); W = w.shift(1); hi = W.high.reindex(lun).values; lo = W.low.reindex(lun).values
    tp = (d.high + d.low + d.close) / 3; k = d.index.to_period("M"); vw = ((tp * d.q).groupby(k).cumsum() / d.q.groupby(k).cumsum()).ffill().values[4 * ore - 1::4 * ore]
    O, H, L, C = (h[x].values for x in ("open", "high", "low", "close")); pc = np.r_[H[0] - L[0], 0 * C[1:]]; tr = np.r_[H[0] - L[0], np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])]; at = pc
    at[0] = tr[0]
    for i in range(1, len(tr)): at[i] = (at[i - 1] * 13 + tr[i]) / 14
    q = {x: d[x].values for x in ("open", "high", "low", "close")}; fl, fs = rs.funding(d.index); out = []; ultimo = -1; e0, e1 = d.index.searchsorted(pd.Timestamp(da)), d.index.searchsorted(pd.Timestamp(a)); basso = alto = False
    for i in range(30, len(h) - 1):
        if np.isnan(hi[i]) or np.isnan(hi[i - 2]) : continue
        am = hi[i] - lo[i]; m = (hi[i] + lo[i]) / 2; seg = 0
        if basso and C[i - 1] <= m < C[i]: seg = 1; basso = False
        if alto and C[i - 1] >= m > C[i]: seg = -1; alto = False
        tb, ta = L[i] <= lo[i] + am / 4, H[i] >= hi[i] - am / 4
        if tb and not ta: basso, alto = True, False
        elif ta and not tb: basso, alto = False, True
        elif ta and tb: basso = alto = False
        if not seg or (C[i] - vw[i]) * seg <= 0: continue
        e = (i + 1) * 4 * ore
        if not (e0 <= e < e1) or e <= ultimo: continue
        p = q["open"][e]; s = (L[i - 4:i + 1].min() - at[i] / 4) if seg > 0 else (H[i - 4:i + 1].max() + at[i] / 4); r = mult * (p - s) * seg / p; T = hi[i] if seg > 0 else lo[i]; g = (T - p) * seg / p
        if r <= 0: continue
        r = max(r, .005)
        if r > .10 or g < .007: continue
        S = p * (1 - seg * r); f = min(e + giorni * 96, e1); x = f - 1; px = q["close"][x]
        for j in range(e, f):
            if (q["low"][j] <= S) if seg > 0 else (q["high"][j] >= S): x = j; px = min(S, q["open"][j]) if seg > 0 else max(S, q["open"][j]); break
            if (q["high"][j] >= T) if seg > 0 else (q["low"][j] <= T): x = j; px = T; break
        rr = (px - p) * seg / p - .0014 - (fl[x] - fl[e] if seg > 0 else -(fs[x] - fs[e])); out.append((e, x, seg, rr, r)); ultimo = x
    return pd.DataFrame(out, columns=["e", "x", "lato", "r", "sd"])
if __name__ == "__main__":
    d = rs.carica(); D = rs.Dati(d); base = {k: D.una(TFn, RG, CF, *v) for k, v in PER.items()}
    print("BASE"); [print(" ", k, rias(t)) for k, t in base.items()]
    print("a) riscrittura indipendente")
    for k, v in PER.items():
        x, y = indipendente(d, *v), base[k]; ug = len(x) == len(y) and (x.e.values == y.e.values).all() and (x.x.values == y.x.values).all(); print(" ", k, len(x), len(y), "identiche" if ug else "DIVERSE", "scarto max", np.abs(x.r.values - y.r.values).max() if ug else sorted(set(x.e) ^ set(y.e))[:8])
    print("b) vicine a un passo")
    with ThreadPoolExecutor(4) as ex:
        for k, v in PER.items():
            R = run.tutto(D, *v, ex); f = (0, RG, *CF); print(" ", k); tt = []
            for ax, (nm, lab) in enumerate((("timeframe", run.TFS), ("range", rs.RANGE), ("ingresso", rs.SETUP), ("filtro", rs.FILTRO), ("uscita", rs.USCITA), ("stop", ["strutt.", "doppio"]), ("lato", rs.LATO))):
                z = []
                for s in range(R.shape[ax]):
                    if s == f[ax]: continue
                    o = R[tuple(s if q == ax else f[q] for q in range(7))]
                    if o[0] >= 10: z.append((lab[s], int(o[0]), round(o[1] * 100), round((o[2] - 1) * 100), round(o[3] * 100))); tt.append(o[2] > 1)
                print("    ", nm, "(op, vinte%, utile%, calo%)", z)
            print("     quota in utile", round(np.mean(tt), 2), "su", len(tt))
    print("c) inizio settimana spostato di 1..6 giorni")
    for g in range(1, 7):
        E = rs.Dati(d); E.wk = ((E.idx - pd.Timestamp("2017-09-25") - pd.Timedelta(days=g)).days.values // 7).astype(np.int32); print("  +", g, " | ".join(rias(E.una(TFn, RG, CF, *v)) for v in PER.values()))
    print("d) costi e ritardi")
    for m in (2, 3): print("  costi x", m, " | ".join(rias(t.assign(r=t.r - .0014 * (m - 1), mae=t.mae - .0014 * (m - 1))) for t in base.values()))
    for q in (1, 2, 4):
        r = []
        for k, t in base.items():
            e1 = D.pos(PER[k][1]); T = []
            for x in t.itertuples():      # stesso stop e stesso obiettivo in prezzo, ingresso q quarti d'ora dopo
                p0 = D.O[x.e]; S, G = p0 * (1 - x.lato * x.sd), p0 * (1 + x.lato * x.tp); e = x.e + q
                if x.x < e or e >= e1: continue
                p = D.O[e]; ds, dt = (p - S) * x.lato / p, (G - p) * x.lato / p
                if ds <= 0 or dt <= 0: continue
                rn = run.LIBERO(e1, *map(rs.P, (D.O, D.H, D.L, D.C, D.cl, D.cs)), 14 * 96, int(e), int(x.lato), ct.c_double(ds), ct.c_double(dt), 4, ct.c_double(1.)) if dt >= .007 and ds >= .005 else np.nan
                if rn == rn: T.append(dict(r=rn, sd=ds, mae=min(rn, 0)))
            r.append(rias(pd.DataFrame(T)))
        print("  ritardo", q * 15, "min", " | ".join(r))
    print("f) senza le 5 migliori"); [print(" ", k, rias(t.drop(t.r.nlargest(5).index))) for k, t in base.items()]
    t = pd.concat(base.values(), ignore_index=True); print("g) rischio per operazione, 2018-26"); gn = np.random.default_rng(5); n = len(t); anni = 8.98
    for ri in (.01, .02, .03, .05):
        c = rs.conto(t, ri); v = c["espos"] * t.r.values; pe = []
        for _ in range(5000):
            i = (gn.integers(0, n, n // 5 + 1)[:, None] + np.arange(5)).ravel()[:n] % n; e = np.r_[1, np.cumprod(1 + v[i])]; pe.append((1 - e / np.maximum.accumulate(e)).max())
        print(f"  rischio {ri:.0%}: fine {c['fine']:.0f} annuo {((c['fine']/1e4)**(1/anni)-1)*100:.1f}% calo {c['dd']*100:.1f}% calo 95° {np.quantile(pe,.95)*100:.1f}% esposizione media {c['espos'].mean()*100:.0f}%")
    q = rs.conto(t); v = pd.Series(q["espos"] * t.r.values); print("anni", {int(y): round(((1 + v[g]).prod() - 1) * 100, 1) for y, g in t.groupby(t.ingresso.dt.year).groups.items()})
    for nm, g in (("long", t[t.lato > 0]), ("short", t[t.lato < 0])): print(" ", nm, rias(g))
    print("  durata mediana ore", ((t.x - t.e + 1) / 4).median(), "stop medio %", round(t.sd.mean() * 100, 2), "obiettivo medio %", round(t.tp.mean() * 100, 2)); t.to_csv("operazioni.csv", index=False)
