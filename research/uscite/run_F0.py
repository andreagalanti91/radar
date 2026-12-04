"""uscite · fase 2 · famiglia F0 (stop a −20% dal prezzo d'ingresso; vicini −15% e −25%) · PREREG.md §4–§7, §9.

Usa SOLO regole.py (import regole as R): nessuna regola, soglia o variante oltre quelle del PREREG.
Scrive: ris_F0.csv (righe standard R.tabella + righe «senza spillo»), placebo_F0.csv, e stampa i dettagli per note_F0.md
(giudizio a–h, operazioni che cambiano rispetto a W3.2, verifica a mano di un'operazione stoppata, diagnostiche del motore).
Le diagnostiche (date del DD, rapporto non arrotondato, OOS come fetta della corsa continua) NON sono varianti né criteri:
servono solo a documentare i dubbi sul motore segnalati in note_F0.md; il giudizio resta quello di R.giudica.
Uso: python3 run_F0.py [--no-placebo]
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
import pandas as pd

import regole as R

HERE = Path(__file__).resolve().parent
pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_rows", 400)

VAR = R.F0()                                   # variante: stop −20%
VICINI = [R.F0(0.15), R.F0(0.25)]              # vicini (criterio e)
RIENTRO_N = R.F0(rientro="N")                  # sensibilità: nessun rientro
AGG = ("sl", "tp", "scal", "rest", "dati")


def tutte(r: dict) -> list:
    return r["trades"] + ([r["open"]] if r["open"] else [])


def righe_spillo(regola: R.Regola, ruolo: str) -> list:
    """BTC 2018 e BTC IS senza lo spillo del 15/10/2018 (PREREG §8), con W3.2 nello stesso contesto a fianco."""
    out = []
    for p in ("2018", "IS"):
        v = R.run_senza_spillo(p, regola)
        b = R.run_senza_spillo(p, R.W32)
        out.append(dict(famiglia="F0", ruolo=ruolo + "_senza_spillo", **v, w32_fin=b["fin"], w32_dd=b["dd"], w32_rest=b["rest_med"],
                        w32_peggiore=b["peggiore"], w32_n=b["n"], w32_wr=b["wr"], rapporto=round(v["fin"] / b["fin"], 3),
                        ddgain=round(v["dd"] - b["dd"], 1), restgain=round(b["rest_med"] - v["rest_med"], 1)))
    return out


def differenze(asset: str, periodo: str, regola: R.Regola, senza_spillo: bool = False) -> list:
    """Operazioni che cambiano rispetto a W3.2: per ogni operazione di W3.2 in cui la variante ha un'uscita aggiunta (o
    operazioni diverse nella stessa finestra), capitale della variante e di W3.2 alla data d'uscita di W3.2 e differenza in $."""
    cx = R.contesto(asset, periodo)
    if senza_spillo:
        cx = dict(cx)
        H = cx["H"].copy()
        H[cx["idx"].get_loc(pd.Timestamp(R.SPILLO[0]))] = R.SPILLO[1]
        cx["H"] = H
    fin = R.finestre(asset, periodo) if regola.rientro == "N" else None
    v, b = R.simula(cx, regola, finestre=fin), R.simula(cx, R.W32)
    ev, eb, idx = v["equity"], b["equity"], cx["idx"]
    out = []
    for tb in tutte(b):
        a, z = tb["i_entry"], tb["i_exit"]
        dentro = [t for t in tutte(v) if a <= t["i_entry"] <= z]
        stessa = len(dentro) == 1 and dentro[0]["i_exit"] == z and abs(dentro[0]["pnl"] - tb["pnl"]) < 1e-9
        if stessa:
            continue
        prima = idx[a - 1] if a > cx["t0"] else None
        v0 = float(ev.loc[prima]) if prima is not None else 10000.0
        b0 = float(eb.loc[prima]) if prima is not None else 10000.0
        v1, b1 = float(ev.loc[idx[z]]), float(eb.loc[idx[z]])
        ops = []
        for t in dentro:
            us = "; ".join(f"{u[0]} {u[3]} a {u[1]:,.2f}" for u in t["uscite"]) or "aperta"
            ops.append(f"{t['side']} {t['entry']} a {t['entry_px']:,.2f} (expo {t['expo']}) → {us} [pnl {t['pnl'] * 100:+.1f}%]")
        out.append(dict(campione=f"{asset} {periodo}" + (" senza spillo" if senza_spillo else ""), regola=regola.nome,
                        w32=f"{tb['side']} {tb['entry']} a {tb['entry_px']:,.2f} (expo {tb['expo']}) → "
                            + (f"{tb['exit']} {tb['reason']} a {tb['exit_px']:,.2f}" if tb["exit"] else "aperta a fine campione")
                            + f" [pnl {tb['pnl'] * 100:+.1f}%]",
                        variante=" | ".join(ops) if ops else "nessuna operazione nella finestra",
                        w32_pnl_finestra=round((b1 / b0 - 1) * 100, 1), var_pnl_finestra=round((v1 / v0 - 1) * 100, 1),
                        w32_cap_prima=round(b0), var_cap_prima=round(v0), w32_cap_dopo=round(b1), var_cap_dopo=round(v1),
                        diff_dollari_finestra=round(v0 * (v1 / v0 - b1 / b0)),          # effetto della sola finestra sul capitale della variante
                        diff_dollari_cumulata=round(v1 - b1)))
    return out


