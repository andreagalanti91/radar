"""Scaglioni e copertura · ESECUZIONE. Parti indipendenti (ognuna circa un minuto), ognuna scrive in parti/:
  python sc_run.py identita | conti | prove E | prove U | prove B | prove A | opzioni | dca | unisci"""
from __future__ import annotations

import hashlib
import json
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
import sc_motore as M  # noqa: E402
import sc_stat as S  # noqa: E402
from sc_dati import CAP, HERE, OPZ, W, dvol, frames  # noqa: E402

PARTI = HERE / "parti"
PARTI.mkdir(exist_ok=True)
ANNI = range(2018, 2027)
righe: list[str] = []


def p(*a):
    s = " ".join(str(x) for x in a); righe.append(s); print(s, flush=True)


def salva(nome):
    (PARTI / f"{nome}.txt").write_text("\n".join(righe) + "\n")


class Mondo:
    """Conti di riferimento sui tre campioni: 18 = lungo dal 2018, 21 = tool dal 2021, op = dal 24/03/2021 (opzioni)."""
    def __init__(self):
        fl, ft = frames()
        self.c = {"18": (fl, "2018-01-01"), "21": (ft, "2021-01-01"), "op": (fl, OPZ)}
        self.w = {"18": W.weekly_bars(fl), "21": W.weekly_bars(ft)}
        self.w["op"] = self.w["18"]
        self.dv = dvol(fl.index)
        self.rif = {k: M.conto(f, {}, s, CAP, self.w[k]) for k, (f, s) in self.c.items()}
        self.btc = {}
        for k, (f, s) in self.c.items():
            t0 = f.index.searchsorted(pd.Timestamp(s))
            self.btc[k] = dict(e=f["close"].to_numpy(float)[t0:] / f["open"].iloc[t0], idx=f.index[t0:], trades=[], open=None, t0=t0,
                               tot=dict.fromkeys(self.rif["18"]["tot"], 0.0))

    def campioni(self, v):
        return ("op", "op") if v in M.CON_OPZ else ("18", "21")

    def gira(self, v, k, cfg=None, **kw):
        fam, _, c0 = M.VARIANTI[v]
        f, s = self.c[k]
        if fam == "A":
            return M.possesso(f, self.rif[k], cfg or c0, s, self.dv if k != "21" else None, **kw)
        return M.conto(f, cfg or c0, s, CAP, self.w[k], self.dv if k != "21" else None)

    def riferimento(self, v, k):
        return self.btc[k] if v[0] == "A" else self.rif[k]


def ops(r):
    return r["trades"] + ([r["open"]] if r["open"] else [])


def anni(r):
    """{anno: (rendimento, calo dentro l'anno)} dalle chiusure; il primo anno parte dal capitale iniziale."""
    e = pd.Series(np.r_[1.0, r["e"]], [r["idx"][0] - pd.Timedelta(days=1), *r["idx"]])
    o = {}
    for y in ANNI:
        x = e[(e.index.year == y)]
        if len(x) == 0 or (r["idx"][0].year > y):
            continue
        pr = e[e.index.year < y]
        x = np.r_[pr.iloc[-1] if len(pr) else 1.0, x]
        o[y] = (x[-1] / x[0] - 1, S.dd(x / x[0]))
    return o


def nel(r, y):
    return [t for t in ops(r) if t["entry"].year <= y and (t["exit"] is None or t["exit"].year >= y)]


def utile(tt):
    return 100 * np.mean([t["pnl"] > 0 for t in tt]) if tt else np.nan


def per_operazione(r, rif):
    """Rendimento della variante e del riferimento negli stessi giorni, operazione per operazione (i0–i1 della più lunga)."""
    ra, rb, t0 = S.rend(r["e"]), S.rend(rif["e"]), r["t0"]
    fine = {t["i0"]: t["i1"] for t in ops(rif)}
    o = []
    for t in ops(r):
        a, b = t["i0"] - t0, max(t["i1"], fine.get(t["i0"], 0)) - t0 + 1
        x, y = np.prod(1 + ra[a:b]) - 1, np.prod(1 + rb[a:b]) - 1
        o.append(dict(entry=str(t["entry"].date()), lato={1: "long", -1: "short"}.get(t.get("side"), "copertura"), var=x, rif=y, diff=x - y, a=a, b=b))
    return o


