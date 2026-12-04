# F5 · combinazione stop −20% + prese parziali + protezione · note dell'agente F5 (04/12/2026)

File: `run_F5.py` (`python3 run_F5.py is` → `ris_F5_IS.csv`; poi `python3 run_F5.py tutto` → `ris_F5.csv`, `placebo_F5.csv`).
`regole.py`, `PREREG.md` e i dati non sono stati toccati; nessun commit. Frame congelati al 24/11/2026.
`ris_F5.csv` ha i ruoli variante, vicino (4), rientro_N, senza_f0 e due ruoli descrittivi in più: `componente` (F0, F1 G2 e
F2 +30/−10 ricalcolati per la scomposizione) e `senza_spillo` (BTC 2018 e IS, F5 e F0). Le due corse sono state ripetute: file identici.

## Verdetto
**F5 non passa: degli 8 criteri tiene solo b (f: p 0,82, Holm impossibile); W3.2 resta com'è.** La combinazione scelta in IS costa dal 38% al 66% del capitale
(BTC dal 2018: 83.153 $ contro 242.755 $; BTC dal 2021: 45.725 $ contro 84.820 $; ETH: 24.389 $ contro 39.572 $) per 2,6 punti
di DD sull'insieme (0 su BTC dal 2021). Allo stesso DD, W3.2 a rischio ridotto rende dal 17% al 120% in più (criterio h): qui
proteggere è PEGGIO che rischiare meno (lezione 101 confermata). Placebo p = 0,82: livelli a caso fanno meglio dei livelli scelti.
F5 batte il buy & hold tranne che su BTC OOS (23.435 $ contro 36.062 $) e sull'insieme OOS (39.304 $ contro 50.066 $).

## Scelta in IS (BTC 2018–2022, ETH 2021–2022), scritta prima dell'OOS
`R.scegli_f5(R.scegli_f2()[0])` → **F5 = F0 + [F1 G2] + [F2 scalini +30%/−10%]**.

| Candidato | Ammissibile | Punteggio | Capitale / F0 (BTC · ETH) | ΔDD (BTC · ETH) | ΔRestituzione (BTC · ETH) |
|---|---|---|---|---|---|
| F1 G1 (1/3 a +10, +20) | no | 1,900 | 0,43 · 0,77 | +7,3 · +4,1 | −25,3 · +13,2 |
| **F1 G2 (25% a +10/15/20/30)** | **no** | **2,257** | 0,57 · 0,83 | +7,3 · +4,1 | −4,6 · +31,2 |
| **F2 scalini +30/−10** (scelta di F2) | **sì** | **1,990** | 1,04 · 1,07 | +7,3 · 0,0 | −1,4 · +23,2 |
| F3 33% tutto | no | 2,540 | 0,66 · 1,08 | +6,1 · +4,1 | −6,1 · +45,7 |
| F3 50% tutto | no | 1,347 | 0,87 · 1,02 | +1,9 · +4,1 | −17,8 · +30,9 |
| F3 33% metà | no | 1,317 | 0,63 · 0,84 | +5,4 · +2,5 | −10,8 · +3,5 |
| F3 50% metà | no | 1,233 | 0,86 · 0,83 | +5,3 · +2,1 | −7,6 · 0,0 |

Perché: la griglia si sceglie per solo punteggio (PREREG §6) e G2 batte G1; fra le protezioni l'unica ammissibile è F2 +30/−10
(le quattro F3 perdono più del 10% di capitale contro F0 su almeno un campione). F2: 6 configurazioni ammissibili su 8, 5 stabili;
+30/−10 ha il punteggio più alto fra le stabili (+15/−10 ha 2,33 ma nessuno dei suoi due vicini è ammissibile).

## Tre cose da segnalare (non corrette)
1. **La combinazione scelta è degenere: la protezione non può mai scattare.** G2 chiude l'ultimo quarto al TOCCO di +30%; lo
   scalino +30/−10 si arma solo con una CHIUSURA a +30%, cioè dopo. Uscite "scal" di F5: 0 su tutti i campioni; l'equity di F5
   è identica al centesimo a F1 G2 (scarto 0,00 $). `scegli_f5` sceglie griglia e protezione separatamente e non ne controlla
   l'interazione. F5 è quindi F1 G2 con un altro nome: fra i 14 p di Holm c'è un doppione. Scalini attivi solo in due vicini
   (griglia ×1,25: 4–6 uscite "scal" per campione; scalini +20/−10: 1–3).
