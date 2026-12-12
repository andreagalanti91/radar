"""Monitor di breve termine (da 4 ore a 3 giorni, più una vista a 15 minuti) su BTC ed ETH: report["breve"].

È un MONITOR, non un generatore di segnali. Lo studio research/scalping_squeeze (lezione 144 in RESEARCH.md) ha respinto gli
squeeze intraday e le lezioni 78 e 82 dicono che nell'intraday su BTC/ETH non c'è vantaggio: qui solo stati e livelli, nessuna
frase d'ingresso, nessuna freccia, nessun avviso Telegram. W3.2 non cambia (nessun file di stato scritto, solo letture).

Regole dichiarate (le stesse nella pagina, che le ricalcola dal vivo ogni minuto con le candele pubbliche Binance):
- TREND su 15m, 1h e 4h, solo candele chiuse: EMA 20 e EMA 50 sulle chiusure (ewm, adjust=False).
  «rialzo» se chiusura > EMA 20 > EMA 50, «ribasso» se chiusura < EMA 20 < EMA 50, altrimenti «misto».
  Momentum = variazione % delle ultime 10 candele (chiusura / chiusura di 10 candele prima − 1). 4h = 4 candele orarie
  complete allineate a 00/04/08/12/16/20 UTC. Servono almeno MIN_CANDELE candele, altrimenti lo stato non c'è.
- SPINTA 4h in σ (definizione di research/scalping_squeeze/PREREG.md): ln(P(t)/P(t−4h)) / (σ1h·√4), P = chiusure orarie,
  t = ultima ora chiusa; σ1h = deviazione standard dei rendimenti log orari delle ore dei 30 giorni prima del giorno UTC di t
  (almeno 600 ore valide, rendimenti solo fra ore consecutive).
- FUNDING: ultimo pagamento 8h Binance già avvenuto (data/cz_funding_8h.csv, da Coinalyze) e media dei pagamenti degli
  ultimi 7 giorni; anche l'ultimo campione orario stimato, se ha meno di 3 ore (BTC data/funding_live.csv, ETH
  data/funding_live_eth.csv: file a parte perché funding_live.csv alimenta il funding provvisorio di W3.2).
- OI: open interest orario OKX in unità della moneta (rubik open-interest-history, oiCcy: la stessa fonte della mappa delle
  liquidazioni, radar/liqmap.okx_hourly; in moneta come nello studio, non in $), variazione a 4 e 24 ore. Registro compatto
  data/oi_1h.csv (time, asset, oi; solo aggiunte, al massimo OI_GIORNI giorni): si legge il file e si chiama OKX (una volta
  per asset e per giro, solo le ore mancanti) soltanto se il file non ha l'ora corrente o i campioni a 4 e 24 ore. Se OKX
  non risponde si usa il file, purché l'ultimo campione abbia al massimo OI_MAX_ETA_H ore.
- SQUEEZE IN CORSO (solo informativo, lezione 144): spinta ≥ 2σ ∧ OI in salita a 4 ore ∧ ultimo funding ≤ 0.
  Un dato mancante = «non valutabile», mai un valore inventato.
- LIVELLI: massimo e minimo del giorno UTC precedente e della settimana precedente (lunedì–domenica, UTC) dalle candele
  orarie; cluster di liquidazione Hyperliquid più vicini sopra e sotto (posizioni reali di data/liqsnap/hl_state.json per BTC
  e data/liqsnap/hl_eth_state.json per ETH, stesse fasce e stessa regola dei cluster di radar/liqsnap). I livelli del tool (mappa unica
  report["livelli"], trailing di W3.2) li aggiunge la pagina, che ha il report intero.
- DISTANZE: in % dal prezzo e in ATR 4h (media semplice del true range delle ultime 14 candele 4h chiuse).
- CONO CALIBRATO B2 (lezione 148, radar/cono_breve.py): quantili 10/50/90 a 1, 4 e 24 ore per regime di volatilità, dalle
  stesse candele orarie; in report["breve"]["cono"] = {metodo, soglie dell'ora agitata, asset: {BTC: cono o None, ETH: …}}.

Fonti: candele orarie di radar/avvisi_mercato.hourly_giro (riusate se già scaricate nel giro), candele 15m da
data-api.binance.vision con riserva Coinbase Exchange, file di data/. Ogni pezzo è isolato: un errore lascia None e una nota.
Uso da radar/cli.py: report["breve"] = breve.giro(d, f, now). `d` e `f` (dati giornalieri di BTC) non servono: il monitor usa
solo candele intraday e i file di data/; restano nella firma per uniformità con gli altri moduli del giro.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ASSETS = ("BTC", "ETH")
SYMBOL = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
OKX_INST = {"BTC": "BTC-USDT-SWAP", "ETH": "ETH-USDT-SWAP"}
KLINES = "https://data-api.binance.vision/api/v3/klines"
COINBASE = "https://api.exchange.coinbase.com/products/{}-USD/candles"
OKX_OI = "https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history"
TIMEOUT = 10
EMA_F, EMA_L, MOM_N = 20, 50, 10
MIN_CANDELE = 60             # sotto: EMA 50 non affidabile, nessuno stato
SIG_GIORNI, SIG_MIN = 30, 600
SPINTA_ORE, SQUEEZE_K = 4, 2.0
ATR_N = 14
FUNDING_LIVE_MAX_H = 3.0
LIVE_FILES = ("funding_live.csv", "funding_live_eth.csv")
HL_STATE = {"BTC": "hl_state.json", "ETH": "hl_eth_state.json"}
OI_FILE, OI_GIORNI, OI_TAGLIO_GIORNI = "oi_1h.csv", 60, 55   # oltre 60 giorni si taglia a 55 (riscrittura ogni ~5 giorni)
OI_MAX_ETA_H = 3.0           # OKX giù e file con l'ultimo campione più vecchio: OI non disponibile (nessun dato vecchio spacciato per attuale)
LEZIONE = 144
NOTA = "Monitor: stati e livelli, nessun setup ha superato i test (lezione 144). Non è un segnale."
REGOLE = {
    "trend": "Rialzo: chiusura sopra la EMA 20 e EMA 20 sopra la EMA 50. Ribasso: il contrario. Altrimenti misto. "
             "Momentum: variazione delle ultime 10 candele. Solo candele chiuse.",
    "spinta": "Rendimento delle ultime 4 ore chiuse diviso per σ a 4 ore (σ dai rendimenti orari dei 30 giorni precedenti, "
              "come nello studio della lezione 144).",
    "squeeze": "Spinta di almeno 2σ, open interest in salita nelle ultime 4 ore e ultimo funding ≤ 0. Solo informativo: "
               "lo studio (lezione 144) non ha trovato un vantaggio né comprando né vendendo dopo questo stato.",
    "atr": "ATR 4h: media del true range delle ultime 14 candele da 4 ore.",
}


# ------------------------------------------------------------------ calcoli puri (testati in tests/test_breve.py)

def _f(x, nd: int | None = None):
    """float JSON-sicuro (None per NaN/inf/non numerico), arrotondato a nd decimali."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v):
        return None
    return round(v, nd) if nd is not None else v


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def trend(c: pd.DataFrame | None) -> dict | None:
    """Stato del trend sulle candele CHIUSE `c` (colonna close, in ordine di tempo). None con meno di MIN_CANDELE."""
    if c is None or "close" not in c or len(c.dropna(subset=["close"])) < MIN_CANDELE:
        return None
    s = c["close"].dropna().astype(float)
    e20, e50 = float(ema(s, EMA_F).iloc[-1]), float(ema(s, EMA_L).iloc[-1])
    px = float(s.iloc[-1])
    if px > e20 > e50:
        stato = "rialzo"
    elif px < e20 < e50:
        stato = "ribasso"
    else:
        stato = "misto"
    mom = (px / float(s.iloc[-1 - MOM_N]) - 1) * 100 if len(s) > MOM_N else None
    return {"stato": stato, "close": _f(px, 2), "ema20": _f(e20, 2), "ema50": _f(e50, 2),
            "sopra20": px > e20, "sopra50": px > e50, "mom_pct": _f(mom, 2), "t": str(s.index[-1])}


