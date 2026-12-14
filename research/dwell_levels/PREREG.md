# Dwell Levels (Chento), «da livello a livello», BTC ed ETH perp 15m · PREREGISTRAZIONE (14/12/2026)

Scritto PRIMA di qualsiasi backtest sui dati reali (protocollo della lezione 132, fase 1). Da committare insieme a
`dl_levels.py`, `dl_engine.py`, `dl_run.py` e `test_dl.py` prima di lanciare `dl_run.py --fase2`; `--fase2` si rifiuta di
partire se questi file non sono committati e invariati. `radar/`, `data/`, `tests/` e RESEARCH.md restano invariati.
In fase 1 il codice è girato solo su dati sintetici (test, tempi, potenza, prova della pipeline) e, dopo aver scritto i par.
1–12, sui dati reali in modalità `--conteggio`, che conta livelli e segnali senza simulare alcuna uscita e senza leggere
prezzi successivi alla decisione (par. 13). Nessun rendimento sui dati reali è stato calcolato o guardato.

## 1. Domanda e origine
Grafico di Chento (BTCUSDT perp 15m, 14/12/2026): linee orizzontali ai picchi di tempo/volume al prezzo; quattro coincidono con
i picchi degli ultimi ~10 giorni (44.274,8 ≈ 44.282; 47.840,8 ≈ 47.832; 51.673,8 ≈ 51.682; 52.411 ≈ 52.432). Strategia
ricostruita: si entra quando il prezzo torna su un livello e lo rifiuta (oggi: short al ritorno a 47.860), stop oltre il livello
successivo (49.568), target ai livelli successivi (46.362, poi 44.275), circa 2R.
**Domanda:** un bot che esegue questa regola su BTC ed ETH (perp Binance, 15m) guadagna dopo costi, ritardi e funding, più di
(a) la stessa regola su livelli spostati a caso e (b) ingressi casuali con la stessa geometria di stop e target?

## 2. Aspettativa a priori (dichiarata ora): «respinta»
Lezione 140: picchi TPO, POC/VAH/VAL e gli altri livelli tengono il 38–46% dei test, quanto livelli spostati a caso (0/6
famiglie); «livello + conferma di prezzo» è chiusa anche su base oraria, da riaprire solo con un'informazione diversa dal
prezzo. Lezione 145: il failed breakout 4h (rifiuto di un livello con stop oltre e target a R fissi) è respinto; il lato long
perde ovunque. Lezioni 68, 75–77, 106–107: S/R e volume profile al tocco = ingressi a caso. Lezioni 78 e 82: nessun vantaggio
intraday dopo costi e ritardi. Lezione 147–148: a 1–4 ore il prezzo ritraccia lievemente ma il lordo in R è circa 0.
Questo studio aggiunge alla lezione 140 solo il timeframe (15m invece di 1h), la finestra di 10 giorni e la regola di uscita
«da livello a livello»; nessuna informazione diversa dal prezzo e dal volume. **Attesa: tutte le varianti «respinte».**

## 3. Dati
Cache della sessione (variabile `DL_CACHE`, predefinita `.../scratchpad/cache_binance`), costruita dagli studi squeeze e
assorbimento da data.binance.vision: `build/{SYM}_abs_perp.npz` (perp USDⓈ-M BTCUSDT ed ETHUSDT, 1m, t in minuti dall'epoca,
open, high, low, close, volume, quote volume, taker buy quote; lettura degli zip per posizione, research/assorbimento/ab_data.py)
e `build/{SYM}_funding.npz` (funding reale ogni 8 h). 01/01/2020 → **30/11/2026** (fine dei dati: il grafico di Chento del
14/12 è fuori dai dati e non si può riprodurre sui dati reali). Sola lettura; nessun download nuovo.
Candele 15m UTC (00:00, 00:15, …) dai minuti: apertura del primo minuto, massimo e minimo dei minuti, chiusura dell'ultimo,
volume = somma del quote volume (USDT); valida con almeno 14 minuti su 15. ATR14 di Wilder sulle candele 15m valide.
I livelli si calcolano sul perp (la serie che Chento guarda); il Grafico del tool può usare lo spot (par. 11).

