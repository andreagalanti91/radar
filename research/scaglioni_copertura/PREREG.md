# PREREG · Entrate e uscite scaglionate, DCA, copertura su W3.2 · 02/01/2027
Scritto e committato prima di calcolare. Richieste dell'utente: «Studia dca ed hedging. Entrate scaglionate e uscite scaglionate» → «Procedi in autonomia».
Solo BTC. W3.2 non si tocca: qualunque esito si presenta con i numeri. Lista CHIUSA: nessuna variante aggiunta dopo gli esiti, nessuna combinazione.
**Già noto a chi scrive:** su W3.1 DCA e scaglioni peggiorano (lezioni 53, 73, 105), piramidazione respinta; gli stop fissi stretti peggiorano.
Attesa a priori: E e U perdono rendimento; qualcuna riduce il calo, ma non più di W3.2 con meno capitale; le put costano più di quanto proteggono.

## Dati e conto
Frame BTC lungo (2018) e BTC del tool (2021) costruiti come in `research/revisione_dic22/revisione.py`, fino all'ultimo giorno chiuso. Riproduzione esatta di
`radar.weekly.simulate` prima di tutto. Conto 60.000 $, costo 0,1% per eseguito su ogni scaglione, prezzi di chiusura e limiti/stop sugli estremi del giorno; se
nello stesso giorno sono possibili stop e presa di profitto vale lo stop. Funding vero (Binance) su ogni posizione perp della copertura; W3.2 come nel modello.
R = distanza dello stop iniziale. ATR = ATR settimanale del segnale. Lo stop e il trailing sono quelli di W3.2 per tutta la posizione, calcolati dal primo ingresso.

## Varianti
**E · entrate** (la parte non ancora entrata si annulla se W3.2 esce)
- E1 tre parti uguali ai giorni 0, 2, 4 · E2 tre parti ai giorni 0, 7, 14
- E3 metà subito, metà con limite a 0,5 ATR di ritracciamento entro 14 giorni, poi si resta a metà · E4 come E3, ma al giorno 14 si entra a mercato
- E5 metà subito, metà alla prima chiusura a +0,5 ATR a favore entro 28 giorni · E6 un terzo subito, un terzo a +0,5 ATR, un terzo a +1 ATR

**U · uscite** (quello che resta segue W3.2)
- U1 un terzo a +10%, un terzo a +20% · U2 metà a +1R · U3 un terzo a +1R, un terzo a +2R · U4 un quarto a +15%, +30%, +45%
- U5 all'uscita per regola (non stop) esce metà, l'altra metà segue solo lo stop mobile · U6 uscita per regola in tre parti ai giorni 0, 2, 4

**B · copertura del conto W3.2**
- B1 con guadagno aperto ≥ 20%: perp contrario pari a metà posizione fino all'uscita · B2 opzione protettiva a 1 mese, prezzo d'esercizio al 10% dal prezzo, rinnovata per tutta
  la posizione (put sui long, call sugli short) · B3 come B2 ma solo da quando il guadagno aperto è ≥ 20%
- B4 «hedge» classico: se il prezzo va del 5% contro l'ingresso si apre una posizione contraria uguale, si chiude al ritorno sul prezzo d'ingresso

**A · copertura di BTC già posseduti** (60.000 $ in BTC spot, riferimento: tenerli)
- A1 short 100% quando W3.2 è short · A2 short 50% quando W3.2 è short · A3 short 100% quando W3.2 non è long · A4 put a 3 mesi al 20% sotto, sempre
- A5 put a 3 mesi al 10% sotto, sempre · A6 collar: put al 20% sotto comprata, call al 30% sopra venduta, 3 mesi

**P · DCA puro (descrittivo, non decide):** 60.000 $ investiti in BTC tutti subito; in 52 acquisti settimanali; in 104; metà W3.2 e metà DCA di 52 settimane. Per ogni giorno
d'avvio dal 2018: risultato a 1, 2, 3 anni, quota in perdita, calo peggiore.

**Opzioni:** Black-76, volatilità = DVOL di Deribit (dal 24/03/2021: le prove con opzioni partono da lì), aumentata di 5 punti per opzioni al 10% di distanza, 8 al 20%, 0 per le call al 30%;
commissione 0,03% del nozionale, mezzo spread 4% del premio. Sono STIME: sensibilità con aumento zero e doppio.

## Decisione
Statistica unica: **CAGR a pari calo massimo**. Il più «mosso» fra variante e riferimento viene ridotto con una quota costante (il resto in contanti) fino allo stesso calo massimo sulle
chiusure; si confrontano i CAGR. Così si risponde alla domanda vera: conviene scaglionare/coprire o basta investire meno? Campione: 2018–oggi (con opzioni: 24/03/2021–oggi).
Bootstrap appaiato a blocchi di 91 giorni, 4.000 estrazioni, seme 20270102, una coda. Holm su **22 prove** (E 6, U 6, B 4, A 6).
**Accettabile** solo se: passa Holm a 0,05 · vantaggio > 0 anche dal 2021 · 2026 non peggiore del riferimento per più di 2 punti · non dipende da una sola operazione (tolta la più
favorevole il vantaggio resta > 0). Se nessuna passa: chiuso, niente salvataggi.

## Tabelle obbligatorie
Per ogni variante e riferimento: operazioni, % in utile, finale da 60.000 $, CAGR, calo massimo, CAGR/calo dal 2018 e dal 2021; rendimento e calo per ciascun anno, **2026 compreso**, con
operazioni e % in utile del 2026; differenza operazione per operazione delle tre più favorevoli e sfavorevoli; commissioni, funding e premi pagati. Due classifiche: per rendimento, per calo.
