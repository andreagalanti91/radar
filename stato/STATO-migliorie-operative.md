# STATO — Migliorie operative W3.2 + diagnosi ETH + registro eccesso short (09/12/2026)
**Stato:** IN CORSO

## Prompt originale
Dopo lo studio margini W3.2 (Lezione 142) proposti: migliorie operative (quantità su prezzo eseguito, stop su exchange,
conferma con promemoria), diagnosi della soglia long di distribuzione su ETH, registro dal vivo dell'eccesso short.
Utente: "Ok procediamo alle ore 12.50 quando reset limiti 5h" (interpretato come sì a tutti e tre, promemoria Telegram incluso;
detto all'utente, nessuna correzione ricevuta). Avvio 12:50 da promemoria programmato.

## Lavori
A (radar-dati): piano con quantità nozionale sul prezzo eseguito + banda; stop-market reduce-only resting, margine isolato,
   leva 1x; stato "in attesa di conferma" con promemoria Telegram (unico avviso nuovo); riga di log del controllo stop;
   registro dell'eccesso short (solo annotazione). Regole W3.2 invariate.
B (radar-ricerca): diagnosi robustezza soglia FUND_HOT su ETH (PREREG prima, nessuna variante da adottare).

## Prossima azione
A: commit 3fe5de6, deploy 060c6cd, run 48303347294 in corso; poi verifica sito 400/1280 e testi prima/dopo all'utente. Promemoria d'uscita spenti (USCITE=False) in attesa di approvazione. B COMPLETATO (lezione 143).
