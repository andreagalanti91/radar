# Strategia di uscita per W3.2: stop −20%, prese parziali, stop a scalini, uscite dai dati · 04/12/2026

PREREG `9e60cb9` (committato insieme al motore `regole.py`, prima di qualsiasi risultato). Dati al 24/11/2026.
Due revisioni separate: metodo e motore (`revisione/r1/`), ricalcolo con un simulatore scritto da zero (`revisione/r2/`).
Non è una consulenza finanziaria: i livelli riportati sono informativi.

## Verdetto
- **Nessuna delle 14 regole passa i criteri "via di mezzo". W3.2 non cambia.** I criteri erano: capitale ≥ 90% di W3.2 su ogni
  campione, calo massimo migliore di almeno 3 punti (oppure 15 punti in meno di guadagno restituito), tenuta su anni mai visti,
  sui vicini e contro uscite casuali.
- **Stop a −20% dall'ingresso (vincolo dell'utente).** Non protegge: su BTC dal 2021 non scatta mai; su BTC dal 2018 e su ETH
  costa il 10% e il 6% del capitale e peggiora il calo massimo. È una scelta di rischio con un costo, non una protezione dimostrata.
- **Prese parziali a livelli fissi (+10/+15/+20/+30%).** Dimezzano il calo massimo su BTC dal 2021 (−12% contro −21%) ma
  tolgono un terzo del capitale dal 2021 e due terzi dal 2018: 27 operazioni su 33 salgono di altri 10 punti dopo aver toccato +10%.
- **Stop a scalini.** Le uscite da sole sono spesso buone; perdono i rientri (6 su 7 in perdita). Capitale 0,69–0,73 su BTC.
- **Uscite dai dati (flusso perp, DVOL, MVRV, open interest, liquidazioni).** Quattro su cinque aumentano il capitale, ma
  nessuna fa meglio di "vendere metà in un giorno qualsiasi dopo +15%". Il guadagno viene dal periodo 2023–26, non dal dato.
- **Risposta alla domanda "quando uscire":** in profitto nessun livello fisso è il migliore, e il guadagno si restituisce tardi
  (sopra +30%), non presto; in perdita, fino a −10% quasi metà delle operazioni si riprende, da −15% in giù quasi nessuna.

## Le 14 regole (capitale finale da 10.000 $; fra parentesi il calo massimo; × = rapporto con W3.2)
Riferimento W3.2: BTC dal 2018 242.755 $ (−37,3%), BTC dal 2021 84.820 $ (−21,1%), ETH dal 2021 39.572 $ (−27,5%),
insieme dal 2021 124.392 $ (−20,2%). Tutte le regole dalla 2 in poi includono lo stop −20%.

| # | Regola | BTC dal 2018 | BTC dal 2021 | ETH dal 2021 | Insieme 2021 | Esito |
|---|---|---|---|---|---|---|
| 1 | F0 · stop −20% | 218.383 (−40,1) ×0,90 | 84.820 (−21,1) ×1,00 | 37.164 (−29,7) ×0,94 | 121.984 (−21,4) ×0,98 | non passa |
| 2 | F1-G1 · 1/3 a +10%, 1/3 a +20% | 79.534 (−32,8) ×0,33 | 56.615 (−12,0) ×0,67 | 26.944 (−23,2) ×0,68 | 83.559 (−11,8) ×0,67 | non passa |
| 3 | F1-G2 · 25% a +10/15/20/30% | 83.153 (−32,8) ×0,34 | 45.725 (−21,2) ×0,54 | 24.389 (−23,2) ×0,62 | 70.114 (−17,6) ×0,56 | non passa |
| 4 | F2 · scalini +30%/−10% (scelta in IS) | 167.319 (−32,8) ×0,69 | 61.966 (−27,7) ×0,73 | 40.253 (−29,7) ×1,02 | 102.219 (−21,5) ×0,82 | non passa |
| 5 | F3-T33 · tutto se restituisce il 33% | 74.432 (−34,0) ×0,31 | 38.350 (−26,3) ×0,45 | 30.434 (−34,6) ×0,77 | 68.783 (−24,7) ×0,55 | non passa |
| 6 | F3-T50 · tutto se restituisce il 50% | 160.939 (−38,2) ×0,66 | 70.037 (−27,9) ×0,83 | 27.323 (−28,5) ×0,69 | 97.360 (−23,1) ×0,78 | non passa |
| 7 | F3-M33 · metà se restituisce il 33% | 143.294 (−34,7) ×0,59 | 84.926 (−18,0) ×1,00 | 31.034 (−27,5) ×0,78 | 115.960 (−18,3) ×0,93 | non passa |
| 8 | F3-M50 · metà se restituisce il 50% | 204.895 (−34,8) ×0,84 | 92.737 (−18,7) ×1,09 | 31.781 (−27,9) ×0,80 | 124.517 (−18,8) ×1,00 | non passa |
| 9 | F4-FLOW · metà con flusso perp contro da 14 giorni | 293.498 (−40,1) ×1,21 | 110.359 (−18,0) ×1,30 | 45.199 (−29,7) ×1,14 | 155.558 (−19,7) ×1,25 | non passa |
| 10 | F4-DVOL · metà con DVOL oltre il 90° percentile | 228.656 (−40,1) ×0,94 | 88.810 (−21,1) ×1,05 | 44.496 (−27,8) ×1,12 | 133.305 (−19,0) ×1,07 | non passa |
| 11 | F4-MVRV · metà in euforia/capitolazione | 166.822 (−40,1) ×0,69 | 74.428 (−18,7) ×0,88 | 36.208 (−29,7) ×0,92 | 110.636 (−21,3) ×0,89 | non passa |
| 12 | F4-OI · metà con pulizia della leva (solo dal 2023) | 240.751 (−40,1) ×0,99 | 93.507 (−19,3) ×1,10 | 39.068 (−29,7) ×0,99 | 132.575 (−21,4) ×1,07 | descrittiva |
| 13 | F4-LIQ · metà con liquidazioni 5× la mediana (solo dal 2023) | 251.029 (−40,1) ×1,03 | 97.499 (−18,0) ×1,15 | 43.303 (−29,7) ×1,09 | 140.803 (−20,5) ×1,13 | descrittiva |
| 14 | F5 · combinazione scelta in IS | 83.153 (−32,8) ×0,34 | 45.725 (−21,2) ×0,54 | 24.389 (−23,2) ×0,62 | 70.114 (−17,6) ×0,56 | non passa (= G2) |

