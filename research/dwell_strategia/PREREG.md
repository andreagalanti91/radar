# Strategia propria dai Dwell Levels, BTC ed ETH perp · PREREGISTRAZIONE (16/12/2026)

Scritto PRIMA di qualsiasi backtest sui dati reali (protocollo della lezione 132, fase 1). Da committare insieme a `ds_levels.py`,
`ds_engine.py`, `ds_run.py` e `test_ds.py` prima di lanciare la fase 2. `--fase2` si rifiuta di partire se uno di questi file, o
`research/dwell_levels/dl_levels.py` e `dl_engine.py` (importati), non è tracciato da git o ha modifiche non committate.
`radar/`, `data/`, `tests/`, RESEARCH.md e la cache dei dati restano invariati.
In fase 1 il codice è girato solo su dati sintetici (test, potenza, tempi, prova della pipeline) e, dopo aver scritto i par.
1–15, sui dati reali in modalità `--conteggio` (par. 16): conta livelli, zone e ingressi senza simulare alcuna uscita. Nessun
rendimento, R o esito sui dati reali è stato calcolato o guardato.

## 1. Domanda
Richiesta dell'utente (16/12/2026): «Dobbiamo formare una nostra strategia partendo dai dwell level. Studiamo un algoritmo
profittevole, compariamolo e analizziamo i dati.» Nessuna imitazione di trade di terzi: la famiglia di regole è fissata qui.
**Domanda:** una regola meccanica che usa i livelli di permanenza (tempo e volume al prezzo) come supporti e resistenze — a 10
giorni o come zone storiche — guadagna su BTC ed ETH perp (Binance, 1 minuto), dopo costi, funding e ritardi, più degli stessi
ingressi su livelli casuali e più di ingressi casuali con la stessa geometria, in sviluppo E in prova? E aggiunge qualcosa a
W3.2 (correlazione, combinazione)?

## 2. Attesa a priori (dichiarata ora): «respinta» per tutte le varianti
- Lezione 149: i livelli a 10 giorni con conferma di prezzo («da livello a livello») hanno R lordo circa 0 in sviluppo e
  negativo in prova, 6/6 respinte; il vantaggio sui livelli spostati in sviluppo (+0,09R, 1,4 errori standard) non si ripete.
- Lezione 140: picchi TPO, POC/VAH/VAL, struttura, numeri tondi tengono il 38–46% dei test, quanto livelli casuali; «livello +
  conferma di prezzo» chiusa su base oraria, da riaprire solo con un'informazione diversa dal prezzo (flusso, posizionamento).
