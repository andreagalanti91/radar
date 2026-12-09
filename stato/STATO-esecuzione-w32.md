# STATO · esecuzione di W3.2 (revisione esterna O-C1, O-C2, O-C3) · 09/12/2026

Vincolo: regole e decisioni di W3.2 invariate (segnali, stop, trailing, uscite, rischio 25%, simulate e storico identici al
centesimo). Cambia solo come il piano è comunicato e come si segue l'esecuzione.

## Fatto (agente dati, non committato)
1. Piano (radar/weekly.py, format_event): nozionale in $ come dato principale, quantità «≈ X al prezzo di domenica» da
   ricalcolare (nozionale ÷ prezzo), banda ±0,5 ATRw (in $ e %) oltre la quale si ricalcolano quantità e perdita allo stop
   (l'ingresso non si salta: H4a della Lezione 142 è inerte). Orari «lun gg/mm 00:00 UTC = 01:00 in Italia» (02:00 d'estate).
   weekly.plan e il report non cambiano chiavi (BANDA_ATR in radar/telegram.py).
2. Stop come ordine: «piazza/sposta uno stop-market reduce-only a $X sull'exchange» (spot: stop-market di vendita sulla
   quantità comprata, in spot il reduce-only non esiste) nel segnale, nell'ingresso eseguito, nel segnale in ritardo e nel
   trailing; short: «Margine: isolato ≥ nozionale, leva 1x». «Stop toccato» resta come riserva; tempi del trailing invariati.
3. Conferma di esecuzione (radar/conferme.py, unico avviso nuovo): attesa dopo w_signal, w_exit_next e w_exit per stop/trailing
   inviati; promemoria a 8 e 24 ore dall'apertura di esecuzione, notte 23–07 Europe/Rome, contatore solo a invio confermato;
   chiusa da /entrato, /uscito, /nonentro (nuovo comando del diario, radar/journal.py), posizione del modello chiusa, segnale o
   uscita ritirati. Stato in data/state.json → "conferme".
4. Log del controllo orario dello stop (weekly.stop_check_line): «[intraday] BTC stop controllato: fonte binance, ultima ora
   11:00 UTC, livello 60.631, nessun tocco». Solo log.
5. Registro dell'eccesso short (radar/eccesso_short.py → data/eccesso_short.csv, report["eccesso_short"]): solo annotazione.

## Registro dell'eccesso short (ipotesi della Lezione 141, nessun effetto su W3.2)
| Asset | Short dal | Evento (chiusura) | Definizione | Esecuzione ipotetica (apertura) | Esito |
|---|---|---|---|---|---|
| BTC | 16/11/2026 | 04/12/2026 | A1,5 + B3 | 05/12/2026 a $45.500 | short aperto |
| ETH | 09/11/2026 | 05/12/2026 | B3 | 06/12/2026 a $1.329,78 | short aperto |

Alla chiusura dello short il giro aggiunge prezzo d'uscita di W3.2 e Δlog (vendere metà all'evento contro tenere). Il calcolo
riproduce research/w33_verifica/eventi_short.csv (BTC 2022: Δlog +0,0502; BTC 2026-02: +0,0684; ETH 2022: +0,0580).
Criterio della Lezione 141 per riparlarne: almeno 3 short con evento chiusi dopo il campione d'origine, Δlog > 0 in 2 su 3.

## Da fare (sessione principale)
- Render a 400/1280 della card «segnale» della dashboard (testo della quantità più lungo) prima del deploy.
- Commit di data/eccesso_short.csv con il codice (non data/seguiti/*).
