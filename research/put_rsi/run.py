"""Esiti di ogni giorno per ogni variante (cache), poi conti, caso, verdetti."""
import pickle, sys, numpy as np, pandas as pd, pr
from concurrent.futures import ProcessPoolExecutor
VAR = {"P": {}, "S": dict(prot=.10), "L": None, "3%": dict(ob=.03), "7%": dict(ob=.07), "a scadenza": dict(uscita=None), "stop 2x": dict(stop=2.0), "stop 3x": dict(stop=3.0), "7 giorni": dict(giorni=7), "costi zero": dict(cs=0.0, cf=0.0)}
D = pr.prezzi(); IX = pd.date_range("2018-01-01", pr.FINE); SG = pr.segnali(D)
def uno(a):
    k, y = a; I = [g for g in IX if (g.year * 2 + (g.month > 6)) == y]; return k, {g: (pr.spot(g, D) if k == "L" else pr.put(g, D, **VAR[k])) for g in I}
def tutto():
    f = pr.Q / "cache.pkl"
    if not f.exists():
        pr.superficie(); T = {k: {} for k in VAR}
        with ProcessPoolExecutor(4) as ex:
            for k, o in ex.map(uno, [(k, y) for k in VAR for y in range(4036, 4054)]): T[k].update(o)
        pickle.dump(T, open(f, "wb"))
    return pickle.load(open(f, "rb"))
def giorni(nome):
    base = SG.rosso & (SG.rsi < 50); s = {"T": base & SG.sopra, "sempre": SG.rsi > -1, "verdi": ~SG.rosso & (SG.rsi >= 50), "RSI<30": SG.rosso & (SG.rsi < 30)}.get(nome, base); return set(SG.index[s]) & set(IX)
def caso(T, si, base, n=2000, seme=0):
    """Conti a caso: ogni giorno possibile si entra con la frequenza del segnale."""
    g = np.random.default_rng(seme); B = [x for x in IX if x in base and T.get(x)]; q = len([x for x in B if x in si]) / len(B); r = np.array([T[x]["r"] for x in B]); p = np.array([x.value // 86400 // 10**9 for x in B]); u = np.array([max(T[x]["fine"], x + pr.G).value // 86400 // 10**9 for x in B]); nx = np.searchsorted(p, u); R = np.empty(n); W = np.empty(n)
    for k in range(n):
        o = g.random(len(B)) < q; i, L, w, c = 0, 1.0, 0, 0; z = np.flatnonzero(o)
        while True:
            j = np.searchsorted(z, i)
            if j == len(z): break
            a = z[j]; L *= 1 + r[a]; w += r[a] > 0; c += 1; i = nx[a]
        R[k], W[k] = L, w / max(c, 1)
    return R, W, q
fm = lambda m: f"{m['n']:4d} op {100*m['vinte']:3.0f}% vinte | {m['fine']:8.0f} $ {100*m['anno']:+6.1f}%/anno calo {100*m['dd']:5.1f}% | media {100*m['med']:+.2f}% (vince {100*m['mv']:+.1f} perde {100*m['mp']:+.1f} peggio {100*m['peggio']:+.1f}) durata {m['gg']:.0f} g"
if __name__ == "__main__":
    T = tutto()
    if len(sys.argv) > 1: sys.exit()
    P3 = (("2018-20", "2018-01-01", "2020-12-31"), ("2021-23", "2021-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-12-24")); pv = {}
    for nome, k in (("P", "P"), ("T", "P"), ("S", "S"), ("L", "L")):
        si = giorni(nome); e, op = pr.conto(T[k], si, IX); m = pr.misure(e, op); print(f"\n{nome}: {fm(m)}")
        for a, x, y in P3: j = pd.date_range(x, y); z = pr.misure(*pr.conto(T[k], si, j)); print("   ", a, fm(z))
        print("    anni", {int(y): round(100 * (v.iloc[-1] / b - 1), 1) for (y, v), b in zip(e.groupby(e.index.year), [60000.0, *e.groupby(e.index.year).last().iloc[:-1]])}, "| uscite", pd.Series([o["perche"] for o in op]).value_counts().to_dict())
        base = set(SG.index[SG.sopra]) if nome == "T" else set(IX); R, W, q = caso(T[k], si, base); pv[nome] = (1 + (R >= m["fine"] / 6e4).sum()) / 2001; print(f"    a caso: mediana {6e4*np.median(R):.0f} $ vinte {100*np.median(W):.0f}% | p {pv[nome]:.3f} (frequenza {q:.2f})")
        for f in np.arange(1, .02, -.01):
            z = pr.misure(*pr.conto(T[k], si, IX, f))
            if z["dd"] <= .10: print(f"    calo entro 10%: quota {f:.2f} → {z['fine']:.0f} $ {100*z['anno']:+.1f}%/anno calo {100*z['dd']:.1f}%"); break
    o = sorted(pv, key=pv.get); c = 0
    for i, k in enumerate(o): c = max(c, min(1, pv[k] * (4 - i))); print("Holm", k, round(c, 3))
    print("\nDescrittive (segnale P)")
    for k in ("3%", "7%", "a scadenza", "stop 2x", "stop 3x", "7 giorni", "costi zero"): print(f"  {k:11s}", fm(pr.misure(*pr.conto(T[k], giorni("P"), IX))))
    for k in ("sempre", "verdi", "RSI<30"): print(f"  {k:11s}", fm(pr.misure(*pr.conto(T["P"], giorni(k), IX))))
    si = giorni("verdi"); m = pr.misure(*pr.conto(T["P"], si, IX)); R, W, q = caso(T["P"], si, set(IX)); print(f"  verdi contro giorni a caso: mediana {6e4*np.median(R):.0f} p {(1 + (R >= m['fine'] / 6e4).sum()) / 2001:.3f}; per periodo", [round(pr.misure(*pr.conto(T["P"], si, pd.date_range(x, y)))["fine"]) for _, x, y in P3])
    e, op = pr.conto(T["P"], giorni("P"), IX); ch = [o for o in op if o["perche"] != "aperta"]; print("  chiuse entro 7 giorni", round(100 * np.mean([(o["fine"] - o["g"]).days <= 7 for o in ch])), "%, premio medio", round(100 * np.mean([o["premio"] for o in ch]), 2), "%; peggiori", [(o["g"].strftime("%d/%m/%y"), round(o["S"]), round(o["k"]), round(100 * o["r"], 1)) for o in sorted(ch, key=lambda o: o["r"])[:5]])
    for f in (2, 3, 4): print("  leva", f, round(pr.misure(*pr.conto(T["P"], giorni("P"), IX, f))["fine"]), "minimo", round(pr.conto(T["P"], giorni("P"), IX, f)[0].min()))
    b = 6e4 * D.p12[IX] / D.p12[IX[0]]; print("  comprare e tenere BTC", round(b.iloc[-1]), f"{100*((b.iloc[-1]/6e4)**(1/8.98)-1):+.1f}%/anno calo {100*(1-b/b.cummax()).max():.1f}%")
    ok = [x for x in T["P"].values() if x]; print("  tutti i giorni possibili:", len(ok), "premio medio", round(100 * np.mean([x["premio"] for x in ok]), 2), "% senza prezzo", sum(x is None for x in T["P"].values()))
