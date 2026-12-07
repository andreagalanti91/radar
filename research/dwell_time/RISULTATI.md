# Risultati · Tempo di permanenza oltre un livello (dwell time) · 07/12/2026

PREREG.md e codice committati in bad1ac9 prima di qualsiasi dato (Deviazione 1 nella sez. 17 dello stesso commit).
Dati: Binance spot 1h BTCUSDT ed ETHUSDT dal 17/08/2017 al 06/12/2026 23:00 UTC (81.572 ore, 170 mancanti per entrambi = 127 assenti + 43 candele fuori griglia del 09/02/2018 scartate dal reindex;
manutenzioni Binance; 147/147 zip con checksum valido; chiusure giornaliere identiche a data/spot.csv ed eth_spot.csv sui 2.650
giorni in comune). Eventi dal 01/02/2018. W3.2 dai frame congelati con SRC = data/ al commit 62209f4 (fino al 06/12/2026).

## Verdetto
**Non funziona. Nessuna famiglia su 6 passa i criteri (0/6); W3.2 non cambia; la sez. 12 (filtro dello stop, presa di
profitto) non è stata eseguita, come preregistrato.** La permanenza oltre un livello non separa le rotture che proseguono da
quelle che invertono: il delta accettazione − rifiuto cambia segno fra periodi e asset per tutte le famiglie, e i rifiuti
NON portano a un'inversione media (rendimento a 7 giorni nel verso della rottura vicino a zero o positivo). I livelli restano
mappa informativa con l'affidabilità storica in `affidabilita_famiglie.json`: nessuna famiglia è più affidabile di livelli
spostati a caso.

## Test primario (C2: rifiuto ≤ 12 h, accettazione ≥ 24 h; delta = A − R a 7 giorni nel verso della rottura)
| Famiglia | BTC P1 | BTC P2 | ETH P1 | ETH P2 | S (media) | p placebo | p Holm | Criteri C1/C2/C3/C4 |
|---|---|---|---|---|---|---|---|---|
| L1 struttura | +0,39% | −0,59% | +3,50% | −2,69% | +0,15% | 0,44 | 1,00 | no/no/no/no |
| L2 estremi 20/55 g | −1,16% | +1,69% | −5,06% | −0,24% | −1,20% | 0,98 | 1,00 | no/no/no/no |
| L3 EMA21w | −7,40% | +3,99% | −8,60% | +7,34% | −1,17% | 0,77 | 1,00 | no/no/no/no (6–22 eventi per classe) |
| L4 tondi | −1,14% | +0,70% | −0,27% | +1,01% | +0,08% | 0,52 | 1,00 | no/no/no/no |
| L5 volume 30 g | −0,33% | +3,41% | +0,84% | +1,78% | +1,43% | 0,081 | 0,49 | no/no/**sì**/no |
| L6 TPO 30 g | −1,36% | +2,77% | +3,05% | −0,32% | +1,04% | 0,17 | 0,84 | no/no/no/no |
Eventi per cella: 24–120 per classe (L3: 6–22). Rifiuti = 60–71% delle rotture classificate (conferma la lezione 138).
L5 è l'unica vicina: 3 celle su 4, vicini coerenti, ma BTC P1 negativo, p 0,08 non corretto (0,49 con Holm) e il trade di
controllo perde in 3 celle su 4. Configurazioni vicine (delta7 su tutto il periodo): nessuna famiglia ha il segno stabile su
entrambi gli asset tranne L5 e L6; la quota su 72 ore (Q) dà segni opposti fra BTC ed ETH per L1 e L3 ed è negativa su ETH per L1–L4.

## Trade di controllo dal 2021 (C2; accettazione = segui, rifiuto = contro; 7 giorni; 10.000 $, 1x, 0,2% per lato)
| Strategia | BTC finale | DD | Trade | WR | MAR | ETH finale | DD | Trade | WR |
|---|---|---|---|---|---|---|---|---|---|
| W3.2 com'è (short aperto al mark) | 114.555 $ | −21,1% | 15 | 93% | 49,5 | 42.856 $ | −27,5% | 15 | 60% |
| Buy & hold | 16.013 $ | −76,6% | 1 | – | 0,78 | 19.507 $ | −79,3% | 1 | – |
| Dwell L1 | 3.219 $ | −70,8% | 110 | 47% | −0,96 | 4.269 $ | −85,5% | 103 | 51% |
| Dwell L2 | 6.906 $ | −72,9% | 123 | 55% | −0,42 | 2.030 $ | −87,9% | 111 | 47% |
| Dwell L3 | 6.673 $ | −44,2% | 32 | 50% | −0,75 | 10.278 $ | −63,1% | 33 | 64% |
| Dwell L4 | 4.598 $ | −82,6% | 134 | 50% | −0,65 | 2.984 $ | −90,1% | 153 | 52% |
| Dwell L5 | 4.553 $ | −74,3% | 138 | 44% | −0,73 | 11.089 $ | −80,9% | 125 | 51% |
| Dwell L6 | 4.395 $ | −71,5% | 112 | 46% | −0,78 | 2.385 $ | −90,7% | 101 | 46% |
Split 2021–23 / 2024→: nessuna famiglia sopra 10.000 $ in entrambe le metà su entrambi gli asset (es. L5 BTC 3,4k /
13,0k; ETH L3 6,2k / 16,5k). Senza il trade migliore tutte peggiorano ancora (trade.csv). Il trade non è una strategia candidata (sez. 10).