def senza_migliore(r, rif):
    o = per_operazione(r, rif)
    m = max(o, key=lambda z: z["diff"])
    ra, rb = S.rend(r["e"]).copy(), S.rend(rif["e"])
    ra[m["a"]:m["b"]] = rb[m["a"]:m["b"]]
    return float(S.pari_calo(ra[None], rb[None])[0][0]), m


# ======================================================================================================== parti
def identita():
    m = Mondo()
    p("RIPRODUZIONE DI W3.2 (conto 60.000 $) · motore a scaglioni con «tutto subito, tutto alla fine» contro radar.weekly.simulate")
    for k, (f, s) in m.c.items():
        a, b = W.simulate(f, s, CAP), m.rif[k]
        e = b["e"] * CAP
        d = np.abs(a["equity"].to_numpy() - e).max()
        ok = d < 0.005 and len(a["trades"]) == len(b["trades"]) and all(abs(x["pnl"] - y["pnl"]) < 1e-9 for x, y in zip(a["trades"], b["trades"]))
        mm = W.metrics(a)
        p(f"  {s} → {f.index[-1].date()}: radar {a['equity'].iloc[-1]:,.2f} $ · motore {e[-1]:,.2f} $ · scarto massimo giornaliero {d:.1e} $ · "
          f"operazioni {mm['n']} (in utile {mm['win_rate']}%) · calo {mm['max_dd_pct']}% · {'IDENTICO' if ok else 'DIVERSO'}")
        assert ok
    # le altre strade del motore devono ridursi a W3.2 quando la regola non fa nulla
    f, s = m.c["18"]
    for n, c in (("una sola parte a tempo", dict(tempo=(0,))), ("presa di profitto irraggiungibile", dict(tp=(("pct", 99.0),), fraz=.5)),
                 ("uscita in una sola parte", dict(scala_uscita=(0,))), ("copertura irraggiungibile", dict(perp20=(99.0, .5))), ("hedge irraggiungibile", dict(hedge=.99))):
        d = np.abs(M.conto(f, c, s, CAP, m.w["18"])["e"] - m.rif["18"]["e"]).max() * CAP
        p(f"  {n}: scarto {d:.1e} $"); assert d < 0.005
    salva("1_identita")


def riga_tab(n, r, m=None):
    x = S.met(r["e"]); t = ops(r)
    return [n, len(t) or "", f"{utile(t):.0f}%" if t else "", f"{x['finale']:,.0f}", f"{100*x['cagr']:.1f}%", f"{100*x['calo']:.1f}%", f"{x['rapporto']:.2f}"]


def tab(testa, rr, larg):
    p("  " + " ".join(str(h).ljust(w) if i == 0 else str(h).rjust(w) for i, (h, w) in enumerate(zip(testa, larg))))
    for r in rr:
        p("  " + " ".join(str(h).ljust(w) if i == 0 else str(h).rjust(w) for i, (h, w) in enumerate(zip(r, larg))))