def a4h(h: pd.DataFrame | None) -> pd.DataFrame:
    """Candele 4h da quelle orarie chiuse: blocchi 00/04/08/12/16/20 UTC con tutte e 4 le ore (le incomplete si scartano)."""
    if h is None or not len(h):
        return pd.DataFrame(columns=["open", "high", "low", "close"])
    g = h.groupby(h.index.floor("4h"))
    out = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last(),
                        "n": g["close"].count()})
    return out[out["n"] == 4].drop(columns="n")


def griglia_oraria(h: pd.DataFrame) -> pd.Series:
    """Chiusure orarie sulla griglia oraria completa dalla prima all'ultima ora (ore mancanti = NaN, mai riempite)."""
    return h["close"].astype(float).reindex(pd.date_range(h.index[0], h.index[-1], freq="h"))


def sigma_1h(lr: pd.Series, t: pd.Timestamp) -> tuple[float, int] | None:
    """σ1h dello studio (lezione 144, anche il cono della lezione 148): deviazione standard (ddof=1) dei rendimenti log orari
    `lr` (griglia completa, rendimenti solo fra ore consecutive) delle ore che iniziano nei SIG_GIORNI giorni UTC prima del
    giorno UTC dell'ora `t`; almeno SIG_MIN rendimenti validi. (σ, n) o None."""
    D = t.normalize()
    w = lr[(lr.index >= D - pd.Timedelta(days=SIG_GIORNI)) & (lr.index < D)].dropna()
    if len(w) < SIG_MIN:
        return None
    s1 = float(w.std(ddof=1))
    return (s1, int(len(w))) if s1 > 0 else None


