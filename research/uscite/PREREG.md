# PREREG · Strategia di uscita su W3.2: stop −20%, prese parziali, stop a scalini, guadagno protetto · 04/12/2026

Scritto PRIMA di qualsiasi rendimento delle varianti. Va committato insieme a `regole.py` (codice delle regole e del motore,
lezione 132) prima di eseguire la fase 2. Regole, parametri, vicini, criteri e divisione del lavoro non si cambiano dopo; ogni
idea nata dai risultati va in una nuova preregistrazione. W3.2 (`radar/weekly.py`) non si tocca: una variante che passa si
presenta all'utente, non entra nel tool.

## 1. Richiesta dell'utente
"Creare una strategia di uscita: guadagno protetto, stop a scalini, sia TP protetto sia SL. Dal momento in cui apro l'operazione,
se scende più del 20% dobbiamo stopparla. Quando è in profitto dobbiamo prendere profitti parziali (esempio 10% 15% 20%), però
studia i dati di tutto e dimmi tu la migliore strategia. Usa tutti i dati: exchange, opzioni, liquidazioni, orderflow."
Obiettivo: VIA DI MEZZO = proteggere i guadagni e ridurre le perdite senza far scendere il rendimento oltre una soglia.

## 2. Cosa è già noto (attesa dichiarata: sfavorevole)
- Lezione 109 (TP +10/12,5/15% totali, a metà, con rientro; trailing 1,5 ATRw dopo +10%): 0/8, 43–56k contro 78k $. Lezioni 73
  e 105 (uscite parziali tagliano le code), 88 (pareggio e uscita su flusso negativo costano), 116 (cascata a favore), 125 (MVRV:
  chiudere il long in euforia costa), 128 (opzioni: nessuna direzione), 101/133 (ridurre = effetto scala).
- Motivi nuovi per riaprire: (1) vincolo esplicito dell'utente (stop −20%), mai testato da solo; (2) criterio diverso: non
  "battere W3.2" ma proteggere con un costo massimo del 10% di capitale, con il confronto obbligatorio a pari DD (lezione 101);
  (3) stop a scalini e limite di restituzione in % del prezzo d'ingresso, mai testati; (4) ETH come secondo campione; (5) dati
  nuovi: flusso dei 3 exchange, open interest e liquidazioni reali Coinalyze (la lezione 116 chiedeva liquidazioni reali).
- Entrate: NON si riapre lo studio (lezioni 94–134). Già bocciati per gli ingressi: COT, base dei future, funding
  multi-exchange, hash ribbon, flussi exchange (132); skew, put/call, DVOL (128); MVRV (125); OI/funding affollati come
  dimensione (133); flusso multi-exchange e timeframe (134); liquidazioni stimate e fasce (72, 81, 92); S/R, volumi, indicatori.

## 3. Dati, riferimento, percorsi (fase 1, descrittivo: operazioni già note)
- Frame congelati al 24/11/2026: BTC dal 2018 `w32_ufficiale/f_lungo` (Binance spot nel 2018), BTC dal 2021 `f_tool`, ETH
  `w32_asset2`. W3.2 = 242.755 $ / 84.820 $ / 39.572 $; `regole.py` senza regole la riproduce con scarto 0 (`verifica.txt`).
- Percorsi (`percorsi.py` → `percorsi.csv`, `percorsi.txt`): MFE/MAE dal prezzo d'ingresso, restituzione, giorni a +10/15/20/30%,
  tocchi di −10/−15/−20% prima di +10%, effetto conteggio dello stop −20%. Conteggi e copertura: `conteggi.txt`.
- Dati per le uscite (disponibili alla data, ritardo di un giorno, ultimo giorno del file scartato):

