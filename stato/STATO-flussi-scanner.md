# STATO — Flussi e deflussi nello Scanner

**Stato:** COMPLETATO

## Prompt originale
Tweet di TraderSZ su NEAR («grandi operatori scaricano lo spot») → «Analisi flussi e deflussi nelle principali top 200 crypto. Ogni quante ore conviene fare un check?
Esiste un modo a basso impatto? Quanto effort richiede? Analizza tweet e dimmi strategia da seguire» → «No Lo scanner deve seguire anche flussi e deflussi. Creiamo
strategia dietro.»

## Step
1. [x] research/flussi_spot: 0/3 dimostrate, lezione 157 → nello Scanner i flussi sono contesto, non segnale
2. [x] radar/flussi.py: una lettura al giorno dentro il giro esistente; dati nello Scanner con l'etichetta che rispecchia l'esito
3. [x] Interfaccia: blocco in Scanner › Settimana (1 e 7 giorni), riga nel dettaglio moneta; etichetta «in uso, con capitale» → «segnale W3.2 aperto»
4. [x] Suite 1.869 OK, render 400/1280 chiaro/scuro, pubblicato, giro 50992155167 ok, 200 monete su 200 sul sito. Da fare se richiesto: revisione indipendente di research/flussi_spot
Fermi per scelta dell'utente («Stop tutto», 21/12): esame W3.2, lotti Tiingo.
