# Le misure dello screener di Popeye come filtro per Infraday · PREREGISTRAZIONE (29/12/2026)
Scritta prima di calcolare rendimenti per filtro. Richiesta dell'utente: «se ti serve questo screener utilizzalo per radar e per infraday». Lo strumento è riservato agli abbonati e il link è personale:
il radar non lo legge. Le stesse misure si ricalcolano da prezzi pubblici; la regola dei range è riservata e resta fuori dal repository (impronte sotto).

## Domanda
Un tocco forte di Infraday (`radar/infraday.py`, motore invariato) rende di più quando la misura è favorevole? Cinque filtri, uno alla volta, letti a candela chiusa prima dell'ingresso:
- **F1** mercato non in tendenza: ADX(14) giornaliero sotto 25;
- **F2** struttura a 4 ore già nel verso dell'operazione;
- **F3** ingresso nell'ultimo quarto (o oltre il bordo) di un range a 1 ora confermato: short in alto, long in basso;
- **F4** divergenza RSI valida nel verso, a 1 o 4 ore;
- **F5** prezzo dal lato giusto delle medie 200 EMA e SMA a 4 ore.

## Dati e verdetto
- BTC spot Binance a 1 minuto, 01/2018 → 11/2026, circa 525 operazioni. Sviluppo 2018–22, prova 2023–26: periodi già usati negli studi Dwell, quindi non vergini.
- Misura primaria: rendimento netto medio sul prezzo, tenute meno scartate. Valore p a una coda da 10.000 rimescolamenti del filtro dentro lo stesso anno; Holm su 5.
- **Utile**: Holm < 0,05, differenza positiva in entrambi i periodi, almeno 100 operazioni tenute, conto finale non sotto quello senza filtro. **Ipotesi**: differenza positiva in entrambi i periodi. **Respinta**: il resto.
- Approssimazione dichiarata: il filtro si applica alle operazioni già fatte dal motore, senza recuperare quelle che una posizione scartata avrebbe lasciato libere.
- Con circa 525 casi si vede solo una differenza di almeno 0,4–0,5 punti sul prezzo; una più piccola può sfuggire.
- Attesa dichiarata: probabile respinta. Il predittore dei setup Dwell legge già 73 dati simili e la sua conferma non è passata.
- Solo un filtro «utile» si propone all'utente. Nessun effetto su W3.2, che decide sulle settimane e non usa misure a 1 ora.

## Fedeltà della copia, controllata prima
Su BTC, ETH, SOL e LTC gli ultimi range dello strumento escono anche dalla copia, 24 su 24, con scarti da spot a perpetual e di poche ore.

## Impronte SHA-256
    8afef74a31e7c18065e4b6dd531560d0aae1b2c89ca11da4d5c9285900e189bd  misure.py
    424fdaf1db72458d797d86412f4d1710d44b7ebc8f225065f3e019b85749ab0d  ops.py
    67062ba360b03bbe2e9be7edda8fbed3ee76c6e22a6bde3e0e62adefd9d8eafa  prova.py