Dettaglio per famiglia: `note_F0.md` … `note_F5.md`; dati in `ris_F*.csv`, placebo in `placebo_F*.csv`.

## Perché le uscite "dai dati" non sono una prova (revisione 2, `revisione/r2/p3b.txt`)
- **FLOW senza stop −20%** fa ×1,35 / ×1,30 / ×1,22 (BTC 2018 / BTC 2021 / ETH).
- **La stessa metà venduta a calendario, senza alcun dato**, N giorni dopo la prima chiusura a +15%: N 14 → ×1,03 / 1,20 / 1,06;
  N 30 → ×1,24 / 1,32 / 1,30; N 45 → ×1,38 / 1,34 / 1,28.
- **Giorno a caso sulle stesse operazioni** (300 estrazioni): mediana ×1,41 / 1,37 / 1,27, tutte sopra 1. FLOW sta sotto la mediana
  (p 0,82 / 0,80 / 0,75). Il placebo dello studio sceglieva a caso anche le operazioni: per questo dava p 0,084.
- **4 uscite FLOW su 18** scattano il giorno stesso dell'attivazione: il flusso era già contro, decide la soglia +15%.
- **È il periodo.** Con N 30 il rapporto è 0,99 fino al 2022 e 1,26 dal 2023 su BTC; 0,92 e 1,42 su ETH. Dal 2023 le operazioni
  restituiscono di più (esito mediano BTC +13% contro +28% prima): qualunque mezza uscita "matura" guadagna.
- Il controllo a calendario è nato dai risultati (24 configurazioni): è un'ipotesi, non una regola.

## Quando è meglio uscire (descrittivo: 38 operazioni, 23 BTC dal 2018 + 15 ETH dal 2021, incluse le 2 aperte)
Livelli al tocco dentro la candela, percentuali sul prezzo d'ingresso. Tabelle complete in `revisione/r2/p4.txt` e `p4b.txt`.

| Guadagno toccato | Operazioni | Esito finale mediano | Chiuse sotto quel livello | Chiuse sotto +5% | Chiuse in perdita | Salite di altri ≥ 10 punti |
|---|---|---|---|---|---|---|
| +10% | 33 su 38 | +14% | 12 | 8 | 6 | 27 |
| +20% | 27 su 38 | +24% | 11 | 3 | 1 | 24 |
| +30% | 24 su 38 | +28% | 13 | 1 | 0 | 12 |
| +50% | 9 su 38 | +51% | 4 | 0 | 0 | 7 |

| Perdita toccata | Operazioni | Esito finale mediano | Chiuse in utile | Poi una chiusura sopra l'ingresso | Poi toccato +10% |
|---|---|---|---|---|---|
| −5% | 20 su 38 | −3% | 9 | 14 | 12 |
| −10% | 13 su 38 | −8% | 5 | 7 | 7 |
| −15% | 7 su 38 | −17% | 2 | 4 | 4 |
| −20% | 5 su 38 | −23% | 1 | 2 | 2 |

- **In profitto.** A +10/+20% fra l'82% e l'89% delle operazioni sale ancora di almeno 10 punti: vendere lì taglia le code. Delle
  24 che toccano +30%, 13 chiudono sotto +30% ma una sola sotto +5%: il guadagno si restituisce nella parte alta.
