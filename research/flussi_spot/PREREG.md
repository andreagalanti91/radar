# PREREG · Flussi spot e strategia per lo Scanner · 22/12/2026

**Richiesta:** «Lo scanner deve seguire anche flussi e deflussi. Creiamo strategia dietro» (dopo il tweet su NEAR: grandi vendite spot → crollo).
**Domanda:** gli acquisti e le vendite a mercato sullo spot dicono quali monete faranno meglio o peggio, e migliorano i segnali dello Scanner?

## Già visto (dichiarato)
- 22/12, esplorativo, 200 monete di oggi, 27/05–22/12/2026, orario: nessuna informazione utile fra 1 e 168 ore. Si sovrappone agli ultimi 6 mesi di prova.
- Lezione 156: il flusso dei **perp** fra monete ha informazione (lorda ~16 punti in media sui 7 giorni) ma netto non dimostrato. Qui si prova lo **spot**.
- Lezione 137 e forza_giornaliera: su BTC il flusso spot non anticipava. I prezzi delle alt 2020–26 sono già stati usati molte volte.

## Dati
Spot Binance giornaliero (data-api pubblica): 479 monete con spot e perp, 111 non più scambiate; 454 perp senza spot escluse. Prezzi, funding, universo, costi, motore:
`research/premi/` (pr_ls.py importato senza modifiche; verificato al centesimo da una revisione). Fine 30/11/2026. Impronta in MANIFEST.txt.

## Regole (nessun parametro nuovo: definizione del flusso di W3.2, 14 giorni, z a 180, media di 3 giorni, dati fino a due giorni prima dell'esecuzione)
- **F1** long il quinto di monete con flusso **spot** più alto, short il più basso; neutrale in dollari, quantità ferme 7 giorni.
- **F2** come F1 con flusso spot **meno** flusso perp: la tesi del tweet (lo spot vende davvero, i derivati no).
- **F3** Scanner: operazioni di W3.2 sulle 94 alt; flusso spot **concorde** col verso (long con flusso > 0, short con flusso < 0) contro **discorde**.
F1 e F2 si misurano come **media dei 7 portafogli sfalsati, uno per giorno della settimana** (lezione 156): il giorno unico non decide nulla.

## Test (Holm m = 3, una coda)
F1, F2: alfa lorda settimanale contro mercato delle alt e BTC, blocchi di 8 settimane, 07/2020–11/2026. F3: differenza media del risultato per operazione, concordi meno
discordi, errore standard a grappoli per mese d'ingresso. **Potenza:** F1/F2 errore atteso ~7 punti → minimo visibile ~17 punti lordi l'anno (22 con Holm). F3 errore
atteso ~1,2 punti per operazione → minimo ~3. Effetti più piccoli resteranno «non dimostrati», non «assenti».

## Verdetti
**Informazione (F1, F2):** Holm; alfa > 0 nel 2020–23 e nel 2024–26; > 0 senza l'anno migliore; oltre flusso perp e momentum a 14 e 30 giorni con t ≥ 1,65.
**Strategia (F1, F2):** informazione, e in più: netto meno liquidità con p ≤ 0,05 e > 0 nel 2024–26 e senza l'anno migliore; > 0 con costi doppi; almeno 6 giorni su 7 positivi.
**F3 filtro valido:** Holm; differenza > 0 in entrambi i periodi e per long e short; risultato medio dei concordi > 0 nel 2024–26.
Tutto = **passa**; F1/F2 con sola informazione = **contesto**; altrimenti **non dimostrata**. Segno opposto: si riporta, non si ribalta la regola.

## Cosa va nello Scanner (deciso ora)
- F3 passa → il flusso diventa un filtro **proposto**, sulla carta, con il consenso dell'utente. F1/F2 passa → proposta di registro sulla carta.
- Nessuna passa → lo Scanner mostra comunque flussi e deflussi (l'utente lo ha chiesto) come contesto, con scritto che non sono un segnale. Nessun esito cambia W3.2.
**Attesa:** F1 e F2 non dimostrate; F3 non dimostrata. Probabilità che una passi: ~10%.
