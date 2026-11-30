# STATO – dati Coinalyze e verifica dati (30/11/2026)

Stato: COMPLETATO (una decisione aperta per l'utente)
Classe: medio · Sonnet 5.5, effort medio

- [x] Modulo radar/coinalyze.py (funding, OI, flusso taker, liquidazioni Binance/Bybit/OKX), secret COINALYZE_API_KEY
- [x] Verifica: funding Binance Coinalyze = archivio ufficiale (30 giorni, scarto 1e-17); flusso perp archivio vs Coinalyze corr 0,99997
- [x] Riga "Flussi Binance + Bybit + OKX dal vivo" nella pre-analisi; render 400/1280 ok
- [x] Avviso Telegram "test falliti" delle 09:02: test rotto dal primo funding_live.csv, corretto (f7dff95), giri successivi verdi
- [x] Pre-analisi a 400 px: valori lunghi a capo (Liquidazioni più vicine)

Decisioni aperte
- Funding del mese in corso: Coinalyze come fonte prioritaria al posto della ricostruzione dal premio (scarto max 0,0037%/giorno, media 7g 0,0169% vs 0,0163%: oggi nessun effetto sulle soglie). Cambia dati di W3: serve approvazione.
- [x] Capitale: 60.000 $ totali = 30.000 BTC (RADAR_CAPITAL) + 30.000 ETH (RADAR_ETH_CAPITAL), 50/50 come da research/peso_btc_eth: configurazione già corretta (30/11).
- [x] Funding del mese in corso: Coinalyze prima fonte (BTC ed ETH). Test su ottobre contro l'archivio ufficiale: Coinalyze
      errore 1e-17, premio 3,6e-6 (BTC) e 7,6e-6 (ETH) di media. Trade storici e posizione di oggi identici per BTC ed ETH.
      Trovato e corretto: mappa ora→pagamento sfasata di 8 ore nella prima versione (mai usata: il premio aveva la precedenza).
