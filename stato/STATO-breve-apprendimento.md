# STATO — Strumento di breve termine + auto-apprendimento

**Stato:** COMPLETATO (resta un ricontrollo: livelli Hyperliquid ETH)
**Avvio:** 09/12/2026

## Prompt originale
"Migliora auto apprendi e auto migliora. Voglio uno strumento operativo sul radar anche per lo scalping swing si breve termine"
→ scheda di avvio (fasi 0–5, 3 punti di autonomia, 3 domande). Poi: "Pk procedi in autonomia e pubblica / Auto apprendi in autonomia
migliora e pubblica".

## Scelte (default, l'utente non ha risposto alle domande)
- Autonomia tutto A: (1) nessun setup ha superato lo studio (lezione 144) → strumento come MONITOR senza segnali d'ingresso;
  (2) nessun avviso Telegram ogni 5 minuti; (3) le proposte dell'auto-apprendimento si presentano, mai applicate da sole.
- Dati pubblici Binance (perp USDT-M), BTC ed ETH; orizzonte breve swing 4h–3 giorni + vista 15m; rischio 0,5% nei calcoli.
- W3.2 non si tocca; nessun ordine reale.

## Fasi
0. Studio squeeze: fatto, 6/6 respinte (lezione 144).
1. Auto-apprendimento (radar/apprendimento.py): registro unico dei segnali (W3.2, scanner, monitor breve) con esito; revisione
   settimanale fuori campione di varianti candidate già registrate; proposte all'utente. — PUBBLICATO (275a05e, deploy 8355dec, run 48385556344)
2–3. Monitor breve termine (radar/breve.py + vista "Breve"): stati 15m/1h/4h, funding, OI, livelli liquidazione HL, livelli
   giornalieri/settimanali, calcolatore di rischio, registro carta, collegamento diario. — PUBBLICATO (stesso deploy; /entrato precompilato tolto: il diario registra solo W3.2)
4. Carta 4–8 settimane.
5. Verifica e pubblicazione.

## Prossima azione
Pubblicato e verificato (09/12): diario con «breve» (09eedbb), dati ETH (liqsnap/funding/OI), scheda «Cosa ha imparato il radar»,
note della vista Breve (b3c1dac), controllo giornaliero dei wallet seguiti (8bfd381, primo giro: W1 da osservare per leva 1,28,
W2/W3 validi). Run 48416656604, sito = artifact.
Da ricontrollare dopo le 23:25 UTC: data/liqsnap/hl_eth_state.json sul ramo pubblicato (la catena liqsnap.yml in corso era
partita da b111efa, senza il codice ETH) e che la vista Breve di ETH mostri i livelli o la nota.
Studi: lezione 144 (squeeze, 6/6 respinte) e 145 (failed breakout di Pigeon, regola respinta; short senza filtro resta ipotesi
solo per regola, rivalutazione su carta 30/11/2027).
