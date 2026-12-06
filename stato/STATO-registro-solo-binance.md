# STATO · Registro in avanti dei casi «solo Binance»
Stato: IN CORSO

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
1. Modulo radar/solo_binance.py + test + passo nel workflow (agente radar-dati) [ ]
2. Suite su copia pulita, commit, pubblicazione, verifica del primo giro [ ]

## Prossima azione
Attendere l'agente.
