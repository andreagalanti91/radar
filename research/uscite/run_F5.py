"""uscite · famiglia F5 (combinazione: F0 + griglia F1 + protezione F2/F3 scelte in IS) · PREREG.md §4–§7, §9.

Ordine obbligatorio (due passi separati, il secondo rifiuta di partire senza il file del primo):
  python3 run_F5.py is     → ris_F5_IS.csv   (solo BTC 2018–2022 ed ETH 2021–2022: tabella dei candidati e scelta)
  python3 run_F5.py tutto [dettaglio.json]  → ris_F5.csv, placebo_F5.csv (OOS e periodo intero della SOLA combinazione scelta);
                           con un percorso in più scrive anche il dettaglio usato per note_F5.md (operazioni e segmenti)

Non modifica regole.py, PREREG.md, i dati né i file delle altre famiglie. Nessuna combinazione oltre quelle del PREREG:
variante = F5 scelta; vicini = griglia F1 ×0,75 / ×1,25 con la protezione scelta, vicini della protezione con la griglia scelta;
sensibilità = rientro N, senza F0, senza lo spillo del 15/10/2018; componenti (descrittive, per la scomposizione) = F0, la
griglia F1 scelta e la protezione scelta, cioè varianti già preregistrate, ricalcolate qui per non dipendere da altri file.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

import regole as R

HERE = Path(__file__).resolve().parent
F_IS, F_RIS, F_PLA = HERE / "ris_F5_IS.csv", HERE / "ris_F5.csv", HERE / "placebo_F5.csv"


# ------------------------------------------------------------------------------------------ passo 1: scelta in IS
def scelta_is():
    """Ritorna (regola F5, griglia F1 scelta, protezione scelta, configurazione F2 scelta, tabella candidati, tabella F2)."""
    f2c, tab_f2 = R.scegli_f2()
    f5, tab = R.scegli_f5(f2c)
    c1 = [R.F1("G1"), R.F1("G2")]
    cp = [R.F2(*f2c)] + [R.F3(Z, q) for Z, q in R.F3_VARIANTI]
    b1 = next(r for r in c1 if r.tp == f5.tp)
    bp = next(r for r in cp if r.scal == f5.scal and r.rest == f5.rest)
    return f5, b1, bp, f2c, tab, tab_f2


def passo_is() -> None:
    f5, b1, bp, f2c, tab, tab_f2 = scelta_is()
    tab = tab.copy()
    tab.insert(0, "sezione", ["griglia F1"] * 2 + ["protezione"] * (len(tab) - 2))
    tab.insert(1, "scelto", tab["regola"].isin([b1.nome, bp.nome]))
    g = tab_f2.copy()
    g.insert(0, "sezione", "griglia F2 (scelta di F2)")
    g.insert(1, "scelto", [(a, d) == tuple(f2c) for a, d in zip(g["A"], g["d"])])
    out = pd.concat([tab, g], ignore_index=True)
    out["f5_scelta"] = f5.nome
    out.to_csv(F_IS, index=False)
    print(out.drop(columns=["f5_scelta"]).to_string(index=False))
    print("\nF2 scelta in IS:", f2c, "· griglia F1:", b1.nome, "· protezione:", bp.nome)
    print("F5 scelta:", f5.nome)


# ------------------------------------------------------------------------------------------ passo 2: OOS e periodo intero
def vicini_protezione(bp: R.Regola) -> list:
    """Vicini preregistrati della protezione (PREREG §4): F2 = configurazioni adiacenti della griglia; F3 = Z 25/40 (per 33)
    o 40/60 (per 50) e attivazione +10/+20."""
    if bp.scal is not None:
        As, ds = (0.15, 0.20, 0.30), (0.10, 0.15, 0.20)
        A, d = bp.scal[0], bp.scal[1]
        ia, id_ = As.index(A), ds.index(d)
        v = [(As[j], d) for j in (ia - 1, ia + 1) if 0 <= j < 3] + [(A, ds[j]) for j in (id_ - 1, id_ + 1) if 0 <= j < 3]
        return [R.F2(*c) for c in v if c in R.F2_GRIGLIA]
    Z, q, _ = bp.rest
    zz = (0.25, 0.40) if abs(Z - 0.33) < 1e-9 else (0.40, 0.60)
    return [R.F3(z, q) for z in zz] + [R.F3(Z, q, att=a) for a in (0.10, 0.20)]


def _op(t: dict) -> dict:
    return dict(signal=t["signal"], entry=t["entry"], exit=t["exit"], side=t["side"], entry_px=t["entry_px"], expo=t["expo"],
                reason=t["reason"], pnl=round(t["pnl"] * 100, 2), move=round(t["move"] * 100, 2), real=round(t["real"] * 100, 2),
                mfe=round(t["mfe"] * 100, 2), uscite=t["uscite"])


def segmenti(asset: str, periodo: str, regole: dict) -> list:
    """Differenze operazione per operazione: il tempo è diviso dagli ingressi di W3.2 (segmento k = dall'ingresso k al giorno
    prima dell'ingresso k+1), così anche i rientri e le code fuori finestra sono attribuiti. Per ogni regola: rendimento del
    segmento sulla propria equity e differenza in $ a PARI capitale (capitale di W3.2 all'inizio del segmento)."""
    b = R.base(asset, periodo)
    cx = R.contesto(asset, periodo)
    idx = cx["idx"]
    eb = b["equity"]
    ops = R._tutte(b)
    tagli = [t["i_entry"] for t in ops] + [len(idx)]
    ris = {k: R.run(asset, periodo, r, True)[1] for k, r in regole.items()}
    out = []
    for k, t in enumerate(ops):
        a, z = tagli[k], tagli[k + 1] - 1
        da, dz = idx[a - 1] if a - 1 >= cx["t0"] else None, idx[z]
        e0 = float(eb.loc[da]) if da is not None else 10000.0
        riga = dict(asset=asset, periodo=periodo, signal=t["signal"], entry=t["entry"], exit=t["exit"], side=t["side"],
                    reason=t["reason"], w32_move=round(t["move"] * 100, 1), w32_mfe=round(t["mfe"] * 100, 1), w32_cap0=round(e0),
                    w32_ret=round((float(eb.loc[dz]) / e0 - 1) * 100, 2))
        for nome, r in ris.items():
            e = r["equity"]
            v0 = float(e.loc[da]) if da is not None else 10000.0
            rv = float(e.loc[dz]) / v0 - 1
            riga[f"{nome}_ret"] = round(rv * 100, 2)
            riga[f"{nome}_diff_usd"] = round(e0 * (rv - (float(eb.loc[dz]) / e0 - 1)))
            riga[f"{nome}_uscite"] = [u for x in R._tutte(r) if a <= x["i_entry"] <= z for u in x["uscite"]]
        out.append(riga)
    return out


def passo_tutto(f_det: Path | None = None) -> None:
    if not F_IS.exists():
        sys.exit("ris_F5_IS.csv non esiste: eseguire prima `python3 run_F5.py is` (PREREG §6: scelta in IS prima dell'OOS).")
    f5, b1, bp, f2c, _, _ = scelta_is()
    scritta = pd.read_csv(F_IS)["f5_scelta"].iloc[0]
    assert scritta == f5.nome, (scritta, f5.nome)
    print("F5 scelta in IS (da ris_F5_IS.csv):", f5.nome)

    righe = R.tabella(f5, "F5", "variante")
    vic = [("griglia ×0,75", R.F5(R.F1(b1.tp, scala=0.75), bp)), ("griglia ×1,25", R.F5(R.F1(b1.tp, scala=1.25), bp))]
    vic += [(f"protezione {v.nome}", R.F5(b1, v)) for v in vicini_protezione(bp)]
    vic = [(d, replace(r, nome=f"{r.nome} · vicino: {d}")) for d, r in vic]
    righe_vicini = [R.tabella(r, "F5", "vicino") for _, r in vic]
    rn = R.tabella(R.con_rientro(f5, "N"), "F5", "rientro_N")
    s0 = R.tabella(R.senza_f0(f5), "F5", "senza_f0")
    comp = {"F0": R.F0(), "F0+prese": b1, "F0+protezione": bp}
    rc = [x for r in comp.values() for x in R.tabella(r, "F5", "componente")]
    spillo = []
    for p in ("2018", "IS"):
        v = R.run_senza_spillo(p, f5)
        w = R.run_senza_spillo(p, R.W32)
        spillo.append(dict(famiglia="F5", ruolo="senza_spillo", **v, w32_fin=w["fin"], w32_dd=w["dd"], w32_rest=w["rest_med"],
                           w32_peggiore=w["peggiore"], w32_n=w["n"], w32_wr=w["wr"], rapporto=round(v["fin"] / w["fin"], 3),
                           ddgain=round(v["dd"] - w["dd"], 1), restgain=round(w["rest_med"] - v["rest_med"], 1)))
        f0 = R.run_senza_spillo(p, R.F0())
        spillo.append(dict(famiglia="F5", ruolo="senza_spillo", **f0, w32_fin=w["fin"], w32_dd=w["dd"], w32_rest=w["rest_med"],
                           w32_peggiore=w["peggiore"], w32_n=w["n"], w32_wr=w["wr"], rapporto=round(f0["fin"] / w["fin"], 3),
                           ddgain=round(f0["dd"] - w["dd"], 1), restgain=round(w["rest_med"] - f0["rest_med"], 1)))
    tutte = righe + [x for rv in righe_vicini for x in rv] + rn + s0 + rc + spillo
    pd.DataFrame(tutte).to_csv(F_RIS, index=False)

    g = R.giudica(righe, righe_vicini)
    g_vic = {d: R.giudica(rv) for (d, _), rv in zip(vic, righe_vicini)}
    g_n, g_s0 = R.giudica(rn), R.giudica(s0)
    print("giudizio F5 (f da Holm, fuori):", g)

    pl = R.placebo(f5)
    pd.DataFrame([dict(famiglia="F5", **pl, p_holm_soglia_min=0.05 / R.M_HOLM)]).to_csv(F_PLA, index=False)
    print("placebo:", pl)

    # dettaglio per le note: operazioni della variante e differenze per segmento contro W3.2 e contro i componenti
    regole = {"F5": f5, **comp}
    det = dict(scelta=dict(f5=f5.nome, griglia=b1.nome, protezione=bp.nome, f2=list(f2c), tp=f5.tp, scal=f5.scal, rest=f5.rest),
               giudizio=g, giudizio_vicini=g_vic, giudizio_rientro_N=g_n, giudizio_senza_f0=g_s0, placebo=pl,
               buy_hold=[R.buy_hold(a, p) for a, p in R.CAMPIONI], operazioni={}, segmenti={})
    for a, p in R.CAMPIONI:
        r = R.run(a, p, f5, True)[1]
        det["operazioni"][f"{a} {p}"] = [_op(t) for t in R._tutte(r)]
        det["segmenti"][f"{a} {p}"] = segmenti(a, p, regole)
    if f_det is not None:
        f_det.write_text(json.dumps(det, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o)))
    print("scritti:", F_RIS.name, F_PLA.name, f_det or "")


if __name__ == "__main__":
    passo = sys.argv[1] if len(sys.argv) > 1 else ""
    if passo == "is":
        passo_is()
    elif passo == "tutto":
        passo_tutto(Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    else:
        sys.exit(__doc__)
