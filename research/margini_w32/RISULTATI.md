# Margini di miglioramento di W3.2 · RISULTATI (09/12/2026)

PREREG e codice committati prima dell'esecuzione (990ea42). Esecuzione: `python3 research/margini_w32/esegui.py` (6 min 57 s,
controllo d'identità superato: 60 controlli reali + 16 sintetici), sul codice del commit senza modifiche. Dati: BTC ed ETH
congelati al 07/12/2026 (w33_verifica), Bitstamp 2011–2017 per H6. Output completo: `risultati.txt`; CSV: `tabella.csv`,
`finestre.csv`, `trade_cambiati.csv`, `vicini.csv`, `griglia.csv`, `placebo.csv`, `h6_eventi.csv`, `verdetti.csv`.
MAR = CAGR / |DD giornaliero|. I conteggi "trade" comprendono la posizione aperta (BTC dal 2018: 22 chiusi + 1 aperto).

## Verdetto
**Nessuna delle 8 varianti passa: W3.2 resta com'è.** 5 respinte, 3 inerti su BTC; l'eccesso short fuori campione ha un solo
evento chiuso e resta ipotesi. Non c'è nessuna variante "non respinta" con un effetto da riportare su BTC.

| | Variante | Verdetto | Criteri falliti | Trade cambiati BTC / ETH |
|---|---|---|---|---|
| H1 | banda ±0,2 sul flusso | **RESPINTA** | C1 C2 C3 C4 C5 C6 (p 0,78) | 5 / 3 |
| H2a | soglie di distribuzione dimezzate | **RESPINTA** | C1 (2024+ peggiora), C3 (vicino ×0,4 sotto W3.2), C5 (ETH) | 6 / 5 |
| H2b | distribuzione su `funding_z` ±2 | **RESPINTA** | C1 C2 C3 C4 C5 | 7 / 7 |
| H3a | trailing con ATRw della miglior chiusura | **RESPINTA** | C1 C2 C3 C4 C5 | 3 / 4 |
| H3b | trailing con ATRw dell'ingresso | **RESPINTA** | C1 C2 C3 C4 C5 | 7 / 6 |
| H4a | salta l'ingresso oltre 0,5 ATRw (8 h) | **INERTE** su BTC | nessun ingresso saltato a 8 h | 0 / 1 |
| H4b | stop iniziale dal prezzo eseguito (8 h) | **INERTE** | storico identico | 0 / 0 |
| H5 | rischio dimezzato dopo 2 stop | **INERTE** su BTC | mai 2 stop consecutivi in perdita dal 2018 | 0 / 1 |
| H6 | eccesso short fuori campione | **campione insufficiente: resta ipotesi** | 1 evento chiuso (servono ≥ 6) | – |

Riproduzione: il numero dichiarato dalla revisione per le soglie dimezzate (299.641 $, MAR 1,38) è **riprodotto** (299.557 $,
MAR 1,381).

