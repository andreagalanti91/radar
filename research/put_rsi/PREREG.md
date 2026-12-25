# «3-rule system, 95% win rate»: put BTC vendute con RSI < 50 (25/12/2026)
Fonte: post su X mostrato dall'utente. RSI per entrare, medie mobili per la tendenza; 1) vendere put solo nei giorni rossi con RSI < 50; 2) obiettivo 5% in 30 giorni; 3) chiudere al 50% del guadagno (5-7 giorni). Il post non dice: durata dell'RSI, quale media, quale sottostante, che cosa fare se va male. Regole fissate PRIMA dei risultati.

**Dati**: opzioni BTC Deribit, volatilità implicita giornaliera ricavata da scambi veri (research/opzioni_studio, più 23/11-24/12/2026 scaricati ora); prezzi Binance spot. 01/01/2018 - 24/12/2026.
**Segnale**: candela giornaliera (UTC) chiusa rossa (chiusura < apertura) e RSI 14 di Wilder < 50. Ingresso lo stesso giorno della chiusura alle 12:00 UTC (prima ora con volatilità disponibile).
**Put venduta**: scadenza il venerdì più vicino a 30 giorni (fra 20 e 50); prezzo d'esercizio non sopra il prezzo di BTC, quello col premio più vicino al 5% del prezzo d'esercizio.
**Uscita**: controllo ogni giorno alle 12:00; si ricompra quando costa metà del premio incassato o meno; altrimenti scadenza (08:00 UTC). Nessuno stop: il post non lo prevede.
**Conto**: 60.000 $, una posizione per volta, garantita per intero dal contante (senza leva), interesse composto. Costi: 5% del premio per lato, 0,03% di BTC a gamba (massimo 12,5% del premio), 0,02% all'esercizio. Valore del conto aggiornato ogni giorno al costo di riacquisto.

**Quattro prove (Holm, m = 4)**
- P: le tre regole come scritte.
- T: P, solo con chiusura sopra la media a 200 giorni (il post usa le medie per la tendenza).
- S: P con put comprata il 10% di BTC più in basso (perdita massima fissata, vicino al limite di calo dell'utente).
- L: stesso segnale senza opzioni: BTC comprato alle 12:00, presa a +5%, altrimenti uscita dopo 30 giorni; costi 0,1% per lato.
**Confronto col caso**: 2.000 conti che entrano in giorni qualsiasi con la stessa frequenza (per T solo giorni sopra la media). p = quota di conti a caso con risultato finale pari o migliore.
**Valida** se: p di Holm < 0,05; in utile in 2018-20, 2021-23 e 2024-26; calo massimo entro il 10%, eventualmente riducendo la quota del conto, con almeno il 5% l'anno.
**Solo descrittive**: premio 3% e 7%; tenuta a scadenza; stop quando la put costa il doppio o il triplo del premio; uscita dopo 7 giorni; sempre (senza segnale); giorni verdi con RSI ≥ 50; RSI < 30; costi zero.
**Dichiarazione del post da controllare**: 95% di operazioni vinte, chiusura in 5-7 giorni.
