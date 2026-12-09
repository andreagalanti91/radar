# Scalping sugli short squeeze, BTC ed ETH · PREREGISTRAZIONE (09/12/2026)

Scritto PRIMA di eseguire qualsiasi backtest sui dati reali. Da committare insieme a `sq_data.py`, `sq_engine.py`,
`sq_run.py` e `test_sq_engine.py` prima di lanciare `sq_run.py --fase2` (lezione 132). `radar/`, `data/`, `tests/` e
RESEARCH.md restano invariati. In fase 1 il codice è stato eseguito solo su dati sintetici (test e tempi) e il download su
un mese di prova; nessun rendimento sui dati reali è stato calcolato o guardato.

## 1. Domanda e origine
Analisi esterne del 09/12/2026. Grains: «shorts getting squeezed but forced buys go into new passive short orders, so OI
isn't going down and funding flipped negative; expect an upside wick to take out early shorts, then revert». Chento: spinta
verso l'alto e poi discesa. Meccanismo: nello stesso giorno UTC il prezzo sale con forza, l'open interest sale e il funding
è negativo (o lo è appena diventato). In questo stato:
- **H1 "fade"**: uno short aperto dopo la spinta guadagna entro fine giornata;
- **H2 "ride"**: un long aperto sulla spinta guadagna entro fine giornata.
Bot intraday automatici, flat alle 23:55 UTC, al massimo un trade al giorno per asset.

## 2. Aspettativa a priori (dichiarata ora)
Lezioni 78 e 82: nell'intraday su BTC/ETH nessun vantaggio ha retto a costi e ritardi; l'inversione (funding contrarian
compreso) era negativa ovunque, il momentum su 1h non copriva i costi. Lezioni 141–142: griglia di ritardi e controllo
"senza il migliore" obbligatori. **Attesa: entrambe le ipotesi "respinte".** Costo di un giro (0,05% + 0,02% per lato) =
0,14% del nozionale, circa 0,06–0,08R con lo stop previsto: il segnale deve valere più di questo. H1 e H2 usano gli stessi
ingressi in versi opposti: al lordo dei costi sono quasi speculari, quindi al più una delle due può passare.

## 3. Dati (verificati il 09/12/2026 con liste S3 e 5 file di prova, nessun backtest)
Fonte unica: https://data.binance.vision, futures USDⓈ-M, dati pubblici, nessuna chiave; User-Agent generico
(`python-research-client/1.0 (public data download)`); ogni zip si verifica con il suo `.CHECKSUM` (sha256). Cache fuori
dal repo: `/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache_binance/` (variabile
`SQ_CACHE`). Nel repo solo `dati/manifest.csv.gz` (file, sha256, byte) e `dati/qualita.txt`, più i risultati (< 20 MB).

| Fonte | Copertura reale | Nota |
|---|---|---|
| klines 1m BTCUSDT, ETHUSDT (mensili) | **01/2020 → 11/2026** (83 mesi ciascuno, 155 MB zip) | l'archivio NON parte dal 2019-09/11: il primo file è 2020-01 (giornalieri dal 31/12/2019) |
| fundingRate mensile BTC, ETH | 01/2020 → 11/2026 | settlement 8 h (00, 08, 16 UTC); il mese di dicembre 2026 non è ancora pubblicato |
| metrics giornalieri (OI ogni 5 min) BTC | **01/09/2020** → 08/12/2026, 2.290 file, nessun giorno mancante | il primo campione è 2020-09-01 00:00 |
| metrics giornalieri ETH | **01/12/2021** → 08/12/2026, 1.834 file, nessun giorno mancante | |

Conseguenze, fissate ora:
- **Fine dei dati: 30/11/2026** (ultimo mese con klines e funding mensili). Il funding di dicembre non esiste nell'archivio e
  non si integra da altre fonti.
- L'OI a 5 minuti NON esiste prima del 01/09/2020 (BTC) e del 01/12/2021 (ETH). Le varianti con OI partono da lì, asset per
  asset. Le varianti senza OI (solo prezzo e funding) partono dal 01/02/2020 (30 giorni di riscaldamento per la volatilità) e
  sono dichiarate come varianti separate.
