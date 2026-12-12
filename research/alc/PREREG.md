# PREREG · ALC Ultimate su dati reali (research/alc)

Data: 12/12/2026. Stato: **FASE 1** (lezione 132): preregistrazione, codice e test. Sui dati reali sono stati fatti solo
conteggi (par. 3), nessun esito. Il PREREG va committato insieme al codice **prima** di qualunque esecuzione su dati reali; ogni
deviazione si scrive in fondo e si committa prima di rilanciare.

Richiesta dell'utente: «Migliora i dati dietro e dimmi poi la % previsione»; «non solo Bybit». File di partenza in
`originale/` (sola lettura): `ALC_Ultimate_conversazione.md` (mosse 2 e 3, criteri per tenere un blocco), `verifica_alc.py`.

**Attesa a priori: nessun vantaggio.** Unica misura reale dell'autore: 46,9% su 1.303 previsioni (~109 indipendenti, IC
37,5–56,3%). Lezioni 78 e 82 (nessun vantaggio intraday dopo i costi), 81 (liquidazioni stimate né calamita né supporto), 144
e 145 (spinte e failed breakout: rumore dopo Holm e senza i 3 migliori).

## 1. Oggetto

- **Engine originale** = classe `Engine` di `originale/verifica_alc.py`, importata così com'è (`alc_engine.py`), default del
  file: preset Custom, Auto-learn attivo, livelli 25/50/100x, MMR 0,5% (Bybit), PROXY di volume (come l'utente su
  TradingView e lo streamer: «PROXY/NORMAL»).
- `EngineX` copia `Engine.step` riga per riga con quattro aggiunte spente per default (ablazioni del bias, delta reale,
  registro completo degli sweep). Test: con i default riproduce l'originale candela per candela (P_UP, livelli, proiezioni,
  percorsi, sweep, pesi appresi), in PROXY e in OI, con pesi fissi o appresi (`test_alc.py`).
- Differenza dichiarata da TradingView: l'Engine gira di continuo dal 01/01/2020 (TradingView ne calcola 2.000–3.000
  candele). L'Auto-learn quindi impara su tutta la storia; le misure partono dal 01/01/2021.

## 2. Varianti (8, fissate ora)

| Codice | Cosa cambia | Misure su cui differisce da V0 |
| --- | --- | --- |
| V0 | Engine originale con i default | P, R, PA, B |
| A1 | ablazione magnete: ingresso del bias = 0 (punteggio e Auto-learn) | P, R |
| A2 | ablazione flusso (CVD): ingresso = 0 | P, R |
| A3 | ablazione esito dello sweep: ingresso = 0 | P, R |
| A4 | percorso senza «sweep prima» (`sweep_max_atr = −1`) | PA |
| D1 | (a) OI reale Binance al posto del PROXY di volume (`use_oi`) | P, R, PA, B |
| D2 | (b) delta taker reale al posto del CVD stimato dalla candela | P, R, PA |
| D3 | (c) MMR Binance 0,4% al posto di Bybit 0,5% | P, R, PA, B |

- Ablazioni: con l'Auto-learn attivo mettere `w_magnet = 0` cambierebbe solo il peso iniziale (l'Auto-learn lo
  riapprenderebbe); per questo si azzera l'**ingresso** del blocco. Il percorso non cambia (usa la propria direzione dal
  magnete e il proprio CVD), tranne A2 dove il percorso non si valuta.
- D1: OI Binance `sum_open_interest` (colonna 2 dei metrics, in unità base come l'OI Bybit) alla fine della candela, se manca
  quello d'inizio (stessa regola di `oi_for_bar`); OI ≤ 0 o assente = nessun dato, e per quella candela l'Engine torna al
  PROXY da solo (audit del 30/10, errore 1). ETH ha l'OI solo dal 12/2021: nel 2021 D1 su ETH coincide con V0.
- D2: delta = volume × (2 · taker_buy_quote / quote_volume − 1), cioè lo squilibrio taker misurato in quote e riportato in
  unità base, così il denominatore dell'Engine (somma dei volumi) resta lo stesso. Soglie invariate (cvd_thr 5%, scala 0,15
  del flusso): non si ricalibrano. Candele con quote_volume 0: delta 0.
