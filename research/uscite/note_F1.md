# Note F1 · prese di profitto parziali a scalini (con stop −20%) · 04/12/2026

Esecuzione: `python3 run_F1.py` (~70 s) → `ris_F1.csv` (9 righe per regola: 2 varianti, 4 vicini, senza F0, rientro N, senza
spillo), `placebo_F1.csv`. Solo `regole.py` (commit 9e60cb9), nessuna regola o soglia fuori dal PREREG. Nessuna deviazione.

## Verdetto: 0/2 passano. W3.2 resta com'è.
- **F1-G1** (1/3 a +10%, 1/3 a +20%, resto W3.2): NON passa. Falliscono **a, d, e, f, g, h**; tengono b (DD) e c.
- **F1-G2** (25% a +10/+15/+20/+30%, poi rientro A): NON passa. Falliscono **a, c, d, e, f, g, h**; b tiene solo per un
  effetto di misura (dubbio 1).
- Il capitale scende al 33–68% di W3.2 (soglia 90%). Il DD migliora davvero solo con G1 dal 2021 (−12,0% contro −21,1%).

## Tabella (10.000 $ a 1x, costi inclusi; insieme = 20.000 $; fra parentesi il rapporto con W3.2)
| Regola | Campione | Finale $ | CAGR | DD | CAGR/DD | MAR | Op. | WR | Peggiore | Restit. med. |
|---|---|---|---|---|---|---|---|---|---|---|
| W3.2 | BTC 2018 | 242.755 | 43,1 | −37,3 | 1,157 | 62,5 | 23 | 78,3 | −25,1 | 50,9 |
| F0 solo | BTC 2018 | 218.383 (0,90) | 41,4 | −40,1 | 1,033 | 51,9 | 27 | 66,7 | −12,5 | 50,9 |
| **G1** | BTC 2018 | 79.534 (0,33) | 26,3 | −32,8 | 0,800 | 21,2 | 27 | 70,4 | −12,5 | 59,0 |
| **G2** | BTC 2018 | 83.153 (0,34) | 26,9 | −32,8 | 0,820 | 22,3 | 41 | 63,4 | −14,6 | 37,6 |
| Buy & hold | BTC 2018 | 43.492 | 18,0 | −81,2 | 0,221 | 4,1 | | | | |
| W3.2 (= F0) | BTC 2021 | 84.820 | 43,7 | −21,1 | 2,069 | 35,4 | 14 | 92,9 | −4,1 | 61,7 |
| **G1** | BTC 2021 | 56.615 (0,67) | 34,2 | −12,0 | 2,861 | 39,0 | 14 | 100 | +0,5 | 58,7 |
| **G2** | BTC 2021 | 45.725 (0,54) | 29,4 | −21,2 | 1,386 | 16,8 | 24 | 70,8 | −14,6 | 37,6 |
| Buy & hold | BTC 2021 | 20.624 | 13,1 | −76,6 | 0,171 | 1,4 | | | | |
| W3.2 | ETH 2021 | 39.572 | 26,4 | −27,5 | 0,960 | 10,8 | 15 | 60,0 | −21,4 | 72,7 |
| F0 solo | ETH 2021 | 37.164 (0,94) | 25,1 | −29,7 | 0,844 | 9,1 | 16 | 56,2 | −19,0 | 74,4 |
| **G1** | ETH 2021 | 26.944 (0,68) | 18,4 | −23,2 | 0,795 | 7,3 | 16 | 68,8 | −19,0 | 70,9 |
| **G2** | ETH 2021 | 24.389 (0,62) | 16,4 | −23,2 | 0,709 | 6,2 | 23 | 60,9 | −19,0 | 37,6 |
| Buy & hold | ETH 2021 | 13.355 | 5,1 | −79,3 | 0,064 | 0,4 | | | | |
| W3.2 | Insieme 2021 | 124.392 | 36,5 | −20,2 | 1,810 | 25,9 | 29 | 75,9 | −21,4 | 64,3 |
| F0 solo | Insieme 2021 | 121.984 (0,98) | 36,1 | −21,4 | 1,684 | 23,8 | 30 | 73,3 | −19,0 | 65,4 |
| **G1** | Insieme 2021 | 83.559 (0,67) | 27,6 | −11,8 | 2,347 | 27,0 | 30 | 83,3 | −19,0 | 60,9 |
| **G2** | Insieme 2021 | 70.114 (0,56) | 23,8 | −17,6 | 1,354 | 14,2 | 47 | 66,0 | −19,0 | 37,6 |
| W3.2 | Insieme OOS | 51.936 | 27,8 | −24,5 | 1,134 | 6,5 | 21 | 71,4 | −21,4 | 65,4 |
| F0 solo | Insieme OOS | 55.148 (1,06) | 29,7 | −20,6 | 1,441 | 8,5 | 21 | 71,4 | −19,0 | 65,4 |
| **G1** | Insieme OOS | 46.720 (0,90) | 24,3 | −17,8 | 1,368 | 7,5 | 21 | 81,0 | −19,0 | 60,3 |
| **G2** | Insieme OOS | 39.304 (0,76) | 18,9 | −18,5 | 1,024 | 5,2 | 31 | 61,3 | −19,0 | 37,6 |