def spinta(h: pd.DataFrame | None, ore: int = SPINTA_ORE) -> dict | None:
    """Spinta delle ultime `ore` ore chiuse in σ (definizione dello studio). None se mancano dati o σ non è valida."""
    if h is None or len(h) < ore + 2:
        return None
    t = h.index[-1]
    full = griglia_oraria(h)
    p0 = full.get(t - pd.Timedelta(hours=ore))
    if p0 is None or not np.isfinite(p0) or p0 <= 0:
        return None
    sg = sigma_1h(np.log(full).diff(), t)
    if sg is None:
        return None
    s1, n = sg
    r = math.log(float(full[t]) / float(p0))
    return {"sigma": _f(r / (s1 * math.sqrt(ore)), 2), "ret_pct": _f((math.exp(r) - 1) * 100, 2),
            "sigma1h_pct": _f(s1 * 100, 3), "ore": ore, "n_sigma": n, "t": str(t + pd.Timedelta(hours=1))}


def atr(c4: pd.DataFrame | None, n: int = ATR_N) -> float | None:
    """ATR semplice (media del true range) delle ultime n candele; ne servono n + 1."""
    if c4 is None or len(c4) < n + 1:
        return None
    pc = c4["close"].shift(1)
    tr = pd.concat([c4["high"] - c4["low"], (c4["high"] - pc).abs(), (c4["low"] - pc).abs()], axis=1).max(axis=1)
    return _f(tr.iloc[-n:].mean(), 2)


def giorno_settimana(h: pd.DataFrame | None, now: pd.Timestamp) -> list[dict]:
    """Massimo e minimo del giorno UTC precedente e della settimana precedente (lun–dom) dalle candele orarie."""
    if h is None or not len(h):
        return []
    D0 = now.normalize()
    W0 = D0 - pd.Timedelta(days=D0.weekday())
    out = []
    for a, b, nome, minimo in ((D0 - pd.Timedelta(days=1), D0, "di ieri", 20), (W0 - pd.Timedelta(days=7), W0, "della settimana scorsa", 150)):
        x = h[(h.index >= a) & (h.index < b)]
        if len(x) < minimo:        # giorno o settimana con troppe ore mancanti: niente livello inventato
            continue
        k = "giorno" if nome == "di ieri" else "settimana"
        out.append({"nome": f"Massimo {nome}", "tipo": k, "lato": "max", "prezzo": _f(x["high"].max(), 2), "da": str(a.date())})
        out.append({"nome": f"Minimo {nome}", "tipo": k, "lato": "min", "prezzo": _f(x["low"].min(), 2), "da": str(a.date())})
    return out


