# Lavori in corso · indice per la ripresa (aggiornato 04/12/2026 18:15 UTC)

Se la sessione si è fermata (limite d'uso, compattazione), riparti da qui: per ogni lavoro leggi il file di stato e prosegui
dalla "Prossima azione". Prima cosa: `git status` (file non committati = lavoro di agenti rimasto a metà) e controllo degli
agenti ancora vivi; un agente fermo si riprende con un messaggio o si rilancia con lo stesso incarico.

| Lavoro | File di stato | A che punto |
|---|---|---|
| Controllo complessivo dei numeri (priorità 1) | stato/STATO-controllo-04-12.md | sei rapporti consegnati (stato/controllo/C1–C6.md); corretti e pubblicati: opzioni, scadenze, VIX in punti, workflow, riepilogo Telegram, livelli toccati in giornata; agenti al lavoro: Scanner (radar/scanner.py), pagina blocco A (template), Wallet/Profilo blocco B; elenco in stato/controllo/CORREZIONI-PAGINA.md, avanzamento in stato/controllo/AVANZAMENTO-A.md e -B.md |
| Capitale impostabile in Oggi/Posizioni | stato/STATO-capitale-04-12.md | fatto e salvato sul ramo di lavoro (c325b2f), suite verde, immagini mandate all'utente; NON pubblicato: uscirà insieme alle correzioni della pagina (stesso file), dopo la correzione dei contratti interi delle opzioni (voce A21) |
| Wallet seguiti (Hyperliquid) | stato/STATO-wallet-seguiti-04-12.md | ricostruzione, analisi, anteprime e ricerca dei simili fatte (e253e9d); in attesa delle decisioni dell'utente (quali 2 simili, variante A/B) |
| Strategia di uscita | stato/STATO-uscite-04-12.md | studio concluso; tre decisioni dell'utente aperte |

Regole sempre valide: risposte in italiano; W3.2 non si tocca senza ok; niente pubblicazione senza test che riproduce, suite
verde, render 400/1280, deploy e verifica; mai committare file che un agente sta ancora scrivendo; nessun avviso Telegram nuovo.
