# Assorbimento come setup di breve termine (Grains), BTC ed ETH · RISULTATI (12/12/2026)

PREREG e codice nel commit 32be36c, invariati. Fase 2 lanciata **una sola volta** (`python3 -I ab_run.py --fase2`, 138 s,
2.000 permutazioni). **Nessuna deviazione.** Dati: Binance perp USDⓈ-M e spot 1m, 01/2020 → 30/11/2026, funding reale.
Dettagli in `risultati.txt`, `varianti.csv`, `anni.csv`, `placebo.csv`, `vicini.csv`, `verdetti.csv`, `trade_*.csv`
(ritardo 1, costi base). Limite: «assorbimento» è una stima da delta taker e prezzo a 1 minuto del solo Binance, senza book.

## Verdetto
**Tutte e sei le varianti sono respinte**, come atteso a priori. Nessuna ha rendimento positivo in sviluppo e in prova,
nessuna ha profit factor ≥ 1,2, nessun p di Holm è sotto 0,80, nessun vicino su 69 è buono in entrambi i campioni.
- **V1 (la regola dell'autore: rottura del massimo dopo l'assorbimento):** −14,0% in sviluppo e −6,1% in prova, PF 0,66 e
  0,77, R −0,17 e −0,12. Va peggio degli ingressi casuali a pari volatilità in sviluppo (mediana del placebo −0,02R).
  Solo l'8–10% dei trade arriva al target a 2R, il 44% va a stop, il 48% esce a 24 ore.
- **V2 (ingresso subito):** −46,1% e −5,4%. **V3 (con conferma spot):** −9,2% e −6,6%.
- **V4 (speculare short):** +2,2% in sviluppo (PF 1,10, tutto da ETH), −4,2% in prova.
- **L'assorbimento non aggiunge** rispetto allo sweep senza assorbimento (placebo b): V1 contro V5 differenza −0,04R e
  −0,07R (p 0,64 e 0,64). Con l'ingresso immediato l'assorbimento perde meno del controllo (+0,05R, p 0,27; +0,23R, p 0,065),
  ma perde comunque.
- **La conferma spot non aggiunge** (placebo c): V3 contro K3 +0,05R (p 0,40) e −0,15R (p 0,70).
- **Comprare subito dopo uno sweep con vendite forti (V6) è la scelta peggiore:** R −0,30 e −0,27 su 1.614 trade, 10.000 $ →
  245 $ in sviluppo. Tolti i costi (circa 0,15R) resta un lordo di circa −0,15R: dopo vendite forti su un nuovo minimo il
  prezzo tende a proseguire, non a rimbalzare. Non è un vantaggio al contrario: lo short equivalente andrebbe a pareggio dopo
  i costi, e non era preregistrato.

## Tabella standard dal 01/01/2021 (10.000 $, rischio 1% per trade, BTC + ETH in un conto, ritardo 1 minuto, costi inclusi)
| | Capitale finale | Rendimento | DD giornaliero | MAR | Trade | WR | PF | R medio | A target / a tempo |
|---|---|---|---|---|---|---|---|---|---|
| V1 assorbimento + rottura | 8.035 $ | −19,6% | −19,8% | −0,18 | 120 | 39% | 0,64 | −0,18 | 8% / 48% |
| V2 assorbimento, subito | 6.103 $ | −39,0% | −39,0% | −0,21 | 283 | 36% | 0,72 | −0,17 | 21% / 21% |
| V3 assorbimento + spot + rottura | 8.693 $ | −13,1% | −13,5% | −0,17 | 95 | 41% | 0,71 | −0,14 | 8% / 47% |
| V4 short speculare | 9.328 $ | −6,7% | −11,7% | −0,10 | 72 | 42% | 0,81 | −0,09 | 14% / 43% |
| V5 controllo: sweep senza assorbimento + rottura | 8.017 $ | −19,8% | −27,3% | −0,13 | 193 | 44% | 0,75 | −0,11 | 9% / 51% |
| V6 controllo: sweep senza assorbimento, subito | 136 $ | −98,6% | −98,7% | −0,52 | 1.392 | 31% | 0,57 | −0,30 | 24% / 7% |
| Buy & hold BTC | 20.311 $ | +103% | −76,7% | 0,17 | | | | | |
| Buy & hold ETH | 22.814 $ | +128% | −79,4% | 0,19 | | | | | |
| W3.2 in uso (RESEARCH.md, non ricalcolata) | 78.474 $ | +685% | −21,1% | | | 92% | | | |
| Lezione 145, V3 failed breakout short (resta ipotesi) | 12.073 $ | +20,7% | −4,9% | 0,67 | 76 | 51% | | +0,26 | |
| Lezione 144, V2 squeeze «ride» (respinta) | sviluppo +15% (PF 1,28), prova +1% (PF 1,04) | | | | | | | | |

