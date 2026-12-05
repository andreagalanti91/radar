"""Dati VERI per l'anteprima della card (stato/ux-varianti/funding/dati.json): ultimi 7 giorni di funding (pagamenti 8h e
campioni orari dal vivo), flusso perp orario, pf14z giornaliero e stime per la domenica. Sola lettura di radar/ e data/."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from radar.data import load_all
from radar.features import build_features
from radar import weekly as W
H = Path(__file__).resolve().parent; OUT = ROOT / "stato/ux-varianti/funding/dati.json"

f = build_features(load_all()); f = f[f["close"].notna()]
st = json.load(open(ROOT / "data/state.json"))["weekly"]; side = st["side"]; sg = 1 if side == "long" else -1
p8 = pd.read_csv(H / "cache/fund8h.csv", parse_dates=["t"]); p8["t"] = p8["t"].dt.round("h"); p8 = p8.groupby("t")["rate"].last()
cz = pd.read_csv(ROOT / "data/cz_funding_8h.csv", parse_dates=["time"]).set_index("time")["BTC"].dropna()
p8 = pd.concat([p8, cz[~cz.index.isin(p8.index)]]).sort_index()
live = pd.read_csv(ROOT / "data/funding_live.csv", parse_dates=["time"]); live = live[live.asset == "BTC"].set_index("time")["binance"].dropna()
now = max(live.index.max(), p8.index.max())
D = now.normalize(); S = D + pd.Timedelta(days=(6 - D.dayofweek))            # domenica della settimana in corso
week = pd.date_range(S - pd.Timedelta(days=6), S)
fund_d = f["funding"].fillna(0)

def proj(t):
    """fund7 di domenica stimato al tempo t: giorni chiusi + pagamenti di oggi + mancanti alla media degli ultimi 3 pagamenti."""
    d0 = t.normalize(); kn = [fund_d[d] for d in week if d < d0 and d in fund_d.index]
    paid = [p8[d0 + pd.Timedelta(hours=h)] for h in (0, 8, 16) if d0 + pd.Timedelta(hours=h) <= t and d0 + pd.Timedelta(hours=h) in p8.index]
    last3 = float(p8[p8.index <= t].iloc[-3:].mean())
    rem = 3 * len([d for d in week if d >= d0]) - len(paid)
    return (sum(kn) + sum(paid) + rem * last3) / 7, last3

fp, last3 = proj(now); fp24, _ = proj(now - pd.Timedelta(hours=24))
fund7_now = float(fund_d.iloc[-7:].mean())
thr = W.FUND_HOT if sg > 0 else W.FUND_COLD
# flusso
t1 = pd.read_csv(ROOT / "data/taker_1h.csv", parse_dates=["t"]).set_index("t")
hh = t1[t1.index >= now - pd.Timedelta(days=7)]
pflow_h = (2 * hh["perp_taker"] / hh["perp_vol"] - 1)
czd = pd.read_csv(ROOT / "data/cz_daily.csv", parse_dates=["date"]); czd = czd[czd.exchange == "binance"].set_index("date")
pf = f["pf14z"].dropna(); flow_now = float(W.live_flow(f).dropna().iloc[-1])
flow_days = [S - pd.Timedelta(days=k) for k in (3, 2, 1)]
last_pf = float(pf.iloc[-1])
flow_est = float(np.mean([pf[d] if d in pf.index else last_pf for d in flow_days]))
flow_est24 = float(np.mean([pf[d] if d in pf.index and d < pf.index[-1] else float(pf.iloc[-2]) for d in flow_days]))
out = {
  "asof": str(now), "side": side, "domenica": str(S.date()),
  "funding": {"soglia_giorno": thr, "fund7_ora": fund7_now, "stima_domenica": fp, "stima_24h_prima": fp24,
              "media_ultimi_3_pagamenti_8h": last3, "ultimo_campione_orario": float(live.iloc[-1]), "ultimo_campione_t": str(live.index[-1]),
              "pagamenti_8h": [[str(t), float(v)] for t, v in p8[p8.index >= now - pd.Timedelta(days=7)].items()],
              "campioni_orari": [[str(t), float(v)] for t, v in live[live.index >= now - pd.Timedelta(days=7)].items()],
              "giorni_settimana": [[str(d.date()), float(fund_d[d]) if d in fund_d.index and d < D else None] for d in week]},
  "flusso": {"live_flow_ora": flow_now, "stima_domenica": flow_est, "stima_24h_prima": flow_est24,
             "pf14z_giorni": [[str(d.date()), round(float(v), 3)] for d, v in pf.iloc[-14:].items()],
             "orario_perp": [[str(t), None if pd.isna(v) else round(float(v), 4)] for t, v in pflow_h.items()],
             "oggi_parziale_coinalyze": None if D not in czd.index else round(float(czd.loc[D, "flow"]), 4),
             "ultima_ora_perp": str(t1["perp_vol"].dropna().index.max())},
}
fok = fp > thr if sg > 0 else fp < thr
flok = flow_est < 0 if sg > 0 else flow_est > 0
prog = fp / thr if sg > 0 else fp / thr               # >= 1: soglia raggiunta; negativo: funding dal lato opposto
prog24 = fp24 / thr
if fok and flok: frase = "attiva"
elif prog >= 0.8: frase = "vicina"
elif prog < 0.5: frase = "lontana"
else: frase = "si avvicina" if prog > prog24 + 0.1 else "si allontana" if prog < prog24 - 0.1 else "stabile"
out["esito"] = {"funding_ok": bool(fok), "flusso_ok": bool(flok), "progresso_funding": prog, "progresso_24h_prima": prog24, "frase": frase}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in out.items() if k not in ("funding", "flusso")}, ensure_ascii=False))
print({k: v for k, v in out["funding"].items() if not isinstance(v, list)}); print({k: v for k, v in out["flusso"].items() if not isinstance(v, list)})
print(out["flusso"]["pf14z_giorni"]); print(out["funding"]["giorni_settimana"]); print(len(out["flusso"]["orario_perp"]), len(out["funding"]["campioni_orari"]))
