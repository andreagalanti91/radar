"""uscite · FASE 1 · percorsi delle operazioni di W3.2 (descrittivo: operazioni già note, nessuna variante).

Per ogni operazione di radar.weekly.simulate (W3.2 com'è: R 0,25, 2,5 ATRw) su BTC dal 2018 (frame lungo), BTC dal 2021 (frame del
tool) ed ETH dal 2021: escursione massima a favore (MFE) e contro (MAE) dal PREZZO D'INGRESSO, con il giorno; restituzione del
guadagno massimo all'uscita; giorni per toccare +10/+15/+20/+30%; tocco di −10/−15/−20% prima di +10%; e il conteggio dello stop
a −20% dal prezzo d'ingresso (vincolo dell'utente): quante operazioni toccherebbe, quando e a che prezzo.

Convenzioni (candele giornaliere; «controllo orario» = tocco del massimo/minimo del giorno, come lo stop di W3.2 nel backtest):
- giorno d'ingresso: tutta la candela (si entra all'apertura); giorni interi fino al giorno prima dell'uscita;
- giorno d'uscita: se l'uscita è all'apertura (EMA21, distribuzione) conta solo il prezzo d'uscita; se è su stop/trailing conta il
  prezzo dello stop come estremo contrario (l'estremo a favore di quel giorno non si conta: ordine intragiornaliero ignoto);
- operazione aperta: fino all'ultima chiusura dei dati;
- stesso giorno con tocco di −X% e di +10%: vale prima il contrario (prudente), segnalato con «=».
Uso: python3 research/uscite/percorsi.py  → percorsi.csv, percorsi.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "dati_nuovi")); sys.path.insert(0, str(ROOT / "research" / "w32_asset2"))
from radar import weekly as W  # noqa: E402
import motore as M  # noqa: E402
import lib as L  # noqa: E402

CAMPIONI = [("BTC dal 2018", "BTC", True, "2018-01-01"), ("BTC dal 2021", "BTC", False, "2021-01-01"), ("ETH dal 2021", "ETH", False, "2021-01-11")]
UP = (10, 15, 20, 30)
DN = (10, 15, 20)
SL = 0.20
IS_END = "2022-12-31"


def percorso(f: pd.DataFrame, t: dict, aperta: bool) -> dict:
    sg = 1 if t["side"] == "long" else -1
    e0 = pd.Timestamp(t["entry"]); px0 = float(t["entry_px"])
    e1 = f.index[-1] if aperta else pd.Timestamp(t["exit"])
    d = f.loc[e0:e1, ["open", "high", "low", "close"]]
    fav = (d["high"] / px0 - 1) if sg > 0 else (1 - d["low"] / px0)          # escursione a favore del giorno (tocco)
    adv = (d["low"] / px0 - 1) if sg > 0 else (1 - d["high"] / px0)          # escursione contro del giorno (tocco, negativa)
    cls = (d["close"] / px0 - 1) * sg
    if not aperta:
        xm = (float(t["exit_px"]) / px0 - 1) * sg
        if t["reason"] in ("stop", "trail"):
            fav.iloc[-1] = xm if len(d) > 1 else max(xm, (d["open"].iloc[-1] / px0 - 1) * sg)
            adv.iloc[-1] = xm
        else:                                                                   # uscita all'apertura del lunedì
            fav.iloc[-1] = adv.iloc[-1] = xm
        cls.iloc[-1] = xm
    else:
        xm = float(cls.iloc[-1])
    mfe, mae = float(fav.max()), float(adv.min())
    g = lambda s, i: int((s.index[i] - e0).days)
    r = dict(segnale=t["signal"], ingresso=t["entry"], lato=t["side"], px_ingresso=round(px0, 2), expo=t["expo"],
             uscita="aperta" if aperta else t["exit"], motivo="aperta" if aperta else t["reason"], giorni=int((e1 - e0).days),
             stop0_pct=round(((t["stop0"] / px0 - 1) * sg) * 100, 1),
             mfe_pct=round(mfe * 100, 1), mfe_giorno=g(fav, int(fav.to_numpy().argmax())),
             mfe_chiusura_pct=round(float(cls.max()) * 100, 1),
             mae_pct=round(mae * 100, 1), mae_giorno=g(adv, int(adv.to_numpy().argmin())),
             uscita_pct=round(xm * 100, 1), pnl_pct=round((t["pnl_close"] if aperta else t["pnl"]) * 100, 1))
    r["restituito_punti"] = round((mfe - xm) * 100, 1)
    r["quota_restituita"] = round((mfe - xm) / mfe, 2) if mfe > 0.02 else np.nan
    first = {}
    for u in UP:
        hit = np.flatnonzero(fav.to_numpy() >= u / 100)
        first[u] = int(hit[0]) if len(hit) else None
        r[f"gg_a_+{u}"] = g(fav, first[u]) if first[u] is not None else np.nan
    for n in DN:
        hit = np.flatnonzero(adv.to_numpy() <= -n / 100)
        k = int(hit[0]) if len(hit) else None
        r[f"gg_a_-{n}"] = g(adv, k) if k is not None else np.nan
        prima = k is not None and (first[10] is None or k <= first[10])
        r[f"-{n}_prima_di_+10"] = ("=" if (prima and first[10] is not None and k == first[10]) else "sì") if prima else "no"
    # stop a −20% dal prezzo d'ingresso: primo giorno con tocco, prezzo di esecuzione (livello, o apertura se apre oltre)
    hit = np.flatnonzero(adv.to_numpy() <= -SL)
    if len(hit):
        k = int(hit[0]); lvl = px0 * (1 - SL * sg); o = float(d["open"].iloc[k])
        fill = min(o, lvl) if sg > 0 else max(o, lvl)
        dopo_fav = float(fav.iloc[k + 1:].max()) if k + 1 < len(d) else np.nan
        r.update(sl20="sì", sl20_data=str(d.index[k].date()), sl20_giorno=g(adv, k), sl20_px=round(fill, 2),
                 sl20_mfe_prima=round(float(fav.iloc[:k + 1].max()) * 100, 1) if k else round(max(0.0, float(fav.iloc[0])) * 100, 1),
                 sl20_fav_dopo_pct=round(dopo_fav * 100, 1) if dopo_fav == dopo_fav else np.nan)
    else:
        r.update(sl20="no", sl20_data="", sl20_giorno=np.nan, sl20_px=np.nan, sl20_mfe_prima=np.nan, sl20_fav_dopo_pct=np.nan)
    r["sl20_piu_stretto_di_stop0"] = "sì" if r["stop0_pct"] < -SL * 100 else "no"
    return r


def tutti() -> pd.DataFrame:
    rows = []
    for nome, asset, lungo, start in CAMPIONI:
        f = M.frame(asset, long=lungo)
        f = f[f["close"].notna()]
        L.setp(W)
        r = W.simulate(f, start=start)
        for t in r["trades"]:
            rows.append(dict(campione=nome, periodo="IS" if t["signal"] <= IS_END else "OOS", **percorso(f, t, False)))
        if r["open"]:
            t = r["open"]
            rows.append(dict(campione=nome, periodo="IS" if t["signal"] <= IS_END else "OOS", **percorso(f, t, True)))
    return pd.DataFrame(rows)


def riassunto(d: pd.DataFrame) -> str:
    out = []
    med = lambda s: f"{np.nanmedian(s):+.1f}" if s.notna().any() else "—"
    for nome, x in d.groupby("campione", sort=False):
        for per, y in (("tutte", x), ("IS ≤2022", x[x.periodo == "IS"]), ("OOS 2023→", x[x.periodo == "OOS"])):
            if not len(y):
                continue
            n = len(y)
            v = y[y.mfe_pct >= 10]
            out.append(
                f"{nome:13s} {per:10s} n={n:2d} · MFE mediano {med(y.mfe_pct)}% · MAE mediano {med(y.mae_pct)}% (peggiore {y.mae_pct.min():+.1f}%) · "
                f"uscita mediana {med(y.uscita_pct)}% · quota restituita mediana {np.nanmedian(y.quota_restituita)*100:.0f}% "
                f"(solo MFE ≥ 10%: {np.nanmedian(v.quota_restituita)*100:.0f}%, n={len(v)})")
            out.append(
                "   toccano " + " · ".join(f"+{u}%: {int(y[f'gg_a_+{u}'].notna().sum())}/{n} (mediana {np.nanmedian(y[f'gg_a_+{u}']):.0f} g)"
                                           if y[f'gg_a_+{u}'].notna().any() else f"+{u}%: 0/{n}" for u in UP))
            out.append(
                "   contro prima di +10%: " + " · ".join(f"−{k}%: {int((y[f'-{k}_prima_di_+10'] != 'no').sum())}/{n}" for k in DN)
                + " · toccano −X% in qualsiasi momento: " + " · ".join(f"−{k}%: {int(y[f'gg_a_-{k}'].notna().sum())}/{n}" for k in DN))
            out.append(
                f"   stop −20% dall'ingresso: scatterebbe in {int((y.sl20 == 'sì').sum())}/{n} · più stretto dello stop iniziale di W3.2 in "
                f"{int((y.sl20_piu_stretto_di_stop0 == 'sì').sum())}/{n} (stop iniziale W3.2 mediano {med(y.stop0_pct)}%, più largo {y.stop0_pct.min():+.1f}%)")
        out.append("")
    s = d[d.sl20 == "sì"]
    out.append("Operazioni che lo stop a −20% dal prezzo d'ingresso chiuderebbe (esito noto di W3.2 a fianco, nessun rendimento di variante):")
    cols = ["campione", "segnale", "lato", "px_ingresso", "expo", "stop0_pct", "sl20_data", "sl20_giorno", "sl20_px", "sl20_mfe_prima",
            "sl20_fav_dopo_pct", "uscita", "motivo", "uscita_pct", "pnl_pct", "mfe_pct"]
    out.append(s[cols].to_string(index=False) if len(s) else "   nessuna")
    return "\n".join(out)


if __name__ == "__main__":
    d = tutti()
    d.to_csv(HERE / "percorsi.csv", index=False)
    cols = ["campione", "segnale", "lato", "expo", "giorni", "motivo", "stop0_pct", "mfe_pct", "mfe_giorno", "mae_pct", "mae_giorno", "uscita_pct",
            "pnl_pct", "quota_restituita", "gg_a_+10", "gg_a_+15", "gg_a_+20", "gg_a_+30", "-10_prima_di_+10", "-15_prima_di_+10",
            "-20_prima_di_+10", "sl20"]
    pd.set_option("display.width", 250)
    txt = d[cols].to_string(index=False) + "\n\n" + riassunto(d)
    print(txt)
    (HERE / "percorsi.txt").write_text(txt + "\n")
