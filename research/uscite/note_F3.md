# Note F3 · limite di restituzione (dopo +15%: uscita se il guadagno scende del 33% o del 50% dal massimo), con lo stop −20%

Fase 2 del PREREG (commit 9e60cb9), solo le 4 varianti preregistrate. Codice: `run_F3.py` (`import regole as R`, nessuna modifica a
`regole.py`, PREREG o dati). Risultati: `ris_F3.csv` (260 righe: varianti, vicini, senza F0, rientro N, senza spillo), `placebo_F3.csv`.
Frame congelati al 24/11/2026, 10.000 $ a 1x per asset, costi di W3.2.

## Verdetto: 0 su 4 passano. W3.2 resta com'è.

| Variante | a | b | c | d | e | f (placebo p) | g | h | Esito |
|---|---|---|---|---|---|---|---|---|---|
| F3-T33 (tutto, −33%) | no | sì* | no | no | no | 0,999 → no | no | no | BOCCIATA: dimezza il capitale |
| F3-T50 (tutto, −50%) | no | no | no | no | no | 0,640 → no | no | no | BOCCIATA |
| F3-M33 (metà, −33%) | no | no | sì | no | no | 0,683 → no | no | no | BOCCIATA |
| F3-M50 (metà, −50%) | no | no | sì | no | sì | 0,425 → no | no | no | BOCCIATA (la meno costosa) |

f: tutti i p sono > 0,05, quindi nessuna può passare Holm (m = 14) qualunque siano i p delle altre famiglie.
\* il "sì" di T33 su (b) è un effetto di costruzione della metrica (vedi "Dubbi sul motore", punto 1), non una protezione reale.

- **T33**: capitale 31% / 45% / 77% di W3.2 (BTC 2018 / BTC 2021 / ETH 2021); DD peggiore su BTC 2021 (−26,3% contro −21,1%) ed
  ETH (−34,6% contro −27,5%); perdita peggiore su BTC 2021 da −4,1% a −15,8%; WR da 93% a 62%. Peggio di quasi tutti i livelli a caso.
- **T50**: 66% / 83% / 69%; DD peggiore ovunque dal 2021 (BTC −27,9%); perdita peggiore −15,5%.
- **M33**: BTC 2021 pari a W3.2 (84.926 $, DD −18,0%), ma BTC 2018 al 59% ed ETH al 78%; IS al 57% e 76%.
- **M50**: BTC 2021 92.737 $ (+9%) con DD −18,7%, insieme 2021 pari (124.517 $, DD −18,8%), OOS +10%; ma BTC 2018 all'84% (IS 78%),
  ETH 2021 all'80% (IS 75%), protezione sotto soglia (DD +1,4 punti, restituzione +0,5), non regge senza l'episodio migliore su
  BTC 2018 (0,84) e perde contro W3.2 a rischio ridotto su BTC 2018 (204.895 contro 209.371 $ a R 0,22). Il placebo dice che non è
  meglio di una metà venduta a livelli a caso (CAGR/DD 1,50 contro mediana del placebo 1,49).

## Tabella (rientro A, con F0)

