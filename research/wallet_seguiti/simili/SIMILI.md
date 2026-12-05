# Wallet simili al riferimento · esito della ricerca · 04/12/2026 (dati alle 12:32 UTC)

Riferimento: `0x2fcb6898d5a0623de19c3691904927685014c4d8`. Criteri: `../CRITERI.md`, Parte 2, applicati come scritti.
Fonte: solo API pubblica di Hyperliquid (classifica pubblica e `POST /info`). Nessuna lettura di Hyperdash, nessun avviso.

## Conclusione

30 conti passano tutti gli 8 filtri. I primi 5 per la classifica fissata (risultato totale / calo massimo in dollari) sono
qui sotto. **La classifica, applicata alla lettera, non premia chi somiglia al riferimento**: 4 dei primi 5 non sono
trader nel senso cercato (un colpo solo a leva alta su un conto quasi vuoto fino a un mese fa; tre detentori di HYPE spot
con una copertura short, il cui risultato sui perp è negativo). I criteri non sono stati toccati: lo segnalo, non lo correggo.
I due conti che passano tutti i filtri e somigliano davvero sono il n. 4 (stile del riferimento: solo short su monete
minori, leva bassa) e il n. 13 (stile dell'utente: BTC ed ETH, long e short). Sceglierli al posto dei primi due è una
decisione dell'utente, perché cambia la regola di classifica scritta.

| # | Ruolo | Indirizzo | Conto $ | Risultato totale $ | di cui perp $ | Calo max | Calo max $ | Rapporto | Aperture/mese | Durata mediana | BTC/ETH |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | scelto | `0xf39e1e2dd85ca64105e921b6f857a2f4fc565cb9` | 668.929 | 553.736 | 554.305 | 4,7% | 20.724 | 26,7 | 0,3 | ≥ 305 g (l'unica che conta: 11 g) | 97% (solo ETH short) |
| 2 | scelto | `0x0a3343b600d81cdaac131342652241cd32e14349` | 2.088.016 | 1.429.464 | −204.874 | 3,8% | 58.597 | 24,4 | 0,0 | ≥ 729 g | 0% |
| 3 | riserva | `0xcd40cdc66cef14ead5ed3887753d75fc555f9a93` | 405.142 | 49.163 | −231.148 | 0,4% | 4.051 (minimo tecnico) | 12,1 | 0,3 | 45 g | 0% |
| 4 | riserva | `0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f` | 575.479 | 299.916 | 292.634 | 24,5% | 32.489 | 9,2 | 5,7 | 3,9 g | 0% |
| 5 | riserva | `0xf42765dc149d46fe83b077d3a7ef198c510db6d6` | 1.214.887 | 522.632 | −12.740 | 4,7% | 58.164 | 9,0 | 0,3 | 68 g | 0% |
| 13 | (preferenza BTC/ETH) | `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352` | 1.526.877 | 1.248.436 | 1.383.562 | 24,9% | 321.335 | 3,9 | 6,0 | 11,1 g | 67% (3 long, 3 short) |
| – | riferimento | `0x2fcb6898d5a0623de19c3691904927685014c4d8` | 2.640.675 | 5.533.194 | 5.236.217 | 67,9% | 1.090.066 | 5,1 | 2,3 | ≥ 98 g | 35% (BTC long e short) |

## Avvertenza: selezione dei sopravvissuti

La classifica pubblica contiene solo chi ha vinto finora: chi ha perso tutto con lo stesso metodo non c'è. Un wallet
scelto così non è una prova di metodo e non dice nulla sul suo futuro. Uso previsto: contesto, mai segnale per W3.2.
Vale doppio per il n. 1 (un'operazione sola) e per chi ha poche operazioni chiuse: con 1–3 operazioni non si distingue
l'abilità dal caso.

## Il riferimento passerebbe i filtri? No, cade sul filtro 4

- Filtri 1, 2, 3, 5, 6, 7 superati: conto 2,64 M$ (conto perp 850.313 $), storia 625 giorni, risultato totale +5,53 M$,
  ultimi 30 giorni +412.137 $, 2,3 aperture al mese, durata mediana ≥ 98 giorni, volume mensile 6,9 volte il conto,
  leva 0,12 (98.477 $ di esposizione, tutta short, 21 posizioni).
- Filtro 4 non superato: calo massimo 67,9% sulla storia intera. Viene dal 2025: a luglio 2025 il risultato cumulato
  passa da +232.601 $ a −857.465 $ su un conto fra 0,6 e 1,5 M$. Negli ultimi 365 giorni il calo massimo è 15,2%
  (615.377 $). Con rapporto 5,1 starebbe fra il 7° e l'8° posto.
- Quindi "poco drawdown" descrive l'ultimo anno del riferimento, non la sua storia.

## Conteggi per filtro

Pre-filtro sulla classifica (47.348 righe; ogni riga cade sul primo filtro non superato):

| Passo | Cadono | Restano |
|---|---|---|
| Valore del conto < 250.000 $ (filtro 1) | 41.182 | 6.166 |
| Vault (filtro 8) | 41 | 6.125 |
| Risultato totale ≤ 0 (filtro 3) | 1.816 | 4.309 |
| Risultato a 30 giorni < −5% del conto (filtro 3, dato della classifica) | 429 | 3.880 |
| Volume mensile > 20 volte il conto (filtro 6) | 418 | 3.462 (3.461 senza il riferimento) |

Fase 1, `portfolio` per 3.552 conti (i 3.461 del pre-filtro più 91 indirizzi noti a `radar/scout.py` che il pre-filtro
avrebbe escluso):

| Filtro | Non lo superano (anche più d'uno a testa) | Primo filtro non superato |
|---|---|---|
| 1 Valore ≥ 250.000 $ | 83 | 83 |
| 2 Storia ≥ 180 giorni | 536 | 517 |
| 3 Risultato totale > 0 e 30 giorni ≥ −5% | 2.587 | 2.308 |
| 4 Calo massimo ≤ 25% | 3.055 | 451 |
| 6 Volume mensile ≤ 20 volte il conto | 37 | 0 |
| Superano 1, 2, 3, 4, 6 | | 193 |

Fase 2, esecuzioni e posizioni per tutti i 193 (nessuno fuori budget):

| Filtro | Non lo superano | Primo filtro non superato |
|---|---|---|
| 5 Poche mosse | 137 (104 senza alcuna operazione attiva in 90 giorni; 22 durata mediana < 2 giorni; 5 più di 30 aperture al mese; 6 entrambe) | 137 |
| 7 Leva ≤ 3 | 34 | 25 |
| 8 Vault o collegato al riferimento | 1 (vault) | 1 |
| **Superano tutti gli 8** | | **30** |

Due letture dei conteggi:
- Filtro 3: la classifica dà il risultato a 30 giorni dei soli perp; `portfolio` dà il conto intero, spot compreso. La
  maggior parte dei 2.587 sono detentori di HYPE spot che nel mese hanno perso il 25–35% senza fare un'operazione.
- Filtro 7: 32 dei 34 bocciati hanno leva ≤ 3 se misurata sul conto intero; 23 di questi cadono solo sul filtro 7. È
  l'effetto dell'approssimazione A7 (leva sul solo conto perp), dichiarata prima di guardare e non modificata.

## Schede

Valori in dollari. "Conto perp" = `clearinghouseState` su tutti i DEX. Risultati per periodo dal conto intero.

### 1 · scelto · `0xf39e1e2dd85ca64105e921b6f857a2f4fc565cb9`
- Conto 668.929 (conto perp 0: fondi spostati sullo spot). Risultato totale +553.736; 365 g +553.735; 90 g +554.289;
  30 g +552.826; 7 g −1.
- Calo massimo 4,7% (20.724 $). Rapporto 26,7. Storia 352 giorni, ma il conto valeva fra 0 e 10.000 $ fino a ottobre
  2026 e 92.000 $ il 4 novembre.
- Operatività 90 giorni: 1 apertura (0,3 al mese), 3 operazioni attive, tutte chiuse. Durata mediana ≥ 305 giorni per
  via di due posizioni minori (xyz:SMSN, xyz:SKHX, circa 50.000 $ l'una) aperte prima dei dati; l'operazione che fa il
  risultato è una sola: ETH short dal 4 al 15 novembre 2026, 3,78 M$ di volume, +549.665 $.
- Monete: ETH 97%. Lato short. Leva ora 0, nessuna posizione aperta. BTC/ETH 97% del volume, solo short su ETH.
- Simile al riferimento: short, poche mosse. Diverso: tutto il risultato viene da una operazione di 11 giorni con
  un'esposizione molto superiore al conto di partenza (il filtro 7 misura la leva solo oggi, quando è zero). Non è
  "poco drawdown" dimostrato: è una storia di un mese. Lontano dallo stile dell'utente (settimane o mesi, leva contenuta).

### 2 · scelto · `0x0a3343b600d81cdaac131342652241cd32e14349`
- Conto 2.088.016 (conto perp 178.070). Risultato totale +1.429.464, di cui perp −204.874: il guadagno viene dallo spot.
  365 g +194.546; 90 g +16.682; 30 g +958; 7 g +2.361.
- Calo massimo 3,8% (58.597 $). Rapporto 24,4. Storia 1.094 giorni.
- Operatività 90 giorni: nessuna apertura, nessuna esecuzione perp, 9 esecuzioni spot. Una sola operazione attiva, aperta
  da almeno 729 giorni.
- Posizione aperta: HYPE short 401.601 $ (in perdita di 319.294 $). Leva 2,26 sul conto perp, 0,19 sul conto intero.
  BTC/ETH 0%.
- Simile al riferimento: short tenuto a lungo, leva bassa sul conto intero. Diverso: è una copertura di HYPE detenuto
  in spot, non una serie di operazioni; il calo basso viene dalla copertura. Nessuna indicazione utile su BTC/ETH.

### 3 · riserva · `0xcd40cdc66cef14ead5ed3887753d75fc555f9a93`
- Conto 405.142 (conto perp 189.722). Risultato totale +49.163, di cui perp −231.148. 365 g +27.656; 90 g +5.786;
  30 g +1.307; 7 g +123.
- Calo massimo 0,4% (minimo tecnico di 4.051 $ applicato). Rapporto 12,1. Storia 485 giorni.
- Operatività 90 giorni: 1 apertura, 2 operazioni (1 chiusa in perdita), durata mediana 45 giorni; 910 esecuzioni spot.
- Posizione aperta: HYPE short 215.724 $ (+100.356 $). Leva 1,14 sul conto perp. BTC/ETH 0%.
- Stesso schema del n. 2: HYPE spot più short di copertura, rendimento basso e liscio (circa +7% l'anno). Non è un trader.

### 4 · riserva · `0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f` · il più simile al riferimento
- Conto 575.479 (conto perp 139.655). Risultato totale +299.916, di cui perp +292.634. 365 g +317.118; 90 g +85.629;
  30 g −18.988 (−3,3% del conto); 7 g −22.632.
- Calo massimo 24,5%, appena sotto la soglia (32.489 $: il calo percentuale viene dai primi mesi, a conto piccolo).
  Rapporto 9,2. Storia 415 giorni.
- Operatività 90 giorni: 17 aperture (5,7 al mese), 18 operazioni, 17 chiuse, 16 in guadagno (94%). Durata mediana 3,9 giorni.
- Monete: EIGEN 72%, ZEC 14%, xyz:ANT 7%, OP, UNI, PUMP. Solo short (18 su 18). BTC/ETH 0%.
- Posizione aperta: xyz:ANT short 90.135 $ (−15.905 $). Leva 0,65 sul conto perp, 0,16 sul conto intero.
- Simile al riferimento: solo short su monete minori, esposizione piccola rispetto al conto, risultato dai perp. Diverso:
  operazioni di giorni e non di mesi, conto 5 volte più piccolo, nessun BTC/ETH; ultimo mese negativo. Per l'utente vale
  come lettura del lato short sulle monete minori, non come indicazione su BTC/ETH.

### 5 · riserva · `0xf42765dc149d46fe83b077d3a7ef198c510db6d6`
- Conto 1.214.887 (conto perp 40.674). Risultato totale +522.632, di cui perp −12.740. 365 g +44.933; 90 g −29.378;
  30 g −34.934 (−2,9%); 7 g −6.839.
- Calo massimo 4,7% (58.164 $). Rapporto 9,0. Storia 611 giorni.
- Operatività 90 giorni: 1 apertura, 2 operazioni (1 chiusa in perdita), durata mediana 68 giorni; 50 esecuzioni spot.
  Monete: HYPE 71%, ENA 29%. Un long e uno short. BTC/ETH 0%.
- Posizione aperta: ENA long 30.813 $ (−4.024 $). Leva 0,76 sul conto perp, 0,03 sul conto intero.
- Conto soprattutto spot, guadagno fatto nel 2025 e fermo da allora. Poco simile.

### 13 · fuori dai cinque · `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352` · il primo che soddisfa la preferenza BTC/ETH long e short
- Conto 1.526.877 (conto perp 1.341.153; massimo storico 2.461.584, poi prelievi). Risultato totale +1.248.436, perp
  +1.383.562. 365 g +1.121.800; 90 g +149.910; 30 g +199.529; 7 g +187.980.
- Calo massimo 24,9%: a un decimo di punto dalla soglia (321.335 $). Rapporto 3,9. Storia 394 giorni.
- Operatività 90 giorni: 18 aperture (6 al mese), 21 operazioni, 13 chiuse (9 in guadagno, 69%), durata mediana 11,1 giorni.
- Monete: BTC 57%, SOL 10%, ETH 10%, ZEC 6%, xyz:SP500 5%, xyz:GOOGL 4%. Operazioni 11 long e 10 short; su BTC/ETH 3 long
  e 3 short. BTC/ETH 67% del volume.
- Posizioni aperte (8): xyz:SP500 short 884.028; BTC short 468.909 (+53.112); ZEC short 461.380; xyz:GOOGL short 245.948;
  xyz:HOOD long 108.495; GRASS long 78.047; LIT short 51.342; ENA short 49.506. Leva 1,75; esposizione netta short 1,97 M$.
- Simile allo stile dell'utente: BTC ed ETH nei due versi, operazioni di una-due settimane, leva contenuta. Diverso dal
  riferimento: più attivo, più leva, anche indici e azioni. È il conto più utile come contesto per W3.2, ma è 13° nella
  classifica scritta. Secondo e ultimo con la preferenza: `0xce508465b243216fcf372d3146fd62e8f7a7b8e2` (21°: 9,7 aperture
  al mese, durata 7 giorni, calo 12,6%, BTC/ETH 48%, ora senza posizioni).

Altri che passano tutti i filtri con risultato dai perp (elenco completo in `profili.csv`, colonna `ruolo`):
`0xa68eb8520766ca5eae81e547128d5cc3fa909a1e` (6°, short tenuti a lungo su LIT, oro, PENDLE, PUMP, BTC; calo 5,6%),
`0x503ff4d3b508aff1cf4260dbd814505eb6f7b2e9` (10°, un BTC short da 211 giorni, +192.535 $ non realizzati; calo 15,6%),
`0xd0519272eaa0eb0d024b48342e83d237938a9450` (11°, 8 short chiusi su BTC, ETH, ZEC, NEAR; calo 14,7%).

## Perché la classifica scritta premia conti poco simili

Non è un invito a cambiare i criteri a posteriori, è quello che i dati mostrano:
1. Nessun filtro chiede che il risultato venga dai perp: chi tiene HYPE spot coperto con uno short ha calo minimo e sale.
2. Il rapporto risultato / calo in dollari premia chi ha fatto un solo colpo senza cali precedenti (n. 1).
3. La storia (filtro 2) conta i giorni dal primo movimento, non da quando il conto ha capitale.
4. La leva (filtro 7) è misurata solo oggi: non vede la leva usata nell'operazione che ha fatto il risultato.
Se l'utente vuole, si possono preregistrare filtri aggiuntivi (quota del risultato dai perp, numero minimo di operazioni
chiuse, capitale medio minimo nel periodo) e rifare la classifica: i dati sono già in `dati/`.

## Approssimazioni (dichiarate nel docstring di `cerca.py` prima di guardare chi passava)

- A0 budget: `portfolio` prima per 559 prioritari, poi esteso a tutto l'universo del pre-filtro (A0-bis) perché solo 7
  prioritari passavano la fase 1; soglie invariate. Fase 2 per tutti i 193.
- A1 valore = conto intero da `portfolio` (perp + spot), come nella classifica.
- A2 storia = giorni dal primo punto non nullo di `portfolio.allTime`, non dalla prima esecuzione (se ne vedono solo
  le ~10.000 più recenti).
- A3 risultato a 30 giorni dalla finestra `month` di `portfolio` (conto intero).
- A4 calo massimo % come `scout.max_dd` sull'indice Modified Dietz, su tutta la storia più le finestre `month` e `week`.
  I punti di `allTime` sono settimanali: i cali dentro la settimana non si vedono, il calo vero può essere maggiore.
  Calo in dollari = massima discesa del risultato cumulato; minimo tecnico 1% del conto.
- A5 operazione = da zero a zero per moneta perp, da `startPosition`; le esecuzioni spot non contano. Fino a 12.000
  esecuzioni per conto; per 16 conti su 193 non coprono 90 giorni e il ritmo è calcolato sul tratto coperto. Durata
  mediana sulle operazioni attive nei 90 giorni, con limite inferiore per quelle aperte o iniziate prima dei dati.
  Nessuna operazione attiva = filtro non superato.
- A6 volume mensile da `portfolio.month.vlm`.
- A7 leva = esposizione su tutti i DEX / conto perp (misura più severa).
- A8 vault dall'elenco pubblico; `userRole` e registro dei trasferimenti solo per i primi 20.
- A9 la preferenza BTC/ETH non cambia l'ordine.

Correzioni di misura fatte dopo il primo giro, scritte nel docstring, soglie invariate:
- Ordine delle esecuzioni nello stesso millisecondo: l'API non le dà in ordine; ricostruito con `startPosition`
  (verificato sul riferimento: 0 rotture di catena su 2.000 esecuzioni). Fatta prima della fase 2.
- A8-bis: la regola "nessuna controparte in comune" bocciava 15 finalisti su 20 per indirizzi di infrastruttura
  (distributore del token MAX, indirizzo di sistema 0x2000…0000, ponte UETH). Ora conta solo una controparte non di
  infrastruttura. Nessun finalista ha legami col riferimento.
- A5-bis: il primo del primo giro (`0x677d831aef5328190852e24f13c46cac05f984e7`) aveva un'operazione "aperta" da 1.375
  giorni senza posizione reale né esecuzioni da 90 giorni. Ora "aperta" lo decide `clearinghouseState`. Effetto: quel
  conto esce, i passanti restano 30. Il primo giro è conservato in `dati/fase2_primo_giro.json`.

## Limiti

- Fotografia di un solo istante: leva, posizioni e risultato a 30 giorni cambiano di giorno in giorno.
- I mercati con sigla `#…` (contratti a esito) sono trattati come perp nella ricostruzione; non toccano i primi cinque.
- Il conto perp può essere solo una parte del capitale (collaterale in spot): per questo la leva A7 è severa.
- Risultati non realizzati compresi: il n. 2 ha −319.294 $ aperti sullo short di HYPE, compensati dallo spot.
- Nessuna verifica di identità: due indirizzi diversi possono essere della stessa persona.

## File e riproduzione

- `cerca.py`: `python research/wallet_seguiti/simili/cerca.py universo | fase1 tutti | fase2 | finali | rapporto`
  (circa 75 minuti per la fase 1 completa, 40 per la fase 2, rispettando il limite di peso dell'API).
- `universo.csv`: i 3.461 conti che passano il pre-filtro, con i valori della classifica.
- `profili.csv`: 3.553 righe (riferimento più 3.552 profilati), esito filtro per filtro; i filtri 5, 7, 8 sono vuoti per
  chi non è arrivato alla fase 2.
- `dati/`: `run.json` (istante), `universo.json`, `fase1.json`, `fase2.json`, `finali.json`, `schede.json`,
  `fills/` (esecuzioni compatte del riferimento e dei primi cinque). `cache/` contiene le risposte grezze (143 MB, esclusa da git).

## Aggiornamento · classifica con i filtri 9 e 10 · 04/12/2026

Filtri aggiunti in `../CRITERI.md`, Parte 3, scritti e salvati (commit d5c2454) prima di questo ricalcolo; non sono
pre-registrati rispetto al primo esito qui sopra, e lo dichiarano. Stessi dati (`dati/fase1.json`, `dati/fase2.json`,
scaricati il 04/12 alle 12:32 UTC), nessuna richiesta nuova.

- Filtro 9 (risultato dai perp positivo e ≥ 50% del totale): lo superano 21 dei 30; cadono i detentori di spot con
  copertura (n. 2, 3 e 5 della prima classifica) e altri 6.
- Filtro 10 (almeno 5 operazioni chiuse nei dati disponibili): lo superano 8 dei 30; cade il n. 1 della prima classifica
  (3 operazioni chiuse, una sola che conta).
- Passano entrambi: **6 conti**. Classifica invariata (risultato totale / calo massimo in dollari).

| # | Ruolo | Indirizzo | Conto $ | Risultato totale $ | di cui perp $ | Calo max | Calo max $ | Rapporto | Operazioni chiuse (90 g) | Aperture/mese | Durata mediana | BTC/ETH |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | scelto | `0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f` | 575.479 | 299.916 | 292.634 | 24,5% | 32.489 | 9,2 | 17 (94% in profitto) | 5,7 | 3,9 g | 0% |
| 2 | scelto | `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352` | 1.526.877 | 1.248.436 | 1.383.562 | 24,9% | 321.335 | 3,9 | 13 (69% in profitto) | 6,0 | 11,1 g | 67% (3 long, 3 short) |
| 3 | riserva | `0xc822d309fe533f62cb616fa3631bd5edf62344bb` | 419.664 | 69.766 | 69.595 | 7,4% | 33.233 | 2,1 | 5 (60% in profitto) | 6,1 | 4,5 g | 0% |
| 4 | riserva | `0x5643fdc9a46cd78e3b048fbdb25ac454b66262c4` | 1.116.096 | 21.091 | 21.091 | 1,0% | 11.161 | 1,9 | 7 (100% in profitto) | 2,3 | 2,5 g | 0% |
| 5 | riserva | `0xce508465b243216fcf372d3146fd62e8f7a7b8e2` | 1.705.954 | 304.130 | 304.130 | 12,6% | 193.632 | 1,6 | 31 (61% in profitto) | 9,7 | 7,0 g | 48% (4 long, 1 short) |
| 6 | (sesto) | `0xa9156670a7db314211cce45e34861c411b89a2a5` | 1.162.873 | 38.075 | 182.873 | 22,9% | 310.411 | 0,1 | 5 (60% in profitto) | 0,7 | 475,9 g | 50% (0 long, 1 short) |

Scelti: il n. 1 `0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f` (stile del riferimento: solo short su monete minori, leva
bassa) e il n. 2 `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352` (BTC ed ETH, long e short: è anche il conto che soddisfa la
preferenza dichiarata, quindi non serve indicarne uno a parte).

Quanto dipende dalla soglia del filtro 10: con 10 operazioni passano in 3 e i due scelti sono gli stessi; con 3 operazioni
passano in 10 e torna in testa il conto con una sola operazione che conta (`0xf39e1e…`), con `0x1271bf…` secondo. La scelta
regge quindi con una soglia fra 4 e 13 operazioni (da 14 in su esce `0x21eaae…`, che ne ha 13).

Limiti: il calo massimo di entrambi è vicino alla soglia del 25% (24,5% e 24,9%): "poco drawdown" qui vuol dire "entro la
soglia", non "basso". Le operazioni chiuse sono contate su 90 giorni: 17 e 13 operazioni non bastano a dire che il metodo
funziona. Vale l'avvertenza sulla selezione dei sopravvissuti scritta sopra. Uso previsto: contesto, mai segnale per W3.2.
