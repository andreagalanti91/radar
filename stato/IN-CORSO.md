# Lavori in corso · indice per la ripresa (aggiornato 05/12/2026 09:30 UTC)

Se la sessione si è fermata (limite d'uso, compattazione), riparti da qui: per ogni lavoro leggi il file di stato e prosegui
dalla "Prossima azione". Prima cosa: `git status` (file non committati = lavoro di agenti rimasto a metà) e controllo degli
agenti ancora vivi; un agente fermo si riprende con un messaggio o si rilancia con lo stesso incarico.

| Lavoro | File di stato | A che punto |
|---|---|---|
| Controllo complessivo dei numeri (priorità 1) | stato/STATO-controllo-04-12.md | pubblicati e verificati anche: Scanner (ricalcolato alle 22:49 UTC), messaggio di uscita e avviso ETH, anti-duplicato degli avvisi tecnici; sul ramo di lavoro: formato dell'allarme, pulizia dello stato; agenti UI al lavoro: blocco A (template, `a083a78721545e058`) e blocco B (Wallet e Profilo, `a671088a3e94356fc`), ripresi alle 22:38 UTC dopo il limite d'uso; poi unione completa, pubblicazione unica della pagina, rilancio di un controllo, elenco finale |
| Capitale impostabile in Oggi/Posizioni | stato/STATO-capitale-04-12.md | fatto e salvato sul ramo di lavoro (c325b2f), suite verde, immagini mandate all'utente; NON pubblicato: uscirà insieme alle correzioni della pagina (stesso file), dopo la correzione dei contratti interi delle opzioni (voce A21) |
| Wallet seguiti (Hyperliquid) | stato/STATO-wallet-seguiti-04-12.md | due simili scelti con i filtri 9 e 10 (834e90f); in attesa delle scelte dell'utente sulle anteprime (variante A/B, menu, sequenza, frasi) |
| Strategia di uscita | stato/STATO-uscite-04-12.md | studio concluso; tre decisioni dell'utente aperte |

Regole sempre valide: risposte in italiano; W3.2 non si tocca senza ok; niente pubblicazione senza test che riproduce, suite
verde, render 400/1280, deploy e verifica; mai committare file che un agente sta ancora scrivendo; nessun avviso Telegram nuovo.

**05/12 09:30 UTC.** Controllo: blocco Python, workflow, Wallet e Profilo salvato (397f944, suite 945 verde, non ancora
pubblicato); template in correzione (radar-ui `a083a78721545e058`: R1 G1 popup delle uscite con capitale, M1–M4, R2 M3, lievi).
Prossima azione: alla consegna del template suite completa, commit, unione nel ramo pubblicato, giro, verifica sul sito, elenco
finale. Decisioni chieste all'utente in `stato/DECISIONI-05-12.md` (A–H): l'utente ha detto «procedi con tutte le task».


**05/12 ~16:00 UTC.** Pubblicati e verificati: controllo (blocchi A/B), C/D/E1/E2/B3/O1, backup (BACKUP.md, script),
«Scarica i miei dati». Livelli sotto il prezzo: commit 787175f (suite 1083), in pubblicazione. In corso con agenti:
Wallet seguiti in produzione (stato/STATO-wallet-seguiti-04-12.md, variante B) e B2 registro sulla carta
(stato/STATO-uscite-carta.md). Utente: ok resoconto del lunedì (nuovo testo da incollare lui), backup lo legge, chiave
Coinalyze e calcolo fiscale lasciati così. Prossima azione: alla consegna di ciascun agente suite su copia pulita, commit,
pubblicazione, verifica sul sito; infine stati a COMPLETATO e pausa della ripresa oraria.

**05/12 ~17:50 UTC · CHIUSURA.** Pubblicati e verificati sul sito: livelli sotto il prezzo, Wallet seguiti, B2, ritocchi, «stesso
numero». Nessun lavoro aperto lato tool. In attesa solo dell'utente: backup sul suo computer (BACKUP.md), testo del resoconto del
lunedì da incollare. Controllo orario di ripresa da disattivare.
