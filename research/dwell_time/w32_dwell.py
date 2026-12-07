"""dwell_time · uso nella strategia (PREREG.md sez. 12): W3.2 con (a) conferma dello stop per permanenza oraria e (b) presa di
profitto del 50% dopo un rifiuto nel verso del trade. Non modifica radar/.

Il ciclo giornaliero è quello di radar.weekly.simulate (W3.2): costanti, weekly_bars, exposure e _decide sono IMPORTATI da
radar.weekly, non riscritti. Agganci:
- dwell = 0 (W3.2): stop/trailing al TOCCO del minimo/massimo giornaliero, uscita a min(apertura, stop) (max per gli short);
- dwell = h >= 1, ritardo=False (regola a): con le 24 chiusure orarie del giorno, uscita alla chiusura della h-esima ora
  CONSECUTIVA oltre lo stop del giorno (long: chiusura < stop); un rientro azzera il conteggio (episodio annullato); il conteggio
  prosegue a cavallo della mezzanotte confrontando ogni ora con lo stop del suo giorno; giorni senza 24 ore complete: regola
  W3.2 al tocco (ripiego, contato);
- dwell = h, ritardo=True (controllo "ritardo puro"): uscita alla chiusura della h-esima ora contata dalla PRIMA chiusura oltre
  lo stop, anche se nel frattempo rientra (stesso ritardo senza l'informazione della permanenza);
- tp_eventi {giorno: insieme di s} (regola b): alla chiusura del giorno (dopo la decisione settimanale), trade aperto da almeno
  un giorno, nessuna presa precedente nel trade, guadagno >= 1 ATRw (side * (C - ingresso) >= curatr) e un rifiuto classificato
  quel giorno con s == side -> vendita del 50% all'apertura del giorno dopo (slippage e commissione del mercato della posizione);
- tp_forzati {data d'ingresso: giorno}: placebo di (b), stesso effetto nel giorno indicato invece che con gli eventi.
Con dwell=0 e nessun tp il motore deve coincidere al centesimo con radar.weekly.simulate (identita(), eseguito per primo).
Uso: python3 research/dwell_time/w32_dwell.py [--solo-identita]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[1]
DATI, RIS = QUI / "dati", QUI / "risultati"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(QUI))
from radar import weekly as W  # noqa: E402
import livelli_fam as LF  # noqa: E402
import motore as MO  # noqa: E402

assert W.R_LONG == W.R_SHORT == 0.25 and W.STOP_K == W.TRAIL_K == 2.5, "W3.2 attesa: rischio 25%, 2,5 ATRw"

INIZIO_W = {"BTC": "2018-01-01", "ETH": W.START}
FIN_W = {"BTC": {"P1": ("2018-01-01", "2023-01-01"), "P2": ("2023-01-01", "2100-01-01"), "dal2021": ("2021-01-01", "2100-01-01")},
         "ETH": {"P1": ("2021-01-01", "2023-01-01"), "P2": ("2023-01-01", "2100-01-01"), "dal2021": ("2021-01-01", "2100-01-01")}}
H_A = (12, 24)              # candidate (a)
H_VICINI = (4, 48)          # vicini di (a)
FRAZ_TP = 0.5
N_PLAC_B = 1000


def carica_frame(asset: str) -> pd.DataFrame:
    f = pd.read_csv(DATI / f"w32_{asset.lower()}.csv.gz", index_col=0, parse_dates=True)
    return f[f["close"].notna()]


def ore_complete(asset: str) -> dict:
    """giorno -> array delle 24 chiusure orarie, solo giorni con tutte le 24 ore presenti nella fonte."""
    h = LF.carica_orario(asset)
    out = {}
    for day, g in h.groupby(h.index.normalize()):
        if len(g) == 24 and not g["manca"].any():
            out[day] = g["close"].to_numpy(float)
    return out


def simula(f: pd.DataFrame, start: str = W.START, capital: float = 10000.0, ore: dict | None = None, dwell: int = 0,
           ritardo: bool = False, tp_eventi: dict | None = None, tp_forzati: dict | None = None) -> dict:
    f = f[f["close"].notna()]
    w = W.weekly_bars(f)
    idx = f.index
    O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    FU = f["funding"].fillna(0).to_numpy(float)
    t0 = idx.searchsorted(pd.Timestamp(start))
    cash, qty, cost, side, pend, tr = 1.0, 0.0, 0.0, 0, None, None
    frate, fperp = W.FEE_PERP, 1.0
    trades, eq = [], np.full(len(idx), np.nan)
    cnt, pend_tp = 0, False
    st = {"episodi": 0, "annullati": 0, "ripiego_giorni": 0, "tp": 0, "idonei": []}

    def close_part(frac: float, px: float) -> None:
        nonlocal cash, qty, cost
        q, cst = qty * frac, cost * frac
        cash += q * px - cst - abs(q) * px * frate
        qty, cost = qty - q, cost - cst

    def close_all(px: float, i: int, reason: str) -> None:
        nonlocal cash, qty, cost, side, tr
        cash += qty * px - cost - abs(qty) * px * frate
        tr.update(exit=str(idx[i].date()), exit_px=round(px, 2), reason=reason, pnl=cash / tr["eq0"] - 1,
                  move=(px / tr["entry_px"] - 1) * side)
        trades.append(tr)
        tr, qty, cost, side = None, 0.0, 0.0, 0

    for i in range(t0, len(idx)):
        day = idx[i]
        if pend is not None:
            if pend[0] == "exit" and side:
                close_all(O[i] * (1 - W.SLIP * side), i, pend[1])
            elif pend[0] == "enter" and not side:
                side, wk = pend[1], pend[2]
                lt = W.exposure(side, wk["close"], wk["atr"], 1.0)
                fs = min(lt, 1.0) / lt if side > 0 else 0.0
                frate, fperp = fs * W.FEE_SPOT + (1 - fs) * W.FEE_PERP, 1 - fs
                px = O[i] * (1 + W.SLIP * side)
                q = side * lt * cash / px
                qty, cost = q, q * px
                cash -= abs(q) * px * frate
                tr = dict(signal=str(pend[3].date()), entry=str(day.date()), side="long" if side > 0 else "short",
                          entry_px=round(px, 2), sig_close=float(wk["close"]), atr=float(wk["atr"]), expo=round(lt, 3),
                          market="spot" if side > 0 else "perp", eq0=cash + abs(q) * px * frate,
                          stop0=float(wk["close"] - side * W.STOP_K * wk["atr"]), best=O[i], curatr=float(wk["atr"]))
                tr["stop"] = tr["stop0"]
                tr["tp"] = False
                cnt = 0
            pend = None
        if pend_tp and side:
            close_part(FRAZ_TP, O[i] * (1 - W.SLIP * side))
            tr["tp"] = True
            st["tp"] += 1
        pend_tp = False
        if side:
            tl = tr["best"] - side * W.TRAIL_K * tr["curatr"]
            stop = max(tr["stop"], tl) if side > 0 else min(tr["stop"], tl)
            tr["stop"] = stop
            hit = None
            hc = ore.get(day) if (dwell > 0 and ore is not None) else None
            if dwell <= 0 or hc is None:
                if dwell > 0:
                    st["ripiego_giorni"] += 1
                    cnt = 0                                  # giorno senza ore complete: l'episodio si interrompe
                if (side > 0 and L[i] <= stop) or (side < 0 and H[i] >= stop):
                    hit = min(O[i], stop) if side > 0 else max(O[i], stop)
            else:
                for c in hc:
                    oltre = (c < stop) if side > 0 else (c > stop)
                    if ritardo:
                        cnt = cnt + 1 if (cnt > 0 or oltre) else 0
                    else:
                        if oltre and cnt == 0:
                            st["episodi"] += 1
                        if not oltre and cnt > 0:
                            st["annullati"] += 1
                        cnt = cnt + 1 if oltre else 0
                    if cnt >= dwell:
                        hit = c
                        break
            if hit is not None:
                close_all(hit * (1 - W.SLIP * side), i, "stop" if stop == tr["stop0"] else "trail")
                cnt = 0
            else:
                cash -= fperp * qty * C[i] * FU[i]
                tr["best"] = max(tr["best"], C[i]) if side > 0 else min(tr["best"], C[i])
        eq[i] = cash + (qty * C[i] - cost if side else 0.0)
        if day.dayofweek == 6 and day in w.index:
            wk = w.loc[day]
            if side:
                tr["curatr"] = float(wk["atr"])
            d = W._decide(wk, side)
            pend = d + (wk, day) if d else None
        if side and not tr["tp"] and day > pd.Timestamp(tr["entry"]):
            gain = side * (C[i] - tr["entry_px"]) >= tr["curatr"]
            if gain:
                st["idonei"].append((tr["entry"], day))
                if tp_eventi and side in tp_eventi.get(day, ()):
                    pend_tp = True
                if tp_forzati and tp_forzati.get(tr["entry"]) == day:
                    pend_tp = True
    out = {"trades": trades, "equity": pd.Series(eq[t0:], idx[t0:]) * capital, "open": None, "stat": st}
    if side:
        i = len(idx) - 1
        out["open"] = dict(tr, last=float(C[i]), pnl=(eq[i] / tr["eq0"] - 1),
                           pnl_close=(eq[i] - abs(qty) * C[i] * frate) / tr["eq0"] - 1)
    return out


# ------------------------------------------------------------------------------------------------------------ misure
def finestra(r: dict, da: str, a: str, capital: float = 10000.0) -> dict:
    """Finestra di una simulazione continua (lezioni 124–125): equity ribasata all'inizio, posizione aperta al mark."""
    e = r["equity"]
    da, a = pd.Timestamp(da), pd.Timestamp(a)
    x = e[(e.index >= da) & (e.index < a)]
    if x.empty:
        return {}
    prima = e[e.index < da]
    base = float(prima.iloc[-1]) if len(prima) else capital
    g = pd.concat([pd.Series([base]), x.reset_index(drop=True)]) / base * 10000.0
    dd = float((g / g.cummax() - 1).min())
    tot = float(g.iloc[-1] / 10000.0 - 1)
    tl = [t for t in r["trades"] if da <= pd.Timestamp(t["exit"]) < a]
    if r["open"] and da <= e.index[-1] < a:
        tl = tl + [dict(r["open"], pnl=r["open"]["pnl_close"])]
    pn = np.array([t["pnl"] for t in tl])
    return {"finale": round(float(g.iloc[-1]), 0), "rend_pct": round(100 * tot, 1), "dd_pct": round(100 * dd, 1),
            "trade": len(tl), "wr_pct": round(100 * float((pn > 0).mean()), 1) if len(pn) else np.nan,
            "mar": round(tot / abs(dd), 2) if dd < 0 else np.nan}


