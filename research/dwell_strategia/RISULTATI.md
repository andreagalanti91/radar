# Strategia propria dai Dwell Levels · RISULTATI (16/12/2026)

Richiesta dell'utente (16/12/2026): «formare una nostra strategia partendo dai dwell level, un algoritmo profittevole, confrontato».
PREREG e codice nel commit 022fc920, invariati; `python3 -I ds_run.py --fase2` eseguito **una sola volta** (1.113 s; commit 85ec2908).
Nessuna deviazione. Dati Binance UM 1m 01/2020 → 30/11/2026, funding reale. Dettagli in `risultati.txt`, `varianti.csv`,
`verdetti.csv`, `placebo.csv`, `vicini.csv`, `anni.csv`, `aggiunte.csv`, `confronti.csv`, `trade_*.csv`.

## Verdetto: 18 varianti su 18 respinte, come atteso a priori
Dal 01/01/2021, 10.000 $, rischio 1% (nozionale ≤ 3x), ritardo 1, costi base:

| Gruppo | Capitale finale | Trade | PF |
|---|---|---|---|
| Migliore: L10-Rc-F (rimbalzo confermato, livelli a 10 giorni, filtro funding/OI) | 11.852 $ (+18,5%) | 101 | 1,28 |
| Rimbalzo con ordine al livello (R-ord), 6 varianti | 1.100–8.659 $ | 1.735–3.827 | 0,88–0,99 |
| Rimbalzo con conferma (R-conf), altre 5 | 5.441–9.986 $ | 157–514 | 0,79–1,00 |
| Rottura (B), 6 varianti | 3.051–7.786 $ | 481–2.645 | 0,73–0,85 |
| W3.2 BTC (in uso) | 85.186 $ (+752%, DD −21,1%) | 14 | |
| W3.2 BTC+ETH 50/50 | 62.500 $ (+525%, DD −20,2%) | 29 | |
| Buy & hold BTC / ETH | 20.581 $ / 22.584 $ (DD −77% / −79%) | | |

- **L10-Rc-F è rumore**: sviluppo +27% (78 trade, +0,32R ± 0,18), prova −8% (26 trade, −0,32R ± 0,23, PF 0,56): inversione di
  circa 2,2 errori standard. Senza i 3 trade migliori lo sviluppo scende a +12% (un trade vale 5,9R, BTC short 03/03/2022) e la prova
  a −13%. BTC +0,28R, ETH +0,02R. 2025 −0,49R, 2026 −0,17R. Vicini: 0/6 positivi in prova. Dal 2021 z = 1,2, sotto il massimo atteso
  fra 18 varianti di puro rumore (circa 1,8–2). Combinata 50/50 con W3.2 abbassa il MAR da 2,07 a 1,62.
- **Ordine fermo al livello** (3.000+ trade): R lordo +0,03R solo con esecuzione al tocco; i costi (0,054–0,066R a trade) lo rendono
  negativo.
- **Rottura**: negativa ovunque.
- **Zone storiche (LS40) contro livelli a 10 giorni (L10)**: nessun miglioramento.

## Correzioni della revisione indipendente (nessun numero cambia)
1. Le aggiunte segnate True in `aggiunte.csv` (L10-Rc T, LS40-Ro F, LS40-Rc F, LS40-B T) non sono interpretabili: nessuna differenza
   in R supera 2 errori standard (massimo z = 1,8, L10-Rc-F in sviluppo, che in prova diventa −0,3). Vengono dalla riduzione dei trade,
   non da un vantaggio per trade. Il filtro F non «aggiunge».
2. Il solo p di Holm sotto 0,05 del giro è L10-Rc-F sviluppo, placebo (a), 0,036 (minimo raggiungibile con B = 500); il placebo (b)
   dà 0,40 e la prova si inverte (−0,32R ± 0,23; p grezzi 0,88 e 0,84).
3. L'R lordo positivo di R-ord (+0,03 sviluppo / +0,02 prova) sparisce nello stress con penetrazione dello 0,05% (−0,01 / −0,00): è
   prodotto dalle esecuzioni al tocco del livello. Anche a costo zero R-ord non si distingue dal placebo (b) (p 0,11 e 0,40).
4. Le varianti LS non hanno trade nel 2020 e pochi nel 2021 (LS40-B: 16): il loro sviluppo è di fatto 2022–24. Il placebo (a) delle LS
   sparge i livelli su tutta la storia, meno densi vicino al prezzo delle zone reali: poco comparabile per geometria, nessun verdetto cambia.
5. Perdita massima per trade: −1,34R (R-ord, apertura oltre lo stop), −1,21R (R-conf).

Revisione indipendente: nessun look-ahead (ordine eseguito solo ad attraversamento, ATR dell'ultima barra chiusa, zone con i soli giorni
precedenti, tendenza su settimane chiuse, funding regolati e OI a t − 5 minuti); numeri chiave riprodotti dai file dei trade; nessuna
modifica fra il commit del PREREG e l'esecuzione.

## Cosa resta
Nessun giro successivo motivato dai dati: la famiglia «livello di permanenza intraday» è chiusa (lezioni 140, 145, 149, 150). Si
riaprirebbe solo con informazione nuova e non di prezzo, preregistrata con almeno 300 trade attesi in prova. Nel Grafico i Dwell Levels
restano come mappa, non come segnale. W3.2 non cambia.
