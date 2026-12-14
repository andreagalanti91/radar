# Dwell Levels (Chento), «da livello a livello» · RISULTATI (14/12/2026)

PREREG e codice nel commit abd202ec, invariati. `python3 -I dl_run.py --fase2` lanciato **una sola volta** (1.116 s; placebo (a)
500 ripetizioni, (b) 2.000). **Nessuna deviazione.** Dati Binance UM 1m 01/2020 → 30/11/2026, funding reale. Dettagli in
`risultati.txt`, `varianti.csv`, `anni.csv`, `placebo.csv`, `vicini.csv`, `verdetti.csv` e `trade_V1..V6.csv` (ritardo 1,
costi base).

## Verdetto: tutte le 6 varianti respinte, come atteso a priori
- Nessuna variante ha un rendimento positivo in prova, nemmeno a un solo ritardo. Il PF in prova va da 0,45 a 0,84.
- Il lordo in R è circa 0 in sviluppo (da −0,01 a +0,10) e negativo in prova (da −0,01 a −0,32). Il problema non sono i costi
  (0,07–0,08R a giro con il filtro, circa 0,05R senza): il movimento «da livello a livello» non c'è.
- La precisione (WR) non indica un vantaggio: 30–36% con target a ≥ 1,5R e 59–61% senza filtro (V6), ma entrambe con R lordo ≈ 0.
- Placebo: nessun p di Holm < 0,05 in nessuna delle 4 famiglie (minimo 0,24).
- Vicini: 0 su 14 (13 per V6) con rendimento > 0 e PF ≥ 1,1 in entrambi i campioni. Nessun vicino, nemmeno fra quelli di sola
  uscita, è positivo in entrambi.
- **Il filtro RR ≥ 1,5 non aggiunge**: R netto di V1 contro V6 −0,02 contro −0,06 in sviluppo, −0,25 contro −0,06 in prova.
- **Le uscite a scalini non aggiungono**: V4 contro V1 R +0,03 contro −0,02 in sviluppo, −0,40 contro −0,25 in prova.
- **La versione dell'esempio di Chento (V5) è la peggiore fra quelle con filtro**: −41% in sviluppo, −39% in prova.
- La lettura fedele dell'esempio di Chento (T1 poi T2, circa 2R sul secondo) è V5, non V1 (etichettata nel PREREG come «la
  regola come descritta»). Anche V5 è respinta. Non è testato l'ingresso di Chento con ordine al livello, senza conferma della
  chiusura: è la variante proposta per un giro futuro (V7, non eseguita; attesa a priori «respinta»).
- Due dei cinque livelli dell'esempio (49.568 = stop e 46.362 = T1) non sono stati riconosciuti come picchi a 10 giorni: parte
  della geometria di Chento può venire da livelli più vecchi.
- Revisione indipendente: V1, V5 e V6 riprodotte esattamente con livelli ricalcolati da zero; nessun look-ahead;
  `radar/dwell_levels.py` dà gli stessi livelli di `dl_levels.py` in 300 giorni su 300 (1.168 livelli, scarto ≤ 0,05 $). La
  riserva OKX del Grafico usa un volume diverso, quindi lì i livelli possono differire; il Grafico mostra al massimo 6 livelli per
  lato.