| Regola | Campione | Capitale $ | su W3.2 | CAGR % | DD % | CAGR/DD | Op. | WR % | Peggiore % | Restituz. % |
|---|---|---|---|---|---|---|---|---|---|---|
| W3.2 | BTC dal 2018 | 242.755 | 1,00 | 43,1 | −37,3 | 1,16 | 23 | 78 | −25,1 | 51 |
| W3.2 | BTC dal 2021 | 84.820 | 1,00 | 43,7 | −21,1 | 2,07 | 14 | 93 | −4,1 | 62 |
| W3.2 | ETH dal 2021 | 39.572 | 1,00 | 26,4 | −27,5 | 0,96 | 15 | 60 | −21,4 | 73 |
| W3.2 | BTC+ETH dal 2021 | 124.392 | 1,00 | 36,5 | −20,2 | 1,81 | 29 | 76 | −21,4 | 64 |
| W3.2 | BTC+ETH OOS 2023→ | 51.936 | 1,00 | 27,8 | −24,5 | 1,13 | 21 | 71 | −21,4 | 65 |
| F3-T33 | BTC dal 2018 | 74.432 | 0,31 | 25,3 | −34,0 | 0,74 | 42 | 57 | −15,8 | 40 |
| F3-T33 | BTC dal 2021 | 38.350 | 0,45 | 25,6 | −26,3 | 0,97 | 26 | 62 | −15,8 | 40 |
| F3-T33 | ETH dal 2021 | 30.434 | 0,77 | 20,9 | −34,6 | 0,60 | 21 | 67 | −19,0 | 38 |
| F3-T33 | BTC+ETH dal 2021 | 68.783 | 0,55 | 23,4 | −24,7 | 0,95 | 47 | 64 | −19,0 | 39 |
| F3-T33 | BTC+ETH OOS 2023→ | 33.748 | 0,65 | 14,4 | −24,8 | 0,58 | 31 | 58 | −19,0 | 40 |
| F3-T50 | BTC dal 2018 | 160.939 | 0,66 | 36,7 | −38,2 | 0,96 | 34 | 62 | −15,5 | 52 |
| F3-T50 | BTC dal 2021 | 70.037 | 0,83 | 39,1 | −27,9 | 1,40 | 20 | 75 | −15,5 | 53 |
| F3-T50 | ETH dal 2021 | 27.323 | 0,69 | 18,7 | −28,5 | 0,66 | 21 | 62 | −19,0 | 53 |
| F3-T50 | BTC+ETH dal 2021 | 97.360 | 0,78 | 31,0 | −23,1 | 1,34 | 41 | 68 | −19,0 | 53 |
| F3-T50 | BTC+ETH OOS 2023→ | 44.686 | 0,86 | 22,9 | −20,6 | 1,11 | 27 | 63 | −19,0 | 53 |
| F3-M33 | BTC dal 2018 | 143.294 | 0,59 | 34,9 | −34,7 | 1,00 | 27 | 67 | −12,5 | 48 |
| F3-M33 | BTC dal 2021 | 84.926 | 1,00 | 43,8 | −18,0 | 2,44 | 14 | 93 | −4,1 | 52 |
| F3-M33 | ETH dal 2021 | 31.034 | 0,78 | 21,3 | −27,5 | 0,78 | 16 | 69 | −19,0 | 64 |
| F3-M33 | BTC+ETH dal 2021 | 115.960 | 0,93 | 34,9 | −18,3 | 1,91 | 30 | 80 | −19,0 | 60 |
| F3-M33 | BTC+ETH OOS 2023→ | 54.896 | 1,06 | 29,6 | −20,6 | 1,43 | 21 | 76 | −19,0 | 55 |
| F3-M50 | BTC dal 2018 | 204.895 | 0,84 | 40,4 | −34,8 | 1,16 | 27 | 67 | −12,5 | 56 |
| F3-M50 | BTC dal 2021 | 92.737 | 1,09 | 45,9 | −18,7 | 2,46 | 14 | 93 | −4,1 | 60 |
| F3-M50 | ETH dal 2021 | 31.781 | 0,80 | 21,8 | −27,9 | 0,78 | 16 | 69 | −19,0 | 70 |
| F3-M50 | BTC+ETH dal 2021 | 124.517 | 1,00 | 36,6 | −18,8 | 1,95 | 30 | 80 | −19,0 | 64 |
| F3-M50 | BTC+ETH OOS 2023→ | 57.296 | 1,10 | 31,0 | −20,6 | 1,50 | 21 | 76 | −19,0 | 63 |
| Buy & hold | BTC dal 2018 | 43.492 | 0,18 | 18,0 | −81,2 | 0,22 | – | – | – | – |
| Buy & hold | BTC dal 2021 | 20.624 | 0,24 | 13,1 | −76,6 | 0,17 | – | – | – | – |
| Buy & hold | ETH dal 2021 | 13.355 | 0,34 | 5,1 | −79,3 | 0,06 | – | – | – | – |

Buy & hold insieme: dal 2021 33.980 $ (DD −76,8%), OOS 50.066 $ (DD −57,6%).

IS e OOS (capitale $, rapporto su W3.2, DD):

