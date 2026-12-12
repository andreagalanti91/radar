# Assorbimento come setup di breve termine (Grains, @Grains_BTC), BTC ed ETH · PREREGISTRAZIONE (12/12/2026)

Scritto PRIMA di qualsiasi backtest sui dati reali. Da committare insieme a `ab_data.py`, `ab_engine.py`, `ab_run.py`,
`test_ab_engine.py`, `test_ab_data.py`, `dati/` e `conteggio_eventi.txt` prima di lanciare la fase 2 (lezione 132); il lancio
della fase 2 si rifiuta di partire se PREREG e codice non sono committati e invariati. `radar/`, `data/`, `tests/` e
RESEARCH.md restano invariati. In fase 1 il codice è girato solo su dati sintetici (test, tempi, controllo di potenza) e, sui
dati reali, in modalità `--conteggio`: eventi ed esito dell'ordine d'ingresso, senza simulare alcuna uscita (par. 13). Nessun
rendimento sui dati reali è stato calcolato o guardato. La fase 2 non è mai stata lanciata.

## 1. Domanda e origine
Post di Grains dell'11/12/2026: «$120m negative delta on perps at the sweep of my POI with a ladder of passive bids coming in
below to absorb forced selling. $50m of spot sells absorbed near the lows with spot market buyers then stepping in to buy the
dip… A convincing break above $47.4k should get this moving. SL 45.5k», target «level-to-level». Meccanismo: forte vendita
aggressiva sui perp (delta taker molto negativo) mentre il prezzo spazza un minimo recente ma NON scende in proporzione
(ordini passivi che assorbono); poi comprano a mercato sullo spot; ingresso long alla rottura di un livello sopra, stop sotto
il minimo dell'assorbimento. **Domanda:** un bot che esegue questa regola su BTC ed ETH (perp Binance) guadagna dopo costi,
ritardi e funding, più di ingressi casuali con lo stesso rischio e più di un semplice rimbalzo dopo un minimo?

**Perché non è una ripetizione** delle lezioni 98 e 137: la 98 usava una definizione assoluta (volume alto e range stretto) che
non produce eventi e chiedeva una definizione relativa; la 137 guardava un solo minuto di delta e il prezzo a 1–24 ore, senza
sweep né regola d'ingresso. Qui: delta su 60 minuti rispetto ai 30 giorni precedenti, sweep di un minimo, assorbimento
relativo al delta (regressione), ingresso e stop dell'autore, conferma spot come variante separata.

## 2. Aspettativa a priori (dichiarata ora)
Lezioni 78 e 82: nell'intraday su BTC/ETH nessun vantaggio ha retto a costi e ritardi, l'inversione è negativa. Lezione 137:
il delta taker estremo non prevede il prezzo e «non assorbito» si ribalta fra i periodi. Lezione 89: «perp in vendita, spot
che assorbe» è contesto. Lezioni 144 e 145: dopo una spinta c'è al più una lieve prosecuzione; un p basso in pochi trade non
è un vantaggio. **Attesa: tutte le varianti «respinte»; al più «resta ipotesi» per una.** Costo di un giro (0,05% + 0,02%
per lato) = 0,14% del nozionale; con la distanza dello stop misurata sugli ordini eseguiti (par. 13, nessun rendimento) vale
circa 0,05R per l'ingresso alla rottura e 0,10R per l'ingresso immediato: il segnale deve valere più di questo.

