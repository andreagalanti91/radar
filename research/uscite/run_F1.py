"""uscite · fase 2 · famiglia F1 (prese di profitto parziali a scalini) — PREREG.md §4–§7, §9.

Varianti: F1-G1 (1/3 a +10%, 1/3 a +20%, resto W3.2) e F1-G2 (25% a +10/+15/+20/+30%), entrambe con lo stop −20% (F0).
Vicini: livelli ×0,75 e ×1,25. Sensibilità: senza F0, rientro N, senza lo spillo del 15/10/2018.
Usa solo `regole.py` (nessuna regola o soglia nuova). Scrive ris_F1.csv e placebo_F1.csv; il dettaglio (contributo di ogni
scalino, operazioni aiutate/costate, verifica a mano) va su stdout ed è riportato in note_F1.md.

    python3 run_F1.py            # ~1–2 minuti
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import regole as R  # noqa: E402

pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_rows", 400)
VAR = {"G1": R.F1("G1"), "G2": R.F1("G2")}
S3 = [("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021")]
CRIT = "abcdefgh"


def fmt(df: pd.DataFrame) -> str:
    return df.to_string(index=False)


# ------------------------------------------------------------------ 1. tabelle standard (ris_F1.csv) e giudizio
def righe_famiglia():
    righe, giud = [], {}
    for g, reg in VAR.items():
        var = R.tabella(reg, "F1", "variante")
        vic = [R.tabella(R.F1(g, scala=s), "F1", "vicino") for s in (0.75, 1.25)]
        sf0 = R.tabella(R.senza_f0(reg), "F1", "senza_f0")
        rn = R.tabella(R.con_rientro(reg, "N"), "F1", "rientro_N")
        giud[reg.nome] = R.giudica(var, vic)
        # descrittivi: gli stessi criteri (senza e) applicati a vicini e sensibilità
        for rr in vic + [sf0, rn]:
            giud[rr[0]["regola"]] = R.giudica(rr)
        righe += var + vic[0] + vic[1] + sf0 + rn
        # sensibilità «senza spillo» (PREREG §8): BTC dal 2018 e BTC IS, riferimento W3.2 nello stesso contesto
        for per in ("2018", "IS"):
            for regola, ruolo in ((reg, "senza_spillo"), (R.F0(), "senza_spillo_rif_F0")):
                v, b = R.run_senza_spillo(per, regola), R.run_senza_spillo(per, R.W32)
                if ruolo.endswith("F0") and g != "G1":
                    continue
                righe.append(dict(famiglia="F1", ruolo=ruolo, **v, w32_fin=b["fin"], w32_dd=b["dd"], w32_rest=b["rest_med"],
                                  w32_peggiore=b["peggiore"], w32_n=b["n"], w32_wr=b["wr"], rapporto=round(v["fin"] / b["fin"], 3),
                                  ddgain=round(v["dd"] - b["dd"], 1), restgain=round(b["rest_med"] - v["rest_med"], 1)))
    return righe, giud


# ------------------------------------------------------------------ 2. contributo di ogni scalino (contabilità sulle operazioni)
def scalini(asset: str, periodo: str, reg: R.Regola) -> pd.DataFrame:
    """Per ogni presa eseguita: prezzo della presa contro il prezzo a cui la stessa quota sarebbe uscita con il solo F0
    (stessa operazione, stessa data d'ingresso). punti = quota × (movimento della presa − movimento d'uscita di F0), in punti
    di prezzo sull'intera posizione; cap = punti × esposizione (punti di capitale dell'operazione); usd = cap × capitale
    della variante all'ingresso. Le operazioni che esistono solo nella variante (rientri dopo la chiusura a +30%) vanno nella
    riga «rientri» con il loro risultato intero."""
    v = R.run(asset, periodo, reg, True)[1]
    f0 = R.run(asset, periodo, R.F0() if reg.sl is not None else R.W32, True)[1]
    rif = {(t["entry"], t["side"]): t for t in R._tutte(f0)}
    out = []
    for t in R._tutte(v):
        sg = 1 if t["side"] == "long" else -1
        eq0 = t["eq0"] * 10000.0
        ref = rif.get((t["entry"], t["side"]))
        if ref is None:
            out.append(dict(asset=asset, periodo=periodo, entry=t["entry"], side=t["side"], scalino="rientri", data=t["exit"] or "aperta",
                            px=np.nan, quota=1.0, mov=round(t["real"] * 100, 1), mov_f0=np.nan, punti=np.nan,
                            cap=round(t["pnl"] * 100, 2), usd=round(t["pnl"] * eq0)))
            continue
        k = 0
        for (d, px, q, mot) in t["uscite"]:
            if mot != "tp":
                continue
            k += 1
            mv = (px / t["px0"] - 1) * sg
            pt = abs(q) * (mv - ref["real"])
            out.append(dict(asset=asset, periodo=periodo, entry=t["entry"], side=t["side"], scalino=f"presa {k}", data=d, px=px,
                            quota=round(abs(q), 4), mov=round(mv * 100, 1), mov_f0=round(ref["real"] * 100, 1),
                            punti=round(pt * 100, 2), cap=round(pt * t["expo"] * 100, 2), usd=round(pt * t["expo"] * eq0)))
    return pd.DataFrame(out)


def riepilogo_scalini(reg: R.Regola) -> pd.DataFrame:
    rr = []
    for a, p in S3 + [("BTC", "OOS"), ("ETH", "OOS")]:
        d = scalini(a, p, reg)
        for s, x in d.groupby("scalino"):
            pres = x[x.scalino != "rientri"]
            rr.append(dict(regola=reg.nome, campione=f"{a} {p}", scalino=s, n=len(x),
                           aiuta=int((x["cap"] > 0).sum()), costa=int((x["cap"] < 0).sum()),
                           punti_prezzo=round(float(pres["punti"].sum()), 1) if len(pres) else np.nan,
                           punti_capitale=round(float(x["cap"].sum()), 1), usd=int(x["usd"].sum()),
                           mediana_cap=round(float(x["cap"].median()), 2)))
    return pd.DataFrame(rr)


# ------------------------------------------------------------------ 3. operazioni aiutate / costate (equity, per finestra)
def per_operazione(asset: str, periodo: str, reg: R.Regola, rif: R.Regola) -> pd.DataFrame:
    """Linea del tempo divisa agli ingressi del riferimento (W3.2 o F0): il tratto j va dall'ingresso j (chiusura del giorno
    prima) al giorno prima dell'ingresso j+1. g = crescita del capitale nel tratto. diff_pt = (g_var − g_rif) × 100;
    usd = capitale del riferimento all'ingresso × (g_var − g_rif) (differenza a pari capitale); dlog somma esattamente a
    ln(finale variante / finale riferimento)."""
    v = R.run(asset, periodo, reg, True)[1]
    b = R.run(asset, periodo, rif, True)[1]
    ev, eb = v["equity"].dropna(), b["equity"].dropna()
    idx = eb.index
    tr = R._tutte(b)
    tagli = [idx.get_loc(pd.Timestamp(t["entry"])) for t in tr]
    out = []
    for j, t in enumerate(tr):
        a = tagli[j] - 1
        z = (tagli[j + 1] - 1) if j + 1 < len(tr) else len(idx) - 1
        e0v, e0b = (ev.iloc[a], eb.iloc[a]) if a >= 0 else (10000.0, 10000.0)
        gv, gb = ev.iloc[z] / e0v, eb.iloc[z] / e0b
        out.append(dict(asset=asset, periodo=periodo, entry=t["entry"], side=t["side"], uscita_rif=t["exit"] or "aperta",
                        motivo_rif=t["reason"], mfe=round(t["mfe"] * 100, 1), mov_rif=round(t["real"] * 100, 1),
                        g_rif=round((gb - 1) * 100, 1), g_var=round((gv - 1) * 100, 1), diff_pt=round((gv - gb) * 100, 1),
                        cap_rif=round(e0b), usd=round(e0b * (gv - gb)), dlog=round(float(np.log(gv / gb)) * 100, 1)))
    return pd.DataFrame(out)


# ------------------------------------------------------------------ 4. verifica a mano di un'operazione con presa parziale
def verifica_a_mano(asset="BTC", periodo="2021", entry="2021-02-01", reg=None):
    """Ricalcolo indipendente dal motore (solo candele e costanti di radar.weekly): BTC, ingresso long dell'01/02/2021, F1-G1."""
    reg = reg or VAR["G1"]
    cx = R.contesto(asset, periodo)
    r = R.run(asset, periodo, reg, True)[1]
    t = next(x for x in R._tutte(r) if x["entry"] == entry)
    W = R.W
    idx, O, H, Lo, C = cx["idx"], cx["O"], cx["H"], cx["Lo"], cx["C"]
    i0 = idx.get_loc(pd.Timestamp(entry))
    out = [f"VERIFICA A MANO · {asset} dal {periodo} · {reg.nome} · ingresso {entry} ({t['side']})"]
    px0 = O[i0] * (1 + W.SLIP)
    eq0 = float(r["equity"].iloc[r["equity"].index.get_loc(pd.Timestamp(entry)) - 1])
    wk = cx["w"].loc[pd.Timestamp(t["signal"])]
    stop_dist = W.STOP_K * float(wk["atr"]) / float(wk["close"])
    lt = min(1.0, W.R_LONG / stop_dist)        # esposizione di W3.2: rischio 25% allo stop iniziale (2,5 ATR settimanali)
    q0 = lt * eq0 / px0
    out.append(f"  settimana del segnale {t['signal']}: chiusura {wk['close']:,.2f}, ATR {wk['atr']:,.2f} → stop iniziale a {stop_dist:.2%}"
               f" → esposizione {W.R_LONG:.2f} / {stop_dist:.4f} = {lt:.4f}")
    out.append(f"  apertura {O[i0]:,.2f} → prezzo d'ingresso {px0:,.2f} (slittamento {W.SLIP:.1%}); capitale {eq0:,.2f} $"
               f" → quantità {q0:.6f} BTC = {q0 * px0:,.2f} $ (motore: px0 {t['px0']:,.2f}, q0 {t['q0'] * 10000:.6f})")
    usd_tot = 0.0
    for k, (lv, qf) in enumerate(reg.tp):
        lvl = px0 * (1 + lv)
        j = next(i for i in range(i0, len(idx)) if H[i] >= lvl)
        fill = max(O[j], lvl) * (1 - W.SLIP)
        dq = qf * q0
        lordo = dq * (fill - px0)
        fee = dq * fill * W.FEE_SPOT            # long ≤ 1x = spot
        usd_tot += lordo - fee
        mot = [u for u in t["uscite"] if u[3] == "tp"][k]
        out.append(f"  presa {k + 1}: livello +{lv:.0%} = {lvl:,.2f}; primo giorno con massimo ≥ livello: {idx[j].date()} (O {O[j]:,.2f} H {H[j]:,.2f} L {Lo[j]:,.2f});"
                   f" eseguito {fill:,.2f}; quota {qf:.4f} = {dq:.6f} BTC; utile lordo {lordo:,.2f} $, commissione {fee:,.2f} $"
                   f" | motore: {mot[0]} a {mot[1]:,.2f}, quota {mot[2]}")
    ult = t["uscite"][-1]
    resto = q0 - sum(qf for _, qf in reg.tp) * q0
    lordo = resto * (ult[1] - px0)
    fee = resto * ult[1] * W.FEE_SPOT
    usd_tot += lordo - fee
    ing_fee = q0 * px0 * W.FEE_SPOT
    out.append(f"  resto {resto:.6f} BTC uscito il {ult[0]} a {ult[1]:,.2f} ({ult[3]}): utile lordo {lordo:,.2f} $, commissione {fee:,.2f} $")
    out.append(f"  somma delle tre uscite {usd_tot:,.2f} $ − commissione d'ingresso {ing_fee:,.2f} $ = {usd_tot - ing_fee:,.2f} $"
               f" = {(usd_tot - ing_fee) / eq0:+.2%} del capitale | motore: pnl {t['pnl']:+.2%} = {t['pnl'] * eq0:,.2f} $"
               f" (long spot: nessun funding)")
    b = next(x for x in R._tutte(R.run(asset, periodo, R.W32, True)[1]) if x["entry"] == entry)
    out.append(f"  W3.2 sulla stessa operazione: uscita {b['exit']} a {b['exit_px']:,.2f}, pnl {b['pnl']:+.2%}; movimento realizzato"
               f" variante {t['real']:+.1%} contro {b['real']:+.1%}; MFE {t['mfe']:.1%}")
    return "\n".join(out)


