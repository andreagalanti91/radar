"""uscite · fase 2 · famiglia F3 (limite di restituzione), PREREG.md §4–§7 e §9. Solo le 4 varianti preregistrate:
F3-T33 = R.F3(0.33, 1.0), F3-T50 = R.F3(0.50, 1.0), F3-M33 = R.F3(0.33, 0.5), F3-M50 = R.F3(0.50, 0.5), tutte con lo stop −20%.
Non modifica regole.py, PREREG.md né i dati. Scrive ris_F3.csv e placebo_F3.csv; il resto va a schermo (base di note_F3.md).

    python3 run_F3.py            tutto (tabelle, sensibilità, placebo 1.000 estrazioni, giudizio, operazioni, oggi, verifica a mano)
    python3 run_F3.py veloce     senza placebo (placebo_F3.csv non viene riscritto)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

import regole as R

HERE = Path(__file__).resolve().parent
FAM = "F3"
VARIANTI = [("F3-T33", 0.33, 1.0), ("F3-T50", 0.50, 1.0), ("F3-M33", 0.33, 0.5), ("F3-M50", 0.50, 0.5)]   # PREREG §4, righe 5–8
VICINI_Z = {0.33: (0.25, 0.40), 0.50: (0.40, 0.60)}                                                     # PREREG §4 (criterio e)
VICINI_ATT = (0.10, 0.20)
pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_rows", 400)

_cache: dict = {}


def tab(regola: R.Regola, ruolo: str, vid: str) -> list:
    """R.tabella con memoria (lo stesso vicino Z 40% serve a T33 e T50): cambia solo l'etichetta della variante di appartenenza."""
    if regola not in _cache:
        _cache[regola] = R.tabella(regola, FAM, "x")
    return [dict(r, ruolo=ruolo, id=vid) for r in _cache[regola]]


def spillo(regola: R.Regola, vid: str) -> list:
    """BTC dal 2018 e BTC IS senza lo spillo Binance del 15/10/2018 (PREREG §8), con W3.2 nello stesso contesto a fianco."""
    out = []
    for p in ("2018", "IS"):
        v, b = R.run_senza_spillo(p, regola), R.run_senza_spillo(p, R.W32)
        out.append(dict(famiglia=FAM, ruolo="senza_spillo", id=vid, **v, w32_fin=b["fin"], w32_dd=b["dd"], w32_rest=b["rest_med"],
                        w32_peggiore=b["peggiore"], w32_n=b["n"], w32_wr=b["wr"], rapporto=round(v["fin"] / b["fin"], 3),
                        ddgain=round(v["dd"] - b["dd"], 1), restgain=round(b["rest_med"] - v["rest_med"], 1)))
    return out


# ---------------------------------------------------------------------- operazioni: dove la regola ha protetto o è costata
def episodi(asset: str, periodo: str, regola: R.Regola) -> pd.DataFrame:
    """Un episodio = dall'ingresso di un'operazione di W3.2 al giorno prima dell'ingresso successivo (gli episodi coprono tutto
    il periodo: il prodotto dei rendimenti per episodio dà il capitale finale). Differenza in $ = (rendimento della variante −
    rendimento di W3.2 nell'episodio) × 10.000 $, cioè su 10.000 $ all'inizio dell'episodio (non dipende dal capitale accumulato)."""
    cx = R.contesto(asset, periodo)
    b = R.base(asset, periodo)
    v = R.simula(cx, regola, finestre=R.finestre(asset, periodo) if regola.rientro == "N" else None)
    idx, t0 = cx["idx"], cx["t0"]
    eb, ev = b["equity"].to_numpy() / 1e4, v["equity"].to_numpy() / 1e4
    val = lambda e, i: 1.0 if i < t0 else float(e[i - t0])
    ops, vt = R._tutte(b), R._tutte(v)
    righe = []
    for k, t in enumerate(ops):
        a = t["i_entry"]
        z = ops[k + 1]["i_entry"] if k + 1 < len(ops) else len(idx)
        rb, rv = val(eb, z - 1) / val(eb, a - 1) - 1, val(ev, z - 1) / val(ev, a - 1) - 1
        mie = [x for x in vt if a <= x["i_entry"] < z]
        usc = "; ".join(f"{u[0]} {u[3]} {u[1]:,.0f} ({u[2]:+.0%})".replace(",", ".") for x in mie for u in x["uscite"] if u[3] in ("rest", "sl"))
        ing = "; ".join(f"{x['entry']} {x['entry_px']:,.0f}".replace(",", ".") for x in mie)
        righe.append(dict(asset=asset, segnale=t["signal"], ingresso=t["entry"], lato=t["side"], uscita_w32=t["exit"] or "aperta",
                          motivo_w32=t["reason"], w32_pct=round(rb * 100, 1), var_pct=round(rv * 100, 1),
                          diff_usd=round((rv - rb) * 1e4), n_op_var=len(mie), ingressi_var=ing, uscite_agg=usc))
    return pd.DataFrame(righe)