## Tabella (10.000 $, rischio 1%, BTC + ETH in un conto, costi e funding inclusi)
| | Campione | Rit. 0 | **Rit. 1** | Rit. 5 | Stress 1 | Trade | WR | PF | R lordo | R netto | DD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 L+S, T1, RR(T1) | sviluppo | −10,7% | **−12,0%** | −14,0% | −22,7% | 418 | 36% | 0,95 | +0,05 | −0,02 | −20,0% |
| | prova | −22,4% | **−23,3%** | −19,8% | −25,7% | 104 | 30% | 0,65 | −0,16 | −0,25 | −25,6% |
| V2 solo short | sviluppo | −7,6% | **−6,2%** | −4,2% | −12,3% | 221 | 35% | 0,96 | +0,05 | −0,02 | −15,8% |
| | prova | −7,9% | **−8,2%** | −8,5% | −9,4% | 42 | 31% | 0,71 | −0,12 | −0,20 | −10,8% |
| V3 solo long | sviluppo | −3,8% | **−6,5%** | −12,3% | −12,2% | 205 | 36% | 0,95 | +0,06 | −0,02 | −19,5% |
| | prova | −14,4% | **−15,1%** | −10,9% | −16,7% | 63 | 30% | 0,64 | −0,16 | −0,25 | −17,0% |
| V4 scalini, RR(T1) | sviluppo | +5,2% | **+5,1%** | +0,6% | −2,7% | 250 | 35% | 1,03 | +0,10 | +0,03 | −13,9% |
| | prova | −19,4% | **−20,1%** | −19,5% | −21,3% | 55 | 26% | 0,45 | −0,32 | −0,40 | −21,1% |
| V5 scalini, RR(T2) | sviluppo | −36,7% | **−40,6%** | −43,1% | −49,6% | 602 | 35% | 0,85 | −0,01 | −0,08 | −45,8% |
| | prova | −37,7% | **−38,7%** | −38,0% | −41,4% | 174 | 29% | 0,54 | −0,20 | −0,27 | −38,7% |
| V6 senza filtro | sviluppo | −64,2% | **−62,0%** | −66,7% | −72,6% | 1.530 | 59% | 0,81 | −0,01 | −0,06 | −68,5% |
| | prova | −23,7% | **−24,6%** | −21,1% | −31,5% | 413 | 61% | 0,84 | −0,01 | −0,06 | −33,4% |

La distanza mediana dello stop è circa il 2%. La quota a T1 è del 13–27% con il filtro e del 57% senza. Tra il 7% e il 24%
dei trade esce per tempo.

**Per asset (ritardo 1, sviluppo / prova).** Non c'è un asset su cui la regola regga: BTC è positivo in sviluppo per V1, V3 e
V4 e negativo in prova per tutte le varianti; ETH è negativo ovunque.

| | BTC sviluppo | BTC prova | ETH sviluppo | ETH prova |
|---|---|---|---|---|
| V1 | +12,8% (180, PF 1,11, lordo +0,15) | −7,7% (33, 0,68, −0,15) | −21,8% (238, 0,86, −0,02) | −16,9% (71, 0,63, −0,17) |
| V2 | −2,7% (86, 0,95) | −4,5% (13, 0,51) | −3,3% (135, 0,96) | −3,9% (29, 0,80) |
| V3 | +15,7% (97, 1,27, lordo +0,25) | −3,4% (20, 0,77) | −18,9% (108, 0,74) | −12,1% (43, 0,58) |
| V4 | +11,9% (103, 1,18) | −11,7% (17, 0,15) | −5,7% (147, 0,95) | −9,5% (38, 0,61) |
| V5 | −21,0% (257, 0,83) | −18,6% (53, 0,38) | −24,4% (345, 0,86) | −24,6% (121, 0,61) |
| V6 | −6,6% (680, 0,97) | −19,3% (150, 0,68) | −59,3% (850, 0,72) | −6,5% (263, 0,93) |

**Periodi (ritardo 1), 2021–23 / 2024 → oggi:**

| | 2021–23 | 2024 → oggi |
|---|---|---|
| V1 | +5,1% | −28,6% |
| V2 | +9,7% | −17,4% |
| V3 | −5,6% | −11,7% |
| V4 | +12,5% | −25,4% |
| V5 | −35,7% | −40,3% |
| V6 | −50,3% | −18,6% |

**V1 per anno:** −10% (2020), +2%, +5%, −2%, −7%, −2%, −22% (2026). Senza i 3 trade migliori: V1 −25% in sviluppo e −31% in prova.

