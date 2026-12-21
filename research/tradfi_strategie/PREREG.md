# PREREG · Strategie TradFi dalla letteratura (F1–F7) · fase 1 · 21/12/2026

Richiesta dell'utente (21/12/2026): «Studiamo algoritmo e strategia valida per il TradFi. Avviamo il ciclo» → «Fai tutti i test
e parti in autonomia. Decidi sempre in base ai dati e ai backtest». Regola di scelta fra i candidati che passano: CAGR/|calo
massimo|, riportando sempre il CAGR.

Scritto **prima di qualunque rendimento delle famiglie F1–F7 sui dati reali**. Eseguiti finora: test del motore e delle regole
su dati sintetici o costruiti a mano (`test_ts.py`), prova di potenza su mercati sintetici (`sintetico.txt`), stima dei tempi
(`stima.txt`), percorso F1–F5 sui frame reali con i rendimenti giornalieri **rimescolati** (`prova_pipeline.txt`: stampa solo
tempi e numero di test promossi), conteggio degli eventi S&P 500 (metadati, DATI_CHIAVI.md). Da committare **da solo o insieme
al codice** (`ts_*.py`, `test_ts.py`, `scarica_chiavi.py`, `DATI_CHIAVI.md`) **prima** di `ts_run.py --fase2a` (lezione 132,
«Errori operativi»). Ogni deviazione si scrive in fondo e si committa prima di rilanciare.

## 0. Cosa è già noto (non si riscopre)
- Lezione 153 (research/tradfi): W3.2 di solo prezzo perde contro compra-e-tieni (BH) e T40 (long sopra la SMA 40 settimane) su
  indici USA, 12 settori, Brent/gasolio e 6 valute, 2000–2017 e 2018–2026. Ho letto `research/tradfi/RISULTATI.md` (BH e T40
  dal 2021 sugli indici: 20.670 $ / 17.365 $); non ho letto le tabelle dei confronti per campione.
- **Conflitto dichiarato**: la lezione 153 dice «non riproporre varianti di tendenza su indici, settori, materie prime spot o
  valute senza un'informazione non di prezzo». F1 è una famiglia di tendenza di solo prezzo: si testa **solo perché richiesta
  esplicitamente** e con forme mai provate qui (segnale multi-orizzonte mensile, long-short, portafoglio multi-classe a rischio
  uguale, Moskowitz-Ooi-Pedersen 2012); attesa: respinta. F1-MH-LF sugli indici è quasi T40: un pareggio è l'esito atteso.
- Lezioni 74, 83, 86, 104, 118, 123: tendenza e indicatori di prezzo non battono il BH su indici e azioni; il trend
  multi-asset dimezza DD e rendimento insieme. Lezione 60 (BTC): la size sulla volatilità non aiuta W2 (F3 è su indici, non BTC).
