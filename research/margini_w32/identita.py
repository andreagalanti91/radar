"""margini_w32 · controllo d'identità del motore (PREREG.md sez. 4). Stampa solo "identico"/"DIVERSO": nessun capitale,
rendimento o DD. Esce con codice 1 se un controllo fallisce.

1) Dati reali (research/w33_verifica/dati), SOLO a modifiche spente o rese inerti: motore.simulate deve coincidere con
   radar.weekly.simulate (stessi trade, P&L per trade entro 1e-9, equity entro 0,005 $, stessa posizione aperta).
2) Dati SINTETICI: (i) stesso risultato del motore di w33_verifica sui rami ereditati (eccesso short, ritardi, placebo
   long); (ii) prove di comportamento dei rami nuovi (H1–H6), ognuna con una proprietà verificata in modo indipendente.
Nessun ramo attivo viene eseguito sui dati reali.
Uso: python3 research/margini_w32/identita.py            (controllo completo, scrive identita.txt)
     python3 research/margini_w32/identita.py --sintetici DIR   (scrive in DIR un set di dati sintetici per provare esegui.py)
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
from motore import M33, W  # noqa: E402

KEYS = ("signal", "entry", "exit", "entry_px", "exit_px", "reason")
DATI = Path(os.environ.get("MW_DATI", QUI.parent / "w33_verifica" / "dati"))
H6F = Path(os.environ.get("MW_H6", QUI / "dati" / "bitstamp_btcusd_1d.csv.gz"))
OUTD = Path(os.environ.get("MW_OUT", QUI))


def rd(n: str) -> pd.DataFrame:
    x = pd.read_csv(DATI / f"{n}.csv.gz", index_col=0, parse_dates=True)
    return x[x["close"].notna()]


def rh(n: str) -> pd.DataFrame:
    x = pd.read_csv(DATI / f"{n}_1h.csv.gz", index_col=0)
    x.index = pd.to_datetime(x.index, format="mixed")
    return x


def rh6() -> pd.DataFrame:
    """Frame H6: solo prezzi Bitstamp; flusso e funding assenti (NaN)."""
    x = pd.read_csv(H6F, index_col=0, parse_dates=True)[["open", "high", "low", "close"]]
    x["pf14z"], x["funding"] = np.nan, np.nan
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


# ---------------------------------------------------------------------------------------------------- dati sintetici
def sintetico(seed: int, start: str, end: str, p0: float = 5000.0, salti: float = 0.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """salti > 0: scossoni casuali nelle prime ore di alcuni lunedì e crolli/rimbalzi improvvisi (per far scattare, nella
    prova di esegui.py, il salto dell'ingresso di H4a e le serie di stop di H5)."""
    rng = np.random.default_rng(seed)
    t = pd.date_range(start, pd.Timestamp(end) + pd.Timedelta(hours=23), freq="h")
    n = len(t)
    step = rng.normal(0, 0.008, n)
    if salti:
        lun = (t.dayofweek == 0) & (t.hour == 3) & (rng.random(n) < 0.5)
        step = step + lun * rng.choice([-1.0, 1.0], n) * salti + (rng.random(n) < 0.0015) * rng.choice([-1.0, 1.0], n) * 3 * salti
    px = p0 * np.exp(np.cumsum(step) + np.sin(np.arange(n) / 4000 + seed) * 0.9)
    h = pd.DataFrame({"open": px, "high": px * 1.002, "low": px * 0.998, "close": np.roll(px, -1)}, index=t)
    h.iloc[-1, 3] = px[-1]
    d = h.resample("D").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    k = np.arange(len(d))
    d["pf14z"] = 0.8 * np.sin(k / 30.0 + seed) + pd.Series(rng.normal(0, 0.5, len(d))).rolling(5, min_periods=1).mean().to_numpy()
    d["funding"] = 0.0003 + 0.0008 * np.sin(k / 45.0) + rng.normal(0, 0.0002, len(d))
    f7 = d["funding"].rolling(7).mean()
    d["funding_z"] = (f7 - f7.rolling(180, min_periods=90).mean()) / f7.rolling(180, min_periods=90).std()
    return d, h


def scrivi_sintetici(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for name, seed, st in (("btc", 11, "2016-06-01"), ("eth", 12, "2019-01-01")):
        d, h = sintetico(seed, st, "2026-12-07", salti=0.09)
        if name == "btc":
            d.loc[d.index < "2020-01-01", ["funding", "funding_z"]] = np.nan      # come il frame lungo reale
        d.to_csv(dest / f"{name}.csv.gz")
        h.to_csv(dest / f"{name}_1h.csv.gz")
    d, _ = sintetico(13, "2011-08-18", "2017-12-31", p0=10.0)
    d.index.name = "date"
    d[["open", "high", "low", "close"]].assign(volume=1.0).to_csv(dest / "bitstamp_btcusd_1d.csv.gz")
    print(f"dati sintetici scritti in {dest}")


class Spia(M.Sim):
    """Registra, giorno per giorno, lo stato del trade prima e dopo step_rest (per le prove di H3)."""

    def step_rest(self, i: int) -> None:
        pre = dict(self.tr) if self.side else None
        sig0 = self.tr["signal"] if self.side else None
        super().step_rest(i)
        post = dict(self.tr) if self.side and self.tr["signal"] == sig0 else None
        self.log = getattr(self, "log", [])
        self.log.append((i, pre, post))


def prove_sintetiche() -> list[tuple[str, bool]]:
    d, h = sintetico(2, "2019-01-01", "2022-12-31")
    st = "2019-12-01"
    out = []
    w0 = W.weekly_bars(d)

    # (i) rami ereditati: stesso risultato del motore di w33_verifica
    ok = True
    for kw in (dict(xs=dict(q=0.5, a=1.5, b=3.0)), dict(delay=4, hourly=h), dict(delay=24, hourly=h), dict(delay="1d"),
               dict(slip=0.005), dict(xs=dict(q=0.5, a=1.0, b=2.0), delay=12, hourly=h), dict(R=(0.1, 0.1))):
        a, b = M33.simulate(d, start=st, **kw), M.simulate(d, start=st, **kw)
        ok &= not same(a, b)
    r0 = M.simulate(d, start=st)
    longs = [t for t in r0["trades"] if t["side"] == "long" and t["i1"] - t["i0"] > 3]
    fd = {t["signal"]: t["i0"] + 2 for t in longs}
    ok &= not same(M33.simulate(d, start=st, forced_day=fd, forced_q=0.5), M.simulate(d, start=st, forced_day=fd, forced_q=0.5))
    out.append(("rami ereditati uguali al motore di w33_verifica (8 configurazioni)", bool(ok and len(longs) > 0)))

    # H1: banda sul flusso
    r = M.simulate(d, start=st, sig=dict(h_in=0.4, h_out=0.4))
    fl = w0["flow"]
    ent_ok = all((fl.loc[t["signal"]] > 0.4) if t["side"] == "long" else (fl.loc[t["signal"]] < -0.4) for t in r["trades"])
    dist_ok = all(abs(fl.loc[pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)]) > 0.4 for t in r["trades"] if t["reason"] == "dist")
    changed = bool(same(r0, r))
    out.append(("H1 banda: ingressi e uscite per distribuzione solo oltre la banda, e risultato diverso da W3.2",
                bool(ent_ok and dist_ok and changed and len(r["trades"]) > 0)))
    mag = M.settimanale(M.ruota(W.live_flow(d), 200))
    rp = M.simulate(d, start=st, sig=dict(h_in=0.4, h_out=0.4, mag=mag))
    sign_ok = all((fl.loc[t["signal"]] > 0) == (t["side"] == "long") for t in rp["trades"])
    rot = M.ruota(d["pf14z"], 77)
    out.append(("H1 placebo: segno vero, grandezza ruotata; la rotazione conserva i valori",
                bool(sign_ok and np.allclose(np.sort(rot.dropna()), np.sort(d["pf14z"].dropna())) and same(r, rp))))

    # H2: soglie di distribuzione
    ra = M.simulate(d, start=st, sig=dict(fund=(W.FUND_HOT / 2, W.FUND_COLD / 2)))
    f7 = w0["fund7"]
    ok_a = all((f7.loc[pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)] > W.FUND_HOT / 2) if t["side"] == "long" else
               (f7.loc[pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)] < W.FUND_COLD / 2)
               for t in ra["trades"] if t["reason"] == "dist")
    rb = M.simulate(d, start=st, sig=dict(fund_z=1.0))
    fz = M.settimanale(d["funding_z"])
    ok_b = all((fz.loc[pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)] >= 1.0) if t["side"] == "long" else
               (fz.loc[pd.Timestamp(t["exit"]) - pd.Timedelta(days=1)] <= -1.0)
               for t in rb["trades"] if t["reason"] == "dist")
    nd = [sum(t["reason"] == "dist" for t in x["trades"]) for x in (r0, ra, rb)]
    out.append((f"H2 soglie: uscite per distribuzione coerenti con le soglie (assolute dimezzate e z-score)",
                bool(ok_a and ok_b and nd[1] >= nd[0] and nd[1] > 0 and nd[2] > 0)))
    rpl = M.simulate(d, start=st, sig=dict(fund_z=1.0, fund_alt=M.settimanale(M.ruota(d["funding_z"], 300))))
    out.append(("H2 placebo: funding ruotato eseguito senza errori", bool(np.isfinite(rpl["equity"].to_numpy()).all())))

    # H3: trailing con ATR congelato (proprietà ricalcolate in modo indipendente dal registro giornaliero)
    for mode in ("entry", "best"):
        f2 = M.prep(d)
        s = Spia(f2, start=st, trail_mode=mode)
        s.run()
        good, n, exp_atr, prev_sig = True, 0, None, None
        for i, pre, post in s.log:
            if pre is None:
                continue
            sg = 1 if pre["side"] == "long" else -1
            if pre["signal"] != prev_sig:
                exp_atr, prev_sig = pre["atr"], pre["signal"]
            a = pre["atr"] if mode == "entry" else exp_atr
            tl = pre["best"] - sg * 2.5 * a
            stop = max(pre["stop"], tl) if sg > 0 else min(pre["stop"], tl)
            if post is not None:
                good &= abs(post["stop"] - stop) < 1e-9
                n += 1
                if post["best"] != pre["best"]:          # nuova miglior chiusura: ATRw noto in quel momento
                    day = s.idx[i]
                    exp_atr = float(s.w.loc[day, "atr"]) if (day.dayofweek == 6 and day in s.w.index) else pre["curatr"]
        diff = bool(same(r0, s.result()))
        out.append((f"H3 trailing '{mode}': livello di stop giornaliero uguale al ricalcolo indipendente, diverso da W3.2",
                    bool(good and n > 100 and diff)))
    rk = M.simulate(d, start=st, trail_k=2.0)
    out.append(("H3 moltiplicatore del trailing 2,0: risultato diverso da W3.2", bool(same(r0, rk))))

    # H4a: salto dell'ingresso lontano dalla chiusura del segnale (ritardo 8 ore)
    r8 = M.simulate(d, start=st, delay=8, hourly=h)
    for direz in ("abs", "adverse"):
        r = M.simulate(d, start=st, delay=8, hourly=h, skip_k=0.1, skip_dir=direz)
        tt = r["trades"] + ([r["open"]] if r["open"] else [])
        sgn = lambda t: 1 if t["side"] == "long" else -1  # noqa: E731
        in_ok = all((abs(t["gap_atr"]) <= 0.1) if direz == "abs" else (sgn(t) * t["gap_atr"] <= 0.1) for t in tt)
        sk_ok = all((abs(x["gap_atr"]) > 0.1) if direz == "abs" else (sgn(x) * x["gap_atr"] > 0.1) for x in r["skips"])
        out.append((f"H4a salto ({direz}): eseguiti solo gli ingressi entro la soglia, saltati quelli oltre",
                    bool(in_ok and sk_ok and len(r["skips"]) > 0 and same(r8, r))))
    sk = {r8["trades"][1]["signal"], r8["trades"][3]["signal"]}
    r = M.simulate(d, start=st, delay=8, hourly=h, skip_signals=sk)
    out.append(("H4a placebo: i segnali indicati non vengono eseguiti",
                bool({x["signal"] for x in r["skips"]} == sk and not any(t["signal"] in sk for t in r["trades"]))))

    # H4b: stop iniziale ancorato al prezzo eseguito
    r = M.simulate(d, start=st, delay=8, hourly=h, anchor="stop")
    a_ok = all(abs(t["stop0"] - (t["entry_px"] - (1 if t["side"] == "long" else -1) * 2.5 * t["atr"])) < 0.011
               for t in r["trades"])
    e_ok = all(t["expo"] == round(min(1.0, 0.25 / (2.5 * t["atr"] / t["sig_close"])), 3) for t in r["trades"])
    r2 = M.simulate(d, start=st, delay=8, hourly=h, anchor="stop+expo")
    e2_ok = all(abs(t["expo"] - min(1.0, 0.25 / (2.5 * t["atr"] / t["entry_px"]))) < 2e-3 for t in r2["trades"])
    out.append(("H4b ancoraggio: stop iniziale dal prezzo eseguito; esposizione invariata ('stop') o ricalcolata ('stop+expo')",
                bool(a_ok and e_ok and e2_ok and len(r["trades"]) > 0)))

    # H5: rischio dimezzato dopo n stop consecutivi in perdita (macchina a stati ricalcolata sull'elenco dei trade)
    for n_st in (1, 2):
        r = M.simulate(d, start=st, cut=(n_st, 0.5))
        tt = r["trades"] + ([r["open"]] if r["open"] else [])
        cnt, red, good = 0, False, True
        for t in tt:
            good &= (t["half"] == red) and abs(t["r"] - (0.125 if red else 0.25)) < 1e-12
            if t.get("exit") is None:
                break
            if t["pnl"] > 0:
                cnt, red = 0, False
            elif t["reason"] in ("stop", "trail") and t["pnl"] < 0:
                cnt += 1
                red = red or cnt >= n_st
            else:
                cnt = 0
        out.append((f"H5 dopo {n_st} stop: rischio dimezzato e ripristinato come da regola", bool(good and (n_st > 1 or r["n_half"] > 0))))
    r = M.simulate(d, start=st, half_idx={0, 2})
    tt = r["trades"]
    out.append(("H5 placebo: dimezzati solo gli ingressi indicati",
                bool(all((abs(t["r"] - 0.125) < 1e-12) == (t["ord"] in (0, 2)) for t in tt))))

    # H6: frame senza flusso né funding, vendita forzata su uno short
    d6 = d[["open", "high", "low", "close"]].copy()
    d6["pf14z"], d6["funding"] = np.nan, np.nan
    rn = M.simulate(d6, start=str(d6.index[0].date()), sig=dict(mode="noflow"))
    rs = M.simulate(d6, start=str(d6.index[0].date()), sig=dict(mode="S"))
    rw = W.simulate(d6, start=str(d6.index[0].date()))
    shorts = [t for t in rn["trades"] if t["side"] == "short" and t["i1"] - t["i0"] > 4]
    okf = False
    if shorts:
        t = shorts[0]
        rf = M.simulate(d6, start=str(d6.index[0].date()), sig=dict(mode="noflow"), forced_day={t["signal"]: t["i0"] + 2},
                        forced_q=0.5, xs=dict(q=0.5, a=1.5, b=3.0))
        g = next(x for x in rf["trades"] if x["signal"] == t["signal"])
        okf = g["part_kind"] == "placebo" and g["part_day"] == str(d6.index[t["i0"] + 3].date()) and \
            sum(x["part_done"] for x in rf["trades"]) == 1
    rx = M.simulate(d6, start=str(d6.index[0].date()), sig=dict(mode="noflow"), xs=dict(q=0.5, a=1.5, b=3.0))
    out.append(("H6: senza flusso W3.2 non entra mai, 'noflow' apre long e short, 'S' solo short; vendita forzata su short",
                bool(len(rw["trades"]) == 0 and any(t["side"] == "long" for t in rn["trades"]) and len(shorts) > 0 and
                     all(t["side"] == "short" for t in rs["trades"]) and len(rs["trades"]) > 0 and okf and
                     all(t["reason"] != "dist" for t in rn["trades"] + rs["trades"]) and
                     all(t["part_kind"] in (None, "xs") for t in rx["trades"]))))
    return out


