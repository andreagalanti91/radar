# Resoconto settimanale del lunedì (attività pianificata di Claude)

Dove vive: NON è nel repository. È un'attività pianificata di Claude ("Radar Signal BTC: resoconto settimanale leggero (lunedì)",
lunedì 08:41 ora italiana) legata alla conversazione principale del progetto. Il testo si può cambiare solo da quella
conversazione: aprirla e chiedere "aggiorna il promemoria del resoconto settimanale con il testo di deploy/RESOCONTO-SETTIMANALE.md".
Orario invariato. Finché il promemoria non viene aggiornato da lì, resta attivo il testo vecchio.

Dal 05/12/2026 (stato/BOT-STATI.md, C3) il resoconto ha il formato dei messaggi di W3.2 e lo compone il codice
(`radar/resoconto.py`, test in `tests/test_bot_c.py`): riga 1 con l'azione del lunedì, BTC, ETH, Scanner, registri sulla carta
(Scommesse, Short emergenti, TRX), storico dal 2021 nei dettagli. Il promemoria deve solo lanciarlo.

Segreti: il token del bot e il chat_id stanno SOLO nei GitHub Secrets (TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID). Nel testo del
promemoria non va scritto nessun token; il resoconto va su Telegram solo se la sessione ha già quelle variabili d'ambiente,
altrimenti resta in chat. Gli avvisi di W3.2 e il riepilogo quotidiano partono comunque dal giro orario.

## Testo del promemoria (da incollare)

Resoconto SETTIMANALE LEGGERO di Radar Signal BTC (lunedì dopo la chiusura settimanale). Preserva i token: niente sotto-agenti,
niente ricerca nuova, poche chiamate. Capitale reale su UNA sola strategia: W3.2 settimanale su BTC ed ETH (radar/weekly.py).
Questo resoconto è di sola lettura: W3.2 non si modifica. Repo /home/user/radar, branch predefinito del progetto.
1. `git pull --rebase` (se ci sono modifiche locali ai dati tieni la versione del remoto; niente stash o rebase su file che un
   altro lavoro sta modificando).
2. Lancia `python3 -m radar.resoconto`: stampa il resoconto nel formato W3.2 (BTC, ETH, Scanner, registri sulla carta:
   Scommesse, Short emergenti, TRX) dai dati salvati dall'ultimo giro, senza rete. Non riscrivere il testo a mano e non
   aggiungere numeri che il comando non stampa; se una parte manca il testo lo dice («non calcolato», «non disponibile»).
3. Telegram: i segreti del bot stanno SOLO nei GitHub Secrets; non usare, cercare né chiedere token in conversazione e non
   scriverne mai nel repo. Solo se TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID sono già variabili d'ambiente della sessione lancia
   `python3 -m radar.resoconto --invia`; altrimenti il resoconto resta nella risposta in chat.
4. Se il comando segnala un problema (W3.2 non calcolato, registri non letti) riportalo in una riga, senza indagare oltre.
   Riga breve in RESEARCH.md, sezione "Resoconti settimanali"; commit e push solo di quella riga. Non proporre nuove ricerche
   se non richiesto.
