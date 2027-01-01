# Diario di ricerca · RadarSignal

Ciclo di miglioramento automatico: **2 giri al giorno** (07:17 e 19:17 ora italiana): pensiero, apprendimento, test. Il controllo orario di prezzi, ordini, stop e target gira gratis su GitHub Actions.

**Obiettivo (dal 30/10/2026): rendimento corretto per il rischio** = rendimento totale / |max drawdown| (MAR). Il win rate è un vincolo, non l'obiettivo. Ogni iterazione prova un'idea, la valuta con
`python -m radar.research` e la promuove solo se supera il gate in `radar/research.py`:

- MAR (rendimento / max drawdown) migliore di almeno il 5% (obiettivo principale)
- aspettativa nel test (2024–2025) non peggiore di oltre 0,1 punti
- migliore in almeno il 60% dei semestri dal 2022, nessun semestre peggiore di oltre 1,5 punti per trade
- probabilità ≥ 75% che l'aspettativa superi la base (ricampionamento dei trade)
- win rate pulito non più basso di oltre 3 punti
- nessun peggioramento oltre 0,25 punti nel periodo di conferma (2026–oggi)
- non peggiora troppo nel training (2022–23): altrimenti è rumore
- win rate test non più basso di 2 punti, max drawdown non peggiore di 3 punti
- almeno l'80% dei trade attuali
- robustezza: tutte le varianti vicine dei parametri in profitto e con win rate ≥ 70%
- non concentrato: togliendo il trade (o i due trade) che migliorano di più, il candidato deve restare migliore della base (aggiunto dopo l'iterazione 3)
- i nuovi parametri introdotti dal candidato vanno variati anche loro nel test di robustezza: un risultato "a gradino" non si promuove

Regole operative: nessuna promozione mentre un trade è aperto;
ogni promozione viene annunciata su Telegram e annotata qui.

## Registro dei trade reali (31/10/2026)

Richiesta dell'utente: "così i giri imparano anche dalla mia esecuzione reale". L'utente registra via Telegram i trade eseguiti
(`/entrato`, `/limit`, `/uscito`, radar/journal.py) in **data/journal.json**: per trade strategia, lato, exchange, ingressi, uscita,
risultato % e confronto col segnale (prezzo del segnale, slippage reale %, ritardo in ore; slippage positivo = peggio del segnale).
- **Ogni giro legge data/journal.json e research/LOSERS.md** prima di pianificare.
- Con **almeno 5 trade reali** il backtest usa lo **slippage reale misurato** (media di ingresso, limit e uscita del registro, `journal.averages`) al
  posto dello 0,1% fisso se è più alto; se è più basso si tiene lo 0,1% finché i trade sono pochi. Annotare qui il valore usato.
  Il ritardo medio d'ingresso va confrontato con la lezione sulla latenza (il vantaggio di v2 sta nella barra di conferma).
- **Exchange**: l'esecuzione reale è su **Bybit/OKX**, non su Binance (dati e backtest restano su Binance). Commissioni taker
  futures circa 0,055% (Bybit) / 0,05% (OKX), spot 0,1%. Funding: da verificare che sia simile a quello Binance (prima di fidarsi
  dei costi del backtest sugli short e sulla leva, confrontare il funding storico Bybit/OKX con data/funding.csv).

## Studio indicatori tecnici (completato 30/10/2026, iterazione 5)
Esito: nessun indicatore classico migliora la strategia. Su 59 condizioni e 165 incroci, 5 incroci stabili contro 2,9 attesi per caso (p95 7): nessuno significativo. Stabile solo il flusso perp (già nello score). RSI>70 e ADX>25 con DI− hanno edge sul mercato ma non sui trade. MACD, RSI, %B, stocastico, EMA 9/21, OBV sono ridondanti con lo score (ρ 0,6–0,9). Fibonacci, Bollinger/squeeze, proxy liquidazioni, funding/basis/F&G estremi non stabili. Testati in strategia: setup momentum (Donchian 55 + RSI>70) test exp 1,29 vs 1,92; setup short di trend (EMA21×50 + ADX>25 DI−) test exp 1,36 o ridondante: gate NO. Script: indicators.py, evalcand.py (scratchpad di sessione). Piano originale:
1. Calcolare su BTC giornaliero (senza look-ahead): SMA 20/50/100/200 e incroci, EMA 9/21/50/200 e incroci, MACD (12,26,9: linea,
   istogramma, incroci), RSI 14 (zone, divergenze), volume (z-score, OBV, volume relativo, CVD già presente), proxy di
   liquidazioni (crolli dell'open interest insieme a movimenti forti di prezzo e sbilanciamento taker: lo storico delle
   liquidazioni vere non è disponibile gratis), ritracciamenti di Fibonacci (distanza dai livelli 0,382/0,5/0,618 dell'ultimo
   swing a 60–90 giorni), ADX/DI 14 (forza del trend), Bande di Bollinger (posizione %B, ampiezza e squeeze), più altri utili:
   Stocastico, ATR percentuale, Donchian, VWAP ancorato, funding/basis estremi, Fear & Greed.
2. Per ogni indicatore e condizione: potere predittivo sul rendimento a 7/14/30 giorni (correlazione di rango e tasso di
   successo condizionato), separato per periodo 2020–21, 2022–23, 2024–25, 2026, per vedere se è stabile.
3. Incroci: combinazioni di 2–3 condizioni (es. trend ADX forte + RSI in ipervenduto + prezzo sul 0,618 di Fibonacci;
   squeeze di Bollinger + flusso perp positivo). Riportare numero di casi, successo e rendimento medio, sempre per periodo.
   Penalizzare le combinazioni con pochi casi (< 15) e controllare l'effetto "data mining" (quante combinazioni provate).
4. Confrontare con lo score attuale (CVD perp − long/short retail): un indicatore aggiunge informazione nuova o è ridondante?
5. Per i 2–3 risultati più promettenti: test come filtro o come nuovo setup nella strategia con la scorecard e il gate.
6. Conclusione: cosa è favorevole e stabile, cosa no; rapporto in RESEARCH.md e su Telegram come "Giro N · RAPPORTO indicatori".

## Parametri di rischio scelti dall'utente (30/10/2026, 20:30)
Uso del **100% del capitale**, **leva massima 5x**, **long e short**, rischio per trade più alto di prima (da calibrare nei test).
I giri misurano sempre cosa significa in drawdown giornaliero, liquidazione (margine isolato/cross) e peggior trade,
e riportano la frontiera rendimento/DD per leva 1–5x: l'obiettivo DD ≤ 15–20% resta il vincolo dichiarato dall'utente.

## Mandato dell'utente (30/10/2026 sera) — giri autonomi di scoperta
Due giri al giorno (07:17, 19:17) per **scoprire nuove strategie** e **migliorare ingressi e uscite**, in autonomia:
proporre, creare, confrontare con backtest; **se passa il gate si esegue** (promozione con test, README, dashboard, Telegram).
**Gate per nuove strategie** (in aggiunta ai criteri esistenti, mai abbassati): confronto a DD giornaliero fisso 15% (rendimento a
parità di rischio), batte un placebo con la stessa meccanica (ingressi casuali, p ≤ 0,05), walk-forward con geometria scelta solo
sul passato positivo in ogni finestra, vicini dei parametri, esecuzione su 4h/1h con slippage 0,1%, WR ≥ 70%, solo BTC.
**Catalogo da esplorare** (il planner sceglie e aggiunge idee proprie):
- ingressi: flusso perp pf14z come asse (lezione 17), conferma su 4h (reclaim, sweep del minimo), limit dentro la regione prevista,
  ingresso a 2 livelli vicini (famiglia A del giro 10), size per livello di pf14z;
- uscite: TP in R coerente con lo stop, TP parziale + pareggio dopo +0,5 R, uscita su perdita di momentum 4h, uscita a tempo breve,
  zona di vendita prevista come target;
- strategie nuove: posizionamento (short affollati/funding negativo, S3), squeeze dopo liquidazioni, breakout di volatilità
  compressa, reazione a eventi macro (CPI/FOMC), weekend/sessioni, regime trend vs range con regole diverse;
- portafoglio: strategia + quota trend SMA (giro 9 H), più strategie poco correlate con budget di rischio comune.
- osservazione su carta della famiglia A congelata dal 31/10/2026 (2 livelli 40/60 a −0,5 ATR, stop 1 ATR, TP 1 R, rischio 3%).

## AUDIT DEGLI ERRORI (30/10/2026, giro 9, agente K) — base solida
Verificati dati, feature, segnali, ordine degli eventi (48 trade rifatti su candele 1h e 4h), contabilità, live.
Errori corretti (con test in tests/test_audit.py):
1. **Open interest a 0** nell'archivio Binance (07/03/2022, 10/07/2024, 12/07/2024) letto come calo del 100%: due segnali capit falsi
   che spostavano tutta la sequenza e nascondevano uno stop (28/07/2024, −8,4%). Ora OI ≤ 0 = dato mancante.
2. **Stop a pareggio nel giorno del TP1** mai controllato lo stesso giorno: trade chiusi 1–2 giorni dopo, segnali successivi persi.
   Ora si verifica con data/spot_1h.csv (solo se le candele orarie ricompongono il giorno).
3. **Live**: segnali notificati anche con un trade aperto (98 su 147 storici). Ora soppressi come nel backtest.
Effetto: +57,0% → **+34,9%** (1x), 2x +115% → **+57,1%**, 49 trade, WR 81,6%, WR pulito 26,5%, DD giornaliero invariato −28,1% / −50,4%.
Simulazione completa su 1h: +33,9% (il motore giornaliero ora è coerente).
Dubbi aperti: (a) il MAR del gate include test e holdout, ormai non più fuori campione dopo 8 giri → serve un holdout nuovo
(dati futuri) e un gate che usi il DD giornaliero; (b) DD sui minimi del giorno −32,8% (1x); (c) nel piano live i TP sono sul medio
a DCA completa (TP1 ≈ +0,55 ATR) mentre il backtest usa l'ingresso: allineare; (d) un solo trade spostato cambia il risultato
di 5–7 punti: la sequenza è fragile.
**Lezione 16**: validare i dati grezzi prima delle feature (zeri, infiniti, salti >25%) e controllare i valori che hanno fatto
scattare ogni trade. Con ~50 trade in sequenza un segnale falso sposta tutti i successivi.

## Giro 9 · ricerca di fondo (30/10/2026, solo BTC) — sintesi
- **H, famiglie di strategie**: l'unico vantaggio stabile in tutti i periodi è il trend long/flat su media fissa SMA 50/100/200
  (MAR 3,98 dal 2022-03, ma WR 24%, DD −33%); scegliere il "miglior" trend è rumore (walk-forward −11,5%); buy-the-dip semplici
  e filtro SMA200 sulla strategia attuale peggiorano. 50% attuale + 50% media SMA: MAR 3,57, DD −25,7% (correlazione 0,27).
- **I, prevedibilità**: l'unico predittore fuori campione è il flusso perp pf14z (AUC per anno 0,59–0,62, p<0,05 contro etichette
  rimescolate; long 3/3/30 con pf14z>1: +1,0–1,6 ATR nel 2020–25, debole nel 2026). Modelli multivariati, retail L/S, funding,
  OI, F&G, zona prevista: nessun valore aggiunto; probabilità non calibrate (Brier skill negativo).
- **J, scala DCA**: MAE/MFE confermano stop 3 ATR e TP +1/+3; 60/40 a −1,2 ATR migliore (MAR seq. 3,17→4,62, bootstrap 64%: no).
- **Lezione 17**: il segnale che conta è il flusso perp; il resto della differenza la fa la gestione del rischio (size, DD), non
  nuovi indicatori. Prossimi: flow guidato da pf14z, size per livello di pf14z, portafoglio a due parti, rischio fisso per trade.

## ATTIVAZIONE W2 settimanale (31/10/2026)
Attivata come SECONDO segnale reale (settimanale) la versione **W2 V1 con tetto di rischio solo sugli short (S-R25)**; v2 invariata.
- Scelta: nessuna variante preregistrata di W5 passava tutti i criteri (R25 su tutti i trade: MAR 11,94 < 14,27). S-R25 (tetto
  R=0,25 solo sugli short, long spot 1x invariati) è una scelta **a posteriori**, per prudenza sulla coda: lo short del 16/03/2020
  passa da −44,7% (1x) a circa −17,9%; dal 2021 cambia solo l'esposizione dei due short del 2022 e di quello del 2025.
- Codice `radar/weekly.py`: porta pulita di /tmp/radar-work/w5/scripts/sim3.py (F1 E1 X3, ex='S', R=0,25, Rshort_only) sui dati del
  repo (data/spot.csv giornaliero, pf14z da `features.build_features`, data/funding.csv), candele W-SUN chiuse. `simulate(f, start)`
  storico; `evaluate(f)` stato (nessuno / segnale / aperto / uscita) con piano in $ su RADAR_CAPITAL × RADAR_WEEKLY_SHARE (1,0).
- Numeri riprodotti esattamente (2021-01-01 → 30/10/2026): 19 trade, 3,26/anno, WR 68,4%, medio +13,4%, peggiore −18,3%, +617,6%,
  DD giornaliero −42,6%, MAR 14,50, 10.000 $ → 71.761 $ (2x 178.309 $, DD −70%). Per anno +135,4 / +19,4 / +42,1 / +54,3 / +1,9 / +14,2%.
  Stessi 19 ingressi, motivi ed esposizioni di research/weekly_w2_sr25_trades.csv. Posizione aperta: long spot dal 24/08/2026 a 77.812.
- Dal vivo (`radar/cli.py daily`, in try/except): stato in data/state.json chiave "weekly"; eventi SEGNALE SETTIMANALE, trailing
  aggiornato (spostamento > 1 ATR giornaliero), allerta distribuzione (una per settimana), USCITA SETTIMANALE (decisa per il lunedì
  o registrata nello storico), stop toccato in tempo reale su candele 1h (una allerta per livello). Primo avvio: un solo messaggio
  "posizione settimanale in corso". Dashboard: sezione Settimanale in Oggi e in Statistiche; Laboratorio "W2 settimanale (in uso,
  short con tetto)". Test: tests/test_weekly.py.
- Limiti: P(DD>40%) circa 50% (bootstrap W5); 19 trade; il flusso perp della domenica può mancare per il ritardo dell'archivio (si usa
  l'ultimo valore disponibile della settimana, come nella ricerca) e un ricalcolo successivo potrebbe cambiare un segnale marginale.

## Priorità dell'utente (31/10/2026 sera): MIGLIORARE L'ALGORITMO
"Per adesso migliora l'algoritmo, lasciamo in secondo piano l'esecuzione vera." I giri orari si concentrano su v2 e W2 (ingressi,
uscite, size, regime, nuove strategie confrontate allo stesso DD); niente lavoro su esecuzione/ordini reali salvo errori.

## Decisione dell'utente (31/10/2026 pomeriggio): segnale SETTIMANALE nel tool
"Trova strategia con meno operazioni, settimanale; adesso vedo tantissime operazioni da 3/5%." L'utente accetta il drawdown in cambio
di poche operazioni grandi: W2 (long in spot, short in perp) viene attivata come SECONDO segnale reale, settimanale, accanto a v2
(che resta), con il rischio dichiarato (DD storico −42,6%, coda fino a −45% su un trade nel 2020). Prima dell'attivazione si testa
il tetto di rischio per trade (lezione 43) e, se migliora la coda senza perdere il profilo, si attiva la versione con tetto.

## Focus dell'utente (31/10/2026, giro delle 12): APPRENDIMENTO DELL'ANALISI TECNICA
"Molti analisti tecnici fanno long o short di BTC con risultati incredibili." Imparare i metodi dell'analisi tecnica discrezionale
(struttura di mercato HH/HL–LH/LL e rottura di struttura, supporti/resistenze con cambio di ruolo, trendline, pattern grafici
— testa e spalle, doppio massimo/minimo, triangoli, bandiere —, ritracciamenti ed estensioni di Fibonacci, divergenze RSI/MACD
settimanali e giornaliere, Wyckoff accumulo/distribuzione, volume profile, medie 20/50/200 e 21W EMA, confluenze), TRADURLI IN
REGOLE OGGETTIVE e testarli con il nostro processo (preregistrazione, walk-forward, placebo, vicini, bootstrap, slippage), dal 2021,
su timeframe settimanale e giornaliero, come strategia a sé e come filtro/uscita di W2 e v2. Attenzione dichiarata: i risultati
pubblicati dagli analisti soffrono di selezione e sopravvivenza (si vedono i trade riusciti); la regola codificata va giudicata
contro il caso. Ogni metodo testato va annotato nelle Lezioni (cosa funziona e cosa no, con i numeri).

