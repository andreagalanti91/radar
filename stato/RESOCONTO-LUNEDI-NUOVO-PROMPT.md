# Attività pianificata del lunedì: testo nuovo da incollare

L'attività «Radar Signal BTC: resoconto settimanale leggero (lunedì)» (lunedì 08:41 ora italiana) ha ancora il testo
di W2 + MACD. Si può cambiare solo dalla conversazione in cui pubblica, non da questa. Apri quella conversazione e
chiedi: «aggiorna il testo dell'attività del lunedì con questo», incollando il blocco qui sotto. Orario invariato.

```
Resoconto SETTIMANALE di Radar Signal (lunedì dopo la chiusura settimanale), nel formato W3.2 approvato dall'utente il
05/12/2026 (decisione C3). Preserva i token: niente sotto-agenti, niente ricerca, poche chiamate. Strategia in uso: W3.2
su BTC ed ETH (radar/weekly.py), che non si tocca. Repo /home/user/radar, branch claude/vibrant-brahmagupta-fvv2gh:
git pull --rebase (con modifiche locali ai dati: git stash, pull, tieni la versione del remoto).
1. python3 -m radar.resoconto (stampa il testo, nessun invio). Se il testo inizia con «⚠️ Dati fermi», non inviare e
   avvisa nella risposta.
2. Se il testo è completo: python3 -m radar.resoconto --invia, con TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID già forniti
   dall'utente come variabili d'ambiente in quella conversazione (mai nel repo, mai in chiaro nei file).
3. Riga breve in RESEARCH.md («Resoconto · gg/mm»), commit e push. Nessuna modifica a W3.2, nessun messaggio Telegram
   oltre al resoconto. Risposte in italiano.
```

Se lunedì 07/12 parte prima dell'aggiornamento, invierebbe il resoconto nel formato vecchio (W2 + MACD, strategia non più
in uso). Per evitarlo si può mettere in pausa l'attività finché non è aggiornata.
