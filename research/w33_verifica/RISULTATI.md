# W3.3 · verifica indipendente · RISULTATI (09/12/2026)

PREREG e codice committati prima dell'esecuzione (6a775ca). Esecuzione: `python3 research/w33_verifica/esegui.py` (2 min 49 s,
controllo d'identità superato 40/40). Dati congelati al 07/12/2026 (`dati/log.txt`). Output completo: `risultati.txt`; CSV:
`tabella.csv`, `trade.csv`, `placebo.csv`, `eventi_short.csv`, `rischio_griglia.csv`, `ritardi.csv`, `verdetti.csv`.
MAR = CAGR / |DD giornaliero|.

## Verdetti
| Domanda | Esito |
|---|---|
| (a) riproduzione | **I quattro numeri principali sono riprodotti** (scarto ≤ 0,03%): stesso motore di fatto. Non riprodotti: vicino 1R (MAR 1,20 contro 1,29), i due stress e il ritardo da solo: il nostro "ritardo 1 giorno" penalizza meno (W3.2 265.395 $ contro 216.895 $); la loro definizione non è nota. |
| (b) TP long +2,5R | **NON regge**: B7 fallisce (ETH MAR 0,979 contro 1,004). Il vantaggio su BTC dipende da un solo trade (sotto). |
| (c) eccesso short | **Criterio formale soddisfatto, ma resta ipotesi** (correzione della revisione indipendente del 09/12): 6 eventi, 6/6 positivi, MAR BTC 1,22 → 1,29, ETH 1,00 → 1,05; però gli episodi indipendenti sono 4, 2 eventi sono su trade aperti (1–2 giorni di valutazione) e 0 eventi chiusi stanno fuori dal campione da cui è nata l'ipotesi (lezione 139). Da seguire in tempo reale, non da promuovere. |
| (d) ETH 12,5% + tetto | **NON passa**: il tetto non lega mai (0 volte); MAR del portafoglio sotto W3.2 e sotto il taglio di rischio uniforme a pari DD. |
| (e) ritardi/slippage | Informazione: il momento dell'esecuzione sposta i risultati più delle varianti (BTC dal 2018, W3.2: 260–326k $, MAR 1,11–1,49 fra 0 e 24 ore). |

## (a) Confronto con i numeri dichiarati (BTC dal 01/01/2018, 10.000 $, costi inclusi, taglio 07/12/2026)
| | Dichiarato | Nostro | Esito |
|---|---|---|---|
| W3.2 | 284.654 $ · −37,3% · 1,22 | 284.575 $ · −37,3% · 1,220 | riprodotto |
| solo TP long 2,5R | 312.858 · −30,4 · 1,55 | 312.771 · −30,4 · 1,545 | riprodotto |
| solo eccesso short | 331.985 · −37,3 · 1,29 | 331.939 · −37,3 · 1,288 | riprodotto |
| entrambi (W3.3 regole) | 364.878 · −30,4 · 1,63 | 364.828 · −30,4 · 1,629 | riprodotto |
| vicini TP 1R / 2R / 3R (MAR) | 1,29 / 1,45 / 1,51 | 1,202 / 1,444 / 1,514 | 1R no, 2R e 3R sì |
| slippage 0,3% + ritardo 1 g · W3.2 | 202.082 · MAR 0,99 | 247.215 · 1,189 | NON riprodotto |
| slippage 0,3% + ritardo 1 g · W3.3 | 254.376 · MAR 1,08 | 302.864 · 1,279 | NON riprodotto |
| ritardo 1 g da solo · W3.2 | 216.895 | 265.395 | NON riprodotto |

Con il taglio al 06/12 i numeri cambiano di circa l'1% (W3.2 287.936 $): i loro dati finiscono al 07/12. Le loro "date degli
eventi short" (15/10/2018, 15/08/2022, 01/12/2025) sono le date d'INGRESSO dei tre short chiusi di BTC, non degli eventi.