## Parte descrittiva per la legenda del Grafico (affidabilita_famiglie.json)
| Famiglia | BTC tenute (casuali) | BTC accettate +1 ATR (casuali) | ETH tenute (casuali) | ETH accettate +1 ATR (casuali) |
|---|---|---|---|---|
| L1 struttura | 40% (43%) | 75% (71%) | 41% (44%) | 71% (70%) |
| L2 estremi | 43% (40%) | 73% (73%) | 41% (40%) | 74% (73%) |
| L3 EMA21w | 46% (35%) | 100% su 15 (74%) | 43% (44%) | 65% su 17 (75%) |
| L4 tondi | 46% (43%) | 75% (68%) | 39% (43%) | 72% (70%) |
| L5 volume | 42% (40%) | 70% (70%) | 43% (41%) | 64% (73%) |
| L6 TPO | 40% (41%) | 63% (70%) | 38% (41%) | 72% (71%) |
Test (tocchi freschi) 67–429 per cella; tenuta = +1 ATR dal lato di partenza prima di 24 ore consecutive oltre; il resto è
quasi tutto rottura accettata entro 14 giorni. Nessun confronto supera Holm su 24 (minimo p corretto 0,12: L3 BTC, 15 eventi).
Il livello di struttura (L1, la mappa del tool) tiene un po' MENO di un livello casuale (40% contro 43%, differenza non significativa).

## Dicembre 2026 (risultati/dicembre_2026.csv)
BTC: rottura di 57.800 (L1, 03/12) e 55.000/50.000 (L4) accettate (≥ 50 ore sotto); 42.000 (minimo a 20/55 giorni, L2) rotto il 05/12 alle
12:00 e rifiutato in 1 ora: è il "poche ore sotto 42k" dell'utente, classificato rifiuto in tempo reale. Lo storico dice però
che un rifiuto non ha in media un esito migliore di un'accettazione: il rimbalzo a 48k è un caso, non una regola.

## Controlli e deviazioni
- Controlli bloccanti superati: caso sintetico con esiti noti, troncamento anti look-ahead (12 giorni per asset, tutte le
  famiglie e l'ATR), placebo a spostamento nullo = eventi reali; identità W3.2 al centesimo (BTC dal 2018 e dal 2021, ETH).
- Deviazione 1 (PREREG sez. 17): SRC = CSV di data/ al commit 62209f4, esportati in una cartella temporanea; radar/ e
  research/short_w2/ identici fra 62209f4 e HEAD (git diff vuoto). Taglio CUT = 2026-12-06 (= il default).
- Deviazione 2 (bug, livelli_fam.py `carica_orario`): con pandas 3 `parse_dates=True` non convertiva l'indice orario (formati
  misti "…:00.000" e "…:00"): ore tutte vuote, il primo lancio di esegui.py si è fermato con un errore prima di produrre
  qualsiasi risultato. Correzione: `pd.to_datetime(index, format="ISO8601")`. Nessuna regola, soglia o criterio cambiati;
  senza la correzione non esisterebbe alcun risultato.
- Deviazione 3 (affidabilita.py, non previsto dal PREREG): integrazione descrittiva chiesta dal coordinatore dopo il PREREG
  (quota rifiutate, rotture accettate che proseguono di 1 ATR contro 200 placebo, frase della legenda). La correzione di Holm
  sui 24 confronti descrittivi e la regola "meglio_del_caso" (p Holm < 0,10) sono state fissate DOPO aver visto i p grezzi
  (L3 BTC p 0,005 su 15 eventi, L4 BTC 0,09, L3 BTC tenute 0,085). Non tocca i criteri della sez. 9.
- Un secondo lancio di esegui.py (solo per rigenerare il JSON) è stato interrotto dal riavvio del container mentre ricostruiva
  i livelli: ha riscritto solo le cache dati/livelli_BTC e giorni_BTC (deterministiche, integre). Tutti i file di risultati/
  vengono dal lancio completo delle 08:11–08:14 UTC; affidabilita.py rilanciato dopo, stessi numeri.

## Revisione indipendente (07/12/2026)
Verdetto 0/6 confermato; nessun look-ahead (livelli ed esiti ricalcolati identici con dati troncati a 3 date); modifica a
livelli_fam.py solo parsing; placebo e Holm corretti. Correzioni applicate: DD BTC L6 −71,5%; eventi per cella 24–120; 170 ore
mancanti spiegate; W3.2 114.555 $ = short aperto al mark, 114.524 $ chiudendolo con la commissione (convenzione di
research/tp_capitolazione, 31 $ di differenza; ETH 42.856/42.847 $).
**Metrica "rotture accettate che proseguono di 1 ATR" (affidabilita_famiglie.json): NON è una previsione.** Parte da tc+1, ma nel
53–77% delle accettazioni il prezzo aveva già toccato L ± 1 ATR prima che l'accettazione fosse nota (28–50% già oltre alla
chiusura di tc); L3 BTC «100%» = 11 casi su 15 già toccati. Il confronto col placebo resta valido (stessa struttura), il numero
assoluto no: nel tool la legenda usa solo la tenuta (incluse false rotture, ~2/3 delle tenute) contro livelli casuali e il numero
di test. Rifarla misurando solo da tc ed escludendo i casi già oltre richiederebbe un nuovo PREREG.
