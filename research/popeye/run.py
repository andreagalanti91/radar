"""Test della Strategia Popeye (PREREG.md). Uso: python3 research/popeye/run.py <cartella con BTC.pkl …> · scrive risultati.json, operazioni.csv e out.txt"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
QUI = Path(__file__).resolve().parent; sys.path.insert(0, str(QUI.parents[1]))
from radar import popeye_motore as M
C = Path(sys.argv[1]) if len(sys.argv) > 1 else None
INIZIO, TAGLIO, K = pd.Timestamp("2018-01-01"), pd.Timestamp("2025-01-01"), 1000
VICINI = {"tocco 0,25": dict(TOCCO=.25), "tocco 0,75": dict(TOCCO=.75), "rapporto 2": dict(RR_MIN=2.0), "rapporto 4": dict(RR_MIN=4.0), "costi doppi": dict(COSTO=.0014, FUND=.0006)}


def primo(m):
    """Indice della prima colonna vera per riga; larghezza se nessuna."""
    return np.where(m.any(1), m.argmax(1), m.shape[1])


def placebo(S, x, trend, rng):
    """K ingressi a mercato casuali con le stesse distanze (in quota del prezzo) dell'operazione x: R netti, stesse regole di M.passo."""
    n, p = M.MAX_BARRE * S.f, x["prezzo"]; ap = abs(p); ds, dm, db, da = (x["stop0"] - p) / ap, (p - x["meta"]) / ap, (p - x["basso"]) / ap, (x["alto"] - p) / ap
    i0 = S.t15.searchsorted(x["ingresso"]); g = 180 * 96; a, b = max(200 * 96 if trend else 0, i0 - g), min(len(S.c) - n - 1, i0 + g)
    if b <= a: a = max(0, b - 2 * g)
    i = rng.integers(a, b, K * (6 if trend else 1))
    if trend:
        ok = S._fav[i // 96]; i = i[ok][:K]
        if len(i) < K: i = rng.choice(i if len(i) else np.array([i0]), K)
    J = i[:, None] + np.arange(n); O, H, L, Cl = S.o[i], S.h[J], S.l[J], S.c[J]; aO = np.abs(O); st, me, bs, al = O + ds * aO, O - dm * aO, O - db * aO, O + da * aO
    tf = ((J + 1) % S.f == 0) & (Cl > al[:, None]); s0, iv = primo(H >= st[:, None]), primo(tf); L1 = L.copy(); L1[:, 0] = np.inf
    b2 = primo(L1 < bs[:, None]); r = np.arange(K); fine = np.full(K, n - 1); u = np.empty(K); lord = np.zeros(K); q = np.ones(K); sx = s0.copy(); inizio = np.zeros(K, int)
    if x["parziale"]:
        t1 = primo(L1 < me[:, None]); pz = (t1 < s0) & (t1 <= iv) & (t1 < n); lord[pz] = .5 * (O - me)[pz]; q[pz] = .5
        H2 = np.where(np.arange(n)[None] > t1[:, None], H, -np.inf); sx = np.where(pz, primo(H2 >= O[:, None]), s0); inizio = np.where(pz, t1, 0)
    stp = np.where(q < 1, O, st); e = np.minimum(np.minimum(sx, b2), np.minimum(iv, n - 1)); u = np.where(sx == e, stp, np.where(b2 == e, bs, Cl[r, e]))
    cost = M.COSTO * (aO + q * np.abs(u) + (1 - q) * np.abs(me)) + (M.FUND * aO * (e / 96) if S.s > 0 else 0)
    return (lord + q * (O - u) - cost) / (st - O)


def asset(a):
    sym, conf, con_placebo = a
    for k, v in conf.items(): setattr(M, k, v)
    d = M.griglia(pd.read_pickle(C / f"{sym}.pkl")); g = d.close.resample("1D").last(); out = []
    for ore in (4, 1):
        S = [M.Serie(d, s, ore, g) for s in (-1, 1)]; gg = d.index[::96]
        for z in S: z._fav = np.array([z.a_favore(t) for t in gg])
        for v in M.VARIANTI:
            rng = np.random.default_rng([20261229, ore, len(v) + int(v[1]), sum(map(ord, sym))])
            for x in M.simula(S, v):
                if x["stato"] != "chiusa" or x["ingresso"] < INIZIO: continue
                y = {k: x[k] for k in ("var", "ingresso", "uscita", "motivo", "r_lordo", "r", "rr")}; s = x["lato"]
                y.update(asset=sym, ore=ore, lato="long" if s > 0 else "short", prezzo=abs(x["prezzo"]), stop=abs(x["stop0"]), esce=abs(x["prezzo_uscita"]))
                if con_placebo: y["pl"] = placebo(S[0] if s < 0 else S[1], x, M.VARIANTI[v].get("trend", False), rng)
                out.append(y)
    return out


def misura(d, pl=True):
    if not len(d): return dict(n=0)
    d = d.sort_values("uscita"); r = d.r.values; e = np.cumprod(1 + .01 * r); picco = np.maximum.accumulate(np.r_[1, e])[1:]; ut, pe = r[r > 0].sum(), -r[r < 0].sum()
    m = dict(n=len(r), vinte=round((r > 0).mean() * 100, 1), r_medio=round(r.mean(), 3), r_tot=round(r.sum(), 1), pf=round(ut / pe, 2) if pe else None, t=round(r.mean() / r.std(ddof=1) * len(r) ** .5, 2) if len(r) > 2 else None,
             conto=round(10000 * e[-1]), calo=round((1 - e / picco).max() * 100, 1), senza3=round(np.sort(r)[:-3].sum(), 1), vincita=round(r[r > 0].mean(), 2) if (r > 0).any() else None, perdita=round(r[r < 0].mean(), 2) if (r < 0).any() else None)
    if pl and "pl" in d: P = np.mean(np.stack(d.pl.values), 0); m.update(placebo=round(P.mean(), 3), p=round((1 + (P >= r.mean()).sum()) / (K + 1), 4))
    return {k: v.item() if isinstance(v, np.generic) else v for k, v in m.items()}


def holm(p):
    o = sorted(p, key=p.get); out, m = {}, 0
    for i, k in enumerate(o): m = max(m, min(1, p[k] * (len(o) - i))); out[k] = round(m, 4)
    return out


def principale():
    with ProcessPoolExecutor(4) as ex:
        base = pd.DataFrame(sum(ex.map(asset, [(s, {}, True) for s in ("BTC", "ETH")]), []))
        alt = pd.DataFrame(sum(ex.map(asset, [(s, {}, False) for s in ("SOL", "BNB", "XRP", "LINK", "DOGE", "ADA")]), []))
    vic = {}
    for k, c in VICINI.items():
        with ProcessPoolExecutor(2) as ex: vic[k] = pd.DataFrame(sum(ex.map(asset, [(s, c, False) for s in ("BTC", "ETH")]), []))
    R = {}; sv, pr = base.ingresso < TAGLIO, base.ingresso >= TAGLIO
    for v in M.VARIANTI:
        q = base["var"] == v; b = base[q]
        R[v] = dict(sviluppo=misura(base[q & sv]), prova=misura(base[q & pr]), dal2021=misura(b[b.ingresso >= "2021-01-01"]), tutto=misura(b), h4=misura(b[b.ore == 4]), h1=misura(b[b.ore == 1]), short=misura(b[b.lato == "short"]), long=misura(b[b.lato == "long"]),
                    BTC=misura(b[b.asset == "BTC"]), ETH=misura(b[b.asset == "ETH"]), anni={int(y): misura(z, False) for y, z in b.groupby(b.ingresso.dt.year)}, altre=misura(alt[alt["var"] == v]),
                    vicini={k: {p: misura(x[(x["var"] == v) & m]) for p, m in (("sviluppo", x.ingresso < TAGLIO), ("prova", x.ingresso >= TAGLIO))} for k, x in vic.items()}, motivi=b.motivo.value_counts().to_dict())
    H = holm({v: R[v]["sviluppo"]["p"] for v in R})
    for v, x in R.items():
        s, p = x["sviluppo"], x["prova"]; x["holm"] = H[v]
        regge = s["r_medio"] > 0 and H[v] < .05 and p["r_medio"] > 0 and (p["pf"] or 9) >= 1.2 and p["n"] >= 20 and x["h4"]["r_medio"] > 0 and x["h1"]["r_medio"] > 0 and x["tutto"]["senza3"] > 0
        x["verdetto"] = "regge" if regge else "resta ipotesi" if s["r_medio"] > 0 and p["r_medio"] > 0 else "respinta"
    f = R["V5"]; alt_v = sorted((v for v in R if v != "V5"), key=lambda v: -R[v]["sviluppo"]["t"]); c = alt_v[0]
    ok = all(R[c][k]["r_medio"] > max(0, f[k]["r_medio"]) for k in ("sviluppo", "prova")); fuori = dict(varianti=R, migliorata=c if ok else None, candidata=c, dati="2018-01 → 2026-11")
    (QUI / "risultati.json").write_text(json.dumps(fuori, ensure_ascii=False, indent=1)); base.drop(columns="pl").sort_values(["var", "ingresso"]).to_csv(QUI / "operazioni.csv", index=False, float_format="%.6g")
    L = []
    for v, x in R.items():
        L.append(f"== {v} · {x['verdetto']} · Holm {x['holm']}")
        for k in ("sviluppo", "prova", "dal2021", "tutto", "h4", "h1", "short", "long", "BTC", "ETH", "altre"): L.append(f"  {k:9} {x[k]}")
        L += ["  anni      " + " · ".join(f"{y}: {z['r_tot']:+} ({z['n']})" for y, z in x["anni"].items()), "  vicini    " + " · ".join(f"{k}: {z['sviluppo'].get('r_medio')}/{z['prova'].get('r_medio')}" for k, z in x["vicini"].items()), f"  motivi    {x['motivi']}"]
    L.append(f"candidata {c}, migliorata: {fuori['migliorata']}"); (QUI / "out.txt").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__": principale()