## Focus dell'utente (31/10/2026, oggi): STRATEGIA SETTIMANALE — poche operazioni, grandi movimenti
"Meglio 3–4 operazioni l'anno da +20/30% l'una, accettando drawdown, che 100 operazioni da 2–3%." Swing SETTIMANALI, non giornalieri.
Cercare strategie note (online), integrare indicatori, produrre un pensiero proprio per battere il mercato; backtest dal 2021 a oggi
(con storico settimanale dal 2017–2018 per scaldare gli indicatori) con tutto il processo di selezione (preregistrazione, walk-forward,
placebo, vicini, bootstrap a blocchi, slippage). Metriche di riferimento: trade/anno (obiettivo 2–6), guadagno medio per trade
(obiettivo ≥ +15–20%), rendimento annuo composto, max DD giornaliero (accettato più alto, da riportare), MAR, confronto con buy & hold
e con v2. Spunti dalla letteratura: momentum di serie temporale settimanale su BTC (Liu–Tsyvinski 2018: 1–4 settimane), trend
long/flat su medie settimanali (unico vantaggio stabile trovato dall'agente H, giro 9), 200W MA come zona di accumulo, indicatori
di ciclo (MVRV, Pi Cycle) indeboliti negli ultimi cicli (Quantpedia).

## Decisione dell'utente (31/10/2026): estendere v2 ad altri asset (azioni, materie prime, crypto)
Sostituisce "SOLO BTC" per questa linea: analizzare in profondità e testare se v2 conviene su altri asset; se conviene,
upgrade del tool con un filtro per asset. BTC resta il riferimento e il segnale principale finché un asset non passa i criteri
(parametri v2 congelati, senza riottimizzare per asset; criteri obbligatori invariati). Fonti: Binance (spot, perp, metrics,
taker) per le crypto e per XAU/XAG/PAXG; azioni da verificare (Yahoo risponde 429, stooq bloccato).

## Focus dell'utente (31/10/2026, mattina): limitare il drawdown imparando dai trade passati
1. Studiare e apprendere dai trade passati (research/LOSERS.md) per limitare il drawdown: regole candidate R1 (peso v2 solo
   sulla 1ª tranche), R2 (rischio ×0,5 entro 48h da FOMC/CPI/NFP), R3 (short ipervenduti ×0,6), più nuove regole dal registro.
2. Spot vs futures, sempre in DCA: confronto onesto (spot = solo long, niente funding e liquidazione, leva 1x; futures = v2).
3. Swing long o short: trovare la congruenza (confluenza) dei fattori per decidere quando andare a mercato.
4. Addestrare un modello: meta-labeling dei trade v2 (probabilità TP vs stop dai valori all'ingresso) usato come PESO,
   con walk-forward, placebo e calibrazione; niente modelli enormi (lezioni 17, 30).

## Focus dell'utente (31/10/2026): short e direzione del mercato
"Nei periodi difficili meglio short che long": analizzare gli short e la migliore strategia per anticipare se il mercato sale o
scende; backtest dal 2021 a oggi (1h/taker da scaricare per il 2021; metrics solo dal 12/2021). Giri orari tutto il giorno
(minuto 47, tranne 07 e 19). Usare tutte le ricerche fatte (lezioni 1–29): niente ripetizioni di idee bocciate.

## Obiettivo aggiornato dall'utente (30/10/2026, 22:30) — sostituisce i precedenti
**Massimo rendimento con drawdown giornaliero calcolato 15–20%** (la leva/size si sceglie per stare in quel DD).
Il **win rate si misura sull'intero periodo** e può essere più basso se il rendimento a DD 15–20% è più alto
(nessun vincolo di WR per singolo anno o per vicino; si riporta sempre). Restano obbligatori: walk-forward positivo,
placebo, vicini in profitto in ogni periodo, bootstrap P(DD > 20%) ≤ 15%, slippage 0,1%.
Con questa definizione H2 (v1) soddisfa i criteri del giro 12 (tutti i vicini in profitto in ogni periodo).
**Timeframe**: usare 1h, 4h, giornaliero e settimanale (trend/livelli settimanali, conferme 4h/1h).
**Modulo su carta**: approvato dall'utente; segue dal vivo il campione (H2) e i candidati, su dashboard e nel resoconto.
**Telegram**: niente messaggi orari di notte; un unico resoconto alle 7 (giro del mattino).

## Giri notturni orari (dal 30/10/2026, richiesta dell'utente) — campione/sfidante
Ogni ora dalle 22:47 alle 06:47 (Roma) un giro breve: una linea di ricerca, un agente, test completo.
**Campione attuale: v2 (notte 01:47, H2 con size su delta taker e W-SMA40), nei segnali reali dal 31/10/2026**; v1 = H2 del giro 12 (WR 79%, +85,4%, DD −11,4%, MAR 7,5; fallisce solo i vicini 2022–23).
Ogni giro prova a creare una **versione migliore** (v2, v3, …): se batte il campione su MAR a DD fisso, WR ≥ 70%, walk-forward,
placebo e vicini, diventa il nuovo campione e si annota qui con i numeri. Nel tool entra SOLO se passa tutti i criteri del gate.
**Catalogo notturno** (un tema per ora, a rotazione, evitando ciò che è già bocciato):
1. Indicatori uno per uno come filtro/conferma di H2: RSI, MACD, Stocastico, ADX/DMI, Bollinger (larghezza, %B), Keltner,
   EMA/SMA (cross e distanza), Ichimoku, SuperTrend, Parabolic SAR, ATR%, OBV, MFI, CMF, VWAP (giornaliero/settimanale,
   ancorato ai pivot), Donchian, Williams %R, CCI, ROC, divergenze RSI/CVD.
2. Supporti e resistenze: pivot giornalieri/settimanali, massimi/minimi swing 4h e 1d, livelli tondi, volume profile (POC/VAH/VAL)
   su 4h/1h, zone di liquidità (cluster di massimi/minimi), retest di livelli rotti.
3. Volume: volume relativo, taker buy/sell (CVD spot e perp su 1h/4h), assorbimento (volume alto + range piccolo),
   picchi di volume ai livelli; "volume in tempo reale" = CVD/volume 1h-4h intraday prima della chiusura giornaliera.
4. Confluenze: punteggio di confluenza (segnale + livello S/R + volume + conferma 4h), richiesto ≥ k fattori.
5. Strategie migliori note in letteratura da testare onestamente su BTC (Turtle, RSI2 su trend, VWAP reversion,
   opening-range 4h, momentum time-series) contro placebo.
- Notte · ora 22:47 — costruito modulo su carta (H2 v1 dal 31/10/2026): radar/paper.py (motore H2 pulito su candele 4h da spot_1h, conto virtuale 10.000 $ a rischio 3%, data/paper.json), chiamata in `daily`, riquadro "Su carta · H2" in dashboard, tests/test_paper.py. Numeri riprodotti identici a eng.py del giro 12: 105 trade, WR 79,0%, +85,4%, DD giornaliero −11,4% (stessi trade, stesso esito trade per trade, equity finale 18.541,59 $ su 10.000).

### Notte · ora 22:47 (2) — multi-timeframe: trend settimanale/giornaliero su H2 · NON PROMUOVERE (sfidante su carta)
Preregistrato, 15 combinazioni (W-SMA10/20/40, pendenza W-EMA20, D-50/200 × filtro / peso / peso solo short).
Miglior: **W-SMA40 filtro** (long solo sopra la SMA 40 settimane, short solo sotto): WR 81,8%, 77 trade; a DD 15% **+190%**
(H2 +127%), a DD 20% +311% (H2 +198%); walk-forward positivo; placebo p 0,024. NON passa il bootstrap (P(DD>20%) 27% > 15%),
nel 2026 rende meno di H2 (+10,9 vs +16,9), vicini fragili (SMA32 r15 54,5) e contro "togli 50 long a caso" p 0,07.
Al rischio massimo che tiene il bootstrap: W40 +160,9% vs H2 +123,4%. W-SMA40 peso (4%/2%): +158,9% a DD 15%.
**Lezione 21**: i filtri di trend GIORNALIERI peggiorano (SMA50/200 anche su H2: r15 60,6 vs 127); la media SETTIMANALE lunga
no — precisazione della 7b. Gli short di H2 sono già tutti sotto la W-SMA40; il filtro agisce solo sui long contro trend
(ancora in profitto, ma pesano sul DD). Prossimo: peso continuo sulla distanza dalla W-SMA40 e rischio 2% ai long contro trend,
con placebo "togli trade a caso" obbligatorio.

### Notte · ora 23:47 — volume e CVD intraday 4h su H2 · NON PROMUOVERE (sfidante su carta)
Preregistrato, 24 combinazioni (volume relativo, delta taker, CVD 6/12 × filtro / peso 4%-2%) sulla barra 4h di conferma.
Tutti i 12 FILTRI peggiorano H2 (perdono buoni trade, 2022–23 negativo). I PESI sul delta taker migliorano sempre.
Miglior: **D10 peso** (rischio 4% se delta taker della barra di conferma nella direzione del trade ≥ 0,10, altrimenti 2%):
stessi 105 trade, WR 79%; a DD 15% **+217%** (H2 +127%), a DD 20% +345% (H2 +198%); placebo segnali p 0,024 e placebo
"pesi a caso" p 0,040; vicini tutti positivi in ogni periodo. NON passa il bootstrap al rischio di DD 15% (P(DD>20%) 20,5%)
e il walk-forward sceglie V10+D0 peso, non D10. Al rischio massimo che tiene il bootstrap: +176,8% (H2 +123,4%).
**Lezione 22**: il flusso taker intraday funziona come PESO della size, non come filtro; il volume relativo da solo non serve.
I pesi concentrati alzano la coda del bootstrap anche se il DD storico scende: va sempre verificato al rischio di DD 15%.
Prossimo: peso continuo clip(DT,0,0,15) + peso W-SMA40, delta taker perp e divergenza perp−spot.

### Notte · ora 00:47 — size continua di H2 (delta taker spot/perp + W-SMA40) · NON PROMUOVERE (miglior sfidante finora)
Preregistrato, 20 combinazioni; rendimento valutato al rischio che tiene il bootstrap P(DD>20%) ≤ 15% (r_boot).
**Mk1.5+W0.6**: rischio = 5,24% × (0,5 + 1,5·clip(DT_mix,0,0,15)/0,15) × (0,6 se long sotto la SMA 40 settimane),
DT_mix = media delta taker spot e perp sulla barra 4h di conferma; stessi 105 trade di H2 (WR 79%).
**r_boot +226% (H2 +124%)**, DD −13,5%, per periodo +34 / +63 / +49; placebo segnali p 0,024; pesi permutati p 0,035;
vicini tutti in profitto (k 2,0 e clip 0,10 superano il bootstrap). NON passa il walk-forward per coerenza (train 22–23 sceglie
la fonte spot, 22–25 il mix; entrambi positivi nel test). 10.000 $ al rischio r_boot: 32.580 $ (H2 22.460 $).
**Lezione 23**: il delta taker come peso CONTINUO quasi raddoppia il rendimento a parità di rischio di coda; il delta perp da
solo non basta, la media spot/perp regge meglio il bootstrap; un clip stretto concentra il rischio e fa esplodere la coda.
Prossimo: walk-forward con fonte come unico iperparametro (k 1,5, W 0,6 fissi), tetto al rischio per trade.

### Notte · ora 01:47 — conferma preregistrata dello sfidante di size · NUOVO CAMPIONE DI RICERCA **v2** (con riserva)
Fonte DT come unico iperparametro, selezione per r_boot: il walk-forward sceglie il **mix spot/perp in entrambe le finestre**
(test 24–25 +63,2% DD 13,4% vs H2 +37,2%; test 2026 +45,9% DD 4,2% vs H2 +22,7%). Criteri obbligatori tutti passati:
r_boot +226% vs +124% (1,82×), placebo p 0,024 / 0,035, vicini in profitto in ogni periodo, bootstrap 15,0% (al limite),
slippage 0,2% (rischio 4,67%: +140% vs H2 +71%). Tetto 1,6× inutile (toglie rendimento, non abbassa la coda).
**Riserva**: con il delta taker della barra PRIMA della conferma il vantaggio sparisce (2026 +48,6 → +11,8%; totale +122% vs
H2 +124%): non è look-ahead (la barra di conferma chiude prima dell'ingresso), ma in tempo reale il delta va letto subito alla
chiusura della barra 4h di conferma. Alcuni vicini (k 2,0, clip 0,12, W 0,7) sforano il bootstrap.
**v2 = H2 con size**: rischio = 5,24% × (0,5 + 1,5·clip(segno·DT_mix,0,0,15)/0,15) × m; m = 0,6 se long e ultima chiusura
settimanale < SMA 40 settimane, altrimenti 1; DT_mix = media spot/perp di (2·taker_buy − volume)/volume sulla barra 4h di
conferma; leva = min(5, rischio/stop%); con slippage reale 0,2% rischio base 4,67%. 10.000 $ → 32.580 $ (DD −13,5%) vs H2 22.460 $.
**Lezione 24**: selezionare per r_boot (rendimento al rischio che tiene la coda) rende il walk-forward coerente; il vantaggio del
flusso taker è nella barra di conferma stessa: la latenza di esecuzione conta. Prossimo: modulo su carta anche per v2 (serve il
download dei klines con taker buy spot e perp nel workflow orario), delta su 1h dentro la barra di conferma, rischio che scala col DD.
- Notte · ora 02:47 — v2 aggiunta al modulo su carta (dal 31/10/2026, 10.000 $ virtuali, accanto a H2): `fetch_taker_1h` in radar/data.py
  (data/taker_1h.csv dal 2022-01, ~2,4 MB: spot da data-api.binance.vision in tempo reale, perp dall'archivio data.binance.vision
  mensile/giornaliero; fapi bloccata 451), `dt_4h` / `v2_risk` in radar/paper.py (stesso `simulate` di H2 con funzione di rischio),
  data/paper.json con i conti "h2" e "v2" (rischio per trade nel riferimento storico), riquadro "Su carta · H2 e v2" in dashboard.
  **Regola sul perp**: l'archivio perp arriva con ~1 giorno di ritardo; se manca il perp della barra 4h di conferma, DT_mix = DT spot
  (prudente: spot da solo r_boot +206% vs mix +226%). Riprodotto sui dati al 2026-10-30: 105 trade, WR 79,0%, +225,8%, DD −13,5%,
  10.000 $ → 32.580 $ (ricerca: 32.580 $), stessi trade di H2; test di non regressione in tests/test_paper.py.

## PROMOZIONE v2 nei segnali reali (31/10/2026, approvata dall'utente)
L'utente ha approvato al mattino di sostituire i segnali reali (strategia giornaliera, +34,9% DD giornaliero −28,1%) con **v2**
(campione della notte 01:47). Solo BTC. Rischio base dal vivo **4,67%** (`RADAR_RISK`, validato con slippage 0,2%; ricerca 5,24%).
- `radar/live.py`: il report viene dal motore v2 (`paper.simulate` con `v2_risk(base=RADAR_RISK)` su candele 4h dal vivo);
  stati nessuno / conferma (soglia 4h e scadenza 72h) / ingresso (piano in $ su `RADAR_CAPITAL`, rischio, leva) / aperto;
  rischio dei trade reali congelato alla conferma in data/state.json (`v2_risk_frozen`); storico v2 dal 2022-03 per statistiche
  e dashboard. Eventi: segnale, ingresso confermato, limit eseguito, TP, stop, uscita a tempo, segnale scaduto.
- `radar/intraday.py`: controllo orario su candele 1h di soglia di conferma, limit, stop e TP (una allerta per livello).
- `radar/telegram.py`, dashboard, README aggiornati; il modulo su carta (H2 e v2 virtuali) resta invariato.
  `radar/paper.py` ha solo parametri opzionali (rischio base, slippage) e dettagli dei trade non salvati in paper.json.
- La strategia giornaliera resta in `radar/backtest.py` e `radar/research.py` come banco di ricerca.

Numeri dal vivo (dati al 2026-10-30, rischio 4,67%, slippage 0,1%): 105 trade, WR 79,0%, **+191,6%, DD giornaliero −12,0%**;
2022–23 +30,3% (DD −11,5), 2024–25 +56,9% (−12,0), 2026 +42,7% (−3,9); per anno +15,4 / +12,9 / +10,4 / +42,1 / +42,7%.
10.000 $: 1x 29.151 $, 2x 77.479 $ (DD per trade −22,5%), 5x 835.257 $ (−53,8%). Con slippage 0,2%: +140,3%, DD −12,8%, WR 76,9%.
Test: tests/test_live.py (stati su dati tagliati al trade del 19/08/2026: conferma → ingresso → limit → TP; numeri storici;
slippage 0,2%; messaggi Telegram; controllo orario). Riserve note: bootstrap al limite (15,0%), dipendenza dal delta della barra
di conferma, perp in ritardo (~1 giorno, delta solo spot), ~1 ora di ritardo sulla conferma con il controllo orario.

### Mattino 31/10/2026 07:17 — resoconto della notte inviato su Telegram
Notte: 10 giri (modulo su carta H2 → v2, latenza ridotta; temi trend settimanale, volume/delta taker, size continua,
conferma v2, supporti/resistenze, 12 indicatori, rischio da drawdown). Campione: **v2** (r_boot +226%, DD −13,5%).
Test 23/23. Su carta: 0 trade. BTC 77.369 (30/10), nessun segnale. Decisioni chieste: v2 nei segnali reali, rischio base,
priorità della ricerca.

### Progetto INTRADAY dell'utente · 05/11 — perp 1h/4h, top 50 crypto e top 50 azioni, leva 10x su piccole somme
**Azioni**: 41 su 50 hanno un perpetual (OKX, Bitget, Hyperliquid) ma nati da 11/2025–02/2026; orario gratuito senza chiave solo da
02–04/2026 (dal 2021 solo giornaliero, Cboe): test intraday sulle azioni solo esplorativo, o con chiave gratuita (Alpaca/Polygon).
**Crypto** (49 perp, 1h dal 2021, costi 0,08%/lato + funding reale, liquidazione a 10x; 56 regole, 27 famiglie, 24 uscite; scelta
solo sul 2021–23, giudizio 2024–26, placebo): su 1h nulla regge (costi = 0,1–0,2R a trade). Su 4h sopravvive solo trend/momentum:
**Ichimoku TK cross nel verso della nube**, stop 2 ATR, target 3R, max 48 barre: fuori campione +0,14R, PF 1,23, WR 37%, 86% degli asset
positivi, tutte le 24 uscite positive, long e short simili; poi PMO 4h (+0,09R, 80%) e volume relativo momentum (+0,10R, 73%).
Inversione (RSI/Stocastico/Bollinger/VWAP/CCI/divergenze/funding contrarian) negativa ovunque. A 10x sul capitale intero lo stop
mediano (5,2%) costa ~54% del conto: P(conto azzerato in 3 mesi) 45% su un asset, 96% sul paniere; con rischio 1–2% per trade 0%.
**Lezione 78**: nell'intraday crypto conta la size, non il segnale: su 4h solo il momentum sopravvive ai costi (+0,14R) e regge
solo con rischio 1–2% per trade; la leva va usata per ridurre il margine, non per aumentare il rischio. File in research/intraday/.
**In produzione su carta (05/11)**: ICHI_tk 4h su 10 crypto (spot Binance, funding ignorato) in radar/intraday_ichi.py, vista Intraday e alert Telegram; dal 2021 paniere 200 € → 1.596 € a rischio 1% (DD −22%), 8.100 € a 2% (DD −41%), 10x sul capitale intero azzerato al primo trade.
**Rimossa (05/11, decisione dell'utente)**: guadagno troppo piccolo in assoluto per il tempo e il rischio rispetto a W2 settimanale; tolti modulo, alert, dati e vista dalla dashboard (codice nella storia git, commit 5000e34). Resta la ricerca in research/intraday/.

### Studio dell'utente · 07/11 — liquidazioni vicine (stima Binance) come calamita e confluenza con S/R · NON FUNZIONA per W2
Mappa = `radar/liqmap.build` (la stessa della dashboard: 21 giorni di OI orario Binance, leve 10/25/50/100x, metà long/metà short),
una al giorno dal 2021-01 al 2026-11 (2.110 giorni); preregistrazione e script in research/liquidazioni/. T1 calamita: il cluster
significativo più vicino (mediana ±2,5%) viene toccato entro 1/3/7 giorni quanto un livello qualsiasi alla stessa distanza
(effetto da −0,2 a +2,1 punti, segni opposti fra 2021–23 e 2024–26): 0/6. T3 confluenza: rimbalzo al tocco 42,2% se il cluster è
in una zona S/R contro 43,3% fuori (p 0,57): 0/2. T2 direzione: con squilibrio entro ±5% ≥ 20% il lato più pesante si tocca per
primo nel 71,4% dei casi contro 64,9% atteso dalle distanze a 1 giorno (+6,5 punti, p < 0,001, uguale nelle due metà; placebo −0,5),
+1,8 a 3 giorni e +0,5 a 7: 1/3, la famiglia non passa. Controlli dopo il risultato: lo squilibrio ha correlazione 0,63 con il
rendimento delle 24 ore precedenti e il solo momentum di 24 ore fa +4,1 punti; quando squilibrio e momentum sono opposti +6,9 (n 138,
p 0,11). Le balene Hyperliquid (posizioni pubbliche) oggi sono quasi tutte short con liquidazione a +20–150%: non fanno livelli vicini.
**Lezione 81**: le liquidazioni stimate non attirano il prezzo e non rendono più solidi supporti e resistenze; lo squilibrio
sopra/sotto descrive le 12–24 ore successive, in gran parte come momentum di breve, e sparisce sull'orizzonte di W2 (settimane).
Restano contesto in dashboard (pagina Liquidazioni, card in Oggi); il book orario (radar/orderbook.py) si giudica solo dal vivo.

### Ciclo intraday 2 · 09/11 — BTC, ETH, SOL, 1h–4h, leva 2–5x, 10k, long e short · NON ADOTTATO
Dati e motore comuni (research/intraday2/), regole preregistrate (PIANO.md), scelta sul 2021–23 e giudizio sul 2024→oggi.
A (trend e rotture 4h, 8 varianti): nessuna passa; la migliore del 2021–23 è la peggiore dopo; solo l'incrocio Ichimoku TK ha un
vantaggio reale ma sottile (PF 1,10). B (ritracciamenti 1h, 8): tutte negative, i costi (~0,12R) mangiano tutto. C (flusso e
derivati, 8): nessuna; l'OI in aumento aiuta un po' il momentum ma non basta. D (uscite e leva su Ichimoku): E4 (stop 2 ATR, metà a
+2R, pareggio, trailing 3 ATR) passa 7/7 sul 2024→oggi (10k → 29k dal 2021, DD −17,6%); la "costante" 5%/10% prende profitto troppo
presto (16k); la leva fissa 2–5x porta il DD a −66/−96%, conta il rischio per trade. La revisione critica la boccia: 2024→oggi già
visto, ~2.700 configurazioni provate, con ingresso 1h dopo l'alert o slippage 0,2% scende sotto soglia, sul 2020 e su alt nuove PF ≈ 1.
**Lezione 82**: nell'intraday a mano su BTC/ETH/SOL non c'è un vantaggio che regga a costi e ritardi reali; le uscite non creano un
vantaggio, lo raccolgono (trailing sui vincenti > target fissi vicini); la leva si governa con il rischio per trade, non con il
moltiplicatore. Un fuori campione già visto non basta: serve un test su dati mai usati e i costi dell'esecuzione manuale nel piano.

### Studio dell'utente · 07/11 — Strategia short dedicata su BTC settimanale (S1–S7, tutti i dati) · NON ADOTTATA (solo test)
Riferimento: i 4 short di W2 dal 2021 (tutti positivi, +29,5% composto). Dal 2021 a 1x: W2 com'è 120,4k (DD −22,7%, MAR 2,34);
W2 long + S1 short di regime 93,2k (DD −37,8%); W2 long + S5 short sui top di distribuzione 110,9k (DD −24%, 1 solo trade);
S1–S7 da sole tra −0% e +33%. Placebo (ingressi casuali nello stesso regime): nessuna regola nuova lo batte (p 0,26–0,71).
Senza il filtro "SMA40 in discesa" si va short nelle correzioni dei rialzi (2021-06/09, 2024-09, 2025-04). Variante D1 (short W2
senza filtro di flusso, scelta dopo i risultati): 152k con lo stesso DD, ma il vantaggio è un trade (rientro maggio 2022) e nel
2018–20 è peggiore (MAR 0,33 contro 0,62). Solo 4 bear indipendenti dal 2018 (2 dal 2021): campione minimo.
**Lezione 80**: gli short di W2 (regime ribassista confermato + EMA21 + flusso) sono già la versione migliore; regole short più
aggressive comprano rumore. D1 al massimo su carta. File in research/short_w2/.

### Studio dell'utente · 05/11 — MACD settimanale 12/26/9 long/short (flip sugli incroci) su BTC, ETH, SOL · NON ADOTTATO
I 7 trade dell'utente su SOL sono tutti incroci del MACD settimanale, ma la regola meccanica ne produce altri 5 in perdita
(−56%, −27%, −28%, −34%, −20%) e due uscite (30 e 95) sono minimi visti col senno di poi: ×52,6 la lista contro ×3,2 la regola
sullo stesso periodo. Dal 2021 (10.000 $, 1x, 0,1%/lato, ingresso all'apertura del lunedì): BTC 22,2k (DD −46%) contro W2+MACD
~122,7k (DD −22,7%) e B&H 27,8k; ETH 44,0k (DD −56%); SOL 302k (DD −82%) contro B&H 633k. Instabile: parametri 8/21/5 e 19/39/9
azzerano SOL, dal 2024 nessuna variante guadagna su SOL, togliendo lo short 2022 i risultati si dimezzano.
**Lezione 79**: l'incrocio MACD settimanale funziona come filtro (com'è in W2), non come strategia a sé; una lista di trade
segnati a mano sovrastima la regola perché omette i falsi segnali. File in research/macd_flip/.
Seguito (famiglia Z, pallino verde sotto lo zero + EMA/SMA): 4–7 segnali per asset dal 2021; BTC in perdita in ogni variante
(Z1 8,9k), ETH 23k (DD −44%, sotto B&H), SOL vince solo per il trade di gennaio 2021; filtri EMA20/EMA50 e short speculari non
migliorano in modo coerente. Segnale del 13/04/2026 reale su tutti e tre (SOL ancora attivo +14%; BTC/ETH chiusi in perdita e
rientrati a luglio, oggi +23%/+34%). Non adottato: al massimo contesto discrezionale.

### Studio dell'utente · 04/11 — S/R + confluenza di volume e flusso AL TOCCO (BTC giornaliero/settimanale, Brent) · NON FUNZIONA
Nuovo rispetto ai test passati: zona da frattali che coincide con un nodo di volume (HVN 365 giorni) e comportamento della barra di tocco
(assorbimento, rifiuto, delta taker concorde, divergenza CVD). 28 configurazioni preregistrate, P1 2021–26 / P0 2018–20, target 2R.
Giornaliero: zona confluente −0,08/−0,04R contro zona NON confluente +0,08/+0,08R (la confluenza peggiora); + delta concorde +0,06/+0,02R
(placebo 69°/38°); assorbimento/rifiuto/divergenza 2–6 casi. Settimanale: 2–42 eventi, tutto vicino a zero. Unica traccia: rottura di
zona confluente con volume ≥ 1,5× e flusso concorde +0,21/+0,19R (placebo 88–90°, ~3 trade l'anno, +3% in 6 anni a rischio 1%).
Come filtro di W2+MACD: niente long sotto resistenza confluente 89.041 $ (salta 2024-09 +31%); metà fuori su resistenza confluente con
flusso contrario MAR 52,9 ma peggio del dimezzamento casuale (1,5° percentile). Brent: indistinguibile dal caso. research/sr_volume/.
**Lezione 77**: anche guardando la reazione al tocco, supporti/resistenze con confluenza di volume non danno vantaggio su barre giornaliere
e settimanali; ciò che resta non testabile con dati gratuiti è il book (ordini limite, iceberg) e l'intrabarra 1h/15m.

### Studio dell'utente · 04/11 — Brent: stessa strategia dell'argento (stessi parametri) · NON FUNZIONA; alert su carta attivati
Dati Brent (Sina OIL) giornalieri dal 11/2016. Short flip primario dal 2021: 33 trade, 36% vincenti, −0,20R medio, rischio 1% → −6,6%,
placebo 30° percentile; varianti senza filtro medie con stop più largo positive nel 2021–26 (+0,21R) ma nulle nel 2016–20. Long flip
2R +0,30R / 2016–20 +0,51R (variante scelta fra 26: da confermare); long di rimbalzo ≈ 0. Buy&hold 2021–26 +88% (DD −54%). research/brent/.
**Lezione 76**: anche sul petrolio lo short sul ritest di un supporto rotto non ha vantaggio. Su richiesta dell'utente la strategia è
seguita su carta con alert Telegram (radar/commod.py, argento e Brent: rottura, prezzo nella zona di ritest, segnale con stop/target,
invalidazione, esito), dichiarata "non validata" in ogni messaggio.

### Studio dell'utente · 04/11 — argento: short sul ritest di un supporto rotto (dai suoi grafici) · NON FUNZIONA
Dati XAG spot giornaliero (Sina, dal 2006; orario solo da 09/2026, versione oraria non testata). Regole oggettive preregistrate (zone da
frattali giornalieri/settimanali come radar/levels.py, rottura con chiusura sotto la zona, ritest entro 20 giorni, medie ribassiste, stop
sopra la zona + k·ATR, target zona successiva/2R/3R/trailing). 2021–26: short flip 24 trade, 21% vincenti, −0,54R medio, rischio 1% →
−12,2%; peggio del 96% degli short casuali nello stesso regime; tutte le 16 varianti negative; 2011–20 −0,04R. Long speculare −0,03R,
long di rimbalzo su domanda +0,04R (42% vincenti): nessuno distinguibile dal caso. Le zone dell'utente coincidono con quelle oggettive
(47–49, 32–34; 56,5–59 sta appena sopra la zona oggettiva 54,4–56,5). File in research/argento/.
**Lezione 75**: anche sull'argento il trading sui soli S/R (ritest di un supporto rotto) non dà vantaggio, anzi fa peggio del caso:
i livelli sono una mappa, non un segnale (conferma lezioni 68 e TA1).

### Check dell'utente · 04/11 — W2 + MACD su top 50 crypto e 50 indici azionari (parametri identici) · PASSA SOLO BTC
Criteri preregistrati (crypto: ≥ 8 trade, MAR ≥ 10, DD ≥ −35%, batte B&H scalato, positivo senza i 2 migliori, ≥ 3 anni; indici senza flusso:
≥ 6 trade, MAR ≥ 3, DD ≥ −25%, batte B&H scalato dal 2021 e nel 2015–20). Crypto: 48 simulate, passa solo BTC (in campione); quasi:
TRX (MAR 60,9, DD −42%), INJ (19,4, −42%), SOL (16,0, −52%), ETH (6,2, −41%), placebo p 0,01–0,035 (compatibili col caso su 48 prove);
17 su 31 con storia piena perdono, DD altcoin −34%…−94%. Indici: 20 su 50 reperibili (Europa ed emergenti non Cina non disponibili
da fonti pubbliche), 0 passano; migliore S&P 100 (MAR 4,9 dal 2021, ma −15% nel 2015–20, placebo p 0,13); USA sotto il B&H scalato,
Cina/HK/EM in perdita. Tabelle in research/top50/.
**Lezione 74**: il vantaggio di W2 + MACD è specifico di BTC (volatilità, trend e filtro di flusso perp): non si trasferisce né alle
altcoin (limite = drawdown) né agli indici azionari (limite = trend troppo regolari o troppo erratici).

### Giro notturno · 03/11 — convalida fuori campione di C (metà a +30%) e B′ (metà su cluster di liquidazioni) · NON CONVALIDATE
Stessi parametri, campioni nuovi. C: ETH MAR 6,15 → 6,69 (senza il trade 2023-01 5,82), SOL 23,85 → 9,58 (taglia i due trade da +300%),
BTC 2018–20 7,00 → 5,15 (taglia il +146% del 2020): 1/3, dipende da un trade. B′: ETH 6,15 → 9,0–11,1 ma placebo interno p 0,49–0,77,
SOL 23,85 → 17,32 (DD −57%); anche su BTC 2021–26 il placebo interno dà p 0,43. OI ETH/SOL disponibile solo dal 2021-12.
**Lezione 73**: le uscite parziali nate su BTC 2021–26 non reggono fuori campione: C taglia le code destre che fanno il rendimento,
B′ non si distingue da un dimezzamento casuale negli stessi trade. W2 + MACD resta invariata; C e B′ archiviate (non più seguite).

### Confronto approfondito · 03/11 — W2+MACD contro "metà su cluster di liquidazioni" (d2) e "metà a +30%" (research/w2_vs_d2_confronto.txt)
Dal 2021, 1x: A W2+MACD 121.989 $ (DD −22,7%, MAR 49,4, CAGR 53,5%, 30,6% dei giorni sotto −10%); B d2 originale 142.870 $ (−19,9%,
66,9); B′ d2 con OI corretto 142.215 $ (−19,9%, 66,5, 6 tagli, 2021-08 da +7,9% a +2,9%, 2021 +168% contro +188%); C metà a +30%
137.195 $ (−19,9%, 64,0, 16% dei giorni sotto −10%). Il miglioramento di B′ su A arriva tutto dal 2023-07 in poi (MAR 15,9 contro
8,7); nel 2021–23 B′ rende meno (278,7% contro 322,5%). Decisione invariata: d2 e C su carta.

### Studio dell'utente · 03/11 — liquidazioni e open interest (proxy dal 2021), S/R da leva · d2 SU CARTA
Dati: OI Binance USDT-M 5 minuti dal 2021-01 (recuperato anche il 2021), liquidazioni reali solo coin-margined 2023-06 → 2024-10;
Coinglass non usato (nessuno storico, termini d'uso). Proxy delle liquidazioni (calo di OI × prezzo × volume): correlazione giornaliera
0,61 con le reali (il solo |movimento| fa 0,81), coglie il 62% delle grandi giornate.
- Dopo una cascata di liquidazioni LONG il prezzo NON rimbalza (−1,8% a 7 giorni rispetto alla media, 0/12 combinazioni positive);
  dopo una cascata SHORT il rialzo continua (+1,2% a 7 giorni, 12/12 positive, effetto piccolo). Long autonomo dopo capitolazione,
  ingresso anticipato di W2, blocco con OI al massimo, uscita con OI+funding alto: tutti falliscono. Zone di liquidazione/OI come S/R:
  reazione 55,8% contro 53,3% su livelli casuali (p 0,075, sotto soglia).
- **d2**: vendere metà del long W2 quando la chiusura è entro il 4% sopra un grande gruppo stimato di liquidazioni long (leve 10/25/50
  dall'aumento di OI): 10k → 142.870 $ (W2+MACD 121.989 $), DD −19,9% (−22,7%), MAR 66,9 (49,4). **Revisione: SU CARTA** — un errore
  di allineamento orario dell'OI (55 minuti di futuro) corretto cambia 31 dei 56 giorni-segnale e fa fallire di poco il walk-forward
  2021–23; placebo corretto (dimezzamenti casuali dentro i long) p 0,015–0,04, non regge oltre 100 prove; il guadagno nasce da 7 decisioni
  e 2–3 trade; una regola banale "vendi metà a +30%" fa 1.272% / MAR 64. Da seguire su carta (≥ 3 nuovi long).
### Ingressi/uscite di W3.1 · 22/11 — DCA, uscite a scaglioni, TP, stop, distribuzione, 7 giorni (research/ingressi_uscite/, PREREG 08da8cc) · NESSUN MIGLIORAMENTO
W3.1 27.190 $ (DD −9,8%); DCA lun/mer/ven 24.039, DCA 3 settimane 18.092, metà + ritracciamento 21.548; uscita metà + conferma
24.401, trailing 2,0/3,0 25.271; TP 1/3 a +3R mai toccato; stop 2,25/2,75/3,0 ATR 28.242 (DD −15,7%) / 24.183 / 22.879; senza
distribuzione 20.694 (DD −12,8%), conferma 2 domeniche 23.889, soglie ×0,8/×1,2 28.083 / 26.018 (1–2 trade, senza potenza);
sette giorni 23.644. Holm: nessuna. Book e liquidazioni (research/book_liq, 15 giorni): nessun supporto misurabile, rifare 20/12 e 03/2027.
**Lezione 127**: "Dorito" (@CryptoJelleNL) = Leledc Exhaustion Bar, versione InSilico 40/10. Ricostruito dal sorgente pubblico: riproduce 8/8 i
triangoli del post sul 3D, con barre che ripartono ogni 1 gennaio. Su BTC dal 2018 non funziona:
- **Da solo:** sotto il buy & hold in ogni periodo (S1 3D dal 2021: 5,2k contro 20,8k); gli short a 1x si azzerano.
- **Dentro W3.2:** come uscita peggiora (W1 68,8k e DD −28% contro 78,5k e −21%); come filtro anche (W3 52,8k).
- **Placebo:** p 0,44–1,00.

**Lezione 128**: opzioni come bussola della direzione di BTC (research/opzioni_direzione, PREREG 14cadc0, 8 varianti, Holm, revisione critica):
- **Direzione:** skew 25-delta, put/call dei volumi e variazione del DVOL non predicono la direzione a 7/30 g: in OOS il segno si inverte o ρ < 0,10; su ETH nemmeno. Come regole dal 2021: 2–19k contro 84,3k di W3.2.
- **Massimo dolore (proxy dal volume, validato sull'OI di oggi):** il prezzo ci va nel 31–44% delle scadenze, placebo p 0,64. Il 27/11/2026: massimo dolore 70.000 $, regolamento 61.600 $.
- **Ampiezza:** il livello del DVOL predice l'ampiezza a 30 g (ρ OOS 0,48, p esatto 0,007, ≈ 0,06 con Holm): controllo positivo, mai per il lato. DVOL sopra la volatilità poi realizzata nel 72% delle settimane: comprare senza segnale costa.
- **Regola:** per put o call resta B0r (lato di W3.2, 20–50 g, alla pari, 5%). Saltare B0r quando le opzioni sono care toglie vincenti.
- **Metodo:** placebo a slittamento circolare con N slittamenti distinti ha p minimo 1/(N+1): riportare il p esatto. Una regola buona solo in OOS (V2, specchio di V1) non è un vantaggio.

**Lezione 129**: SOL con W3.2 (research/sol_ciclo, PREREG d38c760, revisione confermata; dati solo dal 2021): non operabile.
- **Base:** 80.661 $ al 25% (BTC 84.820 $), DD −39,8%, WR chiuse 45%, −10% dal 2024; tre long fanno il risultato (senza il migliore 27,6k).
- **Solo long:** peggio (63,0k, −33% dal 2024): gli short erano la parte buona.
- **Cancello ETH:** il filtro migliore (78,0k, DD −29,6%, placebo p 0,0025 con Holm) ma WR 55% e −6% dal 2024: un filtro significativo non basta.
- **Terza gamba (10k accanto a 30k+30k):** non migliora; senza il long ott. 2023 → gen. 2024 1,73 contro 1,81, dal 2024 peggiora il conto.
- **Riapertura:** solo con dati dal vivo (registro su carta di V2, ≥ 6 chiuse ≈ 3 anni, WR ≥ 60%, rendimento positivo, DD ≥ −30%).

**Lezione 130**: MACD settimanale 12/26/9 su SOL "compra da −3 a −50, vendi da +10" (research/macd_sol, PREREG a5f2206; 4 regole, 8 innesti in W3.2, 3 candidati costruiti in IS, Holm m = 13): niente funziona. Le soglie in dollari pesano 10 volte di più a 20 $ che a 200 $: la regola letterale compra all'inizio del bear 2022 e chiude a 8.292 $ (DD −93%, 3 trade; B&H 374.895 $); normalizzata o con stop −20% non migliora. Dentro W3.2 il MACD non serve: l'uscita "+10 equivalente" non scatta mai su BTC/ETH (W3.2 esce prima), il filtro tocca pochi short (ETH meglio ma placebo p 0,27). Il candidato SOL scelto in IS (W3.2 + cancello ETH + uscita MACD ≥ +10 $, CAGR/DD IS 3,60) in OOS fa 21.454 $ con WR 43%, vicini sotto il B&H, placebo p 0,09. Il livello del MACD non è un segnale; un'uscita aggiunta senza il filtro d'ingresso corrispondente crea trade di una settimana che falsano il WR. Su SOL solo registro su carta. 

**Lezione 131**: monete emergenti (rank 101–200 alla classifica di inizio anno, punto nel tempo; budget 1%, 5 posizioni, 0,2%
per lato; research/emergenti, PREREG 1110e53): 0 varianti operabili su 10.
- W3.2 com'è: 19,8k $ su 10k di budget (DD −55%, OOS −19%).
- **Solo long: 5,4k $ (DD −81%, WR 28%; ultimi 12 mesi WR 18%)**: "i long sono in netto positivo" è falso.
- Solo short: 13,9k $, DD −21%, WR 52%, ma il placebo non passa Holm (0,060). Inoltre:
  - il vantaggio sta nelle fasi ribassiste delle alt (quattro semestri negativi nel 2023–24, OOS +9% in tre anni con WR 41%);
  - il guadagno dell'ultimo anno è soprattutto non realizzato (5 posizioni aperte e correlate valgono +1,4k $ dei +3,9k $);
  - da tenere solo sulla carta.
- Lo stop di W3.2 sulle emergenti è al 50% (long) e all'83% (short) dall'ingresso. A 5x è sempre oltre la liquidazione (5x
  fisso azzera il budget); a 2x lo è per metà dei long. La leva adattiva evita le liquidazioni ma porta il DD a −97%. Sulle
  monete piccole si usa la size di W3.2 (≤ 1x) oppure nulla.
- Filtri di qualità, cancello BTC (con o contro), trailing 2,0 e uscita EMA 10 non migliorano.
- Nei dati delle monete piccole vanno controllati in automatico i cambi di denominazione (salti > 3x con apertura = chiusura
  precedente / 10ⁿ): un solo cambio non corretto (BNX 1:100) bloccava una quota per 13 mesi.

**Lezione 132**: fonti nuove gratuite per gli ingressi di W3.2 (research/dati_nuovi, PREREG ba77738, 9 varianti, Holm m = 9):
nessuna passa. Le fonti provate sono COT CFTC degli asset manager CME, base dei future Deribit, funding medio Binance/Deribit/
Hyperliquid, hash ribbon dei miner, flussi e saldo sugli exchange CoinMetrics.
- **Filtri d'ingresso (A):** costano su BTC (COT-A 26,6k, base 49,7k, funding 61,9k contro 84,8k): bloccare un ingresso di W3.2
  sposta o salta il trend invece di evitare la perdita. MINER-A migliora solo ETH (dominato dal trade 06/2024), capitale insieme più basso, vicini incoerenti; il placebo
  (p 0,042) misura il confronto con un filtro casuale, non con W3.2 (la mediana dei filtri casuali peggiora W3.2).
- **Ingressi aggiuntivi o anticipati (B/E):** al posto del flusso perp contrario aggiungono 5–8 operazioni con WR del 45–75% e
  DD fino a −51%. Il flusso perp resta l'unica informazione che separa (conferma delle lezioni 86 e 97).
- **Analisi delle 11 perdite:** le perdite vengono da long al cambio di regime, long in trend affollati e short dopo un crollo:
  caratteristiche di prezzo e di leva che nessuna fonte nuova isola.
- **Movimenti persi:** sono quasi tutti contro il regime, per scelta.
- **Abbonamenti:** nessun abbonamento (CryptoQuant, Coinglass) giustificato senza un'ipotesi nuova. I flussi exchange
  CoinMetrics sono "flash" (non point-in-time): non adottabili.
- **Metodo:** il codice dei segnali va committato con il PREREG o prima, perché l'ordine sia provabile con git.

**Lezione 133**: ridurre la dimensione di W3.2 invece di bloccare gli ingressi (research/dimensione, PREREG f558fb4, 4 varianti,
R 0,125 invece di 0,25, Holm m = 4): nessuna passa e W3.2 resta com'è.
- "Affollato" (OI a 28 g o funding 7 g oltre il p90 dell'anno) migliora ETH (47,0k contro 39,6k $, DD −21,6 contro −27,5,
  grazie al long del 06/2024) ma su BTC dimezza solo vincenti (68,8k contro 84,8k). Capitale insieme −6,9%, vicini instabili.
- "Long giovane" (≤ 3 settimane sopra la SMA40) e l'unione delle due regole toccano 12–14 operazioni su 19: riducono il DD
  per effetto scala ma costano il 22% di capitale; il CAGR/DD non migliora in modo apprezzabile e le riduzioni casuali di pari
  numero peggiorano W3.2 quasi sempre. Su BTC (WR long 92%) qualunque riduzione colpisce soprattutto vincenti.
- "Short oltre il 35% sotto la SMA40" migliora ovunque tocchi (BTC dal 2018 269k contro 243k, DD −30,4 contro −37,3), ma cambia
  3 operazioni: vicino al 30% sotto W3.2, placebo p 0,10. È un'osservazione, non una regola.
- Un placebo basso (p 0,002–0,02) con mediana del placebo sotto W3.2 dice solo che la selezione batte il caso, non W3.2: il
  confronto decisivo resta con W3.2 e con il capitale.
- I casi guida non sono coperti dai dati: BTC 01/2018 non ha OI né funding. Le perdite grandi dei long restano un rischio
  accettato da W3.2 (tetto al 25%).

**Lezione 134**: timeframe di W3.2 e flusso multi-exchange (research/timeframe, PREREG 1e179aa con motore, 896 simulazioni, revisione confermata):
- **Timeframe:** nessuna candela (4h, 1–5, 10, 14 giorni; parametri in candele o a orizzonte costante; tutte le fasi) batte la settimana chiusa la domenica. Candele brevi = 2–45 volte le operazioni e calo massimo 15–60 punti peggiore; le medie allungate in proporzione non recuperano.
- **Giorno e ora di chiusura:** la domenica è 1ª su 7 giorni in BTC 2018/2021, ETH 2021 e BTC 2023–26 (2ª negli altri); ora per ora (42 chiusure) 1ª su BTC 2021, 2ª su ETH. Attesa realistica = mediana dei giorni (lezione 94).
- **A posteriori, non candidati:** giornaliero su ETH (108,9k, ma 3 trade = 60% del rendimento e BTC −45%), candele 2–5 giorni nel BTC 2018–22 (crollano nel 2023–26).
- **Flusso Binance + Bybit + OKX (Coinalyze dal 2020):** concorda con Binance al 96–98%; in W3.2 BTC meglio (60,8k contro 55,7k dal 07/2021, OOS identico), ETH peggio (18,3k contro 22,7k): non adottato.
**Lezione 135**: strategia di uscita per W3.2 (research/uscite, PREREG 9e60cb9 con motore, 14 regole, due revisioni di cui una con simulatore indipendente: 0 scarti su 81 righe):
- **0/14 passano il criterio "via di mezzo"** (capitale ≥ 90% di W3.2 e DD migliore di ≥ 3 punti o restituzione −15 punti). W3.2 non cambia.
- **Stop −20% dall'ingresso:** su BTC dal 2021 non scatta mai; BTC 2018 ×0,90 (DD −40,1 contro −37,3), ETH ×0,94 (DD −29,7 contro −27,5). Aiuta in 2 episodi su 38, costa in 3. È una scelta di rischio, non una protezione.
- **Prese parziali a livelli fissi:** G1 (1/3 a +10%, 1/3 a +20%) dimezza il DD su BTC 2021 (−12,0%) ma ×0,67 dal 2021 e ×0,33 dal 2018; 27 operazioni su 33 salgono di altri 10 punti dopo +10%.
- **Stop a scalini (+30/−10 scelto in IS):** ×0,69–0,73 su BTC; perdono i rientri (6 su 7). Senza rientro BTC 2018 323k ma ETH ×0,83: a posteriori.
- **Limite di restituzione:** metà al −50% dal massimo pari sull'insieme (×1,00, DD −18,8) ma ETH ×0,80 e BTC 2018 ×0,84; uscita totale ×0,31–0,83.
- **Uscite dai dati** (flusso perp 3 exchange, DVOL, MVRV, OI, liquidazioni): FLOW ×1,25 sull'insieme, ma "metà 30 giorni dopo la prima chiusura a +15%" senza dati fa ×1,24–1,32 e un giorno a caso sulle stesse operazioni ×1,27–1,41 (FLOW sotto la mediana, p 0,75–0,82). Effetto di periodo: ×0,92–0,99 fino al 2022, ×1,26–1,42 dal 2023.
- **Metodo:** (1) un'uscita informata da un dato si confronta con la stessa uscita a calendario e con un placebo sul solo giorno, a operazioni fissate; se tutte le fonti "funzionano" insieme e solo dal 2023, è il periodo. (2) L'OOS è una fetta della corsa continua: ripartire da flat crea operazioni mai esistite (short fantasma del 02/01/2023).
**Lezione 136**: controllo complessivo dei numeri mostrati (04/12/2026, stato/controllo/C1–C6.md), partito da un'opzione molto dentro al denaro valutata −1.478 $ invece di circa +5.900 $:
- **Una quotazione sola non è un prezzo.** Il «denaro» di un contratto poco scambiato può essere un segnaposto (5 $ su un valore di 13.900 $). Ogni prezzo preso da un book si confronta con un riferimento indipendente (valore teorico con la volatilità e il termine dell'exchange, contratto gemello, valore intrinseco) e, se non regge, si usa il riferimento dichiarandone l'origine. Stessa classe nel Wallet: prezzo «attuale» da una fonte sola, anche ferma da ore.
- **Ogni numero porta la sua data e la sua unità.** Trovati: VIX e Treasury in punti scritti come percentuali; valori di cinque giorni diversi sotto «chiusura di ieri»; ETH alla chiusura sommato a BTC dal vivo; una scadenza già passata fra le prossime; un supporto già rotto in giornata mostrato come primo supporto.
- **Un dato mancante non è zero.** Funding provvisorio letto per una pagina sola (47 monete su 106 senza metà mese) trattato come assente; monete senza spot ferme a «dati insufficienti»; prezzi sotto 0,00001 $ arrotondati a una cifra (SHIB: leva 10x e stop a 0%).
- **I numeri di W3.2 di BTC ed ETH erano giusti** (ricalcolo indipendente di ingresso, stop, risultato, prossima decisione): gli errori stavano nei moduli di contorno, nati dopo e meno provati.
- **Metodo che ha funzionato:** sei controllori in sola lettura, ognuno con un ricalcolo o una fonte indipendente e la caccia alla stessa classe d'errore; poi una correzione alla volta con il test che riproduce. Un risultato salvato prima di una correzione va ricalcolato (versione del calcolo nel file: scanner `REGOLE`), altrimenti l'errore resta in pagina fino al ciclo successivo.
- **Descrittivo (38 operazioni):** dopo +30% 13 su 24 chiudono sotto +30% ma una sola sotto +5%; a −10% se ne riprendono 5 su 13, da −15% 2 su 7.
**Lezione 126**: la "v1 · voto di 17 indicatori" dell'utente (trend, momentum, rottura e OBV giornalieri e settimanali; long ≥
+0,50, short ≤ −0,90, uscita a ±0,25; research/v1_confronto) si riproduce esattamente (184.406 $ dal 2018, 30 operazioni, anche
con i dati di Radar). Batte W3.2 solo nel 2018–21, dove sono state scelte le soglie (84,5k contro 54,9k $). Nel 2022–26, mai
visto, fa 21,8k $ (DD −34%, 42% in guadagno) contro 44,0k $ (DD −21%) di W3.2. Senza le 3 operazioni migliori vale ×1,05 dal
2018 (W3.2 ×6,1). Placebo nel 2022–26 p 0,11; 0 combinazioni su 125 di soglie vicine sopra W3.2; con un giorno di ritardo −32%. Il
50/50 a capitali separati abbassa il CAGR senza ridurre il DD (correlazione 0,65). Nei giorni in cui è in posizione solo lei, la v1
rende +5% annuo, W3.2 da sola +53%. W3.2 dal 2018 con `weekly.simulate` continuo fa 241.439 $; i 209.002 $ dell'utente vengono
dalla chiusura d'ufficio del long al 31/12/2020 (−12%) e da un giorno di dati in più, non da flusso, date o costi. Un voto di
indicatori di prezzo non aggiunge informazione al flusso perp (conferma delle lezioni 86, 117 e 119). Al massimo un confronto
informativo "non in uso", mai una strategia o un affiancamento. Nei confronti di lungo periodo W3.2 va simulata continua: cucire
due periodi chiudendo le posizioni sposta il risultato in modo rilevante. Quando si uniscono frame, va controllato che il flusso
non resti vuoto (un'unione al 01/09/2019 cancellava le operazioni del 2020).
**Lezione 125**: indicatore UTXO P/L Count Ratio (CryptoQuant) come supporto a W3.2, testato con il sostituto MVRV CoinMetrics
(research/utxo_pl, PREREG bdada1a). Il sostituto coincide con 6/10 finestre del grafico (perde i segnali brevi 2023 e metà 2026);
oggi (24/11/2026) è capitolazione con la soglia del 10% a 4 anni (MVRV 1,13 contro 1,20), non sotto 1,0. Nessuna regola passa i
criteri: chiudere lo short in capitolazione fa +4.068 $ dal 2021 (+56.663 dal 2018) ma cambia un solo trade, placebo p 0,13 e i
quattro vicini sono sotto W3.2; non aprire short in capitolazione non cambia nulla dal 2021; chiudere il long in euforia costa
−15.000 $ dal 2021 perché l'euforia arriva all'inizio dei rally. Lo short del 16/11 sarebbe stato chiuso il 19/11 a 63.131 $
(movimento +3,3%) contro +8,5% tenendolo al 24/11. Con 1–3 fondi di ciclo per campione un indicatore di ciclo on-chain non è verificabile
come regola su W3.2: al massimo è contesto da leggere, non un'uscita. Un miglioramento del finale in entrambi i periodi non basta se dal 2021 dipende da un solo episodio e non regge a soglie vicine; i confronti sui trade aperti vanno fatti movimento contro movimento e senza indicazioni sulla posizione.
**Lezione 124**: peso del capitale fra BTC ed ETH con W3.2 (research/peso_btc_eth, PREREG c7d618a). Dal 06/2020 il CAGR/DD del
conto unico cresce con la quota di BTC in ogni periodo e in ogni data di partenza (50/50 2,44 · 2/3 2,62 · 100% 2,92; OOS 2023→
1,13 · 1,21 · 1,33); la regola preregistrata sceglie BTC 100% e passa i 4 criteri (6/6 date, DD OOS −27,0 contro −24,5).
Ricampionamento: 73% (limite superiore: eredita il bias). Il vantaggio non viene da un DD più piccolo (ETH pesa 3,8 punti
su 20,6 nel DD massimo; più BTC peggiora un po' il DD) ma dal rendimento più alto di BTC (2020, 2022–24; ETH vince solo nel 2025),
in parte gonfiato dal fatto che W3 è stata sviluppata su BTC. Ribilanciare ogni gennaio peggiora sempre. Una griglia di pesi che
cresce in modo monotono sceglie per forza l'estremo: nei prossimi studi va dichiarato prima un limite di concentrazione. Con un asset
servito a sviluppare la strategia il gate non basta: va confrontato con la soglia di pareggio (qui il vantaggio si azzera con −10
punti l'anno su BTC, su un distacco di ~18). Revisione: 100/0 non promosso; 50/50 resta; 2/3–1/3 solo come preferenza dell'utente.
**Lezione 123**: W3.2 su 79 crypto valutabili (top 200 di oggi e del 2020, dal 06/2020) e 124 azioni (top 100 di oggi e del 2019,
dal 2020): con i parametri di BTC nessuna altcoin passa criteri, conferma e placebo con Holm (ETH e STX passano 1–5 ma non Holm su 79);
top 200 del 2020 0 su 54; azioni 0 su 124 anche con il flusso Chaikin 20 sedute. Il cancello "solo nel verso di W3.2 su BTC" porta
il DD mediano delle altcoin da −56% a −39% e fa passare solo TRX (87,2k $, DD −22,5%, WR 83%, 12 trade, p 0,0005; due trade fanno
quasi tutto: senza i due migliori 17,0k $); BTC + ETH + TRX: CAGR/DD 2,13 contro 1,80 dal 2021, ma dal 06/2020 il semplice
ripeso BTC 2/3 – ETH 1/3 fa meglio (2,62). Il placebo e Holm non proteggono dalla concentrazione su 1–2 movimenti: nei prossimi
studi servono sempre "senza i due migliori" e il confronto con il ripeso dei capitali già in uso, e 20.000 prove di placebo
quando Holm è su più di 20 asset. Trailing e rischio per classe non migliorano in OOS. Uno screener
annuale "chi ha passato i criteri" perde contro BTC + ETH (8,5k contro 22,8k dal 2022). SOL (DD −40%, WR 48%, −10% dal 2024) e TAO
(−35%) non vanno operati con W3.2. research/w32_asset2/README.md (PREREG f40f7a6).
**Lezione 122**: opzioni su BTC (ciclo notturno 24–25/11, research/opzioni_studio, PREREG e9cc4fe + due addendum, superficie di
volatilità Deribit 2018–26 da scambi veri). Comprare opzioni non crea un vantaggio proprio: la regola in uso sulla carta (segnale
di W3.2, call/put al venerdì più vicino a 30 giorni fra 20 e 50, alla pari, 5% del conto, vendita all'uscita di W3.2) vale
45–48k $ dal 2018 su 10k e 27–28k dal 2021 sulle operazioni chiuse (prezzi veri e superficie), circa come W3.2 a metà, con perdita massima del 5% per
operazione. Scadenze 14/60/90 giorni, prezzi d'esercizio fuori o dentro, prese di profitto a 2×/3×, rinnovi, opzione al posto
dello stop e sei segnali indipendenti (tendenza, flusso settimanale, volatilità bassa, compressione, dopo cascata, cono contro
premio) non la battono in OOS: le occasioni "in più" sono esposizione alla salita di BTC (placebo p ≥ 0,22). Il ritardo
d'ingresso costa soprattutto oltre le 48 ore (il primo giorno dipende da 2 operazioni); la soglia "non entrare se BTC si è mosso
oltre il 3%" non è giustificata. I descrittivi che dipendono da 2–3 operazioni vanno dati con il conteggio migliorano/peggiorano. Errori da non
ripetere: simulare il riferimento con la regola esatta del tool (senza la finestra 20–50 giorni B0 era sbagliato, corretto dalla
revisione); verificare il cancello sul conto composto e non solo sulla mediana per operazione; dare il risultato come
forchetta (i prezzi ricostruiti spostano il conto composto fino al 15%); non eseguire filtri nati dalla diagnosi degli stessi dati.
**Lezione 121**: "compra quando la Zeiierman Trend Pressure è a −90, vendi a −20" (ciclo 3, research/zeiierman3, PREREG b421b1c,
13 configurazioni, tre periodi) non regge. Z-Trend giornaliera: 2018–20 8,5k, 2021–23 12,8k, 2024–26 8,7k da 10k, DD −40/−68%;
dal 2021 11,2k contro 21,1k del buy & hold e 78,5k di W3.2. Con stop a 2 ATR 13,3k / 21,5k / 11,4k, sotto il buy & hold in
CAGR/DD nel 2018–20 e 2024–26, DD −48%, placebo p 0,21, vicini 5/14. Ingresso alla risalita sopra −90, 4h, rilascio blu con W3.2
flat (lo "spiraglio" del ciclo 1): tutti in perdita in almeno due periodi su tre. Z-Pulse sotto −90 solo 4 giorni dal 2018, il
Core mai. Dentro W3.2 il long aggiuntivo da flat porta il DD a −48% e la vendita di metà a −20 abbassa il DD (−14%) solo perché
dimezza la posizione (placebo identico, p 0,51) e costa il 25%. Descrittivo: dopo "sotto −90" +6% a 30 giorni contro +3,5% (p
0,27), con minimo successivo fino a −44%; dopo "sopra −20" BTC sale ancora (+9,9%): la regola vende la forza. Il 20–22/11/2026 la
regola ha dato un buy mentre W3.2 è short: con W3.2 short il "buy" a −90 ha reso meno della media. Studio chiuso: tre cicli, 44
regole, nessuna. Non riproporre senza un'ipotesi diversa dal "range a 120 giorni". research/zeiierman3/README.md (PREREG b421b1c; revisione critica separata non eseguita: nulla adottato).
**Lezione 120**: il metodo di TraderA (linea su due massimi/minimi, rottura con slancio, ritest con confluenza EMA, stop sotto la
base della rottura, obiettivo alla struttura precedente) si riproduce con una regola: su LMT stessi numeri entro lo 0,5%
(calibrazione su un esempio), su NVDA 3 zone su 4. Applicata a tutti i casi non funziona: 20 azioni del Dow 2000 dal 2016, R medio
−0,3…−0,5 per trade in entrambi i periodi, WR 14–16%, uguale al placebo con gli stessi stop e obiettivi (p 0,21–0,70); short
sempre in perdita; confluenza e forza relativa non cambiano il segno; crypto con troppi pochi trade; dentro W3.2 né il ritest
come ingresso (58k $ contro 78,5k $) né metà all'obiettivo di struttura (67k $) migliorano. Il rapporto 3–4R mostrato nei suoi
piani si paga con l'85% di stop. Il suo eventuale vantaggio sta nella scelta dei casi: si misura solo in avanti (confronto.csv),
non con un backtest. research/tradera_test/README.md (PREREG 9da09c8; revisione critica separata non eseguita). research/tradera_test/README.md (PREREG 9da09c8; revisione critica separata non eseguita: nulla adottato).
**Lezione 119**: il Supertrend di TradingView (ATR 10, fattore 3; replica esatta di ta.supertrend, research/supertrend, PREREG
24d63a0) non è un segnale. Dal 2021 su BTC: inversione long/short 16.215 $ (4h, DD −61%, 293 trade), 3.477 $ (1D, DD −84%),
24.363 $ (1W, DD −83%); solo long 22.653 / 13.807 / 30.642 $ con DD −46/−54/−63%; solo short sempre in perdita; multi-intervallo
13.727 $ e 10.209 $; contro 78.474 $ (DD −21%) di W3.2 e 22.549 $ del buy & hold. 0 oggetti su 11 validi, 0 celle su 176 nella
mappa ATR 7–21 × fattore 2–4 (sul giornaliero 10/3 è la cella peggiore: il risultato dipende dal parametro), 0 su 7 su ETH; il
2018–20 brillante (58.522 $) non si ripete. Win rate 35–40%, un cambio a settimana sul 4h, uno ogni 38 giorni sul giornaliero,
uno l'anno sul settimanale; dopo un cambio il rendimento a 1–30 giorni non differisce dalla media (12 test, nessuno sotto 0,0042).
Dentro W3.2: al posto del trailing 73.584 $ (il cambio 1W non scatta mai prima di EMA21/distribuzione/stop; 2018–20 18.105 $, DD
−52%), uscita al cambio 1D 36.604 $, filtro d'ingresso 1D 62.660 $, uscita al cambio 4h 45.154 $: tutte peggiori. Il Supertrend è
un trailing ATR disegnato: W3.2 ne ha già uno calibrato meglio. Resta contesto visivo (meglio il settimanale), non segnale; non
operare sugli avvisi di cambio direzione. research/supertrend/README.md (PREREG 24d63a0; revisione critica separata non eseguita: nulla adottato).
**Lezione 118**: un portafoglio di trend-following (momentum 1/3/12 mesi, rischio uguale per mercato, senza leva, mensile) giudicato
come portafoglio non regge né su 19 ETF di 5 classi né sull'universo negoziabile con perpetui OKX/Bitget (20 azioni del Dow 2000 +
6 materie prime). Giudizio 2016–26: ETF long/flat 4,5% l'anno, DD −11,7% (60/40 8,9%, −21,2%; p 0,096); U2 long/flat 5,1%, DD
−26,4% con funding 5% (equipesato 7,8%; S&P 13,8%; 0,7% con funding 10%); long/short in perdita ovunque; ribilanciamento
settimanale peggiore; 150–180 ordini l'anno. Dimezza drawdown e rendimento insieme: accanto a W3.2 vale quanto la liquidità
(70/30: CAGR/DD 2,10–2,20 contro 2,05 con T-bill). Anche sulle 10 maggiori capitalizzazioni di oggi il trend eguaglia soltanto
il buy & hold (0,56). research/trend_multi/README.md (PREREG 3ca3620, ADDENDUM 4b8f2fc). research/trend_multi/README.md (PREREG 3ca3620, ADDENDUM 4b8f2fc; revisione critica separata non eseguita: nulla adottato).
**Lezione 117**: EMA e SMA su 4h, giornaliero e settimanale (research/ema_sma, PREREG 9a33184; 4.017 regole regime × innesco ×
uscita × lato, scoperta 2021–23, giudizio 2024–26, conferma 2018–20). Nessuna regola valida: la scelta perde in giudizio (8.584 $,
DD −41%), l'esempio "long sopra la SMA200 giornaliera, inversione short a 2 chiusure 4h sotto una media" fa 10.000 → 4.412 $
(DD −75%, 455 trade, WR 25%); il migliore della scoperta non si distingue dal caso (p 0,06–0,35) e la classifica non si conserva
(rango 0,24). Regge solo il fatto generico già noto: medie lente giornaliere long/flat ≈ buy & hold con metà drawdown. Short su
medie: mediana negativa in tutti i periodi; uscite a 4h peggiori di quelle giornaliere (24 trade l'anno, WR 25%); EMA = SMA; 2–3
chiusure riducono i falsi segnali ma non il rendimento; un attraversamento è annullato entro 10 barre due volte su tre. Golden
cross, ritest, stiramenti, pendenze: 18 eventi "ricorrenti" su 204, quanti per caso. Dentro W3.2 un'uscita o un filtro a 4h
peggiorano (46.433 $ e 66.713 $ contro 78.474 $). Le medie restano contesto visivo (stato sui tre intervalli), non segnale. research/ema_sma/README.md (PREREG 9a33184; revisione critica separata non eseguita: nessuna regola promossa).
**Lezione 116**: uscire in profitto nel giorno di "cascata a favore" (movimento giornaliero ≥ 2 ATR con volume ≥ 2× la media, o
crollo con rifiuto tipo 21/11/2026) e rientrare non migliora W3.2: 0/6 varianti passano (PREREG 9e437db); 34–73k $ contro
78,5k, DD uguale o peggiore, ΣΔ per trade sempre negativa, p dei segni 0,63–0,97. Dopo una cascata a favore il trend di solito
prosegue (10 su 14 a 7 giorni, estremo migliore in seguito 13 su 14) e il rientro compra peggio (−5/−14% sui rientri finali).
Il minimo del giorno non è un prezzo eseguibile: l'uscita reale è l'apertura successiva (60.276 $, non 55.130) e un limite
abbastanza vicino da essere preso (1,25–1,5 ATR giornalieri) fa 20–30k $. Test evento: dopo un crollo in chiusura con volume BTC
non rimbalza, a 7 giorni scende ancora (−4,7 punti, 3 positivi su 12, p 0,036 senza Holm; nullo nel 2018–20 e su ETH); dopo un
crollo con rifiuto effetto nullo. Nel caso del 21/11 l'uscita avrebbe reso +0,6/+2,6k $ su 50k: un caso, non una regola. Con le
lezioni 105, 109 e 114: le decisioni giornaliere sulle posizioni settimanali non hanno mai migliorato W3.2; non riproporre
senza dati nuovi (liquidazioni reali multi-borsa, test orario preregistrato). research/cascata/README.md (PREREG 9e437db; revisione critica separata non eseguita).
**Lezione 115**: a 30 giorni la direzione di BTC non è prevedibile ma l'ampiezza sì: un cono da bootstrap dei rendimenti riscalati alla volatilità corrente è calibrato dal 2018 (intervallo 80% centrato nel 78% dei casi, 50% nel 51–55%, errore sulle probabilità di tocco 4,6 punti), con un guadagno piccolo sulla frequenza storica (Brier +2,1%, intervallo che comprende lo zero) e tre metodi indistinguibili. Condizionare la deriva al flusso perp non migliora in modo affidabile e peggiora la copertura 2024–26: flusso e liquidazioni restano descrittivi. Card "Fra 30 giorni" in dashboard (radar/cone.py), senza direzione. research/cono30/README.md (PREREG 17b9a49, ADDENDUM 3049ee9).
**Lezione 114**: guardare ogni giorno "chi compra" (spot contro perp) e i livelli chiave non migliora W3.2 e non prevede il
prezzo. Su BTC dal 2021 (Binance, eventi ≥ 5% in 3 giorni, 32–51 per classe) i rialzi guidati dai perp rendono a 7 giorni +1,3
punti PIÙ di quelli guidati dallo spot (p 0,55; atteso il contrario), i rialzi "spot" valgono la media (0,0), le rotture a 20
giorni e dei livelli swing confermate dallo spot rendono 2,7–2,9 punti MENO (p 0,23 / 0,085); su ETH segni incoerenti, niente
di significativo; Holm su 13 test tutti 1,00. Su W3.2 0/8 varianti passano (PREREG 32bcbba): aspettare che perp e spot
concordino per entrare costa 13–16k $ (62–65k contro 78,5k, come un ritardo a caso), il limite sul livello 7k (eseguito 1 volta su
13), l'uscita sulla rottura guidata dallo spot con rientro il lunedì 4–14k senza ridurre il DD (placebo p 0,25–0,72). Dentro i
trade W3.2 i 35 movimenti contrari "solo perp" non sono rientrati più spesso dei 14 "con spot". La regola "flip" (short alla
perdita del supporto, obiettivo il livello successivo; esplorativa) fa 10k → 5,1k in 112 trade, e la conferma spot non la
salva: i livelli del trader (81,4k, 74,4k, 60,3k) coincidono con quelli del tool, ma la chiamata riuscita è 1 rottura su 4–5.
Il caso del 21–23/11 si riproduce (perp +626 M$, spot −21 M$ dal minimo, Binance) ma non ha valore previsionale. In dashboard
solo come descrizione ("rimbalzo guidato dai perp / dallo spot") con avvertenza. Non riproporre senza dati nuovi: CVD
multi-borsa o test orario preregistrato. research/forza_giornaliera/README.md. research/forza_giornaliera/README.md (PREREG 32bcbba, ADDENDUM 73583f7; revisione critica separata non eseguita).
**Lezione 113**: adattare il previsionale ai regimi di mercato (trend su SMA200, volatilità) e alla politica economica (tasso Fed,
liquidità netta, rendimento reale, curva, dollaro, VIX, FOMC, CPI; FRED dal 2015 con i ritardi di pubblicazione) non lo fa
funzionare: AUC fuori campione 0,46–0,53 a 7 giorni e 0,40–0,59 a 30 giorni, mai ≥ 0,55 in entrambi i periodi, 0/6 modelli, Holm 1,00
su 16 test dei due cicli; la base rate per regime ripete il difetto dell'intercetta (AUC 0,38–0,43 nel 2021–23: i regimi che
rendevano fino al 2020 hanno reso meno dopo). La politica economica aggiunta al flusso perp lo PEGGIORA (ΔAUC −0,05 a 7 giorni, IC
sotto zero; −0,07 a 30 giorni). Su W3.2 0/3 (il filtro "politica restrittiva" non scatta mai: W3.2 evita già quei long). Le fasi
della Fed sono 1 episodio ciascuna e si contraddicono (rialzi 2015–18 +703%, 2022–23 −28%; tagli 2019 −16%): descrivono, non
prevedono. Regime e politica vanno mostrati solo come contesto. Non riproporre modelli di direzione a 7–30 giorni su regimi o
macro; resta valida solo la misura dal vivo con forecast_log.py. research/previsionale2/ (PREREG 3a6a973). research/previsionale2/README.md (PREREG 3a6a973; revisione critica separata non eseguita: stessa pipeline del primo ciclo già rivista, esito nullo).
**Lezione 112**: un modello previsionale direzionale a 7 e 30 giorni (12 variabili fissate prima, logistiche L2 e ceppi, media,
walk-forward mensile dal 2015 con embargo) non ha direzionalità fuori campione: 49–51% a 7 giorni e 50–55% a 30 giorni, cioè
"sale sempre" (non dice mai "giù"), AUC 0,38–0,49, 0/8 test significativi; riaddestrarlo o ricalibrarlo sugli errori non
migliora il Brier; come filtro, dimensione o uscita di W3.2 0/8 varianti (toglie o accorcia gli short vincenti). Anche il regime
W3.2 azzecca il segno a 7–30 giorni solo nel 49–51% dei casi: W3.2 guadagna con l'ampiezza dei trend, non con la frequenza. Con
~35 osservazioni indipendenti per periodo a 30 giorni servirebbe il 71% per dimostrare qualcosa. Unico segnale stabile: il flusso
perp (AUC 0,59–0,62 a 30 giorni da solo), già dentro W3.2. Non riproporre modelli multivariati di direzione su questi dati;
un'eventuale probabilità va prima misurata dal vivo con il registro delle previsioni. research/previsionale/ (PREREG f656594). Prima di leggere un'AUC aggregata in walk-forward separare l'intercetta dalle variabili; una fascia fissa attorno al 50% con base al 60% impedisce i "giù" per costruzione. research/previsionale/README.md (PREREG f656594, revisione critica fatta).
**Lezione 111**: W3.2 con i parametri di BTC sulle prime 100 crypto di oggi (72 dopo stablecoin/RWA, 57 con perp, 28 con ≥ 3 anni):
passa il criterio, la conferma e il placebo con Holm solo ETH fra 27 altcoin (BTC 78.474 $, ETH 34.760 $); TRX e SOL rendono di più
del B&H ma con DD −40/−44% e WR < 60%; altcoin mediana 8.344 $, DD −65%, WR 33%. Il portafoglio equipesato delle 27 altcoin fa
15.895 $ (DD −18,5%) contro 78.474 $ di BTC da solo. Il vantaggio non si trasferisce alle altcoin; ETH resta l'unico candidato.
research/w32_top100/README.md (PREREG 866f3eb). research/w32_top100/README.md (PREREG 866f3eb).
**Lezione 110**: W3.2 con i parametri di BTC non si trasferisce: dal 2021 passa solo ETH (34,8k, DD −27,5%, WR 60% al limite, già noto dalla lezione 87); SOL DD −40%, WR 43%, in perdita dal 2024; nessuno degli 8 indici batte il buy & hold in CAGR/DD. Il vantaggio viene dal flusso perp. research/w32_multi/README.md (PREREG b99fe66).
**Lezione 109**: su W3.2 il take profit a +10/12,5/15% del prezzo d'ingresso, totale con rientro alla decisione settimanale
(A o B entro 5%) o a metà, e il trailing 1,5 ATRw dopo +10%, non migliorano nulla: 0/8 varianti passano (PREREG 69dc968);
finale 43–56k $ contro 78k, permutazione p ≥ 0,82, placebo sul livello p ≥ 0,34. Dal 2021 tutti i 13 trade toccano +10% (MFE
mediano +36%) e W3.2 restituisce in mediana il 62% del massimo guadagno: è il costo dei trend lunghi, non un difetto da
correggere. I rientri dopo il TP comprano tardi e perdono −9/−16%: il win rate sale, la perdita peggiore quadruplica. La metà a
+10% (WR 100%, DD −14%) equivale a rischiare meno (W3 al 15%). Non riproporre TP fissi in % sui trade settimanali. research/tp_rientro/README.md (PREREG 69dc968).
**Lezione 108**: un indicatore di sentiment S = 0,5·squilibrio del book (±1%) + 0,5·squilibrio delle liquidazioni (30 minuti)
non anticipa BTC: 0 test su 14 (Holm), regola long/short 10k → 6,9k in 16 giorni (buy & hold 8,0k) e capitale azzerato sulle
liquidazioni reali 2023–24 (3.893 operazioni, lordo −4,5%). Le liquidazioni ripetono la mossa dell'ora precedente (correlazione
+0,55) e dominano S; su 16 mesi il loro segno vale Δ +0,001% a 1 ora (IC ±0,02%): chiuso. Per book e S a 1 ora è escluso solo un
effetto ≥ 0,25%; a 4–24 ore 16 giorni non bastano ("non dimostrabile", non "non funziona"). Muri ritirati: 0 eventi con foto
orarie, serve un registro al secondo. In pagina l'indicatore va mostrato come descrizione, con la frase di avvertenza; rifare a
febbraio 2027 con un solo test primario (S → 1 ora). research/book_sentiment/README.md (PREREG dacb01d).
**Lezione 107**: lo swing breve sui livelli settimanali con stop 5–10% e TP 10–15% non funziona nemmeno su azioni, indici e
materie prime (SPY, QQQ, GLD, SLV, USO, 10 azioni; scelta fino al 2015, giudizio 2016–2026): 0 asset su 15 validi sia con la
configurazione scelta asset per asset sia con una sola per tutti; nessun placebo supera Holm (p mediano 0,51) e nessuna scelta
chiude sopra il buy & hold (mediana 17,6k contro 70,2k). I long guadagnano perché il mercato sale (90% positive), gli short
perdono (1% positive), e la classifica del passato predice solo il lato (rango 0,61 su tutte, −0,07 fra i soli long). Lo stop
al livello è quasi sempre sotto il 5% ed è il peggiore; il TP più lontano rende più di quello a +10%. Su argento e petrolio la
scelta dimezza il capitale. Con le lezioni 75–77 e 106 l'idea è chiusa su tutte le classi provate; un test multi-asset va
giudicato contro il buy & hold e contro ingressi casuali nello stesso regime, non contro i 10.000 $ di partenza.
research/swing_sr_multi/README.md (22/11/2026, revisione critica separata non eseguita). research/swing_sr_multi/README.md (PREREG beb05af; revisione critica: verdetto confermato, i positivi sono beta di mercato).
**Lezione 106**: lo swing breve sui livelli settimanali (rimbalzo, rottura, ritest) con stop 5–10% e TP 10–15% non funziona su BTC
dal 2021: la configurazione scelta sul 2014–20 fa 10k → 5,6k (DD −56%), 0/405 battono W3.1 o il buy & hold, gli ingressi sui
livelli valgono quanto ingressi a caso (p 0,43) e la classifica del 2014–20 non predice il 2021+ (rango −0,02). L'unico guadagno
viene dal regime di W3.1, e dentro quel regime il TP breve dimezza il rendimento; il 70/30 W3.1 + swing peggiora W3.1 (20,7k contro
27,2k). Non riproporre swing su S/R con barre giornaliere; i vicini vanno definiti su parametri che agiscono sull'ingresso scelto.
research/swing_sr/README.md (22/11/2026, revisione critica separata eseguita, secondo ciclo non eseguito).
**Lezione 105**: su W3.1 i modi di eseguire gli stessi segnali non migliorano il risultato: il DCA in ingresso costa 3–9k$, le
uscite a scaglioni 2–3k$, il TP a +3R non scatta mai, lo stop a 2,5 ATR resta il migliore; l'uscita per distribuzione è utile
(toglierla costa 6,5k$ e 3 punti di DD, placebo p 0,005) ma fragile ai margini: tenerla e registrarne i margini (lezione 102).
Con 13 trade la conclusione è "nessun miglioramento dimostrabile", non "W3.1 è ottimale".

### Ciclo Fable · 22/11 — W3.1 solo-prezzo ed EMA200D+VIX su S&P 500, oro, argento, 10 azioni, Dow 2000 e BTC (research/multi_asset/, PREREG 13b0e82, revisione critica fatta)
**Lezione 104**: W3.1 senza flusso perp non si trasferisce: non batte il buy & hold in CAGR/DD su nessuno dei 13 asset (2/24 nel
controllo Dow 2000) e fallisce già il criterio dei sottoperiodi. Su BTC le regole solo-prezzo restano sotto W3.1 (CAGR/DD 0,68
contro 1,90), ma il divario nasce da 4 uscite per distribuzione e 1 trade filtrato: indicazione, non prova. L'EMA200D sull'S&P 500 è
un'assicurazione contro i ribassi lunghi, non un generatore di rendimento: DD −45% contro −86% dal 1928 (−40% contro −57% dal 1991
con il VIX), rendimento simile solo grazie a 2000–02 e 2008, costo di 1–6 punti l'anno nei decenni rialzisti; la sola EMA200D è
significativa con la correzione sulle 57 configurazioni con placebo (p 0,00025), non con quella preregistrata a 415 (troppo severa);
l'aggiunta del VIX non è dimostrata; su azioni singole e metalli nessun vantaggio; su BTC (VIX o DVOL) peggiora W3.1.
Regole di metodo: la famiglia per la correzione conta solo i test con p-value; il controllo "apertura del giorno dopo" sugli indici
va fatto su ETF o future, non sull'indice.

### Revisione Fable · 22/11 — W3.1 riprodotta e confermata; corretti i testi rimasti al 25%
**Lezione 101**: un vincolo su una metrica invariante alla scala (CAGR/DD) non discrimina i livelli di rischio; i vincoli si provano
su un caso finto prima di preregistrarli. Il 10% resta difendibile: è il livello più alto che rispetta i vincoli di rischio.
**Lezione 102**: l'uscita "distribuzione" vale circa un quarto del profitto (ha chiuso i 3 trade migliori) e dipende da margini di
0,02–0,11σ e da funding provvisorio OKX: i margini alla decisione vanno registrati (test in avanti).
**Lezione 103**: una voce "fatta" in uno STATO vale solo con l'artefatto; dopo un cambio di parametro cercare con grep tutti i
testi rivolti all'utente (messaggi Telegram e README erano rimasti al 25%).

### Parte 2 · 18–19/11 — opzioni (DVOL, skew), dimensione della posizione, ETH/BTC e dominanza, piramidazione (research/p2_nuovi/)
PREREG c8b2bd5 (51 configurazioni, Bonferroni p < 0,00098). Filtri su W3: VRP (O1), skew (O3), ETH/BTC (R1), dominanza (R2) respinti
(peggiorano W3 o cambiano troppo pochi trade); vol targeting (V) respinto (DD peggiore, rovina più alta); piramidazione (P1) respinta;
O2 (picco di DVOL rientrato, autonomo) solo su carta (10 trade, placebo p 0,14). Griglia di rischio: scelta preregistrata 10% (vedi W3.1).
**Lezione 100**: nessun indicatore nuovo (opzioni, rotazione crypto) migliora i segnali di W3; la leva che conta è la dimensione della
posizione: a parità di segnali il rischio 10% allo stop dà circa la stessa efficienza (CAGR/DD 1,90 contro 1,99) con un terzo del
drawdown e rischio di rovina quasi nullo. Comunicare sempre rendimento e perdita allo stop insieme.

### Pensiero dirompente · 18/11 — rischio per trade e comunicazione di W3 · DA DECIDERE (research/dirompente/)
**Lezione 99**: dal 2021 W3 non ha mai preso uno stop pieno, quindi il DD storico (−21%) sottostima il rischio: ogni trade rischia
il 18–25% della quota (2 stop consecutivi −44%). A parità di logica il rischio 10–15% dà DD −10/−14% (2021+) con la stessa
efficienza CAGR/DD. La prima misura di rischio da comunicare è la perdita allo stop; il 78k va affiancato alla mediana dei giorni
(62,7k) e al bootstrap (CAGR 25–68%). Proposta all'utente: rischio 10–15% e short aperto a esposizione dimezzata.

### Studio dell'utente · 18/11 — effetti dei market maker (assorbimento, compressione → rottura) · RESPINTO (research/mm_assorbimento/)
PREREG committato da solo (97b9a13) prima di ogni esecuzione. 18 configurazioni: 0 trade, perché la definizione assoluta di
assorbimento (volume ≥ 80° e range ≤ 30° percentile su 30 giorni) su BTC quasi non esiste (volume e range orari correlati 0,76:
6 barre in 4,7 anni). Controlli: compressione oraria → rottura 10k → 6,5k (PF 0,95/0,96 IS/OOS), rottura 24h 3,7k; il verso della
mappa liquidazioni peggiora; battono ingressi casuali (p 0,01–0,04) ma non coprono i costi.
**Lezione 98**: compressione e rottura orarie su BTC perdono dopo i costi in entrambe le metà, anche con target sulle fasce di
liquidazione (conferma 81, 82, 93, 95). L'assorbimento va definito in modo relativo (volume alto rispetto al range atteso per quel
volume), non con soglie assolute: la definizione assoluta non produce eventi. Errore di disegno da non ripetere: contare quanti
eventi produce una definizione (senza guardare i rendimenti) prima di preregistrarla.

### Ciclo notturno · 15/11 — giorno di decisione, swing 2–3 giorni, macro/flussi, probabilità e S/R · NESSUNA MODIFICA (research/notte_1511/REPORT.md)
**Lezione 94**: W3 decide di domenica per convenzione (candela settimanale lun–dom UTC). Dal 2021 la domenica è il giorno migliore
(78,5k contro mediana dei 7 giorni 62,7k, peggiore 38,6k), nel 2018–20 solo quarta; tutti i giorni battono il buy & hold. Tenere la
domenica (cambiarla sarebbe rifare la scelta sugli stessi dati) e usare la mediana dei giorni come attesa realistica.
**Lezione 95**: swing BTC di 2–3 giorni su breakout, RSI(2), ritorno alla media, funding, OI e taker: 0/32 accettabili; momentum e
RSI(2) si invertono dal 2024; gli short di flusso a W3 flat dipendono da 2–3 crash. Non riproporre swing di 2–3 giorni.
**Lezione 96**: politica monetaria (liquidità netta Fed, FOMC), stablecoin, ETF, stagionalità e premio Coinbase descrivono il
movimento ma non lo anticipano a 7–30 giorni; come filtri peggiorano W3 perché bloccano long vincenti. Il premio Coinbase su
chiusure giornaliere è dominato dalla quotazione USDT-USD. Unico effetto robusto in letteratura: il momentum, già in W3.
**Lezione 97**: probabilità a 7–30 giorni condizionate a regime, flussi perp/spot, funding, OI, liquidazioni e distanza dalle medie:
0/5.790 dopo la correzione; le migliori ripetono W3. I livelli S/R del tool tengono come livelli casuali anche sul settimanale:
mostrarli come contesto con la loro tenuta storica.

### Studio dell'utente · 13/11 — squeeze: lato pulito + lato carico, con fascia DCA · RESPINTO
Mappe orarie dal 2021 senza look-ahead (50.913, radar/liqmap.build), research/liq_squeeze/. L1 mercato 4,8k, L2 DCA 4,6k, L3 senza
pulizia 4,7k, S1 short 4,6k (10k, PF 0,77–0,88, p placebo 0,38–0,83, vicini 1/42); W3 con metà sulla fascia DCA 74,2k contro 78,5k.
Il 13/11 la nostra mappa Binance (6 M$ short sopra contro 106 M$ long sotto) e quella Coinglass (≈1,2 B$ short fino a 76k) danno
letture opposte. Controllo non preregistrato da verificare solo con nuova preregistrazione: "compra la discesa a 24h" schema L2 15,9k.
**Lezione 93**: entrare quando un lato delle liquidazioni stimate è stato pulito e l'altro è carico (squeeze) non dà vantaggio su BTC
dal 2021, long o short, a mercato o con DCA: tutte perdono dopo i costi e non si distinguono dal caso; la pulizia non aggiunge
nulla, lo squilibrio peggiora; il momentum a 24h fa meglio (lezione 81). Le mappe stimate di fonti diverse possono contraddirsi:
nessuna decisione su una sola mappa.

### Studio dell'utente · 13/11 — fasce di liquidazione come zone d'ingresso (W3 e intraday) · NON ADOTTATO
Cascata del 13/11 (67,6k): attraversate tutte e 4 le fasce dense stimate sotto 71,5k (~$310M stimati, solo Binance USDT-M), fermata nel
supporto S1 sopra la fascia 66,7k; ~$128M di long Hyperliquid spariti dalle fasce attraversate. Regole (research/liq_fasce/):
W3 con limit sulla prima fascia long sotto 59,2k (fascia+supporto 61,9k) contro 78,5k, riempito 3/9, vicini 0/4; metà sulla fascia
short sopra 39,7k; continuazione dopo cascata −0,37%/trade (p 0,78, anche con liquidazioni reali); rimbalzo su fascia+supporto p 0,50.
**Lezione 92**: le fasce di liquidazione stimate descrivono dove passa una cascata, non dove entrare. Su W3 un limit in fascia compra
più caro perché dopo il segnale il prezzo sale; vendere metà sulla fascia short sopra taglia le code; dopo una cascata oraria né la
continuazione né il rimbalzo su fascia+supporto battono il caso dopo i costi; il tocco più frequente delle fasce è solo volatilità.
Restano contesto in dashboard (lezioni 72, 81, 90).

### Studio dell'utente · 12–13/11 — Zeiierman Trend Pressure (2 cicli notturni + revisione) · RESPINTO
**Lezione 91**: Zeiierman Trend Pressure (porting fedele al Pine, verificato in revisione; la zona colorata è in pratica la
Z-Trend, un %R a 120 giorni smussato) non mostra alcuna evidenza di vantaggio su BTC dal 2021 (studio a bassa potenza: 7–15 trade
per regola). Ciclo 1: 24 regole giornaliere (zona, rilascio, trend, continuazione; long/short; con/senza stop): la migliore,
"compra in blu e vendi in rossa" con stop, 21,1k contro 25,6k del buy & hold e 78,5k di W3, placebo p 0,14; la zona blu dura mesi
anche nei bear (−53% nel 2022, −33% nel 2026); indizio (n piccolo) che la rossa sia continuazione. Ciclo 2 preregistrato: rilascio
blu con filtro di trend = 1–2 trade in 6 anni (zona blu e conferma di trend si escludono); uscita al rilascio rosso intera o a metà
non giudicabile (1 trade); dentro W3 ridurre al 50% con tz < −50 e Core rosso abbassa il MAR (25,7 contro 32,4) e alza il DD
(−24,2% contro −21,1%). Unico residuo: 4h, long al rilascio blu, buono nel 2022–23 e peggiore del buy & hold dal 2024 (probabile
caso su ~48 prove). Conferma le lezioni 70 e 86: informazione di trend già contenuta in W3. Solo contesto visivo. File: research/zeiierman/.

### Studio dell'utente · 12/11 — Chento: "DCA dopo 750M di liquidazioni" · SOLO CONTESTO
Post del 12/11 (Coinglass: 742M in 24h, 85% long). La regola "compra dopo cascata di liquidazioni long" è già bocciata dal 2021
(studio del 03/11 qui sotto). Il suo eventuale vantaggio sta nei livelli e negli scaglioni; si misura solo con il registro
research/chento/registro.csv (≥ 20–30 segnali, compresi quelli non eseguiti). Nessun alert aggiunto.
**Lezione 90**: le liquidazioni totali dicono quanta leva è stata pulita, non dove va il prezzo; prima di copiare un trader
serve il suo storico completo, perché i post pubblici selezionano i successi.

**Lezione 72**: le liquidazioni stimate non segnano capitolazioni da comprare né supporti; servono al più come gestione del rischio
(prendere metà vicino a un grande gruppo di liquidazioni long), e anche lì metà del vantaggio è una presa di profitto qualsiasi.
Per le regole che riducono una posizione il placebo va estratto DENTRO i trade; gli orari dei dati derivati vanno controllati.

### Test dell'utente · 03/11 — W2 + MACD su ETH e SOL (parametri di BTC, nessuna ottimizzazione) · SOLO BTC
Dati Binance spot/perp/funding (pf14z rifatto come radar/features.py). Dal 01/01/2021, 1x (senza filtro tra parentesi):
BTC 14 trade, WR 93%, +1.120%, DD −22,7%, MAR 49,4 (14,4); ETH 16 trade, WR 56%, +251% (10k → 35.135 $), DD −40,9%, MAR 6,2 (3,2),
peggior trade −22,8%; SOL (dal 05/2021) 21 trade, WR 48%, +1.243% (10k → 134.286 $), DD −52,1%, MAR 23,9 (9,2), 2025 −41%, senza i
2 trade migliori ≈ −22%. Tutti battono il buy&hold scalato allo stesso DD. Portafogli a quote uguali: BTC+ETH MAR 23–27, BTC+ETH+SOL
26–40 contro 49,4 del solo BTC. Trade in research/w2_alt/.
**Lezione 71**: il filtro MACD migliora tutti e tre gli asset con gli stessi parametri (validazione fuori campione del filtro), ma la W2
su ETH/SOL è molto più debole e più rischiosa: la strategia reale resta solo su BTC, le alt al massimo su carta.

### Decisione dell'utente (03/11/2026) — tool con la SOLA strategia W2 + MACD; simulatore allineato alle Statistiche
Dashboard: solo W2 (switch e Laboratorio nascosti, sezioni v2 nascoste, Metodo riscritto per W2), filtro MACD in evidenza,
simulatore W2 calcolato sull'equity giornaliera delle Statistiche (prima: drawdown sulle uscite dei trade, es. −34,8% contro −42,6%
giornaliero; ora coincidono), capitale predefinito 10.000 $. Alert Telegram di v2 spenti (RADAR_V2_ALERTS=0); W2 su tutto il capitale
(RADAR_WEEKLY_SHARE 1,0). v2 resta nel codice.

### Test dell'utente · 03/11 — Pure Momentum Oscillator (MisinkoMaster) e Zeiierman Trend Pressure, codice Pine fornito · NON PROMUOVERE
Tradotti dal Pine v6 (research/indicatori_tv/ind.py, ta.ema/wma/atr come TradingView). Regole: PMO trend (change = Δ WMA45 della chiusura
proiettata 2·close−EMA45, diviso ATR45; > +0,05 verde, < −0,05 rosso); Zeiierman bias (Z-Trend > −50 e Core verde), incrocio
Z-Pulse/Z-Trend, rilasci di esaurimento, combinazione PMO + Zeiierman; giornaliero e settimanale, solo long e long+short (short 1x).
Dal 2021 (10k a 1x): migliore PMO giornaliero solo long 56.300 $ (33 trade, WR 42%, DD −55%); PMO + Zeiierman giornaliero solo long
36.000 $ (DD −34%); Zeiierman bias giornaliero 30.100 $ (DD −48%); settimanale tutti ≤ 28.500 $; incrocio Pulse/Trend giornaliero perde.
Con le impostazioni predefinite il rilascio della pressione BASSA (segnale d'acquisto) non si è mai verificato su BTC dal 2017; il
rilascio ALTO (vendita) 10 volte giornaliero: a 30 giorni BTC è salito 7 volte su 10. Riferimenti: W2+MACD 124.434 $ (DD −22,7%),
v2 27.056 $ (DD −11,1%). **Lezione 70**: entrambi sono filtri di momentum/trend come MACD e Ichimoku; nessuno batte W2 né aggiunge
un segnale d'inversione utilizzabile su BTC.

### Settimana chiusa 01/11/2026 — resoconto leggero inviato
BTC 78.354 $. W2+MACD long dal 24/08 (+0,7%), trailing 71.415 $, filtro non attivo (trend 11 settimane). v2 nessun segnale. Nessun trade reale registrato. Test OK.

### Test dell'utente · 01/11 — uscita "crollo" da pressione di vendita + volume su W2 (con F1), dal 2021 · NON PROMUOVERE
Regola: chiusura giornaliera con pressione netta degli aggressori (taker spot+perp) z90 ≤ soglia, volume ≥ k × media 30g e candela
≤ −d ATR → esci long all'apertura dopo (/tmp/radar-work/crash/run.py). Soglie assolute (squilibrio ≤ −5/−8/−12%): quasi mai
attive (0–11 giorni dal 2021). Soglie relative, 18 combinazioni: le strette (vol ≥ 2×, z ≤ −1,5/−2,5) escono solo il 08/09/2021 e
rendono +1.238% DD −21,6% contro +1.132% DD −22,7% (un solo episodio, lezione 48); le larghe (vol ≥ 1,3–1,5×) vendono sui ribassi che
poi ripartono (2023-03, 2023-06, 2024-10) e scendono a +548/+729% con DD −33/−37%. Dopo i giorni "crollo" BTC a 30 giorni: mediana −5,5%
ma con rimbalzi (+19% 2023-06, +6% 2024-07). Il crollo 2018 non è testabile con la pressione perp (dati dal 2020).
**Lezione 69**: un crollo "si vede" dopo, ma il giorno di forte vendita con volume alto non distingue la capitolazione che rimbalza
dall'inizio di un bear: come uscita aggiunge al massimo un caso; il controllo del crollo resta trailing + filtro MACD + quota capitale.

### Decisione dell'utente (01/11/2026, sera) — DUE strategie, capitale reale dal 02/11/2026 · PROMOZIONE di F1 in W2
"Manteniamo solo due delle migliori strategie, upgrade del tool, testing con capitale reale da domani." Decisione autonoma:
1. **W2 con filtro MACD (F1)** nei segnali reali (radar/weekly.py: nei trend ≥ 16 settimane sopra SMA40 nuovo long solo con MACD 8/21/5
   > segnale e > 0). Dal 2021: 14 trade, WR 93%, +1.128,7% (10k → 122.868 $), DD −22,7%, MAR 49,8; a 2x 660.713 $ DD −37,3%. Promossa
   pur avendo mancato il solo criterio C5 (ritardo di una settimana sul vincente 2024-02, 69% contro 75%): è la candidata con la prova
   più forte (100% delle 54 combinazioni MACD batte W2 a pari DD in 2017–20 e 2021–26; 2018 da −56% a −18%). Il long aperto dal 24/08
   non cambia.
2. **v2 giornaliera** invariata (rischio 4,3%): la più decorrelata (ρ ≈ 0,1 con W2).
Quote predefinite: 60% W2, 40% v2 (variabili RADAR_CAPITAL, RADAR_WEEKLY_SHARE, RADAR_DAILY_SHARE nel workflow). Laboratorio ridotto a
v2 + W2; candidati su carta (MACD+RSI, R2, mappa SMA30, premium Coinbase) archiviati, non più seguiti. Test aggiornati (49 OK).

### Decisione dell'utente (01/11/2026, sera) — tutte le strategie si calcolano SEMPRE dal 01/01/2021
Ogni risultato riportato all'utente (giri, resoconti, Laboratorio, Telegram) usa il periodo 01/01/2021 → oggi come riferimento
principale, con 10.000 $ a 1x (e 2x), DD giornaliero, WR e numero di trade; altri periodi (2017–20) solo come controllo indipendente.
Tabella di riferimento al 01/11/2026 (10k dal 2021): W2 71.959 $ (DD −42,6%); F1 W2+MACD trend vecchi 122.868 $ (−22,7%, carta);
W2+premium CB−Bitstamp 86.700 $ (−35,5%, carta); R2 117.751 $ (−22,7%, carta); MACD 8/21/5+RSI 59.896 $ (−28%, carta); mappa SMA30
55.616 $ (−22,7%, carta); MACD 12/26/9 incrocio 32.038 $ (−60%); Ichimoku nube giornaliera 50.100 $ (−37%); v2 rischio 4,3% 27.056 $
(−11,1%; vera solo dal 2022-03); buy&hold 26.823 $ (−76,6%).

### Studio dell'utente · 01/11 — volumi multi-exchange, S/R e "perché i trader sembrano guadagnare tanto" · NON PROMUOVERE
Dati giornalieri Coinbase (dal 2015), Bitstamp, OKX spot/perp, Binance (Bybit 403). Quote spot: Binance 51–80%, Coinbase 11–23%;
con i perp Binance pesa il 57–72% del totale. Volume relativo Binance vs aggregato: correlazione 0,97, stessi picchi nell'88% dei casi;
volume profile aggregato = Binance (POC/VAH/VAL scarto 0,00%). Test su W2 (P0 2018–20, P1 2021–26): volume relativo sulle rotture
(effetto a 10 giorni +3,3% vs +0,9%, sparisce a 20) e VWAP ancorato (MAR P1 11,2 contro 14,5) falliscono. Premium Coinbase: con
Binance come riferimento debole/negativo; **z-score Coinbase−Bitstamp 7g > 0 come filtro dei long (a6)**: W2 P0 +272% DD −34,5% (W2 −13%,
DD −72%), P1 86,7k DD −35,5% WR 81%; su v2 (non preregistrato) MAR 12,0 contro 1,94 nel gate, DD −14,8% contro −28,1%, ma è il picco
della famiglia (varianti MAR 2,5–9,4) e il segnale cambia col riferimento. Non batte v2 scalato a pari DD (K3). Su carta da
preregistrare (oggi z = −1,2: bloccherebbe nuovi long). Fonti sui trader retail: ESMA 74–89% dei conti CFD in perdita; day trader
Brasile 97% in perdita dopo 300 giorni; Taiwan < 1% batte il mercato con costanza; BIS 2023: la maggior parte dei retail crypto in perdita.
**Lezione 68**: il volume di BTC è in pratica quello di Binance; volume aggregato, volume profile e VWAP ancorato non aggiungono nulla.
L'unica informazione nuova è il premium USD/USD (Coinbase−Bitstamp) come z-score: da confermare dal vivo, non promuovere.

### Studio dell'utente · 01/11 — Ichimoku approfondito (regole note, filtro di W2 e di v2) · NON PROMUOVERE
Fonti web non raggiungibili nella sessione (errori TLS): regole dalla letteratura (Elliott, Patel; Lim et al. 2016). Mediana su
9/26/52/26, 20/60/120/30, 10/30/60/30, P1 2021–26: Kumo twist 27,7k (DD −51%), breakout+Chikou 29,4k (−38%), rimbalzo Kijun 10,3k,
nube settimanale + T>K giornaliero 14,7k: battono a volte B&H scalato, mai W2 a pari DD. Filtri di W2: sempre attivi peggiorano
(−88/−182 punti); "nube giornaliera solo nei trend vecchi" +25 punti P1 / +151 P0 ma fragile e molto sotto F1 (+951 P1, DD −22,7%).
Filtro long di v2 sotto la nube: dannoso (DD −13,5% → −18%, −90/−135 punti a pari DD): i long v2 sotto la nube sono migliori
(44 trade R 0,21 contro 35 sopra R 0,18) perché capit/flow/fundneg sono setup contrarian.
**Lezione 67**: la nube è un filtro di regime contro il buy&hold, ma non aggiunge nulla a W2 e come filtro dei rientri nei trend vecchi
è peggiore del MACD (F1). I filtri di trend vanno tenuti lontani dai setup contrarian di v2.

### Test dell'utente · 01/11 — Ichimoku giornaliero e settimanale (mai testato prima) · NON PROMUOVERE (research/ichimoku_backtest.csv)
24 regole solo long (prezzo sopra la nube; Tenkan>Kijun; TK sopra la nube; completa nube+TK+Chikou con uscita sotto Kijun) × parametri
9/26/52, 20/60/120, 10/30/60 × giornaliero/settimanale; P0 2017–20 e P1 2021–26, commissioni e slippage 0,1%.
Settimanale: 0/12 battono buy&hold scalato in entrambi i periodi (troppo lento: 2–8 trade, DD −53/−70%). Giornaliero: 11/12 reggono
contro B&H scalato (riferimento debole, lezione 63); migliore "prezzo sopra la nube" 9/26/52 o 10/30/60: 2021–26 +401% DD −35/−37%,
WR 27–29% (molte piccole perdite, pochi grandi trend), 10k → 50.100 $; TK sopra la nube 10/30/60 +289% DD −28,6%. Sotto W2 (+620%, DD
−42,6%; a pari DD circa +480%) e sotto MACD 8/21/5 + RSI (+499%, DD −28%). Conferma lezioni 63–66: è un altro filtro di trend.

### Decisione dell'utente (01/11/2026, pomeriggio) — preservare i token
Approfondimenti delle 12/20 sospesi; resoconto del mattino sostituito da un resoconto SETTIMANALE LEGGERO il lunedì alle 08:41 (senza
sotto-agenti). Segnali reali (v2 e W2), alert Telegram e dashboard continuano da soli con GitHub Actions. Candidati su carta da seguire
dal vivo (research/LIVE_PAPER.md): F1, MACD 8/21/5 + RSI, R2, mappa SMA30; promozione dopo ≥ 6 nuovi trade dal vivo.

### Studio dell'utente · 01/11 — MACD 12/26/9 settimanale "compra all'incrocio, vendi all'incrocio" · NON PROMUOVERE (pagina research/macd_settimanale.html)
Indicatore ricreato come TradingView (scarto < 1 punto; nello screenshot segnale ≈ 816 e istogramma ≈ 1.259 hanno le etichette
scambiate). 32 incroci dal 2017 (research/weekly_macd12269_trades.csv per i trade dal 2021). S0 (chiusura domenica, esecuzione lunedì):
dal 2021 10 trade, 10k → 32.038 $ (+220%), DD −60%, WR 60%, perdita max −19,6% (B&H 26.823 $, DD −77%; W2 71.959 $). Il trade
dell'utente: 21/10/2024 69.101 → 10/02/2025 96.366, +39,2% (max latente +58,7%). Senza i 3 migliori trade −16%.
Perdenti: incroci sotto zero in un ribasso (2018 ×2, 04/2022, 04/2026: circa −65 punti), incroci tardivi dopo +25–40% (08/2021,
02/2020 −43%), whipsaw in range (06/2023). L'uscita all'incrocio restituisce circa metà del guadagno latente.
Istogramma: rosso scuro → rosso chiaro anticipa l'incrocio rialzista di ~5 settimane e ~14% di prezzo ma è falso nel 52% dei casi;
verde chiaro come uscita falso nel 59% e taglia i trend (S2 2021–26 +27%). Il 17% degli incroci visti a metà settimana sparisce alla
chiusura. 17 varianti preregistrate: tutte battono B&H scalato (riferimento debole); l'unico miglioramento coerente su tutti i
parametri e periodi è aggiungere l'uscita su chiusura sotto EMA21 (S4); S4 8/21/5: 2017–20 +783% DD −56%, 2021–26 +566% DD −27%
(10k → 66.609 $), migliore di 17 quindi selezionata.
**Lezione 66**: il MACD 12/26/9 settimanale è la versione più lenta della famiglia: filtro di trend che batte il buy&hold scalato
ma regge su 3 trade e resta sotto W2. I colori dell'istogramma sono anticipi al 50%. Il MACD va affiancato da un'uscita di trend
(EMA21) o usato come filtro d'ingresso (lezione 64), non da solo.

### Approfondimento · 01/11 ore 12 — MACD come filtro di W2 nei trend vecchi (A) e portafoglio W2 + MACD (B) · F1 SU CARTA
Confronto rapido richiesto dall'utente (settimanale, solo long, 2021–26, 10k): W2 71.959 $ (DD −42,6%); MACD 8/21/5 incrocio 65.801 $
(−45%); MACD 8/21/5 sopra zero / + RSI>50 59.896 $ (−28%); MACD 12/26/9 incrocio 31.982 $ (−60%); prezzo sopra SMA 40 36.892 $ (−54%),
SMA 50 33.468 $ (−51%), SMA 20 25.685 $ (−51%); incroci SMA 10/30, 13/34, 10/40, 20/50 non battono buy&hold a pari DD in entrambi i
periodi (/tmp/radar-work/cmp/cmp.csv). Il MACD veloce batte le SMA perché esce prima; gli incroci fra due SMA arrivano tardi.
- **A, F1**: nei trend ≥ 16 settimane sopra SMA40, nuovo long W2 solo con MACD > segnale e > 0. Famiglia di 54 configurazioni
  (MACD 6–10/18–26/4–5 × età 12/16/24): mediana MAR P0 (2017-08→2020, W2 senza flusso) 7,55 contro 3,18, P1 48,9 contro 14,5; 100% delle
  configurazioni batte W2 scalata in entrambi i periodi; bootstrap 94%/100%; slippage 0,2% ok. Centrale 8/21/5: P1 +1.129% DD −22,7%
  (10k → 122.868 $; toglie i 5 long persi), P0 2018 da −56% a −18%. **Non passa C5**: in tutte le combinazioni il vincente 2024-02 parte
  una settimana dopo (+61% → +42%, 69% < 75%). Su carta nel Laboratorio (research/weekly_w2_f1macd_trades.csv). F2 (MACD come uscita)
  taglia i trend.
- **B, portafoglio 50/50 W2 + MACD (mediana di 18)**: P1 MAR 19,5 (passa), ma P0 −514 punti contro il MACD scalato (0/18); bootstrap
  13%/47%. NON PROMUOVERE. Controllo: v2 ha correlazione 0,09–0,13 con W2 e MACD, è lei il vero diversificatore.
**Lezione 64**: il MACD settimanale funziona come FILTRO d'ingresso dei rientri nei trend vecchi (toglie i perdenti di W2 in P1 e il 2018
in P0, su tutto l'altopiano), non come uscita; costa una settimana di ritardo sui rientri vincenti.
**Lezione 65**: mescolare due momentum settimanali correlati (ρ ≈ 0,7) migliora il MAR solo se hanno qualità simile; la diversificazione
utile viene da v2 (ρ ≈ 0,1).

### Cicli dell'utente · 01/11 — MACD + RSI settimanale e linea blu "CM Ultimate MA" (rottura e ritest) · MACD+RSI SU CARTA, linea blu NO
Dati dal 2016 (Bitstamp + Binance), stesse regole su P0 2016–20 e P1 2021–26.
- **Linea blu (CM_Ultimate_MA_MTF_V4, 8 tipi di media)**: "dopo il ritest sale sempre" è falso: 9 ritest long riusciti dal 2016, 5 su
  e 4 giù a 8 settimane (2020-01 −33%, 2022-04 −37%, 2024-07 −7%, 2026-05 −24%); sulle 32 configurazioni il ritest riuscito sale nel
  54–55% dei casi come il tasso base delle settimane sopra la linea. 60 regole preregistrate: 0 battono B&H a pari DD in entrambi i
  periodi; SMA20 default 2021–26 +18% DD −40%; SPA p 0,41. Il valore è stare sopra la linea, non il ritest.
- **MACD + RSI**: stati costanti in P0 e P1: momentum, non inversione. Long con MACD > 0, MACD > segnale, RSI > 50 (istogramma in
  salita); RSI > 70 rialzista; vendere con istogramma in calo sotto zero e RSI < 50 o RSI che scende sotto 50; incrocio MACD da solo,
  divergenze e uscita su RSI estremo non funzionano. Regola M8/21/5-R14-T50 solo long, uscita all'incrocio: P0 12 trade +2.163% DD −44%
  (2018 −16%), P1 10 trade +441% DD −28,3% MAR 15,6; SPA p 0,04 contro B&H a pari DD. **Revisione: SU CARTA**: riproducibile e senza
  lookahead, ma 8/21/5 è all'82° percentile di una superficie di 2.232 combinazioni scelta guardando P1 (mediana MAR P1 10,8; solo il 21%
  supera W2); DSR contro zero non informativo (anche B&H lo passa); 2025–26 piatto. Correlazione con W2 0,65–0,71; **portafoglio 50/50
  W2 + MACD/RSI: P1 +565%, DD −28,4%, MAR 19,9** (W2 14,5). In Laboratorio: research/weekly_macd_rsi_trades.csv.
**Lezione 63**: su BTC settimanale MACD/RSI sono indicatori di momentum; un MACD veloce con uscita all'incrocio batte sempre il B&H
scalato (riferimento debole), la misura onesta è la mediana della famiglia contro W2 a pari DD (pari). Il valore aggiunto è uscire
prima dai bear (2018) e la combinazione con W2. Il ritest di una media non prevede la direzione; "sempre" su 9 casi visti è selezione.
Prossimo: seguire su carta il portafoglio 50/50 W2 + altopiano MACD (6–10/18–26/4–5) con criterio fissato (≥ 6 trade nuovi);
incrocio MACD settimanale come uscita di W2 nei trend vecchi (lezione 62), preregistrato su 2017–20.

### Ricerca sistematica · 01/11 — mappa delle regole W2 (649 regole, 2018–20 e 2021–26 con le stesse regole) · NESSUNA PROMOZIONE
Prezzi Bitstamp dal 2015 per far partire le medie: per la prima volta il 2018–20 include il crollo dal top di gennaio 2018. **W2 nella
versione con flusso spot lì perde: −13,3%, DD −72,2%** (5 long persi di fila: −41, −29, −8, −18, −8%; il MAR 3,82 dei giri precedenti
partiva da maggio 2018). Solo l'11,6% delle 432 regole batte buy&hold allo stesso DD in entrambi i periodi; 9 superano anche vicini,
peggior trade e DD (mappa); nessuna domina W2 (più rendimento E meno DD) e SPA contro B&H allo stesso DD p 0,10–0,11.
Migliore della mappa (SMA30, EMA13/21, trailing 2 ATRw, pendenza EMA20, CVD spot, R2, età ≤ 16 sett., distribuzione, short R25):
2018–20 +147% DD −18,5% (3 trade, uno da +113%); 2021–26 +457% DD −22,7% MAR 20,1 (W2 +618%, DD −42,6%); DSR 0,95. **Su carta**
nel Laboratorio (research/weekly_w2_mappa_trades.csv).
Effetto medio dei moduli: aiutano in entrambi i periodi solo R2 (+0,8/+1,5 MAR), uscita su distribuzione (+0,5/+1,0) e trailing 3
(+0,5/+0,3); età del trend (+2,6 / −0,2), short (−0,1 / +2,9), uscita su EMA (+0,4 / −2,1) e SMA cambiano segno.
**Lezione 62**: W2 non ha mai superato il crollo dal top 2018 (rientra long in un trend vecchio); "trend giovane + niente ritest del
top" dimezza il DD in entrambi i periodi ma con 13 trade in 9 anni e p ≈ 0,10 serve tempo dal vivo. Rischio W2 da comunicare: un
2018 ripetuto costerebbe fino a −70% a 1x.

### Test dell'utente · 01/11 — W2 con quota di capitale 50/60/70/80/100% (resto in liquidità, 2021-01→2026-10)
| quota | 10k → | rendimento | annuo | DD giornaliero | MAR | peggior trade | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 50% | 30.355 | +204% | +21,0% | −23,7% | 8,6 | −9,1% | +63% | +10% | +21% | +31% | +0% | +7% |
| 60% | 36.694 | +267% | +25,0% | −27,8% | 9,6 | −11,0% | +76% | +12% | +25% | +37% | +0% | +9% |
| 70% | 43.958 | +340% | +28,9% | −31,8% | 10,7 | −12,8% | +91% | +14% | +29% | +42% | +1% | +10% |
| 80% | 52.215 | +422% | +32,8% | −35,5% | 11,9 | −14,6% | +105% | +15% | +34% | +46% | +1% | +12% |
| 100% | 71.959 | +620% | +40,3% | −42,6% | 14,5 | −18,3% | +135% | +19% | +42% | +54% | +2% | +14% |
Il DD scende in proporzione alla quota; il MAR sale con la quota per effetto della capitalizzazione (la liquidità non rende nulla
nel calcolo). Nessuna quota "performa meglio" in assoluto: è la scelta del drawdown accettato.

### Approfondimento dell'utente · 01/11 — perché perdono i trade W2 (diagnosi di 25 trade 2018–26) · NON PROMUOVERE, R2 su carta
Diagnosi con ~40 variabili all'ingresso (tabella in /tmp/radar-work/wl-d/diagnosi.csv). Perché, in breve: 2021-05 nuovo test del top
con flusso spot negativo poi bando cinese; 2023-10-02 anticipo di 3 settimane sulla rottura ETF (costo piccolo); 2024-05/07/08 rimbalzi
dentro il range 57–73k dopo il top di marzo (Mt.Gox, carry trade yen, settembre debole); short 2022-01 restituito dallo squeeze di
marzo, short 2022-08 entrato tardi a 0,56x in un range di 5 mesi.
**Costante**: tutti i 6 long persi (con 2019-08) entrano in un trend ≥ 16 settimane sopra la SMA40 (mediana 60), spesso 0,9–1,4 ATRw
sotto un massimo recente; i 7 long entrati nelle prime 4 settimane del trend hanno vinto tutti (p 0,007, non significativo dopo 27
test). Ma è lo stesso stato dei grandi vincenti (2020-08 +146%, 2021-01 +77%, 2024-02 +61%, 2023-10-23 +40%): long tardivi 6 perdenti
−82% contro 5 vincenti +341%.
Rimedi preregistrati: R1 size 0,5 nei trend vecchi (bootstrap 57%, perde nel 2018–20 dimezzando il +146%); R2 niente long sul nuovo
test del top (X 1,5 ATRw): 2021–26 +1073%, DD −22,7%, WR 87%, bootstrap 78%, MA 0 casi nel 2018–20 e famiglia instabile (X 2,0 dimezza
il 2024-02); R3 size 0,5 con CVD spot debole nei trend vecchi: non verificabile prima del 2021. Tutte falliscono il criterio indipendente.
Decisione: W2 invariata; **R2 su carta nel Laboratorio** (research/weekly_w2_r2_trades.csv) per seguirla dal vivo.
**Lezione 61**: la costante dei long persi (rientro in un trend vecchio, nuovo test del top) è reale ma è anche lo stato dei grandi
vincenti; le regole che la tagliano vincono solo nel periodo in cui sono nate. Serve tempo dal vivo, non altri dati passati.

### Studio dell'utente · 01/11 mattina — W2: limitare le perdite (3 linee in parallelo) · NON PROMUOVERE, W2 invariata
Richiesta: "Lavoriamo sul settimanale, studia algoritmo per limitare perdite; apprendi e metti su modello predittivo". Perdenti:
2021-05 −18,3%, 2023-10 −3,4%, 2024-05 −13,6%, 2024-07 −15,0%, 2024-08 −11,1% (il DD −42,6% nasce dai tre del 2024).
- **A, uscite protettive** (11 varianti preregistrate, giudizio per famiglia): stop iniziale k·ATRw, chiusura giornaliera sotto EMA21w
  in perdita, pareggio dopo +m ATRw, stop a tempo. Δ medio a pari DD 2021–26: −93 / −123 / −36 / −194 punti; bootstrap 6–13%. Solo lo
  stop a 1 ATRw riduce DD (−37%) e peggior trade (−14%), ma chiude in perdita le ripartenze (2021-01 +15 → −8; 2023-01 +14 → −27):
  10k → 43.163 $ contro 71.959 $.
- **B, size a rischio** (tetto di rischio sui long, vol targeting, freno dopo perdita, freno su DD conto): B1/B2 tagliano i grandi
  trend (il +77% del 2021 → +35/40%), Δ −1,0/−1,2 MAR a pari DD; B3/B4 vincono nel 2021–26 solo per 2024-07/08 e perdono nel
  2018–20 (dimezzano il +146% del 2020-08).
- **C, modello predittivo settimanale** (437 settimane, logistica L2 + boosting, walk-forward a espansione con embargo): prevede
  l'AMPIEZZA dei ritracciamenti (AUC 0,63 fuori campione, Brier 0,180 contro 0,185; 2018–20 AUC 0,69) ma non la direzione (IC ≈ 0).
  Overlay ×0,5 quando p ≥ soglia: 2021–26 MAR 9,39 contro W2 scalata 12,03; placebo p 0,64; bootstrap 13%. Le settimane "a rischio"
  sono i trend forti, dove W2 guadagna di più (+3,3% medio la settimana dopo contro +1,1%).
**Lezione 60**: le perdite di W2 valgono 1–1,6 ATR settimanali (ATRw 9–14% del prezzo): uno stop più stretto cade nel rumore e taglia
le ripartenze, uno più largo non scatta; regole di size sulla volatilità tagliano i grandi trend, quelle sull'equity seguono un solo
gruppo di perdite. Un modello di rischio serve solo se prevede aspettativa negativa, non più varianza. Le perdite di W2 sono il costo
delle ripartenze: l'unica leva che regge è la QUOTA di capitale dedicata a W2 (es. 0,7 → DD storico circa −30%), scelta dell'utente.

### Decisione dell'utente (01/11/2026, 09:04) — stop ai giri orari
Giri orari di ricerca sospesi su richiesta dell'utente. Restano attivi il resoconto del mattino, gli approfondimenti delle 12 e delle 20
e i segnali reali v2 e W2 (alert Telegram).

### Giro orario · 01/11 08:47 — v2: c'è un setup peso morto? (selezione meccanica in walk-forward) · NON PROMUOVERE
Regola preregistrata: togli il setup con E[R] ≤ 0 o contributo marginale negativo a pari DD nel train. Diretto (train 2022-03→2024-06)
toglie **flow** (C −15) → nel test −44 punti contro v2 scalata (flow nel test C +52); inverso toglie **brk** (C −78 nel 2024–26) →
nel test −17 punti (brk lì C +17). Bootstrap P(miglioramento) 11% / 2%, placebo p 0,64 / 0,53. Intero periodo: tutti i setup con
E[R] > 0 e contributo positivo (flow +87, capit +92, fundneg +61, sfund +58, sflow +34, brk +6).
**Lezione 59**: il contributo di un setup cambia segno fra le due metà (3–23 trade per setup e periodo): togliere il "peggiore" segue
il rumore. Il portafoglio dei 6 setup si giudica intero; brk è il più debole ma resta positivo.

### Mattino 01/11/2026 07:17 — resoconto inviato su Telegram
Temi delle ultime 24 ore: 10 test (lezioni 49–58), nessuna promozione. Decisione autonoma: W2 resta a 1x (lezione 58). Stato: v2
nessun segnale; W2 long dal 24/08 a 77.812 $ (trailing 71.331 $), BTC ~77.580 $; conti su carta senza trade; test OK.

### Giro orario · 01/11 06:47 — W2: robustezza alla selezione fra 31 prove (DSR, SPA, walk-forward della scelta) · FRAGILE
Preregistrato; simulatore identico a W2 (19 trade, +617,6%, DD −42,6%). DSR 0,964 con N=31 (passa: le config sono correlate, rango
2/31, 25/30 battono B&H allo stesso DD). Ma SPA_c contro **buy&hold p 0,44** (contro flat p 0,04); scelta su 2021-01→2023-06 e
misurata su 2023-07→2026-10: +109% DD −42,6% contro B&H allo stesso DD +115% (fallisce); W2 nella metà B MAR 2,50, WR 50%
(metà A 88%). 2018–20 CVD: W2 20ª su 31 (MAR 3,82, mediana 4,12). Spearman dei ranghi fra periodi 0,13–0,31.
**Lezione 58**: il vantaggio di W2 su buy&hold sta quasi tutto nell'evitare il bear 2022; dal 07/2023 vale un B&H scalato allo
stesso DD. Robusta è la famiglia (regime + uscita su distribuzione), non la config F1E1X3. Decisione: W2 resta attiva a **1x**
(long spot, short R25), nessuna leva 2x; le varianti future si giudicano per media dei vicini/famiglia, non per massimo.

### Giro orario · 01/11 05:47 — v2: size crescente con il retail affollato contro il segnale (ls_z) · NON PROMUOVERE
Walk-forward preregistrato sui 105 trade della v2 vera (train 2022-03→2024-06, test 2024-07→2026-10), b ∈ {0,25; 0,5; 1,0}.
Spearman P–R: −0,12 nel train (segno opposto all'ipotesi), +0,12 nel test (rumore). Test: candidata b 0,5 +108,8% (DD −15,8%) contro
v2 scalata allo stesso DD +138,9% (−30 punti); peggiora in modo monotono con b; slippage 0,2% −16 punti; placebo p 0,67; bootstrap
a blocchi P(miglioramento) 4%. Controllo inverso +4 punti, incoerente.
**Lezione 57**: il posizionamento perp serve a SCEGLIERE i trade (score pf14z − ls_z), non a dimensionarli: la sua intensità al
trigger non predice la grandezza del risultato oltre al peso da DT già in v2 (conferma lezioni 41 e 45).

### Giro orario · 01/11 04:47 — W2: niente short nelle N settimane dopo una capitolazione · SENZA POTENZA
Conteggio prima della griglia: gli short W2 (R25) sono **6 in tutto il 2018–26** (2018-10 +16,6%, 2020-03 −17,9%, 2022-01 +1,0%,
2022-08 +8,3%, 2025-12 +11,9%, 2026-05 +5,7%). Settimane ≤ −2,5 ATRw: solo 2017-12-24 → la candidata (X 2,5, N 8) tocca 0 short.
X=2 tocca solo il 16/03/2020 (= NS2 già testata in W5); con il volume (z ≥ 2,5) toglie anche lo short vincente 2022-08 (+8,3%).
**Lezione 56**: il rischio di coda degli short di W2 è un solo episodio (marzo 2020), non una classe di trade; le regole a evento
dopo un crollo si riducono a NS2 o tolgono short vincenti. La coda degli short resta gestita dalla size (R25), non da filtri.

### Giro orario · 01/11 03:47 — v2-spot come campione indipendente 2017–20 · NON REGGE (ma v2-spot non è v2)
Klines spot Binance 1d/4h dal 2017-08 (motore riusabile in /tmp/radar-work/h16). Proxy preregistrati: pf14z → CVD spot 14g z,
ls_z = 0, capit/fundneg/sfund esclusi, DT spot. Coerenza 2021–26: v2-spot 67 trade, +19% (DD −16%) contro v2 vera 114 trade, +159%
(DD −11%), **solo 11 trade in comune**. Giudice 2018-01→2020-05: 12 trade, −1,2% a trade (IC 90% [−3,3; +0,8]), −14,6%; nessuna
variante (S1–S4) ha IC che esclude lo 0; buy&hold −29%. Scoperta: la v2 vera esiste davvero solo dal **2022-03** (open interest e
L/S retail dal 2021-12 + 90 giorni di z) — anche il "campione 2020-06→12" dei giri 52–54 era una v2 senza flow/capit/sflow.
**Lezione 55**: il vantaggio di v2 sta tutto nei dati di posizionamento perp (L/S retail, OI, funding); lo scheletro spot (geometria,
DCA, size da DT, filtro SMA40w) da solo non ha vantaggio né prima né dopo il 2021. v2 è validata solo sul 2022–26 dove è nata:
il rischio 4,3% resta prudente per questo. Un test indipendente vero richiede dati perp/funding pre-2020 (es. BitMEX); per ls_z non
esiste un sostituto storico, quindi le regole di v2 si giudicheranno soprattutto sui trade reali.

### Giro orario · 01/11 02:47 — v2: regola unica "età del limit + rimbalzo" sulla 2ª tranche · SENZA POTENZA, su carta
Preregistrata (D 2/3/4 giorni × MFE prima del fill m 0,3/0,5R × quota q 0/0,5; candidata D3 m0,5 q0,5), giudice SOLO il campione
indipendente 2020-06→12: 3 trade v2 (tutti long), 2 a due livelli, riempiti dopo 4h e 16h → **0 episodi** in tutta la griglia.
Contesto 2021–26 (dove è nata l'idea): 6 trade toccati (5 stop), candidata +221% vs v2 scalata allo stesso DD +193% (+28 punti):
sono gli stessi riempimenti tardivi di E48, quindi non è una conferma.
**Lezione 54**: le regole sulla 2ª tranche di v2 non si validano su BTC con i dati 4h+taker disponibili (dal 2020-06): servono klines
spot 4h dal 2017 (v2 solo spot) o i trade reali. E48/E72 restano ipotesi su carta.

### Giro orario · 01/11 01:47 — W2: ingresso DCA in 2 tranche (limit a −k·ATRw per 5 giorni) · NON PROMUOVERE
Griglia preregistrata di 12 configurazioni (k 0,25/0,5/0,75 × A "a mercato al 5° giorno" / B "resta a metà" × 1ª tranche 40/50%).
Candidata k0,5 A 50: 2021–26 +451% (DD −40,3%) contro W2 scalata allo stesso DD +546% (−94 punti); 2018–20 CVD −5 punti; bootstrap
P(miglioramento) 10%. Sul 2021–26 perdono tutte e 12; le varianti B "vincono" sul 2018–20 solo per il trade 2020-08 (+146%).
Limit eseguito in 4 trade su 19: i trend migliori (2021-10, 2023-10, 2024-02, 2024-09) non ritracciano.
**Lezione 53**: sul momentum settimanale il DCA in entrata ha valore atteso negativo: entrare tardi costa prezzo, restare a metà
costa size proprio sui vincenti. Il DCA serve dove il ritracciamento è il meccanismo del setup (v2), non su W2. Ingresso pieno al lunedì.

### Giro orario · 01/11 00:47 — v2: peso degli short da funding_z con pf14z < 0 · SENZA POTENZA
Preregistrato: rischio short × clip(0,5 + k·funding_z, 0,5, 1,5) se pf14z < 0 (k = 0,5; vicini 0,35/0,75). Campione indipendente
2020-06→12: 3 trade v2, **0 short** → test vuoto, fermato come da preregistrazione. 2021–26: 26 short, 19 toccati ma raccolti in
2–3 regimi ribassisti (10 nel 2022, 8 fra 11/2025 e 07/2026), 4 stop con funding_z di segno misto (−1,85; +0,71; +0,35; −0,80).
**Lezione 52**: la size degli short di v2 non si stima con il posizionamento (funding): nessun campione indipendente con short, e nel
2021–26 gli short sono pochi regimi, non episodi. Il campione pre-2021 serve solo per regole sui long. v2 invariata.

### Giro orario · 31/10 23:47 — W2: size asimmetrica (long ridotti, short pieni) · NON PROMUOVERE
Giudicata sui campioni non usati per l'idea: 2018–20 (CVD) perde contro W2 scalata allo stesso DD (a=0,5: +92% vs +128%; a=0,75:
+145% vs +164%); 2020 senza short → nessun test. Vince solo nel 2021–26 (dove è nata). **Lezione 51**: pesare di più gli short conviene
solo se gli short vincono; con 2–6 short per periodo il rapporto di size non si stima; lo short post-capitolazione resta il rischio
(−17,9% anche con R25). La size uniforme resta la scelta corretta.

### Giro orario · 31/10 22:47 — W2: piramide solo su rotture non estese (≤ 2 ATRw dalla SMA40) · NON PROMUOVERE
Il filtro lascia 1 aumento su 8 nel 2021–26 (il perdente) e 0 nel 2020 e nel 2018–20: MAR 9,7 vs P50 16,0, placebo p 0,64; vicini
1,5/2,5 uguali. **Lezione 50**: le rotture del massimo a 26 settimane sono quasi sempre > 2,7 ATRw sopra la SMA40 e la distanza non
separa le buone dalle cattive (2021-02 e 2024-02 estese come il perdente 2019-08) → smentisce la versione operativa della lezione 49;
con 3 episodi nel 2018–20 non si costruisce un filtro. A margine: parte del vantaggio di P50 a pari DD viene dalla size asimmetrica
(long 0,5x, short pieni): da testare preregistrata.

### Giro orario · 31/10 21:47 — W2: piramidare sui long vincenti · NON PROMUOVERE (fallisce il campione 2018–20), su carta
Long W2 a 0,5x/0,75x, poi 1x alla prima chiusura sopra il massimo a 26 settimane a trade aperto (13 episodi: 8 nel 2021–26, 2 nel 2020,
3 nel 2018–20). 2021–26: P50 +379% DD −23,7% MAR 16,0 vs W2 scalata allo stesso DD +203%; placebo p 0,005; regge senza i 2 trade
migliori; slippage 0,2% ok; 10.000 $ → 47.900 $ a 1x, 122.272 $ a 2x (DD −43%, come W2 a 1x 71.761 $). 2020: migliore. **2018–20 (CVD):
peggiore** (MAR 2,92 vs 3,82; +149% vs +193% a pari DD): le rotture del 2019 erano picchi parabolici. **Lezione 49**: aggiungere sulla
rottura funziona dopo una base lunga, non dopo un rialzo verticale. Prossimo: aumento solo se la rottura è entro ~1,5–2 ATRw dalla
SMA40 (una soglia, giudicata prima sul 2018–20).

### Approfondimento · 31/10 ore 20 — analisi tecnica seconda passata (TA2) e W2 dopo un long perso (W6) · NON PROMUOVERE
- **TA2**: pattern con tolleranze in ATR (doppi, testa e spalle, triangoli; D e W): 7/12 con < 10 trade, gli altri perdono
  (WR 31–40%, placebo 0,50–0,96) → l'obiezione "definizioni troppo strette" è smentita. Blocco di esaurimento (≥ 2 divergenze RSI
  settimanali consecutive): 1 episodio per lato in 9 anni, 0 nel 2017–2020; su W2 MAR 18–20 vs 14,5 ma da un solo trade (long
  05/2021 −18% evitato) → non promosso; al massimo avviso informativo.
- **W6**: dopo un long W2 perso, nuovo long solo su rottura del massimo a 26 settimane: 5 casi (2 fuori dal 2024); MAR 14,70 vs 14,50,
  peggiore nel 2018–20, placebo p 0,47; DD più basso solo per minore esposizione. Il long successivo a una perdita è sempre una
  ripartenza dal range.
- **Lezione 48**: le regole su eventi rari (divergenze multiple, rientri, filtri dopo perdite) producono "miglioramenti" che sono un
  solo trade; servono ≥ 8–10 episodi indipendenti. Idee: piramidare i long W2 (0,5–0,75x poi 1x sulla rottura del massimo a 26
  settimane); allerta divergenza su più asset per raccogliere episodi.

### Giro orario · 31/10 18:47 — v2: 2ª tranche ridotta se la 1ª non è mai partita (MFE basso) · NON PROMUOVERE
Preregistrato (L02/L04 + controlli H02/H04), 52 trade a 2 livelli dal 2021. Direzione smentita: le 2e tranche con MFE basso sono
le MIGLIORI (riempimento rapido, lezione 34); L02/L04 sotto v2 su ogni criterio (placebo p 0,73/0,82). I controlli opposti (×0,5 se
MFE ≥ 0,4R: rimbalzo poi ritorno tardivo) rendono +11% a r_boot ma placebo p 0,13–0,27 e sono la stessa informazione del
"riempimento tardivo" (E48). **Lezione 47**: MFE basso al riempimento = riempimento rapido = buona 2ª tranche; il segnale debole
negativo è il rimbalzo seguito da ritorno lento. Prossimo: regola unica età del limit + rimbalzo, solo su campione indipendente.

### Giro orario · 31/10 17:47 — W2: stato di range dopo un massimo come filtro dei long · NESSUN EFFETTO
Preregistrato (6 varianti): 0 long W2 su 15 cadono in range con le soglie preregistrate (la SMA40 nel 2024-05→09 saliva ancora
+3–8% in 4 settimane). Soglie larghe (a posteriori) prendono i perdenti del 2024 ma tolgono anche le ripartenze dal range (2023-10
+40%, 2024-09 +31%, 2021-10 +31%): MAR 9–12 vs 14,5 e senza il 2024 crolla. **Lezione 46**: il range del 2024 non diventa una regola;
la SMA40 è troppo lenta e le ripartenze dal range sono dove W2 guadagna di più. Idea: dopo un long perso, il successivo solo su nuova
chiusura sopra il massimo a 26 settimane (casi pochi: preregistrare una sola variante).

### Giro orario · 31/10 16:47 — v2: meta-labeling con etichetta continua (R) dal 2021 · NON PROMUOVERE
Preregistrato (GB e ridge, k 0,5/1, walk-forward semestrale, 94 trade fuori campione). Spearman ŷ–R: GB +0,08 (permutazioni p 0,19),
ridge −0,26 (anti-predittivo); terzili non monotoni. Miglior peso G05 +205% vs v2 +182% ma con più DD (14,2 vs 12,2): v2 scalata allo
stesso DD fa +224%; walk-forward sceglie v2. **Lezione 45**: con più trade e etichetta continua il vantaggio del meta-labeling del
giro 13 sparisce: le feature all'ingresso non dicono nulla sulla grandezza del risultato oltre al peso v2 (conferma 33, 37, 41).
Idea: decidere la 2ª tranche dal comportamento della 1ª nelle prime barre 4h (lezione 32), su campione indipendente.

### Giro orario · 31/10 15:47 — W2: rientro dopo un'uscita su trailing · TEST VUOTO
5 uscite su trailing dal 2021 (0 nel 2020); 0 rientri in tutte e 4 le varianti: in 4 casi su 5 il regime cade entro 1–2 settimane,
e W2 rientra già senza nuovo incrocio della EMA21 (l'unico caso, 07/2024, è l'ingresso normale finito a −15%). Il rientro cieco a k=1
(+723%) è un blocco di sequenza su un solo trade (k=2–4 crollano). **Lezione 44**: le uscite su trailing di W2 cadono a fine trend;
le seconde gambe sono già catturate. Il punto debole resta il range dopo un massimo (2024-05 → 09).

### Giro orario · 31/10 14:47 — validazione indipendente di W2 prima del 2021 · PROVA DEBOLE, W2 resta su carta
Perp/funding Binance solo dal 2020-01 (nessun archivio 2019, API 451); pf14z calcolabile dal 2020-04-12. 2020: 3 trade long (+20%, +66%,
+48% aperto), W2 +195% / V1 +214%, DD −14%, MAR 13–15 vs B&H 5,6 (B&H +302%, DD −54%), placebo p 0,04 → criteri passati, ma il MAR
vince solo perché W2 non esisteva durante il crollo di marzo; dal 13/04/2020 il B&H fa MAR 18,4 (K2 fallisce, p 0,08–0,09).
Variante preregistrata con CVD spot al posto di pf14z (2018–2020): short 16/03–27/04/2020 a **−44,7%** (entrato dopo la capitolazione,
stop a 2,5 ATR settimanali a +63%); sul 2021–26 la variante fa MAR 1,9 → il CVD spot non sostituisce pf14z.
**Lezione 43**: le uscite su distribuzione di W2 si confermano fuori campione (agosto e novembre 2020 vicino ai massimi), ma W2 ha un
rischio di coda non visto nel 2021–26: uno short di regime dopo una capitolazione può perdere ~45% a 1x. Prossimo: tetto di rischio
per trade su W2 (esposizione = min(1, 20% / distanza stop)) o niente short dopo una settimana scesa > 2 ATR, preregistrato.

### Giro orario · 31/10 13:47 — distribuzione come setup short · TEST SENZA POTENZA
Episodi distinti dal 2021: 7 (soglia 0,0006) e 5 (0,0009) < 8 richiesti → solo diagnostica. BTC dopo l'inizio dell'episodio:
14 g −4,4% / −6,9% di media contro +1,1% nei giorni con funding > 0, ma quasi tutto dal crollo di maggio 2021 (−30,5%); senza,
≈ −0,9%. Il 70% dei giorni in distribuzione è nel 2021, nessuno dal 2025. **Lezione 42**: la distribuzione è un'uscita lenta per
lo swing settimanale, non dà abbastanza eventi per un setup a sé. Idea: BTC 2019–2020 come campione indipendente, o funding_z alto
con pf14z negativo come peso continuo degli short v2.

### Giro W4 · 31/10 pomeriggio — portafoglio W2 spot + v2 a peso basso, freno anti-range · NON PROMUOVERE (revisione)
Preregistrato (5 varianti). P1 20/80 e P2 25/75 passano i 5 criteri: P1 dal 2022-03 +188,0% (v2 +170,5%), DD −13,1%, MAR 14,33 (v2 15,41),
P(DD>20%) 0,057 (0,101 con slippage 0,2%), dal 2021 +253% vs +159%, walk-forward 113,1 vs 111,8; 10.000 $ → 28.801 $ (v2 27.051 $).
Peso dinamico (P3) e freno dopo un long perso (placebo p 0,40/0,22) bocciati.
**Revisione: NON PROMUOVERE.** Togliendo il miglior trade W2 (long 02–03/2024, +61%) P1 scende a +159,5%, sotto v2; v2 scalata allo
stesso DD (≈1,1–1,2x) fa +197/+221% con MAR 16–17 e coda più bassa → P1 è dominato; il MAR cala in modo regolare con il peso di W2
(10% 15,7 → 30% 11,9): il "+15 punti" si compra con il DD; i pesi 20/25% scelti dopo il 30/70 fallito; walk-forward non fuori campione
per W2 (scelta su 2021–26); dato dal 2021 trainato dal toro 2021 di W2. Complessità operativa alta (spot+perp, due conti, ribilanciamento).
**Lezione 41**: un componente a pochi trade e DD alto supera "v2 + X punti" solo pagando DD; confrontare sempre con v2 scalata allo
stesso DD e con il test "senza i migliori 1–3 trade". Prossimo: aggiungere questi due controlli al gate; valutare il rischio di v2
~4,8–5% con bootstrap e slippage 0,2%; validare W2 su campione indipendente (BTC 2017–2020).

### Approfondimento · 31/10 ore 12 — analisi tecnica codificata (TA1) e W2 eseguita in spot (W3) · NON PROMUOVERE
- **TA1, analisi tecnica** (9 metodi tradotti in regole oggettive, 34 configurazioni preregistrate, dal 2021, perp 1x long/short):
  NON funzionano Fibonacci (WR 9–11%, 39 stop su 44), pattern grafici (doppi, triangoli; testa e spalle 0 trade con le definizioni
  Lo–Mamaysky–Wang), trendline/retest/spring giornalieri, golden/death cross, BMSB come strategie, nessuna uscita tecnica per W2.
  Migliore: divergenza RSI settimanale (2,1 trade/anno, WR 58%, medio +11,6%, +192%, DD −38%, placebo p 0,015) ma walk-forward fallito
  (2018–22 MAR −0,10; 2023–26 +113% vs B&H +366%). Trendline settimanale MAR 3,37 ma walk-forward −36%. Le scelte "migliori in campione"
  (value area MAR 16,5 nel 2018–22) diventano negative nel 2023–26. Filtro struttura settimanale su W2 passa (MAR 11,97, p 0,03) ma
  cade sui vicini (n=1 8,4; n=3 5,8). Nota: WebSearch non disponibile all'agente, fonti da Wikipedia e letteratura classica.
- **W3, W2 con long in spot** (regole invariate): +676% dal 2021 (vs +448% in perp), DD −42,6%, MAR 15,9, placebo p 0,01,
  walk-forward 2024–26 +82% vs B&H a pari DD +62%; P(DD>40%) 60% (criterio 20%) → non passa. A 0,6x: +285%, DD −27,8%, P 16%, MAR 10,2
  (sotto W2 originale per 0,05). Volatilità costante peggiore della size fissa. Portafoglio 30/70 W2spot/v2 dal 2022-03: +194,4%,
  DD −16,4%, P(DD>20%) 0,154 (limite 0,15; 0,218 con slippage 0,2%) → manca di poco.
- **Lezione 39**: tradotti in regole oggettive, i metodi classici dell'analisi tecnica non battono il caso su BTC (17 su 23 perdono);
  l'eccezione (divergenza RSI settimanale) è instabile fuori campione. I risultati "incredibili" degli analisti soffrono di
  sopravvivenza, selezione e interpretazione a posteriori: il placebo è l'arbitro. **Lezione 40**: per W2 il funding dei long in
  perp era la zavorra principale (spot: MAR 10,3 → 15,9); ridurre la size abbassa la coda ma riporta il MAR al livello originale.
- In Laboratorio: W2 spot e divergenza RSI settimanale. Giro W4 in corso: portafoglio 20/80–25/75 e freno anti-range su W2.

### Giro orario · 31/10 10:47 — "distribuzione" di W2 come peso/blocco dei long v2 · NESSUN EFFETTO POSSIBILE
Preregistrato (6 varianti). Nessuno dei 114 trade v2 dal 2021 (né i 122 segnali long grezzi, né i giorni con un long aperto) cade in
distribuzione (funding 7 g > 0,0006/0,0009 con pf14z < 0): i due regimi sono disgiunti → test senza potenza, v2 invariata.
**Lezione 38**: v2 è già fuori dal mercato quando il funding è alto (mercato a leva); la distribuzione è specifica dello swing
settimanale (spiega la bassa correlazione W2–v2, 0,16). Idea aperta: distribuzione come nuovo setup short (contare prima gli episodi).

### Giro orario · 31/10 09:47 — scadenza del limit della 2ª tranche (E48) · DA APPROFONDIRE (revisione), su carta
Preregistrato: E24/E48/E72/E96 (2ª tranche annullata dopo H ore) e R48/R72 (ridotta). E48: al 4,3% +188,2% vs +170,5%, DD −8,7% vs
−11,1%; r_boot 329,7 vs 225,9 (dal 2021 255,9 vs 181,6); placebo p 0,015/0,02; walk-forward ≥ v2 in 3 finestre; vicini E36–E72 sopra v2.
**Revisione: DA APPROFONDIRE.** L'effetto viene da 9 trade e soprattutto dai 5 riempimenti ≥ 72 h che avevano generato l'ipotesi
(lezione 34); i 4 nuovi (52–68 h) danno effetto nullo; quota di stop 6/9 vs 22/49 non significativa (p ≈ 0,17); con slippage 0,2% la
riduzione del DD sparisce; il +46% a r_boot è quasi tutto leva consentita. Decisione autonoma: NON nei segnali reali; E48/E72 su carta.
Correzione del tool trovata dalla revisione: il controllo orario sorvegliava il limit della 2ª tranche anche dopo la scadenza
(7 giorni) → ora non lo sorveglia più (radar/intraday.py).
**Lezione 37**: un'ipotesi trovata a posteriori e "confermata" sullo stesso campione resta un'ipotesi: separare i trade che hanno
generato l'idea da quelli nuovi; usare statistiche del placebo che non dipendano da un solo cluster di drawdown (R medio, perdita
media degli stop). Prossimo: quantità della 2ª tranche che scala con l'età del limit (regola continua su più trade); verifica del
meccanismo su altri asset o BTC pre-2021 come campione indipendente.

### Giorno 31/10 · ricerche W1 e W2 — STRATEGIA SETTIMANALE (poche operazioni, grandi movimenti) · NON PROMUOVERE, W2 su carta
- **W1, famiglie classiche** (33 configurazioni preregistrate, spot 1x long/flat dal 2021): ensemble momentum 4/8/13/26 settimane
  2,9 trade/anno, WR 29%, medio +11,2%, +278% (10.000 $ → 37.842 $), DD −43,7%, placebo p 0,04, walk-forward positivo; fallisce
  medio ≥ 12%, Calmar ≥ 1,5 e bootstrap (P(DD>40%) 66%; passa solo a 0,6x: +144%, DD −29%). Buy & hold 23.445 $, DD −77%.
  MOM4 da solo +623% ma i vicini +86/+181% → rumore. Funding in futures (+30%/anno nel 2021) e DCA in ingresso tolgono rendimento.
- **W2, composita nostra** (30 configurazioni preregistrate): regime W-SMA40 + pendenza W-EMA20; ingresso con chiusura oltre W-EMA21 e
  pf14z nella direzione; uscita alla prima tra trailing 2,5 ATR settimanali, chiusura oltre W-EMA21, **distribuzione** (funding 7 g
  > 0,0009/giorno con pf14z < 0; specchio per gli short); short solo in regime ribassista; perp 1x.
  **3,3 trade/anno, WR 68,4%, medio +11,5% (miglior +67%, peggior −20%), +448,5% dal 2021, DD −43,6%, 10.000 $ → 54.849 $ (2x 151.126 $,
  DD −71%)**; per anno +102 / +35 / +25 / +44 / −2 / +14; short 5/5 vincenti; placebo p 0,01; vicini 13/13 in profitto 5 anni su 6;
  walk-forward positivo (2023–26 +72,6%, 2025–26 +6,5% vs B&H −18%). Fallisce medio ≥ 12% (11,5) e bootstrap P(DD>40%) 67%.
  Portafoglio 30% W2 / 70% v2 (approssimato sul mensile): +310%, DD −14,5%, correlazione 0,16. Trade: research/weekly_w2_trades.csv.
- **Lezione 36**: nello swing settimanale il vantaggio sta nell'USCITA su distribuzione (funding alto + flusso perp che diverge):
  porta il MAR del trend puro da 1,5 a 7,6; il filtro pf14z all'ingresso batte il caso anche su scala settimanale (conferma 17);
  il DCA sul ritracciamento taglia i trade che corrono; il limite è il DD da range dopo un massimo (05–10/2024: tre long persi di fila).
- **Decisione autonoma**: W2 non entra nei segnali reali (2 criteri preregistrati falliti); va su carta e nel Laboratorio come
  "Settimanale W2". Prossimo: W2 con long su spot e short su perp a esposizione 0,6x o a volatilità costante; "distribuzione" come
  peso/blocco dei long v2; portafoglio 30/70 validato con equity giornaliera reale e lo stesso bootstrap.

### Giorno 31/10 · ricerca ma1 — v2 su altri asset (crypto, materie prime, azioni) · NESSUN ASSET AMMESSO, tool invariato
Parametri congelati, dal 2022-03, rischio 4,3%. BTC +170,5% (placebo p 0,003) unico che passa. XRP +37% (placebo p 0,007, short
positivi) fallisce solo il 2024–25 (−0,8%) → su carta; BNB +12%, LINK +4%; SOL, ETH, DOGE, ADA, AVAX negativi (−28/−46%).
Materie prime: perp XAU/XAG/CL su Binance solo dal 12/2025–04/2026, PAXG perp/metrics dal 03/2025 → storia troppo corta.
Azioni/indici: perp Binance (TSLA, NVDA, SPY, QQQ…) solo dal 2026; Yahoo 429 → nessun dato affidabile per un backtest.
Portafoglio di 9 asset: −16%; selezione fatta su 2022–23 crolla fuori campione (+20% vs BTC solo +112% su 2024–26).
**Lezione 35**: l'edge di v2 è specifico di BTC: sulle alt tutti i setup di flusso/posizionamento hanno aspettativa negativa (salvo
brk), capit scatta 298 volte (OI cala spesso, non è un flush), il delta taker non predice l'esito; la bassa correlazione non salva.
Prossimo: XRP su carta (20 trade fuori campione); oro e azioni dal 2027 con almeno 18 mesi di metrics.

### Giro orario · 31/10 08:47 — 2ª tranche DCA adattiva per trade · NON PROMUOVERE
Preregistrato, 10 varianti: 2ª tranche ridotta se il limit si riempie entro 4/8 h o se il delta taker dell'ultima barra 4h chiusa
è contrario (< −0,05/−0,10), o combinazioni. Tutte sotto v2 (r_boot 180–214 vs 226), perdita max invariata −5,59% (il trade
peggiore, 09/11/2023, ha riempito il limit dopo 84 h), placebo p 0,55–0,88, walk-forward non migliore.
**Lezione 34**: ribalta l'ipotesi — i riempimenti RAPIDI e con delta contrario sono le 2e tranche MIGLIORI (R +0,45/+0,58); è il
riempimento TARDIVO (oltre 3 giorni, 5 trade, 4 stop) a precedere lo stop (indizio trovato a posteriori, da preregistrare).
Prossimo: scadenza del limit della 2ª tranche 48–72 h invece di 7 giorni (preregistrata, placebo "stessa quota a caso").

### Decisione autonoma (31/10/2026, mandato dell'utente: "decidi tu") — rischio dal vivo 4,67% → **4,3%**
Motivo: con dati dal 2021 e slippage 0,2% il rischio massimo con P(DD>20%) ≤ 15% è 4,32% (giro 13 A). Effetto (dal 2022-03,
slippage 0,1%): +170,5% (era +191,6%), DD giornaliero −11,1% (era −12,0%), peggior trade −5,6% (era −6,1%), WR invariato 79%.
Corretto anche il calcolo 2x/5x di dashboard e README: ora rispetta il tetto di esposizione 5x come dal vivo
(10.000 $: 1x 27.056 $, 2x 55.053 $, 5x 121.995 $; prima 5x mostrava cifre senza tetto).
Sfidanti su carta (non nei segnali): R1b60 (2ª tranche ridotta), meta-labeling M2, W-SMA40 filtro, D10.

### Giro 13 · 31/10/2026 mattina — imparare dagli stop, spot vs futures, confluenza, modello · NON PROMUOVERE
- **A, regole dal registro**: R1b60 (2ª tranche DCA ridotta: nozionale ×0,444) DD −25% e perdita max −24% a parità di base,
  r_boot +245% vs +226% (+16% dal 2021), ma walk-forward 166,6 vs 168,4 (2026 peggiore) → sfidante su carta. R1 (peso solo 1ª
  tranche) 86–88% di v2; FOMC ±48h (calendario ufficiale; CPI/NFP non ricostruibili) e short ipervenduti ×0,6 non battono il caso.
  **Avviso**: dal 2021 con slippage 0,2% il r_boot di v2 è 4,32%, sotto il rischio dal vivo 4,67%.
- **A, spot vs futures** (stessi segnali e DCA, 10.000 $ dal 2022-03 a 4,67%): futures v2 29.160 $; futures solo long 20.010 $;
  spot solo long 1x 14.410 $ (tetto 1x taglia 48 long su 82); ibrido long spot + short futures 21.050 $.
- **B, confluenza** (5 fattori, peso o filtro k≥3): migliore +248% (1,096× v2), placebo p 0,15–0,61, il WR non cresce con k.
- **B, meta-labeling** (TP vs stop, walk-forward semestrale): gradient boosting profondità 2 come peso +349% vs +226% (slippage 0,2%:
  +203% vs +140%), walk-forward ≥ v2; ma AUC fuori campione 0,578 (p 0,20), non calibrato, perdita max −8,1%, appoggiato su 14 stop
  → sfidante su carta, da confermare con più trade (2021, etichetta continua in R).
- **Lezione 32**: la perdita dei trade a DCA completa nasce dalla 1ª tranche (−1,43R negli stop), la 2ª ha aspettativa positiva;
  a parità di coda nessuna regola di peso riduce la perdita massima (solo il tetto al rischio). **Lezione 33**: confluenze a soglia
  e modelli usati per separare TP/stop non battono il caso; un modello non lineare come peso può aiutare sulla grandezza dei
  risultati, ma serve un campione più grande.

### Giorno 31/10 · ricerca L1 — solo long, controllo perdite, "quando andare long", registro degli stop · NON PROMUOVERE
**Registro dei trade andati male: research/LOSERS.md e research/losers.csv** (una scheda per ognuno dei 22 stop di v2, con
pattern ricorrenti e regole candidate). Ogni giro di ricerca lo legge e lo aggiorna con i nuovi stop reali.
- Solo long: +122% vs v2 +226% (r_boot), 2026 +18% vs +49% → gli short servono (−46% di rendimento senza).
- Controllo perdite (8 varianti preregistrate): tetto al rischio 2/3/4% (perdita max −2,1/−3,2/−4,3% ma rendimento 23–56% di v2);
  uscita anticipata 3/6 barre (peggiora, anche la perdita max); 2° livello condizionato al delta (peggiora); stop dal medio −1R
  (+5%, non riduce gli stop); TP di salvataggio 0,5/0,75R (peggiora). Frontiera a parità di perdita max: con tetto 3,76% e base
  5,75% la perdita max per trade scende a −4% (10.000 $ → 21.747 $ a 1x vs 29.163 $ di v2).
- Punteggio long (W-SMA40, RSI 4h, volatilità, funding): placebo p 0,48 → bocciato.
- **Lezione 31**: TUTTI i 22 stop hanno riempito il 2° livello DCA (i 56 trade a un livello sono tutti TP); quasi nessuno stop era
  andato in profitto (MFE 0,29R); 6 su 22 sono shock (Celsius, Jackson Hole, FTX, 08/2023, carry trade 08/2024, FOMC 12/2024) dove
  lo stop stretto ha limitato il danno. Le perdite grandi sono il costo del peso sul delta taker, che però paga (terzile alto: 14%
  di stop, +2,0% medio). Unica leva sulla perdita massima: tetto al rischio, a caro prezzo.
- Prossimo: peso v2 solo sulla 1ª tranche (2ª a peso neutro); rischio ×0,5 entro 48h da FOMC/CPI/NFP; short ipervenduti ×0,6.

### Giorno 31/10 · ricerca s1 — short e previsione della direzione dal 2021 · NON PROMUOVERE (v2 resta il campione)
Dati 1h spot/perp con taker scaricati dal 2020-06 (identici al repo). Nel 2021 flow/sflow non scattano (ls_z dal 03/2022) →
v2 ridotto. v2 dal 2021 (bootstrap a blocchi, r_boot 5,07%): +199%, DD 13%; 2021 −9% (soli long fundneg/capit).
Short di v2: 26 trade, tutti sotto W-SMA40 in regime ribassista, WR 80,8%, +1,74 per trade (triplo dei long); nei ribassi
nov 2021–dic 2022 +11,5 e ott 2025–oggi +37,8 (WR 91%). Classificatore "ribasso a 2–4 settimane" (logistica walk-forward):
AUC 0,50–0,52, non batte il placebo circolare (p 0,16), non calibrato; pf14z da solo fa meglio (AUC 0,569, > 0,5 ogni anno).
Gambe short dedicate (pf14z<−x, rimbalzi con delta negativo, probabilità del modello): guadagnano solo nel 2026, perdono
2022–25, placebo non significativo; aggiunte a v2 peggiorano. Peso di regime su v2 (short ×1,5 / long ×0,67 sotto W40): 0,97× v2.
**Lezione 30**: gli short utili esistono già in v2 (sflow/sfund sotto W-SMA40); short aggiuntivi e modelli di direzione non battono
il caso; il punto debole di v2 è il 2021 (soli long, senza ls_z), non la mancanza di short. Prossimo: peso continuo su pf14z,
size short ridotta quando il prezzo è molto sotto W-SMA40 (rimbalzi), sostituto di ls_z disponibile dal 2020.

### Giorno 31/10 · ricerca r1 — volatilità realizzata come peso e seconda gamba trend · NON PROMUOVERE (v2 resta il campione)
- **A, volatilità** (7 varianti preregistrate, vol30 e ATR% su mediana 365 g): tutte peggiorano v2 (migliore +211% vs +226%,
  placebo p 0,68, walk-forward sceglie v2). Diagnostica: i trade deboli sono in BASSA volatilità (R +0,02, WR 70%), non in alta.
- **B, seconda gamba**: W-SMA40 long/flat spot (corr 0,14) in portafoglio 70/30: +248% vs v2 +252% (stesso bootstrap a blocchi),
  MAR 18,5 vs 17,3, ma 2026 +31% vs +53%, placebo p 0,10, walk-forward e vicini non passano; 50/50 non fattibile (coda).
  Compressione→breakout solo long sul 4h: −0,5%, inutile.
- **Lezione 28**: lo stop di H2 è già in ATR, quindi un peso di volatilità conta due volte il rischio. **Lezione 29**: la gamba trend
  abbassa il DD ma non aumenta il rendimento al limite della coda in modo significativo. Nota di metodo: confrontare sempre con
  lo stesso bootstrap (a blocchi sull'equity è più permissivo di quello per trade).
- Prossimo: gamba trend a volatilità costante (rende fattibile il 50/50); peso invertito sulla bassa volatilità (preregistrato).

### Notte · ora 06:47 — rischio dinamico in funzione del drawdown del conto (v2) · NON PROMUOVERE
Preregistrato, 9 varianti (gradini −6/8/10% → ×0,7, −12/14% → ×0,5; continua ×max(0,5; 1−DD/0,20); anti-martingala ×1,2 a nuovo
massimo). Migliore C20 continua: +262% vs v2 +226% (1,16×), DD 15,0%, P(DD>20%) 11,5%, slippage 0,2% +158% vs +140%;
ma 2022–23 peggiore di v2 (+29 vs +34), walk-forward sceglie ogni volta una regola diversa, e la "f casuale" (stessi moltiplicatori
in ordine casuale) arriva al 90° percentile → non significativo.
**Lezione 27**: ridurre la size nel drawdown non aumenta il rendimento a parità di rischio; permette solo di alzare il rischio base
(il limite diventa il DD storico, non la coda). Paracadute, non strumento (conferma giro 7 e giro 10 L).
Prossimo: calibrare con DD storico fino a 20% (limite dell'utente) e usare la volatilità realizzata 30 g (anticipatrice) invece del DD.

### Notte · ora 05:47 — 12 indicatori tecnici come peso della size di v2 · NON PROMUOVERE (v2 resta il campione)
Preregistrato (terzili a finestra espansiva, × 1,3 / × 0,7, direzione favorevole scelta a priori, Bonferroni p ≤ 0,004):
RSI 4h/1d, MACD 4h, ADX 1d, larghezza Bollinger 1d, %B 4h, Stocastico 4h, MFI 4h, CMF 4h, pendenza OBV 4h, SuperTrend 1d,
distanza VWAP settimanale. Nessuno batte v2 in modo significativo: migliore SuperTrend 1d contrario +231,9% vs +226% (placebo
p 0,48); tutti i p tra 0,41 e 0,77; walk-forward incoerente.
**Lezione 26**: gli indicatori classici non aggiungono nulla al delta taker della barra di conferma, neanche come peso. Diagnostica
(da preregistrare, non usare): barre di conferma ipercomprate (RSI/%B 4h estremi) rendono meno — forma a U rovesciata.

### Notte · ora 03:47 — supporti e resistenze multi-timeframe su v2 · NON PROMUOVERE (v2 resta il campione)
Preregistrato, 20 combinazioni: pivot settimanali, swing giornalieri (frattali 5 g, 60 g), livelli tondi 5.000 $; uso peso
(× 0,6/0,8 con livello avverso entro 0,5/1 ATR, bonus × 1,2 con livello dietro) e uso target (TP al livello se < 1R).
Tutte sotto v2: migliore A-PS m0,8 d0,5 +207,5% vs v2 +226% a r_boot; placebo moltiplicatori permutati p 0,65; il walk-forward
sceglie v2 in entrambe le finestre. TP al livello: WR fino a 82,9% ma rendimento +51/+75%.
**Lezione 25**: su H2/v2 la vicinanza a supporti/resistenze statici non contiene informazione (la conferma di breakout 4h
tende a superare la resistenza vicina); un pivot settimanale appena dietro l'ingresso è semmai negativo (WR 69,7% vs 83,3%).
Conferma 6 e 18: anticipare il TP alza il WR e distrugge il rendimento.

### Risolto (notte 04:47): latenza del modulo su carta
- **Candele intraday**: paper.update usa candles_4h(live=True), che accoda alle candele di data/spot_1h.csv le ore CHIUSE del
  giorno in corso (paper.hours_after, data-api.binance.vision klines 1h, close time già passato); una barra 4h di oggi si usa
  solo se ha 4 ore chiuse. Errore di rete -> soli dati salvati. data/spot_1h.csv, backtest e storico di riferimento invariati
  (candles_4h() senza argomenti). taker_1h includeva già le ore chiuse di oggi per lo spot (fetch_taker_1h esclude solo l'ora
  in corso). I segnali restano quelli della chiusura giornaliera: la conferma 4h del giorno dopo ora si vede entro ~1 ora
  (workflow orario) invece che fino a ~24 ore dopo. Prova dal vivo alle 03:49 UTC del 31/10: lette le ore 00–02 di oggi,
  barra 00:00 ancora incompleta e quindi esclusa (ultima barra usata 30/10 20:00).
- **Rischio v2 congelato**: per ogni trade v2 dal vivo (dal 31/10/2026) rischio, DT, sotto SMA40w, perp e barra di conferma
  si salvano in data/paper.json -> v2.risk_frozen ("AAAA-MM-GG lato") al primo calcolo (stato "ingresso" o trade aperto) e
  si riusano ai giri successivi (paper.frozen_risk); lo storico dal 2022 resta ricalcolato. Json e dashboard compatibili
  (solo una chiave in più). Test: numeri storici H2/v2 invariati, rischio congelato con DT cambiato (sintetico e su
  simulazione 2026), candele intraday con ore finte e rete assente.

## Giro 12 · manuale 30/10/2026 notte — test preregistrati · ESITO: NON PROMUOVERE (miglior candidato finora: H2)
- **A, "A + conferma 4h" robusta** (prereg. 24 combinazioni): vince **H2** = ingresso alla prima chiusura 4h oltre il massimo
  delle 2 candele 4h precedenti (short: sotto il minimo), 2 livelli 40/60 a −0,5 ATR dal prezzo di ingresso, stop 1 ATR, TP 1R,
  finestra 72h, tenuta 14 g, rischio 3%. **WR 79,0%, 105 trade, +85,4%, DD −11,4%, MAR 7,5**; ogni anno positivo
  (2022 +17,0, 2023 +13,5, 2024 +6,4, 2025 +17,8, 2026 +15,6 a 1x); walk-forward sceglie H2 in entrambe le finestre e resta
  positivo; placebo p 0,024; bootstrap P(DD>20%) 4%; slippage 0,2% +60%. Tutti i 16 vicini guadagnano in ogni periodo, ma
  4/15 hanno WR 64,6–68,9% nel 2022–23 → criterio preregistrato NON soddisfatto. Stop sotto lo swing 4h: peggiora sempre.
  10.000 $: 1x 19.241 (DD −11,4%), 2x 35.170 (−21,8%), 5x 156.770 (−47,9%); base 1x 13.014 (−28,4%).
- **B, S9 range preregistrata**: NON passa 4/6 criteri (24–25, vicini, walk-forward −1,6%, bootstrap P(DD>20%) 23%);
  con ADX<20 come regime crolla → risultato "a gradino". Portafoglio **50% S9 + 50% A+EMA** (corr −0,03): +78,7%, DD −6,8%,
  MAR 11,6; 2x +209% DD −13,2%; stabile cambiando i parametri di S9 (MAR 5,7–7,3), ma i pezzi non reggono i vicini.
- **Lezione 20**: una conferma di prezzo 4h (micro-breakout nella direzione del segnale) è più robusta di una media mobile;
  lo stop strutturale rende il rischio troppo variabile; due strategie fragili ma scorrelate fanno un portafoglio stabile.
  Correzione della 19: l'affollamento "in range" dipende da una sola definizione di range e da una soglia (non robusto).
- **Prossimo passo concreto**: portare nel repo un modulo di osservazione su carta (paper) che segue ogni giorno H2,
  A+EMA e il portafoglio b) congelati, con Telegram e dashboard; poi gate dedicato su 4h preregistrato (vicini con passi
  più piccoli: TP 0,9/1,1R; WR minimo valutato sull'intero periodo oltre che per periodo).

## Giro 11 · manuale 30/10/2026 sera — leva fino a 5x, ingressi/uscite, strategie nuove · ESITO: NON PROMUOVERE (3 candidati in osservazione)
Motori 4h con slippage 0,1% e liquidazione isolata. Base a 1x con slippage: +30,1%, DD −28,4%; a 5x −27,9% con DD −89,6%.
- **A, ingressi/uscite**: famiglia A + ingresso alla prima chiusura 4h sopra EMA20 4h (finestra 72h), rischio 3%:
  WR 73,6%, 110 trade, **+62,7% a 1x con DD −12,2%**; a DD 15% rende +78% (base +16%); placebo p 0,024; walk-forward ok;
  3x +264% DD −34%, 5x +549% DD −52% (0 liquidazioni). NON passa i vicini (6/17 perdono nel 2022–23, 2 con WR < 70%).
  Uscite: nessuna batte il TP unico 1R (TP parziale + pareggio alza il WR all'80–83% ma dimezza il rendimento); filtro pf14z peggiora.
- **B, strategie nuove**: S9 "regime" (in pratica posizionamento affollato simmetrico long/short SOLO in regime di range):
  WR 76%, +102,8% a 1x DD −12,2%, walk-forward positivo ogni finestra (concatenato MAR 1,75 vs 1,24), placebo p 0,
  correlazione −0,07 con l'attuale; NON passa i vicini (soglia 1,5 → WR 62,5%). S8 compressione→breakout: solo long buono
  (WR 86%), short perdono, walk-forward 22–23 −7%. S7 squeeze e S10 sweep: non distinguibili dal placebo.
- **Lezione 19**: la conferma del momentum 4h all'ingresso vale più di ogni regola di uscita; il posizionamento affollato
  funziona solo in range (fuori dal range lo stesso segnale perde: WR 62%, DD −38,6%); gli short di trend/rimbalzo non aggiungono nulla.
  A 5x il limite non è la liquidazione (stop molto prima) ma il drawdown: con DD ≤ 15–20% la leva sensata è 1,2–1,5x.
- **Osservazione su carta (congelati, senza riottimizzare)**: famiglia A; A + EMA20 4h; S9 range (pb 1, soglia 1,0, TP 1R, stop 2 ATR).
- **Prossimi giri (preregistrati)**: (1) A + EMA 4h con stop sotto il minimo dello swing 4h; (2) S9 solo range con griglia
  dichiarata soglia {0,75;1;1,25} × stop {1,5;2;2,5} × TP {0,8;1;1,2}, giudicata sui vicini; (3) portafoglio attuale 50% + S9 50%;
  (4) S8 solo long come ipotesi nuova.

## Giro 10 · SERA 30/10/2026 — DCA coerente e strategie settimanali (agenti L, M) · ESITO: NON PROMUOVERE / DA APPROFONDIRE
Base dopo l'audit: 49 trade, WR 81,6%, +34,9% 1x, DD giornaliero −28,1%; per stare a DD ≤ 15% va a 0,5x: **+17,8%, DD −14,8%** (riferimento).
- **L, geometria DCA + size a rischio fisso** (motore 4h, 5760 configurazioni dichiarate): famiglia "A" = 2 livelli vicini
  (40% all'apertura, 60% limit −0,5 ATR), stop stretto 1 ATR sotto l'ingresso, TP unico +1 R dal medio, rischio 3% del conto
  (esposizione media 1,16x): **WR 73,9%, +77,4%, DD −14,8%**, positiva in ogni periodo (22–23 +26,7, 24–25 +24,0, 2026 +12,9),
  batte 40 serie di segnali casuali, vicini WR ≥ 69,7%. MA: la scelta della geometria su 2022–23 non si trasferisce al 2024–25
  (walk-forward fallito), bootstrap P(DD > 15%) 37%. Solo 16/1440 configurazioni hanno MAR > 1 in tutti i periodi, tutte della
  stessa famiglia (2 livelli vicini, stop 1–1,75 ATR, TP 0,6–1 R): è il segnale strutturale.
- **M, strategie settimanali** (motore 4h, walk-forward): solo S3 "posizionamento" (short affollati / funding negativo /
  deleveraging, 3 limit, TP +0,5–1 ATR) supera il walk-forward con WR 89,5% e DD −9,8%, ma rende ~3%/anno, 2026 negativo e
  molto sensibile all'esecuzione (+40% → +18% con 0,2% di slippage). Zone, mean reversion, griglia, RSI2: negativi fuori campione.
- **Revisione**: nessuna promozione (walk-forward della geometria fallito, dubbi dell'audit aperti, stop stretto = esecuzione decisiva).
- **Lezione 18**: WR ≥ 70% si ottiene con il rapporto TP/stop (anche ingressi casuali arrivano all'83–89%) e il DD ≤ 15% con la
  size: il vincolo vero è l'aspettativa fuori campione. Confrontare sempre il rendimento a DD fisso (15%) e contro un placebo con la
  stessa meccanica. Stop stretto + rischio fisso (~1,2x) vale ~4 volte lo stop largo a 0,5x a parità di DD, in-sample.
- **Prossimi giri**: (1) congelare la famiglia A (2 livelli 0,5 ATR, stop 1 ATR, TP 1 R, rischio 2,25–3%) e seguirla in
  osservazione su carta su BTC dal 31/10, senza riottimizzare; (2) misurare slippage di stop stretti su candele 1h/1m;
  (3) gate nuovo: rendimento a DD 15% fisso, placebo con stessa meccanica, DD giornaliero, holdout futuro.

## SOLO BTC (decisione dell'utente, 30/10/2026)
Ogni analisi, validazione e osservazione riguarda solo BTC: niente ETH/SOL (né come banco di prova nel gate, né osservazione su carta). Validazione con periodi diversi di BTC, walk-forward, segnali presi uno per uno e barre 4h.

## CORREZIONE DEL BACKTEST (30/10/2026, giro 8, agente G) — leggere prima di tutto
Il backtest calcolava il TP del giorno sul prezzo medio DOPO i limit DCA riempiti nello stesso giorno: dentro la giornata
il massimo spesso arriva prima del calo (verificato su candele a 4 ore). Corretto (`avg_tp` in radar/backtest.py).
Nuova base: 48 trade, WR 83,3%, pulito 29,2%, >1% 66,7%, 1x +57,0% (DD trade −18,0%, giornaliero −28,1%), 2x +115,2%
(DD giornaliero −50,4%), MAR 3,17; train exp 0,57, test 1,93, holdout 0,39. L'esecuzione simulata a 4 ore dà ~+50% a 1x.
Tutti i risultati delle iterazioni 1–8 sono stati misurati con il backtest vecchio: le conclusioni qualitative restano
indicative, i numeri no. Il profilo di riferimento qui sotto è superato.

## Profilo di riferimento scelto dall'utente (30/10/2026) — SUPERATO dalla correzione
**Futures a 2x, 50.000 $ dal 01/03/2022 → ~299.400 $ (+498,9%), max drawdown −31,4% trade per trade, −40,6% reale giornaliero (misurato dal giro 6), 47 trade, win rate 89%.**
Rendimento/drawdown a 2x = 15,9 (12,3 sul drawdown giornaliero). **Traguardo: stesso rendimento (≥ +450% a 2x) con drawdown ≤ −20% (MAR 2x ≥ 22),
poche operazioni ben strutturate in DCA.** I giri valutano sempre anche il profilo 2x (`full_2x` della scorecard).
Dal giro 6 la scorecard riporta il drawdown giornaliero (`dd_daily`) e il gate lo usa: 1x −22,4%, 2x −40,6%, 3x −55,4%
(picco 22/11/2024, minimo 10/03/2025, 441 giorni sott'acqua; causa: stop flow 17/12/2024 e 06/01/2025 + capit 08/03/2025 sceso a −5,3%).

### Piano dei prossimi giri serali (aggiornabile dalla pianificazione e dall'utente)
1. **Drawdown reale + gestione del 40% che corre**: aggiungere alla scorecard l'equity giornaliera mark-to-market (anche a 2x);
   poi trailing alternativi e durata massima del runner, giudicati sul drawdown reale.
2. **Leva per setup**: leva più alta sui setup storicamente più affidabili (capit 14/14, brk 4/4) e più bassa su quelli
   deboli (sflow, fundneg); l'obiettivo è alzare il rendimento a parità di drawdown. Attenzione alla concentrazione.
3. **Drawdown di portafoglio**: size ridotta dopo uno stop o con capitale sotto il massimo, pausa dopo 2 stop di fila
   (il drawdown −31% a 2x viene dalle due perdite di dic 2024 – gen 2025).
4. **Pesi e profondità della DCA**: 30/30/40 o 25/35/40 con l'ultima tranche più profonda; giudicati sulla perdita dei 3 stop.
5. **Filtro di distribuzione** sui long (score negativo + retail long affollato anche con trend rialzista).
6. **Trade "quasi pareggio" e "piccole vincite" (richiesta dell'utente)**: 8 trade 0–1% e 17 trade +1/+3% su 47.
   (a) Valore: cosa succede a MAR, rendimento e drawdown (1x e 2x) se non ci fossero (controfattuale) e quanto capitale/tempo
   bloccano (giorni in posizione che impediscono altri segnali). (b) Prevedibilità: si distinguono al momento del segnale?
   Confronto delle feature d'ingresso (setup, score, regime, ATR, distanza dalla zona prevista, funding, OI, F&G) tra
   piccoli/pareggi e vincite piene, con test fuori campione. (c) Se prevedibili: filtrarli o gestirli diversamente
   (size ridotta, target più vicino, uscita anticipata). (d) Se non prevedibili: verificare se sono il "costo" che protegge
   dai trade perdenti (lezione 2) e tenerli. Conclusione: evitarli o mantenerli, con i numeri.
   Da affiancare al punto 1 nel giro sera 1 (secondo agente di ricerca).
Giri del mattino: verifica operativa, segnali reali contro backtest, un solo parametro veloce collegato al piano serale.
Domenica sera: revisione settimanale e riordino del piano.

## Roadmap (30/10/2026) — ogni voce: ipotesi → test → criterio di successo
Ordine dei giri serali; la pianificazione può riordinare in base ai risultati. Ogni fase si chiude con una lezione appresa.

### Fase 1 · Misurare bene (giri sera 1–2)
- **R1 Drawdown reale**: equity giornaliera mark-to-market a 1x/2x/3x nella scorecard e nel gate. Successo: metrica disponibile e usata dal gate.
- **R2 Trade piccoli e pareggi** (vedi punto 6 sotto): evitarli o tenerli? Successo: decisione motivata con controfattuale e test fuori campione.
- **R3 Campione più grande**: backtest su candele a 4 ore e su più finestre (rolling); stima del win rate con intervallo di confidenza. Successo: intervalli pubblicati in dashboard.

### Fase 2 · Uscite (giri sera 3–4) — il guadagno vero è nel 40% che corre
- **R4 Runner**: trailing ATR/chandelier/SMA20/minimo a N giorni, durata massima 30–60 giorni, uscita parziale nella zona di vendita prevista. Successo: MAR 2x +10% senza peggiorare il drawdown reale.
- **R5 Target a scaglioni**: distanza TP1/TP2 in ATR o multipli del rischio, quote 20/30/50. Successo: meno trade "quasi pareggio" a parità di perdite.

### Fase 3 · Rischio (giri sera 5–7) — traguardo 2x: ≥ +450% con drawdown ≤ −20%
- **R6 Leva per setup**: leva più alta sui setup affidabili (capit, brk), più bassa sui deboli (sflow, fundneg). Successo: MAR 2x ≥ 20 senza concentrazione.
- **R7 Drawdown di portafoglio**: size ridotta dopo uno stop o con capitale sotto il massimo, pausa dopo 2 stop di fila. Successo: drawdown 2x ≤ −22%.
- **R8 DCA**: pesi 30/30/40 o 25/35/40, ultima tranche più profonda, tranche condizionate al setup ancora attivo. Successo: perdita media dei 3 stop −20% senza perdere trade vincenti.

### Fase 4 · Ingressi e nuovi segnali (giri sera 8–10)
- **R9 Filtro di distribuzione** sui long (score negativo + retail affollato anche in trend rialzista).
- **R10 Timing a 4 ore** dentro la regione prevista: tranche al primo rimbalzo invece che a livelli fissi.
- **R11 Nuovi setup** da dati non ancora usati: basis spot-perp, struttura a termine dei funding, OI per exchange.

### Fase 5 · Tool operativo (in parallelo, basso costo, su richiesta)
- **T1** Drawdown reale e intervalli di confidenza in dashboard; **T2** registro segnali reali con scostamento dal backtest;
  **T3** alert di "rischio evento" prima dei dati macro ad alto impatto; **T4** revisione dei difetti grafici segnalati.

### Fase 6 · Dati futuri (dal 2027)
- **R12 Liquidazioni reali** raccolte da oggi; **R13** rivalutazione di SOL dopo 10 trade su carta.

## W3 IN USO dal 12/11/2026 (decisione dell'utente, "ok punto 1")
**W3.2 dal 22/11/2026 (decisione esplicita dell'utente: "Ok 25-30"; obiettivo WR > 70%, rendimento massimo, DD 20–30%)**: stessi
segnali, rischio allo stop iniziale di nuovo 25% (R_LONG = R_SHORT = 0,25). Dal 2021: 78.474 $, DD −21,1%, WR 92%; 2018–20 DD −37,3%.
A 30%: 92.842 $, DD −21,8%, 2018–20 −40,4%. Il "backtest originale W2 + MACD" (118.628 $) non è riproducibile dal vivo. Tabella:
memoria/01-strategia/STRATEGIE.md. Il paragrafo W3.1 qui sotto resta come storia.

**W3.1 dal 19/11/2026 (delega dell'utente: "decidi tu stop, TP e capitale"; regola di scelta preregistrata in research/p2_nuovi/PREREG.md,
commit c8b2bd5)**: stessi segnali, stop e trailing di W3 (2,5 ATR settimanali, nessun take profit); rischio allo stop iniziale 10%
invece di 25% (R_LONG = R_SHORT = 0,10). Nessuna configurazione della griglia (rischio 5–25% × stop 2,0/2,5/3,0 ATR × TP parziale)
ha soddisfatto tutti i vincoli (OOS non peggiore di W3: 1,615 contro 1,639; vicini instabili) → ripiego preregistrato 10%, k 2,5.
Dal 2021: 10k → ~27,2k, DD −9,8%, CAGR ~18,6%, CAGR/DD 1,90 (W3 al 25%: 78,5k, −21,1%, 1,99); 2018–20: DD −19,2% (era −37,3%);
rischio di rovina (p30) 0,7% contro 48%. Perdita allo stop ≤ 10% della quota. Short aperto dal 16/11: esposizione 0,389 invece di 0,97.

W3 = W2 + MACD con tre modifiche (radar/weekly.py): 1) flusso perp = media degli ultimi 3 giorni di pf14z DISPONIBILI alla
chiusura della domenica (live_flow: rolling(3).mean().shift(1)), identico dal vivo e nel backtest; 2) trailing a cricchetto (lo
stop non si allenta mai quando l'ATR sale); 3) tetto di rischio 25% allo stop iniziale anche sui long (R_LONG). Liquidità remunerata
da flat: solo nota operativa, non nei numeri. Dal 2021: 13 trade, WR 92%, 10k → ~78,5k, DD −21,1% (W2 "come dal vivo" 103k, DD
−22,7%); 2018–20: ~25k con DD −36% contro 20k con DD −48%; 2018 −7% contro −33%. Trade di riferimento: research/weekly_w3_trades.csv.
Le sezioni sotto descrivono W2: valgono ancora per tutto il resto delle regole.

### Studio dell'utente · 06/12 — delta volume Binance al minuto (picco di vendite, assorbimento) · RESPINTO (research/delta_volume/)
Screenshot dell'utente: delta perp Binance −6 M$ in un minuto, 6 exchange positivi, prezzo fermo. PREREG d11a7d6 prima dei dati.
Klines 1m perp/spot 2020–2026 (data.binance.vision) + Bybit al minuto. Evento z ≤ −6/−10/−15 sulle 24 ore; P1 2020–23, P2 2024–26.
H1 (discesa dopo il picco) respinta: S=10 h=240 +0,06% P1 / −0,07…−0,14% P2 contro i controlli; short −0,25%/−0,07% a operazione
dopo i costi (10.000 $ → 670 $ / 5.655 $). H2 (non assorbito) si ribalta fra P1 e P2. H3 «solo Binance» 6–28 eventi: non testata.
H4 liquidazioni non testabile. Revisione indipendente: numeri riprodotti, nessun errore di codice.
**Lezione 137**: un minuto di delta taker estremo sul perp Binance non prevede il prezzo a 1–24 ore, in vendita né in acquisto;
il delta di un minuto si legge solo rispetto alla variabilità del giorno (−6 M$ il 05/12 era z ≈ −0,4, rumore). Con ~1.000
operazioni a 4 ore i costi da soli valgono −70/−80%: serve > 0,15% lordo a operazione. Conferma le lezioni 22–23 (il flusso
taker serve al più come peso su barre lunghe). Errore di disegno ripetuto della lezione 98: contare i gruppi dei sottotest
(assorbiti, solo Binance, senza liquidazioni) PRIMA di preregistrarli.

**Lezione 138** (avvisi informativi, research/avvisi/, 06/12/2026; PREREG non committato prima dell'esecuzione: ordine provato solo dagli orari dei file): con soglie tarate sulla frequenza dal 2021, solo tre avvisi restano silenziosi e utili:
conferma di un ingresso W3.2 alla domenica 20:00 UTC (100% di precisione, ma solo 4 ore di anticipo: prima di venerdì la
proiezione sbaglia 1 volta su 3–2), stop vicino al 2% (raro: gli stop di W3.2 scattano su crolli improvvisi, 7 su 9 senza
preavviso) e movimento orario oltre 5σ (≈ 3 al mese per asset; le code grasse rendono 3σ inutilizzabile, 12 al mese). Le rotture
orarie dei livelli di struttura sono rumore (4–9 al mese, 70–80% di rientri entro 5 giorni): restano mappa, non avviso.

**Lezione 139** (07/12/2026, revisione indipendente: verdetto confermato): la presa di profitto parziale su W3.2 condizionata a un evento di eccesso a favore non migliora nulla:
0/11 varianti (research/tp_capitolazione, PREREG 8943faa). Eventi provati: velocità di 1,5–2 ATRw in 3 giorni, oppure
3–4 ATRw dalla EMA21w. Azioni: vendere 25/50%, stringere il trailing a 1,5 ATRw, rientro.
BTC 2021→ 80–109k $ contro 115k (W3.2); senza lo short aperto 62–84k contro 89k; 2018–20 sotto W3.2 tranne V3/V4 (alla pari) e il trailing stretto V9 (un solo trade, il long del 2019).
Nei long dopo questi eventi il prezzo continua (mediana a 2 settimane +5/+13% contro +0,8% di un giorno qualsiasi) e il
trailing esce oltre il prezzo dell'evento: vendere lì taglia la coda. Sui short è il contrario: nei 3 casi chiusi (BTC 11/2022,
02/2026, ETH 11/2022) il prezzo è rimbalzato entro una settimana e W3.2 è uscita 25–41% peggio dell'evento; vendere metà avrebbe
dato +5/+7 punti log per trade. Il caso aperto di dicembre 2026 vale +0,5 punti al 06/12 (provvisorio). Sono 3 casi: è
un'ipotesi da preregistrare (solo short, campione minimo dichiarato), non una regola. Vendere su evento migliora il DD come
rischiare meno e batte solo la vendita in un giorno casuale (placebo p 0,001–0,05, in parte meccanico), non il tenere. Il caso del 05/12/2026: le regole su candele chiuse avrebbero venduto a 45.500 $ o 43.078 $,
non al minimo di 40.833 $. Non riproporre prese di profitto su eventi di prezzo nei trade settimanali senza un'ipotesi nuova
e un campione di short più grande.

**Lezione 140** (07/12/2026, revisione indipendente: verdetto confermato): il tempo di permanenza oltre un livello non distingue le rotture che proseguono da quelle che invertono
(research/dwell_time, PREREG bad1ac9; BTC ed ETH orari dal 2018, 6 famiglie di livelli, 1000 placebo, Holm m = 6): 0/6
famiglie passano; il delta accettazione − rifiuto a 7 giorni cambia segno fra periodi o fra asset in tutte le famiglie, i rifiuti
(60–71% delle rotture, come nella lezione 138) non portano a un'inversione media e il trade "segui l'accettazione, vai contro
il rifiuto" perde su tutte le famiglie e su entrambi gli asset dal 2018 e resta sotto il buy & hold dal 2021 (BTC 3–7k, ETH
2–11k; buy & hold 16k/19,5k; W3.2 115k). La quota di rotture accettate che "proseguono di 1 ATR" (~70%) è quasi tutta movimento
già avvenuto prima che l'accettazione sia nota: non usarla come probabilità. Struttura, estremi 20/55
giorni, EMA21w, numeri tondi, POC/VAH/VAL e picchi TPO tengono il 38–46% dei test, quanto livelli spostati a caso: sono mappa,
non segnale, e la legenda del Grafico deve dirlo. Il rifiuto del 05/12/2026 sotto 42k (1 ora) seguito dal rimbalzo a 48k è un
caso, non una regola. Con le lezioni 68, 75–77, 106–107 e 138 l'idea "livello + conferma di prezzo" è chiusa anche su base
oraria; riaprirla solo con un'informazione diversa dal prezzo (flusso, posizionamento).

**Lezione 141** (09/12/2026, revisione indipendente: verdetto confermato, eccesso short corretto in "resta ipotesi"; research/w33_verifica, PREREG 6a775ca): la "W3.3" della revisione esterna si riproduce al
centesimo (BTC dal 2018: W3.2 284.575 $, W3.3 364.828 $), ma solo l'eccesso short supera i criteri. **TP long del 50% a +2,5R:
respinto.** Su ETH peggiora (MAR 1,00 → 0,98) e scatta 4 volte in 9 anni. Tutto il guadagno di DD su BTC (−37,3 → −30,4%)
viene dal long del 2019: con un giorno di ritardo quel trade arriva solo a 2,46R e il vantaggio sparisce. Il livello 2,5R non è
migliore di un livello casuale fra 1R e 4R (p 0,125), e i vicini salgono con il livello, cioè conviene vendere il meno
possibile. Conferma le lezioni 73 e 139: sui long le uscite parziali tagliano la coda; un miglioramento di DD che viene da un
solo episodio non è un miglioramento.
**Eccesso short (A1,5 | B3, 50% all'apertura successiva): resta ipotesi.** 6 eventi su 6 positivi (+0,04 log medi),
MAR BTC 1,22 → 1,29 ed ETH 1,00 → 1,05, DD invariato; ma gli episodi indipendenti sono 4, 2 eventi sono su trade aperti e
nessun evento chiuso sta fuori dal campione della lezione 139. Un'ipotesi nata da N casi non si conferma ricontando gli stessi
casi: la soglia va fissata su eventi chiusi e successivi al campione d'origine, trade aperti esclusi. Prossimo passo: seguire in
tempo reale i prossimi short con evento (almeno 3 chiusi, Δlog > 0 in almeno 2/3) e, a parte, il campione Bitstamp 2014–2017.
**ETH 12,5% con tetto congiunto 25%: respinto.** Il tetto non lega mai, e ridurre solo ETH rende meno di un taglio uguale sui
due asset a pari DD. **Tempistica:** spostare l'esecuzione di 4–24 ore cambia il capitale finale di W3.2 di ±15% (MAR
1,11–1,49): ogni differenza fra varianti più piccola di questa va trattata come rumore. Lo slippage 0,5% costa il 13% dal 2018.

**Lezione 142** (09/12/2026, revisione indipendente: verdetti confermati; research/margini_w32, PREREG 990ea42, 8 varianti + 1 studio di eventi, Holm m = 6): le altre
correzioni proposte dalla revisione esterna non migliorano W3.2: 5 respinte, 3 inerti, 0 passano.
**Isteresi ±0,2 sul flusso: respinta** (BTC dal 2018 284.575 → 171.829 $, MAR 1,22 → 1,01; 5 trade su 5 peggiori; placebo
p 0,78): il margine del flusso non porta informazione e ritardare ingressi buoni costa (conferma 132).
**Soglie di distribuzione dimezzate: respinta**, pur riproducendo il numero della revisione (299.557 $, MAR 1,38, DD −33,5%)
e reggendo su ritardi e placebo: poggia su 6 trade, peggiora nel 2024+ (rientro del 01/2025, −15,6%), i vicini non sono
coerenti (×0,4 sotto W3.2) e su ETH porta il DD da −27,5 a −40,4% (MAR 1,00 → 0,56). **Soglie in z-score: respinta** (BTC DD
−45,4%, ETH MAR 0,50). Uscire prima per distribuzione obbliga a rientrare.
**Trailing con ATR congelato: respinto** (all'ingresso: MAR 1,36 solo a ritardo 0 e solo grazie al long del 2019, sotto W3.2
con ogni ritardo; al miglior prezzo: peggiora ovunque): l'ATR corrente a cricchetto resta.
**Salto dell'ingresso oltre 0,5 ATRw, stop ancorato all'ingresso, rischio dimezzato dopo 2 stop: inerti** sullo storico BTC
(nessun ingresso saltato a 8 ore, nessuno stop spostato, mai due stop consecutivi in perdita dal 2018): sono scelte di
prudenza operativa che il backtest non può né confermare né smentire; il salto dell'ingresso cambia segno con l'ora di
esecuzione (MAR +0,61 a 12 ore, −0,12 a 24 ore), cioè rumore.
**Eccesso short fuori campione: resta ipotesi.** Su Bitstamp 2012–2017 senza flusso ci sono solo 3 short chiusi e 1 evento
(+0,04 log); con la definizione larga 2 eventi, uno negativo. Un campione storico fuori origine non esiste: la verifica è
solo dal vivo (lezione 141). Metodo: un criterio "migliora" va letto solo su varianti che cambiano almeno un trade; un placebo
contro dati ruotati dice che il dato conta, non che la variante batte la regola in uso. **Dalla revisione indipendente:** tutti i "miglioramenti" di DD di questo studio (soglia short dimezzata, salto dell'ingresso, ATR dell'ingresso) passano da uno o due trade (short del 15–16/03/2020, long di maggio 2019). Quando un guadagno di MAR viene dal DD, il controllo "senza il migliore" va fatto togliendo il trade che determina il DD, non quello con il maggior Δlog di equity. Su ETH la soglia long di distribuzione di W3.2 sta su un picco stretto: è un rischio da diagnosticare, non una variante da cercare.

**Lezione 143** (09/12/2026, revisione indipendente: verdetto confermato, frase corretta; research/eth_soglia_distribuzione, PREREG 3e2f926, diagnosi senza varianti): il picco della soglia long di distribuzione su ETH non si conferma con la misura preregistrata, ma il margine è stretto. Indice di fragilità "robusta": 9/9 a ritardo 0, 7/9 (il minimo della classe) a 8–24 h. A ritardo 0 il MAR resta 0,95–1,06 fra ×0,80 e ×1,25 (trade identici a W3.2 solo fra ×0,90 e ×1,15); a 8–24 h regge solo fra −10% e +25% (a ×0,80 MAR −14/−24%). Fuori ci sono due scogli, ciascuno di un solo trade: a ×0,75 MAR 0,70 e DD −36% (long dell'11/2024, c = fund7/soglia 0,85), a ×1,30 MAR 0,59 e DD −40% (long del 09/2021, c 1,27). Per la regola del PREREG l'origine è "diffusa" (6 trade da 4 decisioni di soglia), ma il MAR fuori dal tratto dipende da 2–3 trade. ETH non vive più vicino alla soglia di BTC (circa 9% delle domeniche rilevanti in (0,75; 1,5] per entrambi); ha 5 uscite per distribuzione in 7 anni e una sola decide il DD. Uno spostamento del 25–30% della soglia, o del livello del funding, toglie al MAR il 30–40%. Non è un motivo per cambiare la soglia; i numeri di ETH vanno letti come "MAR circa 1,0 su un tratto stretto, 0,6–0,7 appena fuori". Metodo: un indice su finestra fissa (±20%) può dire "robusta" anche se la curva cade appena fuori; riportare sempre il tratto contiguo per ogni ritardo e il trade che fa ciascun gradino.

**Lezione 144** (09/12/2026, revisione indipendente: verdetti confermati, due frasi corrette; research/scalping_squeeze, PREREG f56d2cb, 6 varianti, Holm m = 6): lo "short squeeze intraday" (spinta ≥ 2σ in 4 ore, OI in aumento, funding regolato ≤ 0; analisi esterne di Grains e Chento del 09/12) non dà un vantaggio a un bot automatico su BTC/ETH (Binance 1m, 2020 → 11/2026, costi e funding reali, ritardi 0/1/5 minuti). **Fade dopo la spinta: respinto** (sviluppo −20%, PF 0,62; prova +2% a ritardo 0–1, negativo a 5 minuti e con slippage 0,05%, tutto il guadagno dai 3 trade migliori). **Ride: respinto** (sviluppo +15%, PF 1,28, ma p 0,02 ≈ 0,11 con Holm già lì e +1,6% senza i 3 migliori; prova +1%, PF 1,04, 2026 −4%). La condizione su OI e funding non aggiunge nulla ai semplici giorni di spinta (placebo b p ≥ 0,13 in entrambi i campioni). Shortare ogni spinta è la scelta peggiore (−66% in sviluppo); comprarla batte i giorni a caso ma netto dei costi va a pareggio: se c'è un effetto è una lieve prosecuzione, non un'inversione. Conferma le lezioni 78 e 82. Metodo: un p grezzo di 0,02 in sviluppo, in una famiglia di 6 test e con il risultato concentrato in 3 trade, non è "un vantaggio che regge"; nei PREREG chiedere Holm e "senza i 3 migliori" anche nello sviluppo, e committare ogni deviazione prima del rilancio.

**Lezione 145** (09/12/2026, revisione indipendente: verdetti confermati, una deviazione sui soli vicini del filtro; research/failed_breakout, PREREG 87f4305, 4 varianti, Holm m = 4 per campione): il «failed breakout» 4h di Pigeon (@level941: sweep sopra un massimo di swing con chiusura sotto, conferma alla candela dopo, stop sweep + 0,1 ATR fisso, target 2R, filtro "≥ 2,5R fino al floor") non dà un vantaggio a un bot su BTC/ETH (Binance 1m dal 2020, costi e funding reali, ritardi 0/5/15 minuti). **Regola dell'autore (short con filtro): respinta**: circa 4 trade l'anno, +8,7% in prova su 8 trade ma piatta in sviluppo e negativa nel 2021–23; più il filtro è severo, peggio va (sviluppo +6,8% / +3,1% / +0,1% a 2,0 / 2,5 / 3,0R). **Long speculare: respinto**, perde ovunque. **Short senza filtro: "resta ipotesi" solo per regola**: in sviluppo è rumore (BTC PF 1,01; i 3 trade migliori di ETH fanno 6,0R su 6,6R; a ritardo 0 PF 1,03), in prova R +0,46 su 29 trade ma +0,03R con N = 18, e con il massimo del giorno precedente come livello perde in entrambi i campioni. Al più un registro su carta senza aspettative (rivalutazione 30/11/2027: R ≥ +0,2 su almeno 12 trade nuovi, altrimenti si chiude); molto sotto W3.2. Metodo: un Holm < 0,05 nella sola prova con lo sviluppo piatto non è una conferma; il criterio dei vicini «per segno» è troppo debole (giudicarli con PF e rendimento in entrambi i campioni, e i vicini che cambiano solo l'uscita non sono indipendenti); le cache di risultati intermedi devono avere in chiave tutti i parametri. Conferma le lezioni 78, 82 e 144.

**Lezione 146** (12/12/2026, revisione indipendente: verdetti confermati, interpretazione di V6 corretta; research/assorbimento, PREREG 32be36c, 6 varianti, Holm m = 6 per campione, nessuna deviazione): l'«assorbimento» di Grains (11/12) tradotto in regola meccanica — delta taker perp a 60 minuti ≤ −3σ sui 30 giorni, sweep del minimo a 24 ore, prezzo sceso meno della metà dell'atteso per quel delta; ingresso alla rottura del massimo della finestra, stop sotto il minimo, target 2R, uscita a 24 ore — non dà un vantaggio a un bot su BTC/ETH (Binance 1m dal 2020, costi e funding reali). **Tutte respinte**: regola dell'autore −14% / −6% (PF 0,66 / 0,77, come gli ingressi casuali), ingresso immediato −46% / −5%, conferma spot −9% / −7%, speculare short +2% / −4%. L'assorbimento non aggiunge nulla al semplice sweep (−0,04 / −0,07R), né la conferma spot, né alcuno dei 69 vicini. Comprare subito dopo vendite forti su un nuovo minimo (V6) perde −0,30 / −0,27R, soprattutto per i costi di stop stretti; l'eccesso negativo sugli ingressi casuali c'è solo in sviluppo (−0,16R; −0,04R in prova): non è una prosecuzione sfruttabile e lo short speculare non regge in prova. **Limite**: il verdetto vale per l'approssimazione da delta e prezzo a 1 minuto del solo Binance — senza book, senza aggregato multi-exchange, senza il POI scelto a mano; il caso dell'11/12 è dopo la fine dei dati. Metodo: un conteggio sul primo evento di ogni grappolo non stima per eccesso i trade di una regola che rientra nel grappolo; prima di dire «il prezzo prosegue» confrontarsi con il placebo in entrambi i campioni, non con lo zero. Fra le lezioni 144–146 il filo supportato è che l'inversione long dopo un minimo nell'intraday perde; «il prezzo prosegue» resta un'ipotesi. Conferma le lezioni 78, 82, 137, 144 e 145.

**Lezione 147** (12/12/2026, revisione indipendente: verdetto confermato, spiegazione del «sotto 50%» aggiunta; research/alc, PREREG 283c8fc, 8 varianti, Holm m = 8; indicatore TradingView «ALC Ultimate» dell'utente, originali in research/alc/originale): l'ALC (cluster di liquidazione stimati da volume/OI e formula di liquidazione, bias con Auto-learn, percorso predittivo) non prevede nulla su BTC/ETH perp 5m e 15m dal 2021: 0 celle su 88 superano i criteri del file stesso. **«% previsione» del bias: circa 48%** (47,5–49,2%, decine di migliaia di previsioni indipendenti), sotto il 50% in modo significativo in sviluppo (anche con bootstrap settimanale). Non è un errore di segno: a 1–3 ore il prezzo ritraccia (il momentum ingenuo a 12 candele indovina il 46%) e il bias, che segue la mossa appena fatta, la eredita: 44% quando concorda con essa, 53% quando è discorde; invertirlo non arriva al 53%. Il percorso vale quanto lo scenario opposto (≤ +0,7 punti); lo sweep rimbalza solo 1–2 punti più di un tocco abbinato; le proiezioni rendono circa 0R lorde e da −0,09 a −0,25R nette. Fasce stimate contro posizioni reali Hyperliquid: lift 0,89, uguale al placebo (IC fino a 1,01: esclude 1,5 anche in 3 settimane, non un lift modesto). OI reale, delta taker reale e MMR Binance non cambiano nulla che regga in entrambi i campioni. Resta contesto visivo nella vista Breve, etichettato «precisione circa 48%, non è un segnale». Metodo: test di onestà con percorso continuo (ponte browniano); base del Bounce abbinata nel tempo e sulla chiusura; ablazioni con l'Auto-learn azzerando l'ingresso, non il peso; una precisione significativamente sotto il 50% va spiegata (campione a mano più predittore ingenuo) prima di chiudere. Conferma le lezioni 78, 81, 82, 144 e 145.

**Lezione 148** (12/12/2026, revisione indipendente: verdetti confermati, limite del cono negli estremi aggiunto; research/previsione_breve, PREREG 8bf2c00, Holm m = 28, nessuna deviazione): la direzione a 1–4 ore su BTC/ETH non è prevedibile in modo utile. Una logistica walk-forward (ritorni in σ, posizione nel range, delta taker, OI, funding) indovina il 52–54% (in prova 51,8–52,6%), come il contrarian ingenuo, e non lo batte dopo Holm; le ore «più sicure» (M3) arrivano al 54–57% in sviluppo e al 53–54% in prova, ma il contrarian fa lo stesso sulle stesse ore, e a 1 h le probabilità sono troppo sicure (dice 62%, succede 52%). Il lordo è circa 0 R perché le mosse sbagliate sono più grandi di quelle giuste (0,51 contro 0,46 ATR): il netto va da −0,06 a −0,17 R (fino a −0,20 in prova). Delta taker e OI del perp non aggiungono nulla (≤ 0,4 punti). **Il cono 10/50/90 in σ1h·√H per terzile di regime (B2) è calibrato** in media, per anno e per terzile (77–83% dentro, anche congelato al 31/12/2024), ma non negli estremi del regime: 65–72% dentro con regime nel 5% più alto (code 14–18%), 57–72% dopo una mossa di 3σ, 84–91% nel 5% più calmo. Il cono a mano dell'ALC (0,5 ATR × √t) è circa il 40% più stretto e contiene circa il 62% degli esiti. In pagina: niente direzione nuova; cono B2 con «circa 80%» e avviso «ora agitata» negli estremi; copertura misurata dal vivo nel registro (revisione se a 90 giorni esce da 74–86% o una coda supera il 14%). Metodo: una precisione sopra soglia non basta se non batte la base ingenua sulle stesse ore; misurare il lordo in R accanto alla precisione; un cono si giudica anche per decili dello stato alla decisione, non solo in media.

**Lezione 149** (14/12/2026, revisione indipendente: verdetti confermati, riproduzione esatta, inversione di segno riletta come rumore; research/dwell_levels, PREREG abd202ec, nessuna deviazione): Dwell Levels (Chento), da livello a livello, BTC ed ETH 15m, 2020–2026. Il prezzo che torna su un picco di tempo e volume a 10 giorni e lo rifiuta non porta al livello successivo: il lordo in R è circa 0 in sviluppo (da −0,01 a +0,10) e negativo in prova (da −0,01 a −0,32). 6 varianti su 6 respinte, inclusa la lettura fedele dell'esempio (V5, la peggiore fra quelle con filtro: −39% in prova). Il filtro RR ≥ 1,5 e le uscite a scalini non aggiungono nulla, e i costi (0,05–0,08R a giro) bastano a rendere negativo il risultato. Il vantaggio sui livelli spostati in sviluppo (+0,09R, circa 1,4 errori standard) non si ripete in prova: un cambio di segno di questa ampiezza è rumore, non un'inversione. Conferma le lezioni 140 e 145: livelli dal solo prezzo e volume, con conferma di prezzo, equivalgono a ingressi casuali anche a 15 minuti. Non testato: l'ordine al livello senza conferma (V7, da preregistrare; attesa: respinta). Il Grafico mostra i livelli come mappa, non come segnale. Metodo: riportare l'errore standard dell'R medio per campione prima di interpretare un segno; un placebo che sposta i livelli fra i picchi confronta picchi e valli, non picchi e caso.

**Lezione 150** (16/12/2026, revisione indipendente: verdetti confermati, solo correzioni di testo; research/dwell_strategia, PREREG 022fc920, esecuzione 85ec2908, Holm m = 18, nessuna deviazione): strategia propria dai Dwell Levels, chiesta dall'utente. 18 varianti preregistrate (livelli a 10 giorni o zone storiche a 40 giorni × ordine fermo al livello / rimbalzo con conferma / rottura × nessun filtro / tendenza W3.2 / funding+OI), BTC+ETH 1m 2020–2026, due placebo: 18/18 respinte, come atteso. La migliore dal 2021, rimbalzo confermato con filtro funding/OI (+18,5%, 101 trade), è rumore: sviluppo +0,32R ± 0,18, prova −0,32R ± 0,23 (26 trade), senza i 3 migliori +27% → +12% in sviluppo, ETH +0,02R, vicini 0/6 positivi in prova; con W3.2 50/50 abbassa il MAR da 2,07 a 1,62. L'ordine fermo al livello (3.000+ trade) ha lordo +0,03R solo con esecuzione al tocco: con 0,05% di penetrazione va a 0 e i costi (circa 0,06R) lo rendono negativo. La rottura perde ovunque (PF 0,73–0,85). Filtri di tendenza e posizionamento e zone storiche non aggiungono nulla oltre 2 errori standard: riducono i trade, non migliorano l'R. W3.2 resta 85.186 $ contro 11.852 $ della migliore. Non riproporre: livelli di permanenza come supporti e resistenze intraday con qualunque ingresso o filtro; ordini limite simulati al tocco senza penetrazione minima (nei prossimi studi lo stress con penetrazione è il caso base); la scelta del migliore fra N varianti sul periodo intero. Famiglia chiusa: si riapre solo con informazione non di prezzo e almeno 300 trade attesi in prova.

**Lezione 151** (20/12/2026, revisione indipendente: lettura corretta; research/book_liq, ADDENDUM b08f4129, lancio a86e219d, non regressione byte per byte sui dati del 22/11): book e liquidazioni, rifacimento con 44 giorni (988 foto, 714 nuove). H1 squilibrio: nessuna cella. H2 muro vicino: rimbalzo mai diverso dal caso (+3,5 punti); «raggiunto» +10,6 punti (85 contro 75%) contro tutte le foto, ma +7 a parità di volatilità e +2,6 con base nelle ±12 ore: i muri ≥ 3× compaiono quando il prezzo si muove, non lo attirano e non lo fermano. Il rapporto muro ask/bid a 24 ore è momentum (ρ +0,28 con le 24 ore precedenti). Si impara: la base casuale di un evento va presa nello stesso periodo (stessa volatilità) dell'evento, altrimenti misura il periodo; il p da permutazione con estrazioni indipendenti non vede episodi raggruppati (fino a 14 al giorno): usare p e IC per giorni; contare in anticipo gli esiti che si stamperanno e correggere per quel numero. Non riproporre: muri del book come supporti, resistenze o calamite, né lo squilibrio come segnale, per W3.2 o per l'esecuzione, senza base nello stesso periodo e almeno 3–4 mesi di foto. Prossima occasione, solo se richiesta: book_walls.csv non prima del 20/03/2027.

**Lezione 152** (21/12/2026, revisione indipendente: verdetti confermati, lettura di A08 corretta; research/uscite_ideali, PREREG 83b8ddb8, esiti a0011af1, 38 varianti, Holm m = 38 su Δ(CAGR/DD), nessuna deviazione): uscite per proteggere il profitto di W3.2, chieste dall'utente. Universo BTC dal 2018, ETH dal 2021 e 94 alt dello scanner (1.733 trade), motore che riproduce W3.2 al centesimo. Nessuna uscita protegge il profitto meglio di una riduzione del rischio: 37 respinte, 0 passano. Prese fisse, scalini, tetti alla restituzione, trailing più stretti, opzioni (premio −22/−34% del capitale), uscite veloci EMA10/MACD (W3.2 esce prima) e prese in R costano più del 10% su ETH o sulle alt, oppure peggiorano il calo massimo (fino a −9 punti). L'unica «resta ipotesi (debole, non distinta dal caso)» è META-30G (metà al 31° giorno dopo +15%): BTC+ETH ×1,31 con calo massimo −4,9 punti, ma è nata sugli stessi dati (lezione 135) e metà in un giorno casuale delle stesse operazioni fa ×1,29 e −4,7 (p ~0,25, controllo a posteriori del revisore); senza le 3 finestre migliori ×1,07 su BTC21 e ×1,00 su BTC18; nel 2018–2020 ×0,94; sulle alt ×0,96, sotto W3.2 a rischio ridotto, placebo p 0,995, Holm p 0,67. Il guadagno delle prese parziali su BTC/ETH dal 2023 è un effetto di periodo delle operazioni lunghe, non del momento d'uscita. Si impara: su uscite e prese parziali il test va fatto su Δ(CAGR/DD), non su calo massimo o restituzione, che qualunque uscita riduce per costruzione (falsi positivi 100% su dati sintetici); il placebo va fatto anche sul campione dove la variante «funziona», non solo su quello di conferma; una regola nata in uno studio precedente non si conferma sugli stessi dati. Non riproporre: uscite di prezzo per W3.2 (tetti, trailing, scalini, prese fisse o in R, uscite su EMA/MACD, opzioni di protezione) senza informazione non di prezzo e un campione davvero nuovo (BTC 2014–2017, operazioni dal vivo). Il confronto onesto per chi vuole un calo minore è W3.2 a rischio fisso più basso. Conferma le lezioni 101, 135, 141 e 151.

**Lezione 153** (21/12/2026, revisione indipendente: verdetti confermati; research/tradfi, PREREG 2edf4ee9, esiti f4f36db0, ADDENDUM e3e077d9 solo descrittivo, Holm m = 8): W3.2 sul TradFi, chiesto dall'utente. Regole di prezzo di W3.2 senza flusso perp (P) e con forza relativa (RS) su indici USA, 12 settori Fama-French, Brent/gasolio e 6 valute BCE, sviluppo 2000–2017 e prova 2018–2026: 0/8 passano; azioni non testate per mancanza di una fonte con i titoli usciti dall'indice (p = 1). P perde contro compra-e-tieni e contro T40 (long sopra la SMA40) in tutte le classi e in entrambi i campioni; nessun vicino si salva. Non è un artefatto: con OHLC vero (XSP) il CAGR/DD cambia di 0,02; gli stop iniziali sono il 2–5% delle uscite; la versione solo long resta sotto T40. Sul TradFi il tetto di rischio non vincola mai (esposizione ~1x): W3.2 diventa una tendenza 1x con uscite peggiori di una SMA40. Si impara: le regole di prezzo di W3.2 da sole non bastano fuori dalle crypto (conferma 74, 104, 118, 123 con 26 anni e classi nuove). [Corretto il 21/12: qui si attribuiva il vantaggio al flusso perp, ma questo studio non lo misura; sulle 94 alt, dove il flusso c'è, le stesse regole fanno −2,4% l'anno nel 2024–26, lezione 152.] Inoltre un passo descrittivo che si interrompe dopo i verdetti si completa con un ADDENDUM che non tocca i verdetti. Non riproporre: regole di prezzo di W3.2 o varianti di tendenza su indici, settori, materie prime spot o valute senza un'informazione non di prezzo. Scanner TradFi con segnali: non si crea; al massimo una tabella descrittiva dei perp HIP-3 con soli dati Hyperliquid (Cboe e Fama-French non si redistribuiscono). Prossima occasione: perp HIP-3 con il loro flusso, PREREG solo in avanti quando i mercati liquidi avranno 60 settimane di storia.

**Lezione 154** (21/12/2026, revisione indipendente con ricalcolo da zero: verdetti confermati; research/tradfi_strategie, PREREG e3e80a76, esiti 5e0ec6cb, Holm m = 18, fase 2b F6–F7 non eseguita): tendenza, rotazione settoriale, controllo della volatilità, ritorno alla media e stagionalità sul TradFi: 0/14. Sei regole battevano i confronti nel 2000–17, nessuna nel 2018–26, ma né il vantaggio iniziale né il suo calo si distinguono dal caso: non dire «ha smesso di funzionare». Si impara: il placebo deve ruotare quanto la variante, o confrontarsi al lordo dei costi, altrimenti misura i costi; la potenza va calcolata PRIMA di fissare il gate (qui con +6%/anno di vantaggio vero passa 0–8% delle volte), quindi «respinto» vuol dire «non dimostrato»; 3–5 test per ciclo con il vantaggio minimo rilevabile dichiarato, non 18; al revisore si danno i file e non le conclusioni (così è emerso che la sintesi data all'utente su F3 e F4 era sbagliata).

**Lezione 155** (21/12/2026; research/swing_donchian, PREREG ed esecuzione unica 6f93ebaa, Holm m = 3; revisione indipendente da fare): swing su BTC con l'insieme di 9 canali Donchian di Zarattini, Pagani e Barbon (2025), preso senza modifiche: RESPINTA. Fino al 19/03/2025 si riproduce (CAGR 29,2%, Sharpe 1,63, alfa 13,7%); nei 21 mesi dopo la fine del loro campione l'alfa è +0,2% ± 4,3 su BTC+ETH e +0,3% ± 2,3 su 108 alt. Oltre W3.2 non aggiunge nulla (−5,2% ± 2,4). Protegge nel ribasso perché è esposta in media al 22%. Si impara: una regola pubblicata va provata dopo la data finale del suo campione, non sullo stesso periodo; è l'unico fuori campione gratuito che abbiamo. Non riproporre: insiemi di rotture o di medie giornaliere su BTC con altri parametri.

**Lezione 156** (21/12/2026; research/premi, PREREG e24019ae, esiti 83db4ac5, Holm m = 4, revisione indipendente con ricostruzione dai grezzi: numeri confermati): cash and carry: premio esaurito su BTC, su ETH resta ipotesi solo grazie al 2024. Funding fra monete: respinto, senza il 2021 l'alfa lorda scende da 18 a 4. Flusso perp fra monete (P3): primo test a passare tutti i criteri, ma vale come informazione e non come strategia: alfa lorda 24 ± 7 il lunedì, circa 16 in media sui 7 giorni; netto meno liquidità +4 (t 0,6) sui 7 giorni e circa zero dal 2022. Si impara: (1) una regola settimanale si prova sui 7 giorni insieme, il giorno unico può essere fortuna (vale anche per la domenica di W3.2); (2) il criterio economico è «netto meno liquidità» con errore standard, anche senza l'anno migliore; (3) la definizione di un segnale si verifica sulle stesse monete dove si usa; (4) il placebo a pari rotazione non copre gli stili noti; (5) i pareri della sessione non vanno scritti nei file di stato prima della revisione. Non riproporre: carry su BTC/ETH finché il funding a 30 giorni riportato al capitale non supera la liquidità di 1,5 punti; funding fra monete; varianti di P3 scelte sugli stessi dati.

**Lezione 157** (22/12/2026; research/flussi_spot, PREREG ed esecuzione unica 57351279, Holm m = 3; revisione indipendente non fatta): flussi e deflussi spot (acquisti meno vendite a mercato su Binance) come strategia per lo Scanner, 479 monete con le delistate: 0/3. Fra monete: lorda +10,3 ± 4,6 punti l'anno, ma +17,1 nel 2020–23 e +0,6 nel 2024–26; netto meno liquidità −1,5, dal 2024 −13,5. Spot venduto con perp comprato (tesi «i grandi scaricano lo spot»): nessun effetto. Come filtro dei segnali W3.2 sulle alt: +0,35 ± 1,33 punti per operazione, dal 2024 −0,96. Si impara: vendite spot forti accompagnano la discesa, non la annunciano. Nello Scanner i flussi sono contesto. Non riproporre: flusso taker spot, da solo o contro il perp, come segnale o filtro sulle alt.

**Lezione 158** (22/12/2026; research/quotazioni_nuove, PREREG d56b448, esecuzione 4acfa67, Holm m = 2; segni ricontrollati con uno studio di eventi da zero, revisione di un secondo agente non fatta): short sui perp Binance appena quotati (età 15–180 giorni), coperto con BTC, 667 monete con le delistate: 0/2. N1 −3,6 ± 9,7 punti l'anno, calo −73%; N2 (solo sotto il primo giorno) +8,2 ± 9,3, calo −68%. Il 79% delle quotazioni rende meno di BTC e la mediana perde il 43%, ma il 36% raddoppia nella finestra: evento mediano +42%, medio −20%. Dal 02/2025 il funding pagato dagli short costa 19 punti l'anno. Si impara: la potenza va calcolata su portafogli con la stessa volatilità della regola (qui ES vero 9,7 contro 3,5 previsto); avere ragione spesso non basta a uno short. Non riproporre: short sistematico delle quotazioni nuove con altre età o soglie.

**Lezione 159** (22/12/2026; research/revisione_dic22, diagnosi senza varianti): l'uscita «distribuzione» ha prodotto il 74% del guadagno logaritmico di W3.2 dal 2018 e non scatta dall'11/03/2024 (funding a 7 giorni massimo 0,0003 nel 2025–26 contro la soglia 0,0009). Senza: 60.182 $ dal 2021 invece di 102.310, 153.563 $ dal 2018 invece di 292.812. W3.2 regge anche dopo (+31,8% l'anno dal 12/03/2024, BTC −15,3%), ma il numero da aspettarsi è quello senza distribuzione. Aggiorna la lezione 102 («circa un quarto del profitto»).
**Lezione 160** (22/12/2026; research/coro): far votare 189 varianti di W3.2 su un conto unico BTC+ETH è respinto, 0 criteri su 5 (73.697 $, calo −41%, Sharpe 1,02 contro 1,10 medio dei 7 giorni di W3.2). Mescolare varianti diluisce la regola. Riportare di continuo il peso all'obiettivo costa: 59.520 $ invece di 72.236 con le stesse operazioni. Un motore di portafoglio va prima validato rifacendo l'equity di W3.2 dalle sue operazioni.
**Lezione 161** (22/12/2026; research/due_motori): W3.2 più un libro long/short su altcoin (flusso, 8+8, volume ≥ 50 M$, permanenza al 40%, 7 tranche) sul capitale fermo è IPOTESI, 4 criteri su 5: 188.682 $ contro 68.494 di W3.2 con titoli di stato al 30/11/2026, ma calo medio dei 7 giorni peggiore di 2,6 punti. Alfa del libro +32 ± 10 punti, ricostruita alla cieca; guadagno concentrato in poche settimane e monete, dati già visti: attesa prudente 5–15 punti. Solo carta.

**Lezione 162** (22/12/2026; research/w32_unita, PREREG ef6a51f, 2 deviazioni dichiarate, Holm m = 4, revisione indipendente con codice riscritto: conti confermati): W3.2 + opzioni BTC al 5% nello stesso conto: 158.644 $ contro 72.236 $ dal 2021, calo −21,7% contro −20,2%; senza le 2 opzioni migliori 113.443 $. Conviene secondo i criteri, ma è descrittivo: 14 opzioni, dati già visti, stesso segnale (più rischio con perdita limitata, non protezione). Altcoin con segnale W3.2, ≥ 50 M$, massimo 3 posizioni: 0/4; la migliore (cancello di BTC) 38.173 $ con calo −51,8% e 45% vinte, e nel portafoglio non migliora W3.2. Si impara: (1) unendo due conti le quantità restano ferme fra gli ingressi (secondo errore uguale dopo Coro); (2) «BTC in posizione» si valuta all'apertura: nel giorno d'uscita è già fuori; (3) sulle altcoin il cancello di BTC aiuta, il flusso aggiunto no.

**Lezione 163** (22/12/2026; research/alt50, PREREG 2be725f, Holm m = 14): prime 50 altcoin per volume, punto nel tempo, 13 strategie standard (W3.2, trend, Donchian, EMA, MACD, Bollinger, RSI, flusso perp, funding, forza su BTC) più una selezione annuale: 0/14. Il trend a 28 giorni è vicino (30.071 $, 3 criteri su 4, Holm 0,128) ma vale solo fra 24 e 32 giorni, deve molto al 2021 (+86%, poi da −1 a +21% l'anno) e fa 564 operazioni l'anno. Si impara: la coppia moneta × strategia che ha funzionato non continua a farlo (Spearman +0,08 su 1.559 coppie, positive in entrambi i periodi 21% contro 20% attese): non scegliere altcoin dal loro backtest. W3.2 è positiva in entrambi i periodi solo su TRX, già sulla carta.

**Lezione 164** (22/12/2026; research/dwell_block, PREREG 0203833, Holm m = 7, nessuna deviazione): «dwell block» (zona a 15 minuti con permanenza alta e volatilità compressa) su BTC ed ETH: 0/7. Prima dei costi R circa 0, uguale a blocchi messi a caso; dopo i costi −0,03/−0,34R. Né flusso né verso di W3.2 aiutano. Il termine non ha una definizione pubblica. Famiglia della permanenza chiusa (lezioni 140, 149, 150, 164).

**Lezione 165** (22/12/2026; research/tre_nuove, PREREG 6ecce3c, Holm m = 12, nessuna deviazione): rotazione BTC-oro, opzioni BTC vendute a rischio fisso, short sui perpetui 30 giorni prima degli sblocchi ≥5%: 0/12 valide. Rotazione: rende (44,4% l'anno) ma cala −52%. Oro nella parte ferma di W3.2: 82,0k contro 62,5k, ipotesi, è la salita dell'oro e non la scelta dei tempi (p 0,17). Opzioni vendute: condor in perdita, niente premio dopo i costi. Sblocchi coperti con BTC: 57,2k, 34,3% l'anno, calo −39,5%, 2026 a −25%; il segnale cresce con regolarità entrando prima e batte le stesse monete in altre date (p 0,007, controllo successivo): da provare solo sulla carta. Si impara: gran parte del calo prima degli sblocchi è il calo generale delle altcoin contro BTC (−10 su −15 punti), quindi il confronto va sempre fatto con altre monete nelle stesse date.

**Lezione 166** (22/12/2026; research/modello_apprendimento, PREREG 76e7f18, Holm m = 8): quattro modelli che imparano ogni settimana a quali strategie dare capitale (fiducia progressiva, migliori tre, fiducia prudente, ridge con contesto), su 22 regole classiche e sulle nostre 27 curve d'archivio: 0/8. Inseguire le migliori dell'ultimo anno azzera il guadagno (10.162 $, calo −62%). Si impara: riconoscere una strategia buona fra 22 richiede anni (50% dei casi dopo 3 anni, 86% dopo 10), quindi con i nostri dati il peso alle strategie si fissa prima e si corregge solo con regole di allarme; conta di più unire strategie scorrelate che scegliere la migliore. Conferma 45, 60, 112, 113, 163. Un pareggio in argmax favorisce la prima colonna: nelle prove finte mettere la strategia buona in ultima posizione.
**Lezione 167** (22/12/2026; research/palestra, PREREG 38b72ec, Holm m = 6 modelli e 18 regole): regole giornaliere con obiettivo 5–15% e stop ≤10% su BTC, ETH, SOL, TRX e TradFi, scelte da un modello che impara ogni giorno: 0/6 modelli. Una sola regola regge, R3 «compressione e rottura» (bande strette da 120 giorni, poi chiusura fuori banda): 164 operazioni 2022–26, 54% vinte, +0,24 R, Holm 0,027; prima del 2022 +0,33 R (Holm 0,008); su 190 altre altcoin +0,07 R con p per mesi 0,195 → conferma parziale. BTC da solo −0,13 R. Da sola 4,6% l'anno con calo −6,5%; con W3.2 ridotta 18,4% contro 14,5% a parità di calo −10%, ma p 0,17 e nessun vantaggio nella seconda metà. TradFi: niente. Un pavimento rigido al −10% blocca il conto per sempre: serve un freno morbido. Imparare con soglia 95% ha promosso due regole poi perdenti (3,2% contro 5,0% di R3 fissa): soglia 97,5% nel ciclo dal vivo `radar/palestra.py`, sulla carta. Conferma 45, 166.
**Lezione 168** (22/12/2026; research/balzo, PREREG 34c0c56 e aggiunte prima di ogni ciclo): il balzo BTC +8,6% / ZEC +38% del 22/12 è nato da una notizia, senza volumi, posizioni o book insoliti prima. Accensioni a 15 minuti (z ≥ 6, volume ≥ 5×) su 12 perp dal 2021: rincorrere, vendere, aspettare il ritracciamento, comprare BTC quando parte un'altra moneta o quando ne partono tre: 0/7 (la migliore +0,06 R, p 0,16, zero a costi doppi). «Compra il crollo» sembrava solida (+1,0% in 24 ore in due periodi) e su 20 monete nuove e 2018–20 fa −0,02 e −0,01 R: un effetto visto nei dati si prova su dati mai aperti. Volumi e perp alzano di 11 volte la probabilità di un'accensione entro un'ora, ma fino al 3,7% appena; il book non aggiunge nulla e non dice il verso. Preavvisi (book svuotato, volume a prezzo fermo): 3,6–3,8 volte contro la volatilità delle 24 ore, 1,2–1,6 contro quella dell'ultima ora: abbinare sempre anche l'ultima ora. Per avvisare basta la velocità del prezzo: 48% dei balzi visto prima di metà strada con ~8 avvisi al mese per verso e moneta. Dopo un allarme contrario W3.2 non va chiusa (+0,5% in 24 ore). L'allarme regge su 28 monete mai usate per tararlo (43% dei balzi contro 3% di avvisi a caso). Comprare lo strappo in salita e tenere 4 ore rende +0,8% netto in media su due gruppi di dati (p < 0,001), ma nel 2018–20 p 0,06 e coi limiti veri (stop, rischio 1%, 3 posizioni) resta +0,8% l'anno, p 0,10: una media positiva a posizione libera non è una strategia. Book letto ogni 10 secondi (una notte): nessun verso a 1–5 minuti. Un programma sempre acceso deve dire quando è cieco: storia non scaricata all'avvio = nessun avviso per ore, in silenzio (corretto). Contare le confluenze (9 anomalie, 28 monete nuove) non rende l'avviso più affidabile: 51% dentro un vero balzo contro 62% del solo movimento × √volume a parità di avvisi. Quattro anomalie a prezzo fermo sembravano valere 2,07 volte: con vicini di pari volatilità 1,72; il confronto a fasce larghe gonfia gli eventi estremi. Prodotti: `radar/sentinella.py` e `radar/confluenze.py` (prime 50), solo avvisi. Conferma 72, 92, 144.
**Lezione 169** (23/12/2026; research/versione_unica, PREREG 3e94746, 1 deviazione dichiarata sulla fonte): versione unica di W3.2 su BTC ed ETH con opzioni. 0/3 varianti battono W3.2 + opzioni BTC 5% (rendimento/calo 2,71): riequilibrato con opzioni BTC+ETH 2,41, con sole opzioni BTC 2,43, condiviso con opzioni 2,66 e calo −31%. Opzioni ETH da sole: 16.352 $, 7/13 vinte, p 0,060, ma 2021–23 leggermente in perdita: non passano. Si impara: (1) riequilibrare BTC ed ETH toglie peso a ciò che rende; (2) il conto condiviso alza il rischio insieme al rendimento; (3) per un calo storico entro il 10% serve circa il 40% del conto, senza garanzia; (4) gli scambi Deribit prima di fine 2024 non sono più pubblici, le candele orarie dei contratti scaduti sì (scarto mediano 8,5%).
**Lezione 170** (23/12/2026; research/quants_md, PREREG 16db58d, Holm m = 5): 94 schede di quants.md, 5 regole mai provate sopra W3.2 + opzioni BTC (rendimento/calo 2,71): spread al posto dell'opzione 1,91, freno sul calo 2,57, regime di Hurst 2,83 ma non in ogni periodo, termometro del ciclo 2,38, spurgo dell'open interest 23 casi. 0/5. Si impara: (1) limitare il guadagno dell'opzione toglie proprio ciò che rende; (2) il freno riduce rendimento e calo nella stessa misura: tanto vale ridurre l'importo; (3) scegliere ogni anno la variante migliore del passato rende 20,6% contro 34,2% della W3.2 ferma; (4) Sharpe corretto 0,73–0,91: sotto la soglia di 0,95, il futuro va atteso peggiore; (5) calo oltre il 10% in un anno nel 96% delle storie a conto pieno: per restare dentro serve il 30% del conto.
**Lezione 171** (23/12/2026; research/popeye, PREREG 1e3baba, addendum 1, Holm m = 10): metodo di Popeye (range, uscita di un quarto, divergenza RSI, Fibonacci) tradotto in 5 regole a 1 e 4 ore su BTC ed ETH. 0/10. Le tre conferme insieme: +0,13 R dal 2021 ma −0,15 nel 2018–20. Unica ipotesi: rientro nel range a favore della tendenza a 4 ore (+0,21 R, 21 operazioni l'anno, calo −5,2% a rischio 1%); su dieci monete mai usate p 0,008 ma 6/10 positive, quindi non confermata; BTC quasi zero, 2026 in perdita. Si impara: tempo lungo e tendenza contano più delle conferme sul grafico; a 1 ora i costi annullano tutto.
**Lezione 172** (23/12/2026; research/wallet_99b8, PREREG d77cb1b, Holm m = 5): la strategia del wallet Hyperliquid 0x99b8… (solo long, compra nei cali, aggiunge, nessuno stop, esce a circa +1%) su BTC ed ETH è respinta, 0 su 5: con leva 4 si azzera in 99 partenze mensili su 99, senza leva −1,3%/anno con calo −79%, con stop 10% peggio. Il 100% di vincite è un effetto della regola (nessuna perdita viene mai chiusa), non una prova di bravura: di un trader guardare sempre calo e perdite aperte. Accanto a W3.2 nessuna variante migliora entrambi i periodi.
**Lezione 173** (24/12/2026; research/range_swing, PREREG 71dec8d, aggiunte 1 e 2, 146.880 combinazioni): swing su range low, mid, high, VWAP, POC e volumi su BTC dal 2018. Prova separata 0/7, ma la riconquista del mid del range settimanale guadagna: a 4 ore con VWAP mensile 180 operazioni, 67% vinte, 10.000 → 25.111 $, calo 10,4%, 9 anni su 9; a 1 ora con 4 conferme e obiettivo 2R 54.237 $, 51% vinte, calo 13,6%; entrambe in utile su 8 delle altre 11 monete, correlazione zero con W3.2. Trovate a posteriori: da provare sulla carta. Si impara: (1) il lato del VWAP mensile aiuta sempre, volume e POC no; (2) conta il range da lunedì a domenica, con altri inizi il vantaggio quasi sparisce; (3) la stessa ricerca su prezzi rimescolati trova risultati simili in 4 serie su 20; (4) le regole scelte solo sul passato perdono 6 volte su 7: guardare la famiglia, non la singola migliore.
**Lezione 174** (25/12/2026; research/dwell_scala, PREREG 158ac88, 216 varianti): short e long ai livelli Dwell con primo ritorno dopo 3 o 7 giorni e scala di 1–3 ingressi, come opera l'utente. 0/216 in utile sul 2018–26, finaliste 0/3 in prova, 0/11 altre monete. La scala porta le vincite dal 49% al 78% ma ne servono 87: perdite sette volte le vincite. I livelli del giorno reagiscono appena più del caso sul mezzo punto (44,0% contro 40,8%), meno dei costi; età, forza, volumi e tendenza del livello non aiutano (30.495 tocchi, 12 monete). I livelli restano una mappa. Non riproporre: scale su livelli di permanenza; percentuale di vincite senza il rapporto vincita/perdita.
**Lezione 175** (25/12/2026; research/dwell_strategia2 e research/dwell_copertura, al minuto, 13.230 + 1.440 combinazioni): livelli Dwell senza e con copertura (hedge). 0 promosse. Entrare a ogni tocco perde (BTC da 10.000 a 1.922); la copertura (blocco, mezza, rovescio) abbassa il calo solo perché la posizione è più piccola e toglie il guadagno dove lo stop guadagna. Unica forma in utile su BTC ed ETH in entrambi i periodi: tocco dopo una corsa ≥3% in 24 ore, stop 1,5%, obiettivo 2% (BTC +26%, ETH +52% in 9 anni, rischio 1%; con livelli a caso perde), ma scelta a posteriori, azzerata da costi doppi e smentita su monete nuove (positive 1/4, p 0,28). Il numero di respinte passate di un livello non prevede il tocco dopo (46,6% contro 49,1%). Non riproporre: coperture al posto dello stop sui livelli; voti ai livelli dalle respinte passate.
**Lezione 176** (25/12/2026; research/dwell_voto, PREREG 02e9cf7, 8 regole, Holm m = 8): voto dei tocchi Dwell con 16 dati insieme, riaddestrato ogni anno sul passato, BTC ed ETH. 0/8 promosse. La migliore (lineare, stop 1,5%, obiettivo 2%, 10% migliore) è in utile fuori campione 2021-26: +36%, calo 8,7%, PF 1,17, 5 anni su 6, ma p 0,195 contro livelli finti (in utile nel 62% dei casi con la stessa procedura), short in perdita, 62 operazioni l'anno, 2/4 monete nuove. Il vantaggio viene dal contesto (corsa 24 ore, ampiezza, fine settimana, ora), non dal livello: i 39 livelli attuali respingono il 51% di 2.652 arrivi. Da riaprire solo studiando il contesto senza livelli.
**Lezione 177** (25/12/2026; research/setup_simili, 6 regole, Holm m = 6): setup predittivi dai 100 momenti passati più simili (12 numeri, archivio BTC+ETH che cresce), ogni 4 ore, 2021-26 fuori campione. 0/6 promosse, ma «ampio» (stop 6%, obiettivo 12%, 30 giorni, forza ≥2,5) è il miglior esito predittivo finora: 10.000 → 19.707 $, PF 1,32, 5 anni su 6, utile su BTC ed ETH, long e short, p 0,010 (Holm 0,06), calo 20,2% (10,4% a rischio 0,5%), 65 operazioni l'anno; monete nuove 2/4 ma insieme p 0,040. Si impara: gli orizzonti brevi (stop 1,5%) non predicono nulla, quelli ampi un poco; le probabilità dette dai simili sono gonfiate (50% detto, 33% avvenuto), quindi vale la soglia di forza e non la percentuale. Candidato alla carta.
**Lezione 178** (25/12/2026; research/dwell_infraday): la regola Dwell da livello a livello (BTC, corsa ≥3% in 24 ore, stop 1,5%, obiettivo livello dopo) portata nel tool come «Infraday», sulla carta: motore identico allo studio su 528 operazioni, 60.000 → 84.457 $ a rischio 0,5%, calo 8,9%. Si impara: chi la segue a mano deve entrare subito (2 minuti dopo il tocco 78.606 $, 5 minuti 68.987 $), quindi serve l'avviso prima del tocco: a 0,8% dal livello precede l'81% degli ingressi, metà degli avvisi va a vuoto. Resta non promossa (scelta sugli stessi dati, ETH in perdita).
**Lezione 179** (25/12/2026; research/infraday_migliora, 13 modifiche a Infraday su 6 monete, scelta 2018-22, verifica 2023-26, 7 finaliste): su BTC nessuna batte la regola online in entrambi i periodi (84.457 $ da 60.000). «Stop su misura» (metà della volatilità giornaliera) supera le condizioni preregistrate (Holm 0,035, 4 monete su 6), ma differenza con la base t +1,4 e vantaggio nullo a costi doppi: solo controllo sulla carta. Si impara: chiudere metà a +1% o portare lo stop in pari toglie 15.000 $ su BTC (68.970 e 69.535); i livelli in memoria raddoppiano il calo (22%); aspettare la conferma a 15 minuti cancella quasi tutto il guadagno; volume, VWAP e trend non aiutano.

**Lezione 180** (25/12/2026; research/dwell_nuove, 8 strategie, 72 varianti, scelta anno per anno sul passato, Holm m = 9): livelli Dwell usati per altro che il rimbalzo (vuoto, falsa rottura, calamita, migrazione, rientro nella fascia, accettazione, corsa lunga, compressione). 0/8 promosse. «Migrazione» (long quando il prezzo a maggior permanenza a 5 giorni sale e il prezzo gli sta sopra) è in utile in 11 varianti su 12 e 5 monete su 6: 60.000 → 79.928 $ dal 2018, calo 5,9%, ma dal 2021 solo +10% e una media semplice a 5 giorni fa quasi lo stesso: è tendenza, non livello. Col tetto del 15% all'obiettivo scende a 68.754. Non riproporre: vuoto fra livelli, calamita, falsa rottura, corsa lunga sui livelli Dwell. Metodo: un'operazione a cavallo dell'anno sposta il confronto fra periodi, contare dall'ingresso; sostituire sempre il livello con una media semplice prima di attribuirgli il merito.

**Lezione 181** (25/12/2026; research/dwell_scaletta, 240 piani su BTC, scelta 2018-22, verifica 2023-26): come gestire a mano i tocchi Dwell. Solo i tocchi «forti» (livello del giorno, corsa ≥3% in 24 ore) sono in utile. Stop migliore 1,5% oltre il livello, obiettivo il livello dopo, tutta la posizione all'obiettivo: ordine unico 81.514 $ da 60.000 (calo 8,7%); la scaletta dell'utente a 0/+0,4/+0,8% 73.568 $ (calo 7,1%), perché quando il prezzo rimbalza subito restano fuori due ordini su tre. Metà a +1% alza le vinte (66-70%) e abbassa il conto. Tocchi in memoria o senza corsa: in perdita con ogni gestione (20.888-47.755 $). Guadagno concentrato nel 2020, 2021 e 2024; 2025-26 fermo. Altre monete: non regge. Non riproporre: stop più larghi del 1,5%, incasso parziale a +1%, scalette più profonde.

**Lezione 182** (25/12/2026; research/dwell_schemi, 7.477 setup BTC e 55.111 su sei monete, 5 metodi, prova 2021-26): gli «schemi sempre uguali» nei tocchi Dwell non esistono come regole fisse. 12 famiglie di forma e circa 2.500 condizioni: nessuna regge (correlazione 0,15 fra 2018-21 e 2022-26). 0/5 promossi contro la regola forte (74.807 $). Il voto degli alberi dentro i tocchi forti separa però buoni e cattivi su sei monete insieme (quinti da −0,12R a +0,17R, p 0,0003); su BTC da solo no (p 0,39). Premia il rimbalzo dentro il range settimanale, boccia la corsa in coda alla tendenza. I livelli veri battono quelli a caso sui tocchi forti (+0,13R contro −0,05R, p 0,024). Metodo: un solo modello illudeva (+0,38R), la media di 10 con i dati disponibili dal vivo dà +0,15R: provare sempre semi diversi e dati dal vivo prima di riferire un risultato.

**Lezione 183** (25/12/2026; research/put_rsi, preregistrata, Holm m = 4): «3-rule system, 95% win rate» (put vendute nei giorni rossi con RSI < 50, premio 5% a 30 giorni, chiusura a metà premio) su BTC 2018-26: 0/4 valide. 83% vinte e non 95%, da 60.000 a 38.572 $, calo 59%: guadagno medio 2,6%, perdita media 14,0%, serve l'84% per il pari. Il segnale fa peggio di giorni a caso (p 0,96); stop a 2-3× il premio e media a 200 giorni non bastano. Si impara: una percentuale di vinte alta non dice nulla senza il rapporto fra guadagno e perdita. Metodo: dopo un push verificare sempre che il commit remoto sia il proprio, prima di dire «online».
**Lezione 184** (26/12/2026; research/dwell_revisione, PREREG 6d7b3ec, 7 correzioni, 200 serie a caso): revisione Dwell. L'obiettivo va 0,1% prima del livello, dove scatta l'ordine opposto: BTC 81.531 → 85.532 $, calo 8,7 → 7,0%, coerente fra long e short; miglioramento piccolo (+0,015R). Pretendere guadagno/perdita ≥ 1 o 1,5 spostando l'obiettivo peggiora, così come allargare lo stop oltre il gruppo di livelli o entrare solo sull'ultimo. Short deboli (+0,04R contro +0,19R dei long). Dwell da solo rende circa il 4,5% l'anno; accanto al 40% di W3.2 + opzioni +27% l'anno con calo 9,5% (2021-26, dati già visti, correlazione 0,01). Non riproporre: G/P minimo spostando l'obiettivo; stop oltre il gruppo.
**Lezione 185** (26/12/2026; research/dwell_posizioni, 8 regole, Holm m = 8): livelli Dwell e posizioni dei futures (open interest, premio, conti long/short, livelli costruiti sulle aperture, due monete insieme, livelli larghi 30-90 giorni). 0/8 promosse. Pista: tocchi forti con open interest sceso nelle 24 ore, BTC 2020-26 +0,32R contro +0,05R (57% vinte, 60.000 → 77.842 $, calo 3,6%), p 0,007 ma Holm 0,059; regola congelata fallita su sei altcoin nuove (−0,04R, p 0,70) e BTC 2018-20 con margine Bitfinex nel verso giusto ma p 0,24. Da riaprire solo con tocchi nuovi di BTC. Non riproporre: livelli dalle aperture, Dwell largo, premio e conti piccoli come filtro. Metodo: controlli solidissimi sugli stessi dati (gradualità, ritardi, livelli finti) non bastano, la prova su monete nuove li ha smentiti; prima di una prova unica verificare che i dati siano completi.
**Lezione 186** (27/12/2026; research/dwell_predittore, preregistrata con quattro aggiunte): predittore dei setup Dwell riaddestrato ogni giorno (alberi su 55.000 tocchi di sei monete, memoria degli errori, correzione quotidiana). 0/4 regole battono i forti presi tutti (BTC 2021-26 60.000 → 77.639 $, calo 4,8%): solo forti favorevoli 68.913 $ (97 op, 59%, calo 3,5%), contrari 69.516 $ (208 op, 50%, calo 6,9%). Sulle cinque altre monete seguite separa (+0,15R contro −0,03R, p 0,0001), ma la prova unica su sei monete nuove non passa (+0,015R, p 0,33; differenza p 0,079) e su BTC 2024-26 va al contrario (46% contro 54%). Open interest, premio, conti, funding, umore, MVRV e DVOL non aggiungono niente a prezzo e volume. «Arrivo calmo» (niente corsa e volume nell'ultima ora) bocciato su monete nuove. Prossimo livello toccato: la sola distanza indovina il 66%, nessun modello fa meglio. Entrare a mercato mezzo punto oltre un livello debole è l'errore più caro (31% in utile, 60.000 → 5.573 $). Online dal 27/12/2026 come informazione in prova (`radar/predittore.py`, esiti dal vivo dal 28/12): da rivedere con almeno 30 tocchi forti dal vivo, mai come filtro prima. Non riproporre: altri modelli sugli stessi tocchi, fonti futures come dati in ingresso. Metodo: buona separazione sulle monete usate per addestrare non basta, la prova su monete nuove è quella che conta.
**Lezione 187** (29/12/2026; research/infraday_2026, PREREG fcabcd4, 6 modifiche, 3 finaliste): Infraday nel 2026 chiude in pari (26 operazioni, 50%, totale 0,0%, 60.000 → 59.977 $); medi −0,5%, deboli −51,0% (237 operazioni). Dal 2018 resta in utile (85.532 $, +0,12R sul 2018-25) ma il guadagno viene da 2020, 2021 e 2024 e dal 2025 è fermo (0,00R). 0/3 promosse: corsa oltre la volatilità, solo mercato mosso e la loro unione miglioravano il 2018-25 e peggiorano BTC 2026; stop su misura, freno sugli ultimi 20, niente fine settimana e autotaratura mensile fra 48 piani idem. Non riproporre: autotaratura dei parametri, freno agli errori, filtro di volatilità, filtro fine settimana. Unica cosa stabile in 9 anni: i tocchi deboli perdono (8 anni su 9).
**Lezione 188** (29/12/2026; research/ema200_scalping, PREREG be12806, 3 mercati): «EMA 200 su 1-15 minuti, ritracciamento, obiettivo allo swing, una vincita e ci si ferma» (post di NeosanTrades). 0/3. Future Nasdaq 2018 - 7/2025 al minuto: 2.836 operazioni, 52% vinte, 60.000 → 10.892 $, in perdita 8 anni su 8 dopo i costi e nel totale anche prima (−0,035R); 2026 quasi in pari negli orari del future (60.781 $). BTC ed ETH: vantaggio lordo circa zero e costi pari a un terzo del rischio (2026: 21.056 e 26.312 $). Si impara: fermarsi dopo una vincita rende verdi il 62% dei giorni di una regola che perde, e il 4,6% dei gruppi di 14 giornate somiglia al calendario del post; su un contratto che scambia a mercato chiuso separare sempre gli orari veri (il +14,9% del 2026 scende a +1,3%). Non riproporre: scalping a 1 minuto con stop sotto lo 0,3% su BTC/ETH. Dati nuovi utili: future NQ al minuto 2015 - 7/2025 (Hugging Face, MIT), QQQ al minuto da 4/2026 (Binance).
**Lezione 189** (29/12/2026; research/giornaliera_100, PREREG e addendum 45b1163): 100 $ al giorno su 10.000 $ solo BTC: non raggiungibile con poco rischio. Con calo circa 10% swing 4h + 1h + Infraday danno 3,5 $ al giorno nel 2023-26 (1,4 negli ultimi due anni), tutte e cinque + opzioni 5,5; per 100 $ servono 180-285 mila $. Si impara: (1) ottimizzare stop e obiettivo su ingressi già buoni peggiora il futuro (swing 4h da +0,61 a +0,07 R, l'originale resta a +0,27): non rifare; (2) «+100 $ e stop» taglia il guadagno di due terzi; (3) 15 regole di apertura e chiusura in giornata su BTC: nessuna supera i costi; (4) swing sul range settimanale, Infraday e W3.2 sono poco correlate: conta unirle, non ritoccarle. (5) Un'operazione BTC al giorno chiusa a +100 $: 384 combinazioni su 384 in perdita nel 2023-26, i costi (2.555 $ l'anno su 5.000 $ di posizione) superano ogni vantaggio; il blocco a +100 $ sul piano swing costa invece solo 0,7 $ al giorno. (6) Per rifare un'operazione controllare sempre il prezzo d'ingresso contro l'archivio: un minuto di anticipo sui tocchi Dwell falsava lo 0,23%.
**Lezione 190** (29/12/2026; research/dwell_predittore2, PREREG 652dfdd, 4 prove): sui Dwell si prevede meglio **quando** si arriva a un livello (Brier −4,2%) e **se sarà un tocco forte** (−11,6%), in tutti gli anni 2021-26, usando la volatilità di adesso invece di quella a 30 giorni. Non si prevede meglio **fin dove arriva** (obiettivo scelto dal modello +0,06 R contro +0,16 del piano) e dodici monete invece di sei non separano i forti nel 2024-26.
**Lezione 191** (29/12/2026; research/notizie_macro, 4 shock, 36 varianti W3.2): ridurre o fermare W3.2, o saltare i tocchi Dwell forti, dopo shock geopolitici, di VIX, petrolio o politica non passa (Holm 0,64 e 0,86). Le notizie restano un avviso, non una regola.
**Lezione 192** (29/12/2026; research/dwell_reazione, 7.475 tocchi BTC contro 60 serie a caso): «le linee reggono in giornata?» +1% prima di −0,5%: tutti 40,4% contro 40,1% del caso; forti 47,5% contro 42,3% (p 0,02, Holm 0,066). L'appoggio preciso con rimbalzo dell'1% capita una volta su quattro anche su linee a caso: un tocco riuscito non prova la linea. Le linee dell'utente hanno retto 2 su 2 dal vivo (47.860, 28 e 29/12).
**Lezione 193** (30/12/2026; research/dwell_borsa, 375 tocchi forti dal 2019, Binance spot contro Bitget perpetual al minuto): gli stessi ordini danno lo stesso esito 96 volte su 100; stop solo su Bitget 8, solo su Binance 8; 5 ordini non presi, tutti vincenti su Binance. Conto 81.945 $ contro 84.609 $: la borsa conta poco, i tocchi appena sfiorati di più. Stop sul mark e prezzi corretti con lo scarto NON passano (peggio nel 2019-22). Bitget non fa ombre anomale: la più lunga di cinque borse 1 volta su 60. Attenzione: moduli con nomi generici (scarica, altre) vengono presi da altre cartelle di research: dare nomi unici.
**Lezione 194** (01/01/2027; research/dwell_volumi, 2 piani scritti prima, BTC + 11 monete): (1) i Dwell sono davvero un magnete, ma debole: toccati in 24 ore 54,2% contro 51,8% di livelli a caso a pari distanza (p < 0,02). (2) Andare contro una rottura quando i volumi spariscono: 0/8 regole. (3) Su BTC il volume della prima ora oltre il livello separa (+0,16R pochi, −0,24R tanti, p 0,0005) ma su 11 monete p 0,053 e regola in perdita su 10 di 11: pista da seguire dal vivo su BTC, non una regola. (4) Seguire la rottura con tanti volumi non passa. (5) Anticipare l'ordine per non essere sfiorati peggiora: 82.334 $ a 0,1%, 70.542 a 0,3%. Non riproporre: ordini anticipati, rottura seguita col volume, calo dei volumi dopo la rottura.
**Lezione 195** (01/01/2027; research/dwell_2026, 7.776 combinazioni scelte sul 2018-25, tre piani scritti prima, solo BTC): Infraday + «rottura» (ora chiusa oltre il livello con volume sopra il solito dopo corsa ≥2%, si segue, stop 2,5%) con ordini separati: 871 operazioni, 56% in utile, 60.000 → 101.925 $, calo 5,3% (Infraday da solo 85.532, 7,7%); 2026 +2,5%, 60.254 $; 2025-26 61.971 $. Meglio di 60 serie a caso su 60, ma la rottura scelta anno per anno sul passato perde (−12,7R) e la stessa ricerca su livelli a caso ne trova una uguale 5 volte su 24: candidata da provare dal vivo, non dimostrata. Chiudere il rimbalzo e girare quando il livello cede rende meno che tenere i due ordini separati. Le migliori del 2026 col senno di poi non valgono prima. Metodo: dopo una ricerca grande rifare la ricerca intera su livelli finti, non solo la regola scelta.
**Lezione 196** (01/01/2027; research/dwell_video, PREREG ce99eeeb, 24 varianti + 16 esplorative, solo BTC): metodo del video «Dwell Blocks Explained» (livelli dagli anni di storia e dalle ombre; «se non fa un nuovo minimo, risale; se lo fa, prosegue»). 0 promosse: la scelta fa 57.007 $ nel 2024-26 e 56.429 $ nel 2026 (78 op, 34,6% in utile, calo 11,0%), batte solo il 62,5% dei livelli a caso. La conferma dei minimi vale 61-66 casi su 100 contro i 65-68 dati dalle distanze. Nel 2018-23 perdono tutte. Non riproporre: livelli da 3 anni o da tutta la storia, livelli dalle ombre a 4 ore, minimo più alto/più basso come conferma sui livelli. Regola dell'utente: ogni idea nuova si presenta solo col backtest 2026 accanto agli altri anni.
**Lezione 197** (01/01/2027; research/dwell_formula, 84 formule, solo BTC, richiesta dell'utente): come si determinano i livelli Dwell. Vince «ombre × tempo» sulle giornaliere (√ dei giorni in ombra per i giorni passati sul prezzo, picchi distanti l'1,2%, 1.500 giorni esclusi gli ultimi 90): Binance 7 linee di riferimento su 8 entro 0,25% (p 0,014), Bybit 6 su 8 (p 0,089, sotto il criterio); versione online 8 su 8 entro 0,5% contro 4,5 a caso, ma definita dopo aver visto le linee. Come segnale è BOCCIATA: regole Infraday 2026 121 op, 42,1%, 54.704 $, calo 11,1%; 2018-26 1.306 op, 33.476 $, calo 46,4% (oggi 59.977 $ e 85.532 $); tocchi 40,4% contro 40,2% a caso. Solo mappa: nessun avviso o decisione la legge. Non riprovare questi livelli come segnale.

**Lezione 198** (01/01/2027; research/dwell_parita, solo BTC): il conto su carta di Infraday (radar/infraday.py) era rimasto a stop dall'ingresso e obiettivo sul livello, mentre avvisi e backtest usavano già stop 1,5% oltre il livello e obiettivo 0,1% prima (lezione 184). Vecchie uscite: 84.457 $ dal 2018 e 58.903 $ nel 2026; uscite degli avvisi: 85.532 e 59.977 $. Corretto con il sì dell'utente: motore del sito uguale allo studio su 528 operazioni. Regola: quando cambia una regola operativa si confrontano fra loro avviso, conto su carta e backtest, non solo i due che si stanno toccando.

**Lezione 199** (02/01/2027; research/dwell_cavalca, PREREG e35d3363, 24 varianti, solo BTC): livelli Dwell solo nel verso della tendenza, metà al livello dopo, stop in pari e resto lasciato correre fino a 30 giorni. Non passa: la variante scelta sul 2018-22 fa 64.682 $ nel 2023-26 contro 65.443 di Infraday (2026: 60.422 contro 59.977) e batte solo il 60% delle serie a caso. Le varianti con media 20 giorni brillano nel 2026 (65.258 $, 60%; solo short 74%) ma perdono nel 2018-22 (51.062 $, calo 22%): buon periodo, non regola. Indizio: i tocchi Infraday contro la media a 50 giorni rendono quasi zero (222 operazioni, 61.672 $) e quelli a favore quasi tutto (309, 83.411 $, calo 3,6 invece di 7,0); con medie 20 e 200 non si vede.

**Lezione 200** (02/01/2027; research/dwell_chiusura, PREREG 12a7b425, solo BTC, scambi orari di cinque mercati + posizioni aperte, 2020-26): quando chiudere al livello Dwell dopo. 0/5 uscite battono «tutto chiuso al livello» (86.693 $ dal 9/2020; 2026 60.244): tenere metà solo se l'ora chiude oltre è pari (86.976; 2026 59.654), tenerla sempre con lo stop in pari costa 10.000 $ (76.698, t −2,2; 2026 58.591). Un'ora dopo il tocco, oltre il livello il prezzo continua 62 volte su 100 (132 casi), 50 se le posizioni sono scese (40), 68 se no (87); respinto con posizioni non scese torna indietro 57 su 100. «Superato con tanti scambi, scambi in calo, rientro»: 45 casi, 53%, 59.027 $: meglio che senza condizione (53.459), non in utile. Metodo: confrontare sempre due motori indipendenti (trovate 21 operazioni perse in dwell_cavalca).

## Memoria dell'algoritmo principale · W2 + MACD (aggiornata 05/11/2026) — LEGGERE PER PRIMA
Unica strategia del tool e dei segnali reali dal 05/11/2026 (decisione dell'utente: "il settimanale con grandi quantità di denaro
e poco rischio funziona molto di più"). Tutto il resto (v2 giornaliera, intraday, materie prime) è spento o rimosso. Le sezioni
più sotto su v2 (obiettivi WR ≥ 70%/DD ≤ 15%, roadmap R1–R13, giri a due tempi) sono storiche: valgono solo come metodo.

**Regola in uso** (`radar/weekly.py`): BTC settimanale. Regime SMA40w/EMA20w; ingresso long alla chiusura sopra EMA21w con flusso
perp pf14z > 0; filtro F1: in un trend ≥ 16 settimane sopra la SMA40 nuovo long solo con MACD(8,21,5) > segnale e > 0. Uscite:
trailing 2,5 ATRw, chiusura settimanale sotto EMA21, distribuzione. Short in perp solo in trend ribassista, rischio max 25%.
Long in spot 1x, ingresso pieno il lunedì, 100% di `RADAR_CAPITAL`. Dal 2021: 14 trade, WR 93%, 10k → ~122,7k, DD −22,7%.
Posizione reale: long dal 24/08/2026 a 77.812 $, trailing 71.415 $.

**Cosa funziona (non toccare senza prove forti)**
- Il vantaggio è evitare i bear (2022) e restare nei grandi trend: le code destre fanno il rendimento (lezioni 58, 73).
- Il MACD settimanale serve come FILTRO dei rientri nei trend vecchi, non come uscita né come strategia a sé (64, 66, 79).
- Il flusso perp serve a scegliere i trade, non a dimensionarli (57). Ingresso pieno, niente DCA (53). 1x, niente leva (58).
- Stop/trailing a ~2,5 ATRw: più stretti cadono nel rumore, più larghi non scattano (60).

**Cosa NON funziona (già provato, non ripetere)**
- Incroci MACD settimanali da soli, long/short a ogni pallino o solo pallino verde sotto lo zero, con o senza EMA20/50/200 e
  SMA200: instabili, sotto W2 su BTC, sotto B&H su SOL (79). Le liste di trade segnate a mano omettono i falsi segnali.
- Uscite parziali (73), DCA in entrata (53), size sulla volatilità o sull'equity (60), stop più stretti (60).
- Supporti/resistenze e volume profile come segnale (68, 75–77): S/R restano solo mappa visiva in dashboard.
- Liquidazioni stimate (72, 81: né calamita né conferma degli S/R; lo squilibrio vale al più 12–24 ore), crollo "da volume"
  come uscita (69), nube Ichimoku come filtro (67).
- Altre crypto e indici azionari: il vantaggio è specifico di BTC (71, 74). Intraday: rimosso (78).
- Strategie short dedicate (regime, MACD, rimbalzo fallito, top di distribuzione, affollamento perp): sotto gli short di W2 (80).
- Correggere un singolo trade perso: non inseguire dopo una settimana > 2 ATR, uscita su flusso perp negativo per 2–4 settimane,
  stop a pareggio dopo +1/+1,5 ATR (88): salvano il caso, costano sul resto dello storico.
- Intraday a mano su BTC/ETH/SOL (rotture 4h, ritracciamenti 1h, flusso e derivati, uscite a gradini): nessun vantaggio dopo costi
  e ritardi reali (78, 82). Da riprovare solo con esecuzione automatica e test su dati mai visti.

**Rischi da ricordare** (corretti dalla revisione del 11/11/2026): un ingresso long vicino a un top non è coperto: il 07/01/2018
la regola compra a 16.150 $ e perde −41% in un solo trade (stop iniziale 2,5 ATRw = 40% del prezzo; il filtro MACD blocca solo i
rientri successivi; nessun filtro a 200 giorni o mensile lo evita). Anno 2018: −14/−33% secondo la data di partenza, DD −48%; senza
filtro MACD fino a −54/−72%. Il "−18%" scritto in precedenza era sbagliato. I long non hanno tetto di rischio (gli short sì, 25%).
**Attese realistiche** (studio di robustezza): il backtest 10k → ~119k è il massimo di una famiglia (mediana dei parametri vicini
~100k; mediana dei 7 giorni di chiusura settimanale 55k; "come dal vivo" con il flusso del sabato 103k; walk-forward 60k, DD −39%).
Per i prossimi 3 anni: CAGR mediano ~+31% (10°–90° percentile −3%/+88%), DD mediano −31%, uno su quattro oltre −40%.

**Preferenze dell'utente**: swing di momentum long/short sui grandi movimenti, poche operazioni con capitale grande e poco rischio;
risultati sempre dal 01/01/2021 (10.000 $ a 1x, DD, WR, trade) con tabella; confronto con B&H e con W2 attuale; autonomia nelle
decisioni; risparmio di token (sub-agent per le ricerche, report settimanale leggero il lunedì). L'utente guarda TradingView
settimanale con MACD 12/26/9 (pallini), EMA20/50, EMA200, SMA200 e livelli orizzontali: le sue idee vanno tradotte in regole
meccaniche e testate su TUTTI i segnali, non solo quelli che ricorda.

**Metodo per ogni idea nuova su W2**: preregistrare ≤ 8 varianti; stessi parametri su tutto; split 2021–23 / 2024–oggi; parametri
vicini; togliere il trade migliore; confronto a pari drawdown; promuovere solo se migliora la famiglia, non il massimo.

**Idee aperte per migliorare W2** (in ordine): 1) protezione da un 2018 ripetuto (lezione 62: trend giovane + niente ritest del top,
da confermare dal vivo); 2) gestione del trade aperto dopo grandi guadagni senza tagliare le code; 3) short più efficaci nei bear
con lo stesso schema del filtro MACD; 4) usare il segnale MACD/EMA dell'utente come conferma visiva in dashboard, non come regola.

## Registro settimanale (resoconto del lunedì)
- **09/11/2026** · Chiusura 08/11 $74.851 sotto EMA21 $76.596 → **USCITA W2** all'apertura di lunedì (~$74.757 su Coinbase):
  long dal 24/08 a $77.812, circa −3,9% sul prezzo (−4% con i costi), uscita per EMA 21 prima del trailing ($71.129). Filtro MACD ok
  (trend 12 settimane, F1 non attivo), regime neutro. Storico dal 2021: 10.000 $ → ~118.900 $, 14 trade, WR 92,9%, DD −22,7%.
  Registro reale vuoto (nessun /entrato). Alert di uscita inviato dal giro delle 00:48 (nessun errore Telegram nei log).

## Revisione completa del progetto · 11/11/2026 (codice, robustezza, migliorie, analisi tecnica, operatività)
File: research/w2_robustezza/, research/w2_migliorie/, research/ta_settimanale/. Sintesi:
- **Codice (bug da correggere)**: 1) dal vivo la decisione usa il flusso perp del SABATO (quello della domenica non c'è ancora al
  primo giro del lunedì), il backtest quello della domenica: "come dal vivo" 13 trade e 103k invece di 14 e 118,6k; 2) un segnale
  che cambia dopo la revisione dei dati non viene riconciliato; 3) l'alert è segnato come inviato prima dell'invio (se Telegram
  fallisce è perso); 4) il trailing può allentarsi quando l'ATR sale (54 volte; il cricchetto non cambia nessun trade storico);
  5) lo stop comunicato all'utente può differire da quello sorvegliato; 6) la conferma finale dell'uscita (prezzo reale) è
  scartata come doppione; 7) i test girano prima del giro e bloccano gli alert se falliscono. Nessun look-ahead in medie, MACD, ATR.
- **Operatività**: i workflow girano ogni ~2,5 ore (massimo ~10 h), non ogni ora; i wallet ogni ~6 ore, non 5 minuti; nessun
  segno di vita periodico; una fonte dati non usata da W2 può fermare tutto il giro; fallimenti silenziosi. Token mai nel repository.
- **Lezione 83**: dieci migliorie preregistrate di W2 (uscita EMA21 più lenta/veloce, rientri, runner, leva nel regime migliore,
  cricchetto, tetto di rischio sui long) e otto regole di analisi tecnica settimanale/mensile (200 giorni + MACD, Faber 10 mesi,
  MACD/RSI mensili, Mayer, volume): nessuna rende di più in modo robusto. I guadagni apparenti vengono da un episodio (2021) e si
  rovesciano nel 2018–20. Unico guadagno gratuito: far rendere la liquidità da flat (+~2 punti l'anno). Il tetto di rischio R25
  sui long è un'assicurazione (2018: −41% → −25%, DD −48% → −32%) che costa il 22% dal 2021: scelta di rischio dell'utente.
  200 giorni e MACD sopra lo zero sono quasi la stessa informazione (accordo 86–94%); il MACD sotto il segnale precede la rottura
  della 200 giorni di ~6 settimane ai top (9 su 9). Utili come contesto in dashboard, non come regole.

### Nuova strategia settimanale/mensile con volumi e S/R · 11/11/2026 · NON ADOTTATA
Otto varianti solo long (struttura S/R a swing, canale 20/10, VWAP 26 settimane, bilancio dei volumi, voto, mensile) + trailing
ATR, scelte sul 2014–20 e giudicate una volta sul 2021→oggi: la scelta (VWAP + bilancio volumi + trailing 4 ATR; 2014–20 MAR 2,09)
fa 10k → 13,2k con DD −56% contro buy & hold 25,2k e W2 118,6k; nessuna delle 40 combinazioni batte il buy & hold dal 2021.
**Lezione 84**: prezzo, volume spot e supporti/resistenze da soli non indicano la direzione su BTC settimanale dopo il 2021
(35% di trade vinti, falsi breakout); il vantaggio di W2 sta nel flusso dei perpetual e nell'uscita rapida. La classifica di un
periodo non predice quella del successivo (correlazione 0,16). File: research/nuova_strategia/REPORT.md.

### Sfida a W2 + MACD · 11/11/2026 · profitto non battuto, versione più solida proposta (W3)
Tutto con il flusso disponibile dal vivo. Flusso medio a 3 giorni: mediana sui 7 giorni di chiusura 53k → 67k, minimo invariato
(marginale); 7 e 28 giorni peggiorano. Tranche su più giorni di chiusura: stesso rendimento del "giorno medio" con DD −23%.
"W3 domenica" (flusso 3 giorni + cricchetto + liquidità 3,5% + tetto di rischio long 25%): 85k, DD −20,7%, MAR 2,13 contro
W2 dal vivo 103k, DD −22,7%, MAR 2,16; nel 2018–20 26,8k (DD −36%) contro 20,0k (DD −48%), 2018 −7% contro −33%.
**Lezione 85**: W2 non si batte sul rendimento dal 2021 con i dati disponibili; si può comprare robustezza (tetto di rischio,
cricchetto, flusso mediato) pagando ~17% del risultato. Da applicare solo su ordine dell'utente. File: research/sfida_w3/REPORT.md.

### Censimento dei 15 indicatori comuni + indici + schema multi-timeframe · 11/11/2026 · NEGATIVO
Stesso metro per tutti (parametri da manuale, settimanale, dal 2021 e 2014–20): EMA 20/50/200, MACD, RSI, ADX, Bollinger, ATR,
VWAP, Volume Profile, OBV, CVD, Fibonacci, Ichimoku, Stochastic RSI, OI, funding; Nasdaq, S&P 500, dollaro, VIX. Da soli: 12–30k
con DD −45/−75% (buy & hold 25k). Come filtro di W2: nessuno migliora in entrambi i periodi; quelli neutri non cambiano trade.
Voto di 13 indicatori: 28,9k, DD −55%; con il CVD perp: 32,1k, DD −27%. Schema intraday 1D/4H/1H del file dell'utente: 18
combinazioni, tutte in perdita (PF 0,58–0,94). Liquidazioni: contano come meccanismo, non come segnale con dati stimati.
**Lezione 86**: gli indicatori comuni di prezzo e volume e gli indici azionari/dollaro non aggiungono informazione a W2; l'unica
informazione che separa è il flusso dei perpetual. Non ancora provati e con logica diversa: cash and carry (per la liquidità da
flat) e liquidity sweep meccanico su 1h/4h. File: research/censimento/REPORT.md.

### W3 sulle top 10 crypto per capitalizzazione · 12/11/2026 · non generalizza
**Lezione 87**: applicata senza modifiche alle top 10 di oggi (BTC, ETH, BNB, XRP, SOL, TRX, HYPE, ZEC, XMR, DOGE; dal 2021),
W3 batte il buy & hold in MAR in entrambe le metà solo su BTC, ETH e DOGE (DOGE perché il buy & hold ha perso il 90%). Sulle altre
WR 19–43% e DD −40/−88%. Il paniere dei 10 dimezza il DD (−15,7%) ma fa 33k contro 78k di BTC da solo (MAR 1,44 contro 2,00).
Il vantaggio resta specifico di BTC; ETH al massimo una seconda gamba piccola (50/50: 56,6k, DD −20,2%). File: research/top10_w3/README.md.

### Il trade perso del 24/08 → 09/11/2026 (−4,1%) · 12/11/2026 · nessuna modifica
**Lezione 88**: la perdita veniva da un ingresso dopo una sola settimana esplosiva (+2,2 ATR) seguito da 10 settimane di flusso perp
negativo con prezzo in salita. Tre regole per evitarla (non inseguire, uscita su flusso negativo persistente, stop a pareggio dopo
+1 ATR) salvano questo trade ma costano altrove: "non inseguire" cambia solo questo caso, il flusso negativo taglia i grandi trend
(−14/−34k dal 2021), il pareggio costa il 21% nel 2018–20. Una perdita del 4% con rischio iniziale del 21% è il funzionamento
previsto, non un errore da correggere. Il vero rischio da coprire era un altro (long vicino a un top): già coperto da W3.
File: research/perdita_2026/PREREG.md, research/LOSERS.md.

### Tesi del trader: perp in vendita, spot che assorbe, poi riequilibrio · 13/11/2026 · solo contesto
**Lezione 89**: dal 2021 il riequilibrio del flusso perp Binance dopo vendite con spot in acquisto dà +1/+3 punti a 7 giorni, ma
passa il placebo solo in 2 varianti su 8 con vicini incoerenti; nessuna variante batte il buy & hold come trade e nessun preavviso
sugli ingressi W3 (che usa già pf14z). Contesto, non regola. File: research/flusso_trader/README.md.

## Resoconti settimanali
- Resoconto settimanale 14/12: chiusura del 13/12 a 47.601 $ → W3.2 resta SHORT dal 16/11 (ingresso 65.286, +27,1% sul prezzo, trailing 60.631 invariato); ETH short dal 09/11 (ingresso 2.125, chiusura 1.470, trailing 2.020); nessuna uscita; registro reale vuoto; funding di dicembre 13/13 giorni da Coinalyze esatto; test 1442 OK; dal 2021 10k → 99.270 $, DD −21,1%, 14 trade, WR 93%. Telegram non inviato: routine ancora scritta per W2 con il token revocato.
- Resoconto settimanale 07/12: chiusura del 06/12 a 46.429 $ → W3.2 resta SHORT dal 16/11 (ingresso 65.286, +28,9% sul prezzo, trailing sceso a 60.631); ETH short dal 09/11 (ingresso 2.125, chiusura 1.432, trailing 2.020); nessuna uscita; registro reale vuoto; archivio Binance di novembre arrivato, dicembre da Coinalyze esatto; test 1035 OK; dal 2021 10k → 100.630 $, DD −21,1%, 14 trade, WR 93%. Telegram non inviato: routine settimanale ancora scritta per W2 con il token revocato.
- Resoconto settimanale 30/11: chiusura del 29/11 a 60.013 $ → W3.2 resta SHORT dal 16/11 (ingresso 65.286, +8% sul prezzo, esposizione 0,972, trailing 75.764, EMA21 72.977, flusso −0,32σ in risalita, regime short); nessuna uscita; registro reale vuoto; guardia DD −1,35%, nessun allarme; dal 2021 10k → 84.710 $, DD −21,1%, 14 trade, WR 93%.
- Resoconto settimanale 23/11: chiusura del 22/11 a 61.271 $ → W3.2 resta SHORT dal 16/11 (ingresso 65.286, esposizione 0,972, trailing 75.764, EMA21 74.273, flusso −1,53σ, regime short); nessuna uscita; registro reale vuoto; guardia DD −3,2%, nessun allarme; registro provvisori: prima riga 22/11 (funding OKX provvisorio); dal 2021 10k → 83.129 $, DD −21,1%, 14 trade, WR 93%.
- Resoconto settimanale 16/11: chiusura del 15/11 a 65.351 $ → SEGNALE SHORT W3 (regime short, flusso −0,93σ, EMA21 75.574): ingresso lunedì 16/11 all'apertura, esposizione 0,97, stop 82.163 $ (+25,7%), perdita allo stop ~12.600 $ su 50.000; registro dei trade reali vuoto; dal 2021 invariato 10k → 78.474 $, DD −21,1%, 13 trade, WR 92%.

## Errori operativi da non ripetere (aggiornata 04/12/2026)
- Revisione completa del 13/11 (5 revisori + verifica incrociata, stato/STATO-revisione.md): W3 corretta e riprodotta da zero; trovati e
  corretti avvisi falsi ("stop toccato" dopo un'uscita EMA), variabili con virgola/punto delle migliaia che bloccavano il giro o
  davano 50 $ invece di 50.000 $, giro 00:30 mai partito (ora avviato ogni ora dalla catena liqsnap), perdita silenziosa di dati
  nei rebase "-X theirs" su file binari, stato degli avvisi perso se il push fallisce.
- Protezioni permanenti (22/11): a ogni giro orario girano i controlli di coerenza (radar/coherence.py: giorni mancanti nelle
  fonti di W3.1, trade dello storico riscritti dopo l'arrivo dei dati definitivi, decisione domenicale cambiata nel registro
  provvisori/definitivi) e le soglie d'allarme (radar/guard.py); avvisano su Telegram una volta per evento e non cambiano mai
  dati, segnali o posizione. Un controllo che scrive solo nel log di GitHub non è una protezione: ogni nuovo controllo deve
  avvisare. Testi con numeri della strategia (pagina "Come funziona", promemoria del lunedì) vanno letti dal report o riallineati
  a ogni cambio di strategia: la sezione "Limiti" mostrava ancora 78.000 $ e DD −21% (W3 al 25%) tre giorni dopo W3.1.
- Preregistrazione: committare PREREG.md da solo, prima di eseguire qualsiasi script (l'ordine deve essere provabile con git). Il codice dei segnali va committato con il PREREG o prima (lezione 132).
  Lo stesso vale per le «Deviazioni»: committarle PRIMA di lanciare gli script che producono i risultati (06/12: deviazioni
  committate un minuto dopo i primi risultati, ordine non dimostrabile; research/delta_volume/RISULTATI.md).
- Prima di pubblicare una correzione: test che fallisce prima e passa dopo, suite completa verde, render a 400/1280, deploy e
  verifica online. I test vanno scritti con unittest (pytest non è installato: test in stile pytest non girano mai).
- Versioni delle librerie: fissarle a quelle realmente installate nei runner (log "Successfully installed"), non a quelle locali.
- Mai pubblicare file che un agente sta ancora modificando; mai committare un modulo orario a metà.
- Dati provvisori (OKX prima dell'archivio Binance) e stime (mappe di liquidazione, anche Coinglass) vanno marcati come tali.
- Codice salvato ma non pubblicato: dopo ogni modifica alla dashboard avviare il deploy e verificare la pagina online (mai dire
  "fatto" prima di aver visto la versione pubblicata).
- Verifiche su dati vecchi: testare la pagina con il report pubblicato più recente, non con site/ locale.
- Grafici "imprecisi": controllare sempre a 400 px (telefono) e a 1280 px, con etichette che non si sovrappongano.
- Tab o sezioni che puntano a pagine non ancora pubblicate: mai pubblicare un menu senza la pagina (pagine in radar/pages/).
- Git con agenti al lavoro: niente stash/rebase sui file che un agente sta modificando; ogni agente ha file suoi, il commit lo fa
  la sessione principale dopo test e render.
- Prezzi e dati di contorno (lezione 136): mai una quotazione sola presa alla lettera; data e unità su ogni numero; un dato
  mancante si dichiara, non diventa zero; dopo una correzione del calcolo i risultati già salvati si ricalcolano.
- Pubblicare una parte del ramo di lavoro: copia nuova del ramo pubblicato (`git worktree add`) e cherry-pick, mai azzerare una
  copia esistente; un comando rifiutato dal controllo dei permessi non si aggira.
- Ricerche: tradurre le idee dell'utente in regole meccaniche testate su TUTTI i segnali (lezione 79), placebo e periodi separati;
  scrivere le soglie prima di guardare i risultati.
- Dati esterni: niente scraping di siti contro i loro termini (Coinglass, Hyperdash) né User-Agent falsi; usare le API pubbliche
  da cui quei siti prendono i dati. Chiedersi sempre da dove gira il codice (runner USA: Binance fapi e Bybit bloccati).
- Lavoro grande: dividerlo fra agenti in parallelo con compiti e file separati; la sessione principale coordina e verifica.
- Agenti per mansione (.claude/agents/): **radar-ui** (dashboard e pagine), **radar-dati** (fonti e raccoglitori), **radar-ricerca**
  (backtest in research/, mai nel tool), **radar-wallet** (Hyperliquid, sentinella, balene), **radar-verifica** (controllo della
  pagina pubblicata dopo ogni deploy). Giro tipo: ricerca/dati/ui in parallelo → test e render → commit della sessione principale
  → deploy → radar-verifica.

## Obiettivi e struttura dei giri (dal 30/10/2026)  · STORICO (era v2)
**Obiettivo (utente, 30/10/2026 sera) — sostituisce i precedenti**: strategia swing **con DCA** su BTC con
**win rate ≥ 70%** e **max drawdown giornaliero reale ≤ 15%** (mark-to-market, a 1x; la leva si sceglie dopo in base al DD),
massimizzando il rendimento dentro questi due vincoli. Base corretta oggi: WR 83,3%, DD giornaliero 1x −28,1%, +57%:
il vincolo da conquistare è il **drawdown**, non il win rate.
**Prima di tutto una base solida**: audit completo di motore, dati, feature e segnali (look-ahead, ordine degli eventi
nella giornata, riempimenti, commissioni/funding, date) con verifica su candele a 4h/1h. Nessuna promozione finché
l'audit non è chiuso; ogni errore trovato va corretto con un test di non regressione e i numeri aggiornati ovunque.
**Vincoli**: almeno 8 trade l'anno; perdita massima per trade a 1x ≤ 9%; nessun peggioramento nel 2026.
**Struttura**: 2 giri al giorno (07:17 mattino, 19:17 sera), ognuno con tre fasi: **pensiero** (piano e ipotesi),
**apprendimento** (lezioni dai giri e dai segnali reali), **test** (backtest e gate).

**Giro del mattino (07:17) · verifica e operatività** — breve:
dati e test, segnale della notte, ordini toccati, registro dei segnali reali contro il backtest, SOL su carta,
regione prevista del giorno, calendario macro della giornata; una sola idea "veloce" (parametro singolo) se c'è tempo.
**Giro della sera (19:17) · ricerca approfondita** — una famiglia di idee della roadmap, fino a 5–6 varianti, gate completo,
eventuale promozione.
**Domenica sera · revisione settimanale**: riepilogo della settimana, lezioni apprese, riordino della roadmap.
**Ogni giro impara**: aggiorna "Lezioni apprese" (nuova lezione, conferma o correzione con i numeri) prima di chiudere.
**Ogni giro** chiude il messaggio Telegram con 2–3 **idee proposte** per i giri successivi (cosa, perché, impatto atteso):
l'utente sceglie in chat; senza risposta si segue la roadmap.

**Roadmap della ricerca** (ordine per impatto atteso):
1. Gestione del 40% lasciato correre (fonte principale del guadagno): trailing alternativi (chandelier, SMA20, minimo a N giorni),
   durata massima 30/45/60 giorni, uscita parziale sulla zona di vendita prevista.
2. Drawdown di portafoglio: size ridotta dopo uno stop o con capitale sotto il massimo, pausa dopo stop consecutivi.
3. Filtro di "distribuzione": long bloccati quando score negativo e retail long affollato anche con trend rialzista.
4. Ingressi più precisi con candele a 4 ore dentro la regione prevista (anche per avere più trade e un campione più grande).
5. Liquidazioni reali (quando `data/liquidations.csv` avrà almeno 2–3 mesi).

## Lezioni apprese (aggiornare a ogni giro: è la memoria del ciclo)
1. Più tranche riempite nei trade che poi vanno in stop = perdite più grandi: avvicinare i limit DCA peggiora il drawdown (it. 1).
2. Lo stop a pareggio dopo il TP1 protegge più di quanto costa: toglierlo o allargarlo alza il win rate pulito ma fa crollare l'aspettativa (it. 3).
3. Un miglioramento che dipende da 1–2 trade non è un miglioramento: controllare sempre la concentrazione e variare anche i nuovi parametri (it. 3).
4. Uno stop più largo va sempre abbinato a una size più piccola, altrimenti aumenta la perdita reale sul capitale (it. 3).
5. Il vantaggio di un asset va verificato anno per anno: risultati aggregati possono nascondere un edge concentrato in un periodo (SOL 2022–23, it. 2).
7b. Un vantaggio dell'indicatore sul mercato non diventa vantaggio sui trade: la strategia compra apposta nelle condizioni "brutte" (ADX con DI− dominante: 17 trade, 100% vincenti). Giudicare gli indicatori sui trade, non sul mercato (it. 5).
8. Il drawdown reale (giornaliero) è più ampio di quello trade per trade: 1x −22,4 vs −16,4, 2x −40,6 vs −31,4. Ogni decisione sul rischio va presa sul giornaliero (it. 6).
9. I trade "quasi pareggio" e "piccole vincite" vanno tenuti: toglierli peggiora il MAR in tutti i controfattuali (anche con l'oracolo); non si prevedono al segnale; occupando la posizione bloccano segnali di "secondo ordine" con aspettativa −1,37% (26% perdite) (it. 6).
10. Il trailing a 3 ATR del runner è già vicino all'ottimo: le alternative muovono il DD di ≤ 3 punti e quando sembrano migliori spostano la sequenza dei trade (it. 6).
11. Leva per setup e regole sul capitale (size dopo stop, size sul drawdown, anti-martingala) non creano vantaggio: spostano la leva effettiva o dipendono dai 2 stop di dic 2024–gen 2025. La pausa di 21–45 giorni dopo uno stop raggiunge il traguardo 2x su carta (+616%, DD −17,9) ma salta un solo trade: non dimostrabile con 3 stop (it. 7).
12. Con 47 trade in sequenza ogni modifica che cambia le date di uscita produce risultati "a gradino": per giudicare servono più stop (ETH/SOL come banco di prova, candele a 4 ore) (it. 6–7).
14. Dopo uno stop i segnali dello stesso setup NON sono peggiori (489 segnali, 27 stop reali su BTC/ETH/SOL, eccesso +1,3/+5,4, p 0,71–0,96): pause e reazioni agli stop sono smentite; corregge la lezione 11 (it. 8).
15. La perdita per stop si riduce solo uscendo prima sui trade a DCA completa (TP1 di salvataggio 0,4–0,7 ATR, misurato sul motore vecchio): pesi, profondità, tetti e stop a scaglioni colpiscono i vincenti (it. 8).
13. Prima di ottimizzare, verificare la misura: il backtest giornaliero gonfiava i risultati (TP calcolato dopo i fill dello stesso giorno). Ogni nuova regola di esecuzione va controllata su candele a 4 ore (it. 8).
6. Il guadagno vero arriva dal 40% lasciato correre (uscite a tempo +12%, trailing +8,9%): proteggerlo prima di ottimizzare altro.
7. Il sizing a rischio fisso non crea vantaggio da solo; con soli 3 stop in 47 trade ogni confronto stop largo + sizing dipende da 2–3 trade: giudicarlo a parità di perdita massima per stop, non di drawdown (it. 4).

## Osservazione SOL (dal 30/10/2026, decisione dell'utente)
SOL viene seguito a ogni giro con `python -m radar.observe SOLUSDT` (stessa strategia e parametri di BTC,
dati in `data/SOLUSDT/`, trade solo su carta). Non entra nel tool operativo: niente alert di trading, niente dashboard.
Lo stato è riportato nel messaggio Telegram di ogni giro. Rivalutazione dopo 10 trade chiusi fuori campione o 6 mesi
(criteri: aspettativa > +1%, drawdown del portafoglio non peggiore di BTC da solo, nessun trade < −12%).

## Valutazione ETH e SOL (completata 30/10/2026, iterazione 2)
**Raccomandazione: ETH non aggiungere; SOL solo osservazione; BTC unico operativo.**

Futures 1x, parametri di default (trade / WR / WR>1% / WR pulito / exp % / rend % / maxDD %):

| Periodo | BTC | ETH | SOL |
|---|---|---|---|
| Train 22-23 | 20/90,0/60,0/25,0/+2,01/+46,9/−4,4 | 22/68,2/59,1/22,7/−0,78/−21,5/−45,5 | 20/95,0/95,0/45,0/+7,57/+293,8/−15,2 |
| Test 24-25 | 19/84,2/73,7/42,1/+1,92/+40,2/−16,4 | 23/78,3/73,9/26,1/−0,03/−8,7/−35,1 | 24/75,0/70,8/33,3/+0,54/+2,2/−25,1 |
| Holdout 2026 | 8/100/100/37,5/+2,85/+24,6/0 | 7/85,7/85,7/57,1/+3,77/+28,4/−5,8 | 12/91,7/91,7/25,0/+1,50/+17,7/−10,9 |
| Full | 47/89,4/72,3/34,0/+2,12/+156,7/−16,4 | 52/75,0/69,2/28,8/+0,17/−8,0/−60,5 | 56/85,7/83,9/35,7/+3,26/+373,9/−31,1 |

PnL per anno (% capitale, 2022→2026):

| Asset | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| BTC | +14,9 | +25,3 | +25,3 | +11,1 | +22,8 |
| ETH | −14,4 | −2,7 | +2,2 | −2,8 | +26,4 |
| SOL | +89,6 | +61,9 | +27,7 | −14,8 | +18,0 |

Zone previste (`radar/zones.py`):

| | BTC | ETH | SOL |
|---|---|---|---|
| Tocco zona acquisto | 64,9% | 66,1% | 65,9% |
| Sotto la zona | 38,7% | 39,2% | 37,5% |
| Tocco zona vendita | 64,1% | 62,3% | 62,6% |

Portafoglio (rend / maxDD %):

| Mix | Full 1x | Test 24-25 |
|---|---|---|
| Solo BTC | +156,7 / −16,4 | +40,2 / −16,4 |
| 50/25/25 | +154,4 / −17,9 | +21,4 / −17,9 |
| 34/33/33 | +149,4 / −19,3 | +15,1 / −19,3 |
| 70/30 BTC/SOL | +229,5 / −16,1 | +31,1 / −16,1 |

Correlazione pnl mensile dei trade BTC–ETH 0,31, BTC–SOL 0,07. Approssimazione: trade ordinati per data di uscita, niente mark-to-market delle posizioni simultanee.

Rischi:

| | BTC | ETH | SOL |
|---|---|---|---|
| ATR medio dal 2022 | 3,8% | 5,2% | 7,4% |
| Giorni < −20% dal 2020 | 1 | 2 | 7 |
| Funding max \|giornaliero\| | 0,25% | 0,53% | 17,2% |
| Peggior trade 1x | −9,0% | −16,8% | −21,9% |

Piano osservazione SOL: parametrizzare `radar/data.py` per simbolo (cache `data/<SYMBOL>/`, instId OKX dal simbolo), segnali SOL in carta su dashboard/Telegram con size ~0,5x, rivalutare dopo 10 trade fuori campione o 6 mesi (criteri: exp > +1%, DD portafoglio non peggiore di BTC solo, nessun trade < −12%). Il sizing a rischio fisso (priorità "budget per operazione") potrebbe rendere SOL integrabile.

Script e dati della valutazione nella scratchpad di sessione (fetch.py, evalx.py, eval_eth_sol.json).

## Priorità dell'utente (30/10/2026, dopo l'iterazione 1) — affrontare per prime
1. **Stop calcolato**: stop non fisso a 3 ATR dal primo ingresso ma derivato da struttura/volatilità (es. sotto il bordo profondo della zona prevista − k·ATR, minimo a 20 giorni, stop sul prezzo medio dopo ogni tranche, stop a scaglioni). Misurare perdita media e massima per trade.
2. **Drawdown calcolato e limitato**: regole di rischio a livello di portafoglio, es. riduzione della size dopo una perdita o quando l'equity è sotto il massimo di X%, stop di sistema temporaneo dopo N stop consecutivi. Obiettivo: max drawdown a 1x sotto il 12% senza perdere più del 10% di rendimento.
3. **Budget per operazione**: sizing a rischio fisso (es. 1–2% del capitale perso se scatta lo stop, con size = rischio / distanza dello stop, leva massima 3x), sizing per setup in base alla sua storia, confronto con l'allocazione fissa attuale (100% del capitale × pesi DCA). Esito it. 4: con rischio 1–2% la leva media sarebbe 0,1–0,2x (rendimento quasi nullo); il budget sensato per questo sistema è intorno al 7–8% di perdita massima per stop sul capitale allocato a 1x.
4. **Win rate pulito**: riportare sempre, accanto al win rate standard, `win_rate_clean` (solo trade chiusi da target, trailing o tempo in profitto; stop e pareggi esclusi dalle vincite) e `win_rate_1pct` (trade sopra +1%). Un candidato non deve peggiorarli in modo sensibile.

## Backlog prioritario (richiesto dall'utente, 30/10/2026)
Studiare a fondo la gestione a scaglioni, una variante per iterazione:
1. **DCA in entrata**: numero di tranche (2–5), pesi (piramide crescente/decrescente/uguale), distanza tra le tranche in ATR, validità dei limit, ingresso condizionato (tranche solo se il setup resta attivo).
2. **TP in DCA**: numero di target, distanze in ATR o in % del rischio (R multipli), pesi, target su livelli di struttura (massimi a 20g), trailing sul residuo (ATR, chandelier, SMA20).
3. **Stop loss in DCA**: uscita a scaglioni invece di uno stop unico (es. 1/3 a −2 ATR, 1/3 a −2,5, 1/3 a −3), stop per singola tranche, stop temporale parziale, stop che segue il prezzo medio dopo ogni tranche.
4. **Regione prevista** (`radar/zones.py`): posizionare le tranche DCA dentro la zona di acquisto invece che a distanze fisse in ATR; target dentro la zona di vendita.
Ogni variante va confrontata con il gate standard (`radar/research.py`) e riportata qui con i numeri del test.

## Baseline v2 (30/10/2026)
47 trade futures da mar 2022, win rate 89,4%, +157% a 1x, max DD −16,4%. Test 2024–26: 27 trade, 88,9%, aspettativa +2,19%.

## Iterazioni
- **2026-10-30 10:40 UTC · Iterazione 1 · SCARTATO** — Idea: tranche DCA 2 e 3 ai bordi della zona prevista (`radar/zones.py`: buy_hi/buy_lo long, sell_lo/sell_hi short) invece di −0,75/−1,5 ATR fissi, stop invariato. Test 2024–25: aspettativa +1,92% → +1,50%, rendimento +40,2% → +24,8%, max DD −16,4% → −25,4% (train exp +2,01 → +1,94; holdout 2026 +2,85 → +3,16; full 1x +156,7% → +130,3%, 2x +498,9% → +372,1%). Motivo: aspettativa test e drawdown peggiori — la zona è più vicina (0,66/1,33 ATR) e riempie più tranche nei trade stoppati (stop pieno −10,8% a mar 2025). Prossime: tranche più profonde (buy_lo e buy_lo − 0,5 ATR) o peso ridotto nella zona, combinare con stop sul prezzo medio (backlog 3).
- **2026-10-30 11:40 UTC · Iterazione 2 · RAPPORTO** — Valutazione ETH/SOL con parametri invariati: ETH non aggiungere (full −8%, DD −60%, exp test −0,03%), SOL solo osservazione (full +374% ma edge concentrato nel 2022–23, test exp +0,54%, 2025 negativo, peggior trade −21,9%); nessun mix batte BTC da solo nel test. Dettagli nella sezione Valutazione ETH e SOL.
- **2026-10-30 13:05 UTC · Iterazione 3 · NON PROMOSSO (gate superato ma fragile)** — Stop calcolato. (a) stop sul prezzo medio avg − k·ATR: test exp 0,67–1,42 vs 1,92, scartato; (c) pareggio con margine 0,5/1 ATR o solo dopo TP2: test exp 0,85–1,16, DD −25/−28%, scartato (il pareggio dopo TP1 protegge più di quanto costa; WR pulito sale a 61% ma l'aspettativa crolla); (b) stop di struttura sotto il minimo a 20g − 0,5 ATR, limitato 3–5 ATR: test exp 1,92 → 2,95, full +156,7% → +194,9%, DD −16,4 → −7,7, gate formalmente superato. Non promosso: identico a uno stop fisso a 5 ATR, il guadagno dipende da un solo trade (17/12/2024 da −8,96% a −0,52%, che fa sparire anche lo stop del 06/01/2025), risultato a gradino (3,5 ATR peggiora, ≥4,5 migliora) e perdita potenziale per stop +67%. Gate rafforzato con il controllo di concentrazione. Prossimo: stop 3–5 ATR insieme al sizing a rischio fisso (size = rischio / distanza stop, leva max 3x), così uno stop più largo non aumenta la perdita in % del capitale.
- **2026-10-30 14:05 UTC · Iterazione 4 · NON PROMOSSO** — Stop più largo + budget a rischio fisso (size = rischio % / distanza stop dal medio a DCA completa, leva max 3x). Con rischio 1–2% la leva media è 0,1–0,2x e il rendimento full scende a +12/+24%: per rendimenti paragonabili serve rischio 8–15% per trade. Sizing a rischio fisso con stop 3 ATR a leva media 1x: +161,8% DD −17,8 (base +156,7% DD −16,4), nessun vantaggio. Migliore: stop 4,5 ATR + rischio 15,4% (leva media 1x, max 1,78x): full +205,7% DD −11,6 (obiettivo DD<12% raggiunto), test exp 3,18 vs 1,92, holdout 3,71 vs 2,85, ma train exp 1,56 < soglia 1,61 → gate NO; guadagno quasi tutto da 3 trade (17/12/2024, 06/01/2025, 22/07/2026), perdita per stop −11,6% vs −9,0% max base. Prossimo: priorità 2, drawdown di portafoglio (size ridotta dopo uno stop o con equity sotto il massimo).
- **2026-10-30 15:25 UTC · Iterazione 5 · RAPPORTO** — Studio indicatori tecnici (SMA, EMA, MACD, RSI, volume, proxy liquidazioni, Fibonacci, ADX, Bollinger, stocastico, Donchian, funding/basis, F&G): nessun miglioramento, nessun incrocio significativo oltre il caso; unico segnale stabile il flusso perp già usato. Due setup testati, gate NO. Prossimo: drawdown di portafoglio.
- **2026-10-30 16:30 UTC · Giro 6 (RICERCA, fase 1) · PROMOSSO solo misura** — A) R1 drawdown giornaliero mark-to-market integrato in backtest (`mtm`), scorecard (`dd_daily`) e gate (criterio drawdown sul giornaliero), 6 test nuovi; metriche strategia invariate. R4 runner: 13 varianti, migliore chandelier 22g×3 ATR (2x +627%, DD giorn. −37,2) gate NO (ricampionamento 56%, concentrato, SOL 3,26→2,01). B) R2 trade piccoli/pareggi: da mantenere (controfattuali tutti peggiori, non prevedibili, bloccano segnali con aspettativa −1,37%); tp_cap 8% gate NO (a gradino, SOL 0,03).
- **2026-10-30 16:30 UTC · Giro 7 (RICERCA, fase 3) · NON PROMOSSO** — C) R6 leva per setup, 8 schemi: migliore S1 MAR 2x 15,9→19,3 gate NO (ricampionamento 56%, holdout peggiore, concentrato); schemi fuori campione peggiorano (DD 2x −38%). D) R7 drawdown di portafoglio: pausa 21–45 giorni dopo stop 2x +616% DD −17,9 ma salta 1 solo trade (gate NO: 60%, concentrato); size dopo stop, size sul drawdown e anti-martingala non creano vantaggio.
  Idee proposte: 1) ridurre la perdita del singolo stop (R8: DCA 25/35/40, tetto di perdita per trade); 2) pausa per setup/direzione dopo uno stop validata su ETH e SOL (più stop); 3) campione più grande con candele a 4 ore (R3) per uscire dai risultati "a gradino"; 4) TP1 in % più vicino per i trade ad ATR alto con soglia continua.
- **2026-10-30 17:30 UTC · Giro 8 (RICERCA, 3 agenti) · CORREZIONE DEL BACKTEST + NON PROMOSSO** — G) dati 4h costruiti (2021–2026) e scoperto l'errore TP-dopo-fill: corretto in radar/backtest.py, nuova base 48 trade, +57% 1x, DD giorn. −28,1% (vedi CORREZIONE in alto); esecuzione 4h ~+50%; valutazione per singolo segnale (150 giornalieri, 282 a 4h, 24–45 stop) proposta come banco di prova. E) riduzione della perdita per stop: pesi/profondità/tetti/stop a scaglioni no; TP1 di salvataggio 0,6 ATR il migliore (motore vecchio: 2x +620% DD −21,4) ma concentrato → da rifare sulla base corretta. F) pausa per setup dopo uno stop smentita su 3 asset.
  Idee proposte: 1) motore a 4h come riferimento + banco di prova per singolo segnale nel gate; 2) TP1 di salvataggio sulla base corretta, validato sui 24–45 stop; 3) filtro di contesto all'ingresso (stop vs vincite sui 489 segnali di 3 asset); 4) brk e capit sono gli unici setup con aspettativa per segnale nettamente positiva: verificare filtro/size su flow e fundneg.

