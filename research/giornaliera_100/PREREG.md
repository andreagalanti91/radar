# Strategia giornaliera, obiettivo 100 $ al giorno su 10.000 $ (29/12/2026, scritto prima dei risultati)
Richiesta: «Apprendimento di strategia giornaliera. Obiettivo 100$ al giorno». Capitale indicato: 10k. Alle altre domande l'utente non ha risposto: si provano entrambe le letture dell'obiettivo (media; ogni giorno e poi stop) e tre cali massimi (10, 20, 30%).
100 $ al giorno su 10.000 $ = 1% al giorno di borsa, circa 25.000 $ l'anno (252 giorni). Riferimento: W3.2 + opzioni a quota ridotta e Dwell, circa 27% l'anno con calo 9,5% (dati già visti).

**A. Regole di giornata** (nate altrove, mai provate qui), sessione 9:30-16:00 New York, posizione chiusa entro la giornata (tranne la notte), segnale su candele chiuse, ingresso all'apertura della candela dopo:
1. *Prima candela* 5, 15, 30 minuti: si segue il suo verso, stop all'estremo opposto, fino a fine sessione.
2. *Rottura dell'apertura* 5, 15, 30 minuti: ingresso alla prima chiusura fuori dal range, stop all'estremo opposto.
3. *Zona di rumore*: long (short) se a ogni mezz'ora il prezzo supera (scende sotto) apertura o chiusura di ieri ± movimento medio degli ultimi 14 giorni a quell'ora; uscita alla mezz'ora in cui rientra nella zona o ripassa il VWAP; ampiezza 1 e 1,5.
4. *Ultima mezz'ora*: 15:30-16:00 nel verso di chiusura di ieri → 10:00; e solo se concorda anche 15:00-15:30.
5. *Notte*: long dalle 16:00 alle 9:30; e solo dopo una sessione in calo.
6. *Massimo e minimo di ieri*: ingresso alla prima chiusura oltre, stop a metà del range di ieri.
7. *Gap* oltre un quarto della volatilità: verso la chiusura di ieri (stop pari al gap) e a favore del gap (stop alla chiusura di ieri).
15 varianti su tre mercati: Nasdaq (future NQ 2015 - 7/2025; 4-12/2026 contratto QQQ), BTC, ETH (10/2017 - 12/2026). Nasdaq: notte, gap e zona non usano la chiusura di ieri nella settimana del cambio contratto (8-21 di marzo, giugno, settembre, dicembre).
Costi: Nasdaq 1,22 $ a micro contratto + 1 tick per ogni eseguito; BTC/ETH 0,07% per eseguito.
**Scelta 2015-21**: per ogni famiglia e mercato la variante con t più alto dopo i costi; finaliste le prime 5 con t > 1.
**Prova 2022 in poi** (Nasdaq fino a 7/2025): passa se media netta > 0 con p ≤0,05 (t settimanale, Holm sulle finaliste) e meglio di versi a caso negli stessi momenti (500 serie, p ≤0,05). Il **2026** Nasdaq è una seconda prova separata.
**B. Apprendimento**: ogni giorno si ricalcolano i pesi delle 45 regole usando solo il passato (peso = parte positiva del t degli ultimi 3 anni meno 1, somma 1; ogni regola portata alla stessa volatilità del 1%) e si confronta con pesi uguali. Passa se in utile dal 2022 con p ≤0,05.
**C. Quanto rende 10.000 $**: finaliste, apprendimento e strategie già presenti (W3.2 + opzioni, Dwell forti) dal 2022: dollari al giorno possibili con calo 10, 20, 30%, calo e probabilità di dimezzare il conto (rimescolamento a blocchi di 20 giorni, 2.000 storie) puntando a 100 $ al giorno. Capitale fisso 10.000 $, guadagni non reinvestiti. Nota sui contratti interi del Nasdaq.
**D. «100 $ e stop»**: stessa posizione, chiusura quando la giornata tocca +100 $; confronto con la versione senza stop.
Regole non ritoccate dopo la prova. Nulla va sul sito senza sì.

## Addendum 1 (29/12/2026, prima di aver visto qualunque risultato): solo BTC, strategie già create
L'utente: «Rivedi tutte le strategie già create. Migliorale. Obiettivo 100$, SL e TP. Swing, cambi di direzione. Poco rischio.» e «Operatività solo con BTC». Quindi: Nasdaq ed ETH fuori (parti già scritte non lanciate); le 15 regole di giornata restano, solo BTC.
**Ingressi riusati, senza modifiche** (futures BTC, 0,07% per lato, 0,03% al giorno sui long): *swing 4h* (range settimanale, riconquista della metà: è il «cambio di direzione»), *swing 1h* (idem, almeno 4 conferme), *migrazione* (5 giorni, solo long), *Infraday* (tocchi forti), *W3.2* (ingressi settimanali), *simili* (ampio 2,5; solo dal 2021, quindi senza scelta: resta con le sue uscite e solo descrittiva). Già respinte altrove e non riprese: medie mobili, RSI, MACD, squeeze, liquidazioni, book, false rotture, rimbalzi.
**Miglioramento: uscita e filtro.** Stop 2, 3, 4, 6, 8, 10%; obiettivo 3, 5, 7, 10, 15%; stop in pari dopo +1 stop sì/no; durata massima 3, 7, 21 giorni (W3.2: 7, 21, 60); filtro W3.2 nessuno / non contro / solo a favore. 540 combinazioni a strategia, una posizione alla volta, stop prima dell'obiettivo nello stesso minuto.
**Scelta 2018-22**: almeno 40 operazioni (W3.2: 10); voto = media del t settimanale del guadagno in R sulla cella e sulle celle vicine per stop e obiettivo; vince il voto più alto. **Prova 2023-26**: «migliora» se media in R > 0, superiore a quella con le uscite originali, e calo del conto (a pari rischio 1%) non superiore; significativa se p ≤0,05 dopo Holm su 5.
**Insieme (10.000 $, guadagni non reinvestiti)**: per ogni strategia si tiene l'originale o la migliorata secondo il voto **2018-22** (non secondo la prova); pesi a rischio uguale; si aggiungono le finaliste di giornata BTC con t > 1 nel 2018-21 e le opzioni di W3.2 (premio contato perso all'ingresso). Si fissa il rischio perché il calo 2018-22 sia 10% (e 20, 30%) e si legge il **2023-26**: dollari al giorno, calo, giorni e mesi in utile, peggior giorno. Valori a ogni ora, posizioni aperte comprese.
**Risposta sull'obiettivo**: rischio necessario per 100 $ al giorno e probabilità di perdere metà conto (blocchi di 20 giorni, 2.000 storie di un anno); capitale necessario con calo 10%; confronto con «+100 $ e stop».
**Avvertenza**: gli ingressi swing 4h/1h e Infraday furono scelti guardando anche il 2023-26: la prova è pulita solo per uscite e filtro; il risultato vero va atteso più basso.
