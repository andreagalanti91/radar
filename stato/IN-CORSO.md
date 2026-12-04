# Lavori in corso · indice per la ripresa (aggiornato 04/12/2026 17:40 UTC)

Se la sessione si è fermata (limite d'uso, compattazione), riparti da qui: per ogni lavoro leggi il file di stato e prosegui
dalla "Prossima azione". Prima cosa: `git status` (file non committati = lavoro di agenti rimasto a metà) e controllo degli
agenti ancora vivi; un agente fermo si riprende con un messaggio o si rilancia con lo stesso incarico.

| Lavoro | File di stato | A che punto |
|---|---|---|
| Controllo complessivo dei numeri (priorità 1) | stato/STATO-controllo-04-12.md | sei controllori C1–C6 fermati dal limite d'uso alle 14:40 e ripresi alle 17:40 UTC; rapporti attesi in stato/controllo/C*.md; poi correzioni per gravità |
| Capitale impostabile in Oggi/Posizioni | stato/STATO-capitale-04-12.md | agente UI fermato dal limite e ripreso alle 17:40 UTC (template, profilo, tests/test_capitale.py non committati); poi suite, render, ok dell'utente, pubblicazione |
| Wallet seguiti (Hyperliquid) | stato/STATO-wallet-seguiti-04-12.md | ricostruzione, analisi, anteprime e ricerca dei simili fatte (e253e9d); in attesa delle decisioni dell'utente (quali 2 simili, variante A/B) |
| Strategia di uscita | stato/STATO-uscite-04-12.md | studio concluso; tre decisioni dell'utente aperte |

Regole sempre valide: risposte in italiano; W3.2 non si tocca senza ok; niente pubblicazione senza test che riproduce, suite
verde, render 400/1280, deploy e verifica; mai committare file che un agente sta ancora scrivendo; nessun avviso Telegram nuovo.
