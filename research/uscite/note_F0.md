# Note F0 · stop a −20% dal prezzo d'ingresso (vicini −15% / −25%) · fase 2 · 04/12/2026

Script: `run_F0.py` (solo `import regole as R`; nessuna regola o soglia oltre il PREREG). File: `ris_F0.csv` (44 righe: variante,
2 vicini, rientro N, righe senza spillo), `placebo_F0.csv`. `regole.py`, `PREREG.md` e i dati non sono stati toccati.

## Verdetto
**F0 −20% NON passa il criterio "via di mezzo"**: falliscono **b, d, e, g** e il placebo (f); passano a (solo per arrotondamento,
vedi dubbio 1), c, h. Come stop "di sicurezza" da solo non protegge: sui campioni interi il DD peggiora (BTC 2018 −40,1% contro
−37,3%; ETH −29,7% contro −27,5%; insieme −21,4% contro −20,2%) perché dopo lo stop W3.2 rientra la domenica successiva e si
ferma di nuovo (catene di 2–3 perdite). Il miglioramento in OOS (insieme +6,2% di capitale, DD +3,9 punti) viene quasi tutto da
due operazioni che nella storia continua non esistono (dubbio 2).

| Criterio | Esito | Motivo |
|---|---|---|
| a capitale ≥ 90% | passa (al limite) | BTC 2018 0,8996 (in tabella 0,900), BTC 2021 1,000, ETH 0,939, insieme 0,981 |
| b protezione | **non passa** | ΔDD −2,8 (BTC 2018), −2,2 (ETH), −1,2 (insieme); restituzione invariata o peggiore (ETH −1,7) |
| c perdita peggiore | passa | −12,5% contro −25,1% (BTC 2018), −19,0% contro −21,4% (ETH), uguale su BTC 2021 (vedi osservazione 3) |
| d IS e OOS | **non passa** | IS: BTC ΔDD −2,8, ETH ΔDD −1,6 e restituzione 83% contro 39%; OOS in regola (ma dubbio 2) |
| e vicini | **non passa** | −15%: insieme 0,934 ma ΔDD −3,6 (ETH 0,793, DD −36,5%); −25%: insieme 0,961, ΔDD −2,6 |
| f placebo | **non passa** | CAGR/DD insieme OOS 1,441 (W3.2 1,134); mediana del placebo 1,295; p 0,239 (Holm chiede ≤ 0,0036) |
| g senza l'episodio migliore | **non passa** | BTC 2018 127.349 contro 141.561 (0,8996) e DD −40,1 contro −37,3; ETH DD −29,7 contro −27,5 |
| h pari DD (lezione 101) | passa | vale solo sull'insieme OOS (l'unico con DD migliore): 55.148 contro 49.022 di W3.2 a R 0,205 |

Vicini e rientro N giudicati allo stesso modo (descrittivo): −15% e −25% falliscono a, b, d, g; rientro N fallisce b e d.

