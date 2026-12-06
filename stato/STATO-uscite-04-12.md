# STATO · Strategia di uscita (guadagno protetto, stop a scalini, prese parziali) · 04/12/2026
Stato: COMPLETATO · decisioni 05/12: B1 no, B2 sì (registro sulla carta, stato/STATO-uscite-carta.md), B3 sì (pubblicato), B4 no per ora

Richiesta: strategia di uscita per W3.2 — stop di perdita (vincolo dell'utente: chiudere se va contro più del 20% dall'ingresso),
prese di profitto parziali (esempi 10/15/20%) e guadagno protetto/stop a scalini; "dimmi tu la migliore secondo i dati"; usare
tutti i dati disponibili (exchange, opzioni, liquidazioni, order flow). Obiettivo: VIA DI MEZZO.

## Esito
0/14 regole passano (PREREG 9e60cb9). W3.2 non cambia. Rapporto: research/uscite/README.md. Lezione 135.

## Fasi
1. Percorsi delle operazioni, inventario dati, PREREG con codice. [x]
2. Backtest per famiglia F0–F5 (6 agenti). [x]
3. Revisione critica: metodo e motore (r1), ricalcolo indipendente (r2). [x] Script e uscite in research/uscite/revisione/.
4. README, lezione 135, indici. [x]
5. Decisioni dell'utente. [ ]

## Decisioni aperte (utente)
- Stop −20% come limite di rischio personale: sì/no (costo: BTC 2018 ×0,90, ETH ×0,94; non scatta su BTC dal 2021).
- Registro su carta (senza applicare) di F3-M50, F4-FLOW e "metà 30 giorni dopo +15%" sulle posizioni aperte e future.
- Indicatore "guadagno protetto" in Oggi/Posizioni (solo informativo: stop sopra o sotto l'ingresso, livello M50).
- Eventuale ciclo nuovo solo su campione mai usato (altri asset o in avanti), una sola ipotesi: "metà nella fase matura".

## Da ricordare
- Stop di W3.2 nello strumento al 02/12: BTC 70.406 $, ETH 2.305 $ (sopra l'ingresso). Prossima decisione domenica 06/12.
- Correzione di metodo per i prossimi PREREG: OOS come fetta della corsa continua; controllo a calendario come riga fissa.