2. **La "restituzione mediana" è meccanica.** Ogni operazione chiusa dalla griglia segna 37,6% = (30 − 18,75) / 30, perché il
   guadagno massimo smette di essere misurato alla presa di +30% (W3.2 continua fino a +40/+70%). Il criterio b passa su questo
   numero (ΔRestituzione +24/+35 punti), non su denaro conservato. La griglia G2 è stata scelta in IS per lo stesso motivo.
3. **L'OOS "da flat" crea un'operazione che nella storia continua non esiste**: short del 02/01/2023 (W3.2 −18,2% BTC, −14,5%
   ETH). Il DD di W3.2 in BTC OOS (−27,0%) nasce lì; lo stop −20% la taglia (+395 $ e +457 $). Il ΔDD di F5 in BTC OOS (+5,8) e
   parte di quello dell'insieme OOS (+6,0) vengono da qui: sul BTC continuo dal 2021 il ΔDD è −0,1.
4. **Secondo spillo Binance, non dichiarato nel PREREG**: lo stop −20% dell'08/01/2018 scatta nel giorno d'ingresso su un minimo
   di 12.812 $ presente in una sola candela di 4 ore (minimi delle candele vicine 14.238–14.551 $). Effetto piccolo: senza lo
   spillo lo stesso livello (12.988 $) viene toccato l'11/01 (minimo 11.400 $). Da controllare su un'altra borsa.

## Tabella completa (10.000 $ a 1x per asset, costi inclusi; insieme = 20.000 $)
| Campione | Regola | Capitale | CAGR | DD giorn. | CAGR/DD | Op. | WR | Perdita peggiore | Restituz. | F5/W3.2 | W3.2 ridotto allo stesso DD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC dal 2018 | W3.2 | 242.755 | 43,1% | −37,3% | 1,157 | 23 | 78,3% | −25,1% | 50,9% | | |
| | **F5** | **83.153** | 26,9% | −32,8% | 0,820 | 41 | 63,4% | −14,6% | 37,6% | 0,34 | R 0,200 → 182.587 |
| | Buy & hold | 43.492 | 18,0% | −81,2% | 0,221 | | | | | | |
| BTC dal 2021 | W3.2 | 84.820 | 43,7% | −21,1% | 2,069 | 14 | 92,9% | −4,1% | 61,7% | | |
| | **F5** | **45.725** | 29,4% | −21,2% | 1,386 | 24 | 70,8% | −14,6% | 37,6% | 0,54 | DD non migliora |
| | Buy & hold | 20.624 | 13,1% | −76,6% | 0,171 | | | | | | |
| ETH dal 2021 | W3.2 | 39.572 | 26,4% | −27,5% | 0,960 | 15 | 60,0% | −21,4% | 72,7% | | |
| | **F5** | **24.389** | 16,4% | −23,2% | 0,709 | 23 | 60,9% | −19,0% | 37,6% | 0,62 | R 0,205 → 34.754 |
| | Buy & hold | 13.355 | 5,1% | −79,3% | 0,064 | | | | | | |
| Insieme 2021 | W3.2 | 124.392 | 36,5% | −20,2% | 1,810 | 29 | 75,9% | −21,4% | 64,3% | | |
| | **F5** | **70.114** | 23,8% | −17,6% | 1,354 | 47 | 66,0% | −19,0% | 37,6% | 0,56 | R 0,210 → 104.172 |
| | Buy & hold | 33.980 | 9,5% | −76,8% | 0,123 | | | | | | |
| BTC IS 2018–22 | W3.2 | 65.568 | 45,7% | −37,3% | 1,226 | 14 | 71,4% | −25,1% | 33,0% | | |
| | **F5** | **33.675** | 27,5% | −32,8% | 0,839 | 26 | 61,5% | −12,5% | 37,6% | 0,51 | R 0,200 → 55.511 |
| | Buy & hold | 12.025 | 3,8% | −81,2% | 0,046 | | | | | | |
| ETH IS 2021–22 | W3.2 | 19.628 | 40,9% | −17,8% | 2,297 | 5 | 60,0% | −5,5% | 38,6% | | |
| | **F5** | **14.750** | 21,8% | −15,3% | 1,423 | 9 | 66,7% | −5,5% | 52,2% | 0,75 | R 0,210 → 17.981 |
| | Buy & hold | 9.508 | −2,5% | −79,3% | −0,032 | | | | | | |
| BTC OOS 2023→ | W3.2 | 33.046 | 35,9% | −27,0% | 1,328 | 10 | 80,0% | −18,2% | 61,9% | | |
| | **F5** | **23.435** | 24,4% | −21,2% | 1,152 | 16 | 62,5% | −14,6% | 37,6% | 0,71 | R 0,190 → 29.641 |
| | Buy & hold | 36.062 | 39,0% | −53,0% | 0,736 | | | | | | |
| ETH OOS 2023→ | W3.2 | 18.890 | 17,7% | −27,5% | 0,644 | 11 | 63,6% | −21,4% | 72,7% | | |
| | **F5** | **15.868** | 12,6% | −23,2% | 0,543 | 15 | 60,0% | −19,0% | 37,6% | 0,84 | R 0,205 → 18.565 |
| | Buy & hold | 14.004 | 9,0% | −67,6% | 0,134 | | | | | | |
| Insieme OOS | W3.2 | 51.936 | 27,8% | −24,5% | 1,134 | 21 | 71,4% | −21,4% | 65,4% | | |
| | **F5** | **39.304** | 18,9% | −18,5% | 1,024 | 31 | 61,3% | −19,0% | 37,6% | 0,76 | R 0,185 → 47.087 |
| | Buy & hold | 50.066 | 26,6% | −57,6% | 0,461 | | | | | | |

