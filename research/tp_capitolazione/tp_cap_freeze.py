"""tp_capitolazione · congelamento dei dati (PREREG.md sez. 3). Solo lettura di data/ e research/short_w2/data: nessun download,
nessun rendimento. Scrive in research/tp_capitolazione/data/:
- btc_repo.csv.gz : radar.features.build_features(radar.data.load_all()) (frame del tool, spot Binance dal 2019-09)
- btc_long.csv.gz : research/short_w2/short_lab.load_long(btc_repo) (Bitstamp/Binance prima del 2019-09, proxy CVD spot del flusso)
- eth.csv.gz      : build_features(radar.data.load_asset("ETH")) (stessa costruzione del segnale reale ETH)
- btc_1h.csv.gz   : data/spot_1h.csv (dal 2022-02), solo per la parte descrittiva
- freeze_log.txt  : date, righe, ultima chiusura, giorni provvisori (fonte OKX) negli ultimi 60 giorni.
Taglio: ultima candela giornaliera CHIUSA (data < oggi UTC), oppure CUT=AAAA-MM-GG da ambiente.
Uso: python3 tp_cap_freeze.py"""
from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
D = HERE / "data"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research" / "short_w2"))
import radar.data as RD  # noqa: E402
from radar.data import load_all, load_asset  # noqa: E402
from radar.features import build_features  # noqa: E402
import short_lab  # noqa: E402

# Deviazione 1 (RISULTATI.md): SRC = cartella con i CSV di data/ esportati da un ramo git più aggiornato (data/ locale ferma
# al 02/12); radar.data legge DATA_DIR al momento della chiamata, quindi basta reindirizzarla. data/ non viene toccata.
if os.environ.get("SRC"):
    RD.DATA_DIR = Path(os.environ["SRC"])
DATA_DIR = RD.DATA_DIR

CUT = pd.Timestamp(os.environ.get("CUT") or (pd.Timestamp.utcnow().tz_localize(None).normalize() - pd.Timedelta(days=1)))


def prov(name: str) -> str:
    p = DATA_DIR / f"{name}.csv"
    if not p.exists():
        return f"{name}: file assente"
    x = pd.read_csv(p, index_col=0, parse_dates=True)
    if "source" not in x:
        return f"{name}: nessuna colonna source"
    x = x[(x.index <= CUT) & (x.index > CUT - pd.Timedelta(days=60))]
    ok = x.index[x["source"].astype(str).str.lower().eq("okx")]
    return f"{name}: {len(ok)} giorni provvisori OKX" + (f" ({ok[0].date()} → {ok[-1].date()})" if len(ok) else "")


def main() -> None:
    D.mkdir(exist_ok=True)
    log = [f"Congelamento {pd.Timestamp.utcnow():%Y-%m-%d %H:%M} UTC · taglio {CUT.date()} · fonte {DATA_DIR}"]
    fb = build_features(load_all())
    fb = fb[fb["close"].notna() & (fb.index <= CUT)]
    fl = short_lab.load_long(fb)
    fl = fl[fl["close"].notna() & (fl.index <= CUT)]
    fe = build_features(load_asset("ETH"))
    fe = fe[fe["close"].notna() & (fe.index <= CUT)]
    h = pd.read_csv(DATA_DIR / "spot_1h.csv", index_col=0, parse_dates=True)
    h = h[h.index < CUT + pd.Timedelta(days=1)]
    for name, x in (("btc_repo", fb), ("btc_long", fl), ("eth", fe), ("btc_1h", h)):
        x.to_csv(D / f"{name}.csv.gz")
        extra = ""
        if "pf14z" in x:
            v = x["pf14z"].dropna()
            extra = f" · pf14z {v.index[0].date()} → {v.index[-1].date()}"
        if "funding" in x:
            v = x["funding"].dropna()
            extra += f" · funding {v.index[0].date()} → {v.index[-1].date()}" if len(v) else " · funding assente"
        log.append(f"{name}: {x.index[0]} → {x.index[-1]} · {len(x)} righe · ultima chiusura {float(x['close'].iloc[-1]):,.2f}{extra}")
    for n in ("perp", "funding", "eth_perp", "eth_funding"):
        log.append(prov(n))
    gap = pd.date_range(fb.index[0], fb.index[-1]).difference(fb.index)
    log.append(f"giorni mancanti btc_repo: {len(gap)}" + (f" (primo {gap[0].date()})" if len(gap) else ""))
    gap = pd.date_range(fe.index[0], fe.index[-1]).difference(fe.index)
    log.append(f"giorni mancanti eth: {len(gap)}" + (f" (primo {gap[0].date()})" if len(gap) else ""))
    (HERE / "freeze_log.txt").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