def rientri(asset: str, periodo: str, regola: R.Regola) -> pd.DataFrame:
    """Uscite TOTALI aggiunte (rest o sl) e ingresso successivo della variante (rientro A). ritardo_pct > 0 = rientra a un prezzo
    PEGGIORE di quello a cui è uscita (long: ricompra più in alto; short: rivende più in basso) → «compra tardi» (lezione 109).
    dopo_w32_pct = movimento di W3.2 dall'uscita aggiunta alla propria uscita, nel verso della posizione (> 0 = uscire è costato)."""
    cx = R.contesto(asset, periodo)
    b = R.base(asset, periodo)
    v = R.simula(cx, regola)
    fin = [(t["i_entry"], t["i_exit"], t) for t in R._tutte(b)]
    vt = R._tutte(v)
    C = cx["C"]
    righe = []
    for j, t in enumerate(vt):
        if t["reason"] not in ("rest", "sl"):
            continue
        sg = 1 if t["side"] == "long" else -1
        w = next((x for a, z, x in fin if a <= t["i_exit"] <= z), None)
        nx = vt[j + 1] if j + 1 < len(vt) else None
        r = dict(asset=asset, ingresso=t["entry"], lato=t["side"], px_ingresso=t["entry_px"], uscita=t["exit"], motivo=t["reason"],
                 px_uscita=t["exit_px"], mov_pct=round(t["move"] * 100, 1), pnl_pct=round(t["pnl"] * 100, 1))
        if w is not None:
            pxw = w["exit_px"] if w["exit"] else float(C[w["i_exit"]])
            r.update(w32_uscita=w["exit"] or "aperta", dopo_w32_pct=round((pxw / t["exit_px"] - 1) * sg * 100, 1))
        if nx is not None:
            dentro = w is not None and nx["i_entry"] <= w["i_exit"] and nx["side"] == t["side"]
            r.update(rientro=nx["entry"], rientro_lato=nx["side"], px_rientro=nx["entry_px"], giorni_fuori=nx["i_entry"] - t["i_exit"],
                     stessa_op_w32=dentro, ritardo_pct=round((nx["px0"] / t["exit_px"] - 1) * sg * 100, 1) if nx["side"] == t["side"] else np.nan,
                     rientro_esito=nx["reason"], rientro_mov_pct=round(nx["move"] * 100, 1), rientro_pnl_pct=round(nx["pnl"] * 100, 1))
        righe.append(r)
    return pd.DataFrame(righe)


