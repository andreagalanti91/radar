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

## Deviazioni
Scritte il 06/12/2026 dall'agente di ricerca PRIMA di eseguire qualunque calcolo sui rendimenti (dettagli non coperti dal testo
originale; nessuna soglia, orizzonte, periodo o criterio cambiato).

1. **Minuti a volume zero del perp (369, fermi Binance)**: delta = mancante; non sono eventi né controlli e non entrano nella
   deviazione standard mobile né nella regressione. Il prezzo (close) resta quello pubblicato.
2. **Deviazione standard mobile**: sui 1.440 minuti precedenti a t (t escluso), ddof = 1, solo minuti validi; serve almeno
   1.200 minuti validi su 1.440, altrimenti z non è definito. Quindi il primo z possibile è il 02/01/2020.
3. **De-sovrapposizione**: separata per tipo (VENDITA/ACQUISTO) e per soglia S; un evento conta se sono passati ≥ 240 minuti
   dall'ultimo evento CONTATO dello stesso tipo e soglia. Periodo assegnato in base al minuto t dell'evento; gli esiti di un
   evento di fine P1 possono usare prezzi del 2024 (non è look-ahead per la regola). Eventi senza h minuti di futuro nei dati
   sono esclusi per quell'h.
4. **Rendimento e peggior discesa**: r_h = ln(close[t+1+h]/close[t+1]); peggior discesa = ln(min(low[t+2 … t+1+h])/close[t+1]).
5. **Regressione dell'impatto (H2)**: r_m = ln(close_m/close_{m−1}) = a + b·(delta_m/quote_volume_m) + c·ln(quote_volume_m),
   OLS con intercetta, rifatta ogni giorno UTC D sui minuti validi dei 30 giorni UTC precedenti (D−30 … D−1; il giorno D
   escluso); il primo giorno stimabile è il 31/01/2020 (eventi prima: fuori da H2). Impatto atteso = previsione per il minuto t
   + previsione per il minuto t+1 (entrambi noti alla chiusura di t+1); residuo = r_t + r_{t+1} − impatto atteso.
   Se il minuto t+1 ha volume zero, la sua previsione è 0.
