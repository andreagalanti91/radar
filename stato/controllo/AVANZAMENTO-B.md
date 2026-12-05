# Blocco B (Wallet e Profilo) + A19 + B4 · avanzamento

File: `radar/pages/wallet.html`, `radar/pages/profilo.html`, test in `tests/test_wallet_b.py` (nuovo), `tests/test_wallet.py`, `tests/test_profilo.py`.
Peso di partenza: wallet.html 131.683 + profilo.html 25.751 = 157.434 byte (saldo da tenere a zero o sotto).

| Voce | Stato | Nota |
|---|---|---|
| Lettura dei rapporti e del codice | fatto | C6, C5 (L1), script del controllore |
| Test che riproducono (B1, B2, B3, lievi, A19, B4) | fatto | `tests/test_wallet_b.py`: 16 test, tutti falliti sul codice di partenza per il difetto (XMR a 118,70 $, "2.805" = 2805, aliquota "abc" accettata, −$471, 12:00, anno 2025, "$0,000005") |
| B1 prezzo da una sola fonte | fatto (codice e test) | fonti ordinate (exchange e mercato della posizione per primi), prezzo fermo da oltre 1 ora o senza scambi scartato, due fonti a confronto (soglia 5%), "prezzo da verificare" con scelta o prezzo a mano, fonte e ora su ogni prezzo |
| B2 numeri ambigui e fuori scala | fatto (codice e test) | `C.readNum` unica; "2.805" chiede quale lettura; blocco con spunta per prezzo oltre il 50% e margine oltre il 100% del capitale |
| B3 aliquota, commissione, margine non validi | fatto (codice e test) | errore visibile, niente salvataggio; `WalletAPI.setAliquota` rifiuta i valori non validi |
| Lievi C6 (L1, L2, L3, L7) | fatto (codice e test) | liquidazione superata, ora sul prezzo a mano e prezzo fermo dichiarato, anno fiscale e cambio in ora italiana, importi arrotondati dai centesimi |
| A19 ora dell'ultimo giro nel Profilo | fatto (codice e test) | legge `R.giro` (ISO UTC, lo fornisce il lato Python); senza `giro` nessuna ora |
| B4 prezzi sotto 0,01 $ troncati | fatto (codice e test) | 4 cifre significative sotto 0,01 $; campi senza notazione esponenziale |
| Test esistenti aggiornati | fatto | test_wallet.py (parseNum, "1.000", "61.000"), test_capitale.py ("10.000"): codificavano la vecchia lettura a migliaia |
| Peso a saldo zero | fatto | wallet.html 131.683 → 131.848, profilo.html 25.751 → 25.392: somma 157.434 → 157.240 (−194 byte). Recupero con funzioni comuni (riquadri, avvisi, barra dei pulsanti), CSS uniti, codice morto e commenti |
| Render 400/1280, chiaro/scuro | fatto | 32 immagini in `stato/ux-varianti/controllo/img/` (prefissi `wallet-` e `profilo-`), report pubblicato + `giro`; errori JS 0, scorrimento orizzontale 0 |
| Prova con le API vere (data-api.binance.vision, Bitget, OKX) | fatto | XMR 296,16 $ da Bitget perp (Binance ferma scartata); CAT e BB "da verificare"; BEAM confermato; moneta inesistente → "inserisci" |
| Test finali | fatto | test_wallet, test_profilo, test_capitale, test_wallet_b: verdi. test_pagina_leggera: la soglia di 850.000 byte dipende dal template in lavorazione dell'altro agente (pagina a 850.802 con il template a +1.478 byte sul commit; le due pagine del blocco B sono a −194) |
| Suite completa | 19 falliti, tutti del template in lavorazione | `dmQ`/`escS` non definiti, `#dxOpen`, riquadro "quando esce": gli stessi 19 falliscono anche con wallet.html e profilo.html dell'ultimo commit |

## Aperto / da decidere

- Soglie scelte: prezzo fermo oltre 1 ora = scartato; due fonti oltre il 5% = da verificare. Da confermare.
- Bitget riporta l'ora del server, non dell'ultimo scambio: un suo prezzo fermo si riconosce solo dal volume a zero nelle 24 ore.
- Lievi L4, L5, L6 di C6: non richiesti, non toccati.
- A19 mostra l'ora solo se il lato Python scrive `R.giro`.

## Ritocchi della revisione indipendente (05/12/2026)

Test in `tests/test_wallet_b.py`, classe `Revisione` (11 test, rossi prima della correzione; i due del punto 3 coprono vuoti e sono provati per mutazione).

