"""premi · ORCHESTRATORE (PREREG.md). Comandi:
  --conteggio   universo, copertura e rotazione dei segnali: nessun rendimento di regola            → conteggio.txt
  --potenza     vantaggio minimo rilevabile: errori standard da portafogli a caso (P2, P3) e da
                serie centrate a zero (P1); la media non viene calcolata né stampata                 → potenza.txt
  --sintetico   falsi positivi e potenza dell'intera catena su mercati finti                         → sintetico.txt
  --fase2       esiti sui dati reali; UNA volta sola: rifiuta se un file di FILE_FASE1 non è committato o è modificato, se un
                risultato esiste già o se l'impronta dei dati non è quella di MANIFEST.txt
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import pr_carry as K  # noqa: E402
import pr_dca as D  # noqa: E402
import pr_ls as L  # noqa: E402
import pr_stat as T  # noqa: E402

FILE_FASE1 = ["PREREG.md", "MANIFEST.txt", "pr_scarica.py", "pr_pannelli.py", "pr_carry.py", "pr_ls.py", "pr_stat.py", "pr_dca.py",
              "pr_run.py", "pr_sintetico.py", "test_premi.py", "escluse.txt", "conteggio.txt", "potenza.txt", "sintetico.txt",
              "cache/alt_1d.csv.gz", "cache/btc_1h.csv.gz", "cache/eth_1h.csv.gz"]
ESTERNI = ["research/trend_multi/data/IRX.csv.gz", "research/w32_ufficiale/f_lungo.csv.gz"]
RISULTATI = ["fase2.log", "risultati.txt", "prove.csv", "vicini.csv", "anni.csv", "settimane.csv", "dca.csv"]
S_FINE, P_INIZIO = "2023-12-31", "2024-01-01"
L_P1, L_LS = 52.0, 8.0            # lunghezza media dei blocchi, settimane (tarata su mercati finti: PREREG §5)
P1_DA = "2020-02-03"              # primo lunedì con 30 giorni di funding
N_PLACEBO = 1000
ALFA = 0.05
SEME = 20261221
U0 = L.U()
P0 = K.P()
VIC_P1 = {"finestra 14 g": dict(finestra=14), "finestra 60 g": dict(finestra=60), "ingresso senza margine": dict(soglia_in=0.0),
          "ingresso +3 punti": dict(soglia_in=0.03), "margine 20%": dict(m=0.20, giu=0.12), "margine 40%": dict(m=0.40)}
VIC_LS = {"terzili": dict(quota=1 / 3), "decili": dict(quota=0.10), "pesi uguali": dict(pesi="uguali"), "liquidità 20 M$": dict(liq_min=20e6)}
VIC_SEGN = {"P2": {"funding 3 g": "P2_3g", "funding 14 g": "P2_14g"}, "P3": {"flusso 7 g": "P3_7g", "flusso senza z": "P3_grezzo"}}


# ------------------------------------------------------------------------------------------------ dati
def escluse() -> set[str]:
    out = set()
    for r in (HERE / "escluse.txt").read_text().splitlines():
        r = r.split("#")[0].strip()
        out |= {x + "USDT" for x in r.split()}
    return out


def rf_giornaliero() -> pd.Series:
    """Rendimento dei Treasury a 13 settimane (^IRX, % annuo): il giorno D usa l'ultima chiusura PRIMA di D."""
    d = pd.read_csv(ROOT / ESTERNI[0], parse_dates=["date"]).set_index("date")["close_raw"] / 100
    d = d[~d.index.duplicated()].clip(lower=0)
    cal = pd.date_range("2013-12-01", "2026-12-31", freq="D")
    return d.reindex(cal.union(d.index)).ffill().shift(1).reindex(cal)


def orario(a: str) -> pd.DataFrame:
    return pd.read_csv(HERE / "cache" / f"{a.lower()}_1h.csv.gz", index_col=0, parse_dates=True)