Periodi (ritardo 1): 2021–23 / 2024 → oggi: V1 −13,7% / −6,9%; V2 −22,4% / −21,4%; V3 −10,7% / −2,6%; V4 −2,0% / −4,8%;
V5 −13,7% / −7,1%; V6 −91,7% / −83,6%.

## Sviluppo (02/2020 → 2024) e prova (2025 → 11/2026): ritardi, costi base e stress
| | Campione | Ritardo 0 | **Ritardo 1** | Ritardo 5 | Stress 1 | Trade (l'anno) | WR | PF | R medio | DD | Senza i 3 migliori |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 | sviluppo | −14,0% | **−14,0%** | −13,9% | −16,7% | 87 (18) | 41% | 0,66 | −0,17 | −15,7% | −18,8% |
| | prova | −6,1% | **−6,1%** | −6,1% | −7,2% | 51 (27) | 39% | 0,77 | −0,12 | −9,5% | −11,4% |
| V2 | sviluppo | −44,8% | **−46,1%** | −40,0% | −50,9% | 236 (48) | 34% | 0,62 | −0,25 | −47,1% | −49,1% |
| | prova | −6,0% | **−5,4%** | −1,7% | −10,8% | 100 (52) | 38% | 0,92 | −0,05 | −10,8% | −10,6% |
| V3 | sviluppo | −9,3% | **−9,2%** | −9,3% | −10,2% | 65 (13) | 42% | 0,71 | −0,14 | −13,8% | −14,3% |
| | prova | −6,2% | **−6,6%** | −7,3% | −7,5% | 44 (23) | 41% | 0,71 | −0,15 | −9,0% | −11,6% |
| V4 | sviluppo | +2,6% | **+2,2%** | +3,2% | +1,0% | 52 (11) | 48% | 1,10 | +0,05 | −7,4% | −3,7% |
| | prova | −5,1% | **−4,2%** | −4,2% | −5,0% | 29 (15) | 38% | 0,77 | −0,14 | −10,7% | −9,5% |
| V5 | sviluppo | −17,9% | **−17,9%** | −17,9% | −19,8% | 153 (31) | 42% | 0,72 | −0,12 | −19,2% | −22,5% |
| | prova | −3,4% | **−3,4%** | −3,4% | −7,1% | 67 (35) | 46% | 0,89 | −0,05 | −12,9% | −8,8% |
| V6 | sviluppo | −98,5% | **−97,6%** | −97,6% | −98,9% | 1.175 (239) | 31% | 0,58 | −0,30 | −97,7% | −97,7% |
| | prova | −71,4% | **−71,3%** | −64,8% | −85,2% | 439 (229) | 31% | 0,61 | −0,27 | −71,3% | −72,8% |

Il ritardo non conta per l'ingresso alla rottura (l'ordine stop resta fermo); conta poco per quello immediato. Distanza
mediana dello stop: V1 3,1% in sviluppo e 1,7% in prova, V2 1,5% e 1,1%. Commissioni 0,03–0,14R per trade, funding ≤ 0,015R.

