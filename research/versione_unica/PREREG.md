# PREREG · Versione unica: W3.2 su BTC ed ETH, opzioni su tutte e due, calo entro il 10% · 23/12/2026

**Richiesta dell'utente:** «Procedi e se tutto "passa" sostituisci strategie nel tool. Operiamo con la migliore». Prima aveva scelto «W3.2 con conto condiviso» e «W3.2 + opzioni BTC 5%»; opera long, short o spot su BTC ed ETH e con put e call comprate.
**Segnale, stop e uscite di W3.2 non cambiano.** Si prova solo come dividere i soldi e se aggiungere le opzioni su ETH. Scritto e committato prima di scaricare i prezzi delle opzioni ETH e di calcolare qualunque unione.

## Già visto (quindi non è una prova nuova)
Dal 2021 al 21/12/2026, 10.000 $: W3.2 72.236 (calo −20,2%), conto condiviso 175.007 (−28,3%), W3.2 + opzioni BTC 158.644 (−21,7%), conto unico con TRX 146.015 (−20,4%). Stima grossolana, già vista, di condiviso + opzioni: calo circa −29%. **Mai visti:** i risultati delle opzioni su ETH e del riequilibrio.

## Riferimenti
R0 = W3.2 · R1 = conto condiviso · **R2 = W3.2 + opzioni BTC 5%** (conti separati, mai riequilibrati) · R3 = conto unico con TRX.

## Varianti (3, nessun'altra)
Un conto solo. A ogni ingresso di W3.2 su una moneta: la «base» è una quota del conto di quel giorno; 95% della base a W3.2, 5% al premio dell'opzione. Le quantità restano ferme fino all'uscita. Mai leva: se le posizioni più i premi superano il conto, si riducono in proporzione (0,1% di costo su quanto si vende).

| | Base a ogni ingresso | Opzioni |
|---|---|---|
| U1 | metà del conto | BTC ed ETH |
| U2 | metà del conto | solo BTC |
| U3 | conto intero (condiviso) | BTC ed ETH, premio 5% di metà conto |

**Opzioni ETH:** le 7 regole di BTC senza ritocchi: call se W3.2 compra, put se vende; venerdì più vicino a 30 giorni fra 20 e 50; prezzo d'esercizio più vicino al prezzo fra i contratti davvero quotati; vendita all'uscita di W3.2 o incasso a scadenza; mai rinnovate.
Prezzi: scambio vero Deribit più vicino alle 12:00 UTC del lunedì d'ingresso, entro ±6 ore (se manca, entro ±24 ore, poi contratto quotato vicino; altrimenti stima dichiarata). Costi come BTC: 3% per lato, commissione 0,03%, esercizio 0,02%.
BTC: `storico_prezzi_veri.csv` e la put 65.000 dell'11/12, come in `w32_unita`.

## Quando le opzioni ETH passano (tutti)
1. Conto di sole opzioni ETH (5% a operazione) in guadagno nel 2021–23 e nel 2024–26.
2. In guadagno anche senza le 2 migliori.
3. Meglio delle stesse operazioni spostate nel tempo (scorrimento circolare, stesso verso, volatilità DVOL ETH): p ≤ 0,10.
4. Almeno l'80% degli ingressi da scambi veri.
Se non passano, U1 e U3 cadono e si giudica solo U2.

## Quando una variante passa (tutti)
1. Rendimento l'anno diviso calo massimo maggiore di R2 sull'intero periodo, nel 2021–23 e nel 2024–26.
2. Senza le 2 opzioni migliori: rendimento/calo maggiore di R0.
3. Con premi del 15% più cari: rendimento/calo maggiore di R0. Con W3.2 e opzioni aperte un giorno dopo: rendimento/calo maggiore di R0 aperta anch'essa un giorno dopo.
4. Calo massimo a conto pieno entro il 25%.
Se passano in più d'una vince quella con il minimo più alto fra i due sottoperiodi.
**Se nessuna passa, la migliore resta R2**, scelta dall'utente e già promossa dai criteri di `w32_unita`: nel tool va quella, dichiarando che la versione unica non è passata.

## Importo per il calo del 10%
Quota fissa del conto (il resto fermo) che nel passato porta il calo a −10%, arrotondata per difetto al 5%. Si riportano calo e rendimento anche a quota intera. Il calo futuro può essere peggiore: si riporta anche il 5% peggiore di 2.000 storie rimescolate a blocchi di 60 giorni.

## Attesa
40% che le opzioni ETH passino (tendenze di ETH meno pulite, short 2022 in perdita); 25% che una variante batta R2: riequilibrare toglie peso a BTC, che è stata la parte migliore. Le opzioni sono circa 14 per moneta: anche un «passa» resta una prova debole.

## Deviazione 1 (23/12/2026, prima di qualunque unione e di qualunque conto sulle opzioni ETH)
L'archivio pubblico degli scambi Deribit oggi parte da fine 2024 (anche per BTC): 5 ingressi ETH su 13 hanno lo scambio singolo. Visti finora solo quei 5 esiti (1,88 · 4,38 · 2,59 · 0,97 · 3,90 aperta e stimata). Per tutti si usano le **candele orarie Deribit del contratto**
(`get_tradingview_chart_data`: prezzo in ETH di scambi avvenuti, con volume): chiusura della candela con volume più vicina alle 12:00 UTC, entro ±6 ore, poi ±24; in dollari con ETH/USDT Binance della stessa ora. Vale come «scambio vero» nel criterio 4.
Controllo del metodo: le opzioni BTC dal 2021 di cui si conosce il premio vero devono uscire entro il 10% in mediana. Nel 08/03/2021 e nell'08/08/2022 non era quotata nessuna scadenza fra 20 e 50 giorni: niente opzione, come da regola.
