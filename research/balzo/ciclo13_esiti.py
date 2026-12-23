"""Tabelle del ciclo 13."""
import numpy as np, pandas as pd
RG = np.random.default_rng(13)


def ic(x, f, n=3000):
    """Intervallo al 95% ricampionando le settimane. f riceve la matrice delle somme per settimana."""
    G = x.to_numpy(float); k = RG.integers(0, len(G), (n, len(G))); return np.percentile(f(G[k].sum(1)), [2.5, 97.5])


def stampa(E, I, F):
    a = E.groupby(["g", "tetto", "nome"]).agg(avvisi=("vero", "size"), veri=("vero", lambda x: 100 * x.mean()), prosegue=("e", lambda x: 100 * (x > 0).mean()), torna=("e", lambda x: 100 * (x < 0).mean()), r4_pc=("r4pc", "mean")); b = I.groupby(["g", "tetto", "nome"])[["mesi", "balzi", "visti"]].sum(); a["al_mese"] = a.avvisi / b.mesi; a["visti"] = 100 * b.visti / b.balzi; print("\n13a\n", a.round(2).to_string())
    for g in ("nuove", "vecchie"):
        for te in (2, 1, .5):
            x = E[(E.g == g) & (E.tetto == te)].assign(w=lambda q: q.t.dt.to_period("W")); y = x.pivot_table(index="w", columns="nome", values="vero", aggfunc=["sum", "count"]).fillna(0); c = y[[("sum", "N"), ("count", "N"), ("sum", "P"), ("count", "P")]]; f = lambda s: 100 * (s[:, 0] / s[:, 1] - s[:, 2] / s[:, 3]); print(f"{g} {te}/mese: veri N − P = {f(c.sum().to_numpy()[None])[0]:+.1f} punti {ic(c, f).round(1)}")
    for te in (2, .5):
        x = E[(E.nome == "P") & (E.tetto == te)]; print(f"\nper numero di confluenze, avvisi P a {te}/mese\n", x.groupby(["g", "N"]).agg(n=("vero", "size"), veri=("vero", lambda q: 100 * q.mean()), prosegue=("e", lambda q: 100 * (q > 0).mean()), torna=("e", lambda q: 100 * (q < 0).mean()), r4_pc=("r4pc", "mean")).round(2).to_string())
    print("\n13b prezzo fermo")
    for (g, k), x in F.groupby(["g", "k"]):
        w = x.assign(w=x.t.dt.to_period("W")).groupby("w").agg(b=("balzo", "sum"), a=("atteso", "sum")); r = x.balzo.sum() / x.atteso.sum(); i = ic(w, lambda s: s[:, 0] / s[:, 1]) if len(w) > 5 else [0, 0]; print(f"{g} almeno {k}: {len(x)} casi, balzo {100*x.balzo.mean():.1f}% contro {100*x.atteso.mean():.1f}% = {r:.2f} volte [{i[0]:.2f}, {i[1]:.2f}]")
    print("\nmessaggi al giorno, tutte le monete, raggruppando per verso entro 30 minuti")
    for (te, no), x in E.groupby(["tetto", "nome"]):
        n = 0; t1 = pd.Timestamp("2025-12-22")
        for d, y in x[x.t >= t1].groupby("d"): s = np.sort(y.t.to_numpy()); u = None; n += sum(1 for v in s if (u is None or v - u > np.timedelta64(30, "m")) and (u := v) is not None)
        print(te, no, "avvisi", round((x.t >= t1).sum() / 365, 2), "messaggi", round(n / 365, 2))