def distanze(livelli: list[dict], prezzo: float | None, atr4h: float | None) -> list[dict]:
    """Aggiunge dist_pct (livello / prezzo − 1, in %) e dist_atr ((livello − prezzo) / ATR 4h) e ordina dal più alto."""
    out = []
    for l in livelli:
        p = _f(l.get("prezzo"))
        if p is None or p <= 0:
            continue
        d = dict(l)
        d["dist_pct"] = _f((p / prezzo - 1) * 100, 2) if prezzo else None
        d["dist_atr"] = _f((p - prezzo) / atr4h, 2) if prezzo and atr4h else None
        out.append(d)
    return sorted(out, key=lambda x: -x["prezzo"])


def funding(cz: pd.DataFrame | None, asset: str, now: pd.Timestamp, live: pd.DataFrame | None = None) -> dict | None:
    """Ultimo pagamento 8h (≤ now), media dei pagamenti degli ultimi 7 giorni, campione orario stimato (solo se fresco)."""
    if cz is None or asset not in cz:
        return None
    s = cz[asset].dropna()
    s = s[s.index <= now]
    if not len(s):
        return None
    w = s[s.index > now - pd.Timedelta(days=7)]
    out = {"ultimo": _f(s.iloc[-1]), "ultimo_t": str(s.index[-1]), "media7": _f(w.mean()) if len(w) else None, "n7": int(len(w)),
           "live": None, "live_t": None}
    if live is not None and len(live) and "binance" in live:
        lv = live[(live["asset"] == asset)].dropna(subset=["binance"]) if "asset" in live else live.dropna(subset=["binance"])
        lv = lv[lv.index <= now]
        if len(lv) and now - lv.index[-1] <= pd.Timedelta(hours=FUNDING_LIVE_MAX_H):
            out["live"], out["live_t"] = _f(lv["binance"].iloc[-1]), str(lv.index[-1])
    return out


def oi_var(oi: pd.Series | None, now: pd.Timestamp) -> dict | None:
    """Variazione % dell'OI a 4 e 24 ore dall'ultimo campione orario (≤ now); None dove il campione di confronto manca."""
    if oi is None or not len(oi):
        return None
    oi = oi[(oi.index <= now) & (oi > 0)].sort_index()
    if not len(oi):
        return None
    t = oi.index[-1]

    def var(hh: int):
        p = oi.get(t - pd.Timedelta(hours=hh))
        return _f((float(oi.iloc[-1]) / float(p) - 1) * 100, 2) if p is not None and p > 0 else None
    return {"var4h_pct": var(4), "var24h_pct": var(24), "t": str(t), "oi": _f(oi.iloc[-1], 1)}


def squeeze(sp: dict | None, oi: dict | None, fu: dict | None) -> dict:
    """Stato «squeeze in corso» della lezione 144: True/False, None se un dato manca (non valutabile)."""
    c = {"spinta": None if not sp or sp.get("sigma") is None else sp["sigma"] >= SQUEEZE_K,
         "oi": None if not oi or oi.get("var4h_pct") is None else oi["var4h_pct"] > 0,
         "funding": None if not fu or fu.get("ultimo") is None else fu["ultimo"] <= 0}
    if any(v is False for v in c.values()):
        stato = False
    elif all(v is True for v in c.values()):
        stato = True
    else:
        stato = None
    return {"stato": stato, "condizioni": c, "soglia_sigma": SQUEEZE_K, "lezione": LEZIONE}


def hl_livelli(state: dict | None, prezzo: float | None, now_s: float) -> dict | None:
    """Cluster di liquidazione Hyperliquid più vicini sopra (short) e sotto (long) dalle posizioni reali salvate dal
    registratore (radar/liqsnap): letture più vecchie di liqsnap.MAX_AGE_H scartate, stesse fasce e regola dei cluster."""
    if not state or not prezzo:
        return None
    from . import liqsnap
    acc, _ = liqsnap.merge_state(state.get("acc") or {}, {}, now_s)
    pos = [p for v in acc.values() for p in v.get("p", [])]
    if not pos:
        return None
    b, st = liqsnap.bins(liqsnap.dedupe(pos)[0], prezzo)
    up, dn = liqsnap.clusters(b, prezzo, "short"), liqsnap.clusters(b, prezzo, "long")
    return {"sopra": up[0] if up else None, "sotto": dn[0] if dn else None, "posizioni": int(st["positions"]),
            "conti": len(acc), "ora": state.get("last_hour")}


