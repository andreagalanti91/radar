# STATO · Supporti e resistenze sotto il prezzo
Stato: IN CORSO

## Richiesta originale (05/12/2026)
«Sul grafico vedo resistenze fino a 38 btc, più in basso non è presnte più niente. In base al prezzo calcola supporti e
resistenze. Questa è una parte fondamentale del tool»

## Diagnosi (main, 05/12 ~14:55 UTC)
- Il grafico (`radar/dashboard_template.html` ~1646, `srLevels(px)`) usa `R.livelli.livelli` (`radar/livelli.py`).
- Nel report pubblicato `R.livelli` ha un solo «supporto» (38.555) e nessuna resistenza di struttura; il 42.000 è finito in
  `toccati` (toccato oggi) ed è uscito dalla mappa.
- Il vecchio `R.levels` (`radar/levels.py`) ha supporti 44.490 / 37.024 / 29.364 e resistenze 51.646 / 60.045 / 67.197 / 71.997.
- Con il prezzo vivo ~41–43 k il 44.490 diventa resistenza: sotto il prezzo non resta nulla oltre 38,5 k.

## Esecuzione
- Agente radar-dati: causa nel codice, correzione (≥3 per lato quando la storia li ha, max 5–6, toccati oggi visibili,
  fonte unica per grafico e card), test `tests/test_livelli_struttura.py`, render 400/1280.
- Poi: suite completa su copia pulita, commit, pubblicazione, verifica sul sito.

## Prossima azione
Attendere la consegna dell'agente; rivederla (numeri dei livelli con prezzo 45.500 e 41.300); suite; pubblicazione.
W3.2 non è toccata: i livelli sono solo contesto.
