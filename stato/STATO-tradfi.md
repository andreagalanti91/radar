# STATO — Scanner TradFi e notizie sulle azioni

**Stato:** IN CORSO

## Prompt originale
«Vorrei ampliare tutto il nostro algoritmo di scanner anche per il TradFI.» → scheda di avvio → «Procedi con tutto. Nella
sezione notizie inserisci questa nuova sulle azioni. Dobbiamo essere aggiornati su tutto.»

## Decisioni (autonomia: tutto A)
- Universo: TradFi su Hyperliquid (HIP-3) + indici, ETF settoriali, oro/argento/petrolio, valute; S&P 500 e Nasdaq-100 solo per lo studio.
- Fonte dati pubblica senza chiave se i termini lo consentono, altrimenti chiedere la chiave all'utente.
- Se lo studio boccia le azioni singole, lo scanner mostra solo le classi che passano.
- Avvisi Telegram dei segnali TradFi: no. Avviso «la sera prima» sugli eventi delle azioni seguite: sì («aggiornati su tutto»).

## Step
1. [ ] Fase 1 studio (radar-ricerca, research/tradfi/: dati, PREREG, codice, test sintetici) — avviata 21/12
2. [ ] Commit PREREG+codice, fase 2 una volta, revisione, lezione 153
3. [ ] Eventi e notizie sulle azioni (radar-dati: radar/eventi_azioni.py, report, avviso sera) — avviata 21/12
4. [ ] Interfaccia: Notizie (eventi azioni) + Scanner scheda TradFi (dopo lo Scanner a schede)
5. [ ] Verifica e pubblicazione — SOLO dopo la revisione con l'utente, voce per voce (richiesta del 21/12)
