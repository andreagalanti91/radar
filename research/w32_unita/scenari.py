"""Descrittivo: tutte le 23+ opzioni dal 2018, serie nera, pareggio e scenario sfavorevole a 5 anni; Scanner ricostruito e dal vivo."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; out = []
def p(*a): s = " ".join(map(str, a)); out.append(s); print(s)
v = pd.read_csv(H.parent / "opzioni_studio/b0r_prezzi_veri.csv"); m = v["mult_veri"].to_numpy()[:-1]; m = np.append(m, 9819.56 / 1480.94)
u = m - 1; p(f"Opzioni dal 2018 con prezzi di scambio veri: {len(m)}, in guadagno {(u > 0).sum()} ({100 * (u > 0).mean():.0f}%), utile medio {100 * u.mean():+.0f}% del premio, mediano {100 * np.median(u):+.0f}%, premi persi più di metà {(u < -.5).sum()}")
rng = np.random.default_rng(1)
for nome, x in (("come in passato", u), ("vincite dimezzate", np.where(u > 0, u / 2, u)), ("vincite dimezzate e metà delle vincenti trasformata in premio perso", None)):
    f = []
    for _ in range(5000):
        y = rng.choice(u if x is None else x, 12)                       # 12 segnali ≈ 5 anni
        if x is None: y = np.where((y > 0) & (rng.random(12) < .5), -1, np.where(y > 0, y / 2, y))
        f.append(np.prod(1 + .05 * y) - 1)
    p(f"  {nome}: contributo sul conto BTC in 12 operazioni, mediana {100 * np.median(f):+.0f}%, caso cattivo (5%) {100 * np.quantile(f, .05):+.0f}%, probabilità di perdere {100 * np.mean(np.array(f) < 0):.0f}%")
p(f"  6 premi persi di fila: {100 * (.95 ** 6 - 1):+.0f}% del conto BTC, {50 * (.95 ** 6 - 1):+.0f}% del totale")
d = json.loads((H.parents[1] / "data/scanner_segnali.json").read_text()); o = d["ricostruito"]["operazioni"]
for l in ("long", "short"):
    r = np.array([x["rend"] for x in o if x["lato"] == l and not x.get("pre") and x.get("rend") is not None])
    p(f"Scanner ricostruito 11/2025–11/2026, {l}: {len(r)} operazioni, vinte {100 * (r > 0).mean():.0f}%, media {r.mean():+.2f}, mediana {np.median(r):+.2f}")
p("  totale:", d["ricostruito"]["totale"])
a = pd.read_csv(H / "operazioni_alt.csv")
for k, g in a.groupby("var"): p(k, "monete più frequenti", g["moneta"].value_counts().head(5).to_dict(), "| 2 migliori", g.nlargest(2, "pnl")[["moneta", "lato", "entra", "pnl"]].values.tolist())
(H / "scenari.txt").write_text("\n".join(out) + "\n")