6. **Controlli**: volatilità delle 24 ore = deviazione standard dei rendimenti a 1 minuto nei 1.440 minuti precedenti;
   quintili calcolati fra i minuti validi dello stesso mese di calendario (servono solo all'abbinamento, non alla regola).
   Ora UTC ±1 circolare (23 → 22, 23, 0). Esclusione: ±240 minuti intorno a ogni minuto con |z| ≥ 6 (eventi grezzi, prima
   della de-sovrapposizione, entrambi i tipi). 20 controlli senza reinserimento per evento; se la cella ne ha meno di 20 si
   estrae con reinserimento; se è vuota si toglie il vincolo del quintile (contato e dichiarato nei risultati).
   Seed fisso 20261206 per controlli e bootstrap.
7. **Bootstrap a blocchi per giorno (H1 e tabelle evento − controllo)**: per evento d_i = r_evento − media dei suoi 20
   controlli; si ricampionano con reinserimento i giorni UTC che hanno eventi (2.000 volte) e si fa la media dei d_i.
   **H2**: stesso ricampionamento dei giorni, statistica = media(non assorbiti) − media(assorbiti). IC 95% percentile.
   p bilaterale = min(1, (2·min(k≤0, k≥0) + 1)/(B + 1)), k = numero di ricampionamenti; Holm sui 12 p (H1 e H2 × 3 S × P1, P2), α 5%.
8. **Criterio 2 per H2**: almeno 30 eventi sia nel gruppo NON assorbiti sia negli ASSORBITI, per periodo.
9. **Criterio 4 (prova operativa)**: per H1 short su tutti gli eventi VENDITA, per H2 solo sui NON assorbiti; esito per
   operazione = −(e^{r240} − 1) − 2·(0,055% + 0,02%); funding ignorato (≤ 1 pagamento in 240 minuti, dichiarato come limite).
10. **Criterio 5**: in ciascun periodo si tolgono il 10% (arrotondato per eccesso) degli eventi più favorevoli all'ipotesi
    (H1: d_i più negativi; H2: r240 più negativi fra i NON assorbiti) e la differenza deve restare < 0.
11. **Criterio 1**: «nel verso atteso» = differenza < 0 e IC 95% tutto sotto lo zero.
12. **Caso dello screenshot**: il 05/12/2026 cade dentro P2 (che finisce il 05/12 compreso): i suoi minuti restano nel campione
    P2 come tutti gli altri (la regola non li tratta a parte); il caso illustrativo è riportato in più e non pesa sul verdetto.
13. (06/12, prima dei risultati) Se anche senza quintile la cella (mese, ora ±1) è vuota, i controlli si estraggono da tutto il
    mese (contato nei risultati). Motivo: l'esclusione ±240 minuti intorno a ogni |z| ≥ 6 lascia circa 1,07 M di minuti
    su 3,64 M come controlli possibili, e alcune celle restano vuote.
14. (06/12, prima di eseguire H3) **H3**: CONFERMATO se il delta della seconda sede nello stesso minuto t è ≤ 0, SOLO BINANCE
    se > 0; minuto mancante (o a volume zero) nella seconda sede → evento escluso da H3. Statistica: CONFERMATO − SOLO BINANCE
    sul rendimento a h (atteso < 0), IC95 bootstrap a blocchi per giorno; più ciascun gruppo contro i suoi controlli.
    Secondaria: niente Holm né criteri di promozione; si riporta solo la direzione e l'IC.
15. (06/12, prima di eseguire H4) **H4**: liquidazioni long = somma di long_liq_usd di tutte le fonti di altri/liq_1h.csv
    nell'ora UTC che contiene t; CON se > 0, SENZA se = 0 (ora assente nel file ma dentro la copertura = 0). Eventi fuori
    dalla copertura del file esclusi. L'ora contiene fino a 59 minuti dopo t: è un'analisi descrittiva, non una regola.
16. (06/12, dopo aver letto altri/FONTI.md e PRIMA di eseguire H4; corregge il punto 15) Le fonti di liq_1h.csv non vanno
    sommate (coprono ore diverse e alcune hanno solo le ore con eventi). H4 usa solo le fonti complete con righe a zero:
    `binance_cm_BTCUSD_PERP` (2023-06-25 → 2024-10-14, 6 giorni mancanti) e, se presente nel file al momento del calcolo,
    `gate_BTC_USDT`; un'ora è coperta se la fonte ha la riga (ora assente = esclusa, non zero); se entrambe coprono la stessa
    ora vale binance_cm. Escluse le fonti `radar_*` (zero non distinguibile da un buco; parziali). Sono mercati piccoli
    (coin-margined Binance, Gate): «CON» misura liquidazioni su una sede minore, non su Binance USDT-M.
17. (06/12, prima di eseguire H3) Seconda sede per H3 = **Bybit BTCUSDT perp** (FONTI.md: disponibile dal 2020-03-25), usata
    solo nei minuti presenti nel file finale; eventi prima del 2020-03-25 o dopo l'ultimo giorno pubblicato, o in minuti senza
    trade su Bybit, esclusi da H3. Per confronto, la stessa tabella con lo spot Binance (seconda sede prevista dal PREREG in
    assenza di Bybit) è riportata come secondaria della secondaria, senza scelta fra le due dopo i risultati.
18. (06/12, nota a posteriori senza effetto sulle regole) H3 eseguito con il file Bybit finale (2020-03-25 → 2026-12-03, unito
    alle 10:03 UTC); H4 con liq_1h.csv aggiornato alle 09:45 UTC, che contiene anche `gate_BTC_USDT` (9.600 ore).