# ---------------------------------------------------------------------- oggi (solo informativo): le due posizioni aperte
def oggi(asset: str, regola: R.Regola) -> dict:
    """Stato della regola sull'ultima operazione di W3.2 (short aperto) con i dati del frame fino all'ultimo giorno (24/11/2026).
    Calcolo indipendente dal motore (solo candele del frame), poi confronto con ciò che dice il motore."""
    cx = R.contesto(asset, "2021")
    b = R.base(asset, "2021")["open"]
    idx, O, H, Lo, C = (cx[k] for k in ("idx", "O", "H", "Lo", "C"))
    Z, quota, att = regola.rest
    i0, sg = b["i_entry"], -1 if b["side"] == "short" else 1
    px0 = O[i0] * (1 + R.W.SLIP * sg)
    best, pav, scattata, i_att = O[i0], None, None, None
    for i in range(i0, len(idx)):
        if pav is not None and scattata is None and ((sg > 0 and Lo[i] <= pav) or (sg < 0 and H[i] >= pav)):
            scattata = (str(idx[i].date()), round((min(O[i], pav) if sg > 0 else max(O[i], pav)) * (1 - R.W.SLIP * sg), 2), round(pav, 2))
            if quota >= 1:
                break
        best = max(best, C[i]) if sg > 0 else min(best, C[i])
        g = (best / px0 - 1) * sg
        if g >= att - 1e-12:
            i_att = i_att if i_att is not None else i
            lv = px0 * (1 + (1 - Z) * g * sg)
            pav = lv if pav is None else (max(pav, lv) if sg > 0 else min(pav, lv))
    g = (best / px0 - 1) * sg
    m = R.run(asset, "2021", regola, True)[1]
    mot = m["open"] or m["trades"][-1]
    return dict(asset=asset, regola=regola.nome, lato=b["side"], ingresso=b["entry"], px_ingresso=round(px0, 2),
                ultimo_giorno=str(idx[-1].date()), ultima_chiusura=float(C[-1]), miglior_chiusura=float(best),
                guadagno_max_chiusura_pct=round(g * 100, 2), attiva=i_att is not None, attivata_il=str(idx[i_att].date()) if i_att is not None else "",
                px_attivazione=round(px0 * (1 + att * sg), 2), livello_uscita=round(pav, 2) if pav is not None else np.nan,
                livello_alla_attivazione=round(px0 * (1 + (1 - Z) * att * sg), 2),
                gia_scattata=scattata or "", stop_meno20=round(px0 * (1 - R.SL * sg), 2), trailing_w32=round(float(mot["stop"]), 2),
                motore_ingresso=mot["entry"], motore_pav=round(mot["pav"], 2) if mot["pav"] is not None else np.nan,
                motore_uscite=str(mot["uscite"]), motore_stato=mot["reason"])


# ---------------------------------------------------------------------- verifica a mano di un'operazione (senza usare simula)
def verifica_a_mano() -> None:
    """BTC, long del segnale 22/10/2023 (ingresso 23/10/2023), F3-T33: ricostruzione dalle sole candele giornaliere del frame."""
    cx = R.contesto("BTC", "2021")
    idx, O, Lo, C = cx["idx"], cx["O"], cx["Lo"], cx["C"]
    i0 = idx.get_loc(pd.Timestamp("2023-10-23"))
    px0 = O[i0] * 1.001
    print(f"   ingresso 23/10/2023 all'apertura {O[i0]:,.2f} × 1,001 = {px0:,.2f}")
    best, pav = O[i0], None
    for i in range(i0, i0 + 400):
        if pav is not None and Lo[i] <= pav:
            px = min(O[i], pav) * 0.999
            print(f"   {idx[i].date()}: minimo {Lo[i]:,.2f} ≤ livello {pav:,.2f} (apertura {O[i]:,.2f}) → uscita a {px:,.2f} = {px / px0 - 1:+.2%} dall'ingresso")
            break
        if C[i] > best:
            best = C[i]
            g = best / px0 - 1
            if g >= 0.15:
                nuovo = px0 * (1 + 0.67 * g)
                if pav is None or nuovo > pav:
                    print(f"   {idx[i].date()}: miglior chiusura {best:,.2f} = {g:+.2%} → livello dal giorno dopo {nuovo:,.2f} (conserva il 67% = {0.67 * g:+.2%})")
                    pav = nuovo
    m = R.run("BTC", "2021", R.F3(0.33, 1.0), True)[1]
    t = next(x for x in m["trades"] if x["entry"] == "2023-10-23")
    print(f"   motore: ingresso {t['entry']} a {t['entry_px']:,.2f}, uscite {t['uscite']}, movimento {t['move']:+.2%}, pnl {t['pnl']:+.2%}, esposizione {t['expo']}")
    w = next(x for x in R.base("BTC", "2021")["trades"] if x["entry"] == "2023-10-23")
    print(f"   W3.2 sulla stessa operazione: uscita {w['exit']} a {w['exit_px']:,.2f} ({w['reason']}), movimento {w['move']:+.2%}, pnl {w['pnl']:+.2%}")