def carica_ls() -> tuple[dict, dict, pd.Series]:
    d = pd.read_csv(HERE / "cache" / "alt_1d.csv.gz", parse_dates=["data"])
    d = d[d["data"] >= "2020-01-01"]
    b = d[d["serie"] == "BTCUSDT"].set_index("data")
    pn = L.pannello(d, escluse())
    S = L.settimane(pn)
    o = b["open"].reindex(pn["open"].index); f = b["f"].reindex(o.index).fillna(0.0)
    fu = f.rolling(7).sum().shift(-6)
    btc = (o.shift(-7) / o - 1 - fu).reindex(S["lun"])
    return pn, S, btc


def lunedi_p1(h: pd.DataFrame) -> pd.DatetimeIndex:
    x = h.index[(h.index.day_of_week == 0) & (h.index.hour == 0) & (h.index >= P1_DA)]
    return x


def corsa_p1(h: pd.DataFrame, rf: pd.Series, p: K.P) -> tuple[dict, np.ndarray]:
    lun = lunedi_p1(h)
    st = K.segnale(h["f"], rf, lun, p)
    return K.simula(h, rf, st, lun, p), st


def portafoglio(seg: pd.DataFrame, S: dict, u: L.U, mult: float = 1.0) -> tuple[np.ndarray, dict, np.ndarray, np.ndarray]:
    amm = L.ammesse(S, u)
    W = L.matrice_pesi(seg.reindex(S["sab"]).to_numpy(float), S, amm, u)
    return W, L.corri(W, S, mult), amm, L.attive(W)


def fetta(x, a=None, b=None):
    return x[(x.index >= (a or "1900")) & (x.index <= (b or "2100"))]


CAMP = {"tutto": (None, None), "S 2020–23": (None, S_FINE), "P 2024–26": (P_INIZIO, None)}
CAMP_PRIM = {"P1a": "P 2024–26", "P1b": "P 2024–26", "P2": "tutto", "P3": "tutto"}     # PREREG §5: dove si legge il p primario


class Uscita:
    def __init__(self): self.r = []
    def __call__(self, *a): s = " ".join(str(x) for x in a); self.r.append(s); print(s, flush=True)
    def salva(self, nome): (HERE / nome).write_text("\n".join(self.r) + "\n")


def _lista(f, args: list, proc: int = 2) -> list:
    from multiprocessing import Pool
    with Pool(proc) as p:
        return p.starmap(f, args, chunksize=1)


