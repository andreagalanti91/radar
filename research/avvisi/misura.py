"""Taratura di 4 avvisi Telegram INFORMATIVI (non segnali, nessun effetto su W3.2) sui dati storici dal 01/01/2021.

Uso (dalla radice del repo; prima research/avvisi/scarica.sh per gli orari mancanti):
    python3 research/avvisi/misura.py            # scrive research/avvisi/risultati.json e research/avvisi/tabelle.md
Deterministico: nessun numero casuale (le verifiche a campione usano passi fissi). Regole e griglie: research/avvisi/PREREG.md.
Funzioni del tool importate, non riscritte: weekly.simulate/_decide/plan/STOP_K, preview.project/current_flow/thresholds/
scenarios/outcome/_week_close, livelli.struttura/atr, data.load_all/load_asset, features.build_features.
"""
from __future__ import annotations

import glob
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from radar import livelli, preview, weekly as W  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402

START = pd.Timestamp("2021-01-01")
END = pd.Timestamp("2026-12-02 23:00")          # ultima candela oraria comune (dati giornalieri fino al 02/12/2026)
L12 = pd.Timestamp("2025-12-03")
PERIODS = {"2021→oggi": (START, END + pd.Timedelta(hours=1)), "2021–23": (START, pd.Timestamp("2024-01-01")),
           "2024→oggi": (pd.Timestamp("2024-01-01"), END + pd.Timedelta(hours=1)), "ultimi 12 mesi": (L12, END + pd.Timedelta(hours=1))}
ASSETS = ("BTC", "ETH")
ROME = "Europe/Rome"

F_VARIANTS = ("F0", "F6", "F12", "F24", "FV", "FD")
X_GRID = (0.005, 0.01, 0.015, 0.02)
X_EXT = (0.03, 0.05)          # estensione DESCRITTIVA non preregistrata (dichiarata in RISULTATI.md): mai usata per la scelta
K_GRID, K_EXT = (2.0, 2.5, 3.0, 3.5), (4.0, 5.0, 6.0)
B_VARIANTS = ("C2", "M03", "C2oM")
SIG_N, SIG_MIN = 720, 600
PAUSE_STOP, PAUSE_MOVE, PAUSE_BRK, RIENTRO_H = 12, 6, 120, 120


