# STATO · Balzo BTC/ZEC del 22/12/2026 e sentinella (avvio 22/12, 23:25 ora italiana)
Richieste: capire il balzo, imparare, ricavarne una strategia, backtest su tutti i dati, **rapporto alle 8 del 23/12 (07:00 UTC)**; cicli ogni 2 ore; motore di allarme su book, volumi e perp, nei due versi («fornisci motore e studio»). Niente gengar. Niente pubblicazione né Telegram reale senza un sì.
- Regole: `research/balzo/PREREG.md` (strategie, previsione) e `PREREG-2.md` (sentinella) · motore studio `bal.py`, `run.py`, `sentinella_studio.py` · motore dal vivo `radar/sentinella.py`
- Dati grezzi e raccoglitore del book: `/tmp/claude-0/s/531790966300/scratchpad/balzo/` (`raw/`, `live/*.jsonl` ogni 10 s fino alle 07:20 UTC, `evento.pkl` cronaca)
- Causa (fonti esterne): Anthropic ha pubblicato 222 note di crittografia scritte da Claude, due su Zcash e Bitcoin contro i computer quantistici. Dire nel rapporto che Claude è un prodotto di Anthropic.
- Fatti: ZEC parte 19:50 UTC (602 → 637 in 5 minuti), BTC 20:25 (45.561 → 46.602). OI BTC in monete −3,5% (ricoperture), ZEC −10% e poi risale. Liquidazioni OKX modeste.
**Passi:** 1 scaricamento · 2 `run.py` (blocchi A, B) · 3 `sentinella_studio.py` → `soglie.json` · 4 rivivere il 22/12 con `radar/sentinella.py` · 5 previsione (blocco C) · 6 test e suite · 7 RISULTATI.md, lezione 168, rapporto.
