"""Quanto rende al mese «forte confermato» (2021-26 fuori campione) a rischi diversi, su BTC, tre monete e sei monete: conto unico, operazioni in ordine di uscita."""
import pickle, numpy as np, h
T = pickle.load(open("cache/T.pkl", "rb")); V = pickle.load(open("cache/VV.pkl", "rb")); MESI = 71.8; g = np.random.default_rng(0)
def ops(mon):
    O = []
    for a in mon: t = T[a]; f, _ = h.conto(t, h.forte(t) & (V[a] > 0)); O += [(t["o"][j, 1], t["o"][j, 0], t["o"][j, 2], t["y"][j], t["x"][j, 0]) for j in f]
    return np.array(sorted(O))
for n, mon in (("BTC", ["BTC"]), ("BTC ETH SOL", ["BTC", "ETH", "SOL"]), ("sei monete", list(T))):
    O = ops(mon); r = O[:, 1]; print(f"\n{n}: {len(r)} operazioni, {len(r)/6:.0f} l'anno, vinte {100*(r>0).mean():.0f}%, media {r.mean()/h.RU:+.3f}R"); m = (O[:, 0] // 43200).astype(int)
    for ris in (.005, .01, .02, .05):
        x = ris / h.RU * r; e = np.r_[1, np.cumprod(1 + x)]; dd = (1 - e / np.maximum.accumulate(e)).max(); mese = e[-1] ** (1 / MESI) - 1; B = np.array([(lambda k: (1 - k / np.maximum.accumulate(k)).max())(np.cumprod(1 + g.permutation(x))) for _ in range(2000)])
        print(f"  rischio {100*ris:.1f}%: conto x{e[-1]:.2f}, al mese {100*mese:+.2f}%, calo {100*dd:.0f}% (ordine a caso, 1 volta su 20 oltre {100*np.quantile(B,.95):.0f}%), capitale per 4.000 $ al mese {4000/mese:,.0f} $, leva per operazione {ris/h.RU:.1f}")
    print("  anni", [(int(y), round(100 * (np.prod(1 + .01 / h.RU * r[O[:, 3] == y]) - 1), 1)) for y in h.ANNI])