- D3: Binance USDⓈ-M BTCUSDT ed ETHUSDT, scaglione 1 (0–300k USDT) MMR 0,40%, scaglione 2 0,50%, scaglione 3 0,65%
  (endpoint pubblico dei brackets letto il 12/12/2026, aggiornato il 19/08/2025). Per BTC/ETH la differenza con Bybit (0,5%)
  sposta i livelli di circa 0,1% del prezzo: **cambia poco per costruzione**. Si usa lo scaglione 1 per tutte le leve, come
  l'originale fa con Bybit; gli scaglioni storici non sono disponibili (non point-in-time).

## 3. Dati e conteggi (solo conteggi, nessun esito)

- Binance perp USDT-M, klines 1m dalla cache (SQ_CACHE, scaricate e verificate con sha256 da
  `research/scalping_squeeze/sq_data.py`), lette **per posizione** (con e senza intestazione, lezione 144): open, high, low,
  close, volume, quote_volume, taker_buy_volume, taker_buy_quote_volume. 01/2020 → 30/11/2026, 0 minuti mancanti.
- Aggregate a 5m e 15m (`alc_data.py build`): 727.488 candele 5m e 242.496 candele 15m per asset, nessuna parziale.
  Sviluppo 420.768 / 140.256, prova 201.312 / 67.104. Candele con quote_volume 0: BTC 66 / 16, ETH 47 / 10.
- OI 5m: BTC 656.582 campioni dal 09/2020 (481 ≤ 0), ETH 525.748 dal 12/2021 (215 ≤ 0); candele 5m con OI: BTC 656.527,
  ETH 525.616.
- Funding: non usato (proiezioni di al massimo 100 candele = 8 h a 5m, 25 h a 15m; i costi sono le commissioni).
- **Liquidazioni reali** (`data/liqsnap`, formato in `radar/liqsnap.py`): non sono liquidazioni avvenute ma **posizioni aperte
  con il loro prezzo di liquidazione**, aggregate in fasce dello 0,25% entro ±15% dal prezzo, una fotografia l'ora.
  Hyperliquid BTC: 496 fotografie dal 11/11/2026 14:04 al 03/12/2026 07:20; **coperte dalle candele Binance (fino al
  30/11): 440 in 20 giorni** (circa 3 settimane, non 6), nozionale mediano in fascia 181 M$. Lighter BTC: 393 coperte, 15 M$.
  ETH: nessuna fotografia in questo ramo (un altro ramo ne ha 9 dal 09/12, fuori dalle candele): **lift ETH non misurabile**.
  Hyperliquid limita BTC a 40x (documentazione, non riverificata oggi): le fasce 50x e 100x non possono contenere posizioni
  isolate a quella leva; il loro lift misura solo la distanza dal prezzo, non la leva.

## 4. Campioni, costi, molteplicità

- Calcolo dal 01/01/2020 (riscaldamento), misure su ciò che **nasce** dal 01/01/2021. **Sviluppo** 01/01/2021 → 31/12/2024,
  **prova** 01/01/2025 → 30/11/2026. Stessi parametri su BTC ed ETH, 5m e 15m; risultato per asset e timeframe.
- Commissioni 0,05% per lato su ingresso e uscita. Uscita allo stop al prezzo dell'invalidazione, all'apertura se il prezzo
  l'ha già superata; al target al prezzo del target; stop prima del target se nella stessa candela (regola dell'originale).
- **Holm, m = 8** (varianti preregistrate) dentro ogni famiglia (misura × asset × timeframe × campione), separato per
  sviluppo e prova. **Confronti con V0: Holm, m = 7.** Nessuna correzione fra famiglie: il verdetto chiede il superamento in
  sviluppo **e** in prova.

## 5. Misure

1. **Lift (mossa 2)**, solo BTC. Per ogni fotografia: le fasce dell'Engine alla chiusura dell'ultima candela prima della
   fotografia (≤ 60 min), larghe 0,3 ATR. Per lato (long sotto il prezzo contro le fasce long, short sopra contro le short),
   nella finestra ±X con fasce intere: catturato = Σ nozionale della fascia × quota della fascia coperta dalle zone; atteso =
   nozionale totale × quota dello spazio coperto. Lift = Σ catturato / Σ atteso su tutte le ore (≈ 1: le stime non
   contano; > 1,5: catturano liquidità vera). La risoluzione è la fascia dello 0,25% (le zone sono ~0,05%): si misura se le
   zone cadono nelle fasce più cariche. IC 95% bootstrap a blocchi giornalieri. **Placebo**: le fasce di 1…7 giorni prima,
   in distanza relativa dal prezzo di allora, contro il nozionale di oggi (stessa geometria, posizione sbagliata).
   **Principale**: V0, 5m, Hyperliquid, ±5%, entrambi i lati, tutte le leve. **Passa** se lift ≥ 1,5, IC inferiore > 1 e
   lift sopra tutti e 7 i placebo. Descrittivi (stessa tabella, nessun verdetto): per lato, per leva (25x/50x/100x), ±3% e
   ±10%, 15m, D1 e D3, Lighter.
