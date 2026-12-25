# Infraday: controlli prima della pubblicazione (25/12/2026)
Regola in `REGOLA.md`. Il motore del tool (`radar/infraday.py`) ridà **le stesse 528 operazioni** dello studio 2018-26 (minuto, verso, prezzo, risultato); con i dati scaricati dal vivo ritrova anche le 8 dell'ultimo mese.

| Da 60.000 $, rischio 0,5%, 2018-26 | Op | Vinte | Conto | Calo | PF |
|---|---|---|---|---|---|
| ordine limite al livello (regola) | 528 | 47% | 84.457 (+40,8%) | 8,9% | 1,25 |
| a mercato 1 minuto dopo il tocco | 524 | 48% | 80.069 | 8,8% | 1,21 |
| a mercato 2 minuti dopo | 522 | 48% | 78.606 | 8,6% | 1,20 |
| a mercato 5 minuti dopo | 510 | 48% | 68.987 | 12,6% | 1,11 |
| a mercato 10 minuti dopo | 501 | 48% | 66.357 | 14,1% | 1,08 |

Anni: +0,9 / +0,8 / +8,6 / +13,9 / +2,3 / −0,1 / +11,1 / +0,3 / −1,8% (2018 → 2026). Long 79.074, short 64.085. Senza le 5 migliori 77.361. Ultimo mese: 2 vinte su 8, −1.248 $ (−2,1%).
**Limiti**: scelta fra 1.440 combinazioni sugli stessi dati; su ETH perde (9.100 da 10.000 a rischio 1%); costi doppi 12.606 da 10.000 invece di 14.076. Per questo va sulla carta.

**Avviso «ordine da preparare»** (`anticipo.py`): distanza scelta 0,8%.

| Distanza | avvisi l'anno | ingressi preceduti da avviso | almeno 5 minuti prima | avvisi diventati ingresso |
|---|---|---|---|---|
| 0,4% | 53 | 59% | 42% | 65% |
| 0,6% | 72 | 73% | 57% | 59% |
| **0,8%** | 87 | 81% | 67% | 55% |
| 1,0% | 104 | 87% | 74% | 49% |

Il codice per il sito è in `tool.patch` (ramo del sito, non pubblicato finché l'utente non approva l'anteprima).
