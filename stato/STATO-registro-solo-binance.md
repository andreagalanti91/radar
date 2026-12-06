# STATO · Registro in avanti dei casi «solo Binance»
Stato: COMPLETATO (pubblicato 06/12, run 47639774250: passo success; primo giorno vero dal 07/12 ~08 UTC)

## Prompt originale (06/12/2026)
«Avvia il registro in avanti dei casi solo Binance» (seguito dello studio research/delta_volume/, RISULTATI.md «Prossimi passi» 3:
registro in avanti dei casi «solo Binance» con z ≤ −6, sola osservazione, nessuna regola).

## Decisioni
- Sola osservazione: nessun avviso Telegram, nessun effetto su W3.2, niente in pagina (pagina al limite di peso).
- Definizione identica allo studio (PREREG + deviazioni 2, 3, 14): z del delta perp Binance al minuto sui 1.440 minuti precedenti,
  soglie 6/10/15, de-sovrapposizione 240 minuti; «solo Binance» = delta della seconda sede nello stesso minuto > 0.
  Si registrano separatamente Bybit (sede dello studio), OKX e spot Binance; esiti a 60/240/720/1440 minuti compilati dopo.
- Fonti d'archivio (raggiungibili dai runner USA, ritardo 1–3 giorni): data.binance.vision (perp, spot), public.bybit.com,
  static.okx.com. Registro dal 06/12/2026 in avanti (append-only, non riscrive il passato).
- Esecuzione: passo non bloccante in daily.yml che lavora solo quando c'è un giorno nuovo completo.

## Fasi
1. Modulo radar/solo_binance.py + test + passo nel workflow (agente radar-dati) [x] (06/12, non committato)
2. Suite su copia pulita, commit, pubblicazione, verifica del primo giro [ ]

## Fase 1 · fatto (06/12/2026, agente dati)
- `radar/solo_binance.py` (`python -m radar.solo_binance`): per ogni giorno UTC ≥ 06/12 pubblicato nell'archivio perp
  (data.binance.vision) scarica D e D−1, calcola delta e z come `research/delta_volume/bt/prepara.py`, eventi VENDITA z ≤ −6
  con de-sovrapposizione per soglia (stato fra i giorni; semi = ultimi eventi contati dello studio: S6 05/12 10:29, S10 04/12
  22:40, S15 04/12 23:07). Spot (archivio, riserva data-api), Bybit (public.bybit.com) e OKX (static.okx.com, giorno UTC+8)
  solo per i giorni/file con eventi, in streaming con salto fino al primo minuto utile e arresto dopo l'ultimo. Esiti
  close_t1, r60/r240/r720/r1440, dd240 compilati quando il futuro è pubblicato. Rinuncia con nota dopo 10 giorni di attesa.
  Limite interno 150 s; nessun lavoro (e nessuna richiesta) se non c'è un giorno concluso nuovo né un campo in attesa.
- File: `data/solo_binance/eventi.csv` (append-only, colonna note per i ricalcoli diversi), `data/solo_binance/stato.json`.
  Primo giro qui il 06/12 10:20 UTC: «niente da fare» (06/12 non concluso), scritto lo stato iniziale con i semi.
- Workflow: passo «Registro solo Binance (sola osservazione)» dopo il giro principale e prima del salvataggio (`git add data/`),
  continue-on-error, timeout 3 min; job da 24 a 27 minuti (tests/test_workflows.py e tests/test_alerts.py aggiornati, riserva
  di 6 minuti mantenuta).
- Prova dal vivo su 03–05/12 (cartella di prova): 10 eventi identici allo studio (z, delta, close, esiti), delta Bybit/OKX
  identici agli aggregati dello studio; 31 s in tutto; download OKX 32/61/118 MB, Bybit 96 MB (fermo dopo l'ultimo evento
  delle 09:39; file intero 393 MB). Secondo giro con soli campi in attesa: 2 s, nessuna scrittura.
- Test: `tests/test_solo_binance.py` (21 test, dati in `tests/dati_solo_binance/`, rigenerabili con `crea_dati.py`).
  Suite completa: 1.158 test OK.
- Da verificare al primo giro su GitHub: public.bybit.com dai runner USA non è mai stato provato (l'API Bybit è bloccata;
  se il file risponde 403 il campo resta vuoto e dopo 10 giorni si chiude con nota).

## Prossima azione
Fase 2: suite su copia pulita, commit (radar/solo_binance.py, tests/test_solo_binance.py, tests/dati_solo_binance/,
data/solo_binance/, daily.yml, test_workflows.py, test_alerts.py), pubblicazione; il 07/12 dopo le ~08 UTC verificare nel log
del giro il primo giorno (06/12) e, il 09–10/12, il completamento di Bybit.

## Pubblicazione (06/12)
Commit eec9eb1, suite 1158 su copia pulita e sul ramo del sito; run 47639774250 success, passo «Registro solo Binance» success
(«niente da fare», 06/12 non ancora pubblicato). Da controllare: 07/12 dopo ~08 UTC primo giorno nel log; 09–10/12 Bybit dal
runner USA (se 403 il campo resta vuoto e si chiude dopo 10 giorni con una nota).