## Tabella comparativa (10.000 $, costi inclusi; capitale · CAGR · DD · MAR · trade · WR)
| | BTC dal 2018 | BTC dal 2021 | ETH da 09/2019 | ETH dal 2021 |
|---|---|---|---|---|
| **W3.2** | 284.575 · 45,5% · −37,3% · 1,22 · 23 · 78% | 99.396 · 47,3% · −21,1% · 2,24 · 14 · 93% | 58.902 · 27,6% · −27,5% · 1,00 · 16 · 63% | 42.704 · 27,7% · −27,5% · 1,01 · 15 · 60% |
| Buy & hold | 34.510 · 14,9% · −81,2% · 0,18 | 16.365 · 8,7% · −76,6% · 0,11 | 83.960 · 34,0% · −79,3% · 0,43 | 19.555 · 12,0% · −79,3% · 0,15 |
| H1 | 171.829 · 37,5% · −37,3% · 1,01 · 23 · 74% | 75.417 · 40,6% · −21,1% · 1,92 · 14 · 86% | 51.773 · 25,4% · −27,5% · 0,92 · 16 · 63% | 37.536 · 25,0% · −27,5% · 0,91 · 15 · 60% |
| H2a | 299.557 · 46,3% · −33,5% · 1,38 · 25 · 72% | 100.498 · 47,5% · −21,6% · 2,20 · 15 · 87% | 44.109 · 22,7% · −40,4% · 0,56 · 17 · 65% | 31.979 · 21,7% · −40,4% · 0,54 · 16 · 63% |
| H2b | 254.402 · 43,7% · −45,4% · 0,96 · 24 · 71% | 97.653 · 46,8% · −21,6% · 2,17 · 16 · 81% | 37.600 · 20,0% · −40,4% · 0,50 · 18 · 56% | 24.336 · 16,2% · −40,4% · 0,40 · 17 · 53% |
| H3a | 260.193 · 44,0% · −37,3% · 1,18 · 23 · 78% | 95.686 · 46,3% · −21,9% · 2,12 · 14 · 93% | 53.354 · 25,9% · −29,2% · 0,89 · 16 · 63% | 38.682 · 25,6% · −29,2% · 0,88 · 15 · 60% |
| H3b | 254.488 · 43,7% · −32,2% · 1,36 · 23 · 78% | 86.580 · 43,9% · −21,6% · 2,03 · 14 · 93% | 54.695 · 26,3% · −28,4% · 0,93 · 16 · 56% | 39.654 · 26,1% · −28,4% · 0,92 · 15 · 53% |
| H5 | identica a W3.2 | identica | 56.547 · 26,9% · −27,4% · 0,98 · 16 · 63% | 40.997 · 26,9% · −27,4% · 0,98 · 15 · 60% |
| W3.2 a 8 h di ritardo | 304.252 · 46,6% · −36,9% · 1,26 · 23 · 78% | 101.655 · 47,8% · −21,3% · 2,25 · 14 · 93% | 62.357 · 28,6% · −29,3% · 0,98 · 16 · 63% | 45.150 · 28,9% · −29,3% · 0,99 · 15 · 60% |
| H4a (8 h) | identica a W3.2 a 8 h | identica | 61.971 · 28,5% · −27,5% · 1,04 · 16 · 63% | 44.870 · 28,8% · −27,5% · 1,05 · 15 · 60% |
| H4b (8 h) | identica a W3.2 a 8 h | identica | identica | identica |
| W3.2 + eccesso short (in campione, lezione 141) | 331.939 · 48,0% · −37,3% · 1,29 | 113.152 · 50,5% · −21,1% · 2,39 | 63.480 · 29,0% · −27,5% · 1,05 | 46.023 · 29,3% · −27,5% · 1,07 |

## Criteri per variante (BTC dal 2018)
| | C1 finestre 2018–20 / 2021–23 / 2024+ | C2 senza il migliore | C3 vicini (MAR) | C4 celle battute | C5 ETH (MAR, DD) | C6 placebo | C8 pari DD |
|---|---|---|---|---|---|---|---|
| H1 | peggiora / peggiora / uguale | NO (0,99 → 0,86) | 0,1: 1,23 · 0,3: 0,72 → NO | 0/15 | 1,00 → 0,92 NO | p 0,78 NO | n.a. |
| H2a | migliora / migliora / **peggiora** (2,13 → 1,97) | sì (0,99 → 1,13; 1,20 → 1,33) | ×0,4: **1,19** · ×0,6: 1,41 → NO | 15/15 | 1,00 → **0,56**, −27,5 → **−40,4%** NO | p 0,001 (Holm 0,012) sì | sì (46,3% contro 41,7%) |
| H2b | peggiora / migliora / peggiora | NO | 1,5: 0,89 · 2,5: 0,83 → NO | 0/15 | 1,00 → 0,50, −40,4% NO | p 0,003 sì (vedi nota 3) | n.a. |
| H3a | peggiora / uguale / peggiora | NO | 2,0: 0,98 · 3,0: 1,06 → NO | 0/15 | 1,00 → 0,89 NO | non costruibile | n.a. |
| H3b | migliora / peggiora / peggiora | (i) sì, (ii) NO (1,14 → 0,96) | 2,0: 0,95 · 3,0: 1,32 → NO | 3/15 (solo a ritardo 0) | 1,00 → 0,93 NO | non costruibile | sì |
| H4a, H4b, H5 | uguale × 3 | – | – | – | H4a sì · H4b sì · H5 NO (1,00 → 0,98) | – | – |