def conti():
    m = Mondo()
    R = {(v, k): m.gira(v, k) for v in M.VARIANTI for k in dict.fromkeys(m.campioni(v))}
    eq = pd.DataFrame({v: pd.Series(R[v, m.campioni(v)[0]]["e"] * CAP, R[v, m.campioni(v)[0]]["idx"]) for v in M.VARIANTI})
    eq.insert(0, "W3.2", pd.Series(m.rif["18"]["e"] * CAP, m.rif["18"]["idx"])); eq.insert(1, "BTC", pd.Series(m.btc["18"]["e"] * CAP, m.btc["18"]["idx"]))
    eq.round(2).to_csv(HERE / "conti_giornalieri.csv.gz", index_label="date")
    nome = lambda v: f"{v} {M.VARIANTI[v][1]}"  # noqa: E731
    T, L = ["", "oper.", "utile", "finale $", "CAGR", "calo", "CAGR/calo"], (46, 6, 6, 12, 8, 8, 9)
    csv = []
    for k, tit in (("18", "DAL 2018 (01/01/2018 → 01/01/2027)"), ("21", "DAL 2021 (frame del tool, 01/01/2021 → 01/01/2027)"), ("op", "DAL 24/03/2021 (prove con opzioni)")):
        p(f"\n{tit} · da 60.000 $")
        rr = [riga_tab("Riferimento W3.2", m.rif[k]), riga_tab("Riferimento BTC tenuti", m.btc[k])]
        vv = [v for v in M.VARIANTI if k in m.campioni(v)]
        rr += [riga_tab(nome(v), R[v, k]) for v in vv]
        tab(T, rr, L)
        for n, r in [("W3.2", m.rif[k]), ("BTC", m.btc[k])] + [(v, R[v, k]) for v in vv]:
            csv.append(dict(campione=k, prova=n, operazioni=len(ops(r)), utile=utile(ops(r)), **S.met(r["e"])))
    pd.DataFrame(csv).round(6).to_csv(HERE / "sintesi.csv", index=False)

    p("\nPER ANNO · rendimento / calo dentro l'anno, in % (opzioni: 2021 dal 24/03)")
    lst = [("Rif. W3.2", m.rif["18"]), ("Rif. BTC", m.btc["18"])] + [(v, R[v, m.campioni(v)[0]]) for v in M.VARIANTI]
    rr, ca = [], []
    for n, r in lst:
        a = anni(r)
        rr.append([n] + [f"{100*a[y][0]:+.0f}/{100*a[y][1]:.0f}" if y in a else "–" for y in ANNI])
        ca += [dict(prova=n, anno=y, rendimento=x[0], calo=x[1], operazioni=len(nel(r, y)), utile=utile(nel(r, y))) for y, x in a.items()]
    tab([""] + list(ANNI), rr, (10,) + (9,) * 9)
    pd.DataFrame(ca).round(4).to_csv(HERE / "anni.csv", index=False)

    p("\nIL 2026 (operazioni aperte almeno un giorno nell'anno; conto riportato a 60.000 $ il 01/01/2026)")
    rr = []
    for n, r in [("Riferimento W3.2", m.rif["18"]), ("Riferimento BTC tenuti", m.btc["18"])] + [(nome(v), R[v, m.campioni(v)[0]]) for v in M.VARIANTI]:
        a, t = anni(r)[2026], nel(r, 2026)
        rr.append([n, len(t) or "", f"{utile(t):.0f}%" if t else "", f"{CAP*(1+a[0]):,.0f}", f"{100*a[0]:+.1f}%", f"{100*a[1]:.1f}%"])
    tab(["", "oper.", "utile", "finale $", "rendim.", "calo"], rr, (46, 6, 6, 12, 8, 8))

    p("\nCOSTI E INCASSI in dollari sul conto da 60.000 $ (funding: + pagato, − incassato; premi e incassi solo opzioni)")
    rr = []
    for n, r in [("W3.2 dal 2018", m.rif["18"]), ("W3.2 dal 24/03/2021", m.rif["op"])] + [(nome(v), R[v, m.campioni(v)[0]]) for v in M.VARIANTI]:
        q = r["tot"]; rr.append([n] + [f"{q[c]:,.0f}" for c in ("commissioni", "scivolamento", "funding", "premi", "incassi_opz")])
    tab(["", "commiss.", "scivol.", "funding", "premi", "incassi"], rr, (46, 11, 11, 11, 11, 11))
    p("  B4: giorni con entrambi i livelli toccati", R["B4", "18"]["conta"]["doppio_b4"], "· coperture aperte e chiuse nel giorno dello stop", R["B4", "18"]["conta"]["stop_con_hedge"],
      "· coperture aperte", sum(t.get("n_h", 0) for t in ops(R["B4", "18"])))

    p("\nDIFFERENZA OPERAZIONE PER OPERAZIONE (punti di rendimento del conto rispetto al riferimento, stessi giorni)")
    dd_ = []
    for v in M.VARIANTI:
        k = m.campioni(v)[0]
        o = per_operazione(R[v, k], m.riferimento(v, k))
        dd_ += [dict(prova=v, **{c: z[c] for c in ("entry", "lato", "var", "rif", "diff")}) for z in o]
        o = sorted(o, key=lambda z: -z["diff"]); d = np.array([z["diff"] for z in o])
        f = lambda z: f"{z['entry']} {z['lato']} {100*z['diff']:+.1f} ({100*z['rif']:+.0f}→{100*z['var']:+.0f})"  # noqa: E731
        p(f"  {v}: migliori {(d > 1e-4).sum()}, uguali {(abs(d) <= 1e-4).sum()}, peggiori {(d < -1e-4).sum()}")
        p("     più favorevoli:   " + " · ".join(map(f, o[:3]))); p("     più sfavorevoli:  " + " · ".join(map(f, o[::-1][:3])))
    pd.DataFrame(dd_).round(5).to_csv(HERE / "operazioni_differenze.csv", index=False)

    p("\nCONTROLLO D'INTERPRETAZIONE (non decide) · A1–A3 con il risultato della copertura lasciato in contanti invece che in BTC")
    for v in ("A1", "A2", "A3"):
        r = m.gira(v, "18", contanti=True); x = S.met(r["e"]); d = S.pari_calo(S.rend(r["e"])[None], S.rend(m.btc["18"]["e"])[None])[0][0]
        p(f"  {v}: finale {x['finale']:,.0f} $, CAGR {100*x['cagr']:.1f}%, calo {100*x['calo']:.1f}%, vantaggio a pari calo {100*d:+.1f} punti")
    p("  BTC posseduti alla fine per ogni BTC iniziale: " + " · ".join(f"{v} {R[v, m.campioni(v)[0]]['n'] * m.c[m.campioni(v)[0]][0]['open'].iloc[R[v, m.campioni(v)[0]]['t0']]:.2f}" for v in M.VARIANTI if v[0] == "A"))
    salva("2_conti")


