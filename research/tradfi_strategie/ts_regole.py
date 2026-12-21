"""TradFi strategie · REGOLE (PREREG.md §4). Ogni regola usa solo dati fino al giorno della decisione e restituisce i pesi
obiettivo alle date di decisione (ts_motore.simula esegue alla quotazione successiva). Funzioni pure, nessun accesso ai dati.

Serie: chiusure giornaliere (pd.Series) sul calendario dell'asset. `rf_idx`: indice della liquidità (ts_motore.indice_rf).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# chiusure non programmate della borsa di New York (non note in anticipo: non sono «festivi» per F5)
CHIUSURE_NON_PROGRAMMATE = pd.DatetimeIndex([
    "1977-07-14", "1985-09-27", "1994-04-27", "2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2004-06-11",
    "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09"])


# ================================================================================================ calendari
def fine_mese(cal: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Ultima seduta di ogni mese (il calendario di borsa è noto in anticipo). L'ultima riga dei dati conta solo se è l'ultimo
    giorno lavorativo del suo mese."""
    cal = pd.DatetimeIndex(cal).sort_values()
    m = cal.to_period("M")
    ok = np.r_[m[1:] != m[:-1], False]
    last = cal[-1]
    if last == (last + pd.offsets.BMonthEnd(0)):
        ok[-1] = True
    return cal[ok]


def fine_settimana(cal: pd.DatetimeIndex, sett: str = "W-FRI") -> pd.DatetimeIndex:
    """Ultima seduta di ogni settimana W-FRI (come tf_engine.simulate: anche l'ultima settimana dei dati)."""
    s = pd.Series(cal, index=cal).resample(sett).last().dropna()
    return pd.DatetimeIndex(s.values)


def _mensili(c: pd.Series) -> pd.Series:
    c = c.dropna()
    return c.reindex(fine_mese(c.index))


def _rf_tra(rf_idx: pd.Series, date: pd.DatetimeIndex) -> pd.Series:
    return rf_idx.reindex(rf_idx.index.union(date)).ffill().reindex(date)


# ================================================================================================ confronti
def t40(c: pd.Series, sma: int = 40, sett: str = "W-FRI") -> pd.Series:
    """T40: long 1x se la chiusura settimanale è sopra la SMA a 40 settimane, altrimenti fuori (= tf_engine regola "sma")."""
    c = c.dropna()
    w = c.resample(sett).last()
    w = w[w.notna()]
    lng = (w > w.rolling(sma).mean()).astype(float)
    lab = pd.Series(c.index, index=c.index).resample(sett).last().dropna()
    giorno = pd.DatetimeIndex(lab.reindex(lng.index).values)
    out = pd.Series(lng.to_numpy(), index=giorno)
    return out[out.index.notna()]


# ================================================================================================ F1 tendenza
def segnale_mensile(c: pd.Series, rf_idx: pd.Series | None, orizzonti=(1, 3, 12), tipo: str = "mh",
                    dividendo: float = 0.0) -> pd.Series:
    """Segnale a fine mese in [-1, 1]. tipo "mh": media dei segni dei rendimenti a 1/3/12 mesi (o gli orizzonti dati);
    "sma10": segno di (chiusura − media delle ultime 10 chiusure mensili). Con rf_idx (azioni e indici) il rendimento è in
    eccesso sulla liquidità e include il dividendo dichiarato delle serie di solo prezzo."""
    m = _mensili(c)
    if tipo == "sma10":
        return np.sign(m - m.rolling(10).mean())
    segni = []
    for h in orizzonti:
        r = m / m.shift(h) - 1
        if rf_idx is not None:
            i = _rf_tra(rf_idx, m.index)
            r = r + dividendo * h / 12.0 - (i / i.shift(h) - 1)
        segni.append(np.sign(r))
    s = pd.concat(segni, axis=1)
    return s.mean(axis=1, skipna=False)


def f1(c: pd.Series, rf_idx, ls: bool, orizzonti=(1, 3, 12), tipo="mh", dividendo=0.0) -> pd.Series:
    s = segnale_mensile(c, rf_idx, orizzonti, tipo, dividendo).fillna(0.0)
    return s if ls else s.clip(lower=0.0)


