# STATO · Pulizia UX/UI in stile KokonutUI (anteprime, niente online senza consenso) · 03/12/2026
Stato: IN CORSO

Richiesta: tool più pulito e schematico da mostrare ad amici; informazioni tecniche solo nei "Dettagli" (popup), snelle; stile
ispirato a KokonutUI (solo linguaggio visivo/componenti ricreati in HTML/CSS, niente React); solo italiano. NIENTE DEPLOY finché
l'utente non approva le anteprime: il branch di lavoro contiene le modifiche, quindi nessun deploy da questo branch fino all'ok.

## Richieste per pagina
- Oggi (dashboard d'insieme): "Come vanno le posizioni" ok · "Quando escono" + "Cosa dice la pre-analisi" UNITE in una scheda
  (uscite e pre-analisi), senza informazioni superflue · "Dove può andare BTC in 30 giorni" schematico, approfondimento in popup ·
  "Il mercato è con noi?" semafori ancora più schematici, al tap indicazione precisa, meno testo, più grafici.
- Posizioni: più chiara e semplice.
- Scanner: troppo caotico → solo il necessario.
- Opzioni: revisione UX/UI.
- Movimenti → "Simulatore": solo storico BTC e storico ETH con switcher.
- Grafico: filtri .seg senza sfondo né bordo sotto.
- Wallet: togliere email e tasto Esci (restano nel Profilo).
- Notizie: invariata.

## Onde
1. Agente A: sistema di componenti + Oggi (checkout principale). In parallelo: agente C ritocchi (worktree), agente D studio Opzioni (solo documento).
2. Dopo A: agenti in worktree per Posizioni+Scanner e Opzioni; poi unione, revisione indipendente, anteprime all'utente.
