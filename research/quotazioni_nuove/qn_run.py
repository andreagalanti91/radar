"""quotazioni_nuove · ORCHESTRATORE (PREREG.md).
  --conteggio  quante monete, rotazione, costi, copertura del funding: nessun rendimento            → conteggio.txt
  --potenza    errore standard e vantaggio minimo rilevabile, da portafogli di monete MATURE a caso  → potenza.txt
  --fase2      esiti; una volta sola; rifiuta se codice/PREREG non sono committati o i dati hanno un'altra impronta"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "research" / "premi")]
import pr_ls as L  # noqa: E402
import pr_stat as T  # noqa: E402
import pr_run as PR  # noqa: E402
import qn_motore as M  # noqa: E402

DATI = ROOT / "research" / "premi" / "cache" / "alt_1d.csv.gz"
IMPRONTA = "40f835578c7d4bbbfdb52ed18139576489af590b09fce88ad1ece944a55de498"        # = research/premi/MANIFEST.txt
REGOLE = {"N1": M.R(), "N2": M.R(sotto=True)}
VICINI = {"età 15–90": dict(da=15, a=90), "età 30–180": dict(da=30, a=180), "età 15–365": dict(da=15, a=365),
          "volume ≥ 20 M$": dict(liq_min=20e6), "pesi inversi alla volatilità": dict(invvol=True), "copertura mercato": dict(copertura="mercato")}
CAMP = {"tutto": (None, None), "S 2020–23": (None, "2023-12-31"), "P 2024–26": ("2024-01-01", None), "D dal 10/02/2025": ("2025-02-10", None)}
LB, SEME, N_PL = 8.0, 20261222, 400
_G: dict = {}


def carica():
    d = pd.read_csv(DATI, parse_dates=["data"]); d = d[d["data"] >= "2020-01-01"]
    pn = L.pannello(d, PR.escluse() - {M.BTC})
    return pn, [M.prepara(pn, k) for k in range(7)]


def fetta(x, c): return PR.fetta(x, *CAMP[c])


def intercetta(y, F) -> float:
    """Intercetta OLS sulle sole settimane con fattori definiti (come pr_stat.alfa): a inizio 2020 non ci sono monete mature."""
    X = np.column_stack([np.ones(len(y)), F.reindex(y.index).to_numpy(float)]); ok = np.isfinite(X).all(1)
    return float(np.linalg.lstsq(X[ok], y.to_numpy(float)[ok], rcond=None)[0][0])


def _init(SS, F): _G.update(SS=SS, F=F)


def _pl(a):
    nome, z, statistica = a
    q = _G["Q"][nome]; y = M.placebo(_G["SS"], q["W"], np.random.default_rng([SEME, z]))
    y = y[q["attive"].reindex(y.index).fillna(False)]
    if statistica == "es":
        return [(T.alfa(fetta(y, c), _G["F"], LB, 400, z)["es"], T.alfa(fetta(y, c), _G["F"], LB, 50, z)["df"]) for c in CAMP]
    return intercetta(y, _G["F"])


def in_parallelo(args):
    with Pool(3) as p:                       # fork: i dati si ereditano
        return p.map(_pl, args, chunksize=4)


def fase1(cosa: str) -> None:
    o = PR.Uscita(); pn, SS = carica(); S = SS[0]; F = M.media_fasi([M.fattori(s) for s in SS])
    if cosa == "--conteggio":
        primo = pd.Series({s: pn["close"][s].first_valid_index() for s in S["serie"][S["vera"]]})
        o("Quotazioni vere (nuove serie, senza riquotazioni/SETTLED/TradFi) per anno:", primo.dt.year.value_counts().sort_index().to_dict())
        for n, r in REGOLE.items():
            sel = M.nuove(S, r); W = M.pesi(sel, S, r); q = L.corri(W, S); a = L.attive(W); nn = pd.Series((W < 0).sum(1), S["lun"])
            o(f"{n}: monete distinte {int((W < 0).any(0).sum())}; monete corte in media per anno {nn.groupby(nn.index.year).mean().round(0).astype(int).to_dict()}; "
              f"primo lunedì attivo {S['lun'][a][0].date()}; settimane ferme dopo {int((nn[a] == 0).sum())}")
            o(f"    esposizione corta media {100 * np.where(W < 0, -W, 0).sum(1)[a].mean():.0f}%, rotazione {q['rot'][a].mean():.2f} a settimana, costo {100 * T.ANNO * q['costi'][a].mean():.1f} punti l'anno, "
              f"ordini a settimana {((W != 0) | (np.vstack([W[:1] * 0, W[:-1]]) != 0)).sum(1)[a].mean():.0f}, delisting in posizione {int((S['DEL'] & (W < 0)).sum())}, funding mancante {S['FM'][W < 0].sum() / max(7 * (W < 0).sum(), 1):.4f}")
        o("Monete mature per lunedì, per anno:", pd.Series(M.mature(S).sum(1), S["lun"]).groupby(S["lun"].year).mean().round(0).astype(int).to_dict())
        o.salva("conteggio.txt")
        return
    _init(SS, F); _G["Q"] = {n: M.corri(SS, r) for n, r in REGOLE.items()}
    o("Errore standard dell'alfa netta e vantaggio minimo rilevabile (MDE, una coda, potenza 80%), da portafogli di monete mature a caso con")
    o("gli stessi pesi e le stesse date (mediana di 24 estrazioni). Punti % l'anno sul capitale. La media non viene calcolata.")
    for n in REGOLE:
        z = np.array(in_parallelo([(n, k, "es") for k in range(24)]))
        for j, c in enumerate(CAMP):
            e, df = np.median(z[:, j, 0]), z[0, j, 1]
            o(f"{n} {c:18s} ES {e:5.1f}   MDE α 0,05 {T.mde(e, df, .05):5.1f}   MDE α 0,025 {T.mde(e, df, .05 / 2):5.1f}")
    o.salva("potenza.txt")


def controlla() -> str:
    if (HERE / "risultati.txt").exists():
        raise SystemExit("rifiuto: risultati.txt esiste già")
    g = lambda *a: subprocess.run(["git", "-C", str(HERE), *a], capture_output=True, text=True)  # noqa: E731
    for f in ("PREREG.md", "qn_motore.py", "qn_run.py", "test_qn.py", "conteggio.txt", "potenza.txt", "../premi/pr_ls.py", "../premi/pr_stat.py", "../premi/escluse.txt"):
        if g("ls-files", "--error-unmatch", f).returncode or g("diff", "--quiet", "HEAD", "--", f).returncode:
            raise SystemExit(f"rifiuto: {f} non è committato o è modificato")
    if hashlib.sha256(DATI.read_bytes()).hexdigest() != IMPRONTA:
        raise SystemExit("rifiuto: impronta dei dati diversa")
    return g("rev-parse", "HEAD").stdout.strip()


def fase2() -> None:
    sha = controlla(); t0 = time.time(); o = PR.Uscita(); pn, SS = carica(); F = M.media_fasi([M.fattori(s) for s in SS])
    rf = PR.rf_giornaliero(); _init(SS, F); Q = _G["Q"] = {n: M.corri(SS, r) for n, r in REGOLE.items()}
    o(f"QUOTAZIONI NUOVE · fase 2 · commit {sha} · punti % l'anno sul capitale, ES = max(blocchi 8 settimane, Newey–West)"); o("")
    prove, sett = [], {}
    a = lambda y, c, f=F: T.alfa(fetta(y, c), f, LB)  # noqa: E731
    for n, r in REGOLE.items():
        q = Q[n]; att = q["attive"]; rfs = 7 * rf.reindex(q["netto"].index) / 365.25
        ser = {k: q[k][att] for k in ("netto", "lordo", "prezzo", "funding")}
        ser["netto, costi doppi"] = M.corri(SS, r, 2.0)["netto"][att]
        ser["netto senza i 3 mesi migliori"] = T.senza_mesi_migliori(ser["netto"])
        contr = sum(pd.Series(np.where(W < 0, W * (np.nan_to_num(S["R"]) - S["FU"]), 0).sum(0), S["serie"]) for W, S in zip(q["W"], SS)) / 7
        top = contr.nlargest(3).index
        tolte = M.media_fasi([pd.Series(np.where(W < 0, W * (np.nan_to_num(S["R"]) - S["FU"]), 0)[:, S["serie"].isin(top)].sum(1), S["lun"]) for W, S in zip(q["W"], SS)])
        ser["netto senza le 3 monete migliori"] = ser["netto"] - tolte.reindex(ser["netto"].index)
        for s, y in ser.items():
            sett[f"{n} {s}"] = y
            for c in CAMP: prove.append(dict(test=n, serie=s, campione=c, **{k: v for k, v in a(y, c).items() if k != "beta"}, beta=a(y, c)["beta"]))
        ecc = ser["netto"] - rfs.reindex(ser["netto"].index); sett[f"{n} netto meno liquidità"] = ecc
        for c in CAMP: prove.append(dict(test=n, serie="netto meno liquidità (media)", campione=c, **T.alfa(fetta(ecc, c), None, LB)))
        sett[f"{n} n"] = q["n"][att]
    prove = pd.DataFrame(prove)
    g = lambda t, s, c, k="alfa": float(prove[(prove.test == t) & (prove.serie == s) & (prove.campione == c)][k].iloc[0])  # noqa: E731
    corr, _ = T.holm({n: g(n, "netto", "tutto", "p") for n in REGOLE})
    for n, r in REGOLE.items():
        q = Q[n]; att = q["attive"]; y = q["netto"][att]
        b0 = intercetta(y, F)
        pl = np.array(in_parallelo([(n, k, "a") for k in range(N_PL)])); p_pl = (1 + (pl >= b0).sum()) / (N_PL + 1)
        vic = {}
        for nome, kw in VICINI.items():
            qv = M.corri(SS, replace(r, **kw)); v = qv["netto"][qv["attive"]]; vic[nome] = [round(a(v, c)["alfa"], 1) for c in CAMP]
        fasi = [round(T.alfa(L.corri(W, S)["netto"][L.attive(W)], M.fattori(S), LB, 200)["alfa"], 1) for W, S in zip(q["W"], SS)]
        eqs, mins = [], []
        for W, S, k in zip(q["W"], SS, range(7)):
            pk = {c: v.set_axis(v.index - pd.Timedelta(days=k)) for c, v in pn.items()}
            e, mn = L.giornaliera(W, S, pk, L.corri(W, S)["costi"]); eqs.append(e.set_axis(e.index + pd.Timedelta(days=k))); mins.append(mn.set_axis(mn.index + pd.Timedelta(days=k)))
        e = pd.concat(eqs, axis=1, sort=True).ffill().mean(axis=1)[y.index[0]:]; e = e / e.iloc[0]
        met = T.metriche(e); sett[f"{n} equity"] = e.reindex(y.index)
        cr = {"1 Holm ≤ 0,05 sull'alfa netta": corr[n] <= .05,
              "2 alfa netta > 0 in S, P e D, con t ≥ 1 in D": all(g(n, "netto", c) > 0 for c in CAMP) and g(n, "netto", "D dal 10/02/2025", "t") >= 1,
              "3 placebo p ≤ 0,05": p_pl <= .05,
              "4 vicini positivi (tutti meno uno) in S e in P": sum(min(v[1], v[2]) > 0 for v in vic.values()) >= len(vic) - 1,
              "5 > 0 senza 3 mesi, senza 3 monete, con costi doppi": all(g(n, s, "tutto") > 0 for s in ("netto senza i 3 mesi migliori", "netto senza le 3 monete migliori", "netto, costi doppi")),
              "6 netto meno liquidità > 0 in P e t ≥ 1,65 su tutto": g(n, "netto meno liquidità (media)", "P 2024–26") > 0 and g(n, "netto meno liquidità (media)", "tutto", "t") >= 1.65,
              "7 calo massimo non oltre −30%": met["dd"] >= -30}
        ok = list(cr.values()); ver = "PASSA" if all(ok) else "informazione sì, strategia no" if all(ok[:5]) else "resta ipotesi" if ok[0] and ok[1] else "respinta (non dimostrata)"
        o(f"{n} · alfa netta {g(n, 'netto', 'tutto'):+.1f} ± {g(n, 'netto', 'tutto', 'es'):.1f}, t {g(n, 'netto', 'tutto', 't'):.2f}, p {g(n, 'netto', 'tutto', 'p'):.4f}, Holm {corr[n]:.4f}, placebo p {p_pl:.4f} (mediana {100 * T.ANNO * np.median(pl):+.1f})")
        o(f"   VERDETTO: {ver}")
        for k, v in cr.items(): o(f"     {'sì ' if v else 'NO '} {k}")
        o(f"   conto 10.000 $: {met} · anni {T.per_anno(e)}")
        o(f"   vicini (tutto, S, P, D): {vic}"); o(f"   alfa netta nelle 7 fasi: {fasi}")
        o(f"   peggior settimana {100 * y.min():+.1f}% ({y.idxmin().date()}) · minimo di giornata prudente, peggiore fra le fasi: {100 * min(float((m / x.shift(1).fillna(1) - 1).min()) for m, x in zip(mins, eqs)):+.1f}%"); o("")
    o(prove.drop(columns=["es_blocchi", "es_nw", "lo90", "hi90"]).round(3).to_string(index=False))
    o(f"\ntempo {time.time() - t0:.0f} s")
    pd.DataFrame(sett).to_csv(HERE / "settimane.csv", float_format="%.6f"); prove.to_csv(HERE / "prove.csv", index=False, float_format="%.4f"); o.salva("risultati.txt")


if __name__ == "__main__":
    PR.Uscita.salva = lambda self, nome: (HERE / nome).write_text("\n".join(self.r) + "\n") and None
    fase2() if sys.argv[1] == "--fase2" else fase1(sys.argv[1])
