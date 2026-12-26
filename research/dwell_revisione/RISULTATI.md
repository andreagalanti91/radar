# Revisione della strategia Dwell: risultati (26/12/2026)
**In breve**: la strategia è in utile solo sui tocchi forti di BTC. Mettere l'obiettivo 0,1% prima del livello, dove scatta l'ordine opposto, rende coerenti long e short e porta il conto da 81.531 a 85.532 $ (calo 8,7 → 7,0%). La soluzione in profitto è affiancarla a W3.2 + opzioni, non usarla da sola.

**Controllo della base** (BTC, 524 operazioni, 48% vinte, +0,12R): long +0,19R, short +0,04R (dal 2023 −0,11R su 50); G/P < 0,75: +0,03R su 71 (sei monete −0,08R su 594); livelli dentro lo stop: +0,13R contro +0,12R; 10 operazioni migliori = metà del guadagno; 2025-26 −0,05R su 53; serie negativa più lunga 10. Sei monete insieme −0,000R.
11 stop su 270 dopo aver mancato l'obiettivo di meno dello 0,1%.

Con l'obiettivo corretto i setup con G/P < 0,75 su BTC fanno +0,06R su 89 (2023-26 +0,20R su 17) contro +0,16R degli altri: rendono meno ma non perdono, quindi nessun consiglio di saltarli in pagina.

**Correzioni** (R sei monete 2018-22 / 2023-26, stop su misura): tenute nella scelta a, f, g. Finaliste e p con Holm su 200 serie di livelli a caso, 2023-26:
| | Sei monete 2023-26 | Holm | Monete in utile | BTC 2023-26 | Esito |
|---|---|---|---|---|---|
| a obiettivo 0,1% prima | +0,039R (base +0,037) | 0,03 | 5/6 | 65.783 $, calo 3,5% | promossa, ma sulla base il vantaggio è minimo |
| f solo rimbalzo nel range | +0,092R | 0,04 | 5/6 | 60.969 $, 47 op | promossa sulle sei monete; su BTC p 0,42 |
| a + f + g | +0,148R | 0,08 | 5/6 | 63.171 $, 28 op | no |

Respinte: G/P ≥ 1 e ≥ 1,5 (l'obiettivo più lontano non viene raggiunto), stop oltre il gruppo, entrata sull'ultimo livello del gruppo.
Su BTC lo stop fisso 1,5% resta migliore dello stop su misura. La correzione a rispetta il criterio di coerenza: +0,013/+0,018R su BTC e +0,001/+0,012R sulle sei monete in entrambi i periodi. Con la regola esatta del pannello (`gradi_nuovi.py`): un ordine 85.514 $, tre ordini 73.568 → 76.678 $ (`gradi_a.py` dava 78.689 $ perché sceglieva il livello con distanze leggermente diverse); medi e deboli restano in perdita (b, solo coerenza: non proposta, peggiora oltre 0,02R su BTC).
Costi circa raddoppiati: 77.883 $. Rischio 1%: 119.540 $, calo 13,7%.

**Con W3.2 + opzioni, 2021 - 21/12/2026, 60.000 $** (correlazione mensile 0,01; calo a fine giornata):
| | Finale | All'anno | Calo | Mesi in utile |
|---|---|---|---|---|
| Dwell corretto da solo, 0,5% | 78.018 | +4,5% | 4,8% | 50% |
| 40% W3.2 + opzioni | 195.643 | +21,9% | 8,9% | 50% |
| 40% W3.2 + opzioni, più Dwell | 254.187 | +27,4% | 9,5% | 62% |
| 100% W3.2 + opzioni, più Dwell | 1.235.114 | +66,0% | 22,3% | 61% |

Senza i 5 giorni migliori di W3.2 la riga al 40% scende a 196.939 $. Gran parte del guadagno è di W3.2 e di poche opzioni, su dati già visti. La quota del 40% è scelta a posteriori per stare sotto il 10%.
Deviazione: `run.py` rinominato `scelta_dw.py` per un conflitto di nome, dopo la scelta e prima della verifica; regole invariate. Operazioni in `Dwell_revisione.xlsx`.