## Trade che cambiano su BTC (elenco completo, P&L sul capitale; ETH in `trade_cambiati.csv`)
**H1 (5).** Sparisce il long 26/10→23/11/2020 (+40,8%), sostituito una settimana dopo (+33,3%); sparisce il long
14/12/2020→04/01/2021 (+71,5%), sostituito il 21/12 (+44,1%); il long 01/02/2021 esce una settimana dopo (+52,1% → +25,7%);
lo short 03/01/2022 (+1,0%) entra il 10/01 (−6,4%); il long 12/02/2024 esce una settimana dopo (+42,2% → +41,1%). Cinque
su cinque peggiori: aspettare un flusso più deciso ritarda ingressi e uscite buone.
**H2a (6).** Short 16/03/2020 esce prima (−17,9% → −13,6%); long 04/05/2020 esce dopo una settimana (+16,0% → −1,6%) e rientra
il 25/05 (+16,6%); long 02/08/2021 (+4,3% → +11,9%); long 04/10/2021 (+20,9% → +17,5%); long 23/10/2023 (+40,5% → +42,8%);
long 23/09/2024 esce il 02/12 (+30,8% → +47,7%) ma rientra il 06/01/2025 e perde −15,6%.
**H2b (7).** Long 10/02/2020 (−2,6% → −15,2%, da qui il DD −45,4%); il long 26/10/2020 non esce e ingloba il trade di dicembre
(+152% contro +40,8% e +71,5%); 23/10/2023 e 23/09/2024 come H2a; long 28/04/2025 (+11,3% → +26,7%) con rientro il 06/10/2025
(−15,5%); short 01/12/2025 (+11,9% → +17,8%); rientro del 06/01/2025 (−15,6%).
**H3a (3).** Short 15/10/2018 (+16,7% → +10,8%); long 23/01/2023 (+13,3% → +14,1%); short 25/05/2026 (+5,7% → +1,1%).
**H3b (7).** Short 15/10/2018 (+16,7% → +10,8%); long 13/05/2019 (+51,1% → +63,4%: tutto il guadagno di DD viene da qui); long
23/01/2023 (+13,3% → +11,0%); long 12/02/2024 (+42,2% → +22,7%); long 23/09/2024 (+30,8% → +35,6%); long 28/04/2025 (+11,3% →
+15,3%); short 25/05/2026 (+5,7% → +1,4%).
**H4a, H4b, H5: 0.** Su ETH un solo trade ciascuna per H4a e H5 (short 03/02/2025): H4a lo ritarda di una settimana (+7,5% →
+6,8%), H5 lo dimezza (+8,7% → +4,3%).

## Lettura
- **H2a è l'unica con un effetto positivo su BTC** (MAR 1,22 → 1,38, DD −37,3 → −33,5%, +5% di capitale; regge su tutti i 15
  ritardi/slippage, senza il trade migliore e contro il placebo), ma poggia su **6 trade** e non è una regola stabile: su ETH
  è nettamente peggiore (MAR 1,00 → 0,56, DD −40,4%), nel 2024+ peggiora BTC (il rientro del 06/01/2025, −15,6%), e i vicini
  non sono coerenti (×0,4 MAR 1,19, ×0,25 1,03, ×0,75 1,27, ×2 1,15). Uscire prima per distribuzione obbliga a rientrare, e i
  rientri costano. È la conferma che le soglie assolute sono fragili, non che dimezzarle sia meglio.
- **H2b (z-score)** peggiora BTC (DD −45,4%) ed ETH: adattare le soglie non risolve.
- **H1** costa il 40% del capitale finale su BTC (5 trade su 5 peggiori): conferma la lezione 132, bloccare o ritardare un
  ingresso di W3.2 costa. Il margine del flusso non contiene informazione (p 0,78).
- **H3** (ATR congelato): H3b migliora il DD solo grazie al long del 2019 e solo a ritardo 0 (3 celle su 15); con qualsiasi
  ritardo è sotto W3.2. H3a peggiora ovunque. Il trailing con ATR corrente a cricchetto resta il migliore dei tre.