# ------------------------------------------------------------------ dati

def _naive(now) -> pd.Timestamp:
    t = pd.Timestamp.utcnow() if now is None else pd.Timestamp(now)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def candele_15m(asset: str, now: pd.Timestamp, get) -> tuple[pd.DataFrame | None, str | None]:
    """Candele 15m (in corso compresa) da data-api.binance.vision, riserva Coinbase Exchange. (None, None) senza fonti."""
    try:
        r = get(KLINES, params={"symbol": SYMBOL[asset], "interval": "15m", "limit": 200}, timeout=TIMEOUT)
        r.raise_for_status()
        d = pd.DataFrame([list(map(float, x[:5])) for x in r.json()], columns=["t", "open", "high", "low", "close"])
        d.index = pd.to_datetime(d.pop("t"), unit="ms")
        if len(d):
            return d.sort_index(), "Binance spot"
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {asset} candele 15m Binance non lette ({type(e).__name__})")
    try:
        r = get(COINBASE.format(asset), params={"granularity": 900}, timeout=TIMEOUT)
        r.raise_for_status()
        d = pd.DataFrame([[x[0], x[3], x[2], x[1], x[4]] for x in r.json()], columns=["t", "open", "high", "low", "close"])
        d.index = pd.to_datetime(d.pop("t"), unit="s")
        d = d.astype(float).sort_index()
        if len(d):
            return d[~d.index.duplicated(keep="last")], "Coinbase"
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {asset} candele 15m Coinbase non lette ({type(e).__name__})")
    return None, None


def oi_okx(asset: str, get, limit: int = 30) -> pd.Series | None:
    """OI orario OKX in moneta (oiCcy, colonna 2 di [ts, oi, oiCcy, oiUsd]) delle ultime `limit` ore."""
    try:
        r = get(OKX_OI, params={"instId": OKX_INST[asset], "period": "1H", "limit": limit}, timeout=TIMEOUT)
        r.raise_for_status()
        rows = r.json().get("data") or []
        s = pd.Series({pd.to_datetime(int(x[0]), unit="ms"): float(x[2]) for x in rows}, dtype=float).sort_index()
        return s if len(s) else None
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {asset} OI OKX non letto ({type(e).__name__})")
        return None


def oi_mancanti(s: pd.Series | None, now: pd.Timestamp) -> int:
    """Ore da chiedere a OKX: 0 se il file ha già l'ora corrente e i campioni a −4 e −24 ore; altrimenti le ore dall'ultimo
    campione (+2 di margine), tra 6 e 30 (30 = senza file, come prima)."""
    t = now.floor("h")
    if s is None or not len(s):
        return 30
    have = set(s.index)
    if all(t - pd.Timedelta(hours=h) in have for h in (0, 4, 24)):
        return 0
    if t - pd.Timedelta(hours=24) not in have:
        return 30
    return int(min(30, max(6, (t - s.index.max()) / pd.Timedelta(hours=1) + 2)))


def oi_file_leggi(path: Path, asset: str) -> pd.Series | None:
    """Serie oraria dell'OI di un asset da data/oi_1h.csv (None se il file manca o non ha l'asset)."""
    try:
        if not path.exists():
            return None
        d = pd.read_csv(path, parse_dates=["time"])
        d = d[(d["asset"] == asset) & (d["oi"] > 0)].dropna(subset=["oi"])
        s = d.groupby("time")["oi"].first().astype(float).sort_index()
        return s if len(s) else None
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {path.name} non letto ({type(e).__name__})")
        return None


