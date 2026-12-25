# Preregistrazione · le liquidazioni attirano il prezzo? Seconda prova (25/12/2026, scritta PRIMA dei risultati)

Richiesta dell'utente: «Le liquidazioni mi sembra attraggono il prezzo. Ripeti studio su questa linea». Prima prova: lezione 81.
Cosa cambia: controllo a pari volatilità e movimento recente (prima solo a pari distanza), prova "chi arriva prima", ETH come
replica indipendente (mai usato), BTC fino al 24/12/2026, orizzonti più brevi.

## Dati
Binance USDT-M, archivio pubblico: candele 1h e open interest a 5 minuti (ultimo valore dentro l'ora). BTC dal 01/12/2020, ETH dal
01/12/2021 (inizio dell'archivio). Mappa = radar/liqmap.build (quella del sito, 50/50) ogni 4 ore, solo dati fino a quell'ora; cluster = liqmap.clusters.

## Controllo
Per ogni evento le 300 mappe della stessa moneta più simili per volatilità 24h, volatilità 7 giorni e movimento 24h (in unità di
volatilità), distanti almeno 10 giorni: stessa distanza e stesso lato, ma senza guardare le liquidazioni.
Intervalli: bootstrap a blocchi di una settimana, 2.000 ripetizioni, 95%.

## Prove principali
- P1 · raggiungimento: il cluster più GRANDE di ogni lato (distanza 0,5–8%) è toccato entro 24 ore più spesso del controllo?
- P2 · chi arriva prima: cluster significativo più vicino a distanza d (0,5–3%): il prezzo tocca il cluster prima del livello a
  distanza d dalla parte opposta (entro 72 ore; stessa ora per entrambi = escluso)? Misura diretta dell'attrazione.
- P3 · peso: in P2 l'effetto del terzo di cluster più grandi (in quota dell'open interest) supera quello del terzo più piccolo?
- P4 · direzione: con squilibrio entro ±5% di almeno il 20%, rendimento a 12 ore verso il lato pesante meno il controllo; deve superare 0,10% di costi.

## Criterio
Passa se: effetto ≥ 3 punti (P4: ≥ 0,10%), intervallo tutto sopra zero, stesso segno prima e dopo il 01/01/2024, in ENTRAMBE le monete.
"Le liquidazioni attirano il prezzo" solo se passano P1 e P2. Se passa solo una parte si dice quale.
Secondarie, solo descrittive: P1 a 4, 12 e 72 ore e per lato; quanto spesso il prezzo tocca almeno uno dei 6 livelli mostrati entro
24 ore, contro 6 livelli presi da un altro giorno simile (spiega l'impressione a occhio).

## Fuori da questo studio
Le posizioni vere on-chain: research/liq_onchain/PREREG.md chiede almeno 60 giorni e non prima del 15/01/2027; oggi sono 44. Non guardate.
