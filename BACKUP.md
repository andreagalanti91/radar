# Backup di Radar

Sistema scelto dall'utente il 05/12/2026: **una copia completa ogni giorno su Google Drive**, creata dal proprio computer.
Il connettore Drive di Claude accetta file fino a 10 MB e la copia completa pesa circa 240 MB: per questo la copia la crea
il computer dentro la cartella di Google Drive, e l'app Google Drive la carica da sola (nessun limite di dimensione).

## Cosa contiene ogni copia
| File | Contenuto |
|---|---|
| `radar-AAAA-MM-GG.bundle` (~240 MB) | **Tutto il tool**: i due rami (`claude/vibrant-brahmagupta-fvv2gh` = sito e giro orario; `claude/swing-strategy-review-5g3jul` = lavoro), tutta la cronologia, codice, dati storici (`data/`), ricerca, memoria, stato, workflow, pagine |
| `radar-AAAA-MM-GG.manifest.txt` | data, impronta sha256, dimensione, rami con l'ultimo commit, ora dell'ultimo giro |
| `radar-dati-AAAA-MM-GG.json` (a mano) | **Database**: posizioni e movimenti del Wallet, capitale e profilo. Si scarica dal Profilo → «Scarica i miei dati» |

Restano fuori, e vanno conservati a parte:
- **Segreti** (in GitHub → Settings → Secrets and variables → Actions; non leggibili da nessuno, neanche da Claude):
  `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `COINALYZE_API_KEY`, `RADAR_SUPABASE_URL`, `RADAR_SUPABASE_ANON` (e gli altri
  elencati lì). Tieni i valori in un gestore di password. In caso di perdita si rigenerano: token Telegram da @BotFather,
  chiave Coinalyze dal sito Coinalyze, chiavi Supabase dal pannello del progetto (Settings → API).
- **Attività pianificate di Claude** (resoconto del lunedì, promemoria): vivono nel tuo account Claude; i loro testi sono
  ricostruibili da `stato/` e `deploy/RESOCONTO-SETTIMANALE.md`.

Ogni copia tiene le **ultime 7** (circa 1,7 GB su Drive); le più vecchie si cancellano da sole. Per cambiare il numero:
variabile `RADAR_BACKUP_TIENI`.

## Preparazione (una volta sola)
1. Installa **Git** (git-scm.com) e **Google Drive per desktop** (google.com/drive/download), accedi con l'account Google.
2. In Google Drive crea la cartella `Radar backup` (esiste già: creata il 05/12/2026 in «Il mio Drive»).
3. Scarica lo script dal repository: `deploy/backup.sh` (Mac) oppure `deploy/backup.ps1` (Windows), in una cartella tua,
   ad esempio `Documenti/radar-backup/`.

### Mac
Percorso della cartella di Drive: in genere `~/Library/CloudStorage/GoogleDrive-<tuo account>/Il mio Drive/Radar backup`
(controllalo nel Finder, barra laterale «Google Drive»).

Prova a mano, dal Terminale:
```
bash ~/Documenti/radar-backup/backup.sh "$HOME/Library/CloudStorage/GoogleDrive-<account>/Il mio Drive/Radar backup"
```
Deve finire con `OK …/radar-AAAA-MM-GG.bundle`.

Ogni giorno alle 13:00, da `crontab -e` aggiungi la riga (il computer deve essere acceso a quell'ora):
```
0 13 * * * /bin/bash "$HOME/Documenti/radar-backup/backup.sh" "$HOME/Library/CloudStorage/GoogleDrive-<account>/Il mio Drive/Radar backup" >> "$HOME/Documenti/radar-backup/log.txt" 2>&1
```
(Al primo avvio macOS può chiedere di consentire l'accesso al Terminale/cron: Impostazioni → Privacy → Accesso completo al disco.)

### Windows
Percorso della cartella di Drive: in genere `G:\Il mio Drive\Radar backup` (controlla la lettera in Esplora file).

Prova a mano, da PowerShell:
```
powershell -ExecutionPolicy Bypass -File "$HOME\Documents\radar-backup\backup.ps1" "G:\Il mio Drive\Radar backup"
```
Ogni giorno alle 13:00 (Utilità di pianificazione), da PowerShell una volta sola:
```
$a = New-ScheduledTaskAction -Execute "powershell.exe" -Argument '-ExecutionPolicy Bypass -File "%USERPROFILE%\Documents\radar-backup\backup.ps1" "G:\Il mio Drive\Radar backup"'
Register-ScheduledTask -TaskName "Radar backup" -Action $a -Trigger (New-ScheduledTaskTrigger -Daily -At 13:00) -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable)
```
`StartWhenAvailable` fa partire la copia appena il computer si accende, se alle 13:00 era spento.

### Database (una volta a settimana, o dopo aver cambiato posizioni)
Sito → Profilo → **Scarica i miei dati** → salva il file `radar-dati-AAAA-MM-GG.json` nella cartella `Radar backup`.

## Controllo
- In Drive, cartella `Radar backup`: deve esserci la copia di oggi o di ieri, con il suo `manifest`.
- Il manifest indica l'ora dell'ultimo giro: deve essere recente.
- Se una copia manca da più di 2 giorni: guarda `log.txt` (Mac) o la cronologia dell'attività (Windows).

## Ripristino da zero
1. Scarica da Drive l'ultima `radar-AAAA-MM-GG.bundle` e controlla l'impronta con il manifest
   (Mac: `shasum -a 256 <file>`; Windows: `Get-FileHash <file>`).
2. Ricrea il repository:
   ```
   git clone radar-AAAA-MM-GG.bundle radar
   cd radar
   git checkout claude/swing-strategy-review-5g3jul
   git checkout claude/vibrant-brahmagupta-fvv2gh
   ```
3. Se il repository GitHub esiste ancora ma è danneggiato, rimetti i rami: `git push origin --all` (dopo `git remote set-url
   origin https://github.com/andreagalanti91/radar`). Se va ricreato: nuovo repository vuoto con lo stesso nome, poi lo
   stesso `git push --all`, e in Settings → Pages scegli il ramo `claude/vibrant-brahmagupta-fvv2gh`.
4. Rimetti i segreti in Settings → Secrets and variables → Actions (dal gestore di password, o rigenerati).
5. Verifica: `pip install -r requirements.txt` e `python3 -m unittest discover -s tests` (suite verde), poi avvia a mano il
   workflow `daily.yml` (Actions → Run workflow) e controlla il sito.
6. Database: se l'account Supabase è perso, il file `radar-dati-*.json` contiene tutte le righe per reinserirle.

Prova di ripristino eseguita il 05/12/2026: clonato dal bundle in una cartella vuota, ramo del sito con l'ultimo commit
uguale a GitHub, suite completa eseguita sulla copia ripristinata (esito in `stato/STATO-backup.md`).
