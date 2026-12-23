"""Dati della sezione «Confronto strategie» (Altro): radar/confronto/confronto.json e radar/confronto/ops/<id>.json. Uso: LIBRO=<pkl> python sito.py"""
from dati import *
import json, re, shutil
D = RIC.parent / "radar" / "confronto"; shutil.rmtree(D / "ops", ignore_errors=True); (D / "ops").mkdir(parents=True)
PER = [("tutto", "Tutto il periodo", None)] + [(str(y), f"Dal {y}" if y < 2026 else "Solo 2026", f"{y}-01-01") for y in range(2022, 2027)]
fine = max(d["giorni"].index[-1] for d in S.values()); G = sorted(set(pd.date_range("2020-12-31", fine, freq="7D")) | {T(f"{y}-12-31") for y in range(2020, 2026)} | {fine}); q = lambda x, n: None if x is None or x != x else round(float(x), n)  # noqa: E731
def num(m): return None if m is None else [m["dal"].strftime("%Y-%m-%d"), m["al"].strftime("%Y-%m-%d"), q(m["fin"], 0), q(100 * m["anno"], 2), q(100 * m["calo"], 2), q(m["sharpe"], 2), m["n"], q(m["na"], 1), q(m["vinte"] and 100 * m["vinte"], 2) if m["vinte"] is not None else None, q(m["pf"], 2), q(100 * w32_uguale(m), 2) if w32_uguale(m) is not None else None]
dol = lambda t: re.sub(r"(\d[\d.]*) \$", r"$\1", t)  # noqa: E731  il sito scrive $10.000


out = []
for d in ORDINE:
    g = d["giorni"]; vig = g.index[0] - pd.Timedelta(days=1); c = [K0 if t == vig else float(g[t]) if t in g.index else None for t in G]
    if g.index[0] > G[0] + pd.Timedelta(days=1) and vig not in G: c[next(i for i, t in enumerate(G) if t > vig) - 1] = K0
    if g.index[-1] not in G: c[next(i for i, t in enumerate(G) if t > g.index[-1])] = float(g.iloc[-1])                  # ultimo valore sul primo punto dopo la fine
    y = g.groupby(g.index.year).last(); y = (y / y.shift(1).fillna(K0) - 1) * 100
    e = dict(id=d["id"], n=d["nome"], f=d["fam"], g=d["giud"], r=dol(d["regole"]), nt=dol(d["nota"]), pv=d["prova"], y={int(k): q(v, 1) for k, v in y.items()}, P={k: num(misure(d, a)) for k, _, a in PER}, c=[q(v, 0) for v in c]); o = d["ops"]
    if o is not None:
        mo, mt = sorted(o["Moneta"].unique()), sorted(o["Motivo uscita"].astype(str).unique()); ms = lambda t: None if pd.isna(t) else int(t.timestamp() // 60); s6 = lambda x: None if x is None or x != x else float(f"{float(x):.6g}")  # noqa: E731
        L = {"m": mo, "k": mt, "r": [[mo.index(a), str(b), ms(c1), ms(c2), s6(p1), s6(p2), q(i, 2), q(gg, 2), mt.index(str(w))] for a, b, c1, c2, p1, p2, i, gg, w in o.itertuples(index=False)]}
        (D / "ops" / f"{d['id']}.json").write_text(json.dumps(L, ensure_ascii=False, separators=(",", ":"))); e["o"] = len(o)
        if abs(d["costi"]) >= 1: e["x"] = q(d["costi"], 0)
    out.append(e)
(D / "confronto.json").write_text(json.dumps(dict(al="2026-12-23", G=[t.strftime("%Y-%m-%d") for t in G], per=[[a, b] for a, b, _ in PER], S=out), ensure_ascii=False, separators=(",", ":")))