| Regola | BTC IS 2018–22 | ETH IS 2021–22 | BTC OOS | ETH OOS |
|---|---|---|---|---|
| W3.2 | 65.568 · −37,3 | 19.628 · −17,8 | 33.046 · −27,0 | 18.890 · −27,5 |
| F3-T33 | 38.691 (0,59) · −34,0 | 19.285 (0,98) · −15,3 | 18.258 (0,55) · −26,3 | 15.490 (0,82) · −34,6 |
| F3-T50 | 51.170 (0,78) · −38,2 | 18.078 (0,92) · −15,3 | 29.850 (0,90) · −27,9 | 14.835 (0,79) · −28,5 |
| F3-M33 | 37.142 (0,57) · −34,7 | 15.005 (0,76) · −16,9 | 34.595 (1,05) · −23,5 | 20.300 (1,07) · −23,3 |
| F3-M50 | 50.802 (0,78) · −34,8 | 14.775 (0,75) · −17,3 | 36.182 (1,09) · −23,5 | 21.114 (1,12) · −23,2 |

Le metà reggono in OOS e cadono in IS: la regola rende nei trend lenti e irregolari del 2022–2026 (che restituiscono molto) e
costa nei trend forti del 2019–2021 (ETH 2021 +153%, BTC 12/2020, BTC 2019), cioè nelle code che fanno il rendimento (lezioni 58, 73).

## Criterio h (lezione 101) e parte dovuta a F0
- Dove il DD migliora, M33 e M50 battono W3.2 a rischio ridotto dal 2021 (M50: BTC 2021 92.737 contro 68.569 $ a R 0,21; insieme
  2021 124.517 contro 112.066; OOS 57.296 contro 49.022) ma non su BTC 2018 (M33 143.294 contro 209.371; M50 204.895 contro 209.371).
  T33 perde su BTC 2018 (74.432 contro 203.473), T50 sull'insieme OOS (44.686 contro 49.022); altrove il loro DD non migliora.
- Effetto marginale su F0 da solo (F0: BTC 2018 218.383 $, ETH 2021 37.164 $, insieme 2021 121.984 $ DD −21,4%, insieme OOS
  55.148 $ DD −20,6%): M50 = 0,94 / 1,09 / 0,86 (BTC 2018 / BTC 2021 / ETH 2021), insieme 2021 1,02 con DD +2,6 punti, OOS 1,04 con
  DD invariato. **Tutto il miglioramento di DD in OOS (+3,9 punti) è di F0, non di F3** (vedi "Dubbi", punto 2).
- Senza F0 (descrittivo): M50 0,94 / 1,09 / 0,89, insieme 1,03 con DD −16,2% (+4,0); M33 0,66 / 1,00 / 0,88; T33 0,32 / 0,42 / 0,71.

## Robustezza
- **Vicini** (insieme 2021 / OOS, rapporto su W3.2): T33 → Z 25% 0,60/0,70, Z 40% 0,66/0,80, att. 10% 0,65/0,75, att. 20% 0,57/0,64:
  nessuno tiene. T50 → Z 40% 0,66/0,80, Z 60% 0,74/0,86, att. 10% 0,82/0,93, att. 20% 0,79/0,89: nessuno tiene. M33 → Z 25% 0,86/1,06
  e att. 10% 0,83/1,00 non tengono; Z 40% 0,99/1,11 e att. 20% 1,00/1,11 sì. M50 → tutti e 4 tengono (0,94–1,03 / 1,08–1,15) con DD
  migliore di 0,6–1,7 punti: famiglia stabile ma senza protezione misurabile.
- **Rientro N** (nessun rientro fino alla fine dell'operazione originale): T33 0,38 / 0,98 / 0,66; T50 0,84 / 1,19 / 0,69 (BTC 2021
  101.083 $, DD −18,7%; insieme 2021 128.411 $, DD −15,9%), ma BTC IS 0,71 ed ETH IS 0,59. Senza i rientri le uscite totali dal
  2021 non costano su BTC; costano sulle code (IS) e su ETH. Non salva nessuna variante.
- **Senza lo spillo del 15/10/2018** (BTC dal 2018): T33 83.788 $ (0,35), T50 179.878 (0,74), M33 160.737 (0,66), M50 229.006 (0,94).
  Lo spillo pesa su F0 (10–12% di capitale), non cambia i verdetti: M50 supererebbe la soglia su BTC 2018 ma non su ETH né in IS.
