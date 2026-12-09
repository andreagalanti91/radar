# STATO — Scalping squeeze (Grains, Chento, Reaper)

**Stato:** COMPLETATO (studio); pubblicazione registro insieme a STATO-scanner-migliorie
**Avvio:** 09/12/2026

## Prompt originale
Screenshot di tre analisi esterne (Grains: short squeeze, funding negativo, OI in salita, "wick" verso l'alto poi ritorno; Chento: grafico 4h Bybit, massimi 52.4k/53.9k poi discesa verso 31–34k; Reaper: minimo BTC prima dell'incrocio MA50/MA200 settimanali, incrocio previsto ~15/01/2027).
"Ok apprendi da questi due trader" · "Studia anche questo" · "Puoi verificare questo tipo di strategia su un daily scalping bot" ·
"Ok analizza e backtesta strategia con tutti i dati disponibili"

## Scelte
- BTC ed ETH; tutti i dati pubblici disponibili (data.binance.vision: klines 1m/5m, funding 8h, metrics OI 5m).
- Autonomia: punto 1 (pubblicazione registro previsioni) A; punto 2 (se il bot passa) B: fermarsi e proporre bot su carta.
- Nessun ordine reale, nessun avviso Telegram nuovo, W3.2 non si tocca.

## Fasi
1. Registro previsioni esterne — committato 312c86a; da pubblicare con le migliorie scanner.
2. research/scalping_squeeze: PREREG + codice — COMMITTATO f56d2cb (6 varianti, Holm m=6, prova 2025–11/2026).
3. Backtest (fase 2) — fatto: 6/6 respinte (54e938d).
4. Revisione indipendente, lezione 144 — fatto.

## Criteri previsioni (fissati 09/12/2026, prezzo ~50.600 $ Bybit/Binance perp)
- Grains: successo se entro 7 giorni (fino al 16/12 23:59 UTC) il prezzo tocca ≥ 51.700 $ e poi chiude un'ora sotto 50.000 $.
- Chento: parziale se entro 30 giorni (fino al 08/01/2027) tocca 52.400–54.500 $ e poi scende sotto 47.860 $; pieno se poi scende sotto 40.700 $. Fallita se sale sopra 56.950 $ prima.
- Reaper: incrocio MA50<MA200 settimanali (chiusure dom.) entro il 31/01/2027; successo se nelle 26 settimane dopo l'incrocio nessuna chiusura settimanale scende sotto il minimo di chiusura settimanale registrato fino alla settimana dell'incrocio.

## Prossima azione
Deploy del registro previsioni insieme alle migliorie scanner. Scheda 'strumento breve termine + auto-apprendimento' in attesa dell'utente.
