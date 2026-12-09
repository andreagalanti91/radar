# Failed breakout 4h (Pigeon, @level941), BTC ed ETH · RISULTATI (09/12/2026)

PREREG e codice nel commit 87f4305, invariati. `python3 -I fb_run.py --fase2` lanciato **una sola volta** (21 s, 2.000
permutazioni). **Nessuna deviazione.** Dati: Binance UM 1m 01/2020 → 30/11/2026, funding reale. Dettagli in `risultati.txt`,
`varianti.csv`, `anni.csv`, `placebo.csv`, `vicini.csv`, `verdetti.csv`, `trade_V1..V4.csv` (ritardo 5, costi base).

## Verdetto
**V1 (la regola dell'autore), V2 e V4: respinte. V3 (short senza filtro del floor): resta ipotesi**, come atteso a priori (il
verdetto massimo possibile era «resta ipotesi», PREREG par. 13). Nessuna variante ha p di Holm < 0,05 in sviluppo, nessuna arriva
a 50 trade nella prova. Il lato long (failed breakdown) perde ovunque. Nessun confronto regge con W3.2.
- **V1:** nella prova va molto bene (8 trade, +8,7%, PF 4,8, Holm 0,02), ma in sviluppo è piatta (+3,1%, a ritardo 0 −0,03%) e
  nel 2021–23 è negativa; senza i 3 migliori lo sviluppo va in perdita (−2,9%). Sono 4 trade l'anno: risultato di pochi trade.
- **V3:** positiva in entrambi i campioni e a tutti i ritardi, anche con slippage stress, e senza i 3 migliori (+0,6% / +7,6%).
  In sviluppo però il vantaggio è sottile (PF 1,24, R +0,12, Holm 0,37); nella prova R +0,46 (Holm 0,03, 29 trade).
  Fallisce solo per potenza (C2, C3 in sviluppo).
- **Il filtro del floor non aggiunge** (regola del par. 10): R più alto di V3 ma rendimento più basso in sviluppo (+3,1% contro
  +6,6%); placebo (b) p 0,38 in sviluppo, 0,03 in prova. Filtro a 2,0R e a 3,0R danno risultati identici fra loro.
- **Il livello conta:** con il massimo del giorno precedente come livello (vicino) lo short perde (V3 −14,1% dal 2021; −12,6% in sviluppo, −7,9% in prova).

