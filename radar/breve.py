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
  ultimi 7 giorni; per BTC anche l'ultimo campione orario stimato (data/funding_live.csv), se ha meno di 3 ore.
- OI: open interest orario OKX in unità della moneta (rubik open-interest-history, oiCcy: la stessa fonte della mappa delle
  liquidazioni, radar/liqmap.okx_hourly; in moneta come nello studio, non in $), variazione a 4 e 24 ore.
- SQUEEZE IN CORSO (solo informativo, lezione 144): spinta ≥ 2σ ∧ OI in salita a 4 ore ∧ ultimo funding ≤ 0.
  Un dato mancante = «non valutabile», mai un valore inventato.
- LIVELLI: massimo e minimo del giorno UTC precedente e della settimana precedente (lunedì–domenica, UTC) dalle candele
  orarie; cluster di liquidazione Hyperliquid più vicini sopra e sotto (posizioni reali di data/liqsnap/hl_state.json, stesse
  fasce e stessa regola dei cluster di radar/liqsnap: solo BTC, il registratore non legge ETH). I livelli del tool (mappa unica
  report["livelli"], trailing di W3.2) li aggiunge la pagina, che ha il report intero.
- DISTANZE: in % dal prezzo e in ATR 4h (media semplice del true range delle ultime 14 candele 4h chiuse).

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


def spinta(h: pd.DataFrame | None, ore: int = SPINTA_ORE) -> dict | None:
    """Spinta delle ultime `ore` ore chiuse in σ (definizione dello studio). None se mancano dati o σ non è valida."""
    if h is None or len(h) < ore + 2:
        return None
    t = h.index[-1]
    full = h["close"].astype(float).reindex(pd.date_range(h.index[0], t, freq="h"))
    p0 = full.get(t - pd.Timedelta(hours=ore))
    if p0 is None or not np.isfinite(p0) or p0 <= 0:
        return None
    lr = np.log(full).diff()
    D = t.normalize()
    w = lr[(lr.index >= D - pd.Timedelta(days=SIG_GIORNI)) & (lr.index < D)].dropna()
    if len(w) < SIG_MIN:
        return None
    s1 = float(w.std(ddof=1))
    if not s1 > 0:
        return None
    r = math.log(float(full[t]) / float(p0))
    return {"sigma": _f(r / (s1 * math.sqrt(ore)), 2), "ret_pct": _f((math.exp(r) - 1) * 100, 2),
            "sigma1h_pct": _f(s1 * 100, 3), "ore": ore, "n_sigma": int(len(w)), "t": str(t + pd.Timedelta(hours=1))}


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


def oi_okx(asset: str, get) -> pd.Series | None:
    """OI orario OKX in moneta (oiCcy, colonna 2 di [ts, oi, oiCcy, oiUsd]) delle ultime 30 ore."""
    try:
        r = get(OKX_OI, params={"instId": OKX_INST[asset], "period": "1H", "limit": 30}, timeout=TIMEOUT)
        r.raise_for_status()
        rows = r.json().get("data") or []
        s = pd.Series({pd.to_datetime(int(x[0]), unit="ms"): float(x[2]) for x in rows}, dtype=float).sort_index()
        return s if len(s) else None
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {asset} OI OKX non letto ({type(e).__name__})")
        return None


def _csv_t(path: Path, col: str) -> pd.DataFrame | None:
    try:
        return pd.read_csv(path, parse_dates=[col]).set_index(col).sort_index() if path.exists() else None
    except Exception as e:  # noqa: BLE001
        print(f"[breve] {path.name} non letto ({type(e).__name__})")
        return None


def asset_giro(asset: str, now: pd.Timestamp, get, data_dir: Path, cz, live, hl_state, hourly=None) -> dict:
    """Blocco di un asset. `hourly(asset, now)` → (candele orarie chiuse, fonte): di norma avvisi_mercato.hourly_giro."""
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
    oi = oi_var(oi_okx(asset, get), now)
    if oi is None:
        note.append("open interest non disponibile")
    liv = giorno_settimana(h, now)
    hl = None
    if asset == "BTC":
        hl = hl_livelli(hl_state, prezzo, now.timestamp() if now.tzinfo else now.tz_localize("UTC").timestamp())
        for lato, nome in (("sopra", "Liquidazioni short Hyperliquid"), ("sotto", "Liquidazioni long Hyperliquid")):
            c = (hl or {}).get(lato)
            if c:
                liv.append({"nome": nome, "tipo": "liq_hl", "lato": lato, "prezzo": c["price"], "usd": c["usd"], "n": c["n"]})
        if not hl:
            note.append("livelli Hyperliquid non disponibili")
    return {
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
    live = _csv_t(data_dir / "funding_live.csv", "time")
    try:
        hl_state = json.loads((data_dir / "liqsnap" / "hl_state.json").read_text())
    except (OSError, ValueError):
        hl_state = None
    out = {"versione": 1, "ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "nota": NOTA, "lezione": LEZIONE, "regole": REGOLE, "asset": {}}
    for a in ASSETS:
        try:
            out["asset"][a] = asset_giro(a, now, get, data_dir, cz, live, hl_state, hourly)
        except Exception as e:  # noqa: BLE001
            print(f"[breve] {a} non calcolato: {e!r}")
            out["asset"][a] = {"ok": False, "note": [f"errore: {type(e).__name__}"]}
    return out
