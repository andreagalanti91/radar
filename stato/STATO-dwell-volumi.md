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
- «Livelli Dwell» PUBBLICATO in Infraday (sì dell'utente, 01/01/2027), verificato sul sito a 400 e 1280 px.
- Diario delle operazioni Dwell (richiesta dell'utente): Excel da research/dwell_2026/diario.py, 871 operazioni 2018-2026; riquadro «Diario» pronto sul worktree del sito (radar/diario_dwell.py),
  NON pubblicato: serve il sì dopo l'anteprima. Dal vivo al 01/01/2027: Infraday 0 operazioni (dal 26/12), Rottura parte il 02/01. Le operazioni personali dell'utente non vanno mai nel repository.
- «Diario» PUBBLICATO in Infraday (sì dell'utente, 01/01/2027), verificato sul sito a 400 e 1280 px.
- Grafico, tasto «Dwell formula» (richiesta dell'utente): radar/pages/grafico_famiglie.js, prove in tests/test_mappa_dwell.py (classe Grafico). PUBBLICATO (sì dell'utente, 01/01/2027), verificato sul sito a 400 e 1280 px.
- Grafico: tolti i «Dwell Levels» su richiesta dell'utente (01/01/2027), resta solo «Dwell formula», acceso all'avvio. Avvisi, Infraday e dati dei Dwell Levels invariati. Le 4 linee dell'utente non si disegnano più al prezzo esatto: la formula ne ha una entro lo 0,3%.
- DIFETTO trovato (01/01/2027, research/dwell_parita): il conto su carta di Infraday usa stop dall'ingresso e obiettivo sul livello; avvisi e backtest usano stop oltre il livello e obiettivo 0,1% prima. Corretto con il sì dell'utente (01/01/2027): motore del sito = studio su 528 operazioni; il LONG aperto passa a obiettivo 49.370 e stop 47.954. Operazione aperta: LONG 48.732,6.
- Diario: operazione aperta con obiettivo, stop, scadenza e risultato dal vivo (01/01/2027, autonomia data dall'utente); avviso Infraday: aggiunta la chiusura dopo 10 giorni.
- Studio dwell_cavalca (lezione 199): gestione «metà al livello, stop in pari, resto a correre» non passa. Indizio da decidere con l'utente: segnare gli avvisi Infraday contro la media a 50 giorni.
- Studio dwell_chiusura (lezione 200): al livello dopo si chiude; si tiene una parte solo se l'ora chiude oltre. Da decidere con l'utente: avviso Telegram «chiudi / tieni».
