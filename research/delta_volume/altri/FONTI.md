# Fonti per il delta volume multi-exchange e le liquidazioni storiche (BTC) — verificate il 2026-12-06

Conclusione: per il **delta al minuto** ci sono due archivi pubblici puliti oltre a Binance: **Bybit dal 2020-03-25** e
**OKX dal 2021-10-01** (lato del taker presente; OKX senza lato fino al 2021-11). Per le **liquidazioni** non esiste uno
storico pubblico continuo dal 2020: ci sono Binance coin-margined 2023-06 → 2024-10, Gate dal 2025-11 circa e la nostra
raccolta dal 2026-10-30. Dal 2020 al 2023-06 e dal 2024-10 al 2025-11 non c'è nulla di pubblico e gratuito.

Tutto è stato scaricato da questo sandbox (non dagli USA). Nessun login, nessuna chiave, User-Agent di default
(`Python-urllib`, curl per le prove). Coinalyze: chiave non presente nell'ambiente, non usato.

## A. Delta volume al minuto

Colonne comuni (`bybit_1m.csv.gz`, `okx_1m.csv.gz`): `t` (unix s, inizio minuto UTC), `close` (ultimo prezzo del minuto),
`vol_usd`, `buy_usd` (acquisti del taker), `delta_usd` = buy − sell = 2·buy − vol, `n` (numero trade).
I minuti senza trade non ci sono (non si inventano). Valori in USDT arrotondati al dollaro.

| Fonte | Periodo | Risoluzione | Completezza | Limiti |
|---|---|---|---|---|
| Bybit `public.bybit.com/trading/BTCUSDT/` (perp lineare USDT) | 2020-03-25 → ultimo file pubblicato (2026-12-03 23:59 UTC) | trade singoli → 1 min | 2445 giorni su 2445, nessun buco > 1 h; 3.491.564 minuti (il 2020 ha minuti senza trade: 376.936 su ~402.000); file 65,9 MB | file pubblicati con 1–3 giorni di ritardo (il 06/12 l'ultimo era il 03/12: **il 05/12 non è ancora coperto**); 2020 poco liquido (minuti senza trade); grezzi ~92 GB in totale (fino a 400 MB al giorno nel 2026): si scaricano, si aggregano e si cancellano |
| OKX archivio "Historical data" `static.okx.com/cdn/okex/traderecords/trades/daily/...` (BTC-USDT-SWAP) | 2021-10-01 → ieri (2026-12-05 15:59 UTC) | trade singoli → 1 min | 1892 giorni su 1892 (2021-09-30 16:00 → 2026-12-05 15:59 UTC), 2.721.601 minuti; buchi > 1 h nel file sorgente: 2021-10-25 04:00 (5 h), 2021-11-27 07:00 (2 h), 2022-01-11 13:00 (3 h), 2022-04-21 03:00 (1 h), 2022-12-18 18:50 (10 h), 2022-12-22 16:00 (12 h); file 53,4 MB | **giorno del file in UTC+8** (file AAAA-MM-GG = 16:00 UTC del giorno prima → 16:00 UTC); `size` in contratti (1 = 0,01 BTC); **2021-10-01 → 2021-10-31 16:00 UTC (file del 2021-10-01 … 2021-10-31; 45.607 minuti) ogni trade compare due volte (BUY e SELL) e il lato del taker non è ricavabile: lì `buy_usd`/`delta_usd` sono vuoti, il volume è giusto**; fino al 2022-06 lati in maiuscolo (normalizzati); 2020 e 2021-01→09 assenti (404) |
| Binance (altro agente, `research/delta_volume/dati/`) | — | — | — | non toccato qui |

Verifiche fatte:
- OKX 2026-12-05 04:15–04:35: volume al minuto identico (scarto 0,000%) alle candele ufficiali `/market/history-candles`
  (`volCcyQuote`); acquisti/vendite taker a 5 minuti identici a `/rubik/stat/taker-volume-contract`. Il lato è quello del taker.
- OKX 2021-10-01 e 2024-01-01, primo minuto: somma `size` (dopo togliere i doppioni) = volume in contratti della candela (3589 e 3595).
- Bybit: API REST bloccata da qui (403 CloudFront per paese), quindi nessun confronto con le candele; controllo interno:
  correlazione delta/volume con il rendimento del minuto positiva in ogni anno (correlazione di rango 0,49 nel 2020, 0,57–0,65 dal 2021; OKX 0,55–0,59), quota acquisti ~0,50.
- Confronto fra sedi (minuti in comune, 2.719.161): scarto mediano del prezzo di chiusura 0,03% (p99,9 0,15%: nessun
  disallineamento di orario); rapporto volumi Bybit/OKX 0,8–1,1 per anno; correlazione del delta giornaliero 0,67–0,86,
  del delta al minuto 0,66.
- Controlli per giorno in `raw/log_bybit.csv` / `raw/log_okx.csv`: trade, minuti con trade, minuti fuori dal giorno,
  lati sconosciuti, volume, min/max prezzo.

Altri exchange dello screenshot (non scaricati qui): Binance (altro agente); Coinbase (spot, trade pubblici solo recenti via
API, nessun archivio); Bitget/Gate/Hyperliquid/Deribit: trade storici solo per paginazione dell'API (centinaia di migliaia di
richieste dal 2020) o archivi a pagamento / requester-pays (Hyperliquid S3) → non puliti, esclusi.

