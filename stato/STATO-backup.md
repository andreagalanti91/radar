# STATO · Backup su Google Drive
Stato: COMPLETATO (lato tool); in attesa della preparazione sul computer dell'utente

## Richiesta originale (05/12/2026)
«Backup di tutto. Questo tool è molto importante ho bisogno di backup multipli, non posso perderlo.» Poi: «Ok intanto
manteniamo qua su Git. Prevedi solo un backup di tutto su Google Drive.» · «Backup riesci a scaricare i dati (qual ora ci
fossero) una volta al giorno check e copia su drive. Hai un drive collegato nei connettori, usalo.» · «Se non è possibile
dammi procedura per fare una copia locale. Poi carico io su Drive».

## Decisioni
- Il connettore Drive accetta al massimo 10 MB per file; la copia completa pesa ~240 MB (anche ricompressa) e la variazione
  di un giorno fino a 19 MB: niente caricamento automatico dal connettore. La copia giornaliera la crea il computer
  dell'utente dentro la cartella di Google Drive (app Google Drive per desktop), senza limiti di dimensione.
- Database (Supabase): il progetto del tool non è nell'account Supabase collegato a questa sessione; pulsante
  «Scarica i miei dati» nel Profilo (file JSON da mettere in Drive).
- Repository pubblico: nessun dato del database su GitHub.

## Fatto
- `deploy/backup.sh` (Mac/Linux) e `deploy/backup.ps1` (Windows): bundle verificato di tutti i rami, manifesto sha256,
  ultime 7 copie. Test `tests/test_backup.py`.
- `BACKUP.md`: preparazione, pianificazione giornaliera, controllo, ripristino da zero, segreti da conservare a parte.
- Drive, cartella «Radar backup» (Il mio Drive): BACKUP.md, backup.sh, backup.ps1 caricati il 05/12.
- Prova di ripristino 05/12: bundle reale (264 MB, 2061 commit, 2 rami) → `git clone` in cartella vuota → ramo del sito
  con l'ultimo commit uguale a GitHub (1f0ebfe6) → suite completa sulla copia ripristinata: 1058 test OK.

## Prossima azione (utente)
Installare Git e Google Drive per desktop, pianificare lo script come in BACKUP.md; una volta a settimana «Scarica i miei
dati» dal Profilo nella stessa cartella.