## 3. Dati e limiti
Fonte unica https://data.binance.vision (pubblica, nessuna chiave), User-Agent `python-research-client/1.0 (public data
download)`, ogni zip verificato con il suo `.CHECKSUM` (sha256). Cache fuori dal repo (variabile `SQ_CACHE`):
`/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance/`. Nel repo solo
`dati/manifest.csv.gz` (file, sha256, byte) e `dati/qualita.txt`.

| Fonte | Copertura | Nota |
|---|---|---|
| klines 1m PERP USDⓈ-M BTCUSDT, ETHUSDT | 01/2020 → 11/2026, 83 mesi ciascuno, 0 minuti mancanti | zip già in cache (studio 144); riletti per posizione con volume, quote_volume e taker_buy_quote; OHLC identico alla serie degli studi 144–145 |
| klines 1m SPOT BTCUSDT, ETHUSDT | 01/2020 → 11/2026, 166 file, 349 MB, 166 checksum corretti, nessun file mancante | scaricati il 12/12/2026 in `raw/spot/`; 2.325 (BTC) e 2.326 (ETH) minuti mancanti = fermi di Binance, 12 giorni sotto il 95% (2020–21 e 24/03/2023) |
| funding reale ogni 8 h | 01/2020 → 11/2026 | `build/{SYM}_funding.npz` dello studio 144 |

- I file spot dal 01/2025 (23 per asset) hanno i tempi in **microsecondi**: `to_minutes()` li riconosce (soglia 10^14) e la
  costruzione verifica che il primo minuto di ogni file cada nel mese del nome. Le colonne si leggono **per posizione**, con
  o senza intestazione (deviazione 1 della lezione 144). Testato.
- **Delta taker per minuto** ($) = taker_buy_quote − (quote_volume − taker_buy_quote).
- **Limiti dichiarati:** non abbiamo il book né i singoli trade: «assorbimento» qui è una STIMA da delta e prezzo a 1 minuto,
  non la misura di MarketLens (non vediamo i bid passivi); solo Binance, non l'aggregato degli exchange; i 120 M$ e 50 M$ del
  post non sono soglie (la scala cambia nel tempo: si usa lo z-score). Sul perp Binance pubblica candele a volume zero durante
  i fermi (369 BTC, 302 ETH): restano come sono. Un minuto spot mancante nella finestra di conferma esclude l'evento sia dalla
  variante spot sia dal suo controllo.
- **Fine dei dati: 30/11/2026.** Nessun'altra fonte.

## 4. Campioni (il trade appartiene al giorno UTC dell'ingresso)
| Campione | Periodo |
|---|---|
| Sviluppo | 01/02/2020 → 31/12/2024 (gennaio 2020 = riscaldamento dei 30 giorni) |
| **Prova finale** (guardata solo alla fine) | 01/01/2025 → 30/11/2026 |
| Tabella standard dell'utente | 01/01/2021 → 30/11/2026 |
| Robustezza per periodo | 2021–23 e 2024 → 30/11/2026 |

Non c'è ottimizzazione: tutte le soglie sono fissate qui. Sviluppo e prova escono dallo stesso lancio; l'ordine è garantito
dal commit di questo file prima del lancio.

## 5. Definizioni meccaniche (UTC; caso long; lo short è lo specchio, par. 6)
Una decisione all'istante t (multiplo di **15 minuti**) usa solo candele 1m già chiuse (aperte prima di t).
- **Finestra di assorbimento:** i W = **60 minuti** [t − 60, t). Tutti i minuti devono essere presenti.
- **Delta della finestra** D = somma del delta taker PERP dei 60 minuti. **Storia:** le finestre da 60 minuti che finiscono
  fra t − 60 − 30 giorni e t − 60, sulla stessa griglia di 15 minuti (2.880 finestre, nessuna sovrapposta alla finestra
  corrente; servono almeno l'80% valide). z = (D − media) / deviazione standard della storia.
  **Condizione 1: z ≤ −3** (k = 3). Motivo: stessa scala e stesso periodo di riferimento per i due asset e per tutti gli anni.
- **Condizione 2, sweep:** il minimo della finestra è sotto il minimo delle **24 ore** precedenti la finestra
  [t − 60 − 24 h, t − 60) (almeno il 95% dei minuti presenti).
- **Condizione 3, assorbimento (misura primaria: regressione):** sulla stessa storia si stima r = a + b·D (minimi quadrati,
  r = rendimento logaritmico della finestra, dall'apertura del primo minuto alla chiusura dell'ultimo). Rendimento atteso
  r̂ = a + b·D della finestra corrente. Serve b > 0 e r̂ < 0. **Assorbito se r ≥ 0,5 · r̂**: il prezzo è sceso meno della metà
  di quanto quel delta faceva attendere (o è salito). Motivo della scelta: è la traduzione diretta di «non scende in
  proporzione» ed è relativa al delta, come chiede la lezione 98; la misura alternativa «chiusura nella metà alta del range
  della finestra» misura un rimbalzo già avvenuto più che un assorbimento e resta solo come vicino. Limite: la relazione vera
  fra delta e prezzo non è lineare; la soglia 0,5 e i vicini 0,25 / 0,75 servono a vedere quanto conta.
- **Evento** = condizioni 1 + 2 + 3 e ATR valido. **Controllo «sweep senza assorbimento»** = condizioni 1 + 2 con r < 0,5 · r̂.
- **ATR:** ATR 14 di Wilder su candele orarie UTC, valore dell'ultima candela oraria interamente chiusa prima di t.
- **Stop:** minimo della finestra − 0,1 · ATR; fissato alla decisione, non si sposta.
- **Ingresso A (rottura, la regola dell'autore):** ordine stop d'acquisto al **massimo della finestra**, attivo dal minuto
  t + ritardo per **M = 4 ore** da t. Eseguito al livello (o all'apertura del minuto, se apre già sopra), peggiorato dello
  slippage. Se prima dell'esecuzione un minuto tocca lo stop, il setup è **annullato**; dopo 4 ore **scade**. Rottura e stop
  nello stesso minuto: si entra e si esce in perdita (caso peggiore).
- **Ingresso B (subito):** a mercato all'apertura del minuto t + ritardo.
- **Conferma spot (variante separata):** somma del delta taker SPOT dei **15 minuti** dopo la finestra [t, t + 15) **> 0**;
  l'ordine (A) parte a t + 15 + ritardo e vale fino a t + 15 + 4 h. Il suo controllo ha gli stessi tempi con delta spot ≤ 0.
- **Ritardi 0, 1 e 5 minuti (primario 1).** Distanza minima fra prezzo eseguito e stop: **0,5 · ATR**, altrimenti nessun
  trade (contato come «stretto»): evita stop a ridosso del prezzo quando la finestra chiude sul minimo (riguarda l'ingresso B).
- **Target:** prezzo eseguito + **2R** (R = prezzo eseguito − stop). **Uscita per tempo: 24 ore** dall'ingresso, all'apertura
  del minuto. Motivo: è un setup di breve termine; fissata prima di misurare la distanza dello stop. Poiché la distanza
  misurata sugli ordini eseguiti è più larga del previsto (par. 13), una parte dei trade dell'ingresso A uscirà per tempo:
  la quota si riporta; 12 e 48 ore sono vicini di sola uscita.
- **Ordine stop/target** dai dati a 1 minuto; nello stesso minuto prima lo stop; se un minuto apre oltre lo stop si esce
  all'apertura. Nel minuto d'ingresso di A (eseguito a metà candela) vale solo lo stop, il target dal minuto successivo.
- **Una posizione per asset e variante:** mentre un ordine è in attesa o un trade è aperto, i nuovi eventi si ignorano.

## 6. Caso short (assorbimento di acquisti su un massimo)
Specchio esatto: z ≥ +3, massimo della finestra sopra il massimo delle 24 ore precedenti, r̂ > 0 e r ≤ 0,5 · r̂; ingresso alla
rottura del minimo della finestra; stop = massimo + 0,1 ATR; target −2R; conferma spot = delta spot < 0. Il codice usa le
stesse funzioni in coordinate riflesse (test di simmetria su un mercato riflesso).

## 7. Conto e costi
- **Rischio 1%** del capitale realizzato all'ingresso; quantità = 1% · capitale / R; nozionale massimo 3× (se il tetto lega,
  rischio < 1%, contato). Conto unico da 10.000 $ per BTC + ETH; riportati anche BTC ed ETH separati (stessi parametri).
- Commissione taker 0,05% per lato; slippage 0,02% per lato (base), **0,05% (stress)**, anche su stop, target e ordine A.
- Funding reale a ogni settlement con la posizione aperta: −verso · tasso · quantità · apertura del minuto del settlement.
- **Drawdown giornaliero:** saldi di fine giornata UTC con i trade aperti valutati alla chiusura delle 23:59.

## 8. Varianti (6; non se ne aggiungono) e famiglia di test
| | Evento | Ingresso | Ruolo |
|---|---|---|---|
| **V1** | assorbimento long | A, rottura del massimo entro 4 h | **primaria**: la regola dell'autore |
| **V2** | assorbimento long | B, subito | l'assorbimento da solo |
| **V3** | assorbimento long + delta spot > 0 nei 15 minuti dopo | A | con conferma spot |
| **V4** | assorbimento short (speculare) | A, rottura del minimo | speculare |
| **V5** | sweep SENZA assorbimento, long | A | controllo: rimbalzo dopo un minimo |
| **V6** | sweep SENZA assorbimento, long | B | controllo |

Controlli fuori dalla famiglia (servono solo ai placebo del meccanismo, nessun verdetto): **K3** = assorbimento long con
delta spot ≤ 0 nei 15 minuti dopo, ingresso A (complemento di V3); **K4** = sweep del massimo senza assorbimento, short, A.

**Holm m = 6** sui p del placebo (a) di V1–V6, ritardo 1, costi base, **calcolato separatamente in sviluppo e in prova**.
Una variante senza trade resta nella famiglia con p = 1. I controlli V5/V6 sono nella famiglia: se «passano» è un risultato
del rimbalzo dopo un minimo, non dell'assorbimento.

**Placebo (a), ingressi casuali, 2.000 permutazioni:** per ogni trade reale un ingresso a mercato in un istante estratto a
caso (griglia di 15 minuti) dello stesso asset e campione, stesso lato e ritardo, **stessa distanza dello stop in ATR**,
stesso target 2R, stessa uscita a 24 ore, stessi costi e funding. L'istante è estratto **a pari volatilità**: fra i candidati
con ATR/prezzo più vicino a quello del trade (± 1% dei ranghi). Motivo: gli eventi cadono in ore molto volatili; estraendo
fra tutti gli istanti lo stop del placebo sarebbe più stretto in % e i suoi costi in R più alti, a favore della regola. Il p
«senza pari volatilità» si riporta accanto, solo informativo. Statistica: R netto medio; p = (1 + #{placebo ≥ osservato}) /
2.001, a una coda. Gli ingressi casuali non rispettano la regola «una posizione per asset».
**Placebo (b), l'assorbimento aggiunge?** V1 contro V5, V2 contro V6, V4 contro K4: differenza di R netto medio fra i trade
con assorbimento e quelli del controllo, stesso campione; 2.000 permutazioni delle etichette fra i due gruppi; p a una coda.
**Placebo (c), la conferma spot aggiunge?** V3 contro K3, stesso metodo.
Limite dichiarato: eventi assorbiti e non assorbiti possono cadere nello stesso episodio (griglie vicine), quindi i due
gruppi non sono del tutto indipendenti.

**Vicini** (uno alla volta, informativi, mai una scelta). **Contano per il criterio C7** solo quelli che cambiano il segnale
o l'ingresso: k 2,5 · 3,5; sweep 12 h · 48 h; W 30 · 120 minuti; soglia 0,25 · 0,75; misura alternativa (chiusura nella metà
alta del range); griglia 5 minuti; M 2 h · 8 h (solo ingresso A); conferma spot su 60 minuti (solo V3). V1, V4, V5: 12
vicini; V2, V6: 10; V3: 13. **Non contano** (sola uscita, lezione 145): uscita a 12 h · 48 h, target 1,5R · 3R, buffer 0,25 ATR.

## 9. Misure riportate (per variante, ritardo e costo; conto unico e per asset)
Capitale finale da 10.000 $, rendimento, CAGR, max drawdown giornaliero, MAR = CAGR/|DD|, trade e trade per anno, win rate,
profit factor netto, R netto medio, quote a target / stop / tempo, distanza mediana dello stop, costi e funding medi in R,
esiti degli eventi (eseguiti, annullati, scaduti, stretti, occupato), tabella per anno, periodi 2021–23 e 2024 → oggi, senza
il trade migliore e senza i 3 migliori. **Confronti nel RISULTATI:** buy & hold BTC ed ETH dal 01/01/2021 (1x); W3.2 in uso
dal 2021 (78.474 $, DD −21,1%, da RESEARCH.md, non ricalcolata); i migliori delle lezioni 144 (V2 «ride» dello squeeze:
sviluppo +15%, PF 1,28; prova +1%, PF 1,04; respinta) e 145 (V3 failed breakout short: dal 2021 12.073 $, +20,7%, DD −4,9%,
76 trade; resta ipotesi).

## 10. Criteri di passaggio (tutti obbligatori, per variante; ritardo primario 1 minuto)
Come il par. 10 di `research/scalping_squeeze/PREREG.md`, con le correzioni delle lezioni 144 e 145.
- **C1** Rendimento netto > 0 in sviluppo e in prova, costi base, a tutti i ritardi (0, 1, 5); e > 0 in prova con slippage
  stress a ritardo 1.
- **C2** Almeno 50 trade nella prova (BTC + ETH).
- **C3** p del placebo (a) < 0,05 dopo Holm (m = 6) **sia in sviluppo sia in prova**.
- **C4** Rendimento netto > 0 togliendo i 3 trade migliori (per P&L), **in sviluppo e in prova**.
- **C5** Rendimento > 0 e profit factor netto ≥ 1,2 in sviluppo e in prova.
- **C6** Tabella per anno 2020–2026: togliendo l'anno migliore il rendimento composto resta > 0.
- **C7** Vicini: almeno il 75% dei vicini che contano ha **rendimento > 0 e PF ≥ 1,2 in entrambi i campioni** (non per
  segno): V1, V4, V5 9 su 12; V2, V6 8 su 10; V3 10 su 13.
- **C8** Per asset: rendimento netto > 0 per BTC e per ETH separatamente, in sviluppo e in prova (segno coerente).
- **Meccanismo** (V1, V2, V4: placebo b; V3: placebo c): p < 0,05 in sviluppo e in prova.

**Verdetti** (decisi ora):
- **Passa:** C1–C8 e meccanismo → si propone all'utente solo come test su carta (nessuna modifica al tool). Per V5/V6:
  «passa come controllo» (funziona il rimbalzo dopo lo sweep, non l'assorbimento).
- **Resta ipotesi:** C1, C4, C5, C6 e C8, ma manca la potenza (C2 o C3), i vicini (C7) o il meccanismo («il bot guadagna,
  l'assorbimento o lo spot non aggiungono nulla»).
- **Respinta:** tutto il resto, in particolare rendimento ≤ 0 o PF < 1,2 in sviluppo o in prova, o un asset in perdita.
Un Holm < 0,05 nella sola prova con lo sviluppo piatto non è una conferma (lezione 145). Il trade che determina il DD massimo
si riporta; si guarda anche il DD togliendo il miglior trade.

## 11. Codice e stato della fase 1
- `ab_data.py`: scarico dello spot con checksum, lettura per posizione di perp e spot (volume, quote_volume,
  taker_buy_quote), millisecondi e microsecondi, costruzione in cache (`build/{SYM}_abs_perp.npz`, `_abs_spot.npz`), manifest
  e qualità nel repo. `test_ab_data.py`: 10 test verdi (ms/µs, file misto, con e senza intestazione, colonne per posizione,
  delta, unione dei mesi, checksum, percorsi e User-Agent).
- `ab_engine.py`: evento (z-score, sweep, regressione o metà alta), ingressi A e B, conferma spot, simulazione 1m con costi
  e funding, conto con valutazione giornaliera, misure, placebo (a) a pari volatilità, placebo (b)/(c), Holm, generatore
  sintetico. **Cache degli eventi con in chiave l'intera configurazione del segnale** (tutti i 12 parametri, lezione 145);
  nessun'altra cache di risultati.
- `test_ab_engine.py` (unittest, `python3 -I test_ab_engine.py`): 34 test verdi su dati sintetici. Fra questi: episodi
  piantati rilevati e classificati; z-score, regressione, sweep, livello, stop e ATR **ricalcolati a mano** sulle sole
  finestre precedenti; **nessun look-ahead** (prezzi, delta e spot stravolti dopo un istante non cambiano gli eventi
  precedenti); minuto mancante; misura alternativa; **speculare short su mercato riflesso**; chiave della cache per ogni
  parametro; rottura, ritardo, apertura oltre il livello, annullamento, scadenza, rottura e stop nello stesso minuto;
  distanza minima; conferma spot (positiva, negativa, mancante, short); stop prima del target; apertura oltre lo stop; uscita
  a 24 ore; commissioni e slippage; segno del funding; tetto di leva; valutazione giornaliera; una posizione per asset;
  ordine in attesa; conto composto e DD; Holm; placebo.
- `ab_run.py --sintetico`: pipeline completa su 2 asset sintetici (2.526 giorni, 250 assorbimenti e 250 sweep proporzionali
  piantati ciascuno): 53 s con 2.000 permutazioni. Con una deriva piantata dell'1% nelle 6 ore dopo l'assorbimento il placebo
  (a) la riconosce (Holm 0,003 in entrambi i campioni); senza deriva nessuna variante con assorbimento ha p < 0,11; il controllo V6
  ha dato però p 0,007 in sviluppo (Holm 0,04) con un seme: verificato su altri 12 semi, il R lordo medio di V1, V2, V5, V6 è
  fra −0,06 e 0,00 (errore standard 0,03–0,05), quindi era un falso positivo del caso (12 test) e non un errore del motore.
  Promemoria: anche sui dati reali un Holm < 0,05 isolato può essere caso. Nessun numero reale.
- `ab_run.py --conteggio`: solo conteggio sui dati reali (par. 13), scritto in `conteggio_eventi.txt`.
- Il blocco che impedisce la fase 2 senza commit (`git_clean()` in `ab_run.py`) NON è stato provato lanciando la fase 2:
  è la stessa funzione dello studio 145, con l'elenco dei file aggiornato.
- Uscite della fase 2: `risultati.txt`, `varianti.csv`, `anni.csv`, `placebo.csv`, `vicini.csv`, `verdetti.csv`,
  `trade_V1..V6.csv`, `trade_K3.csv`, `trade_K4.csv` (ritardo 1, costi base), poi `RISULTATI.md` e `README.md`.

## 12. Cose che NON si fanno
Nessuna griglia oltre ai vicini elencati; nessuna variante aggiunta dopo i risultati; deviazioni tecniche in una sezione
«Deviazioni», **un commit per ciascuna PRIMA di rilanciare**, e ci si ferma per avvisare (lezione 144); nessun dato oltre il
30/11/2026; nessun asset oltre BTC ed ETH; nessun uso della prova per scegliere; nessuna soglia in dollari presa dal post.

## 13. Conteggio degli eventi (senza rendimenti) e potenza
Ordine dei fatti, per trasparenza: (1) definizioni del par. 5 scritte nel codice; (2) primo conteggio degli eventi per anno
(solo numeri di eventi ed episodi); (3) nessuna soglia cambiata dopo; (4) placebo (a) reso «a pari volatilità» per un motivo
visto sui dati sintetici, non sul conteggio; (5) `ab_run.py --conteggio` (15 s), che riporta anche l'esito dell'ordine
d'ingresso (eseguito, annullato, scaduto) senza simulare uscite; (6) distanza fra prezzo eseguito e stop sugli ordini
eseguiti. L'esito dell'ordine e la distanza dipendono dai prezzi fra l'evento e l'ingresso, ma non sono rendimenti. Si è
vista una cosa sola oltre ai numeri: con delta spot ≤ 0 gli ordini vengono annullati più spesso (K3: 93 annullati su 325
episodi, contro 25 di V3); nessuna regola è stata cambiata per questo.

Punti della griglia con delta oltre 3σ: 2.799 (BTC long), 3.238 (ETH long); con lo sweep 2.100 e 2.234; **assorbiti 270 e 289
(il 13%)**, non assorbiti 1.830 e 1.945. La definizione relativa produce eventi (la lezione 98 ne aveva 6 in 4,7 anni).
Episodi (primo evento di un grappolo, almeno 60 minuti dal precedente) e ordini eseguiti, BTC + ETH, senza la regola «una
posizione per asset» (stima per eccesso):

| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (11 mesi) | sviluppo | **prova** |
|---|---|---|---|---|---|---|---|---|---|
| Episodi di assorbimento long | 51 | 64 | 24 | 33 | 54 | 58 | 41 | 226 | 99 |
| V1 ordini eseguiti | 16 | 26 | 13 | 10 | 16 | 29 | 20 | ~81 | **~49** |
| V2 ordini eseguiti | 48 | 59 | 22 | 33 | 53 | 54 | 38 | ~215 | **~92** |
| V3 ordini eseguiti | 8 | 15 | 12 | 6 | 9 | 18 | 17 | ~50 | **~35** |
| Episodi di assorbimento short | 38 | 8 | 38 | 39 | 34 | 33 | 41 | 157 | 74 |
| V4 ordini eseguiti | 7 | 2 | 11 | 12 | 16 | 6 | 18 | ~48 | **~24** |
| Episodi senza assorbimento, long | 192 | 207 | 217 | 185 | 215 | 188 | 209 | 1.016 | 397 |
| V5 ordini eseguiti | 19 | 20 | 25 | 17 | 22 | 17 | 23 | ~103 | **~40** |
| V6 ordini eseguiti | 121 | 132 | 130 | 151 | 135 | 94 | 125 | ~669 | **~219** |
| K3 / K4 ordini eseguiti | 7 / 22 | 9 / 9 | 1 / 21 | 4 / 14 | 8 / 26 | 11 / 11 | 3 / 22 | ~29 / ~92 | ~14 / ~33 |

Per asset gli episodi long sono 109 + 48 (BTC, sviluppo + prova) e 117 + 51 (ETH); short 78 + 42 e 79 + 32. Dell'ingresso A
(V1) circa il 40% degli episodi viene eseguito, il 33% annullato dallo stop, il 27% scade. Distanza mediana dello stop sugli
ordini eseguiti: V1 2,6% (2,4 ATR), V2 1,35% (1,4 ATR), V4 1,8%, V6 0,9%; costo mediano di un giro 0,05R / 0,10R / 0,08R / 0,15R.

**Conseguenze dichiarate ora:**
- C2 (≥ 50 trade in prova) è raggiungibile solo da V2 e V6; V1 è al limite (~49 per eccesso); **per V3, V4 e V5 il verdetto
  massimo possibile è «resta ipotesi»**, e con ogni probabilità anche per V1.
- Potenza del placebo (a): con una deviazione di R per trade di circa 1,4, l'errore della media è ~0,16R con 81 trade, ~0,20R
  con 49, ~0,10R con 215: un Holm < 0,05 in entrambi i campioni chiede circa +0,5R sopra il placebo per V1 e +0,25–0,35R per V2.
- Potenza dei placebo (b)/(c): errore della differenza ~0,21R (V1 contro V5 in sviluppo), ~0,30R in prova; ~0,33R e ~0,45R
  per V3 contro K3 (solo 29 e 14 trade di controllo). Sul sintetico una differenza vera di +0,2/+0,3R non è stata rilevata
  (p 0,14): il meccanismo si potrà affermare solo se la differenza è grande; un p alto non prova che non aggiunga nulla.
- La fase 2 serve quindi soprattutto a misurare segno e grandezza dopo i costi, non a promuovere.

## 14. Tempi della fase 2
Dopo il commit, un solo lancio di `ab_run.py` in modalità fase 2: circa 2–3 minuti (sintetico con le stesse dimensioni e
2.000 permutazioni: 53 s; sui dati reali V6 ha circa 5 volte i trade del sintetico e il caricamento prende 3 s). Poi
`RISULTATI.md`, `README.md`, testo della lezione e revisione indipendente.
