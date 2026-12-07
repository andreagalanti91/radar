# STATO — Avvisi Telegram: inventario, galleria, nuovi avvisi di mercato
**Stato:** COMPLETATO (06/12/2026)

## Prompt originale
"Dimmi quali sono gli alert di telegram. Vorrei una lista e la loro visualizzazione. Migliora gli alert
Vorrei che ci fossero alert sul radar quando ci sono nuovi ingressi long o short o comunque quando il mercato si muove.
Cosa ne dici? Dammi idee e migliora" → scheda di avvio → "Ok procedi in autonomia" (tutti i punti in A).

## Decisioni (autonomia A)
- Idee proposte: 1 segnale W3.2 in formazione, 2 stop vicino, 3 movimento forte, 4 rottura di livello, 5 anti-rumore
  (priorità 🔴/🟠/⚪, max 4 informativi/giorno, notte silenziosa 23–07 ora italiana per i soli informativi, /silenzio), 6 galleria.
- Si attivano solo le idee la cui frequenza storica misurata è ragionevole (soglie tarate dai dati dal 2021).
- Gli avvisi nuovi sono informativi: non cambiano dati, segnali, stop né posizioni di W3.2.
- Ritocchi ai messaggi esistenti: solo grafica/chiarezza, contenuti W3.2 invariati.

## Fasi
1. Inventario + galleria aggiornata (radar-ui) — stato/telegram-preview/
2. Misura storica frequenze e soglie (radar-ricerca) — research/avvisi/
3. Implementazione + test (radar-dati)
4. Suite, deploy, verifica, invio di prova

## Avanzamento
- Fasi 1 e 2 avviate in parallelo.
- Fase 1 FATTA: stato/telegram-preview/ (index.html, genera.py, INCOERENZE.md con 24 voci, render/). 36 tipi (49 anteprime);
  wallet: nessun messaggio parte dal 05/12 (3 testi spenti). Vecchi 28 PNG cancellati. Nessuna notifica usa disable_notification.
  Incoerenze principali da correggere in fase 3: esempio «w2» nel diario; doppio nome del calo nell'allarme L2; 🛑 su uscita in profitto;
  formati $ e date diversi; testi superati (wallets, coherence docstring).

- Fase 2 FATTA (commit b4b8e72, Lezione 138): attivare formazione W3.2 (dom 20:00 UTC, 1/asset/settimana, precisione 100%),
  stop vicino 2% (pausa 12h, raro), movimento forte 5σ su 1h/4h (pausa 6h, ~3/mese per asset); NON attivare rottura di livello
  (70–80% rientri). Totale ~6,4 avvisi/mese. PREREG non committato prima dell'esecuzione: dichiarato.
- Fase 3 avviata (agente radar-dati): radar/avvisi_mercato.py, anti-rumore (notte 23–07 Roma in coda, tetto 4/giorno, ⚪ silenziosi),
  correzioni testi principali, test, galleria sezione "nuovi".
- Fase 3 FATTA (agente radar-dati, non committata): radar/avvisi_mercato.py integrato in cli.daily dopo W3.2 (_soft), 3 avvisi +
  riepilogo, anti-rumore (notte in coda, tetto 4 con eccedenti nel riepilogo della mattina dopo, ⚪ silenziosi), correzioni testi
  (w2 nel diario, calo doppio allarme L2, 📍 su uscita automatica in profitto, docstring coherence/wallets). Suite 1198 test verde.
  Galleria: sezione "nuovi" + render/nuovi_*.png e corretto_*_400.png.

## Pubblicato
- Commit ce70dc5 (radar/avvisi_mercato.py, telegram.send con disable_notification, correzioni testi, 35 test), deploy 5e12585,
  run 47685211219 verde; suite 1198 verde su copia pulita e sul ramo di deploy. Primo giro: «[avvisi] inviati [] · oggi 0/4»;
  chiave avvisi_mercato in data/state.json, nessuna chiave di W3.2 toccata.
- «riepilogo incompleto: KeyError» nel log: viene dal passo dei test (python -m radar.cli test, dati incompleti voluti), non dal giro.
- Invio di prova NON fatto: un finto «Ingresso W3.2 probabile» in chat sarebbe un messaggio di trading falso; anteprime nella galleria.
- Lasciate per decisione futura: voci 2, 5, 6, 7 (workflow), 8–9, 11–24 di INCOERENZE.md.
- 07/12/2026 · incoerenze residue (agente dati, non committato): risolte 2, 6, 7, 11–20, parziali 9 e 22; lasciate 5 (doppio
  canale, non sicuro al 100%), 8 (usato dai test), 21, 23–24 (decisioni). Dettaglio ed esiti in telegram-preview/INCOERENZE.md;
  test in tests/test_incoerenze_telegram.py; galleria rigenerata.
