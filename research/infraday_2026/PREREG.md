# Infraday nel 2026: funziona? Che cosa si può correggere (29/12/2026, scritto prima dei risultati della parte B)
Richiesta: «Apprendi e modifica strategia infraday. Backtesta dati dei setup del 2026. Report con tutte le operazioni con totale performance in %. Voglio capire se la strategia funziona».

**Parte A (descrittiva)**: tutti i tocchi BTC dal 01/01/2026 al 28/12/2026 con le regole del pannello (ingresso 0,1% prima del livello, stop 1,5% oltre, obiettivo 0,1% prima del livello dopo se 0,8-6%, altrimenti 2%, massimo 10 giorni, costi compresi), per grado, verso e mese. Fino al 23/12 archivio dello studio, poi motore del sito (radar/predittore.py), già risultato identico. Totali: somma delle percentuali sul prezzo, conto a tutto capitale senza leva, conto da 60.000 $ a rischio 0,5% e 1%. Già visto prima di scrivere: forti 26 operazioni, 50%, somma 0,0%; medi −0,5%; deboli −50,7%.

**Parte B: si impara dal 2018-2025, si prova sul 2026.** Solo tocchi forti. Sei modifiche:
1. corsa vera: oltre al 3%, corsa di 24 ore ≥1 volta la volatilità giornaliera a 30 giorni;
2. mercato mosso: solo se la volatilità a 30 giorni è almeno la mediana dell'ultimo anno;
3. stop su misura: metà della volatilità giornaliera, fra 0,8% e 3%, stesso obiettivo;
4. freno agli errori: niente operazioni quando la media degli ultimi 20 tocchi forti chiusi della moneta è negativa (si continuano a seguire);
5. niente ingressi sabato e domenica (UTC);
6. autotaratura: ogni mese il piano con la media più alta negli ultimi 3 anni (operazioni chiuse, almeno 30) fra 48: stop 1 / 1,5 / 2% / su misura, obiettivo livello dopo / 1,5% / 3%, corsa 3 / 4%, due versi / solo long.
Le modifiche 1 e 3 erano già state provate da sole con l'obiettivo vecchio (lezione 179) e il 2023-26 era già stato visto: contano meno. Il 2026 di BTC è noto nel totale della base, non per modifica.
**Scelta**: media per operazione (volte il rischio) 2018-25 sopra la base sia su BTC sia sulle sei monete seguite insieme. Finaliste: al massimo le tre con il guadagno medio più alto sulle sei monete; se sono due o più, anche la loro unione (solo filtri 1, 2, 4, 5 e stop 3).
**Prova sul 2026** (12 monete: sei seguite più ADA DOGE LINK BCH TRX AVAX, tocchi forti presi uno per uno): promossa se media delle 12 monete sopra zero **e** meglio della base con p ≤0,05 (Holm sulle finaliste, t per settimana; per i filtri presi contro scartati) **e** BTC 2026 in utile e sopra la base.
Se nessuna passa, la strategia non si cambia e si dice. Nessuna modifica va sul sito senza il sì dell'utente.
