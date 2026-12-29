# Stato: Infraday semplice, «VAI LONG / VAI SHORT» (29/12/2026)
Richiesta: chiarezza su quando long o short, niente debole/forte, solo l'importante, un avviso «qua vai long, qua vai short». Non aggiungere 44.200 ai livelli dell'utente.
- Fatto: anteprima completa in `stato/anteprima-vai-long-short.patch` (contro il ramo del sito, 717555f): un messaggio per operazione, pagina VAI/ASPETTA, resto in «Storico e dati». Studio attesa: `research/dwell_reazione/attesa.py` (91% degli ingressi con avviso prima, mediana 39 minuti, 90% entro 13 ore).
- Manca: il sì dell'utente; poi test da adattare (test_setup_dwell, test_infraday, test_dwell_vivi, test_geopolitica), suite completa, pubblicazione, verifica.
