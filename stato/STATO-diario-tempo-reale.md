# STATO — Registro e diario in tempo reale (vista Breve)

**Stato:** COMPLETATO (12/12/2026, in prova dall'utente nel weekend)
**Avvio:** 12/12/2026

## Prompt originale
"Ok registra e diario in tempo reale con le operazioni. Faccio test nel weekend se funziona"

## Piano
1. Bot Telegram: comandi letti ogni 1–2 minuti dentro il ciclo orario di liqsnap.yml (un solo lettore: quando la catena è viva
   il giro completo non legge Telegram), con journal.json e lo stato di getUpdates in un file proprio per evitare conflitti con
   data/state.json. — agente radar-dati
2. Pagina Breve: «Registro e diario» si ricarica ogni minuto da data/journal.json del ramo pubblicato (raw GitHub, repo pubblico,
   journal già pubblico), con P/L in tempo reale delle operazioni brevi aperte ($, %, R) sul prezzo dal vivo. — agente radar-ui
3. Suite pulita, deploy con suite verde obbligatoria, verifica sito, prova reale di un comando (solo se l'utente lo chiede).

## Vincoli
W3.2, promemoria di conferma e comandi esistenti invariati; nessun avviso nuovo.

## Prossima azione
Pubblicato e verificato: b3e29c9 (run 48975313949, sito = artifact, 400/1280 OK, P/L dal vivo e apertura automatica provati).
Catena liqsnap.yml riavviata dall'utente alle 12:47 UTC (run 48976026607, codice nuovo); data/tg_state.json creato (1484a7d).
Note: il CDN di raw.githubusercontent ignora ?t= (max-age 300): dal comando alla pagina 2–6 minuti. Controllo programmato alle
13:08 UTC sul primo funzionamento reale. Se l'utente segnala risposte mancanti: log del passo del ciclo, righe [diario].
