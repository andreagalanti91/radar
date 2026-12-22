# PREREG · Dwell block su BTC ed ETH · 22/12/2026

**Richiesta:** studiare a fondo il «dwell block», raccogliere le informazioni online, provarlo su BTC ed ETH e confrontarlo. Committato con motore e test prima dei risultati.

## Che cosa si trova online
- «Dwell block» **non è un termine standard**: nessuna definizione, regola o statistica pubblica. «Dwell» = tempo di permanenza del prezzo.
- Fonte più vicina: *Absorption Shelf Dwell-Coil Reversal Levels* (TradingView, Market_Logic_India): fascia di prezzi con permanenza a percentile alto + volatilità compressa + chiusure dentro la fascia; segnale alla
  chiusura fuori, soprattutto se contraria all'arrivo («flip»). Valori predefiniti non pubblicati; l'autore dichiara un effetto fino a 30 minuti che svanisce all'ora e nessun win rate.
- Cugini: TPO/Market Profile (Sierra Chart), Estimated Time At Price (Kioseff). Prove pubbliche deboli: profilo di volume su SPY, 1.438 giorni, nessun vantaggio (Kagels); order block su BTC giornaliero, obiettivo raggiunto
  44% contro 52% di candele qualsiasi (SignalPilotLabs).
- Nel progetto: lezioni 140, 149, 150, livelli di permanenza come **linee**: 0/6, 0/6, 0/18. Qui cambia l'oggetto: un **blocco** compresso e la sua uscita.

## Blocco (nostra traduzione; perp Binance 15 minuti, 2020 → 30/11/2026)
Fasce dello 0,1%. Ogni candela aggiunge tempo alle fasce che tocca; finestra 5 giorni. Fasce «calde» = permanenza ≥ 80° percentile, unite se distano al massimo 2 fasce. Il blocco nasce quando: la chiusura è in una zona calda
larga almeno 0,4%; ATR a 6 ore ≤ 75% dell'ATR a 5 giorni; almeno il 70% delle ultime 48 chiusure (12 ore) è nella zona. Bordi fissi dalla nascita; scade dopo 5 giorni. Uscita = chiusura oltre il bordo di 0,25 ATR (5 giorni).

| | Ingresso (candela dopo, a mercato) | Stop | Uscita |
|---|---|---|---|
| V1 Rottura | nel verso dell'uscita | bordo opposto | 2R o 48 ore |
| V2 Flip | V1 solo se l'uscita è contraria all'arrivo (prezzo di 5 giorni prima) | come V1 | come V1 |
| V3 Ritorno al bordo | primo ritorno al bordo entro 48 ore che richiude fuori | bordo opposto | 2R o 48 ore |
| V4 Falsa rottura | rientro nel blocco entro 3 ore: verso opposto | estremo dell'uscita | 2R o 48 ore |
| V5 Assorbimento | V1 solo se acquisti−vendite nel blocco (12 ore prima della nascita → uscita) erano contrari all'uscita | come V1 | come V1 |
| V6 Con W3.2 | V1 solo se W3.2 sull'asset è già in posizione nello stesso verso | come V1 | come V1 |
| V7 Swing | V1 | bordo opposto, poi trailing 2,5 ATR giornalieri | trailing o 20 giorni |

Rischio 1% per operazione, esposizione ≤ 3, una posizione per asset e variante, 0,10% per lato, funding reale, stop prima dell'obiettivo nella stessa candela. Conto metà BTC e metà ETH dal 2021.

## Criteri (tutti; Holm m = 7)
1. R medio netto > 0 e migliore di **blocchi a caso** (20.000 per asset: istante casuale, larghezza presa dai blocchi veri, stesse regole), p Holm ≤ 0,05.
2. R medio > 0 nel 2021–23, nel 2024–26, su BTC e su ETH.
3. In guadagno senza le 5 operazioni migliori.
4. 85% W3.2 + 15% variante: Sharpe e CAGR/calo migliori di W3.2 da sola.
**Attesa: tutte respinte (probabilità che ne passi una: 5%).**