# ------------------------------------------------------------------ 5. restituzione riferita all'operazione ORIGINALE (descrittivo)
def restituzione_originale(asset: str, periodo: str, reg: R.Regola) -> dict:
    """Dubbio di misura: `restituzione` usa il MFE dell'operazione della variante, che un'uscita totale tronca (G2 chiude a +30%).
    Qui, per ogni operazione di W3.2 con MFE ≥ 10%: (MFE di W3.2 − crescita del capitale della variante nel tratto / esposizione)
    non è calcolabile in modo pulito; si usa il movimento realizzato pesato per quota della prima operazione della variante con
    la stessa data d'ingresso, contro il MFE dell'operazione di W3.2. Solo descrittivo."""
    v = {(t["entry"], t["side"]): t for t in R._tutte(R.run(asset, periodo, reg, True)[1])}
    q = []
    for t in R._tutte(R.run(asset, periodo, R.W32, True)[1]):
        x = v.get((t["entry"], t["side"]))
        if x is not None and t["mfe"] >= 0.10:
            q.append((t["mfe"] - x["real"]) / t["mfe"])
    return dict(n=len(q), rest_orig=round(float(np.median(q)) * 100, 1) if q else np.nan)


def main():
    righe, giud = righe_famiglia()
    df = pd.DataFrame(righe)
    df.to_csv(HERE / "ris_F1.csv", index=False)
    cols = ["ruolo", "regola", "asset", "periodo", "fin", "w32_fin", "rapporto", "cagr", "dd", "w32_dd", "ddgain", "cd", "mar", "n", "w32_n",
            "wr", "w32_wr", "peggiore", "w32_peggiore", "rest_med", "w32_rest", "restgain", "uscite_agg", "op_toccate",
            "senza_migl_fin", "w32_senza_migl_fin", "senza_migl_dd", "w32_senza_migl_dd", "ridotto_r", "ridotto_fin", "ridotto_dd"]
    print("=== TABELLA STANDARD (ris_F1.csv) ===")
    print(fmt(df[cols]))

    print("\n=== GIUDIZIO a–h (f = placebo + Holm: dalla sintesi; e solo per le varianti) ===")
    g = pd.DataFrame([dict(regola=k, **v) for k, v in giud.items()])
    print(fmt(g))

    print("\n=== RIFERIMENTI: W3.2, F0 da solo, buy & hold ===")
    rif = []
    for a, p in R.CAMPIONI:
        rif += [R.run(a, p, R.W32), R.run(a, p, R.F0()), R.buy_hold(a, p)]
    for p in ("2021", "OOS"):
        rif += [R.insieme(p, R.W32), R.insieme(p, R.F0())]
    print(fmt(pd.DataFrame(rif)))

    print("\n=== PLACEBO (1.000 estrazioni, seme 20261204; CAGR/DD dell'insieme in OOS) ===")
    pl = pd.DataFrame([R.placebo(reg) for reg in VAR.values()])
    pl["soglia_holm_min"] = 0.05 / R.M_HOLM
    pl.to_csv(HERE / "placebo_F1.csv", index=False)
    print(fmt(pl))

    for reg in VAR.values():
        print(f"\n=== CONTRIBUTO DI OGNI SCALINO · {reg.nome} (contro il solo F0, stessa operazione) ===")
        print(fmt(riepilogo_scalini(reg)))
    for reg in VAR.values():
        for a, p in S3:
            print(f"\n--- prese · {reg.nome} · {a} dal {p} ---")
            print(fmt(scalini(a, p, reg)))

    for reg in VAR.values():
        for a, p in S3:
            for rif_, nm in ((R.W32, "W3.2"), (R.F0(), "F0")):
                if nm == "F0" and (a, p) == ("BTC", "2021"):
                    continue                                    # F0 non scatta mai su BTC dal 2021: uguale a W3.2
                d = per_operazione(a, p, reg, rif_)
                print(f"\n--- per operazione · {reg.nome} contro {nm} · {a} dal {p} · somma dlog {d['dlog'].sum():.1f} · somma usd {d['usd'].sum():,.0f} ---")
                print(fmt(d))

    print("\n=== RESTITUZIONE RIFERITA AL MFE DELL'OPERAZIONE ORIGINALE DI W3.2 (descrittivo, dubbio di misura) ===")
    rr = []
    for nm, reg in [("W3.2", R.W32), ("F0", R.F0())] + [(r.nome, r) for r in VAR.values()]:
        for a, p in S3:
            rr.append(dict(regola=nm, campione=f"{a} {p}", rest_motore=R.run(a, p, reg)["rest_med"], **restituzione_originale(a, p, reg)))
    print(fmt(pd.DataFrame(rr)))

    print()
    print(verifica_a_mano())


if __name__ == "__main__":
    main()
