# PREREG · Swing con insieme di canali Donchian · 21/12/2026

**Richiesta dell'utente:** «ottimizza la strategia per renderla profittevole nello swing trading; apprendi nozioni online e backtesta con BTC».
**Scelta di metodo:** nessun parametro si cerca sui nostri dati. Si prende una regola già pubblicata, con i suoi numeri, e si misura cosa ha
fatto dopo la fine del campione degli autori. W3.2 non cambia.

**Fonte:** Zarattini, Pagani, Barbon, «Catching Crypto Trends», Swiss Finance Institute 25-80 (testo completo letto il 21/12). Campione degli
autori 01/01/2015–19/03/2025. L'articolo dichiara per BTC, senza costi: CAGR 30%, volatilità 17%, Sharpe 1,58, calo 19%, alfa 14%, beta 0,17
(il MAR stampato, 0,88, non torna con 30/19).

## Regola (fissata dagli autori)
Per n in {5,10,20,30,60,90,150,250,360} giorni, sulle chiusure giornaliere UTC: entra long se la chiusura è il massimo delle ultime n (oggi
compreso); esci alla prima chiusura ≤ stop; stop di domani = max(stop, punto medio fra massimo e minimo delle ultime n chiusure). Peso =
min(25% / volatilità annua a 90 giorni, 2) se in posizione. Portafoglio = media dei 9 modelli. Solo long. Ribilanciamento per volatilità solo
se il peso cambia più del 20% (letto come scarto relativo: l'articolo non lo precisa); entrate e uscite sempre.
**Nostra esecuzione:** decisione alla chiusura, esecuzione all'apertura successiva; costo 0,20% per lato su BTC/ETH, 0,30% sulle alt; liquidità
a rendimento zero. Per la sola riproduzione dell'articolo: rendimento chiusura-chiusura del giorno dopo, senza costi.

## Test primari (Holm, m = 3; p a una coda; errori standard Newey-West a 20 giorni)
- **A** alfa annuo di BTC+ETH (50/50) contro gli stessi due asset tenuti, dal 20/03/2025 al 20/12/2026: fuori campione vero.
- **B** alfa dell'indice a pesi uguali delle alt (universo «tutte» di uscite_ideali, delistate comprese) contro le stesse alt tenute, 20/03/2025 →
  24/11/2026.
- **C** alfa di BTC+ETH dopo aver tolto W3.2 e il compra-e-tieni, 11/01/2021 → 20/12/2026: aggiunge qualcosa alla W3.2?

**Potenza (volatilità ~17% annua, 80%, α 0,05 prima di Holm):** alfa minimo visibile A ≈ 32% annuo, B ≈ 15–20%, C ≈ 17%. A quindi quasi certamente non
sarà significativo: conta come segno, non come prova.

## Verdetti
- **PASSA:** C con Holm < 0,05; alfa C positivo nel 2021–23 e nel 2024–26 e con costi doppi; A e B positivi; CAGR/calo di BTC+ETH ≥ compra-e-tieni e ≥
  T40 (long sopra SMA 40 settimane) dal 2021 e dopo la pubblicazione.
- **DA OSSERVARE SULLA CARTA:** C positivo con t > 1; A positivo; CAGR/calo ≥ compra-e-tieni e T40 dal 2021.
- **RESPINTA:** altrimenti. Nessun esito autorizza capitale reale o modifiche a W3.2.

## Riportato, non decide
Riproduzione dell'articolo (scarto atteso entro 3 punti di CAGR e 0,2 di Sharpe; se fallisce lo studio si ferma); BTC per anno; operazioni l'anno e durata;
miscela 50/50 con W3.2; vicini: volatilità 15% e 40%, solo n 5–30, solo n 90–360, esecuzione un giorno dopo, costi doppi, senza i 3 mesi migliori.
**Già visto:** BTC ed ETH 2018–2026 sono stati usati in decine di studi; so che dal 10/2025 al 12/2026 BTC è sceso molto. La regola però non è scelta da noi.
**Limiti:** liquidità delle alt misurata sull'intero periodo (lieve sguardo al futuro); la media di 9 modelli è una regola di tendenza: condivide con
W3.2 gran parte dell'esposizione. **Attesa:** meno rendimento e meno calo di BTC; probabilità di PASSA ~5%, di osservazione ~35%.

## Prima della fase 2 (nessun esito dopo il 19/03/2025 visto)
- Riproduzione riuscita su dati nostri (01/2015–19/03/2025, senza costi): CAGR 29,2%, volatilità 16,5%, Sharpe 1,63, calo 19,1%, alfa 13,7%, beta 0,17.
- Test sintetici: nessuno sguardo al futuro; falsi positivi 7% al livello 5% su 200 serie senza effetto.
- Dati: ramo pubblicato 12f69803, impronta spot 9eb496365146, eth_spot 2d60905ccde6.
