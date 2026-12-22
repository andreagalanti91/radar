# Sentinella · taratura dell'allarme, fissata prima dei risultati (22/12/2026, 22:34 UTC)
L'utente chiede: «monitorare l'order book per vedere quando il prezzo sale in maniera così repentina e, tramite un alert, segnalarmi un volume insolito a ribasso o in eccesso». Quindi: un allarme veloce, nei due versi, su BTC, ETH, SOL, ZEC. **L'allarme informa: non è un segnale d'ingresso** (quello lo decide PREREG.md, B).

## Misure a ogni minuto chiuso (perp Binance nello storico; dal vivo Binance spot + OKX perp)
Finestra di 3 minuti. V = volume diviso la mediana dei 7 giorni prima (stessa finestra). Z = rendimento / (σ a 1 minuto di 7 giorni × √3). Q = quota di acquisti a mercato.
- **Volume insolito con direzione:** V ≥ v, |Z| ≥ z, Q ≥ 55% (su) o ≤ 45% (giù).
- **Volume insolito fermo:** V ≥ v ma |Z| < 2: qualcuno assorbe. Solo descritto.
Episodio: gli allarmi dello stesso verso entro 4 ore contano una volta.

## Taratura: solo sulla frequenza, solo sullo sviluppo (2021 → 06/2024)
z = 5 fisso. Per moneta si sceglie il v più basso (griglia 3, 5, 8, 12, 20, 30) che dà in media **al massimo 8 episodi al mese** per verso (livello giallo) e quello che ne dà **al massimo 2** (livello rosso). Se nemmeno 30 basta, si alza z a 7, 10, 14. Non si guarda il rendimento.

## Misure sulla prova (07/2024 → 21/12/2026) e sul 22/12/2026
1. **Copertura:** «balzo» = movimento ≥ 1,5 volte la σ giornaliera di 30 giorni in 4 ore, verso l'alto o il basso. Quota dei balzi preceduti o accompagnati da un allarme prima che metà del movimento fosse fatta.
2. **Precisione:** quota degli allarmi dopo cui, entro 4 ore, il prezzo fa un altro 0,5 σ giornaliera nel verso prima di tornare indietro di 0,5 σ. Confronto con minuti a caso (stessa moneta).
3. **Ritardo** dal minimo (o massimo) dell'ora prima, in minuti e in quota di movimento già fatto.
4. **Book** (BTC, ETH, SOL, ZEC dal 2023): alla partenza, profondità ±1% contro la mediana di 7 giorni e squilibrio; gli allarmi con il lato davanti sottile (sotto la mediana) proseguono di più? Una sola ipotesi per verso, Holm su 2, ricampionamento per settimane.
5. **Open interest** in calo o in salita all'allarme: chi prosegue di più? Come sopra, Holm su 2.
Utile se la precisione supera il caso di ≥ 5 punti con p < 0,05 e la copertura è ≥ 50%. In ogni caso i numeri veri vanno scritti nel messaggio.

## Aggiunta (22/12, 22:36 UTC, prima di ogni risultato): la fonte dal vivo è diversa
Dal vivo il volume viene dal perp **OKX** e gli acquisti a mercato dallo **spot Binance** (il perp Binance non è accessibile da qui). Quindi le soglie finali si ricontrollano sulla fonte vera: un anno di minuti OKX (22/12/2025 → 21/12/2026), 4 monete. Regola: se con le soglie tarate la frequenza sulla fonte dal vivo supera i tetti (8 e 2 al mese per verso), si alza v al primo gradino che li rispetta, guardando **solo la frequenza sui primi 6 mesi**; gli ultimi 6 mesi misurano copertura e precisione. Il 22/12 resta fuori: serve solo da prova finale.

# Ciclo 2 (22/12, 22:42 UTC) · scritto dopo il ciclo 1, prima dei risultati del ciclo 2
**Cosa si è visto nel ciclo 1** (`sentinella_risultati.txt`): copertura 13–34% dei balzi (chiesto 50%): non basta. E un errore di disegno mio: la precisione era confrontata con minuti a caso, ma dopo un allarme la volatilità è più alta, quindi «prosegue» sale comunque. Il confronto giusto è **prosegue contro torna indietro** (stesse ±0,5 σ): 50% = nessuna indicazione di verso.
**Ricerca, solo sullo sviluppo (2021 → 06/2024), 4 monete e 2 versi insieme, una sola scelta per tutte:** finestra w ∈ {3, 5, 15, 30, 60} minuti o due finestre insieme (tetto diviso a metà); volume V_w ≥ v ∈ {0 = solo prezzo, 2, 3, 5, 8, 12}; quota a mercato ≥ q ∈ {0 = libera, 52%, 55%}. Il movimento minimo z (in σ giornaliere × √(w/1440)) si ricava per moneta e verso dalla frequenza: 8 episodi al mese (giallo), 2 (rosso). Vince la combinazione con la **copertura media più alta a parità di allarmi**.
**Prova (07/2024 →):** copertura, movimento già fatto, prosegue/torna indietro, episodi al mese. Si riportano anche «solo prezzo» e la versione del ciclo 1, per dire se volume e acquisti a mercato servono davvero. Promossa se la copertura in prova supera quella del ciclo 1 su almeno 6 delle 8 coppie moneta/verso.