## 4. Livelli (definizione esatta, `dl_levels.py`, funzioni pure)
Parametri primari in `LevelCfg()`:
1. **Finestra:** candele 15m chiuse con apertura in [T − 10 giorni, T). Nel backtest T = mezzanotte UTC del giorno d: i livelli
   del giorno d sono calcolati una volta con le sole candele chiuse prima e restano fissi per tutto il giorno. Copertura minima
   90% (864 candele su 960), altrimenti nessun livello quel giorno.
2. **Griglia logaritmica fissa:** fascia k = [e^(k·b), e^((k+1)·b)), b = ln(1,001) (fasce dello 0,1%, circa 47 $ a 47.000);
   centro = e^((k+0,5)·b). Uguale per BTC, ETH e ogni giorno: scala con il prezzo, nessun parametro per asset.
3. **TPO:** per fascia, numero di candele il cui intervallo [minimo, massimo] la tocca. **VP:** quote volume di ogni candela
   ripartito sulle fasce in proporzione alla parte del suo intervallo (in log) che cade in ciascuna; candela con minimo =
   massimo: tutto nella sua fascia. Fasce dalla fascia del minimo a quella del massimo della finestra.
4. **Profilo:** P = 0,5 · TPO/ΣTPO + 0,5 · VP/ΣVP (fonte «TPO+VP»; se ΣVP = 0 solo TPO).
5. **Picco locale:** fascia i con P[i] = max P su [i − 5, i + 5] (raggio 0,5%: r = round(ln 1,005 / b) = 5), P[i] > min P sulle
   fasce della finestra in [i − 5, i + 5] + 1e−9 · max P (un tratto piatto non è un picco) e P[i] STRETTAMENTE maggiore del 70°
   percentile di P sulla finestra (np.percentile, interpolazione lineare).
6. **Distanza minima:** si scorrono i picchi per P decrescente (a parità, fascia più bassa prima) e si tiene un picco se dista
   almeno d = round(ln 1,01 / b) = 10 fasce (1%) da quelli già tenuti. Nessun tetto al numero di livelli.
7. **Livelli** = centri delle fasce tenute, in ordine crescente.
Motivi: 10 giorni e picchi distanti ~1,4–4,7% sono quelli del grafico di Chento; 1% di distanza minima evita livelli più vicini
del costo e del rumore 15m; la griglia in % rende confrontabili BTC 2020 (7k) e 2026 (40–120k) ed ETH.
Controllo nei test: finestra in cui il prezzo sosta a 44.282, 46.362, 47.832, 49.568, 51.682 → 5 livelli entro lo 0,11%
(test `test_esempio_chento_livelli_e_geometria`); i livelli del giorno d non cambiano alterando le candele dalla sua
mezzanotte in poi (`test_finestra_causale`).

