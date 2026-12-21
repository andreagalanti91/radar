"""TradFi strategie · SCARICAMENTO DEI DATI CHE RICHIEDONO LE CHIAVI (FRED, Tiingo) + Euribor BCE. DATI_CHIAVI.md.

Gira in un workflow GitHub con i Secret FRED_API_KEY e TIINGO_API_KEY (NON in questa sessione). Scrive i dati grezzi in una
cartella da caricare come artifact (mai nel repo: le condizioni di Tiingo e FRED-terze parti vietano la redistribuzione).
Le chiavi si leggono solo dall'ambiente, non si stampano e non si scrivono nei file; gli URL nei log sono senza chiave.

Uso:
  python3 -I scarica_chiavi.py --uscita DIR --piano                 conteggi e calendario (nessuna rete se il file dei
                                                                    costituenti è già in DIR o nella cache di research/tradfi)
  python3 -I scarica_chiavi.py --uscita DIR --fred --bce             tassi a breve (7 valute), Nasdaq-100, Nikkei; Euribor
  python3 -I scarica_chiavi.py --uscita DIR --tiingo [--max-simboli 450] [--pausa 75]
        prezzi giornalieri rettificati dei titoli entrati o usciti dall'S&P 500 dal 2000 (delistati compresi), a lotti
        rispettando il piano gratuito; riprende da dove si era fermato (simboli già in DIR/tiingo/prezzi si saltano).
Struttura di DIR: fred/<SERIE>.json, fred/info_<SERIE>.json, bce/euribor3m.csv, tiingo/supported_tickers.zip,
tiingo/mappa.csv, tiingo/prezzi/<ticker fja05680>.json, sp500_costituenti.csv, registro.csv (una riga per richiesta).
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
FRED = "https://api.stlouisfed.org/fred"
TIINGO = "https://api.tiingo.com/tiingo/daily"
TIINGO_ELENCO = "https://apimedia.tiingo.com/docs/tiingo/daily/supported_tickers.zip"
BCE = "https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA"
FJA = ("https://raw.githubusercontent.com/fja05680/sp500/master/"
       "S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv")
DAL = "2000-01-01"
INIZIO_PREZZI = "1998-01-01"            # 2 anni prima del primo evento: storia per i filtri e per il placebo
FINE = "2026-12-18"

# piano gratuito di Tiingo (da verificare sulla pagina dei prezzi al momento della creazione della chiave)
TIINGO_ORA, TIINGO_GIORNO, TIINGO_MESE_SIMBOLI = 50, 1000, 500

FRED_SERIE = ["IR3TIB01USM156N", "IRSTCI01USM156N", "IR3TIB01EZM156N", "IRSTCI01EZM156N", "IR3TIB01JPM156N",
              "IRSTCI01JPM156N", "IR3TIB01GBM156N", "IRSTCI01GBM156N", "IR3TIB01CHM156N", "IRSTCI01CHM156N",
              "IR3TIB01AUM156N", "IRSTCI01AUM156N", "IR3TIB01CAM156N", "IRSTCI01CAM156N",
              "NASDAQ100", "NIKKEI225"]


def _sessione():
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": "radarsignal-ricerca/1.0 (python-requests)"})
    return s


def _get(s, url, params=None, headers=None, tentativi=5, pausa=5.0):
    err = None
    for k in range(tentativi):
        try:
            r = s.get(url, params=params, headers=headers, timeout=120)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return r
            err = f"HTTP {r.status_code}"
            if r.status_code == 429:
                time.sleep(max(pausa, 60) * (k + 1))
                continue
        except Exception as e:  # noqa: BLE001
            err = type(e).__name__
        time.sleep(pausa * (2 ** k))
    raise RuntimeError(f"{url.split('?')[0]}: {err}")


def _registro(out: Path, fonte: str, cosa: str, esito: str) -> None:
    p = out / "registro.csv"
    nuovo = not p.exists()
    with p.open("a") as f:
        if nuovo:
            f.write("ora_utc,fonte,cosa,esito\n")
        f.write(f"{pd.Timestamp.now(tz='UTC').isoformat()},{fonte},{cosa},{esito}\n")


# ================================================================================================ FRED e BCE
def scarica_fred(out: Path) -> None:
    chiave = os.environ.get("FRED_API_KEY", "").strip()
    if not chiave:
        raise SystemExit("FRED_API_KEY mancante nell'ambiente")
    d = out / "fred"
    d.mkdir(parents=True, exist_ok=True)
    s = _sessione()
    for sid in FRED_SERIE:                      # 2 richieste per serie, 1 s di pausa (limite FRED: 120 al minuto)
        info = _get(s, f"{FRED}/series", dict(series_id=sid, api_key=chiave, file_type="json"))
        (d / f"info_{sid}.json").write_text(info.text)
        time.sleep(1.0)
        r = _get(s, f"{FRED}/series/observations",
                 dict(series_id=sid, api_key=chiave, file_type="json", observation_start="1985-01-01"))
        if r.status_code == 200:
            (d / f"{sid}.json").write_text(r.text)
            n = len(r.json().get("observations", []))
            _registro(out, "fred", sid, f"ok {n} osservazioni")
            print(f"[fred] {sid}: {n} osservazioni", flush=True)
        else:
            _registro(out, "fred", sid, f"HTTP {r.status_code}")
            print(f"[fred] {sid}: HTTP {r.status_code}", flush=True)
        time.sleep(1.0)


def scarica_bce(out: Path) -> None:
    d = out / "bce"
    d.mkdir(parents=True, exist_ok=True)
    r = _get(_sessione(), BCE, dict(format="csvdata", startPeriod="1994-01"))
    (d / "euribor3m.csv").write_bytes(r.content)
    _registro(out, "bce", "euribor3m", f"ok {len(r.content)} byte")


# ================================================================================================ Tiingo
def costituenti(out: Path) -> pd.DataFrame:
    p = out / "sp500_costituenti.csv"
    if p.exists() and not p.read_bytes()[:16].startswith(b"date,tickers"):   # copia rotta (es. pagina 404 salvata in cache)
        p.unlink()
    if not p.exists():
        loc = HERE.parent / "tradfi" / "cache" / "sp500_costituenti.csv"
        gz = HERE / "sp500_costituenti.csv.gz"   # copia versionata (licenza MIT): il file raw di fja05680 ha cambiato nome
        if gz.exists():
            import gzip
            p.write_bytes(gzip.decompress(gz.read_bytes()))
        elif loc.exists():
            p.write_bytes(loc.read_bytes())
        else:
            p.write_bytes(_get(_sessione(), FJA).content)
    return pd.read_csv(p)


def eventi(cst: pd.DataFrame) -> pd.DataFrame:
    sys.path.insert(0, str(HERE))
    import ts_regole as R
    return R.eventi_sp500(cst, DAL)


def ticker_tiingo(t: str) -> str:
    """fja05680 → Tiingo: senza il suffisso «-AAAAMM» dei ticker riusati, «.» → «-» (BRK.B → BRK-B), minuscolo."""
    base = t.split("-")[0] if ("-" in t and t.split("-")[-1].isdigit() and len(t.split("-")[-1]) == 6) else t
    return base.replace(".", "-").lower()


def elenco_tiingo(out: Path) -> pd.DataFrame:
    p = out / "tiingo" / "supported_tickers.zip"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_bytes(_get(_sessione(), TIINGO_ELENCO).content)
    z = zipfile.ZipFile(p)
    x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
    x["ticker"] = x["ticker"].astype(str).str.lower()
    return x


def mappa(ev: pd.DataFrame, el: pd.DataFrame | None) -> pd.DataFrame:
    """Un simbolo per ticker fja: la riga dell'elenco Tiingo (azioni USA) il cui intervallo di date copre gli eventi del
    ticker; altrimenti «senza corrispondenza» (resta escluso dalla fase 2b come «senza prezzi»)."""
    righe = []
    for t, g in ev.groupby("ticker"):
        tt = ticker_tiingo(t)
        d0, d1 = g["data"].min(), g["data"].max()
        esito, cand = "senza elenco", None
        if el is not None:
            c = el[(el["ticker"] == tt)]
            if "assetType" in c:
                c = c[c["assetType"].astype(str).str.lower().isin(["stock", "etf"]) | c["assetType"].isna()]
            if len(c):
                sd = pd.to_datetime(c["startDate"], errors="coerce")
                ed = pd.to_datetime(c["endDate"], errors="coerce")
                ok = c[(sd <= d0 + pd.Timedelta(days=30)) & (ed >= d1 - pd.Timedelta(days=30))]
                if len(ok) == 1:
                    esito, cand = "ok", ok.iloc[0]
                elif len(ok) > 1:
                    esito, cand = "ambiguo (prima riga)", ok.iloc[0]
                else:
                    esito = "date non coperte"
            else:
                esito = "senza corrispondenza"
        righe.append(dict(fja=t, tiingo=tt, primo_evento=str(d0.date()), ultimo_evento=str(d1.date()),
                          eventi=len(g), prova=bool((g["data"] >= "2018-01-01").any()), esito=esito,
                          inizio=None if cand is None else cand.get("startDate"),
                          fine=None if cand is None else cand.get("endDate")))
    m = pd.DataFrame(righe)
    # priorità: campione di prova (2018–2026) prima, poi sviluppo dal più recente
    return m.sort_values(["prova", "ultimo_evento"], ascending=[False, False]).reset_index(drop=True)


def piano(m: pd.DataFrame, max_simboli: int, pausa: float) -> str:
    n = len(m)
    np_ = int(m["prova"].sum())
    ore_lotto = max_simboli * pausa / 3600
    mesi = -(-n // max_simboli)
    return (f"titoli coinvolti negli eventi S&P 500 dal 2000: {n} (con eventi 2018–2026: {np_}); 1 richiesta per titolo.\n"
            f"Piano gratuito (da verificare): {TIINGO_ORA} richieste/ora, {TIINGO_GIORNO}/giorno, {TIINGO_MESE_SIMBOLI} "
            f"simboli diversi al mese.\nCon {max_simboli} simboli per lotto e {pausa:.0f} s fra le richieste: un lotto dura "
            f"~{ore_lotto:.1f} ore (2 lavori GitHub da 6 ore al più), {mesi} lotti in {mesi} mesi di calendario "
            f"(un lotto al mese per il limite dei simboli).\nCon un piano a pagamento per un mese (limiti più alti) "
            f"basterebbe ~1 giorno.")


def scarica_tiingo(out: Path, max_simboli: int, pausa: float, max_ore: float) -> None:
    chiave = os.environ.get("TIINGO_API_KEY", "").strip()
    if not chiave:
        raise SystemExit("TIINGO_API_KEY mancante nell'ambiente")
    ev = eventi(costituenti(out))
    el = elenco_tiingo(out)
    m = mappa(ev, el)
    d = out / "tiingo" / "prezzi"
    d.mkdir(parents=True, exist_ok=True)
    s = _sessione()
    fatti = 0
    t_inizio = time.time()
    esiti = {}
    for r in m.itertuples():
        f = d / f"{r.fja}.json"
        if f.exists() or r.esito in ("senza corrispondenza", "senza elenco"):
            continue
        if fatti >= max_simboli or (time.time() - t_inizio) / 3600 > max_ore:
            break
        resp = _get(s, f"{TIINGO}/{r.tiingo}/prices", dict(startDate=INIZIO_PREZZI, endDate=FINE, format="json"),
                    headers={"Authorization": f"Token {chiave}", "Content-Type": "application/json"}, pausa=pausa)
        fatti += 1
        if resp.status_code == 200:
            x = resp.json()
            f.write_text(json.dumps(x))
            copre = bool(x) and x[0]["date"][:10] <= r.primo_evento and x[-1]["date"][:10] >= r.ultimo_evento[:10]
            esiti[r.fja] = f"ok {len(x)} sedute" + ("" if copre else ", eventi non coperti")
        else:
            esiti[r.fja] = f"HTTP {resp.status_code}"
        _registro(out, "tiingo", r.fja, esiti[r.fja])
        print(f"[tiingo] {fatti:4d} {r.fja:10s} {esiti[r.fja]}", flush=True)
        time.sleep(pausa)
    m["scaricato"] = m["fja"].map(lambda t: (d / f"{t}.json").exists())
    m["esito_ultimo_giro"] = m["fja"].map(esiti)
    m.to_csv(out / "tiingo" / "mappa.csv", index=False)
    print(f"[tiingo] scaricati in questo giro: {fatti}; totale presenti: {int(m['scaricato'].sum())} su {len(m)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--uscita", required=True)
    ap.add_argument("--piano", action="store_true")
    ap.add_argument("--fred", action="store_true")
    ap.add_argument("--bce", action="store_true")
    ap.add_argument("--tiingo", action="store_true")
    ap.add_argument("--max-simboli", type=int, default=450)
    ap.add_argument("--pausa", type=float, default=75.0)
    ap.add_argument("--max-ore", type=float, default=5.5)
    a = ap.parse_args()
    out = Path(a.uscita)
    out.mkdir(parents=True, exist_ok=True)
    if a.piano:
        ev = eventi(costituenti(out))
        print(piano(mappa(ev, None), a.max_simboli, a.pausa))
    if a.fred:
        scarica_fred(out)
    if a.bce:
        scarica_bce(out)
    if a.tiingo:
        scarica_tiingo(out, a.max_simboli, a.pausa, a.max_ore)
