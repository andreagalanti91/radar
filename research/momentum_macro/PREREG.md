# PREREG · Momentum macro: la direzione dei dati economici anticipa i mercati? · 02/01/2027
Scritto e committato prima di calcolare. Richiesta: «Studia momentum di mercato in base ai valori macro economici» → «Procedi in autonomia».
Decisioni solo su BTC; S&P 500 e oro servono da controllo, perché BTC ha vissuto 2–3 cicli. W3.2 non si tocca.
**Già noto:** livelli macro inutili per BTC a 7–30 giorni (lezioni 96, 113), filtri macro su W3 dannosi o inerti. Nuovo qui: direzione invece del livello, 3–12 mesi, storia lunga, credito, lavoro, moneta.
Attesa a priori: effetto debole sull'S&P 500, niente di dimostrabile su BTC, nessun miglioramento di W3.2.

## Indice (fissato, pesi uguali)
A ogni fine mese, solo con ciò che era pubblico quel giorno. Ogni voce vale +1 se migliora, −1 se peggiora, 0 se invariata; **punteggio = media delle voci disponibili** (almeno 4), fra −1 e +1.
| Voce | Serie FRED | Migliora se |
|---|---|---|
| Liquidità netta | WALCL − WTREGEN − RRPONTSYD | sale in 13 settimane |
| Moneta | M2SL | la crescita annua è più alta di 3 mesi prima |
| Inflazione | CPIAUCNS (non rivista) | la variazione annua è più bassa di 3 mesi prima |
| Lavoro: richieste di sussidio | ICNSA | media 4 settimane, variazione annua più bassa di 13 settimane prima |
| Lavoro: disoccupazione | UNRATE | media 3 mesi non più alta di 3 mesi prima |
| Produzione | INDPRO | sale in 3 mesi |
| Credito | BAA10Y | lo spread scende in 13 settimane |
| Tassi | DGS2 | scende in 13 settimane |
| Dollaro | DTWEXBGS | scende in 13 settimane |

Ritardi: serie giornaliere +1 giorno, settimanali +8, mensili secondo la pubblicazione vera. Per M2SL, INDPRO e UNRATE valori dell'epoca da ALFRED (se l'archivio non arriva abbastanza indietro: valori attuali con
ritardo, segnati come tali, e prova ripetuta senza quelle voci). Petrolio, VIX e prezzi azionari esclusi: sono già mercato. NFCI e spread high yield esclusi (rivista ogni settimana; storia di soli 3 anni).

## Prove che decidono: 14, Holm, α 0,05, una coda
- **M1–M9**: S&P 500 (dal 1986), oro (dal 1986), BTC (dal 2014 o primo dato disponibile) × 3, 6, 12 mesi. Statistica: pendenza del rendimento futuro in eccesso sul punteggio. p da spostamento circolare del punteggio (spostamenti
  di almeno 12 mesi), 5.000 o tutti quelli possibili.
- **M10–M11**: a 6 mesi il punteggio aggiunge qualcosa alla tendenza del prezzo (sopra/sotto la media a 10 mesi)? Coefficiente parziale, S&P 500 e BTC.
- **M12–M14**: W3.2 su BTC dal 2018. M12 metà posizione se il punteggio è contrario al verso (> 0 per uno short, < 0 per un long) · M13 nessun ingresso se contrario · M14 nessun ingresso solo se fortemente
  contrario (oltre 0,5). Statistica: CAGR a pari calo massimo contro W3.2, bootstrap appaiato a blocchi di 91 giorni, 4.000 estrazioni, seme 20270102.

**Accettabile per BTC/W3.2** solo se: passa Holm · stesso segno nelle due metà del campione · 2026 non peggiore di W3.2 per più di 2 punti · resta positivo togliendo una voce alla volta (9 prove descrittive).
Se su S&P 500 funziona e su BTC no: contesto, non segnale. Se niente passa: strada chiusa.

## Descrittivo
Rendimenti medi e mediani per fascia di punteggio (≤ −0,33; in mezzo; ≥ 0,33) con numero di episodi indipendenti; strategia «investito se punteggio > 0» contro tendenza e compra-e-tieni con CAGR e calo;
momentum del punteggio (variazione a 3 mesi); singole voci, senza scegliere le migliori. Conto da 60.000 $: operazioni, % in utile, finale e calo per anno, **2026 compreso**.
**Fotografia di oggi:** valore, data, direzione di ogni voce, punteggio attuale e degli ultimi 12 mesi, che cosa era successo in media in quella fascia (e quanto poco è affidabile).
