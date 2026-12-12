# ALC Ultimate — resoconto della conversazione e codice completo

Data: 11 dicembre 2026 · Indicatore: **ALC Ultimate — Adaptive Liquidation Clusters (v2.9 light)** per TradingView (Pine Script v6)

> **Per chi riprende il lavoro (anche un altro Claude):** parti dalle sezioni 2 e 3, poi usa la cronologia e il codice come riferimento.
>
> Questo file è un resoconto fedele e completo della conversazione, in ordine cronologico: richieste, analisi, decisioni, numeri e versioni prodotte. Non è la trascrizione parola per parola dei messaggi. In fondo trovi il codice completo dell'indicatore e dello script di verifica.

## Indice
1. In sintesi: cosa fa l'indicatore
2. Prossime mosse (piano di lavoro per chi continua)
3. Brief per chi continua il lavoro
4. Cronologia della conversazione
5. Regole ricostruite dagli screenshot dello streamer
6. Versioni dell'indicatore
7. Verifiche fatte e risultati
8. File e comandi
9. Codice completo dell'indicatore (Pine Script v6)
10. Appendice: codice completo di verifica_alc.py

---

## 1. In sintesi: cosa fa l'indicatore

**Sì, lavora sulle liquidazioni, ma le stima: non le legge.** TradingView non fornisce le liquidazioni reali né le posizioni aperte. L'indicatore quindi:

1. individua le candele dove probabilmente sono state aperte posizioni a leva (volume anomalo o, se disponibile, aumento dell'open interest; massimi e minimi swing);
2. calcola dove quelle posizioni verrebbero liquidate con la formula ufficiale Bybit (margine isolato, MMR 0,5%): long = entry × (1 − 1/leva) ÷ (1 − MMR), short = entry × (1 + 1/leva) ÷ (1 + MMR), per 25x, 50x e 100x;
3. disegna quei prezzi come fasce, le raggruppa in cluster, segna gli sweep (prezzo che liquida un livello) e misura se dopo il prezzo rimbalza (BOUNCE) o continua (CASCADE);
4. dalla v2.4 stima una direzione (Bias), con auto-apprendimento sul grafico (v2.5), e dalla v2.7 disegna un percorso predittivo tratteggiato con cono di incertezza, verificando da solo quante volte il percorso si avvera rispetto allo scenario opposto.

Sull'unica misura su dati reali disponibile (BTCUSDT **spot** Binance 4h) il modello ha indovinato la direzione nel **46,9% di 1.303 previsioni**, compatibile con il caso (circa 109 previsioni indipendenti, intervallo 37,5–56,3%). Ad oggi è quindi uno strumento di **scenario**, non una previsione dimostrata.

## 2. Prossime mosse (piano di lavoro per chi continua)

Sei mosse, in quest'ordine. Le prime tre producono i dati che servono a decidere le altre: non modificare le regole di previsione (mosse 4–6) prima di avere i risultati del backtest su dati reali (mossa 3).

### Mossa 1 — Usare il perpetual (BYBIT:BTCUSDT.P), non lo spot

- **Perché:** le liquidazioni esistono solo sui contratti a leva. Finora l'utente ha usato BINANCE:BTCUSDT **spot** (in alto c'era anche "Indicative data"), quindi il pannello mostra **PROXY**: livelli stimati dal volume. Sul perpetual il pannello passa a **OI** (open interest reale). Costa zero.
- **Passi:**
  1. Su TradingView aprire **BYBIT:BTCUSDT.P** a **5m**, come nello screenshot dello streamer.
  2. Controllare la riga *Data / Regime*: deve dire **OI**.
  3. Se dice PROXY, cercare nella ricerca simboli di TradingView la serie di open interest del contratto e scriverla in *Custom OI symbol* (gruppo *Anchor engine*). Il codice prova da solo `EXCHANGE:SIMBOLO_OI` (variabile `oiSym`); il formato esatto non è stato verificato, alcuni script pubblici usano `-OI`.
- **Fatto quando:** il pannello mostra OI su BYBIT:BTCUSDT.P 5m e lo screenshot è confrontabile con quelli dello streamer.

### Mossa 2 — Usare le liquidazioni vere

- **Perché:** l'anello più debole della catena è che le posizioni sono **stimate, non osservate**. Bybit pubblica gratis ogni liquidazione (WebSocket `allLiquidation.{SYMBOL}`), ma TradingView non può leggerla: va raccolta dal server dell'utente.
- **Passi:**
  1. Sul server: `pip install websockets` e `python3 verifica_alc.py live --report-min 30` (lasciarlo girare almeno 24–48 ore, per esempio con `nohup`).
  2. Il report misura il **lift**: quanta parte delle liquidazioni reali (in controvalore) cade dentro una fascia stimata, rispetto al tempo in cui il prezzo sta dentro una fascia. Lift ≈ 1 = le stime non contano; lift > 1,5 = le stime catturano liquidità vera.
  3. Salvare gli eventi in un database (oggi finiscono in `liquidazioni_reali.csv` e `candele.csv`) e usarli per calibrare: quali leve (25x/50x/100x) coincidono davvero con le liquidazioni → nuovi valori di `mult25`, `mult50`, `mult100`; MMR reale per asset (lo script lo legge da `/v5/market/risk-limit`).
  4. Verificare il significato del campo `S` di Bybit: lo script deduce il lato dal prezzo (prezzo di fallimento sotto il mercato = long liquidato) e stampa quanto concorda con `S`.
- **Fatto quando:** esiste un report di almeno 24 ore con il lift per lato e per leva, e i pesi per leva sono stati aggiornati di conseguenza (o confermati).

### Mossa 3 — Backtest su dati reali, asset per asset

- **Perché:** l'unica misura reale finora (BTCUSDT spot 4h) è compatibile con il caso: precisione 46,9% su 1.303 previsioni, circa 109 indipendenti, intervallo al 95% 37,5–56,3%. Serve sapere, per ogni asset, quali blocchi aggiungono qualcosa.
- **Passi:**
  1. Sul server: `python3 verifica_alc.py backtest --bars 30000` (circa 100 giorni a 5m) per BTC, poi per gli altri perpetual con `--symbol`. Confronta già Auto-learn contro pesi fissi, prima contro seconda metà, LONG contro SHORT, e il percorso contro lo scenario opposto.
  2. Aggiungere al backtest una **ablazione**: ripetere con un blocco alla volta spento (`w_magnet`, `w_flow`, `w_sweep` = 0; percorso senza "sweep prima") per vedere cosa conta davvero.
  3. Includere le commissioni (circa 0,055% per lato taker su Bybit) nell'aspettativa in R.
  4. Valutazione walk-forward: scegliere i parametri sulla prima metà, giudicarli solo sulla seconda.
- **Criteri per tenere un blocco:** aspettativa > 0 R in **entrambe** le metà; percorso − opposto ≥ 5 punti con almeno 100 scenari; precisione del modello ≥ 53% con almeno 100 previsioni indipendenti. Altrimenti il blocco resta come contesto visivo, non come segnale.
- **Fatto quando:** c'è una tabella per asset con il verdetto per ogni blocco (tenere / correggere / scartare).

### Mossa 4 — Calibrare velocità e cono del percorso, e scegliere il target per probabilità storica

- **Perché:** oggi velocità (0,35 ATR per candela), cono (0,5 ATR × √candele) e scelta del target (il cluster più pesante entro 15 ATR) sono scelte a mano. Un target lontano è "giusto" in teoria ma raggiunto di rado nei tempi.
- **Passi:**
  1. Dai backtest: per gli scenari arrivati al target, misurare candele impiegate / distanza in ATR → velocità mediana per asset e timeframe → nuovo default di `pathSpeed` (Pine) e `path_speed` (Python).
  2. Sostituire il cono √t con i quantili reali dei movimenti a t candele (10° e 90° percentile in ATR), calcolati sullo storico.
  3. Stimare la probabilità di raggiungere un cluster in funzione di distanza (ATR), peso, numero di livelli e lato; scegliere come target quello con il miglior valore atteso (probabilità × distanza), non il più pesante.
  4. Modificare in modo identico `pathScenario()` (Pine) e `Engine.path_scenario()` (Python), poi rifare il backtest.
- **Fatto quando:** il Path hit rate sulla seconda metà del backtest migliora rispetto alla versione attuale, e lo scenario opposto resta il termine di confronto.

### Mossa 5 — Dare più dati all'auto-apprendimento

- **Perché:** l'Auto-learn usa solo 3 ingressi (magnete, CVD stimato, esito dell'ultimo sweep). Con la stima del CVD dalla candela, il CVD è quasi un indicatore di momentum.
- **Ingressi da aggiungere:**
  - funding rate: in Python da Bybit `/v5/market/funding/history`; su TradingView va verificato se esiste come simbolo richiamabile;
  - variazione dell'open interest: esiste già come `dOI` / `oiRel`;
  - regime di volatilità: esiste già come `atrRank`;
  - distanza dal cluster più vicino sopra e sotto, in ATR.
- **Passi:**
  1. Prima in Python, nella regressione online di `Engine.step`, con gli ingressi standardizzati.
  2. Misurare la precisione **senza campioni sovrapposti**: una previsione ogni H candele.
  3. Se migliora sulla seconda metà dei dati, portare gli stessi ingressi in Pine (`lwM`, `lwF`, `lwS`, `lrnB` diventano un vettore di pesi), restando entro il limite di calcolo del piano gratuito.
- **Fatto quando:** la precisione fuori campione supera stabilmente il 53% su almeno 100 previsioni indipendenti, in entrambe le metà.

### Mossa 6 — Mettere d'accordo percorso e modello

- **Perché:** il percorso segue la liquidità (magnete), il modello segue i pesi appresi; possono indicare direzioni opposte. Nel test su dati simulati BTC aveva il modello al 61% di salita e il percorso in discesa. Lo script `forecast` già stampa CONCORDI / DISCORDI.
- **Regola proposta (da validare con la mossa 3):**
  1. Se il modello è validato sull'asset (criteri della mossa 3) ed è sopra soglia, la direzione del percorso è quella del modello; il cluster bersaglio si sceglie su quel lato.
  2. Altrimenti si usa il magnete.
  3. Se i due sono discordi, il percorso si disegna più sottile e trasparente, con l'etichetta "bassa fiducia", e non genera segnali né alert.
- **Passi:** stessa modifica in `pathScenario()` (Pine) e `Engine.path_scenario()` (Python), poi rifare il backtest e confrontare il Path hit rate prima e dopo.
- **Fatto quando:** nella seconda metà del backtest gli scenari concordi battono l'opposto più dei discordi; altrimenti la regola si scarta.

## 3. Brief per chi continua il lavoro

**Stato attuale.** Indicatore Pine v6 *ALC Ultimate — Adaptive Liquidation Clusters* **v2.9 light**. È la ricostruzione funzionale di un indicatore privato visto in uno streaming: l'originale non è pubblico, quindi il codice è scritto da zero. È affiancato da `verifica_alc.py`, motore Python **1:1** con il Pine, con le modalità `snapshot`, `live`, `backtest` e `forecast`. La v2.9 non è stata ancora provata dall'utente su TradingView; v2, v2.3 e v2.5 sì.

**Vincoli da rispettare.**
- **Piano gratuito TradingView:** errore "Script takes too long to calculate" se i cicli per candela sono pesanti. Regole pratiche: niente cicli su array grandi a ogni candela; massimo circa 100 iterazioni per candela; `calc_bars_count = 2000`; i calcoli costosi (`nearestTargets()`, `pathScenario()`) solo ogni N candele o sull'ultima.
- **Niente compilatore Pine qui:** si valida con il pacchetto npm `pinescript-v6-validator` (controlla sintassi e firme, non i tipi). La compilazione vera la fa l'utente, che manda screenshot ed errori.
- **Motore Python e Pine allineati:** ogni regola cambiata va cambiata in entrambi.
- **Test di onestà obbligatorio** dopo ogni modifica: su dati casuali (passeggiata aleatoria) la precisione deve restare circa 50%, l'aspettativa circa 0 R, e il percorso circa uguale allo scenario opposto. Se no, c'è un errore che "guarda nel futuro".
- **Rete:** dalla sessione cloud precedente Bybit rispondeva "CloudFront … block access from your country", e TradingView e la documentazione Bybit non erano leggibili. I dati reali si ottengono **dal server dell'utente** (Europa).
- **Asset:** il modello vale solo per perpetual crypto con leva. Indici crypto (BTC.D, TOTAL…), ETHBTC, azioni, indici, materie prime e tassi sono esclusi.

**Mappa del codice Pine (sezioni nell'ordine del file).**

| Parte | Cosa fa |
| --- | --- |
| Inputs, gruppi `G_*` | 81 impostazioni (parametri marcati (P) sostituiti dai preset) |
| `type Level / Swept / SweepEvent / Proj / PathRec` | Strutture dati |
| SERIES | ATR, regime, volume relativo, OI (`oiSym`, `drv`), pivot, HTF, CVD |
| `pushLevel()` / `addAnchor()` | Crea i livelli di liquidazione con la formula Bybit; tetto per leva (`maxPerTier`, `dropRule`) |
| 1) SWEEP DETECTION | Livelli toccati (scansione solo se `canHit`, limiti in `bnd`) |
| 2) SWEEP EVENTS | Eventi, ultimi 50, esiti BOUNCE / CASCADE (`horizon`, `bounceAtr`) |
| 3) NEW ANCHORS | Ancore da spike di volume/OI e pivot |
| `nearestTargets()` | Cluster significativi più vicini e più pesanti sopra e sotto |
| `invalidationFor()`, `pathScenario()` | Invalidazione; scenario del percorso (direzione, target, sweep, durata) |
| 5) BIAS & PROJECTION | Magnete (`magA`/`magB`), `flow`, `sweepC`, Auto-learn (`lwM`, `lwF`, `lwS`, `lrnB`, `pUp`), `score`, proiezioni `projs`, valutazione percorsi `paths` / `pathsOpen` |
| 4) RENDER (ultima candela) | Fasce, cluster, percorso con polilinee, pannello (27 righe), Sweep Log |
| PLOTS / ALERTS | Pallini degli sweep, segnali, etichetta grigia, alertcondition e alert() |

**Mappa di verifica_alc.py.** `Engine.step()` (port 1:1 di una candela del Pine), `nearest_targets()`, `path_scenario()`, `panel()`; comandi `cmd_snapshot`, `cmd_live` (liquidazioni reali e lift), `cmd_backtest` (`summarize_projs`, `summarize_paths`), `cmd_forecast` (48 ore, candele 1h, più asset, `path_price_at`).

**Chi è l'utente.** Italiano. Fa trading su BTC e crypto, usa TradingView gratuito su Mac/Chrome e ha server propri. Preferisce spiegazioni visive con i suoi screenshot. Vuole un percorso predittivo disegnato come la linea azzurra che aveva tracciato a mano: sweep della liquidità vicina, poi il cluster grande.

