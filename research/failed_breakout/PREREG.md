# Failed breakout 4h (Pigeon, @level941), BTC ed ETH · PREREGISTRAZIONE (09/12/2026)

Scritto PRIMA di qualsiasi backtest sui dati reali. Da committare insieme a `fb_engine.py`, `fb_run.py` e `test_fb_engine.py`
prima di lanciare `fb_run.py --fase2` (lezione 132); `--fase2` si rifiuta di partire se questi file non sono committati e
invariati. `radar/`, `data/`, `tests/` e RESEARCH.md restano invariati. In fase 1 il codice è girato solo su dati sintetici
(test, tempi, controllo di potenza) e, dopo aver fissato le regole, sui dati reali in modalità `--conteggio`, che conta i
setup senza simulare alcuna uscita (par. 13). Nessun rendimento sui dati reali è stato calcolato o guardato.

## 1. Domanda e origine
Post di Pigeon (@level941) del 09/12/2026, proposto per il breve termine e lo scalping giornaliero. Esempio su BTCUSD 4h:
la candela delle 23:00 ET fa uno stoppino a 51.650 sopra il massimo di 51.002 e richiude sotto (50.600): setup «armed», il
minimo della candela (50.300) è il trigger. La candela successiva chiude a 49.820, sotto il trigger («volt candle»). Ingresso
short all'apertura successiva; stop 51.806 = massimo dello sweep + 0,1 ATR, fisso; target 2R = 45.848, con 2,5R di spazio
prima del «floor» 44.809. **Domanda:** un bot automatico che esegue questa regola su BTC ed ETH (perp Binance) guadagna dopo
costi, ritardi e funding, meglio di ingressi casuali con lo stesso rischio? Lo speculare long (failed breakdown) è separato.

## 2. Aspettativa a priori (dichiarata ora)
Lo schema (sweep di liquidità / «turtle soup» / falsa rottura) è molto noto. Lezione 78: su 4h solo il momentum sopravvive ai
costi, l'inversione è negativa ovunque. Lezione 82: nessun vantaggio intraday a mano su BTC/ETH/SOL dopo costi e ritardi.
Lezione 144: dopo una spinta intraday c'è, se mai, una lieve prosecuzione, non un'inversione; un p grezzo basso concentrato
in pochi trade non è un vantaggio. Il failed breakout è una scommessa d'inversione. **Attesa: tutte le varianti «respinte»;
al più «resta ipotesi» per una.** Costo di un giro (0,05% + 0,02% per lato) = 0,14% del nozionale; con lo stop tipico (circa
1,3–1,5 ATR 4h, cioè ~2–3% del prezzo) vale circa 0,05–0,07R: il segnale deve valere più di questo.

## 3. Dati
Stessa cache dello studio squeeze (`research/scalping_squeeze/dati/qualita.txt`, manifest con sha256), costruita da
`sq_data.py` con la deviazione 1 (lettura degli zip per posizione): `.../scratchpad/cache_binance/build/{SYM}_1m.npz` e
`{SYM}_funding.npz` (variabile `SQ_CACHE`). Perp USDⓈ-M BTCUSDT ed ETHUSDT, klines 1m 01/01/2020 → 30/11/2026 (0 minuti
mancanti), funding reale ogni 8 h. **Fine dei dati: 30/11/2026.** Nessun'altra fonte; l'OI non serve.
Candele 4h UTC allineate come su Binance (00, 04, …, 20), costruite dai minuti: apertura del primo minuto, massimo e minimo
dei minuti, chiusura dell'ultimo; valida se ha almeno il 95% dei minuti. Le 23:00 ET (inverno) = 04:00 UTC: compatibile.

## 4. Campioni (il trade appartiene al giorno UTC dell'ingresso)
| Campione | Periodo |
|---|---|
| Sviluppo | 01/02/2020 → 31/12/2024 (gennaio 2020 = riscaldamento di ATR e finestre) |
| **Prova finale** (mai guardata in sviluppo) | 01/01/2025 → 30/11/2026 |
| Tabella standard dell'utente | 01/01/2021 → 30/11/2026 |
| Robustezza per periodo | 2021–23 e 2024 → 30/11/2026 |

Non c'è ottimizzazione: tutte le soglie sono fissate qui. Sviluppo e prova escono dallo stesso lancio; l'ordine è garantito dal
commit di questo file prima del lancio.