## 5. Regola d'ingresso (verso short; il long è lo specchio esatto, codice unico su prezzi negati)
Barre 15m b; H, L, C della barra; livelli del giorno UTC della barra di tocco; tolleranza tol = 0,1%; soglia del livello
L: s(L) = L · (1 − tol) per lo short, L · (1 + tol) per il long.
- **Avvicinamento da sotto:** le 4 chiusure precedenti (b−4 … b−1, un'ora) sono tutte < s(L) (nessuna mancante).
- **Tocco:** H[b] ≥ s(L). **Rifiuto (primario, 1 candela):** C[b] < s(L), cioè la candela chiude fuori dalla zona di tolleranza,
  dalla parte di partenza. Decisione alla chiusura di b.
- **Vicino «entro 2 candele»:** tocco in b con C[b] ≥ s(L) e C[b+1] < s(L): decisione alla chiusura di b+1, livelli del giorno
  di b.
- Più livelli rifiutati nella stessa barra di decisione: si prende il più lontano toccato (short: il più alto; long: il più
  basso). Un rifiuto short e uno long nella stessa barra: entrambi scartati («ambiguo», contato).
- **Massimo raggiunto (reach):** il massimo delle candele di tocco e di decisione; se è già oltre lo stop (sotto), nessun trade.
- **Ingresso:** a mercato all'apertura del minuto (inizio della barra b+1) + ritardo; **ritardi 0, 1 e 5 minuti, primario 1**
  (un bot che legge la candela chiusa dall'API). Prezzo eseguito = apertura del minuto peggiorata dello slippage.
- **Un trade per livello ogni 24 ore:** dopo un ingresso sul livello L, nessun ingresso su livelli entro ±0,5% da L (metà della
  distanza minima) per 24 ore dall'ingresso. **Una posizione per asset e variante:** i segnali con la posizione aperta si
  ignorano («occupato»).
Differenza dichiarata dall'esempio: Chento entra a 47.860, cioè sopra il livello 47.840,8 (ordine al livello, senza
conferma); la regola meccanica entra dopo una chiusura 15m sotto 47.840,8 · 0,999 = 47.793.

## 6. Stop, target, filtro, uscite
- **Stop (fisso):** short: livello successivo SOPRA L (il primo livello > L del giorno) + 0,1 · ATR14 15m della barra di
  decisione; long: livello successivo sotto L − 0,1 ATR. Nessun livello oltre L → nessun trade («senza stop», contato).
- **Target:** T1 = primo livello oltre la chiusura di decisione nella direzione del trade (short: il più alto sotto C[b]);
  T2 = il successivo. Nessun T1 → nessun trade; per le varianti a scalini o con filtro su T2 serve anche T2.
- **Filtro di Chento (stima, dichiarata):** RR = |T − C[b]| / |C[b] − stop| ≥ 1,5, calcolato alla decisione con la chiusura.
  «Circa 2R» nel testo; 1,5 è la stima per una regola discrezionale. Sull'esempio, con l'ingresso di Chento a 47.860:
  RR(T1 = 46.362) = 0,88 e RR(T2 = 44.275) = 2,10; con la regola meccanica (chiusura ≤ 47.793) 0,79 e 1,95. **La regola con il
  filtro su T1 avrebbe ESCLUSO il trade dell'esempio;** quella con il filtro su T2 (V5) lo ammette. Se il prezzo eseguito è già
  oltre lo stop o oltre un target: nessun trade (contato).
- **Uscita:** stop o target sui minuti (stesso minuto: prima lo stop; apertura oltre lo stop: uscita all'apertura; target come
  ordine limite ma con commissione taker e slippage, prudente); **uscita per tempo dopo K = 192 candele 15m (48 h)**
  all'apertura del minuto successivo. Motivo: sul sintetico (volatilità giornaliera 3%, stop ~2–4%) esce per tempo il 7–18%
  dei trade di V1/V6 e il 20–40% di quelli a scalini/V5 (`--sintetico`, colonna «a tempo»): la regola resta «da livello a
  livello» e non diventa un'uscita a tempo; 48 h restano intraday/breve. Vicini K 96 e 384 (non indipendenti).
- **Scalini:** metà quantità con target T1, metà con target T2, stesso stop per entrambe (nessuno spostamento a pareggio),
  stessa uscita per tempo; il rischio dell'1% è sulla quantità intera.

## 7. Conto e costi
Rischio 1% del capitale realizzato all'ingresso, quantità = 1% · capitale / |ingresso − stop|, nozionale massimo 3× il
capitale (se lega, rischio < 1%, contato). Un conto unico da 10.000 $ per BTC + ETH; riportati anche BTC ed ETH separati.
Commissione taker 0,05% per lato; slippage 0,02% per lato (base), **0,05% (stress)**, anche su stop e target. Funding reale
a ogni settlement con la posizione aperta: −verso · tasso · quantità · apertura del minuto del settlement. Drawdown giornaliero:
saldi di fine giornata UTC con i trade aperti valutati alla chiusura delle 23:59. Lordo in R = movimento di prezzo fra apertura
grezza d'ingresso e prezzo d'uscita grezzo (prima di commissioni, slippage e funding), in unità del rischio.

## 8. Campioni (il trade appartiene al giorno UTC dell'ingresso)
| Campione | Periodo |
|---|---|
| Sviluppo | 01/02/2020 → 31/12/2024 (gennaio 2020 = riscaldamento di finestre e ATR) |
| **Prova** (mai guardata da sola prima) | 01/01/2025 → 30/11/2026 |
| Tabella standard dell'utente | 01/01/2021 → 30/11/2026 |
| Robustezza per periodo | 2021–23 e 01/01/2024 → 30/11/2026 |
Nessuna ottimizzazione: tutte le soglie sono qui. Sviluppo e prova escono dallo stesso lancio.

## 9. Varianti (6; non se ne aggiungono) e famiglie di test
| | Lati | Uscita | Filtro RR ≥ 1,5 su | Ruolo |
|---|---|---|---|---|
| **V1** | long e short | tutto a T1 | T1 | **la regola come descritta (primaria)** |
| V2 | solo short | tutto a T1 | T1 | il lato dell'esempio |
| V3 | solo long | tutto a T1 | T1 | specchio |
| V4 | long e short | metà T1, metà T2 | T1 | stessi ingressi di V1 (se esiste T2), uscita a scalini |
| V5 | long e short | metà T1, metà T2 | T2 | come l'esempio (T1 a 0,88R, T2 a 2,1R) |
| V6 | long e short | tutto a T1 | nessuno | controllo: quanto aggiunge il filtro |

**Placebo (a), livelli spostati** (B = 500): per asset, per blocchi di 10 giorni consecutivi z = segno casuale · U(0,2; 0,5);
ogni livello del giorno d si sposta in log-prezzo di z · G_d, G_d = mediana delle distanze logaritmiche fra livelli adiacenti
del giorno (1% se meno di 2 livelli): **stesse distanze fra i livelli**, posizione a caso fra un picco e l'altro, persistenza
dei livelli come quelli veri. Poi tutta la regola (segnali, stop, target, filtro, uscite, costi) a ritardo 1, costi base.
Statistica: R netto medio per trade, BTC + ETH insieme, per campione; p = (1 + #{placebo ≥ osservato o non definito}) / 501.
**Placebo (b), ingressi casuali con la stessa geometria** (B = 2.000): per ogni trade reale una barra di decisione estratta fra
quelle dello stesso asset e campione con volatilità (ATR15/prezzo) vicina (±1% dei ranghi), stesso lato, stop e target alle
stesse distanze in % dall'apertura d'ingresso, stessa uscita (T1 o scalini), K, ritardo 1 e costi; p come sopra su 2.001.
**Holm m = 6** (V1–V6) in ciascuna delle 4 famiglie (placebo a/b × sviluppo/prova), **anche nello sviluppo** (lezione 144).
Il criterio C3 richiede tutte e quattro, quindi non serve una correzione fra famiglie (intersezione: più severa).
Calibrazione sul sintetico senza effetto (12 passeggiate casuali da 700 giorni, 50 ripetizioni): 4 p su 72 ≤ 0,05 per il
placebo (a) (atteso ~3,6), differenza media reale − placebo da −0,00 a +0,06R: nessuna distorsione visibile.

**Vicini** (uno alla volta, ritardo 1, costi base, sviluppo e prova). **Indipendenti** (cambiano livelli o ingressi; 14 per
V1–V5, 13 per V6): finestra 5 e 30 giorni · fascia 0,05% e 0,2% · solo TPO · solo VP · percentile 50 e 85 · distanza minima
0,5% e 2% (cooldown ±metà) · tolleranza 0,2% · rifiuto entro 2 candele · avvicinamento 8 candele · filtro RR ≥ 2,0 (non per
V6). **Solo uscita** (riportati, non contano, lezione 145): K 96 · K 384 · margine dello stop 0,25 ATR.

## 10. Criteri (tutti obbligatori, per variante; ritardo primario 1 minuto, costi base)
- **C1** Rendimento netto > 0 in sviluppo e in prova a tutti i ritardi (0, 1, 5), e > 0 in prova con slippage stress.
- **C2** Almeno 50 trade nella prova (BTC + ETH).
- **C3** p di Holm < 0,05 per il placebo (a) E per il placebo (b), in sviluppo E in prova.
- **C4** Rendimento netto > 0 togliendo i 3 trade migliori (per P&L), in sviluppo e in prova.
- **C5** Profit factor netto ≥ 1,2 in sviluppo e in prova.
- **C6** Togliendo l'anno migliore (2020–2026) il rendimento composto resta > 0.
- **C7 per asset:** BTC ed ETH separati, rendimento > 0 e PF ≥ 1,1 in sviluppo e in prova.
- **C8 vicini:** almeno il 75% dei vicini indipendenti con rendimento > 0 E PF ≥ 1,1 in ENTRAMBI i campioni (lezione 145:
  non «per segno»).
Sempre riportati accanto: win rate (precisione), quota a T1, **R lordo medio** e R netto medio (lezione 148), costi e
funding in R, distanza mediana dello stop, senza il trade migliore, periodi 2021–23 / 2024–oggi, tabella per anno.
**Verdetti** (decisi ora):
- **Passa:** C1–C8 → si propone all'utente solo un registro su carta (nessuna modifica al tool né a W3.2).
- **Resta ipotesi:** rendimento > 0 e PF ≥ 1,2 in sviluppo e in prova, C1, C4, C6, C7, ma fallisce C2, C3 o C8.
- **Respinta:** tutto il resto.
Il filtro RR «aggiunge» solo se V1 batte V6 per R netto e rendimento in sviluppo E in prova; altrimenti «non aggiunge».
Le scalini «aggiungono» solo se V4 batte V1 in entrambi i campioni.

## 11. Confronti e esportazione per il Grafico
**Confronti** (dal 01/01/2021, 10.000 $): W3.2 in uso (78.474 $, DD −21,1%, WR 92%; da RESEARCH.md, non ricalcolata); buy &
hold BTC ed ETH 1x sulle chiusure del perp, senza costi (calcolato in fase 2); varianti migliori delle lezioni 144–146 (dai loro
RISULTATI, non ricalcolate): lezione 145 V3 failed breakout short 12.073 $ (+20,7%, DD −4,9%, 76 trade, resta ipotesi);
lezione 144 V2 squeeze «ride» sviluppo +15% (PF 1,28) / prova +1% (PF 1,04), respinta; lezione 146 V1 assorbimento 8.035 $
(−19,6%), respinta.

**Esportazione («Dwell Levels» nel Grafico).** La definizione è quella del par. 4, in `dl_levels.py` (solo numpy, nessuna
dipendenza dal motore):
- `LevelCfg(giorni=10, passo=0.001, fonte="TPO+VP", raggio=0.005, distanza=0.01, percentile=70.0, min_copertura=0.90)`;
- `finestra(t_ms, T_ms, cfg) -> maschera | None` (candele con apertura in [T − giorni, T), None se copertura < 90%);
- `dwell_levels(lo, hi, vol_quote, cfg) -> np.ndarray` (prezzi crescenti) sulle candele della finestra;
- `livelli_giornalieri(t_ms, lo, hi, vol, giorni_utc, cfg) -> {giorno: livelli}` (storico, un ricalcolo a mezzanotte UTC);
- funzioni di base `griglia`, `fascia`, `centro`, `profili`, `profilo_usato`, `picchi`.
Per coerenza con lo studio il Grafico calcola i livelli **una volta al giorno alla mezzanotte UTC** con le ultime 960 candele
15m chiuse (un ricalcolo ogni 15 minuti è ammesso ma va etichettato «non è la definizione testata»). La bozza già presente in
`radar/dwell_levels.py` (non committata, di un altro agente) usa fasce fisse da 50 $, picco su ±2 fasce, unione TPO/VP entro
lo 0,15% e 8 livelli per lato: **va allineata a questa definizione** (fasce 0,1% in log, profilo combinato, ±5 fasce, distanza
1%, percentile stretto e tratto piatto escluso, nessun tetto, filtro di visualizzazione per lato ammesso solo come scelta
grafica). La legenda resta quella della lezione 140: mappa, non segnale, finché la fase 2 non dice altro.

## 12. Cose che NON si fanno
Nessuna griglia oltre ai vicini elencati, nessuna variante aggiunta dopo i risultati, nessun uso della prova per scegliere;
nessun dato oltre il 30/11/2026, nessun asset oltre BTC ed ETH. Deviazioni tecniche in una sezione «Deviazioni», **un commit
per ciascuna PRIMA di rilanciare** (lezione 144). Le cache dei livelli hanno in chiave tutti i parametri di `LevelCfg`,
l'impronta del file dei dati e l'hash di `dl_levels.py` (lezione 145).

## 13. Codice e stato della fase 1
- `dl_levels.py`: definizione dei livelli (par. 4), funzioni pure riusabili dal Grafico.
- `dl_engine.py`: barre 15m dai minuti, ATR di Wilder, scansione dei rifiuti (causale), geometria stop/target, simulazione 1m
  con gambe (T1 o scalini), costi e funding, conto con valutazione giornaliera, misure, placebo (a) e (b), Holm, generatore
  sintetico (livelli nascosti «appiccicosi» e riflettenti per il controllo di potenza).
- `dl_run.py`: `--sintetico` (tempi e potenza), `--prova-pipeline` (tutta la fase 2 su sintetico, uscite nello scratchpad),
  `--conteggio` (par. 14), `--fase2` (rifiutato se PREREG e codice non sono committati e invariati).
- `test_dl.py` (unittest, `python3 -I test_dl.py`): **22 test verdi**. Fra questi: esempio di Chento (5 livelli ritrovati entro
  lo 0,11%; geometria stop 49.568 + 0,1 ATR, T1 46.362, T2 44.275, RR 0,79/1,95 con la regola meccanica, 0,88/2,10 con
  l'ingresso di Chento); finestra causale dei livelli; livelli sintetici sui livelli nascosti; picchi con distanza minima,
  percentile e tratto piatto; rifiuto in 1 candela, chiusura oltre e rifiuto in 2 candele, avvicinamento richiesto, specchio
  long, livello più lontano e caso ambiguo; **nessun look-ahead** (prezzi alterati dopo la decisione non cambiano segnale,
  livello, stop e target); target con costi esatti e R lordo; filtro RR, «senza stop», «oltre lo stop»; stop prima del target
  nello stesso minuto e apertura oltre lo stop; uscita a tempo e scalini; segno del funding; occupato e cooldown; conto,
  drawdown, PF, Holm, anno migliore, p del placebo; placebo (a) che conserva le distanze ed è costante per blocco; placebo (b);
  barre 15m e validità.
- Controllo di potenza (`--sintetico`, 700 giorni per asset): con livelli nascosti riflettenti (probabilità 0,99 per passo),
  V6 ha R netto +0,16 sull'intero periodo (+0,23 in prova) e il placebo lo rileva in prova (p(a) 0,010 = minimo con 100 ripetizioni,
  Holm 0,06; p(b) 0,002, Holm 0,012), non in modo robusto nello sviluppo (+0,08R); le varianti con filtro hanno 5–15 trade
  per campione sul sintetico e nessuna potenza. Sul mercato senza effetto nessun p di Holm < 0,05. Nota: sul sintetico gli
  stoppini a 1 minuto sono rumore indipendente dal percorso e danno ai limiti un lordo positivo anche senza effetto (+0,1R):
  è un artefatto del generatore, comune a dati reali e placebo, che il confronto con i placebo neutralizza.

## 14. Numero atteso di trade (conteggio sui dati reali, senza esiti)
Eseguito DOPO aver scritto i par. 1–13 e il codice, con `dl_run.py --conteggio` (13 s; `conteggio_eventi.txt`): livelli e
rifiuti sui dati reali, filtri geometrici alla decisione; nessuna uscita simulata, nessun prezzo dopo la decisione letto.
Nessuna regola è stata cambiata dopo il conteggio. Dati completi: 3.637.440 minuti su 3.637.440 per asset, 242.496 barre 15m
valide su 242.496.
- Livelli per giorno: mediana 3 (BTC) e 4 (ETH), 10°–90° 2–6 / 2–7; distanza fra livelli adiacenti mediana 2,1% / 2,2%
  (10°–90° 1,1–5,7% / 1,2–6,2%), simile al grafico di Chento (1,4–4,7%).
- Alla decisione: distanza dello stop dalla chiusura mediana 2,5% (BTC) e 2,8% (ETH), 10°–90° circa 1,5–6,5%; **RR(T1)
  mediano 0,64**: il filtro ≥ 1,5 tiene circa 1 rifiuto su 6. Un giro di costi (0,14% del nozionale) vale circa 0,05–0,06R.

| Rifiuti per anno (BTC + ETH) | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (11 mesi) | sviluppo | **prova** |
|---|---|---|---|---|---|---|---|---|---|
| Short / long (non ambigui) | 1.216 / 1.704 | 1.601 / 1.684 | 1.442 / 1.394 | 1.085 / 1.196 | 1.004 / 1.345 | 1.061 / 1.193 | 978 / 1.025 | | |
| Con stop e target | 1.562 | 1.821 | 1.350 | 786 | 1.120 | 981 | 791 | | |
| RR(T1) ≥ 1,5 (V1, V4 se c'è T2) | 295 | 297 | 232 | 142 | 182 | 166 | 107 | ~1.150 | **~273** |
| RR(T2) ≥ 1,5 (V5) | 464 | 632 | 440 | 165 | 365 | 317 | 238 | ~2.070 | ~555 |
Sono limiti superiori: la regola «una posizione per asset» (fino a 48 h), il cooldown e i controlli al prezzo d'ingresso ne
tolgono una parte, che dipende dalle uscite e quindi non si conta in fase 1. **Attesa:** V1 qualche centinaio di trade in sviluppo e circa 100–200 in prova, V2/V3
circa la metà ciascuna; C2 (≥ 50 in prova) raggiungibile da tutte le varianti. Con R per trade di deviazione ~1,1, l'effetto
minimo rilevabile con Holm (p < 0,05/6) è circa +0,2R sopra il placebo in prova e +0,1R in sviluppo.

## 15. Tempi della fase 2
`python3 -I dl_run.py --fase2` dopo il commit di questo file e del codice. Stima su sintetico delle stesse dimensioni
(2 × 2.526 giorni, ~16.000 rifiuti per asset): caricamento 5 s, livelli primari 8 s (poi in cache), varianti a 3 ritardi +
stress ~10 s, placebo (b) ~4 min, **placebo (a) ~17 min** (2,0 s per ripetizione), vicini ~4 min: **totale circa 25–30 minuti**.
`--prova-pipeline` (tutta la pipeline su sintetico ridotto, 5 e 20 ripetizioni): 33 s. Poi README.md e revisione indipendente.