## Numeri (10.000 $ per conto; insieme = 20.000 $)
| Campione | W3.2 $ (CAGR · DD · CAGR/DD · op · WR · peggiore · rest.) | F0 −20% $ (rapporto) | CAGR | DD (Δ) | CAGR/DD | op · WR | peggiore | rest. | stop | B&H $ (DD) |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC 2018 | 242.755 (43,1% · −37,3% · 1,16 · 23 · 78% · −25,1% · 51%) | 218.383 (0,900) | 41,4% | −40,1% (−2,8) | 1,03 | 27 · 67% | −12,5% | 51% | 5 | 43.492 (−81,2%) |
| BTC 2021 | 84.820 (43,7% · −21,1% · 2,07 · 14 · 93% · −4,1% · 62%) | 84.820 (1,000) | 43,7% | −21,1% (0,0) | 2,07 | 14 · 93% | −4,1% | 62% | 0 | 20.624 (−76,6%) |
| ETH 2021 | 39.572 (26,4% · −27,5% · 0,96 · 15 · 60% · −21,4% · 73%) | 37.164 (0,939) | 25,1% | −29,7% (−2,2) | 0,84 | 16 · 56% | −19,0% | 74% | 3 | 13.355 (−79,3%) |
| Insieme 2021 | 124.392 (36,5% · −20,2% · 1,81 · 29 · 76% · −21,4% · 64%) | 121.984 (0,981) | 36,1% | −21,4% (−1,2) | 1,68 | 30 · 73% | −19,0% | 65% | 3 | 33.979 |
| BTC IS | 65.568 (45,7% · −37,3% · 1,23 · 14 · 71% · −25,1% · 33%) | 58.985 (0,900) | 42,6% | −40,1% (−2,8) | 1,06 | 18 · 56% | −12,5% | 33% | 5 | 12.025 (−81,2%) |
| ETH IS | 19.628 (40,9% · −17,8% · 2,30 · 5 · 60% · −5,5% · 39%) | 17.790 (0,906) | 34,0% | −19,4% (−1,6) | 1,75 | 6 · 50% | −6,9% | 83% | 1 | 9.508 (−79,3%) |
| BTC OOS | 33.046 (35,9% · −27,0% · 1,33 · 10 · 80% · −18,2% · 62%) | 34.643 (1,048) | 37,6% | −23,5% (+3,5) | 1,60 | 10 · 80% | −14,2% | 62% | 1 | 36.062 (−53,0%) |
| ETH OOS | 18.890 (17,7% · −27,5% · 0,64 · 11 · 64% · −21,4% · 73%) | 20.506 (1,086) | 20,2% | −25,3% (+2,2) | 0,80 | 11 · 64% | −19,0% | 73% | 2 | 14.004 (−67,6%) |
| Insieme OOS | 51.936 (27,8% · −24,5% · 1,13 · 21 · 71% · −21,4% · 65%) | 55.148 (1,062) | 29,7% | −20,6% (+3,9) | 1,44 | 21 · 71% | −19,0% | 65% | 3 | 50.066 |

Vicini e sensibilità (capitale $, rapporto con W3.2, DD):

| Riga | BTC 2018 | BTC 2021 | ETH 2021 | Insieme 2021 | BTC OOS | ETH OOS | Insieme OOS (… · CAGR/DD) |
|---|---|---|---|---|---|---|---|
| W3.2 | 242.755 (−37,3%) | 84.820 (−21,1%) | 39.572 (−27,5%) | 124.392 (−20,2%) | 33.046 (−27,0%) | 18.890 (−27,5%) | 51.936 (−24,5% · 1,13) |
| F0 −20% | 218.383 (0,900 · −40,1%) | 84.820 (1,000 · −21,1%) | 37.164 (0,939 · −29,7%) | 121.984 (0,981 · −21,4%) | 34.643 (1,048 · −23,5%) | 20.506 (1,086 · −25,3%) | 55.148 (1,062 · −20,6% · 1,44) |
| F0 −15% | 234.881 (0,968 · −41,4%) | 84.820 (1,000 · −21,1%) | 31.364 (0,793 · −36,5%) | 116.184 (0,934 · −23,8%) | 36.068 (1,091 · −21,1%) | 18.652 (0,987 · −23,4%) | 54.720 (1,054 · −20,1% · 1,47) |
| F0 −25% | 220.835 (0,910 · −42,3%) | 84.820 (1,000 · −21,1%) | 34.686 (0,877 · −32,4%) | 119.506 (0,961 · −22,8%) | 33.218 (1,005 · −26,7%) | 19.356 (1,025 · −27,5%) | 52.573 (1,012 · −23,3% · 1,21) |
| F0 −20% rientro N | 239.070 (0,985 · −29,9%) | 84.820 (1,000 · −21,1%) | 40.130 (1,014 · −25,3%) | 124.950 (1,004 · −20,2%) | 34.643 (1,048 · −23,5%) | 20.506 (1,086 · −25,3%) | 55.148 (1,062 · −20,6% · 1,44) |
| F0 −20% senza spillo 15/10/2018 | 244.082 (1,005 · −40,1%) | — | — | — | — | — | — |
| F0 −15% senza spillo | 253.945 (1,046 · −41,4%) | — | — | — | — | — | — |
| F0 −25% senza spillo | 220.835 (0,910 · −42,3%; lo spillo non lo tocca) | — | — | — | — | — | — |
| F0 −20% rientro N senza spillo | 316.933 (1,306 · −29,9%) | — | — | — | — | — | — |