def prove(fam):
    m = Mondo(); o = []
    for v in [x for x in M.VARIANTI if x[0] == fam]:
        k1, k2 = m.campioni(v)
        r, rif = m.gira(v, k1), m.riferimento(v, k1)
        q = S.prova(S.rend(r["e"]), S.rend(rif["e"]))
        r2, rif2 = (r, rif) if k2 == k1 else (m.gira(v, k2), m.riferimento(v, k2))
        d21 = float(S.pari_calo(S.rend(r2["e"])[None], S.rend(rif2["e"])[None])[0][0])
        sm, op = senza_migliore(r, rif)
        a = anni(r)[2026][0] - anni(rif)[2026][0]
        g = lambda x, w: float(np.prod(1 + w * S.rend(x["e"])) ** (S.G365 / len(x["e"])) - 1)  # noqa: E731
        o.append(dict(prova=v, delta=q["delta"], p=q["p"], ic_lo=q["ic"][0], ic_hi=q["ic"][1], quota_var=q["wa"], quota_rif=q["wr"], cagr_var=g(r, q["wa"]),
                      cagr_rif=g(rif, q["wr"]), calo=max(S.dd(r["e"]), S.dd(rif["e"])), delta21=d21, diff2026=a, senza_migliore=sm, migliore=op["entry"]))
        print(v, {k: round(x, 4) if isinstance(x, float) else x for k, x in o[-1].items()}, flush=True)
    (PARTI / f"prove_{fam}.json").write_text(json.dumps(o, indent=1))


