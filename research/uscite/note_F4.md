# Note F4 · uscite informate dai dati (FLOW, DVOL, MVRV; OI e LIQ descrittive) · fase 2 · 04/12/2026

Script: `run_F4.py` (`import regole as R`; nessuna regola o soglia oltre il PREREG; `python3 research/uscite/run_F4.py 1000`, ~4 min,
deterministico). File: `ris_F4.csv` (270 righe = 30 regole × 9 campioni: 5 varianti, 10 vicini, 10 attivazioni +10/+20%, 5 senza F0),
`placebo_F4.csv`. `regole.py`, `PREREG.md` e i dati non sono stati toccati. In `ris_F4.csv` ci sono due colonne in più (`fonte`,
`uscite_dati` = sole uscite parziali, senza gli stop di F0) e l'etichetta `sensibilita_att` per l'attivazione +10/+20% (il §4 elenca come
vicini di F4 solo i parametri della fonte: il criterio e è calcolato su quelli; con l'attivazione dentro l'esito non cambia).

## Verdetto
**Nessuna variante F4 passa: 0/3 promuovibili (FLOW, DVOL, MVRV); OI e LIQ (descrittive, solo OOS) non passerebbero comunque.**
Tutte cadono su **b, d, g** e sul placebo (**f**: p 0,08–0,63; Holm chiede ≤ 0,0036); MVRV anche su a ed e, OI anche su e.
Tre cose da separare:
1. **Il capitale non scende, sale** (contro l'attesa dichiarata): insieme 2021 FLOW 155.558 $ (×1,25), LIQ ×1,13, DVOL ×1,07, OI ×1,07;
   solo MVRV costa (×0,89; BTC 2018 ×0,69). Ma **il placebo fa lo stesso**: metà venduta in un giorno a caso dopo +15% dà in OOS un
   CAGR/DD mediano di 1,51–1,68 contro 1,13 di W3.2 e 1,44 del solo stop −20%. Il guadagno viene dal fatto che nel 2023–26 W3.2 ha
   restituito il 62–73% del guadagno massimo, non dall'informazione dei dati (sugli short di tutto lo storico la metà venduta ha
   fatto meglio del resto in 21 uscite su 22, sommando le cinque fonti, su 9 short distinti: qualunque segnale "funziona"). Solo FLOW sta sopra il proprio placebo
   (1,77 contro 1,64; p 0,084: non significativo).
2. **Nessuna fonte protegge il drawdown.** Il ΔDD in OOS (+3,5 BTC, +4,3 ETH, +3,9 insieme) è identico per le cinque fonti: è lo stop
   −20% sulle operazioni d'inizio OOS (vedi dubbio 4 e note_F0). Senza F0 il DD dell'insieme OOS resta −24,5% come W3.2. La restituzione
   mediana scende da 0 (OI) a 15 punti (LIQ) sull'insieme 2021; la soglia è 15: la raggiunge solo LIQ, al limite.
3. **b, d, g cadono in gran parte per lo stop −20% che ogni F4 include** (BTC 2018 e IS: DD −40,1% contro −37,3%; ETH IS: restituzione
   83% contro 39%). La sola regola dati (righe senza F0, descrittivo): FLOW, DVOL, OI, LIQ passano a, c, g, h e cadono su b (BTC 2018:
   DD invariato, restituzione −4/−7 punti) e d; MVRV cade anche su a e g.

| Fonte | a | b | c | d | e | f (p placebo) | g | h | uscite IS / OOS | cosa fa cadere |
|---|---|---|---|---|---|---|---|---|---|---|
| FLOW | sì | **no** | sì | **no** | sì | **no** (0,084) | **no** | sì | 7 / 11 | b: insieme ΔDD +0,5, Δrest +11,3; d: ETH IS 0,898, BTC IS ΔDD −2,8; g: DD BTC 2018 −40,1 contro −37,3, ETH −29,7 contro −27,5 |
| DVOL | sì | **no** | sì | **no** | sì | **no** (0,634) | **no** | sì | 2 / 8 | b: insieme +1,2 / +11,5; d: BTC IS 0,890; g: DD di BTC 2018 (capitale 0,942) |
| MVRV | **no** | **no** | sì | **no** | **no** | **no** (0,386) | **no** | sì | 6 / 4 | a: BTC 2018 0,687, BTC 2021 0,877, insieme 0,889; d: BTC IS 0,651, ETH IS 0,784; e: 20% a 0,890; g: BTC 2018 0,803 |
| OI (descr.) | sì | **no** | sì | **no** | **no** | **no** (0,455) | **no** | sì | 0 / 6 | b: insieme −1,2 / −0,1; e: vicini con ΔDD −1,2 (da F0); nessun IS |
| LIQ (descr.) | sì | **no** | sì | **no** | sì | **no** (0,615) | **no** | sì | 0 / 13 | b: BTC 2018 e ETH (DD da F0); nessun IS |

