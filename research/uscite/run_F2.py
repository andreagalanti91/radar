"""uscite · FASE 2 · famiglia F2 (stop a scalini / guadagno protetto sulla miglior chiusura), PREREG.md §4–§7, §9.

Ordine obbligatorio (due passi separati, il secondo legge la scelta scritta dal primo):
  python3 run_F2.py is    → griglia A {15, 20, 30} × d {10, 15, 20} (d ≤ A) sul SOLO IS (BTC 2018–2022, ETH 2021–2022),
                            scelta con R.scegli_f2 (deterministica) → ris_F2_IS.csv
  python3 run_F2.py oos   → OOS e periodo intero per la SOLA configurazione scelta (variante); vicini di griglia, esempio
                            dell'incarico, senza F0, rientro N, senza lo spillo del 15/10/2018; le altre configurazioni della
                            griglia con ruolo «a_posteriori» (non utilizzabili per scegliere); placebo; criteri a–h
                            → ris_F2.csv, placebo_F2.csv, out di testo su stdout (base di note_F2.md)

Nessuna regola è definita qui: tutto passa da `regole.py` (import regole as R), che non si modifica.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import regole as R

HERE = Path(__file__).resolve().parent
F_IS, F_RIS, F_PLA = HERE / "ris_F2_IS.csv", HERE / "ris_F2.csv", HERE / "placebo_F2.csv"
AS, DS = (0.15, 0.20, 0.30), (0.10, 0.15, 0.20)
pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_rows", 200)


def vicini_griglia(c: tuple) -> list:
    """Configurazioni adiacenti della griglia (A o d adiacente), come in R.scegli_f2."""
    ia, id_ = AS.index(c[0]), DS.index(c[1])
    v = [(AS[j], c[1]) for j in (ia - 1, ia + 1) if 0 <= j < 3] + [(c[0], DS[j]) for j in (id_ - 1, id_ + 1) if 0 <= j < 3]
    return [x for x in v if x in R.F2_GRIGLIA]


# ====================================================================================== passo 1: solo IS
def passo_is() -> None:
    scelta, df = R.scegli_f2()
    selezionabile = bool(df["stabile"].any())
    df["scelta"] = [(a, d) == scelta for a, d in zip(df["A"], df["d"])]
    df["selezionabile_in_IS"] = selezionabile
    df["vicini_ammissibili"] = [f"{sum(bool(df[(df.A == v[0]) & (df.d == v[1])]['ammissibile'].iloc[0]) for v in vicini_griglia((a, d)))}/{len(vicini_griglia((a, d)))}"
                                for a, d in zip(df["A"], df["d"])]
    # descrittivo, sempre e solo IS: operazioni, uscite aggiunte, WR; e la stessa mappa senza lo spillo Binance del 15/10/2018
    # (PREREG §8: lo stop di quel giorno dipende dalla borsa). NON cambia la scelta: la scelta è quella di R.scegli_f2.
    f0_ss = R.run_senza_spillo("IS", R.F0())
    for k, (a, d) in enumerate(zip(df["A"], df["d"])):
        reg = R.F2(a, d)
        for asset in ("BTC", "ETH"):
            m, r = R.run(asset, "IS", reg, True)
            tr = r["trades"] + ([r["open"]] if r["open"] else [])
            df.loc[k, f"{asset}_n"] = m["n"]
            df.loc[k, f"{asset}_wr"] = m["wr"]
            df.loc[k, f"{asset}_scal"] = sum(1 for t in tr for u in t["uscite"] if u[3] == "scal")
            df.loc[k, f"{asset}_sl"] = sum(1 for t in tr for u in t["uscite"] if u[3] == "sl")
        ss = R.run_senza_spillo("IS", reg)
        df.loc[k, "BTC_rapporto_senza_spillo"] = round(ss["fin"] / f0_ss["fin"], 3)
        df.loc[k, "BTC_ddgain_senza_spillo"] = round(ss["dd"] - f0_ss["dd"], 1)
        df.loc[k, "BTC_restgain_senza_spillo"] = round(f0_ss["rest_med"] - ss["rest_med"], 1)
        df.loc[k, "BTC_ammissibile_senza_spillo"] = bool(ss["fin"] / f0_ss["fin"] >= 0.90 and ss["peggiore"] >= f0_ss["peggiore"] - 0.5)
    rif = []
    for asset in ("BTC", "ETH"):
        for nome, reg in (("W3.2", R.W32), ("F0", R.F0())):
            rif.append(R.run(asset, "IS", reg))
    rif.append(f0_ss)
    df.to_csv(F_IS, index=False)
    print("GRIGLIA F2 IN IS (riferimento della scelta = F0 da solo; BTC 2018–2022, ETH 2021–2022)")
    print(df.to_string(index=False))
    print("\nRIFERIMENTI IS")
    print(pd.DataFrame(rif).to_string(index=False))
    print(f"\nSCELTA di R.scegli_f2: A = {scelta[0]:.0%}, d = {scelta[1]:.0%} · " +
          ("selezionata in zona stabile" if selezionabile else "NON SELEZIONABILE IN IS: si giudica l'esempio dell'incarico (+20%/−15%)"))
    print(f"scritto {F_IS.name}")


# ====================================================================================== passo 2: OOS e periodo intero
def leggi_scelta() -> tuple:
    if not F_IS.exists():
        sys.exit("manca ris_F2_IS.csv: eseguire prima `python3 run_F2.py is`")
    df = pd.read_csv(F_IS)
    s = df[df["scelta"]]
    assert len(s) == 1, "la tabella IS deve contenere una sola scelta"
    return (float(s["A"].iloc[0]), float(s["d"].iloc[0])), bool(s["selezionabile_in_IS"].iloc[0]), df


def episodi(asset: str, periodo: str, reg: R.Regola) -> pd.DataFrame:
    """Confronto per episodio: dall'ingresso di un'operazione di W3.2 all'ingresso della successiva (copre tutti i giorni).
    Rendimento del conto nell'episodio per W3.2, F0, F2 con rientro A (primario) e F2 con rientro N (uscita e basta).
    Differenze in $ sul capitale che W3.2 aveva all'ingresso dell'episodio in questo backtest (e in punti di capitale).
    «scalino» = F2 rientro N − W3.2 (effetto dell'uscita da sola); «rientro» = F2 rientro A − F2 rientro N."""
    cx = R.contesto(asset, periodo)
    idx, t0 = cx["idx"], cx["t0"]
    b = R.base(asset, periodo)
    corse = {"w": b, "f0": R.run(asset, periodo, R.F0(), True)[1], "v": R.run(asset, periodo, reg, True)[1],
             "n": R.run(asset, periodo, R.con_rientro(reg, "N"), True)[1]}
    tb = b["trades"] + ([b["open"]] if b["open"] else [])
    tv = corse["v"]["trades"] + ([corse["v"]["open"]] if corse["v"]["open"] else [])
    eq = {k: x["equity"].reindex(idx).to_numpy(float) for k, x in corse.items()}

    def rend(k, a, z):
        prima = eq[k][a - 1] if a - 1 >= t0 else 10000.0
        return eq[k][z] / prima - 1, prima

    out = []
    for j, t in enumerate(tb):
        a = t["i_entry"]
        z = tb[j + 1]["i_entry"] - 1 if j + 1 < len(tb) else len(idx) - 1
        (rw, cap), rf, rv, rn = rend("w", a, z), rend("f0", a, z)[0], rend("v", a, z)[0], rend("n", a, z)[0]
        miei = [x for x in tv if a <= x["i_entry"] <= z]
        agg = [(x["entry"], x["side"], x["px0"], u) for x in miei for u in x["uscite"] if u[3] in ("scal", "sl")]
        if not agg:
            continue
        out.append(dict(asset=asset, w32_ingresso=t["entry"], lato=t["side"], w32_px=t["entry_px"],
                        w32_uscita=t["exit"] or "aperta", w32_motivo=t["reason"], w32_mov=round(t["move"] * 100, 1),
                        w32_mfe=round(t["mfe"] * 100, 1), cap_w32=round(cap),
                        rend_w32=round(rw * 100, 1), rend_f0=round(rf * 100, 1), rend_f2A=round(rv * 100, 1), rend_f2N=round(rn * 100, 1),
                        diff_A_usd=round((rv - rw) * cap), diff_A_vs_f0_usd=round((rv - rf) * cap),
                        scalino_usd=round((rn - rw) * cap), rientro_usd=round((rv - rn) * cap),
                        ha_scal=any(u[3] == "scal" for *_, u in agg), ha_sl=any(u[3] == "sl" for *_, u in agg),
                        uscite_f2=" | ".join(f"{u[3]} {u[0]} a {u[1]:,.0f} ({(u[1] / px - 1) * (1 if lato == 'long' else -1) * 100:+.1f}% da {px:,.0f})"
                                             for e, lato, px, u in agg),
                        rientri=" | ".join(f"{x['entry']} a {x['entry_px']:,.0f} → {x['exit'] or 'aperta'} {x['reason']} {x['move'] * 100:+.1f}%" for x in miei[1:])))
    return pd.DataFrame(out)


def verifica_a_mano(asset: str, periodo: str, ingresso: str, A: float, d: float) -> None:
    """Ricalcolo indipendente dal motore (solo candele del frame e aritmetica) di un'operazione uscita per scalino."""
    cx = R.contesto(asset, periodo)
    f = cx["f"]
    v = R.run(asset, periodo, R.F2(A, d), True)[1]
    t = next(x for x in v["trades"] if x["entry"] == ingresso)
    sg = 1 if t["side"] == "long" else -1
    px0 = t["px0"]
    print(f"-- {asset} {t['side']} entrata {ingresso} a {px0:,.2f} (apertura {f.loc[ingresso, 'open']:,.2f} × (1 {'+' if sg > 0 else '−'} 0,1%)); motore: uscite {t['uscite']}")
    best, liv, s = float(f.loc[ingresso, "open"]), None, 0.10
    for day, r in f.loc[ingresso:].iterrows():
        if liv is not None and ((sg > 0 and r["low"] <= liv) or (sg < 0 and r["high"] >= liv)):
            px = (min(r["open"], liv) if sg > 0 else max(r["open"], liv)) * (1 - 0.001 * sg)
            print(f"   {day.date()}  O {r['open']:,.2f} H {r['high']:,.2f} L {r['low']:,.2f} C {r['close']:,.2f} → tocca {liv:,.2f}: uscita a {px:,.2f} "
                  f"({(px / px0 - 1) * sg * 100:+.2f}% dall'ingresso)")
            break
        best = max(best, r["close"]) if sg > 0 else min(best, r["close"])
        g = (best / px0 - 1) * sg
        if g >= A:
            k = int(np.floor((g - A) / s + 1e-9))
            nuovo = px0 * (1 + (A + k * s - d) * sg)
            if liv is None or (sg > 0 and nuovo > liv) or (sg < 0 and nuovo < liv):
                liv = nuovo
                print(f"   {day.date()}  C {r['close']:,.2f} = miglior chiusura {g * 100:+.1f}% ≥ scalino +{(A + k * s) * 100:.0f}% → stop a +{(A + k * s - d) * 100:.0f}% = {liv:,.2f} da domani")


def oggi(A: float, d: float) -> None:
    """Solo informativo: dove starebbe lo stop sulle due posizioni aperte (prezzi d'ingresso reali indicati dall'incarico).
    Miglior chiusura: frame congelato fino al 24/11 + data/perp.csv, data/eth_perp.csv per i giorni successivi (l'ultimo può essere provvisorio)."""
    s = 0.10
    for asset, px0, file in (("BTC", 65286.0, "perp.csv"), ("ETH", 2125.0, "eth_perp.csv")):
        ap = R.base(asset, "2021")["open"]
        f = R.contesto(asset, "2021")["f"]
        c = f.loc[ap["entry"]:, "close"]
        nuovi = pd.read_csv(R.ROOT / "data" / file, parse_dates=["date"]).set_index("date")
        nuovi = nuovi[nuovi.index > c.index[-1]]
        tutte = pd.concat([c, nuovi["close"]])
        best, ult = float(tutte.min()), float(tutte.iloc[-1])
        g = 1 - best / px0
        k = int(np.floor((g - A) / s + 1e-9)) if g >= A else None
        stop = px0 * (1 - (A + k * s - d)) if k is not None else None
        print(f"-- {asset} short da {px0:,.0f} $ (motore: ingresso {ap['entry']} a {ap['entry_px']:,.2f}, stop/trailing di W3.2 al 24/11 {ap['stop']:,.0f} $) · "
              f"dati fino al {tutte.index[-1].date()} (fonte ultimo giorno: {nuovi['source'].iloc[-1] if len(nuovi) else 'frame'}) · ultima chiusura {ult:,.0f} ({(1 - ult / px0) * 100:+.1f}%) · "
              f"miglior chiusura {best:,.0f} del {tutte.idxmin().date()} ({g * 100:+.1f}%)")
        print(f"   stop −20% (F0): {px0 * 1.2:,.0f} $ · primo scalino: chiusura ≤ {px0 * (1 - A):,.0f} $ (+{A:.0%}) → stop a {px0 * (1 - A + d):,.0f} $ (+{A - d:.0%}); "
              f"poi chiusura ≤ {px0 * (1 - A - s):,.0f} $ → stop a {px0 * (1 - A - s + d):,.0f} $ · "
              + (f"OGGI lo stop a scalini sarebbe a {stop:,.0f} $" if stop else "OGGI nessuno scalino attivo: resta lo stop di W3.2 (e il −20%)"))


def passo_oos() -> None:
    scelta, selezionabile, tab_is = leggi_scelta()
    sel = R.F2(*scelta)
    print(f"CONFIGURAZIONE GIUDICATA (da ris_F2_IS.csv): {sel.nome} · " + ("scelta in IS" if selezionabile else "NON selezionabile in IS (esempio)"))
    vic = vicini_griglia(scelta)
    righe = R.tabella(sel, "F2", "variante")
    righe_vic = [R.tabella(R.F2(*c), "F2", "vicino") for c in vic]
    tutte = list(righe) + [r for rv in righe_vic for r in rv]
    if R.F2_ESEMPIO != scelta and R.F2_ESEMPIO not in vic:
        tutte += R.tabella(R.F2(), "F2", "esempio")
    tutte += R.tabella(R.senza_f0(sel), "F2", "senza_f0")
    tutte += R.tabella(R.con_rientro(sel, "N"), "F2", "rientro_N")
    for c in R.F2_GRIGLIA:                                     # resto della griglia: a posteriori, NON utilizzabile per scegliere
        if c != scelta and c not in vic and c != R.F2_ESEMPIO:
            tutte += R.tabella(R.F2(*c), "F2", "a_posteriori")
    for per in ("2018", "IS"):                                  # sensibilità: senza lo spillo Binance del 15/10/2018
        for reg in (R.W32, R.F0(), sel, R.con_rientro(sel, "N")):
            tutte.append(dict(famiglia="F2", ruolo="senza_spillo", **R.run_senza_spillo(per, reg)))
    for a, p in R.CAMPIONI:
        tutte.append(dict(famiglia="F2", ruolo="buy_hold", **R.buy_hold(a, p)))
    for a, p in R.CAMPIONI:                                     # F0 da solo: riferimento marginale (stesso motore; la famiglia F0 ha il suo file)
        tutte.append(dict(famiglia="F2", ruolo="rif_F0", **R.run(a, p, R.F0())))
    for p in ("2021", "OOS"):
        tutte.append(dict(famiglia="F2", ruolo="rif_F0", **R.insieme(p, R.F0())))
    f0n = R.F0(rientro="N")                                     # riferimento marginale della riga «rientro_N» (variante dell'agente F0)
    for a, p in R.CAMPIONI:
        tutte.append(dict(famiglia="F2", ruolo="rif_F0_rientro_N", **R.run(a, p, f0n)))
    for p in ("2021", "OOS"):
        tutte.append(dict(famiglia="F2", ruolo="rif_F0_rientro_N", **R.insieme(p, f0n)))
    df = pd.DataFrame(tutte)
    df.to_csv(F_RIS, index=False)

    col = ["ruolo", "regola", "asset", "periodo", "fin", "cagr", "dd", "cd", "n", "wr", "peggiore", "rest_med", "uscite_agg", "op_toccate",
           "w32_fin", "w32_dd", "w32_rest", "rapporto", "ddgain", "restgain", "senza_migl_fin", "w32_senza_migl_fin", "ridotto_r", "ridotto_fin"]
    print("\nRISULTATI (10.000 $ per conto; insieme = 20.000 $)")
    print(df[col].to_string(index=False))

    g = R.giudica(righe, righe_vic)
    print("\nCRITERI a–h (R.giudica; f = placebo + Holm, si chiude nella sintesi):", json.dumps({k: (None if v is None else bool(v)) for k, v in g.items()}))
    for c, rv in zip(vic, righe_vic):
        gv = R.giudica(rv)
        print(f"   vicino +{c[0]:.0%}/−{c[1]:.0%}:", json.dumps({k: (None if v is None else bool(v)) for k, v in gv.items()}))

    gn = R.giudica([r for r in tutte if r["ruolo"] == "rientro_N"])
    print("   sensibilità rientro N (descrittivo, non è la variante):", json.dumps({k: (None if v is None else bool(v)) for k, v in gn.items()}))

    pl = R.placebo(sel)
    pl.update(A=scelta[0], d=scelta[1], selezionabile_in_IS=selezionabile, soglia_holm_primo=0.05 / R.M_HOLM)
    pd.DataFrame([pl]).to_csv(F_PLA, index=False)
    print("\nPLACEBO (1.000 estrazioni di livelli a caso per operazione, seme 20261204; CAGR/DD dell'insieme in OOS):", json.dumps(pl))

    print("\nEPISODI CON USCITE AGGIUNTE (dall'ingresso di W3.2 all'ingresso successivo; $ sul capitale di W3.2 all'ingresso dell'episodio)")
    for a, p in (("BTC", "2018"), ("ETH", "2021")):
        e = episodi(a, p, sel)
        sc = e[e["ha_scal"]]
        print(f"-- {a} dal {p}: episodi con scalino {len(sc)} · scalino da solo (rientro N − W3.2): {int((sc['scalino_usd'] > 0).sum())} meglio, "
              f"{int((sc['scalino_usd'] < 0).sum())} peggio, somma {sc['scalino_usd'].sum():+,.0f} $ · rientri (A − N): somma {sc['rientro_usd'].sum():+,.0f} $ · "
              f"totale A − W3.2 su tutti gli episodi toccati {e['diff_A_usd'].sum():+,.0f} $ (vs F0 {e['diff_A_vs_f0_usd'].sum():+,.0f} $)")
        print(e.drop(columns=["asset", "ha_scal", "ha_sl"]).to_string(index=False))

    print("\nVERIFICA A MANO (ricalcolo indipendente dal motore)")
    verifica_a_mano("BTC", "2021", "2021-08-02", *scelta)
    verifica_a_mano("ETH", "2021", "2025-02-03", *scelta)

    print("\nOGGI (solo informativo)")
    oggi(*scelta)


if __name__ == "__main__":
    passo = sys.argv[1] if len(sys.argv) > 1 else ""
    if passo == "is":
        passo_is()
    elif passo == "oos":
        passo_oos()
    else:
        sys.exit("uso: python3 run_F2.py is | oos   (prima is, poi oos)")
