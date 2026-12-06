"""Backtest H1/H2 (principali) del PREREG delta volume: tabelle, Holm, criteri 1-5, verdetto.

Uso: python3 bt/prepara.py && python3 bt/analisi.py
Scrive risultati/eventi.csv, risultati/tabelle_H1H2.md, risultati/h1h2.json.
"""
import json
import os
import numpy as np
import pandas as pd
from comune import (RIS, SOGLIE, ORIZZ, COSTO, carica_serie, esiti, eventi, periodo, Controlli,
                    boot_media, boot_diff, holm)


def pct(x, nd=2):
    return "—" if x is None or not np.isfinite(x) else f"{100 * x:+.{nd}f}%"


def riga_stat(ev, ctrl, es, h, giorni, etichetta):
    r, w = es[h]
    re = r[ev]
    m = np.isfinite(re)
    rc = np.nanmean(r[ctrl], axis=1) if len(ev) else np.zeros(0)
    d = re - rc
    b = boot_media(giorni, d, etichetta)
    return dict(n=int(m.sum()), media=float(np.nanmean(re)) if m.any() else np.nan,
                mediana=float(np.nanmedian(re)) if m.any() else np.nan,
                neg=float((re[m] < 0).mean()) if m.any() else np.nan,
                discesa=float(np.nanmean(w[ev])) if m.any() else np.nan,
                peggiore=float(np.nanmin(w[ev])) if m.any() else np.nan,
                ctrl=float(np.nanmean(rc)) if m.any() else np.nan,
                diff=b["stima"], lo=b["lo"], hi=b["hi"], p=b["p"])


def fmt_riga(nome, S, P, h, s):
    return (f"| {nome} | {S} | {P} | {h} | {s['n']} | {pct(s['media'])} | {pct(s['mediana'])} | "
            f"{100 * s['neg']:.0f}% | {pct(s['discesa'])} | {pct(s['peggiore'], 1)} | {pct(s['ctrl'])} | "
            f"{pct(s['diff'])} [{pct(s['lo'])}; {pct(s['hi'])}] | {s['p']:.4f} |")


