"""esame_w32 · STATISTICA (PREREG.md §5–§6). Funzioni pure su array: nessun accesso ai dati."""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

ND = NormalDist()
EULERO = 0.5772156649015329
G365 = 365.25


# ================================================================================================ metriche
def dd(e: np.ndarray) -> float:
    e = np.r_[1.0, np.asarray(e, float)]
    return float((e / np.maximum.accumulate(e) - 1).min())


def rend(e: np.ndarray) -> np.ndarray:
    e = np.r_[1.0, np.asarray(e, float)]
    return e[1:] / e[:-1] - 1


def sharpe(r: np.ndarray, per: float = 365.0) -> float:
    s = np.std(r, ddof=1)
    return float(np.mean(r) / s * math.sqrt(per)) if s > 0 else 0.0


def met(e: np.ndarray) -> dict:
    """Capitale da 10.000 $, CAGR, calo massimo su chiusure giornaliere, CAGR/calo, Sharpe giornaliero annualizzato (tasso 0)."""
    e = np.asarray(e, float)
    y = len(e) / G365
    c, d = e[-1] ** (1 / y) - 1, dd(e)
    return dict(fin=round(e[-1] * 10000), cagr=round(c * 100, 1), dd=round(d * 100, 1), cd=round(c / abs(d), 2) if d < 0 else math.nan,
                sharpe=round(sharpe(rend(e)), 2))


# ================================================================================================ Q1: Sharpe corretto
def max_atteso(N: float, sd: float) -> float:
    """Sharpe massimo atteso dal caso fra N prove senza abilità, con deviazione standard `sd` fra le prove (Bailey–López de Prado)."""
    if N <= 1:
        return 0.0
    return sd * ((1 - EULERO) * ND.inv_cdf(1 - 1 / N) + EULERO * ND.inv_cdf(1 - 1 / (N * math.e)))


def psr(r: np.ndarray, sr0_ann: float, per: float, T_eff: float | None = None) -> float:
    """Probabilità che lo Sharpe vero superi sr0 (annualizzato), con asimmetria e curtosi dei rendimenti di periodo `per` l'anno.
    T_eff = numero di osservazioni indipendenti da usare (predefinito: tutte)."""
    r = np.asarray(r, float)
    T = T_eff or len(r)
    m, s = r.mean(), r.std(ddof=1)
    z = (r - m) / s
    g3, g4 = float((z ** 3).mean()), float((z ** 4).mean())
    sr, s0 = m / s, sr0_ann / math.sqrt(per)
    v = max(1 - g3 * sr + (g4 - 1) / 4 * sr * sr, 1e-9)
    return ND.cdf((sr - s0) * math.sqrt(T - 1) / math.sqrt(v))


def n_effettivo(N: float, rho: float) -> float:
    return rho + (1 - rho) * N


def max_spostamento(X: np.ndarray, K: np.ndarray, r: np.ndarray, fu: np.ndarray, iw: int, passo: int = 7, minimo: int = 420) -> dict:
    """Prova del massimo a spostamento circolare: le esposizioni di TUTTE le configurazioni scorrono insieme (stesso spostamento,
    multipli di una settimana, almeno 60 settimane in avanti e all'indietro) rispetto ai rendimenti di mercato. Le 60 settimane servono
    perché uno spostamento circolare quasi completo ANTICIPA le posizioni: medie a 40–50 settimane calcolate dopo il giorno t
    conoscono i rendimenti di t (sguardo al futuro nel termine di confronto, prova troppo severa: visto sui dati sintetici). Restano uguali esposizione media, durata
    delle posizioni, costi, code del mercato e correlazione fra le configurazioni; sparisce solo il tempismo.
    p = (1 + #{massimo Sharpe spostato ≥ Sharpe di W3.2}) / (1 + spostamenti). Riporta anche il p senza ricerca (solo W3.2)."""
    T = X.shape[1]
    N = np.minimum(X, 0)
    fr = {k: np.fft.rfft(v) for k, v in dict(r=r, fu=fu, r2=r * r, fu2=fu * fu, rfu=r * fu).items()}

    def cor(P, k):                              # somma su t di P(t − s)·serie(t), per ogni spostamento s (via FFT)
        return np.fft.irfft(np.conj(np.fft.rfft(P, axis=1)) * fr[k], n=T, axis=1)
    m = (cor(X, "r") - cor(N, "fu") - K.sum(axis=1)[:, None]) / T
    q = (cor(X * X, "r2") + cor(N * N, "fu2") + (K * K).sum(axis=1)[:, None] - 2 * cor(X * N, "rfu") - 2 * cor(X * K, "r") + 2 * cor(N * K, "fu")) / T
    v = (q - m * m) * T / (T - 1)
    SR = np.where(v > 1e-14, m / np.sqrt(np.maximum(v, 1e-14)), 0.0) * math.sqrt(365)
    oss = SR[:, 0]
    sh = [s for s in range(passo, T, passo) if minimo <= s <= T - minimo]
    mx, solo = SR[:, sh].max(axis=0), SR[iw, sh]
    return dict(oss=float(oss[iw]), p=float((1 + (mx >= oss[iw]).sum()) / (1 + len(sh))), p_solo=float((1 + (solo >= oss[iw]).sum()) / (1 + len(sh))),
                n_sh=len(sh), max_med=float(np.median(mx)), max95=float(np.quantile(mx, 0.95)), solo_med=float(np.median(solo)),
                rango=int((oss > oss[iw]).sum()) + 1, n_conf=X.shape[0], sr_conf=oss, p_mig=float((1 + (mx >= oss.max()).sum()) / (1 + len(sh))))