def dettaglio(rv: list, rvic: list) -> list:
    """Per ogni criterio di R.giudica (stesse soglie, solo lettura) elenca i campioni che lo fanno fallire."""
    x = {(r["asset"], r["periodo"]): r for r in rv}
    S = [("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021"), ("BTC+ETH", "2021")]
    per = [("BTC", "IS"), ("ETH", "IS"), ("BTC", "OOS"), ("ETH", "OOS"), ("BTC+ETH", "OOS")]
    prot = lambda r: r["ddgain"] >= 3 or r["restgain"] >= 15
    nm = lambda k: f"{k[0]} {k[1]}"
    out = []
    out.append("a  capitale < 90%: " + (", ".join(f"{nm(k)} {x[k]['rapporto']:.2f}" for k in S if x[k]["rapporto"] < 0.90) or "nessuno"))
    out.append("b  protezione (DD ≥ +3 o restituzione ≥ +15) mancante: " + (", ".join(
        f"{nm(k)} DD {x[k]['ddgain']:+.1f} rest {x[k]['restgain']:+.1f}" for k in S if not prot(x[k]) and (k == S[3] or x[k].get("op_toccate", 1) > 0)) or "nessuno"))
    out.append("c  perdita peggiore peggiore di W3.2: " + (", ".join(
        f"{nm(k)} {x[k]['peggiore']:.1f} contro {x[k]['w32_peggiore']:.1f}" for k in S[:3] if x[k]["peggiore"] < x[k]["w32_peggiore"] - 0.5) or "nessuno"))
    out.append("d  IS/OOS: capitale < 90% " + (", ".join(f"{nm(k)} {x[k]['rapporto']:.2f}" for k in per if x[k]["rapporto"] < 0.90) or "nessuno")
               + " · protezione peggiorata " + (", ".join(f"{nm(k)} DD {x[k]['ddgain']:+.1f} rest {x[k]['restgain']:+.1f}" for k in per
                                                          if not (x[k]["ddgain"] >= -1 and x[k]["restgain"] >= -5)) or "nessuno")
               + f" · insieme OOS protetto: {prot(x[per[4]])}")
    e = []
    for v in rvic:
        y = {(r["asset"], r["periodo"]): r for r in v}
        a, o = y[("BTC+ETH", "2021")], y[("BTC+ETH", "OOS")]
        ok = a["rapporto"] >= 0.90 and o["rapporto"] >= 0.90 and a["ddgain"] >= -1 and a["restgain"] >= -5 and (a["ddgain"] > 0 or a["restgain"] > 0)
        e.append(f"{a['regola'].replace('F3 restituzione ', '')}: {'tiene' if ok else 'NO'} (2021 {a['rapporto']:.2f}, OOS {o['rapporto']:.2f}, DD {a['ddgain']:+.1f}, rest {a['restgain']:+.1f})")
    out.append("e  vicini: " + " · ".join(e))
    out.append("g  senza l'episodio migliore: " + (", ".join(
        f"{nm(k)} {x[k]['senza_migl_fin'] / x[k]['w32_senza_migl_fin']:.2f} (DD {x[k]['senza_migl_dd']:.1f} contro {x[k]['w32_senza_migl_dd']:.1f})" for k in S[:3]
        if not (x[k]["senza_migl_fin"] >= 0.90 * x[k]["w32_senza_migl_fin"] and x[k]["senza_migl_dd"] >= x[k]["w32_senza_migl_dd"] - 1)) or "tiene"))
    hh = [k for k in S + [per[4]] if x[k]["ddgain"] > 0]
    out.append("h  W3.2 a rischio ridotto allo stesso DD: " + (" · ".join(
        f"{nm(k)} {x[k]['fin']:,.0f} contro {x[k]['ridotto_fin']:,.0f} (R {x[k]['ridotto_r']:.3f}) {'ok' if x[k]['fin'] > x[k]['ridotto_fin'] else 'NO'}" for k in hh)
        or "il DD non migliora in nessun campione (criterio vuoto)"))
    return out


