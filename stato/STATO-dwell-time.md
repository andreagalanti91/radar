# STATO — Dwell time (permanenza del prezzo ai livelli): backtest + livelli nel Grafico
**Stato:** COMPLETATO (07/12/2026)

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

## Esito
- Studio: 0/6 famiglie (c74e3cb), revisione + correzioni + Lezione 140 (5b24067). Metrica "prosegue 1 ATR" esclusa dalla legenda.
- Grafico: e716d99 (radar/livelli_famiglie.py, pages/grafico_famiglie.js, finestra ±50%), deploy 38163a4, run 47785980763 verde,
  verifica sul sito OK (400/1280, chiaro/scuro, nessun errore JS, W3.2 invariata). Rilievo minore: etichette a 68–71k si toccano
  di ~8 px con tutte le famiglie accese.
- Margine peso pagina: ~250 byte sotto 640.000 (la prossima aggiunta al template va compensata).
