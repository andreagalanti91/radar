# PREREG · Funding e flussi dei futures letti ora per ora (E2, 05/12/2026)

Scritto prima di eseguire qualsiasi calcolo. Solo indicatore informativo: W3.2 (`radar/weekly.py`) non cambia.

## Domanda
A metà settimana, una lettura ORARIA di funding e flusso perp stima meglio di quella GIORNALIERA se domenica la condizione di
distribuzione di W3.2 sarà attiva?

## Definizioni (identiche a weekly.py, sola lettura)
- fund7 domenica = media del funding giornaliero (somma dei 3 pagamenti 00/08/16 UTC) da lunedì a domenica.
- flow domenica = live_flow = media di pf14z di giovedì, venerdì, sabato (pf14z = z-score a 180 giorni del flusso perp a 14 giorni).
- dist_long = fund7 > 0,0009 e flow < 0; dist_short = fund7 < −0,0003 e flow > 0. Verità = weekly_bars() sui dati del repository.

## Stimatori (a ogni punto di controllo t)
- **G-pers** (giornaliero, persistenza): condizione calcolata con i soli giorni chiusi fino a ieri (fund7 = ultimi 7 giorni
  chiusi, flow = media pf14z degli ultimi 3 giorni chiusi).
- **G-proj** (giornaliero, proiezione): fund7 della settimana = giorni chiusi da lunedì a ieri + giorni mancanti al funding
  medio di ieri; flow = giorni Gio–Sab già chiusi + i mancanti al pf14z di ieri.
- **O-proj** (orario, proiezione): come G-proj, ma con i pagamenti già avvenuti oggi e il tasso previsto in corso (ricostruito
  dall'indice di premio orario Binance, formula pubblica) per tutti i pagamenti mancanti; pf14z di oggi stimato con le ore
  già chiuse di oggi (taker perp orari), usato anche per i giorni mancanti.
- **Placebo**: O-proj con le ore di oggi sostituite da quelle dello stesso giorno della settimana prima.

## Punti di controllo (≤ 8 varianti)
mercoledì 12:00, giovedì 12:00, venerdì 12:00, sabato 12:00, sabato 20:00, domenica 12:00 UTC (6).

## Misure
Tutte le settimane dal 04/01/2021 alla fine dei dati (più il sottoinsieme delle settimane con posizione W3 aperta):
errori sulla condizione (dist del lato della posizione; per tutte le settimane dist_long e dist_short), errori su ciascuna
componente (fund7 oltre soglia, segno del flow), errore assoluto medio di fund7. Periodi 2021–23 e 2024–oggi.

## Soglie (decise ora)
"La lettura oraria aggiunge informazione" solo se, nei punti di controllo da giovedì a sabato 12:00:
1. O-proj riduce gli errori sulla condizione di distribuzione di almeno il 25% rispetto al migliore fra G-pers e G-proj
   e di almeno 3 settimane in assoluto;
2. il miglioramento c'è in entrambi i periodi (2021–23 e 2024–oggi);
3. il placebo non ottiene lo stesso miglioramento.
Altrimenti: "non aggiunge informazione utile sulla decisione"; l'indicatore si può fare solo come spiegazione/contesto.
Misura secondaria (non decide): riduzione dell'errore medio su fund7.

Nessun effetto su capitale, trade, DD o WR di W3.2 (indicatore informativo): i numeri della strategia restano quelli del report.