- **In perdita.** A −5% quasi metà chiude in utile: non è un'uscita. A −10% se ne riprendono 5 su 13. Da −15% in giù 2 su 7.
  Delle 5 che toccano −20% una sola chiude in utile, ed è lo spillo di Binance del 15/10/2018 (prezzo anomalo di un giorno).
- **Restituzione** sul guadagno massimo dell'operazione originale (33 operazioni): W3.2 62% mediana; M50 61%; G1 61%; FLOW 47%.

## Correzioni dei revisori (nessuna ribalta un esito)
- **OOS da flat.** Far ripartire il 2023 da fuori mercato crea uno short "fantasma" il 02/01/2023 che W3.2 vera non ha aperto:
  gonfiava i confronti dal 2023 e faceva sembrare protettivo lo stop −20%. Sulla storia vera (fetta della corsa continua) lo
  stop −20% dal 2023 non protegge. Nei prossimi PREREG l'OOS è una fetta della corsa continua.
- **Ricalcolo indipendente:** 0 scarti sopra l'1% su 81 righe; 4 operazioni rifatte a mano sulle candele grezze, uguali.
- **`giudica`:** arrotondamenti, conteggio di "agisce", criterio h quando il calo massimo non migliora: da sistemare nel
  prossimo ciclo; verificato che non cambiano nessuno dei 14 esiti.
- **Solo a posteriori, non candidati:** F2 senza rientro (BTC 2018 323.087 $, ma ETH ×0,83); stop −20% senza rientro (BTC 2018
  calo −29,9%); FLOW senza stop.

## Posizioni aperte al 04/12/2026 (informativo; candele spot fino alla chiusura del 03/12, 04/12 in corso)
| | BTC short da 65.285,70 $ (16/11) | ETH short da 2.125,33 $ (09/11) |
|---|---|---|
| Chiusura del 03/12 | 52.853 $ (+19,0%) | 1.614 $ (+24,0%) |
| Minimo toccato | 50.100 $ (+23,3%) | 1.480 $ (+30,4%) |
| Stop di W3.2 nello strumento | 70.406 $ (sopra l'ingresso: guadagno non protetto) | 2.305 $ (sopra l'ingresso) |
| Stop −20% | 78.343 $ | 2.550 $ |
| F3-M50 (metà) | attiva dal 03/12: scatta se il prezzo risale a 59.069 $ | attiva dal 14/11: scatta a 1.870 $ |
| F1-G1 | due terzi già chiusi (20/11 a 58.816 $; 03/12 a 52.229 $) | due terzi già chiusi (13/11, 20/11) |
| F1-G2 | tre quarti già chiusi | tutta chiusa (+30% toccato il 03/12) |
| F2 +30/−10 | si arma con una chiusura ≤ 45.700 $ (poi stop 52.229 $) | si arma con una chiusura ≤ 1.487,73 $ (poi stop 1.700 $) |
| Segnali dai dati 03–04/12 | MVRV in capitolazione, DVOL e liquidazioni; flusso no | solo MVRV (15/11) |

I livelli M50 scendono a ogni nuova miglior chiusura (livello = miglior chiusura + metà del guadagno a quella chiusura).

## Proposta
1. **W3.2 resta com'è.** Nessuna regola di uscita entra nella strategia.
2. **Stop −20%:** se l'utente lo vuole come limite di rischio personale, costa ×0,90 su BTC dal 2018 e ×0,94 su ETH e peggiora il
   calo massimo; dal 2021 su BTC non è mai scattato. Decisione dell'utente.
3. **Registro su carta, senza applicare**, sulle due posizioni aperte e sulle prossime: F3-M50, F4-FLOW e il controllo
   obbligatorio "metà 30 giorni dopo la prima chiusura a +15%". Serve a vedere se il periodo 2023–26 continua.
4. **Nessun secondo ciclo su FLOW con questi dati:** il 2023–26 è già stato usato da 14 regole più i controlli. Un nuovo ciclo ha
   senso solo su un campione mai usato (altri asset, oppure in avanti) e con una sola ipotesi: "metà nella fase matura
   dell'operazione", dove ogni regola informata dai dati deve battere il controllo a calendario, non solo W3.2.

## File
`PREREG.md`, `regole.py` (motore e regole; scarto 0 da `radar.weekly`: `verifica.txt`), `percorsi.py/.csv/.txt` (percorso di ogni
operazione), `conteggi.py/.txt`, `run_F0..F5.py`, `ris_F*.csv`, `placebo_F*.csv`, `note_F0..F5.md`, `dati/` (Coinalyze: flusso,
open interest e liquidazioni di Binance, Bybit, OKX; OI e liquidazioni solo dal 25/10/2022), `cz_oi_liq.py`,
`revisione/r1/` (controlli del metodo), `revisione/r2/` (simulatore indipendente `mio.py`, confronto `cmp.txt`, ricalcoli a mano
`mano.txt` e `mano_flow.txt`, episodi `p3.txt`, controllo a calendario e placebo `p3b.txt` e `p3c.txt`, tabelle `p4.txt` e
`p4b.txt`, livelli `p5.txt`).