def vol_realizzata(c: pd.Series, n: int) -> pd.Series:
    """Deviazione standard annualizzata dei rendimenti logaritmici delle ultime n quotazioni (fino alla decisione inclusa)."""
    r = np.log(c.dropna()).diff()
    return r.rolling(n).std() * np.sqrt(252)


def f1_vt(serie: dict, rf_idx, finanziati: set, n_vol: int = 60, tetto: float = 2.0, vol_obiettivo: float = 0.10,
          orizzonti=(1, 3, 12), tipo="mh", dividendi: dict | None = None) -> dict:
    """F1-VT multi-classe: peso_i = segno MH_i × min(tetto, 10%/σ_i) / N, ribilancio mensile (fine mese di ogni asset)."""
    dividendi = dividendi or {}
    N = len(serie)
    out = {}
    for a, c in serie.items():
        s = segnale_mensile(c, rf_idx if a in finanziati else None, orizzonti, tipo, dividendi.get(a, 0.0))
        sig = vol_realizzata(c, n_vol).reindex(s.index)
        w = s * np.minimum(tetto, vol_obiettivo / sig) / N
        out[a] = w.fillna(0.0)
    return out


# ================================================================================================ F2 rotazione settoriale
def f2(settori: pd.DataFrame, mercato: pd.Series | None, lookback: int = 12, top: int = 3, filtro: bool = False
       ) -> pd.DataFrame:
    """Fine mese: i `top` settori con il rendimento totale a `lookback` mesi più alto, pesi uguali (ribilancio mensile).
    Con filtro: tutto in liquidità se il mercato (rendimento totale) è sotto la media delle ultime 10 chiusure mensili."""
    em = fine_mese(settori.dropna(how="all").index)
    m = settori.reindex(em)
    mom = m / m.shift(lookback) - 1
    ok = mom.notna().all(axis=1)
    if filtro:
        mk = mercato.reindex(em)
        ok_m = (mk > mk.rolling(10).mean())
    W = pd.DataFrame(0.0, index=em, columns=settori.columns)
    nomi = list(settori.columns)
    for d in em[ok.to_numpy()]:
        if filtro and not bool(ok_m.get(d, False)):
            continue
        v = mom.loc[d]
        sel = sorted(nomi, key=lambda x: (-v[x], nomi.index(x)))[:top]
        W.loc[d, sel] = 1.0 / top
    return W


# ================================================================================================ F3 controllo della volatilità
def f3(c: pd.Series, n_vol: int = 20, tetto: float = 1.5, vol_obiettivo: float = 0.15, sett: str = "W-FRI") -> pd.Series:
    """Settimanale: esposizione = min(tetto, obiettivo/σ realizzata a n_vol sedute)."""
    c = c.dropna()
    sig = vol_realizzata(c, n_vol)
    d = fine_settimana(c.index, sett)
    return np.minimum(tetto, vol_obiettivo / sig.reindex(d)).fillna(0.0)


def f3_f1(c: pd.Series, rf_idx, n_vol=20, tetto=1.5, vol_obiettivo=0.15, orizzonti=(1, 3, 12), tipo="mh",
          dividendo=0.0) -> tuple[pd.Series, pd.Series]:
    """F3 × F1: esposizione di F3 moltiplicata per il segnale long-flat di F1 dell'ultimo fine mese (≤ decisione).
    Ritorna (pesi, componente F1 alle stesse date) per il placebo che sposta solo la componente di volatilità."""
    v = f3(c, n_vol, tetto, vol_obiettivo)
    s = f1(c, rf_idx, ls=False, orizzonti=orizzonti, tipo=tipo, dividendo=dividendo)
    s = s.reindex(s.index.union(v.index)).ffill().reindex(v.index).fillna(0.0)
    return v * s, s


# ================================================================================================ F4 ritorno alla media di breve
def rsi(c: pd.Series, n: int = 2) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn
    return 100 - 100 / (1 + rs)


