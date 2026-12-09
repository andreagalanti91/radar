"""w33_verifica · congelamento dei dati (PREREG.md sez. 3). Nessun rendimento calcolato qui.

Scrive in research/w33_verifica/dati/:
- btc.csv.gz : frame lungo BTC di W3.2 = short_lab.load_long(build_features(load_all())) (Bitstamp 2014–2017-08, Binance
               2017-08 → 2019-08, frame del tool dal 2019-09; flusso proxy CVD spot prima di pf14z), come tp_capitolazione
               e dwell_time
- eth.csv.gz : build_features(load_asset("ETH")) (stessa costruzione del segnale reale ETH, dal 2019-09)
- btc_1h.csv.gz, eth_1h.csv.gz : candele orarie spot Binance (copia di research/dwell_time/dati/*_1h.csv.gz, fino al
               2026-12-06 23:00) completate fino al taglio con l'API pubblica data-api.binance.vision (stesso mercato)
- log.txt    : fonti, date, righe, ultima chiusura, giorni provvisori OKX, ore mancanti.
Taglio: CUT=AAAA-MM-GG (predefinito 2026-12-07, "dati al 07/12/2026" della revisione esterna).
SRC=<cartella> = CSV di data/ esportati da un ramo più aggiornato (data/ locale ferma al 02/12): data/ non viene mai scritta.
Uso: SRC=<cartella> python3 research/w33_verifica/dati.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[1]
D = QUI / "dati"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "short_w2"))
import radar.data as RD  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
import short_lab  # noqa: E402

if os.environ.get("SRC"):
    RD.DATA_DIR = Path(os.environ["SRC"])
CUT = pd.Timestamp(os.environ.get("CUT", "2026-12-07"))
API = "https://data-api.binance.vision/api/v3/klines"


def provvisori(name: str) -> str:
    p = RD.DATA_DIR / f"{name}.csv"
    if not p.exists():
        return f"{name}: file assente"
    x = pd.read_csv(p, index_col=0, parse_dates=True)
    if "source" not in x:
        return f"{name}: nessuna colonna source"
    x = x[(x.index <= CUT) & (x.index > CUT - pd.Timedelta(days=60))]
    ok = x.index[x["source"].astype(str).str.lower().eq("okx")]
    return f"{name}: {len(ok)} giorni provvisori OKX" + (f" ({ok[0].date()} → {ok[-1].date()})" if len(ok) else "")


def orarie(asset: str) -> tuple[pd.DataFrame, str]:
    x = pd.read_csv(ROOT / "research" / "dwell_time" / "dati" / f"{asset}_1h.csv.gz", index_col=0)
    x.index = pd.to_datetime(x.index, format="mixed")
    x = x[["open", "high", "low", "close"]].astype(float)
    fine = CUT + pd.Timedelta(hours=23)
    nota = "solo dwell_time"
    if x.index[-1] < fine:
        start = int((x.index[-1] + pd.Timedelta(hours=1)).timestamp() * 1000)
        url = f"{API}?symbol={asset}USDT&interval=1h&startTime={start}&endTime={int(fine.timestamp() * 1000)}&limit=1000"
        with urllib.request.urlopen(url, timeout=30) as r:
            rows = json.loads(r.read().decode())
        add = pd.DataFrame([[float(v) for v in r_[1:5]] for r_ in rows], columns=["open", "high", "low", "close"],
                           index=pd.to_datetime([r_[0] for r_ in rows], unit="ms"))
        x = pd.concat([x, add])
        nota = f"dwell_time + API {len(add)} ore"
    x = x[~x.index.duplicated(keep="last")].sort_index()
    x = x[x.index <= fine]
    return x, nota


def main() -> None:
    D.mkdir(exist_ok=True)
    log = [f"Congelamento {pd.Timestamp.utcnow():%Y-%m-%d %H:%M} UTC · taglio {CUT.date()} · fonte {RD.DATA_DIR}"]
    fb = build_features(load_all())
    fb = fb[fb["close"].notna() & (fb.index <= CUT)]
    fl = short_lab.load_long(fb)
    fl = fl[fl["close"].notna() & (fl.index <= CUT)]
    fe = build_features(load_asset("ETH"))
    fe = fe[fe["close"].notna() & (fe.index <= CUT)]
    for name, x in (("btc", fl), ("eth", fe)):
        x.to_csv(D / f"{name}.csv.gz")
        gap = pd.date_range(x.index[0], x.index[-1]).difference(x.index)
        log.append(f"{name}: {x.index[0].date()} → {x.index[-1].date()} · {len(x)} righe · ultima chiusura "
                   f"{float(x['close'].iloc[-1]):,.2f} · giorni mancanti {len(gap)}")
        if x.index[-1] < CUT:
            log.append(f"ATTENZIONE: {name} finisce prima del taglio {CUT.date()}: dichiararlo")
    for a in ("BTC", "ETH"):
        h, nota = orarie(a)
        h.to_csv(D / f"{a.lower()}_1h.csv.gz")
        miss = pd.date_range(h.index[0], h.index[-1], freq="h").difference(h.index)
        log.append(f"{a.lower()}_1h: {h.index[0]} → {h.index[-1]} · {len(h)} ore · mancanti {len(miss)} · {nota}")
    for n in ("perp", "funding", "eth_perp", "eth_funding"):
        log.append(provvisori(n))
    (D / "log.txt").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