def opzioni():
    m = Mondo()
    p("OPZIONI · sensibilità alla volatilità aggiunta alla DVOL (zero · base 5/8/0 punti · doppia), dal 24/03/2021, da 60.000 $")
    rr = []
    for v in M.CON_OPZ:
        for n, x in (("zero", 0), ("base", 1), ("doppia", 2)):
            c = dict(M.VARIANTI[v][2]); o = c["opz"]
            c["opz"] = (tuple((t, d, b * x, s) for t, d, b, s in o[0]), o[1]) if v[0] == "A" else (o[0], o[1] * x, *o[2:])
            r, rif = m.gira(v, "op", c), m.riferimento(v, "op")
            q = S.met(r["e"]); d = S.pari_calo(S.rend(r["e"])[None], S.rend(rif["e"])[None])[0][0]
            rr.append([f"{v} {M.VARIANTI[v][1]}", n, f"{q['finale']:,.0f}", f"{100*q['cagr']:.1f}%", f"{100*q['calo']:.1f}%", f"{r['tot']['premi']:,.0f}", f"{r['tot']['incassi_opz']:,.0f}", f"{100*d:+.1f}"])
    tab(["", "aggiunta", "finale $", "CAGR", "calo", "pagato", "incassato", "vant. punti"], rr, (36, 9, 11, 8, 8, 11, 11, 12))
    p("  Collar A6: «pagato» e «incassato» sommano le due gambe (put comprata, call venduta).")
    salva("4_opzioni")


def fai_dca():
    m = Mondo()
    f, s = m.c["18"]
    O, C = f["open"].to_numpy(float), f["close"].to_numpy(float)
    t0 = f.index.searchsorted(pd.Timestamp(s)); n = len(f)
    w = m.w["18"]
    casi = ["tutto subito", "52 settimane", "104 settimane", "metà W3.2 + metà 52 sett."]
    o = []
    for g in range(t0, n - 365 + 1):
        anno = f.index[g]
        H3 = min(1095, n - g)
        x = M.conto(f.iloc[max(0, 0):g + H3], {}, str(anno.date()), CAP, w[w.index <= f.index[g + H3 - 1]])["e"]
        for H, y in ((365, 1), (730, 2), (1095, 3)):
            if g + H > n:
                continue
            cc = [M.dca(O, C, g, H, 1), M.dca(O, C, g, H, 52), M.dca(O, C, g, H, 104)]
            cc.append(.5 * x[:H] + .5 * cc[1])
            o += [dict(avvio=anno, anni=y, caso=a, ris=e[-1] - 1, calo=S.dd(e)) for a, e in zip(casi, cc)]
    d = pd.DataFrame(o)
    d["avvio"] = d["avvio"].dt.date
    p("DCA PURO IN BTC · 60.000 $, ogni giorno d'avvio dal 01/01/2018 con l'orizzonte completo (descrittivo, non decide)")
    rr = []
    for y in (1, 2, 3):
        for a in casi:
            z = d[(d.anni == y) & (d.caso == a)]
            rr.append([f"{y} ann{'o' if y == 1 else 'i'} · {a}", len(z)] + [f"{60000*(1+z.ris.quantile(q)):,.0f}" for q in (.1, .5, .9)] +
                      [f"{100*(z.ris < 0).mean():.0f}%", f"{60000*(1+z.ris.min()):,.0f}", f"{100*z.calo.median():.0f}%", f"{100*z.calo.min():.0f}%"])
    tab(["", "avvii", "10° perc.", "mediana $", "90° perc.", "in perdita", "peggiore $", "calo med.", "calo pegg."], rr, (40, 6, 10, 10, 10, 11, 11, 10, 11))
    p("  Gli avvii vicini si sovrappongono quasi del tutto: a 3 anni sono circa", round((n - t0 - 1095) / 1095 + 1), "periodi davvero distinti.")
    for y in (1, 2, 3):
        q = d[d.anni == y].pivot(index="avvio", columns="caso", values="ris")
        p(f"  {y} ann{'o' if y == 1 else 'i'}: le 52 settimane finiscono sopra il «tutto subito» nel {100*(q['52 settimane'] > q['tutto subito']).mean():.0f}% degli avvii, le 104 nel {100*(q['104 settimane'] > q['tutto subito']).mean():.0f}%")
    z = d[(d.anni == 1) & (d.avvio == pd.Timestamp("2026-01-01").date())].set_index("caso")
    p("  Solo il 2026 (avvio 01/01/2026, un anno): " + " · ".join(f"{a} {60000*(1+z.ris[a]):,.0f} $ (calo {100*z.calo[a]:.0f}%)" for a in casi))
    d.round(4).to_csv(HERE / "dca_avvii.csv.gz", index=False)
    salva("5_dca")


