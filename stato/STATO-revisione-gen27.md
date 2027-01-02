# STATO · Revisione W3.2 e avvio 2027
**Stato: COMPLETATO** · 02/01/2027
**Richiesta:** «Analisi strategia 3.2 / Ri analizza e scova punti critici» → scheda → «Procedi con tutto / 60k capitale iniziale 2027 / Perdita capiamo insieme,
conviene SL quando conviene». Scelte: W3.2 invariata senza sì esplicito; difetti di avvisi/testi si correggono e pubblicano (A); esito negativo detto chiaro (A).

## Passi
1. [x] Aggiornamento e caccia ai punti nuovi: `research/revisione_gen27/PIANO.md` (agente radar-ricerca)
2. [x] Esame `research/esame_w32`: fase 2 eseguita una sola volta il 02/01/2027 (150 s), regole nel commit e0dcd9d1, esiti in `risultati.txt`. NON rilanciare.
   Esiti da confermare con la revisione: D1, D6, D7 passano; D4, D5 (flusso sulle alt) no; DSR 0,86 < 0,95; attesa a 3 anni BTC+ETH 25,3% l'anno (5–54%), calo −26/−37%
3. [x] Revisione indipendente (radar-review, avviata: file in scratchpad/rev_esame) · lezione 201 in RESEARCH.md
4. [~] `research/revisione_gen27/PUNTI-CRITICI.md` scritto e presentato: Punti critici in ordine di gravità + scheda 2027 con 60.000 $ (perdita massima da decidere con l'utente)
**Minuti:** fuori dal repository; si rifanno con `es_minuti.py` (data.binance.vision), cartella in `ES_CACHE`.
5. [x] Difetti A6, N5, N6 corretti (`radar/coherence.py`, `radar/weekly.py`, `tests/test_valori_vuoti.py`), suite 160 moduli verdi, pubblicati (e4ad2d51)
6. [x] Decisioni dell'utente («Procedi in autonomia», 02/01/2027, in risposta alle tre domande): 36.000 $ assegnati (18.000 + 18.000), stop generale −35%,
   importi sul saldo vero, promemoria d'uscita attivo, avviso «segnale annullato». Codice: `radar/arresto.py`, `radar/weekly.py` (orfano), `radar/conferme.py`
   (USCITE), `radar/limiti.py` (SOGLIE −35% e −28%), `radar/journal.py`; test `tests/test_capitale_2027.py`. W3.2 identica prima e dopo (stessa impronta su tutto lo storico).
7. [x] Pubblicazione insieme alla navbar (`stato/STATO-navbar-glass.md`)
**Per tornare indietro:** variabili RADAR_CAPITAL / RADAR_ETH_CAPITAL; `conferme.USCITE = False`; `arresto.SOGLIA`.

**Esito:** Pubblicata con il commit 4bc2bfe4 del 02/01/2027.
