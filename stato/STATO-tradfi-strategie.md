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
1. [x] Fase 1: PREREG e3e80a76 (F1–F7, Holm m = 18), 28 test
2. [x] Chiavi presenti (controllo nel workflow); workflow dati_ricerca.yml con archivio cifrato (chiave pubblica research/chiave_pubblica_ricerca.pem, privata solo nello scratchpad) e cache privata. FRED+BCE scaricati (run 50862883169). Tiingo lotto 1 avviato 21/12 sera (2 giri da ~255 simboli); lotti 2–3 a gennaio e febbraio (limite 500 simboli/mese) o un mese di piano a pagamento
3. [~] Fase 2a fatta (5e0ec6cb): 0/14 promossi (F2 con filtro: +9,9%/anno, DD −22,8% in prova, ma sotto T40 del mercato). Fase 2b (F6+F7 insieme, una volta) quando i dati Tiingo sono completi o al più tardi il 31/03/2027 con --chiusura
4. [~] Fase 2a rivista: RISULTATI-2a.md, lezione 154; placebo mensile corretto prima della 2b (ADDENDUM 2). Dopo la 2b: revisione, lezione nuova (155 o successiva)
5. [ ] Se passa qualcosa: segnali sui perp TradFi di Hyperliquid, registro sulla carta, scheda Scanner (pubblicazione dopo ok utente)

## Decisione 21/12 sera
Utente: niente abbonamento Tiingo; chiesto poi di «aggirare» i limiti → rifiutato (violerebbe le condizioni d'uso). Poi «Ok fai
te» → scelta: piano gratuito, lotti mensili (lotto 1 il 21/12; lotti 2–3 il 02/01 e 02/02 con il task programmato
trig_0118e1xEUBh9bR2XUzuyfRSP), cache privata rinnovata ogni lunedì dal workflow (job «mantieni»), regole dello studio invariate.
Fase 2b (F6+F7 insieme, una volta) quando i dati sono completi, al più tardi il 31/03/2027.
Nota: la sessione di ricerca può non esistere più a febbraio (chiave privata nello scratchpad): in quel caso far girare la
fase 2b direttamente nel workflow (dati nella cache privata, solo risultati derivati come artifact) o rigenerare la coppia di chiavi.
