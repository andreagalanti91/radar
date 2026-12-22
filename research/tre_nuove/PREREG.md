# Tre strategie nuove: rotazione BTC-oro, vendita di opzioni, short prima degli sblocchi · regole fissate prima dei risultati (22/12/2026)

Richiesta dell'utente: «Studia e apprendi nuove strategie, attingi online». Risposte: le tre strade qui sotto; obiettivo **guadagnare di più** di
W3.2; al massimo 50 operazioni l'anno; calo massimo 30%. Fonti: Quantpedia (dual momentum GLD/BTC, dal 2019, senza costi), Keyrock (16.000
sblocchi, cali da −30 giorni, stabilizzazione a +14), Anchorage (call vendute 20 delta, 30 giorni, filtro volatilità), B. Vine (premio di varianza ≈0 dal 2024).
Prima di questo file ho visto soltanto conteggi (sblocchi per soglia e anno) e la corrispondenza dei simboli; nessun rendimento.

## Varianti (12, Holm m = 12)
**A · Rotazione BTC-oro.** Segnale alla chiusura del mercoledì, esecuzione alla chiusura del giovedì; liquidità a 0%; costi 0,10% BTC e 0,05% GLD per lato.
- A1: 8 settimane; tutto su chi è salito di più, se è sopra zero, altrimenti liquidità.
- A2: media di tre quote con 4, 8 e 12 settimane.
- A3: A2 con tetto di volatilità 40% annuo (12 settimane).
- A4: W3.2 com'è; la parte ferma del conto sta in oro quando l'oro è sopra il prezzo di 12 settimane prima.

**B · Opzioni BTC vendute con perdita massima fissata.** Lunedì 12:00 UTC, scadenza di venerdì più vicina a 30 giorni (20–50), una posizione per volta, tenuta
a scadenza. Venduta a delta 0,20, comprata 10% del prezzo più lontano. Perdita massima = 10% del conto. Costi: 5% del premio per gamba, 0,03% (tetto 12,5% del premio), esercizio 0,02%.
- B1: put e call insieme (condor), sempre.
- B2: solo dalla parte di W3.2 su BTC (long: put; short: call; fuori: niente).
- B3: B1 solo se la volatilità implicita a 30 giorni supera la sua media di 90 giorni.
- B4: B2 con lo stesso filtro.

**C · Short prima degli sblocchi.** Sblocco in blocco ≥5% dei token già sbloccati (escluse categorie non circolanti e bruciate), moneta con perpetuo Binance e volume medio di 30
giorni ≥10 M$ all'ingresso. 4 posti da 25% del conto, senza leva, prima gli sblocchi più grandi. Stop +30% dall'ingresso. Funding vero, 0,15% per lato (BTC 0,07%).
- C1: dall'apertura di −30 giorni all'apertura del giorno di sblocco.
- C2: C1 coperta con lo stesso importo di BTC long.
- C3: da −14 a +14 giorni, coperta come C2.
- C4: C1 solo se BTC è sotto la sua EMA a 50 giorni.

## Periodo, confronto, conto insieme
Giudizio 01/01/2021 → 30/11/2026 (B → 23/11/2026), 10.000 $. A anche 2012–2018, mai usato dalla fonte. W3.2 = conto 50/50 BTC/ETH. Conto insieme: A1–A3 = 70% W3.2 e 30%
strategia, riallineati ogni 1° gennaio; A4 è già il conto insieme; B e C = W3.2 intera più metà dei rendimenti giornalieri della strategia (margine).

## Criteri (servono tutti; uno solo mancato = ipotesi, più di uno = no)
1. Da sola: guadagna e calo entro −30%. 2. Guadagna sia nel 2021–23 sia nel 2024–26. 3. Guadagna senza le 2 operazioni migliori.
4. Contro il caso, p corretto (Holm) < 0,05: A = 1.000 spostamenti circolari delle quote; B1/B3 = ricampionamento delle operazioni (media ≤ 0); B2/B4 = lato estratto a sorte;
C = stesse date, monete a caso con volume sufficiente e nessuno sblocco grande nella finestra (500 estrazioni).
5. Conto insieme: CAGR sopra W3.2, calo entro −30%, rapporto CAGR/calo non peggiore. 6. Al massimo 50 operazioni l'anno.
7. Almeno metà dei vicini passa 1 e 5. Vicini: A1 6 e 12 settimane; A2/A3 (3,6,10) e (6,10,14); A4 8 e 16; B delta 0,15 e 0,25, distanza 5% e 15%; C soglia 3% e 8%, ingresso 7 giorni prima o dopo.

## Limiti già noti
Calendari degli sblocchi visti oggi (possono essere stati corretti dopo); prezzi delle opzioni ricostruiti da una superficie di scambi veri; GLD non si scambia nel fine settimana.