## Copertura reale delle serie (verificata prima di eseguire)
- **Coinalyze** (`cz_storico.csv`, `cz_oi_liq.csv`): ultimo giorno dei file 04/12/2026, incompleto e scartato dal motore; nessun giorno
  mancante né doppione per exchange; timestamp = mezzanotte UTC della data; chiusura Coinalyze = chiusura del frame nella stessa data
  (scarto mediano 0,05%; spostata di un giorno 1,4–1,9%). Volumi: BTC Binance 09/2019, Bybit 04/2020, OKX 03/2020; un solo `bv` vuoto
  (Binance 10/12/2019, prima dell'aggregato). **Flusso aggregato valido: BTC dal 15/07/2020, ETH dal 31/01/2021**, senza buchi fino al
  03/12/2026; prima vale il pf14z del frame (Binance; proxy fino al 09/2019): 1 uscita su 18 (09/02/2019).
- **OI e liquidazioni**: aggregato dei 3 exchange dal **25/10/2022** al 03/12/2026 senza buchi. OI vuoto solo prima del 25/10/2022.
  Liquidazioni: 5 giorni con un exchange vuoto contato come zero (BTC: OKX 18 e 24/12/2022, Bybit 23/09/2023; ETH: Bybit 09 e
  23/09/2023) e una decina di giorni a zero su Bybit/OKX (quasi tutti nel fine settimana): il totale è sottostimato in quei giorni (dubbio 6).
  Primo segnale possibile: OI 27/04/2023, LIQ 25/12/2022 → **zero uscite in IS, solo OOS**, come dichiarato.
- **DVOL**: 24/03/2021 → 27/11/2026, nessun buco; la chiusura giornaliera coincide con l'ultima ora del giorno; l'ultimo giorno (27/11)
  ha 8 ore su 24 e non viene scartato dal codice, ma è oltre la fine dei frame (24/11): non entra nel backtest (dubbio 5). Soglia a
  365 giorni con 180 minimi: segnale possibile dal 09/2021 (IS parziale: 2 uscite).
- **MVRV**: BTC 2011 → 24/11/2026, ETH 2016 → 26/11/2026, nessun buco; soglia a 1.460 giorni piena dal 12/2014 (BTC) e 12/2019 (ETH);
  la data è quella giusta (correlazione fra ΔMVRV e rendimento dello stesso giorno 0,99 / 0,98; del giorno dopo −0,07).
- **Ritardo e sguardo al futuro**: i segnali ricostruiti in modo indipendente dai file grezzi coincidono con `R.segnali` in tutti i
  giorni (0 differenze su 4.711 / 2.642 giorni, 5 fonti, parametri base e vicini, BTC lungo, BTC tool, ETH). Ricalcolando il segnale
  del giorno X con i dati esterni fermi a X−1 (24 giorni per fonte e asset, metà giorni-segnale): 0 differenze. Catena: dato del
  giorno t−1 → segnale alla chiusura di t → metà all'apertura di t+1.

## Risultati (10.000 $ per conto, insieme = 20.000 $; × = rapporto con W3.2; Δ = punti di miglioramento)
| Regola | Campione | Capitale $ (×) | CAGR | DD (Δ) | CAGR/DD | op · WR | peggiore | restituzione (Δ) | uscite | W3.2 a pari DD $ |
|---|---|---|---|---|---|---|---|---|---|---|
| W3.2 | BTC 2018 | 242.755 | 43,1% | −37,3% | 1,16 | 23 · 78% | −25,1% | 51% | | B&H 43.492 (DD −81,2%) |
| W3.2 | BTC 2021 | 84.820 | 43,7% | −21,1% | 2,07 | 14 · 93% | −4,1% | 62% | | B&H 20.624 (−76,6%) |
| W3.2 | ETH 2021 | 39.572 | 26,4% | −27,5% | 0,96 | 15 · 60% | −21,4% | 73% | | B&H 13.355 (−79,3%) |
| W3.2 | Insieme 2021 | 124.392 | 36,5% | −20,2% | 1,81 | 29 · 76% | −21,4% | 64% | | B&H 33.979 |
| W3.2 | Insieme OOS | 51.936 | 27,8% | −24,5% | 1,13 | 21 · 71% | −21,4% | 65% | | B&H 50.066 |
| F0 solo (rif.) | Insieme 2021 / OOS | 121.984 / 55.148 | 36,1 / 29,7% | −21,4 / −20,6% | 1,68 / 1,44 | 30 / 21 | −19,0% | 65% | | |
| **FLOW** | BTC 2018 | 293.498 (1,209) | 46,2% | −40,1% (−2,8) | 1,15 | 27 · 67% | −12,5% | 44% (+7,4) | 11 | DD non migliore |
| FLOW | BTC 2021 | 110.359 (1,301) | 50,3% | −18,0% (+3,1) | 2,80 | 14 · 93% | −4,1% | 48% (+13,3) | 9 | 66.766 (R 0,205) |
| FLOW | ETH 2021 | 45.199 (1,142) | 29,3% | −29,7% (−2,2) | 0,99 | 16 · 62% | −19,0% | 60% (+12,7) | 7 | DD non migliore |
| FLOW | Insieme 2021 | 155.558 (1,251) | 41,9% | −19,7% (+0,5) | 2,13 | 30 · 77% | −19,0% | 53% (+11,3) | 16 | 119.384 (R 0,240) |
| FLOW | BTC IS / ETH IS | 62.505 (0,953) / 17.617 (0,898) | 44,3 / 33,3% | −40,1 / −19,4% | 1,10 / 1,72 | 18 / 6 | −12,5 / −6,9% | 28% / 83% | 6 / 1 | |
| FLOW | Insieme OOS | 67.257 (1,295) | 36,5% | −20,6% (+3,9) | 1,77 | 21 · 76% | −19,0% | 52% (+13,7) | 11 | 49.022 (R 0,205) |
| **DVOL** | BTC 2018 | 228.656 (0,942) | 42,2% | −40,1% (−2,8) | 1,05 | 27 · 67% | −12,5% | 45% (+6,3) | 4 | DD non migliore |
| DVOL | BTC 2021 | 88.810 (1,047) | 44,8% | −21,1% (0,0) | 2,12 | 14 · 93% | −4,1% | 50% (+12,1) | 4 | DD non migliore |
| DVOL | ETH 2021 | 44.496 (1,124) | 29,0% | −27,8% (−0,3) | 1,04 | 16 · 62% | −19,0% | 64% (+8,3) | 6 | DD non migliore |
| DVOL | Insieme 2021 | 133.305 (1,072) | 38,2% | −19,0% (+1,2) | 2,01 | 30 · 77% | −19,0% | 53% (+11,5) | 10 | 114.504 (R 0,230) |
| DVOL | BTC IS / ETH IS | 58.324 (0,890) / 18.278 (0,931) | 42,3 / 35,9% | −40,1 / −17,2% | 1,05 / 2,08 | 18 / 6 | −12,5 / −6,9% | 33% / 83% | 1 / 1 | |
| DVOL | Insieme OOS | 59.001 (1,136) | 32,0% | −20,6% (+3,9) | 1,55 | 21 · 71% | −19,0% | 53% (+12,6) | 8 | 49.022 (R 0,205) |
| **MVRV** | BTC 2018 | 166.822 (0,687) | 37,2% | −40,1% (−2,8) | 0,93 | 27 · 67% | −12,5% | 51% (0,0) | 5 | DD non migliore |
| MVRV | BTC 2021 | 74.428 (0,877) | 40,6% | −18,7% (+2,4) | 2,17 | 14 · 93% | −4,1% | 60% (+1,7) | 3 | 68.569 (R 0,210) |
| MVRV | ETH 2021 | 36.208 (0,915) | 24,5% | −29,7% (−2,2) | 0,82 | 16 · 56% | −19,0% | 62% (+10,5) | 5 | DD non migliore |
| MVRV | Insieme 2021 | 110.636 (0,889) | 33,8% | −21,3% (−1,1) | 1,59 | 30 · 73% | −19,0% | 60% (+4,3) | 8 | DD non migliore |
| MVRV | BTC IS / ETH IS | 42.670 (0,651) / 15.395 (0,784) | 33,7 / 24,5% | −40,1 / −19,4% | 0,84 / 1,26 | 18 / 6 | −12,5 / −6,9% | 42% / 83% | 4 / 2 | |
| MVRV | Insieme OOS | 58.140 (1,119) | 31,5% | −20,6% (+3,9) | 1,53 | 21 · 71% | −19,0% | 59% (+6,1) | 4 | 49.022 (R 0,205) |
| **OI** (descr.) | BTC 2021 / ETH 2021 | 93.507 (1,102) / 39.068 (0,987) | 46,1 / 26,1% | −19,3 / −29,7% | 2,39 / 0,88 | 14 / 16 | −4,1 / −19,0% | 55% / 74% | 4 / 2 | 72.403 / — |
| OI | Insieme 2021 | 132.575 (1,066) | 38,0% | −21,4% (−1,2) | 1,77 | 30 · 73% | −19,0% | 64% (−0,1) | 6 | DD non migliore |
| OI | Insieme OOS | 59.747 (1,150) | 32,4% | −20,6% (+3,9) | 1,57 | 21 · 71% | −19,0% | 64% (+1,0) | 6 | 49.022 (R 0,205) |
| **LIQ** (descr.) | BTC 2021 / ETH 2021 | 97.499 (1,149) / 43.303 (1,094) | 47,2 / 28,4% | −18,0 / −29,7% | 2,63 / 0,95 | 14 / 16 | −4,1 / −19,0% | 48% / 63% | 8 / 6 | 66.766 / — |
| LIQ | Insieme 2021 | 140.803 (1,132) | 39,5% | −20,5% (−0,3) | 1,92 | 30 · 77% | −19,0% | 49% (+15,0) | 14 | DD non migliore |
| LIQ | Insieme OOS | 62.890 (1,211) | 34,2% | −20,6% (+3,9) | 1,66 | 21 · 76% | −19,0% | 48% (+17,4) | 13 | 49.022 (R 0,205) |

OI e LIQ in IS = solo F0 (BTC IS 58.985, ETH IS 17.790; zero uscite dati). BTC 2018 per OI/LIQ: 240.751 (0,992) e 251.029 (1,034).
Tutti i campioni, i singoli OOS e le righe "senza l'episodio migliore" sono in `ris_F4.csv`. Criterio h: dove il DD migliora il
capitale supera sempre W3.2 a rischio ridotto allo stesso DD (passa per tutte). Senza l'episodio migliore (BTC 2018 / BTC 2021 /
ETH 2021; W3.2 141.561 / 55.730 / 22.681): FLOW 171.152 / 72.511 / 25.906 · DVOL 133.340 / 58.352 / 25.503 · MVRV 113.740 / 56.573 /
23.671 · OI 140.393 / 61.439 / 22.392 · LIQ 146.386 / 64.061 / 24.819; g cade per il DD di BTC 2018 (−40,1 contro −37,3, da F0).