## Criteri a–h (`R.giudica`)
| | Esito | Dettaglio |
|---|---|---|
| a capitale ≥ 90% | NO | 34% / 54% / 62% / 56% |
| b protezione | sì | DD +4,5 su BTC 2018 e +4,3 su ETH; BTC 2021 e insieme solo per la restituzione meccanica (nota 2) |
| c perdita peggiore | NO | BTC dal 2021: −14,6% contro −4,1% (rientro del 17/04/2023 a 30.335 $ dopo la chiusura a +30%) |
| d IS e OOS | NO | rapporto 0,51 / 0,75 / 0,71 / 0,84 / 0,76; restituzione peggiore in ETH IS (−13,6 punti) |
| e vicini | NO | nessun vicino tiene il 90%: insieme 2021 0,56–0,62, OOS 0,72–0,80 |
| f placebo | NO | CAGR/DD insieme OOS: F5 1,024 · W3.2 1,134 · mediana placebo 1,211 · p 0,821 (soglia Holm 0,0036); F0 da solo 1,441: anche i livelli a caso peggiorano lo stop da solo |
| g senza l'episodio migliore | NO | BTC 2018 59.304 contro 141.561 · BTC 2021 35.604 contro 55.730 · ETH 17.017 contro 22.681 |
| h contro W3.2 a rischio ridotto | NO | perde ovunque il DD migliori (colonna a destra della tabella) |

## Scomposizione fra i tre pezzi (capitale finale e DD, un pezzo alla volta)
| Campione | W3.2 | + stop −20% (F0) | + prese G2 | + scalini +30/−10 | Scalini da soli con F0 (descrittivo) |
|---|---|---|---|---|---|
| BTC dal 2018 | 242.755 · −37,3% | 218.383 · −40,1% (−24.372 $) | 83.153 · −32,8% (−135.230 $) | 83.153 (0 $) | 167.319 · −32,8% |
| BTC dal 2021 | 84.820 · −21,1% | 84.820 · −21,1% (0 $, mai scattato) | 45.725 · −21,2% (−39.095 $) | 45.725 (0 $) | 61.966 · −27,7% |
| ETH dal 2021 | 39.572 · −27,5% | 37.164 · −29,7% (−2.408 $) | 24.389 · −23,2% (−12.775 $) | 24.389 (0 $) | 40.253 · −29,7% |
| Insieme 2021 | 124.392 · −20,2% | 121.984 · −21,4% | 70.114 · −17,6% (−51.870 $) | 70.114 (0 $) | 102.219 · −21,5% |
| Insieme OOS | 51.936 · −24,5% | 55.148 · −20,6% (+3.212 $) | 39.304 · −18,5% (−15.844 $) | 39.304 (0 $) | 45.520 · −22,0% |

- **Stop −20%**: costa poco e non protegge (DD peggiore fino a 2,8 punti sul periodo intero: dopo lo stop si rientra e si perde di
  nuovo, 08/01 e 15/01/2018: −12,5% e −9,8%). In OOS il guadagno di BTC è tutto l'operazione artificiale della nota 3; su ETH
  metà (+457 $ su +885 $; il resto è lo stop reale del 05/07/2024). Senza lo spillo del 15/10/2018: F0
  244.082 $ (1,005 di W3.2), F5 94.327 $ con DD −26,7% (rapporto 0,39): il verdetto non cambia.
