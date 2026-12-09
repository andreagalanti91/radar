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
   settimanale fuori campione di varianti candidate già registrate; proposte all'utente. — PUBBLICATO (275a05e, deploy 8355dec, run 48385556344)
2–3. Monitor breve termine (radar/breve.py + vista "Breve"): stati 15m/1h/4h, funding, OI, livelli liquidazione HL, livelli
   giornalieri/settimanali, calcolatore di rischio, registro carta, collegamento diario. — PUBBLICATO (stesso deploy; /entrato precompilato tolto: il diario registra solo W3.2)
4. Carta 4–8 settimane.
5. Verifica e pubblicazione.

## Prossima azione
Utente 09/12: "Ok procedi con tutto. Ma il bot manterrei quello che già abbiamo." In corso (3 agenti, file separati):
1) diario: parola chiave `breve` sui comandi esistenti (/entrato, /uscito, /registro), separata da W3.2 e dalle conferme;
2) liqsnap + funding_live anche per ETH, OI orario salvato (data/oi_1h.csv);
3) scheda "Cosa ha imparato il radar" in dashboard.
Poi: agganciare breve_registro al report e mostrarlo nella vista Breve; suite pulita, commit, deploy, verifica 400/1280.
