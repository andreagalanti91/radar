# STATO · sblocchi di ANT e promemoria per lo short
**Stato: COMPLETATO** · online dal 30/12/2026 (giro 52632830519) · resta da inserire la data dei risultati quando sarà ufficiale (controllo ogni venerdì)
**Richiesta (29/12/2026):** «Ricordati queste date metti alert su ant devo shortare qualche giorno prima di entrambi gli sblocchi»
(i due sblocchi pesanti: 1,7 miliardi dopo i risultati 2026 e 3,0 miliardi dopo i risultati del 1° trimestre 2027).

## Date (quantità massime vendibili; fonti secondarie concordi ecmsource.com e ceoeconomy.com, prospetto SEC non leggibile da qui)
| Quando | Azioni |
|---|---|
| 05/01/2027 · 19/01/2027 · 02/02/2027 | 303 · 353 · 353 milioni |
| 2° giorno di borsa pieno dopo i risultati 2026 (bilancio da depositare entro il 31/03) | **1,7 miliardi** |
| 13, 27, 41, 55 e 69 giorni dopo | 480 milioni ogni volta |
| 2° giorno dopo i risultati del 1° trimestre 2027, al più tardi 17/05/2027 | **3,0 miliardi** |
| 34, 48, 62 e 76 giorni dopo | 447 milioni ogni volta |
| 2° giorno dopo i risultati del 2° trimestre 2027 | 558 milioni |
| 27, 41, 55, 69 e 83 giorni dopo | 502 milioni ogni volta |
| 2° giorno dopo i risultati del 3° trimestre 2027, al più tardi 18/11/2027 | 1,9 miliardi |

## Fatto
- `radar/eventi_azioni.py`: tabella `SBLOCCHI`, promemoria Telegram 5 e 2 giorni di borsa prima dei due pesanti (`avviso_sblocchi`), ANT nella lista fissa
  (dal 22/12, tolti i wallet, non era più seguita). I tre piccoli usano l'avviso «la sera prima» già esistente. Test: `tests/test_sblocchi_ant.py`.
- Promemoria, non segnale: W3.2 invariata.

## Prossima azione
Quando Anthropic annuncia la data dei risultati (comunicato, sito investitori o SEC): scriverla in `SBLOCCHI`, campo `risultati`, es.
`("2027-02-24", "dopo la chiusura")`, provare i test e pubblicare. Vale per i risultati 2026 e poi per il 1° trimestre 2027.

## Da sapere
Intorno allo sblocco del 15/12/2026 ANT è salita: 113,90 $ il 10/12, 136,88 $ il 17/12 (perp xyz:ANT, chiusure giornaliere).
Sul perp gli short pagavano un funding di circa il 10% l'anno (letto il 29/12).