- Nuovo rispetto agli studi precedenti: famiglie non di tendenza (F3 volatilità, F4 ritorno alla media, F5 calendario, F6
  eventi d'indice, F7 carry), 26 anni con due campioni, liquidità remunerata al tasso privo di rischio.

## 1. Domanda
Una delle 18 regole preregistrate (§4) batte **sia** il BH **sia** T40 in CAGR/|DD| (in eccesso sulla liquidità, §7) nello
sviluppo 2000–2017 **e** nella prova 2018–2026, e regge Holm (m = 18), i 3 trade migliori, i vicini e il placebo?

## 2. Dati (DATI.md di research/tradfi; DATI_CHIAVI.md)
- Cache di research/tradfi (impronte in `research/tradfi/dati_impronte.csv`, ricontrollate dalla fase 2a): SPX dal 1975, OEX,
  DJX (Cboe, solo prezzo + dividendo dichiarato 1,9/1,9/2,1%), 12 settori e mercato USA (Fama-French, rendimento totale, fino
  al 30/10/2026), Brent e gasolio NY (EIA, spot), 6 cambi BCE dal 1999, costituenti S&P 500 punto nel tempo (fja05680).
- **Liquidità**: RF giornaliero Fama-French (T-bill 1 mese) fino al 30/10/2026, poi l'ultimo valore fino al 18/12/2026.
- Fase 2b (chiavi): Tiingo (prezzi rettificati dei 1.034 titoli entrati o usciti dall'S&P 500 dal 2000), FRED (tassi a breve
  OCSE mensili di 7 valute; Nasdaq-100 e Nikkei solo descrittivi), Euribor BCE. Se mancano entro il **31/03/2027**, F6–F7
  entrano in Holm con p = 1.
- Condizioni d'uso: Cboe uso personale; Fama-French niente redistribuzione; Tiingo uso personale. Nessun dato grezzo nel repo
  né nel sito; un'eventuale regola promossa userebbe dal vivo solo fonti utilizzabili (da decidere dopo i risultati).

## 3. Convenzioni (uguali per varianti, vicini e confronti; motore `ts_motore.py`)
- Serie di sola chiusura. **Decisione alla chiusura** del giorno di decisione, **esecuzione alla chiusura della seduta
  successiva** dello stesso asset (F4 compreso: entra e esce alla chiusura successiva al segnale; nessuna esecuzione alla
  chiusura del segnale). Slittamento nel verso dell'operazione e commissione sul controvalore.
- Calendari: fine mese = ultima seduta del mese; fine settimana = ultima seduta della settimana W-FRI. F5 usa solo il calendario
  di borsa (noto in anticipo): le decisioni sono fissate prima, senza prezzi. Chiusure non programmate (11/09/2001, Sandy 2012,
  lutti nazionali …: elenco in `ts_regole.py`) non sono festivi.
- Strumenti **finanziati** (indici/ETF, settori, azioni): il long usa la liquidità; lo short non la usa (incasso non
  remunerato) e paga il prestito; le serie di solo prezzo aggiungono il dividendo dichiarato (incassato dai long, pagato dagli
  short). **Non finanziati** (energia, valute: future/forward): solo guadagni e perdite, tutto il capitale resta liquidità.
  Liquidità positiva = RF; negativa (leva > 1x, solo F3) = RF + 0,5%.
- Si parte flat: contano le decisioni dal primo giorno del campione (BH entra il primo giorno). Ribilancio: F2, F3, F1-VT e F7
  riportano il peso esatto a ogni decisione; le altre operano solo quando il peso obiettivo cambia.
- Riproduzione: con RF nullo e senza costo della leva il motore coincide al centesimo con `tf_engine.simulate` per T40 e BH
  (test_ts.py).

## 4. Famiglie, test (m = 18), vicini e confronti — `ts_varianti.py`, regole in `ts_regole.py`
Segnale **MH** (Moskowitz-Ooi-Pedersen 2012; Hurst-Ooi-Pedersen 2017): a fine mese, media dei segni dei rendimenti a 1, 3, 12
mesi (in eccesso su RF e con il dividendo dichiarato per indici e settori; spot per energia e valute) ∈ {−1, −⅓, ⅓, 1}.
LF = max(MH, 0) (long-flat), LS = MH (long-short).

| # | test | regola | confronti | vicini (K4: ≥ ⌈⅔⌉) | placebo |
|---|---|---|---|---|---|
| 1 | F1-MH-LF·indici (SPX, OEX, DJX) | peso LF, mensile | BH, T40 | TS12 (solo 12 mesi), SMA10M (Faber 2007), MH4 (1/3/6/12) | episodi |
| 2 | F1-MH-LS·indici | peso LS | BH, T40 | come 1, long-short | episodi |
| 3 | F1-MH-LF·settori (12 FF) | peso LF per settore | BH, T40 | come 1 | episodi |
| 4 | F1-MH-LS·energia (Brent, gasolio) | peso LS | BH, T40 | come 1 | episodi |
| 5 | F1-MH-LS·valute (6 cambi BCE come quotati) | peso LS | BH, T40 | come 1 | episodi |
| 6 | F1-MH-LS-VT·multi (SPX, Brent, gasolio, 6 cambi; un capitale) | segno MH × min(2; 10%/σ60) / 9, mensile | BH, T40 (panieri dei 9) | σ20; TS12; tetto 1 | episodi |
| 7 | F2-R12-TOP3·settori (Moskowitz-Grinblatt 1999; Faber 2010) | fine mese: i 3 settori col rendimento a 12 mesi più alto, ⅓ ciascuno | BH mercato, BH 12 settori, T40 mercato | 6 mesi; 9 mesi; top 2; top 4 | mensile |
| 8 | F2-R12-TOP3-T·settori | come 7, tutto liquidità se il mercato è sotto la media di 10 chiusure mensili | come 7 | come 7 | mensile |
| 9 | F3-VT20·indici (Moreira-Muir 2017; Harvey et al. 2018) | settimanale: esposizione min(1,5; 15%/σ20) | BH, T40 | σ60; tetto 1,0; obiettivo 12%; 18% | spostamento |
| 10 | F3-VT20×F1·indici | F3 × LF dell'ultimo fine mese | BH, T40 | σ60; tetto 1,0; TS12 | spostamento (solo volatilità) |
| 11 | F4-RSI2·SPX (Connors-Alvarez 2008) | long se chiusura > SMA200 e RSI(2) < 10; esce se chiusura > SMA5 | BH, T40 | soglia 5; 15; uscita RSI(2) > 70 | episodi |
| 12 | F4-CALI3·SPX | long dopo 3 chiusure in calo sopra la SMA200; esce alla prima chiusura in rialzo | BH, T40 | 2 cali; 4 cali; uscita SMA5 | episodi |
| 13 | F5-TOM·SPX (Ariel 1987; Lakonishok-Smidt 1988; McConnell-Xu 2008) | tiene le sedute −1..+3 attorno al cambio mese | BH, T40 | −1..+2; −2..+3; −1..+4 | mese |
| 14 | F5-PREFEST·SPX (Ariel 1990) | tiene la seduta prima di un festivo programmato | BH, T40 | −2..−1; −1..+1; −3..−1 | mese |
| 15 | F6-USCITE·SP500 (Chen-Noronha-Singal 2004) | long del titolo uscito, decisione alla data effettiva, 20 sedute, 10% per evento, copertura short SPX uguale, ≤ 10 aperti | BH, T40 (SPX) | tenuta 10; 40; ingresso +5 sedute | eventi |
| 16 | F6-INGRESSI·SP500 (Patel-Welch 2017) | short del titolo entrato, copertura long SPX | come 15 | come 15 | eventi |
| 17 | F7-CARRY2·valute (Lustig-Roussanov-Verdelhan 2011) | fine mese: 7 valute (USD compreso) per tasso a breve noto (ritardo 2 mesi); long le 2 più alte, short le 2 più basse, ±½ (il lato USD resta liquidità); carry giornaliero | BH, T40 (6 valute contro USD, con carry) | 1+1; 3+3; ritardo 3 mesi | mensile |
| 18 | F7-CARRY-USD·valute | ogni valuta ±⅙ secondo il segno del differenziale con il tasso USD | come 17 | banda 0,5 punti; ritardo 3 mesi | mensile |

Paniere (test 1–5, 9–14 e tutti i BH/T40): capitali uguali e separati per asset, nessun ribilanciamento (tf_stat.paniere).
F6: eventi = differenze fra composizioni consecutive dal 2000 (783 ingressi, 781 uscite); esclusi prima di ogni esito: cambi di
nome (uscita e ingresso nella stessa data con chiusure precedenti entro lo 0,5%), ingressi con meno di 20 sedute di prezzi
prima, titoli senza prezzi Tiingo. Un titolo che smette di quotare resta all'ultimo prezzo. Tassi F7: interbancario 3 mesi OCSE
(ripiego overnight; per l'euro Euribor BCE); carry = differenziale del mese precedente (act/365).
Descrittivi senza test: F1-MH-LF, F3-VT20, BH e T40 su Nasdaq-100 e Nikkei (fase 2b, se FRED arriva; solo prezzo, senza
dividendo).

## 5. Costi (per lato, su |Δpeso|)
Indici, settori, energia, valute: commissione 0,05% + slittamento 0,05%. Azioni (F6): 0,05% + 0,10%. Prestito annuo sugli short
finanziati: indici/settori 0,5%, azioni 1,0%. F4/F5/F6: costi su ogni ingresso e uscita. Fine campione: si toglie la
commissione di chiusura delle posizioni aperte.

## 6. Periodi
Sviluppo **01/01/2000 → 31/12/2017**, prova **01/01/2018 → 18/12/2026** (settori e F2 fino al 30/10/2026). Ogni campione riparte
da 10.000 $ e flat; gli indicatori usano la storia precedente. Descrittivi (non decidono): dal 01/01/2021 (tabella per
l'utente, 10.000 $), 2021–23, 2024–oggi, con BH, T40, i vicini e W3.2 di BTC negli stessi periodi.

## 7. Statistica
**S = CAGR/|DD| dell'equity in eccesso sulla liquidità** (prodotto di 1 + r_t − rf_t): non premia l'esposizione bassa (la
liquidità da sola ha S = 0) ed è circa invariante alla leva. Per l'utente si riportano sempre capitale finale, rendimento,
**CAGR**, DD giornaliero, CAGR/|DD|, MAR, trade e win rate sull'equity totale (con la liquidità).

## 8. Criteri (per test; «passa» = K1–K6 tutti)
- **K1** S(variante) > S di **ogni** confronto, in sviluppo **e** in prova; e CAGR in eccesso > 0 in entrambi.
- **K2** p di Holm (**m = 18**) < 0,05; p = bootstrap a blocchi mobili (63 sedute, 5.000 repliche, seme 7, stessi blocchi) di
  Δ = S(variante) − S(confronto migliore in prova), unilaterale (1 + #{Δ* ≤ 0}) / (B + 1); IC 90%.
- **K3** senza i 3 episodi con il contributo in dollari più alto (giorni resi liquidità) la variante batte ancora ogni
  confronto in prova. F3 (sempre investita): nei 3 mesi con il maggior guadagno sul confronto migliore riceve i rendimenti del
  confronto.
- **K4** vicini che soddisfano K1 in entrambi i campioni ≥ ⌈⅔ dei vicini⌉ (3 su 4, 2 su 3, 2 su 2).
- **K5** placebo nello stesso periodo, 2.000 prove, seme 7, equity semplificata uguale per variante e placebo (`ts_stat.py`):
  p ≤ 0,05 in prova e ≤ 0,5 in sviluppo. Tipi: *episodi* = stessi episodi per asset (profilo dei pesi) in ordine e posizione
  casuali; *mensile* = a ogni decisione i pesi della variante permutati a caso fra gli asset; *spostamento* = serie
  dell'esposizione spostata in modo circolare (≥ 1 anno; F3×F1 sposta solo la componente di volatilità); *mese* = ogni episodio
  spostato a un inizio casuale nello stesso mese; *eventi* = stesso titolo e tenuta a una data casuale dello stesso anno, ≥ 40
  sedute dall'evento vero.
- **K6** DD giornaliero (totale) in prova ≥ −35%; F4, F5, F6: almeno 30 trade in prova.
- **Esecuzione in due fasi, ciascuna una volta sola** (rifiuto se i file non sono committati, se i risultati esistono, se i dati
  non sono quelli registrati): `--fase2a` (test 1–14) calcola Holm con F6–F7 a p = 1 — **limite superiore**: Holm non può
  peggiorare quando arrivano i p veri (test_ts.py) — e scrive verdetti provvisori; `--fase2b` (test 15–18, dopo
  `--registra-chiavi` e commit delle impronte) ricalcola Holm sui 18 e scrive `verdetti_finali.csv`; K1, K3–K6 di F1–F5 restano
  quelli della 2a. Senza dati entro il 31/03/2027: `--fase2b --chiusura` (F6–F7 con p = 1).
- Etichetta preregistrata **«candidato debole»**: K1, K3, K4, K5, K6 veri e K2 falso. Non si promuove (al più su carta).

## 9. Potenza misurata in fase 1 (`sintetico.txt`, B ridotti a 1.000/200, 2 semi)
- **Senza effetto**: 0 promossi e 0 candidati deboli su 36 test (2 × 18); placebo K5 vero 2 volte su 36.
- **Con l'effetto di una sola famiglia** (`ts_sintetico.py`): promossi F6 2 su 4, F2 1 su 4, F1 0 su 12, F3 0 su 4, F4 0 su 4,
  F5 0 su 4, F7 0 su 4; candidati deboli 4 (F4-RSI2, F6-USCITE, F7 ×2). Il placebo vede l'effetto in F2, F5, F6 (4 su 4) e in
  metà dei casi di F4 e F7; mai in F1 e F3 con effetti di dimensione realistica.
- Il vincolo è quasi sempre **K2** (bootstrap della differenza di CAGR/DD su 9 anni con Holm a 18) o **K1** contro un BH che
  incassa anch'esso l'effetto (F5). **Un «respinto» non dimostra che l'effetto non esista**: dimostra che non è abbastanza forte
  da reggere 26 anni, due campioni e 18 test. Si mantengono comunque i criteri di research/tradfi (richiesta del coordinamento).

## 10. Esiti che verranno stampati (conteggio anticipato)
Inferenziali: **18 p di Holm** (gli unici che possono dare «passa»). Condizioni necessarie: 18 × (K1 ×2, K3, K4, K5 ×2, K6) =
126 booleani; 36 p di placebo (non corretti: aggiungono condizioni, non le allentano); 18 IC. Descrittivi: per test × {variante,
vicini, confronti} × 3 periodi (≈ 400 righe) + «senza il migliore» + W3.2 di BTC. Nessun descrittivo promuove; il migliore fra
righe descrittive non si sceglie.

## 11. Attesa a priori (scritta prima dei dati reali)
Quasi tutto respinto. Probabilità di passare (effetto reale abbastanza forte × potenza): F6-USCITE 5% (effetto documentato ma
in calo dopo il 2010), F2 4% e 3%, F7 4% e 3% (crolli del carry 2008, prova mista), F3 3% e 2% (Cederburg et al. 2020: fuori
campione debole), F4 3% e 2% (vantaggio di RSI(2) eroso dopo la pubblicazione e dall'ingresso alla chiusura successiva), F5-TOM
3%, F5-PREFEST 1%, F6-INGRESSI 1% («effetto indice scomparso»), F1 1–3% ciascuno (lezione 153). Almeno un test promosso: circa
**20%**. Candidati deboli attesi: 1–3 (più probabili F5-TOM, F4-RSI2, F7). F1-MH-LF·indici ≈ T40.

## 12. Uso del risultato
Fra i test che passano si sceglie il più alto **CAGR/|DD| totale in prova** (a parità, il CAGR più alto), riportando sempre il
CAGR; nessuna scelta di asset dopo i risultati. Una regola promossa va prima su carta (registro dal vivo) e nel sito solo con
fonti utilizzabili dal vivo; nessuna modifica a W3.2. Se nulla passa: resta la conclusione di 153 (nessun segnale TradFi) e la
tabella descrittiva HIP-3.

## 13. Limiti dichiarati
Sola chiusura (F4 senza massimi e minimi; XSP solo dal 2009, non usato); indici di solo prezzo con dividendo costante; settori
Fama-French come sostituti degli ETF; energia spot senza rinnovo dei future; valute di F1 senza carry; F7 con tassi mensili e
carry approssimato (act/365, senza punti a termine veri); F6 senza date di annuncio e senza Nasdaq-100 punto nel tempo;
copertura dei delistati Tiingo da verificare (esclusi dichiarati); RF dopo il 30/10/2026 costante; equity semplificata del
placebo senza deriva dei pesi né prestito.

## 14. Tempi
- Sintetico della stessa forma (`stima.txt`): ~6 minuti per i 18 test con B pieni (5.000 bootstrap, 2.000 placebo).
- Frame reali con rendimenti rimescolati, test 1–14 (`prova_pipeline.txt`): 31 s con B = 300/100, 0 promossi (atteso 0).
- Stima: **fase 2a 5–10 minuti**, **fase 2b 3–6 minuti** (F6 ha ~4 volte gli eventi del sintetico), descrittivi < 1 minuto.
- Scaricamento delle chiavi: FRED pochi minuti; Tiingo 1.034 titoli in 3 lotti mensili col piano gratuito (DATI_CHIAVI.md).

## Deviazioni
Vedi ADDENDUM (costituenti) e ADDENDUM 2 (placebo mensile, solo per la fase 2b).

## ADDENDUM · 21/12/2026 sera (prima della fase 2b, nessun esito F6–F7 visto)
Il file raw dei costituenti di fja05680/sp500 non è più raggiungibile con il nome usato (HTTP 404): il primo giro del workflow
di download si è fermato su `--piano`. Correzione: `sp500_costituenti.csv.gz` versionato in questa cartella (stesso contenuto
del file in `research/tradfi/cache/`, scaricato il 21/12 alle 16:04; licenza MIT, redistribuibile) e `scarica_chiavi.py` lo usa
per primo. Regole, varianti, criteri e m di Holm invariati.

## ADDENDUM 2 · 21/12/2026 notte (dopo la fase 2a, prima della fase 2b; nessun esito F6–F7 visto)
La revisione indipendente della fase 2a ha trovato che il placebo «mensile» (F2 e F7) rimescola i pesi ogni mese e ruota circa
3 volte più della variante: paga più costi e il p risulta troppo basso (F2 con filtro, prova: 0,036 → 0,096 al lordo dei costi).
Correzione: per il solo tipo «mensile» variante e placebo si confrontano entrambi al lordo dei costi (K5). K1–K4 e K6 restano al
netto dei costi. La correzione rende K5 più severo. Gli esiti della fase 2a restano come pubblicati: 0/14 in ogni caso.
Potenza (stima del revisore): con +3%/anno di vantaggio vero la probabilità di superare K1 e K2 è ~0%, con +6%/anno 0–8%.
«Respinto» in questo ciclo significa «non dimostrato», non «l'effetto non esiste». Criteri e m di Holm invariati.
