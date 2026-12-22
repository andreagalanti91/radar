# STATO · Balzo BTC/ZEC del 22/12/2026 e sentinella (avvio 22/12, 23:25 ora italiana)
Richieste: capire il balzo, imparare, ricavarne una strategia, backtest su tutti i dati, **rapporto alle 8 del 23/12 (07:00 UTC)**; cicli ogni 2 ore; motore di allarme su book, volumi e perp, nei due versi («fornisci motore e studio»). Niente gengar. Niente pubblicazione né Telegram reale senza un sì.
- Regole: `research/balzo/PREREG.md` (strategie, previsione) e `PREREG-2.md` (sentinella) · motore studio `bal.py`, `run.py`, `sentinella_studio.py` · motore dal vivo `radar/sentinella.py`
- Dati grezzi e raccoglitore del book: `/tmp/claude-0/s/531790966300/scratchpad/balzo/` (`raw/`, `live/*.jsonl` ogni 10 s fino alle 07:20 UTC, `evento.pkl` cronaca)
- Causa (fonti esterne): Anthropic ha pubblicato 222 note di crittografia scritte da Claude, due su Zcash e Bitcoin contro i computer quantistici. Dire nel rapporto che Claude è un prodotto di Anthropic.
- Fatti: ZEC parte 19:50 UTC (602 → 637 in 5 minuti), BTC 20:25 (45.561 → 46.602). OI BTC in monete −3,5% (ricoperture), ZEC −10% e poi risale. Liquidazioni OKX modeste.
- Risultati completi: `research/balzo/RISULTATI.md`. Lezione 168 scritta (RESEARCH.md, memoria/02-ricerca/INDICE.md).
**Fatto (23:10 UTC):** cicli 1–8 · strategie: nessuna passa · sentinella con punteggio unico, 22 test, suite completa verde (4 parti) · aggancio a `liqsnap.yml` preparato sul ramo di lavoro, **NON pubblicato**.
**Da fare:** (a) `raw/okx_ETH.pkl` e `okx_SOL.pkl` finiti → `fonte_viva.py` per le soglie di ETH e SOL, poi `rivivi.py`; (b) prova dal vivo di stanotte senza invio in `scratchpad/balzo/viva/` (log.txt, eventi.jsonl): riavviarla se è ferma; (c) alle 06:20 UTC rapporto HTML con grafici, esito della notte, domanda: pubblicare la sentinella?