| Punto | Stato | Nota |
|---|---|---|
| 1a prezzo pubblico sbagliato non correggibile | fatto | "cambia" sempre presente; il prezzo a mano prevale finché l'utente non lo toglie ("Togli la mia scelta: torna il prezzo pubblico") |
| 1b conferma solo da un altro exchange | fatto | due mercati dello stesso exchange non sono due fonti: resta "fonte unica" |
| 1c prezzo lontano dal prezzo medio | fatto | soglia: sotto un decimo o sopra dieci volte il prezzo medio (oltre −90% o oltre +900%); avviso con "Cambia il prezzo"; non vale per il prezzo scritto a mano |
| 2 conferma fuori scala annullata dal prezzo che si muove | fatto | la chiave della conferma contiene solo i valori scritti dall'utente |
| 3 vuoti nei test | fatto | commissione "5" e "2,01", margine e commissioni "-5", modifica di un movimento a 2,805 / 178,253 senza domanda, conferma che resiste; 9 mutazioni, tutte colte |
| 4 ETH con due fonti discordi | fatto | niente ripiego sull'ultima chiusura: "Prezzo da verificare" |
| 5 età del prezzo e orologio del dispositivo | fatto | età rispetto alla quotazione più recente ricevuta; l'orologio del dispositivo vale solo con la soglia larga di 24 ore; piè di pagina precisato per Bitget |
| 6 testi | fatto | "Dati aggiornati alla chiusura giornaliera del…"; "è short: la posizione" |
| Peso | fatto | wallet.html 131.765 + profilo.html 25.395 = 157.160 (−80 rispetto a 157.240) |
| Render | fatto | `wallet-prezzo-lontano-dal-medio`, `wallet-cambia-il-prezzo`, `wallet-prezzo-a-mano-che-prevale`, `wallet-togli-il-prezzo-a-mano`, `wallet-eth-da-verificare`, `wallet-pie-di-pagina`, `profilo-senza-ora` × 400/1280 × chiaro/scuro; errori JS 0, scorrimento orizzontale 0 |
| Test indicati | verdi | `tests.test_wallet_b tests.test_wallet tests.test_profilo tests.test_capitale tests.test_pagina_leggera`: 79 test, OK |

## Ricontrollo R2 (05/12/2026, dopo il commit 930b756)

Test in `tests/test_wallet_b.py`, classe `Ricontrollo2` (+ A19 e `Revisione` aggiornati). Nota di lavoro: il template è in modifica da un altro agente
e a tratti rompe la pagina; i test si provano su una copia con il template dell'ultimo commit (`scratchpad/prova.sh`).

| Voce | Stato | Nota |
|---|---|---|
| Test rossi per M1, M4, L1, L2, L3, L4, L5, L8 | fatto | 10 falliti sul codice di partenza per il difetto |
| 1 · M1 quotazione unica ferma da 1 a 24 ore | fatto | riferimento = ora del server di un exchange (in ogni risposta di Bitget; altrimenti richiesta dell'ora a Bitget, poi OKX); senza, la più avanti fra orologio del dispositivo, quotazione più recente e `R.giro`. Oltre un'ora: scartata; se era già a schermo, avviso e fuori dal totale. Etichetta con il giorno se non è di oggi |
| 2 · M4 Profilo: chiusura di W3.2 | fatto | `R.weekly.date`, poi `R.weekly_eth.date`, poi `R.date` |
| 3 · L1 Profilo: ora italiana dichiarata | fatto | `timeZone: "Europe/Rome"` + "(ora italiana)" |
| 4 · L2 senza prezzi: "parziale" | fatto | "oggi (24 h)", "aperto", "valore del conto" e "Se chiudessi oggi" dichiarano "parziale: N senza prezzo valido" |
| 5 · L3 scheda dubbia fuori dal totale | fatto | prezzo lontano o fermo: fuori da totale, oggi e tasse "se chiudessi"; l'utente può confermare la fonte ("È la mia moneta") |
| 6 · L4 "margine di sicurezza non rispettato" | fatto | scheda e riepilogo di Apri posizione: "liquidazione prima dello stop" solo se vero |
| 7 · L5 "al cambio di oggi" | fatto | i dollari sotto gli euro sono dichiarati "≈ … al cambio di oggi" |
| 8 · L8 soglia per la fonte unica | fatto | fonte unica: sotto un terzo o sopra il triplo del prezzo medio; confermata: un decimo e dieci volte (a 5 volte non scattava perché la soglia era 10) |
| 9 · Apri posizione su ETH | fatto | data della chiusura da `R.weekly_eth.date`; al passo 2 parte la richiesta all'exchange scelto e il prezzo precompilato è il suo |
| 10 · Profilo, modulo del capitale | fatto | "Le percentuali di ogni moneta restano uguali; il totale di Oggi dipende dalla quota BTC/ETH e le Opzioni dai contratti interi." |
| Peso | fatto | wallet.html 131.766 + profilo.html 25.373 = 157.139: saldo −21 byte rispetto a 157.160 |
| Mutazioni | fatto | 17 mutazioni, tutte colte dai test |
| Prova con le API vere | fatto | richiesta dell'ora a Bitget e OKX funziona dal browser (CORS); con l'orologio avanti di 3 ore prezzi veri mostrati senza avvisi |
| Render | fatto | `wallet-quotazione-ferma-scartata`, `wallet-quotazione-ferma-scheda`, `wallet-prezzo-lontano-fuori-dal-totale`, `wallet-prezzo-lontano-scheda`, `wallet-conferma-della-fonte`, `wallet-prezzo-fermo-fuori-dal-totale`, `wallet-margine-di-sicurezza`, `wallet-apri-eth-prezzo-dell-exchange`, `profilo-dati-aggiornati`, `profilo-modulo-del-capitale` × 400/1280 × chiaro/scuro; errori JS 0, scorrimento 0 |
| Test | verdi | repo vero: `tests.test_wallet_b tests.test_wallet tests.test_profilo tests.test_pagina_leggera` 81 test OK; `test_capitale` verde sulla copia |
| Prezzo a mano nel totale (decisione del coordinatore) | fatto | il prezzo a mano resta in totale, «oggi» e «se chiudessi oggi» anche dopo un'ora; sulla scheda avviso con data e ora d'inserimento, senza "fuori dal totale"; accanto al totale "comprende N prezzi a mano (dal gg mese)". Test `Ricontrollo2.test_prezzo_a_mano_resta_nel_totale`. Peso: wallet.html 131.762 + profilo.html 25.373 = 157.135 (−4 rispetto a 157.139). Render `wallet-prezzo-a-mano-nel-totale`, `wallet-prezzo-a-mano-scheda` |