- **H4a** a 8 ore non salta mai un ingresso di BTC. Dove agisce cambia segno: a 12 ore MAR 1,11 → 1,72, a 24 ore 1,49 → 1,37
  (`griglia.csv`); il vicino 0,25 ATRw a 8 ore dà 1,69. È rumore di tempistica su uno o due ingressi (lezione 141), non un
  effetto. **H4b** non cambia nulla nello storico (come dichiarato dalla revisione); resta una regola di buon senso operativo
  per il piano del lunedì, senza prova di backtest in nessuna direzione.
- **H5** non scatta mai su BTC dal 2018 (mai due stop consecutivi in perdita); su ETH scatta una volta e dimezza un trade
  vincente. Non è testabile su questo storico: è una scelta di prudenza, non un miglioramento misurabile.
- **H6.** Su Bitstamp 2012–2017 W3.2 senza flusso apre solo 3 short chiusi (e 28 long): 1 evento (15/01/2015, Δlog +0,040).
  Nel test S (ogni chiusura sotto EMA21w) 2 eventi, uno negativo (31/08/2011, −0,091), media −0,027, p 0,82. Il campione
  fuori origine non esiste in quantità sufficiente: l'ipotesi resta tale e si può verificare solo dal vivo (lezione 141).

## Deviazioni dal PREREG
Nessuna modifica a codice, definizioni, criteri, semi o dati dopo il commit 990ea42; nessuna analisi aggiunta. Limiti dello
script emersi leggendo i risultati (dichiarati, nessun verdetto cambia):
1. **Etichette delle varianti inerti.** Per H4a, H4b e H5 la riga dei verdetti riporta "C1 NO, C2 NO, C4 NO": è un effetto
   meccanico (una variante identica non può "migliorare"), non un fallimento. Il verdetto corretto è INERTE.
2. **C2 (i) quando la struttura dei trade cambia.** Il blocco "senza il trade migliore di W3.2" impedisce solo i nuovi ingressi
   in quell'intervallo: se la variante è già in posizione da prima (H2b, soglie ×2) non toglie nulla alla variante. Per questo
   "soglie raddoppiate senza il migliore" coincide con il valore pieno (240.450 $) e non è confrontabile con l'82.421 $
   dichiarato. H2b fallisce comunque altri quattro criteri.
3. **C6 per H2.** Il placebo (funding ruotato nel tempo) misura se il funding vero batte un funding a caso con le stesse
   soglie, non se la variante batte W3.2: H2b supera C6 pur essendo peggiore di W3.2. C6 è necessario, non sufficiente.
4. **H6, p-value con un evento.** p 0,003 (Holm 0,015) del test P poggia su un solo evento: non ha valore di prova; il criterio
   dei 6 eventi viene prima.
5. **H4, ritardo primario.** La scelta preregistrata delle 8 ore ha reso H4a inerte su BTC; gli effetti a 12 e 24 ore e sul
   vicino 0,25 sono riportati sopra come informazione e non possono cambiare il verdetto.

## Revisione indipendente (09/12/2026): verdetti confermati, motivazioni integrate
Nessun falso negativo: gli 8 verdetti reggono. Diagnostica non preregistrata del revisore (script in scratchpad, non nel repo):
- **H1** con stato a memoria (lettura più fedele di "ingresso > +0,2, mantenimento > −0,2"): h 0,2 208.898 $ MAR 1,09; h 0,1
  320.538 $ MAR 1,27; h 0,3 197.995 $ MAR 0,98 (W3.2 284.575 $, 1,22). Non monotòno, dentro il rumore di tempistica. Tre dei
  migliori long di BTC entrano con flusso debole (0,14–0,24): qualsiasi banda li ritarda.
- **H2a**: tutto il guadagno di MAR viene da un solo trade, lo short del 16/03/2020 che esce una settimana prima (bloccandolo:
  W3.2 1,601, H2a 1,602). Solo lato short: BTC 299.397 $ MAR 1,36, ETH invariato (1 trade per asset). Solo lato long: BTC nullo,
  ETH MAR 0,54 DD −40,4%. C2 non lo vede perché sceglie l'episodio per Δlog di equity e non quello che muove il DD.
  C1 2024+ e C5 condividono l'episodio di gennaio 2025: non sono due prove indipendenti.
