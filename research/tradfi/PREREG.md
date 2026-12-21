# PREREG · W3.2 sul TradFi (scanner esteso) · fase 1 · 21/12/2026

Richiesta dell'utente: «Vorrei ampliare tutto il nostro algoritmo di scanner anche per il TradFi» → «Procedi con tutto».
Scritto **prima di qualunque rendimento di variante sui dati TradFi**. Finora eseguiti solo: scaricamento, controlli di qualità
(buchi, salti, prezzi ≤ 0), date e conteggi di righe (DATI.md, qualita.csv, universo_hip3.csv); test del motore su dati sintetici;
scarto 0 contro `radar.weekly.simulate` su BTC (dati di `data/`); percorso intero sui frame reali con i rendimenti giornalieri
rimescolati (`--prova-pipeline`: stampa solo tempi e «0 passano»). Da committare **da solo o insieme a DATI.md, codice
(`tf_*.py`, `test_tf.py`) e `dati_impronte.csv`, prima di `python3 -I research/tradfi/tf_run.py --fase2`** (lezione 132,
"Errori operativi"). Ogni deviazione si scrive in fondo e si committa prima di rilanciare.

## 0. Cosa è già noto (non si riscopre)
Lezioni 74, 104, 118, 123: W2/W3.1/W3.2 **senza flusso perp** non si trasferiscono a indici, azioni (0/124 dal 2020, anche con
Chaikin 20), oro e argento; il trend multi-asset dimezza DD e rendimento insieme e non batte il compra e tieni. Motivi nuovi per
riprovare: (a) storia lunga 2000–2026 con due campioni indipendenti (prima: dal 2020 o un solo periodo); (b) classi mai provate
con W3.2: settori USA, valute, energia; (c) filtro di forza relativa; (d) l'universo è vincolato a ciò che si può operare sui
perp HIP-3 di Hyperliquid (DATI.md §2).

## 1. Domanda
Per ciascuna classe TradFi, W3.2 con le sole regole di prezzo (P), con un filtro di forza relativa (RS) o con una pressione di
volume al posto del flusso perp (V) batte **sia** il compra e tieni (BH) **sia** una tendenza banale (T40) in CAGR/DD, in
sviluppo e in prova, e regge Holm, i vicini, il placebo e la rimozione dei 3 trade migliori?

## 2. Universo (fissato dai file di dati: DATI.md; nessuna sostituzione dopo i risultati)
| classe | asset | fonte | storia | note |
|---|---|---|---|---|
| indice | SPX, OEX (S&P 100), DJX (Dow/100) | Cboe | 1975 / 1983 / 1997 | solo prezzo: dividendo annuo dichiarato 1,9 / 1,9 / 2,1% |
| settore | 12 settori USA Fama-French (NoDur, Durbl, Manuf, Enrgy, Chems, BusEq, Telcm, Utils, Shops, Hlth, Money, Other) | K. French | 1926 → 30/10/2026 | rendimento totale, pesi di capitalizzazione: sostituti degli ETF settoriali, senza sopravvivenza |
| energia | Brent, gasolio da riscaldamento NY | EIA | 1987 / 1986 | spot: nessun costo di rinnovo dei future (limite) |
| valuta | EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, USDCAD | BCE | 1999 | cambi di riferimento; nessun differenziale di tasso (limite) |
| azione | S&P 500 punto nel tempo (1.196 ticker dal 2000, elenco fja05680/sp500) | **nessuna fonte di prezzi utilizzabile** | — | la classe gira solo con una fonte con i delistati (DATI.md §1.3); altrimenti i suoi 3 test restano nella famiglia con p = 1 |
| perp HIP-3 | 197 mercati vivi su 353 (azioni 142, ETF 25, indici 5, materie prime 9, valute 3, altri 13; DATI.md §2) | Hyperliquid | dal 13/10/2025 (mediana 148 giorni) | **solo descrittivo** (storia < 60 settimane: la SMA 40 settimane non lascia un campione) |

Esclusi per qualità **prima** di ogni esito (DATI.md §3): WTI (prezzo negativo il 20/04/2020), gas Henry Hub spot (65 salti
giornalieri oltre il 25%, buchi fino a 41 giorni). Nasdaq-100, Nikkei, indici europei, oro, argento e rame non hanno
storia lunga da fonti utilizzabili senza chiave: dichiarato, non sostituito (DATI.md §1.2).
Riferimento della forza relativa: mercato USA Fama-French (Mkt-RF + RF) per settori e azioni. RS sugli indici non si testa
(OEX e DJX sono quasi l'S&P 500).

## 3. Convenzioni
- Barre settimanali **W-FRI**; decisione all'ultima seduta della settimana (il venerdì, o il giorno prima se il venerdì la borsa è
  chiusa: il calendario è noto in anticipo); esecuzione alla **prima seduta successiva** (il lunedì).
