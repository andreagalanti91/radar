# PREREG · Schede di quants.md/opus-5.6 · 23/12/2026

**Richiesta dell'utente:** «Analizza studia e approfondisci. Dimmi cosa possiamo portare dentro», poi «Ok verifica e fai backtest se sono utili».
Lette 94 schede (istruzioni in testo, nessuna strategia con risultati propri). Scartate: azioni, Polymarket, memecoin, DeFi, fisco, lettura dello schermo; già provate qui: costo delle opzioni come filtro (129),
liquidazioni e cascate (72–93, 116), flusso spot contro perp (114), liquidità, stablecoin ed ETF (96, 113), prese parziali e trailing (109, 134), sblocchi (165), cash and carry (156), profilo dei volumi, order block, VWAP, divergenze (75–97, 164).
**Mai provate qui:** le cinque regole B1–B5 e le verifiche A1–A6.

## Già visto
R2 = W3.2 + opzioni BTC 5% (in uso): 158.644 $ da 10.000 $ dal 2021 al 21/12/2026, 58,9%/anno, calo −21,7%, Sharpe 1,57. Calcolato durante la lettura: Sharpe corretto (A1) e peso delle prime 3 operazioni (44% dell'utile). Nessun risultato di B1–B5 è stato visto.

## A · Verifiche sulla strategia in uso (non cambiano nulla, si riportano come escono)
- A1 Sharpe corretto per il numero di prove: N = 100, 500, 1.000; varianza 1/(T−1) e varianza vera fra le strategie provate. Soglie della scheda: ≥0,95 valida, 0,70–0,94 incerta, <0,70 probabile adattamento.
- A2 Probabilità di adattamento (PBO, 16 blocchi, 12.870 divisioni) su tutte le curve salvate con dati dal 2021 e, a parte, sulle 27 varianti di W3.2 della domenica. Buono sotto 0,20; cattivo sopra 0,50.
- A3 10.000 storie rimescolate a blocchi di 60 giorni: calo massimo mediano, 95° e 99° percentile, anni in perdita, probabilità di superare −10% e −25%, quota del conto per cui P(calo oltre il 10%) ≤ 5% su un anno e su sei.
- A4 Costi 2 e 3 volte (W3.2 e opzioni); costo per lato che azzera il guadagno.
- A5 Sensibilità 3×3 (media 30/40/50 × stop 2/2,5/3 ATR): media dei vicini e caduta massima verso il vicino peggiore (soglia 0,40).
- A6 Scelta annuale della variante migliore del passato fra le 27 contro W3.2 ferma, dal 2021 (efficienza fuori campione ≥0,50).

## B · Regole nuove (5 candidati, Holm m = 5 dove c'è un p)
- **B1 Spread:** sullo stesso segnale si compra la stessa opzione e si vende quella della stessa scadenza con delta 0,30 (IV della superficie del giorno, esercizi a passi di 1.000 $, 500 $ sotto 20.000 $). Stessa spesa del 5% sul costo netto; perdita massima invariata. Costi 3% per lato su ogni gamba, commissione 0,03%, esercizio 0,02%. Vicini: delta 0,20 e 0,40.
- **B2 Freno sul calo del conto:** importo dei nuovi ingressi (W3.2 e premio) 100% fino a −4% dal massimo del conto, 50% fino a −8%, 25% oltre. Oltre −12% la scheda chiede fermo totale e revisione di 5 giorni: poi 25%. Le posizioni aperte non si toccano. Vicini: soglie ×0,5 e ×1,5. Versione giornaliera solo descrittiva.
- **B3 Regime:** non si apre quando l'esponente di Hurst a 365 giorni (scarti a 2–20 giorni, dati fino al giorno prima) è sotto 0,45. Vicini: 200 e 730 giorni. Se blocca meno di 2 ingressi: non valutabile.
- **B4 Termometro del ciclo:** media dei percentili a 4 anni di MVRV, prezzo/media 200 giorni, prezzo/media 200 settimane, Puell (dati fino al giorno prima). Long di W3.2 interi sotto 66, a metà fra 66 e 85, chiusi sopra 85 finché resta sopra; short invariati; opzioni invariate. Costo 0,2% su ciò che si muove. Vicini: soglie ±10.
- **B5 Spurgo e recupero (BTC ed ETH, orario, dal 12/2021 all'08/11/2026):** open interest in monete −8% o più in 1–4 ore con prezzo in calo e sotto il minimo delle 24 ore prima dello spurgo; entro 24 ore una chiusura oraria torna sopra quel minimo → long all'apertura dell'ora dopo. Stop sotto il minimo dello spurgo (massimo 10%), uscita a 72 ore. Costo 0,3% andata e ritorno. Un evento per volta. Vicini: OI −6% e −10%; uscita 24 e 168 ore. Il «funding verso zero» della scheda non si usa (manca lo storico orario): deviazione dichiarata.

**Passa (B1–B4), tutti:** (1) rendimento annuo/calo massimo migliore di R2 nell'intero periodo, nel 2021–23 e nel 2024–26; (2) a parità di calo massimo rende più di R2; (3) almeno 2 vicini su 2 migliori di R2 nell'intero periodo; (4) meglio del caso con p Holm ≤ 0,05: B2 e B4 contro gli stessi importi spostati nel tempo, B3 contro altrettanti ingressi saltati a caso, B1 contro ricampionamento delle differenze per operazione dal 2018.
**Passa (B5), tutti:** ≥30 eventi; media netta > 0 su BTC, su ETH, nel 2021–23 e nel 2024–26; p Holm ≤ 0,05 contro ingressi a ore casuali della stessa moneta con lo stesso stop in %; 4 vicini su 4 positivi.
**Attesa:** B1 15%, B2 15%, B3 5%, B4 10%, B5 10%.
Se passa qualcosa si propone all'utente; la strategia pubblicata non cambia da sola.