def marginale() -> pd.DataFrame:
    """Effetto marginale di F3 rispetto a F0 da solo (riferimento del §6: lo stop −20% è comune a tutte le famiglie). Descrittivo."""
    righe = []
    camp = list(R.CAMPIONI) + [("BTC+ETH", "2021"), ("BTC+ETH", "OOS")]
    f0 = {k: (R.insieme(k[1], R.F0()) if k[0] == "BTC+ETH" else R.run(k[0], k[1], R.F0())) for k in camp}
    w = {k: (R.insieme(k[1]) if k[0] == "BTC+ETH" else R.run(k[0], k[1])) for k in camp}
    for k in camp:
        righe.append(dict(regola="F0 da solo", asset=k[0], periodo=k[1], fin=f0[k]["fin"], su_w32=round(f0[k]["fin"] / w[k]["fin"], 3), su_f0=1.0,
                          dd=f0[k]["dd"], dd_su_f0=0.0, peggiore=f0[k]["peggiore"], rest_med=f0[k]["rest_med"]))
    for vid, Z, q in VARIANTI:
        reg = R.F3(Z, q)
        for k in camp:
            v = R.insieme(k[1], reg) if k[0] == "BTC+ETH" else R.run(k[0], k[1], reg)
            righe.append(dict(regola=vid, asset=k[0], periodo=k[1], fin=v["fin"], su_w32=round(v["fin"] / w[k]["fin"], 3),
                              su_f0=round(v["fin"] / f0[k]["fin"], 3), dd=v["dd"], dd_su_f0=round(v["dd"] - f0[k]["dd"], 1),
                              peggiore=v["peggiore"], rest_med=v["rest_med"]))
    return pd.DataFrame(righe)


COL = ["id", "ruolo", "regola", "asset", "periodo", "fin", "w32_fin", "rapporto", "cagr", "dd", "w32_dd", "ddgain", "cd", "n", "w32_n",
       "wr", "w32_wr", "peggiore", "w32_peggiore", "rest_med", "w32_rest", "restgain", "uscite_agg", "op_toccate",
       "senza_migl_fin", "w32_senza_migl_fin", "senza_migl_dd", "w32_senza_migl_dd", "ridotto_r", "ridotto_fin", "ridotto_dd"]