# ================================================================================================ ricampionamento
def restringi(X: np.ndarray, K: np.ndarray, r: np.ndarray, fu: np.ndarray, iw: int, fam: slice, taglio: int) -> dict:
    """Quanto dello Sharpe di W3.2 sopra la mediana della sua famiglia ci si aspetta che duri. ρ = correlazione fra lo Sharpe delle
    configurazioni della famiglia nelle due metà (prima / dopo il giorno `taglio`); affidabilità sull'intero λ = 2ρ/(1 + ρ), ≥ 0
    (Spearman–Brown); Sharpe atteso = mediana + λ·(W3.2 − mediana). Ritorna anche il taglio da applicare (≥ 0)."""
    R = X * r - np.minimum(X, 0) * fu - K

    def sr(Z):
        sd = Z.std(axis=1, ddof=1)
        return np.where(sd > 0, Z.mean(axis=1) / np.where(sd > 0, sd, 1), 0.0) * math.sqrt(365)
    a, b, t = sr(R[fam][:, :taglio]), sr(R[fam][:, taglio:]), sr(R)
    ro = float(np.corrcoef(a, b)[0, 1])
    lam = max(0.0, 2 * ro / (1 + ro)) if ro > -1 else 0.0
    med = float(np.median(t[fam]))
    return dict(rho_meta=ro, lam=lam, mediana=med, w32=float(t[iw]), atteso=med + lam * (float(t[iw]) - med), taglio=max(0.0, (1 - lam) * (float(t[iw]) - med)))


def pos_stazionario(T: int, H: int, B: int, L: float, rng: np.random.Generator) -> np.ndarray:
    """Indici (B × H) del bootstrap stazionario con blocchi di lunghezza media L giorni, circolare."""
    st = rng.integers(0, T, size=(B, H), dtype=np.int32)
    nuovo = rng.random((B, H)) < 1.0 / L
    nuovo[:, 0] = True
    pos = np.empty((B, H), dtype=np.int32)
    pos[:, 0] = st[:, 0]
    for t in range(1, H):
        pos[:, t] = np.where(nuovo[:, t], st[:, t], (pos[:, t - 1] + 1) % T)
    return pos


def curve(R: np.ndarray) -> np.ndarray:
    return np.cumprod(1 + R, axis=1)


def dd_righe(G: np.ndarray) -> np.ndarray:
    pk = np.maximum(np.maximum.accumulate(G, axis=1), 1.0)
    return (G / pk - 1).min(axis=1)


def sintesi(fin: np.ndarray, ddv: np.ndarray, anni: float) -> dict:
    """Percentili di capitale (da 10.000 $), CAGR e calo massimo; probabilità di perdita e di calo oltre 25/40/50%."""
    q = (5, 10, 25, 50, 75, 90, 95)
    cg = np.maximum(fin, 1e-9) ** (1 / anni) - 1
    o = {f"cap_p{a}": round(float(np.percentile(fin, a)) * 10000) for a in q}
    o |= {f"cagr_p{a}": round(float(np.percentile(cg, a)) * 100, 1) for a in q}
    o |= {f"dd_p{a}": round(float(np.percentile(ddv, a)) * 100, 1) for a in q}
    o |= {"p_perdita": round(float((fin < 1).mean()), 3), "p_dd25": round(float((ddv < -0.25).mean()), 3),
          "p_dd40": round(float((ddv < -0.40).mean()), 3), "p_dd50": round(float((ddv < -0.50).mean()), 3)}
    return o


def boot_blocchi(serie: list, H: int, B: int, L: float, rng: np.random.Generator) -> dict:
    """serie = rendimenti giornalieri appaiati di uno o più conti separati (stesse date): si ricampionano gli stessi giorni per
    tutti e si sommano i conti (capitali uguali, mai ribilanciati)."""
    pos = pos_stazionario(len(serie[0]), H, B, L, rng)
    G = sum(curve(np.asarray(s)[pos]) for s in serie) / len(serie)
    return sintesi(G[:, -1], dd_righe(G), H / G365)