BTC IS senza spillo: F0 −20% 65.927 (1,005), −15% 68.591 (1,046), −25% 59.648 (0,910), rientro N 85.604 (1,306); DD come sopra.
Pari DD (h, descrittivo anche dove il criterio non lo usa): BTC OOS 34.643 contro 31.018 (R 0,215); ETH OOS 20.506 contro 19.120
(R 0,225); rientro N su BTC 2018 239.070 contro 142.139 (R 0,175), su ETH 2021 40.130 contro 37.658 (R 0,225).
Costo di F0 come scelta di rischio (a, c, d, g): BTC 2018 −24.372 $ (−10,0%; +1.327 $ senza lo spillo), BTC 2021 0 $ (non scatta
mai), ETH 2021 −2.408 $ (−6,1%), insieme −1,9%; DD peggiore di 1,2–2,8 punti; perdita peggiore per operazione migliore.

## Operazioni che cambiano rispetto a W3.2 (F0 −20%, rientro A)
"$ del momento" = effetto sul capitale alla chiusura dell'operazione di W3.2; "fattore" = effetto moltiplicativo sul capitale finale.

| Campione | Operazione di W3.2 | Con F0 −20% | Finestra W3.2 → F0 | $ del momento | Fattore |
|---|---|---|---|---|---|
| BTC 2018 | long 08/01/2018 a 16.235, expo 0,62 → trail 16/01 a 9.654: −25,1% | stop 08/01 (stesso giorno) a 12.975: −12,5%; rientro 15/01 a 13.491, stop 16/01 a 10.782: −9,8% | −25,1% → −21,1% | +401 | 1,054 |
| BTC 2018 | short 15/10/2018 a 6.333, expo 0,59 → trail 02/04/2019 a 4.551: +16,7% | stop 15/10 (spillo Binance a 7.680) a 7.607: −12,0%; rientro 22/10 a 6.584 → 02/04/2019: +18,6% | +16,7% → +4,4% | −938 | 0,895 |
| BTC 2018 | short 16/03/2020 a 5.355, expo 0,40 → EMA 27/04 a 7.701: −17,9% | stop 20/03 a 6.432: −8,2%; rientro 23/03 a 5.810, stop 02/04 a 6.979: −8,4%; rientro 06/04 a 6.766 → 27/04: −6,8% | −17,9% → −21,6% | −440 | 0,954 |
| ETH 2021 | short 19/09/2022 a 1.333, expo 0,34 → EMA 16/01/2023 a 1.554: −5,4% | stop 29/10 a 1.601: −6,9%; rientro 14/11 a 1.220, stop 14/01/2023 a 1.466: −7,4% | −5,4% → −13,8% | −1.587 | 0,911 |
| ETH 2021 | long 03/06/2024 a 3.785, expo 0,94 → trail 05/07 a 2.928: −21,4% | stop 05/07 a 3.025: −19,0% (stesso giorno del trail di W3.2) | −21,4% → −19,0% | +817 | 1,030 |
| BTC OOS | short 02/01/2023 a 16.601, expo 0,71 → EMA 16/01 a 20.894: −18,2% (non esiste nella storia continua) | stop 13/01 a 19.941: −14,2% (massimo 20.000, livello 19.921) | −18,2% → −14,2% | +395 | 1,048 |
| ETH OOS | short 02/01/2023 a 1.199, expo 0,50 → EMA 16/01 a 1.554: −14,5% (non esiste nella storia continua) | stop 13/01 a 1.440: −9,9% | −14,5% → −9,9% | +457 | 1,054 |
| ETH OOS | long 03/06/2024 (come sopra) | stop 05/07 a 3.025: −19,0% | −21,4% → −19,0% | +451 | 1,030 |