IS / OOS (finale $, rapporto con W3.2, DD):
| | BTC IS 2018–22 | ETH IS 2021–22 | BTC OOS 2023→ | ETH OOS 2023→ |
|---|---|---|---|---|
| W3.2 | 65.568 · −37,3 | 19.628 · −17,8 | 33.046 · −27,0 | 18.890 · −27,5 |
| G1 | 25.235 (0,39) · −32,8 | 13.605 (0,69) · −15,3 | 27.852 (0,84) · −18,2 | 18.867 (1,00) · −23,2 |
| G2 | 33.675 (0,51) · −32,8 | 14.750 (0,75) · −15,3 | 23.435 (0,71) · −21,2 | 15.868 (0,84) · −23,2 |

Buy & hold OOS: BTC 36.062 $ (DD −53,0), ETH 14.004 $ (DD −67,6).

## Criteri a–h (`R.giudica`)
| | a capitale ≥ 90% | b protezione | c perdita peggiore | d IS/OOS | e vicini | f placebo | g senza il migliore | h pari DD |
|---|---|---|---|---|---|---|---|---|
| G1 | NO: 0,33 / 0,67 / 0,68 / 0,67 | sì: DD +4,5 / +9,1 / +4,3 / +8,4 | sì: −12,5 / +0,5 / −19,0 | NO: capitale 0,39 / 0,69 / 0,84 in BTC IS, ETH IS, BTC OOS; restituzione peggiore in IS (−25 e −32 punti) | NO: ×0,75 a 0,56 (2021) e 0,78 (OOS); ×1,25 a 0,75 (2021) | NO: p 0,836 | NO: BTC 2018 0,42, BTC 2021 0,82 (ETH 0,90) | NO: BTC 2018 ed ETH 2021 |
| G2 | NO: 0,34 / 0,54 / 0,62 / 0,56 | sì solo di misura (dubbio 1): DD +4,5 / −0,1 / +4,3 / +2,6 | NO: BTC 2021 −14,6 contro −4,1 | NO: 0,51 / 0,75 / 0,71 / 0,84 / 0,76 | NO: ×0,75 a 0,58 e 0,74; ×1,25 a 0,73 | NO: p 0,997 | NO: 0,42 / 0,64 / 0,75 | NO: ovunque il DD migliori |