def verifica_a_mano() -> None:
    """Ricalcolo indipendente (dalle candele del frame e dalle costanti di W3.2) di un'operazione stoppata: ETH long del 02–03/06/2024."""
    cx = R.contesto("ETH", "2021")
    v = R.simula(cx, VAR)
    t = next(t for t in tutte(v) if t["signal"] == "2024-06-02")
    f, W = cx["f"], R.W
    i0, i1 = t["i_entry"], t["i_exit"]
    px_in = cx["O"][i0] * (1 + W.SLIP)
    lvl = px_in * (1 - R.SL)
    primo = next(i for i in range(i0, len(cx["idx"])) if cx["Lo"][i] <= lvl)
    px_out = min(cx["O"][primo], lvl) * (1 - W.SLIP)
    print("\nVERIFICA A MANO · ETH long, segnale 2024-06-02")
    print(f"  ingresso {cx['idx'][i0].date()} apertura {cx['O'][i0]:.2f} × (1+{W.SLIP}) = {px_in:.2f}; livello −20% = {lvl:.2f}")
    print(f"  primo giorno con minimo ≤ livello: {cx['idx'][primo].date()} (O {cx['O'][primo]:.2f} H {cx['H'][primo]:.2f} "
          f"L {cx['Lo'][primo]:.2f} C {cx['C'][primo]:.2f}); prezzo eseguito min(O, livello) × (1−{W.SLIP}) = {px_out:.2f}")
    print(f"  motore: ingresso {t['entry']} a {t['px0']:.2f}, uscita {t['exit']} a {t['exit_px']:.2f} motivo {t['reason']}, expo {t['expo']}, pnl {t['pnl'] * 100:+.2f}%")
    print(f"  giorni precedenti: minimo più basso prima del tocco {cx['Lo'][i0:primo].min():.2f} (> livello: {cx['Lo'][i0:primo].min() > lvl})")
    # conto in $: capitale prima dell'ingresso, commissioni, funding
    e = v["equity"]
    cap0 = float(e.loc[cx["idx"][i0 - 1]])
    lt = t["expo"]
    fs = min(lt, 1.0) / lt
    fr = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP
    q = lt * cap0 / px_in                                  # (expo arrotondata a 3 cifre: scarto di qualche $)
    lordo = q * (px_out - px_in)
    comm = q * px_in * fr + q * px_out * fr
    print(f"  capitale prima {cap0:,.0f} $ · quantità {q:.4f} ETH · perdita lorda {lordo:,.0f} $ · commissioni {comm:,.0f} $ (tasso {fr}) · "
          f"netto {lordo - comm:,.0f} $ = {(lordo - comm) / cap0 * 100:+.2f}% · capitale dopo (motore) {float(e.loc[cx['idx'][i1]]):,.0f} $")
    b = R.base("ETH", "2021")
    tb = next(x for x in tutte(b) if x["signal"] == "2024-06-02")
    print(f"  W3.2: uscita {tb['exit']} a {tb['exit_px']:.2f} motivo {tb['reason']} pnl {tb['pnl'] * 100:+.2f}% (stop W3.2 quel giorno {tb.get('stop', float('nan')):.2f})")


