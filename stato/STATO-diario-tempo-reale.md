# STATO — Registro e diario in tempo reale (vista Breve)

**Stato:** IN CORSO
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
Attendere i due agenti.