## B. Liquidazioni orarie (`liq_1h.csv`)

Colonne: `t` (inizio ora UTC), `long_liq_usd` (long liquidati), `short_liq_usd` (short liquidati), `n` (eventi), `fonte`.
Una riga per ora e per fonte: **non sommare fonti diverse senza controllare che coprano le stesse ore.**
Righe a zero solo dove la fonte è completa e l'ora è coperta; ore assenti = non coperte.

| Fonte (`fonte`) | Periodo | Risoluzione | Completezza | Limiti |
|---|---|---|---|---|
| `binance_cm_BTCUSD_PERP` — data.binance.vision `futures/cm/daily/liquidationSnapshot/BTCUSD_PERP` | 2023-06-25 → 2024-10-14 | evento (ms) → 1 h | 472 giorni su 478; mancano 2023-09-09, 09-23, 09-25, 2024-06-01, 06-11, 06-12 | solo coin-margined (mercato piccolo rispetto a USDT-M); "snapshot" = al massimo 1 ordine al secondo, quindi **sottostima** nelle cascate; 1 contratto = 100 USD; righe identiche ripetute contate una volta. Per USDT-M (`futures/um`) il dataset **non esiste** nell'archivio |
| `gate_BTC_USDT` — `api.gateio.ws/api/v4/futures/usdt/liq_orders` | 2025-11-01 → oggi | evento (s) → 1 h | completa nelle ore interrogate (finestre di 1 h, spezzate se toccano 1000 righe) | l'API conserva circa 13 mesi (2025-10 vuoto, 2025-11-15 presente): **lo storico va salvato ora o si perde**; Gate è una quota piccola del mercato |
| `radar_okx` — nostra raccolta `data/liq_events/` (OKX `public/liquidation-orders`, paginata) | 2026-11-10 19:00 → 2026-12-06 | evento (ms) → 1 h | completa salvo pause di raccolta > 20 h (nessuna trovata) | l'API OKX conserva < 24 h: se il workflow si ferma un giorno, il buco è definitivo |
| `radar_okx_csv_parziale` — `data/liquidations.csv` | 2026-10-30 15:00 → 2026-11-10 18:00 | evento → 1 h | **parziale** | nelle ore in comune con `liq_events` contiene solo ~26% dei dollari (1264 M$ contro 324 M$; 191 ore su 588 sotto la metà, es. 2026-12-05 ore 04: 5 eventi contro 203). Usato solo prima di `liq_events`, solo ore con eventi |
| `radar_deribit`, `radar_dydx`, `radar_kraken`, `radar_lighter` | dal 2026-11-11 | evento → 1 h | finestra corta (Deribit 2 h, dYdX ~1000 trade, Kraken/Lighter 100 trade) | solo ore con eventi: zero non distinguibile da buco |

