# STATO — Dwell Levels: tutti i livelli, anche passati

**Stato:** COMPLETATO
**Avvio:** 15/12/2026

## Prompt originale
«DWell levels segnami tutti i livelli, anche passati.»

## Decisioni
- Storico dei livelli giornalieri (stessa definizione, research/dwell_levels PREREG par. 4) dal 10/01/2020: giorni consecutivi con lo
  stesso livello (±1 fascia della griglia, 0,1%) uniti in un segmento [prezzo, dal, al]. ~2.400 segmenti.
- Fonte storico: cache dello studio (Binance perp 1m → 15m) fino al 30/11/2026; dal 01/12 calcolo dal vivo (Binance perp, riserva OKX).
- File: data/dwell_storico.json, aggiornato una volta al giorno dal giro (radar/dwell_levels.py).
- Grafico: livelli di oggi = linee intere (come prima); livelli passati = segmenti orizzontali sui giorni in cui valevano, più tenui,
  stesso interruttore «Dwell Levels».

## Step
1. [x] backfill storico + funzioni di aggiornamento in radar/dwell_levels.py + test
2. [x] disegno dei segmenti nel Grafico (overlay) + test browser
3. [x] suite completa su copia pulita, render 400/1280 chiaro/scuro
4. [x] commit, deploy controllato, verifica sul sito

## Prossima azione
Pubblicato con run 49504558289 (commit 7531ff0e), verificato sul sito il 15/12. Insieme: Wallet seguiti (azione per ordine) e registro dei trader eliminato. Nota aperta: nel 1W scuro i tratti storici si confondono con la SMA 40 settimane.
