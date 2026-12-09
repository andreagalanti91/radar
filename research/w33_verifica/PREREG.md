# W3.3 · verifica indipendente della proposta esterna · PREREGISTRAZIONE (09/12/2026)

Scritto PRIMA di eseguire le varianti. Da committare insieme al codice (`motore.py`, `identita.py`, `esegui.py`, `dati.py`) e ai
dati congelati, prima di lanciare `esegui.py` (lezione 132). W3.2 e `radar/` restano invariati: nessuna modifica al tool.

## 1. Proposta da verificare (revisione esterna, commit 1122c1a; codice `radar/weekly33.py` NON disponibile, riscritto da zero)
1. TP parziale LONG: vendere il 50% a ingresso + 2,5R (R = distanza dallo stop iniziale), fill intraday al livello; il 50%
   restante segue le uscite di W3.2.
2. TP parziale SHORT su "eccesso": chiusura ≥ 3 ATRw sotto la EMA21w oppure discesa ≥ 1,5 ATRw in 3 giorni → vendere il 50%
   all'apertura successiva, una volta per trade.
3. ETH rischio allo stop 12,5% invece di 25%, con tetto congiunto BTC+ETH 25% del capitale totale.
Numeri dichiarati (dati al 07/12/2026, 10.000 $ per asset, costi inclusi), BTC dal 2018: W3.2 284.654 $ DD −37,3% MAR 1,22;
solo TP long 312.858 / −30,4 / 1,55; solo eccesso short 331.985 / −37,3 / 1,29; entrambi 364.878 / −30,4 / 1,63; vicini TP
1R/2R/3R MAR 1,29/1,45/1,51; slippage 0,3% + ritardo 1 giorno: W3.2 202.082 MAR 0,99, W3.3 254.376 MAR 1,08; ritardo 1 giorno
da solo: W3.2 216.895. Eventi eccesso short BTC dichiarati: 15/10/2018, 15/08/2022, 01/12/2025.

## 2. Cosa è già noto nel repo (prima di questo studio)
- Lezione 73: uscite parziali nate su BTC 2021–26 ("metà a +30%") non reggono fuori campione: tagliano le code destre.
- Griglia W3.1 (research/p2_nuovi, PREREG c8b2bd5, "G"): la presa parziale provata era **1/3 della quantità a +2R e 1/3 a +3R
  con limite, resto in trailing** (R = k·ATRw del segnale), solo come CONTROLLO non eleggibile. A rischio 25% / k 2,5: dal 2021
  79.582 $ contro 78.474 $ (DD −21,1% uguale), 2018–20 DD −30,4% contro −37,3%. Non passò i vincoli della griglia (che però
  riguardavano la scelta del rischio, non il TP). È un'idea vicina ma non identica (due livelli, 2/3 della posizione).
- Lezione 139: TP su EVENTI di prezzo (velocità A 1,5–2 ATRw in 3 giorni, distanza B 3–4 ATRw dalla EMA21w) 0/11 varianti;
  sugli short 3 casi chiusi favorevoli: ipotesi da preregistrare con campione minimo, non regola.
- Il "MAR" dichiarato è CAGR / |DD giornaliero| (284.654 $ in 8,93 anni → CAGR 45,5% / 37,3 = 1,22): stessa definizione qui.

## 3. Dati (congelati in fase 1 con `dati.py`, nessun rendimento calcolato)
Taglio 07/12/2026 (ultima candela giornaliera). Fonte: CSV di data/ esportati da `git archive 5ae0cb5 data/`
(origin/claude/vibrant-brahmagupta-fvv2gh, 09/12 06:21 UTC; data/ locale ferma al 02/12); log in `dati/log.txt`.
- BTC: frame lungo di W3.2 come tp_capitolazione e dwell_time (Bitstamp 2014–2017-08, Binance 2017-08→2019-08, tool dal
  2019-09; flusso proxy CVD spot prima di pf14z). ETH: frame del tool dal 2019-09 (primo segnale possibile nel 2020).