def f4(c: pd.Series, tipo: str = "rsi2", soglia: float = 10.0, cali: int = 3, uscita: str = "sma5") -> pd.Series:
    """Solo long, decisione alla chiusura, esecuzione alla chiusura della seduta successiva. Ingresso: chiusura sopra la SMA 200
    e RSI(2) < soglia (tipo "rsi2") oppure `cali` chiusure consecutive in calo (tipo "cali"). Uscita: chiusura sopra la SMA 5
    ("sma5"), RSI(2) > 70 ("rsi70") o prima chiusura in rialzo ("rialzo"). Pesi emessi solo ai cambi (1 = dentro, 0 = fuori)."""
    c = c.dropna()
    x = c.to_numpy(float)
    s200 = c.rolling(200).mean().to_numpy()
    s5 = c.rolling(5).mean().to_numpy()
    r2 = rsi(c, 2).to_numpy()
    giu = np.r_[False, x[1:] < x[:-1]]
    run = np.zeros(len(x), int)
    for i in range(1, len(x)):
        run[i] = run[i - 1] + 1 if giu[i] else 0
    dentro = False
    out = {}
    for i in range(len(x)):
        if not dentro:
            if not (s200[i] == s200[i]) or x[i] <= s200[i]:
                continue
            ent = (r2[i] < soglia) if tipo == "rsi2" else (run[i] >= cali)
            if ent:
                dentro = True
                out[c.index[i]] = 1.0
        else:
            if uscita == "sma5":
                esc = x[i] > s5[i]
            elif uscita == "rsi70":
                esc = r2[i] > 70
            else:
                esc = i > 0 and x[i] > x[i - 1]
            if esc:
                dentro = False
                out[c.index[i]] = 0.0
    return pd.Series(out, dtype=float)


