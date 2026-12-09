# STATO — Strumento di breve termine + auto-apprendimento

**Stato:** IN CORSO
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
   settimanale fuori campione di varianti candidate già registrate; proposte all'utente. — in corso (agente radar-dati)
2–3. Monitor breve termine (radar/breve.py + vista "Breve"): stati 15m/1h/4h, funding, OI, livelli liquidazione HL, livelli
   giornalieri/settimanali, calcolatore di rischio, registro carta, collegamento diario. — in corso (agente radar-ui)
4. Carta 4–8 settimane.
5. Verifica e pubblicazione.

## Prossima azione
Attendere i due agenti; integrare in cli.py la chiamata a breve.giro; suite pulita, commit, deploy, verifica 400/1280.
