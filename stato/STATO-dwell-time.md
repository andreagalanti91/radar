# STATO — Dwell time (permanenza del prezzo ai livelli): backtest + livelli nel Grafico
**Stato:** IN CORSO (avviato 07/12/2026)

## Prompt originale
"Analisi Dwell time. Approfondisci argomento" → scheda di avvio (interpretazione: permanenza del PREZZO oltre un livello,
accettazione vs rifiuto) → "Ok procedi in autonomia facendo un backtest per vedere se questi livelli funzionano. Inseriscimeli
nella tab grafico con un selettore, tutti i livelli. Dimmi se può essere utile per determinare la strategia. Metti tutto a
backtest, apprendi e compara"

## Decisioni (autonomia)
- Interpretazione: permanenza del prezzo (non ordini nel book: nessuno storico).
- Livelli: struttura (radar/livelli.py), massimi/minimi recenti, media 21 settimane, stop/trailing W3.2, tondi; soglie scelte a priori.
- PREREG + codice committati prima dell'esecuzione (Lezione 132); revisione separata.
- Grafico: selettore (pillole gxSw esistenti) per tutte le famiglie di livelli, inclusi i livelli di permanenza; W3.2 invariata.
- Integrazione nella strategia solo come proposta all'utente.

## Fasi
1. PREREG + codice (radar-ricerca) — research/dwell_time/
2. Esecuzione, revisione (radar-review), Lezione
3. UI Grafico (radar-ui) + calcolo livelli nel tool (radar/livelli.py), test, render 400/1280, deploy, verifica

## Avanzamento
- PREREG + 6 script committati (bad1ac9), con Deviazione 1 (dati dal ramo di deploy 62209f4). Famiglie L1–L6 (struttura, max/min
  20/55 g, EMA21w, tondi, profilo di volume 30 g, tempo al prezzo 30 g); config primaria C2 rifiuto ≤12 h / accettazione ≥24 h.
- Fase 2 avviata (stesso agente).

## Prossima azione
Attendere risultati; revisione radar-review; Lezione 140; poi fase 3 UI (definizioni da research/dwell_time/livelli_fam.py).
