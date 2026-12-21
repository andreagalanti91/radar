"""TradFi · DATI (fase 1). Scarica, mette in cache e controlla le serie dello studio; scrive solo metadati nel repo.

Fonti (condizioni d'uso in DATI.md §1; nessuna chiave, User-Agent dichiarato e onesto, pause fra le richieste):
- Cboe (cdn.cboe.com, file "daily prices" offerti sul sito): SPX dal 1975, OEX dal 1983, DJX dal 1997 (solo chiusura),
  XSP dal 2009 (OHLC; = SPX/10, usato solo per il controllo chiusura contro OHLC), VIX (contesto).
- EIA (eia.gov, pagine "View History" giornaliere; dati del governo USA, pubblico dominio): petrolio Brent e WTI, gasolio da
  riscaldamento NY Harbor (prezzi spot). Gas Henry Hub escluso per qualità (DATI.md §3).
- BCE (data-api.ecb.europa.eu): cambi di riferimento giornalieri dal 1999 (EUR contro USD, JPY, GBP, CHF, AUD, CAD).
- Kenneth French Data Library: 12 portafogli settoriali USA giornalieri (rendimento totale, pesi di capitalizzazione) e il
  mercato USA (Mkt-RF + RF) dal 1926. Le condizioni vietano la redistribuzione: i dati restano SOLO nella cache, mai nel repo.
- Hyperliquid (api.hyperliquid.xyz/info, API pubblica documentata): perpDexs, meta per dex, candele giornaliere, funding orario.
- Costituenti storici dell'S&P 500 (github.com/fja05680/sp500, licenza MIT): solo per l'universo delle azioni singole, che non ha
  una fonte di prezzi pubblica utilizzabile (DATI.md §1.3).
Non usati: FRED senza chiave (le condizioni vietano l'estrazione automatica: serve la chiave gratuita dell'API; con essa si
aggiungerebbero Nasdaq-100 dal 1986 e Nikkei 225), Yahoo (le condizioni vietano l'accesso automatico; da qui risponde 429),
Stooq (connessione rifiutata dal server), Dukascopy (429), Alpha Vantage / Tiingo / FMP / EODHD (chiave).

Cache: TF_CACHE (variabile d'ambiente) oppure research/tradfi/cache/ (ignorata da git). Taglio dei dati: END (venerdì).
Uso: python3 -I research/tradfi/tf_dati.py [--scarica] [--hl] [--controlla]
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("TF_CACHE", HERE / "cache"))
END = "2026-12-18"                      # ultimo venerdì chiuso prima della fase 1 (21/12/2026)
UA: dict = {}   # User-Agent predefinito della libreria (python-requests/x.y): onesto; l'EIA rifiuta quelli sconosciuti (403)
HL = "https://api.hyperliquid.xyz/info"

# ------------------------------------------------------------------------------------------------ universo a storia lunga
# nome: (classe, fonte, codice, tipo di prezzo, rendimento da dividendi annuo dichiarato per le serie di solo prezzo)
LUNGHI = {
    "SPX":      ("indice", "cboe", "SPX", "prezzo", 0.019),
    "OEX":      ("indice", "cboe", "OEX", "prezzo", 0.019),
    "DJX":      ("indice", "cboe", "DJX", "prezzo", 0.021),
    "BRENT":    ("energia", "eia", "pet:RBRTE", "spot", 0.0),
    "WTI":      ("energia", "eia", "pet:RWTC", "spot", 0.0),
    "HEATOIL":  ("energia", "eia", "pet:EER_EPD2F_PF4_Y35NY_DPG", "spot", 0.0),
    "EURUSD":   ("valuta", "ecb", "USD", "spot", 0.0),
    "USDJPY":   ("valuta", "ecb", "JPY", "spot", 0.0),
    "GBPUSD":   ("valuta", "ecb", "GBP", "spot", 0.0),
    "USDCHF":   ("valuta", "ecb", "CHF", "spot", 0.0),
    "AUDUSD":   ("valuta", "ecb", "AUD", "spot", 0.0),
    "USDCAD":   ("valuta", "ecb", "CAD", "spot", 0.0),
}
KF_SETTORI = ["NoDur", "Durbl", "Manuf", "Enrgy", "Chems", "BusEq", "Telcm", "Utils", "Shops", "Hlth", "Money", "Other"]
for _s in KF_SETTORI:
    LUNGHI[f"KF_{_s}"] = ("settore", "kfrench", _s, "totale", 0.0)
LUNGHI["KF_MKT"] = ("riferimento", "kfrench", "MKT", "totale", 0.0)   # riferimento della forza relativa dei settori
CONTROLLO = {"XSP": ("controllo", "cboe", "XSP", "prezzo", 0.019), "VIX": ("contesto", "cboe", "VIX", "livello", 0.0)}
# riferimento della forza relativa (RS) per gli asset a cui si applica
RIF_RS = {f"KF_{s}": "KF_MKT" for s in KF_SETTORI}

# ------------------------------------------------------------------------------------------------ classi dei perp HIP-3
HIP3_CLASSI = {
    "indice": "XYZ100 SP500 JP225 KR200 NIFTY US500 USTECH SMALL2000 JPN225 IBOV",
    "materia_prima": "GOLD SILVER CL BRENTOIL NATGAS COPPER PLATINUM PALLADIUM HO ALUMINIUM CORN WHEAT URANIUM TTF USOIL "
                     "USENERGY GLDMINE",
    "valuta": "EUR JPY GBP KRW DXY",
    "etf": "SOXL SOXS EWY KORU SMH XLE TLT EWT EWZ XBI KRE TQQQ MAGS URNM EWJ GDX IGV MUU NVDL DRV SNXX SEMI USBOND",
    "tasso": "10Y 2Y 30Y",
    "volatilita": "VIX VOL BVIV VXX VAR",
    "crypto_indice": "BTCD OTHERS TOTAL2 HYPE2 PURRDAT",
    "privata_o_preIPO": "OPENAI OAI ANTH DEEPSEEK MOONSHOT OURA YMTC H100 PAPER ANSEM",
}
HIP3_LEVA = set("SOXL SOXS TQQQ KORU MUU NVDL DRV SNXX".split())   # ETF a leva: segnati, non esclusi


def classe_hip3(nome: str) -> str:
    b = nome.split(":")[-1]
    for k, v in HIP3_CLASSI.items():
        if b in v.split():
            return k
    return "azione"


# ------------------------------------------------------------------------------------------------ rete
def _get(url: str, params: dict | None = None, tentativi: int = 6, pausa: float = 2.0) -> bytes:
    import requests
    err = None
    for k in range(tentativi):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=90)
            if r.status_code == 200 and b"Access Denied" not in r.content[:400]:
                return r.content
            err = f"HTTP {r.status_code} {r.content[:80]!r}"
        except Exception as e:  # noqa: BLE001
            err = repr(e)
        time.sleep(pausa * (3 ** k))      # FRED rifiuta le raffiche (Akamai): attese crescenti fino a ~8 minuti
    raise RuntimeError(f"{url}: {err}")


def _post(body: dict, tentativi: int = 5) -> object:
    import requests
    err = None
    for k in range(tentativi):
        try:
            r = requests.post(HL, json=body, headers=UA, timeout=60)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
        except Exception as e:  # noqa: BLE001
            err = repr(e)
        time.sleep(2 * (2 ** k))
    raise RuntimeError(f"hyperliquid {body.get('type')}: {err}")


# ------------------------------------------------------------------------------------------------ scaricamento
def scarica_cboe(sym: str) -> None:
    raw = _get(f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{sym}_History.csv")
    (CACHE / f"cboe_{sym}.csv").write_bytes(raw)


def scarica_eia(cod: str) -> None:
    """Pagina giornaliera "View History" (tabella settimana per riga, lunedì–venerdì). Una richiesta per serie."""
    n, s = cod.split(":")
    raw = _get(f"https://www.eia.gov/dnav/{n}/hist/LeafHandler.ashx", {"n": n.upper(), "s": s, "f": "D"})
    (CACHE / f"eia_{s}.html").write_bytes(raw)


def _eia(cod: str) -> pd.Series:
    import re
    s = cod.split(":")[1]
    t = (CACHE / f"eia_{s}.html").read_text(encoding="latin1")
    out = {}
    for riga in re.findall(r"<tr>(.*?)</tr>", t, flags=re.S):
        m = re.search(r"class='B6'>(?:&nbsp;)*\s*(\d{4}) ([A-Z][a-z]{2})-\s*(\d{1,2}) to", riga)
        if not m:
            continue
        lun = pd.Timestamp(f"{m.group(1)}-{m.group(2)}-{m.group(3)}")
        celle = re.findall(r"class='B3'>([^<]*)</td>", riga)
        for k, v in enumerate(celle[:5]):
            v = v.replace("&nbsp;", "").strip()
            if v:
                out[lun + pd.Timedelta(days=k)] = float(v)
    return pd.Series(out).sort_index()


def scarica_ecb(cur: str) -> None:
    raw = _get(f"https://data-api.ecb.europa.eu/service/data/EXR/D.{cur}.EUR.SP00.A",
               {"format": "csvdata", "startPeriod": "1999-01-01"})
    (CACHE / f"ecb_{cur}.csv").write_bytes(raw)


def scarica_kfrench() -> None:
    base = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    for f in ("12_Industry_Portfolios_daily_CSV.zip", "F-F_Research_Data_Factors_daily_CSV.zip"):
        (CACHE / f"kf_{f}").write_bytes(_get(base + f))


def scarica_costituenti() -> None:
    """Appartenenza storica all'S&P 500 dal 1996 (fja05680/sp500, MIT). Il file raw; l'API di GitHub non è raggiungibile da qui."""
    from urllib.parse import quote
    nome = "S&P 500 Historical Components & Changes (Updated).csv"
    (CACHE / "sp500_costituenti.csv").write_bytes(_get("https://raw.githubusercontent.com/fja05680/sp500/master/" + quote(nome)))
    (CACHE / "sp500_costituenti.nome").write_text(nome)


FUND_MIN_USD = 1e6


def scarica_hl(pausa: float = 1.5) -> None:
    """perpDexs, meta di ogni dex, candele 1d di ogni mercato (anche delistato) e funding orario a pagine."""
    d = CACHE / "hl"
    (d / "candele").mkdir(parents=True, exist_ok=True)
    (d / "funding").mkdir(parents=True, exist_ok=True)
    dexs = _post({"type": "perpDexs"})
    (d / "perpDexs.json").write_text(json.dumps(dexs))
    fine = int(pd.Timestamp(END).value // 10**6) + 3 * 86400000
    for x in dexs:
        if not x:
            continue
        nome = x["name"]
        meta = _post({"type": "metaAndAssetCtxs", "dex": nome})
        (d / f"meta_{nome}.json").write_text(json.dumps(meta))
        for a, cx in zip(meta[0]["universe"], meta[1]):
            coin = a["name"]
            fn = coin.replace(":", "_")
            if (d / "funding" / f"{fn}.json").exists() or (d / "candele" / f"{fn}.json").exists():   # ripresa
                continue
            c = _post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": 0, "endTime": fine}})
            (d / "candele" / f"{fn}.json").write_text(json.dumps(c))
            time.sleep(pausa)
            # funding orario a pagine da 500 (peso alto per l'API): solo mercati vivi con volume a 24 ore >= FUND_MIN_USD
            if a.get("isDelisted") or float(cx.get("dayNtlVlm") or 0) < FUND_MIN_USD:
                print(f"[hl] {coin:24s} candele {len(c):4d}  funding non scaricato (delistato o volume basso)", flush=True)
                continue
            fr, t0 = [], 0
            while True:                                          # 500 righe per pagina
                p = _post({"type": "fundingHistory", "coin": coin, "startTime": t0, "endTime": fine})
                time.sleep(pausa)
                if not p:
                    break
                fr += p
                if len(p) < 500:
                    break
                t0 = int(p[-1]["time"]) + 1
            (d / "funding" / f"{fn}.json").write_text(json.dumps(fr))
            print(f"[hl] {coin:24s} candele {len(c):4d}  funding {len(fr):6d}", flush=True)


# ------------------------------------------------------------------------------------------------ lettura
def _ohlc_da_chiusura(c: pd.Series) -> pd.DataFrame:
    c = c.dropna()
    c = c[~c.index.duplicated(keep="last")].sort_index()
    return pd.DataFrame({"open": c, "high": c, "low": c, "close": c})


def leggi(nome: str) -> pd.DataFrame:
    """Serie giornaliera: colonne open, high, low, close (+ volume se esiste). Per le fonti di sola chiusura O=H=L=C
    (convenzione "chiusura" del motore). Fino a END incluso."""
    cl, fonte, cod, _tipo, _div = {**LUNGHI, **CONTROLLO}[nome]
    if fonte == "cboe":
        x = pd.read_csv(CACHE / f"cboe_{cod}.csv")
        x.columns = [c.strip().lower() for c in x.columns]
        x["date"] = pd.to_datetime(x["date"], format="%m/%d/%Y")
        x = x.set_index("date").sort_index()
        if {"open", "high", "low", "close"} <= set(x.columns):
            df = x[["open", "high", "low", "close"]].astype(float)
            if nome != "XSP":                                  # VIX: livello, solo contesto
                pass
        else:
            df = _ohlc_da_chiusura(x[x.columns[0]].astype(float))
    elif fonte == "eia":
        df = _ohlc_da_chiusura(_eia(cod))
    elif fonte == "ecb":
        def eur(c):
            x = pd.read_csv(CACHE / f"ecb_{c}.csv", usecols=["TIME_PERIOD", "OBS_VALUE"])
            return pd.to_numeric(x.set_index(pd.to_datetime(x["TIME_PERIOD"]))["OBS_VALUE"], errors="coerce")
        usd = eur("USD")                                       # USD per 1 EUR
        if cod == "USD":
            s = usd
        elif cod in ("GBP", "AUD"):                            # XXXUSD = USD per 1 XXX
            s = usd / eur(cod)
        else:                                                  # USDXXX = XXX per 1 USD
            s = eur(cod) / usd
        df = _ohlc_da_chiusura(s.dropna())
    elif fonte == "kfrench":
        df = _ohlc_da_chiusura(_kf_indice(cod))
    else:
        raise ValueError(fonte)
    df.index.name = "date"
    return df[df.index <= END]


def _kf_csv(fn: str) -> pd.DataFrame:
    z = zipfile.ZipFile(CACHE / f"kf_{fn}")
    t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    i0 = next(i for i, l in enumerate(t) if l.strip()[:1].isdigit() and len(l.split(",")[0].strip()) == 8) - 1
    rows = []
    for l in t[i0 + 1:]:
        p = [q.strip() for q in l.split(",")]
        if len(p[0]) != 8 or not p[0].isdigit():
            break                                              # primo blocco = pesi di capitalizzazione (value weighted)
        rows.append(p)
    head = [q.strip() for q in t[i0].split(",")]
    df = pd.DataFrame(rows, columns=["date"] + head[1:]).set_index("date")
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    return df.apply(pd.to_numeric, errors="coerce") / 100.0


def _kf_indice(cod: str) -> pd.Series:
    if cod == "MKT":
        f = _kf_csv("F-F_Research_Data_Factors_daily_CSV.zip")
        r = f["Mkt-RF"] + f["RF"]
    else:
        r = _kf_csv("12_Industry_Portfolios_daily_CSV.zip")[cod]
    r = r.where(r > -0.99)                                     # -99,99 = dato mancante nella libreria
    return 100.0 * (1 + r.fillna(0)).cumprod()


def leggi_hl(coin: str) -> tuple[pd.DataFrame, pd.Series]:
    """Candele giornaliere UTC (open, high, low, close, volume in unità, volume_usd) e funding giornaliero (somma oraria)."""
    fn = coin.replace(":", "_")
    c = json.loads((CACHE / "hl" / "candele" / f"{fn}.json").read_text())
    df = pd.DataFrame(c)
    if not len(df):
        return pd.DataFrame(), pd.Series(dtype=float)
    df.index = pd.to_datetime(df["t"], unit="ms").dt.normalize()
    df = df[["o", "h", "l", "c", "v"]].astype(float).rename(columns=dict(o="open", h="high", l="low", c="close", v="volume"))
    df["volume_usd"] = df["volume"] * df["close"]
    pf = CACHE / "hl" / "funding" / f"{fn}.json"
    fr = json.loads(pf.read_text()) if pf.exists() else []
    fu = pd.Series(dtype=float)
    if fr:
        x = pd.DataFrame(fr)
        x.index = pd.to_datetime(x["time"].astype("int64"), unit="ms")
        fu = x["fundingRate"].astype(float).resample("D").sum()
    return df, fu


# ------------------------------------------------------------------------------------------------ controlli di qualità
def qualita(nome: str, df: pd.DataFrame) -> dict:
    c = df["close"]
    r = c.pct_change()
    bd = pd.Series(df.index[1:] - df.index[:-1])
    return dict(nome=nome, inizio=str(df.index[0].date()), fine=str(df.index[-1].date()), righe=len(df),
                non_positivi=int((c <= 0).sum()), nan=int(c.isna().sum()),
                buchi_oltre_5g=int((bd > pd.Timedelta(days=5)).sum()),
                buco_max_g=int(bd.max().days) if len(bd) else 0,
                salti_oltre_25=int((r.abs() > 0.25).sum()), salto_max=round(float(r.abs().max()), 4),
                ohlc=bool((df["high"] != df["low"]).any()), volume="volume" in df,
                settimane_dal_2000=int(len(c[c.index >= "2000-01-01"].resample("W-FRI").last().dropna())))


def controlla() -> pd.DataFrame:
    rows = []
    for n, (cl, fonte, cod, tipo, div) in {**LUNGHI, **CONTROLLO}.items():
        try:
            q = qualita(n, leggi(n))
        except Exception as e:  # noqa: BLE001
            q = dict(nome=n, errore=repr(e)[:120])
        rows.append(dict(classe=cl, fonte=fonte, codice=cod, prezzo=tipo, dividendo_annuo=div) | q)
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "qualita.csv", index=False)
    return out


def universo_hl() -> pd.DataFrame:
    rows = []
    d = CACHE / "hl"
    for x in json.loads((d / "perpDexs.json").read_text()):
        if not x:
            continue
        meta, ctx = json.loads((d / f"meta_{x['name']}.json").read_text())
        for a, cx in zip(meta["universe"], ctx):
            coin = a["name"]
            df, fu = leggi_hl(coin)
            b = coin.split(":")[1]
            rows.append(dict(dex=x["name"], coin=coin, base=b, classe=classe_hip3(coin), leva_etf=b in HIP3_LEVA,
                             delistato=bool(a.get("isDelisted")), leva_max=a.get("maxLeverage"),
                             candele_da=str(df.index[0].date()) if len(df) else None,
                             candele_a=str(df.index[-1].date()) if len(df) else None, giorni=len(df),
                             funding_da=str(fu.index[0].date()) if len(fu) else None, funding_giorni=int(len(fu)),
                             vol24h_musd=round(float(cx.get("dayNtlVlm") or 0) / 1e6, 2),
                             oi_musd=round(float(cx.get("openInterest") or 0) * float(cx.get("markPx") or 0) / 1e6, 2),
                             funding_ann_medio=round(float(fu.mean() * 365), 4) if len(fu) else None,
                             funding_ann_mediano=round(float(fu.median() * 365), 4) if len(fu) else None))
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "universo_hip3.csv", index=False)
    return out


def impronte() -> pd.DataFrame:
    """SHA-256 dei file in cache: la fase 2 controlla di usare gli stessi dati (o riporta lo scarto)."""
    rows = [dict(file=str(p.relative_to(CACHE)), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), byte=p.stat().st_size)
            for p in sorted(CACHE.rglob("*")) if p.is_file()]
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "dati_impronte.csv", index=False)
    return out


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    a = set(sys.argv[1:])
    if "--scarica" in a:
        for s in ("SPX", "OEX", "DJX", "XSP", "VIX"):
            scarica_cboe(s); time.sleep(2)
        for c in ("USD", "JPY", "GBP", "CHF", "AUD", "CAD"):
            scarica_ecb(c); time.sleep(2)
        scarica_kfrench()
        scarica_costituenti()
        for n, v in LUNGHI.items():
            if v[1] == "eia":
                scarica_eia(v[2]); time.sleep(3)
    if "--hl" in a:
        scarica_hl()
    if "--controlla" in a:
        print(controlla().to_string())
        if (CACHE / "hl" / "perpDexs.json").exists():
            u = universo_hl()
            print(u.groupby(["classe", "delistato"]).size())
        impronte()