## 5. Definizioni meccaniche (verso short; il long è lo specchio esatto, par. 6)
Barre 4h indicizzate b; O, H, L, C della barra. Una decisione alla chiusura della barra c usa solo barre ≤ c.
- **Massimo di swing (pivot):** H[j] > H[j−1], H[j−2] e H[j] ≥ H[j+1], H[j+2] (frattale 2/2); è noto alla chiusura di j+2.
- **Il «massimo» rotto (primario):** per la candela di sweep t, livello = H del pivot più alto fra j ∈ [t−30, t−3], cioè le
  ultime N = 30 candele (5 giorni) escluse le ultime 2 (t−1, t−2), che servono a confermare il pivot prima dello sweep. Il
  livello deve essere **intatto**: nessuna candela fra il pivot e t−1 ha un massimo sopra il livello (si gioca solo il primo
  sweep). Nessun pivot nella finestra o una barra non valida in [t−32, t] → nessun livello. Motivo: 5 giorni sono l'orizzonte
  del breve termine; un massimo di swing confermato è il livello che il testo chiama «il massimo».
- **Sweep («armed»):** H[t] > livello e C[t] < livello nella stessa candela. Trigger = L[t].
- **ATR:** ATR 14 di Wilder sulle barre 4h, valore alla barra t (chiusa).
- **Stop:** H[t] + 0,1 · ATR14[t]; fissato prima dell'ingresso, non si sposta mai.
- **Conferma («volt candle», primaria):** la sola candela t+1 chiude sotto L[t]. Se prima della chiusura di conferma una
  candela supera lo stop (H > stop), il setup è annullato. Controllo (vicino): conferma entro 2 candele (t+1 o t+2).