- **Senza l'episodio migliore**: T33 0,36 / 0,45 / 0,75; T50 0,66 / 0,83 / 0,71; M33 e M50 cadono solo su BTC 2018 (0,70 / 0,84).
- **Placebo** (1.000 estrazioni, seme 20261204, CAGR/DD dell'insieme OOS; W3.2 1,134): T33 0,581 contro mediana 1,191 (p 0,999);
  T50 1,111 contro 1,191 (p 0,640); M33 1,434 contro 1,488 (p 0,683); M50 1,503 contro 1,488 (p 0,425).

## Operazioni: dove la regola ha protetto e dove è costata
Episodi = dall'ingresso di un'operazione di W3.2 all'ingresso successivo (BTC dal 2018 + ETH dal 2021: 38 episodi). Differenza in $
su 10.000 $ all'inizio dell'episodio (non dipende dal capitale accumulato). Elenco completo: uscita di `run_F3.py`.

| Variante | Meglio di W3.2 | Peggio | Somma | Solo dal 2021 |
|---|---|---|---|---|
| F3-T33 | 7 (+2.721 $) | 23 (−20.880 $) | −18.159 $ | 6 meglio, 17 peggio, −12.712 $ |
| F3-T50 | 7 (+3.009 $) | 14 (−12.031 $) | −9.022 $ | 6 meglio, 11 peggio, −6.196 $ |
| F3-M33 | 14 (+4.855 $) | 15 (−16.703 $) | −11.848 $ | 13 meglio, 9 peggio, −4.467 $ |
| F3-M50 | 11 (+3.395 $) | 10 (−9.350 $) | −5.955 $ | 10 meglio, 7 peggio, −2.610 $ |

Costi maggiori (segnale W3.2 → uscita aggiunta):
- T33: BTC 22/10/2023 long, uscita 14/11/2023 a 34.865 $ (+16%) mentre W3.2 chiude l'01/01/2024 a 42.241 $ (+40,7%); rientro
  l'11/12/2023 a 43.833 $ chiuso a −3,6% → **−2.898 $**. BTC 13/12/2020 long (uscita 21/12 a 22.272 $, rientro a 26.308 $) −2.661 $.
  ETH 21/01/2024 long (uscita 05/03 a 3.239 $) −2.582 $. BTC 11/02/2024 long −1.502 $. BTC 25/10/2020 −1.274 $. BTC 22/09/2024 −1.220 $.
- T50: ETH 29/10/2023 long (uscita 14/11 a 1.957 $, rientro l'11/12 a 2.355 $) −2.161 $. BTC 12/05/2019 −1.625 $. BTC 22/01/2023
  long (uscita 12/05 a 26.571 $, rientro 03/07 a 30.648 $ chiuso a −15,3%) −1.538 $. ETH 03/05/2026 short −1.020 $. BTC 27/04/2025 −919 $.
- M33: ETH 07/03/2021 long (metà venduta il 03/04 a 1.998 $, W3.2 esce a +107%) −3.187 $. BTC 13/12/2020 −2.783 $. BTC 12/05/2019
  −1.999 $. BTC 25/10/2020 −1.402 $. ETH 21/01/2024 −1.291 $. BTC 22/10/2023 −1.227 $.
- M50: ETH 07/03/2021 long (metà il 07/04 a 1.929 $) −3.326 $. BTC 12/05/2019 (metà il 17/05 a 7.565 $) −2.144 $. ETH 29/10/2023 −896 $.
  Il resto del costo è di F0: BTC 14/10/2018 short (spillo) −1.228 $, ETH 18/09/2022 short −838 $, BTC 15/03/2020 short −374 $.

Protezioni maggiori:
- T33: ETH 22/01/2023 long (uscita 19/04/2023 a 1.955 $, W3.2 esce a +7,5%) +872 $. ETH 07/08/2022 short +627 $. BTC 07/01/2018
  (F0) +401 $. ETH 07/03/2021 +330 $.
- T50: BTC 24/05/2026 short (uscita 19/08 a 67.874 $) +702 $. ETH 22/01/2023 +517 $. ETH 07/08/2022 +512 $. BTC 01/08/2021 +423 $.
- M33: ETH 10/11/2024 long (metà il 03/12 a 3.532 $, W3.2 chiude a −6,9%) +709 $. BTC 02/01/2022 short (metà l'01/02 a 39.126 $, W3.2
  chiude a +0,8%) +506 $. BTC 22/09/2024 +484 $. ETH 03/05/2026 +469 $. ETH 22/01/2023 +436 $.
- M50: ETH 10/11/2024 long (metà il 09/12 a 3.592 $) +783 $. BTC 02/01/2022 short (metà il 04/02 a 41.196 $) +366 $. BTC 24/05/2026
  short +351 $. ETH 03/05/2026 +296 $. ETH 22/01/2023 +258 $. BTC 01/08/2021 +212 $.

### I rientri dopo l'uscita totale comprano tardi (sì, come nella lezione 109)
- T33: 33 uscite "rest"; in 19 casi la variante rientra dentro la stessa operazione di W3.2: **16 su 19 a un prezzo peggiore** di
  quello d'uscita (mediana +5,1%, media +6,2%; 7 giorni fuori in mediana); il rientro chiude in perdita 10 volte su 19 (mediana
  −3,8%, peggiore −16,2%). Dal 2021: 13 su 16 a prezzo peggiore, rientro in perdita 10 su 16 (mediana −7,2%).
- T50: 20 uscite "rest", 11 rientri nella stessa operazione: 9 su 11 a prezzo peggiore (mediana +10,3%), 6 in perdita, peggiore −16,2%.
- L'uscita da sola non è sbagliata: dopo l'uscita "rest" W3.2 chiude a un prezzo peggiore in 17 casi su 33 (mediana −0,9%); la
  media è +5,2% per poche code (ETH 03/04/2021 +79%, BTC 21/12/2020 +48%, BTC 16/05/2019 +36%). Il danno viene da rientro + code.
- Il rientro riparte con stop nuovi (2,5 ATRw dalla chiusura settimanale e −20% dal nuovo prezzo): resta aperto dove W3.2 era già
  fuori con il trailing. Esempi: BTC short rientrato il 14/11/2022 a 16.315 $ → stop −20% il 13/01/2023 (−10,1%); BTC long rientrato
  il 06/01/2025 a 98.462 $ → −15,6%; BTC short rientrato il 29/06/2026 a 59.517 $ → stop −20% il 20/08/2026 (−15,8%); ETH long
  rientrato il 06/01/2025 a 3.640 $ → stop −20% il 02/02/2025 (−16,2%, W3.2 era uscita il 13/01). Per questo su BTC dal 2021 la
  perdita peggiore passa da −4,1% a −15,8% e il WR da 93% a 62% (T33) o 75% (T50), con DD peggiore.

## Oggi (solo informativo; frame fino al 24/11/2026, da ricalcolare con le chiusure successive)
Livello d'uscita di uno short = ingresso − (1 − Z) × (ingresso − miglior chiusura giornaliera), valido dal giorno dopo; scatta
se il massimo del giorno lo tocca. Il livello può solo scendere.
- **BTC short da 65.286 $ (16/11)**: miglior chiusura 58.952 $ (20/11) = +9,7% → **F3 non è ancora attiva** (il minimo del 21/11 a
  55.130 $ non conta: serve una chiusura). Si attiva alla prima chiusura giornaliera ≤ **55.493 $**; in quel momento l'uscita sarebbe
  a **58.724 $** (Z 33%) o **60.389 $** (Z 50%). Fino ad allora valgono lo stop −20% a 78.343 $ e il trailing di W3.2 a 75.764 $.
  Ultima chiusura 59.832 $ (+8,4%).
- **ETH short da 2.125 $ (09/11)**: attiva dal 14/11; miglior chiusura 1.623 $ (20/11) = +23,6%.
  Z 33% → livello **1.789 $: già scattato il 23/11/2026** (massimo 1.845 $), uscita a 1.791 $ = +15,7% (T33: tutto; M33: metà, il
  resto con W3.2). Z 50% → livello **1.874 $**, non toccato (mancava l'1,6%): T50 e M50 sono ancora dentro. Ultima chiusura
  1.680 $ (+20,9%): al 24/11 l'uscita a −33% ha reso 5 punti in meno di W3.2. Stop −20% a 2.550 $, trailing W3.2 2.311 $.

## Verifica a mano (un'operazione, senza usare `simula`)
BTC long del 22/10/2023, F3-T33, ricostruito dalle sole candele giornaliere del frame: ingresso 23/10 a 29.992,46 × 1,001 =
30.022,45 $; il 29/10 la chiusura 34.525,89 $ fa +15,00% (attivazione al limite: +15,0002%) → livello 33.039,76 $; miglior
chiusura 37.301,63 $ il 10/11 (+24,25%) → livello 30.022,45 × (1 + 0,67 × 0,2425) = 34.899,50 $; il 14/11 il minimo 34.800,00 $ lo
tocca (apertura 36.462,93 $) → uscita a 34.899,50 × 0,999 = 34.864,60 $ = +16,13%. Il motore dà lo stesso: uscita 14/11/2023 a
34.864,60 $, pnl +15,91%. W3.2 sulla stessa operazione: 42.241,30 $ l'01/01/2024, +40,46%. Controllo a parte dei livelli ETH di
oggi: 2.125,33 − 0,67 × (2.125,33 − 1.623,09) = 1.788,83 $ e 2.125,33 − 0,50 × 502,24 = 1.874,21 $, uguali al motore.

## Dubbi sul motore e sul criterio (segnalati, non corretti)
1. **Restituzione mediana e uscite totali**: con il rientro A ogni rientro è un'operazione nuova con il suo MFE; i rientri con MFE
   < 10% escono dalla mediana e il movimento perso dopo l'uscita non conta come restituzione. F3-T fissa per costruzione la
   restituzione a ~Z: T33 "passa" (b) con restituzione 39% contro 64% mentre perde il 45% del capitale e peggiora il DD. Il ramo
   "restituzione" di (b) non misura una protezione per le uscite totali; va letto solo insieme ad (a).
2. **OOS che riparte da flat**: il 02/01/2023 il motore apre uno short che nella storia continua non esiste (W3.2 era già short
   dal 08/2022): BTC −18,2%, ETH −14,5%. F0 lo taglia (BTC −14,2%). Da qui vengono il DD OOS di W3.2 (−27,0% BTC), il "+3,9 punti"
   di DD in OOS di tutte le varianti (F0 da solo: insieme OOS −20,6%), i rapporti > 1 delle metà in OOS e la mediana del placebo
   sopra W3.2 (1,19 / 1,49 contro 1,134). È previsto dal PREREG §5, ma l'effetto sui criteri d, f, h non era dichiarato.
3. Criterio (h) vuoto dove il DD non migliora (T50 su BTC ed ETH dal 2021, T33 dal 2021): lì non aggiunge informazione.
4. Candele giornaliere: l'uscita è al livello con lo 0,1% di slittamento; con il controllo orario reale il prezzo può essere
   peggiore. Nessuna variante passa, quindi il ricontrollo a 4 ore del PREREG §8 non è stato fatto. L'MFE non si aggiorna nel
   giorno dell'uscita (effetto minimo sulla restituzione).

## Lezione proposta per RESEARCH.md (testo per la sintesi)
Il limite di restituzione in % del prezzo d'ingresso (dopo +15% di miglior chiusura, uscita se il guadagno scende del 33% o del
50% dal massimo; totale o a metà; con lo stop −20%) non passa: 0/4 varianti (PREREG 9e60cb9). Uscita totale: capitale 31–83% di
W3.2, DD e perdita peggiore peggiori su BTC dal 2021 (−4,1% → −15,8%), perché i rientri comprano tardi (16 su 19 a prezzo peggiore,
mediana +5%, 10 su 19 in perdita) con stop nuovi e più larghi: conferma la lezione 109. Metà al −50%: pari o meglio di W3.2 dal
2021 (BTC 92,7k contro 84,8k, DD −18,7%), ma 84% su BTC dal 2018, 80% su ETH, 75–78% in IS, DD migliore di soli 1,4 punti e
placebo p 0,42 (come una metà venduta a livelli a caso): rende nei trend irregolari del 2022–26, costa nelle code del 2019–21.
La restituzione mediana non va usata per giudicare uscite totali con rientro (scende per costruzione). Un OOS che riparte da
flat crea un'operazione che non esiste nella storia continua: dichiararne l'effetto prima. Non riproporre limiti di restituzione
o trailing in % sul guadagno delle operazioni settimanali.
