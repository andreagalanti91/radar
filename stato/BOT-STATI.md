# Bot Telegram · inventario e lista definitiva proposta · 27/11/2026

Inventario completo (sola lettura) di tutti i messaggi e comandi; proposta di lista definitiva da approvare. Nessuna modifica al bot
prima dell'ok dell'utente ("nessun avviso Telegram nuovo senza chiedermelo").

## Lista definitiva proposta (19 stati)

### 1 · Strategia W3.2 (BTC ed ETH) — tengo tutti
| # | Stato | Quando | Icona |
|---|---|---|---|
| 1 | Nuovo segnale long/short | domenica dopo la chiusura | 🟢/🔴 |
| 2 | Segnale annullato | raro, fra domenica e lunedì | ⚪ |
| 3 | Ingresso eseguito | lunedì | 🟢/🔴 |
| 4 | Uscita automatica spostata (trailing) | al massimo una volta al giorno | 🔔 |
| 5 | Possibile uscita per distribuzione | una volta a settimana | ⏳ |
| 6 | Uscita decisa per lunedì | domenica | 🎯/🛑 |
| 7 | Uscita annullata | raro | 🔴/🟢 |
| 8 | Stop toccato | qualsiasi ora | 🛑 |
| 9 | Uscita eseguita (profitto/perdita) | dopo l'uscita | 🎯/🛑 |
Uniti: "segnale in ritardo", "posizione in corso al primo avvio" e "avvisi ripristinati" diventano varianti di 1 e 3 (stessa struttura).

### 2 · Riepilogo e contesto
| 10 | Riepilogo "Oggi" | una volta al giorno | 📋 |
| 11 | VIX in zona alta (> 30) o bassa (< 15) | primo controllo di ogni 4 ore, con isteresi | 📊 |
Proposta: VIX senza "Buy/Sell" e senza la parola "segnale" ("Paura alta sulle borse · solo contesto").

### 3 · Rischio della strategia
| 12 | Allarme strategia (unico) | ogni giro, una volta per evento | 🚨 |
Proposta: unire "Soglia d'allarme" (guard) e "Fuori dal backtest" (limiti) in un solo allarme a due livelli: attenzione (−15% dal
massimo, 2 stop di fila) e fuori dal backtest (oltre i limiti storici).

### 4 · Salute del sistema
| 13 | Problemi tecnici del giorno (con il dettaglio) | una volta al giorno | ⚠️ |
| 14 | Dati da verificare prima della decisione (coerenza) | una volta per evento | ⚠️ |
| 15 | Fonte critica ferma / dati vecchi | una volta al giorno per fonte | ⚠️ |
| 16 | Segnale non calcolato (BTC o ETH) | una volta al giorno | ⚠️ |
| 17 | Giro non completato (workflow: dati, test, salvataggio) | una volta ogni 6 ore per tipo | ⚠️ |
Uniti: "giro interrotto", "test falliti", "push fallito", "workflow fallito" diventano il 17, con anti-duplicato.

### 5 · Diario (comandi) — risposte
| 18 | Conferme dei comandi /entrato, /aggiungi, /uscito, /registro (e in futuro il Wallet) | subito al giro | ✅ |
| 19 | Errore di comando / comando sconosciuto | subito | ❔ |

### Da togliere (morti o spenti)
Salute "tutto ok" (dormiente), comandi /limit e "v2", eventi v2 calcolati e mai inviati, comandi wallet "in pausa", sentinella e
scout Hyperliquid (spenti), chiavi vecchie in state.json, alias inutilizzati. Resoconto del lunedì: riscriverlo in formato W3.2 o
toglierlo (è fuori dal repository, attività pianificata della conversazione originale).

## Problemi da correggere (in ordine di gravità)
1. Raffiche: "giro interrotto" e i 3 avvisi del workflow non hanno anti-duplicato (fino a 24–48 messaggi al giorno se un problema dura).
2. Comandi del diario ripetuti o persi: se il giro fallisce il diario non viene salvato e lo stesso comando riceve una risposta ogni
   ora; con il push fallito il comando si perde in silenzio; le risposte non controllano l'esito dell'invio.
