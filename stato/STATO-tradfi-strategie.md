# STATO — Ciclo di studio: strategia valida per il TradFi

**Stato:** IN CORSO

## Prompt originale
«Ok studiamo algoritmo e strategia valida per il tradfi. Avviamo il ciclo» → scheda → «Fai tutti i test e parti in autonomia.
Decidi sempre in base ai dati e ai backtest. Partiamo creando le chiavi che ti servono. Guidami tu»

## Decisioni
- Autonomia piena; scelta fra i candidati che passano per CAGR/|DD| (riportando anche il CAGR).
- Famiglie F1 tendenza, F2 rotazione settoriale, F3 volatilità, F4 ritorno alla media S&P, F5 stagionalità (dati disponibili);
  F6 eventi d'indice (chiave Tiingo), F7 carry valute (chiave FRED). Tutte nel PREREG prima dei risultati; fase 2a e 2b.
- Chiavi: l'utente le crea e le salva come GitHub Secrets (FRED_API_KEY, TIINGO_API_KEY, ALPHAVANTAGE_API_KEY); il download
  dei dati gira in un workflow manuale con artifact (dati grezzi fuori dal repo per le condizioni d'uso).

## Step
1. [ ] Fase 1 (radar-ricerca, research/tradfi_strategie/) — avviata 21/12
2. [ ] Chiavi create dall'utente + workflow di download (artifact)
3. [ ] Fase 2a (F1–F5) una volta → 2b (F6–F7) una volta
4. [ ] Revisione indipendente, RISULTATI, lezione 154
5. [ ] Se passa qualcosa: segnali sui perp TradFi di Hyperliquid, registro sulla carta, scheda Scanner (pubblicazione dopo ok utente)
