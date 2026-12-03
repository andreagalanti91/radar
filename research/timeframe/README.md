# W3.2 su altri timeframe e flusso perp multi-exchange · 01–02/12/2026

PREREG `1e179aa` (committato da solo con il motore `engine.py`, prima di qualsiasi risultato).

## Verdetto
- **La candela settimanale chiusa la domenica resta la scelta migliore.** Nessun timeframe (4 ore, 1, 2, 3, 4, 5, 10, 14 giorni),
  in nessuna delle due versioni, passa i criteri: per ognuno almeno un periodo fra BTC dal 2018, BTC dal 2021, ETH, IS e OOS è
  peggiore della domenica, quasi sempre con calo massimo molto più profondo.
- **Fra i 7 giorni di chiusura della candela settimanale la domenica è 1ª** su BTC dal 2018, BTC dal 2021, ETH dal 2021 e BTC
  2023–26, **2ª** su BTC 2018–22, ETH 2021–22 ed ETH 2023–26 (aggiorna la lezione 94: allora nel 2018–20 era quarta).
- **Flusso perp Binance + Bybit + OKX (Coinalyze):** non passa. Dal 07/2021 migliora BTC (60.831 contro 55.730 $, OOS identico)
  ma peggiora ETH (18.294 contro 22.681 $, calo −33,7% contro −27,5%). Il flusso di Binance resta quello in uso.
- W3.2 non cambia.

## Domanda 1 · timeframe (mediana sulle fasi di ancoraggio, CAGR/DD; W3.2 = 7 giorni chiusura domenica)
Riferimento W3.2: BTC dal 2018 1,16 (242.655 $), BTC dal 2021 2,07 (84.761 $), ETH 0,96 (39.558 $); IS/OOS BTC 1,23/1,33,
ETH 2,30/0,64. Tabelle complete in `riassunto.txt`, dati in `risultati.csv` (896 simulazioni).

| Candela | Versione a (stessi parametri in candele) BTC18 · BTC21 · ETH | Versione b (stesso orizzonte in giorni) BTC18 · BTC21 · ETH | Operazioni BTC dal 2021 (a / b) |
|---|---|---|---|
| 4 ore | −0,11 · −0,33 · −0,27 (DD −89%) | 0,39 · 0,40 · 0,05 | 631 / 192 |
| 1 giorno | 1,08 · 0,66 · **1,33** | 0,44 · 0,41 · −0,03 | 105 / 46 |
| 2 giorni | 0,95 · 0,55 · 0,29 | 0,48 · 0,66 · 0,06 | 53 / 32 |
| 3 giorni | 0,45 · 0,21 · 0,17 | 0,64 · 0,81 · 0,25 | 37 / 24 |
| 4 giorni | 0,76 · 0,39 · 0,33 | 0,52 · 0,43 · 0,42 | 27 / 23 |
| 5 giorni | 1,00 · 0,97 · 0,33 | 0,65 · 0,66 · 0,32 | 20 / 19 |
| **7 giorni (mediana 7 fasi)** | 1,04 · 1,39 · 0,40 | = | 16 |
| **7 giorni domenica (W3.2)** | **1,16 · 2,07 · 0,96** | = | 14 |
| 10 giorni | 0,53 · 0,91 · 0,15 | 0,61 · 1,18 · 0,41 | 11 / 15 |
| 14 giorni | 0,14 · 0,01 · 0,15 | 0,56 · 0,85 · 0,21 | 13 / 14 |