**Effetto della sola regola dati** (riga senza F0 / W3.2; il rapporto variante / F0 solo è uguale, salvo ETH: DVOL 1,20, LIQ 1,17): FLOW BTC 2018 ×1,35, BTC 2021 ×1,30, ETH ×1,22, BTC IS
×1,06, ETH IS ×0,99, insieme OOS ×1,22 · DVOL ×1,05 / ×1,05 / ×1,24, BTC IS ×0,99, ETH IS ×1,01, OOS ×1,07 · MVRV ×0,76 / ×0,88 / ×0,97,
BTC IS ×0,72, ETH IS ×0,87, OOS ×1,05 · OI ×1,10 / ×1,10 / ×1,05, OOS ×1,08 · LIQ ×1,15 / ×1,15 / ×1,21, OOS ×1,14.

## Placebo (1.000 estrazioni, seme 20261204; CAGR/DD dell'insieme in OOS; stesso numero di uscite in giorni a caso dopo +15%; F0 resta)
| Fonte | Variante | W3.2 | F0 solo | Mediana placebo | p | uscite OOS (BTC + ETH) |
|---|---|---|---|---|---|---|
| FLOW | 1,770 | 1,134 | 1,441 | 1,636 | 0,0839 | 5 + 6 |
| DVOL | 1,551 | 1,134 | 1,441 | 1,578 | 0,6344 | 3 + 5 |
| MVRV | 1,527 | 1,134 | 1,441 | 1,506 | 0,3856 | 1 + 3 |
| OI | 1,572 | 1,134 | 1,441 | 1,562 | 0,4545 | 4 + 2 |
| LIQ | 1,657 | 1,134 | 1,441 | 1,683 | 0,6154 | 7 + 6 |