## Per asset (stessi parametri, ritardo 1, costi base): rendimento e PF
| | BTC sviluppo | BTC prova | ETH sviluppo | ETH prova |
|---|---|---|---|---|
| V1 | −0,9% (0,94), 36 trade | −4,9% (0,67), 26 | −13,2% (0,51), 51 | −1,2% (0,89), 25 |
| V2 | −25,0% (0,65), 113 | −3,2% (0,89), 47 | −27,9% (0,59), 123 | −2,1% (0,94), 53 |
| V3 | −2,8% (0,77), 26 | −0,9% (0,90), 19 | −6,6% (0,68), 39 | −5,7% (0,59), 25 |
| V4 | −3,5% (0,70), 27 | −1,3% (0,84), 14 | +5,9% (1,65), 25 | −3,0% (0,70), 15 |
| V5 | −5,3% (0,83), 79 | −2,2% (0,86), 33 | −13,2% (0,62), 74 | −1,2% (0,92), 34 |
| V6 | −89,9% (0,51), 582 | −40,8% (0,66), 200 | −75,1% (0,67), 593 | −50,9% (0,60), 239 |

Segno coerente fra i due asset: sì, negativo. Unica casella positiva su 24: V4 ETH in sviluppo (25 trade).

## Per anno (ritardo 1, costi base; rendimento del conto, trade)
| | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| V1 | +0,5% (18) | −3,7% (27) | −3,4% (13) | −7,3% (11) | −0,8% (18) | −1,6% (30) | −4,6% (21) |
| V2 | −16,4% (53) | −15,3% (65) | −3,2% (25) | −5,4% (35) | −16,9% (58) | −1,1% (60) | −4,3% (40) |
| V3 | −2,4% (14) | −1,0% (19) | −2,1% (12) | −7,9% (8) | +4,2% (12) | −2,9% (25) | −3,8% (19) |
| V4 | +5,0% (9) | +1,7% (3) | +0,6% (11) | −4,2% (13) | −0,6% (16) | +4,2% (7) | −8,1% (22) |
| V5 | −1,1% (27) | −0,6% (34) | −14,9% (38) | +2,0% (21) | −3,8% (33) | −1,4% (27) | −2,0% (40) |
| V6 | −48,7% (222) | −57,7% (241) | −63,3% (239) | −46,2% (239) | −42,9% (234) | −58,1% (204) | −31,5% (235) |

V2 e V6 perdono ogni anno; V1 ha solo il 2020 a +0,5%.

## Placebo (2.000 permutazioni)
**(a) ingressi casuali a pari volatilità, Holm m = 6 per campione** (fra parentesi il p senza abbinamento, informativo):
| | Sviluppo: R oss. / mediana placebo / p / Holm | Prova: R oss. / mediana / p / Holm |
|---|---|---|
| V1 | −0,17 / −0,02 / 0,92 (0,86) / 1,00 | −0,12 / −0,11 / 0,53 (0,49) / 1,00 |
| V2 | −0,25 / −0,09 / 0,98 (0,95) / 1,00 | −0,05 / −0,19 / 0,13 (0,11) / 0,80 |
| V3 | −0,14 / −0,02 / 0,84 (0,75) / 1,00 | −0,15 / −0,11 / 0,60 (0,59) / 1,00 |
| V4 | +0,05 / −0,08 / 0,22 (0,20) / 1,00 | −0,14 / −0,11 / 0,57 (0,55) / 1,00 |
| V5 | −0,12 / −0,02 / 0,90 (0,85) / 1,00 | −0,05 / −0,11 / 0,30 (0,34) / 1,00 |
| V6 | −0,30 / −0,14 / 1,00 (1,00) / 1,00 | −0,27 / −0,24 / 0,71 (0,66) / 1,00 |

L'abbinamento per volatilità cambia poco i p (al più 0,09) e non cambia nessuna conclusione.

**(b) l'assorbimento aggiunge? (c) la conferma spot aggiunge?** Differenza di R netto medio contro il controllo, p a una coda:
| | Controllo | Sviluppo: differenza / p (n, n controllo) | Prova: differenza / p (n, n controllo) |
|---|---|---|---|
| V1 (b) | V5 | −0,04 / 0,64 (87, 153) | −0,07 / 0,64 (51, 67) |
| V2 (b) | V6 | +0,05 / 0,27 (236, 1.175) | +0,23 / 0,065 (100, 439) |
| V4 (b) | K4 | +0,18 / 0,14 (52, 140) | +0,11 / 0,34 (29, 43) |
| V3 (c) | K3 | +0,05 / 0,40 (65, 49) | −0,15 / 0,70 (44, 22) |

