# STATO — ALC Ultimate nel radar (vista Breve) + verifica

**Stato:** IN CORSO (studio chiuso: lezione 147; resta la ripubblicazione con la correzione dei test Opzioni)
**Avvio:** 12/12/2026

## Prompt originale
"@ALC_Ultimate_conversazione_e_script.md · Leggi questo file .md · Update su nav -> Breve · è un indicatore tradingview ma creami anche
su questa nav breve un grafico come in "grafico" per vedere indicatore. Analizza, apprendi leggi ciò che c'è scritto ed esegui"
→ scheda di avvio (6 fasi). Risposta: "Modifica non solo bybit · Migliora i dati dietro e dimmi poi la % previsione · Procedi con tutto".

## Scelte
- Autonomia tutto A (grafico pubblicato dopo test e verifica sito; mosse 4–6 solo se il backtest trova un vantaggio; nessun
  avviso Telegram). Timeframe 15m. Studio assorbimento ripreso in parallelo.
- Non solo Bybit: Binance perp come base (+ OKX/Hyperliquid/Bybit dove raggiungibili); formule di liquidazione e MMR per exchange.
- Dati migliori: OI reale (Binance metrics 5m / OKX), delta taker reale (taker buy volume) invece del CVD stimato dalla candela,
  liquidazioni reali Hyperliquid (data/liqsnap) per misurare il lift delle fasce stimate.
- Originali (file utente) in research/alc/originale/: Pine v2.9 e verifica_alc.py, non modificati.

## Fasi
1–2. radar/alc.py (motore, port del Python originale con dati migliorati) + grafico nella vista Breve. — in corso
3–4. research/alc/: PREREG, lift contro liquidazioni reali HL, backtest bias/percorso/sweep con ablazione e onestà. — in corso
5. Mosse 4–6 del file solo se la fase 4 trova un vantaggio.
6. Suite pulita, deploy, verifica 400/1280; % di previsione all'utente.

## Prossima azione
Attendere i due agenti; committare il PREREG prima dei calcoli.