Placebo (1.000 estrazioni, livelli U[5%; 60%] per operazione, CAGR/DD dell'insieme OOS): G1 1,368 contro mediana del placebo
1,511 (W3.2 1,134, F0 solo 1,441) → p 0,836; G2 1,024 contro 1,431 → p 0,997. p > 0,05: Holm non passa in nessun ordine.
Livelli a caso (in media più alti) fanno meglio di +10/+20%: i livelli scelti non hanno nulla di speciale.

Criterio h (lezione 101), W3.2 a rischio ridotto allo stesso DD:
| | BTC 2018 | BTC 2021 | ETH 2021 | Insieme 2021 | Insieme OOS |
|---|---|---|---|---|---|
| G1 | 79.534 contro 182.587 (R 0,20) NO | 56.615 contro 35.552 (R 0,125) sì | 26.944 contro 34.754 (R 0,205) NO | 83.559 contro 60.700 (R 0,13) sì | 46.720 contro 45.638 (R 0,175) sì |
| G2 | 83.153 contro 182.587 NO | DD non migliora | 24.389 contro 34.754 NO | 70.114 contro 104.172 (R 0,21) NO | 39.304 contro 47.087 (R 0,185) NO |

G1 su BTC dal 2021 non è solo effetto scala: a pari DD (−12%) rende 56,6k contro 35,6k. Non regge però su BTC 2018 (0,44) né
su ETH (0,78): lì il DD nasce da operazioni che non arrivano mai a +10%, dove le prese non agiscono.

## Sensibilità (descrittive)
| Regola | BTC 2018 | BTC 2021 | ETH 2021 | Insieme 2021 | Insieme OOS |
|---|---|---|---|---|---|
| G1 ×0,75 (+7,5 / +15%) | 61.580 · −32,8 | 45.758 · −12,0 | 23.828 · −20,8 | 69.586 (0,56) · −11,8 | 40.442 (0,78) · −18,1 |
| G1 ×1,25 (+12,5 / +25%) | 97.624 · −32,8 | 63.535 · −18,0 | 29.739 · −28,0 | 93.273 (0,75) · −17,3 | 50.959 (0,98) · −20,6 |
| G1 senza F0 | 93.088 · −30,4 | 56.615 · −12,0 | 27.431 · −25,4 | 84.046 (0,68) · −12,6 | 43.950 (0,85) · −21,8 |
| G1 rientro N | 92.063 · −25,5 | 56.615 · −12,0 | 27.976 · −23,2 | 84.591 (0,68) · −11,8 | 46.720 (0,90) · −17,8 |
| G1 senza spillo 15/10/2018 | 89.773 (0,37) · −27,5 | | | | |
| G2 ×0,75 | 66.636 · −32,8 | 47.834 · −21,2 | 24.225 · −26,1 | 72.058 (0,58) · −15,0 | 38.655 (0,74) · −18,7 |
| G2 ×1,25 | 105.339 · −32,8 | 60.230 · −18,0 | 30.373 · −28,8 | 90.603 (0,73) · −17,0 | 49.715 (0,96) · −20,6 |
| G2 senza F0 | 95.272 · −30,4 | 43.689 · −21,2 | 24.942 · −25,4 | 68.632 (0,55) · −17,3 | 36.493 (0,70) · −22,4 |
| G2 rientro N | 75.822 · −25,5 | 56.983 · −13,5 | 24.353 · −23,2 | 81.337 (0,65) · −12,7 | 47.400 (0,91) · −18,5 |
| G2 senza spillo | 94.327 (0,39) · −26,7 | | | | |

- Vicini monotoni: più alti i livelli, meno costano; il limite è "nessuna presa" (F0 solo: 121.984 / 55.148).
- Lo spillo vale ~10k $ e 5–6 punti di DD su BTC 2018; il verdetto non cambia (0,37 / 0,39).
- G2 senza rientro rende più che con il rientro A dal 2021 (81k contro 70k, DD −12,7 contro −17,6): i rientri costano
  (BTC dal 2021: 10 rientri, 4 vincenti, −17,5 punti; perdita peggiore −14,6%). Conferma la lezione 109.
- Confronto con la lezione 109 (metà a +10%: 62% di W3.2, DD −14,3): G1 dà 67% e DD −12,0. Stesso quadro.

## Quanto rende ogni scalino
Contabilità per presa: prezzo della presa contro l'uscita che la stessa quota avrebbe avuto con il solo F0, in punti di capitale
dell'operazione (somma sulle operazioni); $ = sul capitale della variante all'ingresso.
| | Scalino | BTC 2018 | BTC 2021 | ETH 2021 |
|---|---|---|---|---|
| G1 | 1/3 a +10% | 20 prese (6 aiutano, 14 costano): −91,0 pt, −12.942 $ | 14 (5/9): −42,8 pt, −6.188 $ | 14 (7/7): −34,4 pt, −4.055 $ |
| G1 | 1/3 a +20% | 17 (7/10): −53,0 pt, −4.205 $ | 12 (7/5): −15,0 pt, −552 $ | 10 (4/6): −23,8 pt, −2.388 $ |
| G2 | 25% a +10% | 20 (6/14): −68,3 pt, −11.241 $ | 14 (5/9): −32,1 pt, −4.114 $ | 14 (7/7): −25,8 pt, −2.784 $ |
| G2 | 25% a +15% | 19 (9/10): −52,3 pt, −7.452 $ | 13 (8/5): −22,0 pt, −2.353 $ | 11 (5/6): −25,3 pt, −2.920 $ |
| G2 | 25% a +20% | 17 (7/10): −39,7 pt, −3.630 $ | 12 (7/5): −11,2 pt, −316 $ | 10 (4/6): −17,9 pt, −1.719 $ |
| G2 | 25% a +30% (chiude) | 16 (7/9): −10,7 pt, +2.999 $ | 11 (6/5): +7,2 pt, +2.749 $ | 8 (5/3): −8,2 pt, −268 $ |
| G2 | rientri dopo +30% | 14 (8 vincenti): +32,8 pt, −5.390 $ | 10 (4 vincenti): −17,5 pt, −6.186 $ | 7 (3 vincenti): +9,6 pt, +153 $ |

Nessuno scalino rende in somma. Il primo (+10%) costa più di tutti; il costo scende salendo di livello. La mediana per presa
è vicina a zero (da −2,3 a +2,2 punti): il costo sta nelle code. OOS (BTC / ETH, punti): G1 +10% −24,4 / −17,0, +20% −7,1 /
−1,5; G2 +10% −18,3 / −12,8, +15% −12,1 / −9,0, +20% −5,3 / −1,1, +30% +5,3 / +5,4, rientri −15,7 / −16,6.

## Operazioni: dove la presa ha aiutato e dove è costata (variante contro il solo F0, per operazione originale)
Differenza di crescita del capitale nel tratto dell'operazione (punti) e in $ sul capitale del riferimento all'ingresso.
BTC dal 2021 (10.000 $ dal 01/01/2021; F0 = W3.2), G1: aiuta in 8 operazioni su 14 (+23,5 punti), costa in 6 (−82,4 punti).
| | Costate di più | Aiutate di più |
|---|---|---|
| G1 BTC | long 01/02/2021 −27,8 pt (−2.779 $) · long 12/02/2024 −18,4 (−6.140 $) · long 23/10/2023 −17,2 (−4.089 $) · long 23/09/2024 −11,6 (−5.509 $) · long 04/10/2021 −7,3 (−1.157 $) | short 25/05/2026 +6,2 pt (+4.778 $) · short 03/01/2022 +5,7 (+1.094 $) · long 24/08/2026 +4,6 (+3.758 $) · long 02/08/2021 +2,5 (+374 $) · long 28/04/2025 +2,2 (+1.356 $) |
| G1 ETH | long 08/03/2021 −42,8 pt (−4.283 $) · long 22/01/2024 −28,4 (−6.172 $) · long 30/10/2023 −8,0 (−1.368 $) · long 09/08/2021 −5,9 (−1.037 $) | long 11/11/2024 +11,6 pt (+3.208 $) · long 24/08/2026 +5,4 (+1.858 $) · short 14/11/2022 +3,7 (+653 $) · short 19/09/2022 +3,4 (+646 $) · short 04/05/2026 +3,3 (+1.078 $) |
| G1 BTC 2018–20 (campione BTC dal 2018) | long 14/12/2020 −37,9 pt (−5.689 $) · long 13/05/2019 −24,3 (−1.937 $) · long 26/10/2020 −17,4 (−1.858 $) | short 16/03/2020 +4,1 (+476 $) |
| G2 BTC | long 23/10/2023 −26,6 pt (−6.322 $) · long 01/02/2021 −23,8 (−2.377 $) · long 12/02/2024 −13,1 (−4.383 $) · long 23/01/2023 −13,0 (−2.727 $) · short 15/08/2022 −9,0 (−1.748 $) · long 28/04/2025 −6,0 (−3.729 $) | short 25/05/2026 +6,9 pt (+5.375 $) · long 02/08/2021 +5,7 (+870 $) · long 24/08/2026 +3,4 (+2.818 $) · short 03/01/2022 +2,9 (+556 $) |
| G2 ETH | long 08/03/2021 −31,1 pt (−3.115 $) · long 22/01/2024 −26,4 (−5.744 $) · long 30/10/2023 −12,2 (−2.099 $) · long 23/01/2023 −11,8 (−1.924 $) | long 11/11/2024 +13,0 pt (+3.609 $) · long 24/08/2026 +4,1 (+1.394 $) · short 08/08/2022 +3,5 (+680 $) |

Le prese aiutano di 2–13 punti nelle operazioni che tornano indietro (MFE +12/+35%, uscita vicino a zero); costano 17–43
punti nei trend chiusi da W3.2 a +30/+107%. È la stessa asimmetria delle lezioni 73, 105, 109.

## Verifica a mano (BTC dal 2021, G1, long con ingresso 01/02/2021; ricalcolo dalle candele, senza il motore)
- Segnale 31/01/2021: chiusura 33.092,98, ATR settimanale 4.619,89 → stop iniziale a 34,90% → esposizione 0,25 / 0,3490 = 0,7163.
- Ingresso: apertura 33.092,97 × 1,001 = 33.126,06 $; 10.000 $ × 0,7163 = 7.163,16 $ = 0,216239 BTC; commissione 7,16 $.
- Presa 1: +10% = 36.438,67; 03/02/2021 (apertura 35.472,71, massimo 37.662,63) → eseguita a 36.438,67 × 0,999 = 36.402,23;
  1/3 = 0,072080 BTC × (36.402,23 − 33.126,06) = +236,15 $; commissione 2,62 $.
- Presa 2: +20% = 39.751,28; 06/02/2021 (apertura 38.289,32, massimo 40.955,51) → 39.711,52; 0,072080 BTC → +474,68 $;
  commissione 2,86 $.
- Resto 0,072080 BTC: uscita di W3.2 (distribuzione) il 22/02/2021 a 57.354,94 → +1.746,41 $; commissione 4,13 $.
- Totale 2.447,62 − 7,16 = **+2.440,45 $ (+24,40%)**; il motore dà +24,40% = 2.440,45 $: coincide al centesimo.
- W3.2 sulla stessa operazione: +52,20%. Movimento realizzato +34,3% contro +73,1% (MFE +76,2%).

## Dubbi sul motore e sulle misure (segnalati, non corretti)
1. **Restituzione mediana e uscita totale.** `restituzione` usa il MFE dell'operazione della variante. Con G2 la chiusura a +30%
   tronca il MFE: ogni operazione che arriva a +30% dà (29,87 − 18,63) / 29,87 = 37,6%, una costante della griglia, uguale
   in tutti i campioni. Il criterio b di G2 passa su BTC 2021 e sull'insieme 2021 (ΔDD −0,1 e +2,6, sotto 3 punti) solo per
   questo. Riferita al MFE dell'operazione originale di W3.2 la restituzione di G2 è 55,9 / 51,2 / 67,4 contro 50,9 / 61,7 /
   72,7: mai 15 punti di miglioramento. Non cambia il verdetto di G2; va controllato per F2, F3-T e F5 (uscite totali).
2. **Arrotondamento di `rapporto`.** G1 insieme OOS = 46.720 / 51.936 = 0,8996, arrotondato a 0,900: per `giudica` vale come
   ≥ 0,90. Ininfluente qui (d fallisce altrove).
3. **Rientro A apre operazioni che W3.2 non ha mai fatto**, anche di segno opposto: G2 su BTC chiude lo short a +30% il
   24/01/2022 e il 28/03/2022 apre un long (−7,2%); W3.2 quel lunedì stava chiudendo lo short e quel long non l'ha preso.
   È il comportamento dichiarato (§4, §8), ma i rientri non sono solo "rientri nello stesso trend".
4. **Prese nel giorno d'ingresso** (BTC 13/05/2019, 16/03/2020, 23/10/2023; ETH 03/02/2025 con due prese): corrette con
   l'ingresso all'apertura, ma da ricontrollare a 4 ore se una variante passasse (nessuna passa).
5. **Regola prudente "stop e presa nello stesso giorno"**: mai applicata (0 casi nei tre campioni). Slittamento dello 0,1%
   sulle prese a limite: circa 0,03 punti per presa, trascurabile.
6. **Criterio h**: DD arrotondato a 0,1 e griglia di R a 0,005; W3.2 ridotta ha un DD fino a 0,5 punti migliore della
   variante (prudente contro la variante). Ininfluente: G1 fallisce h con 0,44 e 0,78.
7. Il DD di G1 su BTC 2018 (−32,8) viene da F0 più che dalle prese: F0 solo ha −40,1 contro −37,3 di W3.2.

## Testo proposto per la lezione (parte F1)
Le prese parziali a scalini con stop −20% (1/3 a +10% e +20%; 25% a +10/15/20/30% con rientro) non sono una via di mezzo:
0/2 passano (PREREG 9e60cb9). Capitale 33–68% di W3.2 (BTC 2018: 80–83k contro 243k; insieme 2021: 84k e 70k contro 124k),
placebo p 0,84 e 1,00 (livelli a caso fanno meglio). Ogni scalino costa in somma, il +10% più di tutti (−43 punti di capitale
su 14 operazioni BTC dal 2021; il +20% −15): le prese aiutano di 2–13 punti nelle operazioni che tornano indietro e costano
17–43 punti nei trend. G1 abbassa il DD dal 2021 (−12,0% contro −21,1%) e lì batte W3.2 a rischio ridotto a pari DD (56,6k
contro 35,6k), ma non su BTC 2018 (0,44) né su ETH (0,78). La chiusura a +30% con rientro aggiunge 10 rientri (4 vincenti) e
porta la perdita peggiore di BTC da −4,1% a −14,6%. Conferma le lezioni 73, 105, 109. La restituzione mediana misurata sul
MFE della variante premia per costruzione le uscite totali: usare il MFE dell'operazione originale.
