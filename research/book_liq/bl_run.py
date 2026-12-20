"""Studio book_liq (PREREG.md; ADDENDUM-2026-12-20.md): H1 squilibrio, H2 muri, H3 confluenza, H4 descrittivo.

  python3 -I research/book_liq/bl_run.py
      come il 22/11: data/ del repo, prezzi fino all'ora del lancio, uscite in research/book_liq/ (profilo 2026-11-22)
  python3 -I research/book_liq/bl_run.py --profilo 2026-11-22 --dati <cartella dati del 22/11> --fine 2026-11-22T12:33 \
      --uscita <cartella>                                       test di non regressione (stessi dati → stessi numeri)
  python3 -I research/book_liq/bl_run.py --profilo 2026-12-20 --dati <cartella> --fine 2026-12-20T08:00 \
      --uscita research/book_liq/rifacimento_2026-12/ [--conteggio]
      rifacimento dell'ADDENDUM; senza --conteggio si rifiuta di partire se PREREG, ADDENDUM o codice non sono committati e
      invariati (git), se l'uscita è la cartella del 22/11 o contiene già risultati.txt. --conteggio: SOLO conteggi di foto
      ed episodi per cella (nessun rendimento, nessun esito).
Cache dei download: --cache (default $BL_WORK o /tmp/radar-work/book_liq).
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True          # nessun __pycache__ nella cartella dello studio
sys.path.insert(0, str(HERE))
import bl_data as D  # noqa: E402

PROFILI = {
    # studio del 22/11 (PREREG.md): metà fissate 07–15/11 e 16–22/11, H4 12–22/11, short W3.1 (esposizione 0,389)
    "2026-11-22": {"split": "2026-11-16", "lab": ("07-15/11", "16-22/11"), "col": ("rho_07_15", "rho_16_22"),
                   "h4": ("2026-11-12", "2026-11-22"), "h4_titolo": "13/11–22/11 (short W3.1 dal 16/11 a 65.286)",
                   "strat": "W3.1", "espos": 0.389, "fine": None, "nuovo_da": None, "git": False,
                   "nota_mappa": "mappa del 22/11 con OI fino al 21/11 23:00."},
    # rifacimento (ADDENDUM-2026-12-20.md): metà per numero di giorni, H4 12/11–20/12, short W3.2 (esposizione 0,97),
    # periodo nuovo = foto dopo l'ultima foto dello studio del 22/11 (22/11 12:02:51)
    "2026-12-20": {"split": None, "lab": None, "col": ("rho_meta1", "rho_meta2"),
                   "h4": ("2026-11-12", "2026-12-20"), "h4_titolo": "12/11–20/12 (short W3.2 dal 16/11 a 65.286, aperto al 20/12)",
                   "strat": "W3.2", "espos": 0.97, "fine": "2026-12-20 08:00", "nuovo_da": "2026-11-22 12:02:51", "git": True,
                   "nota_mappa": "OI dell'archivio fino al 19/12 23:55: la mappa del 20/12 usa le ore fino al 19/12 23:00; "
                                 "20/12 = giornata parziale fino alle 08:00 UTC."},
}
# solo prova del percorso di codice del rifacimento sui dati già visti del 22/11 (nessun dato nuovo): stesse funzioni,
# "periodo nuovo" fittizio dal 16/11, nessun controllo git; uscite da scrivere solo nello scratchpad
PROFILI["prova-2026-12-20"] = {**PROFILI["2026-12-20"], "fine": None, "git": False, "nuovo_da": "2026-11-16 00:00",
                               "h4": ("2026-11-12", "2026-11-22")}
P16 = 65286            # ingresso dello short W3.x del 16/11/2026 (research/v1_confronto/import/CONFRONTO_W32.md, riga 23)
FILE_GIT = ("PREREG.md", "ADDENDUM-2026-12-20.md", "bl_data.py", "bl_run.py", "bl_prepara.py", "test_bl.py")

RNG = np.random.default_rng(20261122)
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s); OUT.append(s)


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def _rank(a) -> np.ndarray:
    return pd.Series(a).rank(method="average").to_numpy()


def _pearson(a, b) -> float:
    return float(np.corrcoef(a, b)[0, 1])


def spearman(x, y) -> float:
    """ρ di Spearman (ranghi medi + Pearson): stesso calcolo di scipy.stats.spearmanr, senza dipendere da scipy."""
    return _pearson(_rank(x), _rank(y))


def controlla_commit() -> None:
    """Esce con errore se uno dei file dello studio non è tracciato da git o ha modifiche non committate (lezione 132)."""
    for b in FILE_GIT:
        tracked = subprocess.run(["git", "-C", str(HERE), "ls-files", "--error-unmatch", b], capture_output=True).returncode == 0
        dirty = subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "--", b], capture_output=True,
                               text=True).stdout.strip()
        if not tracked or dirty:
            sys.exit(f"lancio rifiutato: research/book_liq/{b} non è committato o è modificato (lezione 132)")


def metà_per_giorni(ts: pd.Series) -> tuple[pd.Timestamp, tuple[str, str]]:
    """Giorni UTC con almeno una foto, in ordine: prima metà = i primi ⌊N/2⌋ giorni, seconda = gli altri."""
    days = sorted(ts.dt.normalize().unique())
    k = len(days) // 2
    a, b = pd.Timestamp(days[0]), pd.Timestamp(days[k - 1])
    c, d = pd.Timestamp(days[k]), pd.Timestamp(days[-1])
    return c, (f"{a:%d/%m}-{b:%d/%m}", f"{c:%d/%m}-{d:%d/%m}")


ap = argparse.ArgumentParser()
ap.add_argument("--profilo", choices=sorted(PROFILI), default="2026-11-22")
ap.add_argument("--dati", help="cartella con orderbook.csv, liq_events/, liqsnap/, spot.csv, spot_1h.csv (default data/)")
ap.add_argument("--fine", help="istante di fine UTC, es. 2026-12-20T08:00 (default: ora del lancio)")
ap.add_argument("--uscita", help="cartella delle uscite (default research/book_liq/)")
ap.add_argument("--cache", help="cache dei download (default $BL_WORK o /tmp/radar-work/book_liq)")
ap.add_argument("--conteggio", action="store_true", help="solo conteggi di foto ed episodi (nessun esito)")
A = ap.parse_args()
PR = PROFILI[A.profilo]
OUTDIR = Path(A.uscita).resolve() if A.uscita else HERE
if PR["fine"] is not None:
    if A.fine is None or pd.Timestamp(A.fine) != pd.Timestamp(PR["fine"]):
        sys.exit(f"profilo {A.profilo}: --fine deve essere {PR['fine']}")
    if not A.conteggio:
        if OUTDIR == HERE:
            sys.exit("lancio rifiutato: l'uscita non può essere la cartella dello studio del 22/11")
        if (OUTDIR / "risultati.txt").exists():
            sys.exit(f"lancio rifiutato: {OUTDIR}/risultati.txt esiste già (una sola esecuzione)")
if PR["git"] and not A.conteggio:
    controlla_commit()
D.configura(A.dati, A.fine, A.cache)
if not A.conteggio:
    OUTDIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ dati
ob = pd.read_csv(D.DATA / "orderbook.csv", parse_dates=["ts"])
if D.FINE is not None:
    ob = ob[ob["ts"] < D.FINE].reset_index(drop=True)
m1 = D.m1()
close = m1["close"]
ob["t0"] = ob["ts"].dt.floor("min")
ob["p0"] = close.reindex(ob["t0"]).to_numpy()
ob["day"] = ob["ts"].dt.normalize()
if PR["split"] is not None:
    SPLIT, LAB = pd.Timestamp(PR["split"]), PR["lab"]
else:
    SPLIT, LAB = metà_per_giorni(ob["ts"])
COL = PR["col"]
ob["half"] = np.where(ob["ts"] < SPLIT, LAB[0], LAB[1])
ob["wall_ratio"] = ob["wall_ask_usd"] / ob["wall_bid_usd"]
NUOVO = pd.Timestamp(PR["nuovo_da"]) if PR["nuovo_da"] else None
HOR = pd.Timedelta(hours=24)
base_idx = [i for i, x in ob.iterrows() if x.t0 + pd.Timedelta(minutes=1) + HOR <= m1.index[-1]]


def episodes(R: float, dmin: float) -> pd.DataFrame:
    ev = []
    for s in ("bid", "ask"):
        r = ob[f"wall_{s}_usd"] / (ob[f"{s}_1"] / 20); dist = ob[f"wall_{s}_dist"].abs()
        e = ob[(r >= R) & (dist >= dmin)]
        last = None
        for i, x in e.iterrows():
            new = last is None or (x.ts - last[0]) > pd.Timedelta(hours=6) or abs(x[f"wall_{s}_px"] / last[1] - 1) > 0.0025
            last = (x.ts, x[f"wall_{s}_px"])
            if new:
                # livello riferito al prezzo 1m della foto (stessa distanza del muro dal mid)
                d = x[f"wall_{s}_dist"] / 100
                ev.append({"i": i, "ts": x.ts, "t0": x.t0, "lato": s, "p0": x.p0, "dist": d, "livello": x.p0 * (1 + d),
                           "muro_usd": x[f"wall_{s}_usd"], "R": round(r[i], 2)})
    return pd.DataFrame(ev, columns=["i", "ts", "t0", "lato", "p0", "dist", "livello", "muro_usd", "R"])


VICINI = ((2.5, 0.3), (4.0, 0.3), (3.0, 0.2), (3.0, 0.5))


def confluenze(ev: pd.DataFrame) -> pd.DataFrame:
    """H3: per ogni episodio di H2, fascia stimata / cluster on-chain / zona S/R entro 0,5% (dati noti alla foto)."""
    h1h = D.h1()
    oc = D.onchain()
    sr_cache: dict = {}
    conf = []
    for r in ev.itertuples():
        lv = r.livello
        mp = D.est_map(h1h, r.ts)
        est = False; est_usd = 0.0
        if mp:
            for c in mp[0] + mp[1]:
                if abs(c["price"] / lv - 1) <= 0.005:
                    est = True; est_usd = max(est_usd, c["usd"])
        o = D.onchain_at(oc, r.ts)
        onc = bool(o and any(abs(c["price"] / lv - 1) <= 0.005 for c in o["clusters"]))
        dkey = r.ts.normalize()
        if dkey not in sr_cache:
            sr_cache[dkey] = D.sr_at(r.ts)
        L = sr_cache[dkey]
        srz = next((f"{t}{j+1}" for key, t in (("supports", "S"), ("resistances", "R"))
                    for j, z in enumerate(L[key]) if z["lo"] * 0.995 <= lv <= z["hi"] * 1.005), None)
        conf.append({"i": r.i, "ts": r.ts, "lato": r.lato, "livello": round(lv, 0), "dist_%": round(r.dist * 100, 3),
                     "fascia_stimata": est, "fascia_usd": round(est_usd, 0), "onchain": onc, "onchain_disp": o is not None,
                     "sr": srz})
    cf = pd.DataFrame(conf)
    ev3 = ev.merge(cf[["i", "lato", "fascia_stimata", "onchain", "onchain_disp", "sr"]], on=["i", "lato"])
    ev3["qualsiasi"] = ev3["fascia_stimata"] | ev3["onchain"] | ev3["sr"].notna()
    return ev3


def h3_insiemi(ev3: pd.DataFrame):
    return (("H3a muro + fascia stimata", ev3[ev3.fascia_stimata]), ("H3b muro + on-chain", ev3[ev3.onchain]),
            ("H3c muro + S/R", ev3[ev3.sr.notna()]), ("H3 muro + almeno una", ev3[ev3.qualsiasi]),
            ("H3 muro senza confluenza", ev3[~ev3.qualsiasi]))


# ------------------------------------------------------------------ solo conteggi (nessun rendimento, nessun esito)
if A.conteggio:
    last = m1.index[-1]

    def conta(o: pd.DataFrame, lab: tuple[str, str], split: pd.Timestamp, base: set, ev: pd.DataFrame, ev3: pd.DataFrame,
              vic: dict, titolo: str):
        say(f"\n== {titolo}: {o.ts.min()} → {o.ts.max()}, {len(o)} foto, {o.day.nunique()} giorni; metà {lab[0]} "
            f"({int((o.ts < split).sum())} foto) / {lab[1]} ({int((o.ts >= split).sum())} foto) ==")
        for col, name in (("imb_1", "H1a imb ±1%"), ("imb_2", "H1b imb ±2%")):
            for hz in (1, 4, 24):
                ok = o[col].notna() & o.p0.notna() & (o.t0 + pd.Timedelta(hours=hz)).isin(m1.index)
                say(f"{name} → {hz:>2}h: foto con orizzonte disponibile {int(ok.sum())} "
                    f"(metà {int((ok & (o.ts < split)).sum())}/{int((ok & (o.ts >= split)).sum())}), giorni {o[ok].day.nunique()}")
        sel = ev[ev.i.isin(base)]
        say(f"H2 episodi (R ≥ 3, d ≥ 0,3%): {len(ev)}, con 24h di esito disponibili {len(sel)} "
            f"(bid {int((sel.lato == 'bid').sum())}, ask {int((sel.lato == 'ask').sum())}); foto base casuale {len(base)}")
        for (R, dm), e in vic.items():
            say(f"vicini R≥{R} d≥{dm}%: episodi con 24h {int(e.i.isin(base).sum())}")
        for lab3, e in h3_insiemi(ev3):
            say(f"{lab3:34s} episodi con 24h {int(e.i.isin(base).sum())}")

    ev = episodes(3.0, 0.3)
    vic = {k: episodes(*k) for k in VICINI}
    ev3 = confluenze(ev)
    conta(ob, LAB, SPLIT, set(base_idx), ev, ev3, vic, "Periodo intero")
    if NUOVO is not None:
        o = ob[ob.ts > NUOVO]
        sp, lb = metà_per_giorni(o["ts"])
        k = set(o.index)
        conta(o, lb, sp, set(base_idx) & k, ev[ev.ts > NUOVO], ev3[ev3.ts > NUOVO],
              {kk: e[e.ts > NUOVO] for kk, e in vic.items()}, "Solo periodo nuovo (dopo il 22/11 12:02:51)")
    sys.exit(0)

# ------------------------------------------------------------------ rendimenti
for h in (1, 4, 24):
    ob[f"r{h}"] = close.reindex(ob["t0"] + pd.Timedelta(hours=h)).to_numpy() / ob["p0"] - 1
ob["rpast24"] = ob["p0"] / close.reindex(ob["t0"] - pd.Timedelta(hours=24)).to_numpy() - 1
say(f"Book: {ob.ts.min()} → {ob.ts.max()}, {len(ob)} foto, {ob.day.nunique()} giorni; candele 1m fino a {m1.index.max()}")
say(f"Foto con esito a 1h/4h/24h: {ob.r1.notna().sum()}/{ob.r4.notna().sum()}/{ob.r24.notna().sum()}")


# ------------------------------------------------------------------ H1
def h1_cell(rows: list, x: pd.Series, y: pd.Series, days: pd.Series, half: pd.Series, name: str, hz: int,
            lab: tuple[str, str], col: tuple[str, str]):
    k = x.notna() & y.notna()
    x, y, days, half = x[k].to_numpy(), y[k].to_numpy(), days[k].to_numpy(), half[k].to_numpy()
    n = len(x)
    rx, ry = _rank(x), _rank(y)
    rho = _pearson(rx, ry)
    # permutazione a blocchi: spostamento circolare dei rendimenti di almeno 24 foto (i ranghi seguono lo spostamento)
    sh = RNG.integers(24, n - 24, 2000)
    perm = np.array([_pearson(rx, np.roll(ry, s)) for s in sh])
    p = float((np.abs(perm) >= abs(rho)).mean())
    # bootstrap per giorni
    ud = np.unique(days); idx = {d: np.where(days == d)[0] for d in ud}
    bs = []
    for _ in range(1000):
        sel = np.concatenate([idx[d] for d in RNG.choice(ud, len(ud))])
        if len(np.unique(x[sel])) > 3:
            bs.append(spearman(x[sel], y[sel]))
    lo, hi = np.nanpercentile(bs, [2.5, 97.5])
    q = pd.qcut(pd.Series(x).rank(method="first"), 5, labels=False)
    qm = pd.Series(y).groupby(q).mean() * 100
    qn = pd.Series(y).groupby(q).size()
    hs = {hv: spearman(x[half == hv], y[half == hv]) for hv in lab}
    neff = len(ud) * 24 / hz if hz < 24 else len(ud)
    r = {"segnale": name, "orizzonte_h": hz, "n_foto": n, "n_indip_circa": int(min(n, neff)), "rho": round(rho, 3),
         "ic95_lo": round(lo, 3), "ic95_hi": round(hi, 3), "p_blocchi": round(p, 3),
         col[0]: round(hs[lab[0]], 3), col[1]: round(hs[lab[1]], 3),
         **{f"Q{i+1}_%": round(qm.iloc[i], 3) for i in range(5)}, "n_per_Q": int(qn.min()),
         "Q5_Q1_%": round(qm.iloc[4] - qm.iloc[0], 3)}
    r["indizio"] = bool(abs(rho) >= 0.10 and p < 0.05 and np.sign(hs[lab[0]]) == np.sign(hs[lab[1]]) == np.sign(rho)
                        and abs(r["Q5_Q1_%"]) > 0.30)
    rows.append(r)
    say(f"{name:14s} {hz:>2}h n={n:3d} (indip.~{r['n_indip_circa']}) ρ={rho:+.3f} IC95 [{lo:+.2f},{hi:+.2f}] p_blocchi={p:.3f} "
        f"metà {hs[lab[0]]:+.2f}/{hs[lab[1]]:+.2f} Q1..Q5 % " + " ".join(f"{v:+.2f}" for v in qm) +
        f" Q5−Q1 {r['Q5_Q1_%']:+.2f} → {'INDIZIO' if r['indizio'] else 'no'}")


def blocco_h1(o: pd.DataFrame, half: pd.Series, lab, col, fname: str):
    rows: list = []
    for c, name in (("imb_1", "imb ±1%"), ("imb_2", "imb ±2%")):
        for hz in (1, 4, 24):
            h1_cell(rows, o[c], o[f"r{hz}"], o["day"], half, name, hz, lab, col)
    say("-- non preregistrato, descrittivo (idea dello screenshot): rapporto muro ask / muro bid, e fasce strette")
    for c, name in (("wall_ratio", "muro ask/bid"), ("imb_0.25", "imb ±0,25%"), ("imb_0.5", "imb ±0,5%")):
        for hz in (1, 4, 24):
            h1_cell(rows, o[c], o[f"r{hz}"], o["day"], half, name, hz, lab, col)
    pd.DataFrame(rows).to_csv(OUTDIR / fname, index=False)
    for c in ("imb_1", "imb_2", "wall_ratio"):
        k = o[c].notna() & o["rpast24"].notna()
        say(f"controllo momentum: ρ({c}, rendimento 24h PRECEDENTI) = {spearman(o.loc[k, c], o.loc[k, 'rpast24']):+.3f} (n {k.sum()})")
    say(f"rapporto muro ask/bid aggregato (5 exchange): mediana {o.wall_ratio.median():.2f}, max {o.wall_ratio.max():.2f}, "
        f"foto con ask ≥ 3× bid: {(o.wall_ratio >= 3).sum()}, ≥ 2×: {(o.wall_ratio >= 2).sum()}; bid ≥ 2× ask: {(o.wall_ratio <= 0.5).sum()}")


say("\n== H1 squilibrio (bid−ask)/(bid+ask) → rendimento futuro ==")
if PR["split"] is None:
    say(f"metà per numero di giorni: {LAB[0]} ({int((ob.ts < SPLIT).sum())} foto) / {LAB[1]} ({int((ob.ts >= SPLIT).sum())} foto)")
blocco_h1(ob, ob["half"], LAB, COL, "h1_squilibrio.csv")

# ------------------------------------------------------------------ H2 / H3 esiti
hi_, lo_ = m1["high"], m1["low"]


def outcome(t0: pd.Timestamp, level: float, side: str) -> dict | None:
    """side 'bid' = livello sotto (supporto), 'ask' = sopra. Esiti entro 24 ore sulle candele 1m dopo la foto."""
    a = t0 + pd.Timedelta(minutes=1)
    if a + HOR > m1.index[-1]:
        return None
    H, L = hi_[a:a + HOR].to_numpy(), lo_[a:a + HOR].to_numpy()
    if side == "bid":
        touch = np.where(L <= level)[0]; beyond = np.where(L <= level * 0.997)[0]
        reach = len(touch) > 0
        sup = len(beyond) > 0
        reb = False
        if reach:
            i = touch[0]; up = np.where(H[i:] >= level * 1.01)[0]; br = np.where(L[i:] <= level * 0.997)[0]
            reb = len(up) > 0 and (len(br) == 0 or up[0] < br[0])
    else:
        touch = np.where(H >= level)[0]; beyond = np.where(H >= level * 1.003)[0]
        reach = len(touch) > 0
        sup = len(beyond) > 0
        reb = False
        if reach:
            i = touch[0]; dn = np.where(L[i:] <= level * 0.99)[0]; br = np.where(H[i:] >= level * 1.003)[0]
            reb = len(dn) > 0 and (len(br) == 0 or dn[0] < br[0])
    return {"raggiunto": reach, "superato": sup, "rimbalzo": reb}


_cache: dict = {}


def base_out(i: int, d: float, side: str) -> dict:
    key = (i, round(d, 5), side)
    if key not in _cache:
        x = ob.loc[i]
        _cache[key] = outcome(x.t0, x.p0 * (1 + d), side)
    return _cache[key]


def test_set(ev: pd.DataFrame, label: str, nperm: int = 3000, base: list | None = None) -> list[dict]:
    """Episodi contro livelli casuali alla stessa distanza e lato nelle altre foto della base (default: tutte)."""
    base = base_idx if base is None else base
    res = []
    if ev.empty:
        say(f"{label}: 0 episodi"); return res
    outs = [outcome(r.t0, r.livello, r.lato) for r in ev.itertuples()]
    keep = [o is not None for o in outs]
    ev = ev[keep].reset_index(drop=True); outs = [o for o in outs if o is not None]
    n = len(ev)
    if n == 0:
        say(f"{label}: 0 episodi con 24h di esito"); return res
    evi = set(ev["i"])
    pool = [i for i in base if i not in evi]
    for m in ("raggiunto", "superato", "rimbalzo"):
        obs = np.mean([o[m] for o in outs])
        # atteso: per ogni episodio, frequenza dell'esito su tutte le altre foto alla stessa distanza e lato
        exp_each = [np.mean([base_out(j, r.dist, r.lato)[m] for j in pool]) for r in ev.itertuples()]
        exp = float(np.mean(exp_each))
        perm = []
        for _ in range(nperm):
            js = RNG.choice(pool, n)
            perm.append(np.mean([base_out(j, r.dist, r.lato)[m] for j, r in zip(js, ev.itertuples())]))
        perm = np.array(perm)
        p = float((np.abs(perm - exp) >= abs(obs - exp) - 1e-12).mean())
        k = int(sum(o[m] for o in outs)); lo, hi = wilson(k, n)
        diff = (obs - exp) * 100
        ind = bool(abs(diff) >= 10 and p < 0.05 and n >= 10)
        res.append({"insieme": label, "esito": m, "n_episodi": n, "k": k, "freq_%": round(obs * 100, 1),
                    "ic95_%": f"{lo*100:.0f}-{hi*100:.0f}", "casuale_%": round(exp * 100, 1), "diff_punti": round(diff, 1),
                    "p_perm": round(p, 3), "indizio": ind})
        say(f"{label:34s} {m:9s} n={n:2d} {k:2d}/{n} = {obs*100:5.1f}% (IC95 {lo*100:.0f}–{hi*100:.0f}) casuale {exp*100:5.1f}% "
            f"diff {diff:+5.1f} p={p:.3f} → {'INDIZIO' if ind else 'no'}")
    return res


say("\n== H2 muro vicino (≥ 3× fascia media ±1%, distanza ≥ 0,3%) → esiti entro 24 ore ==")
h2 = []
ev = episodes(3.0, 0.3)
ev.to_csv(OUTDIR / "h2_episodi.csv", index=False)
say(f"episodi: {len(ev)} (bid {int((ev.lato=='bid').sum())}, ask {int((ev.lato=='ask').sum())}); distanza mediana "
    f"{ev.dist.abs().median()*100:.2f}%")
h2 += test_set(ev, "H2 tutti")
h2 += test_set(ev[ev.lato == "bid"], "H2 muri bid (supporto)")
h2 += test_set(ev[ev.lato == "ask"], "H2 muri ask (resistenza)")
say("-- parametri vicini (trasparenza; da leggere solo se H2 desse un indizio)")
VIC = {}
for R, dm in VICINI:
    VIC[(R, dm)] = episodes(R, dm)
    h2 += test_set(VIC[(R, dm)], f"vicini R≥{R} d≥{dm}%", nperm=1000)
pd.DataFrame(h2).to_csv(OUTDIR / "h2_muri.csv", index=False)

# ------------------------------------------------------------------ H3 confluenza
say("\n== H3 confluenza entro 0,5% dal muro ==")
h1h = D.h1()
oc = D.onchain()
ev3 = confluenze(ev)
ev3.to_csv(OUTDIR / "h3_episodi.csv", index=False)
say(f"episodi H2: {len(ev3)}; con fascia stimata {int(ev3.fascia_stimata.sum())}, on-chain {int(ev3.onchain.sum())} "
    f"(on-chain disponibile in {int(ev3.onchain_disp.sum())}), S/R {int(ev3.sr.notna().sum())}, almeno una {int(ev3.qualsiasi.sum())}")
h3 = []
for lab3, e in h3_insiemi(ev3):
    h3 += test_set(e, lab3)
pd.DataFrame(h3).to_csv(OUTDIR / "h3_confluenza.csv", index=False)

# ------------------------------------------------------------------ solo periodo nuovo (ADDENDUM: il vero fuori campione)
if NUOVO is not None:
    o = ob[ob.ts > NUOVO]
    sp, lb = metà_per_giorni(o["ts"])
    half_n = pd.Series(np.where(o["ts"] < sp, lb[0], lb[1]), index=o.index)
    say(f"\n== SOLO PERIODO NUOVO (foto dopo il {NUOVO}, mai viste dallo studio del 22/11): {o.ts.min()} → {o.ts.max()}, "
        f"{len(o)} foto, {o.day.nunique()} giorni; metà {lb[0]} ({int((o.ts < sp).sum())}) / {lb[1]} ({int((o.ts >= sp).sum())}) ==")
    say("-- H1 (stesse celle e soglie)")
    blocco_h1(o, half_n, lb, ("rho_meta1", "rho_meta2"), "h1_squilibrio_nuovo.csv")
    k_n = set(o.index)
    base_n = [i for i in base_idx if i in k_n]
    say(f"-- H2 (episodi del periodo intero con foto dopo il {NUOVO}; base casuale = sole foto del periodo nuovo, {len(base_n)})")
    h2n = []
    evn = ev[ev.ts > NUOVO]
    h2n += test_set(evn, "H2 tutti", base=base_n)
    h2n += test_set(evn[evn.lato == "bid"], "H2 muri bid (supporto)", base=base_n)
    h2n += test_set(evn[evn.lato == "ask"], "H2 muri ask (resistenza)", base=base_n)
    for (R, dm), e in VIC.items():
        h2n += test_set(e[e.ts > NUOVO], f"vicini R≥{R} d≥{dm}%", nperm=1000, base=base_n)
    pd.DataFrame(h2n).to_csv(OUTDIR / "h2_muri_nuovo.csv", index=False)
    say("-- H3")
    h3n = []
    for lab3, e in h3_insiemi(ev3[ev3.ts > NUOVO]):
        h3n += test_set(e, lab3, base=base_n)
    pd.DataFrame(h3n).to_csv(OUTDIR / "h3_confluenza_nuovo.csv", index=False)

# ------------------------------------------------------------------ H4 descrittivo
strat = PR["strat"]
say(f"\n== H4 descrittivo {PR['h4_titolo']} ==")
le = D.liq_events()
liq_day = le.pivot_table(index=le["t"].dt.normalize(), columns="side", values="usd", aggfunc="sum").fillna(0) / 1e6
d1 = m1.resample("D").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
h4 = []
for day in pd.date_range(*PR["h4"]):
    g = ob[ob.day == day]
    mp = D.est_map(h1h, day + pd.Timedelta(hours=1))
    o = D.onchain_at(oc, day + pd.Timedelta(minutes=59))
    row = {"giorno": day.strftime("%d/%m"), "apertura": round(d1.loc[day, "open"]), "minimo": round(d1.loc[day, "low"]),
           "massimo": round(d1.loc[day, "high"]), "chiusura": round(d1.loc[day, "close"]),
           "foto_book": len(g), "imb1_media": round(g.imb_1.mean(), 3) if len(g) else None,
           "imb2_media": round(g.imb_2.mean(), 3) if len(g) else None,
           "muro_ask/bid_med": round(g.wall_ratio.median(), 2) if len(g) else None,
           "liq_reali_long_M$": round(liq_day.loc[day, "long"], 1) if day in liq_day.index else None,
           "liq_reali_short_M$": round(liq_day.loc[day, "short"], 1) if day in liq_day.index else None,
           "stima_long_sotto5%_M$": round(mp[3] / 1e6, 0) if mp else None, "stima_short_sopra5%_M$": round(mp[4] / 1e6, 0) if mp else None,
           "onchain_long_sotto5%_M$": round(o["long5"] / 1e6, 1) if o else None,
           "onchain_short_sopra5%_M$": round(o["short5"] / 1e6, 1) if o else None,
           f"short_{strat}_%": round((P16 / d1.loc[day, "close"] - 1) * 100, 1) if day >= pd.Timestamp("2026-11-16") else None}
    h4.append(row)
h4 = pd.DataFrame(h4)
h4.to_csv(OUTDIR / "h4_giorni.csv", index=False)
say(h4.to_string(index=False))
say("Nota: liquidazioni reali = data/liq_events (OKX, Gate, dYdX, Deribit, Kraken, Lighter; senza Binance e Bybit). "
    "Mappa stimata e on-chain all'01:00 UTC del giorno (dati fino a quell'ora); " + PR["nota_mappa"])

# ------------------------------------------------------------------ contesto e potenza
say("\n== Contesto nella finestra del book ==")
p_a, p_b = close.iloc[close.index.searchsorted(ob.ts.min())], close.iloc[-1]
say(f"buy & hold 07/11 → oggi: {p_a:,.0f} → {p_b:,.0f} = {(p_b/p_a-1)*100:+.1f}%; short {strat} dal 16/11 (65.286, esposizione "
    f"{str(PR['espos']).replace('.', ',')}): movimento {(P16/p_b-1)*100:+.1f}% → sul capitale ~{(P16/p_b-1)*PR['espos']*100:+.1f}% (lordo)")
if PR["split"] is None:
    say("(oggi = fine dei dati, 20/12/2026 08:00 UTC. W3.2 nel periodo: long del 24/08 chiuso il 09/11 a 74.777 sotto la EMA 21, "
        "−4,1% sul capitale; short del 16/11 a 65.286, esposizione 0,97x, aperto al 20/12, trailing 60.631 il 19/12 — "
        "research/v1_confronto/import/CONFRONTO_W32.md e data/state.json del ramo di deploy)")
say("\n== Potenza (α 0,05 bilaterale, potenza 80%) ==")
z = 1.96 + 0.8416
giorni = round((ob.ts.max() - ob.ts.min()) / pd.Timedelta(days=1))
for rho in (0.05, 0.10, 0.20):
    n = (z / math.atanh(rho)) ** 2 + 3
    say(f"ρ = {rho:.2f}: n indipendenti ≈ {n:,.0f} → a 1h ≈ {n/24:,.0f} giorni di foto orarie; a 4h ≈ {n/6:,.0f} giorni; a 24h ≈ {n:,.0f} giorni")
for p0, dd in ((0.5, 0.10), (0.8, 0.10), (0.3, 0.10)):
    n = (1.96 * math.sqrt(p0 * (1 - p0)) + 0.8416 * math.sqrt((p0 + dd) * (1 - p0 - dd))) ** 2 / dd ** 2
    say(f"differenza {dd*100:.0f} punti su base {p0*100:.0f}%: ≈ {n:,.0f} episodi → al ritmo attuale ({len(ev)/giorni:.1f}/giorno) ≈ {n/(len(ev)/giorni):,.0f} giorni")

(OUTDIR / "risultati.txt").write_text("\n".join(OUT) + "\n")
if A.uscita:
    head = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    orig = (D.DATA / "ORIGINE.txt").read_text() if (D.DATA / "ORIGINE.txt").exists() else "(nessun ORIGINE.txt)\n"
    (OUTDIR / "origine_lancio.txt").write_text(
        f"profilo {A.profilo}; fine {D.FINE}; dati {D.DATA}; commit del codice {head}\n" + orig)
