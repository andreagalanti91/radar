# Il voto dei livelli Dwell · PREREG · 25/12/2026
**Richiesta dell'utente**: «Analizzami tutti i livelli e crea strategia». Le lezioni 173-175 hanno provato un filtro o due alla volta (0 promosse); il passato del singolo livello da solo non predice. Mai provato: un voto che usa
insieme tutte le caratteristiche del tocco, riaddestrato ogni anno solo sul passato, con ingresso solo sui livelli migliori. Attesa a priori: 15% che passi.

**Dati**: Binance spot 1 minuto, 2018 → 23/12/2026; BTC ed ETH (l'addestramento li unisce, ogni moneta è operata a parte, un solo conto). Livelli, tocco, costi ed esecuzione: identici a `dwell_strategia2` (ingresso limite al tocco).
**Eventi**: i tocchi di `oggi` e di `ritorno` (memoria 60 giorni) uniti; se nello stesso minuto e verso ci sono entrambi, uno solo.
**Caratteristiche** (note alla chiusura del minuto prima; segno = verso dell'operazione): corsa verso il livello in 24 ore, 4 ore, 1 ora, 7 giorni; distanza dal VWAP del mese; media 200 giorni; posizione nel range della settimana scorsa; ampiezza
delle ultime 24 ore; distanza del livello oltre e del livello obiettivo; distanza dal numero tondo (1.000 $ BTC, 100 $ ETH); fonte; lato; fine settimana; ora (seno e coseno). Tagliate al 1° e 99° percentile dell'addestramento.
**Modelli** (2): lineare con penalità (ridge, alfa 100 su dati normalizzati); alberi (gradient boosting, 150 alberi, profondità 2, passo 0,03, foglia ≥100). **Uscite** (2): stop 1,5% con obiettivo 2%; stop 1,5% con obiettivo al livello dopo.
**Quota** (2): il 5% o il 10% migliore dei tocchi. Soglia = quantile dei voti ottenuti nell'addestramento a blocchi annuali tolti a turno. In tutto 8 regole. Voto ≤ 0 = nessun ingresso.
**Apprendimento in avanti**: per l'anno A si addestra sulle operazioni chiuse prima del 1° gennaio A; primo anno operato 2021; ogni risultato 2021-26 è quindi fuori campione.
**Conto**: 60.000 $, rischio 1% per operazione, una posizione per moneta, somma dei due conti in ordine di uscita. Calo misurato alle uscite più il peggior punto dell'operazione.
**Passa** chi: è in utile; utili/perdite ≥1,15; calo ≤10% (o ≤10% riducendo il rischio, dichiarandolo); in utile su BTC e su ETH da soli; almeno 4 anni su 6; ≤50 operazioni l'anno; batte la stessa procedura su 40 serie di livelli spostati di 1-4%
(p con correzione di Holm su 8 ≤0,05). Si riportano tutte e 8, anche quelle in utile non promosse, e la regola fissa «corsa 3%, obiettivo 2%» sugli stessi anni.
**Tabella dei livelli di oggi**: per ogni livello distanza, tipo, età, tocchi e respinte dell'1% dal 2018 nella stessa zona (±0,3%). Descrittiva: pochi casi per livello, non sceglie nulla.
**Nota prima dei risultati**: alberi nella versione a istogrammi (stessi parametri), perché quella classica non finiva in tempo; nessun risultato era ancora stato visto.
**Aggiunta, dopo la prova su BTC ed ETH e prima di quella sulle altre monete**: la regola migliore («lineare | obiettivo 2% | migliore 10%») resta congelata, si addestra solo su BTC ed ETH e si applica a BNB, SOL, XRP e LTC, 2021-26 (tondi: 10, 10, 0,1, 10 $).
Conferma se la media per operazione è positiva su almeno 3 monete su 4 e l'insieme è positivo. Si riportano anche solo long e solo short, senza farne regole.
