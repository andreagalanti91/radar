# Preregistrazione · Presa di profitto parziale su un EVENTO di eccesso a favore (W3.2, BTC ed ETH) · 07/12/2026

Scritta PRIMA di qualsiasi rendimento, conteggio di eventi o MFE dei trade. Nessuno script di questa cartella è stato eseguito.
Va committata da sola (Errori operativi: ordine provabile con git). Regole, parametri, vicini, periodi e soglie non si cambiano
dopo; ogni idea nata dai risultati va in una nuova preregistrazione; eventuali «Deviazioni» si committano PRIMA di rilanciare.

## 1. Domanda dell'utente (07/12/2026)
"Evento di capitolazione fino quasi ai 40k: non conveniva fare un leggero take profit in eventi del genere?"
Contesto dichiarato dall'utente (non verificato qui, non usato per tarare nulla): BTC 59.700 $ (02/12) → minimo 40.833 $
(05/12 13:00 UTC) → ~48.100 $ (07/12). W3.2 short BTC dal 16/11 a 65.285,70 $, trailing 60.631 $; short ETH dal 08/11 a
2.125,33 $, trailing 2.020,3 $.

## 2. Cosa è già escluso e perché questa domanda è diversa
- Lezione 109: TP fissi in % (+10/12,5/15%, tutto o metà, con o senza rientro) e trailing 1,5 ATRw dopo +10%: 0/8, rientri
  tardivi. Qui NON si usa una soglia fissa sul prezzo d'ingresso: l'azione scatta solo su un evento di eccesso (velocità o
  estensione misurate in ATR settimanali), che per costruzione è raro e indipendente dal livello d'ingresso.
- Lezione 105: TP a +3R non scatta mai; lezione 73: le uscite parziali tagliano le code destre. Per questo la frazione è al
  massimo il 50% e il resto segue W3.2 identica.
- Lezione 125: chiudere lo short in capitolazione MVRV cambia un solo trade (placebo p 0,13). Qui l'evento è di prezzo,
  applicabile a long e short, e il placebo si estrae DENTRO gli stessi trade (lezione 72).
- Lezioni 69, 72, 108: la capitolazione non si distingue mentre accade; dopo le cascate di liquidazioni long nessun rimbalzo
  medio. Attesa a priori: il risultato più probabile è "nessun miglioramento dimostrabile" (pochi eventi per campione).
- Il MFE per trade (con la stessa formula della 109) è già noto per BTC dal 2021 (mediana +36%, 62% restituito); qui si estende
  a 2018–2020, a ETH e a dicembre 2026, ma solo come parte descrittiva (sez. 8), non per scegliere i parametri.

## 3. Riferimento, dati, costi
- W3.2 = `radar/weekly.py` com'è oggi (R_LONG = R_SHORT = 0,25; stop e trailing 2,5 ATRw a cricchetto sulla miglior chiusura;
  uscite settimanali EMA21 e distribuzione; long spot 1x, short perp; spot 0,1%/lato, perp 0,05%/lato + funding reale,
  slippage 0,1%). 10.000 $, 1x.
- Motore: `tp_cap_engine.py` in questa cartella importa da `radar.weekly` costanti, `weekly_bars`, `exposure`, `_decide`
  (nessuna riscrittura della logica dei segnali). Il ciclo giornaliero è quello di `radar.weekly.simulate` con un solo aggancio:
  l'ordine "evento" eseguito all'apertura (come in research/tp_rientro/tp_engine.py, `close_part`). **Controllo d'identità
  obbligatorio prima di qualsiasi variante**: con regola nulla trade (date, prezzi, motivi) ed equity giornaliera identici a
  `radar.weekly.simulate` al centesimo su ogni frame e periodo; se fallisce ci si ferma e lo si dichiara.
