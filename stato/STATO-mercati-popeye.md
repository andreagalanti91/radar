# STATO: Mercati, seconda versione (base: Popeye)
**Stato: COMPLETATO** · avviato il 02/01/2027

## Richiesta (testo intero)
«Su scanner / mercati migliora / Dimmi cosa e proponi idee / Prendi come base quello su cui hai costruito di popeye», poi «Procedi con tutto e metti online».

## Piano concordato (tutto approvato)
1. «Che cosa è cambiato» in cima: usciti o rientrati dal range, mosse insolite, controcorrente.
2. Sul telefono schede al posto della tabella; su computer resta la tabella.
3. Mappa nella scheda della moneta: range con bordi e metà, uscite e rientri segnati, frase «torna nel range sopra X».
4. Prezzi dal vivo ogni 30 secondi, come in Segnali.
5. Diario automatico dei range: annota uscite e rientri prima dell'esito, poi conta. Criteri scritti e salvati prima di raccogliere (`research/mercati/PREREG-DIARIO.md`).

## Vincoli
Nessun segnale, nessun avviso Telegram, W3.2 e Infraday invariati. Niente parametri riservati di Popeye nel repository.

## Avanzamento
- Criteri e motore salvati prima degli esiti (commit babb41b3); studio storico: 0 prove su 3 (`research/mercati/RISULTATI-DIARIO.md`, Lezione 204).
- Pagina: `radar/pages/mercati.{js,css}`, `radar/dashboard_template.html` (scCam, scDia, mkGiro); motore `radar/diario_range.py`, `radar/mercati.py`.
- Test: `tests/test_diario_range.py`, `tests/test_mercati_vivo.py`, `tests/test_mercati.py`. Suite completa verde: 165 moduli, 2.066 test.
- Pubblicato il 02/01/2027 alle 16:38 (commit d7a7e7d5, giro 53318003091): verificato sul sito a 390 e 1280 px, 105 prezzi dal vivo su 105, aggiornati dopo 30 secondi, nessun errore. Diario avviato alle 16:00, 0 casi contati all'avvio.
- **Prossima azione:** nessuna. Il diario si legge dopo 100 rientri conclusi e 60 giorni diversi.
