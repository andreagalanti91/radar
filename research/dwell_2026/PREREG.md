# Ricerca ampia sui livelli Dwell, prova sul 2026 (01/01/2027, scritta prima dei risultati)
Richiesta: «Cerca strategia funzionante. Analizza backtest 2026 con le dwell level».
Il 2026 è già stato guardato in studi passati (lezioni 187, 194): per questo la scelta usa solo il 2018-25 e la conferma chiede anche altre monete e livelli a caso.
Dati: Binance spot al minuto; BTC fino al 31/12/2026, altre 11 monete fino al 24/12/2026. Costi 0,02% a limite, 0,07% a mercato e sullo stop, 0,03% al giorno sui long. 60.000 $, rischio 0,5%, una posizione alla volta.

**Ingressi (3 famiglie)**
- *rimbalzo*: ordine al livello, contro l'arrivo (da sotto short, da sopra long), come Infraday;
- *rottura*: prima ora (1ª-12ª dopo il tocco) chiusa oltre il livello dello 0,3-1,5%: si segue, a mercato;
- *ritorno*: dopo quella rottura il prezzo torna al livello entro 48 ore: ordine al livello nel verso della rottura.

**Filtri**: corsa di 24 ore verso il livello ≥ 0/2/3/4%; volume dell'ultima ora chiusa contro la stessa ora dei 7 giorni prima: qualsiasi/sotto/sopra; media 200 giorni: qualsiasi/a favore/contro; livelli del giorno o anche in memoria.
**Uscite**: stop 1/1,5/2,5%; obiettivo livello dopo/2%/4%; durata 1 o 10 giorni; stop in pari a +1,5% sì/no.
3 × 72 × 36 = 7.776 combinazioni.

**Scelta (solo 2018-25)**: 10-60 operazioni l'anno, calo ≤10%, almeno 6 anni su 8 in utile, in utile sia 2018-21 sia 2022-25; la migliore per t settimanale in ogni famiglia: al massimo 3 finaliste.
**Prova**: «funzionante» solo se (1) BTC 2026 in utile e meglio di Infraday 2026; (2) 11 altre monete 2018-26 con media R > 0 e t > 1,645; (3) su BTC 2018-25 meglio del 95% di 60 serie di livelli a caso (Holm sulle finaliste).
**In più**: scelta rifatta ogni anno sul solo passato (2022-26); quota delle 7.776 in utile nel 2026; le 10 migliori del 2026 col senno di poi e come andavano nel 2018-25; correlazione fra i due periodi.
Nessuna modifica a sito, avvisi, livelli, W3.2 senza il sì dell'utente.

## Aggiunta: controlli sulla «rottura» (01/01/2027, dopo la prova, prima di questi controlli)
Esito della prova: 0/3 passano tutte le condizioni. La rottura (corsa ≥2%, volume sopra il solito, livelli del giorno, stop 2,5%, obiettivo livello dopo) supera la 1 e la 3, non la 2 (altre monete). L'utente opera solo su BTC: controlli a posteriori, che non cambiano il giudizio ma dicono se vale una prova dal vivo.
1. Varianti vicine (un solo parametro cambiato): quante in utile nel 2018-25, nel 2025-26 e nel 2026.
2. Ingresso 5, 15 e 60 minuti dopo; costi doppi; long e short separati.
3. Ricerca intera della famiglia rifatta su 24 serie di livelli a caso: quanto vale la migliore lì (t 2018-25) e come va nel 2025-26.
4. Insieme a Infraday in un conto solo (una posizione per regola, rischio 0,5% ciascuna) e correlazione mensile.
Si propone la prova su carta solo se: ≥70% delle vicine in utile nei due periodi, in utile con 15 minuti di ritardo e costi doppi, t vera sopra almeno il 90% delle migliori a caso.

## Aggiunta 2: strategia unica solo BTC (01/01/2027, dopo i controlli, prima di questi risultati)
L'utente: «Creiamo e backtestiamo solo su BTC»: le altre monete escono dal giudizio. I pezzi sono già stati visti da soli anche sul 2026; insieme, in un conto, no.
**Regola principale («Dwell BTC»)**, una posizione alla volta:
1. *Rimbalzo*: la regola Infraday com'è sul sito (528 operazioni riprodotte).
2. *Rottura*: la regola scelta sul 2018-25 (ora chiusa oltre il livello dello 0,3-1,5%, volume sopra il solito, corsa ≥2%, stop 2,5%, obiettivo livello dopo).
3. *Gira*: se scatta la rottura con un rimbalzo aperto nel verso opposto, lo si chiude a mercato e si apre la rottura. Negli altri casi chi è già aperto resta.
Confronti: due conti separati (nessun giro, possono stare aperte insieme, rischio 0,5% ciascuna); una posizione senza giro; Infraday da solo; rottura da sola.
Conto al minuto (valore a ogni minuto), 60.000 $, rischio 0,5%, posizione mai oltre il capitale.
**Supera la prova** solo se: (a) in utile e meglio di Infraday nel 2026 e nel 2025-26; (b) calo ≤10%; (c) 2018-25 meglio del 95% di 60 serie di livelli a caso; (d) 2018-25 e 2025-26 in utile con rottura ritardata di 15 minuti e costi doppi; (e) rottura scelta ogni anno sul solo passato: somma 2022-26 > 0.