BTC dal 2021: nessuna operazione cambia (0 stop). ETH IS: il short del 19/09/2022 è aperto a fine campione (W3.2 +3,7% nella
finestra, F0 −6,0%: −1.838 $). Rientro N: stesse uscite senza i rientri (08/01/2018 −12,5% invece di −25,1%, fattore 1,168; spillo
−12,0% invece di +16,7%, fattore 0,754; 03/2020 −8,2% invece di −17,9%, fattore 1,118; ETH 09/2022 −6,9% invece di −5,4%, 0,984).
Vicini: −15% aggiunge su ETH gli stop del 12/08/2022 (−1,9% → −10,0%) e del 10/03/2023 su un long poi chiuso a +5,1% (→ −12,1%,
−2.665 $) e una quarta perdita nel 03/2020; −25% scatta l'11/01/2018 e rende le catene più care (01/2018 −25,9%, 03/2020 −24,5%,
ETH 09/2022 −17,1%).

## Verifica a mano (ETH long, segnale 02/06/2024)
Ingresso 03/06/2024 all'apertura 3.780,92 × 1,001 = 3.784,70; livello −20% = 3.027,76. Minimo dei giorni precedenti il tocco:
3.050,34 (sopra il livello). 05/07/2024: O 3.059,70, H 3.110,00, L 2.810,00 (candela 4h delle 00:00: minimo 2.890) → eseguito a
min(apertura, livello) × 0,999 = **3.024,73**. Capitale prima 34.174 $, esposizione 0,939 → 8,4787 ETH; perdita lorda −6.444 $,
commissioni 58 $ (0,1% per lato, spot), netto **−6.501 $ = −19,02%**; capitale dopo 27.672 $ (motore: 27.672 $, −19,03%). W3.2
esce lo stesso giorno al trailing (2.931,23 → 2.928,30): −21,42%. Differenza +817 $. Ricontrollati anche i prezzi di 08/01/2018
(livello 12.988,06, minimo 12.812, eseguito 12.975,07), 15/10/2018 (7.599,60 → 7.607,20) e 20/03/2020 (6.425,96 → 6.432,39) con
le candele a 4 ore: coincidono.

## Osservazioni
1. Lo stop −20% taglia la singola perdita ma non l'episodio: con il rientro di W3.2 la perdita torna in 2–3 pezzi. Per finestra
   dell'operazione originale: migliore in 2 casi (01/2018, ETH 06/2024), peggiore in 3 (spillo 10/2018, 03/2020, ETH 09/2022).
2. Tutto il costo su BTC è lo spillo del 15/10/2018 (dipende dalla borsa): senza, F0 −20% vale 244.082 $ (1,005), ma il DD resta
   −40,1% (viene dalla catena del 03/2020: picco 26/06/2019, minimo 11/05/2020).
3. Il criterio (c) misura la perdita per operazione, non per episodio: −12,5% contro −25,1% è in parte un effetto della
   divisione in più operazioni. Per episodio il peggiore è −21,6% (03/2020) contro −25,1% su BTC e −19,0% contro −21,4% su ETH.
4. Su BTC dal 2021 (il campione del tool) lo stop non scatta mai: stesso risultato di W3.2, nessuna protezione misurabile.
   Lo stop −20% è quasi sempre più stretto dello stop iniziale di W3.2, ma la perdita allo stop iniziale è già limitata al 25%
   del capitale dall'esposizione ridotta.
5. Rientro N (sensibilità, non primario): è l'unica forma in cui lo stop protegge (BTC 2018 DD −29,9%, +7,4 punti, capitale 0,985
   e sopra W3.2 a pari DD; ETH 1,014, DD +2,2) ma non passa b (insieme 2021 ΔDD 0,0; ETH +2,2 < 3) né d (ETH IS 0,898); il
   beneficio viene da 2 episodi (01/2018, 03/2020) e lo spillo costa di più (fattore 0,754). Un'eventuale regola "stop −20% senza
   rientro" richiede una preregistrazione nuova.
6. Vicini instabili su ETH: −15% porta ETH a 31.364 $ (0,793, DD −36,5%); −25% a 34.686 $ (0,877). −20% è il migliore dei tre su
   ETH, −15% su BTC: nessuna zona stabile.