- **H3b**: batte W3.2 solo a ritardo 0 (3/15 celle); senza il long di maggio 2019 MAR 0,961 contro 1,140.
- **H4a**: non spenta per errore (a 8 h il massimo è 0,488 ATRw, soglia 0,5); ogni miglioramento ad altre soglie/ritardi coincide
  con il salto dello short del 15/03/2020, a 24 h salta tre long vincenti.
- **H4b**, limite non dichiarato: `best` parte dall'apertura, quindi sotto le 24 h la variante può solo stringere lo stop;
  l'allargamento non è testato. A 24 h costa su un trade (MAR 1,487 → 1,418).
- **H6**, limite non dichiarato: l'evento negativo del test S (31/08/2011) nasce con EMA21 e ATR non formati: è un artefatto,
  non un indizio contrario.
- Nota su W3.2 (rischio, non variante): su ETH la soglia long di distribuzione sta su un picco stretto (×0,8–1,0 MAR 1,00–1,06;
  ×0,75 0,70; ×1,5 0,52).

## Lezione proposta (142)
**Lezione 142** (09/12/2026, research/margini_w32, PREREG 990ea42, 8 varianti + 1 studio di eventi, Holm m = 6): le altre
correzioni proposte dalla revisione esterna non migliorano W3.2: 5 respinte, 3 inerti, 0 passano.
**Isteresi ±0,2 sul flusso: respinta** (BTC dal 2018 284.575 → 171.829 $, MAR 1,22 → 1,01; 5 trade su 5 peggiori; placebo
p 0,78): il margine del flusso non porta informazione e ritardare ingressi buoni costa (conferma 132).
**Soglie di distribuzione dimezzate: respinta**, pur riproducendo il numero della revisione (299.557 $, MAR 1,38, DD −33,5%)
e reggendo su ritardi e placebo: poggia su 6 trade, peggiora nel 2024+ (rientro del 01/2025, −15,6%), i vicini non sono
coerenti (×0,4 sotto W3.2) e su ETH porta il DD da −27,5 a −40,4% (MAR 1,00 → 0,56). **Soglie in z-score: respinta** (BTC DD
−45,4%, ETH MAR 0,50). Uscire prima per distribuzione obbliga a rientrare.
**Trailing con ATR congelato: respinto** (all'ingresso: MAR 1,36 solo a ritardo 0 e solo grazie al long del 2019, sotto W3.2
con ogni ritardo; al miglior prezzo: peggiora ovunque): l'ATR corrente a cricchetto resta.
**Salto dell'ingresso oltre 0,5 ATRw, stop ancorato all'ingresso, rischio dimezzato dopo 2 stop: inerti** sullo storico BTC
(nessun ingresso saltato a 8 ore, nessuno stop spostato, mai due stop consecutivi in perdita dal 2018): sono scelte di
prudenza operativa che il backtest non può né confermare né smentire; il salto dell'ingresso cambia segno con l'ora di
esecuzione (MAR +0,61 a 12 ore, −0,12 a 24 ore), cioè rumore.
**Eccesso short fuori campione: resta ipotesi.** Su Bitstamp 2012–2017 senza flusso ci sono solo 3 short chiusi e 1 evento
(+0,04 log); con la definizione larga 2 eventi, uno negativo. Un campione storico fuori origine non esiste: la verifica è
solo dal vivo (lezione 141). Metodo: un criterio "migliora" va letto solo su varianti che cambiano almeno un trade; un placebo
contro dati ruotati dice che il dato conta, non che la variante batte la regola in uso. **Dalla revisione indipendente:** tutti i "miglioramenti" di DD di questo studio (soglia short dimezzata, salto dell'ingresso, ATR dell'ingresso) passano da uno o due trade (short del 15–16/03/2020, long di maggio 2019). Quando un guadagno di MAR viene dal DD, il controllo "senza il migliore" va fatto togliendo il trade che determina il DD, non quello con il maggior Δlog di equity. Su ETH la soglia long di distribuzione di W3.2 sta su un picco stretto: è un rischio da diagnosticare, non una variante da cercare.
