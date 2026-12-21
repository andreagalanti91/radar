# STATO — Wallet simili a Wallet 3 e miglioramenti della sezione Wallet seguiti

**Stato:** IN CORSO

## Prompt originale
«Cerca altri wallet con la stessa strategia. Dimmi come potremmo migliorare la sezione wallet seguiti.»

## Step
1. [ ] Ricerca dei simili (agente radar-wallet, research/wallet_seguiti/simili_w3/: CRITERI_W3.md prima dei candidati,
   cerca_w3.py, SIMILI_W3.md) — avviata 21/12
2. [x] Proposte consegnate; l'utente: «Procedi con tutto. Migliora, hai carta bianca» (21/12)
   Decisioni di default (autonomia A): copia SOLO sulla carta, capitale 10.000 $, solo crypto principali, tetto 1x;
   avvisi Telegram sui movimenti grandi dei wallet seguiti ATTIVI (punto 9 richiesto con «tutto»), spegnibili con RADAR_SEGUITI_AVVISI=0.
   - [x] A1 metriche (suite 1773 OK; Modified Dietz per i flussi; scenario = percorso peggiore fra se_scende/se_sale) (radar/seguiti_metriche.py + seguiti.py: rendimento, dal_seguito, qualità, scenario ordini, w32, confronto.json)
   - [x] A2 copia sulla carta + avvisi orari + daily.yml (79 test; non committato). Incongruenza: con i default la copia prende ~23% dell'esposizione di Wallet 3 (solo BTC) → scarto ridefinito sulle monete copiabili + criterio informativo «copertura» (in corso). Fatto: radar/dashboard.py pubblica confronto.json e copia_carta.json (test tests/test_seguiti_pubblica.py, rosso prima/verde dopo)
   - [x] A2-bis (richiesta 21/12 «movimenti del wallet 3 in tempo semi reale con alert telegram»): modalità veloce
     `seguiti_avvisi veloce` ogni ~60–90 s nel ciclo di liqsnap.yml; soglie: posizione nuova/chiusa/girata ≥ 20k$, aggiunta/riduzione
     ≥ 10% e ≥ 50k$, ordini nuovi/cancellati ≥ 250k$; un messaggio ogni ≥ 3 min; stato data/seguiti/avvisi_veloci.json
   - [ ] B interfaccia (seguiti.js/css: punti 1–8) + marcatori sul grafico (punto 7), dopo A1/A2 e dopo l'agente Scanner
     Richiesta 21/12 (screenshot di un terminale Hyperliquid): «in formato tabella è più capibile, ancora più chiaro: operazioni
     attuali, operazioni future, e altro». Struttura decisa per il dettaglio di un wallet:
     testata (valore conto, rendimento vero, calo max, da quando lo seguiamo, leva, W3.2 stesso/opposto lato) e schede-tabella:
     Posizioni (moneta, lato, leva e margine, dimensione, valore, ingresso, prezzo, PnL $ e %, liquidazione, da quanto, aggiunte) ·
     Ordini = operazioni future (raggruppati per moneta e lato in scale: da–a, totale $, effetto «se eseguiti»; espandibili riga per riga) ·
     Operazioni chiuse (moneta, lato, ingresso, uscita, nozionale, durata, funding, PnL netto) · Esecuzioni (ora, moneta, azione,
     dimensione, posizione prima, prezzo, valore, PnL) · Movimenti di capitale (depositi/prelievi) · Rendimento (grafico, mesi,
     qualità) · Copia sulla carta. Tabelle ordinabili, numeri allineati a destra, verde/rosso coerenti, intestazione fissa; a 400 px
     le tabelle diventano righe-scheda o scorrono in un contenitore. Ispirazione solo per la struttura: nessun marchio o grafica altrui.
   - [ ] verifica, deploy, controllo sul sito
3. [ ] Revisione dei risultati della ricerca, commit, risposta all'utente

## Note
- Scheda copytrading di Wallet 3 ancora in attesa di risposte e «procedi» (stato/STATO-wallet3.md).

## In attesa (21/12 sera)
- Agente Scanner (dashboard_template.html) → poi rebrand RadarSignal → poi interfaccia seguiti a tabelle + grafico.
- Ricerca simili W3 (research/wallet_seguiti/simili_w3/).
- Proposta all'utente: sezione «Eventi sulle azioni seguite» (indici, lockup, trimestrali; avviso sera prima?) — attende risposta.
- File non committati da A1/A2: radar/seguiti.py, seguiti_metriche.py, copia_carta.py, seguiti_avvisi.py, test_*, daily.yml, liqsnap.yml, dashboard.py.
