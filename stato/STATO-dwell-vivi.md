# Livelli Dwell vivi, avvisi e strategia (25/12/2026)
- PUBBLICATO il 25/12 (ada45c6 sul ramo del sito): radar/dwell_vivi.py, radar/dwell_miei.json (46.362, 47.860, 50.647, 52.411), avviso nella sentinella ogni ~20 s (0,3%, riarmo 1%, 24 ore,
  RADAR_DWELL_AVVISI=0 spegne), livelli ricalcolati ogni 15 minuti, tabella e linee nel Grafico, tests/test_dwell_vivi.py (21 test). Suite 2.090 test verdi.
- Gli avvisi partono quando la sentinella ricomincia il ciclo (fino a circa 5 ore dopo). Media attesa 1,8 avvisi al giorno (219 in 121 giorni simulati, massimo 8 in un giorno, versi sbagliati 0).
- Studi conclusi: dwell_strategia2, dwell_copertura (lezione 175), dwell_voto (lezione 176, Excel con i 39 livelli e la strategia). Nessuna strategia promossa.
- Regola dell'utente mostrata al tocco: short da sotto, long da sopra.
- Possibile seguito: prova sulla carta del «voto dei livelli»; studio del solo contesto (corsa, ora, fine settimana) senza livelli.