INTEST = ("| gruppo | S | periodo | h (min) | n | media | mediana | quota neg. | discesa media | peggior discesa | "
          "controllo | evento − controllo [IC95] | p |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def residuo(d, ev):
    r1, pred = d["r1"], d["pred"]
    n = len(r1)
    ev1 = np.minimum(ev + 1, n - 1)
    pr1 = np.where(np.isfinite(pred[ev1]), pred[ev1], np.nan)
    return r1[ev] + r1[ev1] - (pred[ev] + pr1)


def main():
    os.makedirs(RIS, exist_ok=True)
    d = carica_serie()
    t_ms, z = d["t_ms"], d["z"]
    es = esiti(d)
    giorno_all = t_ms // 86_400_000
    ev = {(S, v): eventi(z, t_ms, S, v) for S in SOGLIE for v in (-1, 1)}
    ctr = Controlli(d)
    ctr.prepara(np.concatenate(list(ev.values())))

    righe_ev = []
    for (S, v), idx in ev.items():
        res = residuo(d, idx)
        for k, i in enumerate(idx):
            righe_ev.append(dict(S=S, tipo="VENDITA" if v < 0 else "ACQUISTO",
                                 t=pd.Timestamp(int(t_ms[i]), unit="ms", tz="UTC").strftime("%Y-%m-%d %H:%M"),
                                 periodo=periodo(t_ms[i:i + 1])[0], z=round(float(z[i]), 2),
                                 delta_musd=round(float(d["delta"][i]) / 1e6, 3),
                                 close_t1=float(d["close"][min(i + 1, len(t_ms) - 1)]),
                                 residuo=float(res[k]),
                                 assorbito=("" if not np.isfinite(res[k]) else ("si" if res[k] >= 0 else "no")),
                                 **{f"r{h}": float(es[h][0][i]) for h in ORIZZ},
                                 **{f"ctrl{h}": float(np.nanmean(es[h][0][ctr.cache[i]])) for h in ORIZZ}))
    pd.DataFrame(righe_ev).to_csv(os.path.join(RIS, "eventi.csv"), index=False, float_format="%.6g")

    out = {"controlli_senza_quintile": ctr.senza_quintile, "controlli_senza_ora": ctr.senza_ora,
           "pool_controlli": int(len(ctr.pool_idx)), "controlli_con_reinserimento": ctr.con_reinserimento,
           "tabelle": [], "test": []}
    md = ["# Tabelle H1/H2 (generato da bt/analisi.py)\n",
          "Rendimenti logaritmici del perp da close(t+1); differenza evento − controllo con IC95 bootstrap a blocchi "
          "per giorno (2.000). «discesa media» = media della peggior discesa entro h; «peggior discesa» = minimo fra gli "
          "eventi.\n", "## Eventi VENDITA e ACQUISTO (H1 e simmetria)\n", INTEST]
    per_t = periodo(t_ms)
    for v, nome in ((-1, "VENDITA"), (1, "ACQUISTO")):
        for S in SOGLIE:
            for P in ("P1", "P2"):
                idx = ev[(S, v)]
                idx = idx[per_t[idx] == P]
                C = ctr.di(idx)
                for h in ORIZZ:
                    s = riga_stat(idx, C, es, h, giorno_all[idx], f"{nome}|{S}|{P}|{h}")
                    out["tabelle"].append(dict(gruppo=nome, S=S, P=P, h=h, **s))
                    md.append(fmt_riga(nome, S, P, h, s))

    md += ["\n## H2: VENDITA non assorbite / assorbite\n", INTEST]
    gruppi_h2 = {}
    for S in SOGLIE:
        for P in ("P1", "P2"):
            idx = ev[(S, -1)]
            idx = idx[per_t[idx] == P]
            res = residuo(d, idx)
            na = idx[np.isfinite(res) & (res < 0)]
            a = idx[np.isfinite(res) & (res >= 0)]
            gruppi_h2[(S, P)] = (na, a)
            for nome, g in (("NON ASSORBITO", na), ("ASSORBITO", a)):
                C = ctr.di(g)
                for h in ORIZZ:
                    s = riga_stat(g, C, es, h, giorno_all[g], f"{nome}|{S}|{P}|{h}")
                    out["tabelle"].append(dict(gruppo=nome, S=S, P=P, h=h, **s))
                    md.append(fmt_riga(nome, S, P, h, s))
    md += ["\n### Differenza NON ASSORBITO − ASSORBITO (rendimento grezzo)\n",
           "| S | periodo | h | n non ass. | n ass. | differenza [IC95] | p |\n|---|---|---|---|---|---|---|"]
    for S in SOGLIE:
        for P in ("P1", "P2"):
            na, a = gruppi_h2[(S, P)]
            for h in ORIZZ:
                r = es[h][0]
                b = boot_diff(giorno_all[na], r[na], giorno_all[a], r[a], f"H2diff|{S}|{P}|{h}")
                out["tabelle"].append(dict(gruppo="H2 NA−A", S=S, P=P, h=h, n_na=len(na), n_a=len(a), diff=b["stima"],
                                           lo=b["lo"], hi=b["hi"], p=b["p"]))
                md.append(f"| {S} | {P} | {h} | {len(na)} | {len(a)} | {pct(b['stima'])} [{pct(b['lo'])}; "
                          f"{pct(b['hi'])}] | {b['p']:.4f} |")

    # --- 12 test principali (h = 240) e criteri ---
    r240 = es[240][0]
    test = []
    for S in SOGLIE:
        for P in ("P1", "P2"):
            idx = ev[(S, -1)]
            idx = idx[per_t[idx] == P]
            idx = idx[np.isfinite(r240[idx])]
            C = ctr.di(idx)
            dd = r240[idx] - np.nanmean(r240[C], axis=1)
            b = boot_media(giorno_all[idx], dd, f"VENDITA|{S}|{P}|240")
            pnl = -(np.exp(r240[idx]) - 1) - COSTO
            k = int(np.ceil(0.10 * len(dd)))
            tolto = np.sort(dd)[k:]  # tolti i d_i più negativi (più favorevoli)
            test.append(dict(H="H1", S=S, P=P, n=len(idx), n_min=len(idx), diff=b["stima"], lo=b["lo"], hi=b["hi"],
                             p=b["p"], short_medio=float(pnl.mean()), short_win=float((pnl > 0).mean()),
                             senza10=float(tolto.mean()) if len(tolto) else np.nan))
            na, a = gruppi_h2[(S, P)]
            na = na[np.isfinite(r240[na])]
            a = a[np.isfinite(r240[a])]
            b = boot_diff(giorno_all[na], r240[na], giorno_all[a], r240[a], f"H2diff|{S}|{P}|240")
            pnl = -(np.exp(r240[na]) - 1) - COSTO
            k = int(np.ceil(0.10 * len(na)))
            na_t = np.sort(r240[na])[k:]
            senza = float(na_t.mean() - r240[a].mean()) if len(na_t) and len(a) else np.nan
            test.append(dict(H="H2", S=S, P=P, n=len(na) + len(a), n_min=min(len(na), len(a)), n_na=len(na),
                             n_a=len(a), diff=b["stima"], lo=b["lo"], hi=b["hi"], p=b["p"],
                             short_medio=float(pnl.mean()) if len(pnl) else np.nan,
                             short_win=float((pnl > 0).mean()) if len(pnl) else np.nan, senza10=senza))
    rif, padj = holm([t["p"] if np.isfinite(t["p"]) else 1.0 for t in test])
    for t, r_, pa in zip(test, rif, padj):
        t["holm"] = bool(r_)
        t["p_holm"] = float(pa)
        t["c1"] = bool(np.isfinite(t["hi"]) and t["diff"] < 0 and t["hi"] < 0)
        t["c2"] = bool(t["n_min"] >= 30)
        t["c3"] = bool(r_ and t["diff"] < 0)
        t["c4"] = bool(np.isfinite(t["short_medio"]) and t["short_medio"] > 0)
        t["c5"] = bool(np.isfinite(t["senza10"]) and t["senza10"] < 0)
    out["test"] = test
    verdetto = {}
    for H in ("H1", "H2"):
        per_S = {}
        for S in SOGLIE:
            tt = [t for t in test if t["H"] == H and t["S"] == S]
            crit = {c: all(t[c] for t in tt) for c in ("c1", "c2", "c3", "c4", "c5")}
            per_S[S] = dict(**crit, tutti=all(crit.values()))
        n_ok = sum(v["tutti"] for v in per_S.values())
        verdetto[H] = dict(per_S={str(k): v for k, v in per_S.items()}, soglie_ok=n_ok,
                           esito="CONFERMATO" if n_ok >= 2 else "RESPINTO")
    out["verdetto"] = verdetto

    md += ["\n## 12 test principali (h = 240) e criteri\n",
           "| H | S | periodo | n (min gruppo) | differenza [IC95] | p | p Holm | short medio netto | short vincenti | "
           "senza 10% migliori | c1 | c2 | c3 | c4 | c5 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    sn = lambda b: "sì" if b else "no"
    for t in test:
        md.append(f"| {t['H']} | {t['S']} | {t['P']} | {t['n']} ({t['n_min']}) | {pct(t['diff'])} [{pct(t['lo'])}; "
                  f"{pct(t['hi'])}] | {t['p']:.4f} | {t['p_holm']:.4f} | {pct(t['short_medio'])} | "
                  f"{100 * t['short_win']:.0f}% | {pct(t['senza10'])} | {sn(t['c1'])} | {sn(t['c2'])} | {sn(t['c3'])} | "
                  f"{sn(t['c4'])} | {sn(t['c5'])} |")
    md += ["\n## Verdetto per criterio\n", "| H | S | c1 IC | c2 n≥30 | c3 Holm | c4 short | c5 senza 10% | tutti |",
           "|---|---|---|---|---|---|---|---|"]
    for H, v in verdetto.items():
        for S, c in v["per_S"].items():
            md.append(f"| {H} | {S} | {sn(c['c1'])} | {sn(c['c2'])} | {sn(c['c3'])} | {sn(c['c4'])} | {sn(c['c5'])} | "
                      f"{sn(c['tutti'])} |")
    md.append("")
    for H, v in verdetto.items():
        md.append(f"- **{H}: {v['esito']}** (soglie che passano tutti i criteri: {v['soglie_ok']} su 3; servono 2)")
    md.append(f"\nControlli: celle vuote senza quintile {ctr.senza_quintile}, estrazioni con reinserimento "
              f"{ctr.con_reinserimento}, celle vuote anche senza quintile (tutto il mese) {ctr.senza_ora}; "
              f"minuti disponibili come controllo {len(ctr.pool_idx):,}.")
    open(os.path.join(RIS, "tabelle_H1H2.md"), "w").write("\n".join(md) + "\n")
    json.dump(out, open(os.path.join(RIS, "h1h2.json"), "w"), indent=1, default=float)
    print("\n".join(md[-12:]))


if __name__ == "__main__":
    main()