## Tabella dal 01/01/2021 (partenza da flat, 10.000 $ per asset)
| | Capitale | Rend. | DD | Trade | WR | MAR |
|---|---|---|---|---|---|---|
| BTC W3.2 (V0) | 99.396 $ | +894% | −21,1% | 14 | 92,9% | 2,24 |
| BTC + TP long (V1) | 112.945 $ | +1030% | −21,1% | 14 | 92,9% | 2,39 |
| BTC + eccesso short (V2) | 113.152 $ | +1032% | −21,1% | 14 | 92,9% | 2,39 |
| BTC regole W3.3 (V3) | 128.577 $ | +1186% | −21,1% | 14 | 92,9% | 2,55 |
| BTC buy & hold | 16.365 $ | +64% | −76,6% | – | – | 0,11 |
| ETH V0 / V1 / V2 / V3 | 42.704 / 41.036 / 46.023 / 44.226 $ | +327/+310/+360/+342% | −27,5% | 15 | 60–67% | 1,01/0,98/1,07/1,04 |
| ETH buy & hold | 19.555 $ | +96% | −79,3% | – | – | 0,15 |
| Portafoglio V0 (20k) | 142.100 $ | +611% | −20,2% | 29 | 75,9% | 1,94 |
| Portafoglio V3 | 172.803 $ | +764% | −20,3% | 29 | 79,3% | 2,16 |
| Portafoglio V4 (W3.3 completa) | 152.658 $ | +663% | −19,1% | 29 | 79,3% | 2,14 |
| Portafoglio V5 (solo ETH 12,5% + tetto) | 123.172 $ | +516% | −18,8% | 29 | 75,9% | 1,91 |

Dal 2018 (BTC, curva continua): V0 284.575 $ (−37,3%, MAR 1,22), V1 312.771 (−30,4%, 1,55), V2 331.939 (−37,3%, 1,29), V3 364.828
(−30,4%, 1,63); buy & hold 34.510 $ (−81,2%). ETH da 09/2019: V0 58.902 (−27,5%, 1,00), V1 56.602 (0,98), V2 63.480 (1,05),
V3 61.001 (1,03); buy & hold 83.960 $ (−79,3%, 0,43).

## (b) TP long 50% a +2,5R, criteri B1–B7
| Criterio | Risultato | Esito |
|---|---|---|
| B1 periodi | 2018–20 MAR 0,965 → 1,227 (DD −37,3 → −30,4); 2021–23 "neutro" (nessuna presa nella finestra) ma MAR 2,91 → 2,78; 2024+ 2,13 → 2,40 | passa (vedi deviazione 1) |
| B2 senza trade migliore | senza il long del 14/12/2020: MAR 0,991 → 1,294; senza il long del 23/09/2024: 1,105 → 1,343 | passa |
| B3 vicini | 2R 1,444 · 3R 1,514 · 2,5R/33% 1,419 · 2,5R/67% 1,561 (mediana 1,479; V1 1,545) | passa |
| B4 taglio di rischio | W3.2 a rischio 18,4% con lo stesso DD −30,4%: CAGR 37,8% contro 47,0% | passa |
| B5 placebo giorno casuale | MAR mediano 1,310, p 0,024 | passa |
| (info) placebo livello U(1R, 4R) | MAR mediano 1,464, p 0,125: il livello 2,5R non è speciale | – |
| B6 stress | slippage 0,3% + ritardo 1 g: 1,189 → 1,224; slippage 0,5%: 1,122 → 1,429 | passa |
| B7 ETH | MAR 1,004 → 0,979 (soglia −0,02), DD invariato | **NON passa** |

Perché il vantaggio su BTC è fragile (analisi aggiuntiva, `extra.py`, deviazione 2). Il TP si esegue solo 4 volte in 9 anni:
19/06/2019 (+0,028 log), 31/12/2020 (−0,061: taglia il trend del 2021), 05/12/2023 (+0,014) e 16/12/2024 (+0,114).
- Tutto il miglioramento del DD (−37,3 → −30,4) viene dal long del 2019, che arriva a 4,17R. Con un giorno di ritardo
  l'ingresso è più alto, il trade arriva solo a 2,46R e il TP non scatta: il DD torna uguale a W3.2 (−35,7% in entrambe, tabella
  ritardi).
- Senza il long del 2019: DD −34,1% in entrambe, MAR 1,14 → 1,17. Senza i long del 2019 e del 2024: V1 sotto W3.2 (0,998 contro
  1,019).
- I vicini salgono in modo monotono con il livello (1R 1,20 → 4R 1,57): conviene vendere il meno possibile. B4 passa con molto
  margine solo perché il DD di riferimento è quello di un episodio, il 2018–19, che il TP accorcia per caso.