- **Prese G2**: tutto il costo. Ogni tendenza oltre +30% incassa in media +18,6% invece di +40/+73%; poi il rientro compra più in
  alto con uno stop nuovo. Operazioni in più rispetto a W3.2 (rientri dopo un'uscita totale anticipata): BTC dal 2021 10 (4 in
  utile, media −1,7%, peggiore −14,6%); ETH 8 (3 in utile, media +0,6%, peggiore −17,3%); BTC dal 2018 18 (9 in utile, media +1,1%).
- **Scalini**: zero dentro F5 (nota 1).

## Sensibilità
| | BTC 2018 | BTC 2021 | ETH 2021 | Insieme 2021 | Insieme OOS |
|---|---|---|---|---|---|
| F5 rientro A (primario) | 83.153 · −32,8% | 45.725 · −21,2% | 24.389 · −23,2% | 70.114 · −17,6% | 39.304 · −18,5% |
| F5 rientro N | 75.822 · −25,5% | 56.983 · −13,5% | 24.353 · −23,2% | 81.337 · −12,7% | 47.400 · −18,5% |
| W3.2 ridotto al DD del rientro N | 89.473 (R 0,140) | 42.722 (R 0,145) | 34.754 (R 0,205) | 65.633 (R 0,140) | 47.087 (R 0,185) |
| F5 senza F0 | 95.272 · −30,4% | 43.689 · −21,2% | 24.942 · −25,4% | 68.632 · −17,3% | 36.493 · −22,4% |
| Vicino griglia ×0,75 | 66.636 · −32,8% | 47.834 · −21,2% | 24.225 · −26,1% | 72.058 · −15,0% | 38.655 · −18,7% |
| Vicino griglia ×1,25 (scalini attivi) | 88.406 · −32,8% | 50.874 · −22,5% | 25.855 · −28,8% | 76.729 · −16,5% | 41.681 · −20,6% |
| Vicino scalini +20/−10 | 89.266 · −32,8% | 50.753 · −21,2% | 21.074 · −26,3% | 71.828 · −17,3% | 37.412 · −18,5% |
| Vicino scalini +30/−15 | identico a F5 (inerte) | | | | |

