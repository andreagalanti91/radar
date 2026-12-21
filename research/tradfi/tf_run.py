"""TradFi · ESECUZIONE. Uso (sempre con python3 -I):

  python3 -I research/tradfi/tf_run.py --verifica    BTC: scarto fra tf_engine e radar.weekly.simulate sui dati di data/
  python3 -I research/tradfi/tf_run.py --sintetico   pipeline intera su mercati sintetici (senza effetto: tutto respinto)
  python3 -I research/tradfi/tf_run.py --stima       stima dei tempi della fase 2 (su dati sintetici della stessa forma)
  python3 -I research/tradfi/tf_run.py --prova-pipeline   percorso intero sui frame reali con rendimenti rimescolati (tempi)
  python3 -I research/tradfi/tf_run.py --fase2       FASE 2 sui dati reali: rifiuta se PREREG/codice non sono committati, se
                                                     i risultati esistono già o se i dati in cache non sono quelli registrati

La fase 2 scrive solo in research/tradfi/risultati/. Nessun file di radar/ viene modificato.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import tf_engine as E  # noqa: E402
import tf_stat as S  # noqa: E402
import tf_varianti as V  # noqa: E402

RIS = HERE / "risultati"
FILE_STUDIO = ["PREREG.md", "DATI.md", "tf_dati.py", "tf_engine.py", "tf_stat.py", "tf_varianti.py", "tf_run.py",
               "tf_sintetico.py", "test_tf.py", "dati_impronte.csv"]


# ================================================================================================ preparazione
def prepara(f: pd.DataFrame) -> pd.DataFrame:
    """Colonne della variante V (solo se c'è il volume)."""
    f = f.copy()
    if "volume" in f and f["volume"].notna().sum() > 200:
        for n in (7, 14, 28):
            f[f"vp{n}z"] = E.pressione_volume(f, n)
    return f


def _btc_frame():
    from radar.data import load_all
    from radar.features import build_features
    return build_features(load_all())


def verifica() -> str:
    """Scarto fra tf_engine (Cfg() = W3.2) e radar.weekly.simulate su BTC (data/), per più date d'inizio."""
    from radar import weekly as W
    f = _btc_frame()
    righe = []
    for st in ("2021-01-01", "2020-03-01", "2022-06-01", str(f.index[200].date())):
        a, b = W.simulate(f, start=st), E.simulate(f, start=st)
        tb = [{k: v for k, v in t.items() if k not in ("i_entry", "i_exit")} for t in b["trades"]]
        de = float(np.nanmax(np.abs(a["equity"].to_numpy() - b["equity"].to_numpy())))
        ao = (a["open"] or {}).get("pnl_close")
        bo = (b["open"] or {}).get("pnl_close")
        righe.append(f"inizio {st}: trade {len(a['trades'])}/{len(tb)} identici={a['trades'] == tb} · scarto max equity "
                     f"{de:.2e} $ · aperta {ao} / {bo} · in sospeso {a['pending']} / {b['pending']}")
    return f"Dati BTC di data/: {f.index[0].date()} → {f.index[-1].date()}\n" + "\n".join(righe)


# ================================================================================================ pipeline
def pipeline(dati: dict, rif: dict, B_boot: int = S.B_BOOT, B_plac: int = S.B_PLAC, escludi_rs: dict | None = None,
             ammessi: dict | None = None, log=print) -> dict:
    """dati = {classe: {asset: (frame, dividendo)}}, rif = {classe: serie di chiusura di riferimento per RS}.
    Ritorna verdetti (una riga per test della famiglia), panieri (per test, campione e configurazione) e righe per asset."""
    VAR = V.varianti()
    escludi_rs = escludi_rs or {}
    ammessi = ammessi or {}
    memo: dict = {}

    def run(nome: str, cl: str, a: str, per: tuple) -> dict:
        k = (nome, cl, a, per)
        if k not in memo:
            f, div = dati[cl][a]
            cfg = V.cfg_classe(VAR[nome], cl, div)
            r = E.simulate(f, cfg, start=per[0], end=per[1], rif=rif.get(cl) if cfg.rs_sett else None, ammesso=ammessi.get(a))
            r.pop("weekly", None)
            memo[k] = r
        return memo[k]

    verd, pan, per_asset = [], [], []
    for var, cl in V.TEST:
        assets = list(dati.get(cl, {}))
        if var.startswith("RS"):
            assets = [a for a in assets if a not in escludi_rs.get(cl, set())]
        if var.startswith("V"):
            assets = [a for a in assets if "vp14z" in dati[cl][a][0]]
        if not assets:
            verd.append(dict(test=f"{var}·{cl}", eseguito=False, p=1.0, motivo="dati non disponibili"))
            log(f"[{var}·{cl}] non eseguito: dati non disponibili")
            continue
        t1 = time.time()
        nomi = [var, "BH", "T40"] + V.VICINI[var]
        cd, mis, eqp, trs = {}, {}, {}, {}
        for per, tag in ((V.SVILUPPO, "S"), (V.PROVA, "P")):
            for n in nomi:
                rr = {a: run(n, cl, a, per) for a in assets}
                e = S.paniere({a: r["equity_close"] for a, r in rr.items()})
                m = S.misure(e)
                nt = sum(len(r["trades"]) + (1 if r["open"] else 0) for r in rr.values())
                cd[(n, tag)], mis[(n, tag)], eqp[(n, tag)] = m["cagr_dd"], m, e
                pan.append(dict(test=f"{var}·{cl}", campione=tag, cfg=n, trade=nt, **{k: v for k, v in m.items()}))
                if n == var:
                    trs[tag] = rr
                    for a, r in rr.items():
                        ma = E.metriche(r)
                        per_asset.append(dict(test=f"{var}·{cl}", campione=tag, asset=a, **ma))

        def k1(n: str, tag: str) -> bool:
            return bool(cd[(n, tag)] > cd[("BH", tag)] and cd[(n, tag)] > cd[("T40", tag)])

        best = "BH" if cd[("BH", "P")] >= cd[("T40", "P")] else "T40"
        bo = S.bootstrap_delta(eqp[(var, "P")], eqp[(best, "P")], B=B_boot)
        rr_p = trs["P"]
        eqs = {a: r["equity_close"] for a, r in rr_p.items()}
        tr = {a: r["trades"] + ([dict(r["open"], pnl=r["open"]["pnl_close"])] if r["open"] else []) for a, r in rr_p.items()}
        senza = S.misure(S.senza_migliori(eqs, tr, 3))["cagr_dd"]
        costo = V.COSTI[cl]["fee_long"] + V.COSTI[cl]["slip"]
        plP = S.placebo(rr_p, costo, B=B_plac)
        plS = S.placebo(trs["S"], costo, B=B_plac)
        vic = sum(k1(n, "S") and k1(n, "P") for n in V.VICINI[var])
        ntP = sum(len(r["trades"]) + (1 if r["open"] else 0) for r in rr_p.values())
        row = dict(test=f"{var}·{cl}", eseguito=True, asset=len(assets),
                   cd_S=cd[(var, "S")], cd_BH_S=cd[("BH", "S")], cd_T40_S=cd[("T40", "S")],
                   cd_P=cd[(var, "P")], cd_BH_P=cd[("BH", "P")], cd_T40_P=cd[("T40", "P")], confronto_P=best,
                   K1=k1(var, "S") and k1(var, "P"), p=bo["p"], delta=bo["delta"], ic5=bo["ic5"], ic95=bo["ic95"],
                   cd_senza3=senza, K3=bool(senza > max(cd[("BH", "P")], cd[("T40", "P")])),
                   vicini_ok=vic, K4=vic >= V.VICINI_MIN[var],
                   plac_p_P=plP["p"], plac_p_S=plS["p"], K5=bool(plP["p"] <= 0.05 and plS["p"] <= 0.5),
                   trade_P=ntP, dd_P=mis[(var, "P")]["dd"], K6=bool(ntP >= 30 and mis[(var, "P")]["dd"] >= -35.0),
                   secondi=round(time.time() - t1, 1))
        verd.append(row)
        log(f"[{var}·{cl}] eseguito ({row['secondi']} s)")
    p = {r["test"]: r["p"] for r in verd}
    ph = S.holm(p)
    for r in verd:
        r["p_holm"] = ph[r["test"]]
        r["K2"] = bool(r["p_holm"] < 0.05)
        r["passa"] = bool(r.get("eseguito") and all(r.get(k) for k in ("K1", "K2", "K3", "K4", "K5", "K6")))
    return dict(verdetti=pd.DataFrame(verd), panieri=pd.DataFrame(pan), per_asset=pd.DataFrame(per_asset), memo=memo)


def descrittivo(dati: dict, rif: dict, periodi=(V.DAL_2021,) + V.FETTE, nomi=("P", "RS", "V", "BH", "T40"),
                escludi_rs: dict | None = None) -> pd.DataFrame:
    """Tabelle per l'utente (nessun test): paniere per classe dal 2021 e nelle fette, da 10.000 $."""
    VAR = V.varianti()
    escludi_rs = escludi_rs or {}
    out = []
    for cl, aa in dati.items():
        for n in nomi:
            assets = [a for a in aa if not (n.startswith("RS") and a in escludi_rs.get(cl, set()))]
            if n.startswith("V"):
                assets = [a for a in assets if "vp14z" in aa[a][0]]
            if n.startswith("RS") and rif.get(cl) is None:   # ADDENDUM 21/12: RS solo dove c'è una serie di riferimento
                continue
            if not assets:
                continue
            for per in periodi:
                rr = {}
                for a in assets:
                    f, div = aa[a]
                    cfg = V.cfg_classe(VAR[n], cl, div)
                    rr[a] = E.simulate(f, cfg, start=per[0], end=per[1], rif=rif.get(cl) if cfg.rs_sett else None)
                e = S.paniere({a: r["equity_close"] for a, r in rr.items()})
                tt = [t for r in rr.values() for t in r["trades"] + ([dict(r["open"], pnl=r["open"]["pnl_close"])] if r["open"] else [])]
                wr = round(float(np.mean([t["pnl"] > 0 for t in tt]) * 100), 1) if tt else np.nan
                out.append(dict(classe=cl, cfg=n, da=per[0], a=per[1], asset=len(assets), trade=len(tt), wr=wr, **S.misure(e)))
    return pd.DataFrame(out)


# ================================================================================================ dati reali
def dati_reali() -> tuple[dict, dict, dict, dict]:
    import tf_dati as D
    dati, rif = {}, {}
    for cl, aa in V.CLASSI.items():
        dati[cl] = {a: (prepara(D.leggi(a)), D.LUNGHI[a][4]) for a in aa}
    rif["settore"] = D.leggi("KF_MKT")["close"]
    ammessi = {}
    az = D.CACHE / "azioni"
    if az.exists() and any(az.glob("*.csv")):             # solo con una fonte di prezzi delle azioni (DATI.md §1.3)
        dati["azione"], ammessi = carica_azioni(az)
        rif["azione"] = D.leggi("KF_MKT")["close"]
    return dati, rif, {}, ammessi


def carica_azioni(az: Path) -> tuple[dict, dict]:
    """Prezzi rettificati per frazionamenti e dividendi (open, high, low, close, volume) in cache/azioni/<TICKER>.csv e
    appartenenza punto-nel-tempo all'S&P 500 da cache/sp500_costituenti.csv (righe: data, elenco dei ticker)."""
    import tf_dati as D
    cst = pd.read_csv(D.CACHE / "sp500_costituenti.csv")
    cst["date"] = pd.to_datetime(cst["date"])
    sets = {d: set(str(t).split(",")) for d, t in zip(cst["date"], cst["tickers"])}
    giorni = sorted(sets)
    out, amm = {}, {}
    for p in sorted(az.glob("*.csv")):
        t = p.stem
        f = pd.read_csv(p, index_col=0, parse_dates=True)
        f = f[f.index <= D.END]
        if len(f) < 300:
            continue
        out[t] = (prepara(f), 0.0)
        g = pd.Series([t in sets[d] for d in giorni], index=pd.DatetimeIndex(giorni))
        amm[t] = g.reindex(f.index, method="ffill").fillna(False)
    return out, amm


def hip3_descrittivo() -> pd.DataFrame:
    """Solo descrittivo (storia breve): per mercato vivo date, liquidità, funding annuo e base contro il sottostante dove c'è."""
    import tf_dati as D
    u = D.universo_hl()
    return u


def btc_rif() -> pd.DataFrame:
    """W3.2 di BTC (radar.weekly, dati di data/) negli stessi periodi descrittivi, per il confronto chiesto dall'utente."""
    f = _btc_frame()
    out = []
    for per in (V.DAL_2021, V.FETTE[1], V.FETTE[2]):
        r = E.simulate(f, E.BTC, start=per[0], end=per[1])
        out.append(dict(classe="BTC", cfg="W3.2", da=per[0], a=per[1], asset=1, **E.metriche(r)))
    return pd.DataFrame(out)


def fedelta() -> pd.DataFrame:
    """Controllo preregistrato della convenzione "chiusura": W3.2-P con OHLC e con O=H=L=C su BTC (data/, W-SUN, costi di
    BTC) e su XSP (W-FRI, dal 2010, costi degli indici). Non cambia nessun verdetto (PREREG §9)."""
    import tf_dati as D
    righe = []
    btc = _btc_frame()
    xsp = D.leggi("XSP")
    for nome, f, cfg, st in (("BTC", btc, E.Cfg(nome="P", flusso=None, dist=False), "2021-01-01"),
                             ("XSP", xsp, V.cfg_classe(V.BASE, "indice", 0.019), "2010-01-01")):
        f = f[["open", "high", "low", "close"]].dropna()
        fc = f.copy()
        fc["open"] = fc["high"] = fc["low"] = fc["close"]
        for conv, ff in (("ohlc", f), ("chiusura", fc)):
            m = E.metriche(E.simulate(ff, cfg, start=st))
            righe.append(dict(asset=nome, convenzione=conv, da=st, **m))
    return pd.DataFrame(righe)


# ================================================================================================ guardia della fase 2
def guardia(accetta_impronte: bool = False) -> list[str]:
    errori = []
    st = subprocess.run(["git", "status", "--porcelain", "--", str(HERE)], cwd=ROOT, capture_output=True, text=True).stdout
    sporchi = [l for l in st.splitlines() if any(l.endswith(f) or f"/{f}" in l for f in FILE_STUDIO) or l.startswith("??")
               and any(x in l for x in FILE_STUDIO)]
    if sporchi:
        errori.append("file dello studio non committati: " + "; ".join(sporchi))
    for f in FILE_STUDIO:
        lg = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(HERE / f)], cwd=ROOT, capture_output=True, text=True)
        if not lg.stdout.strip():
            errori.append(f"{f} non è mai stato committato")
    if RIS.exists() and any(RIS.iterdir()):
        errori.append(f"i risultati esistono già in {RIS}: la fase 2 si esegue una volta sola")
    if not accetta_impronte:
        import hashlib
        import tf_dati as D
        reg = pd.read_csv(HERE / "dati_impronte.csv") if (HERE / "dati_impronte.csv").exists() else None
        if reg is None:
            errori.append("dati_impronte.csv mancante")
        else:
            diff = []
            for _, r in reg.iterrows():
                p = D.CACHE / r["file"]
                if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != r["sha256"]:
                    diff.append(r["file"])
            if diff:
                errori.append(f"{len(diff)} file di dati diversi da quelli registrati (es. {diff[:3]}): scrivere e committare "
                              "una deviazione in PREREG.md, poi rilanciare con --accetta-impronte")
    return errori