def riferimento() -> pd.DataFrame:
    """W3.2 com'è (radar.weekly.simulate, simulazione continua) sulle finestre del trade di controllo (motore.FINESTRE) che
    iniziano dopo il suo avvio (ETH: solo dal 2021)."""
    righe = []
    for asset in ("BTC", "ETH"):
        f = carica_frame(asset)
        r = W.simulate(f, start=INIZIO_W[asset])
        r["stat"] = {}
        fin = {k: v for k, v in MO.FINESTRE.items() if pd.Timestamp(v[0]) >= pd.Timestamp(INIZIO_W[asset])}
        for k, (da, a) in fin.items():
            righe.append({"asset": asset, "strategia": "W3.2", "finestra": k, **finestra(r, da, a)})
    return pd.DataFrame(righe)


def identita() -> list[str]:
    """Regola nulla = radar.weekly.simulate al centesimo (trade ed equity), anche con le ore caricate e dwell=0."""
    err = []
    for asset in ("BTC", "ETH"):
        f = carica_frame(asset)
        ore = ore_complete(asset)
        for start in sorted({INIZIO_W[asset], W.START}):
            ref = W.simulate(f, start=start)
            for nome, mio in (("nulla", simula(f, start=start)), ("nulla+ore", simula(f, start=start, ore=ore, dwell=0))):
                if len(ref["trades"]) != len(mio["trades"]):
                    err.append(f"{asset} {start} {nome}: trade {len(ref['trades'])} contro {len(mio['trades'])}")
                    continue
                for a, b in zip(ref["trades"], mio["trades"]):
                    for k in ("entry", "exit", "entry_px", "exit_px", "reason"):
                        if a[k] != b[k]:
                            err.append(f"{asset} {start} {nome}: {a['entry']} {k} {a[k]} contro {b[k]}")
                    if abs(a["pnl"] - b["pnl"]) > 1e-9:
                        err.append(f"{asset} {start} {nome}: {a['entry']} pnl {a['pnl']} contro {b['pnl']}")
                if not np.allclose(ref["equity"].to_numpy(), mio["equity"].to_numpy(), atol=0.01, rtol=0):
                    err.append(f"{asset} {start} {nome}: equity diversa (max {np.abs(ref['equity'] - mio['equity']).max():.4f})")
                if (ref["open"] is None) != (mio["open"] is None):
                    err.append(f"{asset} {start} {nome}: posizione aperta diversa")
    return err


