# Le liquidazioni attirano il prezzo? Seconda prova · 25/12/2026 · lezione 158

**Verdetto: no, non in modo utilizzabile.** Nessuna delle 4 prove principali passa, né su BTC né su ETH. Resta un effetto molto piccolo
nelle prime 4 ore, troppo raro per operarci. Regole scritte prima dei risultati (PREREG.md). W3.2 non cambia.

| Prova | BTC (13.138 mappe dal 12/2020) | ETH (10.949 mappe dal 12/2021) |
|---|---|---|
| P1 · livello più grande toccato entro 24 ore | 15,5% contro 14,9% (+0,6 [−0,4; +1,6]) | 19,5% contro 18,4% (+1,1 [−0,1; +2,3]) |
| P2 · toccato prima del livello opposto a pari distanza | 50,9% contro 50,2% (+0,8 [−0,2; +1,8]) | 51,2% contro 50,2% (+1,0 [−0,2; +2,1]) |
| P3 · i grandi attirano più dei piccoli | +1,0 punti [−2,9; +5,1] | +3,6 punti [−0,1; +7,4] |
| P4 · 12 ore verso il lato pesante | +0,01% [−0,05; +0,08] | +0,05% [−0,03; +0,13] |

Soglia: almeno 3 punti (P4: 0,10%, i costi), intervallo tutto sopra zero, in entrambe le monete e in entrambi i periodi.

## Cosa resta
- Entro 4 ore: BTC 3,4% contro 2,8% (+0,6 [+0,3; +0,9]), ETH 4,4% contro 3,6% (+0,9 [+0,5; +1,3]). Secondaria: su BTC dopo il 2024 si riduce a +0,15.
- Terzo dei cluster ETH più grandi in P2: 53,7% contro 50,7%. Secondaria, una fra molte: da non usare senza una nuova prova.
- Impressione a occhio: in 24 ore il prezzo tocca almeno uno dei 6 livelli mostrati il 61% delle volte (BTC) e il 68% (ETH); con i 6
  livelli di un altro giorno simile il 60% e il 68%.

## Metodo
Mappa del sito (radar/liqmap.build) ogni 4 ore; controllo = stessa distanza e lato nelle 300 situazioni più simili per volatilità e movimento
recente. Intervalli con blocchi settimanali. controllo_metodo.py (fatto dopo, dichiarato): livelli finti da −0,1 a +0,5 punti, tutti con lo zero nell'intervallo;
attrazione inserita in 5 mappe su 100 → trovata (+5/+6 punti).

## Limiti
- Mappa STIMATA: dice che questa mappa non attira il prezzo, non che le posizioni vere non lo facciano. BTC ed ETH si muovono insieme: replica non del tutto indipendente.
- Posizioni vere on-chain: prova in research/liq_onchain/PREREG.md, dal 15/01/2027 con almeno 60 giorni (oggi 44). Non guardate.

File: PREREG.md · studio.py → risultati.txt · controllo_metodo.py → controllo_metodo.txt
