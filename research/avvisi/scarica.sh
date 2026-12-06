#!/usr/bin/env bash
# Scarica i klines 1h Binance spot mancanti nei dati locali: ETHUSDT 2021-01 -> 2026-12-02 e BTCUSDT 2021-01 -> 2022-01
# (data/spot_1h.csv parte dal 01/02/2022). Archivio pubblico data.binance.vision (mensili; novembre e dicembre 2026 giornalieri).
set -u
cd "$(dirname "$0")" && mkdir -p dati/raw && cd dati/raw
B=https://data.binance.vision/data/spot
for s in ETHUSDT BTCUSDT; do for y in 2021 2022 2023 2024 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  [ "$s" = BTCUSDT ] && [ "$y$m" -gt 202201 ] && continue; [ "$y$m" -gt 202610 ] && continue
  f=$s-1h-$y-$m.zip; [ -f "$f" ] || curl -sf -O "$B/monthly/klines/$s/1h/$f" || echo "manca $f"
done; done; done
for d in $(seq -w 1 30) ; do f=ETHUSDT-1h-2026-11-$d.zip; [ -f "$f" ] || curl -sf -O "$B/daily/klines/ETHUSDT/1h/$f" || echo "manca $f"; done
for d in 01 02; do f=ETHUSDT-1h-2026-12-$d.zip; [ -f "$f" ] || curl -sf -O "$B/daily/klines/ETHUSDT/1h/$f" || echo "manca $f"; done
