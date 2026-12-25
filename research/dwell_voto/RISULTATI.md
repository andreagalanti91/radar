# Il voto dei livelli Dwell: risultati (25/12/2026)
**Conclusione.** Una regola è in utile fuori campione, ma non è promossa: il vantaggio non dipende dai livelli e non si conferma su altre monete.

**Livelli di oggi, uno per uno** (`tabella.py`): 39 livelli, 2.652 arrivi dal 2018, respinto dell'1% 1.357 volte (51%): come una moneta. Le differenze fra livelli poggiano su 17-142 casi ciascuno.

**Le 8 regole, 2021-26, da 10.000 $, rischio 1%, BTC ed ETH** (4.974 e 5.858 tocchi):
| Regola | Op | Vinte | Conto | Calo | PF | BTC / ETH | media pb (finti) | p |
|---|---|---|---|---|---|---|---|---|
| lineare, 2%, 5% | 160 | 47,5% | 10.871 | 6,8% | 1,11 | 11.203 / 9.704 | +9,3 (+6,0) | 0,34 |
| **lineare, 2%, 10%** | 370 | 48,9% | **13.581** | **8,7%** | 1,17 | 12.332 / 11.013 | +14,1 (+4,9) | 0,195 |
| lineare, livello dopo, 5% | 155 | 51,0% | 10.286 | 9,4% | 1,05 | 11.189 / 9.194 | +3,8 (+12,6) | 0,73 |
| lineare, livello dopo, 10% | 352 | 49,1% | 9.627 | 12,6% | 0,99 | 9.865 / 9.759 | −0,8 (+4,3) | 0,68 |
| alberi, 2%, 5% | 182 | 43,4% | 9.311 | 16,9% | 0,94 | 9.360 / 9.948 | −5,3 (−0,3) | 0,66 |
| alberi, 2%, 10% | 433 | 46,7% | 11.536 | 13,7% | 1,07 | 9.029 / 12.777 | +6,2 (+0,7) | 0,27 |
| alberi, livello dopo, 5% | 221 | 48,0% | 10.677 | 18,1% | 1,07 | 10.052 / 10.623 | +5,7 (+2,9) | 0,49 |
| alberi, livello dopo, 10% | 457 | 51,6% | 14.706 | 15,3% | 1,19 | 8.052 / 18.265 | +14,4 (−1,8) | 0,049 (Holm 0,39) |

0 promosse su 8. Su 40 serie di livelli finti la stessa procedura lineare al 10% è in utile nel 62% dei casi: il merito è del contesto (corsa 24 ore, ampiezza, fine settimana, ora), non del livello.
**Regola in grassetto**: anni +10,7 / +6,6 / +4,9 / +7,7 / +6,4 / −4,3% (2026); long +29,9 pb (202), short −4,7 pb (168); costi doppi 11.653; 62 operazioni l'anno (limite 50); media +14,1 pb, intervallo 90% da +0,8 a +27,6.
**Monete nuove** (regola congelata prima): BNB 10.992, SOL 10.239, XRP 9.699, LTC 8.717; media +0,4 pb su 1.361 operazioni; positive 2/4 (ne servivano 3).
**Oggi** (`oggi.py`, 12:25 UTC): soglia +11,2 pb; tutti i livelli entro il 9% hanno voto fra −31 e −50: nessun ingresso.
**Controllo del motore**: le operazioni della regola fissa «corsa 3%» rifatte con un programma scritto da capo coincidono tutte (BTC 2021 124/124, BTC 2024 48/48, ETH 2022 107/107).
Excel: `Dwell_livelli_e_strategia.xlsx` (2.178 formule, 0 errori).
