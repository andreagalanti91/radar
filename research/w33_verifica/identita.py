"""w33_verifica · controllo d'identità del motore (PREREG.md sez. 4). Stampa solo "identico"/"DIVERSO" e le differenze massime:
nessun capitale, rendimento o DD. Esce con codice 1 se un controllo fallisce.

A modifiche spente (o rese inerti) motore.simulate deve coincidere con radar.weekly.simulate: stessi trade (date, prezzi,
motivo), P&L per trade entro 1e-9, equity giornaliera entro 0,005 $, stessa posizione aperta. Più una prova di
funzionamento su dati sintetici dei rami attivi (TP, evento short, placebo, ritardi, portafoglio con tetto).
Uso: python3 research/w33_verifica/identita.py
"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import motore as M  # noqa: E402
from motore import W  # noqa: E402

KEYS = ("signal", "entry", "exit", "entry_px", "exit_px", "reason")


DATI = Path(os.environ.get("W33_DATI", QUI / "dati"))   # prova di funzionamento su dati sintetici (solo fase 1)
OUTD = Path(os.environ.get("W33_OUT", QUI))


def rd(n: str) -> pd.DataFrame:
    x = pd.read_csv(DATI / f"{n}.csv.gz", index_col=0, parse_dates=True)
    return x[x["close"].notna()]


def rh(n: str) -> pd.DataFrame:
    x = pd.read_csv(DATI / f"{n}_1h.csv.gz", index_col=0)
    x.index = pd.to_datetime(x.index, format="mixed")
    return x


def same(a: dict, b: dict) -> list[str]:
    err = []
    ta, tb = a["trades"], b["trades"]
    if len(ta) != len(tb):
        err.append(f"numero di trade diverso ({len(ta)} / {len(tb)})")
    for x, y in zip(ta, tb):
        for k in KEYS:
            if x[k] != y[k]:
                err.append(f"{x['entry']} {k} diverso")
        if abs(x["pnl"] - y["pnl"]) > 1e-9:
            err.append(f"{x['entry']} pnl diverso ({abs(x['pnl'] - y['pnl']):.2e})")
    ea, eb = a["equity"], b["equity"]
    if not ea.index.equals(eb.index):
        err.append("indici equity diversi")
    else:
        m = float((ea - eb).abs().max())
        if m >= 0.005:
            err.append(f"equity diversa (max {m:.4f} $)")
    oa, ob = a["open"], b["open"]
    if (oa is None) != (ob is None) or (oa and (oa["entry"] != ob["entry"] or abs(oa["pnl_close"] - ob["pnl_close"]) > 1e-9)):
        err.append("posizione aperta diversa")
    return err


def main() -> int:
    FB, FE = rd("btc"), rd("eth")
    HB, HE = rh("btc"), rh("eth")
    bad = 0
    out = []
    for name, fr, hh, st in (("BTC dal 2018", FB, HB, "2018-01-01"), ("BTC dal 2021", FB, HB, "2021-01-01"),
                             ("ETH da inizio dati", FE, HE, str(FE.index[0].date())), ("ETH dal 2021", FE, HE, "2021-01-01")):
        ref = W.simulate(fr, start=st)
        checks = {
            "modifiche spente": M.simulate(fr, start=st),
            "R esplicito 0,25/0,25": M.simulate(fr, start=st, R=(0.25, 0.25)),
            "TP long a 1e9 R": M.simulate(fr, start=st, tp=(1e9, 0.5)),
            "TP long 2,5R con quota 0": M.simulate(fr, start=st, tp=(2.5, 0.0)),
            "eccesso short con quota 0": M.simulate(fr, start=st, xs=dict(q=0.0, a=1.5, b=3.0)),
            "eccesso short a soglie 1e9": M.simulate(fr, start=st, xs=dict(q=0.5, a=1e9, b=1e9)),
            "candele orarie con ritardo 0": M.simulate(fr, start=st, delay=0, hourly=hh),
            "slippage esplicito 0,1%": M.simulate(fr, start=st, slip=0.001),
            "blocco vuoto": M.simulate(fr, start=st, block=[]),
        }
        for lab, r in checks.items():
            e = same(ref, r)
            out.append(f"- {name} · {lab}: {'identico' if not e else 'DIVERSO: ' + '; '.join(e[:4])}")
            bad += bool(e)
        # zero eventi/TP effettivi nei casi inerti
    # portafoglio senza tetto = due simulazioni separate
    st = "2021-01-01"
    pf = M.portfolio({"BTC": FB, "ETH": FE}, start=st)
    pf_cap = M.portfolio({"BTC": FB, "ETH": FE}, start=st, cap=1e9)
    for a, fr in (("BTC", FB), ("ETH", FE)):
        ref = W.simulate(fr, start=st)
        for lab, p in (("portafoglio senza tetto", pf), ("portafoglio con tetto 1e9", pf_cap)):
            e = same(ref, p["assets"][a])
            out.append(f"- {a} dal 2021 · {lab}: {'identico' if not e else 'DIVERSO: ' + '; '.join(e[:4])}")
            bad += bool(e)

    # prova di funzionamento su dati sintetici (rami attivi; nessun dato reale)
    rng = np.random.default_rng(1)
    n = 24 * 1400
    t = pd.date_range("2019-01-01", periods=n, freq="h")
    px = 5000 * np.exp(np.cumsum(rng.normal(0, 0.008, n)) + np.sin(np.arange(n) / 4000) * 0.9)
    h = pd.DataFrame({"open": px, "high": px * 1.002, "low": px * 0.998, "close": px}, index=t)
    d = h.resample("D").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    d["pf14z"] = np.sin(np.arange(len(d)) / 30.0)
    d["funding"] = 0.0001
    ok = []
    for kw in (dict(tp=(2.5, 0.5)), dict(xs=dict(q=0.5, a=1.5, b=3.0)), dict(tp=(2.5, 0.5), xs=dict(q=0.5, a=1.5, b=3.0)),
               dict(delay="1d"), dict(delay=4, hourly=h), dict(delay=24, hourly=h), dict(tp=(2.0, 0.67), delay=12, hourly=h),
               dict(forced_day={}, forced_q=0.5), dict(tp=(2.5, 0.5), forced_mult={}), dict(slip=0.005)):
        r = M.simulate(d, start="2019-12-01", **kw)
        ok.append(bool(np.isfinite(r["equity"].to_numpy()).all()))
    r = M.portfolio({"BTC": d, "ETH": d}, start="2019-12-01", R={"BTC": (0.25, 0.25), "ETH": (0.125, 0.125)}, cap=0.25)
    ok.append(bool(np.isfinite(r["equity"].to_numpy()).all()))
    out.append(f"- prova sintetica dei rami attivi: {sum(ok)}/{len(ok)} senza errori")
    bad += (not all(ok))
    print("\n".join(out))
    (OUTD / "identita.txt").write_text("\n".join(out) + "\n")
    if bad:
        print("CONTROLLO D'IDENTITÀ FALLITO")
        return 1
    print("Controllo d'identità superato")
    return 0


if __name__ == "__main__":
    sys.exit(main())