## Tabella comparativa (10.000 $, rischio 1% per trade, BTC + ETH in un conto, costi e funding inclusi)
| | Campione | Ritardo 0 | **Ritardo 5** | Ritardo 15 | Stress 5 | Trade (l'anno) | WR | R medio | A target | MAR | DD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 short + filtro | sviluppo | −0,0% | **+3,1%** | +3,3% | +2,9% | 17 (3,5) | 41% | +0,19 | 35% | 0,16 | −4,0% |
| | prova | +7,8% | **+8,7%** | +7,8% | +5,4% | 8 (4,2) | 75% | +1,05 | 63% | 3,32 | −1,3% |
| V2 long + filtro | sviluppo | −2,3% | **−0,1%** | −2,2% | −0,2% | 14 (2,8) | 50% | +0,00 | 21% | 0,00 | −3,1% |
| | prova | −2,5% | **−1,2%** | −0,6% | −1,4% | 10 (5,2) | 30% | −0,12 | 10% | −0,14 | −4,7% |
| V3 short | sviluppo | +0,9% | **+6,6%** | +6,0% | +5,8% | 55 (11,2) | 42% | +0,12 | 25% | 0,28 | −4,7% |
| | prova | +10,8% | **+13,9%** | +10,9% | +8,1% | 29 (15,2) | 66% | +0,46 | 24% | 3,39 | −2,1% |
| V4 long | sviluppo | −8,8% | **−7,1%** | −8,0% | −7,7% | 55 (11,2) | 47% | −0,13 | 9% | −0,17 | −8,5% |
| | prova | −3,5% | **−2,0%** | −1,3% | −2,6% | 34 (17,8) | 44% | −0,05 | 12% | −0,12 | −8,5% |

**Dal 01/01/2021 (ritardo 5, costi base):**
| | Capitale finale | Rendimento | DD giornaliero | MAR | Trade | WR | R medio | A target |
|---|---|---|---|---|---|---|---|---|
| V1 | 11.092 $ | +10,9% | −4,0% | 0,45 | 23 | 52% | +0,46 | 44% |
| V2 | 10.076 $ | +0,8% | −4,7% | 0,03 | 22 | 45% | +0,04 | 18% |
| V3 | 12.073 $ | +20,7% | −4,9% | 0,67 | 76 | 51% | +0,26 | 25% |
| V4 | 9.304 $ | −7,0% | −8,5% | −0,14 | 82 | 46% | −0,08 | 11% |
| B&H BTC | 20.311 $ | +103% | −76,7% | 0,17 | | | | |
| B&H ETH | 22.814 $ | +128% | −79,4% | 0,19 | | | | |
| W3.2 (RESEARCH.md) | 78.474 $ | +685% | −21,1% | | | 92% | | |

Periodi (ritardo 5): V1 2021–23 −1,1%, 2024–oggi +12,2%; V3 +4,3% / +15,8%; V2 +1,7% / −0,9%; V4 −3,1% / −4,0%.
Uscite dal 2021: a target 11–44%, a stop 29–45%, a tempo (48 h) 17–49%. Costi 0,04–0,06R per trade, funding ±0,01R.

## Placebo (a), ingressi casuali (stesso lato, stessa distanza dello stop in ATR), Holm m = 4 per campione
| | Sviluppo: R oss. / mediana placebo / p / Holm | Prova: R oss. / mediana / p / Holm |
|---|---|---|
| V1 | +0,19 / −0,11 / 0,17 / 0,50 | +1,05 / −0,08 / 0,005 / **0,020** |
| V2 | +0,00 / −0,02 / 0,47 / 0,93 | −0,12 / −0,09 / 0,53 / 0,93 |
| V3 | +0,12 / −0,07 / 0,09 / 0,37 | +0,46 / −0,02 / 0,010 / **0,029** |
| V4 | −0,13 / +0,00 / 0,83 / 0,93 | −0,05 / −0,07 / 0,46 / 0,93 |

## Per anno (ritardo 5, costi base; rendimento del conto, trade)
| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| V1 | +1,0% (2) | +3,0% (3) | −1,4% (2) | −2,6% (3) | +3,3% (7) | +5,7% (5) | +2,8% (3) |
| V2 | −2,0% (2) | +1,4% (3) | −0,1% (3) | +0,4% (1) | +0,3% (5) | −0,9% (6) | −0,3% (4) |
| V3 | +0,4% (8) | +5,6% (8) | +1,9% (9) | −3,1% (9) | +2,9% (21) | +6,5% (17) | +5,7% (12) |
| V4 | −2,1% (7) | −5,2% (15) | +1,0% (9) | +1,3% (12) | −2,0% (12) | +0,7% (21) | −2,7% (13) |

## Criteri (par. 10)
| | C1 ritardi/stress | C2 ≥ 50 in prova | C3 Holm svil. e prova | C4 senza 3 migliori | C5 PF ≥ 1,2 | C6 senza anno migliore | C7 vicini | Verdetto |
|---|---|---|---|---|---|---|---|---|
| V1 | no (svil. d0 −0,03%) | no (8) | no (0,50 / 0,02) | no (svil. −2,9%) | sì | sì | 8/9 | **respinta** |
| V2 | no | no (10) | no | no | no | no | 6/9 | **respinta** |
| V3 | sì | no (29) | no (0,37 / 0,03) | sì (+0,6% / +7,6%) | sì (1,24 / 3,02) | sì | 6/7 | **resta ipotesi** |
| V4 | no | no (34) | no | no | no | no | 4/7 | **respinta** |

Vicini di V3 (rendimento dal 2021): N18 +9,9%, N42 +11,2%, conferma entro 2 +11,3%, K6 +19,1%, K18 +19,2%, settimana
precedente +7,9%, **giorno precedente −14,1%**.

## Proposta per la lezione 145
**Lezione 145** (09/12/2026; research/failed_breakout, PREREG 87f4305, 4 varianti, Holm m = 4 per campione, nessuna
deviazione): il «failed breakout» 4h di Pigeon (@level941) non dà un vantaggio dimostrato a un bot su BTC/ETH (Binance 1m dal
2020, costi e funding reali, ritardi 0/5/15 minuti). È raro: sweep di un massimo di swing a 5 giorni, chiusura sotto, candela
successiva sotto il minimo; con il filtro «2,5R fino al floor» sono 4 trade l'anno. **La regola dell'autore (V1) è respinta**:
+8,7% nella prova con 8 trade (Holm 0,02), ma piatta in sviluppo (+3,1%; −0,03% a ritardo 0; −2,9% senza i 3 migliori) e
negativa nel 2021–23. **Lo short senza filtro (V3) resta ipotesi**: positivo in sviluppo e in prova a tutti i ritardi e con
slippage stress (dal 2021 12.073 $, DD −4,9%, 76 trade, WR 51%, R +0,26), ma il vantaggio in sviluppo è sottile (R +0,12, Holm
0,37) e sparisce se il livello è il massimo del giorno precedente (−14%). Il filtro del floor non aggiunge. **Il failed
breakdown long perde ovunque** (V4 −7% dal 2021). A rischio 1% sono pochi punti percentuali l'anno, molto sotto W3.2
(78.474 $): per l'utente è solo un registro su carta di V3, da rivalutare con un anno di dati nuovi. Metodo: con meno di 10
trade nella prova un PF di 4,8 e un Holm di 0,02 non contano se lo sviluppo è piatto; contare gli eventi prima della fase 2
(senza rendimenti) dice in anticipo che il verdetto massimo è «resta ipotesi». Conferma le lezioni 78, 82 e 144.

## Revisione indipendente (09/12/2026)

Esito: nessun look-ahead (87 setup invariati alterando i dati dopo la conferma), costi/funding/sizing corretti, V1 e V3
riprodotte esattamente. Verdetti confermati: V1, V2, V4 respinte; V3 "resta ipotesi" solo come etichetta formale, probabile
falso positivo della sola prova. Le correzioni sotto prevalgono sul testo precedente.

**Deviazioni.** «Nessuna deviazione» va letto: una deviazione dopo la revisione (commit 3bf9e4e): i vicini floor 2,0R e
3,0R riusavano il filtro a 2,5R (la chiave della cache dei setup non conteneva floor_R). Valori corretti calcolati dalla
revisione: V1 floor 2,0R sviluppo 25 trade +6,8%, prova 9 trade +9,2%; floor 3,0R sviluppo 12 trade +0,1%, prova 6 trade
+4,7%; V2 floor 3,0R +0,5% / +0,2%. C7: V1 8/9, V2 5/9 (non 6/9). Nessun verdetto cambia.

**V3.** Positiva in entrambi i campioni a ritardo 5, ma in sviluppo il risultato è sottile e concentrato: BTC piatto (30
trade, PF 1,01), ETH +0,25R; i 3 trade migliori fanno 6,0R su 6,6R (senza di loro +0,01R per trade, t ≈ 0,7); a ritardo 0 PF
1,03. Nella prova R +0,46 (Holm 0,03, 29 trade), che scende a +0,03R con N = 18; in prova escono per tempo 17 trade su 29 e gli
stop scendono dal 36% al 17% (effetto di regime). Fallisce per potenza (C2, C3 in sviluppo); C7 passa al limite (6/7, solo per
segno): con «rendimento > 0 e PF ≥ 1,2 in entrambi i campioni» passa 1 vicino su 5 fra quelli che cambiano gli ingressi.

**Filtro del floor.** Dal 2021, filtro 2,0R / 2,5R / 3,0R: +13,2% / +10,9% / +5,8% (sviluppo +6,8% / +3,1% / +0,1%): più il
filtro è severo, peggio va.

**Livello.** Il risultato dipende dalla definizione del livello: con il massimo del giorno precedente (la forma più comune,
circa 3 volte i trade) lo short perde in sviluppo (−12,6%) e in prova (−7,9%).

Lezione registrata in RESEARCH.md: lezione 145.