- Serie con OHLC (XSP, azioni): ingresso e uscite settimanali all'apertura; stop e trailing sui massimi/minimi giornalieri.
  Serie di **sola chiusura** (tutte le classi a storia lunga): open = high = low = close; ingresso e uscita alla chiusura della
  prima seduta dopo la decisione; stop controllati e riempiti sulle chiusure; ATR settimanale dalle chiusure (più piccolo del
  vero: §9 misura l'effetto).
- Perp HIP-3 (descrittivo): candele giornaliere UTC 7 giorni su 7, barre W-FRI (sabato–venerdì), decisione alla chiusura UTC
  del venerdì, esecuzione all'apertura UTC del primo giorno lunedì–venerdì, stop controllati ogni giorno, funding reale (somma
  oraria) pagato o incassato da long e short.
- Prezzi: indici Cboe = solo prezzo (si aggiunge il dividendo dichiarato come rateo giornaliero: incassato dai long e da BH, pagato
  dagli short); settori = rendimento totale (dividendi inclusi); energia e valute = spot; azioni = prezzi rettificati per
  frazionamenti e dividendi. La liquidità non rende nulla (come W3.2 su BTC), per tutte le regole e per BH.

## 4. Varianti (motore `tf_engine.py`, configurazioni in `tf_varianti.py`)
Regole comuni = W3.2 di `radar/weekly.py` con le costanti lette da lì: regime SMA40/EMA20, ingresso sul lato giusto della EMA21,
filtro F1 (MACD 8/21/5 nei trend ≥ 16 settimane), stop iniziale e trailing 2,5 ATRw a cricchetto, uscita alla chiusura
settimanale oltre la EMA21, **rischio 25% allo stop** (esposizione = min(1; 0,25 / (2,5·ATRw/chiusura))), 1x, long e short.
- **P** (primaria): senza condizione di flusso e senza uscita per distribuzione (niente funding).
- **RS** (primaria): P + long solo se il rendimento a 26 settimane supera quello del riferimento, short solo se è sotto.
- **V** (primaria, solo dove c'è il volume: azioni): P + pressione di volume 14 sedute (volume con il segno della chiusura, diviso
  il volume, z-score su 180 sedute, poi la stessa media di 3 giorni ritardata di 1 di `live_flow`): long se > 0, short se < 0.
- **Vicini fissati** (criterio K4, non sono test): P → stop/trailing 2,0 e 3,0 ATRw, SMA 30 e 50; RS → 13 e 52 settimane;
  V → 7 e 28 sedute.
- **Confronti**: **BH** (compra al primo giorno del campione, costi d'ingresso e d'uscita) e **T40** (long 1x se la chiusura
  settimanale è sopra la SMA 40, altrimenti fuori; stesse decisioni, esecuzioni e costi; per le valute la coppia come quotata).

## 5. Costi (per lato)
Indici, settori, energia, valute, azioni: commissione 0,05% + slittamento 0,05%. Prestito sugli short: indici e settori 0,5%
annuo (ETF), azioni 1,0% annuo (stima prudente, dichiarata), energia e valute 0. Perp HIP-3 (descrittivo): taker 0,09%
prudente + slittamento 0,05% + funding reale.