| Fonte | File | Storico valido per il segnale | Uso |
|---|---|---|---|
| Flusso perp Binance (pf14z) e funding | frame | BTC 11/2017 (proxy fino al 09/2019), ETH 04/2020 | già in W3.2 |
| Flusso perp Binance + Bybit + OKX | `dati/cz_storico.csv` | BTC 07/2020, ETH 01/2021 | F4-FLOW (IS + OOS) |
| DVOL Deribit | `opzioni_direzione/dati/dvol_*_1D.csv` | dal 03/2021, segnale dal 09/2021 | F4-DVOL (IS parziale + OOS) |
| MVRV CoinMetrics | `utxo_pl/mvrv.csv`, `dati_nuovi/data/mvrv/eth_mvrv.csv` | BTC 2015, ETH 2020 | F4-MVRV (IS + OOS) |
| Open interest dei 3 exchange | `dati/cz_oi_liq.csv` | dati dal 25/10/2022, segnale dal 27/04/2023 | F4-OI: solo OOS |
| Liquidazioni long/short dei 3 exchange | `dati/cz_oi_liq.csv` | dati dal 25/10/2022, segnale dal 25/12/2022 | F4-LIQ: solo OOS |
| Skew 25-delta settimanale | `opzioni_direzione/dati/settimanale_*.csv` | dal 01/2021 | non usato (lezione 128; una regola per fonte: DVOL) |
| OI Binance (archivio) | `data/metrics.csv` | dal 12/2021 | non usato (sostituito dall'aggregato) |
| Liquidazioni raccolte dal tool, book | `data/liquidations.csv`, `orderbook.csv` | dal 10–11/2026 | insufficiente |
| Candele 4h Binance | `timeframe/dati/*_4h.csv.gz` | dal 08/2017 | controllo d'ordine intragiornaliero (solo se una variante passa) |

## 4. Regole (codice: `regole.py`; percentuali sul prezzo d'ingresso eseguito; long e short a specchio)
Esecuzione: candele giornaliere. Gli stop scattano al tocco (livello, o apertura se apre oltre; slittamento 0,1% e commissioni di
W3.2), dal più protettivo. I livelli di F2/F3 si aggiornano sulla miglior CHIUSURA giornaliera (come il trailing di W3.2) e
valgono dal giorno dopo. Le prese F1 sono ordini a limite al tocco; nel giorno in cui scatta uno stop non si eseguono (prudente).
Le quote sono della quantità iniziale. Esposizione e ingressi = W3.2 (lo stop −20% NON cambia la dimensione). Dopo un'uscita
totale aggiunta: rientro "A" = logica di W3.2 invariata (primario); "N" = nessun rientro fino alla fine dell'operazione originale
(sensibilità). Tutte le famiglie F1–F5 includono F0; si riporta anche la riga "senza F0" (descrittiva).

| # | Id | Regola fissata ora | Vicini (descrittivi, criterio e) |
|---|---|---|---|
| 1 | F0 | stop a −20% dal prezzo d'ingresso | −15%, −25% |
| 2 | F1-G1 | 1/3 a +10%, 1/3 a +20%, resto con W3.2 | livelli ×0,75 e ×1,25 |
| 3 | F1-G2 | 25% a +10%, +15%, +20%, +30% (a +30% chiusa; poi rientro A) | livelli ×0,75 e ×1,25 |
| 4 | F2 | stop a scalini: a +A, +A+10, +A+20 … di miglior chiusura lo stop sale a (scalino − d). Griglia A {15, 20, 30} × d {10, 15, 20}, d ≤ A (8 configurazioni); UNA scelta in IS (§6). Esempio dell'incarico A 20, d 15: +20→+5, +30→+15, +40→+25 | configurazioni adiacenti della griglia |
| 5 | F3-T33 | dopo +15% di miglior chiusura: esce TUTTO se il guadagno scende del 33% dal massimo in chiusura | Z 25/40; attivazione +10/+20 |
| 6 | F3-T50 | come sopra, Z 50% | Z 40/60; attivazione +10/+20 |
| 7 | F3-M33 | come F3-T33 ma esce META (una volta), resto con W3.2 | come F3-T33 |
| 8 | F3-M50 | come F3-T50 ma esce META | come F3-T50 |
| 9 | F4-FLOW | dopo +15%: metà quando il flusso perp dei 3 exchange (media 3 giorni ritardata, come W3.2; pf14z del frame dove l'aggregato manca) è contro la posizione da 14 giorni consecutivi | 7 e 21 giorni |
| 10 | F4-DVOL | dopo +15%: metà quando il DVOL supera il 90° percentile dei 365 giorni precedenti (ampiezza attesa estrema, lezione 128) | 80° e 95° |
| 11 | F4-MVRV | dopo +15%: metà del long in euforia (MVRV sopra il 90° percentile dei 1.460 giorni precedenti), metà dello short in capitolazione (sotto il 10°): zone della lezione 125 | 5% e 20% |
| 12 | F4-OI | dopo +15%: metà quando l'OI aggregato in monete scende in 3 giorni più del 5° percentile dei 365 giorni precedenti con il prezzo contro la posizione (pulizia della leva dal proprio lato). SOLO OOS | 2,5% e 10% |
| 13 | F4-LIQ | dopo +15%: metà quando le liquidazioni giornaliere del proprio lato (long per un long) sono ≥ 5 × la mediana dei 90 giorni precedenti. SOLO OOS | 3× e 8× |
| 14 | F5 | combinazione: F0 + la griglia F1 e la protezione F2/F3 migliori in IS (§6) | vicini dei due componenti |

Holm su m = 14 (tutte, anche le non promuovibili). F4: una volta per operazione, all'apertura del giorno dopo il segnale; niente
dato = nessuna azione. F4-OI e F4-LIQ: definizione fissata alla cieca, nessun IS possibile → riportate come descrittive, NON
promuovibili da questo studio (al più registro su carta), ma contate in m.

## 5. Campioni e metriche
BTC dal 2018, BTC dal 2021, ETH dal 2021 (11/01), insieme = BTC + ETH dal 2021 a capitali separati (10.000 $ ciascuno). IS: BTC
2018–2022, ETH 2021–2022. OOS: 2023 → 24/11/2026 (riparte da 10.000 $, da flat). Per ognuno: capitale finale, rendimento, CAGR,
DD giornaliero, MAR, CAGR/DD, operazioni, win rate, perdita peggiore per operazione, restituzione mediana del guadagno massimo
(operazioni con MFE ≥ 10%; movimento realizzato pesato per quota), uscite aggiunte; W3.2 e buy & hold a fianco.

## 6. Scelte in IS (funzioni `scegli_f2`, `scegli_f5`: deterministiche, usano solo BTC 2018–2022 ed ETH 2021–2022)
Riferimento della scelta = F0 da solo (lo stop −20% è comune a tutte: si misura l'effetto marginale della regola; il giudizio
finale del §7 resta contro W3.2). Ammissibile in IS = capitale ≥ 90% del riferimento e perdita peggiore non peggiore su
entrambi i campioni. Punteggio = media di max(ΔDD/3, Δrestituzione/15). F2: la configurazione ammissibile con punteggio più alto fra quelle con almeno metà dei vicini di
griglia ammissibili (zona stabile; parità entro 0,05 → capitale più alto); se nessuna, si giudica l'esempio e si dichiara
"non selezionabile in IS". F5: griglia F1 con punteggio più alto + protezione (F2 scelta o F3) con punteggio più alto fra le
ammissibili. Chi esegue F2 e F5 scrive la tabella IS e la scelta PRIMA di lanciare l'OOS.

## 7. Criterio "via di mezzo" (tutti; funzione `giudica`)
a. Capitale finale ≥ 90% di W3.2 su BTC 2018, BTC 2021, ETH 2021 e insieme.
b. Protezione: DD giornaliero migliore di ≥ 3 punti OPPURE restituzione mediana ridotta di ≥ 15 punti, sull'insieme e su ogni
   campione in cui la regola agisce almeno una volta (dove non agisce mai il campione è neutro).
c. Perdita peggiore per operazione non peggiore di W3.2 (tolleranza 0,5 punti) sui tre campioni.
d. IS e OOS separatamente: (a) vale in BTC IS, ETH IS, BTC OOS, ETH OOS, insieme OOS; protezione non peggiore in ciascuno (DD
   entro 1 punto, restituzione entro 5); (b) vale sull'insieme OOS; la regola agisce sia in IS sia in OOS.
e. Vicini: ognuno tiene (a) sull'insieme 2021 e OOS e migliora DD o restituzione sull'insieme 2021.
f. Placebo (1.000 estrazioni, seme 20261204; statistica CAGR/DD dell'insieme in OOS): livelli a caso per F0–F3 e F5, giorni a
   caso con lo stesso numero di uscite per F4 (dettagli in `placebo`); p esatto, Holm m = 14, α 0,05. Un p basso con mediana del
   placebo sotto W3.2 non basta (lezione 133): decidono a–e, g, h.
g. Senza l'episodio migliore (finestra dell'operazione migliore di W3.2 azzerata per entrambe): capitale ≥ 90% e DD non peggiore.
h. Lezione 101: dove il DD migliora, il capitale deve superare quello di W3.2 a rischio ridotto (R < 0,25) allo stesso DD.
Caso finto provato prima (`conteggi.txt`): W3.2 a R 0,225–0,10 non passa mai a + b (a R 0,225: −5/−12% di capitale per 1,6–2,6 punti
di DD): il criterio non premia il solo effetto scala. Una regola che non fa nulla non passa (b).
F0 è un vincolo dell'utente: se non passa (b) si riporta comunque il suo costo (a, c, d, g) come scelta di rischio.
Esito: se più varianti passano si propone quella con il capitale più alto sull'insieme; se nessuna passa, W3.2 resta com'è.

## 8. Rischi dichiarati
- Pochi trade: 14 BTC dal 2021 (9 in OOS), 15 ETH, 23 BTC dal 2018; lo stop −20% scatta 0 volte su BTC dal 2021 (3/23 dal 2018,
  2/15 ETH): potenza quasi nulla per F0; "nessun miglioramento dimostrabile" ≠ "inutile".
- Lo stop del 15/10/2018 (short) nasce da uno spillo di Binance per il de-peg di USDT (7.680 $, altrove ~6.800 $): dipende dalla
  borsa. Lo si segnala nella tabella; si riporta BTC dal 2018 anche senza quell'evento.
- Candele giornaliere: l'ordine dentro la candela è risolto in modo prudente; una variante che passa va ricontrollata a 4 ore
  prima della proposta (lezione 13). Dal vivo il controllo è orario: l'esecuzione reale può essere peggiore del livello.
- Con il rientro A le uscite totali creano operazioni nuove (lezioni 109, 130): si riportano operazioni e WR di entrambi i modi.
- Liquidazioni Binance: dal 04/2021 il flusso pubblico è campionato (sottostima); la soglia è relativa alla mediana a 90 giorni.
- Prima del congelamento sono stati visti solo: percorsi di W3.2, conteggi delle operazioni toccate, W3.2 a rischio ridotto, le
  date e i prezzi delle uscite di 2 operazioni IS (controllo meccanico del codice) e una prova tecnica del placebo con una regola
  degenere (20 estrazioni di livelli casuali: mediana CAGR/DD 1,16 contro 1,134 di W3.2 sull'insieme OOS). Nessun capitale,
  DD o punteggio di alcuna variante.

## 9. Divisione del lavoro in fase 2 (un agente per famiglia; `import regole as R`, nessuno modifica `regole.py` o i dati)
Ogni agente scrive SOLO i propri file. Righe = `R.tabella(regola, famiglia, ruolo)` (7 campioni + insieme 2021 e OOS, con W3.2,
senza l'episodio migliore e W3.2 a rischio ridotto); ruolo = variante / vicino / senza_f0 / rientro_N / esempio. Placebo =
`R.placebo(regola)` solo per le varianti. Giudizio a–e, g, h = `R.giudica(righe, righe_vicini)`.

| Agente | Varianti (ruolo "variante") | Vicini e sensibilità | File |
|---|---|---|---|
| F0 | `R.F0()` | `R.F0(0.15)`, `R.F0(0.25)`; `R.F0(rientro="N")`; `R.run_senza_spillo("2018", ·)` e `("IS", ·)` | `ris_F0.csv`, `placebo_F0.csv` |
| F1 | `R.F1("G1")`, `R.F1("G2")` | `scala=0.75`, `scala=1.25`; `R.senza_f0(·)`; `rientro="N"` | `ris_F1.csv`, `placebo_F1.csv` |
| F2 | prima `R.scegli_f2()` → `ris_F2_IS.csv` (tabella e scelta); poi `R.F2(A, d)` scelta | adiacenti di griglia; `R.F2()` esempio se diverso; `senza_f0`; `rientro="N"` | `ris_F2_IS.csv`, `ris_F2.csv`, `placebo_F2.csv` |
| F3 | `R.F3(0.33, 1.0)`, `R.F3(0.50, 1.0)`, `R.F3(0.33, 0.5)`, `R.F3(0.50, 0.5)` | Z 0,25/0,40 (per 33) e 0,40/0,60 (per 50); `att=0.10`, `att=0.20`; `senza_f0`; `rientro="N"` | `ris_F3.csv`, `placebo_F3.csv` |
| F4 | `R.F4("FLOW")`, `R.F4("DVOL")`, `R.F4("MVRV")`; descrittive solo OOS: `R.F4("OI")`, `R.F4("LIQ")` | `R.F4_VICINI[fonte]`; `att=0.10`, `att=0.20`; `senza_f0` | `ris_F4.csv`, `placebo_F4.csv` |
| F5 | prima `R.scegli_f5(R.scegli_f2()[0])` → `ris_F5_IS.csv`; poi la regola F5 restituita | F1 `scala` 0,75/1,25 con la protezione scelta; vicini della protezione con la griglia scelta; `rientro="N"` | `ris_F5_IS.csv`, `ris_F5.csv`, `placebo_F5.csv` |

Sintesi (sessione principale o agente di revisione): Holm sui 14 p (`R.holm`), tabella unica con W3.2 e buy & hold
(`R.buy_hold`), `README.md` con verdetto e lezione proposta, revisione critica separata. Niente commit dagli agenti.