- **Ingresso:** barra e = c+1 (c = candela di conferma), all'apertura della candela 1m che inizia a e + ritardo, **ritardi 0,
  5 e 15 minuti (primario 5:** un bot che legge la candela chiusa dall'API e invia un ordine a mercato; 15 = esecuzione lenta).
  Prezzo eseguito = apertura 1m peggiorata dello slippage. R = stop − prezzo eseguito; se R ≤ 0 (ingresso già oltre lo stop)
  nessun trade (contato).
- **Floor:** il minimo di swing (pivot 2/2 sui minimi) più basso fra le barre [e−30, e−3] (tutti confermati entro c) che sta
  sotto la chiusura di conferma C[c]. Spazio = (C[c] − floor) / (stop − C[c]), in R, calcolato con C[c] perché la decisione
  precede l'ingresso. **Filtro: spazio ≥ 2,5R**, come nel testo. Nessun pivot sotto C[c] nella finestra = nessun floor = filtro
  superato (spazio libero). Le varianti senza filtro misurano quanto aggiunge.
- **Target:** prezzo eseguito − 2R (ordine limite; in modo prudente gli si applicano comunque commissione taker e slippage).
- **Uscita per tempo:** dopo **K = 12 candele 4h (48 h)** dall'ingresso, all'apertura del minuto t_in + 48 h. Motivo: su una
  passeggiata casuale sintetica con stop ~1,4 ATR e target 2R, con K = 12 circa il 65–75% dei trade finisce a stop o target
  (con K = 6 metà finisce per tempo e la regola diventa un'uscita a tempo); 48 h restano «breve termine». Vicini K 6 e 18.
- **Ordine stop/target:** la simulazione è sui minuti, quindi l'ordine dentro una candela 4h è quello dei dati 1m. Se stop e
  target cadono nello stesso minuto, prima lo stop; se una candela 1m apre oltre lo stop si esce all'apertura (peggiore);
  minuti mancanti: lo stop si controlla sul primo minuto disponibile (0 minuti mancanti nei dati).
- **Una posizione per asset e variante:** i setup che arrivano mentre un trade è aperto si ignorano; due setup con la stessa
  barra d'ingresso contano una volta.

## 6. Caso long (failed breakdown)
Stesse regole sui prezzi riflessi: minimo di swing più basso delle ultime 30 candele (escluse le ultime 2) e intatto; sweep
L[t] < livello e C[t] > livello; trigger H[t]; conferma C[t+1] > H[t]; stop L[t] − 0,1 ATR; target +2R; «soffitto» = massimo
di swing più alto sopra C[c] fra [e−30, e−3], spazio ≥ 2,5R. Il codice applica la logica short ai prezzi negati: simmetria
garantita per costruzione (test).

## 7. Conto e costi
- **Rischio 1%** del capitale realizzato all'ingresso; quantità = 1% · capitale / R; nozionale massimo 3× il capitale (se il
  tetto lega, rischio < 1%, contato). Un conto unico da 10.000 $ per BTC + ETH; riportati anche BTC ed ETH separati.
- Commissione taker 0,05% per lato; slippage 0,02% per lato (base), **0,05% (stress)**, anche su stop e target.
- Funding reale per ogni settlement (00, 08, 16 UTC) con la posizione aperta: −verso · tasso · quantità · prezzo d'apertura del
  minuto del settlement (lo short incassa il funding positivo).
- **Drawdown giornaliero:** saldi di fine giornata UTC con i trade aperti valutati alla chiusura delle 23:59 (lordo; costi e
  funding contabilizzati all'uscita).

## 8. Varianti (4; non se ne aggiungono) e famiglia di test
| | Verso | Filtro floor 2,5R | Ruolo |
|---|---|---|---|
| **V1** | short (failed breakout) | sì | la regola dell'autore |
| **V2** | long (failed breakdown) | sì | speculare |
| **V3** | short | no | controllo: quanto aggiunge il filtro |
| **V4** | long | no | controllo |

**Holm m = 4** sui p del placebo (a) di V1–V4, applicato **separatamente in sviluppo e in prova** (lezione 144), ritardo 5,
costi base. I controlli sono nella famiglia: se un controllo «passa» è un risultato, ma non del filtro.

**Placebo (a), ingressi casuali** (≥ 2.000 permutazioni; si usano 2.000): per asset e verso, stesso numero di trade del
campione; barre d'ingresso estratte senza reinserimento fra le barre 4h valide del campione; stesso ritardo; distanza dello
stop in ATR = permutazione delle distanze reali (|apertura − stop| / ATR14 della barra precedente l'ingresso); stesso target
2R, stessa uscita a K, stessi costi e funding. Statistica: R netto medio per trade; p = (1 + #{placebo ≥ osservato}) / 2.001.
**Placebo (b), il filtro aggiunge?** (V1 contro V3, V2 contro V4): n trade estratti a caso fra quelli della variante senza
filtro, stesso campione e ritardo, 2.000 estrazioni; p come sopra; misura, non criterio di passaggio.

**Vicini** (uno alla volta, informativi, mai una scelta): livello N 18 · N 42 · massimo del giorno UTC precedente · massimo
della settimana precedente (lunedì–domenica UTC; per questi due «intatto» = non superato prima nella giornata/settimana in
corso); conferma entro 2 candele; K 6 · K 18; filtro 2,0R · 3,0R (solo V1/V2). V1/V2: 9 vicini, V3/V4: 7.

## 9. Misure riportate (per variante, ritardo e costo; conto unico e per asset)
Capitale finale da 10.000 $, rendimento, CAGR, max drawdown giornaliero, MAR = CAGR/|DD|, trade e trade per anno, win rate,
profit factor netto, R netto medio, quota di trade che toccano il target (e a stop e a tempo), costi e funding medi in R,
tabella per anno, periodi 2021–23 e 2024 → oggi, senza il trade migliore e senza i 3 migliori. Confronti: buy & hold BTC ed
ETH dal 01/01/2021 (1x) e W3.2 in uso (dal 2021 78.474 $, DD −21,1%, WR 92%; da RESEARCH.md, non ricalcolata).

## 10. Criteri di passaggio (tutti obbligatori, per variante; ritardo primario 5 minuti)
- **C1** Rendimento netto > 0 in sviluppo e in prova, costi base, a tutti i ritardi (0, 5, 15); e > 0 in prova con slippage
  stress a ritardo 5.
- **C2** Almeno 50 trade nella prova (BTC + ETH).
- **C3** p del placebo (a) < 0,05 dopo Holm (m = 4) **sia in sviluppo sia in prova**.
- **C4** Rendimento netto > 0 togliendo i 3 trade migliori (per P&L), in sviluppo e in prova.
- **C5** Profit factor netto ≥ 1,2 in sviluppo e in prova.
- **C6** Tabella per anno 2020–2026: togliendo l'anno migliore il rendimento composto resta > 0.
- **C7** Vicini coerenti: segno del rendimento in prova uguale a quello della variante in almeno il 75% dei vicini
  (V1/V2: 7 su 9; V3/V4: 6 su 7).

**Verdetti** (decisi ora):
- **Passa:** C1–C7 → si propone all'utente solo come test su carta (nessuna modifica al tool).
- **Resta ipotesi:** rendimento > 0 e PF ≥ 1,2 in sviluppo e in prova a ritardo 5, C1, C4, C6, ma fallisce per potenza
  (C2 o C3) o per i vicini (C7).
- **Respinta:** tutto il resto, in particolare rendimento ≤ 0 o PF < 1,2 in sviluppo o in prova a ritardo 5.
Il filtro del floor «aggiunge» solo se V1 (V2) è migliore di V3 (V4) in sviluppo e in prova e il placebo (b) ha p < 0,05 in
prova; altrimenti si scrive «il filtro non aggiunge».

## 11. Codice e stato della fase 1
- `fb_engine.py`: barre 4h dai minuti, ATR di Wilder, pivot, livello/sweep/conferma/floor (causali), simulazione 1m con
  costi e funding, conto con valutazione giornaliera, misure, placebo (a) e (b), Holm, generatore sintetico con effetto
  piantato in modo causale.
- `test_fb_engine.py` (unittest, `python3 -I test_fb_engine.py`): 13 test verdi. Fra questi: l'**esempio dell'autore**
  riprodotto al dollaro (livello 51.002, trigger 50.300, stop 51.806, target 45.848, spazio 2,52R, filtro a 3R escluso);
  specchio long; conferma e annullamento; livello intatto; **nessun look-ahead** (prezzi e ATR alterati dopo la conferma non
  cambiano il setup); barre e ATR; stop prima del target nello stesso minuto; gap oltre lo stop; uscita a tempo e ritardo;
  slippage; segno del funding; valutazione giornaliera e DD; una posizione per asset; tetto di leva; Holm.
- `fb_run.py --sintetico`: pipeline completa su 2 asset sintetici (2.525 giorni ciascuno; effetto piantato solo sugli short di
  «BTC»): 18 s con 200 permutazioni. Nessun numero reale.
- `fb_run.py --conteggio`: solo conteggio dei setup sui dati reali (par. 13), scritto in `conteggio_eventi.txt`.
- Uscite della fase 2: `risultati.txt`, `varianti.csv`, `anni.csv`, `placebo.csv`, `vicini.csv`, `verdetti.csv`,
  `trade_V1..V4.csv` (ritardo 5, costi base), poi `README.md`.

## 12. Cose che NON si fanno
Nessuna griglia oltre ai vicini elencati, nessuna variante aggiunta dopo i risultati; deviazioni tecniche in una sezione
«Deviazioni», **un commit per ciascuna, PRIMA di rilanciare** (lezione 144); nessun dato oltre il 30/11/2026; nessun asset
oltre BTC ed ETH; nessun uso della prova per scegliere.

## 13. Numero atteso di trade (conteggio eventi, senza rendimenti)
Eseguito DOPO aver scritto i par. 1–12 e il codice, con `fb_run.py --conteggio` (6 s): conta sweep, conferme e filtro sui dati
reali senza simulare uscite né leggere prezzi successivi all'ingresso (`conteggio_eventi.txt`). Nessuna regola è stata
cambiata dopo il conteggio. Setup per anno, BTC + ETH, prima della regola «una posizione per asset» (che può solo toglierne):

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (11 mesi) | sviluppo | **prova** |
|---|---|---|---|---|---|---|---|---|---|
| Sweep armati, short / long | 68 / 55 | 69 / 59 | 71 / 79 | 80 / 81 | 100 / 67 | 71 / 71 | 69 / 79 | | |
| V3 short confermati | 11 | 8 | 9 | 9 | 21 | 17 | 12 | ~58 | **~29** |
| V4 long confermati | 7 | 15 | 9 | 12 | 12 | 21 | 13 | ~55 | **~34** |
| V1 short con filtro 2,5R | 4 | 3 | 2 | 3 | 7 | 5 | 3 | ~19 | **~8** |
| V2 long con filtro 2,5R | 2 | 3 | 3 | 1 | 5 | 6 | 4 | ~14 | **~10** |
| Vicino «conferma entro 2», short / long | 20 / 11 | 12 / 20 | 20 / 17 | 18 / 17 | 31 / 18 | 23 / 28 | 19 / 15 | | |

Attesa: V1 ~4 trade l'anno, V2 ~3,5, V3/V4 ~12 (BTC + ETH insieme). Solo il 15–20% degli sweep viene confermato dalla candela
successiva e il filtro del floor ne toglie circa due terzi.
**Conseguenza dichiarata ora:** C2 (≥ 50 trade in prova) non è raggiungibile da nessuna variante, quindi il verdetto massimo
possibile è «resta ipotesi». Anche C3 ha poca potenza: con R per trade di deviazione ~1,4R, l'errore della media con 8 trade
è ~0,5R e con 30 trade ~0,26R; un p di Holm < 0,05 richiede circa +1,1R per V1/V2 e +0,6R per V3/V4 sopra il placebo. Controllo
sintetico: un effetto piantato di +1 ATR in 12 ore sugli short di un solo asset (circa +0,5R per trade, ~20–30 trade per
campione) è rilevato in prova (Holm 0,04) ma non in sviluppo (0,54). La fase 2 serve quindi soprattutto a misurare il segno
e la grandezza dopo i costi, non a promuovere.

## 14. Tempi della fase 2
`python3 -I fb_run.py --fase2` dopo il commit di questo file e del codice: circa 1 minuto (sintetico, stesse dimensioni e
2.000 permutazioni: 37 s; caricamento dei dati reali 5 s). Poi README.md e revisione indipendente.
