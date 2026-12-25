"""Valori di partenza e controllo del metodo del registro di fiducia (REGOLE.md). Uso: python riferimento.py <cache TRX> → riferimento.json"""
import json, math, sys, warnings
from datetime import date
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1]), str(H.parent / "w32_unita"), str(H.parent / "modello_apprendimento")]
import wu as U  # noqa: E402
from radar import scanner as S, weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
F = "2026-12-21"; fb, fe = (x[x["close"].notna()][:F] for x in (build_features(load_all()), build_features(load_asset("ETH")))); phi = lambda x: .5 * (1 + math.erf(x / 2 ** .5))  # noqa: E731


def base(e, a):
    r = e.dropna()[:a].resample("W-SUN").last().pct_change().dropna(); r = r[r.index <= a]; return dict(sharpe=round(float(r.mean() / r.std() * 52.18 ** .5), 2), vol=round(float(r.std() * 52.18 ** .5), 3), anni=round(len(r) / 52.18, 1))


s = S.cache_moneta(S.TRX, Path(sys.argv[1]), date.fromisoformat(S.TRX_SINCE), S.SEED_DIR); ft = S.feats(s["spot"], s["perp"], s["funding"], fine=date(2026, 12, 21))
b, e, t = W.simulate(fb), W.simulate(fe), S.simula_con_cancello(ft, S.cancello(fb)); B, E = (o["equity"].dropna() / 1e4 for o in (b, e)); X = t["equity"].dropna(); X = X / X.iloc[0]
rb = B / B.shift(1).fillna(1) - 1; O, _ = U.conto_opzioni(rb, fb["close"], U.operazioni_opzioni(), 0.05, [x["entry"] for x in b["trades"] + ([b["open"]] if b["open"] else [])])
Xu = X.reindex(B.index); Xu = Xu / Xu.iloc[0]; out = {"w32_btc": base(B, W.ASSET_LIVE_START["BTC"]), "w32_eth": base(E, W.ASSET_LIVE_START["ETH"]), "conto_unico": base(5 / 12 * (O + E) + Xu / 6, F), "trx": base(X, "2026-11-25")}
print("TRX dal", X.index[0].date()); [print(k, v) for k, v in out.items()]
# soglia: falso allarme 5% guardando ogni settimana dalla 26ª alla 156ª (il risultato segue le attese)
rg = np.random.default_rng(7); Z = rg.normal(size=(40000, 156)).cumsum(1) / np.sqrt(np.arange(1, 157)); so = round(float(-np.quantile(Z[:, 25:].min(1), .05)), 2); print("soglia", so)
D = np.arange(1, 157) / 52.18
for q in (0, -.5, -1, -2): z = Z + (q - .65) * np.sqrt(D); print(f"  atteso 0,65, vero {q}: segnalata entro 1/2/3 anni", [round(100 * float((z[:, 25:n].min(1) <= -so).mean())) for n in (52, 104, 156)], "%")
# controllo del metodo: partenza su primi anni, poi tre anni veri
import importlib.util as iu  # noqa: E402
sp = iu.spec_from_file_location('ma_run', H.parent / 'modello_apprendimento/run.py'); R = iu.module_from_spec(sp); sp.loader.exec_module(R)  # tre cartelle hanno un run.py
G, _, _ = R.gruppi(); righe = []
for g, (Q, da) in G.items():
    p, v = Q[:"2023-11-30"], Q["2023-12-01":]
    for k in Q:
        a = p[k][p[k].ne(0).cumsum() > 0]
        if len(a) > 60 and a.std() > 0: n = len(a) / 52.18; sh = a.mean() / a.std() * 52.18 ** .5; righe.append((g, k, sh, phi(.5 * sh / math.sqrt(1 / n + .25)), phi(sh / math.sqrt(1 / n)), v[k].mean() / v[k].std() * 52.18 ** .5 if v[k].std() > 0 else 0))
T = pd.DataFrame(righe, columns=["g", "k", "prima", "scettica", "piena", "dopo"]); T["ok"] = T.dopo > 0
for g, x in T.groupby("g"): print(f"{g}: {len(x)} strategie, fiducia scettica media {100 * x.scettica.mean():.0f}%, piena {100 * x.piena.mean():.0f}%, poi in guadagno {100 * x.ok.mean():.0f}% | Sharpe prima {x.prima.mean():.2f}, dopo {x.dopo.mean():.2f} | errore (Brier) scettica {((x.scettica - x.ok) ** 2).mean():.3f}, piena {((x.piena - x.ok) ** 2).mean():.3f}")
T["fascia"] = pd.cut(T.scettica, [0, .5, .7, .85, 1]); print(T.groupby("fascia", observed=True).agg(n=("ok", "size"), fiducia=("scettica", "mean"), guadagno=("ok", "mean"), sharpe_dopo=("dopo", "mean")).round(2).to_string())
json.dump(dict(base=out, soglia=so), open(H / "riferimento.json", "w"), indent=1)
