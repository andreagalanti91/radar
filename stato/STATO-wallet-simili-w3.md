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
   - [ ] A1 metriche (radar/seguiti_metriche.py + seguiti.py: rendimento, dal_seguito, qualità, scenario ordini, w32, confronto.json)
   - [ ] A2 copia sulla carta (radar/copia_carta.py) + avvisi (radar/seguiti_avvisi.py) + daily.yml
   - [ ] A2-bis (richiesta 21/12 «movimenti del wallet 3 in tempo semi reale con alert telegram»): modalità veloce
     `seguiti_avvisi veloce` ogni ~60–90 s nel ciclo di liqsnap.yml; soglie: posizione nuova/chiusa/girata ≥ 20k$, aggiunta/riduzione
     ≥ 10% e ≥ 50k$, ordini nuovi/cancellati ≥ 250k$; un messaggio ogni ≥ 3 min; stato data/seguiti/avvisi_veloci.json
   - [ ] B interfaccia (seguiti.js/css: punti 1–8) + marcatori sul grafico (punto 7), dopo A1/A2
   - [ ] verifica, deploy, controllo sul sito
3. [ ] Revisione dei risultati della ricerca, commit, risposta all'utente

## Note
- Scheda copytrading di Wallet 3 ancora in attesa di risposte e «procedi» (stato/STATO-wallet3.md).
