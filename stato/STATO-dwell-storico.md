# STATO — Dwell Levels: tutti i livelli, anche passati

**Stato:** IN CORSO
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
4. [ ] commit, deploy controllato, verifica sul sito

## Prossima azione
Step 4: deploy controllato e verifica sul sito (suite pulita24 1697 OK).
