import s, numpy as np, q; from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
def altra(a): z = q.Mon(a); return a, {p: s.conto(s.opera(z, s.tocchi(z), p)) for p in PI}
PI = []
def r(c): return f"{c['fine']:6.0f} calo {c['dd']*100:4.1f}% n {c['n']} vinte {c['vinte']*100:.0f}% PF {c['pf']:.2f}"
if __name__ == "__main__":
    z = q.Mon("BTC"); X = s.tocchi(z); T = {p: s.opera(z, X, p) for p in s.PIANI}; A = {p: s.conto(t, 2018, 2022) for p, t in T.items()}; B = {p: s.conto(t, 2023, 2026) for p, t in T.items()}; F = {p: s.conto(t) for p, t in T.items()}
    for i, (n, D) in enumerate((("ingresso", s.ING), ("stop", s.SL), ("obiettivo", s.OB), ("gestione", s.GES))):
        print("##", n)
        for x in D: g = lambda C, k: np.median([C[p][k] for p in s.PIANI if p[i] == x]); print(f"  {str(x):34s} mediana 2018-22 {g(A,'fine'):6.0f} | 2023-26 {g(B,'fine'):6.0f} | 2018-26 {g(F,'fine'):6.0f} calo {g(F,'dd')*100:.1f}% vinte {g(F,'vinte')*100:.0f}%")
    P = s.scegli({p: c["fine"] for p, c in A.items()}); on = ("unico", .015, 0, 0); ut = ("3 ordini fino a 0,8%",) + P[1:]; print("\nSCELTO", P); print("in utile 2018-26:", sum(c["fine"] > 6e4 for c in F.values()), "nei due periodi:", sum(A[p]["fine"] > 6e4 and B[p]["fine"] > 6e4 for p in s.PIANI), "su", len(s.PIANI))
    for n, p in (("scelto", P), ("online", on), ("scaletta utente", ut)): print(f"{n:16s} {p}\n   2018-22 {r(A[p])}\n   2023-26 {r(B[p])}\n   2018-26 {r(F[p])}")
    def caso(k): x = s.tocchi(z, 1000 + k); return [s.conto(s.opera(z, x, p), 2023, 2026)["fine"] for p in (P, ut, on)]
    with ThreadPoolExecutor(4) as ex: R = np.array(list(ex.map(caso, range(200))))
    print("livelli a caso 2023-26: p scelto", (1 + (R[:, 0] >= B[P]["fine"]).sum()) / 201, "scaletta utente", (1 + (R[:, 1] >= B[ut]["fine"]).sum()) / 201, "online", (1 + (R[:, 2] >= B[on]["fine"]).sum()) / 201, "mediane", np.median(R, 0).round())
    PI[:] = [P, ut, on]
    with ProcessPoolExecutor(3) as ex:
        for a, c in ex.map(altra, q.MON[1:]): print(a, " | ".join(f"{n} {c[p]['fine']:.0f} ({c[p]['dd']*100:.0f}%)" for n, p in (("scelto", P), ("utente", ut), ("online", on))))
    print("migliori a posteriori:"); [print("  ", p, r(F[p]), "|", round(A[p]["fine"]), round(B[p]["fine"])) for p in sorted(s.PIANI, key=lambda p: -F[p]["fine"])[:6]]
    for n, fo in (("FORTI", True), ("DEBOLI", False)):                                 # descrittivo: escursioni dopo ogni tocco, 3 giorni
        x = s.tocchi(z, None, fo); ol, W_, tot = [], {}, 0
        for e, d, l, p0, tl in x:
            e = int(e); y = slice(e, min(e + 4320, z.n)); con = ((z.L if d > 0 else z.H)[y] / l - 1) * -d; fav = ((z.H if d > 0 else z.L)[y] / l - 1) * d; i1 = np.argmax(fav[1:] >= .01) + 1 if (fav[1:] >= .01).any() else len(fav); ol.append(max(0, con[:i1].max()) if i1 < len(fav) else 9)
            for st in s.SL:
                k = np.argmax(con >= st) if (con >= st).any() else 1 << 30
                for ob in (.01, .015, .02, .03): j = np.argmax(fav[1:] >= ob) + 1 if (fav[1:] >= ob).any() else 1 << 30; W_[st, ob] = W_.get((st, ob), 0) + (j < k)
        ol = np.array(ol); N = len(x); print(f"\n{n}: {N} tocchi. Prima di fare +1% va oltre il livello di al massimo:", {f"{u*100:.1f}%": f"{100*(ol<=u).mean():.0f}%" for u in (0, .002, .004, .008, .012, .015, .02, .025, .03)}, f"mai +1% in 3 giorni {100*(ol==9).mean():.0f}%")
        for st in s.SL: print(f"   stop {st*100}%:", " ".join(f"+{ob*100}% {100*W_[st,ob]/N:.0f}% (pari a {100*(st+.0009)/(st+ob):.0f}%)" for ob in (.01, .015, .02, .03)))
        for t_ in ([("tutti", s.opera(z, x, P)), ("utente", s.opera(z, x, ut)), ("online", s.opera(z, x, on))]): print("   conto", t_[0], r(s.conto(t_[1])))