2. **P · precisione del bias** (la «% previsione»): una previsione ogni H = 12 candele (indici multipli di 12, nessuna
   sovrapposizione), direzione di P↑ se |score| ≥ 20; esito = segno di c[i+12] − c[i], escluse le mosse < 0,25 ATR (stessa
   regola dell'Auto-learn). Precisione, IC di Wilson, p binomiale esatto unilaterale contro 50%.
3. **R · aspettativa delle proiezioni**: ogni proiezione dell'Engine (cambio di bias, target al cluster, invalidazione),
   netta delle commissioni, scadute valutate alla chiusura. Media, p bootstrap a blocchi settimanali (unilaterale), media
   senza le 3 migliori, **placebo di direzione**: stessa entrata, stesso target e stop riflessi, direzione a caso per
   proiezione (1.000 estrazioni), p = quota di estrazioni ≥ osservato. Proiezioni mai chiuse (scartate dalla lista di 50
   dell'originale) contate e dichiarate.
4. **PA · percorso contro scenario opposto**: come `summarize_paths` (uno scenario ogni 6 candele, target entro 1,5× il
   tempo stimato, opposto alla stessa distanza). Differenza target − opposto, p bootstrap settimanale unilaterale; più
   «con sweep prima» e «sweep avvenuto prima del target» descrittivi.
5. **B · Bounce Rate degli sweep contro la base**: esiti BOUNCE/CASCADE dell'originale (0,5 ATR, 5 candele). Base: per ogni
   sweep 20 tocchi casuali di un livello alla stessa distanza in ATR dalla chiusura precedente, stesso lato, con la candela del
   tocco che chiude alla stessa distanza dal livello (±0,1 ATR), presi entro ±3 giorni (stesso regime di volatilità), stessa
   regola d'esito. Misura quindi solo il movimento **dopo** la chiusura della candela dello sweep (l'unico negoziabile).
   Differenza BR − base, p bootstrap settimanale bilaterale. Sweep senza tocchi abbinati: contati e dichiarati.
6. **Strategia descrittiva** (non è un criterio): 10.000 $ a 1x, una proiezione alla volta, commissioni incluse, dal
   01/01/2021, per periodo: capitale finale, rendimento, DD giornaliero, trade, WR, MAR; contro il buy & hold dello stesso
   asset. Riferimento (non ricalcolato qui): W3.2 su BTC settimanale 78.474 $, DD −21,1%.

## 6. Criteri e verdetti (soglie del file + lezioni 144 e 145)

Una cella (variante × misura × asset × timeframe) **passa** se in sviluppo **e** in prova:
- **P**: ≥ 100 previsioni indipendenti, precisione ≥ 53%, p Holm < 0,05, precisione senza le 3 settimane migliori ≥ 53%;
- **R**: ≥ 100 proiezioni, media > 0 R, p Holm < 0,05, media senza le 3 migliori > 0, placebo di direzione p < 0,05;
- **PA**: ≥ 100 scenari, target − opposto ≥ 5 punti, p Holm < 0,05, ≥ 5 punti senza le 3 settimane migliori;
- **B**: ≥ 100 sweep, |BR − base| ≥ 5 punti, p Holm < 0,05, stesso segno e ≥ 5 punti senza le 3 settimane migliori.

Verdetti per blocco, asset e timeframe:
- V0: «vantaggio» se passa, altrimenti «nessun vantaggio».
- Ablazioni: **tenere** se V0 passa e togliere il blocco peggiora (Δ < 0, p Holm < 0,05 in entrambi i campioni);
  **correggere** se toglierlo migliora allo stesso modo; altrimenti **scartare come segnale** (resta contesto visivo).
- Dati migliori (D1–D3): «dati migliori» se Δ > 0 con p Holm < 0,05 in entrambi i campioni (Δ appaiato sulle stesse
  settimane), più «e vantaggio» solo se la variante passa anche il criterio assoluto; «peggiora» se Δ < 0 allo stesso modo.
- **Vicini** (solo per le celle che passano): 4 per misura, stesso criterio (p grezzo < 0,05) in entrambi i campioni, ne
  servono ≥ 3: P e R `bias_thr` 10/30, `learn_h` 6/24; PA `path_speed` 0,25/0,50, `sweep_max_atr` 3/5; B `bounce_atr`
  0,35/0,75, `horizon` 3/8. Altrimenti «fragile».
- Risposta all'utente («% previsione»): la precisione di V0 (e della variante dati migliore, se ce n'è una) con IC, per
  asset, timeframe e campione.