3. Stessi problemi annunciati fino a 3 volte (coerenza + salute + riga in "Oggi").
4. Due giri l'ora possibili (cron :37 troppo vicino al giro delle :02).
5. Chiave dei buchi di coerenza che cambia con la finestra di 60 giorni (avviso ripetuto sullo stesso buco).
6. Formati incoerenti: date ISO in guard/coerenza, punto decimale in guard e xinbox, prefissi diversi, link alla dashboard mancante in
   coerenza, salute, VIX ed errori; ETH in uscita senza motivo nel riepilogo.
7. xinbox salva come post del trader qualsiasi messaggio inoltrato o foto.

## Domande per l'utente
1. Approvi la lista dei 19 stati e l'unione guard + limiti in un solo allarme a due livelli?
2. VIX: va bene togliere "Buy/Sell" e "segnale"?
3. Resoconto del lunedì: riscriverlo in formato W3.2 (BTC, ETH, scanner, registro su carta) o toglierlo?
4. xinbox (post del trader seguito): serve ancora o si toglie?

## Risposte dell'utente e stato delle voci · 05/12/2026

Risposte (stato/DECISIONI-05-12.md, «tutto consigliato»): 1 sì · 2 sì · 3 riscritto nel formato W3.2 · 4 togliere.

| Voce | Stato | Dove |
|---|---|---|
| C1 lista dei 19 stati | fatta | vedi sotto «Tolti» |
| C1 allarme unico a due livelli | fatta | `radar/allarme.py` (soglie in `guard.py`, limiti in `limiti.py`, stesse chiavi di stato: nessun avviso ripetuto) |
| C2 VIX senza «Buy/Sell» e «segnale» | fatta | `radar/vix.py` (soglie, isteresi e orari invariati) |
| C3 resoconto del lunedì in formato W3.2 | fatta nel repository | `radar/resoconto.py`, `deploy/RESOCONTO-SETTIMANALE.md`; l'attività pianificata è fuori dal repository: va aggiornata dalla conversazione principale, stesso orario (lunedì 08:41 ora italiana) |
| C4 xinbox | tolto | `radar/xinbox.py`, `tests/test_xinbox.py`, comandi /trade e /trader, inoltri e foto, chiamata nel giro; resta `data/xinbox/posts.json` |

Tolti (sezione «Da togliere»): salute «tutto ok» (non parte più, nemmeno a riepilogo spento); comandi /limit e scelta «v2»;
calcolo degli eventi v2 (`live.diff_events`); comandi dei wallet nel diario; messaggi della sentinella e dello scout Hyperliquid
(i moduli restano per i dati); alias `_dm` e `_pc` di `telegram.py`; chiavi vecchie di `state.json` (già tolte al salvataggio dal
04/12, `cli.CHIAVI_MORTE`). Restano per scelta: `telegram._usd` (usato), lo stato di v2 per la pagina (`live.save_state`).

Problemi:
1. Raffiche: risolto (04–05/12: anti-duplicato per tipo e fascia di 6 ore nel workflow e in `cli.run_stopped_alert`).
2. Comandi del diario: risolto. Giro fallito: stato e diario si salvano comunque (05/12, passo «File integri»). Push fallito: il
   diario va in cache con lo stato. Risposta non consegnata: resta in `state["tg_pending"]` e riparte al giro dopo.
3. Stesso problema tre volte: risolto. La coerenza ha il suo avviso e la riga nel riepilogo; non entra più nel messaggio di salute.
4. Due giri l'ora: lasciato per scelta dell'utente.
5. Chiave dei buchi di coerenza: risolto (giorni annunciati per fonte, `state["coherence"]["gaps"]`; i marcatori vecchi valgono).
6. Formati: risolto, tranne il link. Date italiane nella coerenza, prefisso «Radar ·» per il giro interrotto, ETH in uscita con
   il motivo nel riepilogo; guard era già a posto dal 04/12; xinbox non c'è più. Il link alla dashboard in coerenza, salute, VIX
   ed errori NON è stato aggiunto: la regola approvata il 25/11 (link solo nei messaggi di trading, `tests/test_telegram_formato.py`)
   dice il contrario; serve una scelta dell'utente.
7. xinbox salva qualsiasi inoltro: superato (modulo tolto; inoltri, foto e testo libero si ignorano senza risposta).

Aperto: «giro interrotto» (dal codice) e «giro non completato» (dal workflow) possono ancora arrivare entrambi per lo stesso
guasto, ciascuno una volta ogni 6 ore; unirli richiede di togliere uno dei due e non è stato deciso.