**Documenti online già fatti.** "ALC Ultimate — Guida al funzionamento" e "ALC Ultimate — Analisi dell'algoritmo di previsione" (Claude Docs dell'utente).

**Domande ancora aperte all'utente.**
1. Su quale server si esegue, e se le previsioni devono partire da sole ogni giorno.
2. Quali crypto seguire oltre a BTC, ETH, SOL, TRX, XRP, BNB, DOGE.
3. Se servono anche azioni o materie prime: per quelle va costruito un modello diverso.

## 4. Cronologia della conversazione

| # | Richiesta | Cosa è stato fatto |
| --- | --- | --- |
| 1 | Screenshot dello streamer con il pannello "ALC Ultimate" su BTCUSDT.P 5m (Bybit). Analisi, ricerca online, apprendere l'indicatore e la strategia, crearne uno identico per TradingView. | Ricerca: l'indicatore non è pubblico (badge CUSTOM). Ricostruzione da zero in Pine v6 (v1): livelli 10/25/50/100x, cluster, sweep, Sweep Log, Bounce Rate, CVD, regime, OI automatico, alert. Guida GUIDA_ALC_Ultimate.md. |
| 2 | Altri 3 screenshot: capire in modo preciso cosa sono i livelli e il riquadro, analisi punto per punto; ricostruire tutte le logiche; deve essere identico. | Regole dedotte dai numeri (sezione 4), tra cui la finestra degli ultimi 50 sweep. v2: fasce di 0,3 ATR, esiti PENDING/BOUNCE/CASCADE, Piv 5, cluster da 3 livelli, colori e testi come l'originale. |
| 3 | "Script takes too long to calculate" sul piano gratuito. | v2.1: calcolo sulle ultime 3.000 candele, niente buffer forzati, scansione dei livelli solo quando il prezzo può toccarli, contatori incrementali, CVD dalla candela. |
| 4 | Ho server: c'è un altro modo per far girare il Pine? | Il Pine gira solo su TradingView e non può ricevere dati dal server. Il server serve per una versione con liquidazioni reali e alert. |
| 5 | Le impostazioni funzionano davvero? Guida del funzionamento. | Controllo: tutte collegate alla logica. Creato il documento "ALC Ultimate — Guida al funzionamento" con diagramma, pannello riga per riga, impostazioni, alert, uso nel trading. |
| 6 | I dati si aggiornano da soli? Da dove arrivano? Controllo incrociato. | Dati da TradingView, ricalcolo a ogni tick. Formula confrontata con quella ufficiale Bybit: corretta in v2.2 (scarto 1–8 punti). Simbolo OI personalizzabile. Bybit blocca la regione della sessione cloud: creato verifica_alc.py (snapshot, live) da eseguire sul server. |
| 7 | Cosa devo fare? | Istruzioni passo passo: aggiornare il codice, screenshot, test sul server. |
| 8 | Indicatore caricato su TradingView (Binance spot 1h). | Funziona. v2.3: parametri nascosti dalla riga di stato. Consigliati perpetual e 5m. |
| 9 | Voglio capire il funzionamento (+ screenshot 4h). | Screenshot commentato con 16 punti numerati (guida_screenshot_commentato.png) e spiegazione in 4 passi. |
| 10 | Si può determinare la direzione con un'analisi predittiva e disegnarla? Vorrei che si autogenerasse, apprendimento da TradingView. | v2.4: Bias (magnete, CVD, esito sweep), proiezione con target e invalidazione, Bias Hit Rate. v2.5: Auto-learn (regressione logistica online sul grafico). Backtest nello script; test su dati casuali ≈ 50%, come deve. |
| 11 | Non vedo niente (Bias NEUTRAL −16). | v2.6: due scenari sempre disegnati con probabilità e storico delle ultime 10 proiezioni. |
| 12 | Vorrei un grafico predittivo, come la linea azzurra disegnata a mano (sweep giù a ~44.700, poi su verso 52–53.000). Carta bianca. | v2.7–2.8: percorso predittivo tratteggiato (sweep della liquidità opposta vicina, poi cluster più pesante sul lato del magnete), cono di incertezza, etichette SWEEP/TARGET, riga Path e Path hit rate contro scenario opposto. |
| 13 | Analizza a fondo l'algoritmo e i suoi blocchi; previsione a 2 giorni per ogni crypto o asset. | Documento "ALC Ultimate — Analisi dell'algoritmo di previsione". Modalità `forecast` nello script (candele 1h, 48 ore, più crypto, verdetto per asset). Asset non crypto esclusi: il modello delle liquidazioni non si applica. |
| 14 | Su altri asset dice troppo complicato per il piano free. | v2.9 light: scenari aperti in una lista separata (prima ne scorreva 150 a ogni candela), punteggio del percorso ogni 12 candele, 2.000 candele calcolate, ciclo del magnete più leggero. |
| 15 | Come migliorarlo? Prende le liquidazioni? Registra conversazione e script in .md. | Questo file. |

**Screenshot dello streamer (valori letti):**

| Momento | 10x/25x/50x/100x | Active | Long/Short | Nearest | Density | Imbalance | CVD | Bounce Rate | Data/Regime |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1° (prezzo 46.554) | 0/20/18/14 | 52 | 19/33 | 3,8 ATR | 3L/6.1W | ▲▲ BULLISH | SHORT | 44,9% (49) | PROXY/NORMAL |
| 2° (45.698, 11 dic 21:30) | 0/16/11/11 | 38 | 8/30 | 9,4 ATR | 3L/11.8W | ▲▲ BULLISH | SHORT | 45,7% (46) | PROXY/NORMAL |
| 3° (45.809,6, 19 s dopo) | 0/18/12/11 | 41 | 10/31 | 8,5 ATR | 3L/11.8W | ▲▲ BULLISH | SHORT | 46,8% (47) | PROXY/NORMAL |

Note dello streamer sul grafico: "Current position: Short 49730", "I would LONG 44,200" (circa la liquidazione 25x di long aperti a ~45.800).

## 5. Regole ricostruite dagli screenshot dello streamer

| Regola | Prova |
| --- | --- |
| Bounce Rate calcolato sugli ultimi **50** sweep | In tutti e tre gli screenshot eventi conclusi + PENDING = 50 (49+1, 46+4, 47+3); 22/49 = 44,9%, 21/46 = 45,7%, 22/47 = 46,8% |
| Esiti **PENDING → BOUNCE o CASCADE** | Sweep Log del 2° screenshot |
| **Count** = livelli liquidati nella candela | Valori 1, 2, 3, 4 in candele consecutive del crollo |
| Esito aggiornato in tempo reale | Tra 2° e 3° screenshot (19 s, stessa candela) un PENDING diventa BOUNCE |
| Massimo **20 livelli per leva**, **10x spenta** | 25x = 20/16/18, 10x sempre 0 |
| Livelli disegnati come **fasce di 0,3 ATR** ("Zones: ATRx0.3") | Spessore delle barre colorate e grigie |
| Livelli liquidati diventano **grigi** e si fermano alla candela dello sweep | Barre grigie del 3° screenshot |
| **Piv: 5** = pivot di 5 candele | Piè del pannello |
| Cluster = **almeno 3 fasce sovrapposte** | "3L" in tutti gli screenshot; il cluster a ~46.860 resta 3L/11.8W |
| Nearest Cluster colorato per distanza | 3,8 ATR bianco, 8,5–9,4 ATR verde |
| Etichetta grigia sulla scala = cluster più vicino **sotto** | 46.129,8 = 46.554 − 3,8 ATR |
| Ipotesi (regolabili) | Soglia BOUNCE 0,5 ATR, attesa 5 candele, pesi delle ancore |

## 6. Versioni dell'indicatore

| Versione | Novità |
| --- | --- |
| v1 | Ricostruzione iniziale: livelli per leva, cluster, sweep, Sweep Log, Bounce Rate, CVD, regime, OI automatico, alert |
| v2 | Allineata agli screenshot: fasce 0,3 ATR, PENDING/BOUNCE/CASCADE, finestra 50 eventi, Piv 5, cluster da 3, testi e colori |
| v2.1 | Ottimizzata per il piano gratuito |
| v2.2 | Formula di liquidazione ufficiale Bybit; simbolo OI personalizzato |
| v2.3 | Parametri nascosti dalla riga di stato |
| v2.4 | Bias, proiezione con target e invalidazione, Bias Hit Rate, alert |
| v2.5 | Auto-learn: regressione logistica online, precisione fuori campione, pesi appresi |
| v2.6 | Due scenari sempre disegnati con probabilità; storico delle ultime 10 proiezioni |
| v2.7 | Percorso predittivo tratteggiato con cono di incertezza |
| v2.8 | Percorso verificato automaticamente contro lo scenario opposto (Path hit rate) |
| v2.9 light | Alleggerita per il piano gratuito su ogni asset |

## 7. Verifiche fatte e risultati

| Verifica | Risultato |
| --- | --- |
| Compilazione su TradingView | v2, v2.3, v2.5 caricate dall'utente e funzionanti; v2.1 e v2.9 nate per l'errore di tempo di calcolo |
| Validatore Pine v6 (pinescript-v6-validator) | 0 errori su ogni versione (unico avviso: falso positivo sulla richiesta OI) |
| Controllo collegamento impostazioni | Tutte le 81 impostazioni lette dal codice |
| Formula di liquidazione | Confrontata con l'help center Bybit; corretta in v2.2 |
| Coerenza con gli screenshot | Ingressi ricalcolati dalle fasce cadono nel range della mattina (46.200–46.800) |
| Test di onestà su dati casuali (Python) | Precisione 50,3–51,0%; guadagno medio proiezioni −0,06…+0,05 R; percorso contro opposto entro ±2 punti: nessun "sbirciare nel futuro" |
| Dati reali | Bybit blocca la regione della sessione cloud: i test reali vanno fatti dal server dell'utente |
| Misura reale disponibile | BTCUSDT spot 4h: precisione 46,9% (1.303 previsioni, ~109 indipendenti), Bias Hit Rate 40,8% (20/49): nessun vantaggio dimostrato |

## 8. File e comandi

| File | Contenuto |
| --- | --- |
| ALC_Ultimate.pine / ALC_Ultimate.txt | Indicatore v2.9 (stesso contenuto, il .txt per aprirlo ovunque) |
| verifica_alc.py | Verifica con dati Bybit: snapshot, live, backtest, forecast |
| GUIDA_ALC_Ultimate.md | Prima guida in italiano |
| guida_screenshot_commentato.png | Il grafico dell'utente con 16 elementi numerati |
| Documenti online | "ALC Ultimate — Guida al funzionamento" e "ALC Ultimate — Analisi dell'algoritmo di previsione" |

Installazione: TradingView → Pine Editor → incolla il codice → Save → Add to chart (consigliato BYBIT:BTCUSDT.P a 5m). Se compare "Script takes too long", abbassa *Calculated bars* nelle impostazioni o spegni *Bias, projection and hit rate*.

Comandi sul server (Python 3.9+):

```bash
python3 verifica_alc.py snapshot
```

```bash
python3 verifica_alc.py backtest --bars 30000
```

```bash
python3 verifica_alc.py forecast --symbols BTCUSDT,ETHUSDT,SOLUSDT --hours 48
```

```bash
pip install websockets && python3 verifica_alc.py live --report-min 30
```

Fonti consultate: [Liquidation Levels (lost_sol_)](https://www.tradingview.com/script/zq54L34V-Liquidation-Levels/), [Liquidation Magnet (Quantum Algo)](https://www.tradingview.com/script/qpO6Pw6Y-Liquidation-Magnet-Quantum-Algo/), [Liquidation Volume Range Heatmap](https://www.tradingview.com/script/bf033xtG-Liquidation-Volume-Range-Heatmap/), [LuxAlgo: liquidation clusters](https://www.luxalgo.com/library/concept/liquidation-clusters/), [Quadcode](https://quadcode.com/blog/bitcoin-liquidation-heatmap-and-how-to-use-it-for-profitable-trading), [CoinGlass liqmap](https://coinglass.com/learn/how-to-use-liqmap-to-assist-trading-en), [formula di liquidazione Bybit](https://www.bybit.com/en/help-center/article/Liquidation-Price-Calculation-under-Isolated-Mode-Unified-Trading-Account), [Bybit allLiquidation](https://bybit-exchange.github.io/docs/v5/websocket/public/all-liquidation), [Bybit open interest](https://bybit-exchange.github.io/docs/v5/market/open-interest), [modello di esecuzione Pine](https://www.tradingview.com/pine-script-docs/language/execution-model).

Avvertenza: stime, non dati reali di liquidazione; nessuna regola è stata ancora dimostrata su dati reali. Non è un consiglio finanziario.

---

## 9. Codice completo dell'indicatore (Pine Script v6)

```pine
// This Pine Script® code is subject to the terms of the Mozilla Public License 2.0 at https://mozilla.org/MPL/2.0/
// ─────────────────────────────────────────────────────────────────────────────────────────────
//  ALC Ultimate — Adaptive Liquidation Clusters  (v2.9 — light)
//  Independent rebuild of the "ALC Ultimate" layout seen on stream (the original is a private
//  script, so none of its code is used here). Behaviour reverse-engineered from screenshots:
//   • 10x / 25x / 50x / 100x levels, max 20 active per tier, 10x off
//   • every level is a zone of 0.3 ATR ("Zones: ATRx0.3"); pivots of length 5 ("Piv: 5")
//   • swept levels turn grey and stop at the sweep bar; a dot marks the sweep
//   • Sweep Log results: PENDING → BOUNCE or CASCADE
//   • Bounce Rate = BOUNCE / (BOUNCE + CASCADE) over the LAST 50 sweep events
//     (in all three screenshots resolved + pending = 50)
//   • a cluster = ≥3 overlapping zones on the same side; "3L / 11.8W" = 3 levels, weight 11.8
//
//  Engine
//   1. Anchors: bars with a volume (or open-interest) spike and confirmed swing pivots are
//      treated as places where leveraged positions were opened. Anchor weight = relative
//      volume (or relative OI growth) of that bar.
//   2. Liquidation price per tier (linear USDT perp, isolated margin, Bybit/Binance form):
//         long  liq = entry × (1 − 1/L) / (1 − MMR)   short liq = entry × (1 + 1/L) / (1 + MMR)
//   3. A level is swept when price trades through it: it turns grey, a dot is printed in the
//      tier colour and a sweep event is logged (Count = levels swept on that bar).
//   4. An event becomes BOUNCE as soon as price reclaims the swept level by X ATR; if that has
//      not happened after N bars it becomes BOUNCE if price is back on the reclaim side of the
//      level, otherwise CASCADE (the liquidations kept cascading).
//
//  These are ESTIMATES. TradingView scripts cannot read exchange liquidation feeds or order
//  books; "PROXY" means the volume model is used, "OI" means EXCHANGE:SYMBOL_OI was found.
// ─────────────────────────────────────────────────────────────────────────────────────────────
//@version=6
indicator("ALC Ultimate — Adaptive Liquidation Clusters", shorttitle = "ALC Ultimate", overlay = true,
     max_lines_count = 500, max_boxes_count = 500, max_labels_count = 500, max_polylines_count = 10, calc_bars_count = 2000)

// ═════════════════════════════════════════ INPUTS ═════════════════════════════════════════
const string G_PRE = "Preset"
const string G_LEV = "Leverage tiers"
const string G_ANC = "Anchor engine"
const string G_CLU = "Zones & clusters"
const string G_SWP = "Sweeps & bounce statistics"
const string G_HTF = "Higher-timeframe levels"
const string G_CVD = "CVD bias"
const string G_VIS = "Visuals"
const string G_DSH = "Dashboard"
const string G_ALR = "Alerts"
const string G_BIA = "Bias & projection"

presetIn      = input.string("Custom", "Preset", options = ["Custom", "Scalp", "Intraday", "Swing"], group = G_PRE,
     tooltip = "Custom uses the values below. Scalp / Intraday / Swing override the settings marked with (P).", display = display.none)

on10          = input.bool(false, "10x",  inline = "t10",  group = G_LEV)
col10         = input.color(#26a69a, "",  inline = "t10",  group = G_LEV)
mult10        = input.float(1.0, "weight", minval = 0.0, step = 0.1, inline = "t10", group = G_LEV, display = display.none)
on25          = input.bool(true,  "25x",  inline = "t25",  group = G_LEV)
col25         = input.color(#3d8bfd, "",  inline = "t25",  group = G_LEV)
mult25        = input.float(1.0, "weight", minval = 0.0, step = 0.1, inline = "t25", group = G_LEV, display = display.none)
on50          = input.bool(true,  "50x",  inline = "t50",  group = G_LEV)
col50         = input.color(#f5a623, "",  inline = "t50",  group = G_LEV)
mult50        = input.float(1.0, "weight", minval = 0.0, step = 0.1, inline = "t50", group = G_LEV, display = display.none)
on100         = input.bool(true,  "100x", inline = "t100", group = G_LEV)
col100        = input.color(#ef5350, "",  inline = "t100", group = G_LEV)
mult100       = input.float(1.0, "weight", minval = 0.0, step = 0.1, inline = "t100", group = G_LEV, display = display.none)
mmrPct        = input.float(0.5, "Maintenance margin %", minval = 0.0, maxval = 5.0, step = 0.05, group = G_LEV,
     tooltip = "Maintenance margin rate used in the liquidation formula. 0.5% is the usual first tier on Bybit/Binance BTC perps.", display = display.none)

dataMode      = input.string("Auto", "Data source", options = ["Auto", "Open Interest", "Volume Proxy"], group = G_ANC,
     tooltip = "Auto/Open Interest: uses EXCHANGE:SYMBOL_OI when TradingView has it (crypto perps), otherwise falls back to the volume proxy.", display = display.none)
oiCustom      = input.string("", "Custom OI symbol (optional)", group = G_ANC,
     tooltip = "Leave empty to use EXCHANGE:SYMBOL_OI automatically. Otherwise type the open-interest ticker exactly as TradingView's symbol search shows it.", display = display.none)
anchorMode    = input.string("Spikes + Pivots", "Anchors", options = ["Spikes + Pivots", "Spikes", "Pivots"], group = G_ANC, display = display.none)
entrySrcIn    = input.string("HLC3", "Entry price of spike bars", options = ["HLC3", "Close", "OHLC4"], group = G_ANC, display = display.none)
volLen        = input.int(50, "Volume / OI average length", minval = 5, group = G_ANC, display = display.none)
spikeMultIn   = input.float(1.5, "Spike threshold ×avg (P)", minval = 0.5, step = 0.1, group = G_ANC, display = display.none)
pivIn         = input.int(5, "Pivot length — Piv (P)", minval = 2, maxval = 50, group = G_ANC, display = display.none)
pivBoost      = input.float(1.5, "Pivot weight boost", minval = 0.1, step = 0.1, group = G_ANC, display = display.none)
weightCap     = input.float(6.0, "Max weight per anchor", minval = 1.0, step = 0.5, group = G_ANC, display = display.none)
mergeAtr      = input.float(0.0, "Merge same-tier levels closer than (ATR), 0 = off", minval = 0.0, step = 0.05, group = G_ANC, display = display.none)
maxPerTier    = input.int(20, "Max active levels per tier", minval = 5, maxval = 100, group = G_ANC, display = display.none)
dropRule      = input.string("Oldest", "When a tier is full, drop", options = ["Oldest", "Weakest"], group = G_ANC, display = display.none)
maxAgeIn      = input.int(1500, "Level max age in bars, 0 = never (P)", minval = 0, group = G_ANC, display = display.none)
halfLife      = input.int(0, "Weight half-life in bars, 0 = off", minval = 0, group = G_ANC, display = display.none)

zoneAtrIn     = input.float(0.30, "Zone width (ATR) (P)", minval = 0.05, step = 0.05, group = G_CLU,
     tooltip = "Thickness of every level zone. Zones of the same side that overlap form a cluster.", display = display.none)
minClusterN   = input.int(3, "Cluster: min levels", minval = 1, group = G_CLU, display = display.none)
minClusterW   = input.float(0.0, "Cluster: min weight", minval = 0.0, step = 0.5, group = G_CLU, display = display.none)
outlineTop    = input.int(0, "Outline the N heaviest clusters, 0 = off", minval = 0, maxval = 10, group = G_CLU, display = display.none)
imbRangeAtr   = input.float(15.0, "Imbalance range (ATR)", minval = 1.0, step = 1.0, group = G_CLU, display = display.none)
atrLen        = input.int(14, "ATR length", minval = 1, group = G_CLU, display = display.none)
regimeLen     = input.int(300, "Regime lookback", minval = 50, group = G_CLU, display = display.none)

sweepBy       = input.string("Wick", "Level swept on", options = ["Wick", "Close", "Zone edge"], group = G_SWP, display = display.none)
bounceAtrIn   = input.float(0.50, "BOUNCE: reclaim by (ATR) (P)", minval = 0.05, step = 0.05, group = G_SWP, display = display.none)
horizonIn     = input.int(5, "Resolve after (bars) (P)", minval = 1, group = G_SWP,
     tooltip = "If no BOUNCE after this many bars: BOUNCE if price is back on the reclaim side of the level, else CASCADE.", display = display.none)
cascadeAtr    = input.float(0.0, "Early CASCADE beyond (ATR), 0 = off", minval = 0.0, step = 0.25, group = G_SWP, display = display.none)
mergeBars     = input.int(0, "Merge sweeps closer than (bars)", minval = 0, group = G_SWP, display = display.none)
minEventW     = input.float(0.0, "Min swept weight to log an event", minval = 0.0, step = 0.5, group = G_SWP, display = display.none)
statsEvents   = input.int(50, "Bounce Rate sample (last N events)", minval = 10, maxval = 200, group = G_SWP, display = display.none)

htfOn         = input.bool(false, "HTF levels", inline = "htf", group = G_HTF)
htfTf         = input.timeframe("240", "", inline = "htf", group = G_HTF, display = display.none)
htfMinRv      = input.float(1.2, "HTF min relative volume", minval = 0.0, step = 0.1, group = G_HTF, display = display.none)
htfMult       = input.float(2.0, "HTF weight multiplier", minval = 0.1, step = 0.1, group = G_HTF, display = display.none)

cvdMode       = input.string("Bar approximation", "Delta source", options = ["Bar approximation", "Intrabar"], group = G_CVD,
     tooltip = "Intrabar is more precise but downloads lower-timeframe data and is slower.", display = display.none)
ltfIn         = input.string("Auto", "Intrabar timeframe", options = ["Auto", "1", "3", "5", "15", "60"], group = G_CVD, display = display.none)
cvdLen        = input.int(50, "CVD lookback (bars)", minval = 5, group = G_CVD, display = display.none)
cvdThr        = input.float(5.0, "Neutral band ±% of volume", minval = 0.0, step = 0.5, group = G_CVD, display = display.none)

levelStyle    = input.string("Zones", "Level style", options = ["Zones", "Lines"], group = G_VIS, display = display.none)
showSwept     = input.bool(true, "Swept levels (grey)", inline = "v1", group = G_VIS)
showDots      = input.bool(true, "Sweep dots", inline = "v1", group = G_VIS)
showResult    = input.bool(false, "Bounce/Cascade marks", inline = "v1", group = G_VIS)
maxWidth      = input.int(4, "Max line width (Lines style)", minval = 1, maxval = 8, group = G_VIS, display = display.none)
extendBars    = input.int(0, "Extend levels right (bars)", minval = 0, maxval = 200, group = G_VIS, display = display.none)
drawDistPct   = input.float(12.0, "Draw only within ±% of price", minval = 0.5, step = 0.5, group = G_VIS, display = display.none)
maxSweptDraw  = input.int(80, "Swept levels kept on chart", minval = 0, maxval = 80, group = G_VIS, display = display.none)

showPanel     = input.bool(true, "Dashboard", inline = "d1", group = G_DSH)
panelPosIn    = input.string("Top Right", "", options = ["Top Right", "Top Center", "Top Left", "Middle Right", "Bottom Left", "Bottom Right"], inline = "d1", group = G_DSH, display = display.none)
showLog       = input.bool(true, "Sweep Log", inline = "d2", group = G_DSH)
logPosIn      = input.string("Bottom Right", "", options = ["Bottom Right", "Bottom Center", "Bottom Left", "Middle Right", "Top Right"], inline = "d2", group = G_DSH, display = display.none)
logRows       = input.int(6, "Log rows (max)", minval = 1, maxval = 15, group = G_DSH, display = display.none)
logBars       = input.int(50, "Log: only events of the last N bars", minval = 5, group = G_DSH, display = display.none)
txtSizeIn     = input.string("Tiny", "Text size", options = ["Tiny", "Small", "Normal"], group = G_DSH, display = display.none)

showBias      = input.bool(true, "Bias, projection and hit rate", group = G_BIA,
     tooltip = "Score from −100 to +100: liquidity magnet (where the liquidation clusters sit), CVD order flow and the last sweep outcome. Past the threshold it draws an arrow to the target cluster plus an invalidation line, and it keeps a record of how many projections reached the target.")
learnMode     = input.string("Auto-learn", "Bias engine", options = ["Auto-learn", "Fixed weights"], group = G_BIA,
     tooltip = "Auto-learn: every bar the indicator checks what price did over the next N bars and adjusts the weights of magnet, CVD and sweep outcome (online logistic regression trained on this chart). Fixed weights: uses the three weights below as they are.", display = display.none)
learnH        = input.int(12, "Auto-learn: horizon (bars)", minval = 2, maxval = 200, group = G_BIA, display = display.none)
learnRate     = input.float(0.05, "Auto-learn: learning rate", minval = 0.001, maxval = 1.0, step = 0.01, group = G_BIA, display = display.none)
learnMinMv    = input.float(0.25, "Auto-learn: ignore moves smaller than (ATR)", minval = 0.0, step = 0.05, group = G_BIA, display = display.none)
wMagnet       = input.float(0.50, "Weight: liquidity magnet", minval = 0.0, step = 0.05, group = G_BIA, display = display.none)
wFlow         = input.float(0.25, "Weight: CVD order flow", minval = 0.0, step = 0.05, group = G_BIA, display = display.none)
wSweep        = input.float(0.25, "Weight: last sweep outcome", minval = 0.0, step = 0.05, group = G_BIA, display = display.none)
biasThr       = input.int(20, "Signal threshold (score)", minval = 5, maxval = 90, group = G_BIA, display = display.none)
sweepDecay    = input.int(20, "Sweep outcome fades over (bars)", minval = 1, group = G_BIA, display = display.none)
minInvAtr     = input.float(0.5, "Min invalidation distance (ATR)", minval = 0.1, step = 0.1, group = G_BIA, display = display.none)
projBars      = input.int(30, "Projection drawn over (bars)", minval = 5, maxval = 300, group = G_BIA, display = display.none)
projMaxBars   = input.int(100, "Projection expires after (bars)", minval = 5, group = G_BIA, display = display.none)
showSignals   = input.bool(true, "Signal and outcome marks", group = G_BIA)
pastProj      = input.int(10, "Past projections drawn (0 = off)", minval = 0, maxval = 30, group = G_BIA, display = display.none)
showArrows    = input.bool(false, "Scenario arrows + invalidation line", group = G_BIA)

const string G_PTH = "Predictive path"
showPath      = input.bool(true, "Predictive path (dashed)", inline = "pth", group = G_PTH,
     tooltip = "Scenario drawn into the future: first the sweep of the nearby opposite liquidity (when order flow pushes that way), then the heaviest liquidity cluster on the magnet side. Recomputed on every bar. It is a scenario, not a certainty.")
pathColor     = input.color(#29b6f6, "", inline = "pth", group = G_PTH)
pathSpeed     = input.float(0.35, "Path speed (ATR per bar)", minval = 0.05, step = 0.05, group = G_PTH, display = display.none)
sweepMaxAtr   = input.float(4.0, "Sweep first if opposite cluster within (ATR)", minval = 0.0, step = 0.5, group = G_PTH, display = display.none)
showCone      = input.bool(true, "Uncertainty cone", group = G_PTH)
coneK         = input.float(0.5, "Cone width (ATR × √bars)", minval = 0.05, step = 0.05, group = G_PTH, display = display.none)
pathEvery     = input.int(12, "Score the path every (bars)", minval = 1, maxval = 100, group = G_PTH, display = display.none,
     tooltip = "Every N bars the current scenario is saved and later checked: did price reach the target within 1.5× the estimated time? The same check runs on the opposite scenario (same distance, other direction) as a baseline.")

nearAlertAtr  = input.float(1.0, "Alert when nearest cluster is within (ATR)", minval = 0.1, step = 0.1, group = G_ALR, display = display.none)
useAlertFn    = input.bool(true, "Send detailed alert() messages", group = G_ALR,
     tooltip = "Create one alert with condition 'Any alert() function call' to receive every event with prices and weights.")

// ═════════════════════════════════════ PRESET RESOLUTION ═════════════════════════════════════
string PRESET     = presetIn
float  spikeMult  = PRESET == "Scalp" ? 1.3  : PRESET == "Intraday" ? 1.5  : PRESET == "Swing" ? 2.0  : spikeMultIn
int    piv        = PRESET == "Scalp" ? 3    : PRESET == "Intraday" ? 5    : PRESET == "Swing" ? 10   : pivIn
int    maxAge     = PRESET == "Scalp" ? 600  : PRESET == "Intraday" ? 1500 : PRESET == "Swing" ? 4000 : maxAgeIn
float  zoneAtr    = PRESET == "Scalp" ? 0.25 : PRESET == "Intraday" ? 0.30 : PRESET == "Swing" ? 0.50 : zoneAtrIn
float  bounceAtr  = PRESET == "Scalp" ? 0.40 : PRESET == "Intraday" ? 0.50 : PRESET == "Swing" ? 0.75 : bounceAtrIn
int    horizon    = PRESET == "Scalp" ? 4    : PRESET == "Intraday" ? 5    : PRESET == "Swing" ? 8    : horizonIn
float  mmr        = mmrPct / 100.0

// ═════════════════════════════════════════ TYPES ═════════════════════════════════════════
type Level
    float price
    float weight
    int   tier      // 0 = 10x, 1 = 25x, 2 = 50x, 3 = 100x
    int   side      // 1 = long liquidation (sits below price), -1 = short liquidation (sits above)
    int   born      // bar where the zone starts
    int   chk       // bar where it was created (sweeps are checked after this bar)
    int   hits      // how many anchors were merged into it
    bool  htf

type Swept
    float price
    float weight
    int   tier
    int   side
    int   born
    int   died

type Proj
    int   dir       // 1 long, -1 short
    float entry
    float target
    float invalid
    int   born
    int   result    // 0 open, 1 target hit, 2 invalidated, 3 expired
    int   closed    // bar where it ended
    float exitPx    // price where it ended (target, invalidation or close at expiry)

type PathRec
    int   dir
    float target
    float mirror     // same distance, opposite direction (baseline)
    float sweep      // na when the scenario goes straight to the target
    int   born
    int   deadline
    bool  swept
    bool  tgtHit
    bool  mirHit
    bool  inOrder    // sweep happened before the target

type SweepEvent
    int   side      // 1 = longs liquidated (price swept down), -1 = shorts liquidated (price swept up)
    int   count
    float weight
    float pw        // Σ price × weight of swept levels
    float ref       // weighted price of swept levels
    float atr
    int   born
    int   last
    int   result    // 0 pending, 1 bounce, 2 cascade

// ═════════════════════════════════════════ HELPERS ═════════════════════════════════════════
tierOn(int t) =>
    t == 0 ? on10 : t == 1 ? on25 : t == 2 ? on50 : on100

tierLev(int t) =>
    t == 0 ? 10.0 : t == 1 ? 25.0 : t == 2 ? 50.0 : 100.0

tierMult(int t) =>
    t == 0 ? mult10 : t == 1 ? mult25 : t == 2 ? mult50 : mult100

tierCol(int t) =>
    t == 0 ? col10 : t == 1 ? col25 : t == 2 ? col50 : col100

tierName(int t) =>
    t == 0 ? "10x" : t == 1 ? "25x" : t == 2 ? "50x" : "100x"

posFrom(string s) =>
    switch s
        "Top Right"     => position.top_right
        "Top Center"    => position.top_center
        "Top Left"      => position.top_left
        "Middle Right"  => position.middle_right
        "Bottom Left"   => position.bottom_left
        "Bottom Center" => position.bottom_center
        => position.bottom_right

// ═════════════════════════════════════════ SERIES ═════════════════════════════════════════
bool autoLearn = learnMode == "Auto-learn"
float atrVal  = ta.atr(atrLen)
float atrRank = ta.percentrank(atrVal, regimeLen)
string regime = atrRank >= 95 ? "EXTREME" : atrRank >= 80 ? "HIGH" : atrRank <= 20 ? "LOW" : "NORMAL"
float zoneHalf = zoneAtr * atrVal / 2.0

bool inWindow = not na(atrVal)

// --- Volume proxy
float volAvg = ta.sma(nz(volume), volLen)
float relVol = volAvg > 0 ? nz(volume) / volAvg : 1.0

// --- Open interest (EXCHANGE:SYMBOL_OI). Returns na when TradingView has no OI series.
string oiSym  = dataMode == "Volume Proxy" ? syminfo.tickerid : oiCustom != "" ? oiCustom : syminfo.prefix + ":" + syminfo.ticker + "_OI"
float  oiReq  = request.security(oiSym, timeframe.period, close, ignore_invalid_symbol = true)
float  oiRaw  = dataMode == "Volume Proxy" ? na : oiReq
float  dOI    = oiRaw - oiRaw[1]
float  dOIavg = ta.sma(math.abs(nz(dOI)), volLen)
float  oiRel  = dOIavg > 0 ? math.max(nz(dOI), 0.0) / dOIavg : 0.0
bool   useOI  = not na(oiRaw) and not na(oiRaw[1])
float  drv    = useOI ? oiRel : relVol          // driver used for anchors and weights

// --- Candle location value: −1 (close at low) … +1 (close at high). Skews long/short share.
float clv       = high > low ? ((close - low) - (high - close)) / (high - low) : 0.0
float longShare = 0.5 + 0.3 * clv               // 0.2 … 0.8 of the weight goes to long liquidations

float entrySrc = entrySrcIn == "Close" ? close : entrySrcIn == "OHLC4" ? ohlc4 : hlc3

// --- Pivots (confirmed `piv` bars later)
float ph      = ta.pivothigh(high, piv, piv)
float pl      = ta.pivotlow(low, piv, piv)
float hiAfter = ta.highest(high, piv)
float loAfter = ta.lowest(low, piv)
float drvPiv  = drv[piv]

int chartSec = timeframe.in_seconds(timeframe.period)

// --- Higher timeframe anchors (non-repainting: previous confirmed HTF bar)
htfData() =>
    float va = ta.sma(nz(volume), volLen)
    float rv = va > 0 ? nz(volume) / va : 1.0
    float cl = high > low ? ((close - low) - (high - close)) / (high - low) : 0.0
    [hlc3[1], rv[1], cl[1]]

// A HTF lower than (or equal to) the chart is ignored, so the requests below stay valid on any chart.
string htfTfEff = htfOn and timeframe.in_seconds(htfTf) > chartSec ? htfTf : timeframe.period
[htfP, htfRv, htfClv] = request.security(syminfo.tickerid, htfTfEff, htfData(), lookahead = barmerge.lookahead_on)
bool htfValid = htfOn and htfTfEff != timeframe.period
bool htfNew   = timeframe.change(htfTfEff)
var int htfCurStart  = na
var int htfPrevStart = na
if htfNew
    htfPrevStart := htfCurStart
    htfCurStart  := bar_index

// --- CVD (volume delta)
string ltfAuto  = chartSec <= 60 ? timeframe.period : chartSec <= 3600 ? "1" : chartSec <= 14400 ? "5" : chartSec <= 86400 ? "15" : "60"
string ltfPick  = ltfIn == "Auto" ? ltfAuto : ltfIn
string ltf      = cvdMode != "Intrabar" or timeframe.in_seconds(ltfPick) > chartSec ? timeframe.period : ltfPick

[ltfO, ltfC, ltfV] = request.security_lower_tf(syminfo.tickerid, ltf, [open, close, volume])

float ibDelta = 0.0
int   nIb     = array.size(ltfC)
if cvdMode == "Intrabar" and nIb > 0
    for i = 0 to nIb - 1
        float o_ = array.get(ltfO, i)
        float c_ = array.get(ltfC, i)
        float v_ = nz(array.get(ltfV, i))
        ibDelta += c_ > o_ ? v_ : c_ < o_ ? -v_ : 0.0
float approxDelta = high > low ? nz(volume) * ((close - low) - (high - close)) / (high - low) : 0.0
float barDelta    = cvdMode == "Intrabar" and nIb > 0 ? ibDelta : approxDelta
float volSum      = math.sum(nz(volume), cvdLen)
float cvdRatio    = volSum > 0 ? math.sum(barDelta, cvdLen) / volSum : 0.0
string cvdBias    = cvdRatio > cvdThr / 100.0 ? "LONG" : cvdRatio < -cvdThr / 100.0 ? "SHORT" : "NEUTRAL"

// ═════════════════════════════════════════ STATE ═════════════════════════════════════════
var array<Level>      levels  = array.new<Level>()
var array<Swept>      swept   = array.new<Swept>()
var array<SweepEvent> events  = array.new<SweepEvent>()
var SweepEvent        lastLongEv  = na
var SweepEvent        lastShortEv = na
var array<Proj>       projs   = array.new<Proj>()
var array<PathRec>    paths   = array.new<PathRec>()      // last 150 scenarios (for the hit rate)
var array<PathRec>    pathsOpen = array.new<PathRec>()    // scenarios whose window is still running
var int               lastResSign = 0      // +1 last resolved sweep was bullish, -1 bearish
var int               lastResBar  = na

var array<int>   tierCnt = array.new<int>(4, 0)     // active levels per tier, kept up to date incrementally
var array<float> bnd     = array.new<float>(2, na)  // [0] highest long-liq level, [1] lowest short-liq level
                                                    // (may be stale on the safe side, never too tight)

extendBounds(float p, int s) =>
    if s == 1
        float b = array.get(bnd, 0)
        array.set(bnd, 0, na(b) ? p : math.max(b, p))
    else
        float b = array.get(bnd, 1)
        array.set(bnd, 1, na(b) ? p : math.min(b, p))
    true

// Adds one level (or merges it into a nearby level of the same tier/side when merging is enabled)
// and enforces the per-tier cap.
pushLevel(float p, float w, int t, int s, bool isHtf, int bornBar) =>
    int bi = -1
    float tol = mergeAtr * atrVal
    if tol > 0
        float bd = tol
        int n = array.size(levels)
        if n > 0
            for i = 0 to n - 1
                Level L = array.get(levels, i)
                if L.tier == t and L.side == s
                    float d = math.abs(L.price - p)
                    if d <= bd
                        bd := d
                        bi := i
    if bi >= 0
        Level M  = array.get(levels, bi)
        float nw = M.weight + w
        M.price  := (M.price * M.weight + p * w) / nw
        M.weight := nw
        M.hits   := M.hits + 1
        M.htf    := M.htf or isHtf
        M.born   := math.min(M.born, bornBar)
        extendBounds(M.price, s)
    else
        array.push(levels, Level.new(p, w, t, s, bornBar, bar_index, 1, isHtf))
        extendBounds(p, s)
        array.set(tierCnt, t, array.get(tierCnt, t) + 1)
        if array.get(tierCnt, t) > maxPerTier
            int ri = -1
            int n2 = array.size(levels)
            if dropRule == "Oldest"
                for i = 0 to n2 - 1
                    Level O = array.get(levels, i)
                    if O.tier == t
                        ri := i
                        break
            else
                float ww = 1e20
                for i = 0 to n2 - 1
                    Level Q = array.get(levels, i)
                    if Q.tier == t and Q.weight < ww
                        ww := Q.weight
                        ri := i
            if ri >= 0
                array.remove(levels, ri)
                array.set(tierCnt, t, array.get(tierCnt, t) - 1)
    true

// Adds one anchor: projects every enabled tier on both sides.
// lowAfter / highAfter (pivots only): skip levels that price already traded through.
addAnchor(float entry, float w, float lShare, bool isHtf, int bornBar, float lowAfter, float highAfter) =>
    float wc = math.min(w, weightCap)
    for t = 0 to 3
        if tierOn(t) and tierMult(t) > 0
            float lev = tierLev(t)
            float m   = tierMult(t) * (isHtf ? htfMult : 1.0)
            float pL  = entry * (1.0 - 1.0 / lev) / (1.0 - mmr)
            float pS  = entry * (1.0 + 1.0 / lev) / (1.0 + mmr)
            if na(lowAfter) or pL < lowAfter
                pushLevel(pL, wc * m * lShare, t, 1, isHtf, bornBar)
            if na(highAfter) or pS > highAfter
                pushLevel(pS, wc * m * (1.0 - lShare), t, -1, isHtf, bornBar)
    true

// ═════════════════════════════════════ 1) SWEEP DETECTION ═════════════════════════════════════
var array<float> swP = array.new<float>(8, na)   // heaviest swept level per tier/side on this bar (for dots)
var array<float> swW = array.new<float>(8, 0.0)
array.fill(swP, na)
array.fill(swW, 0.0)
int   sLongN  = 0
float sLongW  = 0.0
float sLongPW = 0.0
int   sShortN  = 0
float sShortW  = 0.0
float sShortPW = 0.0
float edge     = sweepBy == "Zone edge" ? zoneHalf : 0.0

float hiLong  = array.get(bnd, 0)
float loShort = array.get(bnd, 1)
bool  canHit  = (not na(hiLong) and low <= hiLong + edge) or (not na(loShort) and high >= loShort - edge)
bool  doPrune = maxAge > 0 and bar_index % 25 == 0

if inWindow and array.size(levels) > 0 and (canHit or doPrune)
    float nHi = na
    float nLo = na
    for i = array.size(levels) - 1 to 0
        Level L = array.get(levels, i)
        bool gone = false
        if bar_index > L.chk
            bool hit = L.side == 1 ? (sweepBy == "Close" ? close <= L.price : low <= L.price + edge) : (sweepBy == "Close" ? close >= L.price : high >= L.price - edge)
            if hit
                int k = L.tier * 2 + (L.side == 1 ? 0 : 1)
                if L.weight > array.get(swW, k)
                    array.set(swW, k, L.weight)
                    array.set(swP, k, L.price)
                if L.side == 1
                    sLongN  += 1
                    sLongW  += L.weight
                    sLongPW += L.price * L.weight
                else
                    sShortN  += 1
                    sShortW  += L.weight
                    sShortPW += L.price * L.weight
                if maxSweptDraw > 0
                    array.push(swept, Swept.new(L.price, L.weight, L.tier, L.side, L.born, bar_index))
                    if array.size(swept) > maxSweptDraw
                        array.shift(swept)
                gone := true
            else if maxAge > 0 and bar_index - L.born > maxAge
                gone := true
        if gone
            array.remove(levels, i)
            array.set(tierCnt, L.tier, array.get(tierCnt, L.tier) - 1)
        else if L.side == 1
            nHi := na(nHi) ? L.price : math.max(nHi, L.price)
        else
            nLo := na(nLo) ? L.price : math.min(nLo, L.price)
    array.set(bnd, 0, nHi)
    array.set(bnd, 1, nLo)

// ═════════════════════════════════════ 2) SWEEP EVENTS ═════════════════════════════════════
bool longEvNow  = inWindow and sLongN > 0 and sLongW >= minEventW and sLongW > 0
bool shortEvNow = inWindow and sShortN > 0 and sShortW >= minEventW and sShortW > 0

if longEvNow
    bool merged = false
    if not na(lastLongEv)
        if lastLongEv.result == 0 and bar_index - lastLongEv.last <= mergeBars
            lastLongEv.count  := lastLongEv.count + sLongN
            lastLongEv.weight := lastLongEv.weight + sLongW
            lastLongEv.pw     := lastLongEv.pw + sLongPW
            lastLongEv.ref    := lastLongEv.pw / lastLongEv.weight
            lastLongEv.last   := bar_index
            merged := true
    if not merged
        SweepEvent ev = SweepEvent.new(1, sLongN, sLongW, sLongPW, sLongPW / sLongW, atrVal, bar_index, bar_index, 0)
        array.push(events, ev)
        lastLongEv := ev

if shortEvNow
    bool merged = false
    if not na(lastShortEv)
        if lastShortEv.result == 0 and bar_index - lastShortEv.last <= mergeBars
            lastShortEv.count  := lastShortEv.count + sShortN
            lastShortEv.weight := lastShortEv.weight + sShortW
            lastShortEv.pw     := lastShortEv.pw + sShortPW
            lastShortEv.ref    := lastShortEv.pw / lastShortEv.weight
            lastShortEv.last   := bar_index
            merged := true
    if not merged
        SweepEvent ev = SweepEvent.new(-1, sShortN, sShortW, sShortPW, sShortPW / sShortW, atrVal, bar_index, bar_index, 0)
        array.push(events, ev)
        lastShortEv := ev

// Rolling sample: only the last `statsEvents` events exist (Bounce Rate is computed on them).
while array.size(events) > statsEvents
    array.shift(events)

// Resolve pending events
bool  bounceUpNow  = false   // longs were swept, price bounced up    (bullish)
bool  bounceDnNow  = false   // shorts were swept, price bounced down (bearish)
bool  cascadeDnNow = false   // longs were swept, liquidations kept cascading down
bool  cascadeUpNow = false   // shorts were swept, liquidations kept cascading up
float resRef       = na

int resSum = 0
int ne = array.size(events)
if ne > 0
    for j = ne - 1 to 0
        SweepEvent e = array.get(events, j)
        if bar_index - e.born > horizon + 4 * mergeBars + 50
            break
        if e.result == 0
            // rec > 0: price is back on the reclaim side of the swept level (above it after a long sweep)
            float rec = e.side == 1 ? close - e.ref : e.ref - close
            if rec >= bounceAtr * e.atr
                e.result := 1
            else if cascadeAtr > 0 and -rec >= cascadeAtr * e.atr
                e.result := 2
            else if bar_index - e.last >= horizon
                e.result := rec > 0 ? 1 : 2
            if e.result == 1
                resRef := e.ref
                resSum += e.side == 1 ? 1 : -1      // bounce after a long sweep = bullish
                if e.side == 1
                    bounceUpNow := true
                else
                    bounceDnNow := true
            else if e.result == 2
                resRef := e.ref
                resSum += e.side == 1 ? -1 : 1      // cascade after a long sweep = bearish
                if e.side == 1
                    cascadeDnNow := true
                else
                    cascadeUpNow := true
if resSum != 0
    lastResSign := resSum > 0 ? 1 : -1
    lastResBar  := bar_index

// ═════════════════════════════════════ 3) NEW ANCHORS ═════════════════════════════════════
bool useSpikes = anchorMode != "Pivots"
bool usePivots = anchorMode != "Spikes"

if inWindow
    if useSpikes and drv >= spikeMult
        addAnchor(entrySrc, drv, longShare, false, bar_index, na, na)
    if usePivots and not na(ph)
        addAnchor(ph, math.max(nz(drvPiv), 0.5) * pivBoost, 0.5, false, bar_index - piv, loAfter, hiAfter)
    if usePivots and not na(pl)
        addAnchor(pl, math.max(nz(drvPiv), 0.5) * pivBoost, 0.5, false, bar_index - piv, loAfter, hiAfter)
    if htfValid and htfNew and not na(htfP) and nz(htfRv) >= htfMinRv
        int hb = na(htfPrevStart) ? bar_index : htfPrevStart
        addAnchor(htfP, nz(htfRv, 1.0), 0.5 + 0.3 * nz(htfClv), true, hb, na, na)

// ═════════════════════════════════════ 4) RENDER (last bar) ═════════════════════════════════════
var array<line> drawnLines = array.new<line>()
var array<box>  drawnBoxes = array.new<box>()
var table panel  = na
var table logTbl = na

float nearAboveP     = na
float nearBelowP     = na
bool  nearClusterNow = false
string TXT = txtSizeIn == "Tiny" ? size.tiny : txtSizeIn == "Normal" ? size.normal : size.small
string HTX = txtSizeIn == "Tiny" ? size.small : txtSizeIn == "Normal" ? size.large : size.normal

effW(Level L) =>
    halfLife > 0 ? L.weight * math.pow(0.5, float(bar_index - L.born) / halfLife) : L.weight

fmtPct(float x) =>
    str.tostring(x, "#.#") + "%"

fmtW(float x) =>
    (x >= 0 ? "+" : "") + str.tostring(x, "#.##")

// Nearest significant cluster above and below the close (same rule as the dashboard).
nearestTargets() =>
    float up  = na
    float dn  = na
    float hUp = na
    float hDn = na
    float hUw = 0.0
    float hDw = 0.0
    int n = array.size(levels)
    if n > 0 and not na(atrVal)
        float cWid = zoneAtr * atrVal
        array<float> pr = array.new<float>(n)
        array<float> wt = array.new<float>(n)
        array<int>   sd = array.new<int>(n)
        for i = 0 to n - 1
            Level L = array.get(levels, i)
            array.set(pr, i, L.price)
            array.set(wt, i, effW(L))
            array.set(sd, i, L.side)
        array<int>   idx = array.sort_indices(pr, order.ascending)
        array<float> cp  = array.new<float>()
        array<float> cw  = array.new<float>()
        array<int>   cn  = array.new<int>()
        for s = 0 to 1
            int   sv  = s == 0 ? 1 : -1
            float gL  = na
            float gW  = 0.0
            float gPW = 0.0
            int   gN  = 0
            for ii = 0 to n - 1
                int k = array.get(idx, ii)
                if array.get(sd, k) == sv
                    float p = array.get(pr, k)
                    float w = array.get(wt, k)
                    if not na(gL) and p - gL > cWid and gW > 0
                        array.push(cp, gPW / gW)
                        array.push(cw, gW)
                        array.push(cn, gN)
                        gW  := 0.0
                        gPW := 0.0
                        gN  := 0
                    gL  := p
                    gW  += w
                    gPW += p * w
                    gN  += 1
            if gN > 0 and gW > 0
                array.push(cp, gPW / gW)
                array.push(cw, gW)
                array.push(cn, gN)
        int nc = array.size(cp)
        if nc > 0
            int maxN = 0
            for c = 0 to nc - 1
                maxN := math.max(maxN, array.get(cn, c))
            int needN = math.min(minClusterN, maxN)
            for c = 0 to nc - 1
                if array.get(cn, c) >= needN and array.get(cw, c) >= minClusterW
                    float q  = array.get(cp, c)
                    float qw = array.get(cw, c)
                    if q > close and (na(up) or q < up)
                        up := q
                    if q < close and (na(dn) or q > dn)
                        dn := q
                    if q > close and q - close <= imbRangeAtr * atrVal and qw > hUw
                        hUw := qw
                        hUp := q
                    if q < close and close - q <= imbRangeAtr * atrVal and qw > hDw
                        hDw := qw
                        hDn := q
    [up, dn, hUp, hDn]

// Invalidation: the opposite cluster if it is nearer than the target, otherwise the target distance (risk:reward ≥ 1).
invalidationFor(int dir, float tgt, float opp) =>
    float dT = math.abs(tgt - close)
    float dO = na(opp) ? dT : math.min(math.abs(close - opp), dT)
    dO := math.max(dO, minInvAtr * atrVal)
    close - dir * dO

// Predictive path scenario: [direction, main target, sweep price (na = none), bars of leg 1, bars of leg 2].
// Main target = heaviest significant cluster on the magnet side; sweep first when the nearest opposite cluster
// is within `sweepMaxAtr` and order flow (CVD or the learned model) pushes against the magnet.
pathScenario(float mA, float mB, string cvdB, float pu) =>
    int   pDir = 0
    float prim = na
    float swPx = na
    int   n1   = 0
    int   n2   = 0
    if mA + mB > 0 and not na(atrVal)
        [u, d, hu, hd] = nearestTargets()
        pDir := mA >= mB ? 1 : -1
        prim := pDir == 1 ? (na(hu) ? u : hu) : (na(hd) ? d : hd)
        float opp     = pDir == 1 ? d : u
        bool  flowOpp = (pDir == 1 and cvdB == "SHORT") or (pDir == -1 and cvdB == "LONG") or (autoLearn and not na(pu) and ((pDir == 1 and pu < 0.45) or (pDir == -1 and pu > 0.55)))
        if not na(prim)
            float spd = math.max(pathSpeed * atrVal, syminfo.mintick)
            float y0  = close
            if not na(opp) and math.abs(close - opp) <= sweepMaxAtr * atrVal and flowOpp
                swPx := opp - pDir * zoneHalf
                n1   := math.max(2, math.min(200, int(math.round(math.abs(swPx - close) / spd))))
                y0   := swPx
            n2 := math.max(2, math.min(480 - n1, int(math.round(math.abs(prim - y0) / spd))))
    [pDir, prim, swPx, n1, n2]

// ═════════════════════════════════════ 5) BIAS & PROJECTION ═════════════════════════════════════
// Magnet: liquidity above vs below, each level weighted by its weight and by how close it is (in ATR).
float magA = 0.0
float magB = 0.0
if showBias and inWindow and array.size(levels) > 0
    float rngB = imbRangeAtr * atrVal
    for L in levels
        float d = math.abs(L.price - close)
        if d > 0 and d <= rngB
            float wd = (halfLife > 0 ? effW(L) : L.weight) / (1.0 + d / atrVal)
            if L.price > close
                magA += wd
            else
                magB += wd
float magnet  = magA + magB > 0 ? (magA - magB) / (magA + magB) : 0.0
float flow    = math.max(-1.0, math.min(1.0, cvdRatio / 0.15))
float sweepC  = na(lastResBar) ? 0.0 : lastResSign * math.exp(-float(bar_index - lastResBar) / sweepDecay)
float wSumB   = wMagnet + wFlow + wSweep
float scoreFixed = wSumB > 0 ? 100.0 * (wMagnet * magnet + wFlow * flow + wSweep * sweepC) / wSumB : 0.0

// ---- Auto-learn: online logistic regression trained on this chart, one update per bar.
// Label = did price rise or fall over the last `learnH` bars; features = magnet, flow, sweep outcome of that time.
// Predictions are scored BEFORE their outcome is known (pUp[learnH]), so the accuracy shown is out-of-sample.
var float lwM    = 2.0 * wMagnet          // starts from the fixed weights, then adapts
var float lwF    = 2.0 * wFlow
var float lwS    = 2.0 * wSweep
var float lrnB     = 0.0
var int   nLearn = 0
var int   accN   = 0
var int   accOK  = 0
float pUp = na
if autoLearn and showBias and inWindow and bar_index >= learnH
    float mv = close - close[learnH]
    float xm = magnet[learnH]
    float xf = flow[learnH]
    float xs = sweepC[learnH]
    if not na(mv) and not na(xm) and not na(xf) and not na(xs) and math.abs(mv) >= learnMinMv * atrVal
        float y  = mv > 0 ? 1.0 : 0.0
        float pp = 1.0 / (1.0 + math.exp(-(lrnB + lwM * xm + lwF * xf + lwS * xs)))
        float g  = y - pp
        lwM := lwM + learnRate * (g * xm - 0.001 * lwM)
        lwF := lwF + learnRate * (g * xf - 0.001 * lwF)
        lwS := lwS + learnRate * (g * xs - 0.001 * lwS)
        lrnB  := lrnB + learnRate * g
        nLearn += 1
        float pThen = pUp[learnH]
        if not na(pThen) and math.abs(2.0 * pThen - 1.0) * 100.0 >= biasThr
            accN += 1
            if (pThen > 0.5) == (y > 0.5)
                accOK += 1
pUp := 1.0 / (1.0 + math.exp(-(lrnB + lwM * magnet + lwF * flow + lwS * sweepC)))
float score   = autoLearn ? 100.0 * (2.0 * pUp - 1.0) : scoreFixed
int   biasDir = score >= biasThr ? 1 : score <= -biasThr ? -1 : 0
var int prevDir = 0
bool turnLong  = showBias and inWindow and biasDir == 1 and prevDir != 1
bool turnShort = showBias and inWindow and biasDir == -1 and prevDir != -1
prevDir := biasDir

// Resolve open projections (target first = hit; invalidation first or both on one bar = fail).
bool projHitNow  = false
bool projFailNow = false
int  npj = array.size(projs)
if npj > 0
    for j = npj - 1 to 0
        Proj q = array.get(projs, j)
        if bar_index - q.born > projMaxBars + 5
            break
        if q.result == 0 and bar_index > q.born
            bool hitT = q.dir == 1 ? high >= q.target : low <= q.target
            bool hitI = q.dir == 1 ? low <= q.invalid : high >= q.invalid
            if hitI
                q.result := 2
                q.closed := bar_index
                q.exitPx := q.invalid
                projFailNow := true
            else if hitT
                q.result := 1
                q.closed := bar_index
                q.exitPx := q.target
                projHitNow := true
            else if bar_index - q.born >= projMaxBars
                q.result := 3
                q.closed := bar_index
                q.exitPx := close

// Open a projection when the bias turns LONG or SHORT and there is a target cluster on that side.
bool  projOpenLong  = false
bool  projOpenShort = false
float newTgt = na
float newInv = na
if turnLong or turnShort
    [tUp, tDn, tHu, tHd] = nearestTargets()
    int   dirN = turnLong ? 1 : -1
    float tgtN = dirN == 1 ? tUp : tDn
    if not na(tgtN)
        newTgt := tgtN
        newInv := invalidationFor(dirN, tgtN, dirN == 1 ? tDn : tUp)
        array.push(projs, Proj.new(dirN, close, newTgt, newInv, bar_index, 0, na, na))
        projOpenLong  := dirN == 1
        projOpenShort := dirN == -1
while array.size(projs) > statsEvents
    array.shift(projs)

// Score earlier path scenarios against what price did (target and baseline judged over the same window).
int npa = array.size(pathsOpen)
if npa > 0
    for j = npa - 1 to 0
        PathRec rec = array.get(pathsOpen, j)
        if bar_index > rec.deadline
            array.remove(pathsOpen, j)
        else if bar_index > rec.born
            if not na(rec.sweep) and not rec.swept
                if (rec.dir == 1 and low <= rec.sweep) or (rec.dir == -1 and high >= rec.sweep)
                    rec.swept := true
            if not rec.tgtHit and ((rec.dir == 1 and high >= rec.target) or (rec.dir == -1 and low <= rec.target))
                rec.tgtHit  := true
                rec.inOrder := rec.swept
            if not rec.mirHit and ((rec.dir == 1 and low <= rec.mirror) or (rec.dir == -1 and high >= rec.mirror))
                rec.mirHit := true
// Save the current scenario every `pathEvery` bars.
if showBias and showPath and inWindow and bar_index % pathEvery == 0
    [eDir, ePrim, eSw, eN1, eN2] = pathScenario(magA, magB, cvdBias, pUp)
    if eDir != 0 and not na(ePrim)
        float eDist = math.abs(ePrim - close)
        PathRec nr = PathRec.new(eDir, ePrim, close - eDir * eDist, eSw, bar_index, bar_index + math.max(4, int(math.round(1.5 * (eN1 + eN2)))), false, false, false, false)
        array.push(paths, nr)
        array.push(pathsOpen, nr)
while array.size(paths) > 150
    array.shift(paths)

var array<line>  projDraw = array.new<line>()
var array<label> projLbls = array.new<label>()
var polyline     pathPl   = na
var polyline     coneUp   = na
var polyline     coneLo   = na

if barstate.islast
    // ---- clear previous drawings
    while array.size(drawnLines) > 0
        line.delete(array.pop(drawnLines))
    while array.size(drawnBoxes) > 0
        box.delete(array.pop(drawnBoxes))

    // ---- projection: both scenarios (cluster above / below) with their probability; the bias side is drawn strong
    float curTgt = na
    float curInv = na
    float scUp   = na
    float scDn   = na
    float scHu   = na
    float scHd   = na
    string pathTxt = "—"
    if showBias
        [cUp, cDn, cHu, cHd] = nearestTargets()
        scUp := cUp
        scDn := cDn
        scHu := cHu
        scHd := cHd
        if biasDir != 0
            curTgt := biasDir == 1 ? cUp : cDn
            if not na(curTgt)
                curInv := invalidationFor(biasDir, curTgt, biasDir == 1 ? cDn : cUp)
    while array.size(projDraw) > 0
        line.delete(array.pop(projDraw))
    while array.size(projLbls) > 0
        label.delete(array.pop(projLbls))
    if showBias
        float pU = autoLearn ? pUp : (score + 100.0) / 200.0
        int   xe = bar_index + projBars
        for sd = 0 to 1
            float tg = sd == 0 ? scUp : scDn
            if showArrows and not na(tg)
                bool   fav  = (sd == 0 and biasDir == 1) or (sd == 1 and biasDir == -1)
                color  base = sd == 0 ? #22c55e : #ef5350
                int    tr   = fav ? 0 : biasDir == 0 ? 30 : 65
                float  pr   = sd == 0 ? pU : 1.0 - pU
                string tx   = (fav ? "TARGET " : sd == 0 ? "▲ " : "▼ ") + str.tostring(tg, format.mintick) + " · " + str.tostring(100.0 * pr, "#") + "%"
                array.push(projDraw, line.new(bar_index, close, xe, tg, color = color.new(base, tr), style = line.style_arrow_right, width = fav ? 3 : 1))
                array.push(projLbls, label.new(xe, tg, tx, style = label.style_label_left, color = color.new(base, fav ? 15 : 70), textcolor = color.white, size = size.small))
        if showArrows and not na(curInv)
            array.push(projDraw, line.new(bar_index, curInv, xe, curInv, color = #9598a1, style = line.style_dotted, width = 1))
            array.push(projLbls, label.new(xe, curInv, "INVALIDATION " + str.tostring(curInv, format.mintick), style = label.style_label_left, color = color.new(#5d606b, 20), textcolor = color.white, size = size.small))
        // track record: the last projections, from entry to where they ended (green = target, red = invalidated)
        int npd = array.size(projs)
        if pastProj > 0 and npd > 0
            int shown = 0
            for j = npd - 1 to 0
                if shown >= pastProj
                    break
                Proj q = array.get(projs, j)
                int   xEnd = q.result == 0 ? bar_index : q.closed
                float yEnd = q.result == 0 ? close : q.exitPx
                color qc   = q.result == 1 ? #26a69a : q.result == 2 ? #ef5350 : #787b86
                if not na(xEnd) and not na(yEnd) and xEnd > q.born
                    array.push(projDraw, line.new(q.born, q.entry, xEnd, yEnd, color = color.new(qc, 10), style = line.style_arrow_right, width = 1))
                    string mk = q.result == 1 ? "✓" : q.result == 2 ? "✗" : q.result == 3 ? "exp" : "…"
                    array.push(projLbls, label.new(xEnd, yEnd, mk, style = label.style_none, textcolor = qc, size = size.small))
                shown += 1

        // ---- predictive path: optional sweep of the nearby opposite liquidity, then the heaviest cluster on the magnet side
        if not na(pathPl)
            polyline.delete(pathPl)
        if not na(coneUp)
            polyline.delete(coneUp)
        if not na(coneLo)
            polyline.delete(coneLo)
        if showPath and not na(atrVal) and magA + magB > 0
            [pDir, prim, swSc, n1s, n2s] = pathScenario(magA, magB, cvdBias, pUp)
            bool swFirst = not na(swSc)
            if pDir != 0 and not na(prim)
                array<chart.point> pts = array.new<chart.point>()
                array<chart.point> cuP = array.new<chart.point>()
                array<chart.point> clP = array.new<chart.point>()
                array.push(pts, chart.point.from_index(bar_index, close))
                array.push(cuP, chart.point.from_index(bar_index, close))
                array.push(clP, chart.point.from_index(bar_index, close))
                float yA   = close
                int   t0   = 0
                float swPx = na
                if swFirst
                    swPx := swSc
                    int n1 = n1s
                    for k = 1 to n1
                        float yy = yA + (swPx - yA) * (0.5 - 0.5 * math.cos(math.pi * k / n1))
                        float cb = coneK * atrVal * math.sqrt(t0 + k)
                        array.push(pts, chart.point.from_index(bar_index + t0 + k, yy))
                        array.push(cuP, chart.point.from_index(bar_index + t0 + k, yy + cb))
                        array.push(clP, chart.point.from_index(bar_index + t0 + k, yy - cb))
                    t0 += n1
                    yA := swPx
                    array.push(projLbls, label.new(bar_index + t0, swPx, "SWEEP " + str.tostring(swPx, format.mintick) + (pDir == 1 ? " · liq long" : " · liq short"), style = pDir == 1 ? label.style_label_up : label.style_label_down, color = color.new(pathColor, 25), textcolor = color.white, size = size.small))
                int n2 = n2s
                for k = 1 to n2
                    float yy = yA + (prim - yA) * (0.5 - 0.5 * math.cos(math.pi * k / n2))
                    float cb = coneK * atrVal * math.sqrt(t0 + k)
                    array.push(pts, chart.point.from_index(bar_index + t0 + k, yy))
                    array.push(cuP, chart.point.from_index(bar_index + t0 + k, yy + cb))
                    array.push(clP, chart.point.from_index(bar_index + t0 + k, yy - cb))
                int tEnd = t0 + n2
                pathPl := polyline.new(pts, line_color = pathColor, line_style = line.style_dashed, line_width = 2)
                if showCone
                    coneUp := polyline.new(cuP, line_color = color.new(pathColor, 65), line_style = line.style_dotted, line_width = 1)
                    coneLo := polyline.new(clP, line_color = color.new(pathColor, 65), line_style = line.style_dotted, line_width = 1)
                array.push(projLbls, label.new(bar_index + tEnd, prim, "TARGET " + str.tostring(prim, format.mintick) + (pDir == 1 ? " · liq short" : " · liq long"), style = label.style_label_left, color = color.new(pathColor, 15), textcolor = color.white, size = size.small))
                float hrs = tEnd * timeframe.in_seconds() / 3600.0
                string dur = hrs < 48 ? "~" + str.tostring(hrs, "#") + "h" : "~" + str.tostring(hrs / 24.0, "#.#") + "d"
                pathTxt := (swFirst ? (pDir == 1 ? "▼ " : "▲ ") + str.tostring(swPx, format.mintick) + " → " : "") + (pDir == 1 ? "▲ " : "▼ ") + str.tostring(prim, format.mintick) + " · " + dur

    float lo = close * (1.0 - drawDistPct / 100.0)
    float hi = close * (1.0 + drawDistPct / 100.0)
    int   x2 = bar_index + extendBars
    bool  asZones = levelStyle == "Zones"

    // ---- statistics of the active book
    array<int> tierCount = array.new<int>(4, 0)
    int   nLong  = 0
    int   nShort = 0
    float maxW   = 0.0
    float wAbove = 0.0
    float wBelow = 0.0
    float imbR   = imbRangeAtr * atrVal
    array<float> lp = array.new<float>()
    array<float> lw = array.new<float>()
    array<int>   lt = array.new<int>()
    array<int>   ls = array.new<int>()
    array<int>   lb = array.new<int>()
    for L in levels
        float w = effW(L)
        array.set(tierCount, L.tier, array.get(tierCount, L.tier) + 1)
        if L.side == 1
            nLong += 1
        else
            nShort += 1
        if L.price >= lo and L.price <= hi
            maxW := math.max(maxW, w)
        if L.price > close and L.price - close <= imbR
            wAbove += w
        if L.price < close and close - L.price <= imbR
            wBelow += w
        array.push(lp, L.price)
        array.push(lw, w)
        array.push(lt, L.tier)
        array.push(ls, L.side)
        array.push(lb, L.born)

    // ---- swept levels: grey, ending on the sweep bar
    if showSwept
        for S in swept
            if S.price >= lo and S.price <= hi
                if asZones
                    float sh = zoneHalf * (0.35 + 0.65 * math.min(1.0, S.weight / math.max(maxW, 1e-9)))
                    array.push(drawnBoxes, box.new(S.born, S.price + sh, S.died, S.price - sh, border_color = color.new(#787b86, 100), border_width = 0, bgcolor = color.new(#787b86, 78)))
                else
                    array.push(drawnLines, line.new(S.born, S.price, S.died, S.price, color = color.new(#787b86, 70), style = line.style_solid, width = 1))

    // ---- active levels: tier colour, opacity (and line width) by weight
    if maxW > 0
        for L in levels
            if L.price >= lo and L.price <= hi
                float nrm = effW(L) / maxW
                color lc  = tierCol(L.tier)
                if asZones
                    int   tr = int(math.round(82 - 62 * nrm))
                    float zh = zoneHalf * (0.35 + 0.65 * nrm)
                    array.push(drawnBoxes, box.new(L.born, L.price + zh, x2, L.price - zh, border_color = color.new(lc, L.htf ? 30 : 100), border_width = L.htf ? 1 : 0, border_style = line.style_dashed, bgcolor = color.new(lc, tr)))
                else
                    int wd = 1 + int(math.round(nrm * (maxWidth - 1)))
                    int tr = int(math.round(85 - 65 * nrm))
                    array.push(drawnLines, line.new(L.born, L.price, x2, L.price, color = color.new(lc, tr), style = L.htf ? line.style_dashed : line.style_solid, width = wd))

    // ---- clusters: zones of the same side that overlap (gap between neighbours ≤ zone width)
    float cWid = zoneAtr * atrVal
    array<float> cP = array.new<float>()
    array<float> cW = array.new<float>()
    array<int>   cN = array.new<int>()
    array<int>   cB = array.new<int>()
    array<int>   cT = array.new<int>()
    array<float> cLo = array.new<float>()
    array<float> cHi = array.new<float>()
    if array.size(lp) > 0
        array<int> idx = array.sort_indices(lp, order.ascending)
        for s = 0 to 1
            int   sideV = s == 0 ? 1 : -1
            float gLast = na
            float gFirst = na
            float gW    = 0.0
            float gPW   = 0.0
            float gMaxW = 0.0
            int   gN    = 0
            int   gB    = bar_index
            int   gT    = 0
            for ii = 0 to array.size(idx) - 1
                int i = array.get(idx, ii)
                if array.get(ls, i) == sideV
                    float p = array.get(lp, i)
                    float w = array.get(lw, i)
                    if not na(gLast) and p - gLast > cWid and gW > 0
                        array.push(cP, gPW / gW)
                        array.push(cW, gW)
                        array.push(cN, gN)
                        array.push(cB, gB)
                        array.push(cT, gT)
                        array.push(cLo, gFirst)
                        array.push(cHi, gLast)
                        gFirst := na
                        gW     := 0.0
                        gPW    := 0.0
                        gMaxW  := 0.0
                        gN     := 0
                        gB     := bar_index
                        gT     := 0
                    if na(gFirst)
                        gFirst := p
                    gLast := p
                    gW  += w
                    gPW += p * w
                    gN  += 1
                    gB  := math.min(gB, array.get(lb, i))
                    if w > gMaxW
                        gMaxW := w
                        gT    := array.get(lt, i)
            if gN > 0 and gW > 0
                array.push(cP, gPW / gW)
                array.push(cW, gW)
                array.push(cN, gN)
                array.push(cB, gB)
                array.push(cT, gT)
                array.push(cLo, gFirst)
                array.push(cHi, gLast)

    // ---- nearest significant cluster (≥ minClusterN levels and ≥ minClusterW weight).
    //      If no cluster reaches minClusterN levels, the densest clusters available are used.
    float nearD = na
    int   nearN = 0
    float nearW = 0.0
    float nearP = na
    int nc = array.size(cP)
    if nc > 0
        int maxN = 0
        for c = 0 to nc - 1
            maxN := math.max(maxN, array.get(cN, c))
        int needN = math.min(minClusterN, maxN)
        for c = 0 to nc - 1
            float cp = array.get(cP, c)
            bool sig = array.get(cN, c) >= needN and array.get(cW, c) >= minClusterW
            if sig
                float d = math.abs(cp - close) / atrVal
                if na(nearD) or d < nearD
                    nearD := d
                    nearN := array.get(cN, c)
                    nearW := array.get(cW, c)
                    nearP := cp
                if cp > close and (na(nearAboveP) or cp < nearAboveP)
                    nearAboveP := cp
                if cp < close and (na(nearBelowP) or cp > nearBelowP)
                    nearBelowP := cp
    nearClusterNow := not na(nearD) and nearD <= nearAlertAtr

    // ---- optional outline of the heaviest significant clusters
    if outlineTop > 0 and nc > 0
        array<int> order_ = array.sort_indices(cW, order.descending)
        int drawn = 0
        for z = 0 to nc - 1
            if drawn >= outlineTop
                break
            int   c  = array.get(order_, z)
            float cp = array.get(cP, c)
            if cp >= lo and cp <= hi and array.get(cN, c) >= minClusterN
                color zc  = tierCol(array.get(cT, c))
                string zt = str.tostring(array.get(cN, c)) + "L / " + str.tostring(array.get(cW, c), "#.#") + "W"
                array.push(drawnBoxes, box.new(array.get(cB, c), array.get(cHi, c) + zoneHalf, x2, array.get(cLo, c) - zoneHalf, border_color = color.new(zc, 20), border_width = 1, bgcolor = color.new(zc, 100), text = zt, text_size = size.tiny, text_color = color.new(zc, 10), text_halign = text.align_right, text_valign = text.align_center))
                drawn += 1

    // ═══════════════ DASHBOARD ═══════════════
    if showPanel
        if na(panel)
            panel := table.new(posFrom(panelPosIn), 2, 27, bgcolor = color.new(#151a30, 8), frame_color = color.new(#2a3150, 0), frame_width = 1, border_width = 0)
        color HDR = #1848cc
        color LBL = #7d84a0
        color VAL = #e0e3eb
        color GRN = #22c55e
        color RED = #ef5350
        color ORG = #f5a623
        color BG  = color.new(#151a30, 8)
        color SEP = color.new(#7d84a0, 70)
        string SEPT = "──────────"
        table.cell(panel, 0, 0, "ALC Ultimate", text_color = color.white, bgcolor = HDR, text_size = HTX, text_halign = text.align_left)
        table.cell(panel, 1, 0, str.upper(PRESET), text_color = color.new(color.white, 45), bgcolor = HDR, text_size = size.tiny, text_halign = text.align_right)
        for t = 0 to 3
            color tc = tierOn(t) ? tierCol(t) : color.new(tierCol(t), 50)
            table.cell(panel, 0, 1 + t, "● " + tierName(t), text_color = tc, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
            table.cell(panel, 1, 1 + t, str.tostring(array.get(tierCount, t)), text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 5, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
        table.cell(panel, 1, 5, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
        table.cell(panel, 0, 6, "Active", text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 6, str.tostring(array.size(levels)), text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 7, "Long / Short", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 7, str.tostring(nLong) + " / " + str.tostring(nShort), text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 8, "HTF Levels", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 8, htfValid ? "ON · " + htfTf : "OFF", text_color = htfValid ? GRN : color.new(LBL, 30), bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 9, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
        table.cell(panel, 1, 9, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
        // Nearest cluster colour by distance: orange = within alert distance, white = near, green = far
        string ncTxt = na(nearD) ? "—" : str.tostring(nearD, "#.#") + " ATR"
        color  ncCol = na(nearD) ? LBL : nearD <= nearAlertAtr ? ORG : nearD <= 5.0 ? VAL : GRN
        table.cell(panel, 0, 10, "Nearest Cluster", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 10, ncTxt, text_color = ncCol, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 11, "Cluster Density", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 11, na(nearD) ? "—" : str.tostring(nearN) + "L / " + str.tostring(nearW, "#.#") + "W", text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        // Liquidation imbalance: more liquidity above = magnet up = bullish
        float  r      = wAbove / math.max(wBelow, 1e-9)
        bool   noBook = wAbove + wBelow <= 0
        string imbTxt = noBook ? "—" : r >= 2.0 ? "▲▲ BULLISH" : r >= 1.25 ? "▲ BULLISH" : r <= 0.5 ? "▼▼ BEARISH" : r <= 0.8 ? "▼ BEARISH" : "◆ NEUTRAL"
        color  imbCol = noBook ? LBL : r >= 1.25 ? GRN : r <= 0.8 ? RED : VAL
        table.cell(panel, 0, 12, "Liq Imbalance", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 12, imbTxt, text_color = imbCol, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 13, "CVD Bias", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 13, cvdBias, text_color = cvdBias == "LONG" ? GRN : cvdBias == "SHORT" ? RED : VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 14, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
        table.cell(panel, 1, 14, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
        // Bounce Rate over the rolling sample of the last `statsEvents` events
        int nB = 0
        int nC = 0
        for e in events
            if e.result == 1
                nB += 1
            else if e.result == 2
                nC += 1
        int resolved = nB + nC
        string brTxt = resolved > 0 ? fmtPct(100.0 * nB / resolved) + " (" + str.tostring(resolved) + " events)" : "— (0 events)"
        table.cell(panel, 0, 15, "Bounce Rate", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 15, brTxt, text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        string dataTxt = (useOI ? "OI" : dataMode == "Open Interest" ? "PROXY (no OI)" : "PROXY") + " | " + regime
        color  dataCol = useOI ? #26a69a : ORG
        table.cell(panel, 0, 16, "Data / Regime", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 16, dataTxt, text_color = dataCol, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        table.cell(panel, 0, 17, "Zones: ATRx" + str.tostring(zoneAtr, "#.##"), text_color = color.new(LBL, 40), bgcolor = BG, text_size = TXT, text_halign = text.align_left)
        table.cell(panel, 1, 17, "Piv: " + str.tostring(piv), text_color = color.new(LBL, 40), bgcolor = BG, text_size = TXT, text_halign = text.align_right)
        if showBias
            table.cell(panel, 0, 18, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
            table.cell(panel, 1, 18, SEPT, text_color = SEP, bgcolor = BG, text_size = size.tiny)
            string sc   = (score > 0 ? "+" : "") + str.tostring(score, "#")
            bool   strong = math.abs(score) >= 2 * biasThr
            string bTxt = biasDir == 1 ? (strong ? "▲▲ LONG " : "▲ LONG ") + sc : biasDir == -1 ? (strong ? "▼▼ SHORT " : "▼ SHORT ") + sc : "◆ NEUTRAL " + sc
            color  bCol = biasDir == 1 ? GRN : biasDir == -1 ? RED : VAL
            table.cell(panel, 0, 19, "Bias", text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
            table.cell(panel, 1, 19, bTxt, text_color = bCol, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
            string tAlt = (na(scUp) ? "" : "▲ " + str.tostring(scUp, format.mintick)) + (na(scUp) or na(scDn) ? "" : " · ") + (na(scDn) ? "" : "▼ " + str.tostring(scDn, format.mintick))
            string tTxt = na(curTgt) ? (tAlt == "" ? "—" : tAlt) : str.tostring(curTgt, format.mintick) + " (" + str.tostring(math.abs(curTgt - close) / atrVal, "#.#") + " ATR)"
            string iTxt = na(curInv) ? "—" : str.tostring(curInv, format.mintick) + " · R:R 1:" + str.tostring(math.abs(curTgt - close) / math.max(math.abs(close - curInv), 1e-9), "#.#")
            table.cell(panel, 0, 20, "Target", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
            table.cell(panel, 1, 20, tTxt, text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
            table.cell(panel, 0, 21, "Invalidation", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
            table.cell(panel, 1, 21, iTxt, text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
            int pH = 0
            int pF = 0
            int pX = 0
            for q in projs
                if q.result == 1
                    pH += 1
                else if q.result == 2
                    pF += 1
                else if q.result == 3
                    pX += 1
            string hTxt = pH + pF > 0 ? fmtPct(100.0 * pH / (pH + pF)) + " (" + str.tostring(pH) + "/" + str.tostring(pH + pF) + ")" + (pX > 0 ? " · " + str.tostring(pX) + " exp" : "") : "— (0)"
            table.cell(panel, 0, 22, "Bias Hit Rate", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
            table.cell(panel, 1, 22, hTxt, text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
            if autoLearn
                string mTxt = "P↑ " + str.tostring(100.0 * pUp, "#") + "% · acc " + (accN > 0 ? fmtPct(100.0 * accOK / accN) + " (" + str.tostring(accN) + ")" : "—")
                string wTxt = "M " + fmtW(lwM) + " · F " + fmtW(lwF) + " · S " + fmtW(lwS)
                table.cell(panel, 0, 23, "Auto-learn", text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
                table.cell(panel, 1, 23, mTxt, text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
                table.cell(panel, 0, 24, "Learned weights", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
                table.cell(panel, 1, 24, wTxt, text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
            if showPath
                table.cell(panel, 0, 25, "Path", text_color = VAL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
                table.cell(panel, 1, 25, pathTxt, text_color = pathColor, bgcolor = BG, text_size = TXT, text_halign = text.align_right)
                int pthN  = 0
                int pthH  = 0
                int pthM  = 0
                int pthSw = 0
                int pthIo = 0
                for rec in paths
                    if bar_index > rec.deadline
                        pthN += 1
                        pthH += rec.tgtHit ? 1 : 0
                        pthM += rec.mirHit ? 1 : 0
                        if not na(rec.sweep)
                            pthSw += 1
                            pthIo += rec.inOrder ? 1 : 0
                string phTxt = pthN > 0 ? fmtPct(100.0 * pthH / pthN) + " vs " + fmtPct(100.0 * pthM / pthN) + " opp. (" + str.tostring(pthN) + ")" : "— (scoring…)"
                table.cell(panel, 0, 26, "Path hit rate", text_color = LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_left)
                table.cell(panel, 1, 26, phTxt, text_color = pthN > 0 and pthH > pthM ? GRN : LBL, bgcolor = BG, text_size = TXT, text_halign = text.align_right)

    // ═══════════════ SWEEP LOG (newest first, recent events only) ═══════════════
    if showLog
        if not na(logTbl)
            table.delete(logTbl)
        logTbl := table.new(posFrom(logPosIn), 3, logRows + 1, bgcolor = color.new(#151a30, 8), frame_color = color.new(#2a3150, 0), frame_width = 1, border_width = 0)
        color HDR = #1848cc
        color BG  = color.new(#151a30, 8)
        table.cell(logTbl, 0, 0, "Sweep Log", text_color = color.white, bgcolor = HDR, text_size = size.tiny, text_halign = text.align_left)
        table.cell(logTbl, 1, 0, "Count", text_color = color.white, bgcolor = HDR, text_size = size.tiny, text_halign = text.align_center)
        table.cell(logTbl, 2, 0, "Result", text_color = color.white, bgcolor = HDR, text_size = size.tiny, text_halign = text.align_right)
        int nev = array.size(events)
        int row = 1
        if nev > 0
            for k = nev - 1 to 0
                if row > logRows
                    break
                SweepEvent e = array.get(events, k)
                if bar_index - e.born > logBars
                    break
                string sd = e.side == 1 ? "▼ LONG" : "▲ SHORT"
                color  sc = e.side == 1 ? #ef5350 : #22c55e
                string rs = e.result == 0 ? "PENDING" : e.result == 1 ? "BOUNCE" : "CASCADE"
                color  rc = e.result == 0 ? #9598a1 : e.result == 1 ? #26a69a : #ff9800
                table.cell(logTbl, 0, row, sd, text_color = sc, bgcolor = BG, text_size = size.tiny, text_halign = text.align_left)
                table.cell(logTbl, 1, row, str.tostring(e.count), text_color = #e0e3eb, bgcolor = BG, text_size = size.tiny, text_halign = text.align_center)
                table.cell(logTbl, 2, row, rs, text_color = rc, bgcolor = BG, text_size = size.tiny, text_halign = text.align_right)
                row += 1
        if row == 1
            table.cell(logTbl, 0, 1, "—", text_color = #5d606b, bgcolor = BG, text_size = size.tiny, text_halign = text.align_left)

// ═════════════════════════════════════ PLOTS ═════════════════════════════════════
// Sweep dots: heaviest swept level of each tier on the bar, in the tier colour.
plotshape(showDots ? array.get(swP, 1) : na, "10x short liq swept",  shape.circle, location.absolute, col10,  size = size.tiny, display = display.pane)
plotshape(showDots ? array.get(swP, 0) : na, "10x long liq swept",   shape.circle, location.absolute, col10,  size = size.tiny, display = display.pane)
plotshape(showDots ? array.get(swP, 3) : na, "25x short liq swept",  shape.circle, location.absolute, col25,  size = size.tiny, display = display.pane)
plotshape(showDots ? array.get(swP, 2) : na, "25x long liq swept",   shape.circle, location.absolute, col25,  size = size.tiny, display = display.pane)
plotshape(showDots ? array.get(swP, 5) : na, "50x short liq swept",  shape.circle, location.absolute, col50,  size = size.tiny, display = display.pane)
plotshape(showDots ? array.get(swP, 4) : na, "50x long liq swept",   shape.circle, location.absolute, col50,  size = size.tiny, display = display.pane)
plotshape(showDots ? array.get(swP, 7) : na, "100x short liq swept", shape.circle, location.absolute, col100, size = size.small, display = display.pane)
plotshape(showDots ? array.get(swP, 6) : na, "100x long liq swept",  shape.circle, location.absolute, col100, size = size.small, display = display.pane)

plotshape(showResult and bounceUpNow,  "Bounce after long sweep",   shape.triangleup,   location.belowbar, color.new(#26a69a, 0), size = size.tiny, text = "B", textcolor = #26a69a, display = display.pane)
plotshape(showResult and bounceDnNow,  "Bounce after short sweep",  shape.triangledown, location.abovebar, color.new(#ef5350, 0), size = size.tiny, text = "B", textcolor = #ef5350, display = display.pane)
plotshape(showResult and cascadeDnNow, "Cascade after long sweep",  shape.xcross,       location.belowbar, color.new(#787b86, 0), size = size.tiny, display = display.pane)
plotshape(showResult and cascadeUpNow, "Cascade after short sweep", shape.xcross,       location.abovebar, color.new(#787b86, 0), size = size.tiny, display = display.pane)

// Bias signals (a new projection opened) and their outcome
plotshape(showBias and showSignals and projOpenLong,  "Bias LONG: new projection",  shape.triangleup,   location.belowbar, color.new(#22c55e, 0), size = size.small, display = display.pane)
plotshape(showBias and showSignals and projOpenShort, "Bias SHORT: new projection", shape.triangledown, location.abovebar, color.new(#ef5350, 0), size = size.small, display = display.pane)
plotshape(showBias and showSignals and projHitNow,    "Projection: target hit",     shape.diamond,      location.abovebar, color.new(#26a69a, 0), size = size.tiny, display = display.pane)
plotshape(showBias and showSignals and projFailNow,   "Projection: invalidated",    shape.xcross,       location.belowbar, color.new(#9598a1, 0), size = size.tiny, display = display.pane)
plot(showBias ? score : na, "Bias score", display = display.data_window)
plot(showBias and autoLearn ? 100 * pUp : na, "Auto-learn P(up) %", display = display.data_window)

// Nearest significant clusters on the price scale
plot(nearAboveP, "Nearest short-liq cluster", color = color.new(#787b86, 0), display = display.data_window)
plot(nearBelowP, "Nearest long-liq cluster",  color = color.new(#787b86, 0), display = display.price_scale)

// Data window helpers
plot(cvdRatio * 100, "CVD ratio %", display = display.data_window)
plot(drv, "Anchor driver (rel. vol / rel. ΔOI)", display = display.data_window)

// ═════════════════════════════════════ ALERTS ═════════════════════════════════════
alertcondition(longEvNow,      "ALC · Long liquidations swept",  "ALC Ultimate: long liquidation levels swept on {{ticker}} ({{interval}}) — close {{close}}")
alertcondition(shortEvNow,     "ALC · Short liquidations swept", "ALC Ultimate: short liquidation levels swept on {{ticker}} ({{interval}}) — close {{close}}")
alertcondition(bounceUpNow,    "ALC · Bounce after long sweep (bullish)",  "ALC Ultimate: BOUNCE after long-liquidation sweep on {{ticker}} — close {{close}}")
alertcondition(bounceDnNow,    "ALC · Bounce after short sweep (bearish)", "ALC Ultimate: BOUNCE after short-liquidation sweep on {{ticker}} — close {{close}}")
alertcondition(cascadeDnNow or cascadeUpNow, "ALC · Cascade after sweep", "ALC Ultimate: CASCADE after sweep on {{ticker}} — close {{close}}")
alertcondition(nearClusterNow, "ALC · Price near liquidation cluster", "ALC Ultimate: price is near a liquidation cluster on {{ticker}} — close {{close}}")

alertcondition(projOpenLong,  "ALC · Bias LONG (new projection)",  "ALC Ultimate: bias LONG on {{ticker}} ({{interval}}) — close {{close}}")
alertcondition(projOpenShort, "ALC · Bias SHORT (new projection)", "ALC Ultimate: bias SHORT on {{ticker}} ({{interval}}) — close {{close}}")
alertcondition(projHitNow,    "ALC · Projection target hit",       "ALC Ultimate: projection target hit on {{ticker}} — close {{close}}")
alertcondition(projFailNow,   "ALC · Projection invalidated",      "ALC Ultimate: projection invalidated on {{ticker}} — close {{close}}")

if useAlertFn and barstate.isconfirmed
    if projOpenLong or projOpenShort
        alert("ALC Ultimate · " + syminfo.ticker + " · BIAS " + (projOpenLong ? "LONG" : "SHORT") + " (score " + str.tostring(score, "#") + ") — target " + str.tostring(newTgt, format.mintick) + ", invalidation " + str.tostring(newInv, format.mintick), alert.freq_once_per_bar_close)
    if longEvNow
        alert("ALC Ultimate · " + syminfo.ticker + " · LONG liquidations swept: " + str.tostring(sLongN) + " levels, weight " + str.tostring(sLongW, "#.#") + " @ " + str.tostring(sLongPW / sLongW, format.mintick), alert.freq_once_per_bar_close)
    if shortEvNow
        alert("ALC Ultimate · " + syminfo.ticker + " · SHORT liquidations swept: " + str.tostring(sShortN) + " levels, weight " + str.tostring(sShortW, "#.#") + " @ " + str.tostring(sShortPW / sShortW, format.mintick), alert.freq_once_per_bar_close)
    if bounceUpNow
        alert("ALC Ultimate · " + syminfo.ticker + " · BOUNCE after long sweep (bullish) — level " + str.tostring(resRef, format.mintick), alert.freq_once_per_bar_close)
    if bounceDnNow
        alert("ALC Ultimate · " + syminfo.ticker + " · BOUNCE after short sweep (bearish) — level " + str.tostring(resRef, format.mintick), alert.freq_once_per_bar_close)
    if cascadeDnNow or cascadeUpNow
        alert("ALC Ultimate · " + syminfo.ticker + " · CASCADE after sweep (continuation) — level " + str.tostring(resRef, format.mintick), alert.freq_once_per_bar_close)
```

---

## 10. Appendice: codice completo di verifica_alc.py

```python
#!/usr/bin/env python3
"""
ALC Ultimate — verifica incrociata con dati reali Bybit
=======================================================

Due modalità:

  snapshot  Scarica da Bybit le stesse candele (e l'open interest) che TradingView mostra per
            BYBIT:BTCUSDT.P, esegue lo stesso motore dell'indicatore Pine (stesse regole, stessi
            default) e stampa il pannello. Confronta i numeri con il pannello su TradingView:
            se coincidono, l'indicatore calcola esattamente quello che deve.

              python3 verifica_alc.py snapshot
              python3 verifica_alc.py snapshot --at "2026-12-11 21:30" --tz Europe/Rome
              python3 verifica_alc.py snapshot --data proxy        # come "PROXY" su TradingView

  live      Resta collegato al feed pubblico Bybit delle LIQUIDAZIONI REALI (allLiquidation) e
            delle candele a 5 minuti. Per ogni liquidazione reale misura se il prezzo si trovava su
            una fascia stimata dall'indicatore, e per ogni candela confronta gli sweep stimati con le
            liquidazioni avvenute davvero. Ogni N minuti stampa un report e salva i CSV.

              pip install websockets
              python3 verifica_alc.py live --report-min 30

  forecast  Previsione a 2 giorni per più crypto (perpetual Bybit, candele 1h): scenario del percorso,
            probabilità di salita, forchetta storica a 48h e storico del modello su ogni asset.

              python3 verifica_alc.py forecast
              python3 verifica_alc.py forecast --symbols BTCUSDT,ETHUSDT,SOLUSDT --hours 48

  backtest  Esegue il modulo Bias & projection su molti mesi di dati Bybit e misura quante proiezioni
            hanno raggiunto il target prima dell'invalidazione (hit rate, R:R, aspettativa in R).

              python3 verifica_alc.py backtest --bars 30000

Richiede Python 3.9+. 'snapshot' usa solo la libreria standard; 'live' richiede 'websockets'.
Eseguilo da un server da cui Bybit è raggiungibile (Bybit blocca alcune regioni, es. gli USA).
Solo dati pubblici: nessuna chiave API.
"""
import argparse
import asyncio
import csv
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://api.bybit.com"
WS_URL = "wss://stream.bybit.com/v5/public/linear"
INTERVAL_MS = 5 * 60 * 1000
KLINE_INTERVAL = "5"
OI_INTERVAL = "5min"
_INTERVALS = {5: ("5", "5min"), 15: ("15", "15min"), 30: ("30", "30min"), 60: ("60", "1h"), 240: ("240", "4h")}


def set_interval(minutes):
    """Timeframe delle candele (minuti): 5, 15, 30, 60 o 240."""
    global INTERVAL_MS, KLINE_INTERVAL, OI_INTERVAL
    if minutes not in _INTERVALS:
        raise SystemExit(f"Timeframe non supportato: {minutes}. Usa uno tra {sorted(_INTERVALS)}")
    INTERVAL_MS = minutes * 60 * 1000
    KLINE_INTERVAL, OI_INTERVAL = _INTERVALS[minutes]
TIER_NAMES = ["10x", "25x", "50x", "100x"]
TIER_LEV = [10.0, 25.0, 50.0, 100.0]


# ════════════════════════════════════ REST (Bybit v5, public) ════════════════════════════════════
def bybit_get(path, params, retries=4):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    last_err = None
    for k in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "alc-verifier/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read().decode())
            if d.get("retCode") != 0:
                raise RuntimeError(f"Bybit retCode {d.get('retCode')}: {d.get('retMsg')}")
            return d["result"]
        except Exception as e:  # network hiccup or rate limit: back off and retry
            last_err = e
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"Richiesta fallita {url}: {last_err}")


def fetch_klines(symbol, n, end_ms):
    """Ultime n candele 5m CHIUSE con start + 5min <= end_ms, in ordine cronologico."""
    rows = {}
    end = end_ms - INTERVAL_MS  # last bar that is fully closed at end_ms starts at or before this
    while len(rows) < n:
        res = bybit_get("/v5/market/kline", {"category": "linear", "symbol": symbol, "interval": KLINE_INTERVAL,
                                             "end": end, "limit": 1000})
        lst = res.get("list") or []
        if not lst:
            break
        for k in lst:
            st = int(k[0])
            if st + INTERVAL_MS <= end_ms:
                rows[st] = (st, float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5]))
        oldest = min(int(k[0]) for k in lst)
        if oldest - 1 >= end:
            break
        end = oldest - 1
    out = sorted(rows.values())
    return out[-n:]


def fetch_oi(symbol, start_ms, end_ms):
    """Open interest 5min {timestamp_ms: oi} tra start e end."""
    out = {}
    cursor = None
    for _ in range(200):
        p = {"category": "linear", "symbol": symbol, "intervalTime": OI_INTERVAL,
             "startTime": start_ms, "endTime": end_ms, "limit": 200}
        if cursor:
            p["cursor"] = cursor
        res = bybit_get("/v5/market/open-interest", p)
        for r in res.get("list") or []:
            out[int(r["timestamp"])] = float(r["openInterest"])
        cursor = res.get("nextPageCursor")
        if not cursor or not res.get("list"):
            break
    return out


def fetch_mmr(symbol):
    """MMR del primo scaglione di rischio (quello delle posizioni normali)."""
    try:
        res = bybit_get("/v5/market/risk-limit", {"category": "linear", "symbol": symbol})
        lst = res.get("list") or []
        if not lst:
            return None, None
        first = min(lst, key=lambda x: float(x.get("riskLimitValue", 0) or 0))
        raw = float(first["maintenanceMargin"])
        mmr = raw / 100.0 if raw > 0.05 else raw  # accept both "0.005" and "0.5" (percent) formats
        return mmr, first
    except Exception as e:
        print(f"  (MMR non letto da Bybit: {e}; uso 0,5%)")
        return None, None


def oi_for_bar(oi_map, start_ms):
    """OI di fine candela (timestamp = start + 5min); se manca, quello di inizio candela."""
    v = oi_map.get(start_ms + INTERVAL_MS)
    return v if v is not None else oi_map.get(start_ms)


# ════════════════════════════════════ ENGINE (port 1:1 of the Pine script) ════════════════════════════════════
class Engine:
    """Stesse regole e stessi default di ALC_Ultimate.pine (v2.2, preset Custom)."""

    def __init__(self, mmr=0.005, tiers_on=(False, True, True, True), tier_mult=(1.0, 1.0, 1.0, 1.0),
                 use_oi=True, vol_len=50, spike=1.5, piv=5, piv_boost=1.5, weight_cap=6.0,
                 max_per_tier=20, drop_rule="Oldest", max_age=1500, zone_atr=0.30, min_cluster_n=3,
                 min_cluster_w=0.0, imb_atr=15.0, atr_len=14, regime_len=300, sweep_by="Wick",
                 bounce_atr=0.50, horizon=5, cascade_atr=0.0, merge_bars=0, min_event_w=0.0,
                 stats_events=50, cvd_len=50, cvd_thr=5.0, w_magnet=0.50, w_flow=0.25, w_sweep=0.25,
                 bias_thr=20, sweep_decay=20, min_inv_atr=0.5, proj_max_bars=100,
                 auto_learn=True, learn_h=12, learn_rate=0.05, learn_min_mv=0.25,
                 path_speed=0.35, sweep_max_atr=4.0, path_every=6):
        self.__dict__.update(locals())
        del self.__dict__["self"]
        self.o, self.h, self.l, self.c, self.v, self.oi, self.t = [], [], [], [], [], [], []
        self.tr, self.atr, self.drv, self.delta = [], [], [], []
        self.levels = []              # dict(price, weight, tier, side, born, chk)
        self.tier_cnt = [0, 0, 0, 0]
        self.bnd = [None, None]       # highest long-liq level, lowest short-liq level
        self.events = []              # dict(side, count, weight, pw, ref, atr, born, last, result)
        self.last_ev = {1: None, -1: None}
        self.use_oi_now = False
        self.last_sweep = {"long_n": 0, "short_n": 0, "long_w": 0.0, "short_w": 0.0}
        self.last_res_sign, self.last_res_bar = 0, None
        self.prev_dir, self.score, self.bias_dir = 0, 0.0, 0
        self.projs = []        # rolling sample (same size as the panel's Bias Hit Rate)
        self.all_projs = []    # every projection, for the backtest report
        self.lw = [2.0 * w_magnet, 2.0 * w_flow, 2.0 * w_sweep]
        self.lb, self.n_learn, self.acc_n, self.acc_ok = 0.0, 0, 0, 0
        self.h_mag, self.h_flow, self.h_sw, self.h_pup = [], [], [], []
        self.p_up = 0.5
        self.paths = []        # every saved path scenario (for the backtest)
        self.mag = (0.0, 0.0)

    # ---- helpers mirroring ta.* --------------------------------------------------------------
    @staticmethod
    def _sma(arr, n):
        if len(arr) < n:
            return None
        return sum(arr[-n:]) / n

    def _percentrank(self, arr, n):
        if len(arr) < n + 1 or arr[-1] is None or any(x is None for x in arr[-n - 1:]):
            return None
        cur = arr[-1]
        return 100.0 * sum(1 for x in arr[-n - 1:-1] if x <= cur) / n

    def _push_level(self, p, w, t, s, born, i):
        self.levels.append({"price": p, "weight": w, "tier": t, "side": s, "born": born, "chk": i})
        k = 0 if s == 1 else 1
        b = self.bnd[k]
        self.bnd[k] = p if b is None else (max(b, p) if s == 1 else min(b, p))
        self.tier_cnt[t] += 1
        if self.tier_cnt[t] > self.max_per_tier:
            ri = -1
            if self.drop_rule == "Oldest":
                for j, L in enumerate(self.levels):
                    if L["tier"] == t:
                        ri = j
                        break
            else:
                ww = 1e20
                for j, L in enumerate(self.levels):
                    if L["tier"] == t and L["weight"] < ww:
                        ww, ri = L["weight"], j
            if ri >= 0:
                del self.levels[ri]
                self.tier_cnt[t] -= 1

    def _add_anchor(self, entry, w, lshare, born, i, low_after=None, high_after=None):
        wc = min(w, self.weight_cap)
        for t in range(4):
            if self.tiers_on[t] and self.tier_mult[t] > 0:
                lev, m = TIER_LEV[t], self.tier_mult[t]
                pL = entry * (1.0 - 1.0 / lev) / (1.0 - self.mmr)
                pS = entry * (1.0 + 1.0 / lev) / (1.0 + self.mmr)
                if low_after is None or pL < low_after:
                    self._push_level(pL, wc * m * lshare, t, 1, born, i)
                if high_after is None or pS > high_after:
                    self._push_level(pS, wc * m * (1.0 - lshare), t, -1, born, i)

    # ---- one closed bar ------------------------------------------------------------------------
    def step(self, t_ms, o, h, l, c, v, oi):
        i = len(self.c)
        self.t.append(t_ms); self.o.append(o); self.h.append(h); self.l.append(l); self.c.append(c)
        self.v.append(v or 0.0); self.oi.append(oi)
        prev_c = self.c[-2] if i > 0 else None
        tr = h - l if prev_c is None else max(h - l, abs(h - prev_c), abs(l - prev_c))
        self.tr.append(tr)
        n = self.atr_len
        if i + 1 < n:
            atr = None
        elif i + 1 == n:
            atr = sum(self.tr[-n:]) / n
        else:
            atr = (self.atr[-1] * (n - 1) + tr) / n
        self.atr.append(atr)
        atr_rank = self._percentrank(self.atr, self.regime_len)

        vol_avg = self._sma(self.v, self.vol_len)
        rel_vol = self.v[-1] / vol_avg if vol_avg is not None and vol_avg > 0 else 1.0
        # open interest driver
        oi_now = oi if self.use_oi else None
        oi_prev = self.oi[-2] if (self.use_oi and i > 0) else None
        d_oi = (oi_now - oi_prev) if (oi_now is not None and oi_prev is not None) else None
        if not hasattr(self, "_absdoi"):
            self._absdoi = []
        self._absdoi.append(abs(d_oi) if d_oi is not None else 0.0)
        d_oi_avg = self._sma(self._absdoi, self.vol_len)
        oi_rel = max(d_oi or 0.0, 0.0) / d_oi_avg if d_oi_avg is not None and d_oi_avg > 0 else 0.0
        self.use_oi_now = oi_now is not None and oi_prev is not None
        drv = oi_rel if self.use_oi_now else rel_vol
        self.drv.append(drv)

        clv = ((c - l) - (h - c)) / (h - l) if h > l else 0.0
        long_share = 0.5 + 0.3 * clv
        entry = (h + l + c) / 3.0
        self.delta.append(self.v[-1] * clv if h > l else 0.0)

        piv = self.piv
        ph = pl = None
        hi_after = lo_after = None
        if i >= 2 * piv:
            cidx = i - piv
            left_h, right_h = self.h[cidx - piv:cidx], self.h[cidx + 1:i + 1]
            left_l, right_l = self.l[cidx - piv:cidx], self.l[cidx + 1:i + 1]
            if self.h[cidx] > max(left_h) and self.h[cidx] >= max(right_h):
                ph = self.h[cidx]
            if self.l[cidx] < min(left_l) and self.l[cidx] <= min(right_l):
                pl = self.l[cidx]
        if i + 1 >= piv:
            hi_after, lo_after = max(self.h[-piv:]), min(self.l[-piv:])
        drv_piv = self.drv[i - piv] if i >= piv else None

        in_window = atr is not None
        zone_half = self.zone_atr * atr / 2.0 if atr is not None else 0.0

        # 1) sweeps
        edge = zone_half if self.sweep_by == "Zone edge" else 0.0
        hi_long, lo_short = self.bnd
        can_hit = (hi_long is not None and l <= hi_long + edge) or (lo_short is not None and h >= lo_short - edge)
        do_prune = self.max_age > 0 and i % 25 == 0
        sl_n = ss_n = 0
        sl_w = ss_w = sl_pw = ss_pw = 0.0
        swept_now = []
        if in_window and self.levels and (can_hit or do_prune):
            n_hi = n_lo = None
            for j in range(len(self.levels) - 1, -1, -1):
                L = self.levels[j]
                gone = False
                if i > L["chk"]:
                    if L["side"] == 1:
                        hit = (c <= L["price"]) if self.sweep_by == "Close" else (l <= L["price"] + edge)
                    else:
                        hit = (c >= L["price"]) if self.sweep_by == "Close" else (h >= L["price"] - edge)
                    if hit:
                        if L["side"] == 1:
                            sl_n += 1; sl_w += L["weight"]; sl_pw += L["price"] * L["weight"]
                        else:
                            ss_n += 1; ss_w += L["weight"]; ss_pw += L["price"] * L["weight"]
                        swept_now.append(L)
                        gone = True
                    elif self.max_age > 0 and i - L["born"] > self.max_age:
                        gone = True
                if gone:
                    del self.levels[j]
                    self.tier_cnt[L["tier"]] -= 1
                elif L["side"] == 1:
                    n_hi = L["price"] if n_hi is None else max(n_hi, L["price"])
                else:
                    n_lo = L["price"] if n_lo is None else min(n_lo, L["price"])
            self.bnd = [n_hi, n_lo]
        self.last_sweep = {"long_n": sl_n, "short_n": ss_n, "long_w": sl_w, "short_w": ss_w, "levels": swept_now}

        # 2) events
        for side, cnt, w, pw in ((1, sl_n, sl_w, sl_pw), (-1, ss_n, ss_w, ss_pw)):
            if in_window and cnt > 0 and w >= self.min_event_w and w > 0:
                ev = self.last_ev[side]
                if ev is not None and ev["result"] == 0 and i - ev["last"] <= self.merge_bars:
                    ev["count"] += cnt; ev["weight"] += w; ev["pw"] += pw
                    ev["ref"] = ev["pw"] / ev["weight"]; ev["last"] = i
                else:
                    ev = {"side": side, "count": cnt, "weight": w, "pw": pw, "ref": pw / w, "atr": atr,
                          "born": i, "last": i, "result": 0, "time": t_ms}
                    self.events.append(ev)
                    self.last_ev[side] = ev
        while len(self.events) > self.stats_events:
            self.events.pop(0)
        res_sum = 0
        for e in reversed(self.events):
            if i - e["born"] > self.horizon + 4 * self.merge_bars + 50:
                break
            if e["result"] == 0:
                rec = (c - e["ref"]) if e["side"] == 1 else (e["ref"] - c)
                if rec >= self.bounce_atr * e["atr"]:
                    e["result"] = 1
                elif self.cascade_atr > 0 and -rec >= self.cascade_atr * e["atr"]:
                    e["result"] = 2
                elif i - e["last"] >= self.horizon:
                    e["result"] = 1 if rec > 0 else 2
                if e["result"] == 1:
                    res_sum += 1 if e["side"] == 1 else -1
                elif e["result"] == 2:
                    res_sum += -1 if e["side"] == 1 else 1
        if res_sum != 0:
            self.last_res_sign, self.last_res_bar = (1 if res_sum > 0 else -1), i

        # 3) anchors
        if in_window:
            if drv >= self.spike:
                self._add_anchor(entry, drv, long_share, i, i)
            if ph is not None:
                self._add_anchor(ph, max(drv_piv or 0.0, 0.5) * self.piv_boost, 0.5, i - piv, i, lo_after, hi_after)
            if pl is not None:
                self._add_anchor(pl, max(drv_piv or 0.0, 0.5) * self.piv_boost, 0.5, i - piv, i, lo_after, hi_after)
        self._atr_rank = atr_rank

        # 5) bias & projection (same order as the Pine script)
        mag_a = mag_b = 0.0
        if in_window and self.levels:
            rng = self.imb_atr * atr
            for L in self.levels:
                d = abs(L["price"] - c)
                if 0 < d <= rng:
                    wd = L["weight"] / (1.0 + d / atr)
                    if L["price"] > c:
                        mag_a += wd
                    else:
                        mag_b += wd
        magnet = (mag_a - mag_b) / (mag_a + mag_b) if mag_a + mag_b > 0 else 0.0
        self.mag = (mag_a, mag_b)
        vs = sum(self.v[-self.cvd_len:]) if len(self.v) >= self.cvd_len else 0.0
        ratio = sum(self.delta[-self.cvd_len:]) / vs if vs > 0 else 0.0
        flow = max(-1.0, min(1.0, ratio / 0.15))
        sweep_c = 0.0 if self.last_res_bar is None else self.last_res_sign * math.exp(-(i - self.last_res_bar) / self.sweep_decay)
        wsum = self.w_magnet + self.w_flow + self.w_sweep
        score_fixed = 100.0 * (self.w_magnet * magnet + self.w_flow * flow + self.w_sweep * sweep_c) / wsum if wsum > 0 else 0.0
        # Auto-learn: online logistic regression, same update as the Pine script
        H = self.learn_h
        if self.auto_learn and in_window and i >= H:
            mv = c - self.c[i - H]
            xm, xf, xs = self.h_mag[i - H], self.h_flow[i - H], self.h_sw[i - H]
            if abs(mv) >= self.learn_min_mv * atr:
                y = 1.0 if mv > 0 else 0.0
                pp = 1.0 / (1.0 + math.exp(-(self.lb + self.lw[0] * xm + self.lw[1] * xf + self.lw[2] * xs)))
                g = y - pp
                self.lw[0] += self.learn_rate * (g * xm - 0.001 * self.lw[0])
                self.lw[1] += self.learn_rate * (g * xf - 0.001 * self.lw[1])
                self.lw[2] += self.learn_rate * (g * xs - 0.001 * self.lw[2])
                self.lb += self.learn_rate * g
                self.n_learn += 1
                p_then = self.h_pup[i - H]
                if p_then is not None and abs(2.0 * p_then - 1.0) * 100.0 >= self.bias_thr:
                    self.acc_n += 1
                    self.acc_ok += int((p_then > 0.5) == (y > 0.5))
        p_up = 1.0 / (1.0 + math.exp(-(self.lb + self.lw[0] * magnet + self.lw[1] * flow + self.lw[2] * sweep_c)))
        self.h_mag.append(magnet); self.h_flow.append(flow); self.h_sw.append(sweep_c); self.h_pup.append(p_up)
        self.p_up = p_up
        score = 100.0 * (2.0 * p_up - 1.0) if self.auto_learn else score_fixed
        bias_dir = 1 if score >= self.bias_thr else -1 if score <= -self.bias_thr else 0
        turn_long = in_window and bias_dir == 1 and self.prev_dir != 1
        turn_short = in_window and bias_dir == -1 and self.prev_dir != -1
        self.prev_dir, self.score, self.bias_dir = bias_dir, score, bias_dir
        for q in reversed(self.projs):
            if i - q["born"] > self.proj_max_bars + 5:
                break
            if q["result"] == 0 and i > q["born"]:
                hit_t = h >= q["target"] if q["dir"] == 1 else l <= q["target"]
                hit_i = l <= q["invalid"] if q["dir"] == 1 else h >= q["invalid"]
                if hit_i:
                    q["result"], q["closed"] = 2, i
                elif hit_t:
                    q["result"], q["closed"] = 1, i
                elif i - q["born"] >= self.proj_max_bars:
                    q["result"], q["closed"] = 3, i
        if turn_long or turn_short:
            up, dn = self.nearest_targets()
            d = 1 if turn_long else -1
            tgt = up if d == 1 else dn
            if tgt is not None:
                inv = self.invalidation_for(d, tgt, dn if d == 1 else up)
                q = {"dir": d, "entry": c, "target": tgt, "invalid": inv, "born": i, "time": t_ms,
                     "score": score, "result": 0, "rr": abs(tgt - c) / max(abs(c - inv), 1e-9)}
                self.projs.append(q)
                self.all_projs.append(q)
        while len(self.projs) > self.stats_events:
            self.projs.pop(0)
        # path scenarios: score the open ones, then save the current one every `path_every` bars
        for r in reversed(self.paths):
            if i - r["born"] > 730:
                break
            if r["born"] < i <= r["deadline"]:
                if r["sweep"] is not None and not r["swept"]:
                    if (r["dir"] == 1 and l <= r["sweep"]) or (r["dir"] == -1 and h >= r["sweep"]):
                        r["swept"] = True
                if not r["tgt_hit"] and ((r["dir"] == 1 and h >= r["target"]) or (r["dir"] == -1 and l <= r["target"])):
                    r["tgt_hit"], r["in_order"] = True, r["swept"]
                if not r["mir_hit"] and ((r["dir"] == 1 and l <= r["mirror"]) or (r["dir"] == -1 and h >= r["mirror"])):
                    r["mir_hit"] = True
        if in_window and i % self.path_every == 0:
            pdir, prim, sw, n1, n2 = self.path_scenario()
            if pdir != 0 and prim is not None:
                dist = abs(prim - c)
                self.paths.append({"dir": pdir, "target": prim, "mirror": c - pdir * dist, "sweep": sw, "born": i,
                                   "deadline": i + max(4, int(round(1.5 * (n1 + n2)))), "swept": False,
                                   "tgt_hit": False, "mir_hit": False, "in_order": False, "dist_atr": dist / atr})

    def _clusters(self):
        c, atr = self.c[-1], self.atr[-1]
        cwid = self.zone_atr * atr
        out = []
        for side in (1, -1):
            pts = sorted((L["price"], L["weight"], L["tier"]) for L in self.levels if L["side"] == side)
            g = []
            for p, w, t in pts:
                if g and p - g[-1][0] > cwid:
                    out.append(g)
                    g = []
                g.append((p, w, t))
            if g:
                out.append(g)
        return [(sum(p * w for p, w, _ in g) / sum(w for _, w, _ in g), sum(w for _, w, _ in g), len(g)) for g in out]

    def nearest_targets(self, heavy=False):
        c, atr = self.c[-1], self.atr[-1]
        cl = self._clusters() if self.levels and atr is not None else []
        if not cl:
            return (None, None, None, None) if heavy else (None, None)
        need_n = min(self.min_cluster_n, max(x[2] for x in cl))
        sig = [x for x in cl if x[2] >= need_n and x[1] >= self.min_cluster_w]
        up = min((x[0] for x in sig if x[0] > c), default=None)
        dn = max((x[0] for x in sig if x[0] < c), default=None)
        if not heavy:
            return up, dn
        rng = self.imb_atr * atr
        hu = max(((x[1], x[0]) for x in sig if x[0] > c and x[0] - c <= rng), default=(0, None))[1]
        hd = max(((x[1], x[0]) for x in sig if x[0] < c and c - x[0] <= rng), default=(0, None))[1]
        return up, dn, hu, hd

    def path_scenario(self):
        """Stesse regole del percorso tratteggiato: (dir, target, sweep, n1, n2)."""
        mA, mB = self.mag
        c, atr = self.c[-1], self.atr[-1]
        if mA + mB <= 0 or atr is None:
            return 0, None, None, 0, 0
        u, d, hu, hd = self.nearest_targets(heavy=True)
        pdir = 1 if mA >= mB else -1
        prim = (hu if hu is not None else u) if pdir == 1 else (hd if hd is not None else d)
        opp = d if pdir == 1 else u
        vs = sum(self.v[-self.cvd_len:]) if len(self.v) >= self.cvd_len else 0.0
        ratio = sum(self.delta[-self.cvd_len:]) / vs if vs > 0 else 0.0
        cvd = "LONG" if ratio > self.cvd_thr / 100 else "SHORT" if ratio < -self.cvd_thr / 100 else "NEUTRAL"
        flow_opp = (pdir == 1 and cvd == "SHORT") or (pdir == -1 and cvd == "LONG") or \
                   (self.auto_learn and ((pdir == 1 and self.p_up < 0.45) or (pdir == -1 and self.p_up > 0.55)))
        if prim is None:
            return 0, None, None, 0, 0
        spd = max(self.path_speed * atr, 1e-9)
        y0, sw, n1 = c, None, 0
        if opp is not None and abs(c - opp) <= self.sweep_max_atr * atr and flow_opp:
            sw = opp - pdir * self.zone_atr * atr / 2.0
            n1 = max(2, min(200, int(round(abs(sw - c) / spd))))
            y0 = sw
        n2 = max(2, min(480 - n1, int(round(abs(prim - y0) / spd))))
        return pdir, prim, sw, n1, n2

    def invalidation_for(self, d, tgt, opp):
        c, atr = self.c[-1], self.atr[-1]
        d_t = abs(tgt - c)
        d_o = d_t if opp is None else min(abs(c - opp), d_t)
        d_o = max(d_o, self.min_inv_atr * atr)
        return c - d * d_o

    # ---- dashboard -----------------------------------------------------------------------------
    def in_zone(self, price, side):
        """True se 'price' cade dentro una fascia attiva del lato indicato (1 long, -1 short)."""
        atr = self.atr[-1]
        if atr is None:
            return False, None
        half = self.zone_atr * atr / 2.0
        best = None
        for L in self.levels:
            if L["side"] == side:
                d = abs(price - L["price"])
                if best is None or d < best[0]:
                    best = (d, L)
        if best is None:
            return False, None
        return best[0] <= half, (best[0] / atr, best[1])

    def panel(self):
        c, atr = self.c[-1], self.atr[-1]
        tier_count = [0, 0, 0, 0]
        n_long = n_short = 0
        w_above = w_below = 0.0
        imb_r = self.imb_atr * atr
        for L in self.levels:
            tier_count[L["tier"]] += 1
            if L["side"] == 1:
                n_long += 1
            else:
                n_short += 1
            if L["price"] > c and L["price"] - c <= imb_r:
                w_above += L["weight"]
            if L["price"] < c and c - L["price"] <= imb_r:
                w_below += L["weight"]
        # clusters: overlapping zones of the same side (gap between neighbours <= zone width)
        cwid = self.zone_atr * atr
        clusters = []
        for side in (1, -1):
            pts = sorted((L["price"], L["weight"], L["tier"]) for L in self.levels if L["side"] == side)
            g = []
            for p, w, t in pts:
                if g and p - g[-1][0] > cwid:
                    clusters.append(g)
                    g = []
                g.append((p, w, t))
            if g:
                clusters.append(g)
        cl = [(sum(p * w for p, w, _ in g) / sum(w for _, w, _ in g), sum(w for _, w, _ in g), len(g)) for g in clusters]
        near = near_below = None
        if cl:
            need_n = min(self.min_cluster_n, max(x[2] for x in cl))
            sig = [x for x in cl if x[2] >= need_n and x[1] >= self.min_cluster_w]
            if sig:
                near = min(sig, key=lambda x: abs(x[0] - c))
                below = [x for x in sig if x[0] < c]
                near_below = max(below, key=lambda x: x[0]) if below else None
        r = w_above / max(w_below, 1e-9)
        if w_above + w_below <= 0:
            imb = "—"
        else:
            imb = ("▲▲ BULLISH" if r >= 2.0 else "▲ BULLISH" if r >= 1.25 else
                   "▼▼ BEARISH" if r <= 0.5 else "▼ BEARISH" if r <= 0.8 else "◆ NEUTRAL")
        if len(self.v) >= self.cvd_len and sum(self.v[-self.cvd_len:]) > 0:
            ratio = sum(self.delta[-self.cvd_len:]) / sum(self.v[-self.cvd_len:])
        else:
            ratio = 0.0
        cvd = "LONG" if ratio > self.cvd_thr / 100 else "SHORT" if ratio < -self.cvd_thr / 100 else "NEUTRAL"
        nb = sum(1 for e in self.events if e["result"] == 1)
        nc = sum(1 for e in self.events if e["result"] == 2)
        npend = sum(1 for e in self.events if e["result"] == 0)
        rk = self._atr_rank
        regime = "—" if rk is None else "EXTREME" if rk >= 95 else "HIGH" if rk >= 80 else "LOW" if rk <= 20 else "NORMAL"
        return {
            "close": c, "atr": atr, "tiers": tier_count, "active": len(self.levels),
            "long": n_long, "short": n_short,
            "nearest": None if near is None else {"price": near[0], "atr_dist": abs(near[0] - c) / atr,
                                                   "levels": near[2], "weight": near[1]},
            "nearest_below": None if near_below is None else near_below[0],
            "imbalance": imb, "imb_ratio": r, "cvd": cvd, "cvd_ratio": ratio,
            "bounce": nb, "cascade": nc, "pending": npend,
            "data": "OI" if self.use_oi_now else "PROXY", "regime": regime,
            "score": self.score, "bias_dir": self.bias_dir,
        }


def print_panel(p, eng, when):
    print()
    print("┌──────────────────── ALC Ultimate (verifica) ────────────────────┐")
    print(f"  Candela chiusa:  {when}   close {p['close']:.1f}   ATR {p['atr']:.1f}")
    for t in range(4):
        print(f"  ● {TIER_NAMES[t]:<5} {p['tiers'][t]:>4}")
    print(f"  Active          {p['active']:>4}")
    print(f"  Long / Short    {p['long']} / {p['short']}")
    print("  HTF Levels      OFF")
    if p["nearest"]:
        n = p["nearest"]
        print(f"  Nearest Cluster {n['atr_dist']:.1f} ATR   (a {n['price']:.1f})")
        print(f"  Cluster Density {n['levels']}L / {n['weight']:.1f}W")
    else:
        print("  Nearest Cluster —")
    print(f"  Liq Imbalance   {p['imbalance']}   (sopra/sotto = {p['imb_ratio']:.2f})")
    print(f"  CVD Bias        {p['cvd']}   ({100 * p['cvd_ratio']:+.1f}% del volume)")
    res = p["bounce"] + p["cascade"]
    br = f"{100 * p['bounce'] / res:.1f}% ({res} events)" if res else "— (0 events)"
    print(f"  Bounce Rate     {br}   + {p['pending']} PENDING")
    print(f"  Data / Regime   {p['data']} | {p['regime']}")
    print(f"  Zones: ATRx{eng.zone_atr:g}   Piv: {eng.piv}")
    if p["nearest_below"]:
        print(f"  Etichetta grigia sulla scala prezzi: {p['nearest_below']:.1f}")
    bd = p["bias_dir"]
    print(f"  Bias            {'▲ LONG' if bd == 1 else '▼ SHORT' if bd == -1 else '◆ NEUTRAL'} {p['score']:+.0f}")
    if bd != 0:
        up, dn = eng.nearest_targets()
        tgt = up if bd == 1 else dn
        if tgt is not None:
            inv = eng.invalidation_for(bd, tgt, dn if bd == 1 else up)
            print(f"  Target          {tgt:.1f} ({abs(tgt - p['close']) / p['atr']:.1f} ATR)   Invalidation {inv:.1f}")
    ph = sum(1 for q in eng.projs if q["result"] == 1)
    pf = sum(1 for q in eng.projs if q["result"] == 2)
    px = sum(1 for q in eng.projs if q["result"] == 3)
    print(f"  Bias Hit Rate   {100 * ph / (ph + pf):.1f}% ({ph}/{ph + pf}) · {px} exp" if ph + pf else "  Bias Hit Rate   — (0)")
    if eng.auto_learn:
        acc = f"{100 * eng.acc_ok / eng.acc_n:.1f}% ({eng.acc_n})" if eng.acc_n else "—"
        print(f"  Auto-learn      P↑ {100 * eng.p_up:.0f}% · acc {acc}")
        print(f"  Learned weights M {eng.lw[0]:+.2f} · F {eng.lw[1]:+.2f} · S {eng.lw[2]:+.2f}")
    print("└──────────────────────────────────────────────────────────────────┘")
    print("  Sweep Log (ultime 50 candele, max 6):")
    shown = 0
    last_i = len(eng.c) - 1
    for e in reversed(eng.events):
        if last_i - e["born"] > 50 or shown >= 6:
            break
        res_txt = ["PENDING", "BOUNCE", "CASCADE"][e["result"]]
        side = "▼ LONG " if e["side"] == 1 else "▲ SHORT"
        print(f"    {side}  count {e['count']:<3} {res_txt:<8} @ {e['ref']:.1f}  ({fmt_time(e['time'])})")
        shown += 1
    if shown == 0:
        print("    —")


def fmt_time(ms, tz=None):
    d = dt.datetime.fromtimestamp(ms / 1000, tz=dt.timezone.utc)
    if tz:
        d = d.astimezone(tz)
    return d.strftime("%Y-%m-%d %H:%M %Z")


def get_tz(name):
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        print(f"Fuso orario '{name}' non trovato, uso UTC.")
        return None


def build_engine(args, mmr, auto_learn=None):
    al = (getattr(args, "engine", "auto") != "fixed") if auto_learn is None else auto_learn
    return Engine(mmr=mmr, use_oi=(args.data != "proxy"), max_per_tier=args.max_per_tier, auto_learn=al)


def load_history(args, end_ms):
    print(f"Scarico {args.bars} candele 5m di {args.symbol} da Bybit…")
    kl = fetch_klines(args.symbol, args.bars, end_ms)
    if not kl:
        raise SystemExit("Nessuna candela ricevuta da Bybit.")
    oi_map = {}
    if args.data != "proxy":
        print("Scarico l'open interest 5min…")
        oi_map = fetch_oi(args.symbol, kl[0][0], kl[-1][0] + INTERVAL_MS)
        cov = sum(1 for k in kl if oi_for_bar(oi_map, k[0]) is not None)
        print(f"  OI disponibile su {cov}/{len(kl)} candele")
    return kl, oi_map


# ════════════════════════════════════ SNAPSHOT ════════════════════════════════════
def cmd_snapshot(args):
    tz = get_tz(args.tz)
    if args.at:
        local = dt.datetime.strptime(args.at, "%Y-%m-%d %H:%M")
        local = local.replace(tzinfo=tz or dt.timezone.utc)
        end_ms = int(local.timestamp() * 1000)
    else:
        end_ms = int(time.time() * 1000)
    mmr, tier = fetch_mmr(args.symbol)
    if mmr is not None:
        print(f"MMR ufficiale Bybit (primo scaglione): {100 * mmr:.3f}%  — l'indicatore usa 0,5%")
    mmr_used = args.mmr / 100.0 if args.mmr is not None else 0.005
    kl, oi_map = load_history(args, end_ms)
    eng = build_engine(args, mmr_used)
    for st, o, h, l, c, v in kl:
        eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
    p = eng.panel()
    print_panel(p, eng, fmt_time(kl[-1][0] + INTERVAL_MS, tz))
    # levels file for a line-by-line comparison with the chart
    fn = os.path.join(args.out, "livelli_attivi.csv")
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["leva", "lato", "prezzo", "peso", "nato_il"])
        for L in sorted(eng.levels, key=lambda x: -x["price"]):
            w.writerow([TIER_NAMES[L["tier"]], "long (sotto)" if L["side"] == 1 else "short (sopra)",
                        f"{L['price']:.1f}", f"{L['weight']:.2f}", fmt_time(eng.t[L["born"]], tz)])
    print(f"\nLivelli attivi salvati in {fn}")
    print("Confronta questi valori con il pannello su TradingView (stesso simbolo BYBIT:BTCUSDT.P, 5m,")
    print("stessa candela, Data source uguale: OI o PROXY).")


# ════════════════════════════════════ BACKTEST ════════════════════════════════════
def summarize_projs(projs, label):
    done = [q for q in projs if q["result"] in (1, 2)]
    hits = [q for q in done if q["result"] == 1]
    exp_n = sum(1 for q in projs if q["result"] == 3)
    if not done:
        print(f"  {label}: nessuna proiezione conclusa")
        return
    hit_rate = len(hits) / len(done)
    avg_rr = sum(q["rr"] for q in done) / len(done)
    breakeven = sum(1 / (1 + q["rr"]) for q in done) / len(done)
    expectancy = sum(q["rr"] if q["result"] == 1 else -1.0 for q in done) / len(done)
    print(f"  {label}: {len(done)} concluse (+{exp_n} scadute) · hit rate {100 * hit_rate:.1f}% · "
          f"R:R medio 1:{avg_rr:.2f} · pareggio a {100 * breakeven:.1f}% · aspettativa {expectancy:+.2f} R")


def summarize_paths(eng):
    last = len(eng.c) - 1
    done = [r for r in eng.paths if last > r["deadline"]]
    if not done:
        print("  Percorso predittivo: nessuno scenario concluso")
        return
    def line(rs, label):
        if not rs:
            return
        hit = sum(r["tgt_hit"] for r in rs) / len(rs)
        mir = sum(r["mir_hit"] for r in rs) / len(rs)
        dist = sum(r["dist_atr"] for r in rs) / len(rs)
        print(f"    {label}: {len(rs)} scenari · target raggiunto {100 * hit:.1f}% vs scenario opposto {100 * mir:.1f}% "
              f"(distanza media {dist:.1f} ATR) → vantaggio {100 * (hit - mir):+.1f} punti")
    print("  Percorso predittivo (target entro 1,5× il tempo stimato):")
    line(done, "Tutti          ")
    sw = [r for r in done if r["sweep"] is not None]
    line(sw, "Con sweep prima")
    line([r for r in done if r["sweep"] is None], "Diretti        ")
    if sw:
        io = sum(r["in_order"] for r in sw) / len(sw)
        print(f"    Sweep avvenuto prima del target: {100 * io:.1f}% degli scenari con sweep")
    half = len(done) // 2
    line(done[:half], "Prima metà     ")
    line(done[half:], "Seconda metà   ")


def cmd_backtest(args):
    mmr_used = args.mmr / 100.0 if args.mmr is not None else 0.005
    kl, oi_map = load_history(args, int(time.time() * 1000))
    tz = get_tz(args.tz)
    print()
    print(f"══════ BACKTEST proiezioni · {args.symbol} 5m · {fmt_time(kl[0][0], tz)} → {fmt_time(kl[-1][0], tz)} ══════")
    engines = {}
    for name, al in (("AUTO-LEARN", True), ("FIXED WEIGHTS", False)):
        eng = build_engine(args, mmr_used, auto_learn=al)
        for st, o, h, l, c, v in kl:
            eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
        engines[name] = eng
        pr = eng.all_projs
        print(f"\n  ── {name} ──  proiezioni aperte: {len(pr)}")
        if al:
            acc = f"{100 * eng.acc_ok / eng.acc_n:.1f}% su {eng.acc_n} previsioni" if eng.acc_n else "—"
            print(f"  Precisione direzionale fuori campione (orizzonte {eng.learn_h} candele): {acc}")
            print(f"  Pesi appresi: magnete {eng.lw[0]:+.2f} · CVD {eng.lw[1]:+.2f} · sweep {eng.lw[2]:+.2f} · base {eng.lb:+.2f}")
        summarize_projs(pr, "Tutte        ")
        summarize_projs([q for q in pr if q["dir"] == 1], "Solo LONG    ")
        summarize_projs([q for q in pr if q["dir"] == -1], "Solo SHORT   ")
        summarize_projs([q for q in pr if abs(q["score"]) >= 2 * eng.bias_thr], "Bias forte   ")
        half = len(pr) // 2
        summarize_projs(pr[:half], "Prima metà   ")
        summarize_projs(pr[half:], "Seconda metà ")
        summarize_paths(eng)
    eng = engines["AUTO-LEARN"]
    pr = eng.all_projs
    print()
    print("  Lettura: 'aspettativa' > 0 R significa che, entrando a ogni segnale con stop all'invalidazione e")
    print("  target al cluster, in media si guadagna (commissioni escluse). Se è vicina a 0 il bias non ha")
    print("  potere predittivo su questo periodo. Confronta prima e seconda metà: deve tenere in entrambe.")
    fn = os.path.join(args.out, "proiezioni.csv")
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["aperta", "direzione", "score", "ingresso", "target", "invalidazione", "rr", "esito", "candele"])
        for q in pr:
            w.writerow([fmt_time(q["time"], tz), "LONG" if q["dir"] == 1 else "SHORT", f"{q['score']:.0f}",
                        f"{q['entry']:.1f}", f"{q['target']:.1f}", f"{q['invalid']:.1f}", f"{q['rr']:.2f}",
                        ["APERTA", "TARGET", "INVALIDATA", "SCADUTA"][q["result"]],
                        (q.get("closed", len(eng.c) - 1) - q["born"])])
    print(f"  Dettaglio di ogni proiezione in {fn}")


# ════════════════════════════════════ FORECAST (multi-asset, 2 days) ════════════════════════════════════
def path_price_at(c, pdir, prim, sw, n1, n2, t):
    """Prezzo del percorso tratteggiato dopo t candele (stessa curva disegnata su TradingView)."""
    ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * x)
    if sw is not None and n1 > 0:
        if t <= n1:
            return c + (sw - c) * ease(t / n1)
        c, t = sw, t - n1
    return prim if t >= n2 else c + (prim - c) * ease(t / n2)


def cmd_forecast(args):
    set_interval(args.interval)
    horizon = max(2, int(round(args.hours * 60 / args.interval)))
    symbols = [x.strip().upper() for x in args.symbols.split(",") if x.strip()]
    tz = get_tz(args.tz)
    now_ms = int(time.time() * 1000)
    rows = []
    for sym in symbols:
        try:
            mmr, _ = fetch_mmr(sym)
            mmr = mmr if mmr is not None else 0.005
            kl = fetch_klines(sym, args.bars, now_ms)
            if len(kl) < 400:
                print(f"{sym}: storico troppo corto ({len(kl)} candele), salto")
                continue
            oi_map = fetch_oi(sym, kl[0][0], kl[-1][0] + INTERVAL_MS) if args.data != "proxy" else {}
            eng = Engine(mmr=mmr, use_oi=(args.data != "proxy"), auto_learn=True, learn_h=horizon,
                         path_every=max(1, horizon // 4))
            for st, o, h, l, c, v in kl:
                eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
            c, atr = eng.c[-1], eng.atr[-1]
            # historical distribution of moves over the same horizon (independent of the model)
            rets = sorted(eng.c[i + horizon] / eng.c[i] - 1 for i in range(len(eng.c) - horizon))
            q = lambda f: rets[min(len(rets) - 1, int(f * len(rets)))]
            p10, p50, p90 = q(0.10), q(0.50), q(0.90)
            pdir, prim, sw, n1, n2 = eng.path_scenario()
            last = len(eng.c) - 1
            done = [r for r in eng.paths if last > r["deadline"]]
            hit = sum(r["tgt_hit"] for r in done) / len(done) if done else None
            mir = sum(r["mir_hit"] for r in done) / len(done) if done else None
            acc = eng.acc_ok / eng.acc_n if eng.acc_n else None
            eff = eng.acc_n / horizon if eng.acc_n else 0
            path_ok = done and len(done) >= 30 and hit - mir >= 0.05
            model_ok = acc is not None and eff >= 20 and acc >= 0.53
            verdict = "SEGNALE" if path_ok and model_ok else "DEBOLE" if path_ok or model_ok else "SOLO SCENARIO"
            p_at = path_price_at(c, pdir, prim, sw, n1, n2, horizon) if pdir != 0 and prim is not None else None
            rows.append({
                "asset": sym, "price": c, "atr": atr, "p_up": eng.p_up, "score": eng.score,
                "dir": pdir, "sweep": sw, "target": prim, "eta_h": (n1 + n2) * args.interval / 60 if pdir else None,
                "sweep_eta_h": n1 * args.interval / 60 if sw is not None else None, "path_at_h": p_at,
                "p10": c * (1 + p10), "p50": c * (1 + p50), "p90": c * (1 + p90),
                "path_hit": hit, "path_opp": mir, "path_n": len(done), "acc": acc, "acc_eff_n": eff,
                "mmr": mmr, "data": "OI" if eng.use_oi_now else "PROXY", "verdict": verdict,
                "weights": tuple(round(w, 2) for w in eng.lw),
            })
            print(f"  {sym}: ok")
        except Exception as e:
            print(f"  {sym}: errore ({e})")
    if not rows:
        raise SystemExit("Nessuna previsione generata.")
    stamp = dt.datetime.now(tz or dt.timezone.utc).strftime("%Y-%m-%d %H:%M %Z")
    H = args.hours
    print()
    print(f"══════ PREVISIONI {H:g}h · candele {args.interval}m · {stamp} ══════")
    fp = lambda x: "—" if x is None else (f"{x:,.2f}" if x < 100 else f"{x:,.0f}" if x >= 10000 else f"{x:,.1f}")
    for r in rows:
        arrow = "▲" if r["dir"] == 1 else "▼" if r["dir"] == -1 else "◆"
        print(f"\n  {r['asset']}  prezzo {fp(r['price'])}  · dati {r['data']} · MMR {100 * r['mmr']:.2f}%")
        print(f"    Modello: P(su in {H:g}h) {100 * r['p_up']:.0f}%  · score {r['score']:+.0f}")
        if r["dir"] != 0 and r["target"] is not None:
            sc = (f"sweep {fp(r['sweep'])} (~{r['sweep_eta_h']:.0f}h) → " if r["sweep"] is not None else "")
            print(f"    Percorso: {arrow} {sc}target {fp(r['target'])} (~{r['eta_h']:.0f}h) · prezzo previsto a {H:g}h {fp(r['path_at_h'])}")
        else:
            print("    Percorso: nessun cluster utile")
        print(f"    Forchetta storica a {H:g}h: {fp(r['p10'])} – {fp(r['p90'])} (mediana {fp(r['p50'])}; 80% dei casi passati)")
        ph = "—" if r["path_hit"] is None else f"{100 * r['path_hit']:.0f}% vs {100 * r['path_opp']:.0f}% opposto ({r['path_n']})"
        ac = "—" if r["acc"] is None else f"{100 * r['acc']:.1f}% (~{r['acc_eff_n']:.0f} indipendenti)"
        print(f"    Storico su questo asset: percorso {ph} · precisione modello {ac}")
        if r["dir"] != 0:
            agree = (r["dir"] == 1) == (r["p_up"] > 0.5)
            print(f"    Percorso e modello: {'CONCORDI' if agree else 'DISCORDI (scenario meno affidabile)'}")
        print(f"    Verdetto: {r['verdict']}")
    print("\n  SEGNALE = percorso e modello hanno battuto il caso su questo asset; DEBOLE = solo uno dei due;")
    print("  SOLO SCENARIO = nessun vantaggio misurato: usa la forchetta storica, non la direzione.")
    fn = os.path.join(args.out, "previsioni.csv")
    with open(fn, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["generata", "asset", "prezzo", "p_su", "direzione", "sweep", "target", "eta_ore", f"prezzo_percorso_{H:g}h",
                    f"p10_{H:g}h", f"p50_{H:g}h", f"p90_{H:g}h", "percorso_hit", "percorso_opposto", "scenari", "precisione",
                    "indipendenti", "dati", "verdetto"])
        for r in rows:
            w.writerow([stamp, r["asset"], r["price"], round(r["p_up"], 3), r["dir"], r["sweep"], r["target"], r["eta_h"],
                        r["path_at_h"], r["p10"], r["p50"], r["p90"], r["path_hit"], r["path_opp"], r["path_n"], r["acc"],
                        round(r["acc_eff_n"]), r["data"], r["verdict"]])
    print(f"  Salvate in {fn}")


# ════════════════════════════════════ LIVE ════════════════════════════════════
class LiveStats:
    def __init__(self):
        self.liqs = []           # per liquidation: dict
        self.samples = {1: [0, 0], -1: [0, 0]}  # side -> [in_zone_count, total]
        self.bars = []           # per closed bar: dict
        self.cur_bar_liq = {1: 0.0, -1: 0.0}
        self.side_check = {"Buy": [0, 0], "Sell": [0, 0]}  # S -> [inferred long, total]


def report(stats, eng, out_dir):
    liqs = stats.liqs
    print("\n════════════ REPORT verifica liquidazioni reali ════════════")
    print(f"  Liquidazioni reali registrate: {len(liqs)}   candele chiuse: {len(stats.bars)}")
    if liqs:
        for side, name in ((1, "LONG"), (-1, "SHORT")):
            sub = [x for x in liqs if x["side"] == side]
            if not sub:
                continue
            notional = sum(x["notional"] for x in sub)
            in_z = sum(x["notional"] for x in sub if x["in_zone"])
            near1 = sum(x["notional"] for x in sub if x["dist_atr"] is not None and x["dist_atr"] <= 1.0)
            s_in, s_tot = stats.samples[side]
            base = s_in / s_tot if s_tot else float("nan")
            hit = in_z / notional if notional else float("nan")
            lift = hit / base if base and base > 0 else float("nan")
            print(f"  {name:5s}: {len(sub)} liquidazioni, {notional:,.0f} USDT")
            print(f"         dentro una fascia stimata: {100 * hit:.1f}% del controvalore"
                  f"   (prezzo dentro una fascia nel {100 * base:.1f}% del tempo → lift {lift:.2f}×)")
            print(f"         entro 1 ATR da un livello stimato: {100 * near1 / notional:.1f}%")
        for k, (lng, tot) in stats.side_check.items():
            if tot:
                print(f"  Campo S='{k}': nel {100 * lng / tot:.0f}% dei casi era una liquidazione LONG (dedotta dal prezzo)")
    if stats.bars:
        sw = [b for b in stats.bars if b["sweep_long"] + b["sweep_short"] > 0]
        nsw = [b for b in stats.bars if b["sweep_long"] + b["sweep_short"] == 0]
        avg = lambda xs: sum(b["liq_long"] + b["liq_short"] for b in xs) / len(xs) if xs else float("nan")
        a_sw, a_nsw = avg(sw), avg(nsw)
        print(f"  Candele con sweep stimato: {len(sw)}  → liquidazioni reali medie {a_sw:,.0f} USDT")
        print(f"  Candele senza sweep:       {len(nsw)}  → liquidazioni reali medie {a_nsw:,.0f} USDT")
        if a_nsw and a_nsw > 0 and not math.isnan(a_sw):
            print(f"  Rapporto: sulle candele con sweep le liquidazioni reali sono {a_sw / a_nsw:.1f}× la norma")
        agree = tot = 0
        for b in sw:
            if b["sweep_long"] > 0 and b["sweep_short"] == 0:
                tot += 1; agree += b["liq_long"] >= b["liq_short"]
            elif b["sweep_short"] > 0 and b["sweep_long"] == 0:
                tot += 1; agree += b["liq_short"] >= b["liq_long"]
        if tot:
            print(f"  Lato giusto (long/short) negli sweep stimati: {100 * agree / tot:.0f}% di {tot} candele")
    p = eng.panel()
    res = p["bounce"] + p["cascade"]
    br = f"{100 * p['bounce'] / res:.1f}% ({res})" if res else "—"
    print(f"  Pannello ora: Active {p['active']}  Long/Short {p['long']}/{p['short']}  Bounce Rate {br}")
    print("═════════════════════════════════════════════════════════════")
    with open(os.path.join(out_dir, "liquidazioni_reali.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_utc", "S_bybit", "lato_dedotto", "prezzo_fallimento", "prezzo_trigger_stimato",
                    "qty", "notional_usdt", "dentro_fascia", "dist_atr_livello", "leva_livello"])
        for x in liqs:
            w.writerow([fmt_time(x["T"]), x["S"], "LONG" if x["side"] == 1 else "SHORT", x["p"],
                        f"{x['trigger']:.1f}", x["v"], f"{x['notional']:.0f}", x["in_zone"],
                        "" if x["dist_atr"] is None else f"{x['dist_atr']:.2f}", x["tier"] or ""])
    with open(os.path.join(out_dir, "candele.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bar_utc", "sweep_long_stimati", "sweep_short_stimati", "liq_long_reali_usdt", "liq_short_reali_usdt"])
        for b in stats.bars:
            w.writerow([fmt_time(b["t"]), b["sweep_long"], b["sweep_short"], f"{b['liq_long']:.0f}", f"{b['liq_short']:.0f}"])


async def cmd_live(args):
    try:
        import websockets
    except ImportError:
        raise SystemExit("Per la modalità live: pip install websockets")
    mmr, _ = fetch_mmr(args.symbol)
    mmr_used = args.mmr / 100.0 if args.mmr is not None else 0.005
    kl, oi_map = load_history(args, int(time.time() * 1000))
    eng = build_engine(args, mmr_used)
    for st, o, h, l, c, v in kl:
        eng.step(st, o, h, l, c, v, oi_for_bar(oi_map, st))
    last_start = kl[-1][0]
    price_ref = kl[-1][4]
    stats = LiveStats()
    print_panel(eng.panel(), eng, fmt_time(last_start + INTERVAL_MS, get_tz(args.tz)))
    print(f"\nCollegato al feed Bybit: liquidazioni reali + candele 5m. Report ogni {args.report_min} min. Ctrl+C per uscire.")
    next_report = time.time() + args.report_min * 60

    async def latest_oi(start_ms):
        if args.data == "proxy":
            return None
        try:
            res = await asyncio.to_thread(bybit_get, "/v5/market/open-interest",
                                          {"category": "linear", "symbol": args.symbol, "intervalTime": "5min", "limit": 3})
            m = {int(r["timestamp"]): float(r["openInterest"]) for r in res.get("list") or []}
            return oi_for_bar(m, start_ms)
        except Exception:
            return None

    while True:
        try:
            async with websockets.connect(WS_URL, ping_interval=None, max_size=2 ** 22) as ws:
                await ws.send(json.dumps({"op": "subscribe",
                                          "args": [f"allLiquidation.{args.symbol}", f"kline.5.{args.symbol}"]}))
                last_ping = time.time()
                while True:
                    if time.time() - last_ping > 20:
                        await ws.send(json.dumps({"op": "ping"}))
                        last_ping = time.time()
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=5)
                    except asyncio.TimeoutError:
                        raw = None
                    if raw:
                        msg = json.loads(raw)
                        topic = msg.get("topic", "")
                        if topic.startswith("kline."):
                            for k in msg.get("data") or []:
                                price_ref = float(k["close"])
                                for side in (1, -1):
                                    z, _ = eng.in_zone(price_ref, side)
                                    stats.samples[side][0] += int(z)
                                    stats.samples[side][1] += 1
                                st = int(k["start"])
                                if k.get("confirm") and st > last_start:
                                    oi = await latest_oi(st)
                                    eng.step(st, float(k["open"]), float(k["high"]), float(k["low"]),
                                             float(k["close"]), float(k["volume"]), oi)
                                    last_start = st
                                    ls = eng.last_sweep
                                    stats.bars.append({"t": st, "sweep_long": ls["long_n"], "sweep_short": ls["short_n"],
                                                       "liq_long": stats.cur_bar_liq[1], "liq_short": stats.cur_bar_liq[-1]})
                                    stats.cur_bar_liq = {1: 0.0, -1: 0.0}
                        elif topic.startswith("allLiquidation."):
                            for x in msg.get("data") or []:
                                p, v = float(x["p"]), float(x["v"])
                                # side from price: a long's bankruptcy price sits BELOW the market
                                side = 1 if p < price_ref else -1
                                trigger = p / (1 - mmr_used) if side == 1 else p / (1 + mmr_used)
                                inz, info = eng.in_zone(trigger, side)
                                rec = {"T": int(x["T"]), "S": x.get("S", ""), "side": side, "p": p, "v": v,
                                       "notional": p * v, "trigger": trigger, "in_zone": inz,
                                       "dist_atr": info[0] if info else None,
                                       "tier": TIER_NAMES[info[1]["tier"]] if info else None}
                                stats.liqs.append(rec)
                                stats.cur_bar_liq[side] += p * v
                                sc = stats.side_check.setdefault(rec["S"], [0, 0])
                                sc[0] += int(side == 1)
                                sc[1] += 1
                    if time.time() >= next_report:
                        report(stats, eng, args.out)
                        next_report = time.time() + args.report_min * 60
        except KeyboardInterrupt:
            raise
        except Exception as e:
            print(f"Connessione persa ({e}); riconnessione tra 5 s…")
            await asyncio.sleep(5)


def main():
    ap = argparse.ArgumentParser(description="Verifica incrociata ALC Ultimate con dati reali Bybit")
    ap.add_argument("mode", choices=["snapshot", "live", "backtest", "forecast"])
    ap.add_argument("--symbols", default="BTCUSDT,ETHUSDT,SOLUSDT,TRXUSDT,XRPUSDT,BNBUSDT,DOGEUSDT",
                    help="forecast: perpetual Bybit separati da virgola")
    ap.add_argument("--interval", type=int, default=60, help="forecast: minuti per candela (5, 15, 30, 60, 240)")
    ap.add_argument("--hours", type=float, default=48, help="forecast: orizzonte in ore")
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--bars", type=int, default=3000, help="candele calcolate (come 'Calculated bars')")
    ap.add_argument("--data", choices=["auto", "proxy"], default="auto", help="auto = usa l'OI (come 'OI'), proxy = solo volume")
    ap.add_argument("--max-per-tier", type=int, default=20)
    ap.add_argument("--engine", choices=["auto", "fixed"], default="auto", help="Bias engine: auto = Auto-learn (default), fixed = pesi fissi")
    ap.add_argument("--mmr", type=float, default=None, help="MMR in %% (default 0,5 come l'indicatore)")
    ap.add_argument("--at", help="snapshot a una data/ora, es. '2026-12-11 21:30'")
    ap.add_argument("--tz", default="Europe/Rome", help="fuso orario di --at e delle date stampate")
    ap.add_argument("--report-min", type=int, default=30)
    ap.add_argument("--out", default=".", help="cartella dei CSV")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if args.mode == "snapshot":
        cmd_snapshot(args)
    elif args.mode == "backtest":
        cmd_backtest(args)
    elif args.mode == "forecast":
        cmd_forecast(args)
    else:
        try:
            asyncio.run(cmd_live(args))
        except KeyboardInterrupt:
            print("\nInterrotto.")


if __name__ == "__main__":
    main()
```