- W3.2 simulata CONTINUA (lezioni 124–125): una sola simulazione per asset dall'inizio dei dati utili fino all'ultima candela
  giornaliera chiusa; i periodi sono finestre di quella curva (equity rinormalizzata a 10.000 $ all'inizio della finestra, con
  l'eventuale posizione aperta valutata al mark). Niente cuciture.
- Dati congelati in `research/tp_capitolazione/data/` (non si tocca `data/`):
  - BTC: frame lungo come `research/p2_nuovi/p2_data.freeze` (`radar.features.build_features(load_all())` dal 2019-09 +
    `research/short_w2/short_lab.load_long` con proxy di flusso CVD spot prima del 2019-09, funding assente 2018–19), ma fino
    all'ultima candela chiusa disponibile oggi (attesa 06/12/2026, domenica: ultima settimana chiusa).
  - ETH: `radar.data.load_all("ETH")` + `build_features` come il tool (stessa fonte del segnale reale); storia da quando i
    dati del perp ci sono (data effettiva riportata nel log del congelamento).
  - BTC orario (`data/spot_1h.csv`, dal 2022-02): solo per la parte descrittiva, mai nelle regole.
  - Giorni provvisori (OKX prima dell'archivio Binance) marcati come tali nel log; date e ultime chiusure riportate.
- Il congelamento produce solo prezzi e feature, nessun rendimento; il suo log si salva prima di eseguire le varianti.

## 4. Eventi (solo dati disponibili alla chiusura giornaliera UTC del giorno t; azione all'apertura di t+1)
Notazione: s = +1 long, −1 short; C = chiusura giornaliera; ATRw ed EMA21w = valori dell'ultima candela settimanale CHIUSA
(quelli che W3.2 usa per il trailing, `curatr`, aggiornati la domenica). Un evento conta solo con la posizione aperta e non
uscita nel giorno t; il giorno d'ingresso non può essere un giorno d'evento.
- **E-A · velocità**: s · (C[t] − Rif) ≥ m · ATRw, con Rif = C[t−3] (o il prezzo d'ingresso se t−3 precede l'ingresso).
  m ∈ {1,5; 2,0}. Motivo: un ATR settimanale è l'escursione tipica di una settimana; farne 1,5–2 in tre giorni a favore è
  una corsa anomala (cascata, short squeeze, blow-off). Tre giorni = la durata tipica delle cascate citate dall'utente.
- **E-B · estensione**: s · (C[t] − EMA21w) ≥ z · ATRw. z ∈ {3; 4}. Motivo: l'EMA21w è la linea d'uscita di W3.2; un prezzo
  a 3–4 ATRw da essa è un eccesso rispetto al trend stesso, mentre il trailing (2,5 ATRw dalla miglior chiusura) protegge solo
  la parte già guadagnata.
- **E-C · MFE in R** (solo descrittivo, NON nella griglia): MFE sulla chiusura ≥ x · R, R = |prezzo d'ingresso − stop0|,
  x ∈ {1,5; 2}. Escluso dalla griglia perché equivale a un TP fisso scalato sulla volatilità d'ingresso, la famiglia chiusa
  dalle lezioni 105 e 109; si contano solo gli eventi e cosa succede dopo (sez. 8).
- Un solo evento d'azione per trade: il primo giorno che soddisfa la condizione. Gli eventi successivi si contano (sez. 8).
- Stessa definizione per long e short, BTC ed ETH, nessun parametro per asset.

## 5. Azioni (il resto della posizione segue W3.2 identica: stesso stop, trailing, uscite settimanali)
- **Vendita parziale f**: all'apertura di t+1 si chiude la frazione f della quantità in essere, al prezzo d'apertura con
  slippage 0,1% e commissione del mercato della posizione (spot/perp, come `close_part` della 109). f ∈ {25%; 50%}.
  Se nello stesso giorno t c'è anche un'uscita settimanale (domenica), vale l'uscita totale.
- **Trailing stretto**: dal giorno t+1 il trailing dell'intera posizione passa a 1,5 ATRw dalla miglior chiusura (a cricchetto,
  mai più largo di quello corrente). Nessuna vendita.
- **Rientro** (una sola variante): dopo una vendita parziale, alla decisione domenicale successiva, se W3.2 è ancora in
  posizione e la chiusura settimanale è tornata almeno al prezzo dell'evento (short: chiusura ≥ prezzo di vendita; long:
  chiusura ≤ prezzo di vendita), si ricompra/rivende la stessa quantità all'apertura del lunedì, con gli stessi costi. Al
  massimo un rientro per trade; la possibilità decade all'uscita del trade. Motivo per includerla una sola volta: diversamente
  dalla 109 il rientro avviene a un prezzo non peggiore di quello d'uscita (non insegue il prezzo), ma la 109 mostra che i
  rientri tendono a perdere; una variante basta a rispondere, di più gonfierebbe la griglia.