## (c) Eccesso short (50% alla prima apertura dopo l'evento)
| Short W3.2 | Evento eseguito | Prezzo | Uscita W3.2 | Δlog |
|---|---|---|---|---|
| BTC 15/10/2018 → 02/04/2019 | 25/11/2018 | 3.938 | 4.551 | +0,024 |
| BTC 15/08/2022 → 16/01/2023 | 10/11/2022 | 15.939 | 20.894 | +0,050 |
| BTC 01/12/2025 → 27/04/2026 | 06/02/2026 | 62.973 | 78.736 | +0,068 |
| BTC 16/11/2026 → aperto | 05/12/2026 | 45.546 | (aperto) | +0,011 provv. |
| ETH 19/09/2022 → 16/01/2023 | 10/11/2022 | 1.104 | 1.554 | +0,058 |
| ETH 09/11/2026 → aperto | 06/12/2026 | 1.331 | (aperto) | +0,017 provv. |
Altri 6 short senza evento (Δ 0). Definizioni della lezione 139 da sole: A1,5 4 eventi (4/4 positivi), B3 4 (4/4), A2,0 1, B4 1.
Il DD non cambia (−37,3% BTC, −27,5% ETH): l'eccesso short alza solo il rendimento. Gli eventi sono 6 (la soglia minima), ma
gli episodi di mercato indipendenti sono 4 (BTC ed ETH il 10/11/2022 sono lo stesso crollo FTX) e 2 eventi sono su trade aperti.

## (d) ETH rischio 12,5% + tetto congiunto 25%
| Portafoglio | da 01/01/2020 | da 01/01/2021 |
|---|---|---|
| V0 W3.2 (25% / 25%) | 281.577 $ · −20,5% · MAR 2,269 | 142.100 · −20,2% · 1,940 |
| V5 ETH 12,5% + tetto | 250.960 · −19,7% · 2,229 | 123.172 · −18,8% · 1,907 |
| W3.2 rischio uniforme a pari DD | R 23,8%: CAGR 45,2% (V5 44,0%) | R 22,8%: CAGR 36,8% (V5 35,9%) |
| V3 regole W3.3 (25% / 25%) | 331.920 · −20,5% · 2,435 | 172.803 · −20,3% · 2,161 |
| V4 W3.3 completa | 299.567 · −19,9% · 2,402 | 152.658 · −19,1% · 2,139 |
| Regole W3.3 rischio uniforme a pari DD | R 24,1%: CAGR 48,8% (V4 47,7%) | R 23,1%: CAGR 41,4% (V4 40,9%) |
Il tetto congiunto non lega mai (V5 = V5b senza tetto): con 25% + 12,5% su capitali uguali il rischio massimo è il 18,75%.
Ridurre solo ETH è un taglio di rischio peggiore di un taglio uguale sui due asset. Nelle finestre 2021–23 e 2024+ della curva
dal 2020 V5 ha un MAR più alto (2,63 contro 2,52; 1,99 contro 1,89), ma sul periodo intero perde.

## (e) Ritardo di esecuzione e slippage (capitale finale · DD · MAR, slippage 0,1%; griglia completa in `ritardi.csv`)
| Ritardo | BTC 2018+ W3.2 | BTC 2018+ W3.3 | BTC 2021+ W3.2 | BTC 2021+ W3.3 | ETH W3.2 | ETH W3.3 |
|---|---|---|---|---|---|---|
| 0 | 284.575 · −37,3 · 1,22 | 364.828 · −30,4 · 1,63 | 99.396 · 2,24 | 128.577 · 2,55 | 58.902 · 1,00 | 61.001 · 1,03 |
| 4 h | 325.842 · −33,2 · 1,43 | 366.568 · −28,4 · 1,75 | 101.116 · 2,46 | 116.913 · 2,65 | 54.023 · 0,78 | 56.950 · 0,81 |
| 8 h | 304.252 · −36,9 · 1,26 | 378.528 · −32,4 · 1,55 | 101.655 · 2,25 | 128.759 · 2,53 | 62.357 · 0,98 | 60.895 · 0,96 |
| 12 h | 259.880 · −39,6 · 1,11 | 329.711 · −35,3 · 1,36 | 96.423 · 1,89 | 119.258 · 2,10 | 61.743 · 0,99 | 59.627 · 0,97 |
| 24 h | 264.969 · −29,8 · 1,49 | 323.757 · −29,8 · 1,60 | 84.215 · 1,76 | 103.592 · 1,97 | 59.509 · 0,99 | 58.004 · 0,98 |
| 1 giorno (apertura) | 265.395 · −35,7 · 1,24 | 323.672 · −35,7 · 1,33 | 93.416 · 2,22 | 115.341 · 2,65 | 60.742 · 1,02 | 59.977 · 1,01 |
Slippage 0,3% / 0,5% (senza ritardo): BTC 2018+ W3.2 265.318 / 247.344 $ (−7% / −13%), W3.3 343.340 / 323.084 $. Il ritardo
non peggiora in modo monotono: è rumore di tempistica di ±15% sul capitale finale. Con 24 ore o un giorno di ritardo il
vantaggio di DD della W3.3 su BTC sparisce (con 12 ore resta: −35,3% contro −39,6%). Su ETH la W3.3 resta sotto W3.2 con
ritardi di 8 ore o più.

