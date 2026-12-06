# PREREG · Delta volume Binance al minuto: un picco di vendite a mercato prevede una discesa?

Scritto il 06/12/2026 PRIMA di scaricare o guardare i dati di questo studio; committato da solo. Ogni modifica successiva va in
una sezione «Deviazioni» datata, con il motivo, senza cancellare il testo originale.

## Domanda dell'utente
Screenshot BTCUSDT perp Binance 1m del 05/12/2026: delta volume Binance di circa −6 M$ in un minuto, delta su 6 exchange
positivo, liquidazioni 0, prezzo fermo. «Un delta molto negativo dà più probabilità di una discesa nelle prossime ore? Se viene
assorbito ok, sennò può essere la discesa.»

## Dati
- Binance BTCUSDT perp (USDⓈ-M) e spot, klines 1m da data.binance.vision, 2020-01-01 → 2026-12-05.
- delta_usd = 2·taker_buy_quote − quote_volume (per minuto). Prezzo: close del perp.
- Conferma da altri exchange: Bybit BTCUSDT perp al minuto se disponibile (periodo dichiarato in FONTI.md), altrimenti lo spot
  Binance come seconda sede. Liquidazioni: orarie, solo nel periodo in cui esistono (dichiarato); analisi secondaria.

## Evento (definito una volta, nessuna altra soglia)
Normalizzazione relativa (lezione 98: niente soglie assolute): z = delta_usd del minuto / deviazione standard di delta_usd nei
1.440 minuti precedenti (finestra mobile, solo passato). Evento VENDITA al minuto t se z ≤ −S, con S ∈ {6, 10, 15}.
Eventi simmetrici ACQUISTO (z ≥ +S) calcolati come controllo di simmetria.
De-sovrapposizione: dopo un evento, il successivo dello stesso tipo conta solo se passano almeno 240 minuti (tiene il primo).
Ingresso della misura: close del minuto t+1 (il minuto dell'evento è chiuso e noto; un minuto di latenza).

## Esiti
Rendimento logaritmico del perp da close(t+1) a close(t+1+h), h ∈ {60, 240, 720, 1.440} minuti. Misure: media, mediana,
quota di esiti negativi, peggior discesa (minimo low) entro h.

## Ipotesi
- H1 (principale): dopo un evento VENDITA il rendimento a h = 240 è più basso di quello dei minuti di controllo.
- H2 (assorbimento, principale): fra gli eventi VENDITA, quelli NON assorbiti hanno rendimento a 240 più basso degli assorbiti.
  Impatto atteso: regressione (solo dati passati, ultimi 30 giorni) del rendimento del minuto t su delta_usd/quote_volume e
  log(quote_volume). Residuo = rendimento reale del minuto t + minuto t+1 meno impatto atteso.
  ASSORBITO se il residuo è ≥ 0 (il prezzo è sceso meno dell'atteso o è salito); NON ASSORBITO se < 0.
- H3 (conferma, secondaria): VENDITA con delta della seconda sede nello stesso minuto ≤ 0 («confermato») contro > 0
  («solo Binance», il caso dello screenshot).
- H4 (liquidazioni, secondaria e solo dove ci sono i dati): con/senza liquidazioni long nell'ora dell'evento.

## Controllo (placebo)
Per ogni evento, 20 minuti di controllo estratti a caso nello stesso mese, stessa ora UTC ±1, con volatilità delle 24 ore
precedenti nello stesso quintile, esclusi i 240 minuti intorno a qualunque evento. Differenza evento − controllo con intervallo
di confidenza al 95% bootstrap a blocchi per giorno (2.000 ricampionamenti).

## Periodi
P1 (costruzione) 2020-01-01 → 2023-12-31; P2 (fuori campione) 2024-01-01 → 2026-12-05. Nessuna scelta si fa guardando P2.

## Criterio di successo (tutto deve valere)
Per H1 o H2, in almeno 2 soglie S su 3:
1. differenza a h = 240 nel verso atteso con IC 95% che esclude lo zero in P1 E in P2 separatamente;
2. almeno 30 eventi per periodo nel gruppo testato;
3. supera la correzione di Holm sui test principali (2 ipotesi × 3 soglie × 2 periodi = 12 test, α 5%);
4. regge alla prova operativa: short di prova all'ingresso t+1 per 240 minuti, commissioni taker 0,055% per lato e
   slittamento 0,02% per lato, risultato medio per operazione > 0 in P1 e in P2;
5. il risultato non dipende da pochi casi: togliendo il 10% di eventi migliori resta nel verso atteso.
Se fallisce: verdetto RESPINTO; nessuna variante nuova su questi dati (eventuale nuova ipotesi solo in avanti, dal 06/12/2026).

## Uso per W3.2 (solo se passa)
W3.2 è settimanale: nessuna modifica alle regole. Solo anteprima di un indicatore di contesto (Pre-analisi/Posizioni), da
proporre all'utente; non pubblicato senza la sua scelta.

## Caso dello screenshot
Il minuto del 05/12/2026 (~04:24, delta perp ≈ −6 M$) viene riportato con z, assorbimento, conferma e cosa è successo dopo:
è un caso illustrativo, fuori dai periodi P1/P2 e non entra nella decisione.