## 6. Griglia (11 varianti, parametri fissati ora)
| Id | Evento | Azione | Vicini (eseguiti, descrittivi) |
|---|---|---|---|
| V1 | E-A m 1,5 | vendi 25% | V2, V3 |
| V2 | E-A m 1,5 | vendi 50% | V1, V4 |
| V3 | E-A m 2,0 | vendi 25% | V1, V4 |
| V4 | E-A m 2,0 | vendi 50% | V2, V3 |
| V5 | E-B z 3 | vendi 25% | V6, V7 |
| V6 | E-B z 3 | vendi 50% | V5, V8 |
| V7 | E-B z 4 | vendi 25% | V5, V8 |
| V8 | E-B z 4 | vendi 50% | V6, V7 |
| V9 | E-A m 2,0 | trailing 1,5 ATRw | k 1,25 e 1,75; E-A m 1,5 |
| V10 | E-B z 4 | trailing 1,5 ATRw | k 1,25 e 1,75; E-B z 3 |
| V11 | E-A m 2,0 | vendi 25% + rientro | V3; rientro con E-A m 1,5 |
I parametri di V9–V11 sono l'evento più raro di ciascuna famiglia (più vicino a una "capitolazione"), scelto ora.
I vicini fuori griglia (k 1,25/1,75; rientro con m 1,5) servono solo al criterio 4, non possono essere adottati.

## 7. Periodi, metriche, criteri
- **Periodi**: BTC P1 2018-01-01 → 2020-12-31, P2 2021-01-01 → ultima chiusura; ETH P2 2021-01-01 → ultima chiusura
  (P1 ETH = dall'inizio dei dati al 2020-12-31 solo se ≥ 6 mesi, descrittivo). Descrittivi: 2021–23 e 2024→oggi;
  long e short separati; riferimento aggiuntivo "2021+ partenza flat" (convenzione del diario).
- **Metriche** per variante, W3.2 e buy & hold: capitale finale, rendimento, CAGR, max DD giornaliero, CAGR/DD (MAR),
  trade, win rate, perdita peggiore, numero di eventi d'azione, eventi per lato.
- **Trade aperto**: ogni tabella in due versioni, (i) con il trade aperto valutato all'ultima chiusura (commissione di
  chiusura inclusa, come `radar.weekly.metrics`), (ii) senza: dati tagliati al giorno prima dell'ingresso del trade aperto
  di quell'asset (stessa simulazione continua, curva troncata).

**Criteri (tutti, per ciascuna variante; altrimenti "non passa")**
1. Capitale finale ≥ W3.2 e max DD giornaliero non peggiore (≥) di W3.2 in BTC P1, BTC P2 ed ETH P2.
2. CAGR/DD strettamente migliore di W3.2 in BTC P1, BTC P2 ed ETH P2.
3. Non dipende da un solo trade: per ogni asset (2018→oggi BTC, tutto ETH) la somma dei Δ log P&L per trade (variante − W3.2,
   abbinati per data d'ingresso; il rientro si somma al trade d'origine) resta > 0 togliendo il Δ più favorevole.
