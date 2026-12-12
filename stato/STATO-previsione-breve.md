# STATO — Previsione di breve termine migliorata + registro degli esiti

**Stato:** COMPLETATO (12/12/2026)
**Avvio:** 12/12/2026

## Prompt originale
"Su breve dobbiamo migliorare la previsione · Registro e diario verifica se funziona · Da registrare se la previsione funziona ed è
giusta, graficamente mantienila nel grafico" → scheda di avvio (4 fasi) → "Ok" (autonomia tutto A).

## Scelte
- Se la previsione nuova non passa i criteri preregistrati: in pagina solo cono calibrato + registro esiti, con nota esplicita.
- Nessun avviso Telegram sulle previsioni. W3.2 invariata.

## Fasi
1. research/previsione_breve/: PREREG + modello semplice (direzione 1h/4h, cono 10–90° percentile) — agente radar-ricerca.
2. radar/previsioni_breve.py + data/previsioni_breve.json: registro di ogni previsione (ALC e nuova) con esito alla scadenza.
3. Grafico Breve: previsioni passate con esito (verde/rosso), riga «giuste X su N, dal vivo».
4. Revisione, suite pulita, deploy con suite verde, verifica sito.
Diario: nessun comando ricevuto finora (offset fermo dalle 12:47); verificare il log del run liqsnap 48976026607 a fine giro.

## Prossima azione
Nessuna. Pubblicati e verificati: registro delle previsioni (65b3f50, run 49009936505) e cono calibrato B2 (2d76cb1, run
49014273934, sito = artifact). Lezione 148: direzione respinta (52–54%, come il contrarian), cono B2 calibrato (~80%, 2 su 3
nelle ore agitate). Diario: bot veloce attivo e senza blocchi nelle 5 ore 12:47–17:47 UTC; nessun comando ancora dall'utente.
Da sorvegliare: copertura del cono a 90 giorni (74–86%), deriva della coda bassa a 24 h; % ALC dal vivo dopo 20 esiti.
