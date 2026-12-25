"""Riferimento del conto unico: 2021 → 21/12/2026, 10.000 $. Conto BTC con opzioni = research/w32_unita/wu.conto_opzioni; TRX = motore del tool.
Descrittivo: unisce due studi già chiusi (lezioni 162 e 123), nessuna regola nuova. Uso: python riferimento.py <cache TRX>."""
import json, sys, warnings
from datetime import date
from pathlib import Path
import pandas as pd
warnings.filterwarnings("ignore"); H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1]), str(H.parent / "w32_unita")]
import wu as U  # noqa: E402
from radar import scanner as S, weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
F = "2026-12-21"; fb, fe = (x[x["close"].notna()][:F] for x in (build_features(load_all()), build_features(load_asset("ETH"))))
s = S.cache_moneta(S.TRX, Path(sys.argv[1]), date.fromisoformat(S.TRX_SINCE), S.SEED_DIR); ft = S.feats(s["spot"], s["perp"], s["funding"], fine=date(2026, 12, 21))
b, e, t = W.simulate(fb), W.simulate(fe), S.simula_con_cancello(ft, S.cancello(fb), start="2021-01-01"); un = lambda o: o["equity"].dropna() / 10000  # noqa: E731
B, E, X = un(b), un(e), un(t).reindex(un(b).index); rb = B / B.shift(1).fillna(1) - 1; ing = [x["entry"] for x in b["trades"] + ([b["open"]] if b["open"] else [])]
O, _ = U.conto_opzioni(rb, fb["close"], U.operazioni_opzioni(), 0.05, ing)


def m(v): a = (v.index[-1] - v.index[0]).days / 365.25; r = v.pct_change().dropna(); c = v.iloc[-1] ** (1 / a) - 1; d = (v / v.cummax() - 1).min(); return dict(finale=round(1e4 * v.iloc[-1]), calo=round(100 * d, 1), cagr=round(100 * c, 1), sharpe=round(r.mean() / r.std() * 365 ** .5, 2), mar=round(c / -d, 2))


R = {"W3.2 (BTC + ETH)": (B + E) / 2, "W3.2 + opzioni": (O + E) / 2, "W3.2 + TRX 1/6": 5 / 12 * (B + E) + X / 6, "Conto unico": 5 / 12 * (O + E) + X / 6}
out = {k: dict(m(v), p1=m(v[:"2023-12-31"]), p2=m(v["2023-12-31":] / v["2023-12-31"])) for k, v in R.items()}; print(f"{X.isna().sum()} giorni TRX mancanti")
for k, v in out.items(): print(k, v)
(H / "riferimento.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