4. Vicini stabili: i vicini della tabella 6 soddisfano il criterio 1 in BTC P2 (tutti).
5. Placebo dentro i trade: 1.000 ripetizioni, seme 20261207. Per ogni trade in cui la variante ha avuto l'evento, la stessa
   azione si applica in un giorno estratto uniforme fra i giorni del trade in cui l'evento sarebbe ammesso (dal 2° giorno
   dopo l'ingresso al penultimo prima dell'uscita reale di W3.2); i trade senza evento restano invariati; stesso numero di
   eventi per trade. Statistica: somma dei Δ log P&L per trade, BTC 2018→oggi + ETH; p = (#placebo ≥ variante + 1)/1.001;
   serve p < 0,10. Riportato anche il p di Holm sulle 11 varianti (descrittivo).
6. Niente dipendenza da dicembre 2026: i criteri 1 e 3 valgono anche nella versione (ii) senza il trade aperto.
Win rate riportato, non è un criterio. Con meno di 5 trade con evento in totale (BTC + ETH) la variante si dichiara
"non valutabile" anche se passa i criteri.

## 8. Parte descrittiva obbligatoria (indipendente dalle regole; prima delle varianti nel README)
- Per ogni trade W3.2 dal 2018 (BTC) e da inizio dati (ETH), aperto incluso: ingresso, uscita, lato, MFE intragiornaliero e
  sulla chiusura (% di movimento), movimento finale, quota restituita = (MFE − finale)/MFE, MFE in R.
- Eventi E-A (m 1,5/2,0), E-B (z 3/4), E-C (x 1,5/2): quanti trade ne hanno avuti, quanti eventi per trade, e dopo ogni
  primo evento il prezzo a 1, 2 e 4 settimane (movimento a favore del trade, con il trade W3.2 ancora aperto o no), il prezzo
  di uscita di W3.2 rispetto al prezzo dell'evento; confronto con gli stessi orizzonti da tutti i giorni dei trade.
- Dicembre 2026: per BTC (orario) ed ETH (giornaliero) quali eventi sono scattati, in che giorno/ora sarebbe partito l'ordine
  e a che prezzo, contro il trailing attuale. Solo descrizione: non entra nei criteri.

## 9. Esito dichiarato in anticipo
- Se nessuna variante passa: W3.2 non cambia; al massimo una nota operativa descrittiva nel tool (es. "evento di eccesso a
  favore: storicamente dopo X …") se l'utente la vuole; lezione nel diario con i numeri.
- Se una variante passa: non entra in `radar/`; si presenta all'utente con tabella, limiti e numero di eventi. Qualunque
  adozione richiede la decisione esplicita dell'utente e il percorso completo (test, suite, render, deploy, verifica).
- Revisione critica di un agente separato sui numeri prima del README.

## 10. File previsti
`tp_cap_engine.py` (motore con aggancio), `tp_cap_freeze.py` (congelamento dati, log), `tp_cap_run.py` (descrittivo,
varianti, criteri, placebo), `data/`, `freeze_log.txt`, `risultati.txt`, `trade.csv`, `eventi.csv`, `varianti.csv`,
`placebo.csv`, `verdetto.csv`, `README.md`. I tre script sono committati con questo PREREG (lezione 132), non eseguiti.

## 11. Precisazioni d'implementazione (aggiunte prima del commit e di ogni esecuzione)
- Varianti con trailing stretto o rientro: un trade nato da un'uscita anticipata o da un rientro che cade dentro la finestra di
  un trade W3.2 si somma a quel trade nel Δ per trade (criterio 3).
- Placebo: il giorno d'evento si forza solo sui trade W3.2 in cui la variante ha avuto l'evento davvero; i trade nati da
  divergenze non ricevono eventi.
