# STATO · Delta volume Binance: previsione di discesa? (assorbimento)
Stato: COMPLETATO (lato studio; dati Bybit/liquidazioni dell'agente da salvare alla sua consegna)

## Prompt originale (per intero, 06/12/2026)
[screenshot TradingView BTCUSDT 1m Binance perp, 05/12 01:15–04:30: Delta Volume BINANCE −6 M$ alle ~04:24, Delta Volume
(6 venues) positivo, Liquidations (9 venues) 0, prezzo fermo a ~44.350]
"Analisi screenshot
Delta Volume BINANCE
Delta Volume 6 VENUES
Liquidations FUTS
Scarica questo dato da binance
Analizza se questa indicazione può fornire indicazione per la nostra strategia
Analizza se può essere una previsione, danto delta volume negativo, più probabilità nelle prossime ore di una discesa.
Confronta con anche volumi di acquisto se idea regge perché se viene assorbito ok ma sennò può essere la discesa
Backtesta
Compara
Comfronta
Produci risultato e analisi"
Seguito: «Procedi con tutto» (scheda di avvio accettata: Opus, effort alto, tutto A).

## Scelte (tutto A)
- Bybit/OKX non scaricabili in modo pulito → Binance perp + spot, limite dichiarato.
- Soglie dell'evento: 3 livelli fissati da me prima dei risultati (PREREG committato da solo).
- Se regge: solo anteprima di un indicatore di contesto, niente pubblicazione, W3.2 non si tocca.

## Fasi
1. Dati: minuti BTCUSDT perp e spot (data.binance.vision) dal 2020 [ ] · Bybit/OKX + liquidazioni storiche [ ]
2. PREREG committato prima dei risultati [x] d11a7d6 (research/delta_volume/PREREG.md)
3. Backtest e confronti (H1 delta negativo → discesa; H2 solo se non assorbito/confermato) [x] 06/12 ~10:10
   - H1/H2 fatti (bt/prepara.py, bt/analisi.py): H1 RESPINTO, H2 RESPINTO (0 soglie su 3; H2 cambia segno P1→P2)
   - Deviazioni 1–17 in PREREG.md (scritte prima dei risultati che ne dipendono)
   - H4 (liquidazioni Binance coin-margined 2023-06 → 2024-10): gruppo SENZA quasi vuoto (4–38 eventi) → non conclusivo
   - H3 con Bybit (2020-03-25 → 2026-12-03): solo Binance rarissimo (6–28 eventi/periodo), segni opposti P1/P2 → non conclusiva; spot come confronto, stesso quadro
   - Prova in capitale (bt/operativa.py): short a ogni VENDITA brucia il capitale in ogni soglia/periodo
   - Caso screenshot: risultati/caso_0512.md (05/12 z ≈ −0,4…−0,7: rumore; screenshot probabilmente del 06/12)
   - Risultati: research/delta_volume/RISULTATI.md, risultati/
4. Revisione critica [ ]
5. Rapporto research/delta_volume/README.md + caso del 05/12 04:24 [ ]

## Prossima azione
Revisione critica (fase 4) dalla sessione principale; README/lezione per RESEARCH.md da proporre; nessun commit fatto.

(precedente) Attendere i due agenti dati (Binance 1m perp+spot; Bybit/OKX+liquidazioni); poi agente radar-ricerca per il backtest secondo PREREG.

## Esito (06/12)
Revisione critica fatta (ricalcolo indipendente, nessun errore di codice). Verdetto: H1 RESPINTO, H2 RESPINTO per instabilità,
H3 NON TESTATA (6–28 eventi «solo Binance»), H4 NON TESTABILE. Rapporto research/delta_volume/RISULTATI.md; lezione 137 in
RESEARCH.md; errore operativo registrato (deviazioni committate un minuto dopo i primi risultati). W3.2 invariata, nessun indicatore.
