"""Funzioni comuni del backtest delta volume (eventi, esiti, controlli, bootstrap). Vedi PREREG.md e Deviazioni."""
import os
import zlib
import numpy as np
import pandas as pd

QUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(QUI)
RIS = os.path.join(BASE, "risultati")
SEED = 20261206
SOGLIE = (6, 10, 15)
ORIZZ = (60, 240, 720, 1440)
DISTANZA = 240
NCTRL = 20
B = 2000
COSTO = 2 * (0.00055 + 0.0002)
T_P2 = int(pd.Timestamp("2024-01-01", tz="UTC").value // 10**6)
T_FINE = int(pd.Timestamp("2026-12-06", tz="UTC").value // 10**6)  # esclusivo: P2 finisce il 05/12 compreso


def carica_serie():
    d = dict(np.load(os.path.join(QUI, "_cache", "serie.npz")))
    return d


def esiti(d):
    """r_h e peggior discesa per ogni minuto t (Deviazione 4). Array di lunghezza n, NaN dove manca il futuro."""
    close, low = d["close"], d["low"]
    n = len(close)
    out = {}
    lowS = pd.Series(low)
    for h in ORIZZ:
        r = np.full(n, np.nan)
        w = np.full(n, np.nan)
        m = n - 1 - h  # t valido se t+1+h <= n-1
        r[:m] = np.log(close[1 + h:1 + h + m] / close[1:1 + m])
        rm = lowS.rolling(h).min().to_numpy()  # in j: min low[j-h+1..j]
        w[:m] = np.log(rm[1 + h:1 + h + m] / close[1:1 + m])
        out[h] = (r, w)
    return out


def eventi(z, t_ms, S, verso):
    """Indici degli eventi de-sovrapposti (Deviazione 3). verso=-1 VENDITA (z<=-S), +1 ACQUISTO (z>=S)."""
    zz = np.nan_to_num(z, nan=0.0)
    cand = np.flatnonzero(zz <= -S) if verso < 0 else np.flatnonzero(zz >= S)
    cand = cand[t_ms[cand] < T_FINE]
    tenuti = []
    ultimo = -10**12
    for i in cand:
        if i - ultimo >= DISTANZA:
            tenuti.append(i)
            ultimo = i
    return np.array(tenuti, dtype=np.int64)


def periodo(t_ms):
    return np.where(t_ms < T_P2, "P1", "P2")


class Controlli:
    """Abbinamento dei minuti di controllo (Deviazione 6)."""

    def __init__(self, d):
        t_ms, z, vol24 = d["t_ms"], d["z"], d["vol24"]
        n = len(t_ms)
        ts = pd.to_datetime(t_ms, unit="ms", utc=True)
        self.mese = (ts.year * 12 + ts.month - 1).to_numpy().astype(np.int64)
        self.ora = ts.hour.to_numpy().astype(np.int64)
        valido = np.isfinite(z) & np.isfinite(vol24)
        q = np.full(n, -1, dtype=np.int64)
        df = pd.DataFrame({"m": self.mese[valido], "v": vol24[valido]})
        rk = df.groupby("m")["v"].rank(method="first", pct=True).to_numpy()
        q[valido] = np.floor(rk * 5 - 1e-9).astype(np.int64).clip(0, 4)  # rk in (0, 1]
        self.q = q
        # esclusione ±240 intorno a ogni |z| >= 6 grezzo
        raw = (np.abs(np.nan_to_num(z)) >= 6).astype(np.int64)
        c = np.concatenate([[0], np.cumsum(raw)])
        lo = np.clip(np.arange(n) - DISTANZA, 0, n)
        hi = np.clip(np.arange(n) + DISTANZA + 1, 0, n)
        vicino = (c[hi] - c[lo]) > 0
        pool = valido & ~vicino
        pool[n - 1 - max(ORIZZ):] = False
        pool &= t_ms < T_FINE
        self.pool_idx = np.flatnonzero(pool)
        key = (self.mese[self.pool_idx] * 24 + self.ora[self.pool_idx]) * 5 + q[self.pool_idx]
        o = np.argsort(key, kind="stable")
        self.pool_idx = self.pool_idx[o]
        self.key = key[o]
        self.rng = np.random.default_rng(SEED)
        self.cache = {}
        self.senza_quintile = 0
        self.con_reinserimento = 0
        self.senza_ora = 0

    def _cella(self, mese, ora, q):
        ids = []
        for o in ((ora - 1) % 24, ora, (ora + 1) % 24):
            if q is None:
                for qq in range(5):
                    k = (mese * 24 + o) * 5 + qq
                    a, b = np.searchsorted(self.key, [k, k + 1])
                    ids.append(self.pool_idx[a:b])
            else:
                k = (mese * 24 + o) * 5 + q
                a, b = np.searchsorted(self.key, [k, k + 1])
                ids.append(self.pool_idx[a:b])
        return np.concatenate(ids)

    def prepara(self, tutti_gli_eventi):
        for i in np.unique(tutti_gli_eventi):
            if i in self.cache:
                continue
            cel = self._cella(self.mese[i], self.ora[i], self.q[i])
            if len(cel) == 0:
                self.senza_quintile += 1
                cel = self._cella(self.mese[i], self.ora[i], None)
            if len(cel) == 0:
                self.senza_ora += 1
                a, b = np.searchsorted(self.key, [self.mese[i] * 120, (self.mese[i] + 1) * 120])
                cel = self.pool_idx[a:b]
            if len(cel) >= NCTRL:
                sc = self.rng.choice(cel, NCTRL, replace=False)
            else:
                self.con_reinserimento += 1
                sc = self.rng.choice(cel, NCTRL, replace=True)
            self.cache[i] = np.sort(sc)

    def di(self, ev):
        return np.stack([self.cache[i] for i in ev]) if len(ev) else np.zeros((0, NCTRL), dtype=np.int64)


def _rng(etichetta):
    return np.random.default_rng([SEED, zlib.crc32(etichetta.encode())])


def boot_media(giorni, val, etichetta):
    """Media di val con IC95 e p bilaterale, bootstrap a blocchi per giorno (Deviazione 7)."""
    m = np.isfinite(val)
    giorni, val = giorni[m], val[m]
    if len(val) < 2:
        return dict(stima=float(np.mean(val)) if len(val) else np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    ug, inv = np.unique(giorni, return_inverse=True)
    D = len(ug)
    s = np.bincount(inv, weights=val, minlength=D)
    c = np.bincount(inv, minlength=D).astype(float)
    Wm = _rng(etichetta).multinomial(D, np.full(D, 1.0 / D), size=B).astype(float)
    st = (Wm @ s) / (Wm @ c)
    return _riassunto(float(val.mean()), st)


def boot_diff(giorni_a, va, giorni_b, vb, etichetta):
    """media(A) − media(B), ricampionando i giorni (unione dei giorni dei due gruppi)."""
    ma, mb = np.isfinite(va), np.isfinite(vb)
    giorni_a, va, giorni_b, vb = giorni_a[ma], va[ma], giorni_b[mb], vb[mb]
    if len(va) < 2 or len(vb) < 2:
        return dict(stima=np.nan, lo=np.nan, hi=np.nan, p=np.nan)
    ug = np.unique(np.concatenate([giorni_a, giorni_b]))
    D = len(ug)
    ia = np.searchsorted(ug, giorni_a)
    ib = np.searchsorted(ug, giorni_b)
    sa = np.bincount(ia, weights=va, minlength=D)
    ca = np.bincount(ia, minlength=D).astype(float)
    sb = np.bincount(ib, weights=vb, minlength=D)
    cb = np.bincount(ib, minlength=D).astype(float)
    Wm = _rng(etichetta).multinomial(D, np.full(D, 1.0 / D), size=B).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        st = (Wm @ sa) / (Wm @ ca) - (Wm @ sb) / (Wm @ cb)
    return _riassunto(float(va.mean() - vb.mean()), st)


def _riassunto(stima, st):
    st = st[np.isfinite(st)]
    k = min((st <= 0).sum(), (st >= 0).sum())
    p = min(1.0, (2 * k + 1) / (len(st) + 1))
    return dict(stima=stima, lo=float(np.percentile(st, 2.5)), hi=float(np.percentile(st, 97.5)), p=float(p))


def holm(pvals, alpha=0.05):
    p = np.asarray(pvals, float)
    o = np.argsort(p)
    m = len(p)
    rif = np.zeros(m, bool)
    for r, i in enumerate(o):
        if p[i] <= alpha / (m - r):
            rif[i] = True
        else:
            break
    padj = np.zeros(m)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i]))
        padj[i] = run
    return rif, padj
