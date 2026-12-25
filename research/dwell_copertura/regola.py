"""«Quando tocca un livello entra long o short»: la regola secca e quella col filtro, con e senza copertura. S 1,5%."""
import h, m
B = m.Min("BTC"); E = m.Min("ETH")
for t in (0, 2):
    for no, f, c in (("ogni tocco, livelli di oggi", 0, 0), ("ogni ritorno su livello in memoria", 1, 0), ("tocco dopo corsa 3% e contro VWAP", 0, 3)):
        print("\n==", no, "| obiettivo", h.TT[t])
        for mo in range(5):
            v = (mo, 1, t, f, c, 2); a, b, d, e = (h.conto(h.opera(X, v, i, j), n, 2) for X, i, j, n in ((B, 2018, 2026, 9), (B, 2018, 2022, 5), (B, 2023, 2026, 4), (E, 2018, 2026, 9))); g = h.opera(B, v)["r"]
            print(f"{h.MODI[mo]:34s}", m.st(a), "|", round(b["fine"]), "/", round(d["fine"]), "| ETH", round(e["fine"]), f"| media sul margine 10x {g.mean()*1000:+.2f}%")
