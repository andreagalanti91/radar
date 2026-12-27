# Predittore del prossimo setup Dwell (scritto il 27/12/2026, prima dei risultati)
Richiesta: «Apprendi dai tuoi errori e automigliora l'algoritmo Dwell. Crea algoritmo di predizione del prossimo setup. Backtesta tutti i dati da tutte le fonti per vedere se sarebbero state giuste le tue entrate passate. Dammi in tabella i risultati».
Già provato: voto con 16 dati di prezzo (lezione 176), schemi e alberi con 25 dati (182), posizioni dei futures una alla volta (185). **Nuovo**: tutte le fonti insieme, correzione delle previsioni con gli errori già fatti, scelta fra seguire e respingere, previsione di quale livello viene toccato per primo. Attesa a priori: 10% che un'entrata batta la regola attuale, 30% per il prossimo livello.

**Parte A, le entrate passate del pannello (descrittiva).** Ogni tocco dal 2018 al 24/12/2026 con il piano attuale (0,1% prima del livello, stop 1,5%, obiettivo 0,1% prima del livello dopo), per grado, verso, uno o tre ordini, periodo. In più i casi come la schermata del 27/12: prezzo già oltre il livello dello 0,5% e short (o long) ancora proposto: esito di chi entra lì a mercato; e il caso opposto, ordine al ritorno sul livello dall'altra parte.

**Parte B, il predittore delle entrate.** Archivio: tutti i tocchi di BTC, ETH, BNB, SOL, XRP, LTC (`../dwell_schemi/h.py`), obiettivo aggiornato.
Dati noti prima del tocco: i 25 di prezzo e volume e i 44 di forma già usati; open interest a 4 ore, 24 ore, 7 giorni; premio del perpetual; conti long/short; funding; flusso taker dei futures; paura e avidità; MVRV; volatilità implicita DVOL (dal 2021); corsa di BTC ed ETH; **memoria degli errori**: esito medio degli ultimi 5 e 20 tocchi chiusi della moneta con lo stesso grado, degli ultimi 20 tocchi chiusi di tutte le monete, esito dell'ultimo tocco dello stesso livello (±0,3%). Dati giornalieri: solo del giorno chiuso prima. Verso girato sull'operazione.
Modello: alberi (stessi parametri di `h.py`), media di 8 semi, **riaddestrato ogni trimestre** sui soli tocchi già chiusi. Previsioni dal 2019; giudizio 2021-26.
**Correzione**: ogni trimestre si confrontano le previsioni passate, fatte fuori campione, con gli esiti (retta su tutte le monete, più lo scarto di BTC attenuato con 200 casi). La previsione corretta è quella che decide.
1. **voto completo**: si entra se il guadagno previsto corretto è >0,05R, qualunque grado.
2. **due versi**: un secondo modello prevede l'operazione opposta (seguire la corsa: ingresso a mercato, stop 1,5%, obiettivo il livello oltre); si prende il verso migliore se >0,05R.
3. **forte filtrato**: tocco forte e previsione corretta >0.
4. **tabella adattiva**, senza alberi, solo BTC: per ogni grado e verso la media degli ultimi 3 anni di tocchi chiusi, attenuata con 50 casi a zero; si entra se >0,02R.

**Parte C, 5. il prossimo livello.** BTC, ogni 4 ore dal 2018: livelli del pannello (del giorno e in memoria) più vicini sopra e sotto, ad almeno lo 0,3%. Quale viene toccato per primo entro 10 giorni? Riferimento: la sola distanza (probabilità di salire = distanza sotto / somma). Modello: logistica con la distanza e i dati di prezzo, volume, futures e umore, riaddestrata ogni anno sul passato.

**Giudizio 2021-26**: 1-4 su BTC, 60.000 $, rischio 0,5%, una posizione alla volta, contro la regola attuale (solo forti, un ordine). Promossa se: differenza settimanale di rendimento con p ≤0,05 a una coda (Holm su 5); conto sopra la regola attuale sia nel 2021-23 sia nel 2024-26; calo ≤10%; R medio sopra i forti anche sulle altre cinque monete insieme. La 5: errore di Brier sotto il riferimento con p ≤0,05 (t per settimana, Holm su 5) e in entrambi i periodi. Se una passa: controllo con 40 serie di livelli spostati prima di proporla.
Si riporta tutto, anche le bocciate. Niente va online senza il sì dell'utente.