def oi_file_aggiungi(path: Path, asset: str, nuovi: pd.Series | None, now: pd.Timestamp) -> int:
    """Aggiunge in coda le ore nuove (successive all'ultima già salvata per l'asset; nessuna riscrittura delle vecchie).
    Oltre OI_GIORNI giorni si taglia a OI_TAGLIO_GIORNI (unica riscrittura). Ritorna le righe aggiunte."""
    if nuovi is None or not len(nuovi):
        return 0
    old = pd.read_csv(path, parse_dates=["time"]) if path.exists() else pd.DataFrame(columns=["time", "asset", "oi"])
    mine = old[old["asset"] == asset]
    last = mine["time"].max() if len(mine) else None
    n = nuovi[(nuovi > 0) & (nuovi.index <= now)]
    if last is not None and not pd.isna(last):
        n = n[n.index > last]
    rows = pd.DataFrame({"time": n.index.strftime("%Y-%m-%d %H:%M"), "asset": asset, "oi": n.round(2).values})
    if len(old) and pd.to_datetime(old["time"]).min() < now - pd.Timedelta(days=OI_GIORNI):
        from .data import write_atomic
        keep = old[old["time"] >= now - pd.Timedelta(days=OI_TAGLIO_GIORNI)].copy()
        keep["time"] = keep["time"].dt.strftime("%Y-%m-%d %H:%M")
        write_atomic(path, pd.concat([keep, rows]).to_csv(index=False))
        return len(rows)
    if len(rows):
        new = not path.exists()
        with open(path, "a") as fh:
            fh.write(rows.to_csv(index=False, header=new))
    return len(rows)


def oi_serie(asset: str, now: pd.Timestamp, get, data_dir: Path) -> tuple[pd.Series | None, str | None]:
    """OI orario per oi_var: file data/oi_1h.csv, completato con AL MASSIMO una chiamata OKX (solo se il file non basta).
    Ritorna (serie, fonte) con fonte "file", "OKX" o "file (OKX non disponibile)"."""
    path = Path(data_dir) / OI_FILE
    s = oi_file_leggi(path, asset)
    k = oi_mancanti(s, now)
    if not k:
        return s, "file"
    o = oi_okx(asset, get, limit=k)
    if o is not None:
        try:
            oi_file_aggiungi(path, asset, o, now)
        except Exception as e:  # noqa: BLE001
            print(f"[breve] {asset} {OI_FILE} non aggiornato ({type(e).__name__})")
        if s is not None:   # stesso istante: vince OKX (valore appena letto); niente buchi coperti con valori inventati
            o = pd.concat([s[~s.index.isin(o.index)], o]).sort_index()
        return o, "OKX"
    if s is not None and now - s.index.max() <= pd.Timedelta(hours=OI_MAX_ETA_H):
        print(f"[breve] {asset} OI OKX non letto: uso {OI_FILE} (ultimo campione {s.index.max()})")
        return s, "file (OKX non disponibile)"
    return None, None


def _csv_t(path: Path, col: str) -> pd.DataFrame | None:
    try:
        return pd.read_csv(path, parse_dates=[col]).set_index(col).sort_index() if path.exists() else None
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {path.name} non letto ({type(e).__name__})")
        return None


