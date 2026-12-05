# Funding e flussi letti ora per ora · verifica dal 2021 (E2, 05/12/2026)

Solo indicatore di contesto: W3.2 (`radar/weekly.py`) non cambia; capitale, trade, DD e WR della strategia restano quelli del report.
Soglie scritte prima in `PREREG.md`. Script: `scarica.py` (archivio pubblico Binance: pagamenti 8h, indice di premio 1h,
klines perp 1h 2021), `analisi.py` (verifica preregistrata → `risultati.csv`, `settimane.csv`, `output.txt`),
`esplorativa.py` (fuori PREREG), `anteprima_dati.py` (dati veri per le anteprime).

## Cosa misura la regola (definizioni esatte di weekly.py)
- **Funding**: pagamento fra long e short sui perpetui ogni 8 ore (00/08/16 UTC), legato al premio del perpetuo sullo spot.
  **Non è il volume.** La regola usa la media lun–dom della somma giornaliera dei 3 pagamenti (fund7).
- **Flusso**: volume, acquisti a mercato meno vendite a mercato sui perp Binance su 14 giorni, in z-score a 180 giorni (pf14z);
  la regola legge la media di gio–ven–sab (`live_flow`).
- Distribuzione: long se fund7 > 0,0009 (0,09%/giorno) e flusso < 0; short se fund7 < −0,0003 e flusso > 0.

## Risultati (308 settimane, 10/01/2021 → 29/11/2026; errori = settimane in cui la stima sbaglia la condizione di domenica)
| Punto di controllo | Giornaliera (persistenza) | Giornaliera (proiezione) | **Oraria (tasso istantaneo)** | Placebo | Oraria, tasso perfetto* |
|---|---|---|---|---|---|
| mer 12 UTC | 13 | 5 | 10 | 16 | 6 |
| gio 12 | 10 | 4 | **12** | 14 | 6 |
| ven 12 | 6 | 5 | **5** | 4 | 4 |
| sab 12 | 4 | 4 | **3** | 6 | 0 |
| sab 20 | 4 | 4 | 1 | 5 | 0 |
| dom 12 | 2 | 1 | 3 | 2 | 0 |
*Controllo dell'approssimazione (pagamento vero del periodo in corso), non realizzabile dal vivo.

- Per periodo (gio/ven/sab 12): 2021–23 giornaliera 3/4/3 contro oraria 9/5/3; 2024–oggi 1/1/1 contro 3/0/0.
- Segno del flusso a giovedì: errori 35 → 25 con le ore di oggi (placebo 31); a venerdì 18 → 7 (placebo 11): sul flusso le ore aiutano.
- Errore medio su fund7 (×1e-5): a giovedì 7,0 giornaliera contro 9,1 oraria: il tasso "orario" è la previsione del prossimo
  pagamento e oscilla; proiettarlo su tutta la settimana è più rumoroso della media di ieri.
- Rarità: condizione vera 17 domeniche su 308 (16 long, 1 short); con posizione aperta 4 (le 4 uscite per distribuzione dei trade
  W3). Nel 91% delle 185 settimane in posizione il funding era sotto metà soglia; il flusso era contrario alla posizione in 119.
  Il funding è il vincolo che decide; il flusso è "a metà" quasi sempre.
- Esplorativa (non preregistrata): proiettare con la media degli ultimi 3 pagamenti (24 ore) dà 4/4/2/1/1/0 errori
  (mer→dom) ed errore medio più basso ovunque (gio 6,0); migliore in entrambi i periodi a ven/sab, ma su 1–3 settimane.
- Ricostruzione del funding dal premio 1h: errore medio 2,8e-5 per pagamento (p95 9,6e-5); 6 punti senza dati di premio (2021–23).

## Verdetto (soglie del PREREG)
**La lettura oraria non aggiunge informazione utile sulla decisione.** Gio: 12 errori contro 4 (peggio); ven: 5 contro 5; sab: 3
contro 4 (−1 settimana, sotto il minimo di 3). Criterio 1 fallito → l'indicatore si fa solo come spiegazione/contesto.
Per la card: stima di domenica con la media degli ultimi 3 pagamenti (8 ore di granularità, non 1 ora) e flusso con le ore di oggi;
frase "lontana" nella grande maggioranza delle settimane, ed è corretto così.

Limite pratico dal vivo: le ore perp di Binance arrivano dall'archivio con ~1 giorno di ritardo (in `data/taker_1h.csv` l'ultima
ora perp è 01/12 23:00 contro 03/12 07:00 per lo spot); il flusso di oggi in tempo reale c'è solo da Coinalyze (`cz_daily.csv`,
volumi identici a Binance), che dipende dalla chiave da rigenerare (H1).

## Lezione proposta per RESEARCH.md
"Funding e flussi ora per ora · 05/12 (research/funding_flussi/, PREREG) · SOLO CONTESTO. Il funding non è volume: si paga ogni
8 ore e il valore orario è solo la previsione del prossimo pagamento. Dal 2021 (308 settimane) la stima a metà settimana della
distribuzione domenicale non migliora con la lettura oraria (giovedì 12 errori contro 4 della giornaliera, venerdì 5 contro 5,
sabato 3 contro 4); le ore aiutano solo sul segno del flusso (venerdì 18 → 7 errori), che decide poco perché il funding è sotto metà
soglia nel 91% delle settimane in posizione. Per mostrarlo: media degli ultimi 3 pagamenti, non il tasso istantaneo."
