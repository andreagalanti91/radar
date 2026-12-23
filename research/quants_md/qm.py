"""quants.md · funzioni pure: spread, freno sul calo, Hurst, termometro del ciclo, spurgo e recupero, Sharpe corretto, PBO. Regole nel PREREG."""
import itertools, sys
from pathlib import Path
from statistics import NormalDist
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1]), str(H.parent / "w32_unita"), str(H.parent / "opzioni_studio")]
import wu as U  # noqa: E402
import superficie as S  # noqa: E402
ND, G = NormalDist(), .5772156649


def m(e, a=None, b=None):
    """Rendimento l'anno, calo massimo e rapporto di una curva giornaliera, anche su un pezzo."""
    z = e[:b] if b else e; k = z[z.index < pd.Timestamp(a)].iloc[-1] if a else 1.; z = z[a:] / k if a else z; v = np.r_[1., z.to_numpy(float)]
    c = v[-1] ** (365.25 / len(z)) - 1; d = (v / np.maximum.accumulate(v) - 1).min(); return dict(fin=1e4 * v[-1], anno=100 * c, calo=100 * d, rc=c / -d if d else np.nan)


def rend(e): return e / e.shift(1).fillna(1.) - 1


def pari_calo(e, calo):
    """Rendimento annuo della curva portata (con una quota fissa, anche sopra 1) allo stesso calo massimo."""
    r = rend(e); a, b = 0., 3.
    for _ in range(50): k = (a + b) / 2; a, b = (k, b) if m((1 + k * r).cumprod())["calo"] > calo else (a, k)
    return a, m((1 + a * r).cumprod())["anno"]


# ---- A
def z_n(n): return (1 - G) * ND.inv_cdf(1 - 1 / n) + G * ND.inv_cdf(1 - 1 / (n * np.e))


def sharpe_corretto(r, n, var=None):
    r = np.asarray(r, float); T = len(r); s = r.mean() / r.std(ddof=1); q = (r - r.mean()) / r.std(); se = np.sqrt((1 - (q ** 3).mean() * s + ((q ** 4).mean() - 1) / 4 * s * s) / (T - 1))
    return ND.cdf((s - np.sqrt(var or 1 / (T - 1)) * z_n(n)) / se)


