"""TradFi strategie · ESECUZIONE. Uso (sempre con python3 -I):

  python3 -I research/tradfi_strategie/ts_run.py --sintetico       pipeline su mercati sintetici (senza effetto / con effetto)
  python3 -I research/tradfi_strategie/ts_run.py --stima           stima dei tempi della fase 2
  python3 -I research/tradfi_strategie/ts_run.py --prova-pipeline  percorso F1–F5 sui frame reali con rendimenti rimescolati
                                                                   (stampa solo tempi e numero di test che passano, atteso 0)
  python3 -I research/tradfi_strategie/ts_run.py --fase2a          FASE 2a (F1–F5): una sola volta, rifiuta se PREREG/codice
                                                                   non sono committati, se i risultati esistono o se i dati
                                                                   in cache non sono quelli registrati
  python3 -I research/tradfi_strategie/ts_run.py --registra-chiavi  scrive impronte_chiavi.csv (dati delle chiavi arrivati)
  python3 -I research/tradfi_strategie/ts_run.py --fase2b          FASE 2b (F6–F7, dati delle chiavi registrati in
                                                                   impronte_chiavi.csv e committati); con --chiusura e senza
                                                                   dati chiude il ciclo con p = 1 per F6–F7

Scrive solo in research/tradfi_strategie/risultati/. Nessun file di radar/ o di research/tradfi/ viene modificato.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TF = HERE.parent / "tradfi"
for p in (str(ROOT), str(TF), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import tf_stat as TS  # noqa: E402
import ts_motore as M  # noqa: E402
import ts_regole as R  # noqa: E402
import ts_stat as S  # noqa: E402
import ts_varianti as V  # noqa: E402

RIS = HERE / "risultati"
FILE_STUDIO = ["PREREG.md", "DATI_CHIAVI.md", "ts_motore.py", "ts_regole.py", "ts_varianti.py", "ts_stat.py", "ts_dati.py",
               "ts_run.py", "ts_sintetico.py", "test_ts.py", "scarica_chiavi.py"]
PANIERE = {"bh", "t40", "f1", "f3", "f3f1", "f4", "f5tom", "f5fest"}
FIN_EQ = {"indice", "settore", "mercato"}


# ================================================================================================ costruzione delle unità
def unita(var: V.Var, uni: str, D, ribilancia: bool) -> list[dict]:
    """Una unità = una simulazione (un asset con il suo capitale, o un portafoglio). Ritorna le unità con chiusure, pesi,
    strumenti, rendimenti annui (dividendo o carry), pesi iniziali e componenti per il placebo."""
    p = var.p()
    assets = V.UNIVERSI[uni]
    rf = D.rf_idx
    out = []

    def rend_di(a, cal):
        if uni == "fx_usd":
            if D.tassi is None:
                raise RuntimeError("F7 senza tassi")
            fx = pd.DataFrame({a: D.serie[a]})
            return R.carry(fx, D.tassi, 1)
        if D.div.get(a):
            return pd.DataFrame({a: D.div[a]}, index=cal)
        return None

    def strum(a):
        return {a: V.STRUMENTI[D.classe[a]]}

    if var.regola in PANIERE:
        for a in assets:
            c = D.serie[a].dropna()
            C = c.to_frame(a)
            u = dict(C=C, target=None, strumenti=strum(a), rend=rend_di(a, c.index), iniziale=None,
                     ribilancia=False, componenti={}, asset=a)
            eq_rf = rf if D.classe[a] in FIN_EQ else None
            if var.regola == "bh":
                u["iniziale"] = {a: 1.0}
            elif var.regola == "t40":
                u["target"] = R.t40(c).to_frame(a)
            elif var.regola == "f1":
                u["target"] = R.f1(c, eq_rf, p["ls"], p["orizzonti"], p["tipo"], D.div.get(a, 0.0)).to_frame(a)
            elif var.regola == "f3":
                u["target"] = R.f3(c, p["n_vol"], p["tetto"], p["obiettivo"]).to_frame(a)
                u["ribilancia"] = True
            elif var.regola == "f3f1":
                w, s = R.f3_f1(c, eq_rf, p["n_vol"], p["tetto"], p["obiettivo"], p["orizzonti"], p["tipo"], D.div.get(a, 0.0))
                u["target"] = w.to_frame(a)
                u["componenti"] = dict(vol=R.f3(c, p["n_vol"], p["tetto"], p["obiettivo"]).to_frame(a), f1=s.to_frame(a))
                u["ribilancia"] = True
            elif var.regola == "f4":
                u["target"] = R.f4(c, p["tipo"], p["soglia"], p["cali"], p["uscita"]).to_frame(a)
            elif var.regola == "f5tom":
                u["target"] = R.f5_tom(c, p["a"], p["b"]).to_frame(a)
            elif var.regola == "f5fest":
                u["target"] = R.f5_prefestivi(c, p["a"], p["b"]).to_frame(a)
            out.append(u)
        return out
    if var.regola == "f1vt":
        ser = {a: D.serie[a].dropna() for a in assets}
        W = R.f1_vt(ser, rf, {a for a in assets if D.classe[a] in FIN_EQ}, p["n_vol"], p["tetto"], 0.10, p["orizzonti"],
                    p["tipo"], D.div)
        C = pd.DataFrame(ser)
        rend = pd.DataFrame({a: D.div[a] for a in assets if D.div.get(a)}, index=C.index)
        out.append(dict(C=C, target=pd.DataFrame(W), strumenti={a: V.STRUMENTI[D.classe[a]] for a in assets},
                        rend=rend if rend.shape[1] else None, iniziale=None, ribilancia=True, componenti={}, asset="multi"))
    elif var.regola == "f2":
        C = pd.DataFrame({a: D.serie[a] for a in V.SETTORI}).dropna(how="all")
        W = R.f2(C, D.serie["KF_MKT"], p["lookback"], p["top"], p["filtro"])
        out.append(dict(C=C, target=W, strumenti={a: V.STRUMENTI["settore"] for a in V.SETTORI}, rend=None, iniziale=None,
                        ribilancia=True, componenti={}, asset="settori"))
    elif var.regola == "f6":
        if D.eventi is None:
            raise RuntimeError("F6 senza dati")
        cal = D.serie["SPX"].dropna().index
        T, usati = R.f6(D.eventi, D.azioni, cal, p["tipo"], p["tenuta"], p["ritardo"])
        cols = {"SPX": D.serie["SPX"]}
        for u_ in usati:                       # serie intera del titolo: il placebo sposta l'evento nello stesso anno
            cols[u_["col"]] = D.azioni[u_["ticker"]]
        C = pd.DataFrame(cols)
        strumenti = {k: V.STRUMENTI["azione"] for k in cols}
        strumenti["SPX"] = V.STRUMENTI["indice"]
        out.append(dict(C=C, target=T, strumenti=strumenti, rend=pd.DataFrame({"SPX": D.div["SPX"]}, index=C.index),
                        iniziale=None, ribilancia=False, componenti=dict(usati=usati), asset="f6"))
    elif var.regola == "f7":
        if D.tassi is None:
            raise RuntimeError("F7 senza tassi")
        fx = pd.DataFrame({a: D.serie[a] for a in V.VALUTE_USD}).dropna(how="all")
        W = R.f7(fx, D.tassi, p["tipo"], p["ritardo"], p["n"], p["banda"])
        out.append(dict(C=fx, target=W, strumenti={a: V.STRUMENTI["valuta"] for a in V.VALUTE_USD},
                        rend=R.carry(fx, D.tassi, 1), iniziale=None, ribilancia=True, componenti={}, asset="fx"))
    else:
        raise ValueError(var.regola)
    return out


# ================================================================================================ esecuzione e misure
class Motore:
    def __init__(self, D):
        self.D = D
        self.memo: dict = {}

    def esegui(self, var: V.Var, uni: str, per: tuple, ribilancia: bool = False) -> dict:
        k = (var, uni, per)
        if k in self.memo:
            return self.memo[k]
        D = self.D
        us = unita(var, uni, D, ribilancia)
        sims, piani, eps = [], [], []
        N = len(us)
        for j, u in enumerate(us):
            sim = M.simula(u["C"], u["target"], u["strumenti"], D.rf_idx, per[0], per[1], rend=u["rend"],
                           iniziale=u["iniziale"], ribilancia=u["ribilancia"])
            pi = S.Piano(u["C"], u["target"], u["strumenti"], u["rend"], D.rf_idx, per[0], per[1], u["iniziale"],
                         u["ribilancia"], dict(u["componenti"]))
            sims.append(sim)
            piani.append(pi)
            for e in sim["episodi"] + sim["aperti"]:
                e["unita"], e["contrib"] = j, e["pnl_tot"] / N
                eps.append(e)
        eq = TS.paniere({j: s["equity_close"] for j, s in enumerate(sims)})
        st = M.statistica(eq, D.rf_idx)
        mis = TS.misure(eq)
        wr = float(np.mean([e["pnl_tot"] > 0 for e in eps]) * 100) if eps else np.nan
        r = dict(eq=eq, sims=sims, piani=piani, episodi=eps, S=st["S"], cagr_ecc=st["cagr_ecc"], dd_ecc=st["dd_ecc"],
                 mis=mis, trade=len(eps), wr=wr, N=N)
        self.memo[k] = r
        return r

    def senza(self, r: dict, k: int = 3) -> pd.Series:
        """Paniere senza i k episodi con il contributo in dollari più alto."""
        top = sorted(r["episodi"], key=lambda e: -e["contrib"])[:k]
        eqs = {}
        for j, s in enumerate(r["sims"]):
            via = [e for e in top if e["unita"] == j]
            eqs[j] = S.senza_episodi(s["equity_close"], s["grf"], s["t0"], via) if via else s["equity_close"]
        return TS.paniere(eqs)


def criteri(mo: Motore, t: V.Test, B_boot: int = S.B_BOOT, B_plac: int = S.B_PLAC, log=print) -> tuple[dict, list]:
    """K1–K6 di un test (PREREG §8) e righe per campione (variante, vicini, confronti)."""
    t1 = time.time()
    righe = []
    res = {}
    for per, tag in ((V.SVILUPPO, "S"), (V.PROVA, "P")):
        for nome, var, uni in ((t.variante.nome, t.variante, t.universo),) + tuple((v.nome, v, t.universo) for v in t.vicini) \
                + tuple(t.confronti):
            r = mo.esegui(var, uni, per, t.ribilancia)
            res[(nome, tag)] = r
            righe.append(dict(test=t.id, campione=tag, cfg=nome, ruolo=("variante" if nome == t.variante.nome else
                              "confronto" if nome in [c[0] for c in t.confronti] else "vicino"),
                              S=r["S"], cagr_ecc=r["cagr_ecc"], trade=r["trade"], wr=r["wr"], **r["mis"]))
    cn = [c[0] for c in t.confronti]
    v = t.variante.nome

    def k1(n, tag):
        r = res[(n, tag)]
        return bool(r["cagr_ecc"] > 0 and all(r["S"] > res[(c, tag)]["S"] for c in cn))

    best = max(cn, key=lambda c: res[(c, "P")]["S"])
    rv, rb = res[(v, "P")], res[(best, "P")]
    bo = TS.bootstrap_delta(M.eccesso(rv["eq"], mo.D.rf_idx), M.eccesso(rb["eq"], mo.D.rf_idx), B=B_boot)
    if t.k3 == "mesi":
        senza = S.senza_mesi(rv["eq"], rb["eq"], 3)
    else:
        senza = mo.senza(rv, 3)
    s_senza = M.statistica(senza, mo.D.rf_idx)["S"]
    out_pl = {}
    for tag in ("S", "P"):
        piani = res[(v, tag)]["piani"]
        if t.placebo == "shift":
            S.prepara_shift(piani)
        extra = None
        if t.placebo == "eventi":
            extra = dict(genera=genera_eventi(mo.D, res[(v, tag)]))
        out_pl[tag] = S.placebo(t.placebo, piani, B=B_plac, extra=extra)
    vic = sum(k1(n.nome, "S") and k1(n.nome, "P") for n in t.vicini)
    ntP, ddP = rv["trade"], rv["mis"]["dd"]
    row = dict(test=t.id, famiglia=t.famiglia, fase=t.fase, eseguito=True,
               S_S=res[(v, "S")]["S"], **{f"S_{c}_S": res[(c, "S")]["S"] for c in cn},
               S_P=rv["S"], **{f"S_{c}_P": res[(c, "P")]["S"] for c in cn}, confronto_P=best,
               cagr_P=rv["mis"]["cagr"], cagr_ecc_P=rv["cagr_ecc"], K1=k1(v, "S") and k1(v, "P"),
               p=bo["p"], delta=bo["delta"], ic5=bo["ic5"], ic95=bo["ic95"],
               S_senza3=s_senza, K3=bool(all(s_senza > res[(c, "P")]["S"] for c in cn)),
               vicini_ok=vic, vicini_min=t.vicini_min, K4=vic >= t.vicini_min,
               plac_p_P=out_pl["P"]["p"], plac_p_S=out_pl["S"]["p"],
               K5=bool(out_pl["P"]["p"] <= 0.05 and out_pl["S"]["p"] <= 0.5),
               trade_P=ntP, dd_P=ddP, K6=bool(ddP >= -35.0 and (t.min_trade is None or ntP >= t.min_trade)),
               secondi=round(time.time() - t1, 1))
    log(f"[{t.id}] eseguito ({row['secondi']} s)")
    return row, righe


def genera_eventi(D, r: dict):
    """Placebo F6: ogni evento usato (stesso titolo, stessa tenuta) a una data casuale dello stesso anno, lontana almeno 40
    sedute dalla data vera e con prezzi del titolo in tutta la finestra; copertura SPX opposta e uguale."""
    prep: dict = {}

    def prepara(p: S.Piano) -> list:
        cols = list(p.C.columns)
        anni = p.idx.year.to_numpy()
        pos = np.arange(len(p.idx))
        out = []
        for c in cols:
            if c == "SPX":
                continue
            s = p.target[c].dropna() if c in p.target else pd.Series(dtype=float)
            if len(s) < 2:
                continue
            d0, d1 = p.idx.get_indexer(s.index[:2])
            if d0 < 0 or d1 < 0:
                continue
            L = d1 - d0
            q = p.Q[:, cols.index(c)]
            cq = np.r_[0, np.cumsum(q)]
            cand = pos[(anni == anni[d0]) & (np.abs(pos - d0) > 40) & (pos + L + 2 <= len(pos))]
            if len(cand):
                pieni = (cq[np.minimum(cand + L + 2, len(pos))] - cq[cand]) == (np.minimum(cand + L + 2, len(pos)) - cand)
                cand = cand[pieni]
            if len(cand):
                out.append((cols.index(c), float(s.iloc[0]), L, cand))
        return out

    def gen(p: S.Piano, rng) -> np.ndarray:
        if id(p) not in prep:
            prep[id(p)] = prepara(p)
        H = np.zeros((len(p.idx), p.C.shape[1]))
        js = list(p.C.columns).index("SPX")
        for j, w, L, cand in prep[id(p)]:
            k = int(cand[rng.integers(0, len(cand))])
            H[k + 2:k + L + 2, j] = w
            H[k + 2:k + L + 2, js] -= w
        return H
    return gen


def holm18(p: dict) -> dict:
    """Holm sui 18 test dichiarati: i test non eseguiti entrano con p = 1."""
    tutti = {t.id: float(p.get(t.id, 1.0)) for t in V.TEST}
    return TS.holm(tutti)


def pipeline(D, fase: str | set, B_boot: int = S.B_BOOT, B_plac: int = S.B_PLAC, log=print, solo: list | None = None) -> dict:
    fasi = {fase} if isinstance(fase, str) else set(fase)
    mo = Motore(D)
    verd, righe = [], []
    for t in V.TEST:
        if t.fase not in fasi or (solo and t.id not in solo):
            continue
        try:
            row, rr = criteri(mo, t, B_boot, B_plac, log)
        except RuntimeError as e:                      # dati delle chiavi assenti
            row, rr = dict(test=t.id, famiglia=t.famiglia, fase=t.fase, eseguito=False, p=1.0, motivo=str(e)), []
            log(f"[{t.id}] non eseguito: {e}")
        verd.append(row)
        righe += rr
    v = pd.DataFrame(verd)
    return dict(verdetti=v, campioni=pd.DataFrame(righe), motore=mo)


def applica_holm(v: pd.DataFrame, p_altri: dict | None = None) -> pd.DataFrame:
    p = dict(p_altri or {})
    p.update({r.test: r.p for r in v.itertuples() if r.eseguito})
    ph = holm18(p)
    v = v.copy()
    v["p_holm"] = v["test"].map(ph)
    v["K2"] = v["p_holm"] < 0.05
    ks = ["K1", "K2", "K3", "K4", "K5", "K6"]
    v["passa"] = v.apply(lambda r: bool(r.get("eseguito")) and all(bool(r.get(k)) for k in ks), axis=1)
    return v


def descrittivo(mo: Motore, fase: str) -> pd.DataFrame:
    """Tabelle per l'utente (nessun test): dal 2021 e nelle fette 2021–23 / 2024–oggi, 10.000 $; variante, vicini, confronti;
    la variante anche senza il trade migliore."""
    out = []
    for t in V.TEST:
        if t.fase != fase:
            continue
        for per in (V.DAL_2021,) + V.FETTE:
            for nome, var, uni in ((t.variante.nome, t.variante, t.universo),) + \
                    tuple((x.nome, x, t.universo) for x in t.vicini) + tuple(t.confronti):
                try:
                    r = mo.esegui(var, uni, per, t.ribilancia)
                except RuntimeError:
                    continue
                out.append(dict(test=t.id, cfg=nome, da=per[0], a=per[1], S=r["S"], trade=r["trade"], wr=r["wr"],
                                **r["mis"]))
                if nome == t.variante.nome and per == V.DAL_2021 and t.k3 == "episodi" and r["episodi"]:
                    e1 = mo.senza(r, 1)
                    out.append(dict(test=t.id, cfg=nome + " senza il migliore", da=per[0], a=per[1],
                                    S=M.statistica(e1, mo.D.rf_idx)["S"], trade=r["trade"] - 1, wr=np.nan, **TS.misure(e1)))
    if fase == "2b":                                   # Nasdaq-100 e Nikkei (FRED): solo descrittivi, nessun test
        D = mo.D
        for k, ser in D.extra.items():
            D.serie[k], D.classe[k], D.div[k] = ser, "indice", 0.0   # indici di solo prezzo, dividendo non aggiunto
            V.UNIVERSI[k] = [k]
            f1 = V.TEST[0].variante
            f3 = V.TEST[8].variante
            for per in (V.SVILUPPO, V.PROVA, V.DAL_2021) + V.FETTE:
                for nome, var in (("F1-MH-LF", f1), ("F3-VT20", f3), ("BH", V.BH), ("T40", V.T40)):
                    try:
                        r = mo.esegui(var, k, per)
                    except Exception:  # noqa: BLE001  (storia insufficiente nel periodo)
                        continue
                    out.append(dict(test=f"descrittivo·{k}", cfg=nome, da=per[0], a=per[1], S=r["S"], trade=r["trade"],
                                    wr=r["wr"], **r["mis"]))
    return pd.DataFrame(out)


# ================================================================================================ guardia
def _git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def guardia(fase: str, accetta_impronte: bool = False) -> list[str]:
    err = []
    st = _git("status", "--porcelain", "--", str(HERE))
    for l in st.splitlines():
        if any(l.rstrip().endswith(f) for f in FILE_STUDIO + ["impronte_chiavi.csv"]):
            err.append(f"file dello studio non committato: {l.strip()}")
    for f in FILE_STUDIO:
        if not _git("log", "-1", "--format=%h", "--", str(HERE / f)).strip():
            err.append(f"{f} non è mai stato committato")
    out = RIS / f"fase{fase}"
    if out.exists() and any(out.iterdir()):
        err.append(f"i risultati esistono già in {out}: la fase {fase} si esegue una volta sola")
    if fase == "2b" and not (RIS / "fase2a" / "verdetti.csv").exists():
        err.append("manca la fase 2a")
    if not accetta_impronte:
        import tf_dati as D
        reg = pd.read_csv(TF / "dati_impronte.csv")
        diff = [r.file for r in reg.itertuples() if not r.file.startswith("hl")
                and (not (D.CACHE / r.file).exists() or hashlib.sha256((D.CACHE / r.file).read_bytes()).hexdigest() != r.sha256)]
        if diff:
            err.append(f"{len(diff)} file della cache TradFi diversi da quelli registrati (es. {diff[:3]})")
        if fase == "2b":
            import ts_dati as TD
            ora = TD.impronte_chiavi()
            p = HERE / "impronte_chiavi.csv"
            if len(ora):
                if not p.exists() or not _git("log", "-1", "--format=%h", "--", str(p)).strip():
                    err.append("dati delle chiavi presenti ma impronte_chiavi.csv non scritto o non committato")
                else:
                    reg2 = pd.read_csv(p)
                    if sorted(zip(reg2.file, reg2.sha256)) != sorted(zip(ora.file, ora.sha256)):
                        err.append("dati delle chiavi diversi da impronte_chiavi.csv")
    return err


def _scrivi(cartella: Path, nome: str, df: pd.DataFrame) -> None:
    df.to_csv(cartella / nome, index=False)


def fase2(fase: str, accetta_impronte: bool = False, chiusura: bool = False) -> None:
    import ts_dati as TD
    err = guardia(fase, accetta_impronte)
    D = TD.reali(con_chiavi=(fase == "2b"))
    if fase == "2b" and D.tassi is None and D.eventi is None and not chiusura:
        err.append("nessun dato delle chiavi: per chiudere il ciclo con p = 1 per F6–F7 usare --chiusura")
    if err:
        print(f"FASE {fase} RIFIUTATA:\n- " + "\n- ".join(err))
        sys.exit(2)
    out = RIS / f"fase{fase}"
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / f"fase{fase}.log", "w")

    def log(s: str) -> None:
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()

    t0 = time.time()
    log(f"fase {fase} · commit {_git('rev-parse', '--short', 'HEAD').strip()} · {pd.Timestamp.now(tz='UTC')}")
    res = pipeline(D, fase, log=log)
    v = res["verdetti"]
    if fase == "2a":
        v = applica_holm(v)                                  # F6–F7 con p = 1: limite superiore (PREREG §8)
        v = v.rename(columns={"p_holm": "p_holm_provvisorio", "K2": "K2_provvisorio", "passa": "passa_provvisorio"})
    else:
        va = pd.read_csv(RIS / "fase2a" / "verdetti.csv")
        tutte = pd.concat([va.drop(columns=[c for c in va.columns if c.endswith("_provvisorio")]), v], ignore_index=True)
        tutte = applica_holm(tutte)
        _scrivi(RIS, "verdetti_finali.csv", tutte)
        log(tutte[["test", "eseguito", "K1", "p", "p_holm", "K3", "K4", "K5", "K6", "passa"]].to_string())
    _scrivi(out, "verdetti.csv", v)
    _scrivi(out, "campioni.csv", res["campioni"])
    log(v.to_string())
    desc = descrittivo(res["motore"], fase)
    if fase == "2a":                                     # W3.2 di BTC negli stessi periodi (confronto chiesto dall'utente)
        try:
            import tf_run
            desc = pd.concat([desc, tf_run.btc_rif().rename(columns={"classe": "test", "n": "trade"})], ignore_index=True)
        except Exception as e:  # noqa: BLE001
            log(f"W3.2 BTC non disponibile per il confronto: {type(e).__name__}")
    _scrivi(out, "descrittivo.csv", desc)
    log(f"fine · {time.time() - t0:.0f} s")


# ================================================================================================ sintetico, prova e stima
def sintetico(B_boot: int = 1000, B_plac: int = 200, semi=(11, 12)) -> str:
    """Senza effetto (tutti i 18 test, atteso 0 promossi) e potenza: ogni famiglia con il SOLO suo effetto (solo i suoi test)."""
    import ts_sintetico as T
    righe = []
    cols = ["test", "K1", "p", "p_holm", "K3", "K4", "plac_p_S", "plac_p_P", "K5", "K6", "passa"]
    for seme in semi:
        res = pipeline(T.dati(effetto=False, seme=seme), {"2a", "2b"}, B_boot=B_boot, B_plac=B_plac, log=lambda s: None)
        v = applica_holm(res["verdetti"])
        righe.append(f"--- senza effetto, seme {seme}: promossi {int(v['passa'].sum())} su {len(v)}\n"
                     + v[cols].round(4).to_string())
    for fam in ("F1", "F2", "F3", "F4", "F5", "F6", "F7"):
        solo = [t.id for t in V.TEST if t.famiglia == fam]
        for seme in semi:
            res = pipeline(T.dati(effetto={fam}, seme=seme), {"2a", "2b"}, B_boot=B_boot, B_plac=B_plac,
                           log=lambda s: None, solo=solo)
            v = applica_holm(res["verdetti"])            # Holm con m = 18 (gli altri test con p = 1)
            righe.append(f"--- solo effetto {fam}, seme {seme}: promossi {int(v['passa'].sum())} su {len(v)}\n"
                         + v[cols].round(4).to_string())
    return "\n".join(righe)


def prova_pipeline(B_boot: int = 300, B_plac: int = 100) -> str:
    """F1–F5 sui frame REALI con i rendimenti giornalieri rimescolati (seme fisso): stessi calendari e buchi, nessuna
    sequenza vera. Stampa solo tempi e numero di test che passano (atteso 0)."""
    import ts_dati as TD
    D = TD.reali()
    rng = np.random.default_rng(123)
    for a, s in list(D.serie.items()):
        s = s.dropna()
        r = np.log(s).diff().dropna().to_numpy()
        D.serie[a] = pd.Series(np.exp(np.log(s.iloc[0]) + np.r_[0.0, np.cumsum(rng.permutation(r))]), index=s.index)
    t = time.time()
    res = pipeline(D, "2a", B_boot=B_boot, B_plac=B_plac, log=lambda s: None)
    v = applica_holm(res["verdetti"])
    sec = v.set_index("test")["secondi"].to_dict()
    return (f"prova della pipeline F1–F5 su rendimenti rimescolati: {len(v)} test, passano {int(v['passa'].sum())} "
            f"(atteso 0) · {time.time() - t:.0f} s con B = {B_boot} bootstrap e {B_plac} placebo · per test (s): {sec}")


def stima() -> str:
    import ts_sintetico as T
    D = T.dati(effetto=False, seme=3)
    t = time.time()
    res = pipeline(D, {"2a", "2b"}, B_boot=200, B_plac=50, log=lambda s: None)
    dur = time.time() - t
    v = res["verdetti"]
    t = time.time()
    descrittivo(res["motore"], "2a")
    desc = time.time() - t
    # tempi: simulazioni (fisse) + placebo (lineare in B) + bootstrap (lineare in B); scala da (200, 50) a (5000, 2000)
    t = time.time()
    res2 = pipeline(D, {"2a", "2b"}, B_boot=200, B_plac=100, log=lambda s: None)
    dur2 = time.time() - t
    plac_50 = max(dur2 - dur, 0.0)                        # 50 placebo in più
    stima_tot = dur + plac_50 / 50 * (S.B_PLAC - 50) + dur * 0.05 * (S.B_BOOT / 200)
    per = v.set_index("test")["secondi"].to_dict()
    return (f"sintetico (B = 200/50): {dur:.0f} s; con 50 placebo in più: {dur2:.0f} s; descrittivi {desc:.0f} s\n"
            f"stima con B = {S.B_BOOT} bootstrap e {S.B_PLAC} placebo: ~{stima_tot / 60:.0f} min per F1–F7 "
            f"(fase 2a ≈ 80%, fase 2b ≈ 20%)\nper test (s, B ridotti): {per}")


if __name__ == "__main__":
    a = set(sys.argv[1:])
    if "--sintetico" in a:
        print(sintetico())
    if "--stima" in a:
        print(stima())
    if "--prova-pipeline" in a:
        print(prova_pipeline())
    if "--fase2a" in a:
        fase2("2a", accetta_impronte="--accetta-impronte" in a)
    if "--registra-chiavi" in a:                         # dopo l'arrivo dell'artifact: impronte da committare prima di --fase2b
        import ts_dati as TD
        print(TD.impronte_chiavi(scrivi=True).to_string())
    if "--fase2b" in a:
        fase2("2b", accetta_impronte="--accetta-impronte" in a, chiusura="--chiusura" in a)
