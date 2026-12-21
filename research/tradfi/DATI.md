# TradFi · dati, condizioni d'uso, universo e qualità (fase 1, 21/12/2026)

Solo dati e conteggi: **nessun rendimento di variante calcolato o letto**. Script: `tf_dati.py` (scarica, legge, controlla).
I dati grezzi stanno solo nella cache (`TF_CACHE`, predefinita `research/tradfi/cache/`, ignorata da git): diverse fonti vietano
la redistribuzione, quindi **nel repo vanno solo metadati** (`qualita.csv`, `universo_hip3.csv`, `dati_impronte.csv` con lo
SHA-256 di ogni file, che la fase 2 ricontrolla). Taglio: venerdì 18/12/2026 (`END`).

## 1. Fonti e condizioni d'uso (lette il 21/12/2026)
Accesso senza chiave, User-Agent predefinito di python-requests (nessun browser finto), una richiesta per serie con pause.

| fonte | cosa | condizioni | uso qui |
|---|---|---|---|
| Cboe, file «daily prices» (cdn.cboe.com) | SPX dal 1975, OEX dal 1983, DJX dal 1997 (chiusura); XSP dal 2009 (OHLC, = SPX/10); VIX | Termini Cboe: «view, print and download one copy of the Materials for your personal non-commercial use», niente redistribuzione | ricerca personale, una copia in cache, non nel repo |
| EIA (eia.gov, pagine «View History» giornaliere) | Brent dal 1987, WTI dal 1986, gasolio NY Harbor dal 1986 (spot) | «U.S. government publications are in the public domain» | libero; si cita la fonte |
| BCE (data-api.ecb.europa.eu) | cambi di riferimento EUR/USD, JPY, GBP, CHF, AUD, CAD dal 04/01/1999 | riuso gratuito con citazione della fonte; le trasformazioni (qui i cambi incrociati contro USD) vanno dichiarate | dichiarate qui |
| Kenneth French Data Library | 12 settori USA giornalieri (pesi di capitalizzazione, rendimento totale) e mercato USA (Mkt-RF + RF) dal 1926 | «we allow others to use it as academics would, to produce summary statistics, charts, and figures. We do not allow redistribution of the data in any form» | solo statistiche di ricerca; **mai nel repo né nel tool dal vivo** |
| Hyperliquid (api.hyperliquid.xyz/info) | `perpDexs`, `metaAndAssetCtxs` per dex, candele 1d, funding orario | API pubblica documentata; limite 1.200 di peso al minuto per IP (info 20, funding +1 ogni 20 righe) | pause 1,5 s; funding solo per i mercati vivi con volume a 24 ore ≥ 1 M$ |
| github.com/fja05680/sp500 (file raw) | appartenenza storica all'S&P 500 dal 1996 (1.338 date, 1.196 ticker dal 2000, 693 non più nell'indice) | licenza MIT | solo l'universo delle azioni |

### 1.1 Fonti scartate
- **FRED** (fredgraph.csv): le condizioni dicono «Don't do any data mining, scraping or extraction of FRED data»; l'accesso
  programmato è previsto con la chiave gratuita dell'API. Tre serie scaricate per prova (WTI, Brent, gas) sono state cancellate e
  non si usano. **Con una chiave FRED gratuita** si aggiungerebbero Nasdaq-100 (dal 1986), Nikkei 225 e i cambi H.10 dal 1971.
- **Yahoo Finance**: le condizioni vietano l'accesso automatico senza permesso scritto; da qui risponde 429. (Gli studi precedenti
  — multi_asset, w32_asset2/azioni — l'hanno usato: quei file non si riusano qui.)
- **Stooq**: il server chiude la connessione TLS. **Dukascopy**: 429. **Alpha Vantage, Tiingo, FMP, EODHD, Nasdaq Data Link**:
  serve una chiave. **Cboe NDX**: 403.

### 1.2 Buchi dell'universo (dichiarati, non sostituiti)
Nasdaq-100, Nikkei, KOSPI 200, Nifty, indici europei, oro, argento, rame, platino, palladio e gas non hanno storia lunga da una
fonte utilizzabile senza chiave. Per loro esistono solo i perp HIP-3 (§2), troppo brevi per un test.

### 1.3 Azioni singole
Nessuna fonte di prezzi utilizzabile: Yahoo è escluso dalle condizioni e una prova senza i titoli usciti dall'indice avrebbe il
bias di sopravvivenza (lo stesso fja05680 avverte: «if you want to backtest stocks, you are going to need to purchase data»).
Servono prezzi giornalieri rettificati **con i delistati** (693 ticker usciti dall'S&P 500 dal 2000). Opzioni da chiedere
all'utente: Norgate o EODData (a pagamento, con i delistati), Tiingo o EODHD (chiave gratuita o economica; copertura dei
delistati da verificare). Con una fonte, i file vanno in `cache/azioni/<TICKER>.csv` (open, high, low, close, volume rettificati)
e la classe gira senza toccare il codice; senza, i 3 test delle azioni restano nella famiglia di Holm con p = 1.