def asset_giro(asset: str, now: pd.Timestamp, get, data_dir: Path, cz, live, hl_state, hourly=None) -> dict:
    """Blocco di un asset. `hourly(asset, now)` → (candele orarie chiuse, fonte): di norma avvisi_mercato.hourly_giro.
    `hl_state`: stato del registratore on-chain DELL'ASSET (data/liqsnap/hl_state.json o hl_eth_state.json), None se manca."""
    note = []
    if hourly is None:
        from .avvisi_mercato import hourly_giro
        hourly = lambda a, n: hourly_giro(a, n, get=get)  # noqa: E731
    try:
        h, fonte_h = hourly(asset, now)
    except Exception as e:  # noqa: BLE001
        h, fonte_h = None, None
        print(f"[breve] {asset} candele orarie non lette ({type(e).__name__})")
    if h is not None and len(h):
        h = h[h.index + pd.Timedelta(hours=1) <= now][["open", "high", "low", "close"]].astype(float)
    else:
        h = None
        note.append("candele orarie non disponibili")
    m15, fonte_m = candele_15m(asset, now, get)
    chiuse15 = m15[m15.index + pd.Timedelta(minutes=15) <= now] if m15 is not None else None
    if m15 is None:
        note.append("candele 15m non disponibili")
    prezzo, prezzo_t = None, None
    if m15 is not None and len(m15):
        prezzo, prezzo_t = float(m15["close"].iloc[-1]), str(m15.index[-1])
    elif h is not None:
        prezzo, prezzo_t = float(h["close"].iloc[-1]), str(h.index[-1] + pd.Timedelta(hours=1))
    c4 = a4h(h)
    atr4 = atr(c4)
    sp = spinta(h)
    fu = funding(cz, asset, now, live)
    if fu is None:
        note.append("funding non disponibile")
    oi_s, oi_fonte = oi_serie(asset, now, get, data_dir)
    oi = oi_var(oi_s, now)
    if oi is None:
        note.append("open interest non disponibile")
    else:
        oi["fonte"] = oi_fonte
    liv = giorno_settimana(h, now)
    hl = hl_livelli(hl_state, prezzo, now.timestamp() if now.tzinfo else now.tz_localize("UTC").timestamp())
    for lato, nome in (("sopra", "Liquidazioni short Hyperliquid"), ("sotto", "Liquidazioni long Hyperliquid")):
        c = (hl or {}).get(lato)
        if c:
            liv.append({"nome": nome, "tipo": "liq_hl", "lato": lato, "prezzo": c["price"], "usd": c["usd"], "n": c["n"]})
    if not hl:
        note.append("livelli Hyperliquid non disponibili")
    try:   # cono calibrato B2 (lezione 148, radar/cono_breve.py): giro() lo sposta in report["breve"]["cono"]
        from . import cono_breve
        cono = cono_breve.calcola(h, asset)
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {asset} cono B2 non calcolato: {e!r}")
        cono = None
    if cono is None:
        note.append("cono calibrato non disponibile")
    return {"_cono": cono,
        "ok": prezzo is not None, "prezzo": _f(prezzo, 2), "prezzo_t": prezzo_t, "fonte": fonte_m or fonte_h,
        "trend": {"15m": trend(chiuse15), "1h": trend(h), "4h": trend(c4)},
        "spinta": sp, "funding": fu, "oi": oi, "squeeze": squeeze(sp, oi, fu), "atr4h": atr4,
        "livelli": distanze(liv, prezzo, atr4), "liq_hl": hl, "note": note,
    }


def giro(d=None, f=None, now=None, data_dir: Path | None = None, get=None, hourly=None) -> dict:
    """Dizionario per report["breve"]. Mai eccezioni: un asset senza dati ha ok = False e le note sul perché."""
    from .data import DATA_DIR
    now = _naive(now)
    data_dir = Path(data_dir or DATA_DIR)
    get = get or requests.get
    cz = _csv_t(data_dir / "cz_funding_8h.csv", "time")
    lv = [x for x in (_csv_t(data_dir / n, "time") for n in LIVE_FILES) if x is not None and len(x)]
    live = pd.concat(lv).sort_index() if lv else None
    hl_state = {}
    for a, n in HL_STATE.items():
        try:
            hl_state[a] = json.loads((data_dir / "liqsnap" / n).read_text())
        except (OSError, ValueError):
            hl_state[a] = None
    out = {"versione": 1, "ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "nota": NOTA, "lezione": LEZIONE, "regole": REGOLE, "asset": {}}
    for a in ASSETS:
        try:
            out["asset"][a] = asset_giro(a, now, get, data_dir, cz, live, hl_state.get(a), hourly)
        except Exception as e:  # noqa: BLE001
            print(f"[breve] {a} non calcolato: {e!r}")
            out["asset"][a] = {"ok": False, "note": [f"errore: {type(e).__name__}"]}
    try:   # cono calibrato B2 per asset (None se σ1h o ρ mancano): la pagina lo disegna nel grafico della vista Breve
        from . import cono_breve
        out["cono"] = cono_breve.blocco({a: out["asset"][a].pop("_cono", None) for a in ASSETS})
    except Exception as e:  # noqa: BLE001
        print(f"[breve] cono B2 non scritto: {e!r}")
        for a in ASSETS:
            out["asset"][a].pop("_cono", None)
        out["cono"] = None
    try:   # registro delle operazioni brevi del diario Telegram (radar/journal.py, parola «breve»): solo lettura
        from . import journal
        out["registro"] = journal.breve_registro(journal._read(data_dir / "journal.json", {}))
    except Exception as e:  # noqa: BLE001
        print(f"[breve] registro non letto: {e!r}")
        out["registro"] = None
    return out
