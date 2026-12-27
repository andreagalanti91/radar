# Dwell e posizioni aperte dei futures (scritto il 26/12/2026, prima dei risultati)
Richiesta: «Fai nuovo ciclo di ricerca strategia dwell». Finora i tocchi sono stati studiati con prezzo, volumi e tempo (lezioni 173-184). L'open interest è entrato una volta sola, come filtro unico insieme al funding su un'altra regola (lezione 150: migliore di 18, 101 operazioni, non promossa). Qui si chiede **chi è posizionato** quando il prezzo arriva al livello. Attesa a priori: 10-15% che una regola passi.

**Base** (invariata): tocco forte del piano Infraday = livello del giorno, corsa ≥3% in 24 ore verso il livello, ingresso 0,1% prima, stop 1,5%, obiettivo 0,1% prima del livello dopo, costi compresi, una posizione per moneta. Motore `../dwell_revisione/r.py`.
**Dati nuovi**: Binance futures ogni 5 minuti: open interest in contratti, rapporto fra conti long e short, premio del perpetual sull'indice. BTC da settembre 2020, ETH, BNB, SOL, XRP, LTC da dicembre 2021 (premio da prima). Si usa solo il valore noto **10 minuti prima** del tocco; dato mancante = tocco escluso da quella regola. Verso della corsa = opposto all'operazione.

| | Regola | Ipotesi, fissata prima |
|---|---|---|
| 1 | scarica | open interest sceso nelle 24 ore della corsa: chi doveva chiudere ha chiuso, la corsa è stanca |
| 2 | premio | premio medio dell'ultima ora più spinto verso la corsa della sua mediana a 30 giorni: chi insegue paga |
| 3 | folla | conti long/short più sbilanciati verso la corsa della mediana a 30 giorni: i piccoli conti inseguono |
| 4 | voto | almeno 2 delle 3 condizioni sopra |
| 5 | livelli delle posizioni | livelli nuovi: stessa costruzione a 10 giorni, ma pesati con le sole **posizioni aperte** (aumenti di open interest ogni 15 minuti) al posto di tempo e volume; poi tocco forte come la base |
| 6 | doppio livello | tocco forte Dwell con un livello delle posizioni entro lo 0,5% |
| 7 | due monete insieme | tocco forte mentre l'altra moneta guida (ETH per BTC e per le altre, BTC per ETH) nell'ultima ora è stata entro lo 0,3% di un suo livello, dopo una corsa di 24 ore ≥3% nello stesso verso; dal 2018 |
| 8 | Dwell largo | livelli a 30 o 90 giorni (distanti almeno il 3%); tocco dopo una corsa di 3 o 7 giorni ≥1 volta la volatilità attesa, o senza condizione; stop 3% o 5%; obiettivo il livello dopo se dista fra 1 volta lo stop e 15%, altrimenti 2 volte lo stop; 30 giorni. 12 varianti, BTC dal 2018 |

**Regole 1-7: nessun parametro da scegliere.** Misura: guadagno medio in R (1 = perdita allo stop) sulle sei monete insieme. p a una coda: 1, 2, 3, 4, 6, 7 contro 10.000 estrazioni a caso di altrettanti tocchi forti della stessa moneta e dello stesso anno, fra quelli con il dato; 5 contro 200 serie degli stessi livelli spostati dell'1-4%.
**Regola 8**: si sceglie sul 2018-22 di BTC la variante con il t più alto (≥40 operazioni) e si prova una volta sul 2023-26, BTC ed ETH insieme; p contro 100 serie spostate con la stessa procedura.
**Promossa** se: p con Holm su 8 ≤0,05; R medio positivo in entrambi i periodi (fino al 2023; 2024-26); positiva su almeno 4 monete su 6 (regola 8: BTC ed ETH); su BTC il conto da 60.000 $ a rischio 0,5% è in utile, con calo ≤10% e R medio sopra la base negli stessi anni.
Si riporta tutto: ogni regola, il suo contrario, ogni moneta, ogni variante della 8. Una promossa va prima sulla carta e solo dopo il sì dell'utente. Infraday non cambia.