## Aggiunta 1 (27/12/2026, richiesta dell'utente, dopo le parti A e C e prima di qualsiasi risultato della parte B)
«Il modello di addestramento si deve aggiornare ogni giorno». La versione giudicata diventa quella **giornaliera**: a mezzanotte UTC si addestra un modello nuovo su tutti i tocchi già chiusi; la previsione è la media degli ultimi 8 modelli giornalieri (uno per giorno, seme diverso). Anche la correzione con gli errori si rifà ogni giorno. La tabella adattiva si aggiorna già a ogni tocco. Soglie, regole e giudizio non cambiano.
La versione trimestrale si calcola lo stesso, solo per dire se aggiornare ogni giorno serve: non può essere promossa al suo posto.
Parte C: con riaddestramento annuale il modello **non batte la distanza** (Brier 0,2121 contro 0,2109, p 0,91). Si riprova con riaddestramento giornaliero, dichiarato come secondo sguardo.

## Aggiunta 2 (27/12/2026, dopo l'analisi degli errori, prima dei risultati della parte B e della prova)
`errori.py` (descrittivo) mostra che fra i tocchi con corsa ≥3% le entrate arrivate con volume alto nell'ultima ora vanno peggio in tutti e quattro i gruppi (BTC e altre cinque monete, 2018-22 e 2023-26). È notato a posteriori fra 90 dati: su queste sei monete non prova nulla.
**6. arrivo calmo**: tocco forte con volume medio al minuto dell'ultima ora non superiore a `SOGLIA` volte la media dei 7 giorni prima. `SOGLIA` = mediana dei tocchi con corsa ≥3% delle sei monete nel 2018-22, congelata in `calmo.py`.
**Prova unica** su sei monete mai guardate per questo dato: ADA, DOGE, LINK, BCH, TRX, AVAX, tutti gli anni disponibili fino al 24/12/2026, tocchi forti, piano attuale. Passa se: calmi meglio degli agitati con p ≤0,05 (una coda, errore per settimana) **e** calmi in utile in media. Nessun'altra soglia o popolazione dopo aver visto l'esito; i medi e i conti di BTC si riportano come contorno.

## Esito delle prove 1-4 e aggiunta 3 (27/12/2026, prima della conferma)
Versione giornaliera, BTC 2021-26 contro la regola attuale (77.639 $): voto completo 61.981 $, due versi 65.422 $, forte filtrato 71.339 $, tabella adattiva 70.221 $. **0 su 4 promosse** (p da 0,85 a 0,97 sul rendimento settimanale).
A posteriori (`separa.py`): fra i tocchi forti gli approvati (previsione corretta >0) rendono +0,136R contro −0,039R degli scartati sulle cinque monete (p 0,0002) e +0,302R contro +0,084R su BTC (p 0,087). Medi e deboli approvati su BTC restano in perdita.
**Conferma unica** su ADA, DOGE, LINK, BCH, TRX, AVAX: mai usate per addestrare né per scegliere questo filtro. Modelli giornalieri addestrati sulle sole sei monete di prima (stessi dati, stessi semi, media di 8), correzione quotidiana su dodici monete, tocchi forti 2021-24/12/2026. Passa se gli approvati sono in utile (p ≤0,05, una coda, per settimana) **e** meglio degli scartati (p ≤0,05). I medi si riportano come contorno. Nessuna seconda versione.

## Aggiunta 4 (27/12/2026, conferma dell'aggiunta 3 fermata all'inizio, senza esiti visti)
Le fonti diverse da prezzo e volume non migliorano la separazione (`separa.py`: solo prezzo e tutte le fonti danno gli stessi risultati), e dal vivo arrivano con ore di ritardo. La versione da pubblicare usa quindi 25 dati di prezzo e volume, 44 di forma e 4 di memoria degli errori, calcolati con il codice del sito (`radar/predittore.py`, candele da 15 minuti, memoria e correzione ferme a mezzanotte).
**La conferma si fa su questa versione**, con gli stessi criteri: modelli giornalieri addestrati sulle sole sei monete seguite; prova unica su ADA, DOGE, LINK, BCH, TRX, AVAX, tocchi forti 2021-24/12/2026; correzione con la retta delle sei seguite e lo scarto della moneta. Passa se gli approvati (previsione corretta >0) sono in utile (p ≤0,05) **e** meglio degli scartati (p ≤0,05).
I numeri per BTC di questa versione sono quelli che si scrivono sul sito, qualunque siano.