**Il giornaliero su ETH** (versione a: 108.936 $, CAGR/DD 1,33, anche 2023–26 1,17 contro 0,64) è l'unico caso che batte W3.2 su
un asset, ma è una sola configurazione (con 1 giorno c'è una sola fase: la "mediana sulle fasi" non misura robustezza) scelta a
posteriori: 84 operazioni con WR 42%, i 3 migliori valgono il 60% del rendimento (senza: ×2,38 contro ×3,96 di W3.2), il solo
2021 fa +207%. Su BTC dal 2021 fa 0,66 con calo −45,5%, 105 operazioni, 2025 −13% e i 3 migliori l'81%. Non è un candidato: va
ripreso solo con un nuovo PREREG su dati futuri. Nel 2018–22 su BTC molte candele brevi (2–5 giorni) battono la domenica, ma crollano nel 2023–26: è il segno dell'adattamento
al periodo, non di un vantaggio.

### Giorno di chiusura della candela settimanale (versione a, CAGR/DD)
| Giorno | BTC 2018 | BTC 2021 | ETH 2021 | BTC IS | BTC OOS | ETH IS | ETH OOS |
|---|---|---|---|---|---|---|---|
| lun | 1,04 | 1,39 | 0,62 | 1,04 | 1,30 | 0,67 | 0,76 |
| mar | 1,10 | 1,29 | 0,40 | 1,16 | 1,19 | 0,38 | 0,59 |
| mer | 0,95 | 0,93 | 0,35 | 1,08 | 0,96 | 0,42 | 0,46 |
| gio | 0,48 | 0,72 | 0,52 | 0,62 | 0,32 | 3,98 | 0,21 |
| ven | 0,63 | 1,56 | 0,25 | 0,70 | 0,80 | 0,97 | 0,12 |
| sab | 1,06 | 1,57 | 0,30 | 1,26 | 0,78 | 0,63 | 0,43 |
| **dom** | **1,16** | **2,07** | **0,96** | 1,23 | **1,33** | 2,30 | 0,64 |
Finale BTC dal 2021: domenica 84.761 $, mediana degli altri 6 giorni 59.885 $, peggiore 40.424 $ (mercoledì).

### Esplorativo · ora di chiusura della candela settimanale (fuori dal PREREG, suggerito dalla revisione)
Candela di 7 giorni chiusa ogni 4 ore (42 istanti, trailing sulle chiusure giornaliere come W3.2, `ora_chiusura.py`). La chiusura
di W3.2 (domenica a mezzanotte UTC) è **1ª su 42 su BTC dal 2021** (2,04), **2ª su ETH dal 2021** e su BTC 2023–26, 5ª su BTC dal
2018 e 8ª su ETH 2023–26; mediane 1,29 (BTC 2021) e 0,45 (ETH). La domenica a mezzanotte è fra le chiusure migliori anche ora per
ora, ma la distanza dalla mediana resta l'attesa realistica (lezione 94).

## Domanda 2 · flusso perp multi-exchange (Coinalyze, storico giornaliero dal 2020)
- Storico: BTC Binance dal 09/2019, OKX dal 03/2020, Bybit dal 04/2020; ETH Bybit dal 10/2020. Verifica: il volume Binance di
  Coinalyze coincide con l'archivio ufficiale (rapporto 1,00; correlazione del flusso giornaliero 0,999).
- Peso negli ultimi 12 mesi del volume perp: BTC Binance 50,5%, OKX 27,4%, Bybit 22,1%; ETH Binance 47,0%, OKX 38,6%, Bybit 14,4%.
- Il flusso aggregato è molto simile a quello di Binance: correlazione 0,98 (BTC) e 0,96 (ETH); segno diverso in 12 domeniche su
  283 per BTC e 21 per ETH dal 07/2021.

| Dal 01/07/2021 | W3.2 (Binance) | W3.2 con flusso aggregato |
|---|---|---|
| BTC intero | 55.730 $ · CAGR/DD 1,77 · DD −21,1% · 13 op · WR 92% | 60.831 $ · 1,88 · −21,1% · 13 · 92% |
| BTC IS / OOS | 2,26 / 1,33 | 2,61 / 1,33 (identico) |
| ETH intero | 22.681 $ · 0,60 · −27,5% · 14 · 54% | 18.294 $ · 0,35 · −33,7% · 17 · 50% |
| ETH IS / OOS | 0,46 / 0,64 | 0,01 / 0,45 |

## Cosa abbiamo imparato
- Il ritmo settimanale non è un dettaglio: candele più brevi moltiplicano le operazioni (da 14 a 105 su BTC col giornaliero, 631
  col 4 ore) e i falsi segnali; il calo massimo peggiora quasi sempre di 15–60 punti.
- Allungare le medie in proporzione (versione b) riduce il rumore ma non recupera: il vantaggio della settimana non è solo la
  lunghezza delle medie, ma anche la decisione presa una volta alla settimana sul flusso dei perp.
- La domenica è la migliore anche con i dati aggiornati ed ETH; resta valida la cautela della lezione 94: la mediana dei giorni è
  l'attesa realistica.
- Il flusso di più exchange dice quasi la stessa cosa di Binance; dove differisce non aiuta in modo coerente.

## Revisione critica (radar-review, 01–02/12): confermato
Motore (stesse operazioni di radar.weekly), candele e fasi, decisione da 1 giorno e candela da 3 giorni ricalcolate a mano, 4 ore,
versione b, allineamento dei giorni, criteri del PREREG e Domanda 2 verificati. Corretti nel testo: il giornaliero su ETH (sopra),
la differenza della verifica (commissione d'uscita della posizione aperta più la prima candela parziale del 01/09/2019 che
`weekly_bars` include e il motore scarta: ~0,04 punti su 3 operazioni), la nota sulla 14 giorni e sul 4 ore (sotto).

## Limiti
- La domenica in BTC 2023–26 è prima quasi a pari merito (1,33 contro lunedì 1,30); ETH 2021–22 ha 5 operazioni: classifica poco
  informativa. Il WR del motore esclude la posizione aperta (n la include).
- 14 giorni: sui frame dal 09/2019 la SMA a 40 candele è valida solo dal ~21/03/2021 (BTC/ETH 2021 perdono il primo trimestre); in
  versione b EMA20 ed EMA21 coincidono (10) e la signal del MACD scende a 2. La conclusione non cambia (male anche su BTC dal 2018).
- 4 ore: la decisione delle 04:00 UTC usa il flusso del giorno prima, che dall'archivio Binance potrebbe non essere ancora
  pubblicato (lieve ottimismo, irrilevante: è il timeframe peggiore). Trailing sulle chiusure a 4 ore (è la versione "4 ore" pura).
- OKX su ETH pesa l'85% di Binance in volume: plausibile, non verificato su un archivio OKX; un fattore costante cambierebbe solo il
  peso di OKX, non l'esito. Coinalyze include il giorno 01/12 incompleto: da escludere in un uso dal vivo.
- 4 ore: flusso e funding sono giornalieri (non esiste uno storico gratuito a 4 ore del flusso perp dal 2018); prezzi spot 1h Binance.
- Fasi della versione b e 4 ore: stessa logica di W3.2, nessuna ottimizzazione dei parametri per timeframe.
- Coinalyze: stesso giorno UTC; il volume degli exchange diversi da Binance non è verificabile su un archivio ufficiale.
- I dati dei frame si fermano al 24/11/2026.