def episodi(r: np.ndarray, trades: list, t0: int, togli: int = 0) -> list:
    """Divide i rendimenti giornalieri in episodi «attesa + operazione» (l'attesa finale senza operazione è un episodio a sé).
    togli = n: le n operazioni con il guadagno maggiore diventano giorni fermi (rendimento 0) della stessa durata."""
    mig = set(np.argsort([-t["pnl"] for t in trades])[:togli].tolist()) if togli else set()
    out, a = [], 0
    for k, t in enumerate(trades):
        b = t["i1"] - t0 + 1
        x = np.asarray(r[a:b], float).copy()
        if k in mig:
            x[:] = 0.0
        out.append(x)
        a = b
    if a < len(r):
        out.append(np.asarray(r[a:], float).copy())
    return out


def boot_episodi(ep: list, H: int, B: int, rng: np.random.Generator) -> dict:
    """Ricampiona le operazioni intere (con la loro attesa e il percorso giornaliero) fino a riempire H giorni."""
    med = np.mean([len(x) for x in ep])
    fin, d = np.empty(B), np.empty(B)
    for b in range(B):
        n, pez = 0, []
        while n < H:
            for k in rng.integers(0, len(ep), max(2, int(H / med) + 1)):
                pez.append(ep[k])
                n += len(ep[k])
                if n >= H:
                    break
        g = np.cumprod(1 + np.concatenate(pez)[:H])
        fin[b], d[b] = g[-1], (g / np.maximum(np.maximum.accumulate(g), 1.0) - 1).min()
    return sintesi(fin, d, H / G365)


def taglia_sharpe(r: np.ndarray, attivo: np.ndarray, taglio_ann: float) -> np.ndarray:
    """Toglie dai giorni in posizione una costante tale che lo Sharpe annualizzato scenda di `taglio_ann`: volatilità, code e
    calendario restano quelli osservati, si abbassa solo la media."""
    r = np.asarray(r, float)
    tot = taglio_ann / math.sqrt(365) * r.std(ddof=1) * len(r)
    x = r.copy()
    x[attivo] -= tot / attivo.sum()
    return x


# ================================================================================================ Q6: parità di calo
def scala_dd(R: np.ndarray, obiettivo: np.ndarray, wmax: float = 3.0, it: int = 14) -> np.ndarray:
    """Quota costante w (0–wmax, ribilanciata ogni giorno, senza costi: a favore del confronto) con cui il calo massimo di w·R è
    uguale a `obiettivo` (negativo), per ogni riga di R."""
    lo, hi = np.zeros(len(R)), np.full(len(R), wmax)
    for _ in range(it):
        w = (lo + hi) / 2
        ok = dd_righe(curve(np.maximum(w[:, None] * R, -0.999))) >= obiettivo
        lo, hi = np.where(ok, w, lo), np.where(ok, hi, w)
    return lo


def confronto_pari_dd(ra: np.ndarray, rb: np.ndarray, B: int, L: float, rng: np.random.Generator, lotto: int = 250) -> dict:
    """Δ = CAGR di a − CAGR di b scalato allo stesso calo massimo di a; p a una coda e IC 95% dal bootstrap stazionario appaiato
    (la quota si ricalcola in ogni ricampionamento). p = (1 + #{Δ* ≤ 0}) / (B + 1)."""
    ra, rb = np.asarray(ra, float), np.asarray(rb, float)
    T, y = len(ra), len(ra) / G365

    def delta(A, Bb):
        Ga = curve(A)
        da = dd_righe(Ga)
        w = scala_dd(Bb, da)
        return Ga[:, -1] ** (1 / y) - curve(np.maximum(w[:, None] * Bb, -0.999))[:, -1] ** (1 / y), w
    oss, w = delta(ra[None, :], rb[None, :])
    d = []
    for a in range(0, B, lotto):
        pos = pos_stazionario(T, T, min(lotto, B - a), L, rng)
        d.append(delta(ra[pos], rb[pos])[0])
    d = np.concatenate(d)
    return dict(delta=float(oss[0]), w=float(w[0]), ic=(float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))),
                p=float((1 + (d <= 0).sum()) / (B + 1)))


def p_mc(vero: float, finti: np.ndarray) -> float:
    return float((1 + (np.asarray(finti) >= vero - 1e-12).sum()) / (1 + len(finti)))


def holm(ps: dict, m: int, a: float = 0.05) -> dict:
    """p corretti di Holm su m prove dichiarate (quelle non eseguite contano 1)."""
    v = dict(ps)
    v.update({f"_manca{i}": 1.0 for i in range(m - len(ps))})
    out, mx = {}, 0.0
    for i, k in enumerate(sorted(v, key=v.get)):
        mx = max(mx, min(1.0, (m - i) * v[k]))
        out[k] = mx
    return {k: dict(p=ps[k], p_holm=out[k], passa=out[k] <= a) for k in ps}