7. Placebo: livelli casuali fra −10% e −35% fanno in mediana 1,295 di CAGR/DD in OOS, sopra W3.2 (1,134): coerente con il
   dubbio 2 (quasi ogni livello ferma le due operazioni iniziali dell'OOS), non con un effetto proprio del −20%. p 0,239.

## Dubbi sul motore (segnalati, non corretti)
1. **Arrotondamento nel criterio (a)/(d)**: `tabella` arrotonda `rapporto` a 3 cifre e `giudica` confronta con 0,90. BTC 2018
   218.383 / 242.755 = 0,89960 e BTC IS 58.985 / 65.568 = 0,89960 passano come 0,900; il criterio (g), che non arrotonda, boccia lo
   stesso rapporto (127.349 < 0,9 × 141.561). Alla lettera del PREREG (a) NON vale su BTC 2018. Tocca tutte le famiglie con valori
   al limite.
2. **Operazione "fantasma" all'inizio dell'OOS**: ripartendo da flat il 01/01/2023, W3.2 apre il 02/01/2023 uno short (BTC a
   16.601, −18,2%; ETH a 1.199, −14,5%) che nella storia continua non esiste (lì lo short era aperto dal 08–09/2022 e chiude il
   16/01/2023 a +8,3% / −5,4%). Il DD OOS di W3.2 (−24,5% insieme, −27,0% BTC; picco 01/01/2023, minimo 10/03/2023) nasce da
   lì, e F0 "migliora" l'OOS fermando proprio quelle due operazioni (su BTC OOS è l'unico stop). Diagnostica fuori PREREG (fetta
   2023→ della corsa continua, ribasata): BTC identico a W3.2 (37.074 $, DD −21,1%); ETH 20.915 contro 20.180 $ (DD −25,3%
   contro −27,5%); insieme 57.989 contro 57.254 $ (1,013), **DD −20,1% per entrambe (Δ 0,0)**, CAGR/DD 1,566 contro 1,543. Con
   questa lettura F0 non darebbe protezione in OOS (d fallirebbe anche lì) e (h) sarebbe vuoto. Il difetto riguarda i campioni
   OOS, il placebo (statistica = CAGR/DD insieme OOS) e il confronto a pari DD di TUTTE le famiglie: il campione è comune e tutte
   includono F0, che agisce proprio su quelle due operazioni.
3. **Stop nel giorno d'ingresso** (08/01/2018 e 15/10/2018): il motore entra all'apertura e fa scattare lo stop sul minimo/massimo
   della stessa candela giornaliera; l'ordine è corretto, ma entrambi i tocchi sono spilli di una candela a 4 ore di Binance
   (08/01/2018: minimo 12.812, chiusura 4h 14.300, livello 12.988; 15/10/2018: 7.680). Lo spillo del 15/10 ha la sua sensibilità;
   quello dell'08/01/2018 no (margine 1,4% sotto il livello: da verificare su un'altra borsa; lo stop sarebbe comunque scattato
   l'11/01, minimo 11.400).
4. **Esecuzione al livello + 0,1%** anche nei giorni violenti (15/10/2018: da 6.380 a 7.680 in una candela 4h; 13/01/2023:
   massimo 20.000 contro livello 19.921, tocco per 0,4%): dal vivo il controllo è orario, il prezzo reale può essere peggiore
   (già dichiarato al §8).
5. **Restituzione mediana su pochi casi**: ETH IS passa da 39% a 83% (n = 4–5) perché l'operazione stoppata aveva toccato
   +10,7% prima di −20%: pesa sul criterio (d) più della sostanza.
6. `giudica` (h) valuta solo i campioni con DD migliore: per F0 resta il solo insieme OOS, cioè il campione del dubbio 2.

## Lezione proposta (per la sintesi)
Lo stop fisso a −20% dal prezzo d'ingresso su W3.2 non protegge: su BTC dal 2021 non scatta mai, dal 2018 scatta 3 volte su 23
(una per uno spillo di Binance) e su ETH 2 su 15; con il rientro normale di W3.2 la perdita si ripete in 2–3 operazioni e il DD
peggiora di 1–3 punti (BTC 2018 218k contro 243k $, ETH 37,2k contro 39,6k). Vicini instabili (−15% ETH 0,79), placebo p 0,24.
Uno stop fisso ha senso solo se dopo lo stop non si rientra (da preregistrare a parte). I campioni OOS che ripartono da flat
creano un'operazione che non esiste nella storia continua: l'OOS va misurato come fetta della corsa continua.