# ================================================================================================ F5 stagionalità
def festivi(cal: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Giorni feriali senza seduta fra due sedute, tolte le chiusure non programmate."""
    cal = pd.DatetimeIndex(cal).sort_values()
    tutti = pd.bdate_range(cal[0], cal[-1])
    f = tutti.difference(cal)
    return f.difference(CHIUSURE_NON_PROGRAMMATE)


def _finestre_a_pesi(cal: pd.DatetimeIndex, tenute: np.ndarray) -> pd.Series:
    """tenute[k] = True se il rendimento della seduta k (dalla chiusura k−1 alla chiusura k) è tenuto. Ritorna i pesi alle date
    di decisione: ingresso deciso alla seduta s−2 (esecuzione alla chiusura s−1), uscita decisa alla seduta e−1 (esecuzione
    alla chiusura e). Decisioni di solo calendario (note in anticipo)."""
    out = {}
    n = len(tenute)
    k = 0
    while k < n:
        if tenute[k]:
            s = k
            while k + 1 < n and tenute[k + 1]:
                k += 1
            e = k
            if s - 2 >= 0:
                out[cal[s - 2]] = 1.0
                out[cal[e - 1]] = 0.0
        k += 1
    return pd.Series(out, dtype=float).sort_index()


def f5_tom(c: pd.Series, a: int = -1, b: int = 3) -> pd.Series:
    """Fine/inizio mese: tiene i rendimenti dalle sedute a..b (−1 = ultima seduta del mese, +1 = prima del mese dopo)."""
    cal = c.dropna().index
    n = len(cal)
    pos = cal.get_indexer(fine_mese(cal))
    ten = np.zeros(n, bool)
    for m in pos:
        s, e = m + a + 1, m + b
        if e < n:
            ten[max(s, 0):e + 1] = True
    return _finestre_a_pesi(cal, ten)


def f5_prefestivi(c: pd.Series, a: int = -1, b: int = -1) -> pd.Series:
    """Pre-festivi: tiene i rendimenti dalle sedute a..b rispetto all'ultima seduta prima di un festivo programmato
    (−1 = la seduta prefestiva, −2 = quella prima, +1 = la prima dopo il festivo)."""
    cal = c.dropna().index
    n = len(cal)
    fe = festivi(cal)
    pre = np.unique(cal.searchsorted(fe) - 1)
    pre = pre[pre >= 0]
    ten = np.zeros(n, bool)
    def riga(p, o):
        return p + o + 1 if o < 0 else p + o

    for p in pre:
        s, e = riga(p, a), riga(p, b)
        if e < n:
            ten[max(s, 0):e + 1] = True
    return _finestre_a_pesi(cal, ten)


# ================================================================================================ F6 eventi d'indice
def eventi_sp500(costituenti: pd.DataFrame, dal: str = "2000-01-01") -> pd.DataFrame:
    """Ingressi e uscite dall'S&P 500 punto nel tempo (fja05680/sp500): data = primo giorno della nuova composizione."""
    c = costituenti.copy()
    c["date"] = pd.to_datetime(c["date"])
    c = c.sort_values("date")
    sets = [set(str(t).split(",")) for t in c["tickers"]]
    righe = []
    for i in range(1, len(c)):
        d = c["date"].iloc[i]
        if d < pd.Timestamp(dal):
            continue
        for t in sorted(sets[i] - sets[i - 1]):
            righe.append(dict(data=d, ticker=t, tipo="ingresso"))
        for t in sorted(sets[i - 1] - sets[i]):
            righe.append(dict(data=d, ticker=t, tipo="uscita"))
    return pd.DataFrame(righe)


def filtra_eventi(ev: pd.DataFrame, azioni: dict, cal: pd.DatetimeIndex) -> pd.DataFrame:
    """Esclusioni fissate (PREREG §4 F6): (a) cambi di nome: nella stessa data un'uscita e un ingresso con chiusure della seduta
    precedente entro lo 0,5%; (b) ingressi senza almeno 20 sedute di prezzi prima della data (scorpori, nuove quotazioni);
    (c) titoli senza prezzi. Un titolo che smette di quotare durante la tenuta resta valutato all'ultimo prezzo (l'ordine di
    uscita non trova una quotazione); un'uscita senza quotazioni dopo la data non apre nulla (nessuno sguardo al futuro)."""
    ev = ev.copy()
    ev["escluso"] = ""

    def prima(t, d):
        s = azioni.get(t)
        if s is None:
            return None
        s = s.dropna()
        s = s[s.index < d]
        return s

    for d, g in ev.groupby("data"):
        ing = g[g.tipo == "ingresso"]
        usc = g[g.tipo == "uscita"]
        for i, r in ing.iterrows():
            si = prima(r.ticker, d)
            for j, q in usc.iterrows():
                sq = prima(q.ticker, d)
                if si is not None and sq is not None and len(si) and len(sq) and si.index[-1] == sq.index[-1]:
                    if abs(si.iloc[-1] / sq.iloc[-1] - 1) <= 0.005:
                        ev.loc[[i, j], "escluso"] = "cambio di nome"
    for i, r in ev.iterrows():
        if ev.at[i, "escluso"]:
            continue
        s = azioni.get(r.ticker)
        if s is None or not len(s.dropna()):
            ev.at[i, "escluso"] = "senza prezzi"
            continue
        s = s.dropna()
        if r.tipo == "ingresso" and (s.index < r.data).sum() < 20:
            ev.at[i, "escluso"] = "storia < 20 sedute"
    return ev


def f6(ev: pd.DataFrame, azioni: dict, cal: pd.DatetimeIndex, tipo: str, tenuta: int = 20, ritardo: int = 0,
       quota: float = 0.10, max_aperti: int = 10) -> tuple[pd.DataFrame, list]:
    """F6 coperto: per ogni evento valido di `tipo` (uscita → long del titolo; ingresso → short del titolo) decisione alla
    chiusura della data dell'evento + `ritardo` sedute (esecuzione alla seduta dopo), quota 10% dell'equity, uscita decisa dopo
    `tenuta` sedute; copertura opposta sull'S&P 500 ("SPX") di pari quota. Al più 10 eventi aperti (finestre previste; i
    successivi si saltano, in ordine di data e ticker). Ritorna (pesi per colonna evento + SPX, elenco degli eventi usati)."""
    verso = 1.0 if tipo == "uscita" else -1.0
    e = ev[(ev.tipo == tipo) & (ev.escluso == "")].sort_values(["data", "ticker"])
    pos = cal.searchsorted(e["data"].to_numpy())
    usati, finestre = [], []
    for (k, r), p in zip(e.iterrows(), pos):
        d0 = p + ritardo
        d1 = d0 + tenuta
        if d1 >= len(cal):
            continue
        aperti = sum(1 for a, b in finestre if a <= d0 < b + 1)
        if aperti >= max_aperti:
            continue
        finestre.append((d0, d1))
        usati.append(dict(col=f"{r.ticker}@{r.data.date()}", ticker=r.ticker, data=r.data, d0=cal[d0], d1=cal[d1]))
    W = {}
    sp = {}
    for u in usati:
        W[u["col"]] = pd.Series({u["d0"]: verso * quota, u["d1"]: 0.0})
        sp[u["d0"]] = sp.get(u["d0"], 0.0) - verso * quota
        sp[u["d1"]] = sp.get(u["d1"], 0.0) + verso * quota
    T = pd.DataFrame(W)
    if len(sp):
        cum = pd.Series(sp).sort_index().cumsum()
        T = T.reindex(T.index.union(cum.index))
        T["SPX"] = cum.reindex(T.index)
    return T.sort_index(), usati


# ================================================================================================ F7 carry
def tassi_decisione(tassi: pd.DataFrame, date: pd.DatetimeIndex, ritardo_mesi: int) -> pd.DataFrame:
    """Tasso a breve noto alla decisione: il valore mensile del mese (decisione − ritardo_mesi) (pubblicazione ritardata)."""
    t = tassi.copy()
    t.index = pd.DatetimeIndex(t.index).to_period("M")
    t = t[~t.index.duplicated(keep="last")].sort_index()
    per = pd.DatetimeIndex(date).to_period("M") - ritardo_mesi
    u = per.unique()
    tab = t.reindex(t.index.union(u)).sort_index().ffill().reindex(u)
    out = tab.reindex(per)
    out.index = pd.DatetimeIndex(date)
    return out


def f7(fx: pd.DataFrame, tassi: pd.DataFrame, tipo: str = "c2", ritardo_mesi: int = 2, n: int = 2, banda: float = 0.0
       ) -> pd.DataFrame:
    """fx: colonne = valute (USD per unità di valuta: EUR, JPY, GBP, CHF, AUD, CAD). Fine mese del calendario BCE.
    "c2": classifica delle 7 valute (USD compreso) per tasso; long le `n` più alte, short le `n` più basse, ±1/n per gamba (il
    lato USD resta liquidità). "usd": ogni valuta long (+1/6) se il suo tasso supera quello USD di oltre `banda` punti, short
    (−1/6) se è sotto di oltre `banda`, altrimenti 0. (Placebo: ts_stat.placebo «mensile», pesi permutati fra le valute.)"""
    em = fine_mese(fx.dropna(how="all").index)
    tz = tassi_decisione(tassi, em, ritardo_mesi)
    vals = list(fx.columns)
    W = pd.DataFrame(0.0, index=em, columns=vals)
    for d in em:
        r = tz.loc[d]
        if r[["USD"] + vals].isna().any():
            continue
        if tipo == "c2":
            tutte = ["USD"] + vals
            ordine = sorted(tutte, key=lambda x: (-r[x], tutte.index(x)))
            for x in ordine[:n]:
                if x != "USD":
                    W.loc[d, x] = 1.0 / n
            for x in ordine[-n:]:
                if x != "USD":
                    W.loc[d, x] = -1.0 / n
        else:
            diff = np.array([r[x] - r["USD"] for x in vals])
            s = np.where(diff > banda, 1.0, np.where(diff < -banda, -1.0, 0.0))
            W.loc[d, vals] = s / len(vals)
    return W


def carry(fx: pd.DataFrame, tassi: pd.DataFrame, ritardo_mesi: int = 1) -> pd.DataFrame:
    """Rendimento annuo del carry per giorno: (tasso della valuta − tasso USD) / 100 del mese (giorno − ritardo_mesi): i punti
    del termine si fissano all'apertura con i tassi correnti (approssimazione dichiarata)."""
    tz = tassi_decisione(tassi, fx.index, ritardo_mesi)
    return pd.DataFrame({x: (tz[x] - tz["USD"]) / 100.0 for x in fx.columns}, index=fx.index)