## 2. Perp HIP-3 (Hyperliquid)
Dex elencati da `perpDexs`: xyz, flx, vntl, hyna, km, abcd, cash, para, mkts, io. Una riga per mercato (delistati compresi) in
`universo_hip3.csv`: classe (mappa a mano in `tf_dati.HIP3_CLASSI`; il resto = azione), ETF a leva segnati, date delle candele,
volume e open interest a 24 ore, funding annuo medio e mediano.

### 2.1 Riassunto (21/12/2026)
353 mercati, 156 delistati (senza candele dall'API), **197 vivi** (xyz 136, para 34, io 26, mkts 1; alcuni sottostanti su più dex; flx, vntl, hyna, km, abcd e
cash senza mercati vivi). Storia: mediana 148 giorni, massimo 435 (xyz:XYZ100 dal 13/10/2025).

| classe (vivi) | mercati | prima candela | candela mediana | volume 24 h (M$) | con funding | funding annuo mediano |
|---|---|---|---|---|---|---|
| azione | 142 | 12/11/2025 | 23/07/2026 | 1.367 | 69 | +8,3% |
| etf (10 a leva) | 25 | 29/01/2026 | 15/09/2026 | 181 | 7 | +6,7% |
| indice (XYZ100, SP500, JP225, KR200, NIFTY) | 5 | 13/10/2025 | 09/04/2026 | 739 | 3 | +4,4% |
| materia prima (oro, argento, WTI, Brent, gas, rame, platino, palladio, gasolio) | 9 | 22/12/2025 | 21/01/2026 | 212 | 7 | +6,3% |
| valuta (EUR, JPY, GBP) | 3 | 23/12/2025 | 23/12/2025 | 8 | 2 | −1,0% |
| privata / pre-IPO, tassi, volatilità, indici crypto | 13 | 2026 | — | 18 | 4 | — |

Funding positivo = pagato dai long. Petrolio in senso opposto: Brent −24%, WTI (xyz:CL) −16% annuo medio (pagato dagli short).
Con questa storia nessun mercato HIP-3 ha 60 settimane dopo la SMA 40: **solo descrittivo**; la corrispondenza con le classi
a storia lunga è parziale (SP500 ↔ SPX; BRENTOIL ↔ Brent; EUR, JPY, GBP ↔ BCE; i settori Fama-French corrispondono solo in parte
agli ETF HIP-3: SMH, XLE, XBI, KRE).
- Candele giornaliere UTC 7 giorni su 7 con volume (unità e dollari); **nessun flusso taker** ricostruibile dall'API pubblica
  (le candele non separano acquisti e vendite aggressivi; `recentTrades` copre solo le ultime operazioni): W3.2 completa non è
  applicabile, V sì (volume con segno).
- Funding orario: pagine da 500 righe; sommato per giorno. Scaricato solo per i mercati vivi con volume a 24 ore ≥ 1 M$ (peso
  dell'API); gli altri hanno solo le candele.
- Il primo mercato TradFi di xyz risale all'autunno 2025: **meno di 60 settimane** di storia, quindi la SMA 40 settimane lascia al
  più ~20 settimane di segnali: solo descrittivo.

## 3. Controlli di qualità (`qualita.csv`)
Per serie: inizio, fine, righe, prezzi ≤ 0, buchi oltre 5 giorni, salti giornalieri oltre il 25% (lezione 16), OHLC, volume.
- Indici Cboe: nessun prezzo ≤ 0, nessun salto oltre il 25% (massimo −20,5% / −20,9% il 19/10/1987); buchi oltre 5 giorni: 11/09/2001
  (tutti) e un giorno mancante di OEX a settembre 2009.
- Valute BCE: nessun buco oltre 5 giorni; salto massimo USDCHF −13,9% (15/01/2015, fine del cambio minimo).
- Settori Fama-French: dati fino al **30/10/2026** (aggiornamento mensile); un salto > 25% (Durbl +27% il 15/03/1933, fuori
  dai campioni); buchi: marzo 1933 e 11/09/2001.
- Energia EIA: Brent 94 buchi oltre 5 giorni (quasi tutti prima del 2006, massimo 13 giorni), 4 salti > 25% (1991, aprile 2020);
  gasolio NY 140 buchi (massimo 21 giorni), 7 salti (1991, gennaio–febbraio 2000, 2022). Tenuti senza correzioni.
- **Esclusi prima di ogni esito**: WTI (−37 $ il 20/04/2020: con prezzi ≤ 0 rendimenti ed esposizione non sono definiti) e gas
  Henry Hub spot (65 salti > 25%, buchi fino a 41 giorni: picchi dello spot fisico che i future non hanno; visto sulla copia FRED
  poi cancellata, §1.1).
- **Rettifiche**: indici Cboe = solo prezzo (dividendo annuo dichiarato, rateo giornaliero: PREREG §3); settori = rendimento
  totale ricostruito dai rendimenti giornalieri (100 × prodotto di 1 + r; −99,99 = mancante → 0); cambi incrociati = USD per EUR
  diviso/moltiplicato per la valuta per EUR; azioni (se arrivano) = rettificate per frazionamenti e dividendi.
- Per le serie di sola chiusura il caricatore pone open = high = low = close (convenzione del motore, PREREG §3).