def _dd(e: pd.Series) -> str:
    e = e.dropna()
    d = e / e.cummax() - 1
    t = d.idxmin()
    p = e.loc[:t].idxmax()
    return f"DD {d.min() * 100:.1f}% · picco {p.date()} ({e.loc[p]:,.0f} $) → minimo {t.date()} ({e.loc[t]:,.0f} $)"


def diagnostiche(righe_var: list) -> None:
    """Solo documentazione dei dubbi sul motore (nessun criterio, nessuna variante)."""
    print("\nDIAGNOSTICA 1 · rapporto di capitale NON arrotondato (R.tabella arrotonda a 3 cifre, R.giudica confronta con 0,90)")
    for r in righe_var:
        print(f"  {r['asset']:8s}{r['periodo']:5s} {r['fin']:>7,} / {r['w32_fin']:>7,} = {r['fin'] / r['w32_fin']:.5f} (in tabella {r['rapporto']:.3f})")
    print("\nDIAGNOSTICA 2 · dove cade il DD massimo")
    for a, p in R.CAMPIONI:
        for rg in (R.W32, VAR, *VICINI, RIENTRO_N):
            print(f"  {a} {p:4s} {rg.nome:14s} rientro {rg.rientro}: {_dd(R.run(a, p, rg, True)[1]['equity'])}")
    for p in ("2021", "OOS"):
        for rg in (R.W32, VAR, RIENTRO_N):
            print(f"  BTC+ETH {p:4s} {rg.nome:14s} rientro {rg.rientro}: {_dd(R.insieme(p, rg, True)[1]['equity'])}")
    print("\nDIAGNOSTICA 3 · prima operazione dei campioni OOS (ripartenza da flat il 01/01/2023) e operazione a cavallo nella corsa continua")
    for a in ("BTC", "ETH"):
        b, c = R.base(a, "OOS"), R.base(a, "2021")
        t = b["trades"][0]
        print(f"  {a} OOS: {t['side']} {t['entry']} a {t['entry_px']:,.2f} → {t['exit']} {t['reason']} pnl {t['pnl'] * 100:+.1f}%  ·  corsa continua: "
              + "; ".join(f"{x['side']} {x['entry']} → {x['exit']} {x['reason']} pnl {x['pnl'] * 100:+.1f}%" for x in c["trades"] if x["entry"] < "2023-01-02" <= x["exit"]))
    print("  OOS come FETTA della corsa continua dal 2021 (2023-01-01 → fine, ribasata a 10.000 $; fuori PREREG, solo diagnostica)")
    fette = {}
    for a in ("BTC", "ETH"):
        for rg in (R.W32, VAR, *VICINI):
            e = R.run(a, "2021", rg, True)[1]["equity"]
            e = e[e.index >= R.OOS_START]
            fette[(a, rg.nome)] = e / e.iloc[0] * 10000.0
            print(f"    {a} {rg.nome:14s} {R.metriche_eq(fette[(a, rg.nome)])}")
    for rg in (R.W32, VAR, *VICINI):
        print(f"    BTC+ETH {rg.nome:14s} {R.metriche_eq((fette[('BTC', rg.nome)] + fette[('ETH', rg.nome)]).dropna(), 20000.0)}")