def eventi_rifiuto(asset: str, famiglie: list[str]) -> dict:
    """{giorno di tc: {s}} dai rifiuti (configurazione primaria) delle famiglie promosse, da risultati/eventi_reali.csv.gz."""
    M = pd.read_csv(RIS / "eventi_reali.csv.gz", parse_dates=["ora_tc"])
    M = M[(M["asset"] == asset) & (M["config"] == MO.PRIMARIA) & (M["cls"] == "R") & (M["fam"].isin(famiglie))]
    out: dict = {}
    for t, s in zip(M["ora_tc"], M["s"]):
        out.setdefault(pd.Timestamp(t).normalize(), set()).add(int(s))
    return out


def differenza_senza_un_trade(base: dict, var: dict) -> float:
    """Rapporto dei capitali finali (variante / W3.2) togliendo il trade con il maggior guadagno relativo della variante."""
    b = {t["entry"]: 1 + t["pnl"] for t in base["trades"]}
    v = {t["entry"]: 1 + t["pnl"] for t in var["trades"]}
    for r_, d in ((base, b), (var, v)):
        if r_["open"]:
            d[r_["open"]["entry"]] = 1 + r_["open"]["pnl_close"]
    rap = {k: v[k] / b[k] for k in v if k in b}
    if not rap:
        return np.nan
    migliore = max(rap, key=rap.get)
    return float(np.prod([x for k, x in rap.items() if k != migliore]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--solo-identita", action="store_true")
    arg = ap.parse_args()
    RIS.mkdir(exist_ok=True)
    err = identita()
    rig = ["Controllo d'identità W3.2 (regola nulla = radar.weekly.simulate, trade ed equity al centesimo): "
           + ("SUPERATO" if not err else "FALLITO")] + err
    (RIS / "w32_controllo.txt").write_text("\n".join(rig) + "\n")
    print("\n".join(rig))
    if err:
        sys.exit("identità fallita: nessuna variante eseguita (PREREG sez. 12)")
    if arg.solo_identita:
        return
    ris = json.loads((RIS / "risultati.json").read_text())
    prom = ris.get("famiglie_promosse", [])
    if not prom:
        (RIS / "w32_controllo.txt").write_text("\n".join(rig + ["Nessuna famiglia promossa: varianti (a) e (b) NON eseguite "
                                                                 "(PREREG sez. 12)."]) + "\n")
        print("nessuna famiglia promossa: varianti non eseguite")
        return
    righe, crit = [], []
    base, runs = {}, {}
    for asset in ("BTC", "ETH"):
        f, ore, st = carica_frame(asset), ore_complete(asset), INIZIO_W[asset]
        base[asset] = simula(f, start=st)
        runs[(asset, "W3.2")] = base[asset]
        for h in H_A + H_VICINI:
            runs[(asset, f"A{h}")] = simula(f, start=st, ore=ore, dwell=h)
            runs[(asset, f"ritardo{h}")] = simula(f, start=st, ore=ore, dwell=h, ritardo=True)
        runs[(asset, "chiusura1")] = simula(f, start=st, ore=ore, dwell=1)
        runs[(asset, "B")] = simula(f, start=st, tp_eventi=eventi_rifiuto(asset, prom))
    for (asset, nome), r in runs.items():
        for k, (da, a) in FIN_W[asset].items():
            righe.append({"asset": asset, "variante": nome, "finestra": k, **finestra(r, da, a),
                          **{x: r["stat"].get(x) for x in ("episodi", "annullati", "ripiego_giorni", "tp")}})
    T = pd.DataFrame(righe)
    T.to_csv(RIS / "w32_varianti.csv", index=False)
    # placebo di (b): stesso numero di prese, giorni idonei a caso dentro gli stessi trade (lezione 72)
    stat_b, pl = 0.0, np.zeros(N_PLAC_B)
    for asset in ("BTC", "ETH"):
        f, st = carica_frame(asset), INIZIO_W[asset]
        fin_b = float(runs[(asset, "B")]["equity"].iloc[-1])
        fin_0 = float(base[asset]["equity"].iloc[-1])
        stat_b += np.log(fin_b / fin_0) / 2
        ido: dict = {}
        for e, d in base[asset]["stat"]["idonei"]:
            ido.setdefault(e, []).append(d)
        n_b = runs[(asset, "B")]["stat"]["tp"]
        chiavi = sorted(ido)
        for rep in range(N_PLAC_B):
            rng = np.random.default_rng([MO.SEME, 99, 0 if asset == "BTC" else 1, rep])
            scelti = rng.choice(len(chiavi), size=min(n_b, len(chiavi)), replace=False) if chiavi else []
            forz = {chiavi[k]: ido[chiavi[k]][rng.integers(len(ido[chiavi[k]]))] for k in scelti}
            r = simula(f, start=st, tp_forzati=forz)
            pl[rep] += np.log(float(r["equity"].iloc[-1]) / fin_0) / 2
    p_b = (1 + int((pl >= stat_b).sum())) / (1 + N_PLAC_B)
    for nome in [f"A{h}" for h in H_A] + ["B"]:
        ok, note = True, []
        for asset in ("BTC", "ETH"):
            for per in ("P1", "P2"):
                v = T[(T.asset == asset) & (T.variante == nome) & (T.finestra == per)].iloc[0]
                b = T[(T.asset == asset) & (T.variante == "W3.2") & (T.finestra == per)].iloc[0]
                if not (v["finale"] >= b["finale"] and v["dd_pct"] >= b["dd_pct"]):
                    ok = False
                    note.append(f"{asset} {per}: finale/DD peggiori")
                if nome.startswith("A"):
                    c = T[(T.asset == asset) & (T.variante == f"ritardo{nome[1:]}") & (T.finestra == per)].iloc[0]
                    if not v["finale"] >= c["finale"]:
                        ok = False
                        note.append(f"{asset} {per}: sotto il ritardo puro")
            if differenza_senza_un_trade(base[asset], runs[(asset, nome)]) < 1:
                ok = False
                note.append(f"{asset}: dipende da un trade")
        if nome.startswith("A"):
            for hv in H_VICINI:
                for asset in ("BTC", "ETH"):
                    if float(runs[(asset, f"A{hv}")]["equity"].iloc[-1]) < float(base[asset]["equity"].iloc[-1]):
                        ok = False
                        note.append(f"vicino A{hv} {asset} sotto W3.2")
        else:
            if not p_b < 0.10:
                ok = False
                note.append(f"placebo p {p_b:.3f}")
        crit.append({"variante": nome, "passa": ok, "note": "; ".join(note), "p_placebo_b": round(p_b, 4) if nome == "B" else None})
    pd.DataFrame(crit).to_csv(RIS / "w32_criteri.csv", index=False)
    print(pd.DataFrame(crit).to_string(index=False))


if __name__ == "__main__":
    main()
