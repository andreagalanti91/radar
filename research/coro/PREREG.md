# PREREG · Coro: una famiglia di regole che vota, su un conto unico BTC+ETH · 22/12/2026

**Richiesta dell'utente:** «crea una tua nuova strategia. Apprendi da quella vecchia e migliorala con qualunque mezzo. Hai carta bianca.»
Scritto e committato con il motore (`coro.py`) e i test (`test_coro.py`) prima di calcolare qualsiasi rendimento. W3.2 in uso non cambia.

## Perché questa idea (dalla revisione, `research/revisione_dic22`)
1. W3.2 decide un giorno la settimana: dal 2021 la domenica fa 102 mila $, gli altri giorni da 49 a 90 mila. È fortuna, non abilità.
2. Il 74% del guadagno viene da un'uscita (distribuzione, soglia 0,0009) che dal 03/2024 non scatta più.
3. BTC ed ETH hanno conti separati: quando uno è fermo il suo capitale non lavora.
Non aggiungo indicatori (oltre 50 studi respinti) e **non cerco parametri**: tolgo le scelte singole. Già visto: W2 divisa in 7 giorni (60,7 mila $, calo −23,6%,
`research/sfida_w3`), i 7 giorni di W3.2, i vicini della soglia di distribuzione, W3.2 su ETH e altcoin. Mai provati: voto della famiglia intera, conto condiviso.

## Regola
**Membri (189 per asset)** = 7 giorni di chiusura × SMA {30, 40, 50} settimane × distanza di stop e trailing {2,0; 2,5; 3,0} ATR × distribuzione {soglie × 2/3, × 1, mai}.
Tutto il resto come `radar/weekly.py`. Unica differenza: lo stop si valuta sulla **chiusura giornaliera** e si esegue all'apertura dopo, perché 189 livelli non si possono
mettere come ordini. Ogni membro dà un'esposizione con segno fra −1 e 1 (tetto di rischio 25% allo stop).
**Voto** T = media dei 189. **Conto condiviso (candidato C2):** peso = T di ciascun asset; se la somma dei valori assoluti supera 1 si riducono in proporzione. Mai leva.
**Ordini:** all'apertura dopo la chiusura giornaliera, solo se il peso dista almeno 0,10 dall'obiettivo, se cambia segno o se l'obiettivo è zero.
Costi: long spot 0,20% per lato, short perpetuo 0,15% per lato più funding reale (come W3.2). Liquidità a rendimento zero.

## Confronti
- **R** = W3.2 com'è nel tool, conti separati 50/50, per ognuno dei **7 giorni di chiusura**. È il riferimento onesto. La domenica si riporta sempre, ma è la più fortunata.
- Scomposizione (non decide): **C1** coro a conti separati; **C3** W3.2 della domenica su conto condiviso.
Periodo: 04/01/2021 → ultima domenica dei dati, BTC+ETH. Prima parte 2021–23, seconda 2024–26. Solo BTC anche 2018–20 (flusso approssimato).

## Criteri (candidato unico C2; tutti necessari)
1. Sharpe settimanale maggiore della media dei 7 R e di almeno 6 dei 7.
2. Sharpe maggiore della media dei 7 R in entrambe le metà.
3. A pari volatilità della media dei 7 R: calo massimo non peggiore della loro media e capitale finale ≥ la loro mediana.
4. Il criterio 1 regge a costi doppi e con un giorno di ritardo in più (stesse modifiche solo a C2).
5. **Il meccanismo regge su dati mai usati per W3.2:** altcoin del pannello `research/premi` (delistate comprese) con almeno 1.100 giorni in un tratto: media fra monete di
   Sharpe(coro) − media degli Sharpe dei 7 R della stessa moneta > 0, p < 0,05 a una coda (bootstrap a blocchi di 13 settimane sulle date, comuni a tutte le monete).

**PASSA → da seguire sulla carta e da presentare all'utente**; nessun esito autorizza da solo capitale reale o modifiche a W3.2. Altrimenti RESPINTA.
Su BTC+ETH si riporta p della differenza di Sharpe, ma non decide: con ~310 settimane e serie molto correlate l'errore standard atteso è ~0,2, quindi si vedrebbe solo un
vantaggio di ~0,5. Attesa: +0,1/+0,3 di Sharpe. **Attesa dichiarata:** meno capitale finale della domenica di W3.2, calo più piccolo; probabilità di PASSA ~40%.

## Riportato, non decide
Finale, CAGR, calo, Sharpe, ordini l'anno, esposizione media; anni; confronto con la domenica a pari volatilità; bande 0,05 e 0,20; senza il trimestre migliore; coro senza la
dimensione dei giorni (solo parametri) e solo giorni; leva 1,25 e 1,5 con calo atteso da ricampionamento (se C2 passa).

## Limiti
La famiglia è centrata su valori scelti in passato su BTC (stesso vantaggio per R, quindi il confronto è alla pari, i livelli assoluti no). 2021–26 è visto in decine di studi.
Lo stop sulla chiusura espone a crolli dentro la giornata: si riporta il giorno peggiore.

## Deviazione 1 (dopo la prima esecuzione, committata prima di rieseguire)
Esito della prima esecuzione: RESPINTA, 0 criteri su 5. Un controllo successivo ha mostrato che il conto riporta il **peso** all'obiettivo mentre W3.2 tiene ferma la
**quantità**: con le stesse operazioni di W3.2 dava 59.520 $ invece di 72.236 $ (tutto da tre short lunghi). Il confronto era quindi sfavorevole al coro.
Si riesegue una volta con `--deriva`: si ordina solo quando l'obiettivo cambia di almeno 0,10 rispetto all'ultimo eseguito. Stessi criteri, niente altro cambia.
La correzione nasce dopo aver visto i risultati: se così passasse, il verdetto sarebbe al massimo «ipotesi», non PASSA.