**Aggiunta prima dei risultati**: le condizioni si somigliano fra monete nella stessa settimana, quindi per 1, 2, 3, 4, 6 e 7 vale il p **più alto** fra le estrazioni a caso e il t, raggruppato per settimana, della differenza fra tocchi con e senza la condizione. Il voto richiede tutti e tre i dati.

## Aggiunta 1 (26/12/2026, dopo i primi risultati, prima della conferma)
Esito delle 8 regole: **0 promosse**. La migliore è «scarica» (p 0,0074, Holm 0,059: fuori per poco), in utile nei due periodi e su 5 monete su 6. Il giudizio non cambia, ma la regola merita una prova indipendente.
**Conferma congelata**, una sola prova: «scarica» così com'è (open interest a 10 minuti prima minore di 24 ore prima) su ADA, DOGE, LINK, BCH, TRX, AVAX, mai guardate con questi dati, da dicembre 2021. Confermata se la differenza con-senza ha p ≤0,05 a una coda (t raggruppato per settimana **e** estrazioni a caso), R medio con la condizione positivo, e positivo su almeno 4 monete su 6. Limite noto: le settimane sono le stesse delle prime sei monete, quindi non è una prova del tutto indipendente.
**Controlli a posteriori**, solo descrittivi (sei monete e BTC): ritardo del dato 5-60 minuti; finestra 4, 12, 24, 48 ore; quinti della variazione; costi doppi; long e short; anni; senza le 5 operazioni migliori; livelli spostati (conta il livello o basta la corsa?).

## Aggiunta 2 (26/12/2026, dopo la conferma sulle altcoin, prima di scaricare i dati)
Conferma su sei monete nuove: **fallita** (con la condizione −0,043R, senza −0,021R, p 0,70). «Scarica» non è una regola generale. Resta la domanda se su BTC, la moneta più liquida e quella dell'utente, l'effetto sia vero.
**Prova su BTC in un periodo mai usato con le posizioni**: tocchi forti di BTC dal 01/01/2018 al 31/08/2020; posizioni a margine long + short su BTCUSD di Bitfinex (dati pubblici al minuto) al posto dell'open interest di Binance, che allora non c'era; stessa regola: totale a 10 minuti prima minore di 24 ore prima. Confermata su BTC se la differenza con-senza ha p ≤0,05 a una coda (il più alto fra t per settimana ed estrazioni a caso) e R medio con la condizione positivo. Limiti detti prima: circa 200 tocchi, quindi la prova vede un effetto come quello del 2020-26 circa una volta su due; un esito nullo non lo smentisce, uno contrario sì. Si riporta anche quante volte le due fonti danno la stessa risposta sui tocchi dal settembre 2020 al 2022.

**Nota sulla prova di BTC 2018-20**: il download si è fermato per il limite della fonte e la prova è partita per errore con 71 tocchi su 239 (con la condizione −0,20R su 19, senza +0,05R su 52). Nulla è stato cambiato nella regola o nel criterio. Vale solo la prova con tutti i dati, richiesta almeno per il 95% dei tocchi; il codice ora si ferma se mancano.

## Aggiunta 3 (27/12/2026, prima di qualsiasi caso nuovo)
**Prova in avanti su BTC**, sì dell'utente del 27/12/2026. Il registro `radar/dwell_oi.py` (ramo del sito) annota ogni tocco forte dal 27/12/2026 con la variazione di 24 ore dell'open interest e l'esito del piano a un ordine. Regola identica a «scarica»; sul 2021, 2022, 2024 e 2026 dà gli stessi 292 tocchi, esiti e segni dello studio (`confronto_registro.py`).
**Un solo giudizio, a 100 casi chiusi con il dato** (circa 60 l'anno): confermata se la differenza fra tocchi con open interest in calo e gli altri ha p ≤0,05 a una coda (il più alto fra t per settimana ed estrazioni a caso dentro l'anno) e il guadagno medio con la condizione è positivo. Prima di allora i numeri sono solo descrittivi e non cambiano avvisi né regole.
