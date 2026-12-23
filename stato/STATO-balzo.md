# STATO · Balzo BTC/ZEC del 22/12/2026 e sentinella (avvio 22/12, 23:25 ora italiana)
Richieste: capire il balzo, imparare, ricavarne una strategia, backtest su tutti i dati, **rapporto alle 8 del 23/12 (07:00 UTC)**; cicli ogni 2 ore; motore di allarme su book, volumi e perp, nei due versi («fornisci motore e studio»). Niente gengar. Niente pubblicazione né Telegram reale senza un sì.
- Regole: `research/balzo/PREREG.md` (strategie, previsione) e `PREREG-2.md` (sentinella) · motore studio `bal.py`, `run.py`, `sentinella_studio.py` · motore dal vivo `radar/sentinella.py`
- Dati grezzi e raccoglitore del book: `/tmp/claude-0/s/531790966300/scratchpad/balzo/` (`raw/`, `live/*.jsonl` ogni 10 s fino alle 07:20 UTC, `evento.pkl` cronaca)
- Causa (fonti esterne): Anthropic ha pubblicato 222 note di crittografia scritte da Claude, due su Zcash e Bitcoin contro i computer quantistici. Dire nel rapporto che Claude è un prodotto di Anthropic.
- Fatti: ZEC parte 19:50 UTC (602 → 637 in 5 minuti), BTC 20:25 (45.561 → 46.602). OI BTC in monete −3,5% (ricoperture), ZEC −10% e poi risale. Liquidazioni OKX modeste.
- Risultati completi: `research/balzo/RISULTATI.md`. Lezione 168 scritta (RESEARCH.md, memoria/02-ricerca/INDICE.md).
**Fatto (23:10 UTC):** cicli 1–8 · strategie: nessuna passa · sentinella con punteggio unico, 22 test, suite completa verde (4 parti) · aggancio a `liqsnap.yml` preparato sul ramo di lavoro, **NON pubblicato**.
**In corso:** la macchina va in pausa fra un turno e l'altro e chiude i programmi staccati (`viva.sh` è morto alle 23:19 UTC). Quindi motore in prova e raccoglitore si rilanciano a ogni ciclo come attività in background della sessione (113 minuti). I tratti persi si rivivono con `python recupera.py DA A` (UTC): 23:18–00:32 niente da segnalare.
**Ciclo 1 (00:30 UTC):** lettura ogni 20 s = +7% di avvisi, soglie invariate.
**Riavvio macchina 02:10 UTC:** motore e raccoglitore rilanciati 02:11 (118 minuti, fino a ~04:09); i dati fino a 02:10 sono salvi.
**Ciclo 2 (02:30 UTC):** ciclo 9 allarme CONFERMATO su 28 monete nuove (43% contro 3% a caso) · cicli 10–11 «compra lo strappo, tieni 4 ore»: media +0,8% netto ma non supera la prova (2018–20 p 0,06; coi limiti veri +0,8% l'anno). Solo sulla carta, nessuna variante. Rapporto aggiornato.
**Ciclo 3 (04:30 UTC):** ciclo 12 book ogni 10 s: nessun verso · nessun avviso nella notte (massimo 35% della soglia BTC, 62% ZEC; discesa lenta) · corretto: moneta cieca in silenzio se la storia non si scarica all'avvio (3 test nuovi, suite 1.730 verde). Motore in prova (codice corretto, dalle 04:42) fino a ~06:17 UTC, raccoglitore fino a ~06:07. `viva/riassunto.json` già scritto in versione provvisoria: aggiornarlo alle 06:20.
**Da fare:** (a) FATTO 23:19 UTC: soglie di ETH e SOL tarate; (b) cicli 00:30, 02:30, 04:30: controllare la prova dal vivo e l'esito degli avvisi, correggere difetti veri; nessuna nuova strategia sugli stessi dati senza un'ipotesi nuova scritta prima (già 8 cicli: più prove = più falsi positivi); (c) 06:20: scrivere `viva/riassunto.json` = {"testo": …, "eventi": [[ora italiana, moneta, avviso, prezzo, volume, 1 h, 4 h]]}, poi `python rapporto.py USCITA.html CARTELLA_viva`, foto 400/1280 (`scratchpad/balzo/foto.js`), invio all'utente e domanda: pubblicare la sentinella?

**CONSEGNATO (06:15 UTC del 23/12):** rapporto finale `research/balzo/rapporto_balzo_2026-12-23.html`, inviato all'utente. Notte: 0 avvisi, 2.364 letture del book, ciclo 12 confermato sulla notte completa. **In attesa del sì dell'utente** per pubblicare la sentinella (BTC e ZEC, circa un avviso al giorno) su Telegram: prima di farlo suite completa sul ramo del sito, `liqsnap.yml`, verifica del primo giro della catena.

**23/12, richiesta «alert su confluenze anomale, scanner top 50» e «prezzi 1h/4h/1d dal 2018, orderflow in tempo reale»:**
- Ciclo 13 (`PREREG-4.md`, `ciclo13*.py`): fa scattare il punteggio (soglia unica 134,6), le confluenze si elencano; preavviso a prezzo fermo solo registrato.
- `radar/confluenze.py` + `confluenze.json` + 18 test; aggancio in `liqsnap.yml` accanto alla sentinella (`RADAR_CONFLUENZE`, `RADAR_CONFLUENZE_TACE`). **NON pubblicato.** Suite 1.749 verde. Attesi ~1,4 messaggi al giorno (59% dei giorni) + la sentinella su BTC e ZEC ~1.
- Il 22/12 lo scanner non avrebbe scritto: le altre monete erano a 35–50 su 134,6; BTC e ZEC li copre la sentinella.
- Prezzi: `research/storico_prezzi/` (programmi e controlli), file mandati all'utente.
- Orderflow: scambi OKX perp e Binance spot letti dal vivo per 60 s senza buchi; flusso continuo (WebSocket) raggiungibile per Binance spot e Coinbase da qui, OKX WebSocket no.
**In attesa del sì** per pubblicare sentinella e scanner su Telegram.