Rientro N (nessun nuovo ingresso fino alla fine dell'operazione originale): è l'unico caso in cui le prese battono il rischio
ridotto allo stesso DD, e solo dal 2021 (BTC 56.983 contro 42.722; insieme 81.337 contro 65.633; OOS pari); perde su BTC dal
2018 (75.822 contro 89.473), ETH (24.353 contro 34.754) e in IS (BTC 23.058 contro 35.902). Resta al 31–67% del capitale di
W3.2 sul periodo intero (91% sull'insieme OOS); criteri a, d, g, h non passati. È una sensibilità, non una variante: qualsiasi seguito richiede una nuova preregistrazione.

## Differenze più grandi operazione per operazione
Rendimento sul capitale del tratto (dall'ingresso di W3.2 all'ingresso successivo, rientri compresi); $ a pari capitale = capitale
di W3.2 all'inizio dell'operazione.

| Campione | Operazione W3.2 | W3.2 | F5 | Differenza | Cosa succede |
|---|---|---|---|---|---|
| BTC dal 2018 | long 22/10/2023 | +40,5% | +13,9% | −18.094 $ | chiusa a +30% il 02/12; rientro a 43.833 $ perde 3,8% |
| BTC dal 2018 | short 24/05/2026 | +5,7% | +12,7% | +15.384 $ | tre prese in 10 giorni, poi W3.2 restituisce quasi tutto |
| BTC dal 2018 | long 11/02/2024 | +42,2% | +29,1% | −12.544 $ | chiusa a +30% in 16 giorni; rientro a 63.177 $ |
| BTC dal 2018 | long 27/04/2025 | +11,3% | +5,3% | −10.673 $ | rientro a 117.382 $ perde 11,0% |
| BTC dal 2018 | long 23/08/2026 | −4,1% | −0,7% | +8.066 $ | una presa a +10% prima dell'uscita EMA |
| BTC dal 2018 | long 22/01/2023 | +13,3% | +0,3% | −7.803 $ | rientro a 30.335 $ perde 14,6% |
| BTC dal 2018 | long 31/01/2021 | +52,1% | +28,4% | −6.798 $ | chiusa a +30% in 7 giorni (W3.2 +73% di prezzo) |
| BTC dal 2021 | stesse operazioni, base 10.000 $ | | | −6.322 · +5.375 · −4.383 · −3.729 · +2.818 · −2.727 · −2.377 $ | 5 tratti meglio, 9 peggio; somma −12.628 $ |
| ETH dal 2021 | long 21/01/2024 | +57,3% | +30,8% | −6.302 $ | chiusa a +30%, rientro +10,5% |
| ETH dal 2021 | long 10/11/2024 | −5,7% | +7,4% | +3.843 $ | tre prese prima del trailing |
| ETH dal 2021 | long 07/03/2021 | +74,5% | +43,3% | −3.115 $ | tre chiusure a +30% di fila non bastano contro +107% di prezzo |
| ETH dal 2021 | long 29/10/2023 | +26,6% | +14,4% | −2.303 $ | |
| ETH dal 2021 | long 22/01/2023 | +5,1% | −6,7% | −2.111 $ | rientro a 2.121 $ perde 17,3% |
| ETH dal 2021 | long 02/06/2024 | −21,4% | −19,0% | +896 $ | unico caso utile dello stop −20% su ETH (l'altro, 29/10/2022, costa 635 $) |

F5 aiuta quando l'operazione arriva a +10/+25% e torna indietro (5–8 tratti per campione); costa su ogni tendenza lunga.
Somma a pari capitale: BTC dal 2018 −44.602 $ (8 meglio, 13 peggio), BTC dal 2021 −12.628 $, ETH −9.815 $ (6 meglio, 8 peggio).

## Verifica a mano (due operazioni complete, senza il motore)
- BTC long, segnale 31/01/2021: ingresso 01/02 a 33.092,97 × 1,001 = 33.126,06 $, esposizione 0,7163 (7.163 $ su 10.000). Prese:
  03/02 a 36.402,23 (livello 36.438,67, massimo 37.662,63), 04/02 a 38.056,88, 06/02 a 39.711,52, 08/02 a 43.020,82 (massimo
  46.794,45). Stop mai vicini (−20% = 26.500,85; minimo 32.296,16). Incassi netti 175,14 + 264,50 + 353,86 + 532,58 − 7,16 di
  commissione d'ingresso = +1.318,93 $ → 11.318,93 $ (+13,189%). Motore: 11.318,93 $, +13,189%. W3.2 sulla stessa: +52,2%.
- ETH short, segnale 18/09/2022 (perp, con funding): ingresso 1.333,18 $, esposizione 0,3424; presa 25% il 13/10 a 1.201,06
  (livello 1.199,86, minimo 1.190,00); stop −20% il 29/10 a 1.601,41 (livello 1.599,81, massimo 1.663,06) sul 75%. A mano −4,314%,
  capitale 14.518,99 $; motore −4,314%, 14.518,99 $.

## Come si applicherebbe oggi (solo informativo; prezzi fino al 02/12/2026)
| | BTC short da 65.286 $ | ETH short da 2.125 $ |
|---|---|---|
| Prese già scattate | +10% a 58.757 $ (20/11), +15% a 55.493 $ (21/11): metà chiusa | +10% a 1.912,50 $ (13/11), +15% a 1.806,25 $ (14/11), +20% a 1.700,00 $ (20/11): tre quarti chiusi |
| Prese ancora aperte | +20% a 52.229 $, +30% a 45.700 $ (chiude tutto) | +30% a 1.487,50 $ (chiude tutto) |
| Minimo dal 25/11 | 57.300 $: nessuna nuova presa | 1.603 $: nessuna nuova presa |
| Stop −20% | 78.343 $ | 2.550 $ |
| Stop in vigore | trailing W3.2 75.764 $ (più stretto del −20%) | trailing W3.2 2.310,60 $ al 24/11 (più stretto del −20%) |
| Stop protetto (scalini) | non esiste: si armerebbe a 52.229 $ solo con una chiusura sotto 45.700 $, dove la posizione è già chiusa | idem: a 1.700 $ solo dopo una chiusura sotto 1.487,50 $ |
| Risultato al 24/11 | F5 +10,0% · W3.2 +8,0% | F5 +13,3% · W3.2 +16,9% |

## Lezione proposta per RESEARCH.md
Combinare stop −20%, prese parziali e stop a scalini scegliendo i pezzi uno alla volta in IS non funziona: la scelta produce 25%
a +10/15/20/30% con scalini +30/−10 che non possono mai scattare (la griglia chiude prima); il risultato è la sola griglia: BTC dal
2021 45,7k $ contro 84,8k $ con lo stesso DD (insieme 70k contro 124k), BTC dal 2018 83k contro 243k. W3.2 a rischio ridotto allo
stesso DD rende di più ovunque (+17/+120%). Due avvertenze di metodo: la "restituzione del guadagno massimo" premia qualsiasi uscita anticipata perché smette di
misurare il massimo; una funzione di scelta per componenti deve controllare che i componenti possano agire insieme.