## 6. Dimensione e paniere
Ogni asset ha il suo capitale (come BTC ed ETH e lo scanner): 10.000 $ divisi in parti uguali all'inizio del campione, nessun
ribilanciamento; equity del paniere = somma, calendario unione con l'ultimo valore. Azioni: ingressi solo se il titolo è nell'S&P
500 alla decisione (le uscite non dipendono dall'appartenenza); fino all'ingresso nell'indice la quota resta liquida.

## 7. Periodi e famiglia dei test
- **Sviluppo** 01/01/2000 → 31/12/2017, **prova** 01/01/2018 → 18/12/2026 (settori fino al 30/10/2026). Ogni campione riparte
  da 10.000 $ e da flat; gli indicatori usano la storia precedente.
- Descrittivi (non cambiano i verdetti): dal 01/01/2021 (tabella per l'utente), fette 2018–20, 2021–23, 2024–oggi.
- **Famiglia di Holm, m = 8**: P·indice, P·settore, P·energia, P·valuta, P·azione, RS·settore, RS·azione, V·azione.

## 8. Criteri (tutti, per test; "passa" = K1–K6)
- **K1** CAGR/DD del paniere > BH **e** > T40, in sviluppo **e** in prova.
- **K2** p corretto con Holm (m = 8) < 0,05. p = bootstrap a blocchi mobili (63 sedute, 5.000 repliche, seme 7) di
  Δ = CAGR/DD(variante) − CAGR/DD(confronto migliore in prova), unilaterale: (1 + #{Δ* ≤ 0}) / (B + 1); IC 90%.
- **K3** senza i 3 trade con il contributo in dollari più alto (giorni del trade resi piatti) il paniere in prova batte ancora
  BH e T40.
- **K4** vicini che soddisfano K1 in entrambi i campioni: P ≥ 3 su 4, RS 2 su 2, V 2 su 2.
- **K5** placebo (base casuale nello stesso periodo): per asset gli stessi trade (durata, verso, esposizione) in ordine e
  posizione casuali nel campione, 2.000 prove, seme 7, equity semplificata uguale per variante e placebo; p ≤ 0,05 in prova e
  p ≤ 0,5 in sviluppo.
- **K6** almeno 30 trade nel paniere in prova e DD giornaliero del paniere in prova ≥ −35%.

## 9. Controlli non inferenziali (stampati, non cambiano verdetti)
- Scarto del motore contro `radar.weekly.simulate` su BTC (deve essere 0; se non lo è la fase 2 si ferma).
- **Fedeltà della convenzione "sola chiusura"**: W3.2-P con OHLC e con O=H=L=C su BTC dal 2021 (W-SUN) e XSP dal 2010 (W-FRI).
  Se su XSP |ΔCAGR/DD| > 0,15 o i trade cambiano di oltre il 30%, il README etichetta i risultati di sola chiusura come
  «approssimati con scarto rilevante».
- Per asset (capitale finale, DD, trade, WR), fette temporali, HIP-3 (date, liquidità, funding annuo medio e mediano per classe).
- 2021–23 / 2024–oggi e dal 2021 con 10.000 $ a 1x (preferenza dell'utente), con BH, T40 e W3.2 di BTC nello stesso periodo.

## 10. Esiti che verranno stampati (conteggio anticipato)
Inferenziali: **8 p di Holm** (gli unici che possono dare «passa»). Condizioni necessarie stampate: 8 × (K1 ×2 campioni, K3, K4,
K5 ×2, K6) = 56 esiti booleani, 16 p di placebo (non corretti: aggiungono condizioni, non le allentano), 8 IC. Descrittivi:
per classe × {P, RS, V, BH, T40} × 4 periodi (≤ 100 righe), righe per asset, 4 righe di fedeltà, la tabella HIP-3. Nessun
descrittivo può promuovere qualcosa; il migliore fra righe descrittive non si sceglie.

## 11. Attesa a priori
Respinte quasi tutte: P·indice (in sviluppo aiuta nei bear 2000–02 e 2008, in prova sotto BH; ≈ T40, lezione 104), P·settore e
RS·settore (trend regolari, lezione 74), P·energia (spot con salti, 2 asset). P·valuta è la più incerta: BH delle valute è circa
nullo e K1 può passare per costruzione, ma bootstrap e placebo dovrebbero respingerla. Probabilità che almeno una classe passi:
circa 15%. Azioni: non eseguibili senza fonte; se lo diventano, attesa come la lezione 123 (respinte).

## 12. Uso del risultato (scanner)
Solo le classi che **passano** entrano nello scanner TradFi, con la variante che passa e senza scegliere gli asset migliori
(lezione 123); per i mercati HIP-3 della classe il segnale si calcola sul sottostante finché il perp non ha 60 settimane di
storia (fonte dal vivo da decidere dopo i risultati: EIA è settimanale, BCE e Cboe giornalieri). Se nessuna classe passa, lo
scanner TradFi resta descrittivo (stato di W3.2-P etichettato «non convalidato», o nessuna sezione: decide l'utente).

## 13. Limiti dichiarati
Sola chiusura per tutte le classi a storia lunga; riferimento RS delle azioni (Fama-French) fermo al 30/10/2026 (dopo, nessun
nuovo ingresso RS); energia spot senza rinnovo dei future; valute senza differenziale di tasso;
indici di solo prezzo con dividendo costante; settori Fama-French come sostituti degli ETF (non negoziabili tali e quali); nessun
volume nelle classi a storia lunga (V solo sulle azioni); azioni senza fonte; HIP-3 troppo breve per un test.

## 14. Tempi (tf_run.py --stima, su sintetico della stessa forma)
Classi a storia lunga (23 asset, 5 test): circa 2–3 minuti (percorso intero sui frame reali con rendimenti rimescolati, B pieni: 84 s per i 5 test; con descrittivi, fedeltà e HIP-3 circa 2–3 minuti). Classe azioni, se arriva una fonte (circa 700–1.200 titoli, 3 test):
1–3 ore (in gran parte il placebo).

## Deviazioni
(nessuna)

## ADDENDUM · 21/12/2026 (dopo la fase 2, solo parte descrittiva)
La fase 2 (commit 2edf4ee9) ha scritto `risultati/verdetti.csv`, `panieri.csv`, `per_asset.csv` e `fase2.log` (esiti
committati così come sono) e si è interrotta subito dopo, nel passo **descrittivo** non decisivo: `descrittivo()` provava
W3.2-RS anche su classi senza serie di riferimento (`ValueError: W3.2-RS senza serie di riferimento`). Correzione: RS si salta
dove manca il riferimento; nuovo comando `--completa-descrittivo` che scrive solo `descrittivo.csv`, `fedelta.csv`, `hip3.csv`
e rifiuta se i verdetti mancano o se il descrittivo esiste già. I verdetti (K1–K6, Holm) non vengono ricalcolati né toccati.