def main() -> None:
    # ------------------------------------------------------------------ tabelle standard
    righe_var = R.tabella(VAR, "F0", "variante")
    righe_vic = [R.tabella(v, "F0", "vicino") for v in VICINI]
    righe_n = R.tabella(RIENTRO_N, "F0", "rientro_N")
    spillo = righe_spillo(VAR, "variante") + [x for v in VICINI for x in righe_spillo(v, "vicino")] + righe_spillo(RIENTRO_N, "rientro_N")
    tutte_righe = righe_var + [x for rv in righe_vic for x in rv] + righe_n + spillo
    df = pd.DataFrame(tutte_righe)
    df.to_csv(HERE / "ris_F0.csv", index=False)
    col = ["ruolo", "regola", "asset", "periodo", "fin", "w32_fin", "rapporto", "cagr", "dd", "w32_dd", "ddgain", "cd", "n", "w32_n", "wr", "w32_wr",
           "peggiore", "w32_peggiore", "rest_med", "w32_rest", "restgain", "uscite_agg", "op_toccate", "senza_migl_fin", "w32_senza_migl_fin",
           "senza_migl_dd", "w32_senza_migl_dd", "ridotto_r", "ridotto_fin", "ridotto_dd"]
    print(df[col].to_string(index=False))

    # ------------------------------------------------------------------ W3.2 e buy & hold a fianco (riferimenti)
    rif = [R.run(a, p, R.W32) for a, p in R.CAMPIONI] + [R.insieme(p, R.W32) for p in ("2021", "OOS")] + [R.buy_hold(a, p) for a, p in R.CAMPIONI]
    print("\nRIFERIMENTI\n" + pd.DataFrame(rif).to_string(index=False))

    # ------------------------------------------------------------------ giudizio a–e, g, h (f da fuori: Holm su 14 p)
    g = R.giudica(righe_var, righe_vic)
    print("\nGIUDIZIO F0 −20% (f = None: Holm nella sintesi):", g)
    # descrittivo: lo stesso giudizio per i vicini e per il rientro N (senza criterio e), non sono varianti
    for nome, rr in (("vicino −15%", righe_vic[0]), ("vicino −25%", righe_vic[1]), ("rientro N", righe_n)):
        print(f"   descrittivo {nome}:", R.giudica(rr))
    # dettaglio dei criteri (quali campioni falliscono)
    x = {(r["asset"], r["periodo"]): r for r in righe_var}
    print("\nDETTAGLIO CRITERI (variante)")
    for k, r in x.items():
        print(f"  {k[0]:8s}{k[1]:5s} rapporto {r['rapporto']:.3f} · ΔDD {r['ddgain']:+.1f} · Δrest {r['restgain']:+.1f} · peggiore {r['peggiore']} (W3.2 {r['w32_peggiore']}) · "
              f"toccate {r.get('op_toccate', '')} · senza migliore {r.get('senza_migl_fin', '')} vs {r.get('w32_senza_migl_fin', '')} (DD {r.get('senza_migl_dd', '')} vs {r.get('w32_senza_migl_dd', '')}) · "
              f"ridotto R {r['ridotto_r']} {r['ridotto_fin']} (DD {r['ridotto_dd']})")

    # ------------------------------------------------------------------ operazioni che cambiano rispetto a W3.2
    diff = []
    for regola in [VAR] + VICINI + [RIENTRO_N]:
        for a, p in R.CAMPIONI:
            diff += differenze(a, p, regola)
        for p in ("2018", "IS"):
            diff += differenze("BTC", p, regola, senza_spillo=True)
    dd = pd.DataFrame(diff)
    for _, r in dd.iterrows():
        print(f"\n[{r['regola']}] {r['campione']}\n   W3.2:     {r['w32']}\n   variante: {r['variante']}\n   finestra: W3.2 {r['w32_pnl_finestra']:+.1f}% · variante {r['var_pnl_finestra']:+.1f}% · "
              f"capitale dopo W3.2 {r['w32_cap_dopo']:,} $ · variante {r['var_cap_dopo']:,} $ · differenza della finestra {r['diff_dollari_finestra']:+,} $ · cumulata {r['diff_dollari_cumulata']:+,} $")

    verifica_a_mano()
    diagnostiche(righe_var)

    # ------------------------------------------------------------------ placebo (solo la variante)
    if "--no-placebo" not in sys.argv:
        p = R.placebo(VAR)
        pd.DataFrame([p]).to_csv(HERE / "placebo_F0.csv", index=False)
        print("\nPLACEBO:", p)


if __name__ == "__main__":
    main()
