# STATO · Strategia di uscita (guadagno protetto, stop a scalini, prese parziali) · 04/12/2026
Stato: IN CORSO

Richiesta: strategia di uscita per W3.2 — stop di perdita (vincolo dell'utente: chiudere se va contro più del 20% dall'ingresso),
prese di profitto parziali (esempi 10/15/20%) e guadagno protetto/stop a scalini; "dimmi tu la migliore secondo i dati"; usare
tutti i dati disponibili (exchange, opzioni, liquidazioni, order flow). Obiettivo: VIA DI MEZZO = proteggere senza far scendere il
rendimento oltre una soglia. Revisione critica, confronto, backtest.
Già noto: lezione 109 (TP fissi 0/8), 88 (pareggio), 101 (effetto scala), 133 (dimensione ridotta), W3.2 restituisce in mediana il 62% del MFE.

## Fasi
1. Percorsi delle operazioni (MFE/MAE/restituzione), inventario dati per uscite + PREREG con codice (radar-ricerca). [x]
   Artefatti in research/uscite/: percorsi.py/.csv/.txt, conteggi.py/.txt, regole.py (motore, scarto 0 da radar.weekly: verifica.txt),
   PREREG.md (14 varianti, Holm m = 14, divisione del lavoro §9). DA FARE prima della fase 2: commit di PREREG.md + regole.py insieme.
2. Backtest, confronto, scelta su IS e giudizio su OOS. [ ]
3. Revisione critica (radar-review). [ ]
4. Proposta all'utente (W3.2 cambia solo con ok). [ ]
Cartella: research/uscite/.
