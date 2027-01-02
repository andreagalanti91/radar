# Esame di W3.2 · che cosa si può dire · 02/01/2027
Esecuzione unica con regole fissate prima (`PREREG.md`, commit e0dcd9d1). Tabelle in `risultati.txt`. Controllo indipendente con codice
separato in `controllo/`: conti riprodotti, nessuna informazione futura, tre letture automatiche troppo ottimiste, corrette qui sotto.
**Dove questo testo e `risultati.txt` non coincidono, vale questo testo.** Dati fino al 24/11/2026, capitale base 10.000 $.

## In breve
Il vantaggio di W3.2 nello storico è reale nei numeri e fragile come prova. È più credibile su BTC che su ETH. Il rendimento da aspettarsi è
circa la metà di quello storico.

| Domanda | Risposta | Numeri |
|---|---|---|
| È solo fortuna fra tante prove? (BTC) | **Non si può escludere** | passa la prova del massimo di misura (p 0,0053; 1–2% con stima più prudente; con il prezzo di stop vero p 0,021 e Holm 0,064, non passerebbe); Sharpe corretto per 1.784 prove 0,86, sotto 0,95 |
| E su ETH? | **Non dimostrato** | p 0,176; senza le 3 operazioni migliori 2,2% l'anno |
| Batte compra e tieni e la media a 40 settimane a pari calo? | **Nello storico sì; dopo la correzione non è dimostrato** | +32,3 e +29,4 punti l'anno; corretti +20,4 e +16,7 con intervalli che comprendono lo zero (−8,0/+45,6 e −5,4/+40,0) |
| Il flusso dei futures serve? | **Su BTC+ETH ha aiutato, soprattutto all'uscita; altrove no** | contro l'assenza di flusso: ingresso p 0,17, uscita p 0,024 non corretto; sulle 94 alt il portafoglio con filtro fa 18.025 $, senza 24.617 $ |
| La domenica è fortuna? | **In parte** | BTC+ETH 36,5% l'anno contro 27,6% dividendo su 7 giorni; domenica prima su 7 su entrambi |
| Quanto si scivola oltre lo stop? | **Di solito poco, con eccezioni del 4–5%** | 2 stop veri su 9 oltre il 3,83% nei 5 minuti peggiori (5,05% e 4,06%) |

## Attesa per il conto BTC+ETH
| | Regola fissata prima | Più prudente (tolta anche la domenica o il 2021) |
|---|---|---|
| Rendimento annuo mediano a 3 anni | 25,3% (10°–90°: 4,7–53,5%) | 14–21% |
| Probabilità di perdita a 3 anni | 5% | 8–15% |
| Calo massimo mediano / un caso su dieci | −26% / −37% | −38% al 10° percentile |

A 1 anno da 60.000 $ (scenario CENTRALE): mediana 73.300 $, 10°–90° 54.600–109.400 $, perdita 20,5%; calo oltre il 15% 71%, oltre il 20% 38%,
oltre il 25% 13%, oltre il 30% 4%. Imposte ed errori di esecuzione esclusi.

## Errori dello studio
- In «Q2 flusso rimescolato» la colonna «senza» di BTC+ETH include i primi 10 giorni di BTC: 47.350 al posto di 43.173 $, 32.642 al posto di 29.480 $.
  Non cambia alcun esito.
- Il pannello delle regole usa la chiusura anche nei giorni di stop, non il prezzo dello stop: è la ragione principale della fragilità di D1.
- La correzione CENTRALE non toglie la fortuna della domenica (tutte le regole della famiglia decidono di domenica).
- Le candele a 1 minuto entrano anche nel calo atteso (−1,4 punti), non solo in Q5.

## Conseguenze
Nessuna modifica a W3.2. Le prove decisive possono venire solo da dati nuovi: il fuori campione comincia il 22/11/2026.