def pbo(R, blocchi=16):
    """Probabilità che la variante migliore in metà dei blocchi stia sotto la mediana nell'altra metà (Bailey e altri, CSCV). R: giorni × varianti."""
    R = np.asarray(R, float); R = R[: len(R) // blocchi * blocchi].reshape(blocchi, -1, R.shape[1]); s1, s2, n = R.sum(1), (R ** 2).sum(1), R.shape[1]; w = []
    for c in itertools.combinations(range(blocchi), blocchi // 2):
        i = np.zeros(blocchi, bool); i[list(c)] = True; f = lambda k: s1[k].sum(0) / np.sqrt(np.maximum(s2[k].sum(0) - s1[k].sum(0) ** 2 / (n * k.sum()), 1e-18))  # noqa: E731
        a, b = f(i), f(~i); w.append((b < b[a.argmax()]).sum() + .5 * ((b == b[a.argmax()]).sum() - 1))
    return float(np.mean(np.array(w) / (R.shape[2] - 1) < .5))


# ---- B1
def delta(tipo, s, k, t, v):
    d = ND.cdf((np.log(s / k) + v * v * t / 2) / (v * np.sqrt(t))); return d if tipo == "C" else d - 1


def gamba_venduta(o, s, bersaglio=.30):
    """Esercizio fuori dal prezzo con |delta| più vicino al bersaglio, IV della superficie del giorno d'ingresso."""
    g, sc = o["entra"].date(), o["scad"].date(); passo = 500 if s < 2e4 else 1000; t = (o["scad"] - o["entra"]).days / 365; best = None
    for j in range(1, 80):
        k = (np.floor(o["k"] / passo) + j) * passo if o["tipo"] == "C" else (np.ceil(o["k"] / passo) - j) * passo
        if k <= 0: break
        v, q = S.iv(g, sc, k, o["tipo"], F=s)
        if not np.isfinite(v): continue
        x = abs(abs(delta(o["tipo"], s, k, t, v)) - bersaglio)
        if best is None or x < best[0]: best = (x, k, v, q)
    return best


def spread(o, s0, s1, premio0, bersaglio=.30):
    """Moltiplicatore netto dello spread. premio0: premio vero della gamba comprata (USD per 1 BTC, senza costi); s0/s1: prezzo a ingresso e uscita."""
    x, k2, v2, q = gamba_venduta(o, s0, bersaglio); t = (o["scad"] - o["entra"]).days / 365; p2 = U.bs(o["tipo"], s0, k2, t, v2); paga = premio0 * 1.03 + .0003 * s0 - (p2 * .97 - .0003 * s0)
    if o["fine"] >= o["scad"]:
        i1, i2 = U.bs(o["tipo"], s1, o["k"], 0, 1), U.bs(o["tipo"], s1, k2, 0, 1); inc = i1 - i2 - .0002 * s1 * ((i1 > 0) + (i2 > 0))
    else:
        r = (o["scad"] - o["fine"]).days / 365; a, b = (S.iv(o["fine"].date(), o["scad"].date(), k, o["tipo"], F=s1)[0] for k in (o["k"], k2)); a, b = a if np.isfinite(a) else o["iv"], b if np.isfinite(b) else v2
        inc = U.bs(o["tipo"], s1, o["k"], r, a) * .97 - U.bs(o["tipo"], s1, k2, r, b) * 1.03 - .0006 * s1
    return dict(k2=k2, v2=v2, q=q, mult=max(inc, 0) / paga, costo=paga)


# ---- B2
def freno(gambe, ingressi, soglie=(.04, .08, .12), stop=True, forza=None):
    """gambe: {nome: curva del suo conto (1 all'inizio)}, metà del capitale a testa. L'importo si fissa a ogni ingresso secondo il calo del conto totale il giorno prima."""
    ix = next(iter(gambe.values())).index; r = {a: rend(e).to_numpy() for a, e in gambe.items()}; din = {a: set(pd.to_datetime(ingressi[a])) for a in gambe}; v = {a: 1 / len(gambe) for a in gambe}; att = dict.fromkeys(gambe, 0.); T = np.ones(len(ix)); mx = 1.; tot = 1.; molt = []; oltre = None
    for i, g in enumerate(ix):
        dd = 1 - tot / mx
        if dd > soglie[2]: oltre = i if oltre is None else oltre
        else: oltre = None
        for a in gambe:
            if g in din[a]:
                k = 1. if dd <= soglie[0] else .5 if dd <= soglie[1] else .25
                if stop and oltre is not None and i - oltre < 5: k = 0.
                if forza is not None: k = forza[len(molt)]
                molt.append(k); att[a] = v[a] * k; v[a] -= att[a]
            att[a] *= 1 + r[a][i]
        tot = sum(v.values()) + sum(att.values()); mx = max(mx, tot); T[i] = tot
        for a in gambe:                                                       # alla vigilia di un nuovo ingresso tutto torna liquido
            if i + 1 < len(ix) and ix[i + 1] in din[a]: v[a] += att[a]; att[a] = 0.
    return pd.Series(T, ix), molt


# ---- B3
def hurst(c, n=365):
    """Esponente di Hurst mobile dagli scarti dei log-prezzi a 2–20 giorni; il valore del giorno usa solo il giorno prima e i precedenti."""
    l = np.log(c); q = np.arange(2, 21); X = np.log(q) - np.log(q).mean(); y = np.column_stack([np.log((l - l.shift(int(k))).rolling(n).std()) for k in q]); return pd.Series((y * X).sum(1) / (X ** 2).sum(), c.index).shift(1)


# ---- B4
def calore(px, mvrv, emesso, n=1461):
    """0–100: media dei percentili a 4 anni di MVRV, Mayer, prezzo su media 200 settimane, Puell. Spostato di un giorno."""
    x = pd.DataFrame(dict(mvrv=mvrv, mayer=px / px.rolling(200).mean(), w200=px / px.rolling(1400).mean(), puell=emesso / emesso.rolling(365).mean())); return 100 * x.rolling(n, min_periods=730).rank(pct=True).mean(axis=1, skipna=False).shift(1)


def scala(rw, lato, k, costo=.002, expo=1.):
    """Rendimenti della moneta con importo k (0–1) deciso il giorno prima, solo sui giorni long; costo su ogni cambio mentre la posizione è aperta."""
    k = k.reindex(rw.index).ffill().fillna(1.).where(lato > 0, 1.); cambi = (k - k.shift(1).fillna(1.)).abs().where((lato > 0) & (lato.shift(1) > 0), 0.); return rw * k - costo * expo * cambi


# ---- B5
def spurghi(d, soglia=.08, ore=72, attesa=24, salta=True):
    """d: orario con open, high, low, close, oi. Restituisce ingresso (posizione), stop %, uscita e rendimento netto 0,3%."""
    o, h, l, c, oi = (d[x].to_numpy(float) for x in ("open", "high", "low", "close", "oi")); n = len(d); out = []; i = 30
    while i < n - 2:
        w = next((k for k in (1, 2, 3, 4) if oi[i] / oi[i - k] - 1 <= -soglia and c[i] < c[i - k]), None)
        if w is None: i += 1; continue
        sup = l[i - w - 23:i - w + 1].min(); mn = l[i - w + 1:i + 1].min()
        if mn >= sup: i += 1; continue
        j = i
        while j < min(i + attesa, n - 2) and c[j] <= sup: j += 1; mn = min(mn, l[j])
        if c[j] <= sup: i += 1; continue
        e = j + 1; st = max(mn, o[e] * .9); r, u = esito(o, l, c, e, st, ore); out.append((e, st / o[e] - 1, u, r)); i = (u if salta else i) + 1
    return out


def esito(o, l, c, e, st, ore, costo=.003):
    f = min(e + ore, len(c)) - 1
    for u in range(e, f + 1):
        if l[u] <= st: return min(st, o[u]) / o[e] - 1 - costo, u
    return c[f] / o[e] - 1 - costo, f