- OI = `sum_open_interest` in unità della moneta (non il valore in $, che sale da solo con il prezzo).

## 4. Campioni
| Campione | Varianti con OI | Varianti senza OI |
|---|---|---|
| Sviluppo | BTC 01/09/2020 → 31/12/2024; ETH 01/12/2021 → 31/12/2024 | BTC ed ETH 01/02/2020 → 31/12/2024 |
| **Prova finale** (mai guardata in sviluppo) | 01/01/2025 → 30/11/2026 | 01/01/2025 → 30/11/2026 |
| Tabella standard dell'utente | 01/01/2021 → 30/11/2026 (ETH dal 01/12/2021) | 01/01/2021 → 30/11/2026 |
| Robustezza per periodo | 2021–23 e 2024 → 30/11/2026 | idem |

Non c'è ottimizzazione: tutte le soglie sono fissate qui. Lo "sviluppo" è un secondo campione di giudizio, non di scelta.
In fase 2 sviluppo e prova escono dallo stesso lancio (l'ordine è garantito dal commit del PREREG prima del lancio).

## 5. Definizioni meccaniche (tutte in UTC; t = istante di decisione, multiplo di 5 minuti)
- **Prezzo noto a t** P(t) = chiusura della candela 1m aperta a t−1m (se manca, l'ultima valida entro 5 minuti, altrimenti
  nessuna decisione).
- **Volatilità** σ1h(D) = deviazione standard dei rendimenti logaritmici orari dei 30 giorni prima del giorno D (almeno 600
  ore valide); σN = σ1h·√(N/1h). Calcolata solo con dati precedenti a D.
- **Spinta**: ln(P(t)/P(t−N)) ≥ k·σN con **N = 4 h, k = 2,0**; la finestra sta tutta nel giorno D, quindi t va da
  D 04:00 a D 19:55 (si decide fino alle 20:00 per lasciare almeno 4 ore di trade). Motivo: un rialzo di 2 σ in 4 ore è
  una spinta insolita per entrambi gli asset con la stessa scala (BTC ~1,2% di σ4h, ETH ~1,6%).
- **OI in aumento**: OI(t−5m)/OI(t−5m−N) − 1 > 0, dove OI(x) = ultimo campione con ora ≤ x e non più vecchio di 15 minuti
  (altrimenti condizione falsa). Il ritardo di un campione evita che il valore etichettato a t sia già futuro. Soglia 0:
  è l'ipotesi letterale ("OI isn't going down").
- **Funding**: tasso dell'ultimo settlement con ora ≤ t − 1m (settlement già avvenuto) **≤ 0**. Include il caso "passato da
  > 0 a ≤ 0". Il funding futuro o stimato non si usa mai nella decisione.
- **Stato squeeze** = spinta ∧ OI in aumento ∧ funding ≤ 0. **Trigger** = primo t del giorno con lo stato vero. Un trade al
  giorno per asset.
- **Giorno valido**: almeno 95% dei minuti presenti e σ1h valida; altrimenti nessun trade (e il giorno non entra nel placebo).

## 6. Regole dei bot
- **Ingresso**: all'apertura della candela 1m che inizia a t + ritardo, **ritardi 0, 1 e 5 minuti** (primario: 1 minuto).
  H1 short, H2 long, al prezzo d'apertura peggiorato dello slippage.
- **Stop**: a 1,5·σ4h dal prezzo eseguito (in log), controllato sui massimi/minimi 1m dalla candela d'ingresso; se una
  candela apre oltre lo stop si esce all'apertura (peggiore). Motivo: lascia spazio allo "stoppino" atteso da Grains.
- **Target**: nessuno (l'ipotesi riguarda la fine della giornata; lezione 82: i target vicini tagliano i vincenti).
  Target a 2R solo come vicino informativo.
- **Uscita forzata**: all'apertura della candela delle 23:55 UTC. La posizione non attraversa mai il settlement delle 00:00.
- **Rischio**: 1% del capitale realizzato al momento dell'ingresso; quantità = 1% · capitale / |ingresso − stop|.
  Nozionale massimo 3× il capitale (se il tetto lega, il rischio è < 1%: contato in `qualita`). Nessun'altra leva.
- **Portafoglio**: un solo conto da 10.000 $ per BTC + ETH (trade dei due asset anche nello stesso giorno, ciascuno con l'1%);
  riportati anche i conti separati per asset (10.000 $ ciascuno), stessi parametri.

## 7. Costi
Commissione taker 0,05% per lato sul nozionale; slippage 0,02% per lato nel caso base, **0,05% nello stress** (anche sugli
stop). Funding reale pagato o incassato per ogni settlement (08:00, 16:00) in cui la posizione è aperta: pagamento =
−verso · tasso · quantità · prezzo d'apertura della candela del settlement (long paga se tasso > 0). Nello stato squeeze il
funding è ≤ 0: lo short di H1 tende a pagarlo, il long di H2 a incassarlo.

## 8. Varianti (6; non se ne aggiungono altre) e famiglia di test
| | Condizione del giorno | Bot | Periodo |
|---|---|---|---|
| **V1** | spinta + OI in aumento + funding ≤ 0 | H1 fade (short) | con OI |
| **V2** | spinta + OI in aumento + funding ≤ 0 | H2 ride (long) | con OI |
| **V3** | spinta + funding ≤ 0 (senza OI) | H1 fade | senza OI, dal 2020 |
| **V4** | spinta + funding ≤ 0 (senza OI) | H2 ride | senza OI, dal 2020 |
| **V5** | solo spinta (controllo "giorni di rialzo") | H1 fade | con OI e anche dal 2020 |
| **V6** | solo spinta (controllo) | H2 ride | con OI e anche dal 2020 |

**Holm m = 6** sui p del placebo (a) di V1–V6, nella prova finale, ritardo 1 minuto, costi base (V5/V6 sul periodo con OI).
Anche i controlli sono nella famiglia: se un controllo "passa" è un risultato, ma non del meccanismo squeeze.

**Placebo (a), giorni a caso** (richiesto): stesso numero di trade per asset, giorni estratti senza reinserimento fra i
giorni validi dello stesso campione e asset, orari di trigger = permutazione degli orari reali dell'asset, stesso verso e
stesse regole (σ del giorno estratto); 2.000 permutazioni, statistica = R netto medio per trade; p = (1 + #{placebo ≥
osservato}) / 2.001, a una coda.
**Placebo (b), la condizione aggiunge?**: per V1–V4, estrazioni casuali (2.000, senza reinserimento) di n trade dal
controllo dello stesso verso, stesso campione e stesso ritardo (V1/V2 contro V5/V6 sul periodo con OI; V3/V4 contro V5/V6
dal 2020); p come sopra, senza correzione (è un criterio del meccanismo, non della famiglia).

**Vicini** (uno alla volta, solo informativi, mai una scelta): k 1,5 · 2,5; N 2 h · 8 h (decisioni da D+N); stop 1,0 ·
2,0 σ4h; soglia OI > +1%; target 2R; funding "appena girato" (ultimo ≤ 0 e precedente > 0). Coerenza: segno del rendimento
netto nella prova uguale a quello della variante principale in almeno il 75% dei vicini applicabili (V1/V2: 9 vicini, ne
servono 7; V3/V4 senza la soglia OI: 8, ne servono 6; V5/V6 senza OI e funding: 7, ne servono 6). Con N = 2 h le decisioni
partono alle 02:00, con N = 8 h alle 08:00; lo stop resta sempre in σ4h.

## 9. Misure riportate (per ogni variante, ritardo e costo; portafoglio e per asset)
Capitale finale da 10.000 $, rendimento, CAGR, max drawdown sui saldi giornalieri (flat ogni sera, quindi realizzato),
trade, win rate, profit factor netto, R netto medio, MAR = CAGR/|DD|, tabella per anno. Confronti: buy & hold BTC ed ETH
(1x, dal primo giorno del campione e dal 01/01/2021) e la strategia in uso W3.2 dal 2021 (78.474 $, DD −21,1%, da
RESEARCH.md, non ricalcolata).

## 10. Criteri di passaggio (tutti obbligatori, per variante)
- **C1** Rendimento netto > 0 in sviluppo e in prova, costi base, a tutti i ritardi (0, 1, 5 min); in più > 0 nella prova
  con slippage stress a ritardo 1.
- **C2** Almeno 50 trade nella prova (BTC + ETH).
- **C3** p del placebo (a) < 0,05 dopo Holm (m = 6), prova, ritardo 1.
- **C4** Rendimento netto > 0 togliendo i 3 trade migliori (per P&L), in sviluppo e in prova, ritardo 1. Il trade che
  determina il DD massimo si riporta (inizio, fine, peso); poiché qui il DD è fatto di perdite, toglierlo migliora il
  risultato e non può salvare un criterio: si guarda anche il DD togliendo il miglior trade.
- **C5** Profit factor netto ≥ 1,2 in sviluppo e in prova, ritardo 1.
- **C6** Tabella per anno; togliendo l'anno migliore il rendimento composto sviluppo + prova resta > 0.
- **Meccanismo** (solo V1–V4): placebo (b) p < 0,05.

**Verdetti** (decisi ora):
- **Passa**: C1–C6 e meccanismo → si propone all'utente solo come test su carta (nessuna modifica al tool).
- **Resta ipotesi**: rendimento > 0 e PF ≥ 1,2 in sviluppo e in prova a ritardo 1, ma fallisce solo per potenza (C2 o C3)
  o per il meccanismo (b); oppure passa C1–C6 ma non (b) ("il bot guadagna, lo squeeze non aggiunge nulla").
- **Respinta**: tutto il resto, in particolare rendimento ≤ 0 nella prova o nello sviluppo a ritardo 1, o PF < 1,2.

## 11. Codice e stato della fase 1
- `sq_data.py`: scarico con checksum e costruzione in cache (`build/{SYM}_1m.npz`, `_funding.npz`, `_oi.npz`); nel repo
  solo `dati/manifest.csv.gz` e `dati/qualita.txt`. Provato solo su un mese (`--prova 2024-05`, 9 s): 0 minuti mancanti,
  OI 288 campioni al giorno, funding sulla griglia di 8 h. Corretto in fase 1 un errore di conversione dell'ora dell'OI
  (pandas 3 non restituisce nanosecondi con `astype("int64")`), trovato proprio con questa prova.
- `sq_engine.py`: stato, trigger, simulazione 1m, costi, funding, conto, misure, placebo, Holm, generatore sintetico.
- `test_sq_engine.py` (unittest, `python3 -I test_sq_engine.py`): 10 test su dati sintetici, tutti verdi (nessun
  look-ahead su prezzo/OI/funding dopo la decisione, σ solo dai giorni precedenti, uscita 23:55, ritardo, commissioni,
  stop con gap, segno del funding, tetto di leva, conto composto e DD, Holm, un trade al giorno).
- `sq_run.py --sintetico`: l'intera pipeline su 2.525 giorni sintetici per asset con 120 spinte "momentum" piantate:
  31 s con 200 permutazioni (stima con 2.000: ~4 min); il placebo riconosce l'effetto piantato (controllo di potenza),
  nessun numero sui dati reali. `sq_run.py --fase2` gira solo dopo il commit di questo file.
- Uscite della fase 2: `risultati.txt`, `varianti.csv`, `anni.csv`, `placebo.csv`, `vicini.csv`, `verdetti.csv`,
  `trade_V1..V6.csv` (ritardo 1, costi base), poi `README.md`.

## 12. Cose che NON si fanno
Nessuna griglia di soglie oltre ai vicini elencati, nessuna variante aggiunta dopo aver visto i risultati (eventuali
deviazioni tecniche si scrivono in una sezione "Deviazioni" e si committano PRIMA di rilanciare), nessun uso del funding
stimato o futuro, nessun dato oltre il 30/11/2026, nessun asset oltre BTC ed ETH.