## Deviazioni dal PREREG (dichiarate dopo l'esecuzione; nessuna modifica al codice committato)
1. **B1, finestra 2021–23.** Per la regola scritta la finestra è "neutra" perché nessuna presa cade fra il 2021 e il 2023. In
   realtà V1 vi rende meno di W3.2 (MAR 2,78 contro 2,91): la presa del 31/12/2020 dimezza la posizione che entra nel rialzo
   del 2021. Il criterio era scritto male: avrebbe dovuto confrontare le finestre a prescindere dalle prese. Contando la
   finestra come "NO", B1 non passa; il verdetto su (b) non cambia, perché è già NO per B7.
2. **Analisi aggiuntive non preregistrate** (`extra.py` → `extra.txt`, eseguite dopo i risultati, solo diagnostica): escursione
   in R dei long con e senza ritardo, e V1 senza i long del 2019 e del 2024.
3. **(c) conteggio.** Il PREREG conta il trade aperto, quindi i 6 eventi includono 2 eventi provvisori su short aperti e 2 eventi
   dello stesso giorno su BTC ed ETH. La soglia di 6 è raggiunta solo così.
5. **(c) sovrapposizione con la lezione 139** (aggiunta dalla revisione indipendente): i 4 eventi chiusi (BTC 2018, BTC 11/2022, BTC 02/2026, ETH 11/2022) appartengono al campione su cui la lezione 139 ha formulato l'ipotesi; il PREREG non lo dichiarava. Eventi chiusi fuori campione: zero.
4. **(a)** La definizione del loro "ritardo 1 giorno" non è nota: lo scarto sugli stress non si può attribuire a un errore di
   nessuna delle due parti.

## Lezione proposta (141)
**Lezione 141** (09/12/2026, research/w33_verifica, PREREG 6a775ca): la "W3.3" della revisione esterna si riproduce al
centesimo (BTC dal 2018: W3.2 284.575 $, W3.3 364.828 $), ma solo l'eccesso short supera i criteri. **TP long del 50% a +2,5R:
respinto.** Su ETH peggiora (MAR 1,00 → 0,98) e scatta 4 volte in 9 anni. Tutto il guadagno di DD su BTC (−37,3 → −30,4%)
viene dal long del 2019: con un giorno di ritardo quel trade arriva solo a 2,46R e il vantaggio sparisce. Il livello 2,5R non è
migliore di un livello casuale fra 1R e 4R (p 0,125), e i vicini salgono con il livello, cioè conviene vendere il meno
possibile. Conferma le lezioni 73 e 139: sui long le uscite parziali tagliano la coda; un miglioramento di DD che viene da un
solo episodio non è un miglioramento.
**Eccesso short (A1,5 | B3, 50% all'apertura successiva): resta ipotesi.** 6 eventi su 6 positivi (+0,04 log medi),
MAR BTC 1,22 → 1,29 ed ETH 1,00 → 1,05, DD invariato; ma gli episodi indipendenti sono 4, 2 eventi sono su trade aperti e
nessun evento chiuso sta fuori dal campione della lezione 139. Un'ipotesi nata da N casi non si conferma ricontando gli stessi
casi: la soglia va fissata su eventi chiusi e successivi al campione d'origine, trade aperti esclusi. Prossimo passo: seguire in
tempo reale i prossimi short con evento (almeno 3 chiusi, Δlog > 0 in almeno 2/3) e, a parte, il campione Bitstamp 2014–2017.
**ETH 12,5% con tetto congiunto 25%: respinto.** Il tetto non lega mai, e ridurre solo ETH rende meno di un taglio uguale sui
due asset a pari DD. **Tempistica:** spostare l'esecuzione di 4–24 ore cambia il capitale finale di W3.2 di ±15% (MAR
1,11–1,49): ogni differenza fra varianti più piccola di questa va trattata come rumore. Lo slippage 0,5% costa il 13% dal 2018.