Nessun p ≤ 0,05: Holm (m = 14) non passa per nessuna, qualunque siano gli altri p. DVOL e LIQ sono sotto la mediana del proprio
placebo: il giorno scelto dai dati è peggiore di un giorno a caso. La mediana del placebo cresce con il numero di uscite (4 → 1,51;
13 → 1,68): nel 2023–26 conta quante metà si vendono, non quando.

## Vicini e sensibilità (rapporto con W3.2; insieme 2021: $ (×) · ΔDD · Δrestituzione)
| Fonte | Riga | BTC 2018 | BTC 2021 | ETH 2021 | Insieme 2021 | Insieme OOS | uscite |
|---|---|---|---|---|---|---|---|
| FLOW | 14 giorni (variante) | 1,209 | 1,301 | 1,142 | 155.558 (1,251) · +0,5 · +11,3 | 67.257 (1,295) | 16 |
| FLOW | 7 giorni | 0,938 | 1,225 | 1,077 | 146.541 (1,178) · +0,9 · +12,2 | 63.809 (1,229) | 18 |
| FLOW | 21 giorni | 1,376 | 1,441 | 1,234 | 171.108 (1,376) · +1,9 · +17,2 | 73.512 (1,415) | 11 |
| FLOW | attivazione +10% / +20% | 1,240 / 1,270 | 1,403 / 1,366 | 1,249 / 1,191 | 1,354 / 1,310 | 1,404 / 1,356 | 18 / 16 |
| FLOW | senza F0 | 1,346 | 1,301 | 1,216 | 158.486 (1,274) · +3,5 · +13,9 | 63.334 (1,219) | 16 |
| DVOL | 90° (variante) | 0,942 | 1,047 | 1,124 | 133.305 (1,072) · +1,2 · +11,5 | 59.001 (1,136) | 10 |
| DVOL | 80° / 95° | 0,782 / 0,912 | 0,870 / 1,014 | 1,040 / 1,035 | 0,924 · +1,2 · +1,0 / 1,020 · 0,0 · +5,7 | 0,981 / 1,078 | 12 / 8 |
| DVOL | attivazione +10% / +20% · senza F0 | 0,942 / 0,942 · 1,047 | 1,047 / 1,047 · 1,047 | 1,133 / 1,094 · 1,237 | 1,074 / 1,062 · 1,107 | 1,136 / 1,136 · 1,069 | 10 / 9 · 11 |
| MVRV | 10% (variante) | 0,687 | 0,877 | 0,915 | 110.636 (0,889) · −1,1 · +4,3 | 58.140 (1,119) | 8 |
| MVRV | 5% / 20% | 0,770 / 0,726 | 0,897 / 0,924 | 1,020 / 0,816 | 0,936 · −0,1 · +6,9 / 0,890 · −0,9 · +6,6 | 1,113 / 1,108 | 6 / 15 |
| MVRV | attivazione +10% / +20% · senza F0 | 0,683 / 0,781 · 0,764 | 0,873 / 0,997 · 0,877 | 0,915 / 0,937 · 0,974 | 0,886 / 0,978 · 0,908 | 1,119 / 1,163 · 1,053 | 8 / 8 · 8 |
| OI | 5% (variante) · 2,5% / 10% | 0,992 · 0,992 / 1,143 | 1,102 · 1,103 / 1,271 | 0,987 · 1,036 / 1,148 | 1,066 · 1,081 / 1,232 (tutti ΔDD −1,2) | 1,150 · 1,171 / 1,331 | 6 · 3 / 11 |
| OI | attivazione +10% / +20% · senza F0 | 0,905 / 0,986 · 1,102 | 1,006 / 1,096 · 1,102 | 0,987 / 0,987 · 1,051 | 1,000 / 1,061 · 1,086 | 1,086 / 1,146 · 1,084 | 7 / 5 · 6 |
| LIQ | 5× (variante) · 3× / 8× | 1,034 · 0,912 / 0,994 | 1,149 · 1,014 / 1,104 | 1,094 · 0,945 / 1,053 | 1,132 · 0,992 / 1,088 | 1,211 · 1,046 / 1,172 | 14 · 15 / 10 |
| LIQ | attivazione +10% / +20% · senza F0 | 1,036 / 1,087 · 1,149 | 1,152 / 1,208 · 1,149 | 1,142 / 1,126 · 1,212 | 1,149 / 1,182 · 1,169 | 1,232 / 1,262 · 1,140 | 16 / 14 · 15 |

