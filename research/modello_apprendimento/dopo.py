"""modello_apprendimento · controlli DOPO i risultati (descrittivi). → dopo.txt, quanto_serve.csv"""
import numpy as np, pandas as pd
from multiprocessing import Pool
import ml as M, run as R
from run import p, QUI


def finto(a):
    """Strategia buona in ULTIMA posizione: con pesi pari argmax non la favorisce più. L2 dà pesi pari: conta se è fra le tre scelte."""
    s, sh = a; rg = np.random.default_rng(s); T = 522; v = rg.uniform(.02, .06, 22); X = rg.standard_t(4, (T, 22)) / 2 ** .5 * v; X[:, -1] += sh / 52 ** .5 * v[-1]; c = np.sign(rg.normal(size=(T, 2))); g = [51 + 1, 103, 155, 259, 519]
    W = [M.l1(X), M.l2(X), M.l3(X), M.l4(X, c)]; return [[bool(w[t, -1] > 0) if i == 1 else bool(w[t].argmax() == 21 and w[t, -1] > w[t, :-1].max() - 1e-9 and w[t, -1] > 1 / 22 + 1e-6) for t in g] for i, w in enumerate(W)]


if __name__ == "__main__":
    G, ctx, _ = R.gruppi(); f = lambda x: f"{x['finale']} $ CAGR {x['cagr']}% calo {x['dd']}% Sharpe {x['sharpe']}"  # noqa: E731
    with Pool(4) as po:
        for sh in (1.3, 2.0):
            F = np.array(po.map(finto, [(s, sh) for s in range(600)], chunksize=20)).mean(0); q = pd.DataFrame(F, ["L1 prima", "L2 fra le tre", "L3 prima", "L4 prima"], ["1 anno", "2 anni", "3 anni", "5 anni", "10 anni"]); p(f"Strategia buona con Sharpe {sh} fra 22, % di casi in cui è riconosciuta\n" + (100 * q).round().astype(int).to_string())
            if sh == 1.3: q.to_csv(QUI / "quanto_serve.csv")
    p("anni di risultati per distinguere da zero (5% a una coda, potenza 80%)", {s: round((1.645 + .842) ** 2 / s ** 2, 1) for s in (.5, .8, 1.0, 1.3, 2.0)})
    D, da = G["G2"]; k = D.index >= da; g = lambda C: M.num(pd.Series(M.conto(D[C].to_numpy(), M.uguali(D[C].to_numpy())), D.index)[k])  # noqa: E731
    al = [c for c in D if c.startswith("alt50")]; nostre = ["W3.2 BTC", "W3.2 ETH", "Solo opzioni"]; sb = ["C1", "C2", "C3", "C4"]
    for n, C in (("archivio intero", list(D)), ("senza W3.2, opzioni e sblocchi", [c for c in D if c not in nostre + sb]), ("solo le 11 di alt50", al), ("W3.2 BTC + ETH", nostre[:2]), ("W3.2 + sblocchi C2", nostre[:2] + ["C2"]), ("W3.2 + C2 + A1", nostre[:2] + ["C2", "A1"]), ("W3.2 + solo opzioni + C2 + A1", nostre + ["C2", "A1"])): p(f"  parti uguali · {n:<34}", len(C), f(g(C)))
    c = D[k].corr().to_numpy(); p("correlazione media fra le strategie dell'archivio", round(float(c[np.triu_indices(len(c), 1)].mean()), 2))
    for h, (D, da) in G.items():  # il passato di una strategia dice qualcosa del suo futuro?
        X = D[D.index >= "2020-06-01"]; Z = X / X.std(); rr = []
        for t in range(52, len(Z) - 52, 26): rr.append(Z.iloc[t - 52:t].mean().rank().corr(Z.iloc[t:t + 52].mean().rank()))
        p(f"{h}: classifica di un anno contro classifica dell'anno dopo, correlazione media {np.nanmean(rr):+.2f} (finestre {len(rr)}, positive {sum(x > 0 for x in rr)})", np.round(rr, 2).tolist())
    (QUI / "dopo.txt").write_text("\n".join(R.out) + "\n")