# ------------------------------------------------------------------------------------------------ fase 1
def conteggio() -> None:
    o = Uscita(); pn, S, _ = carica_ls(); seg = L.segnali(pn); amm = L.ammesse(S, U0)
    d = pd.read_csv(HERE / "cache" / "alt_1d.csv.gz", usecols=["serie", "data"], parse_dates=["data"])
    fine = d.groupby("serie")["data"].max()
    o("Serie nell'archivio:", len(fine), "· escluse a mano (BTC, ETH, indici, stablecoin, TradFi):", len(escluse()), "simboli · nel pannello:", len(S["serie"]))
    o("Serie del pannello finite prima del 25/11/2026 (delistate, sospese o migrate):", int((fine.reindex(S["serie"]) < "2026-11-25").sum()))
    n = pd.Series(amm.sum(1), S["lun"])
    o("Monete ammesse per lunedì, media per anno:", n.groupby(n.index.year).mean().round(0).astype(int).to_dict())
    k = n.index[n >= U0.n_min]
    o("Primo lunedì con almeno", U0.n_min, "monete:", k[0].date(), "· settimane:", int((n.index >= k[0]).sum()), "di cui sotto il minimo:", int((n[k[0]:] < U0.n_min).sum()))
    usate = amm.any(0)
    o("Serie ammesse almeno una volta:", int(usate.sum()), "· di queste finite prima del 25/11/2026:", int((fine.reindex(S["serie"]) < "2026-11-25").to_numpy()[usate].sum()))
    o("Giorni con funding mancante fra le monete ammesse (quota):", round(float(S["FM"][amm].sum() / (7 * amm.sum())), 5))
    ws = {}
    for c in ("P2", "P3", "MOM14"):
        W, r, _, sel = portafoglio(seg[c], S, U0); ws[c] = W
        liq = np.where(W != 0, S["liq"], np.nan)
        o(f"{c}: rotazione media settimanale {r['rot'][sel].mean():.2f} (massimo 2,0) · monete in portafoglio {r['n'][sel].mean():.0f} · costo medio "
          f"{100 * T.ANNO * r['costi'][sel].mean():.1f}% l'anno · peso medio in fascia ≥100 M$/20–100/5–20: "
          + "/".join(f"{100 * x:.0f}%" for x in _fasce(W, S)))
        cap = np.nanmin(np.where(W != 0, 0.01 * S["liq"] / np.abs(np.where(W != 0, W, 1)), np.nan)[sel], axis=1)
        o(f"   capienza (ogni ordine ≤ 1% del volume giornaliero mediano): mediana {np.nanmedian(cap) / 1e6:.2f} M$, 5° percentile {np.nanpercentile(cap, 5) / 1e6:.2f} M$")
        o(f"   settimane-moneta con delisting in posizione: {int((S['DEL'] & (W != 0)).sum())}")
    sc = {c: seg[c].reindex(S["sab"]).to_numpy(float) for c in ("P2", "P3", "MOM14", "MOM30")}
    for a, b in (("P2", "P3"), ("P2", "MOM14"), ("P3", "MOM14"), ("P3", "MOM30")):
        q = [_spearman(sc[a][k][amm[k]], sc[b][k][amm[k]])
             for k in range(len(amm)) if amm[k].sum() >= U0.n_min]
        o(f"Correlazione di rango media fra i punteggi {a} e {b}: {np.nanmean(q):+.2f}")
    rf = rf_giornaliero()
    for a in ("BTC", "ETH"):
        h = orario(a); st = K.segnale(h["f"], rf, lunedi_p1(h), P0); lun = lunedi_p1(h)
        cambi = int((np.diff(st) != 0).sum())
        o(f"P1 {a}: settimane {len(st)} · test non vuoto (almeno 8 cambi di stato: {'sì' if cambi >= 8 else 'NO'}; almeno 26 settimane attive e 13 ferme"
          f" nella prova: {'sì' if st[lun >= P_INIZIO].sum() >= 26 and (1 - st[lun >= P_INIZIO]).sum() >= 13 else 'NO'})")
    o.salva("conteggio.txt")


