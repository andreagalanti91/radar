# Palestra: strategie con TP ≤ 15% e SL ≤ 10%, che imparano ogni giorno · regole fissate prima dei risultati (22/12/2026)

Richiesta dell'utente: «Crea nuove strategie, avvia un ciclo di apprendimento. Profit 5–15% a operazione, drawdown max 10%, perp o spot o opzioni, TP max 15%, SL max 10%, ciclo giornaliero per
affinare l'algoritmo. BTC, SOL, ETH, TRX oppure i top del TradFi (indici, strategie, volume, perp flow)».

**Già noto, non si riscopre:** TP e stop aggiunti a W3.2 non la migliorano (105, 109, 135); swing su supporti 0/405 (106, 107); previsione della direzione no (112, 113); TradFi 0/8 e 0/14 (153, 154), canali Donchian (155);
modello che sceglie fra strategie 0/8 (166). **Nuovo qui:** obiettivo diverso (calo del conto ≤ 10%, non battere W3.2 a pieno rischio); ogni segnale ha un esito chiuso (TP, SL o tempo), quindi tanti esempi
da cui imparare; si impara anche dai segnali non presi; crypto e TradFi insieme; flusso, funding e open interest come ingressi del modello.

## Operazione (uguale per tutte)
Segnale alla chiusura del giorno, ingresso all'apertura dopo. SL = 1,5 × ATR14% fra 3% e 10%. TP = 1,5 × SL fra 5% e 15%. Uscita a tempo dopo 20 giorni di mercato (chiusura). Se in un giorno si toccano
entrambi vale lo SL; se l'apertura è oltre lo SL si esce all'apertura; il TP si incassa al suo prezzo. Costi per lato 0,15% crypto, 0,10% TradFi; funding vero sulle crypto, 6% annuo pagato dai long sul TradFi.
**Conto:** rischio 1% per operazione × (distanza dal pavimento −10% dal massimo / 10%): più il conto scende, meno rischia, così il limite del 10% è nella regola. Una posizione per mercato, rischio totale ≤ 4%.

## Mercati
- **Crypto:** BTC, ETH, SOL, TRX (perp Binance, dal 2020; SOL dal 09/2020). Giudizio 01/01/2022 → 21/12/2026.
- **TradFi:** SPY, QQQ, GLD, SLV, USO e le 10 aziende USA più grandi all'inizio di ogni anno fra quelle con dati già nel progetto (elenco in `pal.py`, ricostruito a memoria: approssimato; serve a non
  scegliere col senno di poi). Dati già in repo fino al 20/11/2026, nessun nuovo scaricamento da Yahoo. Giudizio 01/01/2013 → 20/11/2026.

## Regole (long e short a specchio; nessun parametro cercato)
R1 rottura dei 20 giorni con volume > 1,5 volte la media · R2 rottura dei 55 giorni · R3 uscita dalle bande dopo compressione (ampiezza nel 20% più basso di 120 giorni) · R4 ritracciamento nel trend (RSI3 < 15
sopra SMA100, SMA20 > SMA100) · R5 capitolazione (3 giorni oltre 2,5 σ con volume z > 1,5, contro il movimento) · R6 spinta di flusso perp (flusso 3 giorni z > 1,5 e prezzo a favore) · R7 assorbimento (prezzo
5 giorni contro, flusso z > 1) · R8 funding estremo (7 giorni nel 10% di un anno, prezzo che gira oltre SMA20) · R9 pulizia dell'open interest (−10% in 3 giorni con prezzo −5%, contro il movimento) · R10 gap > 2 σ con
volume doppio e chiusura a favore · R11 massimo di 52 settimane con 6 mesi meglio di SPY (solo long) · R12 ritracciamento nel verso di W3.2 (RSI3 < 30; ETH con la sua, SOL e TRX con quella di BTC) · R13 panico
sul VIX che rientra (solo long). Crypto: R1–R9, R12. TradFi: R1–R5, R10, R11, R13. Stessa regola, verso e mercato: niente nuovo segnale finché il precedente è aperto.

## Apprendimento (ogni giorno, solo con gli esiti già chiusi; peso dimezzato dopo due anni)
- **A0** nessun apprendimento: tutti i segnali. - **A1 pagella:** per regola × verso × classe, media del risultato in unità di rischio con 30 operazioni nulle di prudenza; si prende se P(media > 0) ≥ 70%.
- **A2 modello:** regressione ridge (penalità 200) sul risultato in unità di rischio; ingressi: regola × verso, distanza da SMA20 e SMA100, 5 giorni, RSI3, volume, flusso, funding, open interest, ATR, tendenza di BTC
  e VIX; si prende se il risultato previsto > 0,10.
Se più segnali sullo stesso mercato, il previsto più alto.

## Prove
- **Primarie, Holm m = 6:** A1 e A2 × (crypto, TradFi, insieme 2022–26). - **Singole regole, Holm a parte:** 10 crypto + 8 TradFi, sul risultato medio per operazione.
- **Caso:** 500 volte le stesse operazioni (mercato e verso) in date a sorte dentro il periodo; p = quota di volte in cui il caso fa almeno uguale.
- **PASSA:** Holm < 0,05; calo ≥ −10%; CAGR sopra W3.2 ridotta allo stesso calo del 10% (crypto e insieme) o sopra SPY ridotto allo stesso calo (TradFi); positiva nelle due metà; guadagni/perdite ≥ 1,2; meglio di A0; almeno
  metà dei vicini positivi (rischio SL 1 e 2 ATR; tempo 10 e 30; penalità 60/600 o prudenza 10/100; soglia più alta).
- **SULLA CARTA:** calo ≥ −10%, positiva nelle due metà, guadagni/perdite ≥ 1,1, p grezzo < 0,10. Altrimenti **NO**.
- Il periodo 2022–26 di BTC è già stato guardato da molti studi: un esito buono è un candidato, non una prova.

**Potenza (dati finti, prima dei risultati):** con una regola vera da +0,24 unità di rischio nette fra tre nulle, A1 la prende quasi sempre, A2 circa una volta su due (`test_pal.py`). A2 può quindi mancare un vantaggio vero.
