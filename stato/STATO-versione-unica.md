# STATO · Versione unica (23/12/2026)
Richiesta: «Procedi e se tutto "passa" sostituisci strategie nel tool. Operiamo con la migliore» (sue scelte: conto condiviso e W3.2 + opzioni BTC).
- [x] PREREG, prezzi veri delle opzioni ETH, motore con 6 test, conti e controlli: `research/versione_unica/RISULTATI.md`.
- [x] Esito: 0/3 varianti passano. La migliore resta W3.2 + opzioni BTC 5%. Tool non modificato: la condizione non si è verificata.
- [x] Utente (23/12): ogni strategia ha un capitale suo di 60.000 $, si legge in %. Quindi capitale pieno, niente quota 40%.
- [x] Pronto, non pubblicato: `radar/conto_opzioni.py` (registro `data/conto_opzioni.json`, nasce al primo giro dal giorno chiuso più recente), scheda in Posizioni al posto del conto unico con TRX (che resta solo come registro), Confronto strategie in % su 60.000 $, % in primo piano in Oggi e Posizioni.
- [x] Suite completa verde, test col browser compresi (playwright per Python 1.63.0 in una cartella di prova); render 400/1280 chiaro e scuro.
- [x] Ok dell'utente («Pubblica sul sito»): pubblicato 02ccddc sul ramo del sito, giro 51307555709 riuscito, sito verificato a 400/1280 chiaro e scuro, 0 errori. Conto partito dal 22/12/2026 con 60.000 $.
Da ricordare: a capitale pieno nel test il calo massimo è −21,7%, sotto il −10% per il 26% dei giorni.
