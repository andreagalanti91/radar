"""momentum_macro · W3.2: riproduzione al centesimo, poi M12–M14 (filtro macro all'ingresso). → p_w32.csv, conti_w32.csv.gz
Uso: python mm_w32.py verifica | prove"""
from __future__ import annotations

import inspect
import sys

import numpy as np
import pandas as pd

import mm_dati as M

sys.path[:0] = [str(M.ROOT), str(M.ROOT / "research" / "esame_w32")]
import es_dati as ED  # noqa: E402
import es_motore as EM  # noqa: E402
import es_stat as ES  # noqa: E402

W = ED.W
SEME, B, BLOCCO, INIZIO = 20270102, 4000, 91.0, "2018-01-01"

# stessa corsa di es_motore con una quota per domenica di decisione (1 = W3.2): una sola riga cambiata
_src = inspect.getsource(EM.corsa)
_riga = "lt = min(1.0, (rl if side > 0 else rs) / (k * at / cl))"
assert _src.count(_riga) == 1
_ns = dict(EM.__dict__)
exec(compile(_src.replace("def corsa(cx: dict,", "def corsa_q(quota, cx: dict,").replace(_riga, _riga + " * quota[j]"), "corsa_q", "exec"), _ns)
corsa_q = _ns["corsa_q"]


def contrario(s: np.ndarray, lato: int, soglia: float = 0.0) -> np.ndarray:
    """Punteggio contrario al verso: < −soglia per un long, > soglia per uno short. NaN = non contrario."""
    return np.nan_to_num(-lato * s, nan=-9.0) > soglia + 1e-12


def alla_domenica(s: pd.Series, dom: pd.DatetimeIndex) -> np.ndarray:
    """Ultimo punteggio di fine mese noto la domenica (fine mese compresa: l'ingresso è il giorno dopo)."""
    return s.dropna().reindex(dom, method="ffill").to_numpy(float)


def variante(cx: dict, s: pd.Series | None, nome: str) -> dict:
    cd = EM.condizioni(cx)
    lo, sh, dl, ds = EM.segnali(cd, cx["flow"], cx["flow"])
    q = np.ones(len(lo))
    if nome != "W3.2":
        x = alla_domenica(s, cx["idx"][cx["dj"]])
        so = 0.5 if nome == "M14" else 0.0
        cl, cs = contrario(x, 1, so), contrario(x, -1, so)
        if nome == "M12":
            q = np.where(lo & cl | (sh & ~lo) & cs, 0.5, 1.0)
        else:
            lo, sh = lo & ~cl, sh & ~cs
    return corsa_q(q.tolist(), cx, cd, (lo, sh, dl, ds))


def cagr_pari(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(CAGR di a − CAGR di b portata allo stesso calo, quota) per riga. Come es_stat.confronto_pari_dd ma con 45 passi di bisezione
    invece di 14: con 14 due conti identici danno un vantaggio finto di ~0,00003 e quindi un p falsamente piccolo (DEVIAZIONI n. 20)."""
    y = a.shape[1] / ES.G365
    Ga = ES.curve(a)
    q = ES.scala_dd(b, ES.dd_righe(Ga), it=45)
    return Ga[:, -1] ** (1 / y) - ES.curve(np.maximum(q[:, None] * b, -0.999))[:, -1] ** (1 / y), q


def confronto(a: np.ndarray, b: np.ndarray, n: int = B, lotto: int = 250) -> dict:
    """p = (1 + quante differenze ricampionate ≤ 0) / (n + 1); i pareggi (entro 1e-9) contano come non migliori."""
    rng = np.random.default_rng(SEME)
    oss, w = cagr_pari(a[None, :], b[None, :])
    d = []
    for i in range(0, n, lotto):
        pos = ES.pos_stazionario(len(a), len(a), min(lotto, n - i), BLOCCO, rng)
        d.append(cagr_pari(a[pos], b[pos])[0])
    d = np.concatenate(d)
    return dict(delta=float(oss[0]), w=float(w[0]), ic=tuple(np.quantile(d, [0.025, 0.975])), p=float((1 + (d <= 1e-9).sum()) / (n + 1)))


def verifica() -> None:
    for n, f in (("congelato al 24/11/2026", ED.principali()["BTC18"]), ("di oggi", M.btc_frame())):
        r = W.simulate(f, INIZIO)["equity"].to_numpy(float)
        cx = EM.contesto(f, INIZIO)
        e = variante(cx, None, "W3.2")["eq"]
        assert len(r) == len(e)
        print(f"frame {n}: radar.weekly {r[-1]:.2f} $ · motore {10000 * e[-1]:.2f} $ · scarto massimo {np.abs(r - 10000 * e).max():.1e} $"
              f" · riferimento {ED.RIF['BTC18']} $ (solo il congelato)")


def prove() -> None:
    s = pd.read_csv(M.HERE / "punteggio.csv", index_col=0, parse_dates=True)["punteggio"]
    S = pd.read_csv(M.HERE / "voci_segni.csv", index_col=0, parse_dates=True)
    cx = EM.contesto(M.btc_frame(), INIZIO)
    gg = cx["idx"][cx["t0"]:]
    base = variante(cx, None, "W3.2")
    conti, o, op = {"W3.2": base["eq"]}, [], []
    meta = len(gg) // 2
    rb = ES.rend(base["eq"])

    def delta(a, b):
        return float(cagr_pari(a[None, :], b[None, :])[0][0])
    for v in ("W3.2", "M12", "M13", "M14"):
        r = base if v == "W3.2" else variante(cx, s, v)
        for t in r["trades"]:
            e = cx["idx"][t["i0"]]
            op.append(dict(conto=v, entrata=e.date(), uscita=cx["idx"][t["i1"]].date(), lato=t["side"], quota=t["expo"], motivo=t["reason"], pnl=t["pnl"],
                           punteggio=alla_domenica(s, pd.DatetimeIndex([e - pd.Timedelta(days=1)]))[0]))
        if v == "W3.2":
            continue
        conti[v] = r["eq"]
        ra = ES.rend(r["eq"])
        q = dict(prova=v, **ES.met(r["eq"]))
        c = confronto(ra, rb)
        q |= dict(delta=c["delta"], w=c["w"], ic_b=c["ic"][0], ic_a=c["ic"][1], p=c["p"], meta1=delta(ra[:meta], rb[:meta]), meta2=delta(ra[meta:], rb[meta:]))
        for x in M.VOCI:
            q[f"senza_{x}"] = delta(ES.rend(variante(cx, M.punteggio(S, (x,)), v)["eq"]), rb)
        o.append(q)
    pd.DataFrame(o).to_csv(M.HERE / "p_w32.csv", index=False, float_format="%.5f")
    pd.DataFrame(conti, index=gg).to_csv(M.HERE / "conti_w32.csv.gz", float_format="%.8f")
    pd.DataFrame(op).to_csv(M.HERE / "operazioni_w32.csv", index=False, float_format="%.5f")


if __name__ == "__main__":
    {"verifica": verifica, "prove": prove}[sys.argv[1]]()
