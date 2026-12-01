# PREREG · W3.2 su altri timeframe e flusso perp multi-exchange · 01/12/2026 (sera)

Scritto e committato PRIMA di qualsiasi risultato, insieme al codice dei segnali (`engine.py`, regola della lezione 132).
Già noto e dichiarato: lezione 94 (giorno di decisione: dal 2021 la domenica è prima, 78,5k contro mediana dei 7 giorni 62,7k;
nel 2018–20 quarta), lezione 95 (swing 2–3 giorni: 0/32), lezione 118 (divergenza spot/perp senza valore previsionale).
Unico controllo già eseguito sul motore: `verifica.py` (N = 7, fase domenica, mode a riproduce W3.2: 242.655 / 84.761 / 39.558 $
contro 242.755 / 84.820 / 39.572 $ di radar.weekly; stesse operazioni; differenza = commissione d'uscita della posizione aperta).

## Domanda 1 · la candela settimanale della domenica è il timeframe migliore?
- **Timeframe**: 4 ore (unità 4h da candele spot 1h Binance, `dati/*_4h.csv.gz`), 1, 2, 3, 4, 5, 7, 10, 14 giorni.
- **Fasi**: per ogni durata di N unità, tutte le N fasi di ancoraggio (per il 4h: le 6 fasi 00/04/…/20 UTC ripetute su candele da
  4h → la fase non esiste, una sola serie; per N giorni: N fasi). La fase "domenica" della candela da 7 giorni = W3.2 ufficiale.
- **Versioni**: (a) parametri in candele identici a W3.2 (cambia solo il ritmo); (b) parametri a orizzonte costante in giorni
  (`engine.params`). Regole, rischio 25%, stop e trailing 2,5 ATR della candela, costi, slittamento e funding come W3.2.
  Flusso e fund7: dati giornalieri disponibili alla fine della candela (per il 4h: flusso del giorno, ritardato come dal vivo).
- **Periodi**: BTC dal 2018-01-01 (frame lungo), BTC dal 2021-01-01, ETH dal 2021-01-11; IS: BTC 2018–2022, ETH 2021–2022;
  OOS: 2023-01-01 → 24/11/2026 (ultimo dato dei frame). Ogni periodo riparte da 10.000 $ e flat.
- **Metriche**: CAGR/DD (principale), finale, DD giornaliero, operazioni, WR.
- **Criterio "batte la domenica settimanale"** (tutti necessari), per un timeframe T e una versione:
  1. la **mediana sulle fasi** di T ha CAGR/DD più alto di W3.2 (7 g, domenica, a) su BTC dal 2018, BTC dal 2021 ed ETH;
  2. lo stesso in IS e in OOS presi separatamente (BTC ed ETH);
  3. DD della mediana non peggiore di 3 punti di W3.2 in ciascun periodo;
  4. almeno il 75% delle fasi di T batte la **mediana delle 7 fasi** della candela da 7 giorni (il riferimento realistico della
     lezione 94) su BTC dal 2018 e su ETH.
  Holm non si applica (nessun test di significatività): la robustezza è data dalle fasi e dai due periodi.
- **Riferimento aggiornato**: le 7 fasi della candela da 7 giorni (aggiorna la lezione 94 con i dati al 24/11/2026 ed ETH).

## Domanda 2 · flusso perp multi-exchange (Binance + Bybit + OKX, Coinalyze)
- Dati: storico giornaliero Coinalyze (`ohlcv-history` daily: volume e volume in acquisto a mercato) dei perp BTC ed ETH su
  Binance, Bybit e OKX, scaricato una volta da un workflow manuale con il segreto COINALYZE_API_KEY (chiave mai nel repository).
- Flusso aggregato: delta = Σ(2·bv − v) sui 3 exchange, perp_flow14 = Σ14 delta / Σ14 volume, pf14z = z-score a 180 giorni
  (stessa formula di radar/features.py), live_flow come W3.2 (media 3 giorni, ritardo 1 giorno).
- **Si testa solo se** lo storico giornaliero copre almeno dal 2021-07-01 tutti e 3 gli exchange (180 giorni di z-score prima
  del 2022). Altrimenti: solo descrittivo (correlazione con il flusso Binance, giorni di segno opposto) e registro dal vivo.
- Variante: W3.2 con pf14z aggregato al posto del solo Binance, dal primo giorno con z-score valido; confronto con W3.2 sullo
  stesso periodo. **Migliora** se CAGR/DD più alto e DD non peggiore di 2 punti su BTC ed ETH, e WR non più basso; IS fino al
  2022-12-31 e OOS dopo, separatamente non peggiori.
- Descrittivo in ogni caso: rapporto volume perp/spot per exchange (dove c'è lo spot), divergenze spot/perp multi-exchange.

## Vincoli
W3.2, radar/weekly.py e i segnali non cambiano. Un timeframe o un flusso che passa produce solo una proposta all'utente.
Revisione critica separata (radar-review) prima del rapporto.