def _spearman(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 10: return np.nan
    r = lambda x: np.argsort(np.argsort(x))
    return np.corrcoef(r(a[ok]), r(b[ok]))[0, 1]


def _fasce(W, S):
    w = np.abs(W); l = np.nan_to_num(S["liq"]); t = w.sum()
    return [w[l >= 100e6].sum() / t, w[(l >= 20e6) & (l < 100e6)].sum() / t, w[l < 20e6].sum() / t]


def potenza() -> None:
    """Solo errori standard. P2/P3: portafogli con punteggi a caso e la stessa rotazione della regola. P1: l'eccesso è centrato a
    zero su ogni campione prima di qualsiasi altra operazione; la media non esce dalla funzione."""
    o = Uscita(); pn, S, btc = carica_ls(); seg = L.segnali(pn)
    o("Vantaggio minimo rilevabile (MDE), punti % l'anno sul capitale, una coda, potenza 80%.")
    o("α 0,05 = ultimo passo di Holm; α 0,0125 = primo passo (4 test). P2 e P3 al lordo dei costi (stesso ES del netto).")
    righe = []
    for c in ("P2", "P3"):
        W, r, amm, sel = portafoglio(seg[c], S, U0); rot = float(r["rot"][sel].mean()); F = L.fattori(S, amm, btc)
        rho = L.tara_rho(rot, S, amm, U0, sel)
        for nome, (a, b) in CAMP.items():
            es, df = [], None
            for z in range(40):
                Wz = L.matrice_pesi(L.punteggi_casuali(*S["R"].shape, rho, np.random.default_rng(9000 + z)), S, amm, U0)
                y = L.corri(Wz, S)["lordo"][sel]
                x = T.alfa(fetta(y, a, b), F, L_LS, B=600, seme=z); es.append(x["es"]); df = x["df"]; n = x["n"]
            e = float(np.median(es))
            righe.append((c, nome, n, e, T.mde(e, df, 0.05), T.mde(e, df, 0.0125)))
        o(f"{c}: rotazione {rot:.2f} a settimana, rho del placebo {rho:.3f}")
    rf = rf_giornaliero()
    for a in ("BTC", "ETH"):
        h = orario(a)
        for et, p in (("regola", P0), ("sempre attiva", replace(P0, sempre=True))):
            x = K.eccesso_settimanale(corsa_p1(h, rf, p)[0])
            for nome, (i, f) in CAMP.items():
                y = fetta(x, i, f); y = y - y.mean()
                q = T.alfa(y, None, L_P1, B=2000)
                righe.append((f"P1 {a} {et}", nome, q["n"], q["es"], T.mde(q["es"], q["df"], 0.05), T.mde(q["es"], q["df"], 0.0125)))
    o(f"{'test':24s} {'campione':10s} {'sett.':>5s} {'ES':>6s} {'MDE α0,05':>10s} {'MDE α0,0125':>12s}")
    for r in righe:
        o(f"{r[0]:24s} {r[1]:10s} {r[2]:5d} {r[3]:6.2f} {r[4]:10.2f} {r[5]:12.2f}")
    o.salva("potenza.txt")


# ------------------------------------------------------------------------------------------------ fase 2
def controlla(here: Path = HERE) -> str:
    """Cancello della fase 2: ritorna lo SHA o esce con errore."""
    for r in RISULTATI:
        if (here / r).exists():
            raise SystemExit(f"rifiuto: {r} esiste già (la fase 2 si lancia una volta sola)")
    g = lambda *a: subprocess.run(["git", "-C", str(here), *a], capture_output=True, text=True)
    for f in FILE_FASE1:
        if not (here / f).exists():
            raise SystemExit(f"rifiuto: manca {f}")
        if f.startswith("cache/"):   # 18 MB fuori dal repository: garantiti dalle impronte SHA256 di MANIFEST.txt (committato)
            continue
        if g("ls-files", "--error-unmatch", f).returncode != 0:
            raise SystemExit(f"rifiuto: {f} non è committato")
        if g("diff", "--quiet", "HEAD", "--", f).returncode != 0:
            raise SystemExit(f"rifiuto: {f} è modificato rispetto al commit")
    import pr_pannelli as PP
    for r in (here / "MANIFEST.txt").read_text().splitlines():
        h, nome = r.split()[:2]
        p = here / nome if nome.startswith("cache/") else ROOT / nome
        if PP.impronta(p) != h:
            raise SystemExit(f"rifiuto: {nome} non corrisponde a MANIFEST.txt")
    return g("rev-parse", "HEAD").stdout.strip()


def fase2() -> None:
    sha = controlla(); t0 = time.time()
    (HERE / "fase2.log").write_text(f"commit {sha}\ninizio {time.strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
    esiti(HERE)
    with open(HERE / "fase2.log", "a") as f:
        f.write(f"fine {time.strftime('%Y-%m-%d %H:%M:%S')} UTC, {time.time() - t0:.0f} s\n")


def esiti(out: Path, dati=None, n_placebo: int = N_PLACEBO, B: int = 4000) -> dict:
    """Tutti gli esiti. `dati` = (pn, S, btc, {asset: orario}, rf, prezzi DCA) per la prova su dati finti; None = dati reali."""
    if dati is None:
        pn, S, btc = carica_ls(); ore = {a: orario(a) for a in ("BTC", "ETH")}; rf = rf_giornaliero()
        fl = pd.read_csv(ROOT / ESTERNI[1], index_col=0, parse_dates=True)
    else:
        pn, S, btc, ore, rf, fl = dati
    o = Uscita(); prove, vic, anni, sett, ver = [], [], [], {}, {}
    conf_g = None
    # ---------------- P1
    for a in ("BTC", "ETH"):
        t = "P1a" if a == "BTC" else "P1b"; h = ore[a]
        r, st = corsa_p1(h, rf, P0); rs, _ = corsa_p1(h, rf, replace(P0, sempre=True)); r2, _ = corsa_p1(h, rf, _doppi(P0))
        x, xs, x2 = (K.eccesso_settimanale(q) for q in (r, rs, r2))
        sett[f"{t} eccesso"] = x; sett[f"{t} sempre attiva"] = xs; conf_g = r["conf"]
        for et, y in (("regola", x), ("sempre attiva", xs), ("costi doppi", x2), ("senza i 3 mesi migliori", x)):
            for nome, (i, f) in {**CAMP, "ultime 104": (str(x.index[-104].date()), None)}.items():
                z = T.senza_mesi_migliori(fetta(x, i, f)) if et.startswith("senza") else fetta(y, i, f)
                prove.append(dict(test=t, serie=et, campione=nome, **_pulisci(T.alfa(z, None, L_P1, B))))
        lordo = xs.copy()                                         # sempre attiva: un solo giro di costi, già diluito
        giro = 2 * (1 - P0.m) * (P0.comm_spot + P0.comm_perp + 2 * P0.slip)
        oss, pl = K.placebo_cicli(lordo.to_numpy(), giro, st[:len(lordo)], n_placebo, np.random.default_rng(SEME))
        ver[t] = dict(p_placebo=(1 + (pl >= oss).sum()) / (n_placebo + 1), placebo_med=100 * T.ANNO * float(np.median(pl)))
        for nome, kw in VIC_P1.items():
            y = K.eccesso_settimanale(corsa_p1(h, rf, replace(P0, **kw))[0])
            vic.append(dict(test=t, vicino=nome, **{c: round(T.ANNO * 100 * fetta(y, *q).mean(), 2) for c, q in CAMP.items()}))
        for et, q in (("regola", r), ("sempre attiva", rs), ("liquidità", dict(eq=r["conf"]))):
            anni.append(dict(test=t, serie=et, **T.metriche(q["eq"]), **T.per_anno(q["eq"])))
        ver[t].update(att=100 * float(st.mean()), att_p=100 * float(st[lunedi_p1(h) >= P_INIZIO].mean()),
                      **{k: r[k] for k in ("cicli", "ricariche", "riduzioni", "liquidazioni", "margine_min", "costi", "funding")},
                      liq_sempre=rs["liquidazioni"], margine_min_sempre=rs["margine_min"])
    # ---------------- P2, P3
    seg = L.segnali(pn); mom = {}
    for c in ("MOM14", "MOM30"):
        mom[c] = portafoglio(seg[c], S, U0)[1]["lordo"]
    for t in ("P2", "P3"):
        W, r, amm, sel = portafoglio(seg[t], S, U0); F = L.fattori(S, amm, btc); prim = "lordo"
        r2 = L.corri(W, S, 2.0); Fm = F.assign(mom14=mom["MOM14"], mom30=mom["MOM30"])
        y = {"netto": r["netto"][sel], "lordo": r["lordo"][sel], "costi doppi": r2["netto"][sel]}
        gambe = {"solo long": np.where(W > 0, W, 0), "solo short": np.where(W < 0, W, 0)}
        for g, w in gambe.items():
            y[g + " (lordo)"] = L.corri(w, S)["lordo"][sel]
        y["solo funding"] = r["funding"][sel]; y["solo prezzo"] = r["prezzo"][sel]
        y[f"{prim} senza i 3 mesi migliori"] = T.senza_mesi_migliori(y[prim])
        contr = pd.Series((W * (np.nan_to_num(S["R"]) - S["FU"]))[sel].sum(0), S["serie"]); top = contr.nlargest(3).index
        ys = y[prim] - pd.Series((W * (np.nan_to_num(S["R"]) - S["FU"]))[:, S["serie"].isin(top)].sum(1), S["lun"])[sel]
        y[f"{prim} senza le 3 monete migliori"] = ys
        for et, v in y.items():
            for nome, (i, f) in CAMP.items():
                prove.append(dict(test=t, serie=et, campione=nome, **_pulisci(T.alfa(fetta(v, i, f), F, L_LS, B))))
        for nome, (i, f) in CAMP.items():
            prove.append(dict(test=t, serie=f"{prim} oltre il momentum", campione=nome, **_pulisci(T.alfa(fetta(y[prim], i, f), Fm, L_LS, B))))
            prove.append(dict(test=t, serie="netto, media semplice", campione=nome, **_pulisci(T.alfa(fetta(y["netto"], i, f), None, L_LS, B))))
        rot = float(r["rot"][sel].mean()); rho = L.tara_rho(rot, S, amm, U0, sel); pl = {"netto": [], "lordo": []}; rp = []
        X = np.column_stack([np.ones(int(sel.sum())), F[sel].to_numpy(float)])
        b0 = lambda v: float(np.linalg.lstsq(X, v.to_numpy(float), rcond=None)[0][0])
        for z in range(n_placebo):
            Wz = L.matrice_pesi(L.punteggi_casuali(*S["R"].shape, rho, np.random.default_rng(SEME + z)), S, amm, U0)
            q = L.corri(Wz, S); rp.append(float(q["rot"][sel].mean()))
            for k in pl: pl[k].append(b0(q[k][sel]))
        ver[t] = dict(rot=rot, rot_placebo=float(np.mean(rp)), **{f"p_placebo_{k}": (1 + sum(v >= b0(y[k]) for v in pl[k])) / (n_placebo + 1) for k in pl},
                      top3=", ".join(f"{k} {100 * contr[k]:+.1f}" for k in top))
        for nome, kw in {**VIC_LS, **VIC_SEGN[t]}.items():
            s, u = (seg[kw], U0) if isinstance(kw, str) else (seg[t], replace(U0, **kw))
            _, q, am, se = portafoglio(s, S, u); Fv = L.fattori(S, am, btc); v = q[prim][se]
            riga = dict(test=t, vicino=nome)
            for cn, (i, f) in CAMP.items():
                v2 = fetta(v, i, f); Xv = np.column_stack([np.ones(len(v2)), Fv.reindex(v2.index).to_numpy(float)])
                riga[cn] = round(100 * T.ANNO * float(np.linalg.lstsq(Xv, v2.to_numpy(float), rcond=None)[0][0]), 2)
            vic.append(riga)
        e, mn = L.giornaliera(W[sel], _taglia(S, sel), pn, r["costi"][sel])
        anni.append(dict(test=t, serie="netto", **T.metriche(e), **T.per_anno(e)))
        pc = np.where(W != 0, W * (np.nan_to_num(S["R"]) - S["FU"]), 0)[sel]; i, j = np.unravel_index(pc.argmin(), pc.shape)
        ver[t].update(peggior_settimana=100 * float(r["netto"][sel].min()), peggior_moneta=f"{S['serie'][j]} {S['lun'][sel][i].date()} {100 * pc[i, j]:+.2f}",
                      margine_giorno=100 * float((mn / e.shift(1).fillna(1.0) - 1).min()), rf=100 * float(rf.reindex(S["lun"][sel]).mean()),
                      rf_p=100 * float(rf.reindex(S["lun"][sel]).loc[P_INIZIO:].mean()))
        for k, v in y.items(): sett[f"{t} {k}"] = v
        for k in F: sett[f"{t} fattore {k}"] = F[k][sel]
    prove = pd.DataFrame(prove); vic = pd.DataFrame(vic); anni = pd.DataFrame(anni)
    # ---------------- verdetti
    g = lambda t, s, c, k="alfa": float(prove[(prove.test == t) & (prove.serie == s) & (prove.campione == c)][k].iloc[0])
    pr = {"P1a": "regola", "P1b": "regola", "P2": "lordo", "P3": "lordo"}
    corr, ok = T.holm({t: g(t, s, CAMP_PRIM[t], "p") for t, s in pr.items()}, ALFA)
    verdetti = {t: giudica(t, pr[t], g, ok[t], ver[t], vic[vic.test == t], anni) for t in pr}
    o("PREMI E CONFRONTI FRA MONETE · esiti della fase 2 (criteri: PREREG.md §6)"); o("")
    for t, s in pr.items():
        c0 = CAMP_PRIM[t]
        o(f"{t} · primaria ({s}, {c0}) {g(t, s, c0):+.2f} ± {g(t, s, c0, 'es'):.2f} punti l'anno, p {g(t, s, c0, 'p'):.4f}, Holm {corr[t]:.4f}"
          + "".join(f" · {c} {g(t, s, c):+.2f} ± {g(t, s, c, 'es'):.2f}" for c in CAMP if c != c0))
        o(f"   VERDETTO: {verdetti[t]['verdetto']}")
        for k, v in verdetti[t]["criteri"].items(): o(f"     {'sì ' if v else 'NO '} {k}")
        o("   " + " · ".join(f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in ver[t].items()))
    o(""); o("PROVE (punti % l'anno; ES = max fra blocchi e Newey–West; IC 90%)"); o(prove.to_string(index=False))
    o(""); o("VICINI (punti % l'anno)"); o(vic.to_string(index=False))
    o(""); o("CONTO DA 10.000 $ E ANNI (%)"); o(anni.to_string(index=False))
    # ---------------- DCA
    w = D.settimanale(fl); dd = []
    for da in ("2018-01-01", "2021-01-01"):
        q = D.tutti(w, rf, da); q.insert(0, "gruppo", f"inizi dal {da[:4]}, fino al {w.index[-1].date()}"); dd.append(q)
    q = D.tutti(w, rf, "2018-01-01", 156); q.insert(0, "gruppo", "durata fissa 3 anni"); dd.append(q)
    dd = pd.concat(dd)
    o(""); o("PIANO DI ACCUMULO IN BTC (descrittivo: 1–2 cicli, non dimostra una regola)")
    for (gr, pi), x in dd.groupby(["gruppo", "piano"], sort=False):
        o(f"{gr:40s} {pi:10s} inizi {len(x):3d} · TIR mediano {x.tir.median():.1f}% (10°–90°: {x.tir.quantile(.1):.1f}/{x.tir.quantile(.9):.1f}) · multiplo mediano "
          f"{x.multiplo.median():.2f} · calo sul versato mediano {x.calo_su_versato.median():.1f}%, peggiore {x.calo_su_versato.min():.1f}% · in perdita alla fine {100 * (x.multiplo < 1).mean():.0f}%")
    for da in ("2018-01", "2021-01"):
        x = dd[(dd.inizio.str[:7] == da) & (dd.gruppo.str.startswith("inizi dal " + da[:4]))]
        o(f"Inizio {da}:"); o(x.drop(columns="gruppo").to_string(index=False))
    prove.to_csv(out / "prove.csv", index=False); vic.to_csv(out / "vicini.csv", index=False); anni.to_csv(out / "anni.csv", index=False)
    dd.to_csv(out / "dca.csv", index=False); pd.DataFrame(sett).to_csv(out / "settimane.csv", index_label="lunedi")
    (out / "risultati.txt").write_text("\n".join(o.r) + "\n")
    return dict(verdetti=verdetti, prove=prove, holm=corr)


def _doppi(p: K.P) -> K.P:
    return replace(p, comm_spot=2 * p.comm_spot, comm_perp=2 * p.comm_perp, slip=2 * p.slip)


def _taglia(S: dict, sel: np.ndarray) -> dict:
    return dict(S, lun=S["lun"][sel])


def _pulisci(x: dict) -> dict:
    y = {k: round(v, 5 if k == "p" else 3) for k, v in x.items() if k != "beta"}
    y["beta"] = "/".join(f"{b:+.2f}" for b in x["beta"])
    return y


def giudica(t: str, s: str, g, holm_ok: bool, v: dict, vic: pd.DataFrame, anni: pd.DataFrame) -> dict:
    """Criteri del PREREG §6."""
    S_, P_ = "S 2020–23", "P 2024–26"
    if t in ("P1a", "P1b"):
        a = anni[(anni.test == t)]; r, l = a[a.serie == "regola"].iloc[0], a[a.serie == "liquidità"].iloc[0]
        buoni = sum(float(r.get(y, np.nan)) > float(l.get(y, np.nan)) for y in ("2024", "2025", "2026"))
        c = {"1 Holm sulla prova 2024–26": holm_ok,
             "2 prova: eccesso ≥ +1 punto l'anno": g(t, s, P_) >= 1.0,
             "3 periodo intero: eccesso > 0": g(t, s, "tutto") > 0,
             "4 ultime 104 settimane: eccesso > 0": g(t, s, "ultime 104") > 0,
             "5 almeno 2 anni su 3 (2024, 2025, 2026) sopra la liquidità": buoni >= 2,
             "6 costi doppi: eccesso > 0 nella prova": g(t, "costi doppi", P_) > 0,
             "7 senza i 3 mesi migliori della prova: eccesso > 0": g(t, "senza i 3 mesi migliori", P_) > 0,
             "8 vicini: almeno 5 su 6 sopra zero nella prova": int((vic[P_] > 0).sum()) >= 5,
             "9 nessuna liquidazione": v["liquidazioni"] == 0}
        cera = g(t, s, S_) >= 1.0
        spento = not (c["2 prova: eccesso ≥ +1 punto l'anno"] and c["4 ultime 104 settimane: eccesso > 0"])
        if all(c.values()): e = "passa"
        elif cera and spento: e = "premio esaurito: c'era nel 2020–23, non basta più oggi (non passa)"
        elif spento: e = "respinta"
        else: e = "resta ipotesi (positivo ma non dimostrato o fragile)"
        return dict(verdetto=e, criteri=c)
    pp = v["p_placebo_lordo"]
    inf = {"1 Holm sul periodo intero": holm_ok, "2 alfa > 0 in sviluppo e in prova": g(t, s, S_) > 0 and g(t, s, P_) > 0,
           "3 placebo a pari rotazione p ≤ 0,05": pp <= 0.05,
           "4 vicini: almeno 5 su 6 sopra zero in entrambi i campioni": int(((vic[S_] > 0) & (vic[P_] > 0)).sum()) >= 5,
           "5 senza i 3 mesi migliori: alfa > 0": g(t, f"{s} senza i 3 mesi migliori", "tutto") > 0,
           "6 senza le 3 monete migliori: alfa > 0": g(t, f"{s} senza le 3 monete migliori", "tutto") > 0}
    ado = {"8 netto dei costi, media semplice, sopra la liquidità (intero e prova)": g(t, "netto, media semplice", "tutto") > v["rf"] and g(t, "netto, media semplice", P_) > v["rf_p"],
           "9 netto dei costi: alfa con p ≤ 0,10 sul periodo intero": g(t, "netto", "tutto", "p") <= 0.10,
           "10 costi doppi: alfa > 0 (intero e prova)": g(t, "costi doppi", "tutto") > 0 and g(t, "costi doppi", P_) > 0}
    if t == "P3":
        inf["7 oltre il momentum: alfa > 0 con t ≥ 1,65"] = g(t, f"{s} oltre il momentum", "tutto", "t") >= 1.65
    if all(inf.values()): e = "passa" if all(ado.values()) else "informazione sì, strategia no (costi o liquidità)"
    elif holm_ok and inf["2 alfa > 0 in sviluppo e in prova"]: e = "resta ipotesi"
    else: e = "respinta (non dimostrata)"
    return dict(verdetto=e, criteri={**inf, **ado})


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--conteggio"]: conteggio()
    elif a == ["--potenza"]: potenza()
    elif a == ["--sintetico"]:
        import pr_sintetico
        pr_sintetico.main()
    elif a == ["--fase2"]: fase2()
    else: raise SystemExit(__doc__)