def unisci():
    o = [x for fam in "EUBA" for x in json.loads((PARTI / f"prove_{fam}.json").read_text())]
    assert len(o) == S.M_PROVE
    h = S.holm({x["prova"]: x["p"] for x in o}, S.M_PROVE)
    rr = []
    for x in o:
        x["p_holm"] = h[x["prova"]]["p_holm"]
        x["c1_holm"], x["c2_2021"], x["c3_2026"], x["c4_senza_migliore"] = bool(x["p_holm"] <= .05), x["delta21"] > 0, x["diff2026"] >= -.02, x["senza_migliore"] > 0
        x["accettabile"] = all(x[c] for c in ("c1_holm", "c2_2021", "c3_2026", "c4_senza_migliore"))
    d = pd.DataFrame(o); d.round(5).to_csv(HERE / "prove.csv", index=False)
    p("LE 22 PROVE · CAGR a pari calo massimo (punti l'anno; + = la variante batte il riferimento ridotto allo stesso calo)")
    p("  «quota» = parte del conto investita nel più mosso dei due perché i cali siano uguali; l'altro resta al 100%")
    si = lambda b: "sì" if b else "no"  # noqa: E731
    for x in o:
        rr.append([f"{x['prova']} {M.VARIANTI[x['prova']][1]}", f"{100*x['calo']:.1f}%", f"{100*x['quota_var']:.0f}%", f"{100*x['quota_rif']:.0f}%", f"{100*x['cagr_var']:.1f}%", f"{100*x['cagr_rif']:.1f}%",
                   f"{100*x['delta']:+.1f}", f"{100*x['ic_lo']:+.0f}…{100*x['ic_hi']:+.0f}", f"{x['p']:.4f}", f"{x['p_holm']:.3f}", f"{100*x['delta21']:+.1f}", f"{100*x['diff2026']:+.1f}", f"{100*x['senza_migliore']:+.1f}",
                   "/".join(si(x[c]) for c in ("c1_holm", "c2_2021", "c3_2026", "c4_senza_migliore")), si(x["accettabile"])])
    tab(["", "calo", "q.var", "q.rif", "CAGR var", "CAGR rif", "vant.", "IC 95%", "p", "p Holm", "dal 2021", "2026", "s/migl.", "4 criteri", "passa"], rr,
        (46, 7, 6, 6, 9, 9, 6, 10, 7, 7, 9, 7, 8, 12, 6))
    p(f"  Accettabili: {int(d.accettabile.sum())} su 22")
    sin = pd.read_csv(HERE / "sintesi.csv")
    for k, tit in (("18", "dal 2018"), ("op", "dal 24/03/2021")):
        z = sin[sin.campione == k]
        for c, t in (("cagr", "PER RENDIMENTO"), ("calo", "PER CALO")):
            q = z.sort_values(c, ascending=False)
            p(f"\nCLASSIFICA {t} ({tit}): " + " · ".join(f"{i+1}. {a.prova} {100*getattr(a, c):.1f}%" for i, a in enumerate(q.itertuples())))
    salva("3_prove")
    imp = lambda f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()[:16]  # noqa: E731
    testa = ["SCAGLIONI, DCA E COPERTURA SU W3.2 · solo BTC · conto 60.000 $ · dati fino al 01/01/2027",
             "Impronte: " + " · ".join(f"{f} {imp(f)}" for f in ("PREREG.md", "DEVIAZIONI.md", "sc_motore.py", "sc_stat.py", "dati/dvol_btc_1d.csv"))]
    (HERE / "risultati.txt").write_text("\n\n".join(["\n".join(testa)] + [(PARTI / f"{x}.txt").read_text().rstrip() for x in ("1_identita", "3_prove", "2_conti", "4_opzioni", "5_dca", "6_verifica")]) + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"identita": identita, "conti": conti, "prove": lambda: prove(a[1]), "opzioni": opzioni, "dca": fai_dca, "unisci": unisci}[a[0]]()