FLOW è l'unica con vicini coerenti e tutti sopra W3.2 sull'insieme (più lento = meglio: 7 → 14 → 21 giorni; a 7 giorni BTC 2018
scende a 0,938). DVOL all'80° va sotto W3.2 (0,924; BTC 2018 0,782). LIQ a 3× annulla il vantaggio. OI migliora solo allargando al 10%.

## Ogni uscita: quando è scattata e distanza dal guadagno massimo (MFE)
mossa = movimento a favore al prezzo eseguito della metà; resto = movimento medio delle altre uscite; delta = mossa − resto; giorni
dal MFE < 0 = prima del massimo; cattura = mossa / MFE dell'operazione. BTC 2018–20 dal frame lungo, poi frame del tool (stesse
operazioni). Valore = dato del giorno prima del segnale (due giorni prima dell'esecuzione).

| Fonte | uscite (IS / OOS) | prima / dopo il MFE | giorni dal MFE (mediana) | cattura mediana | MFE già visto all'uscita | mossa / resto (mediane) | delta > 0 | somma delta | long | short |
|---|---|---|---|---|---|---|---|---|---|---|
| FLOW | 18 (7 / 11) | 11 / 7 | −5 (da −117 a +56) | 0,61 | 85% | +22,9% / +14,0% | 14/18 | +151,7 | 7/11, +64,4 | 7/7, +87,3 |
| DVOL | 10 (2 / 8) | 4 / 5 (1 nel giorno) | 0 | 0,72 | 99% | +30,2% / +17,8% | 8/10 | +77,9 | 4/6, +13,5 | 4/4, +64,4 |
| MVRV | 10 (6 / 4) | 9 / 0 (1 nel giorno) | −14 | 0,53 | 62% | +22,9% / +25,9% | 5/10 | −118,2 | 1/5, −171,8 | 4/5, +53,6 |
| OI | 6 (0 / 6) | 3 / 3 | +1 | 0,52 | 94% | +23,4% / +17,1% | 5/6 | +39,5 | 4/5, +30,1 | 1/1, +9,4 |
| LIQ | 14 (0 / 14) | 10 / 4 | −13 | 0,61 | 87% | +23,8% / +14,1% | 9/14 | +87,7 | 4/9, −0,1 | 5/5, +87,8 |

Lettura: **nessuna fonte individua il massimo**. La metà esce in media al 52–72% del MFE dell'operazione; DVOL è la più vicina ai
massimi (volatilità implicita estrema = fine del movimento: cattura 0,72, 4 uscite su 10 entro 3 giorni dal MFE), FLOW e LIQ escono
sparse (da quattro mesi prima a due mesi dopo), MVRV sempre in anticipo. Sui long con uscita "distribuzione" (vicino al massimo) la
metà venduta prima costa: FLOW −12,8 (ETH 12/2023), LIQ −14,7 e −11,3 (11/2023), DVOL −16,2 e −21,9 (03/2024). Sui long LIQ è nulla
(−0,1 su 9 uscite) e DVOL quasi (+13,5 su 6): il loro vantaggio è tutto short.

**FLOW** (flusso dei 3 exchange contro da 14 giorni; valore = media a 3 giorni ritardata, soglia 0)
| Asset · lato · ingresso | metà il (giorni) | mossa | MFE prima → totale (data) | giorni dal MFE | cattura | resto (uscita) | delta | flusso |
|---|---|---|---|---|---|---|---|---|
| BTC short 22/10/18 | 09/02/19 (110) | +44,3% | +52,1 → +52,1% (15/12/18) | +56 | 0,85 | +30,9% (02/04/19 trail) | +13,5 | +0,32 (pf14z del frame) |
| BTC long 04/05/20 | 28/07/20 (85) | +23,8% | +28,0 → +36,2% (02/08/20) | −5 | 0,66 | +24,2% (03/08/20 dist) | −0,5 | −1,84 |
| BTC long 02/08/21 | 19/09/21 (48) | +20,9% | +32,7 → +32,7% (07/09/21) | +12 | 0,64 | +8,1% (27/09/21 ema) | +12,9 | −0,12 |
| BTC long 04/10/21 | 03/11/21 (30) | +30,9% | +38,9 → +40,5% (08/11/21) | −5 | 0,76 | +31,0% (08/11/21 dist) | −0,1 | −2,10 |
| BTC short 03/01/22 | 08/02/22 (36) | +7,1% | +30,3 → +30,3% (24/01/22) | +15 | 0,23 | +0,8% (28/03/22 ema) | +6,3 | +2,51 |
| BTC short 15/08/22 | 25/09/22 (41) | +22,0% | +25,3 → +36,3% (21/11/22) | −57 | 0,61 | +13,9% (16/01/23 ema) | +8,0 | +0,44 |
| BTC long 23/01/23 | 18/03/23 (54) | +20,4% | +22,1 → +39,9% (13/07/23) | −117 | 0,51 | +14,2% (17/08/23 trail) | +6,2 | −0,31 |
| BTC long 23/09/24 | 11/12/24 (79) | +51,6% | +63,6 → +72,2% (20/01/25) | −40 | 0,72 | +34,0% (26/02/25 trail) | +17,7 | −0,65 |
| BTC long 28/04/25 | 14/06/25 (47) | +12,9% | +19,3 → +34,5% (06/10/25) | −114 | 0,37 | +11,6% (10/10/25 trail) | +1,3 | −0,62 |
| BTC short 01/12/25 | 02/03/26 (91) | +27,1% | +33,5 → +33,5% (06/02/26) | +24 | 0,81 | +12,8% (27/04/26 ema) | +14,3 | +0,73 |
| BTC short 25/05/26 | 24/07/26 (60) | +15,4% | +24,9 → +24,9% (01/07/26) | +23 | 0,62 | +4,8% (20/08/26 trail) | +10,6 | +1,00 |
| ETH long 09/08/21 | 02/09/21 (24) | +26,8% | +27,4 → +33,6% (03/09/21) | −1 | 0,80 | +30,9% (06/09/21 dist) | −4,1 | −0,64 |
| ETH long 23/01/23 | 05/05/23 (102) | +15,1% | +31,5 → +31,5% (16/04/23) | +19 | 0,48 | +7,5% (12/06/23 ema) | +7,6 | −1,17 |
| ETH long 30/10/23 | 01/12/23 (32) | +14,1% | +18,9 → +36,1% (28/12/23) | −27 | 0,39 | +26,9% (01/01/24 dist) | −12,8 | −0,87 |
| ETH long 11/11/24 | 01/12/24 (20) | +16,1% | +17,3 → +28,9% (16/12/24) | −15 | 0,56 | −6,9% (13/01/25 trail) | +23,0 | −1,44 |
| ETH short 03/02/25 | 04/03/25 (29) | +25,0% | +27,6 → +51,7% (09/04/25) | −36 | 0,48 | +14,1% (09/05/25 trail) | +10,8 | +0,44 |
| ETH long 14/07/25 | 09/08/25 (26) | +34,6% | +36,8 → +66,6% (24/08/25) | −15 | 0,52 | +21,5% (10/10/25 trail) | +13,2 | −0,89 |
| ETH short 04/05/26 | 02/07/26 (59) | +30,6% | +35,1 → +35,1% (06/06/26) | +26 | 0,87 | +6,8% (19/08/26 trail) | +23,8 | +0,13 |

**DVOL** (sopra il 90° percentile a 365 giorni; valore / soglia) — BTC short 15/08/22: 11/11/22, +27,4% contro +13,9% (114,7 / 89,4) ·
BTC long 23/10/23: 29/12/23, +41,6% contro +40,7% (64,3 / 60,2) · BTC long 12/02/24: 01/03/24, +26,3% contro +42,5% (67,8 / 60,2) ·
BTC short 01/12/25: 06/02/26, +30,2% contro +12,8% (53,5 / 53,2; nel giorno del MFE) · ETH short 08/08/22: 30/08/22, +8,5% contro
−4,1% (117,5 / 112,1) · ETH long 30/10/23: 29/12/23, +30,3% contro +26,9% (67,0 / 66,9) · ETH long 22/01/24: 01/03/24, +35,7% contro
+57,5% (68,2 / 64,4) · ETH long 11/11/24: 24/12/24, +7,3% contro −6,9% (78,5 / 75,8) · ETH short 03/02/25: 11/03/25, +34,9% contro
+14,1% (78,0 / 75,7) · ETH long 14/07/25: 27/08/25, +54,5% contro +21,5% (74,6 / 74,2).

**MVRV** (long in euforia sopra il 90°, short in capitolazione sotto il 10° a 1.460 giorni) — BTC short 22/10/18: 26/11/18, +37,8%
contro +30,9% (0,793 < 0,837) · **BTC long 14/12/20: 21/12/20, +22,1% contro +71,8%** (2,907 > 2,858) · **BTC long 01/02/21: 06/02/21,
+15,5% contro +73,1%** (3,046 > 2,941) · BTC short 15/08/22: 30/08/22, +16,4% contro +13,9% · BTC long 28/04/25: 24/05/25, +14,2% contro
+11,6% · **ETH long 08/03/21: 16/04/21, +45,3% contro +107,1%** · ETH long 09/08/21: 03/09/21, +25,4% contro +30,9% · ETH short
03/02/25: 08/04/25, +45,8% contro +14,1% · ETH short 04/05/26: 05/06/26, +23,6% contro +6,8% · ETH short 09/11/26 (aperta): 15/11/26,
+16,7% contro +20,9% al 24/11. Conferma la lezione 125: l'euforia arriva all'inizio dei rally (long 1/5, −172 punti).

**OI** (calo a 3 giorni sotto il 5° percentile con prezzo contro; solo OOS) — BTC long 12/02/24: 09/03/24, +40,8% contro +42,5%
(−9,3% / −9,2%) · BTC long 23/09/24: 06/02/25, +51,7% contro +34,0% (−10,3% / −7,1%) · BTC long 28/04/25: 14/06/25, +12,9% contro +11,6% ·
BTC short 01/12/25: 10/02/26, +22,2% contro +12,8% (−14,4% / −7,1%) · ETH long 11/11/24: 23/12/24, +2,9% contro −6,9% · ETH long
14/07/25: 25/07/25, +24,5% contro +21,5%.

**LIQ** (liquidazioni del proprio lato ≥ 5 × mediana a 90 giorni; solo OOS; M$ / soglia) — BTC short 15/08/22: 13/01/23, +22,3% contro
+13,9% (18,1 / 11,5) · BTC long 23/01/23: 24/03/23, +24,4% contro +14,2% (40,3 / 32,0) · BTC long 23/10/23: 16/11/23, +26,0% contro
+40,7% (57,9 / 27,2) · BTC long 12/02/24: 07/03/24, +36,5% contro +42,5% (69,7 / 44,8) · BTC long 23/09/24: 14/11/24, +41,9% contro
+34,0% (57,8 / 46,2) · BTC long 28/04/25: 25/05/25, +14,7% contro +11,6% (102,8 / 96,6) · BTC short 01/12/25: 08/02/26, +23,2% contro
+12,8% (109,6 / 78,4) · BTC short 25/05/26: 07/06/26, +20,8% contro +4,8% (91,9 / 77,2) · ETH long 30/10/23: 11/11/23, +15,5% contro
+26,9% · ETH long 22/01/24: 07/03/24, +55,1% contro +57,5% · ETH long 11/11/24: 11/12/24, +13,8% contro −6,9% (121,8 / 52,4) · ETH
short 03/02/25: 11/04/25, +46,8% contro +14,1% · ETH long 14/07/25: 03/08/25, +14,0% contro +21,5% · ETH short 04/05/26: 09/06/26,
+27,1% contro +6,8%.

## Verifica a mano (numpy sui file grezzi, senza `regole.py`): una uscita per fonte, tutte OK
- **DVOL** · BTC long entrato il 23/10/2023 a 30.022,45: DVOL del 27/12/2023 = 64,35; 90° percentile delle 365 chiusure precedenti
  (27/12/2022 → 26/12/2023) = 60,16 → sopra. Miglior chiusura al 28/12 = 44.170,99 (+47,1% ≥ +15%). Segnale alla chiusura del 28/12,
  eseguito all'apertura del 29/12: 42.563,76 × (1 − 0,1%) = 42.521,20 = prezzo registrato dal motore.
- **FLOW** · BTC long del 23/01/2023 (22.728,73): flusso dei 3 exchange negativo 14 giorni su 14 fino al 17/03/2023 (da −2,58 a −0,31);
  guadagno in chiusura +20,5%; apertura del 18/03 27.395,13 × 0,999 = 27.367,73 = motore.
- **OI** · BTC long del 12/02/2024 (48.348,30): OI del 07/03/2024 10,061 Md$ / 66.823 = 150.567 BTC contro 165.936 tre giorni prima =
  −9,26%; 5° percentile delle 365 variazioni precedenti −9,25% → sotto (di 0,01 punti); prezzo a 3 giorni −2,1% (contro il long);
  apertura del 09/03 68.124,20 × 0,999 = 68.056,08 = motore.
- **LIQ** · BTC short del 15/08/2022 (24.280,94): liquidazioni short dell'11/01/2023 Binance 4,1 + Bybit 2,4 + OKX 11,5 = 18,1 M$;
  mediana dei 78 giorni disponibili 2,30 M$ × 5 = 11,5 M$ → sopra; apertura del 13/01 18.846,62 × 1,001 = 18.865,47 = motore.
- **MVRV** · BTC long del 28/04/2025 (93.843,04): MVRV del 22/05/2025 2,4191 contro 90° percentile a 1.460 giorni 2,4097 → euforia;
  guadagno in chiusura +19,0%; apertura del 24/05 107.318,30 × 0,999 = 107.210,98 = motore.

## Oggi · posizioni aperte (solo informativo: nessuna regola è passata, lo studio non indica alcuna azione)
Dati oltre il 24/11: prezzi da `data/spot.csv` e `data/eth_spot.csv` (fino al 02/12) e chiusura perp Binance di Coinalyze per il 03/12;
MVRV BTC da `data/mvrv.csv` (02/12; uguale al file dello studio nei 1.822 giorni comuni); DVOL del 03/12 letto dall'API pubblica
Deribit (non salvato nel repo; coincide con il file nei 372 giorni comuni). Il 04/12 è incompleto e non è usato.

| Fonte | BTC short (ingresso 16/11 a 65.286; chiusura 03/12 52.825 = +19,1%; +15% in chiusura raggiunto il 03/12) | ETH short (ingresso 09/11 a 2.125; chiusura 03/12 1.614 = +24,1%; +15% dal 14/11) |
|---|---|---|
| FLOW | flusso −0,32, a favore; 0 giorni contro su 14 → **nessun segnale** | flusso −0,19, a favore; 0 su 14 → **nessun segnale** |
| OI | OI in monete a 3 giorni +8,6% (soglia −6,2%), prezzo a favore → **nessun segnale** | +5,7% (soglia −6,4%) → **nessun segnale** |
| LIQ | liquidazioni short del 03/12 148,6 M$ ≥ 83,7 M$ → **segnale alla chiusura di oggi**, metà all'apertura del 05/12 (nello stesso giorno liquidazioni long 551 M$: è un giorno di crollo a favore) | 61,8 M$ contro 78,1 M$ → **nessun segnale** |
| DVOL | 03/12: 74,1 contro 90° percentile 53,6 → **segnale alla chiusura di oggi**, metà all'apertura del 05/12 (file del repo fermo al 26/11: 52,4 contro 53,4, nessun segnale) | 03/12: 73,3 contro 73,4 → **nessun segnale** per 0,1 punti (oggi, parziale, 85,7) |
| MVRV | 1,116 (02/12) sotto 1,202: capitolazione dal 19/11; con il +15% raggiunto il 03/12 → **metà all'apertura di oggi 04/12** (~52.800) | 0,844 (26/11) sotto 0,905: **metà già chiusa il 15/11 a 1.771,05 (+16,7%)**; il resto è a +24,1% |

Stop −20% dall'ingresso: BTC 78.343, ETH 2.550. Tre fonti su cinque (LIQ, DVOL, MVRV) direbbero "metà" sullo short di BTC fra oggi e
domani, dopo un giorno da −10%; FLOW e OI no. Su ETH solo MVRV (già scattata il 15/11).

## Dubbi sul motore e sui criteri (segnalati, non corretti)
1. `giudica` · "la regola agisce" = `op_toccate`, che conta anche gli stop di F0: OI e LIQ risultano "attive in IS" pur con zero uscite
   dati. Qui non cambia l'esito (d cade comunque), ma la condizione "agisce sia in IS sia in OOS" non è verificata per le regole dati.
2. `giudica` · `rapporto` è arrotondato a 3 decimali prima del confronto con 0,90: BTC IS di OI e LIQ (= solo F0) vale 0,8996 e passa
   come 0,900 (stesso dubbio di note_F0).
3. b, d, g sono dominati da F0 per ogni variante F4: DD di BTC 2018 / IS −40,1% contro −37,3% e restituzione di ETH IS 83% contro 39%
   (mediana di 4–5 operazioni) vengono dallo stop −20% con rientro. Con F0 dentro nessuna regola dati può passare d e g.
4. Il ΔDD in OOS (+3,5 / +4,3 / +3,9) è lo stesso per tutte le fonti: viene da F0 sulle operazioni aperte "da flat" il 01/01/2023, che
   nella storia continua non esistono (dubbio 2 di note_F0). Le regole dati da sole non cambiano il DD in OOS.
5. DVOL: l'ultimo giorno del file (27/11, 8 ore) non viene scartato in `_segnali` come per Coinalyze; oggi è innocuo (frame al 24/11).
6. LIQ: un exchange senza dato viene contato come zero (`vuoto_zero`), più una decina di giorni a zero su Bybit/OKX: il totale è
   sottostimato in quei giorni (può solo far perdere un segnale e abbassare di poco la mediana). La mediana parte con 60 giorni su 90
   (l'uscita del 13/01/2023 usa 78 giorni).
7. LIQ non guarda la direzione del prezzo: scatta anche nei giorni di forte movimento a favore (03/12/2026). È un limite della
   definizione preregistrata, non del codice.
8. FLOW: prima del 15/07/2020 (BTC) e del 31/01/2021 (ETH) usa il pf14z del frame; alla giunzione i 14 giorni mescolano due serie
   (uscita del 28/07/2020). Dichiarato nel PREREG.
9. Esecuzione: dato di t−1, segnale alla chiusura di t, ordine all'apertura di t+1 (due giorni dopo il dato): prudente; dal vivo si
   potrebbe agire un giorno prima, non testato.
10. Placebo: in OOS la mediana del placebo è molto sopra W3.2 per tutte le fonti; il confronto variante-contro-W3.2 in OOS non dice
    nulla sui dati, lo dice solo il p. In IS il placebo non è previsto: l'effetto "vendere metà dopo +15%" in IS è misurato solo dalle
    famiglie F1/F3.

## Testo proposto per la lezione (parte F4)
Uscite parziali informate dai dati su W3.2 (metà una volta dopo +15%; flusso perp dei 3 exchange contro da 14 giorni, DVOL sopra il
90° percentile, MVRV in euforia/capitolazione, calo dell'open interest, liquidazioni del proprio lato; con lo stop −20%): 0/3
promuovibili passano, OI e liquidazioni (dati dal 10/2022, solo OOS) nemmeno. Il capitale non scende (insieme dal 2021: flusso 155,6k
contro 124,4k $, liquidazioni 140,8k, DVOL 133,3k, OI 132,6k; MVRV 110,6k), ma il placebo spiega perché: metà venduta in un giorno a
caso dopo +15% porta il CAGR/DD dell'insieme 2023–26 da 1,13 a 1,5–1,7, e nessuna fonte batte il proprio placebo (p 0,08 il flusso,
0,39–0,63 le altre). Nel 2023–26 W3.2 ha restituito il 62–73% del guadagno massimo (e sugli short di tutto lo storico la metà venduta
ha fatto meglio del resto in 21 uscite su 22, con qualunque fonte): conta vendere una metà, non quando. Nessuna fonte riduce il drawdown (il ΔDD in OOS
è lo stop −20% su operazioni d'inizio periodo) né individua il massimo (uscita al 52–72% del guadagno massimo; DVOL la più vicina,
MVRV sempre in anticipo: l'euforia costa −172 punti su 5 long, conferma della lezione 125). Open interest e liquidazioni reali dei 3
exchange non aggiungono nulla a un giorno a caso (p 0,45 e 0,62). Unica osservazione da tenere su carta: il flusso contro per 14–21
giorni (più lento = meglio; vicini coerenti; +22/+35% di capitale da solo su tutti i campioni interi), non significativa e da
riprovare solo con una preregistrazione nuova che la confronti con "metà a tempo" (famiglie F1/F3), non con W3.2.
