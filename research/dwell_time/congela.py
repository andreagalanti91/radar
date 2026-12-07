"""dwell_time · congelamento dei frame giornalieri di W3.2 (PREREG.md sez. 3 e 12). Solo lettura di data/ e
research/short_w2/data: nessun download, nessun rendimento. Scrive in research/dwell_time/dati/:
- w32_btc.csv.gz : frame lungo BTC = research/short_w2/short_lab.load_long(build_features(load_all())) (Bitstamp 2014–2017-08,
                   Binance 2017-08 → 2019-08, frame del tool dal 2019-09; flusso proxy CVD spot prima di pf14z)
- w32_eth.csv.gz : build_features(load_asset("ETH")) (stessa costruzione del segnale reale ETH, dal 2019-09)
- congela_log.txt: date, righe, ultima chiusura, giorni provvisori OKX negli ultimi 60 giorni.
Taglio: ultima candela giornaliera CHIUSA (ieri UTC) oppure CUT=AAAA-MM-GG. SRC=<cartella> legge i CSV di data/ da un'altra
cartella (es. esportati da un ramo più aggiornato): data/ non viene mai scritta. Ogni uso di SRC va dichiarato in RISULTATI.md.
Uso: python3 research/dwell_time/congela.py
"""
from __future__ import annotations

import os
import sys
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
CUT = pd.Timestamp(os.environ.get("CUT") or (pd.Timestamp.utcnow().tz_localize(None).normalize() - pd.Timedelta(days=1)))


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


def main() -> None:
    D.mkdir(exist_ok=True)
    log = [f"Congelamento {pd.Timestamp.utcnow():%Y-%m-%d %H:%M} UTC · taglio {CUT.date()} · fonte {RD.DATA_DIR}"]
    fb = build_features(load_all())
    fb = fb[fb["close"].notna() & (fb.index <= CUT)]
    fl = short_lab.load_long(fb)
    fl = fl[fl["close"].notna() & (fl.index <= CUT)]
    fe = build_features(load_asset("ETH"))
    fe = fe[fe["close"].notna() & (fe.index <= CUT)]
    for name, x in (("w32_btc", fl), ("w32_eth", fe)):
        x.to_csv(D / f"{name}.csv.gz")
        log.append(f"{name}: {x.index[0].date()} → {x.index[-1].date()} · {len(x)} righe · ultima chiusura "
                   f"{float(x['close'].iloc[-1]):,.2f}")
        gap = pd.date_range(x.index[0], x.index[-1]).difference(x.index)
        log.append(f"  giorni mancanti: {len(gap)}" + (f" (primo {gap[0].date()})" if len(gap) else ""))
    if fl.index[-1] < CUT or fe.index[-1] < CUT:
        log.append(f"ATTENZIONE: i frame finiscono prima del taglio {CUT.date()} (data/ non aggiornata): dichiararlo")
    for n in ("perp", "funding", "eth_perp", "eth_funding"):
        log.append(provvisori(n))
    (D / "congela_log.txt").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
