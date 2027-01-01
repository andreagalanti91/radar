# Stato: strategia Dwell solo BTC (01/01/2027)
- FINITO: research/dwell_volumi (lezione 194), research/dwell_2026 (lezione 195) con Excel Dwell_2026_report.xlsx. Sito, avvisi, livelli e W3.2 invariati.
- CANDIDATA: Infraday + rottura con ordini separati, solo BTC. Serve il sì dell'utente per l'anteprima della rottura «in prova» su Infraday (solo carta).
- IN ATTESA: trascrizione o file del video «Dwell Blocks Explained»: YouTube da qui chiede la verifica anti-robot e non la si aggira.


## 01/01/2027, pomeriggio
- Regola dell'utente salvata in CLAUDE.md: backtest 2026 prima di proporre ogni nuova idea.
- Video «Dwell Blocks Explained» analizzato (file dell'utente): research/dwell_video, lezione 196, 0 promosse; report PDF consegnato in chat.
- «Rottura» in prova nella pagina Infraday: radar/rottura.py sul ramo del sito, data/rottura.json, parte il 02/01/2027 alle 00:00 UTC, niente Telegram. Motore del sito uguale allo studio su
  259 operazioni su 259 (research/dwell_2026/parita_online.py). Da fare: giudicarla dal vivo con almeno 20 operazioni.
- Rottura, avviso Telegram (sì dell'utente, 01/01/2027): uno per operazione, all'entrata, dalla sentinella (RADAR_ROTTURA_AVVISI=0 lo spegne); vale 30 minuti. Misurato in
  research/dwell_2026/ritardo.py: entrando 30 minuti dopo, 2018-26 70.999 $ invece di 71.394; 2026 59.703 invece di 60.267.

## 01/01/2027, sera
- Formula dei livelli Dwell: research/dwell_formula FINITO (lezione 197, RISULTATI.md). Bocciata come segnale, valida come mappa.
- Strumento «Livelli Dwell» per la pagina Infraday pronto sul worktree del sito, NON pubblicato: radar/mappa_dwell.py, renderMappa, tests/test_mappa_dwell.py. Serve il sì dell'utente dopo l'anteprima.
