# STATO · Capitale impostabile in Oggi e Posizioni · 04/12/2026
Stato: IN CORSO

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
