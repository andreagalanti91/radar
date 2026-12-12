# STATO — ALC Ultimate nel radar (vista Breve) + verifica

**Stato:** COMPLETATO (12/12/2026)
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
Nessuna. Pubblicato e verificato: vista Breve compatta + grafico ALC (57834b5), nota «precisione verificata circa 48%» e test
Opzioni su registro congelato (0c8457d); run 48967471961, sito = artifact (27/27 file), 400/1280 OK. Lezioni 146 (assorbimento)
e 147 (ALC, precisione ~48%).
Difetti minori aperti: etichetta cluster sovrapposta a TARGET nel grafico ALC; prezzo HL diverso di ~100 $ fra Livelli chiave
(liq_hl del giro) e legenda ALC (fotografia precedente); prima etichetta dell'asse ETH tagliata a 400 px; legenda HL senza
separatore; «Target» ambiguo (bias vs percorso).
Errore di processo (12/12): una pubblicazione è partita con 8 test Opzioni rossi sul ramo di pubblicazione (fragilità
preesistente, registro vivo); da allora il comando di deploy si ferma se la suite non è verde.