Nessun p sotto 0,05. La potenza è bassa (PREREG par. 13): non prova che l'effetto sia zero, ma tutte le varianti perdono.

## Vicini
Nessun vicino «buono» (rendimento > 0 e PF ≥ 1,2 in entrambi i campioni): V1 0 su 12, V2 0 su 10, V3 0 su 13, V4 0 su 12,
V5 0 su 12, V6 0 su 10; nemmeno fra i 5 vicini di sola uscita. I positivi isolati stanno in un solo campione: soglia 0,25
in prova (V1 +5,5%, V2 +7,7%) contro −10,3% e −12,3% in sviluppo; k 3,5 in sviluppo (V1 +3,8%, V3 +4,9%) contro −1,6% e
−4,8% in prova; W 30 in prova per V3 (+10,5%) contro −9,6% in sviluppo. La misura alternativa (chiusura nella metà alta del
range) perde in entrambi i campioni per tutte le varianti (V1 −21,2% / −6,9%).

## Verdetti (criteri del PREREG par. 10)
| | C1 ritardi e stress | C2 ≥ 50 trade | C3 Holm | C4 senza 3 | C5 PF ≥ 1,2 | C6 senza l'anno migliore | C7 vicini | C8 per asset | Meccanismo | Verdetto |
|---|---|---|---|---|---|---|---|---|---|---|
| V1 | no | sì (51) | no | no | no | no (−19,6%) | no (0/12) | no | no | **respinta** |
| V2 | no | sì (100) | no | no | no | no (−48,4%) | no (0/10) | no | no | **respinta** |
| V3 | no | no (44) | no | no | no | no (−18,6%) | no (0/13) | no | no | **respinta** |
| V4 | no | no (29) | no | no | no | no (−6,7%) | no (0/12) | no | no | **respinta** |
| V5 | no | sì (67) | no | no | no | no (−22,3%) | no (0/12) | no | | **respinta** |
| V6 | no | sì (439) | no | no | no | no (−99,0%) | no (0/10) | no | | **respinta** |

## Note di metodo
- **Errore nel PREREG par. 13, non una deviazione:** il conteggio degli ordini eseguiti era indicato come «stima per eccesso»,
  ma i trade reali sono di più (V1 87 + 51 contro ~81 + ~49; V2 236 + 100 contro ~215 + ~92; V6 1.175 + 439 contro ~669 +
  ~219). Il conteggio usava solo il primo evento di ogni grappolo; nella regola, se quell'ordine è annullato, scade o è
  troppo stretto, entra un evento successivo dello stesso grappolo. Le regole non sono cambiate; V1 ha così raggiunto i 50
  trade in prova, senza effetto sul verdetto.
- Un trade di V1 ricontrollato a mano sui dati grezzi (ETH 17/10/2021: finestra, livello, stop, minuto d'ingresso): coincide.
- Esiti degli eventi di V1: 138 eseguiti, 127 annullati dallo stop prima della rottura, 88 scaduti, 206 ignorati perché
  l'asset era occupato.
- Uscite: 1,1 MB in tutto.

## Frase proposta per la lezione 146
**Lezione 146** (12/12/2026; research/assorbimento, PREREG 32be36c, 6 varianti, Holm m = 6 per campione, nessuna deviazione):
l'«assorbimento» di Grains (delta taker perp a 60 minuti ≤ −3σ sui 30 giorni, sweep del minimo a 24 ore, prezzo sceso meno
della metà dell'atteso per quel delta; ingresso alla rottura del massimo della finestra, stop sotto il minimo, target 2R,
uscita a 24 ore) non dà un vantaggio a un bot su BTC/ETH (Binance 1m dal 2020, costi e funding reali, ritardi 0/1/5 minuti).
**Tutte le varianti respinte:** la regola dell'autore −14% in sviluppo e −6% in prova (PF 0,66 / 0,77, peggio degli ingressi
casuali a pari volatilità); ingresso immediato −46% / −5%; conferma spot −9% / −7%; speculare short +2% / −4%. L'assorbimento
non aggiunge nulla al semplice sweep (differenza −0,04R / −0,07R) e la conferma spot nemmeno; nessun vicino su 69 è positivo
con PF ≥ 1,2 in entrambi i campioni. Comprare subito dopo uno sweep con vendite forti è la scelta peggiore (−0,30R / −0,27R su 1.614
trade, 10.000 $ → 245 $ in sviluppo): dopo vendite forti su un nuovo minimo il prezzo tende a proseguire, non a rimbalzare. Molto sotto
W3.2 e il buy & hold. Limite: stima da delta e prezzo a 1 minuto del solo Binance, senza book. Metodo: la definizione
relativa (lezione 98) produce eventi (13% degli sweep), ma un conteggio fatto sul primo evento di ogni grappolo non è una
stima per eccesso dei trade; il placebo a ingressi casuali va estratto a pari volatilità. Conferma le lezioni 78, 82, 137,
144 e 145.