- Orarie spot Binance BTCUSDT/ETHUSDT dal 2017-08-17 (copia di research/dwell_time + 24 ore dall'API pubblica per il 07/12);
  170 ore mancanti per asset (riempite con la chiusura precedente). Usate SOLO per i ritardi in ore (sez. 6e), riscalate
  sull'apertura giornaliera del frame.
- Nessun giorno provvisorio OKX negli ultimi 60 giorni (perp, funding, eth_perp, eth_funding).

## 4. Motore e controllo d'identità
`motore.py` riusa da `radar.weekly` costanti, `weekly_bars` e `_decide` e riscrive il ciclo giornaliero di `simulate` con le
modifiche spente per default. Eseguito in fase 1 (`identita.py`, output `identita.txt`, stampa solo identico/diverso): a
modifiche spente o inerti (TP a 1e9 R, quota 0, soglie 1e9, ritardo 0 con le orarie, R esplicito 0,25, portafoglio senza tetto
o con tetto 1e9) coincide al centesimo con `radar.weekly.simulate` su BTC dal 2018 e dal 2021 ed ETH da inizio dati e dal 2021
(36 + 4 controlli identici). Rami attivi provati SOLO su dati sintetici (anche `esegui.py` completo con NPL = 3 su dati
sintetici, output nella scratchpad): nessuna variante è stata eseguita sui dati reali. `esegui.py` ripete il controllo come
primo passo e si ferma se fallisce.

## 5. Regole meccaniche e varianti (6, non si aggiungono altre varianti)
Interpretazioni della specifica (il codice esterno non c'è; dichiarate ora):
- **TP long**: R = prezzo d'ingresso eseguito (con slippage) − stop iniziale (chiusura del segnale − 2,5 ATRw). Livello =
  ingresso + m·R. Se il massimo del giorno tocca il livello: vende la quota q della quantità iniziale al livello (all'apertura
  se l'apertura è già oltre), slippage 0,1% e commissione spot. Una volta per trade, anche nel giorno d'ingresso. Nel giorno in
  cui scatta lo stop/trailing vale lo stop (nessuna presa, come nella griglia W3.1). Ordine limite già sul mercato: nessun
  ritardo di esecuzione. Il residuo segue trailing, EMA21 e distribuzione di W3.2 invariati.
- **Eccesso short**: alla chiusura del giorno t (t > giorno d'ingresso, trade non uscito nel giorno t, nessun evento prima):
  (Rif − C[t]) ≥ 1,5 ATRw con Rif = C[t−3] (il prezzo d'ingresso se t−3 precede l'ingresso) OPPURE (EMA21w − C[t]) ≥ 3 ATRw;
  ATRw ed EMA21w dell'ultima settimana chiusa. Chiude il 50% della posizione all'apertura di t+1 (slippage e commissione perp).
  Definizioni identiche ad A1,5 e B3 della lezione 139; se la domenica c'è anche un ordine settimanale, vale quello.
- **Tetto congiunto**: capitali separati (10.000 $ BTC, 10.000 $ ETH). A ogni ingresso il rischio allo stop iniziale
  dell'asset (r × equity dell'asset) non può superare 25% × (equity BTC + equity ETH alla chiusura precedente) − rischio aperto
  dell'altro asset (quantità × distanza fra chiusura precedente e stop corrente, ≥ 0); se lo spazio è ≤ 0 l'ingresso salta.
  Nota: con BTC 25% ed ETH 12,5% su capitali uguali il rischio massimo è 18,75% del totale: il tetto può legare solo se BTC
  pesa molto più di ETH. Si conta quante volte lega.

| | Regola | Dove |
|---|---|---|
| V0 | W3.2 com'è (R 25% long e short) | BTC, ETH, portafoglio |
| V1 | V0 + TP long 50% a +2,5R | BTC, ETH, portafoglio |
| V2 | V0 + eccesso short 50% | BTC, ETH, portafoglio |
| V3 | V0 + TP long + eccesso short (regole W3.3) | BTC, ETH, portafoglio |
| V4 | V3 + ETH R 12,5% + tetto congiunto 25% (W3.3 completa) | portafoglio |
| V5 | V0 + ETH R 12,5% + tetto congiunto 25% | portafoglio |

Controlli (non varianti): W3.2 con rischio uniforme R ∈ {10; 12,5; 15; 17,5; 20; 22,5; 25%} (anche solo long, informativo);
vicini del TP; placebo; griglia ritardi/slippage; V5b (ETH 12,5% senza tetto, per vedere se il tetto lega); buy & hold spot.

## 6. Domande e criteri (fissati ora)
Periodi: BTC curva continua dal 01/01/2018; ETH da inizio dati (01/09/2019); finestre 2018–20, 2021–23, 2024→07/12/2026 sulla
curva continua rinormalizzata a 10.000 $; tabella dell'utente "dal 01/01/2021" con partenza da flat. Metriche: capitale finale,
rendimento, DD giornaliero, CAGR, MAR = CAGR/|DD|, trade, WR, prese parziali; posizione aperta chiusa all'ultima chiusura con
commissione. Costi W3.2 (spot 0,1%/lato, perp 0,05%/lato + funding reale, slippage 0,1%).

**(a) Riproduciamo i loro numeri?** Per ciascun numero dichiarato (V0–V3 BTC dal 2018, vicini 1R/2R/3R, i due stress, il
ritardo da solo): "riprodotto" se capitale finale entro ±3%, DD entro ±1,0 punto, MAR entro ±0,05 (per le voci dichiarate).
Anche con taglio al 06/12 (informativo). "Ritardo 1 giorno" = ordini settimanali, evento short e stop/trailing all'apertura
del giorno dopo (TP long limite: nessun ritardo). Se non riproduciamo, si cerca la causa solo come ipotesi dichiarata.

**(b) Il TP long +2,5R regge?** (V1 contro V0, BTC dal 2018 salvo dove indicato) Promuovibile solo se passano TUTTI:
- B1 periodi: in ciascuna finestra 2018–20, 2021–23, 2024+ V1 "migliora" = MAR +0,02 o più, oppure DD meno profondo di ≥ 1,0
  punto con capitale finale ≥ 97% di V0. Una finestra senza prese è "neutra"; servono 0 finestre "NO" e almeno 2 "migliora".
- B2 senza il trade migliore: escludendo (nessun ingresso fra segnale e uscita) (i) il trade migliore di W3.2 e (ii) il trade in
  cui il TP guadagna di più (Δlog V1 − V0), in entrambe le versioni MAR V1 ≥ MAR V0.
- B3 vicini: 2R/50%, 3R/50%, 2,5R/33%, 2,5R/67% tutti con MAR > V0 e MAR V1 − mediana dei 4 ≤ 0,10 (nessun picco).
  1R, 1,5R, 3,5R, 4R solo informativi.
- B4 contro il semplice taglio di rischio: CAGR V1 > CAGR di W3.2 con rischio uniforme interpolato (griglia 10–25%) allo
  stesso DD di V1 (fuori griglia = non passa).
- B5 placebo (1000 ripetizioni, seme 20261209): vendita del 50% di ogni long W3.2 all'apertura dopo un giorno casuale del
  trade (uniforme fra il giorno dopo l'ingresso e il giorno prima dell'uscita); p = quota di placebo con MAR ≥ MAR V1;
  criterio p ≤ 0,05. Informativo: livello casuale U(1R, 4R) per trade (dice se 2,5R è speciale). Il placebo a giorno casuale
  usa la durata nota del trade: è in parte meccanico (come nella lezione 139).
- B6 stress costi: con slippage 0,3% + ritardo 1 giorno e con slippage 0,5%, MAR V1 ≥ MAR V0.
- B7 ETH (da inizio dati, stessi parametri): MAR V1 ≥ MAR V0 − 0,02 e DD non peggiore di oltre 1,0 punto.

**(c) Eccesso short.** Elenco completo degli short di W3.2 (BTC dal 2018, ETH) con data evento/esecuzione, prezzo, uscita di
W3.2, Δlog del trade (V2 − V0); confronto con le 3 date dichiarate e con le definizioni della lezione 139 (A1,5, A2,0, B3, B4
separatamente). Se gli eventi (BTC + ETH, trade aperto incluso) sono < 6 la regola **resta un'ipotesi** e non si promuove,
qualunque sia il risultato. Con ≥ 6: passa solo se MAR V2 ≥ V0 su BTC ed ETH e almeno 2/3 degli eventi hanno Δlog > 0.

**(d) ETH R12,5 + tetto congiunto.** Portafoglio BTC+ETH (10.000 $ ciascuno) da flat al 01/01/2020 e al 01/01/2021 (più le
finestre 2021–23 e 2024+ della curva dal 2020): V5 contro V0 e contro W3.2 con rischio uniforme (stesso R per BTC ed ETH,
griglia 10–25%) interpolato allo stesso DD di V5. Passa se, in entrambe le partenze, MAR V5 > MAR V0 E CAGR V5 > CAGR del
taglio uniforme a pari DD. Stesso confronto per V4 contro le regole W3.3 con rischio uniforme (informativo). Si riporta quante
volte il tetto lega (V5 contro V5b).

**(e) Ritardo di esecuzione e slippage** (informazione operativa, NON una modifica, nessun criterio): V0 e V3 su BTC dal 2018,
BTC dal 2021 ed ETH; ritardo 0/4/8/12/24 ore (orarie: ordini settimanali ed evento all'ora D del giorno di esecuzione;
stop/trailing all'ora tocco + D; TP limite senza ritardo) e "1 giorno" (apertura del giorno dopo) × slippage 0,1/0,3/0,5%.
Approssimazioni: l'uscita ritardata si registra nel giorno del tocco; nel giorno d'ingresso ritardato lo stop si controlla
sull'intera giornata.

**Verdetto complessivo.** La W3.3 si propone all'utente solo se (b) passa; (c) può solo restare ipotesi o passare con ≥ 6
eventi; (d) si propone a parte solo se passa. Anche con esito positivo nessuna modifica a radar/ in questo ciclo: decide
l'utente.

## 7. Esecuzione (fase 2, dopo il commit)
`python3 research/w33_verifica/esegui.py` (ordine fisso: identità → a → tabella → b → c → d → e → verdetti). Output:
`risultati.txt`, `tabella.csv`, `trade.csv`, `placebo.csv`, `eventi_short.csv`, `rischio_griglia.csv`, `ritardi.csv`,
`verdetti.csv`; poi `RISULTATI.md` e `README.md`. Ogni correzione del codice dopo il commit si dichiara in "Deviazioni" e si
committa PRIMA di rilanciare.
