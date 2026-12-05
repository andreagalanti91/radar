# STATO · Capitale impostabile in Oggi e Posizioni · 04/12/2026
Stato: COMPLETATO (pubblicato e verificato il 05/12; «stesso numero» in Oggi e Posizioni, 02f6d91)

## Prompt originale (per intero)
"Voglio rendere 'Oggi' e 'Posizioni' vorrei impostare il capitale da suddividere eventualmente tra BTC ed ETH.
Per ora era calcolato sui 60k era un esempio.
Altra informazioni, non ho ben capito il funzionamento delle opzioni. In allegato screenshot perché è in perdita, stamani era in profitto."

## Fatto
- Opzione "in perdita": era un errore di valutazione (denaro segnaposto di 5 $). Corretto, testato, pubblicato (commit 6fb8252);
  sul sito alle 14:27 UTC l'opzione vale 6.654 $, risultato +5.173 $. Spiegazione delle opzioni data all'utente.

## In corso
- Agente UI: impostazione in Profilo (totale + quota BTC/ETH, predefinita 50/50, salvata per utente), importi di Oggi, Posizioni
  e Opzioni riscalati lato pagina sul capitale dell'utente; senza capitale resta l'esempio dichiarato "Esempio su 60.000 $";
  Simulatore e Telegram restano sull'esempio. Vincolo: index sotto 850.000 B senza alzare la soglia.
  Render attesi in stato/ux-varianti/capitale/img/. L'agente NON committa.

## Prossima azione
Quando l'agente consegna: leggere il diff, suite completa, guardare i render; mostrare gli screenshot all'utente e pubblicare
solo dopo il suo ok (regola: l'utente sceglie l'interfaccia dalle anteprime). Se l'agente si è fermato a metà (limite d'uso):
controllare `git status`/`git diff radar/dashboard_template.html radar/pages/profilo.html` e riprenderlo o rilanciarlo.

## Aggiornamento 04/12 18:15 UTC
Fatto dall'agente UI e salvato sul ramo di lavoro (c325b2f): riga "Capitale della strategia" in Profilo (capitale in $, quota su
BTC, scorciatoie), `window.CapU` nel template, Oggi/Posizioni/Opzioni/Pre-analisi riscalati per asset, tests/test_capitale.py
(8 test), suite completa verde in copia pulita (818), pagina a 849.518 B. Immagini in stato/ux-varianti/capitale/img/ (8 nel
repo), mandate all'utente. NON pubblicato.
Da fare prima di pubblicare: contratti interi delle opzioni (voce A21 di stato/controllo/CORREZIONI-PAGINA.md, agente blocco A);
nota "ricostruita" dell'opzione (A22). Dubbio lasciato all'utente: riga del capitale in vista anche nella pagina Opzioni.
Prossima azione: pubblicare insieme alle correzioni della pagina del controllo; verificare sul sito con capitale non impostato
(numeri dell'esempio invariati) e impostato.

## Decisione 05/12 · «Stesso numero» fra Oggi e Posizioni
Utente (05/12): il numero grande di Posizioni (BTC ed ETH) è lo stesso di Oggi: risultato sul capitale da `capAt` allo stesso
prezzo (REF/REFE), stesso arrotondamento, tramite la funzione comune `capBig` (anche la riga di Oggi la usa). Senza capitale
impostato vale l'esempio del report in entrambe; asset fuori dal capitale: la % con «non nel tuo capitale» in entrambe; senza
prezzo dal vivo: `pnl_pct` del report in entrambe. Il movimento del prezzo resta sotto, piccolo: «prezzo: +x% dall'ingresso»
(sostituisce la scelta del 03/12 e la riga «come in Oggi» di cbdfe8d). Popup Dettagli: «Valore ora» senza più la differenza sul
nozionale (era un altro guadagno), più la riga «Risultato sul capitale» con lo stesso numero. Telegram non toccato.
Test: tests/test_capitale.py `test_stesso_numero_grande_in_oggi_e_posizioni` (anche nelle varianti di test_guadagno_protetto).