def main() -> int:
    FB, FE = rd("btc"), rd("eth")
    HB, HE = rh("btc"), rh("eth")
    bad = 0
    out = []
    for name, fr, hh, st in (("BTC dal 2018", FB, HB, "2018-01-01"), ("BTC dal 2021", FB, HB, "2021-01-01"),
                             ("ETH da inizio dati", FE, HE, str(FE.index[0].date())), ("ETH dal 2021", FE, HE, "2021-01-01")):
        ref = W.simulate(fr, start=st)
        w = W.weekly_bars(fr)
        checks = {
            "modifiche spente": M.simulate(fr, start=st),
            "segnali ricalcolati con le soglie di W3.2": M.simulate(fr, start=st, sig=dict(fund=(W.FUND_HOT, W.FUND_COLD))),
            "banda sul flusso 0 con grandezza esplicita": M.simulate(fr, start=st, sig=dict(h_in=0.0, h_out=0.0, mag=w["flow"])),
            "trailing 2,5 esplicito": M.simulate(fr, start=st, trail_k=2.5),
            "salto ingresso a soglia 1e9": M.simulate(fr, start=st, skip_k=1e9),
            "salto ingresso a soglia 1e9 (solo avverso)": M.simulate(fr, start=st, skip_k=1e9, skip_dir="adverse"),
            "elenco segnali da saltare vuoto": M.simulate(fr, start=st, skip_signals=set()),
            "taglio del rischio dopo 1e9 stop": M.simulate(fr, start=st, cut=(10 ** 9, 0.5)),
            "taglio del rischio con fattore 1": M.simulate(fr, start=st, cut=(2, 1.0)),
            "elenco ingressi dimezzati vuoto": M.simulate(fr, start=st, half_idx=set()),
            "vendite forzate: elenco vuoto": M.simulate(fr, start=st, forced_day={}),
            "eccesso short con quota 0": M.simulate(fr, start=st, xs=dict(q=0.0, a=1.5, b=3.0)),
            "candele orarie con ritardo 0": M.simulate(fr, start=st, delay=0, hourly=hh),
            "slippage esplicito 0,1%": M.simulate(fr, start=st, slip=0.001),
            "blocco vuoto": M.simulate(fr, start=st, block=[]),
        }
        for lab, r in checks.items():
            e = same(ref, r)
            out.append(f"- {name} · {lab}: {'identico' if not e else 'DIVERSO: ' + '; '.join(e[:4])}")
            bad += bool(e)
    for lab, ok in prove_sintetiche():
        out.append(f"- sintetico · {lab}: {'ok' if ok else 'FALLITO'}")
        bad += (not ok)
    print("\n".join(out))
    (OUTD / "identita.txt").write_text("\n".join(out) + "\n")
    if bad:
        print("CONTROLLO D'IDENTITÀ FALLITO")
        return 1
    print("Controllo d'identità superato")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--sintetici":
        scrivi_sintetici(Path(sys.argv[2]))
        sys.exit(0)
    sys.exit(main())