def main() -> None:
    veloce = len(sys.argv) > 1 and sys.argv[1] == "veloce"
    t_ini = time.time()
    righe, giud, dett = [], {}, {}
    for vid, Z, q in VARIANTI:
        reg = R.F3(Z, q)
        rv = tab(reg, "variante", vid)
        vic = [R.F3(z, q) for z in VICINI_Z[Z]] + [R.F3(Z, q, att=a) for a in VICINI_ATT]
        rvic = [tab(x, "vicino", vid) for x in vic]
        righe += rv + [r for x in rvic for r in x]
        righe += tab(R.senza_f0(reg), "senza_f0", vid) + tab(R.con_rientro(reg, "N"), "rientro_N", vid) + spillo(reg, vid)
        giud[vid] = R.giudica(rv, rvic)
        dett[vid] = dettaglio(rv, rvic)
        print(f"[{time.time() - t_ini:5.0f}s] {vid} tabelle fatte", flush=True)
    df = pd.DataFrame(righe)
    df = df[["famiglia"] + COL + [c for c in df.columns if c not in COL and c != "famiglia"]]
    df.to_csv(HERE / "ris_F3.csv", index=False)

    print("\n=== RIFERIMENTI: W3.2 e buy & hold ===")
    rif = [R.run(a, p) for a, p in R.CAMPIONI] + [R.insieme("2021"), R.insieme("OOS")] + [R.buy_hold(a, p) for a, p in R.CAMPIONI]
    print(pd.DataFrame(rif).to_string(index=False))
    corto = ["id", "regola", "asset", "periodo", "fin", "w32_fin", "rapporto", "cagr", "dd", "ddgain", "cd", "n", "wr", "peggiore",
             "w32_peggiore", "rest_med", "restgain", "uscite_agg", "op_toccate", "senza_migl_fin", "w32_senza_migl_fin", "ridotto_r", "ridotto_fin"]
    for ruolo in ("variante", "vicino", "senza_f0", "rientro_N", "senza_spillo"):
        print(f"\n=== {ruolo.upper()} ===")
        print(df[df.ruolo == ruolo][corto].to_string(index=False))

    print("\n=== GIUDIZIO (R.giudica: criteri a–e, g, h; f = placebo + Holm su m = 14, da fuori) ===")
    print(pd.DataFrame(giud).T.to_string())
    for vid in dett:
        print(f"\n{vid}")
        for riga in dett[vid]:
            print("   " + riga)

    print("\n=== EFFETTO MARGINALE su F0 da solo (descrittivo; su_w32 = capitale / W3.2, su_f0 = capitale / F0 da solo) ===")
    print(marginale().to_string(index=False))

    if not veloce:
        pl = []
        for vid, Z, q in VARIANTI:
            p = R.placebo(R.F3(Z, q))
            pl.append(dict(id=vid, **p, p_sotto_holm_certo=p["p"] <= 0.05 / R.M_HOLM, p_sopra_005=p["p"] > 0.05))
            print(f"[{time.time() - t_ini:5.0f}s] placebo {vid}: p = {p['p']:.4f}", flush=True)
        pd.DataFrame(pl).to_csv(HERE / "placebo_F3.csv", index=False)
        print("\n=== PLACEBO (1.000 estrazioni, seme 20261204; statistica = CAGR/DD di BTC + ETH in OOS) ===")
        print(pd.DataFrame(pl).to_string(index=False))

    print("\n=== OPERAZIONI: episodi di W3.2 (BTC dal 2018, ETH dal 2021); diff_usd su 10.000 $ a inizio episodio ===")
    for vid, Z, q in VARIANTI:
        for modo in ("A", "N"):
            reg = R.F3(Z, q, rientro=modo)
            e = pd.concat([episodi("BTC", "2018", reg), episodi("ETH", "2021", reg)], ignore_index=True)
            dal21 = e[e.ingresso >= "2021-01-01"]
            print(f"\n--- {vid} rientro {modo}: episodi {len(e)} · migliori di W3.2 {(e.diff_usd > 0).sum()} (+{e.diff_usd[e.diff_usd > 0].sum():,.0f} $) · "
                  f"peggiori {(e.diff_usd < 0).sum()} ({e.diff_usd[e.diff_usd < 0].sum():,.0f} $) · uguali {(e.diff_usd == 0).sum()} · somma {e.diff_usd.sum():+,.0f} $ "
                  f"· solo dal 2021: migliori {(dal21.diff_usd > 0).sum()}, peggiori {(dal21.diff_usd < 0).sum()}, somma {dal21.diff_usd.sum():+,.0f} $")
            if modo == "A":
                print(e.to_string(index=False))
            else:
                print(e[["asset", "segnale", "lato", "w32_pct", "var_pct", "diff_usd"]].sort_values("diff_usd").to_string(index=False))

    print("\n=== RIENTRI dopo un'uscita totale aggiunta (rientro A) ===")
    for vid, Z, q in VARIANTI:
        reg = R.F3(Z, q)
        x = pd.concat([rientri("BTC", "2018", reg), rientri("ETH", "2021", reg)], ignore_index=True)
        if x.empty:
            print(f"\n--- {vid}: nessuna uscita totale aggiunta")
            continue
        print(f"\n--- {vid}: uscite totali aggiunte {len(x)} (rest {(x.motivo == 'rest').sum()}, sl {(x.motivo == 'sl').sum()})")
        print(x.to_string(index=False))
        if "ritardo_pct" in x:
            y = x[(x.motivo == "rest") & x.get("stessa_op_w32", pd.Series(False, index=x.index)).fillna(False).astype(bool)]
            if len(y):
                print(f"   rientri dentro la stessa operazione di W3.2 dopo un'uscita 'rest': {len(y)} · a prezzo peggiore {(y.ritardo_pct > 0).sum()} · "
                      f"ritardo mediano {y.ritardo_pct.median():+.1f}% (medio {y.ritardo_pct.mean():+.1f}%) · giorni fuori mediani {y.giorni_fuori.median():.0f} · "
                      f"esito del rientro: pnl mediano {y.rientro_pnl_pct.median():+.1f}%, in perdita {(y.rientro_pnl_pct < 0).sum()}/{len(y)}, peggiore {y.rientro_pnl_pct.min():+.1f}%")
            r = x[x.motivo == "rest"]
            print(f"   dopo l'uscita 'rest' W3.2 ha fatto ancora (mediana) {r.dopo_w32_pct.median():+.1f}% nel verso della posizione · uscita costata (W3.2 esce meglio) {(r.dopo_w32_pct > 0).sum()}/{len(r)}")

    print("\n=== OGGI (solo informativo): short aperti di W3.2, dati del frame fino al 24/11/2026 ===")
    og = pd.DataFrame([oggi(a, R.F3(Z, q)) for a in ("BTC", "ETH") for _, Z, q in VARIANTI])
    print(og.T.to_string())

    print("\n=== VERIFICA A MANO: BTC long 23/10/2023, F3-T33 ===")
    verifica_a_mano()
    print(f"\n[{time.time() - t_ini:.0f}s] fine")


if __name__ == "__main__":
    main()