## Placebo (R netto medio; p grezzo → Holm, m = 6 per famiglia)
| | (a) sviluppo: oss. / mediana placebo, p → Holm | (a) prova | (b) sviluppo | (b) prova |
|---|---|---|---|---|
| V1 | −0,02 / −0,11, 0,06 → 0,31 | −0,25 / −0,16, 0,79 → 1 | −0,02 / −0,08, 0,20 → 0,98 | −0,25 / −0,10, 0,88 → 1 |
| V2 | −0,02 / −0,11, 0,12 → 0,46 | −0,20 / −0,11, 0,66 → 1 | −0,02 / −0,10, 0,21 → 0,98 | −0,20 / −0,04, 0,78 → 1 |
| V3 | −0,02 / −0,12, 0,11 → 0,46 | −0,25 / −0,17, 0,75 → 1 | −0,02 / −0,06, 0,34 → 1 | −0,25 / −0,13, 0,76 → 1 |
| V4 | +0,03 / −0,09, 0,04 → 0,24 | −0,40 / −0,20, 0,91 → 1 | +0,03 / −0,08, 0,11 → 0,67 | −0,40 / −0,09, 0,96 → 1 |
| V5 | −0,08 / −0,11, 0,26 → 0,52 | −0,27 / −0,18, 0,93 → 1 | −0,08 / −0,07, 0,54 → 1 | −0,27 / −0,09, 0,99 → 1 |
| V6 | −0,06 / −0,07, 0,29 → 0,52 | −0,06 / −0,07, 0,43 → 1 | −0,06 / −0,05, 0,61 → 1 | −0,06 / −0,06, 0,54 → 1 |

In sviluppo i livelli veri fanno circa 0,1R meglio di quelli spostati (p grezzi 0,04–0,12, nessuno sotto Holm). In prova fanno
peggio (−0,09R per V1). Né il vantaggio in sviluppo (circa 1,4 errori standard) né lo svantaggio in prova (circa 0,8) sono
distinguibili da zero: il cambio di segno è compatibile con il rumore e con un effetto nullo. Il placebo (a) sposta i livelli
nelle zone a basso volume fra i picchi, quindi confronta picchi e valli, non picchi e livelli casuali.

## Vicini (V1, rendimento e PF sviluppo / prova)
| Vicino | Sviluppo | Prova |
|---|---|---|
| W5 | +4%, PF 1,02 | −12%, PF 0,79 |
| W30 | −42%, 0,89 | −30%, 0,64 |
| Fascia 0,05% | −32%, 0,88 | −22%, 0,67 |
| Fascia 0,2% | −52%, 0,77 | −30%, 0,55 |
| Solo TPO | −8%, 0,97 | −23%, 0,66 |
| Solo VP | −25%, 0,90 | −20%, 0,70 |
| Percentile 50 | +52%, 1,13 | −24%, 0,72 |
| Percentile 85 | −0%, 1,00 | −17%, 0,57 |
| Distanza 0,5% | −30%, 0,90 | −38%, 0,60 |
| Distanza 2% | −21%, 0,79 | −3%, 0,87 |
| Tolleranza 0,2% | −19%, 0,92 | −21%, 0,64 |
| Rifiuto entro 2 candele | −3%, 0,99 | −27%, 0,63 |
| Avvicinamento 8 candele | +5%, 1,02 | −22%, 0,60 |
| RR 2,0 | −22%, 0,87 | −18%, 0,59 |
| K 96 (solo uscita) | −14% | −22% |
| K 384 (solo uscita) | −19% | −19% |
| Margine 0,25 ATR (solo uscita) | −23% | −24% |

Il solo vicino positivo in prova è V6 con distanza 2% (+14%, PF 1,26), ma in sviluppo fa −34%.

## Confronti dal 01/01/2021 (10.000 $, ritardo 1)
| | Capitale finale | Rendimento | DD giornaliero | MAR | Trade | WR |
|---|---|---|---|---|---|---|
| V1 | 7.498 $ | −25,0% | −34,7% | −0,14 | 427 | 35% |
| V2 | 9.065 $ | −9,4% | −21,7% | −0,08 | 212 | 35% |
| V4 | 8.393 $ | −16,1% | −31,2% | −0,09 | 243 | 34% |
| V5 (come l'esempio) | 3.822 $ | −61,8% | −64,6% | −0,23 | 653 | 33% |
| V6 | 4.059 $ | −59,4% | −60,1% | −0,24 | 1.638 | 60% |
| W3.2 (RESEARCH.md) | 78.474 $ | +685% | −21,1% | | 13 | 92% |
| Buy & hold BTC / ETH | 20.581 $ / 22.584 $ | +106% / +126% | −76,7% / −79,4% | 0,17 / 0,19 | | |
| Lezione 145, V3 failed breakout short | 12.073 $ | +20,7% | −4,9% | 0,67 | 76 | 51% |
| Lezione 146, V1 assorbimento | 8.035 $ | −19,6% | −19,8% | | 120 | 39% |

V3 (solo long) dal 01/01/2021: 8.342 $ (−16,6%).