Buchi (nessuna fonte pubblica gratuita): **2020-01 → 2023-06-24**, **2024-10-15 → 2025-11-01** (ore senza alcuna fonte),
e Binance USDT-M / Bybit sempre (le due sedi più grandi: niente archivio pubblico, API non raggiungibili dagli USA).
Fonti valutate e scartate: Binance `allForceOrders` (dismesso), Bybit/Binance WebSocket (solo dal vivo), Kraken Futures
`api/history/v3/market/PF_XBTUSD/executions` (ha `orderType=Liquidation` e storico dal 2021, ma va paginato trade per trade:
fattibile solo per finestre brevi), Deribit `history.deribit.com` (flag `liquidation` sui trade dal 2018, stessa paginazione
trade per trade: ~10^5 richieste per coprire il periodo), Coinglass/Hyperdash/CryptoQuant (termini d'uso o a pagamento),
Hyperliquid S3 (requester-pays, serve un account AWS). In RESEARCH.md (studio 03/11) il proxy delle liquidazioni usato
finora è il calo di open interest Binance a 5 minuti.

## Finestra 2026-12-05 04:15–04:35 UTC (valori al minuto)

Bybit non coperto (file del 05/12 non ancora pubblicato il 06/12 alle 10 UTC: rilanciare `scarica_bybit.py` nei prossimi giorni,
riprende da dove era). OKX (delta in milioni di USD) e liquidazioni disponibili (migliaia di USD; l = long liquidati,
s = short liquidati; Gate da API = identico alla raccolta del radar in questa finestra):

| min | close OKX | vol M$ | buy M$ | delta M$ | Gate l | Gate s | OKX l | OKX s | Deribit l |
|---|---|---|---|---|---|---|---|---|---|
| 04:15 | 44586.6 | 6.71 | 2.78 | −1.15 | 6 | 0 | 0 | 0 | 0 |
| 04:16 | 44540.3 | 10.72 | 2.95 | −4.82 | 5 | 0 | 8 | 0 | 0 |
| 04:17 | 44622.6 | 5.10 | 3.03 | +0.96 | 0 | 0 | 0 | 0 | 0 |
| 04:18 | 44406.4 | 15.94 | 3.94 | −8.05 | 476 | 0 | 87 | 0 | 0 |
| 04:19 | 44385.0 | 13.65 | 4.45 | −4.76 | 1 | 0 | 55 | 0 | 0 |
| 04:20 | 44363.3 | 6.44 | 2.81 | −0.82 | 0 | 0 | 1 | 0 | 0 |
| 04:21 | 44342.8 | 3.34 | 1.82 | +0.30 | 0 | 0 | 0 | 0 | 0 |
| 04:22 | 44439.0 | 5.49 | 2.50 | −0.49 | 0 | 0 | 0 | 0 | 0 |
| 04:23 | 44395.2 | 4.05 | 1.46 | −1.13 | 0 | 1 | 0 | 0 | 0 |
| 04:24 | 44458.5 | 4.06 | 1.93 | −0.19 | 0 | 0 | 0 | 0 | 0 |
| 04:25 | 44661.8 | 11.63 | 8.80 | +5.96 | 0 | 1 | 0 | 400 | 0 |
| 04:26 | 44543.0 | 5.97 | 1.92 | −2.13 | 0 | 0 | 0 | 0 | 0 |
| 04:27 | 44731.9 | 25.55 | 16.66 | +7.78 | 0 | 163 | 0 | 191 | 100 |
| 04:28 | 44817.8 | 9.70 | 5.82 | +1.93 | 0 | 13 | 0 | 86 | 50 |
| 04:29 | 44829.3 | 22.04 | 12.93 | +3.81 | 0 | 0 | 0 | 349 | 0 |
| 04:30 | 44724.9 | 13.39 | 3.74 | −5.91 | 0 | 0 | 0 | 0 | 0 |
| 04:31 | 44696.1 | 8.08 | 3.12 | −1.85 | 8 | 0 | 0 | 0 | 0 |
| 04:32 | 44570.1 | 8.37 | 2.97 | −2.43 | 0 | 0 | 118 | 0 | 0 |
| 04:33 | 44716.3 | 6.58 | 4.75 | +2.92 | 0 | 3 | 2 | 0 | 200 |
| 04:34 | 44703.3 | 5.56 | 2.27 | −1.03 | 0 | 0 | 0 | 0 | 250 |
| 04:35 | 44754.8 | 4.97 | 2.91 | +0.85 | 0 | 0 | 0 | 0 | 150 |

Totali finestra: Gate long 497 k$, short 183 k$; OKX long 271 k$, short 1.026 k$; Deribit long 750 k$ (dYdX, Kraken,
Lighter: nulla). Binance e Bybit: nessuna fonte. Lettura: liquidazioni long alle 04:18–04:19 con il delta più negativo
(−8,05 M$), poi squeeze di short 04:25–04:29 con delta positivo (+5,96 / +7,78 M$).

## File

- `scarica_bybit.py`, `scarica_okx.py`: scaricano, aggregano, cancellano il grezzo; ripresa per giorno (`raw/giorni/`,
  `raw/okx_giorni/`); `--unisci` crea il file finale. Eseguire con `python3 -I`.
- `scarica_liq.py [--ref origin/<ramo>]`: ricostruisce `liq_1h.csv` (cache in `raw/binance_cm/`, `raw/gate/`).
- `test_altri.py`: test puri senza rete (`python3 -m unittest discover -s research/delta_volume/altri -p 'test_*.py'`).
- `raw/` è in `.gitignore`.
