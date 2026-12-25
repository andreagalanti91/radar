"""Il modo dell'utente: short al livello rivisto dopo giorni, altri short ai livelli sopra."""
import numpy as np, run, ds
D = ds.Dati("BTC")
for v in [(f0, g, o, "short", f) for f0 in ("ritorno7",) for g in ("uno", "due", "tre") for o in (0, 1, 2, 3) for f in (0, 1)]:
    t = D.opera(v); c = run.riga(D, v, "2018-01-01", "2027-01-01"); w = t[t[:, 3] > 0, 3].mean() * 100; l = t[t[:, 3] <= 0, 3].mean() * 100; print(ds.nome(v)[10:], run.st(c), f"| vincita media {w:.2f}% perdita media {l:.2f}% serve {-l/(w-l)*100:.0f}%")
