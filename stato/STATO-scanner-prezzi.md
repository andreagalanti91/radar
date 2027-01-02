# STATO: prezzi dal vivo e risultati nello Scanner

**Stato: IN CORSO** · avviato il 02/01/2027

## Prompt originale
«Scanner funziona. Nelle operazioni in corso inserisci anche prezzo attuale. Performance di vicinta o perdita / Nuovi ingressi devo capire il prezzo attuale live con % performance. / Nella lista movimenti voglio performance totale e di ogni operazione» (con schermata iPhone dello Scanner › Segnali)

## Decisioni
- Prezzo: OKX perpetual (un'unica richiesta), poi Bitget, poi Binance spot solo se scambiata negli ultimi 15 minuti: il prezzo rapido di Binance è fermo per le coppie sospese (XMR 118,70 contro 386,89 il 02/01/2027).
- Aggiornamento ogni 30 secondi, solo con lo Scanner aperto e la pagina in vista. Senza prezzo dal vivo: chiusura della domenica con la data, mai spacciata per attuale.
- Risultato = movimento del prezzo nel verso della posizione, leva 1x, senza commissioni né funding.
- Totale dei movimenti: media con la stessa somma in ogni operazione aperta dal vivo; quelle già aperte al primo scanner (29/11) a parte.
- Righe blu ai lati: contorno di fuoco del pannello; resta solo con mouse e tastiera.
- Solo interfaccia: nessuna regola di W3.2 cambia.

## Prossima azione
Codice in `radar/dashboard_template.html` (scVivo), test `tests/test_scanner_vivo.py`, render, pubblicazione.