# ------------------------------------------------------------------ dati
def _zips(pattern: str) -> pd.DataFrame:
    rows = []
    for p in sorted(glob.glob(str(HERE / "dati" / "raw" / pattern))):
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                d = pd.read_csv(z.open(n), header=None).iloc[:, :5]
                rows.append(d)
    d = pd.concat(rows)
    d.columns = ["t", "open", "high", "low", "close"]
    d = d[pd.to_numeric(d["t"], errors="coerce").notna()].astype(float)
    t = d["t"].astype("int64")
    t = np.where(t > 10**14, t // 1000, t)                     # dal 2025 i klines spot sono in microsecondi
    d.index = pd.to_datetime(t, unit="ms")
    return d.drop(columns="t").sort_index()


def hourly(asset: str) -> pd.DataFrame:
    if asset == "BTC":
        a = _zips("BTCUSDT-1h-*.zip")
        b = pd.read_csv(ROOT / "data" / "spot_1h.csv", index_col=0, parse_dates=True)
        h = pd.concat([a[a.index < b.index[0]], b])
    else:
        h = _zips("ETHUSDT-1h-*.zip")
    h = h[~h.index.duplicated(keep="last")].sort_index()
    return h[(h.index >= START - pd.Timedelta(days=60)) & (h.index <= END)]


def daily(asset: str) -> pd.DataFrame:
    f = build_features(load_all() if asset == "BTC" else load_asset(asset))
    return f[f.index <= END.normalize()]


# ------------------------------------------------------------------ stato W3.2 giorno per giorno (simulate sui dati fino a D)
def states(f: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    """Per ogni giorno D: stato di W3.2 come lo vede il tool con i dati giornalieri fino a D (valido nelle ore di D+1)."""
    out = {}
    for D in days:
        r = W.simulate(f.loc[:D])
        o, p = r["open"], r["pending"]
        if o is not None:
            st = {"status": "uscita" if p and p["kind"] == "exit" else "aperto", "side": 1 if o["side"] == "long" else -1,
                  "sig": o["signal"], "level": float(o["trail"])}
        elif p is not None and p["kind"] == "enter":
            wk = r["weekly"].iloc[-1]
            pl = W.plan(p["arg"], float(wk["close"]), float(wk["atr"]), float(wk["ema21"]), 10000.0)
            st = {"status": "segnale", "side": p["arg"], "sig": p["date"], "level": float(pl["stop"]),
                  "trail_dist": float(pl["trail_dist"])}
        else:
            st = {"status": "nessuno", "side": 0}
        out[D] = st
    return out


# ------------------------------------------------------------------ avviso 1: segnale in formazione
def bands_of(fD: pd.DataFrame) -> list[dict]:
    w = W.weekly_bars(fD)
    return preview.scenarios(fD, 0, preview.current_flow(fD), preview.thresholds(w))


def band_outcome(bands: list[dict], C: float) -> str:
    for b in bands:
        if (b["lo"] is None or C >= b["lo"]) and (b["hi"] is None or C < b["hi"]):
            return b["outcome"]
    return "none"


def formation(f: pd.DataFrame, h: pd.DataFrame, st: dict, truth: dict) -> dict:
    """truth: {domenica: lato dell'ingresso vero (+1/-1)}. Ritorna avvisi per variante e verifica a campione."""
    cache, rows = {}, []
    for t, C in h["close"].items():
        T = t + pd.Timedelta(hours=1)
        if T < START:
            continue
        D = T.normalize() - pd.Timedelta(days=1)
        s = st.get(D)
        if s is None:
            continue
        S = preview._week_close(D)
        if s["status"] != "nessuno":
            rows.append((T, S, 0, C, D))
            continue
        if D not in cache:
            cache[D] = bands_of(f.loc[:D])
        o = band_outcome(cache[D], float(C))
        rows.append((T, S, 1 if o == "long" else -1 if o == "short" else 0, C, D))
    df = pd.DataFrame(rows, columns=["T", "S", "cond", "C", "D"])
    # verifica a campione: fascia giornaliera contro preview.outcome (proiezione completa) ogni 997 ore
    chk = df[df["D"].isin(list(cache))].iloc[::997]
    mism = sum(preview.outcome(f.loc[:r.D], float(r.C), 0) not in (("long" if r.cond > 0 else "short") if r.cond else "none",)
               for r in chk.itertuples())
    # lunghezza delle sequenze consecutive (stesso lato, stessa settimana)
    run, prev = [], (None, 0)
    n = 0
    for S, c in zip(df["S"], df["cond"]):
        n = n + 1 if c != 0 and (S, c) == prev else (1 if c != 0 else 0)
        prev = (S, c)
        run.append(n)
    df["run"] = run
    al = {v: [] for v in F_VARIANTS}
    for S, g in df.groupby("S"):
        fri = S - pd.Timedelta(days=2) + pd.Timedelta(hours=20)
        sun20 = S + pd.Timedelta(hours=20)
        rules = {"F0": g["run"] >= 1, "F6": g["run"] >= 6, "F12": g["run"] >= 12, "F24": g["run"] >= 24,
                 "FV": (g["T"] >= fri) & (g["run"] >= 6), "FD": (g["T"] == sun20) & (g["cond"] != 0)}
        for v, m in rules.items():
            hit = g[m]
            if len(hit):
                r = hit.iloc[0]
                al[v].append({"T": r["T"], "S": S, "side": int(r["cond"]),
                              "ok": truth.get(S) == int(r["cond"]),
                              "lead_h": (S + pd.Timedelta(days=1) - r["T"]) / pd.Timedelta(hours=1)})
    return {"alerts": al, "check_n": len(chk), "check_mismatch": int(mism), "hours_true": int((df["cond"] != 0).sum()),
            "hours": len(df)}


# ------------------------------------------------------------------ avviso 2: stop vicino
def stop_levels(h: pd.DataFrame, st: dict) -> pd.DataFrame:
    """Livello sorvegliato ora per ora (come weekly.check_intraday) e chiave della posizione."""
    lev, sig, side = np.full(len(h), np.nan), [None] * len(h), np.zeros(len(h), int)
    first_open = h["open"].groupby(h.index.normalize()).first()
    for i, t in enumerate(h.index):
        D = t.normalize() - pd.Timedelta(days=1)
        s = st.get(D)
        if not s or s["status"] not in ("aperto", "segnale"):
            continue
        L = s["level"]
        if s["status"] == "segnale":
            tl = float(first_open[t.normalize()]) - s["side"] * s["trail_dist"]
            L = max(L, tl) if s["side"] > 0 else min(L, tl)
        lev[i], sig[i], side[i] = L, s["sig"], s["side"]
    out = h.copy()
    out["level"], out["sig"], out["side"] = lev, sig, side
    sg = out["side"]
    out["touch"] = ((sg > 0) & (out["low"] <= out["level"])) | ((sg < 0) & (out["high"] >= out["level"]))
    return out


def near_stop(hs: pd.DataFrame, X: float) -> list[dict]:
    T = hs.index + pd.Timedelta(hours=1)
    C, L, sg, sig, touch = (hs[k].to_numpy() for k in ("close", "level", "side", "sig", "touch"))
    touched_day, last, out = set(), {}, []
    for i in range(len(hs)):
        if sg[i] == 0 or np.isnan(L[i]):
            continue
        day = (sig[i], hs.index[i].normalize())
        if touch[i]:
            touched_day.add(day)
            continue
        if day in touched_day:
            continue
        dist = (C[i] - L[i]) / C[i] * sg[i]
        if not (0 < dist <= X):
            continue
        key = (sig[i], round(float(L[i])))
        if key in last and T[i] - last[key] < pd.Timedelta(hours=PAUSE_STOP):
            continue
        last[key] = T[i]
        res = {"T": T[i], "dist": float(dist)}
        for H in (24, 72):
            j = slice(i + 1, i + 1 + H)
            same = sig[j] == sig[i]
            res[f"hit{H}"] = bool((touch[j] & same).any())
        out.append(res)
    return out


def stop_base(hs: pd.DataFrame) -> dict:
    """Quota base: un'ora qualsiasi con posizione aperta, stop toccato nelle 24/72 ore dopo (stessa posizione)."""
    sig, touch = hs["sig"].to_numpy(), hs["touch"].to_numpy()
    res = {24: [], 72: []}
    for i in range(len(hs)):
        if pd.isna(sig[i]) or touch[i]:
            continue
        for H in (24, 72):
            j = slice(i + 1, i + 1 + H)
            res[H].append(bool((touch[j] & (sig[j] == sig[i])).any()))
    return {f"hit{H}": float(np.mean(v)) if v else None for H, v in res.items()} | {"ore": len(res[24])}


# ------------------------------------------------------------------ avviso 3: movimento forte
def moves(h: pd.DataFrame, k: float, mode: str) -> list[dict]:
    full = h["close"].reindex(pd.date_range(h.index[0], h.index[-1], freq="h"))
    lr = np.log(full).diff()
    sig = lr.rolling(SIG_N, min_periods=SIG_MIN).std().shift(1)
    r4 = np.log(full / full.shift(4))
    e1 = (lr.abs() > k * sig)
    e4 = (r4.abs() > k * sig * 2.0)
    ev = e1 if mode == "1h" else e4 if mode == "4h" else (e1 | e4)
    ret = np.where(e1 & (mode != "4h"), lr, r4)
    out, last = [], {}
    for t in ev.index[ev.fillna(False).to_numpy()]:
        T = t + pd.Timedelta(hours=1)
        if T < START:
            continue
        d = 1 if ret[ev.index.get_loc(t)] > 0 else -1
        if d in last and T - last[d] < pd.Timedelta(hours=PAUSE_MOVE):
            continue
        last[d] = T
        out.append({"T": T, "dir": d})
    return out


# ------------------------------------------------------------------ avviso 4: rottura di livello
def level_book(f: pd.DataFrame, days) -> dict:
    """Per ogni giorno D: prezzi di tutte le fasce di livelli.struttura (dati fino a D) e ATR giornaliero; cache per settimane."""
    d = f[["open", "high", "low", "close"]].dropna()
    book, cache = {}, {}
    for D in days:
        dd = d.loc[:D]
        nw = len(livelli.weekly(dd))
        if nw not in cache:
            lv = livelli.struttura(dd, float(dd["close"].iloc[-1]), raggio=1e9, minimo=10**9, massimo=10**9)
            cache[nw] = np.array(sorted(x["prezzo"] for x in lv))
        book[D] = (cache[nw], livelli.atr(dd))
    return book


def breakouts(h: pd.DataFrame, book: dict) -> dict:
    C = h["close"].to_numpy(float)
    T = h.index + pd.Timedelta(hours=1)
    days = h.index.normalize() - pd.Timedelta(days=1)
    cand = []          # incroci grezzi della resistenza/supporto più vicini alla chiusura precedente
    for i in range(1, len(h)):
        b = book.get(days[i])
        if b is None or T[i] < START:
            continue
        lv, atr = b
        P = C[i - 1]
        up = lv[lv > P]
        dn = lv[lv <= P]
        if len(up) and C[i] > up[0]:
            cand.append((i, float(up[0]), 1, atr))
        elif len(dn) and C[i] < dn[-1]:
            cand.append((i, float(dn[-1]), -1, atr))
    out = {v: [] for v in B_VARIANTS} | {"grezzi": []}
    last = {v: {} for v in out}
    for i, L, d, atr in cand:
        conf = {"grezzi": i, "C2": None, "M03": None}
        j = i
        while j < len(C) and d * (C[j] - L) > 0 and j - i <= RIENTRO_H:
            if conf["C2"] is None and j == i + 1:
                conf["C2"] = j
            if conf["M03"] is None and d * (C[j] - L) > 0.3 * atr:
                conf["M03"] = j
            j += 1
        c2m = [x for x in (conf["C2"], conf["M03"]) if x is not None]
        conf["C2oM"] = min(c2m) if c2m else None
        for v in out:
            jj = conf[v]
            if jj is None:
                continue
            key = (round(L, 2), d)
            if key in last[v] and T[jj] - last[v][key] < pd.Timedelta(hours=PAUSE_BRK):
                continue
            last[v][key] = T[jj]
            back = C[jj + 1: jj + 1 + RIENTRO_H]
            out[v].append({"T": T[jj], "dir": d, "level": L, "rientro": bool((d * (back - L) < 0).any()),
                           "full": len(back) == RIENTRO_H})
    return out


# ------------------------------------------------------------------ riepiloghi
def months(a, b) -> float:
    return (b - a) / pd.Timedelta(days=30.4375)


def per_month(ts, period) -> float:
    a, b = PERIODS[period]
    return sum(a <= t < b for t in ts) / months(a, b)


def sel(items, period):
    a, b = PERIODS[period]
    return [x for x in items if a <= x["T"] < b]


def night(T: pd.Timestamp) -> bool:
    hh = T.tz_localize("UTC").tz_convert(ROME).hour
    return hh >= 23 or hh < 7


def main() -> None:
    res = {"prereg_sha256": hashlib.sha256((HERE / "PREREG.md").read_bytes()).hexdigest(), "assets": {}}
    for a in ASSETS:
        print(f"[{a}] dati", flush=True)
        f, h = daily(a), hourly(a)
        gaps = int(len(pd.date_range(h.index[0], h.index[-1], freq="h")) - len(h))
        dclose = h["close"][h.index.hour == 23]
        dclose.index = dclose.index.normalize()
        diff = (dclose / f["close"].reindex(dclose.index) - 1).abs().dropna()
        days = f.index[(f.index >= START - pd.Timedelta(days=2)) & (f.index <= END.normalize())]
        print(f"[{a}] stati W3.2 ({len(days)} giorni)", flush=True)
        st = states(f, days)
        full = W.simulate(f)
        trades = [t for t in full["trades"] + ([full["open"]] if full["open"] else []) if pd.Timestamp(t["signal"]) >= START]
        truth = {pd.Timestamp(t["signal"]): (1 if t["side"] == "long" else -1) for t in trades}
        if full["pending"] and full["pending"]["kind"] == "enter":
            truth[pd.Timestamp(full["pending"]["date"])] = full["pending"]["arg"]
        A = {"ore": len(h), "ore_mancanti": gaps, "diff_chiusura_max_pct": round(float(diff.max()) * 100, 3),
             "ingressi_veri": [{"S": str(k.date()), "side": v} for k, v in sorted(truth.items())]}
        print(f"[{a}] avviso 1", flush=True)
        fm = formation(f, h, st, truth)
        A["formazione"] = {"verifica_campione": [fm["check_n"], fm["check_mismatch"]], "ore_vere": fm["hours_true"],
                           "ore": fm["hours"], "varianti": {}}
        for v, al in fm["alerts"].items():
            A["formazione"]["varianti"][v] = {}
            for p in PERIODS:
                x = sel(al, p)
                pa, pb = PERIODS[p]
                tr = [S for S in truth if pa <= S < pb]
                cov = [any(y["S"] == S and y["side"] == truth[S] for y in x) for S in tr]
                A["formazione"]["varianti"][v][p] = {
                    "avvisi": len(x), "al_mese": round(per_month([y["T"] for y in x], p), 2),
                    "precisione": round(float(np.mean([y["ok"] for y in x])), 3) if x else None,
                    "ingressi": len(tr), "coperti": int(sum(cov)),
                    "copertura": round(float(np.mean(cov)), 3) if cov else None,
                    "anticipo_medio_h": round(float(np.mean([y["lead_h"] for y in x if y["ok"]])), 1) if any(y["ok"] for y in x) else None}
            A["formazione"]["varianti"][v]["_lista"] = [{"T": str(y["T"]), "S": str(y["S"].date()), "side": y["side"], "ok": y["ok"]}
                                                      for y in al]
        A["formazione"]["mancati"] = {v: [str(S.date()) for S in sorted(truth) if not any(y["S"] == S and y["side"] == truth[S]
                                                                                     for y in fm["alerts"][v])] for v in F_VARIANTS}
        print(f"[{a}] avviso 2", flush=True)
        hh = h[h.index >= START]
        hs = stop_levels(hh, st)
        pos_months = {p: months(*PERIODS[p]) * float(((hs["sig"].notna()) & (hs.index >= PERIODS[p][0]) &
                                                      (hs.index < PERIODS[p][1])).sum()) /
                      max(1, int(((hs.index >= PERIODS[p][0]) & (hs.index < PERIODS[p][1])).sum())) for p in PERIODS}
        A["stop"] = {"base": stop_base(hs), "varianti": {}}
        stop_alerts = {}
        # stop toccati davvero (primo tocco orario per posizione) e quanti erano stati preceduti da un avviso nelle 72 ore
        first_touch = hs[hs["touch"]].groupby("sig").head(1)
        A["stop"]["tocchi"] = [{"T": str(t + pd.Timedelta(hours=1)), "sig": s} for t, s in first_touch["sig"].items()]
        for X in X_GRID + X_EXT:
            ns = near_stop(hs, X)
            stop_alerts[X] = ns
            A["stop"]["varianti"][str(X)] = {p: {"avvisi": len(sel(ns, p)), "al_mese": round(per_month([y["T"] for y in ns], p), 2),
                                                 "al_mese_in_posizione": round(len(sel(ns, p)) / pos_months[p], 2) if pos_months[p] else None,
                                                 "toccato24": round(float(np.mean([y["hit24"] for y in sel(ns, p)])), 3) if sel(ns, p) else None,
                                                 "toccato72": round(float(np.mean([y["hit72"] for y in sel(ns, p)])), 3) if sel(ns, p) else None,
                                                 "notte": round(float(np.mean([night(y["T"]) for y in sel(ns, p)])), 3) if sel(ns, p) else None}
                                             for p in PERIODS}
            A["stop"]["varianti"][str(X)]["tocchi_preavvisati_72h"] = [
                sum(any(pd.Timedelta(0) < (t + pd.Timedelta(hours=1)) - y["T"] <= pd.Timedelta(hours=72) for y in ns)
                    for t in first_touch.index), len(first_touch)]
        A["stop"]["mesi_in_posizione"] = {p: round(v, 1) for p, v in pos_months.items()}
        print(f"[{a}] avviso 3", flush=True)
        A["movimento"] = {}
        mv_alerts = {}
        for k in K_GRID + K_EXT:
            for mode in ("1h", "4h", "union"):
                ev = moves(h, k, mode)
                mv_alerts[(k, mode)] = ev
                A["movimento"][f"{k}|{mode}"] = {p: {"avvisi": len(sel(ev, p)), "al_mese": round(per_month([y["T"] for y in ev], p), 2),
                                                     "notte": round(float(np.mean([night(y["T"]) for y in sel(ev, p)])), 3) if sel(ev, p) else None}
                                                 for p in PERIODS}
        print(f"[{a}] avviso 4", flush=True)
        book = level_book(f, days)
        bk = breakouts(hh, book)
        A["rottura"] = {v: {p: {"avvisi": len(sel(x, p)), "al_mese": round(per_month([y["T"] for y in x], p), 2),
                                "rientri5g": round(float(np.mean([y["rientro"] for y in sel(x, p) if y["full"]])), 3)
                                if any(y["full"] for y in sel(x, p)) else None,
                                "notte": round(float(np.mean([night(y["T"]) for y in sel(x, p)])), 3) if sel(x, p) else None}
                            for p in PERIODS} for v, x in bk.items()}
        A["_alerts"] = {"formazione": fm["alerts"], "stop": stop_alerts, "movimento": mv_alerts, "rottura": bk}
        res["assets"][a] = A
    choose_and_noise(res)
    for a in ASSETS:
        res["assets"][a].pop("_alerts")
    (HERE / "risultati.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    (HERE / "tabelle.md").write_text(tables(res))
    print("scritti research/avvisi/risultati.json e research/avvisi/tabelle.md")


def _f(x, pct=False):
    if x is None:
        return "–"
    return f"{x * 100:.0f}%" if pct else f"{x:g}"


def tables(res: dict) -> str:
    A, L = res["assets"], []
    L.append(f"Dati: ore BTC {A['BTC']['ore']} (mancanti {A['BTC']['ore_mancanti']}), ETH {A['ETH']['ore']} (mancanti "
             f"{A['ETH']['ore_mancanti']}); chiusura oraria 23:00 = chiusura giornaliera (scarto max BTC "
             f"{A['BTC']['diff_chiusura_max_pct']}%, ETH {A['ETH']['diff_chiusura_max_pct']}%). Ingressi veri W3.2 dal 2021: BTC "
             f"{len(A['BTC']['ingressi_veri'])}, ETH {len(A['ETH']['ingressi_veri'])}. Verifica fasce contro preview.outcome: BTC "
             f"{A['BTC']['formazione']['verifica_campione'][1]} discrepanze su {A['BTC']['formazione']['verifica_campione'][0]}, ETH "
             f"{A['ETH']['formazione']['verifica_campione'][1]} su {A['ETH']['formazione']['verifica_campione'][0]}.\n")
    L.append("### 1 · Segnale W3.2 in formazione (avvisi/mese · precisione · copertura · anticipo medio h)\n")
    L.append("| Variante | Periodo | BTC | ETH |\n|---|---|---|---|")
    for v in F_VARIANTS:
        for p in PERIODS:
            c = [A[a]["formazione"]["varianti"][v][p] for a in ASSETS]
            L.append(f"| {v} | {p} | " + " | ".join(f"{x['al_mese']:.2f} · {_f(x['precisione'], 1)} · {x['coperti']}/{x['ingressi']} · "
                                                   f"{_f(x['anticipo_medio_h'])}" for x in c) + " |")
    L.append("\n### 2 · Stop vicino (avvisi/mese · /mese in posizione · toccato 24h · toccato 72h · stop veri preavvisati 72h)\n")
    L.append("| X | Periodo | BTC | ETH |\n|---|---|---|---|")
    for X in X_GRID + X_EXT:
        for p in PERIODS:
            c = [A[a]["stop"]["varianti"][str(X)] for a in ASSETS]
            L.append(f"| {X * 100:g}%{' (est.)' if X in X_EXT else ''} | {p} | " + " | ".join(
                f"{x[p]['al_mese']:.2f} · {_f(x[p]['al_mese_in_posizione'])} · {_f(x[p]['toccato24'], 1)} · {_f(x[p]['toccato72'], 1)}"
                + (f" · {x['tocchi_preavvisati_72h'][0]}/{x['tocchi_preavvisati_72h'][1]}" if p == "2021→oggi" else "") for x in c) + " |")
    L.append("\nQuota base (ora qualsiasi in posizione, stop toccato entro 24/72h): " + ", ".join(
        f"{a} {_f(A[a]['stop']['base']['hit24'], 1)}/{_f(A[a]['stop']['base']['hit72'], 1)}" for a in ASSETS) + ".\n")
    L.append("### 3 · Movimento forte (avvisi/mese unione 1h+4h; tra parentesi solo 1h / solo 4h; quota notturna dell'unione)\n")
    L.append("| k | Periodo | BTC | ETH |\n|---|---|---|---|")
    for k in K_GRID + K_EXT:
        for p in PERIODS:
            c = [(A[a]["movimento"][f"{k}|union"][p], A[a]["movimento"][f"{k}|1h"][p], A[a]["movimento"][f"{k}|4h"][p]) for a in ASSETS]
            L.append(f"| {k:g}{' (est.)' if k in K_EXT else ''} | {p} | " + " | ".join(
                f"{u['al_mese']:.2f} ({o['al_mese']:.2f} / {q['al_mese']:.2f}) · notte {_f(u['notte'], 1)}" for u, o, q in c) + " |")
    L.append("\n### 4 · Rottura di livello (avvisi/mese · rientri entro 5 giorni · quota notturna)\n")
    L.append("| Variante | Periodo | BTC | ETH |\n|---|---|---|---|")
    for v in B_VARIANTS + ("grezzi",):
        for p in PERIODS:
            c = [A[a]["rottura"][v][p] for a in ASSETS]
            L.append(f"| {v} | {p} | " + " | ".join(f"{x['al_mese']:.2f} · {_f(x['rientri5g'], 1)} · {_f(x['notte'], 1)}" for x in c) + " |")
    L.append("\n### Regola anti-rumore (soglie scelte, BTC + ETH insieme)\n")
    L.append("| Periodo | avvisi/mese | /settimana | per tipo /mese | giorni con avvisi | giorni > 4 | max/giorno | notte | "
             "messaggi con notte silenziosa | giorni > 4 messaggi |\n|---|---|---|---|---|---|---|---|---|---|")
    for p, x in res["anti_rumore"].items():
        L.append(f"| {p} | {x['al_mese']} | {x['settimana_media']} | " + ", ".join(f"{k} {v}" for k, v in x["per_tipo_al_mese"].items())
                 + f" | {x['giorni_con_avvisi']}/{x['giorni']} | {x['giorni_oltre_4']} | {x['max_giorno']} | {_f(x['quota_notte'], 1)} | "
                 f"{x['messaggi_con_notte_silenziosa']} (da {x['avvisi']}) | {x['giorni_oltre_4_messaggi']} |")
    L.append("\nScelte preregistrate calcolate dallo script: " + json.dumps(res["scelte"], ensure_ascii=False))
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ scelte preregistrate e regola anti-rumore
def choose_and_noise(res: dict) -> None:
    P = "2021→oggi"
    A = res["assets"]
    ch = {}
    # avviso 1
    ok = []
    for v in F_VARIANTS:
        rs = [A[a]["formazione"]["varianti"][v][P] for a in ASSETS]
        if all(r["precisione"] is not None and r["precisione"] >= 0.70 and r["al_mese"] <= 2 for r in rs):
            ok.append((min(r["copertura"] or 0 for r in rs), F_VARIANTS.index(v), v))
    if ok:
        ch["formazione"] = max(ok)[2]
    else:
        rs = [A[a]["formazione"]["varianti"]["FD"][P] for a in ASSETS]
        ch["formazione"] = "FD" if all(r["precisione"] and r["precisione"] >= 0.80 for r in rs) else None
    # avviso 2
    okx = [X for X in X_GRID if all(A[a]["stop"]["varianti"][str(X)][P]["al_mese"] <= 4 for a in ASSETS)]
    ch["stop"] = max(okx) if okx else None
    # avviso 3
    def kpick(grid):
        c = []
        for k in grid:
            r = [A[a]["movimento"][f"{k}|union"] for a in ASSETS]
            if all(2 <= x[P]["al_mese"] <= 6 and 1 <= x["ultimi 12 mesi"]["al_mese"] <= 8 for x in r):
                c.append((max(abs(x[P]["al_mese"] - 4) for x in r), k))
        return min(c)[1] if c else None
    ch["movimento"] = kpick(K_GRID)
    ch["movimento_estensione"] = False
    if ch["movimento"] is None and not any(all(A[a]["movimento"][f"{k}|union"][P]["al_mese"] <= 6 for a in ASSETS) for k in K_GRID):
        ch["movimento"], ch["movimento_estensione"] = kpick(K_EXT), True
    # avviso 4
    okb = [(max(A[a]["rottura"][v][P]["rientri5g"] for a in ASSETS), v) for v in B_VARIANTS
           if all(A[a]["rottura"][v][P]["al_mese"] <= 4 for a in ASSETS)]
    ch["rottura"] = min(okb)[1] if okb else None
    ch["rottura_solo_contesto"] = bool(okb) and min(okb)[0] > 0.5
    res["scelte"] = ch
    # anti-rumore: tutti gli avvisi con le soglie scelte (formazione: variante scelta + conferma FD), BTC + ETH
    ev = []
    for a in ASSETS:
        al = A[a]["_alerts"]
        if ch["formazione"]:
            ev += [(y["T"], a, "formazione") for y in al["formazione"][ch["formazione"]]]
            if ch["formazione"] != "FD":
                ev += [(y["T"], a, "conferma") for y in al["formazione"]["FD"]]
        if ch["stop"]:
            ev += [(y["T"], a, "stop") for y in al["stop"][ch["stop"]]]
        if ch["movimento"]:
            ev += [(y["T"], a, "movimento") for y in al["movimento"][(ch["movimento"], "union")]]
        if ch["rottura"]:
            ev += [(y["T"], a, "rottura") for y in al["rottura"][ch["rottura"]]]
    e = pd.DataFrame(ev, columns=["T", "asset", "tipo"])
    e["Tl"] = e["T"].dt.tz_localize("UTC").dt.tz_convert(ROME)
    e["giorno"] = e["Tl"].dt.date
    e["notte"] = (e["Tl"].dt.hour >= 23) | (e["Tl"].dt.hour < 7)
    # notte silenziosa: messaggio unico alle 07:00 del giorno dopo la notte (23:xx → giorno dopo)
    e["msg"] = np.where(e["notte"], "notte@" + (e["Tl"] + pd.Timedelta(hours=1)).dt.date.astype(str), e.index.astype(str))
    e["giorno_msg"] = np.where(e["notte"], (e["Tl"] + pd.Timedelta(hours=1)).dt.date, e["giorno"])
    out = {}
    for p, (pa, pb) in PERIODS.items():
        x = e[(e["T"] >= pa) & (e["T"] < pb)]
        ndays = (pb - pa).days
        per_day = x.groupby("giorno").size()
        msgs = x.drop_duplicates("msg").groupby("giorno_msg").size()
        out[p] = {"avvisi": len(x), "al_mese": round(len(x) / months(pa, pb), 2),
                  "per_tipo_al_mese": {k: round(v / months(pa, pb), 2) for k, v in x.groupby("tipo").size().items()},
                  "per_asset_al_mese": {k: round(v / months(pa, pb), 2) for k, v in x.groupby("asset").size().items()},
                  "giorni_con_avvisi": int(len(per_day)), "giorni": ndays,
                  "giorni_oltre_4": int((per_day > 4).sum()), "max_giorno": int(per_day.max()) if len(per_day) else 0,
                  "distribuzione": {str(k): int(v) for k, v in per_day.value_counts().sort_index().items()} | {"0": ndays - len(per_day)},
                  "quota_notte": round(float(x["notte"].mean()), 3) if len(x) else None,
                  "messaggi_con_notte_silenziosa": int(x["msg"].nunique()),
                  "giorni_oltre_4_messaggi": int((msgs > 4).sum()), "max_messaggi_giorno": int(msgs.max()) if len(msgs) else 0,
                  "settimana_media": round(len(x) / (ndays / 7), 2)}
    res["anti_rumore"] = out


if __name__ == "__main__":
    main()