- Lezione 145: rifiuto di un livello con stop oltre e target a R fissi respinto; il lato long perde ovunque.
- Lezioni 78, 82, 144–148: nessun vantaggio intraday dopo costi e ritardi; flusso taker e OI non aggiungono nulla a 1–24 ore.
Cose nuove rispetto alla lezione 149: l'ordine fermo al livello senza conferma (V7 proposta dalla revisione), la rottura, le
zone storiche (memoria lunga invece di 10 giorni), il filtro di tendenza settimanale di W3.2 e un filtro di posizionamento perp
(funding e OI: l'«informazione diversa dal prezzo» chiesta dalla lezione 140). Nessuna di queste ha un motivo forte per
funzionare: **attesa «respinta» per tutte le 18 varianti**; le più plausibili sono quelle con filtro T (che però ereditano la
direzione di W3.2 e vanno giudicate contro placebo con lo stesso filtro, par. 9).

## 3. Dati (sola lettura)
- Cache della sessione (`DS_CACHE`, predefinita `.../scratchpad/cache_binance`), costruita dagli studi squeeze, assorbimento e
  dwell_levels da data.binance.vision: `build/{SYM}_abs_perp.npz` (BTCUSDT ed ETHUSDT perp UM, 1m, 01/01/2020 → 30/11/2026,
  3.637.440 minuti per asset, completi), `build/{SYM}_funding.npz` (funding reale ogni 8 h), `build/{SYM}_oi.npz` (open interest
  a 5 minuti dalle metrics Binance: **BTC dal 01/09/2020, ETH dal 01/12/2021**), `dl_build/` (livelli L10 già calcolati dallo
  studio precedente: si leggono, non si riscrivono). Livelli mancanti: calcolati e salvati in `scratchpad/ds_build/`.
- Tendenza settimanale: `data/spot.csv` (BTC) e `data/eth_spot.csv` (ETH) del repo, chiusure giornaliere spot Binance dal
  01/09/2019, troncate al 30/11/2026: sono i dati da cui W3.2 calcola il regime.
- W3.2 per il confronto: `radar.weekly.simulate` su `radar.features.build_features(data/)` fino al 30/11/2026 (sola lettura,
  come research/w32_ufficiale), più il controllo contro `research/w32_ufficiale/equity_dal2021.csv`.
- Candele 15m UTC dai minuti come in research/dwell_levels (PREREG par. 3): valide con almeno 14 minuti su 15; ATR14 di
  Wilder sulle candele 15m. Le impronte (dimensione e sha256) di tutti i file usati finiscono in `risultati.txt`.

## 4. Livelli (due fonti, entrambe causali)
**L10** = la definizione di research/dwell_levels/PREREG.md par. 4 (`dl_levels.LevelCfg()`, importata): picchi del profilo
0,5·TPO + 0,5·VP su fasce logaritmiche dello 0,1%, candele 15m chiuse dei 10 giorni prima della mezzanotte UTC, picco su ±0,5%
sopra il 70° percentile e non piatto, distanza minima 1%; un ricalcolo al giorno, fissi per tutto il giorno UTC. Identica a
`radar/dwell_levels.py` (verificata nella revisione della lezione 149) e al Grafico.

**LS40** (zone storiche, `ds_levels.zone_giornaliere`, primaria con soglia 40; vicini LS20 e LS80):
1. Fascia logaritmica fissa dell'1%: k = floor(ln p / ln 1,01) (la stessa di `radar/dwell_levels.zone_storiche`).
2. Per il giorno d: per ogni fascia, n = numero di giorni d' < d (da inizio dati, gennaio 2020, fino al giorno PRECEDENTE) in cui
   un livello L10 del giorno d' cadeva nella fascia (due livelli L10 dello stesso giorno non possono cadere nella stessa fascia:
   distano almeno l'1%).
3. Prezzo della zona = mediana dei prezzi giornalieri dei livelli L10 della fascia, con la regola di `zone_storiche` (prezzi
   ordinati, primo con 2·cumulata ≥ n; con segmenti di un giorno coincide con la mediana pesata per giorni del Grafico: test
   `test_zone_come_grafico`).
4. Zone candidate: fasce con n ≥ 40. **Unione per la strategia:** per n decrescente (a parità, prezzo più basso prima) si tiene
   una zona se dista almeno l'1% in log da tutte quelle già tenute. Livelli del giorno = zone tenute, in ordine crescente.
5. Le zone valgono per tutto il giorno d e usano solo i livelli L10 dei giorni precedenti, a loro volta calcolati con candele
   chiuse prima della propria mezzanotte: nessun dato futuro (test `test_zone_causali`, `test_nessun_look_ahead`).
Differenze dichiarate dal Grafico: il Grafico attribuisce i giorni di un segmento alla fascia del suo prezzo finale e non unisce
le fasce vicine (mostra tutte le fasce con ≥ 20 giorni); qui ogni giorno conta nella fascia del livello di quel giorno e le zone
a meno dell'1% si uniscono, perché due «livelli» a 0,2% l'uno dall'altro non danno né stop né target sensati.
Conseguenze note: nel 2020 le zone si formano solo dopo 40 giorni di storia; in territorio mai visto (nuovi massimi) non c'è un
livello sopra il prezzo, quindi niente long R-ord/B e niente short R-ord verso l'alto (manca il target o lo stop).

## 5. Ingressi (long e short simmetrici; parametri in `DsCfg()`)
**R-ord — ordine fermo al livello** (la V7 proposta dalla revisione della lezione 149). Per ogni giorno UTC con i suoi livelli e
ogni cella [S, U] fra due livelli adiacenti:
- l'ordine long limite a S (target U) e l'ordine short limite a U (target S) si **armano** a ogni minuto la cui chiusura è in
  [S·(1 + 0,1%), U·(1 − 0,1%)] (il prezzo arriva al livello da almeno lo 0,1% dall'altra parte); un ordine armato alla chiusura
  del minuto a è attivo dal minuto a + 1 + ritardo;
- il long si **cancella** se un minuto dopo l'armamento tocca il target (massimo ≥ U), lo short se tocca S (minimo ≤ S); tutto
  si cancella a fine giorno UTC (i livelli cambiano); dopo una cancellazione l'ordine si riarma con una nuova chiusura nella
  fascia interna;
- **esecuzione** al primo minuto attivo con minimo < S (long; short: massimo > U), **al prezzo del livello** (o all'apertura del
  minuto se è già oltre il livello), commissione maker 0,02%, nessuno slippage d'ingresso; un'esecuzione per episodio di
  armamento (la successiva richiede un armamento dopo il minuto dell'esecuzione); long e short nello stesso minuto: ambigui,
  scartati;
- **stop** = livello ∓ 3 · ATR14 15m dell'ultima barra chiusa prima dell'esecuzione (circa la metà della distanza mediana fra
  livelli adiacenti, 2,1%, così lo stop resta dentro la cella successiva e i costi restano sotto 0,1R); **target** = l'altro
  livello della cella (il livello successivo); nel minuto dell'esecuzione si controlla solo lo stop (se tocca: stop; il
  target nello stesso minuto non conta); poi stop prima del target nello stesso minuto;
- con la posizione aperta non ci sono ordini (un'esecuzione con armamento precedente all'uscita è «occupato»); se il filtro è
  spento al minuto dell'esecuzione l'ordine non c'è e l'episodio finisce senza trade.

**R-conf — rimbalzo con conferma** = V1 di research/dwell_levels (PREREG par. 5–6, `dl_engine.scan` e `run_variant` importati,
identici: test `test_conf_identico_a_V1`): 4 chiusure 15m dal lato di partenza oltre lo 0,1%, tocco e chiusura della stessa
candela dal lato di partenza, ingresso a mercato all'apertura della barra dopo + ritardo; stop oltre il livello successivo
± 0,1 ATR; target il primo livello oltre la chiusura; filtro RR(T1) ≥ 1,5.

**B — rottura con prosecuzione** (`scan_rotture`): barra 15m b con chiusura ≥ L + 1,0 · ATR14[b] (long), almeno una delle 4
chiusure precedenti < L e tutte < L + 1,0 · ATR14[b] (è la prima chiusura oltre la soglia e il prezzo veniva da sotto il
livello); short speculare; più livelli nella stessa barra: il più lontano; long e short nella stessa barra: ambigui. Ingresso a
mercato all'apertura della barra dopo + ritardo. **Target** = primo livello oltre la chiusura di decisione; **stop di rientro** =
prima chiusura 15m dall'altra parte di L (barre dalla b + 1), uscita all'apertura del minuto (barra + 1) · 15 + ritardo;
**stop duro** (anche per il dimensionamento) = livello precedente dall'altra parte di L ∓ 0,1 ATR; senza target o senza livello
precedente: nessun trade.

**Comuni a tutti:** uscita per tempo dopo 192 barre 15m (48 h) all'apertura del minuto; stop e target sui minuti (stesso
minuto: prima lo stop; apertura oltre lo stop: uscita all'apertura; target come limite ma con commissione taker e slippage,
prudente); una posizione per asset e variante; un trade per livello (±0,5%) ogni 24 ore; tolleranze e finestre di
avvicinamento fisse.

## 6. Filtri
- **0** — nessuno.
- **T** — tendenza settimanale di W3.2 (`radar/weekly.py`, `weekly_bars`: candele W-SUN delle chiusure giornaliere spot;
  rialzista = chiusura > SMA40 ed EMA20 in salita; ribassista = chiusura < SMA40, SMA40 sotto quella di 4 settimane prima ed
  EMA20 in calo; altrimenti neutra). La tendenza della settimana chiusa la domenica S vale per i giorni S+1 … S+7: un giorno usa
  l'ultima domenica PRIMA di sé (test `test_regime_come_radar`, confronto diretto con `weekly_bars`). Long solo con tendenza
  rialzista, short solo con ribassista; neutra: nessun trade. ETH usa la sua serie spot, come W3.2 su ETH. Con 40 settimane di
  riscaldamento dal 01/09/2019 la tendenza esiste da giugno 2020.
- **F** — posizionamento perp alla decisione (minuto t; R-ord: minuto dell'esecuzione; R-conf e B: chiusura della barra):
  fdev = media degli ultimi 3 funding regolati (≤ t) − media degli ultimi 90 (30 giorni); dOI = OI(t − 5′) / OI(t − 5′ − 24 h) − 1
  con l'ultimo campione a 5 minuti non successivo a ciascun istante e al massimo 60 minuti prima. **Folla** = segno(fdev) se
  dOI > 0 (leva nuova dal lato che paga più del solito), altrimenti 0. **Rimbalzo (R-ord, R-conf):** solo contro la folla
  (long se folla = −1, short se folla = +1). **Rottura (B):** solo con la folla (long se +1, short se −1). Un solo segno per
  ciascuna grandezza, nessuna soglia stimata. Dato mancante (OI prima del 01/09/2020 per BTC e del 01/12/2021 per ETH): nessun
  trade. Il funding si confronta con la propria media a 30 giorni e non con lo 0,01% perché la quota sopra/sotto 0,01% cambia
  con il regime (2025–26: 83–95% dei settlement sotto).

## 7. Conto e costi (come research/dwell_levels, con le differenze dichiarate)
Rischio 1% del capitale realizzato all'ingresso, quantità = 1% · capitale / |ingresso − stop|, nozionale massimo 3× (riportato
anche il conto con **nozionale massimo 1×**, dal 2021). Un conto unico da 10.000 $ per BTC + ETH; BTC ed ETH separati.
Commissione taker 0,05% per lato; **maker 0,02% sull'ingresso di R-ord** (differenza dichiarata: è un ordine limite);
slippage 0,02% per lato sulle esecuzioni a mercato, stop, target e rientri (base), **0,05% (stress)**; nello stress R-ord si
esegue solo se il prezzo passa il livello dello 0,05%. Funding reale a ogni settlement con la posizione aperta. Drawdown
giornaliero sui saldi di fine giornata UTC con i trade aperti valutati alla chiusura. MAR = CAGR / |DD giornaliero|, come lo
studio precedente. R lordo = movimento di prezzo fra ingresso grezzo e uscita grezza in unità di rischio, prima di costi e
funding.

## 8. Campioni (il trade appartiene al giorno UTC dell'ingresso)
| Campione | Periodo |
|---|---|
| Sviluppo | 01/02/2020 → 31/12/2024 |
| **Prova** | 01/01/2025 → 30/11/2026 |
| Tabella dell'utente | 01/01/2021 → 30/11/2026 |
| Robustezza | 2021–23 e 01/01/2024 → 30/11/2026; per anno 2020–2026 |
Stessi parametri su BTC ed ETH, nessuna ottimizzazione. Sviluppo e prova escono dallo stesso lancio.

## 9. Varianti (18; non se ne aggiungono), placebo e Holm
Varianti primarie = 2 fonti × 3 ingressi × 3 filtri, nome `fonte-ingresso-filtro`:
| | Nessun filtro (0) | Tendenza W3.2 (T) | Flusso perp (F) |
|---|---|---|---|
| L10, R-ord | L10-Ro-0 | L10-Ro-T | L10-Ro-F |
| L10, R-conf | L10-Rc-0 (= V1 lezione 149) | L10-Rc-T | L10-Rc-F |
| L10, B | L10-B-0 | L10-B-T | L10-B-F |
| LS40, R-ord | LS40-Ro-0 | LS40-Ro-T | LS40-Ro-F |
| LS40, R-conf | LS40-Rc-0 | LS40-Rc-T | LS40-Rc-F |
| LS40, B | LS40-B-0 | LS40-B-T | LS40-B-F |
L10-Rc-0 ripete V1 della lezione 149 con i nuovi placebo: serve da ancora (deve tornare −12,0% / −23,3% a ritardo 1).

**Placebo (a), livelli casuali** (B = 500): per ogni giorno e asset, stesso numero di livelli della fonte, uniformi in
log-prezzo sull'intervallo [minimo, massimo] della finestra della fonte (L10: candele 15m dei 10 giorni prima del giorno; LS:
tutte le candele 15m da inizio dati al giorno precedente), con la stessa distanza minima dell'1% (uniformi sulle configurazioni
ammesse), estratti indipendentemente ogni giorno; poi tutta la regola (ingressi, filtri, uscite, costi) a ritardo 1, costi
base. Correzione della lezione 149: i livelli casuali coprono TUTTO l'intervallo, non solo i tratti fra i picchi.
**Placebo (b), ingressi casuali con la stessa frequenza e geometria** (B = 1.000): per ogni trade reale una barra 15m estratta
fra quelle dello stesso asset, campione e lato con volatilità ATR15/prezzo vicina (±1% dei ranghi) **e con lo stesso filtro
ammesso** (T: stessa tendenza; F: stessa folla richiesta); ingresso all'apertura del minuto (b + 1)·15 + 1; stop, target (e
livello di rientro per B) alle stesse distanze in % dal prezzo d'ingresso; stessi costi dell'ingresso (R-ord: maker e nessuno
slippage d'ingresso), stessa uscita per tempo. Un ingresso casuale per trade reale = stessa frequenza; la durata deriva dalla
stessa geometria (durata media riportata in `placebo.csv`).
Statistica: R netto medio per trade, BTC + ETH, per campione; p = (1 + #{placebo ≥ osservato o non definito}) / (B + 1).
**Holm m = 18** (tutte le varianti) in ciascuna delle 4 famiglie (placebo a/b × sviluppo/prova), anche nello sviluppo
(lezione 144); C3 le richiede tutte e quattro. Con B = 500 il p minimo è 0,002 e il p di Holm minimo 0,036.

**Vicini** (uno alla volta, ritardo 1, costi base, sviluppo e prova). **Indipendenti** (cambiano livelli o ingressi):
- livelli L10 (per le 9 varianti L10): finestra 5 e 30 giorni; distanza minima 2% (cooldown ±1%);
- livelli LS (per le 9 varianti LS40): soglia 20 e 80 giorni (LS20, LS80); unione al 2% (cooldown ±1%);
- R-ord: armamento allo 0,2%; R-conf: tolleranza 0,2%, rifiuto entro 2 candele, avvicinamento 8 candele; B: soglia 0,5 e 2,0
  ATR, avvicinamento 8 candele.
Totale indipendenti: 4 per le varianti R-ord, 6 per R-conf e B. **Solo uscita** (riportati, non contano, lezione 145): stop
R-ord a 2 e 5 ATR.

## 10. Criteri (tutti obbligatori, per variante; ritardo primario 1 minuto, costi base)
- **C1** Rendimento netto > 0 in sviluppo e in prova a tutti i ritardi (0, 1, 5) e > 0 in prova con lo stress.
- **C2** Almeno 50 trade in prova (BTC + ETH).
- **C3** p di Holm < 0,05 per il placebo (a) E per il placebo (b), in sviluppo E in prova.
- **C4** Rendimento netto > 0 togliendo i 3 trade migliori (per P&L), in sviluppo e in prova.
- **C5** Profit factor netto ≥ 1,1 in sviluppo e in prova.
- **C6** Togliendo l'anno migliore (2020–2026) il rendimento composto resta > 0.
- **C7** BTC ed ETH separati: rendimento > 0 e PF ≥ 1,1 in sviluppo e in prova.
- **C8** Almeno il 75% dei vicini indipendenti con rendimento > 0 E PF ≥ 1,1 in ENTRAMBI i campioni.
- **C9** Potenza: errore standard dell'R netto medio in prova ≤ 0,10R (un effetto di +0,2R è almeno a 2 errori standard).
Sempre riportati accanto: WR, **R lordo** e R netto medio **con errore standard** (lezioni 148–149), costi e funding in R,
distanza mediana dello stop, quota a target / stop / tempo / rientro, durata media, senza il trade migliore e senza i 3 migliori,
periodi 2021–23 / 2024–oggi, tabella per anno, BTC ed ETH, ritardi 0/1/5, stress, conto a 1×.
**Verdetti** (decisi ora):
- **Passa:** C1–C9 → si propone all'utente solo un registro su carta (nessuna modifica al tool né a W3.2).
- **Resta ipotesi:** rendimento > 0 e PF ≥ 1,1 in sviluppo e in prova, C1, C4, C6, C7, ma fallisce C2, C3, C8 o C9.
- **Respinta:** tutto il resto.
**Cosa aggiunge** (`aggiunte.csv`): T o F «aggiungono» a una coppia fonte-ingresso solo se la variante filtrata batte quella
senza filtro per R netto E rendimento in sviluppo E in prova; LS40 «aggiunge» solo se batte L10 a parità di ingresso e filtro,
negli stessi termini. Un segno si interpreta solo se la differenza supera 2 errori standard (lezione 149).

## 11. Confronti (dal 01/01/2021, 10.000 $, stessi giorni)
- Buy & hold BTC ed ETH 1x sulle chiusure del perp, senza costi.
- **W3.2** ricostruita con `radar.weekly.simulate` (BTC, ETH, e BTC + ETH 50/50 senza ribilanciamento), dati di data/ fino al
  30/11/2026; scarto massimo contro l'equity ufficiale di BTC (fino al 24/11/2026) riportato (atteso: decine di dollari, per le
  revisioni dei dati).
- Placebo (a) e (b) come sopra (mediane in `placebo.csv`).
- Per ogni variante: correlazione dei rendimenti giornalieri e settimanali con W3.2 BTC e conto combinato 50/50 (5.000 $ nella
  variante, 5.000 $ in W3.2 BTC, nessun ribilanciamento): capitale finale, rendimento, DD giornaliero, MAR. **Si interpreta
  solo per le varianti che passano o restano ipotesi**; per le altre è riportato ma non commentato.
- Lezione 149, V1 (7.498 $ dal 2021) e W3.2 dalle schede (BTC 84.820 $ al 24/11/2026) come riferimento testuale.

## 12. Potenza (sintetico, `ds_run.py --sintetico`, prima dei dati reali)
Generatore di dl_engine con gli stoppini indipendenti a 1 minuto azzerati (`E.WICK = 0`: nella lezione 149 davano agli ordini
limite un lordo positivo anche senza effetto), funding e OI casuali indipendenti dal prezzo, tendenza dalle chiusure sintetiche;
2 asset × 700 giorni, mercato **nullo** (passeggiata casuale) e mercato **con effetto** (livelli nascosti ogni 3%, appiccicosi e
riflettenti con probabilità 0,99). Trade necessari per distinguere ±0,1R e ±0,2R dal placebo (unilaterale, α = 0,05/18 per
Holm, potenza 80%: n = ((2,77 + 0,84) · sd / δ)²), con la deviazione standard dell'R per trade misurata sul nullo:

| Ingresso | sd dell'R per trade | trade per ±0,1R | trade per ±0,2R | trade attesi in prova (par. 16) |
|---|---|---|---|---|
| R-ord | 1,3–1,6 | 2.100–3.500 | 520–880 | centinaia–migliaia (L10-Ro-0 la più numerosa) |
| R-conf | 1,3–1,7 | 2.300–3.700 | 570–910 | circa 100 (lezione 149: 104 per V1), meno con T/F |
| B | 0,35–0,5 | 160–330 | 40–85 | centinaia |

L'R di B è misurato sullo stop duro (il livello precedente), lontano: la perdita tipica (rientro) è una frazione di R, quindi la
sd è piccola e lo stesso ±0,1R vale meno in % del capitale. **Conseguenza dichiarata:** con circa 100 trade in prova
(errore standard ≈ 0,14R) le varianti R-conf non possono superare C9 e rilevano solo effetti ≥ circa 0,45R: al più «resta
ipotesi». Solo le varianti R-ord e B senza filtro possono avere in prova abbastanza trade (oltre 1.000 R-ord, oltre 300 B) per circa ±0,15R;
il numero reale si vede solo in fase 2.
Calibrazione sul nullo (placebo ridotti, B = 40 / 200): 0 p di Holm < 0,05 su 72; 6 p grezzi ≤ 0,05 su 72 (atteso circa 3,6),
tutti su varianti R-conf con 3–40 trade (risoluzione grossa con B = 40). Sul mercato con effetto le varianti R-ord hanno il
p minimo raggiungibile in 11 casi su 12 (6 varianti × 2 campioni) per (a) e in 10 su 12 per (b) (R netto da +0,2 a +1,0): con B = 500 / 1.000 il p di
Holm minimo è 0,036 / 0,018, quindi un effetto di quella dimensione passerebbe C3; B non guadagna sull'effetto «riflessione»
(R −0,01/−0,08), come deve. Uscita completa in `sintetico.txt`.

## 13. Uscite e comando di fase 2
`python3 -I research/dwell_strategia/ds_run.py --fase2` (una sola volta, dopo il commit di questo file e del codice). Scrive in
`research/dwell_strategia/`: `risultati.txt` (impronte, tempi, tabella dal 2021 con B&H e W3.2, verdetti), `varianti.csv`
(ogni variante × ritardo × costi × campione, BTC ed ETH, senza 1 e 3 migliori), `anni.csv`, `placebo.csv`, `vicini.csv`,
`verdetti.csv` (C1–C9), `aggiunte.csv`, `confronti.csv` (correlazioni e combinazioni con W3.2), `trade_<variante>.csv` (ritardo
1, costi base). Poi `RISULTATI.md` e `README.md` scritti a mano, revisione indipendente, lezione 150.
Tempi stimati (misurati con la pipeline completa su 2 × 2.526 giorni sintetici, B = 12 / 60, 4 processi, 283 s,
`prova_tempi.txt`): caricamento e livelli circa 20 s (L10 primari e vicini già in `dl_build`), 18 varianti × ritardi 0/1/5 +
stress + 1× circa 70 s, placebo (b) circa 4 min (0,23 s per ripetizione), **placebo (a) circa 24 min** (2,8 s per
ripetizione con 4 processi), vicini circa 2 min, W3.2 pochi secondi: **totale circa 30–35 minuti** (`DS_PROC=4`).

## 14. Cose che NON si fanno
Nessuna griglia oltre ai vicini elencati, nessuna variante aggiunta dopo i risultati, nessun uso della prova per scegliere,
nessun dato oltre il 30/11/2026, nessun asset oltre BTC ed ETH, nessun trade di terzi. Deviazioni tecniche in una sezione
«Deviazioni», **un commit per ciascuna PRIMA di rilanciare** (lezione 144). Cache dei livelli con in chiave tutti i parametri
di `LevelCfg`, l'impronta del file dei dati e l'hash di `dl_levels.py` (lezione 145); le zone LS si ricalcolano a ogni lancio.

## 15. Differenze dichiarate rispetto a research/dwell_levels
Riusati per import (non copiati): livelli L10, barre e ATR, scan e geometria dei rifiuti, `simula_trade` e `run_variant`
(R-conf), conto, misure, Holm, generatore sintetico. Differenze: (1) due ingressi nuovi (R-ord con commissione maker, B con
uscita di rientro); (2) filtri T e F; (3) fonte LS; (4) placebo (a) con livelli casuali su tutto l'intervallo invece dello
spostamento fra i picchi; (5) placebo (b) con bacini filtrati per lato e filtro e B = 1.000 invece di 2.000; (6) Holm m = 18
invece di 6; (7) PF minimo 1,1 invece di 1,2 (C5, C7 e vicini); (8) criterio di potenza C9; (9) errore standard dell'R in ogni
tabella; (10) conto a 1× riportato; (11) seed 20261216.

## 16. Conteggio sui dati reali (senza esiti)
Eseguito DOPO aver scritto i par. 1–15 e il codice (`ds_run.py --conteggio`, 14 s, `conteggio_eventi.txt`): livelli,
zone, tendenza, affollamento e candidati sui dati reali; per R-ord si contano le esecuzioni possibili (che leggono i minuti dopo
l'armamento) ma nessuna uscita è simulata e nessun prezzo successivo all'ingresso è letto. Nessuna regola è stata cambiata dopo.
- Livelli per giorno (mediana, 10°–90°): L10 BTC 3 (2–6), ETH 4 (2–7), distanza fra adiacenti 2,1–2,2%; **LS40** BTC 33 (3–71),
  ETH 37 (2–74), distanza 2,1% / 1,8%; LS20 87 / 93; LS80 BTC 0 (0–5), ETH 2 (0–31): **LS80 è quasi vuota su BTC** (il vicino
  LS80 avrà pochi trade). Giorni con un livello sopra e uno sotto la chiusura precedente: L10 1.238 / 1.353 su 2.495, LS40
  1.506 / 1.771.
- **Zone storiche e nuovi massimi:** LS40 non ha zone sopra il prezzo nei tratti mai visitati: BTC 2021 e 2025 e ETH 2021 hanno
  pochi o nessun candidato LS40 (BTC R-ord 489 nel 2021 e 356 nel 2025 contro 1.765–4.049 negli altri anni; ETH 0 nel 2021).
- Tendenza W3.2 (quota di giorni rialzista/ribassista/neutra), BTC: 2020 0,64/0,00/0,36 · 2021 0,70/0,02 · 2022 0,02/0,84 ·
  2023 0,81/0,04 · 2024 0,85/0,00 · 2025 0,68/0,06 · 2026 0,23/0,57; ETH simile (2025 0,42/0,27). I short con T esistono quasi
  solo nel 2022 e nel 2026.
- Affollamento (campioni orari): +1 circa 0,23–0,31, −1 circa 0,20–0,32, 0 circa 0,45–0,52; sconosciuto BTC 2020 0,67, ETH 2020–21
  1,00 / 0,92 (OI mancante): con F, ETH non ha trade prima di dicembre 2021.
- Candidati non ambigui (limite superiore: occupato e cooldown ne tolgono la maggior parte), per anno 2020→2026, BTC:
  L10-Ro 4.090–6.298 nel 2020–21, 2.074–3.626 dopo; L10-Rc 887–1.637; L10-B 555–819; T ne tiene circa 1/3, F circa 1/4–1/5.
  ETH: L10-Ro 2.665–7.817, LS40-Ro fino a 12.855 (2025). Tutte le varianti hanno candidati in prova; i trade effettivi in prova
  si vedranno solo in fase 2 (C2 ≥ 50 probabile per R-ord e B, incerto per R-conf con T o F).

## 17. Codice e test della fase 1
- `ds_levels.py`: zone storiche LS (par. 4), livelli casuali con distanza minima, intervalli delle finestre (funzioni pure).
- `ds_engine.py`: R-ord (`scan_ordini`), B (`scan_rotture`, `geometria_rottura`), filtri (`regime_settimanale`, `folla`,
  `filtro_ok`), simulazione con ingresso maker e rientro (`simula`), esecuzione (`run`; R-conf via `dl_engine.run_variant`),
  misure con errore standard, placebo (b) con bacini filtrati, mercato sintetico con OI.
- `ds_run.py`: `--sintetico`, `--prova-pipeline`, `--conteggio`, `--fase2` (controllo git di PREREG e codice).
- `test_ds.py` (unittest, `python3 -I research/dwell_strategia/test_ds.py`): **29 test verdi** (e i 22 di `test_dl.py` restano
  verdi). Fra questi: zone (conteggio, soglia, mediana, unione; **causali**; uguali a `radar/dwell_levels.zone_storiche`);
  livelli casuali (numero, intervallo, distanza minima, uniformi in log, riproducibili; intervalli causali); **R-ord eseguito al
  livello** con commissione maker e stop a 3 ATR; armamento richiesto dall'altra parte; ritardo 0/1 e cancellazione sul target;
  cancellazione a fine giorno; **stop nel minuto dell'esecuzione** (il target nello stesso minuto non conta); penetrazione dello
  stress; short speculare; **stop prima del target nello stesso minuto**; rientro all'apertura e uscita a tempo; segno del
  funding; rottura e geometria; **nessun look-ahead** (prezzi alterati dopo la decisione non cambiano candidati, livelli L10 e
  zone); R-conf identico a V1; tendenza identica a `radar/weekly.weekly_bars` e attribuita al lunedì dopo la domenica; folla
  (segni, OI causale a t − 5′, dato mancante → nessun trade); filtro T nei trade e nei bacini del placebo (b); placebo (b) e
  (a); errore standard, senza i migliori, Holm m = 18, criteri e verdetti; **fase 2 rifiutata se il PREREG non è committato o
  è modificato** (repository git temporaneo).
- `--prova-pipeline`: tutta la fase 2 su 2 × 420 giorni sintetici (B = 4 / 20) in 16 s, uscite in
  `scratchpad/ds_prova_pipeline/`.