## Revisione indipendente (12/12/2026)

Esito: verdetto 6/6 respinte confermato. V1 e V6 riprodotti identici da `git archive 15b7a1e`; con i dati BTC troncati al
15/06/2023 nessun evento precedente cambia (142, 963, 78: nessun look-ahead); colonne 7 e 10 lette per posizione corrette;
spot in microsecondi dal 2025 allineato al perp (correlazione dei rendimenti 1m 0,95–0,995 a ritardo 0, circa 0 a ±1 minuto,
in ogni anno). Costi, funding, sizing e Holm corretti. Le correzioni sotto prevalgono sul testo precedente.

1. **Limite.** Il verdetto vale per questa approssimazione meccanica: mancano gli ordini passivi del book, l'aggregato di tutti
   gli exchange (persino in Binance il delta spot e perp a 1 minuto correlano solo 0,47–0,65), il POI e il livello di rottura
   scelti a mano e il target "level-to-level"; l'esempio del post (11/12) è dopo la fine dei dati e non è stato verificato. Non
   confuta la lettura discrezionale di Grains.
2. **V1 contro il placebo.** In sviluppo fa peggio degli ingressi casuali a pari volatilità (mediana −0,02R), ma non in modo
   significativo (p a coda inferiore ≈ 0,08); in prova è uguale (−0,12 contro −0,11R).
3. **V6.** R −0,30 e −0,27 su 1.614 trade. Gran parte è costo e struttura: costi 0,11–0,14R per trade (stop mediano 0,8–1,0%),
   e gli ingressi casuali a pari volatilità con lo stesso stop perdono già −0,14R e −0,24R. Rispetto a questi V6 perde 0,16R in
   più in sviluppo ma solo 0,04R in prova (lordo −0,19R e −0,13R): la "prosecuzione" si vede nello sviluppo, non nella prova.
   Per la distanza minima di 0,5 ATR, V6 compra solo con il prezzo già almeno 0,4 ATR sopra il minimo della finestra; 728 trade
   su 1.614 nascono da un evento successivo del grappolo. Lo short speculare (calcolato in revisione, non preregistrato) fa
   +0,04R in sviluppo (PF 1,03) e −0,11R in prova (PF 0,86): non è un vantaggio, e non si apre un PREREG (servirebbero ~1.000
   trade per rilevare +0,10R).
4. **Conteggio del par. 13.** V1 ha 130 trade dal primo evento del grappolo (pari al conteggio) e 8 da eventi successivi; V6 886
   e 728. Le stime di potenza erano prudenti; la previsione "V1 al massimo resta ipotesi" era sbagliata (51 trade in prova),
   senza effetto sul verdetto.
5. **Filo comune con le lezioni 144–145.** "Il prezzo prosegue" è una narrazione, non un fatto: 144 ride a pareggio netto, 145
   resta ipotesi solo uno short di inversione, 146 la prosecuzione solo in sviluppo. Supportato: l'inversione long dopo un minimo
   nell'intraday BTC/ETH perde (145 long, 146 V1/V5/V6).

Lezione registrata in RESEARCH.md: lezione 146.