def fase2(accetta_impronte: bool = False) -> None:
    err = guardia(accetta_impronte)
    if err:
        print("FASE 2 RIFIUTATA:\n- " + "\n- ".join(err))
        sys.exit(2)
    RIS.mkdir(exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    logf = open(RIS / "fase2.log", "w")

    def log(s: str) -> None:
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()

    t0 = time.time()
    log(f"fase 2 · commit {head} · {pd.Timestamp.now(tz='UTC')}")
    log(verifica())
    dati, rif, esc, amm = dati_reali()
    log("classi: " + ", ".join(f"{k} {len(v)}" for k, v in dati.items()))
    out = pipeline(dati, rif, escludi_rs=esc, ammessi=amm, log=log)
    out["verdetti"].to_csv(RIS / "verdetti.csv", index=False)
    out["panieri"].to_csv(RIS / "panieri.csv", index=False)
    out["per_asset"].to_csv(RIS / "per_asset.csv", index=False)
    log(out["verdetti"].to_string())
    pd.concat([descrittivo(dati, rif, escludi_rs=esc), btc_rif()]).to_csv(RIS / "descrittivo.csv", index=False)
    fedelta().to_csv(RIS / "fedelta.csv", index=False)
    hip3_descrittivo().to_csv(RIS / "hip3.csv", index=False)
    log(f"fine · {time.time() - t0:.0f} s")


def completa_descrittivo() -> None:
    """ADDENDUM 21/12/2026: la fase 2 ha scritto verdetti, panieri e per_asset e si è interrotta nel passo descrittivo
    (W3.2-RS su classi senza serie di riferimento). Questo completa SOLO i file descrittivi, senza toccare i verdetti."""
    assert (RIS / "verdetti.csv").exists() and not (RIS / "descrittivo.csv").exists()
    dati, rif, esc, amm = dati_reali()
    pd.concat([descrittivo(dati, rif, escludi_rs=esc), btc_rif()]).to_csv(RIS / "descrittivo.csv", index=False)
    fedelta().to_csv(RIS / "fedelta.csv", index=False)
    hip3_descrittivo().to_csv(RIS / "hip3.csv", index=False)


# ================================================================================================ sintetico e stima
def sintetico(B_boot: int = 500, B_plac: int = 200) -> str:
    import tf_sintetico as T
    righe = []
    for eff in (False, True):
        dati, rif = T.dati(effetto=eff, n_per_classe={"indice": 5, "settore": 12, "energia": 3, "valuta": 6, "azione": 12})
        dati = {cl: {a: (prepara(f), d) for a, (f, d) in aa.items()} for cl, aa in dati.items()}
        out = pipeline(dati, rif, B_boot=B_boot, B_plac=B_plac, log=lambda s: None)
        v = out["verdetti"]
        cols = ["test", "K1", "p", "p_holm", "K3", "K4", "plac_p_P", "K5", "K6", "passa"]
        righe.append(f"--- effetto={eff}: passano {int(v['passa'].sum())} su {len(v)}\n" + v[cols].to_string())
    return "\n".join(righe)


def prova_pipeline(B_boot: int = 300, B_plac: int = 100) -> str:
    """Percorso intero sui frame REALI con i rendimenti giornalieri rimescolati (seme fisso): stesse date, calendari, buchi e
    volatilità, nessuna sequenza vera. Controlla che la fase 2 giri e misura i tempi; non produce risultati sui dati reali
    (si stampano solo tempi e numero di test che passano, atteso 0)."""
    dati, rif, esc, amm = dati_reali()
    rng = np.random.default_rng(123)

    def mescola(f: pd.DataFrame) -> pd.DataFrame:
        r = np.log(f["close"]).diff().dropna().to_numpy()
        c = np.exp(np.log(f["close"].iloc[0]) + np.r_[0.0, np.cumsum(rng.permutation(r))])
        g = pd.DataFrame({k: c for k in ("open", "high", "low", "close")}, index=f.index)
        return g

    dm = {cl: {a: (mescola(f), d) for a, (f, d) in aa.items()} for cl, aa in dati.items()}
    rm = {cl: mescola(pd.DataFrame({"close": s}))["close"] for cl, s in rif.items()}
    t = time.time()
    out = pipeline(dm, rm, B_boot=B_boot, B_plac=B_plac, escludi_rs=esc, ammessi=amm, log=lambda s: None)
    v = out["verdetti"]
    dur = time.time() - t
    sec = v.set_index("test")["secondi"].to_dict() if "secondi" in v else {}
    return (f"prova della pipeline su rendimenti rimescolati: {len(v)} test, eseguiti {int(v['eseguito'].sum())}, passano "
            f"{int(v['passa'].sum())} (atteso 0) · {dur:.0f} s con B = {B_boot} bootstrap e {B_plac} placebo · per test: {sec}")


def stima() -> str:
    """Tempi: una classe sintetica di 6 asset con B ridotti, scalata ai conteggi reali (classi lunghe 26 asset, azioni ~700)."""
    import tf_sintetico as T
    dati, rif = T.dati(effetto=False, n_per_classe={"valuta": 6})
    dati = {cl: {a: (prepara(f), d) for a, (f, d) in aa.items()} for cl, aa in dati.items()}
    VAR = V.varianti()
    f, _ = dati["valuta"]["valuta_0"]
    t = time.time()
    for _ in range(3):
        E.simulate(f, V.cfg_classe(VAR["P"], "valuta"), start="2000-01-01")
    sim = (time.time() - t) / 3
    rr = {a: E.simulate(ff, V.cfg_classe(VAR["P"], "valuta"), start="2018-01-01") for a, (ff, _) in dati["valuta"].items()}
    t = time.time()
    S.placebo(rr, 0.001, B=100)
    plac6 = (time.time() - t) / 100 * S.B_PLAC
    eq = S.paniere({a: r["equity_close"] for a, r in rr.items()})
    t = time.time()
    S.bootstrap_delta(eq, eq * 1.0, B=500)
    boot = (time.time() - t) / 500 * S.B_BOOT
    n_lunghi = sum(len(v) for v in V.CLASSI.values())
    sims_lunghi = 0
    for var, cl in V.TEST:
        if cl == "azione":
            continue
        sims_lunghi += len(V.CLASSI[cl]) * (3 + len(V.VICINI[var])) * 2
    t_lunghi = sims_lunghi * sim + 12 * (plac6 / 6 * 7) + 6 * boot
    desc = n_lunghi * 5 * 4 * sim * 0.6
    n_az = 700
    t_az = n_az * (3 + 4 + 2 + 2) * 2 * sim + 6 * plac6 / 6 * n_az + 3 * boot
    return (f"una simulazione 2000–2026 (asset di sola chiusura): {sim * 1000:.0f} ms · placebo {S.B_PLAC} prove su 6 asset: "
            f"{plac6:.0f} s · bootstrap {S.B_BOOT}: {boot:.0f} s\n"
            f"classi a storia lunga ({n_lunghi} asset, {sum(c != 'azione' for _, c in V.TEST)} test, stima grezza): ~{(t_lunghi + desc) / 60:.0f} min\n"
            f"classe azioni (solo con una fonte di prezzi, ~{n_az} titoli, 3 test): ~{t_az / 3600:.1f} h")


if __name__ == "__main__":
    a = set(sys.argv[1:])
    if "--verifica" in a:
        print(verifica())
    if "--sintetico" in a:
        print(sintetico())
    if "--stima" in a:
        print(stima())
    if "--prova-pipeline" in a:
        print(prova_pipeline())
    if "--fase2" in a:
        fase2(accetta_impronte="--accetta-impronte" in a)
    elif "--completa-descrittivo" in a:   # ADDENDUM 21/12/2026
        completa_descrittivo()
