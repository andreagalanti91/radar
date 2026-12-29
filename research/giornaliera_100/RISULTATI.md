# 100 $ al giorno su 10.000 $, solo BTC: risultati (29/12/2026)
**Conclusione.** Non raggiungibile con poco rischio. Con calo massimo circa 10% le strategie già create danno 3,5-5,5 $ al giorno (2023-26); per 100 $ servirebbero circa 180.000-285.000 $, oppure un rischio 18-28 volte più alto, con calo oltre il 200% del capitale iniziale.

| 10.000 $, rischio fissato per calo 10% nel 2018-22 | Rischio a op | $/giorno 2018-22 | $/giorno 2023-26 | Calo 2023-26 | 2025 + 2026 | Capitale per 100 $/g |
|---|---|---|---|---|---|---|
| Swing 4h + 1h + Infraday (tutte con stop e obiettivo; composizione a posteriori) | 67 $ | 4,5 | 3,5 | 8,9% | +996 $ | 285.000 |
| Swing 4h + 1h | 91 $ | 3,7 | 3,8 | 10,6% | +1.564 $ | 266.000 |
| Tutte e cinque + opzioni W3.2 | 76 $ | 8,2 | 5,5 | 11,6% | +834 $ | 180.000 |
| Scelta della regola fissata prima (uscite nuove dove votate) | 84 $ | 9,4 | 2,9 | 21,0% | −1.701 $ | - |

Swing + Infraday: 81 operazioni l'anno, 54% vinte, t settimanale 3,1, intervallo 90% da 1,8 a 5,6 $ al giorno; costi doppi 2,5; senza le 5 migliori 2,9. Ultimi due anni 1,4 $ al giorno.
**A 100 $ al giorno su 10.000 $** (tutte + opzioni): 1.366 $ di rischio a operazione, calo 210%, peggior giorno −3.916 $; in un anno 35% di probabilità di dimezzare il conto, 14% di azzerarlo. Swing + Infraday: 42% e 21%.
**«+100 $ e stop»** alla stessa posizione: da 100 a 32 $ al giorno; taglia i giorni che pagano le perdite.
**Miglioramento delle uscite** (540 combinazioni a strategia, scelta 2018-22): 1 su 5 «migliora» (migrazione, t 0,48, non significativa). Swing 4h da +0,61 a +0,07 R, swing 1h da +0,42 a +0,07 R: le nuove uscite si adattavano al passato. Le originali tengono (+0,27 e +0,33 R). W3.2 con stop 10%, obiettivo 15%, 7 giorni resta in utile (Holm 0,011) ma rende un terzo dell'originale.
**Regole di giornata** (15, BTC, sessione di New York): 0 finaliste; 14 su 15 in perdita dopo i costi nel 2017-21.
**Limiti**: ingressi swing e Infraday scelti guardando anche il 2023-26; W3.2 costruita sull'intera storia; opzioni valutate solo a ingresso e uscita. Nasdaq ed ETH non lanciati (richiesta dell'utente: solo BTC).
Codice: u.py, c.py, k.py, g.py, gb.py, excel.py; prove test_u.py, test_g.py. Report `Obiettivo_100_al_giorno.xlsx`.

## Un'operazione al giorno, +100 $ e stop (Addendum 2, 29/12/2026)
**Conclusione.** Respinto: 24 regole x 16 combinazioni di posizione e perdita massima, 384 su 384 in perdita nel 2023-26; anche nel 2018-22 solo 9 su 384 in utile. 0/5 finaliste.
| Finalista (5.000 $ di posizione) | Op 2023-26 | A +100 | In utile / per il pari | $ al giorno | Calo |
|---|---|---|---|---|---|
| ritracciamento W3.2, −200 | 482 | 24% | 54% / 57% | −1,6 | 2.663 $ |
| rottura con W3.2, −150 | 405 | 27% | 48% / 52% | −1,4 | 3.033 $ |
| W3.2 ore 0, −200 | 990 | 29% | 49% / 52% | −2,6 | 4.478 $ |
| W3.2 ore 8, −200 | 990 | 23% | 49% / 52% | −2,1 | 3.789 $ |
| VWAP del mese ore 0, −200 | 1.454 | 31% | 50% / 52% | −3,7 | 8.182 $ |

Costi di un'operazione al giorno: 2.555 $ l'anno con 5.000 $ di posizione, 5.110 $ con 10.000 $. Con commissioni ridotte resta in perdita (da −0,9 a −2,4 $ al giorno sulle finaliste). Soli tocchi forti con +100 e stop: 16 combinazioni su 16 in perdita nel 2023-26.
**«+100 $ e stop» sul piano prudente** (descrittivo): swing + Infraday da 3,5 a 2,7 $ al giorno, calo 9,0%; solo swing da 3,8 a 3,1, calo da 10,6 a 9,0%, giorni a +100 5,8%. La regola costa poco se applicata a ingressi buoni.
**Correzione (deviazione dichiarata)**: per i tocchi Dwell si rientrava all'apertura del minuto del tocco, 0,23% peggio del prezzo vero; ora al minuto dopo (`test_ingressi.py` falliva prima, verde ora). Cambia solo la prova delle uscite nuove di Infraday (ora stop 6%, obiettivo 7%: +0,041 R contro +0,132 dell'originale) e le regole Dwell di questa parte. Verdetti e conto unico invariati.
Codice: giorno.py, forti.py, freno.py, excel2.py. Report `Operazione_al_giorno_100.xlsx`.