## 7. Test di onestà (fatto, dati sintetici)

Passeggiata aleatoria a 1 minuto aggregata a 5m (martingala, volatilità a regimi, massimi e minimi dal ponte browniano,
volume legato a |rendimento|, quota taker e OI casuali), 200.000 candele, 2 semi × V0/D1/D2, misure dopo 10.000 candele.
Soglie: |P − 50%| ≤ 2 punti e p bilaterale ≥ 0,001; R lordo in [−0,20; +0,05] e non > 0 con p < 0,01; |PA| ≤ 2 punti o
p ≥ 0,01; |B| ≤ 3 punti o p ≥ 0,01. **Esito: PASSA** (`onesta.txt`): P 50,4–50,8%, R lordo −0,012…+0,027, PA −0,2…+0,4
punti, B −0,2…+0,2 punti. Su 12 semi in più la precisione media è 49,8%.

Sviluppo del test (solo dati sintetici, prima di qualunque dato reale): (1) con massimi/minimi generati come rumore sui
prezzi al minuto l'R lordo usciva +0,02…+0,06 anche su ingressi a caso: lo stop eseguito al prezzo esatto «regala» lo
scavalcamento di un percorso discreto. Corretto il generatore (ponte browniano); su dati reali le uscite ai prezzi esatti
restano lievemente ottimistiche (nessuno slippage). (2) La prima base del Bounce Rate (tocchi casuali alla sola stessa
distanza) dava +2–3 punti su dati casuali per il regime di volatilità e per la chiusura della candela dello sweep: da qui
l'abbinamento locale (±3 giorni) e sulla chiusura (±0,1 ATR) del par. 5.

## 8. Tempi (dati sintetici)

Engine 58–61 µs per candela (V0, D1, D2): un'esecuzione 5m dal 2020 (727.488 candele) ≈ 45 s, 15m ≈ 15 s; 32 esecuzioni
≈ 16 minuti di CPU, ~5 minuti con 4 processi. Prova a secco dell'intera pipeline (backtest, verdetti, lift, vicini) su
sintetici di 40.000 candele 5m e 14.000 15m: esecuzioni 16 s, misure 36 s, lift 39 s su 440 fotografie finte (lift ≈ 1,0
come deve). Stima su dati reali: backtest 20–30 minuti (le misure crescono con il numero di sweep e proiezioni), lift ~1
minuto. **Nessun sottoinsieme**: si usano 5m e 15m interi dal 2020.

## 9. Ordine dei comandi (FASE 2, dopo il commit)

```
python3 -I research/alc/test_alc.py           # 29 test
python3 -I research/alc/alc_run.py onesta     # deve dire PASSA (lo richiede anche backtest/lift)
python3 -I research/alc/alc_run.py backtest   # risultati.csv, confronti.csv, verdetti.csv, equity.csv
python3 -I research/alc/alc_run.py lift       # lift.csv
python3 -I research/alc/alc_run.py vicini     # vicini.csv, solo se qualche cella passa
```
Poi README.md (italiano, tabella e verdetto) e testo proposto per la lezione in RESEARCH.md.

## 10. Limiti dichiarati

Lift su 20 giorni e un solo asset: potenza bassa, nessuna calibrazione dei pesi per leva da 3 settimane; posizioni aperte e
non liquidazioni eseguite; Hyperliquid ≠ Bybit/Binance (leve e trader diversi). Scenari del percorso e proiezioni si
sovrappongono nel tempo: l'inferenza usa blocchi settimanali. Soglie dell'originale non ricalibrate per il delta reale.
Nessuna modifica a radar/, data/, tests/ o RESEARCH.md.

## Deviazioni

(nessuna)
