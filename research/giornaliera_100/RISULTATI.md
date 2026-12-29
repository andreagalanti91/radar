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
