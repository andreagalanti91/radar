# STATO · Predittore dei setup Dwell (27/12/2026)
Studio: `research/dwell_predittore/` (PREREG.md con tre parti e due aggiunte, tutte scritte prima dei rispettivi risultati).
Richieste dell'utente: backtest di tutte le entrate passate con tutte le fonti, imparare dagli errori, prevedere il prossimo setup, risultati in tabella; modello riaddestrato **ogni giorno**; **pubblicare direttamente**, senza anteprima; avvisare a fine addestramento.
- Fatto: parte A (`passato.json`), errori (`errori.json`), regola 6 «arrivo calmo» bocciata (p 0,084), parte C annuale: non batte la sola distanza (p 0,91).
- In corso: modelli giornalieri (`ogni_giorno.py modelli` -> cache/VG.pkl), poi trimestrali, poi `giudica.py`, `ogni_giorno.py prossimo`, `oggi.py CARTELLA_SITO`.
- Dopo: tabella e Excel, Lezione 186 in RESEARCH.md, pannello Infraday (previsione per livello, prossimo livello più probabile, avviso «prezzo già oltre»), addestramento quotidiano online, suite, render 400/1280, deploy, verifica.
- Online il predittore è informazione con il suo storico vero accanto: se non batte la regola attuale va scritto. Verso, livelli, ordini, stop e obiettivi del pannello non cambiano; W3.2 non si tocca.
